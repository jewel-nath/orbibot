# What comes back when this robot slows down

`python chassis/studies/regen.py`

[The baseline](../../docs/current-baseline.md), [components.md](../../components.md)
and order-plan.md all carry a brake resistor and an open
question about the BMS's behaviour under regen, and
brief.md states the premise: *"regenerative braking raises
DC bus voltage. This robot decelerates constantly, so the BMS and bus need
overvoltage protection."* This study multiplies that out. It chooses no
resistor, no BMS and no controller limit.

## The floor decides, and the floor is not a requirement

Rolling resistance on the carpet this repo assumes takes **1.77 m/s²** out of
the robot on its own. The design deceleration is **0.50 m/s²**. A robot that
coasts down faster than the rate it is asked to stop at **has to be driven to
stop that gently** — so at the design rate on carpet there is nothing to
regenerate at all, and the motors are still pushing.

> Regen begins only below **μ = 0.051**. `params.ROLL_MU` is **0.18**.

| floor | μ | coasts down at |
|---|---|---|
| carpet, `params.ROLL_MU` | 0.180 | **1.77 m/s²** |
| hard floor, typical | 0.015 | 0.15 m/s² |
| hard floor, best case | 0.008 | 0.08 m/s² |

⚠️ Only the first row is the repo's own assumption. The other two are textbook
bands for a smooth hard floor, filed nowhere, and they are here to show which
way the answer moves — **not** to specify a floor.

## The whole energy is small enough to be the answer

| | |
|---|---|
| at 0.800 m/s | 9.2 J in the body + 1.2 J in the wheels = **10.4 J** |
| at 1.449 m/s | 30.1 J + 3.9 J = **34.0 J** |
| the pack holds | 397 Wh = 1428 kJ, so a full stop is **0.0024 %** of it |

The second speed is where the motor's own filed continuous point — 6 N·m at
160 RPM — puts a 173 mm wheel. **No top speed is frozen anywhere**; 0.8 m/s is
the figure `params.py` uses for the forward-collision case.

The wheels hold **12 %** of it, and it comes back through the same path as the
rest.

## Stopping — mean power at the shafts

| floor | at 0.50 m/s² | at 1.50 | at 2.71 |
|---|---|---|---|
| carpet, `params.ROLL_MU` | drives | drives | **20 W** |
| hard floor, typical | 7 W | 28 W | 53 W |
| hard floor, best case | 9 W | 30 W | **55 W** |

At 1.449 m/s. **2.71 m/s²** is not a choice — it is the tipping cap the
baseline already sets on commanded acceleration, and the robot may not brake
harder than it may accelerate. So 55 W is the ceiling of this table, not a
typical figure.

> **55 W at the shafts is 1.1 to 1.4 A into the 25.6 V pack** — **0.07 to
> 0.09 C** on 15.5 Ah cells. The pack does not notice it.

⚠️ The generating efficiency is an assumed **55–70 %** band. The filed 24 V
curve is a *motoring* curve and cannot be read backwards; this pack sits at
25.6 V nominal and 29.2 V full, so even the motoring points are off their test
voltage.

## Going down a ramp, which is the case that lasts

A stop is over in under a second. A descent is not, so this is the column a
brake resistor would be sized on.

| floor | 1:20 | 1:12 | 1:8 |
|---|---|---|---|
| carpet, `params.ROLL_MU` | drives | drives | drives |
| hard floor, typical | 8 W | 15 W | 25 W |
| hard floor, best case | 9 W | 17 W | 26 W |

At 0.8 m/s. A descent regenerates only once it is steeper than μ: **10.2°** on
carpet, **0.9°** on a typical hard floor. 1:12 — the common accessible
gradient — is 4.8°, so on carpet the robot **drives itself down the ramp** and
on a hard floor it does not.

## What this settles, and the one thing it does not

Nothing above comes near **100 W**. On the repo's own assumed floor, nothing
above regenerates at all except an emergency stop, and that is 20 W.

🔴 **But the resistor's job is not the energy.** It is the case where the pack
will not take the current at all — a pack already at its **29.2 V** full
charge, or a BMS that has opened its charge path to protect the cells. Then
even 55 W has nowhere to go and the bus rises until something clamps
it. That is brief.md's actual concern, it is a
**topology** question rather than an energy one, and **it is not modelled
here**. It is also the likeliest moment for it: a robot is fully charged at the
start of its run, which is before its first stop.

**The driver's overvoltage trip is filed: 75 V** (V4 manual, 2.1). Against a
29.2 V full pack that is **2.6×** the bus, so whatever clamps a rising bus
here, it is very unlikely to be the driver. That says nothing about what the
**pack or the BMS** will take, which is the actual worry.

## Charge current is fine; charge temperature is not

The owner's 32140 listing gives a standard charge of **0.5C** — **7.5 A** on a
15 Ah cell. The worst regen anywhere above is about **1.4 A** into the pack, so
there is roughly **5×** the headroom. Charge current is not a constraint here.

🔴 **The constraint is temperature, and nothing in this repo has it.**

| | |
|---|---|
| discharge range | **−20 to +60 °C** |
| charge range | **0 to +45 °C** |

**Regen is charging.** Below freezing a LiFePO₄ cell plates lithium and is
damaged permanently — so a robot regenerating at −5 °C is harming its own pack
while driving perfectly well, and the discharge range says it may legitimately
*be* there. **Nothing in this repo reads a pack temperature**, and no document
says regen must be inhibited below 0 °C.

That is a requirement this study can state and cannot settle: **who** inhibits
it — the BMS, the driver's configuration, or the software — is a decision
nobody has taken.

## What this is not

- **No transient, no bus model, no BMS model, no test.** Steady-state power and
  energy from the mass and speeds already in the repo.
- **No floor, ramp, duty cycle or top speed is a requirement** in this repo.
  Every one of them is an assumption, and the sign of the answer depends on the
  first.
- **Whether the driver regenerates at all is not modelled** — a driver can
  freewheel or brake into its own resistor instead, and which this one does is
  a configuration question nobody has filed.
- **How much of its 30 A per channel the driver will source the other way is
  not filed** — 2.1's figure is a discharge-side rating, and nothing states it
  holds in regen.
- `ROLL_MU` is used here as **rolling resistance**, which is what it measures.
  It is an assumed 0.18 for low-pile office carpet and has not been measured
  on any floor this robot will cross.
- **Nothing is decided**: no resistor, no BMS rating, no controller limit, no
  floor.
