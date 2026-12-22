# ADR-0031 — Before v3's CAD: a software tilt-stop, the protector as the obstacle, a 12.9 A peak and a T-shaped spine

**Status: decided by the owner, 2026-10-07. Partly drawn:** v3's CAD draws
the T-shaped spine, the 120 mm dropouts with their ±5 mm slot, the wells cut
from the tyre's section and the L-shaped rear corners at the
[chassis plan](../../chassis/design-plan.md)'s step v3.4, and at step v3.5
the fixed printed guard at each rear well
([ADR-0032](0032-a-printed-guard-all-round-each-rear-tyre.md)) and the room
reserved for a rear cliff pair and side windows, and at step v3.7 the
aimable cliff mount it names, a printed block under each front cliff sensor
([ADR-0034](0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)),
computed, not built; no
register is written to any driver, and no software exists. The overhang
case it names runs on the drawn v3 at the chassis plan's step v3.10, which
sets the latest pitch the tilt-stop may act at, a pitch that falls with the
edge's grip, finds a saved robot left
leaning on the edge with little in hand until the drive backs it out, and
finds low and high edges that wedge the robot below any trigger with the
drive pushing on, where a stall stop in software ends the push
([ADR-0036](0036-stop-the-drive-when-it-pushes-without-moving.md), [overhang](../../chassis/sim/overhang.md)). [ADR-0033](0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)
makes its 12.9 A the most a channel is set to, the setting following the
built robot's weighed CG and the bench-measured torque per amp. Decision
3's "12.9 A gives its rated 18 N·m" with Kt 10 % high holds only at the
repo's working Kt, 1.27 N·m/A: the motor's torque per amp of driver current
is unmeasured, its drawing giving 1.0 N·m/A and the driver's current
convention possibly more, so the nose rule is computed across the range
([caster stability](../../chassis/studies/caster-stability.md)). This
record amends [ADR-0030](0030-two-motors-at-the-rear-two-casters-in-front.md)'s
crossing claim and nose rule, sets the overload factor that
[ADR-0006](0006-8s-pack-capped-driver-post-fuse.md) left open, and answers
the v3.3 gate of the [chassis plan](../../chassis/design-plan.md). Computed,
not tested. The threshold-crossing load case it asks for is computed at
step v3.8 ([threshold crossing](../../chassis/studies/threshold-crossing.md)):
crossing the protector at the cruise cap fails the column's foot in fatigue
by hand, on the assumed life, so known thresholds are crossed slowly
([ADR-0035](0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).

## Context

Before v3's CAD started, eight reviews of layout B, each checked by a second
reviewer trying to refute it, reproduced ADR-0030's figures and found no
simple layout that beats it: front drive, three wheels, a pivoting caster
beam and larger casters each lose on the owner's constraints. They found four
things to settle first. Their sim runs and hand calculations are not in the
repo yet; the chassis plan's v3.10 step puts the overhang case into
`chassis/sim/`.

1. **B can drive itself over backward.** Its drive axle is the edge it tips
   back over, so as its nose lifts its tyres keep their load and their grip.
   When its mast meets a desk's front edge, about 715 mm up, and the drive
   keeps pushing, about 62 N at the edge tips it, 4.8 N·m a motor, and its
   tyres can push 219 N. In the sim it went over at overhangs from about
   550 to 1000 mm up and at shelves level with the head, at 0.2 and
   0.75 m/s, at full and capped torque, and with the edge square or at
   30–60°. No current limit, CG or axle move stops it. v2 cannot do it: it
   pivots on its rear casters, its drive wheels lift and the push stops, so
   it rocks 2.2° at most. None of ADR-0030's guards covers the case, because
   the robot supplies the push.
2. **The 20 mm crossing.** Over the bevelled cable protector B has margin: at
   0.2 m/s it is first held at 31 mm forward and 33 mm in reverse, and it
   crosses 20 mm down to a drive-tyre grip of 0.55. Over a square 20 mm edge
   from a creep it rests on the assumed grip of 0.8, since a drive tyre needs
   0.83 to climb such an edge on its own
   ([motor test](../../chassis/sim/motor-torque.md)).
3. **The nose rule's torque is not a hard limit.** ADR-0030 keeps the CG
   132 mm ahead of the axle so that two motors at their rated 18 N·m peak
   cannot lift the nose with a wheel wedged. At ADR-0006's 10.4 A rating the
   driver's default 200 % overload gives each motor 26.42 N·m for 3 s.
4. **How the rear axle is carried.** Under a held side shove the whole couple
   reaches the floor through the wheel pair, 180 mm behind the mast's base
   plug. Carried by deck 1 alone it is at about 1.07–1.13× far-field; a plug
   plate with a separate cross-bar at about 1.23×; a T-shaped spine about
   200 mm wide at about 2.0–2.4× (plate model, each wheel held at a point).

## Options the owner was given

- **The backward tip:** a fixed anti-tip skid under the rear, with a tilt-stop
  and a stall check written into the software requirements (recommended);
  the skid alone; a software tilt-stop alone; neither.
- **The obstacle:** the bevelled cable protector (recommended), or square
  20 mm edges from a creep as well.
- **The peak current:** 12.9 A (recommended), 13.6 A, 14.5 A, or the
  default overload.
- **The axle's carrier:** a T-shaped spine about 200 mm wide (recommended), a
  plug plate and a cross-bar, or deck 1 alone.

## Decision

1. **No anti-tip skid: a software tilt-stop.** The later software phase
   carries it as a requirement. The base IMU's pitch, past a limit that phase
   sets, makes the drive brake, not merely release, and a push that makes no
   progress stops the drive. In the review's sim a braking stop held B at
   15–18°, and a stop that only released the motors let it reach 22.7°,
   against its 30.5° tip. No software work starts now.
2. **The 20 mm obstacle is the bevelled cable protector** that
   `params.STEP_MM` names. A square 20 mm edge taken from a creep is
   unproven until the built robot is tested.
3. **Each drive channel's peak current is 12.9 A:** `2015h`, the maximum
   current, at 12.9 A, and `2012h`, the overload factor, at 124 % of
   ADR-0006's 10.4 A rating in `2014h`. With the motor's Kt 10 % high,
   12.9 A gives its rated 18 N·m. The nose rule becomes a moment:
   m g d ≥ 2 × I_peak × Kt × 1.1, checked at v3's own mass on the level, in
   the 20 mm step pose and facing up a 1:12 ramp, where B's ratios are about
   1.12, 1.05 and 1.02.
4. **The rear axle hangs from one T-shaped spine:** a laser-cut 6 mm 6061
   plate with a pad under the base plug, a stem about 200 mm wide, and a
   cross-bar at X −240 to −120 that keeps v2's dropout tabs, tie brackets and
   deck bolts. It weighs about 1.11 kg against v2's 0.86 kg spine; the
   v3.9 FEA sets its final size.

## Consequences

- **The desk case stays open until the tilt-stop is built and tested.** B
  has no passive protection, and its LiDAR scans below a desk top, so until
  then only navigation keeping clear of overhangs stands between B and the
  fall. The [validation plan](../validation-plan.md) tests the stop at a
  desk edge.
- **ADR-0030 reads for the protector**, and its 132 mm rule is checked as
  the moment rule above. **ADR-0006's open overload factor is set**; a
  locked-wheel bench test confirms the driver clamps the current at 12.9 A,
  since no filed document says whether `2012h` applies to the configured
  rating or the hardware's 15 A.
- **`decisions.py` takes these values after v2 is frozen**, so v2's snapshot
  stays v2's.
- **The chassis plan's v3 migration carries the review's other
  requirements:** 120 mm wide dropouts for the strike of reversing over a
  step, a ±5 mm dropout slot so the rear edge stays at X −280, wells drawn
  from the tyre's section with a true 4 mm gap and open to the side, an
  L-shaped split of the rear skirt and lid, a fixed printed guard at each
  rear well's nip, an aimable cliff mount, room reserved for rear cliff and
  side sensors, a threshold-crossing load case with a fatigue check at the
  column's cable window, and v2's frame kept with the axle's station as one
  shared parameter.
