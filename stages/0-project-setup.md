# Project Setup

## Purpose

Prepare the process workspace, establish the project scenario, and guide the project owner through the operational decisions required to begin the correct workflow.

This stage is interactive onboarding. It does not define mod behavior, prove technical feasibility, initialize a final codebase, or implement features.

## Main Question

> Is the workspace sufficiently configured to begin the correct workflow, with later prerequisites understood and assigned?

## Required Input

- The project owner's initial request
- `guidelines/project-defaults.md`
- `guidelines/agent-diagnostics-toolkit.md`
- `guidelines/agent-structure-toolkit.md`, when the initial request names structures
- The [local owner defaults](../guidelines/process-control.md#local-owner-defaults), when available
- Owner-provided `owner-defaults.md` content supplied in chat, when present
- `setup/owner-defaults-template.md`
- `setup/workflow-feedback-template.md`
- `setup/template-defaults.properties`
- `setup/project.properties.example`
- `references/template-candidates.md`
- Existing `workspace/project.properties`, when present
- Existing workspace documents and repositories, when present

## Objectives

Establish:

- Whether the user is creating, assessing, or changing a mod
- The proposed workflow
- The current tool and workspace state
- Accessible development-runtime log locations, retention or rotation behavior, and any discovery that must wait until the runtime is initialized
- The project repository state or the stage by which it must exist
- Practical project identity values only when already known or immediately required
- Public documentation style and commit-message style
- Public-copy brevity, punctuation, AI-disclosure, and validation-note placement preferences
- Routine Git policy, any explicit owner restrictions, and preferred push cadence
- Client/server responsibility when the concept is known, or an explicit deferral to Concept and Scope / Feasibility Research when it is premature
- A provisional loader, compatible-runtime, and template choice for Initial Development
- The [packaged runtime and dependency choices](#test-instance), or an explicit waiver
- The availability of an owner-designated read-only modpack reference for compatibility research
- Default distribution destination or a known project-specific override, without researching publication mechanics
- Known dependency source repositories or owner-provided dependency references, only when already relevant
- Default release and validation ownership plus any owner-requested overrides
- Whether the optional Agent Diagnostics Toolkit should support owner-assisted development testing
- Whether the optional Agent Structure Toolkit should be used, when the initial request names structures
- The intended release handoff mode
- Deferred prerequisites and their deadlines
- A clear starting point requiring no README knowledge

## In Scope

- Explain the workspace and agent-guided process briefly
- Inspect existing configuration and repositories
- Check available Git and Java installations
- Discover accessible development-runtime logs and how current and rotated files are retained, or record when that discovery becomes possible
- Record IntelliJ IDEA availability or installation as a pending prerequisite
- Create required ignored runtime directories
- Create or update `workspace/documentation/project-state.md`
- Create `workspace/documentation/workflow-feedback.md` from its template when it does not exist
- Create or update `workspace/project.properties` when enough real values are known
- Record GitHub username, repository name, mod ID, display name, public description, root package, main class, and side/responsibility classification only when already known or required for the selected scenario
- Defer new-mod identity values that depend on the concept to Requirements Definition or Project Initialization instead of interviewing for them during onboarding
- Defer side/responsibility classification when the mod concept is not yet clear enough to answer it well
- Apply approved default naming conventions instead of asking the owner to invent Java naming patterns from scratch
- Record public documentation style and commit-message style
- Record recurring owner-specific public-copy preferences and Git policy/cadence under `guidelines/collaboration-guidelines.md`
- Explain the distinction between mod loader, compatible runtime, distribution platform, and installation side before asking about an override involving those concepts
- Apply owner and shared defaults for provisional loader/runtime/template/distribution choices; research alternatives during Project Setup only when an already-known hard constraint prevents using the default
- Record provisional loader, runtime, and template candidates or defer final validation to Feasibility Research
- Resolve the [packaged runtime](#test-instance) once and explain why the built JAR needs a separate check
- Record known dependency source repositories as optional references, or defer dependency-source decisions to Feasibility Research
- Create or update `workspace/documentation/dependency-references.md` when dependency source references are already approved or supplied
- Explain repository requirements for the selected scenario
- Record the default release and validation ownership matrix and collect only requested or necessary overrides; approval of the complete Project Setup artifact approves the resulting matrix
- Apply the saved Agent Diagnostics Toolkit preference or ask once when the preference is `Ask each project`; record artifact acquisition as deferred when necessary
- Record the intended release handoff mode
- Propose the applicable workflow
- Produce `workspace/documentation/project-setup.md`

## Out of Scope

Do not:

- Define features or detailed mod behavior
- Conclude that the concept is technically feasible
- Perform architecture design
- Clone or copy a template into the final project
- Initialize the final mod repository
- Modify existing mod source
- Create commits or push
- Create a GitHub repository or modify an external service without separate explicit authorization
- Clone dependency source repositories unless they are immediately needed and explicitly approved
- Require a new-mod repository before Concept and Scope begins
- Block Concept and Scope because the repository name, mod ID, display name, public description, root package, or main class is not final yet
- Research upload procedures, publication page setup, or external platform mechanics unless the owner explicitly assigns that work to the agent
- Write fake placeholder values into machine-readable configuration

## Desired AI Behavior

Act as an onboarding coordinator.

- Inspect before asking questions.
- Do not direct the user back to the README.
- Treat owner defaults supplied through chat or attachments as first-class setup input, not as a user placement error.
- When chat-provided owner defaults should persist across sessions, offer to save them in an owner-approved local defaults file.
- Read any saved [public author profiles](../procedures/mod-catalog.md#public-author-profiles) for later discovery. Keep reusable links in the local defaults and project-only overrides in the existing setup notes. Do not infer accounts from usernames, require a profile or add a setup question when none is supplied.
- When owner defaults approve shared documentation backups, use the verified mod ID for the folder when available. Follow [Project Documentation Backup](../procedures/documentation-backup.md#setup) for provisional IDs.
- Explain only the immediate setup decision.
- Use focused questions for branching setup constraints and compact decision packets for related defaults or overrides.
- Distinguish required-now values from prerequisites that may be deferred.
- Offer the configured default before researching alternatives.
- Propose conventional naming defaults and ask only when required values are missing, ambiguous, or overridden.
- Explain trade-offs when presenting template candidates.
- Record uncertainty instead of guessing.
- Preserve existing repositories and unrelated workspace content.
- Treat dependency source repositories as optional reference material, not as active project repositories.
- Treat owner-managed responsibilities as hard boundaries unless the owner explicitly changes them.
- Treat the Agent Diagnostics Toolkit as optional development-runtime tooling, not as a compile or shipping dependency.
- Present the setup result and proposed workflow for explicit approval.

## Scenario Classification

Classify exactly one scenario:

### New Mod

Use when no implementation or approved baseline exists.

- Propose Initial Development.
- Explain that an empty final GitHub repository is required during Project Initialization, not before Concept and Scope.
- Collect repository URL and directory name now only when the owner already has them.
- Otherwise record them as deferred values to resolve during Project Initialization before cloning begins.

### Existing Mod Assessment

Use when implementation or release history exists without an approved process baseline.

- Propose Existing Mod Assessment.
- Require the existing repository identity before assessment begins.
- Preserve its history and never apply the empty-repository rule.

### Change to an Approved Mod

Use when an approved baseline exists and another feature, fix, compatibility update, or refactor is requested.

- Propose Change Cycle.
- Confirm that the configured repository and baseline still identify the intended mod.
- Reuse approved setup unless operational configuration changed.

If evidence is insufficient to classify the scenario, ask rather than choosing silently.

## Environment Inspection

Inspect and record:

- Operating system
- Git availability and version
- Java availability and version
- IntelliJ IDEA availability when it can be determined
- Existing process-repository status
- Existing runtime directories
- Existing nested repositories
- Existing configuration and setup artifacts
- Existing development-runtime log locations, agent access, and observed retention or rotation behavior
- Whether the agent can execute the build tool itself, established by attempting it rather than by observing that it is installed, and by which launch path (direct, or through `tools/host-run`)
- Who launches the development client: the agent through `tools/host-run` (`guidelines/manual-validation.md`, Before The Session), or the owner. Offer the agent when the build already runs through `tools/host-run`; apply the owner's decision. Only for an isolated packaged route, run the [packaged input preflight](#test-instance).
- Other mod projects active on the same computer: other workflow checkouts, the agents working in them, the shared test instances they use, and the dedicated-server ports they recorded; then the port this project takes (Shared Machine in `guidelines/project-defaults.md`)
- The designated shared test instance only when that route applies: its path exists, its `mods` folder against the recorded template list, whether another project's lock note is present, and the version its runtime reports for `mixinbooter`, read from its newest log that entered a world, when one exists (Mixins in `guidelines/project-defaults.md`)

Project defaults define the intended environment. Missing tools may be installed later when they are not needed by the first stage, but record the stage by which each is required.

A tool being present and the agent being able to run it are different findings. Sandboxing, permissions, or missing operating-system facilities can prevent an agent from invoking an installed build tool. Determine this during setup by attempting one real invocation, and record the result alongside the owner's execution responsibilities. Discovering it during Implementation forces the verification approach to be rebuilt after issues have already been planned around a false assumption.

Attempt a task that compiles or tests, never a version or help command. A build tool typically reports its version from a single process while running real work in a forked one, so a version query can succeed in an environment where every actual build fails. Treat only a compiling or testing task as evidence.

When the attempt fails, capture the underlying error rather than concluding that the tool is unavailable. An environment lacking loopback networking, subprocess creation, or file watching produces a specific and recognizable failure, and recording it prevents the same diagnosis being repeated later in the project. Options such as disabling the build daemon are worth one attempt, but a forked worker process is normally unavoidable for compilation and testing.

When the direct attempt fails with a loopback or subprocess error, run the same task through `tools/host-run/host-run.cmd run` before concluding anything. The tool starts the command outside the agent's process tree, which is where such a restriction usually comes from, waits for it, and prints its output; read `tools/host-run/README.md` first. Record which launch path built the project, direct or `tools/host-run`, because every later build, test run, and release build in the project uses it. `guidelines/coding-standards.md`, Running Builds And Tests, owns the rule.

Explain the outcome to the owner when the agent cannot run the build by either path, following the environment-limitation rules in `guidelines/collaboration-guidelines.md`. The owner is about to take on every build and test in the project, so they need the cause, the attempted workarounds, and the resulting division of work before planning depends on it.

Inspect likely log locations directly when a development runtime already exists. Record the current-log path, any rotated or archived logs useful after a manual test, and whether the agent can read them from the shared workspace. If the runtime has not been initialized, record the expected location when known and make direct discovery a prerequisite before the first runtime validation packet. Do not ask the owner to copy logs that the agent can access directly.

Do not install software without explicit authorization.

## Practical Project Defaults

Record practical defaults early when the owner already knows them, but do not turn Project Setup into a product-definition interview or block the first design stages when a new mod is still unnamed.

Record when known; otherwise defer:

- GitHub username or repository owner
- Repository name, if known
- Final repository URL, if known
- Project directory name, if known
- Mod ID, if known
- Display name, if known
- Short public mod description, if known
- Preferred root package
- Preferred main mod class name
- Public documentation style
- Client/server responsibility
- Commit-message style, recorded from the fixed default unless the owner explicitly requests a different style

Use these defaults unless the owner overrides them:

| Decision | Default |
| --- | --- |
| Root package | `com.<github-owner>.<mod-id>` |
| Main mod class | `<PascalCaseDisplayName>Mod` |
| Public documentation style | `split-repository-and-player-facing` |
| Commit-message style | `repo-facing-no-workflow-issue-references` |

Root package rules:

- Use the GitHub owner and mod ID to propose `com.<github-owner>.<mod-id>`.
- Normalize package segments to valid lowercase Java identifiers.
- Ask before using a non-obvious normalization.
- Treat the proposed package as a recommendation, not a hard rule.
- Use an owner-approved override when provided.

Main class rules:

- Convert the display name to PascalCase and append `Mod`.
- The generated name must be a valid Java class identifier.
- Ask when the display name cannot be converted unambiguously.
- Treat the proposed class name as a recommendation, not a hard rule.
- Use an owner-approved override when provided.

Public documentation style rules:

- Default to `split-repository-and-player-facing`.
- For `split-repository-and-player-facing`, keep `README.md` repository-facing and prepare separate player/download-facing copy such as `MOD-PAGE.md` during Release Presentation.
- Assume repository README readers have basic repository and Gradle/modding literacy. Avoid obvious repository statements and basic build instructions unless the project has unusual steps.
- Do not put internal workflow details, implementation evidence, validation logs, or QA-style test reports in public documentation unless the owner explicitly selects a technical style or the detail affects normal player decisions.
- Use a single combined public document only when the owner explicitly chooses that structure.
- Record whether the owner prefers minimal or expanded player-facing copy, punctuation restrictions, custom AI-disclosure wording, and where unverified-validation notes may appear.
- Default player-facing copy to minimal. Do not add sections merely because a template offers them.

Git workflow preference rules:

- Apply the routine mod-repository Git policy in `guidelines/collaboration-guidelines.md`; carry its defaults into setup without asking the owner to approve them again.
- Record explicit owner restrictions and the preferred push cadence: each completed checkpoint, stage completion, or release-ready handoff.
- Existing workspaces may retain the old preference keys; interpret them under that guideline rather than rewriting approved artifacts just to rename fields.

Client/server responsibility values:

- `client-only`: functionality belongs only on the client.
- `client-first`: primary value is client-side, but compatibility or multiplayer behavior may need documentation or limited checks.
- `server-required`: the mod must be installed or enforced on a server for core behavior.

For a new mod whose concept is not known yet, do not force this classification during Project Setup. Record it as deferred. Concept and Scope should establish the intended behavior, and Feasibility Research should validate the runtime responsibility once the behavior is concrete enough.

Commit-message style rules are owned by the Commit Messages section of `guidelines/project-defaults.md`. Read them there rather than from a summary. They are an invariant default, so do not ask the owner to approve them during setup; ask only if the owner requests a different style, and record that request here.

When enough values are approved, write them to `workspace/project.properties`. When repository or identity values are missing, record them as deferred to Project Initialization rather than blocking earlier design stages.

Do not ask for a new mod's display name, public description, mod ID, package, or main class merely to complete Project Setup. Requirements Definition owns the stable short description, and Project Initialization must resolve only the identity values required to initialize the repository.

## Agent Diagnostics Toolkit

Follow `guidelines/agent-diagnostics-toolkit.md` when deciding whether the optional development tool will support owner-assisted runtime testing.

Use the saved owner preference when it says **Prefer** or **Do not use**. Ask during Project Setup when no preference exists or it says **Ask each project**. When the owner wants the answer reused across later mods, save it in their designated local defaults.

The reusable owner preference alone does not authorize a source clone, build-script mutation, or installation into an external modpack. During Project Setup, record the intended use and acquisition route. Approval of the complete setup may authorize read-only retrieval of the exact pinned public artifact as normal workspace preparation, but source checkout and external-environment installation keep their existing approval boundaries. Resolve and verify the artifact before the first validation card that depends on it. A later release follows [Changing The Pinned Version](../guidelines/agent-diagnostics-toolkit.md#changing-the-pinned-version).

Default recommendations:

- Prefer the toolkit for manual client, integrated-server, and dedicated-server checks when it is compatible.
- Use a pinned released JAR as development-runtime only.
- Do not clone its repository for every mod.
- Enable the safe disposable-world baseline only when the owner opts in.
- With `1.3.0` or later, enable the command inbox in the development runtimes and the agent-managed test instance, so the agent starts bundles itself; never in an external server, normal world, or modpack instance. With `1.4.0` or later, allow client actions (`client.allowActions`) in the same places, so the agent respawns, reconnects and closes screens itself. With `1.5.0` or later, also turn on the client request channel (`client.requestChannel`) and the inbox opening at the owner's own join (`inbox.openOnLocalJoin`) in the same places, so the agent creates or opens the test world, connects, and closes the game, with launch ownership taken from the selected runtime. With `1.7.0` or later, the same `client.allowActions` lets the agent make the player actions (clicks, holds, drops, the inventory, tooltips); on the development dedicated server, also turn on `inbox.localJoinOperator`, so the owner's join gets operator rights for the session without an `ops.json` entry. With `1.9.0` or later, the same keys cover the input and screen steps and the new request channel steps; also turn on `client.dismissTutorial` there, so the tutorial's hints never cover a test or a picture. With `1.10.0` or later, `client.hideChatHistory` is an owner choice for the same places, not a default (`guidelines/agent-diagnostics-toolkit.md`, Safe Baseline Environment). With `1.11.0` or later, the same keys cover hover, typing, a mod's config screen and the channel's new steps; a second player's game that a bundle drives through `client for` needs `client.allowActions` in its own configuration too (same guideline, Screens and Another Player's Client). With `1.12.0` or later, `inbox.serverInbox` is for the development dedicated server and isolated test servers only, when a card needs requests with no player online; never on a server others can write to (same guideline, Command Inbox). With `1.13.0` or later, keep the no-pause default (`client.noPauseOnLostFocus`) on, since the forced focus for a window in the back needs it; and for a Cleanroom runtime of 0.7.16 or later, pin `1.13.0` or later when a card uses queued keys or typing (same guideline, Player Input). With `1.14.0` or later, `client.allowActions` also allows recordings, the owner's own input included (the game tells the player when one starts, and typed text is never recorded); turn on `inbox.serverInboxSinglePlayer` only in test clients, when the mod can block the host's commands or a card needs a dead host (same guideline, Pictures And Recordings and Command Inbox). With `1.15.0` or later, turn on `client.leaveMouseAlone` in the same places, so a test game leaves the owner's mouse alone; turn it off only for a card about a mod that reads the real mouse itself (same guideline, Safe Baseline Environment). With `1.16.0` or later, leave `inbox.allowedCommands` empty unless a test needs another mod's command in the inbox; each name on it is the owner's choice (same guideline, Command Inbox). With `1.17.0` or later, the client request channel also gives the owner the F9 key that marks what they look at; leave `client.lookKey` at `auto` unless the project's mod itself uses F9 (same guideline, Asking The Owner In The Game).
- Keep operator join automation off in normal worlds, external multiplayer, and modpack instances unless separately authorized for that environment.
- Create the toolkit feedback artifact when use is selected.

Record a reason when the toolkit is available but deliberately not selected. Do not treat non-use as a validation waiver; the issue still needs another adequate evidence mechanism.

## Agent Structure Toolkit

When the initial request names structures that the mod will create or change, recommend the Agent Structure Toolkit and resolve its use under [When To Use It](../guidelines/agent-structure-toolkit.md#when-to-use-it). Apply a saved preference without asking again. Record the pinned artifact now or defer it to the first issue that builds a structure.

When the request names no structures, record "not applicable yet" and do not raise it. Concept and Scope, a Change Cycle or the Implementation Plan recommends it when structure work appears later.

## Test Instance

Before choosing the development template, resolve [Test Instance](../guidelines/project-defaults.md#test-instance). Development runs alone cannot establish packaged behavior. Read the approved setup first, then applicable saved preferences. Preserve an existing selection or waiver until an approved amendment. Never merge a fresh template over an older project. A legacy template name, cache path or reference pack alone establishes no selection. Resolve conflicts before accessing an instance.

For fresh setup recommend `test_runtime_route=isolated`. Leave the shared instance fields empty. Use the [read-only settings check](../setup/manual-workspace-setup.md#packaged-test-settings) to check proposed properties. It cannot approve access or infer decisions from a document. Record the runtime, baseline, launch owner, controls and evidence location in the setup artifact. Save reusable decisions only at the authorized scope.

Apply the [mod catalog setup check](../procedures/mod-catalog.md#choose-the-scope) to the proposed route and include its findings in the same setup decision.

For an isolated runtime choose how to prepare dependencies. Offer these options together with the runtime decision. The properties describe the selection. The agent translates the approved choice into procedure and CLI inputs.

| dependency_manager | Preparation | dependency_cache_root |
| --- | --- | --- |
| off | Use the existing direct importer with approved inputs. This is the default and the path for older direct profiles. | Empty |
| local | Opt into managed preparation inside this checkout only. | Empty |
| shared | Opt into managed preparation with verified public files reusable by authorized projects on this machine. | Explicit user-local directory outside project, instance and reference trees |

Start with `dependency_acquisition=offline`. For managed preparation offer `approved-public` only under an applicable recorded decision. Present the inherited permissions, participating projects, exact public source and file scope including eligible transitive files, expiry and restrictions. Ask together about exceptions. Keep private builds project-local unless the owner separately approves an exact grant to named projects. A new version, path or public policy cannot broaden that grant.

**Packaged input preflight.** Skip this check for a shared launcher or waiver. For both direct and managed isolated profiles, record [EULA acceptance](#local-test-server-eula) and Toolkit action authorization before preparation, even for client-only tests. Both paths prepare the server files too. If either permission is missing, leave preparation pending. Check [isolated validation](../procedures/isolated-cleanroom-validation.md) for installed Java, legitimate game inputs and assets, CPython, permissions and the selected runtime. Check the [supported recipes](../tools/dependency-manager/recipes.json) for managed profiles. Start from a minimal profile, plan offline and identify missing files, manual steps and any separate installer decision now. For managed copies of nested build outputs or workspace fixtures, include [private staging](../procedures/isolated-cleanroom-validation.md#private-staging) in this decision. Defer project-specific inputs until known. Include exact sources, file identities and sizes when known in the same decision. A missing cache is a provisioning question. Do not request a launcher pack, scan instance directories or require a CurseForge key for routine checks. If prerequisites remain unavailable, keep the gap visible and offer the direct route with verified inputs or an explicitly chosen fallback. Separate these decisions from EULA acceptance, launches, Toolkit actions and desktop control.

For an explicit `shared-launcher` choice use the [shared baseline procedure](../guidelines/project-defaults.md#shared-launcher-test-instances). For a new instance have the owner launch the installed pack and join a disposable world before adding any project mods. Read the reported `mixinbooter` version from the join log using [Mixins](../guidelines/project-defaults.md#mixins). Record the launcher, instance name and path, pack and installed version, and baseline mod list in `project-setup.md`. If the owner declines packaged runtime validation entirely, record `waived` and its reason once. Selecting an isolated runtime is not a waiver.

## Local Test Server EULA

Read the [saved EULA decision](../guidelines/project-defaults.md#local-test-server-eula) from the local owner defaults and carry forward applicable acceptance. Before any planned local server preparation, including isolated client tests that also stage `server/eula.txt`, resolve any missing acceptance. Give the owner the EULA link and ask whether they accept it for the intended scope. Ask separately about reuse. Save a reusable decision in shared local defaults only when authorized. If no such preparation is planned, a pending decision can wait until the first need. Launch and Toolkit permissions remain separate.

## Modpack Reference

Check Project Setup and the local owner defaults for the owner's decision about a [read-only modpack reference](../guidelines/project-defaults.md#read-only-modpack-references). Reuse an available saved reference without asking again unless the project has an explicit override. If there is no applicable decision, ask whether the owner has a Minecraft 1.12.2 modpack the project can use as a read-only reference and ask for its instance directory if available. Explain that the reference helps the project identify relevant mods and potential conflicts. Ask alongside the test-instance decision when convenient.

When the owner supplies a reference that is new to their defaults, offer in the same decision to save it for future projects or use it for the current project only. If the owner approves reuse, save the pack name and absolute directory in the Modpack Reference section of their shared local `owner-defaults.md`, following [Local Owner Defaults](../guidelines/process-control.md#local-owner-defaults). If the shared file's location is unknown, resolve it in the same decision. Reuse of the saved reference carries its read-only boundary.

Record the pack name and directory and any readily available version or runtime in the setup artifact. If the owner declines or the directory is unavailable, record that result and use the representative-mod fallback when planning compatibility. Resolve this as an optional reference independently of the agent-managed test instance.

## Template Guidance

For Initial Development:

1. Read `references/template-candidates.md`.
2. Record Cleanroom as the compatible runtime. The workflow targets Cleanroom only, except for a development tool that also needs standard Forge (Runtime Compatibility in `guidelines/project-defaults.md`); the artifact remains a Forge artifact, and the development runtimes remain standard Forge. Do not ask about standard-Forge-only or dual-runtime support.
3. Ask whether Java, Kotlin, or Scala is intended.
4. For a new mod, default Mixins, coremods, access transformers, shading, and advanced automation to deferred Feasibility Research. Do not ask the owner to predict these mechanisms before Concept and Scope defines the behavior.
5. Ask about an advanced build capability during Project Setup only when the owner has already supplied a hard technical constraint or inspected existing-project evidence makes the capability unavoidable.
6. Inspect the current candidate repositories and primary documentation.
7. Present a concise comparison and recommendation based on required-now constraints; do not make a provisional template depend on speculative advanced capabilities.
8. Record the provisional repository, ref, compatibility target, deferred capability questions, trade-offs, and evidence.
9. Store approved project-specific values in `workspace/project.properties`.

Use these terms consistently:

- **Loader:** the mod-loading platform whose APIs and metadata the artifact uses, such as Forge.
- **Compatible runtime:** the environment expected to run that loader artifact. In this workflow it is Cleanroom, which runs Forge artifacts; standard Forge is only the development runtime.
- **Distribution platform:** a place where the owner may publish the artifact, such as CurseForge; it is not a mod loader.
- **Installation side:** whether the completed behavior requires installation on the client, dedicated server, or both; defer this until the concept is understood when necessary.

Use this recommendation order unless inspected evidence or project constraints justify another choice:

1. **ForgeDevEnv:** recommended default; it builds the Forge artifact that Cleanroom runs, with standard Forge development runtimes.
2. **CleanroomModTemplate:** specialized choice for a mod that needs Cleanroom-native APIs or Java 25-only behavior.
3. **GregTechCEu Buildscripts:** advanced choice for projects that need its managed build and automation.
4. **TemplateDevEnvKt:** language-specific alternative for Kotlin.
5. **Another researched candidate:** only when the maintained shortlist does not fit.

Do not select CleanroomModTemplate merely because the runtime target is Cleanroom; every mod here targets Cleanroom. A conventional Forge artifact from ForgeDevEnv runs there and keeps the standard Forge development runtimes; CleanroomModTemplate is appropriate when Cleanroom-native APIs or Java 25-only behavior is intentional.

Do not recommend archived, unlicensed, experimental, or multiversion templates without explaining their risk and proving that they support the approved Minecraft 1.12.2 target.

Template choice remains provisional until Feasibility Research validates it. Do not clone or prototype templates during this stage.

Inspecting whether a candidate supports an advanced capability is not the same as deciding that the project needs it. For a new mod, record those capability decisions as deferred to Feasibility Research unless a known constraint already requires one.

Existing Mod Assessment and Change Cycle begin from the existing loader and build system, but Stage 0 must still record supported runtimes and intended distribution platforms.

## Release Ownership Matrix

Record an ownership matrix before approving Project Setup. This matrix defines which release-related responsibilities are agent-managed, owner-managed, shared, or deferred.

Use these owner values:

- **Agent:** The agent may perform the work within the approved workflow.
- **Owner:** The project owner performs the work. The agent may record the decision and provide only specifically requested help.
- **Shared:** The agent prepares material, but the owner performs final selection, execution, or external action.
- **Deferred:** The responsibility is intentionally postponed. Record the stage or condition that will revisit it.

Start from these defaults unless the owner changes them:

| Area | Default Owner | Default Notes |
| --- | --- | --- |
| README | Agent | Prepare concise repository-facing documentation unless another documentation style is approved. |
| Mod page or distribution-page copy | Agent | Prepare concise player/download-facing copy such as `MOD-PAGE.md` unless owner-managed or deferred. |
| Repository `CHANGELOG.md` | Agent | Preserve useful release history, including concise technical notes when they help players, pack authors, or maintainers. |
| Distribution-platform release changelog | Agent | Prepare short paste-ready text containing only player-noticeable changes; first public releases default to `Initial release`. |
| Icon | Shared | Use the [release ownership default](../guidelines/project-defaults.md#release-ownership). Record any supplied final art, request to handle all artwork personally, or explicit deferral. An owner who wants to select the icon can select from the agent's preview. |
| Screenshots | Resolve at setup | Apply the owner's choice first. With no stated preference, select agent capture when launch and capture are authorized on a suitable runtime, otherwise owner capture. Record one of the [four screenshot paths](8-release-presentation.md#screenshot-paths) and its resolved property value. |
| CurseForge upload | Owner | Do not research upload mechanics, publication page setup, or final platform field choices unless explicitly assigned. |
| Release JAR generation | Agent | Generate or identify the normal release artifact when later stages require a release handoff. |
| Final publication verification | Agent | Verify approved local handoff information by default; external publication checks require owner-provided context or explicit approval. |
| Dedicated server testing | Agent where executable; owner for remaining observations | Expected by default for any mod that loads on a server. Use the selected development server or isolated packaged server. Run accessible checks through console/Toolkit and inspect evidence; ask the owner only for observations requiring them. Omit only for a mod that never loads server-side, with the reason recorded. |
| Test instance testing | Agent for the approved isolated route; recorded launch owner for a shared instance | Expected by default: the packaged JAR on Cleanroom. Prepare the selected profile, run accessible checks and preserve evidence under the applicable runtime procedure. Use owner-assisted cards for the remaining observations. Omit only with a recorded waiver. |
| External multiplayer testing | Owner | Do not attempt, research, or repeatedly request external multiplayer validation unless explicitly assigned. |

For `release_owner_screenshots`, record `agent` for agent capture, `owner` for owner capture, `shared` for help preparing owner captures, or `deferred`. A saved “Ask each project” or a preference that requires unavailable permissions needs a setup decision. An existing approved project value still applies until the owner changes it. Screenshot selection grants no additional launch, Toolkit, or desktop access.

Apply the defaults directly and summarize them as one decision packet. Ask only what the owner wants to override or what project evidence makes ambiguous. Do not ask every row separately. Approval of the complete Project Setup artifact approves the recorded defaults and overrides; a separate matrix approval is unnecessary.

Dedicated-server, test-instance, and external-multiplayer testing are validation ownership decisions rather than publication assets. Keep them visibly separated from README, mod-page, icon, screenshot, upload, and artifact-generation responsibilities when presenting the matrix.

Record the approved matrix in `workspace/documentation/project-setup.md`. Later stages must follow it. If a later stage needs to perform owner-managed work, stop and ask the owner to revise the matrix or approve a one-time exception.

Record equivalent machine-readable fields in `workspace/project.properties` when configuration is written. Use `release_handoff_mode` to record the intended handoff mode used by Release Presentation.

## Project Configuration

Use:

```text
workspace/project.properties
```

Only write values that are known and approved.

Relevant values may include:

- `github_username`
- `repository_name`
- `project_repository_url`
- `project_directory_name`
- `mod_id`
- `display_name`
- `public_mod_description`
- `root_package`
- `main_class`
- `mod_authors`
- `minecraft_username`
- `mod_loader`
- `supported_runtimes`
- `distribution_platforms`
- `mod_runtime_role`
- `template_repository_url`
- `template_repository_ref`
- `public_documentation_style`
- `commit_message_style`
- `routine_git_policy`
- `preferred_push_cadence`
- `release_handoff_mode`
- `test_runtime_route`
- `dependency_manager`
- `dependency_cache_root`
- `dependency_acquisition`
- `test_instance_path`
- `test_instance_template`
- `release_owner_readme`
- `release_owner_mod_page`
- `release_owner_changelog`
- `release_owner_platform_changelog`
- `release_owner_icon`
- `release_owner_screenshots`
- `release_owner_curseforge_upload`
- `release_owner_release_jar_generation`
- `release_owner_final_publication_verification`
- `release_owner_dedicated_server_testing`
- `release_owner_test_instance_testing`
- `release_owner_external_multiplayer_testing`
- `agent_diagnostics_toolkit_use`
- `agent_diagnostics_toolkit_version`
- `agent_diagnostics_toolkit_acquisition`
- `agent_diagnostics_toolkit_safe_baseline`
- `agent_diagnostics_toolkit_client_defaults`
- `agent_diagnostics_toolkit_join_automation`
- `agent_diagnostics_toolkit_inbox`
- `preferred_development_java_version`
- `target_java_version`
- `project_default_branch`
- `use_modern_java_syntax`
- `license`

Preserve `minecraft_username` exactly as approved, including letter casing. When the name is a real account's name, ask for it in that account's own casing, for example as a launcher profile or an earlier game log shows it: with another casing the development client can log in under either one from launch to launch, so the integrated server reads a different player record each time. When an existing integrated-server test world or player record will be reused, compare the configured name with the established runtime identity before planning reconnect or persistence checks; do not silently normalize the value.

Shared defaults remain in `setup/template-defaults.properties`. Do not edit shared defaults during mod development.

If a new mod's repository, directory name, mod ID, display name, public description, root package, or main class is deferred, do not create an invalid properties file merely to complete the stage. Record the missing values and that Project Initialization must resolve them before cloning.

## Stage Transition Preferences

Early in setup, apply [Stage Transition Preferences](../guidelines/process-control.md#stage-transition-preferences). Read the saved choice before asking. If no choice exists, ask which stage entries require approval, recommend all entries for first-time users, and explain the automatic-progression option in plain language. Record the chosen stage names, authorization date and source, project overrides, and whether the owner wants the preference saved for future projects.

Record the [optional Workflow Changes offer](../guidelines/process-control.md#optional-post-closure-workflow-changes) for a separate exchange after handoff only when the owner opts in. Show the resolved preference in the setup approval packet.

Include the [implementation review cadence](../guidelines/process-control.md#implementation-review-cadence-and-afk-mode) in the same setup briefing.

## Process

1. Read the shared defaults and inspect the workspace.
2. Explain that setup can be completed interactively and resolve the stage-entry approval preference above.
3. Identify the scenario.
4. Inspect available environment tools and repositories.
5. Discover accessible current and rotated development logs, or record when runtime initialization must complete that discovery.
6. Resolve known repository configuration without requiring a final new-mod repository before Concept and Scope.
7. Collect or defer practical project defaults.
8. Resolve the [packaged runtime](#test-instance) and offer the independent [read-only modpack reference](#modpack-reference).
9. Apply or provisionally defer loader, runtime, template, and distribution defaults; ask only about known constraints or requested overrides.
10. Record the release and validation ownership defaults and collect only necessary overrides, including the [local test-server EULA decision](#local-test-server-eula).
11. Resolve the Agent Diagnostics Toolkit preference and record any deferred artifact verification.
12. Record public-copy, Git workflow, and stage-transition preferences, including any owner-approved reuse and optional Workflow Changes offer.
13. Create the workflow feedback log when it does not exist.
14. Create the Agent Diagnostics Toolkit feedback log when use is selected.
15. Write only approved known operational values.
16. Record deferred prerequisites and the stage by which each is required.
17. Propose the applicable workflow.
18. Produce the setup artifact.
19. Present the artifact and workflow selection for separate explicit approval.

## Output Artifact

Produce:

```text
workspace/documentation/project-setup.md
```

Start from `setup/artifact-templates/project-setup.md`. The template is the authoritative document structure; omit nonapplicable sections and use this stage's completion criteria to judge content quality.

Also create or update:

```text
workspace/documentation/project-state.md
```

Create when absent:

```text
workspace/documentation/workflow-feedback.md
```

Start it from `setup/workflow-feedback-template.md`.

When Agent Diagnostics Toolkit use is selected, create when absent:

```text
workspace/documentation/agent-diagnostics-toolkit-feedback.md
```

Start it from `setup/agent-diagnostics-toolkit-feedback-template.md`.

When dependency source references are already approved or supplied, create or update:

```text
workspace/documentation/dependency-references.md
```

Do not include credentials or secrets.

## Completion Criteria

This stage is complete when:

- The scenario is supported by inspected evidence and owner confirmation.
- The proposed workflow is explicit.
- Required-now operational values are configured.
- Unknown repository and project identity values are either recorded or deferred to Project Initialization.
- Future prerequisites have explicit deadlines.
- The loader, runtime, template, and distribution decisions are recorded or legitimately deferred/not applicable.
- The packaged test route is recorded with its isolated profile or shared-instance baseline, launch/control ownership and evidence paths, or declined with the recorded waiver.
- The dependency preparation choice, acquisition scope, opt-in evidence and remaining input gaps are recorded where applicable.
- The decision on an owner modpack reference is recorded, and any approved reuse preference is saved.
- Accessible development-log paths and retention or rotation behavior are recorded, or discovery is explicitly due after runtime initialization and before the first runtime validation packet.
- Whether the agent can execute the build tool is recorded as an attempted result, or explicitly due before the first issue that depends on a build.
- Known dependency source references are recorded or explicitly deferred when relevant.
- Agent Diagnostics Toolkit use is selected or declined, and any required artifact verification has a due checkpoint.
- When toolkit use is selected, its feedback artifact exists and development-only dependency boundary is recorded.
- The release ownership matrix is recorded and approved.
- The release handoff mode is recorded or intentionally deferred.
- Public-copy and Git workflow preferences are recorded or explicitly left at their defaults.
- `workflow-feedback.md` exists and is ready to receive project-specific feedback.
- No unresolved blocker prevents the selected workflow's first stage.
- `project-setup.md` is approved.
- `project-state.md` summarizes the approved setup and next required action.
- The project owner separately approves the proposed workflow.

Completion permits the selected workflow to begin. It does not approve any development stage.
