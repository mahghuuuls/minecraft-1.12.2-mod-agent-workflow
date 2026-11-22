---
name: refresh-workflow
description: Bring a running mod project up to date with the latest published workflow and, when one is released, the latest Agent Test Toolkit, then report what changed for this project. Use when the owner says the workflow was updated, asks an agent to update the workflow or switch to the newest Toolkit, or invokes it after a workflow release.
license: MIT
---

# Refresh Workflow

The owner pushed a workflow update from another project, or a new Agent Test Toolkit was released, and wants this project to continue on it. Invoking this skill is the owner's request for both: the workflow check and, when one exists, the move to the latest released Toolkit.

## Read first, every time

Find the workflow root by walking up from the working directory to the folder holding `guidelines/` and `workspace/`. Read, as they are on disk now:

1. `guidelines/process-control.md`, section **Workflow Repository Update Check**, including **On request during a workflow**.
2. `guidelines/agent-diagnostics-toolkit.md`, section **Changing The Pinned Version**.

They are the procedure. This skill only makes sure both run, in this order, when the owner asks.

## Then do it

1. Run the update check. Fast-forward when the check allows it; otherwise report why not and stop at the report.
2. Re-read what the update changed before acting on it, including `AGENTS.md`, the files for the current stage and the Toolkit guide.
3. Check for a newer released Toolkit than the project's pin. If there is one, follow Changing The Pinned Version. If not, say the pin is current.
4. Finish with a short report: the workflow revision before and after, the rules that changed for this project, the Toolkit version before and after, what was updated, and anything that waits for the owner.

## Boundaries

- This skill adds no rule. Where it and the two sections disagree, the sections are correct.
- It authorizes no process edit. Changing workflow files is Process Maintenance mode.
- It asks first where those sections say to: an active validation campaign, a change to the shared test instance, a change to approved work.
- It does not commit, push, merge or publish the mod repository.
