"""Open a client's window behind the user's other windows, without taking the keyboard from them.

The session tool uses it for its own clients. For a development client that Gradle starts, run beside it:
    py -3 game_window.py --match <text in the game's command line, such as the mod's folder> [--timeout 600] [--keep 30]
"""
import argparse
import ctypes
from ctypes import wintypes as w
import json
import os
import subprocess
import sys
import threading
import time

BEHIND, FRONT = 'behind', 'front'
SHOW_NO_ACTIVATE = 4  # SW_SHOWNOACTIVATE
MINIMIZE = 6  # SW_MINIMIZE; Windows then gives the front to the next window
BOTTOM = 1  # HWND_BOTTOM
KEEP = 0x1 | 0x2 | 0x10  # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE


def choice(plan, step):
    """An owner has to see the game that waits for them, so such a plan opens in front unless a step says otherwise."""
    owner = any(s.get('action') == 'ownerWait' for s in plan['steps'])
    return step.get('window', FRONT if owner else BEHIND)


def launch_options():
    """LWJGL 2 (standard Forge) shows its window as the process was told to. SDL (Cleanroom) reads the variable."""
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = SHOW_NO_ACTIVATE
    return {'startupinfo': info, 'env': dict(os.environ, SDL_WINDOW_ACTIVATE_WHEN_SHOWN='0')}


class LastInput(ctypes.Structure):
    _fields_ = [('size', w.UINT), ('tick', w.DWORD)]


def taken_by_itself(age, idle):
    """The game took the front, not the user: its window is new, or no key or click came since it appeared (seconds)."""
    return age < 1 or idle > age


class Keeper:
    """Keeps the windows of one starting process at the back until close(). After that they are the user's to move.

    LWJGL 2 asks for the front as it creates its window, and Windows allows that to a program started after the
    user's last key or click. The front then goes back to the window that had it."""

    def __init__(self, pid, record):
        self.pid, self.record = pid, record
        self.seen, self.before, self.given = {}, None, 0
        self.api = ctypes.WinDLL('user32', use_last_error=True)
        self.callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        self.api.EnumWindows.argtypes = [self.callback, w.LPARAM]
        self.api.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
        self.api.IsWindowVisible.argtypes = [w.HWND]
        self.api.GetForegroundWindow.restype = w.HWND
        self.api.SetForegroundWindow.argtypes = [w.HWND]
        self.api.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
        self.api.SetWindowPos.argtypes = [w.HWND, w.HWND] + [ctypes.c_int] * 4 + [w.UINT]
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def owner(self, handle):
        pid = w.DWORD()
        self.api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
        return pid.value

    def windows(self):
        found = []

        def visit(handle, _):
            if self.owner(handle) == self.pid and self.api.IsWindowVisible(handle):
                found.append(handle)
            return True
        self.api.EnumWindows(self.callback(visit), 0)
        return found

    def idle(self):
        last = LastInput(ctypes.sizeof(LastInput))
        self.api.GetLastInputInfo(ctypes.byref(last))
        now = ctypes.WinDLL('kernel32').GetTickCount() & 0xFFFFFFFF
        return ((now - last.tick) & 0xFFFFFFFF) / 1000

    def front(self):
        return self.api.GetForegroundWindow()

    def to_back(self, handle):
        self.api.SetWindowPos(handle, BOTTOM, 0, 0, 0, 0, KEEP)

    def give_back(self, handle):
        """Windows may refuse the direct way. A minimized window always loses the front, and is then shown again."""
        self.api.SetForegroundWindow(self.before)
        time.sleep(.05)
        direct = self.front() != handle
        if not direct:
            self.api.ShowWindow(handle, MINIMIZE)
            time.sleep(.2)
            self.api.ShowWindow(handle, SHOW_NO_ACTIVATE)
        self.to_back(handle)
        self.given += 1
        self.record('window-gave-front-back', pid=self.pid, direct=direct, front=self.front() == handle)

    def look(self):
        for handle in self.windows():
            if handle not in self.seen:
                self.seen[handle] = time.monotonic()
                self.to_back(handle)
                self.record('window-behind', pid=self.pid)
        front = self.front()
        if front not in self.seen:
            self.before = front or self.before
        elif self.before and self.given < 5 and taken_by_itself(time.monotonic() - self.seen[front], self.idle()):
            self.give_back(front)

    def run(self):
        while not self.done.is_set():
            self.look()
            time.sleep(.02)

    def close(self):
        self.done.set()
        self.thread.join(2)


def java_games(text):
    """Processes of java that name this text in their command line."""
    query = "Get-CimInstance Win32_Process -Filter \"Name='java.exe' or Name='javaw.exe'\" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"
    out = subprocess.run(['powershell', '-NoProfile', '-Command', query], capture_output=True, text=True, errors='replace').stdout.strip()
    found = json.loads(out) if out else []
    same = text.replace('/', '\\').lower()
    return {p['ProcessId'] for p in (found if isinstance(found, list) else [found])
            if same in (p['CommandLine'] or '').replace('/', '\\').lower()}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Keep the window of a development client that starts now at the back.')
    parser.add_argument('--match', required=True, help="text in the game's command line, such as the mod's folder")
    parser.add_argument('--timeout', type=float, default=600, help='seconds to wait for the window')
    parser.add_argument('--keep', type=float, default=30, help='seconds to hold it at the back after it appears')
    args = parser.parse_args(argv)

    def record(event, **fields):
        print(json.dumps(dict(event=event, **fields)), flush=True)
    old, keepers, first = java_games(args.match), {}, None
    end = time.monotonic() + args.timeout
    while time.monotonic() < (first + args.keep if first else end):
        for pid in java_games(args.match) - old - keepers.keys():
            keepers[pid] = Keeper(pid, record)
        if first is None and any(k.seen for k in keepers.values()):
            first = time.monotonic()
        time.sleep(1)
    for keeper in keepers.values():
        keeper.close()
    if first is None:
        record('no-window', match=args.match)
    return 0 if first else 1


if __name__ == '__main__':
    sys.exit(main())
