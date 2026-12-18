import copy
import unittest

from test_catalog_github import (TOOL, TOOLKIT, command, controller, github_fixture, read)
from catalog_listing import rehearse

FUGUE = "vylTACsh"


def endpoint(project):
    return (f"https://api.modrinth.com/v2/project/{project}/version"
            "?loaders=%5B%22forge%22%5D&game_versions=%5B%221.12.2%22%5D")


def release(project=FUGUE, version="0.25.5", name="+Fugue-0.25.5"):
    files = [dict(filename=name+suffix+".jar", primary=not suffix, size=100 if not suffix else 250,
                  hashes=dict(sha512=("d" if suffix else "a")*128, sha1=("e" if suffix else "b")*40))
             for suffix in ("-dev","","-sources")]
    return dict(id="version1", project_id=project, status="listed", version_type="release",
                game_versions=["1.12.2"], loaders=["forge"], version_number=version,
                date_published="2026-12-08T12:30:00Z", files=files)


class ModrinthTests(unittest.TestCase):
    def setUp(self):
        self.request = dict(schema=1, minecraft="1.12.2", decision="fixture", actor="local",
                            stage="setup", loader="cleanroom", roots=[])
        self.grant = controller(modrinth=FUGUE)
        self.item = release()
        self.url = endpoint(FUGUE)
        self.tape = {self.url:[dict(status=200, body=[self.item])]}

    def check_fugue(self):
        report, _ = command(self.request, self.grant, self.tape)
        self.assertEqual(report["calls"],[dict(url=self.url,method="GET",headers={"Accept":"application/json"})])
        self.assertEqual(report["fresh"],0)
        return next(row for row in report["entries"] if row["key"]=="fugue")

    def test_primary_and_digests(self):
        row = self.check_fugue()
        self.assertEqual(row["candidate"]["release"],"version1")
        self.assertEqual(row["candidate"]["files"],[dict(file="+Fugue-0.25.5.jar", role="primary",
                                                        bytes=100,sha512="a"*128,sha1="b"*40)])
        self.assertEqual(row["verification"], "missing-trusted-sha256")
        self.assertEqual(row["coverage"], "single-source")
        self.assertNotIn("sha256",row["candidate"]["files"][0])

    def test_compatibility_and_association(self):
        for change,expected in [(dict(game_versions=["other"]),"unsupported"),
                                (dict(loaders=["unsupported"]),"unsupported"),
                                (dict(status="draft"),"unsupported"),
                                (dict(version_number="0.25.6"),"review")]:
            self.tape[self.url][0]["body"] = [dict(self.item,**change)]
            row = self.check_fugue()
            self.assertEqual(row["finding"],expected)
            self.assertNotIn("candidate",row)
        self.tape[self.url][0]["body"] = [dict(self.item, project_id="wrong")]
        self.assertEqual(self.check_fugue()["sourceStatus"],"wrong-project")
        self.tape[self.url][0]["next"] = "unexpected"
        self.assertEqual(self.check_fugue()["sourceStatus"],"incomplete-page")

    def test_bad_primary(self):
        for flags in ((False,False,False),(True,True,False),(False,False,True)):
            for file,flag in zip(self.item["files"],flags):
                file["primary"] = flag
            row = self.check_fugue()
            self.assertEqual(row["finding"],"review")
            self.assertIn("primary-ambiguous", row["reasons"])
            self.assertNotIn("candidate",row)
        self.item["files"][1]["primary"] = True
        self.item["files"][2]["primary"] = False
        self.item["files"][1]["hashes"]["sha512"]="bad"
        self.assertEqual(self.check_fugue()["sourceStatus"],"invalid-listing")

    def test_mixed_history_and_loader_evidence(self):
        old = release(version="0.19.2",name="+Fugue-0.19.2")
        old.update(id="old", date_published="2026-01-01T00:00:00Z")
        old["files"][0]["primary"] = True
        old["files"][1]["primary"] = False
        self.tape[self.url][0]["body"].insert(0,old)
        row = self.check_fugue()
        raw = row["listings"][0]["releases"]
        self.assertTrue(all(i["loader"]=="forge" for i in raw))
        self.request.update(loader="forge",roots=[dict(key="fugue",reason="support")])
        other = self.check_fugue()
        self.assertEqual(raw, other["listings"][0]["releases"])
        self.assertNotIn("candidate", other)
        self.request.update(loader="cleanroom",roots=[])
        self.assertEqual(row["candidate"]["publisherLoader"],"forge")
        self.assertEqual(row["candidate"]["loader"],"cleanroom")
        self.assertEqual(row["excluded"],[dict(release="old",reason="primary-ambiguous")])
        old.update(version_number="0.26.0",date_published="2026-12-12T01:00:00Z")
        self.assertNotIn("candidate", self.check_fugue())
        old["files"][0]["primary"] = False
        old["files"][1]["primary"] = True
        self.assertIn("artifact-review",self.check_fugue()["reasons"])

    def test_republished_version(self):
        other = copy.deepcopy(self.item)
        other.update(id="second", date_published="2026-12-09T00:00:00Z")
        other["files"][1]["hashes"]["sha512"]="d"*128
        self.tape[self.url][0]["body"].append(other)
        row = self.check_fugue()
        self.assertEqual(row["finding"],"review")
        self.assertNotIn("candidate",row)

    def test_two_sources(self):
        # Synthetic alternate only in the disposable document.
        document = read(TOOL/"catalog_data"/"projects.json")
        recipes = read(TOOL/"recipes.json")
        entry = next(e for e in document["entries"] if e["key"]=="toolkit")
        entry["sources"]["modrinth"]="alternate"
        alternate = release("alternate","1.13.0","agenttesttoolkit-1.13.0")
        grant = controller(github=TOOLKIT,modrinth="alternate")
        tape = github_fixture(TOOLKIT,"v1.13.0")
        tape[endpoint("alternate")]=[dict(status=200,body=[alternate])]
        request = dict(self.request, roots=[dict(key="toolkit",reason="tool")],loader="forge")
        def result():
            return rehearse(request, document, recipes, grant, tape)["entries"][0]
        row = result()
        self.assertEqual(row["coverage"],"unresolved")
        self.assertNotIn("candidate",row)
        alternate["files"][1]["hashes"]["sha256"]="2"*64
        row = result()
        self.assertEqual(row["coverage"],"conflict")
        self.assertNotIn("candidate",row)
        grant["allow"].reverse()
        entry["sources"] = dict(reversed(list(entry["sources"].items())))
        self.assertEqual(row,result())
        alternate["files"][1]["hashes"]["sha256"]="1"*64
        row = result()
        self.assertEqual(row["coverage"],"corroborated")
        self.assertEqual([s["comparison"]["candidate"]["release"] for s in row["listings"]],
                         ["10","version1"])
        tape[endpoint("alternate")]=[dict(status=403)]
        row = result()
        self.assertEqual(row["coverage"],"partial")
        self.assertEqual(row["candidate"]["source"],"github")
        self.assertEqual(row["listings"][1]["status"],"denied")
        grant["allow"]=controller(github=TOOLKIT)["allow"]
        report = rehearse(request,document,recipes,grant,tape)
        self.assertTrue(all("api.github.com" in c["url"] for c in report["calls"]))
        self.assertEqual(report["entries"][0]["coverage"],"single-source")
