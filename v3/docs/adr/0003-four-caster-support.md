# Four swivel casters, reversing the two-caster preference

**Status: accepted, 2026-09-16, by the owner; superseded by
[ADR-0030](0030-two-motors-at-the-rear-two-casters-in-front.md),
2026-10-07,** which keeps the front pair and puts the drive motors at the
rear. The stations this was scored on, +265 / −200 / ±205, left no caster
mount on the deck, so v2's frozen CAD carries the four as an assumed stem
version, the front pair at +215, Y ±170 and the rear pair at −180, Y ±103
([ADR-0022](0022-rear-casters-in-so-a-wall-meets-the-lid.md)); v3's CAD
carries the front pair alone since the chassis plan's step v3.4
([chassis/studies/base-envelope.md](../../chassis/studies/base-envelope.md),
[docs/current-baseline.md](../current-baseline.md)).

## Decision

Use **four swivel casters** with the two ZLLG65ASM250-4096 V2.0 drive motors,
replacing an earlier two-caster preference. This changes support geometry
only: motor selection, driver, 8S pack, no-arm scope and the
[ADR-0002](0002-warm-simple-exterior.md) exterior are unaffected.

## Why

Support margin is the smallest distance from the CG to a supporting edge of
the contact hull, minimised over every caster heading — a swivel caster's
contact trails its pivot by about 40 mm and can sit anywhere on that circle.
All figures below are computed, from assigned model masses, on the
2026-09-16 run this decision was made on; none are measured and no CAD had
been migrated yet.

| Configuration | Worst margin | CG | Tip angle |
|---|---:|---:|---:|
| Four casters, front +265 / rear −200, Y ±205 | 160.00 mm | 277.000 | **30.01°** |
| Two casters, front +265 / rear −200 | 117.32 mm | 287.553 | **22.20°** |
| Two casters, ±220 centreline | 125.34 mm | 287.553 | **23.55°** |

Against a **27° comparison target** carried from the earlier two-caster plan,
both two-caster layouts fail by 3–5°, and no caster position fixes it: as the
casters move outward the margin approaches the half-track, 190 mm, which is
only 33.46° at Z 287.6 and is reached at infinite reach. Lowering the CG does
not rescue it either — two casters at ±220 would need CG ≤ 246 mm, and the
reduction actually modelled (relocating the mini PC and speaker downward)
only reaches 258.5 mm.

Four casters also keep the CG lower: dropping two casters takes mass from
below the CG, so the CG **rises** even though total mass falls — 26.8 kg at
Z 277.000 with four casters becomes 25.5 kg at Z 287.553 with two, because
the motors are not lightened by it either.

Two independent methods — a closed-form support-function bound and a
brute-force convex-hull sweep on a 900-step grid — agreed to within 0.01 mm
on all three layouts. The worst heading for the four-caster layout is a
straight backward tip at 180°, needing 5.67 m/s² against the 0.5 m/s² design
acceleration — an 11.3× margin — with the demand on the steepest 1:12 ramp at
7.66° against 30.01° available. Fore/aft-only checks are not sufficient for a
swivelling contact: a rear-pivot move that was considered and rejected had
its worst heading near 41°, not 0° or 180°.

## Consequences

- Four casters is more hardware than two: four mounting points instead of
  two, and four sets of fixings.
- Whether the tyres slip before the robot tips depends on the drive wheels'
  share of the weight, which is statically indeterminate. The bound that
  actually protects the robot is **commanded acceleration**, which has to be
  enforced in software rather than relied on as a physical limit — the
  motors can deliver far more than the design acceleration.
- The rear caster's X position was considered for a further move, to
  increase margin further, and **was not made**: moving it out to −230 would
  grow the deck past its rear edge to clear the swivel housing.

## What stays open

Caster model, loaded height, trail, sweep, mass and rating; measured mass and
CG after CAD migration; contact loading and traction on real carpet; braking,
turning and push cases rather than a static lateral tip angle alone. The
drive-wheel load share needed to confirm the acceleration cap is not
measured. Selection is not purchase or manufacturing approval. Where the
four casters actually mount on the deck is tracked separately in
[docs/current-baseline.md](../current-baseline.md) and [chassis/studies/base-envelope.md](../../chassis/studies/base-envelope.md); it does not
reopen the count decided here.
