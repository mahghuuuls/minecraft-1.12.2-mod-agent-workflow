[Mod Agent Workflow](../../README.md) / [All guides](../README.md)

# Built With This Workflow

Four published Minecraft 1.12.2 mods by Mahghuuuls. Each started with a different design problem. The screenshots come from the projects’ release galleries, and the links take you to the playable mods and their source code.

[Just Some Bars](#just-some-bars) · [Hitra](#hitra) · [Material Enchanting](#material-enchanting) · [Statusworks](#statusworks)

## Just Some Bars

**How do you keep a player’s eyes on the fight when the HUD keeps changing?**

Just Some Bars lets players arrange survival information around the hotbar. Type `/jsb` to move a row, pick a style or change how a value appears. Other mods can supply resources such as stamina and mana.

![The health color editor open above a live preview of the HUD, with a palette and a field for an exact color.](hud-editor.png)

*The editor shows the result on the player’s HUD. Stamina and mana in this shot come from companion test builds.*

### A small decision with a visible effect

A player spends stamina, stops running and lets it refill. When the full bar fades, should the mana bar drop down? That would make it move every time the player started and stopped sprinting.

The default layout holds that space so mana stays put. Players who prefer to close gaps can choose **Compact**. Players who want to reserve every temporarily hidden row can choose **Fixed**.

### What changed during playtesting

The first design kept Minecraft’s mount hearts. Seeing the rest of the HUD together prompted another question. Could a horse have its own health bar while keeping the jump meter easy to read?

![A player riding a horse. Player health reads 14 on the left, mount health reads 44 on the right and the blue jump meter remains visible.](mount-health.png)

*The ride check covered damage, healing, jump charge and the return of hunger after dismounting.*

The agent prepared the ride and checked the behavior on Cleanroom. The creator judged the icon, motion and readability. A separate check reproduced a missing jump meter with Gnetum 1.4.3 even after removing Just Some Bars. That comparison helped narrow the compatibility note for players.

[Get Just Some Bars on CurseForge](https://www.curseforge.com/minecraft/mc-mods/just-some-bars) · [Source and integration examples](https://github.com/mahghuuuls/just-some-bars) · [How Testing Works](../how-testing-works.md)

## Hitra

**How much can a player learn from a single hit?**

Hitra shows health bars, status icons and floating damage numbers above mobs. The damage display in the onboarding guides is an illustrative example. Here’s how a published mod handles a similar problem.

![A hit on a cow shows a white 4, a two-color health bar and a Speed icon.](hitra.png)

*Red shows remaining health. The amber trail shows what the cow just lost. The white 4 shows the damage dealt.*

A screenshot answers one question about the design. Can you distinguish the number from the health bar? Multiplayer raises another. Who else saw that number? Hitra’s development included separate checks for combat readability and multiplayer privacy.

[Get Hitra on CurseForge](https://www.curseforge.com/minecraft/mc-mods/hitra) · [Source](https://github.com/mahghuuuls/hitra) · [From Idea to Release](../from-idea-to-release.md)

## Material Enchanting

**What if each modpack could set its own price for an enchantment?**

Material Enchanting lets pack creators define item recipes for the enchanting table. Players can also use stored enchanted books. The table works without XP or bookshelves.

![The Recipes tab shows Power III with an emerald cost and a red count of zero out of two.](material-enchanting.png)

*This example pack charges two emeralds for Power III. The table has none in stock. The mod ships with an empty material recipe list.*

An update made equipment at the table shared. That introduced a multiplayer problem. What happens if one player changes the item while someone else is confirming a payment? The update included checks for that case and for loading tables from older saves.

[Get Material Enchanting on CurseForge](https://www.curseforge.com/minecraft/mc-mods/material-enchanting) · [Source and recipe documentation](https://github.com/mahghuuuls/material-enchanting) · [Maintaining an Existing Mod](../maintaining-an-existing-mod.md)

## Statusworks

**How can several mods use the same system for resources and timers?**

Statusworks gives mod authors and pack creators a way to define statuses, resource pools, marks and cooldowns through Java or CraftTweaker scripts.

![Close-up of the Statusworks display with effect icons, stack counts, remaining times and a blue resource bar.](statusworks.png)

*An example of the different values a player can track at a glance.*

A pack creator could define a shield pool and decide how it refills. Statusworks tracks the value. With Just Some Bars installed, the player can choose an eligible entry in `/jsb statusworks` and decide how to display it. The shield mechanic itself comes from the pack or another mod.

[Get Statusworks on CurseForge](https://www.curseforge.com/minecraft/mc-mods/statusworks) · [Source and scripting examples](https://github.com/mahghuuuls/statusworks) · [Managing Multiple Mods](../managing-multiple-mods.md)

---

**Have a mod in mind?** Start with [Your First Mod](../your-first-mod.md) or [bring an existing mod into the workflow](../maintaining-an-existing-mod.md).
