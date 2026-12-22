"""Offline catalog decisions through actual manager commands in disposable stores."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from unittest.mock import patch

import test_catalog_providers as fixtures
import test_grants as grants
from test_acquire import Campaign, Response
from test_catalog_github import controller, github_fixture, TOOLKIT
from test_catalog_curseforge import SCALAR, scalar_tape, files
from test_store import manager, pin, snapshot
import catalog_handoff
from catalog_cache import Evidence
from catalog_listing import rehearse
from local import read
from model import canonical, fingerprint, identity
from sources import public_source
from store import provenance
import storage_io
import test_verdict


class Handoff(Campaign):
    def setUp(self):
        super().setUp()
        self.case = fixtures.Providers()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.spec = self.case.spec
        self.spec.update(loader="forge", version="14.23.5.2864", javaMajor=8)
        self.client = self.case.client
        self.decision = dict(schema=1, base=None, reason="compatibility",
                             checks=dict(client=["item-list"]), reports={})
        self.profile = self.a/"workspace/dependency-manager/profiles/demo"
        self.evidence = Evidence(self.a, self.shared)
        self.info = self.root/"info.json"
        self.specfile = self.root/"spec.json"
        self.reviewfile = self.root/"review.json"
        self.arts = {}
        self.guard = patch("socket.socket", side_effect=AssertionError("external transport"))
        self.guard.start()
        self.addCleanup(self.guard.stop)

    def build(self, key, version, *deps, route=None, side="client"):
        part = self.spec["sides"][side]
        file = self.case.build(key, *deps, version=version, pin=True, side=side)
        data = (self.case.files/file["locations"][0][6:]).read_bytes()
        source = public_source(route) if route else "manual."+file["sha256"]
        trusted = pin(data, source, version=version, basis="publisher" if route else "manual")
        file.update(trusted)
        approved = part["scope"]["state"][key]["pin"]
        approved.update(file=source)
        if route and route["provider"] == "curseforge":
            trusted["upstream"] = dict(algorithm="sha1",value=hashlib.sha1(data).hexdigest())
            file.update(upstream=trusted["upstream"],source=str(route["file"]))
            approved.update(provider="curseforge",project=route["project"],file=file["source"])
        self.arts[file["id"]] = deepcopy(trusted)
        self.policy.write_bytes(canonical(dict(schema=1,artifacts=self.arts)))
        return file, data

    def handoff(self, code=0, *extra):
        self.specfile.write_bytes(canonical(self.spec))
        self.reviewfile.write_bytes(canonical(self.decision))
        self.info.write_bytes(canonical(list(self.case.info.values())))
        args = ["--request",str(self.specfile),"--review",str(self.reviewfile),
                "--inspection",str(self.info),"--policy",str(self.policy),
                "--project",str(self.a),"--shared",str(self.shared),*extra]
        old = snapshot(self.root)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            actual = catalog_handoff.main(args)
        self.assertEqual(snapshot(self.root),old)
        result = json.loads(out.getvalue())
        self.assertEqual(code,actual,result)
        self.assertNotIn(str(self.root),err.getvalue())
        self.assertFalse(result["fresh"] or result["gameplayVerified"] or result["transferredBytes"])
        if code:
            self.assertIsNone(result["proposalDigest"])
        if code > 2:
            self.assertIsNone(result["managerRequest"])
        else:
            self.req.write_bytes(canonical(result["managerRequest"]))
            self.assertEqual(result["requestDigest"],fingerprint(read(self.req)))
        return result

    def ingest(self, file, code=0):
        args = ["import","--project",str(self.a),"--policy",str(self.policy),
                "--shared",str(self.shared),"--root","local="+str(self.case.files),
                "--source",file["locations"][0],"--id",file["id"]]
        out,err = io.StringIO(),io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            actual = manager.main(args,transport=self.wire)
        self.assertEqual(code,actual,err.getvalue())
        if not code:
            imported = json.loads(out.getvalue())["imported"]
            self.assertEqual(imported["sha256"],file["sha256"])
            self.assertEqual(imported["receipt"],fingerprint(provenance(identity(file))))

    def activate(self, report, *extra):
        args = ["--inspection",str(self.info),*extra]
        if report["baseDigest"]:
            args.append("--update")
        preview = self.cli("plan",*args)["preview"]
        for k in ("proposalDigest","baseDigest","changes"):
            self.assertEqual(report[k],preview[k])
        locked = self.cli("lock",*args,"--approve",report["proposalDigest"],
                          "--base",report["baseDigest"] or "none")
        self.assertEqual(locked["revision"],report["proposalDigest"])
        self.assertEqual(read(self.profile/"current.json")["revision"],locked["revision"])
        return locked["revision"]

    def manual(self, version):
        self.client.update(fixtures.section("had-enough-items"))
        file,data = self.build("had-enough-items",version)
        self.ingest(file)
        return file,data

    def test_update_restore_and_direct(self):
        a, _ = self.manual("4.0")
        original = self.activate(self.handoff())
        prior = snapshot(self.profile/"locks")
        self.decision["base"] = original
        b, data = self.manual("4.1")
        before = snapshot(self.a)
        proposal = self.handoff()
        self.assertEqual(proposal["checks"],{"client":["item-list"]})
        diff = next(c for c in proposal["changes"] if c["section"] == "artifacts")
        self.assertEqual((diff["before"]["sha256"],diff["after"]["sha256"]),(a["sha256"],b["sha256"]))
        direct = self.case.invoke()["direct"]["client"]["files"][0]
        self.assertEqual((direct["target"],direct["bytes"],direct["sha256"],direct["provides"]),
                         (b["targets"][0],len(data),b["sha256"],{"jei":"4.1"}))
        self.assertFalse((self.case.root/"workspace").exists())
        self.assertEqual(snapshot(self.a),before)
        self.cli("lock","--inspection",str(self.info),"--update","--approve","0"*64,
                 "--base",original,code=3)
        self.assertEqual(snapshot(self.a),before)
        updated = self.activate(proposal)
        self.assertNotEqual(original,updated)
        verdict = test_verdict.Verdict()
        verdict.setUp()
        self.addCleanup(verdict.doCleanups)
        verdict.data.update(failed="1")
        failed = verdict.verdict(status="failed",simulated=True)
        self.assertFalse(failed["verifiedCriteria"])
        self.assertFalse(failed["supervisorPassed"])
        self.assertTrue(failed["shutdown"])
        self.assertEqual(read(self.profile/"current.json")["revision"],updated)
        self.handoff(4)
        self.cli("lock","--inspection",str(self.info),"--update","--approve",updated,
                 "--base",original,code=3)
        self.assertEqual(read(self.profile/"current.json")["revision"],updated)
        self.decision.update(base=updated,reason="restore")
        self.manual("4.0")
        restored = self.activate(self.handoff())
        self.assertEqual(original,restored)
        self.assertEqual(len(snapshot(self.profile/"locks")),2)
        self.assertLessEqual(prior.items(), snapshot(self.profile/"locks").items())
        self.assertEqual(len(list(self.shared.rglob("payload"))),2)
        self.assertFalse(self.wire.calls)

    def record(self, tape, *, start=None, **sources):
        req = dict(self.client["scope"], profile="demo",side="client",loader=self.spec["loader"])
        req["state"] = {}
        access = dict(controller(**sources),decision=req["decision"],stage=req["stage"],simulateKey=True)
        if start:
            access["start"] = start
        report = rehearse(req, read(fixtures.TOOL/"catalog_data/projects.json"),self.case.recipes,
                          access,tape,storage=self.evidence)
        self.evidence.retain(report)
        self.decision["reports"]["client"] = report["reportDigest"]
        return report

    def toolkit(self,tag="v1.13.0"):
        self.client.update(fixtures.section("toolkit"))
        route = dict(provider="github",owner="mahghuuuls",repository="agent-test-toolkit",asset=100)
        file,data = self.build("toolkit","1.13.0",route=route)
        tape = github_fixture(TOOLKIT,tag)
        for responses in tape.values():
            obj = responses[0]["body"][0]
            asset = obj["assets"][0] if "assets" in obj else obj
            asset.update(size=len(data),digest="sha256:"+file["sha256"])
        self.record(tape,github=TOOLKIT)
        return file,data,route

    def test_recorded_public_file_and_separate_authority(self):
        file,data,route = self.toolkit()
        pending = self.handoff(2)
        self.assertEqual(pending["pending"],[file["id"]])
        self.assertFalse(self.profile.exists())
        self.run_acquire("--inspection",str(self.info),online=False,code=2)
        self.run_acquire("--inspection",str(self.info),code=3)
        self.assertFalse(self.wire.calls)
        self.prepare(self.arts,{file["id"]:route},pending["managerRequest"])
        self.wire.queue = [Response(data)]
        acquired = self.run_acquire("--inspection",str(self.info))
        self.assertEqual(acquired["calls"],1)
        self.assertEqual(acquired["transferredBytes"],len(data))
        self.assertFalse(self.profile.exists())
        reviewed = self.handoff()
        self.assertEqual(reviewed["proposalDigest"],acquired["proposalDigest"])
        self.activate(reviewed)

    def test_stale_superseded_and_withdrawn(self):
        self.toolkit()
        self.handoff(2)
        original = self.decision["reports"]["client"]
        self.decision["reports"].clear()
        self.handoff(4)
        self.decision["reports"]["client"] = original
        Evidence(self.b,self.shared).withdrawal("github",TOOLKIT,record=True)
        self.assertEqual(self.handoff(4)["reason"],"project withdrawn")
        self.assertFalse(self.wire.calls)
        self.assertFalse(self.profile.exists())

    def test_different_tag(self):
        self.toolkit("v1.13.1")
        self.assertEqual(self.handoff(4)["reason"],"wrong build")

    def test_superseded_listing(self):
        self.toolkit()
        old = self.decision["reports"]["client"]
        self.record(github_fixture(TOOLKIT,"1.13.1",key=11),github=TOOLKIT)
        self.decision["reports"]["client"] = old
        self.handoff(4)

    def test_missing_digest_changed_bytes_and_wrong_source(self):
        file,data,route = self.toolkit()
        policy = read(self.policy)
        changed = deepcopy(policy)
        del changed["artifacts"][file["id"]]["sha256"]
        self.policy.write_bytes(canonical(changed))
        self.handoff(4)
        self.policy.write_bytes(canonical(policy))
        pending = self.handoff(2)
        self.prepare(self.arts,{file["id"]:route},pending["managerRequest"])
        self.access.write_bytes(canonical(dict(self.scope,files={file["id"]:dict(route,asset=101)})))
        self.run_acquire("--inspection",str(self.info),code=3)
        self.assertFalse(self.wire.calls)
        self.access.write_bytes(canonical(self.scope))
        self.wire.queue = [Response(b"x"*len(data))]
        self.run_acquire("--inspection",str(self.info),code=5)
        self.assertFalse(list(self.shared.rglob("payload")))
        self.assertFalse(self.profile.exists())

    def test_transitive_policy(self):
        self.client["scope"]["requires"]={"optinotfine":["redcore"]}
        self.build("optinotfine","1",fixtures.dependency("redcore"))
        file,_ = self.build("redcore","1")
        del self.arts[file["id"]]
        self.policy.write_bytes(canonical(dict(schema=1,artifacts=self.arts)))
        self.handoff(3)
        self.assertFalse(self.wire.calls)

    def test_unavailable_pack_original(self):
        self.client.update(fixtures.section("had-enough-items",stage="replay"))
        self.spec["pack"]="fixture"
        file,_ = self.build("had-enough-items","4.0")
        self.ingest(file)
        path = file["locations"][0][6:]
        file["locations"]=["pack/"+path]
        args = ["--root","pack="+str(self.case.files)]
        original = self.activate(self.handoff(0,*args),*args)
        self.decision["base"] = original
        self.assertEqual(self.handoff(0,*args)["proposalDigest"],original)
        (self.case.files/path).unlink()
        self.assertEqual(self.handoff(4,*args)["reason"],"pack input unavailable")
        self.assertEqual(read(self.profile/"current.json")["revision"],original)

    def test_failed_publication_preserves_active_revision(self):
        self.manual("4.0")
        original = self.activate(self.handoff())
        self.decision["base"] = original
        self.manual("4.1")
        update = self.handoff()
        before = snapshot(self.profile)
        def fail_pointer(path, data, **options):
            if path == self.profile/"current.json":
                raise OSError("simulated pointer failure")
            storage_io.publish_bytes(path,data,**options)
        with patch("store.publish_bytes",fail_pointer):
            self.cli("lock","--inspection",str(self.info),"--update","--approve",
                     update["proposalDigest"],"--base",original,code=4)
        self.assertLessEqual(before.items(),snapshot(self.profile).items())
        self.assertTrue((self.profile/"locks"/(update["proposalDigest"]+".json")).is_file())
        self.assertEqual(self.activate(self.handoff()),update["proposalDigest"])

    def scalar(self):
        self.spec.update(loader="cleanroom",version="0.7.21-alpha",javaMajor=25)
        self.client.update(fixtures.section("scalar"))
        route = dict(provider="curseforge",project=SCALAR,file=6842491)
        file,data = self.build("scalar","1.0.1",route=route)
        tape = scalar_tape()
        item = tape[files()][0]["body"]["data"][0]
        item.update(fileLength=len(data),hashes=[dict(algo=1,value=hashlib.sha1(data).hexdigest())])
        self.record(tape,curseforge=SCALAR)
        pending = self.handoff(2)
        source = pending["managerRequest"]["graph"]["client"]["candidates"][0]["file"]["source"]
        self.assertEqual(source,public_source(route))
        return tape

    def test_distribution_denial_survives_failed_listing(self):
        good = self.scalar()
        prior = self.decision["reports"]["client"]
        denied = scalar_tape(False)
        del denied[files()]
        attempt = self.record(denied,curseforge=SCALAR)
        self.assertEqual(attempt["entries"][0]["distribution"],"restricted")
        self.decision["reports"]["client"] = prior
        self.assertEqual(self.handoff(4)["reason"],"distribution restricted")
        self.assertFalse(self.wire.calls)
        self.record(good,curseforge=SCALAR)
        self.assertEqual(self.handoff(4)["reason"],"distribution restricted")
        self.record(good,curseforge=SCALAR,start="2026-12-16T00:01:00Z")
        self.handoff(2)

    def test_contradictory_distribution_summary(self):
        tape = self.scalar()
        del next(iter(tape.values()))[0]["body"]["data"]["allowModDistribution"]
        report = self.record(tape,curseforge=SCALAR,start="2026-12-16T00:01:00Z")
        self.assertEqual(report["entries"][0]["distribution"],"unknown")
        del report["reportDigest"]
        report["entries"][0]["distribution"] = "allowed"
        self.evidence.retain(report)
        self.decision["reports"]["client"] = report["reportDigest"]
        self.assertEqual(self.handoff(4)["reason"],"check distribution or checksum")

    def test_curseforge_recording_and_exact_denial(self):
        self.scalar()
        self.evidence.withdrawal("curseforge",SCALAR,file="6842491",record=True)
        self.assertEqual(self.handoff(4)["reason"],"file withdrawn")
        self.assertFalse(self.wire.calls)
        self.assertFalse(self.profile.exists())

    def test_stale_offline_and_wrong_report(self):
        self.toolkit()
        record = self.decision["reports"]["client"]
        self.spec["profile"] = "other"
        self.handoff(4)
        self.spec["profile"] = "demo"
        path = self.evidence.local/"reports"/(record+".json")
        changed = read(path)
        changed["simulation"] = False
        self.evidence.retain(changed)
        self.decision["reports"]["client"] = changed["reportDigest"]
        self.handoff(4)
        self.decision["reports"]["client"] = record
        path.write_bytes(b"{}")
        self.handoff(4)
        self.assertFalse(self.wire.calls)

    def test_server_check_cannot_disappear_on_update(self):
        self.spec["sides"]["server"] = fixtures.section("chibi")
        self.decision["checks"]["server"] = ["join"]
        self.manual("4.0")
        file,_ = self.build("chibi","1",side="server")
        self.ingest(file)
        self.decision["base"] = self.activate(self.handoff())
        del self.spec["sides"]["server"]
        del self.decision["checks"]["server"]
        self.handoff(4)
        self.decision["checks"]["server"] = ["join"]
        report = self.handoff()
        self.assertTrue(any(c.get("id")==file["id"] and c["after"] is None for c in report["changes"]))

    def test_private_expiry(self):
        pair = grants.Grants()
        pair.setUp()
        self.addCleanup(pair.doCleanups)
        pair.call(grants.SENDER,"grant")
        plan = pair.call(grants.RECIPIENT,"plan")["preview"]
        pair.call(grants.RECIPIENT,"lock","--approve",plan["proposalDigest"],"--base","none")
        before = snapshot(pair.b)
        with patch("grants.time.time",return_value=pair.rule["expires"]):
            pair.call(grants.RECIPIENT,"plan",code=3)
            pair.call(grants.RECIPIENT,"lock","--approve",plan["proposalDigest"],
                      "--base",plan["proposalDigest"],code=3)
        self.assertEqual(snapshot(pair.b),before)
        self.assertFalse(pair.wire.calls)

    def test_keyless_manual_import_and_offline_replay(self):
        self.client.update(fixtures.section("had-enough-items",stage="replay"))
        file,data = self.build("had-enough-items","4.0")
        project = self.case.projects["had-enough-items"]["sources"]["curseforge"]
        route = dict(provider="curseforge",project=project,file=500)
        file["source"] = "500"
        self.client["scope"]["state"]["had-enough-items"]["pin"].update(
            file="500",provider="curseforge",project=project)
        self.arts[file["id"]]["source"] = public_source(route)
        self.policy.write_bytes(canonical(dict(schema=1,artifacts=self.arts)))
        self.handoff(4)
        self.ingest(dict(file,source=public_source(route)))
        report = self.handoff()
        self.assertEqual(report["selection"]["artifacts"][file["id"]]["sha256"],
                         hashlib.sha256(data).hexdigest())
        self.activate(report)
        self.assertFalse(self.wire.calls)

    def test_explicit_update_requires_unchanged_base_and_checks(self):
        self.manual("4.0")
        original = self.activate(self.handoff())
        self.manual("4.1")
        self.assertEqual(self.handoff(4)["reason"],"stale base")
        self.decision["base"] = original
        self.decision["checks"]["client"] = []
        self.handoff(4)
        self.assertEqual(read(self.profile/"current.json")["revision"],original)

    def test_removed_explicit_server_input_needs_checks(self):
        file,_ = self.manual("4.0")
        explicit = dict(file,targets=["server/mods/original.jar"])
        self.req.write_bytes(canonical(dict(schema=1,minecraft="1.12.2",loader="forge",
                                            profile="demo",purpose="integration",inputs=[explicit])))
        original = self.commit()
        self.decision["base"] = original
        self.handoff(4)
        self.decision["checks"]["server"] = ["join"]
        updated = self.handoff()
        self.assertTrue(any(c["section"]=="placements" for c in updated["changes"]))
        self.assertEqual(read(self.profile/"current.json")["revision"],original)

    def test_private_handoff_redacts_both_outcomes(self):
        pair = grants.Grants()
        pair.setUp()
        self.addCleanup(pair.doCleanups)
        pair.call(grants.SENDER,"grant")
        self.client.update(fixtures.section("chibi"))
        file,_ = self.build("chibi","1")
        info = self.case.info[file["sha256"]]
        art = pair.art
        file.update(art,id=grants.KEY,targets=["client/mods/"+grants.NAME])
        info.update(sha256=art["sha256"],bytes=art["bytes"])
        self.client["scope"]["state"]["chibi"]["pin"].update(
            file=art["source"],version=art["version"],sha256=art["sha256"])
        self.specfile.write_bytes(canonical(self.spec))
        self.reviewfile.write_bytes(canonical(self.decision))
        self.info.write_bytes(canonical([info]))
        args = ["--request",str(self.specfile),"--review",str(self.reviewfile),
                "--inspection",str(self.info),"--policy",str(pair.policies[grants.RECIPIENT]),
                "--project",str(pair.b),"--shared",str(pair.shared)]
        before = snapshot(pair.root)
        for delta,code in [(-10,0),(0,4)]:
            out,err = io.StringIO(),io.StringIO()
            with patch("grants.time.time",return_value=pair.rule["expires"]+delta), \
                    redirect_stdout(out), redirect_stderr(err):
                actual = catalog_handoff.main(args)
            pair.clean_output(out.getvalue()+err.getvalue())
            self.assertEqual(actual,code,out.getvalue())
            self.assertFalse(json.loads(out.getvalue()).get("managerRequest"))
            self.assertEqual(snapshot(pair.root),before)
