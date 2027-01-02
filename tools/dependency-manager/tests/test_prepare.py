"""Exercise the unmodified Windows importer and inspector without a runnable JVM."""
import io
import os
import json
from pathlib import Path
import shutil
import struct
from unittest.mock import patch
import zipfile

from test_store import Fixture, Store, pin, snapshot
import test_provision
from model import canonical, fingerprint
import staging
import stage_checks as checks


def jar(marker,child=None,mod=False):
    data = io.BytesIO()
    with zipfile.ZipFile(data,'w') as z:
        manifest = 'Manifest-Version: 1.0\r\n'
        if child:
            manifest += 'ContainedDeps: inner.jar\r\n'
            z.writestr('inner.jar',child)
        z.writestr('META-INF/MANIFEST.MF',manifest+'\r\n')
        z.writestr('marker',marker)
        if marker=='native':
            z.writestr('native.dll',b'inert')
        if mod:
            z.writestr('Example.class',annotation())
    return data.getvalue()


def annotation():
    # A Java 8 class header and a visible Forge annotation. No executable methods.
    def words(*values):
        return struct.pack('>'+str(len(values))+'H',*values)
    strings = ['Example','java/lang/Object','RuntimeVisibleAnnotations',
               'Lnet/minecraftforge/fml/common/Mod;','modid','fixture','version','1.0',
               'dependencies','required-after:lib@[2,)']
    pool = b''.join(b'\1'+words(len(s))+s.encode() for s in strings)+b'\7'+words(1)+b'\7'+words(2)
    attr = words(1,4,3)+b''.join(words(i)+b's'+words(i+1) for i in (5,7,9))
    return (bytes.fromhex('cafebabe')+words(0,52,13)+pool+words(33,11,12,0,0,0,1,3,0,len(attr))+attr)


class Prepare(Fixture):
    setup_recipe = test_provision.Provision.setup_recipe
    add_mod = test_provision.Provision.add_mod
    save = test_provision.Provision.save
    provision = test_provision.Provision.provision
    evidence = test_provision.Provision.evidence

    def add(self,key,role,target,raw,**kwargs):
        if role in ('native','toolkit','scalar','fugue'):
            raw = jar(key)
        test_provision.Provision.add(self,key,role,target,raw,**kwargs)

    def ready(self,kind='forge',extra=False,declare=True,borrow=False,classifier='primary',
              config='server/config/custom.cfg',official=False):
        self.setup_recipe(kind)
        if official:
            self.loader_meta['id'] = '1.12.2-forge-'+self.spec['version']
            self.add('loader-meta','loader-metadata',staging.loader.LOADER,canonical(self.loader_meta))
            self.save()
        self.libs = self.root/'approved-libraries'
        shutil.copytree(self.src/'libraries',self.libs)
        self.original = snapshot(self.libs)
        provision = self.provision('--root','libraries='+str(self.libs))
        self.base = self.evidence(self.a,provision)
        if self.clean:
            self.provision(replay=provision['inventoryDigest'])
        self.auth = json.loads(self.policy.read_bytes())
        self.auth['binding'] = dict(operationId=provision['operationId'],sha256=provision['bindingDigest'])
        req = json.loads(self.req.read_bytes())
        if extra:
            req['purpose'] = 'integration'
            inner = jar('child')
            for key,target,raw in [('addon','client/mods/+café.jar',jar('addon',inner,True)),
                                   ('setting',config,b'test')]:
                art = pin(raw,'extra.'+key,visibility='private')
                if key=='addon':
                    art['classifier'] = classifier
                self.auth['artifacts'][key] = art
                item = dict(art,id=key,targets=[target])
                if key=='addon' and borrow:
                    self.borrow(key,art)
                    candidate = dict(file=item,minecraft='1.12.2',loader=kind,provides={'fixture':'1.0'},
                                     requires=[dict(mod='lib',range='[2,)',order='after')])
                    req['graph'] = dict(client=dict(roots=[dict(mod='fixture')],candidates=[candidate],
                                                    provided={'lib':'2'}))
                else:
                    req['inputs'].append(item)
                (self.src/key).write_bytes(raw)
                if key=='addon' and borrow:
                    self.sender.ingest(key,'local/'+key)
                    self.sender.sharing.change(self.sender,'loan',revoke=False)
                else:
                    Store(self.a,self.auth,{'local':self.src},self.shared).ingest(key,'local/'+key)
            if declare:
                parent = 'addon' if declare is True else declare
                req['recipe']['generated'] = [dict(parent=parent,target='client/mods/1.12.2/inner.jar',
                                                    side='client',sha256=pin(inner)['sha256'])]
        self.req.write_bytes(canonical(req))
        self.policy.write_bytes(canonical(self.auth))
        revision = self.commit()
        mods = {t:{} for item in req['inputs'] for t in item['targets'] if '/mods/' in t}
        if extra:
            mods['client/mods/+café.jar'] = dict(fixture='1.0')
        auth = dict(source='inert fixture only',eulaSource='inert fixture only',eulaAccepted=True,
                    toolkitActions=True,clientLaunch=False,serverLaunch=False)
        self.settings = self.auth['prepare'] = dict(checkout=str(self.a),name='trial',revision=revision,
            protectedRoots=[],heapMiB=1536,player='Test',clientQueryResult='none',hideChatHistory=True,
            mods=mods,provided=dict(client={'lib':'2'} if extra else {},server={}),authorization=auth)
        self.dest = self.a/'workspace/runtime/trial'
        self.records = self.a/'workspace/dependency-manager/evidence'

    def borrow(self,key,art):
        rule = dict(producer='sender',consumer='user',artifact=key,sha256=art['sha256'],purpose='integration')
        shared = dict(grants={'loan':rule},checkouts=dict(sender=str(self.b),user=str(self.a)))
        self.auth['sharing'] = dict(shared,project='user',revocations=[])
        policy = dict(schema=1,artifacts={key:art},sharing=dict(shared,project='sender',revocations=[]))
        self.sender = Store(self.b,policy,{'local':self.src},self.shared)
        policy = dict(policy,sharing=dict(policy['sharing'],revocations=['loan']))
        self.revoker = Store(self.b,policy,{},self.shared)

    def prepare(self,code=0):
        self.policy.write_bytes(canonical(self.auth))
        result = self.cli('prepare','--root','jdk='+str(self.jdk),code=code)
        if code:
            self.assertNotIn('receiptDigest',result)
            self.assertFalse(list(self.records.rglob('prepared.json')))
            if 'operationId' in result:
                path = self.records/result['operationId']/'failed.json'
                self.failure = json.loads(path.read_bytes())
                self.assertEqual(result['operationId'],self.failure['operationId'])
                self.assertEqual(fingerprint(self.auth),self.failure['policyDigest'])
                self.assertTrue(self.failure['reason'])
            return result['findings'][0]['reason']
        receipt = json.loads((self.records/result['operationId']/'prepared.json').read_bytes())
        self.assertEqual(fingerprint(receipt),result['receiptDigest'])
        self.assertEqual(fingerprint(self.auth),receipt['policyDigest'])
        self.assertEqual(result['policyDigest'],receipt['policyDigest'])
        cache = result['cache']
        local = {row['identity']['sha256']:row['identity']['bytes'] for row in self.base['inputs'].values()
                 if row['identity']['visibility']=='private'}
        self.assertEqual(sum(local.values()),cache['localBytes'])
        grants = receipt['grants']
        self.assertEqual(sum(self.auth['artifacts'][k]['bytes'] for k in grants),cache['grantedBytes'])
        stored = {a['sha256']:a['bytes'] for k,a in self.auth['artifacts'].items()
                  if a['sha256'] not in local and k not in grants}
        self.assertEqual((len(stored),sum(stored.values())),(cache['hits'],cache['reusedBytes']))
        self.assertEqual(result['revision'],self.settings['revision'])
        self.assertEqual(0,result['transferredBytes'])
        self.assertEqual(self.original,snapshot(self.libs))
        return receipt

    def test_forge_installer_version_argument(self):
        self.ready(official=True)
        self.prepare()
        args = (self.dest/'client.args').read_text().splitlines()
        self.assertEqual('"1.12.2-forge-14.23.5.2864"',args[args.index('"--version"')+1])

    def test_forge(self):
        self.ready()
        receipt = self.prepare()
        self.assertIn('server.args',receipt['files'])
        profile = self.dest/'profile.json'
        data = json.loads(profile.read_bytes())
        self.assertFalse(data['authorization']['clientLaunch'])
        self.assertFalse(data['authorization']['serverLaunch'])
        self.assertNotIn('clientViewDistance',data)
        self.assertEqual([str(self.libs)],data['libraryRoots'])
        self.assertEqual(str(self.assets),data['assets'])
        self.assertFalse(list((self.a/'workspace/dependency-manager/work').glob('*/view/libraries')))
        # Independent importer comparison, neither fixture executes.
        with patch.dict(os.environ, {'MINECRAFT_MOD_AGENT_SLOT': 'unmanaged'}):
            legacy = staging.import_runtime(profile,self.a/'workspace','unmanaged')
        self.assertEqual('prepared',legacy['status'])
        for path in (self.dest,Path(legacy['root'])):
            manifest = json.loads((path/'runtime.json').read_bytes())
            self.assertEqual(self.settings['authorization'],manifest['authorization'])
            for row in manifest['inputs']:
                self.assertEqual(receipt['files'][row['path']],checks.sha(path/row['path']))
        self.assertEqual(legacy['inputs'],len(self.base['paths']))
        with self.assertRaisesRegex(ValueError,'Windows limit'):
            checks.arguments(self.dest,data,dict(client=['x'*80+str(i) for i in range(400)]),'client')
        with self.assertRaisesRegex(ValueError,'component too long'):
            checks.check_paths(self.dest,['client/mods/'+'x'*256])
        before = snapshot(self.dest)
        self.cli('prepare','--root','jdk='+str(self.jdk),code=4)
        self.assertEqual(before,snapshot(self.dest))

    def test_selected_cleanroom_server(self):
        self.ready('cleanroom',extra=True)
        self.settings.update(runtimeMode='server',shareInputs=True)
        receipt = self.prepare()
        self.assertEqual({'server'},set(receipt['inspection']))
        self.assertIn('server/config/custom.cfg',receipt['files'])
        self.assertFalse((self.dest/'client').exists())
        self.assertFalse((self.dest/'assets').exists())
        self.assertIn('runtime-inputs/',(self.dest/'server.args').read_text())

    def test_selected_cleanroom_client(self):
        self.ready('cleanroom',extra=True)
        self.settings.update(runtimeMode='client',shareInputs=True)
        receipt = self.prepare()
        self.assertEqual({'client'},set(receipt['inspection']))
        self.assertFalse((self.dest/'server').exists())
        self.assertIn('runtime-inputs/',(self.dest/'client.args').read_text())

    def test_cleanroom(self):
        self.ready('cleanroom',extra=True)
        self.settings.update(clientViewDistance=16,serverViewDistance=12)
        receipt = self.prepare()
        self.assertIn('\nrenderDistance:16\n',(self.dest/'client/options.txt').read_text())
        self.assertEqual(dict(client=16,server=12),json.loads((self.dest/'runtime.json').read_bytes())['viewDistance'])
        self.assertIn('+Fugue-0.25.5.jar',receipt['inspection']['client']['mods'])
        self.assertNotIn('+café.jar',receipt['inspection']['server']['mods'])
        self.assertIn('server/config/custom.cfg',receipt['files'])
        self.assertEqual(str(self.server),self.base['serverInstall'])
        self.assertEqual({'fixture':'1.0'},receipt['inspection']['client']['mods']['+café.jar']['provides'])
        self.assertEqual({},receipt['grants'])
        roots = [self.b,self.src,self.server,self.libs,self.shared,self.assets,self.game,
                 self.a/'workspace/dependency-manager']
        originals = [snapshot(path) for path in roots]
        for target in ['client/mods/+café.jar','server/config/custom.cfg','client/mods/+Fugue-0.25.5.jar']:
            (self.dest/target).write_bytes(b'changed')
        self.assertEqual(originals,[snapshot(path) for path in roots])

    def test_undeclared_child(self):
        self.ready(extra=True,declare=False)
        self.assertIn('unexpected or missing bundled',self.prepare(4))

    def test_direct_development_jar(self):
        self.ready(extra=True,classifier='dev')
        self.assertIn('expected primary runtime mod',self.prepare(4))
        self.assertFalse(self.dest.exists())

    def test_path_limit_before_import(self):
        self.ready(extra=True,config='server/config/'+'x'*256)
        with patch('staging.import_runtime',side_effect=AssertionError):
            self.assertIn('component too long',self.prepare(4))
        self.assertFalse(self.dest.exists())

    def test_private_import_error_identifies_attempt(self):
        self.ready(extra=True,borrow=True)
        self.settings['player'] = 'invalid name'
        self.assertEqual('restricted operation blocked',self.prepare(4))
        self.assertIn('Invalid local player name',self.failure['diagnostics'][0])
        self.assertFalse(self.dest.exists())

    def test_provision_again_with_pinned_game_inputs(self):
        self.ready()
        evidence = self.evidence(self.a,self.provision())
        self.assertEqual(self.base['inventoryDigest'],evidence['inventoryDigest'])
        self.assertEqual(self.base['assets'],evidence['assets'])

    def test_wrong_parent(self):
        self.ready(extra=True,declare='toolkit')
        self.assertIn('parent or target',self.prepare(4))

    def test_missing_pack(self):
        req = dict(json.loads(self.req.read_bytes()),purpose='pack',pack='exact')
        req['inputs'][0]['locations'] = ['pack/sample.jar']
        self.req.write_bytes(canonical(req))
        errors = self.cli('prepare',code=4)['findings']
        self.assertIn('pack unavailable',[e['reason'] for e in errors])
        self.assertIn('pack input unavailable',[e['reason'] for e in errors])
        self.assertFalse((self.a/'workspace/runtime').exists())

    def test_authority_and_pins(self):
        self.ready()
        for obj,key,value in [(self.settings,'revision','f'*64),(self.settings,'checkout',str(self.b)),
                              (self.settings,'protectedRoots',[str(self.b)]),
                              (self.settings['authorization'],'toolkitActions',False),
                              (self.settings['authorization'],'eulaAccepted',False),
                              (self.auth['binding'],'sha256','a'*64),(self.auth,'prepare',None)]:
            with self.subTest(key=key):
                old = obj[key]
                obj[key] = value
                self.prepare(3)
                obj[key] = old
        self.auth.pop('binding')
        self.policy.write_bytes(canonical(self.auth))
        self.cli('prepare',code=2)
        self.assertFalse(self.dest.exists())

    def test_inspected_dependency_and_mod_drift(self):
        self.ready(extra=True)
        self.settings['provided']['client']['lib'] = '1'
        self.assertIn('unresolved staged dependencies on client',self.prepare(4))
        self.settings['name'] = 'retry'
        self.settings['mods']['client/mods/+café.jar']['fixture'] = '2.0'
        self.assertIn('unexpected mod IDs',self.prepare(4))

    def test_view_distance_of_one_side_and_out_of_range(self):
        self.ready()
        self.settings['serverViewDistance'] = 2
        self.prepare(4)
        self.assertFalse(self.dest.exists())
        self.settings['serverViewDistance'] = 12
        self.prepare()
        self.assertEqual(dict(client=6,server=12),json.loads((self.dest/'runtime.json').read_bytes())['viewDistance'])

    def test_staged_drift(self):
        self.ready()
        original = staging.import_runtime
        def altered(profile,workspace,name):
            result = original(profile,workspace,name)
            root = workspace/'runtime'/name
            if name=='extra':
                (root/'client/mods/surprise.jar').write_bytes(b'extra')
            elif name=='missing':
                (root/'client/mods/agenttesttoolkit-1.13.0.jar').unlink()
            elif name=='order':
                args = root/'client.args'
                lines = args.read_text().splitlines(True)
                i = lines.index('"-cp"\n')+1
                lines[i] = '"'+ ';'.join(reversed(lines[i].strip('"\n').split(';'))) +'"\n'
                args.write_text(''.join(lines))
            elif name in ('manifest','view','extra-input','missing-input'):
                path = root/'runtime.json'
                data = json.loads(path.read_bytes())
                if name=='manifest':
                    data['authorization']['clientLaunch'] = True
                elif name=='view':
                    data['viewDistance']['server'] = 5
                elif name=='extra-input':
                    data['inputs'].append(dict(path='libraries/extra.jar',sha256='a'*64))
                else:
                    data['inputs'] = [row for row in data['inputs'] if not row['path'].startswith('server/mods/')]
                result['inputs'] = len(data['inputs'])
                path.write_bytes(canonical(data))
                result['manifestSha256'] = checks.sha(path)
            else:
                (root/target.replace('-','/')).write_bytes(b'altered')
            return result
        with patch('staging.import_runtime',side_effect=altered):
            for name,reason in [('extra','surprise.jar'),('missing','client/mods/agenttesttoolkit'),
                                ('extra-input','libraries/extra.jar'),('missing-input','server/mods/agenttesttoolkit'),
                                ('order','argument drift'),
                                ('manifest','control drift'),('view','control drift viewDistance'),('natives-native.dll','DLL drift'),
                                ('client-options.txt','control or argument'),('assets-indexes-1.12.json','byte drift')]:
                with self.subTest(name=name):
                    target = name
                    self.settings['name'] = name.split('.')[0]
                    self.assertIn(reason,self.prepare(4))

    def test_change_between_input_and_native_checks(self):
        self.ready()
        original = checks.native_digests
        def drift(root,cp,locations):
            (root/'assets/indexes/1.12.json').write_bytes(b'changed')
            return original(root,cp,locations)
        with patch('stage_checks.native_digests',side_effect=drift), patch('staging.inspect_side',return_value={}):
            self.assertIn('post-inspection drift',self.prepare(4))

    def test_change_during_inspection(self):
        self.ready()
        def drift(root,side,*_):
            (root/side/'config/devtool/devtool.cfg').write_text('changed')
            return {}
        with patch('staging.inspect_side',side_effect=drift):
            self.assertIn('post-inspection drift',self.prepare(4))

    def test_named_grant_and_graph(self):
        self.ready(extra=True,borrow=True)
        receipt = self.prepare()
        self.assertEqual({'addon':Store(self.a,self.auth,{},self.shared).grant_digest('addon')},receipt['grants'])
        self.assertEqual(64,len(receipt['grants']['addon']))
        self.assertEqual(1,len(receipt['inspection']['client']['mods']['+café.jar']['edges']))

    def test_revocation_during_preparation(self):
        self.ready(extra=True,borrow=True)
        def revoke(root,side,*_):
            if side=='client':
                self.revoker.sharing.change(self.revoker,'loan',revoke=True)
            return {}
        with patch('staging.inspect_side',side_effect=revoke):
            self.assertEqual('restricted operation blocked',self.prepare(3))
            self.assertEqual('Approval',self.failure['error'])
