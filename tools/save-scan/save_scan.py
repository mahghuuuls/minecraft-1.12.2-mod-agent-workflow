"""Find entities by UUID in a stopped Minecraft 1.12.2 save. Reads only."""
from pathlib import Path
import argparse
import json
import os
import re
import struct
import sys
import uuid
import zlib

LIMIT = 256 * 1024 * 1024  # a larger decompressed file or chunk is reported as unreadable
DEPTH = 512                # the game's own nesting limit
SECTOR = 4096
ENTITY = re.compile(r'Level\.Entities\[\d+\](\.Passengers\[\d+\])*$')
VEHICLE = re.compile(r'RootVehicle\.Entity(\.Passengers\[\d+\])*$')
SHOULDER = re.compile(r'ShoulderEntity(Left|Right)$')


class Unreadable(Exception):
    pass


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, size):
        end = self.at + size
        if size < 0 or end > len(self.data):
            raise Unreadable('the NBT data ends early')
        part, self.at = self.data[self.at:end], end
        return part

    def number(self, form, size):
        return struct.unpack(form, self.take(size))[0]

    def text(self):
        return self.take(self.number('>H', 2)).decode('utf-8', 'replace')

    def value(self, kind, depth=0):
        if depth > DEPTH:
            raise Unreadable('the NBT data is nested too deeply')
        if kind in NUMBERS:
            return self.number(*NUMBERS[kind])
        if kind in ARRAYS:
            # The content is never searched: an array holds blocks, light or heights.
            self.take(self.number('>i', 4) * ARRAYS[kind])
            return None
        if kind == 8:
            return self.text()
        if kind == 9:
            item, count = self.number('>b', 1), self.number('>i', 4)
            if item == 0 and count > 0:
                raise Unreadable('an NBT list has no type')
            return [self.value(item, depth + 1) for _ in range(count)]
        if kind == 10:
            found = {}
            while True:
                tag = self.number('>b', 1)
                if tag == 0:
                    return found
                name = self.text()
                found[name] = self.value(tag, depth + 1)
        raise Unreadable(f'unknown NBT type {kind}')


NUMBERS = {1: ('>b', 1), 2: ('>h', 2), 3: ('>i', 4), 4: ('>q', 8), 5: ('>f', 4), 6: ('>d', 8)}
ARRAYS = {7: 1, 11: 4, 12: 8}


def parse(data):
    reader = Reader(data)
    if reader.number('>b', 1) != 10:
        raise Unreadable('not an NBT file')
    reader.text()
    return reader.value(10)


def inflate(data, gzipped):
    worker = zlib.decompressobj(31 if gzipped else 15)
    try:
        result = worker.decompress(data, LIMIT)
    except zlib.error as error:
        raise Unreadable(f'cannot be decompressed: {error}')
    if not worker.eof:
        raise Unreadable('the compressed data is cut off or too large')
    return result


def nbt_file(data):
    return parse(inflate(data, True) if data[:2] == b'\x1f\x8b' else data)


def chunks(data):
    """Yield (chunk index, NBT or Unreadable) for every chunk the region header lists."""
    if not data:
        return
    if len(data) < 2 * SECTOR:
        raise Unreadable('the region header is cut off')
    for index in range(1024):
        entry = struct.unpack_from('>I', data, index * 4)[0]
        if not entry:
            continue
        try:
            start = (entry >> 8) * SECTOR
            if start < 2 * SECTOR or start + 5 > len(data):
                raise Unreadable('the chunk lies outside the file')
            length, scheme = struct.unpack_from('>IB', data, start)
            sectors = entry & 255
            # Forge writes 255 for a chunk of 255 sectors or more; its own length then counts.
            if length < 1 or start + 4 + length > len(data) or (sectors < 255 and length + 4 > sectors * SECTOR):
                raise Unreadable('the chunk length is wrong')
            if scheme not in (1, 2):
                raise Unreadable(f'unknown chunk compression {scheme}')
            yield index, parse(inflate(data[start + 5:start + 4 + length], scheme == 1))
        except (Unreadable, RecursionError) as error:
            yield index, Unreadable(str(error))


def walk(value, path=''):
    """Yield (path, compound) for every compound, the root included."""
    stack = [(path, value)]
    while stack:
        path, value = stack.pop()
        if isinstance(value, dict):
            yield path, value
            stack.extend((f'{path}.{name}' if path else name, item) for name, item in value.items()
                         if isinstance(item, (dict, list)))
        elif isinstance(value, list) and value and isinstance(value[0], (dict, list)):
            stack.extend((f'{path}[{index}]', item) for index, item in enumerate(value))


def halves(most, least):
    if isinstance(most, int) and isinstance(least, int):
        return str(uuid.UUID(int=((most & (1 << 64) - 1) << 64) | (least & (1 << 64) - 1)))
    return None


def position(compound):
    pos = compound.get('Pos')
    if isinstance(pos, list) and len(pos) == 3 and all(isinstance(item, float) for item in pos):
        return [round(item, 2) for item in pos]
    return None


class Scan:
    def __init__(self, save, wanted):
        self.save, self.wanted = save, wanted
        self.matches = {item: [] for item in wanted}
        self.counts = dict.fromkeys(('regionFiles', 'chunks', 'entities', 'playerFiles', 'dataFiles'), 0)
        self.problems, self.stamps, self.dimensions = [], {}, set()

    def name(self, path):
        return path.relative_to(self.save).as_posix()

    def problem(self, path, reason, **where):
        self.problems.append({'file': self.name(path), **where, 'reason': str(reason)})

    def read(self, path):
        try:
            stat = path.stat()
            self.stamps[path] = (stat.st_size, stat.st_mtime_ns)
            return path.read_bytes()
        except OSError as error:
            self.problem(path, f'cannot be read: {error.strerror}')
            return None

    def search(self, root, path, storage, **where):
        for at, compound in walk(root):
            if storage == 'region' and ENTITY.match(at):
                self.counts['entities'] += 1
            for key, value in compound.items():
                if key.endswith('Most'):
                    prefix, found = key[:-4], halves(value, compound.get(key[:-4] + 'Least'))
                elif isinstance(value, str) and len(value) == 36:
                    prefix, found = key, value.lower()
                else:
                    continue
                if found not in self.wanted:
                    continue
                kind = 'reference'
                if prefix == 'UUID' and key == 'UUIDMost':
                    kind = self.kind(at, storage)
                    # The game writes Pos for every entity; an attribute modifier has a UUID but no Pos.
                    if kind == 'stored' and not position(compound):
                        kind = 'reference'
                match = {'kind': kind, 'storage': storage, 'file': self.name(path), **where,
                         'path': at if kind != 'reference' else f'{at}.{prefix}' if at else prefix}
                if isinstance(compound.get('id'), str):
                    match['id'] = compound['id']
                if kind != 'reference' and position(compound):
                    match['pos'] = position(compound)
                self.matches[found].append(match)

    @staticmethod
    def kind(at, storage):
        if storage == 'region':
            return 'entity' if ENTITY.match(at) else 'stored'
        if storage in ('player', 'level'):
            inner = at.removeprefix('Data.Player').removeprefix('.') if storage == 'level' else at
            if storage == 'level' and not at.startswith('Data.Player'):
                return 'stored'
            if not inner:
                return 'player'
            if VEHICLE.match(inner):
                return 'vehicle'
            if SHOULDER.match(inner):
                return 'shoulder'
        return 'stored'

    def region(self, path):
        data = self.read(path)
        if data is None:
            return
        self.counts['regionFiles'] += 1
        dimension = self.name(path.parent.parent) if path.parent.parent != self.save else 'overworld'
        self.dimensions.add(dimension)
        parts = re.fullmatch(r'r\.(-?\d+)\.(-?\d+)\.mca', path.name)
        if not parts:
            self.problem(path, 'the file name gives no region position')
            return
        left, top = int(parts[1]) * 32, int(parts[2]) * 32
        try:
            for index, root in chunks(data):
                chunk = [left + index % 32, top + index // 32]
                if isinstance(root, Unreadable):
                    self.problem(path, root, chunk=chunk)
                    continue
                self.counts['chunks'] += 1
                self.search(root, path, 'region', dimension=dimension, chunk=chunk)
        except Unreadable as error:
            self.problem(path, error)

    def plain(self, path, storage, count):
        data = self.read(path)
        if data is None:
            return None
        try:
            root = nbt_file(data)
        except (Unreadable, RecursionError) as error:
            self.problem(path, error)
            return None
        self.counts[count] += 1
        self.search(root, path, storage)
        return root

    def files(self):
        """Every file in scope. Linked folders are named as a problem and never followed."""
        found, linked = [], []
        def failed(error):
            raise OSError(f'a folder of the save cannot be listed: {error}')
        for base, folders, names in os.walk(self.save, onerror=failed):
            base = Path(base)
            for folder in list(folders):
                if (base / folder).is_symlink() or (base / folder).is_junction():
                    folders.remove(folder)
                    linked.append(base / folder)
            inside = base.relative_to(self.save).parts
            for name in names:
                if inside[-1:] == ('region',) and name.endswith('.mca'):
                    found.append(('region', base / name))
                elif inside == ('playerdata',) and name.endswith('.dat'):
                    found.append(('player', base / name))
                elif 'data' in inside and name.endswith('.dat'):
                    found.append(('data', base / name))
        return sorted(found, key=lambda item: item[1].as_posix()), sorted(linked)

    def run(self):
        level = self.save / 'level.dat'
        root = self.plain(level, 'level', 'dataFiles')
        found, linked = self.files()
        for path in linked:
            self.problem(path, 'a linked folder is not followed')
        for storage, path in found:
            if storage == 'region':
                self.region(path)
            else:
                self.plain(path, storage, 'playerFiles' if storage == 'player' else 'dataFiles')
        # In single player the game keeps the host in level.dat and in the player's own file.
        data = root.get('Data') if isinstance(root, dict) else None
        host = data.get('Player') if isinstance(data, dict) else None
        owner = halves(host.get('UUIDMost'), host.get('UUIDLeast')) if isinstance(host, dict) else None
        mirror = f'playerdata/{owner}.dat'
        for matches in self.matches.values():
            kinds = {(match['kind'], match['path']) for match in matches if match['file'] == mirror}
            for match in matches:
                inner = match['path'].removeprefix('Data.Player').removeprefix('.')
                if match['storage'] == 'level' and (match['kind'], inner) in kinds:
                    match['sameAs'] = mirror
        for path, stamp in self.stamps.items():
            try:
                stat = path.stat()
                changed = (stat.st_size, stat.st_mtime_ns) != stamp
            except OSError:
                changed = True
            if changed:
                self.problem(path, 'the file changed during the scan: stop the game first')
        for _, path in self.files()[0]:
            if path not in self.stamps:
                self.problem(path, 'the file appeared during the scan: stop the game first')
        complete, results = not self.problems, {}
        for item, matches in self.matches.items():
            held = [match for match in matches if match['kind'] != 'reference' and 'sameAs' not in match]
            results[item] = {'result': 'found' if held else 'absentInScope' if complete else 'unknown',
                             'copies': len(held), 'matches': matches}
        return {'schema': 1, 'save': str(self.save), 'complete': complete, 'uuids': results,
                'coverage': {**self.counts, 'dimensions': sorted(self.dimensions)}, 'problems': self.problems}


def show(report):
    for item, entry in report['uuids'].items():
        print(f"{item}: {entry['result']}, copies {entry['copies']}")
        for match in entry['matches']:
            extra = ''.join(f' {name}={match[name]}' for name in ('id', 'dimension', 'chunk', 'pos', 'sameAs') if name in match)
            print(f"  {match['kind']} {match['file']} {match['path'] or '(the player)'}{extra}")
    coverage = report['coverage']
    print('read: ' + ', '.join(f'{name} {value}' for name, value in coverage.items() if name != 'dimensions')
          + ', dimensions ' + (', '.join(coverage['dimensions']) or 'none'))
    for problem in report['problems']:
        print(f"NOT READ {problem['file']}" + (f" chunk {problem['chunk']}" if 'chunk' in problem else '') + f": {problem['reason']}")
    print('coverage: ' + ('complete' if report['complete'] else 'INCOMPLETE, so a UUID without a match is unknown, not absent'))


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('save', help='the world folder that holds level.dat, of a stopped game, or a copy of it')
    parser.add_argument('--uuid', action='append', required=True, help='an entity UUID; repeat it for more')
    parser.add_argument('--json', action='store_true', help='print the whole report as JSON')
    options = parser.parse_args(arguments)
    try:
        wanted = list(dict.fromkeys(str(uuid.UUID(item)) for item in options.uuid))
    except ValueError:
        parser.error('a --uuid is not a UUID')
    save = Path(options.save).absolute()
    if not (save / 'level.dat').is_file():
        parser.error(f'no level.dat in {save}: give the world folder itself')
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 4 * DEPTH))
    try:
        report = Scan(save, wanted).run()
    except OSError as error:
        print(f'save-scan: {error}', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2)) if options.json else show(report)
    return 0 if report['complete'] else 3


if __name__ == '__main__':
    sys.exit(main())
