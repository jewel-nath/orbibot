# ADR-0008 — The tilt axis moves over the column, and the head is allowed to give

**Status: accepted, 2026-09-22, applied.** `COL_TOP_GAP` is 128.5 in
chassis/params.py, and the fork, column top plug and sleeves are drawn
(`TiltFork`, `ColumnTopPlug`, `ForkSleeves`). [docs/current-baseline.md](../current-baseline.md) and
[chassis/design-plan.md](../../chassis/design-plan.md) carry this as the current tilt-axis design; no drive,
bearing or end-stop hardware is selected.

Builds on [ADR-0007](0007-sleeved-petg-joints-printed-yoke.md), which made
the yoke printed and its joints sleeved.

## Decision

| | |
|---|---|
| `TILT_AXIS_X` | **0.0** — on the column centreline, not 45 mm behind it |
| `TILT_DRIVE_SELF_LOCKING` | **False** — back-drivable; the head gives |
| `YOKE_COLUMN_JOINT` | **6061 top plug, spigot inside the tube** |
| `COL_TOP_GAP` | **128.5 mm** |

## Why

**The axis moves.** The head's centre of mass sits at X +4.96, close to the
column centreline at X 0, but the yoke as first drawn put the pivot 45 mm
away from a load sitting on top of it. Moving the axis over the column cuts
the drive's holding torque across the full −25…+15° range from
0.644–0.694 N·m to **0.045–0.097 N·m** — a factor of ten. It is deliberately
not centred exactly on the CG: a perfectly balanced pivot changes the sign
of the moment through the range, so the head has no rest position and
backlash shows as slop, whereas a small consistent pull is easier to live
with.

**The drive is back-drivable.** A shove on the head's edge is 54.1 N·m about
this axis. Self-locking would not remove that load, only move it to a
gearbox holding 54.1 N·m at Z 1150 — the point in the robot where mass costs
the most (the column and head are 21% of total mass but 58% of the
overturning moment). Letting the head turn instead puts the load on the end
stops. This only works because the axis moved: at 0.05–0.10 N·m of gearbox
friction the head holds still when unpowered, without needing a brake, a
worm gear or continuous holding current.

**The column joint is a flange with a downward spigot**, not a socket or an
upward stub. Tilting about the new axis sweeps the head's bottom corners on
a 108.54 mm radius, and the lowest point they reach is Z 1091.46 against a
column top that was at Z 1090 — 1.46 mm of clearance, too little for a
socket or stub at the column top. A face joint instead takes the moment as a
couple across a flange, needing no socket depth: a 110 mm flange with two
bolts per row puts 414 N in each against an M4's 3565 N full preload, and a
60 mm spigot inside the tube's bore gives 2.00× on the tube wall in bearing.

## Consequences

`COL_TOP_GAP` had to come down to make room for the joint, and the D435 at
Z 1050 caps how far — 128.5 mm was the largest value that still cleared it,
leaving 20 mm under the sweep. That lengthens the moment arm from 110 to
128.5 mm, raising the base moment 56.6 → 66.2 N·m (+17%), and at 66.2 N·m an
M5 bolt no longer fits the flange on two bolts per row — one of four sizes
rather than two now does.

The applied change also bought a shorter, stiffer column: 18 mm shorter
(840 → 822 mm), stiffness up (25.6 → 27.4 N/mm), and its mass came off the
tallest part of the robot, dropping the CG from 282 to 280 mm. The column
top sits at Z 1071.50, and the head's sweep clears the fork's arms by
**3.00 mm** and the fork's plate by **3.90 mm** ([chassis/build/build-layout.md](../../chassis/build/build-layout.md)).

The yoke becomes a fork, 217–221 mm across against a 195 mm head — visible
arms beside the head where the earlier design had a clean back. ADR-0002
approved the exterior's *look*, not this topology; this decision accepts the
change, as ADR-0007 accepted visible fastener heads.

## What stays open

No drive or bearing is selected — `FORK_BORE_D` is a plausible 16 mm hole,
not a fit. [ADR-0011](0011-motorised-tilt-through-a-slip-clutch.md) makes the
drive a motor through a slip clutch, which keeps this record's back-drivable
head. The end stops now have a peak force and a post width
([ADR-0010](0010-tilt-range-and-stops-on-the-plate.md)), but the load path
that gets that force into the column joint safely is not designed. PETG in
bearing, the mechanism the sleeved joints rest on, is still untested. The
arm root's finite-plate and printed-layer validation are open, and the
fork's print orientation (100% infill, printed lying down) is not enforced
by anything in the build.

See [docs/validation-plan.md](../validation-plan.md) and [components.md](../../components.md) for status.
