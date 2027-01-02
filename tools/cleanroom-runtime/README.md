# Isolated Cleanroom Runtime

Prepare cached, hash-pinned Minecraft 1.12.2 Cleanroom or standard Forge files into independent client/server directories, then run a finite JSON test session directly through Java. No modpack launcher is needed for these launches. [The workflow procedure](../../procedures/isolated-cleanroom-validation.md) owns when to select this route and the permission record.

## Requirements And Limits

- Windows x64, CPython 3.11 or later, and a suitable installed Java runtime. Tested with Cleanroom 0.7.14-alpha and Java 25.0.3, and with standard Forge 14.23.5.2864 and Java 8 (1.8.0_462). The tool reads the Java version from the installation's `release` file (the JDK root, or above `jre/` in a JDK 8) and refuses a Java it cannot identify; a Forge profile needs Java 8, and a Cleanroom profile a Java its pinned metadata lists in `compatibleJavaMajors` (25 for Cleanroom 0.7.14-alpha), and at least Java 9. Java 8 cannot read an `@` argument file, so for it the tool passes the same verified arguments on the command line, refusing one longer than the Windows limit.
- For paired standard Forge (`"loader": "forge"`): a launcher installation of Forge for 1.12.2 (its `versions/forge-<version>/forge-<version>.json`, the vanilla `versions/1.12.2/1.12.2.json`, the matching `libraries` tree and the client JAR) and the vanilla 1.12.2 server JAR. Both JARs are checked against the vanilla version file's SHA-1.
- For paired Cleanroom profiles: a complete cached Cleanroom 0.7.x installation: the three MultiMC-format metadata files, matching libraries, Minecraft client, Minecraft 1.12 assets, and an installed dedicated server with its five-line `win_args.txt`.
- Pinned Agent Test Toolkit 1.8.0 or later on each side that uses its control channel (1.13.0 or later for queued keys on Cleanroom 0.7.16 and later). Include runtime support mods required by the selected profile, such as Fugue and Scalar Legacy, and the project JAR being tested. For a Cleanroom side that may launch, `prepare` lists in `warnings` when one of these two is missing and `config/forge_early.cfg` does not turn the check off; it still prepares the runtime.
- Explicit authorization recorded for the selected local tests and applicable owner EULA acceptance. Graphical launches are separately represented by `clientLaunch`.

This version imports existing files. It does not install Java, download Minecraft, authenticate accounts, migrate Gradle templates or launch an owner's pack. Source checks precede destination creation. A later copy, verification or publication failure may leave an incomplete directory. Inspect the preparation marker and never run it. It uses a local offline identity on a server bound to `127.0.0.1`; it is not an online multiplayer launcher. The client needs a logged-in graphical Windows session. A selected mod may perform its own downloads or write user-level caches; this tool is an isolation convention for game directories, not a sandbox for untrusted mod code.

## Disk budgets and queues

Before staging, give each campaign a unique project and run identifier. Carry it through the preparation, session, capture and retirement processes, including any host-run environment. Check every local drive that will grow, including temporary storage. Use the same Windows account for cooperating agents.

```powershell
$env:MINECRAFT_MOD_AGENT_CAMPAIGN = 'example-imp014-attempt2'
$disk = './tools/cleanroom-runtime/disk_budget.py'
py -3 -I -B $disk status --drive C:/
```

### Admission

The registry in `%USERPROFILE%\.minecraft-1.12.2-mod-agent\disk` serializes decisions across participating checkouts. Each operation claims its drives together. For each drive, subtract live outstanding growth and the proposed growth from current free bytes. A watched operation reduces its outstanding claim by observed net allocation above its start, down to zero. Unwatched drives keep the whole claim until exit. Disk usage already includes retained files. A process lock releases on exit or crash. The next registry access clears abandoned claims. Check interrupted jobs for surviving children, incomplete output and runtime locks before resuming. Never clear runtime locks based on a disk lease. Reserve `MINECRAFT_MOD_AGENT_DISK_ROOT` overrides for disposable tests only.

Use the most restrictive applicable row. Respect stricter owner limits. These thresholds use drive capacity and decimal GB.

| Projected free after reservations | Action |
| --- | --- |
| Above 15% and above 20 GB | Run one session and prepare at most one waiting installation per approved execution slot. |
| At or below 15% | Conserve space. Stop prefetch. Reuse compatible installations and retire eligible groups before any more preparation. The guard refuses preparation during a participating session on that drive. |
| At or below 10% | Also serialize preparation across checkouts on that drive. Defer optional downloads, large captures and archives. Estimate the next required operation again. |
| At or below 5% or at or below 20 GB | Critical. Refuse new budgeted growth, tell the owner the drive, free bytes, outstanding and requested bytes, and preserve safe shutdown. Run only eligible recovery or cleanup. Check again before resuming. |

The default slot covers one workspace runtime directory. Keep the same `MINECRAFT_MOD_AGENT_SLOT` throughout preparation and execution. Use another stable slot name only for genuine, independently approved parallel execution capacity. A successful preparation occupies the waiting place until the session owns that installation or it is retired. A refused launch still requires inspection. Do not create slots per test, stage a matrix up front or use stopped installations as a second queue. Keep reusable profiles and work still required for review, reproduction or comparison. Follow [retirement rules](../../procedures/cleanup-validation-workspace.md#retiring-completed-runtimes) at group boundaries and on pressure. No disk warning authorizes extra deletion.

Direct preparation covers input bytes plus 64 MiB. Managed preparation also reserves a separate staging allowance on the store drive. Sessions reserve 1 GiB by default. Set `MINECRAFT_MOD_AGENT_SESSION_BYTES` to a positive estimate for the whole plan including worlds, snapshots, logs and shutdown margin. Raise it before large scenarios. Admission is cooperative. Other accounts, unwrapped tools, legacy checkouts and unexpected growth can still consume space. The monitor warns on critical free space during a job. It never kills a running JVM.

### Campaign measurements

Wrap other substantial writers such as evidence capture, build, archive, refresh and acquisition with `run`. Repeat `--need PATH BYTES` for each output and scratch drive. Use a conservative peak estimate including temporary copies. Give `--watch` an operation-owned output directory so unrelated growth cannot release a reservation early. The wrapper executes the argument list after `--` and returns the child exit code. For example, replace the illustrative estimate, paths and spec with the campaign's own values.

```powershell
py -3 -I -B $disk run --label capture --need workspace 536870912 --watch workspace/validation/campaigns/imp014 -- powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/evidence-pack/evidence-pack.ps1 capture -Spec workspace/validation/specs/IMP-014-final.json
```

For a whole campaign, start the measurement before the first staging operation. Run the existing driver under the following wrapper. Zero additional bytes applies only to a driver whose growing children each reserve their own space. Budget any other writes separately. For interactive work, wrap each uninterrupted group and record gaps between groups. Always check the exit status before proceeding.

```powershell
py -3 -I -B $disk run --label campaign --need workspace 0 --watch workspace -- powershell.exe -NoProfile -File ./campaign-driver.ps1
py -3 -I -B $disk report --campaign $env:MINECRAFT_MOD_AGENT_CAMPAIGN --summary
```

Without `--summary` the report gives operation records from local `metrics.jsonl`. Save the relevant summary with the campaign. Compare each watched start, sampled peak and end, minimum free by drive, prepared input and retired logical bytes, reuse count, copy including hash verification, time to first ready, total session, capture and retirement durations. The remaining session time includes test actions and shutdown. Managed staging includes its child preparation. Use campaign elapsed time for wall time and keep nested durations and overlapping peaks separate. Missing envelopes mean no whole-campaign measurement. Flag crashes, sample errors and missing intervals.

Sampling runs at entry, roughly every five seconds and exit. Allocation estimates round each file's compressed size to 4 KiB and skip reparse entries. Small files, hard links, other allocation units and short peaks limit accuracy. Use actual drive free space for admission. Avoid overlapping scans with sensitive timings and record any monitoring overhead.

## Choosing a runtime

Follow [Preparation](../../procedures/isolated-cleanroom-validation.md#preparation) for workflow defaults. Select the sides the **entire group** needs. Keep the same mode for inspection, execution, refresh and replay. Only an explicitly authorized side may launch. Omitting both options preserves the older paired, private-copy behavior. A dedicated-server example for repeated preparations is `"runtimeMode": "server", "shareInputs": true`.

| Mode | Prepared files and limits |
| --- | --- |
| `server` | Dedicated server only. No client JAR, assets, client options, native extraction or client mods. Direct Cleanroom needs the loader metadata, server install and pinned server arguments. Direct Forge still needs game and loader metadata, Forge libraries and server JAR. |
| `client` | Client, assets, libraries and natives, including integrated singleplayer. No dedicated server install, server arguments or server mods. |
| `paired` | Both sides. Required for a local connection, rejoin or any plan using both sides. |

The remaining profile requirements still apply. A full profile may be narrowed. Omitted-side placements are outside the test claim. Check each prepared mod directory with the strict dependency checker. A plan using an absent side fails before Java starts. Prepare a new root when adding a side.

### Reuse assessment

For a stopped direct installation, use the original manifest SHA-256 from preparation or the latest successful refresh. Never manufacture a matching pin from an installation with unexplained changes. Pass the **next** profile. Give the candidate project JAR only when evaluating a project build change.

```powershell
py -3 -I -B ./tools/cleanroom-runtime/runtime.py assess --root C:/work/example/workspace/runtime/trial --profile C:/work/example/workspace/next.json --sha256 <recorded-manifest-digest> --state restored --project-jar C:/work/example/build/libs/example.jar
```

Choose `continue` only for intentional continuity. Choose `restored` after independently restoring and checking the required scene, configuration, generated settings, inventory and world. This mode also checks staged config and script bytes. Use `fresh` for a new game directory and `independent` when even the base inputs must have private copies. A new world or installation does not require a new library set by itself.

Assessment is read-only. It verifies the manifest and profile pins, ownership, Java, staged immutable inventory, generated dependencies and shared files. A matching profile permits `reuse`. Only a change confined to the selected project JAR with matching placement and embedded dependencies can recommend `refresh`. Recheck dependency and mod identity and run the existing refresh gate before launching. A changed profile, unpinned older profile or fresh-state requirement recommends `prepare`. An error blocks use of the candidate. Investigate drift and preserve any needed evidence. The recommendation grants no permission to launch, bypass a managed receipt or discard the installation.

### Shared input storage

With sharing enabled the importer publishes verified copies under the project's `workspace/runtime-inputs/`. Separate groups cover assets, classpath libraries and vanilla Minecraft JARs. Each uses the first 20 hex characters of a hash of sorted relative names and SHA-256 values. The manifest records the full identities. Classpaths and asset arguments point directly to these groups. Private copies remain the rule for mods, project builds, configuration, extracted native DLLs, working directories, saves, logs and evidence. Never hard-link or load directly from a launcher instance.

Publication uses a private staging directory and an exclusive rename. Concurrent preparers verify the winner. The runner checks the full inventory, rejects links, denies writes and deletion while the game uses the files and verifies the groups again after shutdown. A changed or incomplete group blocks use. Preserve the diagnosis and recover only from the recorded inputs. Avoid sharing for tests that need to modify libraries, measure cold installation, reproduce path-sensitive behavior or establish a fully independent copy.

Runtime retirement leaves the shared groups intact. Follow [shared input cleanup](../../procedures/cleanup-validation-workspace.md#shared-runtime-inputs) separately. Include shared storage in the project measurement even though it sits outside each runtime. The report separates newly published and reused logical input bytes. `prepareSeconds` includes source resolution, staging and verification. `copyVerifySeconds` is the subset spent on copying and verifying the input sets. A cold publication costs disk space. Count each physical group once.

### Comparative checks

Before changing a default, compare a private control (`shareInputs: false`), an empty shared store and a second installation using the populated store. Use disposable project-owned workspaces. Keep the same pinned recipe, heap, fixture, configuration, scene and test steps. Run the same side for both arms. Compare server-only against paired preparation separately. Use a unique campaign per arm and the [campaign measurements](#campaign-measurements) wrapper over the workspace, including the shared input directory. Preserve and verify results before retirement. Do not clear a real project's cache to simulate a cold run.

Record wall time from invoking prepare through successful verification, time to first usable result, launch readiness per side, session outcome, shutdown, peak and retained allocation, and incremental bytes above each arm's starting state. Separate the initial copy cost from later savings. Report overlap, sample gaps and the number of repetitions. For a typical repeat installation aim for at least 50% lower incremental allocation and 30% lower preparation time. Keep the control if startup or reliability regresses materially. One run establishes a smoke result, not a general performance estimate.

Cover standalone server, client menu and paired join. Exercise repeated project changes, incompatible profiles, simultaneous publication, interrupted copies, unexpected links and changed bytes. Check that no writable state crosses installations, absent sides cannot launch, the retained pack still verifies after retirement and a changed cache cannot be silently adopted. Use [automated tests](#tests) for fault injection. Keep managed, direct and loader-specific results distinct.

## Prepare A Profile

Start with [profile.example.json](examples/profile.example.json), or [profile.forge.example.json](examples/profile.forge.example.json) for standard Forge. Replace its paths and hashes with verified local inputs. Keep the completed profile under the project's ignored workspace. The example deliberately does not grant consent.

| Field | Meaning |
| --- | --- |
| `schema`, `minecraft` | Schema 1, fixed Minecraft 1.12.2 |
| `runtimeMode` | Choose `client`, `server` or `paired` for the entire group. See [Choosing a runtime](#choosing-a-runtime) for which inputs apply. |
| `shareInputs` | Boolean. Publish and verify project-local immutable inputs when true. |
| `loader` | Optional `cleanroom` (default) or `forge` for standard Forge |
| `cleanroom` | Cleanroom profiles: exact selected Cleanroom version |
| `forge` | Forge profiles: exact Forge version for 1.12.2, such as `14.23.5.2864`; the Forge version file must name that Forge library |
| `java` | Absolute `java.exe` path and SHA-256 |
| `authorization` | Current approval source, `eulaAccepted`/`eulaSource`, `toolkitActions`, `serverLaunch` and `clientLaunch` decisions |
| `metadata` | Absolute path and SHA-256 for each selected cached metadata file: Cleanroom's `net.minecraft.json`, `net.minecraftforge.json` and `org.lwjgl3.json`; for Forge, `net.minecraft.json` is the vanilla launcher's `1.12.2.json` and `net.minecraftforge.json` the Forge version file |
| `libraryRoots` | Maven-layout cache roots to search; only exact artifact hashes from the pinned metadata match |
| `clientJar` | Minecraft 1.12.2 client path and SHA-256; also checked against the metadata's SHA-1 |
| `serverInstall`, `serverArgsSha256` | Cleanroom profiles: existing installed server root and the hash of its Cleanroom `win_args.txt` |
| `serverJar` | Forge profiles: the vanilla 1.12.2 server JAR path and SHA-256. The Forge server runs from Forge's library list plus this JAR, which carries its own libraries |
| `assets` | Existing assets root containing `indexes/1.12.json` and `objects/` |
| `mods` | Exact JAR path, SHA-256 and `sides` (`client`, `server`, or both) |
| `files` | Exact configuration, script or bundle inputs: source `path`, SHA-256 and relative `target` |
| `protectedRoots` | Owner reference packs and other directories that must never overlap the runtime |
| `player`, `heapMiB` | Optional local test name and heap limit. Defaults are `RuntimeTester` and 2048 MiB. Both argument files use this limit. Follow [per-process authorization](../../procedures/isolated-cleanroom-validation.md#selection-and-authorization) before increasing it. |
| `clientQueryResult` | Optional answer to Forge's startup questions on the client: `cancel` (default), `confirm`, or `none` for no answer, so Forge shows its question screen. The server always cancels |
| `hideChatHistory` | Optional `true` to write `B:hideChatHistory=true` into the generated `devtool.cfg`, so the chat history is hidden in play and in the chat screen (Toolkit 1.10.0 and later; an older Toolkit ignores the key). Default `false`: the chat shows as usual. Set it when the owner prefers it; leave it off for a card about chat lines |
| `leaveMouseAlone` | Optional `false` for a test of a mod that reads the real mouse itself. Default `true`: the tool writes `B:leaveMouseAlone=true` into the generated `devtool.cfg`, so the game does not move, hide or hold the user's mouse (Toolkit 1.15.0 and later; an older Toolkit ignores the key) |
| `allowedCommands` | Optional list of up to 32 names of other mods' commands that both inboxes may run as a request (Toolkit 1.16.0 and later). Written as `S:allowedCommands` into both generated `devtool.cfg` files; without it the list stays empty. Each name needs the owner's approval, see [Command Inbox](../../guidelines/agent-diagnostics-toolkit.md#command-inbox) |
| `clientViewDistance`, `serverViewDistance` | Optional chunks of land the client shows (2 to 32, default 6) and the server sends (3 to 32, default 4). A client on the server sees no farther than the smaller one, and in single player the client's value counts for both. Raise both for pictures of land or large buildings, and only as far as the test needs: the land grows with the square of the distance, and more of it takes more memory and time. The client's value is written once, at preparation; the server's at every start. Recorded as `viewDistance` in `runtime.json` and kept by a refresh, so another distance needs a freshly prepared runtime. Within a session, Toolkit 1.17.0 and later changes the client's with `client distance` |
| `world` | Optional `{"type": ..., "modded": ..., "seed": ...}` for the world the dedicated server creates. `type` is `FLAT` (default, the flat test world), `DEFAULT`, `LARGEBIOMES` or `AMPLIFIED`; `seed` is a whole JSON number in the signed 64-bit range, and without it Minecraft picks a random seed. For a world type that a mod registers, give its name as `type` and add `"modded": true`, for example `{"type": "BIOMESOP", "modded": true}`. Other types (such as `CUSTOMIZED`, or a mod's type without `modded`), seeds written as text and other fields are refused, because Minecraft silently uses `DEFAULT` for a type name it does not know. For the same reason, every session with a mod's type reads the type of the world from its saved `level.dat` and fails when it is another one: before the start for a world that exists, at the end for a new one. A profile without `world` keeps the flat world. The choice is part of the prepared runtime, not of a session plan, because the world is created once and kept across sessions: it is recorded in `runtime.json`, kept by a refresh, and a different world needs a freshly prepared runtime |
| `jvmArgs` | Optional list of up to 16 Java system properties for both sides, each `-Dname=value` without spaces or quotes, for a diagnostic switch that a loader or mod reads. The tool only passes the property; whether the game acts on it is for the check to show (on Cleanroom 0.7.14-alpha, `-Dmixin.debug.export=true` reached the JVM but wrote no `.mixin.out` export). Other JVM options are refused, and so are the properties the tool sets itself (`file.encoding`, `java.library.path`, `fml.queryResult`), `fml.coreMods.load`, and every name in a namespace that could move files, load unpinned native code, open a listener, change the console encoding or route network traffic (`java.`, `javax.`, `jdk.`, `sun.`, `com.sun.`, `user.`, `file.`, `native.`, `os.`, `stdout.`, `stderr.`, `org.lwjgl.`, `jna.`, `jnidispatch.`, `net.java.games.`, `log4j`, `minecraft.`, `http.`, `https.`, `ftp.`, `socksProxy`, `socksNonProxy`, `networkaddress.`) |

The importer resolves every input before creating `<workspace>/runtime/<name>`. The workspace must already exist. It copies rather than links inputs, preserves Maven layout, records hashes and writes safe local test defaults. Existing runtime names are refused. A copy failure leaves a `preparing.json` marker and cannot be launched; retain it for diagnosis and use a new name after correcting the input.

The generated defaults are a disposable flat dedicated-server world (or the profile's `world`), creative mode, two-player limit, a view distance of four chunks (or the profile's `serverViewDistance`), loopback binding, RCON/query disabled, FML missing-registry questions cancelled, and separate log/config/world directories. The server always launches with `-Dfml.queryResult=cancel`. The client does too by default, so a missing-blocks or missing-registry question is answered before any screen shows; a test of that screen or of a Toolkit `open ... onQuestion=` step needs `clientQueryResult` set to `none` in a new profile. Client defaults are windowed 960 by 540, 60 FPS, a render distance of six chunks (or the profile's `clientViewDistance`), muted sound and no focus-loss pause. Test audio and subjective behavior separately when needed. The tool owns `devtool.cfg`: it turns on the client actions, the request channel and the inbox, and `client.dismissTutorial` so the tutorial hints never cover a test or a screenshot (read by Toolkit 1.9.0 and later; with an older Toolkit the hints can still show), `client.leaveMouseAlone` unless the profile turns it off, and `client.hideChatHistory` when the profile sets `hideChatHistory`. Other inputs may target `client/config/`, `server/config/`, or their `scripts/` folders. It rejects imported channel files and local-join proofs. Mod/config selection is not inferred from filenames or copied wholesale from a reference pack.

From the workflow repository root, using absolute paths for these placeholders:

```powershell
py -3 ./tools/cleanroom-runtime/runtime.py prepare --profile C:/work/example/workspace/runtime-profile.json --workspace C:/work/example/workspace --name campaign-a
```

`runtime.py` puts its own folder first on the import path, so every command also runs under Python's isolated mode (`py -3 -I ./tools/cleanroom-runtime/runtime.py ...`).

The manifest pins input files and allows only declared `ContainedDeps` extracted from selected mod JARs into `mods/1.12.2`, with their embedded hashes. As Forge does, it reads a declared name at the JAR root and otherwise under `META-INF/libraries/`; a declared name in neither place fails preparation and names the JAR. Cleanroom may also write the declared LLibrary core 1.0.11-1.12.2 at its exact Maven path under `mods/memory_repo`. The same embedded hash is required there. Extra or changed JARs fail before another launch. `config` and `scripts` are copied into each launch's evidence; the game may legitimately rewrite them.

## Refresh the project JAR

Use the same prepared root for successive builds of a project JAR with the same filename, sides and embedded dependencies. Give the tool the previous pin from the approved inventory and the new pin from the independently identified build. Select only a project-owned runtime that has finished its sessions and is exclusively managed by this runner.

```powershell
py -3 ./tools/cleanroom-runtime/runtime.py refresh --root C:/work/example/workspace/runtime/campaign-a --jar C:/work/example/build/libs/example.jar --from-sha256 <previous-sha256> --sha256 <candidate-sha256>
```

Refresh takes the session lock, verifies the previous inventory, checks for running Java processes referencing the directory, and copies the candidate onto exactly its prepared sides. Its unique `evidence/refresh-*/` directory retains the old JAR, previous metadata and the change record. After successful verification it publishes updated runtime and profile pins. Settings, worlds and prior session outputs stay in place. Restore the planned starting state and run the next bounded session with fresh evidence.

A failed preflight leaves the installed inputs intact. An interrupted installation retains `preparing.json` and refuses launches and further refreshes. Preserve its evidence, including the previous JAR, and prepare a fresh root from the intended pinned inputs. Apply the usual ownership checks to any stale lock. Keep the incomplete directory for the cleanup review.

### Loader-Provided Mod Ids

Cleanroom supplies some mod ids itself, with no JAR in `mods`. Run the [mod JAR dependency check](../mod-jar/README.md#check) on each side. It detects reviewed loader builds from the prepared runtime. On 0.7.21-alpha it recognizes the conditional FermiumBooter API when a verified consumer activates it. For older or unlisted builds use the observed IDs below and add verified versions with `id@version` for ranged requirements. Cleanroom 0.7.14-alpha provides `cleanroom`, `mixinbooter` and `fermiumbooter`:

```powershell
./tools/mod-jar/mod-jar.cmd check -Folder C:/work/example/workspace/runtime/campaign-a/client/mods -Provided cleanroom,mixinbooter,fermiumbooter
```

Cleanroom 0.7.17-alpha names `cleanroom`, `mixinbooter`, `cleanmix` and `configanytime` in its join line with no JAR in `mods` (observed 2026-12-02, Java 25.0.3, Agent Test Toolkit 1.11.0). `fermiumbooter` is not in that line. Check the exact mod set for conditional providers before declaring them.

Cleanroom 0.7.18-alpha names `cleanroom`, `mixinbooter` (`12.6`), `cleanmix` (`0.10.0`), `configanytime` (`3.0`) and `fermiumbooter` (`1.6.6`) in its join line with no JAR in `mods` (observed 2026-12-07 and 2026-12-13, Java 25.0.3, Agent Test Toolkit 1.12.0). A separate `FermiumBooter` JAR copied from a reference pack stops the server with `DuplicateModsFoundException`; pass `-Provided cleanroom,mixinbooter@12.6,cleanmix@0.10.0,configanytime@3.0,fermiumbooter@1.6.6` for that observed set.

Cleanroom 0.7.19-alpha names `cleanroom`, `mixinbooter` (`12.6`), `cleanmix` (`0.10.0`), `configanytime` (`3.0`) and `fermiumbooter` (`1.7.0`) in its join line with no JAR in `mods` (observed 2026-12-09, Java 25.0.3, Agent Test Toolkit 1.12.0). Do not copy a separate `FermiumBooter` JAR from a reference pack into `mods` on 0.7.19-alpha; pass `-Provided cleanroom,mixinbooter@12.6,cleanmix@0.10.0,configanytime@3.0,fermiumbooter@1.7.0` for that observed set. Note also that the Cleanroom 0.7.19-alpha server installer CLI uses `server --no-gui --yes --version <ver> -d .` rather than `--installServer`.

A list that leaves one out lets a separate JAR of that mod pass the check, and the game then stops at launch on the duplicate. Standard Forge provides only `minecraft`, `mcp`, `FML` and `forge`; MixinBooter is a separate JAR there. For another Cleanroom version, read the list again from a log of that runtime that entered a world: the ids in `Client attempting to join with <n> mods : ...` that no JAR in its `mods` folder supplies. For a version with no recorded list, make that first launch with a minimal profile (the toolkit and no jars copied from a reference pack), read the list, and only then add reference-pack jars. Reading the universal jar is not enough: MixinBooter registers its id from a loading plugin, which `mod-jar info` does not see.

## Run A Session

A session file is schema 1 with `steps`, `timeoutSeconds` (default 600, maximum 7200), `stopSeconds` (default 30, maximum 180), optional `port` (zero chooses an available loopback port), and optional `player`. `player` (1 to 16 letters, digits or `_`) plays this session's client under another local name: the client gets a copy of the verified arguments with only the `--username` value changed, kept as `client-session.args` in the launch evidence, and the server's `ops.json` and `{player}` use the same name. A second player on the same server world is a second session with its own `player`, not a second prepared runtime. One session owns at most one server and one client. `allowInterruptionTest` must be explicitly true for a deliberate process interruption.

```powershell
py -3 ./tools/cleanroom-runtime/runtime.py run --root C:/work/example/workspace/runtime/campaign-a --plan C:/work/example/workspace/session.json
```

Each server `start` rewrites `server/server.properties`, including the profile's world type and seed. Minecraft reads those only when it creates the world folder `server/runtime-test`. An existing world, from an earlier launch or a `level.dat` placed there before the first server start, keeps the seed and type stored in its own `level.dat`; the tool never writes into the world folder. The `server-configured` event in `events.json` records the world settings, `existingWorld`, and for an existing world its `levelDatSha256`, so the evidence shows which world a session used.

Every command of this tool waits while another project has a [quiet time](../quiet-time/README.md) for a measurement. It prints `waiting, not broken` to the error output, and the session deadline counts from the start. When another project waits for the end of a running session, that session prints `this job is in the way` there.

When the recorded Java launch path needs `host-run`, use its finite-command wrapper. A session started from the agent's own shell that stops after post-init with `failed to create a child event loop` or `UnixDomainSockets ... Invalid argument: connect` hit the loopback restriction: run it again through `host-run`. On Windows call `py -3`, not `python`, which may be the Microsoft Store alias. Choose its timeout above the session deadline plus four times `stopSeconds` and another 20 seconds for both cleanup paths. Quote paths with spaces according to [Host Run](../host-run/README.md#quoting).

```powershell
./tools/host-run/host-run.cmd run -WorkingDirectory tools/cleanroom-runtime -Command "py -3 runtime.py run --root C:/work/example/workspace/runtime/campaign-a --plan C:/work/example/workspace/session.json" -TimeoutSeconds 1200 -Label cleanroom-tests -TailLines 20
```

| Action | Fields and success condition |
| --- | --- |
| `start` | `side`; waits for a live server's Done marker or this client's fresh Toolkit channel timestamp. Optionally stage a pinned server `configFixture` or client `resourcePack` for this launch. Optional `window` on a client: `behind` or `front`, see [The client window](#the-client-window) |
| `stop` | `side`; sends server `stop` or the appropriate Toolkit client quit and requires exit zero. A client channel `quit` refused `busy` (a world join still running) is retried, see [Client stop during a join](#client-stop-during-a-join) |
| `console` | Server `side`, one-line `text`, `contains`; requires that marker in output produced after the command |
| `bundle` | Server `side`, `name`; runs the bundle from the server console, waits for its new result file and requires zero failed commands. The bundle definition needs `"result": true`, because the Toolkit writes no result file without it; a bundle that ends without one fails the step after a few seconds, with this reason. For a bundle with expected failures use `console` with a last `devtool mark` as `contains`, and read the records |
| `request` | `side`, `text`, optional `channel` (`inbox` or `client-inbox`); checks request identity and `outcome` |
| `screenshot` | Inbox sender `side`; waits for a unique image and its client's saved record; inspect the image afterward |
| `pair` | After server readiness, before client start. With `"returning": true`, re-pairs an existing owned client with a server launched after it, after the Toolkit confirms the client's disconnected screen |
| `waitLog` | `side`, `contains`; waits for a marker in this process's console log |
| `ownerWait` | `side`, `contains` (a Toolkit mark label: 4 to 128 letters, digits, `_`, `.` or `-`); holds the session while the owner works, until this process's console log shows a Toolkit `[MARK]` line with exactly that label, written after the step began. Ordinary log or chat lines that contain the word do not count. It takes no `timeout`: only the mark, the session deadline or an exited process ends it, so an owner pause never runs the teardown early. The agent releases it when the owner reports the card done, or, for a hold placed before a timed owner step, when the owner reports being ready ([Card-Writing Rules](../../guidelines/manual-validation.md#card-writing-rules)), with a bundle that runs `devtool mark <label>`, sent through the server inbox (`tools/devtool-inbox` `send`); that request and its answer appear in the launch's `after` snapshot of `config/`, not in `events.json`. Validated on the dedicated server side; the client side applies where the marks reach the client's console (single player) and is not yet validated in a game |
| `expectExit` | `side`, optional `code` (default zero); waits for the exact child to exit |
| `interrupt` | `side`; deliberately terminates this session's child when interruption testing is enabled; follow with `stop` to archive it |

For an interactive owner showcase or playtest session (dropping the owner straight into a prepared world with items and dummies without writing an ad-hoc launcher), use a normal session plan with `start` (server), `pair`, `start` (client), `request` (`connect 127.0.0.1:{port}` on `client-inbox`), `request` (`run <showcase_bundle>` on server `inbox`), `expectExit` on `client` (`code: 0`, with `timeoutSeconds` sized for the playtest), and `stop` (server). Set `hideChatHistory: false` in the profile so in-game chat stays visible.

### The client window

A client's window opens behind the user's other windows and does not take the keyboard. A plan with an `ownerWait` step opens it in front, because an owner takes part. `"window": "front"` or `"behind"` on the client `start` overrides both. Give `front` to an owner session that has no `ownerWait` step, such as the showcase above, and to a test of what the game does when its window has the focus.

Cleanroom's window library is told not to activate the window. Standard Forge's asks for the front itself, and Windows allows that when the user has not touched the keyboard or mouse since the launch; the tool then gives the front back to the window that had it. So with standard Forge the window can show for about a second. From the client's readiness on, the tool leaves the window alone, and the user can click it at any time. `events.json` records `window-behind`, and `window-gave-front-back` when the front was returned.

Behind other windows the game has no focus of its own: read `gameFocus` in the input records, and use `client focus gained force=true` where a held attack or a mod's own keys need it. Pictures are complete. The tool changes nothing about the mouse; `leaveMouseAlone` does.

For a development client that Gradle starts, run the helper beside it, started first:

```powershell
py -3 tools/cleanroom-runtime/game_window.py --match <mod folder>
```

It waits for a new Java process that names this text in its command line, puts that game's window at the back, returns the front if the game took it, and ends 30 seconds after the window appeared. `--timeout` and `--keep` change the two limits. It exits 1 when no window came.

### Early exit

An owned process that ends before the plan expects fails the session with its exit code. When its console log shows a Forge startup question (`StartupQuery` or `fml.queryResult`), the error says so: the profile's query result answered the question and stopped the start. Read the question in the console log. A missing support mod (Cleanroom 0.7.19-alpha needs Fugue and Scalar Legacy) or a changed world is the usual cause. When the log shows Forge's `MissingModsException`, the error says a required mod is missing; the log names it and the version it needs.

### Client stop during a join

A client stop sends `quit` to the client's own request channel first, so it needs no operator rights. A Toolkit before 1.11.0 refuses that with `inWorld` in a world; only then the stop sends `client quit` through an inbox. While the client still shows a joining screen, the Toolkit refuses that `quit` with `reason: busy`. The stop then sends `quit` again every quarter second until the Toolkit answers something else, and records each retry as a `quit-busy-retry` event (with its attempt number) beside the usual `request` events. When the join ends the answer is `done`, or `inWorld`, which takes the usual route to `client quit` through an inbox. The first `quit` and all its retries share one `stopSeconds` window, so the shutdown allowance for `host-run` stays the same. A `busy` that lasts the whole window fails the stop with a message that names the busy refusal, and the existing forced cleanup follows, which fails the session.

Agent Test Toolkit 1.13.0 answers `connect`, `open` and `create` only after the join, so a `busy` quit is rare there. Older Toolkits can answer `connect` with `done` while "Downloading terrain" still shows, so a stop right after it needs the retry.

Each step except `ownerWait` accepts `timeout` (default 120 seconds, maximum 1800, for the start of a large pack), bounded by the session deadline. Request `expect` defaults to `done`; `failed` or `refused` also requires the specific `reason`. Console text has at most 512 characters and request text 2,048 (a Toolkit before 1.16.0 refuses a request of more than 512). Request and console text support `{player}`, `{port}` and `{run}` substitutions. `{run}` is unique and expands to 24 characters. Before launch, the runner checks that successful client-inbox `create` and `open` requests fit the Toolkit limit of 32 characters after substitution. A dynamic port reserves five digits. Requests explicitly testing a refusal still go to the Toolkit.

The paired server has an explicit operator entry for the generated offline test identity, scoped to this isolated server. `pair` is required because these two game folders are separate; the client otherwise cannot prove a local join. It transfers the ephemeral proof between those folders. The returning pair records the unchanged client PID and the new server PID. Follow the returning pair with a client `connect 127.0.0.1:{port}` request and verify the fresh join and server inbox. Proof content is excluded from evidence and removed on cleanup.

### Temporary launch fixtures

- On a server `start`, use `"configFixture": {"path": "<absolute source>", "sha256": "<pin>", "target": "config/mod.cfg"}`. The target's parent directory must already exist. The runner stages one file per launch under `server/config/`, with Toolkit-managed configuration and channels reserved.
- On a client `start`, use `"resourcePack": {"path": "<absolute ZIP>", "sha256": "<pin>"}`. The ZIP has a root `pack.mcmeta` with pack format 3. The runner uses a digest-derived filename and appends it to the existing resource pack list, creating the option when necessary. Read the runtime's resource reload or a distinguishing in-game result to verify that Minecraft loaded it.
- The launch evidence retains the fixture bytes, the initial settings and the effective settings. After the process stops, the runner restores the original target or options and removes the staged fixture ZIP. If a supervisor is interrupted before restoration, use the launch's `before` snapshot and `fixture` receipt to check and restore the owned paths before reusing the runtime.

[smoke-session.json](examples/smoke-session.json) uses [smoke-bundles.json](examples/smoke-bundles.json), which must be included in both profile sides. It tests a placed block across actual process restarts, single player, local multiplayer, expected failure, screenshots, an inventory action and controlled server interruption. It is a test of the runtime facility, not proof that a project mod works. Replace or extend its steps and bundles with criterion-specific project checks.

## Ownership And Evidence

`active.lock` is acquired exclusively. A second run cannot take it, and stale locks are not stolen. Windows job ownership is assigned before each child resumes; closing or losing the supervisor's job handle terminates those children and their descendants. It does not search for or terminate other Java processes. Normal cleanup tries graceful stop; a forced cleanup makes the session fail even if all earlier assertions passed. A killed supervisor leaves a lock and possibly partial evidence, requiring inspection before reuse.

Each `evidence/<timestamp>-<unique-id>/` contains the session plan, runtime manifest, the prepared profile and both launch argument files (so the active `jvmArgs` are on record), tool source snapshot, events, per-launch console logs, before/after configuration and diagnostic snapshots, Toolkit results and screenshots. Older channel files (`inbox`, `client-inbox` and `server-inbox`) are moved into that launch's evidence before a new process starts, so they cannot supply readiness or answers.

Screenshots, crash reports and Toolkit result files stay in the game folder, so a runtime with many launches would copy the same files again each time. Each one is copied once, into the evidence of the launch that first held it. `kept-outputs.json` in every launch's evidence folder lists all of them, with the place of each copy. Saves remain in the isolated runtime. The tool does not delete worlds, old runs or caches automatically.

Exit zero means preparation succeeded or every session step and shutdown succeeded. Exit one means failure. A session normally records `result.json`, including cleanup failures; abrupt supervisor death may leave no final result and must not be called a pass. Read the errors and relevant logs. The tool does not mechanically classify every warning printed by mods.

## Retire A Runtime

`retire` removes one stopped runtime that this tool prepared, once its owning evidence pack holds its evidence. It is the command for [Retiring completed runtimes](../../procedures/cleanup-validation-workspace.md#retiring-completed-runtimes). Run `plan` first: it does every check and prints what `apply` would remove, and it writes nothing. Then run the same command with `apply`:

```powershell
py -3 -I ./tools/cleanroom-runtime/runtime.py retire plan --root C:/work/example/workspace/runtime/campaign-a --pack C:/work/example/workspace/validation/campaigns/campaign-a/manifest.json --records C:/work/example/workspace/validation/staging/campaign-a/retired-runtimes --log C:/work/example/workspace/validation/cleanup/2026-12-14-campaign-a-retirement.md --reason "Campaign A done; evidence in its pack"
```

| Option | Meaning |
| --- | --- |
| `plan` or `apply` | Check only, or check and remove |
| `--root` | The runtime folder, `<workspace>/runtime/<name>` as `prepare` made it |
| `--pack` | The owning evidence pack's `manifest.json`. Leave it out only for a runtime that holds no session evidence (one never launched) |
| `--records` | Folder that keeps `<name>/runtime.json` and `<name>/profile.json` after the removal |
| `--log` | Retirement log file. `apply` appends one entry to it and creates it when missing |
| `--reason` | One line for the log: why the runtime can go |
| `--sha256` | Optional: the `runtime.json` SHA-256 recorded at its `prepare`, so a different runtime cannot pass |

Both modes refuse, and remove nothing, when any check fails:

- The folder is a `runtime/<name>` folder with this tool's `runtime.json` and `profile.json`, and the manifest names this folder (not a moved copy). With `--sha256`, `runtime.json` has exactly that hash.
- There is no `active.lock` and no `preparing.json`.
- There is no reparse point (link or junction) on the path or anywhere under the folder, and no hard-linked file.
- No running process names the folder in its command line or executable path (read from `Win32_Process`). The process that runs `retire` and its callers, such as `host-run`, are left out because they name the folder to start it. A `java.exe` or `javaw.exe` whose command line cannot be read also refuses, but only after five readings a second apart: Windows gives no command line for a moment while a program starts or ends. The check stops nothing.
- The pack's `manifest.json` matches its `manifest.sha256`. Every `retainedPath` in it stays inside the pack folder: no `..`, absolute path, drive, backslash or link that leads out, checked even when the evidence-pack tool is absent. The pack holds a byte-equal copy of the runtime's `runtime.json` and, in the same folder, every file under the runtime's `evidence/`, equal by size and SHA-256 both in the manifest and in the retained file itself. A campaign pack usually keeps them under `runtime/<name>/`.
- When `tools/evidence-pack` is in its usual place beside this tool, its `verify` passes on the pack.
- The pack, the records folder and the log are all outside the runtime folder, the records folder and the log are outside the pack folder, and no different `runtime.json` or `profile.json` is already kept under the records folder.
- The log is a file or does not exist yet, and its folder exists or can be created. `plan` judges this without writing; `apply` creates the folder and proves a write there before it copies or removes anything.

`apply` checks that the folder is this tool's runtime before it writes its own `active.lock` there, and holds that lock from its checks to the removal, so no session or refresh can start in between. It then copies `runtime.json` and `profile.json` to the records folder through a temporary file renamed into place, so a failed copy leaves no partial record, and reads them back. It removes every file and folder of the runtime (read-only files too), reading each entry just before it removes or enters it: a link or junction that appeared after the checks stops the removal there, and is neither entered nor removed. It then runs the pack's `verify` again. Its log entry gives the path, the reason, the files and bytes removed, the `runtime.json` SHA-256, where the pack keeps the evidence and both verification results. When the evidence-pack tool is not beside this one, the result and the log say that the pack was not verified, so verify it by hand. A pack that no longer verifies after the removal makes the command fail; the log records it. A removal that stops partway logs an incomplete entry and leaves `active.lock` in the folder for inspection. When the log entry cannot be written after the removal, the command says on stderr and in its result (`logError`) that the runtime was removed but the entry is missing, and fails; add the entry by hand. Exit zero means `plan` found every check passed, or `apply` removed the runtime with no failed verification; exit one means a refusal or a failure.

World saves, logs and configurations outside `evidence/` go with the runtime. Copy anything there that a later step needs into the pack or the staging folder first. `retire` never touches a folder without this tool's manifest, such as a development client folder. Those stay under the procedure's rules.

### Retire a batch

Prefer `retire-batch` for 2 to 64 eligible sibling installations with **one sealed owning pack**. Pass each exact root separately. Use the same records, log and reason rules as single retirement. Example from the checkout root, with project-specific paths substituted before use.

```powershell
$group = @('--root','C:/work/example/workspace/runtime/campaign-a','--root','C:/work/example/workspace/runtime/campaign-b',
           '--pack','C:/work/example/workspace/validation/campaigns/checks/manifest.json',
           '--records','C:/work/example/workspace/validation/staging/checks/retired-runtimes',
           '--log','C:/work/example/workspace/validation/cleanup/checks-retirement.md',
           '--reason','Comparison finished and evidence verified')
py -3 -I -B ./tools/cleanroom-runtime/runtime.py retire-batch plan @group
```

Inspect every path and pack identity, recovery inputs, dependency decisions and `planSha256`. Only then use `retire-batch apply @group --plan-sha256 <digest>` with the exact same arguments. Plan verifies the whole pack once. Apply takes all installation locks, repeats preflight and checks the preview digest before deletion. It verifies the whole pack before and after the group. Each member still gets a process check, lock and inventory checks, matching retained manifest and evidence bytes, preserved records and an individual log entry.

A batch stops on error. Completed removals stay removed. Read the individual entries and final verification line. Treat a missing or failed final verification as unresolved. Recheck the pack and remaining roots before a new plan. Inspect interrupted removals and locks manually. Keep the single command for one installation or an unused installation without a pack.

## Tests

See the [validation record](VALIDATION.md) for the tested runtime profile, actual game results and limits.

```powershell
py -3 -m unittest discover -s ./tools/cleanroom-runtime/tests -v
```

These tests use disposable source/cache fixtures and real small Python child processes. They check copying and hash boundaries, standard Forge profiles (launch entry points, the native placeholder skip, server and client JAR identity, refused Cleanroom fields, a library that resolves to no pinned JAR), the Java version checks, and the Java 8 command line with its length limit, the client and server `fml.queryResult` arguments, `jvmArgs` limits, the `world` values and the server settings written from them (including an existing world left alone), the entry script under `-I`, the generated Toolkit settings, `ownerWait` release only on a fresh marker, a console bundle that passes on its result file, fails on a failed command, and stops with the reason when it ends without that file, references and reparse points, declared embedded dependencies, protocol freshness and identity, ports, ownership, deadlines, early exits, graceful/forced cleanup (including a `busy` client quit right after a connect that is retried until the join ends, and one that never clears and ends in the forced cleanup) and Windows job behavior, including abrupt supervisor termination. The `retire` tests build temporary runtimes and packs, run the real evidence-pack `verify`, and cover a plan then an apply, a never-launched runtime without a pack, and each refusal: no pack for a runtime with evidence, a moved manifest, a missing profile, a different recorded hash, an existing lock or preparation marker, a running process that names the folder, a junction, a pack without the runtime's `runtime.json`, a missing evidence file, changed retained bytes, a changed pack manifest, a failed `verify`, conflicting records, a log inside the runtime, records or a log inside the pack, a retained path that leads out of the pack, a log folder that cannot be created and no lock written into an unidentified folder. They also make a junction appear after the checks, during the pack `verify` and just before the removal, and show that nothing outside the runtime is deleted; and they show that a failed records copy leaves no partial record and that a log write failing after the removal fails the command with a clear message. They cannot establish Minecraft loading, rendering, networking or a mod's behavior; use the actual smoke session and project scenarios for those boundaries.
