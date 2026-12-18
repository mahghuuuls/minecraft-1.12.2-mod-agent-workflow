"""Metadata-only CurseForge rehearsal. No download links, real keys or file reads."""
import re

from catalog_transport import expect, positive
from model import array, identifier


def normalize(file, entry, distribution):
    """A project-specific naming rule can identify a version. Other names require review."""
    name = file["fileName"]
    expect(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9+_][a-zA-Z0-9+_. -]{0,159}", name))
    file_id = str(positive(file["id"]))
    labels = array(file["gameVersions"])
    channel = positive(file["releaseType"])
    expect(channel <= 3)
    patterns = {"scalar":r"Scalar Legacy-([0-9.]+)\.jar",
                "toolkit":r"agenttesttoolkit-([0-9.]+)\.jar",
                "fugue":r"\+?Fugue-([0-9.]+)\.jar"}
    pattern = patterns.get(entry["key"])
    match = pattern and re.fullmatch(pattern, name, re.IGNORECASE)
    version = match[1] if match else "unknown"
    hashes = [h["value"] for h in array(file["hashes"])
              if type(h["algo"]) is int and h["algo"] == 1]
    expect(len(hashes) <= 1)
    asset = dict(file=file_id, id=file_id, filename=name, role="primary" if match else "other",
                 bytes=positive(file["fileLength"]))
    if hashes:
        expect(isinstance(hashes[0], str))
        asset["sha1"] = hashes[0].lower()
    release = dict(source="curseforge", release=file_id, version=identifier(version),
                   published=file["fileDate"], minecraft="1.12.2", files=[asset],
                   channel=("stable", "beta", "alpha")[channel-1], side="unknown",
                   loader="forge" if "Forge" in labels else "unknown",
                   distribution=distribution)
    if not match:
        release["artifactGap"] = "artifact-review"
    return release


def curseforge(client, entry, observation):
    project = positive(entry["sources"]["curseforge"])
    base = f"https://api.curseforge.com/v1/mods/{project}"
    meta = client.get("curseforge", project, base)["body"]["data"]
    expect(positive(meta["id"]) == project and meta["gameId"] == 432, "wrong-project")
    expect(type(meta.get("isAvailable")) is bool, "unknown-availability")
    expect(meta["isAvailable"], "project-unavailable")
    permission = meta.get("allowModDistribution")
    distribution = ("allowed" if permission is True else
                    "restricted" if permission is False else "unknown")
    observation["distribution"] = distribution
    releases, excluded = [], []
    seen = set()
    total = None
    start = len(client.calls)
    while total is None or len(seen) < total:
        index = len(seen)
        url = f"{base}/files?gameVersion=1.12.2&modLoaderType=1&index={index}&pageSize=50"
        response = client.get("curseforge", project, url, 10-(len(client.calls)-start))
        expect(response.get("next") is None, "unexpected-cursor")
        rows = array(response["body"]["data"])
        info = response["body"]["pagination"]
        for field in ("index", "resultCount", "totalCount", "pageSize"):
            expect(type(info[field]) is int and info[field] >= 0, "invalid-pagination")
        if total is None:
            total = info["totalCount"]
        expect(info["index"] == index and info["pageSize"] == 50 and len(rows) <= 50
               and info["resultCount"] == len(rows) and info["totalCount"] == total
               and index + len(rows) <= total and (rows or index == total), "invalid-pagination")
        for item in rows:
            expect(positive(item["modId"]) == project and item["gameId"] == 432, "wrong-project")
            key = positive(item["id"])
            expect(key not in seen, "duplicate-id")
            seen.add(key)
            expect(type(item.get("isAvailable")) is bool, "unknown-availability")
            if not item["isAvailable"]:
                # Carry explicit denials forward even if a later page fails.
                observation.setdefault("withdrawnFiles", []).append(str(key))
                excluded.append(dict(release=str(key), reason="file-unavailable"))
            elif "1.12.2" not in array(item["gameVersions"]):
                excluded.append(dict(release=str(key), reason="wrong-game"))
            else:
                releases.append(normalize(item, entry, distribution))
    return releases, excluded
