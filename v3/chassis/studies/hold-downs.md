# Deck 1's hold-downs

```
python chassis/studies/hold-downs.py
```

What holds each item on deck 1, and how hard it can be shaken before its
hold-down gives (the [chassis plan](../design-plan.md)'s step 3.7,
[ADR-0026](../../docs/adr/0026-deck-1-hold-downs-on-6061-into-its-thread.md)).
Every item is held by 6061 parts screwed into the deck's own M4 thread, and
each screw fills the deck's 6 mm and stops at its far face:

- **The driver** stands on its back across the robot in front of the base
  plug
  ([ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)),
  and bolts by its own flange to a machined 6061 upright behind it, by three
  M4 through the flange's holes into the upright's web. Those holes stand on
  the open ledges its housing leaves at the flange's ends; the fourth is
  2.8 mm under a connector, where no key reaches. The web runs 4 mm past
  each of the driver's ends and stands 2.0 mm in front of the base plug's
  flange, and a 10 mm thick foot runs back from each of its ends beside the
  flange, each screwed into deck 1 by one M4 × 16.
- **The pack** stands in a printed PETG tray, a 3 mm floor that insulates the
  cells from the deck and lips 10 mm high round them. Two 6061 bars cross its
  top on printed pads, 55 and 85 mm in from its rear end, and each bar's ends
  are screwed down through a 6061 post, four M4 in all. Deck 1 is tapped for
  the posts at every station the pack may stand at.
- **The power block** stands on a 3 mm 6061 tray over the front-left caster's
  stem nut, on four spacers, each screwed through into deck 1 by a countersunk
  M4 flush in the tray.
- **The mini PC** stands on a 3 mm 6061 tray over the front-right caster's
  stem nut, inside a printed frame round its feet. The shelf plate over it
  presses printed pads onto its top. One long M4 at each of four posts clamps
  the plate, the tray and their spacers to deck 1.
- **Each front cliff sensor** hangs under its own printed PETG block, its aim
  built in
  ([ADR-0034](../../docs/adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)),
  and the block hangs under deck 1 on two M4 × 16, up from below, each on an
  ISO 7093-1 12 × 1 washer, through a 6061 sleeve flush with both the
  block's faces: ADR-0015's clamped class, so the sleeves and not the PETG
  carry the clamp, and the washers hold the block up.

The layout build holds every one of these screws to the solids, lined up
through the parts it names and no other, with room for its head
([build layout](../build/build-layout-v3.md)). **Computed, not tested.**

## The screws

| | count | thread | effective | strips at | preload | into |
|---|---:|---:|---:|---:|---:|---|
| `DriverBolt` | 3 | 5.0 mm | 3.95 to 4.30 mm | 3952 N | 3565 N | the upright's 6061 web |
| `DriverFootBolt` | 2 | 6.0 mm | 4.95 to 5.30 mm | 4953 N | 3565 N | deck 1 |
| `PackBolt` | 4 | 6.0 mm | 4.95 to 5.30 mm | 4953 N | 3565 N | deck 1, through a post |
| `PowerTrayBolt` | 4 | 6.0 mm | 4.95 to 5.30 mm | 4953 N | 3565 N | deck 1, through a spacer |
| `ShelfBolt` | 4 | 6.0 mm | 4.95 to 5.30 mm | 4953 N | 3565 N | deck 1, through 2 spacers |
| `CliffBolt` | 4 | 6.0 mm | 4.95 to 5.30 mm | 4953 N | 3565 N | deck 1, up through a sleeve |

Each screw stops at its thread's far face, so its tip's chamfer, 0.35 to
0.70 mm, half to one pitch, and the hole's entry chamfer, 0.35 mm, a 90°
countersink from the 3.3 mm tap drill to the major diameter, both ASSUMED,
stand inside the thread. At the least engagement they leave, each thread in
6061 strips above the 3565 N preload, 70 % of proof, and the study asserts
it. Friction is taken at μ 0.20, ASSUMED ([shell fixing](shell-fixing.md)).

## What each item holds

Each figure is the acceleration, in g, at which the first part of an item's
path gives, in the worst direction. There is no criterion to hold it to.

| item | what gives | g |
|---|---|---:|
| the driver | it slides on its upright, 3 screws | 545 |
| | the upright slides on deck 1, 2 screws | 294 |
| | the upright tips back off its feet's rear ends | 319 |
| | the upright tips forward about the driver's front | 1788 |
| | the upright tips sideways about one end | 2395 |
| | the web's end strips yield, bent above the feet | 211 |
| | a foot yields at its screw hole | 350 |
| the pack | its bars bend, each taking 50 % | 31 |
| | a side lip bends, the cells pushing its top edge | **21** |
| | an end lip bends, the cells' ends flat on it | 39 |
| the power block's tray | it slides, 4 screws | 323 |
| | it tips off its spacers | 817 |
| the PC and its shelf, one stack | it slides, 4 screws | 219 |
| | it tips off its spacers | 584 |
| the PC in its stack | the shelf plate bends over its pads | 116 |
| | its frame's wall bends, pushed at its top edge | 116 |
| each cliff block's sleeves, clamped | they slide, 2 screws | 7964 |
| | they pull off deck 1, 2 screws | 39822 |
| | they tip fore or aft off their edge | 42160 |
| | they tip off their edge, the worst way in plan | 18804 |
| each cliff block, on its washers | the PETG under the front washer's ring crushes | 9519 |
| | the front washer punches up through the block | 30911 |
| | its pockets' walls crush on the sleeves, sideways | 40787 |
| | the block bends behind its sensor, across its layers | 6896 |

The least is **the pack's side lip, at 21 g**. The cells are captured, not
clamped: their pads are printed to the measured pack, so the bars hold them
down in bending rather than by a preload, and the printed lips hold them
sideways, bent across their layers at PETG's 25 MPa
([mast-foot fixing](mast-foot-fixing.md)). The PC is held the same way under
the shelf plate, and inside its frame.

The driver's upright is held by its two feet's screws alone. Its web stands
2.0 mm in front of the base plug's flange and each foot 2.0 mm beside it,
more than the 0.5 mm a foot's screw can slip in its 4.5 mm hole, so a slide
brings the screws to bear in their holes before the upright meets the
flange: the flange is no stop for it. Its feet's screws stand close to their
rear ends, so it tips back far more easily than forward.

Bent fore and aft, in 6061 at its 276 MPa yield, the push at the upright's
CG, 46.0 mm up, goes down the web's two end strips from 10 mm up, where the
window starts, and into the two feet, each held down by its screw 20 mm
behind the web. Prying on a foot's rear end gives its screw hole the same
moment as its root.

| section | first yield | fully plastic |
|---|---:|---:|
| the web's end strips, bent above the feet, 16 × 5 mm | **211 g** | 316 g |
| a foot at its screw hole, 8.5 × 10 mm | 350 g | 525 g |
| a foot's root, at the web, 13 × 10 mm | 536 g | 803 g |

So the web's end strips yield first, at 211 g, before the upright slides at
294 g or tips back at 319 g; the feet yield only after the upright has begun
to tip, at 350 g.

**Each front cliff block** hangs on two screws at X 266.5 / 276.5,
Y ±80.5 / 88.0, each on an ISO 7093-1 12 × 1 washer, through a 6061 sleeve
8 mm across into deck 1's thread: 6.0 mm of it, 4.95 to 5.30 past the
chamfers, which strips at 4953 to 5303 N, 1.39 to 1.49× the 3565 N
preload. Two things hold it, and the study takes them apart:

- **The clamp holds the sleeves**, metal to metal, and through them the
  block: 18.2 g, the block 4.6, the sensor placeholder 12.0 and its two
  sleeves 1.6, their CG at X 287.0 and 8.5 mm under the deck. It tips on
  the sleeves' edge, 4.0 mm round each screw.
- **The block itself is not clamped: it hangs on the washers.** Each holds
  it up by the ring of PETG past its sleeve's 8.2 mm pocket, **1.90 mm**
  wide, 60.3 mm², the block 9.0 mm deep round each screw. They hold up
  16.6 g, the block and the sensor, their CG at X 288.6, 8.9 mm under the
  deck: ahead of both screws, so the block levers about its rear end,
  X 260.4, on deck 1's underside, and the front washer bears 1.75× the load,
  taken all on it. The PETG under a ring crushes at 2713 N, at PETG's
  45 MPa; a washer punches up through the block at 8810 N, sheared round its
  edge at 26 MPa; sideways the pockets' walls bear on the sleeves,
  8.2 × 9.0 mm each, crushed at 45 MPa. All ASSUMED.

The weakest way is the block bending: the sensor hangs from its skin, and
behind the sensor, at the body's top rear corner, the block is 25.0 mm wide
and 7.68 mm thick printed for 15°, the sensor's centre 7.57 mm ahead, and
gives at **6896 g** bent across its layers at PETG's 25 MPa; printed for 20°
it is 8.22 mm thick and gives at 7653 g. Against the head stopping in 1 mm,
the fall case's shortest stop, every way either gives holds 28× the
deceleration that stop gives it there or more: the sleeves' slide 32×, a
pull off the deck 162×, a tip fore or aft 171× and a tip the worst way in
plan, which a fall does not load, 76×; the PETG under the front washer's
ring 39×, the washer punching through 125×, the pockets' walls 165× and the
block's bending 28×. The study asserts every one is over 1.

The pack's bars stand as far either side of the cells' middle, so each takes
half the pack, and they move with it to every station deck 1 is tapped for:

| station, X | bars at X | the cells' CG, X | the nearer bar takes |
|---:|---:|---:|---:|
| −248 | −193 / −163 | −178 | 50 % |
| −238 | −183 / −153 | −168 | 50 % |
| −228 | −173 / −143 | −158 | 50 % |
| −218, drawn | −163 / −133 | −148 | 50 % |
| −208 | −153 / −123 | −138 | 50 % |

At every station each bar's posts land on one of deck 1's 8 tapped rows,
16 taps in all.

## Against the fall

Going over backward, the base turns about the drive axle, then its rear
bottom edge and then the lid's rear edge until the head lands, and it stops as
fast as the head does ([fall case](fall-case.md)). The fall stays in the
robot's X–Z plane, so only the paths a load in that plane reaches count: the
pack's bars and end lip, not its side lips; the driver's flange and its
upright's slide, tipping and bending fore-aft, not sideways. Each takes the whole
deceleration, which overstates a path the fall's direction only partly loads:

| item | holds | if the head stops in |
|---|---:|---:|
| the driver | 211 g | 0.7 mm |
| the pack | 31 g | 2.1 mm |
| the power block's tray | 323 g | 0.6 mm |
| the PC and its shelf, one stack | 219 g | 0.9 mm |
| the PC in its stack | 116 g | 1.7 mm |
| each cliff block's sleeves, clamped | 7964 g | under 0.1 mm |
| each cliff block, on its washers | 6896 g | under 0.1 mm |

So a head that stops in 2.1 mm or less would shake the pack loose, its bars
bending. ⚠️ The fall case tabulates stops from 1 mm to 100 mm and has no
figure for how short the head's stop really is: at its 1 mm row the pack and
the PC in its stack give, and at 5 mm nothing here does. An item nearer the lid's
rear edge, the last pivot, turns slower and stops more gently: the pack is
nearest it, and it still gives first.

## What this does not settle

- How the power block's parts and the shelf's hold to their tray and plate:
  nothing in either is selected.
- The pads' height, printed to the measured pack and PC at assembly. How hard
  they press is not priced.
- A fall forward or sideways: the [fall case](fall-case.md) gives what each
  costs, but not how hard an item on deck 1 is stopped in it.
- How each cliff sensor is screwed to its block, into the skin over it: no
  sensor is selected. A block hangs, so its own weight adds 1 g to a pull
  down, which its figures leave out.
- The friction and PETG's strength across its layers are ASSUMED. Nothing
  here is tested.
