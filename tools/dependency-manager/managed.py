"""Managed operations bind one controller decision to a previously published preparation."""
from pathlib import Path
import hashlib
import re
import uuid
import zipfile

from local import locate, read
from model import canonical, digest, fields, fingerprint, require
from preview import prior_files
from stage_checks import sha, tree, shared_roots
from staging import binding, control_settings, pointer, refresh_scope
from storage_io import Approval, Busy, checked, directory, publish_bytes, writer


def operation_id(value):
    require(isinstance(value,str) and re.fullmatch('[0-9a-f]{32}',value), "invalid operation ID")
    return value


def expanded_toolkit(path,hide_chat,free_mouse):
    """Toolkit 1.13.0 to 1.17.0 rewrite their own file during server startup. Match
    every effective line, including defaults and section order. Never update pins."""
    expected = """arena {
B:ceiling=true
S:constructionBlock=minecraft:quartz_block
I:defaultHeight=11
I:defaultLength=21
I:defaultWidth=21
I:maxArenaDimension=64
B:setRespawnPoint=true
}
client {
B:allowActions=true
D:ambientVolume=-1.0
B:applyOnJoin=false
D:brightness=1.0
B:dismissTutorial=true
D:friendlyVolume=-1.0
B:hideChatHistory=HIDE
D:hostileVolume=-1.0
B:hudHeights=false
D:masterVolume=-1.0
D:musicVolume=0.0
B:noPauseOnLostFocus=false
B:requestChannel=true
D:weatherVolume=-1.0
}
diagnostics {
I:maxNbtOutputLength=8192
B:removeIncludeUnloads=false
B:spawnIncludeItems=false
}
inbox {
B:enabled=true
B:localJoinOperator=false
B:openOnLocalJoin=true
I:rejoinWindowSeconds=120
B:serverInbox=false
}
join {
S:bundle=
B:enabled=false
}"""
    with path.open(encoding='utf-8') as stream:
        actual = [line.strip() for line in stream if line.strip() and not line.lstrip().startswith('#')]
    expected = expected.replace('HIDE','true' if hide_chat else 'false')
    newer = expected.replace('B:serverInbox=false','B:serverInbox=false\nB:serverInboxSinglePlayer=false')
    def mouse(text,value):
        return text.replace('B:hudHeights=false','B:hudHeights=false\nB:leaveMouseAlone='+value)
    # An older Toolkit keeps the staged key without reading it. 1.15.0 and later write their own default.
    forms = ([mouse(expected,'true'),mouse(newer,'true')] if free_mouse else
             [expected,newer,mouse(newer,'false')])
    # 1.16.0 adds the list of other mods' commands, first in its section. Only the empty default is accepted.
    forms.append(forms[-1].replace('inbox {','inbox {\nS:allowedCommands <\n>'))
    # 1.17.0 adds the key of the "look at this" mark. Only its default is accepted.
    forms.append(re.sub('(B:leaveMouseAlone=.*)',r'\1\nS:lookKey=auto',forms[-1]))
    return actual in [f.splitlines() for f in forms]


CORE = 'llibrary-core-1.0.11-1.12.2.jar'


def extracted(generated):
    """Add the Maven path where Cleanroom unpacks the declared LLibrary child, with its embedded hash."""
    result = dict(generated)
    for side in ('client','server'):
        value = generated.get(f'{side}/mods/1.12.2/{CORE}')
        if value:
            result[f'{side}/mods/memory_repo/net/ilexiconn/llibrary-core/1.0.11-1.12.2/{CORE}'] = value
    return result


def library_note(root,name,generated,files):
    """Forge saves the manifest data it read for a library in memory_repo beside it, as <library>.meta.
    Accept only those exact bytes: the library's own manifest, or the .meta a pinned mod JAR packs with it."""
    side,library = name.split('/')[0],name[:-len('.meta')]
    if not (name.startswith(side+'/mods/memory_repo/') and name.endswith('.jar.meta') and library in generated):
        return False
    path = root/library
    require(path.is_file() and sha(path)==generated[library], "generated dependency changed "+library)
    data = (root/name).read_bytes()
    with zipfile.ZipFile(path) as jar:
        if any(n.upper()=='META-INF/MANIFEST.MF' and jar.read(n)==data for n in jar.namelist()):
            return True
    for parent in files:
        if parent.startswith(side+'/mods/') and parent.endswith('.jar') and zipfile.is_zipfile(root/parent):
            with zipfile.ZipFile(root/parent) as jar:
                names = set(jar.namelist())
                for note in names:
                    packed = note[:-len('.meta')]
                    if (note.endswith('.jar.meta') and packed in names and jar.read(note)==data
                            and hashlib.sha256(jar.read(packed)).hexdigest()==generated[library]):
                        return True
    raise ValueError("generated dependency note changed "+name)


# LLibrary 1.7.20 writes these defaults on its first start, the same bytes on both sides. A profile cannot stage
# them, because extra files go to config/ or scripts/ only.
LLIBRARY_DEFAULTS = '5c8f1fa969fd1c5898afaecd4a5c8ff4c52c75307363928909beb62ccde97a01'


def llibrary_output(root,name,generated):
    """Accept what LLibrary writes in its own folder: its untouched default settings, and dumps of the classes
    it changed, which it never reads. Only on a side where its core is declared."""
    side,_,rest = name.partition('/')
    if side not in ('client','server') or f'{side}/mods/1.12.2/{CORE}' not in generated:
        return False
    if rest=='llibrary/config.dat':
        require(sha(root/name)==LLIBRARY_DEFAULTS, "changed LLibrary settings "+name)
        return True
    return re.fullmatch(r'llibrary/debug/[A-Za-z0-9_.$]+\.class',rest) is not None


def line_ends_only(path,value):
    """True when the staged and the present text differ in nothing but LF against CRLF."""
    if path.suffix=='.jar':
        return False
    text = path.read_bytes().replace(b'\r\n',b'\n')
    return value in [hashlib.sha256(d).hexdigest() for d in (text,text.replace(b'\n',b'\r\n'))]


def installed(root,files,generated,owned=False,live_server=False,hide_chat=False,free_mouse=True):
    """Ignore only runtime outputs. Never learn a new input hash from a running game."""
    outputs = ('evidence/','client/saves/','server/runtime-test/')
    outputs += tuple(side+'/'+suffix+'/' for side in ('client','server')
                     for suffix in ('logs','crash-reports','screenshots','config/devtool/inbox',
                                    'config/devtool/client-inbox','config/devtool/results'))
    transient = {'server/server.properties','server/ops.json','server/usercache.json',
                 'server/banned-ips.json','server/banned-players.json','server/whitelist.json'}
    # CraftTweaker writes its script log in the game folder at every start and never reads it.
    transient.update(side+'/crafttweaker.log' for side in ('client','server'))
    if owned:
        transient.update(['active.lock','client/config/devtool/local-join.secret',
                          'server/config/devtool/local-join.secret'])
    if owned and live_server:
        # Defaults created by the already running server. Explicitly staged
        # configs still take precedence and must retain their original hash.
        transient.update('server/config/'+p for p in (
            'forge.cfg','forge_early.cfg','forgeChunkLoading.cfg','fugue.cfg',
            'kirino_engine.cfg','cleanroom/compatibility.cfg'))
    generated = extracted(generated)
    seen = {}
    for path in tree(root):
        name = path.relative_to(root).as_posix()
        if name in files:
            seen[name] = sha(path)
        elif name in generated:
            require(sha(path)==generated[name], "generated dependency changed "+name)
        elif library_note(root,name,generated,files) or llibrary_output(root,name,generated):
            continue
        elif name=='server/usernamecache.json':
            # Forge writes this UUID-to-name map after a player joins. Pinned
            # inputs above still require their exact bytes, even at this path.
            cache = read(path)
            require(isinstance(cache,dict) and all(
                re.fullmatch(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}',key)
                and isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_]{1,16}',value)
                for key,value in cache.items()), "invalid server username cache")
        else:
            require(name in transient or name.startswith(outputs), "unexpected runtime input "+name)
    require(files.keys()==seen.keys(), "missing prepared input")
    for name,value in files.items():
        if (owned and live_server and name=='server/config/devtool/devtool.cfg'
                and seen[name]!=value and expanded_toolkit(root/name,hide_chat,free_mouse)):
            continue
        if seen[name]!=value:
            hint = (" (only the line ends differ: stage it as the game writes it, with CRLF on Windows)"
                    if line_ends_only(root/name,value) else "")
            raise ValueError("prepared input changed "+name+hint)
    return seen


class Gate:
    def __init__(self,args,store,prior,report):
        if not prior or not report['preview']['complete'] or report['preview']['proposalDigest']!=prior[1]:
            raise Approval("use the current complete lock")
        self.store = store
        self.lock,self.revision = prior
        self.files = prior_files(self.lock)
        settings = control_settings(store,self.revision)
        self.root = directory(store.home.parent/'runtime'/settings['name'])
        self.request = Path(args.request)
        self.request_digest = report['requestDigest']
        self.path = Path(args.control)
        ctl = self.control = read(self.path)
        specific = {'verify':[],'run':['plan','runId','criteria'],'refresh':['projectJar']}
        fields(ctl,['schema','checkout','source','action','preparation','receiptDigest','revision']
               +specific[args.operation],['runId','runDigest'] if args.operation=='verify' else [])
        if (type(ctl['schema']) is not int or ctl['schema']!=1 or ctl['action']!=args.operation
                or ctl['checkout']!=settings['checkout'] or ctl['revision']!=self.revision
                or not isinstance(ctl['source'],str) or not ctl['source'].strip()):
            raise Approval("control does not authorize this checkout, operation or revision")
        self.reference = dict(operationId=operation_id(ctl['preparation']),
                              receiptDigest=digest(ctl['receiptDigest']))
        self.previous = store.home/'evidence'/ctl['preparation']
        self.refreshing = args.operation=='refresh'
        self.name_lock = pointer(store).with_suffix('.lock')
        self.profile_lock = store.profile(self.lock['profile'])/'writer.lock'

    def current(self):
        self.store.check_policy()
        require(canonical(read(self.path))==canonical(self.control), "operation approval changed")
        require(fingerprint(read(self.request))==self.request_digest, "request changed")
        active = self.store.current(self.lock['profile'])
        require(active and active[1]==self.revision, "active revision changed")

    def live(self):
        self.current()
        path = pointer(self.store)
        require(checked(path) and path.read_bytes()==canonical(self.reference), "preparation no longer eligible")
        require(sha(self.previous/'prepared.json')==self.reference['receiptDigest'], "receipt digest mismatch")

    def sources(self):
        store = self.store
        binding(store,self.lock,self.files)
        for item in self.files.values():
            require(store.lookup(item)[0], "approved input unavailable")
        if self.lock['purpose']=='pack':
            request = read(self.request)
            selected = list(request['inputs'])
            for side,graph in request.get('graph',{}).items():
                keys = self.lock['graph'][side]['selected']
                selected.extend(c['file'] for c in graph['candidates'] if c['file']['id'] in keys)
            for item in selected:
                paths = item.get('locations',[])
                if paths and all(p.startswith('pack/') for p in paths):
                    require(locate(item,store.roots)[0], "pack input unavailable")
        grants = {k:store.grant_digest(k) for k in store.sharing.used} if store.sharing else {}
        require(grants==self.receipt['grants'], "grant membership changed")

    def check(self,owned=False,live_server=False):
        self.live()
        if not owned and (self.root/'active.lock').exists():
            raise Busy("runtime is owned or requires lock investigation")
        require(not (self.root/'preparing.json').exists(), "incomplete runtime change")
        store = self.store
        r = self.receipt = read(self.previous/'prepared.json')
        require(fingerprint(r)==self.reference['receiptDigest'], "noncanonical receipt")
        fields(r,['schema','status','operationId','revision','policyDigest','refreshScope','profileName',
                  'recipeDigest','bindingDigest','inventoryDigest','profileDigest','manifestSha256',
                  'root','files','inspection','grants','viewBytes','stagedBytes'],['previous','refreshEvidence'])
        require(r['schema']==1 and r['status']=='prepared' and r['operationId']==self.previous.name
                and r['root']==str(self.root) and r['profileName']==self.lock['profile']
                and r['bindingDigest']==store.binding_hash and r['recipeDigest']==self.lock['recipeDigest']
                and r['inventoryDigest']==store.binding['inventoryDigest']
                and r['refreshScope']==refresh_scope(store), "receipt scope mismatch")
        if not self.refreshing:
            require(r['revision']==self.revision and r['policyDigest']==store.policy_digest,
                    "lock or controller policy changed")
        self.sources()
        require(sha(self.previous/'profile.json')==r['profileDigest'], "source profile changed")
        self.profile = read(self.root/'profile.json')
        self.manifest = read(self.root/'runtime.json')
        require(fingerprint(self.profile)==r['profileDigest'] and sha(self.root/'runtime.json')==r['manifestSha256'],
                "staged profile or manifest changed")
        protected = list(dict.fromkeys(store.controls['protectedRoots']+list(map(str,store.roots.values()))
                          +[str(store.home)]+([str(store.shared)] if store.shared else [])))
        require(self.profile['protectedRoots']==protected, "runtime roots changed")
        shared_roots(self.root,self.profile,{e['path']:e['sha256'] for e in self.manifest['inputs']},self.manifest)
        for entry in self.manifest['inputs']:
            require(sha(Path(entry['source']))==entry['sha256'], "profile source changed "+entry['path'])
        installed(self.root,r['files'],self.manifest['allowedGenerated'],owned,
                  live_server,store.controls['hideChatHistory'],store.controls.get('leaveMouseAlone',True))
        self.live()


def operate(args,store,prior,report,metrics):
    gate = Gate(args,store,prior,report)
    with writer(gate.name_lock):
        gate.check()
        if args.operation=='verify':
            result = dict(revision=gate.revision,receiptDigest=gate.reference['receiptDigest'])
            if 'runId' in gate.control or 'runDigest' in gate.control:
                from managed_session import review_run
                result.update(review_run(gate))
            gate.live()
            return result
        if args.operation=='run':
            from managed_session import supervise
            work = directory(store.home/'runs'/operation_id(gate.control['runId']),True)
            execute = supervise
        else:
            from managed_refresh import replace_project
            work = directory(store.home/'evidence'/uuid.uuid4().hex,True)
            execute = replace_project
        publish_bytes(work/'control.json',canonical(gate.control),before_publish=gate.live)
        metrics['operationId'] = work.name
        try:
            return execute(gate,work,metrics)
        except Exception as exc:
            failure = dict(status='failed',reason=str(exc),operationId=work.name,
                           revision=gate.revision,preparation=gate.reference)
            try:
                publish_bytes(work/'failed.json',canonical(failure))
            except (OSError,ValueError):
                metrics['evidenceUnavailable'] = True
            raise
