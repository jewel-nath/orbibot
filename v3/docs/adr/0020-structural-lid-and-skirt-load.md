# ADR-0020 — The lid ties the skirt, a skirt panel holds the shove, and the lid stays proud

**Status: accepted by the owner, 2026-09-26. In the v2 build.** Step 3.3
of the [chassis plan](../../chassis/design-plan.md) bolts each skirt panel's
foot to deck 1. Step 3.4 clamps the lid to every panel's seat by sleeved M4
bolts to nuts held under it, with its plates keyed to each other
([ADR-0023](0023-hidden-keys-join-the-lid-seams.md)). The
[skirt FEA](../../chassis/build/fea-skirt-v2.md) holds the eight panels to
the shove on a 100 mm hand at 1.51× with the lid bolted to their seat and
keyed ([ADR-0029](0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)), and the keyed lid under a wall's reaction at 1.28×.
`decisions.LID_TIES_SKIRT`, `LID_PROUD`, `SKIRT_PUSH_WIDTH_MM` and
`SKIRT_PANEL_MIN` record it. Computed, not tested.

## Decision

| | |
|---|---|
| the lid | **structural**: clamped to every skirt panel's top edge through its seat, in [ADR-0015](0015-petg-fixings-by-what-they-carry.md)'s clamped class, a 6061 sleeve with a nut held captive under the seat |
| a skirt panel's load | **the restrained shove on a 100 mm hand, anywhere on the skirt, held without yield**: the rule [ADR-0018](0018-free-standing-design-case-and-held-shove.md) set for the shove, applied to the shell |
| the lid's height | **proud**, on the skirt's top edge and its seat, as [ADR-0009](0009-lidar-rises-and-the-lid-gets-a-seat.md) drew it |

## Why

**The wheel wells.** Each side panel's foot crosses a run with no deck under
it, at the wheel wells, and the
[skirt loads](../../chassis/studies/skirt-loads.md) study priced three ways to
answer it:

- **A strip of deck 1 outboard of the tyre.** It is stiff, but it fills the
  foot gap the fan's air leaves by
  ([ADR-0014](0014-filtered-intake-fan.md)). It also stands 4 mm from a
  turning tyre and changes deck 1's outline.
- **The run left as a cantilever.** It reaches PETG's assumed yield under the
  shove.
- **A lid fixed to the panels' top edges.** It holds each wall at its top as
  well as its foot. That cuts the foot's moment under a push, to about a
  fifth of a free wall's at its worst height (a hand calculation that step
  3.3 is to repeat in a study), and it hangs the runs over the wells from the
  lid.

The same lid can carry a wall's reaction on its rear edge round to the side
walls, which take it in their own plane.

**The load.** No design load had been set for a skirt panel. A push on the
skirt reaches the shove the same way a push on the head does: with the robot
against a wall, the base cannot roll or tip away. One rule for the whole robot
is simpler to hold and to test.

**Proud.** With deck 1 at 6 mm the driver stands 3.70 mm under the skirt line
([base lid](../../chassis/studies/base-lid.md)). An inset lid in the top
3 mm of the compartment would clear it by 0.70 mm. That is under a print's
and a sheet's tolerance together, and it leaves no room for a cable's bend
at the terminals. A proud lid keeps the whole gap. The inset lid's
structural advantage is that the wall's top bears on its edge; a proud lid
has to get the same thing from its sleeved joints and the seat, which step
3.4 sizes.

## Consequences

- The lid becomes part of the structure, not only a cover. Its joints are
  clamped (ADR-0015), so lifting it takes more screws, and the skirt's top
  edges are unrestrained while it is off. Only service allows that.
- Step 3.3 sizes the skirt's foot bolts to the shove on a 100 mm hand, with
  the lid tying the top. The hand calculation suggests an M4 into deck 1's
  own thread may be enough; the skirt fixing study is to confirm it.
- The runs over the wheel wells hang from the lid: a plate with a free lower
  edge. Step 3.3 checks them.
- A wall's reaction on the lid's rear edge, 2712 N straight back
  ([restrained push](../../chassis/studies/restrained-push.md)), is to reach
  deck 1 through the lid and the side walls, or through a part that takes it
  first. The lid's pieces and the seam strips then carry it across the
  seams. Step 3.4 checks this, and settles first where a wall meets the base.
- The fan's air still leaves by the foot gap at the wells, which the lid does
  not touch.
