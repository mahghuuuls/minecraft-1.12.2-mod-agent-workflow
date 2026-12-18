"""Reviewed identity is independent of both a publication and a Forge capability."""
import re

from model import array, fields, identifier, require


def key_name(value):
    require(re.fullmatch('[a-z0-9][a-z0-9_-]*', identifier(value)), "invalid key")
    return value


def source_ids(sources, public):
    fields(sources, [], ["curseforge", "slug", "github", "modrinth"])
    require(not public or sources, "public source required")
    require(("curseforge" in sources) == ("slug" in sources), "incomplete identity")
    if "curseforge" in sources:
        project = sources["curseforge"]
        require(type(project) is int and project > 0, "invalid CurseForge ID")
        key_name(sources["slug"])
    if "github" in sources:
        repo = sources["github"]
        require(isinstance(repo, str) and len(repo.split("/")) == 2, "invalid repository")
        for component in repo.split("/"):
            identifier(component)
    if "modrinth" in sources:
        identifier(sources["modrinth"])
    return {(kind, value.lower() if kind == "github" else value)
            for kind, value in sources.items()}


class Inventory:
    def __init__(self, document, additions=()):
        fields(document, ["schema", "minecraft", "entries"])
        require(type(document["schema"]) is int and document["schema"] == 1 and
                document["minecraft"] == "1.12.2", "unsupported schema or game")
        self.entries = {}
        self.aliases = {}
        identities = set()
        for public, group in ((True, array(document["entries"])), (False, additions)):
            for entry in group:
                fields(entry, ["key", "name", "role", "sources", "provides", "side",
                               "loader", "artifact", "channel"], ["plugin", "aliases", "retired"])
                key = key_name(entry["key"])
                require(key not in self.entries and key not in ("cleanroom", "forge"),
                        "duplicate or reserved identity")
                require(isinstance(entry["name"], str) and entry["name"].strip()
                        and entry["name"].isprintable(), "expected project name")
                require(entry["role"] in ("recipe", "provider", "launcher", "fixture")
                        and entry["side"] in ("client", "server", "both", "unknown")
                        and entry["loader"] in ("cleanroom", "forge", "both", "unknown")
                        and entry["artifact"] in ("primary", "review")
                        and entry["channel"] == "stable", "invalid catalog policy")
                require(type(entry.get("retired", False)) is bool, "invalid retirement")
                if "plugin" in entry:
                    identifier(entry["plugin"])
                ids = source_ids(entry["sources"], public)
                require(identities.isdisjoint(ids), "source already registered")
                identities.update(ids)
                self.entries[key] = dict(entry, public=public)
                aliases = array(entry.get("aliases", [])) + array(entry["provides"])
                for alias in aliases:
                    self.aliases.setdefault(identifier(alias).lower(), set()).add(key)

    def resolve(self, reference):
        """Keys are explicit. Capability lookups must never choose between alternatives."""
        require(isinstance(reference, str), "expected key or alias")
        if reference.startswith("alias:"):
            choices = self.aliases.get(identifier(reference[6:]).lower(), set())
            require(len(choices) == 1, "review missing or competing providers")
            return next(iter(choices))
        require(key_name(reference) in self.entries, "unknown project key")
        return reference

    def audit(self):
        return [dict(key=k, reason="audit") for k, v in self.entries.items() if v["public"]]


# Role triggers describe when to investigate an identity. No role installs a file.
TRIGGERS = {"recipe": "selected-recipe", "launcher": "shared-launcher-only",
            "provider": "check-runtime-first", "fixture": "explicit-test"}


def project_facts(entry):
    sources = entry["sources"]
    facts = dict(entry, trigger=TRIGGERS[entry["role"]])
    if "slug" in sources:
        facts["page"] = "https://www.curseforge.com/minecraft/mc-mods/" + sources["slug"]
    return facts
