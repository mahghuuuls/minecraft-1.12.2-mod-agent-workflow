import contextlib
import hashlib
import io
import json
import os
import random
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import space_saver


def tree(folder):
    return {path.relative_to(folder).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in folder.rglob('*') if path.is_file()}


class SpaceSaverTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        # The real path: Windows may hand out a short 8.3 name.
        self.root = Path(temp.name).resolve()
        (self.root / 'AGENTS.md').write_text('x')
        self.work = self.root / 'workspace'
        (self.work / 'documentation').mkdir(parents=True)
        self.store = self.work / space_saver.ARCHIVES
        for name in ('one', 'two'):
            self.file(f'runtime/{name}/mods/big.jar', b'same' * 5000)
            self.file(f'runtime/{name}/logs/latest.log', name.encode() * 100)
        self.processes = patch.object(space_saver, 'list_processes', return_value=[])
        self.processes.start()
        self.addCleanup(self.processes.stop)

    def file(self, name, data=b'data'):
        path = self.work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        os.utime(path, ns=(1_600_000_000_000_000_000, 1_600_000_000_123_456_700))
        return path

    def run_tool(self, command, *extra):
        self.out = io.StringIO()
        args = [command, *extra] if command == 'restore' else [command, '--workspace', str(self.work), *extra]
        with contextlib.redirect_stdout(self.out), contextlib.redirect_stderr(self.out):
            return space_saver.main(args)

    def apply(self, *extra):
        return self.run_tool('apply', '--reason', 'test', *extra)

    def test_selective_preview_and_guards(self):
        name = 'runtime/one/mods/big.jar'
        target = self.work / name
        witness = self.file('dependencies/input.jar', target.read_bytes())
        row = dict(path=name, kind='duplicate', reason='retired run', witness='dependencies/input.jar',
                   sha256=space_saver.digest(target), bytes=target.stat().st_size)
        plan = dict(workspace=str(self.work), checkpoint='submission', ownership='test', references='none',
                    recovery='verified copy', files=[row])
        spec = self.root / 'selection.json'

        def run(apply=True):
            spec.write_text(json.dumps(plan))
            args = ['--apply-sha256', space_saver.digest(spec)] if apply else []
            return self.run_tool('selective', '--spec', str(spec), *args)

        self.assertEqual(0, run(False), self.out.getvalue())
        self.assertTrue(target.exists())
        self.assertNotEqual(0, self.run_tool('selective', '--spec', str(spec), '--apply-sha256', 'bad'))
        for bad in ('validation/release/out.jar', 'runtime/one/../one/mods/big.jar', 'runtime/one/manifest.json'):
            self.file(bad, target.read_bytes())
            row['path'] = bad
            self.assertNotEqual(0, run())
        row['path'] = name
        for guard in ('active.lock', 'ACTIVE.LOCK', 'manifest.sha256', '.git'):
            lock = self.file('runtime/one/' + guard)
            self.assertNotEqual(0, run())
            lock.unlink()
        witness.write_bytes(b'changed')
        self.assertNotEqual(0, run())
        witness.write_bytes(target.read_bytes())
        self.assertEqual(0, run(), self.out.getvalue())
        self.assertFalse(target.exists())
        self.assertTrue(witness.exists())
        self.assertTrue((self.work / 'runtime/two/mods/big.jar').exists())

    def test_inventory_is_read_only_and_counts_retained_groups(self):
        self.file('dependency-manager/evidence/run/view/client/mods/one.jar', b'x' * 321)
        self.file('validation/cleanup/old/data.zip', b'y' * 912)
        self.file('inputs/job/launch.out', b'z' * 765)
        before = tree(self.work)
        self.assertEqual(0, self.run_tool('inventory'))
        self.assertEqual(before, tree(self.work))
        output = self.out.getvalue()
        self.assertIn('dependency-manager/evidence [JARs]', output)
        self.assertIn('validation/cleanup/old [ZIPs]', output)
        self.assertIn('inputs [logs]', output)
        self.assertIn(f'Total scanned: {sum(len(item[0]) for item in before.values())} bytes', output)

    def test_inventory_flags_incomplete_measurement(self):
        with patch.object(os, 'scandir', side_effect=PermissionError('unreadable')):
            self.assertEqual(3, self.run_tool('inventory'))
        self.assertIn('INCOMPLETE', self.out.getvalue())

    def test_regions_use_deflate_only_for_smaller_payloads_and_restore_exactly(self):
        prefix = 'server/world/region/'
        padded = b'chunk' + bytes(4096 * 512)
        noise = random.Random(37).randbytes(65536)
        for name in ('one', 'two'):
            self.file(f'runtime/{name}/{prefix}r.0.1.mca', padded)
            self.file(f'runtime/{name}/{prefix}r.1.0.MCA', padded + name.encode())
            self.file(f'runtime/{name}/{prefix}r.1.1.mca', noise)
            self.file(f'runtime/{name}/{prefix}r.2.0.mca', b'')
            self.file(f'runtime/{name}/untouched.zip', padded + b'zip')
        expected = tree(self.work / 'runtime')
        self.assertEqual(0, self.apply(), self.out.getvalue())
        self.assertEqual(0, self.run_tool('verify'))
        methods = {}
        for path in space_saver.archives(self.store):
            record = space_saver.read_map(path)
            with zipfile.ZipFile(path) as archive:
                for entry in archive.infolist():
                    if entry.filename.startswith('o/'):
                        key = entry.filename[2:]
                        self.assertNotIn(key, methods)
                        methods[key] = entry.compress_type
                        if entry.compress_type == zipfile.ZIP_DEFLATED:
                            self.assertLess(entry.compress_size, entry.file_size)
            self.assertEqual(0, self.run_tool('restore', '--archive', str(path),
                                             '--to', str(self.root / 'trial' / record['folder'])))
        for payload in (padded, padded + b'one', padded + b'two'):
            self.assertEqual(zipfile.ZIP_DEFLATED, methods[hashlib.sha256(payload).hexdigest()])
        for payload in (noise, b'', padded + b'zip'):
            self.assertEqual(zipfile.ZIP_STORED, methods[hashlib.sha256(payload).hexdigest()])
        self.assertEqual(expected, tree(self.root / 'trial/runtime'))

    def test_font_cache_compression_preserves_distinct_variants(self):
        for name in ('one', 'two'):
            self.file(f'runtime/{name}/cache/kirino/mcttf_fonts/font.bin',
                      b'font-data' * 32768 + name.encode())
        expected = tree(self.work / 'runtime')
        self.assertEqual(0, self.apply(), self.out.getvalue())
        self.assertEqual(0, self.run_tool('verify'))
        for path in space_saver.archives(self.store):
            record = space_saver.read_map(path)
            key = record['files']['cache/kirino/mcttf_fonts/font.bin'][0]
            with zipfile.ZipFile(path) as archive:
                entry = archive.getinfo('o/' + key)
                codec = zipfile.ZIP_BZIP2 if zipfile.bz2 else zipfile.ZIP_DEFLATED
                self.assertEqual(codec, entry.compress_type)
                self.assertLess(entry.compress_size, entry.file_size)
            self.assertEqual(0, self.run_tool('restore', '--archive', str(path),
                                             '--to', str(self.root / 'trial' / record['folder'])))
        self.assertEqual(expected, tree(self.root / 'trial/runtime'))
        self.assertEqual(zipfile.ZIP_DEFLATED, space_saver.compression('unknown.bin'))
        self.assertEqual(zipfile.ZIP_STORED, space_saver.compression('mods/example.jar'))
        with patch.object(zipfile, 'bz2', None):
            self.assertEqual(zipfile.ZIP_DEFLATED, space_saver.compression('mcttf_fonts/font.bin'))

    def test_plan_does_not_promise_a_bound_for_same_name_and_size(self):
        self.file('runtime/one/variant.bin', b'first')
        self.file('runtime/two/variant.bin', b'other')
        self.assertEqual(0, self.run_tool('plan'))
        self.assertIn('higher or lower', self.out.getvalue())
        self.assertEqual(0, self.apply())
        self.assertEqual(0, self.run_tool('verify'))
        keys = {space_saver.read_map(p)['files']['variant.bin'][0]
                for p in space_saver.archives(self.store)}
        self.assertEqual(2, len(keys))

    def test_plan_changes_nothing(self):
        before = tree(self.work)
        self.assertEqual(0, self.run_tool('plan'))
        self.assertEqual(before, tree(self.work))
        self.assertIn('runtime/one', self.out.getvalue())

    def test_apply_stores_a_shared_file_once_and_restores_both_folders(self):
        (self.work / 'runtime/one/saves/empty').mkdir(parents=True)
        os.chmod(self.work / 'runtime/two/mods/big.jar', 0o444)
        before = {name: tree(self.work / 'runtime' / name) for name in ('one', 'two')}
        self.assertEqual(0, self.apply(), self.out.getvalue())
        self.assertEqual([], list((self.work / 'runtime').iterdir()))
        first, second = space_saver.archives(self.store)
        with zipfile.ZipFile(second) as archive:
            self.assertEqual(2, len(archive.namelist()))  # its own log and the map, not the shared jar
        for archive, name in ((first, 'one'), (second, 'two')):
            target = self.root / f'back-{name}'
            self.assertEqual(0, self.run_tool('restore', '--archive', str(archive), '--to', str(target)), self.out.getvalue())
            self.assertEqual(before[name], tree(target))
        self.assertTrue((self.root / 'back-one/saves/empty').is_dir())
        self.assertEqual(0, self.run_tool('verify'))
        self.assertIn('Reason: test', (self.store / 'log.md').read_text())

    def test_paths_over_260_characters(self):
        deep = self.work / 'runtime/one' / '/'.join(['d' * 60] * 5)
        os.makedirs(space_saver.long(deep))
        with open(space_saver.long(deep / 'f.txt'), 'wb') as stream:
            stream.write(b'deep')
        self.assertEqual(0, self.apply(), self.out.getvalue())
        target = self.root / 'back'
        archive = next(self.store.glob('*-runtime-one.zip'))
        self.assertEqual(0, self.run_tool('restore', '--archive', str(archive), '--to', str(target)), self.out.getvalue())
        with open(space_saver.long(target / deep.relative_to(self.work / 'runtime/one') / 'f.txt'), 'rb') as stream:
            self.assertEqual(b'deep', stream.read())

    def test_keeps_what_must_stay(self):
        self.file('runtime/locked/active.lock')
        self.file('validation/staging/repo/.git/HEAD')
        self.file('validation/staging/pack/manifest.sha256')
        self.file('validation/implementation/IMP-001/result.json')
        self.assertEqual(3, self.apply('--keep', 'runtime/two'))
        for name in ('runtime/locked', 'validation/staging/repo', 'validation/staging/pack', 'runtime/two',
                     'validation/implementation/IMP-001'):
            self.assertTrue((self.work / name).is_dir(), name)
        self.assertFalse((self.work / 'runtime/one').exists())
        self.assertEqual(0, self.apply('--keep', 'runtime/two', '--keep', 'validation/staging', '--accept-lock', 'runtime/locked'))
        self.assertFalse((self.work / 'runtime/locked').exists())

    def junction(self, name, target):
        link = self.work / name
        link.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], check=True, capture_output=True)

    @unittest.skipUnless(os.name == 'nt', 'junctions are a Windows feature')
    def test_a_junction_at_the_top_is_never_followed(self):
        outside = self.root / 'outside'
        for name in ('one/a.txt', 'mod/.git/HEAD', 'mod/.gradle/x.bin', 'build/classes/A.class'):
            (outside / name).parent.mkdir(parents=True, exist_ok=True)
            (outside / name).write_text('keep')
        self.junction('runtime/foo', outside / 'one')
        self.junction('validation/staging', outside)
        self.junction('project/linked', outside / 'mod')
        self.file('project/mod/.gitignore', b'build/\n.gradle/\n')
        subprocess.run(['git', 'init', '-q', str(self.work / 'project/mod')], check=True)
        self.junction('project/mod/build', outside / 'build')
        before = tree(outside)
        self.apply()
        self.assertEqual(before, tree(outside))
        self.assertFalse((self.work / 'runtime/one').exists())
        self.assertEqual(2, self.run_tool('plan', '--also', 'validation/staging/one'))

    @unittest.skipUnless(os.name == 'nt', 'junctions are a Windows feature')
    def test_a_junction_stops_the_folder_and_its_target_is_untouched(self):
        outside = self.root / 'outside'
        outside.mkdir()
        (outside / 'keep.txt').write_text('keep')
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(self.work / 'runtime/one/link'), str(outside)],
                       check=True, capture_output=True)
        self.assertEqual(3, self.apply())
        self.assertTrue((self.work / 'runtime/one/mods/big.jar').is_file())
        self.assertTrue((outside / 'keep.txt').is_file())

    @unittest.skipUnless(os.name == 'nt', 'an open file blocks a folder rename only on Windows')
    def test_an_open_file_keeps_the_folder(self):
        with open(self.work / 'runtime/one/logs/latest.log', 'rb'), patch.object(space_saver.time, 'sleep'):
            self.assertEqual(3, self.apply())
        self.assertTrue((self.work / 'runtime/one/logs/latest.log').is_file())
        self.assertFalse((self.work / 'runtime/two').exists())

    def test_a_process_that_names_the_folder_keeps_it(self):
        process = {'pid': 1, 'parent': 0, 'created': 0, 'name': 'java.exe', 'path': None,
                   'commandLine': f"java -Droot={self.work / 'runtime/one'}"}
        with patch.object(space_saver, 'list_processes', return_value=[process]):
            self.assertEqual(3, self.apply())
        self.assertTrue((self.work / 'runtime/one').is_dir())

    def test_a_bad_archive_copy_removes_nothing(self):
        before = tree(self.work / 'runtime')
        with patch.object(space_saver, 'member_digest', return_value='0' * 64):
            self.assertEqual(3, self.apply())
        self.assertEqual(before, tree(self.work / 'runtime'))
        self.assertEqual([], [path for path in self.store.iterdir() if path.name != 'log.md'])

    def test_a_full_disk_removes_nothing(self):
        before = tree(self.work / 'runtime')
        with patch.object(space_saver.shutil, 'disk_usage') as usage:
            usage.return_value.free = 10
            self.assertEqual(3, self.apply())
            self.assertEqual(0, self.run_tool('plan'))
        self.assertIn('WARNING', self.out.getvalue())
        self.assertEqual(before, tree(self.work / 'runtime'))

    def test_an_interrupted_removal_finishes_on_the_next_run(self):
        before = tree(self.work / 'runtime/one')
        real, calls = os.unlink, []

        def fail_second(path, *args, **kwargs):
            if '.space-saver' in str(path) and '.part' not in str(path):
                calls.append(path)
                if len(calls) >= 2:
                    raise PermissionError('busy')
            return real(path, *args, **kwargs)
        with patch.object(space_saver.os, 'unlink', fail_second), patch.object(space_saver.time, 'sleep'):
            self.assertEqual(3, self.apply('--keep', 'runtime/two'))
        self.assertIn('partly removed', self.out.getvalue())
        self.assertTrue((self.work / 'runtime/one.space-saver').is_dir())
        self.assertEqual(0, self.apply(), self.out.getvalue())
        self.assertEqual([], list((self.work / 'runtime').iterdir()))
        self.assertEqual(2, len(space_saver.archives(self.store)))
        target = self.root / 'back'
        self.run_tool('restore', '--archive', str(space_saver.archives(self.store)[0]), '--to', str(target))
        self.assertEqual(before, tree(target))

    def test_verify_reports_damage_and_a_missing_archive(self):
        self.apply()
        first, second = space_saver.archives(self.store)
        first.rename(self.root / 'gone.zip')
        self.assertEqual(3, self.run_tool('verify'))
        self.assertEqual(2, self.run_tool('restore', '--archive', str(second), '--to', str(self.root / 'back')))
        self.assertFalse((self.root / 'back').exists())

    def test_refuses_protected_and_outside_folders(self):
        self.file('project/mod/a.txt')
        for value in ('project/mod', 'documentation', 'validation', '..', '.', str(self.root)):
            self.assertEqual(2, self.run_tool('plan', '--also', value), value)
        with patch.object(sys, 'stderr', io.StringIO()):
            self.assertEqual(2, space_saver.main(['plan', '--workspace', str(self.root)]))

    def test_also_archives_another_folder(self):
        self.file('validation/old/a.txt')
        self.assertEqual(0, self.apply('--also', 'validation/old'))
        self.assertFalse((self.work / 'validation/old').exists())

    def test_removes_only_ignored_build_output(self):
        mod = self.work / 'project/mod'
        self.file('project/mod/.gitignore', b'build/\n.gradle/\n')
        for name in ('build/libs/mod.jar', 'build/classes/A.class', '.gradle/x.bin', 'src/A.java', 'run/saves/w/level.dat'):
            self.file('project/mod/' + name)
        subprocess.run(['git', 'init', '-q', str(mod)], check=True)
        self.assertEqual(0, self.apply(), self.out.getvalue())
        left = {name for name in tree(mod) if not name.startswith('.git/')}
        self.assertEqual({'.gitignore', 'build/libs/mod.jar', 'src/A.java', 'run/saves/w/level.dat'}, left)

    def test_keeps_tracked_build_output(self):
        self.file('project/mod/build/classes/A.class')
        subprocess.run(['git', 'init', '-q', str(self.work / 'project/mod')], check=True)
        self.apply()
        self.assertTrue((self.work / 'project/mod/build/classes/A.class').is_file())

    def test_a_second_run_at_the_same_time_is_refused(self):
        self.store.mkdir(parents=True)
        (self.store / 'running.lock').touch()
        self.assertEqual(2, self.apply())
        self.assertTrue((self.work / 'runtime/one').is_dir())

    def test_a_damaged_earlier_archive_is_not_relied_on(self):
        self.assertEqual(0, self.apply('--keep', 'runtime/two'))
        first = space_saver.archives(self.store)[0]
        data = bytearray(first.read_bytes())
        data[data.index(b'samesame') + 4] ^= 1
        first.write_bytes(data)
        before = tree(self.work / 'runtime/two')
        self.assertEqual(3, self.run_tool('verify'))
        self.assertIn(first.name, self.out.getvalue())
        self.assertEqual(0, self.apply(), self.out.getvalue())
        target = self.root / 'back'
        self.assertEqual(0, self.run_tool('restore', '--archive', str(space_saver.archives(self.store)[1]), '--to', str(target)))
        self.assertEqual(before, tree(target))

    def test_verify_names_a_deleted_last_archive(self):
        self.apply()
        space_saver.archives(self.store)[1].unlink()
        self.assertEqual(3, self.run_tool('verify'))
        self.assertIn('named in the log but missing', self.out.getvalue())

    def test_keep_covers_the_mod_repository(self):
        self.file('project/mod/.gitignore', b'build/\n')
        self.file('project/mod/build/classes/A.class')
        subprocess.run(['git', 'init', '-q', str(self.work / 'project/mod')], check=True)
        self.assertEqual(0, self.apply('--keep', 'project/mod'))
        self.assertTrue((self.work / 'project/mod/build/classes/A.class').is_file())
        self.assertIn('Kept `project/mod/build/classes`', self.out.getvalue())

    def test_only_known_build_output_goes(self):
        self.file('project/mod/.gitignore', b'build/\n')
        self.file('project/mod/build/evidence/a.txt')
        self.file('project/mod/build/tmp/checkout/.git/HEAD')
        self.file('project/mod/build/classes/A.class')
        subprocess.run(['git', 'init', '-q', str(self.work / 'project/mod')], check=True)
        self.assertEqual(0, self.apply())
        self.assertEqual(['evidence', 'tmp'], sorted(path.name for path in (self.work / 'project/mod/build').iterdir()))

    def test_an_interrupted_also_folder_finishes_with_the_same_command(self):
        self.file('validation/old/a.txt')
        (self.work / 'validation/old').rename(self.work / 'validation/old.space-saver')
        self.assertEqual(0, self.apply('--also', 'validation/old'), self.out.getvalue())
        self.assertFalse((self.work / 'validation/old.space-saver').exists())

    def test_a_leftover_never_gets_its_normal_name_back(self):
        (self.work / 'runtime/one').rename(self.work / 'runtime/one.space-saver')
        with patch.object(space_saver.shutil, 'disk_usage') as usage:
            usage.return_value.free = 10
            self.assertEqual(3, self.apply())
        self.assertFalse((self.work / 'runtime/one').exists())

    def test_a_leftover_with_other_contents_is_archived_again(self):
        self.apply('--keep', 'runtime/two')
        self.file('runtime/one.space-saver/logs/latest.log', b'new' * 100)
        self.assertEqual(0, self.apply('--keep', 'runtime/two'))
        target = self.root / 'back'
        self.run_tool('restore', '--archive', str(space_saver.archives(self.store)[1]), '--to', str(target))
        self.assertEqual(b'new' * 100, (target / 'logs/latest.log').read_bytes())

    def test_a_read_only_folder_is_removed(self):
        os.chmod(self.work / 'runtime/one/logs', 0o555)
        self.assertEqual(0, self.apply(), self.out.getvalue())

    def test_a_process_list_error_keeps_the_folder_and_the_log(self):
        with patch.object(space_saver, 'list_processes', side_effect=subprocess.TimeoutExpired('x', 60)):
            self.assertEqual(3, self.apply())
        self.assertTrue((self.work / 'runtime/one').is_dir())
        self.assertIn('Not archived `runtime/one`', (self.store / 'log.md').read_text())

    def test_a_non_latin_name_does_not_stop_a_redirected_run(self):
        self.file('runtime/b\u65e5\u672c/a.txt')
        run = subprocess.run([sys.executable, '-I', space_saver.__file__, 'apply', '--workspace', str(self.work),
                              '--reason', 'test'], capture_output=True, env={**os.environ, 'PYTHONIOENCODING': 'cp1252'})
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertEqual([], list((self.work / 'runtime').iterdir()))

    def test_a_named_superseded_pack_is_archived_but_a_nested_one_is_not(self):
        for name in ('old-pack', 'group/pack'):
            self.file(f'validation/implementation/{name}/manifest.sha256')
        self.assertEqual(0, self.apply('--also', 'validation/implementation/old-pack'))
        self.assertFalse((self.work / 'validation/implementation/old-pack').exists())
        self.assertEqual(3, self.apply('--also', 'validation/implementation/group'))
        self.assertTrue((self.work / 'validation/implementation/group/pack').is_dir())

    def test_other_files_beside_the_archives_do_not_matter(self):
        self.store.mkdir(parents=True)
        (self.store / '2024 x.zip').write_text('x')
        (self.store / '0009-old.part').write_text('x')
        self.assertEqual(0, self.apply(), self.out.getvalue())
        self.assertFalse((self.store / '0009-old.part').exists())

    def test_a_locked_log_does_not_stop_the_run(self):
        self.store.mkdir(parents=True)
        (self.store / 'log.md').mkdir()  # cannot be opened as a file
        with patch.object(space_saver.time, 'sleep'):
            self.assertEqual(3, self.apply())
        self.assertEqual([], list((self.work / 'runtime').iterdir()))
        self.assertIn('not in log.md', self.out.getvalue())

    def test_a_leftover_beside_a_new_folder_goes_first(self):
        self.file('project/mod/.gitignore', b'build/\n')
        for name in ('runtime/one.space-saver/old.txt', 'project/mod/build/classes/A.class',
                     'project/mod/build/classes.space-saver/B.class', 'validation/x/a', 'validation/x.space-saver/b'):
            self.file(name)
        subprocess.run(['git', 'init', '-q', str(self.work / 'project/mod')], check=True)
        self.assertEqual(0, self.apply('--also', 'validation/x'), self.out.getvalue())
        self.assertEqual([], list((self.work / 'runtime').iterdir()))
        self.assertEqual([], list((self.work / 'project/mod/build').iterdir()))
        self.assertEqual(['cleanup'], [path.name for path in (self.work / 'validation').iterdir()])
        self.assertEqual(5, len(space_saver.archives(self.store)))

    def test_verify_knows_the_archive_of_a_partly_removed_folder(self):
        with patch.object(space_saver, 'remove', side_effect=OSError('busy')):
            self.assertEqual(3, self.apply('--keep', 'runtime/two'))
        space_saver.archives(self.store)[0].unlink()
        self.assertEqual(3, self.run_tool('verify'))

    def test_a_foreign_zip_with_a_number_does_not_stop_a_resumed_run(self):
        self.store.mkdir(parents=True)
        with zipfile.ZipFile(self.store / '2024-backup.zip', 'w') as archive:
            archive.writestr('a.txt', 'a')
        (self.work / 'runtime/one').rename(self.work / 'runtime/one.space-saver')
        self.assertEqual(0, self.apply(), self.out.getvalue())

    def test_a_truncated_archive_is_named(self):
        self.store.mkdir(parents=True)
        (self.store / '0001-runtime-x.zip').write_bytes(b'PK')
        self.assertEqual(2, self.apply())
        self.assertIn('0001-runtime-x.zip', self.out.getvalue())
        self.assertTrue((self.work / 'runtime/one').is_dir())

    def test_plan_goes_on_after_an_unreadable_folder(self):
        real = space_saver.scan

        def scan(path):
            if path.name == 'one':
                raise PermissionError('denied')
            return real(path)
        with patch.object(space_saver, 'scan', scan):
            self.assertEqual(0, self.run_tool('plan'))
        self.assertIn('KEEP    runtime/one: denied', self.out.getvalue())
        self.assertIn('runtime/two', self.out.getvalue())


if __name__ == '__main__':
    unittest.main()
