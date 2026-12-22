# No fuse is modelled now, and the BOM asks for four

`python chassis/studies/branch-protection.py`

[components.md](../../components.md) lists **branch fuses** as TBD. This study
takes each branch off the pack bus and asks what a fuse on it needs, what is
missing, and what the fuses cost the [power block](power-block.md). It uses
two decisions from
[ADR-0006](../../docs/adr/0006-8s-pack-capped-driver-post-fuse.md) — the
driver's rated current is **capped**, and the pack's main fuse is an MRBF **on
the battery terminal** — and the most a channel's **peak** current is set
to, by ADR-0031, and chooses no fuse, rating, conductor or position.

## The branches off the pack bus

At the LiFePO4 knee, where current is worst.

| branch | W | A | what bounds its peak |
|---|---:|---:|---|
| drive, 2 × motor via the driver | 304 | **15.2** | the driver as set: at most **12.9 A/ch** motor-side, **3.0 s** |
| DC-DC 24 → 19 V rail | 72 | 3.6 | the converter's rating, not specified |
| DC-DC 24 → 5 V rail | 16 | 0.8 | the converter's rating, not specified |
| driver logic and fans | 10 | 0.5 | assumed, and small |
| all of it | 402 | **20.1** | |

There are four because `power-block.py` models exactly two converters. Its own
figure for the same robot is **19.7 A**; the difference is the converters'
**9 W** of loss at an assumed 90 %. That study counts a hotel watt at the load,
and a fuse on the pack side sees it through the converter.

## One requirement is fully determined

**Every fuse on this pack must interrupt 859 to 1197 A**, the dead-short range
[deck-bonding.md](deck-bonding.md) computes. That is the breaking capacity, not
the rating: what the fuse must clear without arcing over. It follows from the
pack and the loop alone, so no missing datasheet blocks it, and it applies to
the smallest branch as much as to the drive. **A fuse that opens at 5 A still
has the whole pack behind it.**

## The drive branch can be rated. The other three cannot.

A fuse sits between two numbers: the branch's real peak, which it must pass
indefinitely, and the conductor's limit, below which it must open.

- **What the drive branch must pass indefinitely is the cap.** At `2014h` =
  **10.4 A** per channel, 10.4 A × **1.270 N·m/A**, the working Kt, =
  **13.21 N·m** per motor;
  read through the filed curve's own Pin column over the 20.0 V knee, the
  branch carries **31.5 A** pack-side. That is **56 %** of the **56.1 A**
  envelope the hardware can ask for without the cap. It is a *configured*
  number, not a measured one.
- **The hardware rating does not bind.** 2.1 gives **15 A** per channel
  continuous and **30 A** for **3.0 s**, motor-side phase current. At the
  working Kt, 15 A is **19.05 N·m**, more than the motor's **18 N·m** peak, so
  the motor binds first. At the motor drawing's
  1.0 N·m/A, 15 A is **15.00 N·m**, under that peak, and the driver's rating
  binds first; the cap binds before either, so the register had room either
  way.
- **The driver's supply plug carries both channels.** The build takes the
  driver's supply at its left channel's end alone (`params.driver_end_rooms()`,
  **ASSUMED**). The manual
  gives a DC and a GND place at each end, 3.1.1 and 3.1.2, and both
  quick-start guides, 2.1, say either end may supply the driver, or both
  together. Fed at one end, its one DC and one GND place carry the whole
  drive branch: **31.5 A** at the cap, continuously, and **39.6 A** at the set
  peak for up to 3.0 s, at the working Kt; at the cap at the upper
  1.796 N·m/A, **45.6 A**. 🔴 **No filed document rates the plug or its
  places**: neither the manual nor the drawing gives a terminal's current, so
  it is unknown, a question for the supplier. Fed at both ends, each end
  carries about half, shared by its wires' resistance.
- **Neither converter has a specified rating**, and **no conductor is chosen
  anywhere in this repo**, so the other three branches have neither end.

**The cap alone does not bound the transient**, and a fuse is chosen off
exactly that part of its curve: `2012h` allows **200 % of rated for 3.0 s**
by default. [ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)
sets the most a channel peaks at: `2012h` at **124 %** of the 10.4 A rating
and `2015h`, the maximum current, at **12.9 A**. No filed document says
whether `2012h` multiplies the configured rating or the hardware's 15 A,
where 124 % is **18.6 A**, so `2015h` clamps it either way.
[ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)
sets each channel's peak at or below that, from the weighed CG and the
torque per amp the bench measures, and a fuse is priced at the most. At
**12.9 A** a channel gives **16.38 N·m** per motor at the working Kt and
**18.02 N·m** at Kt +10 %, the motor's rated 18 N·m peak. The filed curve prices it at
**44.1 A** on the pack side for the whole bus at the 20.0 V knee, **39.6 A**
of it the drive branch, for up to 3.0 s.

⚠️ **It is a setting, not a measurement.** Nothing is written to a driver
yet, and the locked-wheel bench test in the
[validation plan](../../docs/validation-plan.md) confirms the driver clamps
there. Until it does, the bound that stands is the **hardware's 30 A** per
channel for 3.0 s, **38.10 N·m** per motor — past the filed curve's
22.76 N·m, so nothing filed prices it.

The same limit gives the fuse its time axis. The driver faults on **Overload
after 3.0 s at 124 % of rated** as set, so a *load-side* overcurrent on the
drive branch **cannot outlast 3.0 s**. The drive fuse must therefore **not**
open before the driver does, or it turns a recoverable Overload fault into a
robot that needs a fuse changed to move again. Only a real **short** outlasts
the driver's own protection, and that is the 859–1197 A case above.

## The pack-side fuse: both ends, and a home

[deck-bonding.md](deck-bonding.md) showed it has to sit *at* the pack, because
a short from the pack's own positive terminal to the deck bypasses anything
downstream, and ADR-0006 put it on the battery terminal. Its rating must be
above the pack-level peak and below the pack's own discharge limit, which the
owner's 32140 listing gives.

| | |
|---|---:|
| pack, 8S1P — one string carries everything | |
| max continuous discharge, 2C–3C | **30 to 45 A** |
| the whole bus at the cap | **36.0 A** |
| of which the drive branch is | **31.5 A** |
| the same branch uncapped | **56.1 A** |
| the whole bus at the set peak, for up to 3.0 s | **44.1 A** |

**The cap puts the bus inside the pack's band**: 36.0 A is **2.40C** on a cell
the listing rates 2C–3C; uncapped, the branch alone is over both ends. **The
pack is still the tightest thing in the chain** — the driver's hardware
(30 A/channel motor-side) and the motor (18 N·m peak) both allow more — and
the cap is a configured restraint, not headroom the pack grew. Of the three
ways out [pack-architecture.md](pack-architecture.md) prices, this is the one
ADR-0006 took, and it rejected 12S. The other, 2P, fits deck 1 at 8S and 12S;
pack-architecture.md prices it and nothing chooses it.

⚠️ **All of it at the working Kt.** The motor's torque per amp of driver
current is **unmeasured** ([`vendor_specs.py`](../vendor_specs.py)). The cap,
10.4 A, on the whole bus at the 20.0 V knee, at
[caster stability](caster-stability.md)'s three cases:

| N·m per driver amp | torque a motor | the whole bus |
|---|---:|---:|
| 1.000, the motor drawing's | 10.40 N·m | 29.7 A, 1.98C |
| 1.270, the working figure | 13.21 N·m | 36.0 A, 2.40C |
| 1.796, the upper case | 18.68 N·m | **50.0 A, 3.34C** |

So the cap keeps the bus under the listing's optimistic 45 A only up to
**1.61 N·m/A**. The locked-wheel bench test in the
[validation plan](../../docs/validation-plan.md) measures it.

🔴 The listing quotes *continuous* only and states **no pulse rating**, so
nothing licenses a brief excursion, and the set peak is exactly one:
**44.1 A**, **2.94C** for up to 3.0 s — above the conservative 30 A and only
**0.9 A** under the optimistic 45 A.

**Selectivity** has a window only between the bus's **36.0 A** and the
optimistic **45 A**, **9.0 A** wide. At the conservative 30 A there is none,
because the bus at the cap already sits above it, and the set peak, 44.1 A
for up to 3.0 s, sits 0.9 A under the top. It is a *listing's range*, not a
datasheet's number. Nothing here picks a fuse from it.

## 🔴 The blade fuse costed here cannot break the fault

An ATO/ATC blade fuse interrupts **1000 A** against the **1197 A** above.
[fuse-families.md](fuse-families.md) lists the families that can — MIDI/AMI
at 2000, MRBF at 5000, ANL at 6000, Class T at 20000 — and **not one of them
starts below 30 A**, because they are battery-main fuses. Not one covers a
0.5 A branch. The fix is a **topology** question, not a bigger fuse.

The blade parts stay costed below because the **packing** question is the
same either way: a MIDI holder is 52 × 28 × 25 mm against the blade holder's
50 × 22 × 20.

## The conductor, from first principles

Volts lost in a 2.0 m round trip of copper, at the drive branch's 15.2 A
continuous and its **31.5 A** at the cap:

| mm² | at continuous | at the cap | % of the bus |
|---:|---:|---:|---:|
| 1.5 | 0.34 V | 0.71 V | 3.5 % |
| 2.5 | 0.20 V | 0.42 V | 2.1 % |
| 4.0 | 0.13 V | 0.26 V | 1.3 % |
| 6.0 | 0.09 V | 0.18 V | 0.9 % |
| 10.0 | 0.05 V | 0.11 V | 0.5 % |

**Resistive drop only.** It says nothing about what the insulation will take,
which is what an ampacity table is for, and no cable is specified.

## What the fuses cost the block

Four branches need a fuse each, and `power-block.py` models **none**: the pack
main is on the battery terminal, and all four branch fuses are missing from
the block. The depths are asked in the corner's **175 mm** width, which
`power-block.py`'s own corner search finds, clear of the room the model
reserves round the driver, and each is the shallowest tray that search finds
from the largest part's short side up: a fit found is a proof, and a
shallower one may still exist.

| | depth needed | change | mass |
|---|---:|---:|---:|
| the block with no fuse in it | 80 mm | | |
| as a 4-way blade fuse block | **94 mm** | +14 mm | +0.070 kg |
| as 4 inline blade holders | **94 mm** | +14 mm | +0.120 kg |

All three fit inside the **105 mm** the model reserves. With the old pack main
still in the block, the bare block needed 84 mm, and a blade block or inline
holders 100 mm: the main leaving took the bare block from 84 to 80 mm and the
fused block from 100 to 94 mm. That does not pay for the fuses, which want
94 mm against the 84 the bare block needed with the main in it.

The deck has the depth for either. `power-block.py`'s own `hosts()` checks
every 1 mm station on deck 1, asking 3 mm to every neighbour, the reserved
room among them, and to the deck edge:

| tray, 175 mm wide | stations | 3 mm in X too |
|---|---:|---:|
| 175 × 80 | 43 | 37 |
| 175 × 94 | 27 | 21 |
| 175 × 105 | **10** | 7 |

> **112 mm is the deepest tray that lands at all.** The model reserves 105,
> which lands at 10 stations and at 7 with 3 mm demanded in X as well. **The
> margin in depth is 32 mm** past the 80 mm the bare block needs and 7 mm
> past the reservation, and the fuses want 14 mm of it: the corner takes
> a four-way blade block or four inline holders.

🔴 Both arrangements are built from **blade** parts, which cannot break the
fault, and the MIDI holder that can is larger than the blade holder costed
here (above).

⚠️ **That is not a verdict on the fuses.** The branch fuses may belong at the
pack end too, and no study puts them there yet. Reshaping the block, moving
it, or fusing at the pack are all open. **None is chosen here.**

## What this does not do

- **This decides nothing**: no fuse, no rating, no breaking-capacity part, no
  conductor, no branch-fuse position, no fuse-block choice, no routing. The
  main fuse's place is ADR-0006's.
- The rail split is **assumed** for two of the four branches, and only moves
  current between them, never the total.
- The **1.0 m** run is assumed; nothing in the model routes a cable.
- The converters are boxes with a mass and **no electrical specification**.
- What would firm up the main fuse's window is one document that is not
  filed: a **32140 cell datasheet**. The pack's discharge band is a retailer
  listing's range.
- `hosts()` and the packing search are `power-block.py`'s, so a fit **found**
  is a proof and a fit **missed** is not a proof of impossible.
