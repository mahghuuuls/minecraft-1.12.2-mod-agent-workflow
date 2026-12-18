from collections import Counter
import copy
import json
from pathlib import Path
import sys
import unittest

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from catalog_identity import Inventory
from catalog_report import check
from local import read


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.data = read(TOOL / "catalog_data" / "projects.json")
        self.request = read(TOOL / "examples" / "catalog.json")

    def test_public_export(self):
        inventory = Inventory(self.data)
        entries = list(inventory.entries.values())
        self.assertEqual(Counter(e["role"] for e in entries),
                         dict(recipe=3, launcher=1, provider=2, fixture=19))
        self.assertEqual({e["sources"]["curseforge"] for e in entries},
                         {1643535,910715,460609,1214490,870276,1154099,232131,633806,692142,
                          1005815,1220460,557549,253449,1085598,262366,419286,461660,1409147,
                          556777,873867,1235372,1064321,225781,705000,871198})
        self.assertEqual(inventory.entries["fugue"]["sources"]["modrinth"], "vylTACsh")
        self.assertTrue(inventory.entries["flare"]["plugin"].endswith(".FlarePlugin"))
        self.assertFalse(inventory.entries["flare"]["provides"])
        self.assertEqual(inventory.entries["tellme"]["artifact"], "review")
        for alias, key in [("jei", "had-enough-items"), ("WAILA", "hwyla"),
                           ("loliasm", "chibi"), ("xporbclump", "fixeroo")]:
            self.assertEqual(inventory.resolve("alias:"+alias), key)
        for value in ("installedFile", "manifestFile", ".jar", ".zip", "sha256", "Users"):
            self.assertNotIn(value, json.dumps(self.data))

    def test_local_alternative_and_ambiguous_alias(self):
        local = dict(key="extra", name="Private Example", role="fixture", provides=["jei"],
                     sources={}, loader="unknown", side="unknown", artifact="review", channel="stable")
        inventory = Inventory(self.data, [local])
        self.assertEqual(len(inventory.audit()), 25)
        def exported(view):
            return json.dumps([view.entries[item["key"]] for item in view.audit()], sort_keys=True)
        public = exported(inventory)
        self.assertEqual(public, exported(Inventory(self.data)))
        self.assertNotIn("Private Example", public)
        self.assertNotRegex(public, r"[A-Za-z]:[/\\]|\\\\|\x22/")
        self.assertFalse(inventory.entries["extra"]["public"])
        with self.assertRaises(ValueError):
            inventory.resolve("alias:jei")
        with self.assertRaises(ValueError):
            Inventory(self.data).resolve("extra")
        result = check(dict(self.request, additions=[local],
                            roots=[dict(key="extra", reason="fixture")], state={}), self.data)
        self.assertFalse(result["entries"][0]["project"]["public"])
        for conflict in (dict(key="toolkit"), dict(sources={"curseforge":1643535,"slug":"new"}),
                         dict(sources={"github":"MAHGHUUULS/agent-test-toolkit"}),
                         dict(sources={"modrinth":"vylTACsh"})):
            with self.subTest(conflict=conflict), self.assertRaises(ValueError):
                Inventory(self.data, [{**local, **conflict}])

    def test_audit_with_failure_and_recipe_scope(self):
        report = check(dict(self.request, stage="audit", roots=[]), self.data)
        rows = {r["key"]:r for r in report["entries"]}
        self.assertEqual(len(report["entries"]), len(rows))
        self.assertEqual(len({r["project"]["sources"]["curseforge"] for r in rows.values()}), 25)
        self.assertEqual(rows["gnetum"]["sourceStatus"], "unavailable")
        self.assertEqual(report["loaders"], [])
        recipes = read(TOOL / "recipes.json")
        for loader in ("cleanroom", "forge"):
            supported = {k for k,r in rows.items() if r["project"]["role"] == "recipe"
                         and r["project"]["loader"] in (loader, "both")}
            self.assertEqual(supported, set(recipes[loader]["mods"]))
            self.assertTrue(all(rows[k]["project"]["side"] == "both" for k in supported))
        self.assertEqual(rows["hwyla"]["project"]["loader"], "unknown")

    def test_retirement_and_rename(self):
        prior = copy.deepcopy(self.request)
        entry = self.data["entries"][0]
        entry.update(name="New name", aliases=["old-tool"], retired=True)
        self.request["roots"][0]["key"] = "alias:old-tool"
        row = check(self.request, self.data)["entries"][0]
        self.assertEqual(row["key"], "toolkit")
        self.assertEqual(row["action"], "review-retired")
        self.assertEqual(row["evidence"]["pin"], prior["state"]["toolkit"]["pin"])
        self.assertEqual(row["project"]["sources"]["curseforge"], 1643535)
        self.assertTrue(row["project"]["page"].endswith("/agent-diagnostics-toolkit"))

    def test_invalid_identity(self):
        for change in (dict(role="shader"), dict(sources={"curseforge":True,"slug":"new"}),
                       dict(key="forge"), dict(key="a/b"), dict(sources={}),
                       dict(sources={"github":"user/project/other"}), dict(pin="1.0")):
            bad = copy.deepcopy(self.data)
            bad["entries"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                Inventory(bad)
