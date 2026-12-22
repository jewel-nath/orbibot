# ADR-0022 — The rear casters move in, so a wall meets the lid before the head

**Status: accepted by the owner, 2026-09-27; superseded by
[ADR-0030](0030-two-motors-at-the-rear-two-casters-in-front.md),
2026-10-07, which has no rear casters.** In v2's frozen build only; v3 has
no rear casters since the [chassis plan](../../chassis/design-plan.md)'s step
v3.4. On v3 no wheel reaches past the rear outline, so a wall behind meets
the rear face and the lid's edge first, and
[restrained push](../../chassis/studies/restrained-push.md) still holds
`decisions.WALL_MEETS_LID_FIRST` for the front casters at every heading; at
the plan's step v3.8 it answers a wall behind: the base's outline meets it
first, the rear guards trimmed inside it
([ADR-0035](0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)), and its reactions
go down to the cross-bar. Computed, not tested.

## Decision

| | |
|---|---|
| the rear casters | **X −180, Y ±103**, `params.CASTER_R` and `CASTER_YR`; they were X −185, Y ±170 |
| the front casters | **stay** at X +215, Y ±170, `params.CASTER_YF` |
| what a wall meets | **the lid, before the head, at every heading**, even when a caster's wheel holds the base off the wall |

## Why

**A trailing wheel holds the base off a wall.** A caster that last rolled
away from a wall trails toward it, and its wheel then reaches past the lid's
outline: 35 mm straight back, 58 mm at the rear corners and 35 mm at the
front ones, from the old stations. So a push toward the wall meets the wheel
first, low down. The wheel sits in the corner of the floor and the wall and
turns freely on its axle, so the base can only tip back about that axle until
something higher meets the wall. A push of 49 to 71 N at the head starts it.

**From the old stations, the head met the wall first.** Over every heading
from 104° to 256°, the whole rear half, the head's top corner reached the
wall before the lid did, with the head tilted up to 20° either way. The lid
is built to take a wall's reaction
([ADR-0020](0020-structural-lid-and-skirt-load.md)); the head and its tilt
are not.

What the answers came to, priced on the studies' own models:

| | rear support | tip | acceleration cap | what else |
|---|---:|---:|---:|---|
| the old stations | 158.7 mm | 32.75° | 2.80 m/s² | the head meets the wall first over the rear half |
| **rear casters to X −180, Y ±103** | 153.7 mm | 31.9° | 2.69 m/s² | the lid first everywhere, about 1° ahead at the least |
| every rear wheel inside the outline, X −150, Y ±95 | 123.7 mm | 26.6° | 1.99 m/s² | the front corners still reach 35 mm past |
| the outline grown to 580 × 520, R90 corners | 158.7 mm | 32.75° | 2.80 m/s² | no lean at all; the approved exterior changes |

**Why in Y and not along the diagonal.** Straight back the rear pair's Y does
not matter: there the lid came 0.2° behind the head, and 5 mm of X puts it 1°
ahead. Toward the rear corners it is the pair's Y that holds the base off,
and moving it inward closes them. Moved along the corner's diagonal instead,
the wheel's swing would reach 11.7 mm into the drive tyre.

**Why not the whole outline.** Growing the base to cover every wheel is the
one answer with no lean, and it costs no size target, since the casters
already set the turning circle and the gap width. But it squares the corners
of the approved 04B exterior
([ADR-0002](0002-warm-simple-exterior.md)) and redraws the skirt, the lid and
deck 1.

## Consequences

- The base still leans onto its lid, by up to about 10°, before the lid takes
  a wall's reaction, and drops back when the push ends.
- The rear support margin falls by about 5 mm and the commanded-acceleration
  cap from 2.80 to 2.69 m/s². The least push that tips the robot falls with
  it.
- The CG moves 0.2 mm forward with the rear casters, and the forward tip
  against a rigid wall passes by 0.1 mm instead of 0.3: the bumper's travel
  stays a requirement ([ADR-0013](0013-sprung-bumper-band.md)).
- The turning circle and the gap width do not move. The rear wheels' swing
  stands further from the drive tyres, and the stems' bosses further from
  deck 1's edge.
- Deck 1's rear caster holes move, and the base FEA runs again.
- The caster's 40 mm trail is ASSUMED: each millimetre more of it is a
  millimetre more reach past the outline.
