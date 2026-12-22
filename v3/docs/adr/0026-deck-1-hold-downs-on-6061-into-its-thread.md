# ADR-0026 — Deck 1's payload is held by 6061 parts screwed into its thread, the PC and the power block on trays over the stem nuts

**Status: accepted by the owner, 2026-09-29. In params.py and the v2 and
v3 builds** (`decisions.HOLD_DOWNS_6061_INTO_DECK`, `TRAYS_OVER_STEM_NUTS`);
[hold-downs](../../chassis/studies/hold-downs.md) prices it. On v3 the
driver's upright stands across the robot on a foot at each end beside the
base plug's flange, one M4 each ([ADR-0033](0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)),
and deck 1 is tapped for the pack's posts at each of its stations. Computed,
not tested.

## Decision

| | |
|---|---|
| every hold-down | **6061 parts screwed into deck 1's own M4 thread**, as the skirt's feet are, each screw filling the deck's 6 mm and stopping at its underside |
| the driver | bolted flat to a **machined 6061 upright** on its −Y side by its own flange: three M4 into the upright's thread, and the upright's foot, to the rear of the LiDAR's pedestal, by two M4 into the deck |
| the pack | in a **printed PETG tray**, a 3 mm floor that insulates the cells from the deck and lips round them, under **two 6061 bars** on printed pads, each bar's ends screwed down through a 6061 post |
| the power block | on a **3 mm 6061 tray** on four spacers, each screwed through into the deck by a countersunk M4 flush in the tray |
| the mini PC and the control shelf | the PC on a **3 mm 6061 tray** inside a printed frame, and the **shelf plate** over it pressing printed pads onto its top; one long M4 at each of four posts clamps the plate, the tray and their spacers to the deck |
| the front casters' stem nuts | under the PC's tray and the power block's, which clear the nut's room, a washer, a nut and two threads, by at least 1 mm |

## Why

**The stem nuts had nowhere else to go.** Each front caster's M12 nut stands
16.8 mm off the deck's top at (215, ±170): 10 mm into the mini PC's corner
and inside the power block's box. The PC cannot move clear. The LiDAR's
pedestal stands to one side, the wheel well behind, the deck's edge to the
other side, and moving the casters costs front support the forward tip
already lacks. Any stem with a nut on top meets the PC, so the seller's
drawing could change the height, not the answer. Lifting both onto trays
lifts the PC's top 21 mm, and the shelf's band shrinks from 50 mm to Z
204.2–240; the power block keeps its 70 mm and gains the room above the
skirt's foot flange.

**6061 into the deck, not printed cradles.** A printed cradle bolted through
sleeves holds the same loads, but PETG creeps under a standing clamp, so its
bolts lose preload. The deck is already tapped for the skirt's feet and the
pedestal's, and a screw that fills its 6 mm holds full preload.

**The driver takes three screws, not four.** Its flange's holes stand 4.25 mm
in from each end, 13.25 and 78.75 mm from its terminal face; the fourth is
2.8 mm under a connector, where no key reaches, as its STEP shows. No washer
fits under any head: a 9 mm one meets the housing.

## Consequences

- Deck 1 gains 14 M4 tapped holes. The pack's front bar stands clear of the
  spine's rear ears, whose countersunk bolts would take the taps.
- The pack's 0.20 kg assumed tray becomes a drawn printed tray, and the
  shelf's 0.20 kg of brackets and plate becomes the PC's tray, frame, spacers
  and pads and the shelf plate. The power block's tray is inside its 0.90 kg.
  The robot is 27.69 kg, CG Z 246.1 mm, X +15.5 mm.
- 🔴 The forward rigid-wall tip at today's head, which passed by 0.5 mm, is
  1.1 mm short again without the bumper.
- The cells and the PC are captured, not clamped: their pads are printed to
  the measured pack and PC at assembly. The pack's printed lips are the least
  of the hold-downs, at 21 g.
- The PC's and the power block's trays are screwed into the deck, so under
  each the tray is the deck, electrically
  ([deck bonding](../../chassis/studies/deck-bonding.md)).
- The driver goes in before the power block: its screws are turned from the
  side the block stands on. The caster nuts are reached with the trays off.
- Lifted above the foot flange, the power block's corner takes a 130 × 105
  tray at 24 stations, where it took a 120 × 114 at one
  ([power block](../../chassis/studies/power-block.md)); the reserved box is
  still 123 × 105.
