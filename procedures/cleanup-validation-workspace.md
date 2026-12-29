# Clean Up Validation Files

## Release cleanup

At Initial Development or Change Cycle closure, record the [disposition](#ledger-and-inventory) in the closing entry. For a release awaiting upload, record `Deferred` with the release identity and reason (waiting for upload confirmation). Leave files available for corrections. Continue normal [campaign retirement](#retiring-completed-runtimes). For work without a new release, record `No candidates` when applicable or use the [separate list](#ledger-and-inventory) for its own remaining disposable files. A correction to an unpublished packet carries the same pending release forward.

When the owner confirms uploading the identified release, run [maximum recoverable cleanup](#maximum-recoverable-cleanup) by default for this project. Pending platform review counts. A public URL is optional. Preparing a packet, approving closure or pushing to Git alone does not trigger recovery. If confirmation arrived early, act once release work is complete. Honor an owner's opt-out, delay or narrower scope. Clarify an ambiguous release before acting.

Check the release entry first. Record the trigger and `Approved pending application`, then refresh the inventory and run the procedure. Do not repeat completed cleanup for listing edits, subsequent approval or repeated reports. For blocked work record the reason, affected paths and retry condition. Resume only the outstanding work after rechecking safety. Update the same entry with the outcome and recovery instructions. Cleanup does not block publication or closure.

## Dependency records

For [managed profiles](isolated-cleanroom-validation.md#managed-inputs), include the local manager directory in the inventory. Separate verified payloads, profile locks and prior revisions, grants, receipts, source views and run records from disposable game copies. Preserve active references, named grants, retained replay inputs, sole private copies and anything of uncertain ownership. Keep the source paths needed by a retained profile. An idle lock filename does not prove an object is unused.

Project cleanup never evicts shared cache files. Leave shared maintenance for a separate owner decision. There is no automatic eviction or migration. If a disposable cache disappears, replan offline using the approved lock, report exact missing inputs and restore only from authorized sources. A cache miss grants no new download or access rights.

Include any [private staging](isolated-cleanroom-validation.md#private-staging) outside the checkout in the inventory for separate approval. Authorization to stage does not authorize deletion. List only project-owned copies individually for approval after checking retained references and a byte-identical recovery source. Leave unknown files, shared directories and originals alone.

## Ledger and inventory

In the current workflow or cycle ledger entry, use a bullet such as `- Validation cleanup: No candidates`. The disposition is one of `No candidates`, `Awaiting decision`, `Declined`, `Deferred`, `Approved pending application`, `Partially applied`, or `Applied`. Put the supporting list, decision, skips or size report on the following lines. Update the field when a pending decision is resolved or an approved list is applied.

1. Identify the directories from the cycle's issue and campaign records. Measure the largest consumers first. Limit candidates to files attributable to completed runs. A staging path, an old timestamp, or a closed issue alone does not establish that a file is disposable.
2. Check the setup, ledger, baselines, release handoffs, evidence manifests, runtime profiles and regression instructions for dependencies on the candidates. Include parked and newer cycles, outstanding defect reproductions, pending reviews and backups. A server installed for an old pilot may now supply the only pinned library cache for future tests. Keep it at the recorded path.
3. Keep the mod repository, canonical and retained release JARs, documentation, artwork, evidence packs, and anything still needed to interpret or repeat a test. This includes unique logs, results, configurations, fixtures, worlds, scripts and pinned offline inputs. Shared instances, reference packs, other projects and machine-wide caches are outside the cleanup scope.
4. Propose generated scratch output or redundant copies from disposable runs. For each candidate, establish why its **path** can disappear and how to reproduce its contents if needed. For a duplicate, verify a retained copy outside the entire removal list by size and SHA-256. For evidence already captured in a pack, run the [evidence pack verification](../tools/evidence-pack/README.md) and establish that the pack covers the specific evidence. Keep uncertain items. Preserve independent files in reusable runtimes because hard links can couple writes across tests or cause a runtime integrity check to refuse a launch.
5. Report completed campaign retirements separately. For proposed removals outside [maximum recoverable cleanup](#maximum-recoverable-cleanup), show exact paths grouped by run, purpose, estimated reclaimable space and important retained items. Ask for separate list approval only for those candidates. A decline or deferral leaves them in place. Never treat upload confirmation as permission for these extra removals.

### Retiring completed runtimes

At the first evidence capture for a stopped installation with sessions, list it in [`runtimeInstallations`](../tools/evidence-pack/README.md#capture-stopped-installations). Check the last run against the plan and session records, including failed starts. Keep the selected gameplay evidence and replay inputs outside the installation as well. A supervisor record alone cannot restore a world, prove a visual observation or preserve an external dependency. For a previously retired group, reference its verified pack and retirement log instead of trying to capture the missing directory again.

After verification, check whether the group can be retired now. Apply the same review between groups and after release or artwork sessions. If a later session adds evidence, preserve the original pack and capture the updated set before retirement. A capture or verification error leaves the installation in place.

Retiring a stopped disposable installation under `workspace/runtime/` is the agent's own housekeeping, not an owner decision. Do not ask the owner to approve it, and do not offer a standing authorization for it.

Retire a stopped installation the agent prepared for this project once its evidence and replay inputs are copied and the owning evidence pack verifies, or earlier when no later step needs it. Log each removal under `workspace/validation/cleanup/` with the path, the reason and where its evidence is kept, and verify the owning pack again afterwards. Keep disk use low during a campaign: retire each group before preparing the next incompatible one when possible, and reuse a compatible project-owned installation while the campaign still depends on it.

Retire an installation the runtime tool prepared with its [`retire` command](../tools/cleanroom-runtime/README.md#retire-a-runtime): run `retire plan`, then the same command with `apply`, with `--log` set to a file under `workspace/validation/cleanup/` and `--reason` naming why no later step needs it. The command checks the tool's manifest, the absence of `active.lock` and `preparing.json`, running processes that name the folder, reparse points, and that the owning pack holds every evidence file and the `runtime.json` byte for byte. It then keeps `runtime.json` and `profile.json` aside, removes the folder, writes the log entry and verifies the pack again. It does not decide whether a later step, profile or reproduction still needs the installation, or whether its replay inputs are kept elsewhere; settle that first. When it refuses, keep the installation and resolve or report the cause. Do not remove it by other means to get around the refusal.

Always keep, without asking:

- An installation that a later step, profile, project or pending reproduction still uses.
- An installation with an ownership lock that is stale or not the agent's own.
- An installation without the runtime tool's manifest, or one the agent did not prepare or cannot identify.
- Replay inputs, evidence packs and release jars.

Never touch a shared or protected instance. Ask the owner only for something outside this scope: a shared or protected instance, an unknown folder, or a removal that would lose evidence no pack holds.

Mention disk use in a report only when it matters: low free space on the drive, or growth far above what the work explains.

At final cleanup, use the applicable [release cleanup route](#release-cleanup). Record specific dependencies for retained installations and staging directories. Measure the remaining footprint by purpose, including client and server copies. A later cycle can rebuild from pinned inputs or restore archived folders.

Build the retirement inventory around three dispositions:

- **Keep at the current path.** Keep the active repository, approved baseline, release JAR, release materials and sealed evidence directly accessible. Preserve any input or directory another profile, project or pending reproduction needs at that location.
- **Recover on demand.** Map each historical file worth retaining to its original relative path, size, SHA-256 and recovery source. Use a verified existing copy or the exact member of a retained parent JAR. Archive unique fixtures, profiles, saves and evidence still needed for replay. When archiving, store identical payloads once and include the path map and working restore instructions.
- **Regenerate or discard.** Identify known generated files such as rebuildable caches and document how they are recreated. Keep uncertain items pending investigation. Account for substantial remaining directories before presenting the proposal.

Inventory loader-extracted dependencies and files produced during play as well as the inputs named in preparation manifests. For a clean linked Git checkout, verify its commit and preserve needed local outputs before removing it with Git's worktree command.

Before deleting original files, read back every archived payload, verify its digest and the path map, and test a representative restoration from each recovery method into a separate directory. Check each restored file's size and SHA-256. Record the recovery instructions in the handoff. Include archive overhead in the net savings. Where retained files benefit from transparent compression, preserve their paths and verify their contents. Report allocated-byte savings separately from logical-byte reductions.

## Maximum recoverable cleanup

Run this section on [confirmed upload](#release-cleanup) or at any time the owner directly requests maximum recovery, including through the [free-space skill](../skills/free-space/SKILL.md). Either trigger authorizes this procedure for the identified project without a separate list approval. Low disk space alone permits a suggestion or plan only. Keep live dependencies and protected files in place. Archive recoverable test data and discard only verified rebuildable output within the tool's scope.

The [space saver tool](../tools/space-saver/README.md) archives old test folders with each distinct file kept once, so their contents stay recoverable. That is why this section replaces the "Always keep" list of [Retiring completed runtimes](#retiring-completed-runtimes) and also covers staging folders, installations without a runtime manifest, and superseded evidence packs. Do not use it to get around a refusal of the `retire` command during ordinary work.

1. Record the size of the whole project directory, as in [Apply the approved list](#apply-the-approved-list), and the free space on its drive.
2. Read the ledger and the active issue. List the folders that a game, build, session or test in progress uses now, and any folder here that another project uses at its path, such as a pinned library source. Pass each with `--keep`, including the mod repository while a build runs. A folder that only this project might need later is not a reason to keep it: restore it then. With no such use, keep nothing.
3. Stop games and servers that you started, after saving. Leave other running programs alone; the tool keeps their folders.
4. Run `plan`. For each folder it keeps, find out why:
   - A lock: check that no process uses the folder and that the session it names has ended, then pass `--accept-lock`. Keep the folder when you cannot tell.
   - A linked Git worktree: keep it during automatic upload cleanup. For a direct maximum recovery request, remove it with `git worktree remove` only when a branch or tag contains its commit and `git status --short --ignored` lists nothing but rebuildable output. That command deletes ignored files, such as test worlds, without a warning. Otherwise keep it.
   - Anything else, such as a link: keep it.
5. Look for other large folders of old test files under `workspace/validation/` and project-owned scratch folders elsewhere under `workspace/`. Check ownership and exclude current evidence, protected paths and uncertain contents first. Pass each with `--also` when no current record needs it at its path: a copied installation, or an evidence pack that a newer capture of the same campaign replaced. Name a pack's own folder, not a folder above it. Search the issues for its path first: the workspace validator needs every pack that a Done issue names. Keep those and the current pack of each campaign.
6. Search the records of the projects this one was tested with, or shares files with, for the path of each folder that would go. Look in their `workspace/documentation/`, and only read there. Read the result before you start `apply`; never run both in one command. When a record names such a folder, keep the folder, or check by SHA-256 that a folder that stays holds the same files and give that project's agent or the owner the new path.
7. Run `apply` in the background, then `verify`. Stop on verification failure and preserve all remaining originals and archives. Test a representative restore to a fresh directory. If `apply` kept or partly removed a folder, resolve the reason it gives and run it again. Do not remove a folder by other means.
8. Compress the logs and other text evidence that stay, when they are large. On an NTFS drive this keeps every path and hash. Pictures and archives do not shrink. First check that no folder under the target is a link or junction, because the command follows it out of the project. Run it from PowerShell, not while a game or timed test runs: `compact.exe /C /S:"<absolute path of the folder>" /I /Q /EXE:LZX`.
9. Run `scripts/validate-workspace.ps1`. When a live record points into an archived folder, add the archive name to it. For an archived provisional pack, replace its obsolete manifest link with the verified archive link and retain the original manifest digest. Keep the final pack link intact. Recover any session results still needed by the validator, verify the extracted bytes and update their session maps.
10. Measure again as in step 1. Record both sizes, the percentage saved, the change in free drive space and the archive folder in the ledger. Report storage savings from compression separately when measurable. Drive free space can change for unrelated reasons. Keep the archive set together and link its index and restore instructions in the handoff. Verify retained release checksums and compressed file hashes before reporting success.

Protected instances, the owner's modpacks, shared caches, other projects and private staging outside the checkout stay outside this section. So do release JARs, documentation, artwork and mod source. Deleting the archives themselves is a separate owner decision.

## Apply the approved list

Take the starting measurement before creating recovery archives, compressing files or removing anything. Measure the whole project directory containing the workflow checkout and its workspace. Include hidden files, repositories, runtime and staging data. Record the absolute root and the measurement method. Count logical file bytes without following directory links into other projects or shared caches. Report any inaccessible paths or concurrent writes that affect the comparison.

Before applying an approved campaign or closure cleanup, recheck ownership, current cycle references, locks and running processes. Confirm that retained copies and inputs still exist and match their recorded identities. Resolve each target inside the identified project-owned directory, skip links or junctions that redirect the path, and apply only the approved files that still match the preview. Remove a whole directory only when its complete contents were inventoried and approved and still match. Leave changed, busy or newly referenced items in place. On retry, recheck the remaining files against the approved list.

Verify the retained copies and affected evidence packs, release checksums and runtime input paths against their records. If a live ledger or session map points at a retired staging copy, direct it to the verified retained copy and run the workspace validator. Record the result in the closing workflow's existing ledger entry, including what was removed or skipped and measured space recovered. Distinguish logical file sizes from disk allocation when hard links or compression affect the result. If physical savings cannot be measured reliably, label the estimate. A deferred or partial cleanup does not delay publication or the next cycle.

Finish the cleanup report with the project size before and after, the net size reduction, and the percentage saved. Remeasure the same root using the same method. Calculate the percentage as `100 × (before − after) / before` from unrounded byte totals. Give the removed file count and bytes separately if other changes affected the net result. For an empty starting directory, report the percentage as inapplicable. If no deletion was authorized, report that outcome without claiming any savings.
