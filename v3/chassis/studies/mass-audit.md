# Mass audit — can each modelled mass be true?

`python chassis/studies/mass-audit.py` — reads the model's
`model-volumes.json`, no CAD. It asks one question a mass cannot argue with: a part cannot weigh more
than its own volume times the density of the material it is made of. Every
figure is computed, not weighed.

## What it tests

- **Printed parts** — the skirt panels, lid plates, mast-cover segments and
  channel, mast shroud, LiDAR pedestal, deck 2, head shell, tilt fork and rear
  guards, and the pack's tray, the PC's frame and the pads over both —
  against solid PETG, 1.27 g/cm³.
- **Metal parts** — each against its own material, in both directions: not
  heavier than solid, and not implausibly light. The column tube, its base and
  top plugs, deck 1, the spine, dropouts, tie brackets, axle spacers, the LiDAR
  adapter plate, the D435's bracket and tongue, the hold-downs' trays, shelf
  plate, bars, posts and spacers and the driver's upright, and the fork, skirt,
  lid, LiDAR, pedestal, D435 and mast shroud sleeves are 6061-T6, 2.70 g/cm³.
  The column's rivnuts are steel, 7.85 g/cm³, and the mast shroud's and the
  rear guards' heat-set inserts brass, 8.50 g/cm³.
- **Fasteners** — every bolt, screw, washer and nut the build draws — against
  steel, 7.85 g/cm³: not heavier than solid.
- **Bought parts** have no single density, so only an implausible one is
  flagged: anything denser than the script's `IMPLAUSIBLE_DENSITY` threshold.

The masses come from `part_mass.py`'s rule applied to each part's own volume,
so printed, metal and fastener parts pass by construction; the audit is the
check that the rule and the model still agree. `model-volumes.json` rounds each
mass to 0.1 g and each volume to 0.01 cm³, so the audit allows a part a per cent
over its material, and 0.05 g more, half the rounding step, which a screw of a
gram or two needs.

## What it finds

**No part** carries mass that cannot exist, and no metal part is too light
for its material.

One printed part is printed solid, at 100 % infill, so the rule weighs it
as solid PETG and it stands **on** the limit rather than under it, inside
the rounding allowance:

| part | mass | volume | density | |
|---|---:|---:|---:|---|
| TiltFork | 0.588 kg | 463.1 cm³ | 1.27 g/cm³ | the head hangs off two printed arms |

The rear guards
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md))
print at 30 % infill, 0.081 kg each, so they stand under the limit
([print plan](print-plan.md)).

Three bought parts are implausible:

| part | mass | volume | density |
|---|---:|---:|---:|
| HeadCamera | 0.150 kg | 8.8 cm³ | 17.05 g/cm³ |
| CasterSwivel, each of the front pair | 0.450 kg | 52.9 cm³ | 8.50 g/cm³ |

**The head camera** is denser than lead. It is an assigned placeholder; the
what-if below substitutes an assumed figure for it.

⚠️ **The caster swivels** are heavier than solid steel of their own volume.
Their 0.45 kg is the placeholder's split, carried onto the smaller body of the
**ASSUMED** stem version, whose drawing gives no mass; the figure is on the
heavy side. The what-if does not replace it.

One part is listed rather than tested, because its modelled volume and mass
describe different things:

| part | why |
|---|---|
| Bumper | a sprung assembly, not a solid printed part |

## The what-if

| | mass | CG Z | CG X | rear margin | tip |
|---|---:|---:|---:|---:|---:|
| as modelled | 28.651 kg | 247.7 mm | −36.7 mm | 143.30 mm | 30.05° |
| capped | 28.541 kg | 243.7 mm | −36.9 mm | 143.11 mm | 30.42° |

The support's rear edge is the drive axle, X −180
(`params.REAR_SUPPORT_X`), so the rear margin is the CG's lead over it, the
nose rule's d. Capping replaces only the head camera's mass, so the robot
barely moves. It
is a what-if, not a corrected mass. [Deck 1 packing](deck1-packing.md) moves
nothing, so the capped robot is also the packed one.

## What it does not cover

- A bought part's real mass: only an implausible density is caught.
- Whether a printed part's walls and infill are right — that is the
  [print plan](print-plan.md).
- Anything the model does not carry, such as cables. The fasteners are drawn
  and carried as solid steel where they stand, a shank at its full diameter,
  which overstates a thread a little; the [fastener scheme](fastener-scheme.md)
  sums them. A product's own fasteners — the motor's axle nuts, the caster
  stems, the LiDAR's screws — are in that product's mass.
