# What the T-spine, the dropout plates and the tie bracket carry

`python chassis/studies/spine-loads.py` — plain Python, no FreeCAD.

The straight cases are `params.py` from end to end. The sweep over every
heading takes each floor contact's force from
[deck-load.md](deck-load.md)'s Case 5, which reads the model's masses, and
it is what each member's margin is. v1's frozen
[build/build-spine.py](../build/build-spine.py) prints a frozen copy of the
straight cases, `build/v1/spine_loads_v1.py`, so nothing here moves v1.
Computed, not measured, not tested.

v3's drive axle stands 180 mm behind the mast's base plug
([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)),
and one T-shaped 6 mm 6061 plate under deck 1 joins them
([ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)):
a **pad** under the plug, 200 mm across, that runs back as the **stem** to a
**cross-bar** on the axle, 120 mm along X, which caps both dropouts. So the
mast's moment now travels along the stem before it reaches the wheels, and
the stem is the new member here. Its figures are a **hand model**, with its
assumptions below; the chassis plan's v3.9 FEA sizes the plate.

## The dropout plate — torque, and a wheel hanging outboard

| | |
|---|---|
| torque reaction | **1500 N** peak / **500 N** continuous, across the axle flats |
| bearing area | **63.5 mm²** — a **10.58 mm** chord on a 6 mm plate |
| cantilever moment | **9.0 N·m**, from **155 N** at **58 mm**, the tyre's centre plane to the plate's mid-plane |

The plate is 120 × 68 × 6 mm, 120 mm wide along X for the strike of
reversing over a step (ADR-0031), and the T-spine is 1.108 kg solid.

| material | bearing | bending | tip deflection | both plates with the T-spine | verdict |
|---|---|---|---|---|---|
| 6061-T6 | 23.6 MPa | 12.5 MPa | 0.042 mm | 1.37 kg | OK, 12× margin |
| mild steel S275 | 23.6 MPa | 12.5 MPa | 0.015 mm | 3.98 kg | OK, 12× margin |

Aluminium is confirmed: steel matches the margin and adds stiffness the plate
does not need. PETG is ruled out: ~50 MPa yield, but it **creeps**, and the
*continuous* **7.9 MPa** bearing is what rules it out, not the peak.

## The cross-bar

The stem hands the side couple to the cross-bar over its own width; from the
stem's edge, Y ±100, out to each dropout the cross-bar alone carries it to the
wheels — which stand at either end of the axle line and can take a couple
about it. Sideways the push is held at the floor, so its whole moment there
rests on the tyres, 380 mm apart, as a force up on one and down on the other.
Each tyre's contact stands 55 mm outboard of its dropout's face, so each arm
of the cross-bar carries its tyre's force from the contact in to the stem's edge,
90 mm, less the tyre's side force times the bar's 127 mm above the floor:

| at the stem's edge | per tyre | one tyre lifted, the bound | side force shared |
|---|---:|---:|---:|
| mast couple, design | 508 N | 45.8 N·m, 63.6 MPa, 4.34× | 35.5 N·m, 5.59× |
| restrained shove | 1626 N | 146.4 N·m, 203.3 MPa, 1.36× | 113.7 N·m, 1.75× |

A base pinned at its wheels lifts one tyre off the floor and holds it down:
that tyre has no side force, so its arm takes the whole lever. That is the
bound the sweep below takes too, the design moment taken the same way here.
With both tyres gripping and the side force shared, the bar's height takes
some back. Both carry the whole couple to the wheels; the v3.9 FEA finds how
much goes through deck 1 to the casters instead, so they are the
conservative end. These straight cases leave the weight out; the sweep
takes it in, at every heading. The tabs' tie load is 240 N per side,
0.33 MPa over 120 × 6 mm.

## The plug-to-axle path, through the stem

The base plug stands on the pad at X 0 and the dropouts hang from the
cross-bar at X −180, so whatever the wheels react crosses the stem. The
straight cases take its section at the cross-bar's front edge, X −120: the
stem, 200 × 6 mm, its root's radii left out, and deck 1 above it, cut back
there to 290 mm between the wheel wells. The sweep below finds the worst
station.

**Sideways the couple is a torque along the stem.** Both are flat plates, so
St Venant's J = b t³ / 3 each, and three ways of carrying it bracket the
truth: deck 1 alone, with no stem, for comparison; the stem and deck 1 as
separate plates sharing it by J, as the bolts join them without making them
one; and bolted into one plate. Von Mises is √3 × the shear.

| at X −120 | design | shove |
|---|---|---|
| deck 1 alone, no stem | 86 MPa, 3.20× | 276 MPa, **1.00×** |
| the stem and deck 1, apart | 51 MPa, 5.39× | 164 MPa, 1.68× |
| bolted into one plate | 30 MPa, 9.07× | 97 MPa, 2.84× |

Deck 1 alone holds the held side shove at 1.00×, near ADR-0031's review,
whose plate model put deck 1 alone at 1.07× or a little above and a T-spine
about 200 mm wide at about twice that; the stem and deck 1 apart and bolted
as one bracket that.

The twist in these rows is each case's moment at deck 1. With the side
force out at the tyres, as a base held at its wheels has it, the twist at
the stem is 0.8 % more; the sweep leaves the side force out, the
conservative end, and takes the twist as the head's height times the push.
The design moment is taken whole as a side couple, its worst share, on a
held base. **No free-standing tip twists the base that hard**: none of its
contacts can pull, so at the tip the most the wheels carry is the doubled
weight on one tyre, which is the sweep's design case.

**Fore-aft the drive axle carries a force, and the stem bends.** At the
backward tip the axle carries the robot's whole weight, doubled; held down at
its wheels and pushed forward, the casters carry the couple about the axle
line, their contacts trailing behind their pivots as after driving forward,
which is the shorter arm, and the wheels pull down. Pushed backward a base
held at its wheels tips about its axle; pinned at its casters the wheels
push up, which the sweep takes. Both straight cases are far inside yield:

| | at the axle | X −120 | X −60 |
|---|---|---|---|
| the design case, tipping backward | 562 N | 11 MPa, 24.1× | 16 MPa, 17.2× |
| the shove held, pushed forward | 1573 N | 32 MPa, 8.6× | 45 MPa, 6.1× |

⚠️ **The hand model's assumptions:** the robot rigid, each wheel a point on
the floor; the stem and deck 1 flat strips, their torsion St Venant's, which
a short wide plate held at both ends exceeds, so it is the low end; no stress
raiser at the stem's root, the wells' corners or a bolt hole, which the FEA
has; the side couple whole on the wheels and the fore-aft whole on the
casters, each the worse share; the push's own force left out, since its arm
up to each plate takes some of the moment back. The skirt and the lid, a
closed box over deck 1, are far stiffer in twist than these open plates and
are left out too: the conservative end for the plates, and a load on the
skirt that no study yet takes. A floor, not a target.

The design case is [deck-load.md](deck-load.md)'s: the push the robot resists
in its most stable heading before it tips, ×2 for a shove
([ADR-0018](../../docs/adr/0018-free-standing-design-case-and-held-shove.md)).
A restraint that stops the tip — a wall with a stop behind the wheel nearest
it, too tall to climb, or a base pinned down
([ADR-0019](../../docs/adr/0019-base-plate-targets-and-shove-restraints.md)) —
is the restrained shove.

## The tie bracket — what holds the tab joint down

A side push is a couple about X, which the tyres react as a force pair, so one
dropout is pulled **up** off its tabs, by its tyre's own force, the side
couple over the 380 mm track. The tabs are a slip fit and carry none of that;
the bracket does.

| | uplift | per bolt | heel | margin |
|---|---|---|---|---|
| mast couple, 171.3 N·m design | 508 N | 254 N | 13.4 MPa | 20.6× |
| restrained shove, 548.0 N·m | 1626 N | 813 N | 42.9 MPa | 6.4× |
| lifted by the mast, per side | 38 N | 19 N | — | — |

**The tyre's centre plane stands 58 mm outboard of its plate's mid-plane, so
the joint also carries a moment about X**, the tyre's force × 58 mm
(`params.BRK_ARM`; the 55 mm to the plate's face is the axle's own lever).
The tabs, bearing in the cross-bar's notches at its mid-plane, and the
bracket's two bolts into the plate, 23 mm below, take it as a couple, and
the bracket's upright leg bends with it about its heel:

| | moment | couple | tabs bear | the leg bends | margin |
|---|---:|---:|---:|---:|---:|
| mast couple | 29.5 N·m | 1282 N | 5.3 MPa | 35.6 MPa | 7.75× |
| restrained shove | 94.3 N·m | 4101 N | 17.1 MPa | 113.9 MPa | 2.42× |

⚠️ A hand model, the whole moment on that couple: the tabs' fit and the
bolts' clearance let the joint turn before it bears, and how the tabs, the
leg and the deck bolts share it is the v3.9 FEA's.

The leg's row takes the couple's force 20 mm above its bolts, at the bar's
underside. Its root is the horizontal leg's inner face, Z 118, 14 mm above
them, so pulling on its bolts the leg is at 0.70 of the row's stress there.
The other way round the plate may bear on the leg as low as its free edge,
Z 84, on a longer arm from the tabs: 0.91 of the row's stress at its root,
and 0.76 across its bolts, where its section is **90.7 mm** net of their
holes and of the notch round the axle's nut, and 5 mm thick in each bolt's
spot-face, R6.5 round its hole. The row bounds both. The root takes the
leg's whole 6 mm: the spot-faces stop 7.5 mm below it.

These rows take the couple straight across, the weight left out; the sweep
below takes every heading, and a base held down at its wheels and pushed
forward pulls on the dropouts too. The bracket's bolts are
[caster-dropout-fixing.md](caster-dropout-fixing.md)'s; the v3.9 FEA
computes the tie brackets.

A **40 × 40 × 6** angle, 120 long, its upright leg spot-faced to 5 mm under
each plate bolt's head
([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).
Its legs' 40 mm are set by **bolt edge distance** and by what is stock, and
its 6 mm by the stop at one tyre at a wall behind, where the upright leg
takes the dropout's twist ([restrained-push.md](restrained-push.md)). Every
margin above clears yield under the shove, the leg's bending the least of
them:

| bolt | to | edge distance | |
|---|---|---|---|
| cross-bar bolt | the leg's free edge | 21.0 mm, 3.18 × hole | ok |
| plate bolt | the leg's free end | 20.0 mm, 3.03 × hole | ok |
| plate bolt | the leg's notch round the axle nut | 15.8 mm, 2.40 × hole | ok |
| plate bolt | the axle slot | 19.8 mm, 3.00 × hole | ok |
| plate bolt's spot-face, its rim | the leg's notch round the axle nut | 9.3 mm, the leg's whole 6 mm beyond | ok |
| plate bolt's spot-face, its rim | the leg's free end | 13.5 mm, the leg's whole 6 mm beyond | ok |

Each plate bolt's head sits in a spot-face, R6.5 and 1 mm deep in the leg's
inboard face, so the bolt keeps the grip a 5 mm leg gives it. Its rim
reaches no edge, so each edge distance above stands on the leg's whole
6 mm.

The leg is notched up from its foot round the axle's nut, so the shaft and
the nut pass it over the slot's whole travel: a half circle R14.86, 1 mm
round the nut's corners, centred at Z 91.5, the slot's top setting, its
sides running down to the leg's foot. It is each plate bolt's nearest edge.

Its bolts into the dropout plate stand inboard of the cross-bar's deck bolts,
so a socket reaches each deck bolt's nut past them.

It takes **no new hole in the cross-bar**: its two deck bolts each side get
longer and pass through the horizontal leg to their nuts. The tabs carry the
240 N tie load in bearing, and with the bracket the joint's moment; the
bracket carries the uplift.

⚠️ **The bracket's mass here is its nominal section, 0.144 kg.** The drawn
solid, notched round the axle's nut and drilled and spot-faced for its
bolts, weighs 0.132 kg in the build's `model-volumes.json`, and is the one
to believe.

## Every heading

Each floor contact's force at every heading is
[deck-load.md](deck-load.md)'s Case 5, the weight in: the design case the
free-standing tip there, doubled; the held shove on the restraint that
reaches the heading — held at its drive wheels, pinned at its casters, or
pinned at all four — at each end of its side couple's split; each caster in
each of its four trail states. Each member at its worst:

| member | the design case | the held shove |
|---|---:|---:|
| the pad and stem with deck 1 | 34.6 MPa, 7.98× at 127° | 183.0 MPa, **1.51×** at 90° |
| the cross-bar at the stem's edge | 70.2 MPa, 3.93× at 127° | 241.0 MPa, **1.14×** at 118° |
| the dropout plates, at their bracket's bolts | 50.9 MPa, 5.43× at 127° | 174.5 MPa, 1.58× at 118° |
| the tabs, in bearing | 5.9 MPa, 46.75× at 127° | 20.3 MPa, 13.62× at 118° |
| the tie bracket's heel | 1.9 MPa, 142.15× at 0° | 47.4 MPa, 5.82× at 62° |
| the tie bracket's upright leg | 39.4 MPa, 7.01× at 127° | 135.1 MPa, 2.04× at 118° |

- **The design case's worst** is the tip about the left tyre alone, at
  127°, the robot's whole weight doubled on it. Nothing holds a tyre down
  in the design case, so the tie bracket's heel carries only a motor's own
  weight, doubled, 74 N, hanging from its dropout once a forward tip has
  lifted the tyres.
- **The held shove's worst** for the stem is straight across, held at its
  drive wheels with the wheels taking the twist; for the cross-bar, the
  dropouts, the tabs and the leg it is at 118°, pinned at all four with
  the wheels taking the twist, a tyre pressing the floor while the other is
  held down; for the heel, 62°, held at its drive wheels, the tyre held
  down hardest.

**The pad and stem's worst section** is at X −104 in the design case and
X −107 under the shove, where the stem is 203 mm wide and deck 1 293 mm,
between the wheel wells where their corners' radii begin to widen it,
sampled every millimetre from the cross-bar's front edge to the pad's rear
edge. It crosses none of the stem's own holes; the most they take from any
station is 13.2 mm, at X −90, its bolts up through deck 1. Taken apart,
deck 1 carries 59 % of the shove's twist there, and it reaches the
cross-bar through the four deck bolts, as a pull on the two on one side:
832 N each, 9.8× below their 8.16 kN preload. ⚠️ Were deck 1's share lost,
the stem alone would be at **0.61×**: the plates sharing the twist is what
holds it. Each wheel's moment on its own half of the stem and deck 1, the
reading [deck-load.md](deck-load.md) takes forward of the pad, is at 8.60×
and 2.50×: behind the pad the twist, not the halves, governs. The push's
side force is left out; on a base held at its wheels it leaves at the
tyres, the casters swivelling free, and taken there it takes back the
bar's height over the head's, 10.6 % of the twist.

**The cross-bar's section through its deck bolts' holes**, Y ±110, 80 mm in
from the tyre and 109.5 mm net with the stem's root radius, is at 0.97 of
the stress at the stem's edge, so the edge stands for it.

**The tyres.** A tyre presses on the floor with at most 562 N in the design
case and **1928 N** under the held shove, at 118°, and is held down with at
most 1761 N, at 62°. Each loads the motor's shaft at its dropout's face on
the tyre's 55 mm offset, **106.1 N·m** at most. The motor drawing's maximum
load (`vendor_specs.MOTOR_MAX_LOAD_KG_PAIR`) is 150 kg a pair, 75 kg or
736 N a motor, with no static, rolling or shock qualifier and no axial or
moment rating. Against it a tyre's load is 0.76× in the design case,
**2.62×** pressed under the held shove and 2.39× held down: what the rating
covers is the vendor's to say.

**At a wall behind**, a stop too tall for the tyres to climb holds them
([restrained-push.md](restrained-push.md)): its 2687 N goes in at their
axle. Shared by both tyres, 1344 N a side, 58 mm outboard of each dropout's
mid-plane, it twists the plate about Z, 77.9 N·m on its section through the
bracket's bolts, 106.8 mm net, 109 MPa by St Venant, **2.53×**; on the
plate's whole 120 mm, as restrained-push.py takes it, 2.85×. The stop
behind one tyre alone, the whole 2687 N on it, is a second load case,
[restrained-push.md](restrained-push.md)'s. Shared, its tabs bear on their
notches' ends at 18.7 MPa, and it bends in its own plane at 3.5 MPa. The
tie bracket, bolted to it, takes some of the twist;
[restrained-push.md](restrained-push.md) carries its leg, with the stop at
one tyre, and [mast-foot-fixing.md](mast-foot-fixing.md)'s last table with
it.

### 🔴 The cross-bar along the pack's rows

Each of the pack's tapped rows, Y ±74.75, crosses the bar's own 120 mm
chord with 8 clearance holes, 36.0 mm of it, **30.0 %**, and the plate's
whole 300 mm along the row 12.0 %. It stands 25.25 mm inside the stem's
edge, where the arm's moment turns into the stem's twist, and deck 1,
tapped over each hole, lies on it. How much of the moment is left at the
row, and on how much plate, is the plate's own to say. By hand, three
readings, each at its own worst state:

| the arm's moment along the row | design | shove |
|---|---:|---:|
| the bar alone, the stem picking up its twist | 2.81× | **0.88×** |
| deck 1's share leaving the bar at its bolts | 3.34× | 1.04× |
| deck 1 bending with the bar at the row | 5.94× | 1.87× |
| the first with no holes | 4.01× | 1.26× |

Between its edge and the row the stem picks up its twist as a plate in
torsion does, half at its edges and half across its width. The first
reading leaves deck 1 out. The second gives deck 1 the shares the stem's
section has, 59 % of the twist and 59 % of the fore-aft bending, taken off
the bar at its deck bolts, Y ±110, outboard of the row; it is the best by
hand. The third bends deck 1 with the bar over the bar's chord, net of its
3.3 mm taps. The stem's root radii and its plate beside the bar, which
carry some of the row's moment, are left out of all three.

The readings straddle both targets, so this line is **unsettled**, not met:
the v3.9 base FEA, which models the holes, is to take it — Y ±74.75 through
the bar's 8 holes, 30.0 % of its 120 mm chord — against both, 3× in the
design case and 1.0× under the shove.

### Against the targets

Every row against the base plates' targets, 3× in the design case and the
shove held without yield
([ADR-0019](../../docs/adr/0019-base-plate-targets-and-shove-restraints.md)):

| | design | shove |
|---|---:|---:|
| the pad and stem with deck 1 | 7.98×, met | 1.51×, met |
| the cross-bar at the stem's edge | 3.93×, met | 1.14×, met |
| the dropout plates, at their bracket's bolts | 5.43×, met | 1.58×, met |
| the tabs, in bearing | 46.75×, met | 13.62×, met |
| the tie bracket's heel | 142.15×, met | 5.82×, met |
| the tie bracket's upright leg | 7.01×, met | 2.04×, met |
| the cross-bar along the pack's rows | 2.81 to 5.94× | 0.88 to 1.87×, unsettled |

Every row but the last meets both, as a floor: flat strips with no stress
raiser, which the v3.9 FEA's far field replaces. The least under the shove
is the cross-bar at the stem's edge, 1.14×; deck 1 alone, the comparison
row above, would sit on the shove's target at 1.00×.
[mast-foot-fixing.md](mast-foot-fixing.md)'s last table carries these with
every other link from the column to the floor.

## What this is not

- **No test and no measurement.** Every stress here is a hand strip, beam or
  torsion model; the plates' own FEA is the chassis plan's v3.9.
- **Not a dynamic case.** The strike of reversing over a step on the
  dropouts is [threshold-crossing.md](threshold-crossing.md)'s.
- **Not a fatigue or fastener study.** Bolt preload, thread engagement and
  repeated loading are outside it —
  [mast-foot-fixing.md](mast-foot-fixing.md) and
  [caster-dropout-fixing.md](caster-dropout-fixing.md) own the fastener side.
- **Not a check of the solid.** It works from the parameters the CAD is built
  from; whether the CAD matches them is for the model fingerprint in
  [check-build-scripts.py](../checks/check-build-scripts.py), which covers
  `build-layout-v3.py`, where the T-spine, the dropouts and the tie brackets
  are drawn with every hole and tab.
- **Not the shove's owner.** The shove's rows are the restrained shove
  [restrained-push.md](restrained-push.md) defines, on the restraints
  [ADR-0019](../../docs/adr/0019-base-plate-targets-and-shove-restraints.md)
  names, which
  [ADR-0018](../../docs/adr/0018-free-standing-design-case-and-held-shove.md)
  asks the structure to hold without yield.
