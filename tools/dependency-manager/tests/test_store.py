import contextlib
import hashlib
import io
import os
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_plan import manager, request
from store import Store
from storage_io import Invalid
import storage_io


def pin(data=b'one', source='fixture.file-1', **kwargs):
    art = dict(source=source, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
               basis='publisher', visibility='public', version='1.0.1',
               upstream=dict(algorithm='sha512',value=hashlib.sha512(data).hexdigest()))
    art.update(kwargs)
    return art


def selection(art, target='client/mods/sample.jar'):
    return dict(request(dict(art,id='sample',targets=[target])),observed={'sample':'1.0.0'})


def snapshot(base):
    return {p.relative_to(base).as_posix():p.read_bytes() for p in base.rglob('*') if p.is_file()}


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        registry = patch.dict(os.environ, {'MINECRAFT_MOD_AGENT_DISK_ROOT': str(self.root/'disk')})
        registry.start()
        self.addCleanup(registry.stop)
        self.a,self.b,self.shared,self.src = [self.root/d for d in ('a','b','shared','sources')]
        for path in (self.a,self.b,self.shared,self.src):
            path.mkdir()
        self.file = self.src/'sample.jar'
        self.file.write_bytes(b'one')
        self.policy = self.root/'policy.json'
        self.req = self.root/'request.json'
        self.art = pin()
        self.configure(self.art)
        self.location = 'local/sample.jar'

    def configure(self,art):
        self.auth = dict(schema=1,artifacts=dict(sample=art))
        self.policy.write_text(json.dumps(self.auth))
        self.req.write_text(json.dumps(selection(art)))
        self.store = Store(self.a,self.auth,{'local':self.src},self.shared)

    def cli(self,op,*extra,code=0,project=None):
        opts = ['--project',str(project or self.a),'--policy',str(self.policy),'--shared',str(self.shared)]
        if op=='import':
            opts += ['--id','sample','--source',self.location,'--root','local='+str(self.src)]
        else:
            opts += ['--request',str(self.req)]
        stdout,stderr = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            actual = manager.main([op,*opts,*extra])
        self.assertEqual(code,actual,stderr.getvalue())
        result = json.loads(stdout.getvalue())
        self.assertEqual(code,result['exitCode'])
        if op=='lock' and not code:
            self.assertIn('active revision '+result['revision'],stderr.getvalue())
            self.assertNotIn('preview only',stderr.getvalue())
        return result

    def commit(self, *extra):
        preview = self.cli('plan',*extra)['preview']
        return self.cli('lock',*extra,'--approve',preview['proposalDigest'],
                        '--base',preview['baseDigest'] or 'none')['revision']


class Imports(Fixture):
    def test_managed_plan_read_only(self):
        self.cli('import')
        self.commit()
        before = snapshot(self.root)
        script = """
import sys, os, runpy
def guard(event, args):
    if event.startswith(('socket.', 'subprocess.', 'winreg.')) or event in (
            'os.mkdir','os.remove','os.rename','os.system','os.link','os.symlink','os.truncate'):
        raise AssertionError(event)
    if event=='open' and args[2] & (os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_TRUNC):
        raise AssertionError('write')
sys.argv=sys.argv[1:]
sys.addaudithook(guard)
runpy.run_path(sys.argv[0],run_name='__main__')
"""
        cmd = [sys.executable,'-I','-B','-c',script,manager.__file__,'plan',
               '--project',str(self.a),'--policy',str(self.policy),
               '--shared',str(self.shared),'--request',str(self.req)]
        run = subprocess.run(cmd,text=True,capture_output=True,timeout=20)
        self.assertEqual(0,run.returncode,run.stderr)
        self.assertEqual(before,snapshot(self.root))

    def test_no_path_in_optional_edge(self):
        self.cli('import')
        req = selection(self.art)
        file = req['inputs'].pop()
        candidate = dict(file=file,minecraft='1.12.2',loader='cleanroom',provides={'sample':'1'},
                         requires=[dict(mod='absent',optional=True,range='file:///private')])
        req['graph'] = dict(client=dict(roots=[dict(mod='sample')],candidates=[candidate]))
        self.req.write_text(json.dumps(req))
        self.cli('plan',code=4)
        candidate['requires'][0]['range'] = '[1.0,)'
        self.req.write_text(json.dumps(req))
        self.commit()

    def test_public_rebind_alias_and_repeat(self):
        self.cli('plan',code=2)
        self.assertFalse(snapshot(self.shared))
        self.assertFalse(snapshot(self.a))
        self.assertEqual(3,self.cli('import')['imported']['retainedBytes'])
        initial = snapshot(self.shared)
        self.assertTrue(self.cli('import')['imported']['cacheHit'])
        self.assertEqual(initial,snapshot(self.shared))
        first = self.cli('plan')['preview']
        self.file.unlink()
        second = self.cli('plan',project=self.b)['preview']
        self.assertEqual(first,second)
        self.assertEqual('1.0.0',first['observed']['sample'])
        self.assertEqual('1.0.1',first['publicSubset']['artifacts']['sample']['version'])
        self.assertNotIn(str(self.root),str(first))
        self.req.write_text(json.dumps(selection(self.art,'client/mods/+renamed.jar')))
        alias = self.cli('plan',project=self.b)['preview']['publicSubset']
        self.assertEqual('client/mods/+renamed.jar',alias['placements'][0]['target'])
        self.assertEqual(1,len(list(self.shared.rglob('payload'))))
        self.assertEqual(initial,snapshot(self.shared))

    def test_approval_and_provenance(self):
        self.policy.write_text(json.dumps(dict(schema=1,artifacts={})))
        self.cli('import',code=3)
        self.assertEqual({},snapshot(self.shared))
        for basis in (None,'first-hash'):
            wrong = dict(self.art,basis=basis)
            self.policy.write_text(json.dumps(dict(schema=1,artifacts=dict(sample=wrong))))
            self.cli('import',code=4)
        self.configure(self.art)
        self.cli('import')
        for attr in [dict(source='other'),dict(visibility='private'),dict(version='2')]:
            self.req.write_text(json.dumps(selection(dict(self.art,**attr))))
            self.cli('plan',code=3)
        self.configure(self.art)
        receipt = next((self.shared/'v1'/'receipts').rglob('*.json'))
        altered = json.loads(receipt.read_bytes())
        altered['artifact']['source'] = 'other'
        receipt.write_text(json.dumps(altered))
        self.cli('plan',code=5)
        self.cli('import',code=5)

    def test_reject_truncation_and_wrong_upstream(self):
        for data in (b'o',b'two',b'onelong'):
            self.file.write_bytes(data)
            self.cli('import',code=5)
        self.file.write_bytes(b'one')
        for alg,size in [('sha1',40),('sha256',64),('sha512',128)]:
            self.configure(pin(upstream={'algorithm':alg,'value':'0'*size}))
            self.cli('import',code=5)
        self.assertFalse(list(self.shared.rglob('payload')))
        self.assertFalse(list(self.shared.rglob('.incoming-*')))

    def test_private_and_opt_out(self):
        private = dict(self.art,basis='manual')
        del private['visibility'],private['upstream']
        self.configure(private)
        self.cli('import')
        self.assertFalse(snapshot(self.shared))
        self.assertEqual(1,self.cli('plan')['preview']['publicSubset']['omitted'])
        self.cli('plan',project=self.b,code=2)
        self.configure(self.art)
        local = Store(self.b,self.auth,{'local':self.src})
        local.ingest('sample',self.location)
        self.assertTrue(local.lookup(dict(self.art,id='sample'))[0])
        self.assertFalse(snapshot(self.shared))
        self.assertEqual(b'one',self.file.read_bytes())

    def test_identity_conflict_and_two_builds(self):
        self.cli('import')
        original = self.store
        self.file.write_bytes(b'two')
        for variant in ({},{'version':'2'},{'classifier':'dev'},{'kind':'library'}):
            self.configure(pin(b'two',**variant))
            self.cli('import',code=5)
        self.configure(pin(b'two','fixture.file-2'))
        self.cli('import')
        self.assertEqual(2,len(list(self.shared.rglob('payload'))))
        self.assertTrue(original.lookup(dict(self.art,id='sample'))[0])

    def test_multiple_approved_receipts_same_bytes(self):
        manual = dict(self.art,basis='manual')
        del manual['upstream']
        self.configure(manual)
        approved = self.store
        self.cli('import')
        self.configure(self.art)
        self.cli('plan',code=2)
        self.assertTrue(self.cli('import')['imported']['cacheHit'])
        self.cli('plan')
        self.assertTrue(approved.lookup(dict(manual,id='sample'))[0])
        self.assertEqual(1,len(list(self.shared.rglob('payload'))))
        self.assertEqual(2,len(list(self.shared.rglob('*.json'))))

    def test_revision_update_and_restore(self):
        self.cli('import')
        self.cli('lock',code=3)
        self.cli('lock','--approve','0'*64,'--base','none',code=3)
        self.assertFalse(snapshot(self.a))
        first = self.commit()
        self.assertEqual(first,self.commit())
        self.file.write_bytes(b'two')
        self.configure(pin(b'two','fixture.file-2'))
        self.cli('import')
        self.cli('lock',code=4)
        proposed = self.cli('plan','--update')['preview']
        self.assertEqual(first,proposed['baseDigest'])
        self.assertTrue(proposed['changes'])
        second = self.commit('--update')
        self.assertNotEqual(first,second)
        with self.assertRaisesRegex(Invalid,'stale base'):
            self.store.activate(proposed,proposed['proposalDigest'],first)
        self.assertEqual(second,self.store.current('default')[1])
        self.assertEqual(first,self.store.revision('default',first)[1])
        self.configure(self.art)
        self.assertEqual(first,self.commit('--update'))
        self.assertEqual(second,self.store.revision('default',second)[1])
        for path in (self.a/'workspace').rglob('*.json'):
            for token in ('authority','approve','token','root','local/','policy.json','observed'):
                self.assertNotIn(token,path.read_text())

    def test_interrupt_publication(self):
        rename = storage_io.os.rename
        def fail_receipt(source,target):
            if target.suffix=='.json':
                raise OSError('receipt failure')
            rename(source,target)
        with patch('storage_io.os.fsync',side_effect=OSError('after write')):
            self.cli('import',code=4)
        self.assertFalse(list(self.shared.rglob('payload')))
        with patch('storage_io.os.rename',side_effect=fail_receipt):
            result = self.cli('import',code=4)
        self.assertEqual(3,result['cache']['retainedBytes'])
        self.assertEqual(1,len(list(self.shared.rglob('payload'))))
        self.cli('plan',code=2)
        self.assertFalse(list(self.shared.rglob('.incoming-*')))
        self.cli('import')
        self.cli('plan')

    def test_interrupt_pointer(self):
        self.cli('import')
        first = self.commit()
        self.req.write_text(json.dumps(selection(self.art,'server/mods/alias.jar')))
        preview = self.cli('plan','--update')['preview']
        new = preview['proposalDigest']
        with patch('storage_io.os.replace',side_effect=PermissionError('busy pointer')):
            self.cli('lock','--update','--approve',new,'--base',first,code=4)
        self.assertEqual(first,self.store.current('default')[1])
        self.assertEqual(new,self.store.revision('default',new)[1])
        self.assertEqual(new,self.commit('--update'))
        self.assertFalse(list(self.a.rglob('.incoming-*')))
