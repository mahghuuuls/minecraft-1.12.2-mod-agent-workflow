import errno
import json
import os
from pathlib import Path
import shutil
import stat
from types import SimpleNamespace
from unittest.mock import patch
import _winapi

from test_store import Fixture, pin, selection, snapshot
import storage_io
from store import Store
from storage_io import Invalid


class Recovery(Fixture):
    def revoke_after_verify(self,folder):
        original = storage_io.verify
        def revoke(path,expected):
            original(path,expected)
            if path.parent.name==folder and path.name.startswith('.incoming-'):
                policy = json.loads(self.policy.read_bytes())
                policy['artifacts']['sample']['visibility'] = 'private'
                self.policy.write_text(json.dumps(policy))
        return patch('storage_io.verify',revoke)

    def test_revocation_before_each_publication(self):
        with self.revoke_after_verify(self.art['sha256']):
            self.cli('import',code=3)
        self.assertFalse(list(self.shared.rglob('payload')))
        self.assertFalse(list(self.shared.rglob('*.json')))
        self.assertFalse(list(self.shared.rglob('.incoming-*')))
        self.configure(self.art)
        self.cli('import')
        receipt, = self.shared.rglob('*.json')
        receipt.unlink()
        with self.revoke_after_verify(self.art['sha256']):
            self.cli('import',code=3)
        self.assertFalse(receipt.exists())
        self.configure(self.art)
        self.cli('import')
        preview = self.cli('plan')['preview']
        with self.revoke_after_verify('default'):
            self.cli('lock','--approve',preview['proposalDigest'],'--base','none',code=3)
        self.assertIsNone(self.store.current('default'))

    def test_revocation_cached_import(self):
        self.cli('import')
        before = snapshot(self.shared)
        original = storage_io.verify
        def revoke(path,expected):
            original(path,expected)
            self.policy.write_text(json.dumps(dict(schema=1,artifacts={})))
        with patch('store.verify',revoke):
            self.cli('import',code=3)
        self.assertEqual(before,snapshot(self.shared))

    def test_interruption_injections(self):
        original = Path.open

        class Partial:
            def __init__(self,handle):
                self.handle = handle

            def __enter__(self):
                return self

            def __exit__(self,*_):
                self.handle.close()

            def fileno(self):
                return self.handle.fileno()

            def write(self,chunk):
                return self.handle.write(chunk[:1])

        def inject(path,mode='r',*args,**kwargs):
            if mode=='xb':
                if issue=='short':
                    return Partial(original(path,mode))
                raise OSError(issue,'fixture')
            return original(path,mode,*args,**kwargs)

        for issue in ('short',errno.ENOSPC,errno.EACCES):
            with patch.object(Path,'open',inject):
                result = self.cli('import',code=4)
            self.assertIn('retry',result['findings'][0]['action'])
            self.assertFalse(list(self.shared.rglob('.incoming-*')))
            self.assertFalse(list(self.shared.rglob('payload')))
            self.assertFalse(list(self.shared.rglob('*.json')))
            self.assertEqual(b'one',self.file.read_bytes())
        self.cli('import')

    def test_denied_and_moved_source(self):
        self.cli('import')
        previous = self.commit()
        self.configure(pin(b'two','fixture.file-2'))
        self.file.write_bytes(b'two')
        original = Path.open
        denied = []
        def deny_source(path,mode='r',*args,**kwargs):
            if path==self.file and mode=='rb':
                denied.append(path)
                raise PermissionError('fixture')
            return original(path,mode,*args,**kwargs)
        with patch.object(Path,'open',deny_source):
            report = self.cli('import',code=4)
        self.assertEqual(0,report['cache']['retainedBytes'])
        self.assertEqual([self.file],denied)
        self.assertEqual(previous,self.store.current('default')[1])
        self.assertEqual(1,len(list(self.shared.rglob('payload'))))
        self.assertEqual(1,len(list(self.shared.rglob('*.json'))))
        self.assertFalse(list(self.shared.rglob('.incoming-*')))
        self.file.rename(self.src/'relocated.jar')
        self.cli('import',code=4)
        self.location = 'local/relocated.jar'
        self.cli('import')
        self.assertEqual(previous,self.store.current('default')[1])
        self.assertNotEqual(previous,self.commit('--update'))

    def test_changed_after_planning(self):
        self.cli('plan',code=2)
        self.file.write_bytes(b'two')
        self.cli('import',code=5)
        self.file.write_bytes(b'one')
        self.cli('import')
        preview = self.cli('plan')['preview']
        payload, = self.shared.rglob('payload')
        payload.write_bytes(b'bad')
        self.cli('lock','--approve',preview['proposalDigest'],'--base','none',code=5)
        self.assertFalse(snapshot(self.a))
        self.assertEqual(b'bad',payload.read_bytes())
        self.assertEqual(b'one',self.file.read_bytes())

    def test_policy_changed_during_activation(self):
        self.cli('import')
        preview = self.cli('plan')['preview']
        publish_bytes = storage_io.publish_bytes

        def change(path,raw,**options):
            publish_bytes(path,raw,**options)
            if path.parent.name=='locks':
                self.policy.write_text(json.dumps({'schema':1,'artifacts':{}}))

        with patch('store.publish_bytes',change):
            self.cli('lock','--approve',preview['proposalDigest'],'--base','none',code=3)
        self.assertIsNone(self.store.current('default'))

    def test_corrupt_and_missing_receipt(self):
        self.cli('import')
        active = self.commit()
        receipt, = self.shared.rglob('*.json')
        receipt.write_bytes(b'{')
        self.cli('plan',code=5)
        receipt.unlink()
        report = self.cli('plan',code=2)
        self.assertEqual(['sample'],report['recovery']['unresolved'])
        self.assertEqual(active,report['recovery']['active'])
        self.assertEqual(1,len(list(self.shared.rglob('payload'))))
        self.assertEqual(active,self.store.current('default')[1])

    def test_protected_and_case_aliases(self):
        for protected in [self.root,self.a,self.shared,self.src]:
            if protected==self.src:
                with self.assertRaises(Invalid):
                    Store(self.a,self.auth,{},self.src,[self.src])
            else:
                with self.assertRaises(Invalid):
                    Store(self.a,self.auth,{},self.shared,[protected])
        with self.assertRaises(Invalid):
            Store(self.a,self.auth,{},self.a)
        self.cli('import','--protect',str(self.shared),code=4)
        self.assertFalse(snapshot(self.shared))
        self.cli('import')
        self.commit()
        req = dict(selection(self.art),profile='DEFAULT')
        self.req.write_text(json.dumps(req))
        self.cli('plan',code=4)
        self.assertEqual(1,len(list(self.a.rglob('current.json'))))

    def test_hard_links(self):
        alias = self.src/'alias.jar'
        os.link(self.file,alias)
        self.cli('import',code=4)
        alias.unlink()
        self.cli('import')
        payload, = self.shared.rglob('payload')
        os.link(payload,alias)
        self.cli('plan',code=4)
        self.cli('import',code=4)
        self.assertEqual(b'one',alias.read_bytes())

    def test_directory_junction(self):
        link = self.shared/'v1'
        _winapi.CreateJunction(str(self.src),str(link))
        try:
            before = snapshot(self.src)
            self.cli('import',code=4)
            self.assertEqual(before,snapshot(self.src))
        finally:
            os.rmdir(link)

    def test_destination_substitution(self):
        original = storage_io.verify
        saved = self.root/'saved'
        switched = []

        def replace(path,expected):
            original(path,expected)
            if path.name.startswith('.incoming-') and not switched:
                folder = path.parent
                self.assertTrue(folder.resolve(strict=True).is_relative_to(self.shared))
                self.assertEqual(self.root,saved.resolve().parent)
                folder.rename(saved)
                _winapi.CreateJunction(str(self.src),str(folder))
                switched.append(folder)

        try:
            with patch('storage_io.verify',replace):
                self.cli('import',code=4)
            self.assertTrue(switched)
            self.assertEqual({'sample.jar':b'one'},snapshot(self.src))
            self.assertFalse(list(self.shared.rglob('*.json')))
        finally:
            for link in switched:
                os.rmdir(link)

    def test_symlink_metadata(self):
        lstat = Path.lstat
        def fake(path):
            if path==self.file:
                return SimpleNamespace(st_mode=stat.S_IFLNK)
            return lstat(path)
        with patch.object(Path,'lstat',fake):
            self.cli('import',code=4)
        self.assertFalse(snapshot(self.shared))

    def test_native_symlink(self):
        link = self.src/'alias.jar'
        try:
            os.symlink(self.file,link)
        except OSError as exc:
            if exc.winerror==1314:
                self.skipTest('Windows symlink privilege unavailable, metadata branch tested separately')
            raise
        try:
            self.location = 'local/alias.jar'
            self.cli('import',code=4)
            self.assertFalse(snapshot(self.shared))
        finally:
            link.unlink()

    def test_retirement_preserves_shared_and_private(self):
        self.cli('import')
        self.commit()
        self.cli('import',project=self.b)
        preview = self.cli('plan',project=self.b)['preview']
        self.cli('lock','--approve',preview['proposalDigest'],'--base','none',project=self.b)
        self.configure(pin(b'private','producer.1',visibility='private'))
        self.file.write_bytes(b'private')
        self.cli('import',project=self.b)
        self.file.unlink()
        self.req.write_text(json.dumps(dict(selection(self.auth['artifacts']['sample']),profile='private')))
        self.assertEqual(['sample'],self.cli('plan',project=self.b)['recovery']['private'])
        (self.src/'reference').write_bytes(b'retained reference')
        retained = self.root/'evidence'
        retained.mkdir()
        (retained/'replay').write_text(preview['proposalDigest'])
        (self.shared/'unresolved').write_bytes(b'unknown')
        keep = [self.b,self.shared,self.src,retained]
        before = [snapshot(root) for root in keep]
        self.assertIn(b'private',before[0].values())
        # Only the explicitly created disposable checkout is retired by this test.
        self.assertEqual(self.root/'a',self.a.resolve(strict=True))
        self.assertTrue(snapshot(self.a))
        shutil.rmtree(self.a)
        self.assertFalse(self.a.exists())
        self.assertEqual(before,[snapshot(root) for root in keep])
        self.cli('plan',project=self.b)
