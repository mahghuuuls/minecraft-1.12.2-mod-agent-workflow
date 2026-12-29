![Minecraft 1.12.2 Mod Agent Workflow · Built for Cleanroom compatibility](guides/assets/banner.svg)

# Design the mod. Build it with your agent.

This workflow helps you build and maintain mods for the **Minecraft 1.12.2 community**, with a focus on **Cleanroom compatibility**. You decide how each mod should play, which integrations matter and when it’s ready to release.

Your coding agent researches potential conflicts, writes the code, keeps project notes up to date and runs repeatable tests. When a question calls for your judgment, the agent prepares a playtest and explains what to look for.

You can work on several mods in parallel. Each gets its own workspace and test worlds, while your agents can share preferences and verified dependencies.

[Browse all eight guides](guides/README.md) · [Quick start](#quick-start) · [Set up once for several mods](#one-time-setup-for-multiple-mods) · [How Testing Works](guides/how-testing-works.md)

## Quick start

For a guided walkthrough, start with [Your First Mod](guides/your-first-mod.md). [Working With Your Agent](guides/working-with-your-agent.md) shows how to ask for alternatives, challenge a recommendation and give useful playtest feedback.

Start with Git, a mod idea and a coding agent that can read and edit workspace files and run commands. For [independent review](stages/7-implementation.md#independent-review-availability), you’ll also need a separate agent session or a qualified human reviewer.

Give each mod its own folder. From inside that folder, clone the workflow.

```bash
git clone https://github.com/mahghuuuls/minecraft-1.12.2-mod-agent-workflow.git
```

```bash
cd minecraft-1.12.2-mod-agent-workflow
```

> [!IMPORTANT]
> **Your mod’s source can go online before you publish the mod.** By default, the agent makes routine commits in the mod repository and normally pushes at release-ready handoff. To review each operation, add “Ask me before committing or pushing my mod’s source” to your first message.

Open the cloned folder in your agent. For a **new mod**, start with this prompt and add a short description of your idea.

```text
Read AGENTS.md and guide me through Project Setup for a new Minecraft 1.12.2 mod.
```

**Already have an `owner-defaults.md` file?** Attach it or provide its local path and use this prompt instead.

```text
Read AGENTS.md and guide me through Project Setup for a new Minecraft 1.12.2 mod.
I have an owner-defaults.md and I am providing it here.
```

**Already have a mod?** [Maintaining an Existing Mod](guides/maintaining-an-existing-mod.md) covers bringing in an existing repository, returning after a break and deciding whether a player report needs a fix.

<details>
<summary>Starter prompts for existing mods</summary>

**Bringing an existing mod into the workflow**

```text
Read AGENTS.md and guide me through Project Setup. Help me assess and document
my existing Minecraft 1.12.2 mod before we change it.
```

**Returning to a mod that already uses the workflow**

Open its existing workflow folder and tell the agent what you want to change.

```text
Read AGENTS.md, check the project status and help me plan the next change.
```

</details>

The agent checks your environment and asks about your goals. You can explore a new idea before creating the empty GitHub repository for the mod’s source code. The bundled isolated testing tools need Windows x64, Python 3.11 or later, suitable Java versions and local Minecraft files. You can sort those out during setup.

> [!TIP]
> **We highly recommend the [Agent Test Toolkit](https://github.com/mahghuuuls/agent-test-toolkit) for automated in-game testing.** It’s optional for the workflow. The [isolated test setup](guides/how-testing-works.md#before-an-isolated-test) requires permission for Toolkit actions and local test-server EULA acceptance, even for client-only checks. Players don’t need the Toolkit to use your mod.
>
> **Does your mod add structures?** We also highly recommend the [Agent Structure Toolkit](https://github.com/mahghuuuls/agent-structure-toolkit). Your agent uses it to build, check and export them. It's optional too, and players don't need it.

> [!CAUTION]
> Your agent can run commands and change files. Review the access you grant, particularly for downloads, game launches and GitHub operations.

## Built With This Workflow

| [Just Some Bars](guides/showcase/README.md#just-some-bars) | [Hitra](guides/showcase/README.md#hitra) | [Material Enchanting](guides/showcase/README.md#material-enchanting) |
| :---: | :---: | :---: |
| [![In-game HUD editor](guides/showcase/hud-editor.png)](guides/showcase/hud-editor.png) | [![Damage numbers in combat](guides/showcase/hitra.png)](guides/showcase/hitra.png) | [![An emerald price for Power III](guides/showcase/material-enchanting.png)](guides/showcase/material-enchanting.png) |
| Arrange your HUD | Read a hit at a glance | Set your own recipes |

[Explore the full showcase](guides/showcase/README.md) for screenshots, design decisions, downloads and source code, including how Statusworks and Just Some Bars work together.

## One-time setup for multiple mods

Give each mod its own workspace. [Managing Multiple Mods](guides/managing-multiple-mods.md) shows how to run two projects in parallel, reuse common files and coordinate an integration.

[Making the Workflow Yours](guides/making-the-workflow-yours.md) helps you choose when to review progress, which preferences to save and what your agent may do without asking again.

| What you can share | Why it helps |
| --- | --- |
| A local [owner-defaults.md](setup/owner-defaults-template.md) file | Answer recurring questions once, including your preferred license and when you want to review decisions. Give each agent the same file path. |
| A private GitHub repository for documentation | Keep a history of plans, decisions and progress across projects, with a separate folder for each mod. |
| A [dependency cache](tools/dependency-manager/README.md) | Reuse verified public files across projects while keeping mod versions, test worlds and private builds independent. |

### Documentation backups

Your working notes live in `workspace/documentation/`. **Pushing the mod’s code does not back up those notes.** When you return months later, those notes explain why you made key decisions, what you tested and where to pick up.

You can start locally and opt in later. Create or choose one **private** GitHub repository separate from the workflow and mod repositories. Here’s how two projects could share it.

```text
my-mod-docs/
├── firstmod/
│   └── project-status.md
└── secondmod/
    └── project-status.md
```

To get help setting this up, add this to your first message.

```text
Help me create reusable owner defaults and set up one private GitHub
repository for documentation backups across my mods. Show me what
will be uploaded and ask for my approval before enabling backups.
```

With your approval saved, the agent attempts to back up eligible documents at checkpoints and handoffs. Artwork requires separate approval. You keep working from the local files.

**Confirm the first backup.** The [backup tool](procedures/documentation-backup.md#run-a-backup) needs PowerShell 7.4 or later, authenticated GitHub access and Git over SSH. A missing prerequisite can leave a backup pending while development continues. Ask the agent to confirm the first successful push and show you the project’s folder on GitHub.

## Compatibility and modpack awareness

A modpack can help you spot conflicts early. You can designate one as a read-only reference or start without a pack. [Compatibility and Modpack Awareness](guides/compatibility-and-modpack-awareness.md) walks through a conflict between two damage displays.

Suppose you’re replacing the hunger bar. Another mod in your pack already hides hunger. How should the two interact?

| Check | What you learn |
| --- | --- |
| Run the packaged Forge mod on Cleanroom with its required dependencies. | Does the bar appear and update normally? |
| Add the optional food mod in a separate test instance. | Does the bar stay hidden without leaving a gap? |
| Try the result in combat. | Can you still read the rest of the HUD at a glance? |

A Forge development run alone can’t establish Cleanroom compatibility. A focused test covers the versions and interactions you checked. Testing the whole pack takes a separate pass.

The agent checks [relevant releases](procedures/mod-catalog.md) as you plan and test. You can ask for a full catalog audit. A new release won’t silently replace a version you approved.

## From idea to release

**[Explore → Design → Build → Playtest → Release](guides/from-idea-to-release.md)**

You can revisit a decision when playtesting changes your mind. The agent keeps track of affected work, arranges independent review and prepares the release files and mod-page materials. You decide when to publish. By default, the mod page discloses AI assistance and links here.

[How implementation works](references/implementation-guide.md) · [Manual setup](setup/manual-workspace-setup.md) · [Optional agent skills](skills/README.md)

<details>
<summary>Where your work lives and how to update the workflow</summary>

Each mod has its own Git repository under `workspace/project/`. To pick up a project after a break, ask the agent to read `workspace/documentation/project-status.md`.

To update the workflow, run this from the outer checkout.

```bash
git pull --ff-only
```

To let agents do this without asking you, set **Workflow repository updates** to `Automatic` in your [owner defaults](setup/owner-defaults-template.md). An agent checks when it works, so a quiet chat updates when you next write to it.

Project files stay in the ignored `workspace/` directory. To suggest improvements, share relevant entries from `workspace/documentation/workflow-feedback.md` after reviewing them for private information. Maintainers can use [Process Maintenance](workflows/process-maintenance.md).

</details>

<details>
<summary>Acknowledgements</summary>

### Books

The workflow's engineering assumptions were shaped by reading and applying:

- ***Modern Software Engineering***, David Farley. Working in small verifiable increments, treating feedback speed as a design concern, and requiring an empirical basis for believing something works rather than an assumed one.
- ***A Philosophy of Software Design***, John Ousterhout. Complexity as the thing actually being managed, and the resulting bias against speculative abstraction, unnecessary indirection, and structure added for hypothetical future needs.
- ***The Pragmatic Programmer***, Andrew Hunt and David Thomas. Vertical slices as tracer bullets, and keeping every decision in exactly one place instead of duplicating it across documents.

These show up concretely in the vertical-slice planning model, the design-principle questions in the independent review checklist, the validation environment tiers and their evidence labels, and the rule that later artifacts reference stable identifiers instead of copying content.

### Agent Skills

Several ideas were adapted from the agent skills published at [AI Hero](https://www.aihero.dev/):

- **Decision issues**, from `/wayfinder`. A tracked work item can represent a question to settle rather than a deliverable to build.
- **Reported defect confirmation**, from `/triage`. Establishing that a reported bug is real, and where its cause actually lies, before planning a fix.
- **Investigate before asking**, from the interview skills. Reading available code, artifacts, and dependency sources to answer what the agent can answer itself, instead of asking the owner.

The workflow adapts these ideas to its own stages, approvals and evidence checks. The instructions are plain Markdown. The skills under `skills/` are optional.

</details>
