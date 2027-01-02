"""retire plan / apply over temporary runtime folders and evidence packs checked by the real evidence-pack verifier."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
# Its own folder: a measurement of another project must not hold these tests back (tools/quiet-time).
QUIET = tempfile.TemporaryDirectory(prefix='cleanroom-runtime-tests-quiet-')
os.environ['MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT'] = QUIET.name
os.environ['MINECRAFT_MOD_AGENT_DISK_ROOT'] = str(Path(QUIET.name) / 'disk')
from common import RuntimeErrorDetail, write_json  # noqa: E402
import retire  # noqa: E402


def digest(data):
    return hashlib.sha256(data).hexdigest().upper()


class RetireTests(unittest.TestCase):
    def setUp(self):
        # Programs of the computer that runs the tests must not decide them.
        self.read_processes = retire.read_processes
        listed = patch.object(retire, 'read_processes', return_value=[])
        listed.start()
        self.addCleanup(listed.stop)
        self.tmp = tempfile.TemporaryDirectory(prefix='cleanroom-retire-test-')
        self.workspace = Path(self.tmp.name).resolve() / 'workspace'
        self.root = self.workspace / 'runtime' / 'cyc-test-main'
        (self.root / 'server/runtime-test').mkdir(parents=True)
        (self.root / 'client/config').mkdir(parents=True)
        self.manifest = {'schema': 1, 'minecraft': '1.12.2', 'root': str(self.root), 'protectedRoots': [],
                         'immutable': {}, 'authorization': {'toolkitActions': True}}
        write_json(self.root / 'runtime.json', self.manifest)
        write_json(self.root / 'profile.json', {'schema': 1, 'minecraft': '1.12.2'})
        (self.root / 'server/runtime-test/level.dat').write_bytes(b'world')
        readonly = self.root / 'client/config/readonly.cfg'
        readonly.write_bytes(b'kept read-only by a mod')
        os.chmod(readonly, stat.S_IREAD)
        self.evidence = {'evidence/20261214-120000-abcd1234/events.json': b'[]\n',
                         'evidence/20261214-120000-abcd1234/000-server/console.log': b'Done (1.0s)!\n'}
        for path, data in self.evidence.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_bytes(data)
        self.pack = self.workspace / 'validation/campaigns/cyc-test'
        self.records = self.workspace / 'validation/staging/retired-runtimes'
        self.log = self.workspace / 'validation/cleanup/retirement.md'
        self.build_pack()

    def second(self):
        other = self.root.with_name('cyc-z-second')
        (other / 'client').mkdir(parents=True)
        (other / 'server').mkdir()
        write_json(other / 'runtime.json', dict(self.manifest, root=str(other)))
        write_json(other / 'profile.json', {'schema': 1, 'minecraft': '1.12.2'})
        self.build_pack(extra={'runtime/cyc-z-second/runtime.json': (other / 'runtime.json').read_bytes()})
        return other

    def batch(self, other, pin=None):
        return retire.retire_batch('apply' if pin else 'plan', [self.root, other], self.pack / 'manifest.json',
                                   self.records, self.log, 'both sessions finished', pin)

    def test_batch_once_per_boundary(self):
        other = self.second()
        with patch.object(retire, 'run_verifier', wraps=retire.run_verifier) as spy:
            pin = self.batch(other)['planSha256']
            self.assertEqual(1, spy.call_count)
            result = self.batch(other, pin)
            self.assertEqual(3, spy.call_count)
        self.assertEqual(len(result['removed']), 2)
        for root in (other, self.root):
            self.assertFalse(root.exists())
            self.assertTrue((self.records / root.name / 'profile.json').exists())
        self.assertIn('Final verification verified', self.log.read_text())

    def test_batch_after_failure_preserves_records_and_reports_removals(self):
        other = self.second()
        ok = {'ok': True, 'output': ['Evidence pack verified']}
        failed = {'ok': False, 'output': ['Retained file missing']}
        with patch.object(retire, 'run_verifier', side_effect=[ok, ok, failed]):
            pin = self.batch(other)['planSha256']
            with self.assertRaisesRegex(RuntimeErrorDetail, 'After removal.*Retained file missing'):
                self.batch(other, pin)
        self.assertIn('removed 2/2. Final verification FAILED', self.log.read_text())
        for root in (other, self.root):
            self.assertTrue((self.records / root.name / 'runtime.json').is_file())

    def test_batch_refuses_unavailable_verifier_or_bad_preview(self):
        other = self.second()
        with patch.object(retire, 'run_verifier', return_value=None):
            with self.assertRaisesRegex(RuntimeErrorDetail, 'working evidence-pack verifier'):
                self.batch(other)
            with self.assertRaisesRegex(RuntimeErrorDetail, 'changed since preview'):
                self.batch(other, '0' * 64)
        for root in (other, self.root):
            self.assertTrue(root.is_dir())
            self.assertFalse((root / 'active.lock').exists())
        self.assertFalse(self.records.exists())

    def test_batch_lock_and_changed_inventory(self):
        other = self.second()
        with patch.object(retire, 'run_verifier', return_value={'ok': True, 'output': ['Evidence pack verified']}):
            pin = self.batch(other)['planSha256']
            (other / 'active.lock').touch()
            with self.assertRaisesRegex(RuntimeErrorDetail, 'active.lock'):
                self.batch(other, pin)
            self.assertFalse((self.root / 'active.lock').exists())
            (other / 'active.lock').unlink()
            (other / 'log').touch()
            with self.assertRaisesRegex(RuntimeErrorDetail, 'changed since preview'):
                self.batch(other, pin)
            self.assertTrue(self.root.exists())
            self.assertTrue(other.exists())

    def test_batch_stops_on_changed_retained_bytes_and_keeps_unattempted_root(self):
        other = self.second()
        with patch.object(retire, 'run_verifier', return_value={'ok': True, 'output': ['Evidence pack verified']}):
            pin = self.batch(other)['planSha256']
            original = retire.remove_tree
            def changed(root, lock):
                original(root, lock)
                (self.pack / 'runtime/cyc-z-second/runtime.json').write_bytes(b'changed')
            with patch.object(retire, 'remove_tree', side_effect=changed):
                with self.assertRaisesRegex(RuntimeErrorDetail, 'retained pack file differs'):
                    self.batch(other, pin)
        self.assertTrue(other.exists())
        self.assertFalse((other / 'active.lock').exists())
        self.assertIn('removed 1/2', self.log.read_text())

    def tearDown(self):
        for base, _, names in os.walk(self.tmp.name):
            for name in names:
                os.chmod(Path(base) / name, stat.S_IWRITE)
        self.tmp.cleanup()

    def build_pack(self, omit=(), extra=None, listed=()):
        """A campaign pack layout as evidence-pack capture writes it, holding runtime/<name>/ copies.

        listed: (retainedPath, data) entries added to the manifest only, without writing a file."""
        files = {f'runtime/{self.root.name}/runtime.json': (self.root / 'runtime.json').read_bytes()}
        files.update({f'runtime/{self.root.name}/{path}': data for path, data in self.evidence.items() if path not in omit})
        files.update(extra or {})
        entries = []
        for path, data in files.items():
            (self.pack / path).parent.mkdir(parents=True, exist_ok=True)
            (self.pack / path).write_bytes(data)
            entries.append({'sourcePath': 'workspace/' + path, 'retainedPath': path, 'role': 'runtime-record',
                            'bytes': len(data), 'sha256': digest(data), 'modifiedUtc': '2026-12-14T12:00:00.0000000Z'})
        for path, data in listed:
            entries.append({'sourcePath': 'workspace/' + path, 'retainedPath': path, 'role': 'runtime-record',
                            'bytes': len(data), 'sha256': digest(data), 'modifiedUtc': '2026-12-14T12:00:00.0000000Z'})
        manifest = {'schemaVersion': 1, 'toolVersion': 1, 'checkpoint': 'cyc-test', 'capturedAtUtc': '2026-12-14T12:00:00Z',
                    'source': {'commit': 'a' * 40, 'tree': 'b' * 40, 'branch': 'main', 'worktreeClean': True},
                    'runtimeSources': [], 'tests': {'groups': [], 'suites': 0, 'tests': 0, 'failures': 0, 'errors': 0, 'skipped': 0},
                    'files': entries, 'jars': []}
        data = json.dumps(manifest, indent=2).encode()
        (self.pack / 'manifest.json').write_bytes(data)
        (self.pack / 'manifest.sha256').write_bytes(f'{digest(data)}  manifest.json\r\n'.encode())

    def retire(self, mode='apply', pack=True, sha256=None, **extra):
        pack = str(self.pack / 'manifest.json') if pack is True else (pack or None)
        values = {'pack': pack, 'records': str(self.records),
                  'log': str(self.log), 'reason': 'Campaign done; evidence in the pack.', 'expected_sha256': sha256, **extra}
        return retire.retire(mode, str(self.root), **values)

    def junction(self, link, target):
        subprocess.run(['cmd', '/d', '/c', 'mklink', '/J', str(link), str(target)], check=True, capture_output=True)

    def shared_instance(self):
        """A folder outside the runtime and the pack, standing for files the retirement must never touch."""
        outside = Path(self.tmp.name).resolve() / 'shared-instance'
        (outside / 'nested').mkdir(parents=True)
        (outside / 'owner.dat').write_bytes(b'not ours')
        (outside / 'nested/world.dat').write_bytes(b'not ours either')
        return outside

    def assertUntouched(self, outside):
        self.assertEqual(b'not ours', (outside / 'owner.dat').read_bytes())
        self.assertEqual(b'not ours either', (outside / 'nested/world.dat').read_bytes())

    def files(self):
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob('*') if p.is_file())

    def assertRefused(self, message, mode='apply', **extra):
        before = self.files()
        with self.assertRaises(RuntimeErrorDetail) as caught:
            self.retire(mode, **extra)
        self.assertIn('Retire refused, nothing was removed', str(caught.exception))
        self.assertIn(message, str(caught.exception))
        self.assertEqual(before, self.files())
        self.assertFalse((self.records / self.root.name).exists())
        self.assertFalse(self.log.exists())
        return str(caught.exception)

    def capture_installation(self, success=True):
        """Exercise the real pack producer and the retirement consumer together."""
        repo = self.workspace / 'project'
        repo.mkdir()
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Fixture',
                        '-c', 'user.email=test@example.invalid', 'commit', '--allow-empty', '-qm', 'fixture'], check=True)
        self.pack = self.workspace / 'validation' / 'automatic'
        spec = self.workspace / 'capture.json'
        write_json(spec, dict(schemaVersion=1, checkpoint='fixture', baseDirectory='..',
                              sourceRepository='workspace/project', outputDirectory='workspace/validation/automatic',
                              runtimeInstallations=[self.root.name]))
        run = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                              str(retire.VERIFIER), 'capture', '-Spec', str(spec)], capture_output=True)
        self.assertEqual(success, run.returncode == 0, run.stdout + run.stderr)
        return run.stderr

    def test_automatic_pack_survives_retirement(self):
        self.capture_installation()
        self.assertEqual('verified', self.retire('plan')['packVerification'])
        self.assertEqual({'before': 'verified', 'after': 'verified'}, self.retire()['packVerification'])
        for path, data in self.evidence.items():
            self.assertEqual(data, (self.pack / 'runtime' / self.root.name / path).read_bytes())

    def test_new_session_invalidates_automatic_pack_for_retirement(self):
        self.capture_installation()
        (self.root / 'evidence/another.log').write_bytes(b'new session')
        self.assertRefused('lacks or differs')

    def test_automatic_pack_refuses_junction_in_evidence(self):
        outside = self.shared_instance()
        link = self.root / 'evidence/linked'
        self.junction(link, outside)
        try:
            self.assertIn(b'Linked runtime evidence', self.capture_installation(success=False))
            self.assertFalse(self.pack.exists())
            self.assertUntouched(outside)
        finally:
            link.rmdir()

    def test_plan_then_apply_retires_and_logs(self):
        files, size = len(self.files()), sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file())
        record = (self.root / 'runtime.json').read_bytes()
        plan = self.retire('plan', sha256=digest(record).lower())
        self.assertEqual('plan', plan['status'])
        self.assertEqual('verified', plan['packVerification'])
        self.assertEqual((files, size), (plan['wouldRemove']['files'], plan['wouldRemove']['bytes']))
        self.assertEqual(f'runtime/{self.root.name}/', plan['wouldRemove']['pack']['prefix'])
        self.assertTrue(self.root.is_dir())
        self.assertFalse(self.records.exists() or self.log.exists())

        result = self.retire('apply')
        self.assertEqual('retired', result['status'], result)
        self.assertEqual({'before': 'verified', 'after': 'verified'}, result['packVerification'])
        self.assertFalse(self.root.exists())
        self.assertEqual(record, (self.records / self.root.name / 'runtime.json').read_bytes())
        self.assertTrue((self.records / self.root.name / 'profile.json').is_file())
        log = self.log.read_text(encoding='utf-8')
        self.assertIn(f'Files / bytes removed: {files}, {size}', log)
        self.assertIn('Campaign done; evidence in the pack.', log)
        self.assertIn('before verified; after verified', log)
        self.assertIn(str(self.pack / 'manifest.json'), log)

    def test_a_never_launched_runtime_needs_no_pack(self):
        for path in self.evidence:
            (self.root / path).unlink()
        result = self.retire(pack=False)
        self.assertEqual('retired', result['status'])
        self.assertIn('no pack', self.log.read_text(encoding='utf-8'))

    def test_refuses_evidence_without_a_pack(self):
        self.assertRefused('name its owning pack with --pack', pack=False)

    def test_refuses_a_folder_the_tool_did_not_prepare(self):
        manifest = dict(self.manifest, root=str(self.root.parent / 'elsewhere'))
        write_json(self.root / 'runtime.json', manifest)
        self.assertRefused('not one this tool wrote for this folder')
        write_json(self.root / 'runtime.json', self.manifest)
        (self.root / 'profile.json').unlink()
        self.assertRefused('profile.json is missing')

    def test_refuses_a_runtime_json_other_than_the_recorded_one(self):
        self.assertRefused('differs from the one recorded at its prepare', mode='plan', sha256='0' * 64)

    def test_refuses_an_existing_lock_or_preparation_marker(self):
        lock = self.root / 'active.lock'
        lock.write_text('{"token": "someone"}')
        for mode in ('plan', 'apply'):
            self.assertRefused('active.lock is present', mode=mode)
        self.assertEqual('{"token": "someone"}', lock.read_text())
        lock.unlink()
        (self.root / 'preparing.json').write_text('{}')
        self.assertRefused('preparing.json is present')
        self.assertFalse(lock.exists())

    def test_refuses_while_a_process_names_the_folder(self):
        child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', str(self.root)],
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            with patch.object(retire, 'read_processes', self.read_processes):
                self.assertRefused(f'python.exe {child.pid}')
            self.assertIsNone(child.poll(), 'the check must not stop anything')
        finally:
            child.kill()
            child.wait(10)

    def test_a_java_process_without_a_command_line_is_read_again(self):
        unreadable = [{'pid': 22, 'parent': 1, 'name': 'java.exe', 'created': 5, 'path': None, 'commandLine': None}]
        other = {**unreadable[0], 'pid': 30}
        named = {**unreadable[0], 'commandLine': f'java @{self.root}\\client.args'}
        plain = {**unreadable[0], 'pid': 40, 'commandLine': 'java Main'}
        # Ended meanwhile; readable meanwhile; and a later program that is unreadable in its turn is not followed.
        for readings, expected in (([unreadable + [plain], unreadable, [other]], [plain]),
                                   ([unreadable, [named, other]], [named])):
            with patch.object(retire, 'read_processes', side_effect=readings) as read, \
                    patch.object(retire.time, 'sleep') as sleep:
                self.assertEqual(expected, retire.list_processes())
            self.assertEqual((len(readings), len(readings) - 1), (read.call_count, sleep.call_count))
        with patch.object(retire, 'read_processes', return_value=unreadable) as read, patch.object(retire.time, 'sleep'):
            self.assertRefused('java.exe 22 (its command line cannot be read)')
        self.assertEqual(5, read.call_count)

    def test_process_check_skips_callers_and_unrelated_paths(self):
        root = self.root
        table = [{'pid': 10, 'parent': 1, 'name': 'pwsh.exe', 'created': 1, 'path': None,
                  'commandLine': f'host-run -Command "py runtime.py retire apply --root {root}"'},
                 {'pid': 11, 'parent': 10, 'name': 'py.exe', 'created': 2, 'path': None, 'commandLine': f'py --root {root}'},
                 {'pid': 20, 'parent': 1, 'name': 'java.exe', 'created': 3, 'path': None,
                  'commandLine': f'java -Dx={root.parent / (root.name + "-other")} Main'},
                 {'pid': 21, 'parent': 1, 'name': 'java.exe', 'created': 4, 'path': None,
                  'commandLine': f'java @{root}\\server.args'},
                 {'pid': 22, 'parent': 1, 'name': 'javaw.exe', 'created': 5, 'path': None, 'commandLine': None},
                 {'pid': 23, 'parent': 1, 'name': 'System', 'created': 0, 'path': None, 'commandLine': None}]
        self.assertEqual(['java.exe 21', 'javaw.exe 22 (its command line cannot be read)'],
                         retire.processes_naming(root, table, own_pid=11))
        # A parent created after its child reused the PID; it is not a caller.
        table[0]['created'] = 9
        self.assertIn('pwsh.exe 10', retire.processes_naming(root, table, own_pid=11))

    def test_refuses_a_reparse_point_on_the_path(self):
        outside = Path(self.tmp.name).resolve() / 'shared-instance'
        outside.mkdir()
        (outside / 'owner.dat').write_bytes(b'not ours')
        junction = self.root / 'client/saves'
        subprocess.run(['cmd', '/d', '/c', 'mklink', '/J', str(junction), str(outside)], check=True, capture_output=True)
        try:
            self.assertRefused('reparse points')
            self.assertTrue((outside / 'owner.dat').is_file())
        finally:
            os.rmdir(junction)

    def test_refuses_a_pack_that_lacks_an_evidence_file(self):
        missing = sorted(self.evidence)[0]
        self.build_pack(omit={missing})
        self.assertIn(missing, self.assertRefused('lacks or differs for 1 of'))

    def test_refuses_a_pack_without_this_runtime_json(self):
        write_json(self.root / 'runtime.json', dict(self.manifest, note='refreshed after the pack'))
        self.assertRefused("holds no byte-equal copy of this runtime's runtime.json")

    def test_refuses_retained_bytes_that_differ_from_the_pack_manifest(self):
        path = self.pack / 'runtime' / self.root.name / sorted(self.evidence)[0]
        path.write_bytes(path.read_bytes().upper())
        self.assertRefused('retained pack file differs')

    def test_refuses_a_changed_pack_manifest(self):
        manifest = self.pack / 'manifest.json'
        manifest.write_bytes(manifest.read_bytes() + b' ')
        self.assertRefused('does not match its manifest.sha256')

    def test_refuses_when_the_evidence_pack_verifier_fails(self):
        (self.pack / 'stray.txt').write_text('not in the manifest')
        self.assertIn('Unexpected file', self.assertRefused('evidence-pack verifier failed'))

    def test_a_pack_that_fails_after_the_removal_fails_the_command(self):
        answers = [{'ok': True, 'output': ['Evidence pack verified']}, {'ok': False, 'output': ['Retained file is missing']}]
        with patch.object(retire, 'run_verifier', side_effect=answers):
            result = self.retire()
        self.assertEqual('failed', result['status'])
        self.assertIn('no longer verifies', result['error'])
        self.assertFalse(self.root.exists())
        self.assertIn('after FAILED: Retained file is missing', self.log.read_text(encoding='utf-8'))

    def test_without_the_verifier_the_result_says_to_verify_by_hand(self):
        with patch.object(retire, 'VERIFIER', Path(self.tmp.name) / 'absent.ps1'):
            result = self.retire('plan')
        self.assertIn('verify the pack by hand', result['packVerification'])

    def test_refuses_conflicting_records_and_paths_inside_the_runtime(self):
        kept = self.records / self.root.name
        kept.mkdir(parents=True)
        (kept / 'runtime.json').write_text('{}')
        before = self.files()
        with self.assertRaisesRegex(RuntimeErrorDetail, 'a different runtime.json is already kept'):
            self.retire()
        self.assertEqual(before, self.files())
        (kept / 'runtime.json').unlink()
        kept.rmdir()
        self.assertRefused('log overlaps the runtime folder', log=str(self.root / 'retire.md'))
        self.assertRefused('evidence pack overlaps the runtime folder', pack=str(self.root / 'evidence/manifest.json'))

    def test_a_junction_made_during_the_pack_verify_refuses_the_removal(self):
        outside = self.shared_instance()
        junction = self.root / 'client/saves'
        real = retire.verify_pack

        def verify(coverage, stage):
            if stage == 'before':
                self.junction(junction, outside)
            return real(coverage, stage)
        try:
            with patch.object(retire, 'verify_pack', side_effect=verify):
                with self.assertRaises(RuntimeErrorDetail) as caught:
                    self.retire()
            self.assertIn('Retire refused, nothing was removed', str(caught.exception))
            self.assertIn('a link or reparse point appeared under the runtime', str(caught.exception))
            self.assertUntouched(outside)
            self.assertTrue((self.root / 'runtime.json').is_file())
            self.assertTrue((self.root / 'server/runtime-test/level.dat').is_file())
            self.assertFalse((self.root / 'active.lock').exists() or self.log.exists())
        finally:
            os.rmdir(junction)

    def test_a_junction_made_just_before_the_removal_stops_it_without_entering(self):
        outside = self.shared_instance()
        junction = self.root / 'client/saves'
        real = retire.remove_tree

        def remove(root, lock):
            # After every check and the records copy, before the first deletion.
            self.junction(junction, outside)
            return real(root, lock)
        try:
            with patch.object(retire, 'remove_tree', side_effect=remove):
                with self.assertRaises(RuntimeErrorDetail) as caught:
                    self.retire()
            self.assertIn('Removal incomplete', str(caught.exception))
            self.assertIn('so the removal stopped before it', str(caught.exception))
            self.assertUntouched(outside)
            self.assertTrue(junction.exists(), 'the junction itself is left for inspection')
            self.assertTrue((self.root / 'active.lock').is_file())
            self.assertIn('INCOMPLETE', self.log.read_text(encoding='utf-8'))
        finally:
            os.rmdir(junction)

    def test_remove_tree_never_enters_a_junction(self):
        outside = self.shared_instance()
        lock = self.root / 'active.lock'
        lock.write_text('{}')
        self.junction(self.root / 'aaa-first', outside)
        try:
            with self.assertRaisesRegex(RuntimeErrorDetail, 'a link or reparse point appeared under the runtime'):
                retire.remove_tree(self.root, lock)
            self.assertUntouched(outside)
        finally:
            os.rmdir(self.root / 'aaa-first')

    def test_refuses_records_or_a_log_inside_the_pack_folder(self):
        for mode in ('plan', 'apply'):
            self.assertRefused('records folder overlaps the evidence pack folder', mode=mode,
                               records=str(self.pack / 'retired'))
            self.assertRefused('log overlaps the evidence pack folder', mode=mode, log=str(self.pack / 'retire.md'))
        self.assertFalse((self.pack / 'retired').exists() or (self.pack / 'retire.md').exists())

    def test_refuses_retained_paths_outside_the_pack_even_without_the_verifier(self):
        outside = self.shared_instance()
        self.junction(self.pack / 'linked', outside)
        try:
            with patch.object(retire, 'VERIFIER', Path(self.tmp.name) / 'absent.ps1'):
                for path in ('../shared-instance/owner.dat', 'runtime/../../shared-instance/owner.dat',
                             'C:/Windows/win.ini', '/Windows/win.ini', 'runtime\\x.txt', 'runtime//x.txt',
                             'linked/owner.dat'):
                    self.build_pack(listed=[(path, b'not ours')])
                    for mode in ('plan', 'apply'):
                        self.assertIn(repr(path), self.assertRefused('retained path outside the pack folder', mode=mode))
            self.assertUntouched(outside)
        finally:
            os.rmdir(self.pack / 'linked')

    def test_a_failed_record_copy_leaves_no_partial_record(self):
        kept = self.records / self.root.name
        before = self.files()
        with patch.object(retire.os, 'fsync', side_effect=OSError('simulated full disk')):
            with self.assertRaisesRegex(RuntimeErrorDetail, 'Retire refused, nothing was removed: simulated full disk'):
                self.retire()
        self.assertEqual(before, self.files())
        self.assertEqual([], [p.name for p in kept.iterdir()] if kept.exists() else [])
        self.assertFalse((self.root / 'active.lock').exists() or self.log.exists())
        # A later attempt is not blocked by a truncated runtime.json.
        self.assertEqual('retired', self.retire()['status'])
        self.assertEqual(['profile.json', 'runtime.json'], sorted(p.name for p in kept.iterdir()))

    def test_refuses_a_log_whose_folder_cannot_be_created(self):
        blocker = self.log.parent
        blocker.parent.mkdir(parents=True, exist_ok=True)
        blocker.write_text('a file where the log folder should be')
        for mode in ('plan', 'apply'):
            self.assertRefused('the log folder cannot be created', mode=mode)
        self.assertEqual('a file where the log folder should be', blocker.read_text())

    def test_a_log_that_fails_after_the_removal_fails_the_command_clearly(self):
        stderr = io.StringIO()
        with patch.object(retire, 'append_log', side_effect=PermissionError('the log is locked')), \
                contextlib.redirect_stderr(stderr):
            result = self.retire()
        self.assertFalse(self.root.exists())
        self.assertEqual('failed', result['status'])
        self.assertIn('The runtime was removed, but its log entry could not be written', result['error'])
        self.assertIn('the log is locked', result['logError'])
        self.assertIn('The runtime was removed, but its log entry could not be written', stderr.getvalue())
        self.assertTrue((self.records / self.root.name / 'runtime.json').is_file())

    def test_writes_no_lock_into_a_folder_it_cannot_identify(self):
        with patch.object(retire, 'take_lock', wraps=retire.take_lock) as take:
            self.assertRefused('differs from the one recorded at its prepare', sha256='0' * 64)
            (self.root / 'profile.json').unlink()
            self.assertRefused('profile.json is missing')
            take.assert_not_called()
            write_json(self.root / 'profile.json', {'schema': 1, 'minecraft': '1.12.2'})
            self.assertEqual('retired', self.retire()['status'])
            take.assert_called_once()

    def test_refuses_a_folder_outside_a_runtime_parent(self):
        other = self.workspace / 'validation' / 'not-a-runtime'
        other.mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'not a runtime/<name> folder'):
            retire.retire('plan', str(other), None, str(self.records), str(self.log), 'reason')

    def test_entry_point_plans_under_python_isolated_mode(self):
        run = subprocess.run([sys.executable, '-I', str(TOOL / 'runtime.py'), 'retire', 'plan', '--root', str(self.root),
                              '--pack', str(self.pack / 'manifest.json'), '--records', str(self.records),
                              '--log', str(self.log), '--reason', 'done'],
                             cwd=self.tmp.name, capture_output=True, text=True, timeout=300)
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertEqual('plan', json.loads(run.stdout)['status'])
        self.assertTrue(self.root.is_dir())
        refused = subprocess.run([sys.executable, '-I', str(TOOL / 'runtime.py'), 'retire', 'apply', '--root', str(self.root),
                                  '--records', str(self.records), '--log', str(self.log), '--reason', 'done'],
                                 cwd=self.tmp.name, capture_output=True, text=True, timeout=300)
        self.assertEqual(1, refused.returncode)
        self.assertIn('Retire refused', json.loads(refused.stderr)['error'])
        self.assertTrue(self.root.is_dir())


if __name__ == '__main__':
    unittest.main()
