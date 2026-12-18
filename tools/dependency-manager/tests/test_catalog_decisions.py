import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from catalog_report import check, summary
from local import read


def root(key, reason):
    return dict(key=key, reason=reason)


def rows(report):
    return {row["key"]:row for row in report["entries"]}


class Decisions(unittest.TestCase):
    def setUp(self):
        self.data = read(TOOL/"catalog_data"/"projects.json")
        self.recipes = read(TOOL/"recipes.json")
        self.example = TOOL/"examples"/"catalog-setup.json"
        self.setup = read(self.example)
        self.addon = dict(schema=1, minecraft="1.12.2", actor="fixture", decision="addon",
                          stage="research", loader="cleanroom", simulation=True,
                          roots=[root("hwyla","parent"),root("chibi","required"),
                                 root("optinotfine","optional")],
                          requires={"optinotfine":["redcore","configanytime"],
                                    "chibi":["mixinbooter"]},
                          state={"chibi":{"minimum":"1.0"}})

    def run_case(self, request, **changes):
        return check({**request, **changes}, self.data, self.recipes)

    def test_setup_through_cli(self):
        saved = copy.deepcopy(self.setup)
        report = self.run_case(self.setup)
        self.assertEqual(saved, self.setup)
        command = [sys.executable,"-I","-B",str(TOOL/"catalog_cli.py"),"check","--offline",
                   "--request",str(self.example)]
        run = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("Offline simulation", run.stderr)
        self.assertEqual(json.loads(run.stdout), report)
        projects = rows(report)
        self.assertEqual(set(projects), {"fugue","scalar","toolkit"})
        self.assertEqual(projects["toolkit"]["finding"], "update-available")
        self.assertEqual(projects["toolkit"]["selection"], "keep-pin")
        self.assertIn("pinned 1.11.0, candidate 1.13.0", run.stderr)
        self.assertEqual(projects["toolkit"]["evidence"]["pin"], saved["state"]["toolkit"]["pin"])
        self.assertEqual([f["file"] for f in projects["fugue"]["candidate"]["files"]],
                         ["+Fugue-0.25.5.jar"])
        self.assertEqual(projects["scalar"]["candidate"]["version"], "1.0.1")
        self.assertEqual(projects["scalar"]["evidence"]["observed"], "1.0.0")
        self.assertEqual(report["fresh"], 0)
        self.assertEqual(report["loaders"][0]["action"], "requalify-recipe")

    def test_routes(self):
        self.assertEqual(set(rows(self.run_case(self.setup, route="shared"))), {"toolkit"})
        self.assertEqual(self.run_case(self.setup, route="waived")["exitCode"], 0)
        self.assertEqual(set(rows(self.run_case(self.setup, loader="forge", state={}))), {"toolkit"})
        self.assertEqual(set(rows(self.run_case(self.setup, roots=[]))), {"fugue","scalar"})
        with self.assertRaises(ValueError):
            self.run_case(self.setup, roots=[root("cleanroom-relauncher","launcher")])
        with self.assertRaises(ValueError):
            self.run_case(self.setup, simulation=False)

    def test_packaged_alpha_and_gap(self):
        for enabled in (True, False):
            result = self.run_case(self.setup, stage="packaged", includeAlpha=enabled)
            loader = result["loaders"][0]
            self.assertEqual(loader["finding"], "first-choice" if enabled else "channel-review")
            self.assertEqual(loader["recipeVersion"], self.recipes["cleanroom"]["version"])
        del self.setup["state"]["cleanroom"]
        loader = self.run_case(self.setup, stage="packaged")["loaders"][0]
        self.assertEqual((loader["freshness"],loader["finding"]), ("unknown","no-listing"))
        self.assertEqual(loader["action"], "confirm-release-and-verify-inputs")
        report = self.run_case(self.setup, stage="packaged")
        self.assertIn("Latest release unconfirmed for the packaged cleanroom client profile", summary(report))
        self.assertIn("Cleanroom | no listing", summary(report))

    def test_incomplete_new_loader_never_falls_back(self):
        listing = self.setup["state"]["cleanroom"]["releases"]
        newer = listing[0]
        prior = dict(newer, release="earlier", version="0.7.21-alpha",
                     published="2026-12-01T00:00:00Z")
        for files in ([], newer["files"][:2], [dict(file="dev", role="dev")]):
            listing[:] = [prior, dict(newer, files=files)]
            report = self.run_case(self.setup, stage="packaged")
            item = report["loaders"][0]
            self.assertEqual(item["newestPublished"], [newer["release"]])
            self.assertNotIn("candidate", item)
            self.assertEqual(item["action"], "review-loader-gap")
            self.assertIn("review loader gap", summary(report))

    def test_scope_and_chains(self):
        result = rows(self.run_case(self.addon))
        self.assertEqual(set(result), {"hwyla","chibi","optinotfine","redcore","configanytime","mixinbooter"})
        self.assertEqual(result["redcore"]["parents"], ["optinotfine"])
        self.assertEqual(result["chibi"]["evidence"]["minimum"], "1.0")
        self.assertEqual(set(rows(self.run_case(self.addon, absence=True))),
                         {"hwyla","chibi","mixinbooter"})
        self.addon["requires"]["hwyla"] = ["mixinbooter"]
        self.addon["requires"]["mixinbooter"] = ["chibi"]
        self.assertEqual(set(rows(self.run_case(self.addon))["mixinbooter"]["parents"]), {"hwyla","chibi"})

    def test_unknown_parent_cannot_hide_required_chain(self):
        edges = self.addon["requires"]
        edges["optinotfnie"] = edges.pop("optinotfine")
        for changes in ({}, {"stage":"planning","skippedResearch":True}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "unknown requesting"):
                self.run_case(self.addon, **changes)

    def test_omitted_branch_does_not_resolve_competing_alias(self):
        extra = dict(key="extra", name="Local", provides=["jei"], loader="unknown",
                     role="fixture", artifact="primary", channel="stable", side="unknown", sources={})
        self.addon["additions"] = [extra]
        self.addon["requires"]["optinotfine"] = ["alias:jei"]
        self.assertEqual(set(rows(self.run_case(self.addon, absence=True))),
                         {"hwyla","chibi","mixinbooter"})
        self.assertEqual(self.run_case(self.addon, stage="planning")["count"], 0)
        self.assertEqual(self.run_case(self.addon, stage="setup", route="waived",
                                       roots=[root("alias:jei","tool")])["count"], 0)
        with self.assertRaisesRegex(ValueError, "competing providers"):
            self.run_case(self.addon)

    def test_minimum_pin_and_release_are_independent(self):
        pin = dict(version="1.2", file="original", sha256="4"*64)
        candidate = dict(self.setup["state"]["scalar"]["releases"][0], version="1.3")
        self.addon["state"]["chibi"].update(pin=pin, releases=[candidate])
        before = copy.deepcopy(self.addon)
        for changes in ({}, {"absence":True}, {"stage":"planning", "skippedResearch":True}):
            entry = rows(self.run_case(self.addon, **changes))["chibi"]
            self.assertEqual(entry["evidence"]["minimum"], "1.0")
            self.assertEqual(entry["evidence"]["pin"], before["state"]["chibi"]["pin"])
            self.assertEqual(entry["candidate"]["version"], "1.3")
            self.assertEqual(entry["selection"], "keep-pin")
            self.assertEqual(self.addon, before)
        carry = self.run_case(self.addon, stage="planning")
        self.assertEqual(carry["outsideScope"], ["chibi"])
        self.assertEqual(carry["count"], 0)
        self.assertEqual(self.addon, before)

    def test_planning(self):
        unchanged = self.run_case(self.addon, stage="planning")
        self.assertEqual(unchanged["count"], 0)
        self.assertEqual(unchanged["outsideScope"], ["chibi"])
        self.assertEqual(rows(self.run_case(self.addon, stage="planning", skippedResearch=True)),
                         rows(self.run_case(self.addon)))
        changed = self.run_case(self.addon, stage="planning", roots=[root("optinotfine","changed")])
        self.assertEqual(set(rows(changed)), {"optinotfine","redcore","configanytime"})
        words = self.run_case(self.addon, stage="planning", unchanged=True, roots=[], requires={})
        self.assertEqual((words["count"],words["loaders"],words["exitCode"]), (0,[],0))
        with self.assertRaises(ValueError):
            self.run_case(self.addon, stage="planning", unchanged=True)

    def test_beta_partner_and_exact_replay(self):
        release = dict(self.setup["state"]["scalar"]["releases"][0], channel="beta", version="0.7")
        self.addon["state"]["redcore"] = dict(releases=[release])
        result = self.run_case(self.addon)
        self.assertEqual(rows(result)["redcore"]["finding"], "channel-review")
        self.assertIn("Red Core", summary(result))
        self.assertNotIn("redcore", rows(self.run_case(self.addon, absence=True)))
        replay = dict(self.addon, stage="replay", roots=[root("redcore","exact")], requires={})
        self.assertEqual(rows(self.run_case(replay))["redcore"]["finding"], "missing-original")
        pin = dict(version="0.7",file="old",sha256="4"*64)
        replay["state"]["redcore"]["pin"] = pin.copy()
        item = rows(self.run_case(replay))["redcore"]
        self.assertEqual(item["finding"], "exact-pin")
        self.assertEqual(item["evidence"]["pin"], pin)
        self.assertNotIn("candidate", item)

    def test_same_version_artifacts(self):
        entry = self.setup["state"]["toolkit"]
        entry["releases"][0]["version"] = entry["pin"]["version"]
        asset = entry["releases"][0]["files"][0]
        for sha, expected in (("1"*64,"matches-pin"), ("2"*64,"replacement"), (None,"unverified-bytes")):
            if sha:
                asset["sha256"] = sha
            else:
                del asset["sha256"]
            self.assertEqual(rows(self.run_case(self.setup))["toolkit"]["finding"], expected)

    def test_artifact_and_rank_exclusions(self):
        state = self.setup["state"]["toolkit"]
        original = state["releases"][0]
        for change, expected in [
                (dict(side="server"),"unsupported"), (dict(loader="forge"),"unsupported"),
                (dict(draft=True),"unsupported"), (dict(minecraft="other"),"unsupported"),
                (dict(channel="beta"),"channel-review"), (dict(version="vLatest"),"review"),
                (dict(loader="unknown"),"review"), (dict(side="unknown"),"review"),
                (dict(files=[dict(file="src",role="sources")]),"unsupported"),
                (dict(files=original["files"]+[dict(file="two",role="primary")]),"review")]:
            with self.subTest(change=change):
                state["releases"] = [{**original, **change}]
                row = rows(self.run_case(self.setup))["toolkit"]
                self.assertEqual(row["finding"], expected)
                self.assertNotIn("candidate", row)
                self.assertTrue(row["excluded"])
        later = dict(original, release="second", published="2026-12-13T00:00:00Z")
        for version in ("1.12.0","1.13.0"):
            state["releases"] = [original, dict(later,version=version)]
            self.assertEqual(rows(self.run_case(self.setup))["toolkit"]["finding"], "review")
        state["releases"] = [dict(later,channel="beta",version="1.14.0"), original]
        row = rows(self.run_case(self.setup))["toolkit"]
        self.assertEqual(row["newestPublished"], ["second"])
        self.assertEqual(row["candidate"]["version"], "1.13.0")
