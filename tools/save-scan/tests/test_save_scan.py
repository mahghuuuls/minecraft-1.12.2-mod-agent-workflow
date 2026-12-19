import contextlib
import gzip
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import save_scan

HORSE, PARROT, HOST, NOBODY = (str(uuid.UUID(int=n << 64 | 0xF000000000000000 | n)) for n in (0x8000000000000001, 2, 3, 4))


class Long(int):
    pass


def text(value):
    data = value.encode()
    return struct.pack('>H', len(data)) + data


def tag(value):
    if isinstance(value, Long):
        return 4, struct.pack('>q', value)
    if isinstance(value, int):
        return 3, struct.pack('>i', value)
    if isinstance(value, float):
        return 6, struct.pack('>d', value)
    if isinstance(value, bytes):
        return 7, struct.pack('>i', len(value)) + value
    if isinstance(value, str):
        return 8, text(value)
    if isinstance(value, list):
        items = [tag(item) for item in value]
        return 9, struct.pack('>bi', items[0][0] if items else 0, len(items)) + b''.join(data for _, data in items)
    body = b''
    for name, item in value.items():
        kind, data = tag(item)
        body += struct.pack('>b', kind) + text(name) + data
    return 10, body + b'\0'


def nbt(value):
    return b'\x0a\0\0' + tag(value)[1]


def ident(value, prefix='UUID'):
    most, least = struct.unpack('>qq', uuid.UUID(value).bytes)
    return {prefix + 'Most': Long(most), prefix + 'Least': Long(least)}


def mob(value, **more):
    return {'id': 'minecraft:horse', 'Pos': [1.5, 64.0, -2.25], **ident(value), **more}


def region(entries, scheme=2):
    """entries: {chunk index: chunk NBT, or raw bytes written as the stored chunk}"""
    header, body = bytearray(8192), b''
    for index, value in entries.items():
        if not isinstance(value, bytes):
            data = zlib.compress(nbt(value)) if scheme == 2 else gzip.compress(nbt(value))
            value = struct.pack('>IB', len(data) + 1, scheme) + data
        sectors = -(-len(value) // 4096)
        struct.pack_into('>I', header, index * 4, (2 + len(body) // 4096) << 8 | sectors)
        body += value.ljust(sectors * 4096, b'\0')
    return bytes(header) + body


def chunk(*entities, **more):
    return {'Level': {'Entities': list(entities), 'Blocks': bytes(64), **more}}


class SaveScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='save-scan-test-')
        self.save = Path(self.tmp.name).resolve() / 'world'
        self.put('level.dat', gzip.compress(nbt({'Data': {'LevelName': 'test'}})))

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, data):
        path = self.save / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def scan(self, *wanted, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = save_scan.main([str(self.save), '--json', *(part for item in wanted for part in ('--uuid', item))])
        self.assertEqual(code, result, out.getvalue())
        return json.loads(out.getvalue())

    def one(self, report, item=HORSE):
        self.assertEqual(1, len(report['uuids'][item]['matches']), report)
        return report['uuids'][item]['matches'][0]

    def test_entity_in_a_region_with_its_place(self):
        self.put('region/r.-1.0.mca', region({33: chunk(mob(HORSE)), 0: chunk()}))
        report = self.scan(HORSE, NOBODY)
        self.assertEqual({'kind': 'entity', 'storage': 'region', 'file': 'region/r.-1.0.mca', 'dimension': 'overworld',
                          'chunk': [-31, 1], 'path': 'Level.Entities[0]', 'id': 'minecraft:horse', 'pos': [1.5, 64.0, -2.25]},
                         self.one(report))
        self.assertEqual(('absentInScope', 0), (report['uuids'][NOBODY]['result'], report['uuids'][NOBODY]['copies']))
        self.assertEqual((1, 2, 1), tuple(report['coverage'][name] for name in ('regionFiles', 'chunks', 'entities')))

    def test_nested_passenger_in_another_dimension_and_gzip_chunk(self):
        cart = mob(NOBODY, Passengers=[mob(PARROT, Passengers=[mob(HORSE)])])
        self.put('DIM-1/region/r.0.0.mca', region({5: chunk(cart)}, scheme=1))
        match = self.one(self.scan(HORSE))
        self.assertEqual(('entity', 'DIM-1', 'Level.Entities[0].Passengers[0].Passengers[0]'),
                         (match['kind'], match['dimension'], match['path']))

    def test_vehicle_and_shoulder_live_only_in_player_data(self):
        self.put('region/r.0.0.mca', region({0: chunk()}))
        self.put(f'playerdata/{HOST}.dat', gzip.compress(nbt({
            **ident(HOST), 'RootVehicle': {**ident(HORSE, 'Attach'), 'Entity': mob(HORSE)}, 'ShoulderEntityLeft': mob(PARROT)})))
        report = self.scan(HORSE, PARROT, HOST)
        self.assertEqual({'vehicle', 'reference'}, {match['kind'] for match in report['uuids'][HORSE]['matches']})
        self.assertEqual(1, report['uuids'][HORSE]['copies'])
        self.assertEqual('shoulder', self.one(report, PARROT)['kind'])
        self.assertEqual('player', self.one(report, HOST)['kind'])

    def test_single_player_host_is_not_counted_twice(self):
        player = {**ident(HOST), 'RootVehicle': {'Entity': mob(HORSE)}}
        self.put('level.dat', gzip.compress(nbt({'Data': {'Player': player}})))
        alone = self.scan(HORSE)['uuids'][HORSE]
        self.assertEqual((1, 'vehicle'), (alone['copies'], alone['matches'][0]['kind']))
        self.put(f'playerdata/{HOST}.dat', gzip.compress(nbt(player)))
        both = self.scan(HORSE)['uuids'][HORSE]
        self.assertEqual((1, 2), (both['copies'], len(both['matches'])))
        # An older player file without the vehicle does not hide what level.dat holds.
        self.put(f'playerdata/{HOST}.dat', gzip.compress(nbt(ident(HOST))))
        self.assertEqual(1, self.scan(HORSE)['uuids'][HORSE]['copies'])

    def test_two_copies_are_counted(self):
        self.put('region/r.0.0.mca', region({0: chunk(mob(HORSE)), 1: chunk(mob(HORSE))}))
        self.assertEqual(2, self.scan(HORSE)['uuids'][HORSE]['copies'])

    def test_mod_storage_is_stored_and_a_mention_is_only_a_reference(self):
        self.put('data/somemod/mounts.dat', gzip.compress(nbt({'data': {'mounts': [mob(HORSE)], 'OwnerUUID': PARROT}})))
        self.put('data/idcounts.dat', nbt({'map': 1}))
        self.put('region/r.0.0.mca', region({0: chunk(TileEntities=[{'id': 'jar', 'held': mob(HORSE)}])}))
        report = self.scan(HORSE, PARROT)
        self.assertEqual(['stored', 'stored'], [match['kind'] for match in report['uuids'][HORSE]['matches']])
        self.assertEqual('reference', self.one(report, PARROT)['kind'])
        self.assertEqual(('absentInScope', 0), (report['uuids'][PARROT]['result'], report['uuids'][PARROT]['copies']))

    def test_an_attribute_modifier_is_not_an_entity(self):
        modifier = {'Name': 'Random spawn bonus', 'Amount': 0.5, **ident(PARROT)}
        self.put('region/r.0.0.mca', region({0: chunk(mob(HORSE, Attributes=[{'Name': 'generic.followRange', 'Modifiers': [modifier]}]))}))
        report = self.scan(HORSE, PARROT)
        self.assertEqual(1, report['uuids'][HORSE]['copies'])
        self.assertEqual(('reference', 0), (self.one(report, PARROT)['kind'], report['uuids'][PARROT]['copies']))

    def test_damage_makes_a_missing_uuid_unknown_never_absent(self):
        good = region({0: chunk(mob(PARROT))})
        cases = {
            'broken chunk data': ('region/r.0.0.mca', region({0: chunk(mob(PARROT)), 1: struct.pack('>IB', 9, 2) + b'notzlib!'})),
            'cut off chunk': ('region/r.0.0.mca', region({0: chunk(mob(PARROT)), 1: zlib.compress(bytes(9))[:4]})),
            'unknown compression': ('region/r.0.0.mca', region({0: chunk(mob(PARROT)), 1: struct.pack('>IB', 2, 9) + b'x'})),
            'chunk outside the file': ('region/r.0.0.mca', good[:4] + struct.pack('>I', 900 << 8 | 1) + good[8:]),
            'cut off header': ('region/r.1.0.mca', bytes(100)),
            'player file': (f'playerdata/{HOST}.dat', gzip.compress(nbt(ident(HOST)))[:-12]),
            'mod data': ('data/own.dat', b'not nbt'),
        }
        for name, (path, data) in cases.items():
            with self.subTest(name):
                self.put('region/r.0.0.mca', good)
                target = self.put(path, data)
                report = self.scan(HORSE, PARROT, code=3)
                self.assertEqual('unknown', report['uuids'][HORSE]['result'])
                self.assertEqual('found', report['uuids'][PARROT]['result'])
                self.assertEqual([path], [problem['file'] for problem in report['problems']])
                target.unlink()

    def test_empty_region_file_is_fine(self):
        self.put('region/r.0.0.mca', b'')
        self.assertTrue(self.scan(HORSE)['complete'])

    def test_a_save_in_use_is_incomplete(self):
        path = self.put('region/r.0.0.mca', region({0: chunk()}))
        real = save_scan.Scan.search

        def game_writes(scan, root, file, storage, **where):
            if storage == 'region':
                os.utime(path, ns=(1, 1))
                self.put('region/r.5.5.mca', region({0: chunk(mob(HORSE))}))
            return real(scan, root, file, storage, **where)

        with patch.object(save_scan.Scan, 'search', game_writes):
            report = self.scan(HORSE, code=3)
        self.assertEqual('unknown', report['uuids'][HORSE]['result'])
        self.assertEqual({'region/r.0.0.mca', 'region/r.5.5.mca'}, {problem['file'] for problem in report['problems']})

    def test_nothing_in_the_save_changes(self):
        self.put('region/r.0.0.mca', region({0: chunk(mob(HORSE))}))
        state = lambda: {path: (path.stat().st_mtime_ns, path.read_bytes()) for path in self.save.rglob('*') if path.is_file()}
        before = state()
        self.scan(HORSE)
        self.assertEqual(before, state())

    def test_wrong_use_is_refused(self):
        for arguments in ([str(self.save), '--uuid', 'horse'], [str(self.save.parent), '--uuid', HORSE], [str(self.save)]):
            with self.subTest(arguments), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                save_scan.main(arguments)
            self.assertEqual(2, caught.exception.code)

    def test_plain_output_in_isolated_mode(self):
        self.put('region/r.0.0.mca', region({0: chunk(mob(HORSE))}))
        run = subprocess.run([sys.executable, '-I', save_scan.__file__, str(self.save), '--uuid', HORSE.upper()],
                             capture_output=True, text=True)
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertIn(HORSE + ': found, copies 1', run.stdout)
        self.assertIn('coverage: complete', run.stdout)


if __name__ == '__main__':
    unittest.main()
