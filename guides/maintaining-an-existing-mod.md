[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Longer projects](README.md#longer-projects)

# Maintaining an Existing Mod

**Do you have to start over every time you want to change a mod?** No. Start with what already works, decide what should change and keep the promises players rely on.

Suppose you come back to the damage display from [From Idea to Release](from-idea-to-release.md) after a few months. A player has left this report:

> I can see my damage numbers, but I can’t see my teammate’s hits. Is multiplayer broken?

Before you spend time fixing anything, there’s a question worth answering. What did this release promise to show?

## Find your starting point

### This mod already uses the workflow

Reopen the mod’s existing workflow folder, the one containing `AGENTS.md` and `workspace/`. A new chat or a different coding agent can pick up from the same files.

```text
Read AGENTS.md and check the project status against the current branch.
What was in the last approved release? Is any work still open?
Tell me where we left off before making changes.
```

The agent checks the project records against the code. If you paused an update or made changes outside the workflow, ask which earlier decisions still hold. A newer release may have changed the behavior you were planning to fix.

### This is my first time bringing the mod here

Start with a [separate workflow checkout](../README.md#quick-start). Give the agent the existing repository URL or local path. If you know which version players are using, include its release link or tag.

The agent works from a copy of the mod repository under `workspace/project/`. A fresh clone won’t include uncommitted edits from another checkout. Tell the agent about any work in progress and confirm which revision to assess. Your latest commit may be several changes ahead of the version players have.

If a push triggers a build or deployment, review the [Git defaults](making-the-workflow-yours.md#control-when-code-goes-online) before you start.

```text
Read AGENTS.md and guide me through Project Setup for an existing
Minecraft 1.12.2 mod. Assess the current release before we change it.
Show me what you could verify and what remains uncertain.
```

During [Existing Mod Assessment](../workflows/existing-mod-assessment.md), the agent reviews the source, Git history, documentation and available releases. It tries the existing build and tests where the environment permits. Your repository keeps its history. You don’t need an empty repository or a new template.

The first checkpoint is a review of what the agent found. After that, you work through four familiar questions about the existing mod. What belongs in it? What is technically feasible? Which behaviors do players rely on? How is the code organized?

Together, those answers form the **baseline**, an agreed record of the version examined, its behavior and what remains unknown. If the mod page promises multiplayer support but nobody has checked it on Cleanroom, that gap belongs in the record. Once you approve the baseline and close the assessment, you can plan changes against that starting point.

## Is it a bug or a feature request?

In our example, the approved design says that players see only their own hits. That makes two very similar reports lead to different decisions.

![Alex lands an eight-damage hit. In the approved design only Alex sees 8. A proposed team setting would let Sam see it too.](assets/team-visibility.svg)

*Design comparison. Alex and Sam are teammates. Only Alex attacks.*

| What the player reports | What to do next |
| --- | --- |
| “Sam can’t see Alex’s hits.” | That matches the current design. Explain it, then decide whether team visibility would be useful. |
| “Sam sees Alex’s hits after reconnecting, even with the original settings.” | Investigate a possible bug. Compare both screens before and after Sam reconnects. |
| “Could we turn on shared numbers for boss fights?” | Treat this as a feature request. Decide who gets to turn it on and whose hits they can see. |

### When something appears broken

Share the original report and whatever you already have. The mod version, Cleanroom version, relevant settings, logs and steps leading up to the problem are especially useful. You can ask the agent to investigate before requesting another test from the player.

```text
Check this report against the released version. Use the evidence we
already have first. If you need more, tell me exactly what’s missing
and what it would help you decide.
```

The agent may confirm the defect, identify another cause, find that the behavior matches the design or need more information. An unresolved report can stay on file while other work continues. If the problem is confirmed, keep the shortest reliable way to trigger it. That gives the agent a way to check the fix and catch the same problem in a later update.

## Plan the smallest useful update

Suppose you decide that sharing damage numbers would help teammates coordinate. Give the agent both the new behavior and the part you want to preserve.

```text
Let players opt in to seeing teammates’ damage numbers.
Keep the current behavior by default. Before coding, show me which
players would receive the extra information and what needs retesting.
```

The workflow calls this round of work a **Change Cycle**. The agent proposes what to revisit, what can carry forward and which branch to use. Here’s what that could look like.

| Decision | Why it matters |
| --- | --- |
| Keep the existing number style and critical-hit pulse. | Players already recognize them. The request concerns who sees a hit. |
| Define “teammate” and who controls sharing. | A player choosing to see extra numbers is different from another player agreeing to share them. |
| Check defaults, team changes and reconnects. | A player who leaves the team should stop receiving any information reserved for teammates. |
| Test the packaged update on Cleanroom. | The new behavior and the original default both need checking on the build you plan to distribute. |

Ask the agent to show the results for someone outside the team too. A test with two teammates can show that sharing works while missing a leak to spectators.

If all you want is a clearer sentence on the mod page, say so. A [wording-only correction](../workflows/change-cycle.md#public-copy-corrections) can skip a new build when it describes approved behavior and changes nothing inside the JAR. Promising support for a new mod or runtime needs its own review.

## What if a related problem turns up during the update?

The agent checks the impact on players, what the mod already promises and what testing a fix would require. A correction covered by your approval can proceed in the current update. If a small change would support another mod, you can decide whether to add it after seeing the work and retesting involved. If the agent recommends waiting, it should explain why and preserve the evidence. See [Mid-cycle assessment](../stages/7-implementation.md#mid-cycle-assessment).

## Leave a useful record for next time

At the end of the update, review what changed, what was tested and any remaining limitations. The agent records a summary and updates the approved project records. You decide when to publish.

When you return, start with `workspace/documentation/project-status.md` for open work and `workspace/documentation/project-baseline.md` for the agreed behavior. If you keep [private documentation backups](../README.md#documentation-backups), remember that a checkout of the mod’s source alone won’t include those notes.

[Previous · Compatibility and Modpack Awareness](compatibility-and-modpack-awareness.md) · [Next · Managing Multiple Mods](managing-multiple-mods.md)
