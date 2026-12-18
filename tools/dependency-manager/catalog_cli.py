"""One-shot catalog reports. Start with python -I -B."""
import sys
sys.dont_write_bytecode = True

import argparse
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog_report import check, summary

from local import read

DATA = Path(__file__).resolve().parent / "catalog_data" / "projects.json"


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("operation", choices=["check", "audit"])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offline", action="store_true")
    mode.add_argument("--online", action="store_true")
    parser.add_argument("--public-history", action="store_true")
    parser.add_argument("--request")
    parser.add_argument("--recording")
    parser.add_argument("--access")
    parser.add_argument("--project")
    parser.add_argument("--shared")
    parser.add_argument("--protect", action="append", default=[])
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.public_history and (not args.offline or not args.project or args.recording or args.access):
            raise ValueError("invalid history mode")
        access = None
        if args.online:
            if not args.access or args.recording or args.confirm:
                raise ValueError("public access required")
            access = read(args.access)
            if not isinstance(access,dict):
                raise ValueError("invalid public access")
        storage = None
        if args.project:
            from catalog_cache import Evidence
            storage = Evidence(args.project, args.shared, args.protect, live=args.online or args.public_history)
        elif args.shared or args.protect or args.confirm:
            raise ValueError("storage options require a project")
        if args.confirm and not args.recording:
            raise ValueError("confirmation needs a recording")
        if args.operation == "audit":
            if args.request:
                raise ValueError("audit takes no request")
            request = dict(schema=1, minecraft="1.12.2", stage="audit", actor="local",
                           decision="inventory", roots=[])
            if args.online:
                request.update(loader=access.get("loader"),side=access.get("side"))
        else:
            if not args.request:
                raise ValueError("missing request")
            request = read(args.request)
        recipes = read(DATA.parent.parent / "recipes.json") if isinstance(request, dict) and (
            args.project or args.online or args.recording or request.get("stage") in ("setup", "packaged")) else None
        document = read(DATA)
        if args.online:
            from catalog_online import online
            report = online(request, document, recipes, access, storage)
        elif args.recording is not None or args.access is not None:
            if not args.recording or not args.access or args.operation != "check":
                raise ValueError("expected recording with controller scope")
            from catalog_listing import rehearse
            report = rehearse(request, document, recipes, read(args.access), read(args.recording),
                              storage=storage, confirm=args.confirm)
        else:
            report = check(request, document, recipes)
            if args.public_history and report["simulation"]:
                raise ValueError("simulated public history")
            if storage:
                report["publicHistory"] = args.public_history
                from catalog_listing import resolve
                resolve(report, request, recipes, storage)
        if storage:
            storage.retain(report)
            if report.get("reportError"):
                report["exitCode"] = 2
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        # A malformed local document can contain private keys, values or paths.
        message = "Check the JSON structure, field names and values."
        if isinstance(exc, OSError) or str(exc) == "expected a local JSON file":
            message = "Cannot read the local file. Check its location and permissions."
        elif str(exc) in ("public access required","invalid public access","wrong public scope",
                          "unapproved public route","empty public scope","expired public access"):
            message = "Check the separate public metadata access file, scope and UTC expiry."
        elif str(exc) == "duplicate JSON key":
            message = "Remove duplicate JSON keys."
        elif str(exc) == "review missing or competing providers":
            message = "Review missing or competing providers. Select an explicit project key."
        elif str(exc) == "unsupported schema or game":
            message = "Use schema 1 and Minecraft 1.12.2."
        report = dict(schema=1, exitCode=4, error=message)
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    print(report["error"] if "error" in report else summary(report), file=sys.stderr)
    return report["exitCode"]


if __name__ == "__main__":
    sys.exit(main())
