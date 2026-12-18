[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Getting started](README.md#getting-started)

# Your First Mod

**What do you need before you can start?** A folder, Git, a coding agent that can read and edit workspace files and run commands, and a rough idea of what you want players to experience.

Before implementation, check how you’ll arrange [independent review](../stages/7-implementation.md#independent-review-availability). If your agent can’t delegate a review, you can use a separate agent session or a qualified human reviewer.

Your first session can end with a useful decision about the mod. The first build can wait. This guide follows one idea from the opening conversation to a playable test on **Minecraft 1.12.2 with Cleanroom**.

[Open the workspace](#1-open-the-workspace) · [Choose your setup](#2-choose-your-setup) · [Shape the idea](#3-shape-the-idea) · [Try the first build](#4-try-the-first-build)

## 1. Open the workspace

Create a folder for this mod and open a terminal there. Clone the workflow into it.

```bash
git clone https://github.com/mahghuuuls/minecraft-1.12.2-mod-agent-workflow.git
```

Open **`minecraft-1.12.2-mod-agent-workflow`** in your coding agent. You should see `AGENTS.md` at the top level. This is the folder to reopen when you return to the project.

Start with this message. Replace the last line with your own idea.

```text
Read AGENTS.md and guide me through Project Setup for a new Minecraft 1.12.2 mod.
I want players to see how much damage they deal and spot critical hits at a glance.
```

If you already have an `owner-defaults.md`, give the agent its local path or attach it with the message. If you have a concept document, share that too. A few sentences are enough.

By default, the agent makes routine commits to your mod repository and normally pushes when the release is ready for handoff. If you want to approve each operation, add this to your first message.

```text
Ask me before committing or pushing my mod’s source.
```

> **Already have working code?** Use the [existing mod prompt](../README.md#quick-start) so the agent can assess your repository and preserve its history.

## 2. Choose your setup

The agent checks your tools and asks about the project. It helps to separate decisions about this mod from choices you’ll want to reuse.

| Question | A useful first answer |
| --- | --- |
| What are we building for? | A Minecraft 1.12.2 Forge mod with Cleanroom compatibility. |
| Where should we test it? | Prefer an isolated test world. Ask the agent to check what’s available before downloading anything. |
| Will it work alongside other mods? | Name the ones you care about. If you have a reference pack, you can share its path for read-only research. |
| When should I get involved? | Ask to review player-facing decisions and try changes whose look or feel needs your judgment. |

The bundled isolated test tools use Windows x64, Python 3.11 or later, suitable Java versions and local Minecraft files. The agent can identify what’s missing. Review permissions for downloads, launches and automated controls separately. You can start without a test modpack.

We **highly recommend** the [Agent Test Toolkit](https://github.com/mahghuuuls/agent-test-toolkit) to reduce repetitive in-game testing. The [isolated test setup](how-testing-works.md#before-an-isolated-test) prepares server files even for a client-only check. Expect the agent to confirm local test-server EULA acceptance and permission for Toolkit actions before preparation.

### What should I set up once?

If you expect to make several mods, I recommend starting with a local preferences file and a private documentation backup. You can also start with local notes and add backups later.

```text
Help me create an owner-defaults.md I can reuse across projects.
Walk me through setting up one private GitHub repository for documentation
backups. Show me what would be uploaded before I approve it.
```

Keep your preferences somewhere you can point each new agent to. They can cover your usual license, test setup and review choices. A shared cache can also save repeated downloads of verified public files.

**Why a separate documentation repository?** Imagine returning six months later. The code tells you the size of a damage number. Your notes explain why a bigger version obscured the target and which settings you tried.

| Where things live | What goes there |
| --- | --- |
| This workflow checkout | The instructions and tools your agent uses. |
| `workspace/documentation/` | The working notes, decisions and test results for this mod. |
| One optional private GitHub repository | Backups of eligible documents at checkpoints and handoffs after you opt in. Each mod gets its own folder. |
| A separate source repository per mod | The code and history of the mod itself. Pushing the code leaves the local notes behind. |

See [how the projects share a backup repository](../README.md#documentation-backups). Your local files remain the working copies. Artwork backup is a separate choice.

## 3. Shape the idea

After you approve setup and the agent proposes **Initial Development**, review the direction together. Here’s an illustrative exchange from the design phase.

> **You** · I want critical hits to stand out, but I don’t want numbers covering the fight.
>
> **Agent** · Should the number stay large, or start large and shrink? I’d try a quick pulse. It gives you a cue at the moment of impact and takes up less space during repeated hits.
>
> **You** · Try the pulse. Keep the normal number readable and leave the crosshair clear.

![Design sketch comparing a normal damage number with a larger critical number that settles back to normal size.](assets/critical-hit.svg)

*Design sketch. The same value appears throughout so you can compare size alone.*

That conversation gives the agent several concrete questions to investigate. How does the game identify a critical hit? Could a second mod draw another number for the same hit? Who should see the number in multiplayer?

A reference pack can reveal a conflict. You might decide to support another damage display, document a conflict or leave an integration for later. Players can still use your mod outside that pack.

### When do I create the mod repository?

Once you’ve agreed on the behavior and design, the agent will reach **Project Initialization**. When it asks for the source repository, create an empty one on GitHub and share its URL. Choose a private repository if you want the code to stay private after a push. Leave the README, license and `.gitignore` options unchecked. The agent starts from the approved template and keeps the mod under `workspace/project/`.

The agent then proposes a plan. A useful first playable change here is a normal damage number and a critical-hit pulse. You can judge the difference before spending time on extra styles.

## 4. Try the first build

Ask the agent to prepare a repeatable scene with both types of hit. Agree on the checks and who will launch the game. Here’s how the work could be divided.

| Who | What to check |
| --- | --- |
| Agent | Compare the displayed values with damage dealt. Check that a normal hit never triggers the pulse. |
| Agent | Run the packaged mod on the selected Cleanroom version. Join a world and exercise both hits. A development run on Forge alone cannot establish Cleanroom compatibility. |
| You | During a short fight, can you tell which hits were critical while keeping the target in view? |

If something feels wrong, describe what you saw. You can leave the implementation to the agent.

```text
The first hit looks good. When I hit twice quickly, the numbers overlap
and I lose sight of the target. Keep the size and try a shorter pulse.
```

The agent can repeat the same scene after the change. Ask what it verified, what still needs your judgment and whether any compatibility checks remain open.

## Where to pick up next

You can pause before the mod is finished. Ask the agent to record the current decision and the next check. When you return, reopen the same workflow folder and start with this message.

```text
Read AGENTS.md and workspace/documentation/project-status.md.
What did we last approve, what have we tested, and what needs my decision next?
```

**Next read** · [Working With Your Agent](working-with-your-agent.md) picks up the fight where we left off. How do you explain the overlap and choose between two possible fixes?
