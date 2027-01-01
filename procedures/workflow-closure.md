# Workflow Closure

Initial Development and Change Cycle invoke this final checkpoint after their last applicable stage reaches its final review. Use the existing final workflow approval to close the work.

## Prepare the closure briefing

Route new findings before closure through [Handling Discoveries](../stages/7-implementation.md#handling-discoveries). Recheck affected decisions before delivering the handoff.

| Closing work | Outcome to prepare |
| --- | --- |
| Initial Development | Prepare the proposed baseline and release handoff for review. |
| Change Cycle with a new release | Prepare the [cycle summary](../workflows/change-cycle.md#cycle-summary), validated release handoff and proposed baseline version and release revision. |
| Copy-only Change Cycle | Prepare the cycle summary with the approved wording or file and its documentation commit. Link the existing handoff and carry forward its release identity, checksum and publication state. |

For [unpublished candidate revisions](../workflows/change-cycle.md#unpublished-release-candidates), use the closure record selected there. An external-only revision can complete without a repository commit when no tracked file changed. Identify the approved files and follow the [publication packet](../stages/8-release-presentation.md#publication-packet) procedure for the revised candidate.

1. Check the invoking workflow's completion criteria against the applicable records above. Name **Workflow Closure** as the current checkpoint in the ledger and refresh the resume snapshot. For a cycle on a separate working branch, offer the merge back to the project default branch under the [Git authorization rules](../guidelines/collaboration-guidelines.md#git-and-external-actions).
2. Complete the [workflow retrospective](../guidelines/process-control.md#workflow-feedback-log) and the [release cleanup routing](cleanup-validation-workspace.md#release-cleanup). Record the cleanup disposition in the current workflow or cycle entry of `project-status.md`, including when the cycle created no disposable files. Reconcile earlier checkpoint results. Run final selective cleanup for no-release closure or confirmed submission and otherwise defer final cleanup.
3. Mark the workflow **Awaiting Approval** and present the outcome for explicit closure approval. For releases and revised unpublished candidates, use the [Final Release Review](../stages/8-release-presentation.md#process), open it with the [upload notice](../stages/8-release-presentation.md#upload-notice), and record publication as pending until [publication readiness](../stages/8-release-presentation.md#publication-readiness) passes. State when cleanup will run and how the owner can defer it. Include a separate proposal only if the cleanup procedure calls for one now.

## Record the decision and deliver the handoff

Once all applicable approvals for presentation and closure are recorded, mark the workflow **Approved**, update the baseline and refresh `project-state.md`. Carry out separately authorized repository actions, including any merge, tag or push. Apply cleanup only under its procedure and report measured results when applicable. A pending cleanup decision, decline or deferral leaves files in place and allows handoff.

For a release or revised unpublished candidate, follow [publication readiness](../stages/8-release-presentation.md#publication-readiness). For a copy-only correction to a published release, deliver the approved wording or file and documentation commit for the owner's listing edit. Later publication reports follow the invoking workflow and the [public relations check](../stages/8-release-presentation.md#public-relations-check).

Run the [workspace validator](../scripts/validate-workspace.ps1) against the completed ledger and follow the project's [documentation backup preference](../guidelines/process-control.md#documentation-backup-checkpoints). Follow [Optional Post-Closure Workflow Changes](../guidelines/process-control.md#optional-post-closure-workflow-changes) separately after handoff.
