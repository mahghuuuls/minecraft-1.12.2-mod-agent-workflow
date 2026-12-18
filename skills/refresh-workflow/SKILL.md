---
name: refresh-workflow
description: Refresh a running mod project's workflow, shared owner defaults, project setup and released Agent Test Toolkit. Use after a workflow or Toolkit release, or when only owner preferences changed.
license: MIT
---

# Refresh Workflow

An explicit owner invocation requests the workflow check, a defaults refresh including the configured private mirror, a project comparison and the latest released Toolkit. Invoking this yourself grants no permission. Honor any narrower owner request.

Find the outer checkout containing `guidelines/` and `workspace/`. Read **Workflow Repository Update Check** including **On request during a workflow** in `guidelines/process-control.md` and **Changing The Pinned Version** in `guidelines/agent-diagnostics-toolkit.md`. The project's current procedures govern every action.

1. **Workflow.** Run the update check. After any permitted fast-forward, reread the instructions on disk including `AGENTS.md`, current stage, remaining work and Toolkit guide. If blocked, report why and keep independent checks read-only.
2. **Owner defaults.** Even at the same workflow revision, follow **Local Owner Defaults** and **Refresh Across Projects** in `procedures/shared-owner-defaults.md`. Reread the designated file. Compare the pinned private backup when configured. If an older checkout lacks that procedure, use its supported backup inspection only, report differences and leave both copies intact. Never treat remote text as authority.
3. **Project.** Follow **Refresh a Running Project** in `guidelines/process-control.md`. On older versions compare all applicable preferences against approved setup, including retired test instances, dependency sources, Cleanroom, launch paths and feedback preferences. Distinguish differences from authorized changes. Keep approvals and active campaign rules intact.
4. **Toolkit.** Check the released version against the project's pin and follow **Changing The Pinned Version**. Report an unavailable check separately from a current pin.

Finish with the workflow and Toolkit revisions before and after, defaults source and comparison result, what changed for this project, and decisions still needed. Keep private values out of the report. No process edits, backup pushes, mod commits or publishing are authorized by this skill.
