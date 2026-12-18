"""Separate opt-in stores for public and simulated observations. Only normalized public listings may be shared."""
from copy import deepcopy

from catalog_compare import reconcile, timestamp, validate_release
from local import read
from model import array, canonical, digest, fields, fingerprint, require
from storage_io import Busy, checked, directory, match, publish_bytes, separate, writer


PUBLIC = {"github", "modrinth"}
FILTERS = {"github":"releases+release-assets;100", "modrinth":"forge;1.12.2",
           "curseforge":"1.12.2;loader=1;50"}


def query(provider, project, *, live=False):
    return dict(schema=1, provider=provider, project=project, filters=FILTERS[provider],
                representation="public-json-v1" if live else "simulated-json-v1", minecraft="1.12.2")


def immutable(path, value):
    raw = canonical(value)
    if not match(path, raw):
        publish_bytes(path, raw)


def validate_snapshot(value, key):
    fields(value, ["query", "at", "pages", "releases", "excluded"], ["distribution"])
    require(value["query"] == key and array(value["pages"]), "query mismatch")
    date = timestamp(value["at"])
    for page in value["pages"]:
        fields(page, ["route", "validator", "boundary", "group"])
        for name in ("route", "boundary", "group"):
            digest(page[name])
        if page["validator"] is not None:
            digest(page["validator"])
    for release in array(value["releases"]):
        validate_release(release)
        require(release["source"] == key["provider"] and timestamp(release["published"]) <= date,
                "inconsistent source")
    for skipped in array(value["excluded"]):
        fields(skipped, ["release", "reason"])
        require(isinstance(skipped["release"], str) and isinstance(skipped["reason"], str),
                "invalid exclusion")


class History:
    """Single query. Writers never hold the lock during a publisher check."""
    def __init__(self, base, key, *, shared=False):
        self.shared = shared
        self.key = key
        self.folder = base / "queries" / fingerprint(key)
        self.pointer = self.folder / "current.json"
        self.lock = self.folder / "writer.lock"

    def current(self):
        if not checked(self.pointer):
            return None, None
        ref = read(self.pointer)
        fields(ref, ["generation"])
        generation = digest(ref["generation"])
        path = self.folder / (generation + ".json")
        require(checked(path), "missing generation")
        value, actual = read(path, with_digest=True)
        require(generation == actual, "damaged generation")
        validate_snapshot(value, self.key)
        return generation, value

    def save(self, prior, observation, pages):
        value = {name:deepcopy(observation[name]) for name in
                 ("at","releases","excluded","distribution") if name in observation}
        if self.shared:
            # Only exclusions proven public may retain their publisher identifiers.
            for excluded in value["excluded"]:
                if excluded["reason"] not in ("wrong-game", "wrong-loader"):
                    excluded["release"] = "withheld"
        value.update(query=self.key, pages=pages)
        validate_snapshot(value, self.key)
        generation = fingerprint(value)
        with writer(self.lock):
            previous, current = self.current()
            if previous != prior:
                return "superseded"
            if current and timestamp(current["at"]) > timestamp(value["at"]):
                return "older-observation"
            immutable(self.folder / (generation + ".json"), value)
            if generation != prior:
                publish_bytes(self.pointer, canonical(dict(generation=generation)), replace=True)
        return "published"


class Evidence:
    """Project bindings are controller inputs, never fields of an incoming request."""
    def __init__(self, project, shared=None, protect=(), *, live=False):
        self.live = live
        namespace = "live" if live else "rehearsal"
        home = directory(project)
        roots = [home, *(directory(p) for p in protect)]
        self.local = home / "workspace" / "mod-catalog" / namespace
        self.shared = None
        if shared:
            root = directory(shared)
            roots.append(root)
            self.shared = root / "catalog" / "v1" / namespace
        separate(roots)

    def base(self, provider):
        return self.shared if self.shared and provider in PUBLIC else self.local

    def history(self, provider, project):
        base = self.base(provider)
        return History(base, query(provider, project, live=self.live), shared=base == self.shared)

    def withdrawal(self, provider, project, *, record=False, file=None, remember=True):
        # Independent of listing generations and filters. No refresh clears this record.
        identity = dict(provider=provider, project=project)
        if file is not None:
            identity["file"] = file
        key = fingerprint(identity)
        def notice(root, publish):
            base = root / "withdrawals"
            path = base / (key + ".json")
            if publish and not match(path, canonical(identity)):
                with writer(base / (key + ".lock")):
                    immutable(path, identity)
            return match(path, canonical(identity))

        # A project keeps every denial it has observed even when sharing later changes.
        local = notice(self.local, record)
        if self.base(provider) != self.local and notice(self.shared, record):
            return not remember or local or notice(self.local, True)
        return local

    def distribution(self, project, observation=None):
        """Keep the latest explicit CurseForge decision independently of file pagination."""
        folder = self.local / "distribution"
        name = fingerprint(dict(provider="curseforge", project=project))
        path = folder / (name + ".json")

        def current():
            if not checked(path):
                return None
            record = read(path)
            fields(record, ["project", "at", "distribution", "digest"])
            require(record.pop("digest") == fingerprint(record) and record["project"] == project
                    and record["distribution"] in ("allowed", "restricted"), "damaged decision")
            timestamp(record["at"])
            return record

        if observation is None:
            return (current() or {}).get("distribution")
        decision = observation.get("distribution")
        if observation.get("confirmed") or decision not in ("allowed", "restricted"):
            return
        with writer(folder / (name + ".lock")):
            previous = current()
            when = timestamp(observation["at"])
            if previous:
                prior = timestamp(previous["at"])
                if when < prior or (when == prior and previous["distribution"] == "restricted"):
                    return
            record = dict(project=project, at=observation["at"], distribution=decision)
            record["digest"] = fingerprint(record)
            publish_bytes(path, canonical(record), replace=True)

    def retain(self, report):
        base = self.local / "reports"
        raw = dict(report)
        key = fingerprint(raw)
        try:
            with writer(base / "writer.lock"):
                immutable(base / (key + ".json"), raw)
            report["reportDigest"] = key
        except Busy:
            report["reportError"] = "busy"
        except (OSError, ValueError):
            report["reportError"] = "not-retained"


def attempt(operation):
    """A failed write leaves an in-memory result and no persistence claim."""
    try:
        return operation()
    except Busy:
        return "busy"
    except (ValueError, OSError, RecursionError, OverflowError):
        return "storage-error"


def collect(store, row, request, recipes, providers, *, client=None, selected=(), confirm=False,
            observe=None):
    """Separate historical comparisons from current attempts, including failed refreshes."""
    entry = row["project"]
    attempts, historical, issues = [], [], []
    for provider in providers:
        project = entry["sources"][provider]
        history = store.history(provider, project)
        loaded = attempt(history.current)
        if isinstance(loaded, str):
            issues.append(loaded)
            generation, previous = None, None
        else:
            generation, previous = loaded
        if previous:
            snapshot = dict(provider=provider, project=project, generation=generation,
                            complete=True, status="stale", **previous)
            historical.append(snapshot)
        if provider in selected:
            record = observe(client, provider, entry, prior=previous, confirm=confirm)
            attempts.append(record)
            if provider == "curseforge":
                failed = attempt(lambda:store.distribution(project, record))
                if failed:
                    issues.append(failed)
            if record["status"] in ("withdrawn", "project-unavailable"):
                row["withdrawn"] = True
                saved = attempt(lambda:store.withdrawal(provider, project, record=True))
                if saved is not True:
                    issues.append(saved)
            for file in record.get("withdrawnFiles", []):
                saved = attempt(lambda:store.withdrawal(provider, project, record=True, file=file))
                if saved is not True:
                    issues.append(saved)
            if record["complete"] and not isinstance(loaded, str):
                saved = attempt(lambda:history.save(generation, record, client.pages))
                record["retention"] = saved
                if saved != "published":
                    issues.append(saved)
        if provider == "curseforge":
            permission = attempt(lambda:store.distribution(project))
            if permission == "restricted":
                row["distribution"] = "restricted"
            elif permission in ("storage-error", "busy"):
                issues.append(permission)
        withdrawn = attempt(lambda:store.withdrawal(provider, project))
        if withdrawn is True:
            row["withdrawn"] = True
        elif withdrawn is not False:
            issues.append(withdrawn)
    if historical:
        row["freshness"] = "stale"
        row["history"] = historical
        if request.get("loader") and request["stage"] != "replay":
            prior, _ = reconcile(entry, row["evidence"], request, historical, recipes)
            row["historicalComparison"] = prior
    if issues:
        row["storageIssues"] = sorted(set(issues))
    if issues or row.get("withdrawn"):
        row["acquisitionBlocked"] = True
    return attempts


def check_files(store, row):
    """Never let a replay of an older listing restore a withdrawn exact file."""
    project = row["project"]["sources"].get("curseforge")
    if not project:
        return
    pin = row["evidence"].get("pin", {})
    files = set()
    if pin.get("provider") == "curseforge":
        files.add(pin["file"])
    for choice in (row, row.get("historicalComparison", {})):
        candidate = choice.get("candidate", {})
        if candidate.get("source") == "curseforge":
            files.add(candidate["release"])
    for file in sorted(files):
        known = attempt(lambda:store.withdrawal("curseforge", project, file=file))
        if known is True:
            row.update(acquisitionBlocked=True, withdrawn=True)
            row.setdefault("withdrawnFiles", []).append(file)
        elif known is not False:
            row["acquisitionBlocked"] = True
            row.setdefault("storageIssues", []).append(known)
