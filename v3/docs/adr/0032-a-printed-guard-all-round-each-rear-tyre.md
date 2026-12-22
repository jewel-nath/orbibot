# ADR-0032 — A printed guard all round each rear tyre, held to a gap rule now and a guarding standard before the build

**Status: decided by the owner, 2026-10-08. Drawn in v3's CAD** at the
[chassis plan](../../chassis/design-plan.md)'s step v3.5, computed, not built
([build layout](../../chassis/build/build-layout-v3.md)), and
[shell fixing](../../chassis/studies/shell-fixing.md) computes what holds it.
It gives the fixed printed guard that
[ADR-0031](0031-tilt-stop-protector-peak-current-and-t-spine.md) asked for at
each rear well.
[ADR-0035](0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md) trims each guard
inside the outline at its back and round the rear corner and keeps it
printed and replaceable, and
[restrained push](../../chassis/studies/restrained-push.md) carries a wall
behind and a skirting board onto it. Computed, not tested.

## Context

ADR-0031 cut each rear well from the tyre's section, open to the side. Step
v3.5's design survey found three places where the turning tyre runs into a
fixed edge and the gap closes to 4–9 mm, each within a finger's reach from
outside:

1. **Driving forward**, the back of the tyre runs up into deck 1's edge
   behind the well: 4.00 mm with the axle at the top of its slot, 8.69 mm at
   the bottom.
2. **Reversing**, the front of the tyre runs up into the well's front edge,
   with the same gaps. The well is open to the side, so the side reaches it
   as well as the underside.
3. **The tyre's outer edge** passes the rear corner panel's foot flange at
   4.44 / 9.32 mm, reachable from the side under the skirt.

The rear corner panels stood on one foot bolt each, because the bolt placer
read the wells' corners as sharp. Read with their radius, each panel stands
on two, both behind its well. About half of each panel's foot still spans
169 mm over the well with no deck under it, held by the keyed lid
([ADR-0020](0020-structural-lid-and-skirt-load.md),
[ADR-0029](0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)). v2's skirt
FEA held runs that long only with the lid's keys bearing.

No guarding standard is filed in this repo. The one clearance on file,
`decisions.WHEEL_GAP_MIN`, keeps the tyre from rubbing; it is not a finger
figure.

After the first choice below, two reviews of the drawn guard found it could
not be built as shown. The motor has an end cover reaching 12.6 mm past the
tyre's outer face, on its vendor drawing and STEP but never drawn in the
CAD, and it ran through the guard's outboard wall. A 12 mm slot between that
wall and the skirt's foot also let a finger down to the tyre's gaps at deck
1's edges, above the deck.

A recheck of the solid band found the same gaps still within reach from
below. Inboard of each tyre, between the motor and the guard's blocks in
front of and behind it, a strip of each well about 21 mm wide is open from
the floor up through deck 1; it is the base's air inlet. A finger pushed up it reaches
the tyre's gaps at deck 1's edges and at the rear corner panel's foot flange.

## Options the owner was given

Each was shown as true-scale sketches and as renders on the CAD model.

- **(a) A rail and a guard**, one printed part a side: a guard behind the
  tyre, and a rail under the rear corner panel's foot over the well carrying
  three more skirt bolts. 0.18 kg a side. A deeper band shows under the
  skirt round the corner. As drawn it leaves the reversing gap open.
- **(b) A guard behind the tyre only**, 0.03 kg a side. It leaves the second
  and third gaps reachable, so it was shown but not offered.
- **(b+) A guard all round**, one printed part a side: a guard behind the
  tyre, a 4 mm wall outboard of it and a guard in front of it. 0.08 kg a
  side. A thin band shows under the skirt over the well. Recommended.

What the guard is held to: a gap rule now and a published standard before the
build (recommended), or a standard chosen before anything is drawn.

Then, with the end cover drawn, the guard's shape, again as renders:
- **A solid band**: the guard fills from 4 mm off the tyre out to the skirt
  wall under the skirt's foot, with a pocket 4 mm round the end cover. A
  plain band shows under the skirt over the well. Simplest to print and
  stiffest. Recommended.
- **A lighter shape**: a thin inner wall bending round the cover under a thin
  top ledge, open below. Closer to (b+)'s look, the same mass at the infill
  the band is printed at, and a fussier print.

Then, for the strip open from below, in words with the recheck's computed
gaps:
- **Close it**: each block's face over the strip stands `WHEEL_GAP_MIN` off
  the motor instead of off the tyre. It closes much of the inlet left, so
  the base runs hotter and the fan's outlet narrows again.
- **Keep the band as drawn and state the gaps**: the gaps up the strip join
  the ones reached past the guard, and the guarding-standard check covers
  them all; closing the strip is the fix if that check fails. Recommended.
  The owner answered "yes - continue" to the report that recommended it,
  taken as this choice.

## Decision

**(b+): one printed guard a side, all round the tyre, as a solid band.**
- Behind, outboard of and in front of each drive tyre it stands
  `WHEEL_GAP_MIN` off the swept envelope of the tyre and its end cover at
  both ends of the dropout's slot.
- Outboard it fills out to the skirt wall, its top just under the skirt's
  foot, so no slot opens between them.
- It is printed in PETG on the owner's P2S, in the skirt's colour, with
  partial infill.
- It slides in from the side under deck 1 with the wheel on, and screws down
  through deck 1 into M3 brass heat-set inserts: a joint that only locates a
  part, as [ADR-0015](0015-petg-fixings-by-what-they-carry.md) fixes one.
- It stays above the plane the floor takes when the robot tips over
  backward, with the tyre's rolling radius taken an assumed 3 mm under the
  drawing's, for its tolerance, squash and wear, so deck 1's rear edge still
  lands first.
- The strip of each well inboard of the tyre stays open from below, as the
  base's air inlet.

**A gap rule now, a guarding standard before the build.** v3.5 is drawn so
that, at the drawing's nominal tyre, no gap between the turning tyre or
motor and a fixed edge within a finger's reach, past the guard or up the
strip, closes below `WHEEL_GAP_MIN`. The tyre's narrowest are 4 mm with the
axle at the top of its slot. Set lower, they are wider, up to about 12 mm,
and taper as the tyre turns into them. Up the strip, the motor's inboard end
also turns past deck 1's inner well edge, about 9 mm off it at its nearest.
Before anything is built, the guards are checked against a published
guarding standard, every one of these gaps included, as listed in the
[validation plan](../validation-plan.md).
A delivered motor is measured first, since the drawing's tolerance on the
tyre narrows the least gap to about 3 mm.

**The rear corners' foot over the wells stays on the lid.** No rail is added
now. The v3.9 skirt FEA checks the run, and if it fails, the same part grows
option (a)'s rail.

## Consequences

- Each guard's mass sits behind the robot's CG, so it takes a little of the
  CG's lead over the drive axle; the mass chain recomputes it.
- Four M3 countersunk screws a side, flush in deck 1; deck 1 gains their
  holes.
- Each guard closes the part of the air inlet the wells gave the base under
  the skirt's foot; `skirt-thermal` recomputes the rise.
- Servicing a motor: the lid plate, the skirt panel and the guard's four
  screws come off, the guard slides out sideways, and the motor follows as
  before.
- `decisions.REAR_GUARD_ALL_ROUND` and `decisions.GUARD_STANDARD_BEFORE_BUILD`
  carry the decision.

## What stays open

- Which guarding standard applies, and whether these gaps, 4–12 mm at the
  tyre and tapering, about 9 mm at the inboard end, reached past the guard
  and up the strip, meet it. If not, the strip inboard of each tyre is
  closed.
- Whether the run over each well holds on the lid: the v3.9 skirt FEA.
