"""Three synthetic projects. The private object stays under the producing checkout."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import test_provision
import shutil
import subprocess
import sys
import time
from unittest.mock import patch

from test_store import Fixture, manager, pin, request, snapshot
from test_acquire import Recording, Response, GIT, GIT_URL
from grants import location
from model import canonical, fingerprint, identity
from sources import public_source
from store import Store
from storage_io import Busy

KEY = 'secret-build'
GRANT = 'secret-permission'
SENDER = 'secret-producer'
RECIPIENT = 'secret-consumer'
THIRD = 'unrelated'
NAME = 'secret-library.jar'
DATA = b'private-contents-001'


class Grants(Fixture):
    def setUp(self):
        super().setUp()
        self.c = self.root/'c'
        self.c.mkdir()
        self.paths = {SENDER:self.a,RECIPIENT:self.b,THIRD:self.c}
        self.policies = {name:self.root/(name+'.json') for name in self.paths}
        self.file.write_bytes(DATA)
        self.art = pin(DATA,'secret-source',visibility='private',basis='manual')
        self.rule = dict(producer=SENDER,consumer=RECIPIENT,artifact=KEY,sha256=self.art['sha256'],
                         purpose='integration',expires=int(time.time())+600)
        self.data = dict(request(dict(self.art,id=KEY,targets=['client/mods/'+NAME])),purpose='integration')
        self.req.write_bytes(canonical(self.data))
        self.wire = Recording()
        for name in self.paths:
            self.configure_project(name)
        self.call(SENDER,'import')

    def configure_project(self,name,*,rule=None,revocations=(),art=None,extra=None):
        rules = {} if name==THIRD and not rule else {GRANT:rule or self.rule}
        bindings = {k:str(v) for k,v in self.paths.items() if k in (name,SENDER,RECIPIENT)}
        sharing = dict(project=name,checkouts=bindings,grants=rules,revocations=list(revocations))
        policy = dict(schema=1,artifacts={KEY:art or self.art,**(extra or {})},sharing=sharing)
        self.policies[name].write_bytes(canonical(policy))
        return policy

    def clean_output(self,output):
        for secret in (KEY,GRANT,NAME,SENDER,RECIPIENT,self.art['source'],self.art['sha256'],
                       self.art['upstream']['value'],str(self.root.drive),DATA.decode()):
            self.assertNotIn(secret,output)

    def call(self,name,op,*extra,code=0,actor=None,shared=True):
        args = [op,'--project',str(self.paths[actor or name]),'--policy',str(self.policies[name])]
        if shared:
            args.extend(['--shared',str(self.shared)])
        if op in ('grant','revoke'):
            if '--grant-id' not in extra:
                args.extend(['--grant-id',GRANT])
        elif op=='import':
            args.extend(['--id',KEY,'--root','local='+str(self.src),'--source',self.location])
        else:
            args.extend(['--request',str(self.req)])
        out,err = io.StringIO(),io.StringIO()
        with redirect_stdout(out),redirect_stderr(err):
            actual = manager.main(args+list(extra),transport=self.wire)
        output = out.getvalue()+err.getvalue()
        self.clean_output(output)
        self.assertEqual(code,actual,output)
        self.assertEqual(code,json.loads(out.getvalue())['exitCode'])
        return json.loads(out.getvalue())

    def revoke(self):
        self.configure_project(SENDER,revocations=[GRANT])
        self.call(SENDER,'revoke')

    def test_named_consumer_only_and_revocation(self):
        self.call(RECIPIENT,'plan',code=3)
        self.call(THIRD,'plan',code=2)
        self.call(SENDER,'grant')
        self.call(SENDER,'grant')
        self.call(THIRD,'plan',code=2)
        plan = self.call(RECIPIENT,'plan',shared=False)
        preview = plan['preview']
        self.assertEqual(1,plan['matched'])
        self.assertEqual({},preview['publicSubset']['artifacts'])
        self.assertFalse(snapshot(self.b))
        result = self.call(RECIPIENT,'lock','--base','none','--approve',preview['proposalDigest'])
        self.assertEqual(preview['proposalDigest'],result['revision'])
        retained = snapshot(self.b)
        self.assertFalse(list(self.b.rglob('payload')))
        self.assertTrue(retained)
        for raw in retained.values():
            self.assertNotIn(GRANT.encode(),raw)
            self.assertNotIn(SENDER.encode(),raw)
        self.call(SENDER,'revoke',code=3)
        self.revoke()
        self.call(RECIPIENT,'plan',code=3)
        self.call(RECIPIENT,'acquire',code=3)
        self.call(RECIPIENT,'import',code=3)
        self.configure_project(SENDER)
        self.call(SENDER,'grant',code=3)
        self.assertEqual(retained,snapshot(self.b))
        self.assertFalse(snapshot(self.shared))
        self.assertEqual(DATA,next(self.a.rglob('payload')).read_bytes())

    def test_spoofed_id_and_copied_settings(self):
        self.call(SENDER,'grant')
        self.call(RECIPIENT,'plan',actor=THIRD,code=3)
        self.call(RECIPIENT,'grant',code=3)
        self.configure_project(THIRD,rule=self.rule)
        self.call(THIRD,'plan',code=3)
        self.configure_project(THIRD,rule=dict(self.rule,consumer=THIRD))
        self.call(THIRD,'plan',code=3)
        self.data['project'] = RECIPIENT
        self.req.write_bytes(canonical(self.data))
        self.call(THIRD,'plan',code=4)
        self.assertFalse(snapshot(self.c))

    def test_no_enumeration_and_no_early_probe(self):
        self.call(SENDER,'grant')
        real = Path.lstat
        touched = []
        def watch(p):
            if p.is_relative_to(self.a):
                touched.append(p)
            return real(p)
        with patch.object(Path,'lstat',watch),patch('os.scandir',side_effect=AssertionError) as scan, \
                patch('os.listdir',side_effect=AssertionError) as listing:
            self.call(THIRD,'plan',code=2)
            self.call(RECIPIENT,'plan',actor=THIRD,code=3)
            self.assertEqual([],touched)
            self.call(RECIPIENT,'plan')
            self.assertTrue(touched)
            scan.assert_not_called()
            listing.assert_not_called()

    def test_changed_build_same_version(self):
        self.call(SENDER,'grant')
        self.call(RECIPIENT,'plan')
        other = pin(b'second-build','secret-source-2',visibility='private',basis='manual')
        self.assertEqual(self.art['version'],other['version'])
        self.file.write_bytes(b'second-build')
        rule = dict(self.rule,sha256=other['sha256'])
        self.configure_project(SENDER,art=other,rule=rule)
        self.call(SENDER,'import')
        self.call(SENDER,'grant',code=3)
        self.data['inputs'][0].update(other)
        self.req.write_bytes(canonical(self.data))
        self.call(RECIPIENT,'plan',code=3)
        self.configure_project(RECIPIENT,art=other,rule=rule)
        self.call(RECIPIENT,'plan',code=3)
        self.assertEqual(2,len(list(self.a.rglob('payload'))))
        self.assertFalse(snapshot(self.shared))
        for name in (SENDER,RECIPIENT):
            policy = self.configure_project(name,art=other,rule=rule)
            policy['sharing']['grants'] = {'replacement':rule}
            self.policies[name].write_bytes(canonical(policy))
        self.call(SENDER,'grant','--grant-id','replacement')
        self.assertEqual(1,self.call(RECIPIENT,'plan')['matched'])

    def test_wrong_purpose_and_expiry(self):
        self.call(SENDER,'grant')
        self.data['purpose'] = 'minimal-cleanroom'
        self.req.write_bytes(canonical(self.data))
        self.call(RECIPIENT,'plan',code=3)
        self.data['purpose'] = 'integration'
        self.req.write_bytes(canonical(self.data))
        with patch('grants.time.time',return_value=self.rule['expires']):
            self.call(RECIPIENT,'plan',code=3)
            self.call(SENDER,'grant',code=3)
        self.configure_project(RECIPIENT,rule=dict(self.rule,expires=self.rule['expires']+600))
        self.call(RECIPIENT,'plan',code=3)

    def test_moved_producer_and_replaced_checkout(self):
        self.call(SENDER,'grant')
        alternate = self.root/'moved'
        self.assertEqual(self.root/'a',self.a.resolve(strict=True))
        self.assertEqual(self.root,alternate.resolve().parent)
        self.a.rename(alternate)
        self.call(RECIPIENT,'plan',code=3)
        self.paths[SENDER] = alternate
        self.configure_project(RECIPIENT)
        self.call(RECIPIENT,'plan',code=3)
        shutil.copytree(alternate,self.a)
        self.paths[SENDER] = self.a
        self.configure_project(RECIPIENT)
        self.call(RECIPIENT,'plan',code=3)

    def test_revoke_after_plan_and_during_pointer_publication(self):
        self.call(SENDER,'grant')
        preview = self.call(RECIPIENT,'plan')['preview']
        original = manager.Store.activate
        def revoke_first(store,*args):
            self.revoke()
            return original(store,*args)
        with patch.object(manager.Store,'activate',revoke_first):
            self.call(RECIPIENT,'lock','--base','none','--approve',preview['proposalDigest'],code=3)
        self.assertFalse(list(self.b.rglob('current.json')))

    def test_revoke_after_revision_write(self):
        self.call(SENDER,'grant')
        preview = self.call(RECIPIENT,'plan')['preview']
        import store
        original = store.publish_bytes
        def publish(path,raw,**options):
            original(path,raw,**options)
            if path.parent.name=='locks':
                self.revoke()
        with patch('store.publish_bytes',publish):
            self.call(RECIPIENT,'lock','--base','none','--approve',preview['proposalDigest'],code=3)
        self.assertFalse(list(self.b.rglob('current.json')))
        self.assertEqual(1,len(list(self.b.rglob('locks/*.json'))))

    def test_revocation_serializes_with_pointer_replace(self):
        self.call(SENDER,'grant')
        self.configure_project(SENDER,revocations=[GRANT])
        preview = self.call(RECIPIENT,'plan')['preview']
        replace = os.replace
        attempts = []
        def race(source,target):
            if target.name=='current.json':
                args = [sys.executable,'-I','-B',manager.__file__,'revoke','--project',str(self.a),
                        '--policy',str(self.policies[SENDER]),'--grant-id',GRANT]
                contender = subprocess.run(args,text=True,capture_output=True,timeout=12,
                                           creationflags=subprocess.CREATE_NO_WINDOW)
                self.clean_output(contender.stdout+contender.stderr)
                attempts.append(contender.returncode)
                self.assertFalse((location(self.a,GRANT)/'revoked.json').exists())
            return replace(source,target)
        with patch('storage_io.os.replace',race):
            self.call(RECIPIENT,'lock','--base','none','--approve',preview['proposalDigest'])
        self.assertEqual([6],attempts)
        self.call(SENDER,'revoke')
        self.call(RECIPIENT,'plan',code=3)

    def test_redacted_diff(self):
        self.call(SENDER,'grant')
        preview = self.call(RECIPIENT,'plan')['preview']
        self.call(RECIPIENT,'lock','--base','none','--approve',preview['proposalDigest'])
        self.data['inputs'][0]['targets'] = ['server/mods/'+NAME]
        public = pin(b'public','public-file')
        self.configure_project(RECIPIENT,extra={'open':public})
        self.data['inputs'].append(dict(public,id='open',targets=['client/mods/open.jar']))
        self.req.write_bytes(canonical(self.data))
        diff = self.call(RECIPIENT,'plan','--update',code=2)['preview']['changes']
        self.assertEqual(['placements'],diff[0]['kinds'])
        self.assertNotIn('publicId',diff[0])
        self.assertEqual([[1,'client']],diff[0]['before'])
        self.assertEqual([[1,'server']],diff[0]['after'])
        self.assertEqual('open',diff[1]['publicId'])
        self.assertEqual(['added'],diff[1]['kinds'])
        self.data['inputs'].pop(0)
        self.req.write_bytes(canonical(self.data))
        removed = self.call(RECIPIENT,'plan','--update',code=2)['preview']['changes']
        self.assertEqual(['removed'],removed[0]['kinds'])

    def test_mixed_public_trace_and_private_export(self):
        self.call(SENDER,'grant')
        public = pin(b'public',public_source(GIT))
        policy = self.configure_project(RECIPIENT,extra={'open':public})
        self.data['inputs'].append(dict(public,id='open',targets=['client/mods/open.jar'],via=[KEY]))
        self.req.write_bytes(canonical(self.data))
        access = dict(schema=1,checkout=str(self.b),purpose='integration',request=fingerprint(self.data),
                      policy=fingerprint({k:identity(v) for k,v in policy['artifacts'].items()}),
                      expires=self.rule['expires'],files={'open':GIT,KEY:GIT})
        path = self.root/'access.json'
        path.write_bytes(canonical(access))
        self.wire.queue = [Response(b'public')]
        self.call(RECIPIENT,'acquire','--online','--access',str(path))
        self.assertEqual([GIT_URL],[url for url,_ in self.wire.calls])
        self.clean_output(str(self.wire.calls))
        result = self.call(RECIPIENT,'plan')
        self.assertEqual(['open'],list(result['preview']['publicSubset']['artifacts']))
        for name in (NAME,self.art['sha256']+'.jar'):
            self.data['inputs'][1]['targets'] = ['server/mods/'+name]
            self.req.write_bytes(canonical(self.data))
            safe = self.call(RECIPIENT,'plan')['preview']['publicSubset']
            self.assertEqual([],safe['placements'])
            self.assertEqual(2,safe['omittedPlacements'])
        self.clean_output(str(snapshot(self.shared)))
        self.assertEqual([b'public'],[p.read_bytes() for p in self.shared.rglob('payload')])
        self.data['inputs'][0]['visibility'] = 'public'
        self.req.write_bytes(canonical(self.data))
        refused = self.call(RECIPIENT,'plan',code=3)
        self.assertEqual(['open'],list(refused['preview']['publicSubset']['artifacts']))

    def test_corruption_and_reference_loss(self):
        self.call(SENDER,'grant')
        document = location(self.a,GRANT)/'grant.json'
        raw = document.read_bytes()
        document.write_bytes(raw+b' ')
        self.call(RECIPIENT,'plan',code=3)
        document.write_bytes(raw)
        payload = next(self.a.rglob('payload'))
        payload.write_bytes(b'wrong')
        self.call(RECIPIENT,'plan',code=5)
        payload.unlink()
        self.call(RECIPIENT,'plan',code=5)
        self.assertFalse(snapshot(self.shared))


class BorrowedInput(Fixture):
    setup_recipe = test_provision.Provision.setup_recipe
    add = test_provision.Provision.add
    add_mod = test_provision.Provision.add_mod
    save = test_provision.Provision.save
    provision = test_provision.Provision.provision
    evidence = test_provision.Provision.evidence

    def setUp(self):
        super().setUp()
        self.setup_recipe('forge')
        art = self.arts['toolkit']
        art['visibility'] = self.items['toolkit']['visibility'] = 'private'
        self.save()
        rule = dict(artifact='toolkit',producer=SENDER,consumer=RECIPIENT,
                    sha256=art['sha256'],purpose='minimal-forge')
        settings = dict(project=SENDER,checkouts={SENDER:str(self.b),RECIPIENT:str(self.a)},
                        grants={GRANT:rule})
        self.sender = Store(self.b,dict(schema=1,artifacts={'toolkit':art},sharing=settings),
                            {'local':self.src},self.shared)
        self.sender.ingest('toolkit',self.items['toolkit']['locations'][0])
        self.sender.sharing.change(self.sender,GRANT,revoke=False)
        self.sources['toolkit'].unlink()
        self.policy.write_bytes(canonical(dict(schema=1,artifacts=self.arts,provision=self.approval,
                                              sharing=dict(settings,project=RECIPIENT))))
        self.revoker = Store(self.b,dict(schema=1,artifacts={},sharing=dict(
            settings,grants={},revocations=[GRANT])),{},self.shared)

    def revoke(self):
        self.revoker.sharing.change(self.revoker,GRANT,revoke=True)

    def test_authorized_copy_but_no_later_reuse(self):
        evidence = self.evidence(self.a,self.provision())
        local = Path(evidence['paths'][self.items['toolkit']['targets'][0]])
        self.assertTrue(local.is_relative_to(self.a))
        self.assertEqual(b'toolkit',local.read_bytes())
        self.assertFalse(any(p.read_bytes()==b'toolkit' for p in self.shared.rglob('payload')))
        self.assertNotIn(self.arts['toolkit']['sha256'],str(snapshot(self.shared)))
        retained = snapshot(self.a)
        self.revoke()
        self.provision(code=3)
        self.assertEqual(retained,snapshot(self.a))

    def test_binding_cannot_replace_live_permission(self):
        result = self.provision()
        policy = json.loads(self.policy.read_bytes())
        policy['binding'] = dict(operationId=result['operationId'],sha256=result['bindingDigest'])
        self.policy.write_bytes(canonical(policy))
        self.cli('plan')
        self.revoke()
        self.cli('plan',code=3)
        del policy['sharing']
        self.policy.write_bytes(canonical(policy))
        self.cli('plan',code=3)
        self.cli('prepare','--root','jdk='+str(self.jdk),code=3)
        self.assertFalse((self.a/'workspace/runtime').exists())

    def test_revoke_during_copy(self):
        import storage_io
        verify = storage_io.verify
        revoked = []
        def change(path,expected):
            verify(path,expected)
            if path.is_relative_to(self.a) and expected['sha256']==self.arts['toolkit']['sha256']:
                self.revoke()
                revoked.append(True)
        with patch('storage_io.verify',change):
            self.provision(code=3)
        self.assertEqual([True],revoked)
        self.assertFalse(list(self.a.rglob('provision.json')))
        self.assertFalse(list(self.a.rglob('.incoming-*')))
        self.assertNotIn(b'toolkit',snapshot(self.a).values())

    def test_revocation_serializes_with_copy_rename(self):
        rename = os.rename
        attempts = []
        def race(source,target):
            if target.name.startswith('agenttesttoolkit-') and not attempts:
                with self.assertRaises(Busy):
                    self.revoke()
                attempts.append(target)
            return rename(source,target)
        with patch('storage_io.os.rename',race):
            self.provision()
        self.assertEqual(1,len(attempts))
        self.assertEqual(b'toolkit',attempts[0].read_bytes())
        self.revoke()
        self.provision(code=3)
