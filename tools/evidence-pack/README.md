# Evidence Pack Tool

For a validation campaign, budget the output and temporary copies before capture and record capture duration using [campaign measurements](../cleanroom-runtime/README.md#campaign-measurements). Preserve the source until capture and verification succeed. A low disk warning grants no permission to discard evidence.

This dependency-free PowerShell tool captures a mechanically consistent evidence checkpoint for a Minecraft 1.12.2 mod project. It ties files, selected runtime installations, JUnit totals, JAR inventory and SHA-256 identities to one Git commit and tree.

The tool does not decide whether an acceptance criterion passed, assign `observed` / `inspected` / `inferred` labels, interpret logs, update issue status, or replace independent review. Those responsibilities remain in `stages/7-implementation.md`.

Whether to use the tool is governed by the compact routing table in `stages/7-implementation.md#evidence-pack-routing`. In short, follow an approved `Applies: Yes` issue or campaign plan, use one pack when several volatile outputs need one attributable identity, and omit it for simple stable evidence. The Stage 7 table is canonical for dirty provisional captures, clean final captures, and superseding changed packs.

## Commands

From the workflow repository root on Windows:

```bat
tools\evidence-pack\evidence-pack.cmd capture -Spec workspace\validation\specs\IMP-014-final.json
tools\evidence-pack\evidence-pack.cmd verify -Manifest workspace\validation\implementation\IMP-014\final-abc123\manifest.json
tools\evidence-pack\evidence-pack.cmd inspect -Manifest workspace\validation\implementation\IMP-014\final-abc123\manifest.json
```

- `capture` creates a new immutable pack. It refuses to overwrite an existing destination.
- `verify` checks the manifest hash, every retained file identity, JUnit totals, JAR inventory, and unexpected files.
- `inspect` prints the checkpoint's source and aggregate identities without interpreting them.

The launcher applies `ExecutionPolicy Bypass` only to that child process; it does not change machine policy. The tool explicitly imports its required standard PowerShell Utility and Management modules, so it does not depend on module autoload being enabled.

The `IMP-014/final-abc123` layout above is for a per-issue pack. A campaign pack goes directly into `workspace/validation/campaigns/<campaign>/`, the folder named in the campaign's issues and resolved by `scripts/validate-workspace.ps1`; see Evidence Packs in `stages/7-implementation.md`.

For a change cycle, the validator also accepts `workspace/validation/implementation/CYCLE-003-IMP-014/final/` and `workspace/validation/CYCLE-003-example/IMP-014/reviewed/`. Use the issue's own ID and the matching cycle folder. Link the sealed manifest from the issue with a workspace path or a relative Markdown link. Keep originals until [compact evidence](#compact-evidence) review and supersession are complete.

## Specification

```json
{
  "schemaVersion": 1,
  "checkpoint": "IMP-014-final",
  "baseDirectory": "../../..",
  "sourceRepository": "workspace/project/examplemod",
  "outputDirectory": "workspace/validation/implementation/IMP-014/final-abc123",
  "requireClean": true,
  "junit": [
    {
      "name": "unit",
      "sourceDirectory": "workspace/project/examplemod/build/test-results/test",
      "pattern": "*.xml"
    }
  ],
  "files": [
    {
      "path": "workspace/project/examplemod/build/libs/examplemod.jar",
      "destination": "artifacts/examplemod.jar",
      "role": "built-mod",
      "inspectJar": true,
      "forbiddenPrefixes": [
        "com/example/dependency/"
      ]
    },
    {
      "path": "workspace/project/examplemod/run/logs/latest.log",
      "destination": "runtime/dedicated-server.log",
      "role": "dedicated-server-log"
    }
  ]
}
```

`baseDirectory` is resolved relative to the specification file. Every other configured source and output path is resolved from that base. Retained `destination` values must be safe relative paths inside the new pack.

`requireClean` defaults to `true`. Set it to `false` only when the approved workflow intentionally captures a dirty pre-checkpoint boundary. The manifest records the full porcelain status either way; disabling the gate does not describe the source as clean.

`runtimeSources` is optional. It declares which tree each retained runtime output (a log, a record, a generated configuration) was actually produced from, for the common case where a campaign ran across several launches while fixes were committed, so the clean commit captured at the end is newer than the tree the owner played:

```json
"runtimeSources": [
  { "label": "launch-1", "commit": "<full commit id>", "worktreeClean": true },
  { "label": "launch-2", "commit": "<full commit id>", "worktreeClean": false, "note": "the Skyroot recipe fix, uncommitted at the time" }
]
```

Each entry needs a safe `label` and a complete commit id; `worktreeClean` defaults to `true`; a dirty entry must carry a `note` saying what differed. The tool copies the declarations into the manifest with a `sameAsCapture` flag, lists them in `summary.md`, and prints them on `inspect`. A specification without `runtimeSources` declares that every retained runtime output came from the capture commit and tree. The declarations are recorded, not verified: the tool cannot know which tree a log came from.

JUnit groups copy every matching report and aggregate suites, tests, failures, errors, and skipped counts. Every retained `.jar` is inspected automatically. `forbiddenPrefixes` records matching archive entries without interpreting whether a match is acceptable.

### Capture stopped installations

For a disposable runtime prepared by the Cleanroom runtime tool, set `baseDirectory` to the workflow checkout and add the installation names to the specification. For example, in a spec under `workspace/validation/specs/`:

```json
{
  "schemaVersion": 1,
  "checkpoint": "overlay-final",
  "baseDirectory": "../../..",
  "sourceRepository": "workspace/project/examplemod",
  "outputDirectory": "workspace/validation/campaigns/overlay-final",
  "runtimeInstallations": ["overlay-control", "overlay-candidate"],
  "files": [
    {
      "path": "workspace/runtime/overlay-candidate/client/screenshots/level.png",
      "destination": "runtime/overlay-candidate/screenshots/level.png"
    }
  ]
}
```

Each name selects exactly `workspace/runtime/<name>/`. Capture includes `runtime.json`, `profile.json` and every file below `evidence/`, including failed attempts, under `runtime/<name>/` in the pack. Omit those destinations from `files` to avoid collisions. Use `files` for any additional screenshots, logs, assertions, settings or fixtures outside the supervisor evidence. Keep the pack private. Supervisor records may contain local paths and session data.

Names are independent of `runtimeSources`, which still describes the actual build for each run. The tool never searches neighboring installations. Omit `runtimeInstallations` for a legacy specification, a never-launched profile or a checkpoint without these records.

Capture rejects locked, preparing, moved or linked inputs, missing records and empty session trees. Before publishing the pack it verifies the temporary copy and compares the selected paths and hashes with the source again. Capture never removes an installation. For the separate dependency review and retirement steps see [Retiring completed runtimes](../../procedures/cleanup-validation-workspace.md#retiring-completed-runtimes).

## Output

```text
final-abc123/
|-- manifest.json
|-- manifest.sha256
|-- summary.md
|-- artifacts/
|   `-- examplemod.jar
|-- test-results/
|   `-- unit/
|       `-- TEST-example.xml
`-- runtime/
    `-- dedicated-server.log
```

Capture writes to a uniquely named temporary sibling and moves it into place only after every declared input has been retained and the manifest has been written. Failure removes only that verified temporary sibling. The final directory is never overwritten.

The output directory must be outside the source mod repository. This prevents retained logs, reports, or third-party fixtures from entering the shipping project accidentally.

## Evidence Boundaries

An evidence pack establishes mechanical provenance:

- Exact source commit, tree, branch, cleanliness, and dirty-path list.
- The declared runtime sources, as declared.
- Exact retained file identities and modification times.
- Aggregate JUnit values derived from retained XML.
- JAR entry, class, resource, and configured forbidden-prefix counts.
- Whether the retained pack still matches its original manifest.

It does not establish:

- That a test reaches the requirement it claims to test.
- That a log line came from the intended gameplay action.
- That the runtime used the expected external environment.
- That a retained runtime output really came from the tree its `runtimeSources` entry declares.
- That an owner-visible result passed.
- That an issue is complete.

Issue evidence should reference one pack and record only the claim-specific interpretation with its Stage 7 evidence label. When a correction changes source or outputs, create a new pack and mark the older checkpoint superseded; do not rewrite it or copy its volatile identities into several current-state documents.

## Tests

```bat
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\evidence-pack\tests\run-tests.ps1
```

The tests cover clean capture, Git provenance, declared runtime sources (recorded, summarized, printed on inspect; a dirty entry without a note and a truncated commit rejected), JUnit aggregation, JAR inventory, manifest integrity, retained-file verification, tamper detection, unexpected-file detection, immutable destinations, and the clean-worktree gate.
They also require complete Git commit/tree object IDs, reject truncated identities during verification, and exercise the batch launcher with PowerShell module autoload disabled.

The installation tests cover grouped capture, failed attempts, lock and path checks, and destination conflicts. The [runtime retirement tests](../cleanroom-runtime/tests/test_retire.py) also run the real packager against disposable fixtures and check that retirement refuses evidence added after capture.

## Compact evidence

After full verification and review, prepare a separate JSON spec outside the pack. Use Python 3.12+ and PowerShell 7. Set `WORKFLOW_PYTHON` to the absolute interpreter path for subsequent verification if `python` is unavailable. Setting it also enables the compact tests in `tests/run-tests.ps1`.

```powershell
python -I tools/evidence-pack/compact.py create path/to/final/manifest.json --spec reviewed.json
```

Example with one criterion. Replace every value with actual reviewed facts. Use a precise retained excerpt or small original record for each result. Retain scripts, decisive configs, measurements, approvals, limitations and necessary images. Record versions, hashes and setup steps directly or cite retained files with that information. Extract excerpts before sealing the full pack, with the original path, digest and line range. For existing packs retain the full supporting file if needed.

```json
{
  "sourceManifestSha256": "<verified 64 hex digest>",
  "criteria": {"IMP-001": ["startup"]},
  "retain": ["checks/startup.txt", "checks/recipe.md"],
  "checks": [
    {"issue": "IMP-001", "criterion": "startup", "expected": "1. Start the server.",
     "observed": "Reached Done at line 43.", "evidence": ["checks/startup.txt"]}
  ],
  "environment": "Dedicated server, exact host and JVM in checks/recipe.md",
  "dependencies": "Loader and artifact hashes in checks/recipe.md",
  "configuration": "Default, see checks/recipe.md",
  "reproduce": "Run the launch sequence in checks/recipe.md",
  "review": "Reviewer and disposition",
  "limitations": "Startup only",
  "waivers": "None",
  "performance": "No performance criterion",
  "regression": "Repeat with the previous release",
  "lessons": "No failed retries"
}
```

List each owning issue and its complete ordered criteria. The concatenated `expected` fields must reproduce the Acceptance Criteria section including list markers, ignoring whitespace. Each check needs retained proof. Creation verifies the full source and new sibling before publishing `compact-<original>`. It preserves the original manifest, source and runtime identities, inspected JARs and JUnit reports. The original manifest is historical metadata. Its file list does not promise replay.

After the [supersession review](../../procedures/cleanup-validation-workspace.md#evidence-supersession), cite the new folder under Evidence Pack with `Applies: Yes` and add a standalone `- Compact SHA-256: <new digest>` line to each owning issue. Run the normal verify command and workspace validator. The validator compares the issue text and pin, checks lineage and validates retained bytes. It cannot decide if observations prove the claim. Never overwrite an original or edit a sealed pack.
