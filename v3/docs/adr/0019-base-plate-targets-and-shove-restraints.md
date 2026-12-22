# ADR-0019 — The base plates answer to the plug's targets, and what restrains a shove

**Status: accepted by the owner, 2026-09-26. Implemented in v2's studies and
FEA, and met by every base plate.** `decisions.BASE_PLATE_MIN_DESIGN` and
`BASE_PLATE_MIN_SHOVE` hold the plates the mast's couple crosses to 3× in the
design case and 1.0× under the restrained shove, and the
[base FEA](../../chassis/build/fea-base-v2.md) prints each one against them,
in two joint models, bonded and slipped. With deck 1's doublers, the spine's
ears ([chassis plan](../../chassis/design-plan.md), step 3.2), every plate
meets both, the tie brackets nearest at 1.09× under the shove. The restraints that reach the
shove are the ones the [restrained push](../../chassis/studies/restrained-push.md)
now computes. Computed, not tested.
On v3, by hand, the plates meet both but the cross-bar along the pack's
rows, which the v3.9 base FEA decides, and the shove is swept over every
restraint that reaches it
([mast-foot fixing](../../chassis/studies/mast-foot-fixing.md),
[deck load](../../chassis/studies/deck-load.md)).

## Decision

| | |
|---|---|
| the base plates | **3× in the design case and the shove held without yield**, in the base FEA's far field: deck 1, the spine, the dropouts, the tie brackets and the plug's flange, the same pair [ADR-0018](0018-free-standing-design-case-and-held-shove.md) set for the base plug |
| the restrained shove | **515 N at 1.0× stands**, on the restraints that really reach it: a stop behind the caster nearest a wall, tall enough that its wheel cannot climb it, or a base pinned down |

## Why

**The shove's restraints.** ADR-0018 named a sill or a cable protector behind
a caster as the stop that lets a wall defeat the tip. The phase's second
review showed that a 100 mm caster wheel climbs a 20 mm cable protector: the
stop holds the wheel back with about 1.33 times its load, so the robot still
slides out, at about 160 N at the head, near a jammed caster's 141 N. A stop
reaches the 515 N shove only once it is about 44 mm tall, and at 50 mm, the
wheel's radius, it cannot be climbed at all: a raised threshold, a piece of
furniture, a foot jammed behind the caster. A foot standing on the base does
not pin it either: holding the wheels down against the shove takes 2.2 to
2.5 kN, three times a standing person's weight. On those facts the owner kept
the shove at 1.0×: such a stop, a jammed foot or a pinned base is rarer than
a cable protector but real, and the structure should not yield when one is
there.

**The plates' targets.** The load-path gate set the base plug's targets and
no plate had its own, so the FEA's 2.51× for deck 1 in the design case read
as a pass although it is under the plug's 3×. One rule for every member the
couple crosses is simpler to hold and to test. Doubler pads sized to hold the
shove at 1.0× would give deck 1 about 2.85× in the design case, so the 3×
asks for slightly more metal than the shove alone.

## Consequences

- Deck 1 is short of both targets, 2.51× and 0.88× in its far field. Step
  3.2's doublers are sized to both, in the FEA.
- The held-down shove puts about 140 kg on each near caster, above its filed
  120 kg rating, and the catalogue page's own row says less
  ([caster-dropout fixing](../../chassis/studies/caster-dropout-fixing.md)).
  That is for the seller, with the stem question.
- At a wall a stop's reaction, about 2.2 kN, goes into the rear casters'
  wheels, forks and stems, and the lid's edge takes about 2.7 kN. Neither
  path is checked; both are the fixings phase's, steps 3.2 and 3.4.
- A caster trailing toward a wall reaches past the lid's outline, by 35 mm
  straight back, so the wall can meet its wheel before the lid. Where a
  wall's reaction lands is step 3.4's question.
