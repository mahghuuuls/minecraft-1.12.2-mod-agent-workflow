# Cleanroom Runtime Tool Instructions

This tool stages and supervises local Minecraft 1.12.2 Cleanroom and standard Forge tests. [Isolated Cleanroom Validation](../../procedures/isolated-cleanroom-validation.md) owns workflow routing and owner authorization. Read it and this directory's README before use.

- Use only the current project's approved binaries, profiles and test steps. Profile flags record an owner decision; setting a flag is not obtaining that decision.
- Keep profiles, copied binaries, configurations, worlds and evidence in ignored workspace paths. Do not commit machine-specific paths or Minecraft/dependency binaries here.
- Include every owner reference pack in `protectedRoots`. Treat source caches and source instances as read-only. Never point the runtime at a normal game instance.
- Follow [disk budgets and queues](README.md#disk-budgets-and-queues). Pass the campaign ID and slot through host boundaries. Use the shared registry. Stop new staging on critical refusal and report pressure.
- For new direct Cleanroom campaigns [select the required sides](README.md#choosing-a-runtime) and share project-local immutable inputs across repeated compatible installations. Use private copies for independent controls. Treat an omitted side as untested. Keep legacy and unqualified routes on their existing defaults.
- Select reuse, project-JAR refresh or fresh preparation under [Preparation](../../procedures/isolated-cleanroom-validation.md#preparation). Never derive new expected hashes from unexplained changes in the runtime.
- Inspect the dependency set before launch with `tools/mod-jar`. Read generated configurations back and compare them with the selected Toolkit version's game-written layout.
- Tell the owner before an authorized graphical launch, and say whether the window opens behind their work (the default) or in front. Toolkit file requests do not authorize desktop-control APIs.
- Use bounded session plans and keep the outer `host-run` timeout above the session plus shutdown allowance. Never stop arbitrary Java processes or identify an owned process by PID alone.
- A stale `active.lock` after supervisor interruption requires inspecting its evidence and confirming no owned runtime remains. Do not automatically steal the lock or delete evidence. The tool intentionally has no force-unlock command. Use only `retire` or [batch retirement](README.md#retire-a-batch). Each refuses a locked, running, linked or unrecorded runtime and one whose evidence its owning pack does not hold. Inspect the corresponding plan before apply.
- Read `result.json`, console logs, Toolkit outcomes and requested screenshots. Exit zero proves only the checks in the plan. A menu request being accepted does not establish a gameplay assertion, and a screenshot file needs visual inspection.
- Preserve failed attempts. Expected failures need a specific reason, and should check the underlying Toolkit result when assessing the criterion.
- For changes to this tool, run the Python tests and the relevant real runtime scenario. Fake-child tests establish transport and lifecycle behavior; they are not Minecraft compatibility evidence.
