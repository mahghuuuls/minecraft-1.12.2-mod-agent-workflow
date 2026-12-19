"""Compare publisher facts without treating a proposal as a pin."""
import re
from datetime import datetime

from model import array, digest, fields, identifier, require
from solver import number


def timestamp(value):
    require(isinstance(value, str) and value.endswith("Z"), "expected UTC time")
    parsed = datetime.fromisoformat(value)
    require(parsed.tzinfo is not None and "T" in value, "expected UTC timestamp")
    return parsed


def validate_release(item):
    fields(item, ["source", "release", "version", "published", "channel", "minecraft",
                  "loader", "side", "files"], ["draft", "artifactGap", "publisherLoader", "distribution"])
    if "distribution" in item:
        require(item["distribution"] in ("allowed", "restricted", "unknown"), "invalid distribution")
    if "artifactGap" in item:
        require(item["artifactGap"] in ("primary-ambiguous", "artifact-review"), "invalid gap")
    if "publisherLoader" in item:
        require(item["publisherLoader"] in ("forge", "unknown"), "invalid publisher loader")
    for key in ("source", "release", "version", "minecraft"):
        identifier(item[key])
    timestamp(item["published"])
    require(item["channel"] in ("stable", "beta", "alpha")
            and item["side"] in ("both", "client", "server", "unknown")
            and item["loader"] in ("both", "forge", "cleanroom", "unknown")
            and type(item.get("draft", False)) is bool, "invalid publisher metadata")
    ids = set()
    for asset in array(item["files"]):
        fields(asset, ["file", "role"], ["sha256", "sha512", "sha1", "id", "bytes", "filename"])
        if "filename" in asset:
            require(isinstance(asset["filename"], str) and
                    re.fullmatch("[a-zA-Z0-9+_][a-zA-Z0-9+_. -]{0,159}", asset["filename"]),
                    "invalid name")
        for kind, width in (("sha512", 128), ("sha1", 40)):
            if kind in asset:
                value = asset[kind]
                require(isinstance(value, str) and len(value) == width
                        and re.fullmatch("[a-f0-9]+", value), "invalid upstream digest")
        if "id" in asset:
            identifier(asset["id"])
        if "bytes" in asset:
            require(type(asset["bytes"]) is int and asset["bytes"] > 0, "invalid size")
        require(identifier(asset["file"]) not in ids, "duplicate file")
        ids.add(asset["file"])
        require(asset["role"] in ("primary", "sources", "dev", "installer",
                                  "universal", "metadata", "other"), "unknown asset kind")
        if "sha256" in asset:
            digest(asset["sha256"])


def version(value):
    tag = value.removeprefix("v")
    match = re.fullmatch(r"([0-9.]+)(?:-(alpha|beta))?", tag)
    if match:
        parts = number(match[1])
        if parts:
            return parts, {"alpha":0, "beta":1, None:2}[match[2]]


def exclusion(item, entry, loader, side, allow_alpha):
    if item.get("draft"):
        return "draft"
    if item["minecraft"] != "1.12.2":
        return "wrong-game"
    if "artifactGap" in item:
        return item["artifactGap"]
    for field, target in (("loader", loader), ("side", side)):
        for scope in (item[field], entry.get(field, "unknown")):
            if scope not in ("both", "unknown", target):
                return "wrong-" + field
        if item[field] == "unknown":
            return "unknown-" + field
    raw = item["version"].lower()
    if item["channel"] != "stable" or re.search(r"(alpha|beta|rc|snapshot)", raw):
        if not (allow_alpha and raw.endswith("-alpha") and item["channel"] != "beta"):
            return "channel-review"
    if entry.get("artifact") == "review":
        return "artifact-review"


def rank(entry, listing, loader, side, allow_alpha):
    """Keep the publication frontier separate from a narrower eligible primary."""
    eligible, excluded, unresolved = [], [], []
    wanted = ("installer", "universal", "metadata") if entry["key"] == "cleanroom" else ("primary",)
    published = [r for r in listing if not r.get("draft")]
    latest = max((timestamp(r["published"]) for r in published), default=None)
    newest = [r["release"] for r in published if timestamp(r["published"]) == latest]
    for item in listing:
        reason = exclusion(item, entry, loader, side, allow_alpha)
        files = [f for f in item["files"] if f["role"] in wanted]
        if not reason and any(sum(f["role"] == role for f in files) != 1 for role in wanted):
            reason = "primary-ambiguous" if files else "no-primary"
        order = version(item["version"])
        if not reason and order is None:
            reason = "version-review"
        if reason:
            excluded.append(dict(release=item["release"], reason=reason))
            if (entry["key"] == "cleanroom" and reason == "no-primary") or reason in (
                          "version-review", "primary-ambiguous", "unknown-side",
                          "unknown-loader", "artifact-review"):
                unresolved.append((reason, timestamp(item["published"]), order))
        else:
            eligible.append((timestamp(item["published"]), order, dict(item, files=files)))
    result = dict(newestPublished=newest, excluded=excluded)
    if eligible:
        leader_time, leader_version = max((t,v) for t,v,_ in eligible)
        unresolved = [(reason,t,v) for reason,t,v in unresolved
                      if t >= leader_time or v is None or v >= leader_version]
    if unresolved:
        return dict(result, finding="review", reasons=sorted({r for r,_,_ in unresolved}))
    if not eligible:
        reasons = {e["reason"] for e in excluded}
        return dict(result, finding="channel-review" if "channel-review" in reasons else "unsupported")
    eligible.sort(key=lambda e:e[0], reverse=True)
    when, order, best = eligible[0]
    if any(t == when or v >= order for t,v,_ in eligible[1:]):
        return dict(result, finding="review", reasons=["conflicting-order-or-tie"])
    return dict(result, finding="first-choice", candidate=best)


def compare(entry, state, request):
    listing = state.get("releases", [])
    if entry.get("retired"):
        return dict(finding="retired")
    if request["stage"] == "replay":
        return dict(finding="exact-pin" if "pin" in state else "missing-original")
    if not listing:
        return dict(finding="no-listing")
    result = rank(entry, listing, request["loader"], request.get("side", "client"),
                  entry["key"] == "cleanroom" and request.get("includeAlpha", False))
    choice, pin = result.get("candidate"), state.get("pin")
    if choice and pin:
        old, new = version(pin["version"]), version(choice["version"])
        if old is None or len(choice["files"]) != 1:
            finding = "review"
        elif old < new:
            finding = "update-available"
        elif old > new:
            finding = "older-than-pin"
        else:
            file = choice["files"][0]
            if "sha256" not in file:
                finding = "unverified-bytes"
            elif file["sha256"] != pin["sha256"]:
                finding = "replacement"
            else:
                finding = "matches-pin"
        result["finding"] = finding
    return result


def for_profile(release, entry, loader, recipes):
    if release["source"] not in ("modrinth", "curseforge"):
        return release
    target = release["loader"]
    if loader == "cleanroom" and target == "forge":
        # Only the qualified recipe can bridge a Forge tag for these profiles.
        pins = recipes["cleanroom"]["mods"].get(entry["key"], ())
        target = "cleanroom" if release["version"] in pins else "unknown"
    return dict(release, publisherLoader=release["loader"], loader=target, side=entry["side"])


def manual_conflict(state, observations):
    page = state.get("pageReview")
    if not page:
        return False
    file = str(page["file"])
    versions = {page["version"]}
    for evidence in (state.get("pin", {}), state.get("previous", {})):
        if (evidence.get("provider", evidence.get("source")) == "curseforge"
                and evidence["file"] == file):
            versions.add(evidence["version"])
    for record in observations:
        if record["provider"] == "curseforge" and record["complete"]:
            versions.update(r["version"] for r in record["releases"]
                            if r["release"] == file and r["version"] != "unknown")
    return len(versions) > 1


def reconcile(entry, state, request, observations, recipes):
    """Compare independent choices without merging files or silently preferring one host."""
    options = []
    for record in observations:
        if not record["complete"]:
            continue
        choices = [for_profile(r, entry, request["loader"], recipes) for r in record["releases"]]
        decision = compare(entry, dict(state, releases=choices), request)
        if record["excluded"]:
            decision.setdefault("excluded", []).extend(record["excluded"])
            if decision["finding"] == "no-listing":
                decision["finding"] = "unsupported"
        record["comparison"] = decision
        options.append(decision)
    if manual_conflict(state, observations):
        return dict(finding="review", reasons=["manual-version-conflict"]), "conflict"
    if not options:
        return dict(finding="no-listing"), "unavailable"
    if len(options) == 1:
        coverage = "single-source" if len(observations) == 1 else "partial"
        return options[0], coverage

    conflict = dict(finding="review", reasons=["source-disagreement"])
    choices = [decision.get("candidate") for decision in options]
    if not all(choices) or any(len(c["files"]) != 1 for c in choices):
        return conflict, "unresolved"
    files = [c["files"][0] for c in choices]
    if (len({(version(c["version"]), c["channel"]) for c in choices}) > 1
            or len({f["bytes"] for f in files}) > 1):
        return conflict, "conflict"
    matched = False
    for algorithm in ("sha512", "sha256", "sha1"):
        if len({f[algorithm] for f in files if algorithm in f}) > 1:
            return conflict, "conflict"
        if algorithm != "sha1" and all(algorithm in f for f in files):
            matched = True
    if not matched:
        return conflict, "unresolved"
    # Stable tie-break between byte-identical publications, keeping source-specific IDs.
    return min(options, key=lambda d:("sha256" not in d["candidate"]["files"][0],
                                      d["candidate"]["source"])), "corroborated"
