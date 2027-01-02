import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
import disk_budget as disk

GB = disk.GB


class DiskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.runtime = self.root / 'runtime' / 'one'
        self.drive = disk.volume(self.root)
        env = patch.dict(os.environ, {disk.ROOT: str(self.root / 'registry'), disk.SLOT: 'main'})
        env.start()
        self.addCleanup(env.stop)

    def budget(self, action, name='one'):
        path = self.runtime.with_name(name)
        return disk.Budget(action, [(path, GB)], runtime=path)

    def test_thresholds_and_remaining_growth(self):
        self.assertEqual([disk.level(1000*GB, x*GB) for x in (160, 150, 100, 50)],
                         ['normal', 'conserve', 'restricted', 'critical'])
        self.assertEqual(disk.level(100*GB, 19*GB), 'critical')
        with patch.object(disk.shutil, 'disk_usage', return_value=(100*GB, 0, 22*GB)):
            with self.budget('staging') as first:
                with self.assertRaisesRegex(ValueError, 'critical'):
                    with self.budget('prepare'):
                        self.fail()
                first.progress(GB)
                with self.budget('prepare'):
                    pass
        with disk.registry() as state:
            self.assertFalse(state['active'])

    def test_multivolume_rejects_whole_request(self):
        with patch.object(disk, 'volume', side_effect=lambda p: str(p)), patch.object(
                disk.shutil, 'disk_usage', side_effect=lambda p: (500*GB, 0, (100 if p=='a' else 26)*GB)):
            with self.assertRaisesRegex(ValueError, 'critical'):
                with disk.Budget('external', [('a', GB), ('b', GB)]):
                    self.fail()
        with disk.registry() as state:
            self.assertFalse(state['active'])

    def test_other_process_crash_and_cleanup(self):
        program = """import sys
sys.path.insert(0,sys.argv[1])
import disk_budget as d
with d.Budget('external', [(sys.argv[2], 1000000000)]):
 print('held', flush=True)
 input()
"""
        proc = subprocess.Popen([sys.executable, '-I', '-B', '-c', program, str(TOOL), str(self.root)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual('held', proc.stdout.readline().strip())
            with disk.registry() as state:
                self.assertEqual(1, len(state['active']))
            with patch.object(disk.shutil, 'disk_usage', return_value=(100*GB, 0, 22*GB)):
                with self.assertRaisesRegex(ValueError, 'critical'):
                    with self.budget('prepare'):
                        self.fail()
        finally:
            proc.kill()
            proc.communicate(timeout=10)
        with disk.registry() as state:
            self.assertFalse(state['active'])

    def test_slot_reuse_and_cleanup(self):
        with patch.object(disk.shutil, 'disk_usage', return_value=(500*GB, 0, 100*GB)):
            with self.budget('prepare'):
                self.runtime.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, 'slot full'):
                with self.budget('prepare', 'two'):
                    self.fail()
            with self.budget('session') as running:
                running.started_session()
                with self.budget('prepare', 'two'):
                    self.runtime.with_name('two').mkdir()
                with self.assertRaisesRegex(ValueError, 'already running'):
                    with self.budget('session', 'two'):
                        self.fail()
                with self.assertRaisesRegex(ValueError, 'slot full'):
                    with self.budget('prepare', 'three'):
                        self.fail()
            disk.forget(self.runtime.with_name('two'))
            with self.budget('prepare', 'three'):
                pass

    def test_pressure_blocks_prefetch_and_parallel_preparation(self):
        with patch.object(disk.shutil, 'disk_usage', return_value=(500*GB, 0, 49*GB)):
            with self.budget('session'):
                with self.assertRaisesRegex(ValueError, 'conservation'):
                    with self.budget('prepare', 'two'):
                        self.fail()
            with self.budget('prepare'):
                with self.assertRaisesRegex(ValueError, 'serialize'):
                    with self.budget('prepare', 'two'):
                        self.fail()

    def test_metrics_and_failure(self):
        target = self.root / 'fixture'
        with self.assertRaisesRegex(ValueError, 'failed fixture'):
            with disk.Budget('external', [(target, GB)], watch=target):
                target.mkdir()
                (target / 'data').write_bytes(b'a' * 15000)
                raise ValueError('failed fixture')
        row = json.loads((disk.store() / 'metrics.jsonl').read_text())
        self.assertFalse(row['success'])
        self.assertEqual(15000, row['endBytes'])
        self.assertGreaterEqual(row['peakAllocated'], 15000)
        self.assertGreater(row['minimumFree'][self.drive], 0)

    def test_campaign_wrapper_and_summary(self):
        tool = [sys.executable, '-B', '-I', str(TOOL / 'disk_budget.py')]
        target = self.root / 'campaign'
        target.mkdir()
        script = "from pathlib import Path; import os; Path('result').write_text(os.environ['MINECRAFT_MOD_AGENT_CAMPAIGN'])"
        subprocess.run(tool + ['run', '--need', str(target), '0', '--watch', str(target),
                               '--label', 'campaign', '--campaign', 'campaign-a', '--',
                               sys.executable, '-I', '-c', script], cwd=target, check=True)
        self.assertEqual('campaign-a', (target / 'result').read_text())
        def report(name):
            return json.loads(subprocess.check_output(tool + ['report', '--summary', '--campaign', name]))
        self.assertFalse(report('other')['actions'])
        result = report('campaign-a')
        self.assertEqual(1, result['actions']['campaign']['count'])
        self.assertEqual(0, result['campaignSamples'][0]['startBytes'])
        self.assertEqual(10, result['campaignSamples'][0]['endBytes'])
        self.assertFalse(result['sampleErrors'])

    def test_combined_totals_do_not_double_count(self):
        def row(action, **kw):
            return dict(action=action, seconds=1, success=True, **kw)
        result = disk.summarize([row('staging', inputBytes=12), row('prepare', inputBytes=12),
                                 row('session', reuse=True, readySeconds=0.25),
                                 row('retire', bytes=20), row('external', label='capture')])
        self.assertEqual(12, result['preparedBytes'])
        self.assertEqual(20, result['retiredBytes'])
        self.assertEqual(1, result['reusedSessions'])
        self.assertEqual([0.25], result['firstReadySeconds'])
        self.assertFalse(result['campaignSamples'])

    def test_failed_managed_parent_releases_queue(self):
        with self.assertRaisesRegex(ValueError, 'inspection failed'):
            with self.budget('staging'):
                with self.budget('prepare'):
                    self.runtime.mkdir(parents=True)
                raise ValueError('inspection failed')
        with self.budget('prepare', 'other'):
            pass
        self.assertTrue(self.runtime.exists())

    def test_store_releases_its_claim_on_the_correct_drive(self):
        with patch.object(disk, 'volume', side_effect=lambda p: 'store' if p == 'views' else 'game'), patch.object(
                disk.shutil, 'disk_usage', return_value=(500*GB, 0, 100*GB)):
            with disk.Budget('staging', [('views', GB + 16)], runtime=self.runtime) as stage:
                stage.progress(GB, 'views')
                with self.budget('prepare'):
                    with disk.registry() as state:
                        rows = list(state['active'].values())
                        self.assertEqual({'store': 16}, rows[0]['remaining'])
                        self.assertEqual({'game': GB}, rows[1]['remaining'])
