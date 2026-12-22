# ADR-0027 — Deck 2 holds a hand pressing down, screwed to the shroud, and the shroud to the base plug

**Status: accepted by the owner, 2026-09-29. In params.py and the v2 and
v3 builds** (`decisions.DECK2_HOLDS_SHOVE_DOWN`, `DECK2_MIN`, `DECK2_FIX`,
`SHROUD_FIX`); [deck2-fixing](../../chassis/studies/deck2-fixing.md) prices
it. Computed, not tested. On v3 deck 2 closes just over the motor
driver's top plugs
([ADR-0033](0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)); the owner
keeps them reached by sliding the driver out, not by a removable strip of
deck 2.

## Decision

| | |
|---|---|
| what deck 2 holds | the restrained shove's **515 N** as a **100 mm hand pressing down** anywhere on it, **without yield**, as a skirt panel holds it sideways (ADR-0020) |
| deck 2 to the shroud | four **M3 × 10 button heads** into **M3 heat-set inserts** in the shroud's inner top corners, each head in a counterbore below deck 2's top. ADR-0015's locating class: the joint holds the plate's rocking, and no clamp is needed |
| the shroud to the base plug | four printed **foot tabs**, one each side of each side window, each an **M4 × 10 through a 6061 sleeve** into the plug's 10 mm flange, tapped through. ADR-0015's clamped class, as the skirt's feet go into deck 1 |
| the fit round the column | the shroud's bore and deck 2's hole both clear the column by **1 mm a side**, past the mast cover rivnuts' flanges |

## Why

**Nothing held them.** Deck 2 stood on the shroud, and the shroud on the
plug's flange, with no fastener between any of them; the fastener scheme
found both among the parts no joint holds, and no plan step fixed them. Deck 2
is the lid's centre panel and stands proud of it, so it is a natural place
to lean.

**515 N, down.** The skirt already holds the shove sideways on a 100 mm hand.
Pressing down on the plate that stands above the lid is the same hand. A
hand beyond the shroud's edge bends the plate and rocks it, so the joint must
hold the far side down. A pull up on deck 2 is not a case.

**Into the metal plug.** The shroud stands on the plug's flange, and its feet
go into the flange's own thread, so the hand reaches metal. The lid is
unchanged. A deck 2 trapped by the lid plates' inner edges would need no
fastener, but those edges are 3 mm PETG free 150 mm from the seat. A deck 2
printed in one piece with the shroud would hide the feet's screws under its
plate.

**Inserts, not nuts.** The ring between the column and the shroud's inner
wall is 11 mm, too narrow for a washer and a nut. The rocking puts at most
90 N on a screw, and an M3 insert holds 697 N.

## Consequences

- Deck 2 holds the hand at **3.0×**, in bending over the shroud's edge, the
  least of its links; the inserts at 7.7× and the shroud's walls at 3.6×
  across their layers.
- Two new joints: `ShroudBolt`, made at a new assembly step `shroud` after
  the column, and `Deck2Screw`, at `deck2` before the mast cover's segments
  slide down onto deck 2. The feet are reached from above with deck 2 off.
- The base plug's flange gains four M4 taps, the shroud four feet and four
  insert blocks whose undersides fall at 45°, and deck 2 four counterbores
  and a printed fit in the lid's opening.
- The shroud's bore no longer locates it on the column; its feet do.
- Deck 2 and the shroud join the parts a joint holds. Ten remain open: the
  head's five, the bumper, and the ToF and cliff placeholders.
