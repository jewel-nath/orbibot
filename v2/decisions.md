> V2's project map and every decision, as they stood when the work stopped on 2026-09-10. Paths and
> tools are named as they were then; [README.md](README.md) says what is here.

# OrbiBot v2

Next-generation autonomous mobile robot for makers/educators/roboticists —
built as a learning vehicle for embedded/firmware design, agentic coding, and
Claude Skill-authoring for robotics, alongside the robot itself.

**Current phase: mechanical + electrical design.** Chassis and circuit board
component decisions are being made now. ROS2, firmware, and the AI/dashboard
stack are **not started** — do not create a `src/` tree or ROS2 packages
until that phase is explicitly opened.

---

## Find things

| Looking for | Read |
|---|---|
| System-level bill of materials | [components.md](components.md) |
| Chassis build components (plates, fasteners, mounts) | [chassis/components.md](chassis/components.md) |
| **What bolts to what, screw sizes and lengths, shopping list** | [chassis/assembly.md](chassis/assembly.md) |
| Circuit board components (MCU, drivers, sensors) | [circuit/components.md](circuit/components.md) |
| **Board architecture, BOM by block, sourcing** | [circuit/board-design.md](circuit/board-design.md) |
| **The KiCad project itself** | `circuit/orbibot-controller.kicad_pro` — root + 4 hierarchical sheets: `power`, `mcu`, `motors`, `sensors`. Project-local libraries under the `orbibot` nickname: `circuit/orbibot.kicad_sym` (3 authored symbols) and `circuit/orbibot.pretty/` (2 authored footprints — the `LM61460`'s, and the DRV8874's, which KiCad ships no correct variant of). Custom DRC rules live in `circuit/orbibot-controller.kicad_dru` — **not** a protected KiCad file, but do not hand-edit it without re-running the controls in [circuit/layout-rules.md](circuit/layout-rules.md), because `kicad-cli` ignores a malformed rule in silence |
| **How far the schematic has got, and what to draw next** | [circuit/board-design.md](circuit/board-design.md) → *Schematic — build state*. **All four sheets are drawn, all 176 footprints assigned — 0 ERC errors.** **PCB layout has started 2026-09-03** — outline, mounting holes and all 176 footprints placed by zone. **Every placement finding is closed 2026-09-05 and DRC is at 0 errors** — 210 silkscreen warnings remain, which are a late-stage tidy. **Rotations done 2026-09-05** — only 3 of 180 were functional: `J1`'s USB-C mouth faced *into* the board, and `J12`/`J14`'s wire axis ran along the edge instead of off it. **Routing is the next job** |
| **Board size, mounting holes, and which edge each cable leaves from** | [circuit/board-outline.md](circuit/board-outline.md) — **decided 2026-09-03: 120 × 90mm.** The chassis interface: outline, the four M3 holes, the job of each edge, and the four chassis items this displaces |
| **Net classes, trace widths, via counts, and the layout rules** | [circuit/layout-rules.md](circuit/layout-rules.md) — **8 classes applied to the project 2026-08-31**, sized from IPC-2221 on **2 oz outer copper**. **DRC is clean as of 2026-09-05: 0 errors**, once `.kicad_dru` stopped net-class clearance being checked against fixed land patterns. ⚠️ **An IPC placement edit strips a footprint's `pad_prop_*` tokens** — rotating `J1` cost its shield legs `pad_prop_mechanical` (geometry survived); only 1 of 33 footprints here carries such tokens, and the GUI's *Update Footprints from Library* is the only repair. **The 2 oz spacing question is closed 2026-09-05: it clears.** JLCPCB's 4-layer 2 oz minimum is **0.15 / 0.15 mm**; our narrowest track is 0.25 mm and our tightest clearance 0.20 mm, but the `U8`/`U9` land patterns sit at **exactly 0.150 mm** — zero margin, so **0.150 mm is now a hard floor for any future part** |
| **Whether a part can actually be bought and assembled** | [circuit/sourcing.md](circuit/sourcing.md) — **JLCPCB PCBA audit, 2026-08-31**: 56 of 58 lines sourced, 32 of them fee-free. Five findings change a footprint, so read it before placing anything |
| **Which footprint each part gets, and what is still open** | [circuit/footprints.md](circuit/footprints.md) — **complete 2026-09-03**: 176 of 176 written into the sheets, every name verified to resolve. `K1` was the last blank; its land is authored from Fujitsu's drawing, and **its four contact holes were cut to slots on 2026-09-05** — `0.6 × 2.5 mm` on pad `13`, `0.7 × 2.5 mm` on pad `14`, verified in **both** the library and the board file — the board needed a second *Update Footprints from Library* to catch up, which is now done |
| **MCU pin assignment — the source of truth for schematic *and* firmware** | [circuit/pin-map.md](circuit/pin-map.md) — validated by [circuit/validate-pinmap.py](circuit/validate-pinmap.py) against ST's official pin database, no CubeMX needed. It also checks **EXTI line uniqueness**, which is what caught the `PA10`/`PC10` collision on 2026-09-02 |
| **What firmware is not allowed to get wrong, and the constants it must use** | [circuit/firmware-safety.md](circuit/firmware-safety.md) — **written 2026-09-03**, before the firmware phase opens. 14 numbered requirements, the boot order and its 512 ms deadline, the four stop paths, and every ADC/INA226 constant derived from the schematic once |
| **Battery pack brief to send a vendor** | [circuit/battery-pack-spec.md](circuit/battery-pack-spec.md) |
| **Which battery, what to buy, and how to wire one pack to both the mini PC and the motors** | [circuit/battery-plan.md](circuit/battery-plan.md) — decision, shopping list, power-split diagram, graceful-shutdown design |
| Vendor CAD for a physical part | `chassis/parts/` (wheel, cell, LiDAR), `circuit/parts/` (ToF module) |
| Why v2 exists, what v1 got wrong | `assets/orbibot-legacy/` — see below |
| The chassis/board this project customizes | `assets/lgdxrobot2-design/` — see below |
| Docs sync rule | .claude/rules/docs-sync.md |
| Why this project exists, in the maintainer's own words | plan.md — **the original brief, 2026-08-27. A historical record: do not update it as decisions change.** It is the only place the later phases (ROS2 rebuild, AI integration, autonomous workflow, AI-powered dashboard) are written down. |

**Source of truth**: the actual CAD/PCB files once they exist. Until then,
these docs are the source of truth — keep them accurate.

---

## Reference repos (`assets/` — never edit, reference only)

Six upstream references, ~173MB total. **Copy/adapt out of them into this
repo's own files; never edit in place.** Three are in active use now; three are
staged for phases that have not opened yet — keep them, they are the reference
material for that work.

| Repo | Size | Status |
|---|---|---|
| **`lgdxrobot2-design/`** | 50M | **In use.** Open-source chassis (FreeCAD) + control board (KiCad) this project customizes. `Chassis/` is designed for mecanum wheels — and after the 2026-08-29 reversal **v2 uses mecanum too**, so its wheel mounts are reused rather than replaced (an earlier plan to fit rubber wheels in a skid-steer layout was dropped on torque grounds). Its `Components/Camera.FCStd` holds a properly modelled D435 body, now used directly in our layout. `Board/` (STM32F411 "BlackPill", TB6612FNG ×2, ICM20948) is the base for the custom PCB — though **the driver is replaced by DRV8874 ×4** and the 3.3V rail is split in two. |
| **`orbibot-legacy/`** | 61M | **In use.** The previous OrbiBot — ROS2 Jazzy on a Raspberry Pi 5, Yahboom ROSMaster (STM32F103), mecanum wheels, hand-fabricated SS chassis. Retired: the Pi 5 could not hold CPU headroom under Nav2+SLAM+dashboard together, the manual chassis was hard to iterate on, mecanum kinematics did not pay for themselves, and the board died. Its `meshes/RPLidar-A1.stl` is the measured A1 geometry (copied to `chassis/parts/`). Its software architecture — multi-LLM agent with a real MCP server, mixin-based ROS bridge, React dashboard, docs-sync discipline, `.claude/skills/` — is worth reusing once the ROS2 phase opens; its mecanum firmware/kinematics is not. |
| **`yahboom-ros-robot-controller/`** | 2.4M | **In use.** Documentation (not design files) for the **YB-ERF01 V3.0** ROS expansion board — the same class of board as ours, and the family v1 ran. A board guide verified against the `ERF01v3.0.Sch` netlist, the AM2857 driver datasheet, and the ROSMASTER serial protocol. Its **documented fault case** — one 3.3V rail feeding MCU, IMU, USB bridge, SWD *and* all four encoder cables, killed by a reversed motor plug — is the reason this board splits its 3.3V rail. Protection topology, soft power switch and series-resistor rules are copied from it. See [circuit/board-design.md](circuit/board-design.md). |
| `lgdxrobot2-mcu/` | 9.1M | **Staged for the firmware phase.** Reference firmware for the LGDXRobot2 board — the closest thing to a starting point for OrbiBot's own STM32F411 firmware. Not opened yet. |
| `lgdxrobot2-ros2/` | 44M | **Staged for the ROS2 phase.** The upstream ROS2 stack for this chassis. Not opened yet. |
| `lgdxrobot2-chassistuner/` | 6.9M | **Staged.** Upstream chassis-tuning utility. Not evaluated yet. |

## Decisions locked so far

| Area | Decision |
|---|---|
| Chassis | `lgdxrobot2-design/Chassis`. ⚠️ This row used to read *customized: rubber wheels instead of mecanum* — **that customization was reversed on 2026-08-29**. The chassis now runs mecanum, as the reference does, so its wheel mounts are reused unchanged; see *Drivetrain* below |
| Plate material | **4mm acrylic**, laser-cut — decided 2026-08-29 |
| Plate footprint | **280 × 260mm**, four **112 × 52mm** corner wheel pockets — same construction language as lgdxrobot2, scaled to OrbiBot's parts. Length set by battery + controller sharing the bottom deck. ⚠️ **Pocket depth history: 51 → 56 → 52mm**, the last change on 2026-09-05 when the real coupler moved the wheels outboard; the inner edge went Y 74 → 78, which also took the acrylic beside the (−100, ±69) standoff hole from a fragile 2.75mm to 6.75mm |
| Drivetrain | **4WD mecanum — reversed 2026-08-29.** Skid-steer was locked, then the torque calculation failed on the owned 1:30 motors. Mecanum turns without scrubbing, so the same motors pass with room to spare. See `chassis/components.md` → *Reversing the drivetrain decision* |
| Wheelbase × track | **160 × 231mm** — ⚠️ **track corrected 2026-09-05, was 200mm** (`wheel_separation` = **0.231m**; mecanum also needs `wheel_separation_x` = 0.16m) |
| Wheels | **100mm steel mecanum from v1** — **Ø100.0 × 50.0mm, rolling radius 50.0**, all measured 2026-09-05. The legacy mesh's Ø101.655 × 48.507 is a generic model, not this wheel. 400g each. ⚠️ **The wheels now stand 10.5mm proud of the plate edge**, not inside it. **Coupler measured 2026-09-05: a bolted flange hub, not welded** — Ø57.5 × 2.5mm disc on 3 × M5 × 64.5, plus an Ø12.2 × 16mm tube, standing **18.5mm** proud of the wheel. Nothing to buy |
| Motors | JGB37-520 — the **Yahboom** unit, bought and measured 2026-09-06 along with its bracket. ⚠️ The lgdxrobot2 reference geometry is **no longer what the CAD uses**: the bracket is 3mm plate (not the 1.50 its drawing claims nor the 2.00 its STEP claims), its flange holes are **Ø3.5/M3 not Ø4.5/M4**, and it seats the axle **20.5mm** below the plate rather than 18.5 — which lifted the whole robot 2mm. Its **30 × 24 hole pattern does match**, which is what saved the bottom plate. The 16 holes also moved **4mm outboard**, to Y ±38/±62, so the coupler's screw heads clear the wheel pocket. The motor's shaft is **7mm eccentric** to its 6 × M3 bolt circle, and the bracket's oval lets it be turned over for a 34.5mm axle drop instead. See [chassis/assembly.md](chassis/assembly.md) |
| Compute | Beelink SER5 Pro (x86 mini PC, **125×110×40mm** + **2.5mm rubber feet**, so it stacks **42.5mm** — measured 2026-09-05) — replaces Raspberry Pi 5. ⚠️ Those feet are what pushed its roof into the LiDAR's scan window |
| Battery | 4× 32140 LiFePO4, **4S1P, 1×4 inline** — ⚠️ **measured 2026-09-06: cells are Ø33, not Ø32**, so the pack is **140 × 132.5 × 33mm** (132 + ½ for the joining tab), not 140 × 128 × 32. It sits at X −40…100, moved 5mm forward because its rear face was touching the controller PCB with zero gap. **BMS measured 87 × 35 × 8**, not 50 × 60 × 10. 192–198 Wh. ⚠️ **The pack gives ~30 min and is under test (2026-08-31)** — it was charged at **13.0–13.5V instead of 14.6V**, leaving the cells near 20% and never letting the BMS balance. That is **not permanent damage**, so the cells are probably fine; test before buying. 🔴 **4S LiFePO₄ charges at 14.6V, no exceptions** — 16.8V destroys it, 13V never fills it. One pack feeds both the motors and the mini PC’s 19V boost, **split at the pack terminals** with per-branch fuses — see [circuit/battery-plan.md](circuit/battery-plan.md) |
| Control board | Custom PCB derived from `lgdxrobot2-design/Board`, **STM32F446RET6** (LQFP-64, recommended over the F411 for TIM8 and 180MHz), **4 layers**, mounted at the rear. **Outline decided 2026-09-03: `120 × 90mm`, 1.6mm, R3 corners, 4× M3 on a `110 × 80` pattern.** The 90 × 60 target was withdrawn on 2026-08-29 so the board could be designed for quality first; the size that came back was set by a courtyard census (3,316mm² × 3.0) and by the connector edge budget. 100 × 100 was rejected — it leaves the motor edge 96% full, with no room for the silkscreen pinouts the reversed motor port made mandatory. ✅ **Both things it displaced are resolved 2026-09-06.** The 19V boost now hangs under the PC plate; and the two PC-plate standoffs it swallowed are **deleted**, because the deck had no free band to move them to — the PC plate's rear instead **stacks on the board's own four mounting holes** (15mm M–F below, board clamped, 28.4mm above). ⚠️ That means the board must come out before the PC plate does. See [circuit/board-outline.md](circuit/board-outline.md). Architecture in [circuit/board-design.md](circuit/board-design.md) |
| Host interface | **USB-C, decided 2026-08-29.** Works with the mini PC or a Raspberry Pi. It is also the **firmware path** — the STM32's factory DFU bootloader means `BOOT0` + `RESET` buttons flash the board over the same cable, no ST-Link |
| 5V rail | **`LM61460AANRJRR` synchronous buck, 36 V / 6 A — part fixed 2026-08-30.** Sized for a **Raspberry Pi 5 (25 W)** on its own fused output connector, so the board can run either compute option; with the mini PC it only carries logic (~0.4 A). 36 V rating chosen against the input TVS's **24.4 V clamp**, on a rail shared with four H-bridges. Set to 400 kHz from TI's own design table |
| Board device list | **Closed 2026-08-29.** On the PCB: 4 motors + encoders, 4× DRV8874, 2× VL53L5CX, **BMI088** (was ICM20948 — TDK put it end-of-life; changed 2026-09-01), INA226, relay, buzzer, OLED, debug UART, soft power switch. **Not on the PCB: RPLIDAR A1 and RealSense D435 — both USB to the mini PC, both bus-powered by it.** A **physical e-stop port** was added on 2026-09-02. 46 of 47 usable pins used |
| MCU | **STM32F446RET6, LQFP-64 — decided 2026-08-29.** LCSC `C69336`, $5.22, in stock. Chosen over the F411 for **TIM8**, which puts all four motor PWMs on one timer’s four channels; the F411 has only five encoder-capable timers and four encoders consume them. 46 of 47 usable pins assigned, 1 spare — see [circuit/pin-map.md](circuit/pin-map.md) |
| Pin map | **Assigned and machine-validated 2026-08-29, re-validated 2026-09-02** — 46 of 50 I/O, 1 spare (`PA15`). v1 inherited a pinout and paid for it in firmware (USB vs motor 1, JTAG vs encoder, hardware I2C vs encoder, complementary-output PWM); we draw this board, so the pin map is an input, not a finding. `python circuit/validate-pinmap.py` re-checks it against ST's `STM32_open_pin_data` any time. ⚠️ **One collision of our own was found on 2026-09-02**: `IMU_INT` and `TOF_INT` were both on EXTI line 10, where `SYSCFG_EXTICR` allows only one port — so one of them, possibly the ToF e-stop, would have been silently dead. `TOF_INT` moved to `PB5`/EXTI5 and `TOF2_XSHUT` took `PC10`; no pin was spent. **The validator now checks EXTI uniqueness**, which it did not before |
| Motor driver | **DRV8874 ×4 — decided 2026-08-29.** Replaces the reference TB6612FNG, whose 15.0V absolute maximum sits 0.4V above this pack. 37V, 6A peak, **PH/EN mode** so four motors need only TIM1's four channels, plus per-motor analog current sense |
| 3.3V rails | **Split — decided 2026-08-29.** `+3V3_MCU` (never leaves the PCB) separate from `+3V3_SENS` (sensor ports and encoder VCC), the latter behind its own fuse. Taken from Yahboom's documented single-rail failure |
| Soft power switch | **`LTC2954ITS8-2` — part fixed 2026-08-30.** $6.91, dearer than the MCU, and kept anyway: the maintainer's rule is *choose the better module, not the cheaper one*. One IC replaces Yahboom's six-passive latch and runs straight off the 2.7–26.4 V pack. The **`-2`** suffix is required — its `EN` is the high-voltage open-drain output that drives a PMOS gate. ⚠️ **Firmware: `KILL` must be high within 512 ms of turn-on**; a pull-up covers it so boot speed is not load-bearing |
| 3.3V LDOs | **`TLV1117-33IDCYR` ×2 — part fixed 2026-08-30.** SOT-223 (needed: `+3V3_SENS` dissipates ~0.51 W), 75 dB PSRR and thermal shutdown, over the usual AMS1117 |
| Schematic | **Complete — 2026-08-30.** Four sheets, 176 components, **0 ERC errors**. Two symbols authored from datasheets into `circuit/orbibot.kicad_sym`: `LM61460AANRJRR` and `LTC2954ITS8-2` (the `DRV8874PWP` was already there). **Footprints assigned 2026-08-31, completed 2026-09-03** — 176 of 176, `K1` last. **The PCB was populated and placed on 2026-09-03**: outline, four M3 holes and all 176 footprints in `orbibot-controller.kicad_pcb`, 150 nets, **0 courtyard overlaps and 0 clearance violations between parts**. **Both findings that blocked routing are closed 2026-09-05**: the library refresh restored every `(attr)` and `(descr)` — **156 `smd` / 15 `through_hole` / 9 excluded**, matching [circuit/sourcing.md](circuit/sourcing.md) exactly — and `orbibot-controller.kicad_dru` now exempts pad-to-pad clearance *inside* one footprint, taking DRC from **67 errors to 0**. Nothing is routed yet. See [circuit/layout-rules.md](circuit/layout-rules.md) → *Placement* |
| IMU | **BMI088 — changed 2026-09-01**, replacing the `ICM20948` that both reference boards and v1 use and that **TDK has put end-of-life**. Bosch `BMI088`, LCSC `C194919`, $10.08 — *cheaper* than the part it replaces, genuine and well stocked. Chosen on **temperature-stable gyro bias and vibration robustness** (separate accel/gyro dies), which is what drives Nav2 heading drift on a ground robot — not the noise density drone forums rank by. The `ICM-42688-P` was rejected because the genuine part is thin at JLCPCB and the cheap listing is a **Tokmas clone**. Costs **one pin** (two chip selects, `PC14` takes the gyro's); costs no drawing — KiCad ships the footprint. 6-axis: the magnetometer is dropped deliberately. See [circuit/board-design.md](circuit/board-design.md) → *The IMU* |
| Physical e-stop | **Added 2026-09-02.** Both existing e-stop stages ran through the MCU, so a hung or crashed firmware disabled both. `J15` now takes a **latching mushroom button with two NC contacts**: contact A sits in series with the relay's gate drive and drops the relay with **no firmware in the path**; contact B reaches `PC15`/EXTI15 so firmware knows too. Breaking the gate drive rather than the coil supply keeps the cable at 3.3 V and needed no rework of the coil. ⚠️ **NC wiring means an empty `J15` stops the motors** — fit a shunt across pins 1–2 for bench work. Costs `PC15`, leaving **`PA15` as the only spare pin** |
| Motor port pinout | **Corrected 2026-09-02 — it had been drawn exactly reversed.** `J5`–`J8` now match the MD520's own lead pin-for-pin: `1` Motor +, `2` Motor −, `3` GND, `4` Encoder VCC, `5` Encoder B, `6` Encoder A, the supplied cable being straight-through. The old order would have injected ≈10.6 mA into STM32 GPIOs (limit ±5 mA) and back-powered the encoder across `+3V3_SENS` — **the exact fault the split rail was copied from Yahboom to survive** — on every motor, every time. Found before layout. Every external connector now needs its **pinout on the silkscreen**; see [circuit/board-design.md](circuit/board-design.md) → *The motor port* |
| Board protection | **Ratings checked and corrected 2026-08-31.** All three polyfuse values were **defects, not placeholders** — a PPTC derates to ×0.76 of its rating by 50 °C, so `F1`–`F4` at 2 A would have tripped on every 3 A wheel stall and `F6` at 5 A on the Pi 5 the rail was sized for. Now `2920L500/30GR` (5 A/30 V) ×4, `1812L050/72GR` (500 mA/**72 V** — the reversed-motor-plug fault puts 14.6 V on that rail) and `2920L700/16GR` (7 A/16 V). The **`SMAJ15A` TVS is kept** at 2.7 % standoff margin, deliberately: its 24.4 V clamp is what every downstream rating was chosen against |
| Net classes / copper | **8 classes applied 2026-08-31**, sized from IPC-2221 — the project had none, so a 12 A rail would have routed at the 0.25 mm default. **Outer copper is 2 oz, decided 2026-08-31**, and the gain was split rather than spent: every power class sits above its 20 °C width, so the traces are both narrower and cooler (`VM_Power` 6.2 → 4.0 mm at 12.8 °C). `SW_Node` is the exception — same width as the requirement, deliberately, because half the copper is half the antenna. ⚠️ 2 oz raises the fab's minimum trace/space; check the fine-pitch fan-outs in DRC before ordering. See [circuit/layout-rules.md](circuit/layout-rules.md) |
| Manufacturing | **JLCPCB with PCBA — decided 2026-08-31.** JLCPCB assembles the **156 SMD** parts; the **14 through-hole connectors and `K1`** are hand-soldered, which is cheaper, simpler, and removes `K1` from the sourcing critical path entirely. Selection is **fee-tier-first** — Basic and Preferred cost no feeder fee, Extended costs ~$3 each — giving 32 fee-free lines and ~$72 of fees. ⚠️ **Four parts were thin in stock; the worst, the `ICM-20948`, was replaced by the `BMI088` on 2026-09-01**; ⚠️ **five findings forced a footprint change** (Kelvin shunt, bulk cap can, inductor, tactile switches, and the `Q3`/`Q4` land) — **all five are closed as of 2026-09-03**. Two of them turned out to be part changes rather than land changes: the shunt, and `Q3`/`Q4`, whose land was always correct but whose `Rds(on)` was not. **LCSC and MPN are now written into the sheets themselves** (169 of 176 components, 2026-09-02), so the BOM is generated from the schematic rather than transcribed. See [circuit/sourcing.md](circuit/sourcing.md) |
| Depth stream | D435 at **848 × 480** — Min-Z scales with resolution; this is maximum detail at zero Min-Z cost |
| Near-field sensing | **2× VL53L5CX ToF (8×8 zones, 63°) — front centre + rear centre** — on the **STM32**, not the mini PC: a firmware-level e-stop independent of Linux/USB/Nav2. Rear coverage matters because Nav2 reverses during recovery; the sensors' lower zone rows double as cliff detection. Board defines **2 generic sensor ports, both populated** — cut 6 → 4 → 2 on 2026-08-29, because each port costs 2 MCU pins and the margin went to devices that actually exist (OLED, debug UART). **The bumper was dropped on 2026-08-29** — the LQFP-64 count left no free pins for it, and `PA15`, the last spare, takes it if it is ever built |
| Benchmarks | Sized against Hiwonder ROSorin (277×204×166, 80×38 wheels) and Husarion ROSbot 3 (200×233×197) — see `chassis/components.md` |
| Yahboom board | Dead. Kept only as a maybe-fixable fallback, not the primary path |

Current CAD: `chassis/chassis-layout-v10.FCStd` (layout, collision-verified),
`chassis/parts/mini-pc-ser5pro.FCStd` (mini PC envelope stand-in).

**Three plates, 188.1mm tall** — lgdxrobot2's own arrangement. Bottom:
controller (rear) + battery + BMS; the **19V boost hangs under the PC plate**,
over the control board, because the 120 × 90 board left the bottom deck no room
for its measured 65 × 48 × 22; the front deck is
kept clear for the camera bracket and the front ToF. PC plate (**248 × 126** — rear on 28.4mm standoffs stacked on the control board's holes, front on 45mm): mini PC **and the LiDAR**, which bolts straight to it — its top surface is the A1's mount face. Top plate **252 × 260** (front edge pulled back to
X 112 so the camera stands in front of it, not under it): RPLIDAR A1
**recessed 20mm** on 4 × M2.5 40mm standoffs that replace its own 30mm ones. Its opening is a **10mm window, not a plane** — 40…50mm above its base — so the beam is designed against the **lower** edge, **Z 173.5**, which clears the mini PC's roof by **7.48mm**. Before that lift the mini PC's roof stood **2.52mm inside** the window and hid **82° of the rear scan**. D435 on a raised front bracket, **optical
centre 132.7mm, lens 3mm inside the plate edge**, 15° down. Balance verified at **49.4% rear / 50.6% front**,
CG X +0.9mm / **Z ≈84.4mm**, **total 5570g** — the v10 figure, which counts the
two ToF sensors, the camera bracket and the PCB/wiring/fastener placeholders.
Tip-over **≈53.9° side** (on the 231mm track), 44° fore/aft. Ground clearance **23.0mm**.

**The track was measured, and it is 231mm — 2026-09-05.** `track = 2 × (72.0 +
G + width/2)`, where `G` is how far the coupler stands proud of the wheel's
inner face. The coupler is a **bolted flange hub**, so all 18.5mm of it is
outside the wheel; the docs had assumed a welded stub buried in the hub at
G = 3.74, which is where the old **200mm** came from. **The CAD was rebuilt to
match on 2026-09-05** — wheels at Y 90.5…140.5, the four `Coupling_*` stubs
replaced by real `Coupler_*` flange hubs, and the pocket pulled back to Y 78.
55 solids, 0 real collisions. ⚠️ Two earlier rules are dead: *coupling-length-sets-the-track*
(30mm ⇒ 200, 45mm ⇒ 230) belonged to the superseded 85mm rubber wheel, and the
*pocket accepts 196.5–211.5mm* window was written against a wheel that had to
stay inside the plate outline. It no longer does.

Everything else is tracked as TBD in [components.md](components.md) and the
two domain component docs until decided.

---

## Conventions

- **Docs beside the thing they describe**: chassis questions get answered in
  `chassis/`, circuit questions in `circuit/`, not scattered into a generic
  `docs/` dump.
- **Known vs TBD**: every line in a component doc is tagged `Known` (decided,
  can be built against) or `TBD` (open — say what's blocking it). Don't let a
  TBD silently disappear; resolve it or keep it visible.
- **`assets/` is read-only reference.** Copy/adapt from it into this repo's
  own files; never edit in place.
- **File names are `kebab-case`**, everywhere, CAD included — the only
  exceptions are `README.md` and `CLAUDE.md`. Extensions keep their own
  conventional case (`.FCStd`, `.step`, `.stl`).
- **Part files are `<type>-<model>`**: `wheel-85mm.step`,
  `lidar-rplidar-a1.FCStd`, `tof-vl53l5cx.step`, `camera-d435.step`,
  `cell-32140.step`, `mini-pc-ser5pro.FCStd`. Type first, so the folder sorts
  by *what the thing is*.
- **Layout files carry their version**: `chassis-layout-v10.FCStd`. It has to
  be readable in a FreeCAD tab list, and the component docs cite versions by
  name.
- **Part models live in `<domain>/parts/`**, never at the repo root — vendor
  CAD and derived stand-ins alike.
- **Maintainer**: Jewel Nath


---

## CAD/PCB tooling (MCP)

| Tool | Config | Status |
|---|---|---|
| FreeCAD MCP | Global, `~/.claude.json` → `uvx freecad-mcp` | Registered, but the bridge needs FreeCAD's desktop app **running** with its MCP add-on's RPC server **started** before any `mcp__freecad__*` call works — a live check failed with connection-refused until that's done. Do this at the start of any chassis session. |
| KiCad MCP | Project-level `.mcp.json` (this repo) → `konnect.exe` | **Installed and live, verified 2026-08-29** — 206 tools across 19 toolsets, loaded on demand with `load_toolset`. Chosen over 3 alternatives (see below). **Schematic tools are file-based and work with KiCad closed**; the PCB tools use the IPC API — see *Getting the IPC API to actually connect* below, which is not obvious. Operating rules are in the `konnect` skill — **never text-edit a `.kicad_*` file**, every change goes through the MCP tools. |
| `kicad-cli` | On `PATH` (user), added 2026-08-29 | Lives in `C:\Program Files\KiCad\10.0\bin`, which the installer does **not** add. Without it the schematic viewer shows *"Error: No schematic"*. Used for read-only checks the MCP does not cover — `kicad-cli sch erc --severity-all circuit/orbibot-controller.kicad_sch`. ⚠️ Set it with `[Environment]::SetEnvironmentVariable(...,'User')`, **never `setx`** — `setx` truncates `PATH` at 1024 characters and this machine's is longer. |

Both are the CAD-app-as-server pattern: the MCP process is just a bridge, the
actual app must be open with its own server-mode feature turned on (FreeCAD's
RPC server; for PCB tools, Konnect also needs KiCad running with IPC enabled
— its schematic tools work standalone on the files directly).

### Getting the IPC API to actually connect

Solved 2026-08-31, after `open_project` spent a day returning
`ipc_available: false` against a server that was demonstrably running.
**Three separate things have to be true**, and ticking the preference is only
the first:

| | |
|---|---|
| 1 · Preference on | KiCad → **Preferences → Plugins → enable the KiCad API**. Writes `api.enable_server: true` into `kicad_common.json` under `%APPDATA%/kicad/10.0/` |
| 2 · KiCad restarted **after** that | The socket is opened at startup, so an instance already running when the box is ticked never opens one |
| 3 · **`KICAD_API_SOCKET` in Konnect's environment** | **The one that is easy to miss.** Konnect reads that variable and nothing else — it does *not* derive the path from `%TEMP%`. KiCad sets it only for plugins **it** launches, and Claude Code launches Konnect, so it is never set. Without it `ipc_address` comes back empty: no address was even attempted |

Point 3 is now pinned in this repo's `.mcp.json`, as an `env` entry on the
`konnect` server holding `ipc://` + the socket path.

⚠️ **That path is machine-specific.** It is `%TEMP%` + `/kicad/api.sock`, with
the 8.3 short profile name Windows uses because this username contains a dot.
To regenerate it on another machine, list the pipe KiCad actually created —
in PowerShell, `[System.IO.Directory]::GetFiles()` over the pipe root,
filtered on `kicad`.

⚠️ **A `/mcp` reconnect is not enough.** It reuses the running process, and a
`.mcp.json` change only takes effect when the Konnect binary is **respawned**
— restart the session or reload the window.

**And the board must be open in the process that owns the socket.** Whichever
KiCad process starts first binds the socket; documents open in *other*
processes are invisible to it. With the project manager holding it and the
board open in a standalone PCB editor, the API answered but reported
`open_board_count: 0`. Launching **the PCB editor with the board as the only
KiCad process** gives `open_board_count: 1`, and is the arrangement to use.

### KiCad MCP options considered

| Project | Verdict | Why |
|---|---|---|
| **mixelpixx/Konnect** | **Chosen** | Native KiCad 10 plugin (matches the installed version exactly), official IPC API (the direction KiCad itself is moving, not the deprecated SWIG bindings), single ~20MB binary — no Python/Node/Docker stack. 214 tools: schematic + PCB editing, ERC/DRC, Gerber/BOM/pick-and-place export, JLCPCB catalog search, and reference circuit templates (buck converter, STM32, USB-C, LDO) directly relevant to this board. Beta, 342 stars, actively developed — is its own author's rebuild of the entry below. |
| `mixelpixx/KiCAD-MCP-Server` | Skipped | The predecessor Konnect replaces. Uses KiCad's SWIG scripting API (being phased out) and needs Node+Python+Java/Docker (for Freerouting). More stars (2000) only because it's older; the maintainer's own README points to Konnect as the successor. |
| `Huaqiu-Electronics/kicad-mcp` (PyPI `kicad-mcp`) | Skipped | Also IPC-API-based and does work (smoke-tested), but a much smaller tool surface than Konnect and an unexplained heavy dependency chain (langchain, chromadb) for what should be a thin bridge. No advantage over Konnect once KiCad 10 + Konnect are available. |
| `aklofas/kicad-happy` | **Worth adding separately, not as the primary tool** | Not an editor — a read-only design-review/DFM/EMC analysis engine, parses `.kicad_sch`/`.kicad_pcb` files directly, zero dependencies, 1000+ stars, very mature. Good complement once a design exists (44 EMC pre-compliance checks, power-tree tracing) — directly useful for the "stable board" goal — but doesn't replace an editing MCP. Add later, as a review pass before fab. |
