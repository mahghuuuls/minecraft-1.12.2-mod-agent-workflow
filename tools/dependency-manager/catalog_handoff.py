"""Read-only rehearsal of an exact catalog selection against the project manager."""
import argparse
import json
from pathlib import Path
import sys

TOOL = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOL))
from catalog_cache import Evidence
from catalog_compare import reconcile
from catalog_graph import translate
from inspection import inspections
from local import bindings, read
from manager import plan
from model import array, digest, fields, fingerprint, identifier, require
from sources import public_source
from storage_io import Approval, checked
from store import Store


def recorded_choice(evidence, key, scope, reference):
    """Only a complete scoped recording that still matches local history can be rehearsed."""
    path = evidence.local / "reports" / (digest(reference) + ".json")
    require(checked(path), "missing report")
    report, actual = read(path, with_digest=True)
    require(actual == reference and report["simulation"] is True and
            all(report[k] == scope[k] for k in ("minecraft", "stage", "decision", "actor",
                                                "loader", "profile", "side", "route")), "wrong report")
    rows = [r for r in report["entries"] if r["key"] == key]
    require(len(rows) == 1, "missing selection")
    row = rows[0]
    require(not row.get("acquisitionBlocked") and not row.get("storageIssues")
            and row.get("coverage") in ("single-source", "corroborated")
            and row["finding"] in ("first-choice", "update-available", "matches-pin", "unverified-bytes")
            and "candidate" in row, "unresolved publication")
    for listing in array(row["listings"]):
        require(listing["project"] == row["project"]["sources"][listing["provider"]], "wrong project")
        require(listing["complete"] and listing["status"] == "listed"
                and listing.get("retention") == "published", "incomplete observation")
        _, latest = evidence.history(listing["provider"], listing["project"]).current()
        require(latest and all(latest.get(k) == listing.get(k) for k in
                              ("at", "releases", "distribution")), "superseded observation")
    decision, coverage = reconcile(row["project"], row["evidence"], scope, row["listings"],
                                   read(TOOL/"recipes.json"))
    require(coverage == row["coverage"] and decision.get("candidate") == row["candidate"]
            and decision["finding"] == row["finding"], "changed release decision")
    return row


def source_identity(provider, project, file_id):
    require(isinstance(file_id, str) and file_id.isascii() and file_id.isdecimal()
            and str(int(file_id)) == file_id and int(file_id) > 0, "invalid publisher file")
    if provider == "github":
        owner, repo = project.split("/")
        return public_source(dict(provider=provider, owner=owner, repository=repo, asset=int(file_id)))
    require(provider == "curseforge", "manual import required")
    return public_source(dict(provider=provider, project=project, file=int(file_id)))


def check_missing(evidence, row, scope, reference, art):
    """A release can contradict the controller's choice. It cannot grant permission."""
    entry = row["project"]
    require(entry["public"] and art["visibility"] == "public" and art["basis"] != "manual",
            "manual import required")
    recorded = recorded_choice(evidence, entry["key"], scope, reference)
    require(recorded["project"] == entry, "changed catalog identity")
    choice = recorded["candidate"]
    provider = choice["source"]
    project = entry["sources"][provider]
    version = choice["version"].removeprefix("v") if provider == "github" else choice["version"]
    require(len(choice["files"]) == 1 and version == art["version"], "wrong build")
    asset = choice["files"][0]
    require(asset["role"] == "primary" and asset["bytes"] == art["bytes"] and
            source_identity(provider, project, asset["id"]) == art["source"], "wrong source")
    if provider == "curseforge":
        require(evidence.distribution(project) != "restricted", "distribution restricted")
        listing = [r for r in recorded["listings"] if r["provider"] == provider]
        require(len(listing) == 1 and listing[0].get("distribution") == "allowed"
                and recorded.get("distribution") == "allowed" and asset.get("sha1") and
                art.get("upstream") == dict(algorithm="sha1", value=asset["sha1"]),
                "check distribution or checksum")
        require(not evidence.withdrawal(provider, project, file=asset["id"], remember=False),
                "file withdrawn")
    if "sha256" in asset:
        require(asset["sha256"] == art["sha256"], "publisher digest differs")
    for name in ("github", "curseforge", "modrinth"):
        if name in entry["sources"]:
            require(not evidence.withdrawal(name, entry["sources"][name], remember=False),
                    "project withdrawn")


def review(spec, decision, reports, store, evidence):
    fields(decision, ["schema", "base", "reason", "checks", "reports"])
    require(type(decision["schema"]) is int and decision["schema"] == 1, "unknown review schema")
    identifier(decision["reason"])
    request, scopes, projects, issues = translate(spec, read(TOOL/"catalog_data/projects.json"),
                                                  read(TOOL/"recipes.json"), inspections(reports))
    require(not issues, "unresolved provider selection")
    prior = store.current(request["profile"])
    base = prior[1] if prior else None
    require(decision["base"] == base, "stale base")
    sides = set(scopes) | (set(prior[0]["graph"]) if prior else set())
    if prior:
        require(prior[0]["recipe"] is None, "review full recipe separately")
        sides.update(p["side"] for p in prior[0]["placements"] if p["side"] in ("client", "server"))
    fields(decision["checks"], sides)
    fields(decision["reports"], [], scopes)
    for checks in decision["checks"].values():
        require(array(checks) and all(identifier(name) for name in checks), "name affected tests")
    rows = {}
    for side, graph in request["graph"].items():
        entries = {r["key"]:r for r in scopes[side]["entries"]}
        for candidate in graph["candidates"]:
            file = candidate["file"]
            key = file["id"]
            row = entries[projects[key]]
            pin = row["evidence"].get("pin")
            require(pin, "missing reviewed pin")
            # The catalog keeps a numeric CurseForge ID. Only the manager takes this fingerprint.
            if pin.get("provider") == "curseforge":
                file["source"] = source_identity("curseforge", pin["project"], pin["file"])
            store.approved(key, file)
            rows[key] = (side, row)
    result = plan(request, store.roots, reports, prior, update=bool(prior), store=store)
    preview = result["preview"]
    require(not any(p["reason"] == "pack input unavailable" for p in result["findings"]),
            "pack input unavailable")
    require(all(p["code"] == 2 and p["reason"] == "missing receipt" for p in result["findings"]),
            "unresolved manager findings")
    require(set(rows) == set(preview["proposal"]["artifacts"]), "incomplete selection")
    pending = []
    for item in result["inputs"]:
        if not item["hit"]:
            key = item["id"]
            side, row = rows[key]
            require(request["purpose"] != "pack" and scopes[side]["stage"] != "replay",
                    "restore original before replay")
            check_missing(evidence, row, scopes[side], decision["reports"].get(side), store.approved(key))
            pending.append(key)
    store.check_policy()
    current = store.current(request["profile"])
    require((current[1] if current else None) == base, "base changed")
    return dict(status="missing-receipts" if pending else "reviewable", pending=pending,
                baseDigest=base, requestDigest=result["requestDigest"], changes=preview["changes"],
                proposalDigest=None if pending else preview["proposalDigest"],
                reason=decision["reason"], checks=decision["checks"], managerRequest=request,
                selection=preview["proposal"],
                policyDigest=store.policy_digest, artifactPolicyDigest=fingerprint(store.entries),
                reportDigests=decision["reports"])


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ("project", "policy", "request", "review"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--shared")
    for name in ("root", "protect", "inspection"):
        parser.add_argument("--"+name, action="append", default=[])
    args = parser.parse_args(argv)
    try:
        policy = read(args.policy)
        sharing = isinstance(policy, dict) and "sharing" in policy
        store = Store(args.project, policy, bindings(args.root), args.shared, args.protect, args.policy)
        evidence = Evidence(args.project, args.shared, args.protect)
        report = review(read(args.request), read(args.review), [read(p) for p in args.inspection],
                        store, evidence)
        if sharing:
            # The ordinary manager owns the redacted named-grant review.
            report = dict(status=report["status"], useManagerReview=True)
        code = 2 if report["status"] == "missing-receipts" else 0
    except (ValueError, OSError, KeyError, TypeError, RecursionError, OverflowError) as error:
        code = 3 if isinstance(error, Approval) else 4
        safe = {"stale base", "base changed", "superseded observation", "incomplete observation",
                "unresolved publication", "missing report", "missing reviewed pin", "wrong report",
                "project withdrawn", "file withdrawn", "wrong source", "wrong build",
                "pack input unavailable", "distribution restricted", "review full recipe separately", "manual import required",
                "publisher digest differs", "unresolved provider selection", "unresolved manager findings",
                "check distribution or checksum", "restore original before replay", "name affected tests"}
        reason = str(error) if str(error) in safe else "review local profile, evidence, policy and base"
        report = dict(status="blocked", managerRequest=None, proposalDigest=None, reason=reason)
    report.update(schema=1, exitCode=code, fresh=False, gameplayVerified=False,
                  transferredBytes=0, stagedBytes=0)
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    print(f"Offline handoff | {report['status']} | No approval or lock change.", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
