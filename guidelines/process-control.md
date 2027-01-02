# Process Control

This file is the authoritative source for workflow and stage status, approvals, artifact locations, project state snapshots, project glossary, workflow feedback, process maintenance, and backward transitions.

## Local Owner Defaults

Read the owner-designated local `owner-defaults.md` during Project Setup, before planning a new Change Cycle, at the moments for [Automatic Updates](#automatic-updates), and whenever the owner asks to refresh their defaults. If the owner shares one local file across projects, use that file directly. Record its absolute path as `owner_defaults_path` in the ignored `workspace/project.properties` so future sessions can find it.

When no owner-designated local file is recorded or supplied, use:

```text
workspace/documentation/owner-defaults.md
```

Use this template when creating a local defaults file:

```text
setup/owner-defaults-template.md
```

Owner defaults reduce repeated setup questions. Keep them local. They provide owner-specific setup preferences and overrides. Explicit owner instructions, approved project-specific decisions, legal constraints, and safety boundaries take precedence.

Owner defaults supplied in chat or attachments are valid setup input. When useful, save them in an owner-approved local file for later sessions. If the designated local file is unavailable, report that and ask the owner for its current location when needed. Use confirmed project decisions and current owner instructions while it is unavailable.

The root `owner-defaults.md` in the private documentation repository is an optional [backup of the local defaults](../procedures/shared-owner-defaults.md). Read it for backup review or when the owner explicitly requests it. Select the local source from the owner's instructions or ignored local configuration.

## Project Setup

Before the first workflow, execute:

| Stage | Definition | Primary Output |
| --- | --- | --- |
| 0. Project Setup | `stages/0-project-setup.md` | `workspace/documentation/project-setup.md` |

Project Setup establishes the scenario, operational configuration, deferred prerequisites, and proposed workflow. It is required when no approved setup artifact exists.

An approved setup may be carried forward across later workflows. Mark it **Needs Revision** and revisit Stage 0 when the active repository, template candidate, required environment, scenario, or operational configuration materially changes.

A new mod may defer its final repository URL and directory name until Project Initialization. Existing Mod Assessment and Change Cycle require the existing repository identity before their first repository-dependent work.

## Workflow Control

[Pre-cycle defect intake](../workflows/change-cycle.md#reported-defect-confirmation) may investigate a report against an approved baseline before workflow selection. Once work enters a mod-development workflow, select one:

| Workflow | Definition | Use |
| --- | --- | --- |
| Initial Development | `workflows/initial-development.md` | Create and deliver a new mod |
| Existing Mod Assessment | `workflows/existing-mod-assessment.md` | Establish an approved baseline for an existing mod |
| Change Cycle | `workflows/change-cycle.md` | Modify a mod that already has an approved baseline |

Only one workflow may be active. Workflow selection follows `AGENTS.md` and requires project-owner approval when starting a new workflow.

A workflow determines:

- Entry conditions
- Which reusable stages apply
- Workflow-specific checkpoints
- The artifact root
- Completion and allowed transitions

A workflow may skip a reusable stage only when its routing rules allow it and the reason is recorded. It may not change the responsibilities defined by a stage.

### Workflow Repository Update Check

Before presenting the selection of a new mod-development workflow (Initial Development, Existing Mod Assessment, or a new Change Cycle), and first thing when entering Process Maintenance mode, check whether the workflow repository itself has updates. The same workflow repository is used from several mod projects, so another checkout may have pushed process changes since this one was last pulled, and a cycle started on old rules repeats mistakes the new rules fix.

1. In the outer process repository, run `git status`, then `git fetch`, then `git log --oneline HEAD..@{upstream}`. A fetch only reads the remote; it changes no file.
2. When the remote holds commits this checkout lacks, list them with the files they touch, and recommend updating before the workflow starts. Updating changes process files, so ask the owner first, unless their defaults set [automatic updates](#automatic-updates). Update only by fast-forward (`git pull --ff-only`), and only when the checkout has no uncommitted changes to versioned process files and no commits of its own that the remote lacks. Otherwise report that state instead, and leave the merge to the owner or to Process Maintenance mode.
3. After an update, read the changed files the workflow will use (`AGENTS.md`, the core guidelines, the selected workflow, and its first stage) before continuing, as they are on disk now. In a mod project, reread the [local owner defaults](#local-owner-defaults) and compare them with the test instance, Toolkit pin and launch paths in `project-setup.md`. Use the update diff to compare the previous and updated workflow defaults with the approved setup as well. Report differences before planning or staging an affected launch, even when owner defaults and Project Setup agree with the previous workflow default. Carry forward the approved project-specific choice until the owner approves a Project Setup amendment; a newer Toolkit release follows [Changing The Pinned Version](agent-diagnostics-toolkit.md#changing-the-pinned-version) instead. Complete any required amendment before the affected launch, including mid-cycle.
4. When the owner declines, continue on the current checkout. In Process Maintenance mode the owner's request to enter the mode is the authorization for the fast-forward in step 2 (`workflows/process-maintenance.md`, Sequence step 1).
5. When the fetch fails, for example with no network or no upstream branch, say so in one line and continue. The check never blocks a workflow.

For a mod-development workflow, record the result with the workflow selection in `project-status.md`: up to date, updated to `<revision>`, declined with the number of commits behind, or not checked and why.

#### Automatic Updates

The [local owner defaults](#local-owner-defaults) can set **Workflow repository updates** to `Automatic` or `Ask first`. `Automatic` is the owner's standing authorization for the fast-forward of step 2 in every project that uses those defaults. The agent then finds and applies updates itself: it does not ask, wait for a reminder or offer the update as a choice. Without the setting, treat it as `Ask first`.

**When to check.** With `Automatic`, run steps 1 to 3 at each of these moments, before other work:

- at the start of a session, and when work resumes after a pause, a handoff or a context summary
- before entering a stage, a checkpoint, an implementation issue or a validation campaign
- after a workflow or cycle closes, and at the moments named at the top of this section

One check covers moments that fall together. When nothing is new, continue without mentioning it.

**What to do with an update.**

1. Fast-forward at once. Let a build, test game or review agent that this project started finish first, because it can read the workflow's files and tools. During an active validation campaign, update when the campaign closes, before the next step.
2. Follow **On request during a workflow** below for reading the changed files, applying them from the next step onward and keeping approved work. Give the owner one or two lines: the old and new revision, and what changes for this project. Then continue with the work in the same turn.
3. In [Refresh a Running Project](#refresh-a-running-project), review the local defaults file, and leave the private backup to a refresh the owner requests. Do this review also when no commit is new but the file's SHA-256 differs from the last reviewed one.

**What stays with the owner.** The setting covers only the fast-forward. A decision that a new rule raises, such as a Project Setup amendment or a change to approved work, is asked as usual, and work that does not depend on it continues. When the checkout cannot fast-forward, because of uncommitted process edits or commits the remote lacks, change nothing, report it once in one line and continue. An owner instruction to stay on the current revision wins over the setting.

**On request during a workflow.** The owner can ask for this check at any point of an active mod workflow, for example after a workflow update was pushed from another project. The request authorizes the fast-forward of step 2. Then:

- Read the changed files that govern the current stage or checkpoint and the work still ahead, not only the first stage. Apply the new rules from the next step onward. Work already approved keeps its approval; apply [Backward Transitions](#backward-transitions) if a new rule challenges it. Raise changed commitments with the owner.
- During an active validation campaign, finish or close the campaign on the rules it started with, unless the owner chooses otherwise. Changing its rules mid-run mixes evidence gathered under two procedures.
- [Refresh the running project](#refresh-a-running-project) even if the workflow revision is unchanged. Complete any required Project Setup amendment before the affected launch.
- For a newer Toolkit release, whether or not the request names it, follow [Changing The Pinned Version](agent-diagnostics-toolkit.md#changing-the-pinned-version).
- Record the result in the current workflow entry of `project-status.md` with its date, and give the owner a short summary of what changed for this project.

A fast-forward update is not a process edit. It brings the checkout to the published workflow and is allowed during mod development with the owner's authorization, given for one update or as the standing [automatic setting](#automatic-updates); changing process files remains Process Maintenance mode.

#### Refresh a Running Project

An explicit full workflow refresh includes reviewing the configured private backup. A request limited to a Git update or a Toolkit version does not grant permission to restore a file. On every full refresh:

1. Resolve [local owner defaults](#local-owner-defaults) again and follow [Refresh Across Projects](../procedures/shared-owner-defaults.md#refresh-across-projects). Read the resulting local file even if Git and the Toolkit are current. If the backup cannot be checked, continue the local review and report that gap.
2. Compare all applicable sections with the last project review, current workflow rules, approved setup and active stage. Check retired test instances and launch paths, shared cache and catalog policy, Cleanroom and modpack references, Toolkit pin, permissions, review cadence, communication, Git and release preferences. Look for removed preferences too. On first use or without prior evidence, review the full setup and label it a baseline. A matching backup says nothing about this project's adoption.
3. Apply compatible preferences going forward. Surface conflicts, obsolete dependencies and decisions needing a setup amendment before affected work. Leave approved choices and active validation campaigns under the rules above. Do not launch, replace a tested dependency set or expand authority just because a preference changed.
4. Keep the last reviewed local SHA-256 and section fingerprints in ignored `workspace/owner-defaults-review.json` outside project documentation. Record a verified common backup revision and blob separately as described in the backup procedure. Refresh fingerprints only after comparison, carrying unresolved items in the workflow ledger until resolved. Store no preference text or credentials in the review file. A failed remote check cannot advance the common backup revision.

## Process Maintenance Control

Process Maintenance mode is separate from mod-development workflows. Use it only when the owner explicitly asks to change this reusable workflow repository, apply workflow feedback, or improve process files.

It is defined by:

```text
workflows/process-maintenance.md
```

Process Maintenance mode may edit versioned process files. That permission does not apply during normal mod development, and a feedback entry alone is not approval to edit the process repository.

When entering Process Maintenance mode:

- State the mode switch explicitly.
- Bring the outer process repository up to date with the Workflow Repository Update Check before editing, and evaluate which open feedback entries the current text already covers (`workflows/process-maintenance.md`, Sequence steps 1 and 3).
- Keep nested mod repositories, dependency references, and template checkouts out of scope unless the owner explicitly changes the task.
- Use `workspace/documentation/workflow-feedback.md` as input when relevant, but evaluate each change against the workflow's purpose and existing ownership rules.
- Report which feedback was applied, rejected, deferred, or left untouched when the task is feedback-driven.
- Do not commit or push without explicit authorization.

Process Maintenance mode ends when the requested process edits and consistency checks are reported, or when the owner asks to return to mod-development work.

## Reusable Stages

| Stage | Definition | Primary Output |
| --- | --- | --- |
| 1. Concept and Scope | `stages/1-concept-and-scope.md` | `workspace/documentation/concept-and-scope.md` |
| 2. Feasibility Research | `stages/2-feasibility-research.md` | `workspace/documentation/feasibility-research.md` |
| 3. Requirements Definition | `stages/3-requirements-definition.md` | `workspace/documentation/requirements.md` |
| 4. Architecture Definition | `stages/4-architecture-definition.md` | `workspace/documentation/architecture.md` |
| 5. Project Initialization | `stages/5-initialization.md` | `workspace/documentation/project-initialization.md` |
| 6. Implementation Plan | `stages/6-implementation-plan.md` | `<artifact-root>/implementation-plan.md` and `issues/` |
| 7. Implementation | `stages/7-implementation.md` | Completed code and issue evidence |
| 8. Release Presentation And Release Handoff | `stages/8-release-presentation.md` | `<artifact-root>/release-presentation.md` and, when applicable, `<artifact-root>/release-handoff.md` |

When a workflow invokes multiple stages, perform them in this order. Initial Development normally uses stages 1 through 8. Fresh validation of an already approved release uses `procedures/revalidate-release.md`; it is not a separate stage and does not duplicate Release Presentation. Other workflows define their approved route.

## Project Status

Track the project in:

```text
workspace/documentation/project-status.md
```

Create it when the first workflow begins. Record:

- Project Setup status and approved setup artifact
- Mod name and active repository path when known
- Active workflow and workflow status
- Approved baseline version and source revision, when available
- Glossary status and approved glossary artifact, when present
- Active cycle ID, when applicable
- Artifact root
- Current stage or workflow checkpoint
- Status or disposition of every relevant stage
- Approved output artifacts
- Current implementation issue ID, when applicable. The issue file holds its status; do not restate per-issue statuses or per-issue commit lists here.
- Blocking questions or decisions. When a blocking question is tracked as a `Type: Decision` implementation issue, reference that issue instead of restating it here.
- [Return record](#resuming-a-correction) for each open correction, including any active AFK override
- Manual publication state, when applicable

Use these workflow and stage statuses:

- **Not Started**
- **In Progress**
- **Awaiting Approval**
- **Approved**
- **Needs Revision**

These names are exact. Use **Awaiting Approval** when finished work still needs owner approval. Use **Approved** for explicit approval or recorded delegated acceptance under [Stage Transition Preferences](#stage-transition-preferences) or [Backward Transitions](#backward-transitions). Do not use implementation-issue statuses such as **Review** or **Done**, or informal synonyms such as **Complete**, for workflow or stage status fields. A completed workflow is recorded as **Approved**; its current checkpoint may separately say that the project is in a release-ready pause state.

Record the disposition of each reusable stage for the active workflow. Dispositions explain routing and do not replace the status of an invoked stage. Each workflow defines its allowed disposition values.

In a stage table, the status cell starts with the exact status and may go on with its date and a short note, for example `**Approved 2026-11-03** ("approve plan"). Six issues`. A stage whose disposition is **Not Applicable** needs no status. Keep the table of the active cycle under `## Active Cycle`; the tables of finished workflows and cycles stay below as records.

Keep older workflow history under `## Completed Workflow Record` and older cycle history under a heading such as `## CYCLE-001 Record`, or link to a preserved history file. These sections include their nested subheadings until the next level-two heading. The validator excludes their legacy inline issue statuses and artifact roots from current-workflow comparisons. It still validates the issue files in their own artifact roots. The latest cycle may use `## Completed Cycle` after closure and retains its current scope until a new cycle begins.

Implementation issue statuses are defined by the Implementation Plan stage.

`project-status.md` is the authoritative ledger for workflow, stage, cycle, baseline, and blocking-decision status. Implementation issue status is authoritative in the issue file alone; the plan table, the ledgers, and the resume snapshot point at issues by ID and never restate a status, and `scripts/validate-workspace.ps1` prints the roll-up from the issue files. When another project artifact or resume snapshot disagrees with an authority, stop and reconcile the evidence instead of silently choosing one.

Run `scripts/validate-workspace.ps1` after material ledger changes, before a session handoff, and when resuming a long project. The script is read-only and checks only mechanical consistency, including exact status values (strictly in the active stage table; a record table of an earlier workflow or cycle that uses another word is a warning), active-item counts, structured paths, issue-plan agreement, and resume references. A passing script does not prove that an approval occurred or that the recorded decision is correct. Warnings require inspection but do not fail the command; errors must be reconciled against `project-status.md` and the underlying evidence rather than repaired automatically.

## Project State Snapshot

Maintain a compact current-state snapshot at:

```text
workspace/documentation/project-state.md
```

Create it from:

```text
setup/artifact-templates/project-state.md
```

Use this file to reduce context reconstruction after chat forks, context compaction, or handoff between agents. It is a generated convenience snapshot, not a second status ledger. It should reference `project-status.md` and summarize only the context needed to resume:

- Active mod repository path
- Active workflow, stage, or checkpoint as recorded in `project-status.md`
- Artifact root
- Current issue ID, when applicable (never its status)
- Next action and required approval
- Pointer to the active return record, when applicable
- Blocking questions
- Deferred prerequisites
- Owner-managed responsibilities
- Accepted validation waivers
- Dependency source references
- Selected development diagnostic toolkit, pinned version, runtime placement, and deferred artifact verification

Refresh it after Project Setup, at workflow start and completion, before a session handoff or expected context compaction, and when a material blocker or owner-managed follow-up would otherwise be difficult to reconstruct. Do not update it after every stage or issue merely to mirror `project-status.md`. Do not treat it as a replacement for canonical artifacts or copy a complete approval ledger into it.

## Project Glossary

Maintain a project-specific glossary at:

```text
workspace/documentation/glossary.md
```

Create it from:

```text
setup/glossary-template.md
```

Use the glossary to define project-specific vocabulary that affects requirements, behavior, configuration, architecture, code naming, public documentation, or owner communication.

Do not use it as a dictionary for every general Minecraft, programming, or workflow term. Add a term only when inconsistent vocabulary could create ambiguity, duplicate concepts, misleading public copy, incorrect code names, or conflicting requirements.

Record a glossary entry when:

- The owner uses a term with project-specific meaning.
- Two terms appear to mean the same thing.
- One term appears to have multiple possible meanings.
- A term affects requirement wording, config names, code naming, architecture, README copy, changelog copy, or player-facing behavior.
- A term is deprecated but may still appear in older artifacts, code, config, or public copy.

Use these term statuses:

- **Candidate:** Captured but not yet approved.
- **Approved:** Confirmed by the project owner or by approval of the artifact that depends on it.
- **Deprecated:** Replaced by another approved term but retained for traceability.

When a stage depends on a term, approved glossary wording should be used consistently in that stage's artifact. If a term is ambiguous and affects the current stage, clarify it before approving the stage.

Change cycles may update the canonical glossary when new behavior introduces new terms or changes approved vocabulary. Cycle folders must not contain full glossary copies; they should reference the canonical glossary and record only change-specific rationale.

## Decision Level

Some concerns legitimately appear in several stages. Observability, configuration, multiplayer behavior, and compatibility are all decided once at concept level, specified at requirements level, structured at architecture level, and verified during implementation.

A stage's **Out of Scope** list excludes a *decision level*, not a *topic*. That a topic reappears later does not mean an earlier stage should have settled it, and that a topic feels technical does not mean the earliest stage should ignore it.

Split a recurring concern like this:

- **Concept and Scope:** whether the capability exists at all, and who it serves. This is a boundary decision the owner makes in their own language.
- **Requirements Definition:** what it must do, its defaults, its limits, and how its satisfaction is judged.
- **Architecture Definition:** where it lives and what it may depend on.
- **Implementation Plan and Implementation:** how it is built and how its behavior is evidenced.

Two failure modes follow from ignoring this:

- **Collapsing:** settling the whole concern in one stage, which pulls that stage past its own boundary and presents the owner with decisions they are not yet equipped to make.
- **Dropping:** treating a concern as nobody's because no single stage owns it outright, so it never enters scope and cannot be added later without expanding approved scope.

When a concern feels like it belongs to a later stage, carry its earliest decision forward rather than deferring the whole topic. When it feels like it belongs to an earlier one, record the decision and leave the specification where it belongs.

## Stage Transition Preferences

Project Setup records which development stages (1 through 8) require an explicit approval before entry. Reuse an applicable preference from the owner's local defaults. When none exists, ask which stage entries should pause, recommend **All** for a first-time user, and offer **Selected** or **None** for automatic progression. Use stage names from the stage table, not issue identifiers. Ask whether to save a new choice for future projects. Until the owner chooses, use **All**.

The preference covers the whole ordinary transition checkpoint, including accepting the completed preceding stage and authorizing the next stage. It governs ordinary stage approval and completion wording throughout the stage documents and invoking workflows. It does not remove stage work or its completion criteria.

- At a selected entry, finish the preceding stage, present its result and the next-stage briefing, and obtain explicit approval before continuing.
- At an automatic entry, finish the preceding stage's artifacts, verification and required independent reviews, record acceptance under the owner's standing transition authorization, give a short briefing, and continue. Use **Approved** with an explicit note such as `via standing transition authorization, owner defaults approved <date>`. This records delegated acceptance, not personal owner review. Record the policy source and applicable project override in Project Setup and reference it in the ledger.
- A skipped or carried-forward stage creates no entry checkpoint. Apply the preference to the actual next stage. For a correction within the current authorization, follow [Backward Transitions](#backward-transitions) instead of replaying entry preferences.
- Automatic entry to Implementation uses [Implementation Approval For Named Issues](#implementation-approval-for-named-issues). Record the bounded ready issue group authorized by the completed plan and the standing transition preference. Issue readiness, verification, review, and owner-action checkpoints continue to follow that procedure.

Project Setup approval, workflow selection/start, Change Intake and route approval, release-material and final artifact approval, and final workflow or cycle closure retain their explicit approval requirements. Final closure always requires owner approval, including after Release Presentation. External actions and Process Maintenance follow their own authorization rules. Ask for missing owner decisions or a material change to established scope, behavior, architecture, licensing, compatibility, ownership, or validation commitments before dependent work proceeds.

The owner can change or revoke the preference at any time. A project-specific instruction overrides saved defaults. Reuse the saved choice during later projects and Change Cycles without asking again. Record a changed policy prospectively; retain the actual approval basis of historical artifacts.

### Optional Post-Closure Workflow Changes

An owner may opt in to being offered **Workflow Changes** after a completed mod workflow or Change Cycle. Save this personal preference in owner defaults and carry it into Project Setup. This is entry into Process Maintenance mode, not another mod-development stage. Other owners receive this offer only when they opt in or request workflow maintenance.

For an opted-in owner, offer Workflow Changes in a separate exchange after closure and delivery of the applicable handoff, including the publication packet for a release. Keep the offer out of the Final Release Review and the packet. A blocked packet defers the offer. Never delay release delivery or cleanup for this discussion. Summarize relevant feedback and proposed scope. Enter [Process Maintenance](../workflows/process-maintenance.md) only on explicit authorization for that scope. Opt-in alone authorizes no edits, commits or pushes.

## Stage Transition Briefing

For an [automatic return](#backward-transitions), give the short correction update in that procedure once. For ordinary transitions, before starting Project Setup, any reusable stage, or any workflow-specific approval checkpoint, present a short transition briefing. Apply [Stage Transition Preferences](#stage-transition-preferences) to determine whether the owner must approve entry.

The briefing must explain:

- **Stage:** the stage or checkpoint name in plain language, not only its number.
- **Purpose:** what this stage is for.
- **User focus:** what the owner should think about, decide, review, or provide now.
- **Not yet:** what the owner should not worry about during this stage because a later stage owns it.
- **Output:** the artifact or concrete result this stage will produce.
- **Boundaries:** any relevant owner-managed responsibilities, deferred prerequisites, or approval requirements.

At an explicit entry checkpoint, ask for permission to begin after the briefing and wait before marking the stage **In Progress** or performing stage work. At an automatic entry, record the applicable standing authorization and continue.

At an explicit entry checkpoint, when the next routed stage is already known, include its transition briefing with the completed stage's result. One owner response may explicitly approve the completed stage and authorize the next stage to begin. State both requested approvals plainly. Approval of only one item does not authorize the other. At an automatic entry, use the recorded standing authorization.

Keep approvals separate when the next route is unresolved, the next action changes external state, or combining them would obscure a material scope, architecture, licensing, compatibility, or ownership decision.

When a workflow approval always leads immediately into the first required stage, the transition briefing may combine workflow start and first-stage start. The combined request must make both approvals explicit, so the owner understands that approving it starts the workflow and the first stage.

### Preparation for Approved Tests

When the validation plan, candidate and environment are already approved, perform the reversible preparation in the plan under that approval. This includes preflight checks, restorable snapshots, approved staging, readback and preparing the launch card. Present the ready card at the owner execution or launch-authorization boundary recorded in the plan. Follow the recorded launch restrictions and seek a revised decision if preparation requires a material change to the candidate, environment or coverage.

### Implementation Approval For Named Issues

When the Implementation Plan is ready for review, offer one bounded packet to approve the plan and authorize Implementation for one issue or a named group in execution order. Use this packet when the following conditions are met:

- The first issue is Ready. Later issues are defined in the plan and may start only when their readiness and dependency gates are met.
- Each issue has a bounded scope and can be verified and reviewed at its approved checkpoint. Requirements, architecture, licensing, compatibility, ownership, and validation decisions for the named scope are resolved.
- Required verification, read-only independent-review scope, commit conditions, and owner actions are briefed. The packet excludes destructive actions and non-Git external-state changes.

Name the exact issue IDs or an unambiguous range from the approved plan. Distinguish the two decisions in the packet and record the owner's response, authorized scope, pause points, and exclusions in the Implementation Plan and `project-status.md`. For automatic Implementation entry, record the standing transition authorization as the approval source for that same bounded packet. Apply a still-valid approval on resume. The owner may also authorize a named group from an already approved plan using the same scope and pause rules.

Complete verification, independent review, and the applicable commit checkpoint as each issue comes due. Use the recorded owner review cadence within the authorized group. A separately approved validation campaign may use its recorded dependency and checkpoint rules. Required read-only reviews, routine Git operations, push cadence, and owner restrictions follow [Collaboration Guidelines](collaboration-guidelines.md).

Pause affected work at an owner action or launch-authorization boundary recorded in the plan, a new material scope or architecture decision, or a failed check that requires an owner decision about risk or a waiver. Correct and rerun recoverable failures within the approved scope. Apply [Implementation Review Cadence and AFK Mode](#implementation-review-cadence-and-afk-mode) when selecting other work. After an owner checkpoint, continue within the same authorization if the decision still fits the recorded scope and conditions.

Use separate checkpoints for work outside the named scope, material changes to the approval conditions, final release-artifact approval, tags, and publication or upload. Stage entries follow [Stage Transition Preferences](#stage-transition-preferences). When the conditions for this packet cannot be met, state the material reason and use the normal approval lifecycle.

### Implementation Review Cadence and AFK Mode

In Project Setup, reuse the owner's saved implementation review cadence or ask for a choice alongside the stage transition preferences. Save it in local owner defaults when the owner authorizes reuse. The Implementation Plan packet records the effective choice, named issues and any project-specific override. For an older project, honor its approved packet and existing pauses. Resolve a missing preference when preparing the next packet.

| Owner review cadence | How to plan and run the authorized issues |
| --- | --- |
| **Each issue** | Pause after each issue's verification, independent review and applicable commit checkpoint, before starting the next. Agree on any campaign that would defer those checkpoints when planning it. |
| **Selected checkpoints** | Name the owner's chosen milestones in the packet. Continue between them and pause at each one. |
| **Blockers only** | Continue through eligible work in the named group. Ask when progress requires the owner or the group ends and more work needs authorization. |

During an active Implementation stage, **AFK mode**, or a clear equivalent such as "I'm going to sleep", authorizes the agent to work through every eligible issue in the approved Implementation Plan for that stage. Acknowledge it once and record the override in `project-status.md`. It supersedes earlier issue-group limits, packet sequencing and owner check-ins for that active Implementation, including instructions to report before starting another issue. Keep any narrower instruction the owner gives with or after activation. The saved review cadence still governs ordinary sessions. A [backward transition](#backward-transitions) temporarily changes the active stage while Implementation remains open. Keep AFK in effect through the correction and return.

At every checkpoint, retry recoverable failures and look across the whole plan for work that can proceed. Use the issue dependencies and evidence requirements to determine eligibility. An issue's position in a packet, even an explicitly ordered packet, is a scheduling choice unless the order protects a technical prerequisite, an evidence gate or an actual owner decision that the later work requires. Preserve approved campaign boundaries and keep independently worked changes and their evidence attributable to the right issue.

When an owner observation is due, finish the available agent checks, retain the exact build and evidence, and record the outstanding observation and how to resume it. Keep the issue **Blocked** on the owner if necessary, or **Awaiting Validation** when it meets the approved campaign criteria. For example, if issue 2 needs a feel check and issue 3 depends only on completed issue 1, start issue 3. If issue 3 requires the result of the feel check, hold it and look elsewhere. Only the owner can supply an owner observation. Required tests, independent reviews, issue completion criteria, material product decisions and external-action permissions still apply.

Continue until Implementation is complete or every remaining item has a specific unmet prerequisite. At that point report what is complete, what is waiting and the minimum owner action needed. AFK mode itself grants no authority for a later stage. Under the ordinary **Blockers only** cadence, apply the same recovery and dependency checks within the named authorization.

Keep a short AFK handoff in the existing ledger. Include consequential decisions made within delegated scope when a different choice would materially change a tradeoff or cause rework. Give the choice, reason and consequence. For unresolved decisions, give the affected work and a recommendation where possible. Leave routine implementation details in the issue record.

**I'm back** or **exit AFK mode** ends the override. Give a brief recap of completed work, the consequential choices the owner may want to revisit, and the decisions still needed. Ask only for outstanding owner actions. Restore the ordinary issue authorization and review cadence for subsequent work. Retain completed work and unresolved observations in the ledger. Also clear the override when Implementation ends or the cycle is parked or closed, and retain any outstanding recap for the owner's return. Restore AFK on a verified [resume of the same active work](#resuming-a-correction), including after a restart or a change of session. Start a new cycle or unrelated task with the ordinary preference.

For resumed work, provide a shorter briefing that states the active stage, current status, next action, expected output, and whether approval is needed before continuing.

Do not assume the owner remembers what a numbered stage means. Use the stage's plain-language name and practical purpose whenever transitioning.

## Validation Waivers

Validation checks must be explicit, but they must not be forced repeatedly after the project owner declines or marks them owner-managed.

When a validation check is skipped by owner decision, record it as an accepted limitation rather than treating it as a continuing blocker.

Use this format:

```text
Accepted limitation: <Validation name> was not performed by owner decision.
```

Examples:

```text
Accepted limitation: Test instance testing was not performed by owner decision.
Accepted limitation: External multiplayer testing was not performed by owner decision.
```

A validation waiver is valid only when:

- The check is owner-managed, explicitly declined, infeasible in the current environment, or intentionally deferred.
- The consequence is recorded where the stage keeps evidence.
- Any public-facing claim affected by the skipped validation is removed, softened, or marked as unverified.
- The project owner explicitly accepts the limitation.

After a waiver is accepted, later stages may reference it but should not repeatedly ask to perform the same check unless new evidence makes it release-blocking or the owner reopens it.

When a waiver or deferral moves an acceptance criterion to a later issue, carry it in three places in the same change: the receiving issue's Requirements list, its Acceptance Criteria, and the requirement's row in the plan's traceability table. Coverage read from the plan then names the issue that will really check it.

Do not use a waiver to hide a known defect, contradiction, failed check, or unverified claim that the public materials still rely on.

A dedicated-server check is expected by default and is not waivable as a matter of preference. Omit it only when the mod never loads server-side, and record that scope reason rather than an owner decision. See `guidelines/project-defaults.md`.

## Workflow Feedback Log

Create and maintain a project-specific feedback log at:

```text
workspace/documentation/workflow-feedback.md
```

Create it during Project Setup from:

```text
setup/workflow-feedback-template.md
```

Project Setup must create the file even when it initially contains no project feedback. Use it to record friction, corrections, and improvement ideas discovered while using the workflow on a specific mod. The objective is to give the project owner a concise artifact they can later apply in Process Maintenance mode or share with another agent outside the active mod project.

Record an entry when an interaction suggests that the workflow may need improvement, for example:

- The owner corrects a repeated agent assumption.
- A stage asks for information too early or too late.
- A default is wrong, unclear, too strict, or too loose.
- A document is redundant, missing, confusing, or too detailed.
- A stage pushes work that should be owner-managed.
- A validation, release, setup, or documentation step creates avoidable friction.
- The agent had to invent an exception that should become explicit workflow guidance.

Do not interrupt the active stage just to update this log unless the issue is blocking. Prefer updating it at natural checkpoints, such as after a correction, before stage approval, after an issue completes, or at the end of the session.

Before presenting a workflow for final approval:

- Review the project for repeated approvals, validation confusion, unnecessary rework, stale artifacts, owner corrections, and defaults that were overridden.
- Add concise feedback entries for material process lessons that are not already represented.
- Review test tooling using the [Test Tooling Retrospective](#test-tooling-retrospective).
- Do not delay workflow completion merely to invent feedback when none occurred.

Entries are observations, not approved process changes. This workflow does not update itself during mod development. Do not modify versioned workflow files during mod development because a feedback entry exists.

Each entry should include:

- Stable feedback ID
- Date
- Workflow and stage
- Status
- Severity
- Category
- Trigger
- Observed problem
- Suggested change
- Affected files or areas, if known
- Evidence or example, if useful
- Owner notes, if any

The mod-development agent only maintains the log. Process-repository changes must be handled separately from the active mod-development workflow, using Process Maintenance mode when the owner chooses to apply feedback.

### Test Tooling Retrospective

Use the test cards, campaign results, and workarounds already recorded for this workflow. In the final approval briefing, give the owner a short summary of worthwhile suggestions for each tool. Name the test or repeated manual step, link to its evidence, and explain what the proposed change would make easier to run or verify. Distinguish observed friction from an untested suggestion.

- **Agent Test Toolkit.** Identify manual setup, actions, or observations that a reusable Toolkit capability could automate. Check whether the Toolkit already supports it. Describe the smallest useful capability, the result it should expose, and any judgment the owner still needs to supply. Use the existing feedback artifact when available, following [Toolkit Feedback](agent-diagnostics-toolkit.md#toolkit-feedback).
- **Agent Structure Toolkit.** Only when the workflow or cycle had structure work: say whether it helped, was missing or was skipped, and why. Review its [feedback file](agent-structure-toolkit.md#feedback), and name the [building lessons](agent-structure-toolkit.md#building-lessons) that deserve a place in the shared list. Without structure work, record "not applicable" and create no file.
- **Dependency preparation and test profiles.** Identify missing inputs, repeated downloads, manual imports, lock or recovery problems and useful changes to the tested profile. Use measured transfer and staging figures when available. Discuss a specific pack only when it contributed evidence. Distinguish a campaign-specific change from a reusable improvement.

Record the suggestions or linked feedback IDs under End Of Workflow Retrospective in `workflow-feedback.md`. If a tool has no actionable suggestion or no relevant test evidence, say so briefly. Use the existing final approval checkpoint. Implementing or reporting a suggestion to another project requires separate authorization.

## Dependency Reference Registry

Maintain dependency source references, when any exist, at:

```text
workspace/documentation/dependency-references.md
```

Create it from:

```text
setup/artifact-templates/dependency-references.md
```

Use this registry only for dependency source repositories or local source references that support research, architecture, implementation, or compatibility decisions. Record:

- Dependency name
- Repository URL or local path
- Requested ref and resolved commit when available
- Version context
- Reason the reference is needed
- Stage, requirement, architecture decision, or issue it supports
- License and usage constraints
- Read-only boundary

Dependency references are not active project repositories. They must not be modified, committed to, pushed, vendored, or copied from without explicit owner approval and licensing review.

## Approval Lifecycle

For a previously authorized correction, [Backward Transitions](#backward-transitions) governs entry, delegated acceptance and resumption. Otherwise apply this lifecycle to stages and workflow-specific approval checkpoints, using [Stage Transition Preferences](#stage-transition-preferences) for ordinary stage boundaries:

1. Confirm that required prerequisites are approved.
2. Present the stage transition briefing and obtain explicit approval where required, or record the applicable standing transition authorization.
3. Mark the active item **In Progress**.
4. Perform only its defined work.
5. Create or update its draft artifacts using matching templates under `setup/artifact-templates/` when present.
6. Present the complete result. At an explicit checkpoint, mark it **Awaiting Approval** and include the next routed item's briefing when known. At an automatic boundary, record the completed checks and acceptance under the standing transition authorization.
7. Revise it in response to review.
8. Mark it **Approved** after the required explicit confirmation or permitted acceptance under standing transition authorization, recording which basis applies.
9. Continue only when the next item is authorized, through an explicit checkpoint or the applicable standing transition preference.

A generated artifact, successful check, manual publication action, or approval of a different action does not constitute approval. Automatic stage acceptance requires the recorded owner authorization and completed criteria above. Combined explicit checkpoints are valid only when the request and the owner's response clearly cover each combined item.

For Initial Development, the release-ready baseline may be prepared as a draft after Release Presentation work and artifact validation are complete but before the final approval response. The final checkpoint may then ask separately labeled approval for both Release Presentation and the Initial Development workflow in one owner response.

## Documentation Backup Checkpoints

For opted-in projects, run [Project Documentation Backup](../procedures/documentation-backup.md) after recording a stage or workflow-specific checkpoint approval and before a normal task or session handoff. A handoff may include unfinished drafts. If both triggers coincide, make one attempt. On resume, retry pending or interrupted backups. Read the approval and any owner restrictions at each trigger.

Keep backup results separate from project approval and implementation status. A pending backup is a handoff item and does not block mod development. These are agent actions at workflow boundaries. Abrupt termination may leave local edits pending until a later run.

## Ask Versus Decide

Ask the project owner when the answer could materially change:

- Scope, requirements, player-facing behavior, or exclusions
- Architecture, dependency choices, or compatibility targets
- Licensing, attribution, publication, or distribution claims
- Owner-managed responsibilities or external actions
- Public wording that affects expectations or support promises
- A commitment made in a previously approved artifact

Decide and record the decision when:

- A workflow default or owner default already applies.
- The choice is local, reversible, and low-risk.
- Existing approved artifacts answer the question.
- Inspection or research can answer it, under the limits below.
- The decision is an ordinary implementation detail within the approved architecture.

Do not turn defaults into repeated approval questions. Do not silently decide when a wrong assumption would require reworking approved scope, architecture, licensing, release materials, or owner responsibilities.

### Investigate Before Asking

Before asking the owner a question of fact, determine whether the answer already exists somewhere the agent can read.

Check, in rough order of cost:

- Approved project artifacts and the project glossary.
- The active mod's own source, configuration, and generated output.
- The template, loader, or framework source available in the workspace.
- Approved dependency source references, and the dependency's shipped assets, metadata, and public source.
- Logs and build output already produced by an earlier run.

Do not ask the owner to describe behavior the agent can read, to explain code present in the workspace, or to relay a dependency's documented API.

This applies to questions of **fact**. It does not apply to questions of preference, scope, acceptable risk, licensing, public wording, or ownership, which no amount of reading can settle. Investigation never converts an owner decision into an agent decision.

Two limits keep this honest:

- **Proportionate cost.** When investigation would be slow or unreliable relative to the value of the answer, ask instead and say what would have had to be inspected. One question is cheaper than a long unfocused search.
- **Strength of the answer.** Record how the answer was reached, using the evidence labels in `stages/7-implementation.md`. When investigation yields only an *inferred* answer and a wrong assumption would rework approved scope, architecture, licensing, or release materials, it remains an Ask. Present the finding and its uncertainty instead of acting on it.

When investigation settles the question, record the answer and where it came from rather than presenting it as an assumption.

## Backward Transitions

During an active mod-development workflow, return to the stage that owns a problem when evidence invalidates or materially challenges an approved artifact. In ordinary work and AFK mode, the existing authorization covers investigating the problem, correcting it within approved commitments and returning to the interrupted work. No owner prompt is due just for moving backward, accepting a verified correction or passing through previously authorized stages again. This rule takes precedence over ordinary stage entry and completion prompts, including **All** and **Selected**. Honor any narrower owner instruction.

### Decide what needs the owner

- **Correct automatically** when the approved decisions and evidence determine the answer or leave the implementation choice open. Examples include replacing an unsuitable Forge event while preserving timing and behavior, clarifying a requirement from an approved example, or splitting an authorized issue without changing its acceptance criteria or review obligations.
- **Ask about the changed commitment** when the correction would add a mandatory dependency, drop a feature, change behavior, defaults, API or architectural boundaries, alter compatibility, licensing or ownership, reduce validation, or require an unresolved preference or risk decision. Explain the evidence, options and recommendation. Pause only the dependent work. After the decision, apply it within its stated limits and continue the return automatically. Ask separately for any genuinely new work or permission still needed.
- **Keep other checkpoints intact.** This authority applies to stages already approved or accepted as carried forward for this workflow or cycle and to the authorized point of interruption. It cannot start a new workflow, enlarge a Change Cycle route beyond its approved scope, authorize first entry into an unapproved stage, amend Project Setup without its required approval, waive an owner action, or grant launch, Git or external permissions. First entry to Release Presentation, release approvals and closure keep their own rules. A stage skipped as inapplicable has no approval to inherit.

### Correct and return

1. Stop affected implementation. Record the evidence, earliest responsible stage, interrupted checkpoint and dependencies in the [return record](#resuming-a-correction) before editing. Give one short explanation of the problem, intended route and any owner decision needed. Do not conceal a conflict in a code workaround.
2. Mark the challenged stages and affected downstream stages **Needs Revision** in the stage table, including the interrupted stage while it is paused. Move only the stage being worked on to **In Progress**. Use issue statuses only in issue files. Preserve prior approvals, issue records and evidence as history. Identify any completed issues, tests, reviews, builds or public claims that can no longer be relied on.
3. Resolve the correction at the earliest affected stage. Follow the normal stage responsibilities, updating only affected artifacts in dependency order. Check the glossary, downstream contracts, plan, issue dependencies, acceptance criteria and validation coverage. Leave unaffected stages approved. For an issue split or reorder, map the original IDs to the resulting work and preserve every prerequisite, owner pause and review. Only work wholly covered by the original authorization inherits it.
4. Run the checks and independent reviews due at each revised stage. Once its completion criteria are met, record **Approved** with the date, revised artifact, evidence and basis `automatic return under <original authorization>`. Cite any new owner decision separately. Never represent delegated acceptance as personal review. If verification fails, correct and repeat it or record the specific blocker.
5. Restore the interrupted stage to **In Progress** at its saved checkpoint when its affected prerequisites are valid. A return does not approve or complete the interrupted stage. Restore the original issue scope, cadence and restrictions, including an active AFK override. Reopen affected implementation results in their issue files and repeat invalidated tests and reviews against the corrected build before counting them as complete. Preserve unaffected evidence with its rationale. Close the return record with the outcome and next action. The next new checkpoint uses the normal rules.

If an owner decision blocks the correction, record exactly what depends on it. Continue eligible independent work under its existing authority. Leave the unresolved stage **Needs Revision** or **Awaiting Approval** as applicable. Mark the dependent issue **Blocked** in its issue file. Keep the return record open and switch to the work that can proceed, with at most one stage and one issue **In Progress**. Return to the blocked step once resolved. In AFK mode collect the recommendation for the owner's return or when eligible work runs out.

### Resuming a correction

Keep a short, durable return record in the active section of `project-status.md`. Update it before leaving a stage, after each decision or verification, and before handoff. Include the following details.

- Workflow and cycle or baseline, artifact root, original authorization reference, interrupted stage, checkpoint and issue IDs.
- Evidence and affected artifacts, preserved commitments, affected work and next eligible action. Link issue files for status.
- Remaining route, last verified revision, invalidated evidence, checks and reviews still due, and any owner decision or restriction.
- Applicable cadence, AFK activation or exit and its scope, and the point to resume. Link the open record from `project-state.md` when refreshing that snapshot.

On every resume, including a new session, agent handoff, context compaction or computer restart, read the ledger before relying on the snapshot. Match the active project, cycle, authorizations, latest owner instructions, artifacts, repository and evidence. Restore an applicable return and AFK override without asking again. Continue at the first unfinished step. Reconcile partial edits and interrupted checks before trusting results. A restart alone neither ends nor expands authority.

If the record is missing or stale, reconstruct what the ledger, approved artifacts and actual decisions establish. Pause only what cannot be established. Never infer permission from a snapshot, elapsed time or a prior cycle. Respect revocations and scope changes. On parking, preserve progress for reconciliation under the workflow's resume rules and clear AFK. On closure, retain the record as history only.

For example, a server test disproves a Forge event assumption during Implementation. Research confirms a replacement that preserves the approved behavior. Record the research finding, carry the unchanged requirements forward and revise the affected architecture and plan. If a restart interrupts architecture review, resume that review under the same authority, then finish the plan correction and resume the issue. If the replacement instead requires a mandatory library, hold the dependent issue for that decision and continue eligible independent work.

### Bounded Backward-Revision Bundle

When a correction requires a new owner decision, one optional packet may cover that decision and its exact dependent revisions. Never require a packet for an automatic return.

The packet is eligible only when all of the following are true:

- The challenging evidence and earliest affected stage are known.
- The correction is one coherent, bounded decision rather than a collection of unrelated revisions.
- Every affected canonical artifact and dependent plan section is identified.
- The exact proposed changes are shown before approval, as a patch, replacement text, or equally precise revision summary.
- When the correction removes a feature or a term, the packet lists the search it ran for the removed term and for the plain words that describe it (not only setting or identifier names) over every approved document, the project glossary, the plan, the issues, and public copy, with each hit and its disposition: changed, kept with the reason, or historical record. Run the search again after applying the revisions, before accepting the corrected artifacts.
- When the correction changes a rule that existing code and tests carry out (an order, a threshold, a priority, a selection), the packet reports the result of the existing tests run against an uncommitted trial of the rule, reverted before the packet is shown, or names the tests not run and why. A rule the code cannot meet is found before the owner approves it, not after.
- No material scope, licensing, compatibility, ownership, public-promise, or unresolved preference decision remains hidden inside the correction.
- Existing implementation can remain intact while affected implementation remains stopped and outside the bundle.
- Applying the described artifact changes is reversible and does not change external state.

Request the owner's decision on the changed commitment and the exact amendments together when the owner can judge them as a unit. After approval verify the applied revisions against the packet, record acceptance and resume under [Correct and return](#correct-and-return).

State the exact included artifacts and action, and state that the packet excludes production-code changes, commits, pushes, tags, publication, uploads, destructive actions, external-service changes, unrelated artifact edits, and any implementation work not expressly named. Record the packet, owner response, applied artifact revisions, and verification of equivalence in `project-status.md` and the active cycle or plan record when one exists.

The bundle becomes invalid if applying the correction exposes a new material decision, changes more artifacts than presented, changes implementation scope, invalidates completed code, alters compatibility or public claims beyond the presented text, or cannot be applied materially as shown. Pause the affected work, reassess the additional impact and ask only for decisions outside the authorization.

Do not use this bundle merely because several approval prompts would be inconvenient. Use it when the owner can evaluate the complete correction as one decision without losing a meaningful review boundary.

## Artifact Locations

Canonical project documents always remain under:

```text
workspace/documentation/
```

They describe the current approved project state and include project setup, concept, feasibility, requirements, architecture, glossary, project initialization or baseline, and project status.

The selected workflow defines `<artifact-root>`:

- Initial Development: `workspace/documentation/`
- Existing Mod Assessment: `workspace/documentation/`
- Change Cycle: `workspace/documentation/cycles/<cycle-id>/`

Cycle directories contain only change-specific intake, plans, issues, evidence, summaries, release presentation, and release handoff. They must not contain full copies of canonical project documents.

Mod source, repository documentation, release assets, and build outputs belong in the nested mod repository.

## Artifact Rules

All reusable process artifacts are Markdown unless another format is explicitly required.

When a matching template exists under:

```text
setup/artifact-templates/
```

use it as the starting structure for new artifacts. Omit nonapplicable sections rather than filling them with placeholders.

Approved canonical artifacts are authoritative for project-specific decisions, but they are not immutable. Treat them as the current best approved understanding. Implementation, review, validation, and release work should follow them unless new evidence shows that a requirement, scope boundary, or architectural decision is wrong, harmful, incomplete, misleading, or would force avoidable tactical complexity in the approved change.

When new evidence challenges an approved artifact, use the backward-transition process instead of silently working around the problem. Reviewers may critique the approved requirements, architecture, or scope as well as the code; a valid critique should route to the owning stage for a documented revision under [Backward Transitions](#backward-transitions).

Later artifacts should reference stable requirement, architecture, glossary, or issue identifiers rather than copying full content. A cycle updates affected canonical documents and records only the change and traceability evidence in its own directory.

Omit nonapplicable sections and identify unresolved decisions explicitly. Never invent information to make an artifact appear complete.

## Change Control

A stage may refine only decisions it owns. Changes affecting an earlier stage follow the backward-transition procedure. Operational properties may override reusable defaults but may not silently override approved behavior, architecture, compatibility, licensing, vocabulary, or distribution decisions.
