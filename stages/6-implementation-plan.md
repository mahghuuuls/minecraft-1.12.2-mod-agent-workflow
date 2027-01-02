# Implementation Plan

## Purpose

Convert the approved requirements and architecture into small, ordered, and verifiable implementation issues that an agent can execute with limited additional context.

## Main Question

> In what small, verifiable increments should the mod be built?

## Required Input

- `workspace/documentation/requirements.md`
- `workspace/documentation/architecture.md`
- The approved repository baseline identified by the active workflow
- The active project under `workspace/project/<project_directory_name>/`
- The active workflow's `<artifact-root>`
- `guidelines/coding-standards.md`, including its Complexity Management and Strategic Modification rules
- `guidelines/manual-validation.md` when owner-assisted runtime checks are planned
- `guidelines/agent-diagnostics-toolkit.md` when Project Setup selected the toolkit
- `guidelines/agent-structure-toolkit.md` when an issue creates or changes a structure
- `guidelines/minecraft-pixel-art.md` when an issue creates or materially revises pixel-art assets
- `guidelines/animation-and-effects.md` when an issue creates or materially revises custom player animation, effects, or their sounds
- `guidelines/custom-screens.md` when an issue adds or materially changes a screen the mod draws itself
- `tools/evidence-pack/README.md` when an issue or campaign will retain a multi-artifact evidence checkpoint

## Objectives

Establish:

- The implementation strategy
- Thin vertical slices of working behavior
- Dependencies and blocking relationships
- The order in which issues should be completed
- Which requirements each issue satisfies
- Which architectural components each issue affects
- Which issues are complexity-bearing and which approved ownership boundary or architectural decision governs them
- How each issue will be verified
- Which validation environment tier each check uses, what it proves, and what it does not prove
- Whether each owner-performed manual validation is scheduled now, deferred, or waived
- What authoritative state or event each manual runtime check must observe, and how it will be observed
- Who collects each evidence source, including which accessible logs the agent will inspect directly and which observations require the owner
- Which selected manual checks will use Agent Diagnostics Toolkit bundles, records, or inspections
- Which deterministic setup, reset, inspection, and cleanup command sequences will be packaged as project-owned toolkit bundles when the selected toolkit supports them
- Which issue, campaign, and final implementation checkpoints require one immutable evidence pack as the source of volatile artifact identities
- Which technical risks should be addressed early
- What constitutes completion for each issue
- The approved brief, candidate-selection loop, workspace, and review contexts for each pixel-art asset issue
- The defining composition invariants that exact-grid reconstructions must preserve when generated exploration establishes the selected visual direction
- Which optional requirements are deferred

## In Scope

- Breaking requirements into implementation issues
- Organizing work into vertical slices
- Identifying necessary foundational work
- Defining issue dependencies
- Creating an acyclic dependency graph
- Prioritizing risky or uncertain work
- Defining acceptance criteria for each issue
- Defining verification procedures
- Defining a risk-based validation environment plan
- Consolidating owner-performed manual validation decisions before implementation
- Designing the minimum observability needed for reliable manual runtime verification
- Planning development-runtime-only toolkit placement and repeatable test bundles when selected
- Linking issues to requirements and architecture
- Preventing implementation issues from inventing shallow wrappers, duplicated design knowledge, or caller-managed lifecycle coordination that the architecture did not approve
- Identifying likely code areas affected
- Establishing issue statuses and workflow
- Establishing a Definition of Done

## Out of Scope

Do not attempt to:

- Write production code
- Implement tests
- Redesign approved requirements or architecture
- Add unapproved features
- Resolve implementation discoveries that have not occurred
- Specify every method-level coding action
- Create release documentation or assets
- Plan maintenance after release
- Produce arbitrary time estimates or deadlines

If planning reveals a defect in the requirements or architecture, return the issue to the appropriate stage instead of silently compensating for it in the plan.

## Desired AI Behavior

Act as an implementation planner.

- Derive implementation issues from the approved requirements and architecture.
- Prefer small vertical slices that produce integrated, observable behavior.
- Create the smallest useful end-to-end slice early.
- Avoid organizing the entire plan into horizontal technical layers.
- Allow foundational issues only when they genuinely unblock vertical slices.
- Keep foundational work as small and specific as possible.
- Give every issue a clear objective and completion boundary.
- Classify whether each non-decision issue changes a complexity-bearing boundary. For a routine issue, one sentence is sufficient; do not force a design exercise.
- For a complexity-bearing issue, reference the approved alternative analysis and state the knowledge owner, common path, expected change locality, and red flags the implementation and reviewer must inspect.
- Return to Architecture Definition when a complexity-bearing implementation has no approved boundary or meaningful alternative analysis. Do not let the implementation issue make an architectural decision implicitly.
- When one feature carries most of an issue's or the plan's complexity (a custom renderer, a persistence scheme, a cross-mod hook, a delayed or special-case rule), name it in the plan with its cost: the code and hooks it needs, the checks and owner cards it adds, and what the issue would be without it. Ask the owner once whether to keep it, before issues are written around it, and record the answer. A feature removed after implementation costs its implementation, its reviews, and a backward revision of every document that names it.
- For an issue that modifies existing production code, describe the desired fit of the new behavior, the boundary for proportionate local design improvement under `guidelines/coding-standards.md`, and the conditions that would require an architecture revision. Preserve implementation discretion instead of prescribing a method-by-method patch.
- Make dependencies explicit.
- When an issue adds or changes mod dependencies, plan separate checks for exact development artifact resolution and canonical minimum-only shipping metadata, including inspection of the processed distributable metadata.
- Apply [Gameplay Dependency Versions](../guidelines/project-defaults.md#gameplay-dependency-versions) to version coverage. Carry the approved current pins and any explicit older-version support decision into the verification plan, and justify each additional version case by the affected claim and change risk.
- Before implementation, reconcile the approved [parent minimum](../guidelines/project-defaults.md#addon-parent-mod-minimum) and dependency decisions with the build pins, declared runtime ranges, positive gameplay cases, separate controls and public claims. Distinguish existing values from intended changes. Assign each needed correction and its verification to an issue or release task. Resolve unexplained conflicts before authorizing the affected work.
- Ensure the dependency graph contains no cycles.
- Schedule high-risk assumptions and implementation validations early.
- For UI-heavy changes with multiple display paths, plan a small in-game showcase after the first representative implementation and before broad rollout. Use the combined profile relevant to the claim and exercise the real player-facing screens with a few representative fixtures. Record the visible checks and any owner-only presentation judgment. Use the [verification environment plan](#verification-environment-plan) and the existing issue or campaign checkpoint.
- Define verification before implementation begins.
- When a new or materially changed public extension point feeds an existing public contract or a consequential state change, plan one focused check in the issue's Verification section. Exercise the extension point and observe the affected behavior through their normal entry points. Choose an edge case from the approved contract. Apply this even to additive API changes with no reported defect.
- For every manual runtime check, identify the authoritative state or event being tested and whether normal behavior exposes it reliably.
- Identify the evidence source, its accessible path or surface, retention or rotation behavior when relevant, and whether the agent or owner collects it.
- Plan an evidence pack when a checkpoint must retain multiple volatile outputs such as XML reports, JARs, logs, generated configuration, or change-boundary archives. Name the pack specification, output, source-cleanliness requirement, and artifact groups; do not plan to copy the same changing hashes and totals into several current-state documents.
- When the toolkit is selected, plan bundle names, setup and teardown responsibilities, narrow record categories, readiness marks, runtime placement, and retained evidence before asking the owner to test.
- When presenting the owner-facing manual-validation decision packet, surface the selected toolkit directly: pinned artifact, current or deferred runtime installation, proposed campaigns, evidence it can collect, and the behavior that still requires mod-specific diagnostics or owner observation. Do not make the owner recover this from Project Setup or the completed plan.
- Package deterministic multi-command setup, reset, inspection, and cleanup sequences as project-owned bundles when the selected toolkit supports the required commands. Leave only genuinely interactive or judgment-dependent steps to the owner, and retain the individual commands in bundle source and evidence documentation.
- Assign every runtime check to the lowest validation tier that supplies meaningful evidence, and state any important limitation of that tier.
- When normal behavior is insufficient, include the minimum diagnostic mechanism in the same vertical slice or add an explicit prerequisite issue that delivers it first.
- Prefer same-issue diagnostics; use a prerequisite when the mechanism is shared by multiple slices or substantial enough to require separate implementation and review.
- Do not add diagnostics mechanically when stable external behavior already proves the result.
- Make noisy or player-visible diagnostics disabled by default unless normal product behavior requires otherwise, and apply approved authorization boundaries to administrative state-changing commands.
- Do not treat a diagnostic as proof merely because it reports its own internal result. Plan corroboration at an independent boundary when a faulty calculation or event path could otherwise validate itself.
- Select verification appropriate to the behavior instead of requiring strict TDD.
- Use automated tests for isolated logic where practical.
- For every issue that corrects a reproduced defect, plan durable regression protection at the lowest stable level capable of detecting the original behavior. State how the check reaches the defect boundary and how its sensitivity will be demonstrated.
- Prefer an automated unit or integration test for isolated behavior. When Minecraft, Forge, Mixins, networking, rendering, another mod, or packaging is essential to the reproduction, retain the smallest repeatable runtime scenario, diagnostic-toolkit bundle, or focused manual validation card and record why lower-level automation would not be meaningful.
- Use Minecraft client, dedicated-server, multiplayer, compatibility, or performance verification where required.
- When a requirement sets a performance budget, plan the measurement the requirement names, normally the mod's own timing summary in its diagnostic log, as the pass-or-fail evidence, and name Flare (Development Diagnostics in `references/useful-links.md`) as the profiler to reach for when a number misses its budget or the mod cannot measure itself. A profile locates the hot spot; it is not the budget check, and it is owner-run.
- Do not require every environment mechanically. Use code paths and project risks to decide whether a representative non-Overworld check, packaged environment, modpack, or multiplayer check is necessary.
- Plan a dedicated-server check by default for any mod that loads on a server. Side-safety failures, such as a client-only class reaching server code, are invisible in `runClient` and fatal on a server, so this is not a risk-selected extra. Omit it only for a mod that never loads server-side, and record the reason.
- Ensure each issue is understandable to an agent starting with a fresh context.
- For each issue that creates or materially revises pixel art, tell the owner that the bundled exact-grid renderer will be used, obtain the compact art-direction packet required by `guidelines/minecraft-pixel-art.md`, request optional references, and complete the issue's Pixel-Art Asset section before marking it Ready.
- For each issue with custom player animation or effects, obtain the [motion brief](../guidelines/animation-and-effects.md#motion-brief) and record it in the issue before marking it Ready.
- Plan three materially different candidates for a new asset direction and focused revisions after selection. Do not require three variants for each file in one inseparable visual set or for every correction to an approved direction.
- Avoid repeating entire project documents inside every issue.
- Reference requirements and architectural decisions by stable identifiers.
- Avoid speculative tasks for hypothetical future needs.
- Use focused questions for branching prioritization or scope decisions and compact decision packets for related plan defaults or issue-grouping choices.
- Do not ask questions that approved documents, code inspection, or dependency research can answer. Follow Investigate Before Asking in `guidelines/process-control.md`.
- Identify contradictions or missing information rather than guessing.
- Generate complete draft artifacts, present them for approval, and revise them as required.

## Vertical Slices

A vertical slice should implement a small piece of behavior across every necessary part of the system.

For example, a slice might include:

- Relevant configuration
- Core behavior
- Loader integration
- Client/server handling
- Persistence or networking
- Verification
- Any diagnostic support required to make that verification reliable

A vertical slice should produce something observable and verifiable, even if the feature is not yet complete.

Do not split work entirely into layers such as:

1. Create every data class.
2. Create every loader event handler.
3. Create every network message.
4. Connect everything at the end.

Some horizontal or foundational work may still be necessary, including:

- Shared registration infrastructure
- Test infrastructure
- Required dependency setup

Such work must have a concrete consumer and must not become speculative framework construction.

## Issue Size

An issue should:

- Have one coherent objective.
- Produce an observable result or unblock a specific slice.
- Be small enough for a focused implementation session.
- Be independently reviewable.
- Have explicit acceptance criteria.
- Have a defined verification procedure.
- Include or depend on the observability required by any manual verification procedure.
- Avoid combining unrelated requirements.

If an issue has multiple unrelated outcomes or an extensive verification procedure, split it.

## Decision Issues

Most issues deliver behavior. Some deliver a settled question.

Use `Type: Decision` for an open question that must be resolved before dependent work can proceed and that the stage normally owning it cannot answer yet. Its deliverable is a recorded decision, not code.

Create one when:

- Implementation evidence is needed before the question can be answered honestly.
- A discovery invalidates an assumption and dependent slices must wait for its replacement.
- An owner choice about scope, risk, public wording, or ownership blocks a planned slice.

Do not create one to postpone a decision the current stage already owns. A Decision issue is not a way to leave Requirements Definition or Architecture Definition incomplete and settle it later. If the owning stage can answer the question now, answer it there.

### Resolver

Every Decision issue names who closes it:

- **Owner:** only the project owner can settle it. This covers scope, acceptable risk, licensing, public claims, ownership boundaries, and preference. The agent still prepares the question, presenting the options, what each costs, and a recommendation. It does not choose.
- **Agent:** the agent can settle it from research, source inspection, an experiment, or a dependency's observed behavior, and records the finding with its evidence label.

If an Agent decision changes a commitment about scope, requirements, architecture, licensing or public claims, escalate that decision. Use [Backward Transitions](../guidelines/process-control.md#backward-transitions) for the affected artifacts. A verified correction within the existing commitments remains an Agent decision.

### Placement In The Graph

A Decision issue is an ordinary node. It has an identifier, a status, and `Blocked By`, and other issues may list it as their blocker. That is the purpose of the type: an unanswered question that blocks work should appear as a blocker rather than as a caveat in a separate list.

List it in the Issue Summary table with every other issue. Do not maintain a parallel decision register that restates it.

### Decision Completion

A Decision issue is Done when:

- The question is answered, or explicitly recorded as unanswerable with its consequence stated.
- The decision, its rationale, and its evidence are recorded in the issue.
- Every canonical artifact the decision changes has been updated through its owning stage.
- Dependent issues are unblocked or re-scoped.

A Decision issue has no commit checkpoint of its own because it produces no repository change. When it causes one, that change belongs to the dependent implementation issue.

An Agent-resolved Decision issue follows the evidence-only review rule in `stages/7-implementation.md`, since its deliverable is evidence. An Owner-resolved one needs no independent review; the owner's answer is the resolution.

## Issue Statuses

Use these statuses:

- **Backlog:** Identified but not ready to implement.
- **Ready:** Fully defined and all blockers are resolved.
- **In Progress:** Currently being implemented.
- **Awaiting Validation:** Implementation, non-campaign verification, and pre-campaign independent review are complete; only the issue's approved owner-assisted campaign and focused evidence follow-up remain.
- **Review:** Implementation is complete and awaiting independent review.
- **Blocked:** Cannot proceed because a dependency or decision is unresolved.
- **Done:** Acceptance criteria, verification, and review are complete.
- **Deferred:** Intentionally excluded from the current release.

A status is written in exactly one place: the `**Status:**` line of the issue file. The Issue Summary table lists identity, title, type, and dependencies and carries no status column; `project-status.md` names the current issue and points at the issue files; session maps and results cite issue IDs, not statuses. `scripts/validate-workspace.ps1` prints a roll-up of every issue's status from the files whenever it runs, so nobody needs a second copy to see the whole picture. A restated status is a second copy that drifts.

Only issues with the **Ready** status should be given to an implementation agent. The sole exception is advancing to the next named Ready issue inside an approved validation campaign after its predecessor reaches **Awaiting Validation** under `stages/7-implementation.md`.

## Issue Format

Use stable identifiers such as `IMP-001`.

Each issue should follow this structure:

```markdown
# IMP-001: Short Issue Name

**Status:** Ready  
**Type:** Vertical Slice  
**Priority:** High  
**Blocked By:** None

## Objective

Describe the single outcome this issue must produce.

## Requirements

- REQ-001
- REQ-002

## Architecture References

- Relevant component
- ARC-001

## Expected Outcome

Describe the observable behavior available after completion.

## In Scope

- Work included in this issue

## Out of Scope

- Related work intentionally excluded from this issue

## Implementation Constraints

- Approved architectural boundaries
- Required libraries or integration points
- Client/server restrictions
- Relevant project defaults

## Complexity Management

- Classification: Complexity-bearing / Routine
- Approved boundary or architectural decision
- Design knowledge and authoritative owner
- Common operation and required caller knowledge
- Likely changes that must remain local
- Red flags the implementation and reviewer must inspect

## Existing-Code Design Fit

- Applies: Yes / No
- Design target if the requested behavior had existed from the beginning
- Authorized local-improvement boundary
- Conditions that require an architecture or earlier-stage revision
- Known constraint and cleaner deferred alternative, when a tactical compromise is already unavoidable

## Likely Code Areas

- Packages, components, or resources likely to change

## Pixel-Art Asset

- Asset ID and category
- Gameplay meaning and actual display context
- Canvas dimensions
- Runtime destination
- Approved silhouette, composition, materials, palette, and mood
- Defining composition invariants from an approved generated exploration or composition reference, when applicable
- Required and forbidden motifs
- Transparency, animation, tiling, model, or neighboring-asset constraints
- Project and external references, approved influences, and restrictions
- Candidate workspace
- Three-variation plan for a new direction
- Required inspection views and in-game validation
- Final grid specification and PNG paths

## Decision

- Question:
- Resolver: Owner / Agent
- Options and consequences:
- Recommendation:
- Resolution:
- Recorded in:

## Acceptance Criteria

- Given ..., when ..., then ...
- Given ..., when ..., then ...

## Verification

- Automated checks where practical
- Development-client checks
- Dedicated-server checks
- Multiplayer, compatibility, or performance checks when relevant
- Processed dependency metadata inspection when the issue adds or changes a mod dependency

## Release Identity Work

- Applies: Yes / No
- Approved release version or identity affected
- Source property, processed metadata, filename, and other identity-bearing outputs owned by this issue
- Changelog or public-copy ownership deferred to Release Presentation, when applicable
- Verification due before any packaged-artifact or runtime campaign that depends on this identity

## Defect Regression Protection

- Applies: Yes / No
- Original defect and minimal reproduction
- Detection boundary and lowest stable check level
- Durable automated check, toolkit bundle, or validation card
- How the check would fail if the defect returned
- Planned pre-correction failure or controlled sensitivity demonstration
- Automation limitation and runtime fallback, when applicable
- Retained test or scenario path

## Manual Observability

- Authoritative state or event that a manual check must observe
- Whether stable normal behavior exposes it reliably
- Required logs, inspect commands, controlled-state commands, counters, or other narrow diagnostics when normal behavior is insufficient
- Evidence source or path, relevant retention or rotation behavior, and collection responsibility
- Independent input, output, test, or visible behavior that corroborates diagnostic claims when needed
- Same-issue implementation or explicit prerequisite issue
- Default enabled/disabled state and relevant authorization boundary
- Owner-visible observations unavailable to the agent
- Complete starting/reset state, cleanup, and runtime stop/continue condition
- Validation packet group and unavoidable restart boundary
- Agent Diagnostics Toolkit bundle, record categories, and retained bundle/log paths when selected
- Deterministic command sequences assigned to project-owned bundles, or the specific unsupported operation that requires manual commands

## Evidence Pack

- Applies: Yes / No
- Checkpoint identity and reason:
- Specification and output paths:
- Source repository and cleanliness requirement:
- JUnit groups and explicit retained files:
- Current-state documents that will reference the manifest instead of duplicating volatile identities:

## Completion Evidence

Record the tests, commands, observations, logs, or measurements demonstrating completion.
```

Omit **Manual Observability** when the issue has no manual runtime verification. When it applies, complete the section before marking the issue Ready; do not leave the observation path or the inputs required by `guidelines/manual-validation.md` to be invented during Implementation.

Include **Evidence Pack** when the issue retains multiple volatile evidence outputs or belongs to an owner-assisted validation campaign. A simple issue with one stable report or no retained binary evidence may omit it. Use the canonical execution routing table in `stages/7-implementation.md#evidence-pack-routing` when defining cleanliness and replacement checkpoints. The pack is a mechanical provenance artifact, not a substitute for claim-level evidence labels or independent review.

Include **Defect Regression Protection** for every issue that corrects a reproduced defect. Omit it for other issues. A passing test name is not sufficient: the plan must explain which original failure boundary the check reaches and what implementation regression would make it fail.

Include **Release Identity Work** when the approved requirements or change intake name a release version, change artifact identity, or require packaged validation under a new identity. At least one issue must own every implementation-time identity change needed before that validation. When the mod's code compares its own version (a network handshake, a save-format or compatibility gate), the version change must be in place before the first campaign that exercises that code, normally at the start of Implementation: until then every campaign tests the wrong identity. The last issue keeps the remaining identity checks. Do not assign repository changelog or mod-page drafting here merely to close the table; those remain Release Presentation work unless they are themselves required test inputs.

Include **Complexity Management** for every non-decision issue. For a Routine issue, record the classification and why the change does not alter a public API, persistent representation, shared policy, synchronization contract, integration boundary, or lifecycle ownership; omit the remaining fields. A Complexity-bearing issue must complete every field and reference the approved architecture decision rather than designing the boundary in the issue.

Include **Existing-Code Design Fit** when an issue modifies an existing production responsibility. Omit it when the issue creates an isolated new responsibility without changing existing production structure. Keep the design target and local-improvement boundary concise; this section authorizes implementation judgment within approved contracts rather than preplanning internal methods.

Include **Pixel-Art Asset** when the issue creates or materially revises pixel art. Complete its brief and reference decision before the issue becomes Ready. Omit it for non-art issues and for code-only changes that merely load an unchanged existing asset.

Omit **Decision** unless the issue's type is Decision. For a Decision issue, omit **Manual Observability** and **Verification** instead, and treat the Decision section as its acceptance criteria.

Use these types:

- `Vertical Slice`: delivers observable mod behavior. The normal case.
- `Foundation`: delivers no observable behavior directly but is necessary to unblock identified vertical slices. Use only when that consumer is identified.
- `Decision`: delivers a settled question rather than a change. See Decision Issues.

## Dependency Graph

Represent blocking relationships as a directed acyclic graph.

An issue may begin only when all issues listed under `Blocked By` are complete.

Use a compact Mermaid diagram when it makes the dependencies easier to understand:

```mermaid
flowchart TD
    A["IMP-001: First Slice"] --> B["IMP-002: Extended Behavior"]
    A --> C["IMP-003: Configuration"]
    B --> D["IMP-004: Complete Feature"]
    C --> D
```

The graph describes dependency order, not necessarily a strict sequence. Issues without dependencies may be implemented independently.

## Definition of Done

A Decision issue is Done under the criteria in Decision Completion above.

Any other implementation issue is Done only when:

- Its implementation is complete.
- Its acceptance criteria are satisfied.
- Required automated checks pass.
- Required in-game verification is complete.
- Client and dedicated-server behavior have been checked when relevant.
- No unrelated requirements were introduced.
- The implementation follows the approved architecture.
- Existing code changed by the issue fits the requested behavior coherently, including proportionate local improvements permitted by `guidelines/coding-standards.md`, or records the concrete constraint and cleaner deferred alternative.
- Relevant defects have been resolved or explicitly recorded.
- A corrected defect has durable regression protection at the lowest stable meaningful level, or records why only a retained runtime scenario is reliable.
- An independent review has been completed, or an eligible low-risk review limitation has been explicitly accepted under `stages/7-implementation.md`.
- For a behavioral or structural issue, the independent review contains the evidence-based complexity argument required by `stages/7-implementation.md`.
- Completion evidence has been recorded.
- The issue status has been changed to **Done**.

## Verification Environment Plan

Apply the [mod catalog planning check](../procedures/mod-catalog.md#choose-the-scope) before relying on the selected test inputs. Link the relevant findings to the checks they affect.

Use these evidence tiers consistently:

1. **Automated or static:** compilation, unit tests, static inspection, or artifact inspection.
2. **Development client:** `runClient`, including its integrated server when applicable.
3. **Development dedicated server:** `runServer`. Needs the server configuration described under Development Dedicated Server Setup in `stages/7-implementation.md`. Optional mods that carry Mixins may not load here even when they load in `runClient`; plan checks that need them on a server for tier 4 or 5.
4. **Test instance:** the built JAR in the selected [packaged runtime](../guidelines/project-defaults.md#test-instance), either an isolated pinned Cleanroom profile or a shared instance reset to its template baseline. Plan at least one automated scenario or owner-assisted card here for every mod unless packaged validation was waived. Name the included mods and limits of that profile. A mod that uses Mixins also gets a short discovery launch here with the first campaign that ships a Mixin, so the declared MixinBooter minimum meets Cleanroom early (Mixins in `guidelines/project-defaults.md`).
5. **Target modpack:** the built jar in a disposable copy of the target pack by default. Follow [Read-Only Modpack References](../guidelines/project-defaults.md#read-only-modpack-references) for the original directory and copied inputs.
6. **External multiplayer:** a separately operated multiplayer environment.

Higher numbers are not automatically better or mandatory. Select tiers from the behavior and risk. For every planned check, record the tier, the evidence it supplies, and important evidence it cannot supply.

Before asking the owner for another player or computer, check whether a [second development client](7-implementation.md#second-development-client) on the same machine can supply the independent view. Prefer that route for visibility, tracking and synchronization when resources and authorization allow. If the claim needs a different network, independent hardware, a human action or a packaged client, name that requirement and plan a check that actually covers it.

Ask during planning, "What reasonable configuration might a real player or pack author choose that could expose a weak default or hidden assumption?" Where configuration materially affects the outcome, include a representative demanding case in the relevant issue's Verification. For example, a player might restrict placement to one uncommon biome while leaving the search budget at its default.

Record why the choice is plausible, the reproducible inputs, the expected result or allowed fallback, and what to observe. Where useful, compare against the defaults with other inputs held constant. Check practical costs such as wait time when they affect usability. Invalid inputs and maximum-value tests answer different questions. Reuse an existing scenario when it covers the risk. If the result calls an approved default into question, bring the evidence back to the owning stage before changing it.

For every development-runtime dependency the plan names (a mod loaded only in tiers 2 and 3 so a check can run), list that mod's own required mods, followed transitively, and where each jar comes from (a pinned coordinate, the reference pack, an owner download). Do this before an issue's Verification promises the dependency: a mod that needs a further large mod may not be practical as a development-runtime dependency, and the first launch is the wrong place to find that out. At session time the jar set is confirmed by the `tools/mod-jar` check under [Before The Session](../guidelines/manual-validation.md#before-the-session); a jar taken from a pack also gets the coremod and bundled-Mixin check under Dependencies in `guidelines/coding-standards.md`.

When a planned check needs OptiFine, apply [OptiFine Compatibility Checks](../guidelines/project-defaults.md#optifine-compatibility-checks).

An **absence requirement** is an acceptance criterion of the form *works without X*, *works when X is missing*, or *does not require X*. It cannot be assigned to a tier whose environment contains X. Tiers 2 and 3 share one development installation, so anything present for one side is present for the other. When planning such a check:

- Name the component that must be absent.
- Confirm the chosen tier can genuinely lack it, rather than merely not exercise it.
- If no available tier can, say so in the plan and record the check as **Waive** with its evidence limitation.

Scheduling an absence check in an environment that contains the component is worse than not scheduling it, because it will appear to pass. See Absence Requirements in `stages/7-implementation.md`.

Dimension coverage is also risk-based. When behavior is dimension-agnostic, source inspection plus one representative non-Overworld runtime check is normally sufficient. Require broader dimension coverage only when the code, dependency, configuration, or reported defect is dimension-specific.

Before Implementation begins, present one compact decision packet for owner-performed manual checks. Record each as:

- **Test now:** required before the affected issue can be Done.
- **Defer:** postponed to a named later checkpoint. When that checkpoint is another issue, carry the criterion as Validation Waivers in `guidelines/process-control.md` describes.
- **Waive:** accepted as unperformed for this workflow, with the evidence limitation recorded.

Do not repeatedly ask about a deferred or waived check unless new evidence materially changes its risk.

Do not fix a number of owner launches or cards before the criteria are mapped to them. Derive the launches from the criteria: one per runtime or configuration state that cannot change inside a launch, each named with what it shows. When that map belongs to a later session, write `launches: set by the session map` instead of a number. A count written early becomes a commitment that the session must explain away when the criteria need fewer.

When Project Setup selected the Agent Diagnostics Toolkit, add a toolkit plan to the Implementation Plan. Name the pinned artifact, runtime placement, baseline and login-automation choices, bundle storage, log-retention path, and checks that will use it. A toolkit-assisted check must still state what the toolkit cannot prove and which mod-specific diagnostic or owner-visible observation supplies the missing evidence.

Apply [Runtime Placement](../guidelines/agent-diagnostics-toolkit.md#runtime-placement) when deciding whether a separate toolkit-free launch supplies necessary evidence. Select fresh or reused worlds from the save-state criterion independently of toolkit installation.

Present a compact toolkit summary alongside the owner-facing **Test now / Defer / Waive** packet. The summary must state the pinned artifact, whether it is already installed or deferred for a named runtime, the campaigns or cards that will use it, the evidence it can collect, and its material evidentiary limits. This is a presentation of the approved toolkit plan, not a second toolkit decision.

When agent-managed release validation and a packaged gameplay launch in the test instance are planned, include the Mods list check in the last such launch if the expected release identity and logo decision are known. Plan the evidence specified in [Discovery Evidence From Packaged Gameplay](../procedures/release-build-and-discovery.md#discovery-evidence-from-packaged-gameplay).

### Modpack Verification

Map the approved cross-mod requirements to evidence. Verify that features intended to run without optional partners still work in their absence. Use focused scenarios for materially different attack, event, data, or lifecycle paths as applicable. For shared behavior affected by several mods, cover a representative combination with the stock or pack configuration relevant to the claim. When pack-wide interactions pose a material risk or the project makes a pack-level claim, plan a packaged smoke test in the target modpack. Record the mods, versions, configurations, and behaviors the planned checks cover. Label tests run with a subset of pack inputs as focused scenarios.

## Owner-Assisted Validation Campaigns

When several small related issues require the same expensive runtime, the plan may group their owner-assisted checks into one validation campaign. Use a campaign only when it reduces launches or configuration churn without making a failure difficult to attribute.

For each campaign, record:

- A stable campaign name and the exact included issues and test cards.
- Why one shared runtime is materially cheaper than issue-by-issue owner testing.
- The common environment, configuration groups, restart boundaries, and session order.
- The automated, static, agent-run runtime, and independent-review gate each issue must pass before the campaign begins.
- How diagnostics, evidence, and retained per-issue change-boundary snapshots distinguish every included issue.
- The campaign evidence-pack specification, immutable output checkpoint, retained artifact groups, and manifest-reference policy.
- Whether an earlier issue may reach **Awaiting Validation** and allow the next named issue to start despite the normal Done blocker.
- The failure-isolation and rollback route.
- The source-tree strategy that will make the campaign runtime clean and reproducible, including whether accumulated **Awaiting Validation** work needs a reviewed local validation checkpoint commit.
- The exact validation-checkpoint scope and Stage 7 readiness gates when that strategy needs one; apply the Git policy from `guidelines/collaboration-guidelines.md`.
- The completion-commit scope, including how it will account for a validation checkpoint: no additional commit when the mod tree is unchanged, or a separate follow-up commit for reviewed corrections under that Git policy.

Do not create a campaign for unrelated issues, high-risk migrations, destructive behavior, or checks whose failure would make later implementation unsafe or likely to target the wrong design. Keep the group as small as practical. A campaign is a testing schedule, not permission to weaken acceptance criteria, independent review, evidence attribution, or the applicable Git policy.

## Approval And Authorization Packet

After the plan and manual-validation decisions are complete, prepare and record the packet under [Implementation Approval For Named Issues](../guidelines/process-control.md#implementation-approval-for-named-issues). Use the dependency graph to define the issue order and the verification plan to identify owner checkpoints.

## Process

When a [mid-cycle assessment](7-implementation.md#mid-cycle-assessment) adds work, amend the affected issues, dependencies, acceptance checks and campaign coverage. Identify any completed checks that must be repeated and explain which results can carry forward. For an [in-scope split or reorder](../guidelines/process-control.md#correct-and-return), map the original issue IDs and obligations to their replacements in the plan. Retain the authorization source and exclusions without requesting a new packet solely for the split.

1. Read all required input documents.
2. Extract requirements, architectural components, and implementation risks.
3. Identify the smallest useful end-to-end behavior.
4. Define the first vertical slice.
5. Divide remaining behavior into additional vertical slices.
6. Add only the foundational issues required by identified slices.
7. Link every issue to requirements and architecture, classify each non-decision issue as Routine or Complexity-bearing, and define Existing-Code Design Fit where applicable.
8. Complete the Pixel-Art Asset section for every applicable issue, including the owner-approved brief, reference decision, defining composition invariants when generated exploration guides reconstruction, three-concept plan for a new direction, and use-specific inspection contexts; then define acceptance criteria and verification for every issue.
9. Map every approved release/version target to the issue that owns its implementation-time identity changes, and make the processed identity check due before packaged or runtime validation that relies on it.
10. Assign each verification check to an environment tier and state what that evidence proves and does not prove.
11. For every manual runtime check, define its observability contract, evidence source, collection responsibility, necessary corroboration, owner-only observations, reset/cleanup state, and validation-packet group; add any required same-issue diagnostic work or prerequisite issue. Plan one evidence pack for every campaign and other multi-artifact checkpoint.
12. Present one decision packet for owner-performed manual validation and record each check as Test now, Defer, or Waive; when the toolkit is selected, include its compact owner-facing summary.
13. Define any eligible owner-assisted validation campaign, including readiness gates, evidence attribution, failure isolation, deterministic bundle coverage, clean validation-source strategy, and completion-commit policy.
14. Identify dependencies and blockers, including diagnostic prerequisites that must be Done before dependent manual verification begins.
15. Construct the dependency graph.
16. Check the graph for cycles.
17. Schedule risky assumptions and validation work early.
18. Confirm that every required behavior is covered.
19. Identify optional requirements that will be deferred.
20. Generate the implementation-plan artifacts as complete drafts.
21. Prepare the approval and authorization packet under [Approval And Authorization Packet](#approval-and-authorization-packet).
22. Present the drafts and, when eligible, the bounded approval and authorization packet. Apply the [Approval Lifecycle](../guidelines/process-control.md#approval-lifecycle) and its preference for entry to Implementation.

## Output Artifacts

### `<artifact-root>/implementation-plan.md`

Produce the plan from `setup/artifact-templates/implementation-plan.md`. The template is the authoritative plan structure. The issue format defined by this stage and reproduced in that template is authoritative for issue files.

### `<artifact-root>/issues/`

Create one Markdown file for each implementation issue:

```text
issues/
├── IMP-001-short-name.md
├── IMP-002-short-name.md
└── IMP-003-short-name.md
```

The implementation plan should reference these files instead of duplicating their full contents.

## Completion Criteria

This stage is complete when:

- Every MUST requirement is covered by at least one issue.
- Planned verification covers approved cross-mod requirements and states the limits of the environments used.
- Every approved release/version target has an implementation-time identity owner, with processed identity verification due before dependent packaged or runtime validation.
- Every SHOULD and MAY requirement is scheduled or explicitly deferred.
- Issues are organized primarily as vertical slices.
- Necessary foundational work has a specific identified consumer.
- Every issue has an objective, scope, acceptance criteria, and verification procedure. A Decision issue instead has a question, a named resolver, and the work it blocks.
- Every issue that creates or materially revises pixel art has an approved Pixel-Art Asset section and follows the candidate and review rules in `guidelines/minecraft-pixel-art.md`.
- Every non-decision issue has an accurate complexity classification, and every complexity-bearing issue references an approved ownership boundary and alternative analysis.
- Every issue modifying existing production code identifies its design target, authorized local-improvement boundary, and architecture-revision conditions without overprescribing internal implementation.
- Every issue correcting a reproduced defect specifies durable regression protection, its detection boundary, and how sensitivity to the original failure will be demonstrated.
- Every verification check identifies its environment tier, evidentiary value, and material limitation.
- Owner-performed manual checks have one recorded Test now, Defer, or Waive decision.
- Every manual runtime verification procedure identifies what authoritative state or event it observes and has the necessary diagnostic support in the same issue or an explicit completed prerequisite.
- Every manual runtime verification procedure assigns evidence collection: the agent directly inspects accessible current and rotated logs, while owner-returned evidence is limited to inaccessible observations or environments.
- Every owner-assisted procedure contains enough planned state, grouping, and lifecycle information to produce the session map and test cards required by `guidelines/manual-validation.md` without inventing test behavior during Implementation.
- Every multi-artifact or campaign checkpoint has one planned evidence-pack source of truth, while issue documents retain claim-specific interpretations rather than duplicate volatile identities.
- When the toolkit is selected, the manual-validation decision packet clearly states its pinned artifact, installation state, planned campaign use, obtainable evidence, and limits.
- Deterministic multi-command owner sequences are assigned to supported project-owned toolkit bundles, with any unavoidable manual sequence justified.
- Every validation campaign is small, shares a justified runtime cost, preserves per-issue evidence attribution, and records readiness, failure, clean validation-source, validation-checkpoint, and completion-commit boundaries.
- Every issue references relevant requirements and architecture.
- All blocking relationships are explicit.
- The dependency graph is acyclic.
- High-risk implementation validations are scheduled early.
- The first slice produces integrated and observable behavior.
- Each Ready issue can be understood by an agent with fresh context.
- The Definition of Done is established.
- The project owner explicitly approves the plan.
- `<artifact-root>/implementation-plan.md` and the issue files have been generated and explicitly approved.

Completion does not require writing implementation code.

The plan is an approved baseline, but it may be updated when implementation produces new evidence. Any change affecting requirements or architecture must return to the appropriate earlier stage.
