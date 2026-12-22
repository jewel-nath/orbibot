# Splitting the shells that miss the print bed

Run `python chassis/studies/shell-splitting.py`. Bed **256 × 256 × 256 mm**,
the owner's Bambu Lab P2S ([ADR-0028](../../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)). Geometry from `params.py`,
masses from `print-geometry.json`. Computed, not measured.

Two printed parts are bigger than the bed, in different ways. The **mast
cover** is 751.5 mm **long** — taller than the machine standing and longer
than the bed's diagonal lying down — so it has to be split whatever the design
wants, and 04B draws it as **three segments**. `BaseSkirt` is 580 mm
**across**, a flat problem where yaw is part of the answer, and it is **eight
panels**. Every printed part fits the bed.

The two splits answer different questions. The cover's seams carry nothing:
each segment hangs off the column by itself. The skirt has no column to hang
from: it stands on deck 1 and on nothing else, so each panel has a **foot
flange** and is screwed down through it.

⚠️ **Neither split is fastened at its seams.** The skirt is held by 22 M4 at
the foot, sized in [skirt-fixing.md](skirt-fixing.md), and the lid's sleeved M4
at the top, to nuts held on washers in blocks under the seat
([base-lid.md](base-lid.md)); each mast cover segment hangs on two M3 into
rivnuts in the column ([shell-fixing.md](shell-fixing.md)). All of them are
drawn. The seam strips have none, and **no load case** has been run on the
cover's fixing.

## BaseSkirt — eight panels

A wall only, **114 mm tall and 4 mm thick**
([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)), 1.561 kg over
1229 cm³ in eight panels. Height is not the problem: 114 mm stands up in a
256 mm machine. The outline is 580 × 500, R150 at the front corners and R50
at the rear, and its centre-line perimeter is **1976 mm**.

| pieces | arc each | worst footprint | the wall | with land and lap |
|---|---|---|---|---|
| 2 | 988 | 580 × 352 | NO | NO |
| 3 | 659 | 571 × 152 | NO | NO |
| 4 | 494 | 413 × 152 | NO | NO |
| 5 | 395 | 399 × 9 | NO | NO |
| 6 | 329 | 325 × 39 | NO | NO |
| **7** | **282** | **261 × 74** | **fits, 19 mm spare** | **fits, 3 mm spare** |
| 8 | 247 | 206 × 106 | fits, 50 mm spare | fits, 48 mm spare |

A piece is measured by its **plan bounding box**, not its arc length: an
L-shaped piece spans far more box than wall, which is why no way of cutting
four fits. Each row names the piece that fits the bed **worst**, which is not
simply the longest: a corner piece can be shorter than a straight one and
still leave less bed. The last column measures each piece as the panel it
would be, on its real shape: the wall with the foot's **18 mm land** inside
it along the whole run, and a seam's **15 mm lap** reaching back past its
start. A corner piece's land falls inside its own box, so it grows a corner
less than a straight face. **Seven** equal pieces is the fewest that fit,
as a bare wall and as panels, with 3 mm of bed to spare once they carry
their land and lap.

The shape suggests its own cuts, because a seam is easier to forgive where the
outline is already turning. Each is judged the same way, by its worst piece:

| where | pieces | worst wall | the wall | with land and lap |
|---|---|---|---|---|
| at the 4 corner centres | 4 | 522 × 47 | NO | NO |
| at 4 alternate tangents | 4 | 532 × 152 | NO | NO |
| at the 8 tangent points | 8 | 4 × 404 | NO | NO |
| **as drawn, `SKIRT_SEAMS`** | **8** | **192 × 192** | **fits, 64 mm spare** | **fits, 52 mm spare** |

Cut at the eight tangent points alone, the rear face is a straight 404 mm
between its two small R50 arcs, longer than the bed. The drawn cut keeps the
front corners at their tangent points, each its R150 arc alone, and stands
each rear corner's two seams **140 mm along the flats** from its tangent
points, so each rear corner panel is an L: its R50 arc and 140 mm of each
face beside it.

A joint keeps 20 mm clear of each ToF window, which is 28 mm wide:

| sensor | blocks arc |
|---|---|
| F | 66 – 134 |
| B | 1054 – 1122 |

Every joint of every cut above clears both, seven equal pieces included.

## Eight panels, on `params.SKIRT_SEAMS`

Each panel is **a corner or a flat face**, and every seam stands on a flat,
square to it, at or beside a tangent point. The front corners are cut at
their tangent points, where flat meets curve. Each rear corner is an **L**:
its R50 arc and 140 mm of each face beside it, because cut at its tangent
points the rear face alone would be longer than the bed
([ADR-0028](../../docs/adr/0028-every-printed-part-on-the-owners-p2s.md),
amended at v3.4). The joints land at:

| joint | arc | X | Y |
|---|---|---|---|
| 0 | 200 | +298.0 | +100.0 |
| 1 | 432 | +150.0 | +248.0 |
| 2 | 672 | −90.1 | +248.0 |
| 3 | 1028 | −278.0 | +60.0 |
| 4 | 1148 | −278.0 | −60.0 |
| 5 | 1503 | −90.1 | −248.0 |
| 6 | 1743 | +150.0 | −248.0 |
| 7 | 0 | +298.0 | −100.0 |

Those panels, land and lap included, leave **52 mm** of bed, against seven
equal pieces' **3**; as modelled, **51** at the least, `BaseSkirt_BL`. It costs
a seam over seven, and it
keeps every seam symmetric and on a line the eye already expects, which is what
[ADR-0002](../../docs/adr/0002-warm-simple-exterior.md)'s *removable base
panels* asks for. The walk that finds the seams and the eight cut planes
in [`params.py`](../params.py) (`SKIRT_SEAMS`) are two descriptions of the
same lines, so the study checks one against the other: they agree on all 8.
It also holds each built panel's plan to the one its seams, land and spigot
make, within 2 mm, and the seams to the review's rules:

- **A joint on a face with a ToF window** stands at least half the window
  and the 20 mm clearance, 34 mm, from its centre. ToF F's joints stand
  100 mm either side of it, their laps from 85; ToF B's stand 60 mm either
  side, their laps from 45. Both hold.
- **The front half of each side face is free of seams** for a side window.
  The flat runs X −230…150, 380 mm, so its front half is X −40…150, and the
  seams stand at X −90 and 150: none inside it. ⚠️ The laps are not quite
  clear of it: the seam at its front end, the tangent point, laps 15 mm back
  into it, so X −40…135, **175 mm**, is clear of seams and laps. That is the
  band `params.SIDE_WIN_X` keeps for a side window
  ([ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)),
  and the study finds it inside the clear band on both faces. The build
  asserts the wall there is one panel's plain wall, with no seam, lap,
  spigot, nut block or fixing in it, and reserves the room behind it,
  `Res_SideWindow_L` and `_R` ([build layout](../build/build-layout-v3.md)).

| part | box | kg | on the bed | carries |
|---|---|---|---|---|
| `BaseSkirt_FL` | 150 × 165 × 114 | 0.184 | fits, 91 mm spare | no sensor |
| `BaseSkirt_L` | 255 × 18 × 114 | 0.194 | fits, 63 mm spare | no sensor |
| `BaseSkirt_BL` | 205 × 190 × 114 | 0.272 | fits, 51 mm spare | no sensor |
| `BaseSkirt_B` | 18 × 135 × 114 | 0.104 | fits, 148 mm spare | ToF B |
| `BaseSkirt_BR` | 190 × 205 × 114 | 0.272 | fits, 51 mm spare | no sensor |
| `BaseSkirt_R` | 255 × 18 × 114 | 0.194 | fits, 63 mm spare | no sensor |
| `BaseSkirt_FR` | 165 × 150 × 114 | 0.184 | fits, 91 mm spare | no sensor |
| `BaseSkirt_F` | 18 × 215 × 114 | 0.157 | fits, 91 mm spare | ToF F |

Each panel carries its spigot at the seam it **starts** at, its nose reaching
15 mm into the panel before it. The side faces are the longest pieces: square
on the bed they leave 1 mm, so they print turned across it. The rear corners'
L-shaped panels are the ones that fit worst, at 51 mm. Each panel is
**one solid**: the spigots spring from the wall's own inner face.

### How a panel is held down

A 4 mm wall standing on a deck edge is a line, not a land. So each panel turns
a **14 mm flange inboard at its foot**, Z 136…139, reaching 18 mm in from the
outer face (`params.SKIRT_LAND`), and is bolted down to deck 1 through it:
22 M4 through 6061 sleeves into threads tapped in the deck
([skirt-fixing.md](skirt-fixing.md)). A panel prints **standing**, so the
flange lies flat in the first layers rather than overhanging, and an 18 mm
foot under a 114 mm wall is the bed adhesion that wall wants anyway. The
spigots run between the foot flange and the lid seat at the top, so two
flanges can butt at a seam.

🔴 The flange takes **14 mm off deck 1's usable floor all the way round**, in
the band Z 136…139. `build-layout-v3.py` measures what that fouls rather than
assuming it, and it fouls **nothing**.

⚠️ **There is under 5 mm of headroom behind that** at the front face, where
the driver and the LiDAR pedestal stand nearest the flange; the battery, at
the rear, stands well clear of it. That inner edge was placed for bolt edge distance and happens to fit;
nothing was moved to make room for it.
[ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md) keeps it there, which is
why the flange is 14 mm on a 4 mm wall.

### 🔴 The flange does not close — the wheel wells are under it

Deck 1 is cut back to **Y 145** at the wheel wells, X −262…−98 either side
of the drive axle at X −180, from the deck's edge in, so each well is open to
the side and the tyres can pass: a tyre spans Y 168…212 and its top is at
Z 173, well above a deck at Z 130…136, so the deck can neither be there nor
bridge over it. The skirt stays out at the outline across that whole span,
so the ring the flange stands on is not closed. `build-layout-v3.py`
measures each panel's foot against the deck and puts the answer in
`print-geometry.json`:

| panel | of its foot on deck 1 |
|---|---|
| `BaseSkirt_FL`, `_L`, `_B`, `_R`, `_FR`, `_F` | 100.0 % |
| `BaseSkirt_BL` | **50.1 %** |
| `BaseSkirt_BR` | **50.1 %** |

The front corners and all four faces stand fully on deck; the side faces end
at X −90, ahead of the wells. 🔴 Each rear corner panel runs over a wheel
well along its side leg and round its arc, so **half its foot, 50.1 %, has
air beneath it**, and it is held down by what is left:
[skirt-loads.md](skirt-loads.md) finds each on two foot bolts on its rear
leg, inboard of the well. The rear guard fills under the foot over each
well, 2.0 mm below the flange, so in normal use the foot still stands on the
keyed lid, not on the guard
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)):
v3.9's skirt FEA checks the run, and if it fails, the guard grows a rail
under the foot. No sensor sits in either run.

**The lid answers it**
([ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md)), chosen
from the options [skirt-loads.md](skirt-loads.md) put numbers on:

- **Deck 1 grows a strip outboard of the tyre.** The tyre's outer face is at
  Y 212 and the outline is at 250, so there are 38 mm at deck level, joined to
  the main deck at both ends of the well. Keeping 4 mm off a spinning tyre
  leaves the rest as a strip which, in deck 1's 6 mm of 6061, is **over a
  hundred times** as stiff as the panel — it would carry essentially all of
  it. Against: it
  changes the outline of a part
  [ADR-0004](../../docs/adr/0004-aluminium-deck.md) decided, 4 mm is what
  stands between it and a moving tyre, and it fills the foot gap the fan's air
  leaves by.
- **Accept the unsupported run.** The span is the whole run over the well,
  measured along the outline, and the panel across it, with its top edge
  free, reaches PETG's assumed 45 MPa at **615 N** with its ends fixed and
  **308 N** pinned, against the 515 N shove ADR-0020 holds
  a panel to. A 100 N hand moves it **0.3 to 1.1 mm**.
- **Fix the run somewhere other than the foot** — to deck 2, or to the
  dropout plates. Nothing reaches it: `Deck2` is 150 mm short of the side
  wall and the dropout plates are at the axle. Neither is drawn.
- **Tie the top edge with the lid** — the one chosen. A lid fixed to the
  panel's top makes the wall span **114 mm vertically** instead of the
  run's 169 horizontally, which is **0.31×** the deflection, and the runs
  over the wells hang from it. Spanning from foot to lid bends the wall across its printed
  layers, and the skirt FEA holds it to the shove at 4 mm and not at 3
  ([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)). The lid rests on a
  seat at each panel's top and is clamped to it: sleeved M4, drawn, to nuts
  held on washers in printed blocks under the seat — see
  [base-lid.md](base-lid.md).

**Neither run has a panel seam inside it.** Each rear corner's seam on its
side face, at X −90, stands ahead of the well's front end, on deck, and its
seam on the rear face, at Y ±60, stands on deck well inboard of it, so each
run is one L-shaped panel's. Each joint is a 15 mm printed spigot with no
fastener, as ADR-0021 keeps the seams.

`params.WELL_X` and `WELL_Y` are shared, so whichever way it goes, one edit
moves the well and every measurement follows it.

### What splitting cost, measured rather than estimated

One piece at today's wall height, **1.131 kg** → eight panels **1.561 kg**,
**+0.430 kg**, 38 %. Of that the foot flange is **0.102 kg**, the lid seat
**0.102**, the 33 lid nuts' blocks under it **0.104**, the wall four fewer
ToF windows leave **0.009**, and the eight spigots, less the lid bolts'
holes, **0.112**. It all sits
at Z 196, **below** the CG, so it lowers it.

⚠️ **Only the foot flange and the spigots are what splitting cost.** The lid
seat and its nut blocks are on this part but they are not a seam: a
one-piece skirt would carry them too, because what wants them is a lid
clamped to a 4 mm wall. The spigot figure is what is left after the named
parts, so anything else the panels grow lands in it, and the lid bolts'
holes through the seat and the blocks come off it.

🔴 The skirt's bolts, nuts and washers are parts of their own, in the robot's
mass but **not** in that figure; adhesive is in neither. The 15 mm lap is
**assumed** — the smallest land that takes an M3 with an edge distance.
Nothing has been tested.

## Mast cover — three segments

A **52 mm square** tube, 2.5 mm wall, round the 40 mm column from **Z 320**,
the top of the LiDAR band, to the column top at **Z 1071.5**: 751.5 mm of
cover. Standing it is taller than the 256 mm machine, and lying down it is
longer than the bed's **362 mm** diagonal, so **3 pieces is the least**. 04B
draws **3** short removable segments, and each carries its own length of the
rear cable channel, cut at the same seams:

| part | box | kg each | on the bed |
|---|---|---|---|
| `MastCover_1`, `_2` | 52 × 52 × 250 | 0.153 | fits, 204 mm spare |
| `MastCover_3` | 52 × 52 × 250 | 0.152 | fits, 204 mm spare |
| `MastChannel_1`, `_2`, `_3` | 6 × 16 × 250 | 0.014 | fits, 240 mm spare |

Six pieces, **0.501 kg** in all.

The seams fall at **Z 569.8 and 820.7**, 1 mm gaps. The D435 stands on the top
segment's face at Z 1037.5…1062.5, **217 mm** above the upper seam, so no seam
reaches it; its bracket bolts through the segment's front wall into the
top plug ([D435 bracket](d435-bracket.md)). ⚠️ The column plug's **8 cross bolts**,
at Z 1019.5 and 1063.5, are under the top segment: it and the two below it
slide down onto deck 2 to reach them
([ADR-0025](../../docs/adr/0025-closed-mast-cover-on-screws-through-the-channel.md)).

**A seam carries nothing.** Each segment is a sleeve **3.5 mm** clear of the
tube all round, with a gap to the next, so each is fixed to the column by
itself: two M3 through its piece of the channel into rivnuts in the column
([shell-fixing.md](shell-fixing.md)).

## Print orientation, and why the seams stay gaps

PETG is **45 MPa in plane and about 25 across the layers**
([mast-foot-fixing.md](mast-foot-fixing.md)). A segment printed standing puts
its layer lines **around** the wall, so a hoop load is in plane and a load
along the height crosses them. The cover's seams are horizontal, so a seam is
a layer plane: the weakest direction of both parts.

That is the case for hanging each segment on the **column** rather than on the
one below it, and it is the only structural statement here that is not
arithmetic. 🔴 **No load case has been run on the cover's fixing.**

## What is assumed

- **The bed is 256 × 256 × 256**: the owner's Bambu Lab P2S, 0.4 mm
  nozzle, enclosed, by its published specification, to confirm on the
  delivered machine. A 250 mm segment printed standing is 6 mm short of its
  height.
- **A 15 mm lap** on the skirt's spigots, the flange's **18 mm reach** and
  **20 mm of clearance** from a joint to a sensor window.
- **The skirt's pieces are measured by plan bounding box**, which is right for
  the bed and says nothing about whether a piece warps.

## Still open

- 🔴 **No test** stands behind any joint, and **no load case** behind the
  mast cover's. The [skirt FEA](../build/fea-skirt-v2.md) priced v2's eight
  panels, cut at their tangent points, against the shove on the keyed lid
  ([ADR-0029](../../docs/adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)),
  and [skirt-fixing.md](skirt-fixing.md) holds the foot bolts to its worst
  pull, computed only. This split, with its L-shaped rear corners, has not
  been through it (v3.9).
- **The skirt's foot bolts are drawn, and reached.** 22 M4 socket heads on
  12 × 1 mm washers, through 6061 sleeves, into threads tapped in deck 1, and
  [skirt-fixing.md](skirt-fixing.md) finds the PETG round each washer sets
  what a bolt holds. Each head stands under the lid's seat, where an L-key
  reaches it, with the skirt on before the driver
  ([build layout](../build/build-layout-v3.md)). The mast cover's M3 screws and rivnuts are drawn
  too; the skirt's seam strips have no fastener.
- 🔴 **The flange does not close** — half of each rear corner panel's foot
  runs over a wheel well with no deck under it, and each of those panels
  stands on two foot bolts behind it. Those runs hang from the keyed lid
  (ADR-0020, ADR-0032), whose bolts to the seat are drawn, not on the rear
  guard filling 2.0 mm under them; v3.9's skirt FEA checks them, and the
  guard grows a rail under the foot if they fail.
