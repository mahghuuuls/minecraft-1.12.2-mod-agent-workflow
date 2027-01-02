"""Independent checks of the importer output and mod-jar reports. No game execution."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import zipfile

from inspection import identities, read_info
import loader_inputs as loader
from local import read
from model import Invalid, array, canonical, identifier, relative, require
from solver import constraints, edge
from storage_io import checked, directory, Integrity

TOOLS = Path(__file__).resolve().parents[1]
SIDES = ('client','server')


def sha(path):
    require(checked(path), "missing staged file "+path.name)
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def tree(root):
    """Never traverse a linked directory or silently skip unreadable inputs."""
    pending = [directory(root)]
    while pending:
        for child in pending.pop().iterdir():
            if child.is_dir():
                pending.append(directory(child))
            else:
                require(checked(child), "unreadable staged input")
                yield child


def same_keys(actual,expected,kind):
    missing = sorted(set(expected)-set(actual))
    extra = sorted(set(actual)-set(expected))
    require(not missing and not extra, f"{kind} mismatch, missing {missing}, extra {extra}")


def player_uuid(name):
    value = hashlib.md5(('OfflinePlayer:'+name).encode()).digest()
    return uuid.UUID(bytes=value,version=3)


def sides(profile):
    mode = profile.get('runtimeMode','paired')
    require(mode in ('paired','client','server'), 'invalid runtimeMode')
    return SIDES if mode=='paired' else (mode,)


def selected(profile,cp,expected):
    # Project the independently verified provisioning recipe onto the requested side only.
    active = sides(profile)
    if active==SIDES:
        return expected
    needed = set(cp[active[0]]) | {loader.LOADER}
    if active==('server',):
        needed.add(loader.ARGUMENTS if profile['loader']=='cleanroom' else loader.GAME)
    else:
        needed.update([loader.GAME,loader.LWJGL,*cp['natives']])
    return {t:h for t,h in expected.items() if t in needed or t.startswith(active[0]+'/')
            or (active==('client',) and t.startswith('assets/'))}


def shared_roots(root,profile,expected,manifest=None):
    locations = {}
    identities = {}
    if profile.get('shareInputs'):
        for kind in ('assets','libraries','minecraft'):
            items = sorted((t,h) for t,h in expected.items() if t.startswith(kind+'/'))
            if not items:
                continue
            identity = hashlib.sha256(json.dumps(items,separators=(',',':')).encode()).hexdigest()
            identities[kind] = identity
            folder = root.parent.parent/'runtime-inputs'/identity[:20]
            locations[kind] = folder
            if manifest is not None:
                actual = {p.relative_to(folder).as_posix():sha(p) for p in tree(folder)}
                require(actual==dict(items), 'shared input bytes changed '+kind)
    if manifest is not None:
        require(manifest.get('sharedInputs',{})==identities, 'shared input location drift')
        require(sides(profile)==sides(manifest), 'runtime mode drift')
    return locations


def placed(root,target,locations):
    return locations.get(target.split('/')[0],root)/target


def arguments(root,profile,cp,side,locations=None):
    """Reconstruct the ordered arguments from approved inputs and selected placement."""
    locations = locations or {}
    clean = profile['loader']=='cleanroom'
    client = side=='client'
    tokens = ['-Xms256M',f"-Xmx{profile['heapMiB']}M",'-Dfile.encoding=UTF-8',*profile['jvmArgs']]
    query = profile['clientQueryResult'] if client else 'cancel'
    if query!='none':
        tokens.append('-Dfml.queryResult='+query)
    paths = list(dict.fromkeys(cp[side])) if client else cp[side]
    tokens += ['-Djava.library.path='+str(root/'natives'),'-cp',';'.join(str(placed(root,t,locations)) for t in paths)]
    if clean:
        tokens += ['top.outlands.foundation.boot.Foundation','--tweakClass',
                   loader.TWEAKER if client else loader.SERVER_TWEAKER]
        if not client:
            tokens.append('nogui')
        version = '1.12.2-Cleanroom-'+profile['cleanroom']
    elif client:
        tokens += ['net.minecraft.launchwrapper.Launch','--tweakClass',loader.TWEAKER,'--versionType','Forge']
        pin = profile['metadata'][Path(loader.LOADER).name]
        metadata,actual = read(Path(pin['path']),with_digest=True)
        require(actual==pin['sha256'], "Forge version metadata changed")
        version = metadata['id']
    else:
        tokens += ['net.minecraftforge.fml.relauncher.ServerLaunchWrapper','nogui']
    if client:
        tokens += ['--username',profile['player'],'--version',version,'--gameDir',str(root/'client'),
                   '--assetsDir',str(placed(root,'assets',locations)),'--assetIndex','1.12','--uuid',player_uuid(profile['player']).hex,
                   '--accessToken','0','--userType','legacy','--width','960','--height','540']
    require(';' not in str(root), "classpath separator in runtime path")
    result = [token.replace('\\','/') for token in tokens]
    command = [profile['java']['path']]+(['@'+str(root/(side+'.args'))] if clean else result)
    require(len(subprocess.list2cmdline(command).encode('utf-16-le'))//2 < 32000,
            "launch command exceeds Windows limit")
    return result


def check_paths(root,targets):
    for target in targets:
        path = root/relative(target)
        require(len(str(path).encode('utf-16-le'))//2 < 32767 and
                all(len(part.encode('utf-16-le'))//2<=255 for part in path.parts),
                "Windows path or component too long "+target)


def check_children(root,lock,active=SIDES):
    # The importer manifest flattens all parents into one map. Ask the same
    # parser for the per-JAR records in a separate isolated interpreter.
    script = """import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from prepare import contained_dependencies
root = Path(sys.argv[2])
mods = [p for s in ('client','server') for p in (root/s/'mods').glob('*.jar')]
print(json.dumps({p.relative_to(root).as_posix():contained_dependencies(p) for p in mods}))
"""
    reports = run_json([sys.executable,'-I','-B','-c',script,str(TOOLS/'cleanroom-runtime'),str(root)],
                       'bundled dependency check')
    sources = {p['target']:p['artifact'] for p in lock['placements']}
    actual = [(sources[parent],parent.split('/')[0]+'/'+path,h)
              for parent,children in reports.items() for path,h in children.items()]
    wanted = [(c['parent'],c['target'],c['sha256']) for c in lock['recipe'].get('generated',[]) if c['target'].split('/')[0] in active]
    require(sorted(actual)==sorted(wanted), "bundled dependency parent or target mismatch")


def view_distance(profile):
    return dict(client=profile.get('clientViewDistance',6),server=profile.get('serverViewDistance',4))


def controls(root,profile,cp,locations):
    cfg = ('client {\n B:allowActions=true\n B:requestChannel=true\n B:applyOnJoin=false\n'
           ' B:dismissTutorial=true\n'+(' B:hideChatHistory=true\n' if profile['hideChatHistory'] else '')+
           (' B:leaveMouseAlone=true\n' if profile['leaveMouseAlone'] else '')+
           '}\ninbox {\n B:enabled=true\n B:openOnLocalJoin=true\n B:localJoinOperator=false\n'
           '}\njoin {\n B:enabled=false\n}\n')
    expect = {'client/options.txt':'pauseOnLostFocus:false\nfullscreen:false\nrenderDistance:'
                                   +str(view_distance(profile)['client'])+'\nmaxFps:60\n'
                                   'soundCategory_master:0.0\nmipmapLevels:0\n',
              'server/eula.txt':'# Recorded owner acceptance: see runtime.json authorization.\neula=true\n'}
    expect = {t:v for t,v in expect.items() if t.split('/')[0] in sides(profile)}
    for side in sides(profile):
        expect[side+'/config/devtool/devtool.cfg'] = cfg
        expect[side+'.args'] = ''.join('"'+t.replace('"','\\"')+'"\n' for t in arguments(root,profile,cp,side,locations))
    for target,text in expect.items():
        path = root/target
        require(checked(path) and path.read_text(encoding='utf-8')==text, "control or argument drift "+target)
    return expect


def native_digests(root,cp,locations):
    natives = {}
    for target in set(cp['natives']):
        with zipfile.ZipFile(placed(root,target,locations)) as z:
            for info in z.infolist():
                if info.filename.lower().endswith('.dll'):
                    name = 'natives/'+relative(Path(info.filename).name)
                    with z.open(info) as stream:
                        h = hashlib.file_digest(stream,'sha256').hexdigest()
                    require(natives.setdefault(name,h)==h, "native collision")
    require(natives, "no Windows DLL in pinned natives")
    return natives


def staged(root,profile,cp,expected,generated,manifest_hash):
    # Validate the exact snapshot that will be compared after inspection.
    files = {p.relative_to(root).as_posix():sha(p) for p in tree(root)}
    require(files.get('runtime.json')==manifest_hash, "runtime manifest changed")
    require(canonical(read(root/'profile.json'))==canonical(profile), "staged profile drift")
    manifest = read(root/'runtime.json')
    clean = profile['loader']=='cleanroom'
    assert_fields = dict(schema=1,root=str(root),minecraft='1.12.2',loader=profile['loader'],
                         cleanroom=profile.get('cleanroom'),forge=profile.get('forge'),
                         javaMajor=25 if clean else 8,argFile=clean,playerUuid=str(player_uuid(profile['player'])),
                         viewDistance=view_distance(profile))
    for key in ('authorization','player','java','world','protectedRoots'):
        assert_fields[key] = profile[key]
    for key,value in assert_fields.items():
        require(key in manifest and canonical(manifest[key])==canonical(value), "runtime control drift "+key)
    items = array(manifest['inputs'])
    actual = {row['path']:row['sha256'] for row in items}
    require(len(actual)==len(items), "duplicate staged input")
    same_keys(actual,expected,'input map')
    require(actual==expected, "staged input digest mismatch")
    require(manifest['allowedGenerated']==generated, "unexpected or missing bundled dependency")
    locations = shared_roots(root,profile,expected,manifest)
    local = {t:h for t,h in expected.items() if t.split('/')[0] not in locations}
    for target,h in local.items():
        require(files.get(target)==h, "staged byte drift "+target)
    extra = controls(root,profile,cp,locations)
    natives = native_digests(root,cp,locations) if 'client' in sides(profile) else {}
    same_keys(files,set(local)|set(extra)|set(natives)|{'profile.json','runtime.json'},'file tree')
    for t,h in natives.items():
        require(files[t]==h, "extracted DLL drift "+t)
    immutable = {t:h for t,h in local.items() if not t.startswith(
        ('client/config/','server/config/','client/scripts/','server/scripts/'))}
    immutable.update(natives)
    immutable.update({s+'.args':files[s+'.args'] for s in sides(profile)})
    require(manifest['immutable']==immutable, "immutable inventory drift")
    return files


def run_json(command,tool,*,env=None):
    try:
        result = subprocess.run(command,capture_output=True,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW,
                                env=env)
    except subprocess.TimeoutExpired as exc:
        raise Integrity(tool+' timed out') from exc
    try:
        require(result.returncode==0,tool+' rejected the inputs')
        return json.loads(result.stdout.decode('utf-8-sig'))
    except ValueError as exc:
        failure = Invalid(tool+' rejected the inputs' if result.returncode else tool+' returned invalid JSON')
        failure.add_note(result.stderr[-4096:].decode('utf-8',errors='replace'))
        raise failure from exc


def inspect_folder(folder):
    ps = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    tool = TOOLS/'mod-jar/mod-jar.ps1'
    # Keep paths out of PowerShell source and give redirected output a stable encoding.
    script = ('[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false); '
              '& $env:SDM_INSPECTOR info -Folder $env:SDM_MODS -Json')
    command = [str(ps),'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-Command',script]
    env = dict(os.environ,SDM_INSPECTOR=str(tool),SDM_MODS=str(folder))
    return array(run_json(command,'mod-jar info',env=env))


def add_loader_providers(lock, expected, rows, env, side):
    """Use the verified staged bytes, independently for each side. Never change the lock."""
    if lock['loader'] != 'cleanroom':
        return
    version = lock['recipe']['version']
    catalog = read(TOOLS/'mod-jar/cleanroom-providers.json')
    entry = catalog.get(version)
    target = f'libraries/com/cleanroommc/cleanroom/{version}/cleanroom-{version}-universal.jar'
    if not entry or expected.get(target) != entry['sha256']:
        return  # Unreviewed builds still require separately verified environment declarations.
    supplied = dict(entry['provides'])
    consumers = {row['sha256'].lower() for row in rows}
    needs = {dep['mod'].lower() for row in rows for dep in read_info(row, side)[1] if not dep['optional']}
    for name, rule in entry['conditional'].items():
        if name in env or name in needs or consumers.intersection(rule['consumers']):
            supplied[name] = rule['version']
    for name, api in supplied.items():
        require(env.get(name) in (None, api), "conflicting built-in version for "+name)
        env[name] = api


def inspect_side(root,side,lock,expected,controls):
    rows = inspect_folder(root/side/'mods')
    mods = {p['target'].split('/')[-1]:p['artifact'] for p in lock['placements']
            if p['target'].startswith(side+'/mods/')}
    require(len(rows)==len(mods), "unexpected inspector file count")
    same_keys([r['file'] for r in rows],mods,'inspected mods')
    graph = lock['graph'].get(side,{})
    env = identities(controls['provided'][side])
    for key,version in env.items():
        if version is not None:
            identifier(version)
    for key,value in graph.get('provided',{}).items():
        require(key in env and env[key]==value, "provided version differs from lock")
    add_loader_providers(lock, expected, rows, env, side)
    builtin = {'minecraft':'1.12.2','forge':lock['recipe']['version'] if lock['loader']=='forge' else None,
               'fml':None,'mcp':None}
    for key,version in builtin.items():
        if version:
            require(env.get(key,version)==version, "wrong built-in version")
        env.setdefault(key,version)
    selected,roots = {},[]
    for row in rows:
        name = row['file']
        target = side+'/mods/'+name
        require(row['classesScanned'] is True and row['sha256'].lower()==expected[target],
                "inspector identity mismatch")
        providers,edges = read_info(row,side)
        edges = [edge(e) for e in edges]
        require(providers==identities(controls['mods'][target]), "unexpected mod IDs or versions "+target)
        choice = graph.get('selected',{}).get(mods[name])
        if choice:
            require(all(choice['provides'].get(k)==v and k in choice['provides'] for k,v in providers.items()),
                    "inspected provider differs from lock")
            require(all(k in providers or k in choice['embedded'] or k in env for k in choice['provides']),
                    "unconfirmed graph provider")
            for k,v in choice['provides'].items():
                if k in choice['embedded']:
                    providers[k] = v
                elif k not in providers:
                    require(env[k]==v, "unconfirmed core plugin version")
            require(all(e in choice['edges'] for e in edges), "unlocked dependency edge")
            edges = choice['edges']
        selected[name] = dict(provides=providers,edges=edges)
        roots.extend(edge(dict(mod=k)) for k in providers)
    missing,errors,_,_ = constraints(selected,roots,env,{},side)
    require(not missing and not errors, "unresolved staged dependencies on "+side)
    return dict(provided=env,mods=selected)
