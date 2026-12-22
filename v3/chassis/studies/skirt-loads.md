# What a skirt panel carries over a wheel well

`python chassis/studies/skirt-loads.py`

[shell-splitting.md](shell-splitting.md) finds that the skirt's foot flange
**does not close**: where deck 1 is cut back for a wheel well, either side
of the drive axle at the rear, a rear corner panel's foot has no deck under
it. This puts numbers on the ways to answer
that, and lists each panel's footing and foot bolts. It does **not** choose,
and it designs no fastener;
[ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md) chose on
these numbers, and the lid ties every panel's top edge.

🔑 **The geometry is checked before anything is computed from it.** The
flange's footing is worked out here from `params.py` alone and held against
the figure `build-layout-v3.py` measured in the solid model:

| panel | here | model |
|---|---:|---:|
| `BaseSkirt_FL` | 100.0 % | 100.0 % |
| `BaseSkirt_L` | 100.0 % | 100.0 % |
| `BaseSkirt_BL` | 50.1 % | 50.1 % |
| `BaseSkirt_B` | 100.0 % | 100.0 % |
| `BaseSkirt_BR` | 50.1 % | 50.1 % |
| `BaseSkirt_R` | 100.0 % | 100.0 % |
| `BaseSkirt_FR` | 100.0 % | 100.0 % |
| `BaseSkirt_F` | 100.0 % | 100.0 % |

**They agree on all eight.** Both measure the foot against deck 1's outline
and its wells as the build cuts them: each well runs from X −98 to −262,
either side of the drive axle, and from Y 145 out past the outline, so it is
open to the side, with a radius at its two inner corners. The foot bolts' own
tapped holes, under the bolts, are not gaps in it.

⚠️ **Agreement would prove the walk reproduces the solid, not that the solid
is current.** The footing percentage hardly moves with wall thickness, so this
check would still pass against a stale solid model. `check-build-scripts.py`
answers whether the model is current.

## The unsupported runs — one panel each

**A seam is not a support.** It is where two panels meet, so a gap in the deck
does not stop at one. The run is measured along the outline, and the panels
it crosses are recorded afterwards:

| run | from … to | panels | sensors in it |
|---|---|---|---|
| **169 mm** | X −262,−223 … −98,−239 | `BR` | none |
| **169 mm** | X −98,239 … −262,223 | `BL` | none |

**Neither run has a panel seam inside it; every seam lands on deck.** Each
rear corner's seam on its side face stands ahead of the well's front end, and
its seam on the rear face stands well inboard of it, so each run is one
L-shaped corner panel's, along its side leg and into its arc. A seam is a 15 mm
printed spigot with **no fastener drawn**, and one inside a run would carry
the span rather than stand beside it.

The ToF plan is two sensors, front and rear, so neither run holds a sensor.

## Each panel's footing and its bolts

For each panel the study walks the wall's centre line for its length, the
foot's bolt line for its longest stretch with no deck under it, and reads the
bolts the build drew through its foot and its seat from
`print-geometry.json`. The hand column is how much of the panel ADR-0020's
100 mm hand covers:

| panel | length | hand | on deck | over a well | foot bolts | lid bolts |
|---|---:|---:|---:|---:|---:|---:|
| `BaseSkirt_FL` | 232 mm | 43 % | 100.0 % | 0 mm | 3 | 4 |
| `BaseSkirt_L` | 240 mm | 42 % | 100.0 % | 0 mm | 4 | 5 |
| `BaseSkirt_BL` | 355 mm | 28 % | **50.1 %** | **169 mm** | 2 | 5 |
| `BaseSkirt_B` | 120 mm | 83 % | 100.0 % | 0 mm | 2 | 3 |
| `BaseSkirt_BR` | 355 mm | 28 % | **50.1 %** | **169 mm** | 2 | 5 |
| `BaseSkirt_R` | 240 mm | 42 % | 100.0 % | 0 mm | 4 | 5 |
| `BaseSkirt_FR` | 232 mm | 43 % | 100.0 % | 0 mm | 3 | 4 |
| `BaseSkirt_F` | 200 mm | 50 % | 100.0 % | 0 mm | 2 | 2 |

22 foot bolts and 33 lid bolts in all.

Behind each well deck 1 is a strip only **18.1 mm** deep at the rear. The
foot's bolt line, 11 mm in from the outer face, stands **7.1 mm** from the
well's edge there, inside the 8 mm a foot bolt keeps from every edge, so no
foot bolt stands where a rear corner turns behind its well.

The two rear corner panels, the longest, with half their foot over a well,
**stand on two foot bolts each**, both on the L's rear leg, inboard of the
well's inner edge at Y ±145, where deck 1 runs on under the foot:

| panel | foot bolts | at |
|---|---:|---|
| `BaseSkirt_BL` | 2 | X −269, Y +97.0 and +138.6 |
| `BaseSkirt_BR` | 2 | X −269, Y −97.0 and −138.6 |

⚠️ **Their 169 mm over each well has no deck under it, and the foot still
stands on the keyed lid there, not on the rear guard**
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)).
The guard's band fills under the foot over each well, but its top stands
2.0 mm under the flange, so in normal use it carries nothing: each panel
holds the hand there on its five lid bolts and the laps at its two seams.
v2's skirt FEA held runs that long only with the lid's keys bearing, and v3's
split has not been through it: v3.9's skirt FEA checks the run, with the
guard's contact modelled or shown to stay open
([shell-fixing.md](shell-fixing.md) §12), and if it fails, the guard, the
same printed part, grows a rail under the foot.

## 🔑 The flange stiffens the run; it does not strengthen it

A horizontal push is perpendicular to the wall, so the wall's 114 mm of height
buys almost nothing: only its own 4 mm cubed.

| | I mm⁴ | Z mm³ |
|---|---|---|
| bare wall, 4 × 114 | 608 | 304 |
| wall + the 14 mm foot flange | **4409** | **289** |

The flange makes the run **7× stiffer** and **1.0× stronger**. Its tip, the
flange's inner edge, becomes the section's extreme fibre, so the section
modulus does not grow: the 4 mm wall alone is as strong. The flange was drawn
as somewhere to put a bolt, and on this model it is what keeps the
unsupported run from deflecting, not from yielding.

## What load the run takes, at a 169 mm span

| ends | creep, 15 MPa | yield, 45 MPa | stress at `SHOVE_N` |
|---|---|---|---|
| fixed, M = PL/8 | 205 N | **615 N** | 38 MPa |
| pinned, M = PL/4 | 103 N | **308 N** | 75 MPa |

Fixed and pinned bracket the real case: the run joins more wall at both ends
and that wall is bolted down, so the truth is nearer fixed.

`params.SHOVE_N` is **515 N** — what a 75 kg adult in μ 0.7 shoes can put into
the robot before sliding, from [restrained-push.md](restrained-push.md). It is
a bound on the **pusher**. So at a determined adult shove the run, with its
top edge free, is **under yield with its ends fixed and past it pinned**, and
at a 100 N hand it deflects **0.3 to 1.1 mm** at midspan.

⚠️ [ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md) sets a
skirt panel's design load: the shove on a 100 mm hand anywhere on it, held
without yield, with the lid tying its top edge. This study does not hold the
run to it, since here the hand is a point at midspan and the top edge is free;
the skirt FEA holds the built panels to it
([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)). A sensor that moves
also changes where it looks, and how much of that is translation and how much
is tilt needs a plate model.

## The options, with numbers

🔴 **Option A closes the skirt's foot gap.** In this model that is where air
enters the box. The rear guards already close part of it, and
[skirt-thermal.md](skirt-thermal.md) puts the rise through what is left, top
open, at **34.5 K** by the stack alone, itself inside the **26–44 K** bound
the walls alone give once it is closed; with
[ADR-0014](../../docs/adr/0014-filtered-intake-fan.md)'s fan it is where the
air leaves. Option D's lid closes the *other* end of the same path. Neither is
costed for that below.

**A — deck 1 grows a strip outboard of the tyre.** The tyre's outer face is at
Y 212 and the outline is at 250, so a strip keeping 4 mm off a spinning tyre is
**34 mm wide**. In 6 mm 6061 that is EI 1.36 × 10⁹ N·mm² against the panel's
8.82 × 10⁶ — **154×** — so the strip would carry essentially all of it.
Against: it changes the outline of a part
[ADR-0004](../../docs/adr/0004-aluminium-deck.md) settled, and 4 mm is what
stands between it and a moving tyre.

**B — accept the cantilever.** The table above is what that buys. Nothing is
added and nothing is redecided. No sensor sits in either run, so what is at
stake is the panel itself.

**C — fix the run somewhere other than the foot.** Nothing reaches
them. `Deck2` is 200 × 200 at the centre, 150 mm short of the side wall, and
the dropout plates are at the axle. Not drawn, and new structure either way.

**D — 🔑 the lid, which the first list did not have.** The approved exterior
has a flat lid ([base-lid.md](base-lid.md)). A lid fixed to the panel's
**top** edge turns the run on its side: the wall would span **114 mm
vertically** instead of 169 mm horizontally, and span enters deflection
cubed — **0.31×**.

⚠️ That is an order-of-magnitude claim from a strip model, not a design. What
it says is that **the lid and this gap are one question rather than two**,
and ADR-0020 answers them together: the lid is structural, clamped to every
panel's top edge, and the runs over the wells hang from it. A wall spanning
from foot to lid bends across its printed layers, which bond at about half
the in-layer strength. This strip model does not see that; the skirt FEA
does, and ADR-0021 took the wall to 4 mm on it.

## What this is not

- **Not a plate model.** The panel is a curved shell, and this treats a strip
  of it as a prismatic beam between two supports with a **free top edge**.
  Real plate action, shear lag, the corner arcs' stiffness and the lid's tie
  are all outside it; the skirt FEA models the panels as one ring.
  [deck-load.md](deck-load.md)'s beam strips are the same kind of model and
  carry the same warning.
- **No fastener** is in this model. The foot's 22 M4 are drawn, and
  [skirt-fixing.md](skirt-fixing.md) sizes them against the skirt FEA's worst
  pull: the 14 mm flange is a T-stub there, its bolt on the flange's centre line,
  prying against a wall 114 mm tall.
- **No test**, and no FEA here.
- PETG at **45 MPa is assumed**, the low end of 45–53, and printed parts are
  weaker across the layers than in them — see
  [mast-foot-fixing.md](mast-foot-fixing.md), which owns these figures.
