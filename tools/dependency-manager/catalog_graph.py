"""Translate one reviewed catalog scope per side into local manager input. No I/O."""
from collections import defaultdict
import re

from catalog_identity import Inventory
from catalog_report import check
from inspection import identities, read_info
from model import array, fields, finding, identifier, require, validate_input


def capabilities(entry):
    names = [identifier(name).lower() for name in entry["provides"]]
    if names:
        return names
    require(entry.get("plugin"), "no reviewed capability")
    # Internal graph identity only. Never advertise this as a loaded Forge mod.
    return ["core." + entry["key"]]


def provider_ids(inventory):
    return {name for entry in inventory.entries.values()
            if entry["public"] and entry["role"] == "provider" for name in capabilities(entry)}


def runtime(values, inventory, loader, version):
    supplied = identities(values)
    builtin = {"minecraft":"1.12.2", loader:version}
    allowed = {"forge"} | set(builtin) | provider_ids(inventory)
    require(supplied.keys() <= allowed, "unreviewed runtime capability")
    for name, value in supplied.items():
        if value is not None:
            identifier(value)
        require(name not in builtin or value == builtin[name], "inconsistent runtime")
    return {**supplied, **builtin}


def check_selection(item, build):
    file = build["file"]
    pin = item["evidence"].get("pin")
    require("manual-version-conflict" not in item.get("reasons", []), "manual version conflict")
    if pin:
        require((file["sha256"], file["version"], file["source"]) ==
                (pin["sha256"], pin["version"], pin["file"]), "build differs from pin")
        return
    require(item["project"]["artifact"] == "primary", "artifact review requires an exact pin")
    require(build["channel"] == "stable" and
            not re.search("alpha|beta|rc|snapshot|dev|sources", file["version"], re.I), "channel decision required")
    require(item["finding"] in ("no-listing", "first-choice"), "unresolved release choice")
    if "candidate" in item:
        proposal = item["candidate"]
        asset = proposal["files"][0]
        require(proposal["version"] == file["version"] and asset["file"] == file["source"]
                and all(asset[k] == file[k] for k in ("sha256", "bytes") if k in asset),
                "build differs from release choice")


def extra_providers(build, entry, inspection, mods):
    """A metadata-only ID never establishes a plugin capability on its own."""
    expected = capabilities(entry)
    if "pluginProvides" in build:
        evidence = build["pluginProvides"]
        fields(evidence, ["sha256", "versions"])
        require(entry["public"] and entry["key"] in ("scalar", "mixinbooter") and entry.get("plugin")
                and not mods and evidence["sha256"] == build["file"]["sha256"],
                "unverified plugin declaration")
        versions = identities(evidence["versions"])
        metadata = [m for m in inspection["mods"] if m.get("declaredOnly") is True]
        require(set(versions) == set(expected) and len(metadata) == 1
                and identifier(metadata[0].get("modId")).lower() == expected[0]
                and metadata[0].get("version") == identifier(versions[expected[0]]),
                "plugin evidence differs from inspection")
        return versions
    require(set(mods) == {name.lower() for name in entry["provides"]}, "inspected identity mismatch")
    return {} if entry["provides"] else {expected[0]: None}


def build_candidate(build, item, reports, side, spec, recipe, inventory):
    loader, entry = spec["loader"], item["project"]
    fields(build, ["key", "file", "minecraft", "loader", "channel"], ["bundled", "pluginProvides"])
    file = build["file"]
    validate_input(file)
    require("bytes" in file and "version" in file and file.get("locations"), "incomplete exact input")
    require(build["minecraft"] == "1.12.2" and build["loader"] == loader
            and entry["loader"] in (loader, "both", "unknown"), "wrong game or loader")
    require(entry["side"] in (side, "both", "unknown") and len(file["targets"]) == 1
            and file["targets"][0].startswith(side + "/mods/")
            and file["targets"][0].lower().endswith(".jar"), "wrong side or target")
    require(file.get("classifier","primary") == "primary", "not a runtime artifact")
    require(build["channel"] in ("stable", "alpha", "beta"), "unknown channel")
    if entry["role"] == "recipe":
        require(file["version"] in recipe["mods"].get(entry["key"], ()), "unsupported recipe input")
    check_selection(item, build)
    if "pack" in spec:
        require(all(p.startswith("pack/") for p in file["locations"]), "exact pack input required")
    inspection = reports.get(file["sha256"])
    require(inspection is not None, "missing hash-bound inspection")
    if "bytes" in inspection:
        require(inspection["bytes"] == file["bytes"], "inspection size mismatch")
    mods, declarations = read_info(inspection, side)
    plugin = entry.get("plugin")
    if plugin:
        manifest = inspection.get("manifest", {})
        require(isinstance(manifest,dict) and manifest.get("FMLCorePlugin") == plugin,
                "core plugin differs from catalog")
    extra = extra_providers(build, entry, inspection, mods)
    bundled = identities(build.get("bundled", {}))
    require(bundled.keys() <= provider_ids(inventory), "unreviewed bundled capability")
    candidate = dict(file=file, minecraft="1.12.2", loader=loader, stable=build["channel"]=="stable",
                inspect=True, provides=extra, requires=[], bundled=bundled)
    return candidate, {e["mod"].lower() for e in declarations if not e["optional"]}


def project_paths(scope):
    """Explain catalog parents even across a runtime capability with no associated file."""
    entries = {item["key"]: item for item in scope["entries"]}
    children = {key: [] for key in entries}
    pending = []
    for key, item in entries.items():
        for parent in item["parents"]:
            children[parent].append(key)
        if item["reason"] != "dependency":
            pending.append([key])
    paths = {}
    visits = 0
    while pending:
        visits += 1
        require(visits <= 4096, "catalog explanation path limit exceeded")
        path = pending.pop()
        key = path[-1]
        for label in {key, *capabilities(entries[key]["project"])}:
            paths.setdefault(label, []).append(path)
        pending.extend(path + [child] for child in children[key] if child not in path)
    return paths


def translate_side(spec, side, section, document, recipes, reports):
    """An absent build stays absent so the manager can still report every requesting path."""
    fields(section, ["scope","builds","provided"])
    request = section["scope"]
    require(isinstance(request,dict), "missing check scope")
    loader, recipe = spec["loader"], recipes[spec["loader"]]
    for key, value in (("side",side),("loader",loader),("profile",spec["profile"])):
        require(request.get(key,value) == value, "scope differs from profile")
    request = dict(request,side=side,loader=loader,profile=spec["profile"])
    pack = "pack" in spec
    require(request.get("route","isolated") == "isolated", "local isolated profiles only")
    replay = request.get("stage") == "replay"
    require(request.get("stage") != "audit" and (not pack or replay),
            "use explicit project roots and exact pack replay")
    scope = check(request,document,recipes)
    scope["projectPaths"] = project_paths(scope)
    inventory = Inventory(document,request.get("additions",[]))
    supplied = runtime(section["provided"],inventory,loader,spec["version"])
    builds = defaultdict(list)
    for build in array(section["builds"]):
        require(isinstance(build,dict), "expected build")
        builds[identifier(build.get("key"))].append(build)
    roots, candidates, pins, issues = [], {}, {}, []
    for row in scope["loaders"]:
        if (row["action"] in ("review-loader-gap", "requalify-recipe")
                or row["evidence"].get("pin", {}).get("version", spec["version"]) != spec["version"]):
            issues.append(finding(4, [side, loader], "unsupported loader selection", "requalify recipe"))
    owners, edges, required = {}, defaultdict(list), {}
    for item in scope["entries"]:
        key, entry = item["key"], item["project"]
        names = capabilities(entry)
        if item["reason"] != "dependency":
            roots.extend(dict(mod=name) for name in names)
        for parent in item["parents"]:
            edges[parent].extend(dict(mod=name) for name in names)
        for name in names:
            previous = owners.setdefault(name,key)
            if previous != key:
                issues.append(finding(4,[side,previous,key,name],"competing projects","choose one provider"))
        pin = item["evidence"].get("pin")
        if replay and not pin:
            issues.append(finding(4, [side, key], "exact replay requires a pin", "locate original"))
        if pin:
            for name in names:
                pins[name] = pin["sha256"]
        if any(name in supplied for name in names):
            if not (entry["public"] and entry["role"] == "provider" and not pin):
                issues.append(finding(4, [side, key], "runtime conflicts with selection", "review provider"))
            continue
        options = builds.get(key,[])
        if not options:
            continue
        try:
            require(not entry.get("retired") or request["stage"]=="replay", "retired source")
            require(entry["role"] != "launcher", "launcher-only input")
            require(len(options)==1, "multiple builds require review")
            candidates[key], required[key] = build_candidate(options[0], item, reports, side, spec, recipe, inventory)
        except ValueError as error:
            issues.append(finding(4,[side,key],str(error),"review exact build and inspection"))
    blocked = set()
    if request.get("absence") and (request["stage"] == "research" or request.get("skippedResearch")):
        for root in request["roots"]:
            if root["reason"] == "optional":
                ref = root["key"]
                keys = inventory.aliases.get(ref[6:].lower(), ()) if ref.startswith("alias:") else [ref]
                for key in keys:
                    if key in inventory.entries:
                        blocked.update(capabilities(inventory.entries[key]))
    embedded = {}
    dependencies = {e["key"] for e in scope["entries"] if e["reason"] == "dependency"}
    for key, candidate in candidates.items():
        for name in candidate["bundled"]:
            owner = owners.get(name)
            if (name in blocked or name in embedded or
                    (owner and (owner not in dependencies or owner in candidates or name in pins))):
                issues.append(finding(4, [side, key, name], "conflicting bundled provider", "review provider"))
            embedded[name] = key
    for name in sorted(blocked.intersection(supplied.keys() | owners.keys())):
        issues.append(finding(4, [side, name], "partner present in absence test", "review profile"))
    for parent, requirements in edges.items():
        if parent in candidates:
            host = parent
        elif set(capabilities(inventory.entries[parent])) <= supplied.keys():
            roots.extend(edge for edge in requirements if edge not in roots)
            continue
        else:
            host = embedded.get(capabilities(inventory.entries[parent])[0])
            if not host:
                continue
        # Keep the inspected range and ordering. Add only missing mandatory relationships.
        for edge in requirements:
            if edge["mod"] not in required[host]:
                candidates[host]["requires"].append(edge)
                required[host].add(edge["mod"])
    require(roots, "choose an active scope with roots")
    graph = dict(roots=roots,provided=supplied,pins=pins,candidates=list(candidates.values()))
    projects = {c["file"]["id"]:name for name,c in candidates.items()}
    require(len(projects)==len(candidates), "duplicate artifact ID")
    return graph, scope, projects, issues


def translate(spec, document, recipes, reports):
    fields(spec, ["schema","profile","loader","version","javaMajor","sides"], ["pack"])
    require(type(spec["schema"]) is int and spec["schema"] == 1, "unknown provider schema")
    profile = identifier(spec["profile"])
    loader = identifier(spec["loader"])
    require(loader in recipes, "unsupported loader")
    recipe = recipes[loader]
    require(spec["version"]==recipe["version"] and type(spec["javaMajor"]) is int
            and spec["javaMajor"]==recipe["javaMajor"], "unsupported recipe, requalify runtime")
    fields(spec["sides"], [], ["client","server"])
    require(spec["sides"], "expected at least one side")
    request = dict(schema=1, minecraft="1.12.2", profile=profile, loader=loader, inputs=[],
                   purpose="integration", graph={})
    if "pack" in spec:
        request.update(purpose="pack",pack=identifier(spec["pack"]))
    scopes, reviewed, findings = {}, {}, []
    for side,section in sorted(spec["sides"].items()):
        try:
            graph, scope, mapping, problems = translate_side(spec,side,section,document,recipes,reports)
            require(reviewed.keys().isdisjoint(mapping), "use distinct artifact IDs per side")
        except ValueError as error:
            findings.append(finding(4, [side], str(error), "review side scope"))
            continue
        request["graph"][side] = graph
        reviewed.update(mapping)
        scopes[side] = scope
        findings.extend(problems)
    return request, scopes, reviewed, findings
