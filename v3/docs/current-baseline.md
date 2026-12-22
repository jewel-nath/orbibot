# Current design baseline

This document is the **design intent**. Scripts and CAD say what is actually
implemented; when the two differ, report both, and never let the CAD silently
reverse a decision. Every figure here is computed from the model or quoted
from a supplier document — nothing is built, weighed or measured.

## Selected by the owner

| Area | Decision | Qualification |
|---|---|---|
| Scope | Indoor office telepresence and AI development; a base and a display stand | No robotic arm, and no 5 kg arm allowance in future calculations |
| Motors | 2 × ZLLG65ASM250-4096 V2.0, single-shaft | Not bought; drawing, STEP and dyno curves on file |
| Driver | 1 × ZLAC8015D dual-channel, **rated current capped**, **its peak current set from the weighed CG and the measured torque per amp** ([ADR-0033](adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)) | Not bought; hardware/firmware revision and stop behaviour to confirm. The cap is a `2014h` register write ([ADR-0006](adr/0006-8s-pack-capped-driver-post-fuse.md)); `2012h` at **124 %** and `2015h` at **12.9 A at most** set the most a channel peaks at ([ADR-0031](adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)), and the built robot's weighed CG sets it lower if the nose rule asks. The motor's torque per amp of driver current is **unmeasured**, the drawing giving 1.0 N·m/A and the repo working at 1.27, so a locked-wheel bench test measures each motor's stall torque at two or three settings, and the peak is set from that and the weighed CG. None is written to a driver yet. It stands across the robot on deck 1 in front of the column, each channel's end facing its own motor. Both motors' cables reach it if the vendor's 600 mm runs from the shaft's end; measured from the motor's inboard face, both are short ([motor leads](../chassis/studies/motor-leads.md)). Drawn in v3 at the chassis plan's step v3.6, computed, not built |
| Layout | **The 2 drive motors at the rear, 2 swivel casters in front**, and the base's rear 40 mm longer, with R50 corners round the drive wheels ([ADR-0030](adr/0030-two-motors-at-the-rear-two-casters-in-front.md)) | Drawn in v3's CAD at the [chassis plan](../chassis/design-plan.md)'s step v3.4, computed, not built: the drive axle at X −180 on a T-shaped spine, deck 1 to X −280 on R50 rear corners, two casters in front ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). The wheel is Ahmed Engineering's 100 mm swivel, top-plate drawing confirmed by the owner (vendor). On v3 that plate mounts only inboard of the model's stations, so the model carries an **assumed stem version**, asked of the seller, with an assumed standard **40 mm** trail ([base envelope](../chassis/studies/base-envelope.md)) |
| Cruise speed | **Commanded no faster than 0.75 m/s**, until stops are measured ([ADR-0030](adr/0030-two-motors-at-the-rear-two-casters-in-front.md)); **known thresholds crossed slowly** and **slow reversing near walls**, both requirements on the software phase ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)) | A provisional operating limit, **not a safe speed** (`decisions.CRUISE_CAP_MS`), resting on an assumed grip and latency and on the drawn v3's tyre-limited stop in the sim, 2.85 m/s² from 0.8 m/s, the tyres skidding, the best case for distance and not a commanded stop ([v3 in the sim](../chassis/sim/v3-in-the-sim.md)), which leaves the cap where it is. Aiming the cliff pair 15° forward lengthens its warning to 148.2 mm with the casters trailing, but 68.2 with them leading ([cliff view](../chassis/studies/cliff-view.md)): arithmetic, which does not lift the cap. The motors are still sized at the brief's 0.8. The crossing speed and the reversing speed are set from tests and the v3.9 FEA, not from arithmetic (`decisions.SLOW_KNOWN_THRESHOLDS`, `REVERSE_SLOWLY_NEAR_WALLS`); no software exists |
| Battery | 8S1P LiFePO4, 8 × 32140 | 25.6 V nominal / 29.2 V full, 15.5 Ah, 397 Wh, two layers of four ([battery packing](../chassis/studies/battery-packing.md)), and one layer of eight fits too, 9.0 mm a side, too narrow for the BMS beside it; 12S rejected in ADR-0006. ⚠️ The **BMS cutoff is load-bearing**: at or above 2.8 V/cell. A supplier listing gives a lower nominal capacity; not reconciled ([components](../components.md)) |
| LiDAR | Owned RPLIDAR A1M8 | C1 only if tests show a worthwhile improvement |
| Near-field ToF | 2 × VL53L5CX, front and rear | Not ordered; tilted 6° down in the model, the rear one on the rear face ([ToF coverage](../chassis/studies/tof-coverage.md)) |
| Cliff sensors | **A front pair, each on a printed block with its aim built in**, drawn 15° forward and re-aimed by reprinting within 15–20° ([ADR-0034](adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)) | **No sensor selected**: the bodies are placeholders. The chosen sensor's cone, taken from anywhere on its face, must fit inside 15° either side of its axis (`params.CLIFF_CONE_MAX`), which the band's notch is sized for at every aim ([cliff view](../chassis/studies/cliff-view.md)). Drawn in v3 at the chassis plan's step v3.7, computed, not built. A rear pair has room reserved and no mount |
| Compute / depth / display | Owned SER5 Pro / D435 / LCDwiki 7-inch | No replacement purchase justified |
| Runtime / interaction | About 2–3 h of development use; close-range calls | A requirement, not an achieved runtime |
| Form | Slim fixed stand, small tilting head, low heavy base | No lift; lighter where practical, not at the expense of rigidity |
| Exterior | **04B / Warm Simple** | Appearance and construction direction approved; not print-ready engineering |
| Head tilt | **A geared motor through a slip clutch**, the angle set by software from the camera through ROS 2, read on the head's side of the clutch ([ADR-0011](adr/0011-motorised-tilt-through-a-slip-clutch.md)) | Back-drivable, as ADR-0008 set; no motor, clutch, bearing or angle sensor selected |
| Mast load path | **Metal to the spine**: the column runs down to deck 1 on a 6061 base plug, and the mast bolts go through the spine to nuts ([ADR-0012](adr/0012-metal-mast-load-path-to-the-spine.md)) | Drawn in v3: the plug and its sixteen cross bolts' holes, the four mast bolts through deck 1 and the T-spine's pad to their nuts, the column from the flange up, its cable window a round hole ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)); its weakest link, the tube at that hole, holds the design case at 3.6× against the owner's 3.0×, and the restrained shove at 1.12× against 1.0× ([mast-foot fixing](../chassis/studies/mast-foot-fixing.md)). Computed, not tested. Its fatigue under a threshold crossing is the [Structure](#structure) section's |
| Design case and deck 1 | **The design case is the free-standing tip ×2**, and **the 515 N restrained shove is to be held without yield** ([ADR-0018](adr/0018-free-standing-design-case-and-held-shove.md)); the base plates answer to the plug's two targets ([ADR-0019](adr/0019-base-plate-targets-and-shove-restraints.md)). **Deck 1 is 6 mm** ([ADR-0017](adr/0017-wall-bounded-design-case-and-6-mm-deck.md)) | Drawn in v3 on the T-spine. Computed by statics, not tested: deck 1's section at the spine pad's front edge is at 7.55× in the design case and **2.99× under the shove**, nominal, straight ahead, and over every heading and restraint, on its near half, at **3.79×** and **1.06×** ([deck load](../chassis/studies/deck-load.md)). No FEA covers v3's base plates yet; the chassis plan's step v3.9 holds them to both targets |
| Bumper | **A sprung band** on guided slides with switches, its face standing proud of the skirt by its working travel and a tolerance ([ADR-0013](adr/0013-sprung-bumper-band.md)), **wrapped round each front corner to the side in one piece** on slides along X, its bottom edge notched in front of each front cliff sensor ([ADR-0034](adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)) | The 30 mm of travel is a requirement. v3 reserves the band's room as it sweeps along its stroke, at the chassis plan's step v3.7, and is 578 mm wide with it, inside the 600 mm target; the CAD's bumper itself is still a placeholder with no travel, and no slide, guide, spring or switch is selected. Each end runs on as a straight tail in a guide on the side panel, which is what lets it sense: a push square to its face drives it back out to 68.2–78.7° round each corner while its face does not rub, and only to 41.6–52.1° if it does, at an **ASSUMED** friction; past that it guards without sensing ([bumper wrap](../chassis/studies/bumper-wrap.md)) |
| Rear wells | **A printed PETG guard all round each drive tyre**, held to a gap rule now and to a published guarding standard before the build; the strip of each well inboard of the tyre stays open from below as the base's air inlet; the rear corners' foot over each well stays on the keyed lid ([ADR-0032](adr/0032-a-printed-guard-all-round-each-rear-tyre.md)). **Each guard is trimmed inside the outline at its back and round the rear corner, and stays printed and replaceable** ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)) | Drawn in v3 at the chassis plan's step v3.5, and trimmed at step v3.8, computed, not built ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). No guarding standard is filed yet; the [validation plan](validation-plan.md) lists the check, and the insert test their inserts' bearing |
| Tie brackets | **Each dropout's tie bracket is a 40 × 40 × 6 mm angle** ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)) | Drawn in v3 at the chassis plan's step v3.8, its upright leg spot-faced to 5 mm under each tie bolt's head, so the tie bolt keeps its length and its grip; computed, not built ([spine loads](../chassis/studies/spine-loads.md)) |
| Cooling | **A fan blowing in through a filter**; air leaves by the foot gap ([ADR-0014](adr/0014-filtered-intake-fan.md)) | No fan, filter or grille selected or drawn |
| PETG fixings | **A 6061 sleeve where a joint carries a clamp, an M3 heat-set insert where it only locates a part** ([ADR-0015](adr/0015-petg-fixings-by-what-they-carry.md)) | Extends ADR-0007; the insert's torque is provisional until the coupon |
| Build and fabrication | **v3 from part modules, v1 and v2 frozen, FreeCAD scripting** ([ADR-0016](adr/0016-v2-build-and-fabrication.md), [ADR-0030](adr/0030-two-motors-at-the-rear-two-casters-in-front.md)); **every printed part on the owner's Bambu Lab P2S**, 256 × 256 × 256 mm ([ADR-0028](adr/0028-every-printed-part-on-the-owners-p2s.md)), and a fiber-laser service for the 6061 | v1 and v2 frozen; v3 draws the rear drive with deck 1 as the drilled 6 mm sheet, the T-spine, ADR-0012's base plug, the rear guards and the front cliff pair's printed blocks, reserves room for the bumper band, a rear cliff pair, side windows, the motors' leads and the column's cables, writes preview DXFs of deck 1, the spine and a dropout, none for cutting, and exports the robot's frames and footprint for ROS; the P2S selected, not bought, and the laser service not engaged |

## Confirmed exterior — 04B / Warm Simple

See the approved reference
and [ADR-0002](adr/0002-warm-simple-exterior.md). Warm ivory and muted sage; a
wide, low rounded-rectangle base with a flat lid and separate panels; a slim,
straight, segmented mast cover; a small box-like 7-inch head with a removable
rear cover on a simple tilt yoke. Basic extrusions, pockets, holes and modest
fillets rather than sculpted surfaces.

- The concept renders are **appearance only**: caster placement and size,
  wheel clearance and proportions are not dimensional evidence.
- [ADR-0030](adr/0030-two-motors-at-the-rear-two-casters-in-front.md) amends
  the rear outline: the base runs 40 mm further back on R50 corners round the
  drive wheels and stands on two casters, which v3 draws.
- **Only the bare structural column crosses the LiDAR band** (about
  Z 258–320, scan near Z 296). No ribs or posts in it.
- The mast cover is **52 mm** square over the 40 mm tube, in three segments
  with a rear cable channel, from Z 320 to the column top
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)).
- The shells are cosmetic: every load needs a checked structural path, not
  a shell.
- The approval implies no purchase and no print release.

### Order the full motor part number

The owner once wrote "ZLAC8015D -L V3.0": the **driver** is the ZLAC8015D and
the **motor** is recorded separately. The base part number is ambiguous and
the variants are not interchangeable.

| Variant | Rated | Axle | Status |
|---|---|---|---|
| **ZLLG65ASM250-4096 V2.0** | 6 N·m / 160 RPM at 24 VDC, 3.75 kg | M16 × 1.5, 12 mm flats | ✅ **selected** |
| ZLLG65ASM250-L V3.0 | 5.5 N·m listed, 2.95 kg | M14 × 1.5 | 🔴 rejected — the dropouts are cut for M16 |
| ZLLG65ASM250 V3.0 | 4 N·m / 500 RPM | — | 🔴 a different motor sharing the base number |

The filed drawing governs, not the web listing. Still confirm the encoder
counts per output revolution and the pinout.
[Manufacturer table](https://www.robotmotor.com/zltech-6-5inch-24v-48v-150w-120kg-bldc-electric-hub-servo-motor-for-distributed-robot-product/)

## Layout and size

- About 1.3 m tall with the small 7-inch head. The rounded base is the
  packaging envelope, 580 × 500 mm, with R150 corners in front and R50 at the
  rear round the drive wheels (ADR-0030); do not shrink it without a
  packaging check.
- **Size target (owner):** pass a **600 mm** gap. The owner set aside the
  800 mm turning target for the rear-drive layout (ADR-0030). v3 passes
  **578 mm**, set by the bumper band wrapped round each front corner to the
  side (ADR-0034), where the casters' swing alone would set 523. It turns on
  the spot about the middle of its drive axle in **1068 mm**, set by the
  band built to its reserved room, its farthest point 16.9° round each
  corner, so wrapping it to the side does not change that; without the band
  the front casters' swing would set 1043, not the deck's corners
  ([base envelope](../chassis/studies/base-envelope.md),
  [build-layout-v3.md](../chassis/build/build-layout-v3.md)). A 500 mm gap
  is not available: the base itself is 500 mm wide, and the band wider.
- **Casters: an assumed stem version, provisional stations.** The model
  carries a **stem version** of the confirmed wheel, which the owner has
  asked the seller for, with a **40 mm** trail: the pair at **+215**,
  **Y ±170**, kept for its front support. On v3 the confirmed top plate
  mounts only inboard of them, at about +165, Y ±165, and the best stem beats
  the best plate by 3.17° at the casters' edges. The search's best stem
  position, 195 / ±205, is 2.16° steeper there than the model's, with 20 mm
  less front support, and no caster position changes the backward tip over
  the drive axle, which sets the worst margin
  ([base envelope](../chassis/studies/base-envelope.md)). The swivelling
  wheels clear the placeholder bumper, the tyres and the cliff sensors'
  bodies, swept over every aim a printed block may take, by 5.5 mm at the
  least. Each stem's boss
  lands inside deck 1 ([build-layout-v3.md](../chassis/build/build-layout-v3.md)),
  **29.5 mm** from the edge
  ([caster-dropout fixing](../chassis/studies/caster-dropout-fixing.md)).
  ⚠️ The stem, its bolt and the trail are **assumed** until the seller
  answers; the cliff clearance is to the placeholder sensor's body, and a
  real sensor's view is wider: at the cone a chosen sensor may have, it
  clears the sweep by 0.82 mm. The stems' nuts, a washer, a nut and two
  threads, stand under the mini PC's and the power block's 6061 trays, which
  clear them by at least 1 mm
  ([ADR-0026](adr/0026-deck-1-hold-downs-on-6061-into-its-thread.md)); a
  longer stem from the seller would lift both trays.
- **The rear wells are guarded**
  ([ADR-0032](adr/0032-a-printed-guard-all-round-each-rear-tyre.md)). Each
  drive tyre turns in a well cut from deck 1, open to the side, and stands
  11.6 mm inside the outline. A printed guard all round it, behind, outboard
  and ahead, is a solid band from 4 mm off the tyre out to the skirt wall,
  its top **2.0 mm** under the skirt's foot, with a pocket 4 mm round the
  motor's outboard end cover, which stands 12.6 mm past the tyre; it stands
  4 mm or more off the tyre and both the motor's ends. It closes the well's
  side, so every gap a finger reaches is reached from below: past the guard,
  and up the strip of the well inboard of the tyre, between the motor's
  inboard end and the guard's blocks, which a probe **21.0 mm** across
  passes from the floor to the foot flange's top. That strip stays open as
  the base's air inlet, and up it a finger meets deck 1's well edges, behind,
  ahead and inboard, and the rear corner panel's foot flange. The tyre's
  narrowest gaps are **4.00 mm**, with the axle at the top of the dropout's
  slot; set lower, they widen, up to **11.88 mm** at deck 1's edges with the
  axle at the bottom, and they taper as the tyre turns into them, driving
  forward or reversing. Deck 1's inner edge is a shear point instead, where
  the motor's inboard end turns past it, **8.60 mm** off at its nearest at
  every slot setting; it does not taper. At the drawing's nominal tyre no
  gap between what turns and a fixed edge within reach closes below 4 mm,
  and that nominal 4.00 is the rule's figure exactly, with no allowance for
  cutting, printing or runout. At the drawing's tolerance on the tyre the
  least gap falls to about **3.00 mm**, so one delivered motor is measured
  before deck 1 is cut. Each guard's back stays inside the plane the floor
  takes in a backward fall, taken at a rolling radius 3 mm short of the
  drawing's, **ASSUMED** for the drawing's tolerance, the tyre squashed and
  its wear, so deck 1's rear edge still lands first; and it slides out
  sideways with the skirt panel off and the wheel on
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). Its back and
  its rear corner are trimmed **2.00 mm** inside the outline
  ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)),
  so a wall behind meets the skirt, the lid and deck 1 first: at every
  heading and slot setting each guard stands **1.77 mm** or more inside
  what of the outline stands flush
  ([restrained push](../chassis/studies/restrained-push.md)).
  ⚠️ Held to a gap rule only: no guarding standard is filed, and gaps this
  size let a finger in rather than keep it out, so a standard may not accept
  a 4 mm rule. The check before the build judges every one of these gaps,
  and closing the strip is the fix if they fail
  ([validation plan](validation-plan.md)).
- **The payload on deck 1**
  ([deck 1 packing](../chassis/studies/deck1-packing.md),
  [hold-downs](../chassis/studies/hold-downs.md)). The ZLAC8015D driver
  stands across the robot at X 67…98, Y ±75, in front of the column,
  between its base plug and the mini PC and the power block, each channel's
  end facing its own motor, the right channel's at Y −75
  ([ADR-0033](adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)). It bolts by its own
  flange to a 6061 upright, whose web stands 2.0 mm in front of the base
  plug's flange and runs 4 mm past each of the driver's ends, with a foot
  10 mm thick back from each end beside the flange, each screwed into deck 1
  by one M4 × 16. The upright's least hold is its web's end strips, which
  first yield at **211 g**, below its slide on its two screws at 294 g.
  Deck 2 closes over the driver, **3.70 mm** above its terminals' reserved
  room and 17.0 mm over its body, so the plugs on its top, J3, J4 and J5,
  are **ASSUMED** right-angle plugs, their wires led back over the upright
  into the column's cables' room, and go in before deck 2. To reach them
  later, the mini PC's stack comes out, the driver slides 34 mm forward off
  its upright, and it lifts out with the front lid plates and the LiDAR off.
  With everything on, no tool reaches either pair of the base plug's front
  cross bolts; with the driver off its upright, an L-key reaches both
  through 11 mm holes in the web
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). The owner keeps
  its top plugs reached that way, not by a removable strip of deck 2
  ([ADR-0033](adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)).
  Its supply, DC and GND, is taken at its left end alone and its brake
  resistor's wires leave its right end, both **ASSUMED**; the resistor is
  not placed. ⚠️ Nothing checks how the driver's heat leaves it: the build
  gives only the gaps round it, 4.0 mm to the mini PC's frame in front,
  17.0 under deck 2, and 23.6 and 61.7 past its ends, its back on the
  upright's windowed web. The pack stands at X −218 on deck 1's tapped rows,
  16 holes, 8 a side 10 mm apart, which take its posts at every station from
  X −248 to −208; its bars, 55 and 85 mm in from its rear end, each take half
  of it at every one. With its busbar ends **ASSUMED**, no row ahead of
  X −218 holds the pack, so the rows can only move it back, giving lead
  away ([Stability](#stability)). Its main terminal post goes at its rear
  end and takes 25–40 mm more there, **ASSUMED**: at 25 mm the drawn
  station fits at every busbar allowance, at 40 mm only with none. The mini
  PC with the control shelf over it and the power block stand ahead of the
  driver.
  Rooms are reserved for the motors' leads and for the column's cables round
  the driver's ends; no cable is drawn.

## Stability

v3's figures, computed from the model and its studies, and cross-checked in
MuJoCo on the drawn model, on ASSUMED contact and grip
([v3 in the sim](../chassis/sim/v3-in-the-sim.md)).

- The model: **28.65 kg, CG Z 248 mm, CG X −36.7 mm** from the mast's
  axis, **143.3 mm** ahead of the drive axle, every fastener in it, with the
  pack, the electronics and the power block all on deck 1. It tips sideways
  at **33.8°**, over the edge that slants from a tyre to a front caster,
  forward at **40.5°**, and backward at **30.0°** over the drive axle,
  against the 27° ADR-0030 keeps
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)).
- **The all-heading worst is the backward tip over the drive axle**, the
  CG's 143.3 mm lead, at **30.05°**, and no caster position changes it. On
  the level it takes **5.675 m/s²** of forward acceleration, 11.3× the
  0.5 m/s² design value
  ([caster stability](../chassis/studies/caster-stability.md)).
- **The sim agrees.** On a tilt table MuJoCo tips the drawn model backward
  at 30.03° and forward at 40.40°, and a steady push at the head tips it
  backward at 33.5 N, each within a few per cent of layout B's, the record
  v3's layout was chosen from
  ([v3 in the sim](../chassis/sim/v3-in-the-sim.md)).
- 🔴 **The tyres do not slip first.** Pushing harder moves weight off the
  casters onto the drive tyres, so their grip grows with the demand: they
  hold to the tip at any traction of 0.578 or more, the CG's lead over its
  height. So the commanded acceleration cap, **2.71 m/s²**
  (`params.ACCEL_CAP_MS2`), **enforced by the controller**, and ADR-0031's
  software tilt-stop are all that keep v3 from tipping itself backward; the
  motors could deliver **14.5 m/s²**. v3's own figure for the cap, the
  demand held 1.5× inside the tip angle, is **2.75 m/s²**, and 2.52 with the
  CG 10 mm further back, so 2.71 stands while the CG leads the axle by at
  least 0.571 of its height, 141.5 mm: v3's is 0.578, **1.8 mm** of lead
  to spare
  ([caster stability](../chassis/studies/caster-stability.md)). So the cap,
  too, is recomputed from the weighed CG
  ([ADR-0033](adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)). It
  bounds the commanded value, not tracking error or overshoot, and it bounds
  braking while reversing too, an emergency stop included: that is a
  forward acceleration, which leans the robot back over the drive axle as a
  start does, and the tyres hold to the tip, so nothing but the cap stops
  it. Not frozen: traction is untested, and a bump, a step or a caster
  against an edge is not in the bound.
- **The nose rule, as a moment**
  ([ADR-0031](adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)):
  with the drive wheels blocked, as against a step, two motors at 12.9 A,
  the most a channel is set to, at the working 1.27 N·m per amp taken 10 %
  high, give **36.0 N·m**, and in each pose the body turns about the drive
  axle. At v3's own mass the CG must lead the axle by **128.2 mm** on the
  level; with the casters on the 20 mm protector's top, by **137.5 mm**, and
  crossing it obliquely, a tyre and the opposite caster on its top, by
  137.1, the robot then on three wheels with 10.3° of lean before it rocks
  onto the fourth; neither binds. Facing up a 1:12 ramp it must lead by
  **142.1 mm**, the binding lead, above the cap's 141.5. It leads by
  **143.3**: **1.2 mm** to spare on the ramp and 5.8 on the protector
  ([caster stability](../chassis/studies/caster-stability.md)). A protector
  on the ramp itself, which ADR-0031 does not name, would ask 152.1 mm,
  8.8 mm more than v3 has: a known case, not a requirement.
  The pack's tapped rows add no lead to a real pack: the binding lead holds
  with the cells' rear face at X −230.2 or forward, and with its busbar ends
  at an **ASSUMED** 5–8 mm no row ahead of the drawn station, X −218, holds
  the pack. The rows move it back, giving lead away, if the built CG leads
  by more than the rule needs
  ([deck 1 packing](../chassis/studies/deck1-packing.md)).
- **The peak current is set from the weighed CG and the measured torque per
  amp**
  ([ADR-0033](adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)). If
  the built robot's lead falls short of the nose rule in any named pose at
  its weighed mass, each drive channel's peak is set lower than 12.9 A until
  the rule holds; 12.9 A stays the most a channel is set to. ⚠️ **The
  motor's torque per amp of driver current is unmeasured**: its drawing
  gives 6 A for 6 N·m and 18 A for 18 N·m, 1.0 N·m/A; the repo's working
  figure, 1.27, is the drawing's back-EMF constant in SI units; and if the
  driver's amps are RMS it is about 1.8. So each 0.1 A is **0.79 to
  1.41 mm** of the lead the ramp asks, 1.00 at the working figure, and the
  model's lead holds the rule up to 16.53, 13.02 or 9.20 A across the
  three. v3's own sim crossed the step and the protector, both ways and at
  every speed it ran, with each motor held to 10.55 N·m, which takes
  **11.7 A** at the drawing's figure less 10 %, while
  at the upper case the rule holds only to 9.2 A: no one setting covers the
  range until the torque per amp is measured. Below 12.84 A at the working
  figure the acceleration cap's rule binds instead, so a lower peak buys
  nothing more for the nose rule. The assumed masses alone could move the
  built CG by about **−9.4 / +6.7 mm** of lead, taken together as a
  root-sum-square, and by −20.8 mm with every one at its low end, which at
  the working figure would ask the peak down to about **12.1 A** and
  **10.9 A**. They move the backward tip too: with each taken the way that
  lowers it, the tip falls to **26.54°**, under ADR-0003's 27°, and no
  current changes that
  ([caster stability](../chassis/studies/caster-stability.md)). The weighing
  must resolve the 1.2 mm margin: four scales, one under each wheel, each
  reading to ±0.049 kg, at the final slot setting, and the CG's height from
  a second weighing with one end raised. A locked-wheel bench test measures
  each motor's stall torque at two or three settings, and the peak is set
  from that and the weighed CG ([validation plan](validation-plan.md)).
- **It can push itself over backward at an overhang.** Its drive axle is the
  edge it tips over, so its tyres keep their grip as its nose lifts: when its
  mast meets a desk's edge and the drive keeps pushing, it goes over, where
  v2's drive wheels lift and the push stops. The owner chose a software
  tilt-stop, not an anti-tip skid
  ([ADR-0031](adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)), so
  until that exists and is tested, only navigation keeps v3 clear. In the
  sim the drawn v3 goes over at ADR-0031's desk edge, 715 mm up, 0.75 s
  after first contact at the cruise cap, and there a square edge anywhere
  from 559 to 1084 mm and 1119 to 1222 mm up takes it past its balance. The
  limit that saves it falls with the edge's grip and has no floor, still
  falling at a frictionless edge: from a 0.20 grip up a braking stop must
  act by **20.1°** of base pitch, 0.34 s after first contact, the base
  pitching 78°/s, and over every grip by **12.3°**; at the edge's ASSUMED
  0.5 a brake binds at 32.0°. One that only releases the motors rests on the
  floor's drag and must act by 14.0° and 10.5° on the same terms, 16.3° at
  0.5. Those are limits computed on the model with only an ASSUMED 1.0°
  margin, so the software phase sets its trigger below them by what its
  detection and the driver take. A trigger that low sits within a few
  degrees of the nose's own rise crossing the cable protector at the cap,
  about 10°, where at 0.2 m/s the nose rises about a third as far, and known
  thresholds are crossed slowly.
  A saved robot rests leaning on the edge with little in hand, so the drive
  then backs it out, which at 0.10 m/s stands it up. Under an edge up to
  450 mm high, at 1100 mm, or turned at 1300 mm, it wedges short of the
  braking trigger with the drive pushing on: the tilt-stop never acts there,
  so the owner chose a **stall stop**, the software stopping the drive when
  it pushes without moving, within a time a bench test sets
  ([ADR-0036](adr/0036-stop-the-drive-when-it-pushes-without-moving.md), [overhang](../chassis/sim/overhang.md)).
- **Forward, no rigid wall tips v3 over.** To go over its front casters'
  contacts the CG must rise 78.14 mm, **21.96 J**; the robot carries 8.06 J
  at the 0.75 m/s cruise cap, and at most 10.28 J with its motors' and its
  caster wheels' spin counted, and while its tyres are down it only slows.
  By angular momentum, taken rigid, it reaches its contacts with at most
  2.29 J. Over a side edge, the least barrier, 14.21 J, still stands above
  what it carries, so no wall met at any angle puts it over at the cap
  ([caster stability](../chassis/studies/caster-stability.md)). The forward
  tip does not rest on the bumper. What rests on the stop is only whether
  the rear tyres stay down for an instant: an even stop of at least
  33.5 mm at the cap, twice that if spring-like. The band's 30 mm of
  travel, braking evenly on its own, is 3.5 mm short of it, and the flush
  placeholder has none, so on the model as drawn the rear tyres lift for an
  instant in a hit, when they neither drive nor brake; the band's design
  and a measured stop settle it
  ([caster stability](../chassis/studies/caster-stability.md)). The 30 mm
  of working travel stays the owner's requirement on the bumper (ADR-0013),
  which in the CAD is still a placeholder, flush with the skirt, inside the
  band's reserved room.
- **The build keeps the floor-level check** over an **ASSUMED** 50 mm even
  stop, the most any share of it between the wall and the tyres' braking
  can ask: the front casters' contacts stand **211.7 mm** ahead of the CG,
  and 0.8 m/s, the brief's speed, is **6.4 m/s²** and needs **162 mm** of
  front support, **50.1 mm** to spare; at the cruise cap, 69.7 mm. Every
  head height from 1200 to 1800 mm stops the wall, the tallest with 5.7 mm
  to spare, but from a 1600 mm head the backward tip falls under 27°, to
  26.2° at 1600; the head is at 1200
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). The check
  takes the robot rigid: with the head lagging on its column, a bound, the
  rear tyres lift at 0.8 m/s over that stop and stay down at the cap, 17.3 mm
  to spare ([caster stability](../chassis/studies/caster-stability.md)).
- ⚠️ **On carpet the robot tips before it rolls**: rolling needs 50.6 N at
  μ 0.18, tipping 33.6 N. On a hard floor (μ 0.03, 8.4 N) it rolls away
  ([restrained push](../chassis/studies/restrained-push.md)).

## Structure

- **v3's rear axle hangs from a T-shaped spine**
  ([ADR-0031](adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)): one
  6 mm 6061 plate under deck 1, **1.09 kg** as drawn: a pad under the base
  plug's flange, which takes the four mast bolts; a stem as wide as the pad,
  200 mm, bolted to deck 1 by four M6 with socket heads; and a cross-bar at
  X −240 to −120 round the drive axle, which carries the dropouts' tabs in
  its notches and holds deck 1 down to the tie brackets. It is cut clear
  under 18 of deck 1's taps, the pack's rows' 16 and the driver's upright's
  feet's 2, and tapped M3 six times for the motors' lead clips: along the
  pack's rows the holes take **12.0 %** of its section and **30.0 %** of the
  cross-bar's own 120 mm, and across it the most any section loses is
  9.2 %, at X 44, so the v3.9 FEA models them
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). Each dropout
  is 120 mm wide, for the strike of reversing over a step, with the axle in
  a ±5 mm slot. ✅ The owner keeps the plate at 6 mm, which also sets
  `BRK_T` for both dropouts; the v3.9 FEA sets the spine's final size.
- **By hand it carries the mast's couple to the axle**
  ([spine loads](../chassis/studies/spine-loads.md)). Sideways, the side
  couple reaches the floor at the tyres, 55 mm outboard of the dropouts, and
  the cross-bar at the stem's edge holds the design case at **4.34×** and the
  restrained shove at **1.36×**, one tyre lifted off the floor by a pinned
  base; the stem and deck 1, taken apart, hold **5.39×** and **1.68×**, and
  deck 1 alone would be at 1.00× under the shove. Fore-aft the stem bends at
  **17.2×** and **6.1×**. The tab joint carries the tyre's offset, 58 mm
  from the tyre's centre plane to the plate's mid-plane, as a moment, which
  bends the tie bracket's upright leg at **2.42×** under the shove straight
  across. Swept over every heading and every restraint deck load takes, the
  weight in, each member the sweep reads holds both targets, the cross-bar
  at the stem's edge least under the shove, **1.14×**, and the leg at
  2.04×; at a wall behind, with the stop at one tyre, the leg falls to
  1.36× (below), and the cross-bar along the pack's rows is not met by
  hand (below). Flat strips with no stress raiser: a floor,
  not a target ([spine loads](../chassis/studies/spine-loads.md)).
- **Deck 1 is 6 mm 6061-T6 sheet**, one piece, 3.935 kg
  ([deck load](../chassis/studies/deck-load.md)): the material is
  [ADR-0004](adr/0004-aluminium-deck.md)'s and the thickness
  [ADR-0017](adr/0017-wall-bounded-design-case-and-6-mm-deck.md)'s.
- **The design case is 171.3 N·m at the foot**: the largest push the robot
  resists free-standing before it tips, **80.5 N** at its most stable
  heading, ×2 for a shove
  ([deck load](../chassis/studies/deck-load.md)). The span passes by a
  factor of tens.
- **Every fore-aft couple reaches the floor through the drive axle and the
  front casters**: a wheel on a floor hands the chassis a force and no
  moment. Forward of the T-spine's pad deck 1 alone carries the casters'
  reaction back to it, and statics puts its section at the pad's front edge
  at **7.55×** in the design case and **2.99×** under the restrained shove,
  nominal, straight ahead. Behind the pad the stem carries it to the axle.
  Every heading, each caster in each way it can trail, and every restraint
  that reaches the shove are swept: held at the drive wheels, pinned at the
  casters, the way a backward shove needs, and pinned at all four. There
  the section holds the design case at 5.84× nominal and **3.79×** on its
  near half, and the held shove at 1.53× and **1.06×**, the least being the
  near half under a shove well off ahead, on a base pinned at all four
  ([deck load](../chassis/studies/deck-load.md)). Both are nominal; the
  stress gathers toward the pad's corners above them, which no reading by
  hand bounds, and the v3.9 FEA looks there first.
- **Every link from the column to the floor** stands in one table
  ([mast-foot fixing](../chassis/studies/mast-foot-fixing.md)): the plug's
  weakest is the tube at its cable window, 3.6× and 1.12×; below the flange
  the weakest base plate is deck 1's near half, 3.79× and 1.06×; and at a
  wall behind, a stop holding the tyres, the tie bracket's upright leg at
  1.36× and the dropout beside its slot at 1.65×. 🔴 **The cross-bar along
  the pack's rows is not met by hand**: the line of clearance holes under
  the pack's tapped rows crosses its chord where the arm's moment turns
  into the stem's twist, and its three readings, 2.81 to 5.94× in the
  design case and 0.88 to 1.87× under the shove, straddle both targets,
  the harshest under both and the best, deck 1 sharing at its bolts, at
  3.34× and 1.04× ([spine loads](../chassis/studies/spine-loads.md)); the
  v3.9 base FEA, which models the holes, decides it, as the owner chose
  ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).
- ⚠️ **No FEA covers v3's base plates yet.** The chassis plan's step v3.9
  runs one against ADR-0019's targets, 3× in the design case and 1.0× under
  the shove, each wheel held at a point, with Phase 3's open review findings
  carried into it and what v3.8's hand models leave to it: the column's
  stress at its round hole and its cross-bolt holes, the tie bracket's leg
  and the tabs with contact, the dropout beside its slot, the cross-bar
  along the pack's rows, deck 1 at the pad's corners, and a wall's reaction
  at a rear corner, over the well and off it. v2's base FEA held v2's
  plates, with its spine's ears, at both
  ([base FEA](../chassis/build/fea-base-v2.md)). The bolts' slip and
  prying need contact, which a linear FEA does not model; the push test in
  the [validation plan](validation-plan.md) settles them.
- **The restrained shove is to be held without yield.** No ordinary
  restraint escapes the tipping bound: a jammed caster or a doorsill stops
  the rolling, not the overturning (the robot still tips at 33.6 N), and a
  downward pull acts inside the support polygon. A wall does not either: the
  robot slides out from it, at **102 to 182 N** at the head depending on the
  contact nearest the wall — a 20 mm cable protector behind a caster
  included, since the caster climbs it. A drive tyre crosses a stop only by
  rolling over it, so beside a tyre at a side wall a cable protector holds
  it. Otherwise only a stop at least **43 mm** tall behind a caster, or
  78 mm behind a drive tyre at a wall straight behind — a raised threshold,
  furniture, a foot jammed there — or a base **pinned down** defeats the tip,
  and then the push is the person's, about **515 N** for a 75 kg adult on
  normal shoes. Held down at its wheels and pushed forward, the base needs
  **1573 N** pulling them down,
  a pinned base, not a foot on it; pushed backward, a base held at its wheels
  is not held at all, since the drive axle is its rear edge: only a base
  pinned at its casters, or a stop at a wall behind it, takes the shove that
  way. First to yield under the shove is the column at its cable window, its
  round hole taken its whole width at its foot, a bound, at **579 N**,
  1.12×; deck 1 at the pad's edge yields at 1539 N, nominal
  ([restrained push](../chassis/studies/restrained-push.md)).
- 🔴 **Against a wall, the shove lands on the lid's edge and the stop.**
  Straight back, the drive tyres held by a stop too tall for them to climb,
  it is **3202 N** on the lid's edge and **2687 N** on the stop, shared by
  the tyres and taken up into the dropouts; straight ahead, the casters held
  and trailing inward, **2624 N** and **2109 N**. Ahead, a front caster
  trailing toward a wall reaches up to **36 mm** past the lid's outline, so
  the wall can meet its wheel first; the base then tips back about it, by up
  to **10.1°** under **50 to 84 N** at the head, until the lid meets the
  wall, which it does before the head at every heading
  ([restrained push](../chassis/studies/restrained-push.md)). The lid is
  clamped to the skirt's top edges and keyed across its seams, so it carries
  the edge's share to the side walls in its own plane, and the v3.9 FEAs
  take these reactions into the base and the skirt.
- **A wall behind the robot**, swept over every rear heading
  ([restrained push](../chassis/studies/restrained-push.md)). No wheel
  reaches past the outline, the tyres standing 11.6 mm inside it, and every
  part above the lid stands 8.2° of lean or more inside its edge, so the
  base's outline meets the wall first: the skirt's face and the lid's edge,
  and deck 1's edge with them but over a wheel well, where deck 1 is cut
  back up to 9.32 mm and the skirt's L-corner, with no deck under its foot,
  takes the wall with the lid. Each rear guard stands 1.77 mm or more
  inside what stands flush at every heading and slot setting. Backed against
  a wall, the robot slides out at 42.5 to 130.7 N unless a stop holds its
  tyres; held so, the shove puts 3042 to 3202 N on the wall and up to
  2687 N on the stop; a foot is the likely stop, and it meets one tyre
  alone. A stop 112 mm tall or more meets each rear guard's front block
  13.5 mm before its tyre, so the guard takes the push first, 2687 N on
  one, past its friction and inside its inserts' bearing, untested. By hand every link from the tyre to the cross-bar holds the
  shove at 1.0×, the tie bracket's upright leg least at **1.36×** at 141°
  with one tyre stopped, the tabs not bearing, and the dropout beside its
  slot at **1.65×**; the v3.9 base FEA, with contact, settles both. 🔴 The
  motor carries **366 %** of the only load its drawing gives, its
  "Maximum Load" of 150 kg a pair, on one tyre, the stop's push across
  runs along its axle, and with the stop at one tyre the axle bends at the
  dropout at **600 MPa**; nothing filed rates either, nor gives the axle's
  material: the vendor's to answer.
- 🔴 **Tipping over costs only about 14.2 J**, sideways, over the edge from
  a drive tyre to a front caster about the support's own points, the CG
  rising just 50.55 mm; over the caster's scaled trail and a CG 5 mm off
  the centreline, both **assumed**, **12.44 to 14.21 J**. Backward over the
  drive axle it costs 15.31 J, the CG rising 54.5 mm
  ([fall case](../chassis/studies/fall-case.md)). The load on the foot in a
  backward fall spans **0.6× to 61×** the design case over the stopping
  distances considered, so a fall is unproven either way; it is a
  don't-fall-over problem — base width, CG height, tilt detection, speed —
  not a spine thickness one. No FEA and no drop test.
- **The column stands on a machined 6061 base plug**
  ([mast-foot fixing](../chassis/studies/mast-foot-fixing.md)), so the whole
  mast load path is metal (ADR-0012): a 120 mm square flange on deck 1, and a
  solid spigot up inside the tube joined to it by sixteen M6 cross bolts,
  12 mm long, each filling 9.8 mm of a thread tapped 10 mm deep. The four M6
  mast bolts at X, Y ±45 go through the flange, deck 1 and the T-spine's pad
  to nuts, take a full preload and hold the restrained shove at **1.90×**
  against separation; the sheet is clamped, not bearing. Checked over every
  heading, the weakest link is the tube at its cable window: **3.6×** in the
  design case against the owner's 3.0×, and **1.12×** under the shove
  against 1.0×. A square tube is weakest across its diagonal, and the
  column's own uncut section there is 1.41×. The cables leave the tube by a
  round hole 20 mm across in its front face below deck 2
  ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)),
  which leaves them less room than a square of its width would: only a
  plug whose section's diagonal is 20 mm or less passes it, and their route
  through it is still to be drawn. Round the column's foot a printed
  shroud carries deck 2.
- 🔴 **Crossing the 20 mm cable protector at the 0.75 m/s cruise cap fails
  the column's foot in fatigue**
  ([threshold crossing](../chassis/studies/threshold-crossing.md)). Every
  wheel pair leaves the protector at its crest and lands hard past it; each
  strike is over before the mast can follow, so the column rings, and its
  round hole and the cross-bolt holes under it carry the bending. On the
  assumed life, 20 crossings each way a day for ten years, the drawn
  column's margin is **0.25 to 0.28×** on the best estimate, **0.13 to
  0.37×** over the range. The holes stand level with the round hole, at
  0.99 of its stress, so turning the hole into a side face or leaving the
  window out gains 1 % at their assumed factor, and a 3 mm wall 17 to
  18 %: no change to the column a build can make meets the life at the
  cap. So **known thresholds are crossed slowly**, a requirement on the
  software phase, its speed set from the crossing test and the v3.9 FEA
  (`decisions.SLOW_KNOWN_THRESHOLDS`,
  [ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md));
  the arithmetic's 0.22 to 0.25 m/s is not a limit. ⚠️ An unplanned
  crossing at the cap costs the column 4.4 to 9.9 % of that life on the
  ADM's design curve and 0.22 to 0.33 % on Yahr's 6061-T6 curve, an order
  and not a life
  ([threshold crossing](../chassis/studies/threshold-crossing.md)).
- **The strikes of a crossing, on the dropouts and the casters**
  ([threshold crossing](../chassis/studies/threshold-crossing.md)). By
  hand every member holds 1.0× in every strike, the cross-bar at the stem's
  edge weakest at **2.21×** in the hardest landing and 1.64× even on a
  rigid contact; its repeated strikes, taken on the bare bar, are
  unsettled, and deck 1's share, which the v3.9 FEA finds, decides them.
  The hardest strike on a tyre over the protector is 999 N, 1.36× the
  736 N a motor that its drawing's 150 kg a pair gives, which names no
  shock load. The casters'
  strike puts 0.39 to 0.86× the filed rating on each, the stem bolt at
  3.4 % of its proof; whether the caster takes a strike is the seller's to
  answer.
- **Caster and dropout fixings**
  ([caster-dropout fixing](../chassis/studies/caster-dropout-fixing.md)). The
  assumed stem caster's one M12 bolt sees **393.3 N** of tension climbing a
  step, **1174 N** in the design case, **3459 N** with a stop holding it at
  a wall, 7.1 % of its proof load, and at most **5216 N**, **10.7 %**, with
  a caster pinned and pulled down. The 6 mm sheet **cannot take its
  thread**, so a nut and washer on top of the deck, or a doubler.
  🔴 **The caster may be over its rating under the held-down shove**: a near
  caster carries **0.79×** the **120 kg** filed if the base is rigid, up to
  **1.41×**, 169.0 kg, if it takes the shove alone, and over every heading
  and restraint up to **1.81×**, on a base pinned at all four; on the
  catalogue row's own 80 kg each is 1.50× higher, and no rating covers a
  caster pulled down. The v3.9 FEA finds how the twist splits, and the
  rating is for the seller, with the stem question. Each dropout's tab
  joint is held by a **40 × 40 × 6 mm 6061 angle**, spot-faced to 5 mm under
  each tie bolt's head
  ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)),
  which also catches the robot being lifted by its mast.
- **The column is a 40 × 40 × 2 mm 6061-T6 tube**, free for 856 mm above the
  base plug. **24.2 N/mm**, **0.6 mm** of head sway at 6.4 m/s², a
  **16.8 Hz** first mode, 11× the drive wheel's 1.47 Hz
  ([column stiffness](../chassis/studies/column-stiffness.md)). No
  document sets how much sway, or how low a mode, is acceptable.

## Shells, lid and head

- **The base skirt is eight 4 mm PETG panels**
  ([ADR-0021](adr/0021-four-mm-skirt-wall.md)), each standing on a **14 mm
  inboard foot flange** bolted to deck 1, so that every printed part fits
  the P2S's 256 mm bed ([shell splitting](../chassis/studies/shell-splitting.md),
  [ADR-0028](adr/0028-every-printed-part-on-the-owners-p2s.md)). Each front
  corner is its R150 arc, cut at the tangent points. Each rear corner's R50
  arc is too short to carry a panel's land and laps, so its seams stand
  140 mm along the faces, at X −90 and Y ±60, and the rear corner panel is an
  L: its arc and a length of each face beside it (ADR-0031). Each panel's
  strip laps into the next with nothing fastening them, and the lid is eight
  plates on the same lines.
- **A skirt panel holds the 515 N shove on a 100 mm hand, anywhere on it,
  without yield, with the lid clamped to the panels' top edges**
  ([ADR-0020](adr/0020-structural-lid-and-skirt-load.md)). The skirt FEA
  held v2's eight panels to it at **1.51×** at worst, across the layers a
  standing print bonds, on the front face's middle, where the bumper's slide
  room leaves the foot unbolted, with the lid bolted to the seat and keyed
  ([skirt FEA](../chassis/build/fea-skirt-v2.md),
  [ADR-0029](adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)). Adding the share of each hand that the keys' 0.2 mm printed fit lets in before they bear, it is at **1.47×**. With the keys carrying nothing it would be
  at 0.95×, so the keys carry the hand too. v3's split, its L-shaped rear
  corners each on two foot bolts behind its well and its run over the well
  on the keyed lid, has had no FEA: the chassis plan's step v3.9 runs it.
  Computed, linear, not tested.
- **The skirt's feet are bolted**: 22 M4 class 8.8, 10 mm long, through
  6061 sleeves in the flange, each on a 12 × 1 washer, into a thread tapped
  through deck 1: FL 3, L 4, BL 2, B 2, BR 2, R 4, FR 3, F 2
  ([skirt fixing](../chassis/studies/skirt-fixing.md)). The worst pull is
  v2's skirt FEA's, **825 N**, under a wall's reaction on v2's keyed lid,
  and with prying the bolt takes **3.1×** that, PETG pull-through round the
  washer setting it; v3's own pull waits for the v3.9 FEA. Each head stands
  under the lid's seat, where an L-key reaches it.
- **The flange does not close.** Deck 1 is cut back at the wheel wells, so
  each rear corner panel, BL and BR, has **50.1 %** of its foot on deck and
  a **169 mm** run over its well, and stands on two foot bolts behind it;
  every seam lands on deck. With no lid, a strip of that run, its ends
  between pinned and fixed, reaches PETG's assumed 45 MPa yield at **308 to
  615 N** against a 515 N shove
  ([skirt loads](../chassis/studies/skirt-loads.md)). The owner chose the
  structural lid over a strip of deck 1 outboard of the tyre, which would
  fill the foot gap the fan's air leaves by, so the runs hang from the keyed
  lid, and [ADR-0032](adr/0032-a-printed-guard-all-round-each-rear-tyre.md)
  keeps them there: the v3.9 skirt FEA checks each run, and if it fails, the
  rear guard, the same printed part, grows a rail under the foot.
- **The rear guards are screwed up under deck 1**: each hangs round its
  tyre on four M3 × 12 countersunk screws, down through deck 1 and flush in
  its top, into M3 brass heat-set inserts in the guard, the joint that only locates a part
  ([ADR-0015](adr/0015-petg-fixings-by-what-they-carry.md)). Printed at
  30 % infill, deck 2's rule, **0.081 kg** each
  ([print plan](../chassis/studies/print-plan.md)). The insert holds
  **232 N** once the PETG has crept, where ADR-0015's provisional 0.2 N·m
  asks 333 N, as it does of every M3 insert, and the insert coupon settles
  it. That crept hold is **1175×** the guard's own weight on a screw, but
  ⚠️ no design load exists for it: the tyre runs clear of it, and a foot or
  a kick on it is bounded by nothing
  ([shell fixing](../chassis/studies/shell-fixing.md)). Each guard is
  trimmed 2.0 mm inside the outline at its back and round the rear corner,
  so a flat wall behind meets the skirt, the lid and deck 1 first. A
  skirting board or a ledge 112 to 130 mm tall still meets the guards'
  backs first, and their backs cannot move in: the tyre and the fall plane
  leave no room. The drive pushes no harder than its tyres grip, **157 N**,
  and one guard holds that by friction, **186 N** once crept; past friction
  its inserts bear on the PETG, **4720 N** a guard, untested
  ([shell fixing](../chassis/studies/shell-fixing.md)). On v3's own
  statics, reversing into it with the motors driving presses each guard
  with 61 to 63 N, or 122 to 125 N on one alone, inside its friction.
  Struck moving at the 0.75 m/s cruise cap, the guards alone stopping the
  robot, they stay inside their friction only over an even stop of
  21.7 mm or more, and inside their inserts' bearing over 0.85 mm or more,
  and nothing measured gives the stop's length; a shove holding the robot
  against the board by a stop at its tyres would put 6128 to 10454 N on
  each ([restrained push](../chassis/studies/restrained-push.md)). So the
  guards stay printed and replaceable: the insert test, not yet run, is to
  prove their inserts' bearing, the software phase reverses slowly near walls, the rear
  ToF watching, a hard shove against a skirting board may break one, and
  the bumper phase checks that a broken guard cannot jam its tyre
  ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).
  A side push at mid-span closes the band's 4 mm to the turning end cover
  at **504 N** as printed, its ends pinned; with them fixed, the band
  yields before its gap closes, its peak at the back block's foot reaching
  PETG's assumed 45 MPa first at **907 N** as printed, and its real ends,
  two screws a block, lie between
  ([shell fixing](../chassis/studies/shell-fixing.md)). The build's figures
  for the push take the thinnest section the whole span, so they are lower
  bounds on the solid part only. Its top stands 2.0 mm under the skirt's
  foot over the well and bears only if that run comes down 2.0 mm; a hand
  pushes the run sideways, along the gap, and no study bounds a load
  pressing it down, so 🔴 the v3.9 skirt FEA must model that contact or
  show the gap stays open.
- **The lid is eight solid PETG plates**, Z 250…253, **0.901 kg**, the rear
  corner plates L-shaped as the panels are, landing on a **14 mm seat
  flange** at each panel's top: **330 cm²**, 79 on the wall's top and 251 on
  the seat, and **2.0 mm** clear of the LiDAR pedestal, the nearest part in
  its band ([build-layout-v3.md](../chassis/build/build-layout-v3.md),
  [ADR-0009](adr/0009-lidar-rises-and-the-lid-gets-a-seat.md)). It is
  clamped to the seat by **33 M4**, each through 6061 sleeves in the plate
  and the seat to a nut on a washer held in a block under the seat, and none
  stands over a foot bolt's head or under the LiDAR's adapter. Two hidden
  printed keys join each corner plate to each face plate beside it, 16 in
  all, so the lid carries a wall's reaction to the side walls in its own
  plane ([ADR-0023](adr/0023-hidden-keys-join-the-lid-seams.md)) and holds
  the side faces' tops under a hand
  ([ADR-0029](adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)).
  [Base lid](../chassis/studies/base-lid.md) sizes the plates.
  The driver stands under deck 2, not the lid, its terminals' room
  **3.70 mm** under deck 2 and the skirt line, both at Z 250, and nothing on
  deck 1 reaches the band an inset lid would take; the
  owner kept the lid proud
  ([ADR-0020](adr/0020-structural-lid-and-skirt-load.md)), and an inset lid
  is the owner's to reopen.
- **The mast cover's segments** are closed sleeves **3.5 mm** clear of the
  tube, with a gap to the next, so a seam carries nothing
  ([ADR-0025](adr/0025-closed-mast-cover-on-screws-through-the-channel.md)).
  Each is held by **two M3** on its rear face, through its piece of the cable
  channel, the cover's wall and a printed pad, into **rivnuts in the column's
  rear wall**, so the channel has no fixing of its own and nothing is
  fastened in the LiDAR band. Pads inside each end centre it on the column.
  The segments go on before the top plug: slid down onto deck 2, they stand
  under the plug's cross bolts, which take button heads to fit the gap, and
  are then slid up and screwed. So a segment comes off the robot only once
  the head, the fork and the plug are off
  ([shell fixing](../chassis/studies/shell-fixing.md)). The head shell's
  joint to the yoke is a bearing, and none is selected.
- **The tilt axis sits over the column**
  ([ADR-0008](adr/0008-tilt-axis-over-the-column.md)), so the drive holds
  little and can be back-drivable: ADR-0008 put it at 0.045–0.097 N·m over
  the earlier −25…+15° range. No script computes it about the column axis
  yet — [tilt yoke](../chassis/studies/tilt-yoke.md) still takes the
  rear-bracket axis ADR-0008 replaced. The printed fork sits on a
  **6061 plug** in the tube: eight M4 cross bolts and a **100 × 100 × 6**
  flange, **0.309 kg**. The printed fork alone is **0.588 kg**
  ([print plan](../chassis/studies/print-plan.md)), and the whole yoke as
  drawn, the fork, its plug and their sleeves, **0.902 kg**. The head clears
  the fork by **3.00 mm** and the plate by **3.90**
  ([yoke fork](../chassis/studies/yoke-fork.md)).
  The drive is to be a geared motor through a slip clutch, the angle set by
  software (ADR-0011). ⚠️ No bearing and no drive are selected.
- **The tilt stops** ([tilt stops](../chassis/studies/tilt-stops.md),
  [ADR-0010](adr/0010-tilt-range-and-stops-on-the-plate.md)). The range is
  **−20…+10°**. A stop meets up to **28.3 J**, and the plug's cross bolts run
  out first at **194.3 N·m**, 3.59× the shove; a stop that only holds puts
  **120.3 N·m** on the column top and takes the cross bolts to **1.48×**. The
  stops are **80 mm posts on the plate**, which runs to X −78 and +60.
  🔴 **The PETG plate cannot carry them** — **1.05×** rear and 1.32× front
  against 3× — so a stop built for the joint's cap needs a **metal load
  path**, which is not designed.

## Sensors

- **LiDAR:** the A1M8 at X 245, scan plane Z 296, **349°** of clear arc;
  only the column blocks it
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). It is
  screwed into its own legs to a 6061 adapter plate, bolted through the lid
  into a printed pedestal on deck 1, so it comes off from above before the
  lid does ([ADR-0024](adr/0024-lidar-on-an-adapter-through-the-lid.md),
  [LiDAR mount](../chassis/studies/lidar-mount.md)).
- **ToF:** two VL53L5CX, on the front face and the rear face, tilted 6°
  down; each sees the whole band below the LiDAR plane from **357 mm** out,
  and nothing of the robot, the bumper band's reserved room included, whose
  top front edge stands 9.9° outside the front sensor's view. Turning on the
  spot, the two see **13.3 %** of the swept band at some height, and only
  its far rim behind the rear face whole, never the sides; six would see
  21.9 %
  ([ToF coverage](../chassis/studies/tof-coverage.md)). The rear has no
  bumper and no cliff sensor, so reversing rests on the rear ToF and the
  LiDAR, and the software phase reverses slowly near walls, the rear ToF
  watching, since a skirting board meets the printed rear guards first
  ([ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)).
  Aim, cover and board still need a bench test.
- **Cliff:** a front pair under deck 1's front edge, placeholders, no sensor
  selected, each on a printed block that aims it **15°** forward, re-aimed by
  reprinting within 15–20°
  ([ADR-0034](adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)).
  Aimed 15°, each meets the floor **148.2 mm** ahead of the front contact
  patch with the casters trailing, as they do driving forward, 160.1 at 20°
  and 115.0 straight down. Each caster's wheel trails its pivot whichever
  way it last rolled, so with the casters turned sideways the lead is
  108.2 mm, and leading, just after a reverse, **68.2 mm**. At
  `params.SIM_STOP_A`, **2.85 m/s²**, the hardest the sim's tyres stop the
  drawn v3 from 0.8 m/s at an **ASSUMED** grip of 0.8
  ([v3 in the sim](../chassis/sim/v3-in-the-sim.md)), after an **ASSUMED**
  20 ms of latency, a stop ends inside those leads at up to 0.86 / 0.73 / 0.57 m/s;
  at that grip the rear tyres alone stop the modelled robot at no more than
  3.00 m/s². That stop skids the drive tyres, the best case for distance,
  not a stop the controller commands: from the cap, after the 20 ms, the
  leads ask 2.11 m/s² with the casters trailing, 3.02 sideways and 5.28
  leading, the last two more than the tyres give, and ramped down at the
  controller's 2.71 m/s² cap the drawn v3 stops at 2.64 m/s² in 107 mm,
  leaving the stop path 56 / 2 / none ms
  ([v3 in the sim](../chassis/sim/v3-in-the-sim.md)). ⚠️ Arithmetic against
  a simulated stop, **not** a safe speed:
  the owner capped the commanded cruise at 0.75 m/s until stops are
  measured (ADR-0030), and aiming the pair forward does not lift it. With
  the casters leading, the braking alone from 0.75 m/s overruns the lead;
  an edge met obliquely shortens the lead, to none past 61.3° off square;
  and from the cap the stop path may take 66 ms with the casters trailing,
  13 sideways and none leading. Spinning on the spot and reversing are not
  covered by the front pair
  ([cliff view](../chassis/studies/cliff-view.md)).
- **The cliff pair's view** is taken from anywhere on each sensor's
  13 × 25 face, a cone up to 15° either side of its axis,
  `params.CLIFF_CONE_MAX`, which the chosen sensor's own must fit inside.
  Aimed forward, each looks away from the casters: its view stands 0.82 mm
  off their whole sweep at the least
  ([cliff view](../chassis/studies/cliff-view.md)). But the band pushed
  fully in would stand in it, so the band's bottom edge rises in front of
  each sensor. Sized at 20°, the steeper end of the aim, it stands at
  Z 109.0 on the sensor's line, where 15° would need Z 105.4; and since the
  view spans |Y| 60.2–117.8 at the band's lower edge, Z 60, the band's room
  is cut from |Y| 59.7 to the end of its front face, 40.3 mm a side. ⚠️ Any
  obstacle lower than the notch's bottom and outboard of |Y| 59.7 passes
  under the band there, whatever its width. The forward aim makes the floor
  return oblique and the range a few per cent longer, and the 20 mm cable
  protector under the casters lengthens it by 29.9 mm at 15°, so shiny and
  dark floors and the cliff threshold are bench tests for the sensor chosen
  ([cliff view](../chassis/studies/cliff-view.md),
  [validation plan](validation-plan.md)). Each body is carried by its
  block, 4.6 g, held up into deck 1's thread by two M4 through 6061 sleeves
  on 12 × 1 washers; the bodies' screws to their blocks wait on the sensor,
  and each cable goes up through an 8 mm hole behind the block,
  **ASSUMED**, with a grommet
  ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). The rear pair
  has room reserved under deck 1's rear strip, too shallow for this block,
  and no mount.
- **Bumper band:** not designed, its room reserved. It wraps 90° round each
  front corner to the side in one piece, on slides along X inside the
  skirt's front corners, and past its 90° point each end runs on along the
  side as a straight 55 mm tail in a fixed guide on the side panel
  ([ADR-0034](adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md)).
  The end guides are what let it sense: on the corner slides alone, their
  12 mm bushing jams the band from the corner's start at every friction.
  With them, 168.5 mm from the corner slides, a push square to its face
  drives it back out to 68.2–78.7° round each corner while its face does
  not rub, and only to 41.6–52.1° if it does, at an **ASSUMED** μ of 0.2 to
  0.4 at the guides and 0.5 along the face; at 60° it takes 3.38 to 11.00
  times a head-on push, or jams. Past that it guards without sensing. 🔴
  There nothing senses a contact, and nothing stops a push on an obstacle
  that yields: ADR-0031's check stops only a push that makes no progress,
  and the motors' current limit only caps the force, at no more than the
  134 N the drive tyres push at the sim's assumed grip. Its face at rest
  stands outside a front caster swivelled outward, by 2.1 mm at worst, and
  round the corners it stands above deck 1, 8 mm over the casters' sweep
  ([bumper wrap](../chassis/studies/bumper-wrap.md)). Switch sensing is
  contact detection, not obstacle avoidance.
- **D435:** fixed during navigation, separate from the tilting head, on the
  cover's face at Z 1050, on a 6061 bracket bolted through the cover into the
  top plug. It pitches **0 to 40°** down on two M4 pivots, which lock it; the
  robot's own front would enter its view at 43.6°. The setting is chosen at
  commissioning and the camera recalibrated
  ([D435 bracket](../chassis/studies/d435-bracket.md)). Its 72 g and its
  tripod thread's depth are ASSUMED until measured.

## Power path

- **The power block** — BMS, balancer, contactor, fuses, precharge and the
  DC-DC converters — is itemised with typical sizes, **nothing selected**,
  about **0.90 kg** ([power block](../chassis/studies/power-block.md)). From
  the vendor's 24 V curve the drive draws **19.7 A** continuous at the
  LiFePO4 knee, with a **60.6 A** stall envelope. Its tray stands above the
  skirt's foot flange, and there the parts want two layers in a
  **175 × 105 × 70** tray, which deck 1 has 10 places for with 3 mm to
  everything, the first at X 60..235, Y 103..208, the column's cables'
  reserved room bounding that corner; the reserved 123 × 105 box wants 52 mm
  more width.
- **The motors' leads** ([motor leads](../chassis/studies/motor-leads.md)).
  Each motor's cable leaves its hollow shaft and splits into a 3-way phase
  plug and a 12-way signal plug, 9 of its pins used; the drawing gives it as
  600 ± 50 mm and not where it is measured from. Each runs inboard from the
  shaft, climbs at 30° to a lane at Z 118 just under the spine, where three
  P-clips a side on M3 taps in the spine hold it, **ASSUMED** and not drawn,
  runs forward past a loop room under deck 1 for its slack, and rises
  through a 26 mm hole in deck 1 at X 81.9, Y ±90, beside its own end of
  the driver, in a reserved room whose corners are bent at an **ASSUMED**
  30 mm, the vendor giving no bend radius. With bends, the axle's slot,
  service slack and tying along the faces allowed for, all **ASSUMED**, and
  the 600 held from the shaft's end, both leads reach at the drawing's low
  end, 550 mm: the power lead by 40.8 mm and the signal lead by
  **17.0 mm**. If the 600 is measured from the motor's inboard face, both
  are short, by 2.2 and **26.0 mm**, though the 49.8 mm allowed for tying
  them along the faces is conservative. So one delivered motor's cable is
  measured before deck 1 is cut, and the supplier questions in the
  order plan are the owner's to send.
- **The driver's own limit** is **15 A per channel** continuous, 30 A maximum,
  200 % for 3.0 s. Whether it binds before the motor's 18 N·m peak rests on
  the unmeasured torque per amp: at the working 1.270 N·m/A, 15 A is
  **19.05 N·m** and the motor binds first; at the drawing's 1.0 it is
  15.00 N·m and the driver does. The cap binds before either
  ([power block](../chassis/studies/power-block.md)). The build takes the
  driver's supply at its left end alone, **ASSUMED**, where one DC and one
  GND place carry both channels: **31.5 A** at the cap and 39.6 A at the set
  peak for up to 3.0 s, at the working figure, and 45.6 A at the cap at the
  upper case. No filed document rates the plug, a question for the supplier
  ([branch protection](../chassis/studies/branch-protection.md)).
- 🔴 **The pack's worst case sits on the driver's minimum input**: the 8S knee
  is **20.0 V** and the driver's floor is 20 V, with an undervoltage trip at
  16 V. The BMS cutoff is what keeps it fed.
- 🔴 **The pack cannot supply the drive's peak**
  ([pack architecture](../chassis/studies/pack-architecture.md)): the cell
  listing gives 2C–3C, **30 to 45 A**, against **50.1 A** at the motor's
  rated peak. On v3's deck a 2P pack, 8S2P, fits between the wheel wells
  with 18 mm to spare across its tray, at twice the cells, but the drawn
  hold-down's posts take that room, so it would need a hold-down of its
  own. A driver cap at the pack's 2C current would still leave
  **10.55 N·m**, against a need of **3.30 N·m** cruising, **3.80** on a 5°
  ramp and up to **9.13** on a square 20 mm step
  ([drive check](../chassis/studies/drive-check.md)); ADR-0006 sets the cap
  a little higher, inside the listing's 2C–3C band. At its 10.4 A the cap
  holds that step by 1.30× at the working torque per amp less 10 %, but only
  by **1.03×** at the drawing's 1.0 N·m/A less 10 %
  ([drive check](../chassis/studies/drive-check.md)); and the whole bus at
  the cap is 29.7, 36.0 or 50.0 A across the three cases, inside the
  listing's 45 A only up to 1.61 N·m/A
  ([branch protection](../chassis/studies/branch-protection.md)). Held to those 10.55,
  the drawn v3 crosses a square 20 mm step and the bevelled cable protector
  in the sim, both ways, at 0.20, 0.75 and 0.80 m/s, though left to itself
  its speed loop asks up to 17.2 N·m at a slow square step, and its slow
  square-step crossings rest on the assumed tyre grip
  ([v3 in the sim](../chassis/sim/v3-in-the-sim.md)). The bevelled protector is
  the obstacle it must cross (ADR-0031), and one it knows of it crosses
  slowly, for the column's sake (ADR-0035).
- **Fault current:** a dead short passes **859–1197 A**. At **29.2 V** the
  conductive deck is not a shock hazard, and a 500 mm run of it carries a
  fault at **9.0 µΩ**; nothing is modelled between any item and the deck
  ([deck bonding](../chassis/studies/deck-bonding.md)).
- **Fuses:** the pack main is an **MRBF on the battery post** (ADR-0006). No
  blade fuse can break the fault — ATO/ATC interrupts **1000 A** — and every
  family that can starts at **30 A**, so no off-the-shelf part covers a small
  branch ([fuse families](../chassis/studies/fuse-families.md)). The four
  branch fuses fit the block's corner of deck 1 either way, as a four-way
  blade block or four inline holders, in the tray's 105 mm depth, which
  either needs **94 mm** of against the bare block's 80: the pack main's move
  to the battery post took the block from 84 to 80 mm, which does not pay
  for them. The deepest tray the corner takes is 112 mm, and no blade part
  can break the 1197 A fault
  ([branch protection](../chassis/studies/branch-protection.md)).
- **Regen is small, and on carpet there is none**: rolling resistance takes
  **1.77 m/s²** out of the robot by itself. A whole stop is **10.4–34.0 J**
  and the hardest allowed stop **55 W** at the shafts
  ([regen](../chassis/studies/regen.md)). 🔴 The cell may not charge below
  0 °C, regen is charging, and **nothing reads a pack temperature**. Not
  modelled: a full pack or an open BMS charge path, which leave regen nowhere
  to go.
- **Heat:** **92 W** lands inside the skirt. Closed, the bound is **26–44 K**
  of rise, 51–69 °C against PETG's 80. The foot gap at the wheel wells is
  the bottleneck: past the tyres, both the motors' ends and the rear guards'
  bands, it leaves **74 cm²** with the axle at the top of its slot, 85 at the
  middle and 101 at the bottom. The top setting, worst for heat, governs, and
  every figure that takes one inlet takes it; there each guard's band closes
  13.8 cm² a side. With the lid off, the stack alone gives **34.5 K**,
  60 °C, inside the sealed band, and with the walls in parallel the open box
  sits at 21 to 25 K
  ([skirt thermal](../chassis/studies/skirt-thermal.md)). By the stack
  alone the inlet caps any lid vent at 34.5 K, never below the walls-only
  low end: a vent beats the band's high end from **69 cm²**, and past
  247 cm² it is within 1 K of that cap. Neither bound includes the other
  path, and run in parallel with the walls every vent beats sealing end for
  end ([vent options](../chassis/studies/vent-options.md)). The owner chose
  a fan blowing in through a filter instead, so the box runs slightly
  pressurised and air leaves by the foot gap (ADR-0014). The flow the fan
  has to move for a given rise does not change, 28.4 m³/h for 10 K, but the
  guards close 28 of the 101 cm² its outlet would have without them, so the
  outlet's share of the pressure the fan works against is (101/74)², 1.9
  times what it would be without the guards; no fan is selected, so the
  flow that costs is unknown. No fan is drawn, and no ambient is specified.
  The charge port, main switch and e-stop are in no document.

## Mass

Every printed and metal mass is computed from its own geometry by
`chassis/part_mass.py`, with walls and infill from the
[print plan](../chassis/studies/print-plan.md), and so is every fastener the
robot is bought with, as steel by its drawn solid: the model's 27 joints
hold 161 fasteners, and the 153 it weighs are **0.777 kg**, the rest a
product's own ([fastener scheme](../chassis/studies/fastener-scheme.md)).
Ten parts are held by no joint yet: the head's five, the bumper, the ToF
sensors and the front cliff bodies, whose screws to their blocks wait on
the sensor. Bought parts carry
assigned masses, their own fasteners inside them; the [mass audit](../chassis/studies/mass-audit.md) finds the head
camera's 0.150 kg implausible for its volume. No load case stands behind any
infill percentage, and [printing.md](../printing.md) asks for structural
acceptance by test, not by infill.

## Open decisions

**Not frozen:** camera height and pitch; ToF aim and mode; the cliff
sensor, and its block's aim within 15–20°; the band's slides and end
guides, their friction and its face's, and its springs and switches; caster trail,
coordinates, preload and travel, and whether the confirmed top plate, which
mounts on v3 only inboard of the model's stations, takes the stem's place; operating speed — commanded below 0.75 m/s
for now — and acceleration; the speed a known threshold is crossed at, set
from the crossing test and the v3.9 FEA, and how the software finds a
threshold it does not know of, since each one crossed at the cruise cap
costs the column a real share of its life, the threshold-crossing study
finds; the speed it reverses at near walls, the rear ToF watching
(ADR-0035); each drive channel's peak current, set from the
weighed CG and the torque per amp measured on the bench; BMS, tray
and pack service access, the pack's main post among it; the motors' lead
harness and the column's cables' route through its round hole and round
the driver's ends; the
driver's air path, its brake resistor's place and its supply plug's rating;
shell dimensions; the wells' inner edge, which
could move about 4.6 mm outboard and still keep 4 mm to the motor's inboard
end, narrowing the inlet strip inboard of each tyre; the tie bolts' length,
where an M6 × 25 would stand 6.20 mm off the inboard end itself on the
solids, though 1.60 mm short of the plane of its face, printed by the build,
not held; tyre traction; braking and regen;
driver watchdog semantics; sensor dropout policy; CANopen dual-axis
integration. Research narrows these; physical performance cannot be
certified online, so keep packaging parameterised and provisions adjustable.

**Electrical, the owner's to decide.** Already decided in ADR-0006: the
driver is capped, 8S stays, and the pack fuse is an MRBF on the battery post;
ADR-0031 sets the overload factor, `2012h`, at 124 %; and ADR-0033 sets each
drive channel's peak current from the weighed CG and the bench-measured
torque per amp, at most 12.9 A.

| decision | the options | what it waits on |
|---|---|---|
| How the small branches are fused | a tested **series/cascade** rating behind the main, or fusing on the converter output side | a maker's tested combination, or re-drawing the four branches |
| The BMS cutoff | ≥ **2.8 V/cell**; how much capacity a higher cutoff gives up is unknown | a real cell document or a measured discharge |
| Bonded or floating deck | both laid out with costs ([ADR-0004](adr/0004-aluminium-deck.md)) | nothing |
| Who inhibits regen below 0 °C | BMS, driver configuration or software | a pack temperature sensor |
| Whether the 20 V knee is open-circuit or loaded | the two readings differ by **0.28–1.45 V** and straddle the driver's minimum | a BMS cutoff choice |

⚠️ The cell's C rating and internal resistance, and every fuse's breaking
capacity, are **listings, not datasheets**. The
[validation plan](validation-plan.md) lists the measurements that would
settle them.

## Implemented versus intended

The model is v3: `build-layout-v3.py` and its part modules, built from
`params.py`, and the CAD they generate. v1's and v2's builds are frozen on
snapshots of their inputs
([chassis/build/v1/](../chassis/build/v1/README.md),
[chassis/build/v2/](../chassis/build/v2/README.md)). By the
[chassis plan](../chassis/design-plan.md)'s steps, v3 draws: at v3.4,
[ADR-0030](adr/0030-two-motors-at-the-rear-two-casters-in-front.md)'s layout
with [ADR-0031](adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)'s
parts, the drive axle at X −180 on the T-shaped spine, 120 mm dropouts with a
±5 mm slot, two casters in front as the assumed stem version at their
provisional stations, deck 1 as the drilled 6 mm sheet to X −280 with R50
rear corners and wells cut from the tyre's section, the skirt and lid in
eight with L-shaped rear corners, and the rear ToF on the rear face; at
v3.5,
[ADR-0032](adr/0032-a-printed-guard-all-round-each-rear-tyre.md)'s printed
guard all round each drive tyre, on M3 inserts under deck 1, the
motor's outboard end cover it is pocketed round, from the vendor's drawing
and STEP, and the motor's inboard end, from the STEP, each rear corner panel
on two foot bolts behind its well, its run over the well on the keyed lid,
and room for a rear cliff pair and for a side window in each side face; at
v3.6, the driver across the robot in front of the column, on a 6061 upright
between the base plug and the mini PC and the power block
([ADR-0033](adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)), deck 1's
two 26 mm holes for the motors' leads, the leads' routes and their slack's
loop rooms, the column's cables' room round the driver's ends and over its
top plugs, and the rooms for the driver's supply and brake resistor wires,
all reserved, and deck 1 tapped in eight rows a side for the pack's
stations, the T-spine cut clear under the taps and tapped for the leads'
clips; and at v3.7, the bumper band's room wrapped 90° round each front
corner to the side, with its slides' rooms inside the skirt's front
corners, a straight tail at each end and a guide's room for it on each side
panel, and a notch clear of each front cliff sensor's view
([ADR-0034](adr/0034-band-to-the-sides-and-cliff-pair-aimed-forward.md));
each front cliff placeholder hung 15° forward under a printed PETG block,
held up into deck 1's thread by two M4 through 6061 sleeves on 12 × 1
washers, its taps and an 8 mm cable hole, **ASSUMED**, on deck 1's preview
drawing's pending layers only, not for cutting; and the robot's frames and
footprint relative to the drive axle, `out/v3/robot-frames.json`, for ROS,
the footprint both as the plan at rest and as a coarse polygon for a
navigation stack; and at v3.8, the load cases on v3's support — the design
case, the held shove swept over every heading and restraint, a wall behind
the robot, the falls over every edge, the forward rigid-wall stop and the
threshold crossing — and
[ADR-0035](adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)'s
geometry: the column's cable window a round hole, each tie bracket a
40 × 40 × 6 angle spot-faced to 5 mm under its tie bolts' heads, and each
rear guard trimmed 2.0 mm inside the outline at its back and round the rear
corner ([build-layout-v3.md](../chassis/build/build-layout-v3.md)). It also carries
the selected drivetrain, ADR-0012's mast load path — the column on its 6061
base plug, through-bolted to the spine's pad — the 8S pack and the
electronics on deck 1, the 04B shapes — base, lid, mast cover and head —
and the two ToF sensors, with preview flat patterns of deck 1, the spine and
a dropout, none for cutting. Every joint it makes is recorded and held to
the solids, every fastener bought for it is drawn and in its mass, and a
typical tool, assumed, reaches every fastener at its assembly step; the
head's parts, the bumper, the ToF bodies and the front cliff bodies are held
by no joint yet
([fastener scheme](../chassis/studies/fastener-scheme.md)). The sim runs on
the drawn model too, the chassis plan's step v3.10: every test in
`chassis/sim/` reads v3's CAD dump by default, v2's frozen tests run
unchanged beside it, and the overhang test sets what the tilt-stop must do
([v3 in the sim](../chassis/sim/v3-in-the-sim.md)). All of it is computed;
nothing is built.

What v3 does **not** draw yet, in the plan's order:

- **v3.9, the FEAs:** v3's base and skirt, the rear corners' runs over the
  wells on the keyed lid among them, and the T-spine's final size, with
  what v3.8's hand models leave to them; until then no FEA covers v3's base
  plates or its split, and v2's describe v2.

Nor does v3 carry the bumper band itself, its slides, end guides, springs
or switches, a cliff sensor or the rear cliff pair's mount, any cable, clip
or grommet, deck 1's cable holes but the motors' leads' and the front cliff
sensors', the brake resistor, the tilt stops, a tilt bearing or drive, or a
mounting for the ToF boards — nor the designs ADR-0011, ADR-0013 and
ADR-0014 decided, or ADR-0015's inserts beyond deck 2's four and the rear
guards' eight. The guards are checked against no
guarding standard yet, which ADR-0032 requires before the build. ADR-0031's
other decisions wait for later phases: the driver's peak current is set
from the weighed CG and the bench-measured torque per amp, and written when
the driver is set up (ADR-0033), and
the tilt-stop waits for the software phase, as do ADR-0035's slow crossing
of known thresholds and slow reversing near walls.
`drive-check.py` still sizes on the brief's 5 kg arm allowance. `params.py`
carries the computed figures, and the scripts **warn** through
`params.stale()` when the model moves away from them. None of it validates
the design.

## Not current requirements

The original brief, a two-caster base with its drive axle mid-way
([ADR-0003](adr/0003-four-caster-support.md)), v2's four casters round a
mid-way axle ([ADR-0030](adr/0030-two-motors-at-the-rear-two-casters-in-front.md)),
turning inside 800 mm, 10S or 12S packs, six or eight ToF sensors and
numerical cliff-safe speeds. Old quotes in git history are not current
prices. See the [chassis plan](../chassis/design-plan.md) for what is left
to do.
