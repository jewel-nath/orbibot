# Rear drive: two motors at the rear, two casters in front

`python chassis/sim/rear-drive.py --layout v2` prints the tables below in
about five minutes; `--layout v2 --view protector --arrangement A` plays
layout A into a cable protector at full speed, `--layout v2 --view turn`
turns B on the spot, and `--layout v2 --list` names the layouts and the
runs.

v2 stands on six rigid wheels with its drive wheels between two caster pairs,
so a caster pair climbing a step lifts the drive tyres off the floor
([motor test](motor-torque.md)). These layouts put the drive wheels at the rear
and keep only the front casters. They are v2's CAD dump rearranged, not new
CAD:

| layout | drive axle | rear of the base | mass | CG X, Z |
|---|---|---|---|---|
| v2 | X 0 | X −240, R150 corners | 28.59 kg | +15.7, 245.1 mm |
| A | X −87, as far back as v2's rear corners let the tyres go | v2's | 27.29 kg | +0.8, 252.5 mm |
| B | X −180 | X −280, R50 corners | 27.89 kg | −31.7, 250.5 mm |

- Each motor moves with everything that holds it on - dropout, tie bracket,
  spacer and axle parts - and the rear casters go. B's grown rear adds
  **0.60 kg** of deck, lid and skirt, estimated from the drawn parts' mass per
  area and per length. The spine stays under the mast: how the structure
  reaches a rear axle is not designed, and where it puts the CG matters (see
  the cap below).
- **The weight on the drive tyres is set by the layout**: 67 % on A, 58 % on
  B. v2's 91 % is whatever six rigid contacts make of it, which only a test
  on the robot can measure.

## B crosses what v2 cannot

| from rest on carpet | v2 | A | B |
|---|---|---|---|
| square 20 mm step, 0.2 m/s | held at the front casters | over | over |
| square 20 mm step, 0.8 m/s | held at the front casters | over, nose up 38° | over, nose up 8° |
| 20 mm cable protector, 0.2 m/s | held at the front casters | over | over |
| 20 mm cable protector, 0.8 m/s | held at the front casters | **goes over backward** | over, nose up 11°, then down 6° |
| either, in reverse, 0.2 or 0.8 m/s | held at the rear casters | over, nose within 4° | over, nose within 3° |

- **With nothing behind the drive wheels**, a caster pair climbing tilts the
  robot about the drive axle, so the drive tyres stay on the floor and keep
  pushing. In reverse the drive wheels meet the obstacle first and pull the
  casters up after them.
- **At full speed the hit on the casters throws the nose up.** A, its CG only
  88 mm ahead of its axle, goes over backward on the protector and pitches
  38° on the step. B's 148 mm holds it to 8-11°: it drives on, but its head
  swings about 20 cm, and past the protector's crest its nose falls up to
  6°, 12° with the drive held to 10.55 N·m. A known threshold is better
  crossed slowly.
- **The torque it takes.** Left to itself, the drive's speed loop gives up to
  17.1 N·m to cross a square step slowly and 9.3 at the protector, and the
  motors' 18 N·m peak at 0.8 m/s, except 14.0 backing over the protector.
  Held to 10.55 N·m a motor, the torque at the 8S1P pack's 2C current
  ([pack architecture](../studies/pack-architecture.md)) and less than the
  driver's decided 10.4 A cap leaves
  ([ADR-0006](../../docs/adr/0006-8s-pack-capped-driver-post-fuse.md)), B
  still crossed every step and protector, both ways and at both speeds.
- **A square edge from a creep has little margin.** A drive tyre needs a
  grip of 0.83 to climb a square 20 mm edge on its own
  ([motor test](motor-torque.md)), above the 0.8 assumed here, and B's tyres
  meet that edge once its casters are up, or first in reverse. Its slow
  square-step crossings rest on that assumed grip; the bevelled protector
  asks less of the tyres. A measured grip and the protector test settle it.
- The cable protector is ASSUMED: 20 mm high, 40 mm bevels (27°) and a 40 mm
  top.

## Stability: B close to v2, A far short

| | v2 | A | B |
|---|---|---|---|
| least tilt-table angle | 32.2°, backward with the rear casters swung in | 19.0°, backward | 30.5°, backward |
| tilt-table forward | 32.7° | 34.5° | 39.4° |
| tilt-table to the left | 39.7° | 37.5° | 37.1° |
| least steady push at the head | 36.1 N | 19.4 N | 33.7 N |
| shove at the least stable, for 0.10 s / 0.25 s | 194 / 91 N | 114 / 54 N | 198 / 94 N |

- **B tips backward over its drive axle 1.7° sooner** than v2 tips over its
  swung-in rear casters, and under a steady push 7 % lighter; a short shove it
  takes as well as v2. Its 30.5° clears [ADR-0003](../../docs/adr/0003-four-caster-support.md)'s
  27° comparison target. A, at 19.0°, does not.
- **Forward, B gains 47 mm of margin**: 207 mm from the CG to the front
  casters against v2's 159. The forward rigid-wall stop, which v2 meets only
  with the bumper, is to be checked again on the new layout.
- The sim agrees with the paper column within 0.5° fore and aft, 0.2° on A
  and B; sideways the sim's flat tyre edge adds 1.2-2.3°, as in the
  [tilt table](tilt-table.md).

## Driving: B within today's limits, A not

| | v2 | A | B |
|---|---|---|---|
| pulling away, or stopping in reverse, at the 2.71 m/s² cap | flat | flat | flat |
| the same at 4 m/s² | flat | rocks 2.2° | flat |
| the same at the motors' full torque | rocks 0.5° | rocks 6.1° | rocks 1.8-1.9° |
| up a 1:12 ramp, pulling away at the cap | nose lifts 0.2° | 2.0° | 0.1° |
| the hardest the tyres stop it, from 0.8 m/s | 3.21 m/s², in 100 mm | 2.78 m/s², in 115 mm | 2.75 m/s², in 116 mm |
| stops inside the cliff warning from | 0.80 m/s | 0.75 m/s | 0.75 m/s |

- **Braking is B's one real loss.** Stopping moves weight onto the casters and
  off a rear drive axle, so its tyres slip sooner: 116 mm to stop, not 100.
  The cliff warning, 117 mm ahead of the front casters
  ([accel and brake](accel-brake.md)), then covers a stop from 0.75 m/s, not
  the 0.8 cruise: either the cliff sensors move forward or the speed near a
  drop comes down.
- **B's cap is 2.83 m/s²** by [caster stability](../studies/caster-stability.md)'s
  rule, which holds the backward demand on a 1:12 ramp 1.5x inside the angle
  available; with the CG 10 mm further back it is 2.60. v2's is 2.71.
- **B's nose lifts in a free start above 5.81 m/s²**, well clear of the cap.
  With its drive wheels blocked, as against a step, the motors would have to
  turn the whole robot about the axle: that takes 40.6 N·m, and the two
  motors' peak is 36. It holds while the CG stays more than 132 mm ahead of
  the drive axle, and B has 148. **The new layout must keep the CG within
  that 16 mm.**
- A's cap would be 1.40 m/s², and its blocked wheels lift its nose at 23.5
  N·m: A would need software to keep it upright.

## Floors and turning

| | v2 | A | B |
|---|---|---|---|
| parked, each drive tyre on a flat floor | 127 N | 89 N | 80 N |
| least left on a drive tyre, a 5 mm bump under one wheel | 0 N, bump under a front caster | 40 N | 21 N |
| at 0.8 m/s over a 5 mm bar under the left wheels: heading turns | 7.5° | 4.3° | 2.9° |
| turning circle, as [base envelope](../studies/base-envelope.md) takes it | 731 mm | 876 mm | 1043 mm |
| with the bumper band built | 739 mm | 892 mm | 1068 mm |
| most torque a motor gives turning on the spot | 6.1 N·m | 7.3 N·m | 9.2 N·m |

- **Four rigid wheels are still one more than an uneven floor holds level**,
  so a bump under one wheel unloads another. B keeps 21 N on its lighter
  drive tyre where v2's goes to nothing. Over the bar at speed every layout
  has a drive tyre hop clear for an instant; B's heading moves least.
- **B turns about the middle of its rear axle**, so its front casters' swing
  sets a circle **1043 mm** across, **1068 mm** with the bumper band built to
  its reserved room, against v2's 731 and 739. In the sim the turn's centre
  wanders 2 mm, and the base outline sweeps 1001 mm against the 990 mm its
  geometry gives. Starting the turn takes 9.2 N·m from a motor while the
  casters swing round, above the rated 6 for a moment and inside the peak of
  18.

## How far to trust it

- **The layouts are made from v2's parts**, not drawn: the motor mounts moved
  whole, the spine left under the mast, B's grown rear estimated, and B's base
  colliding as v2's box, which nothing here touches. The new layout's CAD
  replaces all of it, and its CG decides the cap and the blocked-wheel margin.
- **Impacts are the sim's least reliable part.** The nose angles at 0.8 m/s,
  and A going over, rest on contact softness MuJoCo assumes: they say which
  layout is safer, not what angle a real robot reaches.
- **Steps and protectors use capsule tyres**, as the motor test does, which
  meet an edge truly.
- **ASSUMED**: everything `sim_model.py`, `motor-torque.py` and
  `accel-brake.py` assume - tyre grip 0.8, carpet rolling 0.18, the driver's
  speed loop - plus a tyre kept 10 mm inside the outline, the protector's
  shape and turning at 1 rad/s.
- **Not covered**: the mast foot's load as the nose rocks at a step; a wall
  behind the robot, the case the rear casters were placed for
  ([ADR-0022](../../docs/adr/0022-rear-casters-in-so-a-wall-meets-the-lid.md));
  B's base structure and its FEA.
