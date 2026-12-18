[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Getting started](README.md#getting-started)

# From Idea to Release

**What happens between “I want to see how much damage I deal” and a mod someone else can install?**

Let’s follow the damage numbers from [Your First Mod](your-first-mod.md) through a first release. The question that will shape this one is surprisingly small. When two players attack the same target, whose numbers should each player see?

![Explore the idea, design the behavior, build and test it, then prepare the release. A playtest can send you back to a design decision.](assets/release-path.svg)

The workflow numbers its stages from 0 to 8. You’ll see those names in the agent’s updates. You can pause at every stage or [choose which transitions to review](../guidelines/process-control.md#stage-transition-preferences). The agent still does the work in between and asks about decisions that need you.

[Explore](#explore) · [Design](#design) · [Build and test](#build-and-test) · [Release](#release)

## Explore

### 0. Project Setup

The agent checks your tools, asks where the mod will run and helps you choose how to test it. For this project, we’ll build a Forge mod for Minecraft 1.12.2 and test the packaged mod on Cleanroom.

**Your first decision** is how involved you want to be. You might want to review every design choice on your first project and delegate routine decisions on the next. Once the setup looks right, the agent asks you to start Initial Development.

### 1. Concept and Scope

What should players be able to do on day one? Here’s a small first release.

> Show the damage I deal. Make critical hits easy to spot. Keep individual hits readable so I can compare weapons.

A combat history screen sounds useful too. You can save it for a later update without delaying the first playable version.

### 2. Feasibility Research

The agent investigates how Minecraft reports hits, how it identifies the attacker and which other mods might draw numbers over the same target. If you provide a reference pack, the agent can inspect its mods and settings for likely conflicts.

You might learn that a mod you already use has its own damage display. Now you can decide whether to support it, explain how to disable one display or reconsider what your mod adds. The reference pack is optional. Players outside it still matter.

## Design

### 3. Requirements Definition

This is where “show the damage I deal” becomes a decision about multiplayer. Suppose Alex and Sam hit the same target.

| What happens | Alex sees | Sam sees |
| --- | --- | --- |
| Alex deals 8 damage | 8 | Nothing |
| Sam deals 4 damage | Nothing | 4 |

**Would you expect both players to see both hits?** That’s a different design. This is a good moment to say so. The table gives the agent a precise check to run later.

### 4. Architecture Definition

The agent works out how the mod can deliver the agreed behavior. One possible design lets the server identify the attacker and send the result to that player. The player’s client controls the size and movement of the number.

That split raises a practical question for you. If the mod needs to be installed on the server, can the players you’re designing for use it? Ask the agent to explain any installation requirements and alternatives before you settle on a design.

## Build and test

### 5. Project Initialization

Now the agent needs an empty repository for the mod’s source. If you haven’t created one yet, this is when to provide it. The agent sets up the approved template, checks the build and keeps the mod’s Git history separate from the workflow.

### 6. Implementation Plan

The agent breaks the work into changes you can judge individually. A first plan might start with a normal hit, add the critical-hit pulse, then check repeated hits and multiplayer visibility.

Look for **how each promise will be checked**. A screenshot can show that a number appeared. To establish that only the attacker saw it, the plan needs a second player’s view of the same hit.

### 7. Implementation

The agent builds each change, runs the agreed checks and arranges independent review. With permission, it can prepare a local server and two test clients to check the table above. A separate check on the packaged mod establishes how it behaves on the selected Cleanroom version.

You might only need to watch a short fight. Suppose the numbers are accurate, but the third hit hides the target’s name. What happens next depends on what you want to change.

| Your feedback | What the agent revisits |
| --- | --- |
| “Keep the individual numbers. Move them clear of the name.” | Adjust the layout and repeat the crowded fight. |
| “I’d prefer one running total after all.” | Revisit the individual-hit requirement, the design and the checks that depend on it. |
| “Let nearby players see my hits too.” | Reconsider who receives each hit and update both sides of the multiplayer test. |

You can [compare the two display options](working-with-your-agent.md#ask-for-a-comparison) before committing to a change. The agent records the revised decision so the old expectation doesn’t resurface as a bug later.

## Release

### 8. Release Presentation

The agent helps prepare the public description, changelog, icon and screenshots. If it handles packaging, it builds and inspects the release JAR and checks that the intended mod name and version appear in the game.

**Read the page as a player.** Can you tell where to install the mod? Does it say whose damage you’ll see? If you tested one interaction with another mod, does the page describe that result accurately?

### Closing the project and publishing

Before you publish, the agent summarizes what’s ready, what remains unverified and which temporary files can be removed. You explicitly approve closing the workflow. You can defer cleanup.

After closure and any required repository updates, look for **Ready to publish now**. For an agent-prepared release, that packet gathers the upload-ready JAR path, listing text, changelog and applicable artwork. Gallery images come in upload order with copyable titles and descriptions.

**You decide when to publish.** The agent can finish the handoff before you upload the mod. Once you publish, share the page URL so the agent can record it.

## When a player requests a change

Suppose someone asks for a setting to see a teammate’s hits. Reopen the same workspace. The agent can use the first release’s decisions and tests to plan a focused update.

```text
Read AGENTS.md and review the last release. I want an optional setting
to show a teammate’s hits. Keep the current behavior by default.
Which decisions and multiplayer checks would we need to revisit?
```

[Previous · Working With Your Agent](working-with-your-agent.md) · [Next · How Testing Works](how-testing-works.md)
