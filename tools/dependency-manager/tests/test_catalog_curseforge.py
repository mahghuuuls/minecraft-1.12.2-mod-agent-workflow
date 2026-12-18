
import json
import unittest

from test_catalog_github import TOOL, command, controller, read, github_fixture, TOOLKIT
from test_catalog_modrinth import endpoint, release, FUGUE
from catalog_listing import rehearse
from catalog_transport import Recording, Gap

SCALAR = 1235372
BASE = f"https://api.curseforge.com/v1/mods/{SCALAR}"
SITE = "https://www.curseforge.com/minecraft/mc-mods/scalar-legacy"


def files(index=0):
    return BASE+f"/files?gameVersion=1.12.2&modLoaderType=1&index={index}&pageSize=50"


def data(**kwargs):
    return dict(id=6842491, modId=SCALAR, gameId=432, fileName="Scalar Legacy-1.0.1.jar",
                fileDate="2026-01-01T00:00:00Z", isAvailable=True, gameVersions=["1.12.2","Forge"],
                releaseType=1, fileLength=512, hashes=[dict(algo=1,value="b"*40)],
                downloadUrl="https://PRIVATE.invalid/?secret=PRIVATE") | kwargs


def listing(item, index=0, total=1):
    return dict(status=200, body=dict(data=[item],pagination=dict(
                index=index,pageSize=50,resultCount=1,totalCount=total)))


def scalar_tape(allowed=True):
    metadata = dict(id=SCALAR,gameId=432,allowModDistribution=allowed,isAvailable=True)
    return {BASE:[dict(status=200,body={"data":metadata})],files():[listing(data())]}


def setup_case():
    return dict(schema=1, minecraft="1.12.2", decision="fixture", actor="local",stage="setup",
                loader="cleanroom",roots=[],state={"scalar":dict(
                    pin=dict(provider="curseforge",project=SCALAR, file="6842491",
                             version="1.0.1",sha256="4"*64),
                    previous=dict(source="curseforge", checked="2026-05-02T00:00:00Z",
                                  version="1.0.1", release="6842491", file="6842491"),
                    localFile=dict(actor="fixture",project=SCALAR,file=6842491,
                                   checked="2026-05-01T00:00:00Z",sha256="4"*64))})


class CurseforgeCatalog(unittest.TestCase):
    def setUp(self):
        self.req = setup_case()
        self.grant = dict(controller(curseforge=SCALAR),simulateKey=True)
        self.tape = scalar_tape()

    def run_case(self):
        result, text = command(self.req, self.grant, self.tape)
        output = json.dumps(result)+text
        self.assertNotIn("synthetic-test-key",output)
        self.assertNotIn("PRIVATE",output)
        self.assertEqual(result["fresh"],0)
        for call in result["calls"]:
            if call["url"].startswith("https://api.curseforge.com/"):
                self.assertEqual(call["headers"]["x-api-key"],"[redacted]")
            else:
                self.assertNotIn("x-api-key",call["headers"])
        return next(r for r in result["entries"] if r["key"]=="scalar"), result, text

    def test_allowed_pages_and_exact_pin(self):
        self.tape[files()] = [listing(data(id=11, gameVersions=["unsupported"]),total=2)]
        self.tape[files(1)] = [listing(data(),1,2)]
        row,report,_ = self.run_case()
        self.assertEqual([c["url"] for c in report["calls"]], [BASE,files(),files(1)])
        self.assertEqual((row["distribution"],row["pinnedFile"]), ("allowed","listed"))
        self.assertEqual(row["excluded"],[dict(release="11",reason="wrong-game")])
        asset = row["candidate"]["files"][0]
        self.assertEqual((asset["id"],asset["bytes"],asset["sha1"]),("6842491",512,"b"*40))
        self.assertEqual(row["verification"],"missing-trusted-sha256")
        self.assertEqual(row["manualEvidence"],"matches-pin")
        self.assertEqual(row["finding"],"unverified-bytes")

    def test_missing_key_and_page_review(self):
        del self.grant["simulateKey"]
        state = self.req["state"]["scalar"]
        state["pageReview"] = dict(actor="reviewer",page=SITE,checked="2026-06-01T01:00:00Z",
                                   file=6842491,version="1.0.1",coverage="partial")
        row,report,text = self.run_case()
        self.assertEqual(row["sourceStatus"],"missing-key")
        self.assertEqual(report["calls"],[])
        self.assertEqual(row["freshness"],"stale")
        self.assertEqual(row["manualEvidence"],"matches-pin")
        self.assertEqual(row["evidence"]["pageReview"]["actor"],"reviewer")
        self.assertNotIn("candidate",row)
        for expected in (SITE,"last observed 1.0.1","missing-key","partial","review official page"):
            self.assertIn(expected,text)
        state["localFile"]["sha256"]="5"*64
        self.assertEqual(self.run_case()[0]["manualEvidence"],"unmatched")
        state["localFile"]["sha256"]="4"*64
        state["localFile"]["file"]=1
        self.assertEqual(self.run_case()[0]["manualEvidence"],"unmatched")
        state["pageReview"]["page"] = SITE+"-fake"
        with self.assertRaises(ValueError):
            rehearse(self.req,read(TOOL/"catalog_data/projects.json"),read(TOOL/"recipes.json"),
                      self.grant,self.tape)

    def test_unknown_permission_and_availability(self):
        self.tape = scalar_tape(None)
        row, _, text = self.run_case()
        self.assertEqual(row["distribution"],"unknown")
        self.assertIn("distribution unverified",text)
        del self.tape[BASE][0]["body"]["data"]["allowModDistribution"]
        self.assertEqual(self.run_case()[0]["distribution"],"unknown")
        self.tape[files()] = [listing(data(isAvailable=None))]
        for project, expected_calls in ((True, 2), (None, 1)):
            if project is None:
                self.tape[files()] = [listing(data())]
            self.tape[BASE][0]["body"]["data"]["isAvailable"] = project
            row, report, _ = self.run_case()
            self.assertEqual(len(report["calls"]), expected_calls)
            self.assertEqual(row["sourceStatus"],"unknown-availability")
            self.assertNotIn("candidate",row)
            self.assertNotIn("pinnedFile",row)

    def test_restriction_survives_file_failure(self):
        for event in ([],[dict(status=403)],[dict(status=429)]):
            self.tape = scalar_tape(False)
            self.tape[files()] = event
            row, _, text = self.run_case()
            self.assertEqual(row["distribution"],"restricted")
            self.assertIn("distribution restricted", text)
            self.assertFalse(row["listings"][0]["complete"])
            self.assertNotIn("candidate",row)

    def test_page_only_and_conflicting_identity(self):
        page = dict(actor="reviewer",page=SITE,checked="2026-10-01T00:00:00Z",
                    file=6842491,version="1.0.2",coverage="file")
        state = self.req["state"]["scalar"]
        prior = state.pop("previous")
        self.req["state"]["scalar"] = dict(pageReview=page)
        self.grant["simulateKey"] = False
        for previous in (None, prior):
            if previous:
                self.req["state"]["scalar"]["previous"] = dict(previous,file="123")
            row, _, text = self.run_case()
            self.assertIn("last observed 1.0.2",text)
            self.assertIn("6842491",text)
            self.assertIn(page["checked"],text)
            self.assertEqual(row["freshness"],"stale")
            self.assertNotIn("candidate", row)
        self.grant["simulateKey"] = True
        row, _, text = self.run_case()
        self.assertNotIn("candidate",row)
        self.assertEqual(row["finding"], "review")
        self.assertIn("manual-version-conflict",row["reasons"])
        self.assertIn("manual version conflict",text)

    def test_distribution_and_file_access(self):
        self.tape = scalar_tape(False)
        row,report,text = self.run_case()
        self.assertIn("distribution restricted",text)
        self.assertEqual(row["sourceStatus"],"listed")
        self.assertEqual(row["manualEvidence"],"matches-pin")
        self.assertEqual(row["distribution"],"restricted")
        self.assertEqual([c["url"] for c in report["calls"]],[BASE,files()])
        self.tape[files()] = [listing(data(isAvailable=False))]
        row = self.run_case()[0]
        self.assertEqual(row["pinnedFile"],"file-unavailable")
        self.assertNotIn("candidate",row)

    def test_restrictions_and_partial_results(self):
        for status,expected in [(302,"redirect-refused"),(401,"denied"),(403,"denied"),(429,"throttled")]:
            self.tape = {BASE:[dict(status=status,body="PRIVATE",retryAfter=5)]} if status==429 else {
                BASE:[dict(status=status,body="PRIVATE")]}
            row,report,_ = self.run_case()
            self.assertEqual(row["sourceStatus"],expected)
            self.assertEqual([c["url"] for c in report["calls"]],[BASE])
            self.assertEqual(row["manualEvidence"],"matches-pin")
        self.tape = scalar_tape()
        self.tape[files()] = [listing(data(),total=2)]
        self.assertEqual(self.run_case()[0]["sourceStatus"],"missing-response")
        for bad,reason in [(listing(data(),1,2),"duplicate-id"),
                           (listing(data(id=2),1,3),"invalid-pagination"),
                           (listing(data(id=2),0,2),"invalid-pagination"),
                           (listing(data(id=2,modId=22),1,2),"wrong-project")]:
            self.tape[files(1)] = [bad]
            row = self.run_case()[0]
            self.assertEqual(row["sourceStatus"],reason)
            self.assertNotIn("candidate",row)
        self.tape[BASE][0]["body"]["data"]["id"]=22
        self.assertEqual(self.run_case()[0]["sourceStatus"],"wrong-project")

    def test_scoped_alternate_and_independent_providers(self):
        self.req["roots"]=[dict(key="toolkit",reason="tool")]
        self.grant["allow"] += controller(curseforge=1005815,modrinth=FUGUE,github=TOOLKIT)["allow"]
        first = "https://api.curseforge.com/v1/mods/1005815"
        self.tape.update({first:[dict(status=429,retryAfter=8)],
                          endpoint(FUGUE):[dict(status=200,body=[release()])]})
        self.tape.update(github_fixture(TOOLKIT,"v1.13.0"))
        row,report,_ = self.run_case()
        self.assertEqual(row["sourceStatus"],"throttled")
        self.assertEqual(row["listings"][0]["attempts"],0)
        self.assertNotIn(BASE,[c["url"] for c in report["calls"]])
        entries = {r["key"]:r for r in report["entries"]}
        self.assertEqual(entries["fugue"]["coverage"],"partial")
        self.assertEqual(entries["fugue"]["candidate"]["source"],"modrinth")
        self.assertEqual(entries["toolkit"]["candidate"]["source"],"github")
        self.assertEqual(len(report["calls"]),4)

    def test_no_real_key_input_or_other_host(self):
        for value in ("PRIVATE",1,None):
            with self.assertRaises(ValueError):
                Recording(dict(self.grant,simulateKey=value),{},self.req)
        client = Recording(self.grant,{},self.req)
        with self.assertRaisesRegex(Gap,"invalid-route"):
            client.get("curseforge", SCALAR, "https://example.invalid")
        self.assertFalse(client.calls)
