# The column has a stiffness and no requirement

`python chassis/studies/column-stiffness.py` — plain Python, no FreeCAD.
Computed, not measured, not tested.

`build-layout-v3.py` prints *"column stiffness 24.2 N/mm, 0.6 mm head sway at
6.4 m/s², 15.7 Hz first mode"*, and [build-layout-v3.md](../build/build-layout-v3.md)
records it. This asks what those figures mean.

## Two independent routes to the same number

Everything here is worked from `params.py`; the build-layout column is read from
that script's recording. So the agreement **is** the check.

| | here | build-layout |
|---|---:|---:|
| tip stiffness | **24.17 N/mm** | 24.2 N/mm |
| first mode | **16.76 Hz** | 15.7 Hz |
| sway at 6.4 m/s² | **0.58 mm** | 0.6 mm |

A 40 × 40 × 2 tube in 6061-T6 from Z 146 to Z 1072, standing in the base plug
and free above its upper cross bolts at Z 215: **I = 73365 mm⁴**, free length
**856 mm**, E = 69000 MPa, and `3EI/L³` with nothing subtler in it.

The stiffness agrees to **0.1 %**. The frequency is **6.8 %** apart, and that is
the tip mass: the model puts **2.013 kg** above the column top, a cantilever
adds **33/140** of its own **0.70 kg** at the tip, and the total is
**2.179 kg**. `build-layout-v3.py`'s figure is near but not the same, and
**neither file says which parts it counted**.

## What actually shakes it

| | |
|---|---:|
| drive wheel at 0.8 m/s | 1.47 Hz |
| motor at 160 RPM continuous | 2.67 Hz |
| the first mode | **16.8 Hz** |

The mode sits **11×** the wheel's rotation and **6×** the motor's. Nothing
periodic on this robot comes near it.

> ⚠️ **A step is not periodic.** Rolling a 20 mm cable protector at 0.8 m/s is
> an impulse, and an impulse excites every mode there is. What decides how
> long the head then rings is **damping**, and no damping is modelled anywhere
> in this repo.

## 🔑 Head height costs more here than it costs the base

`build-layout-v3.py` sweeps these same heights against **tipping** and has a
pass/fail for it: against a rigid-wall stop the tallest head keeps **5.7 mm**
of its **211 mm** of front support, so every row passes without the bumper,
while from 1600 mm up the backward tip over the drive axle falls under its
target. Stiffness goes as 1/L³, so it falls away faster still, and there is
nothing to fail against.

| head | L mm | k N/mm | f Hz | sway mm |
|---:|---:|---:|---:|---:|
| 1200 | 856 | 24.17 | 16.76 | 0.58 |
| 1300 | 956 | 17.35 | 14.14 | 0.81 |
| 1400 | 1056 | 12.88 | 12.13 | 1.10 |
| 1500 | 1156 | 9.82 | 10.54 | 1.46 |
| 1600 | 1256 | 7.66 | 9.27 | 1.89 |
| 1700 | 1356 | 6.08 | 8.23 | 2.39 |
| 1800 | 1456 | 4.92 | 7.37 | 2.99 |

Over that range the stiffness falls **4.9×**, the mode drops from **16.8 Hz**
to **7.4**, and the sway grows **5.2×** — while the tipping check's front
spare against a rigid wall falls to **5.7 mm**.

> 🔴 **This is not a resonance finding.** Even at 1800 mm the mode is still
> **5×** the wheel. It is a **missing criterion**: no document says how much
> head sway is acceptable, or how low a first mode may go, so not one of those
> rows can be called pass or fail.

## What this does not do

- **No damping, no measurement, no test, and no limit is proposed.**
- The column is a uniform cantilever built in at the base plug's upper cross
  bolts. The plug's own give — the bolts' clearance and the spigot's fit — the
  deck under it and the bracket at the top are all taken as **rigid**, and none
  of them is.
- The head is a point mass at the **column's top**, not at Z 1200 where it
  actually sits, so the real sway is **larger** than this.
- The 6.4 m/s² is the collision case — see
  [build-layout-v3.md](../build/build-layout-v3.md) — not a driving load.
