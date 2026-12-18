"""Disposable Windows evidence stores. No live publisher, installer or game process."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from test_catalog_github import TOOL, CLEANROOM, controller, github_fixture, read
from test_catalog_curseforge import SCALAR, data, files, listing, scalar_tape, setup_case
from test_catalog_modrinth import FUGUE, endpoint, release
import catalog_cli
import catalog_cache
from catalog_cache import Evidence, History
from catalog_listing import rehearse


def snapshot(tree):
    return {p.relative_to(tree):p.read_bytes() for p in tree.rglob("*") if p.is_file()}


def tagged(repo=CLEANROOM, version="0.7.22-alpha"):
    tape = github_fixture(repo, version)
    for i, events in enumerate(tape.values()):
        events[0]["etag"] = "SECRET-ETAG-" + str(i)
        events[0]["body"][0]["notes"] = "SECRET-NOTES"
    return tape


def unchanged(tape):
    return {url:[dict(status=304, etag=events[0]["etag"], next=events[0]["next"])]
            for url,events in tape.items()}


class Cache(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.a, self.b, self.shared, self.protected = (self.root / n for n in ("a","b","shared","pack"))
        for p in (self.a,self.b,self.shared,self.protected):
            p.mkdir()
            (p/"current.json").write_bytes(b"protected pin")
        self.before = snapshot(self.protected)
        self.store = Evidence(self.a,self.shared,[self.protected])
        self.other = Evidence(self.b,self.shared)
        self.history = self.store.history("github",CLEANROOM)
        self.req = dict(schema=1,minecraft="1.12.2",decision="fixture",stage="setup",
                        loader="cleanroom",roots=[],actor="SECRET-ACTOR",includeAlpha=True)
        self.grant = controller(github=CLEANROOM)
        self.tape = tagged()
        self.catalog = read(TOOL/"catalog_data/projects.json")
        self.recipes = read(TOOL/"recipes.json")

    def tearDown(self):
        self.assertEqual(self.before,snapshot(self.protected))
        for p in (self.a,self.b,self.shared):
            self.assertEqual((p/"current.json").read_bytes(),b"protected pin")

    def run_case(self, tape=None, **kwargs):
        return rehearse(kwargs.get("request",self.req), self.catalog, self.recipes,
                        kwargs.get("access",self.grant), self.tape if tape is None else tape,
                        storage=kwargs.get("store",self.store),confirm=kwargs.get("confirm",False))

    def invoke(self, project, *, request=None, tape=None, confirm=False, expected=2):
        args = ["check","--offline","--project",str(project),"--shared",str(self.shared),
                "--protect",str(self.protected)]
        inputs = {"request":request or self.req}
        if tape is not None:
            inputs.update(access=self.grant,recording=tape)
        for name,value in inputs.items():
            file = self.root / (name+".json")
            file.write_text(json.dumps(value),encoding="utf8")
            args.extend(["--"+name,str(file)])
        if confirm:
            args.append("--confirm")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = catalog_cli.main(args)
        self.assertEqual(status,expected,err.getvalue())
        self.assertNotIn("SECRET",err.getvalue())
        return json.loads(out.getvalue()), err.getvalue()

    def test_local_reports_shared_evidence_and_offline(self):
        self.req["state"] = {"cleanroom":dict(pin=dict(version="0.7.21-alpha", file="SECRET-file",
                                                        sha256="e"*64))}
        first,_ = self.invoke(self.a,tape=self.tape)
        report = self.store.local/"reports"/(first.pop("reportDigest")+".json")
        self.assertEqual(read(report),first)
        self.assertNotIn(b"SECRET", b"".join(snapshot(self.shared).values()))
        self.assertNotIn(b"e"*64,b"".join(snapshot(self.shared).values()))
        before = snapshot(self.shared)
        second = dict(self.req,includeAlpha=False,state={},actor="other")
        original = type(os.environ).__getitem__
        def safe(env, key):
            if key not in ("LANGUAGE","LC_ALL","LANG","LC_MESSAGES","COLUMNS","LINES","TERM",
                           "NO_COLOR","FORCE_COLOR","PYTHON_COLORS"):
                raise AssertionError("unexpected environment lookup "+key)
            return original(env,key)
        with patch.object(type(os.environ),"__getitem__",safe), \
             patch("socket.socket",side_effect=AssertionError("socket")), \
             patch("catalog_listing.Recording",side_effect=AssertionError("publisher")):
            result,text = self.invoke(self.b,request=second)
        row = result["loaders"][0]
        self.assertEqual(row["freshness"],"stale")
        self.assertEqual(row["historicalComparison"]["finding"],"channel-review")
        self.assertNotIn("candidate",row)
        self.assertNotIn("SECRET",json.dumps(result))
        self.assertIn("stale",text)
        self.assertEqual(result["fresh"],0)
        self.assertEqual(before,snapshot(self.shared))
        self.assertTrue((self.other.local/"reports"/(result["reportDigest"]+".json")).is_file())
        self.assertIsNone(Evidence(self.b).history("github",CLEANROOM).current()[0])

    def test_confirmation_requires_every_page(self):
        self.invoke(self.a,tape=self.tape)
        prior, value = self.history.current()
        self.grant["start"]="2026-12-16T00:10:00Z"
        self.assertEqual(len(value["pages"]),2)
        for mode in ("missing","different","cursor","late","timeout","partial","expired","during"):
            replay = unchanged(self.tape)
            urls = list(replay)
            access = self.grant.copy()
            if mode=="missing":
                del replay[urls[-1]]
            elif mode=="different":
                replay[urls[-1]][0]["etag"]="wrong"
            elif mode=="cursor":
                replay[urls[0]][0]["next"]="changed"
            elif mode=="late":
                replay[urls[-1]]=[dict(status=503)]*2
            elif mode=="timeout":
                replay[urls[-1]] = [dict(replay[urls[-1]][0],elapsedMs=15001)]*2
            elif mode=="during":
                replay[urls[-1]][0]["elapsedMs"] = 1000
                access["expires"] = "2026-12-16T00:10:01Z"
            elif mode=="expired":
                access["expires"]=access["start"]
            else:
                del replay[urls[-1]][0]["next"]
            with self.subTest(mode=mode):
                row=self.run_case(replay,confirm=True,access=access)["loaders"][0]
                self.assertFalse(row["listings"][0]["complete"])
                self.assertNotIn("confirmed",row["listings"][0])
                if mode=="timeout":
                    self.assertEqual((row["sourceStatus"],row["listings"][0]["attempts"]),("timeout",3))
                if mode=="during":
                    self.assertEqual((row["sourceStatus"],row["listings"][0]["attempts"]),("expired",2))
                self.assertEqual(row["history"][0]["at"],value["at"])
                self.assertNotIn("candidate",row)
                self.assertEqual(self.history.current()[0],prior)
        good,_ = self.invoke(self.b,tape=unchanged(self.tape),confirm=True)
        self.assertTrue(good["loaders"][0]["listings"][0]["confirmed"])
        self.assertEqual(len(good["calls"]),2)
        self.assertEqual(good["fresh"],0)
        new, checked = self.history.current()
        self.assertNotEqual(new,prior)
        self.assertEqual(checked["at"],self.grant["start"])
        self.assertEqual(checked["releases"],value["releases"])
        self.assertTrue((self.history.folder/(prior+".json")).exists())

    def test_confirmation_includes_terminal_release_page(self):
        first, assets = self.tape
        next_page = first[:-1] + "2"
        self.tape[first][0]["next"] = next_page
        self.tape[next_page] = [dict(status=200,body=[],next=None,etag="last")]
        self.run_case()
        old = self.history.current()
        conditional = unchanged(self.tape)
        del conditional[next_page]
        failed = self.run_case(conditional,confirm=True)
        self.assertEqual(failed["loaders"][0]["sourceStatus"],"missing-confirmation")
        self.assertEqual(self.history.current(),old)
        ok = self.run_case(unchanged(self.tape),confirm=True)
        self.assertEqual([c["url"] for c in ok["calls"]],[first,assets,next_page])
        self.assertTrue(ok["loaders"][0]["listings"][0]["confirmed"])

    def test_corruption_and_query_isolation(self):
        self.run_case()
        old,_ = self.history.current()
        wrong = dict(self.history.key,filters="other-query")
        self.assertEqual(History(self.store.shared,wrong).current(),(None,None))
        with patch.dict(catalog_cache.FILTERS,github="changed"):
            result=self.run_case(unchanged(self.tape),confirm=True)
            self.assertEqual(result["calls"],[])
            self.assertEqual(result["loaders"][0]["sourceStatus"],"no-valid-snapshot")
        path = self.history.folder/(old+".json")
        path.write_bytes(b"{}")
        for protocol in (True,False):
            row=self.run_case(unchanged(self.tape) if protocol else self.tape,confirm=protocol)["loaders"][0]
            self.assertIn("storage-error",row["storageIssues"])
            self.assertNotIn("candidate",row)
        self.assertEqual(path.read_bytes(),b"{}")

    def test_protected_and_unwritable(self):
        for other in (self.a,self.protected):
            with self.assertRaises(ValueError):
                Evidence(self.a,other,[self.protected])
        with self.assertRaises(ValueError):
            Evidence(self.a,self.shared,[self.shared])
        with patch("catalog_cache.publish_bytes",side_effect=PermissionError("SECRET")):
            result, text = self.invoke(self.a,tape=self.tape)
        self.assertEqual(result["reportError"],"not-retained")
        self.assertIn("could not be retained",text)
        self.assertIn("storage-error",result["loaders"][0]["storageIssues"])
        self.assertIsNone(self.history.current()[0])

    def test_authenticated_metadata_stays_local(self):
        req = setup_case()
        access = dict(controller(curseforge=SCALAR),simulateKey=True)
        report=self.run_case(scalar_tape(),request=req,access=access)
        self.store.retain(report)
        self.assertIsNotNone(self.store.history("curseforge",SCALAR).current()[0])
        self.assertIsNone(self.other.history("curseforge",SCALAR).current()[0])
        self.assertEqual(len(snapshot(self.shared)),1)
        self.assertNotIn(b"synthetic-test-key",b"".join(snapshot(self.a).values()))

    def test_exact_file_withdrawal_is_local_and_survives_replay(self):
        request = setup_case()
        access = dict(controller(curseforge=SCALAR), simulateKey=True)
        tape = scalar_tape()
        tape[files()] = [listing(data(isAvailable=False))]
        def scalar(report):
            return next(r for r in report["entries"] if r["key"]=="scalar")
        item = scalar(self.run_case(tape,request=request,access=access))
        self.assertEqual(item["withdrawnFiles"],["6842491"])
        replay = scalar(self.run_case(scalar_tape(),request=request,access=access))
        self.assertTrue(replay["acquisitionBlocked"])
        self.assertNotIn("candidate",replay)
        self.assertTrue(scalar(self.invoke(self.a,request=request)[0])["withdrawn"])
        self.assertNotIn("withdrawn",scalar(self.invoke(self.b,request=request)[0]))
        self.assertEqual(len(snapshot(self.shared)),1)

    def test_withdrawal_survives_storage_changes(self):
        url = next(iter(self.tape))
        withdrawn = {url:[dict(status=410,withdrawnProject=CLEANROOM)]}
        local = Evidence(self.a)
        self.run_case(withdrawn,store=local)
        self.assertNotIn("candidate",self.run_case()["loaders"][0])
        self.run_case(withdrawn)
        self.assertTrue(self.run_case(store=self.other)["loaders"][0]["withdrawn"])
        self.assertNotIn("candidate",self.run_case(store=Evidence(self.b))["loaders"][0])
        third = self.root/"third"
        third.mkdir()
        self.run_case(withdrawn,store=Evidence(third,self.shared))
        self.assertTrue(self.run_case(store=Evidence(third))["loaders"][0]["withdrawn"])

    def test_file_withdrawal_precedes_incomplete_tail(self):
        request = setup_case()
        access = dict(controller(curseforge=SCALAR), simulateKey=True)
        tape = scalar_tape()
        tape[files()] = [listing(data(isAvailable=False),total=2)]
        failed = self.run_case(tape,request=request,access=access)
        row = next(r for r in failed["entries"] if r["key"]=="scalar")
        self.assertEqual(row["sourceStatus"], "missing-response")
        self.assertTrue(row.get("acquisitionBlocked"))
        retry = self.run_case(scalar_tape(),request=request,access=access)
        row = next(r for r in retry["entries"] if r["key"]=="scalar")
        self.assertEqual(row["withdrawnFiles"],["6842491"])
        self.assertNotIn("candidate", row)

    def test_withdrawal_survives_old_success(self):
        self.run_case()
        before = self.history.current()[0]
        url = next(iter(self.tape))
        for event in (dict(status=404), dict(status=410,withdrawnProject="unrelated")):
            self.assertNotIn("withdrawn",self.run_case({url:[event]})["loaders"][0])
        gone = self.run_case({url:[dict(status=410,withdrawnProject=CLEANROOM)]})
        self.assertTrue(gone["loaders"][0]["withdrawn"])
        self.assertEqual(before,self.history.current()[0])
        for report in (self.run_case(store=self.other),self.invoke(self.b)[0]):
            row=report["loaders"][0]
            self.assertTrue(row["acquisitionBlocked"])
            self.assertEqual(row["action"],"resolve-withdrawal")
            self.assertNotIn("candidate",row)

    def test_nonpublic_exclusions_stay_local(self):
        tape = tagged()
        draft = dict(next(iter(tape.values()))[0]["body"][0], id=612983735, draft=True)
        base = draft["url"].rsplit("/",1)[0]
        draft.update(url=base+"/612983735", assets_url=base+"/612983735/assets")
        next(iter(tape.values()))[0]["body"].append(draft)
        hidden = dict(release(), status="private", id="SECRET-PRIVATE")
        tape[endpoint(FUGUE)] = [dict(status=200,body=[release(),hidden])]
        self.grant = controller(github=CLEANROOM,modrinth=FUGUE)
        first, _ = self.invoke(self.a,tape=tape)
        second, text = self.invoke(self.b,request=dict(self.req,actor="second"))
        for value in ("SECRET-PRIVATE", "612983735"):
            self.assertIn(value, json.dumps(first))
            self.assertIn(value.encode(),b"".join(snapshot(self.store.local).values()))
            self.assertNotIn(value.encode(),b"".join(snapshot(self.shared).values()))
            self.assertNotIn(value,json.dumps(second)+text)
        self.assertIn("unlisted",json.dumps(second))
        self.assertIn("draft",json.dumps(second))

    def test_public_modrinth_and_query_deduplication(self):
        req = dict(self.req,roots=[dict(key="fugue",reason="support")]*2)
        tape = {endpoint(FUGUE):[dict(status=200,body=[release()],etag="SECRET")]}
        result=self.run_case(tape,request=req,access=controller(modrinth=FUGUE))
        self.assertEqual(len(result["calls"]),1)
        marker, stored=self.other.history("modrinth",FUGUE).current()
        self.assertTrue(marker)
        self.assertEqual(stored["releases"][0]["loader"],"forge")
        self.assertNotIn("comparison",stored)
        self.assertNotIn("SECRET",json.dumps(stored))

    def child(self, project, role, version, alpha):
        ready = self.root/(role+".ready")
        go = self.root/"continue"
        args = [sys.executable,"-I","-B","-c",CHILD,str(TOOL),role,str(ready),str(go),
                "check","--offline","--project",str(project),"--shared",str(self.shared),
                "--protect",str(self.protected)]
        request = dict(self.req, includeAlpha=alpha, actor="SECRET-"+role)
        for field, data in (("request",request), ("recording",tagged(version=version)),
                            ("access",self.grant)):
            path = self.root/(role+field+".json")
            path.write_text(json.dumps(data),encoding="utf8")
            args += ["--"+field,str(path)]
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        def cleanup():
            go.touch()
            if proc.poll() is None:
                proc.communicate(timeout=10)
        self.addCleanup(cleanup)
        return proc,ready

    def await_ready(self, children):
        deadline = time.monotonic()+15
        while not all(marker.exists() for _,marker in children):
            for child,_ in children:
                if child.poll() is not None:
                    self.fail(child.communicate())
            self.assertLess(time.monotonic(),deadline)
            time.sleep(0.02)

    def test_concurrent_publication(self):
        self.run_case()
        old = self.history.current()[0]
        workers = [self.child(self.a,"alpha","0.7.23-alpha",True),
                   self.child(self.b,"stable","0.7.24-alpha",False)]
        self.await_ready(workers)
        self.assertEqual(self.history.current()[0],old)
        (self.root/"continue").touch()
        reports = []
        for proc,_ in workers:
            out,err = proc.communicate(timeout=15)
            self.assertEqual(proc.returncode,2,err)
            reports.append(json.loads(out))
        listings = [r["loaders"][0]["listings"][0] for r in reports]
        self.assertEqual(sorted(s["retention"] for s in listings),["published","superseded"])
        self.assertEqual([s["comparison"]["finding"] for s in listings],
                         ["first-choice","channel-review"])
        winner = next(s for s in listings if s["retention"]=="published")
        current, data = self.history.current()
        self.assertNotEqual(old,current)
        self.assertEqual(winner["releases"],data["releases"])
        self.assertNotIn(b"SECRET",b"".join(snapshot(self.shared).values()))

    def test_interruption_and_lock_timeout(self):
        self.run_case()
        old = self.history.current()
        child,marker = self.child(self.b,"interrupt","0.7.24-alpha",True)
        self.await_ready([(child,marker)])
        self.assertEqual(self.history.current(),old)
        blocked = self.run_case(tagged(version="0.7.25-alpha"))["loaders"][0]
        self.assertEqual(blocked["storageIssues"],["busy"])
        self.assertEqual(self.history.current(),old)
        (self.root/"continue").touch()
        out,err = child.communicate(timeout=15)
        self.assertEqual(child.returncode,73,err)
        self.assertEqual(self.history.current(),old)
        self.assertTrue(list(self.history.folder.glob(".incoming-*")))
        recovered = self.run_case(tagged(version="0.7.26-alpha"))["loaders"][0]
        self.assertEqual(recovered["listings"][0]["retention"],"published")
        self.assertEqual(self.history.current()[1]["releases"][0]["version"],"0.7.26-alpha")
        self.assertTrue((self.history.folder/(old[0]+".json")).exists())


# These processes run only the catalog command on synthetic recordings.
CHILD = """
import os,sys,time
from pathlib import Path
tool,role,ready,go = sys.argv[1:5]
sys.path.insert(0,tool)
import catalog_cache,catalog_cli
def barrier():
    Path(ready).touch()
    deadline = time.monotonic()+24
    while not Path(go).exists():
        if time.monotonic()>deadline:
            raise RuntimeError("test barrier timeout")
        time.sleep(0.02)
if role == "interrupt":
    publish = catalog_cache.publish_bytes
    def interrupt():
        barrier()
        os._exit(73)
    def pause(path,raw,**options):
        if path.name == "current.json":
            options["before_publish"] = interrupt
        publish(path,raw,**options)
    catalog_cache.publish_bytes = pause
else:
    save = catalog_cache.History.save
    def pause(self,*args):
        barrier()
        return save(self,*args)
    catalog_cache.History.save = pause
sys.exit(catalog_cli.main(sys.argv[5:]))
"""
