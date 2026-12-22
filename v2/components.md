# OrbiBot v2 — System Components

System-level bill of materials. One line per subsystem — `Known` (decided,
buildable) or `TBD` (open, with what's blocking it). Detail for chassis parts
lives in [chassis/components.md](chassis/components.md), circuit parts in
[circuit/components.md](circuit/components.md).

See .claude/rules/docs-sync.md — flip a line's
status the moment it changes, don't let it go stale.

---

## Compute

| Item | Status | Notes |
|---|---|---|
| Beelink SER5 Pro (mini PC, x86 Ryzen 5 5560U) | **Known** | Replaces the Raspberry Pi 5 from v1 — the Pi's CPU was the bottleneck (Nav2 + SLAM + dashboard together pegged it). Power input is **19V DC, ~65W (3.42A)** via barrel jack (confirmed: OEM adapter Huntkey HKA06519034-6K) — this is *above* v1's 4S LiFePO4 pack voltage range (10.0–14.6V), so it needs a boost or buck-boost stage, not a simple tap. See Battery below. |
| Physical dimensions of the SER5 Pro unit | **Known — re-measured 2026-09-05** | **125 × 110 × 40mm, plus 2.5mm rubber feet on its left and right edges — so it stacks 42.5mm.** ⚠️ Those 2.5mm are what put its roof inside the RPLIDAR's scan window and forced the LiDAR up 10mm. Mounted with the 125mm side front-to-back and the **power-button face pointing rearward**, so the ports are reachable from the back of the robot. CAD stand-in at `chassis/parts/mini-pc-ser5pro.FCStd` — a Beelink **N100 (Alder Lake)** model scaled to these dimensions. **Outer envelope is exact; port positions are not the SER5 Pro's.** Fine for clearance/layout, not for cutting a bezel — measure the unit for that. |
| Mini PC height vs chassis decks | **Constraint** | At 40mm the SER5 Pro fits neither lgdxrobot2 reference deck gap (35mm and 31mm), so the deck heights are OrbiBot's own. Its 40mm roof is also what pins the LiDAR's scan-plane height — see `chassis/components.md`. |

## Control board

| Item | Status | Notes |
|---|---|---|
| Custom PCB, based on `assets/lgdxrobot2-design/Board/` — **120 × 90mm, 4 layers** | **Known base** | Outline decided 2026-09-03, see [circuit/board-outline.md](circuit/board-outline.md). STM32F411 MCU, ICM20948 IMU and four motor sockets come from the reference design — though **both the MCU and the IMU have since been replaced** (F446, and BMI088 after TDK put the ICM20948 end-of-life); the reference's 2× TB6612FNG is **replaced by DRV8874 ×4** (see below). Architecture, pin budget and BOM by block: [circuit/board-design.md](circuit/board-design.md). |
| Motor driver | **Known — DRV8874 ×4, decided 2026-08-29** | The reference TB6612FNG has an absolute-maximum motor supply of **15.0V** against this pack's **14.6V** — 2.7% margin against a damage limit is not a design. DRV8874 is 37V / 6A peak, and its **PH/EN mode** costs only four timer channels for four motors where an IN1/IN2 part costs eight — the deciding factor on an STM32F411, which has exactly five encoder-capable timers. Adds per-motor analog current sense (`IPROPI`). See [circuit/board-design.md](circuit/board-design.md). |
| Battery pack build | **Spec written 2026-08-29** | A vendor brief is ready at [circuit/battery-pack-spec.md](circuit/battery-pack-spec.md): raw 4S output at 12A continuous / 20A peak, plus a regulated 19V 3.5A boost, charging, indicator and protections. |
| Control-board MCU | **Known — STM32F446RET6, 2026-08-29** | LQFP-64, LCSC `C69336`, **$5.22**, in stock. Replaces the reference design’s STM32F411 "BlackPill": the module is 15 pins short of this board’s device list, and the F411 has only five encoder-capable timers where four encoders need four. The F446 adds **TIM8**, so all four motor PWMs sit on one timer. See [circuit/pin-map.md](circuit/pin-map.md). |
| Final circuit BOM | **Near-complete — 2026-08-31** | All three blockers named here before are closed: the **MCU package** (LQFP-64 bare chip, 2026-08-29), the **5 V buck part** (`LM61460AANRJRR`, 2026-08-30) and the **current-sense values** (Kelvin shunt, 15 k/3.9 k divider, 2026-08-30; the shunt was re-valued to **1 mΩ** on 2026-09-02 for availability). The schematic carries **176 components, 0 ERC errors**, and 175 of 176 footprints are assigned. **Three parts are still open**: `J12`, the pack connector — XT60 or screw terminal, which must match the pack the vendor builds — plus `J1` (USB-C) and `BZ1` (buzzer). `Q3` and `Q4` are **no longer open**: the `HB04N060S` (4.1 mΩ) and `AP40P04K` (10 mΩ), chosen on 2026-09-03 after the `NCEP1520K` the audit first picked failed its `Rds(on)` check — 65 mΩ in the ground return is 9.4 W and 780 mV of ground offset at a 12 A stall. Full BOM by block in [circuit/board-design.md](circuit/board-design.md). |
| Yahboom ROSMaster V3.0 (v1's board) | Dead | Kept only as a maybe-fixable fallback; not the primary path. Diagnosis is a non-blocking side task. |

## Chassis

| Item | Status | Notes |
|---|---|---|
| Base design: `assets/lgdxrobot2-design/Chassis/` | **Known base** | Reference is 240×240mm plates, laser-cut, FreeCAD source. |
| Plate footprint | **Known — 280 × 260mm** | Grown from the reference 240×240, keeping its four rectangular corner wheel pockets. 280 long ⇐ battery + controller side by side on the bottom deck; 260 wide ⇐ track 200 + wheel. See [chassis/components.md](chassis/components.md). |
| Wheel mounts | **Known — reused unchanged, 2026-08-29** | The drivetrain reverted to mecanum, so the reference chassis's own wheel mounts are **kept rather than customized** — the customization this row used to describe (85mm rubber on a 30mm hex coupling) is superseded. Wheels sit in the corner pockets **inside** the chassis outline as in the reference; motor/bracket geometry reused unchanged. Layout collision-verified in `chassis/chassis-layout-v10.FCStd`. |
| Compute mount (Beelink SER5 Pro) | **TBD** | Position decided (middle plate, alongside the PCB — verified to fit). The actual mounting method/bracket is not designed yet. |
| Battery case sizing | **Known envelope** | 4× 32140 in a 1×4 row = **140 × 136 × 32mm** including holders, lying on the bottom plate with 22.5mm clear each side. A retaining case/strap is not designed yet. |

## Drivetrain

| Item | Status | Notes |
|---|---|---|
| Layout: **4WD mecanum** | **Known — reversed 2026-08-29** | Skid-steer was locked, then failed the torque calculation on the owned 1:30 motors (132% of rated to turn in place). Mecanum needs 38% of rated at a *heavier* 5.57kg, because rollers roll where tyres scrub. Reuses all 4 motor mounts from the lgdxrobot2 chassis unchanged. Can be driven as pure differential if the omnidirectional motion is not wanted — that keeps Nav2 identical and still gets the full torque benefit. See `chassis/components.md`. |
| Motors: JGB37-520 DC geared, encoder, 30:1 (v1's motors) | **Known — reused unchanged** | Worked fine in v1 (0.1% cross-motor speed variation, measured). lgdxrobot2 uses the same motor, so its reference geometry *is* our motor — reused as-is in `chassis/Chassis_v4_layout.FCStd`, no redesign needed. **Gear ratio 1:30 — resolved 2026-08-29 by changing the wheels, not the motors.** 1:30 fails on rubber skid-steer wheels (4.35 kg·cm needed against 3.3 rated) but passes comfortably on mecanum (1.26 kg·cm, 38% of rated) because rollers roll instead of scrubbing. MD520Z56 (1:56, 6.5 kg·cm) remains the upgrade if rubber wheels are ever wanted. See `chassis/components.md` → *Torque calculation*. |
| ~~Wheels: 85mm rubber~~ | **Superseded 2026-08-29** | 12mm-hex hub bore, mounted via a **30mm** hex coupling on the motor's 6mm D-shaft. Rolling radius **44.32mm** (88.64mm tread OD, measured from the vendor STEP file). Coupling length sets the track — see `chassis/components.md`. |
| Wheels: **100mm steel mecanum, carried over from v1** | **Known — re-measured 2026-09-05** | **Ø100.0 × 50.0mm, rolling radius 50.0** — all measured 2026-09-05 with the part in hand. The legacy mesh's Ø101.655 × 48.507 disagrees on both axes and is a generic model, not this wheel. 400g each, 45° rollers in two mirrored chiralities, 15kg rated per wheel. **Nothing to buy.** ⚠️ The coupler is a **bolted flange hub, not welded** as this row used to say, and it stands 18.5mm proud of the wheel — that is what makes the track **231mm**, not 200. See `chassis/components.md` → *Coupling — measured 2026-09-05*. |
| Motor mounting bracket, 37mm ×4 | **Known — bought and measured 2026-09-06** | Yahboom's 37mm bracket, **3mm** plate. The 30 × 24 hole pattern matches lgdxrobot2's reference, which is what saved the bottom plate; the holes are **Ø3.5 (M3)**, not Ø4.5, and the 16 plate holes sit at **(±65/±95, ±38/±62)** — 4mm further out than the reference, so the coupler's screw heads clear the wheel pocket. It seats the axle **20.5mm** below the plate, 2mm lower than assumed, which lifted the whole robot. **Screws and nuts come in the bag.** See `chassis/assembly.md` → *The motor bracket, measured*. |
| Motor cable length | **TBD — verify before ordering** | The layout needs **169mm worst case** from motor connector to PCB, plus slack. Confirm what the motors actually ship with. |

## Sensors

| Item | Status | Notes |
|---|---|---|
| RPLIDAR **A1M8** (v1's LiDAR) | **Known — reused, measured against the part 2026-09-05** | Model confirmed **A1M8** from the label. **96.17 × 70.00 × 54.60mm** overall, of which the bottom **30mm is four Ø5 standoff legs** with the PCB and belt-drive motor hanging in that space; the body above them is ~24.60mm. Its opening is a **10mm window 40…50mm above the leg bottoms**, not a plane, so the beam is designed against **40mm**. Mounting thread **M2.5**; front hole pair **55mm**, rear **40mm**, pairs **70mm** apart. 🔴 **Its legs are replaced by 40mm ones** to lift the window clear of the mini PC's roof — see [chassis/assembly.md](chassis/assembly.md). (read off `chassis/parts/lidar-rplidar-a1.FCStd`, the real solid model supplied by the user; the vendor drawing's 96.8 × 70.3 × 55 and the legacy STL were both wrong — the top-plate recess is 102 × 76), 170g, mounting holes 40 × 56mm, **scan plane 50mm above its own base**, and — measured from the mesh — **its spin axis is 13.09mm off the centre of its own footprint**, so the mount orientation is a real choice (**belt/motor pod rearward, adopted** — costs 23.7mm of front blind zone versus the other way round, and is chosen for cable routing: the cable leaves the pod end and must not sit in the scan plane). Scan origin in chassis coordinates: **X +53.67, Y 0.00, Z 165.8** (user-measured from the vendor drawing). That last number is what collapsed the chassis from three decks to two — see `chassis/components.md`. Note: lgdxrobot2's `Lidar.FCStd` (55.6mm square) is a *different* sensor and is not a valid stand-in. |
| Intel RealSense D435 (v1's depth camera) | **Known — reused, mount TBD** | v1 had it on a USB 2.0 port by mistake (480Mbps link, starved the depth+RGB stream) — must land on a USB 3 port from day one. Mounted on a raised front bracket (optical centre **125mm**, lens 3mm inside the plate edge) to cover the LiDAR's blind zone; needs an **adjustable tilt** bracket, because a level camera only sees a standing person's face from 3.5m — see `chassis/components.md`. |
| D435 depth stream resolution | **Known — 848 × 480** | Not a free choice: **Min-Z scales linearly with depth X-resolution** (254mm at 1280×720, 168mm at 848×480, 127mm at 640×480; spec floor 105mm). 848×480 is also Intel's stated optimal resolution for the D435. At the 84mm mount height this makes the floor measurable from 152mm ahead of the lens — FOV-limited, not Min-Z-limited. The widely-quoted "0.28m Min-Z" is the max-resolution figure and does **not** apply at this setting. |
| Near-field sensing | **Known — 2026-08-28** | Neither existing sensor covers the first 150mm, and **nothing at all covers the rear** — found by benchmarking against Husarion ROSbot 3, whose four ToF sensors are 2 front + **2 rear**, because Nav2's default recovery is *back up and spin*. Adopted: **2× VL53L5CX (8×8 zones, 63° cone) — one front centre, one rear centre — on the STM32 over I2C**, giving a stop path independent of Linux/USB/Nav2. Their lower zone rows watch the floor, so **separate cliff sensors were dropped**. Confirmed in local stock: BDT 2,250 each at RoboticsBD Uttara. Bumper switches: **dropped 2026-08-29** — the LQFP-64 count left no free pins, and a pin exists here only because a named device needs it. Board defines **2 generic sensor ports, both populated** (cut 6 → 4 → 2 on 2026-08-29) — the port interface is still part-agnostic across the ST FlightSense range, but no pins are reserved for sensors that do not exist. Adds **1 new IC**. See [circuit/components.md](circuit/components.md) and `chassis/components.md`. |

## Battery / power

| Item | Status | Notes |
|---|---|---|
| Chemistry/pack | **Known — 4S LiFePO₄, kept 2026-08-29; pack measured 2026-09-06** | 12.8V nominal, 10.0–14.6V, 15.5Ah, **198 Wh**. Cells are **Ø33 × 140**, so the pack is **140 × 132.5 × 33mm** — the earlier 140 × 128 × 32 assumed Ø32. **BMS 87 × 35 × 8.** ⚠️ **The owned pack gives ~30 min and must be tested before any cell is bought (2026-08-31).** It was charged from a bench supply set to **13.0–13.5V**, not 14.6V, so each cell only reached 3.25–3.375V against a 3.65V full charge — at 13.0V that is **about 20% of capacity, which is exactly the 30 minutes observed**. Undercharging does no permanent harm, so **the cells are probably fine**; the fix is the charge voltage, plus an active balancer, because the BMS's own balancer never reached its ~3.4V trigger. See [circuit/battery-plan.md](circuit/battery-plan.md). Gives **≈3.8 h** at the 52W typical draw. Going to 6S to reach 19V was rejected: six 32140 cells are **1800g** against 1200 and do not fit the 140 × 128mm bottom-deck footprint, and 6S ranges 15.0–21.9V which *straddles* 19V, so it would need buck-boost anyway. |
| Regulation for mini PC (19V/65W) | **Known — plain boost, off-board** | Confirmed 19V / 3.42A, 5.5 × 2.5mm barrel jack. The pack is always below 19V so a **plain boost** suffices, no buck-boost. **Size for ≥8A input and ≥100W** — worst case is at the 10.0V cutoff, where it pulls 7.2A. ⚠️ **Its input range must reach 8.7V, not 10.0V**: the pack’s own 47 mΩ means a 27A transient drags a nearly-empty pack down to 8.73V, and a converter that drops out there reboots the mini PC. Buy one marked **Vin 8–15V**, not “12V input”. Lives as a separate module, not on the custom PCB. See [circuit/components.md](circuit/components.md) → *Power architecture*. |
| 5V rail / alternate compute | **Known — 2026-08-29** | The control board carries a **5 A synchronous buck** and a dedicated **5 V output connector**, so a **Raspberry Pi 5 (5 V, 5 A, 25 W)** can replace the mini PC without a different board. In the mini-PC configuration the 19 V boost is fitted and this rail carries only logic (~0.5 A); in the Pi configuration the boost is not fitted at all. Not via the Pi GPIO header — its pins are not rated for 5 A. |
| Charger | **Known — nothing to buy, 2026-08-31** | The maintainer's **LTE bench supply (DC 3–24V, 5A)** is a correct CC/CV charger once set to **14.6V with a 5A limit** — ~3.8 h, and disconnect only when the current falls below 0.75A, not when the voltage is reached. 🔴 **4S LiFePO₄ is 14.6V, no exceptions**: 16.8V (Li-ion) destroys the cells permanently, and 13V silently leaves the pack at ~20% *and* never lets the BMS balance — the latter is what actually happened. Verify the supply output with a meter; cheap displays drift. See [circuit/battery-plan.md](circuit/battery-plan.md). |
| Charge port location | **TBD** | **XT60** — a 5.5 × 2.5 DC jack cannot carry the current. Where it mounts is still unsolved: the chassis has no side panels, so without a decision the top plate has to come off to charge. |
| Main switch, inrush, fuse | **Known — specified 2026-08-31** | **Split the pack at its own terminals**, one branch per load, so motor current never returns through the mini PC’s wiring. **30 A main fuse + precharge + main switch**, then **20 A** to the control board and **10 A** to the 19 V boost; star ground at the pack’s `P−`. Precharge is required or the boost’s inrush welds a plain toggle switch. Full wiring diagram in [circuit/battery-plan.md](circuit/battery-plan.md) §৫. |
| 19V boost for the mini PC | **Known — measured 2026-09-06** | 150 W / 6 A step-up module, **65 × 48 × 22mm**, 4 × Ø3.0 holes on a **58 × 26** pattern — not the 35 × 65 × 25 assumed. Ample for the mini PC's 65 W. **Hangs flush under the PC plate** over the control board (6.38mm apart); the bottom deck has no 65 × 48 gap left, and the top plate would put it inside the LiDAR's scan window. Its four screws must be **countersunk** — the mini PC sits 2.5mm above them. |
| Regulation for board and motors | **Known — decided 2026-08-29** | **All on the custom PCB**: a 5V/5A synchronous buck (sized for a Raspberry Pi 5, so the board can run either compute option), then two separate 3.3V LDOs — `+3V3_MCU` and `+3V3_SENS`. ⚠️ **There is no 12V motor rail.** The four DRV8874s take `VM` straight from the pack, which is what the 37V driver was chosen to allow. The only off-board converter is the 19V boost for the mini PC. See [circuit/board-design.md](circuit/board-design.md). |

---

## Mass budget (started 2026-08-28 — for CG and torque verification)

Triggered by the battery-fit work in `chassis/components.md`: doing the
chassis properly means checking total mass, center of gravity, and motor
torque against real numbers instead of guessing. This table is the input to
that — status tags distinguish sourced numbers from estimates.

| Item | Qty | Unit mass | Subtotal | Status |
|---|---|---|---|---|
| Beelink SER5 Pro | 1 | 455g | 455g | **Known** — [sourced](https://basic-tutorials.com/reviews/pc-laptop-review/beelink-ser5-pro-5800h/), 430-455g range across reviews |
| 32140 LiFePO4 cell | 4 | 300g | 1200g | **Known** — matches legacy's IFR-32140 spec |
| JGB37-520 motor | 4 | 150g | 600g | **Known** — matches both legacy spec and the ASLONG JGB37-520-family datasheet |
| RPLidar A1 | 1 | 190g | 190g | **Known base, reuse TBD** — legacy spec value |
| RealSense D435 | 1 | 175g | 175g | **Known base, reuse TBD** — legacy spec value |
| **100mm steel mecanum ×4** | 4 | **400g** | **1600g** | **Known — legacy spec, confirmed against the mesh** ~~(was 85mm rubber, ~100g est.)~~ — scaled by volume from a 65mm wheel's confirmed 34g, then adjusted for the real 38mm width; not a sourced number, confirm once purchased |
| Custom PCB + electronics (MCU, drivers, connectors, wiring) | 1 | ~200g (est.) | ~200g | **Rough placeholder** — no real BOM yet |
| Chassis plates (5mm acrylic) | — | — | **678g** | **Computed from the real CAD areas** (2026-08-28): bottom 280×260 with pockets = 287g, **PC plate 248×130 = 190g** (it carries the LiDAR as well as the mini PC), top 252×260 with the merged notch = 246g. |
| Brackets + fasteners (mounts, screws, coupling nuts) | — | — | ~100g (est.) | **Rough placeholder** |
| Boost/buck-boost converter, BMS, misc | — | — | ~150g (est.) | **Rough placeholder** |

**Computed total from the placed CAD (2026-08-29, v10): 5570 g** on 4mm plates, with the 100mm steel mecanum wheels (400g each, +1.2kg over the rubber) — every item at
its real position, nothing left to add but wiring and fasteners. That sits
inside — but not comfortably inside — Yahboom's guidance of ~4–6kg for four
1:30 JGB37-520s. **The torque calculation is now the item that matters
most**; if it comes back tight, the levers are a higher gear ratio or 4mm
acrylic instead of 5mm.

**Centre of gravity (same computation): X +0.9mm, Y 0.0mm, Z 83.4mm →
49.4% rear / 50.6% front** — dead centre. Static tip-over 49° sideways,
43° fore/aft. (v9 was +3.3mm / 48–52; the 2026-08-29 moves — camera back and
up, boost converter to the rear, top plate shortened — cancelled out almost
exactly.)

### Chassis plate material — Decided: **4mm** acrylic (PMMA)

**Known**, 2026-08-28. Laser-cut acrylic sheet, 4mm or 5mm (thickness TBD,
see below) — not the aluminum/steel legacy left vague. Density 1.18 g/cm³
(vs aluminum's 2.7, steel's 7.85), so it's the lightest of the three
options, not just a cheaper one:

| Thickness | Bottom 280×260 | PC plate 248×130 | Top 252×260 | Three plates |
|---|---|---|---|---|
| 4mm | 230g | 152g | 198g | 580g |
| 5mm | 287g | **190g** | 246g | **723g** |

(Computed 2026-08-28 from the actual CAD areas in `chassis-layout-v10.FCStd`,
not estimated.)

**Thickness: 4mm — decided by the user 2026-08-29**, and it is what the CAD
models. The earlier note here recommended 5mm; that is superseded. 4mm saves
**213g** across the three plates (723 → 510g) and is what will be cut. The weight penalty is small
against the ~4.2kg running total, and acrylic's real weakness
isn't sheet strength in bending — it's **crack propagation from mounting
holes under repeated vibration** (motor vibration, floor bumps), which
5mm resists better than 4mm. Also worth designing in from the start, cheap
to do now and expensive to retrofit: generous edge margin around every
screw hole, and avoid sharp internal corners on any cutout (fillet them) —
acrylic cracks start at stress concentrations, not from bulk overload.
Keep heat-generating parts (buck/boost converter, motor drivers) a few mm
off the acrylic surface rather than flush-mounted — PMMA starts softening
around 85-100°C.

Structure line for the mass budget: **510g** (4mm) (5mm — bottom 280×260,
PC plate 248×130, top 252×260).

## Explicitly out of scope right now

ROS2 packages, firmware source, AI agent/dashboard software — not part of
this BOM. See `CLAUDE.md` for phase status.
