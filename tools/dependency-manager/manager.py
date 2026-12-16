"""Offline dependency planning CLI. Run with python -I -B."""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local import bindings, locate, read
from inspection import inspections
from solver import solve
from model import Invalid, array, finding, fingerprint, header, placements, require, side
from preview import compare, generated, prior_files, restricted_preview
from store import Store, cache_usage
from storage_io import Approval, Busy, Integrity


def inventory(items, roots, problems, store=None):
    records, cache, view, stage = [], {}, {}, []
    def probe(item):
        if store is None:
            return locate(item,roots)
        try:
            return store.lookup(item)
        except (Approval,Integrity) as exc:
            return None,item.get('bytes'),[dict(location='store',reason=str(exc),
                                              code=3 if isinstance(exc,Approval) else 5)]
    located = [probe(item) for item in items]
    sizes = {item['sha256']: size for item, (_, size, _) in zip(items, located) if size is not None}
    verified = {item['sha256']: size for item, (hit, size, _) in zip(items, located) if hit}
    sizes.update(verified)
    for item, (source, _, rejected) in zip(items, located):
        name, targets = item['id'], item['targets']
        size = sizes.get(item['sha256'])
        chain = item.get('via', []) + [name]
        if item.get('bytes', size) != size:
            problems.append(finding(5, chain, "declared size differs from verified content", "correct the pin"))
        records.append(dict(id=name, source=item['source'], sha256=item['sha256'], hit=source,
                            rejected=rejected, bytes=size, targets=targets, chain=chain,
                            sides=sorted(set(map(side, targets)))))
        stage.extend([size] * len(targets))
        if not source:
            cache[item['sha256']] = size
            if rejected:
                problems.append(finding(rejected[0].get('code',5), chain,
                                        f"rejected {rejected[0]['location']}: {rejected[0]['reason']}",
                                        "review approval and supply the exact file"))
            elif store:
                problems.append(finding(2,chain,"missing receipt","import the reviewed file"))
            elif any(loc.split('/')[0] not in roots for loc in item.get('locations', [])):
                aliases = sorted({loc.split('/')[0] for loc in item['locations']} - roots.keys())
                problems.append(finding(3, chain, "source not bound: " + ', '.join(aliases), "bind an approved root"))
            else:
                problems.append(finding(2, chain, "missing file", "locate or request the exact file"))
        for target in targets:
            if side(target) != 'shared' and (not source or source.rsplit('/', 1)[1] != target.rsplit('/', 1)[1]):
                view[(item['sha256'], target.rsplit('/', 1)[1])] = size

    def estimate(values):
        return dict(knownBytes=sum(n for n in values if n is not None),
                    unknownFiles=sum(n is None for n in values))
    return records, dict(cache=estimate(cache.values()), view=estimate(view.values()), game=estimate(stage))


def plan(req, roots, reports=(), prior=None, update=False, store=None):
    header(req)
    if store:
        store.bind_purpose(req)
    require(prior or not update, "update requires a prior lock")
    if prior:
        locked = prior_files(prior[0])
    items = list(req['inputs'])
    info = inspections(reports)
    decisions, problems, parents = {}, [], {}
    for name, graph in sorted(req.get('graph', {}).items()):
        if prior and (not update or req['purpose']=='pack'):
            require(isinstance(graph,dict), "invalid side")
            keep = prior[0]['graph'].get(name,{}).get('selected',{})
            candidates = []
            for c in array(graph.get('candidates')):
                require(isinstance(c,dict) and isinstance(c.get('file'),dict), "invalid candidate")
                key = c['file'].get('id')
                if isinstance(key,str) and key in keep and locked[key]['sha256']==c['file'].get('sha256'):
                    candidates.append(c)
            graph = dict(graph,candidates=candidates)
        result, errors = solve(graph, req, name, info)
        decisions[name] = result
        problems.extend(errors)
        for key, partial in sorted(result.get('diagnosticOnly', {}).items()):
            parents[key] = partial['paths']
            items.append(dict(partial['file'], via=parents[key][0]))
        for key in result.get('order', []):
            candidate = result['selected'][key]['file']
            if candidate['sha256'] not in info and any(
                    row['file']['id']==key and row.get('inspect')=='after' for row in graph['candidates']):
                problems.append(finding(2,[name,key],"pending inspection","supply hash-bound mod-jar info"))
            parents[key] = result['reasons'][key]['paths']
            items.append(dict(candidate, via=parents[key][0]))
    problems.extend(placements(items+generated(req.get('recipe'),items)))
    if req['purpose'] == 'pack':
        if 'pack' not in roots or not roots['pack'].is_dir():
            roots = {key: path for key, path in roots.items() if key != 'pack'}
            problems.append(finding(3, [req['pack']], "pack unavailable", "bind the specified reference"))
        elif not any(item.get('locations') and all(loc.startswith('pack/') for loc in item['locations'])
                     for item in items):
            problems.append(finding(4, [req['pack']], "no pack-specific input", "pin a pack-only file"))
    inventory_problems = []
    records, estimates = inventory(items, roots, inventory_problems,store)
    if store and req['purpose']=='pack':
        for item in items:
            locations = item.get('locations',[])
            if locations and all(loc.startswith('pack/') for loc in locations) and not locate(item,roots)[0]:
                problems.append(finding(4,[req['pack'],item['id']],"pack input unavailable","restore pinned file"))
    for error in inventory_problems:
        problems.append(error)
        key = error['chain'][-1]
        problems.extend(dict(error,chain=path+[key]) for path in parents.get(key, [])[1:])
    preview = compare(req,items,records,decisions,problems,prior,update,
                      store.entries if store and store.sharing else None)
    declared = {item['id'] for item in items}
    estimates['unpricedRecipeInputs'] = sum(entry['id'] not in declared
                                           for entry in req.get('recipe',{}).get('required',[]))
    return dict(requestDigest=fingerprint(req), findings=problems, inputs=records,
                decisions=decisions, estimates=estimates, preview=preview,
                transferredBytes=0, stagedBytes=0)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Invalid(message)


def execute(args,metrics,transport=None,secret=None):
    changing = args.operation in ('grant','revoke')
    require(changing==bool(args.grant_id), "grant and revoke require --grant-id")
    require(args.operation=='provision' or args.replay is None, "replay requires provision")
    managed = args.operation in ('verify','run','refresh')
    require(managed==bool(args.control), "verify, run and refresh require an independent --control file")
    if args.operation=='prepare' or managed:
        require(not args.update, "runtime operations require the exact active revision")
    if args.operation!='acquire':
        require(not args.online and not args.access and not args.curseforge, "acquisition flags require acquire")
    elif args.online and not args.access:
        raise Approval("online acquisition needs --online and a separate --access approval")
    roots = bindings(args.root)
    store = None
    if args.project or args.policy or args.shared or args.protect or args.operation!='plan':
        if not args.project or not args.policy:
            raise Approval("supply project and independent policy")
        policy = read(args.policy)
        if 'sharing' in policy:
            metrics['redact'] = True
        store = Store(args.project,policy,roots,args.shared,args.protect,args.policy)
        require(args.prior is None, "managed profile uses its own current pointer")
    if args.operation!='lock':
        require(args.approve is None and args.base is None, "approval and base are for lock only")
    if changing:
        require(not (args.request or args.id or args.source or args.update or args.inspection or args.root),
                "unexpected settings for permission change")
        if not store.sharing:
            raise Approval("missing local sharing policy")
        return store.sharing.change(store,args.grant_id,revoke=args.operation=='revoke')
    if args.operation=='import':
        require(args.id and args.source and not (args.request or args.update or args.inspection),
                "import requires --id and --source only with storage options")
        return dict(findings=[], imported=store.ingest(args.id,args.source,metrics))
    require(args.request and not (args.id or args.source), "plan and lock require a request")
    req = read(args.request)
    header(req)
    if store:
        store.bind_purpose(req)
    if args.operation=='provision':
        from provision import provision
        require(not args.inspection and not args.update, "provision uses reviewed base recipes only")
        return provision(req,store,args.replay,metrics)
    prior = store.current(req.get('profile','default')) if store else None
    if args.prior:
        prior = read(args.prior,with_digest=True)
    if args.operation=='acquire':
        from acquisition import acquire
        if args.curseforge and args.online and secret is None:
            from curseforge import local_key
            secret = local_key
        return acquire(args,req,store,prior,plan,transport,metrics,secret if args.curseforge else None)
    report = plan(req,roots,map(read,args.inspection),prior,args.update,store)
    if store:
        store.check_policy()
        report['policyDigest'] = store.policy_digest
        report['artifactPolicyDigest'] = fingerprint(store.entries)
        usage = cache_usage((r['hit'],r['sha256'],r['bytes']) for r in report['inputs'])
        report['cache'] = dict(usage,retainedBytes=0)
        report['viewBytes'] = 0
        report['recovery'] = dict(active=prior[1] if prior else None,
                                  unresolved=[r['id'] for r in report['inputs'] if not r['hit']],
                                  private=sorted(k for k,a in store.entries.items() if a['visibility']=='private'),
                                  retention='keep all revisions, sources and unreferenced files')
    if args.operation=='lock' and not report['findings']:
        report['revision'] = store.activate(report['preview'],args.approve,args.base)
        report['recovery']['active'] = report['revision']
    if args.operation=='prepare' and not report['findings']:
        from staging import prepare
        report.update(prepare(store,prior,report['preview'],metrics))
    if managed and not report['findings']:
        from managed import operate
        report.update(operate(args,store,prior,report,metrics))
    if store and store.sharing:
        report['preview'] = restricted_preview(report['preview'],prior)
    return report


def sharing_summary(report):
    """Keep full private selections, evidence and dependency chains out of CLI output."""
    allowed = ('operation','schema','status','exitCode','revision','permission','cache','calls',
               'requestDigest','policyDigest','proposalDigest','offline','viewBytes','transferredBytes',
               'stagedBytes','elapsedMs','inventoryDigest','operationId','acquisitions','manualImports','access',
               'bindingDigest','receiptDigest','manifestSha256','evidenceUnavailable','artifactPolicyDigest',
               'runId','runDigest','outcome')
    result = {k:report[k] for k in allowed if k in report}
    if 'outcome' in result:
        summary = result['outcome']
        numbers = {name:str(i) for i,name in enumerate(sorted(summary['criteria']),1)}
        result['outcome'] = dict(summary,criteria={numbers[k]:v for k,v in summary['criteria'].items()},
                                 verifiedCriteria=[numbers[k] for k in summary.get('verifiedCriteria',[])])
    if 'preview' in report:
        result['preview'] = report['preview']
        result['matched'] = sum(bool(row['hit']) for row in report['inputs'])
        result['requested'] = len(report['inputs'])
    actions = {2:'supply the approved input',3:'review checkout, purpose, grant and expiry',
               4:'review local input and policy',5:'verify the exact approved build',
               6:'retry after the writer finishes'}
    result['findings'] = [finding(code,[],'restricted operation blocked',actions.get(code,'review local state'))
                          for code in sorted({e['code'] for e in report['findings']})]
    return result


def main(argv,*,transport=None,secret=None):
    started = time.monotonic()
    parser = Parser(allow_abbrev=False)
    parser.add_argument('operation', choices=['plan','import','lock','acquire','provision','grant','revoke',
                                              'prepare','verify','run','refresh'])
    parser.add_argument('--control')
    parser.add_argument('--grant-id')
    parser.add_argument('--replay')
    parser.add_argument('--online',action='store_true')
    parser.add_argument('--curseforge',action='store_true')
    parser.add_argument('--access')
    for option in ('request','project','shared','policy','source','id','approve','base'):
        parser.add_argument('--'+option)
    parser.add_argument('--protect', action='append', default=[])
    parser.add_argument('--inspection', action='append', default=[])
    parser.add_argument('--prior')
    parser.add_argument('--update', action='store_true')
    parser.add_argument('--root', action='append', default=[], metavar='ALIAS=PATH')
    operation = 'plan'
    metrics = dict(hits=0,reusedBytes=0,retainedBytes=0)
    try:
        args = parser.parse_args(argv)
        operation = args.operation
        report = execute(args,metrics,transport,secret)
    except (Approval,Integrity,Busy) as error:
        code = {Approval:3,Integrity:5,Busy:6}[type(error)]
        reason = "check acquisition approval or store" if operation=='acquire' else str(error)
        report = dict(findings=[finding(code,[],reason,"review scope or retry after correction")])
    except OSError as error:
        report = dict(findings=[finding(4,[],type(error).__name__+" during local I/O",
                                        "check permissions, disk space or interference and retry")])
    except (ValueError, RecursionError) as error:
        reason = "invalid acquisition input" if operation=='acquire' else str(error)
        report = dict(findings=[finding(4, [], reason, "check local input and schema")])
    except Exception as error:
        report = dict(findings=[finding(7, [], type(error).__name__, "report unexpected failure")])
    errors = report['findings']
    code = max((e['code'] for e in errors), default=0)
    state = {'plan':'resolved','import':'imported','lock':'locked','acquire':'resolved',
             'provision':'provisioned','grant':'granted','revoke':'revoked','prepare':'prepared',
             'verify':'ready','run':'completed','refresh':'refreshed'}[operation]
    report.update(schema=1, operation=operation, status='blocked' if code else state, exitCode=code)
    if operation in ('prepare','refresh','run') and 'operationId' in metrics:
        report['operationId'] = metrics['operationId']
        if metrics.get('evidenceUnavailable'):
            report['evidenceUnavailable'] = True
    if operation!='plan':
        report.setdefault('transferredBytes',0)
        report.update(elapsedMs=round(1000*(time.monotonic()-started)),stagedBytes=metrics.get('stagedBytes',0),
                      viewBytes=metrics.get('viewBytes',0))
    if operation=='provision':
        report['cache'] = {k:metrics.get(k,0) for k in ('hits','retainedBytes','reusedBytes','localBytes','grantedBytes')}
    if operation=='import':
        report['cache'] = {k:metrics[k] for k in ('hits','reusedBytes','retainedBytes')}
    if operation=='acquire':
        report.setdefault('acquisitions',metrics.get('acquisitions',[]))
        report['calls'] = metrics.get('calls',0)
        report['transferredBytes'] = metrics.get('transferredBytes',0)
        report.setdefault('cache',dict(retainedBytes=metrics['retainedBytes']))
    if metrics.get('redact') or operation in ('grant','revoke'):
        report = sharing_summary(report)
        errors = report['findings']
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    rows = report.get('inputs', [])
    if 'imported' in report:
        print("imported",report['imported']['id'],report['imported']['sha256'],file=sys.stderr)
        return code
    inventory_summary = (f"{sum(bool(r['hit']) for r in rows)}/{len(rows)} files matched"
                         if rows else "no inventory files")
    if 'matched' in report:
        inventory_summary = f"{report['matched']}/{report['requested']} files matched"
    elif operation in ('grant','revoke','import'):
        inventory_summary = 'private operation'
    if operation=='acquire':
        inventory_summary = f"{report.get('calls',0)} calls, {report['transferredBytes']} bytes received"
    if 'inventoryDigest' in report:
        inventory_summary = f"inventory {report['inventoryDigest']}, {report['viewBytes']} view bytes"
    print(f"{report['status']}: {inventory_summary}, {len(errors)} findings", file=sys.stderr)
    for row in rows:
        if row['hit']:
            print(row['id'],row['hit'],row['bytes'],'bytes',file=sys.stderr)
    if 'receiptDigest' in report:
        print('preparation receipt',report['receiptDigest'],file=sys.stderr)
    elif 'revision' in report:
        print("active revision",report['revision'],file=sys.stderr)
    elif report.get('preview',{}).get('baseDigest'):
        print(len(report['preview']['changes']), 'lock changes, preview only',file=sys.stderr)
    for e in errors:
        print(' -> '.join(e['chain']) or 'request', e['reason'], e['action'], sep=' | ', file=sys.stderr)
    for key,item in report.get('manualImports',{}).items():
        print(f"Manual import {key} | CurseForge project {item['project']} file {item['file']} | "
              f"{item['filename']} | {item['bytes']} bytes | SHA-256 {item['sha256']}",file=sys.stderr)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
