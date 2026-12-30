"""Finite, deterministic resolution over one side's local candidates. No I/O."""
from collections import defaultdict
from graphlib import TopologicalSorter, CycleError
import re

from inspection import identities, normalize
from model import array, digest, fields, finding, identifier, require, validate_input


NUMBER = r'[0-9]{1,9}(?:\.[0-9]{1,9}){0,7}'


def number(version):
    if not isinstance(version, str) or not re.fullmatch(NUMBER, version):
        return None
    parts = tuple(map(int, version.split('.')))
    return parts + (0,) * (8 - len(parts))


def release(version):
    """Order of `1.3` and build forms like `1.3-32`, as Forge's ComparableVersion ranks them:
    a build follows its plain version and precedes the next numeric component."""
    if not isinstance(version, str):
        return None
    plain, dash, build = version.partition('-')
    parts = number(plain)
    # Forge compares a numeric hyphen suffix as a nested list, ignoring trailing zeros.
    suffix = number(build if dash else '0')
    if parts is None or suffix is None:
        return None
    return parts, suffix


BOUND = rf'(?:{NUMBER}(?:-{NUMBER})?)?'
CLEANROOM_MINIMUM = re.compile(r'\[(0\.7\.\d{1,9})-alpha,\)')


def accepts(version, spec):
    if not spec:
        return True
    if not version:
        return False
    minimum = CLEANROOM_MINIMUM.fullmatch(spec)
    if minimum:
        actual = re.fullmatch(r'(0\.7\.\d{1,9})-alpha',version)
        return bool(actual and number(actual[1])>=number(minimum[1]))
    if re.fullmatch(r'\[[^,\[\]]+\]', spec):
        return version == spec[1:-1]
    value = release(version)
    if value is None or len(spec) < 4 or spec[0] not in '[(' or spec[-1] not in '])' or spec.count(',') != 1:
        return False
    lo, hi = spec[1:-1].split(',')
    if not (lo or hi) or (lo and release(lo) is None) or (hi and release(hi) is None):
        return False
    return ((not lo or value > release(lo) or (spec[0]=='[' and value==release(lo))) and
            (not hi or value < release(hi) or (spec[-1]==']' and value==release(hi))))


def edge(raw):
    fields(raw, ['mod'], ['optional','range','order'])
    require(type(raw.get('optional', False)) is bool and isinstance(raw.get('range', ''), str),
            "invalid edge flags or range")
    spec = raw.get('range','')
    require(not spec or re.fullmatch(r'\[[A-Za-z0-9_+.-]{1,160}\]|[\[(]'+BOUND+','+BOUND+r'[\])]',spec)
            or (identifier(raw['mod']).lower()=='cleanroom' and CLEANROOM_MINIMUM.fullmatch(spec)),
            f"nonportable or unsupported version range for {identifier(raw['mod'])}: {spec[:160]!r}")
    require(raw.get('order','none') in ('before','after','none'), "invalid ordering constraint")
    return dict(mod=identifier(raw['mod']).lower(), range=raw.get('range',''),
                order=raw.get('order','none'), optional=raw.get('optional',False))


def catalog(graph, req, side, reports):
    options, excluded = {}, {}
    for c in array(graph['candidates']):
        require(isinstance(c, dict) and 'file' in c, "candidate missing file")
        f = c['file']
        validate_input(f)
        require(len(f['targets']) == 1, "one placement per candidate and side")
        key = f['id']
        require(key not in options and key not in excluded, "duplicate candidate id")
        if c.get('minecraft') != '1.12.2' or c.get('loader') != req['loader']:
            excluded[key] = 'wrong Minecraft or loader'
        elif f.get('classifier','primary') != 'primary':
            excluded[key] = 'not a runtime classifier'
        elif not all(t.startswith(side + '/mods/') and t.lower().endswith('.jar') for t in f['targets']):
            excluded[key] = 'wrong side or target'
        else:
            option = normalize(c, side, reports)
            option['edges'] = list(map(edge, option['edges']))
            options[key] = option
    return options, excluded


def constraints(selected, roots, provided, pins, side):
    """Recompute the closure after a choice. Keep paths for diagnostics, not just leaf IDs."""
    have = {mod: (None, version) for mod,version in provided.items()}
    needs = defaultdict(list)
    satisfied_by = defaultdict(list)
    conflicts = set()
    order = {k:set() for k in selected}
    errors = []
    for key, choice in selected.items():
        for mod, version in choice['provides'].items():
            if mod in have:
                errors.append(finding(4, [side,key,mod], "duplicate provider", "choose one provider"))
            else:
                have[mod] = (key,version)
    stack = [(None, e, [side]) for e in roots]
    remaining = 4096
    while stack:
        remaining -= 1
        require(remaining >= 0, "dependency path limit exceeded")
        parent, e, chain = stack.pop()
        mod = e['mod']
        if e['optional'] and mod not in have:
            continue
        path = chain + [mod]
        if mod not in have:
            needs[mod].append((e,path))
            continue
        key, version = have[mod]
        satisfied_by[mod].append((path,e['range']))
        if not accepts(version, e['range']):
            conflicts.add(mod)
        if mod in pins and (key is None or selected[key]['file']['sha256'] != pins[mod]):
            errors.append(finding(4, path, "stale pin", "restore the pinned provider"))
        if key is None:
            continue
        # An order edge between two mods of one file places no file before another: the loader
        # orders the mods inside that file. Its version range is still checked above.
        if parent and parent != key:
            if e['order']=='after':
                order[parent].add(key)
            if e['order']=='before':
                order[key].add(parent)
        if key not in chain[2::2]:
            stack.extend((key, child, path+[key]) for child in selected[key]['edges'])
    for mod in sorted(conflicts):
        for path,spec in satisfied_by[mod]:
            errors.append(finding(4, path, f"cannot jointly verify {have[mod][1]}, requested {spec or 'any'}",
                                  "review version evidence"))
    try:
        sequence = list(TopologicalSorter({k:sorted(v) for k,v in sorted(order.items())}).static_order())
    except CycleError as err:
        sequence = []
        errors.append(finding(4, [side]+err.args[1], "ordering cycle", "review ordering constraints"))
    parents = defaultdict(list)
    for mod, paths in satisfied_by.items():
        key = have[mod][0]
        if key:
            parents[key].extend(path for path,_ in paths if key not in path[2::2])
    return needs, errors, sequence, parents


def solve(graph, req, side, reports):
    fields(graph, ['roots','candidates'], ['provided','pins','limit'])
    roots = [edge(r) for r in array(graph['roots'])]
    require(roots and not any(e['optional'] for e in roots), "require explicit roots")
    provided, pins = identities(graph.get('provided', {})), identities(graph.get('pins', {}))
    for name,version in provided.items():
        identifier(name)
        if version is not None:
            identifier(version)
    for name,h in pins.items():
        identifier(name)
        digest(h)
    candidates, rejected = catalog(graph,req,side,reports)
    limit = graph.get('limit', 1024)
    require(type(limit) is int and 1<=limit<=4096, "invalid search limit")
    choices = [({}, {})]
    failures = []
    considered = {}
    diagnostic = {}
    visited = set()
    while choices:
        chosen, reasons = choices.pop()
        state = tuple(sorted(chosen))
        if state in visited:
            continue
        visited.add(state)
        if len(visited)>limit:
            return {}, [finding(4,[side],"search limit exceeded","narrow the selection")]
        needs, errors, sequence, parents = constraints(chosen, roots, provided, pins, side)
        if len(chosen) > len(diagnostic):
            diagnostic = {k:dict(file=c['file'], paths=sorted(parents[k]) or reasons[k]['paths'])
                          for k,c in chosen.items()}
        branches = {}
        for mod,requests in sorted(needs.items()):
            offered = [(k,c) for k,c in sorted(candidates.items()) if mod in c['provides'] and k not in chosen]
            matching = [(k,c) for k,c in offered if
                        (mod not in pins or pins[mod]==c['file']['sha256']) and
                        (mod in pins or (req['purpose']!='pack' and c['stable'])) and
                        all(accepts(c['provides'][mod],e['range']) for e,_ in requests)]
            for k,c in offered:
                if (k,c) not in matching:
                    considered[k] = 'pin, stability or range incompatible with ' + mod
            why = None
            if not matching:
                why = "no compatible provider or unverifiable range" if offered else "missing provider"
                if mod in pins or req['purpose']=='pack':
                    why = "missing or incompatible exact pin"
            elif len(matching)>1:
                versions = [number(c['provides'][mod]) for _,c in matching]
                if None in versions or len(set(versions))!=len(versions):
                    why = "ambiguous candidates"
                else:
                    matching.sort(key=lambda pair:number(pair[1]['provides'][mod]),reverse=True)
            if why:
                errors.extend(finding(4 if offered or mod in pins else 2,path,
                                      why + (f" for {e['range']}" if e['range'] else ""),
                                      "review candidates and pins") for e,path in requests)
            else:
                branches[mod] = matching
        if errors and not branches:
            failures.extend(errors)
            continue
        if not branches:
            used = {mod for c in chosen.values() for mod in c['provides']}
            stale = {mod for mod in pins if mod not in used or
                     not any(mod in c['provides'] and c['file']['sha256']==pins[mod] for c in chosen.values())}
            if stale:
                failures.append(finding(4,[side]+sorted(stale),"unused or stale pins","check stale selection"))
                continue
            for key in candidates.keys() - chosen.keys():
                rejected[key] = considered.get(key, 'outside closure or lower priority')
            for key in chosen:
                reasons[key] = dict(reasons[key], paths=sorted(parents[key]))
            return dict(order=sequence, reasons=reasons, excluded=rejected,
                        provided=provided, roots=roots, pins=pins, selected=chosen), []
        mod = min(branches, key=lambda k:(len(branches[k]),k))
        for key,c in reversed(branches[mod]):
            if len(choices) + len(visited) >= limit:
                return {}, [finding(4,[side],"search limit exceeded","narrow the selection")]
            considered[key] = 'alternative build or unsatisfied dependency closure'
            explain = 'exact pin' if mod in pins else 'compatible stable build'
            choices.append(({**chosen,key:c},{**reasons,key:dict(mod=mod,reason=explain,
                           paths=[path for _,path in needs[mod]])}))
    return dict(excluded=rejected, diagnosticOnly=diagnostic), failures
