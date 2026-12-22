# Chassis Assembly Schedule

Every joint in the chassis: what sits on what, held by what, and how long the
fastener has to be. Read off `chassis-layout-v10.FCStd`, not estimated.

Status tags as everywhere else: **Known** (measured from the CAD, buildable) /
**TBD** (needs the physical part in hand before it can be fixed).

**Plates are 4mm acrylic** — decided 2026-08-29, and the bought sheet measures
**3.7 – 4.0mm** (2026-09-06), so 4.0 nominal stands. Every length below assumes
4mm. The variation runs the safe way for the fasteners: a thinner plate leaves
*more* thread engaged in the standoff, not less.

---

## The stack

```
 Z 188.08  ── RPLIDAR A1 top   ← robot height
 Z 183.48  ── scan window, top
 Z 173.48  ── scan window, bottom  ← treat THIS as the beam
 Z 166.00  ── mini PC roof (it stands on 2.5mm rubber feet) — 7.48mm below the beam
 Z 153.48  ═══ TOP PLATE 252 × 260 × 4 ═══
 Z 149.48
 Z 133.48  ── A1 base, on 4 × 10mm M2.5 standoffs
 Z 123.48  ═══ PC PLATE 248 × 126 × 4 ═══
 Z 119.48
 Z  74.50  ═══ BOTTOM PLATE 280 × 260 × 4 ═══
 Z  70.50  ── the motor bracket's flange bolts to this face
 Z  50.00  ── axle centre = rolling radius
 Z  23.00  ── lowest point (motor bracket)
 Z   0.00  ── ground

Every Z rose 6.62mm on 2026-08-29 when the drivetrain reverted to mecanum, then
**dropped 0.94mm on 2026-09-05** when the wheel was measured at **Ø100.0**
rather than the 101.655 the legacy mesh claimed. Rolling radius is **50.0mm**.

The A1 then went **up 10mm on 2026-09-05**, which is where the extra height
comes from. Its opening is a **10mm window, not a plane**: 40…50mm above its
own base. The mini PC stands **42.5mm** on the same plate — 40mm of body on
2.5mm rubber feet — so before the lift its roof stood **2.52mm inside the
window's lower edge**, and it would have hidden **81.6°, 23% of the scan**,
centred on straight back, which is exactly where Nav2 reverses during
recovery. The lift leaves **7.48mm**.
```

| Level | Gap below it | Filled by |
|---|---|---|
| Bottom plate top → PC plate bottom | **45.0mm** | 45mm standoffs |
| PC plate top → top plate bottom | **26.0mm** | 26mm standoffs |
| Bottom plate top → top plate bottom | **75.0mm** | 75mm standoffs |

---

## Standoffs — **Known**, positions from the CAD

| Length | Thread | Type | Qty | Positions (X, Y) | Joins |
|---|---|---|---|---|---|
| **75mm** | M4 | F–F | 4 | **(−100, ±69)**, (0, ±110) | bottom plate → top plate |
| ~~45mm~~ | ~~M4~~ | ~~F–F~~ | ~~4~~ | ~~(−133, ±58), (−50, ±58)~~ | ⚠️ **Deleted 2026-09-06.** Both pairs sat **inside** the 120 × 90 board, and the bottom deck has no free Y band left to move them to. The PC plate's rear support now stacks on the board's own four holes — see the 28.4mm row |
| **45mm** | M4 | **M–F** | 2 | (103, ±55) | bottom plate → PC plate; its male stud passes through the PC plate and screws into the 26mm above it |
| **26mm** | M4 | F–F | 2 | (103, ±55) | PC plate → top plate |
| **15mm** | M3 | **M–F** | 4 | **(−130, ±55), (−50, ±55)** | bottom plate → controller PCB. ⚠️ **F–F became M–F on 2026-09-06**: its male stud passes up through the board and the 28.4mm standoff screws onto it, clamping the board — one part instead of two screws fighting for the same hole. ⚠️ **Moved 2026-09-03** — was (−129, ±24), (−51, ±24), a 78 × 48 pattern for the withdrawn 90 × 60 board. The real outline is **120 × 90mm on a 110 × 80 hole pattern**; see [../circuit/board-outline.md](../circuit/board-outline.md) |
| ~~10mm~~ | ~~M3~~ | ~~F–F~~ | ~~4~~ | ~~(−123, 36), (−123, 61), (−68, 36), (−68, 61)~~ | ⚠️ **Deleted 2026-09-06.** The 19V boost no longer sits on the bottom plate — the 120 × 90 board took that space. It now hangs from the **PC plate's underside**, flush, over the control board; see the PC plate's hole schedule |
| **28.4mm** | M3 | F–F | 4 | **(−130, ±55), (−50, ±55)** | 🔴 **New 2026-09-06 — controller PCB → PC plate, sharing the board's own four mounting holes.** This is what replaces the deleted 45mm pair: the deck had no room for a separate support, and the board's holes sit within 3mm of where those standoffs were. Load path is bottom plate → 15mm M–F → board clamped → 28.4mm → PC plate. ⚠️ **28.4 is not a stock length**: use **28mm** and let the 0.4mm sit in the stack's tolerance, or 25mm plus a 3.4mm spacer. Whatever total is chosen, the front pair at (103, ±55) must match it. ⚠️ The board now has to come out before the PC plate does |
| **40mm** | **M2.5** | F–F, **Ø5 OD** | 4 | **(11.67, ±20), (81.67, ±27.5)** | Carries the RPLIDAR A1, **replacing its own 30mm standoffs** — a net **+10mm** lift, and the lift is +10mm whatever the sensor's internal arrangement turns out to be, because the standoff carries the whole sensor. A short **M2.5 × 6** goes in from the top, a **M2.5 × 10** from under the plate. ⚠️ **Added 2026-09-05.** Without it the A1's beam sits level with the mini PC's roof and loses **82° of the rear scan**. It also lifts the sensor clear of anything its mounting screws leave proud of the base, so the PC plate needs no relief pockets |

The pair at **(103, ±55) is a stack**: 45mm below the PC plate, 26mm above it,
plate clamped between. Using a **male–female** standoff for the lower one makes
the joint one part instead of a screw fighting for the same hole from both
sides. If M–F is not available, substitute F–F and use a single M4×34 screw
passing through both — less tidy but it works.

---

## Screws — **Known** where the CAD fixes them

| Screw | Qty | Where |
|---|---|---|
| **M4 × 10** | **12** | Every M4 standoff end that lands on a plate: 8 for the four 75mm posts, 2 under the 45mm M–F pair, 2 into the 26mm pair. ⚠️ **Was 20** — the four deleted 45mm standoffs took 8 with them. 4mm plate + ~6mm engagement. **M4 × 8 substitutes — see below.** |
| **M3 × 12** | **16** | Motor mounting brackets → bottom plate, through the 16 holes at (±65/±95, ±38/±62). ⚠️ **M3, not M4** — the bracket's holes measure Ø3.5. **Do not buy: Yahboom ships the chassis screws and nuts with the brackets** |
| **M3 nut** | **16** | With the bracket screws — also supplied |
| **M3 × 10** | **4** | Controller standoffs → bottom plate (plate side). Was 8 — the boost's four went with it off this plate |
| **M3 × 8, countersunk** | **4** | 🔴 **19V boost → PC plate**, from above, **flush**. The boost hangs on the plate's underside and the mini PC sits directly over these four screws with only **2.5mm** under it (its rubber feet), so a normal head will foul it. Countersunk, or a pan head no taller than 2.0mm |
| **M3 × 8** | **4** | PC plate → the top of the 28.4mm standoffs, from above. ⚠️ **The board itself needs no screws** — the 15mm M–F's stud clamps it when the 28.4mm screws on. Was 8 |
| **M2.5 × 6** | **4** | **RPLIDAR A1 → the top of its standoffs.** Short — the screw only passes the sensor's own mounting ear and threads into the standoff. ✅ **Already fitted on the part and confirmed 2026-09-05.** Thread is **M2.5**, not M3 |
| **M2.5 × 10** | **4** | Under the PC plate, up into the bottom of the same standoffs: 4mm of acrylic plus ~5mm of engagement |
| **M3 × 10** | 4 | Camera bracket legs → bottom plate |
| **M3 × 10** | 4 | ToF brackets → bottom plate |
| **M2.5 × 8** | 4 | ToF modules → their brackets (Ø3.0 holes, **19.7mm pitch**) |
| **M2.5 nut** | 4 | With the above |

✅ **A1 thread settled 2026-09-05: M2.5.** The sensor's own internal standoff
is Ø5 outside with an M2.5 thread inside, which answers it directly. The
earlier ambiguity — a Ø3.7 through-hole reading as loose M3 against a 4.70
across-flats nut reading as M2.5 — is closed. **Do not buy M3 for this joint.**

### M4 × 8 instead of M4 × 10 — **yes, accepted**

M4 × 10 was out of stock locally (2026-08-29). **M4 × 8 works for all 20**, on
one condition.

All 20 do the same job: through a **4mm acrylic plate** into the end of an M4
standoff. The plate takes the same 4mm either way, so only engagement changes:

| Screw | Through the plate | **Into the standoff** | vs Ø4 |
|---|---|---|---|
| M4 × 10 | 4mm | 6mm | 1.5 × D |
| **M4 × 8** | 4mm | **4mm** | **1.0 × D** |

**1 × diameter is the accepted minimum** for a steel screw into a brass or steel
standoff, and this joint is nowhere near loaded — a 4.5kg robot shared across 20
screws, mostly in shear rather than pull-out. Pull-out strength at 4mm
engagement stays far above anything the plate stack applies.

⚠️ **Use no washers with the M4 × 8.** A 1mm washer takes engagement to 3mm —
0.75 × D — which *is* below the sensible floor. With the M4 × 10 a washer was
harmless; with the 8 it is not.

⚠️ **This substitution does not reach the 16 bracket screws at all** — those are
**M3**, they pass through the bracket *and* the plate and take a nut, and they
come in the bracket's own bag. Nothing to buy or substitute there.

Shorter is also strictly safer against **bottoming out** in a blind standoff
bore, so the 8 removes a failure mode rather than adding one.

### Supplied with their own parts, do not buy separately

| Joint | Fastener |
|---|---|
| Motor → mounting bracket | comes with the bracket |
| Wheel → motor shaft | **nothing to buy** — the coupler already exists. ⚠️ It is a **bolted flange hub, not welded**: an Ø57.5 × 2.5mm SS disc held to the wheel by **3 × M5 × 64.5**, carrying an Ø12.2 × 16mm tube bored Ø6. It bottoms on the motor's Ø12 boss end face and stands **18.5mm proud of the wheel** — which is what set the 231mm track. **TBD: how it clamps to the shaft** — grub screw, D-flat or press fit, not yet confirmed |


### The motor bracket, measured — 2026-09-06

The bracket was bought and measured, and the vendor's own STEP files were read
alongside it. Three sources disagreed on the plate thickness — the drawing says
**1.50**, the STEP says **2.00**, the part is **3.00** — so every number below
came off the part, not the model.

| | Measured | The CAD had assumed |
|---|---|---|
| Flange hole pattern | **30 × 24** | 30 × 24 ✅ |
| Flange hole diameter | **Ø3.5**, an M3 clearance | Ø4.5, M4 🔴 |
| Flange face → axle centre | **20.5** | 18.5 |
| Bracket plate's outer face → the Ø12 boss end | **3.0** | 3.0 ✅ |
| Near flange hole → that outer face | **7.0** | 9.0 |
| Flange face → the bracket's lowest edge | **~47.5** | 47.0 |

**The pattern matching is what mattered.** A8 was the one worksheet row that
could scrap the bottom plate, and the 30 × 24 spacing is exactly the
reference's. Only the hole *size* was wrong.

**The axle at 20.5 rather than 18.5 lifted the whole robot 2mm** — the plate's
underside is now Z 70.50 and every deck above it followed. Ground clearance
improved to **23.00mm**.

⚠️ The motor's output shaft is **offset 7.0mm** from the centre of its 6 × M3
bolt circle, and the bracket's oval slot is 14mm long precisely so the motor
can be turned over. The two positions put the axle **20.5mm** or **34.5mm**
below the flange. **20.5 is the one used** — it keeps the robot 14mm lower;
34.5 would buy ground clearance of 37mm if that is ever wanted.

### Why the bracket holes moved 4mm outboard

The coupler's three M5 screw heads stand **7mm proud** on the motor side, on a
**Ø47.3** bolt circle (measured: 49mm across two adjacent heads, less an 8mm
head). That puts their outer radius at **28.3mm** — larger than the 20.5mm
from the axle up to the plate's underside, so they sweep a circle that must
clear the plate.

At the original hole positions the heads reached **Y 77.0** against a pocket
edge at **Y 78** — a 1mm bite, 34.4mm³ per corner. Three fixes were on the
table: shorten the screws, cut a stepped pocket, or pull the pocket in to 75
and accept 3.75mm of acrylic beside the (−100, ±69) standoff hole.

**Moving the brackets 4mm outboard beat all three.** The screw heads move with
them, so they now start at **Y 81.0** and clear the unchanged 78 pocket by
**3.00mm**, verified against the solids. Nothing had to be bought, the pocket
was not touched, and the standoff keeps its 6.75mm. The track came back to
**231.00mm**.

---

## Hole schedule for the DXF

### Bottom plate — 280 × 260 × 4

| Feature | Qty | Size | Position |
|---|---|---|---|
| Wheel pockets | 4 | **112 × 52** | X 28…140 and −140…−28, **Y 78…130** (both signs) — ⚠️ **moved out 2026-09-05.** Was Y 74…130. With the real coupler the wheel starts at Y 90.5 and the innermost part needing clearance is the **screw heads at Y 81.0**, so the pocket no longer has to reach 74 — and moving it takes the acrylic beside the (−100, ±69) standoff hole from **2.75mm to 6.75mm** |
| Motor bracket holes | 16 | **Ø3.5** | **(±65, ±38), (±65, ±62), (±95, ±38), (±95, ±62)** — ⚠️ **both changed 2026-09-06.** Ø4.5 → Ø3.5 because the bracket's own holes are Ø3.5, an **M3** clearance, not M4. And the pattern moved **4mm outboard** so the coupler's screw heads clear the wheel pocket; see the note under the screw table |
| Motor cable holes | 4 | **Ø10** | (±80, ±8) — grommet fitted |
| Centre cable slot | 1 | 15 × 45 | centred |
| 75mm standoff holes | 4 | Ø4.5 | **(−100, ±69)**, (0, ±110) |
| 45mm standoff holes | **2** | Ø4.5 | **(103, ±55)** only — ⚠️ **was 6.** The (−133, ±58) and (−50, ±58) pairs are deleted; the PC plate's rear support stacks on the controller's holes instead |
| Controller standoffs | 4 | Ø3.5 | **(−130, ±55), (−50, ±55)** — moved 2026-09-03 with the board outline. ⚠️ These four now carry **the PC plate as well as the board** |
| ~~Booster standoffs~~ | — | — | ⚠️ **Gone 2026-09-06** — the boost moved to the PC plate's underside |
| Camera bracket legs | 4 | Ø3.5 | **TBD** — bracket not designed |
| ToF brackets | 4 | Ø3.5 | **TBD** — bracket not designed |

### PC plate — 248 × 126 × 4 (X −140…108, **Y ±63**)

| Feature | Qty | Size | Position |
|---|---|---|---|
| Standoff holes | **2** | Ø4.5 | **(103, ±55)** only |
| **Rear standoff holes** | **4** | **Ø3.5** | **(−130, ±55), (−50, ±55)** — ⚠️ **new 2026-09-06.** The rear of this plate lands on the 28.4mm standoffs that stack on the controller's own mounting holes |
| **RPLIDAR A1 mount** | 4 | **Ø3.0** | **(11.67, ±20) and (81.67, ±27.5)** — front pair measured at **55mm**, not 56, on 2026-09-05. Ø3.0 not Ø3.5: the joint is **M2.5**, and the hole locates the 10mm standoff |
| **19V boost mount** | 4 | **Ø3.0**, ⚠️ **countersunk on the top face** | **(−119, ±13) and (−61, ±13)** — the module's own **58 × 26** pattern, added 2026-09-06. It hangs flush under this plate |
| Mini PC mount | 2? | ? | **TBD** — see worksheet **A15**. Its metal base has two small holes at the front; if they are threaded the mini PC bolts straight down through this plate and needs no bracket |

The A1's pattern is **70mm in X** and **asymmetric in Y** (±20 rear, **±27.5**
front) — measured off the sensor 2026-09-05: rear pair 40mm apart, front pair
**55mm**, pairs 70mm apart. It is the sensor's own pattern; take those four
numbers literally.

### Top plate — 252 × 260 × 4 (X −140…112, Y ±130)

| Feature | Qty | Size | Position |
|---|---|---|---|
| Merged cutout | 1 | rear-open notch Y ±60 to X −3, then Y ±37.1 to X 94 | for the mini PC and the recessed A1 |
| Standoff holes | 4 | Ø4.5 | **(−100, ±69)**, (0, ±110) |
| Standoff holes | 2 | Ø4.5 | (103, ±55) |

---

## Shopping list

Consolidated from the tables above. Quantities include no spares — **buy 20–30%
over on the small fasteners**, they are cheap and losing one stops the build.

### Drivetrain — buy

| Item | Qty | Note |
|---|---|---|
| ~~Motors~~ | — | **Do not buy.** The owned JGB37-520 1:30 motors pass on mecanum: turning in place needs 1.26 kg·cm against 3.3 rated, 38%. They failed only on rubber skid-steer wheels. |
| ~~Wheels~~ | — | **Do not buy.** Using v1's 100mm steel mecanum — **width 50.0 measured 2026-09-05** (was 48.51 off the mesh), 400g each. OD still open, see row A2. |
| ~~Coupling~~ | — | **Do not buy — already made.** ⚠️ Not welded, as this row used to say: a locally fabricated **flange hub bolted to the wheel** with 3 × M5 × 64.5. Ø57.5 × 2.5mm disc + Ø12.2 × 16mm tube, Ø6 bore. The drivetrain needs nothing bought at all. |
| **Motor mounting bracket, 37mm** | **4** | **Must buy — v1's are welded into the old stainless body and cannot be recovered.** Standard 37mm gearmotor brackets, same part lgdxrobot2 uses. Verify the hole pattern against row A8 after buying. |

### Structure and fasteners — buy

| Item | Qty | Note |
|---|---|---|
| Acrylic sheet, **4mm** | ~0.35 m² | Three plates total 122,580 mm²; allow for kerf and offcuts |
| M4 F–F standoff, 75mm | 4 | |
| ~~M4 F–F standoff, 45mm~~ | — | **Do not buy** — deleted 2026-09-06, both pairs sat inside the 120 × 90 board |
| **M3 F–F standoff, 28mm** | **4** | 🔴 **Must buy.** Controller PCB → PC plate, stacking on the board's own holes. 28.4 is what the geometry wants; 28mm plus the stack's tolerance, or 25mm + a 3.4mm spacer |
| M4 **M–F** standoff, 45mm | 2 | F–F acceptable, see note |
| M4 F–F standoff, 26mm | 2 | 25mm is fine if 26 is not stocked — see tolerance note |
| M3 F–F standoff, 15mm | 4 | |
| M3 F–F standoff, 10mm | 4 | |
| M4 × 10 screw | 20 | **M4 × 8 is an accepted substitute** — see the screw table |
| ~~M4 × 12 screw~~ | — | **Do not buy.** The bracket takes **M3**, and Yahboom supplies the screws and nuts with it |
| ~~M4 nut~~ | — | as above |
| M3 × 10 screw | 16 | 8 standoff + 4 camera bracket + 4 ToF bracket |
| M3 × 8 screw | 8 | |
| M3 × 35 screw | 4 | for the A1 — confirm M2.5 vs M3 first |
| M3 nut | 4 | |
| M2.5 × 8 screw + nut | 4 + 4 | ToF modules |
| Cable grommet, Ø10 panel hole | 4 | ~Ø6–7 bore |
| **M2.5 F–F standoff, 40mm, Ø5 OD** | **4** | 🔴 **Must buy — 2026-09-05.** Replaces the RPLIDAR A1's own 30mm standoffs and raises its scan window 10mm, out of the mini PC's roof. Same Ø5 OD / M2.5 thread as the part it replaces |
| M2.5 × 6 screw | 4 | A1 → the top of the 40mm standoffs. Already owned — 4 are fitted |
| M2.5 × 10 screw | 4 | PC plate → the same standoffs, from below |

### Tools

| Item | Note |
|---|---|
| **Digital caliper, 0–150mm, 0.01mm** | Buy this **first**. Every row of the measurement worksheet needs it, and it costs less than one wrong laser cut. |

### Already owned, do not re-buy

RPLIDAR A1 · RealSense D435 · Beelink SER5 Pro · 4× 32140 LiFePO₄ cells ·
**4× JGB37-520 1:30 motors** · **4× 100mm steel mecanum wheels with their
bolted flange couplers already fitted**.

The whole drivetrain is on hand. **Only the brackets are gone** — welded into
v1's stainless body.

### Tolerance note on the 26mm standoff

If only 25mm is available, the top plate drops 1mm — scan plane 170.5 instead
of 171.5, and the mini PC's clearance under the top plate goes from 10mm to
9mm. Both fine. **Do not** substitute 30mm: that lifts the top plate 4mm and
the A1's screw counterbores stop being reachable through the recess.

---

## Measurement worksheet

The laser cut is the irreversible step. Everything below is currently a number
from a model, a mesh or a datasheet — not from the part in hand. Fill the
**Measured** column with the caliper, then we compare and fix the CAD before
anything is cut.

Ordered so the ones that **change the sheet** come first.

### Where this stands — 2026-09-05

**10 of 15 rows closed**, and four of them changed the design rather than
confirming it: the track (200 → 231), the wheel (Ø101.66 → Ø100), the LiDAR's
scan plane (a 10mm window, not a plane) and the mini PC's rubber feet. The CAD
and every doc are rebuilt to match; nothing below is stale.

| Still open | Blocked on | Cost of getting it wrong |
|---|---|---|
| 🔴 **A8** motor bracket hole pattern | the brackets are not bought yet | **Scraps the bottom plate.** The one row that does |
| **A4** acrylic thickness | the sheet is not bought yet | Every standoff-to-plate screw length |
| **A15** mini PC base holes — threaded? | needs a screw tried in them | Decides whether the PC plate needs a retention bracket at all |
| **A10** D435 body + tripod thread | — | The camera bracket, still undesigned |
| **A11** VL53L5CX module + hole pitch | — | The two ToF brackets, still undesigned |
| **A9** battery cell Ø and length | — | Pack run and the standoffs beside it |

**Buy before the sheet is cut: the four 37mm motor brackets** (A8), and the
four M2.5 × 40mm Ø5 standoffs the LiDAR now needs.

### A. Changes the laser cut — measure these first

| # | Measure | How | CAD assumes | Measured | If it differs |
|---|---|---|---|---|---|
| A1 | ~~Boss shoulder → wheel inner face (G)~~ | — | ~~3.74mm~~ | ✅ **18.5mm**, 2026-09-05 | **Closed.** The coupler is a bolted flange hub, so G is simply its protrusion: 2.5mm flange + 16mm tube. `track = 2 × (72.0 + G + width/2)` = **231.0mm**. Pocket moved 74 → 78 |
| A2 | ~~Mecanum wheel outer diameter~~ | Caliper across the wheel lying flat, largest of several readings | ~~101.66 / 101.88~~ | ✅ **100.0mm**, 2026-09-05 | **Closed.** Rolling radius **50.0**, so every Z in the build dropped 0.94mm. The legacy mesh (101.655 × 48.507) is a generic model, not this wheel — it is wrong on width too, by 1.5mm the other way |
| A3 | ~~Mecanum wheel width~~ | Face to face, excluding the coupler | ~~48.51mm~~ | ✅ **50.0mm**, 2026-09-05 | **Closed.** Feeds the track directly; 231.0mm assumes this |
| A4 | ~~Acrylic sheet actual thickness~~ | Caliper at three places on the bought sheet | **4.00mm** | ✅ **3.7 – 4.0mm**, 2026-09-06 — taken as **4.0 nominal** | **Closed.** The sheet varies, and it varies the safe way: at 3.7mm an **M4 × 8 gets 4.3mm of engagement instead of 4.0**. The thin end costs stiffness though — `t³` means 3.7mm is **21% less stiff** than 4.0 |
| A5 | ~~RPLIDAR A1 mount hole pattern~~ | Centre to centre, both pairs | ~~70 / 40 / 56~~ | ✅ **70 / 40 / 55**, 2026-09-05 | **Closed.** Front pair is 55, not 56 — PC plate holes go to **±27.5** |
| A6 | ~~A1 overall L × W × H~~ | | **96.17 × 70.00 × 54.60** | ✅ **confirmed**, 2026-09-05 | **Closed.** Recess stays 102 × 76 |
| A7 | ~~Mini PC L × W × H~~ | | **125 × 110 × 40** | ✅ **confirmed, plus 2.5mm rubber feet**, 2026-09-05 | **Closed.** The feet matter: the roof sits at **42.5mm** above the plate, not 40, and that 2.5mm is what put it inside the A1's scan window |
| A15 | **Mini PC retention — are the two holes in its base threaded?** | Two small holes at the front of the metal bottom plate. Try an M3 and an M2.5 in them, and check whether they bottom out on a thread | unknown — the bracket is undesigned | | The last undesigned hole group in the **PC plate**. If they take screws, the mini PC bolts down through the plate and no bracket is needed at all |
| A8 | ~~Motor bracket hole pattern~~ | Measured off the bought Yahboom bracket, and cross-checked against the vendor's own STEP | ~~(±65/±95, ±34/±58), Ø4.5~~ | ✅ **pattern 30 × 24 confirmed, but Ø3.5 not Ø4.5**, 2026-09-06 | **Closed — the row that could have scrapped the plate.** The 30 × 24 spacing matches the reference exactly, so only the hole *size* was wrong. Three more numbers came off the same part and moved the whole robot; see *The motor bracket, measured* below |
| A9 | ~~Battery cell Ø and length~~ | One cell, then the four together | ~~Ø32 × 140~~ | ✅ **Ø33 × 140**, 2026-09-06 — four across measure **132.5** (132 + ½ for the joining tab) | **Closed.** The pack is **140 × 132.5 × 33**, and it moved **5mm forward** so its rear face stops touching the controller PCB. BMS also measured: **87 × 35 × 8**, not the 50 × 60 × 10 assumed |
| A10 | **D435 body L × W × H** | | **25.05 × 90 × 25** (lgdxrobot2's model) | | Camera bracket, still to design |
| A11 | **VL53L5CX module + hole pitch** | | **25.0 × 10.6, holes 19.7mm apart** | | ToF brackets, still to design |
| A12 | ~~A1 underside~~ | Stood on a flat surface | ~~0.17 or 3.10mm~~ | ✅ **sits flat**, 2026-09-05 — its 30mm standoff is **internal**, so the A1 does not stand on legs | **Closed, and then made moot.** The A1 now sits on 10mm standoffs of its own, so nothing below its base can reach the plate. **No relief pockets needed** |
| A13 | ~~A1 scan plane height above its mount face~~ | Measured off the part | ~~50.0mm, from the vendor drawing~~ | ✅ **a 10mm window, 40…50mm** — the lens fills the whole window, so **40mm is the number to design against** | **Closed, and it changed the design.** The old single-plane-at-50 assumption hid the fact that the beam's lower edge and the mini PC's roof were level. Fixed by raising the A1 10mm |
| A14 | ~~A1 spin axis, distance to each end of the base~~ | Flat tail behind the round body | **26.17** | ✅ **~26mm**, 2026-09-05 | **Closed.** Round body **forward**, belt/motor pod **rearward** — confirmed against the part, and that is how the CAD already has it. Scan origin X +53.67, Y 0 |

### B. Changes a firmware constant only — safe to measure later

| # | Measure | CAD assumes | Measured |
|---|---|---|---|
| B1 | Motor free shaft length | 15.0mm | |
| B2 | Coupling length | ~20mm | |
| B3 | Wheelbase, axle to axle | 160.0mm | |
| B4 | ~~A1 mount thread~~ | ambiguous | ✅ **M2.5**, 2026-09-05 — its mounting standoff is Ø5 outside with an **M2.5** thread inside |
| B5 | Motor gear ratio stamped on the gearbox | 1:30 | |

### C. Weigh these if a scale is available

The mass budget drives the CG and the torque numbers. Everything marked
*Estimated* in `components.md` is a guess.

| Item | Assumed | Weighed |
|---|---|---|
| Mecanum wheel (one) | 400g | |
| Motor (one) | 150g | |
| Mini PC | 455g | |
| Battery cell (one) | 300g | |
| RPLIDAR A1 | 190g | |
| RealSense D435 | 175g | |

**Buy the caliper first** — 0–150mm, 0.01mm. Every row above needs it, and it
costs less than one wrong laser cut.


## Still to design before the DXF is final

| Item | Blocking |
|---|---|
| Camera tilt bracket | 4 holes in the bottom plate; default 15° down, must be adjustable |
| ToF brackets (front and rear) | 4 holes in the bottom plate |
| Mini PC retention | holes in the PC plate — blocked on worksheet **A15**, whether the two holes in its metal base are threaded |
| LiDAR mount | **solved 2026-09-05** — four **M2.5 × 40mm Ø5 standoffs** onto the PC plate at (11.67, ±20) and (81.67, ±27.5). They replace the A1's own 30mm standoffs, so the sensor rides 10mm higher and its scan window clears the mini PC by 9.98mm |
| Battery retention / strap | possibly holes in the bottom plate |
