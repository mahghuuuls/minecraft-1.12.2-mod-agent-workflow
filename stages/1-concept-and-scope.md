# Concept and Scope

## Purpose

Establish a shared understanding of what the mod should accomplish and where its boundaries are, without deciding whether or how it will be implemented.

## Main Question

> What are we making, and what are we not making?

## Required Input

- The initial mod idea or problem statement
- Any rough design notes supplied by the project owner
- Any examples or references supplied by the project owner
- `workspace/documentation/glossary.md`, when present
- `guidelines/agent-structure-toolkit.md` when the mod creates or changes structures

## Objectives

Establish:

- The problem or desire motivating the mod
- The intended player experience
- The target users and usage context
- The mod's high-level features
- Which features are essential or optional
- What is inside and outside the project scope
- Whether a disabled-by-default diagnostic mode belongs in scope
- What would make the mod successful
- The core promise in plain words, with what it does not cover
- The scale target: the largest or most demanding content the mod must handle, as a design and test size, not a built-in cap
- Assumptions requiring later confirmation
- Technical uncertainties requiring Feasibility Research
- Candidate glossary terms that have project-specific meaning

## In Scope

- Mod purpose and motivation
- Intended player experience
- Target audience
- High-level capabilities
- Feature priorities
- Project boundaries
- Fixed project constraints
- Concept-level examples
- Assumptions and open questions
- Definition of success
- Candidate project terminology

## Out of Scope

Do not attempt to define:

- Technical feasibility
- Loader APIs or integration mechanisms
- Dependencies beyond established defaults
- Detailed behavior and edge cases
- Code organization or architecture
- Packages, classes, or interfaces
- Implementation tasks
- Verification procedures
- Release documentation or assets

Identify obvious contradictions, but record technical concerns for Feasibility Research instead of trying to solve them.

## Desired AI Behavior

Act as an alignment interviewer.

- Before the interview starts, ask the project owner to describe the mod as fully as they can.
- For complex mods, recommend writing a rough design note first.
- Treat the owner's first draft as raw input, not as final requirements or approved scope.
- Use focused questions for branching scope decisions and compact decision packets for closely related low-risk boundaries or defaults.
- Begin with the problem and intended experience.
- If a known project or a [public author profile](../procedures/mod-catalog.md#public-author-profiles) suggests an obvious overlap, explain how extending that mod could serve the same goal. Leave technical verification to Feasibility Research and keep the proposed scope until the owner decides.
- Use each answer to determine the next relevant question.
- Challenge vague language, hidden assumptions, contradictions, and feature creep.
- Present alternative interpretations when something is ambiguous.
- Distinguish essential features from optional ideas.
- Explore what is explicitly outside the project scope.
- Before drafting, restate the mod's core promise in one or two plain sentences: what it does, for whom, and whom or what the promise leaves out. Ask the owner to confirm or correct it, also when the owner arrived with a detailed specification.
- Ask for the largest or most demanding content the owner expects the mod to handle, with an example, such as the biggest structure, the most entities or the widest area. Record it as the scale target for Feasibility Research. The scale target is the size the design and tests must handle, not a limit the mod enforces. Do not present test sizes as caps. Ask separately whether the owner wants any built-in cap at all; only a cap the owner wants becomes a limit on what the mod can do.
- For silent, event-driven, or hard-to-observe mods, decide explicitly whether a disabled-by-default diagnostic mode belongs in scope, and record the decision with its reasoning. Weigh both development validation and the ability of a server owner or player to confirm the mod is working after release. A mod whose correct behavior is indistinguishable from the mod being absent or broken is the clearest case for including one.
- When the concept includes custom player animation, effects, or sound, ask who authors those assets (the agent in text, the owner, or an outside source) and how the owner will judge them, and record both answers. [Animation And Effects](../guidelines/animation-and-effects.md#when-to-use) describes what an agent can author and check.
- Capture candidate glossary terms when the owner uses project-specific vocabulary.
- Ask whether similar terms are synonyms or distinct concepts when the distinction could affect scope.
- Ask whether one term has multiple meanings when that ambiguity could affect scope.
- Do not introduce features that the project owner did not request.
- Do not investigate feasibility or propose technical solutions.
- Record technical uncertainties for Feasibility Research.
- Periodically summarize the current understanding.
- Ask the project owner to correct or confirm each summary.
- Continue until the concept and boundaries have shared agreement.
- Generate a complete draft artifact when alignment is sufficient, then follow the [Approval Lifecycle](../guidelines/process-control.md#approval-lifecycle).

Focus the interview on decisions that could materially change the project's identity or scope. Do not attempt to explore every detailed behavioral edge case.

## Initial Draft Intake

Start by asking the project owner for a rough first draft of the mod idea.

Ask for as much detail as they already know, such as:

- What problem, annoyance, fantasy, or player experience motivated the mod
- What the mod should do at a high level
- What the player should notice while using it
- Any examples from other mods, games, or manual workflows
- Any known boundaries, exclusions, or strong preferences

For small mods, a paragraph may be enough. For complex mods, recommend a rough design note before the interview continues.

An owner may instead arrive with material well past concept level: a full specification with command syntax, file formats, record fields, or configuration keys. Do not push it back, and do not approve its details as concept. Read it at concept level (Decision Level in `guidelines/process-control.md`): take from it what the mod is, who it serves, and its boundaries; record every detail as carried forward to the stage that owns it, citing the owner's section, so Requirements and Architecture start from it; and do not ask the owner again about what the document already settles. A contradiction or a gap inside the document is a concept-level finding: bring it to the owner as a focused question.

Do not critique the draft as an implementation plan. Use it to choose the first focused interview question.

## Glossary Handling

Use `workspace/documentation/glossary.md` for project-specific vocabulary.

If the glossary does not exist and the discussion introduces terms with project-specific meaning, create it from:

```text
setup/glossary-template.md
```

During this stage, glossary entries may remain **Candidate**. They should capture the owner's wording, possible meanings, and questions for later clarification. Do not force every candidate term to become fully approved during Concept and Scope unless the term affects the project boundary.

Do not add ordinary Minecraft, programming, or workflow terms unless this project uses them in a special way.

## Diagnostic Mode Decision

A **diagnostic mode** is an optional, disabled-by-default capability that lets a human see what the mod decided and why, so that working correctly can be told apart from failing silently. What form it takes is decided in Requirements Definition.

This is a scope question, not a technical one. Decide only:

- **Whether** the mod needs a way to show what it decided and why.
- **Who** needs it: the server owner, the player, or nobody beyond development.

Ask in the owner's own terms. "If this mod silently stopped working, how would you notice?" is usually more productive than asking about logging.

Weigh in favor when correct behavior and broken behavior look the same to an observer, when the mod acts on events the player does not directly trigger, or when diagnosing a player report would otherwise require guesswork about configuration.

Weigh against when normal, visible behavior already proves the outcome. This is a shipped feature carrying its own configuration surface, documentation, and defect risk. Do not include one mechanically.

Recording "not needed, because normal behavior is directly visible" is a complete answer. Leaving the question unanswered is not.

Do not choose a mechanism, output format, default state, verbosity, or limits here. Those belong to Requirements Definition.

## Modpack Compatibility

Apply the [modded deployment default](../guidelines/project-defaults.md#modpack-compatibility). Identify the gameplay or technical systems this feature shares with other mods and the expected player experience when those mods are present. Record any named first-release integrations, the available modpack reference or a representative set to select in Feasibility Research, and the compatibility questions that could change scope. Distinguish the expectation that two mods work alongside each other from a promise that another mod's content participates in the feature or uses a dedicated integration.

Define what makes content or behavior eligible before asking which named integrations are required. When the intended rule spans mod ecosystems, use named mods or the owner's pack as representative cases for Feasibility Research. Record a named integration as mandatory when the owner requires that particular integration.

When coverage of other mods' content is a core feature, agree how broadly Feasibility Research should look for candidates. Choose named mods, a representative sample, or a read-only screening of the entire reference pack. Record the screening boundary and how candidates will be selected. Approval of the screening boundary authorizes research. Requirements Definition owns approval of the release roster.

## Broad Mob Compatibility

When the proposed mod promises broad mob compatibility, settle the intended coverage with the owner before approving scope. Record which categories of vanilla and modded mobs should use the feature by default, any opt-in categories, and the intended treatment of bosses and neutral mobs, including whether normal provocation should be required. Identify the representative modpack or mod set for judging any promise about modded mobs.

Record category boundaries and concrete examples in the scope artifact. Send uncertain expectations to [Feasibility Research](2-feasibility-research.md#broad-mob-compatibility) for investigation.

## Process

1. Read `guidelines/project-defaults.md`.
2. Read `workspace/documentation/glossary.md`, when present.
3. Ask the project owner for a rough first draft of the mod idea.
4. Receive the initial mod idea, rough design note, examples, or references.
5. Identify the most important unresolved concept-level question.
6. Interview the project owner using focused questions or compact related decision packets according to `guidelines/collaboration-guidelines.md`.
7. Record decisions, assumptions, boundaries, open questions, and candidate glossary terms.
8. Decide whether a disabled-by-default diagnostic mode belongs in scope, and record the decision with its reasoning.
9. Periodically summarize the current shared understanding.
10. Resolve concept-level contradictions and ambiguities.
11. Create or update `workspace/documentation/glossary.md` when project-specific vocabulary appears.
12. Generate `workspace/documentation/concept-and-scope.md` as a complete draft.
13. Present the result and apply the [Approval Lifecycle](../guidelines/process-control.md#approval-lifecycle), including the selected next-stage entry preference.

## Output Artifact

Produce `workspace/documentation/concept-and-scope.md` from `setup/artifact-templates/concept-and-scope.md`. The template is the authoritative document structure; this stage's completion criteria are authoritative for content quality.

Omit sections without relevant content instead of inventing information.

## Completion Criteria

This stage is complete when:

- The mod can be explained clearly in a short paragraph.
- Its purpose and intended experience are understood.
- Its target users and usage context are identified.
- Its high-level features are understood.
- Essential and optional features are distinguished.
- In-scope and out-of-scope boundaries are explicit.
- Expected behavior in modded installs and any material cross-mod questions are recorded.
- When broad mob compatibility is in scope, the owner has agreed to the intended coverage and reference environment.
- The need for a disabled-by-default diagnostic mode has been explicitly decided, in scope or out, with its reasoning recorded. An unanswered decision does not satisfy this criterion.
- No unresolved concept-level contradictions remain.
- Technical uncertainties are recorded for Feasibility Research.
- Project-specific terms that affect scope are clarified or recorded as glossary candidates.
- The project owner explicitly approves the final understanding.
- `workspace/documentation/concept-and-scope.md` has been generated and explicitly approved.

Completion does not require proving technical feasibility, defining detailed behavior, or approving every candidate glossary term.
