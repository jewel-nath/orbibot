# The pack is the tightest thing. What do the ways out cost?

`python chassis/studies/pack-architecture.py`

The owner's 32140 listing gives **2C–3C** continuous, which on an 8S1P string
is **30 to 45 A**. At the knee the drive draws **50.1 A** at the motor's own
rated torque and **60.6 A** at the end of the filed curve
([power-block.md](power-block.md)). There are three ways out: go **2P**, raise
the series count, or bring the peak down. This study prices them and chooses
nothing; [ADR-0006](../../docs/adr/0006-8s-pack-capped-driver-post-fuse.md)
kept 8S1P and capped the driver.

Cell sizes are measured ([battery-packing.py](battery-packing.py)); cell
currents come from a retailer listing, which is weaker evidence and gives
ranges. Every C figure below is a band.

## Geometry goes first, because it eliminates

Deck 1's top is at **Z 136** and the lid sits on the skirt at **Z 250**, so
**114 mm** is all the height there is. Cells lie on their sides, axes along X;
the usable width is battery-packing.py's, imported rather than re-derived:
**290.0 mm** at the pack's station, between the wheel wells.

Every pack is measured **held**, the way `params.py` holds the 4 × 2 pack the
model carries ([hold-downs](hold-downs.md)): the tray's fit and lip add
**3.5 mm** each side of the cells, and a pad and a 6061 bar **4 mm** over
them. Width, height and top Z below are the held pack's; the spare is what is
left across the deck and up to the lid.

| config | cells | arrangement | width | height | top Z | spare across | spare up |
|---|---:|---|---:|---:|---:|---:|---:|
| 8S1P | 8 | 4 across × 2 | 139.5 | 73.0 | 209.0 | 150 | 41 |
| **8S2P** | 16 | 8 across × 2 | 272.0 | 73.0 | 209.0 | **18** | 41 |
| 10S1P | 10 | 5 across × 2 | 172.6 | 73.0 | 209.0 | 117 | 41 |
| **10S2P** | 20 | — | — | — | — | **does not fit** | |
| 12S1P | 12 | 6 across × 2 | 205.8 | 73.0 | 209.0 | 84 | 41 |
| **12S2P** | 24 | 8 across × 3 | 272.0 | 106.0 | 242.0 | **18** | **8** |

**2P fits deck 1 at 8S and at 12S, not at 10S.** Eight cells across, held,
are **272.0 mm against 290.0 mm of deck**, so 8S2P lies in the same two layers
as 8S1P with its bars at Z 209, and 12S2P stacks those eight across three
layers with its bars at **Z 242**, under the lid's 250. 10S2P has no
arrangement: ten across is **338.2 mm**, and four layers put the bars at
**Z 275**.

⚠️ **The 18 mm is exactly what the bars' posts take.** It leaves **9.0 mm**
a side, and the pack the model carries stands its posts **9.0 mm** past its
lips. A 2P pack's posts would sit at the edge of the deck's clear width, and
no 2P hold-down is drawn.

## What survives, electrically

| | 8S1P | 8S2P | 10S1P | 12S1P | 12S2P |
|---|---:|---:|---:|---:|---:|
| nominal / full / knee | 25.6 / 29.2 / **20.0** | 25.6 / 29.2 / **20.0** | 32.0 / 36.5 / 25.0 | 38.4 / 43.8 / 30.0 | 38.4 / 43.8 / **30.0** |
| capacity | 15.0 Ah, 384 Wh | 30.0 Ah, 768 Wh | 15.0 Ah, 480 Wh | 15.0 Ah, 576 Wh | 30.0 Ah, **1152 Wh** |
| the pack can give | 30–45 A | **60–90 A** | 30–45 A | 30–45 A | **60–90 A** |
| string resistance | 14.4–24.0 mΩ | 7.2–12.0 mΩ | 18.0–30.0 mΩ | 21.6–36.0 mΩ | 10.8–18.0 mΩ |
| continuous draw at the knee | 19.7 A, ok | 19.7 A, ok | 15.7 A, ok | 13.1 A, ok | **13.1 A**, ok |
| at the motor's rated peak | 🔴 **50.1 A**, over both | 50.1 A, ok | ⚠️ 40.1 A, over 2C | ⚠️ 33.4 A, over 2C | 33.4 A, ok |
| at the curve's end | 🔴 **60.6 A**, over both | ⚠️ 60.6 A, over 2C | 🔴 48.5 A, over both | ⚠️ 40.4 A, over 2C | 40.4 A, ok |
| clear of the driver's 20 V floor | 🔴 **−1.2 V** | 🔴 −0.6 V | +3.8 V | +8.8 V | **+9.4 V** |
| pack mass | 2.82 kg | 5.22 kg | 3.42 kg | 4.02 kg | 7.62 kg |
| robot becomes | 28.65 kg, CG 247.7 | 31.05 kg, CG 241.9 | 29.25 kg, CG 246.2 | 29.85 kg, CG 244.7 | 33.45 kg, **CG 240.5** |

⚠️ Capacity here is the listing's nominal. `power-block.py` carries a higher
pack capacity, and the two are not reconciled.

**Only 12S2P clears the conservative 2C at every point**, and it is the
heaviest, at 33.45 kg. Neither voltage nor a second string alone does it.
Voltage moves 8S1P's "over both bands at two of three operating points" to
12S1P's "inside 3C everywhere, over 2C at the peak", and takes the knee from
sitting **on** the driver's minimum to **8.8 V above** it. A second string at 8S
carries the motor's rated peak inside 2C but not the curve's end, and its knee
still sits on the driver's minimum.

**The sag in volts is the same at every series count**: 0.72–1.20 V on one
string, 0.36–0.60 V on two. The watts are fixed, so current falls as voltage
rises while string resistance rises in step, and I × R does not move; a second
string halves the resistance and with it the sag. What changes with the
series count is what the sag is a fraction *of* (6.0 % → 4.0 % on one string)
and how far the knee starts above the driver's floor. At 8S1P the loaded
terminal is **below** the driver's 20 V minimum, and at 8S2P it still is;
ADR-0006 answers that with the BMS cutoff rather than the series count.

## Bringing the peak down costs nothing

**The driver's rated current is a register, not a fixed property**: CANopen
`2014h` and RS485 `2063h` set it anywhere in **0 to 15.0 A**. The drive branch
can be capped at source, the only way out that costs no parts and no space.

| config | pack at 2C | torque cap | phase current | of the motor's 18 N·m |
|---|---:|---:|---:|---:|
| 8S1P | 30.0 A | 10.55 N·m | 8.30 A | **59 %** |
| 8S2P | 60.0 A | 22.53 N·m | 17.74 A | **125 %** |
| 10S1P | 30.0 A | 13.83 N·m | 10.89 A | 77 % |
| 12S1P | 30.0 A | **16.73 N·m** | 13.17 A | **93 %** |
| 12S2P | 60.0 A | 22.76 N·m | 17.92 A | 126 % |

Each phase current is the torque cap over the working 1.270 N·m/A. The
motor's torque per amp of driver current is **unmeasured**
([`vendor_specs.py`](../vendor_specs.py)), so the driver setting that gives
each cap is too; the torque caps are the filed curve's and do not move.

At 2P the pack's 2C is past the motor's rated 18 N·m peak, so there the pack
is no longer the tightest thing in the chain. 12S2P's 22.76 N·m is the filed
curve's end: the pack could give more than the curve reaches.

That is what each pack could sustain **indefinitely** inside the conservative
2C. What the robot **needs** is [drive-check.md](drive-check.md)'s:

| what the robot needs | N·m | 8S1P cap | 12S1P cap |
|---|---:|---:|---:|
| cruise + accelerate, flat | 3.30 | 3.2× | 5.1× |
| a 5° ramp at cruise | 3.80 | 2.8× | 4.4× |
| a **square** 20 mm step, worst share | 9.13 | **1.2×** | 1.8× |

**So the 8S1P cap is enough.** 10.55 N·m covers the worst of those — a square
20 mm step with half the robot on one wheel, 9.13 N·m — with **16 %** to spare.
brief.md calls the real obstacle a **ramp**, which costs 3.80
and leaves **2.8×**. On this evidence 12S is not needed to make the pack work.
What 12S still buys is the 20 V floor — 8S1P's loaded terminal at the knee
sits **1.2 V** under it — a separate argument from torque, which ADR-0006
answered with the BMS cutoff, at least **2.8 V** a cell, rather than with the
series count.

⚠️ **The margin is smallest where the model is weakest.** The 9.13 N·m is the
moment to *start* the climb: no impact from arriving at speed, no tyre
deformation, on a load share that is statically indeterminate, and 16 % is
all that holds it. The ramp reading leaves 2.8×, and nothing in this repo
says which to design to.

ADR-0006 set the cap above this 2C figure, still inside the listing's 2C–3C
band, to keep margin against the drawing's Kt tolerance;
[branch-protection.md](branch-protection.md) works through the value chosen.
ADR-0006 weighs 8S1P against 12S1P only; 2P is priced here and chosen
nowhere.

## What this does not do

- **Chooses nothing.** The series count, the single string and the driver cap
  are ADR-0006's; no pack, cell or BMS is selected here.
- The C rating is a **retailer listing's range**; no datasheet is filed and
  every current here inherits that.
- The 2C–3C band is **continuous**. The listing states **no pulse rating**, so
  nothing here licenses a brief excursion.
- Geometry is **deck 1 only**, at the pack's adopted station. A pack that does
  not fit there might fit somewhere this does not look.
- **A higher series count is not free**: more cells, more balancing, a
  different BMS, a different charger, and **both DC-DC converters** —
  `power-block.py` models them as 24→19 V and 24→5 V, and a **43.8 V** full
  pack is outside that input. All of it lands in the power block, whose depth
  to spare [branch-protection.md](branch-protection.md) prints. 12S1P's four
  more cells want **66 mm** more width on the same deck, which it has, with
  84 mm still to spare.
- ⚠️ **Motor efficiency is not claimed to improve with bus voltage.** The filed
  36 V and 48 V curves do read higher, but they are load sweeps at their own
  speeds; the motors are sized at the brief's 0.8 m/s, and phase current is
  set by torque through Kt either way.
