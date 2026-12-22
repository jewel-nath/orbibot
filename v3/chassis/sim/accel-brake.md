# Accel and brake: can the robot tip itself over?

`python chassis/sim/accel-brake.py --layout v2` prints the tables below;
`python chassis/sim/accel-brake.py --layout v2 --view pull-max` plays one case live, and
`--list` names them all.

On a level hard floor the drive wheels follow a speed command that ramps at a
set rate - the controller's acceleration limit - or jumps at once (no limit),
which asks for the motors' full 18 N·m. Each manoeuvre is the worst way round
for its tip: pulling away with the casters turned in after a reverse, and
stopping with them trailing. "Reached" is the average over the event.

## What it found

| manoeuvre | the cap, 2.71 m/s² | no limit | standing on one caster pair takes |
|---|---|---|---|
| pull away from rest | 2.75 m/s², tyres grip, flat | 3.38 m/s², tyres slip, 0.54° | 6.22 m/s² |
| stop, going forward | 2.81 m/s², 114 mm, flat | 3.21 m/s², 100 mm, 0.44° | 6.38 m/s² |
| stop, in reverse | 2.82 m/s², 113 mm, flat | 3.54 m/s², 90 mm, 0.52° | 6.22 m/s² |

- **On a level floor the robot cannot tip itself over.** The hardest it ever
  pushes is about half what tipping takes; the worst pitch in any case is
  0.54°.
- **The tyres slip first, and the geometry says why.** The drive wheels sit
  between the CG and the casters. Pushing harder moves weight off them onto
  the caster pair it leans toward, so their grip falls as the demand rises.
  With the far pair off the floor, moments about the near pair cap the rate
  at μ g reach / (base + μ h): 3.63 m/s² pulling away and 3.37 m/s² braking
  at the grip of 0.8. The sim reaches 3.38 and 3.21, under that bound at
  every grip tried:

  | tyre grip | pull: sim / bound | stop: sim / bound | stops in |
  |---|---|---|---|
  | 0.6 | 3.04 / 3.19 | 2.80 / 2.91 | 114 mm |
  | 0.8 | 3.38 / 3.63 | 3.21 / 3.37 | 100 mm |
  | 1.0 | 3.71 / 3.96 | 3.52 / 3.72 | 91 mm |
  | 1.2 | 3.78 / 4.21 | 3.79 / 4.00 | 85 mm |

- **The cap sits inside the grip.** At 2.71 m/s² the tyres follow the
  command in every manoeuvre; above it they slip.
- **The cliff stop's 5.0 m/s² brake is not reached.** Asked for it, the robot
  stops at 3.14 m/s² average, in 102 mm. Put the sim's hardest stop,
  3.21 m/s², into build-layout-v2.py's own cliff arithmetic - a 117 mm
  warning and 20 ms of latency - and it stops in time up to 0.80 m/s, not
  0.99. That is arithmetic on assumed figures, not a speed limit.

**[Caster stability](../studies/caster-stability.md) now carries the same
bound**, with the CG on the axle as it takes it. **`build/build-layout-v3.py`
assumes no braking rate of its own**: its cliff arithmetic takes
`params.SIM_STOP_A`, the drawn v3's hardest stop in its own sim
([v3 in the sim](v3-in-the-sim.md)).

## How far to trust it

- **Contact softness barely moves it.** From a time constant of 5 to 50 ms
  the hardest pull runs 3.55 to 3.26 m/s², the hardest stop 3.18 to 3.60,
  and the worst pitch 0.09 to 2.29°.
- **The casters touch as spheres**, one patch each, as a crowned caster tyre
  does. As flat cylinders they scrubbed when they swung round after a
  reverse and dragged the robot from 0.8 to 0.1 m/s - an artifact, not a
  caster. The model starts them exactly turned in, the worst case for the
  pull; a real caster swings round within the first few centimetres.
- **ASSUMED:** tyre grip 0.8, no rolling resistance (a carpet slows the robot
  by itself), a rigid robot, and the driver's speed loop as an ideal one
  with an 18 N·m ceiling.
- **Not covered:** a ramp, a bump, a collision or a push. A wall stops the
  robot through its bumper, not its tyres, so this result says nothing about
  the forward tip into a wall the baseline rests on the bumper for.
