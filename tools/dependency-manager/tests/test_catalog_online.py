"""Exercise the public CLI through a fake HTTPS boundary, never a live host."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_catalog_github import TOOLKIT, CLEANROOM, github_fixture, catalog_cli
from test_catalog_modrinth import FUGUE, endpoint, release
import catalog_http
from catalog_transport import Gap
from catalog_cache import Evidence


NOW = datetime(2026,12,17,tzinfo=timezone.utc)
GIT = dict(provider="github", project=TOOLKIT)
MOD = dict(provider="modrinth", project=FUGUE)
LOADER = dict(provider="github", project=CLEANROOM)


def response(body, status=200, **extra):
    return dict(status=status, data=json.dumps(body).encode(), **extra)


class Online(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.request = dict(schema=1, minecraft="1.12.2",stage="planning",decision="probe",
                            actor="SECRET",loader="cleanroom",roots=[dict(key="toolkit",reason="tool")])
        self.grant = dict(schema=1,purpose="public-metadata",loader="cleanroom",side="client",
                          stage="planning",decision="probe",expires="2026-12-18T00:00:00Z",allow=[GIT,MOD])
        self.events = {}
        self.sent = []
        self.install(TOOLKIT,"v1.13.0")
        self.events[endpoint(FUGUE)] = [response([release()])]
        for guard in (patch("catalog_http.utc",return_value=NOW),
                      patch("socket.socket",side_effect=AssertionError("network")),
                      patch("socket.getaddrinfo",side_effect=AssertionError("dns")),
                      patch("catalog_http.bounded_fetch",side_effect=self.wire)):
            guard.start()
            self.addCleanup(guard.stop)

    def install(self, project, tag):
        tape = github_fixture(project,tag)
        self.url,self.assets = tape
        for url,events in tape.items():
            self.events[url] = [response(events[0]["body"])]

    def wire(self,host,path,deadline,expires):
        url = "https://"+host+path
        self.sent.append(url)
        self.assertNotIn("SECRET",url)
        return self.events[url].pop(0)

    def invoke(self, code=0, *extra, audit=False, offline=False, access=True):
        args = ["audit" if audit else "check","--offline" if offline else "--online",*extra]
        if audit:
            self.grant.update(stage="audit",decision="inventory")
        for flag,value in (("request",None if audit else self.request),("access",self.grant if access else None)):
            if value is not None:
                path = self.home/(flag+".json")
                path.write_text(json.dumps(value), encoding="utf8")
                args.extend(["--"+flag,str(path)])
        out,err=io.StringIO(),io.StringIO()
        with redirect_stdout(out),redirect_stderr(err), patch("subprocess.Popen",side_effect=AssertionError("spawn")):
            actual=catalog_cli.main(args)
        result=json.loads(out.getvalue())
        self.assertEqual((actual,result["exitCode"]),(code,code),err.getvalue())
        self.assertNotIn("SECRET",err.getvalue())
        self.assertNotIn(str(self.home),err.getvalue())
        self.summary=err.getvalue()
        return result

    def test_audit_and_manual_fallback(self):
        report=self.invoke(2,audit=True)
        self.assertEqual((report["count"],report["fresh"],report["loaders"]),(25,2,[]))
        self.assertEqual(report["outcomes"],{"candidate":2,"manual":23})
        self.assertEqual(self.sent,[self.url,self.assets,endpoint(FUGUE)])
        self.assertIn("curseforge.com/minecraft/mc-mods/scalar-legacy",self.summary)
        self.assertTrue(all(row["project"]["page"] in self.summary for row in report["entries"]
                            if row["outcome"]=="manual"))
        self.assertEqual(report["mode"],"online")
        self.assertFalse(report["simulation"])

    def test_scoped_success(self):
        report=self.invoke()
        self.assertEqual(self.sent,[self.url,self.assets])
        row=report["entries"][0]
        self.assertEqual(row["candidate"]["version"],"v1.13.0")
        self.assertEqual(row["listings"][0]["verifiedAssetLists"],["10"])
        self.assertEqual(row["freshness"],"fresh")
        self.assertNotIn("No fresh checks",self.summary)
        self.assertEqual(report["calls"][0]["status"],200)

    def test_access_and_mode(self):
        self.invoke(4,access=False)
        self.invoke(4,"--recording","missing.json")
        self.invoke(4,offline=True)
        original=self.grant
        for change in [dict(stage="audit"),dict(decision="other"),dict(loader="forge"),
                       dict(side="server"),dict(purpose="acquire"),dict(simulateKey=True),
                       dict(expires="2026-12-17T00:00:00Z"),dict(allow=[GIT,GIT]),
                       dict(allow=[dict(provider="curseforge",project=1)]),
                       dict(allow=[dict(provider="github",project="private/repo")])]:
            self.grant=dict(original,**change)
            self.invoke(4)
        self.grant=original
        self.request["simulation"]=True
        self.invoke(4)
        self.request["simulation"]=False
        self.request.update(stage="replay",roots=[dict(key="toolkit",reason="exact")])
        self.grant["stage"]="replay"
        self.invoke(4)
        self.assertEqual(self.sent,[])

    def test_unchanged_and_private(self):
        self.request.update(roots=[],unchanged=True)
        self.assertEqual(self.invoke()["count"],0)
        self.request.update(unchanged=False,roots=[dict(key="local",reason="fixture")],
                            additions=[dict(key="local",name="SECRET",role="fixture",provides=["extra"],
                                            sources={},side="unknown",loader="unknown",
                                            artifact="review",channel="stable")])
        self.assertEqual(self.invoke(2)["outcomes"],{"manual":1})
        self.assertFalse(self.sent)

    def test_expiry_during_read(self):
        def expire(*args):
            from datetime import timedelta
            catalog_http.utc.return_value = NOW+timedelta(days=1)
            return self.wire(*args)
        catalog_http.bounded_fetch.side_effect=expire
        row=self.invoke(2)["entries"][0]
        self.assertEqual(row["sourceStatus"],"expired")
        self.assertNotIn("candidate",row)
        self.assertEqual(self.sent,[self.url])

    def test_pagination_and_changed_index(self):
        second=self.url[:-1]+"2"
        first=self.events[self.url][0]
        first["link"]=f'<{second}>; rel="next"'
        self.events[self.url].append(response([]))
        self.events[second]=[response([])]
        row=self.invoke(2)["entries"][0]
        self.assertEqual(row["sourceStatus"],"changed-pagination")
        self.assertNotIn("candidate",row)

    def test_policy_and_unsupported_loader(self):
        self.request.update(stage="packaged",includeAlpha=True,roots=[])
        self.grant.update(stage="packaged",allow=[LOADER])
        self.install(CLEANROOM,"0.7.22-alpha")
        report=self.invoke(2)
        self.assertEqual(report["freshLoaders"],1)
        self.assertEqual(report["loaderOutcomes"],{"review":1})
        self.assertEqual(report["loaders"][0]["action"],"requalify-recipe")
        self.assertEqual(self.sent,[self.url,self.assets])

    def test_later_page_and_stable_index(self):
        second=self.url[:-1]+"2"
        latest=self.events[self.url][0]
        draft=json.loads(latest["data"])[0]
        parent=self.url.split("?")[0]
        draft.update(draft=True,id=2,url=parent+"/2",assets_url=parent+"/2/assets")
        self.events[self.url]=[response([draft],link=f'<{second}>; rel="next"')]*2
        self.events[second]=[latest,latest]
        self.assertEqual(self.invoke()["entries"][0]["candidate"]["version"],"v1.13.0")
        self.assertEqual(self.sent,[self.url,second,self.assets,self.url,second])

    def test_success_after_transient_failure(self):
        self.events[self.url].insert(0,response([],503))
        self.assertEqual(self.invoke()["fresh"],1)
        self.assertEqual(self.sent,[self.url,self.url,self.assets])

    def test_invalid_response(self):
        original=deepcopy(self.events)
        for event,reason in [
                (response([],302),"redirect-refused"),
                (dict(status=200,data=b"x"*(2**21+1)),"response-too-large"),
                (dict(status=200,data=b'[{"k":1,"k":2}]'),"duplicate-key"),
                (response([],link='<https://SECRET.invalid/>; rel="next"'),"invalid-next-page"),
                (response([],link='bad'),"invalid-pagination")]:
            self.events=deepcopy(original)
            self.events[self.url]=[event]
            row=self.invoke(2)["entries"][0]
            self.assertEqual(row["sourceStatus"],reason)
            self.assertNotIn("candidate",row)
            self.assertEqual(self.sent.pop(),self.url)
        self.events=original
        self.events[self.assets]=[response([])]
        self.assertEqual(self.invoke(2)["entries"][0]["sourceStatus"],"incomplete-assets")

    def test_throttle_and_retry(self):
        self.events[self.url]=[response([],503),response([],429,retry="35")]
        self.request.update(roots=[dict(key="toolkit",reason="tool")],stage="setup",includeAlpha=True)
        self.grant.update(stage="setup",allow=[GIT,MOD,LOADER])
        result=self.invoke(2)
        self.assertEqual(self.sent,[self.url,self.url,endpoint(FUGUE)])
        self.assertEqual(result["fresh"],1)
        self.assertEqual(result["loaders"][0]["sourceStatus"],"throttled")
        self.assertIn("retry in 35s",self.summary)

    def test_storage_and_stale_reuse(self):
        a,b,shared=[self.home/name for name in ("a","b","shared")]
        for p in (a,b,shared):
            p.mkdir()
        opts=["--project",str(a),"--shared",str(shared)]
        report=self.invoke(0,*opts)
        self.assertTrue((a/"workspace/mod-catalog/live/reports"/(report["reportDigest"]+".json")).is_file())
        self.assertFalse((a/"workspace/dependency-manager").exists())
        self.assertNotIn(b"SECRET",b"".join(p.read_bytes() for p in shared.rglob("*.json")))
        self.assertIsNone(Evidence(a,shared).history("github",TOOLKIT).current()[0])
        self.sent.clear()
        opts[1]=str(b)
        history=self.invoke(2,*opts,"--public-history",offline=True,access=False)
        self.assertFalse(self.sent)
        self.assertEqual(history["fresh"],0)
        self.assertEqual(history["entries"][0]["freshness"],"stale")
        self.assertNotIn("simulated",self.summary)
        self.events[self.url]=[response([],403)]
        row=self.invoke(2,*opts)["entries"][0]
        self.assertNotIn("candidate",row)
        self.assertEqual(row["historicalComparison"]["candidate"]["version"],"v1.13.0")
        self.assertEqual(row["freshness"],"stale")

    def test_endpoint_and_limits(self):
        client=catalog_http.Public({("github",TOOLKIT)},datetime(2027,1,1,tzinfo=timezone.utc))
        for url in ["http://api.github.com/repos/"+TOOLKIT+"/releases",
                    self.url+"&token=SECRET",self.url.replace("github.com","github.com.example"),
                    self.url.replace("/releases?","/releases/assets/1?")]:
            with self.assertRaises(Gap):
                client.get("github",TOOLKIT,url)
        client.attempts["github"]=60
        with self.assertRaisesRegex(Gap,"provider-limit"):
            client.get("github",TOOLKIT,self.url)
        client.end=0
        with self.assertRaisesRegex(Gap,"decision-timeout"):
            client.get("github",TOOLKIT,self.url)
        self.assertFalse(self.sent)

    def test_json_only_request(self):
        import time
        with patch("http.client.HTTPSConnection") as connection:
            reply=connection.return_value.getresponse.return_value
            reply.status=200
            reply.getheader.side_effect=lambda name,default=None: {
                "Content-Type":"application/json"}.get(name,default)
            reply.length=None
            reply.read1.side_effect=[b"[]",b""]
            result=catalog_http.fetch("api.github.com","/metadata",time.monotonic()+15,
                                      datetime(2027,1,1,tzinfo=timezone.utc))
            self.assertEqual(result["data"],b"[]")
            args,kwargs=connection.return_value.request.call_args
            self.assertEqual(args,("GET","/metadata"))
            self.assertEqual(set(kwargs["headers"]),{"User-Agent","Accept"})
            reply.getheader.side_effect=lambda *args:"application/octet-stream"
            with self.assertRaisesRegex(Gap,"unexpected-content"):
                catalog_http.fetch("api.github.com","/metadata",time.monotonic()+15,
                                   datetime(2027,1,1,tzinfo=timezone.utc))
            self.assertEqual(reply.read1.call_count,2)

    def test_missing_last_page(self):
        second=self.url[:-1]+"2"
        third=self.url[:-1]+"3"
        first=self.events[self.url][0]
        first["link"]=f'<{second}>; rel="next", <{third}>; rel="last"'
        self.events[self.url]=[first,first]
        self.events[second]=[response([]),response([])]
        result=self.invoke(2)
        self.assertEqual(result["entries"][0]["sourceStatus"],"incomplete-page")
        self.assertFalse(result["fresh"])

    def test_moved_page_boundary(self):
        second=self.url[:-1]+"2"
        current=json.loads(self.events[self.url][0]["data"])[0]
        base=self.url.split("?")[0]
        draft=dict(current,draft=True,id=2,url=base+"/2",assets_url=base+"/2/assets")
        link=f'<{second}>; rel="next"'
        self.events[self.url]=[response([draft],link=link),response([draft,current],link=link)]
        self.events[second]=[response([current]),response([])]
        row=self.invoke(2)["entries"][0]
        self.assertEqual(row["sourceStatus"],"changed-pagination")

    def test_invalid_repeated_assets_isolated(self):
        second=self.url[:-1]+"2"
        current=json.loads(self.events[self.url][0]["data"])[0]
        link=f'<{second}>; rel="next"'
        self.events[self.url]=[response([current],link=link),response([dict(current,assets=[None])],link=link)]
        self.events[second]=[response([]),response([])]
        result=self.invoke(2,audit=True)
        self.assertEqual(result["outcomes"],{"manual":23,"candidate":1,"incomplete":1})
        self.assertEqual(result["fresh"],1)
        self.assertNotIn("candidate",result["entries"][0])

    def test_public_history_rejects_simulation(self):
        self.request["simulation"]=True
        project=self.home/"project"
        project.mkdir()
        self.invoke(4,"--project",str(project),"--public-history",offline=True,access=False)
        self.assertFalse(list(project.rglob("*")))
        self.assertFalse(self.sent)

    def test_pinned_build_needs_digest_comparison(self):
        self.request["state"]={"toolkit":dict(pin=dict(version="1.13.0",file="100",sha256="1"*64))}
        for url in (self.url,self.assets):
            value=json.loads(self.events[url][0]["data"])
            file=value[0] if url==self.assets else value[0]["assets"][0]
            del file["digest"]
            self.events[url]=[response(value)]
        result=self.invoke(2)
        self.assertEqual(result["outcomes"],{"review":1})
        self.assertEqual(result["entries"][0]["finding"],"unverified-bytes")

    def test_conflicting_history_is_not_promoted(self):
        project=self.home/"project"
        project.mkdir()
        with patch("catalog_cache.History.save",return_value="superseded"):
            result=self.invoke(2,"--project",str(project))
        self.assertFalse(result["fresh"])
        self.assertEqual(result["entries"][0]["storageIssues"],["superseded"])
        self.assertNotIn("candidate",result["entries"][0])

    def test_missing_inline_primary_cannot_hide_newer_release(self):
        tape=github_fixture(TOOLKIT,"v1.14.0",key=11)
        newer,assets=tape
        item=tape[newer][0]["body"][0]
        item.update(assets=[],published_at="2026-12-15T00:00:00Z")
        original=json.loads(self.events[self.url][0]["data"])
        self.events[self.url]=[response([item,*original])]
        self.events[assets]=[response(tape[assets][0]["body"])]
        result=self.invoke(2)
        self.assertEqual(result["entries"][0]["sourceStatus"],"incomplete-assets")
        self.assertFalse(result["fresh"])
        self.assertNotIn("candidate",result["entries"][0])

    def test_public_command_no_credential_reads_or_writes(self):
        req=self.home/"request.json"
        access=self.home/"controller.json"
        req.write_text(json.dumps(self.request),encoding="utf8")
        access.write_text(json.dumps(self.grant),encoding="utf8")
        args=["check","--online","--request",str(req),"--access",str(access)]
        original=type(os.environ).__getitem__
        def guard(env,key):
            if key not in {"LANGUAGE","LANG","LC_ALL","LC_MESSAGES","COLUMNS","LINES",
                           "TERM","NO_COLOR","FORCE_COLOR","PYTHON_COLORS"}:
                raise AssertionError("unexpected environment lookup")
            return original(env,key)
        before={f:f.read_bytes() for f in self.home.iterdir()}
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
             patch.object(type(os.environ),"__getitem__",guard), \
             patch("subprocess.Popen",side_effect=AssertionError("spawn")), \
             patch("pathlib.Path.write_bytes",side_effect=AssertionError("write")), \
             patch("pathlib.Path.write_text",side_effect=AssertionError("write")):
            self.assertEqual(catalog_cli.main(args),0)
        self.assertEqual(before,{f:f.read_bytes() for f in self.home.iterdir()})
