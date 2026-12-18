"""Pure classification controls. Synthetic records cannot establish live game behavior."""
from copy import deepcopy
from types import SimpleNamespace

from test_store import Fixture
from managed_session import outcome, discovery, validate


class Verdict(Fixture):
    def setUp(self):
        super().setUp()
        self.control = dict(plan=dict(steps=[dict(channel='client-inbox'),dict(text='run check')]),
                            criteria=dict(health=dict(step=1,assertion=0,predicate='player.health',expected='20')))
        self.proof = dict(outcome='pass',predicate='player.health',expected='20',observed='20')
        self.data = dict(failed='0',requestId='proof',bundle='check',channel='inbox',tolerated='0',
                         stoppedEarly='false',failures=[],assertions=[self.proof])
        self.events = [dict(event='launched',label='000-client',side='client'),
                       dict(event='step',index=0),
                       dict(event='request',side='client',text='open Trial',answer=dict(id='open',outcome='done')),
                       dict(event='step',index=1),
                       dict(event='request',side='client',text='run check',answer=dict(id='proof',outcome='done')),
                       dict(event='bundle-result',side='client',result=self.data),
                       dict(event='expected-exit',side='client',exitCode=0)]

    def verdict(self,events=None,*,simulated=False,status='passed',observed='matched'):
        return outcome(events or self.events,self.control,dict(status=status),simulated,observed)

    def refusal_case(self):
        step = dict(action='request',side='client',text='run check',expect='failed',reason='bundleFailed')
        self.control['plan']['steps'] = [dict(action='start',side='client',channel='client-inbox'),step]
        self.control['criteria'] = dict(denial=dict(step=1,refusal=dict(command='example award',detail='Disabled.')))
        validate(self.control)
        counts = dict(bundle='check',hash='a'*64,executed=1,failed=1,total=1,
                      tolerated=0,toleratedBuiltIn=0,toleratedDeclared=0,stoppedEarly=True)
        self.events[4]['answer'].update(counts,request='run check',verb='run',outcome='failed',
                                        reason='bundleFailed',firstFailure='Disabled.')
        failure = dict(side='SERVER',index='0',command='example award',detail='Disabled.',
                       message='Bundle command failed',bundle='check',hash='a'*64)
        self.data.update({k:str(v).lower() for k,v in counts.items()})
        self.data.update(assertions=[],failures=[failure],toleratedSteps=[])

    def test_exact_refusal_only(self):
        self.refusal_case()
        self.assertEqual(['denial'],self.verdict()['verifiedCriteria'])
        for location,changes in (
            ('answer',dict(outcome='done',reason='other',request='run other',firstFailure='Disabled!',
                           id='wrong',hash='b'*64,total=2,failed=True,tolerated=1)),
            ('result',dict(requestId='stale',channel='console',hash='b'*64,bundle='other',total='2',failed='0',
                           executed='2',stoppedEarly='false',toleratedDeclared='1',toleratedSteps=[{}],
                           assertions=[self.proof],failures=self.data['failures']*2)),
            ('failure',dict(side='CLIENT',message='Assertion failed',index='1',detail='Other',
                            command='example revoke',hash='b'*64,bundle='other'))):
            for key,value in changes.items():
                with self.subTest(location=location,key=key):
                    events = deepcopy(self.events)
                    row = {'answer':events[4]['answer'],'result':events[5]['result'],
                           'failure':events[5]['result']['failures'][0]}[location]
                    row[key] = value
                    summary = self.verdict(events)
                    self.assertTrue(summary['assertionFailed'])
                    self.assertFalse(summary['verifiedCriteria'])
        for changes in (dict(simulated=True),dict(observed='unknown'),dict(status='failed')):
            self.assertFalse(self.verdict(**changes)['verifiedCriteria'])
        for events in (self.events[:4]+self.events[5:],self.events[:5]+self.events[6:],
                       self.events[:6]+self.events[5:],self.events[:2]+self.events[3:]):
            self.assertFalse(self.verdict(events)['verifiedCriteria'])
        self.control['criteria'] = {}
        self.assertTrue(self.verdict()['assertionFailed'])

    def test_refusal_control_requires_dedicated_step(self):
        self.refusal_case()
        for change in (dict(expect='done'),dict(reason='busy'),dict(channel='client-inbox'),dict(text='status')):
            ctl = deepcopy(self.control)
            ctl['plan']['steps'][1].update(change)
            with self.assertRaises(ValueError):
                validate(ctl)
        for change in (dict(assertion=0),dict(refusal={}),dict(refusal=dict(command='x',detail=' '))):
            ctl = deepcopy(self.control)
            ctl['criteria']['denial'].update(change)
            with self.assertRaises(ValueError):
                validate(ctl)

    def test_specific_assertion(self):
        self.assertEqual(['health'],self.verdict()['verifiedCriteria'])
        for changes in (dict(tolerated='1',passed=1),dict(assertions=[],passed=1),
                        dict(assertions=[dict(self.proof,outcome='fail')]),
                        dict(assertions=[dict(self.proof,predicate='player.food')]),
                        dict(failed='1'),dict(requestId='stale'),dict(stoppedEarly='true')):
            with self.subTest(change=changes):
                events = deepcopy(self.events)
                events[5]['result'].update(changes)
                self.assertEqual([],self.verdict(events)['verifiedCriteria'])
        for changes in (dict(simulated=True),dict(status='failed'),dict(observed='unknown'),dict(observed='mismatch')):
            self.assertFalse(self.verdict(**changes)['verifiedCriteria'])
        menu = deepcopy(self.events)
        menu[2]['text'] = 'screen'
        self.assertFalse(self.verdict(menu)['verifiedCriteria'])
        self.assertFalse(self.verdict(self.events[:-1])['verifiedCriteria'])

    def test_interrupted_child_not_credited_for_next_exit(self):
        events = [dict(event='launched',label='earlier-client',side='client'),
                  dict(event='intentional-interruption',side='client',exitCode=1)]+self.events
        result = self.verdict(events)
        self.assertTrue(result['interrupted'])
        self.assertFalse(result['shutdown'] or result['verifiedCriteria'])
        events[1] = dict(event='expected-exit',side='client',exitCode=17)
        self.assertFalse(self.verdict(events)['shutdown'])
        events[1]['exitCode'] = 0
        self.assertTrue(self.verdict(events)['shutdown'])

    def test_observed_providers(self):
        folder = self.root/'000-client'
        folder.mkdir()
        logged = folder/'console.log'
        inspection = dict(client=dict(provided=dict(forge='14.23.5.2864'),mods={'a.jar':dict(provides=dict(a='1'))}))
        for line,expected in [('no handshake','unknown'),('1 mods : a@1','mismatch'),
                              ('2 mods : a@1,forge@14.23.5.2864','matched'),
                              ('2 mods : a@1,forge@14.23.5.2847','mismatch'),
                              ('2 mods : a@2,forge@14.23.5.2864','mismatch'),('2 mods : a@1','unknown')]:
            logged.write_text('Client attempting to join with '+line)
            self.assertEqual(expected,discovery(self.root,dict(inspection=inspection),self.events)[1])

    def test_paired_server_discovery_requires_one_bound_connection(self):
        receipt = dict(inspection=dict(client=dict(provided=dict(lib='2'),mods={})))
        session = SimpleNamespace(player='Tester',player_uuid='test-uuid')
        events = [dict(event='server-configured',port=4545,bind='127.0.0.1'),
                  dict(event='launched',label='000-server',side='server'),
                  dict(event='local-pairing'),
                  dict(event='launched',label='002-client',side='client'),
                  dict(event='request',side='client',text='connect 127.0.0.1:4545',answer=dict(outcome='done'))]
        server = self.root/'000-server/console.log'
        client = self.root/'002-client/console.log'
        for log in (server,client):
            log.parent.mkdir()
        def status(records=events):
            return discovery(self.root,receipt,records,session)[1]
        text = ('[FML]: Client attempting to join with 1 mods : lib@2\n'
                'INFO Tester[/127.0.0.1:8888] logged in with entity id 0\n'
                '[DevToolkit][CLIENT_HELLO] side=SERVER player=Tester playerUuid=test-uuid connection=1 clientVersion=1.13.0\n')
        server.write_text(text)
        self.assertEqual('unknown',status())
        client.write_text('Connecting to 127.0.0.1, 4545\n')
        self.assertEqual('matched',status())
        self.assertEqual('unknown',status(events+events[3:4]))
        self.assertEqual('unknown',status(events[:2]+events[3:]))
        self.assertEqual('unknown',status(events+[events[-1]]))
        for change,expected in [(text*2,'unknown'),(text.replace('lib@2','lib@1'),'mismatch'),
                                (text.replace('test-uuid','wrong'),'unknown'),
                                (text.replace('Tester[','Someone['),'unknown')]:
            server.write_text(change)
            self.assertEqual(expected,status())
        server.write_text(text)
        client.write_text('Connecting to 127.0.0.1, 4546\n')
        self.assertEqual('unknown',status())

    def test_every_client_needs_its_own_handshake(self):
        receipt = dict(inspection=dict(client=dict(provided=dict(lib='2'),mods={})))
        events = [dict(event='launched',label=label,side='client') for label in ('000-client','005-client')]
        line = 'Client attempting to join with 1 mods : lib@2'
        for launch in events:
            (self.root/launch['label']).mkdir()
        (self.root/'000-client/console.log').write_text(line)
        second = self.root/'005-client/console.log'
        for text,status in [(None,'unknown'),('menu only','unknown'),(line,'matched'),(line+'0','mismatch')]:
            if text:
                second.write_text(text)
            observed,actual = discovery(self.root,receipt,events)
            self.assertEqual(status,actual)
            self.assertEqual({'000-client','005-client'},set(observed))
            self.assertEqual(status=='matched',bool(self.verdict(observed=actual)['verifiedCriteria']))
