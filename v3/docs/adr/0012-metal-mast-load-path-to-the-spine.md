# ADR-0012 — The mast's load path is metal all the way to the spine

**Status: accepted by the owner, 2026-09-24. Implemented in v2 and in v3.**
The column stands on the 6061 base plug on deck 1, the four mast bolts go
through the flange, deck 1 and the spine to nuts — on v3 through the
T-shaped spine's pad — and what is left of the PETG foot is a shroud that
carries deck 2 ([chassis plan](../../chassis/design-plan.md), steps 2.1 to
2.3 and v3.4). The margins the plug must reach were set at the
load-path gate on 2026-09-25 and kept by
[ADR-0018](0018-free-standing-design-case-and-held-shove.md): its weakest
link at 3× in the design case and 1.0× under the restrained shove, from any
heading (`decisions.MAST_PLUG_MIN_DESIGN`, `MAST_PLUG_MIN_SHOVE`). On v3
[mast-foot fixing](../../chassis/studies/mast-foot-fixing.md) holds it to
both and names its weakest link. On v2 the
spine was not on the fore-aft path and deck 1 was
([ADR-0017](0017-wall-bounded-design-case-and-6-mm-deck.md),
[base FEA](../../chassis/build/fea-base-v2.md)); on v3 the T-spine's stem
carries the couple back to the drive axle and deck 1 carries it forward to
the casters, which the chassis plan's v3.9 FEA computes. Computed, not
tested.

## Decision

| | |
|---|---|
| `MAST_COLUMN_JOINT` | **the column runs down to deck 1 on a 6061 base plug** |
| `MAST_FOOT_BOLTING` | **through-bolt + nut** |

## Why

**The column joint.** The column carries the whole upper body's overturning
moment: 132.3 N·m at the foot in the design case and 546.9 N·m under the
515 N restrained shove
([mast-foot fixing](../../chassis/studies/mast-foot-fixing.md)). Today it
butts onto the 20 mm cap of a printed foot, and a butt joint is not a moment
connection. The foot's box wall under the shove is 2.6× in plane and 1.4×
across its layers.

Three answers were weighed:

- mirror the column-top plug on the PETG cap — the smallest change, but the
  moment still crosses the printed box;
- a machined or fabricated 6061 foot — a rigid base at Z 250, the heaviest,
  and it needs machining or welding;
- **run the tube down through the foot to a 6061 plug and base flange on
  deck 1** — chosen.

The column-top plug already joins the tube with a spigot inside its bore and
radial M4 cross bolts, and the base plug borrows that detail, not its size.
As drawn at the top — a 60 mm spigot, two bolts bearing at each level — it
caps at 194.3 N·m, and on a 100 mm spigot at 370.9: both below the shove. A
100 mm spigot with four bolts per level, 570.3 N·m, is the first of
[tilt stops](../../chassis/studies/tilt-stops.md)' §6a rows past it. So the
base plug is sized for the design case and the shove in its own right, and
every link from the tube to the spine is 6061.

**The bolts.** The four M6 at X, Y ±45 go through the flange, deck 1 and the
spine to a nut. Tapped, the 6 mm spine is 1.0 × D of engagement: the thread
strips at 1.10× to 1.32× of the 8.16 kN full preload, depending on the
shear-area factor, and the torque would have to stop at 5.4 N·m. With a nut
the bolts take the full preload and hold the shove at 2.69× against
separation. A metal flange needs no sleeve: the clamp path is 6061 from the
head to the nut.

## Consequences

- The column is longer and its base is the deck. The free length the
  [column stiffness](../../chassis/studies/column-stiffness.md) study uses
  grows from 822 mm by roughly the printed foot's height, so its stiffness
  and first mode fall. The old figures assumed a rigid base at Z 250 that the
  butt joint never provided; the new ones describe a base that exists.
- The cross bolts sit where the tube's bending moment is largest, so the
  tube's section through their holes is checked, not assumed.
- The column-top plug's cable way runs straight through it. At the base that
  would point into deck 1 and the spine, so the cables leave the tube through
  a side exit above the flange.
- What is left of the printed foot is a shroud and a cable guide. Deck 2
  rested on the foot's cap and needs a support of its own.
- The mast-foot sleeves are not needed once the flange is metal.
- A nut under the spine is reached from below, with the robot on its side,
  whenever the mast comes off.
- The spine's fore-aft margin, 1.5×, and the restrained push do not change:
  they belong to the spine and still need FEA or a push test
  ([restrained push](../../chassis/studies/restrained-push.md)).

## What stays open

The margins the base plug has to reach in each case, set at the load-path
phase's gate; its spigot depth and its cross bolts' size and count; the
flange's thickness and its prying, which mast-foot-fixing.py re-derives for a
6061 flange; where the cables exit; how the cross bolts are reached during
assembly; and Deck 2's support.
