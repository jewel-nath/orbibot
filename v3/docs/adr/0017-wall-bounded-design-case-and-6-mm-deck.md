# ADR-0017 — The base is sized for a wall, and deck 1 is 6 mm

**Status: accepted by the owner, 2026-09-25; in part superseded by
[ADR-0018](0018-free-standing-design-case-and-held-shove.md) the same day.**
Its wall-bounded design case and its retirement of the shove's target are
withdrawn: a wall does not tip the robot about the lid's edge, and a wall
with a caster that cannot slide out reaches the shove. Its 6 mm deck and the
retirement of the spine's fore-aft strip stand, and both are implemented in
v2 ([chassis plan](../../chassis/design-plan.md), steps 2.5 and 2.6). The
design case is the free-standing tip ×2 again
([deck load](../../chassis/studies/deck-load.md) prints it), and with v2's
doublers, the spine's ears, v2's deck 1 far field is at 3.38× in it and at
1.21× under the restrained shove
([base FEA](../../chassis/build/fea-base-v2.md)).
Computed, not tested.

## Decision

| | |
|---|---|
| `MAST_DESIGN_WALL` | **the design case covers a wall against the base**: ×2 the larger of the free-standing and the wall-bounded tip push |
| the restrained shove | **515 N, an abuse case with no target**: it needs the base held down, not a wall |
| deck 1 | **6 mm 6061-T6**. [ADR-0004](0004-aluminium-deck.md)'s material stands; its thickness does not |
| the spine's fore-aft strip | **retired**: the fore-aft couple does not go through the spine to the dropouts |

## Why

**Where a fore-aft push goes.** The load-path phase's FEA,
[fea-base-v2](../../chassis/build/fea-base-v2.md), supports the base where
the robot touches the floor. A wheel on a floor hands the chassis a force
and no moment, whatever its motor does: a holding motor's torque is the
tyre's grip times the radius, which only moves that grip from the axle to
the floor. Both wheels stand on the axle line, so a fore-aft push reaches
the floor only through the casters, and they stand on deck 1. The strip
model that made the spine the chassis's thinnest margin, 186.0 MPa and
1.48× in the design case, sends the couple through the spine to the
dropouts, a path the plates do not have. The spine's own fore-aft stress
in the FEA is 25.4 MPa, 10.9×.

**What that did to deck 1.** At 3 mm and the 133.9 N·m design case, the
sheet between the spine and the casters is at 1.40× in its far field with
every caster on the floor, and at 0.72× to 0.77× once the far pair lifts,
as a caster that cannot pull does. Statics alone puts 250 MPa across its
290 mm section at the spine's edge. Under the restrained shove it is at
0.18× to 0.34×.

**What a wall does.** The restrained shove took a wall behind the robot
as the restraint that defeats tipping, because the skirt swings into the
wall about the rear casters. It does, but the robot tips about the lid's
top edge where it meets the wall instead, at Z 253, lifting its base. On
the 25.20 kg robot that takes 65.8 N at the head straight back and 83.6 N
at the worst heading, against 62.8 N free-standing; ×2 for a shove, 178.4
N·m at deck 1 against 133.9. So a wall is a larger design case, not an
unbounded one, and a 515 N shove needs the base held down: a foot on it,
or something pinning it.

**Deck 1.** Three answers were weighed: 6 mm, a lighter fix such as a
doubler or rails from the spine to the casters, sized first, or 3 mm
recorded open. 6 mm is the simplest: the same stock as the spine, one part,
and in a coarse-mesh FEA 4.0× in the 133.9 N·m case with the far casters
lifted and about 1.0× under the shove. It costs 1.68 kg, low on the robot.

## Consequences

- The design case rises twice: by the wall, and because a heavier robot
  resists a larger push before it tips. Every design-case margin in the
  studies falls with it.
- Everything standing on deck 1 rises 3 mm under a lid that stays at
  Z 250: the driver's headroom falls from 6.7 to 3.7 mm, and the LiDAR
  pedestal shortens.
- The shove stays printed as an abuse case. `decisions.MAST_PLUG_MIN_SHOVE`
  retires, and the base plug is held to the design case alone.
- The fiber-laser service ([ADR-0016](0016-v2-build-and-fabrication.md))
  now cuts only 6 mm plate.
- 6 mm can take a tapped M6, as the spine could. Nothing relies on that.
- The bumper band, when it is drawn, stands proud of the skirt and moves
  the front's contact with a wall outward, raising the wall-bounded case
  again.
