# Project Initialization

## Purpose

Create a clean, independent final mod repository from the configured template and approved project artifacts. This stage prepares a verified baseline; it does not implement gameplay features.

## Main Question

> Is the independent project repository correctly initialized and ready for implementation planning?

## Required Input

- `setup/initialize-project.md`
- Every input declared by that procedure
- `guidelines/project-defaults.md`, including its Mixins and Mod Dependency Version Constraints sections
- `guidelines/agent-diagnostics-toolkit.md` when Project Setup selected the toolkit
- `guidelines/agent-structure-toolkit.md` when the mod creates or changes structures
- Approved prior-stage artifacts, including `workspace/documentation/requirements.md`

The preceding stages must be approved under `guidelines/process-control.md`. Missing repository and project identity values may enter this stage as deferred prerequisites.

## In Scope

- Execute the initialization procedure in `setup/initialize-project.md`
- Resolve missing repository URL, project directory name, mod ID, display name, public description, root package, and main class values before cloning or editing templates
- Present one project-identity freeze packet covering display name, mod ID, package, main class, repository slug, configuration filename when known, and artifact base name before template application
- Resolve and record the exact template revision
- Resolve missing root package and main class values using approved naming defaults when possible
- Create an independent local project repository
- Apply shared defaults and approved project values
- Apply the approved public mod description to appropriate initialization metadata or placeholders
- Configure the pinned Agent Diagnostics Toolkit as development-runtime only when selected and available, or record the exact deferred installation checkpoint
- Preserve required licensing and attribution
- Validate the initialized build and baseline artifact
- Verify that the owner, not only the agent environment, can run `git status` in the final repository or record an exact repository-specific remediation
- Review and create the first local commit under the routine Git policy
- Produce the initialization record

## Out of Scope

- Gameplay implementation
- Changes to approved requirements or architecture
- Speculative dependencies or infrastructure
- Final user-facing documentation or release assets
- Opening a pull request, uploading, or publishing
- Modifying the process repository or upstream template

## Desired AI Behavior

Act as a careful project initializer.

- Follow `setup/initialize-project.md` as the authoritative operational procedure.
- Inspect the fetched template rather than assuming its structure.
- Use approved artifacts for project-specific values and property files for configured defaults.
- When approved dependencies are present in the initialized baseline, keep the exact inspected artifact in build resolution and apply the canonical minimum-only policy to shipping metadata. A MixinBooter dependency declares the minimum from Mixins in `guidelines/project-defaults.md`, not the template's build version.
- Ask for missing repository or project identity values at the beginning of this stage.
- Explain that technical identity changes after initialization can require package moves, saved-data/configuration migration, repository renaming, and compatibility decisions.
- Do not treat missing repository URL, directory name, mod ID, description, root package, or main class as a reason to return to earlier design stages unless the missing value changes approved scope or behavior.
- Apply the approved naming defaults for root package and main class only after validating the source values.
- Ask before using non-obvious normalization or ambiguous generated names.
- Use the approved or newly approved public mod description for early metadata.
- Treat the description as initialization identity text, not as final release README or platform copy.
- Prefer `THIRD-PARTY-NOTICES.md` for retained template or upstream notices when the root `LICENSE` should identify the new project owner/license.
- Treat the template as disposable input and preserve repository independence.
- Stop and report incompatible inputs, failed checks, or unsafe repository state.
- Present initialization verification evidence and apply the routine Git policy in `guidelines/collaboration-guidelines.md` to the first local commit.
- Do not treat an agent-side successful Git command as proof that the owner's shell trusts or owns the repository.

## Output Artifact

Produce:

```text
workspace/documentation/project-initialization.md
```

Its required content is defined by `setup/initialize-project.md`.

## Completion Criteria

This stage is complete when:

- Missing repository and project identity values have been resolved, approved, and recorded.
- The complete project-identity freeze packet is approved before template application.
- The initialization procedure completes without an unresolved failure.
- The exact template repository, requested ref, and resolved commit are recorded.
- The final repository has independent Git metadata, the configured branch, and the correct origin.
- Owner-side `git status` succeeds, or the initialization record contains the exact repository path, observed ownership error, and owner-approved repository-specific remediation.
- Shared defaults, approved project values, licensing, attribution, and the approved public mod description are applied.
- Any initialized mod dependency metadata satisfies the canonical minimum-only policy, independently of exact development artifact resolution, and a MixinBooter minimum follows Mixins in `guidelines/project-defaults.md`, never higher than the version the target Cleanroom runtime reports.
- The approved root package and main class are applied.
- Selected Agent Diagnostics Toolkit configuration is development-only and excluded from the baseline distributable artifact, or its installation is explicitly deferred before the first dependent validation card.
- No unresolved functional template placeholder remains.
- Automatic publication is disabled.
- The initialized project builds and its baseline artifact is inspected.
- The first local commit is verified, created, and recorded under the applicable Git policy.
- Pushes, if due, follow the recorded cadence and routine Git policy.
- The project owner approves the stage.

Completion makes the initialized codebase available to Implementation Plan.
