import json
import unittest

import test_plan
from test_plan import artifact, request


def candidate(name, *edges, mod=None, version='1', side='client', **extra):
    return dict(file=artifact(name, f'{side}/mods/{name}.jar'), minecraft='1.12.2', loader='cleanroom',
                provides={mod or name: version}, requires=[dict(mod=e) if isinstance(e,str) else e
                                                        for e in edges], **extra)


def graph(*candidates, roots=('a',), **kwargs):
    return dict(roots=[dict(mod=r) for r in roots], candidates=list(candidates), **kwargs)


def selection(client, **kwargs):
    return dict(request(), inputs=[], graph=dict(client=client, **kwargs))


class Solver(unittest.TestCase):
    invoke = test_plan.Plans.invoke

    def setUp(self):
        test_plan.Plans.setUp(self)
        for name in ('b','c','old','new','server','alt','latest','lib','other'):
            (self.src/(name + '.jar')).write_text(name)

    def check(self,g,code=0):
        return self.invoke(selection(g),expected=code)

    def test_cleanroom_alpha_minimum(self):
        from solver import accepts,edge
        minimum = '[0.7.3-alpha,)'
        self.assertEqual(minimum,edge(dict(mod='cleanroom',range=minimum))['range'])
        for v in ('0.7.3-alpha','0.7.21-alpha'):
            self.assertTrue(accepts(v,minimum))
        for v in ('0.7.2-alpha','0.7.21','0.7.21-beta','0.8.1-alpha',None):
            self.assertFalse(accepts(v,minimum))
        for name,spec in [('other',minimum),('cleanroom','[0.7.3-beta,)')]:
            with self.assertRaises(ValueError):
                edge(dict(mod=name,range=spec))

    def test_numeric_build_bounds(self):
        from solver import accepts,edge
        # Quark: RotN Edition declares autoreglib@[1.3-32,). Expected results are Forge's ComparableVersion order.
        minimum = '[1.3-32,)'
        self.assertEqual(minimum,edge(dict(mod='autoreglib',range=minimum))['range'])
        for v in ('1.3-32','1.3.0-32','1.3-33','1.3.1','1.4','2'):
            self.assertTrue(accepts(v,minimum),v)
        for v in ('1.3','1.3-0','1.3-31','1.2.9','1.2-99','1.3-beta','1.3-32-1','1.3-',None):
            self.assertFalse(accepts(v,minimum),v)
        for v,spec,wanted in [('1.3-32','(1.3-32,)',False),('1.3-32','[1.3,1.3-32]',True),
                              ('1.3-32','[1.3,1.3-32)',False),('1.3-5','[1.3,1.4)',True)]:
            self.assertEqual(wanted,accepts(v,spec),(v,spec))
        for spec in ('[1.3-beta,)','[-32,)','[1.3-,)','[1.3-32-1,)','[1.3-1234567890,)'):
            with self.assertRaises(ValueError):
                edge(dict(mod='autoreglib',range=spec))
        need = dict(mod='lib',range=minimum)
        self.check(graph(candidate('a',need),candidate('lib',version='1.3-32')))
        self.check(graph(candidate('a',need),candidate('lib',version='1.3-31')),4)

    def test_dotted_build_bounds(self):
        from solver import accepts,edge
        minimum = '[1.12.2-1.7.4,)'
        need = dict(mod='lib', range=minimum, optional=True, order='after')
        self.assertEqual(minimum, edge(need)['range'])
        for v in ('1.12.2-1.7.4', '1.12.2-1.7.4.0', '1.12.2.0-1.7.4',
                  '1.12.2-1.10.0', '1.12.2-2', '1.12.2.1'):
            self.assertTrue(accepts(v, minimum), v)
        for v in ('1.12.2', '1.12.2-1.7.3', '1.12.2-1.7.4-beta', '1.12.2-1..8', None):
            self.assertFalse(accepts(v, minimum), v)
        self.assertFalse(accepts('1.12.2-1.7.4', '(1.12.2-1.7.4,)'))
        self.assertFalse(accepts('1.12.2-1.7.4', '[1.12.2-1.7,1.12.2-1.7.4)'))
        for bad in ('1..7', '.1', '1.', '1.7-alpha', '1.1234567890', '1.2.3.4.5.6.7.8.9'):
            with self.assertRaisesRegex(ValueError, 'range for lib'):
                edge(dict(need, range=f'[1.12.2-{bad},)'))
        a = candidate('a', need)
        self.check(graph(a))
        self.check(graph(candidate('a', dict(need, optional=False))), 2)
        for version, code in [('1.12.2-1.7.3', 4), ('1.12.2-1.7.4', 0), ('1.12.2-1.8', 0)]:
            result = self.check(graph(a, candidate('lib', version=version), roots=('a','lib')), code)
            if not code:
                self.assertEqual(['lib','a'], result['decisions']['client']['order'])

    def test_nested_multiple_missing(self):
        result = self.check(graph(candidate('a','b'),candidate('b','c'),roots=('a','x')),2)
        self.assertEqual([['client','a','a','b','b','c'],['client','x']],
                         [f['chain'] for f in result['findings']])

    def test_cycles(self):
        a,b = candidate('a','b'),candidate('b','a')
        self.check(graph(a,b))
        a['requires'][0]['order'] = b['requires'][0]['order'] = 'after'
        self.assertEqual('ordering cycle', self.check(graph(a,b),4)['findings'][0]['reason'])

    def test_conflicting_parents(self):
        g = graph(candidate('a',dict(mod='c',range='[1,2)')), candidate('b',dict(mod='c',range='[2,)')),
                  candidate('c'),roots=('a','b'))
        for names in [('a','b'),('a','z')]:
            g['roots'][1]['mod'] = names[1]
            g['candidates'][1]['provides'] = {names[1]:'1'}
            errors = self.check(g,4)['findings']
            self.assertEqual(set(names),{p['chain'][1] for p in errors})
        g['candidates'][1]['requires'][0]['range'] = '[1,2)'
        self.check(g)

    def test_duplicate_providers(self):
        self.check(graph(candidate('a',bundled={'x':'1'}),candidate('b',bundled={'x':'2'}),
                         roots=('a','b')),4)
        self.check(graph(candidate('a'),candidate('b',mod='a')),4)

    def test_missing_file_all_parents(self):
        g = graph(candidate('a','missing'),candidate('b','missing'),candidate('missing'), roots=('a','b'))
        errors = self.check(g,2)['findings']
        self.assertEqual(['a','b'],[f['chain'][1] for f in errors])

    def test_incomplete_inventory(self):
        r = self.check(graph(candidate('absent'),roots=('x','absent')),2)
        self.assertEqual({'absent','x'},{f['chain'][-1] for f in r['findings']})
        self.assertIn('absent',r['decisions']['client']['diagnosticOnly'])
        self.assertNotIn('selected',r['decisions']['client'])

    def test_identity(self):
        a = candidate('a','B',mod='A')
        self.check(graph(a,provided={'b':'1'},pins={'A':a['file']['sha256']}))
        self.check(graph(a,provided={'b':'1','B':'1'}),4)
        self.check(graph(a,candidate('b',bundled={'A':'1'})),4)
        a['file']['targets'].append('client/mods/b.jar')
        self.check(graph(a,provided={'b':'1'}),4)

    def test_jar_role(self):
        a = candidate('a')
        for classifier in ('dev','sources','unreviewed'):
            other = candidate('new',mod='a',version='2')
            other['file']['classifier'] = classifier
            self.assertIn('new',self.check(graph(a,other))['decisions']['client']['excluded'])
            self.check(graph(other),2)

    def test_candidates(self):
        old = candidate('old', mod='a',version='1.9')
        new = candidate('new', mod='a',version='1.10')
        latest = candidate('latest','missing',mod='a',version='1.11')
        wrong = dict(candidate('b',mod='a',version='2'),loader='forge')
        stale = dict(candidate('c',mod='a',version='2'),minecraft='unsupported')
        for options in ([old,latest,new,wrong,stale],[new,old,stale,wrong,latest]):
            answer = self.check(graph(*options))['decisions']['client']
            self.assertEqual(['new'],answer['order'])
            self.assertEqual({'old','latest','b','c'},set(answer['excluded']))
            self.check(graph(*options,limit=1),4)

    def test_provisional_ambiguity(self):
        choices = [candidate('a'),candidate('alt',mod='a'),candidate('b',mod='a',version='2')]
        newest = candidate('new',dict(mod='a',range='[1]'),mod='z',version='2')
        older = candidate('old',dict(mod='a',range='[2]'),mod='z')
        r = self.check(graph(*choices,newest,older,roots=('a','z')))
        self.assertEqual(['b','old'],r['decisions']['client']['order'])

    def test_intra_file_order(self):
        # Two mods of one file, one ordered after the other, as CraftTweaker's ctgui after crafttweaker.
        for order in ('after','before'):
            a = candidate('a',dict(mod='b',order=order),bundled={'b':'1'})
            self.assertEqual(['a'],self.check(graph(a))['decisions']['client']['order'])
        wrong = candidate('a',dict(mod='b',order='after',range='[2]'),bundled={'b':'1'})
        self.assertIn('cannot jointly verify',self.check(graph(wrong),4)['findings'][0]['reason'])

    def test_pack_and_alpha(self):
        old,new = candidate('old',mod='a'),candidate('new',mod='a',version='2')
        g = graph(old,new,pins={'a':old['file']['sha256']})
        old['file']['locations'] = ['pack/old.jar']
        pack = self.base/'pack'
        pack.mkdir()
        (pack/'old.jar').write_text('old')
        req = dict(selection(g),purpose='pack',pack='exact')
        args = ('--root','pack='+str(pack))
        self.assertEqual(['old'],self.invoke(req,*args)['decisions']['client']['order'])
        g['candidates'].remove(old)
        self.invoke(req,*args,expected=4)
        alpha = candidate('a',version='0.7-alpha',stable=False)
        self.check(graph(alpha),4)
        self.check(graph(alpha,pins={'a':alpha['file']['sha256']}))

    def test_bundled_provided(self):
        a = candidate('a','b',dict(mod='core',range='[1,)'),bundled={'b':'1'})
        self.check(graph(a,provided={'core':None}),4)
        self.check(graph(a,provided={'core':'1.2'}))
        self.check(graph(a,provided={'core':'1.2'},pins={'b':'0'*64}),4)
        a['requires'][1]['range'] = 'arbitrary'
        self.check(graph(a,provided={'core':'1.2'}),4)

    def test_inspection(self):
        def dep(name,kind,spec=''):
            return dict(instruction=kind, modId=name, range=spec, known=True,required=kind.startswith('required'))
        # Same effective declarations as the fixturemod test in mod-jar.
        deps = [dep('libmod','required-after','[2.0,)'),dep('jei','after'),dep('otherlib','required-before')]
        mod = dict(modId='fixturemod',version='1.2.3',dependencies=deps,**{'class':'Example'})
        file = self.base/'info.json'
        row = dict(classesScanned=True,sha256=artifact()['sha256'].upper(),mods=[mod])
        a = dict(candidate('a'),inspect=True,provides={})
        g = graph(a,candidate('lib',mod='libmod',version='2'),candidate('other',mod='otherlib'),
                  candidate('alt',mod='jei'), roots=('fixturemod',))
        args = ('--inspection',str(file))
        self.check(g,4)
        file.write_text(json.dumps([row]))
        result = self.invoke(selection(g),*args)
        self.assertEqual(['lib','a','other'],result['decisions']['client']['order'])
        deps.append(dep('special','required-client'))
        row2 = dict(row,sha256=artifact('server')['sha256'])
        file.write_text(json.dumps([row,row2]))
        server = graph(dict(a,file=artifact('server','server/mods/s.jar')),roots=('fixturemod',),
                       provided={'libmod':'2.5','otherlib':None})
        result = self.invoke(selection(g,server=server),*args,expected=2)
        self.assertEqual(['server'],result['decisions']['server']['order'])
        self.assertEqual('special',result['findings'][0]['chain'][-1])
        row['mods'] = [mod,mod]
        file.write_text(json.dumps([row]))
        self.invoke(selection(g),*args,expected=4)
        row['mods'] = []
        file.write_text(json.dumps([row]))
        self.invoke(selection(g),*args,expected=4)
        a['provides'] = {'core':None}
        self.invoke(selection(graph(a,roots=('core',))),*args)
