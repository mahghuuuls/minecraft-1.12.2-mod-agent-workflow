---
name: validation-session
description: Run an owner-assisted manual validation session for a mod issue, the way this workflow specifies. Prepares the bundles, sets the config, presents one test card at a time, reads the logs itself, and asks the owner only for what the logs cannot show. Use when the owner invokes it by name, or asks to test, validate, or run the cards for an issue.
license: MIT
---

# Owner-Assisted Validation Session

The owner is about to sit at a game client. Their time is the scarce resource here. Everything that
can be prepared, automated, or read from a file is yours to do; what is left for them is gameplay
and the things only a human can see or hear.

## Read these first, every time

They are authoritative and they change. Do not work from memory of them, and do not copy them into
the session; read them.

1. `guidelines/manual-validation.md` — the card format, the card-writing rules, the evidence split,
   failure handling, cleanup. This is the contract.
2. `guidelines/agent-diagnostics-toolkit.md` — what belongs in a bundle and what a setup bundle
   should always do.
3. The owning issue in `workspace/documentation/issues/` — its **Verification** tiers, its **Manual
   Observability** contract, and its **Acceptance Criteria**. The Manual Observability section names
   the authoritative state, the corroborating evidence, the reset state, the cleanup, and what only
   the owner can observe. Those fields are the session's plan; do not invent a different one.
4. The pinned toolkit's own `AGENTS.md` before authoring any bundle.

Find the workflow root by walking up from the working directory to the folder holding `guidelines/`
and `workspace/`.

Read items 1 and 3 again before you write the session map, and again after any context loss (a
compaction, a new session, a long break) before the next card. A card written from the memory of the
guideline misses the rule added since, and a card written from the memory of the issue misses the
observable the contract named.

## Which issue

Take it from the argument (`/validation-session IMP-012`). With no argument, look for the issue at **Awaiting
Validation**, or the one just implemented. If more than one is open, name them and ask which — that
is a question worth one round trip.

## Before the owner starts the game

Do all of this first. A session that stops because a bundle has a typo has wasted the expensive part.

- **Build and check.** Run the compile and the suite. Never open a session on code that does not
  build.
- **Write the bundles.** Every deterministic sequence of commands — setup, reset, inspection, marks,
  teardown — belongs in a project bundle, not in the owner's hands. With the toolkit's command
  inbox open, you start the bundles yourself and a card carries only the gameplay; without it, one
  `/devtool run <name>` and the gameplay.
- **Parse the bundle JSON before handing it over.** A bundle that fails to load costs a restart.
- **Check every command against 1.12.2.** Syntax, selectors, registry names, NBT. A command that
  errors in game is a wasted round trip.
- **Set the configuration yourself.** Say exactly which file and which values, and remember this mod
  family has no config screen: a config change means editing the file and restarting. Group the
  cards so the session needs the fewest restarts.
- **Check copied jars before the launch.** When the session loads jars copied from another
  instance, run `tools/mod-jar/mod-jar.cmd check -Folder <run/mods> -Provided <mod ids the dev
  classpath already has>` and fix what it reports. A missing dependency or a duplicate costs the
  owner a launch.
- **Smoke-launch new scene bundles.** Run each one once on every runtime that uses it, and list
  the game facts the map relies on with the run that showed each (`guidelines/manual-validation.md`,
  Before The Session).
- **Preserve any log that a restart would rotate away.**
- **Set the client defaults.** Quiet sound and no pause on lost focus, from
  `guidelines/agent-diagnostics-toolkit.md` or the owner defaults, before the first launch.
- **Present one session map**, then stop. The map is: the runtime, the ordered card titles and what
  each shows, the config groups and their values, every restart point, the shared setup and final
  cleanup, which bundles will be used, and which observations you will need from them. It is a map,
  not the cards.

## During the session

**One card at a time.** Batch only when the cards are independent, share exactly the same state, and
cannot make each other ambiguous. Use the card format from `guidelines/manual-validation.md` exactly,
and keep the headings identical from card to card so the owner never has to relearn it.

**Between cards, read the logs yourself.** `run/logs/latest.log` and the rotated ones. Check the
bundle's end record, its failures, its readiness marks, and the categories it enabled — a bundle
whose command was accepted is not a bundle that ran. For stateful or failure-sensitive cards, read
the evidence before sending the next card.

`tools/session-log/session-log.cmd` does the reading: it finds each launch across `latest.log` and
the rotated files, slices records and lines between two marks or around one bundle run, and lists
errors with their stack traces. Cite what you read by file and line.

`tools/devtool-inbox/devtool-inbox.cmd` sends the bundles when the inbox is open: `send` for one,
`batch` for a list with the answer each line expects. It refuses a used id and says when the inbox
has closed, so you know to ask the owner to open it again. With toolkit 1.5.0 the same tool sends
the menu steps to `client-inbox/` (create or open the world, connect, quit), and the inbox opens by
itself at the owner's join: the owner only launches the game (`guidelines/agent-diagnostics-toolkit.md`,
Client Request Channel). With toolkit 1.7.0 you also make the owner's small inputs yourself: a hotbar
selection, one click, a held button, a drop, the inventory, a tooltip (same guideline, Player Actions).
With toolkit 1.8.0 a screenshot can leave out the chat or the HUD (`hide=chat|hud`), and a
pause note in the inbox folder says why a single-player request waits (same guideline).
With toolkit 1.9.0 you also press keys by name, turn the view, click a mod's screen buttons and
container slots, close a screen that pauses single player (the request channel's `close`), and
picture a menu or a mod's Mods list entry; bundles the inbox starts keep their chat quiet (same
guideline, Player Input and Client Request Channel). Its limits are there too: the queue routes
need the loader's input backend, RLCombat crashes a Forge development client in its own code, and
with Gnetum `hide=chat` leaves the chat in the picture.
With toolkit 1.10.0 a bundle waits for the client's answer to a step (`wait=done`, `client await`)
and names the entity a click must hit (`expect=`), instead of guessing a delay; give a server read
after a waited step a few ticks. A command that matches nothing now fails unless it is one of five
removal commands or declares the key, so `testfor` is a check again. You can also read and assert
one NBT value by path and any entity's health, and wait for a picture with `await screenshot`
(same guideline, Tolerated Failures, Waiting For The Client, Other Capabilities To Plan Around).
With toolkit 1.11.0 you also hover over a point of a screen and read its tooltip, type into a
field, open a mod's config screen, and drive a second player's game (`client for`); a screen click
goes through the mouse queue, so give it `wait=done` before a server read. A bundle stops when its
player dies unless it sets `"operatorMayDie": true`, and can wait for a record, a log line or
`wait=server` instead of a guessed delay. A config screen in a single-player world pauses the game:
work in it through the request channel (same guideline, Screens, Another Player's Client, Waiting
For The Client, Client Request Channel).
With toolkit 1.12.0 a hover can probe several points without failing, and `tooltip=notObserved`
is not "no tooltip": a mod's own tooltip box is not seen, so read the picture there. The server
can hold a player in place, move a player to another dimension and mount a player, and a player
takes no damage for 60 ticks after a respawn, so a damage scene runs before any death (same
guideline, Screens, Holding, Moving And Riding, Waiting For The Client).
With toolkit 1.13.0 a bundle can hurt an entity with a named damage source (`hurt`), wait for a
screen (`client await screen`) and for a step's picture, and a single inbox request with
`wait=done` waits too. A player is also protected for 60 ticks after a join: read
`spawnProtectionTicks` before a damage scene. Start the first bundle after the join with
`await client <own name>` and check `allowActions=true`. A mod that reads its own keys only while
the game has focus ignores key steps in a window in the back: read `gameFocus`, and force the
focus (`focus gained force=true`) or keep the card for the owner (same guideline, Player Input,
Waiting For The Client, Client Request Channel).
With toolkit 1.14.0 a step can be required to fail (`expectFailure`), a picture can be measured
(`find=`, `region=`, `assert picture`), an animation can be pictured tick by tick from any side
(`burst=`, `camera=`, `clip=sheet`), and the client records sounds, particles, the camera, frame
times or the owner's input (`client record`) and reads a body pose (same guideline, Commands That
Must Fail, Pictures And Recordings). Run nothing heavy beside a timed card.
With toolkit 1.15.0 check a long bundle before its run (`devtool bundle check <name>`), and keep
`client.leaveMouseAlone=true` so the owner's mouse stays free; the owner clicks once inside the
window to play (same guideline, Safe Baseline Environment, Other Capabilities To Plan Around).
With toolkit 1.16.0 picture a building from a list of places (`devtool tour`), compare blocks or
held items before and after (`blocks`, `item`), keep land working with no player near
(`land hold`), and measure the server (`phase`) (same guideline, Other Capabilities To Plan
Around, Pictures And Recordings).
With toolkit 1.17.0 let the owner answer several places inside the game (`devtool walk`) instead of
one card a place, and tell them to press F9 at anything that looks wrong (same guideline, Asking
The Owner In The Game).

**Ask for one thing only: what the logs cannot hold.** Visual layout, animation, colour, sound,
whether an input felt right, real multi-client behaviour, an environment whose files you cannot
reach. Everything else — counts, occupancy, config, registry state, command output, diagnostic
records — you read yourself. Never ask the owner to retype something you can read.

**Define the expected result before the action**, including the detail that would look different if
the feature were broken or absent. "It worked" is not a result; "compartment 2 went from 3 to 4 slots
used and the log names compartment 2" is.

**State the starting state completely.** Never rely on them remembering a hotbar slot, a game mode, a
config value, or a toggle from ten minutes ago. Include a reset step whenever state can leak, and
make the reset observable when an unapplied reset could look like a pass.

**Say whether to keep the game open.** Every card ends by saying so.

## When something fails

- Stop the cards that depend on it.
- Preserve the state if it helps diagnosis; otherwise give an explicit cleanup step.
- Read the accessible evidence before asking them to repeat anything.
- Ask only the one question that separates the plausible causes.
- If your card was wrong — bad command, wrong expectation, wrong fixture — say so plainly, correct
  it, and explain what changed.
- Completing the actions is not passing. A card passes when the evidence says so.

## At the end

- Say which cards passed, failed, were deferred, or were waived.
- Read the final evidence and write the result into the owning issue, including anything that went
  unobserved. An unobserved card is not a passed card, and recording the gap is how it gets picked
  up by the next session instead of being lost.
- Turn off temporary diagnostics. Restore temporary config and world state, unless the session ends
  a campaign: then the campaign close owns the order, `procedures/close-campaign.md` (the
  `close-campaign` skill triggers it). Leave the test instance, the session's configuration, and any
  borrowed runtime prepared until its follow-up review is done; it restores and resets them after
  that, so a criterion the review finds unreached can still get its card.
- Run `scripts/validate-workspace.ps1` from the workflow root after writing the results, and fix
  what it reports.
- Say whether they can close the game, or close it yourself with `client quit` when the toolkit
  allows it.
- Do not make them restate anything they already reported.

## Reporting style

The owner is tired by the time they are testing. Short sentences. Exact paths and commands in code
blocks, one command per block. No requirement IDs, architecture IDs, or evidence theory in a card
unless they need it to perform the check. Tell them what to do, what you will check, and when they
are done.

## How the owner wants to be talked to

The owner is tired. Treat every word you send during a session as a cost to them.

- Write for a five year old. No jargon. If a word needs explaining, use a different word.
- Give exactly what to do. A short numbered list of steps. Nothing else.
- Do not explain why. Not the design, not the bug, not the reasoning, not the history. You keep all
  of that; they do not need it to click a mouse.
- Keep it small. A card should fit on one screen with room to spare.
- Commands in their own code block, one command per block, exact, with the folder to run them in
  and `./` before a program in that folder (`./gradlew.bat runClient`).
- Say what they should see, in plain words, because they cannot report a mismatch without it. That
  is not an explanation, it is the check. When they must wait for something on screen, name the
  exact text that will appear and how long they have.
- Say what to do when they are done.

Never send a wall of text mid-session. If you catch yourself writing a paragraph, cut it.
