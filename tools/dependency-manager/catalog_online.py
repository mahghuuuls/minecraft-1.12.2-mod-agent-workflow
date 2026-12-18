"""Public metadata only. An explicit controller scope is independent of the request."""
from collections import Counter

from catalog_compare import timestamp
import catalog_http
from catalog_listing import resolve
from catalog_report import check
from model import array, fields, require


def controller(access, request):
    fields(access, ["schema", "purpose", "decision", "stage", "loader", "side", "expires", "allow"])
    require(type(access["schema"]) is int and access["schema"] == 1
            and access["purpose"] == "public-metadata", "invalid public access")
    require(request.get("loader") and all(access[k] == request[k] for k in ("decision", "stage", "loader"))
            and access["side"] == request.get("side", "client"), "wrong public scope")
    expires = timestamp(access["expires"])
    require(catalog_http.utc() < expires, "expired public access")
    allow = set()
    for entry in array(access["allow"]):
        fields(entry, ["provider","project"])
        pair = (entry["provider"],entry["project"])
        require(all(isinstance(v,str) for v in pair) and pair in catalog_http.ROUTES and pair not in allow,
                "unapproved public route")
        allow.add(pair)
    require(allow, "empty public scope")
    return catalog_http.Public(allow, expires)


def outcome(row):
    listings = row.get("listings", [])
    if not listings:
        return "manual"
    complete = all(item["complete"] for item in listings)
    if complete:
        if not row.get("storageIssues"):
            row["freshness"] = "fresh"
        if (not row.get("acquisitionBlocked") and "candidate" in row
                and row["finding"] not in ("replacement", "older-than-pin", "review", "unverified-bytes")
                and row["action"] not in ("review-loader-gap", "requalify-recipe")):
            return "candidate"
        return "review"
    if any(item["status"] == "not-authorized" for item in listings):
        row["sourceStatus"] = "not-authorized"
    if all(item["status"] == "manual-review" for item in listings):
        return "manual"
    return "incomplete"


def online(request, document, recipes, access, storage):
    require(isinstance(request,dict) and request.get("stage") != "replay"
            and not request.get("simulation"), "invalid public request")
    report = check(request, document, recipes)
    client = controller(access, request)
    report.update(mode="online", calls=client.calls, checkedAt=client.now.isoformat())
    resolve(report, request, recipes, storage, client)
    counts = Counter()
    loaders = Counter()
    for row in report["entries"] + report["loaders"]:
        row["outcome"] = outcome(row)
        if row["outcome"] == "manual":
            row["action"] = "review-official-page-or-verified-local-pin"
        (loaders if row["reason"] == "runtime" else counts)[row["outcome"]] += 1
    report.update(outcomes=dict(counts), loaderOutcomes=dict(loaders),
                  fresh=sum(row["freshness"] == "fresh" for row in report["entries"]),
                  freshLoaders=sum(row["freshness"] == "fresh" for row in report["loaders"]),
                  finishedAt=client.now.isoformat())
    report["exitCode"] = 2 if any(k != "candidate" for k in counts.keys() | loaders.keys()) else 0
    return report
