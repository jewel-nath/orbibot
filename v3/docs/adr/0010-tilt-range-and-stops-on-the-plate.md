# ADR-0010 — The tilt range narrows to −20…+10, and the stops bear on the plate

**Status: accepted, 2026-09-23, applied.** `HEAD_TILT` is (−20, +10) in
chassis/params.py, and the stops are drawn as posts on the fork plate.
[docs/current-baseline.md](../current-baseline.md) and [chassis/design-plan.md](../../chassis/design-plan.md) carry this range and
stop scheme as current. No stop feature, material, height or travel is
chosen.

Follows [ADR-0008](0008-tilt-axis-over-the-column.md), which made the tilt
drive back-drivable, so a shove turns the head until an end stop takes it.

## Decision

| | |
|---|---|
| `HEAD_TILT` | **(−20, +10)** degrees |
| `TILT_STOP_BEARS_ON` | **the plate**, not the arms |
| `TILT_STOP_PEAK`, `TILT_STOP_POST_W` | stops built for the joint's cap, on **80 mm** wide posts |

## Why

**A narrower range costs no part.** Because the drive is back-drivable, the
energy a shove delivers to a stop is the push's work over the sweep, so
narrowing the sweep directly lowers the energy a stop has to absorb: 40°
(−25…+15) gives 37.8 J and 11.1° of give at the column joint's cap; 30°
(−20…+10) gives 28.3 J and 8.3°. `params.py` already places a seated face at
−17° and a standing one at +9°, both inside the narrower range, so nothing
else has to move to fit it. The range had been typed twice, in
build-layout.py and tilt-yoke.py; it is now one parameter.

**The stops bear on the plate, not the arms.** Where a holding stop's force
lands changes the margin at the arm root: bearing on the arms gives 1.59×
against the 3× the arms were sized to, while bearing on the plate leaves the
arms carrying only their yoke-fork load and gives 3.11×, unchanged from that
sizing. Putting the load on the plate instead of the arms keeps the arms at
their designed margin.

A stop also has to be an upright post beside the head, meeting its rounded
bottom edge, not a block underneath it — and the rear post as first drawn
does not fit: at −20° that edge is already past the plate's rear edge, and a
taller post does not help because its root still has to stand beyond that
point. The plate has to grow rearward instead, by an amount that follows the
stop's peak force. The owner sized the stops for the joint's cap rather than
just the held push, on 80 mm wide posts, because a stop sized only for the
held push would need the whole range as give.

## Consequences

The plate now runs to X −78 and +60 (`FORK_PLATE_XR`/`XF`) to fit the rear
post, and the CAD builds it that size; the plug flange is unchanged. A stop
meets up to 28.3 J, and the joint's cross bolts — the column-top flange from
ADR-0008 — take that load at 3.59× before anything else gives, while a stop
sized only to hold the head takes them to 1.48×.

## What stays open

The column-top joint takes the held head's whole lever wherever the stop
sits, at 1.48× on its cross bolts; whether that margin is enough, or the
spigot needs to go deeper, is not decided. The PETG plate itself cannot
carry the sized stops — about 1.05× rear and 1.32× front against the 3× the
rest of the chassis is sized to — so the posts need a metal load path into
the plate that is not designed ([chassis/studies/tilt-stops.md](../../chassis/studies/tilt-stops.md),
[docs/current-baseline.md](../current-baseline.md)). No stop feature, material, height or travel is
chosen, and no design shove is defined for a head that is free to move away
from the push rather than held against it.
