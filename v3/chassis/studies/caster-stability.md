# Stability and the acceleration cap

`python chassis/studies/caster-stability.py` — point-contact geometry from
`params.py`, no CAD; the spread of the built CG reads each part's mass and
centroid from the model's print geometry. Everything here is computed,
nothing is measured.

It takes the modelled robot (**28.65 kg**, CG X **−36.70 mm**, CG Z
**247.72 mm**) on v3's support — two drive tyres on the axle at X −180,
which is the support's rear edge, and two front casters at +215, Y ±170, the
ASSUMED stem version, with the assumed 40 mm trail
([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md))
— and asks how far the CG can lean before the robot tips, in every direction
the casters can swivel to. It then audits the forward rigid-wall stop that
[build-layout-v3.md](../build/build-layout-v3.md) checks, from the same
`params.py` arithmetic, and bounds whether any wall can tip the robot over.

## The margins

The CG is the model's, `params.CG_X_MM` in the model's frame, X from the
mast's axis; the drive axle stands 180 mm behind that axis, so the backward
margin is the CG's lead over the axle, **143.3 mm**, and no caster heading
changes it. The script prints the margin and tip angle with the casters
pointing forward, in reverse and mid-swivel, the all-heading worst and its
heading, the backward tip over the axle, and the all-heading worst with the
CG 10 mm either way.
The margins take each tyre's contact on its centreline, so the half-track,
190.0 mm, is the ceiling sideways for a caster station inboard of it, at
its worst heading. That is conservative: the model's tyre is a flat 44 mm
tread, Y 168 to 212, and as the body rolls its contact moves out toward the
outer edge, 212.0 mm.

On v3 the all-heading worst is the backward tip over the axle, at heading
180°: **30.048°**, and it stays the worst with the CG 10 mm either way, at
28.285° with it 10 mm further back and 31.751° with it 10 mm further forward.
Forward, in reverse and mid-swivel print the same edge, because the side
edges, from a drive tyre to a caster, lie farther from this CG. The backward
tip is held to [ADR-0003](../../docs/adr/0003-four-caster-support.md)'s 27°
comparison target, which the v3 plan keeps: **PASS**. Tipping backward on
the level needs 5.675 m/s² of forward acceleration, 11.3 times the 0.50 m/s²
design acceleration.

## The tyres hold to the tip

A forward acceleration tips the robot backward over the drive axle. With the
axle as the rear edge, pushing harder moves weight off the casters onto the
drive tyres, so their grip grows as the demand rises — the reverse of v2,
whose tyres slipped first. Moments about the drive contact cap the lean the
tyres can give at μ × (span − reach) / (span − μ × CG height), the same on
every slope, where reach is the CG's lead over the axle and span the casters'
contacts' reach ahead of it. A tip needs reach / CG height, and the tyres
reach it at any traction of that ratio or more: **0.578** on v3, with the
casters' contacts 355 mm ahead of the axle, well under the assumed 0.8. At
every traction from 0.6 to 1.2 the tyres hold to the tip, 5.675 m/s² on the
level and 4.841 on the ramp. Nothing but the commanded acceleration then
stands between a hard start and a backward tip.

## The cap

The commanded acceleration stays capped. Holding the demand 1.5× inside the
available angle gives v3's own cap, and 2.0× a stricter one.
`params.ACCEL_CAP_MS2` is the controller's cap, **2.71 m/s²**, ADR-0030's,
which comes down if v3's own 1.5× figure is lower; this script prints both,
says whether the cap holds, and asks for a new copy only when it must come
down.

| demand held | commanded acceleration under |
|---|---:|
| 1.5× inside the angle, to 20.03° | **2.75 m/s²** |
| 2.0× inside the angle, to 15.02° | 1.81 m/s² |
| 1.5×, with the CG 10 mm further back | 2.52 m/s² |

v3's own 1.5× figure, 2.75 m/s², is above the 2.71, so **the cap holds** —
narrowly. It holds while the CG leads the axle by at least 0.571 of its
height, 141.5 mm; v3's lead is 0.578 of it, which leaves **1.8 mm** of lead
to spare.
A CG 10 mm further back than modelled gives 2.52 m/s², under the cap, so the
cap is recomputed from the weighed CG before it is trusted
([ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)).
The motors could deliver far more, 14.5 m/s², so with the tyres holding to
the tip the cap is what keeps a command from tipping the robot.

The rule reads v3's own figures: the CG at X −36.70 and Z 247.72 mm, the
drive axle at X −180 as the support's rear edge, and the 1:12 ramp. The mass
does not enter it.

**The cap must also bound braking while reversing, an emergency stop
included.** Braking in reverse is a forward acceleration, so it leans the
robot back over the drive axle as a start does, and backing down the ramp
and braking is the ramp case itself, 19.83° at the cap; backing up it, the
slope takes the demand down to 10.97°. The tyres hold to the tip, so
nothing but the controller's cap stops it. Braking while driving forward
leans the robot the other way, onto the casters' contacts, 40.52° away with
them trailing; facing down the ramp the cap is held 2.04× inside that.

**On the protector the tip comes nearer.** The casters on the 20 mm
protector's top pitch the body nose-up about the drive axle. The pitch acts
like extra slope, but the tyres' contacts stay under the axle, so it costs
the tip less than its own angle. Held against the cap's demand, 15.44° on the
level and 19.83° on the ramp:

| the casters on its top | pitch | the backward tip | nearer | the cap held | |
|---|---:|---:|---:|---:|---|
| trailing back, on the level | +3.22° | 27.68° | 2.37° | 1.79× | PASS |
| trailing forward, on the level | +2.63° | 28.11° | 1.94° | 1.82× | PASS |
| trailing back, on the 1:12 ramp | +3.22° | 27.68° | | **1.40×** | FAIL |

On the ramp the 1.5× holds only under 2.45 m/s². ADR-0031 names no
protector on the ramp, as for the nose rule below, so it is no requirement
here; it is printed so it is seen.

**Overshoot is not modelled.** The cap bounds the command only. Before the
robot tips, the actual acceleration may run over the 2.71 cap by 79 % on the
ramp, to 4.841 m/s², and by 109 % on the level, to 5.675; with the casters on
the protector's top, by 90 % on the level and 59 % on the ramp. Only the
built controller, logged against its command, shows how far it overshoots.

**So the cap does not come down.** v3's own 1.5× figure, 2.75 m/s², is 0.04
above 2.71, 1.8 mm of lead. Nor is the cap raised to 2.75: that is the
owner's call. It is recomputed from the weighed CG, and v3's own braking runs in
the sim leave the 0.75 m/s cruise cap where it is
([v3 in the sim](../sim/v3-in-the-sim.md)).

## The forward rigid-wall stop

[build-layout-v3.md](../build/build-layout-v3.md) checks the forward tip
against a stop square on a rigid wall, by `params.wall_stop_accel()` and
`wall_stop_need()`: the robot stopped evenly over 50 mm,
`params.WALL_STOP_MM`, the robot rigid and the wall's force taken at the
floor. The 50 mm is **ASSUMED**, and nothing drawn gives it: the placeholder
bumper is flush with the skirt, so the drawn robot stops in what its parts
give, and the band's 30 mm of travel is the owner's requirement, not a
mechanism. Driving forward the casters trail back, so the front support is
their contacts at X +175, **211.7 mm** ahead of the CG.

The check asks whether the rear tyres stay down through the stop. Whether
any wall can put the robot over is a different question, and the bounds at
the end of this section answer it.

| speed | the stop | asks | to spare | |
|---|---:|---:|---:|---|
| 0.80 m/s, the brief's, which the motors are sized at | 6.4 m/s² | 161.6 mm | **50.1 mm** | PASS |
| 0.75 m/s, the cruise cap, a commanded cap, not a safe speed | 5.6 m/s² | 142.0 mm | **69.7 mm** | PASS |

Over the ASSUMED 50 mm both pass without the band. With its travel braking
the robot evenly as well, over 80 mm, the stop is 4.0 m/s² and asks
101.0 mm at 0.80 m/s, and 3.5 m/s² and 88.8 mm at 0.75. The floor's figure
is the conservative check, and it holds only as far as the 50 mm does.

**Whether the rear tyres stay down rests on the stop.** An even stop is the
gentlest any stop of its length can be, and the front support keeps the
rear tyres down through one no shorter than **38.2 mm** at 0.80 m/s and
**33.5 mm** at 0.75. A spring's stop, linear, peaks at twice the even
figure and needs twice the length, 76.3 mm and 67.1 mm: over the same 50 mm
at 0.80 m/s it is 12.8 m/s² and asks 323.2 mm, a FAIL. That length is the
band's to give. Its 30 mm of travel, ADR-0013's requirement, braking evenly
on its own, is 8.2 mm short at 0.80 m/s and 3.5 mm at 0.75. The flush
placeholder has no travel, so on the model as drawn only its parts and the
wall give, and the rear tyres lift for an instant in a hit.

**Where the wall's force acts.** Above the floor the overturning arm is the
CG's height less the force's, so the floor's figure is the most any share
of the stop between the wall and the tyres' braking can ask, and it stays
the check:

| the wall's force at | Z | asks at the brief's speed | at the cruise cap |
|---|---:|---:|---:|
| the floor, the check | 0 | 161.6 mm | 142.0 mm |
| the band's room's foot, and the placeholder's | 60 | 122.5 mm | 107.6 mm |
| the placeholder's top | 130 | 76.8 mm | 67.5 mm |
| the skirt's front face, its foot | 136 | 72.9 mm | 64.1 mm |
| the band's room's top | 150 | 63.8 mm | 56.0 mm |
| the lid's edge | 253 | −3.4 mm | −3.0 mm |

At the band's foot the floor's figure is 24.2 % high. The lid's edge stands
over the CG, so a wall meeting it alone would lean the robot back over the
drive axle, by 3.4 of the 143.3 mm lead. The placeholder is flush with the
skirt's face, so a square wall meets them together, from Z 60 to the lid's
edge. The band, as reserved, would stand 39 mm proud of them at rest, its
back still 5 mm off the skirt at full stroke, so it alone would take the
wall, from Z 60 to 150.

**The casters' heading.** Trailing back the front support is 211.7 mm,
mid-swivel 251.7 mm and leading, as just after a reverse, 291.7 mm, so the
check takes the all-heading worst. A trailing caster's wheel is pushed back
along the line through its pivot, so the stop does not swing it; one leading
swings round to trail as the robot drives forward, its contact moving back
from X +255 to +175, never behind it.

**An oblique wall.** A wall met off square stops the speed along its normal
over the same 50 mm, and its friction works along it until the slide stops;
the robot is taken not to turn and its tyres not to resist the slide,
ASSUMED. Over every wall angle from 0 to 89°, at a wall friction of 0 and
0.5 (`params.BAND_FACE_MU`, ASSUMED), the least margin is the square wall's,
50.1 mm at 0.80 m/s and 69.7 mm at 0.75, with the casters trailing back and
at their all-heading worst alike. Off square the slanting side edge, from a
tyre to a caster, comes to bind, and keeps at least 90.3 mm at 0.80 m/s and
99.5 mm at 0.75, both at 31° with no wall friction; with 0.5, 124.9 mm and
129.9 mm, at 45°.

**The drive tyres.** Standing they carry 167.6 N, a push of 134 N at the
sim's ASSUMED grip of 0.8; the stop moves weight off them, to 39.7 N at
6.4 m/s². Driving or braking, they push at the floor, so the floor's figure
holds whatever they do; with the wall's force above the floor their push
adds to it, which helps, and braking takes the arm back toward the floor's.
After the stop a held push tips the robot backward only off a contact that
stays above 179.1 mm, the lead over the grip, as the nose lifts. A flat
wall's contact moves down to the front's lowest edge, Z 60, so that is an
overhang, ADR-0031's tilt-stop case.

**The head lags on its column.** The ASSUMED 50 mm stop lasts 0.125 s at
0.80 m/s and 0.133 s at 0.75, more than half the column's 0.060 s first
period, at 16.76 Hz ([column stiffness](column-stiffness.md)). A stop that
starts at once then swings the head to twice its share, undamped, which is a
bound. The head's effective 2.179 kg, taken at its own Z 1200, ASSUMED, asks
up to 59.5 mm more at 0.80 m/s, **9.5 mm short**, and 52.3 mm more at 0.75,
17.3 mm to spare. With the band's travel braking too, it asks 37.2 mm more
at 0.80 m/s, 73.5 mm to spare. At the tallest head the build sweeps,
1800 mm, the column's mode is 7.37 Hz and the lag asks up to 92.5 mm more at
0.80 m/s, against the 5.7 mm of front support the build gives that row to
spare.

**The robot cannot go over forward, by energy.** To go over, its CG must
rise 78.14 mm over the casters' contacts: 21.96 J. It carries 9.17 J at
0.80 m/s and 8.06 J at 0.75, and at most 11.70 J and 10.28 J with its
motors' 7.50 kg and its caster wheels' 0.40 kg counted as if each spun its
whole mass at its rim. While its tyres are down it only slows, and once they
lift the drive adds nothing. So square on, no stop of any length or shape,
the head's lag included, puts it over forward below 1.10 m/s.

**By angular momentum the bound is wider still**, for the robot taken
rigid. Until the rear tyres lift it does not turn, so its angular momentum
about the casters' contacts is its momentum on the CG's height, which falls
as it slows. After, the wall's force, at or above the floor, and the weight
only take some away, so it turns over the contacts with no more than it met
the wall with. Its pitch inertia about them is at least 6.19 kg·m², the
model's parts as points with their own inertia left out. That leaves it at
most 2.60 J at 0.80 m/s and 2.29 J at 0.75, and 3.12 J and 2.74 J with the
motors' and the caster wheels' spin counted at their rims and all passed to
the body, against the 21.96 J: no square wall puts it over forward below
2.12 m/s. The same bound caps the lift: the CG rises at most 11.1 mm and
the rear tyres 19.1 mm at 0.80 m/s, and 9.7 mm and 16.7 mm at 0.75.

**Nor can an oblique wall put it over a side edge.** The least energy over
any edge of the support is the sideways one's, over a tyre-to-caster edge
about the support's own points, 14.21 J, the CG rising 50.55 mm
([fall case](fall-case.md)), against the at most 11.70 J and 10.28 J it
carries: no wall at any angle puts it over below 0.88 m/s, with the drive
taken to add no work once it hits, ASSUMED.

**So the forward tip does not rest on the bumper.** No rigid wall, square
or oblique, puts the robot over at 0.80 m/s or at the 0.75 m/s cap,
whatever the bumper does. What rests on the stop is only whether the rear
tyres stay down through it: that takes an even stop of at least 38.2 mm at
0.80 m/s and 33.5 mm at 0.75, twice that if spring-like, which the band's
travel has to give. Under the check's ASSUMED 50 mm, even, they stay down
at both speeds without the band; with the head's lag they lift at 0.80 m/s
and stay down at the 0.75 m/s cap. A lift lasts an instant, but in it the
tyres neither drive nor brake. The band's design and a measured stop
settle it.

## The nose rule

[ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)'s
nose rule, m g d ≥ 2 × I_peak × Kt × 1.1, is a moment: two motors at the
12.9 A upper setting, with the working Kt of 1.270 N·m/A 10 % high, give
36.0 N·m, and the weight must hold it with the wheels wedged. That Kt is
**unmeasured** (next section); this table takes the working figure. The body
then turns about the drive axle, so in a pitched pose the weight's arm is the
lead × cos pitch × cos roll less the CG's 161.2 mm over the axle × sin pitch.
The study checks every pose ADR-0031 names, each protector pose with the
casters trailing back, as they do driving forward, and trailing forward, once
they have rolled backward:

| pose | pitch | the lead it asks | to spare | moment ratio |
|---|---:|---:|---:|---:|
| on the level, the tyres wedged at the protector's foot | 0.00° | 128.2 mm | 15.1 mm | 1.118 |
| the casters on the 20 mm protector's top, trailing back | +3.22° | 137.5 mm | 5.8 mm | 1.045 |
| the casters on its top, trailing forward | +2.63° | 135.7 mm | 7.6 mm | 1.059 |
| the tyres on its top, the casters trailing back | −3.24° | 119.3 mm | 24.0 mm | 1.187 |
| the tyres on its top, the casters trailing forward | −2.64° | 120.9 mm | 22.4 mm | 1.174 |
| a tyre and the opposite caster on its top, crossing obliquely, trailing back | +3.04°, roll 3.02° | 137.1 mm | 6.2 mm | 1.048 |
| the same, trailing forward | +2.49°, roll 3.02° | 135.5 mm | 7.8 mm | 1.061 |
| facing up the 1:12 ramp | +4.76° | **142.1 mm** | **1.2 mm** | 1.009 |

The protector is ASSUMED 120 mm long over its bevels and 40 mm across its
top, `params.STEP_BEVEL` and `STEP_TOP`, as v3's own rear-drive sim crossed
it ([its recording](../checks/recorded/sim/rear-drive.txt)). Crossing it
square, it is shorter than the 355 mm from the drive axle to the casters'
contacts, so one pair stands on its top and the other on the floor, and a
tyre wedged at a bevel's foot is the level case. Casters on the top tilt the
nose up and ask more lead; tyres on it tilt the nose down and ask less, so
that pose never binds. The pitch is the body's turn about the axle with each
wheel's centre at its own radius over what it stands on.

**Crossing it obliquely, a tyre and a caster are on it together.** A tyre
and the opposite caster line up across it at 44.6° off square with the
casters trailing back, and stand on it together from 30.9° to 58.3°, on its
top from 40.1° to 49.1°; trailing forward, at 50.4°, from 38.1° to 62.7° and
46.3° to 54.5°. A tyre and its own side's caster line up only at 86.8°,
driving nearly along it. With a tyre and the opposite caster on the top,
trailing back, the robot rests on three wheels, the raised tyre and caster
and the other tyre, with the other caster **37.9 mm in the air**: pitch
+3.04°, roll 3.02°, a moment ratio of 1.048, which does not bind. The CG
then stands 44.6 mm inside the diagonal from the raised tyre to the raised
caster, a lean of **10.3°** before the robot rocks onto its fourth wheel;
with the body level it would be 31.4 mm and 7.2°, and the pose's own tilt
adds the rest.

The ramp is the **binding lead**: the CG's 143.3 mm leaves it **1.2 mm** to
spare, the acceleration cap's 141.5 mm 1.8, the protector's 137.5 mm 5.8 and
the oblique crossing's 137.1 mm 6.2. ADR-0031 gave layout B's ratios on the
level, at the step and on the ramp as about 1.12, 1.05 and 1.02; v3's are
1.118, 1.045 and 1.009. Every pose **PASS**es, the ramp by less than any
assumed mass can move the CG.

⚠️ **Outside the rule's poses: a protector or a threshold on the ramp.**
With the casters on its top on the 1:12 ramp the body pitches +7.98°, and
the rule would ask **152.1 mm**, **−8.8 mm** short, a FAIL. ADR-0031 names
three poses and not this combination, so it is no requirement here; it is
printed so it is seen.

## Torque per amp of driver current is unmeasured

Kt in the nose rule is the motor's torque per amp of the current the driver
is set to, and no filed document gives it
([`vendor_specs.py`](../vendor_specs.py)). The motor's drawing prints 6 A
for its rated 6 N·m and 18 A for its 18 N·m peak, 1.0 N·m/A; the repo's
working figure, 1.270, is the drawing's back-EMF constant in SI units; and
the driver's `2015h` is motor-side phase current in a convention, peak or
RMS, that no filed document states. The study takes three cases, each 10 %
up for the nose rule and 10 % down for climbing:

| case | N·m/A | in the rule | climbing |
|---|---:|---:|---:|
| the drawing's 6 A for 6 N·m and 18 A for 18 N·m | 1.000 | 1.10 | 0.90 |
| the working figure, the back-EMF constant in SI units | 1.270 | 1.40 | 1.14 |
| the working figure as per peak amp, the driver's amps RMS | 1.796 | 1.98 | 1.62 |

The upper case is not a bound. Read as a line-to-line RMS back-EMF, the
drawing's 0.133 V/RPM would reach 2.20 N·m per RMS amp, but then 24 V would
stop the motor near 128 RPM, and the filed 24 V sweep runs free at 206.7.

The working figure overstates the drawing's, which is conservative for the
nose rule and optimistic for climbing; it understates the upper case, which
is the reverse. So each use below is printed at all three.

## The peak current follows the weighed CG

[ADR-0033](../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)
sets each drive channel's peak current from the **weighed** CG, never above
12.9 A: if the built robot's lead falls short of the nose rule in any named
pose, the peak comes down until the rule holds. Nothing is written to a
driver. At the model's 28.65 kg and CG Z 247.7, facing up the ramp, the rule
asks, at its three figures, with the least torque a motor across the cases
(the drawing's, 10 % low) and the most (the upper case, 10 % high):

| peak current | asks at 1.10 | at 1.40 | at 1.98 | least torque a motor | most |
|---:|---:|---:|---:|---:|---:|
| 12.9 A | 114.7 mm | 142.1 mm | 195.4 mm | 11.6 N·m | 25.5 N·m |
| 12.5 A | 111.6 mm | 138.1 mm | 189.8 mm | 11.2 N·m | 24.7 N·m |
| 12.0 A | 107.7 mm | 133.1 mm | 182.7 mm | 10.8 N·m | 23.7 N·m |
| 11.5 A | 103.8 mm | 128.2 mm | 175.7 mm | 10.3 N·m | 22.7 N·m |
| 11.0 A | 99.8 mm | 123.2 mm | 168.6 mm | 9.9 N·m | 21.7 N·m |
| 10.0 A | 92.0 mm | 113.2 mm | 154.5 mm | 9.0 N·m | 19.8 N·m |
| 9.0 A | 84.1 mm | 103.2 mm | 140.4 mm | 8.1 N·m | 17.8 N·m |
| 8.0 A | 76.3 mm | 93.2 mm | 126.3 mm | 7.2 N·m | 15.8 N·m |

Each 0.1 A is **0.79 to 1.41 mm** of lead, 1.00 at the working figure. The
model's own 143.3 mm holds the rule up to 16.53 A at the drawing's figure,
13.02 A at the working one and **9.20 A at the upper case**: the 12.9 A
ceiling stands at the first two, and at the upper case the peak would come
down to 9.2 A.

v3's own rear-drive sim crossed the step and the protector, both ways and at
every speed it ran, with each motor held to 10.55 N·m, the driver capped to
keep the pack inside 2C ([pack architecture](pack-architecture.md); the
sim's [recording](../checks/recorded/sim/rear-drive.txt)). That takes
**11.7 A** at the drawing's 0.90 N·m/A, 9.2 A at the working 1.14 and 6.5 A
at the upper case's 1.62, so at the drawing's figure every row under 11.7 A
gives less torque than the crossing took there.

⚠️ **No one setting covers the range.** The crossing at the drawing's figure
needs 11.7 A, and the nose rule at the upper case holds only to 9.2 A. The
[validation plan](../../docs/validation-plan.md)'s locked-wheel bench test,
measuring stall torque at two or three current settings, is what closes it:
the peak is then set from the measured torque per amp and the weighed CG.

The acceleration cap's rule asks 141.5 mm from the CG's height alone, and no
current changes it. Facing up the ramp, the nose rule asks less than that
below 16.31 A at the drawing's figure, 12.84 A at the working one and
9.08 A at the upper case. From there down the cap's rule binds, so lowering
the peak further buys nothing for the nose rule's sake; at the drawing's
figure that is every setting up to the 12.9 A ceiling. A weighed lead under
141.5 mm brings the cap down, recomputed from the weighed CG.

## What the weighing must resolve

The peak is set from the weighed CG, so the weighing has to resolve a
**1.2 mm** margin. On four scales, one under each wheel, with the casters
trailed back over the 355 mm span, each kilogram misread under a caster
moves the lead 7.39 mm and under a tyre 5.00 mm. At ±0.05 kg a scale,
ASSUMED, the lead is known to ±0.63 mm root-sum-square and **±1.24 mm** at
worst; to hold 1.2 mm at worst, each scale must read to ±0.049 kg.

- **Weigh at the final slot setting.** Each millimetre the axle's setting
  lowers the rear pitches the body nose-up about the casters' contacts and
  takes 0.454 mm of lead: the CG's 161.2 mm over the axle over the 355 mm
  span.
- **The CG's height needs its own weighing**, one end raised: ±5 mm of it
  moves the cap's rule by ±2.9 mm and the ramp's ask by ±0.4 mm.

## How far the built CG may land from the model's

Many of the model's masses are assumed, so the built robot's CG will not be
the model's. Each line below takes an assumed mass over a range this study
gives it and prints what it moves the ramp's margin: the weight's moment
about the drive axle, facing up the ramp, less the motors'. A mass m at X, Z
adds m times its own arm about the axle, whatever else changes; the lead is
that over the robot's mass. Every range is **ASSUMED**.

| item | modelled | range | ramp margin | lead | why the range |
|---|---:|---:|---:|---:|---|
| casters ×2 | 1.300 kg | −0.60 … +0.20 kg | −225 … +75 kg·mm | −7.9 … +2.6 mm | 0.65 kg a caster is the plate caster's placeholder; no drawing gives the stem version's, and the [mass audit](mass-audit.md) finds its swivel heavier than solid steel, so the low side is the likelier, down to 0.35 kg a caster, the light end of a stem caster's 0.35–0.45 kg |
| power block | 0.788 kg | ±0.25 kg | ±84 kg·mm | ±2.9 mm | a reserved box: no BMS, contactor, fuse, precharge or converter is selected |
| control shelf's contents | 0.570 kg | ±0.15 kg | ±50 kg·mm | ±1.8 mm | hub, ESP32, IMU, USB-CAN and cabling, each assumed |
| front bumper | 0.300 kg | −0.15 … +0.20 kg | −69 … +93 kg·mm | −2.4 … +3.2 mm | a placeholder box for ADR-0013's sprung band, slides, springs and switches |
| driver | 0.400 kg | ±0.10 kg | ±25 kg·mm | ±0.9 mm | no filed document gives its mass |
| printed PETG | 4.540 kg | ±0.45 kg | ±66 kg·mm | ±2.3 mm | ±10 %: part_mass.py's rule against the real walls, infill and filament |
| deck 1 sheet | 3.935 kg | ±0.16 kg | ±32 kg·mm | ±1.1 mm | ±4 %: a 6 mm plate's thickness tolerance, about 0.25 mm |
| tilt drive | 0.300 kg | ±0.15 kg | ±12 kg·mm | ±0.4 mm | a placeholder: no motor, gearbox, clutch, bearing or sensor is selected |
| head speaker | 0.350 kg | ±0.15 kg | ±16 kg·mm | ±0.6 mm | a placeholder |
| head camera and mics | 0.150 kg | −0.11 … 0 kg | −10 … 0 kg·mm | −0.4 … 0 mm | denser than lead; down to the mass audit's assumed 0.04 kg |
| 7 in display | 0.300 kg | ±0.05 kg | ±5 kg·mm | ±0.2 mm | owned, not weighed |
| unmodelled cables | none | 0 … +0.50 kg | 0 … +81 kg·mm | 0 … +2.8 mm | the pack's and the driver's power leads and the mast's bundle, beyond the shelf's 0.25 kg of cabling; none is drawn, so all of it is put at X 0, Z 300 |

Taken as independent, the lines' root-sum-square is **−268 … +192 kg·mm**,
**−9.4 … +6.7 mm** of lead; every line at its low end together is −595
kg·mm, −20.8 mm, and at its high end +538 kg·mm, +18.9 mm. The casters,
the power block and the bumper, all well ahead of the axle, carry most of it.

⚠️ **The spread is far larger than the margin.** The model's ramp margin is
35 kg·mm, 1.2 mm of lead, and each 0.1 A of peak current is 22.4, 28.5 or
40.3 kg·mm at the rule's three figures. The peak the rule then allows:

| | at 1.10 | at 1.40 | at 1.98 |
|---|---:|---:|---:|
| the model's CG | 12.9 A | 12.9 A | 9.2 A |
| at the root-sum-square's low end | 12.9 A | 12.1 A | 8.5 A |
| with every line at its low end | 12.9 A | 10.9 A | 7.7 A |

Only the weighed CG and the bench test's torque per amp settle which
([validation plan](../../docs/validation-plan.md)).

The backward tip does not follow the nose rule's margin, because a mass also
moves the CG's height. With every line at its low end the robot is 26.33 kg,
its CG 130.9 mm ahead of the axle at Z 233.8: the tip is 29.25°, a PASS
against ADR-0003's 27°, which needs 119.1 mm there. Taken each the way that
lowers the tip, the masses ahead and low at their low ends and the tall ones
at their high, it is 28.05 kg at 133.9 mm and Z 268.1: **26.54°, a FAIL**,
since 27° needs 136.6 mm there. No current changes the tip angle.

## What this does not cover

- The bound is quasi-static and the robot rigid. A jerk, a bump or a step,
  and a caster caught against an edge are not in it: an edge can push where
  a tyre would slip.
- The cap divides the available **angle**. It is not a safety factor on the
  overturning moment, and it bounds the commanded value only — tracking error
  and overshoot are not modelled.
- The wall stop's 50 mm and its evenness are assumed: no band is designed
  and no stop is measured. The head's lag is a bound, the head a point at its
  own height, undamped, the stop starting at once. An oblique hit is taken
  not to turn the robot, and no stop here is a safe speed.
- The tip-over bounds take each edge's barrier about the support's own
  points; the momentum bound takes the robot rigid, so the head's lag is
  only in the energy bound; and a wall met obliquely is taken to get no work
  from the drive. They bound a tip, not the stop's loads.
- Traction 0.8 and the one-in-twelve ramp are assumptions, not measurements.
- The motor's torque per amp of driver current is not measured; the three
  cases above are a range, not a bound.
- The caster trail is assumed until the seller gives it, and so are the
  protector's bevels and top: no protector is chosen.
- The spread's ranges are this study's assumptions, not tolerances anyone
  has given.
- A push from outside, a desk's edge against the mast: the robot can drive
  itself over backward, and only the software tilt-stop
  ([ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md))
  answers it.
- Where the casters should go is [base envelope](base-envelope.md)'s question;
  this study only reads the model's stations.
