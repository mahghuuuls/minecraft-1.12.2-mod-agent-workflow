"""Read only explicit local candidates. No directory scans."""
import hashlib
import json
import os
from pathlib import Path
import stat

from model import Invalid, identifier, relative, require


def local_file(path):
    raw = str(path)
    require(not raw.startswith(('\\\\', '//')) and '..' not in path.parts, "local paths only")
    require(not path.drive or (path.is_absolute() and len(path.drive) == 2), "use a local drive")
    if os.name == 'nt':
        relative('/'.join(path.parts[1:] if path.anchor else path.parts))
    for entry in (*reversed(path.parents), path):
        try:
            mode = entry.lstat()
        except FileNotFoundError:
            continue
        require(not (stat.S_ISLNK(mode.st_mode) or getattr(mode, 'st_file_attributes', 0) & 0x400),
                "links or reparse points are not permitted")
    return path


def read(path, with_digest=False):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate JSON key")
        return dict(pairs)

    def invalid(_):
        raise Invalid("nonfinite number")

    file = local_file(Path(path))
    require(file.is_file(), "expected a local JSON file")
    raw = file.read_bytes()
    data = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique, parse_constant=invalid)
    return (data,hashlib.sha256(raw).hexdigest()) if with_digest else data


def bindings(args):
    roots = {}
    for pair in args:
        key, _, value = pair.partition('=')
        identifier(key)
        path = Path(value)
        require(path.is_absolute() and path.parent != path, "expected an absolute directory below a drive")
        local_file(path)
        require(not path.exists() or path.is_dir(), "expected directory")
        require(key not in roots and all(not path.is_relative_to(p) and not p.is_relative_to(path)
                                        for p in roots.values()), "duplicate or overlapping roots")
        roots[key] = path
    return roots


def locate(item, roots):
    rejected = []
    for location in sorted(set(item.get('locations', []))):
        alias, tail = location.split('/', 1)
        if alias not in roots:
            continue
        try:
            path = local_file(roots[alias] / tail)
            require(path.is_relative_to(roots[alias]), "outside source root")
            info = path.stat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "expected single-link regular file")
            with path.open('rb') as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
            if actual == item['sha256'] and info.st_size == item.get('bytes', info.st_size):
                return location, info.st_size, rejected
            rejected.append(dict(location=location, reason="size or digest mismatch"))
        except (FileNotFoundError, NotADirectoryError):
            continue
        except (Invalid, OSError) as exc:
            rejected.append(dict(location=location, reason=type(exc).__name__))
    return None, item.get('bytes'), rejected
