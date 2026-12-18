[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Testing and compatibility](README.md#testing-and-compatibility)

# Compatibility and Modpack Awareness

**Can you use your own modpack to guide development and still build a mod for the wider Minecraft 1.12.2 community?** Yes. Your pack gives the agent real examples of mods, settings and interactions to investigate. You decide which of those interactions your release will support.

The workflow focuses on **Cleanroom compatibility**. You can start with a packaged Forge mod, its required dependencies and a Cleanroom test environment. A reference pack is optional.

## Give the agent a starting point

If you maintain a pack, point the agent to the version you want it to learn from. A development copy may be more useful than an older public release. Tell the agent which one reflects your current plans.

```text
Use the modpack at [folder path] as a read-only reference.
I’m making a damage display for the wider Minecraft 1.12.2 community.
Look for mods that display damage or change how hits are calculated.
Tell me which interactions could affect the design and why.
```

The agent can read relevant files and copy inputs into a separate workspace for approved tests. Your [reference pack](../guidelines/project-defaults.md#read-only-modpack-references) stays untouched. Even launching the original instance can change its files, so testing normally happens in a disposable copy.

**No pack handy?** Name a mod you care about or describe the interaction. The agent can suggest a few representative mods and explain why each one is worth checking.

## One hit, two damage numbers

Imagine the damage display from [How Testing Works](how-testing-works.md) is ready. You land one hit for 8 damage and see two eights. Did the target take 16 damage, or did two mods display the same hit?

The agent can check the damage event and the target’s health, then repeat the hit with each display enabled separately. Suppose that confirms a single hit and two displays. A tempting fix is to hide your numbers whenever the other mod is installed. The sketch shows the original behavior on the left and in the middle, then a problem that fix could create on the right.

![With the other mod absent, your display shows 8. With both displays on, two eights appear. If the other display is off and yours hides automatically, no number appears.](assets/display-conflict.svg)

*Design sketch. The third player installed the other mod for its combat features and turned off its damage display.*

That last case changes the decision. Checking whether a mod is installed tells you very little about which features the player enabled.

## Decide what you want to support

For this example, you have three reasonable options.

| Approach | What the player gets | What to consider |
| --- | --- | --- |
| Document a setting | Players choose which display to turn off. | A quick solution if a suitable switch already exists. Players may see duplicates until they configure it. |
| Add a display toggle | Players can hide your numbers while keeping your mod’s other features. | Useful with many HUD mods. It still asks players to make a choice. |
| Add an optional integration | Your display can step aside when the other display is active. | The agent needs a reliable way to detect that state and a fallback if it becomes unavailable. |

If the other mod already offers a working switch, I’d start by documenting it. If you want a seamless experience with that particular mod, ask the agent to investigate what it would take.

There’s a separate question about **which hits count**. Two mods can run together without duplicate numbers while a spell from another mod still produces no number at all. If spell damage matters to you, say so. The agent can investigate whether spells follow the same path as ordinary attacks or need separate support.

```text
For the first release, I want ordinary attacks and player-cast spells
to show one number per hit. Check which spells use the normal damage
system. Bring me any exceptions before we promise support.
```

## Pick the right checks

The agent can use the [mod catalog](../procedures/mod-catalog.md) to check relevant releases and compare them with the versions in your pack. The latest eligible release and your installed version may differ. Ask which build the agent plans to test and how that affects the claim you want to make.

| Question | Useful test |
| --- | --- |
| Can someone use my mod without the optional partner? | Run the packaged mod on Cleanroom with the partner completely absent. |
| Can the two displays coexist? | Install both mods in an isolated setup. Try the recommended settings, then change which display is enabled. Check for duplicate and missing numbers. |
| Do spells work too? | Try an ordinary hit and representative spells. Compare the actual damage with the number shown for each. |
| What happens in the full pack? | When pack-wide interactions matter, repeat the relevant checks in a disposable copy with the pack’s actual versions, configuration and scripts. |

Reading every mod’s configuration can turn up likely conflicts. It can’t show how the whole pack behaves in play. Likewise, a focused test of two mods supports a claim about that pairing. Other combinations remain open.

## Tell players what worked

A useful compatibility note helps players get the result you tested. For example, if disabling the other display worked, the mod page could say:

> If you see two numbers for each hit, turn off the damage display in the other mod’s settings. You can keep its combat features enabled.

For a real release, include the other mod’s name, the exact setting and the versions you verified. If a particular spell still bypasses the display, mention that alongside the supported cases.

**Try this before approving your mod page:**

```text
List each compatibility claim we plan to publish. For each one,
show me the versions and settings we tested, what happened in game
and anything that still needs checking.
```

[Previous · How Testing Works](how-testing-works.md) · [Next · Maintaining an Existing Mod](maintaining-an-existing-mod.md)
