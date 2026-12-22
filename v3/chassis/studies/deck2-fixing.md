# Deck 2 and the mast shroud under a hand pressing down

`python chassis/studies/deck2-fixing.py`

Deck 2 is the 200 mm waist plate round the column: the lid's centre panel,
standing proud of the lid on the mast shroud's top. The owner set what it
holds ([ADR-0027](../../docs/adr/0027-deck-2-screwed-to-the-shroud-and-the-shroud-to-the-plug.md)):
the restrained shove's **515 N** as a **100 mm hand pressing down** anywhere
on it, without yield.

| | |
|---|---|
| deck 2 | 199.6 square × 8 mm PETG, printed with 5 layers of skin and 30 % infill |
| deck 2 to the shroud | 4 × M3 × 10 button heads at ±27, each in a counterbore, into a heat-set insert in the shroud's top corner, filling 5.5 mm of it |
| the shroud to the base plug | 4 × M4 feet at X ±25, Y ±41, each through a 6061 sleeve in its tab into the plug's flange |

The hand is placed every 5 mm over deck 2, 465 placements a quadrant. What
hangs past deck 2's edge lands on the lid, not on it.

## ✅ The least link is deck 2 itself, at 3.0×

| link | holds the hand at |
|---|---:|
| deck 2 in bending over the shroud's edge | **3.0×** |
| an insert pulled out of the shroud | 7.7× |
| a screw's washer through deck 2 | 16.5× |
| the shroud's walls, across their layers | 3.6× |
| a foot's tab under its washer | 31.8× |
| a foot's thread in the plug's 6061 | 65.0× |

**Bent over the shroud's edge.** The worst hand is centred at X 55, Y 55:
**14.8 MPa** at the shroud's edge on the strip under the hand, against 45 MPa
along the layers the plate prints flat in.

**Rocked on the shroud's edge.** A hand beyond the edge lifts the plate's far
side, and the screws there hold it down. The most any screw takes is
**90 N**. The insert, 5.7 mm in the shroud, holds 697 N. The washer would have
to punch through deck 2's floor under the counterbore, 2.6 mm of it solid in
effect, at 1485 N.

**Down the shroud.** The shroud's section is least where every face has its
window: four corners of wall, 372 mm². With the hand down and its levers
about both axes, it is at **6.90 MPa**, against 25 MPa across the layers the
shroud prints standing in.

**Rocked on its foot.** The same rocking lifts the shroud's far feet: at most
**92 N** on one, against 2937 N to pull its tab through its washer.

## What this does not do

- **No FEA.** The plate rocks as a rigid body and bends as a strip the hand's
  width, neglecting the plate either side that shares the load. Both are
  conservative.
- **A pull up on deck 2 is not a case**, and the lid plates round it take
  nothing.
- **PETG at 45 MPa, and 25 across its layers, is assumed**, and so are the
  insert and its length ([insert test](insert-test.md) designs the test).
- **The shroud's top plate is a ceiling 11 mm deep round the column**: printed
  standing, it needs support under it. The insert blocks under it fall at 45°,
  so they need none.
