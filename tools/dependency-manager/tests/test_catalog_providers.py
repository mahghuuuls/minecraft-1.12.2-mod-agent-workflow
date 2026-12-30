"""Provider preflight through the local CLI and the unmodified manager."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
import catalog_providers
from local import read
from manager import plan


def dependency(mod, spec="", kind="required"):
    return dict(instruction=kind,modId=mod,range=spec,known=True,required=kind.startswith("required"))


def section(*keys, stage="planning"):
    reason = dict(setup="tool",packaged="input",research="required",replay="exact").get(stage,"fixture")
    scope = dict(schema=1,minecraft="1.12.2",decision="test",actor="fixture",stage=stage,
                 state={},roots=[dict(key=k,reason=reason) for k in keys])
    return dict(scope=scope,provided={},builds=[])


class Providers(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.files = self.root/"files"
        self.files.mkdir()
        self.projects = {e["key"]:e for e in read(TOOL/"catalog_data/projects.json")["entries"]}
        self.recipes = read(TOOL/"recipes.json")
        self.info = {}
        self.client = section("optinotfine")
        self.spec = dict(schema=1,profile="demo",loader="cleanroom",version="0.7.21-alpha",
                         javaMajor=25,sides=dict(client=self.client))

    def build(self,key,*deps,side="client",version="1",published=None,channel="stable",pin=False):
        spec = self.spec
        section_data = spec["sides"][side]
        project = self.projects[key]
        label = published or version
        filename = f"{key}-{label}.jar"
        data = ("fixture "+filename).encode()
        sha = hashlib.sha256(data).hexdigest()
        (self.files/filename).write_bytes(data)
        source = "file-"+sha[:16]
        file = dict(id=side+"-"+key,source=source,version=label,bytes=len(data),sha256=sha,
                    locations=["local/"+filename],targets=[side+"/mods/"+filename])
        section_data["builds"].append(dict(key=key,file=file,channel=channel,
                                            minecraft="1.12.2",loader=spec["loader"]))
        if pin:
            section_data["scope"]["state"][key]=dict(pin=dict(version=label,file=source,sha256=sha))
        mods = [dict(modId=name,version=version,dependencies=list(deps),**{"class":"test.Fixture"})
                for name in project["provides"]]
        if key in ("scalar","mixinbooter"):
            mods[0].update({"class":"","declaredOnly":True,"note":"declared in mcmod.info only"})
            section_data["builds"][-1]["pluginProvides"] = dict(sha256=sha,versions={key:version})
        manifest = {"FMLCorePlugin":project["plugin"]} if "plugin" in project else {}
        self.info[sha] = dict(sha256=sha.upper(),bytes=len(data),classesScanned=True,mods=mods,
                              manifest=manifest)
        return file

    def invoke(self,expected=0,pack=False):
        req,ins = self.root/"case.json", self.root/"inspection.json"
        req.write_text(json.dumps(self.spec), encoding="utf8")
        ins.write_text(json.dumps(list(self.info.values())),encoding="utf8")
        name = "pack" if pack else "local"
        args = ["--request",str(req),"--inspection",str(ins),"--root",name+"="+str(self.files)]
        before = {p:p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        out,err = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err), \
             patch("subprocess.Popen",side_effect=AssertionError("process")), \
             patch("socket.socket",side_effect=AssertionError("network")):
            status=catalog_providers.main(args)
        result=json.loads(out.getvalue())
        self.assertEqual(expected,status,result["findings"])
        self.assertEqual(before,{p:p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertNotIn(str(self.root),err.getvalue())
        if expected:
            self.assertIsNone(result["direct"])
            self.assertIsNone(result["managerRequest"])
        else:
            repeated = plan(result["managerRequest"],{name:self.files},[list(self.info.values())])
            self.assertFalse(repeated["findings"])
            self.assertEqual(repeated["decisions"], result["decisions"])
            for side,items in result["direct"].items():
                self.assertEqual([f["artifact"] for f in items["files"]], repeated["decisions"][side]["order"])
            self.assertFalse(result["gameplayVerified"])
        return result

    def test_known_chain_with_inspected_ranges(self):
        self.client["scope"]["requires"]={"optinotfine":["redcore","configanytime"]}
        self.client["provided"]={"configanytime":"3.0"}
        self.build("optinotfine",dependency("redcore","[0.7,)","required-after"),
                   dependency("configanytime","[3.0,)"))
        self.build("redcore",version="0.7")
        self.build("configanytime",version="3.0")
        result = self.invoke()
        self.assertEqual(result["decisions"]["client"]["order"],["client-redcore","client-optinotfine"])
        self.assertEqual(len(result["inventory"]),2)
        self.client["provided"]["configanytime"]="2.9"
        failures = self.invoke(4)["findings"]
        self.assertTrue(any("[3.0,)" in e["reason"] for e in failures))

    def test_unknown_version_and_supplied_mixin(self):
        self.client["provided"]={"mixinbooter":None}
        self.build("optinotfine",dependency("mixinbooter","[11,)"))
        self.assertEqual("unknown-version",self.invoke(4)["findings"][0]["evidence"])
        self.client["provided"]["mixinbooter"]="12.6"
        self.assertEqual(len(self.invoke()["inventory"]),1)

    def test_side_specific_inspection_and_new_requirement(self):
        server=section("optinotfine")
        self.spec["sides"]["server"]=server
        for side in ("client","server"):
            self.build("optinotfine",dependency("waila","","required-client"),
                       dependency("mixinbooter","[11,)","required-server"),side=side)
        server["provided"]={"mixinbooter":"12.6"}
        self.build("hwyla")
        result=self.invoke(2)
        self.assertEqual(result["discovery"][0]["projects"],["hwyla"])
        self.assertEqual(result["discovery"][0]["chain"],["client","optinotfine","client-optinotfine","waila"])
        self.assertEqual(result["decisions"]["server"]["order"],["server-optinotfine"])
        self.client["scope"]["requires"]={"optinotfine":["alias:waila"]}
        self.assertEqual(len(self.invoke()["inventory"]),3)

    def test_shared_parents_and_missing_intermediate(self):
        self.client["scope"]["roots"].append(dict(key="chibi",reason="fixture"))
        self.client["scope"]["requires"]={"chibi":["redcore"],"optinotfine":["redcore"]}
        self.build("chibi")
        self.build("optinotfine")
        self.assertEqual(len(self.invoke(2)["discovery"]),2)
        self.build("redcore",dependency("extra"))
        report = self.invoke(2)
        self.assertEqual({e["chain"][1] for e in report["discovery"]},{"optinotfine","loliasm"})
        self.assertTrue(all(e["chain"][-3:]==["redcore","client-redcore","extra"] and
                            e["action"]=="review-identity" for e in report["discovery"]))

    def test_cycles(self):
        self.client["scope"]["requires"]={"optinotfine":["redcore"],"redcore":["optinotfine"]}
        self.build("optinotfine",dependency("redcore"))
        self.build("redcore",dependency("optinotfine"))
        self.invoke()
        for info in self.info.values():
            info["mods"][0]["dependencies"][0]["instruction"]="required-after"
        self.assertEqual(self.invoke(4)["findings"][0]["reason"],"ordering cycle")

    def test_core_plugin(self):
        self.client.update(section("flare"))
        file=self.build("flare",version="0.9",channel="beta")
        self.invoke(4)
        self.client["scope"]["state"]["flare"]=dict(pin=dict(
            version="0.9",file=file["source"],sha256=file["sha256"]))
        direct=self.invoke()["direct"]["client"]["files"][0]
        self.assertEqual(direct["plugin"],"com.cleanroommc.flare.core.FlarePlugin")
        self.assertEqual(direct["provides"],{"core.flare":None})
        self.info[file["sha256"]]["manifest"].clear()
        self.invoke(4)

    def test_both_recipes_and_unsupported_loader(self):
        self.client.update(section("toolkit",stage="packaged"))
        self.client["provided"]={"forge":"14.23.5.2864"}
        self.build("toolkit",version="1.13.0")
        self.build("fugue",dependency("cleanroom","[0.7.3-alpha,)"),version="0.25.5")
        self.build("scalar",version="1.0.0",published="1.0.1",pin=True)
        self.client["scope"]["state"]["scalar"].update(observed="1.0.0",minimum="0.8")
        rows = self.invoke()["direct"]["client"]["files"]
        scalar = next(f for f in rows if f["project"]=="scalar")
        self.assertEqual((scalar["published"],scalar["provides"]["scalar"],scalar["observed"],
                          scalar["minimum"]),("1.0.1","1.0.0","1.0.0","0.8"))
        self.spec["version"]="0.7.22-alpha"
        self.assertIn("requalify",self.invoke(4)["findings"][0]["reason"])
        self.spec.update(loader="forge",version="14.23.5.2864",javaMajor=8)
        self.client.update(section("toolkit",stage="packaged"))
        self.build("toolkit",version="1.13.0")
        self.invoke()
        for number,code in (("1.12.0",4),("1.14",4),("1.14.0",0),("1.15.0",0),("1.16",4),("1.16.0",0),("1.17.0",0)):
            with self.subTest(toolkit=number):
                self.client.update(section("toolkit",stage="packaged"))
                self.build("toolkit",version=number)
                self.invoke(code)
        self.build("cleanroom-relauncher")
        self.build("fugue")
        self.assertEqual(self.invoke()["decisions"]["client"]["order"],["client-toolkit"])
        for key in ("cleanroom-relauncher","fugue"):
            self.client["scope"]["roots"]=[dict(key=key,reason="input")]
            self.invoke(4)

    def test_bad_inspection_and_changed_bytes(self):
        file=self.build("optinotfine")
        record=self.info[file["sha256"]]
        record["sha256"]="2"*64
        self.assertIn("inspection",self.invoke(4)["findings"][0]["reason"])
        record["sha256"]=file["sha256"]
        record["mods"][0]["modId"]="other"
        self.invoke(4)
        record["mods"][0]["modId"]="optinotfine"
        (self.files/Path(file["targets"][0]).name).write_bytes(b"wrong")
        self.invoke(5)

    def test_no_implicit_downgrade_or_alternate(self):
        self.build("optinotfine",version="1")
        self.build("optinotfine",version="2")
        self.assertIn("multiple builds", self.invoke(4)["findings"][0]["reason"])
        self.client["builds"].pop()
        self.client["scope"]["state"]["optinotfine"]=dict(pin=dict(version="2",file="new",sha256="3"*64))
        self.invoke(4)

    def test_duplicate_provider(self):
        self.client["provided"]={"configanytime":"3"}
        self.build("optinotfine")
        self.client["builds"][0]["bundled"]={"configanytime":"3"}
        self.assertEqual(self.invoke(4)["findings"][0]["reason"],"duplicate provider")

    def test_optional_absence(self):
        self.client.update(section("optinotfine",stage="research"))
        self.client["scope"]["roots"].append(dict(key="hwyla",reason="optional"))
        self.build("optinotfine",dependency("waila","[1,)","after"))
        self.invoke(2)
        self.client["scope"]["absence"]=True
        self.invoke()
        self.build("hwyla")
        self.assertEqual(len(self.invoke()["inventory"]),1)
        self.client["scope"]["absence"]=False
        self.assertEqual(len(self.invoke()["inventory"]),2)

    def test_exact_pack(self):
        self.client.update(section("optinotfine",stage="replay"))
        self.spec.update(pack="original")
        file=self.build("optinotfine",pin=True,channel="beta")
        self.invoke(4)
        file["locations"][0]=file["locations"][0].replace("local/","pack/")
        self.invoke(pack=True)
        self.invoke(3)
        (self.files/Path(file["targets"][0]).name).unlink()
        self.invoke(2,pack=True)

    def test_shared_incompatible_ranges(self):
        self.client["scope"]["roots"].append(dict(key="chibi",reason="fixture"))
        self.client["scope"]["requires"]={"chibi":["redcore"],"optinotfine":["redcore"]}
        self.build("optinotfine",dependency("redcore","[2,)"))
        self.build("chibi",dependency("redcore","[1,2)"))
        self.build("redcore",version="2")
        problems=self.invoke(4)["findings"]
        self.assertEqual({e["chain"][1] for e in problems},{"loliasm","optinotfine"})
        self.assertTrue(all(e["chain"][-1]=="redcore" for e in problems))

    def test_alternatives_require_review(self):
        scope=self.client["scope"]
        other=dict(self.projects["hwyla"],key="other",sources={})
        scope["additions"]=[other]
        self.build("optinotfine",dependency("waila"))
        hint=self.invoke(2)["discovery"][0]
        self.assertEqual(hint["projects"],["hwyla","other"])
        self.assertEqual(hint["action"],"review-identity")
        scope["requires"]={"optinotfine":["alias:waila"]}
        self.invoke(4)
        self.build("hwyla")
        scope["requires"]={"optinotfine":["hwyla","other"]}
        self.assertEqual(self.invoke(4)["findings"][0]["reason"],"competing projects")
        scope["requires"]={"optinotfine":["hwyla"]}
        self.invoke()

    def test_wrong_side_and_unverified_identity(self):
        file=self.build("optinotfine")
        target=file["targets"][0]
        file["targets"]=[target.replace("client/","server/")]
        self.invoke(4)
        file["targets"]=[target]
        record=self.info[file["sha256"]]
        record["mods"][0].update({"class":None,"note":"declared in mcmod.info only"})
        self.invoke(4)
        record["mods"][0]["class"]="test.Original"
        record["mods"].append(dict(record["mods"][0],modId="waila"))
        self.invoke(4)
        record["mods"].pop()
        self.client["builds"][0]["bundled"]={"waila":"2"}
        self.invoke(4)

    def test_absence_including_runtime_and_bundled(self):
        self.client.update(section("optinotfine",stage="research"))
        scope=self.client["scope"]
        scope["roots"].append(dict(key="alias:mixinbooter",reason="optional"))
        scope["absence"]=True
        self.build("optinotfine")
        self.client["provided"]={"mixinbooter":"12"}
        self.invoke(4)
        self.client["provided"]={}
        self.client["builds"][0]["bundled"]={"mixinbooter":"12"}
        self.invoke(4)
        self.client["builds"][0]["bundled"]={}
        self.invoke()

    def test_replay_and_publication_guards(self):
        self.client.update(section("optinotfine",stage="replay"))
        file=self.build("optinotfine")
        self.assertIn("pin",self.invoke(4)["findings"][0]["reason"])
        scope=section("optinotfine")["scope"]
        self.client["scope"]=scope
        asset=dict(file=file["source"],role="primary",sha256=file["sha256"])
        release=dict(source="example",release="one",version="2",published="2026-01-01T00:00:00Z",
                     channel="stable",minecraft="1.12.2",loader="cleanroom",side="both",files=[asset])
        scope.update(simulation=True,state={"optinotfine":dict(releases=[release])})
        self.invoke(4)
        release["version"]="1"
        self.invoke()
        asset["sha256"]="0"*64
        self.invoke(4)
        release.update(version="0.7.22-alpha",channel="alpha",
                       files=[dict(file=k,role=k) for k in ("installer","universal","metadata")])
        scope.update(stage="packaged",roots=[],includeAlpha=True,state={"cleanroom":dict(releases=[release])})
        self.build("scalar",published="1.0.1")
        self.build("fugue",version="0.25.5")
        self.assertEqual(self.invoke(4)["findings"][0]["reason"],"unsupported loader selection")

    def test_cli_handoff(self):
        self.build("optinotfine")
        before=copy.deepcopy(self.spec)
        expected=self.invoke()
        self.assertEqual(self.spec,before)
        def run(command,request):
            args=[sys.executable,"-I","-B",*command,"--request",str(self.root/request),
                  "--inspection",str(self.root/"inspection.json"),"--root","local="+str(self.files)]
            completed=subprocess.run(args,capture_output=True,check=True,timeout=30)
            return json.loads(completed.stdout)
        result=run([TOOL/"catalog_providers.py"],"case.json")
        self.assertEqual(result,expected)
        (self.root/"plan.json").write_text(json.dumps(result["managerRequest"]),encoding="utf8")
        managed=run([TOOL/"manager.py","plan"],"plan.json")
        self.assertEqual(managed["decisions"],result["decisions"])
        self.assertEqual(managed["inputs"],result["inventory"])

    def test_explicit_plugin_version(self):
        self.client["scope"]["requires"]={"optinotfine":["mixinbooter"]}
        self.build("optinotfine",dependency("mixinbooter","[11,)"))
        file=self.build("mixinbooter",version="12.6")
        build=self.client["builds"][-1]
        proof=build.pop("pluginProvides")
        self.invoke(4)
        build["pluginProvides"]=proof
        self.invoke()
        proof["sha256"]="a"*64
        self.invoke(4)
        proof["sha256"]=file["sha256"]
        proof["versions"]["mixinbooter"]="12.5"
        self.invoke(4)
        proof["versions"]["mixinbooter"]=None
        self.invoke(4)
        proof["versions"]["mixinbooter"]="12.6"
        self.info[file["sha256"]]["manifest"].clear()
        self.invoke(4)

    def test_replay_requires_original_even_if_supplied(self):
        self.client.update(section("optinotfine","configanytime",stage="replay"))
        self.client["provided"]={"configanytime":"3"}
        self.build("optinotfine",pin=True)
        self.invoke(4)

    def test_supplied_parent_paths_and_bundled(self):
        scope=self.client["scope"]
        scope["requires"]={"optinotfine":["configanytime"],"configanytime":["redcore"]}
        self.build("optinotfine",dependency("configanytime","[3,)"))
        self.client["provided"]={"configanytime":"3"}
        missing=self.invoke(2)["discovery"][0]
        self.assertEqual(missing["projectPaths"],[["optinotfine","configanytime","redcore"]])
        self.client["provided"]={}
        self.client["builds"][0]["bundled"]={"configanytime":"3"}
        self.assertEqual(self.invoke(2)["discovery"][0]["projectPaths"],missing["projectPaths"])
        self.build("redcore")
        self.invoke()
        self.client["builds"][0]["bundled"]={"configanytime":"2"}
        self.invoke(4)

    def test_invalid_client_does_not_hide_server(self):
        self.spec["sides"]["server"]=section("chibi")
        self.build("chibi",side="server")
        self.build("optinotfine",dependency("waila","unsupported"))
        for possible in (None,"alias:missing"):
            if possible:
                self.client["scope"]["requires"]={"optinotfine":[possible]}
            result=self.invoke(4)
            self.assertEqual(result["findings"][0]["chain"][0],"client")
            self.assertEqual(result["decisions"]["server"]["order"],["server-chibi"])

    def test_planning_skipped_optional(self):
        self.client["scope"]["roots"].append(dict(key="missing",reason="optional"))
        self.client["scope"]["absence"]=True
        self.build("optinotfine")
        self.invoke()

    def test_overlap_of_known_and_inspected_edges(self):
        keys=[k for k,p in self.projects.items() if p["role"]=="fixture" and p["provides"]][:13]
        self.client.update(section(keys[0]))
        self.client["scope"]["requires"]={a:[b] for a,b in zip(keys,keys[1:])}
        for parent,child in zip(keys,keys[1:]):
            self.build(parent,dependency(self.projects[child]["provides"][0],"[1,)"))
        self.build(keys[-1])
        result=self.invoke()
        self.assertEqual(len(result["inventory"]),13)
        self.assertTrue(all(len(row["paths"])==1 for row in result["direct"]["client"]["files"]))

    def test_optional_declaration_with_known_requirement(self):
        self.client["scope"]["requires"]={"optinotfine":["redcore"]}
        self.build("optinotfine",dependency("redcore","[1,)","after"))
        self.invoke(2)
        self.build("redcore")
        self.assertEqual(self.invoke()["decisions"]["client"]["order"],["client-redcore","client-optinotfine"])

    def test_review_only_artifact_and_disguised_dev(self):
        self.client.update(section("tellme"))
        file=self.build("tellme",version="1")
        self.invoke(4)
        self.client["scope"]["state"]["tellme"]=dict(pin=dict(
            version=file["version"],file=file["source"],sha256=file["sha256"]))
        self.invoke()
        self.client.update(section("optinotfine"))
        self.build("optinotfine",version="1.1-dev")
        self.invoke(4)

    def test_explanation_limit_is_side_local(self):
        keys=[k for k,p in self.projects.items() if p["role"]=="fixture" and p["provides"]][:14]
        self.client.update(section(keys[0]))
        self.client["scope"]["requires"]={k:keys[i+1:] for i,k in enumerate(keys)}
        self.spec["sides"]["server"]=section("chibi")
        self.build("chibi",side="server")
        result=self.invoke(4)
        self.assertEqual(result["findings"][0]["chain"],["client"])
        self.assertIn("path limit",result["findings"][0]["reason"])
        self.assertEqual(result["decisions"]["server"]["order"],["server-chibi"])
