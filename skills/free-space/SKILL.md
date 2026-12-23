---
name: free-space
description: Free as much disk space as possible in one mod project. Archives old test games and staging folders with each distinct file kept once, removes the folders and rebuildable output, and reports the space saved. Use only when the owner invokes it by name or asks to free as much space as possible.
license: MIT
---

# Free Space

The owner's invocation authorizes **Owner-requested space recovery** in `procedures/cleanup-validation-workspace.md` for this project. It also stands in for the list approval of that section, so do not come back with a list. An agent that starts this skill without the owner has no such authorization and stops after the plan.

Find the outer checkout containing `procedures/` and `workspace/`, then read that section and `tools/space-saver/README.md`. If the checkout lacks them, run the Workflow Repository Update Check in `guidelines/process-control.md` first.

1. Measure the project first. Name what the work in progress or another project still uses, and keep only that.
2. Run the plan, inspect each folder it keeps, and add other old test copies and superseded evidence packs. Search the related projects' records for these folders and read the result. Only then run apply.
3. Compress the large text evidence that stays.
4. Verify the archives and the workspace, then record the result.

Report the project size before and after, the percentage saved, what was kept and why, and that archived folders can be restored. Say plainly if the project was already small.

Other projects, shared caches, the owner's modpacks and private staging outside the checkout are not part of this. No commit, push or upload is authorized by this skill.
