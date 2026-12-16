"""Coordinate bounded, opt-in acquisition without passing a request to a provider."""
import tempfile
import time

from inspection import inspections
from store import cache_usage
from local import locate, read
from model import Invalid, fields, finding, fingerprint, require
from sources import Client, HTTPS, Unavailable, download, public_source
from storage_io import Approval, Busy, Integrity, directory, writer


class Scope:
    """An independent local approval binds both the request and trust policy."""

    def __init__(self,path,store,req,secret):
        self.secret = secret
        self.path = path
        self.store = store
        self.data = read(path)
        fields(self.data,['schema','checkout','purpose','request','policy','expires','files'])
        require(type(self.data['schema']) is int and self.data['schema']==1 and
                isinstance(self.data['files'],dict) and type(self.data['expires']) is int,
                "invalid acquisition scope")
        if (self.data['checkout']!=str(store.home.parents[1]) or self.data['purpose']!=req['purpose']
                or self.data['request']!=fingerprint(req) or self.data['policy']!=fingerprint(store.entries)):
            raise Approval("acquisition scope mismatch")
        self.check()

    def check(self):
        self.store.check_policy()
        if fingerprint(read(self.path))!=fingerprint(self.data) or time.time()>=self.data['expires']:
            raise Approval("expired or changed acquisition scope")


def fetch(key,art,route,scope,transport,counters):
    store = scope.store
    scope.check()
    root,_,_ = store.paths(art)
    lock = root/'locks'/('acquire-'+fingerprint(art['source']))
    incoming = directory(root/'incoming',True)
    with tempfile.TemporaryFile(dir=incoming) as scratch:
        with writer(lock):
            if store.lookup(dict(art,id=key))[0]:
                scope.check()
                return 'reused'
            client = Client(transport,scope.check,counters,scope.secret)
            download(client,route,art,scratch)
            scratch.flush()
        scope.check()
        store.receive(key,scratch,counters,scope.check)
    return 'verified'


def visible_reports(req,reports,store,prior):
    """Read deferred inspection declarations only for already verified candidates."""
    pending = set()
    for graph in req.get('graph',{}).values():
        for candidate in graph['candidates']:
            if candidate.get('inspect')=='after':
                item = candidate['file']
                try:
                    hit = store.lookup(item)[0]
                except Invalid:
                    hit = None
                if not hit:
                    pending.add(item['sha256'])
    # An exact replay has already accepted the graph. Let the planner check
    # supplied reports against that graph even if a payload must be restored.
    if prior:
        pending.difference_update(a['sha256'] for a in prior[0]['artifacts'].values())
    return [[v for k,v in reports.items() if k not in pending]]


def one(key,art,route,scope,transport,locations,metrics):
    if art['visibility']!='public' or art['basis']=='manual':
        raise Approval("manual-only file")
    store = scope.store
    if locations:
        item = dict(art,id=key,locations=locations)
        local = locate(item,store.roots)[0]
        if local:
            scope.check()
            store.ingest(key,local,metrics)
            return 'local'
    if not route:
        raise Approval("unapproved file")
    return fetch(key,art,route,scope,transport,metrics)


def acquire(args,req,store,prior,plan,transport,totals,secret):
    if transport is None:
        transport = HTTPS()
    reports = inspections(map(read,args.inspection))
    scope = Scope(args.access,store,req,secret) if args.access else None
    decisions,attempted,failures = [],set(),{}
    totals.update(calls=0,transferredBytes=0,retainedBytes=0,acquisitions=decisions)
    def refresh():
        info = visible_reports(req,reports,store,prior if not args.update else None) if reports else []
        return plan(req,store.roots,info,prior,args.update,store)

    report = refresh()
    initial = cache_usage((row['hit'],row['sha256'],row['bytes']) for row in report['inputs'])
    if scope:
        for key,route in scope.data['files'].items():
            art = store.entries.get(key)
            if art and art['visibility']=='public' and art['source']!=public_source(route):
                failures[key] = (3,'provider identity mismatch','review immutable file identity')
                attempted.add(key)
    while args.online and not any(e['code']>=4 for e in report['findings']):
        lock = report['preview']['proposal']
        pending = [r for r in report['inputs'] if not r['hit'] and not r['rejected']
                   and r['id'] not in attempted and r['id'] in lock['artifacts']]
        diagnostic = {k for g in report['decisions'].values() for k in g.get('diagnosticOnly',{})}
        pending = [r for r in pending if r['id'] not in diagnostic]
        if not pending:
            break
        locations = {f['id']:f.get('locations',[]) for f in req['inputs']}
        for solution in report['decisions'].values():
            for key,c in solution.get('selected',{}).items():
                locations[key] = c['file'].get('locations',[])
        for row in pending:
            key = row['id']
            attempted.add(key)
            art = store.approved(key,dict(lock['artifacts'][key],id=key))
            stats = dict(calls=0,transferredBytes=0,retainedBytes=0)
            route = scope.data['files'].get(key)
            try:
                outcome = one(key,art,route,scope,transport,locations.get(key),stats)
            except Approval:
                failures[key] = (3,'approval missing or expired','review scope or import manually')
            except Busy:
                failures[key] = (6,'writer busy','retry after writer finishes')
            except Integrity:
                failures[key] = (5,'integrity check failed','review exact checksums and file')
            except Unavailable as error:
                reason = str(error) if str(error) in ('rate limited','denied or expired file',
                            'unexpected provider status','transfer deadline exceeded','missing CurseForge key',
                            'CurseForge disabled','publisher distribution unavailable') else 'unavailable file'
                failures[key] = (2,reason,'review availability or import manually')
            except (Invalid,ValueError,TypeError,KeyError,RecursionError):
                failures[key] = (4,'unsupported source or metadata','review exact selection')
            except Exception:
                failures[key] = (2,'transfer interrupted','check availability and retry')
            for field in ('calls','transferredBytes','retainedBytes'):
                totals[field] += stats[field]
            if art['visibility']=='public':
                decisions.append(dict(id=key,source=art['source'],sha256=art['sha256'],
                                      outcome='blocked' if key in failures else outcome,**stats))
        report = refresh()
    store.check_policy()
    problems = []
    seen = set()
    public = {k for k,v in store.entries.items() if v['visibility']=='public'}
    for error in report['findings']:
        key = error['chain'][-1] if error['chain'] else ''
        if key in failures and error['reason'] in ('missing receipt','unavailable recipe input'):
            continue
        name = key if key in public else 'local'
        reason = error['reason'] if error['reason'] in ('pending inspection','missing receipt') else 'plan needs review'
        tag = (name,reason,error['code'])
        if tag not in seen:
            problems.append(finding(error['code'],[name],reason,'run local plan for details'))
            seen.add(tag)
    for key,(code,reason,action) in failures.items():
        name = key if key in public else 'local'
        if (name,reason,code) not in seen:
            problems.append(finding(code,[name],reason,action))
            seen.add((name,reason,code))
    access,manual = None,{}
    if scope:
        from curseforge import fallback
        for row in report['inputs']:
            key = row['id']
            route = scope.data['files'].get(key,{})
            if (key in public and not row['hit'] and not row['rejected'] and
                    route.get('provider')=='curseforge' and public_source(route)==store.entries[key]['source']):
                manual[key] = fallback(route,store.entries[key])
        eligible = {k:route for k,route in scope.data['files'].items()
                    if k in public and k not in failures and store.entries[k]['basis']!='manual'}
        access = dict(inherited=False,expires=scope.data['expires'],purpose=req['purpose'],
                      request=scope.data['request'],policy=scope.data['policy'],
                      approved={k:store.entries[k]['source'] for k,route in eligible.items()
                                if route.get('provider')!='curseforge' or route.get('download')})
    return dict(findings=problems,requestDigest=report['requestDigest'],acquisitions=decisions,access=access,
                manualImports=manual,
                offline=not args.online,proposalDigest=report['preview']['proposalDigest'] if not problems else None,
                cache=dict(initial,retainedBytes=totals['retainedBytes']),
                calls=totals['calls'],transferredBytes=totals['transferredBytes'])
