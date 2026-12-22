# Deck 1 is 3 mm 6061-T6 sheet, not a printed part

**Status: accepted, 2026-09-17; its thickness superseded by
[ADR-0017](0017-wall-bounded-design-case-and-6-mm-deck.md) on 2026-09-25.**
The material — one piece of 6061-T6 sheet, not a printed deck — is the
current design. The thickness is ADR-0017's 6 mm: the load-path phase's FEA
found that every fore-aft couple reaches the floor through the deck and its
casters, and 3 mm fell short there
([docs/current-baseline.md](../current-baseline.md)); the spine's fore-aft
margin named below retired with the strip model that gave it. v3's CAD draws the deck
as the 6 mm sheet, drilled for the caster stems, the mast foot, the spine,
the rear guards and the motors' leads and tapped for the skirt's feet and
the hold-downs; the frozen v1 keeps the 8 mm envelope it was built with, and
the sheet's other cable holes are still to draw
([chassis/design-plan.md](../../chassis/design-plan.md)). Not manufactured —
no fabricator is engaged and no sheet is cut.

## Decision

Make **deck 1 a single 3 mm 6061-T6 sheet**, cut to the existing
540 × 500 / R150 outline with the wheel wells, instead of a tiled PETG print.
The outline, mounting positions and every other decision — caster count,
drivetrain, battery, scope, the [ADR-0002](0002-warm-simple-exterior.md)
exterior — are unaffected; the deck is not a visible surface.

## Why

The recorded print capability is 420 × 420 × 500 mm, against a
540 × 500 × 8 mm part. A rotated orientation does fit the bed footprint, but
it stands the 500 mm dimension up on its 8 mm edge for the whole print, with
zero height margin, support over the whole area, and every layer line
running across the bending the deck exists to carry. Printing flat instead
means tiling, and the tile joints land in the load path the mast foot and
the two drive dropouts share.

Comparing an 8 mm printed PETG deck against the 3 mm sheet, computed by
chassis/studies/print-plan.py:

| | printed, 8 mm PETG | 3 mm 6061-T6 |
|---|---|---|
| mass | 1.318 kg | **1.690 kg** |
| bending stiffness, EI per mm width | 73 353 N·mm | **155 250 N·mm** |
| pieces | 4 tiles | **1** |
| joints in the primary load path | 3 | **0** |

The sheet is 2.12× stiffer for +0.372 kg, and that mass sits at Z 134, below
the CG, so it lowers the CG rather than raising it. The comparison is also
generous to the printed option — optimistic PETG modulus, full infill credit
in bending, an unbroken plate's stiffness for the tiled deck — so the real
gap favours the sheet more than the table shows.

Strength was never the problem: a 25 kg distributed load over a 400 mm span
puts under 1 MPa into the printed deck against PETG's ~50 MPa yield. What the
deck has to do is **hold alignment** — the drive dropouts' relative position
and a 1.3 m mast's base — which is a stiffness and creep question, and PETG
creeps under sustained room-temperature load while 6061-T6 does not.

The project also already requires a metal fabricator: the spine and both
dropouts are 6061-T6, and metal motor torque-reaction mounts are already
required. Deck 1 joins an order that has to be placed anyway, rather than
opening a second supply chain and a tiling scheme to save 0.372 kg the robot
wants low down regardless.

The deck-load case sizes 3 mm and it holds: the distributed load over the
longest clear span puts 2.28 MPa into the sheet, a 121× margin. The mast foot
is the governing case — bounded while the robot is free to tip, at
159.1 N·m at the foot (74.9 N of push, ×2 for a shove, in the heading the
robot resists longest). That case required widening the spine from 60 mm to
**120 mm**, so the mast foot's couple travels through the spine rather than
the 3 mm sheet alone; the owner kept the spine at **6 mm** as a static-case
decision rather than 8 mm, which would move `BRK_T` and both dropouts for
+0.175 kg.

## Consequences

- A cutting operation not yet quoted: laser or waterjet for the rounded
  outline and two wheel wells, not a bench saw.
- 3 mm is too thin to tap M6 reliably, so caster and mast fixings need nuts,
  rivnuts or tapped bosses rather than threads cut directly into the sheet.
- The aluminium deck is a conductive plane under the battery, driver and PC.
  At 29.2 V it is not a shock hazard, so the question is fault current: a
  dead short passes 859–1197 A, and the deck carries it at 17.9 µΩ. Whether
  the deck is bonded or left floating is not decided.
- The spine's fore-aft margin, at 120 mm × 6 mm, is now 1.2×, the thinnest
  anywhere in the chassis.

## What stays open

No FEA, no coupon test, no deflection measurement and no fabricator quote. A
restrained push against a wall exceeds the spine's strip-model yield;
settling it needs FEA of the foot-spine-dropout joint or a push test
([chassis/studies/restrained-push.md](../../chassis/studies/restrained-push.md)). The fall case is unproven either way
and does not change the deck thickness ([chassis/studies/fall-case.md](../../chassis/studies/fall-case.md)).
Whether the spine is tapped or through-bolted at the mast foot turned on
assembly access ([chassis/studies/mast-foot-fixing.md](../../chassis/studies/mast-foot-fixing.md));
[ADR-0012](0012-metal-mast-load-path-to-the-spine.md) chose the through-bolt
and nut. Bonded-or-floating
deck, fuse position and insulator are the owner's to decide
([docs/current-baseline.md](../current-baseline.md)). Fatigue and local buckling are not checked.
