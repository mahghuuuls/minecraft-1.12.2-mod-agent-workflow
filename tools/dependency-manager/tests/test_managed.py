"""Real supervisor with job-owned Python doubles. Never supply a runnable Java fixture."""
import hashlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import uuid
import zipfile
from unittest.mock import patch

from test_store import Fixture, Store, pin
from manager import sharing_summary
import test_prepare
from test_prepare import jar
from model import canonical, fingerprint
import managed_session
from managed import Gate, installed
from storage_io import Busy, writer
from grants import location


class Children(managed_session.Job):
    starts = []
    mode = 'ok'

    def start(self,command,**options):
        side = options['cwd'].name
        self.starts.append(side)
        child = Path(__file__).with_name('session_child.py')
        return super().start([sys.executable,'-I','-B',str(child),side,self.mode],**options)


class Managed(Fixture):
    setup_recipe = test_prepare.Prepare.setup_recipe
    add = test_prepare.Prepare.add
    add_mod = test_prepare.Prepare.add_mod
    save = test_prepare.Prepare.save
    provision = test_prepare.Prepare.provision
    evidence = test_prepare.Prepare.evidence
    borrow = test_prepare.Prepare.borrow
    ready = test_prepare.Prepare.ready
    prepare = test_prepare.Prepare.prepare

    def setup(self,*,project=False,borrow=False,authorize=True,paired=False,graph=False,mode=None):
        self.ready(extra=project or borrow,borrow=borrow)
        if project:
            self.settings['projectJar'] = 'addon'
        if graph:
            req = json.loads(self.req.read_bytes())
            addon = next(item for item in req['inputs'] if item['id']=='addon')
            req['inputs'].remove(addon)
            candidate = dict(file=addon,minecraft='1.12.2',loader='forge',provides=dict(fixture='1.0'),
                             requires=[dict(mod='lib',range='[2,)',order='after'),dict(mod='other',optional=True)])
            req['graph'] = dict(client=dict(roots=[dict(mod='fixture')],candidates=[candidate],provided=dict(lib='2')))
            self.req.write_bytes(canonical(req))
            self.settings['revision'] = self.commit('--update')
        if paired:
            req = json.loads(self.req.read_bytes())
            mod = next(f for f in req['inputs'] if f['id']=='addon')
            client = mod['targets'][0]
            server = client.replace('client/','server/')
            mod['targets'].append(server)
            children = req['recipe']['generated']
            children.append(dict(children[0],side='server',target=children[0]['target'].replace('client/','server/')))
            self.settings['provided']['server'] = dict(lib='2')
            self.settings['mods'][server] = self.settings['mods'][client]
            self.req.write_bytes(canonical(req))
            self.settings['revision'] = self.commit('--update')
        if mode:
            self.settings.update(runtimeMode=mode,shareInputs=True)
        if authorize:
            self.settings['authorization'].update(clientLaunch=True,serverLaunch=True)
        self.receipt = self.prepare()
        self.home = self.records.parent
        self.ctl = self.root/'control.json'
        self.control = dict(schema=1,source='simulated session only',checkout=str(self.a),
                            preparation=self.receipt['operationId'],receiptDigest=fingerprint(self.receipt),
                            revision=self.settings['revision'])
        Children.starts = []
        Children.mode = 'ok'
        jobs = patch('managed_session.JOB_TYPE',Children)
        jobs.start()
        self.addCleanup(jobs.stop)

    def action(self,op='verify',code=0,**extra):
        ctl = dict(self.control,action=op,**extra)
        self.ctl.write_bytes(canonical(ctl))
        return self.cli(op,'--root','jdk='+str(self.jdk),'--control',str(self.ctl),code=code)

    def launch(self,world=False,code=0,steps=None):
        steps = steps or [dict(action='start',side='client',timeout=6)]
        if world:
            steps += [dict(action='request',side='client',channel='client-inbox',text='open Trial',timeout=5),
                      dict(action='request',side='client',text='run smoke',timeout=5)]
        plan = dict(schema=1,timeoutSeconds=30,stopSeconds=4,steps=steps)
        smoke = dict(step=2,assertion=0,predicate='player.health',expected='20.00')
        return self.action('run',code,runId=uuid.uuid4().hex,plan=plan,criteria={'smoke':smoke} if world else {})

    def test_selected_server_launch(self):
        self.setup(mode='server')
        self.action()
        self.launch(steps=[dict(action='start',side='server',timeout=6)])
        self.assertEqual(Children.starts,['server'])

    def test_selected_client_drift(self):
        self.setup(mode='client')
        self.action()
        self.launch()
        shared = self.a/'workspace/runtime-inputs'
        next(shared.rglob('*.jar')).write_bytes(b'changed')
        self.action(code=4)
        self.assertEqual(Children.starts,['client'])

    def test_menu_reuse_and_retained_evidence(self):
        self.setup()
        self.assertEqual('ready',self.action()['status'])
        result = self.launch()
        self.assertEqual(['client'],Children.starts)
        summary = result['outcome']
        self.assertTrue(summary['simulated'] and summary['launched'] and summary['shutdown'])
        self.assertTrue(summary['startupReady'] and summary['supervisorPassed'])
        self.assertFalse(summary['joined'] or summary['verifiedCriteria'])
        self.assertFalse((self.dest/'active.lock').exists())
        record = self.home/'runs'/result['runId']/'run.json'
        ref = dict(runId=result['runId'],runDigest=result['runDigest'])
        self.assertEqual(summary,self.action(**ref)['outcome'])
        self.assertEqual('ready',self.action()['status'])
        self.assertEqual('completed',self.launch()['status'])
        self.assertEqual(['client','client'],Children.starts)
        evidence = self.dest/'evidence'/json.loads(record.read_bytes())['evidence']
        (evidence/'result.json').write_text('{}')
        self.action(code=4,**ref)

    def test_join_and_exit_zero_failed_assertion(self):
        self.setup()
        Children.mode = 'fail'
        result = self.launch(True,4)
        self.assertTrue(result['outcome']['joined'] and result['outcome']['shutdown'])
        self.assertTrue(result['outcome']['assertionFailed'])
        self.assertFalse(result['outcome']['verifiedCriteria'])
        self.action(code=4,runId=result['runId'],runDigest=result['runDigest'])
        Children.mode = 'ok'
        summary = self.launch(True)['outcome']
        self.assertEqual({'smoke':'passed'},summary['criteria'])
        self.assertTrue(summary['joined'])
        self.assertFalse(summary['verifiedCriteria'])

    def test_refusal_then_positive_check_and_shutdown(self):
        self.setup()
        steps = [dict(action='start',side='client',timeout=6),
                 dict(action='request',side='client',channel='client-inbox',text='open Trial',timeout=5),
                 dict(action='request',side='client',text='run denied',expect='failed',reason='bundleFailed',timeout=5),
                 dict(action='request',side='client',text='run smoke',timeout=5)]
        denial = dict(step=2,refusal=dict(command='example award',detail='Action disabled.'))
        smoke = dict(step=3,assertion=0,predicate='player.health',expected='20.00')
        plan = dict(schema=1,timeoutSeconds=30,stopSeconds=4,steps=steps)
        for mode,code in [('deny',0),('unknown',4),('ok',4)]:
            with self.subTest(mode=mode):
                Children.mode = mode
                result = self.action('run',code,runId=uuid.uuid4().hex,plan=plan,
                                     criteria=dict(denial=denial,smoke=smoke))
                summary = result['outcome']
                self.assertFalse(summary['verifiedCriteria'])
                if mode=='deny':
                    self.assertTrue(summary['shutdown'])
                    self.assertFalse(summary['assertionFailed'])
                    self.assertEqual({'denial':'passed','smoke':'passed'},summary['criteria'])
                else:
                    self.assertNotEqual('passed',summary['criteria']['denial'])
                self.action(code=code,runId=result['runId'],runDigest=result['runDigest'])

    def test_denied_launch_and_unmanaged_result(self):
        self.setup(authorize=False)
        self.launch(code=4)
        self.assertEqual([],Children.starts)
        direct = self.dest/'evidence'/('a'*32)
        direct.mkdir(parents=True)
        (direct/'result.json').write_text('{"status":"passed"}')
        self.action(code=4,runId=direct.name,runDigest='a'*64)

    def test_stale_inputs_and_missing_receipt(self):
        self.setup()
        for path in [self.dest/'profile.json',self.dest/'runtime.json',self.dest/'client/options.txt',
                     self.records/self.control['preparation']/'prepared.json',
                     self.home/'profiles/default/current.json',self.dest/'client.args']:
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(b'{}')
                self.launch(code=4)
                path.write_bytes(original)
        (self.dest/'client/mods/extra.jar').write_bytes(b'bad')
        self.launch(code=4)
        self.assertFalse(Children.starts)

    def test_busy_runtime_and_stale_policy(self):
        self.setup()
        path = self.dest/'active.lock'
        path.write_text('retained')
        self.launch(code=6)
        self.assertEqual('retained',path.read_text())
        path.unlink()
        self.settings['heapMiB'] = 2048
        self.policy.write_bytes(canonical(self.auth))
        self.launch(code=4)
        self.assertFalse(Children.starts)

    def test_revocation_before_reuse(self):
        self.setup(borrow=True)
        self.action()
        self.revoker.sharing.change(self.revoker,'loan',revoke=True)
        self.launch(code=3)
        self.assertFalse(Children.starts)

    def test_recheck_at_second_spawn(self):
        self.setup(borrow=True)
        start = managed_session.GuardedJob.start
        def revoke(job,command,**options):
            if options['cwd'].name=='client':
                self.revoker.sharing.change(self.revoker,'loan',revoke=True)
            return start(job,command,**options)
        with patch.object(managed_session.GuardedJob,'start',revoke):
            result = self.launch(code=4,steps=[dict(action='start',side=s,timeout=5) for s in ('server','client')])
        self.assertEqual(['server'],Children.starts)
        self.assertFalse(result['outcome']['startupReady'])
        self.assertFalse(result['outcome']['supervisorPassed'])
        self.assertTrue(result['outcome']['shutdown'])
        self.assertFalse(result['outcome']['verifiedCriteria'])
        self.assertFalse((self.dest/'active.lock').exists())

    def test_username_cache_is_a_narrow_exception(self):
        name = 'server/usernamecache.json'
        path = self.a/name
        path.parent.mkdir(exist_ok=True)
        key = '12345678-1234-5678-1234-567812345678'
        path.write_text(json.dumps({key:'Test_Player'}))
        installed(self.a,{},{})
        with self.assertRaisesRegex(ValueError,'prepared input changed'):
            installed(self.a,{name:'0'*64},{})
        with self.assertRaisesRegex(ValueError,'generated dependency changed'):
            installed(self.a,{},{name:'0'*64})
        for bad in [[],{'not-a-uuid':'Player'},{key:42},{key:'invalid/name'}]:
            path.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError,'invalid server username cache'):
                installed(self.a,{},{})
        path.write_text('{}')
        (path.parent/'anothercache.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'unexpected runtime input'):
            installed(self.a,{},{})

    def test_crafttweaker_log_is_a_narrow_exception(self):
        for side in ('client','server'):
            path = self.a/side/'crafttweaker.log'
            path.parent.mkdir(exist_ok=True)
            path.write_text('[INITIALIZATION][CLIENT][INFO] CraftTweaker: Building registry')
            installed(self.a,{},{})
            with self.assertRaisesRegex(ValueError,'prepared input changed'):
                installed(self.a,{side+'/crafttweaker.log':'0'*64},{})
            other = path.parent/'crafttweaker.log.old'
            other.write_text('x')
            with self.assertRaisesRegex(ValueError,'unexpected runtime input'):
                installed(self.a,{},{})
            other.unlink()
            path.unlink()

    def library(self,manifest,extra=None):
        data = io.BytesIO()
        with zipfile.ZipFile(data,'w') as jar:
            for name,value in {'META-INF/MANIFEST.MF':manifest,**(extra or {})}.items():
                jar.writestr(name,value)
        return data.getvalue()

    def test_unpacked_llibrary_core_and_its_note(self):
        core = 'llibrary-core-1.0.11-1.12.2.jar'
        note = b'Manifest-Version: 1.0\r\nMaven-Artifact: net.ilexiconn:llibrary-core:1.0.11-1.12.2\r\n'
        data = self.library(note)
        for side in ('client','server'):
            generated = {f'{side}/mods/1.12.2/{core}':hashlib.sha256(data).hexdigest()}
            path = self.a/side/'mods/memory_repo/net/ilexiconn/llibrary-core/1.0.11-1.12.2'/core
            path.parent.mkdir(parents=True)
            path.write_bytes(data)
            meta = path.with_name(core+'.meta')
            meta.write_bytes(note)
            installed(self.a,{},generated)
            with self.assertRaisesRegex(ValueError,'unexpected runtime input'):
                installed(self.a,{},{})
            meta.write_bytes(note+b'x')
            with self.assertRaisesRegex(ValueError,'generated dependency note changed'):
                installed(self.a,{},generated)
            meta.write_bytes(note)
            path.write_bytes(data+b'x')
            with self.assertRaisesRegex(ValueError,'generated dependency changed'):
                installed(self.a,{},generated)
            path.write_bytes(data)
            moved = path.parent.parent/core
            path.rename(moved)
            with self.assertRaisesRegex(ValueError,'unexpected runtime input|generated dependency changed'):
                installed(self.a,{},generated)
            moved.unlink()
            meta.unlink()

    def test_llibrary_output_needs_its_core_and_default_settings(self):
        defaults = bytes.fromhex('0a000001000c76657273696f6e436865636b0001001174616273416c7761797356697369626c650001000c746162734c6566745369646501'
                                 '03000b616363656e74436f6c6f72ff038288080009636f6c6f724d6f646500056c6967687401000e70617472656f6e456666656374730100')
        for side in ('client','server'):
            declared = {f'{side}/mods/1.12.2/llibrary-core-1.0.11-1.12.2.jar':'0'*64}
            folder = self.a/side/'llibrary'
            (folder/'debug').mkdir(parents=True)
            (folder/'config.dat').write_bytes(defaults)
            (folder/'debug/net.minecraft.entity.Entity.class').write_bytes(b'dump')
            installed(self.a,{},declared)
            for other in ({},{f'{side}/mods/1.12.2/other.jar':'0'*64}):
                with self.assertRaisesRegex(ValueError,'unexpected runtime input'):
                    installed(self.a,{},other)
            (folder/'config.dat').write_bytes(defaults[:-1]+b'x')
            with self.assertRaisesRegex(ValueError,'changed LLibrary settings'):
                installed(self.a,{},declared)
            (folder/'config.dat').write_bytes(defaults)
            for extra in ('other.dat','debug/run.jar'):
                (folder/extra).write_bytes(b'x')
                with self.assertRaisesRegex(ValueError,'unexpected runtime input'):
                    installed(self.a,{},declared)
                (folder/extra).unlink()
            for p in sorted(folder.rglob('*'),reverse=True):
                p.rmdir() if p.is_dir() else p.unlink()
            folder.rmdir()

    def test_note_packed_beside_a_library(self):
        inner = self.library(b'Manifest-Version: 1.0\r\n')
        note = b'Maven-Artifact: com.example:core:3.6.0\r\n'
        parent = self.a/'server/mods/libraryex.jar'
        parent.parent.mkdir(parents=True,exist_ok=True)
        parent.write_bytes(self.library(b'ContainedDeps: core.jar\r\n',{
            'META-INF/libraries/core.jar':inner,'META-INF/libraries/core.jar.meta':note}))
        files = {'server/mods/libraryex.jar':hashlib.sha256(parent.read_bytes()).hexdigest()}
        target = 'server/mods/memory_repo/com/example/core/3.6.0/core-3.6.0.jar'
        path = self.a/target
        path.parent.mkdir(parents=True)
        path.write_bytes(inner)
        meta = path.with_name(path.name+'.meta')
        meta.write_bytes(note)
        generated = {target:hashlib.sha256(inner).hexdigest()}
        installed(self.a,files,generated)
        meta.write_bytes(b'Maven-Artifact: com.example:other:1\r\n')
        with self.assertRaisesRegex(ValueError,'generated dependency note changed'):
            installed(self.a,files,generated)
        meta.write_bytes(note)
        path.unlink()
        with self.assertRaisesRegex(ValueError,'generated dependency changed'):
            installed(self.a,files,generated)

    def test_changed_line_ends_are_named(self):
        path = self.a/'client/config/example.cfg'
        path.parent.mkdir(parents=True,exist_ok=True)
        files = {'client/config/example.cfg':hashlib.sha256(b'a {\n B:x=true\n}\n').hexdigest()}
        path.write_bytes(b'a {\n B:x=true\n}\n')
        installed(self.a,files,{})
        path.write_bytes(b'a {\r\n B:x=true\r\n}\r\n')
        with self.assertRaisesRegex(ValueError,'prepared input changed .*only the line ends differ'):
            installed(self.a,files,{})
        path.write_bytes(b'a {\r\n B:x=false\r\n}\r\n')
        with self.assertRaisesRegex(ValueError,'prepared input changed client/config/example.cfg$'):
            installed(self.a,files,{})

    def test_generated_config_only_on_owned_live_server(self):
        cfg = self.a/'server/config'
        cfg.mkdir(parents=True,exist_ok=True)
        path = cfg/'forge.cfg'
        path.write_bytes(b'defaults')
        for owned,live in [(False,False),(False,True),(True,False)]:
            with self.assertRaisesRegex(ValueError,'unexpected runtime input'):
                installed(self.a,{},{},owned,live)
        installed(self.a,{},{},True,True)
        with self.assertRaisesRegex(ValueError,'prepared input changed'):
            installed(self.a,{'server/config/forge.cfg':'0'*64},{},True,True)
        for extra in ['server/config/devtool/bundles/injected.json','server/mods/extra.jar',
                      'server/config/unreviewed.cfg','client/config/forge.cfg']:
            p = self.a/extra
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'unexpected runtime input'):
                installed(self.a,{},{},True,True)
            p.unlink()

    def test_expanded_server_controls_reject_changed_permissions(self):
        key = 'server/config/devtool/devtool.cfg'
        cfg = self.a/key
        cfg.parent.mkdir(parents=True,exist_ok=True)
        approved = """arena {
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
B:hideChatHistory=true
D:hostileVolume=-1.0
B:hudHeights=false
B:leaveMouseAlone=true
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
        cfg.write_text(approved)
        files = {key:'0'*64}
        installed(self.a,files,{},True,True,True)
        for setting,changed in [('serverInbox=false','serverInbox=true'),
                                ('hideChatHistory=true','hideChatHistory=false'),
                                ('leaveMouseAlone=true','leaveMouseAlone=false'),('B:leaveMouseAlone=true\n','')]:
            with self.subTest(setting=setting):
                self.assertEqual(1,approved.count(setting))
                cfg.write_text(approved.replace(setting,changed))
                with self.assertRaisesRegex(ValueError,'prepared input changed'):
                    installed(self.a,files,{},True,True,True)
        # Toolkit 1.14.0 adds one key, and only its default is accepted.
        newer = approved.replace('B:serverInbox=false\n','B:serverInbox=false\nB:serverInboxSinglePlayer=false\n')
        cfg.write_text(newer)
        installed(self.a,files,{},True,True,True)
        for text in (newer.replace('SinglePlayer=false','SinglePlayer=true'),newer.replace('B:serverInbox=false','B:serverInbox=true'),
                     newer.replace('SinglePlayer=false\n','SinglePlayer=false\nB:other=false\n')):
            cfg.write_text(text)
            with self.assertRaisesRegex(ValueError,'prepared input changed'):
                installed(self.a,files,{},True,True,True)
        # Toolkit 1.16.0 adds the list of other mods' commands, and only the empty one is accepted.
        latest = newer.replace('inbox {\n','inbox {\nS:allowedCommands <\n>\n')
        cfg.write_text(latest)
        installed(self.a,files,{},True,True,True)
        for text in (latest.replace('<\n','<\nop\n'),latest.replace('SinglePlayer=false','SinglePlayer=true')):
            cfg.write_text(text)
            with self.assertRaisesRegex(ValueError,'prepared input changed'):
                installed(self.a,files,{},True,True,True)
        # Toolkit 1.17.0 adds the key of the "look at this" mark, and only its default is accepted.
        look = latest.replace('MouseAlone=true\n','MouseAlone=true\nS:lookKey=auto\n')
        cfg.write_text(look)
        installed(self.a,files,{},True,True,True)
        for text in (look.replace('lookKey=auto','lookKey=F7'),look.replace('<\n','<\nop\n'),
                     newer.replace('MouseAlone=true\n','MouseAlone=true\nS:lookKey=auto\n')):
            cfg.write_text(text)
            with self.assertRaisesRegex(ValueError,'prepared input changed'):
                installed(self.a,files,{},True,True,True)
        for text in (latest,look):
            cfg.write_text(text.replace('MouseAlone=true','MouseAlone=false'))
            installed(self.a,files,{},True,True,True,False)
        # With the mouse setting off nothing is staged, and Toolkit 1.15.0 and later write their default.
        line = 'B:leaveMouseAlone=true\n'
        for text in (approved.replace(line,''),newer.replace(line,''),newer.replace('MouseAlone=true','MouseAlone=false')):
            cfg.write_text(text)
            installed(self.a,files,{},True,True,True,False)
        for text in (newer,approved.replace('MouseAlone=true','MouseAlone=false')):
            cfg.write_text(text)
            with self.assertRaisesRegex(ValueError,'prepared input changed'):
                installed(self.a,files,{},True,True,True,False)

    def test_second_spawn_allows_generated_server_defaults(self):
        self.setup()
        start = managed_session.GuardedJob.start
        def generate(job,command,**options):
            if options['cwd'].name=='client':
                (self.dest/'server/config/forge.cfg').write_text('defaults')
            return start(job,command,**options)
        with patch.object(managed_session.GuardedJob,'start',generate):
            self.launch(steps=[dict(action='start',side=s,timeout=5) for s in ('server','client')])
        self.assertEqual(['server','client'],Children.starts)
        self.action(code=4)

    def change(self,*,rename=False,mod=True):
        req = json.loads(self.req.read_bytes())
        target = (req['graph']['client']['candidates'][0]['file'] if 'graph' in req
                  else next(f for f in req['inputs'] if f['id']=='addon'))
        installed_target = next(t for t in target['targets'] if (self.dest/t).is_file())
        with zipfile.ZipFile(self.dest/installed_target) as z:
            raw = jar('v2',z.read('inner.jar'),mod)
        art = pin(raw,'extra.addon-v2',visibility='private',classifier='primary')
        (self.src/'candidate').write_bytes(raw)
        self.auth['artifacts']['addon'] = art
        Store(self.a,self.auth,{'local':self.src},self.shared).ingest('addon','local/candidate')
        target.update(art)
        if rename:
            target['targets'] = ['server/mods/other.jar']
            req['recipe']['generated'] = []
        self.req.write_bytes(canonical(req))
        self.policy.write_bytes(canonical(self.auth))
        self.control['revision'] = self.settings['revision'] = self.commit('--update')
        self.policy.write_bytes(canonical(self.auth))

    def test_selected_shared_refresh(self):
        self.setup(project=True,paired=True,mode='server')
        self.change()
        with patch('refresh.require_stopped'):
            result = self.action('refresh',projectJar='addon')
        self.assertEqual('refreshed',result['status'])
        self.control.update(preparation=result['operationId'],receiptDigest=result['receiptDigest'])
        self.action()
        self.assertFalse((self.dest/'client').exists())

    def test_refresh_and_reuse(self):
        self.setup(project=True,paired=True)
        old = self.control.copy()
        self.change()
        self.launch(code=4)
        with patch('refresh.require_stopped') as stopped:
            result = self.action('refresh',projectJar='addon')
            stopped.assert_called_once_with(self.dest)
        self.assertEqual('refreshed',result['status'])
        for side in ('client','server'):
            self.assertEqual((self.src/'candidate').read_bytes(),(self.dest/side/'mods/+café.jar').read_bytes())
        self.assertTrue((self.records/old['preparation']/'prepared.json').exists())
        self.action(code=4)
        self.control.update(preparation=result['operationId'],receiptDigest=result['receiptDigest'])
        self.assertEqual('ready',self.action()['status'])
        self.assertTrue(self.launch()['outcome']['shutdown'])

    def test_changed_layout_requires_fresh_preparation(self):
        self.setup(project=True)
        self.change(rename=True)
        with patch('managed_refresh.refresh',side_effect=AssertionError):
            self.action('refresh',4,projectJar='addon')

    def test_unchanged_supplemental_edge(self):
        self.setup(project=True,graph=True)
        self.change()
        with patch('refresh.require_stopped'):
            result = self.action('refresh',projectJar='addon')
        self.assertEqual('refreshed',result['status'])

    def test_deadline_during_gate(self):
        self.setup()
        start = managed_session.GuardedJob.start
        def expire(job,*args,**kwargs):
            job.session.deadline = 0
            return start(job,*args,**kwargs)
        with patch.object(managed_session.GuardedJob,'start',expire):
            result = self.launch(code=4)
        self.assertFalse(Children.starts)
        self.assertFalse(result['outcome']['launched'])

    def test_competitors_at_spawn(self):
        self.setup(borrow=True)
        attempts = []
        start = Children.start
        def compete(job,*args,**kwargs):
            for path in (self.home/'profiles/default/writer.lock',location(self.b,'loan')/'writer.lock'):
                with self.assertRaises(Busy),writer(path,timeout=0,existing=True):
                    pass
                attempts.append(path)
            return start(job,*args,**kwargs)
        with patch.object(Children,'start',compete):
            self.launch()
        self.assertEqual(2,len(attempts))
        for path in attempts:
            with writer(path,timeout=0,existing=True):
                pass

    def test_changed_class_identity_before_replacement(self):
        self.setup(project=True)
        self.change(mod=False)
        with patch('managed_refresh.refresh',side_effect=AssertionError):
            result = self.action('refresh',4,projectJar='addon')
        self.assertIn('changed mod identity',result['findings'][0]['reason'])

    def test_policy_change_immediately_before_spawn(self):
        self.setup()
        start = managed_session.GuardedJob.start
        def change(job,*args,**kwargs):
            self.settings['authorization']['clientLaunch'] = False
            self.policy.write_bytes(canonical(self.auth))
            return start(job,*args,**kwargs)
        with patch.object(managed_session.GuardedJob,'start',change):
            result = self.launch(code=4)
        self.assertFalse(result['outcome']['launched'])
        self.assertFalse(Children.starts)

    def test_private_criterion_names_stay_local(self):
        result = sharing_summary(dict(outcome=dict(criteria={'private-addon':'passed'},
                                                   verifiedCriteria=['private-addon']),findings=[]))
        self.assertEqual({'1':'passed'},result['outcome']['criteria'])
        self.assertEqual(['1'],result['outcome']['verifiedCriteria'])

    def test_pack_only_graph_source_must_still_match(self):
        item = dict(pin(),id='sample',locations=['pack/sample.jar'])
        graph = dict(client=dict(candidates=[dict(file=item)]))
        self.req.write_bytes(canonical(dict(inputs=[],graph=graph)))
        gate = SimpleNamespace(store=SimpleNamespace(sharing=None,roots={'pack':self.src}),request=self.req,
                               files={},receipt=dict(grants={}),
                               lock=dict(purpose='pack',graph=dict(client=dict(selected=dict(sample={})))))
        with patch('managed.binding'):
            Gate.sources(gate)
            self.file.write_bytes(b'replaced')
            with self.assertRaisesRegex(ValueError,'pack input unavailable'):
                Gate.sources(gate)

    def test_lost_supervisor_lock_before_start(self):
        self.setup()
        start = managed_session.GuardedJob.start
        def change(job,*args,**kwargs):
            owner = json.loads(job.owner.read_bytes())
            owner['token'] = 'another-owner'
            job.owner.write_bytes(canonical(owner))
            return start(job,*args,**kwargs)
        with patch.object(managed_session.GuardedJob,'start',change):
            result = self.launch(code=4)
        self.assertFalse(result['outcome']['launched'])
        self.assertFalse(Children.starts)
        self.assertEqual('another-owner',json.loads((self.dest/'active.lock').read_bytes())['token'])

    def test_moved_revision_after_readiness(self):
        self.setup(project=True)
        path = self.home/'profiles/default/current.json'
        original = path.read_bytes()
        policy,request = self.policy.read_bytes(),self.req.read_bytes()
        self.change()
        next_revision = path.read_bytes()
        path.write_bytes(original)
        self.policy.write_bytes(policy)
        self.req.write_bytes(request)
        self.control['revision'] = self.receipt['revision']
        self.action()
        start = managed_session.GuardedJob.start
        def change(job,*args,**kwargs):
            path.write_bytes(next_revision)
            return start(job,*args,**kwargs)
        with patch.object(managed_session.GuardedJob,'start',change):
            result = self.launch(code=4)
        self.assertFalse(result['outcome']['launched'])
        self.assertFalse(Children.starts)
        self.assertEqual(path.read_bytes(),next_revision)

    def test_interrupted_refresh_never_revives_previous_receipt(self):
        self.setup(project=True)
        old = self.control.copy()
        current = self.home/'profiles/default/current.json'
        prior = {p:p.read_bytes() for p in (self.req,self.policy,current)}
        self.action()
        self.change()
        with patch('managed_refresh.refresh',side_effect=OSError('simulated interruption')):
            result = self.action('refresh',4,projectJar='addon')
        self.assertTrue((self.records/result['operationId']/'failed.json').exists())
        state = json.loads((self.home/'preparations/trial.json').read_bytes())
        self.assertEqual('refreshing',state['state'])
        self.assertEqual(old['receiptDigest'],state['previous']['receiptDigest'])
        for path,raw in prior.items():
            path.write_bytes(raw)
        self.control = old
        rejected = self.action(code=4)
        self.assertIn('no longer eligible',rejected['findings'][0]['reason'])
