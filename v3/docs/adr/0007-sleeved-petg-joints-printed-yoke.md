# ADR-0007 — PETG joints get a sleeve, and the tilt yoke is printed

**Status: accepted, 2026-09-22.** The sleeve scheme and the printed yoke are
the current design: [docs/current-baseline.md](../current-baseline.md) and [chassis/design-plan.md](../../chassis/design-plan.md) both
carry a 6061 sleeve as the PETG joint scheme, and the tilt fork (the yoke,
once designed) as a printed part. No part is drawn, selected or bought under
this record itself.

## Decision

| | |
|---|---|
| `SHELL_FIX_SCHEME` | **6061 sleeve** — a compression limiter through the plastic |
| `SHELL_FIX_BLIND_METAL` | **rivnut**, where a sleeve has no far side to reach |
| `YOKE_MATERIAL` | **PETG** — the tilt yoke is printed, not machined |

## Why

No bolt size taps a PETG shell wall at a usable preload: M6 is 13.3× short
of a full preload in 2.5 mm PETG, and a heat-set insert does not improve
with bolt size, since its length scales with the bolt (0.34–0.38× across
M3–M6, a spread of only 0.04). A blind insert joint lives at about a quarter
of a class 8.8 bolt's proof load, and PETG's creep takes the *sustained*
figure to roughly a third of that again — about 8%.

The mast foot already solved this exact problem: a 12 × 6.6 × 14 mm 6061
sleeve through each boss puts the bolt head, washer and sleeve on metal,
with the PETG beside the load path rather than in it, at 2.6× under the
6061 yield at a *full* preload. Taking the same scheme everywhere makes it
one scheme instead of two.

A sleeve needs a nut on the far side, so the joint must be reachable from
both sides, and it puts a fastener head on the outside of a shell whose
appearance ADR-0002 approved for look only — this decision accepts visible
heads on those surfaces as the cost of full preload, rather than a blind
insert's clean surface at a quarter the strength.

The yoke is printed because it is the cheaper, more repairable choice, keeps
the head interface a printed part as ADR-0002's modular construction wants,
and is explicitly the interface a future, larger head has to match —
reprinting one part is the point of it.

## Consequences

Of the three joints above the skirt, only one is a clean through-joint that
lands on metal both sides: the fork's joint to the 6061 top plug at the
column top, which [ADR-0008](0008-tilt-axis-over-the-column.md) gives a full
preload directly. The mast cover's joint to the column is blind into
metal — a closed tube has no inside to reach — so it takes a rivnut instead,
also at full preload; the sleeve scheme changes nothing there. The head
shell's joint to the yoke cannot be answered with a bolt at all: the head
turns on the fork, so what joins them is a bearing, and none is selected —
the 3 mm gap there is running clearance, not a missing fastener.

Printing the yoke commits its geometry to chassis/part_mass.py's wall and
infill rules rather than a machined part's near-solid mass, which matters
most because the yoke sits at Z 1150, where the column and head are 21% of
the robot's mass but 58% of its overturning moment.

## What stays open

The mast cover's segment-to-segment seams and its cable channel carry no
structural load, so this decision does not size them;
[ADR-0015](0015-petg-fixings-by-what-they-carry.md) gives such locating
joints M3 heat-set inserts, and nothing yet holds a segment on
([chassis/design-plan.md](../../chassis/design-plan.md)). The head-shell-to-yoke
bearing is unselected. PETG in bearing under a steel shank, the mechanism
the sleeved and rivnutted joints both still rely on for shear, is untested
anywhere in this project. Where the visible fastener heads land on the
exterior is not designed.

See [docs/validation-plan.md](../validation-plan.md) and [components.md](../../components.md) for status.
