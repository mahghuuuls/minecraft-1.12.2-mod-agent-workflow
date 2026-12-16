"""Normalize already inspected, hash-bound mod-jar info -Json records."""
from model import array, digest, fields, identifier, require


def inspections(reports):
    result = {}
    for report in reports:
        for entry in array(report):
            require(isinstance(entry, dict) and entry.get('classesScanned') is True,
                    "expected mod-jar info with classes scanned")
            key = entry.get('sha256')
            require(isinstance(key, str), "inspection digest missing")
            key = digest(key.lower())
            require(key not in result, "duplicate inspection")
            result[key] = entry
    return result


def read_info(info, side):
    mods, edges = {}, []
    for mod in array(info.get('mods')):
        require(isinstance(mod, dict), "malformed inspected mod")
        if not mod.get('class'):
            require(str(mod.get('note', '')).startswith('declared in mcmod.info only'),
                    "unverified mod entry")
            continue
        name = identifier(mod.get('modId')).lower()
        require(name not in mods, f"repeated @Mod {name}")
        mods[name] = mod.get('version') or None
        for row in array(mod.get('dependencies')):
            require(isinstance(row, dict) and row.get('known') is True, "unknown dependency instruction")
            kind = row.get('instruction')
            require(isinstance(kind, str), "missing dependency instruction")
            for suffix in ('client', 'server'):
                if kind.endswith('-' + suffix):
                    if suffix != side:
                        kind = None
                    else:
                        kind = kind.removesuffix('-' + suffix)
                    break
            if kind is None:
                continue
            require(kind in ('required','after','before','required-after','required-before'),
                    "unsupported dependency instruction")
            required = kind.startswith('required')
            require(row.get('required') is required, "inconsistent dependency flags")
            edges.append(dict(mod=identifier(row.get('modId')), range=row.get('range', ''),
                              optional=not required, order=kind.split('-')[-1] if kind != 'required' else 'none'))
    return mods, edges


def identities(values):
    require(isinstance(values,dict), "expected capability map")
    result = {identifier(name).lower():value for name,value in values.items()}
    require(len(result) == len(values), "duplicate case-insensitive identity")
    return result


def normalize(candidate, side, reports):
    fields(candidate, ['file','minecraft','loader'], ['provides','bundled','requires','stable','inspect'])
    item = candidate['file']
    deferred = candidate.get('inspect') == 'after'
    require((deferred or type(candidate.get('inspect', False)) is bool)
            and type(candidate.get('stable', True)) is bool, "invalid inspection or stability flags")
    providers, edges = {}, []
    if candidate.get('inspect') and (not deferred or item['sha256'] in reports):
        info = reports.get(item['sha256'])
        require(info is not None, f"inspection missing for {item['id']}")
        providers, edges = read_info(info, side)
        if deferred:
            expected = identities(candidate.get('provides',{}))
            require(providers and all(k in providers and (v is None or providers[k]==v)
                                      for k,v in expected.items()), "inspected provider differs from catalog")
    for group in ('provides', 'bundled'):
        if deferred and group=='provides' and item['sha256'] in reports:
            continue
        extra = identities(candidate.get(group, {}))
        for name, version in extra.items():
            require(name not in providers, f"duplicate provider {name}")
            providers[identifier(name)] = version
    require(providers, f"no mod ID for {item['id']}, supply reviewed capabilities")
    for version in providers.values():
        if version is not None:
            identifier(version)
    return dict(file=item, provides=providers, embedded=sorted(identities(candidate.get('bundled', {}))),
                edges=edges + array(candidate.get('requires', [])), stable=candidate.get('stable', True))
