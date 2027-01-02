# Clean Up Validation Files

## Release cleanup

Use selective retention by default. Keep the smallest verified set that explains the release, supports future changes and preserves outstanding reproductions. A new policy does not reopen older closures or authorize bulk migration. Respect narrower owner instructions, deferrals and named holds.

| Checkpoint | Agent action |
| --- | --- |
| Issue completed | After required review, record lessons from retries, verify evidence, retire stopped disposable runs and remove verified scratch duplicates. Keep inputs for dependent issues, shared campaigns and regressions. |
| Implementation approved | Reconcile issue and campaign references together. Prepare and verify compact replacements where useful. Keep the release candidate, comparison builds, review originals and all inputs needed for release checks and corrections. |
| Submission confirmed or cycle closed without a release | After release work finishes, reconcile the whole cycle, switch eligible evidence references, remove verified surplus and report what remains. Owner confirmation of the identified upload counts during platform review. Git push, packet preparation and closure alone do not establish submission. |

At closure record the [disposition](#ledger-and-inventory) in the existing entry. For a pending release record `Deferred` with the identity and retry condition. Treat packet corrections as the same pending release. On confirmation record the trigger and `Approved pending application`. Resume only outstanding items after rechecking holds. Do not rerun completed cleanup for listing edits, repeated confirmations or platform approval. Cleanup does not block publication or closure.

### Automatic disposal

At each checkpoint inventory exact paths and check [references and recovery](#review-remaining-copies) first. No further list approval is needed for the following project-owned, inactive, verified items. Record the proof before removal. Skip on uncertainty, changes, running processes, links, locks or failed verification.

- Retire installations with the [runtime procedure](#retiring-completed-runtimes). Discard generated libraries, extracted mods, caches, font variants and disposable generated worlds when recreation was demonstrated from retained inputs. For non-deterministic output verify equivalent behavior and record what will no longer be replayable. Preserve manual builds, player state, valuable saves and bug worlds.
- Remove redundant staging, downloads and working copies with the [selective tool](../tools/space-saver/README.md#selective-disposal) where supported. For generated build output use only exact inventoried, ignored products of a demonstrated rebuild. Exclude release artifacts even under `build/`. Never run a blanket clean or prune.
- Retire routine logs, intermediate reports and failed attempts only after recording distinguishing results, failures, fixes and regression steps. Keep decisive original excerpts with run and artifact identity, unique crash details, anomalies and performance samples needed to check conclusions. Repeating a test cannot recover its original observations.
- Apply the same path, process, hash and reference checks to individual generated files outside tool coverage. Use an exact inventory under the verified project root, no recursive wildcards. When recovery requires archival rather than regeneration, keep only useful payloads. [Maximum recoverable cleanup](#maximum-recoverable-cleanup) is an explicit alternative.

### Evidence supersession

1. Keep full packs through review. Map every owning issue and campaign, original folder, manifest SHA-256, revision, tested bytes and outstanding dependency. A later pass alone cannot supersede a distinct platform, failure or approval.
2. [Create a compact sibling](../tools/evidence-pack/README.md#compact-evidence) or identify a verified successor. Record old and new paths and digests, retained findings and the reason each omitted attempt adds no unique evidence. Independently review the original against every criterion, setup, negative control, observation, limitation, waiver and retained replay input. An original manifest records identity only. It cannot restore lost files.
3. Update current issue citations, campaign maps, release discovery, handoff and replay instructions together. Preserve historical identity in the supersession record outside active pack links. Recheck partner and parked references, release hashes, pack verification and workspace validation while both copies still exist. Revert the reference switch on failure.
4. At final cleanup retire only fully superseded, unreferenced originals from this cycle after review passes and recovery obligations are satisfied. Verify the exact inventory again, remove the retired pack as a unit and revalidate. Never prune files inside a sealed pack. Keep originals if any review, reference or migration is outstanding. Obtain a separate decision for older cycles, unique losses or uncertain coverage.

### Storage review

Use advisory retained project sizes after final cleanup. Simple utilities typically warrant a review above 300 MB (guide 100–300 MB), medium projects above 750 MB (300–750 MB), complex integrations above 1.5 GB (500–1500 MB) and large content or world generation projects above 3 GB (1–3 GB). These planning ranges are neither observed averages nor deletion quotas. Report the chosen class, largest remaining groups, reasons, exceptions and next review condition. A smaller project needs no padding. A larger one may be justified.

## What to retain after a cycle

Preserve the released result, the evidence behind it and the inputs needed for future work. For each substantial folder, identify the next use and the cheapest reliable way to recover its contents. An old run or a matching filename does not establish that a file is disposable. There is no fixed size target.

Run the read-only [space saver inventory](../tools/space-saver/README.md#use) before planning and after verification. It reports logical workspace bytes. Measure the entire project separately, including hidden files. When compression or hard links matter, also report measured or estimated allocation and the method. Never add compressed savings to a logical-size reduction. Free drive space can change independently.

| Contents | Decision |
| --- | --- |
| Source, Git history, release JARs, approved artwork, documentation, final evidence and every pack a Done issue cites | Keep at the recorded paths until any [evidence supersession](#evidence-supersession) is complete. Preserve checksums and recovery instructions. |
| Open or parked issues, unique reproductions, private inputs, profile grants and locks | Preserve exact copies and required paths. Include references from partner projects. If access to a partner record is unavailable, keep the affected files until checked. |
| Generated test caches, routine logs and repeated diagnostics | Discard only under [automatic disposal](#automatic-disposal). Compress useful retained copies when worthwhile. |
| Old worlds and generated regions | A seed alone cannot reproduce player actions or mod state. Preserve unique examples and unresolved cases. For retained worlds the [space saver](../tools/space-saver/README.md) automatically compresses new region objects when smaller. Existing archives require a separate migration decision. Explain the loss of replay and obtain a separate decision before discarding any retained history. |
| Dependency views, input transcripts and provisioning copies | Follow the [separate review](#review-remaining-copies) below. A successful restore of a JAR does not establish that its current path is unused. |

### Review remaining copies

Before removal and after verification, show the owner what still occupies space. Give a short recommendation for each substantial group. Apply these checks to any additional proposal, including groups that share files.

1. Trace each candidate to a completed run. Inspect active profiles, receipts, lock revisions, grants, referenced installations and outstanding reproductions. Retain uncertain files and source paths needed at their original locations. A partner may depend on a single file within a larger folder.
2. Compare actual SHA-256 and size to a retained source. For a managed copy compare the recorded identity as well. Do not hard-link independent inputs. A public version number or URL alone does not prove recovery. Keep private staging, shared caches and other projects outside this operation.
3. For a proposed archive of loose outputs, preserve a path map, hashes and restoration instructions. Record the archive cost. Keep every archive that supplies a referenced payload. Do not count the same bytes in two groups.
4. Present exact paths, net savings, what stays, any lost capabilities and any required restore before reuse. Obtain separate approval for files outside automatic cleanup. Approval covers only the named files, never their whole parent folder. If removing an input would leave a live profile incomplete, keep it.
5. Before removal, test recovery into a fresh location. For linked groups restore the complete affected set together and check its identities against the retained manifest. If files remain in a retired installation, record that it must be restored before launch. This does not permit bypassing the runtime tool's refusal or removing a protected instance.
6. Verify surviving references and original hashes, run the workspace validator and link the restore instructions in the release handoff. Record actual savings and every exclusion in the ledger. Stop on any failed verification.

## Shared runtime inputs

Include `workspace/runtime-inputs/` when measuring a project. Each group serves one or more installations. Count the group once. Never remove it as part of retiring an individual runtime.

1. Map each group to its full `sharedInputs` identity and its list of relative names and SHA-256 values in the retained runtime manifests. Include active and parked roots, receipts, validation campaigns, outstanding reproductions and partner references. Preserve the manifest, profile, source identities and means of rebuilding the group.
2. During a campaign retain referenced groups and reuse compatible ones. At group or cycle cleanup, apply the existing automatic disposal criteria to unreferenced, recoverable copies. Check the full inventory and hashes against the recorded identities. Confirm that each original is available and verified or prove recovery by the approved recipe. Do not assume a launcher version or a matching filename gives the right bytes.
3. Require exclusive project maintenance with no preparer, running game or pending user of the group. Recheck references and inventory before removing an eligible group as a whole. Record paths, identities, bytes and recovery evidence. Never modify a launcher, source, shared dependency store or another checkout. Defer unknown, linked, corrupt, private-only or incomplete groups and interrupted publication directories for investigation.

## Dependency records

For [managed profiles](isolated-cleanroom-validation.md#managed-inputs), include the local manager directory in the inventory. Separate verified payloads, profile locks and prior revisions, grants, receipts, source views and run records from disposable game copies. Preserve active references, named grants, retained replay inputs, sole private copies and anything of uncertain ownership. Keep the source paths needed by a retained profile. An idle lock filename does not prove an object is unused.

For every provider separate the pinned object from downloaded duplicates, retired views, remapped development outputs and historic receipts. Preserve the lock, hash, source ID, grants, preparation recipe and any live path. Verify equivalent regeneration or restore the complete affected profile in isolation and check all identities before removing redundant copies. A public replacement for a private input requires authorized retrieval, matching bytes and permission to retire the private copy. Search authorized partner records for exact paths and hashes. If access is insufficient, defer that group. Never infer access from coordination or publication.

Project cleanup never evicts shared cache files. Leave shared maintenance for a separate owner decision. There is no automatic eviction or migration. If a disposable cache disappears, replan offline using the approved lock, report exact missing inputs and restore only from authorized sources. A cache miss grants no new download or access rights.

Include any [private staging](isolated-cleanroom-validation.md#private-staging) outside the checkout in the inventory for separate approval. Authorization to stage does not authorize deletion. List only project-owned copies individually for approval after checking retained references and a byte-identical recovery source. Leave unknown files, shared directories and originals alone.

## Ledger and inventory

In the current workflow or cycle ledger entry, use a bullet such as `- Validation cleanup: No candidates`. The disposition is one of `No candidates`, `Awaiting decision`, `Declined`, `Deferred`, `Approved pending application`, `Partially applied`, or `Applied`. Put the supporting list, decision, skips or size report on the following lines. Update the field when a pending decision is resolved or an approved list is applied.

1. Identify the directories from the cycle's issue and campaign records. Measure the largest consumers first. Limit candidates to files attributable to completed runs. A staging path, an old timestamp, or a closed issue alone does not establish that a file is disposable.
2. Check the setup, ledger, baselines, release handoffs, evidence manifests, runtime profiles and regression instructions for dependencies on the candidates. Include parked and newer cycles, outstanding defect reproductions, pending reviews and backups. A server installed for an old pilot may now supply the only pinned library cache for future tests. Keep it at the recorded path.
3. Keep the mod repository, canonical and retained release JARs, documentation, artwork, evidence packs, and anything still needed to interpret or repeat a test. This includes unique logs, results, configurations, fixtures, worlds, scripts and pinned offline inputs. Shared instances, reference packs, other projects and machine-wide caches are outside the cleanup scope.
4. Propose generated scratch output or redundant copies from disposable runs. For each candidate, establish why its **path** can disappear and how to reproduce its contents if needed. For a duplicate, verify a retained copy outside the entire removal list by size and SHA-256. For evidence already captured in a pack, run the [evidence pack verification](../tools/evidence-pack/README.md) and establish that the pack covers the specific evidence. Keep uncertain items. Preserve independent files in reusable runtimes because hard links can couple writes across tests or cause a runtime integrity check to refuse a launch.
5. Report completed automatic actions separately. Group ambiguous or out-of-scope proposals by run, exact paths, purpose, estimated savings, important retained items and replay loss. Obtain separate list approval before any such removal. Leave declined or deferred items in place.

### Retiring completed runtimes

At the first evidence capture for a stopped installation with sessions, list it in [`runtimeInstallations`](../tools/evidence-pack/README.md#capture-stopped-installations). Check the last run against the plan and session records, including failed starts. Keep the selected gameplay evidence and replay inputs outside the installation as well. A supervisor record alone cannot restore a world, prove a visual observation or preserve an external dependency. For a previously retired group, reference its verified pack and retirement log instead of trying to capture the missing directory again.

After verification, check whether the group can be retired now. Apply the same review between groups and after release or artwork sessions. If a later session adds evidence, preserve the original pack and capture the updated set before retirement. A capture or verification error leaves the installation in place.

Retiring a stopped disposable installation under `workspace/runtime/` is the agent's own housekeeping, not an owner decision. Do not ask the owner to approve it, and do not offer a standing authorization for it.

Retire a stopped installation the agent prepared for this project once its evidence and replay inputs are copied and the owning evidence pack verifies, or earlier when no later step needs it. Log each removal under `workspace/validation/cleanup/` with the path, the reason and where its evidence is kept, and verify the owning pack again afterwards. Keep disk use low during a campaign: retire each group before preparing the next incompatible one when possible, and reuse a compatible project-owned installation while the campaign still depends on it.

When two or more eligible sibling runtimes share one verified owning pack, prefer [batch retirement](../tools/cleanroom-runtime/README.md#retire-a-batch). Group up to 64 per preview and apply only its exact digest. Check each member's disposition and the final pack verdict. Stop on drift, interruption, incomplete logs or failed verification. Reconcile what was removed before replanning. Disk pressure triggers this review immediately and grants no new disposal rights. Keep all review, replay, release, parked and partner dependencies. Never retire another agent's installations to meet a disk target.

For an individual installation the runtime tool prepared, use its [`retire` command](../tools/cleanroom-runtime/README.md#retire-a-runtime): run `retire plan`, then the same command with `apply`, with `--log` set to a file under `workspace/validation/cleanup/` and `--reason` naming why no later step needs it. The command checks the tool's manifest, the absence of `active.lock` and `preparing.json`, running processes that name the folder, reparse points, and that the owning pack holds every evidence file and the `runtime.json` byte for byte. It then keeps `runtime.json` and `profile.json` aside, removes the folder, writes the log entry and verifies the pack again. It does not decide whether a later step, profile or reproduction still needs the installation, or whether its replay inputs are kept elsewhere; settle that first. When it refuses, keep the installation and resolve or report the cause. Do not remove it by other means to get around the refusal.

Always keep, without asking:

- An installation that a later step, profile, project or pending reproduction still uses.
- An installation with an ownership lock that is stale or not the agent's own.
- An installation without the runtime tool's manifest, or one the agent did not prepare or cannot identify.
- Replay inputs, evidence packs and release jars.

Never touch a shared or protected instance. Ask the owner only for something outside this scope: a shared or protected instance, an unknown folder, or a removal that would lose evidence no pack holds.

For routine campaign updates mention disk use only for low free space or unexpected growth. Always report the final measurements at closure cleanup.

At final cleanup, use the applicable [release cleanup route](#release-cleanup). Record specific dependencies for retained installations and staging directories. Measure the remaining footprint by purpose, including client and server copies. A later cycle can rebuild from pinned inputs or restore archived folders.

Build the retirement inventory around three dispositions:

- **Keep at the current path.** Keep the active repository, approved baseline, release JAR, release materials and sealed evidence directly accessible. Preserve any input or directory another profile, project or pending reproduction needs at that location.
- **Recover on demand.** Map each historical file worth retaining to its original relative path, size, SHA-256 and recovery source. Use a verified existing copy or the exact member of a retained parent JAR. Archive unique fixtures, profiles, saves and evidence still needed for replay. When archiving, store identical payloads once and include the path map and working restore instructions.
- **Regenerate or discard.** Identify known generated files such as rebuildable caches and document how they are recreated. Keep uncertain items pending investigation. Account for substantial remaining directories before presenting the proposal.

Inventory loader-extracted dependencies and files produced during play as well as the inputs named in preparation manifests. For a clean linked Git checkout, verify its commit and preserve needed local outputs before removing it with Git's worktree command.

Before deleting original files, read back every archived payload, verify its digest and the path map, and test a representative restoration from each recovery method into a separate directory. Check each restored file's size and SHA-256. Record the recovery instructions in the handoff. Include archive overhead in the net savings. Where retained files benefit from transparent compression, preserve their paths and verify their contents. Report allocated-byte savings separately from logical-byte reductions.

## Maximum recoverable cleanup

Use only on a direct request for maximum recovery, including through the [free-space skill](../skills/free-space/SKILL.md). That request authorizes this procedure within the identified project. Disk pressure alone permits a plan only. Preserve live dependencies and protected files.

The [space saver tool](../tools/space-saver/README.md) archives old test folders with each distinct file kept once, so their contents stay recoverable. That is why this section replaces the "Always keep" list of [Retiring completed runtimes](#retiring-completed-runtimes) and also covers staging folders, installations without a runtime manifest, and superseded evidence packs. Do not use it to get around a refusal of the `retire` command during ordinary work.

1. Record the size of the whole project directory, as in [Apply the approved list](#apply-the-approved-list), and the free space on its drive.
2. Read the ledger and the active issue. List the folders that a game, build, session or test in progress uses now, and any folder here that another project uses at its path, such as a pinned library source. Pass each with `--keep`, including the mod repository while a build runs. A folder that only this project might need later is not a reason to keep it: restore it then. With no such use, keep nothing.
3. Stop games and servers that you started, after saving. Leave other running programs alone; the tool keeps their folders.
4. Run `plan`. For each folder it keeps, find out why:
   - A lock: check that no process uses the folder and that the session it names has ended, then pass `--accept-lock`. Keep the folder when you cannot tell.
   - A linked Git worktree: remove it with `git worktree remove` only when a branch or tag contains its commit and `git status --short --ignored` lists nothing but rebuildable output. That command deletes ignored files, such as test worlds, without a warning. Otherwise keep it.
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
