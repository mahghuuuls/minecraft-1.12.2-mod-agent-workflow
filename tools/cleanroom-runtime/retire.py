"""Retire a stopped runtime this tool prepared, once its owning evidence pack holds its evidence.

`plan` runs every check and reports what `apply` would do; it writes nothing. `apply` runs the same checks under the
runtime's lock, copies runtime.json and profile.json aside, removes the folder, appends a log entry and verifies the
pack again. Any failed check refuses the retirement before anything is copied or removed."""
import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import time
import uuid

from common import RuntimeErrorDetail, check_tree, inside, plain_path, read_json, require, sha256
from session import read_manifest

TOOL = Path(__file__).resolve().parent
# The workflow repository's evidence-pack tool, when this tool sits in its usual place beside it.
VERIFIER = TOOL.parent / 'evidence-pack' / 'evidence-pack.ps1'
RECORDS = ('runtime.json', 'profile.json')
# FILE_ATTRIBUTE_REPARSE_POINT: junctions, symbolic links and every other reparse point.
REPARSE_POINT = 0x400
LINK_FOUND = 'a link or reparse point appeared under the runtime'


def outside(folder, path, label, of='runtime folder'):
    require(not inside(path, folder) and not inside(folder, path), f'the {label} overlaps the {of}: {path}')


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & REPARSE_POINT)


def listing(folder):
    """The entries of a folder that is itself no link, read just before they are used."""
    require(not is_link(os.lstat(folder)), f'{LINK_FOUND}: {folder}')
    with os.scandir(folder) as entries:
        return sorted(Path(entry.path) for entry in entries)


def walk_files(folder, links='refuse'):
    """(path, own status) for every file under the folder. A link or reparse point is never entered: it refuses the
    walk, or with links='skip' is passed over. os.walk is not used because it enters junctions on recent Pythons."""
    pending = [folder]
    while pending:
        current = pending.pop()
        if links == 'skip' and is_link(os.lstat(current)):
            continue
        for path in listing(current):
            info = os.lstat(path)
            if is_link(info):
                require(links == 'skip', f'{LINK_FOUND}: {path}')
            elif stat.S_ISDIR(info.st_mode):
                pending.append(path)
            else:
                yield path, info


def read_processes():
    """Every process with its parent, creation time, executable and command line (None when unreadable)."""
    query = ("$ErrorActionPreference='Stop'; "
             "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); "
             "@(Get-CimInstance Win32_Process | ForEach-Object { [pscustomobject]@{ "
             "pid=[int]$_.ProcessId; parent=[int]$_.ParentProcessId; name=[string]$_.Name; "
             "created=$(if ($_.CreationDate) { $_.CreationDate.ToFileTimeUtc() } else { 0 }); "
             "path=$_.ExecutablePath; commandLine=$_.CommandLine } }) | ConvertTo-Json -Compress -Depth 2")
    run = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', query],
                         check=True, capture_output=True, encoding='utf-8', timeout=60)
    data = json.loads(run.stdout)
    return data if isinstance(data, list) else [data]


def unreadable_java(process):
    return process.get('commandLine') is None and (process.get('name') or '').lower() in ('java.exe', 'javaw.exe')


def list_processes(readings=5, pause=1):
    """read_processes, with every Java process that shows no command line looked up again.

    Windows gives none for a moment while a program starts or ends. One that has ended since is left out, and one that
    stays unreadable stays in the list. Only these are followed, not Java processes that started later: on a busy
    computer every new reading can meet another one."""
    processes = read_processes()
    for _ in range(readings - 1):
        if not any(map(unreadable_java, processes)):
            break
        time.sleep(pause)
        later = {process['pid']: process for process in read_processes()}
        processes = [later.get(process['pid']) if unreadable_java(process) else process for process in processes]
        processes = [process for process in processes if process]
    return processes


def processes_naming(root, processes, own_pid=None):
    """Processes whose command line or executable names the runtime folder, leaving out this process and its callers.

    A caller such as host-run or a shell names the folder in its own command line to start the retirement."""
    own_pid = os.getpid() if own_pid is None else own_pid
    table = {p['pid']: p for p in processes}
    callers, pid = set(), own_pid
    while pid in table and pid not in callers:
        callers.add(pid)
        parent = table.get(table[pid]['parent'])
        # A parent created after its child is an unrelated process that reused the PID.
        if not parent or (parent['created'] and table[pid]['created'] and parent['created'] > table[pid]['created']):
            break
        pid = parent['pid']
    folder = re.compile(re.escape(root.as_posix().casefold()) + r'(?:[/"\'\s;,]|$)')
    found = []
    for process in processes:
        if process['pid'] in callers:
            continue
        line, path = process.get('commandLine'), process.get('path')
        if unreadable_java(process):
            found.append(f"{process['name']} {process['pid']} (its command line cannot be read)")
            continue
        for text in (line, path):
            if text and folder.search(text.replace('\\', '/').casefold()):
                found.append(f"{process.get('name')} {process['pid']}")
                break
    return found


def run_verifier(manifest):
    """The evidence-pack tool's own verify, or None when the tool is not beside this one."""
    if not VERIFIER.is_file():
        return None
    run = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                          '-File', str(VERIFIER), 'verify', '-Manifest', str(manifest)],
                         capture_output=True, encoding='utf-8', errors='replace', timeout=3600)
    lines = [line.strip() for line in (run.stdout + run.stderr).splitlines() if line.strip()]
    return {'ok': run.returncode == 0, 'output': lines[-3:]}


def inventory(folder):
    """Relative path -> (bytes, SHA-256) for every file under the folder."""
    files = {}
    if folder.is_dir():
        for path, info in walk_files(folder):
            files[path.relative_to(folder).as_posix()] = (info.st_size, sha256(path))
    return files


def count(root, skip=(), links='refuse'):
    files = size = 0
    for path, info in walk_files(root, links):
        if path not in skip:
            files += 1
            size += info.st_size
    return files, size


def retained_path(pack, value):
    """The pack file a manifest retainedPath names, confined to the pack folder."""
    message = f'the pack manifest lists a retained path outside the pack folder: {value!r}'
    require(isinstance(value, str) and bool(value) and '\\' not in value and ':' not in value
            and not PurePosixPath(value).is_absolute()
            and all(part not in ('', '.', '..') for part in value.split('/')), message)
    path = pack / Path(*value.split('/'))
    require(inside(path.resolve(), pack), message)
    return path


def pack_coverage(root, pack_manifest, cache=None):
    """The pack folder prefix that holds this runtime's runtime.json and every evidence file, byte for byte."""
    pack = pack_manifest.parent
    outside(root, pack, 'evidence pack')
    require(pack_manifest.is_file(), f'no pack manifest at {pack_manifest}')
    hash_file = pack / 'manifest.sha256'
    require(hash_file.is_file(), f'the pack has no manifest.sha256: {hash_file}')
    recorded = re.fullmatch(r'([0-9A-Fa-f]{64})\s+manifest\.json', hash_file.read_text(encoding='utf-8-sig').strip())
    require(bool(recorded), 'the pack manifest.sha256 has an unexpected format')
    manifest_hash = sha256(pack_manifest)
    require(recorded.group(1).lower() == manifest_hash, 'the pack manifest.json does not match its manifest.sha256')
    if cache:
        require(manifest_hash in cache, 'Owning manifest changed during batch')
        entries = cache[manifest_hash]
    else:
        entries = {}
        for entry in read_json(pack_manifest).get('files', []):
            retained_path(pack, entry['retainedPath'])
            entries[entry['retainedPath']] = (int(entry['bytes']), entry['sha256'].lower())
        if cache is not None:
            cache[manifest_hash] = entries
    record = (root / 'runtime.json').stat().st_size, sha256(root / 'runtime.json')
    evidence = {'evidence/' + path: identity for path, identity in inventory(root / 'evidence').items()}
    prefixes = sorted(path[:-len('runtime.json')] for path, identity in entries.items()
                      if (path == 'runtime.json' or path.endswith('/runtime.json')) and identity == record)
    require(bool(prefixes), "the pack holds no byte-equal copy of this runtime's runtime.json")
    best, missing = None, None
    for prefix in prefixes:
        absent = sorted(path for path, identity in evidence.items() if entries.get(prefix + path) != identity)
        if missing is None or len(absent) < len(missing):
            best, missing = prefix, absent
    require(not missing, f"the pack copy at '{best}' lacks or differs for {len(missing)} of the runtime's "
                        f"{len(evidence)} evidence files, such as {missing[:1] and missing[0]}")
    # The manifest says the pack holds them; read the retained bytes themselves too.
    for path, identity in [('runtime.json', record), *evidence.items()]:
        retained = retained_path(pack, best + path)
        require(retained.is_file() and (retained.stat().st_size, sha256(retained)) == identity,
               f'the retained pack file differs from its manifest: {best + path}')
    return {'manifest': str(pack_manifest), 'manifestSha256': manifest_hash, 'prefix': best,
            'evidenceFiles': len(evidence)}


def identify(root, expected_sha256, token=None):
    """The checks that the folder is a runtime this tool prepared; returns its path and runtime.json SHA-256.

    With a token, active.lock must be the retirement's own lock holding that token; without one it must be absent."""
    root = plain_path(root)
    require(root.is_dir(), f'no runtime folder at {root}')
    require(root.parent.name == 'runtime' and bool(re.fullmatch('[a-z0-9][a-z0-9-]{0,47}', root.name)),
           'the folder is not a runtime/<name> folder as prepare creates it')
    lock = root / 'active.lock'
    if token is None:
        require(not lock.exists(), 'active.lock is present: a session or refresh owns the runtime, or a stale lock '
                                  'needs inspection first')
    else:
        require((read_json(lock) or {}).get('token') == token, 'active.lock changed during the retirement')
    require(not (root / 'preparing.json').exists(), 'preparing.json is present: the preparation or a refresh is incomplete')
    for name in RECORDS:
        require((root / name).is_file(), f'{name} is missing, so this is not a runtime the tool prepared')
    try:
        manifest = read_manifest(root)
    except Exception as exc:
        raise RuntimeErrorDetail(f'the manifest is not one this tool wrote for this folder ({exc})') from exc
    require(isinstance(manifest.get('immutable'), dict) and isinstance(manifest.get('authorization'), dict),
           'the manifest is not one this tool wrote for this folder')
    manifest_sha256 = sha256(root / 'runtime.json')
    if expected_sha256:
        require(manifest_sha256 == expected_sha256.lower(),
               f'runtime.json SHA-256 {manifest_sha256} differs from the one recorded at its prepare')
    return root, manifest_sha256


def log_writable(log):
    """Refuses a log whose folder cannot be created or written, judged without writing anything."""
    require(not log.exists() or log.is_file(), f'the log is not a file: {log}')
    folder = log.parent
    while not folder.exists() and folder.parent != folder:
        folder = folder.parent
    require(folder.is_dir(), f'the log folder cannot be created, {folder} is not a folder: {log}')
    require(os.access(folder, os.W_OK) and (not log.exists() or os.access(log, os.W_OK)),
            f'the log cannot be written: {log}')


def probe_log(log):
    """Creates the log's folder and proves a write there before anything is removed; the log itself is unchanged."""
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        if log.exists():
            with log.open('a', encoding='utf-8'):
                pass
        else:
            probe = log.with_name(f'.{log.name}.{uuid.uuid4().hex}.probe')
            probe.write_bytes(b'')
            probe.unlink()
    except OSError as exc:
        raise RuntimeErrorDetail(f'the log cannot be written: {log} ({exc})') from exc


def check(root, pack, records, log, expected_sha256, token=None, *, cache=None, processes=None):
    """Every check before a retirement; returns the facts the plan reports. Raises on the first refusal."""
    root, manifest_sha256 = identify(root, expected_sha256, token)
    check_tree(root)
    records = plain_path(records) / root.name
    log = plain_path(log)
    outside(root, records, 'records folder')
    outside(root, log, 'log')
    pack = plain_path(pack) if pack else None
    if pack:
        outside(pack.parent, records, 'records folder', 'evidence pack folder')
        outside(pack.parent, log, 'log', 'evidence pack folder')
    for name in RECORDS:
        target = records / name
        require(not target.exists() or (target.is_file() and sha256(target) == sha256(root / name)),
               f'a different {name} is already kept at {target}')
    log_writable(log)
    if pack:
        coverage = pack_coverage(root, pack, cache)
    else:
        coverage = None
        require(not inventory(root / 'evidence'), 'the runtime holds session evidence, so name its owning pack with --pack')
    names = processes_naming(root, list_processes() if processes is None else processes)
    require(not names, 'a running process names the runtime folder: ' + ', '.join(names) + ' (nothing was stopped)')
    return {'root': root, 'manifestSha256': manifest_sha256, 'records': records, 'log': log, 'pack': coverage}


def verify_pack(coverage, stage):
    if not coverage:
        return 'no pack'
    result = run_verifier(coverage['manifest'])
    if result is None:
        return f'not run: the evidence-pack tool is not at {VERIFIER}; verify the pack by hand'
    require(result['ok'] or stage == 'after', 'the evidence-pack verifier failed: ' + ' / '.join(result['output']))
    return 'verified' if result['ok'] else 'FAILED: ' + ' / '.join(result['output'])


def describe(facts, files, size):
    pack = facts['pack']
    return {'root': str(facts['root']), 'files': files, 'bytes': size, 'manifestSha256': facts['manifestSha256'],
            'records': str(facts['records']), 'log': str(facts['log']),
            'pack': pack and {**pack, 'retainedAt': pack['prefix'] or '(pack root)'}}


def take_lock(root):
    """Create the runtime's active.lock for this retirement; returns the lock and its token."""
    lock, token = root / 'active.lock', uuid.uuid4().hex
    try:
        fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
    except FileExistsError:
        raise RuntimeErrorDetail('active.lock is present: a session or refresh owns the runtime, or a stale '
                                 'lock needs inspection first') from None
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        json.dump({'pid': os.getpid(), 'token': token, 'operation': 'retire'}, stream)
    return lock, token


def copy_record(source, target):
    """Copy through a temporary file renamed into place, so a failed copy leaves no partial record behind."""
    temp = target.with_name(f'.{target.name}.{uuid.uuid4().hex}.tmp')
    try:
        with temp.open('xb') as stream:
            stream.write(source.read_bytes())
            stream.flush()
            os.fsync(stream.fileno())
        require(sha256(temp) == sha256(source), f'the copy of {source.name} did not read back equal')
        os.replace(temp, target)
    finally:
        if temp.exists():
            temp.unlink()
    require(sha256(target) == sha256(source), f'the copy of {source.name} did not read back equal')


def remove_tree(root, lock):
    """Remove every file and folder under root, then root itself; the lock goes last.

    Each entry's own status is read just before it is removed or entered. A link or reparse point, such as a junction
    made after the checks, stops the removal there: it is neither entered nor removed."""
    def clear(folder):
        for path in listing(folder):
            if path == lock:
                continue
            info = os.lstat(path)
            require(not is_link(info), f'{LINK_FOUND}, so the removal stopped before it: {path}')
            if stat.S_ISDIR(info.st_mode):
                clear(path)
                path.rmdir()
            else:
                if not info.st_mode & stat.S_IWRITE:
                    os.chmod(path, stat.S_IWRITE)
                path.unlink()
    clear(root)
    lock.unlink()
    root.rmdir()


def append_log(log, facts, files, size, reason, verified, outcome):
    pack = facts['pack']
    time = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    where = (f"`{pack['manifest']}`, manifest SHA-256 `{pack['manifestSha256']}`, at "
             f"`{pack['prefix'] or '(pack root)'}` ({pack['evidenceFiles']} evidence files and `runtime.json`)"
             if pack else 'no pack: the runtime held no session evidence')
    lines = [f"## Retired `{facts['root']}`, {time}", '',
             f'- Outcome: {outcome}',
             f'- Reason: {reason}',
             f'- Files / bytes removed: {files}, {size}',
             f"- Manifest (`runtime.json`) SHA-256: `{facts['manifestSha256']}`",
             f'- Evidence: {where}',
             f"- Pack verification: before {verified[0]}; after {verified[1]}",
             f"- Records: `{facts['records']}` (`runtime.json`, `profile.json`)",
             '- Command: `runtime.py retire apply`', '', '']
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('a', encoding='utf-8', newline='\n') as stream:
        if stream.tell() == 0:
            stream.write('# Runtime retirement log\n\n')
        stream.write('\n'.join(lines))


def log_entry(log, *details):
    """Append the log entry after the removal; returns None, or the error that stopped it."""
    try:
        append_log(log, *details)
        return None
    except Exception as exc:
        return f'{type(exc).__name__}: {exc}'


def retire(mode, root, pack, records, log, reason, expected_sha256=None):
    require(mode in ('plan', 'apply'), 'Use retire plan or retire apply')
    require(isinstance(reason, str) and reason.strip() and '\n' not in reason, 'Give a one-line --reason for the log')
    lock = token = None
    try:
        if mode == 'apply':
            # The folder must be this tool's runtime before the retirement writes its lock into it.
            root = identify(root, expected_sha256)[0]
            # Hold the runtime's lock from the checks to the removal, so no session or refresh can start in between.
            lock, token = take_lock(root)
        facts = check(root, pack, records, log, expected_sha256, token)
        before = verify_pack(facts['pack'], 'before')
        files, size = count(facts['root'], skip={lock} if lock else ())
        if mode == 'plan':
            return {'status': 'plan', 'packVerification': before, 'wouldRemove': describe(facts, files, size),
                    'reason': reason, 'next': 'run the same command with apply'}
        probe_log(facts['log'])
        facts['records'].mkdir(parents=True, exist_ok=True)
        for name in RECORDS:
            copy_record(facts['root'] / name, facts['records'] / name)
    except Exception as exc:
        if lock and lock.exists() and (read_json(lock) or {}).get('token') == token:
            lock.unlink()
        raise RuntimeErrorDetail(f'Retire refused, nothing was removed: {exc}') from exc
    root = facts['root']
    try:
        remove_tree(root, lock)
    except Exception as exc:
        left = count(root, links='skip') if root.exists() else (0, 0)
        failed = log_entry(facts['log'], facts, files - left[0], size - left[1], reason, (before, 'not run'),
                           f'INCOMPLETE: {exc}; {left[0]} files remain and active.lock is kept for inspection')
        raise RuntimeErrorDetail(f'Removal incomplete, {left[0]} files remain and active.lock is kept: {exc}'
                                 + (f"; the log entry could not be written to {facts['log']}: {failed}" if failed else '')
                                 ) from exc
    after = verify_pack(facts['pack'], 'after')
    failed = log_entry(facts['log'], facts, files, size, reason, (before, after), 'removed')
    result = {'status': 'retired', 'removed': describe(facts, files, size), 'reason': reason,
              'packVerification': {'before': before, 'after': after}}
    errors = []
    if after.startswith('FAILED'):
        errors.append('The runtime was removed, but the pack no longer verifies: ' + after)
    if failed:
        message = f"The runtime was removed, but its log entry could not be written to {facts['log']}: {failed}"
        print(message, file=sys.stderr, flush=True)
        errors.append(message)
        result['logError'] = failed
    if errors:
        result.update(status='failed', error=' '.join(errors))
    return result


def batch_inventory(root):
    """Bind the preview to the files on disk, including writes that leave the size unchanged."""
    rows = sorted((path.relative_to(root).as_posix(), st.st_size, st.st_mtime_ns, st.st_ino)
                  for path, st in walk_files(root) if path != root / 'active.lock')
    return len(rows), sum(row[1] for row in rows), digest_rows(rows)


def digest_rows(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def retire_batch(mode, roots, pack, records, log, reason, preview=None):
    """One owning pack. Hold all locks through preflight and recheck each runtime before removal."""
    require(mode in ('plan', 'apply') and 1 <= len(roots) <= 64, 'Expected 1 to 64 runtimes')
    require(reason.strip() and not any(c in reason for c in '\r\n'), 'Give a one-line reason')
    roots = sorted(plain_path(p) for p in roots)
    require(len(set(roots)) == len(roots) and len({p.parent for p in roots}) == 1,
            'Use distinct runtimes in one workspace')
    pack = plain_path(pack)
    require(pack.name == 'manifest.json', 'Use a sealed owning pack')
    for path in (pack, plain_path(records), plain_path(log)):
        outside(roots[0].parent, path, 'batch output or pack', 'runtime area')
    locks, cache, plans = {}, {}, []
    completed = []
    removing = None
    try:
        if mode == 'apply':
            require(preview, 'Use --plan-sha256 from retire-batch plan')
            for root in roots:
                identify(root, None)
                locks[root] = take_lock(root)
        processes = list_processes()
        for root in roots:
            facts = check(root, pack, records, log, None, locks.get(root, (None, None))[1],
                          cache=cache, processes=processes)
            files, size, inventory_hash = batch_inventory(root)
            plans.append(dict(describe(facts, files, size), inventory=inventory_hash,
                              profile=sha256(root / 'profile.json')))
        pin = digest_rows([plans, reason])
        require(mode == 'plan' or pin == preview, 'Batch changed since preview. Plan again.')
        before = verify_pack(facts['pack'], 'before')
        require(before == 'verified', 'Batch requires a working evidence-pack verifier')
        if mode == 'plan':
            return dict(status='plan', planSha256=pin, wouldRemove=plans, reason=reason)
        probe_log(plain_path(log))
        for root, row in zip(roots, plans):
            dest = Path(row['records'])
            dest.mkdir(parents=True, exist_ok=True)
            for name in RECORDS:
                copy_record(root / name, dest / name)
        # A failed or interrupted batch leaves a durable per-root trail. No after-check is claimed early.
        try:
            for root, row in zip(roots, plans):
                lock, token = locks[root]
                facts = check(root, pack, records, log, row['manifestSha256'], token, cache=cache)
                files, size, inventory_hash = batch_inventory(root)
                require(inventory_hash == row['inventory'] and sha256(root / 'profile.json') == row['profile'],
                        f'Changed during batch: {root}')
                require(facts['pack']['manifestSha256'] == row['pack']['manifestSha256'], 'Pack changed')
                removing = root
                try:
                    remove_tree(root, lock)
                except Exception as exc:
                    log_entry(facts['log'], facts, 0, 0, reason, (before, 'pending'),
                              f'INCOMPLETE batch {pin}, inspect remaining files: {exc}')
                    raise
                removing = None
                completed.append(str(root))
                error = log_entry(facts['log'], facts, files, size, reason, (before, 'batch pending'),
                                  f'removed in batch {pin}')
                require(not error, f'Runtime removed, log failed: {root}: {error}')
        finally:
            after = verify_pack(facts['pack'], 'after')
            if sha256(pack) != plans[0]['pack']['manifestSha256']:
                after = 'FAILED: batch pack changed'
            with plain_path(log).open('a', encoding='utf8') as stream:
                stream.write(f'\nBatch {pin} removed {len(completed)}/{len(roots)}. Final verification {after}.\n')
            require(after == 'verified', f'After removal of {completed}, verification failed: {after}')
        return dict(status='retired', removed=completed, bytes=sum(p['bytes'] for p in plans),
                    planSha256=pin, packVerification=dict(before=before, after=after))
    finally:
        for root, (lock, token) in locks.items():
            if root != removing and lock.exists() and (read_json(lock) or {}).get('token') == token:
                lock.unlink()
