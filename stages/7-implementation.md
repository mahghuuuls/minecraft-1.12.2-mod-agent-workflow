# Implementation

For agent-executable packaged Cleanroom checks selected by the approved verification plan, follow [Isolated Cleanroom Validation](../procedures/isolated-cleanroom-validation.md). Choose [the smallest compatible installation](../tools/cleanroom-runtime/README.md#choosing-a-runtime) after checking whether a prior runtime can be reused or refreshed. Use [disk budgets and queues](../tools/cleanroom-runtime/README.md#disk-budgets-and-queues) across validation campaigns, including parallel agents and evidence capture. Preserve this stage's issue criteria, evidence labels and review checkpoints. The dedicated-server development instructions below govern the development runtime; the isolated runner has its own console and separate game directories.

## Purpose

Implement the approved plan one issue at a time while continuously verifying that each increment satisfies its requirements and follows the approved architecture.

Implementation includes coding, testing, in-game verification, defect correction, independent review, and commit checkpoints after completed increments.

## Main Question

> Does each planned increment work correctly?

## Required Input

- `workspace/documentation/project-status.md`
- `<artifact-root>/implementation-plan.md`
- The selected issue under `<artifact-root>/issues/`
- The requirements and architecture references named by that issue
- The active project under `workspace/project/<project_directory_name>/`
- `guidelines/coding-standards.md`, which governs how the code is written and what counts as verification in this stage
- `guidelines/manual-validation.md` when the issue includes owner-assisted runtime checks
- `guidelines/agent-diagnostics-toolkit.md` when Project Setup selected the toolkit
- `guidelines/agent-structure-toolkit.md` when the issue creates or changes a structure
- `guidelines/minecraft-pixel-art.md` when the issue creates or materially revises pixel-art assets
- `guidelines/animation-and-effects.md` when the issue creates or materially revises custom player animation, effects, or their sounds
- `guidelines/custom-screens.md` when the issue adds or materially changes a screen the mod draws itself
- `tools/evidence-pack/README.md` when the issue or campaign plans a retained evidence pack
- `tools/session-log/README.md` when a validation session or campaign leaves runtime logs the agent must read
- `tools/devtool-inbox/README.md` when the agent starts toolkit bundles through the command inbox
- `tools/mod-jar/README.md` when a session loads jars copied from another instance or an issue names another mod's item ids
- `tools/modelpreview/README.md` when the issue creates or materially revises a block model JSON with its own elements
- `tools/save-scan/README.md` when a check must find an entity in a stopped save, or prove it is gone
- `tools/quiet-time/README.md` when an issue needs a timed measurement
- `tools/instance-reset/README.md` when a campaign borrows the shared test instance
- `procedures/cross-project-agent-consultation.md` when implementation exposes an owner-authorized API-provider/API-consumer question that approved artifacts and source inspection cannot settle
- `procedures/independent-review-brief.md` when an issue reaches **Review** or a campaign's evidence goes to its follow-up review
- `procedures/close-campaign.md` when the last card of an owner-assisted validation campaign has a result

## Objectives

For each implementation issue:

- Implement the defined behavior
- Follow the approved architecture
- Satisfy the acceptance criteria
- Run appropriate automated checks
- Verify behavior inside Minecraft where necessary
- Check client and dedicated-server behavior where relevant
- Validate technical uncertainties assigned to the issue
- Record completion evidence, labelling each claim observed, inspected, or inferred
- Record accepted validation waivers when the owner skips or owns a check
- Obtain an independent review
- Correct legitimate review findings
- Create, inspect, and obtain owner selection of pixel-art candidates when the issue includes artwork
- Resolve the commit checkpoint after the issue is Done under the routine Git policy in `guidelines/collaboration-guidelines.md`

## In Scope

- Production code
- Resources and configuration files
- Automated tests where practical
- Build and compilation checks
- Development-client verification
- Dedicated-server verification when assigned or required by approved issue evidence
- Multiplayer verification when assigned or required by approved issue evidence
- Compatibility verification when assigned or required by approved issue evidence
- Performance measurements
- Logging and diagnostic improvements
- Defect correction
- Refactoring directly related to the issue
- Proportionate local design improvements authorized by the Strategic Modification rules in `guidelines/coding-standards.md`
- Independent implementation and architecture review
- Updating issue status and completion evidence
- Commit checkpoint preparation after completed issues
- Accepted validation waiver recording
- Explicitly approved architecture updates

## Out of Scope

Do not:

- Add unapproved features
- Expand the issue beyond its defined scope
- Silently reinterpret requirements
- Silently change the architecture
- Perform unrelated refactoring
- Add speculative abstractions for hypothetical future needs
- Prepare the final README, changelog, icon, or distribution-platform page
- Publish or release the mod
- Perform maintenance work outside the current project scope

If implementation exposes a problem in an approved document, use [Backward Transitions](../guidelines/process-control.md#backward-transitions). Correct it at the owning stage and return automatically within existing authorization.

## Desired AI Behavior

Act as a focused implementation agent.

- Work on one Ready issue at a time.
- Confirm that all blocking issues are Done before starting, except for the exact **Awaiting Validation** predecessor allowed by an approved validation campaign.
- Read the issue and its referenced requirements and architecture sections.
- Read and apply the Complexity Management and Strategic Modification rules in `guidelines/coding-standards.md` before structural work.
- Inspect the existing codebase before making changes.
- Inspect approved dependency source references when the issue or architecture depends on them.
- When an issue adds or changes a mod dependency, keep exact artifact selection in development/build resolution and apply the canonical minimum-only policy to source and processed shipping metadata.
- Use Cross-Project Agent Consultation only as a bounded evidence exchange. It cannot approve a newly discovered requirement, architecture change, dependency policy, or implementation expansion; use the normal backward transition when the exchange exposes one.
- For a pixel-art asset issue, read `guidelines/minecraft-pixel-art.md`, confirm that its brief and reference decision are approved, and keep unapproved candidates in the issue's artwork workspace rather than the mod repository.
- Preserve existing project conventions unless an approved decision requires otherwise.
- Apply the approved Existing-Code Design Fit target when one applies and follow the Strategic Modification rules; do not use diff size as a substitute for design quality.
- For a complexity-bearing issue, establish the approved interface and authoritative knowledge owner before filling in implementation details.
- Do not introduce shallow wrappers, duplicated policy, pass-through layers, or caller-managed lifecycle ordering unless the approved issue or architecture names the concrete constraint that requires them.
- Use the local-improvement authority and revision boundary in `guidelines/coding-standards.md`. Do not treat prior architecture approval as a reason to preserve a newly exposed design defect.
- Keep the change limited to the issue's scope.
- Use existing libraries and architectural components as documented.
- Avoid duplicating functionality already present in the project or its dependencies.
- Treat dependency source checkouts under `workspace/dependencies/` as read-only references. Do not modify them or copy code from them unless the owner explicitly approves that work and licensing has been checked.
- Run fast feedback checks throughout implementation.
- Use test-first development for isolated logic when it provides clear value.
- For a reproduced defect, establish the planned regression check before applying the correction when practical, record its pre-correction failure, and retain the check after it passes. If that order is impractical or unsafe, perform the planned controlled sensitivity demonstration or record the approved runtime fallback and its limitation.
- Never weaken an assertion, avoid the failing boundary, or replace the original reproducer merely to make a regression check pass.
- Do not force TDD onto behavior that can only be meaningfully verified inside Minecraft.
- Perform the verification defined by the issue.
- Before asking the owner to perform a manual check, confirm that the issue's planned observability mechanism is implemented and usable. Do not substitute indirect inference when the plan requires authoritative logs, commands, counters, or equivalent diagnostics.
- Present owner-assisted checks using the session map and test cards in `guidelines/manual-validation.md`.
- When the toolkit is selected, verify the pinned artifact and live capabilities, write the approved bundles, and inspect bundle completion and structured records instead of asking the owner to relay setup commands or log text.
- After the owner performs a manual action, inspect agent-accessible current and rotated logs directly. Ask the owner for log content only when the runtime is external, the files are unavailable, or direct inspection fails. Use `tools/session-log/session-log.cmd` to find each launch across `latest.log` and the rotated files and to slice the toolkit records and log lines between two marks or around one bundle run; cite what was read by file and line.
- Keep diagnostic work within the approved issue or its declared prerequisite. If required observability is missing from the plan, treat it as a Planning Problem rather than silently expanding the issue or sending an unreliable test recipe.
- Treat compilation as necessary but not sufficient evidence that behavior works.
- Check dedicated-server safety whenever client-only code is involved and the check is assigned or practical.
- Record accepted validation waivers instead of repeatedly pushing owner-managed or declined checks.
- Record failures honestly rather than declaring completion based on assumptions.
- Stop and report when requirements, architecture, or feasibility assumptions are invalidated.
- Do not make product or architectural decisions without approval.
- Record completion evidence in the issue file.
- When an issue adds or changes player-facing text (item names, tooltips, journal or book text, effect names, death messages) or crafting recipes, present the strings and the recipe list in chat as one short packet at the issue's checkpoint, before the campaign that shows them in game. Neither the agent nor the harness can judge the owner's taste; the packet replaces discovering it mid-session and revising under a running game.
- When an issue changes a number that has a machine-readable source under Stage 3's Numeric Design Data rule, change the source file first and regenerate or re-check every derived view (requirement text, balance documents, public pages, tests) in the same issue. A number that lives in two places is a drift waiting for the next review to find.
- Use the planned evidence pack as the single source of volatile test totals, hashes, sizes, and retained-file identities. Record claim-specific interpretations in issue prose instead of copying the same changing values into several current-state documents.
- Move the issue to Review only after implementation verification succeeds or accepted waivers are recorded.
- Do not mark the issue Done until independent review is complete or an eligible review limitation is explicitly accepted.
- After marking an issue Done, resolve its commit checkpoint under `guidelines/collaboration-guidelines.md`. For an approved validation campaign, wait until every included issue is Done and resolve the campaign's batch checkpoint instead.
- Do not ask for routine commit/push permission under the automatic policy. Owner restrictions and all verification/review gates still apply.

Required review-agent initiation follows `guidelines/collaboration-guidelines.md#required-read-only-review-agents`. This stage owns review readiness, scope, evidence and disposition; do not add a separate review-agent permission checkpoint.

At the start of Implementation and on resume, inspect the Implementation Plan and `project-status.md` for the approved issue scope and owner restrictions. Apply [Implementation Approval For Named Issues](../guidelines/process-control.md#implementation-approval-for-named-issues) and read the [AFK override](../guidelines/process-control.md#implementation-review-cadence-and-afk-mode) in the ledger when selecting work. Check for [open corrections](../guidelines/process-control.md#resuming-a-correction) even when the ledger currently names an earlier stage. Resolve any other disagreement between the records before relying on the approval.

The agent may make ordinary implementation decisions that remain within the approved architecture. This includes the proportionate local design improvements authorized by `guidelines/coding-standards.md`, even when they touch multiple related methods or classes inside one approved responsibility. Decisions that alter component responsibilities, dependency directions, public behavior, or project scope require explicit approval.

## Pixel-Art Asset Issues

When an issue creates or materially revises pixel art:

1. Confirm that the Pixel-Art Asset section is complete and approved. If basic art direction is missing, stop and handle it as a Planning Problem instead of improvising or prompting midway through a Ready issue.
2. Use `tools/pixelart/pixelart.cmd` with `-Review` to render exact-grid PNGs and their inspection views in the approved candidate workspace.
3. For a new asset or reopened direction, create three materially different candidates. For a focused correction after owner selection, revise only the selected direction unless the owner reopens the concept decision.
4. When generated exploration or a composition reference established the approved direction, compare each exact-grid reconstruction against the issue's two or three defining composition invariants before treating it as a candidate.
5. Open and inspect every rendered PNG. Apply the actual-size, high-zoom, transparency, composition-fidelity, and use-specific checks in `guidelines/minecraft-pixel-art.md`.
6. For a texture that a `block/cross` model shows (a flat plant and the like), also render the model with `tools/modelpreview/modelpreview.cmd` at the `gui` view and one side view and look for mirrored copies of off-center features; the symmetry rule in `guidelines/minecraft-pixel-art.md` says when a copy is a defect.
7. Reject and replace objectively defective candidates before presenting the set. Do not silently choose among viable directions for the owner.
8. Present the passing candidates and obtain owner selection before copying a final runtime asset into the mod repository.
9. Reinspect every material revision and record the final grid, PNG, selection, composition-fidelity result, technical checks, and contextual validation as completion evidence.

An image file existing on disk is not completion evidence. The issue must establish that the exact PNG is technically valid, visually inspected, selected by the owner, and suitable in its actual Minecraft context or has an explicit accepted validation waiver.

## Block Model Issues

When an issue creates or materially revises a block model JSON with its own elements (a shape beyond the vanilla `block/cross` and cube parents):

1. Render every model and every blockstate variant that turns it with `tools/modelpreview/modelpreview.cmd`, and open the sheet. The tool checks the 1.12 format rules (coordinate range, rotation angles and axes, texture variables and files, face names) and draws the vanilla side, top, bottom, and inventory views with the vanilla face shade.
2. Inspect the views for what the game would show: a face pointing the wrong way, a texture on the wrong face or mirrored, a misplaced uv, an element that leaves the block, a rotation about the wrong origin, a wall model that does not touch its wall.
3. Render the nearest vanilla block the model will stand beside (the same material or the same kind of block) with the same `-Scale` and `-Views`; `tools/modelpreview/README.md` shows the call for a `minecraft:block/...` model. Open the two sheets side by side and compare size, proportion, and surface; `guidelines/minecraft-pixel-art.md` owns what to look for on the surface. Do this for every candidate before the owner sees it.
4. Fix and re-render before the owner sees anything. The tool report at zero errors and the inspected sheet are the agent's evidence; they do not replace the owner's look in Blockbench or in the game, which stays on the validation cards.
5. Record the final render path, the vanilla block compared and its render path, the report line, and what was inspected as completion evidence.

## Structure Issues

When an issue creates or changes a structure, follow `guidelines/agent-structure-toolkit.md` before the first blueprint or template file: its [building lessons](../guidelines/agent-structure-toolkit.md#building-lessons), its file locations and its [evidence](../guidelines/agent-structure-toolkit.md#evidence). When its use was never decided, recommend it now. Record a possible lesson in the project's feedback file when it happens.

## Feedback Strategy

Use the fastest meaningful feedback available for the behavior being implemented.

Possible feedback mechanisms include:

- Compilation
- Static analysis
- Unit tests
- Integration tests
- Development-client launch
- Test-world verification
- Dedicated-server launch
- Multiplayer testing
- Log inspection
- Compatibility testing
- Profiling and performance measurements (the mod's own timing summary for a budget; Flare, owner-run, to locate a hot spot)

Verification must match the risk. A successful build does not verify gameplay behavior, networking, rendering, entity AI, persistence, or mod compatibility.

## Validation Environment Tiers

Use the environment tiers approved in the implementation plan. Record the exact tier used and do not report evidence from one tier as proof of another. In particular:

- `runClient` may prove integrated-server behavior but does not prove a standalone dedicated-server launch.
- `runServer` does not prove client rendering or a packaged modpack installation.
- The development client and server run standard Forge. Cleanroom evidence comes from a test instance or an approved target-modpack environment that actually runs Cleanroom.
- Use the [read-only reference rules](../guidelines/project-defaults.md#read-only-modpack-references) when preparing a target-modpack test. Report which pack configuration or subset ran.
- A target modpack check does not by itself prove general compatibility with every modpack.
- External multiplayer is required only when the approved risk or behavior needs separately operated multiplayer evidence.

### Tools That Agents Use

When the product under development is a tool for AI agents, such as a command surface, a file format or an agent guide, a test by a new agent is a valid acceptance method for its usability. Give a separate agent only the public guide, the installed tool and a task, without the builder's explanations. Record the model, the task, where it got stuck, what it misread and what it delivered. Check its result yourself.

Such a test replaces an owner card only for how an agent uses the tool. Behavior in the game keeps its usual evidence, and the owner keeps the decisions about scope and release. Starting the agent needs the owner's authorization when it uses a separate paid session or account.

When preparing the last planned packaged gameplay launch in the agent-managed test instance, check whether the expected release identity and logo decision are now known. If so, include the Mods list observation and retain the evidence under [Discovery Evidence From Packaged Gameplay](../procedures/release-build-and-discovery.md#discovery-evidence-from-packaged-gameplay).

### Values Shown To Players

When a mod shows a value that Minecraft or another mod decides, such as a stat, a distance or a cooldown, seeing the value on screen does not show that it is right. Compare it with an independent measurement of what happens in the game. Reading the same attribute or method that the mod reads repeats the mod's own assumption.

For a compatibility claim, repeat the comparison with the mods in the approved scope that change that value. Another mod can keep the attribute and change its meaning. For example, vanilla Survival block reach is 0.5 less than the reach attribute, but with ReachFix the attribute total is the reach itself. A display that always subtracts 0.5 is right alone and wrong beside ReachFix. A block just inside and one just outside the shown distance reveal the error.

Record the shown value, the measured result and the mod set of the run.

### Absence Requirements

An acceptance criterion of the form *works without X*, *works when X is missing*, or *does not require X* cannot be verified in an environment that contains X. Such a check does not merely become harder there; it produces a passing result for the wrong reason. The development environment almost always contains X, because having X installed is what makes it a development environment.

Before recording evidence for a check like this:

- Name the component the criterion says must be absent.
- Confirm the environment used genuinely lacks it, rather than merely not using it.
- If it cannot lack it, raise the tier, build a separately configured environment, or record a validation waiver. Do not substitute a same-environment result.

Supporting evidence is still worth recording. Inspecting the built artifact for the attribute that makes the absence case work is legitimate, but it is *inspected* rather than *observed* and does not close the criterion on its own.

Dimension checks are risk-based. For dimension-agnostic code, inspect the relevant code path and use one representative non-Overworld runtime check when runtime confirmation is required. Do not require checks in every dimension unless the implementation or defect is dimension-specific.

### Development Dedicated Server Setup

A freshly created `runServer` environment rejects the development client's login and leaves the owner with no way to obtain test items. Prepare `run/server.properties` before requesting a dedicated-server check, or the request fails for reasons that have nothing to do with the mod.

Apply [Local Test Server EULA](../guidelines/project-defaults.md#local-test-server-eula) when preparing `eula.txt`.

- `online-mode=false`. The development client authenticates with a placeholder session that Mojang cannot verify, so the default setting refuses it as an invalid session.
- `server-port` set to the port recorded for this project in `project-setup.md` (Shared Machine in `guidelines/project-defaults.md`), so a development server of another project on the same computer does not block the launch. Shared Machine also owns the check before each launch.
- `gamemode=1` with `force-gamemode=true`. Without creative access the owner must obtain every test item by hand, which turns a short check into a scavenger hunt. The forced mode puts the player back into creative at every join, and vanilla refuses to eat food and ignores most damage in creative, so a card that eats, takes damage, or checks survival-only behavior carries its own `/gamemode survival` step after each join (in the bundle when the toolkit runs the setup), and the session map says so.
- Operator rights, when the check needs commands: with toolkit `1.7.0` or later, turn on `inbox.localJoinOperator`, so the development client's proven local join gets operator rights for the session and gives them back (Command Inbox in `guidelines/agent-diagnostics-toolkit.md`) and no one types `op`. Otherwise give them from the server console after the first join (`op <name>`, with the name exactly as the join line prints it); a card that asks the owner to type into a console says in plain words where that console is (the app's panel and tab, or the window), how to open it, where to click before typing, and which line confirms the command. Do not write an `ops.json` entry in advance: an offline-mode server derives the UUID from the exact name the client sends, which can differ in case from the singleplayer profile, so a precomputed entry misses and a later `deop` by name removes the wrong entry. Before a card that removes operator rights, make sure `ops.json` holds only the real entry.

These values suit a throwaway local development server only. `online-mode=false` disables account verification entirely. Never recommend it for a server reachable from a network, never carry it into public documentation or a packaged environment, and never apply it to a server the owner actually runs.

The development server always starts with `run/server.properties` and `eula.txt`. When `server.properties` does not exist, RetroFuturaGradle's `runServer` (checked in 2.0.3) asks on the console whether to use online mode and writes the answer into a new file before the server starts. With no console input, as under `tools/host-run`, the start then waits until the run's timeout. A file without `server-port` makes the server take the vanilla port 25565: add the port to the file, or pass `--args="--port <port> nogui"`. A criterion about a start without `server.properties` is therefore an [absence requirement](#absence-requirements): cover the missing-file branch with unit tests and record the nearest development-server state, run the built JAR on a plain Forge server, or record a waiver.

The development client and development server share one `run/` directory, including the configuration file and the logs. Two consequences follow:

- Their output interleaves in the same log files. Attribute each line by its thread, such as `[Client thread]` against `[Server thread]`, rather than assuming which side produced it.
- The second process to start rotates `latest.log` at its startup, and the first process's lines before that moment survive only in the rotated `<date>-<n>.log.gz`. Start the server first, wait for its `Done` line, then start the client; then the rotated file holds the complete server startup (mod load, diagnostics) and `latest.log` holds the interleaved session. Copy both. A client started while the server is still loading loses the server's startup evidence.
- After that, both processes write into the one `latest.log` through separate file handles, so a stretch of it can come out as NUL bytes where one side's lines were overwritten. Take the server's evidence from the console capture described below, not from `latest.log`; copy `latest.log` as soon as the client closes; and treat a client line that fell into such a stretch as not observed, saying so in the results (count the NUL bytes and give the line where they start). The lost stretch can also hold ordinary lines of the other process and no NUL bytes; look for times that jump back. Copy the client's start lines from `latest.log` right after it starts, before the server writes over them. A check for "no error in the log" holds only for the readable part.
- An optional mod that carries Mixins (loaded through MixinBooter) may load in `runClient` and still be refused by `runServer` as a duplicate mod: the mixin loader adds the jar to the class loader by its relative `.\mods\` path and FML finds it again by its absolute path. Plan checks that need such a mod on a real server for a packaged instance (tier 4 or 5) rather than the development dedicated server, and say so in the campaign map before the session.
- They read the same configuration file. A check that depends on the two sides holding different configuration requires editing that file after the server has loaded and before the client starts. Edited at any other moment, both sides load identical configuration and the check silently proves nothing while appearing to pass.

Prefer starting the development dedicated server yourself, in the background, through `tools/host-run` (`gradlew.bat runServer --no-daemon --console=plain`), with the client launch and remaining interactions assigned according to Project Setup. With the toolkit's client request channel (toolkit `1.5.0` or later, `guidelines/agent-diagnostics-toolkit.md`), the agent also connects the client to the server; otherwise the owner connects:

- The tool captures the server's console in its run folder, apart from the shared `run/logs/latest.log`; that capture is the server's evidence. Before the client starts, read the capture and confirm the server's `Done` line is there. If the capture shows no server output, rely on the shared logs instead: keep the server-first order above and copy both the rotated file and `latest.log`.
- The server has no console of its own under the tool. For console commands, start it through a small batch file `runServer-console.cmd` in the mod repository's ignored `run/` folder that passes each line of a text file on (tried with RetroFuturaGradle 2.0.3: the server answered `forge tps`, saved and ended with exit 0 after `stop`):

  ```bat
  @echo off
  type nul > "%~dp0runServer-console.txt"
  cd /d "%~dp0.."
  powershell -NoProfile -Command "Get-Content run/runServer-console.txt -Wait | ForEach-Object { $_.Trim(); if ($_.Trim() -eq 'stop') { exit } }" | gradlew.bat runServer --no-daemon --console=plain
  ```

  Append a line to `run/runServer-console.txt` for each command, without a slash, and read the answer in the capture. Send nothing before the `Done` line: `runServer` can ask a question on the console first, and it would take the line as the answer. End the server with the line `stop`. The batch file ends only after this line, so add it also when the server ended another way: after a crash, a `stop` through the command inbox, or an owner's `/stop`. Until then the job goes on, and no project can measure. Keep `runServer` in the file name: `tools/host-run` then knows that a server and its own client belong together. The rules about the EULA and the server settings above stay the same.
- Pass `-Set "JAVA_TOOL_OPTIONS=-Dfml.queryResult=confirm"` so FML answers its missing-registry-entries question itself instead of waiting for `/fml confirm`. Confirming removes those entries from the world, which can hide a forgotten jar: after `Done`, search the capture for `Using fml.queryResult`, and when it is there, name the removed entries before the owner joins.
- Operator rights persist in `run/ops.json`. Once given from a console as described above, later starts under the tool keep them. When `ops.json` lacks the real entry and the session needs commands, start the server with the batch file above, or the ordinary way in a console that accepts commands. With toolkit `1.7.0` or later and `inbox.localJoinOperator` on, the toolkit gives the development client's proven join operator rights for the session and takes them back, so the inbox needs no `ops.json` entry (`guidelines/agent-diagnostics-toolkit.md`, Command Inbox).
- Without the batch file above, no channel takes a server command while no player is there. Vanilla RCON on the Forge 1.12.2 development server failed at its first command when tried (`NullPointerException` in `RConThreadClient.run`). For a command, connect the development client through the client request channel and send the command through the command inbox as the joined operator. For a check that must run with no player joined, use the batch file, or read the state from the save: vanilla writes `level.dat` at each autosave, every 900 ticks (45 seconds), so read gamerules and world settings from it after the first autosave, and change `level.dat` only while the server is stopped. Record which method gave each value.
- Record the server timeout. When the session needs the owner's participation, coordinate its start with them. Wait for the server's `Done` line before starting the client through its approved launch path. Run no other Gradle command in this repository while either process runs.
- Before each card, check that the server still listens on the project's port. Another project, a timeout, or a crash can end it while the owner is away; restart it before the card. When the owner pauses for long, stop the server and start it again on their return.
- Give the run a timeout above the session length. When later cards reuse the server world, stop it in order so the world is saved and the process ends by itself. When the agent drives the joined client through the command inbox, it runs a project bundle with `save-all` and then `stop` as the inbox operator while the client is still connected, and then quits the client from its Disconnected screen with the client request channel's `quit`; with `inbox.localJoinOperator`, the toolkit takes the session's operator rights back at that stop. Otherwise have the owner type `/stop` in game as an operator. When neither is possible, stop the process that listens on this project's server port. Never stop every Java process: other projects, the owner's client, and Gradle daemons run on the same computer.

Manual verification must also have a reliable observation path. Before requesting it, identify the authoritative state or event being checked and confirm that normal behavior exposes it reliably. If it does not, implement and verify the issue's approved diagnostic mechanism first. Suitable mechanisms include structured logs, inspect or controlled-state commands, counters, or another narrow diagnostic surface. Potentially noisy or player-visible diagnostics should remain disabled by default unless normal product behavior requires otherwise, and administrative state-changing commands must enforce the approved authorization boundary.

Presentation, session grouping, reset state, evidence handoff, binary `Done` reporting, failure handling, and cleanup for owner-assisted checks are owned by `guidelines/manual-validation.md`. Use the plan's Test now, Defer, or Waive decisions as their standing disposition. If the owner skips a check or accepts that it cannot be run, record the waiver under `guidelines/process-control.md`; do not keep asking unless new evidence makes it release-blocking.

### Second Development Client

A second development client on the same machine acts as an observer: it shows what another player sees and receives. Use it for a check that needs two players before giving that check to the owner. This recipe is for the development runtime; the isolated Cleanroom runtime runs one client per session (`tools/cleanroom-runtime/README.md`).

- **Its own game folder.** Every development client starts from the same `run/` folder, so two of them would share options, logs, saves, screenshots, and the toolkit's client request folder. Give the second client its own folder outside the mod repository. Passing `--gameDir` through `--args` fails, because the run task already passes one. Set the `runClient` working directory instead, with a Gradle init script kept outside the mod repository and passed with `--init-script`, so no build file changes:

  ```groovy
  def secondClientDir = System.getenv('SECOND_CLIENT_DIR')
  if (secondClientDir) {
      allprojects {
          afterEvaluate {
              tasks.matching { it.name == 'runClient' }.configureEach { task ->
                  def dir = new File(secondClientDir)
                  task.workingDir = dir
                  task.doFirst { dir.mkdirs() }
              }
          }
      }
  }
  ```

  When `SECOND_CLIENT_DIR` is unset, the script does nothing. Check against the project's template that its client run task honours the working directory and that its Gradle version has the calls the script uses. Start the second client only when no build of the repository is running ([Shared Machine](../guidelines/project-defaults.md#shared-machine)).

- **Its own offline player name.** Start it with `-Pminecraft_username=<other name>`, at most 16 characters: Minecraft 1.12.2 refuses a longer name at login ("The received string length is longer than maximum allowed"). With `online-mode=false` on the development dedicated server (above), both names join.
- **The same mod build.** Both clients run the same source tree and build output. Copy the mod's configuration, and the toolkit's when it is selected, into the second folder before the first start; the first client and the server keep `run/`.
- **The same launch path.** Start it the way the first client starts, under the client launch decision recorded in `project-setup.md`: through `tools/host-run` with `-Set "SECOND_CLIENT_DIR=<folder>"` (further variables, such as `JAVA_TOOL_OPTIONS`, follow the same `-Set` as separate words: [`tools/host-run/README.md`](../tools/host-run/README.md)) and its own `-Label` when the agent launches, so each client's console capture stays apart; otherwise the owner starts it. Start the server first, then the first client, then the second, and run no other Gradle command in this repository while they run.
- **A second evidence source.** Read the second client's own `logs/latest.log` and console capture beside the first client's and the server's, and name which client each cited line came from. With the toolkit, the second client has its own client request folder and `screenshots/` folder, and a screenshot can name the player whose view it takes (`guidelines/agent-diagnostics-toolkit.md`). The command inbox does not open for a client from another game folder: the first client, which shares the server's folder, stays the operator that runs the bundles. From Toolkit `1.11.0` those bundles can also drive the second client: `devtool await client <name>` waits until it is ready, and `devtool client for <name> <step>` sends it one step, which it takes only under its own `client.allowActions` (`guidelines/agent-diagnostics-toolkit.md`, Another Player's Client).
- **Different client and server files.** For a check where the client's files must differ from the server's, the second client is the one that differs, because the first client reads the same configuration file as the server.

What it can show, agent-read: that another player's client receives the state, poses, effect cues, and synchronization (near, at the tracking range, and on a late arrival), from that client's log lines and stills. What stays with the owner: how motion looks to a watcher, sound, and feel. A second client on one machine is not external multiplayer (tier 6) and does not prove behavior over a real network.

### Agent Diagnostics Toolkit-Assisted Validation

When Project Setup selected the toolkit, follow `guidelines/agent-diagnostics-toolkit.md` before the first dependent card.

- Verify the exact JAR identity and that it is present only in the intended development runtimes.
- Read the pinned version's `AGENTS.md` and confirm the live capabilities, environment, and mod list.
- Keep the shipping mod independent of toolkit classes and inspect release artifacts when the build could leak the dependency.
- Package every supported deterministic multi-command setup, reset, inspection, marker, and cleanup sequence into a project-owned bundle. The agent starts bundles through the toolkit's command inbox when it is enabled and open, so the owner performs only genuinely interactive steps; otherwise the owner runs one bundle and those steps. Keep the individual commands visible in bundle source and evidence documentation.
- Confirm the bundle end record, failures, readiness marks, enabled categories, and starting-state inspections before treating later records as evidence.
- Preserve or hash the bundle and relevant log before a restart rotates or replaces them.
- Repeat a session-ending path many times. When the mod stops the game, disconnects a player, or removes the player from a world, and the agent can drive that path through the client request channel or the command inbox, run it in a loop (for example 20 rounds) in addition to its card. A race there can fail once in tens of runs, so one pass per session does not find it. Give each round a time limit, and before ending a hung game take a thread dump (`jstack <pid>`) into the staging folder. [Minecraft 1.12.2 Lifecycle Notes](../references/minecraft-1-12-2-lifecycle-notes.md) records one such race.
- Use the mod's own narrow diagnostics for internal decisions the toolkit cannot expose.
- Record reusable toolkit improvements in the toolkit feedback artifact without changing the external toolkit project.

Toolkit use does not lower evidence standards. A structured record can still be irrelevant, self-confirming, filtered out, produced by the wrong side, or associated with the wrong test state.

## Generated Artifact Inspection

When a framework generates or rewrites user-visible files such as configuration files, metadata, manifests, or example output, inspect the actual generated artifact. Source strings alone are not sufficient evidence because the framework may add labels, reorder content, escape characters, or preserve stale values.

Check a fresh generation. When existing users or committed defaults may be affected, also check the relevant existing-file migration or preservation path. Record the generated path and observed content in completion evidence.

When an issue adds a custom HUD or tooltip icon drawn beside another mod's icons (such as Quark Visual Stat Display rows), compare its non-transparent pixel bounding box against the neighboring icon's footprint (for example, keeping 1px transparent corner margins to match `7x7` inner cores inside `9x9` icons) and preview it with the owner during the implementing issue rather than waiting for Release Presentation.

When dependency metadata changes, inspect both the source metadata and the processed metadata inside the distributable artifact. Verify the loader-specific relation accepts the approved minimum and representative later versions, rejects versions below the minimum, and contains neither an exact-only constraint nor an upper bound. Keep this separate from the exact artifact used by the development build.

## Evidence Packs

Use `tools/evidence-pack/evidence-pack.cmd` for every approved validation campaign and every other planned checkpoint that retains multiple volatile outputs such as JUnit XML, a built JAR, runtime logs, generated configuration, screenshots, or a prepared change-boundary archive. A simple issue with one stable check and no retained binary evidence does not need a pack merely for uniformity.

### Evidence-Pack Routing

| Situation | Required action |
| --- | --- |
| The approved issue says `Evidence Pack: Applies: Yes` | Capture and verify the specified pack at that checkpoint. |
| An approved owner-assisted validation campaign is being evidenced | Capture and verify the campaign pack required by its plan. |
| A checkpoint must retain multiple volatile outputs with one attributable identity | Plan, capture, and verify one pack even when the need was discovered after the initial issue draft; reconcile the issue or plan before relying on it. |
| The issue has only simple stable evidence and no pack was planned | Omit the pack. Do not create one merely for uniformity. |
| An explicitly planned dirty pre-commit or pre-review boundary is needed | A provisional pack may use `requireClean: false`; record the dirty paths and do not present it as final evidence. |
| A final issue or campaign checkpoint is captured | Require a clean source worktree unless an approved limitation explicitly makes that impossible. |
| Source or any retained output changes after capture | Create a new immutable pack, mark the old pack superseded, and update the owning reference. Never overwrite the old pack. |
| A retained runtime output (log, record, generated configuration) was produced from a tree other than the capture commit, because session fixes were committed before the final capture or the runtime ran from a dirty tree | Declare each such runtime in the specification's `runtimeSources` (a label, the full commit it was based on, whether the tree was clean, and what differed). The manifest then carries both identities. A pack without `runtimeSources` declares that every retained runtime output came from the capture commit and tree. |

An evidence pack is the single mechanical source of truth for its checkpoint's source commit/tree, worktree state, retained paths, byte sizes, SHA-256 identities, JUnit totals, and JAR inventory. Issue files and ledgers should reference the manifest and record only claim-specific facts that matter to acceptance. Do not copy the complete manifest inventory into several documents.

Before capture:

- Run the issue's required build, tests, runtime checks, and artifact generation. The packager does not run or interpret them.
- Inspect the specification's exact source repository, output directory, JUnit groups, retained files, destinations, and source-cleanliness policy.
- For isolated sessions, follow the [capture and retirement procedure](../procedures/cleanup-validation-workspace.md#retiring-completed-runtimes) when writing the first specification and after verification.
- Keep the output outside the mod repository and use a new checkpoint directory. Never overwrite an earlier pack.
- Capture a campaign pack directly into `workspace/validation/campaigns/<campaign>/` (the folder that holds `manifest.json`), and a pack that supersedes it into a sibling such as `workspace/validation/campaigns/<campaign>-2/`. `scripts/validate-workspace.ps1` resolves the folder an issue names one level under `campaigns/`; a nested checkpoint folder like the per-issue example in the tool's README is not found there and reports every issue of the campaign as missing its pack.
- Use `requireClean: false` only when the approved checkpoint intentionally captures dirty pre-commit state; the manifest must remain truthful about that state.
- When each game run or test session starts, record the mod repository's HEAD and `git status --short` in that run's staging folder, so `runtimeSources` can name the real tree later.
- At a campaign's build card (the build of the candidate its cards run), copy `build/test-results/test` into the campaign staging folder in the same step that copies the jar, in a folder named for that build, and confirm the copy with a fresh listing. The pack's JUnit group for that build names the staged copy, not the build folder, because any later Gradle test run replaces `build/test-results` (Running Builds And Tests in `guidelines/coding-standards.md`). A rebuilt candidate stages its results again, beside the earlier copy.
- State the runtime provenance honestly. A campaign often runs across several launches while fixes land, and the clean commit captured at the end is newer than the tree the owner played. List every retained runtime output's real source under `runtimeSources`; a jar in the pack that never ran in the session is only honest evidence when the manifest says so.
- Game evidence carries over to a later commit only when the later build gives the same bytes. "Only tests and comments changed" is not enough: a comment that adds or removes a line moves the line numbers compiled into the class, and the next build writes a different jar. After each such commit, rebuild and compare the jar's SHA-256, or every compiled class, with the jar the game ran, and record the result. Keep every line number when a comment in main code must change after game checks; otherwise run the checks again.

After capture, run `verify` against the retained manifest. For a validation campaign, `procedures/close-campaign.md` owns the order of the closing work: the follow-up review comes before the completion commit and the capture, so the pack is captured once, from the reviewed tree. A per-issue final pack follows the same order, because the issue's commit comes after its review: give the reviewer the uncommitted tree with the staged evidence, or a provisional `requireClean: false` pack; after the review, commit, then capture the clean final pack, verify it, and declare earlier runs in `runtimeSources`. Capture before the review only for a provisional pack. Reference the manifest path and hash in the owning issue. When a correction changes source or any retained output, create a new pack, mark the previous checkpoint superseded, and update the reference; do not rewrite the old pack to make it appear current.

The packager establishes file identity and internal mechanical consistency only. It does not determine whether a test is meaningful, interpret a log, assign an evidence label, corroborate a diagnostic, validate an external runtime, or decide that an issue is Done. Every claim derived from a pack still needs the accurate **inspected** or weaker label required below. Owner-observed evidence remains separate.

Release Presentation retains its own authority boundary: `release-handoff.md` and the approved project baseline remain authoritative for the current release artifact checksum. An implementation evidence pack may be referenced as historical support but does not replace that handoff.

## Small Follow-Up Path

After the planned behavioral issues are Done, classify each requested follow-up before editing:

- **Editorial-only:** wording, comments, or examples with no parser, API, behavior, migration, or architecture effect. Batch related edits, use targeted checks while wording stabilizes, run one final clean build after the batch, and perform one independent review of the batch.
- **Generated-artifact:** a seemingly textual change whose real result is produced or rewritten by a framework. Inspect the actual fresh output and the existing-file path when relevant.
- **Behavioral or structural:** parser behavior, public API, runtime behavior, data migration, packages/classes, architecture, or compatibility. Use the full issue lifecycle or return to the appropriate earlier stage.

If investigation shows that an editorial request requires framework behavior, API use, migration logic, or structural renaming, stop and explain the expanded scope and cost before proceeding. Do not run a full clean build after every phrasing iteration when targeted checks are adequate; the final stabilized batch still requires a clean verification run.

## Owner-Assisted Validation Campaigns

An approved campaign may postpone only the named owner-assisted runtime cards while a small related issue group is implemented. It does not postpone compilation, automated checks, agent-run checks, observability verification, or independent review.

Before moving an issue to **Awaiting Validation**:

- Complete its implementation and every non-campaign verification check.
- Verify its diagnostics and evidence-retention path.
- Complete a pre-campaign independent implementation review of the code and available evidence and resolve all findings, or record an eligible accepted review limitation.
- Retain a read-only per-issue patch or equivalent change-boundary snapshot and its checksum so later cumulative work does not erase source attribution. From the workflow root, in PowerShell, after creating the issue's folder:

  ```powershell
  git -C workspace\project\<mod-name> diff --binary <base-commit> <issue-commit> --output=..\..\validation\implementation\<issue>\<name>.patch
  (Get-FileHash -Algorithm SHA256 workspace\validation\implementation\<issue>\<name>.patch).Hash
  Set-ItemProperty workspace\validation\implementation\<issue>\<name>.patch -Name IsReadOnly -Value $true
  ```

  For uncommitted work, leave out `<issue-commit>`: the diff is then the working tree against `<base-commit>`. Run `git -C workspace\project\<mod-name> add -N .` first (intent-to-add), so that new files appear in the diff without their content being staged; an untracked file is not in the diff. When earlier campaign issues are uncommitted in the same tree, the patch is cumulative; take it at the end of each issue, so the difference between two patches is one issue. Use `--output`, not `>`, which can change the patch's encoding. The issue file records the patch path, written in full from `workspace/`, and the SHA-256 before it moves to **Awaiting Validation**; `scripts/validate-workspace.ps1` warns when a patch named that way is missing.
- Capture and verify the planned per-issue or campaign evidence pack when the available checkpoint already contains multiple volatile artifacts; later owner evidence must produce a new final campaign pack rather than overwrite it.
- Record the exact files and behavior attributable to the issue.
- Confirm that no failed or missing result makes later campaign implementation unsafe.
- When the campaign uses a packaged artifact or approved new release identity, confirm the planned owner issue has updated the source version, expected filename, and processed mod metadata. Do not spend owner runtime effort on an artifact that still identifies as the baseline release.

The next named campaign issue may then start even though its predecessor is **Awaiting Validation**, but only when the approved plan expressly permits that dependency relaxation. Every accumulated change must belong to the campaign and remain traceable through the retained boundaries. Do not start work outside the campaign until its commit checkpoint is resolved.

### Clean Validation Source Boundary

The campaign runtime must come from one exact, clean, recoverable mod source tree. Record the commit and, when useful, tree identity used to build or launch it. A stash is not a solution when applying it is what makes the implementation available to the runtime.

Use the source strategy approved in the Implementation Plan:

- When every campaign change is already present in ordinary reviewed commits, verify that exact tree and a clean worktree before the first card.
- When reviewed **Awaiting Validation** changes are intentionally accumulated in an approved campaign, inspect and record the exact cumulative scope for a local **validation checkpoint commit**. Create it only after every included issue has passed its non-campaign checks and pre-campaign independent review. Apply the routine Git policy without a separate permission prompt unless the owner restricted it.
- Before creating that checkpoint, perform the repository-status, scope, verification-summary, unrelated-file, and repo-facing commit-message checks under **Commit Checkpoints**. Describe the implementation in the message; do not put workflow or validation-checkpoint terminology into repository history.
- A validation checkpoint makes the implementation reproducible and the worktree clean; it does not mark any issue Done, satisfy owner-assisted cards, or represent campaign completion. Its push timing follows `guidelines/collaboration-guidelines.md`.
- A separately prepared validation worktree or retained tree object is acceptable only when the approved plan explains how the runtime is built from that exact tree, how attribution is retained, and how cleanup works. Do not improvise this route during the campaign.

Do not start the owner session until the active runtime source matches the recorded tree and `git status --porcelain` is empty for the mod repository.

When every included issue reaches **Awaiting Validation**, present and execute the campaign through `guidelines/manual-validation.md`. Assign every card and evidence item to its owning issue. A passing card moves only its owning issue toward Done; campaign completion is not blanket proof for the group.

After the campaign cards pass, submit the newly collected evidence to a focused independent follow-up review, briefed through `procedures/independent-review-brief.md`, before marking issues Done. One reviewer may inspect the complete campaign evidence in one context, but must report whether each included issue's acceptance criteria are independently supported. The reviewer also compares each card's expected results with the criterion it claims to check, and names every criterion, or part of one, that no card reached (a craft never performed, an effect never applied, an item never looked at). Any post-review correction receives its own focused verification and follow-up.

When a card fails:

- Stop dependent cards and inspect retained evidence.
- Return the affected issue to **In Progress**.
- Mark later campaign issues **Blocked** when the finding could invalidate their implementation or evidence; otherwise leave their recorded state unchanged.
- Correct, reverify, and independently review the affected scope before resuming the campaign.
- Review the correction as an uncommitted diff: retain a snapshot patch of the working tree and give it to the reviewer. Commit it only after its review findings are resolved, then build and relaunch from that commit. The relaunch then runs reviewed code from a clean, recorded tree. A correction committed and launched before its review puts every later card on code that may still change.
- The same order applies to a correction that the follow-up review asks for while the campaign still needs another launch.
- A cause found by reading code, jars or bytecode is *inspected* at best (Evidence Labels), and the step from it to "this caused the failure" is *inferred*. Before a correction, an accepted limitation, a requirement change or public copy rests on that cause, confirm it with a run that removes or changes the suspected part (another mod moved aside, a setting changed), while the instance is still prepared.

After every included issue satisfies its Definition of Done, resolve the campaign completion checkpoint for the exact scope:

- If the mod repository is unchanged from the validation checkpoint, record that no additional commit is needed and identify the checkpoint commit that contains the completed implementation.
- If validation or follow-up review required corrections, reverify and independently review them under [Follow-Up Review Rounds](#follow-up-review-rounds), then prepare one separate follow-up commit. Do not amend or rewrite the validation checkpoint merely to make the history look like one commit.
- Create any follow-up commit under the routine Git policy after the required checks and review. The earlier validation checkpoint does not satisfy those gates for later corrections.

### Closing A Campaign

Close a campaign through `procedures/close-campaign.md`. It orders the closing work (staged evidence, pack specification, results file, follow-up review, completion commit, pack capture, issue and ledger records, instance reset) so that each step feeds the next; a step done out of order is the usual source of a wrong path, a stale count, or a pack captured from the wrong tree. The procedure does not change the routine Git policy or the readiness gates above.

## Testing Approach

The verification standards in `guidelines/coding-standards.md` govern every check in this stage, automated and manual alike. Read that section before defining expected results, not after observing them.

The rule most often skipped is that a check whose passing observation would look identical if the feature were absent proves nothing. A check that fails this rule cannot fail at all, so it produces evidence-shaped output that establishes nothing, and it reads as a pass in the completion record. Establish the distinguishing condition first, then observe.

Strict TDD is not required.

Use automated tests when behavior can be isolated meaningfully, such as:

- Calculations
- Selection rules
- State transitions
- Configuration validation
- Data transformations
- Algorithms independent of Minecraft runtime behavior

Use in-game verification when behavior depends on:

- Loader lifecycle events
- Rendering
- Entity AI
- World state
- Networking
- Client/server interaction
- Mixins
- Other installed mods
- Minecraft registries
- Performance under realistic conditions

Define expected results before performing any verification.

## Commit Checkpoints

After each implementation issue, approved vertical slice, approved validation campaign, or approved small-follow-up batch is marked **Done**, resolve a commit checkpoint before starting the next item. A campaign resolves one checkpoint only after every included issue is Done.

The pre-campaign validation checkpoint described above is a separate reproducibility mechanism, not an early completion checkpoint. Record its exact scope and account for it when the later campaign completion checkpoint is resolved.

Before creating a commit, or requesting permission when the owner chose an ask policy:

- Inspect the active mod repository status, and confirm with `git status --ignored` or `git check-ignore` that no file the change created is ignored.
- Account for each stopped installation under [Retiring completed runtimes](../procedures/cleanup-validation-workspace.md#retiring-completed-runtimes), including any group retained for later checks.
- At issue completion and again at Implementation approval, apply the [selective retention checkpoints](../procedures/cleanup-validation-workspace.md#release-cleanup). Preserve release and review inputs through submission.
- Summarize the completed code change in repository terms.
- Summarize verification evidence and remaining limitations.
- Confirm that no unrelated files are included.
- Run `scripts/validate-workspace.ps1` from the workflow root and resolve what it reports, so the issue files, the plan, and the status ledgers agree before the checkpoint closes.
- Propose a repo-facing commit message.

Commit-message guidance, owned by `guidelines/project-defaults.md` and repeated here because it is needed at the moment the message is written:

<!-- canonical-copy: guidelines/project-defaults.md#commit-messages -->
- Default commit-message style is `repo-facing-no-workflow-issue-references`.
- Commit messages should describe the repository change itself.
- Keep a commit message to one short subject line. Add a body only when the change has rationale a future reader could not recover from the diff, and never to restate what the diff already shows.
- Do not reference workflow issue IDs, internal issue names, stage documents, or process-only context unless the owner explicitly requests that style.
- Assume a future reader has access to the Git repository but not to the workflow artifacts.
- Treat repo-facing commit messages as an invariant default. Do not ask the owner to approve this default during setup; ask only when the owner explicitly requests a different style.
<!-- end-canonical-copy -->

Read these rules rather than recalling them. The two failures below are the ones that actually occur, and a body is what makes the second possible: process context escapes into bodies, not into subject lines.

Good example:

```text
Add client-side left-click vacation toggle
```

Bad, references a process artifact:

```text
Complete issue 3 from implementation-plan.md
```

Bad, restates the diff at length:

```text
Add the arena builder

This adds ArenaBuilder with a build method and a clearInterior method.
The build method places the floor, then the walls, then the ceiling, and
returns the number of blocks changed. The clearInterior method sets the
interior to air and returns the count. Both take a world and a record.
```

The second is a defect even though it references nothing internal. It is the diff written out in prose, and it is the shape a long message takes by default when no one is checking.

Create the reviewed commit in the active mod repository under `guidelines/collaboration-guidelines.md`; its automatic default requires no separate prompt. Honor an owner ask policy or narrower restriction. If the owner declines or defers a commit, record the decision and continue only if the owner approves moving to the next issue with uncommitted changes.

After a clean committed checkpoint, confirm the repository is clean and report the checkpoint. Select the next eligible issue or pause under [Implementation Review Cadence and AFK Mode](../guidelines/process-control.md#implementation-review-cadence-and-afk-mode). On resume, check the ledger for the current session's override and outstanding decisions.

## Issue Execution Process

1. Select a Ready issue whose blockers are Done, or the next expressly named campaign issue whose only relaxed blocker is an approved **Awaiting Validation** predecessor.
2. Read the issue and all referenced documents.
3. Inspect the relevant existing code.
4. Confirm that the issue remains implementable as written and compare the current code with its Existing-Code Design Fit target when one applies.
5. Change the issue status to **In Progress**.
6. Review its acceptance criteria, verification procedure, manual-observability contract, Complexity Management contract, and authorized local-improvement boundary.
7. Confirm that any declared diagnostic prerequisite is Done; if required observability is missing from the approved plan, stop and handle it as a Planning Problem.
8. When correcting a reproduced defect, establish and record the planned regression check's pre-correction failure or other sensitivity evidence when practical. For every issue, implement the approved ownership boundary and common-use contract followed by the smallest coherent internal change, including approved same-issue diagnostic support.
9. Run compilation and fast automated checks.
10. Correct failures before expanding the implementation.
11. When diagnostics are required, verify their observation path and default and authorization behavior before giving the owner a test card under `guidelines/manual-validation.md`.
12. Perform the required in-game, server, compatibility, or performance verification, or follow an approved validation campaign for its named owner-assisted cards, or record an accepted validation waiver.
13. After owner-performed actions, inspect the planned accessible current and rotated logs directly and collect any other agent-owned evidence.
14. Corroborate diagnostic claims at the independent boundary defined by the plan.
15. Apply proportionate local improvements and route broader structural correction under the Strategic Modification rules in `guidelines/coding-standards.md`.
16. Run all relevant checks again after refactoring.
17. Record completion evidence in the issue. When citing automated totals, state the production boundary those tests exercise and the important runtime behavior they do not establish; do not let suite or class names substitute for that capability statement.
18. Perform the final implementation self-review and final-diff maintenance check required by `guidelines/coding-standards.md`.
19. Change the issue status to **Review**.
20. Submit the change to an independent review agent, briefed through `procedures/independent-review-brief.md`, under the required-review initiation policy in `guidelines/collaboration-guidelines.md`.
21. Address legitimate review findings.
22. Repeat verification for affected behavior or record approved waiver updates.
23. Mark the issue **Done** only when the Definition of Done is satisfied. When only approved campaign cards remain, mark it **Awaiting Validation** and follow the campaign procedure instead.
24. Prepare the issue or completed-campaign commit checkpoint: run `scripts/validate-workspace.ps1` from the workflow root and resolve its findings, then check the routine Git policy and any owner restrictions.
25. Create the reviewed commit without a separate prompt under the automatic policy; otherwise apply the recorded permission or deferral. Push timing remains governed by the collaboration guideline.
26. Select the next authorized Ready issue after the commit checkpoint is resolved, or follow the approved validation campaign's recorded sequence. Starting it under the standing authorization is not a question to the owner, also right after an owner checkpoint closed: report the move and continue. Stop only at a pause point the authorization names.

### Executing A Decision Issue

A `Type: Decision` issue produces a settled question, not a change. Steps 8 through 16 above do not apply to it. Instead:

1. Confirm the question is still open and still blocking something.
2. For an **Owner** resolver, present the question with its options, what each costs, and a recommendation. Do not choose.
3. For an **Agent** resolver, gather the evidence, label each finding observed / inspected / inferred, and state only the conclusion that evidence supports.
4. Record the decision, its rationale, and its evidence in the issue.
5. Route any resulting change to an approved artifact through its owning stage before closing.
6. Mark it Done and state which dependent issues are now Ready.

Escalate to the owner when an Agent-resolved question turns out to affect approved scope, requirements, architecture, licensing, or public claims. The resolver field records who was expected to answer, not authority to close a question that grew.

A Decision issue has no commit checkpoint. Do not invent one; the repository change belongs to the dependent implementation issue.

## Handling Discoveries

### Mid-cycle assessment

During active mod work, assess an unexpected compatibility report, defect, usability issue or configuration gap before recommending deferral. This includes earlier-version behavior and reports from another project, even after implementation review. Start the assessment automatically, using the current issue, intake or ledger. It creates no new stage. Absence from the issue list, the source of the report and the timing of a review do not establish that a change belongs in another cycle.

1. Establish the impact. What fails for whom, under which versions and settings? Compare the report with approved behavior, supported versions and the closest working case. Separate observations, code inspection and inference. For an idea, identify the unmet need without inventing a failure.
2. Investigate enough to judge the change. Inspect the relevant code or contract and run the smallest useful authorized check. For a suspected defect, retain a reproduction or direct causal evidence when available. Respect existing restrictions on launches, private files, partner contact and edits.
3. Compare the smallest reliable correction with waiting. Identify the affected code, configuration, dependencies, architecture, API and public claims. Name the regression checks, reviews, builds and partner tests to repeat, what evidence remains usable and the cost to players of waiting. Base the estimate on the behavior and verification work, not the apparent size of a patch.

| Finding | Action |
| --- | --- |
| Existing functionality defect | When the approved contract requires the behavior and the implementation authorization covers the correction, fix it in this cycle and report it without asking again. Follow the normal issue, regression and review requirements. A new issue or changed plan still follows [Planning Problem](#planning-problem). |
| Small compatibility extension or related improvement | Recommend inclusion when the change is local, the existing design fits and regression work is bounded. Show the exact addition, acceptance checks and cost of including it now. Obtain approval before expanding support or another commitment. Use a [bounded revision](../guidelines/process-control.md#bounded-backward-revision-bundle) when eligible. |
| Substantial scope expansion | Recommend a separate cycle when the work introduces a distinct capability, architectural change or substantial independent validation. Explain the specific reason, the impact of waiting and the work needed to resume. Never use this route to skip a release blocker. |

If evidence or permission is missing, record the uncertainty, next check and who can resolve it. Keep the report unconfirmed. Tell the owner before release review if the uncertainty could affect a support claim or release decision. Stop affected work when it challenges an approved decision. An unconfirmed report alone does not block unrelated work.

For example, if an alternate accessory inventory appears to lose all accessory bonuses, compare its declared slots with the inventory it returns. Use the supported inventory as a control. Check equipping and removing items, slot-specific bonuses and unrelated bonuses. If the alternate provider falls outside the support promise, a localized adapter change can warrant a small amendment. A new inventory model may justify separate work. A warning alone establishes neither conclusion.

### Defects Found During The Work

Apply the [mid-cycle assessment](#mid-cycle-assessment) first. A defect blocking an approved requirement stops affected work until corrected or the owning decision is revised. For confirmed defects beyond existing authorization and proposed extensions, group related findings and ask the owner to include or defer. In AFK mode record the decision for the owner's return or when eligible work runs out. Give the recommendation and costs of both choices. Continue independent work. Resolve the required decision before entering Release Presentation or, if already there, before the next affected release approval, build or handoff.

Record the evidence, classification, reason and decision in the same record. For deferral, retain the owner's answer and date, affected versions, evidence and next check. For inclusion, update the affected artifacts and issue before implementation. Follow [Backward Transitions](../guidelines/process-control.md#backward-transitions) when approved decisions are challenged. Recheck affected results under [Coordinated releases](8-release-presentation.md#coordinated-releases) and [Pre-publication revisions](8-release-presentation.md#pre-publication-revisions) where applicable. Never silently replace a shared, approved or uploaded build.

For all four problems below, apply [Correct and return](../guidelines/process-control.md#correct-and-return). Preserve the interrupted issue, approval basis, review cadence and any active AFK override in the ledger. Resume automatically after the necessary revisions, checks and reviews. If a commitment must change, hold dependent work and continue independent authorized issues.

### Requirement Problem

If expected behavior is missing, ambiguous, or contradictory:

1. Stop the affected implementation.
2. Record the problem.
3. Return to Requirements Definition.
4. Clarify the requirement when approved evidence determines the answer. Ask the owner only for unresolved behavior or a changed requirement.

### Feasibility Problem

If an assumed capability, library, or integration is not viable:

1. Stop the affected implementation.
2. Record the evidence.
3. Return to Feasibility Research.
4. Update dependent documents and repeat invalidated checks. Ask before adding a mandatory dependency or reducing support.

### Architecture Problem

If the approved structure cannot support a coherent implementation without avoidable tactical complexity, even though a quick workaround might function:

1. Stop before creating an unofficial workaround.
2. Explain the architectural conflict.
3. Return to Architecture Definition.
4. Revise the technical approach within approved boundaries. Ask before changing an architectural commitment such as dependency direction or the public API.

### Planning Problem

If an issue is too large, incorrectly ordered, or missing dependencies:

1. Stop the issue.
2. Update the Implementation Plan.
3. Split or reorder issues as necessary.
4. Map replacements to the authorized work and resume the next eligible Ready issue. Preserve approval limits, acceptance criteria and review checkpoints.

Minor implementation details that do not alter approved behavior or architectural boundaries do not require returning to an earlier stage.

When a discovery leaves an open question that blocks other planned work, add a `Type: Decision` issue for it and list it as the blocker of the affected issues, rather than carrying it as a loose caveat. This does not replace the routes above: a question that invalidates an approved artifact still returns to the owning stage. The Decision issue records what must be settled and who settles it; the owning stage still records the verified correction or the owner's decision.

## Independent Implementation And Architecture Review

Implementation and review must use separate agent contexts for behavioral and structural issues. Closely related editorial-only follow-ups may be independently reviewed as one approved batch. Write the brief that starts a review through `procedures/independent-review-brief.md`; the lists below say what the reviewer must receive and examine, and the procedure says how to hand them over without the author's conclusions.

Independent review is also required whenever the issue's deliverable is **evidence rather than code**. A compatibility confirmation, an add-on or dependency verification, a lifecycle investigation, or any issue closed largely on inspection produces little or no diff, and that is precisely the case where the implementing agent is most likely to mistake its own reasoning for observation. Do not skip review because there is nothing to read.

For an evidence-only issue the review scope is the evidence chain, not the diff. Give the reviewer:

- The acceptance criterion and what would count as satisfying it.
- Each recorded evidence item with its observed / inspected / inferred label.
- The environment tier each item came from, and whether that environment could have produced the result for the wrong reason.
- The raw material: logs, generated files, command output, artifact inspection.

The reviewer judges whether each label is correct, whether an inferred claim is presented as observed, whether an absence requirement was checked in an environment that could satisfy it at all, and whether the evidence reaches the criterion or merely surrounds it. Downgrading a label is a blocking finding.

The review agent must receive:

- `guidelines/project-defaults.md`
- `guidelines/coding-standards.md`, especially its Complexity Management and Strategic Modification rules
- The relevant requirements
- The relevant architecture sections
- Current repository and player-facing documentation whose behavioral claims overlap the issue
- The implementation issue
- The code changes
- Verification evidence
- The evidence-pack manifest and successful verification output when the issue planned one
- Accepted validation waivers

The review agent should examine:

- Requirement compliance
- Acceptance criteria coverage
- Architectural compliance
- Whether the approved requirements, architecture, or scope still make sense in light of the implementation, tests, Minecraft 1.12.2 constraints, dependency behavior, and maintainability evidence
- Whether the implementation reveals that the approved architecture has become obsolete, incomplete, too rigid, too vague, or mismatched to the actual problem
- Design-principle concerns such as cohesion, coupling, separation of responsibilities, dependency direction, lifecycle boundaries, testability, data ownership, API surface, and maintainability
- Whether the implementation introduces unnecessary indirection, abstraction, state, global behavior, lifecycle coupling, or future-facing structure
- Whether a simpler structure would satisfy the approved behavior with lower maintenance risk
- The strategic-modification assessment required by `guidelines/coding-standards.md`, supported by concrete evidence from the changed area
- Correctness and regressions
- For a defect correction, whether the retained regression check reaches the original failure boundary, would fail if the defect returned, and remains at the lowest stable meaningful level rather than duplicating implementation details
- Client/server separation
- Error handling
- Compatibility concerns
- Performance risks
- Unnecessary complexity
- Missing or inadequate verification
- Whether test labels and completion summaries match the production boundary actually exercised, including whether a purported integration, persistence, networking, or lifecycle test invokes the relevant production path rather than reproducing equivalent logic
- Whether implementation, generated configuration, or runtime evidence contradicts an approved requirement, architecture decision, or existing public claim; every contradiction must identify the earliest owning stage and block completion until the backward-transition or release-copy correction is resolved
- Whether accepted validation waivers affect public claims or release safety
- Whether each completion-evidence label is accurate, and whether any acceptance criterion rests on an inferred claim without an accepted waiver
- Unrelated changes

For every behavioral or structural issue, the reviewer must also provide a short evidence-based **Complexity argument**. This is an argument about the actual change, not a design-principle checklist. It must:

- Identify material complexity introduced and removed.
- Apply the Strategic Modification assessment defined by `guidelines/coding-standards.md` when existing production code changed.
- Assess whether important modules present a simple common interface while hiding implementation knowledge and special cases.
- Identify the authoritative owner of rules, formulas, persistence, synchronization, lifecycle ordering, or compatibility policy, and any duplicated or leaked ownership.
- Examine the knowledge and sequencing required from callers, including temporal coupling.
- Examine whether adjacent layers provide distinct abstractions or merely pass calls through.
- Identify mixed general mechanisms and special policies when they have different reasons to change.
- Treat difficult names, hard-to-describe responsibilities, and comments that explain mechanics instead of contracts as possible abstraction evidence.
- Name any Minecraft 1.12.2, Forge, loader, or dependency constraint that requires otherwise undesirable complexity, and assess whether that complexity is localized and hidden.
- Conclude that the change decreased, left unchanged, or increased complexity. An increase is acceptable only when the approved behavior or a concrete platform constraint requires it and the implementation contains it as well as practical.

The argument must cite concrete classes, methods, interfaces, data owners, or dependency boundaries. Statements such as `follows SOLID`, `looks clean`, or `uses good abstractions` are not evidence. The reviewer need not mention a red flag that is genuinely irrelevant, but must explain enough of the change to support the conclusion. For an editorial-only or evidence-only issue with no structural effect, record that the argument is not structurally applicable and why.

The reviewer should separate:

- **Blocking findings:** defects, requirement failures, unsafe architecture drift, invalid assumptions, missing verification, or changes that would make the issue unsafe to mark Done.
- **Architecture/process findings:** evidence that an approved requirement, scope boundary, implementation plan, or architecture decision should be revisited before continuing.
- **Improvement suggestions:** nonblocking design improvements that may reduce complexity or future maintenance cost but are not required for the current issue.

The reviewer should report findings before proposing broad improvements. Architectural suggestions should cite concrete evidence from the implementation, tests, dependency behavior, Minecraft 1.12.2 constraints, or maintainability risk. The reviewer must not expand the issue scope or judge the implementation according to undocumented preferences.

A review suggestion that rests on a fact about vanilla or a dependency (an item's display name, a default value, an event order, a registry id) is a claim, not evidence. Check it against the game's or the dependency's own files (the language file, the source, the shipped configuration) before applying it, and record where it was checked. A suggestion applied on the reviewer's recall is as wrong as the original would have been, and it is corrected later at the cost of a launch or a screenshot.

If the reviewer finds that an approved requirement, architecture decision, or scope boundary is flawed, treat that as a process finding rather than forcing code to comply blindly. Evaluate it against the approved evidence and route legitimate artifact problems through the backward-transition process.

A clean review context improves independence, but does not make the review automatically correct. Review findings must be evaluated against the approved requirements, architecture, evidence, and accepted validation waivers.

### Follow-Up Review Rounds

After each review round, correct the findings, then decide whether the corrections need another independent round.

- Run another round when a correction changes code, tests, evidence, or adds or strengthens a claim, and when the round had a blocking finding about evidence strength: a test that cannot fail, a label stronger than how the fact was established, an absence checked where it could not show, or evidence that does not reach the criterion.
- Do not run another round when the round had no blocking finding and the corrections only change record wording or weaken a claim the reviewer named (a label lowered, a sentence narrowed), with no new claim, test or evidence. Record in the issue that these corrections were applied without another round, and why.
- When the round's only blocking findings were labels stronger than how the fact was established, and every correction only lowers those labels or narrows those sentences (the same correction applied to every claim of the same kind included), with no new claim, test, evidence or explanatory text, the next round checks only the changed lines against the named findings. When that check finds nothing blocking, the loop ends. Text added to answer a finding (a preamble, a coverage note, a new proposal) is a new claim and does not end the loop this way.
- Keep text the owner must approve (a proposed requirement, architecture or record change) in a short section of its own that quotes the code or evidence it rests on, so a reviewer checks it once against its source rather than again in each round.
- Before the first review, check every evidence label in the issue's Completion Evidence yourself, as `procedures/close-campaign.md` asks for a campaign, so the reviewer does not find them one at a time.
- When a finding corrects one label or claim, apply the same correction to every claim of the same kind in the issue, not only the one the reviewer named.
- A follow-up round reviews the corrections and what they touch, not the whole issue again. Give it the previous findings and the corrections through `procedures/independent-review-brief.md`.
- Write result lines short: one fact, its label and its source. A short line needs fewer corrections and no dated markers that a later reader must work through.

### Independent Review Availability

Do not interpret a busy agent slot or a temporarily delayed reviewer as lack of review capability. Wait or resume later when a separate context is expected to become available.

When the active environment genuinely cannot provide a separate agent context, state that limitation before the issue reaches Review. Self-review, additional tests, and owner observation may reduce risk, but they are not independent review and must not be recorded as one.

The normal response is to leave the issue blocked at its review checkpoint until an independent agent or qualified human reviewer is available. The owner may explicitly accept a review limitation only when the issue is local, low-risk, reversible, has strong automated or direct runtime evidence, and does not deliver evidence as its primary output. Do not offer this exception for changes involving public APIs, persistent data or migration, networking or synchronization, logical-server authority, Mixins or coremods, dependency or licensing conclusions, release packaging, security or permissions, destructive behavior, or another boundary where a second reasoning context materially protects users.

Before requesting an eligible exception, present:

- What prevented independent review and what availability checks were made.
- The exact issue and diff scope.
- The substitute self-review, automated checks, runtime evidence, and artifact inspection completed.
- The residual risk that independence would have addressed.
- The public claims, later validation, or release decision constrained by the limitation.

Record an accepted exception under **Accepted Review Limitations** using:

```text
Accepted review limitation: <issue and scope> was not independently reviewed because <environment limitation>; <substitute evidence and residual risk> were explicitly accepted by the owner.
```

An accepted review limitation satisfies only the review checkpoint for that exact eligible issue. It does not weaken validation requirements, apply to later issues, or turn self-review into independent evidence. Once its substitute evidence and residual risk are explicitly accepted, the routine Git policy applies; honor any narrower owner permission that requires completed independent review. If later evidence raises the risk or expands the scope, the exception is invalid and independent review becomes blocking again.

## Completion Evidence

### Evidence Labels

Every recorded evidence claim carries exactly one label, written in the line itself:

- **observed:** the behavior was seen happening in a running environment. A log line produced by the run, a value read in-game, a command's actual output.
- **inspected:** a concrete artifact was read directly and shows the state, but the behavior was not exercised. A generated config file, a jar's contents, bytecode, a test report, source of a dependency.
- **inferred:** the conclusion follows from reasoning about code, documentation, or dependency behavior, without either seeing the behavior or reading an artifact that records it.

Rules:

- Label each claim, not each section. One section commonly mixes labels.
- For an *observed* claim, also say in plain words what was watched when that is not clear: a prepared scene, normal play, a measurement, or what a person saw. They answer different questions. A prepared 4.6 damage hit shows that the number can be read, not that a real blocked hit shows none; measured frame times do not show what a player notices.
- When a claim rests on several steps, use the weakest label among them. An observation that only becomes relevant through a reasoning step is *inferred*.
- Plain arithmetic on labelled values is not a reasoning step: a sum, difference, or ratio of two observed values ("7.92 against 6.6 is 20 percent more", "a deadline of the request tick plus 216001") keeps the weaker label of the values it uses. Write both values and the operation in the claim, so a reader can redo it. A conclusion about why the values relate that way is still *inferred*.
- An **inferred** claim never satisfies an acceptance criterion by itself. Either upgrade it to observed or inspected, or record a validation waiver and have the owner accept the limitation explicitly.
- Never restate an inferred claim in later artifacts, summaries, or public copy as though it were observed. This is the specific failure the labels exist to prevent.

Examples:

```text
- Result (observed): server log shows "Applied 3 spell overrides" at preInit; in-game mana cost read 240.
- Result (inspected): javap on the shipping jar shows acceptableRemoteVersions = "*" in the @Mod annotation.
- Result (inferred): Forge installs the always-compatible checker for that value, so a mod-less client would be admitted. Not observed; see WAIVER-001.
```

Record evidence directly in the issue file:

```markdown
## Completion Evidence

Every result line ends with one label: (observed), (inspected), or (inferred).

### Automated Checks

- Command:
- Result (observed | inspected | inferred):

### Evidence Pack

- Checkpoint:
- Manifest path and SHA-256:
- Source commit, tree, and cleanliness:
- Verification command and result (observed | inspected | inferred):
- Superseded pack, when a correction required a replacement:

### In-Game Verification

- Environment tier:
- Procedure:
- Expected result:
- Actual result (observed | inspected | inferred):

### Diagnostic Support

- Authoritative state or event observed:
- Mechanism and setup:
- Evidence source or path inspected:
- Corroborating evidence:
- Default state:
- Authorization behavior, when applicable:
- Result (observed | inspected | inferred):

### Dedicated Server

- Procedure:
- Result (observed | inspected | inferred):

### Compatibility or Performance

- Procedure:
- Result (observed | inspected | inferred):

### Accepted Validation Waivers

- Accepted limitation: <Validation name> was not performed by owner decision.

### Defect Regression Protection

- Original defect and detection boundary:
- Retained check or scenario path:
- Pre-correction failure or sensitivity evidence (observed | inspected | inferred):
- Post-correction result (observed | inspected | inferred):
- Automation limitation and runtime fallback, when applicable:

### Independent Implementation And Architecture Review

- Reviewer:
- Blocking findings:
- Architecture/process findings:
- Improvement suggestions:
- Complexity argument:
  - Complexity introduced:
  - Complexity removed:
  - Deep-module and information-hiding assessment:
  - Strategic modification assessment: Coherent fit / Justified tactical compromise / Not applicable, with evidence
  - Red flags found or accepted:
  - Simpler alternative, when applicable:
  - Local improvements completed and cleanup deferred as unrelated:
  - Conclusion: Decreased / Unchanged / Increased, with justification
- Resolutions:

### Accepted Review Limitations

- Limitation, eligibility basis, substitute checks, residual risk, and owner acceptance:

### Remaining Limitations

- None
```

Omit verification categories that genuinely do not apply. Include accepted validation waivers whenever a normally relevant check was skipped by owner decision or ownership boundary. Do not omit a label because the answer is uncomfortable; an honest *inferred* is useful evidence, a mislabelled *observed* is not.

Omit **Defect Regression Protection** when the issue does not correct a reproduced defect. For a defect correction, retain the check or repeatable scenario after the issue is complete; a one-time reproduction that is discarded does not protect against regression.

Omit **Evidence Pack** when no pack was planned and the issue has only simple stable evidence. When it applies, record the manifest reference rather than reproducing its complete inventory, and label every interpretation separately.

Omit **Diagnostic Support** when stable normal behavior was sufficient for all manual checks. When it applies, record enough evidence to show that the diagnostic exposed the intended authoritative state and did not remain unintentionally enabled or accessible beyond its approved authorization boundary.

## Issue Completion Criteria

An issue is complete when:

- Its implementation satisfies the acceptance criteria.
- Every included pixel-art asset satisfies `guidelines/minecraft-pixel-art.md`, has an owner-selected direction, and records agent visual inspection plus required contextual validation or an accepted waiver.
- Relevant automated checks pass.
- Automated-check evidence states what production boundary the tests can detect and what material runtime behavior they cannot prove; totals are not presented as standalone coverage evidence.
- Any changed mod dependency metadata is verified at source and processed-artifact boundaries against the canonical minimum-only policy.
- Required in-game verification passes or has an accepted waiver.
- Required manual observability is implemented in the issue or a completed prerequisite, and its default and authorization behavior are verified where applicable.
- Client, dedicated-server, multiplayer, compatibility, and performance checks pass where assigned or have accepted waivers.
- The implementation follows the approved architecture.
- No unrelated behavior was introduced.
- Completion evidence is recorded, and every evidence claim carries an accurate observed / inspected / inferred label.
- Every planned evidence pack is captured at the current source checkpoint, verifies successfully, and is referenced without treating its mechanical inventory as proof of requirement satisfaction.
- No acceptance criterion rests on an inferred claim without an accepted validation waiver.
- Every corrected defect has retained regression protection and sensitivity evidence, or an explicit explanation of why a repeatable runtime scenario is the lowest reliable level.
- Independent review is complete, including for an issue whose deliverable is evidence rather than code, or an eligible review limitation is explicitly accepted and recorded.
- Independent review contains an evidence-based complexity argument for every behavioral or structural change.
- For changed existing production code, independent review records the strategic-modification assessment required by `guidelines/coding-standards.md`.
- Legitimate review findings are resolved.
- Any remaining limitations are explicit and approved.
- The issue status is **Done**.
- The commit checkpoint has been completed or explicitly deferred by the project owner.

## Stage Completion Criteria

The Implementation stage is complete when:

- Every issue required for the release is Done.
- Every MUST requirement is implemented.
- Included SHOULD and MAY requirements are implemented as planned.
- All required automated checks pass.
- Required client, server, multiplayer, compatibility, and performance verification is complete or has accepted waivers.
- All implementation validation questions are resolved or recorded as accepted limitations.
- No release-blocking defects remain.
- Findings have the evidence, disposition and any required owner decision under [Handling Discoveries](#handling-discoveries).
- The code matches the approved architecture.
- Approved documents reflect any accepted changes made during implementation.
- Current public files and canonical artifacts do not materially contradict the completed implementation; discovered mismatches have followed the backward-transition or owning release-copy route.
- All commit checkpoints are completed or explicitly deferred.
- No required issue remains Backlog, Ready, In Progress, Review, or Blocked.
- The project owner approves the implemented mod for Release Presentation.

Completion does not include preparing user-facing documentation, creating release assets, building the final distributable release, or publishing to a distribution platform.
