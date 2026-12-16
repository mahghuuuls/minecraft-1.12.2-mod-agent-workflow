import ast
import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
import manager


def artifact(name='a', target='client/mods/a.jar'):
    return dict(id=name, source='fixture', sha256=hashlib.sha256(name.encode()).hexdigest(),
                targets=[target], locations=['local/' + name + '.jar'], via=['feature'])


def request(*items):
    return dict(schema=1, minecraft='1.12.2', purpose='minimal-cleanroom', loader='cleanroom',
                inputs=list(items or [artifact()]))


class Plans(unittest.TestCase):
    def setUp(self):
        context = tempfile.TemporaryDirectory()
        self.addCleanup(context.cleanup)
        self.base = Path(context.name).resolve()
        self.src = self.base / 'approved'
        self.src.mkdir()
        (self.src / 'a.jar').write_bytes(b'a')
        self.file = self.base / 'request.json'

    def invoke(self, req, *args, expected=0):
        self.file.write_text(req if isinstance(req, str) else json.dumps(req), encoding='utf8')
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = manager.main(['plan', '--request', str(self.file), '--root', 'local=' + str(self.src), *args])
        self.summary = stderr.getvalue()
        self.assertEqual(expected, code, self.summary)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result['exitCode'], code)
        return result

    def test_all_problems(self):
        result = self.invoke(request(artifact(), dict(artifact('b', 'client/mods/A.jar'), via=['other']),
                                     artifact('c', 'server/mods/c.jar')), expected=4)
        self.assertEqual([4, 4, 2, 2], [p['code'] for p in result['findings']])
        self.assertEqual([['feature','a'],['other','b'],['other','b'],['feature','c']],
                         [p['chain'] for p in result['findings']])
        for name in ['feature -> a','other -> b']:
            self.assertIn(name+' | duplicate',self.summary)
        self.assertEqual('local/a.jar', result['inputs'][0]['hit'])
        self.assertEqual(dict(knownBytes=1, unknownFiles=2), result['estimates']['game'])

    def test_local_alias_estimates(self):
        item = artifact()
        item['targets'].append('server/mods/alias.jar')
        estimates = self.invoke(request(item))['estimates']
        self.assertEqual([0, 1, 2], [estimates[k]['knownBytes'] for k in ('cache','view','game')])

    def test_directory_does_not_hide_missing_or_conflicting_inputs(self):
        (self.src/'b.jar').mkdir()
        result = self.invoke(request(artifact(), artifact('b'), artifact('c','server/mods/c.jar')), expected=5)
        self.assertEqual([4,4,5,2], [f['code'] for f in result['findings']])

    def test_known_sizes_and_directory_order(self):
        a = dict(artifact(), locations=[], bytes=7)
        b = dict(a, id='b',targets=['server/mods/a.jar'])
        del b['bytes']
        for items in [(a,b),(b,a)]:
            e = self.invoke(request(*items), expected=2)['estimates']
            self.assertEqual([7,7,14],[e[k]['knownBytes'] for k in ('cache','view','game')])
        (self.src/'other.jar').write_bytes(b'a')
        req = request(dict(artifact(),locations=['local/a.jar','local/other.jar']))
        first = self.invoke(req)
        (self.src/'a.jar').unlink()
        (self.src/'a.jar').write_bytes(b'a')
        self.assertEqual(first, self.invoke(req))

    def test_wrong_digest_and_fallback(self):
        item = artifact()
        item['locations'] = ['local/0/a.jar']
        (self.src/'0').mkdir()
        (self.src/'0/a.jar').write_bytes(b'b')
        self.invoke(request(item), expected=5)
        item['locations'].append('local/a.jar')
        first = self.invoke(request(item))
        item['locations'].reverse()
        self.assertEqual(first['inputs'], self.invoke(request(item))['inputs'])
        item['bytes'] = 3
        self.invoke(request(item), expected=5)

    def test_purposes(self):
        for purpose in ('minimal-cleanroom','integration','minimal-forge'):
            self.invoke(dict(request(), purpose=purpose, loader='forge' if 'forge' in purpose else 'cleanroom'))
        req = dict(request(), purpose='pack', pack='exact')
        self.invoke(req, expected=3)
        self.invoke(req, '--root', 'pack=' + str(self.base/'absent'), expected=3)
        self.invoke(req, '--root', 'pack=' + str(self.base), expected=4)
        pack = self.base/'pack'
        pack.mkdir()
        self.invoke(req, '--root', 'pack=' + str(pack), expected=4)
        req['inputs'][0]['locations'] = ['pack/a.jar']
        self.invoke(req, '--root', 'pack=' + str(pack), expected=2)
        (pack/'a.jar').write_bytes(b'a')
        req['inputs'][0]['locations'] = ['pack/a.jar']
        self.invoke(req, '--root', 'pack=' + str(pack))
        self.invoke(dict(req, inputs=[dict(artifact(), locations=['pack/a.jar'])]), '--root',
                    'pack=' + str(self.base/'absent'), expected=3)

    def test_invalid(self):
        self.invoke('{"schema":1,' + json.dumps(request())[1:], expected=4)
        for req in ['{', '{"schema":1,"schema":1}', dict(request(), schema=True),
                    dict(request(), minecraft='1.12'), dict(request(), purpose='minimal-forge'),
                    dict(request(), authorize=True)]:
            self.invoke(req, expected=4)
        for key, value in [('bytes', True), ('source','https://private'), ('targets',['wrong/x']),
                           ('sha256','a'), ('locations',['local/../x']), ('locations',['local/C:/x']),
                           ('targets',['client/mods/NUL.jar']), ('targets',['client/mods/b.'])]:
            self.invoke(request(dict(artifact(), **{key:value})), expected=4)

    def test_verified_size_wins(self):
        a = artifact()
        b = dict(a, id='b', locations=[], bytes=7, targets=['server/mods/a.jar'])
        for items in [(a,b),(b,a)]:
            r = self.invoke(request(*items), expected=5)
            self.assertEqual([1,1], [i['bytes'] for i in r['inputs']])
            self.assertEqual(2,r['estimates']['game']['knownBytes'])
            self.assertIn('declared size',r['findings'][0]['reason'])

    def test_pure_imports(self):
        allowed = {'hashlib','json','re','collections','graphlib','itertools','model','solver','inspection'}
        for name in ('model','solver','inspection','preview'):
            file = TOOL/(name+'.py')
            if not file.exists():
                continue
            for node in ast.walk(ast.parse(file.read_text(encoding='utf8'))):
                if isinstance(node, ast.Import):
                    self.assertFalse({alias.name for alias in node.names} - allowed)
                if isinstance(node, ast.ImportFrom):
                    self.assertIn(node.module,allowed)

    def test_cli_no_side_effects(self):
        code = """
import sys, os, runpy
original=os.environ.__class__.__getitem__
def forbidden(self, key):
    if key.upper() in ('LANGUAGE','LANG','LC_ALL','LC_MESSAGES','NO_COLOR','FORCE_COLOR','TERM','PYTHON_COLORS','COLUMNS','LINES'):
        return original(self,key)
    raise AssertionError("environment lookup " + key)
os.environ.__class__.__getitem__=forbidden
def guard(event, args):
    if event == 'open' and isinstance(args[0],str) and not (
        args[0].startswith((sys.base_prefix,os.path.dirname(sys.argv[0]))) or
        args[0] in (sys.argv[3],os.path.join(os.getcwd(),'approved','a.jar'),os.path.join(os.getcwd(),'approved','missing.jar'))):
        raise AssertionError(args[0])
    if event=='os.listdir' and str(args[0]).startswith((sys.base_prefix, os.path.dirname(sys.argv[0]))):
        return  # import machinery enumerates the standard library and tool directories
    if event in ('os.scandir','os.listdir','os.mkdir','os.remove','os.rename','os.system',
                 'subprocess.Popen','socket.__new__','socket.connect','socket.getaddrinfo','winreg.OpenKey'):
        raise AssertionError(event)
    if event=='open' and args[2] & (os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_TRUNC):
        raise AssertionError('write')
sys.argv=sys.argv[1:]
sys.addaudithook(guard)
runpy.run_path(sys.argv[0],run_name='__main__')
"""
        def snapshot():
            return {p.relative_to(self.base):p.read_bytes() if p.is_file() else None for p in self.base.rglob('*')}
        pack = dict(request(dict(artifact(), locations=['pack/a.jar'])), purpose='pack', pack='exact')
        for req, status in [(request(),0), (request(artifact('missing')),2), (pack,3)]:
            self.file.write_text(json.dumps(req))
            before = snapshot()
            proc = subprocess.run([sys.executable,'-I','-B','-c',code,str(TOOL/'manager.py'),'plan',
                                   '--request',str(self.file),'--root','local='+str(self.src)],
                                  cwd=self.base,capture_output=True,text=True)
            self.assertEqual(proc.returncode,status,proc.stderr)
            self.assertEqual(json.loads(proc.stdout)['exitCode'],status)
            self.assertEqual(snapshot(),before)
