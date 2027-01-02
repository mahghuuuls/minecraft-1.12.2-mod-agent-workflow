"""Project-owned, immutable runtime inputs. Only direct profiles opt into this layout."""
from contextlib import ExitStack, contextmanager
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

from common import plain_path, relative, require, separate, sha256

KINDS = ('assets', 'libraries', 'minecraft')


def groups(root, entries):
    """Identity includes every relative name and digest. Keep the original Maven layout."""
    base = plain_path(root.parent.parent / 'runtime-inputs')
    result = {}
    for kind in KINDS:
        items = {e['path']: e for e in entries if e['path'].startswith(kind + '/')}
        if not items:
            continue
        for name in items:
            relative(name)
        identity = sorted((name, e['sha256']) for name, e in items.items())
        digest = hashlib.sha256(json.dumps(identity, separators=(',', ':')).encode()).hexdigest()
        # The abbreviated folder is only a locator. Verify the full identity and every byte.
        result[kind] = (base / digest[:20], digest, items)
    return result


def inventory(folder, items):
    plain_path(folder)
    pending = [folder]
    found = set()
    while pending:
        with os.scandir(pending.pop()) as listing:
            for entry in listing:
                info = os.stat(entry.path, follow_symlinks=False)
                require(not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                        f'Linked shared runtime input: {entry.path}')
                if entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path)
                else:
                    require(info.st_nlink == 1 and stat.S_ISREG(info.st_mode),
                            f'Expected a private regular file: {entry.path}')
                    found.add(Path(entry.path).relative_to(folder).as_posix())
    require(found == set(items), f'Shared input inventory changed: {folder}')


def check(folder, items):
    inventory(folder, items)
    for name, item in items.items():
        require(sha256(folder / name) == item['sha256'], f'Shared input changed: {name}')


def publish(group, allow_create=True):
    folder, _, items = group
    created = False
    if not folder.exists():
        require(allow_create, 'Shared group disappeared after disk admission. Replan before retrying.')
        folder.parent.mkdir(parents=True, exist_ok=True)
        plain_path(folder.parent)
        with tempfile.TemporaryDirectory(dir=folder.parent, prefix='.building-') as temp:
            pending = Path(temp) / 'data'
            for name, item in items.items():
                target = pending / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(item['source'], target)
            check(pending, items)
            try:
                pending.rename(folder)  # Exclusive directory publication on Windows.
                created = True
            except FileExistsError:
                pass  # A concurrent preparer won. Check its bytes below.
    if not created:
        check(folder, items)
    return created


class Layout:
    def __init__(self, root, entries, protected, enabled):
        require(type(enabled) is bool, 'shareInputs must be true or false')
        self.root = root
        self.groups = groups(root, entries) if enabled else {}
        self.shared = {k: digest for k, (_, digest, _) in self.groups.items()}
        if self.groups:
            base = plain_path(root.parent.parent / 'runtime-inputs')
            for path in protected:
                separate(base, path)
            for item in entries:
                separate(base, Path(item['source']))
        self.local = [e for e in entries if self.resolve(e['path']) == root / e['path']]
        self.local_bytes = sum(Path(e['source']).stat().st_size for e in self.local)
        self.cold = {folder for folder, _, _ in self.groups.values() if not folder.exists()}
        self.required = self.local_bytes + sum(
            Path(e['source']).stat().st_size for folder, _, items in self.groups.values()
            if folder in self.cold for e in items.values())

    def resolve(self, name):
        group = self.groups.get(name.split('/')[0])
        return (group[0] if group else self.root) / name

    def stage(self, metrics):
        new = reused = 0
        for group in self.groups.values():
            size = sum(Path(e['source']).stat().st_size for e in group[2].values())
            if publish(group, group[0] in self.cold):
                new += size
            else:
                reused += size
        metrics.update(inputBytes=self.local_bytes + new, sharedCreatedBytes=new, sharedReusedBytes=reused)


def recorded(root, manifest):
    expected = manifest.get('sharedInputs', {})
    if not expected:
        return {}
    bins = groups(root, manifest['inputs'])
    require({k: digest for k, (_, digest, _) in bins.items()} == expected,
            'Shared input identity differs from runtime manifest')
    for path in manifest['protectedRoots']:
        separate(root.parent.parent / 'runtime-inputs', plain_path(path))
    return bins


def verify(root, manifest):
    for folder, _, items in recorded(root, manifest).values():
        check(folder, items)


@contextmanager
def pin(root, manifest):
    """Deny writes and deletes while any JVM can use shared files, including across agents."""
    bins = recorded(root, manifest)
    if not bins:
        yield
        return
    dll = ctypes.WinDLL('kernel32', use_last_error=True)
    create = dll.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    close = dll.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    with ExitStack() as stack:
        for folder, _, items in bins.values():
            inventory(folder, items)
            for name in items:
                # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING
                handle = create(str(folder / name), 0x80000000, 1, None, 3, 0, None)
                if handle == wintypes.HANDLE(-1).value:
                    raise ctypes.WinError(ctypes.get_last_error())
                stack.callback(close, handle)
        yield
