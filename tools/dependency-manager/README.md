# Dependency manager for Minecraft 1.12.2

For release discovery or a requested inventory audit, follow the [mod catalog procedure](../../procedures/mod-catalog.md) and [command guide](CATALOG.md).

Use the manager for [opt-in preparation](../../stages/0-project-setup.md#test-instance) on Windows x64 with CPython 3.11 or later. It checks local inventories, stores verified inputs and prepares isolated profiles. A real `run` can start Java. Use the [managed procedure](../../procedures/isolated-cleanroom-validation.md#managed-inputs) for authorized sessions.

The workflow agent supplies reviewed requests, controller policies and local paths. The CLI does not read owner defaults or properties, search launcher instances or assemble an installation from a mod name. Start with the offline example below. The second command runs synthetic tests in disposable directories.

```powershell
py -3 -I -B tools/dependency-manager/manager.py plan --request tools/dependency-manager/examples/local.json
py -3 -I -B -m unittest discover -s tools/dependency-manager/tests -v
```

The example is intentionally incomplete. Add an authorized local directory with `--root alias=absolute-path`, once per distinct root. The request can name relative candidates within these roots only. A binding permits reading files below it, so use narrow directories. Omit a binding to leave it unavailable. Roots must be distinct and disjoint. Use trusted local JSON files. Do not use network paths, links or live game directories.

Schema 1 uses `minecraft` 1.12.2, `loader` cleanroom or forge, and `purpose` minimal-cleanroom, minimal-forge, integration or pack. A pack needs its exact `pack` identifier and the `pack` binding. Explicit inputs have a unique id, logical source ID, SHA-256, optional expected bytes, ordered targets and optional relative locations such as local/file.jar. The first target component determines client, server or shared placement. Use `via` for requesting parents. Visibility defaults to private. Local records can contain private names and must stay local. A digest match establishes byte identity only.

JSON goes to stdout. Readable decisions go to stderr. Exit codes are 0 for success, 2 for missing inputs, 3 for missing scope, 4 for invalid or conflicting input, 5 for integrity failures, 6 for contention and 7 for unexpected failures. A nonzero result must not advance a run. Disk estimates are logical bytes before deduplication of runtime copies. They exclude generated game files.

## Validation disk use

Use the runtime [disk budgets and queues](../cleanroom-runtime/README.md#disk-budgets-and-queues). Managed preparation reserves the selected mod placements for temporary aliases plus 16 MiB on the store drive during staging. Once aliases are written, staging keeps only the 16 MiB allowance. The child importer separately reserves the runtime copy. A managed session uses the same execution slot and growth guard as direct sessions. Keep the campaign and slot consistent. Budget acquisition, imports and other large writes via the external wrapper. After a failed inspection keep the failed installation and receipts for diagnosis. A released reservation gives no permission to run it.

### Selecting a managed runtime

Use the [runtime selection rules](../cleanroom-runtime/README.md#choosing-a-runtime) in controller preparation settings. `runtimeMode` selects the side or pair and `shareInputs` enables project-local base file reuse. Retain the complete approved recipe, authorization, provider declarations, lock and provision inventory. The manager still validates the full source binding. It stages only the selected sides and independently reconstructs the subset, shared locations, classpath, native extraction, mod inspection and generated dependencies. The inspected side keys in the receipt define coverage. `stagedBytes` describes private input placements. Use campaign measurements to include the initial shared publication.

For managed reuse run `verify` against the current receipt and confirm the starting state. Use managed `refresh` for an eligible project-only change. Changing mode, sharing policy, dependencies or other controls requires a fresh preparation. Do not call direct assessment or refresh to bypass a manager refusal. A changed shared input blocks verification and launch.

## Storage and profile locks

For an approved project keep controller inputs under `workspace/`. Given reviewed local files, run this read-only plan from the workflow checkout. If sharing was selected, add the approved `--shared DIRECTORY`. Supply all applicable protected roots and source aliases throughout the operation.

```powershell
py -3 -I -B tools/dependency-manager/manager.py plan --project (Get-Location).Path --request workspace/inputs/request.json --policy workspace/inputs/policy.json
```

See [managed inputs](../../procedures/isolated-cleanroom-validation.md#managed-inputs) for the order of operations.

For a worked synthetic example see [the storage tests](tests/test_store.py). Use existing local directories and keep the shared directory outside every checkout and launcher tree. Supply each protected directory with `--protect PATH`. Storage commands take `--project CHECKOUT --policy FILE` and optionally `--shared DIRECTORY`. Omitting the shared root keeps all imports in that project's workspace.

The separate trusted policy is a schema 1 object with an artifacts map keyed by logical ID. Each entry contains source, bytes, sha256 and basis. Source identifies a specific immutable release file. Optional fields are kind, classifier, version, visibility and upstream. The upstream checksum has algorithm (sha1, sha256 or sha512) and lowercase hex value. A publisher basis requires that checksum. Manual and independent approvals use the values `manual` and `independent` and require a reviewed pin. Never generate policy from an unverified request or its first local hash. Supply it from a trusted local controller. Only explicitly public entries can reach a shared store.

1. Use `import --root local=PATH --source local/fixture.jar --id ID` with the storage options. A repeat verifies the source, published bytes and exact receipt again. An interrupted import with no receipt needs another verified import. A conflicting identity requires investigation.
2. Use `plan --request FILE` with the storage options to resolve exclusively from verified receipts. Include identical policy fields on the requested inputs, along with their IDs and targets. The project pointer supplies the prior revision. A named pack also needs its original reference binding. Plan remains read-only.
3. Review the returned diff, then use `lock --request FILE --approve PROPOSAL_SHA256 --base CURRENT_SHA256` with the same options. Use `none` for the first base. Include `--update` for both steps when changing an existing selection. Restore an earlier revision by reviewing its request again against the current base and policy.

The project keeps immutable revisions under workspace/dependency-manager/profiles. Only current.json changes after successful checks. A locked selection still needs separate preparation and runtime verification. Nothing in a lock grants access. Keep output local and retain the source files. This tool has no shared deletion operation.

### Import a build from this checkout

The checkout and all input bindings must be disjoint. A project JAR under `workspace/project/<mod>/build/libs` or a bundle under `workspace/` cannot be a `--root`. Keep the request and policy inside the workspace. For the actual bytes use the [private staging procedure](../../procedures/isolated-cleanroom-validation.md#private-staging). With an approved staging directory and a private policy entry named `project`, the import looks like this in PowerShell. Supply the file's actual name and the applicable protected roots. The staging alias is needed only for import.

```powershell
py -3 -I -B tools/dependency-manager/manager.py import --project (Get-Location).Path --policy workspace/inputs/policy.json --root "stage=$stage" --id project --source "stage/$filename"
```

### Contention and recovery

Writers wait up to two seconds per OS lock. Import locks the immutable source identity before the payload digest. Activation uses a separate profile lock and checks the base again. Retry a busy operation after the current writer finishes. Never remove a lock file to force progress. If an update loses a race, replan against the current revision and review the new diff.

Readers require an exact receipt and verified bytes. A killed writer can leave an unreferenced temporary file. Leave it alone and retry the approved import. Corrupt committed objects or receipts block reuse and require separate investigation. The manager never repairs or deletes them automatically.

Managed plans report distinct cache hits, unresolved file IDs and the active revision. The private list reflects the supplied policy. Keep unknown references and private originals. Estimates describe eventual placements. Actual transfer, view and stage counts remain zero here. Import reports newly retained payload bytes separately from reuse. Cache hits and reusedBytes count verified store content. Bound local input bytes and producer-granted bytes appear separately in localBytes and grantedBytes. Each category counts distinct digests. These are logical byte counts, not measured disk savings.

These tests cover cooperative processes on local Windows storage. They inject short writes, permission and disk errors, and an interruption around publication. A native symbolic-link test reports a skip when Windows denies that privilege. A separate metadata test exercises rejection without creating a link. Junction and hard-link tests require permission to create those links in disposable directories.

## Named private builds

Private builds stay in the producer's local store. Without an owner-approved grant each project resolves its own private files only. This is a cooperative boundary for tools running as the same Windows user. It cannot prevent direct filesystem access or reclaim bytes already copied. Keep the controller policy outside project-controlled files. The controller supplies the actual checkout and trusted policy for each invocation. Never select those values from an incoming request.

Use [the three-project fixture](tests/test_grants.py) for examples. The example grants no real access.

1. The producer imports a private file under an immutable source identity. The producer and recipient each have a trusted policy with an exact private artifact entry. Set the same identity, size, checksums and basis in both. Use a new immutable source ID and grant ID for a replacement build.
2. Each policy has a sharing object. Its project field names the acting project. Its checkouts map binds the relevant stable IDs to distinct canonical absolute directories. Its grants map contains only explicit permissions for that actor. Each entry uses a unique grant ID and specifies producer, consumer, artifact (the local policy key), sha256 and purpose. Add pack for named pack use. Optional expires is a Unix timestamp in seconds.
3. The producer runs `grant --grant-id ID` with its project and policy options. The command checks the producer's verified private receipt and records the project and directory identities in its local grants directory. The recipient cannot issue the producer's grant. Moving a checkout or replacing the directory requires rebinding and issuing a new grant.
4. The recipient can use plan, acquire and lock with its own request and policy. Refer to the artifact normally, without a producer path or grant in the request. The manager checks only the exact declared record and verified object. It does not scan the producer or import a borrowed file into the recipient's private cache. No shared store is required.
5. To withdraw access, the producer's controller includes the ID in sharing.revocations and runs `revoke --grant-id ID`. This creates a permanent denial record. Removing a proposed permission from the issuing policy alone does not revoke an already issued record. Keep the producer's denial records and both projects' historical evidence.

With sharing configured, CLI summaries keep private details local. The public subset omits all request-supplied placements. Updates show change kinds, placement order and sides. Private rows use plan-local numbers, ordered by first appearance in the old selection followed by additions. Inspect the trusted local inputs before approving the plan digest. The project lock contains the local selection. It cannot grant or extend access.

Publication and revocation use the same producer-held OS locks. If the tool reports contention, retry and check for success. A timed-out revocation has not withdrawn the grant. The manager checks permissions before publication and excludes revoked inputs from future resolution. Runtime preparation and reuse must check live permissions again before using granted inputs.

## Acquisition

Use `acquire --request FILE` with the storage options for a read-only offline check. No credential lookup or network call is needed. The local plan includes requestDigest, policyDigest for the full controller policy and artifactPolicyDigest for its normalized artifact map. Keep the plan private. Acquisition reports only public file decisions and anonymous local gaps. Review the local plan to resolve missing or private inputs. Acquisition never activates a lock.

Only a separately approved online run may use both `--online` and `--access FILE`. The trusted controller supplies a schema 1 object with checkout (exact absolute checkout directory), purpose, request (requestDigest), policy (artifactPolicyDigest), expires (Unix seconds) and files. The files map uses the same logical IDs as the policy. Each route names exactly one immutable file. Confirm its association with the approved source ID and hash before authorizing access. Never store keys, query strings or temporary URLs in these records.

For online files set source to the provider name, a dot and the SHA-256 of compact sorted ASCII JSON for the route without redirects. Lowercase GitHub owner and repository before hashing. The helper `sources.public_source` implements this rule. An alias cannot change the resource identity. Approval remains an independent controller decision. Supply `--access FILE` without `--online` to check the explicit scope offline and review its file identities and expiry. The controller must check the effective project scope even when the owner has saved a reusable decision.

| Provider | Required route fields in addition to provider |
| --- | --- |
| github | owner, repository and numeric release asset ID in asset. See [release assets](https://docs.github.com/en/rest/releases/assets). |
| modrinth | project, version (immutable version ID) and filename. The [version record](https://docs.modrinth.com/api/operations/getversion/) must identify one matching primary file and the approved SHA-512. |
| maven | group, module, version and filename in [repository layout](https://maven.apache.org/repositories/layout.html). Only release JARs at Maven Central. |
| minecraft | Official host and exact relative path from independently reviewed metadata. |
| curseforge | Positive numeric project and file IDs, exact JAR filename and a query-free download URL in download for automatic retrieval. See the optional lookup below. |

Optional redirects lists exact HTTPS origins with paths and no query. A responding service may supply a transient signed query for that path. Redirects drop original request headers. Limits per file are three redirects per request, 2 MiB per metadata response, 512 MiB per payload, 15 seconds per socket timeout and a 120 second transfer deadline checked between reads. No automatic retries. A blocked file needs a reviewed correction or a separate manual import. A publisher checksum or independently trusted pin is required. Never treat an unverified library list as approval.

For a graph candidate awaiting inspection, set inspect to `"after"` and supply provisional provides. Use the read-only inspector separately and pass its hash-bound report with `--inspection FILE`. Acquisition waits for verified candidate bytes before using deferred reports. It repeats planning as inputs become available. Unresolved inspection blocks lock activation. Keep the reports for subsequent plan and lock commands.

### Optional CurseForge lookup

The [official API](https://docs.curseforge.com/rest-api/) route also requires `--curseforge`. The only source identity fields are provider, project and file. Filename is a separate check. A reviewed SHA-1 from the file record and the independent SHA-256 and size pins are required for automatic retrieval. The adapter checks the project, distribution setting, game, file, availability and Minecraft version before asking the API for a download URL. The returned ForgeCDN origin and path must exactly match the controller's reviewed download field. Omit that field for manual import when a trusted URL is unavailable. Never construct the path from file IDs. Further redirects require explicit approval.

An authorized local controller may supply CURSEFORGE_API_KEY through the process environment. Never place a key in command arguments, JSON, repositories or logs. No key is required for offline operation, a verified hit or the manual path. The key is read only for eligible API calls when explicitly enabled. API requests refuse redirects. File requests receive no API header.

If the API is unavailable or distribution is restricted, follow manualImports. Obtain the named release file through an authorized method, review the exact project, file, byte count and SHA-256, then use the ordinary import command with the corresponding approved policy ID. If the expected file cannot be obtained, leave the dependency unresolved. No mirror or scraping fallback is provided. Live credentialed behavior remains unqualified.

## Offline provisioning

Use `provision` with the storage options, `--request FILE`, `--root jdk=JDK_DIRECTORY` and the read-only source aliases needed by that checkout. See [supported releases](recipes.json) and the [synthetic fixture builder](tests/test_provision.py). This command does not invoke Java, an installer, the runtime importer or a provider. It never accepts acquisition flags. If server outputs lack independent pins, stop for a reviewed manual installation or separate installer authorization.

1. Review one minimal loader recipe. List every input in both inputs and recipe.required. Keep version, digest, bytes, provenance and visibility exact. Only declare a file public if its bytes, relative targets and source identity are eligible for sharing. Supply the JDK, game JARs and assets locally. Declare game files private. Keep installed paths in local bindings.
2. Inspect the plan and review the complete ordered selection independently. The trusted policy file needs a provision object. Its selection field must equal the reviewed proposalDigest. Its java and release fields pin the SHA-256 of java.exe and the JDK release file. A download approval alone never suffices. Never approve a digest calculated only from an untrusted installation.
3. Supply the existing Cleanroom server as the server alias if applicable. Its five-line Windows argument file and all referenced libraries must match. Include the argument file and server libraries among the request's input locations. On replay the server alias may be omitted. Bind assets to a complete assets directory for in-place reuse.
4. On success keep the returned inventoryDigest. A second checkout uses `--replay DIGEST` with its own approved request, policy and local bindings. The ordered input inventory and classpaths must match the stored revision. Supply a local file for every private slot. A replay cannot grant access to another project's private objects.

| Recipe role | Relative input targets |
| --- | --- |
| minecraft-metadata, loader-metadata | inputs/net.minecraft.json and inputs/net.minecraftforge.json |
| minecraft-client, asset-index, asset | minecraft/client-1.12.2.jar, assets/indexes/1.12.json and the exact indexed assets/objects paths |
| loader, library, native | Exact Maven layout under libraries. The loader has its own versioned target. |
| toolkit | Pinned primary agenttesttoolkit JAR in client/mods and server/mods |
| Cleanroom only — lwjgl-metadata, installer, server-arguments | inputs/org.lwjgl3.json, inputs/installer.jar and inputs/server-original.args |
| Cleanroom only — fugue, scalar | Primary +Fugue and Scalar Legacy JARs on both sides. Keep the Scalar file version and observed provider version separate. |
| Forge only — vanilla-server | minecraft/server-1.12.2.jar |

Portable inventories under v1/recipes contain public identities and ordered local slots. The project-local work directory named by operationId holds a disposable layout and a final provision.json with bindings, local origins, input identities, Java pins and byte counts. Keep this file private. A directory missing that final file is incomplete. Provisioning can reuse verified assets, a server installation and a complete client Maven tree supplied with `--root libraries=DIRECTORY`. Use a narrow, separately approved library directory. The importer searches that tree by filename and hash. Omit this root to build a dedicated tree. Provisioning does not activate a lock, create a world, prepare a runtime or authorize a launch.

## Offline preparation

Managed staging and refresh use the [same verified Cleanroom providers](../mod-jar/README.md#check) as the standalone checker. The inspector checks the staged loader digest and each side's consumers before testing duplicate providers and dependency ranges. Keep the planning graph and control declarations consistent. Automatic detection does not rewrite locks, supply missing approval or infer versions for unreviewed builds. Reprepare an older profile if refresh reports a changed dependency closure.

Use the [synthetic example](tests/test_prepare.py) with an inert Java file. Its simulated authorization has no validity outside that test. The existing [runtime importer](../cleanroom-runtime/README.md) and [mod-jar inspector](../mod-jar/README.md) must be present. Keep the policy, source roots and evidence local.

1. Review the provision record including its actual paths. In the independent controller policy, keep the provision pins and set `binding.operationId` to that run's ID and `binding.sha256` to its bindingDigest. This binds the local game and assets without importing them into the shared store. Include all extra mod, configuration and script identities in the policy and import or grant them separately.
2. Plan and lock the exact request with that policy. Keep the base recipe roles and targets intact. Include any additional placements and explicitly list expected generated JARs with their parent, side, target and digest. Use primary runtime JARs even for direct mod inputs. A provision record made with a grant requires that same live grant. Reprovision if an earlier record lacks the grant digest. The verified installer is a provisioning input only.
3. Supply a separate `prepare` object in the policy. Set checkout to the exact absolute project path, revision to the active lock digest, name to a fresh runtime name, and protectedRoots to the ordered absolute paths passed with `--protect`. Supply heapMiB, player, clientQueryResult, hideChatHistory and the importer's authorization fields source, eulaSource, eulaAccepted, toolkitActions, clientLaunch and serverLaunch. Optional leaveMouseAlone is true unless a test needs a mod to read the real mouse. Optional clientViewDistance and serverViewDistance follow the [importer's fields](../cleanroom-runtime/README.md). A managed profile keeps the Toolkit's list of other mods' commands (`inbox.allowedCommands`) empty; a test that needs it uses the direct importer. Optional world takes type and seed. Optional jvmArgs follows the importer's property restrictions. Never infer acceptance or permission from a lock.
4. In that same object supply `mods` keyed by every top-level mod target on each side. Each value maps the reviewed class-declared IDs to their versions, or is empty for a JAR without such IDs. Use null for an unknown version. Supply `provided.client` and `provided.server` for independently reviewed environment capabilities. Include both maps even when empty. Unsupported ranges, missing requirements and competing providers block preparation.
5. Run `prepare` with the same request, storage, inspection, policy and protection options, plus `--root jdk=JDK_DIRECTORY` and any required named pack root. No acquisition, update or launch flags apply. The manager creates a fresh workspace/runtime/NAME and records the local profile and successful prepared.json under workspace/dependency-manager/evidence/OPERATION_ID. It checks the staged files, generated dependency declarations, effective arguments, native libraries, controls and both mod sets. Inspect the local findings and keep failed attempts for diagnosis. Use a fresh name after correcting a failure. A receipt covers that preparation only. It cannot establish game behavior or authorize reuse.

Once an operation has an evidence directory, a failed preparation returns its opaque operationId and saves failed.json there. That private record can include the failing tool's diagnostic and local paths. Keep it out of public reports. If local storage also fails, evidenceUnavailable flags that gap. Failures before staging can return only the current findings. Keep failed attempts separate from successful receipts.

## Managed verification, sessions and refresh

Use the same managed options as preparation, including the same root aliases, protected roots and inspection reports. Keep the original control files, source views and receipts private. See the [fixture controller](tests/test_managed.py) and [runtime procedure](../../procedures/isolated-cleanroom-validation.md). Never reuse simulated authorizations for a real game.

Every operation requires a separate trusted `--control FILE`. Use schema 1 with action matching the command, the exact checkout, the authorization source in source, the current lock revision in revision, the earlier operationId in preparation and its receiptDigest. A controller must review both the decision and its cited evidence independently. A lock or runtime directory cannot supply approval.

- **verify** compares the current lock, policy, grants, profile, Java, inputs and runtime against the eligible preparation. Its ready status covers local inputs only. Add runId and runDigest together to recheck a managed session and its retained evidence. A standalone supervisor result cannot qualify.
- **run** additionally requires an unused 32-character lowercase hexadecimal runId, the exact supervisor plan and a criteria map. Each key names one criterion. For a positive assertion supply step and assertion (zero-based indexes), predicate and expected (exact strings), plus any required attribute, player or targetUuid fields. For a rejected command use an [expected command refusal](#expected-command-refusals). Use a distinct world inbox `run BUNDLE` step per criterion. Use an empty map to check transport only. Run controls are single-use. Startup flags on the prepared profile still apply. Use a bounded plan and follow the existing announcement and host-run rules. Use fresh preparation for changed config or resource pack inputs.
- **refresh** requires projectJar naming the same local private artifact designated in `prepare.projectJar` before preparation. First use [a separate approved copy](#import-a-build-from-this-checkout) to import the new primary JAR with a distinct immutable source ID. Review and activate the updated project lock and update the preparation revision in the controller policy. Keep the old preparation reference in the refresh authorization. Only the designated JAR bytes, source and checksums may change. Keep the filename, sides, declared version, settings and closure stable. Named packs require fresh preparation. A successful replacement returns a new operationId and receiptDigest. Use those for subsequent operations.

The manager checks readiness immediately before each process start. The existing supervisor owns runtime locks, job control, local ports and shutdown. A session may leave logs, saves, evidence, pinned generated dependencies and Toolkit responses. If an input or configuration changes, the manager refuses reuse. Investigate unexpected changes and preserve the previous attempt. If refresh stops after invalidation, prepare a fresh runtime under a new name. Never promote an older receipt or clear a supervisor lock to force reuse.

Session records live under the local manager's runs/RUN_ID directory. Inspect run.json alongside the supervisor evidence. Launch, join, shutdown, client discovery and criterion outcomes are separate observations. For example, a controller can request `{"health":{"step":2,"assertion":0,"predicate":"player.health","expected":"20.00"}}`. Confirm the exact result fields against the pinned Toolkit before use.

Only named criteria with a matching positive assertion (observed value and explicit pass) or an exact expected command refusal can appear in verifiedCriteria. Keep tolerated commands, setup and teardown out of proof bundles. Missing or mismatched client discovery, failed checks, interrupted processes, a missing world join or any simulated run prevent verification. Review screenshots, manual assertions and server discovery separately. A live run remains subject to independent evidence review.

Set `"result": true` in each Toolkit proof bundle. The manager needs the structured assertion file. For an integrated world it reads the client handshake in the client console. For a dedicated server it can attribute the handshake in the server console to one paired loopback client only. The endpoint, successful connect, login and Toolkit identity must agree. Multiple clients, ambiguous joins and missing records leave dedicated discovery unverified.

During that paired launch the server can already have written Forge, Cleanroom and Fugue defaults. The client launch check allows six specific generated server paths and the expected expansion of the server settings by the Toolkit versions in the recipe, with the staged and default values only. A preparation made before `leaveMouseAlone` was added is refused at that check: prepare a fresh name. Explicitly staged configs and bundles still have to match. Stage a Forge config byte for byte as the game wrote it: on Windows the game rewrites it with CRLF line ends, so a copy with LF ends stops the session with `prepared input changed`, and the message then names the line ends. This exception applies only while the owned server runs. After play, changed settings or new files can make a preparation ineligible for reuse, refresh or a fresh readiness check with `verify`. Keep the run record and supervisor evidence for inspection and prepare a fresh name for another session if the check fails.

The exact unpinned server output `server/usernamecache.json` may contain Forge's UUID-to-player-name map. Forge also unpacks a declared library that names its Maven path to `mods/memory_repo`, with a `.meta` copy of the library's manifest beside it. The manager accepts the declared LLibrary core 1.0.11-1.12.2 there with its embedded hash, and a `.meta` file only with the exact bytes the pinned JARs hold. Where that core is declared, it also accepts LLibrary's own output: `llibrary/config.dat` with the unchanged defaults of 1.7.20, and the class dumps in `llibrary/debug`, which nothing reads back. Invalid entries, unrecognized files and changes to pinned inputs still block reuse. A new mod configuration needs review before staging. See [generated configuration preflight](../../procedures/isolated-cleanroom-validation.md#generated-configuration-preflight).

Read the run results independently:

- `launched` means at least one process started. `startupReady` means every planned start reached readiness.
- `supervisorPassed` reports whether the session plan completed successfully. Check `assertionFailed`, `criteria`, discovery and the overall command result separately. A failed session never earns verified criteria.
- `shutdown` means every launched process had a recorded clean exit, even if a later start or test failed. No launch, missing exits, forced cleanup and interruptions do not establish a clean shutdown.

### Expected command refusals

With Toolkit 1.14.0 or later, prefer a bundle step with `expectFailure`: it passes as an ordinary assertion, so use a normal criterion with `"predicate":"command.failure"` and the declared text in `expected`, in a bundle that ends `done`. The way below works with every version in the recipe.

For a command that should fail, declare the exact command and error detail in the trusted run control before launching. Use the response for the tested version and language. Confirm the expected behavior independently. Never derive the expectation from the run being judged.

For example, a Minecraft 1.12.2 test of disabled XP can use a dedicated world bundle:

```json
{"xp_refuse":{"result":true,"stopOnFailure":true,"commands":["xp 14L @s"]}}
```

If this is the fifth step of the session, put the following object at `plan.steps[4]` after the world join:

```json
{"action":"request","side":"client","channel":"inbox","text":"run xp_refuse","expect":"failed","reason":"bundleFailed"}
```

Use this entry in the control's `criteria` map:

```json
{"disabled":{"step":4,"refusal":{"command":"xp 14L @s","detail":"Vanilla XP is disabled."}}}
```

The supervisor checks the request outcome and reason. The manager also matches the request ID, side, bundle name and hash across the response and structured result. The only command must fail at index zero with exactly the declared text, and it must write one failure record. `devtool run` of a missing bundle writes two and never qualifies. A different error, success, missing report, extra failure, assertion or tolerated step cannot satisfy the criterion. No wildcard or substring matching is supported. An ordinary failed bundle still fails the run.

This proves the refusal only. Use a separate follow-up step for unchanged state, a visible HUD or continued play. For an action that returns success but declines to spend a resource, check the gameplay result directly. A transport refusal such as a busy inbox cannot establish a gameplay refusal.

### Qualification pins

[recipes.json](recipes.json) identifies supported loaders and, for each support mod, every qualified version. A profile uses exactly one of them; the version in its lock stays until the project changes it. The agent must supply separately verified metadata, checksums and installation outputs. On first setup, use official loader releases, the legitimate game installation and approved library sources. For libraries outside supported acquisition routes, arrange a separately authorized download or import. For [Scalar Legacy 1.0.1](https://www.curseforge.com/minecraft/mc-mods/scalar-legacy/files/6842491), a manual import works without API access. Its reported provider version is 1.0.0. The primary Fugue filename includes a leading plus sign. Use the selected Toolkit release only with the required permissions.

Cleanroom 0.7.21-alpha uses Java 25. Its release ZIP calls the LWJGL patch `org.lwjgl.json`. Use the original bytes under the importer's `inputs/org.lwjgl3.json` target. For a separately authorized server installation the 0.7.21-alpha installer uses the `server` subcommand with `--offline` after prefetching the verified libraries. Keep installation output separate from the manager checkout. Check its argument file against the release's ordered server libraries, platform choices, universal JAR, vanilla server and entry point. Never rerun an installer for offline replay.

Standard Forge 14.23.5.2864 uses Java 8. The adapter checks the client version argument against the exact pinned Forge metadata ID, including the Minecraft prefix when present.

## Optional dependency graph

Fugue declares a lower bound such as `[0.7.3-alpha,)` for the Cleanroom provider. The solver accepts this form only for Cleanroom, comparing numeric patch levels in the 0.7 alpha series. A bound may also carry a numeric build, as in `[1.3-32,)` or `[1.12.2-1.7.4,)`. Like Forge, the solver compares the numeric components before the hyphen first, then the build components, ignoring trailing zeros in each group. Each group allows up to eight components of one to nine digits. This ranks `1.3-32` after `1.3` and before `1.3.1`, and `1.12.2-1.10.0` after `1.12.2-1.7.4`. Other qualifier ranges remain unsupported.

Use `graph.client` and/or `graph.server` for reviewed candidate sets. Each contains roots (required edges), candidates, optional loader-provided ID to version map `provided`, exact mod ID to SHA-256 map `pins` and search `limit` (default 1024 states, maximum 4096). Each edge has a mod ID in `mod` and can specify `range`, `optional` and relative order (before, after or none). Use exact [version] or a single numeric interval like [1.2,2). Unknown versions are null. The planner compares up to eight numeric components and blocks ambiguous or unsupported choices. Packs require exact pins. Optional dependencies constrain already selected providers only.

Each candidate has minecraft, loader and a file using the input format above. Use unique logical file IDs across sides. Declare classifier (primary by default), stable (true by default), provided IDs in `provides`, embedded IDs in `bundled` and edges in `requires`. These are reviewed declarations. Never infer them solely from a filename. Use explicit pins for non-stable builds.

For `inspect: true`, supply separate UTF-8 [mod-jar](../mod-jar/README.md) info -Json results with repeatable `--inspection FILE`. The planner matches SHA-256 and uses effective class declarations, ignoring metadata-only IDs. Supply explicit reviewed capabilities for a core plugin with no ordinary ID. Mod IDs are case-insensitive. Each candidate has one placement for that side. Unsupported declarations block the plan. An order edge between two mods of the same file is accepted, because the loader orders the mods inside a file; its version range is still checked. A managed session also accepts the `crafttweaker.log` that CraftTweaker writes in each game folder. On failure, diagnosticOnly may describe one partial branch to help locate missing files. The planner does not run an inspector or verify runtime compatibility.

## Preview a profile

Use `--prior FILE` with a complete prior proposal object for this profile. The planner checks its structure, hashes its exact bytes and compares the selection without writing it. It keeps existing graph selections pinned. Add `--update` to preview different pins for a general test. A named pack must match exactly. The proposal digest covers compact JSON with ASCII escaping and sorted keys. Placement order matters. Observed versions belong in the optional `observed` map keyed by artifact ID. They never replace declared versions.

The optional recipe supplies id, loader, version, javaMajor and required entries. Each entry names the corresponding input id, purpose in role, independently reviewed sha256 or null if unknown, and the next action (locate, acquire, install or manual). Generated JARs go in a separate generated list with parent input ID, target, side and sha256. Recipe coverage, provenance and Java availability require separate verification. The planner never executes actions. Try the synthetic first-install report with no local sources.

```powershell
py -3 -I -B tools/dependency-manager/manager.py plan --request tools/dependency-manager/examples/cold.json
```

This example has deliberately fake digests and two missing pins. It exits 3. The cache, view and game estimates count declared inventory entries. Missing recipe entries without any declared file are counted separately in unpricedRecipeInputs. A blocked preview is diagnostic only. Never use it as a lock. Treat the entire report as local. Only preview.publicSubset is designed for portable public inputs. Mark an artifact public only after reviewing its ID, provenance, content and every relative destination for disclosure. A digest also used privately is omitted. No export grants access, redistribution or launch permission.
