# The base lid plate

`python chassis/studies/base-lid.py`

Eight solid PETG plates, proud at the skirt rim, with the leftover strip
attached to panel F. CAD results are in
[build-layout-v3.md](../build/build-layout-v3.md). The CAD includes the wall-top
band outside this study's inner-face area, and cuts two openings as a union:
`Deck2`'s, and a round hole behind the LiDAR pedestal for the LiDAR's cable
([ADR-0024](../../docs/adr/0024-lidar-on-an-adapter-through-the-lid.md)).

[ADR-0002](../../docs/adr/0002-warm-simple-exterior.md) names the approved
exterior as a "flat lid and removable base panels", and
[design-plan.md](../design-plan.md)'s brief repeats it: *simple split base
panels and flat lid*. The panels are eight, on a foot flange, cut at or
beside the outline's own tangent points: the front corners at them, each
rear corner an L that takes a length of each face beside its short arc.

🔴 **85 % of the compartment is open to the sky.** The base outline at Z 250
is 580 × 500, R150 at the front corners and R50 at the rear, which is
2714 cm² inside the skirt wall. The only thing
spanning it is `Deck2`, a 200 × 200 waist plate at the centre that covers
400 cm², its printed fit in the lid's opening included — and `print-plan.py`
describes that part as a *waist tie plate, in bending between column and
skirt*, not a cover. That leaves 2314 cm² with nothing above it.

⚠️ **It is not only an appearance gap.** [power-block.md](power-block.md)
puts about 92 W of heat inside the compartment the skirt encloses, and
`deck1-packing.py` measures every item's headroom against the skirt's
250 mm top as though something were there. The battery, the mini PC, the
power block and the driver sit in an open tray.

## What reaches the lid plane

| item | X / Y it occupies | top Z | what a lid does |
|---|---|---|---|
| mast shroud | −34…34 / −34…34 | 250 | stops under it; `Deck2` is screwed onto it |
| LiDAR pedestal | 189…280 / −51…51 | 250 | stops under it; the LiDAR's adapter bolts down into its flange |
| driver ZLAC8015D | 67…98 / −75…75 | 246 | clears it by 3.7 mm |

Everything else on deck 1 stops at 240 or below. The items are read from
`deck1-packing.py` rather than retyped here. A part that stops exactly at
the lid's underside is stood on, not let through, so the lid needs no hole
for either the shroud or the pedestal.

## What stands on the lid

The table above lists what reaches the lid; it cannot list what those parts
**carry**, because `deck1-packing.py` holds deck 1 only, so `above_deck()`
names them.
[ADR-0024](../../docs/adr/0024-lidar-on-an-adapter-through-the-lid.md)
stands the `Lidar_A1M8` on a 3 mm 6061 adapter on `BaseLid_F`'s top, at
Z 253…256, bolted by four M4 down through the plate into the pedestal's top
flange, so the body stands at Z 256…311. Both are clear of the lid band; the
mount is priced in [lidar-mount.md](lidar-mount.md).

⚠️ `above_deck()` is a hand-kept list, and
[audit-lid-band.py](../checks/audit-lid-band.py) is what keeps it honest: it
opens the built document and reports every object whose box crosses the lid
band, which a deck-1-only list cannot see. It needs FreeCAD, so it is not
one of the five guards and this study cannot call it; run it by hand when
anything above deck 1 moves. It also found that the `Column` itself passes
through the lid plane — cleared today only because the `Deck2` opening is
wider than it, so the lid's largest opening is load-bearing for a reason no
document states. Shrink `Deck2` and the column fouls the lid. `Ref_CGBall`,
a reference marker rather than a part, sits inside the same opening.

## Inset or proud

An inset lid sits in the band Z 247…250, taking the top 3 mm of the
compartment — the flush look ADR-0002 draws, and what the skirt's own top
edge wants. **Nothing is in that band,** so an inset lid is geometrically
free: the driver's terminals, the highest thing under the lid, stand
3.70 mm under the skirt line.

A proud lid sits at Z 250…253, on the skirt's top edge. It clears everything
on deck 1, and shows a 3 mm line all the way round that the flush one does
not.

⚠️ It does not clear `Deck2`, which stands Z 250…258 over its own 400 cm²,
so a proud lid wants 3 mm that are already full there: the lid is cut
around `Deck2`.

**Proud is selected**
([ADR-0009](../../docs/adr/0009-lidar-rises-and-the-lid-gets-a-seat.md)).
With the inset band empty the flush lid fits too; whether to reopen that
choice is the owner's call, not this study's. The driver's headroom is in
[deck1-packing.md](deck1-packing.md).

## What it sits on

The skirt is a 4 mm wall, so a lid laid on its top edge has a 4 mm land all
the way round. `params.py` already refuses that at the skirt's foot: "a thin
wall standing on a deck edge offers a land only as wide as itself — a line,
not a joint" — which is why every panel turns a 14 mm inboard flange and is
bolted down through it. The top takes the same answer: a ring 14 mm
inboard, 269 cm², 0.102 kg in 3 mm PETG, landing in Z 247…250 — the band an
inset lid would itself occupy. Seat and foot both reach 18 mm in from the
outer face whatever the wall is
([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)).

The driver is the one thing near that band. Across the robot in front of the
base plug
([ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)),
it stands 171.0 mm in from the wall, so the 14 mm flange clears it by
157.0 mm in plan, measured to the straight faces rather than the corner arcs.
[ADR-0009](../../docs/adr/0009-lidar-rises-and-the-lid-gets-a-seat.md) puts
the flange on the skirt rather than a lip on the lid, since a lid piece
prints flat where a skirt panel prints standing, so a lip would overhang
where the foot flange does not. Each plate is clamped to its seat by M4
bolts through 6061 sleeves to nuts held in blocks under the seat, and the
plates are keyed to each other across their seams
([ADR-0023](../../docs/adr/0023-hidden-keys-join-the-lid-seams.md)).

## How it splits

One piece is 580 × 500 and does not fit the owner's P2S, a 256 × 256 bed
([ADR-0028](../../docs/adr/0028-every-printed-part-on-the-owners-p2s.md)), at any yaw — the same problem `BaseSkirt` had. Cut on
the same eight seams in `params.SKIRT_SEAMS`, the lid's pieces are the
skirt's pieces seen from above, so one seam line serves the wall and the
lid:

| panel | lid piece | on the bed | the built skirt panel |
|---|---|---|---|
| FL, FR | 150 × 150 | fits, 106 mm spare at 0° | 150 × 165 or 165 × 150 |
| BL, BR | 190 × 190 | fits, 66 mm spare at 0° | 205 × 190 or 190 × 205 |
| L, R | 240 × 190 | fits, 16 mm spare at 0° | 255 × 18 |
| B | 190 × 120 | fits, 66 mm spare at 0° | 18 × 135 |
| F | 150 × 200 | fits, 56 mm spare at 0° | 18 × 215 |

Every piece fits flat. The study checks the claim rather than asserting it:
each lid piece is read against the built panel in `print-geometry.json`. A
corner's must differ by the 15 mm spigot on exactly one axis and by nothing
on the other; a flat face's panel is a wall, so only its length along the
face compares, by the spigot. They agree on 8 of 8.

In the CAD, the four corner plates carry the tabs of the keys that join the
plates ([ADR-0023](../../docs/adr/0023-hidden-keys-join-the-lid-seams.md))
15 mm past their seams. The front corners are then 165 × 165, with 91 mm to
spare, and the rear corners, each an L's plate, 205 × 205, with 51; all four
fit at 0°. `BaseLid_B` is 180 × 120 in the CAD, with 76 mm to spare.

## The eight pieces do not meet each other

Both checks above look at one piece at a time — against the bed, and
against its own skirt panel. Neither sees two pieces together: a size fits
a bed; only a position says whether the pieces touch.

Each piece is two or three half-spaces, and they cut a ring. The skirt is a
wall with no middle, so the pieces tile it exactly. A lid is a plate, and a
plate has a middle:

| | | |
|---|---:|---|
| open between the pieces | 288 cm² | X −90…150 / Y −60…60 |
| `Deck2` lies under | 228 cm² | the 200 × 200 tie plate |
| 🔴 still open | 60 cm² | X 100…150 / Y −60…60 |

Without the F extension, nothing spans that strip beside `Deck2`, and the
mini PC and the control shelf over it reach 3.5 mm in under its edge. It is
not one of the openings either — the mast shroud is inside `Deck2`'s footprint, and the
LiDAR pedestal and its cable hole stand further forward.

Carrying the skirt's seams onto a plate needs another piece, a piece
extended past its seam, or a cut that is not the skirt's.

### Which piece takes it

A piece may only take a region it touches, and the whole of the strip's
border is already a seam line or the `Deck2` opening, so no new seam is
drawn whichever takes it:

| piece | was | would become | on the bed |
|---|---|---|---|
| L | 240 × 190 | 240 × 310 | does not fit |
| R | 240 × 190 | 240 × 310 | does not fit |
| **F** | 150 × 200 | **200 × 200** | **fits, 56 mm spare at 0°** |
| the corners, B | — | — | do not touch it |

**F takes it.** It already carries the LiDAR's mount, and L and R, the only
others that touch the strip, would no longer fit the bed. In the CAD, F is
200 × 200.

## What it weighs

| | |
|---|---|
| plan area to cover | 2314 cm² (less `Deck2`) |
| printed PETG, 3 mm solid | 0.882 kg (694 cm³) |
| 6061-T6 sheet at deck 1's 6 mm gauge | 3.748 kg |

It sits at Z 252, above the CG at 248, so either choice raises the CG.
0.882 kg is 3.1 % of the 28.65 kg model. The only opening is `Deck2`'s: the
mast shroud stands wholly inside it, and the LiDAR's pedestal stops under
`BaseLid_F`. The cable hole behind the pedestal is too small to count here.

⚠️ Neither figure includes a fastener, a boss, a seal or a stiffener, and a
3 mm PETG plate 580 mm across is not stiff — `Deck1` was a printed PETG
plate once and became 6061 sheet for exactly that reason, see
[ADR-0004](../../docs/adr/0004-aluminium-deck.md). A lid carries nothing
but itself, so the comparison is not the same one: in deck 1's own 6 mm
sheet the lid would weigh over four times as much.

## What this does not settle

- 🔴 **Heat.** [power-block.md](power-block.md) puts ~92 W inside this
  compartment. Closing it is what makes that a question rather than a note.
  This study computes no rise — [skirt-thermal.md](skirt-thermal.md) does —
  and no vent or fan is drawn; the owner chose a filtered intake fan
  ([ADR-0014](../../docs/adr/0014-filtered-intake-fan.md)).
- 🔑 **Access.** Everything on deck 1 is serviced from above, so the lid
  has to come off. It comes off as eight plates, each unbolted from above
  with its nuts held under the seat: the four face plates first, since
  their skins cover the keys the corner plates carry, and F once the
  LiDAR's four adapter bolts are out and the LiDAR has lifted off on its
  adapter (ADR-0024).
- 🔴 **A lid closes the top of a chimney.** The skirt vents through its
  open foot, which the rear guards narrow, and
  [skirt-thermal.md](skirt-thermal.md) puts 34.5 K on the ventilated case
  by the stack alone, itself inside the 26–44 K bound the walls alone give
  once either end is closed. A lid
  with a vent in it is a different part from the flat one ADR-0002 shows.
- 🔑 **The lid's fixings are drawn.** Each plate is clamped to its panel's
  seat in [ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md)'s
  clamped class, through a 6061 sleeve in the plate and the seat to a nut
  slid into a block under the seat
  ([ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md)). No
  bolt stands over a foot bolt's head or under the LiDAR's adapter. Two
  printed keys at each seam join the plates, hidden under an unbroken top
  skin ([ADR-0023](../../docs/adr/0023-hidden-keys-join-the-lid-seams.md)).
- 🔑 **The lid is not only a cover.** ADR-0020 makes it structural: clamped
  to every panel's top edge, it ties the panels' runs over the wheel wells,
  where [skirt-loads.md](skirt-loads.md) puts their deflection at 0.31× a
  free edge's, since the wall then spans 114 mm vertically instead of the
  run's 169 horizontally. The skirt FEA holds the tied wall to the shove at
  4 mm ([ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md)), with the
  lid bolted to the seat and its plates keyed: the keys hold the side faces'
  tops as well
  ([ADR-0029](../../docs/adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)).
  It also carries a wall's reaction on the lid's edge to the side walls,
  which it can do only because its plates are keyed.
- ⚠️ Sealing and ingress are not a requirement anyone has stated.
- ⚠️ The mast shroud reaches Z 250, the lid's underside, with `Deck2`
  screwed onto it
  ([ADR-0027](../../docs/adr/0027-deck-2-screwed-to-the-shroud-and-the-shroud-to-the-plug.md)),
  so the lid is cut around `Deck2`. The LiDAR pedestal's flange stops at
  Z 250 too, under `BaseLid_F`, and the adapter's bolts clamp the plate to
  it. Nothing asks for the lid to stand on the shroud: its structural tie is
  to the skirt, and through the adapter to the pedestal
  ([lidar-mount.md](lidar-mount.md)).
