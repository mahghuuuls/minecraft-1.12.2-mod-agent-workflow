"""Provision reviewed base inputs. No network, installer, runtime preparation or Java invocation."""
from pathlib import Path
import re
from uuid import uuid4

import loader_inputs as loader
from store import cache_usage
from local import locate, read
from model import canonical, digest, fields, finding, fingerprint, placements, require
from preview import generated, project, recipe_checks
from storage_io import (Approval, Integrity, checked, directory, match, publish,
                        publish_bytes, verify, writer)


def selection(req,store):
    require(req['purpose']=='minimal-'+req['loader'] and not req.get('graph'),
            "provision requires a base recipe without integration candidates")
    recipe = req.get('recipe')
    require(isinstance(recipe,dict), "supply a reviewed recipe")
    spec = read(Path(__file__).with_name('recipes.json'))[req['loader']]
    items = req['inputs']
    children = generated(recipe,items)
    require(not placements(items+children), "conflicting recipe targets")
    require(recipe['version']==spec['version'] and recipe['javaMajor']==spec['javaMajor'],
            "unsupported loader release or Java major")
    files = {item['id']:item for item in items}
    for key,item in files.items():
        store.approved(key,item)
    lock = project(req,items,items,{})
    gaps = recipe_checks(lock,files,set(files))
    if gaps:
        return None,gaps
    if not store.provision:
        raise Approval("independent provision approval required")
    fields(store.provision,['selection','java','release'])
    if fingerprint(lock)!=store.provision['selection']:
        raise Approval("layout differs from independently reviewed selection")
    for key in ('java','release'):
        digest(store.provision[key])
    roles = {r['id']:r['role'] for r in recipe['required']}
    require(files.keys()==roles.keys(), "unaccounted provisioning input")
    for key,version in req.get('observed',{}).items():
        require(key in files and (version is None or isinstance(version,str)),
                "invalid provider observation")
    return (spec,files,roles),[]


def check_layout(spec,files,roles):
    fixed = {'minecraft-metadata':loader.GAME,'loader-metadata':loader.LOADER,
             'minecraft-client':loader.CLIENT,'asset-index':loader.ASSETS,'loader':spec['loaderTarget']}
    if 'serverArgs' in spec:
        fixed.update({'lwjgl-metadata':loader.LWJGL,'server-arguments':loader.ARGUMENTS,
                      'installer':'inputs/installer.jar'})
    else:
        fixed['vanilla-server'] = loader.SERVER
    expected = set(fixed)|set(spec['mods'])
    found,keys = set(),{}
    for key,item in files.items():
        role = roles[key]
        targets = item['targets']
        if role in expected:
            require(role not in found, "duplicate base input "+role)
            found.add(role)
        if role in fixed:
            require(targets==[fixed[role]], "wrong target for "+role)
        elif role in spec['mods']:
            version = item.get('version')
            names = {'fugue':'+Fugue-', 'scalar':'Scalar Legacy-', 'toolkit':'agenttesttoolkit-'}
            name = names[role]+str(version)+'.jar'
            require(version in spec['mods'][role] and item.get('classifier','primary')=='primary'
                    and sorted(targets)==['client/mods/'+name,'server/mods/'+name],
                    "wrong support version, filename or side for "+role)
        elif role in ('library','native'):
            require(len(targets)==1 and targets[0].startswith('libraries/') and
                    targets[0].endswith('.jar') and ';' not in targets[0], "invalid library placement")
        elif role=='asset':
            require(len(targets)==1 and targets[0].startswith('assets/objects/'), "invalid asset placement")
        else:
            require(False,"unexpected base role "+role)
        if role in ('minecraft-client','vanilla-server','asset-index','asset'):
            require(item.get('visibility','private')=='private', "keep game inputs project-local")
        if role in ('installer','loader'):
            require(item.get('version')==spec['version'], "loader release mismatch")
        for target in targets:
            keys[target] = key
    require(found==expected,"missing base roles "+str(sorted(expected-found)))
    return keys


def resolve(store,files,roles,metrics):
    sources,local,gaps,hits,origins = {},{},[],[],{}
    roots = {k:p for k,p in store.roots.items() if k!='jdk'}
    for key,item in files.items():
        hit = store.lookup(item)[0]
        if hit:
            sources[key] = store.source_path(key)
            origins[key] = hit
            hits.append((hit,item['sha256'],item['bytes']))
            continue
        location,_,rejected = locate(item,roots)
        if not location:
            action = ('supply a separately verified server installation' if roles[key]=='server-arguments'
                      else 'bind the exact local file or use a separately approved import')
            gaps.append(finding(5 if rejected else 2,[roles[key],key],
                                'wrong installation bytes' if rejected else 'missing provision input',action))
            continue
        alias,tail = location.split('/',1)
        sources[key] = roots[alias]/tail
        verify(sources[key],item)
        local[key] = location
        origins[key] = location
    metrics.update(cache_usage(hits))
    return sources,local,gaps,origins


def existing_server(store,spec,cp,files,keys):
    server = store.roots.get('server')
    if server is not None:
        require('serverArgs' in spec, "standard Forge uses the vanilla server JAR")
        verify(server/spec['serverArgs'],files[keys[loader.ARGUMENTS]])
        for target in cp['server']:
            verify(server/target,files[keys[target]])
    return server


def portable(spec,files,keys,roles,cp):
    # Ordered slots let another project bind private inputs without disclosing names or hashes.
    slots,rows = {},[]
    for target,key in keys.items():
        slots[target] = len(rows)
        item = files[key]
        row = dict(role=roles[key])
        if item.get('visibility')=='public':
            row.update(target=target,sha256=item['sha256'],bytes=item['bytes'],source=item['source'])
        else:
            row['local'] = True
        rows.append(row)
    order = {kind:[slots[t] for t in targets] for kind,targets in cp.items()}
    return dict(schema=1,minecraft='1.12.2',loader='cleanroom' if 'serverArgs' in spec else 'forge',
                version=spec['version'],javaMajor=spec['javaMajor'],files=rows,order=order)


def materialize(store,spec,files,keys,sources,cp,server,metrics):
    # A unique work directory is usable only with its final local record.
    work = directory(store.home/'work'/uuid4().hex,True)
    view = work/'view'
    paths = {t:sources[k] for t,k in keys.items()}
    def copy(target,dest):
        store.check_policy()
        source = paths[target]
        require(checked(source), "provision source disappeared")
        item = files[keys[target]]
        with source.open('rb') as stream:
            publish(dest,stream,item,before_publish=store.check_policy,publication=store.publication)
        metrics['viewBytes'] = metrics.get('viewBytes',0)+item['bytes']
        paths[target] = dest

    assets = store.roots.get('assets')
    asset_files = [t for t in keys if t.startswith('assets/')]
    if not assets or not all(paths[t]==assets/t.split('/',1)[1] for t in asset_files):
        assets = view/'assets'
        for t in asset_files:
            copy(t,view/t)
    libraries = store.roots.get('libraries')
    client_libs = {t for t in cp['client'] if t.startswith('libraries/')}
    if libraries:
        for t in client_libs:
            verify(libraries/t[len('libraries/'):],files[keys[t]])
    for target in keys:
        if target.startswith('libraries/'):
            if server and target in cp['server'] and target not in cp['client']:
                paths[target] = server/target
            elif libraries and target in client_libs and (server or target not in cp['server']
                                                         or 'serverArgs' not in spec):
                paths[target] = libraries/target[len('libraries/'):]
            else:
                copy(target,view/target)
        if '/mods/' in target and paths[target].name!=target.split('/')[-1]:
            copy(target,view/target)
    if 'serverArgs' in spec:
        if server:
            paths[loader.ARGUMENTS] = server/spec['serverArgs']
        else:
            server = view
            copy(loader.ARGUMENTS,view/spec['serverArgs'])
    return work,paths,assets,server


def provision(req,store,replay,metrics):
    store.bind_purpose(req)
    selected,gaps = selection(req,store)
    if gaps:
        return dict(findings=gaps)
    spec,files,roles = selected
    keys = check_layout(spec,files,roles)
    target_roles = {t:roles[k] for t,k in keys.items()}
    jdk = store.roots.get('jdk')
    java = loader.java_input(jdk,store.provision,spec['javaMajor'])
    sources,local,gaps,origins = resolve(store,files,roles,metrics)
    if gaps:
        return dict(findings=gaps)
    store.check_policy()
    paths = {t:sources[k] for t,k in keys.items()}
    try:
        cp = loader.validate(spec,paths,target_roles)
    except (KeyError,TypeError,AttributeError,IndexError,re.error) as exc:
        raise Integrity("malformed or incomplete loader metadata") from exc
    server = existing_server(store,spec,cp,files,keys)
    inventory = portable(spec,files,keys,roles,cp)
    revision = fingerprint(inventory)
    root = store.shared or store.home/'private'
    record = root/'v1'/'recipes'/revision/'inventory.json'
    if replay is not None:
        require(digest(replay)==revision and match(record,canonical(inventory)),
                "recipe replay differs or inventory missing")
    # No unverified installer output is admitted. Only already pinned public bytes are imported.
    for key,location in local.items():
        if files[key].get('visibility')=='public':
            stats = {}
            try:
                store.ingest(key,location,stats)
            finally:
                metrics['retainedBytes'] += stats.get('retainedBytes',0)
            sources[key] = store.paths(store.entries[key])[1]
    work,bound,assets,install = materialize(store,spec,files,keys,sources,cp,server,metrics)
    for target,key in keys.items():
        verify(bound[target],files[key])
    if install:
        verify(install/spec['serverArgs'],files[keys[loader.ARGUMENTS]])
        for target in cp['server']:
            verify(install/target,files[keys[target]])
    loader.java_input(jdk,store.provision,spec['javaMajor'])
    store.check_policy()
    with writer(root/'v1'/'locks'/('recipe-'+revision)):
        if not match(record,canonical(inventory)):
            publish_bytes(record,canonical(inventory),before_publish=store.check_policy,
                          publication=store.publication)
    inputs = {k:dict(origin=origins[k],identity=store.entries[k],targets=f['targets'],role=roles[k])
              for k,f in files.items()}
    for key,row in inputs.items():
        if store.borrowed(key):
            row['grant'] = store.grant_digest(key)
    evidence = dict(schema=1,inventoryDigest=revision,selection=store.provision['selection'],
                    requestDigest=fingerprint(req),inputs=inputs,metrics=metrics,
                    javaSha256=store.provision['java'],releaseSha256=store.provision['release'],
                    java=str(java),assets=str(assets),serverInstall=str(install) if install else None,
                    libraryRoots=[str(store.roots.get('libraries',work/'view'/'libraries'))],
                    paths={t:str(p) for t,p in bound.items()},
                    classpath=cp,observed=req.get('observed',{}),
                    generated=req['recipe'].get('generated',[]))
    publish_bytes(work/'provision.json',canonical(evidence),before_publish=store.check_policy,
                  publication=store.publication)
    return dict(findings=[],inventoryDigest=revision,bindingDigest=fingerprint(evidence),selection=evidence['selection'],
                operationId=work.name,replayed=replay is not None,localInputs=len(local),
                requestDigest=evidence['requestDigest'],
                loader=req['loader'],version=spec['version'],javaMajor=spec['javaMajor'],
                placements=len(keys),natives=len(cp['natives']),installerExecuted=False)
