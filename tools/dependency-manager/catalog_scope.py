"""Choose review subjects. This is not runtime resolution or placement."""
from collections import deque

from model import array, fields, identifier, require


STAGES = {
    "setup": ("tool", "support", "launcher"),
    "research": ("parent", "required", "optional"),
    "planning": ("tool", "fixture", "changed", "added"),
    "packaged": ("input", "tool", "support", "fixture"),
    "replay": ("exact",),
    "audit": ("audit",)
}


def select(request, inventory):
    stage = request["stage"]
    loader = request.get("loader")
    route = request.get("route", "isolated")
    require(loader is None or loader in ("cleanroom", "forge"), "unsupported loader")
    require(route in ("waived", "shared", "isolated"), "unknown route")
    require(request.get("side", "client") in ("client", "server"), "unknown side")
    for flag in ("skippedResearch", "absence", "unchanged"):
        if flag in request:
            require(type(request[flag]) is bool, "expected flag")
    roots = array(request["roots"])
    requires = request.get("requires", {})
    require(isinstance(requires, dict), "expected known dependency edges")
    if stage == "audit":
        require(not roots and not request.get("additions") and not requires, "public inventory only")
        roots = inventory.audit()
    elif stage in ("setup", "packaged"):
        require(stage != "packaged" or route != "waived", "waived profile cannot run packaged checks")
        require(loader is not None or route == "waived", "specify loader")
    else:
        require(roots or (stage == "planning" and request.get("unchanged")), "missing roots")

    include = STAGES[stage]
    if stage == "planning" and request.get("skippedResearch"):
        include += STAGES["research"]
    skip = stage == "planning" and request.get("unchanged")
    require(not skip or not (roots or requires or request.get("skippedResearch")),
            "unchanged planning cannot silently drop decisions")
    waived = stage == "setup" and route == "waived"
    pending = deque()
    omitted = set()
    via = {}
    for root in roots:
        fields(root, ["key", "reason"])
        reference = root["key"]
        require(isinstance(reference, str), "expected reference")
        identifier(reference.removeprefix("alias:"))
        reason = root["reason"]
        require(reason in include or (stage == "planning" and reason in STAGES["research"]),
                "invalid stage selection")
        if waived or reason not in include:
            continue
        if reason == "optional" and request.get("absence"):
            if reference.startswith("alias:"):
                omitted.update(inventory.aliases.get(reference[6:].lower(), ()))
                continue
            key = inventory.resolve(reference)
            omitted.add(key)
        else:
            key = inventory.resolve(reference)
            pending.append((key, reason, None))
    for parent, children in requires.items():
        require(parent in inventory.entries, "unknown requesting project")
        for child in array(children):
            require(isinstance(child, str), "expected reference")
            identifier(child.removeprefix("alias:"))
    if stage in ("setup", "packaged") and route == "isolated":
        for key, item in inventory.entries.items():
            if (item["public"] and item["role"] == "recipe" and key != "toolkit"
                    and item["loader"] in (loader, "both")):
                pending.append((key, "support", None))
    # Waived setup already excluded roots and isolated support.


    # Each parent is expanded once. Retain all edges, including cycles, for explanation.
    while pending:
        key, reason, parent = pending.popleft()
        entry = inventory.entries[key]
        require(key not in omitted, "absence profile also requires the omitted partner")
        require(stage in ("audit", "replay") or entry["role"] != "launcher" or route == "shared",
                "launcher input outside shared profile")
        if key not in via:
            via[key] = dict(reason=reason, parents=[])
            pending.extend((inventory.resolve(child), "dependency", key)
                           for child in requires.get(key, []))
        if parent and parent not in via[key]["parents"]:
            via[key]["parents"].append(parent)
    return via
