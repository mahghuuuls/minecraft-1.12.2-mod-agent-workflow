# Agent Structure Toolkit Integration

This file is the authoritative source for selecting and using the optional Agent Structure Toolkit (AST) when a mod creates or changes structures. It also owns the [building lessons](#building-lessons) that the mods made with this workflow add to.

AST is a separate Minecraft 1.12.2 Forge mod for a test world. The agent writes a structure as a text file; AST builds it, reports blocked ways, dark places and loose parts, draws pictures of it, and exports a vanilla structure file (`.nbt`). Its repository is `https://github.com/mahghuuuls/agent-structure-toolkit`, and its current release is `1.0.0` (tag `v1.0.0`). It runs on standard Forge and on Cleanroom.

AST's own `AGENTS.md` owns its installation, commands, file format and building tips. Read the copy at the tag of the pinned version, `https://github.com/mahghuuuls/agent-structure-toolkit/blob/v1.0.0/AGENTS.md` for `1.0.0`, before the first blueprint. This file decides when to use AST, where its files belong and what evidence the workflow needs. It does not repeat the commands.

## When To Use It

**AST is highly recommended whenever the mod creates or materially changes a structure:** a building, ruin, dungeon, ship, tree or decoration that the mod places from a template or that generates in the world. It is optional. Recommend it at the first stage where structure work is known, and before the first structure is built:

- in Project Setup, when the initial request already names structures;
- in Concept and Scope or a Change Cycle, when structures enter the scope there;
- in the Implementation Plan, when an issue turns out to need one.

Do not raise it for a mod without structures. Do not force it when the owner declines, when the owner builds the structures by hand, when an existing template file is used unchanged, or when code generates the whole shape at run time, such as a cave. A small AST build can still help to try the parts of such a generator.

Resolve one preference: **Prefer**, **Ask each project** or **Do not use**. Read it from the [local owner defaults](process-control.md#local-owner-defaults) and save it there when the owner wants to reuse the answer. When no preference is saved, recommend AST and ask once. The answer covers this development tool only, not a dependency of the shipped mod.

Record in the project setup artifact, or in an amendment to it when structure work appears later:

- the decision and its source;
- the pinned version, file name, SHA-256 and source URL, or when they must be resolved;
- the runtimes that receive it;
- the folder of the editable structure sources;
- the companions in use;
- the location of the feedback file.

## Companions

| Mod | Use | Without it |
| --- | --- | --- |
| [Agent Test Toolkit](https://github.com/mahghuuuls/agent-test-toolkit) | Screenshots of the real game. Highly recommended. Follow the [Agent Diagnostics Toolkit guideline](agent-diagnostics-toolkit.md) | AST still draws its own pictures, but nobody has seen light, textures and block shapes. Record that as a limitation |
| [Structure Abstractions](https://github.com/mahghuuuls/structure-abstractions) | A library that places the exported file in new land and fits it to the ground | The mod places the `.nbt` with its own code |

Structure Abstractions is different from the two toolkits: a mod that uses it needs it as a normal dependency. That is a Feasibility Research and Architecture decision for the owner, not a tooling choice.

## Acquisition And Boundary

Use the released JAR from the [releases page](https://github.com/mahghuuuls/agent-structure-toolkit/releases) or a verified distribution file. Record its source, version, file name and SHA-256, and keep the version for the project until the owner asks for another one. An isolated profile receives it as a [project input](../procedures/isolated-cleanroom-validation.md#preparation) like any other mod.

AST is development-runtime only:

- Install it only in a disposable test world or test server, never in a world somebody plays in.
- Do not add it to the compile classpath, bundle it, declare it as a dependency or name it as a requirement for players.
- The exported files contain no reference to AST. The finished mod must work without it.

Before a first server start, follow the [Local Test Server EULA](project-defaults.md#local-test-server-eula).

## Files

Point AST's `projectFolder` at a folder inside the mod repository that is not packaged, by default `structures/`.

- **Commit** `blueprints/`, `components/` and `overrides/`. They are the editable sources, and a later agent needs them to change a structure.
- **Ignore** `output/` and `exports/`. AST makes both again.
- **Copy** the finished `.nbt` from `exports/` to `src/main/resources/assets/<modid>/structures/`. The resource copy is a product: change the blueprint and export again, never the copy.
- **Write `placement`** in the blueprint in every case: at least `groundLevel`, and a marker for each loot or mob place. It records where the structure stands and what the code must fill. Copy the settings file `.sa.json` only when the mod uses Structure Abstractions.

A structure that the owner wants to see before Project Initialization is a draft. Keep its AST folder at `workspace/structure-drafts/`, and move it into the mod repository at Project Initialization. A draft does not approve a requirement or replace a stage.

## Working On A Structure

1. Before the blueprint, write down what the structure is for: its size, the ways a player must be able to walk, the rooms, the places for loot or mobs, and the ground it stands on. The place for this is the issue, or the setup record for a draft. The ways become the routes that AST checks. Leave a loot chest empty and mark it; its content is a Requirements decision of the owner.
2. Follow the loop in AST's `AGENTS.md`, and read the [building lessons](#building-lessons) below first.
3. Read the pictures yourself after each material change. A result of `passed` says that the named checks passed. It does not say that the structure is good, and `not_sure` never counts as a pass.
4. Let a second agent look at the pictures without the builder's explanation when the structure has more than about 30 blocks on one side, or when players are meant to come to the mod for it. Follow [Required Read-Only Review Agents](collaboration-guidelines.md#required-read-only-review-agents) for the separate context.
5. Show the owner the pictures before the structure is accepted. Whether it looks right is the owner's judgment, unless the owner has given it to the agent.

## Evidence

The issue that delivers a structure records:

- the blueprint path, the AST version and the SHA-256 of the exported file;
- the results of `inspect`, `shake`, `export` and `turn`, with each warning and each `not_sure` answered;
- the pictures that were read, and what was seen in them.

Before release, verify the packaged mod in a runtime **without AST**, in newly generated land:

- The structure appears where the mod says, on ground that fits it.
- Its blocks are complete in more than one rotation, and its entrance can be reached.
- Its loot, mobs or other code-driven parts work.
- The mod JAR contains the structure files and no AST class or relation.

## Building Lessons

This list grows with each mod. It holds what a finished mod taught about planning, building, placing and testing structures. AST's own `AGENTS.md` already has the tips from its twelve practice builds, so they are not repeated here.

**During a mod project**, do not edit this file. Record a possible lesson under **Building Lessons** in the project's [feedback file](#feedback) when it happens: what was built, what went wrong or worked well, how it was found, and the evidence.

**At the end of the workflow or cycle**, the [Test Tooling Retrospective](process-control.md#test-tooling-retrospective) reviews those entries. Tell the owner which ones deserve a place here. When there was structure work and nothing new was learned, say so in one line.

**In Process Maintenance mode**, with the owner's selection, add the lesson to the table and mark the project entry **Applied**. A lesson belongs here when it:

- comes from something observed in a real mod, not from a guess;
- would help a different mod, not only the one it comes from;
- is not in this table or in AST's `AGENTS.md` already.

Keep each lesson to one or two sentences that say what to do. Merge it with a similar one, correct one that a later mod disproves, and remove one that a new AST version makes unnecessary. A lesson about how AST itself works goes to the AST project as [feedback](#feedback) instead.

| Lesson | Learned from |
| --- | --- |
| Export and turn a structure early, before its details are finished. The game itself turns some blocks wrong when it mirrors a structure, an anvil for example, and that can change which blocks you choose. | AST practice build, workshop |
| Look at walls made of stairs and slabs from both sides, at the height of a player. Gaps beside such blocks let people look through. Read `gapsInWalls` in the `inspect` facts, and look at the pictures as well: a build passed its checks with such gaps in it. | AST practice builds, cottage and boat house |
| For a structure on uneven land, plan one or two layers of foundation below the grass from the start, and set `groundLevel`. Adding them later moves every y in the blueprint. | Workflow test build, watch post (flat land only) |

## Feedback

When AST is selected, create:

```text
workspace/documentation/agent-structure-toolkit-feedback.md
```

from `setup/agent-structure-toolkit-feedback-template.md`. Do not create it for a mod without structure work.

It has two parts. **Tool Feedback** is for AST itself: a defect, a missing check, a report an agent can misread, or a wrong or unclear passage in its `AGENTS.md`. **Building Lessons** are for the list above. A missed recommendation or a confusing passage in this workflow goes to `workspace/documentation/workflow-feedback.md`.

Record also when AST was skipped for structure work, and why. The statuses are in the template. Collecting feedback does not authorize a change to the AST repository, an external issue or a message to its agent. Those need the owner's separate authorization.
