from contextlib import contextmanager, redirect_stdout, redirect_stderr
import io
import json
import time
from unittest.mock import patch

from test_store import Fixture, manager, pin, request, snapshot
from test_solver import candidate,graph,selection
from model import fingerprint,identity
from sources import MAX_METADATA, public_source


GIT = dict(provider='github',owner='example',repository='library',asset=42)
GIT_URL = 'https://api.github.com/repos/example/library/releases/assets/42'
MAVEN = dict(provider='maven',group='org.example',module='lib',version='2',filename='lib-2.jar')
MAVEN_URL = 'https://repo.maven.apache.org/maven2/org/example/lib/2/lib-2.jar'
MC = dict(provider='minecraft',host='libraries.minecraft.net',path='test/base.jar')
MC_URL = 'https://libraries.minecraft.net/test/base.jar'


class Response(io.BytesIO):
    def __init__(self,body=b'',status=200,**headers):
        if isinstance(body,dict):
            body = json.dumps(body).encode()
        super().__init__(body)
        self.status,self.headers = status,headers

    def getheader(self,key):
        return self.headers.get(key)


class Recording:
    def __init__(self):
        self.calls = []
        self.queue = []

    @contextmanager
    def get(self,url,headers):
        self.calls.append((url,dict(headers)))
        response = self.queue.pop(0)
        if callable(response):
            response = response()
        with response:
            yield response


class Campaign(Fixture):
    def setUp(self):
        super().setUp()
        self.access = self.root/'access.json'
        self.wire = Recording()
        self.prepare({'one':pin()},{'one':GIT})

    def prepare(self,arts,routes,req=None):
        arts = {k:dict(v,source=public_source(routes[k])) if k in routes and v['visibility']=='public' else v
                for k,v in arts.items()}
        if req:
            files = list(req['inputs'])
            for side in req.get('graph',{}).values():
                files.extend(c['file'] for c in side['candidates'])
            for item in files:
                item['source'] = arts[item['id']]['source']
        self.arts = arts
        self.request = req or request(*(dict(v,id=k,targets=['client/mods/'+k+'.jar']) for k,v in arts.items()))
        self.policy.write_text(json.dumps(dict(schema=1,artifacts=arts)))
        self.req.write_text(json.dumps(self.request))
        self.scope = dict(schema=1,checkout=str(self.a),purpose=self.request['purpose'],
                          request=fingerprint(self.request),policy=fingerprint({k:identity(v) for k,v in arts.items()}),
                          expires=int(time.time())+600,files=routes)
        self.access.write_text(json.dumps(self.scope))

    def run_acquire(self,*extra,code=0,online=True,**kwargs):
        args = ['acquire','--project',str(self.a),'--policy',str(self.policy),'--shared',str(self.shared),
                '--request',str(self.req),*extra]
        if online:
            args.extend(['--online','--access',str(self.access)])
        out,err = io.StringIO(),io.StringIO()
        with redirect_stdout(out),redirect_stderr(err),patch('socket.getaddrinfo',side_effect=AssertionError) as dns, \
                patch('socket.socket.connect',side_effect=AssertionError) as connect:
            actual = manager.main(args,transport=self.wire,**kwargs)
        dns.assert_not_called()
        connect.assert_not_called()
        self.output = out.getvalue()+err.getvalue()
        self.assertEqual(code,actual,self.output)
        result = json.loads(out.getvalue())
        self.assertEqual(code,result['exitCode'])
        self.assertNotIn('secret-value',self.output)
        return result


class Acquisition(Campaign):
    def test_public_offline_without_cache(self):
        plan = self.cli('plan',code=2)
        self.assertEqual(self.scope['policy'],plan['artifactPolicyDigest'])
        self.assertEqual(fingerprint(json.loads(self.policy.read_bytes())),plan['policyDigest'])
        result = self.run_acquire(code=2,online=False)
        preview = self.run_acquire('--access',str(self.access),code=2,online=False)
        self.assertEqual({'one':public_source(GIT)},preview['access']['approved'])
        self.assertFalse(preview['access']['inherited'])
        self.assertFalse(self.wire.calls)
        self.assertFalse(result['calls'])
        self.assertFalse(snapshot(self.shared))

    def test_identity_unchanged_by_alias_or_redirects(self):
        self.wire.queue = [Response(b'one'),Response(b'two')]
        self.run_acquire()
        self.access.write_text(json.dumps(dict(self.scope,files={'one':dict(GIT,asset=43)})))
        self.run_acquire(code=3)
        self.assertEqual(1,len(self.wire.calls))
        other = dict(GIT,owner='EXAMPLE',redirects=['https://release-assets.githubusercontent.com/test'])
        self.assertEqual(public_source(GIT),public_source(other))
        self.prepare(dict(alias=pin(b'two')),dict(alias=other))
        self.run_acquire(code=5)
        self.assertEqual([b'one'],[p.read_bytes() for p in self.shared.rglob('payload')])

    def test_two_authorized_one_exception(self):
        self.prepare(dict(one=pin(),two=pin(b'two','two'),extra=pin(b'no','other')),dict(one=GIT,two=MAVEN))
        self.wire.queue = [Response(b'one'),Response(b'two')]
        r = self.run_acquire(code=3)
        self.assertEqual([GIT_URL,MAVEN_URL],[call[0] for call in self.wire.calls])
        self.assertEqual(1,len(r['findings']))
        self.assertEqual(['extra'],r['findings'][0]['chain'])
        self.assertEqual(6,r['transferredBytes'])
        self.assertEqual(6,r['cache']['retainedBytes'])
        self.assertFalse(r['proposalDigest'])
        self.assertFalse(list(self.a.rglob('current.json')))
        self.wire.calls.clear()
        r = self.run_acquire(code=3)
        self.assertEqual(2,r['cache']['hits'])
        self.assertFalse(self.wire.calls)

    def test_private_and_offline(self):
        self.prepare({'private-id':pin(visibility='private',source='secret-value')},{'private-id':GIT})
        before = snapshot(self.root)
        self.run_acquire(online=False,code=2)
        self.assertEqual(before,snapshot(self.root))
        self.run_acquire(code=3)
        self.assertNotIn('private-id',self.output)
        self.assertEqual([],self.wire.calls)

    def test_scope(self):
        for key,value in [('expires',1),('checkout',str(self.b)),('purpose','pack'),('request','x'),('policy','x')]:
            self.access.write_text(json.dumps(dict(self.scope,**{key:value})))
            self.run_acquire(code=3)
        self.run_acquire('--online',online=False,code=3)
        self.assertFalse(self.wire.calls)

    def test_local_and_warm_hits(self):
        self.request['inputs'][0]['locations'] = ['local/sample.jar']
        self.prepare(self.arts,self.scope['files'],self.request)
        r = self.run_acquire('--root','local='+str(self.src))
        self.assertEqual('local',r['acquisitions'][0]['outcome'])
        self.file.unlink()
        self.assertEqual(3,self.run_acquire(online=False)['cache']['reusedBytes'])
        self.assertFalse(self.wire.calls)

    def test_redirect(self):
        destination = 'https://release-assets.githubusercontent.com/assets/123'
        self.prepare(self.arts,dict(one=dict(GIT,redirects=[destination])))
        for wrong in (destination+'4',destination.replace('https:','http:'),'https://unapproved.example/123'):
            self.wire.queue = [Response(status=302,Location=wrong+'?signed=secret-value')]
            self.run_acquire(code=3)
        self.assertEqual([GIT_URL]*3,[url for url,_ in self.wire.calls])
        self.wire.queue = [Response(status=302,Location=destination+'?signed=secret-value'),Response(b'one')]
        self.run_acquire()
        self.assertEqual('application/octet-stream',self.wire.calls[-2][1]['Accept'])
        self.assertNotIn('Accept',self.wire.calls[-1][1])
        self.assertFalse(any(b'secret-value' in b for b in snapshot(self.shared).values()))

    def test_change_during_redirect(self):
        destination = 'https://release-assets.githubusercontent.com/assets/123'
        self.prepare(self.arts,dict(one=dict(GIT,redirects=[destination])))
        def changed():
            self.access.write_text(json.dumps(dict(self.scope,expires=1)))
            return Response(status=302,Location=destination)
        self.wire.queue = [changed]
        self.run_acquire(code=3)
        self.assertEqual(1,len(self.wire.calls))

    def test_failed_transfer_controls(self):
        def cut():
            raise ConnectionResetError('secret-value')
        for response,code in [(Response(status=429),2),(Response(b'two'),5),(Response(b'o'),5),
                              (Response(b'one'*5),5),(Response(b'one',**{'Content-Length':'5'}),5),(cut,2)]:
            self.wire.queue = [response]
            self.assertEqual(1,self.run_acquire(code=code)['calls'])
            self.assertFalse(list(self.shared.rglob('payload')))
            self.assertFalse(list(self.shared.rglob('*.json')))
            self.assertFalse(list(self.shared.rglob('.incoming-*')))
        self.wire.queue = [Response(b'one')]
        self.run_acquire()

    def test_interrupted_body_and_changed_policy(self):
        class Broken(Response):
            def read1(self,n):
                if self.tell():
                    raise ConnectionResetError('secret-value')
                return super().read1(1)
        self.wire.queue = [Broken(b'one')]
        self.assertEqual(1,self.run_acquire(code=2)['transferredBytes'])
        self.assertFalse(list(self.shared.rglob('payload')))
        self.assertFalse(list((self.shared/'v1'/'incoming').iterdir()))
        def revoked():
            self.policy.write_text(json.dumps(dict(schema=1,artifacts={})))
            return Response(b'one')
        self.wire.queue = [revoked]
        r = self.run_acquire(code=3)
        self.assertEqual((1,3),(r['calls'],r['transferredBytes']))
        self.assertEqual('blocked',r['acquisitions'][0]['outcome'])
        self.assertFalse(list(self.shared.rglob('payload')))

    def test_existing_resource_conflict(self):
        self.wire.queue = [Response(b'one'),Response(b'two')]
        self.run_acquire()
        self.prepare(dict(one=pin(b'two')),dict(one=GIT))
        self.run_acquire(code=5)
        self.assertEqual([b'one'],[p.read_bytes() for p in self.shared.rglob('payload')])

    def test_untrusted_and_missing_hash(self):
        self.prepare(self.arts,dict(one=dict(MC,host='mirror.invalid')))
        self.run_acquire(code=4)
        self.prepare(self.arts,dict(one=dict(provider='unsupported')))
        self.run_acquire(code=3)
        art = pin()
        del art['sha256']
        self.prepare(dict(one=art),dict(one=GIT))
        self.run_acquire(code=4)
        self.assertEqual([],self.wire.calls)

    def test_primary_file_and_metadata(self):
        route = dict(provider='modrinth',project='abcdefgh',version='ijklmnop',filename='+Fugue-0.25.5.jar')
        self.prepare(self.arts,dict(one=route))
        url = 'https://cdn.modrinth.com/data/abcdefgh/versions/ijklmnop/%2BFugue-0.25.5.jar'
        primary = dict(primary=True,filename=route['filename'],url=url,size=3,
                       hashes=dict(sha512=self.art['upstream']['value']))
        data = dict(id=route['version'],project_id=route['project'],game_versions=['1.12.2'],
                    files=[dict(primary=False,filename='x-dev.jar'),primary,
                           dict(primary=False,filename='x-sources.jar')])
        for bad,code in [(dict(data,project_id='wrong'),4),(dict(data,files=[primary,primary]),4),
                         (dict(data,files=[dict(primary,hashes={})]),5),
                         (dict(data,files=[dict(primary,url='https://mirror.example/f')]),4),
                         (b'X'*(MAX_METADATA+1),5),(b'{"id":1,"id":2}',4)]:
            self.wire.queue = [Response(bad)]
            self.assertEqual(1,self.run_acquire(code=code)['calls'])
        self.wire.queue = [Response(data),Response(b'one')]
        self.run_acquire()
        self.assertEqual(url,self.wire.calls[-1][0])

    def test_replan_after_inspection(self):
        root = candidate('one',inspect='after')
        lib = candidate('lib')
        arts = dict(one=pin(),lib=pin(b'lib','lib'))
        for c,key in [(root,'one'),(lib,'lib')]:
            c['file'] = dict(arts[key],id=key,targets=['client/mods/'+key+'.jar'])
        req = selection(graph(root,lib,roots=('one',)))
        self.prepare(arts,dict(one=GIT,lib=MC),req)
        report = self.root/'inspection.json'
        mod = {'class':'example.Main','modId':'one','version':'1',
               'dependencies':[dict(modId='lib',known=True,required=True,instruction='required-after')]}
        report.write_text(json.dumps([dict(classesScanned=True,sha256=self.art['sha256'],mods=[mod])]))
        self.wire.queue = [Response(b'one'),Response(b'lib')]
        result = self.run_acquire('--inspection',str(report))
        self.assertEqual([GIT_URL,MC_URL],[url for url,_ in self.wire.calls])
        self.assertTrue(result['proposalDigest'])
        self.assertFalse(self.run_acquire(online=False,code=2)['proposalDigest'])
        self.assertEqual(result['proposalDigest'],self.run_acquire('--inspection',str(report),online=False)['proposalDigest'])
        self.cli('lock','--inspection',str(report),'--base','none','--approve',result['proposalDigest'])
        self.shared = self.root/'replacement'
        self.shared.mkdir()
        self.wire.queue = [Response(b'lib'),Response(b'one')]
        replay = self.run_acquire('--inspection',str(report))
        self.assertEqual(result['proposalDigest'],replay['proposalDigest'])
        self.assertEqual(2,replay['calls'])

    def test_changed_inspection_retains_evidence(self):
        root = candidate('one',inspect='after')
        root['file'] = dict(self.art,id='one',targets=['client/mods/one.jar'])
        self.prepare(self.arts,self.scope['files'],selection(graph(root,roots=('one',))))
        report = self.root/'inspection.json'
        mod = {'class':'example.Main','modId':'changed','version':'1','dependencies':[]}
        report.write_text(json.dumps([dict(classesScanned=True,sha256=self.art['sha256'],mods=[mod])]))
        self.wire.queue = [Response(b'one')]
        r = self.run_acquire('--inspection',str(report),code=4)
        self.assertEqual((1,3,3),(r['calls'],r['transferredBytes'],r['cache']['retainedBytes']))
        self.assertEqual('verified',r['acquisitions'][0]['outcome'])
