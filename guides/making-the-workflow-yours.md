[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Longer projects](README.md#longer-projects)

# Making the Workflow Yours

**Which questions would you like to answer once, and which should the agent keep asking?**

After a few projects, you may know exactly how you want to test your mods, how much detail you want in an update and when you want to see a playable build. You can save those choices in a local file called `owner-defaults.md`.

You can also make an exception for one mod. Perhaps you trust the agent to finish a group of routine fixes, but want to see every change to a new combat system.

## Start with the questions you keep answering

Ask your agent to draft the file with you. You can leave any choice open until it matters.

```text
Help me create a local owner-defaults.md using the workflow template.
Start with the choices I’ve already made more than once.
Show me the proposed defaults and flag anything that would authorize
an action on future projects. Wait for my approval before saving.
```

For one project, the usual location is `workspace/documentation/owner-defaults.md`. If you’re [managing several mods](managing-multiple-mods.md), keep one file outside the individual checkouts and give each agent its full path. The agent can record that path in the project’s local settings.

Here are three useful starting points from the [preferences template](../setup/owner-defaults-template.md).

| If you often say… | Consider saving… |
| --- | --- |
| “Use the same author name and license as last time.” | Your usual author name and preferred license. |
| “Please give me the short version.” | Lead with the recommendation, explain the tradeoff and put each command in its own copyable block. |
| “Can you prepare the fight so I only have to watch it?” | Prefer an isolated Cleanroom test environment and the Agent Test Toolkit. Decide separately which actions the agent may perform. |

## Choose when to review the work

There are two separate choices. You can ask to review every major stage while giving the agent room to work between playable builds.

**Between stages**, start with **All** on your first mod. You’ll see what each stage produces before moving on. Later, choose **Selected** to pause before specific stages, or **None** to let the agent handle ordinary transitions automatically. The work and required reviews still happen. You still approve workflow closure.

**During implementation**, decide how often you want to check in on the work you’ve authorized. Imagine the agent has four tasks for the damage display. You care most about seeing the pulse and the finished multiplayer behavior.

![Review after each task, after the pulse and multiplayer milestones, or at the end of the group unless a blocker comes up.](assets/review-choices.svg)

*Illustrative plan. Amber markers show planned pauses for your input. A blocker can interrupt any row.*

| Choice | When the agent checks in |
| --- | --- |
| **Each issue** | After each completed task. Useful when you’re still discovering how a feature should feel. |
| **Selected checkpoints** | At milestones you name together, such as the first playable pulse and the multiplayer test. |
| **Blockers only** | When a decision needs you or the approved group ends and more work needs authorization. |

For the example above, you could say:

```text
For this mod, pause before Requirements Definition and Release Presentation.
During implementation, check in after the first playable critical-hit pulse
and after the multiplayer test. Keep these choices local to this project.
```

## Decide what the agent may do for you

**A preference describes what you want. Permission defines what the agent may do.** You can save a permission for future projects when you’re comfortable with its limits.

- **Testing.** We highly recommend the [Agent Test Toolkit](https://github.com/mahghuuuls/agent-test-toolkit). You can allow the agent to launch a disposable Cleanroom client while keeping multiplayer launches subject to a separate decision. Discuss in-game controls, server use and any desktop access explicitly.
- **Dependencies.** A shared cache lets projects reuse verified public files. You can keep downloads off or authorize exact files from approved sources within a defined scope. Decide separately about sharing unpublished builds.
- **Modpacks.** A [read-only reference](compatibility-and-modpack-awareness.md) lets agents investigate interactions and copy relevant inputs for isolated checks. You keep playing in your original instance.
- **Documentation.** With your approval, projects can [back up eligible notes](../README.md#documentation-backups) to separate folders in one private GitHub repository. Artwork and the [defaults file itself](../procedures/shared-owner-defaults.md) have separate backup choices.

If you’re unsure about a permission, ask for a concrete example before saving it.

```text
If I save this choice, what could the agent do on my next project
without asking again? Give me one example it covers and one where
you would still stop and ask.
```

## Control when code goes online

Under the [default Git policy](../guidelines/collaboration-guidelines.md#routine-mod-repository-commits-and-pushes), the agent can make routine commits in the active mod repository and normally pushes at release-ready handoff. A push to a public repository makes the code visible and may trigger automated builds or deployments. You decide when to publish the mod on a distribution platform.

For a project where you want to review every commit and push, say:

```text
Ask me before committing or pushing this mod’s source. Record that choice
for this project only.
```

You can also save that choice for future projects. Merging branches and backing up documentation have separate approvals.

## Adjust how the agent communicates

If a response is hard to follow, you can simply ask the agent to explain it again. If you keep making the same correction, save a chat preference or try an [optional skill](../skills/README.md).

For example, `plain-language` keeps the details and explains them in simpler words. `bottom-line` gives you the problem and the next decision in a few lines. You can ask the agent to install just the one you find helpful.

## Change your mind later

The agent reads your defaults during setup, before planning a new change cycle and when you request a refresh. Editing the file doesn’t silently rewrite decisions already approved for an existing mod.

If you want to change an active project too, name it. If several agents are running, tell each affected agent directly about any permission you’re withdrawing.

```text
Refresh my owner defaults and compare them with this project’s approved
setup. Tell me what differs and which changes need a decision before
our next test.
```

**Start small.** Pick one repeated question you’d like to retire and one decision you always want to keep. That’s enough for a useful first version of your defaults.

[Previous · Managing Multiple Mods](managing-multiple-mods.md) · [Back to the workflow](../README.md)
