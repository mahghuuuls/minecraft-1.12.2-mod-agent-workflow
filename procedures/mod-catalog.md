# Mod catalog checks

Use this procedure to find relevant Minecraft 1.12.2 releases, explain differences and hand exact selections to the approved test route. The agent performs the check when a decision below arises. There is no schedule, startup sweep or automatic upgrade. A project can start without a reference pack, a populated cache or another checkout.

## Choose the scope

Read the applicable setup, owner preferences, approved pins and purpose of each test. Preserve existing choices when adopting this workflow. A workflow update alone triggers neither a check nor a settings migration.

| Decision | Scope |
| --- | --- |
| [Project Setup](../stages/0-project-setup.md#test-instance) | Check the selected runtime, relevant support and chosen tools. Respect a waiver by skipping packaged setup. For a shared launcher, review the selected baseline and relevant launcher inputs without isolated provisioning. |
| [Feasibility Research](../stages/2-feasibility-research.md#library-evaluation) | Check the parent, required and optional gameplay partners and their required chains. Record dated proposed test artifacts separately from proposed shipping minima. Keep separate profiles for an optional partner present and absent. |
| [Implementation Planning](../stages/6-implementation-plan.md#verification-environment-plan) | Check selected tools, fixtures and added or changed dependencies. If research was skipped, include any missing gameplay decisions before relying on them. Carry forward applicable evidence and approved pins for unaffected work. Skip the lookup for wording alone. |
| New packaged campaign or packaged release check | Apply [packaged checks](#packaged-checks) for the selected target, including reuse of prior installations or evidence. |
| Explicit inventory audit | Cover every public catalog identity once, including failed checks. Group differences by profile under each identity. Report loader checks separately. Do no preparation or activation as part of the audit. |
| Exact replay | Compare the original file IDs, versions, digests and profile offline. Independently confirm current authority for each action, including any required live private grants. Stop the affected action on a missing permission or original. A substitute needs a separate decision and cannot establish replay. |

Use [gameplay dependency versions](../guidelines/project-defaults.md#gameplay-dependency-versions) and the [Toolkit upgrade procedure](../guidelines/agent-diagnostics-toolkit.md#changing-the-pinned-version) for their respective decisions. Apply the approved channel per project. A loader exception does not extend to mods. Keep an exact pack profile distinct from a new selection.

Map the workflow decision to the [request stages and flags](../tools/dependency-manager/CATALOG.md#simulate-a-decision). For example, if a change cycle skipped research and adds a new optional partner, include that partner and its required edges in planning with `skippedResearch` enabled. Check its absence separately. A shared launcher maps to the shared route. A project sharing only a cache still uses the isolated route.

## Public author profiles

Use the optional **Public Author Profiles** section of the [local owner defaults](../guidelines/process-control.md#local-owner-defaults) to find related work. A project-specific instruction takes precedence. Skip this source when no profile is configured. If a listing is inaccessible, incomplete or ambiguous, continue with other evidence and mention the gap only when it affects a decision. Never infer that a project or feature is absent from a partial listing.

During Feasibility Research, search the supplied public pages for terms from the approved concept, parent mods and affected systems. Follow plausible matches for Minecraft 1.12.2. Look for existing features, reusable libraries or APIs, optional integrations and conflicts. Compare relevant third-party alternatives under the same criteria. Stop once the decision is supported. Avoid a portfolio-wide audit or a recurring scan.

Check each useful lead against its project page, release files, documentation or public source. Verify project identity, the author's role when relevant, supported versions and the specific capability. A profile listing alone cannot establish ownership, compatibility or a required dependency. In the existing research findings, link the supporting source, explain the practical consequence and identify remaining uncertainty. Reuse the finding in later stages unless the decision or evidence changes.

Keep discoveries advisory. Use the ordinary scope, dependency, testing and release decisions. A public link grants no permission to inspect private repositories, read another checkout, contact another agent, acquire artifacts or change another project. Respect existing offline and access limits.

## Check releases

1. Prepare one scope per profile and side. Identify roots by reviewed project key and publisher project ID. Include known required edges and preserve every requesting path. A capability, name or filename alone cannot identify a project. Resolve competing aliases explicitly. Keep private identities local.
2. Read the [tool instructions](../tools/dependency-manager/AGENTS.md) and use the [catalog command guide](../tools/dependency-manager/CATALOG.md) for requests, stage flags, access, storage and exit codes. Start with the offline scope. Check the selected rows and exclusions against the decision. A shared launcher and a shared cache are separate choices. Use only authorized storage and source bindings.
3. For freshness, obtain current publisher evidence within the permitted scope. Use [live public metadata](../tools/dependency-manager/CATALOG.md#live-public-metadata) where supported. Review other sources manually when allowed. Reuse matching observations within this decision and keep the last complete result alongside any failure. A cached read, incomplete listing or failed refresh cannot establish current status. Honor offline restrictions, distribution limits and throttling.
4. Check the game, loader, side, release channel and primary file for each eligible build. Inspect enough pages to justify the selection. Explain exclusions, including ambiguous files, incompatible requirements and non-runtime artifacts. Investigate conflicting sources, same-version byte changes or unclear ordering before proposing a change.
5. Follow [record and report](#record-and-report) even when a listing fails. Continue independent checks. Block the affected action for missing required evidence, unresolved authority, a known withdrawal affecting acquisition or an unqualified mandatory replacement. Keep an unavailable optional integration open while testing an independent baseline.

### Manual review and new entries

When an API is unavailable, including CurseForge without credentials, use an authorized official project page or a verified source for the same project. Follow the [page and file evidence format](../tools/dependency-manager/CATALOG.md#curseforge-without-a-real-key). Record the link, reviewer, UTC time, project and file IDs, channel, filters, coverage and unresolved facts. A single file page or verified local import can support an exact identity while the newest release remains unknown. Never invent download URLs or use an unapproved mirror. If the CLI is unavailable on a direct project, perform the same review and save the same record locally.

For a missing project, review its identity, provenance, aliases, provided capabilities, applicable sides, runtime and artifact rules. Use [local additions](../tools/dependency-manager/CATALOG.md#audit-the-public-inventory) for this project. Keep unknowns explicit. A public addition, changed identity or retirement needs separate [process maintenance](../workflows/process-maintenance.md) review. Preserve the key, historical mapping and provenance for old pins. Exclude retired entries from new automatic selection.

## Packaged checks

Check the required Cleanroom release afresh for each decision under the applicable owner policy, including alpha releases when selected. Compare it with the target and [supported recipe](../tools/dependency-manager/recipes.json), Java and support inputs. A launcher or reference pack version is an observation. If a required check fails or the target needs a newer unsupported recipe, report the gap and obtain a requalification decision before relying on the affected evidence. A historical replay does not satisfy a required current check. Verify a separate Forge control independently and keep Cleanroom support files out of it.

Verify exact files, hashes, configuration and actual side placements against the selected profile. Keep the relauncher out of isolated profiles. For a [shared launcher](../guidelines/project-defaults.md#shared-launcher-test-instances), compare its recorded baseline and any drift without switching routes. On isolated profiles use the [provider comparison](../tools/dependency-manager/CATALOG.md#check-providers-against-local-files) where supported. On any route reconcile file declarations, core plugins, bundled and runtime capabilities, ranges and conflicts transitively. A sufficient verified built-in provider needs no duplicate JAR. An unknown version cannot establish a minimum. Return new requirements to scoped review. Record missing chains and proposed alternatives.

Follow the approved [preparation route](isolated-cleanroom-validation.md#selection-and-authorization) for isolated checks. Confirm the actual providers and versions from the joined environment, distinguish published and reported versions and test the claimed behavior. If an observation is unavailable, leave that result open. Apply [release evidence rules](release-build-and-discovery.md#discovery-evidence-from-packaged-gameplay) when considering reuse.

## Record and report

Keep a private JSON record with the stage or issue evidence. Link it from the applicable artifact. Preserve the request, decision, actor, UTC time, profile, loader, side and channel. For each identity retain the source links, coverage and failures, exact release and file IDs, sizes and hashes when known, prior pin, installed and observed versions, latest published and eligible candidates, exclusions, evidence, affected tests, gaps and next action. Supplement CLI output with manual findings. Keep access secrets out of records and remove private names and local paths from shareable summaries.

Give the owner counts, changes, reasons, affected checks and a link to details. Separate first selections, unchanged pins, updates, changed bytes, ambiguous or unsupported choices, unavailable sources and stale observations. Show a retained candidate alongside a failed refresh. Group decisions and exceptions into one packet. State what can proceed and what must wait.

Discovery alone grants no acquisition, pin change, installation, launch or shipping decision. Before authorized preparation, review source permissions, distribution, independent trust and the exact difference against the active base. Follow [managed inputs](isolated-cleanroom-validation.md#managed-inputs) and [profile locks](../tools/dependency-manager/README.md#storage-and-profile-locks) for managed changes. Replan a stale base. A rejected lock leaves the previous revision active. If qualification fails after activation, preserve the failure and review an explicit restoration against the current base. Verify the restored digest and repeat affected checks. Direct projects keep equivalent exact records and use their own approved inputs without manager state. Preserve earlier decisions, replay inputs and [cleanup records](cleanup-validation-workspace.md#dependency-records).
