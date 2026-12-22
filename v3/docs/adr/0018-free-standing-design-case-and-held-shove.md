# ADR-0018 — The base is sized to a free-standing shove, and holds a restrained one

**Status: accepted by the owner, 2026-09-25. Implemented in v2's studies,
and met by every base plate.** `params.MAST_DESIGN_NM` is the free-standing
tip ×2 at deck 1, which [deck load](../../chassis/studies/deck-load.md)
prints, and `decisions.MAST_PLUG_MIN_SHOVE` holds the shove
at 1.0× again ([chassis plan](../../chassis/design-plan.md), step 2.5). The
base plug meets both;
[mast-foot fixing](../../chassis/studies/mast-foot-fixing.md) names its
weakest link. Its example
below of a stop that defeats the tip is wrong: a caster's wheel climbs a
20 mm cable protector. [ADR-0019](0019-base-plate-targets-and-shove-restraints.md)
names the restraints that reach the shove, keeps it at 1.0× on them, and
gives the base plates this pair of targets too. On 2026-09-26 the owner kept
deck 1 at 6 mm and chose local doublers at the spine's corners; they are the
spine's ears, step 3.2, and with them v2's deck 1 far field is at 3.38× in
the design case and at 1.21× under the shove on a base held down at its
wheels ([base FEA](../../chassis/build/fea-base-v2.md)). The wall's reaction on the
lid's edge is open for step 3.4. Computed, not tested.

## Decision

| | |
|---|---|
| the design case | **the free-standing tip ×2**, at 3× for the base plug (`decisions.MAST_PLUG_MIN_DESIGN`) |
| the restrained shove | **515 N at the head, held without yield**: 1.0× (`decisions.MAST_PLUG_MIN_SHOVE`) |
| ADR-0017 | its **wall-bounded design case and its retirement of the shove's target are withdrawn**; its **6 mm deck** and its **retirement of the spine's fore-aft strip** stand |

These are the load-path phase's gate answers again, as the owner set them
before ADR-0017.

## Why

ADR-0017 took a wall as a larger but bounded case: the robot, it said,
tips about the lid's edge where it meets the wall and lifts its whole base.
The phase's adversarial review showed that this cannot happen. With every
floor contact lifting, the wall's friction would have to carry the robot's
whole weight: μ 2.97 at the 88.7 N it gave.

What can happen is that the lid's edge slides down the wall while the floor
contact nearest the wall slides out, every other contact lifting. The push
that does it depends on that contact
([restrained push](../../chassis/studies/restrained-push.md)):

| the contact nearest the wall | push at the head |
|---|---:|
| a caster that rolls away | about 84 N |
| a drive wheel that has to slide sideways, μ 0.8 assumed | about 109 N |
| a jammed caster, μ 0.8 | about 141 N |
| **a caster that cannot slide out — a sill or a cable protector behind it** | **no bound** |

So a wall with a caster that cannot slide out stops the tip, exactly as a
base held down does, and the push is then the person's: the 515 N shove is
reachable, and ADR-0017's reason for retiring its target was wrong. No
restraint can put more on the robot than the person pushing it, so holding
the shove without yield covers every wall and restraint case, and the
free-standing design case keeps its ×2 and its 3× screen for the ordinary
one.

## Consequences

- The design case falls from 188.8 to about 142 N·m at deck 1, on the
  26.84 kg robot, so every design-case margin rises.
- The base plug meets both: 4.3× in the design case and 1.12× under the
  shove.
- Deck 1 under a held-down shove is near 1.0×, and the load-path phase's
  FEA settles where.
- A shove against a wall with a caster that cannot slide out puts about
  2.2 kN on the lid's edge. The lid is a loose PETG plate and the skirt
  under it yields well below that, so the wall's reaction path is open, for
  the fixings phase.
- The review's other finding stands with it: the FEA's lifted-caster case
  held the wheels down, so it is the restrained shove's case, not the
  design case's.
