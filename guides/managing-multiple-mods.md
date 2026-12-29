[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Longer projects](README.md#longer-projects)

# Managing Multiple Mods

**Can you start a second mod while the first agent is still working?** Yes. Give each mod its own copy of the workflow and open each copy in a separate agent session. You can review a design for one mod while the other agent builds and tests a change.

Imagine you’re maintaining the damage display from [the previous guide](maintaining-an-existing-mod.md). Now you want to build a spell mod. Both target Minecraft 1.12.2 and Cleanroom. You’d like their features to work together, and you want players to be able to install either one on its own.

![Two agents work in separate project folders. Each project has its own code, test world and release. Both can use the same preferences and verified public files.](assets/parallel-projects.svg)

## Start the second project

Leave the first workspace where it is. Create a sibling folder for the spell mod. From inside that new folder, run:

```bash
git clone https://github.com/mahghuuuls/minecraft-1.12.2-mod-agent-workflow.git
```

Open the new checkout in a second agent session. Giving the sessions distinct names makes it easier to tell which project is asking for a decision.

```text
Read AGENTS.md and guide me through Project Setup for a new Minecraft 1.12.2
spell mod. Use my local owner-defaults.md at [path].
I also maintain a damage display mod. I want both mods to work independently.
Flag any design choices that would make one require the other.
```

If you haven’t created a preferences file, leave out that sentence. You can [set up shared preferences and backups](../README.md#one-time-setup-for-multiple-mods) later.

## Choose what to share

| Share when useful | Keep separate |
| --- | --- |
| One local `owner-defaults.md` for recurring choices | Each project’s approved settings and exceptions |
| One private GitHub repository for optional documentation backups | A folder per mod, with each project’s working notes in its own workspace |
| A shared cache of verified public dependencies | The exact versions selected for each project |
| A read-only reference pack for compatibility research | Test installations, worlds, configuration changes and logs |
| Your preferred way of working | Each mod’s source repository, issues, build and release decisions |

**Sharing a file is different from choosing a version.** Suppose the spell mod needs a newer library. Its agent can propose that update while the damage display keeps its approved version. If both projects later choose the same file, the [dependency manager](../tools/dependency-manager/README.md) can reuse a verified copy.

Each workflow checkout also updates independently. When you return to an older project, ask its agent to check for workflow updates and explain any differences that affect the approved setup.

## A typical afternoon with two agents

| While you… | Damage display agent | Spell mod agent |
| --- | --- | --- |
| Decide how a spell should look | Runs automated checks on damage labels | Compares two visual approaches |
| Review a proposed integration | Checks how the display identifies an attacker | Checks what information a spell hit provides |
| Watch a short combat test | Runs the approved Cleanroom test scene | Continues work that doesn’t need another game window |

The agents share your machine. The workflow has no central scheduler. If two projects both need Minecraft, you can stagger those sessions while other work continues.

```text
Another project is running a multiplayer test. Continue with checks that
don’t need Minecraft. Before launching, check available resources.
For the development server, verify this project’s assigned port is free
and doesn’t conflict with another project. Ask me before changing it.
```

A speed test is different, because other work changes its numbers. An agent that measures asks for a [quiet time](../tools/quiet-time/README.md). New builds, games and other heavy work of your other projects then wait, and they start by themselves when the test is over. This works in every project whose workflow is up to date and that starts its builds and games with the workflow's own tools. Your own games are not included, so the agent may still ask you for a quiet moment.

A shared cache saves repeat downloads, but each test installation still takes disk space. If a cache operation reports that another writer is busy, let it finish before retrying. At cleanup, ask each agent which temporary installations can go and which files it needs to repeat a test.

## When the mods need to work together

Suppose a fireball hits a target. The spell mod deals damage, but the caster sees no number. Which project should change?

First, the agents can investigate their own sides of the problem. Does the spell identify its caster? Does the damage display recognize indirect attacks? If neither answer settles the question, a short [cross-project consultation](../procedures/cross-project-agent-consultation.md) can help.

```text
I authorize the damage display and spell mod agents to discuss one question:
how should a fireball hit identify its caster so the right player sees
the damage number? Compare the existing behavior first. Bring me a
recommendation before either project changes its design.
```

You can relay a written question and answer yourself. With [Agent Relay](https://github.com/mahghuuuls/agent-relay), you can paste an invitation into the other active chat and let the agents exchange replies directly. If the tool is missing, the agent needs separate permission to [download and install it](../procedures/cross-project-agent-consultation.md#check-and-install-agent-relay).

Each agent stays responsible for its own repository. You decide whether to adopt the proposal in each project.

### What if the other mod isn’t released yet?

Unpublished builds stay local by default. If the damage display agent needs a preview of the spell mod, you can authorize [one exact private build](../tools/dependency-manager/README.md#named-private-builds) for that project and test. A conversation between agents doesn’t grant access to a build. A replacement build needs its own approval.

## Decide what can ship independently

For the fireball example, ask the agents to check three setups on Cleanroom.

- **Damage display alone.** Ordinary attacks still show numbers with the spell mod absent.
- **Spell mod alone.** The fireball still deals damage with the display absent.
- **Both together.** The caster sees one number per hit. A nearby player sees only what the approved visibility settings allow.

If the first two pass and the third fails, you have a decision to make. If spell support was optional for this release, you could postpone it and describe the limitation. If you promised the integration, resolve the gap or explicitly revise that promise before publishing.

**A useful question for each agent at handoff:**

```text
What can this project release independently, what still depends on the
other project, and which exact builds did you test together?
```

[Previous · Maintaining an Existing Mod](maintaining-an-existing-mod.md) · [Next · Making the Workflow Yours](making-the-workflow-yours.md)
