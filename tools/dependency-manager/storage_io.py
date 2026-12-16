"""Local Windows storage primitives for cooperative writers."""
from contextlib import contextmanager, nullcontext
import errno
import hashlib
import io
import msvcrt
import os
from pathlib import Path
import stat
import time
from uuid import uuid4

from local import local_file
from model import Invalid, require


class Busy(Invalid):
    pass


class Integrity(Invalid):
    pass


class Approval(Invalid):
    pass


def checked(path):
    """Reject links, alternate spellings of existing paths and non-regular files."""
    local_file(path)
    require(path.is_absolute() and path.parent != path, "expected local absolute path below a drive")
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return False
    require(str(path.resolve(strict=True)) == str(path), "case or path alias")
    require(stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1, "expected single-link file")
    return True


def directory(path, create=False):
    path = Path(path)
    local_file(path)
    require(path.is_absolute() and path.parent != path, "expected local directory below a drive")
    if create and not path.exists():
        directory(path.parent, True)
        local_file(path)
        path.mkdir(exist_ok=True)
    require(path.is_dir() and str(path.resolve(strict=True)) == str(path), "missing or aliased directory")
    return path


def separate(roots):
    for i, root in enumerate(roots):
        for other in roots[:i]:
            require(not root.is_relative_to(other) and not other.is_relative_to(root),
                    "overlapping project, shared, input or protected directory")


@contextmanager
def writer(path, timeout=2.0, *, existing=False):
    """A leftover filename has no authority. Only the OS byte-range lock does."""
    directory(path.parent, not existing)
    require(checked(path) or not existing, "missing coordination file")
    with path.open('rb' if existing else 'a+b') as handle:
        checked(path)
        handle.seek(0)
        deadline = time.monotonic() + timeout
        while True:
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES,errno.EAGAIN,errno.EDEADLK):
                    raise
                remaining = deadline-time.monotonic()
                if remaining <= 0:
                    raise Busy("writer busy, retry after it finishes") from exc
                time.sleep(min(remaining,0.025))
        try:
            require(checked(path) and os.path.samestat(path.stat(),os.fstat(handle.fileno())),
                    "lock identity changed")
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def transfer(stream, expected, out=None):
    algorithms = {'sha256': expected['sha256']}
    if 'upstream' in expected:
        check = expected['upstream']
        if algorithms.setdefault(check['algorithm'],check['value']) != check['value']:
            raise Integrity("contradictory upstream checksum")
    hashes = {name:hashlib.new(name) for name in algorithms}
    count = 0
    while chunk := stream.read(1024 * 1024):
        count += len(chunk)
        if count > expected['bytes']:
            raise Integrity("file exceeds reviewed size")
        for h in hashes.values():
            h.update(chunk)
        if out is not None and out.write(chunk) != len(chunk):
            raise OSError("short write")
    if count != expected['bytes'] or any(h.hexdigest()!=algorithms[k] for k,h in hashes.items()):
        raise Integrity("size or digest differs from reviewed input")


def verify(file, expected):
    if not checked(file):
        raise Integrity("missing payload")
    with file.open('rb') as handle:
        transfer(handle,expected)


def publish(path, stream, expected, *, replace=False, before_publish=None, publication=nullcontext):
    """Call under the destination writer lock. Windows rename fails if a file exists."""
    directory(path.parent,True)
    temp = path.with_name('.incoming-' + uuid4().hex)
    owned = None
    try:
        local_file(temp)
        with temp.open('xb') as out:
            owned = os.fstat(out.fileno())
            transfer(stream,expected,out)
            out.flush()
            os.fsync(out.fileno())
        verify(temp,expected)
        with publication():
            directory(path.parent)
            exists = checked(path)
            require(checked(temp) and os.path.samestat(owned,temp.stat()), "scratch identity changed")
            require(replace or not exists, "immutable destination already exists")
            if before_publish is not None:
                before_publish()
            if replace:
                os.replace(temp,path)
            else:
                os.rename(temp,path)
            owned = None
    finally:
        if owned and checked(temp) and os.path.samestat(owned,temp.stat()):
            temp.unlink()


def publish_bytes(path, raw, *, replace=False, before_publish=None, publication=nullcontext):
    expected = dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    publish(path,io.BytesIO(raw),expected,replace=replace,before_publish=before_publish,publication=publication)


def match(path, raw):
    if not checked(path):
        return False
    if path.read_bytes() != raw:
        raise Integrity("stored record differs from reviewed content")
    return True
