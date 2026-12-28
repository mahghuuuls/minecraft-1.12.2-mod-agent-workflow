# Agent Diagnostics Toolkit Integration

This file is the authoritative source for selecting and using the optional Agent Diagnostics Toolkit during mod development.

The toolkit is a separate Minecraft 1.12.2 Forge mod. Its current repository is `https://github.com/mahghuuuls/agent-test-toolkit`, and its current release is `1.16.0` (tag `v1.16.0`). The mod and its jar are named **Agent Test Toolkit** and use the identifier `agenttesttoolkit`; its CurseForge page is titled **Agent Diagnostics Toolkit**. It prepares repeatable test environments from JSON command bundles and writes structured diagnostic records into the normal Minecraft log. From `1.3.0` it also has a command inbox through which the agent starts bundles itself (Command Inbox below). From `1.4.0` the agent can also ask the owner's own client to reconnect, respawn, or close the open screen (Client Actions below). From `1.5.0` it can close the game, take the menu steps at the title screen (create or open a world, connect to a local server, quit) through a client request channel, and the inbox can open by itself at the owner's own join (Client Request Channel and Command Inbox below), so a whole session can run while the owner only launches the game. From `1.6.0` the host is recognised whatever the case of the launch name, a bundle result file says which run it is (`channel`, `caller`, `requestId`, `startedAtMillis`, `world`) and the inbox answer of a `run` names it (`resultFile`). From `1.7.0` the agent can also make small player inputs on the owner's own client: select a hotbar slot, one right or left click, a held button, a drop, the inventory, and an item's tooltip with its lines as text, each with an optional delay and screenshot (Player Actions below); a reconnect can log the player out, with one record at the return (Client Actions below); and on the development dedicated server a proven local join can receive operator rights for the session (Command Inbox below). From `1.8.0` a screenshot can leave out the chat or the whole HUD, a pause note says why a single-player request waits, a wait can last until chunks are decorated, and new inspections read light, chunk state, block positions, item pickups and health (Other Capabilities To Plan Around and Command Inbox below). From `1.9.0` the agent can press keys by name, turn the view and face a target, click through routes that other mods hear, and read and click open screens and container tooltips (Player Input below); the client request channel can close a screen that pauses single player, report or answer the questions a world asks as it opens, and read or picture a menu and a mod's Mods list entry (Client Request Channel below); bundles the inbox starts are quiet by default, prompts show in the toolkit's own panel, and a screenshot can leave out the toasts (Command Inbox and Other Capabilities To Plan Around below). From `1.10.0` a command that matches nothing fails unless it is one of five removal commands or declares the key (Tolerated Failures below); a bundle can wait for the client's answer to a step and name the entity a click must hit (Waiting For The Client below); it can read and check one NBT value, check any entity's health, and wait for a picture to be saved; single inbox requests are quiet; and the client can hide the chat history (Safe Baseline Environment, Command Inbox and Other Capabilities To Plan Around below). From `1.11.0` the agent can hold the game's pointer over a point of an open screen (a hover tooltip, also in other mods' screens) or park it, type into the focused field, and open a mod's config screen, and a screen click goes through the game's mouse input by default, so mods that listen for a person's click receive it (Screens below); a bundle can send a step to another player's client and wait until that client is ready (Another Player's Client below); a bundle stops when its operator dies, can wait for a record, a log line, or the server's view of a turn or a hotbar pick, and a turn right after a teleport waits for the teleport (Waiting For The Client below); and the client request channel can work in a screen that pauses single player and quit from inside a world (Client Request Channel below). From `1.12.0` a hover says what it watched and can probe several points without failing (Screens below); the server can hold a player in place, move a player to another dimension without a portal, and mount or dismount a player (Holding, Moving And Riding below); the client can read the camera and log Forge's HUD heights; a wait warns when its area gets no random ticks; a hit names its sources, and removals and cancelled joins are recorded (Other Capabilities To Plan Around below); a dedicated server can run requests with no player online, and a bundle the inbox starts binds the inbox operator as the session's operator (Command Inbox below); and a fixture claim refuses a copy of its entity instead of moving to it. From `1.13.0` a bundle can hurt an entity with a named vanilla damage source and read an attribute's limits or one attribute by name (Other Capabilities To Plan Around below); it can wait for a screen, for a client step's picture and for a ready client, and a single inbox request can wait (Waiting For The Client, Another Player's Client and Command Inbox below); a hover and a button or point click can hold Shift, Ctrl or Alt, and a window in the back can get the game's own focus (Screens and Player Input below); the client request channel answers a join step only once the player is in the world (Client Request Channel below); and queued keys work on Cleanroom 0.7.16 and later. From `1.14.0` a bundle command can be required to fail with a named reason (Commands That Must Fail below); a screenshot can measure a colour or a part of the picture, be taken from another side, and repeat as a burst that becomes a video, a GIF or one sheet of pictures, and the client can record a person's input, sounds, particles, the camera or frame times, and read a player's body pose (Pictures And Recordings below); the server can set a held slot (Other Capabilities To Plan Around below); and the server inbox can open in single player (Command Inbox below). From `1.16.0` the server can keep land loaded and working with no player near, compare, count and update blocks, measure its ticks, and compare the items a player holds (Other Capabilities To Plan Around below); a picture can wait for its land, and one command takes pictures from a list of places (Pictures And Recordings below); the inboxes can run commands of other mods that a person listed (Command Inbox below); and `connect` can try again when a server stays silent (Client Request Channel below).

It is a development aid, not a library API for the mod under development.

## Project Setup Decision

During Project Setup, resolve exactly one preference:

- **Prefer:** Use the toolkit when it is compatible with the approved development runtime and a verified artifact is available.
- **Ask each project:** Present the choice during each Project Setup.
- **Do not use:** Do not install or plan around the toolkit unless the owner overrides this preference for the active project.

Read the preference from the [local owner defaults](process-control.md#local-owner-defaults) when available. If the owner answers during Project Setup and wants the answer reused, save it there. A saved **Prefer** or **Do not use** answer removes the repeated setup question. A later project-specific instruction takes precedence.

The project-specific setup artifact must record:

- The selected use decision and source of that decision.
- The pinned toolkit version and artifact identity, or when they must be resolved.
- The acquisition and installation method.
- The client, integrated-server, and dedicated-server environments that will contain it.
- Whether client defaults or operator join automation are enabled, and the client default values.
- Whether the command inbox is enabled, whether it opens by itself at the owner's join, and in which runtimes.
- Whether client actions and the client request channel are allowed, and in which runtimes.
- Known compatibility limitations.
- The location of the toolkit feedback log when use is selected.

For an isolated profile, use the selected Toolkit release from an authorized source. For a shared test instance that already includes the Toolkit, record its control settings in the baseline and verify the installed JAR against the pin before reuse. Apply the project's approved Toolkit settings only in authorized environments.

Do not block the first design stages merely because a release artifact is not yet available. Make artifact acquisition and verification due before the first validation card that depends on the toolkit.

## Acquisition And Dependency Boundary

Use a released, versioned JAR whenever possible. Prefer acquisition sources in this order:

1. A verified CurseForge or other approved distribution file with an immutable file identity.
2. A verified GitHub release asset.
3. An owner-provided local release JAR.
4. A JAR built from a pinned source revision in a separate toolkit checkout, only when no suitable released artifact exists or toolkit development is itself in scope.

Record the source URL or local source, version, file name, and SHA-256 hash. Do not silently replace the artifact during an active validation campaign. A version change requires renewed capability inspection and invalidates evidence that depends on the previous version unless the issue explains why it remains applicable.

The toolkit must be development-runtime only:

- Do not add it to the mod's compile API or implementation classpath unless a separately approved feature intentionally integrates with a public toolkit API.
- Do not shade, embed, relocate, or copy its classes into the shipping mod JAR.
- Do not declare it as a required player dependency in shipping metadata, publication relations, or public installation instructions.
- Do not include its JAR in a release handoff for the mod under development.
- Inspect the generated mod artifact and dependency metadata when the build configuration could accidentally package or publish it.

When the selected template supports a development-only runtime configuration, use that configuration and its required deobfuscation mechanism. The agent-managed test instance may instead receive the pinned release JAR directly in its `mods` directory. Do not assume that the same obfuscated JAR can be dropped into a deobfuscated `runClient` or `runServer` environment; verify the selected template's local-file or remote dependency path. The exact Gradle notation is template-specific and must be verified against that build rather than copied from another project.

Do not clone the toolkit repository into every mod project. A source checkout is optional reference material under `workspace/dependencies/` when exact source inspection is needed, and it remains a separate repository. The released JAR is sufficient for normal use.

### Changing The Pinned Version

The agent may move a project's pin to the latest published stable release in the Toolkit's own repository (`mahghuuuls/agent-test-toolkit` on GitHub) without asking the owner. This standing rule authorizes the steps below, except where step 3 says to ask first. It does not cover:

- An unreleased build, a prerelease, a version other than the latest stable release, or a JAR from any other source. Each needs the owner's request.
- A project whose owner asked to keep a version, or whose [local owner defaults](process-control.md#local-owner-defaults) answer **Ask first** for new Toolkit releases. In such a project, tell the owner about the newer release and wait for the answer. A blank or missing default keeps the standing rule.

An owner's request for a version authorizes the same steps for that version.

1. **Find and verify the release.** Read the releases of the Toolkit's repository. Take the latest stable release, unless the owner named a version. Under the standing rule, take the JAR from that GitHub release; for a version the owner requested, the acquisition order above applies. Compare the JAR's size and SHA-256 with the values the release lists. When a value is missing or differs, keep the old pin and tell the owner. Record the source, version, file name, size and SHA-256. A version newer than the pin but not released is not a candidate.
2. **Read what changed.** Read every changelog entry between the pinned version and the new one, the **Changed** and **Compatibility** parts first, and this guide's notes for those versions. Search the project's own bundles, session maps, test cards and scripts for each changed behaviour (for example, from `1.10.0` a `testfor` that matches nothing fails, Tolerated Failures below; from `1.11.0` a bundle stops when its operator dies, and a direct screen click records `route=direct` instead of `route=screen`, Screens and Waiting For The Client below; from `1.12.0` a fixture claim, list, clear or release that met a copy of its entity refuses or forgets instead of moving to it, so a `stopOnFailure` bundle that copies a fixture's NBT stops there, and an inbox bundle that needs `${operator.name}` now runs, Command Inbox below; from `1.13.0` `inspect attributes` takes a second word as an attribute name and fails when the target lacks it, a single inbox request with `wait=started` or `wait=done` is answered when its wait ends instead of refused, the client request channel's `connect`, `open` and `create` answer later, a hover without a picture writes no `picture` field, and a second picture under one label for one player in one tick is refused `devtool.screenshot.labelInUse`, Command Inbox, Client Request Channel, Waiting For The Client and Other Capabilities To Plan Around below; from `1.14.0` a `SCREEN_BUTTON` of a client request channel `screen` request has the button's own `id`, and the request's id is in `requestId`; from `1.15.0` a `client hover ... wait=started` goes on when the pointer is in place, so a hover with `item=` or `screenshot=` needs `wait=done`, and a delay after a nested `devtool run` counts from that run's end; from `1.16.0` a refused `badArguments` answer always has a `detail`, and `await client` right after a `client reconnect` waits until the client is back). List every project file the change affects.
3. **Wait or ask first when needed.** When a validation campaign is active, finish or close it before the switch; do not replace the JAR during it. Ask the owner before going on when the new version changes the shared test instance's baseline (Shared Test Instance Preparation in `guidelines/project-defaults.md`), or when the change would alter an approved requirement, test card or bundle beyond a mechanical update.
4. **Switch.** Record the new pin as a Project Setup amendment. Its approval is this standing rule or the owner's request, and the amendment names which one. Replace the JAR in the development runtimes through the template's development-only path (Runtime Placement above), and in each isolated runtime profile the project still uses (refresh or prepare under [Isolated Cleanroom Validation](../procedures/isolated-cleanroom-validation.md#preparation); an older prepared runtime stays as it was). A managed profile cannot follow when the manager's recipe does not list the new version ([Managed Inputs](../procedures/isolated-cleanroom-validation.md#managed-inputs)). Update the project files from step 2 that need only a mechanical change, such as a declared tolerance or a wait in place of a fixed delay, and record each.
5. **Confirm.** At the next launch, confirm the loaded version from the startup log and the capability command, and read the new version's `AGENTS.md` before writing bundles for it. Evidence gathered with the earlier version stays valid only where the issue explains why the change does not affect it.
6. **Report.** Record the change in `project-status.md` and the setup amendment, and tell the owner in a few lines: the old and new versions, what changed for this project, what was updated, and what still waits for a decision.

CurseForge availability affects only the preferred acquisition method. It does not block designing the integration or using another verified release artifact. Do not invent CurseMaven coordinates before the approved file is publicly available and its project and file identifiers have been inspected.

## Runtime Placement

Toolkit observation and commands execute on the logical server.

- For singleplayer, install the toolkit in the development client runtime, which also hosts the integrated server.
- For a dedicated-server check, install it in the dedicated server runtime.
- Install it on the physical client when client defaults (Safe Baseline Environment), screenshots on request, client actions, or the client request channel are required. Everything else acts on the server.
- From `1.3.0`, a client without the toolkit can join a server that has it (observed for `1.3.0`). For an earlier pinned version, do not assume that topology unless it is verified for that version.

Start a toolkit-assisted session by confirming the live build and environment with its capability, environment, and mod-list commands. Exact commands and record shapes belong to the pinned toolkit version's `AGENTS.md`; read that file before authoring bundles. This workflow records how the toolkit is used, not a frozen duplicate of its entire command surface.

Keep the selected toolkit available during gameplay validation. Its exclusion from the shipping artifact and dependency declarations is checked through build configuration and archive inspection. Plan a separate toolkit-free launch only for a concrete masking or accidental-dependence risk that those checks and existing evidence cannot resolve. Record the question and why runtime absence is necessary. Choose fresh or reused worlds from the save-state requirement independently of toolkit installation.

### Temporarily Replacing an Older Packaged Toolkit

If the test pack includes a Toolkit version older than the verified compatible release pinned for the campaign, the agent may stage the pinned JAR for the approved test. Tell the owner before launch which version the pack supplied, which version the test will use, and why. Record both versions and JAR hashes in the campaign evidence.

Follow [Shared Test Instance Preparation](project-defaults.md#shared-test-instance-preparation). Include both JAR paths in the lock note and save the original JAR in the campaign staging folder before replacing it. Keep only the replacement Toolkit JAR in the loaded mod folders. Check its configuration against the pinned version's instructions and confirm the loaded version in the startup log before running the cards.

On completion or abort, close the game, remove the staged JAR, and restore the original JAR and configuration. Confirm the original hash and the recorded instance baseline before releasing the lock.

## Safe Baseline Environment

The recommended disposable-world baseline is:

- Creative mode for the test operator.
- `keepInventory` enabled.
- Natural mob spawning disabled.
- Client brightness set to the brightest supported vanilla value.
- Client music volume set to 0 percent and master volume to 50 percent.
- Client weather, hostile, friendly and ambient sounds set to 0 percent, so the owner hears the mod and not the world.
- The tutorial's hints dismissed, so they never cover a test or a picture.
- The client keeps running when its window loses focus, so a test does not stall while the owner reads a card or a terminal takes focus. In single player a paused game runs no ticks, so a wait, a checkpoint or an inbox request would stop with it.

`owner-defaults.md` may set other values; apply those instead.

The world settings are ordinary Minecraft commands in a bundle. The client settings are opt-in toolkit configuration, because logical-server commands cannot change physical-client options. With `1.3.0` or later, the development `run/config/devtool/devtool.cfg` carries them like this (keys as the pinned `AGENTS.md` names them):

```text
client {
    B:applyOnJoin=true
    D:brightness=1.0
    D:musicVolume=0.0
    D:masterVolume=0.5
    D:weatherVolume=0.0
    D:hostileVolume=0.0
    D:friendlyVolume=0.0
    D:ambientVolume=0.0
    B:noPauseOnLostFocus=true
    B:allowActions=true
    B:requestChannel=true
    B:dismissTutorial=true
    B:leaveMouseAlone=true
}

inbox {
    B:enabled=true
    B:openOnLocalJoin=true
    B:localJoinOperator=true
}
```

`allowActions` exists from `1.4.0` and lets the toolkit act on this client (Client Actions). `requestChannel` and `openOnLocalJoin` exist from `1.5.0`: the first lets the client take menu steps from request files (Client Request Channel), the second lets the inbox open by itself at the owner's own join (Command Inbox). `localJoinOperator` exists from `1.7.0` and acts only on the development dedicated server: a join that passes the local-join proof gets operator rights for the session, so the inbox opens with no `ops.json` entry; the toolkit takes them back at the leave, at an orderly stop, and at the next start after a killed process, leaves a player already in `ops.json` as it is, and gives nothing on an online-mode server. Each step writes an `OP` record. `dismissTutorial` exists from `1.9.0`: it sets the tutorial to done at the first title screen of a launch, and the game saves that in `options.txt`, so it stays after the key is turned off. Set all of them, and `inbox.enabled`, only in the development runtimes and the agent-managed test instance. None of them needs `applyOnJoin`. Check the key names and value types against the configuration file the pinned version writes before editing it. The client applies the brightness, volume and pause settings once per launch, at the first world join, and saves them to `options.txt`, so they stay after the key is turned off; F3+P in game turns the pause back on. A volume key left at its default (`-1`) leaves that category alone. Before `1.3.0` only brightness and music are toolkit settings: set the rest in the development `run/options.txt` (`soundCategory_master:0.5`, `soundCategory_weather:0.0`, `soundCategory_hostile:0.0`, `soundCategory_neutral:0.0` for friendly creatures, `soundCategory_ambient:0.0`, and `pauseOnLostFocus:false`) with the game closed, or ask the owner to set them once.

**Leaving the owner's mouse alone.** From `1.15.0`, `B:leaveMouseAlone=true` under `client` keeps a test game from moving, hiding or holding the mouse on its own, so the owner can use the computer while a test runs. Set it in every development runtime, isolated runtime and agent-managed test instance; `tools/cleanroom-runtime` writes it unless the profile says otherwise. The client reads it at game start only. An owner's click inside the window takes the mouse for play, so an owner-assisted card works as before. Turn it off only for a card about a mod that reads the real mouse itself (`Mouse.getDX`, `Mouse.isGrabbed`, such as a wheel menu that follows the hand), and tell the owner before that launch that the mouse can jump. It was tested on Windows; on macOS the game can still take the mouse. It does not keep the window behind the owner's work ([The Game Window](../procedures/isolated-cleanroom-validation.md#the-game-window)).

**Hiding the chat history.** From `1.10.0` the client option `B:hideChatHistory=true` under `client` starts the game with the chat lines hidden, and the "Toggle chat history" key (Controls, category "Agent Test Toolkit", unbound until someone sets a key) turns them off and on until the game closes. The toolkit's docs offer it to a person who watches an agent drive the game; they do not make it a default, so it is not part of the baseline above. Set it only when the owner chooses it (a saved owner default counts), and then only in the development runtimes, the isolated runtimes and the agent-managed test instance. For an isolated runtime, set `hideChatHistory` in its profile (`tools/cleanroom-runtime/README.md`); the tool owns that runtime's `devtool.cfg`. It needs no `applyOnJoin`. The client reads the option at game start only, so change it with the game closed. Nothing is saved: a game started without the option shows the history. Each change writes a client `CLIENT_OPTION` record. While the history is hidden:

- No chat line is drawn in play or in the open chat screen, so a picture without `hide` has none. Every line still reaches `latest.log`.
- The chat screen still shows the line being typed, its box, and a list of several tab completions. A picture with the chat screen open shows them.
- A failure line of a quiet run or a quiet request also shows in the prompt panel for 10 seconds, in red under any checkpoint, when the server and the client both have `1.10.0`. A picture taken then shows it there.
- A card cannot ask the owner to read a chat line. Read it from the log instead.
- The client's records name the open chat screen `com.mahghuuuls.agenttesttoolkit.client.HistoryHiddenChat` instead of `net.minecraft.client.gui.GuiChat`. Write a card's expected screen class for the setting in use.
- A HUD mod that draws the chat its own way may still draw it. Read the picture. With Gnetum 1.4.3 and Universal Tweaks 1.21.0 the hidden history showed no line in play (seen on Cleanroom), although a screenshot's `hide=chat` still leaves the chat in the picture there.

A reusable baseline bundle may use this shape after its commands have been checked against the pinned version:

```json
{
  "workflow_safe_baseline": {
    "description": "Apply safe defaults for a disposable creative test world",
    "stopOnFailure": true,
    "commands": [
      "gamemode creative",
      "gamerule keepInventory true",
      "gamerule doMobSpawning false",
      "devtool environment",
      "devtool inspect player",
      "devtool mark BASELINE_READY"
    ]
  }
}
```

This bundle does not create or reset an arena, clear inventory, kill entities, or alter the day/weather cycle. Add those only to a scenario that needs them. The client settings stay in the configuration above.

Client settings and join automation are both opt-in because they mutate persistent application or world state. Enable them only when the owner selects them for the active development environment.

An operator join bundle must be:

- Restricted to a disposable development world or server.
- Idempotent.
- Limited to the approved baseline and other explicitly approved safe setup.
- Free of arena reset, arena clear, inventory clearing, entity killing, broad teleportation, or other destructive scenario-specific work.

Keep destructive or feature-specific setup in the named test bundle the owner deliberately runs. Never enable login automation in an external multiplayer server, normal play world, or modpack instance without explicit authorization for that exact environment.

## Bundle And Evidence Workflow

Before a Gradle launch, inspect tasks that synchronize toolkit configuration, bundles, inbox files or results into the runtime. Preserve prior evidence outside their destinations before synchronization. Supply launch inputs from the task's source or stage them after synchronization. After synchronization, read back the generated settings and verify the deployed bundle contents against the planned inputs before sending requests. Settings consumed at client startup must survive synchronization before the game process starts.

Use the toolkit to reduce deterministic command transcription, not to hide the test from the owner:

1. The agent writes or updates the scenario bundle in the active runtime.
2. The agent starts the bundle itself through the command inbox (next section). Without the inbox (a version before `1.3.0`, or the inbox not enabled for that runtime), the owner runs one named bundle command instead.
3. The agent makes the player inputs the pinned version supports (from `1.7.0`, Player Actions; from `1.9.0`, Player Input); the owner performs the rest of the gameplay actions in the test card.
4. The agent reads the bundle's result file and the accessible current or rotated log, and attributes the records to the issue and card.

From `1.3.0` the toolkit reloads bundles and configuration at every world start, so the owner no longer types `devtool reload` after opening a world. A bundle file changed while a world is open still needs a reload: the agent sends `reload` through the inbox, or the owner types it.

If the owner would otherwise type a deterministic multi-command setup, reset, inspection, marker, or cleanup sequence that the selected toolkit supports, move that sequence into a project-owned bundle. Keep the individual commands readable in bundle source and evidence documentation. Keep physical gameplay actions the pinned version cannot make (before `1.9.0` aiming, walking and other mods' screens; from `1.9.0` the limits in Player Input), visual observations, audio observations, and subjective interaction quality in the test card.

Every setup bundle should normally:

- Start a named diagnostic session.
- Establish or reset the complete starting state. In a world that shares other mods' world generation (a pack profile), this includes clearing the scene area of entities and blocks those mods can bring there, such as mobs from a nearby structure.
- Inspect relevant bypass state such as game mode, held items, inventory, or target state.
- Enable only the narrow event categories needed for the test, after noisy setup actions finish.
- Place a mark immediately before each owner action whose absence would otherwise be ambiguous.
- End with a clear readiness mark after required delays.

Provide an idempotent teardown bundle when the scenario changes persistent state. Disable logging early during teardown. Arena creation, reset, and clear are destructive within their bounds and belong only in disposable test environments.

The toolkit complements the mod's own diagnostics. It can record generic game events and exposed state, but it cannot explain which internal branch, formula, synchronization decision, or compatibility path the mod used. Keep mod-specific diagnostics when an acceptance criterion depends on those decisions.

Toolkit logs are evidence only when the setup is also evidenced. A missing event is ambiguous if the category was disabled, a filter excluded it, the owner never reached the action, the wrong process log was inspected, or a restart rotated `latest.log`. Follow the pinned toolkit guide and the evidence rules in `stages/7-implementation.md`.

### Tolerated Failures

A command whose success is the evidence never carries `toleratedFailures`: a tolerated check that fails still ends the bundle with `failed=0`. Tolerate only scene preparation and cleanup commands that may find nothing to do (a fill over the same block, a kill with no match, a clear of an empty inventory). A proof names the checked command's own result line, not the bundle's `failed=0`.

What the Toolkit tolerates by itself depends on the pinned version:

- **Up to `1.9.0`.** The Toolkit tolerates, for every command and whatever it declares, a failure that only says nothing matched (`commands.generic.selector.notFound`, the entity and player forms of it, and `commands.clear.failure`). A `testfor` that finds nothing therefore gets a `TOLERATED` record and the bundle still ends with `failed=0` (observed with 1.9.0). With such a version, do not use `testfor` as a check; use `scoreboard players test` on an objective, or read the state with an inspection.
- **From `1.10.0`.** Only five removal commands pass on "nothing matched" without a declaration: `kill`, `clear`, `effect <target> clear`, `scoreboard players reset` and `scoreboard players tag <target> remove`. Each writes a `TOLERATED` record with `source=builtIn`. Every other command that matches nothing fails unless its step declares the key, `testfor`, `execute`, `tp`, `teleport` and `give` included. A `testfor` is then a check again, and the rule above still applies to it: it carries no `toleratedFailures`. A bundle written for `1.9.0` that relied on a scene step matching nothing (a `tp` of a fixture that may be gone) now fails there; declare the key on that preparation step only.

From `1.10.0`, `TOLERATED` carries `source=builtIn` or `source=declared`, and `BUNDLE_END`, the result file and the inbox answer of a `run` add `toleratedBuiltIn` and `toleratedDeclared` beside `tolerated`. A key the step declares counts as declared even when the built-in list covers it. Read which steps were tolerated from the `TOLERATED` records, not from the counts. The one-line output of `tools/devtool-inbox` prints `tolerated` only; its `-Json` output and the result file carry the split. From `1.14.0` `TOLERATED` has `detail` when the failure says more than its key, such as `step-refused:screenOpen`.

### Commands That Must Fail

From `1.14.0`. To prove that a mod refuses a command, give that step `"expectFailure": { "key": "..." }` or `"expectFailure": { "detail": "..." }` in the bundle, not `toleratedFailures`: a tolerated step also passes when the command succeeds, so it proves nothing. The step passes only when the command fails with exactly that text. A success or another failure fails it with `devtool.assert.failed`.

- Prefer the key. To learn both texts, run the step once with any `key`, and copy `key` and `detail` from the `ASSERT` record. Check the text against the expected behavior; do not just accept what the run gave.
- Read the `ASSERT` record with `predicate=command.failure` as the evidence. The step counts as neither failed nor tolerated, so `failed=0` alone does not show that it ran.
- It proves the refusal only. Check in a later step that nothing changed.
- A toolkit older than `1.14.0` does not know the word, and the bundle fails at that step.

## Command Inbox

From `1.3.0`. The pinned version's `AGENTS.md` owns the request lines, the result-file fields, the records and the refusal reasons; read its inbox section before the first request. This section says how the workflow uses it.

**Where it may be enabled.** Set the toolkit's `inbox.enabled` key, from `1.5.0` `inbox.openOnLocalJoin`, and from `1.7.0` `inbox.localJoinOperator` (it acts on the development dedicated server only), to true only in the development runtimes and the agent-managed test instance, and record that in the project setup. Never in an external server, a normal play world, or a modpack instance outside the approved test scope. Restore the recorded baseline settings when resetting the test instance.

**Who opens it.** From `1.5.0`, with `inbox.openOnLocalJoin` on, it opens by itself (`INBOX action=opened reason=localJoin`) when the owner joins from their own computer: as the single-player host with cheats on (the development client, or the test instance in single player), or as an operator on the development dedicated server whose client shares the server's `run` folder and connects through `localhost` (the server writes `config/devtool/local-join.secret` at its start and the client sends it back). From `1.7.0`, with `inbox.localJoinOperator` on, that proven join is made an operator for the session (`OP action=granted reason=localJoin` before the `INBOX` record), so `ops.json` needs no entry; a player already listed there is left as it is (`OP action=kept`). Nobody types anything then. It does not open by itself for a client from another folder, such as the test instance joining the development server, for a LAN address, or for a non-operator; there, and with an older toolkit or the key off, a person opens it by typing `/devtool inbox open` in chat. A bundle cannot open it; do not try through a bundle or a join hook. It opens again by itself, or must be typed again, after anything that closes it: the owner leaving or reconnecting by hand, a server stop or restart, another world. From `1.4.0` a reconnect the agent asks for with `client reconnect` does not close it: the inbox is suspended while the client is away and resumes when it is back (Client Actions). Before each request, check that `status.json` exists in the inbox folder; no file means the inbox is closed. A dedicated server stopped by ending its process leaves `local-join.secret` behind; delete it, since only a normal stop removes it.

**What it runs.** A named bundle, `reload`, `save`, `mark`, the read-only inspections, a screenshot of the opener's client, from `1.4.0` the client actions for the opener's own client, from `1.7.0` its player actions, and from `1.9.0` its input and screen steps (Player Input). No vanilla command and nothing else. Up to `1.12.0` a single request cannot wait for the client: from `1.10.0` a request with `wait=` or `waitTicks=`, an entity `expect=` on a click, a hold or a `face`, or `client await`, fails with `devtool.client.waitOutsideBundle`. From `1.13.0` a request with `wait=started` or `wait=done` (such as `client respawn wait=done`) runs as a one-step run `inbox-request-<id>` and is answered when its wait ends, with `waited=true`, `durationTicks` and, on a failure, the step's `key` and `detail`; it may run while the operator is dead. A request with only `wait=server` or `expect=`, and `client await`, are still refused. Put such steps in a bundle and `run` it (Waiting For The Client). Anything that changes the world goes in a project bundle the owner can read. Requests run as the player who opened the inbox, with that player's permissions, and the run's `BUNDLE_START` says `channel=inbox`. From `1.12.0`, when such a bundle begins, or after any of its steps starts a session, while a session is active and nobody is bound, the inbox operator becomes the session's operator (`OPERATOR action=bound by=inbox`), so `${operator.name}` and the operator's death stop work without a `session operator` step.

**Commands of other mods.** From `1.16.0`, `inbox.allowedCommands` in `devtool.cfg` names commands of other mods that both inboxes may run as a request of their own, such as `ast build hut 10 70 10`. The list is empty by default. The answer carries `replies`, the lines the command said while it ran, so the agent reads them without the owner's chat. Use it for the command of the mod under test, or of a tool mod, in the places where the inbox itself may be enabled; anything longer still goes in a bundle. A listed command can do all that its mod lets it do, so list only what the test needs, and ask the owner before adding a name: the approval of the test runtime does not cover it. Commands of the game, of Forge and of the toolkit never run this way (`gameCommand`, `verbNotAllowed`). An isolated runtime takes the list from `allowedCommands` in its profile (`tools/cleanroom-runtime/README.md`); a managed profile keeps it empty.

**The server inbox.** From `1.12.0`, `inbox.serverInbox=true` (off by default) opens a second inbox at a dedicated server's start, in `config/devtool/server-inbox/`, which runs requests as the server, so it works with no player online (a server-only check, a dedicated server's own start-up). Its bundles have no operator; `screenshot` and a `client` step that names no player are refused `badArguments` with `detail=needsPlayer`, while `client for <player>` runs. A late failure goes to the server's log. Enable it only on the development dedicated server and an isolated test server, never on a server others can write to: anyone who can write into its folder runs commands as the server. In single player this key does nothing and writes `INBOX action=refused reason=integratedServer`. From `1.14.0` single player has its own key, `inbox.serverInboxSinglePlayer=true` (off by default, read when a world starts; `INBOX action=opened ... world=singlePlayer`), for the development client and isolated test clients only. Opening the world to LAN closes it (`reason=openedToLan`), and while the game is paused nothing is read. `INBOX` records say `inbox=player` or `inbox=server`. Send to it with `tools/devtool-inbox` and `-Inbox` set to that folder.

**Quiet runs.** From `1.9.0` a bundle the inbox starts is quiet: its command feedback and the toolkit's own replies stay out of the chat, the server log keeps the vanilla line, and a failed command still shows one line naming the bundle, the command and the key. Chat a command sends by itself (`say`, `tellraw`, `list`) still shows, and so does a mod command's own reply when the mod sends it straight to the player (`sender.sendMessage`); such a reply needs no `quiet=false`. Write `run <bundle> quiet=false` in the request, or `"quiet": false` in the bundle, when a card needs the feedback on screen. `BUNDLE_END` counts the lines kept back in `chatSuppressed`. A bundle typed in chat, at the console or by join automation shows its chat as before. From `1.10.0` every single request other than `run` is quiet too: a success sends no chat reply, and its answer file and the log carry the result. A failure still shows one red line naming the request (`Inbox request '<verb>' failed: <key>`, a client step as `'client close'`). A client step that a single request sent, and that its client reports refused or failed after the request was answered, shows the same kind of line when the report arrives. So the answer's `done` for a client step means the step was sent: judge it by the client's `CLIENT_ACTION` report, as before. `checkpoint ack` sends no reply when everything it answers came from a quiet run; the panel closing is the confirmation.

**How to send a request.** Use `tools/devtool-inbox/devtool-inbox.cmd` (its README): `send` for one request, `batch` for a list with the answer each line expects, `status` to check the inbox is open. It follows the toolkit's protocol: write `<id>.tmp` in the inbox folder, rename it to `<id>.req`, and wait for `<id>.result.json`. Use a new id for every request: a reused id is refused and never run. Judge the run by the result file's outcome and counters, then read the log records it names. The toolkit never deletes files in the folder; tidy it only while the inbox is closed.

**Single player.** A paused single-player game reads nothing. With the no-pause client default on, only an open menu pauses it; a request that waits longer than expected usually means a menu is open. A screen the owner opens for a card can pause it too (a book or journal, many mods' own screens; the vanilla inventory does not). From `1.9.0` the agent closes it with the client request channel's `close <screen class>`, the class read from the pause note below, as Esc does; a screen that asks a person to decide is refused `confirmScreen` and stays for the owner. Before `1.9.0` such a card ends with the owner closing the screen (Esc) before replying, and the agent sends the next bundle only after that reply. Send what must run before the owner opens the pause menu for a card (to reach the Mods screen, for example), including a closing `client quit`, or ask the owner to return to the game first. From `1.8.0`, while a screen pauses single player, the client keeps `paused.json` in the inbox folder (`paused`, `screen`, `sinceMillis`, `worldTick`) and removes it when the game runs again, and a title-screen request refused `inWorld` carries `paused=` and the screen in its `detail`: read the note when a request waits, instead of guessing. The note is a file the game removes; copy it when it is a card's evidence (`guidelines/manual-validation.md`, Evidence Handoff). From `1.11.0` a bundle and the inbox still wait while single player is paused, but the client request channel works on the pausing screen (Client Request Channel): a mod's config screen opened in a single-player world pauses it, so work in that screen through the channel, or test it on the development dedicated server.

**A mod that blocks the player's commands.** In single player every inbox request runs as the host player. A mod that cancels that player's commands (for example while it holds the player on its own screen) cancels every request, `client quit` included, and the game stays open. On a dedicated server, send such requests to the server inbox, which runs as the server. In single player, from `1.14.0`, turn on `inbox.serverInboxSinglePlayer` and send them to the same folder: its bundles also run while the host is dead. The bundle names the player, since `@s` is the server, and drives the host's client with `client for <player> <step>`. Before `1.14.0`, prepare the save in a launch where the mod does not hold the player, and place a command block chain in it (a repeating block that counts ticks, then chain blocks) that runs `devtool run <bundle>` after a set delay in the world; set `commandBlockOutput` and `logAdminCommands` to `false` so its lines stay out of chat and pictures. End the run with the client request channel's `quit`, which no server command handler sees. Before launching another client in the same run folder, check that no earlier client of it still runs: a stuck client claims the new launch's requests.

**Order on a card.** Run the setup bundle, confirm its result, then send the card; after the owner reports, run the check bundle. The owner never waits on a bundle the agent has not confirmed.

## Client Actions

From `1.4.0`. The pinned version's `AGENTS.md` owns the commands, the refusal keys and reasons, and the records; read its Client actions section first. This section says how the workflow uses them.

**What they replace.** `devtool client respawn` presses Respawn on the death screen; `devtool client reconnect [awaySeconds]` leaves the world and comes back to the same save or server (from `1.7.0`, `devtool client reconnect [awaySeconds] logout` leaves single player as Save and Quit does); `devtool client close` closes the open screen, the chat included; from `1.5.0`, `devtool client quit` closes the game, after the run or request that asked has its answer (in single player the world is saved first; on a server the player leaves as from the pause menu). Use them, through the inbox or inside a bundle, instead of asking the owner to click Respawn, to leave and reopen a world, or to close a screen; before `1.7.0` a card about logout is the exception (Rules for bundles and cards). In an inbox request an action is written without the `devtool` prefix (`client quit`); inside a bundle it is a command (`devtool client quit`). A death card, a rejoin card, a scenario checkpoint across a world reopen, and a long run of reconnects then need nothing from the owner, and the session ends with `client quit` instead of asking the owner to close the game. Keep the owner for what only a person can do or see.

**Where they may act.** They act only on the client of whoever runs them, and only when that client has `client.allowActions=true` (Safe Baseline Environment). The client reads the key when a world opens in single player, and at game start when it joins a dedicated server.

**Reconnect and the inbox.** When the inbox operator's own reconnect takes the client away, the inbox is suspended and resumes when the client is back, and requests written meanwhile run after the return, so a batch can go on across it. A reconnect the client refuses (for example a world open to LAN) leaves the inbox listening. A manual leave still closes it.

**Rules for bundles and cards.**

- Put `client reconnect` last in a bundle: the client leaves about a second later, and the bundle's later steps are lost with it. Do the after-return work in the next request.
- A single-player reconnect stops and restarts the integrated server inside the same game process: static state survives. It does not satisfy a restart card (`guidelines/manual-validation.md`); a criterion about a real restart still needs a process stop.
- A single-player reconnect without `logout` does not log the player out: the server writes no `lost connection` or `left the game` line and fires no `PlayerLoggedOutEvent` (observed with toolkit 1.6.0). From `1.7.0`, `client reconnect <awaySeconds> logout` leaves as Save and Quit does, so `left the game` comes before the world stops (observed in the toolkit's 1.7.0 tests); before `1.7.0` a card about logout needs the owner's Save and Quit, or a reconnect from a dedicated server, where every reconnect logs out. Read those lines before scoring any card that depends on a logout. When the world was opened under a player name whose casing differs from the launch name, the rejoin can restore older player data; check the join name against `Setting user` before a reconnect card, and from `1.7.0` read the `WARNING reason=hostNameCase` record the toolkit writes then.
- From `1.9.0` a `logout` reconnect pauses the game first and leaves once the integrated server shows the pause (`leave=paused`, `leaveWaitMs`); in `1.8.0` it could freeze single player. It ends `failed reason=leaveTimeout` when the pause is not shown within 10 seconds, and `leaveInterrupted` when another screen or a leave by the player comes first, with the player still in the world.
- From `1.7.0` the server writes one `CLIENT_ACTION action=returned` record when a reconnect's client is back, with the player, the request id, the time away and the connection; use it to tie the events of a rejoin to the request.
- Judge a reconnect by its records, not by the request's `done`: the `done` says the request was sent; `CLIENT_ACTION ... result=done` with `awayMs` and `INBOX action=resumed` say the client came back.
- A quit is not a restart card by itself, and nothing starts the game again: the next launch is the owner's. Judge it by `CLIENT_ACTION step=quit result=left`, the world save in single player, and the client process ending.

## Player Actions

From `1.7.0`. The pinned version's `AGENTS.md` owns the steps, their options, the records and the refusal reasons; read its Player actions section first. This section says how the workflow uses them.

**What they replace.** `devtool client select <0-8>`, `use` (one right click), `attack` (one left click), `hold use|attack <ticks>`, `drop [all]`, `inventory`, and `tooltip <slot> [advanced] [shift] [ctrl] [alt]` make the input on the owner's own client through the game's key bindings; each takes `delay=<ticks>` and `screenshot=<label>`, and from `1.8.0` `screenshotHide=chat|hud` for that picture. Use them, through the inbox (`client use`) or in a bundle (`devtool client use`), instead of asking the owner to place a block, use or attack once, draw a bow, drop an item, open the inventory, or read a tooltip aloud. A card whose action is one of these then needs nothing from the owner. Keep the owner for what these and the `1.9.0` input steps (Player Input) cannot do, and what only a person can see, hear or feel.

**Where they may act.** As client actions: only on the client of whoever asked, only with `client.allowActions=true`, and only with toolkit `1.7.0` on that client; an older client is refused at once with `devtool.client.noClient` and nothing is sent.

**Rules for bundles and cards.**

- The player actions never aim or move the player (from `1.9.0` `look`, `face` and keys do; Player Input). A bundle builds the scene, puts the player in place and facing with vanilla `tp` (position and rotation), and checks the target with an inspection (the block below, air where a use places) before the action.
- The client makes the input a moment after the server asks for it, so a `tp` in the next command with no delay can run first, and the click then lands where the new view points (seen with `1.8.0`). Up to `1.9.0`, give the bundle command after a player action a delay of a few ticks (`delayTicks` 5 or more) when that command moves or turns the player. From `1.10.0`, put `wait=done` on the action instead (Waiting For The Client).
- `done` means the input was made, not what the game did. Judge the result by the game's own records and the inspections: a placed block by `inspect block`, a target's health by `inspect entity` or, from `1.10.0`, `assert entity <selector|uuid> health <n>`, the inventory by `inspect inventory`.
- A click-based check records the target the click reported (its entity id) and reads the state of that same entity. A click that reports another target, or one already removed, proves nothing about the entity the card names. From `1.10.0`, in a bundle, `expect=<selector|uuid>` on the click makes that case fail the step (Waiting For The Client). To keep the hit-protection time of an earlier hit from hiding a later one, aim the later hit at a target the earlier hit did not touch, rather than replacing the target between the two.
- Mods that read raw mouse input (Forge `MouseEvent`, `InputEvent.MouseInputEvent`) do not see the click, and a use or attack key bound with Ctrl, Shift or Alt is not pressed although the record says `done`. Keep those keys on plain mouse buttons in the development options. From `1.9.0` reach a raw-mouse handler with a click route (Player Input); before it, test such a handler with the owner.
- The game window may stay behind other windows: every record says `focus`, and with the no-pause client default a click and a held use work without focus (observed in the toolkit's 1.7.0 tests). Digging with a held attack, and a mod that reads its own keys only while the game has focus, do not (Player Input, Rules).
- A hold always ends with a `released` reason (`done`, `left`, `died`, `screenOpen`, `focusLost`, `nextAction`); another player action ends a running hold, unless from `1.9.0` it carries `keepHold=true`.
- The tooltip view writes every line, including those other mods add, as text: up to 200 in the client's record, the first 20 in the server's report, so read long tooltips from the client's log. Held Shift, Ctrl and Alt are refused `modifierUnavailable` only where the toolkit cannot write the key state. The toolkit's 1.7.0 notes said Cleanroom refuses them; its `1.13.0` notes correct that: on Cleanroom 0.7.20 a tooltip and a hover with `shift` wrote `keysSeen=shift`. The view stays open for `showTicks`, and the inbox answers a request when it dispatches it, not when the client reports: wait for the client's `CLIENT_ACTION` report before the next screen action, or it is refused `screenOpen`. From `1.10.0`, in a bundle, `wait=done` on the tooltip step pauses the bundle until that report, which the client writes when the view closes.
- A screenshot with an action saves to the client's `screenshots/` folder; read it as any requested screenshot (Other Capabilities To Plan Around).

## Player Input

From `1.9.0`. The pinned version's `AGENTS.md` owns the steps, their options, the routes, the records and the refusal reasons; read its Player actions section first, with its parts on key bindings, click routes, turning, focus and screens. This section says how the workflow uses them.

**What they replace.** Through the inbox (`client key ...`) or in a bundle (`devtool client key ...`), on the owner's own client:

- `key <binding> press|hold <ticks>|release` presses or holds one key binding, named as in `options.txt` without `key_` (`key.forward`, `key.jump`, `key.sneak`, or a mod's own key). `keys [prefix]` lists the bindings and changes nothing.
- `look <yaw> <pitch> [over=<ticks>]`, `face <selector|uuid>` and `face block <x> <y> <z> [face]` turn the view as the mouse does. `view first|back|front` sets the camera as F5 does.
- `focus lost|gained` does what the game does when its window loses or regains focus, without touching the window. From `1.13.0` `focus gained force=true` gives the game its own focus in a window in the back (Rules below).
- `screen` lists the open screen's buttons and, for a container, its slots. `click slot|button|at`, `scroll` and `tooltip container <slot>` act on the open screen through its own handling, as a person's click does. From `1.11.0` a click goes through the game's mouse queue by default, and from `1.13.0` `click button` and `click at` can hold Shift, Ctrl or Alt (Screens).

Use them instead of asking the owner to press a key, walk, jump, sneak, aim at a target, switch the camera, press a button on a mod's screen, move an item in a container, or read a container tooltip aloud; from `1.11.0` also instead of asking for a hover tooltip, typing into a field, or opening a mod's config screen (Screens). Keep the owner for dragging items across slots, input the toolkit has no step for, a control a screen keeps outside its button list (the Mods list, the world list, Hwyla's configuration screen), and what only a person can see, hear or feel.

**Routes.** A key goes through its binding by default (`route=binding`). `raw=true` also holds it in the keyboard library's own state, for code that reads the keyboard directly. `route=queue` puts a real key event into the game's input queue, so the game posts Forge's `KeyInputEvent` itself; a mod that listens only to that event needs it (Hwyla's configuration key). `use` and `attack` take `route=binding|event|queue`: `event` also posts Forge's `InputEvent.MouseInputEvent` (Spartan Shields' shield bash), and `queue` puts a real mouse press into the queue, so Forge's `MouseEvent` fires (RLCombat's own attacks). Read how the mod under test listens before choosing, and name the route on the card. A key the game reads by its code rather than through a binding, such as F1 or Esc, goes through the queue once an unused binding (`key.spectatorOutlines`) is put on it in `options.txt` for that launch. For a picture without the HUD, `hide=hud` is simpler than F1.

**Where they may act.** As the player actions, with toolkit `1.9.0` on that client. An older client is refused at once with `devtool.client.noClient`, which names its version and the one needed. `raw=true` and the queue routes need the running loader's input backend (LWJGL 2 on the Forge development client, Cleanroom's LWJGL 3 bridge on Cleanroom); where the toolkit cannot find it, the step is refused `routeUnavailable` for the rest of that launch. On Cleanroom 0.7.16 and later the queue needs toolkit `1.13.0` on the client: an older one refuses every queued key `routeUnavailable` there, and its `client type` and number-key slot clicks fall back to the direct route (`fallback=noKeyQueue`). With `1.13.0` a queued key, a queued hold, typing and a number-key click went through Cleanroom 0.7.20's queue.

**Rules for bundles and cards.**

- Several holds can run at once: a step with `keepHold=true` leaves the running holds and turn going (walk and sneak together, a raised shield and an attack). Any other step ends them first, `released=nextAction`.
- `done` means the input was made. Judge by the records: `pressedTick` and `releasedTick`, `countedOn` when a press counted on another binding (`notCounted`), `taken` when a click came while an item was in use, and the inspections of what the input should have changed.
- An `attack` after `face` hits only within the game's own reach (3 blocks in survival). Build the target close.
- Give a screen click `expect=<screen class>` when the card depends on which screen it lands on; another screen is then refused `screenChanged`. Read the screen again after a `scroll`: its record says the wheel turned, not what the screen did.
- From `1.13.0` a `noButton` refusal adds `present` and, for a button that exists but is hidden, `visible`, `enabled` and `matches`. A hidden button (`present=true visible=false`) needs the screen's own step that shows it first (such as More World Options), not another id.
- `focus lost` is emulated: a mod that asks the window itself sees no change, and the records say `emulated=true windowChanged=false`.
- A mod that polls its own keys only while the game has focus (`Minecraft.inGameHasFocus`, as Electroblob's Wizardry does) ignores key steps in a window without focus, although the step says `done`; a held attack likewise digs only with the game's focus, and without it is one click. Before a key step for such a mod, check the record's `focus` (the window) and, from `1.13.0`, `gameFocus` (the game's own focus) and `forcedFocus`. With `gameFocus=false`, read whether the mod reacted (its own log or state) before scoring the card.
- From `1.13.0`, `client focus gained force=true`, for tests only, gives the game its focus in a window in the back without touching the window: force, then the key step, then `client focus lost` to end it. It is refused `noWorld`, `screenOpen`, or `pauseOnLostFocus` (keep the no-pause default), and forces nothing (`forcedFocus=false`) when the game already has focus. It ends at `client focus lost`, a screen opening, leaving the world, the focus cleared elsewhere, or the window gaining focus, and `FOCUS forced=false` names the reason (`focusLost`, `screenOpened`, `leftWorld`, `focusCleared`, `windowFocused`). If the window is in front, the force ends at once with `windowFocused`, and the game already has its focus. While forced, a held attack really mines. If the mod still does not react, give the card a focused window or keep it for the owner. What the cursor does during and after a force has not been observed.
- Whether the window is in front varies between launches: the Forge development client had it in the back in one launch and in front in the next, and the Cleanroom runtime had it in front (seen with `1.13.0`). Score a focus card on the case its records show.
- `tooltip container` draws the slot's tooltip through the screen's own drawing, so a line a screen adds only while drawing is in the record. It records the lines also when another mod draws the tooltip its own way, so read the picture for the look.
- RLCombat 2.2.6 crashed a Forge development client at world start in its own code, before any input step ran. Test RLCombat input on Cleanroom (an isolated runtime or the test instance). RLCombat also ignores clicks while an item is in use, so a queued click during a held use does nothing there.

## Screens

From `1.11.0`. The pinned version's `AGENTS.md` owns the steps, their options, the records and the refusal reasons; read its Player actions part on screens and its worked examples on a hover and a mod's config screen first. This section says how the workflow uses them.

**What they replace.** Through the inbox (`client hover ...`) or in a bundle (`devtool client hover ...`), on the owner's own client:

- `hover <x> <y> [ticks=<1-200>] [expect=<screen class>] [item=<item id>|item=none] [screenshot=<label>] [park=true]` holds the game's pointer still over a point of the open screen, so the screen and other mods draw what they draw under a resting mouse (a tooltip in HEI's list, a hint on a mod's button), and the `HOVER` record writes the tooltip's item and lines. The real cursor does not move. `pointer park|release` keeps the pointer in a free corner, so a picture shows no tooltip and no highlighted slot, and gives it back (`POINTER`).
- `type <text>` and `type key=<backspace|delete|enter|escape|tab|left|right|up|down|home|end> [times=<1-100>]` type into the open screen as a person's keys, one character a tick, so a mod's own field gets the text. The `TYPE` record has the focused vanilla text field's text afterwards (`fieldText`).
- `config <modid>` opens the screen the mod's Config button in the Mods list opens (`CONFIG_SCREEN`); a mod that is not loaded is refused `noMod`, one without a config screen `noConfigScreen`.

Use them instead of asking the owner to hold the mouse over something, read a hover tooltip aloud, type into a search or config field, or click through the menus to a mod's config screen.

**Where they may act.** As the player input steps, with toolkit `1.11.0` on that client. An older client is refused `hover`, `pointer`, `type`, `config` and a click with an explicit `route=` at once with `devtool.client.noClient`; its clicks without `route=` run as in `1.10.0`. Keys on a hover or a button or point click need `1.13.0` on the client.

**Rules for bundles and cards.**

- A `HOVER` record keeps four outcomes apart: the pointer placed, a tooltip seen (`tooltip=drawn` with its item and lines, or `notObserved`), the picture, and the pointer given back. Score the card on the part it is about. With `item=`, a waiting hover fails `devtool.client.noTooltip` or `devtool.client.wrongItem`, so name the expected item when the card is about which tooltip shows.
- `tooltip=notObserved` is not "no tooltip". The toolkit sees only a tooltip drawn through Forge's tooltip drawing; a mod that draws its own tooltip box (often on its own controls, such as a recipe row) is not seen, although the picture shows it. From `1.12.0` every `HOVER` says what it watched (`watched=forgeTooltipEvent`). For an item tooltip, judge by `item` and the lines; for a mod's own control, take a picture with the hover and read it. A `noTooltip` failure there is a question for the picture, not a verdict.
- From `1.12.0`, `item=<item id> probe=true` compares what the hover saw with `item=` but never fails on it: the step ends `done`, and `HOVER` adds `probe=true` and `matched=true|false`. Use it to try several points in one bundle (a slot whose place differs between runtimes), then score the card on the `matched=true` record. `probe=true` without `item=` is refused `badArguments`. An older client is refused a probe at once with `devtool.client.noClient`.
- From `1.13.0`, `hover <x> <y> shift` (and `ctrl`, `alt`, as bare words) holds those keys for the whole hover, so a tooltip's Shift-only lines show at the point. `click button [shift] [ctrl] [alt] <id|label=<text>>` and `click at <x> <y> [left|right] [shift] [ctrl] [alt]` hold them while the screen handles the click and let them go right after it; on a label click the keys go before `label=`. The records add `keys` (as asked) and `keysSeen` (what the game read as held): judge by `keysSeen`, and an absent `keysSeen` means the keys were let go early. A hover started in a window in the back keeps its keys until `client focus lost` or its end. `shift=true` and the like are refused `badArguments` with `detail=bareWord:<key>`.
- Read `screen` before a hover or a `click at`: their points are in the screen's own scaled size, which changes with the window size and the GUI scale, and a survival and a creative inventory place the same slot differently. Take the points from a `screen` read in the same runtime and game mode, not from another runtime's notes.
- A point on something a mod draws itself, such as its HUD, is not a slot or a button of the `screen` read. Before the hover, take the point from a picture of the same runtime, window size and GUI scale, and aim inside the drawn element, not at its edge or at a gap between elements. A waiting hover over an empty spot fails the bundle with `devtool.client.noTooltip`, and the session then stops before its later steps.
- Click the field first. With no field focused, a typed letter that is a key binding acts as that key (`e` closes the inventory). Each character carries the key a US keyboard layout types it with; Shift is not held (capitals travel as characters) and Ctrl combinations are not offered, so a select-all or paste check stays with the owner.
- A screen click goes through the mouse queue by default (`route=queue`), so mods that act on Forge's screen mouse events receive it. It lands a tick or two later: give it `wait=done` before a server read of what it changed. A `screen` or `tooltip container` asked right after it waits for it on the client, but a screen the server opens in answer (a backpack's) can come a few ticks after that, so check the screen class before acting on it, or from `1.13.0` wait for it with `client await screen <class>` (Waiting For The Client). `route=direct` keeps the `1.10.0` call into the screen's own handling, which those mods do not hear. Where the queue cannot be used, the click goes the direct way and its record says `fallback`. A direct click records `route=direct`, where `1.10.0` wrote `route=screen`: a reader that matched `route=screen` must also accept `direct`. Once 16 steps wait on the client, the next is refused `busy`.
- A mod's config screen opened in a single-player world pauses the game, so a bundle and the inbox wait until it closes: work in it through the client request channel (Client Request Channel), or test it on the development dedicated server. In a world a config screen can draw some entries disabled; read `screen` before planning a typing step there (with Intrinsic Backpack no text entry was enabled in a world).

## Another Player's Client

From `1.11.0`. The pinned version's `AGENTS.md` owns the forms, the refusals and the records; read its part on another player's client and its worked example with two clients first. This section says how the workflow uses them.

**What it replaces.** `devtool client for <player> <step>` sends one client step (any of them, `respawn`, `close`, `quit` and `await` included) to a named online player's client instead of the caller's own. `devtool await client <player> [timeoutTicks]` pauses a bundle until that player is online with a toolkit client, and the server writes `CLIENT_HELLO` when a toolkit client says hello. With the [Second Development Client](../stages/7-implementation.md#second-development-client), the first client's bundles then drive both games, so a two-player check needs nobody at the second game.

**Rules for bundles and cards.**

- The target acts only under its own `client.allowActions`: set it in the second game's configuration too.
- Wait for the target with `await client` before the first forwarded step, not with a fixed delay. It passes once the player is online with a toolkit client that has said hello, also when that client does not allow actions. From `1.13.0` its `AWAIT` record shows the readiness: `online`, `toolkitClient`, `hello`, `clientVersion` (`none` before a hello) and `allowActions` (`true`, `false`, or `unknown` before a hello), and its timeout detail carries the same fields. Read `allowActions=true` there, or in `CLIENT_HELLO` with an older toolkit, before a step that acts.
- Refusals and waits name the target: `devtool.client.noPlayer` for a player who is not online, a timeout `devtool.wait.timeout: player=<name>`, and the target leaving ends a wait `AWAIT reason=targetLost`. The server's `CLIENT_ACTION` records add `forwardedBy`; tie each record to its client by `player`, `playerUuid` and `connection`.
- In a forwarded `face <selector>` or `expect=`, `@s` is the target.
- A race between two clients is scored from both clients' records in tick order. Read the toolkit's two-client worked example before scoring one: it sets a passing trace beside one that only looks like a pass.

## Waiting For The Client

From `1.10.0`. The pinned version's `AGENTS.md` owns the options, the failure keys and the `AWAIT` fields; read its Waiting for the client part first. This section says how the workflow uses them.

**What they replace.** A client step returns as soon as it is sent. Up to `1.9.0` a bundle guessed the client's time with `delayTicks`, and a refused or failed step did not fail the bundle. From `1.10.0` a step in a bundle can wait for the client's answer instead, and the answer becomes the step's success or failure:

- `wait=done` or `wait=started`, with `waitTicks=<1-1200>` (default 200), on the player actions, `client key ... press|hold`, `look`, `face`, `view` and the screen steps, and from `1.11.0` on `respawn` and `close`. Not on `key ... release`, `keys`, `focus`, `reconnect` or `quit`. A refused, failed or left step fails with `devtool.client.actionFailed`, a hold cut short with `devtool.client.releasedEarly`, and no answer in time with `devtool.wait.timeout`.
- `devtool client await <use|attack|binding>` waits for a hold started earlier in the bundle, so several holds can run together and each be checked.
- `expect=<selector|uuid>` on `use`, `attack`, `hold use|attack` and `face` names the entity the step must hit or face. Another entity, or none, fails with `devtool.client.wrongTarget`, a dying one with `devtool.client.targetDead`. No match, or several, is refused at once with `devtool.client.noTarget` or `devtool.client.ambiguousTarget`. A mob in its death animation is found only by its UUID, so name it by UUID when the card is about a dying target. On a screen step `expect=` stays the screen class.
- From `1.11.0`, `wait=server` on `look`, `face` and `select` waits as `wait=done` does and then until the server sees the new rotation or held slot; it fails `devtool.client.serverMismatch`, with both sides' values, when the server does not see it in time. It is the server's alone, so it works with any toolkit client.
- From `1.11.0`, in a bundle, `devtool await record <TYPE> [<field>=<value> ...] [timeoutTicks]` waits until the server writes a toolkit record with those values, and `devtool await log server|client <text> [timeoutTicks]` until a line containing the text is logged on the server or by the caller's own client (such as a line the mod under test writes). `await log client` needs a `1.11.0` client; an older one is refused `devtool.await.noClientReport`. A timeout fails `devtool.wait.timeout` and names what was waited for.
- From `1.13.0`, `devtool client await screen [class] [timeoutTicks]` pauses a bundle until a screen of that class (or a subclass), or any screen, is open on the client; `AWAIT` names the `screen`, and none in time fails `devtool.wait.timeout`. It presses nothing. Use it after a step that makes the game or a mod open a screen, instead of a guessed delay.
- From `1.13.0`, `devtool await screenshot <label>` also waits for a picture a client step asked with `screenshot=<label>` in the same run (a `tooltip`, a click, a hover in a world). When the step answers without taking it (`picture=notAsked` or `picture=failed`, such as a refused click), the wait fails at once with `devtool.screenshot.failed` and the detail `step-<result>:<reason>` (for example `step-refused:noScreen`), in the bundle's failure record. A tolerated wait keeps only the key, so leave a wait whose detail matters untolerated. A second picture under the same label for the same player in one tick is refused `devtool.screenshot.labelInUse`: give each picture its own label.

Use them in every bundle where a later step depends on a client step, and replace the fixed `delayTicks` guesses after client steps when the pinned version is `1.10.0` or later. Keep `stopOnFailure` on, so a refused step stops the bundle.

**Rules for bundles and cards.**

- Only a bundle can wait. A typed command or a single inbox request with these options fails with `devtool.client.waitOutsideBundle` before anything is sent; from `1.13.0` a single inbox request with `wait=started` or `wait=done` is the exception (Command Inbox).
- The operator's own client can still be saying hello when the inbox opens at the join, and a client step sent then is refused. After the inbox opens, start the first bundle with `devtool await client <own name>` (toolkit `1.11.0` or later), and check `CLIENT_HELLO ... allowActions=true` before any client step; from `1.13.0` the `await client` record shows the same readiness (Another Player's Client).
- A waited step is done on the client. The server sees its effect a few ticks later: after `client select 1 wait=done` the new held slot reaches the server in the next ticks. Give a server read right after a waited step (`nbt held`, `inspect inventory`, an assert) a `delayTicks` of a few ticks, or from `1.11.0` put `wait=server` on a `look`, `face` or `select` instead. A paused single player sends no held slot to its server, so there the server sees a selection only once the game runs again.
- From `1.11.0` a bundle stops when its operator dies, whatever `stopOnFailure` says: the run fails `devtool.bundle.operatorDied`, `BUNDLE_END` says `stoppedEarly=true reason=operatorDied`, the inbox answer of a `run` gives it as `stopKey`, and a bundle started while its operator is dead fails at its start. The `OPERATOR_DEATH` record names the death, its cause and the running step whatever logging is on: read it before trusting any result after a scene that can hurt the player. A bundle that kills or may kill its operator on purpose sets `"operatorMayDie": true`, and brings the operator back with `devtool client respawn wait=done` before its next step.
- A player takes no damage for 60 ticks after a join or a respawn (vanilla `EntityPlayerMP` protection) from any source but `outOfWorld`, and on a dedicated server with PvP on also `fall`. A scene that must hurt the player runs more than 60 ticks after the join, and before any death in the run or more than 60 ticks after the respawn. A damage scene inside that time records nothing and looks like a mod failure. From `1.13.0` `inspect player` and `HURT` show the ticks left as `spawnProtectionTicks`: check it is 0 before the scene, or give the hurting step a `delayTicks` of 61 or more. It can still be above 0 when `await client` passes at a join (49 seen on Cleanroom).
- A single inbox `client respawn` is answered when it is sent, not when the player is back, so a bundle sent right after it can start while the player is still dead and fail at its start with `devtool.bundle.operatorDied`. From `1.11.0` put the respawn in the bundle with `wait=done`; otherwise send one more inbox request (a `mark`) between the respawn and the next bundle and confirm the respawn first. From `1.13.0` a single `client respawn wait=done` is answered once the player is back (`waited=true`), so the next bundle can follow its answer.
- From `1.11.0` a `look` or `face` right after a `tp` is held on the server until the client has confirmed the teleport, at most 40 ticks (then `devtool.client.teleportPending`), so the position the server sends again cannot turn the player back; its record says `heldForTeleport`, and the same player's later client steps wait behind it in order. Put the turn right after the `tp`, with no guessed delay.
- `inspect player` reports no view rotation. Read the server's yaw and pitch from `nbt entity <player> path=Rotation`, or, from `1.11.0`, let a passing `wait=server` on the turn show it: the server then holds the client's reported `endYaw` and `endPitch` within 0.5 degrees (the server's values appear in the failure's detail only).
- `waitTicks` counts from the request, so it must cover the step's `delay=` and, for `wait=done` on a hold, the hold's ticks with a margin.
- A `delayTicks` on the command after a wait counts from the end of the wait.
- `face ... expect=` needs toolkit `1.10.0` on the client. An older client is refused at once with `devtool.client.expectNeedsNewClient`. `wait=`, `client await` and `expect=` on a click or a hold work with a `1.9.0` client, but its records carry no `alive` or `health`, so `targetDead` is never seen with it.
- `expect=` on `attack` was shown in a game in the toolkit's 1.10.0 tests. On `use`, `hold` and `face` it rests on unit tests only. A card that depends on one of those names the expected records and checks them, rather than trusting the step's pass alone.

## Holding, Moving And Riding

From `1.12.0`. The pinned version's `AGENTS.md` owns the forms, the failure keys and the `HOLD`, `DIMENSION_MOVE` and `RIDE` records; read them first. This section says how the workflow uses them.

**What they replace.**

- `devtool hold <player> <x> <y> <z> [<yaw> <pitch>] ticks=<1-1200> [wait=done]` keeps an online player at a place, putting them back when they drift and clearing their fall distance, also in mid-air on a server that does not allow flying; `devtool hold release <player>` ends it. Use it instead of asking the owner to stand still, or building a cage, while a scene runs around the player.
- `devtool dimension move <player> <dimension> [<x> <y> <z> [<yaw> <pitch>]] [wait=arrived]`, in a test session, moves a player through the game's own dimension change, without a portal and without the End credits. Use it instead of building a portal for a card about what happens after a dimension change; a card about the portal itself still uses one.
- `devtool ride mount <player> <selector|uuid> [force=true]` and `devtool ride dismount <player>`, in a test session, mount and dismount through the game's own riding calls. `inspect player` and `inspect entity` add the vehicle and the passengers, and `assert player <name> riding <uuid|none>`, `assert entity ... passengers <n>` and `passenger <uuid>` check them.

**Rules for bundles and cards.**

- While a hold runs, `client look`, `client face` and `ride mount` of that player are refused `devtool.hold.active`, and a block click may do nothing. Turn the player in the hold's own yaw and pitch, and release the hold before a click card. To keep a player on a ladder, hold the sneak key instead.
- Judge a hold by its `HOLD` record's end, and a move by `DIMENSION_MOVE`'s asked and arrived positions and outcome, not by the step's `done`. Every dimension but 0 needs a position (`devtool.dimension.positionRequired`).
- A dimension move uses the game's own change, so the mod under test sees its normal dimension-change events; it is not a test of portal travel. A removal record after it names the dimension the entity left from.
- A player has no riding cooldown: a player can mount again in the same tick as a dismount (seen with `1.12.0`). Do not add a wait for one.
- `force=true` mounts what the player could not ride normally (an untamed or unsaddled horse); name it on the card, since normal play cannot reach that state.

## Client Request Channel

For a packaged client launched by the agent, use [Isolated Cleanroom Validation](../procedures/isolated-cleanroom-validation.md). Its approved directories count as test runtimes for the settings below. That route supplies the launch and can pair its two local directories with a temporary proof; the shared-folder development route below remains unchanged. References here to an owner launch describe the owner-launched case and do not require another owner action for an approved automatic launch.

From `1.5.0`. The pinned version's `AGENTS.md` owns the request lines, the create options, the result fields, the refusal reasons and the `MENU_STEP` record; read its Client request channel section first. This section says how the workflow uses it.

**What it replaces.** At the title screen no server runs, so nothing reaches the game through the inbox. With `client.requestChannel=true` the client reads request files from `config/devtool/client-inbox/` (`run/config/devtool/client-inbox/` in development) and takes one menu step: `create <name> [option=value ...]` makes a single-player world with any setting of the Create New World screen and opens it (for example `create t1 type=flat structures=false` for a flat world with cheats on and no structures); `open <save folder>` opens a save; `connect <host[:port]>` joins a server on this computer or the local network (for the development dedicated server, `connect localhost:<port>`); `quit` closes the game. Use these instead of asking the owner to click through the menus. From `1.9.0` it also takes `open <folder> onQuestion=report|confirm|cancel` (Forge's startup questions below); at a menu, `screen` and `screenshot <label> [hide=...]`, which list or picture the title screen, another menu, a loading screen or the screen of a lost connection; at the title screen, `mods <modId> [screenshot=<label>]`, which opens the Mods list (Forge's, or Cleanroom's own), selects the mod, pictures its name, version and logo, and goes back; and, in a world while single player is paused, `close <screen class>`, which presses Esc on that screen (Command Inbox, Single player). From `1.11.0` it also takes `hover`, `pointer`, `click`, `type` and `config` at a menu, so a mod's config screen can be opened, clicked, typed into and saved from the title screen; while a single-player world is paused by an open screen (a mod's config screen, the pause menu), `screen`, `hover`, `pointer`, `type`, `click` and `screenshot` on that screen, with `paused=true` in their answers and `MENU_STEP` records; and `quit` in a world, which leaves the world as `client quit` does (answer `done` with `leftWorld` and `saved`) and closes the game. A `click` on the pause menu's Save and Quit or Disconnect runs the game's own leave, not the toolkit's: leave a world with `quit` or `client quit`. Use `mods` for a Mods list check instead of asking the owner to open the list, and read the picture. With the inbox opening by itself at the join, the owner's whole part of a session is launching the game, and what only a person can see.

**A first join that gets no answer.** A new client sometimes gets no answer to its first login, on Forge and on Cleanroom; the cause is not known. From `1.16.0` use `connect <host:port> retries=2`: it tries again only when the login got no answer, and the answer says how many attempts it took. A failed `connect` says `cause=noAnswer` for this case: a single one is no proof of a fault in the mod under test, but one that comes back at every attempt needs a look. A refused connection, a kick or a mod mismatch still fails at once. Leave `retries=` out when the join itself is what the card tests. Give the request a longer timeout: each attempt can take 60 seconds.

**Where it may be enabled.** Only in the development runtimes and the agent-managed test instance, like the inbox. A create never replaces an existing save and a connect never leaves the local network, but the channel still acts on the game without a click.

**How to send a request.** Use `tools/devtool-inbox/devtool-inbox.cmd` with `-Inbox` set to the `client-inbox` folder. Wait for its `status.json` with a `startedAtMillis` from this launch before the first request: a request written before the channel started listening is refused `placedBeforeStart`, and a `status.json` left from an earlier launch may still be there. The channel answers only at a menu: in a world a request is refused `inWorld` (from `1.9.0` except `close`; from `1.11.0` also except `quit`, and except the screen steps above while single player is paused), so use the command inbox there. A `quit` while a world is still being joined is answered `busy`. A step ends `done` once the world is open or the server joined; from `1.13.0` `connect`, `open` and `create` answer `done` only once the client has a world and a player and no joining screen is open, so a `quit` sent right after the answer is not `busy` (seen on Forge and Cleanroom 0.7.20). Then switch to the command inbox, which opens by itself at that join when `inbox.openOnLocalJoin` is on.

**Forge's startup questions.** A yes/no question while a world starts (missing blocks or items) holds the client until someone clicks, and the step gets no answer meanwhile. When a test world or instance may ask one, launch the game with `-Dfml.queryResult=cancel`; the step then fails `loadAborted` instead of waiting. A step with no answer long after its `started` record is most likely waiting on such a screen and needs the owner. From `1.9.0` an `open` step can watch for the question instead: with `onQuestion=report`, the default, it fails at once `reason=question` with the kind and the text, and the screen stays for the owner; `confirm` and `cancel` answer it as its buttons do. `confirm` on missing blocks backs the save up, then opens it with each missing block as an invisible stand-in that acts as air: use it on copies of test saves only. The property answers every question before the toolkit sees it, so a card about the question or an `onQuestion=` answer needs a launch without it (for the isolated runtime, `clientQueryResult` in its profile, `tools/cleanroom-runtime/README.md`). A "missing mods" notice still waits for a click either way.

**Order.** Before the owner launches: set the keys, write the bundles, and clear or note old files in `client-inbox/`. After the launch: wait for `status.json`, send the menu step, wait for `done`, check `INBOX action=opened reason=localJoin`, after `OP action=granted` on the development dedicated server with `1.7.0` and `inbox.localJoinOperator` (or ask for the typed opening where it cannot open by itself; with `1.5.0`, a join that writes no `INBOX` record at all means the toolkit did not take the player for the host, which happens when the launch name and the account name differ only in case: ask for the typed opening once per launch, or use `1.6.0`, which ignores the case and writes `localJoinNotHost` when the names really differ), start the first bundle with `devtool await client <own name>` (toolkit `1.11.0` or later) and check `CLIENT_HELLO ... allowActions=true` before any client step (Waiting For The Client), run the cards through the command inbox, end with `client quit`.

## Other Capabilities To Plan Around

From `1.3.0`, read the pinned `AGENTS.md` for the exact forms:

- **`devtool save`** writes player data and every loaded world, in single player and on a dedicated server, without stopping anything. Use it for a save boundary inside a bundle. It is not a restart.
- **The `WORLD` record** at every world start names the save folder and seed; a session ends when a different save opens. Use it to tell which save and which launch a stretch of log belongs to.
- **Screenshots on request** (`devtool screenshot <label> [delayTicks] [player]`, from `1.8.0` with `hide=chat` or `hide=hud` last, from `1.9.0` also `hide=toasts` and lists such as `hide=chat,toasts`) save the owner's view to that client's `screenshots/` folder (`run/screenshots/` in development). `hide=chat` leaves the chat lines out of that one picture and `hide=hud` the whole HUD as F1 does, and the client then prints no "Saved screenshot" line; a client older than `1.8.0` is refused `hide` at once (`devtool.screenshot.noClient`). With an open screen the game draws the HUD behind it anyway, so close the screen first when the picture must show the world alone. The request is accepted at once and the frame is saved a few ticks later: with a toolkit older than `1.10.0` on the client or the server, leave a delay between a bundle's last screenshot request and its cleanup commands, or the picture can show the cleaned scene. With `1.10.0` on both, wait for the picture instead (`await screenshot`, below). In a pack with a HUD-caching mod the chat can stay in a `hide=chat` picture (Gnetum in CleanroomTestBench, `guidelines/project-defaults.md`, Test Instance); use `hide=hud` there, and read every picture before trusting its `hide`. The agent can open the image itself, so a still visual check (is the block there, is the overlay drawn, what the inventory shows) can move from **Owner checks** to **I will verify**. Motion, sound and feel stay owner checks. The client needs the toolkit.
- **Attribute and Baubles inspection** read attributes with every modifier, and bauble slots when Baubles is installed, without asking the owner to describe a tooltip. The Baubles commands failed with Bubbles 2.4.10, a reimplementation of Baubles, up to `1.9.0`. From `1.10.0` they work with it too (checked with official Baubles 1.5.2 and Bubbles 2.4.10 on Cleanroom); a provider the toolkit cannot drive fails with `devtool.baubles.unsupported`.
- **Tolerated failures leave a `TOLERATED` record**, and `BUNDLE_END` counts them, so a teardown step that found nothing is distinguishable from one that ran. From `1.10.0` the record and the counts say where each tolerance came from (Tolerated Failures).
- From `1.7.0`, **`SAVE` names the player data file** (`playerFile`, its size and time after the flush), and an inbox line refused because it starts with `devtool` carries a `detail` with the accepted form.
- From `1.8.0`:
  - **Loaded is not decorated.** `devtool await chunks ... populated` waits until the chunks are loaded and decorated, one chunk further toward -X and -Z, because the world generator decorates a chunk only once its neighbours are loaded and writes into them. Use it before a bundle clears or inspects an area that generation could still change; a plain wait ends at loaded.
  - **`devtool inspect chunk`** (`CHUNK_INSPECT`) says whether a chunk is loaded and decorated, and **`devtool find block <block> [<property=value,...>] <box> [limit <n>]`** (`BLOCK_FOUND`, `BLOCK_SEARCH`, also an inbox verb) lists where a block is in loaded chunks only, counting the chunks it skipped; neither loads a chunk. A property the world does not store (a fence's sides) is refused `devtool.find.badState`.
  - **`BLOCK_INSPECT` carries `blockLight` and `skyLight`**, so a light check needs no F3 screenshot.
  - **`devtool assert player <name> health <n>`** compares the current health at two decimals.
  - **The `item_pickup` logging category** writes `ITEM_PICKUP` with the count that entered the inventory; a pickup removes the item entity, so an entity count after it reads zero and this record is the evidence.
  - **A cleared fixture keeps its name:** after `fixture clear`, `${fixture.<handle>.uuid}` still gives the cleared entity's UUID for the session, so a bundle asserts its absence by UUID.
  - **Inbox records and `status.json` carry `operatorUuid`**; tie a rejoin's records to the player by it.
- From `1.9.0`:
  - **`hide=toasts`** leaves the toasts (a new recipe, an advancement, the tutorial's hints) out of the picture, and they come back in order after it. `hide=hud` also hides the first-person hand, so a picture of a held item uses `hide=chat,toasts`. With Gnetum, `hide=chat` still leaves the chat in. `hide=toasts` leaves the toolkit's own prompt panel, with any failure line it shows, in the picture (seen with `1.13.0`); only F1 or `hide=hud` leaves it out.
  - **The prompt panel.** For a client with toolkit `1.9.0`, `checkpoint arm` and `checkpoint cue` show in the toolkit's own panel on the right of the screen, with the acknowledgement command for an arm, clear of the chat and a scoreboard sidebar. F1 and `hide=hud` leave it out. A card that waits on a prompt names its text and says it shows on the right. An older client shows an arm as a title and a cue in the action bar, where chat lines can cover it.
  - **An unbound placeholder says what to run first** (`devtool session start <name>`, `devtool session operator <player>` or `devtool fixture claim ...`), in the `ERROR` record's `detail` and in the inbox answer's `detail`, which `tools/devtool-inbox` prints.
  - **`devtool fixture clear <handle|all> strict`** fails `devtool.fixture.notLoaded` when a fixture is not loaded, so a bundle with `stopOnFailure` stops instead of going on as if the fixture were gone. Use it where a later step relies on the removal.
  - **An `await chunks` timeout carries `viewDistance`.** Read it with the player's position when a chunk wait does not end: chunks far from every player may never load.
  - **A client too old for a step is told which versions**, in the server's `ERROR` record and the client's chat; the inbox answer's `detail` is only the key.
- From `1.10.0`:
  - **`devtool assert entity <selector|uuid> health <n>`** checks any living entity's health at two decimals, as the player health assert does. A selector does not match a dying mob; name it by UUID.
  - **One NBT value by path.** `devtool nbt entity|block|held ... path=<path>` writes one value as an `NBT_VALUE` record, and `devtool assert nbt entity|block|held ... <path> <value>` compares it: as numbers at two decimals when both are numbers, otherwise as exact text. A path reads the Forge capability values a mod saves under `ForgeCaps."<capability id>"`, so a mod's capability value can be checked when the mod saves it there (shown in a game with Baubles' own capability). For the held item the path reads the whole saved stack (`Damage` included). A list index counts saved entries, not slots. Raw `nbt` now refuses any word after its target other than `path=`, so a bundle written for `1.9.0` with extra words fails.
  - **A radius filter that follows.** `devtool log <category> on radius <n> follow` centres the filter on the player who turned it on, wherever that player is at each event. Use it when a test teleports the player away from where the filter was turned on. While that player is offline nothing is recorded, and one `LOGGING filter=paused reason=playerGone` record says so; a missing event during that time is not evidence. `log ... radius <n>` now refuses any other word after the radius.
  - **Picture reports.** A `1.10.0` client tells a `1.10.0` server how each `devtool screenshot` went, and the server writes `SCREENSHOT side=SERVER action=saved` or `action=failed`. In a bundle, `devtool await screenshot <label>` pauses until the picture is saved, or fails with `devtool.screenshot.failed`; put it after the last screenshot request and before the cleanup. A picture taken through a client step's `screenshot=`, or at a menu, is not reported, so give the step after it a delay as before; from `1.13.0`, with `1.13.0` on both sides, a client step's picture in a world is reported and can be awaited (Waiting For The Client). An older client is refused at once with `devtool.screenshot.noReport`.
  - **Why a connect or an open failed.** A client request channel `connect` or `open` that ends on the Disconnected screen (`connectFailed`, `loadFailed`) records the screen's `disconnectTitle` and `disconnectMessage` and `waitedMs`, so the agent reads the reason instead of asking the owner. The `connect` case was shown in a game in the toolkit's 1.10.0 tests; the `open` case rests on unit tests.
  - **Which client answered.** The server's `CLIENT_ACTION action=requested` and `action=reported` records carry `playerUuid` and `connection`. Tie a client step to its client by them when two clients are joined, or across a rejoin.
  - **Mixed versions.** A `1.9.0` client on a `1.10.0` server works as before, and `wait=`, `client await` and `expect=` on `attack`, `use` and `hold` work with it; its records carry no `alive` or `health`, and `face ... expect=` and `await screenshot` are refused at once. A `1.10.0` client on a `1.9.0` server stays connected, and its steps and screenshots work there; the server's records carry none of the new fields. Pin the same version on both sides unless the card is about the mix.
- From `1.11.0`:
  - **Six new record types**: `HOVER`, `POINTER`, `TYPE`, `CONFIG_SCREEN` (Screens), `OPERATOR_DEATH` (Waiting For The Client) and `CLIENT_HELLO` (Another Player's Client); their fields are in the pinned `AGENTS.md` record vocabulary.
  - **A second `respawn` or `close`** for the same player while one still waits for its answer is refused `devtool.client.busy`.
  - **Mixed versions.** A `1.10.0` client on a `1.11.0` server keeps working, and the server's own new parts work with it: the death record and stop, `wait=server`, the hold after a teleport, `await record`, `await log server`, `await client`, `CLIENT_HELLO`, and `client for` with the steps that client knows. `hover`, `pointer`, `type`, `config` and a click with `route=` are refused at once with `devtool.client.noClient`, `await log client` with `devtool.await.noClientReport`, and its clicks say `route=screen`. A `1.11.0` client on a `1.10.0` server stays connected, and its screen clicks go through the mouse queue there too. Pin the same version on both sides unless the card is about the mix.
- From `1.12.0`:
  - **Reading the camera.** `devtool client camera` reads where the player looks without moving anything: the view, the entity watched, the eye and camera positions, the angles, the field-of-view setting, whether the HUD is hidden, the open screen and the crosshair's target with its hit point and distance (`CAMERA`, on the client and, once done, on the server). Use it instead of a screenshot to check aim or the camera mode.
  - **Forge's HUD heights.** With `client.hudHeights` or after `devtool client hud on`, the client writes `HUD_HEIGHT` when Forge's left or right HUD height changes at an element's start or end, at most 100 a second (`suppressed` counts the rest), with `cancelled=true` for a cancelled start. Use it for a mod that draws on the HUD and must not overlap the vanilla stacks. The toolkit's own chat hiding cancels the chat element, so a `cancelled=true` chat start then is the toolkit's.
  - **A wait warns when its world cannot change.** During a bundle's world-time waits the server checks once a second whether the arena, or the operator's chunk, gets random ticks: only when forced, or watched by a player who is not a spectator within 128 blocks. When some chunk did not, `WORLD_TICKS` says why (`spectatorsOnly`, `playersFar`, `noPlayer`). It never fails the bundle; read it before scoring a card about growth, decay or spread, because a scene with no random ticks changes nothing.
  - **The sources of a hit and hurt details.** `ENTITY_DAMAGE` names `immediateSource` and `trueSource` with their UUIDs, `owner=unknown` for a projectile whose shooter the game cannot name, and `projectile` for the first hit after a projectile struck in that tick. `ENTITY_INSPECT` of a living entity adds `hurtTime`, `maxHurtTime`, `hurtResistantTime`, `lastDamage` and, while the game keeps them, `lastDamageType` and `lastDamageTrueSource`. Read `hurtResistantTime` before a second hit on the same target: a hit inside it does less or nothing.
  - **Identity on a spawn.** `ENTITY_SPAWN` adds `entityUuid`, and for a dropped item its `item`, `itemCount`, `itemMeta` and `itemHasNbt`, for an orb `xp`.
  - **Removals and cancelled joins.** The `entity_remove` and `entity_join_cancelled` categories write `ENTITY_REMOVE` (with why: `died`, `dimension`, `removedAlive`, `removed`, `unloaded`) and `ENTITY_JOIN_CANCELLED`, each with its own position filters. Chunk unloads are recorded only with `diagnostics.removeIncludeUnloads`, and `diagnostics.spawnIncludeItems` also covers both. A cancelled join names the entity a mod or the game stopped from joining the world.
  - **An arrow picked up is not an `ITEM_PICKUP`.** The game fires Forge's item pickup event for item entities only, so a player taking an arrow writes no `ITEM_PICKUP`. Prove an arrow pickup by the player's arrow count before and after (`inspect inventory`) and the arrow's `ENTITY_REMOVE` with the same `entityUuid` (`reason=removed`); a survival player can pick up an arrow a player shot (seen with `1.12.0`).
  - **A fixture never moves to a copy.** A claim that meets another entity carrying the fixture's tag, as a copy made from its NBT does, is refused `reason=copiedTag` with a `FIXTURE outcome=refused` record and an `ERROR` that gives the steps that let it succeed; `list` reports `state=mismatch`, `clear` removes nothing, and `release` forgets the handle and untags every carrier. Copy a fixture's NBT only when the card is about the copy, and claim the copy under its own handle.
  - **Eight new record types**: `ENTITY_REMOVE`, `ENTITY_JOIN_CANCELLED`, `CAMERA`, `HUD_HEIGHT`, `WORLD_TICKS`, `HOLD`, `DIMENSION_MOVE` and `RIDE`; their fields are in the pinned `AGENTS.md` record vocabulary.
  - **Mixed versions.** An older client on a `1.12.0` server keeps working, and every server-side part works with it: the random-tick warning, the hold, the dimension move, riding, the damage, removal, join and spawn fields, the fixture change, the inbox operator and the server inbox. `client camera`, `client hud` and a hover with `probe=true` are refused at once with `devtool.client.noClient`, and its `HOVER` records have no `watched`. Pin the same version on both sides unless the card is about the mix.
- From `1.13.0`:
  - **Hurting an entity.** `devtool hurt <target> <amount> [source=<name>] [resetCooldown]` hits one living entity once through the game's own damage call, with one of 20 vanilla damage sources by name (`generic` by default, `magic`, `inFire`, `onFire`, `lava`, `fall`, `outOfWorld` and others; an unknown name fails and the message lists them), so armour, potions, the hurt cooldown and every mod's listeners treat it as a real hit of that source. `resetCooldown` clears the hurt cooldown first. It needs no session and no client, and is not an inbox verb: put it in a bundle. Use it instead of building a mob, lava or a fall when the card is about what the mod does with a hit, not about the source itself. The `HURT` record, written whatever logging is on, gives `accepted` (the game took the hit, not that health dropped), `healthBefore` and `healthAfter`; how much got through is in `ENTITY_DAMAGE`. A player is protected after a join or a respawn (Waiting For The Client), and a creative player refuses every source but `outOfWorld`. A fatal hit of the operator writes, in one tick, `ENTITY_DAMAGE` (with `entity_damage` on), then `OPERATOR_DEATH`, then `HURT`, with exactly one `ENTITY_DAMAGE` for that hit (seen on Forge and Cleanroom 0.7.20); a bundle whose `hurt` may kill its operator sets `"operatorMayDie": true`.
  - **Attribute limits.** Each `ATTRIBUTE` record adds `min`, `max` and `ranged`, read through the attribute's own clamp; a limit with no bound is `none`, and a very large or small limit prints in full (Forge's max-health minimum as `1.401298464324817E-45`). `devtool inspect attributes <target> <attributeName>` reads one attribute, the name's case ignored; a name the target lacks fails, with `target` and `targetUuid` on the `ERROR`.
  - **`session end`** is the same as `session stop`.
  - **Clearer errors.** An unknown log category fails with the valid ones in the message and in the `ERROR` record's `valid`. Every `ERROR` leads with `side`, as every other record does. The `devtool.session.none` message names `devtool session start <name>`.
  - **Two new record types**: `HURT` and `FOCUS` (Player Input); their fields are in the pinned `AGENTS.md` record vocabulary.
  - **Mixed versions.** An older client on a `1.13.0` server keeps working, and every server-side part works with it: `hurt`, the attribute limits, `spawnProtectionTicks`, the `await client` fields and the waited inbox requests. `client await screen`, `focus gained force=true`, and keys on a hover or a button or point click are refused at once with `devtool.client.noClient`, the `ERROR` naming its version and `1.13.0`, and `await screenshot` of a client step's picture is refused `devtool.screenshot.noReport`. A `1.13.0` client on an older server sends none of the new report fields (`gameFocus`, `forcedFocus`, the `noButton` details, the click `keys`) and no step picture reports. Pin the same version on both sides unless the card is about the mix.

- From `1.14.0`:
  - **Setting a held slot.** `devtool heldslot <player> <0-8>` sets a player's held hotbar slot from the server, also while a mod's screen is open and for a client without the toolkit (`HELD_SLOT`). It only sets the state. A card about how a player selects a slot uses `client select`.
  - **Clearer refusals.** `routeUnavailable` names the missing class, field or method in `detail`. A refused `await log client` writes its `AWAIT` record. A command that another mod refuses through Forge's command event has a `key`.
  - **Twelve new record types**: `HELD_SLOT`, `RECORDING`, `INPUT_TRACE`, `INPUT_CLICK`, `SOUND`, `PARTICLES`, `CAMERA_TRACE`, `FRAME_TIME`, `POSE`, `PICTURE_COLOR`, `PICTURE_REGION` and `CLIP`; their fields are in the pinned `AGENTS.md` record vocabulary.
  - **Mixed versions.** An older client on a `1.14.0` server keeps working. `heldslot`, `expectFailure` and the server inbox in single player need nothing from the client. The new `screenshot` options are refused at once with `devtool.screenshot.noClient`, and `client record` and `client pose` with `devtool.client.noClient`. Pin the same version on both sides unless the card is about the mix.
- From `1.15.0`:
  - **The owner's mouse stays free.** `client.leaveMouseAlone` (Safe Baseline Environment above) keeps the game from moving, hiding or holding the mouse on its own. `MOUSE_POLICY action=installed` at game start proves it is on, and every input record says `mouseHeld`. Send `client pointer park` after a screen opens and before a picture you compare: without the centring, a slot can be lit where the owner's mouse last was.
  - **Checking a bundle before a run.** `devtool bundle check <name>`, or `check <name>` in the inbox, reads a bundle and the bundles it runs without running anything, and writes a `BUNDLE_CHECK` record per command that would fail as written (`problem`), may fail (`possible`) or was not checked (`notChecked`). Run it before a long or multiplayer bundle. No problem found does not mean that the run passes: it does not look at the world or at commands of the game and other mods.
  - **Pictures of several players.** `devtool screenshots <label> <delayTicks> <player>[@<yaw>,<pitch>,<distance>] ...` asks 1 to 8 clients in the same tick and writes one `SCREENSHOT_GROUP` record that says which pictures were saved, failed, left or late. The same tick is not the same animation frame.
  - **Turning a drawn body.** `devtool client body <yaw> [of=<player>]` sets the direction a client draws a body in. Use it before a picture that compares armour or a model, since a teleport turns only the head.
  - **A key without a button.** `client key` presses and holds a mod's binding that has no key, and never gives it one. It does not work inside a screen.
  - **Back to the title screen.** `leave` on the client request channel leaves the world and keeps the game open, so one launch can test several worlds.
  - **Pictures and open screens.** `screenshot <label> wait=done` through the inbox answers when the picture is saved. A picture's record says `screen`, and `BUNDLE_END` says `openScreen` when a run left one open: close it, or the next bundle can stop at its first step.
  - **Changed behaviour.** `client hover ... wait=started` goes on as soon as the pointer is in place: a hover with `item=` or `screenshot=` needs `wait=done`. `delayTicks` after a nested `devtool run` counts from that run's end.
  - **Four new record types**: `MOUSE_POLICY`, `SCREENSHOT_GROUP`, `SCREENSHOT_GROUP_PLAYER` and `BUNDLE_CHECK`; their fields are in the pinned `AGENTS.md` record vocabulary.
  - **Mixed versions.** An older client on a `1.15.0` server keeps working. `client body` is refused at once for it, a key without a button is refused `unbound`, and `hover ... wait=started` waits for the hover's end. Pin the same version on both sides unless the card is about the mix.
- From `1.16.0`:
  - **Land without a player.** In a test session, `devtool land hold <name> <x1> <z1> <x2> <z2> [dimension=<id>]` keeps an area loaded and working, also in a dimension nobody is in, and in a bundle waits until it is generated. Use it for world generation, liquids or machines on a server without a client. Forge's own limit applies (5,000 chunks for each dimension by default); a hold that does not fit is refused with the numbers. Do not raise the limit in a modpack for a test.
  - **Did tested land sleep?** A hold, or `devtool land watch`, which loads nothing, puts `landAsleep` in `BUNDLE_END`. A "nothing changed" result with `landAsleep=true` proves nothing: run it again with the land held.
  - **Blocks before and after.** `devtool blocks snapshot <name> <box>` and later `devtool blocks compare <name> [from=] [to=] [expect=<n>]` say what changed and where. `blocks count` counts an area by block or state, and `blocks update` wakes liquids that generation put down at rest. They compare blocks, not what a chest holds.
  - **Server speed.** `devtool phase start <name>` and `phase stop <name>` measure every server tick between them, with the longest one. The times leave out work at the very end of a tick, such as a bundle's own commands. Measure a quiet phase in the same run, and run nothing heavy beside it. Do not measure world generation with `land hold`: it makes its land outside these times.
  - **Did an item change?** `devtool item snapshot <name> [player]` and `item compare <name> [player] expect=same|changed` compare everything that is saved of the items in both hands, mod data included. Use it for a command or a screen that must not touch the item. Prove once that the comparison sees a real change. `unreadable` is never `same`.
  - **Not inbox words.** `land` and `blocks update` go in a bundle; the inbox refuses them.
  - **Longer requests.** An inbox line may have 2,048 characters, before that 512. A request refused `badArguments` says what was wrong, or shows the accepted form.
  - **Fixed.** Answers of two clients that arrive together no longer count for the wrong player. A server closes while a bundle it started still waits. A `tp` over about a million blocks no longer hangs single player: test a mod that teleports that far once without the toolkit, since the fix covers it too. `devtool hold` in the air no longer ends with `reason=moved` after the server stood still.
  - **Twelve new record types**: `LAND`, `BLOCK_SNAPSHOT`, `BLOCK_COMPARE`, `BLOCK_CHANGE`, `BLOCK_COUNT`, `BLOCK_TOTAL`, `BLOCK_UPDATE`, `TICK_TIME`, `PICTURE_TOUR`, `PICTURE_TOUR_STOP`, `ITEM_SNAPSHOT` and `ITEM_COMPARE`; their fields are in the pinned `AGENTS.md` record vocabulary.
  - **Mixed versions.** An older client on a `1.16.0` server keeps working. `tour`, `land=` on a screenshot and `players=` on a recording are refused at once for it. Pin the same version on both sides unless the card is about the mix.

## Pictures And Recordings

From `1.14.0`. The pinned version's `AGENTS.md` owns the options, the limits, the records and the refusal reasons; read its parts on measuring a picture, recording an animation, recording on the client and reading a body pose first. This section says how the workflow uses them.

**What they replace.** The client writes facts that only a person or a project script could give before:

- **`devtool screenshot <label> find=#RRGGBB region=<x>,<y>,<width>,<height> anchor=<point>`** counts a colour's pixels and gives the box around them, and reads one region's mean colour and hash. In a bundle, after `await screenshot`, `devtool assert picture <label> color <#RRGGBB> min <n> [max <n>]` or `assert picture <label> same <otherLabel>` judges it. Use it for a bar's length, a tint or a HUD that must not move. `anchor=bottom_center` and the other points keep a test valid at any window size.
- **`burst=<2-100> every=<1-20>`** takes a row of pictures, `camera=<yaw>,<pitch>,<distance>` takes them from another side of the player, and `clip=mp4,gif,sheet` with `slow=<1-20>` joins them. Use it for an animation, an effect or a swing.
- **`devtool client pose [player]`** gives the angles of the head, body, arms and legs as drawn.
- **`devtool client record input|sounds|particles|camera|frames on [seconds=<n>]`** and `... off` write what happened between two steps: the owner's keys and clicks in order, each sound about to play, particles asked and really added, the camera's angles with roll, and frame times.

- From `1.16.0`, **`devtool tour <label> <place> ...`** takes one picture from each of 1 to 64 places, `[<name>@]<x>,<y>,<z>,<yaw>,<pitch>`, and brings the player back. Use it for a building or a landscape, in place of a `tp`, a wait and a screenshot for each view. The player is really moved to each place, so mobs and traps can react; if the game crashes during a tour, the player stays at the place of that moment.
- From `1.16.0`, **`land=<x>,<z>[,<x2>,<z2>]`** on a screenshot waits until the client has that land and has drawn it, and makes no picture when it does not come (`landMissing`). Use it for a picture of anything built far from the player. Every picture's record says how much land the client had: read it before you judge that something is missing in a picture.
- From `1.16.0`, a `frames` recording says how many other players its frames drew, and `players=<n>` starts it only when that many are drawn. Use it for a crowd, so empty land is not measured.

**Which one for which question.**

- The agent reads the `sheet`, one image with each picture's number and tick. The MP4 and the GIF are for the owner, or for an agent that takes video; give a short animation `slow` there.
- A number answers "did it change, where, how much, in which tick". How it looks, moves, sounds or feels to a player stays an owner check, and `guidelines/animation-and-effects.md` keeps its own checks.
- When the owner plays a card by hand and the result surprises, use `record input` on a repeat of the card. Tell the owner first: the game shows a chat line, and typed text is never recorded.

**Rules for bundles and cards.**

- Like the client actions, recordings and the pose need `client.allowActions=true` on that client.
- Measure once, look at the picture, then write the expected value. A colour drawn half transparent or lit by the world is not the colour in the code. The pixel count grows with the GUI scale, so fix the scale or use a wide `min`.
- Before judging a burst read `lateTicks` and `maxLateTicks`: a game below 20 frames a second cannot keep up with `every=1`. Nothing heavy runs beside it ([Recovery And Timing Checks](manual-validation.md#recovery-and-timing-checks)).
- Give `await screenshot` for a burst a timeout of at least `burst` times `every` plus 200 ticks, more for large windows, and wait before `client quit`: files not yet written are lost. An MP4 is not compressed (about 3 MB a picture at 1920 by 1080), so keep the window small.
- `SOUND` says a sound is about to play, not that it is heard: compare `distance` with the range. `PARTICLES` does not see a mod's own particle engine. Compare two `frames` runs only with the same `fpsLimit`, `vsync` and `focus`.
- `client pose` of the player themselves needs `client view back` first. A side camera can miss land that the player's own place hides, and shader mods are not tested with it.

## Test Asset Retention

Runtime bundle files may be ignored and temporary, but evidence must remain attributable.

- Record the runtime bundle path and hash in the owning issue before cleanup or replacement.
- Preserve the relevant log or rotated log when a restart could overwrite its identity.
- Keep reusable regression bundles under a clearly named project verification directory when the project benefits from version-controlled test assets.
- Do not copy toolkit source, binaries, or its own example bundles into the mod repository merely to preserve a scenario.

## Owner-Facing Test Cards

Toolkit-assisted cards still follow `guidelines/manual-validation.md`. The session map should state that the toolkit is active, the pinned version, the runtime that hosts it, any automatic baseline, whether the agent runs the bundles through the inbox, whether the inbox opens by itself and the agent takes the menu steps, whether the agent makes the player actions and input steps, with their routes, whether a second player's game is driven through `client for`, and the bundle names that will be used.

With the inbox open, **Do this** holds no toolkit command at all: the agent has already run the setup bundle and says so in **Starting state**, and the steps are only the gameplay. When the inbox opens by itself at the join (Command Inbox) and the agent takes the menu steps (Client Request Channel), the session's first card is only the launch, in its own copy block with its folder (`guidelines/collaboration-guidelines.md`), or, when the agent launches the development client (`guidelines/manual-validation.md`), no card at all, and the owner then waits at the title screen; the session map says that the agent creates or opens the world, or connects. Where the inbox cannot open by itself, the first card of a session, and the first after anything that closes the inbox, starts with:

```text
/devtool inbox open
```

Without the inbox, place only the bundle command under **Do this**, then the gameplay:

```text
/devtool run <bundle_name>
```

Put records, counters, log lines, bundle completion, result files, screenshots the agent reads, and authoritative inspections under **I will verify**. Ask the owner to report only results the agent cannot obtain from the runtime files.

Do not call a bundle successful because the command was accepted. Inspect its end record, failures, readiness marks, enabled categories, and relevant setup inspections before accepting the gameplay result.

## Toolkit Feedback

When the toolkit is selected, create:

```text
workspace/documentation/agent-diagnostics-toolkit-feedback.md
```

from `setup/agent-diagnostics-toolkit-feedback-template.md`.

Record a feedback entry when development reveals:

- A missing generic fixture, action, observer, inspection, filter, lifecycle hook, or client default that would reduce repeated owner work.
- A command, record, or failure mode that an agent could misinterpret.
- A defect or compatibility problem in the toolkit.
- A recurring bundle pattern that belongs in the toolkit rather than every mod project.

Do not record mod-specific game logic as a toolkit request. Separate observations from suggested solutions and include the toolkit version, environment, reproduction, expected diagnostic value, current workaround, and supporting log or bundle paths.

Use these statuses:

- **Candidate:** observed once and worth retaining.
- **Confirmed:** reproduced or encountered in more than one relevant test.
- **Reported:** transferred to the toolkit project or issue tracker.
- **Resolved:** verified in a later toolkit version.
- **Rejected:** determined to be mod-specific, unsafe, outside toolkit scope, or not useful enough to retain.

Feedback collection does not authorize changes to the toolkit repository or opening an external issue. Those are separate actions. The pinned version changes only under [Changing The Pinned Version](#changing-the-pinned-version).

## When Not To Use It

Do not force toolkit use when:

- The selected runtime is incompatible with the available toolkit artifact.
- The check is entirely automated and the toolkit adds no evidence.
- The required observation is purely visual, audio, timing-sensitive at the client, or internal to the mod and the toolkit cannot expose it.
- Installing it would alter an external environment outside the owner's approved test scope.
- A minimal mod-specific fixture provides stronger and simpler evidence.

Record the limitation or alternative. Optional tooling must not become a gate that prevents valid testing.
