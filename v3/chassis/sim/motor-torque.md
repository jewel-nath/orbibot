# Motor torque: can the motors drive it, and over a step?

`python chassis/sim/motor-torque.py --layout v2` prints the tables below;
`python chassis/sim/motor-torque.py --layout v2 --view step` plays the 20 mm step live,
`--travel 12` puts the drive wheels on springs, `--arm` adds the 5 kg arm
allowance, and `--list` names the cases.

[Drive check](../studies/drive-check.md) sizes the motor on three cases:
speeding up and cruising on carpet, a 5° ramp, and a square 20 mm step. This
drives the same three on low-pile carpet and reads the torque each drive
wheel's speed loop actually delivers. Carpet is rolling resistance, a drag on
every wheel's axle of μ 0.18 × its load × its radius, so it totals 0.18 of the
weight however the load is shared. Towing the robot with its motors off takes
**50.96 N** against the 50.48 N that gives. MuJoCo's own rolling friction was
tried first and dropped: it lets each contact hold a moment, and stood the
robot on one tyre.

## Carpet and ramp: the motors have plenty

Torque per drive wheel, N·m; the motor is rated 6, peak 18:

| case | 28.6 kg as drawn: paper | sim | 33.6 kg with the arm allowance: paper | sim |
|---|---|---|---|---|
| speeding up at 0.5 m/s² | 2.80 | 3.02 | 3.29 | 3.51 |
| cruising at 0.8 m/s | 2.18 | 2.21 | 2.57 | 2.58 |
| 5° ramp, cruising | 3.23 | 3.26 | 3.80 | 3.82 |

- **Cruising and the ramp agree with drive check within 1.5 %.** The hardest
  steady case, the ramp with the arm allowance, needs **3.82 N·m** of the 6
  rated. The wheels turn at **87 RPM**, 55 % of the rated 160, and the tyres
  never slip.
- **Speeding up takes 7 to 8 % more than drive check's figure.** Part of the
  gap spins the wheels up, which drive check leaves out - and the sim spins
  each wheel's whole motor, more than a hub motor's rotor really is. The rest
  is not traced.

## A step: the geometry stops it, not the motors

How far the robot gets into a square step on carpet:

| | 5 mm | 10 mm | 15 mm | 20 mm |
|---|---|---|---|---|
| as built, 0.2 m/s | held at the front casters | held at the front casters | held at the front casters | held at the front casters |
| as built, 0.8 m/s | held at the front casters | held at the front casters | held at the front casters | held at the front casters |
| drive wheels on 3 mm springs, 0.2 m/s | all wheels up | held at the front casters | held at the front casters | held at the front casters |
| on 6 mm springs | all wheels up | all wheels up | held at the front casters | held at the front casters |
| on 12 mm springs | all wheels up | all wheels up | all wheels up | all wheels up |

- **As built, the robot cannot get its front casters up even a 5 mm step.**
  The drive wheels sit between the two caster pairs. For the front casters to
  climb, the chassis has to tilt about the rear ones, and that lifts the drive
  axle **56 %** of the step's height: 2.8 mm at 5 mm, 5.6 mm at 10, 8.4 mm at
  15, **11.1 mm at 20**. The sim's tyres squash about 0.2 mm, so the drive tyres
  leave the floor, spin, and the robot comes to rest on its four casters. The
  motors are never short of torque: watched with `--view step`, the drive
  tyres lose their load in turn and spin while the robot stands still.
- **A real tyre squashes more than the sim's, by an amount nobody has
  measured**, so the real robot gets further than this one. To keep both
  tyres pushing up a 20 mm step, though, something has to let each drive wheel
  follow the floor 11.1 mm down while still carrying load.
- **On springs, all six wheels got up whenever the travel covered that
  rise**, and not otherwise: 3 mm of travel at 5 mm, 6 mm at 10, and 12 mm
  all the way to **20 mm**.
- **Then the drive wheels climb their own edge.** A lone wheel pressed slowly
  on a square edge climbs it on grip alone at a grip of **0.36** at 5 mm, 0.53
  at 10, 0.68 at 15 and **0.83 at 20**, above the assumed 0.8. The sim's robot
  got over 20 mm at 0.8 because it rocks as the wheels climb and the springs
  keep them pressed down. That is no margin to rely on; a bevel removes the
  question.
- **Drive check's torque to lift a drive wheel over 20 mm, 3.10-7.76 N·m as
  drawn, is inside the motor's 18.** Torque is not what holds the robot at a
  step; whether its drive tyres stay on the floor, and grip the edge, is.

What a real cable protector does is the physical test the
[validation plan](../../docs/validation-plan.md) already lists: one is bevelled
and narrow, not a square platform, which this does not model. If the robot
must cross 20 mm, the layout needs the drive wheels to keep about 11 mm of
loaded travel - a sprung drive wheel or sprung casters; 12 mm springs got the
sim's robot over every step it was given. That is a design decision; nothing
here changes the model or the studies.

## How far to trust it

- **The springs are crude.** Each drive wheel slides on a vertical spring,
  preloaded to its standing load. At the end of its travel it knocks: with a
  hard stop one knock flipped the robot at cruise, so the springs here have a
  soft stop and run only on the slow approach, and no torque is read from them.
  They show the mechanism, not a suspension design.
- **The step is square and wide**, a platform the robot drives up onto. A
  cable protector is a narrow bump with bevels.
- **For a step, each drive tyre collides as a capsule**, not the model's
  cylinder. MuJoCo meets a cylinder with a box's edge along the box face's
  normal, as if against a wall, and that stalls a tyre short of an edge it
  climbs. A capsule along the axle meets the edge along the line to its axle;
  its rounded ends do not matter in a straight run.
- **ASSUMED:** carpet rolling μ 0.18, tyre grip 0.8, the driver's speed loop
  (`sim_model.py`), a rigid robot on stiff contacts, and a careful approach
  speed of 0.2 m/s that nothing sets.
- **Not covered:** turning on the spot, motor heating and duty, and the
  driver's current cap, which [pack architecture](../studies/pack-architecture.md)
  takes up.
