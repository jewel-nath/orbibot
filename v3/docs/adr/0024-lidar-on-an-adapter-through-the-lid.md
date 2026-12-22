# ADR-0024 — The LiDAR stands on a 6061 adapter bolted through the lid to its pedestal

**Status: accepted by the owner, 2026-09-28. In params.py and the v2 build**
(`decisions.LIDAR_ON_ADAPTER`); [LiDAR mount](../../chassis/studies/lidar-mount.md)
sizes it. Supersedes [ADR-0009](0009-lidar-rises-and-the-lid-gets-a-seat.md)'s
`LIDAR_Z0`. Computed, not tested. The forward rigid-wall stop, which the
consequences below find short without the bumper, is computed for v3 in its
[build layout](../../chassis/build/build-layout-v3.md), and on v3 no rigid
wall puts the robot over forward
([caster stability](../../chassis/studies/caster-stability.md)).

## Decision

| | |
|---|---|
| the LiDAR | screwed by its own four M2.5 legs to a **3 mm 6061 adapter plate**, on the bench |
| the adapter | on `BaseLid_F`'s top, bolted by **four M4 outside the LiDAR's body**, down through the plate and the pedestal's top flange to nuts held under it |
| the pedestal | a PETG tube standing on deck 1, its top flange under `BaseLid_F`, its foot bolted to deck 1 **behind the bumper's slide room** |
| `LIDAR_Z0` | **256 mm**, the lid's top and the adapter, so the scan plane is **296 mm**; ADR-0009 had 253 and 293 |
| taking it off | the four bolts from above lift the LiDAR and its adapter off, and then `BaseLid_F` lifts off |

## Why

**As drawn, nothing could come off.** `BaseLid_F`'s hole round the pedestal
is 70 mm across, and the LiDAR's body is wider, so the plate cannot lift
until the LiDAR is off. The LiDAR's screws go up into its legs from below,
inside the pedestal, and the pedestal's inside is reached only with the plate
off.

**The options, priced by hand.** A force across the LiDAR at its body's
mid-height, 29 mm above the lid:

| option | what it holds at 1.0× | against it |
|---|---:|---|
| **adapter through the lid** | over 2 kN at the pedestal and the lid; the LiDAR's own screws are weaker | the LiDAR rises 3 mm |
| a split collar in the lid round the pedestal | about 7.5 kN, the lid's hole in bearing | two more parts, a new seam round the LiDAR on the lid's top, and the LiDAR's screws reached through a window in the pedestal |
| the LiDAR on the lid, no pedestal | about 400 N, where the 3 mm plate bends out of its plane | the scan plane then rides on a printed plate's flatness |

**Deck 1 takes no hole over the bumper's slide room**, X 220 to 300 and
Y ±72, and the pedestal stands over it, X 210 to 280. So its foot is bolted
behind the room. The lid holds the pedestal's top through the adapter's
bolts, so the foot carries only a quarter of a push on the LiDAR, and the
LiDAR's weight.

**The LiDAR as measured.** The owner's v2 planning measured the unit on
2026-09-05. Its spin axis is 13.09 mm off the centre of its footprint, with
the round head forward and the belt-driven pod rearward, where its cable
leaves. From the spin axis:

| | |
|---|---|
| its body | 96.17 × 70.00 × 54.60, X −61.17 to +35.00, Y ±35 |
| its legs | four Ø5, M2.5 inside, the bottom 30 mm of it; the board and the motor hang between them |
| the leg pattern | the rear pair at X −42.0, Y ±20; the front pair at X +28.0, Y ±27.5 |
| its beam | 40 mm above its legs' feet |

The model drew it as a cylinder 96.8 across on the spin axis, which is the
wrong shape: it reaches 13 mm less forward and 13 mm more rearward.

## Consequences

- The lid's plate over the pedestal closes. `BaseLid_F` needs only the four
  sleeves and a hole for the LiDAR's cable, so the lid's open area falls by
  the old hole's 38 cm².
- The LiDAR's scan plane rises 3 mm, still inside the mast cover's waist
  slot. Everything that reads `SCAN_Z` moves with it: the band the ToF
  sensors must see below it is now in view from 357 mm, not 347.
- Where the cable leaves the LiDAR's board is ASSUMED: under the pod, near
  its rear end. Confirm it on the unit before the adapter is cut.
- The pedestal ties the lid to deck 1, so under a wall it takes a share of
  the lid's movement. The skirt FEA models the lid without it and reports
  that movement; `lidar-mount.py` holds it to what the pedestal takes.
- The metal adapter at the front moved the CG forward. Against a rigid wall
  without the bumper, the robot's forward tip no longer passes: it is short
  by 0.5 mm, where it passed by 0.1 mm, and it now relies on the bumper at
  every head height.
