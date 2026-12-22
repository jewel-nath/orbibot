# ADR-0030 — Two motors at the rear, two casters in front

**Status: accepted by the owner, 2026-10-07. Drawn in v3's CAD at the
[chassis plan](../../chassis/design-plan.md)'s step v3.4, computed, not
built:** the drive axle at X −180, two casters in front, the base's rear at
X −280 on R50 corners. v3's own figures for what this record holds it to —
each tyre inside the outline, the backward tip over the axle against the 27°
this keeps, and the CG's lead on the axle — are its
[build layout](../../chassis/build/build-layout-v3.md)'s. v2
stays frozen on four casters with its drive axle mid-way. Supersedes [ADR-0003](0003-four-caster-support.md) and
[ADR-0022](0022-rear-casters-in-so-a-wall-meets-the-lid.md), and amends
[ADR-0002](0002-warm-simple-exterior.md)'s rear outline. Its figures come
from the [rear drive](../../chassis/sim/rear-drive.md) study, which moves
v2's parts rather than drawing new ones; the drawn layout runs in the sim
at the chassis plan's step v3.10, its tip, crossing and braking figures
within a few per cent of B's but those it names
([v3 in the sim](../../chassis/sim/v3-in-the-sim.md)). Computed, not
tested. Amended by
[ADR-0031](0031-tilt-stop-protector-peak-current-and-t-spine.md): the 20 mm
obstacle is the bevelled cable protector, the nose rule rests on a 12.9 A
peak current, the axle hangs from a T-shaped spine, and B can push itself
over backward at an overhang until a software tilt-stop exists; and by
[ADR-0033](0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md), which makes that 12.9 A the
most a channel is set to, the setting following the built robot's weighed
CG and the bench-measured torque per amp.
[ADR-0034](0034-band-to-the-sides-and-cliff-pair-aimed-forward.md) aims the
front cliff pair forward, which lengthens its warning
([cliff view](../../chassis/studies/cliff-view.md)); that is arithmetic,
and the cruise cap stands until stops are measured. On v3 the forward
rigid-wall stop is checked, and no rigid wall puts the robot over forward
at the cruise cap; the acceleration cap, computed from v3's own figures,
stands ([caster stability](../../chassis/studies/caster-stability.md)).
[ADR-0035](0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md) asks the software
phase to cross known thresholds more slowly than the cruise cap.

## Context

v2 stands on six rigid wheels, its drive wheels mid-way between two caster
pairs. The [motor test](../../chassis/sim/motor-torque.md) found that a
caster pair climbing a step tilts the robot about the other pair and lifts
the drive axle 56 % of the step's height, 11.1 mm at the 20 mm cable
protector `params.STEP_MM` names. The drive tyres leave the floor and spin:
in the sim v2 is held at its front casters by every step from 5 to 20 mm,
square or bevelled, slowly or at full speed, and in reverse at its rear
casters. The motors are never short of torque; the layout takes their grip
away. The same geometry lifts both drive tyres off the floor when a 5 mm
bump comes under one rear caster, which is also why v2's share of weight on
its drive tyres is a test result, not a design figure.

## Options the owner was given

- **Sprung drive wheels** on v2's layout, each motor on a short arm with a
  preloaded spring. On 12 mm of travel the sim's v2 got every wheel over
  every step it was given, and its stability and turning stay as they are.
  It adds a pivot, a spring and two stops to each drive wheel, and redraws
  the dropouts.
- **The drive wheels at the rear and two casters in front**, made in the
  study from v2's parts:
  - **A**, the axle at X −87, as far back as v2's R150 rear corners let a
    tyre go and stay 10 mm inside the outline. It tips backward at 19.0° and
    under 19.4 N at the head, and at 0.8 m/s the hit on a cable protector
    throws its nose up and it goes over backward. An anti-tip skid behind it
    stops the fall, not the rocking.
  - **B**, the axle at X −180, behind a rear 40 mm longer with R50 corners.
- **No change to the robot**: flat cable covers and ramps where it drives.
  With real tyres v2 likely crosses 3–5 mm, an estimate, since their squash
  is not measured.

The owner wants nothing that is complex to build, so no springs, and does
not need it to turn on the spot in tight spaces (2026-10-05).

## Decision

**Layout B.**

| | |
|---|---|
| the drive axle | **X −180**, on v2's 380 mm track |
| the casters | **two**, in front, at X +215, Y ±170: v2's front pair, the same assumed stem version and 40 mm trail |
| the base's rear | its edge at **X −280**, 40 mm further back, with **R50** corners round the drive wheels; the front keeps 04B's R150 |
| turning on the spot | about the middle of the drive axle, in **1043 mm**, 1068 mm with the bumper band built; the owner's 800 mm turning target is set aside |
| the cruise speed | commanded no faster than **0.75 m/s** until a braking test, below |

## B against v2, computed

| | v2 | B |
|---|---|---|
| a 20 mm step or cable protector, at 0.2 or 0.8 m/s, forward or in reverse | held at the casters every time | over every time in the sim; its nose rocks up to 3° slowly, and at 0.8 m/s forward 8–11° up and 2–6° down |
| least tilt-table angle | 32.2°, backward with the rear casters swung in | 30.5°, backward over the drive axle |
| least steady push at the head | 36.1 N | 33.7 N |
| a shove at the least stable, for 0.10 s / 0.25 s | 194 / 91 N | 198 / 94 N |
| least load left on a drive tyre, a 5 mm bump under one wheel | 0 N | 21 N |
| the hardest the tyres stop it, from 0.8 m/s | 3.21 m/s², in 100 mm | 2.75 m/s², in 116 mm |
| the weight on the drive tyres | whatever six rigid contacts make of it | 58 %, set by the layout |
| mass | 28.59 kg | 27.89 kg, its grown rear estimated at 0.60 kg |

B's 30.5° clears ADR-0003's 27° comparison target; A's 19.0° does not.

## Consequences

- **The cruise cap.** Stopping moves weight onto the casters and off a rear
  axle, so B's tyres slip sooner. B's cliff pair, looking straight down from
  v2's old station 117 mm ahead of the front casters, covered a tyre-limited
  stop on a level floor from 0.75 m/s, where v2's covered 0.80 (by
  [accel and brake](../../chassis/sim/accel-brake.md)'s arithmetic, with
  20 ms of latency); downhill it covered less. The owner capped the
  commanded cruise at **0.75 m/s** until stops are measured. It is a
  provisional operating limit, resting on an assumed grip of 0.8 and an
  assumed latency: **not a safe speed**, and not the historical 0.74 m/s
  that the [validation plan](../validation-plan.md) rejects. A measured stop
  replaces it. Aiming the cliff pair 15° forward (ADR-0034) lengthens its
  warning to 148.2 mm with the casters trailing, but leaves 68.2 with them
  leading ([cliff view](../../chassis/studies/cliff-view.md)), so it does
  not lift the cap. `drive-check.py` keeps sizing the motors at the brief's
  0.8 m/s.
- **The nose.** In a free start B lifts its nose above 5.81 m/s², well clear
  of the controller's 2.71 m/s² cap. By
  [caster stability](../../chassis/studies/caster-stability.md)'s rule B's
  own cap would be 2.83, and 2.60 with the CG 10 mm further back, so 2.71
  stands until v3 is computed and comes down if v3's CG lands further back.
  With its drive wheels blocked, as against a step, lifting the nose takes
  40.6 N·m and the two motors' peak is 36. That holds while the CG stays more
  than **132 mm ahead of the drive axle**. B has 148 as v2's parts moved, so
  **layout v3 keeps its CG within those 16 mm**, a rule in the chassis plan.
- **The crossing torque.** Left to itself, the drive's speed loop gives up
  to 17.1 N·m to cross a square 20 mm step slowly, 9.3 at the bevelled
  protector, and the motors' 18 N·m peak at 0.8 m/s, except 14.0 backing
  over the protector. Held to 10.55 N·m a motor, the torque at the 8S1P
  pack's 2C current ([pack architecture](../../chassis/studies/pack-architecture.md))
  and less than [ADR-0006](0006-8s-pack-capped-driver-post-fuse.md)'s
  10.4 A cap leaves, B still crossed every step and protector in the sim,
  both ways and at both speeds, its nose falling up to 12° past the
  protector's crest at 0.8 m/s. The step test logs each motor's current.
- **A square edge from a creep has little margin.** A drive tyre needs a
  grip of 0.83 to climb a square 20 mm edge on its own
  ([motor test](../../chassis/sim/motor-torque.md)), above the 0.8 the sim
  assumes, and B's tyres meet that edge once its casters are up, or first in
  reverse. Its slow square-step crossings rest on that assumed grip. The
  bevelled cable protector, the obstacle `params.STEP_MM` names, asks less of
  the tyres. The protector test and a measured grip settle it.
- **Forward**, B has 207 mm of front support from its CG against v2's 159,
  so the rigid-wall stop that v2 meets only with the bumper is checked again
  on v3. The bumper's 30 mm of travel stays a requirement until it is.
- **What goes, and what reopens.** ADR-0003's four casters and ADR-0022's
  rear pair go. ADR-0002's rear outline changes; its look, palette, panels,
  lid and mast do not. The owner's 800 mm turning target goes; the 600 mm
  passage target stands, set as before by the front casters' swing. The
  dropouts leave the spine, which still carries the mast's base plug
  ([ADR-0012](0012-metal-mast-load-path-to-the-spine.md)): how the mast's
  moment and the motors' mounts reach the floor is a v3 gate. What a wall
  behind the robot meets first, which ADR-0022 settled for v2, is asked
  again.
- **The work.** v2 is frozen as v1 was, and v3 is drawn from it step by step
  ([chassis plan](../../chassis/design-plan.md)). The print-ready program's
  base-specific work — the skirt and base FEA fixes and the base FEA run —
  waits for v3; the head's, the tilt's and the bumper's go on. The order list
  loses two casters.
- **The tests** ([validation plan](../validation-plan.md)): drive the built
  robot over a real cable protector both ways, logging each motor's current;
  measure the stop, which replaces the cruise cap; and weigh the robot and
  find its CG, which the 132 mm rule rests on.
