# Space Saver Tool

Use `inventory` and `selective` for ordinary cleanup. The optional archive route preserves full test folders. Test installations repeat the same libraries, assets and mods in every copy. The tool stores each distinct file once in a zip archive, checks the archive, and removes the folders. Any folder can be restored.

When to use it and what may be archived is owned by [Maximum recoverable cleanup](../../procedures/cleanup-validation-workspace.md#maximum-recoverable-cleanup).

## Selective disposal

Use [selective retention](../../procedures/cleanup-validation-workspace.md#automatic-disposal) at normal checkpoints. The agent checks ownership, holds, partner records, outstanding work and recovery before preparing the JSON file. This command only compares bytes and checks paths and busy state. It cannot establish authorization, absence of references or equivalence of gameplay. Never use it to bypass a refused runtime retirement. Use the runtime tool for entire installations.

```json
{
  "workspace": "C:\\example\\workspace",
  "checkpoint": "submission",
  "ownership": "Agent-created staging copy for the completed run",
  "references": "List locks, profiles and partner records checked and outcomes",
  "recovery": "Identify the verified retained source and tested restore steps",
  "files": [
    {"path": "validation/staging/run/mods/example.jar", "kind": "duplicate",
     "reason": "Retired deployment", "sha256": "<lowercase digest>", "bytes": 123,
     "witness": "dependencies/example.jar"}
  ]
}
```

Use the resolved workspace name and forward slashes in relative paths. Checkpoints are `issue`, `implementation`, `submission` or `no-release`. Every `duplicate` or `regenerated` file needs a separate matching witness under dependencies, dependency-manager or validation's implementation, campaigns, release or cleanup folders. For a regeneration test supply the independent restored copy. Record its durable recipe and verify the source survives every planned group. Never execute commands supplied in a spec.

```powershell
py -3 -I tools/space-saver/space_saver.py selective --workspace workspace --spec selection.json
py -3 -I tools/space-saver/space_saver.py selective --workspace workspace --spec selection.json --apply-sha256 <preview-digest>
```

Preview lists exact loose files under runtime or validation/staging and logical bytes. Pinning the spec repeats preflight and removes individual verified copies, leaving directories and unspecified files alone. Save the output in the cleanup record. On interruption reconcile removed rows and preview only the remainder. Verify surviving evidence and release artifacts afterward. The archive `apply` command below follows the separate maximum recovery route.

## Use

Python 3.12 or later, no packages. Run it from the workflow checkout.

```powershell
py -3 -I tools/space-saver/space_saver.py inventory --workspace workspace
py -3 -I tools/space-saver/space_saver.py plan --workspace workspace
py -3 -I tools/space-saver/space_saver.py apply --workspace workspace --reason "Owner asked to free space"
py -3 -I tools/space-saver/space_saver.py verify --workspace workspace
py -3 -I tools/space-saver/space_saver.py restore --archive workspace/validation/cleanup/space-saver/0001-runtime-example.zip --to workspace/runtime/example
```

`inventory` reports logical bytes and file counts grouped by workspace area, separating logs, JARs and ZIPs. It includes protected and retained files. It skips links and returns 3 on an incomplete scan. It neither hashes files nor authorizes removal. Use it to locate large groups for the [retention review](../../procedures/cleanup-validation-workspace.md#what-to-retain-after-a-cycle). Allocated disk space and the size of the whole checkout require separate measurement.

`plan` reads names and sizes and writes nothing. Two different files can share both. Its archive estimate can be high or low. Only the verified final measurements establish savings. `apply` reads every file, so tens of gigabytes take a while; run it in the background.

| Option | Meaning |
| --- | --- |
| `--keep <folder>` | Leave this folder, relative to the workspace. Repeat for more |
| `--also <folder>` | Archive this folder too, relative to the workspace. Naming a sealed evidence pack itself accepts it. Repeat for more |
| `--accept-lock <folder>` | Archive this folder, relative to the workspace, although it holds a lock. Only after checking that the lock is stale |
| `--reason` | One line for the log (`apply`) |

## What goes

- Every folder directly under `workspace/runtime/` and `workspace/validation/staging/`, and each `--also` folder: archived, then removed.
- In each repository under `workspace/project/`: `.gradle/`, and in `build/` the folders `classes`, `generated`, `reports`, `resources`, `rfg`, `test-results` and `tmp`, when Git ignores them. These are removed without an archive because Gradle makes them again. The next build takes longer. `build/libs/` and any other folder in `build/` stay, and nothing is removed while a process names the repository or `--keep` covers it.

Build output goes first, then the folders from small to large, so that a nearly full drive gains room for the large ones.

## What stays

A folder stays, with the reason in the output, when it holds a lock (`active.lock`, `preparing.json`), a Git checkout, a sealed evidence pack (`manifest.sha256`) or a link or junction, when it is one itself, when a running process names it, or when a file in it is open. The tool stops no process. It refuses the project repository, documentation, artwork, template, dependency and cleanup folders as an `--also` target.

## How a folder is removed

1. The folder is renamed to `<name>.space-saver`. Windows refuses this while a file in it is open.
2. Every file is hashed. Contents that no earlier archive holds go into a new zip under `workspace/validation/cleanup/space-saver/`, with a map of all paths, sizes, times and SHA-256 values.
3. The zip is read back and every new content is compared with its hash. A content that an earlier archive holds is read back there too, and stored again when that copy is damaged.
4. Each file is removed only if its size and time are still the ones that were archived.

An error before step 4 puts the folder back. After an interruption, run `apply` again with the same options: it finishes a half-removed folder, which keeps its `.space-saver` name until then. A leftover `running.lock` in the archive folder must be deleted by hand first, once no run is active.

New Minecraft region objects (`.mca`, case insensitive) get a streaming Deflate size check. The writer uses Deflate only when the compressed payload is smaller. It stores empty or incompressible files unchanged. The check takes one additional read and bounded memory. Deduplication, original file hashes and restore maps stay the same. Existing ZIPs remain untouched.

Generated `mcttf_fonts/*.bin` cache entries use ZIP BZIP2 when available. Other binary files retain the usual compression rules. Python without BZIP2 writes those cache entries with Deflate. Use a Python installation with BZIP2 support to read archives containing BZIP2 entries. Existing archives are never rewritten by this optimization.

**The archives depend on each other.** A later one does not repeat a file that an earlier one holds. Keep the whole archive folder together; `verify` reads everything and reports a damaged archive, or one that `log.md` names but is missing. The log beside the archives gets a line for each folder as it is done.

`restore` writes into a new folder, finds shared files in the archives beside the named one, and checks every file. File times are restored. Windows permissions, attributes, alternate data streams and folder times are not kept.

Exit code `0`: done. `3`: a folder could not be archived or removed, a line could not be logged, or `verify` found a problem. `2`: refused before anything was removed.

## Tests

```powershell
py -3 -I tools/space-saver/tests/test_space_saver.py
```

The tests use small temporary folders: sharing between archives, restoring, long paths, junctions, open files, running processes, a full disk, damaged and missing archives, an interrupted removal and Git-ignored build output.
