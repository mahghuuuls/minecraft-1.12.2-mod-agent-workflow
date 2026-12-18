[Mod Agent Workflow](../README.md) / [All guides](README.md) / [Getting started](README.md#getting-started)

# Working With Your Agent

**How much direction should you give a coding agent?** Start with what the player should experience and what you want to protect. Let the agent investigate how to get there. If the choice changes how the mod plays, ask to see the tradeoff.

In [Your First Mod](your-first-mod.md), we tried a short pulse to make critical hits stand out. Now imagine the pulse looks good, but a fast attack leaves several damage numbers on top of each other. Here’s how you might work through that problem together.

## Tell the agent what matters

You can describe a problem before you know the solution. A useful starting point is **what happened, when it happened and what should stay the same**.

```text
One hit looks right. When I land two hits quickly on the same target,
the second number covers the first. Keep the critical-hit pulse.
I want to read both hits without losing sight of the target.
```

The last sentence matters. Without it, a reasonable solution might remove information you wanted to keep.

## Ask for a comparison

Here are two ways to display the same pair of hits. Which one would you ship?

![Two hits deal 8 and 4 damage. One design separates the two numbers. The other displays a single total of 12.](assets/two-hits.svg)

*Design sketch. Both choices clear the crosshair. Only one lets the player read each hit.*

Suppose you’d only mentioned the overlap. The conversation might go like this.

> **Agent** · I’d show a running total while you attack the same target. It takes less space during a long fight.
>
> **You** · How would I tell which attack dealt more damage? I want players to compare weapons.
>
> **Agent** · You’d lose that detail. I’d keep the hits separate and move the older number up when the next one appears. We should check whether it covers the target’s name.

The useful part of that exchange is the new design constraint. Comparing weapons matters more to this creator than seeing the total. Another creator might reasonably choose the opposite.

If a recommendation sounds convincing but you’re unsure, try asking:

```text
What would a player lose with your recommendation? Compare it with
the strongest alternative using the same example. What would make
you change your recommendation?
```

## Decide what to delegate

You can know how to implement a feature and still prefer to spend your time designing it. Give the agent a sense of where you want to be involved.

| You can delegate | Keep a say in |
| --- | --- |
| Finding out how Minecraft reports damage | Which kinds of damage players should see |
| Choosing how to position numbers efficiently | Whether older hits disappear, move or merge |
| Investigating other mods that draw damage numbers | Whether to support an integration or document a conflict |
| Preparing and repeating a combat test | Whether the result feels readable in a busy fight |

A useful request for a longer project:

```text
Handle routine implementation choices within the approved plan.
Group related small decisions and give me your recommendation.
Ask me separately about changes to gameplay, compatibility or scope.
Explain the effect on players before going into the code.
```

You can save recurring preferences in [your local defaults](../README.md#one-time-setup-for-multiple-mods). Choosing how often you want updates leaves existing permissions and approval checkpoints in place.

## Know what you’re approving

An idea, a plan and permission to run a test are different decisions. When the agent proposes several things together, name the part you’re ready to approve.

- **Still exploring** · “Why move the older number upward? Explain the reasoning before changing anything.”
- **Choosing a direction** · “Keep individual hits. Leave the running total out of this release.”
- **Approving a specific check** · “Use the proposed isolated Cleanroom test. Leave my reference pack untouched.”

If you change your mind later, say what changed. The agent can revisit the affected decisions and tell you which checks need repeating.

## Ask for the smallest useful playtest

Before spending time in Minecraft, find out what the agent has already established.

```text
What did you verify on the packaged mod in Cleanroom? What are you
still inferring? Prepare the shortest test that needs my judgment,
and tell me exactly what to watch for.
```

For the two-hit example, a log might confirm both damage events. A screenshot might show two distinct numbers. Neither tells you whether you can follow the fight while those numbers move.

A focused playtest could ask you to watch two quick hits against a named target, then one longer attack sequence. A useful reply might be:

> I can read both hits now. On the third hit, the oldest number covers the name. Keep the spacing between hits, but leave the name visible.

That gives the agent a new case to reproduce and a result to preserve. You can leave the positioning math to the agent.

**Try it on your project.** Pick one feature where two reasonable designs would feel different. Ask your agent to show both using the same player action and explain what each would cost.

[Previous · Your First Mod](your-first-mod.md) · [Next · From Idea to Release](from-idea-to-release.md)
