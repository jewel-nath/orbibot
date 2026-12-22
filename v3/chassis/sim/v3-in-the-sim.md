# v3 in the sim

The drawn v3, the [chassis plan](../design-plan.md)'s layout, in MuJoCo: what
each test here finds on it, set beside layout B wherever B has a figure. B is
v2's parts moved to the rear drive, the arrangement the owner chose the
layout from; its figures are v2's frozen record
([rear drive](rear-drive.md)) and do not change.

Every test in this folder runs on v3 unless told `--layout v2`
([README](README.md)), on the dump of v3's CAD that `export-sim-model.py`
writes. Every figure below is pasted from the tests' recordings in
[checks/recorded/sim/](../checks/recorded/sim/), and B's from v2's in
`checks/recorded/sim/v2/`. All of it is **computed**, on **ASSUMED**
contact, tyre grip and drive; none of it is tested.

## The model

On v3 the model weighs 28.651 kg against the CAD's 28.650, its CG
247.73 mm up and 143.31 mm ahead of the drive axle, where the build has
247.72 and 143.30. Two casters stand in front, stem casters on an ASSUMED
trail (`params.CASTER_TRAIL`), and the two hub motors at the rear, the drive
axle at X -180 and the base's rear edge at X -280, corners R150 in front and
R50 at the rear. Parked, it leans 0.105 deg and sinks 0.49 mm into the
floor, with 59.5 % of its weight on the drive wheels, where statics puts
59.6 % from the CG's lead over the axle and the casters' station: the
fore-aft split is set by statics. Four rigid wheels on a flat floor are one
more than statics settles, so the ASSUMED contact stiffness sets only the
split between the diagonals, which a test on the robot has to measure.

It meets the world through simple shapes, not the CAD's meshes: cylinders
for the tyres, spheres for the caster wheels, a box for the base and one for
the head, two for the column, its bare tube and its mast cover, and a box
round each drawn part that stands proud of those, each from its parts'
bounding box in the dump - the LiDAR on the lid's front, the depth camera,
its tongue and its screw head, the column's top plug's flange, the tilt
fork's plate and the fork bolts' heads. Of the tests here, only the overhang
test reaches those.

| | v3 | B |
|---|---|---|
| mass | 28.65 kg | 27.89 kg |
| CG ahead of the drive axle | 143.31 mm | 148.3 mm |
| CG height | 247.73 mm | 250.5 mm |
| parked, on the drive tyres | 59.5 % | 58 % |

v3's CG stands a little nearer its drive axle than B's and a little lower,
and its front casters a little further ahead of it; those set the
differences below.

## The plan's check

The chassis plan's step v3.10 asks for v3's tip, crossing and braking figures
within a few per cent of B's, or the difference named. **Met, computed**: the
tipping and braking figures fall within a few per cent of B's, every step and
protector B crossed v3 crosses too, at the same speeds and torques, and four
differences are named below - the push at the head forward and to the side,
the slow square step's torque in reverse, the load a bump leaves on the
lighter drive tyre, and how far the turn's centre wanders.

## Tipping

**The tilt table** tilts a table under the parked robot, brakes on, until it
tips. The paper column is caster-stability's geometry on v3's own CG:

| tips | casters | paper | v3 | B | difference |
|---|---|---|---|---|---|
| forward | trailing back | 40.52° | 40.40° | 39.4° | +2.5 % |
| forward-left | trailing back | 44.66° | 43.88° | 43.2° | +1.6 % |
| left | trailing back | 36.43° | 37.77° | 37.1° | +1.8 % |
| back-left | trailing back | 39.39° | 39.37° | 39.9° | −1.3 % |
| backward | trailing back | 30.14° | 30.03° | 30.5° | −1.5 % |
| side edge | turned in | 34.09° | 35.56° | none | |

- **Backward over the drive axle is the least**, at 30.03°, against
  caster-stability's bound of 30.05°, which no caster changes. Fore and aft
  the sim stands within 0.12° of the paper.
- **Sideways the sim stands longer**, by +1.34° to the left and right, since
  its flat-faced tyres roll onto their outer edge; at the side edge, the
  casters turned in along it, it tips at 35.56° against the 33.85° that
  base-envelope and the build print.

**The push at the head**, level and growing, wheels held, until it tips; the
paper is deck-load's point contacts on the packed CG:

| pushed | casters | paper | v3 | B | difference |
|---|---|---|---|---|---|
| forward | trailing back | 49.5 N | 49.4 N | 47.0 N | +5.1 % |
| forward-left | trailing back | 57.2 N | 57.0 N | 55.0 N | +3.6 % |
| left | trailing back | 42.8 N | 45.0 N | 43.4 N | +3.7 % |
| back-left | trailing back | 47.6 N | 47.4 N | 47.7 N | −0.6 % |
| backward | trailing back | 33.6 N | 33.5 N | 33.7 N | −0.6 % |
| side-edge | turned in | 39.2 N | 41.4 N | none | |
| most-stable | all trailing out | 80.0 N | 78.5 N | none | |

**A shove**, backward over the drive axle, the smallest half-sine peak that
tips it, a tip counted once the lean passes 35.12°, 5° past the 30.12° at
which its CG crosses the tyres' contacts. On a level floor the held tyres
roll as it leans, so it goes over by itself only past 41.75°, its CG over
the drive axle: each peak reads slightly low, which is conservative, and
B's were found by the same rule:

| lasting | v3 | B | difference |
|---|---|---|---|
| 0.10 s | 196.3 N, 12.5 N.s | 198 N, 12.6 N.s | −0.9 % |
| 0.25 s | 93.6 N, 14.9 N.s | 94 N, 15.0 N.s | −0.4 % |
| 0.50 s | 60.4 N, 19.2 N.s | none | |
| 1.00 s | 44.5 N, 28.4 N.s | none | |

- **Backward, the push that tips it is B's within a per cent**: 33.5 N
  against deck-load's 33.6 N, and a 0.10 s shove takes 5.85 times the steady
  push.
- **Named: forward and to the side the push is larger than B's**, by more
  than a few per cent forward. v3's front casters stand further ahead of its
  CG than B's did, which widens its support forward and to the side, and the
  paper column, from v3's own geometry, finds the same.

## Braking and pulling away

From 0.8 m/s, on a level hard floor, at rising limits up to the motors' full
torque, each manoeuvre the worst way round for its tip:

| | v3 | B | difference |
|---|---|---|---|
| the hardest the tyres stop it, from 0.8 m/s | 2.85 m/s², in 112 mm | 2.75 m/s², in 116 mm | +3.6 % |
| pulling away at the 2.71 m/s² cap | stays flat | stays flat | none |
| pulling away, no limit | rocks 1.9°, settles | rocks 1.8° | |
| stopping in reverse, no limit | rocks 1.9°, settles | rocks 1.9° | none |
| the cap by caster-stability's rule | 2.75 m/s² | 2.83 m/s² | −2.8 % |
| the steady pull that tips it back over the drive axle, paper | 5.675 m/s² | 5.81 m/s² | −2.3 % |

- **Going forward the tyres slip before it tips.** Braking moves weight onto
  the casters and off the rear drive axle: the hardest stop is 2.85 m/s² in
  112 mm against the paper's slip at 3.00 m/s², it pitches 0.28° at most,
  and the casters would take 8.38 m/s² to tip it. v3 stops harder than B
  because its CG stands lower and further behind its front contact patches.
- **That stop skids the drive tyres.** The grip sets it, so 2.85 m/s² is the
  most the tyres give and the best case for distance, not a stop the
  controller commands.
- **Pulling away, and stopping in reverse, it leans back over the drive
  axle.** At the cap the tyres grip and it stays flat; above it the sim's
  tyres slip, and at the motors' full torque it rocks 1.9° and settles. The
  paper's tyres hold to the tip, at 5.67 m/s², so the cap, enforced by the
  controller, and the tilt-stop are what keep it from tipping itself back.
- **The stop rests on the grip.** From 0.8 m/s the tyres stop it at
  2.37 m/s² at a grip of 0.6 and at 3.56 m/s² at a grip of 1.2, under the
  paper's 2.47 and 3.82; contact softness moves it only between 2.85 and
  2.88 m/s².

## The cliff stop and the cruise cap

Each front cliff sensor, turned 15° forward, meets the floor at X 323.2. Its
warning is the gap from there back to the front casters' contact patches,
and each caster's wheel trails its pivot whichever way it last rolled. The
sim's hardest stop from 0.80 m/s is 2.85 m/s² in 112 mm, and at that rate,
after 20 ms of ASSUMED latency, a stop ends inside the warning at speeds up
to these:

| the casters | the warning | a stop ends inside it at speeds up to |
|---|---|---|
| trailing, driving forward | 148.2 mm | 0.86 m/s |
| sideways, after a turn | 108.2 mm | 0.73 m/s |
| leading, just after a reverse | 68.2 mm | 0.57 m/s |

From the cruise cap, 0.75 m/s, the sim stops it at 2.84 m/s² in 99 mm: with
the casters trailing the stop ends inside the warning, and turned sideways or
leading it does not. Each of these stops skids the drive tyres, the best case
for distance, not a stop the controller commands. From the cap, after the
20 ms of ASSUMED latency, the warning asks for 2.11 m/s² with the casters
trailing, 3.02 sideways and 5.28 leading, and the tyres give 2.84 at the
ASSUMED grip of 0.8: the sideways and leading cases ask for more. Ramped
down from the cruise cap at the controller's acceleration cap,
`params.ACCEL_CAP_MS2`, 2.71 m/s², the drawn v3 stops at 2.64 m/s² in
107 mm, its tyres gripping,
which leaves the stop path 56 / 2 / none ms of latency inside the warning
with the casters trailing / sideways / leading, against the 20 ms ASSUMED.

`params.SIM_STOP_A`, the 2.85 m/s² from 0.8 m/s, is the stop the build's
and the cliff study's arithmetic take, and from the cap it leaves the path
from sensing to braking 66 ms with the casters trailing, 13 sideways and
none leading ([cliff view](../studies/cliff-view.md)).

⚠️ **That is arithmetic on assumed figures, not a speed limit.** The grip and
the latency are ASSUMED and the driver's braking is a speed loop, so no
speed is set from it, and nothing in it lowers the cruise cap or lifts it:
0.75 m/s stays the owner's provisional operating limit until stops are
measured ([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)),
**not** a safe speed. The [validation plan](../../docs/validation-plan.md)
measures the stops, with the casters trailing and leading.

## Crossing a step and a cable protector

From rest on carpet, into a square 20 mm step and the bevelled cable
protector, 40 mm bevels and a 40 mm top (ASSUMED), forward and in reverse;
each cell is what happened, the most the nose rose and fell, and the most
torque a motor gave:

| from rest on carpet | v3, at the 18 N·m peak | B, at the 18 N·m peak | difference in torque | v3, held to 10.55 N·m | B, held to 10.55 N·m |
|---|---|---|---|---|---|
| step, forward, 0.2 m/s | over, +3/-0°, 16.6 N.m | over, +3/-0°, 17.1 N.m | −2.9 % | over, +3/-0°, 10.5 N.m | over, +3/-0°, 10.5 N.m |
| step, forward, 0.8 m/s | over, +9/-2°, 18.0 N.m | over, +8/-2°, 18.0 N.m | none | over, +7/-2°, 10.5 N.m | over, +7/-2°, 10.5 N.m |
| step, reverse, 0.2 m/s | over, +0/-3°, 17.2 N.m | over, +0/-3°, 16.3 N.m | +5.5 % | over, +0/-3°, 10.5 N.m | over, +0/-3°, 10.5 N.m |
| step, reverse, 0.8 m/s | over, +0/-3°, 18.0 N.m | over, +0/-3°, 18.0 N.m | none | over, +0/-3°, 10.5 N.m | over, +0/-3°, 10.5 N.m |
| protector, forward, 0.2 m/s | over, +3/-3°, 9.5 N.m | over, +3/-3°, 9.3 N.m | +2.2 % | over, +3/-3°, 9.5 N.m | over, +3/-3°, 9.3 N.m |
| protector, forward, 0.8 m/s | over, +11/-6°, 18.0 N.m | over, +11/-6°, 18.0 N.m | none | over, +9/-11°, 10.5 N.m | over, +10/-12°, 10.5 N.m |
| protector, reverse, 0.2 m/s | over, +3/-3°, 9.0 N.m | over, +3/-3°, 8.8 N.m | +2.3 % | over, +3/-3°, 9.0 N.m | over, +3/-3°, 8.8 N.m |
| protector, reverse, 0.8 m/s | over, +3/-3°, 14.1 N.m | over, +3/-3°, 14.0 N.m | +0.7 % | over, +3/-3°, 10.5 N.m | over, +3/-3°, 10.5 N.m |

and at the cruise cap, which B was not run at:

| at 0.75 m/s, the cruise cap | at the 18 N·m peak | held to 10.55 N·m |
|---|---|---|
| step, forward | over, +7/-2°, 18.0 N.m | over, +6/-2°, 10.5 N.m |
| step, reverse | over, +0/-3°, 18.0 N.m | over, +0/-3°, 10.5 N.m |
| protector, forward | over, +10/-10°, 18.0 N.m | over, +9/-5°, 10.5 N.m |
| protector, reverse | over, +3/-3°, 13.4 N.m | over, +3/-3°, 10.5 N.m |

- **Every crossing is made**, both ways, at 0.20, 0.75 and 0.80 m/s, at the
  peak and with each motor held to 10.55 N·m, the torque at the pack's 2C
  current: with nothing behind the drive axle, the front casters climbing
  pitch the body about it and the drive tyres keep the floor, 3.22° at
  20 mm.
- **The torques follow B's within a few per cent**, and the nose's swing
  within a degree at the speeds sampled, but for one, **named**: the slow
  square step in reverse, where the drive tyres meet the square edge first,
  takes a little more than B's, still under the peak. A torque peak at a
  step or the protector is an impact: it moves with the timestep and the
  contact's softness by more than the differences against B, that one's
  included, so they are within the sim's own spread. The nose's fall past
  the protector's crest swings with speed between and around the speeds
  sampled ([threshold crossing](../studies/threshold-crossing.md)).
- **Past the protector's crest the nose falls** 10° at the cap and 11° at
  0.80 m/s held to 10.55 N·m, as B's fell 12° ([rear drive](rear-drive.md)).
  These are impacts, the sim's least reliable figures, and known thresholds
  are crossed slowly
  ([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).
- **The slow square step rests on the grip and the contact's softness.** A
  lone drive tyre pressed slowly on a square 20 mm edge climbs it on grip
  alone only at a grip of 0.83, and the tyre's here is 0.8, so the step is
  climbed on the contact's softness as well as the grip: the bevelled
  protector, the obstacle v3 must cross, asks less.

## Driving on carpet

The torque per drive wheel against drive-check's, as drawn at 28.7 kg and
with the arm allowance at 33.7 kg; the motor is rated 6 and peaks at 18:

| case | paper, as drawn | v3, as drawn | paper, with the arm allowance | v3, with it |
|---|---|---|---|---|
| speeding up at 0.5 m/s² | 2.81 N·m | 3.02 N·m | 3.30 N·m | 3.51 N·m |
| cruising at 0.8 m/s | 2.19 N·m | 2.21 N·m | 2.57 N·m | 2.59 N·m |
| 5° ramp, cruising | 3.24 N·m | 3.26 N·m | 3.80 N·m | 3.82 N·m |

Cruising, the wheels turn at 87 RPM, 55 % of the rated 160, and the tyres
slip at most 0.001 m/s. Into a square step on carpet, at 0.2 and 0.8 m/s,
it gets all wheels up at 5, 10, 15 and 20 mm, where v2's six wheels are held
at its front casters ([motor test](motor-torque.md)); drive-check's torque to
lift a drive wheel over 20 mm is 4.64-7.77 N.m, inside the 18 N.m peak.

## A bump, and turning on the spot

| | v3 | B | difference |
|---|---|---|---|
| parked, each drive tyre on the flat | 84 N | 80 N | +5.0 % |
| least left on a drive tyre, a 5 mm bump under one wheel | 24 N | 21 N | +3 N, +14 % |
| over a 5 mm bar under the left wheels at 0.80 m/s, the heading turns | +3.0° | +2.9° | +3.4 % |
| turning circle, base-envelope's | 1043 mm | 1043 mm | none |
| with the bumper band built | 1068 mm | 1068 mm | none |
| the base outline sweeps in the sim, against its geometry | 999 mm (990) | 1001 mm (990) | −0.2 % |
| the turn's centre wanders | 6 mm | 2 mm | +4 mm |
| most torque from a motor, turning | 9.2 N.m | 9.2 N.m | none |

- **Named: the bump's load.** Four rigid wheels are one more than an uneven
  floor holds level, so a bump under one wheel unloads another, and how much
  is left rests on the contact stiffness the model assumes. v3's heavier
  drive tyres keep a little more than B's: a difference of a few newtons on a
  rigid four-point support, which only a test on the robot can measure.
  Over the bar at speed a drive tyre hops clear for an instant, as B's did;
  at the cap the heading turns +3.1°.
- **Named: the turn's centre** wanders a few millimetres more than B's in
  two full turns at 1.0 rad/s on carpet; the sweep and the torque match
  B's.

## An edge above the lid: the overhang test

v3 tips back over its drive axle, so when its column or its head meets an
edge above it and the drive keeps pushing, its tyres keep their grip and it
can drive itself over. [overhang.md](overhang.md) has the test and its tables.

- **At ADR-0031's desk edge, 715 mm up**, square and with each motor at its
  peak, it goes over 3.01 s after first contact at 0.20 m/s and 0.75 s after
  it at the cruise cap. At the cap a square edge anywhere from 559 to
  1084 mm and 1119 to 1222 mm up takes it past its balance, 41.7° nose-up on
  the level, the head free or held; lower down, the LiDAR standing proud of
  the lid's front holds it up.
- **What the tilt-stop must do**, each limit with the edge grip it takes.
  At the edge's ASSUMED grip of 0.5, at the cap on a hard floor, a brake
  binds at 32.0° of base pitch and a release, no torque, at 16.3°. The
  braking limit has no floor: it falls as the grip falls and is still
  falling at a frictionless edge. From a 0.20 grip up a braking stop must
  act by 20.1° of base pitch, 0.34 s after first contact, the base pitching
  78°/s; over every grip, down to 0.00, by 12.3°, 0.25 s after first
  contact, pitching 64°/s. A release must act by 14.0° from a 0.20 grip up
  and by 10.5° over every grip, resting on the floor's drag. These are a
  pitch limit and a reaction time computed on the model, with nothing in
  hand but an ASSUMED 1.0° margin: the software phase sets its own trigger
  below them by what its detection and the driver take. They are not a safe
  speed, and not from any sensor's frame rate. Set that low, a trigger
  stands within a few degrees of the nose's own rise as it crosses the
  cable protector at the cap (the crossing table above), and known
  thresholds are crossed slowly.
- **Wedges the tilt-stop never sees.** Short of the 20.1° trigger the robot
  wedges with the drive pushing on under an edge up to 450 mm high, on the
  LiDAR or the column; at 1100 mm, on the fork bolts' heads or the fork's
  plate; and turned 60° at 1300 mm, on the head. The steady push, what the
  drive puts through the part for as long as it pushes, is robust: up to
  2253 N on the fork bolts' heads. The most push, an impact, is a hit this
  model cannot size. The owner chose a stall stop for it, the software
  stopping the drive when it pushes without moving
  ([ADR-0036](../../docs/adr/0036-stop-the-drive-when-it-pushes-without-moving.md)).
- **On the LiDAR**, where it wedges short of that trigger, the steady push
  across it reaches 330 N and its moment about the adapter 11.8 N·m, while
  it presses down up to 388 N. Its mount is sized for one load, 15.6 N·m
  about the adapter's underside from 515 N across it
  ([LiDAR mount](../studies/lidar-mount.md)), and not for a push down.
- **A saved robot has little in hand at rest.** Braked on carpet at the
  latest trigger that saves it at the desk, it rests leaning on the edge
  1.0° short of its balance, and a 1.0 N pull back at the head, the 1:12
  ramp or a 1° slope takes it over; on a hard floor, unpowered, it drops
  back onto its wheels. Backing out at 0.10 m/s stands it up: the stop
  alone does not hold it, backing out does, and that is the software
  phase's next move after the stop.
- ADR-0031's review ran B into the same case; its runs are not in the repo,
  so no figure of B's stands beside these.

## How far to trust it

- **Contact is the model's, not the CAD's.** The tyres are cylinders, and
  capsules for a step, and the caster wheels spheres. The base is a
  square-cornered box from the lid's top down to deck 1's underside, so the
  parts that hang lower - the dropouts, the bumper, the axle nuts, the tie
  brackets, the rear guards and the cliff sensors - are no contact shapes
  and no test here reaches them, while its square corners, outside the drawn
  rounded ones, drive the overhang test's turned-edge cells. The column is
  two boxes, its bare tube below the mast cover and the cover up to the top
  plug; the head is a box; and the boxes round the parts that stand proud of
  those are their parts' bounding boxes, which square off round parts - the
  LiDAR's head, the mast cover's rounded corners, the bolt and screw heads.
  The depth camera's bracket and pivots and the fork's arms have no shape
  of their own, and the CAD's meshes are only drawn, so anything else drawn,
  the bumper band among it, meets nothing.
- **Each hub motor's whole mass**, its stator and shaft included, rides the
  wheel body and turns with the tyre (ASSUMED).
- **Impacts are the sim's least reliable part.** The nose's angles at speed,
  the protector's fall past its crest and the hit on an overhang's edge rest
  on contact softness MuJoCo assumes; they compare layouts, not predict the
  robot. The steady figures barely move with it: from a time constant of
  0.005 to 0.050 s the steady push at the head stays at 33.4 to 33.5 N.
- **ASSUMED**, every one in `sim_model.py` and the tests: tyre and floor
  grip 0.8, drive-check's untested traction μ; carpet rolling 0.18; the
  table's grip 1.5 and an overhang's 0.5; the casters' trail, swivel and
  axle damping; the driver's speed loop as a pure gain with an 18 N·m
  ceiling at the motor's rated speed; a rigid robot; and the cable
  protector's shape.
- **The split between the diagonals is not a result**: four rigid contacts
  are one more than statics settles, so how the load divides left and right
  between the drive tyres and the casters follows the stiffness the model
  gives each. The fore-aft split is statics', from the CG's lead over the
  axle and the casters' station.
- **Not covered**: the driver's real braking, its ramps and faults, and any
  power-off brake, none of which is modelled; a wall behind the robot; the
  column's and the decks' flex; the bumper band and the sensors themselves;
  ramps steeper than 5°, and floors other than carpet and a hard level one.
  The [validation plan](../../docs/validation-plan.md) holds the physical
  tests these stand in for.

## Running it

`pip install mujoco` first. After each build of v3, export its dump once
under FreeCAD, then run any test bare for its numbers, `--view` to watch one
case and `--video FILE.mp4` to record it:

```
"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/sim/export-sim-model.py
python chassis/sim/view-model.py --check
python chassis/sim/tilt-table.py
python chassis/sim/accel-brake.py
python chassis/sim/head-push.py
python chassis/sim/motor-torque.py
python chassis/sim/rear-drive.py
python chassis/sim/overhang.py
```

`python chassis/sim/record-run.py` runs them all on v3 and keeps the result
in `output/sim-runs/<date>-<time>/`, each test's output, a video of each demo
and a README of how it was run; `--layout v2` runs v2's set instead. The
figures this page quotes are held to the recordings, which
`python chassis/checks/check-figure-drift.py --record sim/NAME` makes, one
test by name, and which the guards find stale when a file a test read moves
([chassis README](../README.md)).
