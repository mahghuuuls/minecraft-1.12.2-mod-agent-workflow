# Save Scan Tool

`save_scan.py` finds entities by UUID in a stopped Minecraft 1.12.2 save. Use it to prove where an entity is after a shutdown, that it exists once, or that it is gone. It only reads: it starts no game, loads no chunk and writes nothing.

An entity is not always in a region file. A ridden horse is stored in its rider's player file (`RootVehicle`), a parrot on a shoulder in `ShoulderEntityLeft` or `ShoulderEntityRight`, and a mod can keep an entity in its own data or in an item. The tool looks in all of these.

## Use

Python 3.12 or later, no packages. Give the world folder, the one that holds `level.dat`. Stop the game or the server first, or scan a copy: the game keeps recent changes in memory.

```powershell
py -3 -I tools/save-scan/save_scan.py workspace/project/examplemod/run/saves/test --uuid 0f1e2d3c-4b5a-4978-8695-a4b3c2d1e0f1
```

Repeat `--uuid` for more entities. `--json` prints the whole report. Take the UUID from a record of the run, such as the Agent Test Toolkit's `FIXTURE` or `ENTITY_INSPECT`.

## What it reads

- Every `region/*.mca` in the save, in any dimension folder: the entities with their nested passengers, and every other compound of the chunk, such as a block entity that holds a mob.
- `level.dat` and `playerdata/*.dat`: the player, the vehicle, the shoulders, and all else in them.
- Every `.dat` file under a `data` folder: the saved data of the game and of mods.

Not read: backups (`.dat_old`), `stats`, `advancements`, and a mod's files in another place or format. Name such a place yourself when the mod under test has one.

## Reading the answer

Each UUID has one `result`:

- **`found`**, with `copies`: how many times the entity itself is stored. More than 1 is a duplicate.
- **`absentInScope`**: everything listed above was read, and it is not there.
- **`unknown`**: it was not found, but something could not be read or changed during the scan. This is never a proof of absence.

Each match has a `kind`, the file, the place in its data, and, when known, the dimension, chunk, position and entity id:

| Kind | Meaning |
| --- | --- |
| `entity` | In a chunk, also as a passenger |
| `vehicle` | What a player rides, or a passenger of it |
| `shoulder` | On a player's shoulder |
| `player` | The player with this UUID |
| `stored` | A whole entity in another place, such as a mod's data, an item or a block entity |
| `reference` | Only a mention, such as an owner's UUID, `Attach` or an attribute modifier: data without an entity's position. It is not counted in `copies` |

A single-player world keeps its host in `level.dat` and in the host's own player file. A match that is in both is listed twice, the one in `level.dat` with `sameAs`, and counted once.

`coverage` counts what was read: `regionFiles`, `chunks`, `entities`, `playerFiles`, `dataFiles` and the dimensions. Compare it with what you expect; a save with 0 chunks proves nothing. `problems` (`NOT READ` in the plain text) names each file or chunk that was not read, with the reason.

Exit code `0`: everything was read, whatever was found. `3`: something was not read. `2`: wrong use, or a folder that cannot be listed.

## Tests

```powershell
py -3 -I tools/save-scan/tests/test_save_scan.py
```

The tests build small saves in a temporary folder. They need no game.
