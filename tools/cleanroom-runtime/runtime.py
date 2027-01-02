#!/usr/bin/env python3
"""CLI for isolated Minecraft 1.12.2 packaged Cleanroom test sessions."""
import argparse
import json
from pathlib import Path
import platform
import sys

# Python's isolated mode (-I) leaves the script's folder off the import path; the sibling modules live there.
TOOL = str(Path(__file__).resolve().parent)
if sys.path[:1] != [TOOL]:
    sys.path.insert(0, TOOL)

sys.path.append(str(Path(TOOL).parent / 'quiet-time'))
from common import read_json  # noqa: E402
from quiet_time import job  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('--profile', required=True)
    prep.add_argument('--workspace', required=True)
    prep.add_argument('--name', required=True)
    assess_cmd = sub.add_parser('assess', help='compare one stopped runtime with the proposed profile')
    for name in ('root', 'profile', 'sha256'):
        assess_cmd.add_argument('--' + name, required=True)
    assess_cmd.add_argument('--state', choices=('continue', 'restored', 'fresh', 'independent'), required=True)
    assess_cmd.add_argument('--project-jar')
    swap = sub.add_parser('refresh', help='replace the pinned project JAR on its prepared sides')
    swap.add_argument('--root', required=True)
    swap.add_argument('--jar', required=True)
    swap.add_argument('--from-sha256', required=True)
    swap.add_argument('--sha256', required=True)
    run = sub.add_parser('run')
    run.add_argument('--root', required=True)
    run.add_argument('--plan', required=True)
    retiring = sub.add_parser('retire', help='check (plan) or remove (apply) a stopped runtime whose pack holds its evidence')
    retiring.add_argument('mode', choices=('plan', 'apply'))
    retiring.add_argument('--root', required=True)
    retiring.add_argument('--pack', help="the owning evidence pack's manifest.json; omit only for a runtime with no evidence")
    retiring.add_argument('--records', required=True, help='folder that keeps <name>/runtime.json and profile.json')
    retiring.add_argument('--log', required=True, help='retirement log file to append to')
    retiring.add_argument('--reason', required=True, help='one line for the log')
    retiring.add_argument('--sha256', help="runtime.json's SHA-256 as recorded at its prepare")
    batch = sub.add_parser('retire-batch', help='retire a bounded group covered by one pack')
    batch.add_argument('mode', choices=('plan', 'apply'))
    batch.add_argument('--root', action='append', required=True)
    for name in ('pack', 'records', 'log', 'reason'):
        batch.add_argument('--' + name, required=True)
    batch.add_argument('--plan-sha256')
    args = parser.parse_args()
    try:
        if platform.system() != 'Windows':
            raise ValueError('Windows x64 and CPython 3.11+ are required')
        plan = read_json(args.plan) if args.action == 'run' else {}
        with job('cleanroom-runtime ' + args.action):  # waits while another project measures times
            if args.action == 'prepare':
                from prepare import prepare
                result = prepare(args.profile, args.workspace, args.name)
            elif args.action == 'assess':
                from assess import assess
                result = assess(args.root, args.profile, args.sha256, args.state, args.project_jar)
            elif args.action == 'refresh':
                from refresh import refresh
                result = refresh(args.root, args.jar, args.from_sha256, args.sha256)
            elif args.action in ('retire', 'retire-batch'):
                from retire import retire, retire_batch
                from disk_budget import measure_retirement
                def operation():
                    common = (args.mode, args.root, args.pack, args.records, args.log, args.reason)
                    if args.action == 'retire':
                        return retire(*common, args.sha256)
                    return retire_batch(*common, args.plan_sha256)
                result = operation() if args.mode == 'plan' else measure_retirement(operation)
            else:
                from session import Session
                result = Session(args.root, plan).run()
        print(json.dumps(result), flush=True)
        return 1 if result.get('status') == 'failed' else 0
    except Exception as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
