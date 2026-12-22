# What the v2 layout model is, and what it reports about itself

`"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-layout-v2.py`

It builds v2, which is frozen: it reads the snapshot in
[build/v2/frozen/](v2/README.md) rather than the live `params.py`, and the
studies read [v3's model](build-layout-v3.md), which began as a copy of it.
The parts come from the modules in [build/v2/](v2/), one per family of parts
([ADR-0016](../../docs/adr/0016-v2-build-and-fabrication.md)); the assembly
adds them, applies `part_mass.py`'s rule, checks the whole robot and writes
`cad/chassis-layout-v2.FCStd`, **235 parts** and 24 reserved volumes, plus
`print-geometry.json` and `model-volumes.json` in `out/v2/`. Every figure below is from its own output,
held against [the recording](../checks/recorded/build/build-layout-v2.txt) by
[check-build-scripts.py](../checks/check-build-scripts.py).
[record-build.py](../checks/record-build.py) runs the script under FreeCAD and
keeps what it prints.

`print-geometry.json` also names the parts each module drew, as `families`, so
a study finds the head's parts, say, from the model rather than from a list of
its own.

v2 began at parity with the frozen v1 ([build-layout.md](build-layout.md)),
each solid identical to its v1 twin, and the v2 plan changed v2 from there,
never v1, until v2 was frozen in turn ([chassis plan](../design-plan.md)).
Since then deck 1 is
drawn as the 6 mm sheet it is
([ADR-0017](../../docs/adr/0017-wall-bounded-design-case-and-6-mm-deck.md)),
so its top is at Z 136, and everything that stands on it, and the skirt wall,
reach 2 mm lower than on v1's 8 mm envelope. The sheet
is drilled for the parts that bolt through it and tapped for the skirt's feet
and the payload's hold-downs, and the bumper band's room is reserved. The skirt's wall is 4 mm
([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)), and each panel is
bolted down through its foot. The column stands on a 6061 base plug on deck 1
([ADR-0012](../../docs/adr/0012-metal-mast-load-path-to-the-spine.md)), the
spine grows four ears that double deck 1, and the spine, the dropouts and the
motors' axles are drawn as they are cut and put together. Every fastener the
robot is bought with is drawn and in the mass budget, and every joint the
model makes is recorded and held to the solids. All of it is below.

## The mass budget — the model's headline

**28.6 kg**, CG at **245 mm**, all of it modelled geometry. Deck 1 is
**3.35 kg** of it, and the spine with its ears **0.86 kg**.

| group | kg | % mass | % moment | its Z |
|---|---:|---:|---:|---:|
| drive + running gear | 11.36 | 39.8 % | 14.7 % | 90 mm |
| power + compute | 5.71 | 20.0 % | 15.0 % | 184 mm |
| column + mast cover | 1.26 | 4.4 % | 11.6 % | 645 mm |
| structure | 6.63 | 23.2 % | 15.4 % | 163 mm |
| sensors + head | 2.83 | 9.9 % | 40.8 % | 1013 mm |
| fasteners | 0.79 | 2.8 % | 2.5 % | 223 mm |

Printed and metal masses are `part_mass.py`'s rule applied to the modelled
volumes; bought parts carry assigned masses. A part above Z 245 lowers the CG
when lightened; below, it raises it. Every fastener is drawn with its washers
and nut and weighed as steel, by its own solid, where it stands. A product's
own fasteners, the motors' axle nuts, the casters' stems and the LiDAR's
screws, are in that product's mass:

| fasteners | kg | its Z |
|---|---:|---:|
| under deck 1, at the dropouts | 0.30 | 123 mm |
| the skirt's and the pedestal's feet | 0.06 | 139 mm |
| deck 1's hold-downs | 0.10 | 171 mm |
| the lid and the LiDAR's adapter | 0.16 | 250 mm |
| the mast shroud and deck 2 | 0.02 | 175 mm |
| the column, the fork and the D435 | 0.15 | 458 mm |

[fastener-scheme.md](../studies/fastener-scheme.md) counts them from the
joints. The sleeves, the axle spacers and the hold-downs' spacers and posts are
6061 parts and are weighed with what they hold, the column's rivnuts, as
steel, with the column, and the shroud's brass inserts with the shroud.

## The column and its base plug

The column is one 40 × 40 × 2 6061 tube, **Z 146 – 1072** (926 long,
**0.75 kg**, computed from its solid with its holes and window cut). It stands
on `ColumnBasePlug`, machined 6061, **0.644 kg**: a 120 mm square, 10 mm flange
on deck 1, clamped by the four mast bolts through deck 1 and the spine, and a
solid spigot up inside the tube, tapped 10 mm deep for **16 × M6 × 12**
cross bolts two to a face on two levels, each filling **9.80 mm** of its
thread. Above the upper cross bolts the tube stands alone:
**856.5 mm** free. The cables leave it by a 20 mm square window in its front
face, Z 227 – 247, below deck 2 and above the spigot.

`MastShroud`, **0.08 kg** of PETG with its sleeves and inserts, is what is
left of the printed foot: a 68 mm square with windows to the cross bolts and
the cable window. It stands on four foot tabs, each screwed through a 6061
sleeve into the flange's thread, and carries deck 2 at Z 250 and nothing
else: deck 2 is screwed down into heat-set inserts in its inner top corners,
in blocks whose undersides fall at 45°
([ADR-0027](../../docs/adr/0027-deck-2-screwed-to-the-shroud-and-the-shroud-to-the-plug.md)). Both clear the column by 1 mm a side, past the mast cover
rivnuts' flanges, and deck 2 has a printed fit in the lid's opening.
[deck2-fixing.md](../studies/deck2-fixing.md) holds them to a 515 N hand
pressing down anywhere on deck 2.
[mast-foot-fixing.md](../studies/mast-foot-fixing.md) checks every link of the
joint over every heading.

## The upper body and the electronics

The upper body is 04B's
([ADR-0002](../../docs/adr/0002-warm-simple-exterior.md)): a slim, straight
mast cover over the column, with the electronics down on deck 1.

| | |
|---|---:|
| mast cover, 3 segments | **0.46 kg** |
| rear cable channel, 3 pieces | 0.04 kg, cut at the cover's own seams |
| 8S LiFePO4 + tray and bars | 2.81 kg, on deck 1 |
| mini PC + tray and frame | 0.63 kg, on deck 1 |
| control shelf + plate | 0.70 kg, over the PC |
| power block + tray | 0.90 kg, on deck 1 |
| ZLAC8015D + upright | 0.48 kg, on deck 1 |

The electronics stand where [deck1-packing.md](../studies/deck1-packing.md)
puts them, so the packed robot and the modelled one are the same. Each is held
down into deck 1's own M4 thread
([ADR-0026](../../docs/adr/0026-deck-1-hold-downs-on-6061-into-its-thread.md)):
the driver by its own flange to a 6061 upright, the pack in a printed tray
under two 6061 bars, and the PC and the power block on 6061 trays over the
front casters' stem nuts, the PC under the shelf plate. The build finds every
item held:

| item | held by |
|---|---|
| `Battery_8S` | 4 × `PackBolt` |
| `Driver_ZLAC8015D` | 3 × `DriverBolt`, 2 × `DriverFootBolt` |
| `MiniPC_SER5Pro` | 4 × `ShelfBolt` |
| `ControlShelf` | 4 × `ShelfBolt` |
| `PowerBlock` | 4 × `PowerTrayBolt` |

[hold-downs.md](../studies/hold-downs.md) prices each one.

The driver is drawn as its STEP has it. Above a 5 mm base rail its housing
stops 8.5 mm short of each end of its flange. That leaves the flange's holes
on open ledges, which the screws and their key come down onto. The
connectors on the ledges are drawn too: one at each end, and one over the
front end's lower hole, which is why that hole takes no screw.

The cover
starts at the top of the LiDAR band, Z 320, so only the bare tube crosses the
scan plane. The channel is in three pieces because one strip the cover's full
length is longer than the bed's diagonal.

The D435 stands on the top segment's face on a 6061 bracket, **0.10 kg** with
the camera. Its base is bolted by two countersunk M4 through 6061 sleeves in
the cover into the top plug's spigot, between the plug's cross bolts. The
camera is screwed by its tripod thread to a 6061 tongue, which pitches between
the bracket's cheeks on two M4 pivots that lock it when tightened. It is drawn
level. The build pitches the camera and its tongue through the bracket's
range:

| | |
|---|---:|
| the range | **0 to 40°** down, set up and locked |
| what the camera and tongue meet across it | nothing |
| the camera's nearest approach | `D435Bracket`, **0.50 mm**, at 0° |

[d435-bracket.md](../studies/d435-bracket.md) sets the range by what the
camera sees, and prices the lock.

Each segment is a closed sleeve
([ADR-0025](../../docs/adr/0025-closed-mast-cover-on-screws-through-the-channel.md)),
held by two M3 button-head screws on its rear face, each through its piece of
the channel, the cover's wall and a printed pad inside it, into a rivnut in
the column's rear wall. They stand beside the channel's cable lane, 70 mm in
from each end of a segment. Pads inside each end centre the segment on the
column:

| | |
|---|---:|
| each segment's pads clear the column and its rivnuts by | **0.20 mm** as it slides |
| slid down onto deck 2 before the top plug goes in | **62 to 64 mm** |
| the lowered stack's top, under the top plug's cross-bolt heads | **8.2 mm** |
| lowered, it meets | nothing |

So the segments go on first, loose on deck 2, the top plug's cross bolts go
in above them, and each segment then slides up to its place and is screwed.
The screws draw the fit shut, onto the rivnuts' flanges and the column's front
face. [shell-fixing.md](../studies/shell-fixing.md) holds the joint.

## The lid and its seat

The eight solid PETG lid plates weigh **0.793 kg**, and with their sleeves
0.81 kg at Z **251 mm**. They follow the skirt's outer rim, clear Deck2, which
stands on the mast shroud in their central opening, and `BaseLid_F` is
whole over the LiDAR's pedestal, bored only for the LiDAR's cable and its
adapter's bolts ([ADR-0024](../../docs/adr/0024-lidar-on-an-adapter-through-the-lid.md)).
They also cover the wall top, so
they weigh a little more than [base-lid.md](../studies/base-lid.md)'s estimate
for the area inside it.

The lid lands on
[ADR-0009](../../docs/adr/0009-lidar-rises-and-the-lid-gets-a-seat.md)'s seat:
each skirt panel turns a second 14 mm inboard flange at its top, in Z
**247…250**, like the foot flange at the other end of the wall.

| | |
|---|---:|
| the lid lands on | **303 cm²** — 72 on the wall top, **231 on the seat** |
| what the seat fouls | **nothing** under the lid |
| nearest to the seat | the LiDAR pedestal, 16.0 mm off the wall's inner face — **2.0 mm** clear |

The lid is structural, clamped to every skirt panel's top through its seat
([ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md)), by
**28 M4** in all: each through a 6061 sleeve in the plate and the seat, on a
12 × 1 mm washer, to a nut on the same washer slid in from inboard into a
block under the seat, so it cannot fall when the bolt is out. A nut alone is
narrower than the sleeve's pocket, so the washer under it is what the seat
bears on when the lid is pulled up. The block stops a millimetre short
of the seat's edge, and its underside slopes 45° up to that end, so a panel
printed standing needs no support under it.
The bolts keep clear of the LiDAR's adapter on the lid and of every foot bolt
below, so nothing stands over a foot bolt's head. Each lid bolt's record
lines up through the sleeves, the plate and the seat, and its head and nut
have room.

Two printed keys at each seam between a corner plate and a face plate join
the plates ([ADR-0023](../../docs/adr/0023-hidden-keys-join-the-lid-seams.md)),
16 in all: a 2 mm dovetail tab in each of the four corner plates, in a
pocket a printed fit larger in the face plate beside it, under an unbroken
0.8 mm skin. So the face plates go on last and come off first.

The LiDAR stands on the lid
([ADR-0024](../../docs/adr/0024-lidar-on-an-adapter-through-the-lid.md)).
It is screwed up into its own four legs to a 3 mm 6061 adapter plate, and
the adapter is bolted through `BaseLid_F` into the pedestal's top flange, so
the LiDAR comes off from above before the plate does. The pedestal is a
printed tube from deck 1 to that flange, its foot a tab bolted into deck 1's
thread behind the bumper's slide room, where no hole may go. The LiDAR is
drawn as it was measured: its round head on the spin axis, its pod rearward,
its whole footprint to its full height, since its board and motor hang
between its legs. [LiDAR mount](../studies/lidar-mount.md) sizes it.

## The skirt and its feet

The skirt is eight panels of 4 mm PETG, cut at the outline's eight tangent
points so that each corner and each flat face is a panel and each fits the
owner's P2S ([ADR-0028](../../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)), 114 mm tall, lapped at the seams by a strip on
each panel. At 3 mm
the wall yielded across its layers under the shove on a 100 mm hand, spanning
from its foot to the lid, and the owner took it to 4 mm
([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)); the foot flange and
the seat still reach 18 mm in from the outer face, so each is 14 mm wide and
nothing inside the skirt moved. The skirt, its seat, the lid nuts' blocks
and its foot sleeves included, is **1.44 kg**.

| | |
|---|---:|
| the foot flange | 14 mm inboard, Z 136…139, fouls nothing on deck 1 |
| the flange on deck 1 | FL 100 %, L 21 %, BL 95 %, B 100 %, BR 95 %, R 21 %, FR 100 %, F 100 % |

Each panel is held down through its foot by **19 M4** in all, each on a
12 × 1 mm washer through a 6061 sleeve in the flange
([ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md)) and into
a thread tapped through deck 1: FL 3, L 1, BL 3, B 3, BR 3, R 1, FR 3, F 2. `base_shell.foot_bolts()`
stands them on the flange's centreline where deck 1 is under it, clear of the
deck's edges and holes, of each caster's boss and of the bumper's slide room
under the front of the deck, with each washer clear of the seam strips. There
are none over the wheel wells, where the foot has no deck; those runs hang
from the lid. [skirt-fixing.md](../studies/skirt-fixing.md) sizes the bolt,
and [fea-skirt-v2.md](fea-skirt-v2.md) holds the wall and the bolts to the
shove, on the keyed lid
([ADR-0029](../../docs/adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)).

## ⚠️ The casters are an assumed stem version

Each corner carries the stem version of the Ahmed Engineering 100 mm caster —
the wheel whose top-plate drawing the owner confirmed
(vendor/); the stem version is asked of the seller
and **assumed** until they answer. The top plate does not mount inside the
turning and passage targets with its wheels clear of the bumper, so the model
does not carry it ([base-envelope.md](../studies/base-envelope.md)).

Two bodies per caster: `CasterSwivel` — shim washer, swivel head, ball race,
fork and axle, bored for one M12 stem bolt — and `CasterWheel`, **100 × 32**,
trailing behind its pivot as it does when driving forward. It is **128 mm**
tall and deck 1's underside is at 130, so the stem carries a **2 mm** shim.
The trail is an assumed **40 mm**, a standard figure for a 100 mm swivel of
that height. The four carry an assumed **2.60 kg**, at Z **88 mm**.

The front pivots are at **+215**, Y **±170**, within a tenth of a degree
of base-envelope.md's best stem position and kept for their front support.
The rear pivots stand inboard at **−180**, Y **±103**, so that a wall a
trailing wheel holds the base off meets the lid before the head
([ADR-0022](../../docs/adr/0022-rear-casters-in-so-a-wall-meets-the-lid.md)).
Each stem's 50 mm boss, grown by 5 mm, has deck 1 above it all round —
**100 %** at every corner, and the build prints **OK**, and stops if any is
not. Deck 1 itself sets
the swept radius, **330 mm**.

## Two ToF sensors, front and rear

The owner's plan, checked in [tof-coverage.md](../studies/tof-coverage.md):
`ToF_F` and `ToF_B`. Each body is the filed STEP's envelope, pitched down by
the tilt that study chose, and the skirt has a window only where a sensor is.
With the cliff pair, the group is **0.05 kg** at Z 157 mm.

## The bumper band's reserved room

ADR-0013's band is not designed; its room is **reserved** in `params.py` as a
proposal and drawn as four see-through `Res_` volumes, which have no mass and
are not parts. The band moves between **5 mm** off the skirt at full stroke and
**39 mm** off at rest (30 mm of travel and a 4 mm band); its slides go under
deck 1 between the cliff pair, or inside the skirt at each front corner.

| | casters' sweep | cliff pair | ToF windows | fouls |
|---|---:|---:|---:|---|
| the band's room | 8.0 mm | 6.5 mm | 32.0 mm | nothing |
| slides under deck 1 | 6.7 mm | 5.5 mm | 52.0 mm | nothing but the placeholder bumper they replace |
| slides at each corner | 8.0 mm | 8.7 mm | 91.8 mm | nothing |

Built to the room, the band would reach **369 mm** from the axle, a
**739 mm** turning circle against the casters' 731, and 255 mm to the side,
inside the casters' 261. Wrapped **55°** round each corner, it stays under
the **58.7°** at which it would start to set the passage width.

⚠️ The cliff clearances are to the column under each placeholder body. A
real sensor looks down a cone, and one wider than **12.6°** half-angle from
its centre sees the band's lowest front strip. No sensor is selected, so how
low the band reaches in front of the pair is set with the sensor, in the
bumper phase.

## The spine's ears and deck 1's wells

The base FEA found deck 1 short of its targets just outboard of the spine,
where the casters' load comes round the wheel wells
([ADR-0019](../../docs/adr/0019-base-plate-targets-and-shove-restraints.md)),
and the owner chose local 6 mm doublers under the deck at the spine's four
corners. They are cut in one piece with the spine: an **ear** at each corner,
6 mm 6061 under deck 1, from the spine's end out past the wells' inner ends
and across to the wells' edge, leaving the spine on a 30 mm radius and passing
the dropout's face on a 10 mm one. Each is bolted up into deck 1 near its tip
by three countersunk M6. The spine, ears included, is **0.86 kg**. Each well's
two inner corners in deck 1 carry a 15 mm radius.
[fea-base-v2.md](fea-base-v2.md) is what the plates answer to, and its joint
models are what the ears' bolts are sized by.

## Deck 1's holes, the bolts under it, and the preview DXFs

**24 holes**, each its bolt's ISO 273 medium clearance, and each at least
**3.0 × d** from the deck's edge, and **35 × 3.3 mm** tapped M4 through, at
least 2.5 × d from it: 19 for the skirt's feet, 2 for the LiDAR pedestal's
and 14 for the hold-downs. No two of them are nearer than a 2 mm web:

| holes | for | bolt | its path is still stopped by |
|---|---|---|---|
| 4 × 13.5 mm | the caster stems — **pending the seller** | M12 | nothing |
| 4 × 6.6 mm | the mast foot | M6 | nothing |
| 4 × 6.6 mm | deck 1 to the spine | M6 | nothing |
| 12 × 6.6 mm | deck 1 to the spine's ears, countersunk | M6 | nothing |

Each path is the bolt's shank, and for the caster stems its washer, nut and
two threads above the deck. The spine and the tie brackets are drilled to
match, and the bolts under deck 1 are drawn with their washers and nuts, each
length from its grip:

| bolts | through | a socket from below meets |
|---|---|---|
| 4 × M6 × 35, the mast bolts | the flange, deck 1 and the spine, 22 mm | nothing |
| 4 × M6 × 30, the deck bolts | deck 1, the spine and a tie bracket's leg, 17 mm | nothing |
| 12 × M6 × 25 countersunk, the ear bolts | deck 1 and an ear, 12 mm | nothing |

The ear bolts are ISO 10642 countersunk screws, their heads flush in 90°
countersinks in deck 1's top face: the front ears sit under the mini PC and
the power block, and a head on the deck would stand in them. A socket's room
to each nut is a see-through `Res_Socket` volume down to the floor. The front
caster stems' nuts stand under the mini PC's and the power block's trays.
Cable holes come with the parts that need them.

`parts/flat/deck1-v2.dxf` is the sheet in R2000 and millimetres, as
`decisions.py` sets them: the outline and the M6 holes on layer `CUT`; the
caster stem holes, which wait on the seller, on a layer of their own,
`PENDING`, so a job run from `CUT` cannot cut them; each ear bolt's
countersink diameter on `COUNTERSINK`, a mark for the countersink drilled
after cutting, not a cut; and the skirt's, the pedestal's and the
hold-downs' threads on `TAP`, drilled 3.3 and tapped M4 × 0.7 through. It is drawn from deck 1's bottom face, which the
countersinks do not open, read back and held to the part: the outline is one
closed loop of **22 pieces** enclosing the face's own area, and each of the
**4 × 13.5**, **20 × 6.6**, **12 × 12.6** and **35 × 3.3** circles sits at the
model's centre on its layer.

`spine-v2.dxf` and `dropout-v2.dxf` are the spine and one dropout — the two
dropouts are the same plate — read back the same way: the spine's outline,
notched for the dropouts' tabs and grown by its ears, in **40 pieces** with
its **20 × 6.6** holes, and the dropout's in **16 pieces** with **1 cut-out**,
the axle slot, and its **2 × 6.6** holes. A hole smaller than its plate is
thick would go on a `DRILL` layer, as ADR-0016 sets, and a tapped one on
`TAP`. All three are **previews, not to be cut**, and each says so on the
drawing.

## Every joint, recorded and held to the solids

`build/v2/fixings.py` records each joint the model makes: the parts it passes,
head first, and whether each is clear or tapped; the fastener and its class
([ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md)); where
each one stands; what turns each end; the assembly step it is made at; and the
study that checks it. The
build holds every record to the solids — each shank meets none of the parts it
names, a ring just outside its clearance hole meets each of them and nothing
else, each head and nut has room, and each drawn fastener, at the length it
is drawn, meets no part its joint does not name — and writes the records into
`print-geometry.json` as `joints`, with the assembly order as `assembly` and
what holds each part as `held`. **25 joints, 151 fasteners**, every one
checked by the study the record names:

| joint | fasteners | made at | the solids say |
|---|---|---|---|
| mast bolts | 4 × M6, to a nut | mast | lined up through 3 parts; room clear |
| deck bolts | 4 × M6, to a nut | deck | lined up through 3 parts; room clear |
| ear bolts | 12 × M6 countersunk, to a nut | deck | lined up through 2 parts; room clear |
| skirt foot bolts | 19 × M4, tapped, through a sleeve | skirt | lined up through 3 parts; room clear |
| lid bolts | 28 × M4, through sleeves to a nut on its washer held under the seat | lid | lined up through 3 parts; room clear |
| the LiDAR's adapter bolts | 4 × M4, through the adapter and sleeves in `BaseLid_F` and the pedestal's flange, to a nut on its washer held under it | lidar | lined up through 4 parts; room clear |
| the pedestal's foot bolts | 2 × M4, tapped, through sleeves in its tab | pedestal | lined up through 3 parts; room clear |
| the LiDAR's own screws | 4 × M2.5 countersunk, up through the adapter into its legs, not drawn | lidar | lined up through 2 parts; room clear |
| tie bolts | 4 × M6, to a nut | drive | lined up through 2 parts; room clear |
| base plug cross bolts | 16 × M6, tapped | mast | lined up through 2 parts; room clear |
| top plug cross bolts | 8 × M4 button head, tapped | fork | lined up through 2 parts; room clear |
| mast cover screws | 6 × M3 button head, through the channel and the cover into a rivnut in the column | cover | lined up through 4 parts; room clear |
| fork bolts | 4 × M4, tapped | fork | lined up through 3 parts; room clear |
| the D435 bracket's bolts | 2 × M4 countersunk, through sleeves and the cover into the top plug | camera | lined up through 5 parts; room clear |
| the D435's pivots | 2 × M4, through the cheeks into the tongue | camera | lined up through 2 parts; room clear |
| the D435's tripod screw | 1 × 1/4-20, up through the tongue into the camera | camera | lined up through 2 parts; room clear |
| the motors' axles | 2 × M16, the motor's shaft | drive | a part of the model; the nut's room clear |
| caster stems | 4 × M12, the caster's own | casters | lined up through 2 parts; room clear |
| the driver's upright's foot | 2 × M4, tapped, no washer | driver | lined up through 2 parts; room clear |
| the driver on its upright | 3 × M4, through its flange into the upright, no washer | driver | lined up through 2 parts; room clear |
| the pack's bars | 4 × M4, tapped, through a post and the tray's lug | payload | lined up through 4 parts; room clear |
| the power block's tray | 4 × M4 countersunk, tapped, through a spacer | payload | lined up through 3 parts; room clear |
| the shelf plate and the PC's tray | 4 × M4, tapped, through both spacers, the frame's lug and the tray | payload | lined up through 5 parts; room clear |
| the mast shroud's feet | 4 × M4, tapped into the base plug's flange, through a sleeve in each tab | shroud | lined up through 3 parts; room clear |
| deck 2 onto the shroud | 4 × M3 button head, from counterbores into heat-set inserts | deck2 | lined up through 3 parts; room clear |

The top plug's cross bolts take ISO 7380 button heads, low enough to stand in
the mast cover's 3.5 mm gap round the column. **141 drawn fasteners** each
meet only their joint's parts; the LiDAR's screws and the casters' stems are
the product's own and not drawn.

A part is held by a joint that passes it, by one that carries it (a
product's own pieces, and the pads a hold-down clamps), or by deck 1's
hold-downs. **10 parts are held by no joint**: `Bumper`, `ToF_F`, `ToF_B`,
`Cliff_L`, `Cliff_R`, `HeadShell`, `Display_7in`, `HeadSpeaker`, `HeadCamera`
and `TiltServo`. Their fixings are open.

The library's own test joints — a
sleeve, a heat-set insert, a rivnut and a captive nut pocket — are built on
scratch plates and held to the same rules on every build.

Each motor's axle is drawn as the vendor's STEP has it: the shaft past the
collar, its spigot and the flatted M16 × 1.5 through the dropout's slot. The
model's dropout stands inboard of the collar, so a 6061 spacer fills the gap
from the collar's face to the dropout, and the washer and nut the motor ships
with clamp the stack from the dropout's inboard face; each tie bracket's leg is
notched round that nut. ⚠️ **ASSUMED:** that the collar may take the clamp is
the vendor's to say, or a delivered motor's, and it is open.

## Every fastener reached, in assembly order

`fixings.ASSEMBLY` is the order the robot goes together in, and each joint
names the step it is made at. The build takes each fastener at its step,
with what is on by then. That is every part a joint of an earlier step holds,
and the parts of its own step except those its record says go on after it.
It holds each fastener to two things:

- its head's diameter goes in along its axis, for its length, meeting
  nothing;
- a tool reaches each end through nothing on.

A part no joint holds yet is taken as on from the start, except the head's,
which goes on after every step.

The tools are **ASSUMED**: typical ones, sized from what they turn, and none
chosen ([`v2/tool_paths.py`](v2/tool_paths.py)). They are tried in this
order:

- **at a hex socket:** a driver on the axis, 100 mm with a handle 30 mm
  across; an ISO 2936 L-key, one leg in the socket and the other swung
  through 60°, either way about; a 200 mm driver; then a ball end tilted up
  to 25° off the axis.
- **at a nut:** a socket on an extension, then an open spanner swung
  through 30° in the nut's plane.
- **a captive nut:** carried along its slot and lifted away on a rod.

**All 151 fasteners are reached:**

| end | what reaches it |
|---|---|
| heads | 111 a driver on the axis, 33 an L-key, 1 an L-key with its long leg in |
| nuts | 26 a socket, 4 an open spanner, 32 captive nuts carried in |

The order had to change for it, and the build now holds these:

- **The skirt goes on before the driver.** Its front panel's first foot bolt
  stands 3 mm from the driver's front end, under the seat. With the driver
  in, the driver and its terminals' reserved room close every path to it.
- **The pedestal goes on before the driver too, with its nuts.** The LiDAR
  bolts' nuts slide out of the pedestal's flange toward the driver's
  terminals, so they go in at the pedestal's step. They stay in their slots
  under the lid until the LiDAR goes on.
- **The lid bolts' nuts go in with the skirt.** The pedestal stands in the
  way of two of the front panel's.
- **Each axle nut is tightened before its tie bracket goes on over it.** No
  socket or spanner reaches it through the leg's notch.
- **The power block goes on after its tray's screws, and the camera and its
  tongue after the bracket's**, as their records say.

Everything fitted after the skirt also comes down inside its seat, which the
build checks. So the check can be seen to fail, it holds one known block
too: a driver straight down onto a skirt foot bolt meets its own panel's
seat.

An L-key reaches the skirt's foot bolts under the seat. One of the driver's
screws takes the key the other way about, its long leg down the ledge.

What it does not do:

- **Hands, cables and mating plugs are not drawn.** A tool is checked, not
  the hand holding it or a harness in its way.
- **It checks assembly, not service.** Taking a motor off takes its tie
  bracket off first, and taking the front skirt panel off takes the driver
  out first.
- **No torque.** Whether the tool named can apply the joint's torque in the
  room it has is not checked.

## The column-top plug

The plug is **0.309 kg**, CG **Z 1058.2 mm**, with eight M4 × 8 button-head
cross bolts at **Z 1063.50 / 1019.50**, each filling **5.80** of its
**6.00 mm** thread. The head clears the fork
by **3.00 mm** — the arms' fixed side gap, so the angle printed beside it is
only the first of a tie — and the **plate** by **3.90 mm at -10.5°**. The
build stops if the fork ever comes nearer than `params.FORK_SWEEP_MIN`.
[yoke-fork.md](../studies/yoke-fork.md) prices the alternatives.

## What it says about standing up

| | |
|---|---:|
| CG fore/aft | X **+15.5 mm** ahead of the drive axle |
| tip sideways | **37.8°**, at 7.60 m/s² |
| tip forward | **33.0°** — needs 160 mm at 6.4 m/s², has 159: **only with the bumper**, 0.5 mm short without it |
| tip rearward | **32.4°** |
| swept radius | **330 mm** (661 dia), set by `Deck1` |
| caster reach while swivelling | 366 mm (731 dia) |
| corner radius | 150 mm — square corners would sweep 391 |
| ground clearance | 130.0 mm, deck 1's top at Z 136.0 |
| width over tyres | 424 mm, base 540 × 500 |
| wheel clashes | none |
| interference between parts | none |
| caster stems in deck 1 | boss + 5 mm, 100 % at every corner — **OK** |

Fore-aft support is measured from the CG, not the axle: the front pivot is at
215, its wheel trails 40 behind it, and the CG sits at +15.5, so the front
contact is **159 mm** away.

Of the head-height sweep, 1200 to 1800 mm, every row passes the rigid-wall
stop **only with the bumper**, today's 1200 mm head included, and the tallest
has **-44.2 mm** of front support spare against the rigid-wall case. The head is at 1200, on a 926 mm column, and nothing has
asked for a taller one.

## 🔴 The forward tip is on the edge, so it still relies on the bumper

The collision the tip check assumes, 0.8 m/s stopped dead in 50 mm against a
rigid wall, is **6.4 m/s²** and needs **160 mm** of front support; the stem
stations give **159**, **0.5 mm** short. The margin has moved within a
millimetre either side of zero as the model filled in, so the bumper is what
the forward tip rests on. The bumper's **30 mm** of travel stretches the
stop to **4.0 m/s²**, and the support needed falls to **100**, so with the
bumper there is room. The owner accepted relying on the
bumper for a caster that mounts: it makes 30 mm of working travel a
requirement on the bumper, which is still a placeholder with no mechanism
drawn.

## The column's stiffness

**24.2 N/mm**, giving **0.6 mm** of head sway at 6.4 m/s² and a **15.7 Hz**
first mode, for the 6061-T6 tube's **856.5 mm** free above the base plug's
cross bolts, 40 square × 2 wall. The joint's own give is not counted.
[column-stiffness.md](../studies/column-stiffness.md) works it out from
`params.py` by a second route. It finds that head height costs stiffness far
faster than it costs the base, and that **no criterion exists** for sway or
for a first mode, so no row of its sweep can be called pass or fail.

## ⚠️ And one figure that is not a speed limit

The cliff sensors sit at X 292, **117 mm** ahead of the front contact patch, and
the script computes that the robot *stops in time up to* **0.99 m/s**.

> ⚠️ **That is arithmetic, not a limit.** It assumes a **5.0 m/s²** brake and
> **20 ms** of latency, and **neither is validated** — there is no measured
> braking deceleration anywhere in this repo and no measured sensor-to-stop
> latency. `CLAUDE.md` forbids a hard-coded safe speed, and this is not one:
> the script prints it as arithmetic, with no verdict. It is recorded because
> the speed a geometry stops in time from is a *design* fact.

## The sensor arc

The A1M8 sits at X 245 with its scan plane at Z 296, through a waist slot at
Z 258–320. Clear arc **349° of 360**; the missing 11° is blocked by the
column. The D435 is at Z 1050, level, on its bracket on the mast cover's
face.

## What this document is not

- **Not a validation.** Every figure is computed from the model; nothing here
  is measured, built or tested.
- **Not the part list.** For walls and infill see
  [the print plan](../studies/print-plan.md); for the check that no part
  outweighs its own volume, [the mass audit](../studies/mass-audit.md).
- **Not a decision.** The bumper travel and the cliff geometry are reported,
  not resolved, and so are the fixings of the twelve parts no joint holds.
  The caster stations stand or fall with the stem caster the seller has not
  yet confirmed.
