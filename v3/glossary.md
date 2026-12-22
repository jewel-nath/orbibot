# OrbiBot mechanical and sensing language

## Language

**Drive motor**:
The powered wheel actuator that produces wheel torque.
_Avoid_: Calling the motor a motor driver.

**Motor driver**:
The power electronics and servo controller that energizes the drive motors.
_Avoid_: Applying a motor's model suffix to the driver.

**Motor lead**:
The drive motor's own cable, from its hollow shaft to its phase plug and its
signal plug, which go to its own channel's end of the motor driver.
_Avoid_: Calling it a mating cable or an extension; those would be added parts.

**Peak current setting**:
The most current a drive channel is set to deliver, chosen from the built
robot's weighed CG and the motors' torque per amp measured on the bench, so
the nose rule holds, at most 12.9 A.
_Avoid_: Quoting 12.9 A as the setting; it is the ceiling.

**Torque per amp**:
The motor's torque for each amp of the current the driver is set to. Not
measured: the motor's drawing gives 1.0 N·m/A, and 1.27 is a working figure.
_Avoid_: Calling 1.27 the motor's Kt as if it were verified.

**Caster assembly**:
One complete swivel support, including fork and wheel or twin wheels.
_Avoid_: Counting the two tyres of a twin-wheel caster as two caster assemblies.

**Support polygon**:
The ground-plane hull of the contacts actually supporting the robot in a given state.
_Avoid_: Treating shell outline or caster mounting holes as contact points.

**Swept envelope**:
The space occupied by the robot and moving caster parts throughout a manoeuvre.
_Avoid_: Equating this with the stationary shell footprint.

**Fixed navigation camera**:
A navigation camera whose pose is constant during operation; its bracket may be
adjusted during setup and then locked and recalibrated.
_Avoid_: Treating setup adjustability as an unmeasured moving camera joint.

**Cliff warning**:
How far ahead of the front casters' contact patches a front cliff sensor's
axis meets the floor, set by its aim on its printed block and by how the
casters are turned: longest with them trailing, as they do driving forward,
and shortest with them leading, just after a reverse.
_Avoid_: Reading a stopping speed from it; against a simulated stop and an
assumed latency it is arithmetic, not a safe speed.

**Sensing and guarding (bumper band)**:
The band senses a hit when the push drives it back along its corner slides
and the end guides its tails run in, and closes a switch; past the angle
round a corner where friction at its guides and along its face jams it, it
only guards: it stops the hit, and nothing senses it.
_Avoid_: Calling the whole band a sensor; past that angle it is a guard, and
nothing stops a push on an obstacle that yields.

**Rear guard**:
The printed part round each rear drive tyre that closes the side of its well,
so the gaps where the turning tyre and motor run past a fixed edge are reached
only from below: past the guard, or up the strip inboard of the tyre, which
stays open as the base's air inlet. It only locates, stands trimmed inside
the outline so a wall behind meets the skirt, the lid and deck 1 first, and
is printed to be replaced if a hard shove breaks it.
_Avoid_: Calling it a bracket or a bumper; it carries neither the skirt nor
the lid, and a skirting board meets its back first.

**Known threshold**:
A threshold, such as a cable protector, that the robot's map or sensors
know of before it gets there, so it can slow down to cross it. Crossing one
at the cruise cap fails the column's foot in fatigue, by hand on the
assumed life, so known thresholds are crossed slowly, at a speed tests set.
_Avoid_: Reading the crossing speed from arithmetic, or treating an unknown
threshold as free: each one crossed at the cap costs the column a share of
its life.

**In-running gap**:
A gap between a moving surface and a fixed edge that narrows in the direction
the surface moves, so it draws in what enters it.
_Avoid_: Treating every narrow gap as one; a gap that widens the way the surface
moves pushes out.

**Shear point**:
A gap where a moving part's face turns past a fixed edge in its own plane, so
the gap holds its width as it turns rather than narrowing.
_Avoid_: Calling it an in-running gap; it does not taper, and it can still
trap a finger.

**Selected baseline**:
The owner's chosen direction for the next design iteration.
_Avoid_: Using selected to mean purchased, fabricated or validated.
