---
name: free-space
description: Recover disk space in one mod project only on an explicit maximum recovery request. Archive old test folders, remove rebuildable output and verify recovery.
license: MIT
---

# Free Space

Follow **Maximum recoverable cleanup** in `procedures/cleanup-validation-workspace.md`. Check **Release cleanup** there for authorization, prior disposition and owner exceptions before applying anything. Invoking the skill autonomously grants no extra permission.

Find the outer checkout containing `procedures/` and `workspace/`, then read that section and `tools/space-saver/README.md`. If the checkout lacks them, run the Workflow Repository Update Check in `guidelines/process-control.md` first.

1. Measure the project first. Name what the work in progress or another project still uses, and keep only that.
2. Run the plan, inspect each folder it keeps, and consider other old test copies only after the retention and evidence supersession checks. Search the related projects' records for these folders and read the result. Only then run apply.
3. Compress the large text evidence that stays.
4. Verify the archives and the workspace, then record the result.

Report the project size before and after, the percentage saved, what was kept and why, and that archived folders can be restored. Say plainly if the project was already small.

Other projects, shared caches, the owner's modpacks and private staging outside the checkout are not part of this. No commit, push or upload is authorized by this skill.
