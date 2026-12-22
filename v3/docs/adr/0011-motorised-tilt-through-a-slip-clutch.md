# ADR-0011 — The head tilts on a geared motor, through a slip clutch

**Status: accepted by the owner, 2026-09-24. Not implemented.** No motor,
gearbox, clutch, bearing or angle sensor is selected, and the CAD still
carries the 0.30 kg `TiltServo` placeholder. Builds on
[ADR-0008](0008-tilt-axis-over-the-column.md), which made the drive
back-drivable, and [ADR-0010](0010-tilt-range-and-stops-on-the-plate.md),
which put the stops on the plate.

## Decision

| | |
|---|---|
| `TILT_DRIVE` | **a geared motor** |
| `TILT_COMMAND` | **software** — the camera decides, through ROS 2 |
| `TILT_DRIVE_PROTECTION` | **a slip clutch** between the gearbox and the head |
| `TILT_ANGLE_SENSOR` | **on the head's side of the clutch** |

## Why

**The robot tilts its own head.** The owner wants the angle set by software
on a decision from the camera, not by a hand at the robot. The tilt is the
only moving joint above the wheels, and it is what let the 300 mm lift go:
the −20…+10° range reaches a seated face at −17° and a standing one at +9°
(`params.HEAD_TILT`). A head set by hand gives a remote caller one fixed
angle.

The alternative was a friction pivot set by hand. It needs no drive and no
wiring across the axis, would save most of the 0.30 kg placeholder at
Z 1200, and gives by itself under a shove. It was not chosen because it loses
the remote tilt.

**The drive stays back-drivable.** A 515 N shove on the head's edge is
54.1 N·m about the axis ([tilt stops](../../chassis/studies/tilt-stops.md)).
A small geared motor is not built to be driven backwards by that, so a slip
clutch between the gearbox and the head caps what the gears ever see. It has
to hold more than the head needs, plus what moving the head asks, and slip
well below what the gearbox takes. What the head needs is small: ADR-0008 put
it at 0.045–0.097 N·m about the column axis over its earlier −25…+15° range,
and no script yet computes it for the current range. When the clutch slips,
the head turns to the stops ADR-0010 put on the plate, which is the behaviour
ADR-0008 chose.

The owner weighed two other drives. A direct-drive gimbal motor has no
gearbox to strip, but holds the head only while powered. A geared servo with
no clutch is the simplest, but its gearbox takes the whole shove, which
reverses ADR-0008.

## Consequences

- The angle sensor reads the head, not the motor, so a slip cannot lose the
  angle.
- The motor, gearbox, clutch, bearing and angle sensor are bought parts, to
  be selected, not bought, in the head phase of the
  [chassis plan](../../chassis/design-plan.md) — after the holding torque
  about the column axis is computed, because the clutch's setting depends on
  it. The fork carries them, and the motor's cable crosses the axis with a
  service loop.
- The 0.30 kg placeholder is replaced by the selected parts' filed masses.
  The head is where mass costs most, so the selection is weighed as well as
  sized.
- Mechanically the drive has to accept a position command and report its
  angle. The ROS 2 node and the camera logic are software, outside the
  mechanical phases.
- The slip torque is a setting to choose and then to test.

## What stays open

Which motor, gearbox, clutch, bearing and sensor; the slip torque; the
holding torque about the column axis, which
[tilt yoke](../../chassis/studies/tilt-yoke.md) still computes about the
rear-bracket axis ADR-0008 replaced; and the end stops' metal load path,
which ADR-0010 left undesigned.
