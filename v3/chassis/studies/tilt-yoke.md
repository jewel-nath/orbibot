# What the tilt yoke has to do

`python chassis/studies/tilt-yoke.py`

[ADR-0007](../../docs/adr/0007-sleeved-petg-joints-printed-yoke.md) decided
the yoke is **printed**. [yoke-fork.md](yoke-fork.md) sizes the fork that
answers this study's open joints; what follows is what that work was for.

| | |
|---|---|
| as drawn | a **fork**: `TiltFork`, `ColumnTopPlug`, `ForkSleeves` |
| its mass | **0.902 kg** |
| what tilts on it | **1.407 kg** of head |
| tilt range | −20° to +10° |

## 1. 🔴 The holding torque, and the comment that says there is none

`build-layout.py` lays the head out about the tilt axis and concludes:

> *"the panel is **centred** on it, so the servo holds a nearly balanced head…
> 0.3 kg at 15mm is **0.04 N·m** of imbalance — nothing to the servo."*

That 15 mm is a Z offset, and gravity acts along Z: upright it is not a lever
at all. What *does* make a lever is the offset across **X**, which the
comment never computed. ⚠️ **This section's figures are taken about the
rear-bracket axis** that [ADR-0008](../../docs/adr/0008-tilt-axis-over-the-column.md)
replaced with the column centreline (X 0.0); no current holding-torque figure
exists for the real axis.

| axis taken at | X | holding |
|---|---:|---:|
| the yoke's mid-depth | −45.0 | **0.690 N·m** |
| the yoke's front face | −30.0 | 0.483 N·m |
| the head's back face | −27.5 | 0.448 N·m |

🔴 **0.690 N·m against the comment's 0.04 — 17 times it.** The head is a
**1.41 kg cantilever 50 mm in front of its own pivot**, and something has to
hold that, whatever the axis. Through the tilt range the holding torque never
drops below **0.665 N·m**, so nothing can let the drive go loose.

🔴 **And no servo is selected.** `TiltServo` is a 0.30 kg box, **21 %** of the
head it moves, and nothing in [components.md](../../components.md) names a
part or a torque.

## 2. 🔴 A shove backdrives it

`params.SHOVE_N` is **515 N** and it lands at Z 1200, the tilt axis. Where on
the head it lands decides everything:

| applied at | Z | about the axis |
|---|---:|---:|
| the head's top edge | 1305 | **54.1 N·m** |
| the display centre | 1215 | 7.7 N·m |
| the axis itself | 1200 | 0.0 N·m |
| the head's bottom edge | 1095 | **54.1 N·m** |

🔴 **54.1 N·m against 0.690 of holding: 78 times.** A shove on the head's edge
turns the tilt whatever the drive is, unless the drive is self-locking or
braked — `CLAUDE.md` forbids assuming a power-off brake, and nothing states
one either way. This may be the right behaviour, a head that gives rather
than breaks, but it is undecided, and a head that gives has to have somewhere
to give *to*: see [tilt-stops.md](tilt-stops.md).

## 3. The section is not the problem

The shove reaches the column too. From Z 1200 down to the column top at
**1071.5** is 128.5 mm, so the yoke's own section carries **66.2 N·m**:

| section | stress | vs PETG |
|---|---:|---:|
| solid, 120 × 30 | 3.68 MPa | 12.2× |
| shelled at 2.5 mm | 8.25 MPa | 5.5× |

Both clear it comfortably; the box is generous for what it carries.

## 4. The joint to the column

The fork joins the column by a **spigot inside the tube's bore**, sized in
[yoke-fork.md](yoke-fork.md) §6 and §9. ⚠️ This script's sections 5 and 6
still size a socket outside the tube against a column cover the model no
longer has; read yoke-fork.md, not those sections.

## 5. What it weighs

The fork is **579 cm³ across three parts** — `TiltFork` in PETG,
`ColumnTopPlug` and `ForkSleeves` in 6061 — and **0.902 kg at Z 1084**:

| | kg | vs the box | robot CG |
|---|---:|---:|---:|
| the box, 25 % infill | 0.232 | +0.082 | +2.7 mm |
| the box, solid | 0.633 | +0.483 | +15.5 mm |
| **as drawn** | **0.902** | **+0.752** | **+22.5 mm** |

🔴 **The drawn part is heavier than this study's own worst case.** The band
above priced a *printed box*; the joint needed **metal**: `ColumnTopPlug` is
**0.309 kg** of 6061 on its own — **34 %** of the whole fork — and no
estimate anywhere priced it, because a box has no plug.

All of it sits at **Z 1084**, high above the robot's CG; the updated group
mass and moment shares are in [build-layout-v3.md](../build/build-layout-v3.md).
⚠️ The arms print at **100 % infill**, because the stresses in
[yoke-fork.md](yoke-fork.md) are taken on the solid section the CAD shows.

## What this does not do

- **This study draws nothing itself**; the fork it describes is drawn by
  `build-layout-v3.py`.
- ⚠️ **Sections 1 and 2 are computed about the rear-bracket axis**, which
  ADR-0008 replaced. They stand as the reason the axis moved, not as live
  figures for the current one — **no holding-torque figure exists for the
  X 0.0 column-centreline axis**.
- It still selects no servo, no bearing and no drive, and the end stops
  ADR-0008 made load-bearing are not designed: see
  [tilt-stops.md](tilt-stops.md).
- The head's mass is the **modelled** one, and four of its five parts are
  assigned masses rather than weighed — the servo among them, and it is the
  part that does not exist.
- **No dynamics.** A head that is accelerated, or stopped, asks more of the
  drive than a head that is held, and nothing in this repo computes that.
- PETG at 45 MPa is **assumed**, as in every study that touches this
  material.
