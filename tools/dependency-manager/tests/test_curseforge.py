import hashlib
import json
from unittest.mock import Mock,patch

from test_acquire import Campaign,Response
from test_store import pin,snapshot

API = 'https://api.curseforge.com/v1/mods/12345'
FILE = API+'/files/67890'
CDN = 'https://edge.forgecdn.net/files/67/890/Scalar%20Legacy-1.0.1.jar'
ROUTE = dict(provider='curseforge',project=12345,file=67890,filename='Scalar Legacy-1.0.1.jar',download=CDN)
SIGNED = CDN+'?signature=secret-value'
PROJECT = dict(id=12345,gameId=432,allowModDistribution=True,isAvailable=True)
HASH = hashlib.sha1(b'one').hexdigest()
RECORD = dict(id=67890,gameId=432,modId=12345,isAvailable=True,fileName=ROUTE['filename'],
              fileLength=3,gameVersions=['1.12.2'],hashes=[dict(algo=1,value=HASH)])


def api(data):
    return Response(dict(data=data))


class CurseForge(Campaign):
    def setUp(self):
        super().setUp()
        self.prepare({'sample':pin(upstream=dict(algorithm='sha1',value=HASH))},{'sample':ROUTE})
        self.secret = Mock(return_value='synthetic-secret-value')

    def acquire_cf(self,code=0):
        result = self.run_acquire('--curseforge',code=code,secret=self.secret)
        if code:
            item = result['manualImports']['sample']
            self.assertEqual((12345,67890,ROUTE['filename'],3,self.art['sha256']),
                             tuple(item[k] for k in ('project','file','filename','bytes','sha256')))
            self.assertIn('Manual import sample',self.output)
        for url,headers in self.wire.calls:
            if url.startswith(API):
                self.assertEqual('synthetic-secret-value',headers['x-api-key'])
            else:
                self.assertNotIn('x-api-key',headers)
        self.assertFalse(any(b'secret-value' in raw for raw in snapshot(self.root).values()))
        return result

    def test_allowed_and_replay(self):
        self.wire.queue = [api(PROJECT),api(RECORD),api(SIGNED),Response(b'one')]
        result = self.acquire_cf()
        self.assertEqual([API,FILE,FILE+'/download-url',SIGNED],[url for url,_ in self.wire.calls])
        self.assertEqual(3,result['cache']['retainedBytes'])
        self.assertEqual({},result['manualImports'])
        self.secret.assert_called_once_with()
        self.secret.reset_mock()
        self.wire.calls.clear()
        self.acquire_cf()
        self.run_acquire('--curseforge',online=False,secret=self.secret)
        self.secret.assert_not_called()
        self.assertEqual([],self.wire.calls)
        self.commit()
        self.assertFalse(any(b'secret-value' in raw for raw in snapshot(self.root).values()))

    def test_disabled_and_manual_import(self):
        result = self.run_acquire(code=2,secret=self.secret)
        self.assertEqual('CurseForge disabled',result['findings'][0]['reason'])
        self.assertIn('sample',result['manualImports'])
        self.secret.assert_not_called()
        self.assertFalse(self.wire.calls)
        self.cli('import')
        self.assertTrue(self.run_acquire(online=False)['proposalDigest'])
        self.assertFalse(self.wire.calls)

    def test_missing_token(self):
        self.secret.return_value = None
        result = self.acquire_cf(code=2)
        self.assertEqual('missing CurseForge key',result['findings'][0]['reason'])
        self.assertFalse(self.wire.calls)
        self.secret.reset_mock()
        self.run_acquire('--curseforge','--access',str(self.access),code=2,online=False,secret=self.secret)
        self.secret.assert_not_called()

    def test_missing_distribution_permission(self):
        for permission in (False,None,1):
            self.wire.queue = [api(dict(PROJECT,allowModDistribution=permission))]
            self.assertEqual(1,self.acquire_cf(code=2)['calls'])
        self.wire.queue = [api(PROJECT),api(dict(RECORD,isAvailable=False))]
        self.assertEqual(2,self.acquire_cf(code=2)['calls'])
        self.assertFalse(list(self.shared.rglob('payload')))

    def test_wrong_file_and_game(self):
        for change in [dict(modId=999),dict(id=555),dict(gameId=1),dict(fileName='other.jar'),
                       dict(gameVersions=[])]:
            self.wire.queue = [api(PROJECT),api(dict(RECORD,**change))]
            self.assertEqual(2,self.acquire_cf(code=4)['calls'])
        self.wire.queue = [api(dict(PROJECT,id=222))]
        self.assertEqual(1,self.acquire_cf(code=4)['calls'])

    def test_expired_or_denied_link(self):
        for third in [api(None),api(SIGNED+'&Expires=1'),Response(status=403),Response(status=410)]:
            self.wire.queue = [api(PROJECT),api(RECORD),third]
            self.assertEqual(3,self.acquire_cf(code=2)['calls'])
        self.wire.queue = [api(PROJECT),api(RECORD),api(SIGNED),Response(status=403)]
        self.assertEqual(4,self.acquire_cf(code=2)['calls'])
        self.assertFalse(list(self.shared.rglob('payload')))

    def test_hash_evidence_and_body(self):
        for change in [dict(hashes=[]),dict(hashes=[dict(algo=1,value='0'*40)]),dict(fileLength=4)]:
            self.wire.queue = [api(PROJECT),api(dict(RECORD,**change))]
            self.assertEqual(2,self.acquire_cf(code=5)['calls'])
        self.wire.queue = [api(PROJECT),api(RECORD),api(SIGNED),Response(b'two')]
        self.acquire_cf(code=5)
        self.assertFalse(list(self.shared.rglob('payload')))
        self.assertFalse(list(self.shared.rglob('*.json')))

    def test_denied_redirects(self):
        wrong = 'https://mirror.example/Scalar%20Legacy-1.0.1.jar?token=secret-value'
        self.wire.queue = [Response(status=302,Location=wrong)]
        self.assertEqual(1,self.acquire_cf(code=3)['calls'])
        self.wire.queue = [api(PROJECT),api(RECORD),api(wrong)]
        self.assertEqual(3,self.acquire_cf(code=3)['calls'])
        self.wire.queue = [api(PROJECT),api(RECORD),api(SIGNED),Response(status=307,Location=wrong)]
        self.assertEqual(4,self.acquire_cf(code=3)['calls'])
        self.assertNotIn(wrong,[url for url,_ in self.wire.calls])

    def test_initial_path_requires_exact_approval(self):
        for wrong in (SIGNED.replace('/67/890/', '/99/999/'),SIGNED.replace('edge.','other.')):
            self.wire.queue = [api(PROJECT),api(RECORD),api(wrong)]
            self.assertEqual(3,self.acquire_cf(code=3)['calls'])
            self.assertNotIn(wrong,[url for url,_ in self.wire.calls])
        scope = dict(ROUTE)
        del scope['download']
        self.prepare(self.arts,dict(sample=scope))
        self.secret.reset_mock()
        self.assertEqual(0,self.acquire_cf(code=3)['calls'])
        self.secret.assert_not_called()

    def test_approved_cdn_redirect_has_no_credentials(self):
        allowed = CDN.replace('edge.','mediafilez.')
        self.prepare(self.arts,dict(sample=dict(ROUTE,redirects=[allowed])))
        expired = allowed+'?Expires=1&value=secret-value'
        self.wire.queue = [api(PROJECT),api(RECORD),api(SIGNED),Response(status=302,Location=expired)]
        self.assertEqual(4,self.acquire_cf(code=2)['calls'])
        self.assertNotIn(expired,[url for url,_ in self.wire.calls])
        self.wire.queue = [api(PROJECT),api(RECORD),api(SIGNED),
                           Response(status=302,Location=allowed+'?value=secret-value'),Response(b'one')]
        self.assertEqual(5,self.acquire_cf()['calls'])

    def test_disabled_traps_and_invalid_grant(self):
        self.access.write_text(json.dumps(dict(self.scope,expires=1)))
        with patch('curseforge.local_key',side_effect=AssertionError) as key:
            self.run_acquire('--curseforge',code=3)
            key.assert_not_called()
        self.assertFalse(self.wire.calls)

    def test_errors_do_not_echo_keys(self):
        def fail():
            raise OSError('secret-value')
        self.wire.queue = [fail]
        self.acquire_cf(code=2)
        self.assertNotIn('synthetic-',self.output)
