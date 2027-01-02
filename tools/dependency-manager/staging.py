"""Offline adapter for a locked, independently provisioned Minecraft 1.12.2 runtime."""
from pathlib import Path
import re
import sys
import uuid

import loader_inputs as loader
from local import read
from model import array, canonical, fields, fingerprint, identifier, relative, require
from preview import prior_files
from stage_checks import (SIDES, selected, shared_roots, sides, TOOLS, arguments, check_children, check_paths, inspect_side,
                          run_json, same_keys, sha, staged, tree)
from storage_io import (Approval, checked, directory, publish, publish_bytes,
                        verify, writer)


def control_settings(store,revision):
    policy = store.controls
    if not policy or not store.binding:
        raise Approval("supply a pinned provision record and separate preparation settings")
    fields(policy,['checkout','name','revision','authorization','protectedRoots','heapMiB',
                   'player','clientQueryResult','hideChatHistory','mods','provided'],['world','jvmArgs','projectJar','leaveMouseAlone',
                    'clientViewDistance','serverViewDistance','runtimeMode','shareInputs'])
    sides(policy)
    require(type(policy.get('shareInputs',False)) is bool, 'invalid shareInputs')
    if 'projectJar' in policy:
        key = identifier(policy['projectJar'])
        require(key not in store.binding['inputs'] and not store.borrowed(key)
                and store.approved(key)['visibility']=='private', "expected a project-local build")
    auth = policy['authorization']
    fields(auth,['source','eulaSource','eulaAccepted','toolkitActions','clientLaunch','serverLaunch'])
    if (policy['checkout']!=str(store.home.parents[1]) or policy['revision']!=revision
            or policy['protectedRoots']!=list(map(str,store.protected))
            or not all(isinstance(auth[k],str) and auth[k].strip() for k in ('source','eulaSource'))
            or auth['eulaAccepted'] is not True or auth['toolkitActions'] is not True
            or any(type(auth[k]) is not bool for k in ('clientLaunch','serverLaunch'))):
        raise Approval("missing or changed local authorization, protected roots or revision")
    fields(policy['provided'],SIDES)
    require(isinstance(policy['mods'],dict), "supply reviewed provider IDs for each mod")
    require(type(policy['heapMiB']) is int and 512<=policy['heapMiB']<=8192, "invalid approved heap")
    require(re.fullmatch('[a-z0-9][a-z0-9-]{0,47}',policy['name']), "invalid runtime name")
    relative(policy['name'])
    return policy


def binding(store,lock,files):
    receipt = store.binding
    recipe = lock.get('recipe')
    require(recipe and recipe['loader']==lock['loader'], "missing base recipe")
    rows = receipt['inputs']
    expected_roles = {k:r['role'] for k,r in rows.items()}
    require({r['id']:r['role'] for r in recipe['required']}==expected_roles,
            "base input roles differ from provisioning")
    spec = read(Path(__file__).with_name('recipes.json'))[lock['loader']]
    require((recipe['version'],recipe['javaMajor'])==(spec['version'],spec['javaMajor']),
            "loader differs from provisioning")
    paths = {k:Path(v) for k,v in receipt['paths'].items()}
    roles = {}
    for key,row in rows.items():
        require(key in files and row['identity']==lock['artifacts'][key] and
                row['targets']==files[key]['targets'], "base artifact differs from provisioning")
        for target in row['targets']:
            roles[target] = row['role']
            verify(paths[target],row['identity'])
    same_keys(paths,roles,'provisioned paths')
    java = loader.java_input(store.roots.get('jdk'),store.provision,spec['javaMajor'])
    require(str(java)==receipt['java'], "JDK binding changed")
    cp = loader.validate(spec,paths,roles)
    require(cp==receipt['classpath'], "provisioned classpath drift")
    if receipt['serverInstall']:
        server = directory(receipt['serverInstall'])
        verify(server/spec['serverArgs'],files[next(k for k,r in rows.items() if r['role']=='server-arguments')])
        for target in cp['server']:
            require(sha(server/target)==sha(paths[target]), "server installation drift")
    for root in receipt['libraryRoots']:
        for _ in tree(Path(root)):
            pass
    return paths,roles,cp


def named_file(store,source,target,item,work,metrics):
    name = target.split('/')[-1]
    if source.name==name:
        return source
    alias = work/'view'/target
    store.check_policy()
    require(checked(source), "missing alias source")
    with source.open('rb') as stream:
        publish(alias,stream,item,before_publish=store.check_policy,publication=store.publication)
    metrics['viewBytes'] = metrics.get('viewBytes',0)+item['bytes']
    return alias


def refresh_scope(store):
    """Only the approved project's binary identity and active revision may rotate."""
    key = store.controls.get('projectJar')
    return fingerprint(dict(store.policy,prepare=dict(store.controls,revision=None),
                            artifacts={k:v for k,v in store.policy['artifacts'].items() if k!=key}))


def build_profile(store,lock,files,base,roles,work,metrics):
    policy = store.controls
    receipt = store.binding
    profile = {key:policy[key] for key in ('authorization','heapMiB','player','hideChatHistory','clientQueryResult')}
    profile.update(schema=1,minecraft='1.12.2',leaveMouseAlone=policy.get('leaveMouseAlone',True),loader=lock['loader'],mods=[],files=[],
                   java=dict(path=receipt['java'],sha256=receipt['javaSha256']),
                   jvmArgs=array(policy.get('jvmArgs',[])),world=policy.get('world',dict(type='FLAT',seed=None)),
                   assets=receipt['assets'],libraryRoots=receipt['libraryRoots'],
                   protectedRoots=list(dict.fromkeys(policy['protectedRoots']+list(map(str,store.roots.values()))
                                  +[str(store.home)]+([str(store.shared)] if store.shared else []))))
    # Absent stays absent, so a profile from before this choice keeps its digest. The importer checks the range.
    profile.update({key:policy[key] for key in ('clientViewDistance','serverViewDistance','runtimeMode','shareInputs') if key in policy})
    fields(profile['world'],['type','seed'])
    profile[lock['loader']] = lock['recipe']['version']
    def pin(t):
        return dict(path=str(base[t]),sha256=expected[t])
    expected,mods = {},{}
    reviewed = set()
    active = sides(profile)
    project = policy.get('projectJar')
    project_mod = None
    for placement in lock['placements']:
        target,key = placement['target'],placement['artifact']
        item = files[key]
        if roles.get(target)=='installer':
            continue  # verified provisioning input, never a game placement
        expected[target] = item['sha256']
        if target in base and '/mods/' not in target:
            continue
        source = base[target] if target in base else store.source_path(key)
        verify(source,item)
        parts = target.split('/')
        require(len(parts)>=3 and parts[0] in SIDES, "unexpected runtime target "+target)
        if parts[1]=='mods':
            require(item['classifier']=='primary', "expected primary runtime mod "+target)
            require(len(parts)==3 and parts[2].endswith('.jar'), "mods require top-level JAR targets")
            reviewed.add(target)
            if parts[0] not in active:
                continue
            if key==project and project_mod:
                require(Path(project_mod['path']).name==parts[2], "project filename differs by side")
                project_mod['sides'].append(parts[0])
                mods[target] = project_mod
            else:
                source = named_file(store,source,target,item,work,metrics)
                mods[target] = dict(path=str(source),sha256=item['sha256'],sides=[parts[0]])
                if key==project:
                    project_mod = mods[target]
        else:
            require(key!=project, "project JAR must target mods")
            require(parts[1] in ('config','scripts'), "unexpected extra target")
            require(target.lower() not in (parts[0]+'/config/devtool/devtool.cfg',) and
                    not {'inbox','client-inbox','results','local-join.secret'}.intersection(target.lower().split('/')),
                    "tool-owned input")
            if parts[0] in active:
                profile['files'].append(dict(target=target,path=str(source),sha256=item['sha256']))
    same_keys(reviewed,policy['mods'],'reviewed mod list')
    require(not project or project_mod, "missing project JAR placement")
    profile['mods'] = [m for t,m in mods.items() if m is not project_mod or t.startswith(m['sides'][0]+'/')]
    profile['clientJar'] = pin(loader.CLIENT)
    profile['metadata'] = {Path(t).name:pin(t) for t in (loader.GAME,loader.LOADER,loader.LWJGL) if t in base}
    if lock['loader']=='cleanroom':
        profile.update(serverInstall=receipt['serverInstall'],serverArgsSha256=expected[loader.ARGUMENTS])
    else:
        profile['serverJar'] = pin(loader.SERVER)
    return profile,expected


def import_runtime(profile,workspace,name):
    return run_json([sys.executable,'-I','-B',str(TOOLS/'cleanroom-runtime/runtime.py'),'prepare',
                     '--profile',str(profile),'--workspace',str(workspace),'--name',name],'runtime importer')


def prepare(store,prior,preview,metrics):
    try:
        return prepare_locked(store,prior,preview,metrics)
    except Exception as exc:
        if 'operationId' in metrics:
            work = store.home/'evidence'/metrics['operationId']
            record = dict(schema=1,status='failed',revision=prior[1],policyDigest=store.policy_digest,
                          bindingDigest=store.binding_hash,name=store.controls['name'],
                          operationId=work.name,error=type(exc).__name__,reason=str(exc),
                          diagnostics=getattr(exc,'__notes__',[]),viewBytes=metrics.get('viewBytes',0),
                          stagedBytes=metrics.get('stagedBytes',0))
            try:
                publish_bytes(work/'failed.json',canonical(record))
            except (OSError,ValueError):
                metrics['evidenceUnavailable'] = True
        raise


def prepare_locked(store,prior,preview,metrics):
    if not prior or not preview['complete'] or preview['proposalDigest']!=prior[1]:
        raise Approval("prepare requires the exact active lock")
    lock,revision = prior
    controls = control_settings(store,revision)
    files = prior_files(lock)
    workspace = directory(store.home.parent)
    name = controls['name']
    root = workspace/'runtime'/name
    def live():
        store.check_policy()
        current = store.current(lock['profile'])
        require(current and current[1]==revision, "active revision changed")
    live()
    if root.parent.exists():
        directory(root.parent)
    require(not root.exists(), "runtime name already in use")
    base,roles,cp = binding(store,lock,files)
    active = sides(controls)
    generated = {c['target']:c['sha256'] for c in lock['recipe'].get('generated',[])
                 if c['target'].split('/')[0] in active}
    check_paths(root,[p['target'] for p in lock['placements']]+list(generated))
    count = sum(lock['artifacts'][p['artifact']]['bytes'] for p in lock['placements']
                if p['target'].startswith(tuple(s+'/mods/' for s in active)))
    sys.path.append(str(TOOLS/'cleanroom-runtime'))
    from disk_budget import Budget
    with Budget('staging', [(store.home, count + 16 * 1024**2)], runtime=root) as budget:
        budget.data['inputBytes'] = count
        operation = uuid.uuid4().hex
        work = directory(store.home/'evidence'/operation,True)
        metrics['operationId'] = operation
        profile,expected = build_profile(store,lock,files,base,roles,work,metrics)
        # All aliases are on disk. Only the receipt/inspection allowance remains here.
        budget.data['viewBytes'] = metrics.get('viewBytes',0)
        budget.progress(count, store.home)
        expected = selected(profile,cp,expected)
        locations = shared_roots(root,profile,expected)
        for side in active:
            arguments(root,profile,cp,side,locations)
        profile_file = work/'profile.json'
        publish_bytes(profile_file,canonical(profile),before_publish=live,publication=store.publication)
        with writer(store.home/'preparations'/(name+'.lock')),store.publication():
            live()
            require(not root.exists(), "runtime name already in use")
            result = import_runtime(profile_file,workspace,name)
        require(result.get('status')=='prepared' and result['root']==str(root), "unexpected importer result")
        count = sum(lock['artifacts'][p['artifact']]['bytes'] for p in lock['placements']
                    if p['target'] in expected and p['target'].split('/')[0] not in locations)
        metrics['stagedBytes'] = count
        manifest = result['manifestSha256']
        live()
        hashes = staged(root,profile,cp,expected,generated,manifest)
        require(result['inputs']==len(expected), "inconsistent importer input count")
        check_children(root,lock,active)
        inspections = {s:inspect_side(root,s,lock,expected,controls) for s in active}
        grants = {key:store.grant_digest(key) for key in store.sharing.used} if store.sharing else {}
        receipt = dict(schema=1,status='prepared',operationId=operation,revision=revision,policyDigest=store.policy_digest,
                       refreshScope=refresh_scope(store),profileName=lock['profile'],
                       recipeDigest=lock['recipeDigest'],bindingDigest=store.binding_hash,
                       inventoryDigest=store.binding['inventoryDigest'],profileDigest=fingerprint(profile),
                       manifestSha256=manifest,root=str(root),files=hashes,inspection=inspections,grants=grants,
                       viewBytes=metrics.get('viewBytes',0),stagedBytes=count)
        with writer(pointer(store).with_suffix('.lock')),writer(store.profile(lock['profile'])/'writer.lock'):
            live()
            require(sha(profile_file)==fingerprint(profile), "preparation profile changed")
            require({p.relative_to(root).as_posix():sha(p) for p in tree(root)}==hashes, "post-inspection drift")
            shared_roots(root,profile,expected,read(root/'runtime.json'))
            binding(store,lock,files)
            for item in files.values():
                require(store.lookup(item)[0], "source no longer available")
            publish_ready(store,work,receipt,live)
        return dict(operationId=operation,receiptDigest=fingerprint(receipt),manifestSha256=manifest,
                    revision=revision,placements=len(expected),generatedCount=len(generated))


def pointer(store):
    return store.home/'preparations'/(store.controls['name']+'.json')


def publish_ready(store,work,receipt,live):
    record = dict(operationId=work.name,receiptDigest=fingerprint(receipt))
    publish_bytes(work/'prepared.json',canonical(receipt),before_publish=live,publication=store.publication)
    publish_bytes(pointer(store),canonical(record),replace=True,before_publish=live,publication=store.publication)
