#!/usr/bin/env python3
"""Let one timed measurement have the computer alone, across every workflow checkout of this user.

Builds, servers and games that start through host-run or cleanroom-runtime are jobs. Each job leaves a mark while it
runs. Quiet time is a request file: new jobs wait while it is there, and the measurement starts when no mark is left.
Nothing that already runs is stopped. host-run.ps1 reads and writes the same files (see README.md, Files).
"""
import argparse
import contextlib
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

INSIDE = 'MINECRAFT_MOD_AGENT_QUIET_TIME'       # set for everything below a job or a measurement, which must not wait for itself
ROOT = 'MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT'
CHECKOUT = str(Path(__file__).resolve().parents[2])
POLL = 1.0
NOT_ALONE = 75


def store():
    return Path(os.environ.get(ROOT) or Path.home() / '.minecraft-1.12.2-mod-agent' / 'quiet-time')


def say(text):
    print('quiet-time: ' + text, file=sys.stderr, flush=True)


def clock(epoch):
    return time.strftime('%H:%M:%S', time.localtime(epoch))


def born(pid):
    """The creation time of a running process, 0 when it is gone, None when Windows does not tell."""
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.OpenProcess.restype = wintypes.HANDLE
    api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    api.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    api.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    api.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = api.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return 0 if ctypes.get_last_error() == 87 else None  # ERROR_INVALID_PARAMETER: no such process
    try:
        code, times = wintypes.DWORD(), [wintypes.FILETIME() for _ in range(4)]
        if api.GetExitCodeProcess(handle, ctypes.byref(code)) and code.value != 259:  # STILL_ACTIVE
            return 0
        if not api.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            return None
        return times[0].dwHighDateTime << 32 | times[0].dwLowDateTime
    finally:
        api.CloseHandle(handle)


def alive(entry):
    found = born(int(entry['pid']))
    return found is None or 0 != found == int(entry['born'])


def patient(action):
    """A reader of another process can hold a file for a moment."""
    for attempt in range(20):
        try:
            return action()
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05)


def write(path, entry):
    part = path.with_name('%s.%s.part' % (path.name, uuid.uuid4().hex[:8]))
    part.write_text(json.dumps(entry), encoding='utf-8')
    patient(lambda: os.replace(part, path))


def read(path):
    """The entry, or None when it is gone, left by a process that ended, or damaged (a power cut can leave zeros)."""
    with contextlib.suppress(FileNotFoundError, ValueError, KeyError, TypeError):
        entry = json.loads(patient(lambda: path.read_text(encoding='utf-8')))
        if alive(entry):
            return entry
    return None


def request(root):
    """The quiet time that others must respect now."""
    entry = read(root / 'request.json')
    with contextlib.suppress(KeyError, TypeError):  # another version of the workflow may have written it
        if entry and time.time() < entry['until'] and {'latest', 'started', 'checkout', 'reason'} <= entry.keys():
            return entry
    return None


def jobs(root):
    found = []
    for path in sorted((root / 'jobs').glob('*.json')):
        entry = read(path)
        if entry:
            found.append(entry)
        else:
            with contextlib.suppress(OSError):  # a mark has its own name for ever, so an old one can go
                path.unlink()
    return found


def me(**values):
    return dict(pid=os.getpid(), born=born(os.getpid()), checkout=CHECKOUT, **values)


@contextlib.contextmanager
def job(what):
    """Mark a build, server or game while it runs, and let a quiet time pass first."""
    root, mark, inside = store(), None, os.environ.get(INSIDE)
    try:
        (root / 'jobs').mkdir(parents=True, exist_ok=True)
        mark = root / 'jobs' / ('%d-%s.json' % (os.getpid(), uuid.uuid4().hex[:8]))
        told = None
        while True:
            # Work below a job or a measurement never waits: it would wait for its own parent.
            while not inside and (wanted := request(root)):
                if told != wanted['latest']:
                    told = wanted['latest']
                    say('waiting, not broken: %s needs the computer alone (%s), until %s at the latest'
                        % (wanted['checkout'], wanted['reason'], clock(told)))
                time.sleep(POLL)
            # The mark comes before the last look at the request, and quiet() writes the request before it looks at
            # the marks. So at least one of the two always sees the other.
            write(mark, me(what=what, since=time.time()))
            if inside or not request(root):
                break
            patient(mark.unlink)
        if told:
            say('the quiet time is over, starting')
    except OSError as error:
        say('not available, starting without it: %s' % error)
    os.environ[INSIDE] = inside or 'job'
    try:
        yield
    finally:
        if not inside:
            del os.environ[INSIDE]
        if mark:
            with contextlib.suppress(OSError):
                patient(mark.unlink)


def quiet(reason, minutes, wait_minutes, command):
    import msvcrt  # Windows only; job() is also imported by tools that give their own message elsewhere
    if os.environ.get(INSIDE):
        say('this already runs inside a job or a quiet time. Start quiet_time.py first and the job below it')
        return 2
    root = store()
    (root / 'jobs').mkdir(parents=True, exist_ok=True)
    path, give_up = root / 'request.json', time.time() + 60 * wait_minutes
    mark = root / 'jobs' / ('%d-%s.json' % (os.getpid(), uuid.uuid4().hex[:8]))
    with open(root / 'quiet.lock', 'a+b') as lock:  # Windows frees this lock when the process ends in any way
        told = None

        def still(blockers):
            nonlocal told
            if time.time() >= give_up:
                say('not started: after %g minutes the computer was not free: %s' % (wait_minutes, blockers))
                return False
            if told != blockers:
                told = blockers
                say('waiting for ' + blockers)
            time.sleep(POLL)
            return True

        while True:
            try:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not still('another quiet time'):
                    return NOT_ALONE
        try:
            running = True
            while running:
                # The minute more keeps the request valid during the last look.
                write(path, me(reason=reason, started=False, until=give_up + 60, latest=give_up + 60 * minutes))
                while running := jobs(root):
                    if not still('; '.join('%s in %s since %s' % (j['what'], j['checkout'], clock(j['since'])) for j in running)):
                        return NOT_ALONE
                start = time.time()
                write(path, me(reason=reason, started=True, until=start + 60 * minutes, latest=start + 60 * minutes))
                # Look again: a job can have changed its mark, or a client joined its server, during the first look.
                running = jobs(root)
            say('alone since %s, at most until %s' % (clock(start), clock(start + 60 * minutes)))
            child = subprocess.Popen(command, env=dict(os.environ, **{INSIDE: 'measurement'}))
            # When only this script is stopped, the mark still shows the next measurement that the command runs on.
            try:
                write(mark, dict(me(what='a measurement (%s)' % reason, since=start), pid=child.pid, born=born(child.pid)))
            except OSError as error:
                say('the command runs without a mark: %s' % error)
            try:
                code = child.wait()
            except BaseException:  # Ctrl+C: without this script nobody holds the others back
                child.kill()
                raise
            spent = time.time() - start
        finally:
            for own in (path, mark):
                with contextlib.suppress(FileNotFoundError):
                    patient(own.unlink)
        if spent > 60 * minutes:
            say('the command took %d s, longer than its %g minutes. Other jobs could start before its end: '
                'check for them, or measure again with more minutes' % (spent, minutes))
        say('exit %d after %d s, other jobs held back %s' % (code, spent, 'to the end' if spent <= 60 * minutes else 'NOT to the end'))
        return code


def status():
    root = store()
    wanted, running = request(root), jobs(root)
    print(json.dumps({'store': str(root), 'quietTime': wanted, 'jobs': running}, indent=2))
    return 0


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='action', required=True)
    run = sub.add_parser('run', help='wait until the computer is free of jobs, run one command alone, let the others go on')
    run.add_argument('--reason', required=True, help='a few words that the waiting agents see')
    run.add_argument('--minutes', type=float, required=True, help='the longest time the others are held back, at most 60')
    run.add_argument('--wait-minutes', type=float, default=20, help='give up when the computer is not free by then (default 20, at most 60)')
    run.add_argument('command', nargs=argparse.REMAINDER, help='-- and then the command')
    sub.add_parser('status', help='show the quiet time and the running jobs')
    args = parser.parse_args(arguments)
    if args.action == 'status':
        return status()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        parser.error('give the command after --')
    if not (0 < args.minutes <= 60 and 0 < args.wait_minutes <= 60):
        parser.error('--minutes and --wait-minutes are above 0 and at most 60')
    try:
        return quiet(args.reason, args.minutes, args.wait_minutes, command)
    except OSError as error:
        say('failed: %s' % error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
