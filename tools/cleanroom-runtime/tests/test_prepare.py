import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Its own folder: a measurement of another project must not hold these tests back (tools/quiet-time).
QUIET = tempfile.TemporaryDirectory(prefix='cleanroom-runtime-tests-quiet-')
os.environ['MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT'] = QUIET.name
os.environ['MINECRAFT_MOD_AGENT_DISK_ROOT'] = str(Path(QUIET.name) / 'disk')
from common import read_json, sha256, write_json, RuntimeErrorDetail
from prepare import prepare as prepare_runtime, MAIN, CLIENT_TWEAKER, SERVER_TWEAKER
from refresh import refresh
from session import Ownership, Session, read_manifest


def prepare(profile, workspace, name):
    # Independent profile fixtures are prepared for inspection, not a shared execution queue.
    with patch.dict(os.environ, {'MINECRAFT_MOD_AGENT_SLOT': name}):
        return prepare_runtime(profile, workspace, name)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='cleanroom-import-test-')
        self.base = Path(self.tmp.name).resolve()
        self.workspace = self.base / 'workspace'
        self.workspace.mkdir()
        self.source = self.base / 'reference'
        self.source.mkdir()
        self.lib = 'libraries/com/cleanroommc/cleanroom/0.7.14-alpha/cleanroom-0.7.14-alpha-universal.jar'
        self.serverlib = 'libraries/net/minecraft/server/1.12.2/server-1.12.2.jar'
        for name in (self.lib, self.serverlib, 'java.exe', 'client.jar'):
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(('fixture ' + name).encode())
        self.args = self.source / 'libraries/com/cleanroommc/cleanroom/0.7.14-alpha/win_args.txt'
        self.args.write_text('-cp\n' + self.lib + ';' + self.serverlib + '\n' + MAIN + '\n--tweakClass\n' + SERVER_TWEAKER + '\n')
        assets = self.source / 'assets'
        write_json(assets / 'indexes/1.12.json', {'objects': {}})
        def sha1(path):
            return hashlib.sha1(path.read_bytes()).hexdigest()
        self.pin = lambda path: {'path': str(path), 'sha256': sha256(path)}
        forge = {'version': '0.7.14-alpha', 'mainClass': MAIN, '+tweakers': [CLIENT_TWEAKER], 'requires': [{'uid': 'net.minecraft', 'equals': '1.12.2'}], 'libraries': [{'downloads': {'artifact': {'url': 'https://example.invalid/' + Path(self.lib).name, 'sha1': sha1(self.source / self.lib)}}}]}
        mc = {'libraries': [], 'mainJar': {'downloads': {'artifact': {'sha1': sha1(self.source / 'client.jar')}}}, 'assetIndex': {'id': '1.12', 'sha1': sha1(assets / 'indexes/1.12.json')}}
        metas = {'net.minecraftforge.json': forge, 'net.minecraft.json': mc, 'org.lwjgl3.json': {'libraries': []}}
        for name, value in metas.items():
            write_json(self.source / name, value)
        self.cfg = {'schema': 1, 'minecraft': '1.12.2', 'cleanroom': '0.7.14-alpha',
                    'java': self.pin(self.source / 'java.exe'),
                    'authorization': {'source': 'test fixture', 'eulaAccepted': True, 'eulaSource': 'test fixture', 'toolkitActions': True},
                    'metadata': {name: self.pin(self.source / name) for name in metas},
                    'clientJar': self.pin(self.source / 'client.jar'), 'libraryRoots': [str(self.source / 'libraries')],
                    'serverInstall': str(self.source), 'serverArgsSha256': sha256(self.args),
                    'assets': str(assets), 'protectedRoots': [str(self.source)], 'mods': [], 'files': []}
        self.profile = self.base / 'profile.json'
        (self.base / 'release').write_text('JAVA_VERSION="25.0.3"\n')

    def tearDown(self):
        self.tmp.cleanup()

    def invoke(self):
        write_json(self.profile, self.cfg)
        return prepare(self.profile, self.workspace, 'sample')

    def test_shared_bytes_are_pinned_and_isolated(self):
        import shared_inputs
        self.cfg['shareInputs'] = True
        root = Path(self.invoke()['root'])
        one = read_manifest(root)
        two = Path(prepare(self.profile, self.workspace, 'other')['root'])
        self.assertEqual(one['sharedInputs'], read_manifest(two)['sharedInputs'])
        self.assertEqual(len(one['sharedInputs']), 3)
        folder = shared_inputs.recorded(root, one)['libraries'][0]
        lib = folder / self.lib
        self.assertFalse((root / self.lib).exists())
        self.assertTrue(lib.is_file())
        self.assertIn(lib.as_posix(), (two / 'server.args').read_text())
        self.assertEqual(len(list(folder.parent.iterdir())), 3)
        with shared_inputs.pin(root, one), shared_inputs.pin(two, read_manifest(two)):
            with self.assertRaises(OSError):
                lib.write_bytes(b'drift')
            with self.assertRaises(OSError):
                lib.unlink()
        (root / 'client/options.txt').write_text('local')
        self.assertNotEqual('local', (two / 'client/options.txt').read_text())
        shared_inputs.verify(root, one)
        lib.write_bytes(b'drift')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'Shared input changed'):
            shared_inputs.verify(two, read_manifest(two))
        with self.assertRaisesRegex(RuntimeErrorDetail, 'Shared input changed'):
            prepare(self.profile, self.workspace, 'third')
        self.assertEqual(b'drift', lib.read_bytes())

    def test_missing_warm_group_cannot_spend_unreserved_bytes(self):
        import shared_inputs
        path = self.source / self.lib
        root = self.workspace / 'runtime/a'
        entries = [dict(path=self.lib, source=str(path), sha256=sha256(path))]
        first = shared_inputs.Layout(root, entries, [], True)
        first.stage({})
        second = shared_inputs.Layout(root, entries, [], True)
        self.assertEqual(second.required, 0)
        folder = first.groups['libraries'][0]
        folder.rename(self.workspace / 'parked')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'disk admission'):
            second.stage({})
        self.assertFalse(folder.exists())

    def test_parallel_publication_one_complete_winner(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        import shared_inputs
        path = self.source / self.lib
        root = self.workspace / 'runtime/a'
        group = shared_inputs.groups(root, [dict(path=self.lib, source=str(path), sha256=sha256(path))])['libraries']
        ready = Barrier(2)
        original = Path.rename
        def simultaneous(source, dest):
            ready.wait(timeout=8)
            return original(source, dest)
        with patch.object(Path, 'rename', simultaneous), ThreadPoolExecutor(2) as workers:
            results = list(workers.map(shared_inputs.publish, [group, group]))
        self.assertCountEqual([False, True], results)
        self.assertEqual([group[0]], list(group[0].parent.iterdir()))
        shared_inputs.check(group[0], group[2])

    def test_shared_rejects_links_and_unexpected_files(self):
        import shared_inputs
        self.cfg.update(shareInputs=True, runtimeMode='server')
        root = Path(self.invoke()['root'])
        manifest = read_manifest(root)
        self.assertEqual(set(manifest['sharedInputs']), {'libraries'})
        folder = shared_inputs.recorded(root, manifest)['libraries'][0]
        extra = folder / 'extra.jar'
        extra.touch()
        with self.assertRaisesRegex(RuntimeErrorDetail, 'inventory changed'):
            shared_inputs.verify(root, manifest)
        extra.unlink()
        os.link(folder / self.lib, self.base / 'linked')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'private regular file'):
            shared_inputs.verify(root, manifest)

    def test_interrupted_publication_does_not_publish_partial_inputs(self):
        import shared_inputs
        self.cfg.update(shareInputs=True, runtimeMode='server')
        with patch.object(shared_inputs.shutil, 'copyfile', side_effect=OSError('short copy')):
            with self.assertRaisesRegex(OSError, 'short copy'):
                self.invoke()
        self.assertFalse(list((self.workspace / 'runtime-inputs').iterdir()))
        self.assertTrue((self.workspace / 'runtime/sample/preparing.json').exists())
        root = Path(prepare(self.profile, self.workspace, 'retry')['root'])
        shared_inputs.verify(root, read_manifest(root))

    def test_server_only_skips_client_sources_and_refuses_pair(self):
        self.cfg.update(runtimeMode='server')
        for key in ('clientJar', 'assets', 'libraryRoots'):
            del self.cfg[key]
        self.cfg['mods'].append(dict(path='missing.jar', sides=['client']))
        self.cfg['files'].append(dict(path='missing.cfg', target='client/config/sample.cfg'))
        self.cfg['authorization'].update(clientLaunch=True, serverLaunch=True)
        root = Path(self.invoke()['root'])
        self.assertTrue((root / self.serverlib).exists())
        self.assertTrue((root / 'server/eula.txt').exists())
        for name in ('client', 'client.args', 'natives', 'assets', 'minecraft/client-1.12.2.jar'):
            self.assertFalse((root / name).exists(), name)
        for step in [dict(action='start', side='client'), dict(action='pair')]:
            with self.assertRaisesRegex(RuntimeErrorDetail, 'missing from this server-only'):
                Session(root, dict(schema=1, steps=[step]))
        Session(root, dict(schema=1, steps=[dict(action='start', side='server')]))

    def test_client_only_needs_no_server(self):
        self.cfg.update(runtimeMode='client')
        del self.cfg['serverInstall'], self.cfg['serverArgsSha256']
        root = Path(self.invoke()['root'])
        self.assertTrue((root / 'client.args').exists())
        self.assertTrue((root / 'assets/indexes/1.12.json').exists())
        for name in ['server', 'server.args', self.serverlib]:
            self.assertFalse((root / name).exists())
        with self.assertRaisesRegex(RuntimeErrorDetail, 'not been authorized'):
            Session(root, dict(schema=1, steps=[dict(action='start', side='client')]))

    def test_unknown_mode_refused(self):
        self.cfg.update(runtimeMode='auto')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'runtimeMode'):
            self.invoke()

    def test_import_copies_without_modifying_sources(self):
        before = {str(p): sha256(p) for p in self.source.rglob('*') if p.is_file()}
        result = self.invoke()
        root = Path(result['root'])
        self.assertEqual('prepared', result['status'])
        self.assertTrue((root / self.lib).is_file())
        self.assertEqual(1, (root / self.lib).stat().st_nlink)
        self.assertFalse((root / 'preparing.json').exists())
        self.assertEqual(before, {str(p): sha256(p) for p in self.source.rglob('*') if p.is_file()})
        self.assertIn('eula=true', (root / 'server/eula.txt').read_text())
        self.assertIn(str(root).replace('\\', '/'), (root / 'client.args').read_text())
        self.assertNotIn('example.invalid', (root / 'client.args').read_text())

    def test_warns_when_cleanroom_would_stop_for_its_patch_mods(self):
        self.assertEqual([], self.invoke()['warnings'])  # no launch is authorized
        shutil.rmtree(self.workspace / 'runtime')
        self.cfg['authorization'].update(clientLaunch=True, serverLaunch=True)
        fugue, scalar, early = self.source / '+Fugue-0.25.5.jar', self.source / 'Scalar Legacy-1.0.1.jar', self.source / 'early.cfg'
        for path, entry in ((fugue, 'com/cleanroommc/fugue/common/FugueLoadingPlugin.class'),
                            (scalar, 'com/cleanroommc/scalar/ScalarLoadingPlugin.class')):
            with zipfile.ZipFile(path, 'w') as jar:
                jar.writestr(entry, b'')
        both = ['client', 'server']
        for mods, config, expected in (
                ([], None, ['client: Fugue and Scalar Legacy', 'server: Fugue and Scalar Legacy']),
                ([(fugue, both), (scalar, ['server'])], None, ['client: Scalar Legacy']),
                ([(fugue, both), (scalar, both)], None, []),
                ([], 'general {\n    B:DISABLE_PATCH_MOD_CHECK=false\n}\n', ['client: Fugue', 'server: Fugue']),
                ([], 'general {\n    B:DISABLE_PATCH_MOD_CHECK=true\n}\n', ['server: Fugue'])):
            with self.subTest(expected=expected, config=config):
                self.cfg['mods'] = [{**self.pin(path), 'sides': sides} for path, sides in mods]
                self.cfg['files'] = []
                if config:
                    early.write_text(config)
                    self.cfg['files'] = [{**self.pin(early), 'target': 'client/config/forge_early.cfg'}]
                warnings = self.invoke()['warnings']
                self.assertEqual(len(expected), len(warnings), warnings)
                for start, warning in zip(expected, warnings):
                    self.assertTrue(warning.startswith(start), warning)
                shutil.rmtree(self.workspace / 'runtime')

    def test_second_prepare_refuses_existing_runtime(self):
        result = self.invoke()
        original = (Path(result['root']) / 'runtime.json').read_bytes()
        with self.assertRaisesRegex(RuntimeErrorDetail, 'already exists'):
            self.invoke()
        self.assertEqual(original, (Path(result['root']) / 'runtime.json').read_bytes())

    def prepare_builds(self, sides=('client', 'server')):
        old = self.source / 'example.jar'
        candidate = self.base / old.name
        for path, data in ((old, 'previous'), (candidate, 'candidate')):
            with zipfile.ZipFile(path, 'w') as jar:
                jar.writestr('version.txt', data)
        self.cfg['mods'] = [{**self.pin(old), 'sides': list(sides)}]
        self.cfg['authorization']['serverLaunch'] = True
        self.cfg['serverViewDistance'] = 9
        return Path(self.invoke()['root']), candidate, sha256(old), sha256(candidate)

    def test_assessment_and_repeated_shared_refresh(self):
        from assess import assess
        self.cfg.update(runtimeMode='server', shareInputs=True)
        root, candidate, previous, current = self.prepare_builds()
        old = sha256(root / 'runtime.json')
        with patch('assess.require_stopped'), patch('refresh.require_stopped'):
            def choose(state='continue', digest=old):
                write_json(self.profile, self.cfg)
                return assess(root, self.profile, digest, state, candidate)
            self.assertEqual('reuse', choose()['recommendation'])
            self.assertEqual('prepare', choose('fresh')['recommendation'])
            self.assertFalse(choose('independent')['allowSharing'])
            self.cfg['mods'][0].update(self.pin(candidate))
            self.cfg['world'] = dict(type='DEFAULT', seed=1)
            self.assertEqual('prepare', choose()['recommendation'])
            del self.cfg['world']
            self.assertEqual('refresh', choose('restored')['recommendation'])
            for i in range(2):
                update = refresh(root, candidate, previous, current)
                digest = update['manifestSha256']
                self.assertEqual([f'server/mods/{candidate.name}'], update['targets'])
                self.assertFalse((root / 'client').exists())
                self.assertEqual('reuse', choose(digest=digest)['recommendation'])
                self.assertEqual(previous, sha256(Path(update['evidence']) / 'previous.jar'))
                with zipfile.ZipFile(candidate, 'w') as jar:
                    jar.writestr('version.txt', str(i))
                previous, current = current, sha256(candidate)
                self.cfg['mods'][0].update(self.pin(candidate))
                self.assertEqual('refresh', choose(digest=digest)['recommendation'])
            with self.assertRaisesRegex(RuntimeErrorDetail, 'SHA-256 changed'):
                choose()

    def test_assessment_rejects_unrestored_input_and_profile_drift(self):
        from assess import assess
        config = self.source / 'custom.cfg'
        config.write_text('original')
        self.cfg['files'] = [dict(self.pin(config), target='server/config/custom.cfg')]
        root = Path(self.invoke()['root'])
        digest = sha256(root / 'runtime.json')
        with patch('assess.require_stopped'):
            (root / 'server/config/custom.cfg').write_text('left over')
            with self.assertRaisesRegex(RuntimeErrorDetail, 'SHA-256 changed'):
                assess(root, self.profile, digest, 'restored')
            (root / 'profile.json').write_text('{}')
            with self.assertRaisesRegex(RuntimeErrorDetail, 'SHA-256 changed'):
                assess(root, self.profile, digest, 'continue')

    def test_refresh_cli_updates_both_sides_and_preserves_history(self):
        root, candidate, previous, current = self.prepare_builds()
        args = (root / 'server.args').read_bytes()
        plan = {'schema': 1, 'steps': [{'action': 'start', 'side': 'server'}]}
        waiting = Session(root, plan)
        cmd = [sys.executable, str(Path(__file__).resolve().parents[1] / 'runtime.py'), 'refresh',
               '--root', str(root), '--jar', str(candidate), '--from-sha256', previous, '--sha256', current]
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        evidence = Path(json.loads(run.stdout)['evidence'])
        self.assertEqual(previous, sha256(evidence / 'previous.jar'))
        self.assertEqual(previous, read_json(evidence / 'previous-profile.json')['mods'][0]['sha256'])
        self.assertEqual(current, read_json(root / 'profile.json')['mods'][0]['sha256'])
        self.assertEqual(args, (root / 'server.args').read_bytes())
        for path in read_json(evidence / 'change.json')['targets']:
            self.assertEqual(current, sha256(root / path))
            self.assertEqual(previous, read_json(evidence / 'previous-runtime.json')['immutable'][path])
        self.assertIn('changed before session', str(waiting.run()['errors']))
        fake = Path(__file__).with_name('fake_game.py')
        with patch('session.Game.command', return_value=[sys.executable, str(fake), 'server']):
            result = Session(root, plan).run()
        self.assertEqual('passed', result['status'], result)
        self.assertEqual(current, read_json(Path(result['evidence']) / 'runtime.json')['immutable']['server/mods/example.jar'])
        self.assertEqual({'client': 6, 'server': 9}, read_json(root / 'runtime.json')['viewDistance'])
        self.assertIn('\nview-distance=9\n', (root / 'server/server.properties').read_text())

    def test_refresh_checks_previous_inventory_and_active_owner(self):
        root, candidate, previous, current = self.prepare_builds()
        lock = Ownership(root, root / 'other-evidence')
        try:
            with self.assertRaises(FileExistsError):
                refresh(root, candidate, previous, current)
        finally:
            lock.close()
        (root / self.lib).write_bytes(b'drift')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'SHA-256 changed'):
            refresh(root, candidate, previous, current)
        self.assertEqual(previous, sha256(root / 'server/mods/example.jar'))

    def test_refresh_refuses_live_java_and_incorrect_pins_before_staging(self):
        root, candidate, previous, current = self.prepare_builds()
        java = {'pid': 21, 'parent': 1, 'name': 'java.exe', 'created': 1, 'path': None}
        for line, message in ((f'java.exe "@{root}\\server.args"', 'references this runtime'), (None, 'Cannot identify a running Java process: 21')):
            with patch('refresh.list_processes', return_value=[{**java, 'commandLine': line}]), \
                    self.assertRaisesRegex(RuntimeErrorDetail, message):
                refresh(root, candidate, previous, current)
        with patch('refresh.require_stopped'):
            with self.assertRaisesRegex(RuntimeErrorDetail, 'SHA-256 changed'):
                refresh(root, candidate, previous, '0' * 64)
            with self.assertRaisesRegex(RuntimeErrorDetail, 'Previous project JAR'):
                refresh(root, candidate, '0' * 64, current)
        self.assertFalse((root / 'evidence').exists())
        self.assertEqual(previous, sha256(root / 'client/mods/example.jar'))

    @patch('refresh.require_stopped')
    def test_refresh_honors_single_side_and_rejects_new_embedded_dependency(self, stopped):
        root, candidate, previous, current = self.prepare_builds(('client',))
        refresh(root, candidate, previous, current)
        self.assertFalse((root / 'server/mods/example.jar').exists())
        with zipfile.ZipFile(candidate, 'a') as jar:
            jar.writestr('META-INF/MANIFEST.MF', 'ContainedDeps: child.jar\n')
            jar.writestr('child.jar', b'child')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'Embedded dependency'):
            refresh(root, candidate, current, sha256(candidate))
        self.assertEqual(current, sha256(root / 'client/mods/example.jar'))
        self.assertFalse((root / 'preparing.json').exists())

    @patch('refresh.require_stopped')
    def test_partial_refresh_blocks_launch_and_keeps_prior_inputs(self, stopped):
        root, candidate, previous, current = self.prepare_builds()
        copy = shutil.copyfile

        def interrupt(source, dest):
            if dest == root / 'server/mods/example.jar':
                raise OSError('simulated copy failure')
            return copy(source, dest)

        with patch('refresh.shutil.copyfile', side_effect=interrupt), self.assertRaisesRegex(OSError, 'copy failure'):
            refresh(root, candidate, previous, current)
        evidence = Path(read_json(root / 'preparing.json')['evidence'])
        self.assertEqual(previous, sha256(evidence / 'previous.jar'))
        with self.assertRaisesRegex(RuntimeErrorDetail, 'incomplete'):
            read_manifest(root)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'incomplete'):
            refresh(root, candidate, previous, current)

    def test_missing_library_fails_before_destination_writes(self):
        (self.source / self.lib).unlink()
        with self.assertRaisesRegex(FileNotFoundError, 'no download'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_changed_metadata_fails_before_destination_writes(self):
        (self.source / 'net.minecraftforge.json').write_text('{}')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'SHA-256 changed'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_eula_acceptance_is_not_inferred(self):
        self.cfg['authorization']['eulaAccepted'] = False
        with self.assertRaisesRegex(RuntimeErrorDetail, 'EULA acceptance'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_import_cannot_write_into_reference(self):
        self.workspace = self.source
        with self.assertRaisesRegex(RuntimeErrorDetail, 'overlaps'):
            self.invoke()
        self.assertFalse((self.source / 'runtime').exists())

    def test_conflicting_mod_names_are_not_silently_replaced(self):
        for directory in ('a', 'b'):
            path = self.source / directory / 'same.jar'
            path.parent.mkdir()
            with zipfile.ZipFile(path, 'w') as jar:
                jar.writestr('data.txt', directory)
            self.cfg['mods'].append({**self.pin(path), 'sides': ['server']})
        with self.assertRaisesRegex(RuntimeErrorDetail, 'Conflicting'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_declared_bundled_dependency_is_pinned(self):
        mod = self.source / 'container.jar'
        with zipfile.ZipFile(mod, 'w') as jar:
            jar.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\r\nContainedDeps: child-\r\n lib.jar\r\n\r\n')
            jar.writestr('child-lib.jar', b'embedded jar')
        self.cfg['mods'] = [{**self.pin(mod), 'sides': ['server']}]
        result = self.invoke()
        manifest = read_json(Path(result['root']) / 'runtime.json')
        self.assertEqual(hashlib.sha256(b'embedded jar').hexdigest(), manifest['allowedGenerated']['server/mods/1.12.2/child-lib.jar'])

    def test_bundled_dependency_under_meta_inf_libraries_is_pinned(self):
        mod = self.source / 'container.jar'
        with zipfile.ZipFile(mod, 'w') as jar:
            plain = io.BytesIO()
            with zipfile.ZipFile(plain, 'w') as lib:
                lib.writestr('a/A.class', b'class')
            jar.writestr('META-INF/libraries/inner.jar', plain.getvalue())
            jar.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\r\nContainedDeps: inner.jar meta.jar own.jar\r\n\r\n')
            jar.writestr('META-INF/libraries/meta.jar', b'meta library')
            jar.writestr('META-INF/libraries/meta.jar.meta', 'Maven-Artifact: com.example.lib:core:3.6.0\n')
            inner = io.BytesIO()
            with zipfile.ZipFile(inner, 'w') as own:
                own.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\r\nMaven-Artifact: org.example:own:0.0.2:extra\r\n\r\n')
            jar.writestr('META-INF/libraries/own.jar', inner.getvalue())
        self.cfg['mods'] = [{**self.pin(mod), 'sides': ['server']}]
        generated = read_json(Path(self.invoke()['root']) / 'runtime.json')['allowedGenerated']
        self.assertEqual(hashlib.sha256(plain.getvalue()).hexdigest(), generated['server/mods/1.12.2/inner.jar'])
        self.assertEqual(hashlib.sha256(b'meta library').hexdigest(), generated['server/mods/memory_repo/com/example/lib/core/3.6.0/core-3.6.0.jar'])
        self.assertEqual(hashlib.sha256(inner.getvalue()).hexdigest(), generated['server/mods/memory_repo/org/example/own/0.0.2/own-0.0.2-extra.jar'])

    def test_missing_bundled_dependency_is_named(self):
        mod = self.source / 'container.jar'
        with zipfile.ZipFile(mod, 'w') as jar:
            jar.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\r\nContainedDeps: gone.jar\r\n\r\n')
        self.cfg['mods'] = [{**self.pin(mod), 'sides': ['server']}]
        with self.assertRaisesRegex(RuntimeErrorDetail, 'gone.jar is not in container.jar'):
            self.invoke()

    def test_client_query_result_defaults_to_cancel_on_both_sides(self):
        root = Path(self.invoke()['root'])
        self.assertIn('"-Dfml.queryResult=cancel"', (root / 'client.args').read_text())
        self.assertIn('"-Dfml.queryResult=cancel"', (root / 'server.args').read_text())

    def test_client_query_result_is_a_client_profile_choice(self):
        for choice, expected in (('confirm', '"-Dfml.queryResult=confirm"'), ('none', None)):
            with self.subTest(choice=choice):
                self.cfg['clientQueryResult'] = choice
                write_json(self.profile, self.cfg)
                root = Path(prepare(self.profile, self.workspace, 'query-' + choice)['root'])
                client = (root / 'client.args').read_text()
                if expected is None:
                    self.assertNotIn('fml.queryResult', client)
                else:
                    self.assertIn(expected, client)
                self.assertIn('"-Dfml.queryResult=cancel"', (root / 'server.args').read_text())

    def test_unknown_client_query_result_fails_before_destination_writes(self):
        self.cfg['clientQueryResult'] = 'yes'
        with self.assertRaisesRegex(RuntimeErrorDetail, 'clientQueryResult'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_cleanroom_java_must_be_one_its_metadata_supports(self):
        forge = read_json(self.source / 'net.minecraftforge.json')
        forge['compatibleJavaMajors'] = [25]
        write_json(self.source / 'net.minecraftforge.json', forge)
        self.cfg['metadata']['net.minecraftforge.json'] = self.pin(self.source / 'net.minecraftforge.json')
        (self.base / 'release').write_text('JAVA_VERSION="21.0.5"\n')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'supports Java'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())
        (self.base / 'release').write_text('JAVA_VERSION="25.0.3"\n')
        self.assertEqual('prepared', self.invoke()['status'])

    def test_cleanroom_refuses_java_8(self):
        (self.base / 'release').write_text('JAVA_VERSION="1.8.0_462"\n')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'modern Java'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_jvm_system_properties_reach_both_sides(self):
        self.cfg['jvmArgs'] = ['-Dmixin.debug.export=true', '-Dexample.path=C:/work/out']
        root = Path(self.invoke()['root'])
        for side in ('client', 'server'):
            text = (root / (side + '.args')).read_text()
            self.assertIn('"-Dmixin.debug.export=true"', text)
            self.assertIn('"-Dexample.path=C:/work/out"', text)
            self.assertLess(text.index('mixin.debug.export'), text.index('"-cp"'))

    def test_jvm_args_accept_only_new_system_properties(self):
        for value, message in ((['-Xmx8G'], 'system properties'), (['-Dname=two words'], 'system properties'),
                               (['-Dname="quoted"'], 'system properties'), (['-Dfml.queryResult=confirm'], 'tool-owned'),
                               (['-Djava.library.path=C:/x'], 'tool-owned'), (['-Da=1', '-Da=2'], 'twice'),
                               (['-Dcom.sun.management.jmxremote.port=9010'], 'namespace'), (['-Dorg.lwjgl.librarypath=C:/x'], 'namespace'),
                               (['-Duser.dir=C:/x'], 'namespace'), (['-Dlog4j.configurationFile=C:/x.xml'], 'namespace'),
                               (['-Dfml.coreMods.load=a.B'], 'tool-owned'), (['-Dhttps.proxyHost=x'], 'namespace'), (['-Djnidispatch.path=C:/x.dll'], 'namespace'),
                               ('-Da=1', 'list'), (['-Da=1'] * 17, 'list')):
            with self.subTest(value=value):
                self.cfg['jvmArgs'] = value
                with self.assertRaisesRegex(RuntimeErrorDetail, message):
                    self.invoke()
                self.assertFalse((self.workspace / 'runtime').exists())

    def test_generated_toolkit_settings_dismiss_the_tutorial(self):
        root = Path(self.invoke()['root'])
        for side in ('client', 'server'):
            text = (root / side / 'config/devtool/devtool.cfg').read_text()
            client_section = text[text.index('client {'):text.index('}', text.index('client {'))]
            self.assertIn('B:dismissTutorial=true', client_section)

    def test_chat_history_stays_shown_unless_the_profile_hides_it(self):
        root = Path(self.invoke()['root'])
        self.assertNotIn('hideChatHistory', (root / 'client/config/devtool/devtool.cfg').read_text())
        self.cfg['hideChatHistory'] = True
        write_json(self.profile, self.cfg)
        root = Path(prepare(self.profile, self.workspace, 'hidden-chat')['root'])
        for side in ('client', 'server'):
            text = (root / side / 'config/devtool/devtool.cfg').read_text()
            client_section = text[text.index('client {'):text.index('}', text.index('client {'))]
            self.assertIn('B:hideChatHistory=true', client_section)

    def test_the_mouse_is_left_alone_unless_the_profile_says_no(self):
        root = Path(self.invoke()['root'])
        for side in ('client', 'server'):
            text = (root / side / 'config/devtool/devtool.cfg').read_text()
            self.assertIn('B:leaveMouseAlone=true', text[text.index('client {'):text.index('}')])
        self.cfg['leaveMouseAlone'] = False
        write_json(self.profile, self.cfg)
        root = Path(prepare(self.profile, self.workspace, 'real-mouse')['root'])
        self.assertNotIn('leaveMouseAlone', (root / 'client/config/devtool/devtool.cfg').read_text())
        self.cfg['leaveMouseAlone'] = 'no'
        write_json(self.profile, self.cfg)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'leaveMouseAlone'):
            prepare(self.profile, self.workspace, 'wrong-mouse')

    def test_allowed_commands_reach_both_sides(self):
        root = Path(self.invoke()['root'])
        self.assertNotIn('allowedCommands', (root / 'server/config/devtool/devtool.cfg').read_text())
        self.cfg['allowedCommands'] = ['ast', 'some_mod:tool']
        write_json(self.profile, self.cfg)
        root = Path(prepare(self.profile, self.workspace, 'commands')['root'])
        for side in ('client', 'server'):
            text = (root / side / 'config/devtool/devtool.cfg').read_text()
            self.assertIn('S:allowedCommands <\n  ast\n  some_mod:tool\n >\n}', text[text.index('inbox {'):])
        for wrong in ('ast', ['/ast'], ['//set'], ['ast hut'], ['a', 'A'], [''], [1], ['a\n>'], [f'c{n}' for n in range(33)]):
            with self.subTest(wrong=wrong):
                self.cfg['allowedCommands'] = wrong
                write_json(self.profile, self.cfg)
                with self.assertRaisesRegex(RuntimeErrorDetail, 'allowedCommands'):
                    prepare(self.profile, self.workspace, 'wrong-commands')

    def test_view_distances_are_the_profiles_or_the_defaults(self):
        root = Path(self.invoke()['root'])
        self.assertIn('\nrenderDistance:6\n', (root / 'client/options.txt').read_text())
        self.assertEqual({'client': 6, 'server': 4}, read_json(root / 'runtime.json')['viewDistance'])
        self.cfg.update(clientViewDistance=16, serverViewDistance=12)
        write_json(self.profile, self.cfg)
        root = Path(prepare(self.profile, self.workspace, 'far')['root'])
        self.assertIn('\nrenderDistance:16\n', (root / 'client/options.txt').read_text())
        self.assertEqual({'client': 16, 'server': 12}, read_json(root / 'runtime.json')['viewDistance'])
        for name, wrong in (('clientViewDistance', 1), ('clientViewDistance', 33), ('clientViewDistance', '8'), ('clientViewDistance', True),
                            ('serverViewDistance', 2), ('serverViewDistance', 33), ('serverViewDistance', 8.0), ('serverViewDistance', None)):
            with self.subTest(name=name, wrong=wrong):
                write_json(self.profile, {**self.cfg, name: wrong})
                with self.assertRaisesRegex(RuntimeErrorDetail, name):
                    prepare(self.profile, self.workspace, 'wrong-view')
                self.assertFalse((self.workspace / 'runtime/wrong-view').exists())

    def test_hide_chat_history_must_be_a_boolean(self):
        self.cfg['hideChatHistory'] = 'yes'
        with self.assertRaisesRegex(RuntimeErrorDetail, 'hideChatHistory'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_world_defaults_to_flat_without_a_seed(self):
        manifest = read_json(Path(self.invoke()['root']) / 'runtime.json')
        self.assertEqual({'type': 'FLAT', 'seed': None}, manifest['world'])

    def test_world_type_and_seed_are_recorded_in_the_manifest(self):
        for number, world in enumerate(({'type': 'DEFAULT', 'seed': -4172144997902289642}, {'type': 'LARGEBIOMES'}, {'seed': 0},
                                         {'type': 'BIOMESOP', 'modded': True, 'seed': 5}, {'type': 'some-skyblock', 'modded': True})):
            with self.subTest(world=world):
                self.cfg['world'] = world
                write_json(self.profile, self.cfg)
                root = Path(prepare(self.profile, self.workspace, f'world-{number}')['root'])
                self.assertEqual({'type': 'FLAT', 'seed': None, **world}, read_json(root / 'runtime.json')['world'])
                self.assertEqual(world, read_json(root / 'profile.json')['world'])

    def test_unknown_world_values_fail_before_destination_writes(self):
        for world in ('FLAT', {'type': 'default'}, {'type': 'CUSTOMIZED'}, {'type': 'BIOMESOP'}, {'type': None},
                      {'type': 'BIOMESOP', 'modded': False}, {'type': 'BIOMESOP', 'modded': 'yes'}, {'type': 'default', 'modded': True}, {'modded': True},
                      {'type': 'A' * 17, 'modded': True}, {'type': 'customized', 'modded': True}, {'type': 'A\nonline-mode=true', 'modded': True}, {'type': 7, 'modded': True},
                      {'seed': '123'}, {'seed': True}, {'seed': 1.5}, {'seed': 2 ** 63}, {'seed': -2 ** 63 - 1},
                      {'type': 'FLAT', 'generatorSettings': '3;minecraft:air;1;'}):
            with self.subTest(world=world):
                self.cfg['world'] = world
                with self.assertRaisesRegex(RuntimeErrorDetail, 'world'):
                    self.invoke()
                self.assertFalse((self.workspace / 'runtime').exists())

    @patch('refresh.require_stopped')
    def test_refresh_keeps_the_prepared_world(self, stopped):
        self.cfg['world'] = {'type': 'DEFAULT', 'seed': 42}
        root, candidate, previous, current = self.prepare_builds()
        refresh(root, candidate, previous, current)
        self.assertEqual({'type': 'DEFAULT', 'seed': 42}, read_json(root / 'runtime.json')['world'])
        self.assertEqual({'type': 'DEFAULT', 'seed': 42}, read_json(root / 'profile.json')['world'])

    def test_toolkit_channel_input_cannot_be_imported(self):
        self.cfg['files'] = [{**self.pin(self.source / 'client.jar'), 'target': 'client/config/devtool/client-inbox/status.json'}]
        with self.assertRaisesRegex(RuntimeErrorDetail, 'Tool-managed'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())


class ForgePrepareTests(unittest.TestCase):
    """A standard Forge profile from a launcher-format installation (Forge version file inheriting vanilla 1.12.2)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='forge-import-test-')
        self.base = Path(self.tmp.name).resolve()
        self.workspace = self.base / 'workspace'
        self.workspace.mkdir()
        self.source = self.base / 'install'
        libs = self.source / 'libraries'
        self.forge_lib = 'net/minecraftforge/forge/1.12.2-14.23.5.2864/forge-1.12.2-14.23.5.2864.jar'
        self.wrapper = 'net/minecraft/launchwrapper/1.12/launchwrapper-1.12.jar'
        self.natives = 'org/lwjgl/lwjgl/lwjgl-platform/2.9.4/lwjgl-platform-2.9.4-natives-windows.jar'
        for name in (self.forge_lib, self.wrapper):
            (libs / name).parent.mkdir(parents=True, exist_ok=True)
            (libs / name).write_bytes(('fixture ' + name).encode())
        (libs / self.natives).parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(libs / self.natives, 'w') as jar:
            jar.writestr('lwjgl64.dll', b'native fixture')
        for name in ('java.exe', 'client.jar', 'server.jar'):
            (self.source / name).write_bytes(('fixture ' + name).encode())
        assets = self.source / 'assets'
        write_json(assets / 'indexes/1.12.json', {'objects': {}})
        sha1 = lambda path: hashlib.sha1(path.read_bytes()).hexdigest()
        art = lambda rel: {'path': rel, 'url': 'https://example.invalid/' + rel, 'sha1': sha1(libs / rel)}
        self.forge_meta = {'id': 'forge-14.23.5.2864', 'inheritsFrom': '1.12.2', 'mainClass': 'net.minecraft.launchwrapper.Launch',
                           'minecraftArguments': '--username ${auth_player_name} --tweakClass net.minecraftforge.fml.common.launcher.FMLTweaker --versionType Forge',
                           'libraries': [{'name': 'net.minecraftforge:forge:1.12.2-14.23.5.2864', 'downloads': {'artifact': art(self.forge_lib)}},
                                         {'name': 'net.minecraft:launchwrapper:1.12', 'downloads': {'artifact': art(self.wrapper)}}]}
        vanilla = {'id': '1.12.2', 'assetIndex': {'id': '1.12', 'sha1': sha1(assets / 'indexes/1.12.json')},
                   'downloads': {'client': {'sha1': sha1(self.source / 'client.jar')}, 'server': {'sha1': sha1(self.source / 'server.jar')}},
                   # The launcher lists an empty placeholder artifact beside the natives; it is never fetched.
                   'libraries': [{'name': 'org.lwjgl.lwjgl:lwjgl-platform:2.9.4', 'natives': {'windows': 'natives-windows'},
                                  'downloads': {'artifact': {'path': 'org/lwjgl/lwjgl/lwjgl-platform/2.9.4/lwjgl-platform-2.9.4.jar', 'url': 'https://example.invalid/x.jar', 'sha1': '0' * 40},
                                                'classifiers': {'natives-windows': art(self.natives)}}},
                                 {'name': 'net.minecraft:launchwrapper:1.0', 'downloads': {'artifact': {'path': 'x/launchwrapper-1.0.jar', 'url': 'https://example.invalid/y.jar', 'sha1': '1' * 40}}}]}
        write_json(self.source / 'forge.json', self.forge_meta)
        write_json(self.source / 'vanilla.json', vanilla)
        self.pin = lambda path: {'path': str(path), 'sha256': sha256(path)}
        self.cfg = {'schema': 1, 'minecraft': '1.12.2', 'loader': 'forge', 'forge': '14.23.5.2864',
                    'java': self.pin(self.source / 'java.exe'),
                    'authorization': {'source': 'test fixture', 'eulaAccepted': True, 'eulaSource': 'test fixture', 'toolkitActions': True},
                    'metadata': {'net.minecraft.json': self.pin(self.source / 'vanilla.json'), 'net.minecraftforge.json': self.pin(self.source / 'forge.json')},
                    'clientJar': self.pin(self.source / 'client.jar'), 'serverJar': self.pin(self.source / 'server.jar'),
                    'libraryRoots': [str(libs)], 'assets': str(assets), 'protectedRoots': [str(self.source)], 'mods': [], 'files': []}
        self.profile = self.base / 'profile.json'
        (self.base / 'release').write_text('JAVA_VERSION="1.8.0_462"\n')

    def tearDown(self):
        self.tmp.cleanup()

    def invoke(self, name='forge'):
        write_json(self.profile, self.cfg)
        return prepare(self.profile, self.workspace, name)

    def test_forge_separate_profiles(self):
        self.cfg.update(runtimeMode='server')
        client = self.cfg.pop('clientJar')
        server = Path(self.invoke('server')['root'])
        self.assertFalse((server / 'client.args').exists())
        self.assertFalse((server / 'natives').exists())
        self.assertTrue((server / 'server.args').exists())
        self.cfg.update(runtimeMode='client', clientJar=client)
        del self.cfg['serverJar']
        root = Path(self.invoke('client')['root'])
        self.assertFalse((root / 'server').exists())
        self.assertTrue((root / 'client.args').exists())

    def test_forge_profile_launches_launchwrapper_and_the_forge_server(self):
        root = Path(self.invoke()['root'])
        client = (root / 'client.args').read_text()
        server = (root / 'server.args').read_text()
        for text in (client, server):
            self.assertIn(self.forge_lib, text)
            self.assertIn('"-Dfml.queryResult=cancel"', text)
        self.assertIn('"net.minecraft.launchwrapper.Launch"\n"--tweakClass"\n"net.minecraftforge.fml.common.launcher.FMLTweaker"\n"--versionType"\n"Forge"', client)
        self.assertIn('"forge-14.23.5.2864"', client)
        self.assertIn('minecraft/client-1.12.2.jar', client)
        self.assertNotIn('launchwrapper-1.0', client)
        self.assertNotIn('lwjgl-platform-2.9.4.jar', client)
        self.assertIn('"net.minecraftforge.fml.relauncher.ServerLaunchWrapper"\n"nogui"', server)
        self.assertIn('minecraft/server-1.12.2.jar', server)
        self.assertNotIn('client-1.12.2.jar', server)
        self.assertTrue((root / 'natives/lwjgl64.dll').is_file())
        manifest = read_json(root / 'runtime.json')
        self.assertEqual(('forge', '14.23.5.2864', None), (manifest['loader'], manifest['forge'], manifest['cleanroom']))

    def test_changed_server_jar_fails_before_destination_writes(self):
        (self.source / 'server.jar').write_bytes(b'another server')
        self.cfg['serverJar'] = self.pin(self.source / 'server.jar')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'server identity'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_forge_profile_refuses_cleanroom_fields_and_unpinned_metadata(self):
        for change, message in ((lambda c: c.update(cleanroom='0.7.14-alpha'), 'serverJar'),
                                (lambda c: c.update(forge='14.23.4.2768'), 'Forge 14.23.5'),
                                (lambda c: c['metadata'].update({'org.lwjgl3.json': c['metadata']['net.minecraft.json']}), 'metadata must pin'),
                                (lambda c: c.update(loader='fabric'), 'loader')):
            with self.subTest(message=message):
                saved = json.loads(json.dumps(self.cfg))
                change(self.cfg)
                with self.assertRaisesRegex(RuntimeErrorDetail, message):
                    self.invoke()
                self.assertFalse((self.workspace / 'runtime').exists())
                self.cfg = saved

    def test_java_8_launches_without_an_argument_file(self):
        manifest = read_json(Path(self.invoke('java8')['root']) / 'runtime.json')
        self.assertEqual((8, False), (manifest['javaMajor'], manifest['argFile']))

    def test_forge_needs_a_readable_java_8(self):
        for release, message in (('JAVA_VERSION="25.0.3"', 'runs on Java 8'), (None, 'Cannot read the Java version')):
            with self.subTest(release=release):
                if release is None:
                    (self.base / 'release').unlink()
                else:
                    (self.base / 'release').write_text(release + '\n')
                with self.assertRaisesRegex(RuntimeErrorDetail, message):
                    self.invoke()
                self.assertFalse((self.workspace / 'runtime').exists())

    def test_java_8_release_file_above_jre_is_read(self):
        jre = self.source / 'jre/bin/java.exe'
        jre.parent.mkdir(parents=True)
        jre.write_bytes(b'fixture jre java')
        (self.base / 'release').unlink()
        (self.source / 'release').write_text('JAVA_VERSION="1.8.0_462"' + '\n')
        self.cfg['java'] = self.pin(jre)
        manifest = read_json(Path(self.invoke('jre')['root']) / 'runtime.json')
        self.assertEqual((8, False), (manifest['javaMajor'], manifest['argFile']))

    def test_release_file_above_a_modern_bin_folder_is_not_read(self):
        (self.base / 'release').unlink()
        jdk = self.source / 'jdk/bin/java.exe'
        jdk.parent.mkdir(parents=True)
        jdk.write_bytes(b'fixture jdk java')
        (self.base / 'install' / 'release').write_text('JAVA_VERSION="1.8.0_462"\n')
        self.cfg['java'] = self.pin(jdk)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'Cannot read the Java version'):
            self.invoke()

    def test_shared_classes_jar_of_a_natives_entry_is_used_once(self):
        shared = 'com/mojang/text2speech/1.10.3/text2speech-1.10.3.jar'
        speech_natives = 'com/mojang/text2speech/1.10.3/text2speech-1.10.3-natives-windows.jar'
        libs = self.source / 'libraries'
        (libs / shared).parent.mkdir(parents=True)
        (libs / shared).write_bytes(b'speech classes')
        with zipfile.ZipFile(libs / speech_natives, 'w') as jar:
            jar.writestr('SAPIWrapper_x64.dll', b'speech native')
        sha1 = lambda rel: hashlib.sha1((libs / rel).read_bytes()).hexdigest()
        art = lambda rel: {'path': rel, 'url': 'https://example.invalid/' + rel, 'sha1': sha1(rel)}
        vanilla = read_json(self.source / 'vanilla.json')
        vanilla['libraries'] += [{'name': 'com.mojang:text2speech:1.10.3', 'downloads': {'artifact': art(shared)}},
                                 {'name': 'com.mojang:text2speech:1.10.3', 'natives': {'windows': 'natives-windows'},
                                  'downloads': {'artifact': art(shared), 'classifiers': {'natives-windows': art(speech_natives)}}}]
        write_json(self.source / 'vanilla.json', vanilla)
        self.cfg['metadata']['net.minecraft.json'] = self.pin(self.source / 'vanilla.json')
        root = Path(self.invoke('speech')['root'])
        client = (root / 'client.args').read_text()
        self.assertEqual(1, client.count('text2speech-1.10.3.jar'))
        self.assertEqual(1, client.count('text2speech-1.10.3-natives-windows.jar'))
        self.assertTrue((root / 'natives/SAPIWrapper_x64.dll').is_file())

    def test_changed_client_jar_fails_before_destination_writes(self):
        (self.source / 'client.jar').write_bytes(b'another client')
        self.cfg['clientJar'] = self.pin(self.source / 'client.jar')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'client identity'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_library_without_a_pinned_jar_is_refused(self):
        self.forge_meta['libraries'].append({'name': 'org.example:old-format:1.0', 'url': 'https://example.invalid/maven/'})
        write_json(self.source / 'forge.json', self.forge_meta)
        self.cfg['metadata']['net.minecraftforge.json'] = self.pin(self.source / 'forge.json')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'old-format:1.0 resolves to no pinned JAR'):
            self.invoke()
        self.assertFalse((self.workspace / 'runtime').exists())

    def test_forge_version_file_must_name_the_pinned_forge(self):
        self.forge_meta['libraries'] = self.forge_meta['libraries'][1:]
        write_json(self.source / 'forge.json', self.forge_meta)
        self.cfg['metadata']['net.minecraftforge.json'] = self.pin(self.source / 'forge.json')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'does not name'):
            self.invoke()


if __name__ == '__main__':
    unittest.main()
