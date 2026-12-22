# ADR-0021 — The skirt wall is 4 mm, and its foot and seat keep their inner edge

**Status: accepted by the owner, 2026-09-27. In params.py and the v2 build.**
Step 3.3 of the [chassis plan](../../chassis/design-plan.md) draws it, and the
[skirt FEA](../../chassis/build/fea-skirt-v2.md) holds the built panels to
[ADR-0020](0020-structural-lid-and-skirt-load.md)'s load: on the feet as
drawn, with the lid bolted to their seat and keyed ([ADR-0029](0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)), at 1.51× at
worst, on the front face's middle, where the bumper's slide room leaves the
foot unbolted. The pricing below was made on an earlier foot, a rigid lid
and four panels. Computed, not tested.

## Decision

| | |
|---|---|
| the skirt wall | **4 mm of PETG**, `params.SKIRT_T`; it was 3 |
| the foot flange and the lid's seat | **reach 18 mm in from the outer face**, `params.SKIRT_LAND`, whatever the wall is: each is 14 mm wide now, and nothing inside the skirt moves |
| the lid plate | **stays 3 mm**; `params.LID_T` is its own figure, not the wall's |
| the seams | **as drawn**: each panel's strip laps into the next, with nothing fastening them |

## Why

**The 3 mm wall yields.** ADR-0020 holds each panel to the restrained shove,
515 N on a 100 mm hand anywhere on it, without yield, with the lid tying its
top. The skirt FEA priced the fixes on the whole ring of four panels, each
panel's end bearing on the next panel's strip nose, with the hand pushed
round it low and high. A panel prints standing, so a wall that spans from its
foot to the lid bends across its layers, and those bond at about half the
in-layer strength: 25 MPa assumed. At 3 mm the wall yields there, mid-panel,
with the hand high.

What the options came to at the worst place across the layers, on a 6 mm
mesh, before the flange and seat were narrowed:

| wall | lapped, foot on its bolts | lapped, foot bearing | seams bonded | mass |
|---|---|---|---|---|
| 3 mm | 0.86× | 0.88× | 0.89× | — |
| 4 mm | 1.43× | 1.56× | 1.50× to 1.58× | +0.26 kg |
| 5 mm | 2.10× | 2.37× | 2.20× to 2.41× | +0.52 kg |

**Why not fasten the seams.** Bonding every lap, the most a fastened seam can
do, gains at most 5 % over the lap alone. An end already leans on the next
panel's nose under an inward push, at up to 417 N, in compression. It is the
wall's span, not its seams, that yields.

**Why not ribs.** One run of 3 x 10 mm ribs at 50 mm on the 3 mm wall peaked
where the ribs meet the seat, and gained nothing over the plain wall. Ribs
that work need tapered ends and a model of their own. A thicker wall needs
neither.

**Why 4 and not 5.** 4 mm holds with 43 % in hand at its worst, and 5 mm
doubles the mass for margin the load does not ask for.

**Why the inner edge stays.** The LiDAR pedestal stands 2.0 mm clear of the
seat, and deck 1's contents were placed against an 18 mm band. A wall that
grew inward with its flanges would take that 2.0 mm to 1.0. Narrowing the
flange and the seat by the wall's extra millimetre keeps both inner edges
where they were, and a 14 mm flange still lands an M4 washer.

**Why the lid is its own figure.** `LID_T` followed `SKIRT_T` because both
were 3 mm, and ADR-0009 stands the LiDAR on the lid's top face. A wall
change would have raised the LiDAR and thickened the lid unasked. Five
scripts used the wall's thickness for the lid and now read the lid's own.

## Consequences

- The model is 0.26 kg heavier, 27.42 kg, and its CG is 0.5 mm lower, since
  the added mass is low on the robot.
- The skirt takes a quarter more plastic, 1.30 kg against 1.04.
- The fan's foot gap at the wells, measured from the wall's inner face, is
  1 mm shallower.
- The lid lands on the same 318 cm2 as before: more of it is on the wall's
  top edge and less on the seat.
- The skirt FEA's figures are the as-built panels': the foot at 14 mm, the
  strips at the new wall.
