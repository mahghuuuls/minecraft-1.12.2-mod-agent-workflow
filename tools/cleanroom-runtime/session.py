"""Bounded sessions over Java stdin and the Agent Test Toolkit file protocol."""
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import threading
import time
import uuid
import zlib

from common import (DEFAULT_VIEW_DISTANCE, FLAT_GENERATOR, bounded, check_tree, patient, plain_path, read_json, relative, require,
                    separate, sha256, verify_file, world_settings, write_json)
from fixtures import LaunchFixture, validate_start_fixture
from windows_job import Job
import game_window


def read_java_args(path):
    """Arguments from a file written by prepare.java_args: one double-quoted argument per line."""
    result = []
    for line in path.read_text(encoding='utf-8').rstrip('\n').split('\n'):
        require(len(line) >= 2 and line[0] == '"' and line[-1] == '"', 'Unexpected launch argument file format')
        result.append(line[1:-1].replace('\\"', '"'))
    return result


def maybe_json(path):
    try:
        return read_json(path)
    except (FileNotFoundError, PermissionError, json.JSONDecodeError):
        return None


STARTUP_QUERY = ('StartupQuery', 'fml.queryResult')


def exit_hint(child):
    """A short reason from the process's own console log, when the tool can name one."""
    path = getattr(child, 'console_log', None)
    try:
        text = path.read_text(encoding='utf-8', errors='replace') if path else ''
    except OSError:
        return ''
    if any(mark in text for mark in STARTUP_QUERY):
        return ('. Forge asked a startup question and the profile\'s query result answered it, which stops the start: '
                'read the question in the console log; a missing support mod (Cleanroom 0.7.19-alpha needs Fugue and '
                'Scalar Legacy) or a changed world is the usual cause')
    if 'MissingModsException' in text:
        return '. Forge reports a missing required mod (MissingModsException): the console log names the mod and the version it needs'
    return ''


def wait_until(test, timeout, processes=(), deadline=None):
    end = min(time.monotonic() + timeout, deadline or float('inf'))
    while True:
        for child in processes:
            require(child.poll() is None, f'Owned process {child.pid} exited unexpectedly: {child.returncode}' + exit_hint(child))
        value = test()
        if value:
            return value
        if time.monotonic() >= end:
            raise TimeoutError('Runtime condition deadline expired')
        time.sleep(.1)


class Ownership:
    def __init__(self, root, evidence):
        self.path = root / 'active.lock'
        self.token = uuid.uuid4().hex
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump({'pid': os.getpid(), 'token': self.token, 'evidence': str(evidence)}, stream)

    def close(self):
        require(read_json(self.path).get('token') == self.token, 'Ownership changed; retaining lock')
        self.path.unlink()


def generator_name(level):
    """The world type that a level.dat names, None when it cannot be read."""
    try:
        data = gzip.decompress(level.read_bytes())
    except (OSError, EOFError, zlib.error):
        return None
    tag = b'\x08\x00\x0dgeneratorName'  # NBT: a text, the length of its name, its name
    at = data.find(tag)
    if at < 0:
        return None
    at += len(tag)
    return data[at + 2:at + 2 + int.from_bytes(data[at:at + 2], 'big')].decode('utf-8', 'replace')


def validate_plan(plan):
    require(plan.get('schema') == 1, 'Expected session schema 1')
    bounded(plan.get('timeoutSeconds', 600), 1, 7200, 'timeoutSeconds')
    bounded(plan.get('stopSeconds', 30), 1, 180, 'stopSeconds')
    if 'player' in plan:
        require(isinstance(plan['player'], str) and bool(re.fullmatch('[A-Za-z0-9_]{1,16}', plan['player'])), 'Invalid session player name')
    steps = plan.get('steps')
    require(isinstance(steps, list) and 0 < len(steps) <= 500, 'Use 1..500 session steps')
    actions = {'start', 'stop', 'console', 'bundle', 'request', 'screenshot', 'pair', 'interrupt', 'waitLog', 'ownerWait', 'expectExit'}
    for step in steps:
        require(step.get('action') in actions, 'Unknown session action')
        if step['action'] != 'pair':
            require(step.get('side') in ('server', 'client'), 'Each action needs a runtime side')
        if step['action'] == 'pair':
            require(type(step.get('returning', False)) is bool, 'Pair returning must be true or false')
        validate_start_fixture(step)
        if 'window' in step:
            require(step['action'] == 'start' and step.get('side') == 'client' and step['window'] in (game_window.BEHIND, game_window.FRONT),
                    'window is behind or front, on a client start')
        if step['action'] == 'ownerWait':
            # Only the agent's fresh marker or the session deadline ends it; a timer cannot release an owner pause.
            require('timeout' not in step, 'ownerWait has no timeout; the session deadline bounds it')
            marker = step.get('contains', '')
            require(isinstance(marker, str) and bool(re.fullmatch('[A-Za-z0-9_.-]{4,128}', marker)), 'ownerWait needs a Toolkit mark label of 4..128 letters, digits, _ . or -')
            continue
        bounded(step.get('timeout', 120), .1, 1800, 'step timeout')
        if step['action'] in ('console', 'request'):
            value = step.get('text', '')
            # A Toolkit request line may have 2048 characters since 1.16.0; an older Toolkit refuses more than 512.
            limit = 2048 if step['action'] == 'request' else 512
            require(isinstance(value, str) and 0 < len(value) <= limit and all(32 <= ord(c) <= 126 for c in value), f'Commands must be one printable ASCII line of 1..{limit} characters')
        if step['action'] == 'console':
            require(step['side'] == 'server' and bool(step.get('contains')), 'Console steps need an expected fresh log marker')
        if step['action'] == 'request':
            require(step.get('channel', 'inbox') in ('inbox', 'client-inbox'), 'Invalid Toolkit channel')
            require(step.get('expect', 'done') in ('done', 'failed', 'refused'), 'Invalid expected Toolkit result')
            if step.get('expect', 'done') != 'done':
                require(bool(step.get('reason')), 'Negative requests need the expected reason')
        if step['action'] == 'bundle':
            require(step['side'] == 'server' and bool(re.fullmatch('[A-Za-z0-9_-]+', step.get('name', ''))), 'Console bundles need a server and safe bundle name')
        if step['action'] == 'waitLog':
            require(bool(step.get('contains')), 'waitLog needs a marker')


# The game only adds files here, so every launch would copy all earlier ones again.
OUTPUT_FOLDERS = ('screenshots', 'crash-reports', 'config/devtool/results')
OUTPUT_INDEX = 'kept-outputs.json'
# How long a console bundle's result file may come after its end in the log.
RESULT_FILE_SECONDS = 5


class Game:
    def __init__(self, session, side, label):
        self.session, self.side, self.label = session, side, label
        self.dir = session.root / side
        self.evidence = session.evidence / label
        self.evidence.mkdir()
        # Retain prior channel state, then remove it from the active game before launch.
        for channel in ('inbox', 'client-inbox', 'server-inbox'):
            source = self.dir / 'config/devtool' / channel
            if source.exists():
                shutil.move(str(source), str(self.evidence / ('previous-' + channel)))
        self.kept = self.earlier_outputs()
        self.snapshot('before')
        self.log_path = self.evidence / 'console.log'
        self.log_handle = self.log_path.open('w', encoding='utf-8')
        self.started = int(time.time() * 1000)
        self.p = None
        self.expected_exit = False
        self.keeper = None
        self.fixture = LaunchFixture(self)

    def start(self, window=game_window.FRONT):
        behind = self.side == 'client' and window == game_window.BEHIND
        self.p = self.session.job.start(self.command(), cwd=self.dir, stdin=subprocess.PIPE,
                                        stdout=self.log_handle, stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                                        **(game_window.launch_options() if behind else {}))
        self.p.console_log = self.log_path
        self.session.record('launched', side=self.side, label=self.label, pid=self.p.pid)
        if behind:
            self.keeper = game_window.Keeper(self.p.pid, self.session.record)

    def release_window(self):
        if self.keeper:
            self.keeper.close()
            self.keeper = None

    def command(self):
        java, args = self.session.manifest['java']['path'], self.session.root / (self.side + '.args')
        if self.side == 'client' and self.session.player != self.session.manifest['player']:
            # A session player: the verified arguments with only the --username value changed, kept with the evidence.
            values = read_java_args(args)
            index = values.index('--username') + 1
            require(values[index] == self.session.manifest['player'], 'Unexpected --username in the client arguments')
            values[index] = self.session.player
            args = self.evidence / 'client-session.args'
            # Same format as prepare.java_args, which read_java_args reads back.
            args.write_text('\n'.join('"' + v.replace('"', '\\"') + '"' for v in values) + '\n', encoding='utf-8')
            self.session.record('session-player', side=self.side, player=self.session.player)
        if self.session.manifest.get('argFile', True):
            return [java, '@' + str(args)]
        # Java 8 has no @argument files: pass the same verified arguments directly.
        command = [java, *read_java_args(args)]
        require(len(subprocess.list2cmdline(command)) < 32000, 'Launch command exceeds the Windows command-line limit')
        return command

    def log(self):
        return self.log_path.read_text(encoding='utf-8', errors='replace')

    def wait(self, test, timeout):
        return wait_until(test, timeout, [g.p for g in self.session.games.values() if g.p and not g.expected_exit], self.session.deadline)

    def fresh_mark(self, label):
        """A test for a Toolkit mark line with exactly this label, written to this console log after now.

        Reads only the new bytes on each poll and checks complete lines, so an ordinary log or chat line cannot release it."""
        pattern = re.compile(rb'\[DevToolkit\]\[MARK\].* label=' + re.escape(label.encode('ascii')) + rb'(?:\s|$)')
        with self.log_path.open('rb') as stream:
            state = {'position': stream.seek(0, 2), 'partial': b''}

        def test():
            with self.log_path.open('rb') as stream:
                stream.seek(state['position'])
                chunk = stream.read()
            state['position'] += len(chunk)
            lines = (state['partial'] + chunk).split(b'\n')
            state['partial'] = lines.pop()
            return any(pattern.search(line.rstrip(b'\r')) for line in lines)
        return test

    def ready(self, timeout):
        if self.side == 'server':
            self.wait(lambda: 'Done (' in self.log(), timeout)
        else:
            self.wait(lambda: (maybe_json(self.dir / 'config/devtool/client-inbox/status.json') or {}).get('startedAtMillis', 0) >= self.started, timeout)
        self.session.record('ready', side=self.side, label=self.label)

    def send_console(self, text):
        require(self.p.poll() is None, 'Cannot send to an exited server')
        self.p.stdin.write(text + '\n')
        self.p.stdin.flush()

    def console_bundle(self, name, timeout):
        """Run a bundle from the server console and return its result file.

        The Toolkit writes that file only for a bundle with "result": true. Without it the end of the bundle shows in
        the log alone, so an ended bundle with no file stops the session with the reason instead of the whole timeout."""
        started, offset, ended = int(time.time() * 1000), len(self.log()), None
        bundle = r' bundle=' + re.escape(name) + r' '
        end = re.compile(r'\[BUNDLE_START\][^\n]*' + bundle + r'[^\n]* channel=console\b.*?'
                         r'\[BUNDLE_END\][^\n]*' + bundle + r'[^\n]*\bexecuted=(\d+) failed=(\d+)[^\n]*\n', re.DOTALL)
        self.send_console('devtool run ' + name)

        def result():
            nonlocal ended
            for path in (self.dir / 'config/devtool/results').glob(name + '-*.json'):
                data = maybe_json(path) or {}
                if data.get('startedAtMillis', 0) >= started:
                    return data
            match = end.search(self.log()[offset:])
            if match:
                ended = ended or time.monotonic()
                require(time.monotonic() - ended < RESULT_FILE_SECONDS,
                        f'Bundle {name} ended (executed={match[1]} failed={match[2]}) but wrote no result file. '
                        'The bundle action needs "result": true in the bundle definition')
            return None
        return self.wait(result, timeout)

    def request(self, text, channel='inbox', timeout=120, expect='done', reason=None, cleanup=False):
        inbox = self.dir / 'config/devtool' / channel
        waiter = (lambda test, seconds: wait_until(test, seconds, [self.p])) if cleanup else self.wait
        waiter(lambda: (inbox / 'status.json').exists(), timeout)
        request_id = 'run-' + uuid.uuid4().hex
        temp = inbox / (request_id + '.tmp')
        temp.write_text(text + '\n', encoding='ascii')
        patient(temp.rename, inbox / (request_id + '.req'))
        answer = waiter(lambda: maybe_json(inbox / (request_id + '.result.json')), timeout)
        require(answer.get('id') == request_id and answer.get('request') == text, 'Toolkit answer identity mismatch')
        self.session.record('request', side=self.side, text=text, answer=answer)
        if expect is not None:
            require(answer.get('outcome') == expect, f'Unexpected Toolkit result: {answer}')
        if reason:
            require(answer.get('reason') == reason, 'Unexpected failure reason')
        if text.startswith('run ') and 'resultFile' in answer:
            result = read_json(self.dir / 'config/devtool/results' / relative(answer['resultFile']))
            require(result.get('requestId') == request_id, 'Stale or unrelated bundle result')
            self.session.record('bundle-result', side=self.side, result=result)
        return answer

    def earlier_outputs(self):
        """The output index of this side's latest earlier launch: game path -> size, time and its copy under evidence/."""
        indexes = [p for p in self.session.evidence.parent.glob(f'*/*-{self.side}/{OUTPUT_INDEX}')
                   if p.parent != self.evidence]
        if not indexes:
            return {}
        # Session folders and launch labels both start with their order.
        return read_json(max(indexes, key=lambda p: (p.parent.parent.name, p.parent.name)))['files']

    def keep_outputs(self, phase):
        """Copy the output files no launch's evidence holds yet, and record where the copy of every present one is."""
        root, now = self.session.evidence.parent, {}
        for folder in OUTPUT_FOLDERS:
            for path in sorted((self.dir / folder).rglob('*')):
                if not path.is_file():
                    continue
                name, info = path.relative_to(self.dir).as_posix(), path.stat()
                entry = self.kept.get(name)
                if not (entry and entry['bytes'] == info.st_size and entry['mtimeNs'] == info.st_mtime_ns
                        and (root / relative(entry['copy'])).is_file()):
                    dest = self.evidence / phase / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, dest)
                    entry = {'bytes': info.st_size, 'mtimeNs': info.st_mtime_ns, 'copy': dest.relative_to(root).as_posix()}
                now[name] = entry
        self.kept = now
        write_json(self.evidence / OUTPUT_INDEX, {'schema': 1, 'files': now})

    def snapshot(self, phase):
        check_tree(self.dir)

        def skipped(folder, names):
            inside = Path(folder).relative_to(self.dir)
            return [n for n in names if n == 'local-join.secret' or (inside / n).as_posix() in OUTPUT_FOLDERS]
        for name in ('config', 'scripts', 'logs'):
            source = self.dir / name
            if source.exists():
                shutil.copytree(source, self.evidence / phase / name, ignore=skipped, dirs_exist_ok=True)
        self.keep_outputs(phase)
        for name in ('options.txt', 'server.properties', 'eula.txt', 'ops.json'):
            if (self.dir / name).exists():
                dest = self.evidence / phase / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.dir / name, dest)

    def quit_channel(self, timeout):
        """The client channel's quit, retried while the Toolkit answers busy because a world join is still running.

        Toolkit 1.13.0 answers connect, open and create only after the join, so busy is rare there; an older Toolkit
        can answer a connect done while the joining screen still shows. All attempts share one stop timeout."""
        end = time.monotonic() + timeout
        answer = self.request('quit', 'client-inbox', timeout=timeout, expect=None, cleanup=True)
        attempts = 1
        while answer.get('outcome') == 'refused' and answer.get('reason') == 'busy':
            left = end - time.monotonic()
            require(left > .25, f'Client quit still refused busy (a world join in progress) after {attempts} attempts '
                                f'in {timeout} s; the stop falls back to a forced cleanup')
            self.session.record('quit-busy-retry', side=self.side, label=self.label, attempt=attempts + 1)
            time.sleep(.25)
            answer = self.request('quit', 'client-inbox', timeout=left - .25, expect=None, cleanup=True)
            attempts += 1
        return answer

    def stop(self):
        failed = None
        timeout = self.session.plan.get('stopSeconds', 30)
        try:
            if self.p and self.p.poll() is None:
                try:
                    if self.side == 'server':
                        self.send_console('stop')
                    else:
                        # The client's own channel first: it needs no operator rights and works in a world
                        # since Toolkit 1.11.0. An older one refuses inWorld, and then the world's inbox asks.
                        answer = self.quit_channel(timeout)
                        if answer.get('outcome') == 'refused' and answer.get('reason') == 'inWorld':
                            server = self.session.games.get('server')
                            asker = server if server and server.p.poll() is None else self
                            asker.request('client quit', timeout=timeout, cleanup=True)
                        else:
                            require(answer.get('outcome') == 'done', f'Unexpected Toolkit result: {answer}')
                    self.p.wait(timeout)
                    require(self.p.returncode == 0, f'Nonzero shutdown: {self.p.returncode}')
                    self.session.record('stopped', side=self.side, label=self.label, exitCode=self.p.returncode)
                except Exception as exc:
                    failed = exc
                    self.session.record('forced-cleanup', side=self.side, label=self.label, reason=str(exc))
                    if self.p.poll() is None:
                        self.p.kill()
                        self.p.wait(10)
            elif self.p:
                require(self.expected_exit, f'Unexpected early exit: {self.p.returncode}')
        finally:
            if self.p and self.p.poll() is None:
                self.p.kill()
                self.p.wait(10)
            if self.p and self.p.stdin:
                self.p.stdin.close()
            self.log_handle.close()
            try:
                self.snapshot('after')
            finally:
                self.fixture.restore()
        if failed:
            raise failed


def read_manifest(root):
    require(not (root / 'preparing.json').exists(), 'Runtime preparation is incomplete')
    manifest = read_json(root / 'runtime.json')
    require(manifest.get('schema') == 1 and manifest.get('minecraft') == '1.12.2' and manifest['root'] == str(root), 'Runtime identity mismatch or moved directory')
    for path in manifest['protectedRoots']:
        separate(root, plain_path(path))
    return manifest


def verify_inventory(root, manifest):
    import shared_inputs
    check_tree(root)
    shared_inputs.verify(root, manifest)
    if 'profileSha256' in manifest:
        verify_file(root / 'profile.json', manifest['profileSha256'])
    verify_file(manifest['java']['path'], manifest['java']['sha256'])
    for path, digest in manifest['immutable'].items():
        verify_file(root / relative(path), digest)
    verify_mod_inventory(root, manifest)


def verify_mod_inventory(root, manifest):
    # No unlisted JARs may enter the runtime unnoticed.
    for side in ('client', 'server'):
        actual = {p.relative_to(root).as_posix() for p in (root / side / 'mods').rglob('*.jar')}
        expected = {p for p in manifest['immutable'] if p.startswith(side + '/mods/')}
        generated = manifest.get('allowedGenerated', {}).copy()
        # Cleanroom also extracts this declared LLibrary child at its Maven coordinate.
        # Use the preparation-time hash of the embedded bytes, including for older manifests.
        core = 'llibrary-core-1.0.11-1.12.2.jar'
        embedded = f'{side}/mods/1.12.2/{core}'
        if manifest.get('cleanroom') and embedded in generated:
            generated[f'{side}/mods/memory_repo/net/ilexiconn/llibrary-core/1.0.11-1.12.2/{core}'] = generated[embedded]
        require(expected <= actual and actual <= expected | set(generated), f'Mod inventory changed for {side}')
        for path in actual - expected:
            verify_file(root / relative(path), generated[path])


class Session:
    def __init__(self, root, plan, job_factory=Job):
        self.root = plain_path(root)
        self.plan = plan
        validate_plan(plan)
        self.manifest = read_manifest(self.root)
        mode = self.manifest.get('runtimeMode', 'paired')
        require(mode in ('paired', 'client', 'server'), 'Unknown prepared runtime mode')
        if mode != 'paired':
            require(all(s['action'] != 'pair' and s.get('side') == mode for s in plan['steps']),
                    f'Plan needs a side missing from this {mode}-only installation')
        # Runtimes prepared before the world option have no entry and keep the flat world.
        self.world = world_settings(self.manifest.get('world'))
        self.view_distance = self.manifest.get('viewDistance', DEFAULT_VIEW_DISTANCE)['server']
        require(self.manifest['authorization'].get('toolkitActions') is True and self.manifest['authorization'].get('eulaAccepted') is True, 'Recorded runtime authorization missing')
        if any(s['action'] == 'start' and s['side'] == 'client' for s in plan['steps']):
            require(self.manifest['authorization'].get('clientLaunch') is True, 'Graphical client launch has not been authorized')
        if any(s['action'] == 'start' and s['side'] == 'server' for s in plan['steps']):
            require(self.manifest['authorization'].get('serverLaunch') is True, 'Local server launch has not been authorized')
        self.evidence = self.root / 'evidence' / (datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8])
        self.games, self.events, self.port = {}, [], None
        self.new_mod_world = None
        self.job_factory = job_factory
        self.record_lock = threading.Lock()
        self.deadline = time.monotonic() + plan.get('timeoutSeconds', 600)
        self.player = plan.get('player', self.manifest['player'])
        self.player_uuid = str(uuid.UUID(bytes=hashlib.md5(('OfflinePlayer:' + self.player).encode()).digest(), version=3))

    def record(self, event, **values):
        # One writer at a time: events.json is replaced through a fixed temporary name.
        with self.record_lock:
            row = {'time': datetime.datetime.now().isoformat(), 'event': event, **values}
            self.events.append(row)
            print(json.dumps(row), flush=True)
            write_json(self.evidence / 'events.json', self.events)

    def verify(self):
        verify_inventory(self.root, self.manifest)

    def configure_server(self):
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            chosen = self.plan.get('port', 0)
            require(type(chosen) is int and 0 <= chosen <= 65535, 'Invalid port')
            sock.bind(('127.0.0.1', chosen))
            self.port = sock.getsockname()[1]
        # Java binds next. A race is reported by readiness/early-exit, never by killing the listener.
        kind, seed = self.world['type'], self.world['seed']
        world = f'level-type={kind}\ngenerator-settings=' + (FLAT_GENERATOR if kind == 'FLAT' else '') + '\n'
        if seed is not None:
            world += f'level-seed={seed}\n'
        text = f'server-ip=127.0.0.1\nserver-port={self.port}\nonline-mode=false\nlevel-name=runtime-test\n{world}spawn-protection=0\nmax-players=2\nview-distance={self.view_distance}\ngamemode=1\nmax-tick-time=60000\nenable-rcon=false\nenable-query=false\n'
        (self.root / 'server/server.properties').write_text(text, encoding='utf-8')
        write_json(self.root / 'server/ops.json', [{'uuid': self.player_uuid, 'name': self.player, 'level': 4, 'bypassesPlayerLimit': False}])
        require('eula=true' in (self.root / 'server/eula.txt').read_text(), 'Runtime EULA file no longer records acceptance')
        # Minecraft reads type and seed only when it creates the world. The tool never writes into the world folder,
        # so an existing level.dat (an earlier launch's, or one placed before the first run) keeps its own settings.
        level = self.root / 'server/runtime-test/level.dat'
        existing = {'existingWorld': True, 'levelDatSha256': sha256(level)} if level.is_file() else {'existingWorld': False}
        if self.world.get('modded') and not existing['existingWorld']:
            self.new_mod_world = level
        elif self.world.get('modded'):
            existing['existingWorldType'] = generator_name(level)
        self.record('server-configured', port=self.port, bind='127.0.0.1', world=self.world, viewDistance=self.view_distance, **existing)
        # Without this, a second session would accept the DEFAULT world that a failed first one left.
        if 'existingWorldType' in existing:
            self.check_world_type(existing['existingWorldType'], 'existing')

    def check_world_type(self, used, which):
        """Minecraft uses DEFAULT without a word for a type that no loaded mod has registered."""
        wanted = self.world['type']
        require(used is not None, f'The type of the {which} world could not be read from its level.dat, so it is not known to be {wanted}')
        require(used.lower() == wanted.lower(), f'The {which} world has the type {used}, not {wanted}. Does the server have the mod, and is the name right?')

    def expand(self, text, port=None):
        if '{port}' in text:
            if port is None:
                port = self.port
            require(port is not None, 'No server port is active')
            text = text.replace('{port}', str(port))
        return text.replace('{player}', self.player).replace('{run}', self.evidence.name)

    def check_save_names(self):
        for index, step in enumerate(self.plan['steps'], 1):
            if (step['action'] != 'request' or step.get('channel') != 'client-inbox'
                    or step.get('expect', 'done') != 'done'):
                continue
            # A dynamically assigned port may use five digits.
            words = self.expand(step['text'], self.plan.get('port') or 65535).split()
            if words and words[0].lower() in ('create', 'open'):
                require(len(words) >= 2, f'Step {index}: missing Toolkit save name')
                require(len(words[1]) <= 32,
                        f'Step {index}: Toolkit save name "{words[1]}" exceeds 32 characters after expansion')

    def step(self, step, number):
        action, side, timeout = step['action'], step.get('side'), step.get('timeout', 120)
        require(time.monotonic() < self.deadline, 'Session deadline expired')
        if action == 'start':
            require(side not in self.games, f'{side} already started')
            self.verify()
            if side == 'server':
                self.configure_server()
            game = Game(self, side, f'{number:03d}-{side}')
            self.games[side] = game
            game.fixture.stage(step)
            game.start(game_window.choice(self.plan, step))
            try:
                game.ready(timeout)
            finally:
                game.release_window()
            return
        if action == 'pair':
            server, client = self.games.get('server'), self.games.get('client')
            returning = step.get('returning', False)
            require(server and bool(client) == returning,
                    'Pair after server startup and before client startup, or explicitly re-pair a disconnected owned client')
            require(server.p.poll() is None, 'Pair requires the owned server to be running')
            if returning:
                require(client.p.poll() is None, 'Re-pair requires the owned client to be running')
                require(client.label < server.label, 'Re-pair requires a server launched after the existing client')
                screen = client.request('screen', 'client-inbox', timeout=timeout)
                require(screen.get('screen') == 'net.minecraft.client.gui.GuiDisconnected',
                        'Re-pair requires the existing client at the disconnected screen')
            secret = plain_path(server.dir / 'config/devtool/local-join.secret')
            server.wait(secret.exists, timeout)
            target = plain_path(self.root / 'client/config/devtool/local-join.secret')
            shutil.copyfile(plain_path(secret), target)
            if returning:
                self.record('local-pairing-return', clientPid=client.p.pid, serverPid=server.p.pid)
            else:
                self.record('local-pairing', note='ephemeral proof copied only between the two isolated directories')
            return
        require(side in self.games, f'{side} is not running')
        game = self.games[side]
        if action == 'stop':
            try:
                game.stop()
            finally:
                del self.games[side]
        elif action == 'console':
            offset = len(game.log())
            game.send_console(self.expand(step['text']))
            game.wait(lambda: step['contains'] in game.log()[offset:], timeout)
        elif action == 'bundle':
            name = step['name']
            data = game.console_bundle(name, timeout)
            self.record('console-bundle', result=data)
            require(int(data.get('failed', -1)) == 0 and data.get('bundle') == name and data.get('channel') == 'console', 'Console bundle failed or identity mismatched')
        elif action == 'request':
            game.request(self.expand(step['text']), step.get('channel', 'inbox'), timeout, step.get('expect', 'done'), step.get('reason'))
        elif action == 'screenshot':
            require('client' in self.games, 'Screenshot requires a live client')
            client = self.games['client']
            label = 'shot-' + uuid.uuid4().hex[:12]
            game.request('screenshot ' + label + ' 20 hide=hud', timeout=timeout)
            image = client.wait(lambda: next((client.dir / 'screenshots').glob(label + '-*.png'), None), timeout)
            client.wait(lambda: any('side=CLIENT' in line and 'action=saved' in line and image.name in line for line in client.log().splitlines()), timeout)
            self.record('screenshot', file=str(image), sha256=sha256(image))
        elif action == 'interrupt':
            require(self.plan.get('allowInterruptionTest') is True, 'Intentional interruption test is not enabled')
            game.p.kill()
            game.p.wait(10)
            game.expected_exit = True
            self.record('intentional-interruption', side=side, exitCode=game.p.returncode)
        elif action == 'expectExit':
            game.p.wait(min(timeout, max(.1, self.deadline - time.monotonic())))
            require(game.p.returncode == step.get('code', 0), 'Unexpected exit code')
            game.expected_exit = True
            self.record('expected-exit', side=side, exitCode=game.p.returncode)
        elif action == 'waitLog':
            game.wait(lambda: step['contains'] in game.log(), timeout)
        elif action == 'ownerWait':
            require(game.p is not None and game.p.poll() is None, f'{side} process is not running; nothing can release ownerWait')
            test = game.fresh_mark(step['contains'])
            self.record('owner-wait', side=side, contains=step['contains'])
            game.wait(test, max(.1, self.deadline - time.monotonic()))
            self.record('owner-wait-released', side=side, contains=step['contains'])

    def run(self):
        from disk_budget import Budget, GROWTH
        check_tree(self.root)
        need = int(os.environ.get(GROWTH, 1024**3))
        require(need > 0, 'Session growth estimate must be positive')
        with Budget('session', [(self.root, need)], runtime=self.root, watch=self.root) as budget:
            budget.data['reuse'] = (self.root / 'evidence').is_dir()
            import shared_inputs
            with shared_inputs.pin(self.root, self.manifest):
                result = self.supervise(budget)
            budget.failed = result['status'] != 'passed'
            for event in self.events:
                if event['event'] == 'ready':
                    budget.data['readySeconds'] = (datetime.datetime.fromisoformat(event['time']).timestamp()
                                                   - budget.data['started'])
                    break
            return result

    def supervise(self, budget):
        ownership = Ownership(self.root, self.evidence)
        errors = []
        self.job = None
        try:
            budget.started_session()
            self.evidence.mkdir(parents=True)
            require(read_manifest(self.root) == self.manifest, 'Runtime changed before session acquired ownership; retry with the intended build')
            write_json(self.evidence / 'plan.json', self.plan)
            shutil.copyfile(self.root / 'runtime.json', self.evidence / 'runtime.json')
            # The launch arguments, including any profile jvmArgs, belong to this run's evidence.
            for name in ('profile.json', 'client.args', 'server.args'):
                if (self.root / name).exists():
                    shutil.copyfile(self.root / name, self.evidence / name)
            for source in Path(__file__).parent.glob('*.py'):
                shutil.copyfile(source, self.evidence / source.name)
            self.check_save_names()
            self.verify()
            self.job = self.job_factory()
            self.record('session-start')
            for i, step in enumerate(self.plan['steps']):
                self.record('step', index=i, specification=step)
                self.step(step, i)
        except Exception as exc:
            errors.append(str(exc))
            self.record('failure', error=str(exc))
        finally:
            # Preserve the server while the client's quit request is processed.
            for side in ('client', 'server'):
                if side in self.games:
                    try:
                        self.games[side].stop()
                    except Exception as exc:
                        errors.append(f'{side} cleanup: {exc}')
            if self.job:
                self.job.close()
            if self.new_mod_world:
                try:
                    used = generator_name(self.new_mod_world)
                    self.record('mod-world-type', wanted=self.world['type'], used=used)
                    self.check_world_type(used, 'new')
                except Exception as exc:
                    errors.append(str(exc))
            for side in ('client', 'server'):
                proof = self.root / side / 'config/devtool/local-join.secret'
                if proof.exists():
                    try:
                        plain_path(proof).unlink()
                    except Exception as exc:
                        errors.append(f'Proof cleanup: {exc}')
            if self.manifest.get('sharedInputs'):
                try:
                    import shared_inputs
                    shared_inputs.verify(self.root, self.manifest)
                    self.record('shared-inputs-verified', groups=self.manifest['sharedInputs'])
                except Exception as exc:
                    errors.append(f'Shared inputs after shutdown: {exc}')
            try:
                ownership.close()
            except Exception as exc:
                errors.append(f'Ownership cleanup: {exc}')
        result = {'status': 'failed' if errors else 'passed', 'errors': errors, 'evidence': str(self.evidence)}
        write_json(self.evidence / 'result.json', result)
        self.record('session-end', **result)
        return result
