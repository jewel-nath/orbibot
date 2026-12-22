# fea-base-v2 — the base plates under a push on the head

```
"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/fea-base-v2.py
```

A linear finite-element model of the plates a push on the head crosses on its
way to the floor: deck 1, the spine with the four ears that double deck 1,
both dropouts, both tie brackets and the base plug's flange, built from v2's
own part modules, meshed by gmsh and solved by CalculiX, both bundled with
FreeCAD. It writes nothing to the tree and takes the better part of an hour,
so [record-build.py](../checks/record-build.py) runs it only when named.
**Computed, linear, not tested.**

## What it found

**Every fore-aft couple reaches the floor through deck 1 and its casters.** A
wheel on a floor hands the chassis a force and no moment, whatever its motor
does: a holding motor's torque is the tyre's grip times the radius, which
only moves that grip from the axle to the floor. Both wheels stand on the
axle line, so the fore-aft couple can reach the floor only as a pair of
vertical forces fore and aft of them, and only the casters are there. Deck 1
carries it from the spine out to each caster. That is what took deck 1 to
6 mm ([ADR-0017](../../docs/adr/0017-wall-bounded-design-case-and-6-mm-deck.md)),
and what the spine's ears double, from the spine's end out past the wells'
inner ends, so the moment now crosses the spine on its way.

**Every plate meets both its targets, whatever the bolts do.** The base
plates answer to the plug's pair, 3× in the design case and the restrained
shove held without yield
([ADR-0019](../../docs/adr/0019-base-plate-targets-and-shove-restraints.md)),
and each answers here to the worse of two joint models. Deck 1's far field is
at **3.38×** in the design case and at **1.21×** under the shove on a base
held down at its wheels; the spine's at **3.46×** and **1.22×**. The nearest
any plate comes is a tie bracket under the shove, at **1.09×**.

**The bolts slip, and that is the model the joints follow.** With every bolt
a rigid tie, the plates act as one and ask each M6 for far more across its
interface than its friction holds: the ear bolts for **10.96 kN** under the
shove, against **1.63 kN**. So the joints slip, and the model that has them
slipped is the one they reach: the net force across every interface stays
within the friction of all the bolts that clamp it. Prying, which needs
contact, is not in either model.

## The model

- Each plate is its face in second-order triangles, extruded through its
  thickness into one layer of 15-node wedges, the element CalculiX itself
  expands a shell into. The tie brackets are angles, in 10-node tetrahedra.
- The parts touch nowhere. They are joined only at the bolts, over each
  washer's area on the faces a bolt clamps, with no contact and no preload,
  in two joint models that bound friction:
  - **bonded**: each bolt one rigid tie through its stack, which never slips,
    so the plates it joins act as one there;
  - **slipped**: every joint has slipped, so each bolt holds its plates
    together along its axis and in tilt and nothing in their plane, but for
    one statically determinate pair of bolts per interface that carries the
    net force across it. CalculiX fails on an equation over a rigid tie's
    reference node, so stiff springs make those links.

  Each plate answers to the worse of the two. A third model slips the ears'
  bolts alone, a state between.
- The spigot is rigid over its footprint on the flange, and the loads go in
  there: the push at the head's centre, Z 1200, as a force and its moment,
  and in the design case the robot's weight, doubled, at its CG.
- Each caster is rigid over its 50 mm boss and holds the deck up at its
  contact, one trail out along X from its pivot — the front pair forward,
  the rear pair back — and nothing more: it turns and rolls. Each wheel is
  rigid from the slot's flats down to where its tyre meets the floor, and
  the floor holds that point in X, Y and Z and in no rotation.
- **Deck 1's M4 taps are left undrilled**: the 3.3 mm drills for the
  skirt's feet, the LiDAR pedestal and the hold-downs. Each is finer than
  the deck's mesh and carries only its own part's load, which no case here
  applies. Drilled, they would double the mesh, past what this CalculiX
  solves. The far field keeps clear of each as it does of a tie.
- 6061-T6 throughout, linear elastic.

The model is symmetric about the centreline, so its left side covers both. A
peak at a rigid tie's edge is singular in this model and grows with the mesh,
and the mesh does not resolve the wells' 15 mm corner radii, so each part also
reports its **far field** at two clearances from every tie and every
undrilled tap, 1.5 and 3 plate thicknesses, and 10 mm clear of those radii. The far field at 1.5 thicknesses
is the figure the parts answer to; the second clearance shows how much it owes
to where the line is drawn.

**The check.** A 100 × 20 × 6 cantilever with 100 N at its tip, through the
same wedges and ties: its surface stress along the middle half is within
0.13 % of the hand beam at every one of its 834 nodes.

## The cases

- **Every support on the floor**, a unit push fore-aft and one sideways:
  where the moment goes while no caster has lifted.
- **The design case**, statically consistent: the robot at the point of
  tipping, which puts its whole weight on the contacts it tips about, with
  the push and the weight both doubled for a shove. Five states: tipping
  about the front-left caster alone, the front pair, the rear-left caster,
  the rear pair and the left wheel. The wheels stay held in X and Y, so the
  push's own force goes out through them, as a holding motor lets it;
  friction at the tip contacts would take some of it, and a little off deck
  1's section.
- **The restrained shove**, 515 N at the head, on a base held down at its
  wheels as a pinned base is held: the wheels held as the floor holds them
  and able to pull, the casters only pushing
  ([restrained push](../studies/restrained-push.md)). At each heading from 0
  to 180° the caster set that carries it is the one in which every caster
  pushes and every other lifts clear, and that is checked. Bonded:

  | heading | casters on the floor |
  |---|---|
  | 0 to 68° | the front pair |
  | 70 to 74° | the front pair and the rear-left caster |
  | 76 to 106° | the left pair, front and rear |
  | 108 to 110° | the rear pair and the front-left caster |
  | 112 to 180° | the rear pair |

  Slipped, the front pair to 76°, the left pair from 78 to 102° and the rear
  pair from 104°.
- **The stop at a wall.** Straight back against a wall, a stop holds the rear
  casters' wheels from sliding out with **2194 N**: **1097 N** each, toward
  the wall through its wheel's axle, 50 mm up. That alone, against deck 1's
  rear edge held along X under the skirt's foot, where the wall's push comes
  in through the lid: where the stop's reaction goes into deck 1, round the
  rear casters' bosses. The lid's own edge is the chassis plan's step 3.4.

## Where the moment goes

Per newton of fore-aft push, with every support on the floor, each front
caster takes +1.11 N, each rear one −1.41 N and each wheel +0.31 N, bonded;
slipped joints move none of them by more than 0.24 N. The casters' couple is
1200 N·mm per newton, the push's whole moment about the floor: the wheels
carry none of it, and the push's own force goes out through them. Sideways,
the wheels take **62 %** of the moment and the casters 38 %.

## The design case

The push that just tips the robot about each set of contacts, doubled, with
its weight doubled too, 533 N at its CG:

| tipping about | push at the head | heading | on those contacts | elsewhere |
|---|---:|---:|---:|---:|
| the front-left caster | 131.1 N | 35° | 533 N | 0.0 N |
| the front pair | 107.2 N | 0° | 533 N | 0.0 N |
| the rear-left caster | 130.1 N | 145° | 533 N | 0.0 N |
| the rear pair | 105.9 N | 180° | 533 N | 0.1 N |
| the left wheel | 84.6 N | 94° | 533 N | 0.0 N |

The tip contacts carry all of the weight and nothing else carries any, so
each state is in balance, as the tip is. The pushes sit a little under
[deck load](../studies/deck-load.md)'s bound, which lets each caster trail
whichever way is worst; here they trail straight out along X.

Von Mises in the worst of the five states, far field at 1.5 thicknesses,
against the 276 MPa yield; the dropouts and the tie brackets at the worse of
each pair:

| part | bonded | slipped |
|---|---:|---:|
| spine | 74 MPa, 3.73× | **80 MPa, 3.46×** |
| deck 1 | **82 MPa, 3.38×** | 73 MPa, 3.79× |
| flange | 28 MPa, 9.72× | 42 MPa, 6.57× |
| dropouts | 28 MPa, 9.69× | 30 MPa, 9.08× |
| tie brackets | 37 MPa, 7.37× | 62 MPa, 4.45× |

Every plate meets 3×. Deck 1's far field peaks at X +129, Y +141, just past
the ear's end at the well's corner, tipping about the front-left caster,
bonded; the spine's at X +54, Y +136, where the ear steps past the dropout,
slipped. Within 10 mm of a well's corner radius deck 1 reaches 91 MPa.

## The restrained shove

The worst heading, the same way:

| part | bonded | slipped |
|---|---:|---:|
| spine | 190 MPa, 1.45× | **227 MPa, 1.22×** |
| deck 1 | 211 MPa, 1.31× | **229 MPa, 1.21×** |
| flange | 86 MPa, 3.20× | 114 MPa, 2.42× |
| dropouts | 120 MPa, 2.30× | 139 MPa, 1.99× |
| tie brackets | 154 MPa, 1.79× | **252 MPa, 1.09×** |

Every plate holds the shove without yield, the tie brackets nearest, slipped.
Deck 1's far field peaks at X +60, Y +44, beside the spine's edge, pushed from
12° on the front pair; the spine's at X −54, Y +136, where the rear ear steps
past the dropout, pushed from 178°. At 1.5 thicknesses deck 1's far field
yields at a held-down push of **621 N**, and the spine's at 627 N. Near a
well's corner deck 1 reaches 260 MPa, a figure the mesh does not resolve.

## The stop at a wall

| part | bonded | slipped |
|---|---:|---:|
| deck 1 | 85 MPa, 3.26× | **86 MPa, 3.19×** |
| spine | 38 MPa, 7.33× | 53 MPa, 5.25× |
| tie brackets | 17 MPa, 15.89× | 33 MPa, 8.30× |

Deck 1 takes the stop's reaction round the rear casters' bosses at 3.19×,
peaking at X −153, Y +156, between the boss and the well's corner. The stem
bolts that carry it into deck 1 are
[caster-dropout fixing](../studies/caster-dropout-fixing.md)'s.

## The bolts

Every bolt is M6 class 8.8 at 70 % of proof, **8.16 kN**, with mu 0.20 on
its faces, **1.63 kN** of friction per interface — ASSUMED, as
[mast-foot fixing](../studies/mast-foot-fixing.md) takes them. One bolt's
worst force in the plane it clamps:

| bolts | bonded, design | bonded, shove | slipped, shove |
|---|---:|---:|---:|
| mast | 3.11 kN, 0.52× | 8.73 kN, 0.19× | 0.59 kN, 2.77× |
| deck | 1.39 kN, 1.18× | 5.30 kN, 0.31× | 0.66 kN, 2.47× |
| ear | 4.22 kN, 0.39× | 10.96 kN, 0.15× | none |
| tie | 0.40 kN, 4.03× | 1.81 kN, 0.90× | 1.35 kN, 1.21× |

Bonded, every group asks more of its friction than it holds, so the joints
slip and the bonded model is not what they do. Slipped, each bolt carries
only the net force across its interface, which friction at every bolt that
clamps it shares; against all of it, the net force and the twist about the
bolts' centre take the most at a dropout's two tie bolts under the shove,
**1.21×** — a state the joints can reach. No bolt's tension comes within
**2.4×** of its preload, at the mast bolts under the shove, before prying.

## The ears slipping alone

The plates' stress need not lie between the two bounds. With only the ears'
bolts slipped and every other bolt holding, the spine's far field is at
**2.78×** in the design case and **1.05×** under the shove, where the ear
steps past the dropout, and deck 1's at 3.82× and 1.31×. That state asks the
mast bolts for 3.13 kN and the deck bolts for 4.12 kN in the design case,
0.52× and 0.40× of their friction, so the joints cannot stay in it and go on
toward the slipped model. **The friction states between are not computed.**

## By hand

Beyond the spine's edge, X ±60, statics fixes the moment across deck 1's
290 × 6 mm section between the wells, with the ears, from the casters'
reactions, whatever the joints do ([deck load](../studies/deck-load.md),
case 4):

| | moment | nominal | FEA far field, 1.5 t: bonded | slipped |
|---|---:|---:|---:|---:|
| design, the front pair | 103.9 N·m | 60 MPa | 43 MPa, 0.73× | 51 MPa, 0.85× |
| design, the rear pair | 87.9 N·m | 51 MPa | 39 MPa, 0.77× | 42 MPa, 0.84× |
| held, forward | 472.6 N·m | 272 MPa | 200 MPa, 0.74× | 224 MPa, 0.82× |
| held, backward | 453.2 N·m | 260 MPa | 203 MPa, 0.78× | 210 MPa, 0.81× |

The nominal is deck 1 alone across the wells. The ears take part of it where
they double the deck, most when bonded, and the far field is what is left,
gathered round the wells' corners and the bolts.

## The mesh check

Deck 1 at 6 mm, then 4; the spine at 3 mm, then 2 — each plate refined in a
run of its own, since with both at once CalculiX fails before it solves.
Every other part keeps its size, and each finer run repeats
the steps the headline figures come from, in both joint models. The far
fields move by **3.0 %** at most. Deck 1 near the wells' corner radii moves
by up to 11.5 %: the radius is drawn, but its 6 mm elements do not resolve
it, so that figure is shown and not used.

## What this does not cover

- **Contact and prying.** The parts touch only at the washers, so a plate
  pressing on another elsewhere is not credited, and a tie never lets go and
  carries a moment across its washer as if the plates were one there. So a
  joint's prying, its faces parting where a plate pivots on an edge beyond
  its bolts, is not shown: the ear bolts stand 10 mm in from each ear's end.
- **Friction between the bounds**: bolts that hold on it while others slip,
  and the slip itself, up to each hole's clearance.
- **The weight's own path.** The design case puts the robot's doubled weight
  in at its CG, through the plug, where most of it really sits on the deck
  and the wheels: that routes more of it through deck 1 than it carries.
- **Where a restraint really holds.** The restrained shove holds the base
  down at its wheels, as a pinned base is held; a wall with a stop behind a
  caster reacts it on the lid's edge and on the stop instead. The stop's
  share into deck 1 is above; the push and the lid's edge together are
  step 3.4's ([restrained push](../studies/restrained-push.md)).
- **The base shell and the skirt**, which are PETG and fixed to deck 1. They
  would stiffen it; leaving them out is conservative for deck 1 and says
  nothing about them.
- **The dropouts' tabs in the spine's slots**, a slip fit that carries shear
  the model leaves to the tie bolts.
- **The column, its cross bolts and the fixings** —
  [mast-foot fixing](../studies/mast-foot-fixing.md) checks those.
- **Fatigue, a fall, and any test.** It is linear and computed; only a push
  test validates it ([validation plan](../../docs/validation-plan.md)).
