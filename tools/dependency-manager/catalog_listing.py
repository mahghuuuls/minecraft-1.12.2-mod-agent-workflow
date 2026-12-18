"""Dispatch only catalog-owned public identities to publisher checks."""
from catalog_compare import reconcile, timestamp, validate_release
from catalog_curseforge import curseforge
from catalog_github import github
from catalog_modrinth import modrinth
from catalog_report import advice, check
from catalog_transport import Gap, Recording
from model import require


ADAPTERS = {"github":github, "modrinth":modrinth, "curseforge":curseforge}


def observe(client, provider, entry, *, prior=None, confirm=False):
    project = entry["sources"][provider]
    start = len(client.calls)
    client.pages = []
    result = dict(provider=provider, project=project, complete=False)
    try:
        client.check(provider, project)
        if confirm:
            if not prior:
                raise Gap("no-valid-snapshot")
            client.confirm(provider, project, prior["pages"])
            if timestamp(prior["at"]) > client.now:
                raise Gap("clock-regression")
            releases, skipped = prior["releases"], prior["excluded"]
            if "distribution" in prior:
                result["distribution"] = prior["distribution"]
            result["confirmed"] = True
        else:
            releases, skipped = ADAPTERS[provider](client, entry, result)
        for release in releases:
            validate_release(release)
            if timestamp(release["published"]) > client.now:
                raise Gap("inconsistent-date")
        result.update(complete=True, status="listed", releases=releases, excluded=skipped)
    except Gap as exc:
        result["status"] = str(exc)
    except (KeyError, TypeError, ValueError, RecursionError, OverflowError):
        result["status"] = "invalid-listing"
    result["attempts"] = len(client.calls) - start
    result["at"] = client.now.isoformat().replace("+00:00", "Z")
    if provider in client.retry_after:
        result["retrySeconds"] = client.retry_after[provider]
    return result


def rehearse(request, document, recipes, access, tape, *, storage=None, confirm=False):
    report = check(request, document, recipes)
    require(request.get("loader") and request["stage"] != "replay", "select a listing profile")
    require(not any("releases" in v for v in request.get("state", {}).values()),
            "separate supplied and recorded listings")
    client = Recording(access, tape, request)
    report.update(simulation=True, calls=client.calls)
    return resolve(report, request, recipes, storage, client, confirm)


def apply_listings(row, request, recipes, results):
    entry = row["project"]
    decision, coverage = reconcile(entry, row["evidence"], request, results, recipes)
    status = results[0]["status"] if len(results) == 1 else coverage
    action = advice(entry, row["evidence"], request, decision, row.get("recipeVersion"))
    row.update(**decision, listings=results, coverage=coverage, sourceStatus=status, action=action)
    for listing in results:
        if listing["provider"] == "curseforge":
            if row.get("distribution") != "restricted":
                row["distribution"] = listing.get("distribution", "unknown")
            match = row["evidence"].get("pin", {})
            if match.get("provider") == "curseforge" and listing["complete"]:
                file = match["file"]
                evidence = {i["release"]:i["reason"] for i in listing["excluded"]}
                row["pinnedFile"] = ("listed" if any(r["release"] == file for r in listing["releases"])
                                     else evidence.get(file, "not-listed"))
            if not listing["complete"] and "candidate" not in row:
                row["action"] = "review-official-page-or-verified-local-pin"


def resolve(report, request, recipes, storage, client=None, confirm=False):
    """Apply the same evidence and withdrawal rules to recorded, live and offline decisions."""
    if storage:
        from catalog_cache import collect, check_files
    for row in report["entries"] + report["loaders"]:
        entry = row["project"]
        if not entry.get("public", True) or entry.get("retired"):
            continue
        providers = [p for p in sorted(ADAPTERS) if p in entry["sources"]]
        selected = []
        if client:
            selected = [p for p in providers if (p, entry["sources"][p]) in client.allow] or providers
        if storage:
            results = collect(storage, row, request, recipes, providers, client=client,
                              selected=selected, confirm=confirm, observe=observe)
        else:
            results = [observe(client, p, entry) for p in selected]
        if results:
            apply_listings(row, request, recipes, results)
        if storage:
            check_files(storage, row)
        if any(item["status"] in ("withdrawn", "project-unavailable") for item in results):
            row.update(acquisitionBlocked=True, withdrawn=True)
        if row.get("acquisitionBlocked"):
            block(row)
        if "candidate" in row:
            files = row["candidate"]["files"]
            row["verification"] = ("missing-trusted-sha256" if any("sha256" not in f for f in files)
                                   else "verify-independent-policy")
    return report


def block(row):
    row.pop("candidate", None)
    row.pop("verification", None)
    row["action"] = "resolve-withdrawal" if row.get("withdrawn") else "review-storage"
    row["finding"] = "withdrawn" if row.get("withdrawn") else "review"
