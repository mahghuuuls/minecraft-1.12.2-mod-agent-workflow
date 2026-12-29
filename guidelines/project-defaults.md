# Project Defaults

These defaults apply to every mod unless an approved project-specific decision overrides them. A section marked as an invariant is not project-overridable.

`setup/template-defaults.properties` is the authoritative source for machine-readable shared preferences. Project identity, loader, compatible runtimes, distribution targets, release ownership, and template selection belong in `workspace/project.properties` and approved project documents.

## Fixed Scope

- Target Minecraft 1.12.2.
- Use the selected loader and compatible runtimes approved during Project Setup and Feasibility Research.
- Do not assume Forge, Cleanroom, LiteLoader, or another loader applies until selected.
- Use loader-specific APIs, metadata, build tooling, and lifecycle rules only when applicable to the selected project.
- Do not change Minecraft version or loader during implementation without returning to the stages that own those decisions.

## Template and Build Tooling

- Project Setup selects a provisional loader and template; Feasibility Research validates them.
- Initialization uses the approved template repository and exact ref recorded in project configuration.
- Use the build tools and wrapper supplied by the approved template or existing project.
- Do not upgrade or replace build components without an approved project-specific reason.
- Record the exact fetched template commit during Initialization.

## Canonical Release Artifact Location

This policy is an invariant. A mod project must not override it through Project Setup, owner defaults, release ownership, or a custom evidence location.

- The canonical owner-upload source is the normal distributable mod JAR under `<mod-repository>/build/libs/`.
- An agent-managed release build or release revalidation must begin from the approved clean source revision and use the approved clean build command. After validation, the exact upload-ready JAR must remain in `build/libs`; do not move the only copy into a workspace evidence directory.
- `build/libs` may contain auxiliary outputs such as sources or Javadoc JARs when the approved build produces them, but exactly one normal distributable JAR must be identified as upload-ready. A clean release build must remove stale normal distributable JARs from older versions.
- "Latest" means the artifact built and validated from the currently approved release version and source revision. Never select a JAR by modification time or filename alone.
- Evidence packs, release validation directories, and other retained locations may contain byte-identical copies. They are evidence copies, not the canonical upload source. Before rebuilding an approved release, follow [Revalidate Release](../procedures/revalidate-release.md) to preserve the approved bytes and isolate the rebuild.
- `release-handoff.md` must record the canonical `build/libs` path, filename, size, and checksum. Immediately before owner upload, verify that the file still exists at that path and matches the handoff checksum.
- A later development or release build may replace transient contents under `build/libs`. After any later build or source change, do not call an artifact upload-ready until Release Presentation or `procedures/revalidate-release.md` has validated the current `build/libs` artifact again.

## Local Test Server EULA

Project Setup records the owner's acceptance of the [Minecraft EULA](https://www.minecraft.net/en-us/eula) for local test servers and whether the agent may apply that acceptance across future Minecraft 1.12.2 mod projects. Reuse an explicit saved acceptance within its recorded scope. The agent may write `eula=true` when preparing a covered server, including a new disposable instance.

Keep the owner's decision, date, EULA link, and scope in the local owner defaults when reuse is approved. Apply a later restriction or withdrawal immediately. Ask again only when acceptance is missing, the proposed use is outside its scope, or a known change to the terms requires a new owner decision. A new project or test directory alone does not require another acceptance.

## Modpack Compatibility

Assume players will install the mod alongside other Minecraft 1.12.2 mods. Every project considers how its features interact with other mods that use or change the same game systems. Scale research and verification to the contact points, likely conflicts, and approved support claims.

### Read-Only Modpack References

An owner may designate a modpack directory as a read-only reference. That designation authorizes inspection of the relevant files and copying them into the ignored project workspace for research or approved isolated tests. Review installed mods, versions, manifests, configuration and scripts as relevant to the feature. Record the reference and relevant details in internal project documentation.

Treat the original directory as read-only. Obtain explicit approval for any operation that writes to it, including staging, configuration changes, lock creation, and launching the instance when it can write game or launcher files. Use a separate disposable instance for testing by default. Give it an independent game directory and use copies of the relevant inputs so that writes cannot reach the reference.

When the owner has no usable reference pack, use a representative set of Minecraft 1.12.2 mods and configurations for relevant compatibility questions. Record the basis for the selection and the limits of the evidence. An unavailable owner pack by itself does not block setup or development.

## Dependency Source References

- Clone or inspect dependency source repositories only when they are needed to answer a concrete research, compatibility, API, or implementation question.
- Prefer released artifacts, official documentation, and public source browsing before adding local dependency source checkouts.
- When a local checkout is justified, place it under `workspace/dependencies/<dependency-name>/` unless the owner provides another approved location.
- Treat dependency source checkouts as read-only reference material. Do not modify, commit, push, vendor, or copy code from them unless the owner explicitly approves that work and licensing has been checked.
- Record the dependency repository URL, ref or commit, reason for checkout, and licensing/usage constraints in the relevant project artifact.

## Development Environment

- Treat `preferred_development_java_version` as a preference, not a guarantee that every template supports it.
- Determine the actual development JDK from the approved loader, template, and build tooling.
- IntelliJ IDEA is the preferred IDE.
- Use the project's wrapper instead of a separately installed build-tool version.
- Use `project_default_branch` for a newly initialized mod repository, and for all work until the mod has actually been published. After a publication is reported, recommend a `develop` branch for each Change Cycle. See Branching Before And After Publication in `guidelines/collaboration-guidelines.md`.

## Shared Machine

The owner often develops several mods at the same time on one computer, in separate workflow checkouts and with different agents. Never assume the machine is idle.

- Builds do not collide. Each mod has its own repository, `run/` directory, and build output, and the shared Gradle cache handles concurrent builds. Do not start two builds of the same repository at once.
- Never run `gradlew --stop` (or `gradlew.bat --stop`). It stops every Gradle daemon of that Gradle version for the user, including the single-use daemons of other projects' `--no-daemon` runs, so it ends their builds, development servers, and clients. Run builds with `--no-daemon`, so no daemon outlives them, and free this repository's build output as Running Builds And Tests in `guidelines/coding-standards.md` describes.
- Each project uses its own dedicated-server port, recorded in `project-setup.md` during Project Setup: the first project on the machine takes 25565, the next 25566, and so on, checked against the ports the other checkouts recorded. Write it as `server-port` in `run/server.properties` with the other development server settings. Before each development-server launch, check again that no process listens on that port and that no other checkout's `run/server.properties` names it; on a clash, do not launch, and agree a new port with the owner and record it in `project-setup.md`.
- A shared test instance is borrowed. This includes the agent-managed test instance and any modpack or clean instance outside the mod repository approved for testing in place. Check the `mods` inventory, `mods/.agent-lock`, and running games before preparing it. Stop and ask the owner when a foreign lock, a jar outside the recorded baseline and your approved additions, or an existing game process is present. Identify the game by the instance path in the `java` or `javaw` process command line. On Windows, use `Get-CimInstance Win32_Process`. The lock records the project name, agent, date, and every file you add. Update it when you add more. Follow [Shared Test Instance Preparation](#shared-test-instance-preparation) for when to take the lock. Apply [Read-Only Modpack References](#read-only-modpack-references) before preparing an owner pack.
- Another project may start between your launches, and a lock note does not stop it. So repeat the check before every later step that touches the instance, each launch preparation and the cleanup above all: list `mods` and read `mods/.agent-lock` again. When a jar or file appeared that is neither the baseline's nor in your lock note, or the lock note is no longer yours, stop and ask the owner before you change anything; your cleanup waits until the owner says the instance is yours again. At cleanup, delete only the files your lock note lists, checked by name (and size or hash when you recorded one), never a whole folder another project's tools may also write into, such as a toolkit's `config/devtool/` subfolders. When another project's lock note is present, do not use the instance until the owner says it is free.
- Names of temporary folders, scheduled tasks, and other machine-wide resources carry the project name or a unique id, never a fixed name that every project would share.

### Several test sessions in one project

One project may run independent test sessions at the same time. Do not serialize them only because they share a checkout.

- Give each session its own runtime. Never start a second session in a runtime that is in use, and never take a lock that another session holds.
- Keep the approved process counts, heap limits and ports. Reduce the number of sessions when memory, processor or disk runs short.
- Run timed measurements alone, without another game, server or build beside them, also of other projects. See [Quiet Time](#quiet-time). When something overlapped, repeat the affected measurement.

### Quiet Time

A timed measurement whose number goes into a record or a decision, such as tick times, frame times or a build time, runs through [`tools/quiet-time`](../tools/quiet-time/README.md). Work that any project starts with `tools/host-run`, `tools/cleanroom-runtime` or `quiet_time.py job` then waits until it is over. Everything else runs beside other projects as usual: a quiet time is not for ordinary tests, builds or a faster finish.

Always, so that a measurement of another project is not disturbed:

- Start every heavy command that is not already below `host-run` or `cleanroom-runtime` with `quiet_time.py job --what "<words>" -- <command>`. Heavy means that it loads the processor or the disk for more than about 20 seconds: a direct Java test, a copy, an archive, a hash or size check of a large folder, also when it only reads.
- Start the steps of a long batch one by one, each as a job of its own, and not the whole batch inside one `host-run`. A measurement can then begin between two steps. Keep a job below about 15 minutes when the work can be divided.
- Look at `quiet_time.py status` before you start more than one job at a time. It shows the jobs of every project and the processor use.
- A development server or a game that stays open keeps others from measuring. Stop it when you do not use it. When a game was open for the owner, save and close it after the last card or question that needs it; `guidelines/manual-validation.md` owns what stays open between cards. Do not close a game that the owner still plays. A job prints `this job is in the way` when a measurement waits for it.
- An agent that you start for help does not know this section. Name it in the brief when that agent can run commands. Only the main agent asks for a quiet time.

When you measure:

- Run `quiet_time.py status` first. While it waits for a free computer, the tool holds back every project, so do not ask while a long job is open, such as a session with the owner.
- Prepare everything first: jars, runtimes, plans and the script that runs the measurement. Only the measurement itself belongs in the quiet time, and `--minutes` is its expected length with a small reserve.
- Run the whole script once in normal time, and check that it reaches its end and writes its numbers. A mistake found in the quiet time costs every project.
- Divide a long series into blocks of about 15 minutes, each with its own call of the tool. Jobs that waited start between two blocks.
- Start the tool in the background, so the end of a shell call does not stop it in the middle.
- Keep the tool's line with the processor use at the start in the evidence. The tool waits for a calm processor, but it does not see the load of the disk, and it does not know the owner's own games, work started another way, or a checkout with an older workflow. When such work runs, wait or ask the owner; do not stop it.
- When the tool gives up, it names the job that did not end or the programs that used the processor. Go on with other work and try again when `status` shows that they are gone. Tell the owner what it was when it happens again.

When your job waits:

- `waiting, not broken` is not an error. Do not start the job again, and do not go around the tool with another launch path or its environment variable.
- Start long jobs in the background, so the wait does not end with your shell call. Continue with work that is not heavy.

## Test Instance

Every mod uses an agent-managed test runtime for its routine packaged checks, unless waived. Project Setup selects an isolated Cleanroom runtime or a shared launcher instance and records its baseline and launch ownership. Prefer the isolated route when its prerequisites and owner permissions are available. An existing approved shared-instance choice remains in effect until a setup amendment is approved.

### Isolated Cleanroom Runtimes

Use [Isolated Cleanroom Validation](../procedures/isolated-cleanroom-validation.md) for preparation, agent launches, bounded sessions and evidence. This route runs packaged JARs directly through Java in independent game directories under the ignored workspace; it does not require an owner launcher action. The selected profile must contain the runtime and mods needed for its acceptance criteria. Minimal profiles do not establish compatibility with untested base or target-pack mods.

### Test Input Sources And Compatibility Profiles

Routine isolated checks need no instance pack. [Project Setup](../stages/0-project-setup.md#test-instance) records how the agent obtains inputs, independently of who launches the game. An explicitly selected pack can supply mods and configuration under [Read-Only Modpack References](#read-only-modpack-references). Record which files were copied, their versions and hashes, and the source pack version when known. Copy the inputs into the project-owned runtime and apply test changes there.

Choose inputs from the behavior being checked. Basic packaged discovery needs the selected runtime, project JAR, required dependencies and relevant test utilities. A focused compatibility check adds the interacting mods and their configuration. A claim about CleanroomTestBench as a pack requires a profile reproducing its relevant full setup, with any differences recorded. Source-pack availability alone does not make all of its mods dependencies of every test.

CleanroomTestBench may serve as an input source, a named compatibility profile, or an approved shared-launcher fallback. Its role does not require launching the source instance. During validation planning, reassess an older shared-instance choice when the isolated route becomes available, and obtain any required Project Setup amendment before changing the route.

### Shared Launcher Test Instances

When Project Setup selects a shared launcher instance, apply the following baseline, borrowing and reset rules.

- Apply the [packaged catalog check](../procedures/mod-catalog.md#packaged-checks) to the shared baseline before borrowing the instance.
- Use the owner's designated test instance. If the owner explicitly chooses a new shared installation, agree on its baseline together. [CleanroomTestBench](https://www.curseforge.com/minecraft/modpacks/cleanroomtestbench) is one optional pack.
- Project Setup records the launcher, the instance name and path, the template and its version, and the template mod list (the `mods` folder as created, file names and sizes). That list is the reset baseline. It also records the version the instance's runtime reports for `mixinbooter` when a log that entered a world exists (Mixins below). One instance serves every mod the owner develops; `owner-defaults.md` carries it to the next project.
- The agent may add and remove mods, change configuration, and create, reset, or delete worlds there. It records every change in the campaign results, and it resets the instance to the baseline at the end of every campaign and before a release check: the `mods` folder matches the recorded list, configuration files it changed are restored, and configuration files added mods generated are removed. The lock-note rules under Shared Machine apply, because another project may be using the same instance.
- At reset, restore changed baseline configuration from the session's snapshot, including files the game rewrites on launch such as `config/splash.properties`, Cleanroom load timings and JEI world settings. Apply any reset exemptions in `owner-defaults.md`.
- Name in the lock note the files a launch of the pack writes by itself, so the reset plan's deletions are explained. In CleanroomTestBench, Cleanroom's mod list writes `config/cleanroom_mod_list_favourites.txt` when the Mods screen opens (the reset removes it), and the crash assistant writes caches under `local/crash_assistant/`, outside what `tools/instance-reset` compares (they stay).
- Restore `options.txt` from the snapshot and remove session additions outside `config`, such as a `scripts` folder, a script log, or a disposable world. Keep `logs/` and `crash-reports/`. Leave the launcher's rewritten `minecraftinstance.json` unless `owner-defaults.md` says otherwise.
- Before each launch, read the Cleanroom relauncher's `config/relauncher.json` and compare `selectedVersion` with the Cleanroom version recorded for the instance. With `fetchUpdates` on, the relauncher can move to a new Cleanroom by itself. When the version changed, tell the owner before the card, record the new version, and read the `mixinbooter` version again (Mixins below); a launch on a changed runtime is not a launch on the recorded baseline.
- Some pack mods change what a screenshot shows. CleanroomTestBench includes Gnetum (1.4.3 when checked), which spreads HUD drawing over several frames: a HUD change that lasts one frame, such as the toolkit's `hide=chat`, leaves the chat in the picture there, while F1 (`hide=hud`) still hides the whole HUD (observed 2026-11-11: with Gnetum the chat stayed, with Gnetum moved aside it was left out). Plan picture evidence of a HUD change with this in mind, and record in the owner defaults' instance record any other pack mod found to change HUD or screenshot rendering.
- The instance is tier 4 of the [Verification Environment Plan](../stages/6-implementation-plan.md#verification-environment-plan). It checks the packaged JAR on a clean base with the selected runtime. The development client and server stay standard Forge.
- A packaged check on standard Forge (for example with and without MixinBooter) can run in an isolated standard Forge profile of `tools/cleanroom-runtime` ([Isolated Cleanroom Validation](../procedures/isolated-cleanroom-validation.md)).
- If a shared relauncher fails, report the gap and agree on an isolated Cleanroom profile, another approved Cleanroom environment or a waiver. A Forge control alone cannot establish Cleanroom behavior.
- An owner may decline the instance. Record that as the validation waiver `Test instance testing was not performed by owner decision`. Record any separately obtained packaged or Cleanroom evidence with its actual environment.

### Shared Test Instance Preparation

Use this sequence for both campaign testing and release discovery on a borrowed instance. Use `tools/instance-reset` for steps 1 to 3 (`snapshot`, with the recorded baseline mod list, then `lock`, and `lock -Update` when the session adds files) and for the reset at the end (`plan`, then `apply`); do these by hand only when the tool cannot run, and record why; its README names what it checks and what it leaves to the session. Its plan lists every file it would delete: read it against your lock note before `apply`, and treat a deletion the note does not explain as a foreign file under [Shared Machine](#shared-machine). The tool refuses when the lock note is not the session's own, and removes a new folder under `config` only once its listed files are gone, never as a whole.

1. Complete the [Shared Machine](#shared-machine) ownership and running-game checks, and compare the mod inventory with the recorded baseline. A failed check stops preparation before the first write.
2. Snapshot the baseline in the session's staging folder. Copy the `config` folder and `options.txt`, and record the instance root and `saves` listings. Keep the actual copies for restoration.
3. Repeat the ownership and running-game checks before taking the lock. Create `mods/.agent-lock` with an exclusive create that fails if the file already exists. Before staging, verify ownership and idleness, confirm the mod inventory, and compare the configuration, options and listings with the snapshot, excluding this session's new lock note. If anything changed, stop before staging and follow the Shared Machine ownership rules.
4. Stage the approved files using absolute paths and verify the deployed paths and contents against the plan.

## OptiFine Compatibility Checks

- Resolve OptiFine only when a planned client check requires it. Use the OptiFine JAR directory from the shared local owner defaults. If no usable directory is recorded, ask the owner for the directory containing their Minecraft 1.12.2 OptiFine JARs and save the confirmed path in those defaults for future projects.
- Verify the exact build against the planned client environment. If the directory contains several compatible builds and the plan leaves the choice open, confirm the intended build before staging it. Record the file name, version, and SHA-256 in the campaign evidence.
- Stage only the selected JAR in the approved test client. Follow the shared instance lock and reset rules where applicable. Keep the owner-provided JAR out of the distributed modpack and release handoff. [OptiFine redistribution terms](https://www.optifine.net/faq.php)

## Runtime Compatibility

- The compatible runtime target of this workflow is Cleanroom. The artifact stays a Forge artifact built with the approved template, which is what Cleanroom runs; the development client and dedicated server run standard Forge, and the test instance runs Cleanroom. Do not plan standard-Forge-only or dual-runtime support, except for a development tool as the next bullet says; a mod that needs Cleanroom-native APIs or Java 25-only behavior is a template decision (see `references/template-candidates.md`), not a runtime decision.
- A mod that is itself a development tool, installed in the development client or server of other mods, may support standard Forge as a second runtime, because those runtimes are standard Forge. Record both runtimes with the owner's decision, and test the packaged artifact on each ([Isolated Cleanroom Validation](../procedures/isolated-cleanroom-validation.md) prepares both profiles).
- Treat `target_java_version` as the default release target.
- Validate the actual Java target against the selected loader, runtimes, dependencies, and template.
- Do not use runtime APIs newer than the approved target unless an approved compatible dependency supplies them.
- A newer development JDK does not authorize a newer release target.
- Record supported runtime environments explicitly rather than inferring them from the loader name.

## Mixins

- When an approved mechanism needs Mixins, use MixinBooter. Cleanroom, the runtime target, includes it; on standard Forge it is a separate mod. Use another Mixin loader only when the owner explicitly declines MixinBooter, and record that decision in Feasibility Research and Architecture.
- MixinBooter is a required dependency only when the mod's core behavior needs a Mixin. When every Mixin serves an optional integration or an optional enhancement, and the mod loads and keeps its core rules without MixinBooter (for example, Mixin configurations queued by a late loader that runs only when MixinBooter is present), Architecture may keep MixinBooter optional: declare no MixinBooter relation, or `after:mixinbooter` ordering only, and state in the public documentation what is inactive without it. Record which case applies in Architecture. The version rules below apply to any declared relation.
- Build against the template's MixinBooter version, but declare the shipping minimum as the version the target Cleanroom runtime reports for the `mixinbooter` mod id. FML resolves the dependency against Cleanroom's built-in MixinBooter, not against a newer MixinBooter jar in the `mods` folder, so a minimum above the reported version makes Cleanroom refuse the mod. Neither the development client nor the development dedicated server can show this; they run standard Forge with the build version.
- Read the reported version again at the start of every workflow: Project Setup reads it for a new mod, and a Change Cycle reads it in its first step. When it is at or above the declared minimum, keep the minimum, so the mod runs on the current Cleanroom and on older ones, and record the new reading. When it is below the declared minimum, the current Cleanroom refuses the mod: lower the minimum to the reported version in a patch release. When Cleanroom no longer provides `mixinbooter`, the mod needs the MixinBooter mod, and its mod page names it as a required download. Raise the minimum only when the mod needs a MixinBooter feature the lower version lacks, and record why. Never declare more than the version the current target Cleanroom reports.
- Read the reported version from a test-instance log that entered a world: the line `Client attempting to join with <n> mods : ...` lists `mixinbooter@<version>`. Do not read it from files inside the Cleanroom jar; on Cleanroom 0.6.13-alpha its `mixinbooter.info` says 11.8 while the runtime reports 10.7, and a mod requiring 11.8 was refused. Project Setup records the version with the test instance, together with the template and Cleanroom versions it was read from; read it again when either changes. When no such log exists yet, launch the selected baseline runtime (without this mod) into a world once using its recorded launch ownership, before Initialization declares the dependency. A launch that the minimum blocks cannot supply it: the refusal names only the required range.
- Use only MixinBooter features that the declared minimum provides.
- Meet the declared dependency string with Cleanroom early, as the Verification Environment Plan in `stages/6-implementation-plan.md` plans it. Use the [mod JAR check](../tools/mod-jar/README.md#check) with verified loader versions. Resolve unknown API versions before relying on a minimum. Confirm actual versions and registration at launch.

## Mod Dependency Version Constraints

This policy is an invariant. A mod project must not override it through requirements, architecture, owner defaults, or release metadata.

Separate reproducible build resolution from player-facing runtime compatibility:

- Development and build configuration should resolve the exact dependency artifact that was inspected and tested. An exact build coordinate or pinned local artifact is evidence and reproducibility input; it is not the shipping compatibility range.
- Every required mod dependency declared in shipping metadata must use an inclusive verified minimum version with no upper bound. For Forge 1.12.2 metadata, use the equivalent of `[minimum,)`.
- When an optional mod integration declares a version constraint, use the same inclusive-minimum, no-upper-bound form. A resource-only or convention-based optional integration that does not need a declared dependency may remain undeclared.
- Never ship an exact-only mod dependency version or a dependency range with an upper bound.
- A required mod that the target runtime itself provides declares a minimum no higher than the version that runtime reports for it, whatever version the build resolves. MixinBooter on Cleanroom is the known case; see Mixins for which version to choose.
- Do not add an upper bound speculatively, copy one from another mod, or use one to protect against a possible future incompatibility. Another required mod may impose its own independent constraints; do not duplicate those constraints as this mod's policy.
- If a later dependency release proves incompatible, preserve player choice instead of retroactively blocking that version in metadata. Document the known problem and release a compatibility correction. Choose the parent-mod minimum under Addon Parent-Mod Minimum below. For other dependencies, raise the minimum when the corrected implementation genuinely requires a newer dependency API or behavior.
- A minimum-only range permits players to try later versions; it does not claim those untested versions are verified compatible. Public documentation must distinguish the verified minimum and tested baseline from that permissive policy.
- The same rule holds in code. Do not turn an integration off only because the installed build of the other mod is later than, or different from, the tested one. How an integration behaves with untested builds is a requirement decision under Modpack Compatibility in `stages/3-requirements-definition.md`.

### Addon Parent-Mod Minimum

For each addon release, default its parent-mod minimum to the latest stable parent release available for Minecraft 1.12.2 and the approved runtime when Feasibility Research selects the release's dependency baseline. Verify that artifact and record the release-check date. Apply the approved minimum to the whole addon, its shipping metadata and public copy.

Classify each older build by use. Reproducing a defect, importing a save made with the old build and checking below-minimum rejection are evidence or controls. None grants supported gameplay. Record each role separately when a build serves several purposes.

When older gameplay support is requested, even conditionally, recommend the current stable baseline alongside the exception in the existing intake or feasibility decision. Identify who needs the older version and why, the evidence, affected code paths, extra implementation and maintenance, added runtime cases and risks. Quantify the difference where known. Resolve missing facts in Feasibility before accepting the exception. Technical feasibility alone grants no support.

Retain an older parent minimum only when the owner explicitly approves that compatibility promise for this addon release. Record the exact older minimum, the reason and the supporting evidence. A previous addon release's lower minimum does not supply that approval. When only an optional feature needs a newer parent API, retaining an older parent through a feature gate is the same explicit compatibility decision. Record the decision with that comparison and reuse an informed approval for the same scope without asking twice.

### Gameplay Dependency Versions

Select one current stable version of each required and optional dependency for gameplay qualification, using the latest stable releases available for Minecraft 1.12.2 and the approved runtime at the recorded Feasibility release check. Pin the exact verified artifacts for the campaign. Runtime-provided mods use the version the target runtime actually supplies, as Mixins requires. Surface unavailable stable artifacts or incompatible dependency combinations as feasibility decisions before approving a replacement baseline.

Add an older-version runtime case only when the owner explicitly approves support for that version for this release and the current change puts that compatibility at risk. Record the approved version, the affected claim and the specific risk in the plan. Check below-minimum rejection or an optional integration's unsupported-version guard through processed metadata and automated checks where sufficient. A focused loader check may address an unresolved admission risk; below-minimum gameplay regression is outside the supported scope.

Choose absent-dependency and disabled-integration checks for their distinct behavior on the approved current pins. A newly published dependency version alone does not expand an approved campaign; changing its pins goes through the affected dependency findings and validation plan.

## Project Identity

Project Setup or approved project documents must establish:

- GitHub owner or repository owner, when known
- Repository name, when known
- Mod ID and display name
- Root Java package
- Main mod entry-point class
- Author metadata
- Development username when the toolchain uses one
- Short public mod description before repository initialization

Default recommendations for new mods:

- Root package: `com.<github-owner>.<mod-id>`
- Main mod class: `<PascalCaseDisplayName>Mod`

These are recommendations, not hard rules. Use owner-approved overrides when provided.

Normalize generated root package segments to valid lowercase Java identifiers. Ask before applying a non-obvious normalization. The main mod class must be a valid Java class identifier; ask when the display name cannot be converted unambiguously.

Do not leave example values in initialized project files.

## Public Documentation

- Default public documentation style is `split-repository-and-player-facing`.
- `README.md` should be repository-facing by default. Assume readers have basic source repository and Gradle/modding literacy; focus on project-specific purpose, source/release links, install-side expectations, configuration keys, scope boundaries, license, and attribution.
- Player/download-facing copy should live in a separate file by default, such as `MOD-PAGE.md` or another owner-approved distribution-page document.
- Player/download-facing copy should include a generic AI usage disclaimer near the top by default. Use the inline Markdown/HTML form below when the target supports inline color; use plain Markdown when it does not. The owner may ask to remove or rewrite the disclaimer for a specific project.
- Player/download-facing copy should include the project GitHub/source link when the repository URL is known, unless the owner explicitly omits it or the selected platform already provides a sufficiently visible source link.
- Keep internal workflow details, implementation evidence, validation logs, bytecode checks, QA-style test reports, and obvious repository boilerplate out of public documentation unless the owner explicitly asks for them or the information affects normal player decisions.
- Avoid internal engineering qualifiers such as "best-effort", "runtime evidence", or "implementation limitation" in public copy unless the user impact is explained plainly.
- Player/download-facing copy states what the mod does in plain declarative sentences. It does not sell: no evocative fragments, no counts of content, no superlatives, unless the owner asks for that voice. Hyperlink every other mod the copy names.
- Avoid repeating platform-displayed metadata such as Minecraft version, loader, or dependency fields in mod-page prose unless the information affects player understanding, installation, or compatibility decisions.
- Use a single combined document only when the owner explicitly chooses that structure.
- Avoid em dashes in public release copy, including descriptions, summaries and both changelogs. Use plain sentences and the [integration bullet format](../stages/8-release-presentation.md#changelog-guidance). Preserve literal names, commands and quoted text.

Default colored disclaimer for a Markdown target that accepts inline styling:

```markdown
<span style="color:#d6a100">**AI usage disclaimer:** This mod was developed with AI-agent assistance using [this agent workflow](https://github.com/mahghuuuls/minecraft-1.12.2-mod-agent-workflow). The project owner reviewed the work during development.</span>
```

Use one inline `span` around the complete disclaimer so the label, explanatory text, and workflow link share the same color. Do not replace it with a block-level HTML element such as `<p>`; some distribution renderers preserve block styling but display nested Markdown notation literally. When placing the inline `<span>` below an opening paragraph on CurseForge, put `<br>` on the line immediately after that paragraph followed by a blank line before the `<span>`; CurseForge merges a blank-line-only inline `<span>` into the preceding paragraph and parses `---` directly under a paragraph as a Setext heading.

## Commit Messages

- Default commit-message style is `repo-facing-no-workflow-issue-references`.
- Commit messages should describe the repository change itself.
- Keep a commit message to one short subject line. Add a body only when the change has rationale a future reader could not recover from the diff, and never to restate what the diff already shows.
- Do not reference workflow issue IDs, internal issue names, stage documents, or process-only context unless the owner explicitly requests that style.
- Assume a future reader has access to the Git repository but not to the workflow artifacts.
- Treat repo-facing commit messages as an invariant default. Do not ask the owner to approve this default during setup; ask only when the owner explicitly requests a different style.

## Release Ownership

Project Setup records a release and validation ownership matrix. Apply these defaults without asking about each row; approval of the Project Setup artifact approves the matrix unless the owner requests an override.

Release and publication defaults are:

- README: agent-managed
- Mod page or distribution-page copy: agent-managed
- Repository `CHANGELOG.md`: agent-managed
- Distribution-platform release changelog: agent-managed and delivered as paste-ready chat text during Release Presentation
- Icon: shared for a new mod. The agent prepares a preview and the owner selects the artwork. Apply the [Stage 8 icon decision](../stages/8-release-presentation.md#icon-decision) for an existing baseline or an owner override.
- Screenshots: resolve the capture assignment during [Project Setup](../stages/0-project-setup.md#release-ownership-matrix) and carry its approved value into release.
- CurseForge upload: owner-managed
- Release JAR generation: agent-managed
- Final publication verification: agent-managed for local handoff information only

Validation ownership defaults are:

- Dedicated server testing: expected by default; the agent runs executable checks and the owner supplies remaining observations
- Test instance testing (the packaged JAR on Cleanroom): expected by default; launch and control follow the approved isolated-runtime or shared-instance choice
- External multiplayer testing: owner-managed

A dedicated-server check is a normal part of validating a mod that loads on a server, not an exceptional request. Use the selected development server under `stages/7-implementation.md` or the [isolated packaged runtime](../procedures/isolated-cleanroom-validation.md). The agent prepares and executes accessible checks and reads the logs; the owner performs only the remaining owner-assisted steps. Omit it only for a mod that never loads server-side, and record the reason.

Default release handoff mode is `agent-managed-release-validation`. A project may use `owner-managed-packaging` when the owner wants the agent to prepare only a lightweight handoff.

Owner-managed validation checks should be recorded as accepted limitations when skipped. Follow the validation waiver rules in `guidelines/process-control.md`.

Apply owner-managed defaults directly unless the owner explicitly requests agent involvement or a one-time exception.

## Licensing and Attribution

- Read the default project license from `license`.
- A project may override it through `workspace/project.properties`.
- Preserve notices and attribution required by the selected template, loader, dependencies, and reused code.
- Attribute original mod work using approved project author metadata.
- A project license override does not permit removing upstream obligations.

## Distribution

- Treat `preferred_distribution_platform` as the suggested primary destination.
- Project Setup applies the configured distribution default and asks only when the owner requests an override or a known project constraint makes the default unsuitable.
- CurseForge is the default suggested publication destination, but it is not a loader, runtime requirement, mandatory platform, or exclusive platform.
- Research and follow the current requirements of every selected platform only for agent-managed publication responsibilities.
- Agents may prepare artifacts, documentation, metadata, and visual assets for approved platforms when the ownership matrix assigns that work to the agent.
- The project owner performs every upload and publication action.

## Versioning

- Use semantic versioning unless an approved decision requires another scheme.
- For Initial Development, default the first public release version to `1.0.0` unless the owner explicitly chooses a prerelease, experimental, or pre-1.0 version.
- Version changes belong to release work and must not occur incidentally during feature implementation.

## Overrides

- Operational overrides belong in the ignored `workspace/project.properties`.
- Behavioral and architectural decisions belong in approved project documents.
- Explicit project decisions take precedence over shared preferences except for sections explicitly marked as workflow invariants.
- Never infer or apply an override silently.
- Record consequences when an override affects compatibility, architecture, licensing, or distribution.
