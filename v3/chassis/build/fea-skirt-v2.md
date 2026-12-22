# fea-skirt-v2 — the skirt ring and its lid, under a hand and a wall

```
"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/fea-skirt-v2.py
```

A linear finite-element model of v2's skirt and its lid. The eight skirt
panels of [ADR-0028](../../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)
are modelled as the build draws them, as one ring coupled at its seams. The
eight lid plates are bolted to the panels' seat. The model applies two loads:

- [ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md)'s load:
  the restrained shove on a hand 100 mm square, anywhere on the skirt, to be
  held without yield.
- A wall's reaction on the lid's edge, which
  [ADR-0018](../../docs/adr/0018-free-standing-design-case-and-held-shove.md)
  also asks to be held without yield.

[ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md) took the wall to 4 mm
and [ADR-0023](../../docs/adr/0023-hidden-keys-join-the-lid-seams.md) keyed
the lid's plates, on this model's figures when the ring was four panels.
[ADR-0029](../../docs/adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)
holds the hand on the keyed lid. gmsh meshes the model and CalculiX solves
it; both come bundled with FreeCAD. It writes nothing to the tree. It takes
about two and a half hours, so [record-build.py](../checks/record-build.py)
runs it only when named. **Computed, linear, not tested.**

## What it found

**The skirt holds the shove without yield on the keyed lid: 1.51× at
worst.** The shove is 515 N on a 100 mm hand. The hand is placed every 50 mm
round the ring and at each seam, low and high: 122 hands in all.

- **Why across the layers governs.** A panel prints standing. The wall spans
  from its foot to the lid, so it bends across its layers, where it is
  weakest.
- **Where the worst is.** It is the front face's middle, with the hand low
  and the foot on its bolts: 16.6 MPa against 25 MPa, at mid-height, where
  the bumper's slide room under the front of deck 1 leaves the middle of
  the face's foot unbolted.
- **With the foot bearing.** The least is the right face, at 1.65×.
- **The finer mesh** moves the governing figure by +0.6 %.

**The keys' printed fit costs little: 1.47× with it.** A key's pocket is
0.2 mm larger all round, so a key bears only once its plates have slid that
far. Under each hand, each panel's keyed figures are added to the share of
that hand the fit lets in, times its figures on the open lid. The least is
the front face again, where that hand's share is 2 %.

**On the open lid the skirt would be short.** With no key bearing, the least
panel is at 0.95×. The left and right faces each stand on one foot bolt over
the wheel wells, and an open lid holds a seam's end only by its own plate.
That is why ADR-0029 holds the hand on the keyed lid, with the fit priced on
top.

**The keyed lid holds the wall without yield: 1.28× at worst, at a key.**
The wall's reaction is 2703 N on the lid's rear edge, straight back
([restrained push](../studies/restrained-push.md)).

- **Keyed.** The lid carries the wall to the side walls in its own plane. The
  least panel is at 2.55× and the plates at 2.70×; on the finer mesh the
  least panel falls to 2.3× and the plates' far field rises to 18.8 MPa. A
  lid bolt takes 412 N at most, 2.62× what its sleeve bears.
- **Butted.** With the plates only touching, the least panel is at 0.20×, and
  one lid bolt takes 1618 N, 0.67× what its sleeve bears. So the keys are
  what hold it.

**The worst foot bolt pulls 825 N, under the wall**, with the foot on its
bolts, at X +187, Y +234. Under a hand on the keyed lid no bolt pulls more
than 126 N. `params.SKIRT_BOLT_PULL_N` keeps the larger, and
[skirt fixing](../studies/skirt-fixing.md) sizes the bolt to it: 3.1×,
prying included.

**The LiDAR's pedestal.** Under the wall, the keyed lid at the LiDAR's bolts
moves 1.368 mm forward over deck 1 with the foot on its bolts, and 0.498 mm
with it bearing. The pedestal takes 1.47 mm forward
([LiDAR mount](../studies/lidar-mount.md)): 1.1× and 2.9×.

## The model

- **The panels as built.** Each of the eight is modelled as:
  - its 4 mm wall;
  - its 14 mm foot flange;
  - its seat, and the lid nuts' blocks under it;
  - cut for the ToF windows;
  - with its seam strip at the seam it starts at.

  They are second-order tetrahedra of PETG, linear elastic, E 2000 MPa,
  Poisson's ratio 0.38 ASSUMED: 238330 nodes at 6 mm.
- **Closed and uncut.** The strip's printed fit is closed, since that step
  is a sliver no tetrahedron can mesh; closing it thins the root by only the
  fit. The lid nuts' blocks are meshed solid, and the lid bolts' sleeve
  pockets are left uncut. They lie under the clamps' rigid patches, and
  cutting them would only crowd the mesh where the far field does not look.
- **The seams as drawn.** A panel ends at a tangent point, with the next
  panel's strip nose standing behind it.
  - The end's inner edge is tied to the nose, normal to the flat that meets
    the corner there, and nowhere else.
  - The tie runs along the line where the nose springs from its root. It is
    a line and not the whole lap, since a strip that only laps holds neither
    a pull nor a turn.
  - The tie is stiff springs, so each seam's force reads back from the
    solve.
- **The lid as cut.** The eight 3 mm plates are one layer of 15-node wedges.
  The build's 28 M4 lid bolts hold them to the seat. Each bolt is modelled
  as two rigid parts joined by stiff springs, whose forces are the bolt's
  shear and tension:
  - a patch 12 mm across on the plate's top, under the head;
  - a core as wide through the seat and its block, down to the nut's face.
- **The lid's seams, in two models.**
  - **Keyed:** the plates are tied across the seam line over each of the 16
    keys' 30 mm necks, through the plate's whole thickness. So the tie's
    force is the key's, and the key's own stress is the hand formula's.
  - **Open:** the plates touch nothing else, and the keys' node pairs are
    only watched, for how far the plates slide past each other there.
- **The foot, in two models that bound it.**
  - **On its bolts**: the build's 19 M4 bolts, from
    `base_shell.foot_bolts()`, each a rigid tie over its washer, fixed to the
    deck, and nothing else. So the flange between bolts can lift and sink.
  - **Bearing**: the flange's underside is held as well wherever deck 1 is
    under it, so it can neither lift nor sink.
- **The hand** is a pressure on a square patch of the wall's outer face,
  pushing in along its normal.
  - It is placed every 50 mm round the ring, and at each seam: flush with
    either side of it and across it.
  - Every place is taken low and high.
  - It is pushed on the keyed lid, and again on the open lid for the keys'
    fit.
- **The keys' fit.** A key's pocket is 0.2 mm larger all round, so a key
  bears only once its plates have slid that far.
  - Under each hand on the open lid, the slide is taken at the keys of the
    seam that slides second most: the plate under the hand is held once the
    keys at two of its seams bear.
  - The fit over that slide is the share of that hand taken before they
    bear.
  - Under each hand, each panel answers to its keyed figures plus that
    hand's share of its open-lid ones.
- **The wall** is restrained-push's reaction, straight back, spread evenly
  along the rear face's straight edge of the lid. It is applied in both lid
  models.
- **Printed standing, a panel's layers lie flat.** Bending up the wall pulls
  across the layers, which bond at about half the in-layer strength. Bending
  round the outline stays in them. So each answers to its own figure, both
  from [mast-foot fixing](../studies/mast-foot-fixing.md) and ASSUMED:
  25 MPa across the layers and 45 MPa along them. A lid plate prints flat,
  so it answers to 45 MPa.
- **The far field.** A peak at a sharp inside corner in the model has no
  limit and grows with the mesh. So each part answers to its far field,
  1.5 thicknesses clear of these:
  - the wall's corners with its flange, its seat and its strip root;
  - the windows and every bolt;
  - the ends of the nut blocks;
  - the seam lines;
  - on the lid, the square opening's corners, the loaded edge and each
    key's tie.

**The check.** A 114 × 30 × 4 mm strip held at one end, with 10 N at the
other, in the same tetrahedra. Its surface stress along the middle half comes
out −1.5 % and −2.3 % of the hand beam's, at 6 and 4.5 mm.

## Printed standing

Each panel's worst far field over every hand on the keyed lid, against
25 MPa across the layers and 45 MPa along them:

| panel | foot | across the layers | along them |
|---|---|---:|---:|
| front-left corner | on its bolts | 7.3 MPa, 3.41× | 3.9 MPa, 11.67× |
| front-left corner | bearing | 5.9 MPa, 4.21× | 4.5 MPa, 9.93× |
| left face | on its bolts | 13.8 MPa, 1.81× | 11.6 MPa, 3.89× |
| left face | bearing | 13.3 MPa, 1.88× | 14.1 MPa, 3.18× |
| rear-left corner | on its bolts | 8.1 MPa, 3.08× | 9.4 MPa, 4.77× |
| rear-left corner | bearing | 6.3 MPa, 3.96× | 11.1 MPa, 4.05× |
| rear face | on its bolts | 13.3 MPa, 1.88× | 6.6 MPa, 6.80× |
| rear face | bearing | 12.1 MPa, 2.07× | 6.2 MPa, 7.22× |
| rear-right corner | on its bolts | 7.4 MPa, 3.37× | 9.3 MPa, 4.86× |
| rear-right corner | bearing | 9.1 MPa, 2.74× | 11.4 MPa, 3.94× |
| right face | on its bolts | 13.7 MPa, 1.83× | 10.8 MPa, 4.16× |
| right face | bearing | 15.1 MPa, 1.65× | 13.6 MPa, 3.32× |
| front-right corner | on its bolts | 7.6 MPa, 3.27× | 3.8 MPa, 11.79× |
| front-right corner | bearing | 6.0 MPa, 4.19× | 4.7 MPa, 9.59× |
| front face | on its bolts | **16.6 MPa, 1.51×** | 9.9 MPa, 4.56× |
| front face | bearing | 12.1 MPa, 2.07× | 7.8 MPa, 5.78× |

Every panel holds without yield, and across the layers governs everywhere.
The faces govern, since each spans its whole run between two corners; a
corner is stiffened by its own curve.

- **The wall's span.** It stands from Z 136 to 250.
- **On its bolts.** Every panel's worst is at mid-height, Z 186 to 196,
  where the wall spans from the foot to the lid.
- **Bearing.** The worst moves down to the foot on most panels, at Z 145 to
  146; the left face, the rear-left corner and the front face stay at
  mid-height.

| panel | on its bolts | bearing |
|---|---|---|
| left face | X +33, Y +246, Z 186; the hand low at X +36 | X +30, Y +246, Z 187; the hand high at X +36 |
| rear face | X −236, Y +22, Z 193; the hand low at Y +12 | X −240, Y +11, Z 146; the hand high at Y +12 |
| right face | X +65, Y −246, Z 189; the hand low at X +64 | X +108, Y −250, Z 146; the hand low at X +64 |
| front face | X +296, Y +21, Z 192; the hand low at Y 0 | X +296, Y +20, Z 197; the hand low at Y 0 |

At the sharp inside corners the model reaches up to 33 MPa across the layers,
on the right face, bearing. That is past the 25 MPa limit, at a corner the
model draws with no fillet, so it is shown and not used. Whether the printed
corner holds it is a test's question.

## The keys' fit

On the open lid, the least a hand slides the plates past each other at the
keys of two seams:

| foot | the least slide | under the hand | the share of it the fit lets in |
|---|---:|---|---:|
| on its bolts | 2.2 mm | low at X −201, Y +201 | 9 % |
| bearing | 0.3 mm | low at X +253, Y −209 | 71 % |

Both hands are low on a corner, which its three foot bolts hold, so the
plates hardly move. A hand high on a face slides them far more, and its
share is small.

Under each hand, each panel answers to its keyed figures plus that hand's
share of its open-lid ones. The least panel is then at **1.47×**: the front
face, with the foot on its bolts, under the hand low at X +300, Y 0, whose
share is 2 %. Open throughout, with no key bearing, the least would be
0.95×.

## The lid under the hands

The plates print flat, so each answers to 45 MPa along its layers. On the
keyed lid:

| foot | the plates' far field | a lid bolt's shear | its tension |
|---|---:|---:|---:|
| on its bolts | 9.1 MPa, 4.96× | 221 N | 10 N |
| bearing | 9.0 MPa, 5.01× | 217 N | 10 N |

## The wall

2703 N on the lid's rear edge, straight back:

| foot | lid | least panel | lid plates | a lid bolt's shear | a foot bolt's shear |
|---|---|---:|---:|---:|---:|
| on its bolts | butted | rear face, 0.20× | 100.4 MPa, 0.45× | 1461 N | 1329 N |
| on its bolts | keyed | front-right corner, 2.74× | 16.6 MPa, **2.70×** | 412 N | 508 N |
| bearing | butted | rear-right corner, 0.28× | 38.7 MPa, 1.16× | **1618 N** | 1046 N |
| bearing | keyed | left face, **2.55×** | 12.5 MPa, 3.59× | 354 N | 390 N |

**Butted, the lid carries the wall on the rear plates' bolts.** A lid
bolt's sleeve bears on 3 mm of PETG: 1080 N at 45 MPa.

- **The bolts are short.** The worst takes 1618 N, 0.67× that.
- **The panels are short.** The rear face, on its bolts, is at 0.20×.

**Keyed, the lid carries the wall to the side walls in its own plane.**

- **The panels.** The least is the left face, bearing, across the layers at
  X +102, Y +246, Z 145.
- **The plates.** Their far field is worst at X −85, Y −212 on its bolts,
  beside the rear-right corner's keys.
- **The bolts.** A lid bolt pulls 26 N at most, and a foot bolt 825 N.

## The keys

ADR-0023's keys, two at each seam between a corner plate and a face plate,
16 in all, have a 30 mm neck, a 40 mm head and a 15 mm reach, and are 2 mm
deep. A key is held to 45 MPa along the layers:

- **At its neck:** bent at its root by the force along the seam, acting
  halfway along its reach, and pulled through its neck by the force across
  it.
- **At its flank:** in bearing.

Under the wall, with the foot on its bolts. The right side's keys mirror
these within 1 %:

| key | across | along | at its neck | flank bearing |
|---|---:|---:|---:|---:|
| BL\|B at X −147 | 345 N | 639 N | 21.7 MPa, 2.07× | 21.3 MPa, 2.11× |
| BL\|B at X −193 | 1143 N | 640 N | 35.0 MPa, **1.28×** | 21.3 MPa, 2.11× |
| BL\|L at Y +150 | 1355 N | 195 N | 27.5 MPa, 1.64× | 6.5 MPa, 6.92× |
| BL\|L at Y +200 | 593 N | 148 N | 13.6 MPa, 3.31× | 4.9 MPa, 9.14× |
| FL\|F at X +200 | 381 N | 22 N | 6.9 MPa, 6.52× | 0.7 MPa, 61.81× |
| FL\|F at X +250 | 556 N | 24 N | 9.9 MPa, 4.56× | 0.8 MPa, 55.28× |
| FL\|L at Y +150 | 109 N | 156 N | 5.7 MPa, 7.87× | 5.2 MPa, 8.65× |
| FL\|L at Y +200 | 588 N | 173 N | 14.1 MPa, 3.19× | 5.8 MPa, 7.79× |

The key's tag is the tab's plate, then the pocket's, then where it stands
along the seam: X on a seam across Y, Y on one across X. With the foot bearing, the least key is the same one at
1.53×. The two keys at each seam do not share its load evenly: the one
nearer the rim takes most of the force across the seam. That is why ADR-0023
sized the key to the worst single key's force, not to half the seam's.

Under the hands on the keyed lid, the least key is at 7.78×.

## The seams

On the keyed lid, under the hands:

| seam | leans on the nose, at most | pulls off it, at most |
|---|---:|---:|
| FL\|L | 60 N | 84 N |
| L\|BL | 215 N | 20 N |
| BL\|B | 69 N | 59 N |
| B\|BR | 55 N | 68 N |
| BR\|R | 18 N | 220 N |
| R\|FR | 77 N | 53 N |
| FR\|F | 71 N | 71 N |
| F\|FL | 61 N | 66 N |

A push is the lap in compression, as it is drawn to work. A pull is a hand
that draws an end off its nose, which the lap would let go. For those hands
the end is freer than this model holds it. The two seams inside the wheel
wells' runs, L|BL and BR|R, take the most.

## The foot bolts

| load | foot | the worst pull | on the bolt at | where it comes from |
|---|---|---:|---|---|
| a hand | on its bolts | 126 N | X −127, Y +234 | the hand high at X +292, Y +149 |
| a hand | bearing | 48 N | X +118, Y +239 | the hand low at X −14, Y +250 |
| the wall, keyed | on its bolts | **825 N** | X +187, Y +234 | — |
| the wall, keyed | bearing | 8 N | X +249, Y −198 | — |

The tie holds each bolt rigidly over its washer, so the flange's tip bearing
on the deck, which is what prying is, is not in the first model.
[Skirt fixing](../studies/skirt-fixing.md) adds prying to the largest pull.

## The mesh check

The foot on its bolts, on the keyed lid, at 6 mm and then 4.5 mm (403633
nodes). The check is run at the 18 hands that govern at 6 mm, and at the
wall:

| figure | 6 mm | 4.5 mm | change |
|---|---:|---:|---:|
| front-left corner, across / along the layers | 7.3 / 3.9 MPa | 7.4 / 4.1 MPa | +0.4 % / +5.4 % |
| left face, across / along | 13.8 / 11.6 MPa | 13.9 / 12.0 MPa | +0.8 % / +3.7 % |
| rear-left corner, across / along | 8.1 / 9.4 MPa | 8.2 / 10.5 MPa | +1.1 % / **+11.0 %** |
| rear face, across / along | 13.3 / 6.6 MPa | 13.4 / 6.7 MPa | +0.7 % / +1.0 % |
| rear-right corner, across / along | 7.4 / 9.3 MPa | 7.5 / 10.2 MPa | +1.1 % / +10.2 % |
| right face, across / along | 13.7 / 10.8 MPa | 13.7 / 10.9 MPa | +0.5 % / +0.4 % |
| front-right corner, across / along | 7.6 / 3.8 MPa | 7.7 / 4.2 MPa | +0.3 % / +9.3 % |
| front face, across / along | 16.6 / 9.9 MPa | 16.7 / 10.1 MPa | +0.6 % / +1.9 % |
| the lid under the hands | 9.1 MPa | 9.1 MPa | −0.2 % |
| the worst foot bolt under the hands | 125.8 N | 125.7 N | −0.1 % |
| the worst lid bolt under the hands | 221.3 N | 222.4 N | +0.5 % |
| the keyed wall's least panel | 2.7× | 2.3× | −15.9 % |
| the keyed wall's lid | 16.6 MPa | 18.8 MPa | +12.9 % |
| the keyed wall's worst key | 1371.7 N | 1379.1 N | +0.5 % |
| the keyed wall's worst lid bolt | 412.4 N | 400.6 N | −2.9 % |

The far field that governs, the front face's, moves by 0.6 %.

- **Along the layers** the corners move most, by up to +11.0 %, and each is
  still over four times off its limit.
- **The keyed wall.** On the finer mesh its least panel falls by 15.9 %, to
  2.3×, and its lid's far field rises by 12.9 %, to 18.8 MPa. So the 6 mm
  margins quoted for the wall are the higher ones; both stay over twice
  their limits.

Only the foot on its bolts is refined; the bearing model and the open lid
are not.

## What this does not cover

- **The seam strips' own give.** The tie makes the nose's line and the end
  move together. A nose flexing, or the printed fit, lets an end move in
  further first.
- **Contact.**
  - The foot bears on deck 1 only as the two models say.
  - The lid bears on the seat only at its bolts.
  - The keyed plates meet only at the keys' ties, not along the rest of a
    seam, where butting would carry a push.
  - A key's printed fit is closed in the keyed model. The open lid prices
    what it lets in as if the keys at two seams then bore at once; in fact
    they bear one by one as it closes.
- **The wall at any heading but straight back**, which loads another plate's
  edge. ADR-0023 gives every seam the same keys for that reason.
- **The inside corners' fillets**, which the model does not draw, and the
  peaks they would take.
- **The bolts' own strength, prying and preload.**
  [Skirt fixing](../studies/skirt-fixing.md) sizes the foot's.
- **The ToF sensors** behind their windows.
- **Printed PETG** beyond its two strengths: its real anisotropy, its creep,
  and any test. It is linear and computed; only a push test validates it
  ([validation plan](../../docs/validation-plan.md)).
