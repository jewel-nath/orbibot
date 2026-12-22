# ADR-0015 — A joint into PETG is fastened by what it carries

**Status: accepted by the owner, 2026-09-24. Extends
[ADR-0007](0007-sleeved-petg-joints-printed-yoke.md). In part implemented.**
The fork's, the skirt's feet's, the lid's and the LiDAR mount's sleeves are
drawn, and so are the mast cover's rivnuts and the M3 inserts under deck 2
and in the rear guards
([ADR-0032](0032-a-printed-guard-all-round-each-rear-tyre.md)); no insert is
tested, so the torque stays provisional. The lid's joints to
the skirt are clamped, since the lid ties the panels' top edges
([ADR-0020](0020-structural-lid-and-skirt-load.md)), and the cable channel
has no joint of its own: the cover's screws hold it
([ADR-0025](0025-closed-mast-cover-on-screws-through-the-channel.md)).

## Decision

| | |
|---|---|
| `PETG_FIX_CLAMPED` | a joint that carries a clamp: **ADR-0007's 6061 sleeve**, with a nut or a rivnut at the far end |
| `PETG_FIX_UNCLAMPED` | a PETG-to-PETG joint that only locates a part: **an M3 brass heat-set insert** |
| `INSERT_M3_TORQUE_MAX_NM` | **0.2 N·m**, provisional until the insert coupon |

## Why

ADR-0007 sleeved PETG joints because no bolt taps a shell wall at a usable
preload, and an insert holds about a quarter of proof — a third of that once
the plastic creeps. That reasoning is about joints that carry a clamp. Some
of v2's joints only locate a cosmetic part: a lid plate on its seat, the
cable channel on the mast cover, a sensor cover. A sleeve and a nut there buy
a preload nothing asks for, and cost a far side to reach and a visible head.
A mast-cover segment is neither kind: its thread is a rivnut in the column,
as ADR-0007 set, and the PETG only takes the screw's head.

An M3 insert strips near 697 N at first tightening — about 0.42 N·m of
torque — and holds about 232 N once the plastic has crept, about 0.14 N·m
([insert test](../../chassis/studies/insert-test.md)). The owner set the
provisional torque at 0.2 N·m, half the strip torque: the rule the
tapped-spine option in [mast-foot fixing](../../chassis/studies/mast-foot-fixing.md)
used. A printed part of a few hundred grams asks for far less.

The alternatives were sleeves with captive nuts everywhere — full preload
everywhere, more parts, and every joint still needs a far side — and inserts
everywhere, which would reverse ADR-0007 for the joints that carry a clamp.

## Consequences

- Every joint is classed as clamped or locating, joint by joint, when the
  fixings are drawn. A clamped joint gets a sleeve and a metal clamp path; a
  locating joint gets an insert and the 0.2 N·m limit, a precision driver's
  figure. A lid that ties the side panels' top edges over the wheel wells,
  which [skirt loads](../../chassis/studies/skirt-loads.md) prices, would be
  clamped.
- 0.2 N·m is still above what the insert holds once crept, so the coupon
  keeps all three of insert-test.md's tests: tighten to failure, pull out,
  and hold under load for creep, at M3, printed in the orientation the parts
  are printed in.
- PETG in bearing under a steel shank, which both kinds rely on for shear, is
  still untested.

## What stays open

The insert part and its boss; the coupon's result, which replaces the
provisional torque; and each joint's class, which the
[fastener scheme](../../chassis/studies/fastener-scheme.md) counts from the
model once the fixings are drawn.
