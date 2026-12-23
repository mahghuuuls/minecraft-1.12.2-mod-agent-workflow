# Workflow Closure

Initial Development and Change Cycle invoke this final checkpoint after their last applicable stage reaches its final review. Use the existing final workflow approval to close the work.

## Prepare the closure briefing

| Closing work | Outcome to prepare |
| --- | --- |
| Initial Development | Prepare the release-ready baseline draft and handoff. Set the manual publication state to **Ready for Publication**. Present Release Presentation approval and approval of the completed workflow and baseline as separately labeled decisions in the same briefing. |
| Change Cycle with a new release | Prepare the [cycle summary](../workflows/change-cycle.md#cycle-summary), validated release handoff and updated baseline version and release revision. Set the manual publication state to **Ready for Publication**. |
| Copy-only Change Cycle | Prepare the cycle summary with the approved wording or file and its documentation commit. Link the existing handoff and carry forward its release identity, checksum and publication state. |

For [unpublished candidate revisions](../workflows/change-cycle.md#unpublished-release-candidates), use the closure record selected there. An external-only revision can complete without a repository commit when no tracked file changed. Identify the approved files and follow the [publication packet](../stages/8-release-presentation.md#publication-packet) procedure for the revised candidate.

1. Check the invoking workflow's completion criteria against the applicable records above. Name **Workflow Closure** as the current checkpoint in the ledger and refresh the resume snapshot. For a cycle on a separate working branch, offer the merge back to the project default branch under the [Git authorization rules](../guidelines/collaboration-guidelines.md#git-and-external-actions).
2. Complete the [workflow retrospective](../guidelines/process-control.md#workflow-feedback-log) and the [release cleanup routing](cleanup-validation-workspace.md#release-cleanup). Record the cleanup disposition in the current workflow or cycle entry of `project-status.md`, including when the cycle created no disposable files.
3. Mark the workflow **Awaiting Approval** and present the outcome for explicit closure approval. For a release, include the [publication packet](../stages/8-release-presentation.md#publication-packet) in the same briefing. State when cleanup will run and how the owner can defer it. Include a separate proposal only if the cleanup procedure calls for one now. Include the [Workflow Changes offer](../guidelines/process-control.md#optional-post-closure-workflow-changes) when the owner opted in.

## Record the decision and deliver the handoff

After closure approval, record the decision, mark the workflow **Approved** and update `project-state.md`. Carry out any separately authorized merge or push and apply any approved cleanup under its procedure. Update the disposition and deliver the measured cleanup report when applicable. A pending decision, decline or deferral leaves the files in place and allows handoff.

Run the [workspace validator](../scripts/validate-workspace.ps1) against the completed ledger and follow the project's [documentation backup preference](../guidelines/process-control.md#documentation-backup-checkpoints). For a release or a revised unpublished candidate, complete the [publication readiness follow-up](../stages/8-release-presentation.md#publication-packet). For a copy-only correction to a published release, deliver the approved wording or file and documentation commit for the owner's listing edit. Later publication reports follow the invoking workflow.
