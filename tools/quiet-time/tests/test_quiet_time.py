import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1] / 'quiet_time.py'
HOST_RUN = TOOL.parents[1] / 'host-run' / 'host-run.ps1'
RUNTIME = TOOL.parents[1] / 'cleanroom-runtime' / 'runtime.py'
sys.path.insert(0, str(TOOL.parent))
import quiet_time  # noqa: E402

# Writes "<name> <start> <end>" into <name>.time after the given seconds, so a test can compare the times of two processes.
WORK = 'import sys,time; a=time.time(); time.sleep(float(sys.argv[2])); open(sys.argv[3]+"/"+sys.argv[1]+".time","w").write("%s %f %f\\n"%(sys.argv[1],a,time.time()))'
JOB = 'import sys; sys.path.insert(0,sys.argv.pop(1)); import quiet_time as q; q.POLL=0.05\nwith q.job("test job"): exec(%r)' % WORK
FAST = 'import sys; sys.path.insert(0,sys.argv.pop(1)); import quiet_time as q; q.POLL=0.05; sys.exit(q.main())'


class QuietTimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='quiet time test-', ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.store = self.dir / 'store'
        (self.store / 'jobs').mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if k != quiet_time.INSIDE}
        self.env.update({quiet_time.ROOT: str(self.store), 'MINECRAFT_MOD_AGENT_HOST_RUN_ROOT': str(self.dir / 'runs')})
        self.children = []
        self.addCleanup(self.stop)

    def stop(self):
        for child in self.children:
            if child.poll() is None:
                child.kill()
            child.communicate()

    def start(self, *command, **env):
        child = subprocess.Popen([str(c) for c in command], env=dict(self.env, **env), cwd=self.dir, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.children.append(child)
        return child

    def work(self, name, seconds):
        return [sys.executable, '-c', WORK, name, seconds, self.dir]

    def job(self, name, seconds, **env):
        return self.start(sys.executable, '-c', JOB, TOOL.parent, name, seconds, self.dir, **env)

    def quiet(self, name, seconds, minutes=1, wait=1, **env):
        return self.start(sys.executable, '-c', FAST, TOOL.parent, 'run', '--reason', 'test ' + name, '--minutes', minutes,
                          '--wait-minutes', wait, '--max-load', 100, '--', *self.work(name, seconds), **env)

    def host_run(self, name, seconds, *options, **env):
        batch = self.dir / (name + '.cmd')
        batch.write_text('@"%s" "%s" %s %s "%s"\n' % (sys.executable, self.dir / 'work.py', name, seconds, self.dir))
        (self.dir / 'work.py').write_text(WORK)
        return self.start('powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', HOST_RUN, 'run',
                          '-WorkingDirectory', self.dir, '-Command', batch.name, '-Label', name, *options, **env)

    def powershell(self, script):
        """Run a script that has the functions of host-run.ps1, without the part that runs a command."""
        load = """
$ErrorActionPreference = 'Stop'
$ast = [Management.Automation.Language.Parser]::ParseFile('%s', [ref]$null, [ref]$null)
foreach ($s in $ast.EndBlock.Statements) {
    if ($s -is [Management.Automation.Language.FunctionDefinitionAst]) { . ([scriptblock]::Create($s.Extent.Text)) }
}
$Checkout = '%s'; $Root = '%s'
""" % (HOST_RUN, quiet_time.CHECKOUT, self.store)
        file = self.dir / 'functions.ps1'
        file.write_text(load + script, encoding='utf-8')
        return self.done(self.start('powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', file))

    def plan(self):
        (self.dir / 'plan.json').write_text('{"steps": [{"action": "start", "side": "server"}]}')
        return self.dir / 'plan.json'

    def until(self, test, seconds=20):
        end = time.time() + seconds
        while time.time() < end:
            if test():
                return
            time.sleep(0.02)
        self.fail('waited too long')

    def entry(self, **values):
        return dict(quiet_time.me(reason='x', started=True, until=time.time() + 999, latest=time.time() + 999, what='x', since=0), **values)

    def running(self):
        self.until(lambda: any(quiet_time.read(p) for p in (self.store / 'jobs').glob('*.json')))

    def requested(self):
        self.until(lambda: quiet_time.request(self.store))

    def alone(self):
        self.until(lambda: (quiet_time.request(self.store) or {}).get('started'))

    def done(self, child, code=0):
        out = child.communicate(timeout=40)[0]
        self.assertEqual(code, child.returncode, out)
        return out

    def times(self):
        return {l.split()[0]: tuple(map(float, l.split()[1:])) for l in (p.read_text() for p in self.dir.glob('*.time'))}

    def assertOneAfterTheOther(self, first, second):
        times = self.times()
        self.assertLessEqual(times[first][1], times[second][0], times)

    def assertClean(self):
        self.assertEqual([], [p.name for p in self.store.rglob('*') if p.is_file() and p.name not in ('quiet.lock', 'log.txt')])

    def log(self):
        return (self.store / 'log.txt').read_text(encoding='utf-8')

    def test_a_new_job_waits_and_then_starts(self):
        q = self.quiet('alone', 1.5)
        self.alone()
        out = self.done(self.job('later', 0))
        self.assertIn('waiting, not broken', out)
        self.assertIn('test alone', out)
        self.assertIn('held back to the end', self.done(q))
        self.assertOneAfterTheOther('alone', 'later')
        self.assertClean()

    def test_a_running_job_ends_first(self):
        j = self.job('first', 1)
        self.running()
        out = self.done(self.quiet('alone', 0))
        self.assertIn('waiting for test job in ', out)
        self.done(j)
        self.assertOneAfterTheOther('first', 'alone')

    def test_a_new_job_waits_also_while_the_quiet_time_still_waits(self):
        j = self.job('first', 1.5)
        self.running()
        q = self.quiet('alone', 0.5)
        self.requested()
        self.done(self.job('later', 0))
        self.done(q)
        self.done(j)
        self.assertOneAfterTheOther('first', 'alone')
        self.assertOneAfterTheOther('alone', 'later')

    def test_host_run_waits_and_then_starts(self):
        q = self.quiet('alone', 4)
        self.alone()
        out = self.done(self.host_run('build', 0))
        self.assertIn('host-run: waiting, not broken', out)
        self.assertIn('host-run: the quiet time is over', out)
        self.done(q)
        self.assertOneAfterTheOther('alone', 'build')
        self.assertClean()

    def test_the_command_of_host_run_counts_after_its_script_was_stopped(self):
        h = self.host_run('build', 4)
        self.until(lambda: any((quiet_time.read(p) or {'pid': h.pid})['pid'] != h.pid for p in (self.store / 'jobs').glob('*.json')))
        h.kill()
        out = self.done(self.quiet('alone', 0))
        self.assertIn('waiting for host-run build.cmd', out)
        self.assertOneAfterTheOther('build', 'alone')

    def test_everything_below_a_quiet_time_starts_at_once(self):
        nested = [sys.executable, '-I', str(RUNTIME), 'run', '--root', 'none', '--plan', self.plan()]
        (self.dir / 'inner.cmd').write_text('@%s\n@exit /b 0\n' % subprocess.list2cmdline(nested))
        out = self.done(self.start(sys.executable, TOOL, 'run', '--reason', 'nested', '--minutes', 1, '--max-load', 100, '--', 'powershell.exe', '-NoProfile',
                                   '-ExecutionPolicy', 'Bypass', '-File', HOST_RUN, 'run', '-WorkingDirectory', self.dir, '-Command', 'inner.cmd'))
        self.assertIn('"status": "failed"', out)  # runtime.py came as far as its missing root
        self.assertNotIn('not broken', out)

    def test_a_job_inside_a_job_does_not_wait_for_its_parent(self):
        (self.dir / 'inner.cmd').write_text('@"%s" "%s" status\n@"%s" "%s" status --json\n@set MINECRAFT_MOD_AGENT_QUIET_TIME\n' % (sys.executable, TOOL, sys.executable, TOOL))
        out = self.done(self.start('powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', HOST_RUN, 'run',
                                   '-WorkingDirectory', self.dir, '-Command', 'inner.cmd'))
        self.assertIn(quiet_time.INSIDE + '=job', out)
        self.assertIn("\"what\": \"host-run inner.cmd\"", out)
        self.assertRegex(out, r'jobs that run: 1\s+since \d\d:\d\d:\d\d \(0 min\)  .*  host-run inner.cmd')

    def test_runtime_waits_too(self):
        q = self.quiet('alone', 2)
        self.alone()
        r = self.start(sys.executable, '-I', RUNTIME, 'run', '--root', 'none', '--plan', self.plan())
        out = self.done(r, 1)
        self.assertIn('not broken', out)
        self.assertIsNotNone(q.poll() if q.poll() is not None else q.wait(5))

    def test_it_gives_up_when_the_computer_does_not_get_free(self):
        j = self.job('first', 3)
        self.running()
        out = self.done(self.quiet('alone', 0, wait=0.01), quiet_time.NOT_ALONE)
        self.assertIn('not started', out)
        self.assertIsNone(quiet_time.request(self.store))
        self.done(j)
        self.assertNotIn('alone', self.times())

    def test_others_go_on_when_the_time_is_over(self):
        q = self.quiet('alone', 2.5, minutes=0.01)
        self.alone()
        self.done(self.job('later', 0))
        out = self.done(q)
        self.assertIn('NOT to the end', out)
        self.assertLess(self.times()['later'][0], self.times()['alone'][1])

    def test_a_stopped_measurement_holds_nobody_back(self):
        q = self.quiet('alone', 30)
        self.alone()
        q.kill()
        q.wait()
        self.assertTrue((self.store / 'request.json').exists())
        self.assertNotIn('not broken', self.done(self.job('later', 0)))
        self.assertNotIn('not broken', self.done(self.host_run('build', 0)))
        self.done(self.quiet('next', 0))

    def test_left_or_damaged_files_hold_nobody_back(self):
        gone = subprocess.Popen([sys.executable, '-c', ''])
        gone.wait()
        entry = self.entry()
        for content in (b'\0' * 200, b'', b'[]', json.dumps(dict(entry, pid=gone.pid)).encode(),
                        json.dumps(dict(entry, pid=gone.pid, born=0)).encode(),
                        json.dumps({k: v for k, v in entry.items() if k != 'pid'}).encode(),
                        json.dumps(dict(entry, born=entry['born'] - 1)).encode()):  # the last one: Windows used the number again
            with self.subTest(content=content[:40]):
                (self.store / 'request.json').write_bytes(content)
                (self.store / 'jobs' / 'old.json').write_bytes(content)
                self.assertIsNone(quiet_time.request(self.store))
                self.assertEqual([], quiet_time.jobs(self.store))
                self.assertFalse((self.store / 'jobs' / 'old.json').exists())
        (self.store / 'request.json').write_bytes(b'\0' * 200)
        self.assertNotIn('not broken', self.done(self.host_run('build', 0)))

    def test_two_quiet_times_run_one_after_the_other(self):
        both = [self.quiet('a', 0.6), self.quiet('b', 0.6)]
        for q in both:
            self.done(q)
        (_, end), (start, _) = sorted(self.times().values())
        self.assertLessEqual(end, start)

    def test_without_a_usable_folder_the_work_still_starts(self):
        broken = self.dir / 'file'
        broken.write_text('')
        out = self.done(self.job('job', 0, **{quiet_time.ROOT: str(broken)}))
        self.assertIn('not available', out)
        out = self.done(self.host_run('build', 0, **{quiet_time.ROOT: str(broken)}))
        self.assertIn('not available', out)
        self.assertEqual({'job', 'build'}, set(self.times()))

    def test_it_refuses_to_start_inside_a_job(self):
        self.assertIn('inside', self.done(self.quiet('alone', 0, **{quiet_time.INSIDE: 'job'}), 2))

    def test_the_exit_code_of_the_command_comes_back(self):
        self.done(self.start(sys.executable, TOOL, 'run', '--reason', 'x', '--minutes', 1, '--max-load', 100, '--', sys.executable, '-c', 'raise SystemExit(7)'), 7)
        self.done(self.start(sys.executable, TOOL, 'run', '--reason', 'x', '--minutes', 1, '--max-load', 100, '--', 'no-such-program'), 2)
        self.done(self.start(sys.executable, TOOL, 'run', '--reason', 'x', '--minutes', 61, '--', 'x'), 2)
        self.assertClean()

    def test_no_job_ever_overlaps_a_quiet_time(self):
        started = []
        for n in range(12):
            started += [self.job('j%d' % n, 0.1), self.job('k%d' % n, 0.02)]
            if n % 3 == 0:
                started.append(self.quiet('q%d' % n, 0.15))
        for child in started:
            self.done(child)
        times = self.times()
        self.assertEqual(28, len(times))
        for q, (a, b) in times.items():
            for name, (c, d) in times.items():
                if q[0] == 'q' and name != q:
                    self.assertTrue(d <= a or c >= b, (q, name, times))
        self.assertClean()

    def test_a_request_that_comes_beside_the_mark_is_seen(self):
        # The request appears after the first look. The job must take its mark back and wait, then mark itself again.
        seen, answers = [], [None, 'wanted', 'wanted', None, None]

        def look(root):
            seen.append(len(quiet_time.jobs(self.store)))
            return answers.pop(0) and dict(quiet_time.me(reason='x'), latest=0)
        env = {k: v for k, v in self.env.items() if k.startswith('MINECRAFT') or k in ('SYSTEMROOT', 'TEMP')}
        with patch.dict(os.environ, env), patch.object(quiet_time, 'request', look), patch.object(quiet_time, 'POLL', 0):
            os.environ.pop(quiet_time.INSIDE, None)
            with quiet_time.job('x'):
                self.assertEqual([], answers)
                self.assertEqual([0, 1, 0, 0, 1], seen)
                self.assertEqual('job', os.environ[quiet_time.INSIDE])
            self.assertNotIn(quiet_time.INSIDE, os.environ)
        self.assertClean()

    def test_the_request_is_there_before_the_look_at_the_marks(self):
        def look(root):
            self.assertTrue(quiet_time.request(self.store))
            return []
        with patch.dict(os.environ, {quiet_time.ROOT: str(self.store)}), patch.object(quiet_time, 'jobs', look):
            os.environ.pop(quiet_time.INSIDE, None)
            self.assertEqual(0, quiet_time.quiet('x', 1, 1, [sys.executable, '-c', '']))
        self.assertClean()

    def in_process(self, **patches):
        os.environ.pop(quiet_time.INSIDE, None)
        for change in (patch.dict(os.environ, {quiet_time.ROOT: str(self.store)}), patch.object(quiet_time, 'POLL', 0),
                       *(patch.object(quiet_time, name, value) for name, value in patches.items())):
            change.start()
            self.addCleanup(change.stop)

    def test_a_job_that_changes_its_mark_during_the_look_is_seen(self):
        found, started = [[], [self.entry()], [self.entry()], [], []], []

        def look(root):
            started.append(quiet_time.request(self.store)['started'])
            return found.pop(0)
        self.in_process(jobs=look)
        self.assertEqual(0, quiet_time.quiet('x', 1, 1, [sys.executable, '-c', '']))
        self.assertEqual([False, True, False, False, True], started)

    def test_the_request_is_valid_when_the_last_look_comes_late(self):
        def look(root):
            time.sleep(0.2)  # longer than the 60 ms of waiting time below
            self.assertTrue(quiet_time.request(self.store))
            return []
        self.in_process(jobs=look)
        self.assertEqual(0, quiet_time.quiet('x', 1, 0.001, [sys.executable, '-c', '']))

    def test_the_command_counts_after_only_the_tool_was_stopped(self):
        q = self.quiet('first', 2.5)
        self.running()
        q.kill()
        out = self.done(self.quiet('second', 0))
        self.assertIn('waiting for a measurement (test first)', out)
        self.assertOneAfterTheOther('first', 'second')

    def test_work_below_a_measurement_leaves_marks(self):
        script = self.dir / 'nested.ps1'
        (self.dir / 'inner.cmd').write_text('@"%s" "%s"\n' % (sys.executable, self.dir / 'inner.py'))
        (self.dir / 'inner.py').write_text('import sys; sys.argv = ["", %r, "inner", "2", %r]\nexec(%r)' % (str(TOOL.parent), str(self.dir), JOB))
        script.write_text('& "%s" run -WorkingDirectory "%s" -Command inner.cmd' % (HOST_RUN, self.dir))
        q = self.start(sys.executable, TOOL, 'run', '--reason', 'nested', '--minutes', 1, '--max-load', 100, '--', 'powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', script)
        self.until(lambda: {'a measurement (nested)', 'host-run inner.cmd', 'test job'} <= {j['what'] for j in quiet_time.jobs(self.store)})
        self.assertNotIn('not broken', self.done(q))
        self.assertClean()

    def test_a_client_joins_its_open_server_while_the_measurement_waits(self):
        server = self.job('server', 6)
        self.running()
        q = self.quiet('alone', 2)
        self.requested()
        other = self.job('other', 0)
        self.assertNotIn('not broken', self.done(self.host_run('runClient', 0)))
        self.assertIsNone(server.poll())
        for child in (server, q):
            self.done(child)
        self.assertIn('not broken', self.done(other))
        self.assertOneAfterTheOther('alone', 'other')

    def test_a_client_without_an_open_server_or_beside_a_running_measurement_waits(self):
        (self.store / 'jobs' / 'server.json').write_text(json.dumps(self.entry()))
        for started, checkout in ((True, quiet_time.CHECKOUT), (False, 'another')):
            (self.store / 'jobs' / 'server.json').write_text(json.dumps(self.entry(checkout=checkout)))
            (self.store / 'request.json').write_text(json.dumps(self.entry(started=started)))
            self.assertIn('blocked=True', self.powershell(
                "'blocked=' + ($null -ne (Get-Blocker -Root $Root -What 'gradlew.bat runClient' -Mark ''))"))

    def test_only_a_client_passes_beside_an_open_server_in_host_run(self):
        (self.store / 'jobs' / 'server.json').write_text(json.dumps(self.entry()))
        (self.store / 'request.json').write_text(json.dumps(self.entry(started=False)))
        for command, blocked in (('build', True), ('runClient', False)):
            self.assertIn('blocked=%s' % blocked, self.powershell(
                "'blocked=' + ($null -ne (Get-Blocker -Root $Root -What 'host-run gradlew.bat %s' -Mark ''))" % command))

    def test_the_mark_of_a_client_itself_is_no_open_server(self):
        mark = self.store / 'jobs' / 'own.json'
        mark.write_text(json.dumps(self.entry()))
        (self.store / 'request.json').write_text(json.dumps(self.entry(started=False)))
        self.assertIn('blocked=True', self.powershell("'blocked=' + ($null -ne (Get-Blocker -Root $Root -What 'runClient' -Mark '%s'))" % mark))

    def test_the_command_goes_on_when_its_mark_cannot_be_written(self):
        write = quiet_time.write

        def refuse(path, entry):
            if path.name != 'request.json':
                raise PermissionError('refused')
            write(path, entry)
        self.in_process(write=refuse)
        self.assertEqual(7, quiet_time.quiet('x', 1, 1, [sys.executable, '-c', 'import time; time.sleep(0.3); raise SystemExit(7)']))
        self.assertClean()

    def test_the_command_ends_when_the_wait_is_interrupted(self):
        children, popen = [], subprocess.Popen

        class Interrupted(popen):
            def wait(self, *a, **k):
                if not children:
                    children.append(self)
                    raise KeyboardInterrupt
                return super().wait(*a, **k)
        self.in_process()
        with patch.object(subprocess, 'Popen', Interrupted), self.assertRaises(KeyboardInterrupt):
            quiet_time.quiet('x', 1, 1, [sys.executable, '-c', 'import time; time.sleep(30)'])
        self.assertNotEqual(0, children[0].wait(5))
        self.assertClean()

    def test_the_functions_of_host_run(self):
        out = self.powershell("""
$script:looks = @($null, 'wanted', 'wanted', $null, $null); $script:n = 0; $script:marks = @()
function Get-QuietRequest { param($Root)
    $script:marks += @([IO.Directory]::GetFiles("$Root\\jobs", '*.json')).Count
    if ($script:looks[$script:n++]) { return [pscustomobject]@{ latest = 0; started = $true; checkout = 'x'; reason = 'x' } } }
function Start-Sleep { }
$mark = Enter-Job -Root $Root -What 'x'
"marks $($script:marks -join ' ') looks $($script:n)"
try { [void](New-JobMark -Root $Root -ProcessId 999999 -What 'gone'); 'gone was marked' } catch { 'gone was refused' }
Remove-JobMark -Path $mark
""")
        self.assertIn('marks 0 1 0 0 1 looks 5', out)
        self.assertIn('gone was refused', out)
        self.assertClean()

    def test_host_run_ignores_a_request_that_is_over_or_of_a_reused_number(self):
        for change in ({'until': time.time() - 1}, {'born': self.entry()['born'] - 1}, {}):
            (self.store / 'request.json').write_text(json.dumps(self.entry(**change)))
            self.assertIn('blocked=%s' % (not change), self.powershell("'blocked=' + ($null -ne (Get-QuietRequest -Root $Root))"))

    def test_the_wait_of_host_run_does_not_count_and_is_told(self):
        q = self.quiet('alone', 6)
        self.alone()
        out = self.done(self.host_run('build', 0, '-TimeoutSeconds', '4', '-Quiet'))
        self.assertIn('waiting, not broken', out)
        self.done(q)
        self.assertOneAfterTheOther('alone', 'build')

    def test_the_task_launcher_leaves_a_mark(self):
        h = self.host_run('build', 3, '-Launcher', 'task')
        self.until(lambda: list(self.dir.glob('runs/*/output.txt')))  # before this moment the measurement may still come first
        self.assertIn('waiting for host-run build.cmd', self.done(self.quiet('alone', 0)))
        self.done(h)
        self.assertOneAfterTheOther('build', 'alone')

    def tool(self, *arguments, **env):
        return self.start(sys.executable, TOOL, *arguments, **env)

    def test_any_heavy_command_can_be_a_job(self):
        q = self.quiet('alone', 1.5)
        self.alone()
        out = self.done(self.tool('job', '--what', 'copy a world', '--', *self.work('later', 0)))
        self.assertIn('waiting, not broken', out)
        self.done(q)
        self.assertOneAfterTheOther('alone', 'later')
        self.done(self.tool('job', '--what', 'x', '--', sys.executable, '-c', 'raise SystemExit(7)'), 7)
        self.assertIn('failed', self.done(self.tool('job', '--what', 'x', '--', 'no-such-program'), 2))
        self.done(self.tool('job', '--what', 'x', '--'), 2)
        self.assertClean()

    def test_the_command_of_a_job_counts_after_only_the_tool_was_stopped(self):
        j = self.tool('job', '--what', 'copy a world', '--', *self.work('first', 3))
        self.until(lambda: any(e['pid'] != j.pid for e in quiet_time.jobs(self.store)))
        j.kill()
        self.assertIn('waiting for copy a world', self.done(self.quiet('alone', 0)))
        self.assertOneAfterTheOther('first', 'alone')

    def test_status_shows_who_works_and_who_waits(self):
        self.assertRegex(self.done(self.tool('status')), r'quiet time: none\njobs that run: none\njobs that wait for the quiet time: none\nprocessor use now: \d+ %')
        first = self.job('first', 4)
        self.running()
        q = self.quiet('alone', 4)
        self.requested()
        self.assertRegex(self.done(self.tool('status')), r'waits for the jobs below to end.*\(test alone\)\njobs that run: 1\n  since .*  test job')
        self.alone()
        both = [self.job('later', 0), self.host_run('build', 0)]
        self.until(lambda: len(quiet_time.waiting(self.store)) == 2)
        out = self.done(self.tool('status'))
        self.assertRegex(out, r' measures \(test alone\), until \d\d:\d\d:\d\d at the latest')
        self.assertRegex(out, r'jobs that wait for the quiet time: 2\n(  since .*  (test job|host-run build.cmd)\n){2}')
        self.assertEqual(2, len(json.loads(self.done(self.tool('status', '--json')))['waiting']))
        for child in (first, q, *both):
            self.done(child)
        log = self.log()
        for text in ('quiet time asked, at most 1 min: test alone', 'quiet time started after ', 'quiet time ended after ', ' exit 0: test alone',
                     ' s, then started: test job', ' s, then started: host-run build.cmd'):
            self.assertIn(text, log)
        self.assertEqual(5, len(log.splitlines()), log)
        self.assertRegex(log, r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d  ' + re.escape(quiet_time.CHECKOUT) + '  quiet time asked')
        self.assertClean()

    def test_a_job_in_the_way_is_told(self):
        script = 'import sys; sys.path.insert(0,%r); import quiet_time as q, time; q.WATCH=0.1\nwith q.job("open game"): time.sleep(3)' % str(TOOL.parent)
        game = self.start(sys.executable, '-c', script)
        build = self.host_run('build', 9)
        self.until(lambda: len(quiet_time.jobs(self.store)) == 2)
        self.done(self.quiet('alone', 0))
        for child in (game, build):
            self.assertEqual(1, self.done(child).count('this job is in the way'))

    def test_a_job_that_nobody_waits_for_is_not_told(self):
        (self.store / 'request.json').write_text(json.dumps(self.entry(started=True)))
        self.in_process(WATCH=0.01)
        done, said = __import__('threading').Event(), []
        with patch.object(quiet_time, 'say', said.append):
            watcher = __import__('threading').Thread(target=quiet_time.in_the_way, args=(self.store, done))
            watcher.start()
            time.sleep(0.2)
            done.set()
            watcher.join()
        self.assertEqual([], said)

    def test_the_jobs_that_waited_start_before_the_next_quiet_time(self):
        q = self.quiet('one', 1.5)
        self.alone()
        # This job looks only once a second, so without the head start the second quiet time would come first.
        later = self.start(sys.executable, '-c', JOB.replace('POLL=0.05', 'POLL=1'), TOOL.parent, 'later', 0.2, self.dir)
        self.until(lambda: quiet_time.waiting(self.store))
        two = self.quiet('two', 0)
        for child in (q, later, two):
            self.done(child)
        self.assertOneAfterTheOther('one', 'later')
        self.assertOneAfterTheOther('later', 'two')

    def test_a_waiting_mark_that_stays_does_not_stop_the_next_quiet_time(self):
        (self.store / 'waiting').mkdir()
        (self.store / 'waiting' / 'x.json').write_text(json.dumps(self.entry()))
        self.in_process(GO_FIRST=0.3)
        start = time.time()
        self.assertEqual(0, quiet_time.quiet('x', 1, 1, [sys.executable, '-c', '']))
        self.assertGreater(time.time() - start, 0.3)

    def test_the_time_counts_only_after_the_processor_is_calm(self):
        uses, seen = [90, 5, 90] + [5] * 10, []

        def look(seconds=1):
            seen.append(quiet_time.request(self.store)['started'])
            return uses.pop(0)
        self.in_process(load=look, busiest=lambda: 'x (pid 1) 90 %')
        self.assertEqual(0, quiet_time.quiet('x', 1, 1, [sys.executable, '-c', ''], 15, 1))
        self.assertEqual([False] * 13, seen)
        self.assertEqual([], uses)

    def test_it_gives_up_and_names_the_programs_when_the_processor_is_not_calm(self):
        said = []
        self.in_process(load=lambda: time.sleep(0.01) or 90, busiest=lambda: 'x (pid 1) 90 %', say=said.append)
        self.assertEqual(quiet_time.NOT_ALONE, quiet_time.quiet('x', 1, 1, ['no-such-program'], 15, 0.002))
        self.assertIn('not calm: x (pid 1) 90 %', said[-1])
        self.assertIn('quiet time given up', self.log())
        self.assertClean()

    def test_the_real_look_at_the_processor(self):
        self.assertTrue(0 <= quiet_time.load(0.3) <= 100)
        burn = self.start(sys.executable, '-c', 'import time; e=time.time()+15\nwhile time.time()<e: pass')
        self.until(lambda: burn.poll() is None and 'pid %d' % burn.pid in quiet_time.busiest(), 14)

    def test_the_log_keeps_whole_lines_and_its_size(self):
        (self.store / 'log.txt').write_bytes(b'old line %06d\n' % 1 * (quiet_time.LOG_LIMIT // 16 + 5))
        writers = [self.start(sys.executable, '-c', 'import sys; sys.path.insert(0,sys.argv[1]); import quiet_time as q, pathlib\nfor i in range(40): q.log(pathlib.Path(sys.argv[2]), "line %d of "%i + sys.argv[3])',
                              TOOL.parent, self.store, name) for name in ('a', 'b', 'c')]
        out = self.powershell("1..40 | ForEach-Object { Write-QuietLog -Root $Root -Text \"line $_ of`n d\" }")
        for child in writers:
            self.done(child)
        lines = self.log().splitlines()
        self.assertLess((self.store / 'log.txt').stat().st_size, quiet_time.LOG_LIMIT)
        self.assertEqual({'a': 40, 'b': 40, 'c': 40, 'd': 40}, {n: sum(l.endswith(' of ' + n) for l in lines) for n in 'abcd'}, out)
        self.assertTrue(all(re.fullmatch(r'old line 000001|[-\d]{10} [:\d]{8}  \S.*  line \d+ of [abcd]', l) for l in lines))

    def test_a_request_that_cannot_be_read_does_not_end_a_running_build(self):
        build = self.host_run('build', 8)
        self.running()
        path = self.store / 'request.json'
        path.write_text(json.dumps(self.entry(started=False)))
        subprocess.run(['icacls.exe', str(path), '/deny', '*S-1-1-0:(RD)'], check=True, capture_output=True)
        try:
            with self.assertRaises(PermissionError):
                path.read_text()
            out = self.done(build)
        finally:
            subprocess.run(['icacls.exe', str(path), '/remove:d', '*S-1-1-0'], check=True, capture_output=True)
        self.assertIn('host-run: exit 0', out)
        path.unlink()
        self.assertClean()

    def test_status_prints_letters_that_the_console_does_not_know(self):
        (self.store / 'request.json').write_text(json.dumps(self.entry(reason='tick \u2265 20')))
        (self.store / 'log.txt').write_text('ok \u2192\n', encoding='utf-8')
        out = self.done(self.tool('status', PYTHONIOENCODING='cp1252'))
        self.assertIn('tick \\u2265 20', out)
        self.assertIn('ok \\u2192', out)

    def test_busy_programs_with_unknown_letters_are_named(self):
        self.assertRegex(quiet_time.busiest('[Console]::OpenStandardOutput().Write([byte[]](80,129,13,10,81,13,10),0,7)'), '^P., Q$')
        self.assertEqual('no single program stands out', quiet_time.busiest('exit 1'))

    def test_the_programs_below_a_command_end_with_a_stopped_job_or_measurement(self):
        self.in_process()
        wait, stopped = subprocess.Popen.wait, []

        def interrupted(child, timeout=None):
            if stopped:
                return wait(child, timeout)
            self.until(lambda: (self.dir / 'pid').exists() and (self.dir / 'pid').read_text())
            stopped.append(child)
            raise KeyboardInterrupt
        code = 'import os,pathlib,sys,time; pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(60)'
        script = self.dir / 'below.cmd'
        script.write_text('@"%s" -c "%s" "%s"\n@rem' % (sys.executable, code, self.dir / 'pid'))
        command = ['cmd.exe', '/d', '/c', str(script)]
        for run in (lambda: quiet_time.one_job('x', command), lambda: quiet_time.quiet('x', 1, 1, command)):
            stopped.clear()
            (self.dir / 'pid').unlink(missing_ok=True)
            with patch.object(subprocess.Popen, 'wait', interrupted), self.assertRaises(KeyboardInterrupt):
                run()
            self.until(lambda: quiet_time.born(int((self.dir / 'pid').read_text())) == 0, 5)
            self.assertClean()

    def test_the_request_stays_valid_in_a_late_second_round(self):
        times = []

        def calm(limit, minutes):
            wanted = quiet_time.request(self.store)
            times.append(wanted and wanted['until'] - time.time())
            if len(times) == 1:
                late.start()
                quiet_time.write(self.store / 'jobs' / 'x.json', self.entry(what='x'))
                (self.store / 'jobs' / 'x.json').unlink()
            return 1
        looks = [[], [self.entry(what='x', since=0)], [], []]
        late = patch.object(quiet_time.time, 'time', lambda now=time.time: now() + 70)
        self.addCleanup(patch.stopall)
        self.in_process(calm=calm, jobs=lambda root: looks.pop(0))
        quiet_time.quiet('x', 1, 1, [sys.executable, '-c', ''], 15, 1)
        self.assertEqual(2, len(times))
        self.assertGreater(times[1], 110)


if __name__ == '__main__':
    unittest.main()
