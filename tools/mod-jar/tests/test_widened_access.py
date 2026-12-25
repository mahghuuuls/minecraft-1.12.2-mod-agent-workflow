"""Tests for widened_access.py with small class files made here."""
import contextlib
import io
import pathlib
import struct
import sys
import tempfile
import unittest
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import widened_access as tool

FORGE = '''public net.minecraft.world.World field_1_a # opened by Forge
private-f net.minecraft.world.World field_4_d # stays private
protected net.minecraft.world.World field_5_e
public net.minecraft.world.World field_6_f # stays final
public net.minecraft.world.biome.Biome *() # all methods
'''
MERGED = '''# RFG-Merged: othermod.jar/other_at.cfg
public net.minecraft.world.World field_1_a
public net.minecraft.world.World field_2_b # closed in a player's game
protected net.minecraft.entity.Entity func_3_c(ILjava/lang/String;)V
public net.minecraft.block.Block$Hidden
public net.minecraft.item.Item <init>(I)V
# RFG-Merged: widemod.jar/wide_at.cfg
public net.minecraft.util.Wide *
public net.minecraft.world.World field_4_d
public net.minecraft.world.World field_5_e
public-f net.minecraft.world.World field_6_f
public net.minecraft.world.biome.Biome func_7_g()V
public net.minecraft.world.biome.Biome *
'''


def class_file(name, refs=(), fields=(), uses=(), methods=(), parent='java/lang/Object', texts=()):
    pool, index = [], {}

    def add(key, data):
        if key not in index:
            pool.append(data)
            index[key] = len(pool) + sum(1 for d in pool[:-1] if d[0] in (5, 6))
        return index[key]

    utf = lambda s: add(('u', s), b'\x01' + struct.pack('>H', len(s.encode())) + s.encode())
    cls = lambda s: add(('c', s), b'\x07' + struct.pack('>H', utf(s)))
    add('long', b'\x05' + bytes(8))
    own, parent = cls(name), cls(parent)
    for owner, member in refs:
        title, bracket, rest = member.partition('(')
        nat = add(('n', member), b'\x0c' + struct.pack('>HH', utf(title), utf(bracket + rest or 'I')))
        add(('r', owner, member), (b'\x0a' if bracket else b'\x09') + struct.pack('>HH', cls(owner), nat))
    for text in texts:
        utf(text)
    for used in uses:
        cls(used)
    extra = struct.pack('>HI', utf('Extra'), 3) + b'abc'
    body = b''.join(struct.pack('>HHHH', 2, utf(f), utf('I'), 1) + extra for f in fields)
    split = [(m.partition('(')[0], m[m.index('('):]) for m in methods]
    code = b''.join(struct.pack('>HHHH', 1, utf(m), utf(d), 1) + extra for m, d in split)
    count = len(pool) + sum(1 for d in pool if d[0] in (5, 6)) + 1
    return (b'\xca\xfe\xba\xbe' + struct.pack('>HHH', 0, 52, count) + b''.join(pool) + struct.pack('>HHHH', 33, own, parent, 0)
            + struct.pack('>H', len(fields)) + body + struct.pack('>H', len(methods)) + code + struct.pack('>H', 0))


class WidenedAccessTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = pathlib.Path(self.folder.name)
        (self.root / 'build/rfg').mkdir(parents=True)
        (self.root / 'build/rfg/dependency_at.cfg').write_text(MERGED, encoding='utf-8')
        (self.root / 'forge_at.cfg').write_text(FORGE, encoding='utf-8')

    def run_tool(self, *classes, extra=None, manifest='Manifest-Version: 1.0\r\n'):
        jar = self.root / 'mod.jar'
        with zipfile.ZipFile(jar, 'w') as z:
            z.writestr('META-INF/MANIFEST.MF', manifest)
            for i, data in enumerate(classes):
                z.writestr('a/C%d.class' % i, data)
            for name, text in (extra or {}).items():
                z.writestr(name, text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = tool.main([str(jar), '--project', str(self.root), '--forge-at', str(self.root / 'forge_at.cfg')])
        return code, out.getvalue()

    def test_reports_a_member_only_another_mod_opens(self):
        code, out = self.run_tool(class_file('a/C', [('net/minecraft/world/World', 'field_2_b')]))
        self.assertEqual(1, code)
        self.assertIn('net/minecraft/world/World field_2_b - opened by othermod.jar/other_at.cfg - in a/C', out)

    def test_reports_it_through_a_subclass(self):
        code, _ = self.run_tool(class_file('a/C', [('a/MyWorld', 'field_2_b')]), class_file('a/MyWorld'))
        self.assertEqual(1, code)

    def finds(self, *refs, **more):
        return self.run_tool(class_file('a/C', refs, **more))[0]

    def test_method_constructor_and_class(self):
        self.assertEqual(1, self.finds(('net/minecraft/entity/Entity', 'func_3_c(ILjava/lang/String;)V')))
        self.assertEqual(1, self.finds(('net/minecraft/item/Item', '<init>(I)V')))
        self.assertEqual(0, self.finds(('net/minecraft/item/Item', '<init>()V'), ('java/lang/Object', '<init>()V')))
        self.assertEqual(1, self.finds(uses=['net/minecraft/block/Block$Hidden']))
        self.assertEqual(1, self.finds(uses=['[[Lnet/minecraft/block/Block$Hidden;']))

    def test_forge_rule_that_grants_less_does_not_hide_it(self):
        for field in ('field_4_d', 'field_5_e', 'field_6_f'):
            self.assertEqual(1, self.finds(('net/minecraft/world/World', field)), field)

    def test_constructor_opened_by_the_jar_hides_only_that_one(self):
        own = dict(extra={'META-INF/my_at.cfg': 'public net.minecraft.item.Item <init>()V\n'}, manifest='FMLAT: my_at.cfg\r\n')
        self.assertEqual(1, self.run_tool(class_file('a/C', [('net/minecraft/item/Item', '<init>(I)V')]), **own)[0])

    def test_override_is_read_by_hand_but_not_in_a_mixin(self):
        method = ['func_3_c(ILjava/lang/String;)V']
        code, out = self.run_tool(class_file('a/C', methods=method, parent='net/minecraft/entity/Entity'))
        self.assertEqual(1, code)
        self.assertIn('BY HAND: overridden', out)
        self.assertEqual(0, self.finds(methods=method, texts=[tool.MIXIN]))

    def test_quiet_when_forge_or_the_jar_itself_opens_it(self):
        self.assertEqual(0, self.run_tool(class_file('a/C', [('net/minecraft/world/World', 'field_1_a')]))[0])
        code, _ = self.run_tool(class_file('a/C', [('net/minecraft/world/World', 'field_2_b')]),
                                extra={'META-INF/my_at.cfg': 'public net.minecraft.world.World field_2_b\n'},
                                manifest='Manifest-Version: 1.0\r\nFMLAT: my_a\r\n t.cfg\r\n')
        self.assertEqual(0, code)

    def test_quiet_for_a_shadow_member(self):
        self.assertEqual(0, self.run_tool(class_file('a/Mixin', [('a/Mixin', 'field_2_b')], fields=['field_2_b']))[0])

    def test_rule_for_all_members(self):
        code, out = self.run_tool(class_file('a/C', [('a/MyWide', 'field_9_z')]), class_file('a/MyWide', parent='net/minecraft/util/Wide'))
        self.assertEqual(1, code)
        self.assertIn('BY HAND: one rule for all', out)
        self.assertEqual(0, self.finds(('net/minecraft/util/Wide', 'func_9_z()V')))
        self.assertEqual(0, self.finds(('net/minecraft/world/biome/Biome', 'func_7_g()V')))
        self.assertEqual(1, self.finds(('net/minecraft/world/biome/Biome', 'field_8_h')))

    def test_rule_for_all_fields_does_not_hide_one_for_all_methods(self):
        (self.root / 'forge_at.cfg').write_text('public net.minecraft.util.Wide *\n', encoding='utf-8')
        (self.root / 'build/rfg/dependency_at.cfg').write_text('public net.minecraft.util.Wide *()\n', encoding='utf-8')
        self.assertEqual(1, self.finds(('net/minecraft/util/Wide', 'func_9_z()V')))
        self.assertEqual(1, self.finds(methods=['func_9_z()V'], parent='net/minecraft/util/Wide'))
        self.assertEqual(0, self.finds(('net/minecraft/util/Wide', 'field_9_z')))

    def test_refuses_a_damaged_entry(self):
        jar = self.root / 'mod.jar'
        with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('a/C.class', class_file('a/C') * 20)
        data = bytearray(jar.read_bytes())
        data[45:60] = b'\xff' * 15
        jar.write_bytes(data)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(2, tool.main([str(jar), '--project', str(self.root), '--forge-at', str(self.root / 'forge_at.cfg')]))

    def test_refuses_the_wrong_jar(self):
        self.assertEqual(2, self.run_tool()[0])
        self.assertEqual(2, self.finds(('net/minecraft/world/World', 'findingSpawnPoint')))

    def test_refuses_without_the_merged_file_or_with_a_broken_class(self):
        self.assertEqual(2, self.run_tool(b'nonsense')[0])
        (self.root / 'build/rfg/dependency_at.cfg').unlink()
        self.assertEqual(2, self.run_tool(class_file('a/C'))[0])


if __name__ == '__main__':
    unittest.main()
