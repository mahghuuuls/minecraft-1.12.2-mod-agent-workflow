"""Pure decision-scoped reporting. Local observations never confer authority."""
from catalog_compare import compare, manual_conflict, timestamp, validate_release
from catalog_identity import Inventory, project_facts
from catalog_scope import select, STAGES
from model import array, digest, fields, identifier, require


def validate_manual(record, entry):
    """Read local evidence only. A claimed match does not create an import receipt."""
    project = entry["sources"].get("curseforge")
    pin = record.get("pin", {})
    if "provider" in pin or "project" in pin:
        require(project and pin.get("provider") == "curseforge" and
                type(pin.get("project")) is int and pin["project"] == project and
                pin["file"].isascii() and pin["file"].isdigit() and int(pin["file"]) > 0,
                "invalid file association")
    if "pageReview" in record:
        page = record["pageReview"]
        fields(page, ["actor", "page", "checked", "coverage", "file", "version"])
        identifier(page["actor"])
        identifier(page["version"])
        timestamp(page["checked"])
        require(project and type(page["file"]) is int and page["file"] > 0
                and page["coverage"] in ("file", "partial", "listing")
                and page["page"] == project_facts(entry)["page"], "invalid page review")
    if "localFile" in record:
        file = record["localFile"]
        fields(file, ["project", "file", "sha256", "checked", "actor"])
        require(project and type(file["project"]) is int and project == file["project"]
                and type(file["file"]) is int and file["file"] > 0, "wrong file project")
        timestamp(file["checked"])
        identifier(file["actor"])
        digest(file["sha256"])


def validate_state(record, entry):
    fields(record, [], ["pin", "installed", "observed", "previous", "failure", "minimum",
                        "installedAt", "observedAt", "failedAt", "releases", "pageReview", "localFile"])
    for event in ("installed", "observed", "failed"):
        date = event + "At"
        if date in record:
            require(("failure" if event == "failed" else event) in record, "unmatched evidence")
            timestamp(record[date])
    for key in ("installed", "observed", "minimum"):
        if key in record:
            identifier(record[key])
    if "pin" in record:
        pin = record["pin"]
        fields(pin, ["version", "file", "sha256"], ["provider", "project"])
        identifier(pin["version"])
        identifier(pin["file"])
        digest(pin["sha256"])
    validate_manual(record, entry)
    if "previous" in record:
        observation = record["previous"]
        fields(observation, ["source", "checked", "version", "release", "file"], ["sha256", "published"])
        if "published" in observation:
            require(timestamp(observation["published"]) <= timestamp(observation["checked"]),
                    "publication follows observation")
        timestamp(observation["checked"])
        for key in ("source", "version", "release", "file"):
            identifier(observation[key])
        if "sha256" in observation:
            digest(observation["sha256"])
    if "failure" in record:
        require(record["failure"] in ("unavailable", "restricted", "incomplete", "timeout"),
                "unknown source outcome")
    for item in array(record.get("releases", [])):
        validate_release(item)


def row(project, reason, state, request):
    finding = compare(project, state, request)
    if manual_conflict(state, []):
        finding = dict(finding="review", reasons=["manual-version-conflict"])
    local = {}
    if "localFile" in state:
        pin, file = state.get("pin", {}), state["localFile"]
        match = (pin.get("provider") == "curseforge" and pin["file"] == str(file["file"])
                 and pin["sha256"] == file["sha256"])
        local["manualEvidence"] = "matches-pin" if match else "unmatched"
    return dict(key=project["key"], project=project, **reason, evidence=state, **local,
                freshness="stale" if "previous" in state or "pageReview" in state else "unknown",
                sourceStatus=state.get("failure", "offline"), action=advice(project, state, request, finding),
                selection="keep-pin" if "pin" in state else "open", **finding)


def advice(project, state, request, finding, supported=None):
    if project["key"] in ("cleanroom", "forge"):
        if finding["finding"] in ("unsupported", "review", "channel-review", "retired"):
            return "review-loader-gap"
        if "candidate" in finding and finding["candidate"]["version"] != supported:
            return "requalify-recipe"
        return "confirm-release-and-verify-inputs"
    action = "review-retired" if project.get("retired") else "check-source"
    if finding["finding"] in ("review", "channel-review", "replacement", "unsupported"):
        action = "review-selection"
    if finding["finding"] == "update-available":
        action = "keep-pin-until-requested" if project["key"] == "toolkit" else "review-update"
    if request["stage"] == "replay":
        action = "verify-exact-input" if "pin" in state else "locate-original"
    return action


def check(request, document, recipes=None):
    fields(request, ["schema", "minecraft", "stage", "decision", "actor", "roots"],
           ["state", "additions", "profile", "route", "loader", "side", "requires",
            "absence", "skippedResearch", "unchanged", "includeAlpha", "simulation"])
    inventory = Inventory(document, array(request.get("additions", [])))
    require(type(request["schema"]) is int and request["schema"] == 1
            and request["minecraft"] == "1.12.2", "unsupported schema or game")
    stage = identifier(request["stage"])
    require(stage in STAGES, "unknown stage")
    identifier(request["actor"])
    identifier(request["decision"])
    profile = identifier(request.get("profile", "default"))
    for flag in ("simulation", "includeAlpha"):
        require(type(request.get(flag, False)) is bool, "expected flag")
    simulation = request.get("simulation", False)
    state = request.get("state", {})
    require(isinstance(state, dict), "expected keyed observations")
    loader = request.get("loader")
    scope = select(request, inventory)
    runtime = stage in ("setup", "packaged") and request.get("route") != "waived"
    for key, record in state.items():
        require(key in inventory.entries or key in ("cleanroom", "forge"), "unknown observation")
        validate_state(record, inventory.entries.get(key, {"sources":{}}))
        require(not record.get("releases") or (simulation and loader), "simulation only")
    entries = [row(project_facts(inventory.entries[k]), why, state.get(k, {}), request)
               for k, why in scope.items()]
    loaders = []
    if runtime:
        source = {"github":"CleanroomMC/Cleanroom"} if loader == "cleanroom" else {}
        item = row(dict(key=loader, sources=source), dict(reason="runtime", parents=[]),
                   state.get(loader, {}), request)
        supported = (recipes or {}).get(loader, {}).get("version")
        item["recipeVersion"] = supported
        item["action"] = advice(item["project"], item["evidence"], request, item, supported)
        loaders.append(item)
    skipped = sorted(state.keys() - scope.keys() - {r["key"] for r in loaders})
    return dict(schema=1, minecraft="1.12.2", mode="offline", simulation=simulation, stage=stage,
                actor=request["actor"], decision=request["decision"], profile=profile,
                route=request.get("route", "isolated"), side=request.get("side", "client"),
                loader=loader, entries=entries, loaders=loaders, outsideScope=skipped,
                count=len(entries), fresh=0, exitCode=2 if entries or loaders else 0)


def summary(report):
    rows = report["entries"] + report["loaders"]
    pins = sum("pin" in r["evidence"] for r in rows)
    stale = sum(r["freshness"] == "stale" for r in rows)
    def failed(item):
        if item.get("listings"):
            return any(not source["complete"] for source in item["listings"])
        return "failure" in item["evidence"]

    failures = sum(failed(r) for r in rows)
    mode = "Offline simulation" if report["simulation"] else "Offline review"
    def plural(count, noun):
        return f"{count} {noun}" + ("s" if count != 1 else "")

    lines = [f"{mode} of {plural(report['count'], 'project')} and {plural(len(report['loaders']), 'loader')}.",
             f"{pins} pinned, {stale} with prior evidence. {plural(failures, 'source failure')}.",
             "No fresh checks. No pins changed."]
    live = report["mode"] == "online"
    if live:
        counts = report["outcomes"]
        lines = [f"Public metadata | {report['count']} projects | {report['fresh']} complete listings",
                 f"{counts.get('candidate',0)} candidates, {counts.get('manual',0)} manual, "
                 f"{counts.get('review',0)} to review, {counts.get('incomplete',0)} incomplete.",
                 f"Loaders checked separately | {report['freshLoaders']} of {len(report['loaders'])} complete. "
                 "No pins changed."]
    if report.get("reportError"):
        lines.append("Local report could not be retained. Keep the command output.")
    if report["loaders"] and not live:
        label = f"{report['stage']} {report['loader']} {report['side']}"
        lines.append(f"Latest release unconfirmed for the {label} profile. Resolve before use.")
    for i, item in enumerate(rows, 1):
        if (not live and not item.get("history") and not item.get("storageIssues")
                and item["reason"] != "runtime" and item["finding"] == "no-listing"
                and not failed(item) and not item.get("listings") and not item.get("manualEvidence")
                and "pageReview" not in item["evidence"]):
            continue
        project = item["project"]
        name = project.get("name", project["key"].title()) if project.get("public", True) else f"Local entry {i}"
        result = item["finding"].replace("-", " ")
        if failed(item):
            result += ", " + item["sourceStatus"]
        action = item["action"].replace("-", " ")
        if project.get("public", True):
            current = item["evidence"].get("pin", {}).get("version")
            proposed = item.get("candidate", {}).get("version")
            if current:
                result += f", pinned {current}"
            if proposed:
                result += f", candidate {proposed}"
        if item.get("history"):
            last = item.get("historicalComparison", {}).get("candidate")
            result += (", older public observation" if live or report.get("publicHistory")
                       else ", stale simulated evidence")
            if last:
                result += " " + last["version"]
        if item.get("storageIssues"):
            result += ", " + ", ".join(item["storageIssues"])
        if item.get("verification") == "missing-trusted-sha256":
            result += ", missing trusted SHA-256"
        if item.get("distribution") == "unknown":
            result += ", distribution unverified"
        if item.get("distribution") == "restricted":
            result += ", distribution restricted"
        if item.get("manualEvidence"):
            result += ", local evidence " + item["manualEvidence"].replace("-", " ")
        if "manual-version-conflict" in item.get("reasons", []):
            result += ", manual version conflict"
        if "pageReview" in item["evidence"] and project.get("public", True):
            page = item["evidence"]["pageReview"]
            result += (f", previous page review {page['coverage']} "
                       f"(file {page['file']}, {page['version']}, {page['checked']})")
        if live and item["outcome"] == "manual":
            result = ("manual review required" if item["finding"] == "no-listing" else result)
            if item.get("history"):
                result += ", prior evidence retained"
        for source in item.get("listings", []):
            if "retrySeconds" in source:
                result += f", retry in {source['retrySeconds']}s"
        if "page" in project and project.get("public") and (failed(item) or item.get("outcome") == "manual"):
            prior = max((item["evidence"][kind] for kind in ("pageReview","previous")
                         if kind in item["evidence"]), key=lambda item:timestamp(item["checked"]), default=None)
            if prior:
                result += f", last observed {prior['version']}"
            action = action.replace("-", " ") + " | " + project["page"]
        lines.append(f"{name} | {result} | {action}")
    if rows:
        lines.append("Review the detailed evidence before using any version.")
    return "\n".join(lines)
