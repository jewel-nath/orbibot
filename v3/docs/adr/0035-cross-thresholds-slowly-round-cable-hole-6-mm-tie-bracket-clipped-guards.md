# ADR-0035 — Cross thresholds slowly, a round cable hole, a 6 mm tie bracket and the rear guards trimmed in

**Status: decided by the owner, 2026-10-13, on the options below. Drawn in
v3's CAD** at the [chassis plan](../../chassis/design-plan.md)'s step v3.8:
the cable window a round hole, the tie brackets the thicker angle, and each
rear guard trimmed inside the outline
([build layout](../../chassis/build/build-layout-v3.md)). The slow crossing
and the slow reversing are requirements on the later software phase; no
software exists. Computed, not tested.

## Context

Step v3.8 put v3's load cases on its own support
([threshold crossing](../../chassis/studies/threshold-crossing.md),
[restrained push](../../chassis/studies/restrained-push.md)). Five results
needed the owner, the last found by the documents review once the first
four were answered:

- **Crossing a 20 mm cable protector at the 0.75 m/s cruise cap fails the
  column in fatigue**
  ([threshold crossing](../../chassis/studies/threshold-crossing.md)). Each
  crossing's strikes throw the base's pitch, and the column rings at its
  first mode, bending its foot. The cable window and the cross-bolt holes
  just under it carry that bending, and on the assumed life the column
  falls far short at the cap. Moving the window, removing it or a 3 mm wall
  each gain little, because the holes, which every option keeps, stand
  close behind the window at their assumed factor of 2.25; were a clamped
  joint to lower it to 1.5 to 2.0, leaving the window out would still reach
  only 0.28 to 0.42×. Only a slower crossing meets the life.
- **A wall behind, one tyre stopped.** Shoved back into a wall at an angle
  with one rear tyre blocked, the upright leg of the tie bracket then drawn
  stood under the shove's 1.0× target by hand, the tabs not yet bearing
  ([restrained push](../../chassis/studies/restrained-push.md)).
- **A wall at a rear corner.** Low down, under deck 1, each printed rear
  guard's corner stood only a printed fit inside the outline, so a wall
  there would bear on its M3 inserts, a locating joint
  ([ADR-0015](0015-petg-fixings-by-what-they-carry.md)).
- **A skirting board** 112 to 130 mm tall meets the rear guards' backs
  before anything else, and their backs cannot move in: the tyre and the
  fall plane leave no room
  ([restrained push](../../chassis/studies/restrained-push.md)).
- **The cross-bar along the pack's rows.** The line of clearance holes
  under the pack's tapped rows crosses the T-spine's cross-bar where each
  tyre's load turns into the stem. By hand its three readings straddle
  both of [ADR-0019](0019-base-plate-targets-and-shove-restraints.md)'s
  targets, 2.81 to 5.94× in the design case and 0.88 to 1.87× under the
  shove: the harshest, the bar alone, under both, and the best, deck 1
  sharing at its bolts, at 3.34× and 1.04×
  ([spine loads](../../chassis/studies/spine-loads.md)).

## Options the owner was given

Each result was shown as a true-scale drawing
(`output/review/v3.8-options/`), with the figures the studies then printed;
the options were put beside them, the recommended first.

- **The column.** The drawings showed the bending at the column's foot as
  the casters leave the protector's crest (`v38-1`), and the column's four
  faces laid flat for each way to cut it (`v38-2`): the column kept, its
  window cut as a round hole and known thresholds crossed slowly
  (recommended); the square window as drawn, crossed slowly; the window
  turned into a side face as a round hole; no window, the cables down a
  bore through the plug; and a 40 × 40 × 3 tube with a side-face round
  hole. Beside them: none comes near the life at the cap, so only a slower
  crossing meets it, whichever is built. The options were crossing known
  thresholds slowly with the round hole (recommended), lowering the whole
  cruise cap, the 3 mm tube with a side-face round hole crossed slowly, or
  changing nothing until the crossing test.
- **The tie bracket**, drawn from behind the left rear wheel under the
  stop's push along the axle (`v38-3`): a 40 × 40 × 6 angle (recommended),
  or leaving the leg to the v3.9 FEA.
- **A wall at a rear corner**, drawn in plan with the wall at an angle
  (`v38-3`): clipping each guard's corner 2 mm inside the outline, so the
  skirt, the lid and deck 1 take the wall first (recommended), or accepting
  the load on the guard and amending
  [ADR-0032](0032-a-printed-guard-all-round-each-rear-tyre.md).
- **A skirting board**, drawn in a side view through a rear guard
  (`v38-4`): keeping the printed guards, proving their inserts by the
  insert test and reversing slowly near walls (recommended); a 6061 back on
  each guard; or accepting that a guard may break.
- **The cross-bar**, drawn in plan with its three readings against both
  targets (`v38-5`): leaving it to the v3.9 base FEA, which models the
  holes with deck 1 bolted on (recommended); or removing the 16 holes
  under the bar, the pack's screws there stopping 1 mm short of it, for
  4.01× and 1.26× on the harshest reading
  ([spine loads](../../chassis/studies/spine-loads.md)).

## Decision

1. **Known thresholds are crossed slowly.** The software phase carries it as
   a requirement, with finding them: the speed is set from the crossing
   test and the v3.9 FEA, not from this step's arithmetic, which gives 0.22
   to 0.25 m/s on the assumed life and is not a limit
   ([threshold crossing](../../chassis/studies/threshold-crossing.md),
   `decisions.SLOW_KNOWN_THRESHOLDS`). The open-floor cruise cap stays
   ADR-0030's.
2. **The column's cable window is a round hole**, as wide as the window was,
   in the same place (`params.COL_WIN_R`, half its width).
3. **Each tie bracket is a 40 × 40 × 6 angle** (`params.TIE_T`).
4. **Each rear guard is trimmed `params.REAR_GUARD_OUTLINE_IN` inside the
   outline**, at its back and round the rear corner, so a wall behind meets
   the skirt, the lid and deck 1 first.
5. **The rear guards stay printed and replaceable.** The insert test, not
   yet run, is to prove their inserts' bearing; the software phase reverses slowly near walls,
   the rear ToF watching (`decisions.REVERSE_SLOWLY_NEAR_WALLS`); a hard
   shove against a skirting board may break one, and the bumper phase
   checks that a broken guard cannot jam its tyre
   (`decisions.REAR_GUARDS_REPLACEABLE`).
6. **The cross-bar along the pack's rows is left to the v3.9 base FEA**,
   which models its holes with deck 1 bolted on; should it read under
   either target, v3.9 brings the owner the fix.

## Consequences

- **A threshold crossed at the cap by mistake costs the column a real share
  of its life**, whatever the window: 4.4 to 9.9 % each on the ADM's design
  curve and 0.22 to 0.33 % on Yahr's 6061-T6 curve, an order and not a
  life ([threshold crossing](../../chassis/studies/threshold-crossing.md)).
  The crossing test, an accelerometer on the head over a protector both
  ways, and the v3.9 FEA's stress at the window and the holes replace the
  hand model's pulse and its stress concentrations.
- **The window's round hole** takes less of the cables' room than the
  square: only a plug whose section's diagonal is 20 mm or less passes it,
  and the cables' route through it is still to be drawn
  ([mast-foot fixing](../../chassis/studies/mast-foot-fixing.md)).
- **The tie bracket's thicker leg would shorten the tie bolts' grip.** The
  build added what the option shown did not: the leg is spot-faced under
  each tie bolt's head down to 5 mm (`params.TIE_SEAT_T`), so the tie bolt
  keeps the length, the grip and the tip it had, its tip still clear of the
  motor's inboard end by `decisions.WHEEL_GAP_MIN`; no stocked length does
  that through the whole leg. The bracket is a stock 40 × 40 × 6 angle,
  if the fabricator stocks it (order plan), with its
  spot-faces machined. By hand its leg holds the stop at one tyre at 1.36×
  at its worst heading, the tabs not bearing
  ([restrained push](../../chassis/studies/restrained-push.md)); the v3.9
  base FEA, with contact, settles its share with the tabs.
- **The motor's axle** carries 366 % of its drawing's maximum load with the
  stop at one tyre and bends at the dropout at 600 MPa, and the stop's push
  across runs along it; nothing filed rates either, nor gives its material
  ([restrained push](../../chassis/studies/restrained-push.md)). The
  order plan asks the vendor.
- **The rear guards** stand clear of a wall at every heading and slot
  setting, 1.77 mm or more inside what of the outline stands flush; over the
  well the skirt's L-corner, with no deck under it, then takes a corner
  wall with the lid, which the v3.9 skirt FEA carries. The trim follows the
  outline along each guard's back as well as round its corner, which the
  drawing of the corner did not show, so straight back each back stands
  2.00 mm inside the rear face at deck 1's underside. A stop at the tyres
  112 mm tall or more meets each guard's front block 13.5 mm before its
  tyre, 2687 N on one guard, past its friction and inside its inserts'
  bearing ([restrained push](../../chassis/studies/restrained-push.md)).
- **Reversing into a skirting board** presses each guard inside its friction
  while the motors push steadily. Struck moving at the cap, the guards stay
  inside their friction only over an even stop of 21.7 mm or more, and
  inside their inserts' bearing over 0.85 mm or more, and nothing measured
  gives the stop's length; held against the board by a stop at the tyres, a
  shove would break one
  ([restrained push](../../chassis/studies/restrained-push.md)). The
  [validation plan](../validation-plan.md)'s insert test settles the
  inserts' bearing in PETG.
- `decisions.py` carries `SLOW_KNOWN_THRESHOLDS`,
  `REVERSE_SLOWLY_NEAR_WALLS` and `REAR_GUARDS_REPLACEABLE`; `params.py`
  `COL_WIN_R`, `TIE_T`, `TIE_SEAT_T` and `REAR_GUARD_OUTLINE_IN`.

## What stays open

- The crossing speed itself, set by the software phase from the crossing
  test; how unknown thresholds are found.
- The speed the robot reverses at near walls.
- The column's real stress at the window and the holes, the v3.9 FEA's,
  and whether the measured swing leaves the cap's crossings a margin.
- The tie bracket's leg and its tabs' share, with contact, in the v3.9 FEA.
- The cross-bar along the pack's rows, against both targets, in the v3.9
  base FEA.
- The rear guards' strength under a skirting board, the insert test's; and
  that a broken guard cannot jam the tyre, the bumper phase's.
