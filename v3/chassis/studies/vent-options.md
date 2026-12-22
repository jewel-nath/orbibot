# The lid closed the chimney. What does reopening it cost?

`python chassis/studies/vent-options.py`

[skirt-thermal.md](skirt-thermal.md) computed the rise and said in its own
closing lines that it *designs no vent and chooses nothing*. The lid and its
seat are in the CAD, so the case that study calls **sealed** is the current
model. This prices the ways back out, and **chooses nothing either**.

| | |
|---|---:|
| heat inside | **92 W** |
| ambient | 25 °C — assumed, and there is still no specification |
| the box today | inlet **74 cm²** at the foot, outlet **zero** — 74 to 101 cm² over the axle's slot, the top of it worst for heat and taken here; there the rear guards close 28 of the 101 cm² the wells would leave without them |
| so | **26 to 44 K** → **51 to 69 °C**, against PETG softening at **80** |

Every number here comes from `skirt-thermal.py` — the heat, the geometry, the
stack solver, the sealed bound and the two run in parallel are imported, not
retyped, so a change to the film-coefficient band moves both studies at once.

## 🔑 First: the inlet is the bottleneck

This is the finding, and it was not what anyone was looking for.

| | |
|---|---:|
| the foot gap | **74 cm²**, with the tyre, both ends of its motor and the rear guards' bands standing in it |
| the top the lid closes | **2314 cm²**, 31 times it |
| an **infinite** outlet over that inlet | **34.5 K** |
| what the whole 2314 cm² gives | **34.5 K** |

Two openings in series can never beat the smaller of them. The top is 31
times the foot, so it is barely in the calculation: **by the stack alone the
entire open top is worth under 0.1 K.**

🔑 **The stack's ventilation is not the lid's to give.** It is the foot's, and
the lid only has to not block it. Whatever a vent is worth below, the foot
caps it, not the vent's own area — and the number that matters is not on this
page's subject at all.

## Option 1 — a vent in the lid

Read against the sealed band, 26 to 44 K — the walls alone, with no flow —
and the **34.5 K** the whole open top gives by the stack alone. Neither of
those bounds includes the other path, so each row also carries **both at
once**: the stack, and the walls with the lid less the vent, at the same film
band, solved together at one air temperature.

| vent | of the opening | stack alone | both paths | stack alone against the band |
|---:|---:|---:|---:|---|
| 25 cm² | 1.1 % | 73.6 K | 22.1 to 31.9 K | above it |
| 50 cm² | 2.2 % | 50.7 K | 20.0 to 27.2 K | above it |
| 100 cm² | 4.3 % | 39.9 K | 18.4 to 24.0 K | inside it |
| 150 cm² | 6.5 % | 37.1 K | 17.9 to 23.1 K | inside it |
| 200 cm² | 8.6 % | 36.0 K | 17.7 to 22.8 K | inside it |
| 300 cm² | 13.0 % | 35.2 K | 17.7 to 22.6 K | inside it |
| 500 cm² | 21.6 % | 34.8 K | 17.9 to 22.7 K | inside it |
| 1000 cm² | 43.2 % | 34.6 K | 18.6 to 23.2 K | inside it |
| no lid | 100 % | 34.5 K | 20.8 to 25.1 K | inside it |
| sealed | 0 % | — | 26.3 to 44.5 K | the band itself |

🔴 **The stack-only bound never falls below the walls-only low end.** The
inlet's own ceiling, **34.5 K** under an infinite outlet, is above the sealed
band's 26 K. By the stack alone, from **69 cm²** a vent beats the band's bad
end, 44 K, and past **247 cm²** the rise is within 1 K of the ceiling, so the
extra area is spent on nothing.

🔑 **Neither bound includes the other path.** A real box with a vent loses
heat both ways, and run in parallel at the same film band **every vent beats
sealing end for end** — 25 cm² by 4.3 K at the band's low end and 12.6 K at
its high. The coolest row is 300 cm², 17.7 to 22.6 K: past it, the lid's
conduction lost to a larger vent outweighs what the extra area carries, and
with no lid at all the box is at 20.8 to 25.1 K. That is still one lumped air
temperature on the same film band; where the box really sits, only a
measurement says.

The same question the other way round — pick a rise, read the area the stack
alone takes. The targets are the sealed band's two ends among steps down past
the inlet's ceiling, hottest first:

| target | area | |
|---:|---:|---|
| 44.5 K | 69 cm² | 3.0 % of the opening |
| 36.5 K | 172 cm² | 7.4 % |
| 35.5 K | 247 cm² | 10.7 % |
| 35.0 K | 351 cm² | 15.2 % |
| 34.3 K | none reaches it | |
| 26.3 K | none reaches it | |

No area reaches 34.3 K or the band's low end by the stack alone: the inlet's
own ceiling is 34.5 K, and no outlet can beat it.

⚠️ **What it costs is sky in the compartment the lid exists to close.**
[ADR-0009](../../docs/adr/0009-lidar-rises-and-the-lid-gets-a-seat.md) refused
**35 cm²** of it to keep the pedestal's host, so the stack alone's 69 to 247
is 2 to 7 times a cost already refused once. And the lid is the one surface a
person looks down onto, which is
[ADR-0002](../../docs/adr/0002-warm-simple-exterior.md)'s subject and not this
study's.

## Option 2 — a louvre in the skirt wall

A louvre sits below the top, so the stack is shorter. Rise goes as the **cube
root** of height, which is a weak dependence.

| at Z | stack | 200 cm² | 300 cm² |
|---:|---:|---:|---:|
| the lid | 114 mm | 36.0 K | 35.2 K |
| 240 | 104 mm | 37.1 K | 36.3 K |
| 230 | 94 mm | 38.4 K | 37.5 K |
| 210 | 74 mm | 41.6 K | 40.6 K |

🔑 **Dropping the outlet to Z 210 costs 5.6 K at 200 cm²**, by the stack
alone. Every row is inside the sealed band. What rules a
louvre is what else is already in that wall: the two ToF
windows, front and rear at **Z 190**, the LiDAR waist slot, and the seam strips
that lap **15 mm** past every seam. None of that is modelled here.

⚠️ And it lets dust in **at height**, onto deck 1 — where a vent in a
horizontal lid lets it fall straight in, and a louvre can at least be angled to
shed it. Neither is designed and neither is rated.

## Option 3 — a fan

Forced flow does not care about the stack at all.

| air rise | m³/h | CFM |
|---:|---:|---:|
| 10 K | 28.4 | 16.7 |
| 15 K | 19.0 | 11.2 |
| 20 K | 14.2 | 8.4 |
| 25 K | 11.4 | 6.7 |

⚠️ **These are small** — a 40 mm fan is rated near 10 CFM and an 80 mm near 30.
But both of those are **free air**: through an opening they give less, by an
amount their own curve sets and nothing here models. The **1.5 W** assumed for
the fan is added to the load first, because a fan clears its own heat before
anything else.

🔴 **And a fan still needs the holes.** It moves air between two openings; with
one of them shut it stirs the box and pumps nothing. Every row above assumes
the foot gap stays open.

🔴 **Blowing in, the foot gap is the fan's outlet, and the guards close over
a quarter of it.** [ADR-0014](../../docs/adr/0014-filtered-intake-fan.md)
has the air leave by the wells; with the axle at the top of its slot the rear
guards
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md))
close 28 of the 101 cm² the wells would leave without them, so 74 remain. The
flow a rise needs does not change — the table above holds. Pushing it out
through the smaller opening does: the outlet's own share of the pressure goes
as one over its area squared, **1.9 times** what it would be without the
guards. What that costs in flow only the fan's own curve says, and no fan,
filter or grille is selected. The fan is the only option on this page that
gets near the mini PC's assumed intake.

## ⚠️ And if the foot closes too

[skirt-loads.md](skirt-loads.md) option A grows deck 1 outboard of the tyre and
closes the foot. It was proposed for **load**, not for heat, and
[ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md) answered the
load with the lid instead, so the foot gap stays open.

🔴 **It would take the inlet, which is the one that matters.** A vent in the
lid with no inlet is not a loop, a louvre high in the wall with no inlet is not
a loop, and a fan across one hole is not a loop. Every option on this page
would then need a **new inlet cut somewhere else**, and none is proposed.

So the two changes are not independent — which is what `skirt-thermal.py`
found when it said whichever is decided first spends the ventilation the other
was also going to spend. This does not improve on that; it prices what
spending it costs to undo.

## What this does not do

- **It chooses nothing.** The owner chose a filtered intake fan, blowing in so
  the foot gap is the outlet
  ([ADR-0014](../../docs/adr/0014-filtered-intake-fan.md)). Nothing is
  selected: no fan, no area, no position, no screen, no filter, no ambient.
- 🔴 **A vent area is not a vent.** Free-area ratio, louvre pitch and blade
  angle, a dust screen and an ingress rating all take some of it back, and **a
  screen alone can take half**.
- **No component is checked at its own junction.** The mini PC's 35 °C intake
  in `skirt-thermal.py` is assumed, not filed.
- The sealed bound is a **band**, 26 to 44 K, and every verdict above is read
  against it rather than against a number.
- Steady state, hand correlations, one lumped air temperature — no CFD, no
  test, no measurement. Good for telling a ventilated box from a sealed one;
  not good for predicting whether a particular part survives.
