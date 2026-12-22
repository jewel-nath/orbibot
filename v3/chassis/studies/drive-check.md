# What the drive has to do

`python chassis/studies/drive-check.py` — plain Python, from `params.py`. It
computes the torque one wheel of this robot must deliver and checks the
selected motor, the ZLLG65ASM250-4096 V2.0, against it. The motor figures are
from its filed drawing; the web listing overstates rated torque and speed.

## What the robot needs

| | |
|---|---|
| sized on | **28.6 kg** modelled **+ 5 kg** arm allowance = **33.6 kg** |
| floor | low-pile office carpet, rolling µ 0.18 |
| duty | cruise 0.80 m/s, accelerating at 0.50 m/s² |
| bus | 26 V nominal, 8S LiFePO4 |

Rolling **59.4 N** plus accelerating **16.8 N** is **76.2 N**, shared by the
two driven wheels: **38.1 N** each going straight. The casters swivel, so a
pivot adds no scrub.

⚠️ **It sizes on an arm the baseline removed.** `MASS = ROBOT_KG +
ARM_ALLOW_KG`, and the baseline says the robot has no arm and no arm
allowance. The direction is safe — it makes the motor look worse, never
better — and dropping it would reduce a design case, which this study may not
do on its own. Whether that 5 kg stays as plain headroom is the owner's.

## Does the selected motor deliver it?

| motor | torque | speed | bus | kg | verdict |
|---|---|---|---|---|---|
| ZLLG65ASM250-4096 V2.0 | 3.30 N·m = 55 % | 88 RPM = 55 % | ok | 3.75 | ok |

What one driven wheel must deliver:

| case | N·m per driven wheel |
|---|---|
| cruise + accelerate, flat | 3.30 |
| a 5° ramp at cruise (the original brief's case) | 3.80 |
| a square 20 mm step | 5.44 to 9.13 |

The step band is the load share, which a rocking base moves: four contacts
are one more than a plane needs. 30 % of the robot on one wheel at the low
end, half the tyres' share; 50 % at the high. A square step is the pessimistic
reading of a cable protector, which is really a ramp. Against the motor's
6 N·m rated and 18 N·m peak all of it is comfortable; it matters once the
**driver** is capped to keep the pack inside its C rating, and then the
ceiling is no longer the motor's — see
[pack architecture](pack-architecture.md).

## The driver's settings against it

`decisions.py` caps each channel at **10.4 A** (`2014h`) and lets it peak at
**12.9 A** at most for 3.0 s. As torque a motor that depends on the motor's
torque per amp of **driver** current, which is **unmeasured**
([`vendor_specs.py`](../vendor_specs.py)). Climbing takes its low end, the
motor drawing's own 6 A for 6 N·m and 18 A for 18 N·m, with the working
figure beside it, each 10 % low; [caster stability](caster-stability.md)
carries the full range, whose high end only adds torque here.

| N·m per driver amp, 10 % low | at 10.4 A | over the 9.13 N·m step | at 12.9 A | over the step |
|---|---:|---:|---:|---:|
| the drawing's 1.000, 0.90 | 9.36 N·m | **1.03×** | 11.61 N·m | 1.27× |
| the working 1.270, 1.14 | 11.89 N·m | 1.30× | 14.74 N·m | 1.61× |

⚠️ **At the drawing's figure the cap holds the square step by 1.03×**, not
the 1.30× the working figure gives. The 5° ramp's 3.80 N·m keeps 2.5× even
there. The locked-wheel bench test in the
[validation plan](../../docs/validation-plan.md) measures the torque per amp.

## Traction is a condition, not a result

**157 N** of grip at a **60 %** share against **76 N** wanted. Traction binds
below a **28.9 %** share. The robot stands on the drive axle and one caster
pair, so on a level floor the tyres' share is statics: the CG's place
between the axle and the casters' contacts, trailing as they do driving
forward. The arm allowance is taken at the model's CG, and where it really
sits moves the share. The traction µ of **0.8** is untested. The bound is
mass-independent, so the arm allowance cannot flatter it.

## What it does not cover

- **The pass marks are chosen, not derived**: torque below 60 % of rated
  continuous and speed below 85 % of rated.
- **No test and no measurement.** Rolling resistance and traction µ are
  assumed, the weight share rests on the computed CG, and the motor's torque
  per amp of driver current is not measured.
- **Not a thermal or duty-cycle model.** Continuous rating is compared with a
  steady demand; nothing models a stall, a long ramp or a hot driver.
- **Not a controller study.** `params.ACCEL_CAP_MS2` is a controller limit;
  this sizes on the comfortable `ACCEL_MS2`.
