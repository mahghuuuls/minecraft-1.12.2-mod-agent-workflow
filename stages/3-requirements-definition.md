# Requirements Definition

## Purpose

Convert the approved concept into precise, observable, and testable behavior without defining how the code will implement it.

## Main Question

> Exactly how must the mod behave?

## Required Input

- `workspace/documentation/concept-and-scope.md`
- `workspace/documentation/feasibility-research.md`
- `workspace/documentation/glossary.md`, when present
- `guidelines/project-defaults.md`, including its Mod Dependency Version Constraints
- Any approved decisions produced from feasibility findings

## Objectives

Establish:

- A short public-facing mod description for early project identity, when enough information is known
- What triggers each feature
- What behavior each feature produces
- Conditions under which the behavior applies
- Rules, limits, boundaries, and exceptions
- Configuration options and their effects
- Client, server, and multiplayer behavior
- State persistence requirements
- Compatibility expectations
- Failure and invalid-state behavior
- Relevant performance expectations
- Testable acceptance criteria
- Explicitly excluded behavior
- Approved glossary terms that affect behavior, configuration, or user-facing wording

## In Scope

- Minimal public mod description for repository metadata and initialization, when enough information is known
- Functional requirements
- Observable behavior
- Feature rules and interactions
- Inputs, outputs, triggers, and conditions
- Boundaries and exceptions
- Configuration behavior
- Default values that affect users
- Client and dedicated-server behavior
- Multiplayer synchronization and authority
- Persistence across saves and restarts
- Permission and ownership rules
- Compatibility expectations
- Error and failure behavior
- Performance requirements
- Acceptance criteria
- Requirement priorities
- Consistent terminology and glossary updates

## Out of Scope

Do not attempt to define:

- Package or class structure
- Loader events or APIs
- Libraries or implementation mechanisms
- Algorithms or internal data structures
- Architecture or design patterns
- Exact method implementations
- Implementation tasks or ordering
- Test implementation details
- Production code
- Final release copy, mod-page copy, or marketing assets

Requirements describe externally meaningful behavior and constraints, not the internal solution.

## Desired AI Behavior

Act as a requirements analyst.

- Derive candidate requirements from the approved Concept and Scope.
- Respect constraints and limitations discovered during Feasibility Research.
- Read and use approved glossary terms when present.
- Promote candidate glossary terms to approved terms when they affect requirements and the owner confirms their meaning.
- Clarify terms before using them in requirements when ambiguity could change behavior, configuration, permissions, multiplayer behavior, persistence, or public wording.
- Create a short public-facing mod description before finalizing requirements when the mod identity is stable enough.
- If the description cannot be responsibly written yet, defer it to Project Initialization instead of blocking this stage.
- Keep the public description concise, accurate, and suitable for early repository metadata.
- Do not treat the public description as final release README or platform-page copy.
- Use focused questions for behavior that changes the route; present coherent groups of recommended low-risk rules, defaults, or edge-case decisions as reviewable decision packets.
- Examine each feature through its triggers, conditions, outcomes, boundaries, and exceptions.
- Challenge vague terms such as "nearby," "fast," "compatible," or "automatically."
- Present alternative interpretations when behavior is ambiguous.
- Investigate edge cases capable of materially changing expected behavior.
- Ask about retroactive behavior when features affect existing worlds, entities, or saved data.
- Ask about multiplayer authority, synchronization, and permissions when relevant.
- Ask what happens when configuration, dependencies, input, or state are invalid.
- Express required mod dependency compatibility as the verified minimum version or newer. Never approve an exact-only dependency version or an upper-bounded range, and do not describe permissive metadata as proof that untested future versions work.
- When the approved concept records a diagnostic mode in scope, define its default state, intended output, audience, and limits so it remains useful for validation without becoming normal gameplay noise. Cover what a manual check would otherwise have to infer, so later verification can rest on evidence rather than inference, and state the output's boundaries where high-frequency paths, privacy, or log volume are a concern.
- Distinguish required behavior from optional behavior.
- Avoid inventing requirements or expanding the approved scope.
- Avoid selecting technical solutions.
- Write requirements so their satisfaction can be objectively evaluated.
- Identify contradictions between requirements.
- Identify conflicts with project defaults or feasibility findings.
- Periodically summarize the current requirements and request corrections.
- Finalize the document under the [Approval Lifecycle](../guidelines/process-control.md#approval-lifecycle).

Focus questioning on meaningful behavior and risk. Do not exhaustively enumerate hypothetical edge cases without a plausible effect on the project.

## Public Mod Description

Define a minimal public-facing description when enough identity and behavior information is available. The description can be reused during Project Initialization for repository metadata, template placeholders, or early project identity.

The description should be:

- One or two short sentences.
- Understandable to a player or modpack author.
- Accurate to the approved concept and requirements.
- Stable enough for initialization, but not treated as final release copy.
- Free of internal implementation, workflow, testing, or validation details.

If the mod name, mod ID, or core behavior is still too unstable to write this accurately, record:

```text
Public mod description: Deferred to Project Initialization
Reason: <why it is not stable enough yet>
```

Use this description only as early identity text. Release Presentation owns final README, changelog, and platform-facing copy.

## Terminology and Glossary

Use `workspace/documentation/glossary.md` as the source of project-specific vocabulary.

During Requirements Definition:

- Resolve candidate glossary terms that affect required behavior.
- Add missing terms when a requirement depends on vocabulary with project-specific meaning.
- Mark terms **Approved** when the owner confirms their meaning or when the approved requirements depend on them.
- Keep requirement names, requirement text, acceptance criteria, configuration names, and public-description wording consistent with approved terms.
- Avoid using synonyms casually when the glossary has an approved preferred term.

If a term is still unresolved but does not materially affect behavior, record it as an unresolved non-blocking glossary question. If it affects behavior, do not approve the requirements until it is clarified.

## Usage Stories

When more than one kind of user or another mod takes part in a feature, such as an API, an integration or pack configuration, write one short story for each: the player, the modpack author, the server operator or the other mod, as applicable. Each story says:

- What happens by default, before anyone configures anything.
- Who makes each choice, and in which mod or file.
- What the others can still change or override, and what they cannot.

Show the owner the stories in plain words, with one concrete example, and get them confirmed or corrected before the detailed requirements are drafted. Do this even when the request came as a technical brief or from another project's agent, because its wording can hide who chooses. Record the confirmed stories under Actors And Usage Context in the requirements artifact and derive the requirements from them. In a Change Cycle, write stories only for the behavior that changes.

## Client and server version policy

When installation is required on both sides, decide explicitly whether different versions of this mod may connect. Recommend an exact match unless compatibility across versions has been established. Record the owner's decision and expected rejection message, including installed and required versions and which side needs updating. For intentional exceptions, define supported pairs, shared behavior and protocol constraints. Specify acceptance checks with matching versions and both newer-client and newer-server combinations, including allowed and rejected pairs where applicable. Decide dependency minimums and configuration synchronization separately.

## Modpack Compatibility

Turn the [compatibility findings](2-feasibility-research.md#modpack-compatibility) into observable requirements for each material interaction in scope. Define what must coexist, what other mods' entities or content must participate, and what named integrations must do. Include the relevant defaults, conditions, behavior when an optional partner is unavailable, and conflict behavior. Give each support promise acceptance criteria at its stated breadth.

For each integration with another mod, ask the owner how it must behave with later, untested builds of that mod, which the owner may never test or update for. Propose graceful degradation by default: the integration keeps working while it still fits the other mod's code, with a log warning that the build is untested, and only the part that no longer fits turns off, with a warning, without stopping the game or the rest of the mod. A rule that turns an integration off for every untested build is a limit on what the mod can do; ask it under `guidelines/collaboration-guidelines.md#questioning-and-decisions`.

## Broad Mob Compatibility

Turn the agreed coverage and [feasibility findings](2-feasibility-research.md#broad-mob-compatibility) into an approved release roster for each applicable vanilla or modded reference. Record stable entity identifiers, the reference versions and relevant configuration, and which mobs can use the feature by default or by opt-in. State any exclusions and special eligibility conditions, such as boss phases or neutral mobs after normal provocation.

Define what counts as a pass in the applicable combat states. For a claim such as “most,” record the eligible population, the minimum passing count, and how exclusions affect the count. Use the roster and pass conditions as the basis for implementation planning and validation.

## Requirement Quality

Each requirement should be:

- **Necessary:** Supports the approved concept.
- **Clear:** Has one reasonable interpretation.
- **Atomic:** Expresses one primary obligation.
- **Consistent:** Does not contradict another requirement.
- **Feasible:** Respects the accepted feasibility findings.
- **Observable:** Produces an outcome that can be evaluated.
- **Testable:** Has objective completion conditions.
- **Measurable by a named method:** A numeric performance or timing criterion names the measurement it will be judged by and that measurement's resolution, and its threshold is coarser than the resolution. `/forge tps` gives a running mean over 100 ticks with a within-session drift of about half a millisecond, so a criterion of 0.05 ms per tick cannot be met or failed by it; write the criterion as the comparison the method can resolve (idle against loaded, within the method's noise), or require a finer instrument in the Implementation Plan.
- **Stated in the game's own value:** A criterion that names a quantity the game itself owns (a vanilla count such as durability or hunger, a slot number, a tick value) states it as the value the game stores and names where that value was read (the 1.12.2 class and field or method, or the command output), so a later check compares the same number. A number shown to the player can be derived from the stored one and differ from it: a tooltip count is not the stored item damage, a slot's position on a screen is not its index, and seconds are not ticks. When the player-facing number is what matters, state both and how one follows from the other.
- **Implementation-independent:** Does not prescribe internal code structure.
- **Traceable:** Has an identifiable origin.

Use requirement priorities consistently:

- **MUST:** Required for the project to be accepted.
- **SHOULD:** Expected unless there is an approved reason to omit it.
- **MAY:** Optional behavior that is permitted but not required.

### Numeric Design Data

When requirements carry a table of tuning numbers (per-item values, dials, scores, weights), keep those numbers in one machine-readable file under `workspace/documentation/` (CSV or JSON), name that file in the requirements as the authority, and let every other view be rendered from it or point at it: requirement text, a scoring or balance document, a public balance page, and tests that assert defaults. Never hand-copy the table into a second document. A changed number changes the source file, and each derived view is regenerated or re-checked from it in the same change. State in the requirements which file is the source and how each derived view is produced.

### Custom Screens

For a screen the mod draws itself, a requirement says what the player can do there and what the player must be able to learn from it: which actions exist, what the player must be able to tell before and after each one, and which states must be told apart. It does not name boxes, buttons, text fields, or positions. The layout is a design decision made later under `guidelines/custom-screens.md`, so a layout change does not need a requirement revision.

Write "the player can tell which upgrade is installed in the machine before removing it", not "the screen has an upgrade display box and a Remove button".

For each player-facing rule, note what it will put on a screen (a button, a timer, a status, hover text), so the owner can weigh a niche rule against its screen cost before approving it.

## Requirement Format

Use stable identifiers such as `REQ-001`.

Each requirement should follow this structure:

```markdown
### REQ-001: Short Name

**Priority:** MUST  
**Source:** Related feature or project decision

**Requirement:**  
The mod must ...

**Acceptance Criteria:**

- Given ..., when ..., then ...
- Given ..., when ..., then ...

**Notes:**  
Relevant clarification, constraint, or dependency.
```

Notes should not prescribe implementation unless the detail is an established project constraint.

## Process

1. Read all required input documents.
2. Read `workspace/documentation/glossary.md`, when present.
3. Extract every approved high-level feature.
4. Draft the minimal public-facing mod description or record its deferral to Project Initialization.
5. Identify glossary terms that must be approved before requirements can be approved.
6. Identify the actors, triggers, states, and outcomes associated with each feature, and confirm the [usage stories](#usage-stories) with the owner when they apply.
7. Interview the project owner using focused questions or compact related decision packets according to `guidelines/collaboration-guidelines.md`.
8. Resolve behavioral ambiguities, terminology ambiguities, and contradictions.
9. Define rules, limits, exceptions, and failure behavior.
10. Define configuration, debug, multiplayer, persistence, and compatibility behavior where relevant, including minimum-only version requirements for required mod dependencies.
11. Convert agreed behavior into atomic requirements.
12. Assign stable identifiers and priorities.
13. Add objective acceptance criteria.
14. Check every requirement for clarity, consistency, feasibility, terminology, and testability.
15. Update `workspace/documentation/glossary.md` when requirements approve, refine, or deprecate project terms.
16. Trace requirements back to approved features.
17. Generate `workspace/documentation/requirements.md` as a complete draft.
18. Present the result and apply the [Approval Lifecycle](../guidelines/process-control.md#approval-lifecycle), including the selected next-stage entry preference.

## Output Artifact

Produce `workspace/documentation/requirements.md` from `setup/artifact-templates/requirements.md`. The template is the authoritative document structure; this stage's requirement format and completion criteria are authoritative for individual requirement quality.

Omit categories that do not apply rather than inventing requirements.

## Completion Criteria

This stage is complete when:

- The public mod description is approved or explicitly deferred to Project Initialization with a reason.
- Every approved high-level feature is represented by requirements.
- Every requirement has a stable identifier and priority.
- Required behavior is precise and observable.
- Meaningful boundaries and exceptions are defined.
- Relevant configuration, multiplayer, persistence, and failure behavior is covered.
- Material cross-mod behavior and its acceptance criteria are defined.
- Required mod dependencies use inclusive verified minimums with no upper bounds, and their acceptance criteria distinguish build-artifact pinning from shipping metadata.
- The owner has confirmed the [usage stories](#usage-stories) for each feature that needs them.
- Every required behavior has objective acceptance criteria.
- When broad mob compatibility is required, the release roster and its pass conditions are approved before Architecture Definition.
- Requirements use approved glossary terms consistently.
- Glossary terms that materially affect behavior are approved or revised.
- Requirements do not prescribe internal implementation.
- Requirements do not contradict each other.
- Requirements respect project defaults and feasibility findings.
- Every requirement is traceable to the approved concept or a documented constraint.
- No unresolved question remains that could materially change the requirements or architecture.
- The project owner explicitly approves the requirements.
- `workspace/documentation/requirements.md` has been generated and explicitly approved.

Completion does not require deciding how the requirements will be implemented, and it does not require final repository identity values.
