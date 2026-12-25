"""Finds game members a release jar uses that only the development setup opens.

RetroFuturaGradle applies the access transformers of the mods in the development setup to the game's classes and lists
them in build/rfg/dependency_at.cfg. A member they open compiles and passes unit tests, but a player's game without
those mods keeps it closed and stops with IllegalAccessError when the line runs. This tool only reads.
"""
import argparse
import os
import pathlib
import re
import struct
import sys
import zipfile


LEVELS = {'private': 0, 'default': 1, 'protected': 2, 'public': 3}
MIXIN = 'Lorg/spongepowered/asm/mixin/Mixin;'


def rules(text):
    """Access transformer lines as {(class, member, descriptor): (level, final removed, file that asks for it)}.

    The member is '' for the class itself, '*' for all fields and '*()' for all methods. Fields have no descriptor.
    """
    found, source = {}, 'unknown'
    for line in text.splitlines():
        merged = re.match(r'#\s*RFG-Merged:\s*(.+)', line)
        if merged:
            source = merged.group(1).strip()
        parts = line.split('#')[0].split()
        if len(parts) < 2:
            continue
        level, _, final = parts[0].partition('-')
        level = LEVELS.get(level.partition('+')[0])
        if level is None:
            raise ValueError('not an access transformer line: ' + line)
        member = ''.join(parts[2:])
        name, bracket, rest = member.partition('(')
        if name == '*':
            key = (parts[1].replace('.', '/'), '*()' if bracket else '*', '')
        else:
            key = (parts[1].replace('.', '/'), name, bracket + rest)
        old = found.get(key, (-1, False, source))
        gains = level > old[0] or (final == 'f' and not old[1])
        found[key] = (max(level, old[0]), old[1] or final == 'f', source if gains else old[2])
    return found


def beyond(wanted, given):
    """The rules in wanted that grant more than given does."""
    left = {}
    for key, rule in wanted.items():
        owner, member, descriptor = key
        level, final = -1, False
        for other in (key,) if member in ('', '*', '*()') else (key, (owner, '*()' if descriptor else '*', '')):
            if other in given:
                level, final = max(level, given[other][0]), final or given[other][1]
        if rule[0] > level or (rule[1] and not final):
            left[key] = rule
    return left


def read_class(data):
    """What one class file declares and uses."""
    if data[:4] != b'\xca\xfe\xba\xbe':
        raise ValueError('not a class file')
    count, pos, pool, index = struct.unpack_from('>H', data, 8)[0], 10, {}, 1
    sizes = {3: 4, 4: 4, 5: 8, 6: 8, 7: 2, 8: 2, 9: 4, 10: 4, 11: 4, 12: 4, 15: 3, 16: 2, 17: 4, 18: 4, 19: 2, 20: 2}
    while index < count:
        tag = data[pos]
        pos += 1
        if tag == 1:
            length = struct.unpack_from('>H', data, pos)[0]
            pool[index] = (1, data[pos + 2:pos + 2 + length].decode('utf-8', 'replace'))
            pos += 2 + length
        else:
            size = sizes[tag]
            if tag in (7, 9, 10, 11, 12):
                pool[index] = (tag,) + struct.unpack_from('>' + 'H' * (size // 2), data, pos)
            pos += size
        index += 2 if tag in (5, 6) else 1

    def name(i):
        return pool[pool[i][1]][1] if i else ''

    own, parent = (name(i) for i in struct.unpack_from('>HH', data, pos + 2))
    pos += 8 + 2 * struct.unpack_from('>H', data, pos + 6)[0]
    declared = []
    for method in (False, True):
        members = struct.unpack_from('>H', data, pos)[0]
        pos += 2
        for _ in range(members):
            title, kind = struct.unpack_from('>HH', data, pos + 2)
            declared.append((pool[title][1], pool[kind][1] if method else ''))
            attributes = struct.unpack_from('>H', data, pos + 6)[0]
            pos += 8
            for _ in range(attributes):
                pos += 6 + struct.unpack_from('>I', data, pos + 2)[0]
    refs = set()
    for entry in pool.values():
        if entry[0] in (9, 10, 11):
            title = pool[entry[2]]
            refs.add((name(entry[1]), pool[title[1]][1], '' if entry[0] == 9 else pool[title[2]][1]))
    used = {re.sub(r'^\[+L(.+);$', r'\1', pool[e[1]][1]) for e in pool.values() if e[0] == 7}
    return dict(own=own, parent=parent, declared=set(declared), refs=refs, used=used, mixin=(1, MIXIN) in pool.values())


def own_rules(jar):
    """Rules the jar ships itself, named by FMLAT in its manifest. They also work in a player's game."""
    try:
        manifest = jar.read('META-INF/MANIFEST.MF').decode('utf-8', 'replace').replace('\r\n', '\n').replace('\n ', '')
    except KeyError:
        return {}
    text = []
    for names in re.findall(r'^FMLAT:\s*(.+)$', manifest, re.M):
        for name in names.split():
            try:
                text.append(jar.read('META-INF/' + name).decode('utf-8', 'replace'))
            except KeyError:
                print('  note: the manifest names %s, but the jar does not hold it' % name)
    return rules('\n'.join(text))


def check(path, widened):
    """Prints the findings of one jar and returns how many there are."""
    with zipfile.ZipFile(path) as jar:
        left = beyond(widened, own_rules(jar))
        classes = [read_class(jar.read(n)) for n in jar.namelist() if n.endswith('.class')]
    if not classes:
        raise ValueError('%s holds no class file; name the release jar' % path.name)
    game = {r[1] for c in classes for r in c['refs'] if r[0].startswith('net/minecraft/') and r[1] != '<init>'}
    packaged = any(re.match('func_|field_', n) for c in classes for n in [r[1] for r in c['refs']] + [d[0] for d in c['declared']])
    if path.name.endswith('-dev.jar') or (game and not packaged):
        raise ValueError('%s uses development names; name the release jar, not the -dev jar' % path.name)
    declared = {c['own']: c['declared'] for c in classes}
    parent = {c['own']: c['parent'] for c in classes}
    members, hits, hand = {}, {}, {}
    for (owner, member, descriptor), rule in left.items():
        if member not in ('', '*', '*()', '<init>'):
            members.setdefault((member, descriptor), []).append((owner, rule[2]))
    for c in classes:
        for owner, member, descriptor in c['refs']:
            if (member, descriptor) in declared.get(owner, ()):
                continue  # declared by the jar's own class, such as a @Shadow member of a mixin
            if (owner, member, descriptor) in left:
                hits.setdefault((owner, member + descriptor, left[owner, member, descriptor][2]), set()).add(c['own'])
            elif member != '<init>':
                for real, source in members.get((member, descriptor), ()):
                    hits.setdefault((real, member + descriptor, source), set()).add('%s (through %s)' % (c['own'], owner))
            while owner in parent:
                owner = parent[owner]  # the first class outside the jar
            wide = left.get((owner, '*()' if descriptor else '*', ''))
            if wide:
                hand.setdefault((owner, member + descriptor, 'one rule for all, from ' + wide[2]), set()).add(c['own'])
        for name in c['used']:
            if (name, '', '') in left:
                hits.setdefault((name, '(the class)', left[name, '', ''][2]), set()).add(c['own'])
        for member, descriptor in () if c['mixin'] else c['declared']:
            for real, source in members.get((member, descriptor), ()) if descriptor else ():
                hand.setdefault((real, member + descriptor, 'overridden; opened by ' + source), set()).add(c['own'])
        owner = c['own']
        while owner in parent:
            owner = parent[owner]
        wide = None if c['mixin'] else left.get((owner, '*()', ''))
        for member, descriptor in c['declared'] if wide else ():
            if descriptor and member.startswith('func_'):
                hand.setdefault((owner, member + descriptor, 'overridden; one rule for all, from ' + wide[2]), set()).add(c['own'])
    print('%s: %d classes, %d findings, %d to read by hand' % (path.name, len(classes), len(hits), len(hand)))
    for title, rows in (('opened by ', hits), ('BY HAND: ', hand)):
        for (owner, member, source), users in sorted(rows.items()):
            print('  %s %s - %s%s - in %s' % (owner, member, title, source, ', '.join(sorted(users))))
    return len(hits) + len(hand)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('jar', nargs='+', type=pathlib.Path, help='a release jar (not the -dev jar)')
    parser.add_argument('--project', required=True, type=pathlib.Path, help='the mod repository, after a build')
    parser.add_argument('--forge-at', type=pathlib.Path, help="Forge's own forge_at.cfg; found in the Gradle cache when left out")
    a = parser.parse_args(argv)
    merged = a.project / 'build' / 'rfg' / 'dependency_at.cfg'
    if not merged.is_file():
        print('REFUSED: %s is missing. Build the project first. Without this file nothing was checked.' % merged)
        return 2
    forge = [a.forge_at] if a.forge_at else sorted(pathlib.Path(os.environ.get('GRADLE_USER_HOME') or pathlib.Path.home() / '.gradle').glob(
        'caches/minecraft/net/minecraftforge/forge/1.12.2-*/unpacked/src/main/resources/forge_at.cfg'))
    if not forge or not all(f.is_file() for f in forge):
        print("REFUSED: Forge's forge_at.cfg was not found. Name it with --forge-at.")
        return 2
    try:
        base = rules(forge[-1].read_text(encoding='utf-8', errors='replace'))
        widened = beyond(rules(merged.read_text(encoding='utf-8', errors='replace')), base)
        print('%d rules of other mods, beyond %s' % (len(widened), forge[-1]))
        findings = sum([check(jar, widened) for jar in a.jar])
    except Exception as error:  # any failure means that nothing is established
        print('REFUSED: %s: %s' % (type(error).__name__, error))
        return 2
    return 1 if findings else 0


if __name__ == '__main__':
    sys.exit(main())
