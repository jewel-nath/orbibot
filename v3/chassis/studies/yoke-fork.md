# The fork worked through

`python chassis/studies/yoke-fork.py`

[ADR-0008](../../docs/adr/0008-tilt-axis-over-the-column.md) put the tilt axis
on the column centreline, made the drive back-drivable and joined the yoke to a
6061 plug inside the column tube. A pivot over the column means the yoke has to
reach past the head on both sides: a **fork**. This study sizes its arms, plate
and root and the plug's joint; `build-layout-v3.py` draws them.
[tilt-yoke.md](tilt-yoke.md) covers what the yoke carries, and
[tilt-stops.md](tilt-stops.md) the end stops.

## 1. 🔴 The head sweeps into the column top

Centred on the axis, the head's bottom corners swing on a **108.54 mm** radius.
Through −20° to +10°
([ADR-0010](../../docs/adr/0010-tilt-range-and-stops-on-the-plate.md)):

| | |
|---|---:|
| head bottom, upright | Z 1095.00 |
| **lowest it reaches, at −14.7°** | **Z 1091.46** |
| column top | Z 1071.50 |

That leaves **19.96 mm** above the column top: ADR-0008's 20, less 0.04 of
rounding, because `COL_TOP_GAP` is held to the half-millimetre.

🔴 **That space is the joint.** The 6061 plug (6 mm) and the fork's plate
(12 mm) fill it, and `build-layout-v3.py` measures the head shell's sweep against
the fork at **3.00 mm**, the tightest running clearance on the robot. That is
the arms' side gap, the same at every angle; the **plate** clears by
**3.90 mm, at −10.5°**. The build refuses to run below 1.90 mm. ⚠️ The
19.96 mm is to the column top, which the head no longer faces; the running
clearance is the fork's.

## 2. How far the column top can come down

Lowering `COL_TOP_GAP` buys space under the sweep until the column stops short
of the depth camera at Z 1062.5:

| clear space | COL_TOP_GAP | column top | vs the D435 |
|---:|---:|---:|---|
| 10 mm | 118.5 | 1081.5 | ✅ clear |
| **20 mm** | **128.5** | **1071.5** | ✅ clear |
| 25 mm | 133.5 | 1066.5 | ✅ clear |
| 30 mm | 138.5 | 1061.5 | 🔴 cuts it |
| 40 mm | 148.5 | 1051.5 | 🔴 cuts it |

The window is narrow: **10 to 25 mm** of clear space, `COL_TOP_GAP` 118.5 to
133.5. `decisions.py` takes **128.5**, and `params.py` holds it.

## 3. The moment at the base

The shove reaches the fork's base down a **128.5 mm** arm: **66.2 N·m**. Every
figure below is at that arm.

## 4. The arms

Two arms share 515 N of shove, so each carries **33.1 N·m** at its base. They
bend about Y, so the **depth in X** carries it and the thickness in Y only sets
how wide the fork gets.

| t in Y | d in X | stress | vs PETG | fork width |
|---:|---:|---:|---:|---:|
| 8 mm | 30 mm | 27.6 MPa | 1.6× | 217 mm |
| 8 mm | 40 mm | 15.5 MPa | 2.9× | 217 mm |
| 8 mm | 50 mm | 9.9 MPa | 4.5× | 217 mm |
| 10 mm | 30 mm | 22.1 MPa | 2.0× | 221 mm |
| **10 mm** | **40 mm** | **12.4 MPa** | **3.6×** | **221 mm** ← drawn |
| 10 mm | 50 mm | 7.9 MPa | 5.7× | 221 mm |

3 of 6 reach 3×. The fork is **217–221 mm across** against a 195 mm head, and
nothing else is at that height; the mast cover ends 128.5 mm lower at 52 wide.

🔴 **A printed arm is weakest across its layers, and these are bending
stresses.** An arm printed standing up has its layers square to the bending and
is the worst case; the 45 MPa assumed here is the in-plane figure.

## 5. The joint at the base is a flange

A face joint takes the moment as a couple **across** the flange, so the arm is
its width and **no depth is needed**: the column's base plug upside down, whose
flange carries 171.3 N·m the same way.

| flange | bolt spacing | 2 per row | 3 per row |
|---:|---:|---:|---:|
| 110 mm | 80 mm | 414 N | 276 N |
| 130 mm | 100 mm | 331 N | 221 N |

An M4 at a **full** preload is **3565 N**, and ADR-0007's sleeve puts that
tension in metal: washer on the sleeve, sleeve on the plug, and the PETG plate
beside the clamp rather than in it. Every arrangement above is inside it by a
wide margin.

## 6. The metal goes down inside the tube

The plug's spigot sits in the tube's **36 mm square** bore, so it never meets
the mast cover, a shell round the column. Taken as an idealised couple over the
full depth, a **60 mm** spigot gives **2.00×** against an M4's **2208 N** in the
tube wall. ⚠️ That credits the whole depth; §9 sizes the drawn bolts at their
real centres, inset from the ends.

## 7. The plate between the arms and the plug

Each arm carries 257.5 N, its centre 55.5 mm beyond the plug edge. Two separate
load cases, and the worse sets the margin against an assumed 45 MPa PETG:

- **normal load**: a cantilever strip as wide as the arm's depth,
  moment = force * span, section modulus = depth * t^2 / 6, with no credit for
  load spreading;
- **forward shove**: in-plane bending plus the upright arm's moment as torsion,
  on a bar the full plate width, combined as a von Mises stress.

| plate t | normal MPa | forward MPa | margin | 3x target |
|---:|---:|---:|---:|---|
| 8 mm | 33.50 | 25.61 | 1.34x | FAIL |
| 10 mm | 21.44 | 16.60 | 2.10x | FAIL |
| 12 mm | 14.89 | 11.67 | 3.02x | PASS |
| 14 mm | 10.94 | 8.68 | 4.11x | PASS |
| 16 mm | 8.37 | 6.74 | 5.37x | PASS, **hits the head** |

**12 mm is the first candidate that passes, and the CAD uses it.**

🔴 **The plate is bounded from above.** It grows up into the head's sweep, so
every millimetre comes off the plate's **3.90 mm** gap, and past **15.9 mm** it
reaches the head. The window is **12 to 15.9 mm**; 12 mm sits at **3.02×**,
just over the target. Fixed support at the plug edge and full-width torsion are
assumptions, so plate/contact analysis and printed-layer tests remain
necessary. This does not size a lateral shove or the end stops.

## 8. The arm root

The plate top leaves a **110.5 mm** lever to the pivot, giving **10.67 MPa**
nominal root stress; §4 uses the longer lever to the column top. The local
corner estimate is Roark's opposite flat-bar shoulder in bending, table 6-1,
III.1b, page 297
([source chapter](https://s1b0d3d77136c1679.jimcontent.com/download/version/1531108625/module/14143373530/name/Roark-Ch06.pdf)),
on its h = (D-d)/2, 2 <= h/r <= 20 branch, with D = 110 mm and d = 40 mm. A
perfectly sharp elastic corner is singular.

| radius | Kt estimate | peak MPa | margin | 3x target |
|---:|---:|---:|---:|---|
| 3 mm | 2.137 | 22.80 | 1.97x | FAIL |
| 6 mm | 1.728 | 18.44 | 2.44x | FAIL |
| 10 mm | 1.488 | 15.88 | 2.83x | FAIL |
| 14 mm | 1.356 | 14.47 | 3.11x | PASS |
| 16 mm | 1.308 | 13.96 | 3.22x | PASS |

**R14 on both X-side roots of each arm.** The CAD fillets those four edges and
leaves the gap towards the head intact. ⚠️ The chart assumes a long shoulder and
the plate is shallow, so this is a local estimate, not a validated factor for
the printed fork; FEA or a root load test must settle it before structural
acceptance.

### The grown plate

The plate runs to X −78 and +60 for the tilt stops
([tilt-stops.md](tilt-stops.md) §9). The strip stays **14.89 MPa, 3.02x**: arm
depth and Y support span are unchanged, so the square screen is conservative.
Within the full-width bar approximation the forward stress falls from 11.67 to
9.16 MPa, so the square torsion screen is conservative too; plate/contact
analysis still has to verify how much width takes part.

The square root Kt is **not conservative**. Mirroring each actual shoulder
about the arm centre, to use the same symmetric Roark expression:

| shoulder proxy | h mm | Kt | peak MPa | margin |
|---|---:|---:|---:|---:|
| rear | 58.0 | 1.368 | 14.60 | 3.08x |
| front | 40.0 | 1.361 | 14.52 | 3.10x |

Both exceed the square Kt 1.356 and stay above target, but mirroring is a
screening proxy, not an asymmetric chart. FEA and printed-root tests still
govern acceptance.

## 9. The plug joint, and a lighter plug

The radial joint uses **8 M4**, four faces at two levels. Centres sit
**8.0 mm** in from both spigot ends, at **Z 1063.50 and 1019.50**, so the couple
spacing is **44.0 mm**. On each face the other horizontal coordinate is zero;
X or Y is **+/-20.0 mm** at the tube surface. Two opposed bolts share each
level's force for either horizontal load axis. Including direct shear, each
sees **880.8 N**: **2.51x** in tube-wall bearing.

The spigot wall is **7.80 mm** around the cable way. Each blind tap has
**6.00 mm** of full thread inside a **7.30 mm** drill and runout envelope,
leaving **0.50 mm** to the cable way. The cross bolts are **M4 × 8 ISO 7380
button heads**, no washer: past the tube's wall and the spigot's fit each fills
**5.80 mm** of that thread, **1.45xD**, and its tip stops **1.5 mm** short of
the drill's end. A button head, because the heads stand in the mast cover's gap
round the column and a socket head is taller than that gap; an 8, because a 10
would bottom in the drill. At that engagement the thread-shear screen is
**5804 N**, **1.63x** a full M4 preload. ⚠️ These are preliminary static
screens, not validated torque or fatigue ratings. A bottoming tap must cut six
full millimetres without breaking through: confirm the drilling and tapping
process before manufacture, and assemble with the mast cover removed. No bolt
crosses the cable way. The CAD draws tapped holes as
pilot bores, the four flange holes included.

| option | kg | saved g | flange tap/D | plate lowered mm |
|---|---:|---:|---:|---:|
| joint only | 0.4069 | 0.7 | 2.00 | 0.0 |
| four 30x20x2 pockets | 0.3939 | 13.7 | 2.00 | 0.0 |
| 100 square | 0.3615 | 46.1 | 2.00 | 0.0 |
| bore 24 | 0.3815 | 26.1 | 2.00 | 0.0 |
| flange 6 | 0.3434 | 64.2 | 1.50 | 2.0 |
| **100 square, flange 6** | **0.3094** | **98.2** | **1.50** | **2.0** |

Savings are against the script's baseline plug, **0.407619 kg**. Pockets are
underside mid-edge candidates that leave bolt pads and a perimeter rim. A
larger bore is rejected: at the priced 24 mm the wall is **5.80 mm**, less than
the drill envelope, and even **21.00 mm** would leave zero ligament.

**Chosen: the 100 mm square, 6 mm flange, no pockets, cable bore unchanged.**
The printed plate's support span is **55.5 mm**, giving **14.89 MPa** and
**3.02x** in its normal-load screen; the flange's conservative diagonal strip
gives **108.21 MPa**, **2.55x** on yield. Pocket combinations need their own
contact and stiffness screen, so no saving is credited for them.

The 6 mm flange trades **2.00xD for 1.50xD** of thread and lowers the plate by
**2 mm**. The CAD measures the result: the plate clears the head by
**3.90 mm**, and the fork's least gap is the arms' fixed **3.00 mm** beside the
head ([build result](../build/build-layout-v3.md)).

## What this does not do

- **It draws nothing** and changes no parameter; `build-layout-v3.py` draws the
  fork this sizes.
- 🔴 **The end stops are not designed**, and ADR-0008 made them load-bearing: a
  back-drivable head turns under a shove until something stops it, and
  **54.1 N·m** arrives at whatever that is.
- 🔴 **Every joint here is sized for a head that turns**, so the shove reaches
  the fork through the pivot. A head **held** on its stop takes the shove's
  whole lever: the cross bolts fall well short of §9's margin, and so do the arm
  roots if the stop bears on the arms. [tilt-stops.md](tilt-stops.md) §7 sizes
  that case, and its §10 screens the plate under the stops.
- No bearing is sized and no drive is selected. The root estimate still needs
  finite-plate and printed-layer validation.
- The head is taken as a **box**. Its corners are the fillet radius rounder in
  the model, so the real sweep is slightly smaller and the clearance slightly
  better than 19.96 mm above the column top.
- The 3 mm arm clearance beside the head is **assumed**, and it has to hold
  through the whole sweep, not just upright.
