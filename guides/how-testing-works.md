[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Testing and compatibility](README.md#testing-and-compatibility)

# How Testing Works

**How much time will you spend testing your mod?** That depends on what you need to know. Your agent can check hundreds of damage values without opening Minecraft. You might learn more about the feel of a critical hit from ten seconds of combat than from all those checks combined.

The aim is to save your playtime for questions that need your eyes, your judgment or access only you have. Here’s how that works for the damage numbers in [From Idea to Release](from-idea-to-release.md).

## Start with a promise to the player

> In multiplayer, you see the damage you deal. Other players’ hits stay off your screen.

Suppose Alex and Sam are fighting the same target. Alex lands a hit for 8 damage. Sam sees nothing. Is that enough to call the test a success?

![Alex hits for 8 and only Alex sees 8. Sam hits for 4 and only Sam sees 4.](assets/swap-attackers.svg)

*Expected results for a two-player test. Each row shows one attack from both players’ perspectives.*

**Sam’s display could be broken.** Swapping attackers gives Sam a chance to see a number too. It also catches a bug that always sends numbers to Alex. A single screenshot of Alex’s first hit would miss both problems.

There’s one more distinction. If your promise is about what appears on screen, check both screens. If you also promise that the server sends damage information only to the attacker, the agent needs to check who received the message. A client could receive data and simply hide it.

## How the agent chooses a test

Each question calls for a different setup. You won’t need every environment for every change.

| What you want to know | How the agent can check it |
| --- | --- |
| Does 8.25 display as 8.3 with the chosen rounding rule? | Run a small calculation test without launching Minecraft. |
| Does the number follow a moving target? | Trigger a hit in a development client and inspect the result as the target moves. |
| Can a dedicated server process a hit? | Start a separate server and check what happens when a player attacks. |
| Does the mod players will download work on Cleanroom? | Load the packaged JAR on the selected Cleanroom version, join a world and exercise the feature. |
| Can players use it without an optional HUD mod? | Run a setup where that mod is genuinely absent. Disabling its display still leaves its code installed. |
| Does the right player see each hit? | Connect two clients to the same server and compare both views of each attack. |

A successful Forge development run still leaves the Cleanroom question open. Before a new packaged campaign or release check, the agent reviews the required Cleanroom version and verifies the exact files for that test. If a required update can’t be tested yet, the agent explains which result is still missing.

A reference pack can help identify another mod that draws damage numbers. The agent can test that pairing in isolation. A claim about the entire pack needs a broader check with its relevant mods and settings.

## Should I use the Agent Test Toolkit?

**Yes, we highly recommend it.** The [Agent Test Toolkit](https://github.com/mahghuuuls/agent-test-toolkit) provides much of the automation inside Minecraft. It’s a separate, optional mod for your test environment. Players don’t need it to run your finished mod.

In the two-player example, the agent can use the Toolkit to connect both clients to a local server, repeat the attacks and capture screenshots from each player’s perspective. After a fix, the agent can run the same sequence again.

Without the Toolkit, the agent can still run code tests and inspect the packaged JAR.

The agent can move your project to the newest stable Toolkit release without asking, and tells you when it does. If you want to decide each time, tell the agent to save **Ask first** in your defaults.

## Before an isolated test

The workflow prepares both client and server files, even when you only plan to open the client. That’s why [Project Setup](../stages/0-project-setup.md#test-instance) checks two decisions before preparation.

- Have you accepted the Minecraft EULA for local test servers?
- Which in-game actions may the agent perform through the Toolkit?

If either decision is missing, preparation stays pending. You can discuss a launcher-based test with manual steps or record which checks remain open. Permission to prepare files is separate from permission to launch the game or a server.

Check the [runtime requirements](../tools/cleanroom-runtime/README.md#requirements-and-limits) with your agent before scheduling a session. Isolation gives the test its own game folders. It doesn’t sandbox mod code, so use builds you trust.

## What happens while Minecraft is running?

With your permission, the agent can prepare a separate game directory and launch Minecraft. A multiplayer check may need permission for a server and two clients at once.

The agent groups compatible checks to save restarts. Changing an installed mod may require a fresh launch. Checking whether a preference survives a restart requires closing the game and opening it again.

If the agent can read a log or collect a screenshot, you can leave that work to it. If your setup requires you to launch the game, the agent should tell you when and what to expect.

## When the agent asks you to play

A screenshot can show that two numbers fit above a target. It can’t tell you whether you can read them while dodging an attack. Here’s an example of a prepared check.

> **Readability during combat**
>
> A named target is in front of you. When you’re ready, the agent will trigger three quick hits. Keep your crosshair on the target.
>
> Can you read each number without losing sight of the target’s name? Watch the third hit especially. Leave the game open for the agent to finish the session.

A short “All three were readable” is enough if it works. If something goes wrong, describe the moment it changed.

```text
The first two hits were clear. On the third hit, the oldest number
covered the target’s name until it faded.
```

The agent can use that sequence to reproduce the problem, check the correction and tell you whether another look is needed.

### What if you can’t test right now?

When planning checks that need your participation, you can choose how to handle each one.

- **Test now** means the affected work stays open until you do the check.
- **Defer** means you agree on a later point to run it, such as the next combat playtest.
- **Waive** means you accept leaving it untested for this round. The limitation stays in the record.

A deferred or waived check never counts as a pass.

## How to read a result

When the agent reports a result, look for how it knows. These examples illustrate the three labels you’ll see in project records.

| Label | Example |
| --- | --- |
| **Observed** | During the run, Sam’s screen showed 4 after Sam hit the target. |
| **Inspected** | The saved configuration file contains the setting to show only your own hits. |
| **Inferred** | A second HUD mod might be drawing the duplicate number because it handles the same event. |

That last explanation gives the agent something to test. It can repeat the same hit with and without the second mod and compare the results before recommending a fix.

For a concise summary before you join a session, ask:

```text
Which checks have you already completed on this build?
What still needs my judgment, and can we cover it in one prepared session?
```

To find the exact build, logs or screenshots later, start with [how to trace a result](../references/implementation-guide.md#how-do-i-trace-a-result-back-to-the-build).

[Previous · From Idea to Release](from-idea-to-release.md) · [Next · Compatibility and Modpack Awareness](compatibility-and-modpack-awareness.md)
