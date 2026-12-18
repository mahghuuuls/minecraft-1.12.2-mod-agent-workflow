"""Release records and their associated assets for the two reviewed repositories."""
from catalog_transport import Gap, expect, positive
from model import array, digest, identifier


def pages(client, repo, endpoint, boundaries=None):
    seen = set()
    last = None
    remaining = 10
    for page in range(1, 11):
        url = f"{endpoint}?per_page=100&page={page}"
        start = len(client.calls)
        response = client.get("github", repo, url, remaining)
        remaining -= len(client.calls) - start
        items = array(response["body"])
        expect("next" in response and len(items) <= 100, "incomplete-page")
        links = response.get("links", {})
        if "last" in links:
            advertised = next((i for i in range(page+1,11)
                               if links["last"] == f"{endpoint}?per_page=100&page={i}"), None)
            expect(advertised and last in (None, advertised), "invalid-pagination")
            last = advertised
        for relation, number in (("prev", page-1), ("first", 1)):
            if relation in links:
                expect(page > 1 and links[relation] == f"{endpoint}?per_page=100&page={number}",
                       "invalid-pagination")
        if last is not None:
            expect((response["next"] is not None) == (page < last), "incomplete-page")
        if boundaries is not None:
            boundaries.append((len(items), links))
        for item in items:
            key = positive(item["id"])
            expect(key not in seen, "duplicate-id")
            seen.add(key)
            yield item
        following = response["next"]
        if following is None:
            return
        expect(items and following == f"{endpoint}?per_page=100&page={page+1}", "invalid-next-page")
    raise Gap("page-limit")


def asset(item, base, names):
    key = positive(item["id"])
    expect(item["url"] == f"{base}/assets/{key}", "wrong-asset")
    expect(item["state"] == "uploaded", "incomplete-assets")
    name = identifier(item["name"])
    result = dict(id=str(key), file=name, role=names.get(name, "other"), bytes=positive(item["size"]))
    if item.get("digest") is not None:
        value = item["digest"]
        expect(isinstance(value, str) and value.startswith("sha256:"))
        result["sha256"] = digest(value[7:])
    return result


def signature(item):
    # Only compare fields used for selection. Download counters can change between pages.
    def metadata(record, keys):
        expect(isinstance(record, dict), "invalid-listing")
        return [record.get(k) for k in keys]
    return (metadata(item, ("id","url","assets_url","draft","prerelease","tag_name","published_at")),
            [metadata(a, ("id","name","state","url","size","digest")) for a in array(item["assets"])])


def stable_pages(client, repo, endpoint, convert):
    boundaries = []
    items = [convert(item) for item in pages(client, repo, endpoint, boundaries)]
    if len(boundaries) > 1 and getattr(client, "verify_leaders", False):
        repeated = []
        other = [convert(item) for item in pages(client, repo, endpoint, repeated)]
        expect(boundaries == repeated and items == other, "changed-pagination")
    return items


def verify_assets(client, repo, base, key, names, inline):
    files = stable_pages(client, repo, f"{base}/{key}/assets", lambda item:asset(item,base,names))
    expect(sorted(inline, key=lambda x:x["id"]) == sorted(files, key=lambda x:x["id"]),
           "incomplete-assets")
    return files


def github(client, entry, observation):
    repo = entry["sources"]["github"]
    loader = entry["key"] == "cleanroom"
    expect(entry["key"] in ("cleanroom", "toolkit"), "unreviewed-artifacts")
    base = f"https://api.github.com/repos/{repo}/releases"
    releases, skipped = [], []
    used = set()
    indexed = getattr(client, "verify_leaders", False)
    leaders = {}
    boundaries = []
    records = pages(client, repo, base, boundaries)
    if indexed:
        records = list(records)
    for item in records:
        key = item["id"]
        url = f"{base}/{key}"
        expect(item["url"] == url and item["assets_url"] == url + "/assets", "wrong-repository")
        expect(type(item["draft"]) is bool and type(item["prerelease"]) is bool)
        if item["draft"]:
            skipped.append(dict(release=str(key), reason="draft"))
            continue
        tag = identifier(item["tag_name"])
        version = tag.removeprefix("v")
        names = ({f"cleanroom-{version}-installer.jar":"installer",
                  f"cleanroom-{version}-universal.jar":"universal",
                  f"cleanroom-{version}.zip":"metadata"} if loader else
                 {f"agenttesttoolkit-{version}.jar":"primary"})
        inline = [asset(a, base, names) for a in array(item["assets"])]
        if indexed:
            leaders[str(key)] = names
            files = inline
        else:
            files = verify_assets(client, repo, base, key, names, inline)
        for file in files:
            expect(file["id"] not in used, "conflicting-asset")
            used.add(file["id"])
        channel = "alpha" if tag.endswith("-alpha") else "beta" if item["prerelease"] else "stable"
        releases.append(dict(source="github", release=str(key), version=tag, channel=channel,
                             minecraft="1.12.2", loader="cleanroom" if loader else "both",
                             side="both", published=item["published_at"], files=files))
    if indexed:
        # Rank all published records first. Check the full asset list for each policy's
        # possible selection, including an alternate channel when reading history offline.
        from catalog_compare import rank
        verified = set()
        # Toolkit has historically published non-runtime files. Verify exclusions based
        # on a missing primary too, so truncated inline metadata cannot cause a downgrade.
        if not loader:
            for record in releases:
                if not any(f["role"] == "primary" for f in record["files"]):
                    key = record["release"]
                    verify_assets(client, repo, base, key, leaders[key], record["files"])
                    verified.add(key)
        for alpha in ((False, True) if loader else (False,)):
            choice = rank(entry, releases, "cleanroom", "client", alpha).get("candidate")
            if choice and choice["release"] not in verified:
                key = choice["release"]
                inline = next(r["files"] for r in releases if r["release"] == key)
                verify_assets(client, repo, base, key, leaders[key], inline)
                verified.add(key)
        observation["verifiedAssetLists"] = sorted(verified)
        if len(boundaries) > 1:
            second = []
            repeated = [signature(item) for item in pages(client, repo, base, second)]
            expect(boundaries == second and [signature(i) for i in records] == repeated,
                   "changed-pagination")
    return releases, skipped
