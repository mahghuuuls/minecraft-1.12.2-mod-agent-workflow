# Owner-Assisted Manual Validation

This file is the authoritative source for presenting owner-assisted runtime checks and dividing evidence collection between the owner and the agent.

Use it when an approved implementation issue requires the owner to interact with a Minecraft client, dedicated server, modpack, alternate runtime, or external multiplayer environment. Verification quality and evidence labels remain governed by `guidelines/coding-standards.md` and `stages/7-implementation.md`; this file governs the human execution interface.

## Goals

- Make each requested action difficult to misread or perform in the wrong state.
- Minimize restarts, configuration churn, repeated prose, and owner transcription.
- Tell the owner why a check exists without exposing internal planning detail they do not need to execute it.
- Collect logs and other agent-accessible evidence directly instead of making the owner relay it.
- Make a successful result easy to report and a failed result precise enough to investigate.

## Before The Session

Re-read this file and the Manual Observability section of every issue in the session before writing the session map, as they are on disk now and not as remembered. Re-read both again after any context loss (a compaction, a new session, a long break) before the next card. A card written from the memory of this file misses the rule added since; a card written from the memory of the issue misses the observable the contract named. An agent may use a reminder of its own, such as an installed skill, to trigger the re-read; the rule holds without one.

Use [Preparation for Approved Tests](process-control.md#preparation-for-approved-tests) for authority to prepare the session.

When the selected runtime is an isolated packaged Cleanroom profile, use [Isolated Cleanroom Validation](../procedures/isolated-cleanroom-validation.md) for agent launch, control and evidence. Run executable checks yourself and use this manual interface for the remaining owner observations. A permitted automated launch does not need an owner launch card. Shared-instance borrowing and reset instructions below apply only when that instance is actually used.

Before the owner starts a shared game, server, or modpack session, present the complete known validation matrix for that runtime. Keep it compact, but disclose:

- The runtime and environment tier.
- The ordered cards, each starting with an identifier in bold (`1. **G1 Create.** ...`) that the results file repeats on the card's line, and what each demonstrates.
- The path of the results file, on a line of its own: `Results file: workspace/validation/staging/<campaign>/<name>.md`, so `scripts/validate-workspace.ps1` can check that every card has a result line.
- Configuration groups and their exact values.
- Every required start, restart, reconnect, or shutdown point.
- Shared setup, safety preparation, and final cleanup.
- The exact source revision or validation checkpoint used by the runtime and confirmation that its mod worktree is clean.
- The exact development player name and casing when the session reuses an integrated-server world or player record, plus confirmation that the runtime logged in with that identity before any reconnect or persistence card. A login name whose casing differs from the world's host, which the Agent Diagnostics Toolkit reports as `hostNameCase`, stops those cards until the launch pins the name (`-Pminecraft_username=<name>`) and a new launch logs in with it.
- Which evidence the agent will inspect and which observations only the owner can supply.
- A table that maps every acceptance criterion and every verification bullet of the included issues to the card that checks it, or to a recorded waiver or owner-accepted limitation. A unit test counts only when it goes through the production path the criterion is about; a test that builds the result by hand leaves the criterion to a card. A criterion with neither is found here, before the launch, instead of at the campaign closure, where only another launch can fill it. Before presenting the map, check each row against the named card's bundle commands and expected records: the card must set up the state the criterion starts from (a refusal "with a screen open" needs a screen opened first; "after the stop" needs an orderly stop, not an ended process), cover every form the criterion names (each action, not one of them), and run in an environment tier that can show the result. Name in the row the record or file that proves it. A row that fails this check is a card to change now. Quote each criterion in the criterion column in its own words rather than a restatement, and name in its row any word of the criterion the named card does not exercise ("a real portal" when the card moves the mob by command, "a unit test" when the row rests on inspection), so that gap becomes a card change or an owner decision before the launch instead of a follow-up finding. Three more checks per row: a refusal row names a positive control in the same runtime (the same input acting where the rule does not apply, or a record that the input reached the game), so a refusal cannot pass because the input was lost; a criterion that ties two steps in time ("at once", "right after", "within 5 seconds") names the tick distance the bundle gives between them; an absence row ("loads without X", "works without X") names the launch and the commit it ran, and a launch older than the last change to that integration or its gate does not count. Write the table in Markdown with a header that names the criterion column; `scripts/validate-workspace.ps1` reports a session map without one while its results file does not exist yet.
- The smoke launch before the campaign. Run each new scene bundle once on every runtime that uses it (the development client and server, each isolated profile, the test instance), by that runtime's recorded launch ownership, and read from it the records the cards will need: a hit that lands, a wait that ends, a picture that shows the scene. Then list the game facts the map relies on (a reach limit, a spawn position, a loader-provided mod id, a sound's subtitle, the GUI scale in effect), each with the run that showed it: this smoke launch or an earlier recorded launch. A look setting written to the options file is confirmed from what the game drew (a measured still), not from the file. A fact no run has shown goes into the smoke launch, or its card changes. A fact that only reads as plausible is otherwise found by the campaign, one lost card at a time.
- Whether the Agent Diagnostics Toolkit is active, its pinned version and runtime placement, any approved automatic baseline, whether the agent runs the bundles through its command inbox, and the bundle names used during the session.
- When launch tasks synchronize toolkit files, the preserved prior evidence and deployed-input checks from [Bundle And Evidence Workflow](agent-diagnostics-toolkit.md#bundle-and-evidence-workflow).
- When the session loads jars copied from another instance, the result of a dependency check done before the owner launches: read each copied jar's `mcmod.info` (`requiredMods`, `dependencies`) and resolve the needs transitively against the run's mod set, and check the development classpath for a coremod or loader the copied jar would duplicate (the same mod ID already present, such as a mixin loader). A missing dependency or a duplicate costs the owner a launch, and the fix is a copy or a removal the agent can make in advance. `tools/mod-jar/mod-jar.cmd check -Folder <mods directory> -Provided <mod ids already on the development classpath>` performs this check mechanically, including the `@Mod` dependencies that `mcmod.info` does not list. The jar list for the launch is the output of this check, not the plan's list of mod names: run it over the candidate folder until it reports zero problems. Find each `MISSING` mod by running `check` over the source instance's folder, which prints the mod id every jar provides, so a jar whose file name differs from its mod id (a Baubles build named `Bubbles-x.y.z.jar`) is still found. A coremod that carries no `@Mod` class, such as MixinBooter, is reported as `no mod id found`; confirm its jar is in the folder and pass its id with `-Provided`.

- When the session uses a shared test instance, record the checks, baseline snapshot, lock ownership and deployed inputs from [Shared Test Instance Preparation](project-defaults.md#shared-test-instance-preparation).
- Every configuration value the launch depends on, confirmed by a fresh read of the file (its content and its write time) in a call separate from the one that wrote it. Write staging copies and configuration edits with absolute paths: a relative write after a working-directory change was lost once without any error, and the launch ran with the old value. Name each such value by its full path in the file as the game writes it (Forge nests categories, so a key can sit at `general { general { ... } }`), taken from a configuration file the game itself wrote (an as-run copy from an earlier launch, or one written by a launch with the default file), not from memory of the setting's name. A staged file that holds only some keys is compared against that game-written layout before the launch: a key at the wrong level is ignored without an error and the game writes the default beside it.
- When the development client and the development dedicated server run from the same `run` folder (ForgeDevEnv does this), they share `logs/latest.log` and any script log such as `crafttweaker.log`: a client started after the server truncates the script log. Take the server's evidence from the console capture of `tools/host-run`, and when a line reaches only a script log, start the client before the server or observe that line in a client launch. The client's own log is at risk too: a server started while the client runs cannot rotate the open `latest.log`, the two processes then write into the same file (runs of NUL bytes), and the default limit of seven rotated logs a day drops older files after several starts. Copy the client's `latest.log` and the rotated files to the staging folder before each server start and after each stop, and count the NUL bytes in every copy (and the line where they start) before citing it.

Group cards by configuration state and minimize restarts. Do not reveal previously known checks one at a time after the runtime is already open. This overview is a session map, not the detailed procedure for every card.

When the Implementation Plan defines an owner-assisted validation campaign spanning several issues, present one campaign session map and retain each card's issue attribution internally. Do not make the owner manage issue boundaries that do not change the actions, but do preserve enough diagnostic separation for the agent to assign every result correctly.

## Test Card Format

During execution, normally present only the next test card. A small batch is acceptable when the cards are independent, use exactly the same state, and cannot make one another ambiguous. Use this structure and omit fields that genuinely do not apply:

```markdown
### Test: <short player-facing name>

**Purpose:** <one sentence explaining the behavior this distinguishes>

**Starting state**

- <required runtime, screen, equipment, config, or prior card state>
- <exact reset command or setup action when state could carry over>

**Do this**

1. <exact command or physical action>
2. <next action>

**Owner checks**

- <only visual, audio, interaction-quality, or otherwise agent-inaccessible results>

**I will verify**

- <logs, counters, files, or authoritative values the agent will inspect directly>

**Report:** Reply `Done` after completing **Do this** if every listed **Owner checks** item passed. When **Owner checks** is omitted, `Done` confirms that the actions were completed without a visible anomaly. Otherwise report only the mismatch or unexpected behavior.

**After this test:** <keep the game open, close it, preserve state, or perform cleanup>
```

Keep headings and language stable across cards so the owner does not have to relearn the format.

## Card-Writing Rules

- Put commands in copyable code blocks and list them in execution order.
- Write launch steps in the form recorded in `project-setup.md` for the owner (their terminal, working folder, and exact command), not in the form the agent uses for its own builds, and in the copy-paste form of `guidelines/collaboration-guidelines.md` (Communication). When none is recorded yet, ask at the first owner launch and record it.
- When the selected Agent Diagnostics Toolkit supports the required operations, package every deterministic multi-command setup, reset, inspection, marker, and cleanup sequence as a project-owned bundle. The agent starts the bundle through the toolkit's command inbox when it is open, so the owner-facing card contains only genuinely interactive or judgment-dependent steps; without the inbox, the card contains the named run command and those steps. Keep the individual commands in bundle source and evidence documentation for auditability.
- Run the commands under test inside bundles too, unless typing them is itself the behavior under test (a permission refusal, chat feedback, tab completion). An issue's Manual Observability that names commands does not ask the owner to type them.
- When a deterministic sequence cannot be bundled because the selected toolkit lacks a required operation, state that limitation in the plan and present the commands together in one copyable block. Convenience alone is not a reason to make the owner enter a supported sequence manually.
- Distinguish commands from mouse, keyboard, inventory, combat, waiting, or observation steps.
- Do not write "hold" for an item: write "select <item> in the hotbar" for the item in hand, and "right-click once" or "keep right-click pressed for <n> seconds" for using it. Name an item by what the owner sees, with its hotbar slot when several look alike.
- When the selected toolkit has player actions, the agent makes a hotbar selection, a single right or left click, a held use or attack, a drop, the inventory opening and a tooltip reading itself (`guidelines/agent-diagnostics-toolkit.md`, Player Actions), and checks the result from the records. From `1.9.0` it also presses keys by name (walking, jumping, sneaking, a mod's key), turns the view to a target, and reads and clicks open screens, a mod's screen button included (same guideline, Player Input). From `1.10.0` its bundles wait for each such step's answer and name the entity a click must hit, instead of guessing a delay (same guideline, Waiting For The Client). The owner's steps are what those cannot do: before `1.9.0` aiming, walking and other mods' screens; from `1.9.0` dragging across slots, a control a screen keeps outside its button list, input with no step, and what only a person can see. Where a step cannot reach the mod (a queue route without the loader's input backend, or RLCombat in a Forge development client, which crashes in its own code), say so on the card and keep that step for the owner or run it on Cleanroom.
- Write each owner step from what the owner sees and does, not from what the agent arms. When a step waits for something on screen, name the exact text or sight that will appear, say how long the owner has when there is a limit, and put the command to type in its own copy block. Start a card that needs the game window with clicking into it.
- A card that waits for the owner's own start says so in plain words ("you start it; I give no signal"). A focus-loss card names the way to leave the window (Alt+Tab): an owner often opens the chat to free the mouse, and a still taken at an answer then shows the chat screen.
- State the complete starting state. Never rely on the owner remembering an earlier temporary config value, selected hotbar slot, equipped item, game mode, mana value, or diagnostic toggle.
- Reread every bundle a card runs before sending the card, and list as owner steps only what the bundles do not already do. Say on the card when a bundle removes or moves a fixture at its end, so a mob that disappears is expected.
- Name every bundle the card needs, in run order from the last reset, including one an earlier card already ran, or make the bundle set every slot and value its reading depends on. A card that names only the last bundle of a chain is run alone, and the check then runs on a different state than the card claims.
- State disconnect, reconnect and respawn actions as separate steps. When the selected toolkit has client actions, the agent takes them itself (`guidelines/agent-diagnostics-toolkit.md`, Client Actions), and a toolkit reconnect keeps the inbox open. Otherwise, or for a manual leave: leaving a world or stopping the game closes the toolkit inbox; after rejoining it opens again by itself when it opens at the owner's join, else have the owner reopen it. Normal respawn may leave it open: inspect inbox status and request reopening only when it is closed. Follow the selected toolkit version's observed behavior.
- In each launch group, including after a full process restart, bootstrap the toolkit session and bind its operator before any bundle uses operator placeholders. Opening the inbox alone does not restore session/operator binding. Put bootstrap commands in a reusable bundle that does not reset persisted gameplay state, and name it in each launch group's chain. Inspect the sender exit status and the bundle result before dispatching any dependent request; stop on failure.
- When the selected toolkit has the client request channel and the inbox opening at the owner's join, the agent creates or opens the test world, connects to the server, and closes the game itself (`guidelines/agent-diagnostics-toolkit.md`, Client Request Channel). From `1.9.0` it also closes a screen that pauses single player (Esc), reports or answers the questions a world asks as it opens, and checks a mod's Mods list entry from a picture, so none of these is an owner step. The launch follows the selected runtime's recorded ownership.
- When Project Setup records that the agent launches the development client, it starts `gradlew.bat runClient --no-daemon --console=plain` through `tools/host-run` in the background, with a timeout above the session's length, only after telling the owner in chat and only when no client or server of this repository runs. The game opens its own normal window. End the session with `client quit` or the request channel's `quit`; the run's timeout kills the game and is the fallback only. A launch card then holds no command: the owner only needs to be at the computer. A shared launcher instance follows its recorded owner launch; the isolated packaged route follows its own procedure.
- When the agent starts a dedicated server for the owner to join, give the address with the port from `run/server.properties` (`localhost:<port>`), run the server with a window of several hours or none, and stop it explicitly once the owner has left. A window sized to the cards ends while the owner is still joining, and the run is repeated.
- For a restart card, stop the process. Save and Quit then reopening the world in the same game keeps every static field in memory, so state the mod or the toolkit holds outside the save survives and the restart path never runs. A criterion about a restart needs a real stop and a new launch, such as `/stop` on the development dedicated server and starting it again; check that the new launch's log starts with a fresh `STARTUP`.
- For a persistence card, identify what persistence is actually under test. When only item or capability data must survive, prefer a world-owned fixture such as a labeled chest or other block entity so player-record selection cannot create a false loss. Use player inventory only when player-inventory persistence itself is the subject, and then verify the exact player identity and casing before the first save boundary.
- When a shared setup applies to several consecutive cards, state it once in the session map and identify the exact state or delta each card requires.
- Include a reset step whenever state can leak from a prior card. A reset must be observable or independently checkable when an unapplied reset could produce a false pass.
- Give every fixture the owner must look at a visible identity. When a card asks a visual question about one of several similar objects, have the bundle place a name sign beside each one or give each a distinct look; never ask the owner to tell placeholder look-alikes apart by coordinates.
- Make each bundle set every game rule its own reading depends on and restore it afterwards. A bundle that waits for a tick-driven change sets its own random tick speed, so it records the same result when run alone or out of order as when it follows the bundle that happened to set the speed before.
- Read fixture positions from a record, not from where the owner stands. A bundle that inspects relative to the operator fails silently when the owner has moved; capture the fixture's absolute position when the fixture bundle runs and use it in every later bundle.
- Tie a bundle to its dimension. A bundle built for the Nether or the End records the operator's dimension before it builds anything, and its card names the dimension in the starting state, so a run in the wrong world shows in the record instead of producing a fixture nobody meant to test.
- Build fixtures from blocks that stay put. A gravity block such as sand or gravel in a sky fixture needs a block under it, or it falls and takes the plant, the record, and the card with it.
- Make a portal the bundle places findable. A portal block flush in a dark floor is missed; give it a sign or have the bundle teleport the operator onto it.
- Ask for one visual verdict at a time. A card whose **Owner checks** lists several looks gets `Done` back and the individual answers are lost; when the agent needs more than one verdict, ask one yes-or-no question per item in the report line.
- Start a timed step the owner must watch or act in only after the owner says they are ready. When a bundle opens a window for an owner observation or action (a dive to watch, a ride whose positions are read, a walk), give the card first, hold the session before that bundle, show a waiting title in the game, and release the hold when the owner reports being at the screen. In an isolated runtime the hold is an `ownerWait` released by a mark bundle, the same as the hold after the step. A timed step that starts by itself, for example right after the client joins, runs before anyone watches, and its records match no observation.
- Say how many inputs the card wants ("right-click the target once"), and build the fixture to survive more: a target with enough health that extra clicks do not kill it, so the reading after the action still finds it. Read the number of inputs the log shows; a different number is a deviation to record, and an owner answer that covers several inputs cannot be tied to one of them.
- Ask for one logged action per card when the evidence of the action is a log line (a key press, a screen step, a focus change): place a mark before it and read the log after it, and take a still at the mark when the screen state matters. Several such actions under one `Done` leave a log that cannot say which line belongs to which action.
- Define expected results before the action. Include the distinguishing condition that would look different if the feature were absent or broken.
- Derive each expected value by stepping through the mod's rules in the order they run, including every rule that can refuse or change the action before the step the card is about: the start rule, a debt floor, an exemption, a cost listener. A scenario that an earlier rule refuses never reaches the case it names, and the card then shows only the refusal.
- Space the commands of a bundle across ticks (`delayTicks`) when the mod limits how many diagnostic lines it writes in a short time. A bundle that runs several scenarios in one tick loses the lines the limiter drops, and the card then has no evidence for them. Read the limit in the mod's code.
- Prepare a test world before its first card, in the first bundle of the launch group: `gamerule doMobSpawning false`, then a moment of `difficulty peaceful` (it removes every hostile mob in the loaded chunks over the next ticks, including the small slimes that `kill` leaves when a big one splits; mobs saved in unloaded chunks come back with them, and a hardcore world stays hard), removal of dropped items and experience orbs, and a heal. Only then set the card's own difficulty. A world the agent creates or opens can fill with mobs while the owner waits.
- When a card summons a hostile mob, keep both sides alive for the card: give an undead mob an unbreakable helmet (`ArmorItems:[{},{},{},{id:"minecraft:leather_helmet",Count:1b,tag:{Unbreakable:1b}}]`; the sun wears a plain one out, a leather helmet in about two minutes) or `minecraft:fire_resistance` (it stops the damage, not the fire: the mob still burns visibly and a burning zombie can set the player alight) so it survives daylight, and give the player `minecraft:resistance` (for example `effect @s minecraft:resistance 300 4 true`: each level takes 20 percent off, so level 5 takes all of it) as well as instant health. A death in the middle of a card loses the state the card set up. To fill a fixture's health, use `instant_damage` on undead mobs (zombies, husks, skeletons, which `instant_health` hurts) and `instant_health` on other mobs and players.
- Freeze a starting state that changes by itself. When the expected result depends on a state that decays or advances on its own (regeneration, including the health recovery another installed mod adds, such as a food system's; a cooldown, a potion running out, a mob despawning), stop the mechanism for the card (turn it off in that launch's configuration, or, when the action itself can be a bundle command, set the state and act in the same bundle run), or give the owner a time window the agent has checked is long enough. Say which on the card. A card that asks the owner to act "right away" against a fast mechanism tests reaction time, not the mod.
- For a refusal or feedback card, pick a trigger the mod always refuses in that state, or have the bundle fix the view first (for example `tp @s ~ ~ ~ ~ -90` in the bundle looks straight up, so a left click swings at air when nothing is within reach overhead). Otherwise the owner can perform a neighboring action by accident, such as clicking a block within reach instead of swinging at air, and the card fails for the wrong reason.
- When a card checks a value from a lower-priority source (an addon's provider, a fallback, a built-in default), list every source that would win over it (configuration entries, override lists, other providers) and confirm the seed clears each one before the session.
- Copy every expected result on a card from the acceptance criterion it checks or from the authoritative data row (for a data-driven mod, the roster row of the item in play). Do not retype it from memory of the feature: a line that contradicts the criterion costs an owner question at best, and at worst reads as a defect. Check the kind of the item or fixture before naming a line it should show; an item of another kind shows other lines.
- Keep requirement IDs, architecture IDs, implementation history, and evidence theory out of the owner-facing card unless they are necessary to perform the check.
- Verify Minecraft 1.12.2 command syntax, selectors, registry identifiers, fixture behavior, and cleanup commands before presenting them.
- Find, clean up, and assert a fixture by the same selector (a tag, not a display name), so reruns start clean. A step whose selector matches no entity can do nothing and still count as executed (with toolkit `1.9.0` or older any such step; from `1.10.0` a removal command or a step that declares the key), so `failed=0` does not show that each step worked: after every step a later reading relies on, have the bundle check its effect with a query and an assert, and at each card check that every expected entry or record is in the log. Which commands may carry a tolerated failure is owned by [Tolerated Failures](agent-diagnostics-toolkit.md#tolerated-failures).
- Check each card against the game facts that silently void a card, before the session:
  - A mob without AI (`NoAI:1b`) does no movement and no block collision: it never falls into a portal, onto a pressure plate, or through a trigger. Use a mob with AI, or move it with a command.
  - Single player has no `save-all`, `stop`, or `op`; save through the toolkit's `save` request.
  - A player's respawn or End exit creates a new player object that keeps the old entity id, so a log label of name and entity id cannot tell the old object from the new one. Read the object identity when the card is about which object answers.
  - The server's tick-start event fires before Minecraft increments its tick counter, so a line logged at the tick start carries the previous tick's number.
  - A warning or error the mod logs once per run appears only the first time in that server run; a card that expects it again needs a fresh start.
  - A canceled join of a player, or of an entity spawned by a dimension change, still adds it to the world.
  - A bundle's command runs at the server tick end, after the tick-end listeners that mods registered during pre-initialization (the toolkit registers its runner later, in initialization; read from the toolkit 1.6.0 classes). Within one tick it therefore sees what those listeners already did, and a read that must see the state a command leaves before any listener reacts goes directly after that command in the same bundle, with no delay.
  Name in the session map the fact each affected expected result depends on, with the run that showed it (the smoke launch in Before The Session).
- State whether the owner should keep the game or server open. Do not leave the runtime lifecycle implicit.
- Do not ask the owner to repeat authoritative values, diagnostic output, log lines, or file content the agent can inspect directly.
- Do not advance from a toolkit-assisted card until the agent has checked bundle completion and readiness marks when later evidence depends on them.
- Keep **Owner checks** limited to visual, audio, interaction-quality, real-multiplayer, or external-environment observations unavailable to the agent. Numeric state, command output, configuration, dimensions, registry state, and retained diagnostic records belong under **I will verify** whenever accessible.
- Ask a specific owner-only question only when `Done` cannot capture a required inaccessible observation.
- When the owner raises an idea, a request, or a question in the middle of a card, finish the card's remaining steps first, or defer the card openly: mark it deferred in the session map with the reason, and bring it back before the session's last launch or record it as not run. A card that is neither finished nor deferred is silently lost, and its gap surfaces only at the campaign closure, when another launch is the only way to fill it.

## Fixture Patterns

### Recovery And Timing Checks

- Before replacing a fixture, load its recorded dimension and chunk, clear it using its recorded handle or UUID, and verify that UUID is absent in the loaded area. A `notLoaded` result leaves its removal unproven. Retain the prior UUID and resolve the old fixture before spawning a replacement.
- After an unexpected combat result, preserve the relevant records and put the operator and fixtures in a safe state before diagnosis. Spectator mode is useful outside the measured step when it fits the scenario. Re-establish the card's required game mode, health, targets and geometry before retrying. Inspect post-hit positions when knockback could change the behavior under test.
- When a command applies a vanilla effect that updates on a later tick, wait for that update and inspect the resulting state before using it in an assertion. Healing checks establish the health deficit first, then measure health and the affected mod state after application.
- In a logout continuity check, establish that the relevant chunks remain loaded while the player is absent. Verify the same fixture UUIDs and rebind the session operator after reconnect when needed, using the current inbox/operator identity. For an unload check, record actual unload and reload observations and distinguish them from other reset causes, such as an elapsed timeout. Keep the return inside competing deadlines when that is the control the check requires.

### Reusable Fixture Shapes

These fixture shapes have held up across sessions. Use them before inventing a new one.

- **A sky platform at fixed coordinates.** A bundle teleports the operator to an absolute position high above any terrain (for example `201 151 201`), waits for the chunks, fills a stone platform under that position, teleports again, and builds the fixtures on the platform with name signs. Every later bundle then uses the same absolute coordinates, in any world, with no dependence on where the owner stands or what the terrain is. Build fixtures from blocks that do not fall. The development dedicated server has its own world, a different save from the client's: a scenario that runs there builds its platform there first, because fixtures built relative to the player break on ordinary terrain.
- **A carved room in the Nether.** The same idea below the bedrock roof: teleport to an absolute position around y 100, fill a box of air, lay a floor, and build on the floor. The room needs no portal search once the operator is in the dimension.
- **A platform far from the dragon in the End.** Around `301 151 301` there is only void: the dragon stays near the center and the outer islands start much farther out.
- **Portals from a bundle.** An obsidian frame with a fire block inside lights a Nether portal; an `end_portal` block set in a floor sends the operator to the End from any dimension. Give a floor portal a sign or teleport the operator onto it.
- **One pick per fixture, then the record.** A fixture bundle records its own blocks and the operator position at the end; a check bundle after the owner's hit records the same absolute slots, the tile entity tags, and the inventory. A separate kit bundle switches the owner to survival with an empty inventory just before the hit.
- **A config variant per launch,** kept as a copy in the staging folder with the file as the game rewrote it, and the original restored after the session.
- **A game-owned record for a credited kill.** To show that a kill is credited to the player, read a scoreboard objective on a kill statistic (for example `stat.killEntity.Pig` for a pig, or `totalKillCount`), set to zero before the kill, instead of a drop the player can pick up.
- **A superflat world spawns slimes** in its slime chunks (about one chunk in ten) below y 40, at any light level, and `structures=false` does not stop it. Turn mob spawning off and pass through peaceful in the first bundle (Card-Writing Rules), or use a default world type.

## Evidence Handoff

The owner performs the interaction. The agent collects every accessible current and rotated log, generated file, command result, counter, artifact, or other planned evidence after the card. Copy each launch's current log, and the owner's own screenshots from that launch's `screenshots` folder, into the staging folder as soon as the launch ends, not only at the close, with absolute paths, and confirm the copy exists before the next launch rotates the log; a rotated log can still be recovered from the `<date>-<n>.log.gz` files, but a staging copy that silently failed is found only at the campaign's closure. `tools/session-log/session-log.cmd` reads the current and rotated logs, finds each launch, and slices the toolkit records and log lines between two marks or around one bundle run.

When the toolkit can take a screenshot of the owner's client, a still visual result is accessible evidence: the agent requests the screenshot and reads the image itself. A screenshot shows the chat lines and toasts of the moment: bundle output and command feedback cover the lower left for about ten seconds (200 ticks), an open chat screen stays until closed, and a new world's tutorial toast covers the upper right (from `1.9.0`, `hide=toasts` leaves the toasts out and `client.dismissTutorial` keeps the tutorial away). From toolkit `1.8.0` a screenshot with `hide=chat` leaves the chat lines out of that picture and one with `hide=hud` the whole HUD (`guidelines/agent-diagnostics-toolkit.md`, Other Capabilities To Plan Around), which replaces the wait below in the development client; read the picture anyway, since a HUD-caching mod in a pack can keep the chat in it (Test Instance in `guidelines/project-defaults.md`). From `1.9.0` a bundle the inbox starts keeps its command feedback out of the chat (quiet runs, same guideline, Command Inbox), though chat a command sends by itself still shows. From `1.10.0`, when the owner has chosen `client.hideChatHistory`, no chat line shows in a picture, but an open chat screen still shows the typed line and a failure line also shows in the prompt panel (same guideline, Safe Baseline Environment). Without `hide`, a bundle that takes a screenshot the agent will read turns command feedback off (`gamerule sendCommandFeedback false`, back on in the teardown), closes any open screen first (`devtool client close`), and waits at least 220 ticks after its last chat line before the shot; a card that reads a HUD corner also clears what covers that corner and names the position from the HUD's own anchor. A screenshot captures the screen when the request runs, so a hover state is pictured as follows:

- For an item's tooltip, use the toolkit's tooltip step with `screenshot=` (from `1.7.0` in the inventory, from `1.9.0` in an open container with `client tooltip container`).
- For another hover state, send the request only after the owner reports the hover, a number of seconds after the answer that the card states, or ask the owner to press F2 and read the image from the `screenshots` folder.
- Prefer the agent's still, because an F2 picture that was never saved is found only when the agent looks for the file.

Keep motion, sound, and feel as owner checks.

A toolkit screenshot through the command inbox is a server command for a player in a world. A screen shown while no world is open (the title screen, a menu, the Disconnected screen, a loading screen) cannot be requested that way. From `1.9.0` the client request channel's `screenshot <label>` pictures it and its `screen` lists the buttons (`guidelines/agent-diagnostics-toolkit.md`, Client Request Channel), and the agent reads the picture. The channel cannot picture one of Forge's startup questions, which holds the client while it shows. For that screen, and for any menu with an older toolkit, read what the log records about it, and keep its look as an owner check, with an owner F2 screenshot when a picture is needed. A card that asks for F2 starts with clicking into the game window. After the owner's report, the agent finds the client's `Saved screenshot` line in the log and the file in the `screenshots` folder while the screen is still there, and asks again at once when either is missing.

A file the game writes and later removes or rewrites (a pause note, an inbox `status.json`, a lock or secret file) is evidence only as a copy taken when it is read: by the close it is gone or changed, and a read that exists only in the agent's own output cannot be opened by a reviewer. Copy it into the staging folder, with the time in its name, in the same command that reads it. For an absence check, keep the exact command with the absolute path it read, next to an earlier read through the same path that found the file, so the check is seen to be one that could have found it.

Use **Owner checks** only for evidence the agent cannot reliably obtain, such as:

- Visual layout or animation.
- Audio.
- Perceived input or interaction behavior.
- Real multi-client privacy or isolation. A second development client on the same machine can cover an observer's view: [Second Development Client](../stages/7-implementation.md#second-development-client).
- Behavior in an external environment whose files the agent cannot access.

Use **I will verify** for accessible authoritative evidence. Do not ask the owner to transcribe it. A self-reported diagnostic still requires the independent corroboration defined by the issue's Manual Observability contract.

Before recording a card result, compare the bundles that started since the previous card (the toolkit's `BUNDLE_START` records, sliced with `tools/session-log`) with the bundles the card's steps name. A step with no start record means the card's claim was not exercised: say so and rerun the step instead of scoring the card from the owner's `Done`. A card whose owner or agent step was skipped is recorded as not run for that step, with the skipped step named, never as passed; its criterion stays open until the step is run or the owner accepts the limit.

Write a launch script so that it stops when a setup step fails, and before citing a run confirm that its setup succeeded; a line that only a failed setup produced is not evidence.

For stateful, failure-sensitive, or fixture-sensitive cards, inspect the planned evidence before sending the next card. For independent visual cards, a small batch may be completed before log inspection when the shared evidence remains attributable.

## Failure And Revision

When the owner reports a mismatch:

- Stop dependent cards.
- Preserve the current state when it may help diagnosis; otherwise give an explicit cleanup step.
- Inspect accessible evidence before asking the owner to repeat the check.
- Ask only for the missing observation needed to distinguish plausible causes.
- If the fixture, command, or expected result was wrong, correct the card and explain the material change.
- Do not count a check as passed merely because the owner completed the actions.
- A result that differs from the card's expected value is a deviation to record at once, never a pass with a new explanation.
- After a change to a hook, a mixin or an integration gate, the rule in [Before The Session](#before-the-session) about a launch older than the last change to an integration or its gate applies to every card that compared "with" and "without": rerun the pair, absence first. For a packaged campaign, stage the packaged jar only after the last look-driven change.
- When a session ends from outside in the middle of a card (a crash, a stop by another project, the game closed early), write that card's running-notes lines at once, with what was and was not observed, before any rerun.
- When the owner changes owner-visible behavior during a card (a design change, not a defect), name at once the approved requirement text the change contradicts and record it in the session notes. Draft the bounded revision for the owner's approval at the campaign close, with the results; the change follows the backward-transition rules in `guidelines/process-control.md`.

## Completion And Cleanup

At the end of the session:

- State which cards passed, failed, were deferred, or were waived.
- Inspect the final accessible evidence and record it in the owning issue.
- Disable temporary diagnostics and restore temporary configuration or world state.
- Reset the test instance to its recorded baseline and remove this project's lock note (Test Instance and Shared Machine in `guidelines/project-defaults.md`): compare the `mods` folder with the template list rather than remembering what was copied, and restore changed configuration from the copy taken before the session.
- State whether the owner may close the client/server or whether another approved session remains.
- Do not make the owner restate successful observations already covered by `Done`.
- When the session ends a campaign, close the campaign through `procedures/close-campaign.md`; the instance reset is its last step, not the session's.
