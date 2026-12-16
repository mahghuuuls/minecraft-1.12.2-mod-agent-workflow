from copy import deepcopy
import hashlib
import json
import unittest

import test_plan
from test_plan import artifact, request, TOOL
from test_solver import candidate, graph, selection
from manager import plan
from model import fingerprint


def recipe(a):
    return dict(id='fixture', version='0.7.20-alpha', javaMajor=25, loader='cleanroom',
                required=[dict(id=a['id'],role='metadata',sha256=a['sha256'],action='locate')],
                generated=[dict(parent=a['id'],target='client/mods/embedded.jar',side='client',
                                sha256=artifact('embedded')['sha256'])])


class Preview(unittest.TestCase):
    setUp = test_plan.Plans.setUp
    invoke = test_plan.Plans.invoke

    def save(self, lock):
        file = self.base/'prior.json'
        file.write_bytes(json.dumps(lock,indent=2).encode())
        return ('--prior', str(file))

    def test_readonly_base(self):
        req = request(dict(artifact(),version='1'))
        first = self.invoke(req)['preview']
        args = self.save(first['proposal'])
        file = self.base/'prior.json'
        original = file.read_bytes()
        same = self.invoke(req,*args)['preview']
        self.assertEqual(hashlib.sha256(original).hexdigest(),same['baseDigest'])
        self.assertEqual([],same['changes'])
        (self.src/'a.jar').write_bytes(b'b')
        req['inputs'][0]['sha256'] = artifact('b')['sha256']
        blocked = self.invoke(req,*args,expected=4)['preview']
        self.assertFalse(blocked['complete'])
        changed = self.invoke(req,*args,'--update')['preview']
        self.assertEqual('a',changed['changes'][0]['id'])
        self.assertEqual('1',changed['changes'][0]['before']['version'])
        self.assertEqual(original,file.read_bytes())
        self.invoke(req,'--update',expected=4)
        self.invoke(dict(req,profile='different'),*args,'--update',expected=4)

    def test_graph_replay(self):
        req = selection(graph(candidate('a')))
        first = self.invoke(req)['preview']
        args = self.save(first['proposal'])
        req['graph']['client']['candidates'].append(candidate('b',mod='a',version='2'))
        (self.src/'b.jar').write_bytes(b'b')
        self.assertEqual([],self.invoke(req,*args)['preview']['changes'])
        recommended = self.invoke(req,*args,'--update')['preview']
        self.assertIn('b',recommended['proposal']['artifacts'])
        req['graph']['client']['candidates'].pop(0)
        self.invoke(req,*args,expected=4)

    def test_pack(self):
        p = self.base/'pack'
        p.mkdir()
        (p/'a.jar').write_bytes(b'a')
        req = dict(request(dict(artifact(),locations=['pack/a.jar'])),purpose='pack',pack='one')
        args = ('--root','pack='+str(p))
        prior = self.save(self.invoke(req,*args)['preview']['proposal'])
        req['inputs'][0]['sha256'] = artifact('b')['sha256']
        (p/'a.jar').write_bytes(b'b')
        self.invoke(req,*args,*prior,'--update',expected=4)

    def test_provided_only_roundtrip(self):
        req = selection(graph(roots=('core',),provided={'core':'1'}))
        lock = self.invoke(req)['preview']['proposal']
        self.assertEqual({},lock['artifacts'])
        self.assertEqual([],self.invoke(req,*self.save(lock))['preview']['changes'])

    def test_generated_identity(self):
        a = dict(artifact(),id='generated-0')
        req = dict(request(a),recipe=recipe(a))
        lock = self.invoke(req)['preview']['proposal']
        self.assertEqual([],self.invoke(req,*self.save(lock))['preview']['changes'])

    def test_generated_conflicts_preserve_inventory(self):
        req = dict(request(artifact(),artifact('b','client/mods/A.jar'),artifact('c','server/mods/c.jar')),
                   recipe=recipe(artifact()))
        result = self.invoke(req,expected=4)
        self.assertEqual([4,4,2,2],[e['code'] for e in result['findings']])
        self.assertEqual(2,result['estimates']['game']['unknownFiles'])
        req['recipe']['generated'][0]['target'] = 'client/mods/a.jar'
        result = self.invoke(req,expected=4)
        self.assertEqual([4,4,4,4,2,2],[e['code'] for e in result['findings']])

    def test_structural_failures(self):
        req = dict(request(),recipe=recipe(artifact()))
        lock = self.invoke(req)['preview']['proposal']
        self.invoke(req,*self.save(lock))
        for field,value in [('artifact','dangling'), ('side','server'),('target','server/mods/a.jar')]:
            bad = deepcopy(lock)
            bad['placements'][0][field] = value
            self.invoke(req,*self.save(bad),'--update',expected=4)
        for field,value in [('parent','dangling'),('side','server'),('target','client/mods/A.jar')]:
            bad = deepcopy(req)
            bad['recipe']['generated'][0][field] = value
            self.invoke(bad,expected=4)

    def test_root_remap_public_and_observed(self):
        a = dict(artifact(),visibility='public',version='1.0.1',via=['secret'])
        b = artifact('secret','server/mods/secret.jar')
        b['locations'] = []
        req = dict(request(a,b),profile='secret',observed={'a':'1.0.0'})
        other = self.base/'other'
        other.mkdir()
        (other/'a.jar').write_bytes(b'a')
        left,right = [plan(req,{'local':root})['preview'] for root in (self.src,other)]
        self.assertEqual(left,right)
        self.assertEqual(['secret'],left['nonShareable'])
        self.assertNotIn('1.0.0',json.dumps(left['proposal']))
        self.assertEqual('1.0.1',left['proposal']['artifacts']['a']['version'])
        self.assertEqual(['a'],list(left['publicSubset']['artifacts']))
        for token in ('secret',b['sha256'],'local/',str(self.base),'observed','authorization'):
            self.assertNotIn(token,json.dumps(left['publicSubset']))
        b['sha256'] = a['sha256']
        self.assertFalse(plan(req,{'local':other})['preview']['publicSubset']['artifacts'])

    def test_aliases_and_order(self):
        a = artifact()
        a['targets'].append('server/mods/alias.jar')
        req = request(a)
        lock = self.invoke(req)['preview']['proposal']
        self.assertEqual(1,len(lock['artifacts']))
        self.assertEqual(a['targets'],[p['target'] for p in lock['placements']])
        a['targets'].reverse()
        changed = self.invoke(req,*self.save(lock),expected=4)['preview']
        self.assertEqual('placements',changed['changes'][0]['section'])

    def test_cold(self):
        req = json.loads((TOOL/'examples/cold.json').read_text())
        result = self.invoke(req,expected=3)
        self.assertEqual([],result['inputs'])
        self.assertFalse(result['preview']['complete'])
        self.assertEqual(14,len(result['findings']))
        self.assertEqual(14,result['estimates']['unpricedRecipeInputs'])
        for key in ('installer','server-arguments','minecraft-metadata','lwjgl-metadata',
                    'client-library','server-library','scalar-legacy','manual','independent pin'):
            self.assertIn(key,self.summary)
        self.assertEqual(0,result['transferredBytes']+result['stagedBytes'])

    def test_same_client_wrong_metadata(self):
        client = artifact('a','minecraft/client.jar')
        meta = artifact('metadata','inputs/net.minecraft.json')
        (self.src/'metadata.jar').write_bytes(b'metadata')
        req = dict(request(client,meta),recipe=dict(recipe(meta),generated=[]))
        lock = self.invoke(req)['preview']['proposal']
        replacement = json.dumps(dict(client=client['sha256'],libraries=list(range(32)))).encode()
        (self.src/'metadata.jar').write_bytes(replacement)
        meta['sha256'] = hashlib.sha256(replacement).hexdigest()
        self.assertEqual(client['sha256'],lock['artifacts']['a']['sha256'])
        self.assertIn('recipe digest',self.invoke(req,expected=5)['findings'][0]['reason'])
        req['recipe']['required'][0]['sha256'] = meta['sha256']
        self.invoke(req,*self.save(lock),expected=4)
        self.assertNotEqual(fingerprint(req['recipe']),lock['recipeDigest'])
