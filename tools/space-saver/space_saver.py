"""Archive a mod project's old test folders with each distinct file stored once, then remove the folders.

`plan` only reads. `apply` handles one folder at a time: it moves the folder aside (which fails while anything in it is
open), hashes every file, writes the contents no earlier archive holds into a new zip with a map of the folder, reads
that zip back, and only then removes the folder. `restore` rebuilds a folder from the archives and `verify` checks them."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cleanroom-runtime'))
from common import RuntimeErrorDetail, inside, plain_path, require  # noqa: E402
from retire import is_link, list_processes, processes_naming  # noqa: E402

AREAS = ('runtime', 'validation/staging')
# Never a target, and never inside one: source, records, artwork and the archives themselves.
PROTECTED = ('project', 'documentation', 'artwork', 'template', 'dependencies', 'dependency-manager',
             'validation/cleanup')
ARCHIVES = 'validation/cleanup/space-saver'
ASIDE = '.space-saver'
LOCKS = ('active.lock', 'preparing.json')
# Already compressed: deflating them again only costs time.
STORED = ('.jar', '.zip', '.gz', '.png', '.ogg', '.jpg', '.xz', '.7z')
BLOCK = 1 << 20
RESERVE = 1 << 28
# What Gradle and RetroFuturaGradle write. Anything else under build/ was put there by someone and stays.
BUILD_OUTPUT = ('classes', 'generated', 'reports', 'resources', 'rfg', 'test-results', 'tmp')
ARCHIVE_NAME = re.compile(r'(\d{4,})-.+\.zip')
FAILURES = (RuntimeErrorDetail, OSError, ValueError, KeyError, zipfile.BadZipFile, EOFError, RuntimeError, zlib.error, subprocess.SubprocessError)


class NoSpace(RuntimeErrorDetail):
    pass


def long(path):
    """A path string without the 260-character limit; test installations nest deeper than that."""
    text = str(path)
    return text if os.name != 'nt' or text.startswith('\\\\') else '\\\\?\\' + os.path.abspath(text)


def scan(folder):
    """({relative file: (bytes, mtime)}, [relative folders], [reasons this folder cannot be archived])."""
    files, folders, problems = {}, [], []
    base = long(folder)
    if is_link(os.lstat(base)):
        return files, folders, ['the folder itself is a link or junction']
    pending = ['']
    while pending:
        current = pending.pop()
        with os.scandir(os.path.join(base, current) if current else base) as entries:
            for entry in entries:
                name = f'{current}{os.sep}{entry.name}' if current else entry.name
                shown = name.replace(os.sep, '/')
                info = entry.stat(follow_symlinks=False)
                if is_link(info):
                    problems.append(f'link or junction: {shown}')
                    continue
                if entry.name.casefold() == '.git':
                    problems.append(f'Git checkout: {shown}')
                elif entry.name.casefold() == 'manifest.sha256':
                    problems.append(f'sealed evidence pack: {shown}')
                elif entry.name.casefold() in LOCKS:
                    problems.append(f'lock: {shown}')
                if stat.S_ISDIR(info.st_mode):
                    folders.append(shown)
                    pending.append(name)
                else:
                    files[shown] = (info.st_size, info.st_mtime_ns)
    return files, folders, problems


def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def identity(path):
    """(SHA-256, bytes, mtime) of a file that did not change while it was read. A folder listing can hold old values."""
    before = os.lstat(path)
    value = digest(path)
    after = os.lstat(path)
    require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), f'changed while it was read: {path}')
    return value, after.st_size, after.st_mtime_ns


def identities(folder, files):
    base = long(folder)
    with ThreadPoolExecutor(4) as pool:
        return dict(zip(files, pool.map(lambda name: identity(os.path.join(base, name.replace('/', os.sep))), files)))


def member_digest(archive, name):
    value = hashlib.sha256()
    with archive.open(name) as stream:
        while block := stream.read(BLOCK):
            value.update(block)
    return value.hexdigest()


def read_map(path):
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read('map.json'))


def archives(store):
    found = [path for path in store.glob('*.zip') if ARCHIVE_NAME.fullmatch(path.name)] if store.is_dir() else []
    return sorted(found, key=lambda path: int(path.name.split('-')[0]))


def contents(store):
    """SHA-256 -> the archive that holds it. A content is stored again only when the older copy was bad, so the
    newest copy counts."""
    held = {}
    for path in archives(store):
        try:
            with zipfile.ZipFile(path) as archive:
                held.update((name[2:], path) for name in archive.namelist() if name.startswith('o/'))
        except (OSError, zipfile.BadZipFile) as exc:
            raise RuntimeErrorDetail(f'the archive {path.name} cannot be read, so run verify and inspect it: {exc}') from exc
    return held


def check_held(values, held, checked):
    """Read back every archived content a folder relies on, once per run. A bad copy is dropped from `held`."""
    grouped = defaultdict(list)
    for value in values:
        if value in held and value not in checked:
            grouped[held[value]].append(value)
    for path, wanted in grouped.items():
        with zipfile.ZipFile(path) as archive:
            for value in wanted:
                try:
                    good = member_digest(archive, 'o/' + value) == value
                except (OSError, zipfile.BadZipFile, EOFError, RuntimeError, zlib.error):
                    good = False
                if good:
                    checked.add(value)
                else:
                    del held[value]


def patient(action, *args):
    """Virus scanners and the indexer hold a file for a moment; anything longer means it is in use."""
    for attempt in range(21):
        try:
            return action(*args)
        except PermissionError:
            if attempt == 20:
                raise
            time.sleep(.25)


def rename(source, target):
    try:
        patient(os.rename, long(source), long(target))
    except PermissionError as exc:
        raise RuntimeErrorDetail('something in the folder is open, so it is still in use') from exc


def workspace_path(value):
    workspace = plain_path(os.path.abspath(value))
    require((workspace / 'documentation').is_dir() and (workspace.parent / 'AGENTS.md').is_file(),
            f'not the workspace folder of a mod workflow checkout: {workspace}')
    return workspace


def named(workspace, value):
    """A folder given relative to the workspace, confined to it."""
    path = plain_path(os.path.abspath(workspace / value))
    require(path != workspace and inside(path, workspace), f'outside the workspace: {value}')
    return path


def original(path):
    return path.with_name(path.name[:-len(ASIDE)]) if path.name.endswith(ASIDE) else path


def aside_of(path):
    return path.with_name(original(path).name + ASIDE)


def existing(workspace, value):
    """A named folder, or what an interrupted run left of it."""
    path = named(workspace, value)
    found = next((item for item in (path, aside_of(path)) if item.exists()), None)
    require(found, f'no such folder: {value}')
    return found


def kept_folders(workspace, keep):
    return [original(existing(workspace, value)) for value in keep]


def is_kept(path, kept):
    return any(inside(original(path), item) or inside(item, original(path)) for item in kept)


def targets(workspace, also, kept):
    """({folder: whether --also named it}, [(folder, why it stays)])."""
    protected = [workspace / value for value in PROTECTED]
    chosen, skipped = {}, []
    for value in also:
        path = original(existing(workspace, value))
        parts = [item for item in (aside_of(path), path) if item.exists()]
        require(all(item.is_dir() for item in parts), f'not a folder: {value}')
        require(not any(inside(path, area) or inside(area, path) for area in protected), f'a protected folder: {path}')
        require(not any(inside(path, workspace / area) and path.parent != workspace / area or inside(workspace / area, path)
                        for area in AREAS), f'name a folder directly under the area, or one outside it: {value}')
        require(not any(inside(path, other) or inside(other, path) for other in chosen), f'listed twice: {path}')
        chosen.update(dict.fromkeys(parts, True))
    for area in AREAS:
        base = workspace / area
        if not base.is_dir():
            continue
        try:
            plain_path(base)
        except RuntimeErrorDetail as exc:
            skipped.append((base, str(exc)))
            continue
        for path in sorted(base.iterdir()):
            if path.is_dir():
                chosen.setdefault(path, False)
    for path in [path for path in chosen if is_kept(path, kept)]:
        del chosen[path]
        skipped.append((path, 'kept on request'))
    return chosen, skipped


def refusal(path, problems, processes, accepted, named_pack=False):
    """Why the folder stays, or None. An inspected stale lock, or a pack that --also names, is accepted."""
    if path in accepted:
        problems = [item for item in problems if not item.startswith('lock: ')]
    if named_pack:
        problems = [item for item in problems if item != 'sealed evidence pack: manifest.sha256']
    if problems:
        return problems[0] + (f' (and {len(problems) - 1} more)' if len(problems) > 1 else '')
    names = processes_naming(path, processes)
    return 'a running process names it: ' + ', '.join(names) if names else None


def remove(folder, files, folders):
    """Remove exactly what was read. A changed or added file stops the removal and stays."""
    base = long(folder)
    require(not is_link(os.lstat(base)), 'the folder became a link')

    def unlock(path, info):
        if not info.st_mode & stat.S_IWRITE:
            os.chmod(path, stat.S_IWRITE)
    for name, seen in files.items():
        path = os.path.join(base, name.replace('/', os.sep))
        info = os.lstat(path)
        require(not is_link(info) and (info.st_size, info.st_mtime_ns) == seen, f'changed after it was read: {name}')
        unlock(path, info)
        patient(os.unlink, path)
    for path in [*(os.path.join(base, name.replace('/', os.sep)) for name in sorted(folders, key=len, reverse=True)), base]:
        unlock(path, os.lstat(path))
        patient(os.rmdir, path)


def region_compression(stream, size):
    """Measure raw ZIP Deflate without buffering a whole region or changing its bytes."""
    compressor = zlib.compressobj(zlib.Z_DEFAULT_COMPRESSION, zlib.DEFLATED, -15)
    compressed = 0
    try:
        while chunk := stream.read(BLOCK):
            compressed += len(compressor.compress(chunk))
            if compressed >= size:
                return zipfile.ZIP_STORED
        compressed += len(compressor.flush())
        return zipfile.ZIP_DEFLATED if compressed < size else zipfile.ZIP_STORED
    finally:
        stream.seek(0)


def compression(item):
    """Keep generated font variants recoverable, even when their hashes differ."""
    name = item.replace('\\', '/').lower()
    if name.endswith(STORED):
        return zipfile.ZIP_STORED
    if name.endswith('.bin') and 'mcttf_fonts' in name.split('/')[:-1] and zipfile.bz2 is not None:
        return zipfile.ZIP_BZIP2
    return zipfile.ZIP_DEFLATED


def inventory(workspace):
    """Report retained workspace files by purpose. Never select files for removal."""
    groups = defaultdict(lambda: [0, 0])
    pending = [(long(workspace), ())]
    problems = []
    skipped = 0
    while pending:
        folder, parts = pending.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    info = entry.stat(follow_symlinks=False)
                    if is_link(info):
                        skipped += 1
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        pending.append((entry.path, parts + (entry.name,)))
                        continue
                    area = '/'.join(parts[:2]) or '(workspace root)'
                    if parts[:2] == ('validation', 'cleanup'):
                        area = '/'.join(parts[:3])
                    elif parts[:1] == ('inputs',):
                        area = 'inputs'
                    suffix = os.path.splitext(entry.name)[1].lower()
                    if suffix in ('.out', '.log'):
                        area += ' [logs]'
                    elif suffix == '.jar':
                        area += ' [JARs]'
                    elif suffix == '.zip':
                        area += ' [ZIPs]'
                    groups[area][0] += info.st_size
                    groups[area][1] += 1
        except OSError as exc:
            problems.append(f'{folder}: {exc}')

    print('Logical workspace bytes by folder and file type (includes retained and protected files)')
    for area, (size, count) in sorted(groups.items(), key=lambda pair: (-pair[1][0], pair[0])):
        print(f'{size:>16}  {count:>8} files  {area}')
    print(f'Total scanned: {sum(row[0] for row in groups.values())} bytes. Links skipped: {skipped}.')
    for problem in problems:
        print('INCOMPLETE', problem)
    return 3 if problems else 0


def write_archive(store, folder, name, known, folders, held, checked):
    """One new zip with the folder's map and every content the store lacks, read back before it counts."""
    base = long(folder)
    check_held({value for value, _, _ in known.values()}, held, checked)
    fresh = {}
    for item, (value, _, _) in known.items():
        if value not in held:
            fresh.setdefault(value, item)
    need = sum(known[item][1] for item in fresh.values())
    if shutil.disk_usage(store).free <= need + RESERVE:
        raise NoSpace(f'not enough free space to write {need} bytes safely')
    last = max((int(path.name.split('-')[0]) for path in archives(store)), default=0)
    target = store / f"{last + 1:04d}-{re.sub('[^A-Za-z0-9._-]+', '-', name)[:80]}.zip"
    part = target.with_suffix('.part')
    record = {'version': 1, 'folder': name, 'archived': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
              'folders': sorted(folders), 'files': {item: list(known[item]) for item in sorted(known)}}
    try:
        with zipfile.ZipFile(part, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for value, item in fresh.items():
                entry = zipfile.ZipInfo('o/' + value)
                entry.file_size = known[item][1]
                with open(os.path.join(base, item.replace('/', os.sep)), 'rb') as stream:
                    if item.lower().endswith('.mca'):
                        entry.compress_type = region_compression(stream, entry.file_size)
                    else:
                        entry.compress_type = compression(item)
                    with archive.open(entry, 'w') as out:
                        shutil.copyfileobj(stream, out, BLOCK)
            archive.writestr('map.json', json.dumps(record))
        with open(part, 'rb+') as stream:
            os.fsync(stream.fileno())
        with zipfile.ZipFile(part) as archive:
            require(json.loads(archive.read('map.json')) == record, 'the archive map did not read back equal')
            for value, item in fresh.items():
                require(member_digest(archive, 'o/' + value) == value, f'the archive copy differs: {item}')
        patient(os.replace, part, target)
    finally:
        part.unlink(missing_ok=True)
    held.update(dict.fromkeys(fresh, target))
    checked.update(fresh)
    return target


def finished_archive(store, name, known, held, checked):
    """The archive of an interrupted removal: it maps every file still in the moved folder, contents included."""
    for path in reversed(archives(store)):
        try:
            record = read_map(path)
        except KeyError:
            continue  # another zip that was put beside the archives
        if record['folder'] == name and all(record['files'].get(item) == list(value) for item, value in known.items()):
            values = {item[0] for item in record['files'].values()}
            check_held(values, held, checked)
            if values <= held.keys():
                return path
    return None


def archive_folder(workspace, store, path, held, checked, accepted, named_pack, note):
    home, aside = original(path), aside_of(path)
    name = home.relative_to(workspace).as_posix()
    resumed = path == aside
    require(resumed or not aside.exists(), f'{aside.name}, left by an earlier run, must go first')
    why = refusal(home, scan(path)[2], list_processes(), accepted, named_pack)
    require(not why, why)
    if not resumed:
        rename(home, aside)
    try:
        files, folders, problems = scan(aside)
        why = refusal(home, problems, [], accepted, named_pack)
        require(not why, why)
        known = identities(aside, files)
        target = (finished_archive(store, name, known, held, checked) if resumed else None) or \
            write_archive(store, aside, name, known, folders, held, checked)
    except BaseException:
        # A leftover of an earlier run may lack files, so it never gets its normal name back.
        if not resumed:
            rename(aside, home)
        raise
    # Logged before the removal, so verify knows the archive even when the run ends in the middle.
    note(f'- Stored `{name}` in `{target.name}`')
    try:
        remove(aside, {item: value[1:] for item, value in known.items()}, folders)
    except (RuntimeErrorDetail, OSError) as exc:
        raise RuntimeErrorDetail(f'only partly removed, `{aside.name}` remains and `{target.name}` holds all of it; '
                                 f'run apply again: {exc}') from exc
    return target, len(known), sum(value[1] for value in known.values())


def build_outputs(workspace, processes, kept):
    """([rebuildable Gradle folders that Git ignores], [(folder, why it stays)]). build/libs is never listed."""
    found, skipped = [], []
    project = workspace / 'project'
    if not project.is_dir() or is_link(os.lstat(project)):
        return found, skipped
    for repository in sorted(project.iterdir()):
        if is_link(os.lstat(repository)) or not (repository / '.git').exists():
            continue
        names = processes_naming(repository, processes)
        build = repository / 'build'
        candidates = [repository / '.gradle', *(build / name for name in BUILD_OUTPUT)]
        if build.exists() and is_link(os.lstat(build)):
            candidates = candidates[:1]
        for home in candidates:
            paths = [item for item in (aside_of(home), home) if item.is_dir()]
            if not paths:
                continue
            relative = home.relative_to(repository).as_posix()
            git = ['git', '-C', str(repository)]
            ignored = subprocess.run([*git, 'check-ignore', '-q', relative + '/'], capture_output=True).returncode == 0
            tracked = subprocess.run([*git, 'ls-files', '--', relative], capture_output=True)
            why = None
            if is_kept(home, kept):
                why = 'kept on request'
            elif names:
                why = 'a running process names the repository: ' + ', '.join(names)
            elif not ignored or tracked.returncode or tracked.stdout:
                why = 'Git does not ignore it'
            for path in paths:
                problems = [] if why else scan(path)[2]
                if why or problems:
                    skipped.append((path, why or problems[0]))
                else:
                    found.append(path)
    return found, skipped


def remove_output(path):
    aside = aside_of(path)
    if path != aside:
        require(not aside.exists(), f'{aside.name}, left by an earlier run, must go first')
        rename(path, aside)
    files, folders, problems = scan(aside)
    if problems:
        rename(aside, original(path))
        raise RuntimeErrorDetail(problems[0])
    remove(aside, files, folders)
    return sum(size for size, _ in files.values())


def measure(folder):
    """(logical bytes, folders and files that could not be read) under a folder; links are not followed."""
    total, unread, pending = 0, 0, [long(folder)]
    while pending:
        try:
            with os.scandir(pending.pop()) as entries:
                for entry in entries:
                    info = entry.stat(follow_symlinks=False)
                    if is_link(info):
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        pending.append(entry.path)
                    else:
                        total += info.st_size
        except OSError:
            unread += 1
    return total, unread


def gb(value):
    return f'{value / 1e9:.2f} GB'


def plan(workspace, also, keep, accept):
    kept, accepted = kept_folders(workspace, keep), kept_folders(workspace, accept)
    chosen, skipped = targets(workspace, also, kept)
    processes = list_processes()
    unique, total = {}, 0
    for path, named_pack in chosen.items():
        try:
            files, _, problems = scan(path)
        except OSError as exc:
            skipped.append((path, str(exc)))
            continue
        size = sum(item[0] for item in files.values())
        reason = refusal(original(path), problems, processes, accepted, named_pack)
        if reason:
            skipped.append((path, reason))
            continue
        total += size
        for name, (length, _) in files.items():
            unique[(name.rsplit('/', 1)[-1].lower(), length)] = length
        print(f'ARCHIVE {gb(size):>10}  {path.relative_to(workspace).as_posix()}')
    outputs, busy = build_outputs(workspace, processes, kept)
    for path in outputs:
        size = measure(path)[0]
        total += size
        print(f'REBUILD {gb(size):>10}  {path.relative_to(workspace).as_posix()}')
    for path, reason in skipped + busy:
        print(f'KEEP    {path.relative_to(workspace).as_posix()}: {reason}')
    need, free = sum(unique.values()), shutil.disk_usage(workspace).free
    print(f'Would remove {gb(total)} in logical files. Rough archive estimate: {gb(need)} '
          f'from file names and sizes. Actual storage can be higher or lower. The drive has {gb(free)} free.')
    if free < need + RESERVE:
        print('WARNING: space is short. Small folders go first and free space for the rest; some folders may stay.')
    return 0


def apply(workspace, also, keep, accept, reason):
    require(reason.strip() and '\n' not in reason, 'Give a one-line --reason for the log')
    kept, accepted = kept_folders(workspace, keep), kept_folders(workspace, accept)
    chosen, skipped = targets(workspace, also, kept)
    store = workspace / ARCHIVES
    store.mkdir(parents=True, exist_ok=True)
    plain_path(store)
    guard = store / 'running.lock'
    try:
        os.close(os.open(guard, os.O_WRONLY | os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        raise RuntimeErrorDetail(f'another run holds {guard}; delete it only when no run is active') from None

    failed = 0

    def append(text):
        with (store / 'log.md').open('a', encoding='utf-8', newline='\n') as stream:
            stream.write(text + '\n')

    def note(text):
        """Each line reaches the log at once, so an interrupted run still leaves a record. A log that stays locked
        does not stop the run; it fails it at the end."""
        nonlocal failed
        print(text, flush=True)
        try:
            patient(append, text)
        except OSError as exc:
            failed += 1
            print(f'This line is not in log.md: {exc}', flush=True)

    def shown(path):
        return original(path).relative_to(workspace).as_posix()
    try:
        for leftover in store.glob('*.part'):
            leftover.unlink()
        held, checked = contents(store), set()
        before, free = measure(workspace)[0], shutil.disk_usage(workspace).free
        note(f"## {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}\n\n- Reason: {reason}")
        for path, why in skipped:
            note(f'- Kept `{shown(path)}`: {why}')
        # Build output needs no archive, and small folders need little, so both make room for the large ones.
        try:
            outputs, busy = build_outputs(workspace, list_processes(), kept)
        except FAILURES as exc:
            outputs, busy = [], [(workspace / 'project', f'build output not checked: {exc}')]
        for path, why in busy:
            note(f'- Kept `{shown(path)}`: {why}')
        for path in outputs:
            try:
                note(f'- Removed rebuildable `{shown(path)}`: {remove_output(path)} bytes')
            except FAILURES as exc:
                failed += 1
                note(f'- Not removed `{shown(path)}`: {exc}')
        waiting = sorted(chosen, key=lambda path: (path == original(path), measure(path)[0]))
        for last_try in (False, True):
            short = []
            for path in waiting:
                try:
                    target, count, size = archive_folder(workspace, store, path, held, checked, accepted,
                                                         chosen[path], note)
                    note(f'- Archived `{shown(path)}`: {count} files, {size} bytes, in `{target.name}`')
                except NoSpace as exc:
                    short.append(path)
                    if last_try:
                        failed += 1
                        note(f'- Not archived `{shown(path)}`: {exc}')
                except FAILURES as exc:
                    failed += 1
                    note(f'- Not archived `{shown(path)}`: {exc}')
            waiting = short
        after, unread = measure(workspace)
        saved = 100 * (before - after) / before if before else 0
        note(f'- Workspace {before} -> {after} bytes ({gb(before)} -> {gb(after)}), {saved:.1f}% saved; '
             f'drive {gb(shutil.disk_usage(workspace).free - free)} more free'
             + (f'; {unread} paths could not be measured' if unread else '') + '\n')
    finally:
        guard.unlink(missing_ok=True)
    return 3 if failed else 0


def restore(archive, destination):
    archive = plain_path(os.path.abspath(archive))
    destination = plain_path(os.path.abspath(destination))
    require(not destination.exists(), f'the destination exists already: {destination}')
    record, held = read_map(archive), contents(archive.parent)
    for name in [*record['folders'], *record['files']]:
        require(not re.search(r'[:\\]', name) and all(part not in ('', '.', '..') for part in name.split('/')),
                f'the archive names a path outside its folder: {name!r}')
    missing = [name for name, item in record['files'].items() if item[0] not in held]
    require(not missing, f'{len(missing)} files are in no archive beside this one, such as {missing[:1]}')
    base = long(destination)
    os.makedirs(base)
    for name in record['folders']:
        os.makedirs(os.path.join(base, name.replace('/', os.sep)), exist_ok=True)
    grouped = defaultdict(list)
    for name, (value, _, modified) in record['files'].items():
        grouped[held[value]].append((name, value, modified))
    for path, items in grouped.items():
        with zipfile.ZipFile(path) as source:
            for name, value, modified in items:
                target = os.path.join(base, name.replace('/', os.sep))
                with source.open('o/' + value) as stream, open(target, 'xb') as out:
                    shutil.copyfileobj(stream, out, BLOCK)
                require(digest(target) == value, f'the restored file differs: {name}')
                os.utime(target, ns=(modified, modified))
    print(f"Restored {len(record['files'])} files of {record['folder']} to {destination}")
    return 0


def verify(store):
    """Reads every archived content and compares the archives with the ones the log names."""
    bad, distinct, maps = [], {}, {}
    for path in archives(store):
        try:
            with zipfile.ZipFile(path) as archive:
                maps[path.name] = json.loads(archive.read('map.json'))['files']
                for name in archive.namelist():
                    if not name.startswith('o/'):
                        continue
                    try:
                        good = member_digest(archive, name) == name[2:]
                    except (OSError, zipfile.BadZipFile, EOFError, RuntimeError, zlib.error):
                        good = False
                    distinct[name[2:]] = good
                    if not good:
                        bad.append(f'{path.name}: damaged content {name[2:]}')
        except (OSError, ValueError, KeyError, zipfile.BadZipFile, EOFError, RuntimeError, zlib.error) as exc:
            bad.append(f'{path.name}: cannot be read ({exc})')
    for archive, files in maps.items():
        bad += [f'{archive}: no good copy of {name}' for name, item in files.items() if not distinct.get(item[0])]
    log = store / 'log.md'
    if log.is_file():
        logged = set(re.findall(r'^- Stored .* in `([^`]+)`$', log.read_text(encoding='utf-8'), re.MULTILINE))
        bad += [f'{name}: named in the log but missing' for name in sorted(logged) if not (store / name).is_file()]
    for item in bad[:20]:
        print('BAD', item)
    print(f'{len(archives(store))} archives, {len(distinct)} distinct files, {len(bad)} problems')
    return 3 if bad else 0


def selective(workspace, spec, pin):
    """Only remove classified loose copies with an independent, byte-verified recovery witness."""
    raw = Path(spec).read_bytes()
    fingerprint = hashlib.sha256(raw).hexdigest()
    require(pin is None or pin == fingerprint, 'selection changed since preview')
    plan = json.loads(raw)
    require(plan['checkpoint'] in ('issue', 'implementation', 'submission', 'no-release'), 'bad checkpoint')
    for key in ('ownership', 'references', 'recovery'):
        require(isinstance(plan[key], str) and plan[key].strip(), f'missing {key} review')
    require(plan['workspace'] == str(workspace), 'selection belongs to another workspace')
    require(isinstance(plan['files'], list) and plan['files'], 'empty selection')
    processes = list_processes()
    units, rows, seen = set(), [], set()
    for row in plan['files']:
        name = row['path']
        require(isinstance(name, str) and re.fullmatch(r'[^:\\]+', name), 'invalid path')
        path = named(workspace, name)
        require(path.relative_to(workspace).as_posix() == name and path not in seen, 'duplicate or indirect target')
        seen.add(path)
        area = next((workspace / a for a in AREAS if inside(path, workspace / a)), None)
        require(area and len(path.relative_to(area).parts) >= 3, f'outside disposable areas: {name}')
        unit = area / path.relative_to(area).parts[0]
        require(unit.name.casefold() not in ('.git', 'release', 'releases', 'protected', 'shared')
                and not unit.name.casefold().endswith(ASIDE) and path.name.lower() not in
                ('manifest.json', 'manifest.sha256', 'session.lock', 'level.dat', 'level.dat_old'),
                f'protected record: {name}')
        require(row['kind'] in ('duplicate', 'regenerated') and isinstance(row['reason'], str) and row['reason'].strip(), 'missing classification')
        require(isinstance(row['witness'], str) and re.fullmatch(r'[^:\\]+', row['witness']), 'invalid witness')
        witness = named(workspace, row['witness'])
        require(witness.relative_to(workspace).as_posix() == row['witness'], 'indirect witness')
        require(any(inside(witness, workspace / base) for base in
                    ('dependencies', 'dependency-manager', 'validation/implementation', 'validation/campaigns',
                     'validation/release', 'validation/cleanup')), 'witness must survive disposal')
        require(path.is_file() and witness.is_file() and not path.samefile(witness)
                and os.lstat(path).st_nlink == 1, 'missing or linked copy')
        require(path.resolve() == path and witness.resolve() == witness, 'indirect path')
        units.add(unit)
        rows.append((path, witness, (row['sha256'], row['bytes'])))

    def idle(processes):
        for unit in units:
            problems = scan(unit)[2]
            why = refusal(unit, problems, processes, set())
            require(not why, f'{unit}: {why}')

    def check(path, witness, expected):
        for item in (path, witness):
            require(plain_path(item) == item and identity(item)[:2] == expected, f'changed file: {item}')
        require(os.lstat(path).st_nlink == 1, 'linked file')

    idle(processes)
    for path, witness, expected in rows:
        check(path, witness, expected)
        print(f'{path} ({expected[1]} bytes) <- {witness}')
    print(f'{len(rows)} files, {sum(r[2][1] for r in rows)} logical bytes. Selection SHA-256 {fingerprint}')
    if pin is not None:
        idle(list_processes())
        for path, witness, expected in rows:
            check(path, witness, expected)
            path.unlink()
            print(f'Removed {path}')
            require(identity(witness)[:2] == expected, f'recheck failed: {witness}')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('plan', 'apply'):
        command = commands.add_parser(name)
        command.add_argument('--workspace', required=True)
        command.add_argument('--also', action='append', default=[], help='another folder, relative to the workspace')
        command.add_argument('--keep', action='append', default=[], help='a folder to leave, relative to the workspace')
        command.add_argument('--accept-lock', action='append', default=[], metavar='FOLDER',
                             help='folder, relative to the workspace, whose lock was inspected and is stale')
        if name == 'apply':
            command.add_argument('--reason', required=True)
    command = commands.add_parser('selective', help='preview verified loose copies or apply the exact selection')
    command.add_argument('--workspace', required=True)
    command.add_argument('--spec', required=True)
    command.add_argument('--apply-sha256')
    command = commands.add_parser('restore')
    command.add_argument('--archive', required=True)
    command.add_argument('--to', required=True, help='new folder to create')
    command = commands.add_parser('inventory', help='read-only breakdown of retained workspace files')
    command.add_argument('--workspace', required=True)
    command = commands.add_parser('verify')
    command.add_argument('--workspace', required=True)
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='backslashreplace')
    try:
        if args.command == 'restore':
            return restore(args.archive, args.to)
        workspace = workspace_path(args.workspace)
        if args.command == 'selective':
            return selective(workspace, args.spec, args.apply_sha256)
        if args.command == 'inventory':
            return inventory(workspace)
        if args.command == 'verify':
            return verify(workspace / ARCHIVES)
        if args.command == 'plan':
            return plan(workspace, args.also, args.keep, args.accept_lock)
        return apply(workspace, args.also, args.keep, args.accept_lock, args.reason)
    except FAILURES as exc:
        print(f'REFUSED: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
