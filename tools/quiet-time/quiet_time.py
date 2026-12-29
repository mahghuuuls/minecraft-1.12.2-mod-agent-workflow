#!/usr/bin/env python3
"""Let one timed measurement have the computer alone, across every workflow checkout of this user.

Builds, servers and games that start through host-run or cleanroom-runtime are jobs, and so is any other heavy command
that starts through "job" here. Each job leaves a mark while it runs. Quiet time is a request file: new jobs wait while
it is there, and the measurement starts when no mark is left and the processor is calm. Nothing that already runs is
stopped. host-run.ps1 reads and writes the same files (see README.md, Files).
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
import threading
import time
import uuid

INSIDE = 'MINECRAFT_MOD_AGENT_QUIET_TIME'       # set for everything below a job or a measurement, which must not wait for itself
ROOT = 'MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT'
CHECKOUT = str(Path(__file__).resolve().parents[2])
POLL = 1.0
WATCH = 5.0           # how often a running job looks for a measurement that waits for it
GO_FIRST = 15.0       # how long a new quiet time lets the jobs that waited for the last one start
CALM_LOOKS = 10       # so many looks of one second, one after the other, must be calm
NOT_ALONE = 75
LOG_LIMIT = 256 * 1024
LOG_LOCK = 1 << 30    # the byte that a writer locks, far behind the text, so that readers are not disturbed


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


def marks(folder):
    found = []
    for path in sorted(folder.glob('*.json')):
        entry = read(path)
        if entry:
            found.append(entry)
        else:
            with contextlib.suppress(OSError):  # a mark has its own name for ever, so an old one can go
                path.unlink()
    return found


def jobs(root):
    return marks(root / 'jobs')


def waiting(root):
    """The jobs that a quiet time holds back now."""
    return marks(root / 'waiting')


def me(**values):
    return dict(pid=os.getpid(), born=born(os.getpid()), checkout=CHECKOUT, **values)


def new_mark(folder):
    return folder / ('%d-%s.json' % (os.getpid(), uuid.uuid4().hex[:8]))


def remove(path):
    with contextlib.suppress(OSError):
        patient(path.unlink)


def log(root, text):
    """Add one line to the shared log. A log that cannot be written stops nothing."""
    import msvcrt  # Windows only; job() is also imported by tools that give their own message elsewhere
    line = '%s  %s  %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), CHECKOUT, ' '.join(text.split()))

    def append():
        with open(root / 'log.txt', 'a+b', buffering=0) as file:
            file.seek(LOG_LOCK)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            try:
                if file.seek(0, os.SEEK_END) > LOG_LIMIT:
                    file.seek(-LOG_LIMIT // 2, os.SEEK_END)
                    rest = file.read()
                    file.truncate(0)
                    file.write(rest[rest.find(b'\n') + 1:])
                file.write(line.encode('utf-8'))
            finally:
                file.seek(LOG_LOCK)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
    with contextlib.suppress(OSError):
        patient(append)


def in_the_way(root, done):
    """Tell a running job that a measurement waits for its end."""
    told = None
    while not done.wait(WATCH):
        with contextlib.suppress(OSError):
            wanted = request(root)
            if wanted and not wanted['started'] and told != (wanted['pid'], wanted['born']):
                told = wanted['pid'], wanted['born']
                say('this job is in the way: %s waits for its end to measure (%s). Close a game or server that nobody uses'
                    % (wanted['checkout'], wanted['reason']))


@contextlib.contextmanager
def job(what):
    """Mark a build, server, game or other heavy command while it runs, and let a quiet time pass first.

    Gives a function that lets the mark follow another process, for a command that goes on when this script is stopped.
    """
    root, inside, done = store(), os.environ.get(INSIDE), threading.Event()
    mark, note, told, since = None, None, None, time.time()
    try:
        (root / 'jobs').mkdir(parents=True, exist_ok=True)
        mark = new_mark(root / 'jobs')
        while True:
            # Work below a job or a measurement never waits: it would wait for its own parent.
            while not inside and (wanted := request(root)):
                if told != wanted['latest']:
                    told = wanted['latest']
                    say('waiting, not broken: %s needs the computer alone (%s), until %s at the latest'
                        % (wanted['checkout'], wanted['reason'], clock(told)))
                if not note:  # only for the eyes of others, so a failure here must not start the job
                    note = new_mark(root / 'waiting')
                    with contextlib.suppress(OSError):
                        note.parent.mkdir(exist_ok=True)
                        write(note, me(what=what, since=since))
                time.sleep(POLL)
            # The mark comes before the last look at the request, and quiet() writes the request before it looks at
            # the marks. So at least one of the two always sees the other.
            write(mark, me(what=what, since=time.time()))
            if inside or not request(root):
                break
            patient(mark.unlink)
        if told:
            say('the quiet time is over, starting')
            log(root, 'waited %d s, then started: %s' % (time.time() - since, what))
    except OSError as error:
        say('not available, starting without it: %s' % error)
    finally:
        if note:
            remove(note)

    def follow(pid):
        try:
            write(mark, dict(me(what=what, since=time.time()), pid=pid, born=born(pid)))
        except OSError as error:
            say('the command runs without a mark of its own: %s' % error)

    os.environ[INSIDE] = inside or 'job'
    if not inside:
        threading.Thread(target=in_the_way, args=(root, done), daemon=True).start()
    try:
        yield follow
    finally:
        done.set()
        if not inside:
            del os.environ[INSIDE]
        if mark:
            remove(mark)


def end(child):
    """End the command and all programs below it, because nothing marks them any more."""
    with contextlib.suppress(OSError):
        subprocess.run(['taskkill.exe', '/T', '/F', '/PID', str(child.pid)], stdin=subprocess.DEVNULL, capture_output=True)
    child.kill()


def one_job(what, command):
    with job(what) as follow:
        child = subprocess.Popen(command)
        follow(child.pid)
        try:
            return child.wait()
        except BaseException:  # Ctrl+C
            end(child)
            raise


def load(seconds=1.0):
    """The use of all processors together during the next moment, in percent."""
    def look():
        times = [wintypes.FILETIME() for _ in range(3)]
        if not ctypes.WinDLL('kernel32', use_last_error=True).GetSystemTimes(*[ctypes.byref(t) for t in times]):
            raise ctypes.WinError(ctypes.get_last_error())
        idle, kernel, user = (t.dwHighDateTime << 32 | t.dwLowDateTime for t in times)
        return idle, kernel + user  # the kernel time includes the idle time
    idle, whole = look()
    time.sleep(seconds)
    idle_then, whole_then = look()
    return 100.0 * (1 - (idle_then - idle) / max(1, whole_then - whole))


BUSIEST = ('$a=@{}; Get-Process | % { $a[$_.Id]=$_.CPU }; Start-Sleep 2; Get-Process | ? { $_.Id -and $a.ContainsKey($_.Id) } | '
           '% { [pscustomobject]@{ n=$_.ProcessName; i=$_.Id; p=[int](50*($_.CPU-$a[$_.Id])/[Environment]::ProcessorCount) } } | '
           '? { $_.p -ge 1 } | sort p -Descending | select -First 5 | % { "$($_.n) (pid $($_.i)) $($_.p) %" }')


def busiest(script=BUSIEST):
    """The programs that use the processor most, as text for a person."""
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        out = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script], text=True, errors='replace', timeout=30,
                             stdin=subprocess.DEVNULL, capture_output=True).stdout
        if out.strip():
            return ', '.join(out.strip().splitlines())
    return 'no single program stands out'


def calm(limit, minutes):
    """Wait until the processor is calm. Gives its last use, or None when it did not get calm in time."""
    end, good, told = time.time() + 60 * minutes, 0, False
    while True:
        now = load()
        good = good + 1 if now <= limit else 0
        if good >= CALM_LOOKS:
            return now
        if time.time() >= end:
            return None
        if not good and not told:
            told = True
            say('waiting for a calm processor (now %d %%, at most %g %%): %s' % (now, limit, busiest()))


def quiet(reason, minutes, wait_minutes, command, max_load=100, calm_minutes=3):
    import msvcrt
    if os.environ.get(INSIDE):
        say('this already runs inside a job or a quiet time. Start quiet_time.py first and the job below it')
        return 2
    root = store()
    (root / 'jobs').mkdir(parents=True, exist_ok=True)
    asked = time.time()
    path, give_up = root / 'request.json', asked + 60 * wait_minutes
    mark = new_mark(root / 'jobs')
    if max_load >= 100:
        calm_minutes = 0
    log(root, 'quiet time asked, at most %g min: %s' % (minutes, reason))

    def refuse(why):
        say('not started: ' + why)
        log(root, 'quiet time given up after %d s: %s. %s' % (time.time() - asked, reason, why))
        return NOT_ALONE

    with open(root / 'quiet.lock', 'a+b') as lock:  # Windows frees this lock when the process ends in any way
        told = None

        def still(blockers):
            nonlocal told
            if time.time() >= give_up:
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
                    return refuse('after %g minutes another quiet time was still there' % wait_minutes)
        # Jobs that already waited for the last quiet time start before this one asks, or a series would hold them back for ever.
        go_first = time.time() + GO_FIRST
        while waiting(root) and time.time() < go_first:
            time.sleep(POLL)
        try:
            running = True
            while running:
                # The minute more keeps the request valid during the last look. A second round can begin after give_up.
                ready = max(give_up, time.time()) + 60 * calm_minutes
                write(path, me(reason=reason, started=False, until=ready + 60, latest=ready + 60 * minutes))
                while running := jobs(root):
                    blockers = '; '.join('%s in %s since %s' % (j['what'], j['checkout'], clock(j['since'])) for j in running)
                    if not still(blockers):
                        return refuse('after %g minutes the computer was not free: %s' % (wait_minutes, blockers))
                used = calm(max_load, calm_minutes) if calm_minutes else None
                if calm_minutes and used is None:
                    return refuse('after %g minutes the processor was not calm: %s' % (calm_minutes, busiest()))
                start = time.time()
                write(path, me(reason=reason, started=True, until=start + 60 * minutes, latest=start + 60 * minutes))
                # Look again: a job can have changed its mark, or a client joined its server, during the first look.
                running = jobs(root)
            say('alone since %s, at most until %s%s' % (clock(start), clock(start + 60 * minutes),
                                                        '' if used is None else ', processor use %d %%' % used))
            log(root, 'quiet time started after %d s: %s' % (start - asked, reason))
            child = subprocess.Popen(command, env=dict(os.environ, **{INSIDE: 'measurement'}))
            # When only this script is stopped, the mark still shows the next measurement that the command runs on.
            try:
                write(mark, dict(me(what='a measurement (%s)' % reason, since=start), pid=child.pid, born=born(child.pid)))
            except OSError as error:
                say('the command runs without a mark: %s' % error)
            try:
                code = child.wait()
            except BaseException:  # Ctrl+C: without this script nobody holds the others back
                end(child)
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
        log(root, 'quiet time ended after %d s of at most %g min, exit %d: %s' % (spent, minutes, code, reason))
        return code


def status(as_json):
    root = store()
    wanted, running, held = request(root), jobs(root), waiting(root)
    if as_json:
        print(json.dumps({'store': str(root), 'quietTime': wanted, 'jobs': running, 'waiting': held}, indent=2))
        return 0

    def lines(title, entries):
        print('%s: %s' % (title, len(entries) or 'none'))
        for e in entries:
            print('  since %s (%d min)  %s  %s' % (clock(e['since']), (time.time() - e['since']) / 60, e['checkout'], e['what']))
    if not wanted:
        print('quiet time: none')
    elif wanted['started']:
        print('quiet time: %s measures (%s), until %s at the latest' % (wanted['checkout'], wanted['reason'], clock(wanted['latest'])))
    else:
        print('quiet time: %s waits for the jobs below to end, or for a calm processor (%s)' % (wanted['checkout'], wanted['reason']))
    lines('jobs that run', running)
    lines('jobs that wait for the quiet time', held)
    print('processor use now: %d %%' % load())
    with contextlib.suppress(OSError):
        last = patient(lambda: (root / 'log.txt').read_text(encoding='utf-8', errors='replace')).splitlines()[-8:]
        print('last events (%s):' % (root / 'log.txt'))
        for line in last:
            print('  ' + line)
    return 0


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='action', required=True)
    run = sub.add_parser('run', help='wait until the computer is free of jobs, run one command alone, let the others go on')
    run.add_argument('--reason', required=True, help='a few words that the waiting agents see')
    run.add_argument('--minutes', type=float, required=True, help='the longest time the others are held back, at most 60')
    run.add_argument('--wait-minutes', type=float, default=20, help='give up when the computer is not free by then (default 20, at most 60)')
    run.add_argument('--max-load', type=float, default=15, help='start only below this use of all processors, in percent (default 15; 100 turns the check off)')
    run.add_argument('--calm-minutes', type=float, default=3, help='give up when the processor is not calm by then (default 3, at most 15)')
    run.add_argument('command', nargs=argparse.REMAINDER, help='-- and then the command')
    heavy = sub.add_parser('job', help='run any other heavy command as a job: it waits for a quiet time, and a measurement waits for it')
    heavy.add_argument('--what', required=True, help='a few words that other agents see')
    heavy.add_argument('command', nargs=argparse.REMAINDER, help='-- and then the command')
    show = sub.add_parser('status', help='show the quiet time, the jobs that run or wait, and the last events')
    show.add_argument('--json', action='store_true', help='the present state for a script')
    args = parser.parse_args(arguments)
    for stream in (sys.stdout, sys.stderr):  # a reason of another project can hold letters that this console does not know
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='backslashreplace')
    if args.action == 'status':
        return status(args.json)
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        parser.error('give the command after --')
    if args.action == 'run' and not (0 < args.minutes <= 60 and 0 < args.wait_minutes <= 60):
        parser.error('--minutes and --wait-minutes are above 0 and at most 60')
    if args.action == 'run' and not (0 < args.max_load <= 100 and 0 < args.calm_minutes <= 15):
        parser.error('--max-load is above 0 and at most 100, --calm-minutes above 0 and at most 15')
    try:
        if args.action == 'job':
            return one_job(args.what, command)
        return quiet(args.reason, args.minutes, args.wait_minutes, command, args.max_load, args.calm_minutes)
    except OSError as error:
        say('failed: %s' % error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
