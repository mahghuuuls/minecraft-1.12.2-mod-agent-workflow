import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import shutil
import subprocess
from test_catalog import GUARD
import unittest

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
import catalog_cli

from catalog_transport import Recording, Gap
from local import read

TOOLKIT = "mahghuuuls/agent-test-toolkit"
CLEANROOM = "CleanroomMC/Cleanroom"
START = "2026-12-16T00:00:00Z"


def controller(**sources):
    return dict(schema=1, decision="fixture", stage="setup", start=START,
                expires="2026-12-16T01:00:00Z",
                allow=[dict(provider=k, project=v) for k,v in sources.items()])


def page(endpoint, index=1):
    return f"{endpoint}?per_page=100&page={index}"


def github_fixture(repo, tag, key=10):
    base = f"https://api.github.com/repos/{repo}/releases"
    v = tag.removeprefix('v')
    names = ([f"cleanroom-{v}-installer.jar", f"cleanroom-{v}-universal.jar", f"cleanroom-{v}.zip"]
             if repo == CLEANROOM else [f"agenttesttoolkit-{v}.jar"])
    files = [dict(id=key*10+i, url=f"{base}/assets/{key*10+i}", size=100+i,
                  name=name, digest="sha256:"+"1"*64, state="uploaded")
             for i,name in enumerate(names)]
    release = dict(id=key, tag_name=tag, url=f"{base}/{key}", assets_url=f"{base}/{key}/assets",
                   assets=files, draft=False, prerelease=False, published_at="2026-12-01T00:00:00Z")
    return {page(base):[dict(status=200, body=[release], next=None)],
            page(release["assets_url"]):[dict(status=200, body=copy.deepcopy(files), next=None)]}


def command(request, access, tape):
    with tempfile.TemporaryDirectory() as folder:
        args = ["check", "--offline"]
        for flag, value in [("request",request), ("access",access), ("recording",tape)]:
            path = Path(folder)/f"{flag}.json"
            path.write_text(json.dumps(value), encoding="utf8")
            args.extend(["--"+flag, str(path)])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = catalog_cli.main(args)
        if code != 2:
            raise AssertionError(err.getvalue())
        return json.loads(out.getvalue()), err.getvalue()


class GithubTests(unittest.TestCase):
    def setUp(self):
        self.request = dict(schema=1, minecraft="1.12.2", decision="fixture", actor="local",
                            stage="setup", loader="cleanroom", includeAlpha=True,
                            roots=[dict(key="toolkit", reason="tool")])
        self.access = controller(github=TOOLKIT)
        self.tape = github_fixture(TOOLKIT, "v1.13.0")
        self.url, self.assets = self.tape
        self.first = self.tape[self.url][0]

    def result(self):
        report, text = command(self.request, self.access, self.tape)
        self.assertTrue(report["simulation"])
        self.assertEqual(report["fresh"], 0)
        self.assertNotIn("PRIVATE", text + json.dumps(report))
        return report, report["entries"][0]

    def test_later_page_and_exact_routes(self):
        following = self.url[:-1]+"2"
        draft = dict(self.first["body"][0], id=9, draft=True, url=self.url.split("?")[0]+"/9",
                     assets_url=self.url.split("?")[0]+"/9/assets")
        self.tape[following] = [self.first]
        self.tape[self.url] = [dict(status=200, body=[draft], next=following)]
        report, row = self.result()
        self.assertEqual(row["candidate"]["files"][0]["id"], "100")
        self.assertEqual(row["candidate"]["channel"], "stable")
        self.assertEqual(row["excluded"], [dict(release="9", reason="draft")])
        self.assertEqual(row["listings"][0]["attempts"], 3)
        self.assertEqual(report["calls"], [dict(method="GET", url=u, headers={"Accept":"application/json"})
                                          for u in (self.url, following, self.assets)])
        self.assertEqual(report["loaders"][0]["sourceStatus"], "not-authorized")

    def test_future_observation(self):
        self.first["body"][0]["published_at"] = "2027-01-01T00:00:00Z"
        row = self.result()[1]
        self.assertEqual(row["sourceStatus"], "inconsistent-date")
        self.assertNotIn("candidate", row)

    def test_draft_only_retains_reason_without_content(self):
        self.first["body"][0].update(draft=True, body="PRIVATE")
        report, row = self.result()
        self.assertEqual(row["finding"], "unsupported")
        self.assertEqual(row["excluded"], [dict(release="10", reason="draft")])
        self.assertEqual(len(report["calls"]), 1)

    def test_no_partial_candidate(self):
        original = copy.deepcopy(self.tape)
        for following, expected in [(self.url, "invalid-next-page"),
                                    (self.url[:-1]+"2", "missing-response"),
                                    ("https://PRIVATE.invalid", "invalid-next-page")]:
            self.first["next"] = following
            report, row = self.result()
            self.assertEqual(row["sourceStatus"], expected)
            self.assertNotIn("candidate", row)
            self.assertEqual(len(report["calls"]), 3 if expected == "missing-response" else 2)
        self.tape[self.url[:-1]+"2"] = original[self.url]
        self.first["next"] = self.url[:-1]+"2"
        self.assertEqual(self.result()[1]["sourceStatus"], "duplicate-id")
        self.tape = original
        self.tape[self.url][0]["body"][0]["url"] = "https://PRIVATE.invalid"
        self.assertEqual(self.result()[1]["sourceStatus"], "wrong-repository")

    def test_loader_assets_and_channel(self):
        self.access = controller(github=CLEANROOM)
        self.tape = github_fixture(CLEANROOM, "0.7.22-alpha")
        def loader():
            return self.result()[0]["loaders"][0]
        self.assertEqual(loader()["candidate"]["channel"], "alpha")
        self.request["includeAlpha"] = False
        self.assertEqual(loader()["finding"], "channel-review")
        self.request["includeAlpha"] = True
        listing, assets = self.tape.values()
        assets[0]["body"].pop()
        self.assertEqual(loader()["sourceStatus"], "incomplete-assets")
        listing[0]["body"][0]["assets"].pop()
        self.assertEqual(loader()["action"], "review-loader-gap")
        self.assertNotIn("candidate", loader())

    def test_scope_expiry_and_private_sources(self):
        self.access["expires"] = START
        report, row = self.result()
        self.assertEqual((row["sourceStatus"],report["calls"]), ("expired",[]))
        self.access = controller(github=TOOLKIT)
        self.access["expires"] = "2026-12-16T00:00:01Z"
        self.first["elapsedMs"] = 1000
        self.assertEqual(self.result()[1]["sourceStatus"], "expired")
        self.request["additions"] = [dict(key="extra", name="local", role="fixture",
            provides=[], sources={"github":"local/example"}, side="unknown",
            loader="unknown", artifact="review", channel="stable")]
        self.request["roots"] = [dict(key="extra", reason="tool")]
        self.access = controller(github="local/example")
        self.assertFalse(self.result()[0]["calls"])
        with self.assertRaises(ValueError):
            Recording(dict(self.access, decision="other"), {}, self.request)

    def test_retry_and_limits(self):
        self.tape[self.url].insert(0, dict(status=503))
        self.assertEqual(self.result()[1]["listings"][0]["attempts"], 3)
        for events, reason, count in [
                ([dict(status=302, body="PRIVATE")],"redirect-refused",1),
                ([dict(status=500)]*2,"unavailable",2),
                ([dict(status=200, elapsedMs=15001)]*2,"timeout",2),
                ([dict(status=200, body="x"*(2*1024**2))],"response-too-large",1)]:
            self.tape[self.url] = events
            report, row = self.result()
            self.assertEqual((row["sourceStatus"], len(report["calls"])), (reason,count))
            self.assertNotIn("candidate", row)
        self.access["allow"] += controller(github=CLEANROOM)["allow"]
        self.tape[self.url] = [dict(status=429, retryAfter=30)]
        report, row = self.result()
        self.assertEqual(row["listings"][0]["retrySeconds"], 30)
        self.assertEqual(report["loaders"][0]["sourceStatus"], "throttled")
        self.assertEqual(len(report["calls"]), 1)

    def test_page_limit_and_conflicting_assets(self):
        base = self.url.split("?")[0]
        original = self.first["body"][0]
        for i in range(1, 11):
            draft = dict(original, id=i, draft=True, url=f"{base}/{i}",
                         assets_url=f"{base}/{i}/assets")
            self.tape[page(base, i)] = [dict(status=200, body=[draft], next=page(base,i+1))]
        report, row = self.result()
        self.assertEqual(row["sourceStatus"], "page-limit")
        self.assertEqual(len(report["calls"]), 10)
        self.tape[self.url].insert(0, dict(status=503))
        report, row = self.result()
        self.assertEqual(row["sourceStatus"], "page-limit")
        self.assertEqual(len(report["calls"]), 10)
        self.assertEqual(report["calls"][-1]["url"], page(base, 9))
        self.tape = github_fixture(TOOLKIT, "v1.13.0")
        self.tape[self.assets][0]["body"][0]["size"] += 1
        self.assertEqual(self.result()[1]["sourceStatus"], "incomplete-assets")

    def test_provider_stops_before_body_and_other_repositories(self):
        self.access["allow"] += controller(github=CLEANROOM)["allow"]
        for event in (dict(status=403, retryAfter=10), dict(status=429, body="x"*(2*1024**2))):
            self.tape[self.url] = [event]
            report, row = self.result()
            self.assertEqual(row["sourceStatus"], "throttled")
            self.assertEqual(report["loaders"][0]["sourceStatus"], "throttled")
            self.assertEqual(len(report["calls"]), 1)

    def test_guarded_recorded_command(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            for source in [*TOOL.glob("catalog*.py"), *(TOOL/name for name in
                    ("local.py","model.py","inspection.py","solver.py","recipes.json"))]:
                shutil.copyfile(source, base/source.name)
            shutil.copytree(TOOL/"catalog_data", base/"catalog_data")
            args = [sys.executable, "-I", "-B", "-c", GUARD, "check", "--offline"]
            for field, name, data in (("request","input",self.request), ("access","access",self.access),
                                      ("recording","responses",self.tape)):
                path = base/(name+".json")
                path.write_text(json.dumps(data), encoding="utf8")
                args += ["--"+field, path.name]
            run = subprocess.run(args, cwd=base, capture_output=True, text=True, timeout=10)
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertEqual(json.loads(run.stdout)["entries"][0]["candidate"]["release"], "10")
            module = base/"catalog_github.py"
            module.write_text("import os\nos.getenv('FORBIDDEN_TOKEN')\n" +
                              module.read_text(encoding="utf8"), encoding="utf8")
            control = subprocess.run(args, cwd=base, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(control.returncode, 0)
            self.assertIn("unexpected environment lookup FORBIDDEN_TOKEN", control.stderr)

    def test_exhaustion(self):
        for ms, limit, reason in [(0,60,"provider-limit"), (15000,20,"decision-timeout")]:
            events = {self.url:[dict(status=200,elapsedMs=ms)]*61}
            client = Recording(self.access, events, self.request)
            with self.assertRaisesRegex(Gap, reason):
                for _ in range(61):
                    client.get("github", TOOLKIT, self.url)
            self.assertEqual(len(client.calls), limit)
