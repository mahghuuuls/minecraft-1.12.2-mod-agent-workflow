# Validation Record

Validated on Windows x64 on 2026-11-16 with Minecraft 1.12.2, Cleanroom 0.7.14-alpha, Java 25.0.3, Agent Test Toolkit 1.8.0, Fugue 0.25.5 and Scalar Legacy 1.0.1. This qualifies the runtime facility with that minimal profile, not arbitrary project mods or other Cleanroom releases.

## Automated Checks

`py -3 -m unittest discover -s ./tools/cleanroom-runtime/tests -v` passed all 36 tests. They cover input validation and independent copies, missing/changed caches, reference-directory protection, reparse points and hardlinks, declared extracted dependencies, separate launch permissions, protocol identity/freshness, occupied ports, exclusive ownership, deadlines, early process death, graceful/forced shutdown, restarts, Windows file-sharing retries and job containment. The abrupt-supervisor test also verifies that an unrelated sibling process survives.

These checks use synthetic caches and small real Python child processes. They do not prove game behavior.

## Actual Game Session

The versioned `examples/smoke-session.json` and `examples/smoke-bundles.json` passed all 38 steps in a newly prepared isolated runtime. Nine Java processes started: six dedicated servers and three clients. Eight shut down normally with exit zero; the ninth was the explicitly requested server interruption. A subsequent server restart verified the saved block.

- Dedicated server startup, console commands and world changes.
- A saved block surviving actual server process restarts.
- Toolkit-driven single-player creation, game quit and reopening in a new client process.
- A separate client joining the loopback server and executing a paired Toolkit request.
- Deliberately false block assertions recognized as expected failures in single player and multiplayer.
- Three screenshots visually inspected: the expected gold block in both worlds and the creative inventory opened by a client action.
- Controlled server interruption followed by restart and persistence verification.
- Final process inspection found no owned game processes; ownership lock and temporary pairing proofs were removed.

The session completed in about 198 seconds through `host-run`. Console error scanning found only the two intentional negative assertions. Both copied mod sets passed the mod-JAR dependency check with the loader-provided IDs supplied. The process-document validator and Git whitespace checks passed.

Earlier retained attempts exposed legitimate Scalar Legacy dependency extraction and temporary Windows sharing locks on evidence and Toolkit answers. The tool now validates declared extracted JAR hashes and retries those transient file accesses; regression tests cover each correction.

## Profile JVM Properties, Tutorial Setting And Owner Wait (2026-11-19)

Added `jvmArgs`, `client.dismissTutorial` in the generated Toolkit settings, and the `ownerWait` step. `py -3 -m unittest discover -s ./tools/cleanroom-runtime/tests` passed all 47 tests (twice in a row), including new checks of the `jvmArgs` limits and refused namespaces, the generated setting, an `ownerWait` released only by a fresh Toolkit mark with its exact label (not by a chat-like line or a longer label), one not released by a mark written before it, one refused on a stopped process, the refused `timeout` field, and the launch arguments kept in the evidence.

Actual game session on Windows x64, Minecraft 1.12.2, Cleanroom 0.7.14-alpha, Java 25.0.3, Agent Test Toolkit 1.9.0, Fugue 0.25.5 and Scalar Legacy 1.0.1, profile with `jvmArgs: ["-Dmixin.debug.export=true"]`: a dedicated server and a client joined over loopback, then an `ownerWait` on the server held the session for 2 minutes 41 seconds, with no release after 150 seconds of waiting, and ended 1 second after the agent sent a bundle that ran `devtool mark` through the server inbox. Both processes stopped with exit zero; the session passed and released its lock. The client's `options.txt` read `tutorialStep:none` after the launch. The same JVM option lines read from each side's generated argument file gave `mixin.debug.export = true` in `java -XshowSettings:properties`; the game itself wrote no `.mixin.out` export on Cleanroom 0.7.14-alpha, so the tool's claim stops at delivering the property. After an independent review, the release rule was narrowed to Toolkit `[MARK]` lines with the exact label and `jvmArgs` gained refused namespaces; a second session on the same runtime held the `ownerWait` for 36 seconds, with no release after 30 seconds, and ended 1 second after the agent's mark (`[DevToolkit][MARK] side=SERVER ... label=OWNER_GO_TOOLCHECK`); it passed, both processes exited zero, the lock was released, and the evidence folder held `profile.json`, `client.args` and `server.args`. The client-side `ownerWait` is not yet validated in a game.

## Standard Forge Profiles (2026-11-19)

Added `"loader": "forge"` profiles and the Java 8 command line. `py -3 -m unittest discover -s ./tools/cleanroom-runtime/tests` passed all 63 tests, also with `-W error::ResourceWarning`; the Cleanroom tests pass with a Java release file added to their fixture.

Actual game session on Windows x64: Minecraft 1.12.2, Forge 14.23.5.2864 from a CurseForge launcher installation (read only), vanilla 1.12.2 server JAR, Temurin Java 8 (1.8.0_462), Agent Test Toolkit 1.9.0; runtime `forge-check-2` (1,351 pinned inputs). The dedicated server logged "Forge Mod Loader version 14.23.5.2864" and "Java is OpenJDK 64-Bit Server VM, version 1.8.0_462", answered `forge tps`; the paired client joined over loopback (`RuntimeTester joined the game`), ran a server bundle through the inbox, and a requested screenshot showed the flat test world (inspected). Both processes stopped with exit zero; the session passed and released its lock; the client's `options.txt` read `tutorialStep:none`. The first attempt (`forge-check-1`) failed at launch because Java 8 cannot read an `@` argument file; that is the reason for the command-line route.

After an independent review the tool also refuses a Java it cannot identify (a Forge profile needs Java 8, a Cleanroom profile a Java its metadata lists in `compatibleJavaMajors`), refuses a library that resolves to no pinned JAR, and skips a natives entry's plain artifact only when the caches do not hold it. With that code:

- Forge 14.23.5.2864 with MixinBooter 12.3 on both sides (runtime `forge-check-mb`): the client joined with `mixinbooter@12.3` in its mod list, the inbox bundle and the screenshot (inspected) passed, both processes exited zero and the lock was released.
- Cleanroom regression (runtime `tool-check-2`, Java 25.0.3 read as 25, `@` argument files kept): dedicated server and client joined with `cleanroom@0.7.14-alpha` and `mixinbooter@12.1`, the inbox bundle and the screenshot (inspected) passed, both processes exited zero.

A last review round tied the Cleanroom Java check to the metadata's `compatibleJavaMajors` and read a JDK 8 `release` file above `jre/` only; these change preparation checks only, and the real Cleanroom (`tool-check-3`, Java 25) and Forge (`forge-check-3`, Java 8) profiles prepared with the final code.

Not covered: Forge single player through the client request channel, and other Forge 1.12.2 builds (an older version file without `downloads` entries is refused by name rather than launched).

## Embedded core and save-name regression

On Cleanroom 0.7.14-alpha with LLibrary 1.7.20 and Toolkit 1.8.0, the existing disposable profile passed inventory verification with the first-launch Maven copy present. The server started and stopped cleanly. The client created a flat save with a 32-character expanded name and exited zero. A second plan with a 33-character name failed before either process started. The runtime tests also cover changed bytes, an unexpected extraction path, a missing embedded pin, and the save-name boundary for both create and open.

## Returning client and temporary launch fixtures

On Windows x64 with Cleanroom 0.7.14-alpha, Java 25, Toolkit 1.10.0, Fugue 0.25.5 and Scalar Legacy 1.0.1, a 15-step session used a pinned pack on the client and a pinned config file on the replacement server. Fugue and Scalar were installed on both sides after the first server canceled startup because its support mods were missing. The client loaded the fixture ZIP, joined the first server and rejoined the replacement server on a new loopback port with the same process. The disconnected screen was reported by the client and the Toolkit inbox answered on both servers. All three processes exited zero. Both initial files matched byte for byte after restoration, the staged ZIP and both proofs were absent, and the session lock was released. The disposable installation was removed after checking its evidence.

The automated suite passed all 78 tests. Its added cases cover the disconnected-screen gate, refusal of a stopped server's leftover proof, fixture target validation, the absent resource-pack option, and byte-for-byte restoration after successful and failed sessions.

## World type and seed, isolated mode (2026-11-30)

Added the profile `world` option (type `FLAT`, `DEFAULT`, `LARGEBIOMES` or `AMPLIFIED`, optional 64-bit seed; default the flat world) and made `runtime.py` put its own folder on the import path. `py -3 -m unittest discover -s ./tools/cleanroom-runtime/tests` passed all 87 tests, also with `-W error::ResourceWarning`. The added cases cover the default and recorded `world` in `runtime.json`, refused types, seeds and fields before any destination write, the world kept by a refresh, the `server.properties` written for an older manifest (unchanged flat settings, no seed) and for a chosen type and seed, a refused manifest value before launch, an existing `level.dat` left byte for byte and recorded by hash, and `runtime.py` under `python -I` for `--help` and each command, with no import error.

Real runtime check, Cleanroom 0.7.14-alpha dedicated server (server only):

- Fresh runtime with `"world": {"type": "DEFAULT", "seed": 123456789}`: `server.properties` held `level-type=DEFAULT` and `level-seed=123456789`; the server logged `Seed: 123456789`; the new `level.dat` names the generator `default`; the `server-configured` event recorded the world and `existingWorld: false`; the session passed.
- Fresh runtime with `"world": {"type": "FLAT", "seed": 5}` started on a copy of that world: `server.properties` held `level-type=FLAT` and `level-seed=5`, but the server logged `Seed: 123456789` and `level.dat` still names `default`, so the existing world kept its own settings; the event recorded `existingWorld: true` and the `level.dat` SHA-256; the session passed.

## Busy client quit and the retire command (2026-12-14)

Added the retry of a client channel `quit` refused `busy` during a join, and `runtime.py retire plan|apply`. `py -3 -I -W error::ResourceWarning -m unittest discover -s ./tools/cleanroom-runtime/tests` passed all 107 tests, and the busy tests passed three more times in a row. The fake client answers `connect` with `done` and then refuses `quit` with `busy` for 0.6 seconds: the stop retried until the join ended, then quit with `done`, or with `inWorld` followed by the inbox `client quit`, and recorded each retry; a `busy` that never cleared failed the stop with a message naming it and ended in the forced cleanup. The `retire` tests use temporary runtimes and campaign-style packs checked by the real evidence-pack `verify`, a real child process that names the runtime folder, and a real junction; each refusal left every file, wrote no records and no log, and left no lock of its own.

A read-only `retire plan` against a real development client folder that has no tool manifest refused it ("runtime.json is missing") and wrote nothing. No game was launched for this change: the busy retry is not yet seen against a real older Toolkit, and `retire apply` has not yet removed a real campaign runtime.

An independent review then found that the removal used `os.walk`, which on Python 3.14 enters junctions even with `followlinks=False`, so a junction made after the checks led to deletions outside the runtime. The removal and the file counts now read each entry's own status before entering or removing it, and stop at a link or junction. The same change confines the pack's retained paths to the pack folder, refuses records or a log inside the pack, copies the records through a renamed temporary file, checks the log folder before the removal, reports a log write that fails after the removal, and identifies the runtime before writing its lock. Nine new tests cover these, including a real junction made during the pack verify and one made just before the removal; each new test failed against the previous `retire.py`. All 116 tests passed with `-W error::ResourceWarning`. No game was launched.

## Session player, packed libraries and early-exit hints (2026-12-14)

- Python suite: 122 tests passed, including the new session-player, limit, packed-library and early-exit cases.
- Session player, real run (Cleanroom 0.7.19-alpha, Java 25.0.3, Toolkit 1.12.0): a runtime prepared for `FirstTester` ran a dedicated server and a graphical client with plan `player` `SecondTester`. The server log shows `SecondTester joined the game` and `list` answered `SecondTester`; `ops.json` held that name with its offline UUID; the Toolkit opened the inbox with `operator=SecondTester`; `client-session.args` differed from the prepared arguments only in the `--username` value. Status passed.
- Packed libraries, real run: a server profile with LibraryEx 1.2.2 (`night-config` core and json under `META-INF/libraries/` with `.meta` files) and LootTweaker 0.5.1 (`DaomephstaLootShared` under `META-INF/libraries/`, `Maven-Artifact` in its own manifest). Preparation pinned the three libraries at `mods/memory_repo/<Maven path>`. Cleanroom extracted them to exactly those paths, and the next launch passed the mod inventory check (an earlier build that pinned `mods/1.12.2/` failed it with "Mod inventory changed").
- Early-exit hint, real run: the same server stopped at once because LootTweaker needs CraftTweaker; the error read "Forge reports a missing required mod (MissingModsException)". The startup-question hint is covered by the fake-child test only.
- Not checked in a real run: a step timeout above 600 s and `stopSeconds` above 60 (only the bounds are tested); a packed library with no `Maven-Artifact` (the tool keeps it at `mods/1.12.2/`, as for a library at the JAR root).

## Client stop without operator rights, output copies and Toolkit 1.16.0 (2026-12-28)

- Client stop, real runs (Cleanroom 0.7.21-alpha with Java 25 and Forge 14.23.5.2864 with Java 8, Toolkit 1.16.0): the player joined a dedicated server, lost operator rights (`deop`), and a `client quit` in the inbox was refused `caller lacks permission`. The `stop` step then closed the client with exit code 0 through the client's own channel, and the session passed on both loaders.
- Output copies, same runtimes: three sessions each made one screenshot. Each picture was copied once, and `kept-outputs.json` of the third session named all three with the place of each copy.
- `allowedCommands`: a generated list was read by both games and written back unchanged by the Toolkit. Running such a command was not part of these sessions.
- The new unit tests fail with the earlier `session.py`. The fallback to `client quit` for a Toolkit before 1.11.0 is covered by the fake child only.
- Process check of `retire` and the space saver, on a real computer with three Java programs starting and ending all the time: a single reading met a Java process without a command line 11 of 14 times, the repeated look-up 0 of 14. `refresh` uses the same look-up.
- A test that failed 8 of 130 times under load, because Windows denied the fake game a new file for a moment, failed 0 of 130 times after the file actions were given two seconds of retries.

## Console bundle without a result file (2026-12-28)

- Python suite: 143 tests passed, including four new ones for the `bundle` step. With the earlier step code, the test for a bundle that ends without a result file fails with `Runtime condition deadline expired`.
- Real server runs (Cleanroom 0.7.21-alpha, Java 25.0.3, Toolkit 1.16.0, dedicated server only): a bundle with `"result": true` passed at once. A bundle without it, once with no failed command and once with one, stopped the step about 5 seconds after its end, with the counts and the missing setting in the error; the step timeout was 60 seconds. A bundle with `"result": true` and a failed command failed as before. Every server shut down with exit code 0.
- Not checked in a real run: a result file that comes after the bundle's end in the log. The fake child covers a delay of half a second.

## View distances and Toolkit 1.17.0 (2026-12-30)

- View distances, real runs with Toolkit 1.17.0: with `clientViewDistance` 16 and `serverViewDistance` 12 (Cleanroom 0.7.21-alpha with Java 25 and Forge 14.23.5.2864 with Java 8), the server settings had `view-distance=12`, the client kept `renderDistance:16`, a chunk 10 chunks from the player loaded, and a picture with `land=` over it was saved with 529 chunks (23 by 23, one less than the server's distance on each side). With the defaults on Cleanroom the same wait ended after its 400 ticks with `cause=beyondViewDistance reach=4`.
- Dependency manager, real runs: one paired and one single-player session with Toolkit 1.17.0 on each loader completed, with every criterion passed. Both paired ones had client 12 and server 10. Each ran `client distance`, a light count and a waited picture, and the Toolkit's rewritten settings file was accepted.
- Not checked in a real run: distances above 16, and their need of memory.

## Disk admission and retirement checks

On Windows, eight simultaneous worker processes in separate temporary project folders shared one registry. With simulated free space of 22 GB on a 100 GB drive and 1 GB per worker, one acquired a claim and seven refused at the 20 GB floor. Tests also cover killed controllers, multiple drives, outstanding growth, queue ownership, failed preparation and changed evidence. Capacity was simulated. The workers and file locks were real.

In one local comparison using four disposable installations and a 512-file fixture pack, individual plan and apply calls took 22.66 seconds total. One batch plan and apply took 8.47 seconds. Both used the Windows process checks and PowerShell pack verifier, preserved the runtime records and passed a separate final verification. Batch verification ran once in preview and twice in apply. This small fixture does not predict savings on a particular mod or SSD.

A disposable campaign used two sequential dedicated server starts and clean stops on Minecraft 1.12.2 with Cleanroom 0.7.21-alpha, Java 25, Toolkit 1.17.0, Fugue 0.25.5 and Scalar Legacy 1.0.1. The second preparation was refused while the first was waiting. After the first session it succeeded. Both profiles passed strict side checks. The campaign captured both installations with the evidence tool and retired them together. The pack verified before and after. No client or project mod was tested.

The watched temporary workspace started empty, peaked at an estimated 795,078,656 allocated bytes and ended at 5,582,848 bytes with evidence and records. The lowest sampled free space was 245,178,101,760 bytes. The run measured 104.77 seconds overall, 35.99 in preparation including 34.37 copying and checking inputs, 29.00 in sessions including 13.63 and 12.43 to first ready, 2.28 in capture and 10.45 in retirement apply. Other tests were running. These are illustrative observations. The source cache and user registry were outside the watched workspace. There were no sample errors. The disposable workspace was released after verification.

## Side selection and project-local sharing

Windows x64, Cleanroom 0.7.21-alpha, Minecraft 1.12.2, Java 25.0.3, Agent Test Toolkit 1.17.0, Fugue 0.25.5 and Scalar Legacy 1.0.1. The disposable direct profile used a 2 GiB heap per game process. Each enabled side passed strict mod inspection. The same three support mods were used throughout. No project mod or owner instance was required.

| Prepared sides | Base storage | Inputs | Added allocation in bytes | Prepare wall time |
| --- | --- | ---: | ---: | ---: |
| Server | Private | 127 | 164,175,872 | 4.841 s |
| Server | Shared, first use | 127 | 164,163,584 | 4.781 s |
| Server | Shared, populated | 127 | 27,586,560 | 0.907 s |
| Client | Shared, first use | 1,441 | 300,941,312 | 16.331 s |
| Paired | Private | 1,446 | 358,825,984 | 15.472 s |
| Paired | Shared, first use | 1,446 | 358,633,472 | 14.211 s |
| Paired | Shared, populated | 1,446 | 64,917,504 | 3.776 s |

The table reports the change in the watched workspace across one prepare invocation, including any new library groups. The clocks include command startup and source checks. The first paired controls were retired without launch to compare equivalent empty runtime roots. Against private preparation, repeat server allocation fell 83% and elapsed time 81%. Repeat paired allocation fell 82% and elapsed time 76%. The first shared group cost roughly the same allocation as private preparation. Retaining the group still takes space after retiring its last runtime.

The real server started and stopped with private, newly shared and already populated inputs. The standalone background client reached its menu, answered a Toolkit request and quit. The paired client joined the local server and both exited cleanly. A separate private paired run repeated the join. Approximate client launch to ready was 64 seconds shared and 68 seconds private. Both evidence packs verified before and after retirement. The private launch control took 20.72 seconds to prepare during other regression tests. These are individual observations under variable load. Do not extrapolate to a whole development cycle or conclude that shared inputs improve game startup.

Automated fixtures exercise direct and managed selection, standard Forge, pin and inventory drift, repeated project refreshes, stale profiles, interrupted and concurrent publication, write denial and retirement. Managed launches use test children. Real game results above cover the direct Cleanroom importer. Real standard Forge and managed game launches with this layout remain unqualified.

## Limits

The project-JAR refresh has automated Windows coverage through preparation, the refresh CLI, and the next bounded session with a test child. Tests exercise single- and two-side placement, prior-build retention, session ownership, running-Java detection, pin and inventory drift, embedded-dependency changes, a session holding an obsolete manifest, and an interrupted installation. Real Minecraft startup after refresh and the disk and time savings of refresh remain unverified.

The tested importer requires complete existing caches and an installed dedicated server. Fresh provisioning, authentication, headless clients, other operating systems and CleanroomGradle development runs are not qualified here. Graphical tests require an interactive Windows session. Game directories are isolated; third-party mod code is not sandboxed. Add project-specific bundles and compatibility profiles before claiming a mod criterion passed.
