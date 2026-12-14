# Initialize Project

## Purpose

Define the mechanical procedure for creating an independent mod repository from the configured compatible template.

This procedure is executed only during the Project Initialization stage.

## Inputs

### Shared Defaults

Read:

```text
setup/template-defaults.properties
```

This file defines shared Minecraft, Java, distribution, branch, naming, documentation, syntax, and license preferences. Loader, template, and project identity are project-specific.

Also read the Mod Dependency Version Constraints in `guidelines/project-defaults.md`. They govern shipping metadata whenever approved dependencies are applied during initialization.

### Project Configuration

Read when present:

```text
workspace/project.properties
```

This ignored file defines approved repository, loader, runtime, distribution, template, project identity, and operational override values that are already known. It may be incomplete or absent when Project Initialization begins.

Create or update it during this procedure after the project owner approves missing operational values.

### Approved Project Documents

Read:

- `workspace/documentation/project-setup.md`
- `workspace/documentation/concept-and-scope.md`
- `workspace/documentation/feasibility-research.md`
- `workspace/documentation/requirements.md`
- `workspace/documentation/architecture.md`

These documents provide approved behavior, constraints, loader/template decisions, description when already defined, dependencies, integrations, and architectural constraints.

## Resolve Configuration

Resolve operational values before cloning anything.

At minimum, establish:

```text
minecraft_version
mod_loader
supported_runtimes
distribution_platforms
template_repository_url
template_repository_ref
github_username
repository_name
project_repository_url
project_directory_name
project_default_branch
mod_id
display_name
public_mod_description
root_package
main_class
mod_authors
minecraft_username
preferred_development_java_version
target_java_version
use_modern_java_syntax
license
```

Project configuration supplies project-specific values and may override shared preferences. Approved documents may supply values that are not yet written to `workspace/project.properties`.

Missing repository and project identity values are normal at the start of this stage. Resolve them inside this procedure by asking the project owner. Every required value must be nonempty, approved, and consistent with approved documents before cloning the template or final repository.

When a value can be derived from approved defaults, derive it, present it to the project owner, and record the approved value before cloning.

Do not permit an operational override to silently contradict approved project documentation.

Do not log credentials or embed authentication tokens in generated documents.

## Resolve Missing Initialization Values

At the beginning of Project Initialization, inspect `workspace/project.properties` and approved artifacts. Identify any missing or ambiguous values needed to create the repository baseline.

The following values may be missing when this stage begins and should be resolved here:

- Final repository URL
- Project directory name
- GitHub username or repository owner
- Repository name
- Mod ID
- Display name
- Public mod description
- Root package
- Main class

Ask the project owner only for values that cannot be inspected, derived, or proposed safely.

Do not return to Project Setup, Concept and Scope, Feasibility Research, Requirements Definition, or Architecture Definition merely because one of these operational identity values is missing. Return to an earlier stage only when the new value changes approved scope, behavior, compatibility, architecture, or release ownership.

If the final repository does not exist yet, ask the project owner to create an empty repository and provide its URL. The repository must have no commits, README, license, or `.gitignore`. Do not create the GitHub repository unless the owner gives a separate explicit instruction and the available tooling supports it.

After values are approved, update `workspace/project.properties` with the resolved operational values before cloning.

## Resolve Project Identity Defaults

Before cloning the template or final repository, resolve project identity values needed by the template.

Use approved owner-provided values first. When values are missing and enough source values are approved, propose these defaults:

```text
root_package = com.<github-owner>.<mod-id>
main_class = <PascalCaseDisplayName>Mod
```

Example:

```text
github_username = exampleowner
mod_id = harvesthelper
display_name = Harvest Helper
root_package = com.exampleowner.harvesthelper
main_class = HarvestHelperMod
```

Rules:

- Treat these as recommendations, not hard rules.
- Use an owner-approved override when provided.
- Normalize GitHub owner and mod ID into valid lowercase Java package segments.
- Ask before using a non-obvious normalization.
- Convert display name to PascalCase and append `Mod` for the recommended main class.
- The generated main class must be a valid Java class identifier.
- Ask when the display name cannot be converted unambiguously.
- Record the approved `root_package` and `main_class` in `workspace/project.properties` or in the initialization artifact when the properties file is intentionally not updated.

Do not continue with placeholder packages, ambiguous generated names, invalid Java identifiers, or example template class names.

## Freeze Project Identity

Before cloning the final repository or applying template content, present one compact identity packet:

| Identity | Value |
| --- | --- |
| Display name | |
| Mod ID | |
| Root package | |
| Main class | |
| Repository owner and slug | |
| Project directory | |
| Configuration filename, when known | |
| Artifact base name | |

Explain that changing these values after initialization may require package moves, class/resource renames, configuration or saved-data migration, repository renaming, and compatibility decisions. Obtain approval for the packet as the initialization identity freeze.

The freeze does not forbid a later rename. It makes the rework and migration boundary explicit instead of treating a late rename as ordinary wording.

If documentation backup is enabled, use the approved mod ID for the first backup when available. If a provisional folder was already backed up, prepare the one-time rename preview when the ID is verified. Follow [Project Documentation Backup](../procedures/documentation-backup.md#rename-a-provisional-folder).

## Resolve Public Mod Description

Use the approved public mod description from `workspace/documentation/requirements.md` when available.

If Requirements Definition deferred the description, ask the project owner to approve a minimal public description during this stage.

The description should be:

- One or two short sentences.
- Accurate to the approved concept and requirements.
- Suitable for repository metadata and template placeholders.
- Free of internal workflow, validation, or implementation evidence.

Do not create final README, changelog, CurseForge page copy, or marketing assets during Initialization. Release Presentation owns those outputs.

## Validate the Template

Inspect the configured template repository and ref.

Confirm that it:

- Is cloneable
- Has a compatible reuse license
- Represents a Minecraft 1.12.2 project for the approved loader and runtimes
- Supports the required development and release Java versions
- Provides a usable build mechanism
- Contains identifiable source and metadata structures

Do not assume loader-specific filenames, properties, packages, starter classes, or placeholders.

When compatibility cannot be established through repository inspection, stop and report the missing evidence.

## Validate the Final Repository

The final repository must already exist on GitHub and contain no commits before cloning.

Confirm that:

- The URL identifies the intended repository.
- The authenticated user has the required access.
- The repository has no branch history or initial commit.
- No README, license, or `.gitignore` was created on GitHub.
- The configured local destination does not contain unrelated files.

Do not overwrite or repurpose a nonempty repository.

## Prepare Runtime Directories

Use:

```text
workspace/template/source/
workspace/project/<project_directory_name>/
```

Both locations are ignored by the process repository.

If either location already exists:

- Inspect it before taking action.
- Reuse it only when its identity and state match the current configuration.
- Never delete unknown or user-created files automatically.
- Stop and ask when safe reuse cannot be established.

## Clone the Template

Clone the configured template into:

```text
workspace/template/source/
```

Resolve the configured ref as a branch, tag, or commit.

After checkout, record:

- Repository URL
- Requested ref
- Resolved commit SHA
- Whether required submodules exist
- Template license

If the template requires submodules, initialize only those required by its documented build and verify their licenses. Their Git metadata must also be excluded from the final project.

Do not modify or commit inside the runtime template clone.

## Clone the Final Repository

Clone the empty final repository into:

```text
workspace/project/<project_directory_name>/
```

The clone must retain:

- Its own `.git` directory
- Its own `origin` pointing to `project_repository_url`

It must not receive:

- The template's `.git`
- A remote pointing to the template
- The template's commits, branches, tags, hooks, or reflogs

Establish the branch named by `project_default_branch`, normally `main`.

Before copying files, verify:

- The final repository has no commits.
- The current local branch is correct.
- `origin` points only to the final repository.

## Copy Template Content

Copy the template working tree into the final repository.

The copy must:

- Include hidden project files such as `.gitignore` and `.github/`
- Exclude every template `.git` directory or `.git` file
- Exclude template Git hooks, refs, logs, objects, and configuration
- Avoid copying generated build output, IDE caches, or runtime directories
- Preserve file permissions required by scripts such as the Gradle wrapper. On Windows, Git does not see the executable bit of a copied file (`core.fileMode` is false), so the wrapper is staged as `100644`; restore it with `git update-index --chmod=+x gradlew` after staging (checked in Create the Initial Commit)

When required template submodules were materialized, copy only their working content and exclude their Git metadata.

After copying, verify that the only Git metadata in the final project belongs to its own repository.

Check that the copied `.gitignore` does not hide source. Run `git check-ignore -v` on the approved main and test package paths, for example `src/main/java/<package path>/build/Example.java`. A rule meant for build output must be anchored (`/build`, not `build`) so it does not match a source package of the same name.

## Apply Shared Defaults

Read values from `setup/template-defaults.properties` instead of hardcoding them.

Map applicable shared preferences to the fetched template's actual structure:

- Minecraft version
- Preferred development Java version when supported
- Target Java version
- Modern Java syntax setting when supported
- Default license
- Final project branch
- Root package pattern when a root package must be derived
- Main class pattern when a main class must be derived
- Public documentation style
- Commit-message style
- Release ownership defaults

The template may use different filenames or configuration formats. Inspect and edit the appropriate structured files instead of assuming a particular property name exists.

Preserve unrelated template settings.

## Apply Approved Project Values

Read project-specific values from `workspace/project.properties` and approved documents, including:

- GitHub username or repository owner
- Repository name
- Selected loader and supported runtimes
- Approved distribution platforms
- Mod ID
- Mod display name
- Approved public mod description
- Root package
- Main class
- Author metadata
- Development username when used
- Required dependencies
- Required integrations
- Approved development diagnostic tooling and its pinned artifact, when selected
- Client, server, and shared-code constraints

Update the template's actual:

- Build metadata
- Mod metadata
- Package directories
- Package declarations
- Starter class
- Resource paths
- Mixin or coremod configuration when approved
- Dependency configuration when required for the baseline

Do not enable optional product or build capabilities unless the approved architecture requires them. Approved development diagnostic tooling is operational test support and follows its separate setup decision.

For every approved mod dependency applied during initialization, keep the exact inspected artifact or coordinate in development/build resolution and independently encode the shipping metadata constraint according to `guidelines/project-defaults.md`. Inspect the template's actual metadata syntax rather than copying the build version into the runtime relation.

When Mixins are approved, the template's `mixin_booter_version` (ForgeDevEnv) is the build version only. When the approved architecture makes MixinBooter required, declare `required-after:mixinbooter@[<version>,)` with the version Mixins in `guidelines/project-defaults.md` selects (the reported version recorded in owner defaults, unless the mod needs a newer feature), and record that version and its source in `project-initialization.md`. When the architecture keeps MixinBooter optional (Mixins in `guidelines/project-defaults.md`), declare no required relation and record that decision and its architecture reference instead.

Do not add gameplay implementation.

When Project Setup selected the Agent Diagnostics Toolkit, follow `guidelines/agent-diagnostics-toolkit.md`. Prefer the template's verified development-runtime configuration and required deobfuscation path. Do not add the toolkit to compile API, implementation, shading, shipping metadata, or player dependency instructions. If the pinned artifact is not yet available, record installation as deferred before the first dependent validation card rather than inserting an unverified coordinate.

## Preserve Licensing

Apply the configured project license while preserving all upstream obligations.

- Keep required template copyright and license notices.
- Keep notices required by copied dependencies or source.
- Attribute original project work using the configured author metadata.
- If the project license differs from the template license, preserve the upstream license separately and document which content it covers.
- When a template or upstream notice must be preserved but the new project has its own author/license identity, prefer putting upstream notices in `THIRD-PARTY-NOTICES.md` and keeping the root `LICENSE` focused on the approved project license and owner.
- Never treat a project license override as permission to remove upstream attribution.

Record all retained notices in the initialization artifact.

## Remove Misleading Template Content

Inspect README files, changelogs, example descriptions, sample assets, placeholder classes, and comments.

Remove or reset content that describes the template rather than the mod.

Do not create the final user-facing README or changelog during Initialization. Those belong to Release Presentation.

Retain technical documentation only when it remains accurate and useful for developing the initialized project.

## Disable Automatic Publication

Inspect:

- GitHub workflows
- Gradle publishing configuration
- Maven publication configuration
- Distribution-platform publishing tasks
- Scripts triggered by tags or pushes
- Credential and token references

Ensure that no push, tag, build, or workflow can automatically publish the mod.

- Disable or remove publication-only automation.
- Preserve useful build-only validation when it does not publish.
- Keep publication flags false when the template provides them.
- Never add credentials or tokens.
- Never upload or publish during Initialization.

Document what was disabled, removed, or preserved.

## Validate Template Placeholders

Discover placeholder values from the fetched template instead of relying only on a fixed list.

Check:

- Source packages
- Class names
- Mod IDs
- Display names
- Descriptions
- Author metadata
- Development usernames
- Resource paths
- Mixin packages
- Build properties
- Example assets
- Update URLs
- Repository URLs

Search for common markers such as `example`, `modid`, `placeholder`, and `TODO`, but evaluate every match in context.

Do not declare success while functional placeholders remain. Example text in explanatory comments may remain when it cannot affect the project.

## Verify Repository Independence

In the final repository, verify:

- The current branch matches `project_default_branch`.
- `origin` points to `project_repository_url`.
- No template remote exists.
- No template commits exist.
- No template tags or branches were copied.
- The repository has no commit before the verified initial commit.
- Git status includes only expected initialized files.

Record the results.

## Verify Owner-Side Git Access

Run normal Git from the final checkout under the account and host context the owner will use. On Windows, the recorded [host-run path](../tools/host-run/README.md) can supply this check when you can verify the host process runs under the owner's Windows account and can inspect the exact repository and its owner. For example, compare the host process SID with the verified owner SID and record the checkout's ownership. Record the execution route, verified account, repository path, and result.

When that context cannot be verified, or the owner's Git environment differs in a way that affects trust or permissions, ask the owner to run:

```text
git status
```

from the final repository once its files and Git metadata exist. If either check reports dubious ownership or another trust/permission failure:

- Record the exact absolute repository path and error.
- Do not add a broad home, workspace-root, wildcard, or global trust exception.
- Offer only the exact repository-specific remediation printed or supported by Git.
- Let the owner execute or approve the trust change because it affects their Git configuration.
- Recheck `git status` afterward.

Record whether the owner-side check passed, was remediated, or was explicitly deferred. A deferred check remains an initialization limitation and must be surfaced before the owner is expected to commit or push.

## Build and Inspect

Determine the correct build command from the fetched template's documentation and build files.

Prefer the supplied Gradle wrapper when present.

For a Gradle template, the expected verification is generally equivalent to:

```bash
./gradlew clean build
```

On Windows:

```powershell
.\gradlew.bat clean build
```

Do not assume those commands apply to a non-Gradle compatible template.

Verify:

- The build completes.
- Tests pass when present.
- Processed mod metadata contains the approved values.
- Processed mod metadata applies the canonical minimum-only policy to every declared mod dependency, while build resolution still identifies the exact inspected artifact.
- A declared MixinBooter minimum follows Mixins in `guidelines/project-defaults.md`, never higher than the version the target Cleanroom runtime reports for `mixinbooter`.
- The main mod class and package compile. When `use_tags = true` on `CleanroomMC/ForgeDevEnv`, check `tag_class_name`: the template default `${root_package}.${mod_id}.Tags` duplicates `${mod_id}` when `root_package` already ends with `${mod_id}` (for example `com.<owner>.<mod_id>.<mod_id>.Tags`); set `tag_class_name = ${root_package}.Tags` unless the extra package segment is intentional.
- The produced artifact is the expected normal distributable mod artifact for the selected loader.
- The normal distributable mod artifact is produced under `<mod-repository>/build/libs/`; auxiliary classifier artifacts are distinguishable from it.
- The artifact targets the approved Java runtime version.
- No development, sources, or Javadoc artifact is mistaken for the release artifact.
- Selected development diagnostic tooling is absent from the distributable artifact and processed dependency metadata.
- The distributable artifact's `META-INF/MANIFEST.MF` declares only what the artifact contains. In particular, a `MixinConfigs` attribute must name only files present in the jar, and a mod with mixins disabled must carry no `MixinConfigs` attribute at all. A loader that honours the attribute refuses to start over a name it cannot resolve, and neither the development client (loose classes, no manifest) nor a plain Forge server (ignores the attribute) can show the failure.

> **Known template defect, with an expiry.** CleanroomMC ForgeDevEnv writes `MixinConfigs` from `mixin_configs` without checking `use_mixins`, and ships a non-empty `mixin_configs` default, so a mod with `use_mixins = false` fails the check above out of the box. Tracked upstream as https://github.com/CleanroomMC/ForgeDevEnv/issues/67. If the check fails on such a mod, wrap the `MixinConfigs` and `MixinConnector` block in `build.gradle` with `if (propertyBool('use_mixins'))`, as every other mixin block in that file already is. **Remove this note when issue #67 is closed and the project's resolved template commit is at or after the fixing commit.** The check above stays; it is a property of any correct jar.

Record the command, environment, output result, and produced artifact.

## Prepare Commit Review

Before staging or committing:

- Inspect Git status.
- Inspect and present the configured Git author name and email, and resolve any owner-requested change before committing.
- Review the complete diff.
- Confirm no template Git metadata exists.
- Confirm no secrets or local paths were copied.
- Summarize all changed and removed files.
- Present placeholder and build results.
- Present known limitations.
- Propose the initial commit message.

After these checks pass, apply the routine mod-repository Git policy in `guidelines/collaboration-guidelines.md` to staging and the first local commit.

## Create the Initial Commit

After explicit approval:

1. Stage only the initialized project baseline.
2. Review the staged diff, and confirm `git ls-files -s gradlew` shows mode `100755`, as in the template (restore it as in Copy Template Content when it shows `100644`).
3. Create the first commit on `project_default_branch`.
4. Use a clear message such as:

```text
Initialize <mod-name> from configured template
```

5. Record the resulting commit SHA.

Apply the same Git policy and recorded cadence to any push; initialization does not require an early push.

The final repository must have exactly one local commit when Initialization completes.

## Produce the Initialization Record

Create:

```text
workspace/documentation/project-initialization.md
```

Start from `setup/artifact-templates/project-initialization.md`. The template is the authoritative initialization-record structure; omit nonapplicable sections and record enough evidence to satisfy this procedure's checks.

Do not include secrets.

## Failure Handling

Stop without committing when:

- The template is incompatible.
- The final repository is not empty.
- Required values remain missing, ambiguous, invalid, or contradictory after owner review.
- Template content cannot be copied without Git history.
- Required license obligations cannot be satisfied.
- Functional placeholders remain.
- Automatic publication cannot be confidently disabled.
- The baseline build fails.
- Repository identity, branch, or remote verification fails.

Report the failure, preserve evidence, and identify the earlier decision or configuration that must change only when the failure affects an earlier approved decision.
