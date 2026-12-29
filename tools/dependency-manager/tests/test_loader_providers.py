"""Synthetic inspection records using the reviewed loader identities, without loading JARs."""
import unittest
from unittest.mock import patch
from pathlib import Path

import test_plan  # adds the isolated tool directory to sys.path
import stage_checks as checks
from model import Invalid


class LoaderProviders(unittest.TestCase):
    def setUp(self):
        self.version = '0.7.21-alpha'
        self.entry = checks.read(checks.TOOLS/'mod-jar/cleanroom-providers.json')[self.version]
        self.target = checks.read(test_plan.TOOL/'recipes.json')['cleanroom']['loaderTarget']
        self.lock = dict(loader='cleanroom', recipe=dict(version=self.version), graph={}, placements=[])
        self.expected = {self.target:self.entry['sha256']}
        self.rows = []
        self.controls = dict(provided={'client':{}, 'server':{}}, mods={})

    def add(self, name, digest, deps=()):
        path = 'client/mods/'+name+'.jar'
        self.lock['placements'].append(dict(target=path, artifact=name))
        self.expected[path] = digest
        self.controls['mods'][path] = {name:'1'}
        mod = {'class':'Fixture', 'modId':name, 'version':'1', 'dependencies':list(deps)}
        self.rows.append(dict(file=name+'.jar', sha256=digest, classesScanned=True, mods=[mod]))

    def inspect(self):
        with patch.object(checks,'inspect_folder',return_value=self.rows):
            return checks.inspect_side(Path('.'),'client',self.lock,self.expected,self.controls)['provided']

    def test_consumer_then_duplicate(self):
        self.assertNotIn('fermiumbooter',self.inspect())
        self.add('consumer',self.entry['conditional']['fermiumbooter']['consumers'][0])
        self.assertEqual(self.inspect()['fermiumbooter'],'1.7.0')
        self.add('fermiumbooter','a'*64)
        with self.assertRaisesRegex(Invalid,'unresolved staged'):
            self.inspect()

    def test_side_and_version(self):
        dep = dict(known=True, required=True, modId='fermiumbooter',
                   instruction='required-after-server', range='[1.7.3,)')
        self.add('consumer','b'*64,[dep])
        self.assertNotIn('fermiumbooter',self.inspect())
        dep['instruction'] = 'required-after'
        with self.assertRaisesRegex(Invalid,'unresolved staged'):
            self.inspect()
        dep['range'] = '[1.7.0,)'
        self.assertEqual(self.inspect()['fermiumbooter'],'1.7.0')

    def test_no_cross_loader_or_digest_inference(self):
        self.assertEqual(self.inspect()['mixinbooter'],'12.6')
        self.controls['provided']['client']['mixinbooter'] = '13'
        with self.assertRaisesRegex(Invalid,'conflicting built-in'):
            self.inspect()
        self.controls['provided']['client'].clear()
        self.expected[self.target] = '0'*64
        self.assertNotIn('mixinbooter',self.inspect())
        self.lock['loader'] = 'forge'
        self.assertNotIn('mixinbooter',self.inspect())
