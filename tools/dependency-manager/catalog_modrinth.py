"""Modrinth project versions. An upstream SHA-512 is not a manager approval."""
import re

from catalog_transport import expect, positive
from model import array, identifier


def artifact(file):
    name = identifier(file["filename"])
    primary = file["primary"]
    expect(type(primary) is bool)
    role = "primary" if primary else "other"
    if not name.lower().endswith(".jar"):
        role = "other"
    elif re.search(r"(?i)[._+-](dev|sources?|javadoc|deobf|api)(?:[._+-]|$)", name):
        role = "dev" if "-dev." in name.lower() else "other"
    result = dict(file=name, role=role, bytes=positive(file["size"]),
                  sha512=file["hashes"]["sha512"])
    for kind in ("sha1", "sha256"):
        if kind in file["hashes"]:
            result[kind] = file["hashes"][kind]
    return result


def modrinth(client, entry, observation):
    project = entry["sources"]["modrinth"]
    url = (f"https://api.modrinth.com/v2/project/{project}/version"
           "?loaders=%5B%22forge%22%5D&game_versions=%5B%221.12.2%22%5D")
    result = client.get("modrinth", project, url)
    expect(result.get("next") is None, "incomplete-page")
    seen, releases, skipped = set(), [], []
    for item in array(result["body"]):
        expect(item["project_id"] == project, "wrong-project")
        key = identifier(item["id"])
        expect(key not in seen, "duplicate-id")
        seen.add(key)
        reason = None
        if item["status"] != "listed":
            reason = "unlisted"
        elif "1.12.2" not in array(item["game_versions"]):
            reason = "wrong-game"
        elif "forge" not in array(item["loaders"]):
            reason = "wrong-loader"
        if reason:
            skipped.append(dict(release=key, reason=reason))
            continue

        version = identifier(item["version_number"])
        assets = array(item["files"])
        files = [artifact(f) for f in assets]
        review = {}
        if (sum(f["primary"] for f in assets) != 1
                or sum(f["role"] == "primary" for f in files) != 1):
            review["artifactGap"] = "primary-ambiguous"
        elif entry["key"] == "fugue":
            name = next(f["file"] for f in files if f["role"] == "primary")
            if name.lower() not in (f"+fugue-{version}.jar", f"fugue-{version}.jar"):
                review["artifactGap"] = "artifact-review"
        channel = {"release":"stable","alpha":"alpha","beta":"beta"}[item["version_type"]]
        releases.append(dict(source="modrinth", release=key, version=version,
                             channel=channel, minecraft="1.12.2", loader="forge", side="unknown",
                             published=item["date_published"], files=files,
                             **review))
    return releases, skipped
