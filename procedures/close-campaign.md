# Close Campaign

## Purpose

Close an owner-assisted validation campaign so that the evidence pack holds every file the cards used, the results file matches the session map, every included issue is Done on a reviewed record, and the borrowed runtime is back at its baseline.

This is a callable procedure, not a reusable stage. It creates no new checkpoint and approves nothing. `stages/7-implementation.md` owns campaign-closing readiness and refers to the collaboration guideline for Git policy; this file owns the order of the closing work.

## When To Use

Use this procedure once the last card of a campaign has a result, passed or not, and `stages/7-implementation.md` says the campaign may close. Use it also when a campaign is abandoned: the pack then records what ran and what did not.

## Required Inputs

- The campaign's session map and the running notes kept per card (`staging/results-notes.md`)
- The campaign's staging folder with the launch logs, configuration copies, bundle files, and owner screenshots
- The included issues, each with its Manual Observability contract and acceptance criteria
- The campaign's pack specification, or the plan's description of what the pack retains
- The applicable routine Git policy and any explicit owner restrictions, when a completion commit is needed

## Boundaries

- Do not write a result line for a card from memory or from the owner's `Done` alone; every line comes from the running notes and the logs.
- Follow Stage 7 completion/readiness gates and the routine Git policy in `guidelines/collaboration-guidelines.md`; this procedure changes neither. Publication retains its separate owner boundary.
- Do not restore the runtime before the follow-up review has finished; a criterion the review finds unreached needs the prepared instance.
- When the shared test instance is needed by another project before the review has finished, ask the owner instead of resetting it to give it back. Reset it early only on the owner's word: finish steps 1 and 2 first, so the staged logs and the pack specification exist, keep the snapshot and the lock note in the staging folder, and record the early reset as a deviation in the results file. An extra card the review then asks for prepares the instance again from that lock note, after the owner says the instance is free.
- Run no Gradle test task in the mod repository until the campaign's JUnit results are staged (step 1): a test run replaces `build/test-results` (Running Builds And Tests in `guidelines/coding-standards.md`). Say this in the brief of any agent sent to work in the mod repository while the campaign is open, such as for a documentation pass.
- Do not rewrite an existing pack. A correction after capture creates a new pack and marks the old one superseded.

## Procedure

Each step feeds the next, and a step done out of order is the usual source of a wrong path, a stale count, or a pack captured from the wrong tree.

1. Save every runtime output the cards used (current and rotated logs, the configuration file as the game rewrote it, bundle files, owner screenshots, the copies of files the game removes that were taken during the cards under Evidence Handoff in `guidelines/manual-validation.md`, and the JUnit results of the campaign's build, staged at its build card under Evidence Packs in `stages/7-implementation.md`) into the campaign staging folder before any launch, edit, or rename can change it. Use absolute paths and confirm each copy exists with a fresh listing. A bundle or configuration file changed and reloaded during the session keeps a staged copy of each version that ran, and step 8 declares those runs in `runtimeSources`. Client logs copied around dedicated-server starts (`guidelines/manual-validation.md`, Before The Session) belong here too.
2. Write the pack specification now, before the results file, naming every launch's staged log by its full path, next to the other retained files. The capture refuses a path that does not exist, so a staging copy that failed is found here, while the instance is still prepared and the rotated log can still be recovered, instead of after the reset. When the evidence stays in isolated runtime folders instead of being staged, list those folders in the specification's `runtimeInstallations` (`tools/evidence-pack/README.md`), which captures each one's `runtime.json` and whole `evidence/` folder, as `retire` needs; take the names from the session map's cards and the runs the notes record, not from a folder-name pattern: owner sessions, extra cards and reruns are often named differently, and a pattern leaves them out without an error.
3. Write the campaign results file once, after the last launch, from the running notes kept per card during the session (`staging/results-notes.md`: the log lines, times, and owner words of each card as they happen) and from the records, with the deviations, the per-card lines, the errors read from the logs, and the automated checks after any correction. Every card of the session map gets a line, including a card that was deferred or not run, with its reason; `scripts/validate-workspace.ps1` reports a map card with no results line. Do not write the results file in pieces between launches and submit each piece to review: each piece costs a review pass, and the pieces disagree with each other by the end.
4. Before the first follow-up review, check the results file against the criterion table yourself: every row that says met names the observed record that reaches the criterion's own words; every label matches how the fact was established; every part not reached has an extra card or an owner decision in the ledger. Each gap found here costs one fewer review round. Check that every map revision made between launches is in the results file with the mechanical check and the review that covered it before its launch (`guidelines/manual-validation.md`, Failure And Revision); a revision that changed a judged result without that review, or a re-pin with neither, goes to the follow-up review as its own item. Apply corrections the cards produced, rerun the automated checks, and submit the corrections and the results file to the follow-up review through `procedures/independent-review-brief.md`; take its findings before anything is committed. When a correction needs another launch, review it as an uncommitted diff, commit it, and only then relaunch (`stages/7-implementation.md`, When a card fails); the final follow-up review then covers only what changed after that review. A criterion the review finds unreached is closed by one extra card in the same campaign, run while the instance is still prepared, or by a limitation the owner accepts and the issue records. Write and run all the extra cards one review asks for as one batch, record them in the results file together, and send them to one focused verification, so each round answers a whole review. It is never closed by a result line that says "met". Keep the instance prepared until this step is done; restoring it earlier means preparing it twice, and happens only on the owner's word (Boundaries).
5. Only after step 4 is done, meaning its follow-up review and every extra card that review asked for have their results, or earlier on the owner's word (Boundaries): remove from the development `run` folder every jar and script the campaign borrowed from another instance or added for a card, and restore the development configuration file, so the tree the pack describes is the tree a later session starts from. Keep the staged copies; they are the evidence.
6. Make the reviewed completion commit under the applicable Git policy, and confirm `git status --porcelain` is empty.
7. Build from that clean tree when the pack retains the jar or the test results, using the launch path recorded in Project Setup (see Running Builds And Tests in `guidelines/coding-standards.md`); ask the owner only when Project Setup recorded that the agent cannot build.
8. Complete the pack specification with the built files and every runtime source declared honestly (the JUnit group of the campaign's build names the copy staged in step 1, not `build/test-results`; the step 7 build's results are a group of their own when the pack retains them). Reconcile the results with every installation, extra card and owner session since step 2 under [Retiring completed runtimes](cleanup-validation-workspace.md#retiring-completed-runtimes). Capture the pack with `tools/evidence-pack/evidence-pack.cmd capture` or the underlying PowerShell entry point under [campaign measurements](../tools/cleanroom-runtime/README.md#campaign-measurements). Run `verify` on the manifest and check which installations are eligible for [batch retirement](../tools/cleanroom-runtime/README.md#retire-a-batch). Include measured growth, minimum free space, timings and any gaps in the results.
9. Record in each included issue: the in-game verification lines, the follow-up review, the completion commit, and the pack path with its manifest hash; move the issue to **Done**.
10. Update `project-status.md` (commit list, next action, next approval, current issue line) and `project-state.md`.
11. Run `scripts/validate-workspace.ps1`; it checks that every Done issue's pack exists and that its manifest still matches its recorded hash, and that every card of a session map with a `Results file:` line has a line in that file. Read its last line: when it says no session map was checked, the map lacks the line (`guidelines/manual-validation.md`), and the card check did not run.
12. Reset the test instance under [Test Instance](../guidelines/project-defaults.md#test-instance) and [Shared Machine](../guidelines/project-defaults.md#shared-machine), with `tools/instance-reset` (`plan`, read the plan against the lock note, then `apply`), which writes the reset check. Write the verified reset check into the staging folder and record what stays. Keep the reset last for the reason given in step 4.

## Completion

The campaign is closed when:

- Every card of the session map has a result line with its evidence, or a recorded reason it did not run.
- The follow-up review's findings are addressed or declined on the record.
- The pack exists, `verify` passed, and each included issue names the pack path and manifest hash.
- Every included issue is **Done**, or the issue records the limitation the owner accepted.
- The ledgers are updated and `scripts/validate-workspace.ps1` passes.
- The test instance matches its baseline and holds no lock note from this project.
