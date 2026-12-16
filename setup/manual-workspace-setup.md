# Manual Workspace Setup

Manual setup is optional. A coding agent can perform this interactively by reading `AGENTS.md` and running Project Setup.

Use this guide when you prefer to configure the runtime workspace yourself before starting the agent.

## 1. Clone the Process Repository

```bash
git clone https://github.com/mahghuuuls/minecraft-1.12.2-mod-agent-workflow.git
cd minecraft-1.12.2-mod-agent-workflow
```

Do not clone a mod template into the process repository manually.

## 2. Choose the Scenario

Determine which description applies:

- **New mod:** no implementation or approved baseline exists.
- **Existing mod assessment:** a repository already contains implementation or release history but has not yet been documented by this workflow.
- **Change cycle:** the mod already has an approved baseline produced by this process.

The agent will confirm this classification during Project Setup.

## 3. Review the Environment

Review the intended environment and compatibility rules in:

```text
guidelines/project-defaults.md
```

At minimum, ensure Git is available. Java and IntelliJ IDEA may be configured before the stages that require them.

Do not install a separate Gradle version; initialized projects use their configured wrapper.

## 4. Configure the Project Repository

For a fresh setup with no existing properties, copy the example only when the repository URL and directory name are known:

```bash
cp setup/project.properties.example workspace/project.properties
```

Then edit:

```properties
project_repository_url=https://github.com/owner/example-mod.git
project_directory_name=example-mod
mod_loader=selected-loader
distribution_platforms=curseforge
template_repository_url=https://github.com/owner/selected-template.git
template_repository_ref=branch-tag-or-commit
```

For a new mod, the GitHub repository must be empty before Project Initialization. You may defer creating it while working through Concept, Feasibility, Requirements, and Architecture.

For an existing-mod assessment or a change cycle, identify the existing repository. Do not replace or discard its Git history.

Do not leave example URLs or invented placeholder values in the real properties file.

### Packaged test settings

Use [Stage 0](../stages/0-project-setup.md#test-instance) for the decisions. The following read-only check reports candidate settings from one file. It never opens a cache or instance. Use forward slashes in local paths. For an older project, pass the route from the approved setup if it is missing in the file. Without a recorded route, resolve the choice with the owner before use.

```powershell
./scripts/resolve-test-runtime.ps1 -Properties setup/project.properties.example
./scripts/resolve-test-runtime.ps1 -Properties workspace/project.properties
```

For example, to check an older shared launcher record, append `-ApprovedRoute shared-launcher` to the second command only if the approved setup names it. Never overwrite that project with the example.

For a new isolated project that opts into local management, keep both shared instance fields and the cache root empty. Set `dependency_manager=local`. For public reuse choose `shared` and enter the approved absolute directory in `dependency_cache_root`. Keep `dependency_acquisition=offline` unless Stage 0 records separate retrieval approval. A result with `UnusedInstanceFields` leaves historical values in the file and excludes them from the selected profile.

## 5. Review Template Defaults

Shared preferences are configured in `setup/template-defaults.properties`, but loader and template selection are project-specific.

Owner setup preferences are workspace-specific. If you have them from a previous mod, place them at:

```text
workspace/documentation/owner-defaults.md
```

If not, create the file from:

```text
setup/owner-defaults-template.md
```

Use this file for Project Setup defaults and owner-specific overrides. Do not duplicate general workflow rules there.

Project artifacts should start from matching templates under:

```text
setup/artifact-templates/
```

Record the approved loader and template in `workspace/project.properties`:

```properties
mod_loader=selected-loader
template_repository_url=https://github.com/owner/template.git
template_repository_ref=branch-tag-or-commit
```

Do not edit shared defaults for one mod. Feasibility Research must validate the selected loader, runtimes, template, Java targets, and distribution constraints.

Existing-project workflows preserve the repository's current build system unless an approved change says otherwise.

## 6. Runtime And Dependency Clones

Project Initialization or Existing Mod Assessment will create or identify runtime repositories under:

```text
workspace/template/
workspace/project/
```

Keep template and final-project Git histories separate.

Do not clone templates or active project repositories manually unless the workflow asks for it.

Dependency source repositories are different: when a project depends on another mod and its source is needed as reference material, the owner may provide a local path or approve a checkout under:

```text
workspace/dependencies/
```

Dependency checkouts are read-only reference material unless the owner explicitly approves otherwise.

## 7. Start the Agent

Open the process-repository root with a coding agent and send:

```text
Read AGENTS.md and guide me through Project Setup.
```

Tell it whether you are creating a new mod, assessing an existing mod, or continuing an approved mod when known.

The agent will inspect this manual configuration, identify missing prerequisites, and ask for approval before beginning a workflow.
