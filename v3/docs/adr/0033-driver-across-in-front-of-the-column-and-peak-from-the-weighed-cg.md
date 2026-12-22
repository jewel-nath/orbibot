# ADR-0033 — The driver turned across in front of the column, and the peak current set from the weighed CG

**Status: decided by the owner, 2026-10-09. Drawn in v3's CAD** at the
[chassis plan](../../chassis/design-plan.md)'s step v3.6, computed, not built
([build layout](../../chassis/build/build-layout-v3.md)). It amends
[ADR-0031](0031-tilt-stop-protector-peak-current-and-t-spine.md)'s peak
current: 12.9 A becomes the most a drive channel is set to, and the setting
follows the built robot's weighed CG. No register is written to any driver.

## Context

Each hub motor's cable is 600 ± 50 mm on the vendor's drawing, leaving the
hollow shaft's inboard end and splitting into a phase plug and an encoder
plug. The drawing does not say where the 600 mm is measured from. The
driver takes one channel at each short end. At v3's driver station, along X
at the front of deck 1, the left motor's cable reaches the driver's rear end
with room to spare. The right motor's has to reach the driver's front end,
about 735–785 mm away with the bends and slack it needs, and that plug would
face the skirt's front wall 16.6 mm away.

The plan made the battery pack the lever that trims the built CG to the
nose rule. A survey for step v3.6 found the pack's tray can move forward only
about 1 mm of lead before the column's base plug stops it, and about 3.5 mm
back, while the built robot's CG could land several millimetres of lead
either side of the model's, more on the short side, since many of its masses
are still assumed. The nose rule binds facing up the 1:12 ramp; the 20 mm
cable protector's pose needs less.

The nose rule is a moment against both motors' peak torque. Each 0.1 A of
peak current is worth roughly 0.8 to 1.4 mm of the lead it asks, since the
motor's torque per amp of driver current is not measured: the motor's
drawing gives 1.0 N·m/A, the repo's working figure is 1.27, and the driver's
current convention could put it higher. The rear-drive study crossed the
protector with the motors capped at 10.55 N·m.

## Options the owner was given

Each was shown as a true-scale plan and a chart of the lead.

- **The driver:** turned across the robot in front of the column, each end
  facing its own motor (recommended); or kept at the front, with a longer
  lead or an extension for the right motor from the supplier and the driver
  slid back 40–60 mm to clear the wall.
- **If the weighed CG sits too far back:** lower the peak current
  (recommended); add front ballast, which at the margin of the time 0.19 kg
  recovered in full; or accept a smaller margin.

## Decision

1. **The driver turns across the robot**, in the band of deck 1 between the
   column's base plug and the mini PC and power block, each end facing its
   own motor, so that both motors' cables reach it without an extension if
   the vendor's 600 mm runs from the shaft's end. Measured from the motor's
   inboard face, both would be short
   ([motor leads](../../chassis/studies/motor-leads.md)), and the extension
   or longer lead this option set aside would come back. It takes a new
   bracket, and the column's cables route round its ends.
2. **The pack stays at its station on tapped rows.** The rows move it back,
   giving lead away, if the built CG leads by more than the rule needs; with
   the busbar ends assumed, no row ahead of the station holds the pack
   ([deck 1 packing](../../chassis/studies/deck1-packing.md)).
3. **The peak current is set from the weighed CG.** If the built robot's CG
   leads the drive axle by less than the nose rule asks at its weighed mass,
   in every named pose, each drive channel's peak current is set lower than
   12.9 A until the rule holds, and the acceleration cap is recomputed from
   the weighed CG. The torque per amp the rule uses is the one measured on
   the bench, not assumed. 12.9 A stays the most a channel is set to.

With the step drawn, the owner chose, 2026-10-09, to keep the driver's top
plugs reached by sliding the driver out, rather than a removable strip of
deck 2 over it, which would have amended
[ADR-0027](0027-deck-2-screwed-to-the-shroud-and-the-shroud-to-the-plug.md);
and to keep the pack's tapped rows, which the v3.9 FEA checks in the T-spine.

## Consequences

- The driver and its bracket move back toward the axle, which takes about
  2 mm of the CG's lead; the mass chain recomputes it.
- The [validation plan](../validation-plan.md) weighs the built robot before
  the drive is set up, finds its CG, measures each motor's stall torque at
  two or three current settings, and sets the peak current from both.
- A lower peak current lowers the torque for climbing; the setting is
  checked against the protector crossing and the ramp it is set for. No
  current setting restores the backward tip if the built CG lands at the
  far end of the assumed masses' spread
  ([caster stability](../../chassis/studies/caster-stability.md)).
- The driver in its new place costs some service and wiring room, which the
  [build layout](../../chassis/build/build-layout-v3.md) records: the base
  plug's front cross bolts are reached only with the driver off; its top
  plugs, under deck 2, are taken as right-angle plugs and are reached by
  sliding the driver out; its supply is taken at one end; and no air path
  round it is checked.
- `decisions.DRIVER_ACROSS_AHEAD_OF_COLUMN` and
  `decisions.PEAK_FROM_WEIGHED_CG` carry the decision; `DRV_PEAK_A_SET`
  stays the upper setting.

## What stays open

- Where the vendor measures the 600 mm from, the cable's bend radius, and
  whether a longer lead can be ordered: questions for the supplier, which
  the owner sends.
