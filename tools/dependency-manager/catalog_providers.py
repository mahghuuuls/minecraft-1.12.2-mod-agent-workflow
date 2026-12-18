"""Offline provider preflight. This entry point reads only explicit local files and bindings."""
import argparse
import json
from pathlib import Path
import sys

TOOL = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOL))
import manager
from catalog_graph import translate
from catalog_identity import Inventory
from inspection import inspections
from local import bindings, read
from model import finding


def plan_sides(request, roots, reports):
    """Keep the combined placement checks. Isolate invalid declarations for diagnostics only."""
    if request["graph"]:
        try:
            return manager.plan(request, roots, reports)
        except ValueError as error:
            result = dict(inputs=[], decisions={}, findings=[])
            for side, graph in request["graph"].items():
                try:
                    partial = manager.plan(dict(request, graph={side: graph}), roots, reports)
                except ValueError as invalid:
                    result["findings"].append(finding(4, [side], str(invalid), "review declarations"))
                    continue
                result["decisions"].update(partial["decisions"])
                result["inputs"].extend(partial["inputs"])
                result["findings"].extend(partial["findings"])
            if not result["findings"]:
                result["findings"].append(finding(4, [], str(error), "review combined profile"))
            return result
    return dict(inputs=[], decisions={}, findings=[])


def next_checks(findings, spec, document):
    checks = []
    for problem in findings:
        path = problem["chain"]
        if len(path) < 2 or path[0] not in spec["sides"]:
            continue
        if not problem["reason"].startswith(("missing provider", "no compatible provider",
                                             "missing or incompatible exact pin")):
            continue
        scope = spec["sides"][path[0]]["scope"]
        inventory = Inventory(document,scope.get("additions", []))
        choices = sorted(inventory.aliases.get(path[-1], ()))
        checks.append(dict(side=path[0], capability=path[-1], chain=path, projects=choices,
                           projectPaths=problem.get("projectPaths", []),
                           action="review-identity" if len(choices)!=1 else "check-project"))
    return checks


def preflight(spec, roots, reports, document, recipes):
    """Use the manager's exact side decisions for both handoff and direct review."""
    request, scopes, projects, problems = translate(spec, document, recipes, inspections(reports))
    result = plan_sides(request, roots, reports)
    paths = {side: scope["projectPaths"] for side, scope in scopes.items()}
    problems.extend(result["findings"])
    for problem in problems:
        path = problem["chain"]
        if len(path) > 1 and path[0] in paths:
            known = paths[path[0]]
            for part in reversed(path[1:]):
                if part in known:
                    problem["projectPaths"] = known[part]
                    break
        if path and problem["reason"].startswith("cannot jointly verify"):
            runtime = request["graph"][path[0]]["provided"]
            if path[-1] in runtime:
                problem["runtimeVersion"] = runtime[path[-1]]
                problem["evidence"] = "unknown-version" if runtime[path[-1]] is None else "range-unverified"
    checklist = {}
    for side, solution in result["decisions"].items():
        entries = {r["key"]:r for r in scopes[side]["entries"]}
        selected = solution.get("selected", {})
        files = []
        for name in solution.get("order", []):
            choice = selected[name]
            file = choice["file"]
            row = entries[projects[name]]
            files.append(dict(project=row["key"], artifact=name, published=file["version"],
                              sha256=file["sha256"], bytes=file["bytes"], source=file["source"],
                              target=file["targets"][0], provides=choice["provides"],
                              plugin=row["project"].get("plugin"),
                              catalogSide=row["project"]["side"], catalogLoader=row["project"]["loader"],
                              observed=row["evidence"].get("observed"),
                              minimum=row["evidence"].get("minimum"),
                              projectPaths=paths[side][row["key"]],
                              paths=solution["reasons"][name]["paths"]))
        checklist[side] = dict(files=files, runtime=request["graph"][side]["provided"])
    code = max((item["code"] for item in problems), default=0)
    return dict(schema=1, profile=request["profile"], loader=request["loader"],
                version=spec["version"], javaMajor=spec["javaMajor"],
                status="blocked" if code else "local-graph-verified", exitCode=code,
                findings=problems, discovery=next_checks(problems,spec,document),
                decisions=result["decisions"], inventory=result["inputs"],
                direct=None if code else checklist, managerRequest=None if code else request,
                fresh=False, gameplayVerified=False, transferredBytes=0, stagedBytes=0)


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--request", required=True)
    parser.add_argument("--inspection", action="append", default=[])
    parser.add_argument("--root", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        report = preflight(read(args.request),bindings(args.root),[read(p) for p in args.inspection],
                           read(TOOL/"catalog_data"/"projects.json"),read(TOOL/"recipes.json"))
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        # Detailed output is local. Keep paths and request fields out of the owner summary.
        reason = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        report = dict(schema=1, status="blocked", exitCode=4, direct=None, managerRequest=None,
                      findings=[finding(4,[],reason,"review profile and inspection inputs")])
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    print(f"Offline provider preflight | {report['status']} | {len(report['findings'])} findings. "
          "No gameplay verified.", file=sys.stderr)
    return report["exitCode"]


if __name__ == "__main__":
    sys.exit(main())
