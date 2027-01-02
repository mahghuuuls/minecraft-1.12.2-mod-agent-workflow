"""Local disk admission, one waiting installation per slot, and per-campaign resource measurements."""
import argparse
import contextlib
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import uuid

GB = 10**9
ROOT = 'MINECRAFT_MOD_AGENT_DISK_ROOT'
SLOT = 'MINECRAFT_MOD_AGENT_SLOT'
CAMPAIGN = 'MINECRAFT_MOD_AGENT_CAMPAIGN'
GROWTH = 'MINECRAFT_MOD_AGENT_SESSION_BYTES'


def store():
    return Path(os.environ.get(ROOT) or Path.home() / '.minecraft-1.12.2-mod-agent' / 'disk')


def volume(path):
    path = Path(path).resolve()
    if not path.drive or path.drive.startswith('\\\\'):
        raise ValueError('disk budgets require local drive paths')
    return path.anchor.upper()


def level(total, headroom):
    if headroom <= max(20 * GB, total * .05):
        return 'critical'
    if headroom <= total * .10:
        return 'restricted'
    if headroom <= total * .15:
        return 'conserve'
    return 'normal'


def budgets(needs, active):
    result = {}
    for drive, requested in needs.items():
        if type(requested) is not int or requested < 0:
            raise ValueError('expected nonnegative byte counts')
        total, _, free = shutil.disk_usage(drive)
        held = sum(row['remaining'].get(drive, 0) for row in active)
        available = free - held - requested
        result[drive] = dict(free=free, reserved=held, requested=requested, headroom=available,
                             level=level(total, available))
    return result


def acquire(file):
    # The OS releases byte locks on process exit, even if no cleanup code runs.
    import msvcrt
    file.seek(0)
    try:
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        return True
    except OSError as exc:
        if exc.errno != 13:
            raise
        return False


@contextlib.contextmanager
def registry():
    directory = store()
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / 'gate').open('a+b') as gate:
        until = time.monotonic() + 15
        while not acquire(gate):
            if time.monotonic() >= until:
                raise TimeoutError('disk registry busy, retry later')
            time.sleep(.05)
        file = directory / 'state.json'
        state = json.loads(file.read_bytes()) if file.exists() else {'active': {}, 'waiting': {}}
        for token in list(state['active']):
            if uuid.UUID(token).hex != token:
                raise ValueError('invalid disk lease')
            lease = directory / token
            with lease.open('a+b') as probe:
                abandoned = acquire(probe)
            if abandoned:
                del state['active'][token]
                lease.unlink(missing_ok=True)
        for key, path in list(state['waiting'].items()):
            if not Path(path).exists():
                del state['waiting'][key]
        yield state
        temp = directory / 'state.tmp'
        temp.write_text(json.dumps(state), encoding='utf8')
        temp.replace(file)


def footprint(folder):
    """Sample only the named operation tree, never follow linked folders."""
    pending = [folder]
    size = allocated = 0
    while pending:
        try:
            with os.scandir(pending.pop()) as entries:
                for entry in entries:
                    try:
                        info = entry.stat(follow_symlinks=False)
                        if info.st_file_attributes & 0x400:
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(entry.path)
                        else:
                            size += info.st_size
                            high = ctypes.c_ulong()
                            low = ctypes.windll.kernel32.GetCompressedFileSizeW(entry.path, ctypes.byref(high))
                            if low == -1:
                                raise OSError('cannot measure ' + entry.path)
                            allocated += (((low & 0xffffffff) + (high.value << 32) + 4095) // 4096) * 4096
                    except FileNotFoundError:
                        continue
        except FileNotFoundError:
            continue
    return size, allocated


def slot_key(runtime):
    return os.path.normcase(str(runtime.parent)) + '|' + os.environ.get(SLOT, 'default')


def forget(runtime):
    with registry() as state:
        for key, path in list(state['waiting'].items()):
            if Path(path) == runtime:
                del state['waiting'][key]


class Budget:
    def __init__(self, action, needs, *, runtime=None, watch=None):
        self.action = action
        self.runtime = runtime
        self.watch = Path(watch).resolve() if watch else None
        self.needs = {}
        for path, count in needs:
            drive = volume(path)
            if count < 0:
                raise ValueError('negative disk estimate')
            self.needs[drive] = self.needs.get(drive, 0) + count
        if self.watch and volume(self.watch) not in self.needs:
            raise ValueError('include the watched drive in --need')
        self.token = uuid.uuid4().hex
        self.stop = threading.Event()
        self.data = dict(action=action, campaign=os.environ.get(CAMPAIGN, 'default'),
                         checkout=str(Path(__file__).resolve().parents[2]), pid=os.getpid(),
                         runtime=str(runtime) if runtime else None, started=time.time())
        self.failed = False
        self.minimum = {}
        self.warned = set()
        self.reported = set()
        self.baseline = None

    def admit(self, state):
        active = list(state['active'].values())
        drives = budgets(self.needs, active)
        self.data['drives'] = drives
        row = dict(action=self.action, remaining=self.needs.copy(), pid=os.getpid())
        slot = slot_key(self.runtime) if self.runtime else None
        if slot:
            row['slot'] = slot
            row['runtime'] = str(self.runtime)
        for drive, item in drives.items():
            if item['level'] == 'critical':
                raise ValueError(f'{drive} critical disk budget {item}. Defer growth, notify owner and retire verified disposable runs.')
            if item['level'] != 'normal':
                print(f"Disk {drive} {item}. Reuse or retire verified runtimes before preparing more.", file=sys.stderr)
                if self.action in ('prepare', 'staging') and any(
                        drive in x['remaining'] and x['action'] == 'session' for x in active):
                    raise ValueError('disk conservation: defer prefetch until the running session ends')
                if item['level'] == 'restricted' and self.action in ('prepare', 'staging') and any(
                        drive in x['remaining'] and x['action'] in ('prepare', 'staging') and
                        x.get('runtime') != str(self.runtime) for x in active):
                    raise ValueError('restricted disk budget: serialize preparation')
        if slot:
            pending = state['waiting'].get(slot)
            same = [x for x in active if x.get('slot') == slot]
            if self.action in ('staging', 'prepare'):
                if pending or any(x['action'] in ('prepare', 'staging') and not
                                  (self.action == 'prepare' and x['action'] == 'staging' and
                                   x['runtime'] == str(self.runtime)) for x in same):
                    raise ValueError(f'preparation slot full: run or retire {pending or "the preparing installation"} first')
            if self.action == 'session' and any(x['action'] == 'session' for x in same):
                raise ValueError('execution slot already running a session')
        state['active'][self.token] = row

    def __enter__(self):
        self.start = time.monotonic()
        directory = store()
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / self.token
        self.lease = self.path.open('x+b')
        try:
            if not acquire(self.lease):
                raise ValueError('disk lease unavailable')
            with registry() as state:
                self.admit(state)
            self.sample()
            self.thread = threading.Thread(target=self.monitor, daemon=True)
            self.thread.start()
            return self
        except BaseException:
            self.lease.close()
            self.path.unlink(missing_ok=True)
            raise

    def started_session(self):
        # Only after the session acquired ownership of this particular installation.
        forget(self.runtime)

    def progress(self, written, path=None):
        with registry() as state:
            row = state['active'][self.token]
            drive = volume(path or self.watch or self.runtime)
            row['remaining'][drive] = max(0, self.needs[drive] - written)

    def sample(self):
        if self.watch:
            try:
                logical, allocated = footprint(self.watch)
                if self.baseline is None:
                    self.baseline = allocated
                    self.data.update(startBytes=logical, startAllocated=allocated)
                self.data.update(endBytes=logical, endAllocated=allocated,
                                 peakAllocated=max(allocated, self.data.get('peakAllocated', 0)))
                if self.needs[volume(self.watch)]:
                    self.progress(max(0, allocated - self.baseline))
            except OSError as exc:
                self.data['sampleError'] = str(exc)
        for drive in self.needs:
            total, _, free = shutil.disk_usage(drive)
            self.minimum[drive] = min(free, self.minimum.get(drive, free))
            if self.baseline is not None and volume(self.watch) == drive and self.needs[drive] and (
                    self.data['endAllocated'] - self.baseline > self.needs[drive]) and drive not in self.warned:
                self.warned.add(drive)
                print(f'Disk estimate exceeded on {drive}. Recheck free space before more work.', file=sys.stderr)
            if level(total, free) == 'critical' and drive not in self.reported:
                print(f'CRITICAL: {drive} {free} bytes free. Pause new work and preserve safe shutdown.', file=sys.stderr)
                self.reported.add(drive)

    def monitor(self):
        while not self.stop.wait(5):
            try:
                self.sample()
            except Exception as exc:
                self.data['sampleError'] = str(exc)

    def __exit__(self, kind, value, trace):
        self.stop.set()
        self.thread.join()
        try:
            try:
                self.sample()
            except Exception as exc:
                self.data['sampleError'] = str(exc)
            self.data.update(seconds=round(time.monotonic() - self.start, 3), minimumFree=self.minimum,
                             success=kind is None and not self.failed)
            with registry() as state:
                del state['active'][self.token]
                if self.action == 'staging' and not self.data['success']:
                    key = slot_key(self.runtime)
                    if state['waiting'].get(key) == str(self.runtime):
                        del state['waiting'][key]
                if self.action == 'prepare' and self.data['success']:
                    state['waiting'][slot_key(self.runtime)] = str(self.runtime)
                try:
                    with (store() / 'metrics.jsonl').open('a', encoding='utf8') as stream:
                        print(json.dumps(self.data), file=stream)
                except OSError as exc:
                    print(f'Disk telemetry unavailable: {exc}', file=sys.stderr)
        finally:
            self.lease.close()
            self.path.unlink(missing_ok=True)


def measure_retirement(operation):
    # Low space must not prevent retirement. Record telemetry only after the tool's own durable log.
    started = time.time()
    start = time.monotonic()
    result = operation()
    try:
        removed = result['removed']
        roots = removed if isinstance(removed, list) else [removed['root']]
        row = dict(action='retire', started=started, checkout=str(Path(__file__).resolve().parents[2]),
                   campaign=os.environ.get(CAMPAIGN, 'default'), roots=roots,
                   seconds=time.monotonic() - start, bytes=result.get('bytes') if isinstance(removed, list)
                   else removed['bytes'], success=result['status'] == 'retired')
        with registry() as state:
            for slot, path in list(state['waiting'].items()):
                if path in roots:
                    del state['waiting'][slot]
            with (store() / 'metrics.jsonl').open('a', encoding='utf8') as stream:
                print(json.dumps(row), file=stream)
    except Exception as exc:
        print(f'Retirement telemetry unavailable: {exc}', file=sys.stderr)
    return result


def summarize(rows):
    # A campaign envelope measures concurrent operations once. Never sum overlapping peaks.
    totals, minimum, envelopes = {}, {}, []
    for row in rows:
        name = row.get('label', row['action'])
        item = totals.setdefault(name, dict(count=0, failures=0, seconds=0))
        item['count'] += 1
        item['failures'] += int(not row['success'])
        item['seconds'] = round(item['seconds'] + row['seconds'], 3)
        if row['action'] == 'external' and name == 'campaign':
            envelopes.append({k: row.get(k) for k in ('watch', 'startBytes', 'endBytes', 'startAllocated',
                                                      'peakAllocated', 'endAllocated', 'seconds', 'success')})
        for drive, free in row.get('minimumFree', {}).items():
            minimum[drive] = min(free, minimum.get(drive, free))
    return dict(actions=totals, campaignSamples=envelopes, minimumFree=minimum,
                sampleErrors=[r['sampleError'] for r in rows if r.get('sampleError')],
                reusedSessions=sum(bool(r.get('reuse')) for r in rows),
                preparedBytes=sum(r.get('inputBytes', 0) for r in rows if r['action'] == 'prepare' and r['success']),
                sharedCreatedBytes=sum(r.get('sharedCreatedBytes', 0) for r in rows),
                sharedReusedBytes=sum(r.get('sharedReusedBytes', 0) for r in rows),
                retiredBytes=sum(r['bytes'] for r in rows if r['action'] == 'retire'),
                prepareSeconds=sum(r['seconds'] + r.get('resolutionSeconds', 0)
                                   for r in rows if r['action'] == 'prepare'),
                copyVerifySeconds=sum(r.get('copyVerifySeconds', 0) for r in rows),
                firstReadySeconds=[r['readySeconds'] for r in rows if 'readySeconds' in r])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['status', 'report', 'run'])
    parser.add_argument('--drive', action='append')
    parser.add_argument('--need', nargs=2, action='append', metavar=('PATH', 'BYTES'))
    parser.add_argument('--watch')
    parser.add_argument('--label', default='external')
    parser.add_argument('--campaign')
    parser.add_argument('--summary', action='store_true')
    argv = sys.argv[1:]
    split = argv.index('--') if '--' in argv else len(argv)
    args = parser.parse_args(argv[:split])
    command = argv[split+1:]
    if args.action == 'report':
        log = store() / 'metrics.jsonl'
        rows = []
        with registry():
            if log.exists():
                with log.open(encoding='utf8') as stream:
                    for line in stream:
                        row = json.loads(line)
                        if not args.campaign or row['campaign'] == args.campaign:
                            rows.append(row)
        if args.summary:
            print(json.dumps(summarize(rows)))
        else:
            for row in rows:
                print(json.dumps(row))
        return 0
    if args.action == 'status':
        with registry() as state:
            print(json.dumps(dict(state, drives=budgets({volume(p): 0 for p in args.drive or ['.']},
                                                         state['active'].values()))))
        return 0
    if not args.need or not command:
        parser.error('run requires --need PATH BYTES and -- COMMAND')
    if args.campaign:
        os.environ[CAMPAIGN] = args.campaign
    with Budget('external', [(p, int(n)) for p, n in args.need], watch=args.watch) as budget:
        budget.data.update(label=args.label, watch=str(budget.watch) if budget.watch else None)
        result = subprocess.run(command)
        budget.failed = result.returncode != 0
        return result.returncode


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(json.dumps(dict(status='failed', error=str(exc))), file=sys.stderr)
        sys.exit(1)
