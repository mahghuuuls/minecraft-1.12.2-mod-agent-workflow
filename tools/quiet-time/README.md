# Quiet Time Tool

`quiet-time` lets one timed measurement have the computer alone while agents of other mod projects work on the same computer. The others do not have to be told: their next build, server or game waits by itself and starts when the measurement is over.

[Quiet Time](../../guidelines/project-defaults.md#quiet-time) owns when to use it and how a waiting agent behaves.

## Commands

Windows and Python 3.11 or newer. Run it from the workflow checkout:

```powershell
py -3 -I tools/quiet-time/quiet_time.py run --reason "tick times with 100 creatures" --minutes 15 -- pwsh -NoProfile -File workspace/validation/timing.ps1
py -3 -I tools/quiet-time/quiet_time.py status
```

`run` does this:

1. It asks for the quiet time. From now on, new jobs of every project wait.
2. It waits until the jobs that already run have ended. It stops nothing. The message names each job and its checkout.
3. It runs the command, prints what the command prints, and ends the quiet time when the command ends.

| Option | Meaning |
| --- | --- |
| `--reason <text>` | A few words that the waiting agents see. Required. |
| `--minutes <n>` | The longest time the others are held back while the command runs, at most 60. Required. |
| `--wait-minutes <n>` | Give up when the computer is not free of jobs by then, at most 60. Default 20. |

Exit code: that of the command; `75` when the computer did not get free and nothing was started; `2` for a usage error. A command that needs longer than `--minutes` is not stopped, but the others go on then. The last line says `NOT to the end`, and the measurement may be disturbed.

`status` prints the quiet time and the running jobs as JSON.

## What counts as a job

- every `tools/host-run` command (`run`, not `probe`), and
- every `tools/cleanroom-runtime/runtime.py` command.

Both wait before they start, and the wait does not count in their own timeouts. They print `waiting, not broken`, the checkout that measures, its reason and the latest end.

Two kinds of jobs do not wait, because a measurement would wait for them in turn:

- everything below a job or below the measured command;
- while the measurement has not started yet, `runClient` or `runServer` through `host-run` beside another running job of the same checkout. A development server normally ends after its client.

A `cleanroom-runtime` session starts its server and client together, so it has no such exception. A second session that joins the server of the first one waits too; start both before others ask, or expect that the measurement gives up.

The tool does not see a program that was started another way, such as Gradle directly from the agent shell, a checkout with an older workflow, or a game the owner plays. Another agent can also load the computer without a job, for example with a large copy.

## Files

The files are in `%USERPROFILE%\.minecraft-1.12.2-mod-agent\quiet-time`, or in the folder that `MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT` names. When that folder cannot be used, a job says so and starts.

| File | Content |
| --- | --- |
| `jobs/<pid>-<id>.json` | One running job: `pid`, `born`, `what`, `since`, `checkout` |
| `request.json` | The quiet time: `pid`, `born`, `reason`, `started`, `until` (it counts for nothing later), `latest` (the time the waiting agents see), `checkout` |
| `quiet.lock` | Locked by Windows for the process that has the quiet time, so there is one at a time |

`born` is the creation time of the process as Windows counts it (FILETIME). A file whose process has ended, or whose number now belongs to a younger process, counts for nothing. So a crash or a power cut holds nobody back, and nothing has to be cleaned by hand. A job writes its mark before its last look at the request. `run` writes the request before it looks at the marks, and looks once more after it has declared the start. So a job and a measurement that begin together see each other. The measured command and the jobs below it leave marks too. When only `quiet_time.py` is stopped, the next measurement still waits for them.

`host-run.ps1` has its own copy of the reading side, because it must work without Python. Change both together.

`MINECRAFT_MOD_AGENT_QUIET_TIME` is set for everything below a job or a measurement. Do not set it by hand to pass a quiet time.

## Tests

```powershell
py -3 -I tools/quiet-time/tests/test_quiet_time.py
```

They use their own folder and real processes, also through `host-run`, and need about two minutes. Add the names of tests, as in `test_quiet_time.py QuietTimeTests.test_two_quiet_times_run_one_after_the_other`, to run some of them; each test can run beside the others.
