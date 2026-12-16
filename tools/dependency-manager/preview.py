"""Pure projection and comparison. A preview cannot activate a project lock."""
from model import (array, digest, fields, finding, fingerprint, header, identifier,
                   identity, placements, require, side, validate_input)
from solver import solve


def portable_graph(decisions):
    result = {}
    for name, solution in decisions.items():
        if 'selected' not in solution:
            continue
        rows = {}
        for key, selection in solution['selected'].items():
            rows[key] = {k:v for k,v in selection.items() if k != 'file'}
        result[name] = dict(selected=rows, **{k:solution[k] for k in ('provided','pins','roots','order')})
    return result


def project(req, items, inventory, decisions):
    artifacts, targets = {}, []
    for item,record in zip(items, inventory, strict=True):
        key = item['id']
        art = identity(item)
        if record['bytes'] is not None:
            art['bytes'] = record['bytes']
        artifacts[key] = art
        for target in item['targets']:
            targets.append(dict(artifact=key,side=side(target),target=target))
    base = {k:req[k] for k in ('schema','minecraft','loader','purpose','pack') if k in req}
    recipe = req.get('recipe')
    if 'recipe' in req:
        require(isinstance(recipe,dict), "expected recipe")
    return dict(base, profile=req.get('profile','default'), artifacts=artifacts, placements=targets,
                graph=portable_graph(decisions),recipe=recipe,recipeDigest=fingerprint(recipe))


def public_subset(lock,approved=None):
    # No profile, graph, recipe, evidence, generated children or links to private inputs.
    arts = lock['artifacts']
    private = {a['sha256'] for a in arts.values() if a['visibility']=='private'}
    public = {key:a for key,a in arts.items() if a['visibility']=='public' and a['sha256'] not in private}
    if approved is not None:
        public = {k:v for k,v in public.items() if approved.get(k)==v}
        return dict(schema=1,minecraft='1.12.2',artifacts=public,placements=[],
                    omitted=len(arts)-len(public),omittedPlacements=len(lock['placements']))
    return dict(schema=1, minecraft='1.12.2', artifacts=public,
                placements=[p for p in lock['placements'] if p['artifact'] in public],
                omitted=len(arts)-len(public))


def recipe_checks(lock, files, matched):
    recipe = lock['recipe']
    if recipe is None:
        return []
    identifier(recipe['id'])
    identifier(recipe['version'])
    require(recipe['loader']==lock['loader'] and type(recipe['javaMajor']) is int
            and recipe['javaMajor'] > 0, "invalid recipe loader or Java requirement")
    gaps, seen = [], set()
    require(array(recipe['required']), "empty recipe")
    for entry in recipe['required']:
        fields(entry,['id','role','sha256','action'])
        key, role, action = identifier(entry['id']), identifier(entry['role']), entry['action']
        require(key not in seen, "duplicate recipe id")
        seen.add(key)
        require(action in ('manual','locate','acquire','install'), "invalid recipe action")
        expected = entry['sha256']
        chain = [recipe['id'],role,key]
        if expected is None:
            gaps.append(finding(3,chain,"missing independent pin","review a trusted source or manual installation"))
        elif key not in files:
            digest(expected)
            gaps.append(finding(2,chain,"missing recipe input",action))
        elif files[key]['sha256'] != digest(expected):
            gaps.append(finding(5,chain,"recipe digest differs","restore the reviewed input"))
        elif key not in matched:
            gaps.append(finding(2,chain,"unavailable recipe input",action))
    return gaps


def generated(recipe, items):
    if recipe is None:
        return []
    fields(recipe, ['id','loader','version','javaMajor','required'], ['generated'])
    for item in items:
        validate_input(item)
    files = {item['id']:item for item in items}
    children = []
    n = 0
    for child in array(recipe.get('generated',[])):
        fields(child,['target','side','parent','sha256'])
        parent = identifier(child['parent'])
        target = child['target']
        which = side(target)
        require(which == child['side'] and which in ('client','server') and
                target.startswith(which+'/mods/') and target.lower().endswith('.jar'),
                "generated side or path mismatch")
        require(parent in files and any(side(t)==which for t in files[parent]['targets']),
                "missing generated parent on this side")
        while f'generated-{n}' in files:
            n += 1
        children.append(dict(id=f'generated-{n}',source='embedded',sha256=digest(child['sha256']),
                             via=[parent],targets=[target]))
        n += 1
    return children


def unpack(lock):
    fields(lock,['schema','minecraft','purpose','loader','profile','artifacts','placements','graph',
                 'recipe','recipeDigest'],['pack'])
    arts = lock['artifacts']
    require(isinstance(arts,dict), "expected artifact map")
    files = {}
    for key,a in arts.items():
        fields(a,['source','sha256','kind','classifier','visibility'],['version','bytes','basis','upstream'])
        files[identifier(key)] = dict(a,id=key,targets=[])
    for p in array(lock['placements']):
        fields(p,['artifact','side','target'])
        key = identifier(p['artifact'])
        require(key in files and side(p['target'])==p['side'], "dangling placement or side mismatch")
        files[key]['targets'].append(p['target'])
    require(fingerprint(lock['recipe'])==lock['recipeDigest'], "recipe fingerprint mismatch")
    return files


def prior_files(lock):
    files = unpack(lock)
    req = {k:lock[k] for k in ('schema','minecraft','purpose','loader','profile','pack') if k in lock}
    header(dict(req,inputs=list(files.values()),graph=lock['graph']))
    children = generated(lock['recipe'],files.values())
    gaps = recipe_checks(lock,files,set(files))
    require(not gaps and not placements(list(files.values())+children), "invalid prior inventory")
    require(all('bytes' in f for f in files.values()), "prior missing sizes")
    fields(lock['graph'],[],['client','server'])
    for name,g in lock['graph'].items():
        fields(g,['selected','provided','pins','roots','order'])
        require(isinstance(g['selected'],dict), "invalid prior graph")
        candidates = []
        for key,c in g['selected'].items():
            require(key in files, "dangling prior provider")
            fields(c,['provides','embedded','edges','stable'])
            embedded = set(identifier(v) for v in array(c['embedded']))
            provides = c['provides']
            require(isinstance(provides,dict) and embedded <= provides.keys(), "invalid embedded ids")
            candidates.append(dict(file=files[key],minecraft='1.12.2',loader=req['loader'],
                                   stable=c['stable'],requires=c['edges'],
                                   provides={k:v for k,v in provides.items() if k not in embedded},
                                   bundled={k:provides[k] for k in embedded}))
        replay = dict(roots=g['roots'],provided=g['provided'],pins=g['pins'],candidates=candidates,limit=4096)
        solved,errors = solve(replay,req,name,{})
        require(not errors and portable_graph({name:solved})[name]==g, "inconsistent prior graph")
    return files


def changes(old,new):
    rows = []
    for section in sorted(old.keys() | new.keys()):
        if old.get(section) == new.get(section):
            continue
        if section == 'artifacts':
            before,after = old[section],new[section]
            for key in sorted(before.keys() | after.keys()):
                if before.get(key) != after.get(key):
                    rows.append(dict(section=section,id=key,before=before.get(key),after=after.get(key)))
        else:
            rows.append(dict(section=section,before=old.get(section),after=new.get(section)))
    return rows


def restricted_preview(preview,prior):
    """Use plan-local row numbers. Request paths are never authorized for disclosure."""
    result = {k:preview[k] for k in ('proposalDigest','baseDigest','complete')}
    lock = preview['proposal']
    result['publicSubset'] = preview['publicSubset']
    public = result['publicSubset']['artifacts']
    result['changes'] = []
    if not prior:
        return result
    old = prior[0]
    def positions(data):
        rows = {}
        for index,p in enumerate(data['placements'],1):
            rows.setdefault(p['artifact'],[]).append((index,p['side'],p['target']))
        return rows
    before,after = positions(old),positions(lock)
    for slot,key in enumerate(dict.fromkeys([*before,*after]),1):
        a,b = old['artifacts'].get(key),lock['artifacts'].get(key)
        kinds = []
        if not a or not b:
            kinds.append('added' if b else 'removed')
        else:
            if a!=b:
                kinds.append('build' if a['sha256']!=b['sha256'] else 'metadata')
            if before[key]!=after[key]:
                kinds.append('placements')
        if kinds:
            row = dict(slot=slot,kinds=kinds,
                       before=[(i,s) for i,s,_ in before.get(key,[])],
                       after=[(i,s) for i,s,_ in after.get(key,[])])
            if key in public:
                row['publicId'] = key
            result['changes'].append(row)
    for diff in preview['changes']:
        if diff['section'] not in ('artifacts','placements','recipeDigest'):
            result['changes'].append(dict(section=diff['section']))
    return result


def compare(req, items, records, decisions, problems, prior, update,approved=None):
    lock = project(req,items,records,decisions)
    files = unpack(lock)
    hits = {r['id'] for r in records if r['hit']}
    problems.extend(recipe_checks(lock,files,hits))
    observed = req.get('observed',{})
    require(isinstance(observed,dict), "invalid observation map")
    for key,value in observed.items():
        require(key in files, "unknown observed artifact")
        if value is not None:
            identifier(value)
    diff = []
    if prior:
        base,raw_digest = prior
        require(base['profile']==lock['profile'] and base.get('pack')==lock.get('pack'),
                "prior profile or pack mismatch")
        diff = changes(base,lock)
        if diff and (not update or lock['purpose']=='pack'):
            problems.append(finding(4,[lock['profile']],"locked selection differs",
                                    "restore exact pack" if lock['purpose']=='pack' else "review update diff"))
    return dict(proposal=lock,proposalDigest=fingerprint(lock),publicSubset=public_subset(lock,approved),
                baseDigest=prior[1] if prior else None, changes=diff,observed=observed,
                complete=not problems,nonShareable=sorted(k for k,f in files.items()
                    if k not in hits and f['visibility']=='private'))
