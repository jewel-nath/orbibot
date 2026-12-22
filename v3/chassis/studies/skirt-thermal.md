# How hot the skirt gets, and what closes its vent

`python chassis/studies/skirt-thermal.py`

The base has a lid ([base-lid.md](base-lid.md)), closing the large top
opening. [vent-options.md](vent-options.md) prices ways to reopen a path for
air without choosing one — it finds the **foot gap**, not the top, is the
limit. This computes the temperature rise; it designs no vent and chooses
nothing.

## 🔑 The finding is a coupling, not a temperature

The skirt has an opening at the **bottom**: deck 1 is cut back at the wheel
wells, either side of the drive axle at the rear, and air comes up past the
tyre between the deck's edge and the skirt's foot flange, which hangs over
the well. A chimney needs one at the **top** as well, and
closing either end turns a ventilated box into a nearly sealed one.

- the **lid** in [base-lid.md](base-lid.md), which the approved exterior
  calls for, closes the top, and it is modelled;
- **option A** in [skirt-loads.md](skirt-loads.md), which grows deck 1
  outboard of the tyre to carry the unsupported skirt run, would close the
  bottom. [ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md)
  answered the run with the lid instead, so the foot gap stays open.

Neither study argued its change on thermal grounds.

## What is inside, and what is open

| | |
|---|---|
| heat inside | **92 W** — 80 W of hotel load that is in there, plus 12 W of driver loss |
| ambient | **25 °C** assumed. ⚠️ Nobody has set one |
| skirt wall | 1988 mm round × 114 tall = **2267 cm²** of 4 mm PETG |
| plan inside the wall | **2714 cm²** |

| opening | where | free area |
|---|---|---|
| **inlet** | the wheel wells, X −262…−98 either side: 333 mm of outline with no deck under it, open from deck 1's edge to the foot flange, 87 mm at the axle and less round the rear corner, 279 cm² of well in all, less the tyre, both ends of its motor and the rear guard's band standing in it | **74 cm²** with the axle at the top of its slot, 85 at the middle, 101 at the bottom |
| **outlet, without the lid** | open to the sky, less Deck2 | **2314 cm²** |
| stack height | inlet at the foot to outlet at the rim | 114 mm |

Air has to pass the whole well, from deck 1's underside at Z 130 to its top at
Z 136, where the foot flange hangs over it, so the inlet is the **narrowest
section over that height**, with everything that stands in the well cut at
the same plane. ⚠️ That is assumed: it takes the well as a duct and gives no
credit for air spreading sideways between planes. Below deck 1 the space
between the guard's blocks is open to the whole underside, so it is not part
of the duct. Each plane is summed on a half-millimetre grid over the well's
own shape, which runs into a rear corner's arc, inside the foot flange's
inner edge.

At every slot setting the narrowest plane is the lowest, Z 130: the tyre and
both motor ends narrow as they rise above their axle, and the guard's band
stops at Z 134. The axle's setting moves the tyre
and both motor ends with it, and it is not known until the wheel is fitted
(⚠️ assumed: the three settings bound it). The top of the slot governs, the
worst for heat, and every figure below takes its **74 cm²**. There, a side:

| closed at Z 130, the axle at the top of its slot | a side |
|---|---:|
| the 44 mm tyre, a chord of it at that plane | 68.2 cm² |
| the motor's inboard end, a chord of its radius at each distance inboard of the tyre | 11.0 cm² |
| its outboard end cover, the same outboard of the tyre | 9.6 cm² |
| the rear guard's band ([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)), from 4 mm off the tyre to the skirt wall | 13.8 cm² |

The wells leave **74 cm²**, and **101** without the guards. Counted open: the
4 mm gaps round the tyre, both motor ends and the guard, and the shell of the
guard's pocket round the end cover wherever the cover does not fill it. The
guard's top stands 2 mm under the foot flange; that ledge opens its band only
above Z 134, so it never widens the narrowest plane and does not change the
inlet. The build prints a different closure for the guard, 11.0 cm² a side,
because it measures the guard's own solid at its foot with its pocket empty;
here the band is cut where the air passes, at the same plane as the rest.
Deck 1's area, which conducts heat in the sealed case below, is the plan
inside the wall less the wells summed the same way.

## Without the lid — a chimney

For reference: buoyancy drives the flow when both openings are present — the
warm column inside is lighter than the air outside, so it leaves at the top
and is replaced at the bottom. Flow and rise depend on each other, so the pair
is solved rather than assumed. The opening's discharge coefficient is 0.6, the
usual value for a sharp-edged hole — ⚠️ assumed; nothing here measures it.

> **34.5 K** of rise → **60 °C** inside a 25 °C room, by the stack alone
> with the axle at the top of its slot; 31.3 K at the middle's 85 cm², 27.9 K
> at the bottom's 101.

PETG softens at **80 °C**. A mini PC wants its intake below about **35 °C**,
and 60 is well **above** that — ⚠️ though 35 is an assumption, not a figure
from the SER5 Pro's documentation, which is not filed here.

🔴 **That open-top rise is inside the sealed band below.** Through the 74 cm²
the wells leave, the stack alone is no clear gain on the walls alone. Each
bound leaves out the other path: with both at once — the stack, and the walls
with no lid on — at the same film band, the open box sits at **21 to 25 K**.
That is still one lumped air temperature from hand correlations.

## 🔴 With the lid — sealed, and what the foot decision would add

With no loop, heat leaves only through the walls: inside film, the material,
outside film, in series, and the surfaces in parallel.

| | |
|---|---|
| surfaces | 2267 cm² PETG wall + 2387 cm² aluminium deck + a 2314 cm² lid |
| air rise | **26 to 44 K** → **51 to 69 °C** |

At the top of that band the inside of the box is **69 °C** and PETG softens at
80. That is not a prediction of failure; it is the point at which the margin
stops being comfortable, computed with a model that cannot resolve the
difference between 51 and 69.

| case | inlet / outlet | air rise |
|---|---|---|
| no lid | 74 / 2314 cm² | **34.5 K** |
| the lid, as modelled | 74 / 0 | no stack — under 26–44 K |
| foot also closed (option A) | 0 / 2314 | no stack — under 26–44 K |
| both closed | 0 / 0 | no stack — under 26–44 K |

⚠️ **The three closed rows are bounded by the sealed case, not equal to it.**
One opening left still exchanges air, both ways through the same hole —
weakly, and by nothing this models. With the open top's 34.5 K itself inside
the 26–44 K band, they sit in that band, and where is a question a hand
correlation cannot answer. The current model, with the lid and the foot gap
still open, is one of these bounded rows, not the fully sealed figure.

## What this changes about the foot decision

The lid closes one end of the chimney the foot gap feeds. Option A in
[skirt-loads.md](skirt-loads.md) would close the other end, and the box would
move further into the sealed band rather than out of it. 🔑 **It would spend
the ventilation this model still has**, which is one reason ADR-0020 chose the
lid over it. The rear guards spend part of it: with the axle at the top of its
slot they close 28 of the 101 cm² the wells would leave without them.

A lid with a vent in it, a louvre in the skirt wall, or a fan would reopen a
loop, and choosing one is a design decision this study does not make. The
owner has made it: a fan blowing in through a filter
([ADR-0014](../../docs/adr/0014-filtered-intake-fan.md)), which makes the foot
gap the outlet — the same 74 to 101 cm², so the guards narrow the fan's outlet
as they narrow this inlet; [vent-options.md](vent-options.md) says what that
does. Nothing is drawn.

## What this is not

- **No CFD, no test, no measurement.** Steady state, hand correlations, one
  lumped air temperature for the whole box.
- **The film coefficients are a band, not a number** — 5–9 W/m²K inside and
  8–13 outside, radiation included at an assumed emissivity. The sealed answer
  is reported as a band for that reason and cannot be narrowed by arithmetic.
- **No component is checked at its own junction.** The mini PC, the BMS and the
  DC-DC converters all have their own limits and their own local air, and a
  lumped box temperature says nothing about any of them.
- **No ambient is specified.** 25 °C is an office guess; the robot's duty
  environment is not written down anywhere.
- **The inlet area is an estimate.** It treats each well as a clean duct whose
  narrowest plane is the opening, less the tyre's, both motor ends' and the
  guard's sections at that plane. The real path runs under the robot past the
  tyres, the guards, the end covers and the dropouts, and has losses this does
  not model — so the real ventilation is **worse** than 34.5 K, not better.
- **Nothing is decided here**: no vent is drawn, no fan is selected and no
  ambient is specified. The choice of a fan is ADR-0014's.
