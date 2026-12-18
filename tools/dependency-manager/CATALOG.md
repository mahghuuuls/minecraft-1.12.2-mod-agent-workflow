# Release review for Minecraft 1.12.2

## Audit the public inventory

```powershell
py -3 -I -B tools/dependency-manager/catalog_cli.py audit --offline
```

The [catalog](catalog_data/projects.json) is reviewed metadata for Minecraft 1.12.2. It has no pinned binaries. The offline audit accounts for each public project once and leaves loader checks separate. This first inventory contains 25 projects. An unknown side needs version-specific evidence before selection. Recipes identify support inputs, providers require checking runtime capabilities first, launcher-only projects are excluded from isolated preparation and fixtures require a specific test. Artifact review is explicit for unusual files such as TellMe. Stable is the normal channel for new selections.

Loader and side mark reviewed scope. Both supported recipes place Toolkit on both sides. Only Cleanroom includes Fugue and Scalar. Unknown values require evidence. Check the qualified recipe for exact versions.

Use a stable key for a project, or an explicit capability reference such as `alias:jei`. A conflicting provider needs an explicit selection. A project can declare local `additions` in the request using the entry format and empty sources for a private project. Public audits exclude these. Keep historical names under aliases and mark inactive entries with `retired` set to true. Review additions, identity changes and retirements separately before changing the public file. A lookup has no power to promote a local entry. Source links are for review and convey no download permission.

## Live public metadata

For a decision with authorized public access, the agent creates a separate local access file. Use a short UTC expiry and only approved identities. The following example is expired. Its presence grants no access.

```json
{
  "schema": 1,
  "purpose": "public-metadata",
  "stage": "audit",
  "decision": "inventory",
  "loader": "cleanroom",
  "side": "client",
  "expires": "2020-01-01T00:00:00Z",
  "allow": [
    {"provider": "github", "project": "mahghuuuls/agent-test-toolkit"},
    {"provider": "modrinth", "project": "vylTACsh"}
  ]
}
```

```powershell
py -3 -I -B tools/dependency-manager/catalog_cli.py audit --online --access ACCESS.json
py -3 -I -B tools/dependency-manager/catalog_cli.py check --online --request REQUEST.json --access CHECK-ACCESS.json
```

An audit covers the public inventory for the specified loader and side. For a scoped check, match stage, decision, loader and side to the request below. At setup or packaged checks, include `{"provider":"github","project":"CleanroomMC/Cleanroom"}` when authorized and select includeAlpha according to the project’s loader policy. The command checks only the intersection of active public entries and allowed routes. Replay stays offline. Private additions stay local. A Forge loader decision needs separate review.

Only unauthenticated JSON metadata is requested. Never include a token, arbitrary URL or binary acquisition policy. GitHub queries cover the release index and independently check the full asset listings for potential selections and missing Toolkit primary files. A multi-page index is read again to check for changes. Modrinth queries use the reviewed Fugue project and Forge 1.12.2 filter. There is no live CurseForge API call. Review the linked official pages and preserve the limits of any file-only observation.

An online exit of 0 means every selected row returned a candidate without a blocking selection issue, or the scope was empty. Exit 2 means at least one row needs attention or a requested local report could not be saved. Exit 4 means invalid input or access. Review loader outcomes separately. Complete listings count toward fresh even when the selection needs review. A new candidate, a receipt and a gameplay result are different evidence. No lookup changes pins, approves a source or installs a file.

The [transport](catalog_http.py) limits each response to 2 MiB and each request to 15 seconds. It counts one possible transient retry against the same 10-request listing and 60-request provider limits. The decision budget is five minutes. A throttle stops that provider. Review retrySeconds when available. Incomplete listings cannot supply a current selection.

Use --project CHECKOUT to retain local public observations, with optional --shared DIRECTORY and repeatable --protect PATH under the same binding rules below. Public observations use workspace/mod-catalog/live and catalog/v1/live, separate from rehearsal data. To read them without networking, use --offline --public-history with --project. Offline history stays stale. Online mode fetches complete responses each time. Conditional confirmation remains a rehearsal feature. See [public command tests](tests/test_catalog_online.py).

## Check a request

From the workflow checkout, run this example with CPython 3.11 or later.

```powershell
py -3 -I -B tools/dependency-manager/catalog_cli.py check --offline --request tools/dependency-manager/examples/catalog.json
```

The [example](examples/catalog.json) is synthetic. Its hashes cannot verify files. Use trusted local JSON on a local drive. Use the explicit offline flag for this example. The command writes JSON to standard output and a brief summary to standard error. Keep the full report private. Code 2 means the report has evidence gaps. Code 4 means the request is invalid. No result authorizes an installation.

Use schema 1, Minecraft 1.12.2, a decision ID, an actor ID, a stage and a list of project keys with reasons. Use short logical identifiers without paths, credentials or free text. Optional state is keyed by project. A pin has an exact file ID, version and lowercase SHA-256. Installed, observed provider and minimum versions can differ. A previous source observation has a UTC check time, source, version, release and file identifiers and optionally SHA-256. A failed lookup (unavailable, restricted, incomplete or timeout) can coexist with prior evidence.

Use UTC times for optional installedAt, observedAt and failedAt fields and the previous publication time (published). Missing times are unknown.

The command without storage options reads no cache. It never consults owner settings, launchers or a network. Historical evidence stays stale. Use the existing [manager](README.md) separately for authorized preparation.

## Simulate a decision

```powershell
py -3 -I -B tools/dependency-manager/catalog_cli.py check --offline --request tools/dependency-manager/examples/catalog-setup.json
```

This [setup case](examples/catalog-setup.json) invents a newer Cleanroom release to exercise a missing recipe. All file identities, dates and digests in the example are simulated. The report keeps all pins. Code 0 means no check was selected, including a waived setup or a wording-only edit.

Use one request per named profile. The optional `profile` field identifies the affected test. Choose `loader` (cleanroom or forge), `side` (client by default) and `route` (isolated by default, shared or waived). Give each root an explicit key or alias and a reason. Keep state and known `requires` edges keyed by stable project key. Edges map requesting keys to arrays of required project keys or aliases. These are review inputs. Actual dependency resolution needs inspection of the exact builds.

| Stage | Root reasons and scope |
| --- | --- |
| setup | tool, support, launcher. Select a loader. Isolated setup includes applicable support automatically. Select Toolkit explicitly. |
| research | parent, required, optional. Set `absence` to true for a separate baseline without the optional partner. |
| planning | tool, fixture, changed, added. Also checks gameplay reasons if `skippedResearch` is true. Otherwise existing gameplay state remains outside the lookup. For wording-only work set `unchanged` with empty roots and no edges. |
| packaged | input, tool, support, fixture. Supply the loader. A missing current check or recipe mismatch still needs resolution. |
| replay | exact. Preserve the original file, version and digest. A missing original remains a gap. |
| audit | Empty roots and no additions. Include local observations through the check command if needed. |

Only `simulation: true` with a selected loader accepts hypothetical `releases` on state records. Each release has source and release identifiers, published UTC time, version, channel, game, side, loader and file roles as in the example. Set `includeAlpha` for a Cleanroom policy permitting alpha tags. A flag never extends that exception to mods. Review incomplete classifications, ineligible builds and ambiguous ordering. Simulations do not verify publishers, artifacts, usage rights or gameplay.

## Rehearse publisher listings

Use `check --offline --request REQUEST --recording RESPONSES --access CONTROLLER` with separate local JSON files. Supply a loader and omit hypothetical releases. This rehearsal has no HTTP implementation. Recorded calls cannot refresh an observation, authorize acquisition or change a pin.

The controller supplies schema 1, decision, stage, synthetic UTC start and expiry (`start`, `expires`) and an `allow` array of provider and project pairs. A project must match the reviewed public source exactly. The recording maps each exact metadata URL to an ordered list of responses. Each has numeric status, optional elapsedMs, body and retryAfter seconds. GitHub pages require an explicit next URL or null for terminal coverage. The adapter constructs page URLs independently. It checks the release asset list against its dedicated asset pages. An incomplete listing has no candidate. See [synthetic GitHub examples](tests/test_catalog_github.py).

Each simulated decision allows at most five minutes, 60 attempts per provider, ten pages per listing, 15 seconds per attempt, one transient retry and 2 MiB per encoded response. Throttling stops the provider. Only use sanitized fixtures. Keep full reports local.

Modrinth uses reviewed project IDs and a filtered Minecraft 1.12.2 Forge version list. A Forge label alone provides no Cleanroom evidence. Compare with the reviewed recipe before proposing a Cleanroom input. Preserve the exact primary filename, including any leading plus sign, size and publisher checksums. A SHA-512 cannot replace the manager’s trusted SHA-256.

For a public entry with multiple authorized listings the report compares each eligible choice independently. Agreement requires matching versions, channel, size and a common strong digest. A failed alternate leaves partial coverage. Keep the original source and file identifiers in each observation. [Modrinth cases](tests/test_catalog_modrinth.py) include a synthetic alternate project mapping that exists only inside its test.

## CurseForge without a real key

For a simulated official listing, use a numeric CurseForge project in the controller grant and set the controller’s boolean `simulateKey` to true. No credential field is accepted. Omit this flag to exercise missing access. The only destinations are project metadata and paginated file metadata on the official API. A restricted distribution result remains separate from listing coverage. No download URL is consumed. Known file naming rules are limited to selected recipe projects. Unknown version labels require review.

A local state record can include a `pageReview` with reviewer ID in actor, the exact official catalog page, UTC checked time, numeric file ID, version and coverage (file, partial or listing). Keep only permitted observations. A `localFile` records actor, checked time, numeric project and file IDs and SHA-256. For comparison, qualify the pin with provider curseforge and the numeric project. The pin’s file remains a decimal string. A match describes supplied evidence only. The manager must independently validate any real import. An unavailable source, including a missing key, leaves freshness unknown or stale. See [local examples](tests/test_catalog_curseforge.py).

A distribution flag can be allowed, restricted or unknown. A failed file page does not invalidate an earlier verified project flag. An unknown flag grants no permission. Partial results cannot yield a release candidate. If an official page review disagrees with another observation about the same project and file, investigate the conflict before picking a release.

## Reuse evidence in disposable projects

For an authorized rehearsal, add `--project CHECKOUT` to either offline command. Bind a pre-existing, canonical absolute project directory. Use `--protect PATH` for each protected root. The project, optional shared directory and protected roots must be disjoint. Omit the project option for the original read-only operation.

- Full local reports go under `workspace/mod-catalog/rehearsal/reports/`. The returned reportDigest identifies the saved JSON before the digest field was added. A failed save is visible in the summary.
- Supplying `--shared DIRECTORY` explicitly permits shared GitHub and Modrinth rehearsal observations under `catalog/v1/rehearsal/`. Use only disposable directories and sanitized input. The shared records contain normalized public releases, exclusion facts and page fingerprints. Authenticated CurseForge observations and local decisions remain in the project. Local additions are never sent to a provider. Shared exclusions omit draft and unlisted release IDs. A project retains withdrawals it observed even after opting out of sharing.
- Offline review keeps cached findings under history and historicalComparison. The requested profile applies its own channel and compatibility rules. Check failures and historical observations have separate dates. A valid replay never establishes live freshness.
- To simulate a complete conditional check, give each recorded 200 response a distinct synthetic etag. On the next scoped recording use `--confirm`, supplying a 304 with the same etag and pagination boundary for every original metadata route, including the final page and release assets. No bodies or changed cursors are accepted. The recording compares fingerprints locally. A changed, missing or expired check needs a full recorded listing before the simulated date can advance.
- In a rehearsal, a 410 with matching withdrawnProject explicitly identifies a withdrawn project. A missing page alone cannot establish withdrawal. Confirmed project and CurseForge file restrictions are retained independently of the latest listing. Check acquisitionBlocked before considering new inputs. No cache record grants access or creates an artifact receipt.

Each complete generation is addressed by its digest. Writers check the previous pointer under a bounded per-query lock before replacing it. If another writer won, a digest fails or storage is busy, keep the local result and review the reported issue. A stopped writer can leave an unreferenced file. Never remove a lock or generation to force a retry. Rerun the check against the latest usable snapshot.

See [the disposable Windows tests](tests/test_catalog_cache.py) for the shared-root, interruption and privacy controls.

## Check providers against local files

Run the companion command from the workflow root with the approved project inputs. Use [the provider fixtures](tests/test_catalog_providers.py) for working requests and synthetic inspections.

```text
py -3 -I -B tools/dependency-manager/catalog_providers.py --request PROFILE.json --root local=ABSOLUTE_DIRECTORY --inspection INFO.json
```

Supply schema 1, profile, loader, version and javaMajor from [the selected recipe](recipes.json). Under sides, include client, server or both. Each side contains the following fields.

- `scope` holds an isolated offline catalog request. Include the stage, active roots, known required project edges in requires, and any approved state and pins. The profile, loader and side come from the enclosing request. Choose canonical keys when providers compete. Leave out unrelated fixtures. Setup and packaged selections include the relevant isolated support mods.
- `provided` maps verified runtime capabilities such as mixinbooter to their actual versions. Use null for unknown versions. A minimum needs evidence. Minecraft and the selected loader are built in. The caller supplies any additional verified Forge version for Cleanroom.
- `builds` lists reviewed selections, one per active project requiring a file. Give each its catalog key, minecraft, loader, channel and [manager input](README.md#optional-dependency-graph) in file, with a unique artifact ID per side, source file ID, published version, byte count, SHA-256, bound locations and one side-specific mods target. Optional bundled capabilities require independent verification. Supply exact pins for review-only projects, channel exceptions and every selected project in a replay. A runtime capability cannot replace a replay root. For an exact pack, also set the top-level pack name and use only pack locations with a pack root binding.

Use a class-scanned mod-jar info JSON array for the exact bytes. Repeat --inspection for distinct sets. For Scalar Legacy and standalone MixinBooter with only a metadata ID, include pluginProvides on the build with the exact sha256 and independently reviewed versions map. This declaration requires a matching plugin manifest and metadata. A metadata ID alone cannot satisfy a requirement. Flare’s internal core.flare label identifies a checked manifest plugin. It says nothing about ordinary Forge registration. The direct checklist separates published, declared, previously observed and minimum versions. Unknown catalog compatibility still needs qualification.

Each projectPaths list includes scoped project relationships, including parents supplied by the runtime or a bundle. The manager’s chain retains its capability and artifact IDs. A missing dependency returns its requesting paths and suggested projects under discovery. Review those identities, check the relevant releases and add approved edges and inputs before retrying. Blocked profiles yield neither a checklist nor a manager request. Inspect decisions for the unaffected side and check independent baselines separately. For a successful comparison, save managerRequest as JSON and run manager.py plan with the same roots and inspections. Both routes use the same resolver. The result covers the local graph only. Freshness, acquisition authority, complete runtime preparation and in-game verification remain separate checks.

## Rehearse an update and restore the original

Use [catalog_handoff.py](catalog_handoff.py) for a read-only comparison in a disposable project. The command accepts the provider profile above, hash-bound inspection records, a separate [manager policy](README.md#storage-and-profile-locks) and a local review record. All inputs and the JSON output stay local. Use only synthetic bytes and recordings in this rehearsal.

```text
py -3 -I -B tools/dependency-manager/catalog_handoff.py --project CHECKOUT --policy POLICY.json --request PROFILE.json --review REVIEW.json --inspection INFO.json
```

Include the same authorized --shared, --protect and --root bindings across the checks. Pin each selected file in the scope. Keep the original decision intact when preparing a replacement. For a numeric CurseForge pin include provider, project and the decimal file string as both pin.file and the build’s source. The handoff translates it to the manager’s immutable source identity. Explicit distribution restrictions survive incomplete listings. Only a later explicit publisher observation can supersede that decision. A timestamp tie keeps the restriction. For a GitHub asset use the manager’s public source ID in both places. The policy independently supplies the trusted SHA-256, size, version, provenance and visibility.

A first review of already imported files can use this shape.

```json
{"schema":1,"base":null,"reason":"item-list","checks":{"client":["inventory"]},"reports":{}}
```

Use this comparison for mod selections. Keep full runtime recipe changes in the existing manager procedure. For a change, set base to the current revision digest. Name affected checks for each side in either selection, including removed sides. For a missing public file supply the corresponding side’s retained reportDigest in reports. Use a complete scoped recording from the same decision and current history. The command checks known withdrawals again. Only exact supported GitHub and CurseForge identities can enter this rehearsal. An offline observation cannot authorize a transfer. Other cases need an independently approved import and a verified receipt.

- **Blocked** means resolve the reported gap and repeat. A missing pack original prevents replay even with cached bytes.
- **Missing receipts** returns exit 2 and an unapproved managerRequest for the recording fixture. There is no proposal digest to activate. Review sources, restrictions and the separate manager access scope at the point of acquisition. Discard an old request if any evidence or permission changed. Run the read-only comparison again after the manager verifies the exact receipts.
- **Reviewable** means compare the local selection, changes, reason and tests. For a named private grant use the manager’s restricted review. The manager owns activation. Follow [the lock procedure](README.md#storage-and-profile-locks) with the same bindings and inspections. Check the base and proposal digests again and use --update for a changed profile. After activation record qualification separately.
- To restore, review the original exact profile and its approved policy against the current base. Compare the proposal to the preserved original digest. A failed qualification leaves the active revision unchanged until an explicit restoration succeeds. Use [the local provider checklist](#check-providers-against-local-files) for the independent direct-route comparison.

The [synthetic command tests](tests/test_catalog_handoff.py) exercise the recording transport, a keyless manual import, receipt verification, interrupted activation and restoration. The rehearsal makes no claim of live freshness or gameplay compatibility.
