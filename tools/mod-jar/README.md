# Mod Jar Tool

For a [shared-input runtime](../cleanroom-runtime/README.md#shared-input-storage), automatic Cleanroom provider detection follows the recorded library group under the same workspace. The universal JAR and its input pin must still match the reviewed loader hash.

This dependency-free PowerShell tool reads Minecraft 1.12.2 Forge mod jars without starting the game. It answers the two questions that cost launches during the first workflow: "will this set of jars load together?" and "what is the real id of that other mod's item?"

It reads `mcmod.info`, the jar manifest, the `@Mod` annotation inside the class files (where most mods declare their dependencies), and the ids named by the jar's own recipes, advancements, blockstates, language keys, and item models. It writes nothing.

## Commands

From the workflow repository root on Windows:

```bat
tools\mod-jar\mod-jar.cmd info workspace\project\examplemod\build\libs\examplemod-1.0.0.jar
tools\mod-jar\mod-jar.cmd items workspace\project\examplemod\build\libs\examplemod-1.0.0.jar -Source recipe,lang
tools\mod-jar\mod-jar.cmd find -Text skyroot path\to\aether-1.12.2-v1.5.4.1.jar
tools\mod-jar\mod-jar.cmd check -Folder workspace\project\examplemod\run\mods -Provided mixinbooter@12.6,jawms
```

Jars are named after the action; `-Folder <directory>` adds every `*.jar` in a directory (`-JarFilter <substring>` narrows it by file name). The launcher applies `ExecutionPolicy Bypass` only to that child process; it does not change machine policy.

### info

Prints, per jar: size and SHA-256; every `mcmod.info` entry (both the plain list and the `modListVersion` 2 shape) with its `requiredMods`, `dependencies`, `dependants`, and `useDependencyInformation`; the manifest attributes that mark a coremod, tweaker, mixin, or access-transformer jar; every `@Mod` annotation with its class, id, name, version, and dependency string; the asset domains and resource counts.

The tool reports mod identity, version and effective dependency sources.

- A mod exists where a class carries `@Mod`. An `mcmod.info` entry without such a class is listed with a note; FML does not load it.
- The version is the annotation's `version`, or the `mcmod.info` version when the annotation leaves it empty.
- The dependency list comes from `mcmod.info` when it sets `useDependencyInformation` and the compiled `@Mod` annotation either omits `useMetadata` or explicitly sets it to `true`. Explicit `false`, or disabled resource dependency information, selects the annotation's `dependencies` string. This follows the raw-descriptor branch in Forge 1.12.2, where omission differs from the annotation's Java default. [FMLModContainer.bindMetadata](https://github.com/MinecraftForge/MinecraftForge/blob/1.12.x/src/main/java/net/minecraftforge/fml/common/FMLModContainer.java#L195-L218)
- Resource `requiredMods` entries require presence without implying order. Resource `dependencies` and `dependants` supply independent after and before relations, including when the same target is also required.

`-SkipClasses` skips the class scan for speed; the output then says that the `@Mod` data is unknown.

### items

Lists the ids the jar's own resources name, each labeled by source. The label says how much the id can be trusted:

| Source | Read from | Meaning |
| --- | --- | --- |
| `recipe` | an `item` field in a recipe JSON, with its `data` value | a registry name the game resolves when the recipe loads |
| `advancement` | an `item` field in an advancement JSON | a registry name |
| `recipe-ore` | an `ore` field in a recipe JSON | an ore-dictionary name |
| `blockstate` | a `blockstates/<name>.json` file name | usually the block registry name |
| `lang` | an `item.*.name`, `tile.*.name`, or `entity.*.name` key with its display text | an unlocalized name, often but not always the registry name |
| `model` | a `models/item/<name>.json` file name | an asset name only; a variant model is named after the variant, not the registry name |

`-Source recipe,lang` limits the sources. An id without a namespace in a recipe is reported under `minecraft:`.

### find

Searches the ids, display names, and resource paths of one or more jars for `-Text` (case-insensitive substring) and prints every hit with its source label and jar. This is the check `guidelines/coding-standards.md` asks for before a recipe names another mod's item: a `recipe` hit with a `data` value is the id and metadata the other mod itself uses; a `model` hit alone is a warning that the name is an asset name.

The Aether Legacy case that produced the Skyroot Gourd defect looks like this:

```text
find -Text skyroot_log ...   ->  lang: skyroot_log 'Skyroot Log'   model: aether_legacy:skyroot_log
find -Text aether_log ...    ->  recipe: aether_legacy:aether_log data 0   blockstate: aether_legacy:aether_log
```

Across a `-Folder`, `find` reads file names and language keys only, because parsing every recipe JSON in a large modpack is slow; add `-IncludeRecipes` to read recipe and advancement JSON across the folder, or name the one jar you need.

### check

Reads every selected jar, prints its size and SHA-256, and checks declared dependencies before launch:

- `DUPLICATE`: one mod id provided by two jars, or by a jar and a detected or declared environment provider. FML refuses to start with a duplicate.
- `MISSING`: a required target from the annotation or `mcmod.info` that no jar, built-in id (`minecraft`, `forge`, `fml`, `mcp`), or environment provider supplies.
- `VERSION`: a present mod whose version is outside the required range. The comparison is basic (numeric segments as numbers, other segments as text, a trailing qualifier sorts before the plain version), so read the versions when a range is unusual.

Notes list jars without a mod id (libraries, coremod-only jars), the coremod jars that could hold a `MISSING` id because they make their mod container in code (pass that id with `-Provided` when the game's log lists it from this jar), coremod, tweaker, or mixin jars (a development runtime that already has the same mod on its Gradle classpath refuses the copy as a duplicate), unreadable `mcmod.info` files, unknown dependency instructions, and optional-dependency version mismatches. A coremod that registers its mod id from its loading plugin rather than an `@Mod` class (MixinBooter is one) appears as `no mod id found` and still shows as `MISSING` for the mods that require it; when its jar is in the folder, name its id with `-Provided`.

Use `check -Folder <runtime>/client/mods -Strict` and repeat for `server/mods`. With the isolated tool's adjacent `runtime.json`, the checker verifies the actual loader against the recorded input and the [reviewed providers](cleanroom-providers.json). It ignores instructions for the opposite side. For an unstaged selection, use `check -Folder <candidate-mods> -LoaderJar <approved-universal.jar> -Strict`. This reads the loader digest without executing it. Keep the loader outside the mods folder.

The current automatic profile is Minecraft 1.12.2 Cleanroom 0.7.21-alpha. It includes MixinBooter 12.6, CleanMix 0.10.0 and ConfigAnytime 3.0. FermiumBooter API 1.7.0 is conditional. The checker recognizes a required dependency, the verified Socketed 1.1.1 JAR digest or an explicit declaration of activation. A separate FermiumBooter JAR then conflicts even if newer. An API minimum above 1.7.0 remains unsatisfied. Other plugins may activate the API through code the checker cannot infer. Confirm actual registration and versions from the runtime. When adding a profile, verify the loader hash, reported API versions, conditional triggers and side placements. Never extrapolate from a nearby release or a filename.

Use `-Provided mixinbooter@12.6,othermod` for verified classpath providers or unlisted loaders. A bare ID establishes presence only. A required range with an unversioned environment provider produces `UNVERIFIED`. A conflicting version cannot override a verified provider. An unreviewed explicit loader or a changed reviewed loader stops the check. For an unlisted runtime version, the checker warns and uses the manual declarations. The JSON report keeps `provided` IDs and adds `providedVersions`. Use `-Strict` to fail on problems and `-Json` for structured output.

A folder of a few hundred jars takes minutes because every class is scanned for `@Mod`; use `-JarFilter` or `-SkipClasses` when a full scan is not needed.

## Access check

`widened_access.py` finds game members that a release jar uses and that only the development setup opens. RetroFuturaGradle applies the access transformers of the mods in the development setup to the game's classes and lists them in `build/rfg/dependency_at.cfg`. The compiler and the unit tests then accept a member that a player's game keeps closed.

It needs Python 3.12 or later, no packages, and a finished build of the project:

```powershell
py -3 -I tools/mod-jar/widened_access.py workspace/project/examplemod/build/libs/examplemod-1.0.0.jar --project workspace/project/examplemod
```

Name the release jar, because the rules use the names of the packaged game. The tool leaves out what Forge itself opens as far, what the jar opens with its own access transformer (`FMLAT`), and members that the jar's own class declares, such as a `@Shadow` member. It reads Forge's list from the Gradle cache; `--forge-at <file>` names another copy.

| Exit code | Meaning |
| --- | --- |
| `0` | No finding |
| `1` | Findings, or lines marked `BY HAND`. Each names the mod whose rule opens the member and the classes that use it |
| `2` | Refused, so nothing is established: a missing list, a `-dev` or sources jar, or an unreadable file |

Read each line. A finding can be allowed in a player's game too: when the mod that opens the member is a required dependency and opens it in every version the project accepts, when a protected member is used inside a subclass, or when a final field is only read. `BY HAND` marks a rule that opens all members of a class, and a method of the jar that overrides an opened one. Such an override is never called when the player's game keeps the method private.

The tool does not see members reached by reflection. It also misses a rule for all members of a class when the jar uses or extends it through a subclass that belongs to the game or another mod.

## Boundaries

- The tool reads declared metadata. It does not know about dependencies a mod checks at runtime in code, `@Optional` interfaces, or version constraints enforced only by a coremod.
- A `recipe` hit proves the other mod names that id in its own resources; it does not prove the item exists in a different version of that mod.
- `mcmod.info` files with trailing commas are repaired before parsing; other broken files are reported as unparseable and the `@Mod` data is used, as FML would.

## Tests

```bat
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\mod-jar\tests\run-tests.ps1
py -3 -I tools\mod-jar\tests\test_widened_access.py
```

The second command tests the access check. The first one covers the other commands.

The check tests also cover loader digest matching, conditional activation, side-specific dependencies, duplicates and insufficient or unknown provider versions. The tests build fixture jars with hand-assembled class files that carry `@Mod` annotations (including decoy annotations with enum, array, nested-annotation, class, and signed integer elements down to `Integer.MIN_VALUE`), both `mcmod.info` shapes, a coremod manifest, and an unparseable `mcmod.info`. They cover omitted, explicit true and explicit false `useMetadata` elements with resource dependency information enabled and disabled, presence without ordering, and independent resource ordering for required targets. They also verify metadata combination, item listing by source with `data` values, folder and single-jar `find`, the duplicate, missing, and version checks with and without `-Provided`, `-Strict`, JSON output, and the batch launcher with PowerShell module autoload disabled.
