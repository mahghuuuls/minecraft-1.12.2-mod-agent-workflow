import contextlib
import ctypes
from ctypes import wintypes
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import threading
import unittest
from unittest.mock import patch
import zipfile

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
# Its own folder: a measurement of another project must not hold these tests back (tools/quiet-time).
QUIET = tempfile.TemporaryDirectory(prefix='cleanroom-runtime-tests-quiet-')
os.environ['MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT'] = QUIET.name
os.environ['MINECRAFT_MOD_AGENT_DISK_ROOT'] = str(Path(QUIET.name) / 'disk')
from common import RuntimeErrorDetail, check_tree, plain_path, relative, separate, sha256, verify_file, write_json
from prepare import allowed, java_args
from session import Game, Ownership, Session, maybe_json, read_java_args, validate_plan, wait_until
from windows_job import Job

FAKE = Path(__file__).with_name('fake_game.py')


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='cleanroom-runtime-test-')
        self.root = Path(self.tmp.name) / 'runtime'
        self.root.mkdir()
        self.root = self.root.resolve()
        for side in ('client', 'server'):
            (self.root / side / 'config/devtool').mkdir(parents=True)
            (self.root / side / 'mods').mkdir()
        (self.root / 'server/eula.txt').write_text('eula=true\n')
        (self.root / 'libraries').mkdir()
        (self.root / 'libraries/input.jar').write_bytes(b'pinned input')
        self.manifest = {'schema': 1, 'root': str(self.root), 'minecraft': '1.12.2',
                         'java': {'path': sys.executable, 'sha256': sha256(sys.executable)},
                         'player': 'RuntimeTester', 'playerUuid': '00000000-0000-0000-0000-000000000000',
                         'protectedRoots': [], 'authorization': {'eulaAccepted': True, 'toolkitActions': True, 'clientLaunch': True, 'serverLaunch': True},
                         'immutable': {'libraries/input.jar': sha256(self.root / 'libraries/input.jar')}}
        write_json(self.root / 'runtime.json', self.manifest)
        self.sink = io.StringIO()

    def tearDown(self):
        self.tmp.cleanup()

    def session(self, steps, mode='server', **extra):
        plan = {'schema': 1, 'timeoutSeconds': 15, 'stopSeconds': 1, 'steps': steps, **extra}
        with contextlib.redirect_stdout(self.sink), patch.object(Game, 'command', lambda _: [sys.executable, str(FAKE), mode]):
            return Session(self.root, plan).run()

    def test_console_transport_and_graceful_shutdown(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3},
                               {'action': 'console', 'side': 'server', 'text': 'save-all', 'contains': 'ANSWER save-all', 'timeout': 3}])
        self.assertEqual('passed', result['status'])
        self.assertFalse((self.root / 'active.lock').exists())
        self.assertIn('stopped', (Path(result['evidence']) / 'events.json').read_text())

    def test_client_request_and_exit(self):
        result = self.session([{'action': 'start', 'side': 'client', 'timeout': 3},
                               {'action': 'request', 'side': 'client', 'channel': 'client-inbox', 'text': 'quit'},
                               {'action': 'expectExit', 'side': 'client', 'timeout': 3}], mode='client')
        self.assertEqual('passed', result['status'])

    def test_client_stop_falls_back_to_inbox_when_refused_in_world(self):
        result = self.session([{'action': 'start', 'side': 'client', 'timeout': 3},
                               {'action': 'stop', 'side': 'client'}], mode='client-inworld')
        self.assertEqual('passed', result['status'], result['errors'])
        events = json.loads((Path(result['evidence']) / 'events.json').read_text())
        texts = [e.get('text') for e in events if e.get('event') == 'request']
        self.assertEqual(['quit', 'client quit'], texts)

    def test_repair_after_restart_keeps_client_and_stages_pinned_config(self):
        target = self.root / 'server/config/test.cfg'
        target.write_bytes(b'base')
        source = Path(self.tmp.name).resolve() / 'alternate.cfg'
        source.write_bytes(b'restart fixture')
        steps = [
            {'action': 'start', 'side': 'server'},
            {'action': 'pair'},
            {'action': 'start', 'side': 'client'},
            {'action': 'stop', 'side': 'server'},
            {'action': 'start', 'side': 'server', 'configFixture': {
                'path': str(source), 'sha256': sha256(source), 'target': 'config/test.cfg'}},
            {'action': 'pair', 'returning': True},
            {'action': 'stop', 'side': 'server'},
            {'action': 'stop', 'side': 'client'},
        ]
        plan = {'schema': 1, 'steps': steps, 'timeoutSeconds': 15, 'stopSeconds': 2}
        for mode in ('client-disconnected', 'client'):
            with self.subTest(mode=mode), contextlib.redirect_stdout(self.sink), patch.object(
                    Game, 'command', lambda game: [sys.executable, str(FAKE), 'server' if game.side == 'server' else mode]):
                result = Session(self.root, plan).run()
                evidence = Path(result['evidence'])
                events = json.loads((evidence / 'events.json').read_text())
                returns = [row for row in events if row['event'] == 'local-pairing-return']
                if mode == 'client-disconnected':
                    self.assertEqual('passed', result['status'], result['errors'])
                    client = next(row for row in events if row['event'] == 'launched' and row['side'] == 'client')
                    self.assertEqual([client['pid']], [row['clientPid'] for row in returns])
                else:
                    self.assertIn('disconnected screen', str(result['errors']))
                    self.assertEqual([], returns)
                self.assertEqual(source.read_bytes(), (evidence / '004-server/after/config/test.cfg').read_bytes())
                self.assertEqual(b'base', target.read_bytes())
                self.assertFalse(list(evidence.rglob('local-join.secret')))
                self.assertFalse(list(self.root.rglob('local-join.secret')))

    def test_resource_pack_is_retained_and_options_restored_after_success_or_failure(self):
        source = Path(self.tmp.name).resolve() / 'locale.zip'
        with zipfile.ZipFile(source, 'w') as archive:
            archive.writestr('pack.mcmeta', '{"pack":{"pack_format":3,"description":"locale"}}')
        options = self.root / 'client/options.txt'
        digest = sha256(source)
        for original, mode in ((b'lang:en_us\r\n', 'client'),
                               (b'lang:en_us\r\nresourcePacks:["existing.zip"]\r\n', 'wrong-id')):
            with self.subTest(mode=mode):
                options.write_bytes(original)
                result = self.session([
                    {'action': 'start', 'side': 'client', 'resourcePack': {'path': str(source), 'sha256': digest}},
                    {'action': 'request', 'side': 'client', 'channel': 'client-inbox', 'text': 'screen'},
                ], mode=mode)
                evidence = Path(result['evidence']) / '000-client'
                expected = 'passed' if mode == 'client' else 'failed'
                self.assertEqual(expected, result['status'], result['errors'])
                pack = next((evidence / 'fixture').glob('*.zip'))
                self.assertEqual(digest, sha256(pack))
                shown = (evidence / 'after/options.txt').read_text()
                self.assertIn(pack.name, shown)
                if b'existing.zip' in original:
                    self.assertIn('existing.zip', shown)
                self.assertEqual(original, options.read_bytes())
                self.assertFalse((self.root / 'client/resourcepacks').exists())

    def test_pair_refuses_leftover_proof_after_intentional_server_exit(self):
        result = self.session([
            {'action': 'start', 'side': 'server'},
            {'action': 'interrupt', 'side': 'server'},
            {'action': 'pair'},
        ], allowInterruptionTest=True)
        self.assertEqual('failed', result['status'])
        self.assertIn('owned server to be running', str(result['errors']))
        self.assertFalse(list(self.root.rglob('local-join.secret')))

    def test_fixture_manifest_rejects_unsafe_targets_and_wrong_side(self):
        start = {'schema': 1, 'steps': [{'action': 'start', 'side': 'server'}]}
        for target in ('config/../options.txt', 'config/DevTool/inbox/command.req', 'mods/example.jar'):
            with self.subTest(target=target), self.assertRaises(RuntimeErrorDetail):
                validate_plan({'schema': 1, 'steps': [
                    {**start['steps'][0], 'configFixture': {'path': 'x', 'sha256': 'x', 'target': target}}]})
        with self.assertRaisesRegex(RuntimeErrorDetail, 'client start'):
            validate_plan({'schema': 1, 'steps': [
                {**start['steps'][0], 'resourcePack': {'path': 'x', 'sha256': 'x'}}]})

    def test_a_request_line_may_be_longer_than_a_console_line(self):
        def plan(action, length):
            extra = {'contains': 'x'} if action == 'console' else {}
            return {'schema': 1, 'steps': [{'action': action, 'side': 'server', 'text': 'x' * length, **extra}]}
        for action, limit in (('request', 2048), ('console', 512)):
            with self.subTest(action=action):
                validate_plan(plan(action, limit))
                with self.assertRaisesRegex(RuntimeErrorDetail, f'1..{limit} characters'):
                    validate_plan(plan(action, limit + 1))

    def test_client_stop_needs_no_operator_rights(self):
        result = self.session([{'action': 'start', 'side': 'client', 'timeout': 3},
                               {'action': 'stop', 'side': 'client'}], mode='client-no-operator')
        self.assertEqual('passed', result['status'], result['errors'])
        events = json.loads((Path(result['evidence']) / 'events.json').read_text())
        self.assertEqual(['quit'], [e['text'] for e in events if e.get('event') == 'request'])

    def test_outputs_are_copied_once_and_found_from_every_launch(self):
        start = [{'action': 'start', 'side': 'client', 'timeout': 3}, {'action': 'stop', 'side': 'client'}]
        (self.root / 'client/screenshots').mkdir()
        (self.root / 'client/screenshots/shot-0.png').write_text('put there by hand')
        results = [self.session(start * 2, mode='client-outputs'), self.session(start, mode='client-outputs')]
        self.assertEqual(['passed'] * 2, [r['status'] for r in results], results)
        evidence = self.root / 'evidence'
        launches = [p for r in results for p in sorted(Path(r['evidence']).glob('*-client'))]
        copies = [sorted(p.relative_to(launch).as_posix() for folder in ('screenshots', 'config/devtool/results')
                         for p in launch.glob(f'*/{folder}/*')) for launch in launches]
        self.assertEqual([['after/config/devtool/results/run-0.json', 'after/screenshots/shot-1.png', 'before/screenshots/shot-0.png'],
                          ['after/config/devtool/results/run-1.json', 'after/screenshots/shot-2.png'],
                          ['after/config/devtool/results/run-2.json', 'after/screenshots/shot-3.png']], copies)
        files = json.loads((launches[-1] / 'kept-outputs.json').read_text())['files']
        self.assertEqual(7, len(files))
        for name, entry in files.items():
            self.assertEqual((self.root / 'client' / name).read_bytes(), (evidence / entry['copy']).read_bytes(), name)
        # A changed file and one whose copy is gone are copied again.
        (self.root / 'client/screenshots/shot-1.png').write_text('changed since')
        (evidence / files['screenshots/shot-2.png']['copy']).unlink()
        last = next(Path(self.session(start, mode='client-outputs')['evidence']).glob('*-client'))
        self.assertEqual(['shot-1.png', 'shot-2.png'], sorted(p.name for p in last.glob('before/screenshots/*')))

    def test_every_request_folder_is_moved_away_before_a_launch(self):
        for channel in ('inbox', 'client-inbox', 'server-inbox'):
            folder = self.root / 'server/config/devtool' / channel
            folder.mkdir(parents=True)
            (folder / 'old.result.json').write_text(channel)
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
        self.assertEqual('passed', result['status'], result['errors'])
        launch = next(Path(result['evidence']).glob('*-server'))
        for channel in ('inbox', 'client-inbox', 'server-inbox'):
            self.assertFalse((self.root / 'server/config/devtool' / channel).exists())
            self.assertEqual(channel, (launch / ('previous-' + channel) / 'old.result.json').read_text())

    def test_client_stop_retries_a_busy_quit_right_after_a_connect(self):
        for mode, expected in (('client-joining', ['quit']), ('client-joining-inworld', ['quit', 'client quit'])):
            with self.subTest(mode=mode):
                result = self.session([{'action': 'start', 'side': 'client', 'timeout': 3},
                                       {'action': 'request', 'side': 'client', 'channel': 'client-inbox', 'text': 'connect 127.0.0.1:25565'},
                                       {'action': 'stop', 'side': 'client'}], mode=mode, stopSeconds=5)
                self.assertEqual('passed', result['status'], result['errors'])
                events = json.loads((Path(result['evidence']) / 'events.json').read_text())
                answers = [(e['text'], e['answer'].get('reason')) for e in events if e.get('event') == 'request'][1:]
                retries = [e for e in events if e.get('event') == 'quit-busy-retry']
                self.assertEqual(('quit', 'busy'), answers[0])
                self.assertEqual(len(retries), sum(1 for _, reason in answers if reason == 'busy'))
                self.assertEqual(list(range(2, len(retries) + 2)), [e['attempt'] for e in retries])
                self.assertEqual(expected, [text for text, reason in answers if reason != 'busy'])
                self.assertNotIn('forced-cleanup', [e['event'] for e in events])
                self.assertEqual(0, next(e for e in events if e['event'] == 'stopped')['exitCode'])

    def test_client_stop_falls_back_when_busy_never_clears(self):
        result = self.session([{'action': 'start', 'side': 'client', 'timeout': 3},
                               {'action': 'stop', 'side': 'client'}], mode='client-refuse')
        self.assertEqual('failed', result['status'])
        self.assertIn('still refused busy', str(result['errors']))
        events = json.loads((Path(result['evidence']) / 'events.json').read_text())
        self.assertTrue([e for e in events if e.get('event') == 'quit-busy-retry'])
        forced = [e for e in events if e.get('event') == 'forced-cleanup']
        self.assertEqual(1, len(forced))
        self.assertIn('forced cleanup', forced[0]['reason'])

    def test_dead_process_is_failure(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}], mode='crash')
        self.assertEqual('failed', result['status'])
        self.assertIn('17', str(result['errors']))

    def test_early_exit_after_a_startup_question_names_it(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}], mode='query-cancel')
        self.assertEqual('failed', result['status'])
        self.assertIn('startup question', str(result['errors']))
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}], mode='missing-mod')
        self.assertIn('missing required mod', str(result['errors']))
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}], mode='crash')
        self.assertNotIn('startup question', str(result['errors']))
        self.assertNotIn('missing required mod', str(result['errors']))

    def test_session_player_replaces_only_the_client_username(self):
        args = ['-Dfile.encoding=UTF-8', '-cp', 'C:/runtime/a.jar', 'main.Class', '--username', 'RuntimeTester', '--version', 'x']
        java_args(self.root / 'client.args', args)
        with contextlib.redirect_stdout(self.sink):
            session = Session(self.root, {'schema': 1, 'player': 'SecondTester', 'steps': [{'action': 'start', 'side': 'client'}]})
            session.evidence.mkdir(parents=True)
            probe = Game(session, 'client', 'probe')
            command = probe.command()
            probe.log_handle.close()
        written = Path(command[1][1:])
        self.assertEqual(session.evidence / 'probe' / 'client-session.args', written)
        self.assertEqual([*args[:5], 'SecondTester', *args[6:]], read_java_args(written))
        self.assertEqual(args, read_java_args(self.root / 'client.args'))
        self.assertEqual('say SecondTester', session.expand('say {player}'))
        self.assertNotEqual(self.manifest['playerUuid'], session.player_uuid)

    def test_session_player_name_is_checked(self):
        for name in ('', 'has space', 'x' * 17, 7):
            with self.subTest(name=name), self.assertRaises(RuntimeErrorDetail):
                validate_plan({'schema': 1, 'player': name, 'steps': [{'action': 'start', 'side': 'client'}]})

    def test_long_start_limits(self):
        validate_plan({'schema': 1, 'stopSeconds': 180, 'steps': [{'action': 'start', 'side': 'server', 'timeout': 1800}]})
        for plan in ({'stopSeconds': 181, 'steps': [{'action': 'start', 'side': 'server'}]},
                     {'steps': [{'action': 'start', 'side': 'server', 'timeout': 1801}]}):
            with self.subTest(plan=plan), self.assertRaises(RuntimeErrorDetail):
                validate_plan({'schema': 1, **plan})

    def test_stale_readiness_cannot_pass(self):
        inbox = self.root / 'client/config/devtool/client-inbox'
        inbox.mkdir()
        write_json(inbox / 'status.json', {'startedAtMillis': 1})
        result = self.session([{'action': 'start', 'side': 'client', 'timeout': .4}], mode='stale')
        self.assertEqual('failed', result['status'])
        self.assertTrue((Path(result['evidence']) / '000-client/previous-client-inbox/status.json').exists())

    def test_unresponsive_process_is_killed_and_result_failed(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': .3}], mode='hang')
        self.assertEqual('failed', result['status'])
        self.assertIn('forced-cleanup', (Path(result['evidence']) / 'events.json').read_text())
        self.assertFalse((self.root / 'active.lock').exists())

    def test_wrong_toolkit_identity_is_failure(self):
        result = self.session([{'action': 'start', 'side': 'client', 'timeout': 3},
                               {'action': 'request', 'side': 'client', 'channel': 'client-inbox', 'text': 'open example', 'timeout': 3}], mode='wrong-id')
        self.assertEqual('failed', result['status'])
        self.assertIn('identity mismatch', str(result['errors']))

    def test_changed_input_prevents_launch(self):
        (self.root / 'libraries/input.jar').write_bytes(b'changed')
        result = self.session([{'action': 'start', 'side': 'server'}])
        self.assertEqual('failed', result['status'])
        self.assertFalse((self.root / 'server/child-pid.txt').exists())

    def test_extra_mod_prevents_launch(self):
        (self.root / 'server/mods/unlisted.jar').write_bytes(b'extra')
        result = self.session([{'action': 'start', 'side': 'server'}])
        self.assertEqual('failed', result['status'])
        self.assertIn('inventory changed', str(result['errors']))

    def test_llibrary_memory_repo_requires_exact_location_and_embedded_pin(self):
        core = 'llibrary-core-1.0.11-1.12.2.jar'
        path = self.root / 'server/mods/memory_repo/net/ilexiconn/llibrary-core/1.0.11-1.12.2' / core
        path.parent.mkdir(parents=True)
        path.write_bytes(b'embedded core')
        plan = {'schema': 1, 'steps': [{'action': 'start', 'side': 'server'}]}
        with self.assertRaisesRegex(RuntimeErrorDetail, 'inventory changed'):
            Session(self.root, plan).verify()
        self.manifest['allowedGenerated'] = {f'server/mods/1.12.2/{core}': sha256(path)}
        write_json(self.root / 'runtime.json', self.manifest)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'inventory changed'):
            Session(self.root, plan).verify()
        self.manifest['cleanroom'] = '0.7.14-alpha'
        write_json(self.root / 'runtime.json', self.manifest)
        session = Session(self.root, plan)
        session.verify()
        path.write_bytes(b'changed core')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'SHA-256 changed'):
            session.verify()
        path.write_bytes(b'embedded core')
        path.rename(path.parent.parent / core)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'inventory changed'):
            session.verify()

    def test_expanded_save_name_boundary(self):
        for verb in ('create', 'open'):
            for prefix, valid in [('runtime-', True), ('overlong-', False)]:
                with self.subTest(verb=verb, prefix=prefix):
                    steps = [{'action': 'start', 'side': 'client', 'timeout': 3},
                             {'action': 'request', 'side': 'client', 'channel': 'client-inbox',
                              'text': f'{verb} {prefix}{{run}}'}]
                    result = self.session(steps, mode='client')
                    if valid:
                        self.assertEqual('passed', result['status'], result['errors'])
                    else:
                        self.assertIn('exceeds 32 characters', str(result['errors']))
                        self.assertFalse((Path(result['evidence']) / '000-client').exists())

    def test_declared_extracted_jar_is_allowed_but_changed_bytes_fail(self):
        path = self.root / 'server/mods/1.12.2/child.jar'
        path.parent.mkdir()
        path.write_bytes(b'expected child')
        self.manifest['allowedGenerated'] = {'server/mods/1.12.2/child.jar': sha256(path)}
        write_json(self.root / 'runtime.json', self.manifest)
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
        self.assertEqual('passed', result['status'])
        path.write_bytes(b'changed child')
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
        self.assertEqual('failed', result['status'])
        self.assertIn('SHA-256 changed', str(result['errors']))

    def test_occupied_port_leaves_listener_alone(self):
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            result = self.session([{'action': 'start', 'side': 'server'}], port=listener.getsockname()[1])
            self.assertEqual('failed', result['status'])
            with socket.create_connection(listener.getsockname(), timeout=1):
                pass
        self.assertFalse((self.root / 'server/child-pid.txt').exists())

    def test_second_owner_refused_and_first_lock_preserved(self):
        lock = Ownership(self.root, self.root / 'evidence')
        before = (self.root / 'active.lock').read_bytes()
        try:
            with self.assertRaises(FileExistsError):
                self.session([{'action': 'start', 'side': 'server'}])
            self.assertEqual(before, (self.root / 'active.lock').read_bytes())
        finally:
            lock.close()

    def test_authorization_refused_before_launch(self):
        self.manifest['authorization']['clientLaunch'] = False
        write_json(self.root / 'runtime.json', self.manifest)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'authorized'):
            self.session([{'action': 'start', 'side': 'client'}])
        self.assertFalse((self.root / 'active.lock').exists())

    def test_protected_root_overlap_refused(self):
        self.manifest['protectedRoots'] = [str(self.root.parent)]
        write_json(self.root / 'runtime.json', self.manifest)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'overlaps'):
            self.session([{'action': 'start', 'side': 'server'}])

    def test_eula_alone_does_not_authorize_server_launch(self):
        self.manifest['authorization']['serverLaunch'] = False
        write_json(self.root / 'runtime.json', self.manifest)
        with self.assertRaisesRegex(RuntimeErrorDetail, 'server launch has not been authorized'):
            self.session([{'action': 'start', 'side': 'server'}])

    def test_interruption_requires_explicit_test_flag(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}, {'action': 'interrupt', 'side': 'server'}])
        self.assertEqual('failed', result['status'])
        self.assertIn('not enabled', str(result['errors']))

    def test_real_process_restart_after_intentional_interruption(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3},
                               {'action': 'interrupt', 'side': 'server'}, {'action': 'stop', 'side': 'server'},
                               {'action': 'start', 'side': 'server', 'timeout': 3}], allowInterruptionTest=True)
        self.assertEqual('passed', result['status'])

    def test_deadline_is_not_success(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3},
                               {'action': 'waitLog', 'side': 'server', 'contains': 'NEVER', 'timeout': .3}])
        self.assertEqual('failed', result['status'])
        self.assertIn('deadline', str(result['errors']))

    def console_bundle(self, name, timeout=10):
        with patch('session.RESULT_FILE_SECONDS', 1):
            return self.session([{'action': 'start', 'side': 'server', 'timeout': 3},
                                 {'action': 'bundle', 'side': 'server', 'name': name, 'timeout': timeout}])

    def test_console_bundle_passes_on_its_result_file(self):
        for name in ('with-file', 'with-late-file'):
            with self.subTest(name=name):
                result = self.console_bundle(name)
                self.assertEqual('passed', result['status'], result)

    def test_console_bundle_with_failed_commands_is_failure(self):
        self.assertIn('Console bundle failed', str(self.console_bundle('failed-with-file')['errors']))

    def test_console_bundle_that_ends_without_a_result_file_says_why(self):
        for name, counts in (('plain', 'executed=2 failed=0'), ('failed-plain', 'executed=2 failed=1')):
            with self.subTest(name=name):
                began = time.monotonic()
                result = self.console_bundle(name)
                self.assertEqual('failed', result['status'])
                self.assertIn(counts, str(result['errors']))
                self.assertIn('"result": true', str(result['errors']))
                self.assertLess(time.monotonic() - began, 8)

    def test_only_this_console_bundle_counts_as_ended(self):
        for name in ('no-end', 'other-name', 'other-channel'):
            with self.subTest(name=name):
                self.assertIn('deadline', str(self.console_bundle(name, timeout=2)['errors']))

    MARK = '[DevToolkit][MARK] side=SERVER worldTick=1 label='

    def owner_wait_session(self, steps, release, timeout_seconds=15):
        """Run a session; when it records owner-wait, send the server console lines from another thread."""
        plan = {'schema': 1, 'timeoutSeconds': timeout_seconds, 'stopSeconds': 1, 'steps': steps}
        with contextlib.redirect_stdout(self.sink), patch.object(Game, 'command', lambda _: [sys.executable, str(FAKE), 'server']):
            session = Session(self.root, plan)

            def releaser():
                end = time.monotonic() + 10
                while time.monotonic() < end:
                    if any(e['event'] == 'owner-wait' for e in session.events) and 'server' in session.games:
                        time.sleep(.5)
                        for line in release:
                            session.record('test-sent', line=line)
                            session.games['server'].send_console(line)
                            time.sleep(.3)
                        return
                    time.sleep(.05)
            thread = threading.Thread(target=releaser)
            thread.start()
            result = session.run()
            thread.join()
        names = [e['event'] for e in session.events]
        return result, session, names

    def test_owner_wait_ends_only_on_a_fresh_toolkit_mark(self):
        result, session, names = self.owner_wait_session(
            [{'action': 'start', 'side': 'server', 'timeout': 3},
             {'action': 'ownerWait', 'side': 'server', 'contains': 'OWNER_DONE'}],
            ['OWNER_DONE said in chat', self.MARK + 'OWNER_DONE_LATER', self.MARK + 'OWNER_DONE'])
        self.assertEqual('passed', result['status'], result)
        self.assertEqual(1, names.count('owner-wait-released'))
        sent = [e['line'] for e in session.events if e['event'] == 'test-sent']
        self.assertEqual(3, len(sent))
        last_sent = max(i for i, n in enumerate(names) if n == 'test-sent')
        self.assertGreater(names.index('owner-wait-released'), last_sent)

    def test_owner_wait_ignores_a_mark_written_before_it(self):
        result, session, names = self.owner_wait_session(
            [{'action': 'start', 'side': 'server', 'timeout': 3},
             {'action': 'console', 'side': 'server', 'text': self.MARK + 'OWNER_DONE', 'contains': 'label=OWNER_DONE', 'timeout': 3},
             {'action': 'ownerWait', 'side': 'server', 'contains': 'OWNER_DONE'}], [], timeout_seconds=5)
        self.assertEqual('failed', result['status'])
        self.assertIn('owner-wait', names)
        self.assertIn('deadline', str(result['errors']))
        self.assertGreater(names.index('failure'), names.index('owner-wait'))
        self.assertNotIn('owner-wait-released', names)

    def test_owner_wait_needs_a_running_process(self):
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3},
                               {'action': 'interrupt', 'side': 'server'},
                               {'action': 'ownerWait', 'side': 'server', 'contains': 'OWNER_DONE'}], allowInterruptionTest=True)
        self.assertEqual('failed', result['status'])
        self.assertIn('not running', str(result['errors']))

    def test_owner_wait_has_no_timer_of_its_own(self):
        for step in ({'action': 'ownerWait', 'side': 'server', 'contains': 'OWNER_DONE', 'timeout': 600},
                     {'action': 'ownerWait', 'side': 'server', 'contains': 'X'},
                     {'action': 'ownerWait', 'side': 'server', 'contains': 'two words'},
                     {'action': 'ownerWait', 'side': 'server', 'contains': '{run}_DONE'},
                     {'action': 'ownerWait', 'contains': 'OWNER_DONE'}):
            with self.subTest(step=step), self.assertRaises(RuntimeErrorDetail):
                validate_plan({'schema': 1, 'steps': [step]})
        validate_plan({'schema': 1, 'steps': [{'action': 'ownerWait', 'side': 'client', 'contains': 'OWNER_DONE'}]})

    def server_world(self, result):
        evidence = Path(result['evidence'])
        configured = next(e for e in json.loads((evidence / 'events.json').read_text()) if e['event'] == 'server-configured')
        return (evidence / '000-server/before/server.properties').read_text(), configured

    def test_older_manifest_keeps_the_flat_world_without_a_seed(self):
        self.assertNotIn('world', self.manifest)
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
        self.assertEqual('passed', result['status'], result['errors'])
        properties, configured = self.server_world(result)
        self.assertIn('\nlevel-type=FLAT\ngenerator-settings=3;minecraft:bedrock,2*minecraft:dirt,minecraft:grass;1;\n', properties)
        self.assertNotIn('level-seed', properties)
        self.assertEqual({'type': 'FLAT', 'seed': None}, configured['world'])
        self.assertFalse(configured['existingWorld'])

    def test_profile_world_type_and_seed_reach_the_server_settings(self):
        self.manifest['world'] = {'type': 'DEFAULT', 'seed': -4172144997902289642}
        write_json(self.root / 'runtime.json', self.manifest)
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
        self.assertEqual('passed', result['status'], result['errors'])
        properties, configured = self.server_world(result)
        self.assertIn('\nlevel-type=DEFAULT\ngenerator-settings=\nlevel-seed=-4172144997902289642\n', properties)
        self.assertEqual(self.manifest['world'], configured['world'])
        self.assertEqual(self.manifest['world'], json.loads((Path(result['evidence']) / 'runtime.json').read_text())['world'])

    def test_view_distance_of_the_manifest_reaches_the_server_settings(self):
        for recorded, wanted in ((None, 4), ({'client': 16, 'server': 12}, 12)):
            with self.subTest(recorded=recorded):
                if recorded:
                    self.manifest['viewDistance'] = recorded
                    write_json(self.root / 'runtime.json', self.manifest)
                result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
                self.assertEqual('passed', result['status'], result['errors'])
                properties, configured = self.server_world(result)
                self.assertIn(f'\nview-distance={wanted}\n', properties)
                self.assertEqual(wanted, configured['viewDistance'])

    def mod_world(self, kind):
        self.manifest['world'] = {'type': kind, 'modded': True, 'seed': None}
        write_json(self.root / 'runtime.json', self.manifest)
        return self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])

    def test_world_type_of_a_mod_is_checked_after_the_world_was_saved(self):
        result = self.mod_world('BIOMESOP')
        self.assertEqual('passed', result['status'], result['errors'])
        self.assertIn('\nlevel-type=BIOMESOP\ngenerator-settings=\n', self.server_world(result)[0])
        events = json.loads((Path(result['evidence']) / 'events.json').read_text())
        self.assertEqual([{'wanted': 'BIOMESOP', 'used': 'biomesop'}], [{k: e[k] for k in ('wanted', 'used')} for e in events if e['event'] == 'mod-world-type'])

    def test_unregistered_world_type_of_a_mod_fails_the_session(self):
        for kind, text in (('UNKNOWN', 'The new world has the type default, not UNKNOWN'),
                           ('NOT_SAVED', 'The type of the new world could not be read')):
            with self.subTest(kind=kind):
                shutil.rmtree(self.root / 'server/runtime-test', ignore_errors=True)
                result = self.mod_world(kind)
                self.assertEqual('failed', result['status'])
                self.assertIn(text, str(result['errors']))

    def test_the_next_session_does_not_accept_a_world_of_the_wrong_type(self):
        for kind, status in (('BIOMESOP', 'passed'), ('UNKNOWN', 'failed')):
            shutil.rmtree(self.root / 'server/runtime-test', ignore_errors=True)
            self.mod_world(kind)
            (self.root / 'server/child-pid.txt').unlink()
            result = self.mod_world(kind)
            self.assertEqual(status, result['status'], result['errors'])
            self.assertEqual('default' if status == 'failed' else 'biomesop', next(
                e['existingWorldType'] for e in json.loads((Path(result['evidence']) / 'events.json').read_text()) if e['event'] == 'server-configured'))
            self.assertEqual(status == 'passed', (self.root / 'server/child-pid.txt').exists())
        self.assertIn('The existing world has the type default, not UNKNOWN', str(result['errors']))
        (self.root / 'server/runtime-test/level.dat').write_bytes(b'no world')
        self.assertIn('The type of the existing world could not be read', str(self.mod_world('BIOMESOP')['errors']))

    def test_a_failed_record_of_the_world_type_does_not_stop_the_end_of_the_session(self):
        record = Session.record

        def broken(session, event, **values):
            if event == 'mod-world-type':
                raise OSError('disk full')
            return record(session, event, **values)
        with patch.object(Session, 'record', broken):
            result = self.mod_world('BIOMESOP')
        self.assertEqual('failed', result['status'])
        self.assertIn('disk full', str(result['errors']))
        self.assertEqual([], list(self.root.rglob('local-join.secret')))

    def test_existing_world_is_left_alone_and_recorded(self):
        level = self.root / 'server/runtime-test/level.dat'
        level.parent.mkdir()
        level.write_bytes(b'prepared world settings')
        self.manifest['world'] = {'type': 'AMPLIFIED', 'seed': 7}
        write_json(self.root / 'runtime.json', self.manifest)
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
        self.assertEqual('passed', result['status'], result['errors'])
        _, configured = self.server_world(result)
        self.assertTrue(configured['existingWorld'])
        self.assertEqual(sha256(level), configured['levelDatSha256'])
        self.assertEqual(b'prepared world settings', level.read_bytes())

    def test_unknown_manifest_world_is_refused_before_launch(self):
        for world in ({'type': 'FLAT\nmotd=x'}, {'type': 'flat'}, {'seed': '12'}, {'type': 'FLAT', 'generator': 'x'}):
            with self.subTest(world=world):
                self.manifest['world'] = world
                write_json(self.root / 'runtime.json', self.manifest)
                with self.assertRaisesRegex(RuntimeErrorDetail, 'world'):
                    self.session([{'action': 'start', 'side': 'server'}])
                self.assertFalse((self.root / 'active.lock').exists())
                self.assertFalse((self.root / 'server/server.properties').exists())

    def test_entry_point_runs_in_python_isolated_mode(self):
        absent = str(Path(self.tmp.name).resolve() / 'absent')
        for args, code in ((['--help'], 0),
                           (['run', '--root', absent, '--plan', absent + '.json'], 1),
                           (['prepare', '--profile', absent + '.json', '--workspace', absent, '--name', 'x'], 1),
                           (['refresh', '--root', absent, '--jar', absent + '.jar', '--from-sha256', '0' * 64, '--sha256', '1' * 64], 1)):
            with self.subTest(action=args[0]):
                run = subprocess.run([sys.executable, '-I', str(TOOL / 'runtime.py'), *args], cwd=self.tmp.name,
                                     capture_output=True, text=True, timeout=60)
                output = run.stdout + run.stderr
                self.assertNotIn('No module named', output)
                self.assertNotIn('ImportError', output)
                self.assertEqual(code, run.returncode, output)
                if code:
                    self.assertEqual('failed', json.loads(run.stderr)['status'])

    def test_evidence_keeps_the_launch_arguments(self):
        (self.root / 'server.args').write_text('"-Dexample.flag=true"\n')
        result = self.session([{'action': 'start', 'side': 'server', 'timeout': 3}])
        self.assertEqual('passed', result['status'])
        self.assertIn('example.flag', (Path(result['evidence']) / 'server.args').read_text())

    def test_java_8_command_passes_the_verified_arguments_directly(self):
        args = ['-Dfile.encoding=UTF-8', '-cp', 'C:/runtime/a b.jar;C:/runtime/c.jar', 'main.Class', 'say "hi"']
        java_args(self.root / 'server.args', args)
        self.assertEqual(args, read_java_args(self.root / 'server.args'))
        self.manifest['argFile'] = False
        write_json(self.root / 'runtime.json', self.manifest)
        session_command = None
        with contextlib.redirect_stdout(self.sink):
            session = Session(self.root, {'schema': 1, 'steps': [{'action': 'start', 'side': 'server'}]})
            session.evidence.mkdir(parents=True)
            probe = Game(session, 'server', 'probe')
            session_command = probe.command()
            probe.log_handle.close()
        self.assertEqual([sys.executable, *args], session_command)
        (self.root / 'server.args').write_text('not quoted\n')
        with contextlib.redirect_stdout(self.sink):
            probe = Game(session, 'server', 'probe2')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'argument file format'):
            probe.command()
        probe.log_handle.close()

    def test_java_8_command_refuses_an_overlong_command_line(self):
        java_args(self.root / 'server.args', ['-cp', ';'.join('C:/runtime/library-' + str(n) + '.jar' for n in range(1500)), 'main.Class'])
        self.manifest['argFile'] = False
        write_json(self.root / 'runtime.json', self.manifest)
        with contextlib.redirect_stdout(self.sink):
            session = Session(self.root, {'schema': 1, 'steps': [{'action': 'start', 'side': 'server'}]})
            session.evidence.mkdir(parents=True)
            probe = Game(session, 'server', 'probe')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'command-line limit'):
            probe.command()
        probe.log_handle.close()

    def test_older_manifest_without_arg_file_uses_the_argument_file(self):
        self.assertNotIn('argFile', self.manifest)
        with contextlib.redirect_stdout(self.sink):
            session = Session(self.root, {'schema': 1, 'steps': [{'action': 'start', 'side': 'server'}]})
            session.evidence.mkdir(parents=True)
            probe = Game(session, 'server', 'probe')
        self.assertEqual([sys.executable, '@' + str(self.root / 'server.args')], probe.command())
        probe.log_handle.close()

    def test_unsafe_relative_paths(self):
        for value in ('../x', '/absolute', 'a/../b', 'a\\b', 'C:/x', 'x:stream', 'NUL.txt', 'a./b'):
            with self.subTest(value=value), self.assertRaises(RuntimeErrorDetail):
                relative(value)

    def test_hardlinked_runtime_file_refused(self):
        source = self.root / 'libraries/input.jar'
        os.link(source, self.root / 'libraries/link.jar')
        with self.assertRaisesRegex(RuntimeErrorDetail, 'Hard-linked'):
            check_tree(self.root)

    def test_junction_to_reference_is_refused(self):
        reference = self.root.parent / 'reference'
        reference.mkdir()
        junction = self.root / 'junction'
        subprocess.run(['cmd', '/d', '/c', 'mklink', '/J', str(junction), str(reference)], check=True, capture_output=True)
        try:
            with self.assertRaisesRegex(RuntimeErrorDetail, 'reparse'):
                check_tree(self.root)
        finally:
            os.rmdir(junction)

    def test_bad_plan_rejected_before_process(self):
        for step in ({'action': 'unknown'}, {'action': 'console', 'side': 'server', 'text': 'a\nb', 'contains': 'x'},
                     {'action': 'request', 'side': 'client', 'text': 'quit', 'expect': 'failed'}):
            with self.subTest(step=step), self.assertRaises(RuntimeErrorDetail):
                validate_plan({'schema': 1, 'steps': [step]})

    def test_missing_and_changed_cached_inputs(self):
        with self.assertRaises(RuntimeErrorDetail):
            verify_file(self.root / 'absent.jar', '0' * 64)
        with self.assertRaises(RuntimeErrorDetail):
            verify_file(self.root / 'libraries/input.jar', '0' * 64)

    def test_metadata_platform_rules(self):
        self.assertFalse(allowed({'rules': [{'action': 'allow', 'os': {'name': 'linux'}}]}))
        self.assertTrue(allowed({'rules': [{'action': 'allow', 'os': {'name': 'windows'}}]}))

    def test_windows_job_kills_child_on_close(self):
        job = Job()
        child = job.start([sys.executable, '-c', 'import time; time.sleep(60)'], stdout=subprocess.DEVNULL)
        job.close()
        child.wait(timeout=5)
        self.assertIsNotNone(child.returncode)

    def test_evidence_update_survives_temporary_windows_reader(self):
        path = self.root / 'evidence.json'
        write_json(path, {'value': 'old'})
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        api.CreateFileW.restype = wintypes.HANDLE
        api.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = api.CreateFileW(str(path), 0x80000000, 1, None, 3, 0, None)
        self.assertNotEqual(ctypes.c_void_p(-1).value, handle)
        release = threading.Timer(.25, lambda: api.CloseHandle(handle))
        release.start()
        try:
            write_json(path, {'value': 'new'})
        finally:
            release.join()
        self.assertEqual('new', json.loads(path.read_text())['value'])

    def test_live_toolkit_result_waits_for_windows_writer_to_release(self):
        path = self.root / 'answer.json'
        write_json(path, {'outcome': 'done'})
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        api.CreateFileW.restype = wintypes.HANDLE
        api.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = api.CreateFileW(str(path), 0x40000000, 0, None, 3, 0, None)
        self.assertNotEqual(ctypes.c_void_p(-1).value, handle)
        release = threading.Timer(.25, lambda: api.CloseHandle(handle))
        release.start()
        try:
            self.assertIsNone(maybe_json(path))
            self.assertEqual('done', wait_until(lambda: maybe_json(path), 2)['outcome'])
        finally:
            release.join()

    def test_abrupt_supervisor_exit_kills_only_owned_child(self):
        parent = subprocess.Popen([sys.executable, str(FAKE), 'job-parent'], cwd=self.root,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        sibling = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], creationflags=subprocess.CREATE_NO_WINDOW)
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        api.OpenProcess.restype = wintypes.HANDLE
        api.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        api.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = None
        try:
            path = self.root / 'job-child-pid.txt'
            wait_until(lambda: path.exists() and path.stat().st_size > 0, 5, [parent])
            handle = api.OpenProcess(0x100000, False, int(path.read_text()))
            self.assertTrue(handle)
            parent.kill()
            parent.wait(5)
            self.assertEqual(0, api.WaitForSingleObject(handle, 5000))
            self.assertIsNone(sibling.poll())
        finally:
            if parent.poll() is None:
                parent.kill()
                parent.wait(5)
            sibling.kill()
            sibling.wait(5)
            if handle:
                api.CloseHandle(handle)


if __name__ == '__main__':
    unittest.main()
