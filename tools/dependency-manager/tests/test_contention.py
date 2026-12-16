import json
from pathlib import Path
import subprocess
import sys
import time

from test_store import Fixture, pin, selection, snapshot


class Contention(Fixture):
    def child(self,label,mode='import',policy='policy.json',location='local/sample.jar',project='a'):
        child = Path(__file__).with_name('storage_child.py')
        proc = subprocess.Popen([sys.executable,'-I','-B',str(child),label,mode,policy,location,project],
                                cwd=self.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        def stop():
            if proc.poll() is None:
                proc.kill()
            proc.communicate(timeout=10)
        self.addCleanup(stop)
        self.await_file(label+'.ready',proc)
        self.log(label,'ready',proc.pid)
        return proc

    def log(self,*args):
        print('T4',round(time.monotonic(),3),*args,file=sys.stderr,flush=True)

    def await_file(self,name,proc):
        deadline = time.monotonic()+12
        while not (self.root/name).exists():
            if proc.poll() is not None:
                self.fail(str(proc.communicate()))
            self.assertLess(time.monotonic(),deadline,name)
            time.sleep(0.01)

    def start(self,*labels):
        for label in labels:
            (self.root/(label+'.go')).touch()
        self.log('start',*labels)

    def result(self,proc):
        out,err = proc.communicate(timeout=12)
        self.assertEqual(0,proc.returncode,err)
        result = json.loads(out)
        self.log(proc.pid,result)
        return result

    def paused(self):
        first = self.child('one','partial')
        self.start('one')
        self.await_file('one.paused',first)
        partial, = self.shared.rglob('.incoming-*')
        self.assertEqual(1,partial.stat().st_size)
        self.assertFalse(list(self.shared.rglob('payload')))
        self.cli('plan',code=2)
        self.log('paused',first.pid,'1 unpublished byte, no reader hit')
        return first

    def test_two_projects_one_payload(self):
        first = self.paused()
        second = self.child('two',project='b')
        self.start('two')
        self.await_file('two.contended',second)
        self.log('confirmed contention',second.pid)
        (self.root/'one.release').touch()
        results = [self.result(proc) for proc in (first,second)]
        self.assertEqual([False,True],[r['cacheHit'] for r in results])
        self.assertEqual(3,sum(r['retainedBytes'] for r in results))
        self.assertEqual(1,len(list(self.shared.rglob('payload'))))
        self.assertEqual(1,len(list(self.shared.rglob('*.json'))))
        report = self.cli('plan',project=self.b)
        self.assertEqual(3,report['cache']['reusedBytes'])
        self.assertEqual([0,0,0],[report[k] for k in ('transferredBytes','viewBytes','stagedBytes')])

    def test_identical_payload_distinct_sources(self):
        first = self.paused()
        policy = dict(schema=1,artifacts=dict(sample=pin(source='fixture.other')))
        (self.root/'other.json').write_text(json.dumps(policy))
        second = self.child('two',policy='other.json',project='b')
        self.start('two')
        self.await_file('two.contended',second)
        self.log('object contention across sources',second.pid)
        (self.root/'one.release').touch()
        self.assertFalse(self.result(first)['cacheHit'])
        self.assertTrue(self.result(second)['cacheHit'])
        self.assertEqual(1,len(list(self.shared.rglob('payload'))))
        self.assertEqual(2,len(list(self.shared.rglob('*.json'))))

    def test_changed_bytes_for_same_source(self):
        first = self.paused()
        (self.src/'other.jar').write_bytes(b'two')
        policy = dict(schema=1,artifacts=dict(sample=pin(b'two')))
        (self.root/'other.json').write_text(json.dumps(policy))
        second = self.child('two','import','other.json','local/other.jar','b')
        self.start('two')
        self.await_file('two.contended',second)
        self.log('source contention across digests',second.pid)
        (self.root/'one.release').touch()
        self.assertFalse(self.result(first)['cacheHit'])
        self.assertTrue(self.result(second)['conflict'])
        self.assertEqual([b'one'],[p.read_bytes() for p in self.shared.rglob('payload')])
        self.assertEqual(1,len(list(self.shared.rglob('*.json'))))
        self.cli('plan')

    def test_timeout_kill_and_retry(self):
        first = self.paused()
        start = time.monotonic()
        self.cli('import',code=6,project=self.b)
        elapsed = time.monotonic()-start
        self.assertTrue(1.8 <= elapsed < 8,elapsed)
        self.assertIsNone(first.poll())
        self.log('live lock timeout',round(elapsed,2))
        first.kill()
        first.communicate(timeout=10)
        self.assertNotEqual(0,first.returncode)
        self.cli('plan',code=2)
        self.assertFalse(list(self.shared.rglob('payload')))
        self.assertFalse(list(self.shared.rglob('*.json')))
        before = list(self.shared.rglob('.incoming-*'))
        self.assertEqual(1,len(before))
        self.log('stopped owned child',first.pid,'orphan scratch only')
        self.cli('import',project=self.b)
        self.cli('plan')
        self.assertEqual(before,list(self.shared.rglob('.incoming-*')))
        self.log('retry verified, stale filename harmless')

    def test_different_payloads(self):
        (self.src/'second.jar').write_bytes(b'two')
        policy = dict(schema=1,artifacts=dict(sample=pin(b'two','fixture.file-2')))
        (self.root/'second.json').write_text(json.dumps(policy))
        first = self.child('one')
        second = self.child('two','import','second.json','local/second.jar','b')
        self.start('one','two')
        self.assertFalse(self.result(first)['cacheHit'])
        self.assertFalse(self.result(second)['cacheHit'])
        self.assertEqual({b'one',b'two'},{p.read_bytes() for p in self.shared.rglob('payload')})

    def test_profile_compare_and_swap(self):
        self.cli('import')
        base = self.commit()
        self.log('initial revision',base)
        for key in ('left','right'):
            req = selection(self.art,'client/mods/'+key+'.jar')
            (self.root/(key+'.json')).write_text(json.dumps(req))
        original = snapshot(self.shared)
        first = self.child('one','activate',location='left.json')
        second = self.child('two','activate',location='right.json')
        self.start('one','two')
        results = [self.result(p) for p in (first,second)]
        self.assertEqual([base,base],[row['base'] for row in results])
        self.assertEqual(1,sum(bool(r.get('stale')) for r in results))
        winner, = [r['revision'] for r in results if 'revision' in r]
        self.assertNotEqual(base,winner)
        self.assertEqual(winner,self.store.current('default')[1])
        self.assertEqual(base,self.store.revision('default',base)[1])
        self.assertEqual(original,snapshot(self.shared))
        self.log('retained old revision, active winner',winner)
