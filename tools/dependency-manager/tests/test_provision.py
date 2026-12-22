"""Synthetic metadata and inert byte strings only. No real installer or JVM."""
import hashlib
import json
from pathlib import Path
import shutil
from unittest.mock import patch

from test_store import Fixture, snapshot, pin
from test_plan import TOOL
from model import canonical, fingerprint
from preview import project
import loader_inputs as loader


def sha1(raw):
    return hashlib.sha1(raw).hexdigest()


def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(raw)


class Provision(Fixture):
    def setup_recipe(self,kind='cleanroom',toolkit='1.13.0'):
        self.kind = kind
        self.clean = kind=='cleanroom'
        spec = self.spec = json.loads((TOOL/'recipes.json').read_bytes())[kind]
        self.jdk = self.root/'jdk'
        self.game = self.root/'game'
        self.server = self.root/'server'
        self.assets = self.root/'assets'
        self.java = b'inert java fixture'
        self.release = b'JAVA_VERSION="25.0.3"\n' if self.clean else b'JAVA_VERSION="1.8.0_462"\n'
        write(self.jdk/('bin/java.exe' if self.clean else 'jre/bin/java.exe'),self.java)
        write(self.jdk/'release',self.release)
        self.items,self.arts,self.required,self.sources = {},{},{},{}
        self.add('client','minecraft-client',loader.CLIENT,b'client',alias='game')
        obj = b'asset'
        h = sha1(obj)
        idx = canonical({'objects':{'sound':{'hash':h,'size':len(obj)}}})
        self.add('private-asset','asset','assets/objects/'+h[:2]+'/'+h,obj,alias='assets')
        self.add('index','asset-index',loader.ASSETS,idx,alias='assets')
        index = dict(id='1.12',sha1=sha1(idx))
        libpath = 'libraries/example/common/1/common-1.jar'
        self.add('lib','library',libpath,b'lib')
        self.add('native','native','libraries/example/native/1/native-windows.jar',b'native')
        self.add('loader','loader',spec['loaderTarget'],b'loader',version=spec['version'])
        native = dict(name='example:native:1',natives={'windows':'natives-windows'},
                      downloads={'classifiers':{'natives-windows':dict(sha1=sha1(self.sources['native'].read_bytes()),
                                  url='https://example.invalid/native-windows.jar')}})
        lib = dict(name='example:common:1',downloads={'artifact':dict(path=libpath[10:],sha1=sha1(b'lib'))})
        binary = dict(name=spec['loaderLibrary'],downloads={'artifact':dict(path=spec['loaderTarget'][10:],
                                                                           sha1=sha1(b'loader'))})
        self.loader_meta = dict(mainClass=spec['main'],libraries=[binary])
        self.mc = dict(assetIndex=index,libraries=[lib])
        self.add_mod('toolkit','agenttesttoolkit-'+toolkit+'.jar',toolkit)
        if self.clean:
            self.add_mod('fugue','+Fugue-0.25.5.jar','0.25.5')
            self.add_mod('scalar','Scalar Legacy-1.0.1.jar','1.0.1')
            self.add('installer','installer','inputs/installer.jar',b'inert installer',version=spec['version'])
            self.mc.update(uid='net.minecraft',version='1.12.2',compatibleJavaMajors=[25,26],
                           mainJar={'downloads':{'artifact':{'sha1':sha1(b'client')}}})
            self.loader_meta.update(uid='net.minecraftforge',version=spec['version'],compatibleJavaMajors=[25],
                                    requires=[{'uid':'net.minecraft','equals':'1.12.2'},
                                              {'uid':'org.lwjgl','equals':'3.4.3'}])
            self.loader_meta['+tweakers'] = [loader.TWEAKER]
            self.lwjgl = dict(uid='org.lwjgl',version='3.4.3',libraries=[native])
            self.add('lwjgl','lwjgl-metadata',loader.LWJGL,canonical(self.lwjgl))
            self.server_path = 'libraries/example/server/1/server-1.jar'
            self.add('server-lib','library',self.server_path,b'server',alias='server')
            self.args = '\r\n'.join(['-cp',';'.join([spec['loaderTarget'],self.server_path]).replace('/','\\'),
                                     spec['main'],'--tweakClass',loader.SERVER_TWEAKER]).encode()
            self.add('args','server-arguments',loader.ARGUMENTS,self.args,alias='server')
            write(self.server/spec['loaderTarget'],b'loader')
        else:
            self.mc.update(id='1.12.2',downloads=dict(client=dict(sha1=sha1(b'client')),
                                                     server=dict(sha1=sha1(b'vanilla'))))
            self.mc['libraries'].append(native)
            self.loader_meta.update(inheritsFrom='1.12.2',id='forge-'+spec['version'],
                                    minecraftArguments='--tweakClass '+loader.TWEAKER)
            self.add('server','vanilla-server',loader.SERVER,b'vanilla',alias='game')
        self.add('game-meta','minecraft-metadata',loader.GAME,canonical(self.mc))
        self.add('loader-meta','loader-metadata',loader.LOADER,canonical(self.loader_meta))
        self.save()

    def add_mod(self,key,name,version):
        self.add(key,key,'client/mods/'+name,key.encode(),version=version)
        self.items[key]['targets'].append('server/mods/'+name)

    def add(self,key,role,target,raw,alias='local',version='1'):
        art = pin(raw,'fixture.'+key,version=version,visibility='private' if alias in ('assets','game') else 'public')
        path = target
        if role=='server-arguments':
            path = self.spec['serverArgs']
        elif alias=='assets':
            path = target[len('assets/'):]
        roots = dict(local=self.src,server=self.server,assets=self.assets,game=self.game)
        self.sources[key] = roots[alias]/path
        write(self.sources[key],raw)
        self.items[key] = dict(art,id=key,targets=[target],locations=[alias+'/'+path])
        self.arts[key] = art
        self.required[key] = dict(id=key,role=role,sha256=art['sha256'],action='locate')

    def save(self,approve=True):
        req = dict(schema=1,minecraft='1.12.2',loader=self.kind,purpose='minimal-'+self.kind,
                   inputs=list(self.items.values()),observed={'scalar':'1.0.0'} if self.clean else {},
                   recipe=dict(id='synthetic',loader=self.kind,version=self.spec['version'],
                               javaMajor=self.spec['javaMajor'],required=list(self.required.values())))
        if approve:
            self.approval = dict(selection=fingerprint(project(req,req['inputs'],req['inputs'],{})),
                                 java=pin(self.java)['sha256'],release=pin(self.release)['sha256'])
        self.policy.write_bytes(canonical(dict(schema=1,artifacts=self.arts,provision=self.approval)))
        self.req.write_bytes(canonical(req))

    def provision(self,*args,code=0,replay=None):
        roots = dict(jdk=self.jdk,game=self.game,assets=self.assets)
        if not replay:
            roots['local'] = self.src
            if self.clean:
                roots['server'] = self.server
        opts = [v for k,p in roots.items() for v in ('--root',k+'='+str(p))]
        if replay:
            opts.extend(['--replay',replay])
        with patch('subprocess.Popen',side_effect=AssertionError) as start, \
                patch('socket.getaddrinfo',side_effect=AssertionError) as dns, \
                patch('socket.socket.connect',side_effect=AssertionError) as connect:
            result = self.cli('provision',*opts,*args,code=code,project=self.b if replay else self.a)
        for trap in (start,dns,connect):
            trap.assert_not_called()
        self.assertEqual((0,0),(result['transferredBytes'],result['stagedBytes']))
        return result

    def evidence(self,checkout,r):
        path = checkout/'workspace/dependency-manager/work'/r['operationId']/'provision.json'
        return json.loads(path.read_bytes())

    def blocked(self,reason,code=4):
        result = self.provision(code=code)
        self.assertIn(reason,result['findings'][0]['reason'])
        self.assertNotIn('operationId',result)

    def test_cleanroom_rebuild(self):
        self.setup_recipe()
        before = snapshot(self.server)
        result = self.provision()
        self.assertEqual(before,snapshot(self.server))
        first = self.evidence(self.a,result)
        self.assertEqual('local/'+self.spec['loaderTarget'],first['inputs']['loader']['origin'])
        self.assertEqual(self.arts['client']['sha256'],first['inputs']['client']['identity']['sha256'])
        self.assertEqual(self.approval['java'],first['javaSha256'])
        self.assertEqual(self.approval['release'],first['releaseSha256'])
        self.assertEqual(str(self.server),first['serverInstall'])
        self.assertEqual('1.0.0',first['observed']['scalar'])
        self.assertIn('client/mods/Scalar Legacy-1.0.1.jar',first['paths'])
        record, = self.shared.rglob('inventory.json')
        raw = record.read_bytes()
        self.assertEqual(result['inventoryDigest'],hashlib.sha256(raw).hexdigest())
        for term in ('private-asset',self.arts['client']['sha256'],'authorization','jdk','eula','secret',
                     'observed','locations',str(self.root.drive)):
            self.assertNotIn(term,raw.decode())
        for name in ('a','server','sources'):
            path = self.root/name
            self.assertEqual(path,path.resolve(strict=True))
            shutil.rmtree(path)
        for name in ('game','assets','jdk'):
            path = self.root/name
            self.assertEqual(path,path.resolve(strict=True))
            new = self.root/(name+'-second')
            self.assertEqual(self.root,new.resolve().parent)
            path.rename(new)
            setattr(self,name,new)
        cache = snapshot(self.shared)
        replay = self.provision(replay=result['inventoryDigest'])
        self.assertEqual(cache,snapshot(self.shared))
        self.assertFalse(replay['installerExecuted'])
        self.assertTrue(replay['replayed'])
        self.assertEqual(0,replay['cache']['retainedBytes'])
        second = self.evidence(self.b,replay)
        self.assertTrue(second['inputs']['loader']['origin'].startswith('shared/'))
        self.assertEqual(replay['viewBytes'],second['metrics']['viewBytes'])
        self.assertEqual(first['classpath'],second['classpath'])
        self.assertEqual(first['inventoryDigest'],second['inventoryDigest'])
        install = Path(second['serverInstall'])
        self.assertTrue(install.is_relative_to(self.b))
        self.assertEqual(self.args,(install/self.spec['serverArgs']).read_bytes())
        for key,item in self.items.items():
            self.assertEqual(first['inputs'][key]['identity'],second['inputs'][key]['identity'])
            for t in item['targets']:
                self.assertEqual(item['sha256'],pin(Path(second['paths'][t]).read_bytes())['sha256'])
        for t in second['classpath']['server']:
            self.assertEqual((install/t).read_bytes(),Path(second['paths'][t]).read_bytes())
        self.provision(replay='0'*64,code=4)
        record.write_bytes(b'{}')
        self.provision(replay=result['inventoryDigest'],code=5)

    def test_newer_toolkit_on_cleanroom(self):
        self.setup_recipe(toolkit='1.15.0')
        self.assertIn('server/mods/agenttesttoolkit-1.15.0.jar',self.evidence(self.a,self.provision())['paths'])

    def test_newer_toolkit_on_forge(self):
        self.setup_recipe('forge','1.15.0')
        self.assertIn('server/mods/agenttesttoolkit-1.15.0.jar',self.evidence(self.a,self.provision())['paths'])

    def test_unqualified_toolkit(self):
        # A version that is only part of a qualified one is not qualified.
        for version in ('1.12.0','1.14','1.14.1','1.15','1.15.1'):
            with self.subTest(version=version):
                self.setup_recipe('forge',version)
                self.blocked('wrong support version')
        self.setup_recipe('forge','1.14.0')
        self.items['toolkit']['targets'] = [s+'/mods/agenttesttoolkit-1.13.0.jar' for s in ('client','server')]
        self.save()
        self.blocked('wrong support version')

    def test_official_forge_metadata_id(self):
        self.setup_recipe('forge')
        for prefix in ('1.12.2-forge-','other-forge-'):
            self.loader_meta['id'] = prefix+self.spec['version']
            self.add('loader-meta','loader-metadata',loader.LOADER,canonical(self.loader_meta))
            self.save()
            if prefix=='other-forge-':
                self.blocked('wrong inherited Forge version')
            else:
                self.provision()

    def test_forge_control(self):
        self.setup_recipe('forge')
        result = self.provision()
        self.assertEqual(8,result['javaMajor'])
        self.assertEqual('14.23.5.2864',result['version'])
        evidence = self.evidence(self.a,result)
        self.assertIsNone(evidence['serverInstall'])
        self.assertEqual([self.spec['loaderTarget'],loader.SERVER],evidence['classpath']['server'])
        self.assertNotIn('fugue',str(evidence).lower())
        self.assertNotIn('scalar',str(evidence).lower())
        replay = self.provision(replay=result['inventoryDigest'])
        self.assertEqual(evidence['classpath'],self.evidence(self.b,replay)['classpath'])

    def test_no_implicit_authority(self):
        self.setup_recipe()
        self.provision('--online','--access',str(self.policy),code=4)
        self.policy.write_bytes(canonical(dict(schema=1,artifacts=self.arts)))
        self.provision(code=3)
        self.assertFalse(snapshot(self.shared))
        self.assertFalse(snapshot(self.a))

    def test_server_tampering(self):
        self.setup_recipe()
        for file in [self.server/self.spec['loaderTarget'],self.sources['args'],self.sources['server-lib']]:
            raw = file.read_bytes()
            file.write_bytes(raw+b'x')
            self.provision(code=5)
            file.write_bytes(raw)
        for bad,reason in [(self.args.replace(b'-cp',b'-xx'),'five-line server'),
                           (self.args+b'\r\nextra','five-line server'),
                           (self.args.replace(b'libraries',b'..\\outside'),'unsafe path'),
                           (self.args.replace(b';',b';libraries\\unknown.jar;'),'outside reviewed'),
                           (self.args.replace(self.args.splitlines()[1],self.server_path.encode()),
                            'matching client/server loader missing')]:
            self.add('args','server-arguments',loader.ARGUMENTS,bad,alias='server')
            self.save()
            self.blocked(reason)
        self.assertFalse(snapshot(self.shared))
        self.assertFalse(snapshot(self.a))

    def test_missing_native_and_missing_pin(self):
        self.setup_recipe()
        self.sources['native'].unlink()
        gap, = self.provision(code=2)['findings']
        self.assertEqual('native',gap['chain'][0])
        self.required['args']['sha256'] = None
        self.save()
        self.assertEqual('missing independent pin',self.provision(code=3)['findings'][0]['reason'])
        self.assertFalse(snapshot(self.shared))

    def test_generic_metadata_and_lwjgl(self):
        self.setup_recipe()
        original = canonical(self.mc)
        self.mc['libraries'] *= 3
        self.add('game-meta','minecraft-metadata',loader.GAME,canonical(self.mc))
        self.save(approve=False)
        self.blocked('layout differs',3)
        self.add('game-meta','minecraft-metadata',loader.GAME,original)
        self.lwjgl['version'] = '3.3.1'
        self.add('lwjgl','lwjgl-metadata',loader.LWJGL,canonical(self.lwjgl))
        self.save()
        self.blocked('wrong Cleanroom metadata')
        self.assertFalse(snapshot(self.shared))

    def test_unapproved_library_and_missing_loader(self):
        self.setup_recipe()
        self.add('unexpected','library','libraries/extra.jar',b'unexpected')
        self.save()
        self.blocked('unexpected library outside classpaths')
        for mapping in (self.items,self.arts,self.required):
            del mapping['unexpected']
        self.loader_meta['libraries'][0]['name'] = 'example:other-loader:1'
        self.add('loader-meta','loader-metadata',loader.LOADER,canonical(self.loader_meta))
        self.save()
        self.blocked('missing or ambiguous loader coordinate')
        self.assertFalse(snapshot(self.shared))

    def test_private_replay_needs_own_inputs(self):
        self.setup_recipe()
        inventory = self.provision()['inventoryDigest']
        before = snapshot(self.shared)
        self.sources['private-asset'].unlink()
        result = self.provision(replay=inventory,code=2)
        self.assertEqual('private-asset',result['findings'][0]['chain'][-1])
        self.assertFalse(snapshot(self.b))
        self.assertEqual(before,snapshot(self.shared))

    def test_revoked_before_local_receipt(self):
        self.setup_recipe('forge')
        import provision
        original = provision.materialize
        def revoke(*args):
            outputs = original(*args)
            self.policy.write_bytes(canonical(dict(schema=1,artifacts=self.arts)))
            return outputs
        with patch('provision.materialize',revoke):
            self.provision(code=3)
        self.assertFalse(list(self.a.rglob('provision.json')))
        self.assertFalse(list(self.shared.rglob('inventory.json')))

    def test_mod_sides_and_assets(self):
        self.setup_recipe()
        self.items['fugue']['targets'].pop()
        self.save()
        self.blocked('wrong support version, filename or side for fugue')
        self.add_mod('fugue','+Fugue-0.25.5.jar','0.25.5')
        old = self.items['private-asset']['targets'][0]
        self.add('private-asset','asset',old,b'wrong',alias='assets')
        self.save()
        self.blocked('metadata hash or size mismatch')
        self.assertFalse(snapshot(self.shared))

    def test_native_is_required_by_metadata(self):
        self.setup_recipe()
        for mapping in (self.items,self.arts,self.required):
            del mapping['native']
        self.save()
        self.blocked('expected one library named native-windows.jar')
        self.assertFalse(snapshot(self.shared))

    def test_forge_isolation_and_java(self):
        self.setup_recipe('forge')
        nested = self.jdk/'jre'/'release'
        write(nested,b'JAVA_VERSION="25.0.3"\n')
        self.blocked('size or digest differs',5)
        nested.unlink()
        self.release = b'JAVA_VERSION="25.0.3"\n'
        write(self.jdk/'release',self.release)
        self.save()
        self.blocked('Java major mismatch')
        self.release = b'JAVA_VERSION="1.8.0_462"\n'
        write(self.jdk/'release',self.release)
        self.mc['downloads']['server']['sha1'] = '0'*40
        self.add('game-meta','minecraft-metadata',loader.GAME,canonical(self.mc))
        self.save()
        self.blocked('metadata hash or size mismatch')
        self.mc['downloads']['server']['sha1'] = sha1(b'vanilla')
        self.add('game-meta','minecraft-metadata',loader.GAME,canonical(self.mc))
        self.add_mod('scalar','Scalar Legacy-1.0.1.jar','1.0.1')
        self.save()
        self.blocked('unexpected base role scalar')
        self.assertFalse(snapshot(self.shared))
