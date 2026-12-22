# Chassis plan

What the chassis CAD carries now, the rules that shape it, and the work left
before the chassis is complete. Design intent is the
[baseline](../docs/current-baseline.md). The model is v3, built by
[build/build-layout-v3.py](build/build-layout-v3.py) from
[params.py](params.py) through the part modules in `build/v3/`, and
[build-layout-v3.md](build/build-layout-v3.md) reports what it computes. v1
and v2 are frozen ([build/v1/](build/v1/README.md),
[build/v2/](build/v2/README.md)). Every figure here is computed from the
model; nothing is built, weighed or measured. The owner chose two motors at
the rear and two casters in front
([ADR-0030](../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)),
which v3 draws since the v3 migration plan's step v3.4; the steps after it,
below, complete it.

## The chassis as modelled

`cad/chassis-layout-v3.FCStd`, 251 parts and 27 reserved volumes, draws
ADR-0030's layout with
[ADR-0031](../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)'s
parts ([build layout](build/build-layout-v3.md)):

- **Drive.** Two ZLLG65ASM250-4096 V2.0 hub motors at the rear, their axle at
  X −180, 180 mm behind the mast's axis. Each hangs by its single M16 axle
  from a 6 mm 6061-T6 dropout 120 mm wide, the axle in a ±5 mm slot — a
  cantilever with nothing on the far side. The dropouts' tabs stand up
  through notches in the cross-bar of one T-shaped 6 mm spine under deck 1:
  a pad under the column's base plug, a stem 200 mm wide, and the cross-bar
  at X −240 to −120; a 40 × 40 × 6 mm angle holds each dropout down, its
  upright leg spot-faced to 5 mm under each tie bolt's head
  ([spine loads](studies/spine-loads.md),
  [ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)). The twelve bolts under deck 1 are
  drawn with their nuts, and a socket reaches each from below.
- **Deck 1.** 6 mm 6061-T6 sheet, 580 mm long and 500 wide, R150 corners in
  front and R50 behind, underside at Z 130, top at Z 136
  ([ADR-0004](../docs/adr/0004-aluminium-deck.md),
  [ADR-0017](../docs/adr/0017-wall-bounded-design-case-and-6-mm-deck.md)). At
  each drive wheel a well open to the side is cut from the tyre's section
  with a true 4 mm gap, and the sheet is drilled for the caster stems, the
  base plug and the spine, drilled and countersunk for the rear guards'
  screws, cut with a 26 mm hole beside each of the driver's ends for the
  motors' leads and an 8 mm hole behind each front cliff block for its
  sensor's cable, **ASSUMED**, and tapped for the skirt's feet, the
  hold-downs, the pack's in eight rows a side for its stations, and the
  front cliff blocks, screwed up from below. Forward of the
  spine's pad it carries every fore-aft couple to the casters
  ([deck load](studies/deck-load.md)).
- **Casters.** Two, in front
  ([ADR-0030](../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)):
  an assumed stem version of the Ahmed Engineering 100 mm swivel, asked of
  the seller, 128 mm tall on a 2 mm shim, with an assumed standard 40 mm
  trail, at X +215, Y ±170, kept for their front support
  ([base envelope](studies/base-envelope.md)). Each stem's M12 bolt and
  50 mm boss land inside deck 1.
- **Base.** An eight-panel skirt of 4 mm PETG
  ([ADR-0021](../docs/adr/0021-four-mm-skirt-wall.md),
  [ADR-0028](../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)) on a
  14 mm foot flange, bolted to deck 1 through it, each rear corner an L round
  its R50 arc, closed by eight PETG lid plates bolted to a seat flange
  ([ADR-0009](../docs/adr/0009-lidar-rises-and-the-lid-gets-a-seat.md))
  and keyed to each other across their seams
  ([ADR-0023](../docs/adr/0023-hidden-keys-join-the-lid-seams.md)). Each
  rear corner panel stands on two foot bolts behind its well, its run over
  the well hanging from the keyed lid
  ([skirt loads](studies/skirt-loads.md)). Each side face keeps X −40 to
  135 as a plain wall, no seam or fixing in it, with room reserved behind it
  for a side window ([shell splitting](studies/shell-splitting.md)).
  Inside, on deck 1: the 8S LiFePO4 pack and tray at X −218 on its tapped
  rows; the ZLAC8015D driver across the robot in front of the column, on a
  6061 upright just forward of the base plug, each channel's end facing its
  own motor
  ([ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)); the mini PC with the
  control shelf over it; and the reserved power block
  ([deck 1 packing](studies/deck1-packing.md)). Rooms are reserved for the
  motors' leads, along a lane just under the spine, through a loop room for
  their slack and up through deck 1 beside the driver's ends
  ([motor leads](studies/motor-leads.md)); for the driver's supply and brake
  resistor wires at its ends; and for the column's cables round the driver's
  ends and over its top plugs.
- **Rear guards.** A printed PETG guard all round each drive tyre, behind,
  outboard and ahead of it: a solid band from `WHEEL_GAP_MIN` off the tyre
  out to the skirt wall, its top 2.0 mm under the skirt's foot, with a
  pocket round the motor's outboard end cover, at least `WHEEL_GAP_MIN` off
  the tyre and both the motor's ends at either end of the dropout's slot,
  its back inside the plane the floor takes in a backward fall, and its back
  and rear corner trimmed 2.0 mm inside the outline, so a wall behind meets
  the skirt, the lid and deck 1 first
  ([ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)). The
  strip of each well inboard of the tyre, between the motor's inboard end
  and the guard's blocks, stays open from below as the base's air inlet.
  Each is printed at 30 % infill, 0.081 kg, and screwed up under deck 1 by
  four M3 × 12 countersunk screws, down through the deck into M3 heat-set
  inserts
  ([ADR-0032](../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md),
  [shell fixing](studies/shell-fixing.md)).
- **Low sensors.** The RPLIDAR A1M8 on a pedestal at the front, with only the
  bare column crossing its scan band. Two VL53L5CX ToF sensors, on the front
  face and the rear face, tilted down through skirt windows
  ([ToF coverage](studies/tof-coverage.md)). Two cliff sensors under the
  front edge — placeholders, none is selected — each on a printed PETG block
  that aims it 15° forward, held up into deck 1's thread by two M4 through
  6061 sleeves
  ([ADR-0034](../docs/adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md),
  [cliff view](studies/cliff-view.md)), and room reserved under the rear
  edge for a rear pair.
- **Bumper.** A placeholder box, flush with the skirt. The sprung band's
  room is reserved, wrapped 90° round each front corner to the side, its
  slides' rooms inside the skirt's front corners, a straight tail at each
  end in a guide's room on its side panel, and its bottom edge notched clear
  of each front cliff sensor's view (ADR-0034,
  [bumper wrap](studies/bumper-wrap.md)).
- **Column and mast cover.** A 40 mm square 6061-T6 tube from Z 146, standing
  on a machined 6061 base plug on deck 1 and joined to it by sixteen M6 cross
  bolts ([mast-foot fixing](studies/mast-foot-fixing.md)); its cables leave by
  a round hole 20 mm across in its front face below deck 2 (ADR-0035), and
  what is left of the printed
  foot is a shroud that carries deck 2. Over it, a 52 mm square PETG cover in
  three closed segments from Z 320 with a rear cable channel
  ([shell splitting](studies/shell-splitting.md)), each screwed through the
  channel into rivnuts in the column
  ([ADR-0025](../docs/adr/0025-closed-mast-cover-on-screws-through-the-channel.md)).
  The D435 sits on the cover's face at Z 1050, on a 6061 bracket that
  pitches it 0 to 40° down ([D435 bracket](studies/d435-bracket.md)).
- **Head.** The 7-inch head at Z 1200 on a printed tilt fork over a 6061 plug
  at the column top, tilting −20…+10°
  ([ADR-0008](../docs/adr/0008-tilt-axis-over-the-column.md),
  [ADR-0010](../docs/adr/0010-tilt-range-and-stops-on-the-plate.md)). It
  clears the fork by 3.00 mm and the plate by 3.90 mm.

What the build reports ([build layout](build/build-layout-v3.md)):

| | |
|---|---:|
| mass | 28.65 kg, 0.77 kg of it fasteners |
| CG | Z 248 mm, X −36.7 mm from the mast's axis: 143.3 mm ahead of the drive axle |
| tip sideways / forward / backward | 33.8° / 40.5° / 30.0° |
| turning circle | 1068 mm about the drive axle's middle, set by the bumper band's reserved room; 1043 with the casters' swing alone |
| the passage | 578 mm, set by the bumper band's reserved room, against the 600 mm target |
| the rigid-wall stop, over an ASSUMED 50 mm | 211.7 mm of front support against the 162 it needs at 0.8 m/s, without the bumper |
| the drive tyres | 11.6 mm inside the outline; 4.00 mm from deck 1, 4.44 from the foot flange and 4.00 from the rear guard at least |
| interference between parts | none over 0.01 mm³ but five known overlaps: the rear guards' and the shroud's heat-set inserts, and the head's placeholder speaker and camera |

The bumper band's room, wrapped to the side, sets the passage width: 578 mm
against the 600 mm target, where the casters' swing alone would set 523
([base envelope](studies/base-envelope.md),
[bumper wrap](studies/bumper-wrap.md)).

## Rules the layout keeps

- **04B / Warm Simple** ([ADR-0002](../docs/adr/0002-warm-simple-exterior.md)):
  split base panels, a flat lid, a slim segmented mast cover, a small head on
  a simple yoke. The concept renders are appearance only — sensor positions,
  sizes and caster stations come from the studies.
- **Only the bare column crosses the LiDAR band**, which is why the cover
  starts above it.
- **The casters need real swivel clearance.** No cosmetic shell around their
  forks and tyres. They, not the deck's corners, set the turning circle of
  the parts drawn; the bumper band's reserved room reaches a little further.
- **The CG stays far enough ahead of the drive axle** that the two motors at
  the peak current they are set to cannot lift the nose with a wheel wedged
  ([ADR-0030](../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md),
  [ADR-0031](../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)),
  and far enough that the acceleration cap holds; that peak is set from the
  built robot's weighed CG and the motors' torque per amp measured on the
  bench, at most 12.9 A
  ([ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)). "What v3 has to
  hold" below gives both rules and v3's figures.
- **The bumper's 30 mm of working travel is a requirement** on the bumper,
  a sprung band (ADR-0013). The forward tip does not rest on it: no rigid
  wall, square or oblique, puts v3 over forward at the cruise cap or at the
  brief's 0.8 m/s. The travel is what would keep the rear tyres down for an
  instant in a hit, which takes an even stop of at least 33.5 mm at the
  cap; braking evenly on its own it is 3.5 mm short of that
  ([caster stability](studies/caster-stability.md)). The build's check, an
  even stop over an ASSUMED 50 mm, needs 162 mm of front support at
  0.8 m/s, and v3 has 211.7, 50.1 mm to spare
  ([build layout](build/build-layout-v3.md)).
- **Deck height follows the caster.** The deck underside sits at the caster's
  height plus its shim. The dropout slot allows ±5 mm, and that adjustment is
  there for caster tolerance, not for lowering the deck.
- **The motor axle is a cantilever.** The axle-and-nut arithmetic is not a
  mounting validation: the drawing does not dimension the nut.
- **Every printed part fits the owner's Bambu Lab P2S**, a 256 mm cube
  ([ADR-0028](../docs/adr/0028-every-printed-part-on-the-owners-p2s.md), [shell splitting](studies/shell-splitting.md)). A PETG joint that carries
  a clamp gets a 6061 sleeve so its clamp path is metal
  ([ADR-0007](../docs/adr/0007-sleeved-petg-joints-printed-yoke.md)), and one
  that only locates a part gets an M3 heat-set insert
  ([ADR-0015](../docs/adr/0015-petg-fixings-by-what-they-carry.md)).
- **Every output carries its version**, and nothing is printed or cut from
  v1's or v2's ([ADR-0016](../docs/adr/0016-v2-build-and-fabrication.md)).
- **Adjustable where the aim is unknown:** an adjustable-then-locked D435
  bracket, replaceable ToF mounting panels, and a printed block under each
  front cliff sensor, re-aimed by reprinting within 15–20° (ADR-0034).
- **Check a render against the scale drawing.** `python
  chassis/build/scale-drawing.py` draws the robot at true scale; measure the
  drive wheel by its width, because the skirt hides its top.

## What is left to complete the chassis

The owner decided how the items under "Decided, not drawn" are to be done on
2026-09-24 ([ADR-0011](../docs/adr/0011-motorised-tilt-through-a-slip-clutch.md)
to [ADR-0016](../docs/adr/0016-v2-build-and-fabrication.md)); none of them is
drawn yet. The order the work is done in is the v3 migration plan below,
then the rest of the v2 plan's phases, on v3.

**Waiting on a supplier**

- **The stem caster and its trail.** The model carries an assumed stem
  version with a 40 mm trail; the owner asked the seller for both
  (caster supplier query). On v3 the confirmed
  top plate mounts only inboard of the model's stations
  ([base envelope](studies/base-envelope.md)). When the seller answers:
  redraw the caster from the seller's drawing, rerun the
  [base envelope](studies/base-envelope.md) search with the real trail and
  boss, rebuild, and measure one delivered caster before deck 1 is drilled.
- **The motors' cables.** The motor's drawing gives its cable as 600 ±
  50 mm and not where that is measured from, its diameter or its bend
  radius. Held from the shaft's end, both leads reach the driver at 550 mm,
  the signal lead by 17.0 mm; measured from the motor's inboard face, both
  are short, the signal lead by 26.0 mm, though the allowance for tying them
  along the faces is conservative ([motor leads](studies/motor-leads.md)).
  The questions are in the order plan, for the owner to
  send; one delivered motor's cable is measured before deck 1 is cut,
  `motor-leads` is rerun on it, and deck 1's lead holes and the room round
  each route are set from it.
- **The driver's plugs.** No filed document rates its supply plug, which the
  build takes at the left end alone, **ASSUMED**, so it carries both
  channels, 31.5 A at the cap and up to 45.6 A
  ([branch protection](studies/branch-protection.md)), nor says whether
  J3, J4 and J5 on its top take right-angle plugs, which the model
  **ASSUMES** with deck 2 3.70 mm over them
  ([build layout](build/build-layout-v3.md)).
- **The ToF board.** The listing gives no outline or mounting, and ST's
  datasheet and cover-glass note are not filed
  ([ToF coverage](studies/tof-coverage.md)).
- **The motor's load rating.** Its drawing's only figure is "Maximum Load
  (KG/2sets) 150", 75 kg a motor, `vendor_specs.MOTOR_MAX_LOAD_KG_PAIR`,
  with no static, rolling or shock qualifier, no axial or moment rating,
  and no material for the axle. A tyre's load reaches 2.62× it under the
  held shove ([spine loads](studies/spine-loads.md)), and the stop at one
  tyre at a wall behind 366 %, its push across running along the axle
  ([restrained push](studies/restrained-push.md)). The questions are in the
  order plan, for the owner to send.
- **The caster under a strike.** Its filed 120 kg says nothing of a strike,
  and crossing the protector puts 0.39 to 0.86× it on each
  ([threshold crossing](studies/threshold-crossing.md)); the question goes
  to the seller with the stem question
  (caster supplier query).
- **The tie brackets' stock.** A 40 × 40 × 6 mm 6061 angle, which the
  fabricator is asked for; its spot-faces are machined
  (order plan).

**Decided, not drawn**

- **Deck 1's cable holes.** The sheet carries the holes whose axis another
  part fixes, the hold-downs' among them, and a 26 mm hole for each motor's
  lead, at X 81.9, Y ±90, sized to pass a plug for the driver's phase places
  beside the jacket, **ASSUMED** until a delivered motor's plugs are
  measured; and an 8 mm hole behind each front cliff block for its sensor's
  cable, **ASSUMED**, a grommet in it, on the preview drawing's `PENDING`
  layer with the blocks' taps until a sensor is selected
  ([build layout](build/build-layout-v3.md)). Its other cable holes wait for
  the cables' routes (6.2).
- **Fixings.** Every fastener the robot is bought with is drawn and in the
  mass budget: the bolts under the spine and the tie bolts; the skirt's
  foot bolts, 22 M4 through 6061 sleeves into deck 1's own thread, two at
  each rear corner behind its well ([skirt fixing](studies/skirt-fixing.md));
  the rear guards', 8 M3 × 12 countersunk, flush in deck 1, into heat-set
  inserts in the guards ([shell fixing](studies/shell-fixing.md)); the
  lid's, 33 M4 through 6061 sleeves to nuts held under the seat; the
  LiDAR's adapter and its
  pedestal's foot ([LiDAR mount](studies/lidar-mount.md)); the mast
  cover's, 6 M3 through the channel into rivnuts in the column
  ([shell fixing](studies/shell-fixing.md)); the column's cross bolts into
  both plugs, and the fork's into the top one; the D435's bracket, 2 M4
  through the cover into the top plug, its 2 M4 pivots and its tripod
  screw ([D435 bracket](studies/d435-bracket.md)); and deck 1's hold-downs,
  14 M4 into the deck's own thread and the driver's 3 into its upright
  ([hold-downs](studies/hold-downs.md)); the front cliff blocks', 4 M4 × 16
  on 12 × 1 washers up through 6061 sleeves into deck 1's thread; and
  deck 2, 4 M3 into inserts in the mast shroud, whose 4 M4 feet go into the
  base plug's flange ([deck 2 fixing](studies/deck2-fixing.md)). The
  [fastener scheme](studies/fastener-scheme.md) counts them from the model's
  joints: 27, with 161 fasteners, 0.777 kg; 25 name a study that checks
  them, the deck bolts and the lid bolts waiting on the v3.9 FEAs. Ten
  parts no joint holds yet: the head's parts, the bumper, the ToF
  placeholders and the front cliff bodies, whose screws to their blocks wait
  on the sensor.
  A joint that carries a clamp gets a 6061 sleeve, and one that only locates
  a part gets an M3 heat-set insert (ADR-0015). The lid is clamped to the
  skirt's top edges, and a skirt panel holds the shove without yield
  ([ADR-0020](../docs/adr/0020-structural-lid-and-skirt-load.md)).
- **The tilt axis.** A geared motor through a slip clutch, the angle set by
  software (ADR-0011). No motor, clutch, bearing or angle sensor is selected,
  and the end stops' load path is open ([tilt stops](studies/tilt-stops.md),
  [tilt yoke](studies/tilt-yoke.md), [yoke fork](studies/yoke-fork.md)).
  The tilt-yoke study still takes its holding torque about the rear-bracket
  axis ADR-0008 replaced, so the drive has no holding-torque figure for the
  column axis yet.
- **The bumper**, a placeholder. It is to be a sprung band whose face stands
  proud of the skirt by its working travel and a tolerance (ADR-0013); the
  model's box is flush with the skirt, so today it has none. Its room is
  reserved: 5 mm of tolerance, a 4 mm band and a 30 mm stroke, wrapped 90°
  round each front corner to the side in one piece on slides along X, each
  end running on along the side as a straight 55 mm tail in a fixed guide on
  the side panel, and its bottom edge notched in front of each front cliff
  sensor
  ([ADR-0034](../docs/adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)).
  Built to it, the band would make the robot 578 mm wide and turn in
  1068 mm. The end guides are what let it sense: a push square to its face
  drives it back out to 68.2–78.7° round each corner while its face does
  not rub, and only to 41.6–52.1° if it does, at an **ASSUMED** friction;
  past that it guards without sensing, and nothing stops a push on an
  obstacle that yields ([bumper wrap](studies/bumper-wrap.md)). No slide,
  guide, spring or switch is chosen.
- **Cooling.** A fan blowing in through a filter, so air leaves by the foot
  gap at the wells, past the tyres, both the motor's ends and the rear
  guards: 74 cm² with the axle at the top of its slot, up to 101 at the
  bottom (ADR-0014). Nothing is drawn
  ([skirt thermal](studies/skirt-thermal.md),
  [vent options](studies/vent-options.md)).
- **What the software phase owes the chassis.** ADR-0031's tilt-stop. In
  the overhang test on the drawn v3 its limit falls with the edge's grip and
  has no floor, still falling at a frictionless edge: from a 0.20 grip up a
  braking stop must act by 20.1° of base pitch, 0.34 s after first contact,
  and over every grip by 12.3°, 0.25 s; at the edge's ASSUMED 0.5 a brake
  binds at 32.0°. One that only releases must act by 14.0° and 10.5° on the
  same terms, 16.3° at 0.5, resting on the floor's drag. Its own trigger is
  set below those by what its detection and the driver take. A trigger that
  low sits within a few degrees of the nose's own rise crossing the cable
  protector at the cap, about 10°, where at 0.2 m/s the nose rises about a
  third as far, and known thresholds are crossed slowly. A stop that saves
  the robot leaves it leaning on the edge with little in hand, a 1.0 N pull
  at the head, the 1:12 ramp or a 1° slope taking it over at the desk, so
  the software then backs it out, which at 0.10 m/s stands it up
  ([overhang](sim/overhang.md)). Under an edge up to 450 mm high, at
  1100 mm, or turned at 1300 mm, the robot wedges short of the braking
  trigger with the drive pushing on, where the tilt-stop never acts, so the
  software also stops the drive when it pushes without moving, within a
  time a bench test sets ([ADR-0036](../docs/adr/0036-stop-the-drive-when-it-pushes-without-moving.md)). And ADR-0035's
  two: known thresholds crossed slowly (`decisions.SLOW_KNOWN_THRESHOLDS`), at a speed the
  crossing test and the v3.9 FEA set, and slow reversing near walls, the
  rear ToF watching (`decisions.REVERSE_SLOWLY_NEAR_WALLS`), so a skirting
  board meets the printed rear guards gently. How the robot finds a
  threshold it does not know of is open. The bumper phase checks that a
  broken rear guard cannot jam its tyre
  (`decisions.REAR_GUARDS_REPLACEABLE`). No software exists
  ([ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).

**Design, nothing decided yet**

- **The cliff sensors**, placeholders. None is selected; the chosen one's
  cone, taken from anywhere on its face, must fit inside 15° either side of
  its axis, `params.CLIFF_CONE_MAX`, and its printed block is reprinted for
  its own body, screws and connector ([cliff view](studies/cliff-view.md)).
  Its warning depends on how the casters are turned, and the stop
  arithmetic against it is not a safe speed.
- **The rear cliff pair's mount.** The room reserved under deck 1's rear
  strip, Z 114 to 130, its pivot 3 mm under the deck, and 20 × 32 mm in plan,
  is too shallow and too small for the front pair's block, which needs its
  pivot 6 mm under the deck and a tongue back to its two screws
  ([build layout](build/build-layout-v3.md)). When the rear pair is
  designed, it gets a mount of its own or a larger room.
- **Cables** through the column and the channel; their route out through
  the column's round hole, which leaves them less room than a square of its
  width would, so only a plug whose section's diagonal is 20 mm or less
  passes it ([mast-foot fixing](studies/mast-foot-fixing.md)); the
  column's cables' route round the driver's ends, which
  [ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md) leaves open and the
  build reserves room for; and the motors' lead harness and the connector
  bends at the driver's terminals: three P-clips a side on M3 taps in the
  spine are **ASSUMED** and not drawn, no clip, tie, grommet, clamp at the
  dropout or strain relief is chosen, and the leads' bend radius is
  **ASSUMED** at 30 mm ([motor leads](studies/motor-leads.md)).
- **The driver's service and cooling.** The plugs on its top, J3, J4 and
  J5, are **ASSUMED** right-angle plugs and go in before deck 2; reaching
  them later takes the mini PC's stack out and the driver 34 mm forward off
  its upright, as the owner chose over a removable strip of deck 2
  ([ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)).
  No air path round the driver is checked: the build gives only the gaps
  round it, 4.0 mm to the mini PC's frame, 17.0 under deck 2, and 23.6 and
  61.7 past its ends. Its brake resistor is not placed
  ([build layout](build/build-layout-v3.md)).
- **The wells' inner edge and the tie bolts.** Each well's inner edge stands
  4 mm inboard of the plane of the motor's inboard end's face, which only
  the end's narrow bearing boss reaches, so the end itself stands 8.60 mm
  off deck 1 at its nearest, a shear point the guarding-standard check
  judges with the strip's other edges
  ([build layout](build/build-layout-v3.md)). The edge could move outboard
  until it too stood 4 mm off the end, which would narrow the strip inboard
  of each tyre, the base's air inlet. An M6 × 25 tie bolt,
  standing the usual two threads past its nut, is not drawn: placed where
  the tie bolts stand, its tip is 1.60 mm short of the plane of the inboard
  end's face and 6.20 mm off the end itself on the solids, printed, not
  held. Neither is decided.

**Strength that no study closes**

- **The column's foot in fatigue.** Crossing the 20 mm protector at the
  0.75 m/s cruise cap, the drawn column's round hole and the cross-bolt
  holes under it stand at 0.25 to 0.28× of the assumed life on the best
  estimate, 0.13 to 0.37× over the range, and no change to the column a
  build can make meets the life at the cap
  ([threshold crossing](studies/threshold-crossing.md)): known thresholds
  are crossed slowly
  ([ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).
  The stress concentrations are assumed, and an unplanned crossing at the
  cap still costs a real share of the life; the v3.9 FEA's stress at the
  hole and the holes, and the crossing test, settle them.
- v3's base plates have no FEA yet. By hand, deck 1's section at the
  T-spine pad's front edge is at 7.55× in the design case and 2.99× under the
  held shove, nominal, straight ahead, and over every heading and restraint
  on its near half 3.79× and 1.06× ([deck load](studies/deck-load.md)). The
  stress gathers toward the pad's corners above both, and no reading by
  hand bounds the peak there.
- The T-spine's stem and deck 1 under a held side shove are at 1.68× taken
  apart, and deck 1 alone would be at 1.00×
  ([spine loads](studies/spine-loads.md)). The v3.9 FEA computes every base
  plate against both targets, 3× and 1.0×
  ([ADR-0019](../docs/adr/0019-base-plate-targets-and-shove-restraints.md)),
  as v2's did for v2 ([base FEA](build/fea-base-v2.md)); it is a linear
  model, and only a push test settles it
  ([validation plan](../docs/validation-plan.md)).
- 🔴 **The cross-bar along the pack's rows.** The line of clearance holes
  under the pack's tapped rows crosses the cross-bar's chord where the
  arm's moment turns into the stem's twist, and its three readings by hand,
  2.81 to 5.94× in the design case and 0.88 to 1.87× under the shove,
  straddle both targets, the harshest under both and the best, deck 1
  sharing at its bolts, 3.34× and 1.04×: unsettled, not met
  ([spine loads](studies/spine-loads.md)), and left to the v3.9 base FEA
  by the owner ([ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)). The T-spine is cut clear under
  18 of deck 1's taps, the pack's rows' 16 and the driver's upright's
  feet's 2, and tapped M3 six times for the motors' lead clips: along the
  pack's rows the holes take 12.0 % of its section and 30.0 % of the
  cross-bar's own 120 mm, and across it the most any section loses is
  9.2 %, at X 44 ([build layout](build/build-layout-v3.md)). The v3.9 FEA
  models them. Its repeated strikes crossing a threshold, taken on the bare
  bar, are unsettled too: deck 1's share decides them
  ([threshold crossing](studies/threshold-crossing.md)).
- **A wall behind, one tyre stopped.** A shove against a wall, with a stop
  behind the nearest wheel too tall to climb, lands on the lid's edge and
  the stop: straight back 3202 N on the edge and 2687 N on the stop, taken
  up through the drive tyres into the dropouts; straight ahead 2624 N and
  2109 N, into the front casters. Behind, the base's outline meets a wall
  first at every heading: the skirt and the lid, and deck 1 but over a
  well, where the skirt's L-corner takes it with no deck under its foot,
  the rear guards 1.77 mm or more inside. With the stop at one tyre, a foot
  jammed there, by hand every link to the cross-bar holds the shove at
  1.0×, the tie bracket's upright leg least at 1.36× at 141° with the tabs
  not bearing, and the dropout beside its slot at 1.65×; a stop 112 mm
  tall or more meets each rear guard's front block 13.5 mm before its
  tyre, 2687 N on one guard, past its friction and inside its inserts'
  bearing ([restrained push](studies/restrained-push.md)). How the twist shares
  between the leg and the tabs, the plate's flex and the bolts' seating
  among it, is contact, for the v3.9 base FEA; the reactions on the lid's
  edge, at a rear corner over the well and off it, and with the stop at one
  tyre off centre, are the v3.9 skirt FEA's.
- **The motor's rating.** A tyre carries 366 % of the motor drawing's
  "Maximum Load" with the stop at one tyre straight back, and the stop's
  push across runs along its axle; the drawing names no direction, duty,
  axial or moment rating, nor the axle's material, and with the stop at
  one tyre the axle bends at the dropout at 600 MPa
  ([restrained push](studies/restrained-push.md)). The vendor's to answer.
- The held-down shove puts 0.79× the filed 120 kg on a near caster if the
  base is rigid, up to 1.41× if that caster takes it alone, and 1.81× over
  every heading and restraint, on a base pinned at all four
  ([caster-dropout fixing](studies/caster-dropout-fixing.md)): for the
  seller, with the stem question, and the v3.9 FEA finds how the twist
  splits.
- The skirt's rear corners each stand on two foot bolts behind their wells,
  half their foot, 169 mm over each well, hanging from the keyed lid, and
  v3's split has had no FEA ([skirt loads](studies/skirt-loads.md)): v3.9's
  skirt FEA answers it, and if a run fails, the rear guard grows a rail
  under the foot
  ([ADR-0032](../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)).
- **The rear guards under a skirting board.** They have no design load: the
  tyre runs clear of them, and a foot or a kick on one is bounded by
  nothing ([shell fixing](studies/shell-fixing.md)). A skirting board 112
  to 130 mm tall meets their backs first. Reversing into it with the motors
  driving presses each guard with 61 to 63 N, inside its friction; struck
  moving at the cap, the guards stay inside their friction only over an
  even stop of 21.7 mm or more and inside their inserts' bearing over
  0.85 mm or more, and no stop length is measured
  ([restrained push](studies/restrained-push.md)). The guards stay printed
  and replaceable, the insert test, not yet run, to prove their inserts'
  bearing, and the
  software phase reverses slowly near walls (ADR-0035). A side push on the
  band at mid-span, its ends fixed, yields it at the back block's foot
  before its gap to the end cover closes, first at 907 N as printed; the
  build's figures for the push are lower bounds on the solid part only
  ([shell fixing](studies/shell-fixing.md)). Its top, 2.0 mm under the
  skirt's foot over the well, bears only if that run comes down 2.0 mm,
  and no study bounds a load pressing it down: v3.9's skirt FEA models
  that contact or shows the gap stays open.
- A fall is unproven either way: the least barrier is sideways, about
  14.2 J, not backward ([fall case](studies/fall-case.md)).
- A heat-set insert in a thin PETG wall has a preload ceiling that only a
  coupon test settles ([insert test](studies/insert-test.md)).

**Electrical, for the owner** — branch fusing, the BMS cutoff, a bonded or
floating deck, and who stops regen below 0 °C. The baseline lists them.

## The v3 migration plan

The owner chose two motors at the rear and two casters in front, 2026-10-07
([ADR-0030](../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)),
from the [rear drive](sim/rear-drive.md) study, which moved v2's parts rather
than drawing new ones. A review before the CAD kept the layout, and the
owner's answers to it are
[ADR-0031](../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md):
a software tilt-stop instead of an anti-tip skid, the bevelled cable
protector as the 20 mm obstacle, a 12.9 A peak drive current, and the rear
axle on a T-shaped spine. At the payload step the owner turned the driver
across the robot in front of the column and made that 12.9 A the most a
channel is set to, the setting following the built robot's weighed CG and
the bench-measured torque per amp
([ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)).
v3 draws both. v2 is frozen as v1 was, and v3 is
built from it in the steps below, each closed by the v2 plan's loop with v3
in v2's place. The base-specific work Phase 3 left — the adversarial
review's skirt and base FEA fixes, and the base FEA run — waits for v3,
since it would be done on a base that is changing. Phases 4 to 8 then follow
on v3.

What v3 has to hold, and where v3 stands on each, computed:

- **The nose rule, as a moment.** m g d ≥ 2 × I_peak × Kt × 1.1, with
  I_peak the peak current a drive channel is set to, at most ADR-0031's
  12.9 A, d the CG's lead over the drive axle, Kt the motor's torque per amp
  of driver current, checked at v3's own mass in every pose ADR-0031 names,
  the body turning about the axle. At 12.9 A, the working Kt of 1.27 N·m/A
  and v3's 28.65 kg it needs the CG 128.2 mm ahead of the axle on the level,
  137.5 mm with the casters on the 20 mm protector's top and 137.1 crossing
  it obliquely, neither binding; facing up a 1:12 ramp, 142.1 mm, the
  binding lead. v3's leads by 143.3, 1.2 mm to spare
  ([caster stability](studies/caster-stability.md)). A protector on the
  ramp itself, outside ADR-0031's poses, asks 152.1 mm: a known case, not a
  requirement. The pack's tapped rows add no lead to a real pack: with its
  busbar ends at an **ASSUMED** 5–8 mm, no row ahead of its drawn station,
  X −218, holds it, so the rows move it back, giving lead away, if the
  built CG leads by more than the rule needs
  ([deck 1 packing](studies/deck1-packing.md)). Each channel's peak is set
  from the built robot's weighed CG and the torque per amp the locked-wheel
  bench test measures, lower than 12.9 A if the rule asks
  ([ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)).
  That torque per amp is unmeasured: the motor's drawing gives 1.0 N·m/A,
  and the driver's current convention could put it near 1.8, so each 0.1 A
  is 0.79 to 1.41 mm of lead, and no one setting covers the range, the
  protector crossing at the drawing's figure needing 11.7 A and the rule at
  the upper case holding only to 9.2 A. The assumed masses alone could move
  the built CG about −9.4 / +6.7 mm, root-sum-square, whose low end would
  ask about 12.1 A at the working figure.
- **The acceleration cap.** 2.71 m/s² holds while that lead stays at least
  0.571 of the CG's height, 141.5 mm. v3's is 0.578, 1.8 mm of lead to
  spare, and v3's own cap by the 1.5× rule, computed from v3's figures, is
  2.75 m/s², so the cap stands
  ([caster stability](studies/caster-stability.md)). Its tyres hold to the
  backward tip at any traction of 0.578 or more, so the cap, enforced by the
  controller, and ADR-0031's tilt-stop are what prevent a commanded tip;
  the cap bounds braking while reversing too, an emergency stop included.
  It too is recomputed from the weighed CG.
- **The backward tip at 27° or more**, ADR-0003's comparison target, now
  over the drive axle; v3 tips at 30.0°
  ([build layout](build/build-layout-v3.md)). With the assumed masses each
  taken the way that lowers it, it would tip at 26.54°, so the weighed CG
  settles this too ([caster stability](studies/caster-stability.md)).
- **Every tyre 10 mm inside the outline** in plan, and a true 4 mm from
  deck 1 and the skirt's foot flange at both ends of the dropout slot: v3's
  stand 11.6 mm inside, 4.00 mm from deck 1 and 4.44 from the foot flange at
  the top of the slot ([build layout](build/build-layout-v3.md)).
- **No gap between what turns and a fixed edge within reach closing below
  4 mm** at the drawing's nominal tyre, ADR-0032's gap rule, and a
  published guarding standard checked before the build. The rear guards
  close each well's side, so every gap a finger reaches is reached from
  below: past a guard, and up the strip of the well inboard of the tyre,
  which passes a probe 21.0 mm across from the floor to the foot flange's
  top and stays open as the base's air inlet. The tyre's narrowest are
  4.00 mm, with the axle at the top of the slot; set lower, they widen, up
  to 11.88 mm at deck 1's edges with the axle at the bottom, and they taper
  as the tyre turns into them. Up the strip the motor's inboard end also
  turns past deck 1's inner well edge, a shear point 8.60 mm off at its
  nearest at every setting ([build layout](build/build-layout-v3.md)). The
  nominal 4.00 carries no allowance for cutting, printing or runout, and at
  the drawing's tolerance on the tyre the least gap is about 3.00 mm, so one
  delivered motor is measured before deck 1 is cut. No standard is filed
  yet; its check covers every one of these gaps, and closing the strip is
  the fix if it fails ([validation plan](../docs/validation-plan.md)).
- **The 600 mm passage**: v3 passes 578 mm, set by the bumper band's room
  wrapped to the side, where the front casters' swing alone would set 523
  ([base envelope](studies/base-envelope.md)).
- **The commanded cruise at 0.75 m/s or less** until stops are measured,
  and known thresholds crossed slower than that, at a speed the crossing
  test and the v3.9 FEA set
  ([ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).
  v3's braking runs leave the cap where it is: from it the sim's tyres stop
  the drawn model at 2.84 m/s² in 99 mm, skidding, the best case for
  distance, which ends inside the cliff warning with the casters trailing
  but not turned sideways or leading; ramped down at the controller's
  2.71 m/s² cap it stops at 2.64 m/s² in 107 mm. That is arithmetic on an
  ASSUMED grip and latency that sets no speed
  ([v3 in the sim](sim/v3-in-the-sim.md)).
- **The 20 mm obstacle is the bevelled cable protector**; a square edge from
  a creep stays unproven until the built robot is tested. Crossed at the
  cap, the protector fails the column's foot in fatigue on the assumed
  life, at 0.25 to 0.28× on the best estimate
  ([threshold crossing](studies/threshold-crossing.md)), which is why known
  thresholds are crossed slowly.
- **No rigid wall tips v3 over forward**, at the cap or at the brief's
  0.8 m/s, square or oblique; whether the rear tyres stay down for an
  instant in a hit rests on the stop's length, which the band's travel has
  to give ([caster stability](studies/caster-stability.md)).

"The mass chain" is the v2 plan's, below.

Done: v3.1 to v3.8, and v3.10, run before v3.9 so the drawn robot is in
the sim before its FEAs; if v3.9 resizes the T-spine, the sim's dump is
exported again and its tests re-run.

| step | what changes | studies it moves | its check |
|---|---|---|---|
| v3.1 freeze v2 | `build/v2/` and the inputs it reads are frozen on a snapshot, as v1's were at 1.1: `build-layout-v2.py` reads only the snapshot and writes v2's data to `out/v2/`, and `record-build.py` runs v2 only when named. The sim's v2 model reads the same snapshot, so the six-wheel tests still re-run. `decisions.py` then takes ADR-0031's values | `branch-protection`, through ADR-0031's values | v2's builds print exactly their recordings apart from the paths they write; each snapshot's value hash equals the live file's; the six-wheel tests print what they printed |
| v3.2 v3 at parity | `build-layout-v3.py` and `build/v3/` rebuild v2 from `params.py` into `cad/chassis-layout-v3.FCStd` and `out/v3/`; `paths.py` points the studies and the guards at it, while the sim stays on v2 until v3.10; v3 gets its recording and `build-layout-v3.md` | none | part by part, v3's `print-geometry.json` equals v2's; every solid's difference with its v2 twin has zero volume; every study prints what it printed |
| v3.3 shared definitions | `params.py` gains the drive axle's station, `AXLE_X`, at 0; the support polygon, built from the caster stations and the axle; a front and a rear corner radius in place of `SKIRT_R`; and skirt seams allowed off the tangent points. Every script that reads `CASTER_R`, `CASTER_YR`, `SKIRT_R` or the CG's X, or takes the axle at X 0, moves onto them. v2's frame stays, so every figure stays checkable | every study that reads them | the build and every study print what they printed |
| v3.4 the move | `AXLE_X` goes to −180 on the T-spine: a pad under the base plug, a stem about 200 mm wide and a cross-bar at X −240 to −120 with v2's tabs and tie brackets, 120 mm wide dropouts and a ±5 mm slot. The rear casters go. Deck 1 runs to X −280 with R50 rear corners and wells drawn from the tyre's section, open to the side. The skirt and lid split in eight with L-shaped rear corners, amending ADR-0028, and the rear ToF moves to the new rear face | `spine-loads`, `deck-load`, `mast-foot-fixing`, `caster-dropout-fixing`, `restrained-push`, `fall-case`, `base-envelope`, `caster-stability`, `tof-coverage`, `shell-splitting`, `base-lid`, `skirt-loads`, `skirt-fixing`, `skirt-thermal`, `vent-options`, and the mass chain | no interference; every tyre inside the outline and its 4 mm gaps; every printed part fits the bed; every foot bolt lands on deck; every fastener still reached; the backward tip at 27° or more. Met: the tyres 11.6 mm inside, at 4.00 mm from deck 1 and 4.44 from the foot flange; every printed part on the bed; every foot bolt on deck; every fastener reached; the backward tip above 27°; no two parts meeting but the known overlaps the build names, as `build-layout-v3.md` reports |
| v3.5 the rear strip | a printed PETG guard all round each rear tyre ([ADR-0032](../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)): a solid band from `WHEEL_GAP_MIN` off the tyre out to the skirt wall, its top `REAR_GUARD_LEDGE_GAP` under the skirt's foot, with a pocket round the motor's outboard end cover; its back cut to the fall plane at `FALL_R`, the tyre's radius less `TYRE_FALL_ALLOW`, an ASSUMED 3 mm for the drawing's tolerance, the tyre squashed and its wear; printed at 30 % infill and held by four M3 × 12 countersunk screws a side, down through deck 1 into M3 heat-set inserts. The strip of each well inboard of the tyre, between the motor's inboard end and the guard's blocks, left open from below as the base's air inlet, its gaps stated for the guarding-standard check. Both the motor's ends drawn as what turns, inside the motor's mass: the outboard end cover, `MotorCap_L` and `_R`, from the vendor's drawing and STEP, and the inboard end from the STEP (`params.MOTOR_IN_*`). The tie bolts M6 × 20, the longest that keeps `WHEEL_GAP_MIN` to the plane of the inboard end's face. The foot-bolt placer reading the wells' corner radius, so each rear corner panel stands on two foot bolts, its foot over the well left on the keyed lid, which v3.9's skirt FEA checks. Reserved volumes for a rear cliff pair and for side windows, the side panels' front band kept free of seams | `shell-fixing`, `skirt-thermal`, `vent-options`, `skirt-loads`, `skirt-fixing`, `shell-splitting`, `deck-bonding`, `insert-test`; through the design case `mast-foot-fixing`, `spine-loads`, `yoke-fork`, `tilt-yoke` and `column-stiffness`; and the mass chain, `deck-load` counting what hangs from deck 1 and `fall-case` the guards' fall plane | no interference; every fastener reached; each guard `WHEEL_GAP_MIN` or more off its tyre and both the motor's ends at both ends of the slot, inside the plane the floor takes in a backward fall at every slot setting, and sliding out sideways with the wheel on; no gap a finger reaches, all of them from below, past the guard or up the strip, under `WHEEL_GAP_MIN` at the nominal tyre. Met: each guard 4.00 mm or more off the tyre and the cover at every setting and 22.00 or more off the inboard end; every gap a finger reaches from below, past the guard or up the strip inboard of the tyre, which passes a 21.0 mm probe from the floor: the tyre's narrowest 4.00 with the axle at the top of the slot and widest 11.88 at deck 1's edges with it at the bottom, and deck 1's inner edge a shear point 8.60 off the motor's inboard end at its nearest at every setting; each tie bolt's tip 6.60 short of the plane of the inboard end's face and 9.82 off the end itself; 2.00 at most below the skirt's foot; 0.20 mm inside the fall plane at least; sliding out 105.2 mm sideways, the skirt off and the wheel on, meeting nothing; the least gap 3.00 at the drawing's tolerance, printed, not held; each rear corner panel on 2 foot bolts, 22 in all; every printed part on the bed; every fastener reached; the rooms for the rear cliff pair and the side windows fouling nothing; no two parts meeting but the five known overlaps the build names, as [build-layout-v3.md](build/build-layout-v3.md) reports. The wells' inlet 74 cm² with the axle at the top of the slot, which governs, up to 101 at the bottom, and the open top's 34.5 K by the stack alone inside the sealed band, 21 to 25 K with the walls in parallel ([skirt thermal](studies/skirt-thermal.md)); the guards' loads computed, with fixed ends the band yielding at the back block's foot before its gap closes, first at 907 N as printed, the skirt foot's contact on a guard's top left to v3.9's skirt FEA ([shell fixing](studies/shell-fixing.md)) |
| v3.6 the payload | the driver turned across the robot in front of the column ([ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)) at X 67 to 98, Y ±75, between the base plug's flange and the mini PC and the power block, each channel's end facing its own motor, the right channel's at Y −75, on a new 6061 upright: a web `DRV_PLUG_GAP` in front of the base plug's flange, running `DRV_WEB_EXT` past each of the driver's ends and holed `DRV_WEB_TOOL_D` on the base plug's upper front cross bolts' axes, and a foot `DRV_FOOT_T` thick back from each end beside it, each on one M4 × 16; deck 2 closing over it, 3.70 mm above the driver's terminals, so the plugs on its top, J3, J4 and J5, ASSUMED right-angle plugs, their wires led back over the upright into the column's cables' room, go in before deck 2, and to take the driver out the mini PC's stack comes out and the driver slides forward off its upright. Each motor's lead routed, `params.motor_lead_route()`, inboard from the shaft and climbing to a lane just under the spine, on three P-clips a side on M3 taps in the spine, ASSUMED and not drawn, forward past a loop room for its slack and up through a 26 mm hole in deck 1 beside the driver's end, its room reserved round it with the jacket's corners bent at `LEAD_BEND_R`, an ASSUMED 30 mm; rooms reserved for the driver's supply at its left end and its brake resistor's wires at its right, both ASSUMED, and for the column's cables round the driver's ends and over its top plugs; a `leads` step in `fixings.ASSEMBLY` after the driver. The pack kept at X −218, deck 1 tapped for its posts in 8 rows a side, 10 mm apart, for its stations from X −248 to −208, its bars at 55 and 85 mm each taking half of it; the T-spine cut clear under 18 of deck 1's taps. Each channel's peak current set from the weighed CG and the bench-measured torque per amp, at most 12.9 A (`decisions.PEAK_FROM_WEIGHED_CG`) | `deck1-packing`, `hold-downs`, `battery-packing`, `power-block`, `branch-protection`, `pack-architecture`, `drive-check`, `deck-bonding`, `base-lid`, `caster-stability`, `motor-leads` (new), and the mass chain | the nose rule in every named pose; the cap's lead; every item held, every caster boss whole. Met, computed, with the figures held in the nose-rule, cap and backward-tip bullets above: the nose rule in every named pose and the cap's lead at the working torque per amp, the 1:12 ramp binding, though no one peak setting covers the torque per amp's range until the bench test, a protector on the ramp, outside the named poses, asks more lead than v3 has, and the backward tip falls under its target with the assumed masses each taken the way that lowers it; with the busbar ends ASSUMED, no row ahead of the drawn station holding the pack, its main post at its rear end ([deck 1 packing](studies/deck1-packing.md)); every item on deck 1 held ([hold-downs](studies/hold-downs.md)); both leads reaching if the vendor's 600 mm runs from the shaft's end, and both short from the motor's inboard face ([motor leads](studies/motor-leads.md)); the cap holding the square step even at the motor drawing's torque per amp, only just (`drive-check`); deck 2 clearing the driver's top plugs, taken as right-angle plugs; each lead's room fouling nothing and every leg of the jacket holding its bends; the pack meeting nothing at any of its stations; the base plug's front cross bolts reached only with the driver off; the driver sliding forward and lifting out, meeting nothing; both casters' bosses whole on deck 1; no two parts meeting but the known overlaps ([build layout](build/build-layout-v3.md)). No peak setting is chosen before the weighing and the bench test, and no air path round the driver is checked |
| v3.7 sensors | the bumper band's room wrapped 90° round each front corner to the side in one piece, on slides along X in rooms inside the skirt's front corners, each end running on along the side as a straight tail, `params.BAND_TAIL`, in a fixed guide on the side panel, `params.BAND_GUIDE_L`, ASSUMED ([ADR-0034](../docs/adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)): its front strip from Z 60, its corners and tails above deck 1 from Z 136, all to Z 150, and `Res_BandSpace` built exactly as the band's wall and tails swept through its stroke. Each front cliff body hung from a pivot 6 mm under deck 1 at X 290, Y ±89 and turned 15° forward (`params.CLIFF_AIM_SET`), under a printed PETG block with its aim built in, held up into deck 1's thread by two M4 × 16 on 12 × 1 washers through 6061 sleeves, ADR-0015's clamped class, and re-aimed by reprinting within `params.CLIFF_AIM`; deck 1 tapped four times for the blocks and holed 8 mm behind each for its cable, ASSUMED, on the preview drawing's `PENDING_TAP` and `PENDING` layers until a sensor is chosen; a `cliff` step in `fixings.ASSEMBLY` after the casters. The band's bottom edge notched in front of each front cliff sensor, `params.band_notch_z()`, sized at 20° for a cone of `params.CLIFF_CONE_MAX` either side of the axis from anywhere on the sensor's face. The robot's frames and footprint for ROS, relative to the floor under the drive axle's middle and read off the solids, written to `out/v3/robot-frames.json` (`paths.ROBOT_FRAMES`): the footprint at rest, the plan of every part and the band's rooms, and for a navigation stack `params.nav_footprint()`, a coarse polygon outside it; each frame's status a word the file's own note defines | `base-envelope`, `tof-coverage`, `hold-downs`, `bumper-wrap` (new), `cliff-view` (new), `robot-frames` (new), and the mass chain | each sensor still sees its band; the passage at 600 mm or less. Met, computed: the passage 578 mm, set by the band, inside 600, the turning circle with it 1068 mm ([bumper wrap](studies/bumper-wrap.md)); each ToF sensor still sees its band, floor to Z 296, from 357 mm out, the band's room at rest and pushed in included, its tightest margin 9.9° ([ToF coverage](studies/tof-coverage.md)); each front cliff sensor's cone, 15° either side of its axis from anywhere on its face at every aim from 15 to 20°, meeting no part, the notched band and the casters' sweep included ([cliff view](studies/cliff-view.md)); each turned body under deck 1 and inside its edge at every aim, 5.46 mm off the casters' sweep in plan; each block at least 4.0 mm over its body, meeting nothing but the body, its sleeves, its screws and deck 1, and held by its screws, the bodies' screws to their blocks waiting on the sensor; every band room fouling nothing but the placeholder bumper; every fastener reached; every frame read off its solid and held to `params.py`, and the navigation footprint round the plan ([build layout](build/build-layout-v3.md)). The warning at 15°, 148.2 mm ahead of the front contact patches with the casters trailing and 68.2 with them leading, is arithmetic, and the 0.75 m/s cruise cap stands until stops are measured; the end guides are what let the band sense, a push square to its face driving it back out to 68.2–78.7° round each corner while its face does not rub, and only to 41.6–52.1° if it does, at an ASSUMED friction; and the rear cliff room would not hold this block |
| v3.8 the load cases | the design case on v3's support; the held shove swept over every heading, each caster's trail and every restraint that reaches it, a base pinned at its casters for a backward shove among them, and one table of every link from the column to the floor; a wall behind the robot at every rear heading and slot setting: what meets it first, the pushes it slides out at, and the reactions with a stop at the tyres, shared or at one tyre, carried through the motor's axle, the dropouts and the tie brackets to the cross-bar, `params.BRK_ARM` the tyre's lever on them and `vendor_specs.MOTOR_MAX_LOAD_KG_PAIR` the motor drawing's maximum load; the falls over every edge of the support; the forward rigid-wall stop on v3's front support, `params.WALL_STOP_MM`, `wall_stop_accel()` and `wall_stop_need()`, with bounds on whether any wall tips the robot over; a threshold-crossing case over the bevelled protector at 0.75 m/s both ways, with a fatigue check at the column's cable window and its cross-bolt holes, and the strikes on the dropouts and the casters; the acceleration cap from v3's own figures. The owner's answers to its gate drawn ([ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)): the column's cable window a round hole, `params.COL_WIN_R`; each tie bracket a 40 × 40 × 6 angle, `params.TIE_T`, and so the tie bolts keep their grip and their tips, its upright leg spot-faced under each bolt's head to `params.TIE_SEAT_T`; each rear guard trimmed `params.REAR_GUARD_OUTLINE_IN` inside the outline at its back and round the rear corner; and `decisions.SLOW_KNOWN_THRESHOLDS`, `REVERSE_SLOWLY_NEAR_WALLS` and `REAR_GUARDS_REPLACEABLE` for the software and bumper phases | `restrained-push`, `fall-case`, `deck-load`, `mast-foot-fixing`, `spine-loads`, `caster-stability`, `caster-dropout-fixing`, `shell-fixing`, `threshold-crossing` (new), and the mass chain | the plug and the base plates at 3× and 1.0×; whether the forward tip still rests on the bumper. Met but for one line, computed, by hand: the plug at 3.6× and 1.12×, its weakest link the tube at its round hole ([mast-foot fixing](studies/mast-foot-fixing.md)); every base plate at both, as a floor, the least deck 1 at the pad's edge on its near half, 3.79× and 1.06× ([deck load](studies/deck-load.md)), but one, not met: the cross-bar along the pack's rows, its three readings by hand 2.81 to 5.94× in the design case and 0.88 to 1.87× under the shove, the harshest under both targets and the best, deck 1 sharing at its bolts, 3.34× and 1.04×, left by the owner to the v3.9 base FEA ([spine loads](studies/spine-loads.md)); at a wall behind, the base's outline meeting it first and each rear guard 1.77 mm or more inside it at every heading and slot setting, and with the stop at one tyre every link to the cross-bar at 1.0×, the tie bracket's leg least at 1.36× at 141° and the dropout beside its slot at 1.65×, the motor at 366 % of its drawing's maximum load and its axle bending at the dropout at 600 MPa, for the vendor, and a stop 112 mm tall or more meeting each rear guard's front block before its tyre ([restrained push](studies/restrained-push.md)); the forward tip resting on no bumper: no rigid wall, square or oblique, puts the robot over forward at the cap, and only whether the rear tyres stay down for an instant rests on the stop's length, 33.5 mm even at the cap, which the band's 30 mm of travel falls 3.5 mm short of ([caster stability](studies/caster-stability.md)); the acceleration cap standing at 2.71 m/s², v3's own figure 2.75 ([caster stability](studies/caster-stability.md)); the least barrier to a fall sideways, about 14.2 J ([fall case](studies/fall-case.md)). The threshold crossing fails the column's foot in fatigue at the cap by hand, 0.25 to 0.28× of the assumed life on the best estimate, and no change to the column a build can make meets it, so known thresholds are crossed slowly, [ADR-0035](../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)'s answer; the dropouts hold the strikes, the cross-bar least at 2.21× ([threshold crossing](studies/threshold-crossing.md)); no two parts meeting but the five known overlaps, and every fastener reached ([build layout](build/build-layout-v3.md)) |
| v3.9 the FEAs | `fea-base-v3.py` and `fea-skirt-v3.py`, v2's two FEAs copied to read v3's modules and the live files, while v2's stay frozen; each run by name, each wheel held at a point, with Phase 3's open review findings carried into them; the rear corners' runs over the wells on the keyed lid, and if one fails, a rail under the foot on the rear guard ([ADR-0032](../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)); the T-spine's final size, with its holes under deck 1's 18 taps and its 6 clip taps modelled. What v3.8 hands it: the stress concentrations at the column's round hole and its cross-bolt holes, for the threshold crossing's fatigue check; the tie bracket's leg and the tabs with contact, and the dropout beside its slot, under the stop at one tyre at a wall behind; the cross-bar along the pack's rows, and its repeated strikes with deck 1's share; deck 1 at the pad's corners; and a wall's reaction on the lid's edge, off centre with the stop at one tyre and at a rear corner, down the skirt's L-corner where it stands over a well. What v3.10 hands it, with the mast's studies: the overhang test's steady wedge pushes on the column, the tilt fork's plate and bolt heads, the head and the LiDAR's mount ([ADR-0036](../docs/adr/0036-stop-the-drive-when-it-pushes-without-moving.md)) | the base and skirt FEAs, `skirt-fixing`, and through the stress at the column's holes `threshold-crossing` | every base plate and panel at its targets ([ADR-0019](../docs/adr/0019-base-plate-targets-and-shove-restraints.md), [ADR-0020](../docs/adr/0020-structural-lid-and-skirt-load.md)), the cross-bar along the pack's rows among them, and the column's real stress at its holes for the fatigue check |
| v3.10 the sim on v3 | the sim gains v3's model beside v2's: `export-sim-model.py` and `sim_model.py` take the layout, v3's dump goes to `out/v3/sim/`, and the tests run on the drawn layout, while v2's six-wheel tests keep running on v2's snapshot unchanged; `rear-drive.py`'s layout B gives way to v3; an overhang test sets what the tilt-stop must do | every test in `sim/`, run on v3 and, unchanged, on v2; from v3's runs, `threshold-crossing` and `caster-stability`, and through `params.SIM_STOP_A`, `cliff-view` and the build's cliff arithmetic | v3's tip, crossing and braking figures within a few per cent of layout B's, or the difference named. Met, computed, in MuJoCo on ASSUMED contact and grip: the drawn v3 tips backward over its drive axle on the tilt table at 30.03° and forward at 40.40°, a steady push at the head tips it backward at 33.5 N and a 0.10 s shove at 196.3 N, and its tyres stop it from 0.8 m/s at 2.85 m/s² in 112 mm, skidding, each within a few per cent of B's; it crosses the 20 mm step and the bevelled cable protector both ways at 0.20, 0.75 and 0.80 m/s, at the motors' peak and held to the pack's 2C torque, 10.55 N·m, as B did at the speeds B ran, the cruise cap's runs new, and every torque within a few per cent of B's but the slow square step's in reverse, which is within the sim's own spread for an impact. Named: the push at the head forward and to the side above B's, v3's front casters standing further ahead of its CG; the 24 N a 5 mm bump leaves on the lighter drive tyre, a few newtons over B's on a rigid four-point support whose shares the assumed stiffness sets; and the turn's centre wandering a few millimetres more ([v3 in the sim](sim/v3-in-the-sim.md)). The overhang test, every edge, both speeds and the edge's grip searched: at the cruise cap a braking tilt-stop must act by 20.1° of base pitch, 0.34 s after first contact, from a 0.20 edge grip up, and by 12.3° over every grip, its limit still falling at a frictionless edge, 32.0° at the ASSUMED 0.5; a release by 14.0° and 10.5° on the same terms, resting on the floor's drag; a saved robot rests leaning on the edge with little in hand, and backing it out at 0.10 m/s stands it up; and under an edge up to 450 mm high, at 1100 mm or turned at 1300 mm, the robot wedges short of the braking trigger with the drive pushing on, where the tilt-stop never acts, so the software also stops the drive when it pushes without moving ([ADR-0036](../docs/adr/0036-stop-the-drive-when-it-pushes-without-moving.md), [overhang](sim/overhang.md)). Nothing in the braking runs moves the cruise cap ([ADR-0030](../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)) |

**How the work runs.** The steps run in order, but the packages inside a
step run in parallel, one subagent each, in lanes that own their files: the
drive and the assembly; the base, the shell and the sensors; the structure
and its loads; stability and packing; the sim; the documents; the guards and
the freeze. A package owns its files and reports the parameters it changed
and the checks it ran. Once the tree is committed, each works in a git
worktree outside the workspace and hands back a patch; while the tree holds
uncommitted work, which a worktree would not carry, packages share it and
never edit the same file. The integrator applies the patches in a fixed
order, runs every FreeCAD build, one at a time, and owns `params.py`'s
copied outputs and every recording. A review packet follows v3.2 and every
step from v3.4 on. Nothing is committed without the owner.

## The v2 migration plan

Phases 1 to 3 were done on v2. Phase 3's base-specific remainder and Phases
4 to 8 continue on v3 once the v3 migration above stands.

v2 is `cad/chassis-layout-v2.FCStd`, built by `build/build-layout-v2.py`
from one module per part family in `build/v2/`
([ADR-0016](../docs/adr/0016-v2-build-and-fabrication.md)). v1 is frozen: it
builds from a copy of its inputs in [build/v1/](build/v1/README.md) and is
never edited in place.
Each phase opens with a short plan and the owner's answers for its gate, and
closes with the documents synced, an adversarial review and a review packet in
`output/review/`. Nothing is committed without the owner.

Every step is one change, then this loop, before the next step starts:

1. rebuild v2 with freecadcmd, never while another FreeCAD build is running;
2. run the studies the step moves, the five guards and the recorder test;
3. run every study, and count the active documents' local links, zero broken;
4. update the copies `params.py` holds until no script prints `UPDATE IT`,
   and grep the studies for every old figure, and every typed copy of a
   parameter, that the step moved;
5. record, only once the documents match: `check-figure-drift.py --record`,
   and `record-build.py --record` naming the build scripts that changed; a
   run with no names takes every build but v1's and the base FEA, which run
   only when named;
6. delete this session's `__pycache__` and dated `.FCBak` files; reopen the
   `.FCStd` in the GUI without saving.

v1 was rebuilt and recorded when it was frozen, to prove the freeze, and is
rebuilt once more, in the final audit, to compare rather than to record.

"The mass chain" below is every study that reads the robot's mass or CG:
`print-plan`, `deck-load`, `caster-stability`, `base-envelope`, `fall-case`,
`restrained-push`, `caster-dropout-fixing`, `battery-packing`,
`deck1-packing`, `pack-architecture`, `base-lid`, `fastener-scheme`,
`mass-audit`, `drive-check`, `regen`, `spine-loads`, `mast-foot-fixing`,
`shell-fixing`, `bumper-wrap`, `cliff-view` and `threshold-crossing`. The
check column is what a step has to show on top of the loop.

### Phase 1 — open v2, and deck 1 becomes the sheet

Done: 1.1 to 1.6.

v2 reaches parity before the typed copies come out, because a study that
reads a new parameter changes `params.py`, and the model the studies read has
to be rebuilt from it — which the frozen v1 cannot be.

| step | what changes | studies it moves | its check |
|---|---|---|---|
| 1.1 freeze v1 | `build/v1/` holds `params_v1.py`, `part_mass_v1.py` and `spine_loads_v1.py`, copies of the files as they stood, the last reading `params_v1`. `build-layout.py` and `build-spine.py` read only them and write v1's data to `out/v1/`; `record-build.py` hashes the snapshots as their inputs and runs v1 only when named. The flat patterns are renamed `spine-v1.dxf` and `dropout-v1.dxf`, the owner's choice at this step | none | both v1 builds print exactly their recordings apart from the paths they write, and each snapshot's value hash equals the live file's |
| 1.2 v2 at parity | `build-layout-v2.py` and `build/v2/` rebuild v1's parts from `params.py`. v2 writes the data the studies read to `out/v2/`, and `paths.py` points the studies at it. v2's inputs for `record-build.py` are `params.py`, `part_mass.py`, the assembly and every module; it gets a recording and `build-layout-v2.md`; `audit-lid-band.py` and every current-model link move to it | none | part by part, v2's `print-geometry.json` equals v1's to the last digit it keeps; every solid's difference with its v1 twin has zero volume; each object's colour and visibility in the GUI document match; every study prints what it printed |
| 1.3 typed copies out | every study reads the parameters it retypes: the deck's mass, through `part_mass.mass_of`, and `DECK_Z + DECK_T` (`deck-load`, `fall-case`, `print-plan`, `restrained-push`); the column's foot and top, the head's height and extent, and the base's corner (`restrained-push`, `deck-load`, `fall-case`); the foot's seat height, the spine's height and its yield push (`mast-foot-fixing`, from `restrained-push`); the driver's headroom (`base-lid`); the bed (`shell-splitting`); the motor's rated torques (`power-block`); the head's wall, which moves into `params.py` (`shell-fixing`, `fastener-scheme`); and the head's and the fork's part lists (`shell-fixing`, `tilt-stops`, `tilt-yoke`), which v2 now writes into `print-geometry.json` as each module's `families`. `SHOVE_LEVER_M` is derived. The review found more, now read too: the bolt hardware from `ISO_METRIC` (`mast-foot-fixing`, `fastener-scheme`, `skirt-fixing`, `spine-loads`, `caster-dropout-fixing`), the spine's half-span (`deck-load`), the foot and the pedestal from the model (`deck1-packing`), the motor's ratings (`drive-check`, `power-block`, `regen`) and the wheel well (`power-block`). No geometry moves | each study named | every study prints what it printed, except the stale figures this corrects — `restrained-push` took an 840 mm column, 822 since ADR-0008 — each named in the packet |
| 1.4 deck 1 is the sheet | `DECK_T` becomes the sheet, and the envelope and its scaling leave `params.py` and `part_mass.py`. Everything standing on the deck comes down with its top, the skirt's wall grows to meet it, and `Deck1` is weighed as metal; the control shelf, a reserved box with no support drawn, keeps its height over the PC until 3.7 mounts it | the deck and skirt readers (`battery-packing`, `power-block`, `deck-load`, `mast-foot-fixing`, `caster-dropout-fixing`, `base-lid`, `shell-splitting`, `skirt-fixing`, `skirt-loads`, `skirt-thermal`, `vent-options`), `spine-loads`, and the mass chain | no interference; `Deck1` weighs in every study what it did before; no typed deck-top or wall height left |
| 1.5 reservations | ISO metric sizes (`params.ISO_METRIC`: clearance, tap, nut, washer, head, stress area) and each joint's bolt size go into `params.py`, and the existing hole figures derive from them. The bumper band's room is reserved as `params.BAND_*` and `SLIDE_*` and drawn as `Res_` volumes: where the band moves between full stroke and rest, and its slides either under deck 1 between the cliff pair or inside the skirt at each front corner. A reservation, not the band's design: on v3 it wraps to the side, its slides in the corners (ADR-0034, step v3.7) | none | the room clears the casters' sweep, the cliff pair and the ToF windows and fouls no part but the placeholder bumper it replaces; built to it, the band would set the turning circle at 739 mm against the casters' 731, and the passage width holds while it wraps under 58.7° |
| 1.6 deck 1's features | the holes whose axis another part fixes: the four caster stems (M12 clearance, from `CASTER_F/R/Y`, pending the seller), the mast foot's four through-bolts and the four spine bolts (M6), each out of the band's slide room. Hold-down and cable holes wait for the parts that need them (3.7, 6.2). A preview `deck1-v2.dxf` in R2000, written by `build/v2/dxf.py` because FreeCAD's exporter writes R14, not to be cut | `print-plan`, `mass-audit`, `caster-dropout-fixing`, `fastener-scheme`, and the mass chain | every hole at 1.5 × d or more from the edge; each bolt's path names the parts not yet drilled for it - the spine and the tie brackets, which Phase 2 drills, and, for the front caster stems, the mini PC's and the power block's reserved boxes; the DXF read back as one closed loop enclosing the face's area, with every hole at the model's centre on its layer, the caster stems' on `PENDING` |

### Phase 2 — the load path from the mast to the deck

The owner's gate, 2026-09-25, which
[ADR-0018](../docs/adr/0018-free-standing-design-case-and-held-shove.md)
keeps: the base plug's weakest link holds the design case at 3× and the
restrained shove without yield, 1.0×, from any heading
(`decisions.MAST_PLUG_MIN_DESIGN`, `MAST_PLUG_MIN_SHOVE`), and the base
structure gets a linear FEA in this phase. The spine's holes come before the
bolts, so the bolts can be drawn through them. The FEA took deck 1 to 6 mm
and retired the spine's fore-aft strip
([ADR-0017](../docs/adr/0017-wall-bounded-design-case-and-6-mm-deck.md), whose
wall-bounded design case ADR-0018 withdrew). On 2026-09-26 the owner gave the
base plates the plug's pair of targets, and kept the shove on the restraints
that really reach it
([ADR-0019](../docs/adr/0019-base-plate-targets-and-shove-restraints.md)).

Done: 2.1 to 2.6.

| step | what changes | studies it moves | its check |
|---|---|---|---|
| 2.1 the column down to deck 1 | the column stands on a machined 6061 base plug: a 120 mm square flange on deck 1 that the four mast bolts clamp, and a solid spigot up inside the tube, joined to it by sixteen M6 cross bolts, two per face on two staggered levels. The cables come down the tube's bore and leave by a window in its front face, toward the electronics, just below deck 2 and above the spigot, where they have room to bend. The printed foot becomes a shroud on the flange whose top plate carries deck 2; its flange, bosses, cap and sleeves go. The column is weighed as the tube it is, since both its plugs are drawn | `mast-foot-fixing`, rewritten for the metal joint; `column-stiffness`, `restrained-push`, `deck-load`, `fall-case`, `spine-loads`, `fastener-scheme`, `deck1-packing`, `base-lid`, `insert-test`, `skirt-fixing`, and the mass chain | every link at 3× in the design case from any heading, and the shove beside it, printed by `mast-foot-fixing`: the cross bolts' bearing in the tube wall, the tube's net section at their holes and at the cable window, the spigot, the flange and the mast bolts; the column's stiffness from its free length above the upper bolts; no typed copy of the column's foot or of deck 2's height left |
| 2.2 the spine and the dropouts in full | `build/v2/drive.py` draws the spine's tab slots and its mast and deck bolt holes, the dropouts' tabs and tie bolt holes, and the tie brackets' holes; the assembly writes `spine-v2.dxf` and `dropout-v2.dxf` in R2000 through `build/v2/dxf.py`, previews like deck 1's until Phase 7 | `spine-loads`, if a hole moves | read back: one closed outline each, every hole at its model centre and size on its layer, holes smaller than the plate on their own layer; v1's DXFs unchanged |
| 2.3 through-bolts and nuts | the four mast bolts, and the four deck bolts beside them under the spine, drawn with their washers and nuts, each length from its grip, and a socket's reach from below every nut. The tie bolts' nuts sit between the dropout and the motor's inboard end, where no socket reaches along the axis: an open spanner turns them from the side (3.10) | `mast-foot-fixing`, `fastener-scheme` | no interference; full preload; every socket clear of every part |
| 2.4 FEA of the base structure | `build/fea-base-v2.py`: a linear CalculiX model, meshed by gmsh, of deck 1, the spine, the dropouts, the tie brackets and the plug's flange, bonded at the washers, supported where the robot touches the floor - each caster at its contact, one trail out from its pivot, each wheel where its tyre meets the floor. Three sets of cases: every support down, for where the moment goes; the design case at the point of tipping, its weight on the contacts it tips about, in five states; and the restrained shove on a base held down at its wheels, the casters only pushing, over every heading. Each part's far field at 1.5 and 3 plate thicknesses from every tie. A wheel on a floor carries no moment, so every fore-aft couple reaches the floor through deck 1 and its casters, and the spine is not on that path. `record-build.py` runs it only when named, hashed on the modules it meshes | `spine-loads`, `restrained-push`, `deck-load` | the solver reproduces a hand beam node by node; each tip state carries its whole weight on its tip contacts; a mesh check with the far fields held within a few per cent; statics across deck 1's section at the spine's edge beside the FEA's far field |
| 2.5 the load cases | a wall against the base does not stop the tip: the robot slides out, the lid's edge down the wall and the contact nearest it along the floor, unless a stop too tall for a caster's wheel to climb holds that contact. `restrained-push` computes that push for each contact and a cable protector, the stop that reaches the shove, and the reactions on the lid's edge and the stop. So the design case stays the free-standing tip ×2 for `params.MAST_DESIGN_NM`, and the shove is held without yield (ADR-0018). `deck-load` carries both to deck 1's section at the spine's edge, `caster-dropout-fixing` to the stem bolts, and the spine's fore-aft strip, which had no load path, retires with its options | every study reading `MAST_DESIGN_NM` or `SHOVE_N` | no study copies a stale design case; the plug at 3× and 1.0× |
| 2.6 deck 1 is 6 mm | `DECK_T` 6. Everything on deck 1 rises 3 mm under a lid that stays at Z 250, and the bolts through it grow; the robot is heavier, which raises the design case again | the whole mass and height chain, and every design-case study | no interference; the driver still under the lid; deck 1's far field in the FEA and its section by statics, in both cases |

The FEA closed the spine's fore-aft question and moved it to deck 1, which
at 6 mm alone was the one plate short of the base plates' 3× and 1.0×. The
owner kept 6 mm and chose local doublers, step 3.2, which take deck 1 to
3.38× and 1.21× ([base FEA](build/fea-base-v2.md)).

On v3, statics puts deck 1's section at the T-spine pad's front edge at
7.55× and 2.99×, and over every heading on its near half at 3.79× and
1.06× ([deck load](studies/deck-load.md)), and the v3.9 FEA replaces v2's.

On v3 the plug meets both targets, 3.6× and 1.12× at the tube's cable window
([mast-foot fixing](studies/mast-foot-fixing.md)). All of it is computed,
not tested; the push test is in the
[validation plan](../docs/validation-plan.md).

### Phase 3 — fixings everywhere

The owner's gate, 2026-09-26
([ADR-0020](../docs/adr/0020-structural-lid-and-skirt-load.md)): the lid is
structural, clamped to every skirt panel's top edge through its seat, which
answers the runs over the wheel wells; a skirt panel holds the restrained
shove on a 100 mm hand, anywhere on it, without yield
(`decisions.SKIRT_PUSH_WIDTH_MM`, `SKIRT_PANEL_MIN`); and the lid stays
proud. At step 3.3 the skirt FEA found the 3 mm wall short of that, and the
owner took it to 4 mm, 2026-09-27
([ADR-0021](../docs/adr/0021-four-mm-skirt-wall.md)). At step 3.4's gate the
owner moved the rear casters in, so that a wall a trailing wheel holds the
base off meets the lid before the head, 2026-09-27
([ADR-0022](../docs/adr/0022-rear-casters-in-so-a-wall-meets-the-lid.md)).
Butted, the lid's plates could not carry the wall's reaction, and the owner
joined them with hidden printed keys, 2026-09-28
([ADR-0023](../docs/adr/0023-hidden-keys-join-the-lid-seams.md)). The owner
chose to print every part on their own Bambu Lab P2S, a 256 mm cube, and to
cut the base shell into eight panels and eight plates to fit it, 2026-10-01
([ADR-0028](../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)).

| step | what changes | studies it moves | its check |
|---|---|---|---|
| 3.1 the fixing library | `build/v2/fixings.py`: bolt, nut, washer, sleeve, heat-set insert, rivnut and captive-nut pocket solids, with their holes, bosses and pockets, from the ISO sizes in `params.py`. Each joint is a record — its parts head first, its fastener and class (ADR-0015), where each one stands, the tools that turn it and the assembly step it is made at — which the build holds to the solids and writes into `print-geometry.json` with the assembly order: 9 joints, 58 fasteners. Each motor's axle is drawn as the vendor's STEP has it, with a 6061 spacer from its collar to the dropout, the motor's own washer and nut inboard, and each tie bracket's leg notched round that nut; that the collar may take the clamp is ASSUMED and open for the vendor | none | the library's test joints build and line up; every record's shank clears the parts it names, its ring meets each of them and nothing else, and every head and nut has room, the caster stems' nuts' too since 3.7 lifted the mini PC and the power block over them |
| 3.2 deck 1's doublers | the spine's four ears: 6 mm 6061 under deck 1, cut in one piece with the spine, out past the wells' inner ends and across to the wells' edge, where the FEA found deck 1 yielding outboard of the spine's edge — the owner's local doublers under the deck at the spine's corners, beside the spine below it rather than pads above, which would have stopped short of the mini PC and the power block; the owner confirmed them, 2026-09-27. Each is bolted up into deck 1 by three ISO 10642 countersunk M6, flush under those boxes, and deck 1's wells carry a radius at each inner corner. The FEA models the joints both ways, bonded and slipped, since the bonded plates ask each M6 for far more than its friction, and checks the stop's reaction at a wall into deck 1 round the rear casters' bosses, 2192 N (`restrained-push`). The deck bolts are no longer near an edge; the ear bolts' prying, 10 mm in from each ear's end, needs contact, which the FEA does not model, and with the friction states between the two joint models the owner put it to the push test, 2026-09-27 ([validation plan](../docs/validation-plan.md)) | `deck-load`, `restrained-push`, `mast-foot-fixing`, `fastener-scheme`, and the mass chain; the base FEA, run by name | every base plate's far field at 3× or more in the design case and 1.0× or more under the held-down shove and the stop, at 1.5 plate thicknesses, in both joint models: deck 1 at 3.38×, 1.21× and 3.19×, the tie brackets nearest at 1.09×; the slipped model within its bolts' friction; no interference with the spine, the tie brackets or the casters' bosses; every nut still reachable |
| 3.3 the skirt | the wall to 4 mm, with its foot flange and seat narrowed by the wall's added millimetre so their inner edges stay where they were (ADR-0021). Each panel is bolted to deck 1 through its foot flange: a 10 mm M4 class 8.8 screw through a 6061 sleeve, ADR-0015's clamped class, on a 12 × 1 washer, into a thread tapped through the deck. `base_shell.foot_bolts()` places 19 of them on the flange's centreline wherever deck 1 is under it, 8 mm clear of every edge and hole in the deck, 30 mm from each caster's stem, out of the bumper's slide room and clear of the seam strips, at 75 mm pitch at most. The seams stay as drawn, lapped with nothing fastening them. The runs over the wheel wells, and the front face's middle over the slide room, hang from the lid. The [skirt FEA](build/fea-skirt-v2.md) holds the whole ring under the shove on a 100 mm hand, every 50 mm round it, low and high, with the lid bolted to the seat (3.4) and the foot both on its bolts and bearing; `skirt-fixing` sizes the bolt to its worst pull, with prying. Each foot bolt's head stands under the seat, and an L-key reaches it there (3.10) | `skirt-fixing`, `skirt-loads`, `shell-splitting`, `skirt-thermal`, `vent-options`, `fastener-scheme`, `base-lid`, and the mass chain; the skirt FEA, run by name | every foot bolt lands on deck; the wall's far field at 1.51× at worst on the keyed lid (ADR-0029), across the layers on the front face's middle, with the hand low and the foot on its bolts; the seams leaning on their noses at 215 N at most; the worst bolt pulling 825 N, under the wall, held at 3.1× with prying; the fan's outlet stays open, with no bolt over the wells |
| 3.4 the lid | **The lid, drawn.** Each plate is clamped to its panel's seat by M4 bolts, 28 in all, each through a 6061 sleeve in the plate and the seat, ADR-0015's clamped class, on a 12 × 1 washer, to a nut on the same washer slid in from inboard into a printed block under the seat; the washer, wider than the sleeve's pocket, is what the seat bears on when the lid is pulled up. `base_shell.lid_bolts()` spaces them along the seat's centreline, at 100 mm at most, clear of the seam strips, of the LiDAR's adapter and of every foot bolt's washer below. Two hidden printed dovetail keys join a corner plate to each face plate beside it (ADR-0023), 16 in all: the tabs on the four corner plates, the pockets in the four face plates under a 0.8 mm skin, so the face plates go on last and come off first. The [skirt FEA](build/fea-skirt-v2.md) holds the plates bolted to the seat under the hands, and keyed under a wall's 2703 N on the lid's rear edge (`restrained-push`). The rear casters stand inboard so that a wall meets the lid, not the head, at every heading (ADR-0022). **The LiDAR, drawn** (ADR-0024): screwed into its own legs to a 3 mm 6061 adapter, which four M4 bolt down through `BaseLid_F` into a printed pedestal's top flange, to nuts on washers under it, so the LiDAR comes off before the plate; the pedestal is a tube from deck 1, its foot bolted into deck 1's thread behind the bumper's slide room. The LiDAR is drawn as it was measured, and rises 3 mm to a scan plane at Z 296 | `base-lid`, `lidar-mount`, `restrained-push`, `skirt-fixing`, `shell-splitting`, `fastener-scheme`, `print-plan`, `tof-coverage`, and the mass chain; the skirt FEA, run by name | removable from above, no interference, every lid and LiDAR bolt lined up through its sleeves with room for its washers, head and nut; the panels' top edges held under the shove, the least panel at 1.51× on the keyed lid; the wall's reaction held without yield through the keyed lid to the side walls: the least key at 1.28×, the least panel at 2.55× and a lid bolt at 2.62× what its sleeve bears; the LiDAR's adapter bolts at 8.4× under a shove on the LiDAR ([LiDAR mount](studies/lidar-mount.md)), and the pedestal taking the lid's movement over deck 1 up to 1.47 mm forward, where the [skirt FEA](build/fea-skirt-v2.md) moves it 1.368 mm, 1.1× |
| 3.5 the mast cover | **Drawn.** Each segment is a closed sleeve (ADR-0025), held by two M3 button-head screws on its rear face, each through its piece of the cable channel, the cover's wall and a printed pad inside it, into a rivnut in the column's rear wall, 70 mm in from each end of the segment and beside the channel's cable lane; the channel has no fixing of its own, where the plan had given it M3 inserts. Pads inside each end centre the segment on the column, the printed fit clear of it, and the screws draw that fit shut. The segments go on before the top plug, slid down onto deck 2 so that the plug's cross bolts go in above them, and are then slid up and screwed; those cross bolts take ISO 7380 button heads, low enough for the cover's 3.5 mm gap | `shell-fixing`, `fastener-scheme`, `print-plan`, and the mass chain | every segment held by its own two screws, the lowest 70 mm above the LiDAR band; each segment clear of the column and its rivnuts by 0.20 mm as it slides, and the lowered stack 8.2 mm under the plug's cross-bolt heads ([build layout](build/build-layout-v2.md)); the screws' preload capped at 1142 N by the PETG under them ([shell fixing](studies/shell-fixing.md)) |
| 3.6 the D435 bracket | **Drawn.** A 6061 bracket on the top segment's face, its base bolted by two countersunk M4 through 6061 sleeves in the cover into the top plug's spigot, midway between the plug's cross bolts, with a cheek each side. The camera is screwed by its own 1/4-20 tripod thread to a 6061 tongue, which pitches between the cheeks on two M4 pivots, 6 mm under the camera's bottom, and those screws lock it at the angle set; the camera moves 4 mm forward, to X 30, to stand off the base. The camera's assigned 0.15 kg with its bracket becomes Intel's published 72 g and the drawn 6061 parts, and the CG drops 1.5 mm | `d435-bracket` (new), `fastener-scheme`, `shell-splitting`, `print-plan`, and the mass chain | the range 0 to 40° down, short of the 43.6° at which the robot's own front enters the depth view, and the camera and its tongue meeting nothing across it ([build layout](build/build-layout-v2.md)); the pivots locking at 10.41 N·m, a 534 N push on the camera's front ([D435 bracket](studies/d435-bracket.md)) |
| 3.7 hold-downs | **Drawn** ([ADR-0026](../docs/adr/0026-deck-1-hold-downs-on-6061-into-its-thread.md)). Every item on deck 1 is held by 6061 parts screwed into the deck's own M4 thread, each screw filling its 6 mm. The driver bolts by three of its own flange's holes to a machined 6061 upright, whose foot takes two M4, and on v3 a foot back from each end, one M4 each (v3.6); the fourth hole is under a connector. The pack stands in a printed PETG tray under two 6061 bars on printed pads, each end screwed down through a post. The power block and the mini PC stand on 3 mm 6061 trays over the front casters' stem nuts, clear of their room by at least 1 mm; the power block's by four countersunk M4, the PC's by four long M4 that also clamp the shelf plate over it, which presses printed pads onto the PC's top. The PC's top rises 21 mm and the shelf's band shrinks to Z 204.2–240; the power block's box stands at Z 160. The assumed tray and the shelf's brackets and plate become drawn parts, and the CG moves 0.6 mm up and 1.2 mm forward | `hold-downs` (new), `deck1-packing`, `power-block`, `deck-bonding`, `fastener-scheme`, `print-plan`, `mass-audit`, and the mass chain | the build finds every one of deck 1's items held, and each screw lined up through its parts with room for its head, the stem nuts' room clear ([build layout](build/build-layout-v2.md)); the least of the hold-downs is the pack's printed lips, at 21 g ([hold-downs](studies/hold-downs.md)) |
| 3.8 counted from the model | **Done.** `fastener-scheme.py` reads the joint records the build writes into `print-geometry.json` and types none; each record names the study that checks it. Every fastener the robot is bought with is drawn, the tie bolts, both plugs' cross bolts, the fork's bolts and the tripod screw among them, and `part_mass.py` weighs each as steel where it stands. A product's own, the motors' axle nuts, the casters' stems and the LiDAR's screws, is in its product's mass. Drawing them set the column's cross bolts: the base plug's are M6 × 12 in a thread tapped 10 mm deep, filling 9.8, and the top plug's M4 × 8 button heads, filling 5.8 of 6. The build holds each drawn fastener to its joint's parts and writes what holds each part, so a part no joint holds is listed open | `fastener-scheme`, `mast-foot-fixing`, `yoke-fork`, `mass-audit`, and the mass chain | the count is the model's, each joint naming the study that checks it; its fasteners in the mass budget, on v3 0.777 kg of the 28.65, which take the CG 0.5 mm down; every tapped thread in 6061 holds its screw's preload, the least at 1.35×; the parts no joint holds listed, 10 on v3 ([fastener scheme](studies/fastener-scheme.md)) |
| 3.9 deck 2 and the mast shroud | **Drawn** ([ADR-0027](../docs/adr/0027-deck-2-screwed-to-the-shroud-and-the-shroud-to-the-plug.md)). Deck 2 holds the shove's 515 N as a 100 mm hand pressing down anywhere on it, without yield. It is screwed down by four M3 × 10 button heads, each in a counterbore under its top, into heat-set inserts in blocks in the shroud's inner top corners, whose undersides fall at 45°; and the shroud stands on four foot tabs, each an M4 through a 6061 sleeve into the base plug's flange, tapped through. Deck 2 and the shroud both clear the column by 1 mm a side, past the mast cover rivnuts' flanges, and deck 2 has a printed fit in the lid's opening. New steps `shroud`, after the column, and `deck2`, before the cover's segments slide down onto it. Building it found four of 3.7's hold-down taps inside the casters' boss rings, one at each caster, which the caster check printed and nothing read: the PC's and the power block's front posts and the pack's rear bar moved, and the check now stops the build | `deck2-fixing` (new), `mast-foot-fixing`, `fastener-scheme`, `hold-downs`, `base-lid`, `print-plan`, `mass-audit`, and the mass chain | every part but the head's, the bumper's and the sensors' held by a joint; deck 2 holds the hand at 3.0×, bent over the shroud's edge, the least of its links ([deck 2 fixing](studies/deck2-fixing.md)); every caster's boss stands whole on deck 1 |
| 3.10 tool paths | **Done.** The build takes every fastener at its joint's step, with what is on by then, and holds it to two things: its head goes in along its axis, and a tool reaches each end through nothing on. The tools are typical, ASSUMED and none chosen (`build/v2/tool_paths.py`): a driver, an L-key or a ball end at a hex socket; a socket or an open spanner at a nut; a captive nut carried along its slot. A joint's record gained `off`, the parts of its step that go on after it. The order changed: the skirt, then the pedestal, go on before the driver, whose front end stands 3 mm from a foot bolt under the seat; the lid bolts' nuts go in with the skirt and the LiDAR bolts' with the pedestal; and each axle nut is tightened before its tie bracket goes on over it, since nothing reaches it through the leg's notch. The driver is drawn as its STEP has it, the housing short of the flange's ends, leaving its screws on open ledges. The build stops if a fastener is not reached, or if anything fitted after the skirt meets its seat going in | none | all 151 fasteners reached at their step, 111 heads by a driver on the axis ([build layout](build/build-layout-v2.md)); a driver straight down onto a skirt foot bolt meets its seat, so the check can fail |
| 3.11 the base shell for the P2S | **Drawn** ([ADR-0028](../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)). `part_mass.BED` is the P2S's 256 mm cube. The skirt is cut at all eight tangent points, so each corner and each flat face is a panel, and the lid on the same planes, the front plate keeping the strip beside deck 2; `params.panel_sides()` is the one rule for which panel owns what, a flat face also keeping beyond the seam before it, which the build and the studies share. The corner plates carry the keys' tabs, two at each of the eight corner-to-face seams, and the face plates the pockets. The side faces run over the wheel wells, so about a fifth of each one's foot has deck under it, and each takes one foot bolt | `shell-splitting`, `base-lid`, `print-plan`, `skirt-loads`, and the mass chain | every printed part fits the bed ([print plan](studies/print-plan.md)); each panel and plate one solid; every fastener still reached |
| 3.12 the eight-panel skirt FEA | **Done** ([ADR-0029](../docs/adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)). The skirt FEA run on the eight panels and eight plates. On a lid whose keys carry nothing the skirt fell short of ADR-0020's 1.0×, at 0.95×: the side faces stand on one foot bolt each over the wells, and the open plates slide far past a key's fit. The owner chose to hold the hand on the keyed lid as drawn, so the FEA pushes every hand on both lids and adds to each panel's keyed figures the share of that hand the keys' 0.2 mm fit lets in. Its worst pull on the foot bolts, the wall's, is carried into `params.SKIRT_BOLT_PULL_N` | `fea-skirt-v2`, `skirt-fixing`, `skirt-loads` | each panel holds the hand at 1.51× on the keyed lid and 1.47× with the fit added; the keyed lid holds the wall's reaction at 1.28× at its least key and a lid bolt at 2.62×; the worst foot bolt pulls 825 N, held at 3.1×; the LiDAR's pedestal takes the lid's movement at 1.1× |

### Phase 4 — the head, its tilt and its stops

| step | what changes | studies it moves | its check |
|---|---|---|---|
| 4.1 fix `tilt-yoke.py` | the holding torque about the column axis ADR-0008 set, over the current range; nothing sized against the removed shroud | `tilt-yoke` | a holding-torque figure for the column axis |
| 4.2 select the tilt parts | geared motor, slip clutch, bearings and angle sensor, from filed vendor documents, against 4.1's torque. The owner approves the selection (a gate); nothing is bought | `tilt-yoke` | the clutch's slip torque sits between what the head needs and what the gearbox takes |
| 4.3 model them | bearings in the fork's bores, the shaft, the motor and clutch on an arm, the angle sensor on the head's side of the clutch, and the cable across the axis with a service loop | `yoke-fork`, `tilt-stops`, `column-stiffness`, and the mass chain | the head clears the fork by at least `FORK_SWEEP_MIN`; the placeholder's mass replaced by the parts'; the 1.5 kg validation head still covers the head, or it goes back to the owner |
| 4.4 the stops | real stop faces with a metal load path into the plug | `tilt-stops` | the stops' load path closes, and its margins are printed |

### Phase 5 — the bumper, the cliff sensors and the ToF

| step | what changes | studies it moves | its check |
|---|---|---|---|
| 5.1 the bumper band | band, slides, springs and switches inside the room step 1.5 reserved and v3.7 wrapped to the side; `params.BUMP_*` become the band. The slides, springs and switches are selected from filed vendor documents, the end guides on its tails designed, and how low the band reaches across the front, outside the cliff notches, decided (a gate) | `base-envelope`, `tof-coverage`, `bumper-wrap`, `cliff-view`, `deck1-packing`, and the mass chain | the full stroke and its tolerance on the solids before anything rigid is met, for the caster headings the collision case assumes; the casters' sweep, the chosen cliff sensor's own cone through the notches and the front ToF window clear at both ends of the stroke; the passage at 600 mm or less; the angle round each corner past which the band jams, at the chosen slides' and guides' friction and its face's, and whether the owner keeps the one-piece band at that angle |
| 5.2 cliff sensors | the chosen sensor's own body, screws and connector drawn on its printed block, reprinted at the aim the bench test chooses within 15–20°; the rear pair's mount, which the rear room as reserved cannot hold | `base-envelope`, `tof-coverage`, `cliff-view` | its cone, from anywhere on its face, inside `params.CLIFF_CONE_MAX` at that aim, or the notch resized; the casters' sweep clearance kept |
| 5.3 ToF mounts | an adapter plate behind each window, adjustable in tilt, pending the board's outline | `tof-coverage` | the window still passes the view |

### Phase 6 — cooling and cables

| step | what changes | studies it moves | its check |
|---|---|---|---|
| 6.1 the fan | the fan and filter selected from filed vendor documents (a gate), then drawn with a grille, and the air's path to the foot gap | `skirt-thermal`, `vent-options`, `deck1-packing` | the fan's own curve, against the resistance of its path, gives the flow the studies ask for, its inlet unobstructed. Its outlet is the wells' foot gap, 74 cm² past the tyres, both the motor's ends and the rear guards with the axle at the top of its slot, where the guards close 28 of the 101 cm² it would have without them, so the outlet's share of that resistance is (101/74)², 1.9 times what it would be without them ([vent options](studies/vent-options.md)) |
| 6.2 cables | routes through both plugs, the column and the channel; grommets at the deck; strain relief and bend radii at the driver's terminals; the service loop at the tilt axis | `deck1-packing`, `power-block` | every bend at least its cable's own radius |
| 6.3 charge port, main switch, e-stop | cut-outs and mounts, which no document places yet (a gate) | `deck1-packing` | each reachable, and the e-stop in plain view |

### Phase 7 — print and cut outputs

| step | what changes | studies it moves | its check |
|---|---|---|---|
| 7.1 printed parts | each split to the bed, with its print orientation, overhangs and bridges checked, walls and infill by role, and its PETG clearances stated | `print-plan`, `shell-splitting`, `mass-audit` | zero parts over the bed |
| 7.2 STLs | one per printed part, type-model plus v3, oriented as printed | none | each closed, and its volume matches its solid |
| 7.3 DXFs and drawings | a DXF for each flat metal part — deck 1, spine, dropouts, flat brackets — versioned, with cut and drill layers; a STEP and a drawing with a hole table for the metal that is not flat — the column tube, both plugs, the sleeves, the tie brackets. The caster holes are marked do not cut until the seller answers, and the front cliff blocks' taps and cable holes until a sensor is selected | none | read back against the model |
| 7.4 BOM, assembly order, coupons | generated from the model's parts and joints; the coupon list — the M3 insert's three tests, PETG in bearing, one fit coupon per clearance | none | every part and fastener in the BOM once |
| 7.5 print acceptance | `printing.md` accepts a part by its load path and test, not by its infill | none | — |

### Phase 8 — the final audit

A clean rebuild of v3 with zero interference, zero parts over the bed and a
load path for every fixing; v1 and v2 rebuilt once and compared with their
recordings;
mass and CG re-derived with everything drawn; every study, guard and link
passing; front, side and three-quarter renders from the v3 `.FCStd` with
`output/prompts/render-tools/`; and the baseline, this plan, the component
register, the README and the ADRs in step. The guards' known gaps are closed
or listed: a cited figure held only as a near miss, figures under 10 never
held, and this plan's current-state sections not held by `record-build.py`.
The last review packet lists what is print-ready, what waits on the seller,
and what needs a physical test first. It is computed, not validated.

## Before anything is built

- Nothing is printed or cut from v1 or v2. v3 is the explicitly versioned
  layout the plans above build.
- Validate mechanically with a 1.5 kg dummy head at the head's CG before any
  cosmetic printing ([validation plan](../docs/validation-plan.md)).
- Deck 1's caster holes are not cut until the seller answers and one
  delivered caster is measured, nor the front cliff blocks' taps and cable
  holes until a cliff sensor is selected.
- The rear guards are checked against a published guarding standard, with
  every gap they leave, all reached from below, past the guard or up the
  strip inboard of each tyre, deck 1's inner edge among them; and one
  delivered motor is measured before deck 1 is cut, its cable too
  ([ADR-0032](../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md),
  [validation plan](../docs/validation-plan.md),
  [motor leads](studies/motor-leads.md)).
- The built robot is weighed, its CG found, each motor's stall torque
  measured on a locked wheel at two or three current settings, and each
  drive channel's peak current set from both, 12.9 A at most, and its clamp
  confirmed at that setting, before it drives
  ([ADR-0033](../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)).
