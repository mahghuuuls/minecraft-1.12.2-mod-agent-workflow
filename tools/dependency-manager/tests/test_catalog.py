import ast
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
import catalog_report
from local import read


def dependencies(sources, start):
    pending = [start]
    found = set()
    while pending:
        name = pending.pop()
        if name in found:
            continue
        found.add(name)
        if name in sources:
            for node in ast.walk(ast.parse(sources[name])):
                if isinstance(node, ast.Import):
                    pending.extend(alias.name.split('.')[0] for alias in node.names)
                if isinstance(node, ast.ImportFrom):
                    pending.append((node.module or '').split('.')[0])
    return found


# Run a new interpreter for each audit hook. Avoid installing hooks in the test runner.
GUARD = """
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import argparse, encodings.utf_8_sig
argparse.ArgumentParser()
def forbidden(*args):
    raise AssertionError('unexpected access')
def audit(event, args):
    if event == 'open':
        path, mode, flags = args
        if flags & (os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC):
            forbidden()
        source = Path(path).resolve()
        if source.is_relative_to(sys.base_prefix) and source.suffix in ('.py', '.pyc', '.pyd'):
            return
        if source not in allowed:
            raise AssertionError('unexpected read ' + str(path))
    if event == 'os.listdir' and (args[0] == str(Path.cwd()) or str(args[0]).startswith(sys.base_prefix)):
        return
    if event.startswith(('socket.', 'subprocess.', 'os.', 'winreg.', 'ctypes.')):
        forbidden()
from importlib.util import cache_from_source
modules = set(Path.cwd().glob('*.py'))
allowed = {Path('input.json').resolve(), *modules, *(Path(cache_from_source(str(p))) for p in modules)}
allowed.add(Path("catalog_data/projects.json").resolve())
allowed.add(Path("recipes.json").resolve())
if '--recording' in sys.argv:
    allowed.update({Path("access.json").resolve(), Path("responses.json").resolve()})
sys.addaudithook(audit)
original = type(os.environ).__getitem__
def safe_lookup(self, key):
    if key not in ('LANGUAGE','LC_ALL','LC_MESSAGES','LANG','COLUMNS','LINES','TERM','NO_COLOR','FORCE_COLOR','PYTHON_COLORS'):
        raise AssertionError('unexpected environment lookup ' + key)
    return original(self, key)
type(os.environ).__getitem__ = safe_lookup
import catalog_cli
sys.exit(catalog_cli.main(sys.argv[1:]))
"""


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.example = read(TOOL / "examples" / "catalog.json")
        self.document = read(TOOL / "catalog_data" / "projects.json")

    def test_prior_is_never_fresh(self):
        original = copy.deepcopy(self.example)
        report = catalog_report.check(self.example, self.document)
        self.assertEqual(original, self.example)
        self.assertEqual((report["count"], report["fresh"], report["exitCode"]), (2, 0, 2))
        first, second = report["entries"]
        self.assertEqual(first["evidence"], original["state"]["toolkit"])
        self.assertEqual(first["selection"], "keep-pin")
        evidence = first["evidence"]
        dates = [evidence["installedAt"], evidence["observedAt"],
                 evidence["previous"]["published"], evidence["previous"]["checked"]]
        self.assertEqual(dates, sorted(set(dates)))
        for key in ("installedAt", "observedAt"):
            with self.assertRaises(ValueError):
                catalog_report.validate_state({**evidence, key: "not-a-date"}, {"sources":{}})
        self.assertEqual(second["sourceStatus"], "unavailable")
        self.assertEqual(second["freshness"], "stale")
        self.assertEqual(second["evidence"]["previous"]["version"], "1.4.3")
        self.assertEqual(report["actor"], "fixture")
        del self.example["state"]
        self.assertEqual(catalog_report.check(self.example, self.document)["entries"][0]["freshness"], "unknown")

    def test_contract(self):
        for bad in (dict(schema=True), dict(schema=2), dict(minecraft="unsupported"),
                    dict(roots=[]), dict(state=[]), dict(stage="install"),
                    dict(actor="private/path"), dict(state={"toolkit":{"pin":False}}),
                    dict(state={"toolkit":{"previous":{}}}), dict(online=True)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                catalog_report.check({**self.example, **bad}, self.document)

    def test_read_only_command(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder).resolve()
            shutil.copytree(TOOL / "catalog_data", base / "catalog_data")
            for name in ("model", "local", "catalog_report", "catalog_identity", "catalog_cli",
                         "catalog_scope", "catalog_compare", "solver", "inspection"):
                shutil.copyfile(TOOL / (name+".py"), base / (name+".py"))
            command = [sys.executable, "-I", "-B", "-c", GUARD, "check", "--offline",
                       "--request", "input.json"]
            def invoke(payload, expected):
                (base/"input.json").write_text(payload, encoding="utf8")
                before = {p:p.read_bytes() for p in base.rglob("*") if p.is_file()}
                result = subprocess.run(command, cwd=base, capture_output=True, text=True,
                                        timeout=10)
                self.assertEqual(expected, result.returncode, result.stderr)
                self.assertEqual(json.loads(result.stdout)["exitCode"], expected)
                self.assertEqual(before, {p:p.read_bytes() for p in base.rglob("*") if p.is_file()})
                return result.stdout, result.stderr
            fixture = json.dumps(self.example)
            audit = subprocess.run(command[:5] + ["audit", "--offline"], cwd=base,
                                   capture_output=True, text=True, timeout=10)
            self.assertEqual(audit.returncode, 2, audit.stderr)
            self.assertEqual(json.loads(audit.stdout)["count"], 25)
            shutil.copyfile(TOOL / "recipes.json", base / "recipes.json")
            (base/"current.json").write_text('{"pin":"untouched"}', encoding="utf8")
            setup = invoke((TOOL/"examples"/"catalog-setup.json").read_text(encoding="utf8"), 2)
            self.assertEqual(json.loads(setup[0])["loaders"][0]["key"], "cleanroom")
            output = invoke(fixture, 2)
            self.assertEqual(output, invoke(fixture, 2))
            self.assertNotIn("fixture", output[1])
            self.assertIn("2 with prior evidence. 1 source failure.", output[1])
            del self.example["state"]["gnetum"]["failure"]
            del self.example["state"]["gnetum"]["failedAt"]
            self.assertIn("0 source failures", invoke(json.dumps(self.example), 2)[1])
            for bad in ('{"schema":1,' + fixture[1:], '{"privateSECRET":true}', '[', 'NaN'):
                error = invoke(bad, 4)
                self.assertNotIn("privateSECRET", str(error))
                if bad.startswith('{"schema"'):
                    self.assertIn("duplicate", error[1])
            competing = dict(key="alternative", name="Private", role="fixture", provides=["jei"],
                             sources={}, side="unknown", loader="unknown", artifact="review",
                             channel="stable")
            conflict = dict(self.example, additions=[competing], state={},
                            roots=[dict(key="alias:jei", reason="fixture")])
            failure = invoke(json.dumps(conflict), 4)
            self.assertIn("competing providers", failure[1])
            self.assertNotIn("Private", str(failure))
            module = base / "catalog_cli.py"
            source = module.read_text(encoding="utf8")
            module.write_text("import os\nos.getenv('CATALOG_TEST_SECRET')\n" + source, encoding="utf8")
            control = subprocess.run(command, cwd=base, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(control.returncode, 0)
            self.assertIn('unexpected environment lookup CATALOG_TEST_SECRET', control.stderr)

    def test_import_boundaries(self):
        sources = {p.stem:p.read_text(encoding="utf8") for p in TOOL.glob("*.py")}
        self.assertFalse(any(n.startswith('catalog_') for n in dependencies(sources, 'manager')))
        pure = {'model', 'inspection', 'solver', 'preview'}
        for module in pure:
            self.assertLessEqual(dependencies(sources, module), pure |
                                 {'hashlib', 'json', 're', 'collections', 'graphlib', 'itertools'})
        for module in ('catalog_report', 'catalog_graph'):
            self.assertLessEqual(dependencies(sources, module) - sources.keys(),
                             {'datetime','re','json','hashlib','collections','graphlib'})
        cli = dependencies(sources, 'catalog_cli')
        self.assertIn('catalog_http', cli)
        self.assertFalse({'subprocess','manager','acquisition','store','sources','curseforge'} & cli)
        # Only the explicitly selected public transport may open an HTTP connection.
        detached = dict(sources, catalog_http='')
        self.assertFalse({'socket','http'} & dependencies(detached, 'catalog_cli'))
        detached['catalog_listing'] += '\nimport http.client'
        self.assertIn('http', dependencies(detached, 'catalog_cli'))
        sources['model'] += '\nimport synthetic_edge\n'
        sources['synthetic_edge'] = 'from catalog_report import check\nimport socket'
        self.assertIn('catalog_report', dependencies(sources, 'manager'))
        self.assertIn('socket', dependencies(sources, 'catalog_report'))
        self.assertIn('socket', dependencies(sources, 'solver'))
        self.assertIn('socket', dependencies(sources, 'catalog_graph'))
