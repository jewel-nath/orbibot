# What the v3 layout model is, and what it reports about itself

`"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-layout-v3.py`

It builds v3, the model the studies read, from `params.py`. The parts come
from the modules in [build/v3/](v3/), one per family of parts
([ADR-0016](../../docs/adr/0016-v2-build-and-fabrication.md)); the assembly
adds them, applies `part_mass.py`'s rule, checks the whole robot and writes
`cad/chassis-layout-v3.FCStd`, **251 parts** and 27 reserved volumes, plus
`print-geometry.json`, `model-volumes.json` and `robot-frames.json` in
`out/v3/`. Every figure below is from its own output,
held against [the recording](../checks/recorded/build/build-layout-v3.txt) by
[check-build-scripts.py](../checks/check-build-scripts.py).
[record-build.py](../checks/record-build.py) runs the script under FreeCAD and
keeps what it prints.

`print-geometry.json` also names the parts each module drew, as `families`, so
a study finds the head's parts, say, from the model rather than from a list of
its own.

v3 began at parity with the frozen v2 ([build-layout-v2.md](build-layout-v2.md))
and the v3 migration plan changes v3 from there, never v2
([chassis plan](../design-plan.md)). The drive is at the rear
([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)):
the two motors' axle at X −180, 180 mm behind the mast, hangs from a T-shaped
spine ([ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)),
and two casters stand in front. Deck 1 runs back to X −280 with R50 rear
corners round the drive wheels, and 04B's R150 in front. It is drawn as the
6 mm sheet it is
([ADR-0017](../../docs/adr/0017-wall-bounded-design-case-and-6-mm-deck.md)),
so its top is at Z 136, cut back at a well round each drive wheel, with a
printed guard round each tyre under it, drilled for the parts that bolt
through it and tapped for the skirt's feet, the payload's hold-downs and the
front cliff pair's printed blocks under its front edge, and the room for the
bumper band, a rear cliff pair, side windows, the motors' leads and the
column's cables is reserved. The skirt's wall
is 4 mm ([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)), cut in eight
panels with L-shaped rear corners, and each panel is bolted down through its
foot. The column stands on a 6061 base plug on deck 1
([ADR-0012](../../docs/adr/0012-metal-mast-load-path-to-the-spine.md)), on the
spine's pad, and the spine, the dropouts and the motors' axles are drawn as
they are cut and put together. Every fastener the robot is bought with is
drawn and in the mass budget, and every joint the model makes is recorded and
held to the solids. All of it is below.

## The mass budget — the model's headline

**28.6 kg**, CG at **248 mm**, all of it modelled geometry, the CG
**143.3 mm** ahead of the drive axle. Deck 1 is **3.93 kg** of it, the
T-spine **1.09 kg**, and the two rear guards with their inserts **0.17 kg**.

| group | kg | % mass | % moment | its Z |
|---|---:|---:|---:|---:|
| drive + running gear | 10.43 | 36.4 % | 13.5 % | 92 mm |
| power + compute | 5.73 | 20.0 % | 14.9 % | 184 mm |
| column + mast cover | 1.26 | 4.4 % | 11.5 % | 645 mm |
| structure | 7.61 | 26.6 % | 17.3 % | 161 mm |
| sensors + head | 2.84 | 9.9 % | 40.4 % | 1009 mm |
| fasteners | 0.77 | 2.7 % | 2.5 % | 229 mm |

Printed and metal masses are `part_mass.py`'s rule applied to the modelled
volumes; bought parts carry assigned masses. A part above Z 248 lowers the CG
when lightened; below, it raises it. Every fastener is drawn with its washers
and nut and weighed as steel, by its own solid, where it stands. A product's
own fasteners, the motors' axle nuts, the casters' stems and the LiDAR's
screws, are in that product's mass, as each motor's end covers are in its
3.75 kg:

| fasteners | kg | its Z |
|---|---:|---:|
| under deck 1, through the spine | 0.23 | 124 mm |
| the skirt's and the pedestal's feet | 0.07 | 139 mm |
| the rear guards' | 0.01 | 131 mm |
| deck 1's hold-downs | 0.10 | 171 mm |
| the front cliff blocks' | 0.01 | 123 mm |
| the lid and the LiDAR's adapter | 0.19 | 250 mm |
| the mast shroud and deck 2 | 0.02 | 175 mm |
| the column, the fork and the D435 | 0.15 | 458 mm |

[fastener-scheme.md](../studies/fastener-scheme.md) counts them from the
joints. The sleeves, the axle spacers and the hold-downs' spacers and posts are
6061 parts and are weighed with what they hold, the front cliff blocks'
sleeves with their blocks, **0.01 kg** at Z 126 mm, the column's rivnuts, as
steel, with the column, and the shroud's and the rear guards' brass inserts
with the part they are set in.

## The column and its base plug

The column is one 40 × 40 × 2 6061 tube, **Z 146 – 1072** (926 long,
**0.75 kg**, computed from its solid with its holes and window cut). It stands
on `ColumnBasePlug`, machined 6061, **0.644 kg**: a 120 mm square, 10 mm flange
on deck 1, clamped by the four mast bolts through deck 1 and the spine's pad,
and a
solid spigot up inside the tube, tapped 10 mm deep for **16 × M6 × 12**
cross bolts two to a face on two levels, each filling **9.80 mm** of its
thread. Above the upper cross bolts the tube stands alone:
**856.5 mm** free. The cables leave it by a window in its front face,
Z 227 – 247, below deck 2 and above the spigot: a round hole 20 mm across,
its corners' radius half its width, `params.COL_WIN_R`
([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)),
which the bending a threshold crossing puts through the column's foot
reaches less sharply than square corners
([threshold-crossing.md](../studies/threshold-crossing.md)). It leaves the
cables less room than a square of its width: only a plug whose section's
diagonal is 20 mm or less passes it, and their route through it is still to
be drawn.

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
| ZLAC8015D + upright | 0.50 kg, on deck 1 |

The electronics stand where [deck1-packing.md](../studies/deck1-packing.md)
puts them, so the packed robot and the modelled one are the same, and the
driver across the robot in front of the base plug
([ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)),
below. Each is held down into deck 1's own M4 thread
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
on open ledges, which the screws and their driver reach along from in front.
The connectors on the ledges are drawn too: the power terminal block at each
end, and one over the right channel's end's lower hole, which is why that
hole takes no screw.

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

## The driver across the robot, its leads and the column's cables

The owner turned the driver across the robot
([ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)):
it stands on its back, its terminal face up, in the band of deck 1 between
the base plug's flange and the mini PC and the power block, its flange's base
facing the plug. Each channel's power terminal block and encoder header are
at its own short end, and the right channel's end carries the RES connector,
the brake resistor's, as the vendor's manual and its CANopen quick start's
photo show and the STEP's extra connector at that end does. So the left
channel's end, at Y +75, faces the left motor and the right's, at Y −75, the
right, and both motors' cables reach their own end if the drawing's cable
length runs from the shaft's end; from the motor's inboard face both are
short ([motor leads](../studies/motor-leads.md)). The build finds the drawn RES
connector at the end facing the right motor, and stops if it is not.

| | |
|---|---:|
| the driver | X 67..98, Y -75..75 |
| its upright's web, off the base plug's flange | **2.0 mm** |
| deck 2, over its top plugs / over its body | **3.70** / 17.0 mm |
| its top plugs, of the 114 from deck 1 to deck 2 | 110.3 mm |

Its 6061 upright stands behind it: a web, windowed, tapped for the driver's
three M4 through its flange, running 4 mm past each of the driver's ends so
its end threads keep **6.25 mm** of metal to its ends, and 3.00 under its top,
and a foot back from each end beside the plug's flange, **10 mm** thick so it
outlasts the driver's clamp ([hold-downs](../studies/hold-downs.md)), each
screwed into deck 1 by one M4 × 16. The web is holed 11 mm across on the base
plug's upper front cross bolts' axes. A driver on its axis reaches the
driver's three screws from in front, along the ledges, before the mini PC
goes in, and the feet's from above.

⚠️ **Deck 2 closes over its top plugs.** J3 and J4, the brakes and the I/O,
and J5, CAN, stand on its terminal face, 110.3 of the 114 mm from deck 1 to
deck 2, and each sits 5.8 mm down in its header, so it comes out only with
that much room over it, which deck 2 does not leave. The model takes them as
**right-angle plugs, ASSUMED**, their wires leaving toward −X, back over the
upright into the column's cables' room; the vendor's drawing shows plugs whose
wires leave straight up, into deck 2. They are made before deck 2 goes on.
To unplug one, or to take the driver out, the mini PC's stack comes out, the
driver's other plugs and its screws come out, and it slides forward off its
upright; deck 2 cannot come off without the mast cover, which stands on it.
The build takes the driver out that way:

| | |
|---|---|
| slid forward off its upright, clear of deck 2's front edge | 34 mm, meeting nothing |
| then lifted, the front lid plates and the LiDAR off | 118 mm, meeting nothing |

**The air round it** is what the build can say about its cooling, which the
manual asks air circulation for: 4.0 mm to the mini PC's frame in front, 17.0
under deck 2 over its body, 23.6 to the power block past its left end and
61.7 to the nearest part past its right; its back is on its upright's
windowed web. No air path is checked.

**The motors' leads** are not drawn. Each one's room is reserved round a
route (`params.motor_lead_route()`), `Res_MotorLead_L` and `_R`, a 10 mm
tube, **ASSUMED**: the motor STEP's 6 mm cable and 2 mm round it, with each
of the jacket's corners bent at `params.LEAD_BEND_R`, **30 mm, ASSUMED**,
since the vendor gives no radius. The jacket leaves the hollow shaft's
inboard end at X −180, Y ±106, Z 86.5, runs inboard at the axle's height
under the tie bracket to Y ±70, inboard of the deck bolts' socket rooms and
between the stem bolts' and the mast bolts', climbs at 30° to Z 118, 1 mm
under the spine, where three clips a side hold it, at X −110, −55 and 0, runs
forward to X 11.2, out at 15° through its loop room and up the middle of a
26 mm hole in deck 1 beside the driver's end to the split, Z 184.3. The power
branch turns in to the terminal block's U, V and W, and the signal branch
rises on to the encoder header and turns in to it; past the split the
branches turn square in the room. Each clip is a P-clip screwed up into an
M3 thread tapped in the spine, **ASSUMED**, none selected and not drawn. The
slack lies in a loop room under deck 1 round the foot of the rise, 70 mm
across and 14 deep: one turn of the jacket at its bend radius is 188.5 mm,
and [motor-leads.md](../studies/motor-leads.md) prices what it holds.
Neither room holds anything, each meets the driver only at its plugs, and
the build stops if a leg of the jacket is too short for the bends at its
ends or a room stands in a caster's sweep:

| | |
|---|---:|
| each route, to the terminal block's U, V and W / the encoder header's mouth, corners square | **394.8 / 418.5 mm** |
| what the jacket's bends take off it | 26.2 mm |
| the least a leg of the jacket has to spare past its bends | 6.0 mm |
| the nearest part but the shaft, deck 1 and the driver's body, left / right | the spine 0.77 mm, a shelf bolt 1.00 mm |
| the nearest reserved room | the wires' at the driver's end, 1.0 mm |
| the casters' sweep | 18.6 mm |
| the room inside its hole's edge | 4.5 mm |

The motor's cable is 600 ± 50 mm on its drawing;
[motor-leads.md](../studies/motor-leads.md) holds the routes to it, with
their bends, the axle's slot and a service loop.

**The other wires at the driver's ends** have their rooms too, between each
end and its lead's rise, 1.0 mm off it: the supply's DC and GND, at the left
end only, **ASSUMED**, as the manual allows either end, forward to 3.0 mm off
the power block's rear face; and the brake resistor's, from RES at the right
end forward to the driver's front, against the mini PC's frame, where its run
waits for a resistor, which [regen](../studies/regen.md) has not placed. Each
holds nothing.

**The column's cables** leave the column's window and the shroud's front
window and run round the driver's ends, as ADR-0033 has them. Their room,
`Res_ColumnCables`, is reserved in the window's band, Z 227..247: across
behind the upright, X 34..62 and out to Y ±100, round each end 3 mm off it
to X 102, the mini PC's frame's rear face, and forward over the upright and
the driver's flange to its top plugs, for their wires. It holds nothing;
the upright's top stands **2.25 mm** under it, and the build stops under 2.

**The base plug's front cross bolts.** The driver stands in front of
them. They go in at the mast step, before it, so the assembly check takes
them without it. For service, with deck 2 on and the cables in their rooms,
the build finds that each pair needs the driver off its upright; with it
off, an L-key with its long leg in reaches both, the upper pair through the
holes in the upright's web:

| | |
|---|---|
| the two at Z 164 | an L-key, its long leg in, with the driver off |
| the two at Z 215 | an L-key, its long leg in, with the driver off |

**The pack's rows.** The pack stays at X −218, and deck 1 is tapped for its
bars' posts at every station 10 mm apart from X −248 to −208, so the pack
can move back, giving lead away, with no new hole: **16 taps**,
8 a side at Y ±74.75, X −193 to −123. Its bars stand 55 and 85 mm in from its
rear end, as far either side of the cells' middle, so each takes half the
pack at every station. The build moves the pack, its tray, bars, pads and
posts, 2.84 kg, to each station, and it meets nothing:

| station, X | the CG ahead of the drive axle | the nearest part |
|---|---:|---|
| -248 | 140.3 mm | the rear skirt panel, 10.5 mm |
| -238 | 141.3 mm | a stem bolt, 9.9 mm |
| -228 | 142.3 mm | a stem bolt, 9.2 mm |
| -218, drawn | **143.3 mm** | a stem bolt, 9.2 mm |
| -208 | 144.3 mm | the base plug, 4.5 mm |

## The lid and its seat

The eight solid PETG lid plates weigh **0.901 kg**, and with their sleeves
0.92 kg at Z **251 mm**. They follow the skirt's outer rim, cut on the skirt's
own seam planes, so the rear corner plates are L-shaped as its panels are,
and clear Deck2, which stands on the mast shroud in their central opening,
and `BaseLid_F` is whole over the LiDAR's pedestal, bored only for the LiDAR's
cable and its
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
| the lid lands on | **330 cm²** — 79 on the wall top, **251 on the seat** |
| what the seat fouls | **nothing** under the lid |
| nearest to the seat | the LiDAR pedestal, 16.0 mm off the wall's inner face — **2.0 mm** clear |

The lid is structural, clamped to every skirt panel's top through its seat
([ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md)), by
**33 M4** in all: each through a 6061 sleeve in the plate and the seat, on a
12 × 1 mm washer, to a nut on the same washer slid in from inboard into a
block under the seat, so it cannot fall when the bolt is out. A nut alone is
narrower than the sleeve's pocket, so the washer under it is what the seat
bears on when the lid is pulled up. The block stops a millimetre short
of the seat's edge, and its underside slopes 45° up to that end, so a panel
printed standing needs no support under it.
The bolts keep clear of the LiDAR's adapter on the lid and of every foot bolt
below, so nothing stands over a foot bolt's head, and each nut's block stands
a printed fit clear of the next panel's seam strip below the seat.
`base_shell.lid_bolts()` and `foot_bolts()` find each run's ends to a micron
and space the bolts from them, so a face and its mirror image carry mirrored
bolts. Each lid bolt's record lines up through the sleeves, the plate and the
seat, and its head and nut have room.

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

The skirt is eight panels of 4 mm PETG, 114 mm tall, lapped at the seams by
a strip on each panel, and each fits the owner's P2S
([ADR-0028](../../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)). In
front it is cut at the R150 corners' tangent points, so each front corner is
its arc. The rear corners' R50 arcs are too short to carry a panel's land and
laps, so their seams step `params.SEAM_STEP_R` along each face, and each rear
corner is an L: its arc and a length of each face beside it (ADR-0031). Each
side face keeps a 240 mm flat, its seam in the rear half, and the rear face
is a 120 mm panel with the rear ToF's window in its middle. At 3 mm
the wall yielded across its layers under the shove on a 100 mm hand, spanning
from its foot to the lid, and the owner took it to 4 mm
([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)); the foot flange and
the seat still reach 18 mm in from the outer face, so each is 14 mm wide and
nothing inside the skirt moved. The skirt, its seat, the lid nuts' blocks
and its foot sleeves included, is **1.57 kg**. The build holds each panel and
each plate to one solid, and the panels together to the whole wall, none of
it uncovered. **35 printed parts**, each square on the 256 mm bed, the base
shell's and the rear guards among them:

| | panel, X × Y × Z mm | plate, X × Y × Z mm |
|---|---|---|
| FL | 150.0 × 165.0 × 114.0 | 165.0 × 165.0 × 3.0 |
| L, R | 255.0 × 18.0 × 114.0 | 240.0 × 190.0 × 3.0 |
| BL, BR | 205.0 × 190.0 × 114.0 | 205.0 × 205.0 × 3.0 |
| B | 18.0 × 135.0 × 114.0 | 180.0 × 120.0 × 3.0 |
| FR | 165.0 × 150.0 × 114.0 | 165.0 × 165.0 × 3.0 |
| F | 18.0 × 215.0 × 114.0 | 200.0 × 200.0 × 3.0 |

The side panels, 255.0 long with their laps, are the base shell's longest
parts.

| | |
|---|---:|
| the foot flange | 14 mm inboard, Z 136…139, fouls nothing on deck 1 |
| the flange on deck 1 | FL 100 %, L 100 %, BL 50 %, B 100 %, BR 50 %, R 100 %, FR 100 %, F 100 % |

Each panel is held down through its foot by **22 M4** in all, each on a
12 × 1 mm washer through a 6061 sleeve in the flange
([ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md)) and into
a thread tapped through deck 1: FL 3, L 4, BL 2, B 2, BR 2, R 4, FR 3, F 2.
`base_shell.foot_bolts()` stands them on the flange's centreline where deck 1
is under it, clear of the deck's edges and holes, of each caster's boss and of
the bumper's slide room under the front of the deck, with each washer clear of
the seam strips, and the build holds each to deck 1 whole round its washer
and stops if a panel has fewer than **2**. The edges they keep clear of
include the radius at each well's inner corner. There are none over the
wheel wells, where the foot has no deck, so each rear corner's L stands on
two, both on its rear face, between the rear face's pair and the well. Its
foot over the well stays on the keyed lid, and the plan's v3.9 skirt FEA
checks it
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)).
The rear guards' screws stand under the rear corners' foot behind each well,
their heads flush with deck 1, and the foot bolts keep `SKIRT_BOLT_EDGE`
clear of their countersinks, as of every other hole in deck 1.
[skirt-fixing.md](../studies/skirt-fixing.md) sizes the bolt. v2's skirt FEA,
[fea-skirt-v2.md](fea-skirt-v2.md), held v2's wall and bolts to the shove on
the keyed lid
([ADR-0029](../../docs/adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md));
v3's is the plan's v3.9 step.

## ⚠️ The casters are an assumed stem version

Each front corner carries the stem version of the Ahmed Engineering 100 mm caster —
the wheel whose top-plate drawing the owner confirmed
(vendor/); the stem version is asked of the seller
and **assumed** until they answer. On v3 the top plate also mounts inside the
turning and passage targets, but only inboard of the model's stations, and
the best stem tips steeper at the casters' edges than the best plate, so the
model carries the stem ([base-envelope.md](../studies/base-envelope.md)).

Two bodies per caster: `CasterSwivel` — shim washer, swivel head, ball race,
fork and axle, bored for one M12 stem bolt — and `CasterWheel`, **100 × 32**,
trailing behind its pivot as it does when driving forward. It is **128 mm**
tall and deck 1's underside is at 130, so the stem carries a **2 mm** shim.
The trail is an assumed **40 mm**, a standard figure for a 100 mm swivel of
that height. The two carry an assumed **1.30 kg**, at Z **88 mm**.

The pivots are at **+215**, Y **±170**, kept from v2 for their front support.
On v3, base-envelope.md's search ranks a stem farther out to the side and a
little farther back above them, steeper at the casters' edges; where the
casters stand is the owner's call. There is no rear pair: the drive axle
carries the rear
([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)).
Each stem's 50 mm boss, grown by 5 mm, has deck 1 above it all round —
**100 %** at both, and the build prints **OK**, and stops if either is not.
Deck 1 itself sets the swept radius about the drive axle's middle,
**495 mm**; the casters, swivelling, set the turning circle, **1043 mm**,
and the bumper band's room, built, 1068 (below).

## Two ToF sensors, front and rear

The owner's plan, checked in [tof-coverage.md](../studies/tof-coverage.md):
`ToF_F` and `ToF_B`. Each body is the filed STEP's envelope, pitched down by
the tilt that study chose, and the skirt has a window only where a sensor is:
`ToF_B`'s at Y 0 in the rear face's panel, a millimetre inside the rear face
at X −280.
With the cliff pair, the group is **0.05 kg** at Z 155 mm.

## The bumper band's reserved room

ADR-0013's band is not designed, and
[ADR-0034](../../docs/adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)
wraps it **90°** round each front corner to the side, in one piece on slides
along X; each end runs on along the side as a straight **55 mm** tail,
`params.BAND_TAIL`, held by a fixed guide on the side panel. Its room is
**reserved** in `params.py` and drawn as six see-through `Res_` volumes,
which have no mass and are not parts. The band moves between **5 mm** off the
skirt at full stroke and **39 mm** off at rest (30 mm of travel and a 4 mm
band). `Res_BandSpace` is its wall and tails at rest swept back through the
stroke, built exactly, not in steps: across the front from Z 60, and round
the corners and along the tails from deck 1's top, Z 136, to Z 150, each tail
at X 95…150 at rest and 65…120 at full stroke, at Y ±285…289. The slides
stand inside the skirt at each front corner, `Res_BandSlides_L` and `_R`; the
springs and switches under deck 1 between the cliff pair, `Res_BandSlides`;
and the guide that holds each tail on its side panel, `Res_BandGuide_L` and
`_R`. Each front cliff sensor's view, taken from anywhere on its face (below),
is cut from the band's room, from the springs' room and from the placeholder
bumper in it. Nothing stands in any of the rooms, which the build holds:

| room | the casters' sweep | the cliff bodies, every aim | their view | ToF windows | side windows | fouls |
|---|---:|---:|---:|---:|---:|---|
| the band's room | 8.0 mm | 5.5 | 0.5 | 32.0 | 39.7 | nothing |
| springs and switches, under deck 1 | 6.7 | 4.5 | 0.5 | 52.0 | 180.4 | nothing but the placeholder bumper it replaces |
| slides, at each corner | 8.0 | 12.1 | 23.7 | 91.8 | 110.9 | nothing |
| guides, on each side panel | 33.7 | 221.2 | 224.2 | 286.4 | 20.0 | nothing |

The view is cut from the three at **21** aims across 15…20°, the face grown
**0.5 mm**; at 41 aims, every one between included, it clears each by
**0.47 mm**.

The band sets the robot's width: twice its room's **289.0** at rest, a
**578 mm** passage, against the casters' 261.4 and the 600 mm target; the
tails and the guides stand inside it. Its room reaches **533.8 mm** from the
drive axle's middle at each front corner, at rest, 16.9° round it, so the
turning circle with the band is **1068 mm**, against the casters' 1043 and
the parts' 990. The corners stand above deck 1, from Z 136, 8.0 mm over the
casters' sweep, which stops at their mounting face, Z 128.

**The notch.** On each front cliff sensor's line, at the band's back at full
stroke, X 305, the room's bottom stands at **Z 109.84**, 0.83 mm over
`params.band_notch_z()`'s 109.01: the view's forward edge from the face's
front edge at 20°, the steeper end of the aim a reprinted block may take. At
the band's bottom edge, Z 60, the view spans Y ±60.2…117.8 over the whole
stroke, `params.band_notch_span()`, and the room is cut from ±59.7 to the
front face's end, ±100.0: **40.3 mm** of the band's lower edge rises clear at
each end of its front face, and past that end the band stands above deck 1
anyway.

**The tails and their guides.** Each tail stays inside the band's room at
every stroke. Each guide's room stands on its side panel over X 95…120, where
the tail always is, from the panel's face at Y ±250 out to the tail at ±285,
Z 136…150, and meets the tail's inner face over **25.0 mm** at every stroke,
`params.BAND_GUIDE_L`, **ASSUMED**. The guide holds the tail in Y and Z from
the first millimetre of the stroke; the bumper phase designs it, a channel or
a pin in a slot. Its room touches only its panel and deck 1's edge; the
nearest fixing, the panel's foot bolt, is 5.0 mm off it, and the side window
above it 20.0.

**Sensing.** `params.band_trip()` takes the band as one rigid body guided in
Y and Z at two stations along X: the corner slides' bushing at X 276.0, the
longest the corner room allows behind its rod's 30 mm stroke, and the end
guides' at X 107.5, **168.5 mm** apart, `params.BAND_GUIDE_BASE`. The guides'
reactions carry a push's side force and its yaw and pitch, each shared
equally by a station's left and right guide, with friction μ at each and
μ_face along the band's face where what it meets slides along it, as when the
robot spins, taken the way that needs the larger push; the springs are taken
to act on the guides' line. A push square to the face takes this many times a
head-on push at the band's centre at the guides' Z 143, the guides at μ
0.2 / 0.4 and the face at μ 0.0 / 0.5, all **ASSUMED**; at the guides' Z 143,
then at the face's bottom, Z 60 across the front and Z 136 round the corners:

| push | 0.2 / 0.0 | 0.2 / 0.5 | 0.4 / 0.0 | 0.4 / 0.5 | at the bottom: 0.2 / 0.0 | 0.2 / 0.5 | 0.4 / 0.0 | 0.4 / 0.5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| centre, Y 0 | 1.00 | 1.21 | 1.00 | 1.54 | 1.25 | 1.59 | 1.65 | 3.90 |
| φ 0, the front face's end, Y 100 | 1.31 | 1.70 | 1.90 | 5.69 | 1.77 | 2.56 | 7.62 | jams |
| φ 30° | 1.64 | 2.33 | 2.81 | 8.05 | 1.68 | 2.39 | 3.06 | 11.48 |
| φ 45° | 2.13 | 7.07 | 4.32 | jams | 2.19 | 7.38 | 4.81 | jams |
| φ 60° | 3.38 | jams | 11.00 | jams | 3.48 | jams | 13.45 | jams |
| φ 75° | 15.24 | jams | jams | jams | 16.30 | jams | jams | jams |

Past **78.7 / 52.1 / 68.2 / 41.6°** round a corner, `params.band_jam()`, at
the guides' height, and 78.5 / 51.9 / 67.5 / 41.0 at the corner's bottom, the
band jams: there it guards and does not sense. The face's friction sets most
of that. At the front face's end, Z 60 is a bound: the notch raises the
band's bottom edge there. On the corner slides alone, without the end guides,
the 12 mm bushing their room allows jams the band from the corner's start at
every friction, and everywhere but a head-on push at its centre at the
guides' height: the end guides are what let it sense. No slide or guide is
chosen.

## The front cliff pair on its printed blocks

Each front cliff body is a 13 × 25 × 10 placeholder — no sensor is selected
— hung from its pivot at X 290, Y ±89, Z 124, 6 mm under deck 1, and drawn
**15°** forward ([ADR-0034](../../docs/adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)).
Turned anywhere from straight down to 20°, it stays **3.78 mm** under deck 1
and **0.46** inside its outline, **5.46** off the casters' sweep in plan at
the least, straight down, and meets no part but its own block; the nearest
other is its block's front screw's washer, 1.00 mm off.

Each sits under a printed PETG block with its aim built in, **4.6 g**, from
Z 121.0 up to deck 1's underside, printed deck face down with no support.
Two M4 × 16 go up through 6061 sleeves in the block into the deck's own
thread, each on an ISO 7093-1 large washer, 12 × 1, the skirt's feet's,
filling 6.0 mm of it from below, its tip at the deck's top: ADR-0015's
clamped class, as ADR-0026's hold-downs are, the other way up. Each sleeve
runs the block's whole height, flush with both its faces, as every sleeve in
the model does, so the clamp runs from the washer through the sleeve to the
deck on metal, and the washer holds the block up by **1.90 mm** of PETG past
the sleeve's pocket. The screws stand at X 266.5 / 276.5, Y ±80.5 / 88.0, on
a tongue that runs back from the body between the band's slide room and the
casters' sweep, the front one far enough behind the body that its washer
clears it at every aim, the two washers **0.50 mm** apart. Under each screw,
its washer's diameter is clear to the floor: a driver's way up to it.

The block stands over the whole body, from its inboard face out, its
underside there the body's top and rear faces at its aim, with a shoulder
**2.00 mm** thick behind the rear face over the block's full height and the
body's width. The pivot stands 6 mm under deck 1 so that the block keeps
`params.CLIFF_BLOCK_SKIN`, 4 mm, over the body's top for the sensor's own
screws: at 15° it is **4.32 mm** thick at its front, X 296.28, over the whole
top. Reprinted at 20° it is **4.00** there, stopped at X 295.49, 0.62 mm
short of the body's edge at 296.11, where it would thin to 3.78.

| at 15° / 20° | |
|---|---:|
| the casters' sweep | 4.21 / 4.33 mm |
| the band's slide room under deck 1 | 2.40 / 2.40 mm |
| the band's room | 8.7 / 9.5 mm |
| each sleeve's pocket to the body | 3.12 / 3.29 mm |

The block stands nearer the casters' sweep than its body does: the
shoulder's outboard rear corner, behind the body, is the nearest. In plan,
of deck 1's holes and taps only the front panel's foot taps at X 289,
Y ±75.8 stand over the body, **0.95 mm** over its inboard edge, each bolt's
tip flush with deck 1's underside. The block stands between them, **5.27 mm**
thick there, relieved 1.0 mm deep to r 3.5 round each tip,
`params.CLIFF_FOOT_RELIEF`, so the thread opens on nothing: **1.00 mm** off
the tip, against `params.CLIFF_RELIEF_MIN`'s 0.5. The nearest other hole,
the cable's, is 25.5 mm off the body in plan. Its screws stand **17.5 mm**
from those foot bolts, past their edge distance, and it meets nothing but its
body, its sleeves, its screws and deck 1. Each sensor's cable goes up through
a hole in deck 1 behind its block, 8 mm across, **ASSUMED**, with a grommet
in it, at X 254, Y ±78.5: 2.56 mm off the block and 4.05 off the casters'
sweep in plan, opening on nothing above or below. How the sensor is screwed
to its block, and its connector, wait on the sensor.

Each sensor's view is taken from anywhere on its face, since the chosen
sensor's optics may stand anywhere on it: the face swept by the cone 15°
either side of its axis that `params.CLIFF_CONE_MAX` holds a chosen sensor
to, at 21 aims from 15 to 20°. It meets no part: **0.81 mm** off the casters'
sweep, and nearest the placeholder bumper, 0.47 mm, which is cut clear of it
as the springs' room is.

## The rear cliff pair's and the side windows' reserved room

ADR-0031 keeps room for rear cliff sensors and side sensors. Neither is
selected, so each room is a see-through `Res_` volume in `params.py`, with no
mass and no part in it, as the bumper band's are.

**The rear cliff pair**, `Res_CliffRear_L` and `_R`: under deck 1's rear
strip, behind the wells, X −276…−256, Y ±44…76, Z 114…130, round a pivot
at X −266, Y ±60, Z 127, between the rear face's foot bolts and the rear
corner's. Its rear bottom edge is cut to the fall plane the rear guards keep
inside, at the rolling radius `params.FALL_R` and every slot setting, so a
sensor in it leaves the fall unchanged. The front pair's 13 × 25 × 10
placeholder body, hung from the pivot and turned from straight down to 20°
backward, the steeper end of the 15–20° the plan gives a cliff mount, stays
**0.47 mm** inside the room, **1.16 mm** inside that plane, 0.78 mm under
deck 1 and 4.47 mm inside the outline. Nothing stands in the room, and it
clears:

| | |
|---|---:|
| the wells | 69.5 mm |
| the tyres, at either end of the slot | 92.0 mm |
| the rear ToF | 63.1 mm |
| the T-spine | **16.0 mm** |
| deck 1's nearest hole, skirt foot BL's tap, in plan | 19.3 mm |

Aimed 15 to 20° back, a sensor there looks at the floor at X −300.0 to
−312.2, **120.0 to 132.2 mm** behind the drive tyres' contact, against the
front pair's **148.2 to 160.1** ahead of the front contact patch at the same
aims. The build stops if
anything stands in the room, a hole opens over it, the room stands past the
fall plane, or the body leaves it.

**The side windows**, `Res_SideWindow_L` and `_R`: the front half of each
side face, short of the lap the front corner's seam reaches back into it, is
kept for a window, X −40…135, **175 mm**. At Z 170…210, about the ToF
ring's height, the wall there is one panel's plain wall, with no seam, lap,
spigot, nut block or fixing in it, and the room 20 mm in from the wall
behind it holds nothing; the nearest part but the skirt is the power block,
26.0 mm off. The build stops if anything else stands in the wall or the room
there. Below them the foot's bolts and above them the lid's bolts and their
nuts' blocks, the lowest **16.9 mm** above the room, run on along the face
as they do round the whole skirt.

## The T-spine, the dropouts and deck 1's wells

The rear axle hangs from one T-shaped spine
([ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)),
a 6 mm 6061 plate under deck 1, **1.09 kg**. Its pad lies under the base
plug's flange and takes the four mast bolts. Its stem, as wide as the pad,
runs back to a cross-bar round the drive axle, which reaches the dropouts
across Y, carries their tabs in its notches and holds deck 1 down to the tie
brackets by four bolts near its corners, as v2's whole spine did. The stem is
bolted to deck 1 by four M6, socket heads on washers on the deck's top, a
pair across it midway along and a pair across the pad beside the plug's
flange; nothing on deck 1 stands over them. Where the stem meets the bar the
plate's corners are rounded, and
the plate is cut clear under each tap in deck 1 above it, **18** in all, the
pack's rows' 16 and the driver's upright's feet's two, so a thread tapped
through the sheet opens on nothing. It is also tapped M3 from below at six
places, three a side along each motor's lead's lane, for the lead's clips.
Along each of the pack's rows, at Y ±74.75, the holes take **12.0 %** of the
plate's section over its whole length and **30.0 %** of the cross-bar's own
120 mm, where all eight of a row's taps stand; across the plate, sampled
every millimetre along X, the most they take is **9.2 %**, at X 44, where the
upright's feet's holes stand beside the mast bolts'. The plan's v3.9 FEA
models them and sets the plate's final size.

Each dropout is 120 mm wide, for the strike of reversing over a step, with
the axle in a ±5 mm slot, its two tabs up through the bar and its tie
bracket's two bolts 20 mm inboard of the bar's deck bolts, so a socket
reaches each deck bolt's nut from below.

Each tie bracket is a 40 × 40 × 6 angle, `params.TIE_T`, 120 mm long
([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)):
its horizontal leg is threaded onto the cross-bar's two deck bolts and its
upright leg bolted to the dropout by two M6 × 20, notched up from its foot
round the axle's nut. So that the tie bolts keep the grip, the length and
the tip they have through a 5 mm leg, the upright leg is spot-faced 1 mm
deep round each tie bolt on its inboard face, a millimetre wider than its
washer, `params.TIE_SEAT_R`, down to `params.TIE_SEAT_T`, 5 mm; the
spot-faces stand under the horizontal leg's overhang, which a cutter has to
reach past. The two brackets weigh **0.26 kg**, at Z 113 mm. The slot is as wide as the axle's
flats and a slip fit, and its ends are half circles of that width, set
so the corners of the flats, where the thread's round meets them, touch each
end with the axle 5 mm from the middle; so the slot has no square corner,
and the build, moving the axle with its wheel, finds it meets nothing.

Deck 1's wells are open to the side, cut from its edge in. Each is as long
as the tyre's section in the sheet's underside at the top of the slot, grown
so the tyre clears the sheet by 4 mm measured round it, not in plan; its
inner edge stands 4 mm inboard of the plane of the motor's inboard end's
face, 19.0 mm past the tyre, and each inner corner carries a radius.

Each motor is drawn as what turns: its tyre and its two ends, which turn
with it. The outboard end cover, `MotorCap_L` and `_R`, stands **12.6 mm**
past the tyre's face to the vendor's drawing; from the vendor's STEP it is
a 68.5 mm radius flange for 2.0 mm, then a cone from 55.5 to 48.5 at its end
face, the cone's line run over the end's round (`params.MOTOR_CAP_*`). The
inboard end, `MotorCan_L` and `_R`, stands 19.0 mm past the tyre's inboard
face, from the vendor's STEP: a 68.5 mm radius flange for 2.0 mm, a cone
from 55.5 to 48.5 out to 14.4, then the bearing boss from 25.0 to 18.0, each
line drawn a touch outside the STEP's (`params.MOTOR_IN_*`). Their mass is
in the motor's. The build moves the tyre and both ends, as the solids they
are, to the top, middle and bottom of the slot and takes the least true gap:

| | to deck 1, top / middle / bottom of the slot | to the foot flange |
|---|---|---|
| the tyre | **4.00** / 6.24 / 8.69 mm | **4.44** / 6.80 / 9.32 mm |
| the motor's inboard end | 8.60 / 8.60 / 8.60 mm | 24.80 / 27.28 / 29.96 mm |
| its outboard cover | 22.00 / 24.24 / 26.69 mm | 7.40 / 7.47 / 9.53 mm |

against ADR-0031's 4, held as `decisions.WHEEL_GAP_MIN` rather than as the
`WELL_GAP` the wells are sized by. The inboard end rises through the well
but stands 8.60 mm off deck 1, since the well's inner edge is set from the
plane of its face and only the narrow bearing boss reaches that plane. That
edge is a shear point, where the end's cone face turns past it, and the rear
guards' table below holds it with the other edges a finger reaches from
below. The build holds every other fixed part to the same gap, and names
each within twice it of a wheel: the rear guard **4.00** off the cover,
deck 1 4.00 off the tyre and the rear corner panel's foot 4.44 off the tyre.
Each tie bolt is M6 × 20, the longest stocked bolt whose tip keeps that gap
to the plane of the inboard end's face, which bounds the whole end, and
still fills its nut, the tip 0.60 past it and 6.60 short of that plane. On
the solids each tip stands **9.82 mm** off the end itself. The usual M6 × 25,
two threads past the nut, is not drawn; placed where the tie bolts stand,
its tip would be 5.60 past the nut and 1.60 short of that plane, under the
4, but 6.20 mm off the end itself on the solids. Moved, the wheels and their
axles' parts meet nothing; the build stops if any of it fails. In plan each
tyre stands **11.6 mm** inside the outline, against ADR-0030's 10, at the
R50 corner.

## The rear guards round the drive tyres

Where a tyre or one of its motor's ends turns past a fixed edge of its
well, one of deck 1's edges round it or the skirt's foot outboard, the gap
can close within a finger's reach. One printed guard a side wraps each tyre
where it rises through its well
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)):
`RearGuard_L` and `_R`, PETG at 30 % infill in the skirt's colour,
**0.081 kg** each. A block under deck 1's rear strip stands behind the tyre
and a block under the well's front edge in front of it, and a wall outboard
of the tyre joins the two, stands up through the well and runs out under the
skirt's foot flange to the skirt wall's inner face. It runs X −278.0 to
−80.0, from 2.0 mm inside deck 1's rear edge to as far ahead of the axle; Y 145 to 245.8,
from the well's inner edge to a printed fit inside the skirt wall; and Z 112
to 134 (`params.REAR_GUARD_*`). Its back and the rear corner are trimmed
`params.REAR_GUARD_OUTLINE_IN`, 2.0 mm, inside the base's outline
([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)),
so a wall behind meets the skirt, the lid and deck 1 first at every heading
and slot setting ([restrained-push.md](../studies/restrained-push.md)).

Each face it guards stands `WELL_GAP` off the swept envelope of what turns
beside it, with the axle at the top of its slot, the nearer end everywhere
the guard stands: the blocks' faces off the tyre's, so at deck 1's underside
they meet the wells' edges; the wall's inner face off the tyre's outer face;
and a pocket in the wall off the outboard cover. The pocket is the cover's
half section grown by `WELL_GAP` and turned about the axle, and it narrows
outboard, so the wall slides on over the cover. The build moves the tyre
and both the motor's ends to the top, middle and bottom of the slot and
takes the gap along each edge a finger meets, least to most:

| | top of the slot | middle | bottom |
|---|---:|---:|---:|
| *reached from below, past the guard* | | | |
| the block behind the tyre | **4.00** | 5.26–6.24 | 6.78–8.69 |
| the block in front | **4.00** | 5.26–6.24 | 6.78–8.69 |
| the wall, beside the tyre | **4.00** | 4.00 | 4.00 |
| the wall's pocket, round the cover | **4.00** | 4.00–7.44 | 4.00–10.99 |
| *reached from below, up the strip inboard of the tyre* | | | |
| deck 1's rear edge, over the guard | 4.00–6.71 | 6.24–9.20 | 8.69–11.88 |
| deck 1's front edge | 4.00–6.71 | 6.24–9.20 | 8.69–11.88 |
| deck 1's inner edge, past the motor's inboard end | 8.60–22.73 | 8.60–23.85 | 8.60–25.31 |
| the rear foot's inner edge | 4.44–5.84 | 6.80–8.29 | 9.32–10.90 |

against ADR-0031's 4, held as `decisions.WHEEL_GAP_MIN`; the build stops if
either guard or any of these edges comes nearer, and the motor's inboard end
stands at least 22.00 mm off the guard. Every edge in the table is reached
from below, some past the guard and some up the strip. The tyre turns past
each, but the cover past the wall's pocket and the motor's inboard end past
deck 1's inner edge. Past the guard, each is 4.00 mm with the axle at the
top of the slot; set lower, the gap is wider and tapers along the face, as
the table gives. Deck 1's well edges and the rear foot's inner edge are
reached up the strip of each well inboard of the tyre, between the motor's
inboard end and the guard's blocks, which is open from the floor up: it is
the base's air inlet ([skirt-thermal.md](../studies/skirt-thermal.md)), and
the build finds a vertical probe **21.0 mm** across passing up it from the
floor to the foot flange's top, behind the axle and ahead of it, at either
end of the slot. Up it a finger meets those edges. Deck 1's rear and front
edges and the rear foot's narrow toward the tyre, where it runs into them
driving forward or reversing: 6.71 mm down to 4.00 at deck 1's edge with the
axle at the top of the slot, and 11.88 down to 8.69 with it at the bottom.
Deck 1's inner edge is a shear point instead, where the motor's inboard
end's cone face turns in its own plane past it: 8.60 mm off at the axle's
station however the axle is set, since that gap is across the axle, and up
to 25.31 along its straight run toward the well's corners. ADR-0032 keeps
the band as drawn and states these gaps: every
one, past the guard or up the strip, goes to the guarding-standard check
before the build ([validation plan](../../docs/validation-plan.md)), and
closing the strip is the fix if that check fails.

**The ledge.** The wall's top stands `REAR_GUARD_LEDGE_GAP`, **2.0 mm**,
under the foot flange, out to the skirt wall's inner face, so no slot is
left open between the guard and the skirt: in every slice across the well
the widest opening between them is **2.00 mm**, and the build stops if it
reaches 4. That is half `WHEEL_GAP_MIN`, so no finger passes. The foot's run
over the well bears on the guard only if it comes down 2.0 mm. The
0.3–1.1 mm [skirt-loads.md](../studies/skirt-loads.md) has a 100 N hand move
the run is sideways, along the gap, so in use the guard does not carry the
skirt's foot; no study bounds a load pressing the run down, so the plan's
v3.9 skirt FEA models that contact or shows the gap stays open
([shell-fixing.md](../studies/shell-fixing.md)).

**The wall** is 29.8 mm thick beside the tyre and 17.2 behind the cover,
22 tall, over a 176 mm span between the blocks' faces. A side push at its
middle closes its 4.00 mm to the cover at **654 N** with its ends pinned and
**2615 N** with them fixed, the section then at 27 and 53 MPa: on the solid
17.2 mm section behind the cover all along the span, with PETG at E 2000 MPa,
`part_mass.E_PETG`, the optimistic end of its range, so these figures are
lower bounds on the solid part only and do not bound the printed one at
30 % infill. The drawn wall is thicker past the cover's cone and thinner at
the back block's foot, where the rear corner turns the outline in, and
[shell-fixing.md](../studies/shell-fixing.md) integrates it: solid, 760 N
pinned and 4586 N fixed; printed, 504 N and 2868 N, its gap closing at
31 MPa pinned. Fixed, the 53 MPa here already passes PETG's assumed 45 MPa,
the strength the studies take (`mast-foot-fixing.py`'s `PETG_F`), so with
fixed ends the band yields before its gap closes: the peak is at the back
block's foot, where the trim and the rear corner turn the outline in,
163 MPa solid and 142 MPa printed at closure, first reaching 45 MPa at
1270 N solid and 907 N printed. No design load for a side push
on it is filed, so these are reported, not held.

**The fall.** Its back stands a printed fit inside the plane the floor takes
when the robot tips back over its drive axle onto deck 1's rear bottom edge,
`params.fall_plane()`, fall-case.py's first landing, at whichever slot
setting puts that plane farthest forward. The plane is taken for a rolling
radius `params.FALL_R`, 83.5 mm: the drawing's 86.5 less `TYRE_FALL_ALLOW`,
**3.0 mm, ASSUMED**, for the drawing's 1 mm off the radius, the tyre squashed
under the robot and its wear. So deck 1's edge reaches the floor first
however the axle is set and the tyre squashed, and the fall is unchanged.
Below its trim the guard's back follows that plane, so its least margin,
**0.20 mm**, is on that cut. At its foot the margin is 0.20 / 0.61 / 0.97 mm
with the axle at the top / middle / bottom of the slot at 83.5, and
1.07 / 1.44 / 1.76 at 86.5, where fall-case.py takes the floor at 76.0°. The
foot behind the tyre is **5.88 mm** thick, held to `REAR_GUARD_FOOT_MIN`,
the skirt's own 4.0 mm wall; `rear_guard.guard()` stops under it. The rear
cliff pair's room is cut to the same plane.

**Fitting it.** Each guard slides in from the side under deck 1 with the
wheel on, before the skirt goes on: its blocks pass behind and in front of
the tyre and its cover, and its wall stays outboard of both. The build
slides it out 105.2 mm sideways, a printed fit past the outline, with the
skirt off and the tyre and both the motor's ends at either end of the slot,
and it meets nothing; its top stands under the skirt's foot, so the skirt
goes on after it. Neither guard nor its fixings stands in a reserved room;
the nearest, a deck bolt's socket room, is 44.4 mm off.

Each block holds two of `params.INSERT`'s brass M3 heat-set inserts, the
locating joint ADR-0015 sets and deck 2 on the shroud already has, one over
each face of the tyre and each in the middle of its block's section where
the insert ends. Each boss, 9.2 mm across, stands inside its block, the
least wall round an insert **2.79 mm**, taken down the pocket's full 6.7 mm,
1 mm past the 5.7 mm insert for its melt, to every face but the insert's own
pocket, so an insert breaking out of its block fails. That least wall is
round the outboard insert of each back block, the nearest to the trimmed
corner. Each guard
overlaps its inserts by their four melt rings, 92.40 mm³, and the build
stops on any other volume. An M3 × 12 countersunk screw goes down into each
through deck 1, its head flush, and fills the insert's 5.7 mm of thread, its
tip 0.7 mm short of the pocket's floor. Deck 1's edge is at least **7.1 mm**
off a screw, 2.4 × d, at the rear corner's arc, and the nearest foot bolt,
the rear corner's, **26.28 mm** off a countersink's edge, against the 8 that
every hole in the deck keeps from a foot bolt. The 4 behind the wells stand
under the rear corners' foot, flush under it, so a guard comes off after its
skirt panel. The joint names [shell-fixing.md](../studies/shell-fixing.md),
which checks it with the other locating joints on M3 inserts, and ADR-0032
also holds the guard to a published guarding standard before the build.

**Where the inserts have to be.** The 3.4 mm clearance hole leaves the 3 mm
shank **0.20 mm** each side, so an insert up to 0.20 mm off its hole's axis
still leaves the shank clear. The countersunk head centres itself in its
6.4 mm countersink, so the hole's play is not the screw's to use: an insert
that far off seats the head up to as much proud, or leans the screw; farther,
the shank bears on the hole. The inserts are to be set within ±0.20 mm of
their holes, 0.4 mm of true position.

Each guard's own solid at its foot covers **11.0 cm²** of the wells' plan
inside the foot flange's inner edge, 21.9 for both, its pocket round the end
cover counted empty. That is not what a guard takes from the inlet:
[skirt-thermal.md](../studies/skirt-thermal.md) cuts the band, the tyre and
both the motor's ends at the wells' narrowest plane, Z 130, at each slot
setting, the pocket's shell counted open where the cover does not fill it.
With the axle at the top of its slot, the setting that governs, each band
closes 13.8 cm² there, and the wells give 74 cm² of the 101 they would
without the guards.

**At the drawing's tolerance.** The motor's drawing gives the tyre Ø173 ± 2
and 44 ± 1 wide. The slot leaves the axle 0.15 mm of play each side only
while the flats' corners are between its straight sides: its end arcs
centre the axle at full travel (`drive.slot_play()`), so the build takes the
axle only where the slot lets it stand, from where the corners reach an arc
to full travel, at either end. There, with the tyre at Ø175 × 45 and its
cover moved out with its face, the least gap from the tyre falls to
**3.00 mm** to deck 1, 3.32 to the foot flange and **3.00** to the guard,
and from the cover to the guard to 3.50. These are printed at the drawing's
tolerance, not held: a delivered motor is measured before deck 1 is cut
([validation plan](../../docs/validation-plan.md)). At the nominal tyre the
slot's play alone leaves the gaps the slot's ends give: 4.00 to deck 1 and
the guard, 4.44 to the foot flange.

## Deck 1's holes, the bolts under it, and the preview DXFs

**22 holes**, each its bolt's ISO 273 medium clearance, each at least
**4.5 × d** from the deck's edge but the rear guards', 2.4 × d in the strip
behind each well; **2 × 26 mm** for the motors' leads and **2 × 8 mm** for the
front cliff sensors' cables; and **54 × 3.3 mm** tapped M4 through, at least
2.7 × d from it: 22 for the skirt's feet, 2 for the LiDAR pedestal's, 26 for
the hold-downs, the pack's rows' 16 among them, and 4 for the front cliff
blocks, each opening on nothing past its screw's tip — under the sheet, or
over it for the cliff blocks', screwed from below. No two of them are nearer
than a 2 mm web, a countersunk hole taken at its countersink:

| holes | for | bolt | its path is still stopped by |
|---|---|---|---|
| 2 × 13.5 mm | the caster stems — **pending the seller** | M12 | nothing |
| 4 × 6.6 mm | the mast foot | M6 | nothing |
| 4 × 6.6 mm | deck 1 to the spine's cross-bar | M6 | nothing |
| 4 × 6.6 mm | deck 1 to the spine's stem | M6 | nothing |
| 8 × 3.4 mm | the rear guards, countersunk | M3 | nothing |
| 2 × 26.0 mm | the motors' leads, **ASSUMED** | | nothing under it; the lead's room 4.5 mm inside its edge |
| 2 × 8.0 mm | the front cliff sensors' cables, behind each block, **ASSUMED** | | nothing above or below it |

Each path is the bolt's shank, for the caster stems with its washer, nut and
two threads above the deck, and for a rear guard's screw through deck 1
alone, since it threads into its insert. Each lead's hole stands beside the
driver's end, its edge 2.0 mm off it, 8.9 mm forward of the spine's pad and
160 mm from the deck's edge, set back so the bend into the lead's rise passes
its middle; its size passes a 3-way plug for the driver's phase places
beside the jacket (`params.LEAD_HOLE_D`), and a delivered motor's plugs set
it. The spine and the tie brackets are drilled to
match, and the bolts under deck 1 are drawn with their washers and nuts, each
length from its grip:

| bolts | through | a socket from below meets |
|---|---|---|
| 4 × M6 × 35, the mast bolts | the flange, deck 1 and the spine's pad, 22 mm | nothing |
| 4 × M6 × 30, the deck bolts | deck 1, the cross-bar and a tie bracket's leg, 18 mm | nothing |
| 4 × M6 × 25, the stem bolts | deck 1 and the stem, 12 mm | nothing |

A socket's room to each nut is a see-through `Res_Socket` volume down to the
floor. The caster stems'
nuts stand under the mini PC's and the power block's trays.
Cable holes come with the parts that need them: so far the motors' leads'
and the front cliff sensors' cables'.

`parts/flat/deck1-v3.dxf` is the sheet in R2000 and millimetres, as
`decisions.py` sets them: the outline, the M6 holes and the leads' on layer
`CUT`; the
caster stem holes, which wait on the seller, on a layer of their own,
`PENDING`, so a job run from `CUT` cannot cut them, and the front cliff
sensors' cable holes, which wait on a sensor, there too; the front cliff
blocks' taps, which wait on it too, on `PENDING_TAP`, drilled and tapped as
those on `TAP` are; the rear guards' holes on
`DRILL`, smaller than the sheet is thick, and their countersinks' diameter on
`COUNTERSINK`, cut 90° in the top face after cutting; and the skirt's, the
pedestal's and the hold-downs' threads on `TAP`, drilled 3.3 and tapped
M4 × 0.7 through. It is drawn from deck 1's bottom face, which a countersink
does not open, read back and held to the part: the outline, each well's
inner corners rounded, is one closed loop of **18 pieces** enclosing the
face's own area, and each of the **2 × 26.0**, **2 × 13.5**, **2 × 8.0**,
**12 × 6.6**, **8 × 3.4**, **8 × 6.4**, **50 × 3.3** and **4 × 3.3** circles
sits at the model's centre on its layer.

`spine-v3.dxf` and `dropout-v3.dxf` are the T-spine and one dropout — the two
dropouts are the same plate — read back the same way: the spine's outline,
notched for the dropouts' tabs, in **26 pieces** with its **12 × 6.6** holes
on `CUT`, the **18 × 4.5** clearances under deck 1's taps on `DRILL`, since
a hole smaller than its plate is thick is drilled, as ADR-0016 sets, and the
leads' clips' **6 × 2.5** on `TAP`, drilled and tapped M3; and the
dropout's in **16 pieces** with **1 cut-out**, the axle slot with its round
ends, and its
**2 × 6.6** holes. A tapped hole would go on `TAP`. All three are
**previews, not to be cut**, and each says so on the drawing; the spine's
says the v3.9 FEA sets its final size.

## Every joint, recorded and held to the solids

`build/v3/fixings.py` records each joint the model makes: the parts it passes,
head first, and whether each is clear or tapped; the fastener and its class
([ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md)); where
each one stands; what turns each end; the assembly step it is made at; and the
study that checks it. The
build holds every record to the solids — each shank meets none of the parts it
names, a ring just outside its clearance hole meets each of them and nothing
else, each head and nut has room, and each drawn fastener, at the length it
is drawn, meets no part its joint does not name — and writes the records into
`print-geometry.json` as `joints`, with the assembly order as `assembly` and
what holds each part as `held`. **27 joints, 161 fasteners**, each naming
the study that checks it. All but two are checked: the deck bolts and the
lid bolts name v3's base and skirt FEAs, the plan's step v3.9, which are not
written yet ([fastener-scheme.md](../studies/fastener-scheme.md)). The
front cliff blocks' screws are read by
[hold-downs.md](../studies/hold-downs.md), with the rest of what is screwed
into deck 1's thread:

| joint | fasteners | made at | the solids say |
|---|---|---|---|
| mast bolts | 4 × M6, to a nut | mast | lined up through 3 parts; room clear |
| deck bolts | 4 × M6, to a nut | deck | lined up through 3 parts; room clear |
| stem bolts | 4 × M6, to a nut | deck | lined up through 2 parts; room clear |
| rear guard screws | 8 × M3 countersunk, flush, down through deck 1 into heat-set inserts in the guards | guard | lined up through 3 parts; room clear |
| skirt foot bolts | 22 × M4, tapped, through a sleeve | skirt | lined up through 3 parts; room clear |
| lid bolts | 33 × M4, through sleeves to a nut on its washer held under the seat | lid | lined up through 3 parts; room clear |
| the LiDAR's adapter bolts | 4 × M4, through the adapter and sleeves in `BaseLid_F` and the pedestal's flange, to a nut on its washer held under it | lidar | lined up through 4 parts; room clear |
| the pedestal's foot bolts | 2 × M4, tapped, through sleeves in its tab | pedestal | lined up through 3 parts; room clear |
| the LiDAR's own screws | 4 × M2.5 countersunk, up through the adapter into its legs, not drawn | lidar | lined up through 2 parts; room clear |
| tie bolts | 4 × M6 × 20, to a nut, the tip 6.60 short of the plane of the motor's inboard end's face and 9.82 off the end | drive | lined up through 2 parts; room clear |
| base plug cross bolts | 16 × M6, tapped | mast | lined up through 2 parts; room clear |
| top plug cross bolts | 8 × M4 button head, tapped | fork | lined up through 2 parts; room clear |
| mast cover screws | 6 × M3 button head, through the channel and the cover into a rivnut in the column | cover | lined up through 4 parts; room clear |
| fork bolts | 4 × M4, tapped | fork | lined up through 3 parts; room clear |
| the D435 bracket's bolts | 2 × M4 countersunk, through sleeves and the cover into the top plug | camera | lined up through 5 parts; room clear |
| the D435's pivots | 2 × M4, through the cheeks into the tongue | camera | lined up through 2 parts; room clear |
| the D435's tripod screw | 1 × 1/4-20, up through the tongue into the camera | camera | lined up through 2 parts; room clear |
| the motors' axles | 2 × M16, the motor's shaft | drive | a part of the model; the nut's room clear |
| caster stems | 2 × M12, the caster's own | casters | lined up through 2 parts; room clear |
| the driver's upright's feet | 2 × M4, tapped, no washer | driver | lined up through 2 parts; room clear |
| the driver on its upright | 3 × M4, through its flange into the upright, no washer | driver | lined up through 2 parts; room clear |
| the pack's bars | 4 × M4, tapped, through a post and the tray's lug | payload | lined up through 4 parts; room clear |
| the power block's tray | 4 × M4 countersunk, tapped, through a spacer | payload | lined up through 3 parts; room clear |
| the shelf plate and the PC's tray | 4 × M4, tapped, through both spacers, the frame's lug and the tray | payload | lined up through 5 parts; room clear |
| the front cliff blocks | 4 × M4, tapped, on a 12 × 1 washer up from under each block through a sleeve | cliff | lined up through 3 parts; room clear |
| the mast shroud's feet | 4 × M4, tapped into the base plug's flange, through a sleeve in each tab | shroud | lined up through 3 parts; room clear |
| deck 2 onto the shroud | 4 × M3 button head, from counterbores into heat-set inserts | deck2 | lined up through 3 parts; room clear |

The top plug's cross bolts take ISO 7380 button heads, low enough to stand in
the mast cover's 3.5 mm gap round the column. **153 drawn fasteners** each
meet only their joint's parts; the LiDAR's screws and the casters' stems are
the product's own and not drawn.

A part is held by a joint that passes it, by one that carries it (a
product's own pieces, and the pads a hold-down clamps), or by deck 1's
hold-downs. **10 parts are held by no joint**: `Bumper`, `ToF_F`, `ToF_B`,
`Cliff_L`, `Cliff_R`, `HeadShell`, `Display_7in`, `HeadSpeaker`,
`HeadCamera` and `TiltServo`. Their fixings are open; each front cliff
body's screws to its block wait on the sensor.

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
chosen ([`v3/tool_paths.py`](v3/tool_paths.py)). They are tried in this
order:

- **at a hex socket:** a driver on the axis, 100 mm with a handle 30 mm
  across; an ISO 2936 L-key, one leg in the socket and the other swung
  through 60°, either way about; a 200 mm driver; then a ball end tilted up
  to 25° off the axis.
- **at a nut:** a socket on an extension, then an open spanner swung
  through 30° in the nut's plane.
- **a captive nut:** carried along its slot and lifted away on a rod.

**All 161 fasteners are reached:**

| end | what reaches it |
|---|---|
| heads | 129 a driver on the axis, 28 an L-key |
| nuts | 16 a socket, 4 an open spanner, 37 captive nuts carried in |

The order had to change for it, and the build now holds these:

- **The front cliff blocks go up from below after the casters**, each
  sensor screwed to its block on the bench, its cable up through its hole;
  a driver reaches each screw on its axis.
- **The rear guards go on before the skirt.** Each slides in under deck 1
  from the side the skirt's panel closes, and its screws' heads stand under
  the rear corners' foot.
- **The pedestal's nuts go in with it.** The LiDAR bolts' nuts go into the
  pedestal's flange at its step and stay in their slots under the lid until
  the LiDAR goes on.
- **The driver goes on before the mini PC.** Its screws are turned from in
  front of it, along its ledges, and the PC's frame stands 4.0 mm in front
  of it.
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

An L-key reaches the skirt's foot bolts under the seat.

What it does not do:

- **Hands, cables and mating plugs are not drawn.** A tool is checked, not
  the hand holding it or a harness in its way.
- **It checks assembly, not service.** Taking a motor off takes its rear
  corner's skirt panel, its rear guard and its tie bracket off first, though
  the build does slide each guard out with the wheel on; and taking the
  driver out takes the mini PC's stack out first, since deck 2 stands over
  it. Taking the driver out and the base plug's front cross bolts are the
  service cases it takes, above.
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

The support is the convex hull of the floor contacts: the drive tyres on the
axle line, and each caster's wheel 40 mm from its pivot, opposite the way it
last rolled. Each caster swivels on its own, so the build takes, along every
outward normal, the worst edge any heading gives, and checks that no heading
the casters share does worse. The side edge slants from a tyre in to a front
caster, so the CG stands well inside the half-track:

| | |
|---|---:|
| CG fore/aft | X **+143.3 mm** ahead of the drive axle, at X -36.7 from the mast's axis |
| the CG inside the support | **166.1 mm** from its side edge, **211.7** from its front, **143.3** from its rear, the drive axle |
| tip sideways | **33.8°**, at 6.58 m/s², over the slanting side edge |
| tip forward | **40.5°** — needs 162 mm at 6.4 m/s², has 212: **OK**, 50.1 mm to spare; at the 0.75 m/s cruise cap, 5.6 m/s², it needs 142, 69.7 to spare |
| tip rearward | **30.0°** over the drive axle, against the 27° ADR-0030 keeps |
| swept radius | **495 mm** (990 dia) about the drive axle's middle, set by `Deck1` |
| caster reach while swivelling | 521 mm (1043 dia) |
| turning circle | **1043 mm**, set by the casters' swing; 1068 with the bumper band's room |
| corner radius | 150 mm in front — square corners would sweep 541 |
| ground clearance | 130.0 mm under deck 1, its top at Z 136.0; in the belly, inboard of the dropouts from X -120 to 124, the lowest part is a stem bolt's end, at Z 112.6 |
| width over tyres | 424 mm, base 580 × 500 |
| the drive wheels at every slot setting | what turns 4.00 mm from deck 1 and the rear guards at least, 4.44 from the foot flange; they meet nothing |
| interference between parts | none over 0.01 mm³ but five known overlaps, each held to its volume: the shroud's and the two rear guards' heat-set inserts, each by its melt rings, and the head's placeholder speaker and camera in its shell's inner rounds, 83.61 and 82.49 mm³, as recorded; the build stops on any other |
| caster stems in deck 1 | boss + 5 mm, 100 % at both — **OK** |

The build stops if the robot would tip back or sideways under 27°.

Of the head-height sweep, 1200 to 1800 mm, every row stops the rigid wall
without the bumper, the tallest with **5.7 mm** of front support to spare,
but from a 1600 mm head up the backward tip over the drive axle falls under
27°, **26.2°** at 1600. The sweep takes the robot as rigid; a taller column
lets the head lag further in a stop, which
[caster stability](../studies/caster-stability.md) bounds. The head is at
1200, on a 926 mm column, and nothing has asked for a taller one.

## The forward rigid-wall stop

The tip check asks whether the rear tyres stay down while a rigid wall
stops the robot square: 0.8 m/s, the brief's speed, stopped evenly over
`params.WALL_STOP_MM`, 50 mm, an **ASSUMED** length, the robot rigid and
the wall's force taken at the floor (`params.wall_stop_accel()` and
`wall_stop_need()`), the most any share of the stop between the wall and
the tyres' braking can ask. That is **6.4 m/s²** and needs **162 mm** of
front support; with the drive at the rear the front casters' contacts stand
**212** ahead of the CG, **50.1 mm** to spare. At the 0.75 m/s cruise cap
it is 5.6 m/s², needing 142, **69.7 mm** to spare. The bumper's **30 mm** of
travel, if it braked the robot evenly too, would stretch the stop to
**4.0 m/s²**, needing **101**. So the check stays, the conservative one,
and it holds only as far as the ASSUMED 50 mm does.

Nothing drawn gives that length: the bumper is a placeholder, flush with
the skirt, and the band's travel stays the owner's requirement, with no
mechanism drawn. [Caster stability](../studies/caster-stability.md) audits
the check and answers the tip itself: by energy and by angular momentum, no
rigid wall, square or oblique, puts the robot over forward at the cruise
cap or at 0.8 m/s, so the forward tip does not rest on the bumper. What
rests on the stop's length is only whether the rear tyres stay down for an
instant: that takes an even stop a little longer than the band's travel
gives braking on its own, and the head's lag on its column asks more.

## The column's stiffness

**24.2 N/mm**, giving **0.6 mm** of head sway at 6.4 m/s² and a **15.7 Hz**
first mode, for the 6061-T6 tube's **856.5 mm** free above the base plug's
cross bolts, 40 square × 2 wall. The joint's own give is not counted.
[column-stiffness.md](../studies/column-stiffness.md) works it out from
`params.py` by a second route. It finds that head height costs stiffness far
faster than it costs the base, and that **no criterion exists** for sway or
for a first mode, so no row of its sweep can be called pass or fail.

## ⚠️ And one figure that is not a speed limit

Turned 15° forward, each front cliff sensor meets the floor at X 323.2. The
warning it gives is the gap from there back to the front casters' contact
patches, and each caster's wheel trails its pivot whichever way it last
rolled: **148.2 mm** with the casters trailing, as they do driving forward,
**108.2** sideways and **68.2** leading, after a reverse, the patches at
X 175 / 215 / 255.

> ⚠️ **That is arithmetic, not a limit.** At `params.SIM_STOP_A`,
> **2.85 m/s²**, the drawn model's hardest stop in the sim, its tyres
> skidding, the best case for distance, at an **ASSUMED** tyre grip of 0.8,
> after **20 ms** of **ASSUMED** latency, a stop ends inside those warnings
> at up to 0.86 / 0.73 / 0.57 m/s. Neither figure is
> measured: there is no measured braking deceleration in this repo and no
> measured sensor-to-stop latency. It is NOT a safe speed, and the 0.75 m/s
> cruise cap stands until stops are measured (`decisions.CRUISE_CAP_MS`,
> [ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)).
> The rear tyres brake alone: at that grip they stop the modelled robot at no
> more than **3.00 m/s²**, its CG 211.7 mm behind the front patches and 247.7
> up, 355 from them to the axle, so no harder stop is set against the
> warning.

## The sensor arc

The A1M8 sits at X 245 with its scan plane at Z 296, through a waist slot at
Z 258–320. Clear arc **349° of 360**; the missing 11° is blocked by the
column. The D435 is at Z 1050, level, on its bracket on the mast cover's
face.

## The robot's frames, for ROS

`out/v3/robot-frames.json` gives the frames and the footprint ROS takes,
relative to the drive axle about which v3 turns (the
[chassis plan](../design-plan.md)'s step v3.7). Each frame is read off the
solid it is on and held to `params.py`, and the file carries the same
`_source`, `_built` and `_inputs` as `print-geometry.json`, so
[check-build-scripts.py](../checks/check-build-scripts.py) says when it is
older than what it was built from (`paths.ROBOT_FRAMES`). Its schema:

- `units`, `{"length": "m", "angle": "rad"}`, and `axes`, x forward, y
  left, z up, ROS REP 103's.
- `origin`: `base_footprint`, the floor under the middle of the drive axle,
  the dropout slot at its middle setting. Every frame is given in it with the
  slot there.
- `slot_settings`: for each of `params.SLOT_SETTINGS`, `base_link_z` and
  `pitch`. The chassis turns about the front casters' contact patches with
  the casters trailing, `params.FRONT_SUPPORT_X`, until the drive axle, set
  that far up its slot, stands its wheel's radius, `params.AXLE_Z`, over the
  floor. With D = FRONT_SUPPORT_X − AXLE_X and h = AXLE_Z + dz, the turn is
  t = acos(AXLE_Z / √(D² + h²)) − atan2(D, h), `pitch` is −t and
  `base_link_z` is AXLE_Z cos t − D sin t.
- `frames`: each `{"parent", "xyz", "rpy", "status", "range", "from"}`.
  `parent` is `base_footprint`. `rpy` is roll, pitch and yaw about the fixed
  axes, so pitch is nose down positive. A sensor's x is the way it looks: out
  of a ToF's face, and down a cliff sensor's axis, so a cliff sensor's pitch
  is a right angle less its aim. `status` is one of the repo's words: owned,
  in hand; selected, chosen and not yet bought; placeholder, drawn but not
  chosen, or chosen and drawn at an assumed station; reserved, room kept for
  a part; and not placed. `range` is what its mount lets one of its rpy take
  — a cliff block reprinted, the D435 pitched at commissioning, a caster
  swivelling, the head tilting — or null. `from` names the solid, or the
  parameter, it was read from.
- `footprint`: `at_rest`, the plan of every part and of the bumper band's
  reserved rooms — the band at rest, its tails' travel, its slides, springs
  and guides — `[x, y]` counter-clockwise from its front face's right end,
  0.05 mm outside every arc, with every part, every room and the casters'
  swing inside it; `nav`, `params.nav_footprint()`, a coarse polygon of 20
  points 1.0 mm outside it, for a navigation stack, which the build holds
  round it; and `turning_radius`, how far deck 1, the casters' swing and the
  band's room reach from the drive axle's middle.

In millimetres and degrees, as the build prints them:

| frame | X | Y | Z | pitch | yaw | range | status |
|---|---:|---:|---:|---:|---:|---|---|
| `base_link`, the axle's middle | 0.0 | 0.0 | 86.5 | 0.0 | 0.0 | | selected |
| `lidar`, its spin axis on the scan plane | 425.0 | 0.0 | 296.0 | 0.0 | 0.0 | | owned |
| `d435`, its pivot | 215.5 | 0.0 | 1031.5 | 0.0 | 0.0 | pitch 0.0..40.0 | owned |
| `d435_bottom_screw`, its tripod thread on its bottom face, drawn level | 222.5 | 0.0 | 1037.5 | 0.0 | 0.0 | pitch 0.0..40.0 | owned |
| `tof_front`, its face | 473.5 | 0.0 | 190.0 | 6.0 | 0.0 | | selected |
| `tof_rear`, its face | -93.5 | 0.0 | 190.0 | 6.0 | 180.0 | | selected |
| `cliff_front_l` and `_r`, each face | 472.6 | ±89.0 | 114.3 | 75.0 | 0.0 | pitch 70.0..75.0 | placeholder |
| `cliff_rear_l` and `_r`, each face | -88.6 | ±60.0 | 117.3 | 75.0 | 180.0 | pitch 70.0..75.0 | reserved |
| `caster_l` and `_r`, each pivot at its mounting face | 395.0 | ±170.0 | 128.0 | 0.0 | 0.0 | yaw -180.0..180.0 | placeholder |
| `wheel_l` and `_r`, each axle | 0.0 | ±190.0 | 86.5 | 0.0 | 0.0 | | selected |
| `head_tilt`, its axis | 180.0 | 0.0 | 1200.0 | 0.0 | 0.0 | pitch -20.0..10.0 | placeholder |
| `imu`, the control shelf's box | 348.0 | -111.5 | 222.1 | 0.0 | 0.0 | | not placed |

- The LiDAR's yaw is not filed, so its frame's x is the model's.
- `d435_bottom_screw` is the camera's mount, where its own description
  fixes it; it swings with the camera's pitch about `d435`, its pivot.
- The ToF sensors are the owner's plan and not yet bought, so `selected`.
- The rear cliff pair's frames are on the front pair's body hung in their
  reserved room, aimed 15° backward.
- The casters' frames are `placeholder`: the model carries the stem version,
  **assumed**, at an assumed station, where the selected top-plate caster
  mounts only inboard of it.
- `head_tilt`'s range is `params.HEAD_TILT` as the build turns the head,
  about +Y; which end looks up is the tilt drive's to fix.
- The IMU is not placed: its frame is the middle of the reserved box
  `params.SHELF_Z1` lists it in.
- The slot, top / middle / bottom, puts `base_link` at Z 81.50 / 86.50 /
  91.50 mm and the chassis at -0.81 / +0.00 / +0.81° with the casters
  trailing; sideways and leading, the ends pitch it 0.72 and 0.66°.
- The footprint at rest runs X -100.0..519.0, Y ±289.0, 118 points; `nav`
  X -101.0..520.0, Y ±290.0. Deck 1 reaches **494.8 mm** from the drive
  axle's middle, the casters' swing 521.4 and the band's room **533.8**.

Computed from the model, not measured.

## What this document is not

- **Not a validation.** Every figure is computed from the model; nothing here
  is measured, built or tested.
- **Not the part list.** For walls and infill see
  [the print plan](../studies/print-plan.md); for the check that no part
  outweighs its own volume, [the mass audit](../studies/mass-audit.md).
- **Not a decision.** The bumper travel and the cliff geometry are reported,
  not resolved, and so are the fixings of the ten parts no joint holds.
  The caster stations stand or fall with the stem caster the seller has not
  yet confirmed.
