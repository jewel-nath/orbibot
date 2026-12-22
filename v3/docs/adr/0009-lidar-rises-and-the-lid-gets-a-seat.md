# ADR-0009 — The LiDAR rises 3 mm, and the lid gets a seat on the skirt

**Status: accepted and applied, 2026-09-22; its `LIDAR_Z0` superseded.**
The lid's seat flange is built into the CAD, and
[docs/current-baseline.md](../current-baseline.md) and
[chassis/design-plan.md](../../chassis/design-plan.md) carry a PETG lid landing on this seat as
the current design, in the plates
[ADR-0028](0028-every-printed-part-on-the-owners-p2s.md) splits it into. The lid is clamped to this seat by sleeved M4 bolts to
nuts on washers held in blocks under it, and its plates are keyed to each
other ([ADR-0023](0023-hidden-keys-join-the-lid-seams.md)); no seal is
selected. The LiDAR no longer stands on the lid's top face: it stands on an
adapter bolted through the lid to its pedestal, 3 mm higher, and the lid is
whole over the pedestal
([ADR-0024](0024-lidar-on-an-adapter-through-the-lid.md)). With deck 1 drawn at its real 6 mm,
the driver stands lower under the skirt line than when this was decided, so
the reason below that ruled out an inset lid no longer holds;
[base lid](../../chassis/studies/base-lid.md) prints how far under it is. The owner kept the proud
lid on 2026-09-26, and made it structural, clamped to the skirt through this
seat ([ADR-0020](0020-structural-lid-and-skirt-load.md)).

## Decision

| | |
|---|---|
| `LIDAR_Z0` | **253.0 mm** — the LiDAR body clears the lid band |
| `LID_SEAT` | **top flange on the skirt, 15 mm inboard** |

## Why

**The LiDAR rises rather than the hole opening.** The pedestal's opening is
70 mm, but the `Lidar_A1M8` body standing on it is 96.8 mm, and the body
starts at the lid plane (Z 250) — so a lid flush with the pedestal opening
would collide with the LiDAR body across the whole ring from r 35 to
r 48.4. Opening the hole to 96.8 mm instead was the alternative, and it
loses on two counts: it costs 35 cm² more open sky in a compartment the lid
exists to close (already computed at 41°C in a 25°C room with the top open),
and it leaves the lid standing clear of the pedestal all the way round, so
the pedestal joint stays without a host even after the lid is drawn. Raising
the LiDAR by 3 mm instead moves the scan height from 290 to 293 mm, inside
what was already an approximate ~290 mm reference.

**The seat is a flange on the skirt, not a lip on the lid.** The skirt is a
3 mm wall, and a lid simply laid on its top edge has only a 3 mm land — a
line, not a joint, the same reasoning already applied at the skirt's foot. A
15 mm inboard flange gives the lid 318 cm² of seat instead of 54 cm², at a
cost of 263 cm² and 0.100 kg of PETG. The driver decides how far the flange
can reach: it is the only part in that band, standing 17.0 mm from the
skirt's inner face, and a 15 mm flange clears it by 2.0 mm. A lid-side lip
was the alternative and was not costed: a lid prints flat where a skirt
panel prints standing, so a lip overhangs where the panel's foot flange does
not.

## Consequences

Raising the LiDAR grew the pedestal from 112 to 115 mm and added about
0.01 kg. The seat flange adds 0.100 kg in a 263 cm² ring at Z 247–250, and
both figures were confirmed against the built model: the solid ring
computes to 79.0 cm³ (263 cm² at 3 mm), and build-layout.py measures the
driver's clearance to the flange at 17.0 mm, matching the figure this
decision used. The lid's own spigots shortened by 3 mm to run between the
two flanges.

## What stays open

Nothing fastens the lid to its seat, and the pedestal joint has no fastening
scheme either — a lid only gives it a host because the LiDAR rose; neither
is sized. [ADR-0015](0015-petg-fixings-by-what-they-carry.md) gives the lid,
which only locates, M3 heat-set inserts; none is drawn. Closing the top is
what turns the skirt's heat load into a real question: a sealed rise of
30–50 K puts the interior at 55–75°C against PETG's ~80°C softening point.
[ADR-0014](0014-filtered-intake-fan.md) chose a filtered intake fan; none is
designed.
`above_deck()`, the hand-kept helper that tracks what the lid band contains,
is checked only by chassis/checks/audit-lid-band.py, which needs FreeCAD to
run.

See [docs/validation-plan.md](../validation-plan.md) and [chassis/studies/base-lid.md](../../chassis/studies/base-lid.md) for status.
