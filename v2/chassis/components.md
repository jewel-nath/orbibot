# Chassis Components

FreeCAD project lives in `chassis/` once design work starts (via the FreeCAD
MCP). Base geometry comes from `assets/lgdxrobot2-design/Chassis/` —
reference only, never edited in place; parts get copied/adapted into this
project's own files.

Status tags: **Known** (decided, matches the reference design or is already
confirmed) / **TBD** (open — see the note for what's blocking it).

---

## Structure (from `lgdxrobot2-design/Chassis/`)

| Part | Status | Notes |
|---|---|---|
| Bottom Plate | **Known — resized 2026-08-28** | **280×260mm** (was reference 240×240mm), laser-cut, with four 112×51mm corner wheel pockets in the reference's own plain-rectangle style, plus 4× Ø10 motor-cable holes. Reference export `Bottom_Plate_240mm_240mm.dxf` no longer applies; a new DXF must be drawn. |
| Cable grommets ×4 | **TBD** | Ø10mm panel hole, ~Ø6–7mm bore. Not optional — see the cable routing section. |
| PC Plate | **Known — 2026-08-28** | **135×130mm** on 4× 45mm standoffs, rear-mounted, carries only the mini PC. Same idea as the reference's 122×117mm `PC_Plate_117mm_122mm.dxf`, sized to a bigger computer. |
| Top Plate | **Known — 2026-08-28** | **280×260mm** on 6× 75mm standoffs. Two cutouts: a **rear-open U-notch** (142×120mm) the mini PC pokes 10mm through, and a **101×74mm hole** the LiDAR is recessed into. |
| RPLIDAR A1 standoffs ×4 | **Known — 2026-09-05** | **M2.5 F–F, 40mm, Ø5 OD.** Replace the A1's own 30mm internal standoffs and raise its scan window 10mm so the mini PC's roof stops sitting in the beam. Must buy. |
| Camera tilt bracket | **TBD** | Must be **angle-adjustable**, default **15° down** — see the camera FOV analysis below. Reference `Camera.FCStd` is a fixed mount, but **its camera body is a properly modelled D435** (25.05 × 90 × 25, filleted, with the lens-face pocket) and is now used directly in the layout instead of a plain box. |
| `Assembly.FCStd` | **Known base** | Demo assembly tying the plates + components together — starting point for the customized assembly. |

## Wheels & drive coupling

| Part | Status | Notes |
|---|---|---|
| Reference `Components/Wheels/*` (Base, Coupler, Frame, Roller, Shaft, Wheel 1-4) | **Not reused** | These are mecanum-specific (roller + coupler geometry only makes sense for omni wheels). Superseded by the rubber-wheel design below. |
| ~~Rubber wheel 85mm~~ | **Superseded 2026-08-29** — see *Reversing the drivetrain decision*. Kept below because the geometry work and the coupling-length relationship still document how the plate was sized. | 85mm knobby rubber wheel, **38mm wide**, 12mm-hex hub bore. Real vendor STEP file (`chassis/parts/wheel-85mm.step`) measured in FreeCAD — full geometry table below. Supersedes the earlier 65mm decision. |
| Hex coupling | **Known — 30mm** | **"6mm Hex Coupling for Robot Smart Car Wheel"** (brass, Ø6 D-shaft bore + set screw one end, 12mm male hex the other; [store.roboticsbd.com](https://store.roboticsbd.com/robotics-parts/1710-37-gb-6mm-hex-coupling-for-robot-smart-car-wheel-18-mm-length-robotics-bangladesh.html), also Robu/Zbotic/IBOTS/QuartzComponents). **30mm length** — sets the 200mm track. Chosen over 45mm deliberately: 30mm is the commonly stocked length, and the layout has been verified to accept a 45mm swap later with **no plate change** (wheels just move 15mm outboard). |
| M3 wheel retaining screw | **TBD** | The wheel's hub has a Ø3.5mm hole behind its hex socket for a centre screw that retains it on the coupling. Length depends on the coupling's threaded depth — confirm with the physical parts. |
| Motor mount / bracket | **Known — the bought Yahboom bracket, measured 2026-09-06** | The reference `Mounting Bracket.FCStd` is **superseded**: the real bracket is **3mm** plate (the vendor's drawing says 1.50 and its STEP says 2.00 — neither is right), its flange holes are **Ø3.5 (M3), not Ø4.5**, and it puts the axle **20.5mm** below the flange rather than 18.5, which lifted the whole robot 2mm. The **30 × 24 hole pattern does match** the reference. Mount X unchanged at **80mm** (wheelbase 160); the holes moved **4mm outboard in Y** so the coupler's screw heads clear the wheel pocket. See [assembly.md](assembly.md) → *The motor bracket, measured*. |

## 100mm mecanum wheels — measured 2026-08-29

Carried over from v1. Measured from
`assets/orbibot-legacy/src/orbibot_description/meshes/mechanical-wheel-*.stl`
(**the file is in metres** — a straight read gives 0.1 × 0.1 × 0.05 and has to
be scaled ×1000).

| | Value |
|---|---|
| Outer diameter | **100.0mm** — ⚠️ **measured 2026-09-05**, superseding the 101.66 below |
| **Rolling radius** | **50.0mm** (was 44.32 on the 85mm rubber) |
| ~~Mesh figures~~ | ~~OD 101.655, width 48.507~~ — the legacy STL is a **generic model, not this wheel**. It disagrees with the physical part by ~1.5mm on *both* axes, in opposite directions. Second time this mesh package has been caught: the RPLIDAR A1 mesh from the same folder was ~1.5mm oversize and was deleted for it |
| Width | **50.0mm** — measured 2026-09-05 with the part in hand. The 48.51 read off v1's mesh was wrong; the legacy doc's 50 was right |
| Mass | **400g each**, steel |
| Roller angle | 45°, two mirrored chiralities |
| Load rating | 15kg per wheel |

Two mesh files, one per chirality: `FrontLeft-BackRight` and
`FrontRight-BackLeft`. FL and BR share a part; FR and BL share the other. Each
is placed hub-inboard, which is a ±90° rotation about X depending on the side.

**Consequences for the layout, all verified in the CAD:**

| | Change |
|---|---|
| Chassis height | Everything lifted **+6.62mm** so the ground stays at Z 0 |
| Robot height | 170.40 → 177.36mm → **176.08mm** (2026-09-05, wheel measured at Ø100) |
| Ground clearance | 15.8 → 22.44 → **21.50mm**, measured under the motor bracket (the lowest point) |
| Wheel pockets | Inner edge Y 79 → **74** (51 → **56mm** deep) — the mecanum wheel needs it at 200mm track. ⚠️ **Superseded 2026-09-05: Y 78, 52mm deep** — see *Wheel pocket* below |
| `TopStandoff_1/2` | Y ±70 → **±69**, to pass between the narrowed PC plate and the widened pocket |
| PC plate | Y ±65 → **±63**, so those 75mm posts clear it |
| Track | ~~**200mm held**~~ — ⚠️ **superseded 2026-09-05.** The real coupler stands 18.5mm proud of the wheel, not 3.74mm, so the track is **231.0mm** and `wheel_separation` is **0.231 m**. See *Coupling — measured 2026-09-05* below |

#### Coupling — measured 2026-09-05: a bolted flange hub, not welded

⚠️ **This supersedes the 2026-08-29 note, which had the coupling welded to
the wheel and buried inside its hub. It is neither.** The coupler was made
locally for the Ø6 motor shaft and it **bolts to the outside of the wheel's
face**, so all of it stands proud. The old assumption was wrong by 14.75mm per
side, and that moves the track by 31mm.

| Part of the coupler | Measured |
|---|---|
| SS flange disc | **Ø57.5 × 2.5mm**, bolted flat to the wheel's motor-side face |
| Fixing | **3 × M5 × 64.5** screws, through the wheel |
| Screw heads, motor side | stand **7.0mm** proud of the flange |
| Boss / tube | **Ø12.2 OD, Ø6 bore, 16mm long** |
| **Protrusion past the wheel's inner face** | **G = 18.5mm** (2.5 + 16) |

Motor profile, read off the CAD by slicing `Motor_FR` along its axle:

| Section | Y | Note |
|---|---|---|
| Ø33 can | 20…40 | |
| Ø37 gearbox | 40…67.0 | the body is **offset 7.5mm** from the shaft axis — the JGB37-520 has an eccentric output. A quick way to confirm you are holding the right motor |
| **Ø12 boss** | 67.0…**72.0** | the coupler's tube bottoms out on this **end** face, not on the gearbox face |
| Shaft | 72.0…87.0 | **15.0mm free**. The tube's bore is 18.5mm deep, so the shaft tip stops **1.0mm short** of the flange — which is what proves the tube really does hard-stop on the boss |

⚠️ The reference model draws the shaft **Ø4**; the real JGB37-520 is **Ø6**,
which is what the coupler was bored for. The model is a stand-in on that detail.

With the tube's end face against the boss end face at Y 72.0:

> **track = 2 × (72.0 + G + wheel\_width/2) = 2 × (72.0 + 18.5 + 25.0) = 231.0mm**

| | Was | **Now** |
|---|---|---|
| G | 3.74 (assumed) | **18.5 (measured)** |
| Track | 200.0 | **231.0** |
| `wheel_separation` | 0.200 m | **0.231 m** |
| Wheel Y span | 75.75…124.26 | **90.5…140.5** |
| Against the plate edge at Y 130 | 5.7mm inside | **10.5mm proud** |
| Width across the wheels | 260mm | **281mm** |

**Accepted, not corrected.** Getting back under the old 211.5mm ceiling would
mean cutting the tube from 16mm to 6.5mm, leaving 6.5mm of engagement on a
Ø6 shaft carrying a 400g steel wheel. The plate is still a drawing, so moving
the plate costs nothing and cutting the coupler costs the drivetrain. Wheels
proud of the deck is what ROSbot and the Hiwonder benchmarks do anyway, and a
wider track only helps the tip-over angle.

Clearances at 231mm, all measured against the real solids:

| Pair | Gap |
|---|---|
| Tube ↔ bottom plate | 12.40mm — the tube passes **under** the plate; it never needs a pocket |
| Screw heads ↔ bottom plate | 7.00mm |
| Flange ↔ bottom plate | 14.00mm |
| Wheel ↔ bottom plate | 4.25mm |
| Tube ↔ bracket | 3.03mm |
| Wheel ↔ motor | 3.50mm |

Nothing collides. **The innermost part that needs a pocket is now the screw
heads, at Y 81.0** — not the wheel, and not the flange.

#### Wheel pocket — inner edge 74 → 78 (2026-09-05)

The pocket was cut to Y 74 because the wheel used to start at Y 75.75. It now
starts at Y 90.5, and the innermost part needing clearance is the screw heads
at **Y 81.0**. That frees the pocket to move outward — and it should, because
doing so closes a defect that was already there:

| | Pocket at Y 74 | **Pocket at Y 78** |
|---|---|---|
| Clearance to the screw heads | 7.00mm | 3.00mm |
| **Acrylic between the pocket and the Ø4.5 hole for the 75mm standoff at (−100, ±69)** | **2.75mm** | **6.75mm** |
| Pocket depth | 56mm | **52mm** |

🔴 **2.75mm of 4mm acrylic between a loaded standoff hole and a cut edge
will crack.** The defect was not reachable before — the wheel sat 1.75mm
outside the pocket, so the pocket could not move. Measuring the coupler is
what made it fixable.

## Fasteners & hardware (from `lgdxrobot2-design/Chassis/Components/`)

| Part | Status | Notes |
|---|---|---|
| M2.5×8 Screw | **Known base** | |
| M4×12 Screw | **Known base** | |
| M4 Nut | **Known base** | |
| Coupling Nut 35mm | **Known base** | |
| Coupling Nut 70mm | **Known base** | |

## Other mounted components (from reference `Components/`)

| Part | Status | Notes |
|---|---|---|
| `LGDXRobot2 Board.FCStd` (mount footprint) | **Superseded 2026-09-03** | The reference mount is sized for the lgdxrobot2 board (110 × 75mm). OrbiBot's own board is **120 × 90mm on a 110 × 80 M3 pattern** — see [../circuit/board-outline.md](../circuit/board-outline.md) — so the mount is drawn from that, not adapted from the reference. |
| `Camera.FCStd` mount | **Position reused, bracket must change** | Measured: the reference camera is 25×90×25mm (exactly a D435), mounted straight onto the **bottom** deck at the front edge, jutting 22mm past the plate, optical centre **72mm above ground**. OrbiBot uses the same low-front idea at 84mm — but needs an **adjustable tilt**, which the reference bracket doesn't have. |
| `Lidar.FCStd` mount | **Not reusable** | The reference part is 55.6×55.6×41.3mm — that is *not* an RPLIDAR A1. The A1 is **96.17 × 70.00 × 54.60mm** (read off `chassis/parts/lidar-rplidar-a1.FCStd`, the real solid model), nearly twice as long. New mount needed; hole pattern 40 × 56mm. |
| `Buck Converter.FCStd` mount | **Superseded 2026-08-29** | The reference mounts a board-side regulator module here. **OrbiBot regulates on the PCB instead** (a 5V/6A `LM61460` buck + two 3.3V LDOs), so no such module is fitted. The four 10mm M3 standoffs at (−123/−68, 36/61) now carry the **19V boost** for the mini PC — see `assembly.md`. |
| `Battery.FCStd` / `Batteries Case.FCStd` | **TBD resize** | Depends on the battery/power decision in `components.md` — pack physical size isn't known until chemistry/capacity is picked. |
| `Power.FCStd` | **TBD** | Reference power distribution part; revisit once the 19V boost stage is designed. |

## New additions (not in the reference design)

| Part | Status | Notes |
|---|---|---|
| Beelink SER5 Pro mount | **TBD bracket** | Position and plate decided (rear PC plate, 125mm side front-to-back, button face rearward). The bracket/retention itself is not designed. |
| 19V boost converter mount | **Known — 2026-09-06** | The module is measured: **65 × 48 × 22**, 4 × Ø3.0 holes on a **58 × 26** pattern. It **hangs flush under the PC plate** at X −122.5…−57.5, Y ±24, over the control board with **6.38mm** between them — the bottom deck no longer has room for it since the board grew to 120 × 90. Electrically ample: 150 W / 6 A against the mini PC's 65 W. ⚠️ Its four screws come up through the PC plate directly under the mini PC, which sits only 2.5mm off the plate, so they must be **countersunk flush**. |

---

## 85mm wheel — decided, measured, and laid out (2026-08-28)

Supersedes the earlier 65mm decision — see the decision note at the end of
this file for why.

Source: `chassis/parts/wheel-85mm.step` (real vendor file, not GrabCAD-generic this time —
opened and measured via FreeCAD MCP, 247 shapes including individually
modeled tread knobs).

| | Value |
|---|---|
| Tread OD (with knobby tread) | 88.6mm (measured) |
| Rim diameter (nominal) | 85mm |
| Width | **38mm per the actual product spec.** The STEP file itself measures 30mm — corrected in the actual `Chassis_v4` 3D model (hub scaled outward from its inner face, not just a doc note this time), see below. |
| Hub bore | **12mm hex across flats** (measured: flat-to-axis 6.00mm, so 12mm AF / 13.86mm vertex-to-vertex — an earlier note in this file said "12mm vertex-to-vertex", which was wrong) |
| Hex socket depth | **4.2mm only** (Y −1.6 → +2.6 in wheel-local coords), backed by a **Ø3.5mm M3 retaining-screw hole** behind it. The wheel does *not* slide deep onto the coupling — it butts on the socket floor and is held by a centre screw. |
| Socket recess | Socket entrance sits **13.4mm inboard of the wheel's inner face** — the hub is recessed inside the dish |
| Coupling compatibility | **Confirmed** — same "6mm Hex Coupling for Robot Smart Car Wheel" family (6mm-D-shaft-in / 12mm-hex-out). |

**Coupling length is not a free choice — it sets the track.** Because the
wheel bottoms out on a 4.2mm-deep socket, the coupling's *outer end* fixes
where the wheel sits. Longer coupling ⇒ wheel further outboard, 1mm for 1mm.
Shaft engagement does **not** improve past ~15mm (the motor shaft's own free
length), so an earlier note here — "recommend 30mm for sturdier engagement"
— had the reasoning backwards: length buys track, not grip.

Because the coupling also cannot reach inboard past the motor's Ø12 boss
face, each standard length caps the track:

| Coupling | Widest track (full 14.9mm shaft engagement) |
|---|---|
| 18mm | 174mm |
| 25mm | 188mm |
| **30mm** | **198mm** ← chosen, run at 200mm with 14.3mm engagement |
| 45mm | 228mm ← the later upgrade option, fits the same plate |
| 60mm | 258mm |

### Superseded working files (deleted)

`Chassis_v2_layout.FCStd`, `Wheel_65mm_placeholder.FCStd` (65mm era) and
`Chassis_v3_layout.FCStd` (164×234mm first real-geometry pass) were deleted
2026-08-28, and `Chassis_v4`–`Chassis_v9` followed as each was superseded —
v9 removed 2026-08-29 once v10 was verified. Current working file is
**`chassis/chassis-layout-v10.FCStd`**; part models live in `chassis/parts/`.

### ⚠️ Collision-check methodology bug found and fixed (2026-08-28)

While re-verifying v3's numbers, found that **every "wheel vs plate /
bracket / motor" collision check done so far (v2 and v3, both wheel sizes)
may have silently returned false zeros.** Cause: the real 85mm wheel STEP
import contains 247 shells, but only **7 of them are watertight enough to
convert to a true `Part::Solid`** — the rest are open shells (normal for
decorative STEP detail like tread knobs). FreeCAD's `Shape.common()`
boolean does not reliably compute volume against non-solid shells; it
returned `0.0` even when a real, later-confirmed 2606mm³ overlap existed.
The coupling-vs-X checks were unaffected (the coupling was always modeled
as a proper `Part.makeCylinder` solid) — only wheel-hub-vs-X checks are in
question.

**Fix applied**: wheel collision checks now use a composite proxy — the
**7 STEP shells that *do* convert to valid solids** (these are the tyre,
rim, dish and hub: 95017mm³, i.e. the whole structural wheel) plus a
generated tube covering the 240 tread-knob shells that don't (inner r
42.496 → outer r 44.321, full width). Accurate where accuracy matters
(the dish/hub, where clearance is tight) and conservative on the tread.
Every number in the v4 section below was verified this way.

### How lgdxrobot2 actually lays its chassis out (studied 2026-08-28)

Measured from the reference plate's own geometry, not eyeballed. This is
the design language OrbiBot follows.

| Element | How lgdxrobot2 does it |
|---|---|
| Plate | 240 × 240 × 4mm square |
| Wheel pockets | **Four identical plain rectangular notches**, 83 × 48mm, at X 37–120, Y 72–120. No arcs, no fillets — laser-cut friendly. |
| Wheel position | Wheel outer face lands **exactly on the plate edge** (Y = 120). The wheel sits *inside* the chassis outline, in its pocket. |
| Resulting shape | A **plus/cross**: four corners taken by wheels, four arms left over |
| What fills the arms | Its two battery packs (78 × 78mm each) sit in the left and right arms |
| Centre | Control board on the rear half, buck converters mid, 15 × 45mm cable slot at the origin |
| Plate joining | 8 × 70mm coupling nuts bottom→top at (±49, ±64) and (±115, ±64); 4 × 35mm coupling nuts bottom→PC-plate at (−115, ±53.5) and (−49, ±53.5). All sit **just inboard of the notch line** (Y = ±64 vs notch at 72). |
| Hole pattern | 32 × Ø4.5 mounting grid, 12 × Ø4 near the pocket corners, Ø15 ×2, one Ø6.8 |

**The rule that sets plate width**: `plate_half_width = track/2 +
wheel_half_width`. That is what makes the wheels sit flush inside the
outline rather than poking out.

**Where OrbiBot must diverge**: our battery is a single 1×4 row of 32140
cells — **140 × 136mm** including holders — far bigger than lgdxrobot2's two
78 × 78mm packs, so it cannot live in the arms. It has to span the centre,
and that is what drives the plate bigger.

### What actually sets the plate size

Applying lgdxrobot2's own rule with our parts. Two things drive it, and
neither is "how big do we want the robot":

**1. Track is quantised by coupling length.** The coupling cannot reach
inboard past the motor's Ø12 boss face, so each standard length fixes a
track: 30mm ⇒ 198mm, 45mm ⇒ 228mm, 60mm ⇒ 258mm.

**2. The battery's room is set by track, not by plate size.** The battery
sits in the band between the two wheel pockets. Widening the plate only
grows the arms — the band stays put. The band is
`2 × (track/2 − wheel_half_width − 2mm)`:

| Track | Pocket cut for | Centre band | Margin around the 136mm battery |
|---|---|---|---|
| 200 (30mm coupling) | 38mm wheel | 158mm | **11mm/side** |
| 200 (30mm coupling) | 45mm wheel | 151mm | 7.5mm/side |
| 230 (45mm coupling) | 45mm wheel | 181mm | 22.5mm/side |

**Plate length** is separate: `≥ wheelbase + wheel diameter` keeps the wheels
inside the outline. For a future 100mm wheel that is wheelbase + 100.

### `chassis-layout-v10.FCStd` — current layout (2026-08-29)

**280 × 260mm**, built on the **30mm coupling** — the user's call: design
against the part that is definitely available, and step up to 45mm later
only if the real robot needs it. Motor and bracket geometry are the
reference's, unchanged; only the mount X position moved (82 → 80mm).

The plate is **280 long rather than 260** because the user asked for the
battery *and* all the power electronics on the bottom deck: battery 140 +
controller 110 = 250mm of length, which 260 could not hold.

| | Value | Why this number |
|---|---|---|
| Bottom plate | **280 × 260 × 4mm** | Length 280 ⇐ battery 140 + controller 110 side by side on one deck. Width 260 ⇐ track 200 + wheel, with the wheels sitting 11mm inside the side edges. |
| Track | **231.0mm** — measured 2026-09-05 | ⚠️ This row read **200mm** until the real coupler was measured. It is a **bolted flange hub standing 18.5mm proud of the wheel**, not a welded stub buried in the hub, so `track = 2 × (72.0 + 18.5 + 25.0)`. `wheel_separation` = **0.231 m**. The wheels now sit **10.5mm outside** the plate edge instead of 5.7mm inside it — accepted deliberately. See *Coupling — measured 2026-09-05* above. |
| Wheelbase | **160mm** | mount X ±80. B/T ratio 0.80 — close to lgdxrobot2's 0.85, so it turns like the reference. |
| Coupling | ~~30mm hex~~ → ~~welded, ~20mm~~ → **bolted flange hub, 18.5mm proud** | Twice superseded. The 30mm hex coupling belonged to the 85mm rubber wheel. The *welded* description was wrong too: it is a locally made **Ø57.5 × 2.5mm flange + Ø12.2 × 16mm tube**, bolted to the wheel's face with 3 × M5 × 64.5. The tube bottoms on the Ø12 boss end face and the shaft tip stops 1.0mm short inside the bore. |
| Wheel pockets | **112 × 52mm**, X 28–140, **Y 78–130** — changed 2026-09-05 | Same plain-rectangle style as the reference (83 × 48). X depth cut for the 100mm wheel. **Y depth 52mm**: with the real coupler the wheel starts at Y 90.5, so the innermost part needing clearance is the **screw heads at Y 81.0**, and the pocket moved out from 74 to 78. That also takes the acrylic beside the (−100, ±69) standoff hole from a fragile **2.75mm to 6.75mm**. |
| Wheel position | X 29.1–130.9, **Y 90.5–140.5** | Inside the outline in X. In Y the wheel now stands **10.5mm proud of the plate edge** — the reference keeps its wheels inside, this one no longer does. Accepted: shortening the coupler to pull them back in would leave 6.5mm of engagement on a Ø6 shaft. |
| Usable centre band | **156mm** (Y ±78), up from 148mm | Set by the pocket's inner edge, which moved 74 → 78 on 2026-09-05. Battery pack run at **128mm** (cells bundled directly, 32mm pitch) so the PC-plate standoffs can pass beside it at Y ±70. |
| Ground clearance | **22.44mm** under the motors | ⚠️ This row read *+7.51mm shift, 44.32mm tread radius* — the **85mm rubber** figures. With the 50.94mm mecanum rolling radius everything lifts a further **+6.62mm** and clearance goes 15.8 → **22.44mm**; verified by assembly min-Z. |
| Collisions | **Zero** everywhere | wheel vs plate / middle plate / bracket / motor / battery; battery vs plate; PC vs board. Real `Part::Solid` booleans. |

### Both upgrade paths verified against *this* plate (2026-08-28)

The point of designing on the 30mm coupling is that neither upgrade is
blocked later. Checked with real solid booleans, no plate change:

| Upgrade | Result |
|---|---|
| **30mm → 45mm coupling** (track 200 → 230) | Zero collision. Wheels move 15mm outboard and end up **4mm proud of the plate edge** instead of 11mm inside. Cosmetic only — no re-cut needed. |
| **85 → 100mm wheel**, 38 or 40mm wide | Zero collision — fits as-is |
| **85 → 105mm wheel**, 40mm wide | Zero collision — fits as-is |
| 100mm wheel **45mm wide** | 547mm³ — this one *would* need the pocket re-cut (Y 79 → 75.5), which also costs the battery 3.5mm/side |

**So: diameter is free up to 105mm; width is the real ceiling, at ~40mm.**
Measure the legacy 100mm mecanum wheel's width before assuming it drops in.

### Deck layout — three plates, lgdxrobot2's own arrangement

Battery, BMS, controller and boost converter all live on the bottom plate.
Above that, the reference's two-deck pattern: a small rear PC plate, then a
full top plate carrying the LiDAR.

| Item | Position | Why there |
|---|---|---|
| Custom PCB, **120 × 90mm** | **rear**, X −135…−45, **Y ±60**, on 15mm standoffs at **(−130, ±55), (−50, ±55)** | Rear is what makes both the cable reach *and* the CG work — see below. **Outline decided 2026-09-03** — see [../circuit/board-outline.md](../circuit/board-outline.md). The 90mm axis stays fore-aft, so the *Why the controller went to the rear* table below still applies unchanged and the **175mm worst-case motor lead still holds**. 🔴 **What does not survive is the neighbourhood**: at Y ±60 the board now covers the 19V boost converter and the two 45mm PC-plate standoffs at (−133, ±58) and (−50, ±58). Both must move before the plate is cut. |
| Battery, 4× 32140 | **X −40…100, Y ±66.25**, Z 74.50…107.50 | ⚠️ **Re-measured and moved 2026-09-06.** Cells are **Ø33, not Ø32**, so four across come to **132.5mm** (132 + ½ for the tab where one cell joins the next) and the pack is **33mm** tall. It also went **5mm forward**: its rear face used to sit at X −45, touching the controller PCB's front edge with **0.00mm** of gap, and now has **5.00mm**. There is room — the camera bracket does not start until X 114. Still pushed forward far enough to balance the rear-mounted mini PC. Clears the wheel pocket at Y 78 by **11.75mm** |
| BMS **87 × 35 × 8** — measured 2026-09-06 | on top of the pack, **X −13.5…73.5, Y ±17.5**, Z 107.50…115.50 | Was assumed 50 × 60 × 10. It is longer and thinner than that, so it lies with its **87mm along X**, centred on the pack. That is what keeps it clear of the A1's mounting screws: the two hole pairs are at Y ±20 and ±27.5, outside the BMS's ±17.5, and its top has **3.98mm** to the PC plate's underside. Wires to the cell taps. |
| Boost converter 35 × 65 × 25 | **rear**, X −128…−63, Y 31…66, on **10mm standoffs** (Z 76.8–101.8) | Moved off the front deck 2026-08-29 so the front is clear for the camera bracket and the front ToF. See the note on covered bracket screws below. |
| **PC plate 248 × 126** (X −140…108), rear on **28.4mm standoffs stacked on the controller's own holes** at (−130, ±55), (−50, ±55), front on **45mm at (103, ±55)** — ⚠️ **changed 2026-09-06** | Z 111.8–115.8 | Extended forward 2026-08-29 so it also carries the LiDAR: its top surface is at Z 115.82, which *is* the A1's mount face. Drilled 4 × Ø3.5 at the A1's own pattern. |
| Mini PC **125 × 110 × 40**, **on 2.5mm rubber feet** | PC plate, rear, centred in Y | **Z 124.00 → 164.00** — ⚠️ **corrected 2026-09-05**: it stands on two 2.5mm rubber strips along its left and right edges, so the roof is **42.5mm** above the plate, not 40. That 2.5mm is exactly what put it inside the A1's scan window. Was 115.8 → 155.8. User-measured; the 125mm side runs front-to-back with the **power-button face pointing rearward**, so every port is reachable from the back of the robot |
| **Top plate 252 × 260** (X −140…112), 75mm standoffs at (−100, ±70), (0, ±110), **(103, ±55)** | Z 141.8–145.8 | Front edge pulled back 28mm so the camera stands in front of the plate rather than under it. One **merged** cutout: rear-open U-notch (Y ±60) running into the LiDAR recess (Y ±37.1) — see the bridge defect below. Standoffs 5/6 moved 120 → 103 or they would sit in front of the shortened plate holding nothing; 103 is the rearmost they can go before fouling the battery cells (which end at X 95). |
| RPLIDAR A1 **96.17 × 70.00 × 54.60** | X **−7.50…88.67**, **belt/motor pod facing rearward**, **recessed 20mm** | ⚠️ **Rewritten 2026-09-05.** Base at **131.48** on 4 × **M2.5 40mm** standoffs that replace the A1's own 30mm ones. Its opening is a **10mm window, 40…50mm above the base**, not a plane — the lens fills the whole window, so **the beam is designed against 40mm**: **Z 171.48**, clearing the mini PC's roof (164.00) by **7.48mm**. Before the lift the mini PC's roof stood **2.52mm inside** the window and hid **81.6° of the scan**. Robot height **186.08**. **Scan origin X +53.67, Y 0.00** — 13.09mm off the footprint centre, which is why the orientation matters; the round body faces **forward**, the belt-driven motor pod **rearward**, confirmed against the part 2026-09-05. |
| RealSense D435 **25.05 × 90 × 25** (lgdx2's modelled body) | **X 112…137.1, optical centre Z 125mm**, on a two-leg bracket (X 114…134, Y ±36…44) | Raised and pulled inboard 2026-08-29: the lens now sits **3mm inside** the plate edge instead of 23mm outside it. Covers what the LiDAR's plane cannot see. |
| VL53L5CX ToF, front | **X 129.35…140**, Y ±12.5, Z 71.7…82.3, **optical centre Z 77** | Real vendor STEP, sensor face flush with the plate edge; the plate stops occluding its cone after 25mm |
| VL53L5CX ToF, rear | **X −140…−129.35**, same Y/Z | Mirrored; bracket capped at Z 81.0 to clear the controller at 81.8 |

**Robot height 170.40mm**, set by the top of the A1 at Z 170.40. Plate
mass — ⚠️ **these three figures were computed at 5mm acrylic, but the plates are 4mm**; multiply by 0.8 for the real numbers (bottom 230g, PC plate 152g, top 197g, **578g total**, ~145g less than stated). Overstating plate mass is conservative for torque and tip-over, so nothing derived from it is unsafe. At 5mm: bottom 287g + PC plate **190g** (grown to
carry the LiDAR) + top **246g** (was 288g; the plate lost 28mm of length) =
**723g**. All three
plates verified as single solids after the notches and holes are cut.

#### ⚠️ Defect found and fixed: the 1mm acrylic bridge (2026-08-29)

In v9 the top plate's two cutouts were the mini-PC U-notch (X −145…−3) and
the LiDAR recess (X −2…99). **They left a 1mm-wide, 74mm-long strip of
acrylic between them** — a hinge, not a structure, and exactly the kind of
stress riser that cracks PMMA. Nobody asked the question that would have
caught it, which is what `.claude/rules/docs-sync.md` exists to prevent.

Fixed by moving the LiDAR back 5mm so the recess starts at X −7 and
**overlaps** the U-notch, merging the two into one stepped cutout: Y ±60
from the rear edge to X −3, narrowing to Y ±37.1 from there to X 94. No
bridge, and the plate is still one solid.

**Question answered — the hole cannot shrink at this recess depth, but the
reason is more interesting than expected.** Re-measured 2026-08-29 from the
real solid model (the first pass used the legacy STL and was wrong), slicing
the placed sensor by height above its mount face:

| Height above the mount face | Cross-section |
|---|---|
| 0 – 5mm | 75.77 × 61.00 |
| **5 – 25mm** | **91.89 × 61.00 — a narrow waist** |
| **26 – 30mm ← where the top plate sits** | **95.57 × 69.70** |
| 30 – 32.5mm | 96.25 × 70.15 — the widest point of the whole unit |
| 32.5 – 37.5mm | 89.00 × 70.00 |
| 37.5 – 55mm | **Ø70.00 — the round rotating body** |

The A1 has a **20mm-tall waist only 61mm wide**, and the current 30mm recess
puts the top plate 1mm *past* it, at 95.57 × 69.70 — within 2.5mm of the
sensor's widest point. Unlucky, but not expensive:

**Raising the LiDAR 5mm** would drop the plate into the waist and let the hole
shrink from 102 × 76 to about 95 × 65 — **11mm narrower**. It costs 5mm of
robot height (scan plane 165.8 → 170.8) and buys nothing that is actually
needed: the hole already clears by 3.1–3.3mm on every side, and the plate has
92mm of material either side of it. **Rejected — the height is worth more
than the hole.**

#### How the A1M8 is actually built — settled from the part, 2026-09-05

The unit is an **RPLIDAR A1M8** (read off the label; Slamtec's own side view
confirms it). Bottom to top it is:

| | |
|---|---|
| **4 × Ø5 standoffs, 30mm** | **external legs, under the base plate** — not columns inside a housing |
| Green PCB + the belt-drive motor | **hang down into the space the legs create.** That is *why* the legs exist |
| Black base plate, 96.17 × 70.00 | the widest part of the whole unit |
| Round rotating head, Ø70 | carries the window |

So the sensor body above the legs is only about **24.60mm** tall, and the
54.60mm figure is legs + body. That answers the question this section used to
leave open, and it lands on the safe side:

> **40mm legs under a 24.60mm body is geometrically the same as the CAD's
> 10mm standoff under a 54.60mm envelope.** PC plate top → A1 top is
> **64.60mm** either way, so the beam at **Z 171.48** and the robot height of
> **186.08** both hold, and no CAD rework is needed.

⚠️ The CAD's `Lidar` solid draws the leg region as a **filled envelope**
rather than four legs plus a PCB and a motor. That is deliberate and
conservative — it over-states the obstruction, never under-states it.

🔴 **The recess cannot shrink to four small holes.** The PCB and the motor
pass through it as well as the legs. Measured against the placed geometry:

| | |
|---|---|
| A1 at the recess band (Z 147.48…151.48) | 91.89 × 61.00 → clears 102 × 76 by **5.06 / 7.50** per side |
| Widest band, the base plate (96.25 × 70.15) | must pass the hole during assembly — clears by **2.88 / 2.92** |
| A1 ↔ top plate | **5.91mm** |
| A1 ↔ PC plate | **10.00mm** — the leg space |
| A1 ↔ mini PC | 2.50mm horizontally, unchanged |

**Assembly order follows from that**: bolt the A1 to the PC plate on its legs
first, then lower the top plate over it. 102 × 76 stays.

The original note on the waist: that waist
is a natural place to clamp the sensor from the sides, and clamping may be
the better answer anyway, because the four assembly nuts hang 3.10mm below
the mount face and a flat plate underneath will foul them.

#### The A1 in the layout — real solid model (2026-08-29, revised)

⚠️ **The STL was wrong and has been deleted.** The mesh taken from
`assets/orbibot-legacy/` did not match the user's actual unit — it was ~1.5mm
oversize in width and its top was a plain rounded block. Replaced by
**`chassis/parts/lidar-rplidar-a1.FCStd`**, a proper solid model of the real
sensor supplied by the user.

Two things got better as a result:

1. **No mesh, no proxy.** The FCStd is BRep — six real solids — so it does
   display *and* boolean collision maths. The `Mesh::Feature` + hidden
   `Lidar_Proxy` split is gone; there is one `Lidar` object now.
2. **The measurements are trustworthy.** Every number below is read off the
   model, not off a drawing or a scan.

| | Value |
|---|---|
| Sensor envelope | **96.17 × 70.00 × 54.60 mm** |
| With the 4 assembly nuts | 96.17 × 70.00 × 57.70 (nuts hang **3.10mm below** the mount face) |
| Round body | **Ø70.00**, spin axis **35.00mm** from one end, 61.17 from the other |
| Mount holes | 4 × Ø2.5, at (−92, ±28) and (−22, ±20) from the model origin — spacing **70 × 56 / 40 mm** |
| Placed | X −7.50…88.67, Y ±35, Z 112.70…170.40 — **belt/motor pod rearward** |
| Mount face | Z 115.80 · **scan plane Z 165.80** · top Z 170.40 |

Compare with what the docs previously claimed:

| | Vendor drawing | STL (wrong) | **Real model** |
|---|---|---|---|
| Length | 96.8 | 97.49 | **96.17** |
| Width | 70.3 | 71.78 | **70.00** |
| Height | 55 | 53.50 | **54.60** |

**Robot height is 170.40mm** (the STL made it look like 169.3mm).

Recess clearance measured against the real cross-section at the plate band
(Z 141.8–145.8), where the A1 is 95.57 × 69.70:

| | Value |
|---|---|
| Recess | 102 × 76 (X −7.5…94.5, Y ±38) |
| Clearance | front 6.43, rear into the merged mini-PC notch, **sides 3.15 each**; 2.50mm to the mini PC |

⚠️ **Note for the mount design:** the four nuts sit **3.10mm below the mount
face**. Whatever carries the A1 at Z 115.80 has to clear them — a flat plate
directly under the sensor will not work without reliefs.

#### Where the LiDAR actually belongs (2026-08-29)

The scan plane at 165.8mm clears the tallest object on the robot (mini PC,
155.8mm), so **the LiDAR has a full 360° at any X** — verified by sweeping a
600mm ring at the scan plane against every object: zero obstructions. X is
therefore free to choose on other grounds, and there are two:

1. **Rotation centre.** The axles are at ±80, so the robot spins about X = 0.
   A LiDAR off that centre translates while the robot rotates in place, which
   distorts scans during a spin.
2. **Blind circle.** The A1 cannot see closer than 150mm to itself. Where that
   circle falls relative to the robot's own footprint decides whether the
   blind zone is wasted.

⚠️ **Corrected 2026-08-29 — the scan origin is not the box centre.** Read off
the solid model: the spin axis sits **13.09mm off the centre of the
footprint**, 35.00mm from one end and 61.17mm from the other. Every earlier
number in this file was computed from the box centre and was wrong. The
**orientation of the A1 is therefore a real design choice**, worth 26mm:

| Scan origin | Blind beyond the FRONT edge | How |
|---|---|---|
| X 0 (ideal) | 10mm | unreachable — the mini PC is in the way |
| X 30.0 | 40.0mm | round body facing rear |
| **X 53.7** | **63.7mm** | **belt/motor pod facing rear — adopted** |

X = 0 is clearly best on both counts — and **the mini PC forbids it.** It
occupies X −135…−10 up to Z 155.8, so a LiDAR recessed to Z 115.8 cannot
pass behind X ≈ −5. Un-recessing it to reach the centre would cost **+30mm of
robot height**, which is not worth it.

#### How the A1 is actually held down — solved 2026-08-29

The LiDAR had been floating in its recess with no fastening worked out. The
model supplies the answer: **the A1 has four through-holes, screw heads
counterbored 30mm above its mount face, screws passing down through the body
and captured underneath.** So it must sit *on* something at Z 115.80, screws
from above, nuts below.

| Mount hole | Position |
|---|---|
| Rear pair | X **11.67**, Y **±20** |
| Front pair | X **81.67**, Y **±28** |

Spacing is **70mm in X**, and asymmetric in Y (±20 rear, ±28 front) — it is
the sensor's own pattern, not a symmetric one, so the DXF has to take these
four numbers literally.

⚠️ **Confirm M2.5 vs M3 against the physical unit before cutting.** The model
is ambiguous: the through-hole is Ø3.7 (loose M3) but the nut across flats is
4.70 (M2.5). The plate is drilled Ø3.5, which takes either.

**Three ways to support it were costed:**

| | Keeps 170mm? | Cost |
|---|---|---|
| Cross-bars spanning the recess | yes | 2 custom brackets, **bolted into the edge of a hole in acrylic** — the exact stress riser this project already warned about |
| A1 on top of the top plate | no, **+30mm** → 200.5mm | trivial (4 screws), and the top plate becomes solid again |
| **Extend the PC plate forward** ⭐ | **yes** | +87g of acrylic, nothing else |

**The third is the user's idea and it is plainly the best of the three.** The
PC plate's top surface already sits at **Z 115.82** — within 0.02mm of the
A1's mount face. It was already there; it just had to reach further forward.

| | Before | **After** |
|---|---|---|
| PC plate | 135 × 130 (X −140…−5) | **248 × 130 (X −140…108)** |
| Area / mass at 5mm | 17,486 mm² / 103g | **32,202 mm² / 190g** |
| Carries | mini PC | **mini PC + LiDAR** |

Three knock-on changes were needed:

1. **`TopStandoff_5/6` split.** They ran 66.8 → 141.8 in one piece and the
   extended plate would have cut straight through them. Now 45mm below the
   plate (66.8 → 111.8) and 26mm above it (115.8 → 141.8), with the plate
   sandwiched — one standoff line doing both jobs.
2. **BMS moved and turned.** At X −20…40, Y ±25 it sat directly under the rear
   pair of mount holes, leaving **3mm** to get a nut in. Turned 90° and parked
   between the two hole pairs at **X 22…72, Y ±30**, which gives **45mm of nut
   access at all four holes**.
3. **The A1's four modelled nuts were deleted.** They were positioned for the
   ~1.3mm bracket the model shipped with; against our 4mm plate they fell
   *inside* it. The real nuts go under the plate.

**Build-order note:** even with 45mm of access, bolting the A1 down is far
easier as a subassembly — fit the LiDAR to the PC plate on the bench, then
drop the whole deck onto its standoffs.

Unsupported span between the standoff lines at X −50 and X 103 is 153mm.
Computed deflection under the LiDAR's 190g on 5mm acrylic: **0.03mm** — on the
actual **4mm** it is **0.06mm**, since deflection goes as `1/t³`. Still nothing.
Not a concern.

#### Which way the A1 faces — decided 2026-08-29

The two ends of the A1 are not equivalent: the round scanning body is at one
end and the belt/motor pod at the other, and the spin axis sits 13.09mm off
the footprint centre. **The user's call was belt/motor pod to the rear.**

| | Spin axis | Front blind zone |
|---|---|---|
| Round body rearward | X +30.0 | 40.0mm |
| **Belt/motor pod rearward — adopted** | **X +53.67** | **63.7mm** |

**It costs 23.7mm of front blind zone.** Recorded plainly because it is a real
trade, not a free choice.

Two things make it the right call anyway:

1. **Cable routing.** The A1's cable leaves the motor-pod end. With the pod
   rearward it runs straight back to the mini PC — short, and *below* the scan
   plane the whole way. With the pod forward the cable would have to travel
   ~200mm forward and back again, over or beside the sensor, where it risks
   sitting in the scan plane and reading as a permanent obstacle at 0.15m.
   (Worth confirming against the physical unit before the harness is made.)
2. **The blind zone is already covered.** The front ToF sees from 20mm and the
   camera from ~126mm ahead of the plate edge. The LiDAR's near circle was
   never what protected the front — that is exactly why those sensors were
   added.

The sensor was also slid **2.5mm further back** than the geometry strictly
required, recovering 2.5mm of the loss; it now clears the mini PC by 2.50mm,
which is the practical limit.

**Note on the earlier idea of putting the LiDAR at the top plate's front
edge:** dropped. It was one way to satisfy "no plate above the camera", but
it pushes the LiDAR *forward*, making the blind circle worse, and it forces
the recess to become a front-open notch that splits the plate into two
prongs. Pulling the plate's front edge back to X 112 achieves the same thing
with the LiDAR moving the *right* way.

### The LiDAR recess — what it is actually worth

The user's idea: the A1's lower section (base PCB, motor, drive) is ~30mm of
its 55mm height. Drop that through a hole in the plate and only the 25mm
drum stands above it, putting the scan plane 20mm above the plate instead of
50mm.

**On its own it saves nothing.** The scan plane's height is pinned by the
mini PC's roof, not by the plate — recess the LiDAR 30mm and the plate has
to rise 30mm to compensate. Measured, with the 40mm-tall mini PC:

(Heights below use the real 54.60mm LiDAR model.)

| | Scan plane | Robot height |
|---|---|---|
| One upper plate, no recess | 165.8 | 170.4 |
| One upper plate, LiDAR recessed | 135.8 | **blocked by the PC** |
| Three plates, LiDAR recessed | 165.8 | **170.4** |
| Three plates, **no** recess | 184.8 | 189.4 |

**Where it does pay: it makes the three-deck layout free.** Without the
recess the same arrangement costs 19mm of extra height; with it, the
layered lgdxrobot2 look comes at exactly the same height as a single
plate (170.4mm on the real LiDAR model). That is the whole reason this layout is affordable.

How deep a recess is possible is set by what sits underneath, not by the
LiDAR: over the battery (top 98.8) there is room for 30mm here; a recess
over the controller could go further, one over a taller item less.

### Why the controller went to the rear

Three things were pulling against each other: CG wants the battery central,
cable length wants the controller central, and both cannot occupy the centre
of one deck. Measured, with the confirmed **200mm motor lead**:

| Controller position (90mm along X) | Worst cable, routed | Fits 200mm? |
|---|---|---|
| X −135…−45 (rear) | 175mm | ✓ |
| X −45…45 (centre) | 85mm | ✓ but the battery cannot then fit |
| X 45…135 (front) | 175mm | ✓ |
| X 75…165 or further out | 205mm+ | ✗ |

Rear and front are equally fine for cables, but **not for balance** — the
mini PC is at the rear, so putting the controller there too lets the battery
move forward to counterweight it:

| Layout | CG X | Rear / front |
|---|---|---|
| **Controller rear, battery X −45…95** | **+5.9** | **46 / 54** ✓ |
| Controller front, battery pushed back | −10.1 | 56 / 44 |

### Verified balance (from the placed geometry, 2026-08-29)

| | v9 | **v10** |
|---|---|---|
| Total mass | 4308 g | **5570 g** |
| CG X | +3.3mm | **+0.9mm** |
| CG Z | 84.0mm | **83.4mm** |
| Load split | 48 / 52 | **rear 49.4% / front 50.6%** |
| Static tip-over | 50° / 42° | **50° side, 44° fore/aft** |

The v10 total is higher because the two ToF sensors, the camera bracket and
the placeholder lines (PCB + wiring 200g, fasteners/brackets 100g, misc 70g)
are now all counted; the top plate itself got 41g *lighter*.

**CG X +0.9mm is as close to dead centre as this layout can get**, and the 1.6kg of steel wheels at axle height pulls CG Z down to 83.4mm, which is why the tip-over angles improved despite the extra mass. Three
2026-08-29 moves happened to cancel each other almost exactly: the camera
went back and up (−26mm X), the boost converter went to the rear
(+245mm of lever the other way), and the top plate lost 28mm off its front.

The battery still cannot move further back than X −45 without hitting the
controller, and the controller cannot be shorter than 90mm in X without the
front motor cables running long — those constraints are unchanged.

#### Cost of moving the boost converter (2026-08-29)

The user asked for it at the rear so the front deck reads clean. The only
place it fits there is X −128…−63, Y 31…66, and **that footprint sits over
four motor-bracket screw holes** — (−65, 34), (−95, 34), (−65, 58), (−95, 58).
Every alternative position in that strip either fouls TopStandoff_1 (which
sits at X −100, dead centre of the strip) or covers the same screws.

Mitigation: the converter is mounted on **10mm standoffs** (Z 76.8–101.8)
rather than flat on the plate, so a long hex key still reaches the screws
underneath. Awkward, not blocked. It clears the PC plate above by 10mm and
TopStandoff_1 beside it by 1mm.

### ⚠️ Near-field sensing — what actually sees the ground in front

Revised 2026-08-28. **Correction to the earlier note in this file: the
D435's Min-Z is not a fixed 28cm.** Min-Z scales linearly with the depth
stream's X-resolution, so it is a *configuration* choice, not a hardware
limit:

| Depth resolution | Min-Z | Min-Z sphere meets the floor at (camera 84mm) |
|---|---|---|
| 1280 × 720 (max) | 254mm | 239mm |
| **848 × 480** (Intel's "optimal" for D435) | **168mm** | **146mm** |
| 640 × 480 | 127mm | 95mm |
| 424 × 240 (what v1 actually ran) | 105mm (spec floor) | 63mm |

The 0.28m figure quoted everywhere is Min-Z **at max resolution**. Intel's
product spec sheet lists the D435's Minimum Depth Distance as **0.105 m**.
Disparity Shift (0→128) can roughly halve Min-Z again, trading away max
range.

**Mounting the camera low is what neutralises Min-Z.** The Min-Z sphere
meets the floor at √(MinZ² − h²), so a low camera loses far less floor to
it than a high one. At h = 84mm and 848×480 that radius (146mm) falls
*inside* the FOV's own floor edge (152mm) — the floor is measurable from the
moment it enters frame, and **Min-Z stops being the binding constraint at
all.** The mount height chosen for packaging reasons is what buys this.

| Tilt | FOV floor edge | Nearest measurable floor point, by depth resolution |
|---|---|---|
| | | 1280 / 848 / 640 / 424 px |
| 0° (level) | 152mm | 239 / **152** / 152 / 152 mm |
| 5° | 125mm | 239 / 145 / 125 / 125 mm |
| 10° | 104mm | 239 / 145 / **104** / 104 mm |
| 15° | 87mm | 239 / 145 / 95 / **87** mm |

**Tilt alone does nothing at 848×480** — the Min-Z sphere pins the answer at
145mm however the camera is aimed. Tilt only buys ground if resolution comes
down with it; 640×480 + 10° is the useful combination (104mm).

At the design point (848×480, level), referenced to the robot:

**Superseded 2026-08-29 by the raised mount** — the table below is the v10
geometry (lens X 137, 3mm *inside* the plate edge, optical centre Z 125),
measured from the plate edge:

| Tilt | v9 (centre 84.3, lens 23mm proud) | **v10 (centre 125, lens 3mm inboard)** |
|---|---|---|
| 0° (level) | 175mm | 223mm |
| 10° | 168mm | 151mm |
| **15°** | 168mm | **126mm** |
| 20° | 168mm | **109mm** |
| min-Z hard floor | 145mm | **112mm** |

Raising the camera shrinks the min-Z blind radius — √(MinZ² − h²) falls as h
rises — from 145mm to **112mm**, a limit no amount of tilt could beat before.
The price is that **tilt is now mandatory, not optional**: level, the raised
camera is worse (223mm vs 175mm), because the FOV edge moves out with height.
**15° down is the design point.**

#### The other half of the tilt trade-off: what it costs upward

Carried over from the earlier analysis — the same tilt that buys near ground
gives up range on tall things. Computed for the D435 against a 5-foot person:

| Camera height, level | Face (1450mm) enters frame at | Chest (1000mm) at |
|---|---|---|
| 72mm (lgdxrobot2's height) | 3.54 m | 2.39 m |
| 84mm (ours) | 3.51 m | 2.36 m |
| 166mm (top plate) | 3.30 m | 2.14 m |

**Raising the camera barely helps** — a standing person is so much taller
than the robot that height is not the lever. Tilt is:

| Upward tilt | Face visible from | Floor visible |
|---|---|---|
| 0° | 3.51 m | ✓ from 0.15 m |
| 10° | 2.25 m | ✓ from 0.42 m |
| 20° | 1.56 m | only from 3.85 m |
| 30° | 1.10 m | never |

So the bracket must be **tilt-adjustable**, and the adjustment is a real
operating trade, not a build-time nicety: down for obstacles, up for people.
Depth's 58° FOV beats RGB's 42.5° throughout (face from 2.46m at 0°).

#### The gap no optic covers: 0–150mm

| Sensor | Near limit | Height coverage |
|---|---|---|
| RPLIDAR A1 | 0.15m | one plane at Z 166mm — nothing else, ever |
| D435 @ 848×480 | floor from 172mm ahead of the plate | forward 3D cone only |
| **0–150mm** | — | **nothing** |

The LiDAR is a much weaker safety net here than it looks. The robot's
tallest point is 170.4mm, so its collision-relevant height band is
**0–170mm — and the LiDAR samples one plane at 165.8mm, leaving 98% of that
band unsampled.** Every low obstacle the robot can actually hit is the
camera's responsibility, not the LiDAR's.

#### ⚠️ Methodology: `Shape.BoundBox` lies about filleted shapes

Second measurement trap found in this project, after the STEP-shell collision
bug above. FreeCAD's `Shape.BoundBox` is derived from the underlying surface
parametrisation, so on a **filleted** solid it over-reports:

| | `BoundBox` | `optimalBoundingBox()` | Truth |
|---|---|---|---|
| lgdx2 D435 body | 25.05 × **92.06 × 27.06** | 25.05 × **90.00 × 25.00** | 90 × 25 |

Placing the camera off the loose box put it **1mm out of position**, silently.
`common()` volumes stay exact, so collision *results* were never wrong — but
any placement or clearance computed from a bounding box must use
`optimalBoundingBox()` on curved geometry.

#### VL53L5CX module — measured from the vendor STEP (2026-08-29)

Source file copied into the repo as `circuit/parts/tof-vl53l5cx.step` (AliExpress-type
breakout, same part RoboticsBD sells as `RBD-3100`). Measured in FreeCAD, not
taken from a listing:

| | Value |
|---|---|
| Envelope | **25.00 × 10.60 × 10.65 mm** |
| PCB | 1.56mm thick; 16mm body + two mounting ears out to 25mm |
| Sensor face | **1.30mm proud** of the PCB front |
| Header + pins | **8.14mm behind** the PCB — right-angle, so **the cable exits rearward, directly opposite the sensing direction** |
| Mounting | **2 × Ø3.0mm (M3), 19.7mm pitch**, both on the module centreline |
| Pins | VIN, GND, SCL, SDA, INT, **LPn** — 6 at 2.54mm pitch |

**The pinout confirms the board spec exactly.** `circuit/components.md` had
already defined a 6-pin generic sensor port as 3V3 / GND / SDA / SCL / XSHUT /
INT; the module's LPn *is* XSHUT. Nothing on the board needs changing.

**Bracket constraint worth recording**, because it is not obvious and it bit
the first attempt: the header body occupies **Y ±7.65 at Z 71.95–74.45** —
between the two mounting ears and below the hole line. A bracket tab running
straight up from the plate to the M3 hole at Z 77 passes through it. The
brackets are therefore **two posts outboard of the 25mm module (Y ±13…17)
with short tabs reaching inward at Z 74–80**, above the header. Zero
collisions verified.

#### Why this is mostly a software problem — and where it isn't

Nav2's obstacle/voxel layer **marks and keeps** what the camera saw: an
object seen at 800mm stays in the local costmap as the robot closes and it
leaves the frame. For *static* obstacles the blind zone is therefore already
handled, which is why no mainstream indoor robot covers 0–15cm optically.
What costmap memory cannot cover:

1. Something that **appears inside** the gap — a foot, a pet, a rolling ball.
2. **Odometry drift**, which on a skid-steer platform (this one) is worst
   exactly during the turns where the memory is being relied on.
3. A **cliff** (stair edge) approached faster than the depth pipeline reacts.
4. Failure of the mini PC, the USB link, or Nav2 itself — v1 had **no** stop
   path independent of Linux.

The industry answer to those four is contact/proximity hardware, not optics:
TurtleBot 4 / iRobot Create 3 carries **2 bumper zones, 4 IR cliff sensors
and 6 IR obstacle sensors** underneath its LiDAR + stereo camera.

#### Benchmarked against three real robots (2026-08-28)

Checked after the layered stack was first drafted, and it **changed the
arrangement** — see the rear-coverage finding below.

| | lgdxrobot2 | Hiwonder ROSorin | Husarion ROSbot 3 | **OrbiBot v2** |
|---|---|---|---|---|
| Price class | open-source | $430 | ~$2500 | — |
| L × W × H (mm) | 240 sq. | 277 × 204 × 166 | 200 × 233 × 197 | **280 × 260 × 171** |
| Weight | — | 2.26 kg | 2.84 kg | **4.31 kg** |
| Wheel | mecanum | 80 × 38 | 84 | **85 × 38** |
| Ground clearance | — | 46mm | 23mm | 62.8mm under the plate, **~20mm under the motor cans** (verify in CAD) |
| Compute | — | Jetson / Pi 5 | Pi 5 | x86 mini PC |
| Depth cam near limit | D435 | Aurora 930 Pro, **15cm** | OAK-D Lite | D435 @848×480, **16.8cm** |
| **Near-field sensors** | **none** | **none** | **4× VL53L0X** | see below |
| Camera mount | low, front edge, exposed | raised + **set back** | on a mast **above** the LiDAR | low, front edge, **jutting 23mm** |

Three things fall out of this table.

**1. The size is right.** 280 × 171mm against ROSorin's 277 × 166mm, on
85 × 38 wheels against its 80 × 38, is near-identical — arrived at
independently from battery, mini PC and coupling geometry. Where OrbiBot
differs it is a deliberate choice: **wider** (260 vs 204) because the wheels
sit inside the plate in lgdxrobot2's style, and **heavier** (4.31 vs 2.26kg)
because of the x86 mini PC and LiFePO4 pack instead of a Pi and Li-ion.

**2. The Min-Z "problem" is normal.** ROSorin's depth camera bottoms out at
**15cm** — the same place ours does at 848×480 — and it ships with no
near-field sensors at all. The blind zone is the industry's normal operating
condition, not a defect in this design.

**3. ⚠️ Nothing watches the rear — the gap this benchmark actually found.**
ROSbot 3's four ToF sensors publish `/range/fl`, `/range/fr`, **`/range/rl`,
`/range/rr`** — two front, **two rear**, all horizontal. Not cliff sensors.
That placement is not decoration: **Nav2's default recovery behaviour is to
back up and spin.** OrbiBot is totally blind behind — the camera faces
forward and the LiDAR only samples the 166mm plane — so the robot reverses
without vision at exactly the moment it is already lost. The first draft of
the stack below put all three sensors forward and down. That was wrong.

#### Layered stack — adopted 2026-08-28, arrangement revised after benchmarking

| Layer | Sensor | Range | Runs on |
|---|---|---|---|
| Global map / localisation | RPLIDAR A1 @ 166mm | 0.15–12m, one plane | Mini PC (USB) |
| Local 3D obstacles + cliffs | D435, 848×480, tilt-adjustable | 0.17–3m cone | Mini PC (USB 3) |
| **Near field, front** | **1× VL53L5CX, front centre** — 8×8 zones, 63° | 0.02–4m | **STM32, I2C** |
| **Rear coverage** | **1× VL53L5CX, rear centre** | 0.02–4m | **STM32, I2C** |
| Cliff | *absorbed* — the lower zone rows of both L5CX watch the floor | — | STM32 |
| Contact backstop (deferred) | 2× bumper microswitch | contact | STM32, GPIO interrupt |

**Front-and-rear coverage** is copied from ROSbot 3 rather than invented; the
*part* is a VL53L5CX rather than ROSbot's plain spot sensors, because it was
confirmed in local stock (BDT 2,250, RoboticsBD Uttara) and at that price two
wide sensors beat four spot sensors plus two cliff sensors on both coverage
and cost. Full comparison in
[circuit/components.md](../circuit/components.md).

Putting the last three on the **STM32 rather than the mini PC** is the whole
point: they form a stop path that does not depend on Linux, USB, ROS2 or
Nav2 being alive — a firmware-level e-stop, the thing v1 never had.

**This is a board decision and the board is being designed now.** The
lgdxrobot2 reference schematic breaks out **no I2C header** (verified — only
the BlackPill symbol's pin alternate-function labels appear, no I2C net) and
has no bumper or ToF inputs. See [circuit/components.md](../circuit/components.md).

#### ⚠️ The camera is the most exposed part of the robot

Found by comparing against the two commercial robots, 2026-08-28.

The D435 sits at X 138…163 with the plate edge at X 140 — it **juts 23mm past
the front of the chassis, at 72–97mm above the floor.** That is exactly chair-leg,
table-leg and door-frame height. The first thing the robot touches in a
collision is a $200 sensor.

Both commercial robots protect theirs, in different ways:

| | How | Cost |
|---|---|---|
| ROSorin | raised on a bracket and **set back** from the front | none |
| ROSbot 3 | on a **mast above the LiDAR** (body 141mm → 197mm with mast) | +56mm height |
| lgdxrobot2 | not protected — jutting 22mm, same as ours | — |

**Decision: pull the camera back behind the plate edge; do not raise it.**

- Setting it back costs ~23mm of floor coverage at level mount (172 → ~195mm
  ahead of the plate) — and a **10° down tilt at 640×480 more than recovers
  it** (104mm). The adjustable bracket already covers this.
- **Raising it to the top plate does not work**: the camera body is 25mm tall,
  so at top-plate height (145.8) it would span 145.8–170.8mm and **block the
  LiDAR's own 165.8mm scan plane**. A hard geometric conflict.
- A ROSbot-style mast clears the LiDAR but adds ~55mm of height to a robot
  whose 171mm compactness was deliberate — and departs from the three-deck
  look chosen on aesthetic grounds.

Keeping the camera low is still right for a 171mm robot whose whole job is
low obstacles. Only the exposure needed fixing, and the cheap fix is enough.

**Mechanical consequences — open CAD items, none of them in
`chassis-layout-v10.FCStd` yet:**

1. Camera bracket moved back so nothing protrudes past X 140.
2. ~~One ToF at the front centre and one at the rear centre~~ — **done
   2026-08-29**, real vendor geometry, brackets modelled, zero collisions.
   Both cones are unobstructed; at optical centre Z 77 the lower zone rows
   see the floor from **186mm** out, which is what makes them the cliff
   detector — 246mm before the front wheel contact patch reaches the edge.
3. Bumper: **pins reserved on the board, mechanism deferred**. A bumper needs
   a floating bar with travel and springs — a real sub-assembly on laser-cut
   acrylic, and none of the three reference robots has one.

Electrically this is settled — see
[circuit/components.md](../circuit/components.md) →
*Near-field sensor subsystem*. The board cost is **1 new IC**; the one real
risk is the long I2C run from the rear-mounted board to the front sensors.

#### ⚠️ Reversing the drivetrain decision — mecanum, 2026-08-29

**4WD skid-steer on 85mm rubber wheels was a locked decision. It is reversed.**
The chassis now runs the **100mm steel mecanum wheels carried over from v1**.

The torque calculation below is what forced it. On the owned 1:30 motors:

| | Turn in place | vs 3.3 kg·cm rated |
|---|---|---|
| 85mm rubber, skid-steer, 4.38 kg | 4.35 kg·cm | **132% — fails** |
| **100mm mecanum, 5.57 kg** | **1.26 kg·cm** | **38% — passes** |

Heavier robot, **a third of the torque demand**. Mecanum rollers *roll* during
a rotation where a rubber tyre has to *scrub*, and scrubbing is the entire
problem. Yahboom's own application table says the same thing: at 1:30 they
rate a **differential** car at 2–3 kg and a **mecanum** car at 4–6 kg, on
identical motors.

It also explains why v1 worked. v1 was mecanum at ~5kg — inside Yahboom's
4–6 kg band. v2 as skid-steer at 4.38 kg was outside the 2–3 kg one. The
robot got lighter and the motors got *more* loaded, because the drivetrain
changed.

**What made this acceptable rather than a retreat:**

1. New motors are not available in Bangladesh right now, and MD520Z56 (1:56,
   6.5 kg·cm) is the only ratio that would rescue the rubber-wheel build.
2. The wheels are **already owned** — zero cost, available today.
3. **lgdxrobot2 runs mecanum**, documented end to end. It is a standard path,
   not an experiment.

**What it costs, stated plainly:**

| | Cost |
|---|---|
| Mass | **+1.2 kg** — the steel wheels are 400g each against the rubber's ~100g. The robot returns to 5.57kg, the same weight as the v1 the user remembers as heavy. The lighter body is spent on the wheels. |
| Firmware / ROS2 | **Mecanum kinematics comes back into scope** — the original reason v2 dropped it. Mitigable: driving the wheels as pure differential (never commanding vy) is a valid subset of mecanum kinematics and keeps Nav2 identical, while still getting the full torque benefit, because the advantage is in the wheel and not in the control. |
| Odometry | Mecanum rollers slip, so wheel odometry drifts more than differential. It matters here — this robot's job is SLAM. IMU and LiDAR scan-matching carry it in practice, but it is a genuine regression. |
| Rotating inertia | Four steel wheels are ~4× the rubber ones; slower angular response and more current on acceleration. |

**What it buys beyond the torque:**

| | |
|---|---|
| Ground clearance | 15.8 → 22.44 → **21.50mm**, measured under the motor bracket (the lowest point) |
| Tip-over | 49°/43° → **50°/44°** — 1.6kg at wheel height pulls the CG down to Z 83.4 |
| Board | Motor *current* drops to ~1.0A per motor, so the driver's current headroom stops being a problem. **The driver question did not close** — a separate *voltage* finding (TB6612FNG absolute-max 15.0V against a 14.6V pack) reopened it on the same day, and the board now uses **DRV8874 ×4**. See [circuit/board-design.md](../circuit/board-design.md) |
| Motion | Strafing available if it is ever wanted |

#### ⚠️ Torque calculation — done 2026-08-29, and 1:30 does not pass

The motors are already owned from v1: **JGB37-520, 1:30, 333 RPM, 3.3 kg·cm
rated, 4.8 kg·cm stall, 3A stall current** (from
`assets/orbibot-legacy/docs/hardware/components.md`).

Computed against the placed CAD: **4.381 kg** on 4mm plates, wheel radius
44.32mm, wheelbase 160 × track 200mm.

**Driving straight is trivial. Turning in place is not.**

| Case | N per wheel | kg·cm per wheel |
|---|---|---|
| Rolling, hard floor (Crr 0.02) | 0.21 | 0.10 |
| Rolling, carpet (Crr 0.05) | 0.54 | 0.24 |
| 10° slope | 1.87 | 0.84 |
| 15° slope | 2.78 | 1.26 |
| Accelerate 0.5 m/s² | 0.55 | 0.25 |
| **Turn in place, µ 0.5** | 6.88 | **3.11** |
| **Turn in place, µ 0.7** | 9.63 | **4.35** |
| **Turn in place, µ 0.9** | 12.38 | **5.59** |

Turning in place, all four tyres scrub sideways. Each carries W/4 at a radius
of √((L/2)² + (T/2)²) = 128mm from the centre, so the resisting moment is
µ·W·0.128 = **3.85 N·m at µ 0.7**. The drive force fights it on a moment arm
of only T/2 = 100mm, which is why the number is so much larger than anything
else in the table.

| Ratio | RPM | Speed | Rated | Stall | Turn-in-place demand |
|---|---|---|---|---|---|
| **1:30 (owned)** | 333 | **1.55 m/s** | 3.3 kg·cm | 4.8 | **132% of rated, 91% of stall** |
| **1:90** | 111 | **0.52 m/s** | 9.9 kg·cm | 14.4 | **44% of rated, 30% of stall** |

**1:30 fails on both counts.** It has to run essentially stalled every time the
robot turns, and 1.55 m/s is roughly triple a sensible indoor speed (ROSbot 3
tops out at 1 m/s).

**Why this worked in v1 and does not now — the drivetrain changed.** Mecanum
wheels have free rollers, so rotating in place is nearly a rolling motion.
Skid-steer rubber tyres have to **scrub**. The same motors on the same floor
face a completely different load once the wheels stop being omnidirectional.
Mass went up too (≈3kg → 4.4kg), but the drivetrain change is the bigger half.

**This couples straight into the board.** Torque and current move together: at
1:30 a turn pulls each motor near its 3A stall figure, **≈12A for four**. The
TB6612FNG on the reference board is 1.2A continuous / 3.2A peak *per channel*
— it cannot carry that. At 1:90 the same turn needs about a third of it,
comfortably inside the driver. The motor-driver headroom question already
flagged in `circuit/components.md` is really the same question as this one.

> **Superseded 2026-08-29.** Reversing the drivetrain to mecanum solved this
> from the other end — a mecanum turn needs 1.26 kg·cm, not 4.35, so the
> current never reaches 3A per motor and 1:30 is kept. The driver was still
> replaced, but for **voltage**, not current: DRV8874 ×4.

**Recommendation: 1:90.** It is what lgdxrobot2's BOM specifies ("gear ratio of
at least 1:90") and what Hiwonder ROSorin runs on the same motor family — two
independent designs of this size and mass agreeing. **1:56 / 1:60 is a
reasonable middle** if a faster robot is wanted: ~0.8 m/s and ~66% of rated
torque on the turn.

⚠️ **The v1 motors do not carry over.** Everything else about them does — same
JGB37-520 body, same 37mm bracket, same 6mm D-shaft, so the CAD, the mounting
geometry and the couplings are all unaffected. Only the gearbox ratio changes.


### Motor cable routing (2026-08-28)

The JGB37-520's encoder connector exits the **rear (inboard) face** of the
motor, on the can axis at Z = 36.8 — 26mm below the bottom plate. Cables
come up through the plate rather than round the outside.

| | Value |
|---|---|
| Cable holes | **4 × Ø10mm** at (±80, ±8) — one per motor, directly above the motor axis in X and 12mm inboard of its rear face, so the connector has room before the cable turns upward |
| Matching holes in the middle plate | Same four positions, so each cable runs straight up to the PCB deck |
| Clearance | Verified in solid plate; clear of the battery, the brackets, the bracket screw holes and the standoffs |
| Grommets | **Use rubber grommets.** Laser-cut acrylic leaves a hard square edge that will chafe through insulation under vibration. Ø10 hole ⇒ ~Ø6–7mm grommet bore. |

**Board position is set by cable reach.** Routed lengths (motor connector →
hole → up → nearest board edge), for the PCB at the **front of the bottom
deck** as now built:

| Motor | Routed | With 20% slack |
|---|---|---|
| front pair | 50–59mm | 60–71mm |
| **rear pair** | 150–159mm | **180–191mm** |

Within a ~200mm lead, but only just — and only because the PCB now sits
8mm above the bottom plate instead of on a raised deck. On the earlier
raised-deck layout the same pair needed 204mm, which did not fit.

For comparison, mounting the PCB **under** the bottom plate, centred, gives
46mm on all four — by far the shortest, at the cost of serviceability.

⚠️ **The 200mm figure is the usual length for this motor family, not a
confirmed spec for the exact part being bought.** Measure the real lead
before committing; if it is shorter, either extend it or move the PCB down
under the bottom plate.

**Why the mini PC forced new standoff heights**: the reference gaps are 35mm
(bottom→PC plate) and 31mm (PC plate→top). The SER5 Pro is **42mm** tall and
fits neither. 40mm standoffs to the middle plate clear the 32mm battery by
8mm.

**Plate mass** (5mm acrylic, computed from the actual CAD areas): bottom
269g, middle 397g — **666g for two decks**, before a top plate.

## Motor + bracket — real dimensions (2026-08-28, from Yahboom MD520 page)

Supersedes the placeholder bracket bbox (40×43×47mm) borrowed from the
lgdxrobot2 reference — this is the actual product page for the motor being
sourced: [Yahboom MD520](https://category.yahboom.net/products/md520)
(same JGB37-520-family motor, multiple gear ratios available — 1:19, 1:30,
1:56).

**Motor** (confirms and refines the earlier datasheet-derived numbers):
- Body: Ø37mm main can, Ø32.8mm secondary section, total body length 21.5+22=43.5mm
- Output shaft: Ø12mm boss (6mm long) → Ø6mm D-shaft, 15mm free length (matches the ASLONG datasheet's 15.5mm closely)
- Overall length 76mm (mounting flange to shaft tip): 76mm total — longer than the reference chassis' 67mm bbox stand-in, **needs the motor position/clearance check redone** once this length is modeled
- Mounting flange: 6×M3 bolt circle

**Bracket** (real geometry, not a placeholder):
- L-bracket, 1.5mm material thickness
- Motor-side face: 47.30mm tall, Ø31mm bolt circle (6×Ø3.2mm holes) around a central oval slot (for the motor's Ø12 boss to pass through)
- Base/mounting-plate face: 40×30mm, 4×Ø3.5mm holes on a 24×8mm-offset pattern, 2×R3 corner fillets

**Gear ratio — open question for the torque check**: legacy used 30:1.
Yahboom's own recommendation table (differential/skid-steer-style load
guidance) suggests 1:30 comfortably handles ~2-3kg for a *2-motor*
differential setup, or 4-6kg for a 4-motor mecanum-style setup — our
4-wheel skid-steer is closer to the 4-motor case. Current mass budget
(`components.md`) is trending toward ~4kg+ before final structure is
locked, which is within that range but not with large margin — confirm
with the real torque calculation before locking 30:1.

## Reference geometry — measured from `Chassis/Assembly.FCStd` (2026-08-27)

Pulled directly from the FreeCAD assembly via the FreeCAD MCP (`get_objects`/
`Shape.BoundBox`), not estimated. World coordinates: X = front/back, Y =
left/right, Z = up, Z=0 ≈ ground (wheel bottom sits at Z≈-0.1).

| Item | Value |
|---|---|
| Bottom Plate | 240×240×4mm, top face at Z=59.3 |
| Top Plate | 240×240×4mm, bottom face at Z=129.3 — **70mm** above the bottom plate top (matches the 70mm coupling nut standoffs) |
| PC Plate | 122×117×4mm, sits at Z=94.3–98.3 — **35mm** above the bottom plate top (matches the 35mm coupling nuts) |
| Motor mount positions | (±82.0, ±53.5) → **164mm wheelbase (front-rear) × 107mm motor track (left-right)** |
| Wheel hub positions | (±82.0, ±96.0) → **192mm wheel track** — wheels sit ~42.5mm outboard of the motor body per side |
| Reference (mecanum) wheel | ~74mm diameter × 48mm width (bbox 73.6–73.9 × 48 × 73.6–73.8) — **not** the 100mm mecanum wheel v1 used; this is lgdxrobot2's own smaller reference wheel |
| Motor | 37×67×37mm bbox, sits Z=10.8–47.8. **Output-shaft axis is offset 7.5mm above the motor-can axis** (can centre Z=29.31, shaft Z=36.81) — measured from the model's own cylindrical faces, not assumed. |
| Motor sections along its axis (measured 2026-08-28) | Ø33 can Y=21–42 → Ø37 gearbox Y=42–66 → **Ø12 boss Y=66–71.5** → **shaft Y=72–86.9 (14.9mm free)**. Reference models the shaft as Ø4; the real JGB37-520 is Ø6 D — diameter differs, length matches. |
| Mounting Bracket | 40×43×47mm |
| `LGDXRobot2 Board` footprint | **110×75×1.6mm**, mounted at Z=63.3–64.9 (directly on standoffs above the bottom plate) — the actual PCB outline size to check the custom board against, see `circuit/components.md` |
| `Power` (battery representation) ×2 | 78×78×23mm each, mounted side-by-side left/right (Y=±81) on the bottom deck, Z=59.3–82.3 — two separate modules, not stacked |
| `Buck Converter` ×2 | 75×76×30mm each |
| `Camera` | 25×90×25mm, mounted at the front edge (X=129.5, ~9.5mm proud of the 240mm plate edge) |
| `Lidar` | 55.6×55.6×41.3mm, sits directly on top of the Top Plate (Z=133.3–174.6) |

Top-view screenshot of the Top Plate's mount pattern (PC plate footprint,
circular LiDAR mount, camera bracket on the right edge) is in the session —
worth re-capturing once the plate is actually customized.

## Numbers the firmware/ROS2 side will need

Locked as of the v4 layout. Keeping them here so the software phase doesn't
have to re-derive them from CAD.

| Parameter | Value |
|---|---|
| `wheel_separation` (track) | **0.231 m** — measured 2026-09-05, was 0.200 |
| Wheelbase (front–rear) | **0.160 m** |
| Wheel radius (rolling) | **0.05094 m** (101.66mm OD measured on the mecanum) |
| Drive layout | **4WD mecanum**. `wheel_separation` **0.231**, `wheel_separation_x` 0.160. Can be driven as pure differential (never command vy) — a valid subset, and it keeps Nav2 unchanged |

`wheel_separation` follows the coupler, and that is exactly how it went wrong
once already: the docs assumed 0.200 m for a week against a coupler that
actually gives **0.231 m**. Keep it a config value, not a constant baked into
firmware, and re-measure it if a coupler is ever remade.

### Sensor frame origins (added 2026-08-29, from the placed CAD)

Chassis coordinates: X forward, Y left, Z up, origin on the ground at the
centre of the wheelbase (axles at X ±80).

| Frame | Origin | Note |
|---|---|---|
| `laser_frame` | **X +53.67, Y 0.00, Z 172.42** | The A1's **spin axis**, not the centre of its footprint — they differ by 13.09mm, and the sensor is mounted belt-pod-rearward. Publishing this from the footprint centre puts every scan 13mm out of place. |
| `camera_link` | X ~124.5, Y 0, **Z 131.62** | Pitched **15° down** — the bracket default, and the angle the coverage numbers assume |
| `tof_front` | X 140, Y 0, Z 83.62 | Sensor face flush with the plate edge |
| `tof_rear` | X −140, Y 0, Z 83.62 | Mirrored |

## Open questions for the chassis discussion

1. ~~45mm hex coupling sourcing~~ — **dissolved 2026-09-05.** The hex coupling
   belonged to the superseded 85mm rubber wheel and was never bought. The
   mecanum wheels use a locally made bolted flange hub that already exists,
   and it fixes the track at **231.0mm**. Nothing to source, nothing to
   choose. See *Coupling — measured 2026-09-05*.
2. ~~Top plate height~~ — **resolved 2026-08-28**: no third deck. The A1's
   50mm scan plane clears the 42mm mini PC from the same upper plate.
3. **Camera tilt angle** — the bracket must be adjustable; the right default
   (10° for floor coverage vs 20–30° for face detection at conversational
   range) depends on how much the AI/person-facing use matters. See the FOV
   table above.
4. ~~100mm wheel's real width~~ — **re-measured 2026-09-05 with the part in
   hand: 50.0mm.** The 48.51 came off v1's mesh and was 1.5mm light. The pocket
   history reads: 51 → 56mm (deepened 2026-08-29 for the mesh figure) → **52mm**
   (pulled back 2026-09-05, because the real coupler moves the wheel outboard
   far enough that the pocket no longer has to be deep). Track is **231.0mm**,
   not 200.
5. **Full hole pattern / DXF** — `chassis-layout-v10.FCStd` carries the 16
   bracket screw holes, the centre cable slot, the 4 motor-cable holes, all
   10 standoff positions, the wheel pockets, the U-notch and the LiDAR
   recess hole. The mounting grid for the electronics and the LiDAR/camera
   brackets still needs deriving, then all three plates drawn as DXFs.
6. ~~Mass, CG and torque~~ — **both closed 2026-08-29.** Balance, from the
   placed v10 geometry: **5570g**, CG X +0.9 / Z 83.4, rear 49.4 / front 50.6.
   **Torque closed by the drivetrain reversal**: the 1:30 concern was a
   *skid-steer* number — turning in place scrubs four wheels sideways. Mecanum
   turns by rolling, so the owned motors pass with margin and no regearing is
   needed. See *Reversing the drivetrain decision*.
7. ~~Real motor cable length~~ — **confirmed 200mm** by the user. The
   layout's worst case is 175mm routed, so it fits.
8. ~~5V/12V buck converter~~ — **dissolved 2026-08-29.** There is no separate
   buck module to place: the 5V rail moved **onto the control PCB**, the motors
   take `VM` straight from the pack, and no 12V rail exists. The only module
   still needing deck space was the **19V boost** — measured 2026-09-06 at
   **65 × 48 × 22**, not the 35 × 65 × 25 assumed, and now **hanging under the
   PC plate** rather than standing on the bottom deck. What replaced this question was the **board outline**, and that is
   now answered too: **120 × 90mm, 2026-09-03**
   ([../circuit/board-outline.md](../circuit/board-outline.md)). 🔴 It lands on
   top of the 19V boost. **Resolved 2026-09-06**: every free region of the bottom
   deck was measured against the real 65 × 48 module and none of them fit, so it
   moved to the PC plate's underside, over the control board. The top plate was
   ruled out — a 22mm module there reaches Z 175.48, **inside the LiDAR's
   173.48 scan window**.

### Decision note: why 85mm over 65mm

An earlier pass chose 65mm for lowest integration risk. That was reversed
once the battery layout forced chassis changes anyway, which removed the
"zero chassis change" argument that had been 65mm's main advantage.

- **85mm (chosen)**: more ground clearance, higher step-climbing height
  (~15–17mm vs ~11–13mm), higher top speed (~1.48 vs ~1.13 m/s theoretical),
  and a real vendor STEP file to design against rather than a generic
  GrabCAD stand-in.
- **65mm (not chosen)**: finer odometry resolution (0.155mm/tick @ 1320 CPR
  vs 0.202mm/tick @ 85mm) and more stall force at the wheel (~14.5N vs
  ~11.1N) — both real losses, accepted for the clearance and the better
  source data.
