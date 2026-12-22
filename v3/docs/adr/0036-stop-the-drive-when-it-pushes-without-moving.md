# ADR-0036 — Stop the drive when it pushes without moving

**Status: decided by the owner, 2026-10-13, on the options below.** A
requirement on the later software phase, beside ADR-0031's tilt-stop; no
software exists. Nothing in v3's CAD and no driver setting changes. Found in
the sim at the [chassis plan](../../chassis/design-plan.md)'s step v3.10,
computed, not tested ([overhang](../../chassis/sim/overhang.md)).

## Context

Step v3.10 put the drawn v3 into the MuJoCo sim. Its overhang test drives the
robot forward into an edge above the lid and keeps pushing, to set what
ADR-0031's tilt-stop must do ([overhang](../../chassis/sim/overhang.md)). It
also found edges where the robot does not tip but wedges, held short of the
braking trigger with the drive pushing on, so the tilt-stop never acts:

- **A low top, up to about 450 mm high.** The column meets the edge, the
  nose lifts and the LiDAR jams up under the top. At 400 mm, square to the
  path, the column takes 424 N and the LiDAR 300 N, mostly pressing down on
  its spinning head.
- **An edge just above the lid.** The LiDAR's face meets it head-on and the
  tyres spin against it, 313 N.
- **A counter about 1100 mm high.** The head meets the edge, the base
  pitches about 2° and the tilt fork's bolt heads jam up under it, 2253 N
  with each motor at its peak, the drive tyres carrying 2461 N.
- **Turned 60° at 1300 mm**, the head wedges and friction locks the push in.

The steady push is what the drive puts through the part for as long as it
pushes. The drive's torque or the tyres' grip sets it, and it barely moves
with the contact's softness, so it is the robust figure. The first hit at
speed is an impact this model cannot size. `lidar-mount` sizes the LiDAR's
mount to one push across it; a push down on its head, and any hit, are the
seller's to rate.

## Options the owner was given

Shown a true-scale side view of the three wedges, with the steady pushes:

1. **A stall stop in software, no new part (recommended).** The software
   stops the drive when it pushes but the robot does not move, within a
   time a bench test sets. The v3.9 FEA and the mast's studies carry the
   wedge's steady pushes, the LiDAR's seller is asked what its head takes,
   and the validation plan pushes on it. Nothing to build; a hit at speed
   into an edge the robot does not see can still damage the LiDAR.
2. **The same, and a printed hood over the LiDAR**, designed at the bumper
   phase, so a low edge meets the hood and not the LiDAR. A new part, whose
   supports may shade part of the LiDAR's view.
3. **The same, and each motor held to 10.55 N·m**, the torque at the pack's
   2C current. It cuts the steady pushes by a fifth to nearly a half, the
   fork's bolt heads from 2253 N to 1237 N, and the sim still crosses every
   step and protector held to it. It changes ADR-0031's and ADR-0033's peak
   setting and leaves less in hand pulling away and climbing.

## Decision

The owner chose option 1.

1. **A stall stop.** The software phase stops the drive when it pushes but
   the robot does not move, the wheels' speed or the motors' current against
   what it commands, within a time a bench test on the built robot sets. It
   stands beside ADR-0031's tilt-stop: a wedge holds the robot short of any
   tilt trigger.
2. **The wedge's steady pushes are a load case** for the v3.9 FEA and the
   mast's studies: on the column, the tilt fork's plate and bolt heads, the
   head and the LiDAR's mount.
3. **The LiDAR's seller is asked** what its head and body take
   (order plan).
4. **The validation plan** pushes on the LiDAR's head and body and times the
   stall stop on the built robot ([validation plan](../validation-plan.md)).

No part, cap or driver setting changes.

## Consequences

- The stall stop limits how long the drive pushes in a wedge, not the hit
  that starts it: a hit at speed into an edge the sensors do not see still
  lands on the LiDAR, the head or the fork's bolt heads first.
- The drive's peak stays ADR-0033's, set from the weighed CG and the
  bench-measured torque per amp, at most 12.9 A a channel.
- Seeing such an edge in time is the perception phase's; no software
  filtering restores an optical blind sector.

## What stays open

- The stall stop's time, and how it tells a wedge from a slow climb over a
  step or a protector, where the drive also pushes hard at a crawl.
- What the LiDAR's head and body take, until its seller answers or the push
  test runs.
