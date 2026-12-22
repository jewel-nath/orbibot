# Circuit Board Components

KiCad project lives in `circuit/` once design work starts (via the KiCad
MCP). Base schematic/PCB comes from `assets/lgdxrobot2-design/Board/` —
reference only, never edited in place; parts get copied/adapted into this
project's own files.

Status tags: **Known** (decided, matches the reference design or is already
confirmed) / **TBD** (open — see the note for what's blocking it).

**Architecture, MCU pin map and the BOM by functional block live in
[board-design.md](board-design.md)** — including the seven pin conflicts v1's
firmware had to work around, and how this board avoids each one. This file stays the part-by-part status
table.

Goal for this board, stated explicitly by the user: **stable** — v1's board
died, so component margin and reliability matter more than shaving cost.

⚠️ **Since 2026-08-31 there is a second test every part has to pass: JLCPCB has
to stock it.** The board is going out for **PCBA**, so a part that is correct
on paper but unavailable is not a choice. Availability, tier and the LCSC
number for every line live in [sourcing.md](sourcing.md) — and that audit
already forces **five footprint changes**, so check it before treating any
footprint here as settled.

---

## Confirmed in the reference schematic (`Board/Board.kicad_sch`)

| Component | Qty | Status | Notes |
|---|---|---|---|
| Board outline | — | **Known — 120 × 90mm, decided 2026-09-03** | 1.6mm, four layers, plain rectangle with R3 corners, **4× M3 on a `110 × 80` pattern**. Was TBD from 2026-08-29, when the 90 × 60mm target was withdrawn so the board could be designed for quality first. The size is derived, not chosen: a courtyard census of all 176 parts came to 3,316mm², and ×3.0 for a zoned 4-layer board with thermal copper gives 9,950mm². **100 × 100 was rejected** — it leaves the motor edge 96% full, with no room for the connector pinouts the silkscreen must now carry. Each edge has one job: power in/out, motors, sensors + host, service headers. ⚠️ **The 200mm motor lead still reaches** (the 90mm axis stays fore-aft, so `chassis/components.md`'s 175mm figure holds), but the board **displaces the 19V boost and two PC-plate standoffs**. See [board-outline.md](board-outline.md). |
| Layer count | — | **Known — 4 layers, decided 2026-08-29** | Signal / **solid ground plane** / power / signal. This board carries a 25W switcher and four H-bridges chopping at 20kHz in the same copper as a quadrature encoder, an I2C bus and a millivolt-level ADC. An uninterrupted ground plane directly under the signal layer is what keeps the return-current loops small; on two layers that plane is cut by every crossing trace, which is precisely how a switcher couples into an encoder line. Costs a few dollars more per small run and removes the failure mode that is hardest to diagnose after the fact. |
| ~~STM32F411 "BlackPill"~~ → **STM32F446RET6, LQFP-64** | 1 | **Superseded 2026-08-29** | The reference design's BlackPill module is **15 pins short** of this board's device list, so the MCU becomes a bare LQFP-64 chip. The F411 was then rejected for the F446: it has only **five encoder-capable timers** (TIM1–TIM5) and four encoders consume four of them, leaving the PWMs scattered across TIM2/9/10/11 — fewer than v1's F103RC had. **F446 restores TIM8**, so all four motor PWMs sit on one timer's four channels. 180MHz with an FPU. LCSC `C69336`, $5.22, in stock. See [pin-map.md](pin-map.md). |
| ~~TB6612FNG dual motor driver~~ → **DRV8874 ×4** | 4 | **Known — decided 2026-08-29.** LCSC `C1855818`, $1.18 each, 9,859 in stock. Symbol `orbibot:DRV8874PWP` drawn; four instances on the motors sheet | **Two independent reasons the TB6612FNG had to go.** **(1) Voltage.** Its 15.0V absolute maximum sits 0.4V above a charged 4S LiFePO4 pack — 97% of a *damage* limit, before any inductive spike from a brushed motor at 20kHz. **(2) Current.** It is ~1.2A continuous per channel against motors that stall at 3A. The DRV8874 is 37V and 6A peak, in **PH/EN mode** so four motors need only four PWM channels, and it adds **`IPROPI`** — analog per-motor current back to the ADC. ⚠️ **An earlier version of this row said the real fix was a 1:90 gear ratio, because turning in place at 1:30 needed 132% of rated torque. That reasoning is obsolete**: the drivetrain reverted to **mecanum** on 2026-08-29, which turns without scrubbing, so the owned 1:30 motors pass with margin and no regearing is needed. See `chassis/components.md` → *Reversing the drivetrain decision*. The driver change stands on the voltage and current grounds above, which the drivetrain reversal does not touch. |
| ~~ICM20948 IMU~~ → **BMI088** | 1 | **Superseded 2026-09-01** | The ICM20948 is the IMU v1 used and both reference boards carry — and **TDK has put it end-of-life**, so it cannot anchor a board meant to last. Replaced by Bosch **`BMI088`** (LCSC `C194919`, $10.08, genuine Bosch and well stocked — *cheaper* than the part it replaces). Chosen for **temperature-stable gyro bias and vibration robustness**, which is what actually drives Nav2 heading drift on a ground robot, over the lower noise density that matters to drones. Separate accel and gyro dies cost **one extra pin** for the second chip select. 6-axis: the magnetometer is dropped deliberately — it is unreliable indoors beside four motors and a steel chassis, and `robot_localization` runs `use_mag: false`. KiCad ships the footprint; the symbol is authored into `orbibot.kicad_sym` with the SDO pins correctly typed tri-state. |
| Motor sockets — `J5`–`J8`, JST PH-6P | 4 | **Known — pin order corrected 2026-09-02** | One per motor/encoder pair, matching 4WD. The pin order is the **motor's own**: `1` Motor +, `2` Motor −, `3` GND, `4` Encoder VCC (`+3V3_SENS`), `5` Encoder B, `6` Encoder A. ⚠️ It was drawn **exactly reversed** until 2026-09-02, which would have put 14.6 V on the encoder inputs and back-powered the encoder on every motor; see [board-design.md](board-design.md) → *The motor port*. |
| Relay socket (`LGDXRobot2_Library:Relay_Socket`) | 1 | **Known — drawn 2026-08-30** | Purpose confirmed: **e-stop stage 2**, cutting `VM_RAW` → `VM` ahead of the four motor polyfuses. Drawn as `K1` on the sensors sheet with a low-side NMOS driver, a gate pull-down that makes it fail-safe, and a flyback diode. Coil runs off `VM_RAW`, not +5V — a relay rated to break 12 A DC is an automotive part with a 12 V coil. **Part chosen 2026-08-31: `FBR53ND12-Y-HW-RW`** (Fujitsu FBR53-HW), LCSC `C1222338`, $1.47, 7,800 in stock — see below. |
| Power connectors (`Connector:Conn_01x02_Socket`) | multiple | **Known base** | Battery/power input points. |
| Passives (resistors, capacitors, LED, PWR_FLAG/GND/+12V symbols) | various | **Known base** | Standard support components around the above. |

## In the footprint library but NOT placed on the reference schematic

| Component | Status | Notes |
|---|---|---|
| INA226 power/current monitor | **Known — drawn 2026-08-30** | Fitted as `U9` on the power sheet with a **1 mΩ 4-terminal Kelvin shunt** (`R44`, Vishay `WSKW06121L000FEA`, LCSC `C1517439`) and a 10 Ω/100 nF filter on the sense pair against motor switching noise. 12 mV at 12 A and 20 mV at the 20 A peak, inside the ±81.92 mV input range. ⚠️ **The value moved from 2 mΩ on 2026-09-02** — the 2 mΩ Kelvin part has 51 pieces in stock and cannot be assembled, so the value changed rather than the Kelvin topology; see [sourcing.md](sourcing.md). I2C address `0x40`, sharing the bus the ToF sensors already put on the board — so it costs **zero MCU pins**. |

## Carried over from v1's board (not in lgdxrobot2 reference, worth considering)

| Component | Status | Notes |
|---|---|---|
| Battery ADC voltage divider | **Known — drawn 2026-08-30** | Fitted **alongside** the INA226, deliberately: the INA226 is I2C-dependent, and this is the reading that still works when the bus hangs. `R47`/`R48` = 15 k/3.9 k + 100 nF → 14.6 V full charge reads **3.01 V**, just under the 3.3 V ADC top. On `PA4`. |
| Buzzer | **Known — drawn 2026-08-30** | 5 V active buzzer on `PC5`, low-side NPN with a base pull-down and a flyback diode. On the sensors sheet. |
| User button / hardware e-stop input | **Known — decided 2026-09-02** | Fitted as `J15`, a 4-pin port for a **latching mushroom button with two NC contacts**. Contact A breaks the relay's gate drive, so motor power is cut **without firmware**; contact B goes to `PC15`/EXTI15 so firmware also knows. `R59`–`R61` and `C62` condition it. ⚠️ With `J15` empty the motors cannot run — fit a shunt across pins 1–2 for bench work. See [board-design.md](board-design.md) → *The e-stop button*. |
| CAN transceiver (SN65HVD230) | **Not carrying over** | v1 had one but it was unusable (pin conflicts with USB/motor). Not in the lgdxrobot2 reference either — no reason to add it back. |

## New requirement not covered by the reference board

| Component | Status | Notes |
|---|---|---|
| **2× generic sensor port** (I2C + XSHUT + INT) | **Known — cut 6 → 4 → 2 on 2026-08-29** | 6-pin each: 3V3_SENS, GND, SDA, SCL, XSHUT, INT. **Deliberately not tied to one sensor part** — every ST FlightSense part (VL53L0X / L1X / L5CX / L7CX) uses the identical interface, so the sensor is a *purchase-time* choice, not a *PCB-time* one. **Both populated at first build** (VL53L5CX front centre + rear centre). **Was six, then four.** Each port costs 2 MCU pins (XSHUT + INT), so six ports reserved **12 pins for hardware that does not exist** — the largest speculative block in the budget, on a board whose stated goal is *stable*. The remaining two spares were then given up when the OLED, the debug UART and the bumper inputs were confirmed the same day — **real devices outrank hypothetical ones for the same pins**. Corner VL53L1X sensors would now need a respin. See [board-design.md](board-design.md) § *Device inventory*. |
| I2C bus broken out | **Known — decided 2026-08-28** | The reference schematic breaks out **no I2C net at all** (verified: only the BlackPill symbol's pin alternate-function labels appear). STM32F411 has I2C1/2/3 free. See the bus design rules below — the long run to the front edge is the one part of this that needs care. |
| 1× near-field ToF, **front centre** | **Known — VL53L5CX, confirmed in local stock 2026-08-28** | Fills the 0–150mm gap that neither the RPLIDAR A1 (0.15m blind, one plane at 166mm) nor the D435 (floor from ~150mm ahead of the lens) covers. 8×8 zones over a 63° cone. **Its lower rows watch the floor, so it is the cliff sensor as well** — see the consolidation note below. |
| 1× ToF, **rear centre** | **Known — VL53L5CX, added 2026-08-28** | **The gap the benchmark found.** Nav2's default recovery behaviour is *back up and spin*, and OrbiBot has nothing at all watching behind — the camera faces forward, the LiDAR samples only the 166mm plane. ROSbot 3 publishes `/range/rl` and `/range/rr` for exactly this reason. Highest value-per-taka item on this list. |
| ~~2× dedicated cliff ToF~~ | **Dropped — absorbed 2026-08-28** | No longer needed as separate parts: the front and rear VL53L5CX each see the floor in their lower zone rows, so a drop reads as a sudden far/no-return in those rows. Spare ports remain if a dedicated downward sensor is ever wanted. |
| ~~2× bumper microswitch input~~ | **Dropped — 2026-08-29, reversing the 2026-08-28 "pins Known"** | The pins turned out not to be free. A careful LQFP-64 count came to 44 of 47 usable, with nothing left for a bumper — see [pin-map.md](pin-map.md) § *What changed to make it fit*. The mechanical objection stands too (**electrically the cheapest item here; mechanically the most expensive** — a floating bar with real travel and springs, a genuine sub-assembly on laser-cut acrylic; only TurtleBot 4 has one, inherited from a mass-produced Roomba base). **If it is ever built, it needs `PA15`** — the last spare pin, after the BMI088 took `PC14` and the e-stop took `PC15`. |
| Dedicated 3.3V LDO for the sensor rail | **Known — part fixed 2026-08-30** | **`TLV1117-33IDCYR`** (LCSC `C37359`, $0.44, SOT-223), one per rail — `U11` for `+3V3_MCU`, `U12` for `+3V3_SENS` behind polyfuse `F5`. Preferred over the usual AMS1117 for **75 dB PSRR and real thermal shutdown**. SOT-223 is required, not cosmetic: `+3V3_SENS` burns (5−3.3) × 0.3 A ≈ **0.51 W**, which would cook a SOT-23-5. Original rationale stands — every VL53Lxx pulses a VCSEL in bursts, and those transients must not reach the MCU rail. |
| **Resettable fuses (PPTC) ×6** | **Known — ratings fixed 2026-08-31** | `F1`–`F4` on the four motor rails: **`2920L500/30GR`, 5 A hold / 30 V** (LCSC `C19078763`). `F5` on `+3V3_SENS`: **`1812L050/72GR`, 500 mA hold / 72 V** (LCSC `C42376300`). `F6` on the 5 V host output: **`2920L700/16GR`, 7 A hold / 16 V** (LCSC `C22363535`). ⚠️ **All three earlier ratings were defects, not placeholders.** A PPTC's hold current is specified at 23 °C and derates to ×0.76 by 50 °C, so the original `2 A` on `F1`–`F4` would have tripped on every 3 A wheel stall, and the `5 A` on `F6` would have tripped on the Raspberry Pi 5 the rail was sized for. `F5`'s current was right, but the cheap 0.5 A parts are **6 V**, and the fault this fuse exists to catch — a reversed 6-pin motor plug — puts 14.6 V on that rail. Working in [board-design.md](board-design.md) → *The fuse ratings were wrong*. |
| **Input TVS** (`D4`) | **Known — checked 2026-08-31** | **`SMAJ15A`**: 15.0 V standoff, **24.4 V clamp**. The clamp is the number every downstream part's voltage rating was chosen against, including the `LM61460`'s 36 V. The **standoff** sits only **2.7 % above the 14.6 V pack** — tight against the usual 10 %, valid (14.6 V is below standoff, and breakdown stays above the pack even at 85 °C), and **kept deliberately**: an `SMAJ16A` would buy standoff margin and cost 1.6 V of downstream headroom. ⚠️ Re-check if the pack is ever charged above 14.6 V. |
| 19V/65W+ boost for the mini PC rail | **Known — off-board, decided 2026-08-29** | The lgdxrobot2 reference board only regulates for onboard 5V/12V logic and motors — it has no path to produce 19V for a mini PC, because the reference project never needed one. This is new circuit design, not a port. See `components.md` battery/power section. |

---

## Near-field sensor subsystem — design rules (2026-08-28)

Decided together with the sensing analysis in
[`chassis/components.md`](../chassis/components.md) → *Near-field sensing*.
The whole point of putting these on the STM32 rather than the mini PC is a
**stop path that does not depend on Linux, USB, ROS2 or Nav2 being alive** —
a firmware-level e-stop, which v1 never had. This folds into the "user
button / hardware e-stop input" TBD above: with the two ToF sensors on the
STM32, the e-stop is already most of the way built. (It read *"with the
bumpers on the STM32"* until the bumper was dropped — the ToF pair carries
that path on its own now.)

### Module footprint confirmed against the vendor STEP (2026-08-29)

The physical breakout was measured in FreeCAD (`circuit/parts/tof-vl53l5cx.step` —
the AliExpress-type module, same part as RoboticsBD `RBD-3100`):

| | Value |
|---|---|
| Envelope | 25.00 × 10.60 × 10.65 mm |
| Mounting | 2 × Ø3.0mm (M3), **19.7mm pitch**, on the centreline |
| Header | 6-pin **right-angle**, 2.54mm pitch, 8.14mm behind the PCB |
| Pins, in order | **VIN, GND, SCL, SDA, INT, LPn** |

**The generic 6-pin sensor port defined above is exactly right** — 3V3, GND,
SDA, SCL, XSHUT, INT, where the module's **LPn is the XSHUT line**. No board
change needed, and a VL53L1X/L0X breakout presents the same signals.

Two practical consequences for the board and the harness:

1. **The header is right-angle and exits rearward**, opposite the sensing
   direction. Cables run straight back into the chassis from both the front
   and rear sensors — no loop around the module, nothing in the 63° cone.
2. Pin **order is not the same as the port order** listed above (module is
   VIN/GND/SCL/SDA/INT/LPn). Either match the board's connector to the
   module's order, or make the harness the adapter — **decide this before the
   PCB connector is placed**, not after.

### VL53L5CX vs VL53L1X — and why this flip-flopped twice

Worth recording honestly, because the reasoning changed as facts arrived, not
as opinion drifted.

1. First draft: **1× VL53L5CX front centre.** Best coverage.
2. Revised after benchmarking ROSbot 3: **4× VL53L1X, 2 front + 2 rear.** The
   rear-coverage finding was real — but the switch of *part* rested on an
   assumed sourcing problem, that the L5CX would have to be imported.
3. **That assumption was wrong.** RoboticsBD — the same shop already supplying
   the hex couplings — stocks the VL53L5CX at **BDT 2,250, 7 units in Uttara**.
   With the sourcing objection gone, the L5CX wins on merit.

**Final: 2× VL53L5CX, one front centre, one rear centre.**

| | VL53L1X | **VL53L5CX** |
|---|---|---|
| Zones | 1 (ROI steerable) | **64 (8×8)**, or 16 @ 4×4 |
| Field of view | 27° (down to ~15° via ROI) | **63° diagonal / 45°×45°** |
| Range | 4cm – 4m | 2cm – 4m |
| Rate | **50Hz** | 15Hz @ 8×8, 60Hz @ 4×4 |
| Multi-target per zone | no | **yes, up to 4** |
| Firmware | small register API | **84KB blob every power-up**, >90KB flash for the ULD API |
| Current (ranging) | ~18mA | ~100mA, peak ~150mA |
| Price (RoboticsBD, 2026-08-28) | **BDT 840** (30 in stock) | **BDT 2,250** (7 in stock) |

The plainest way to hold the difference: **the L1X is a laser tape measure —
one direction, one number. The L5CX is an 8×8-pixel depth camera.**

Costed against the alternative it replaces, it is not even the expensive
option:

| Option | Cost | Coverage | Cliff |
|---|---|---|---|
| 4× VL53L1X (2 front, 2 rear) | BDT 3,360 | 4 spots, 27° each | needs 2 more sensors |
| 4× L1X **+ 2 cliff L1X** | BDT 5,040 | 4 spots | separate |
| **2× VL53L5CX (front + rear)** | **BDT 4,500** | **2 × 64 zones, 63°** | **included** |

At 500mm a VL53L1X returns one number for a ~240mm-wide cone — "something is
out there, somewhere in that circle". A VL53L5CX resolves the same distance
into ~52mm cells, which is the difference between *knowing there is an
obstacle* and *knowing which way to steer around it*.

**What the L5CX costs in return, stated plainly:**

- **~8s boot delay per sensor** for the blob at 100kHz (~15s for two, run
  serially on the shared bus). Acceptable only because the STM32 boots in
  parallel with a mini PC that takes far longer anyway.
- **~200mA on the 3.3V sensor rail** for two — which is exactly why the
  dedicated LDO is not optional.
- **Floor clutter.** Mounted ~50mm up, the bottom rows see the floor from
  ~121mm outward and will read it as a return. That has to be calibrated out
  in firmware — and once it is, those same rows *are* the cliff detector.
- Vendor listings advertise "60Hz", which is the **4×4** rate. At 8×8 it is
  **15Hz**. Do not size the e-stop reaction budget on the marketing number.

If the two wide sensors leave a practical gap, the four spare ports take
VL53L1X spot sensors at the corners with no PCB change — the reason the ports
were made generic in the first place.

⚠️ **Sourcing note:** RoboticsBD has two "VL53L1X" listings. `RBD-3912`
(BDT 840, 30 in stock) is the correct, clean VL53L1X entry. `RBD-3099` names
the VL53L1X in its title but describes a **VL53L0X** in the body, mixes 2m and
4m range, and is out of stock — do not order from it.

### What it actually costs the board

| Added | Count |
|---|---|
| 6-pin sensor ports | **2**, both populated |
| I2C pull-ups | 2 resistors |
| Cable series resistors (`SDA`/`SCL`/`XSHUT`/`INT`, per port + OLED) | 10 resistors |
| `TOF_INT` pull-up | 1 resistor |
| 3.3V sensor LDO + caps | 1 IC + 2 caps |
| **New ICs total** | **1** |

*(Was six ports; cut to two on 2026-08-29. The bumper connector and its four
debounce passives came off this list when the bumper was dropped.)*

No new power domain, no high-speed signalling, no analog front end. Next to
the **19V/65W boost stage** — high current, thermal, EMI, layout-critical —
this subsystem is the easy part of the board.

### The one real design risk: I2C cable length

The board sits at the **rear** (X −135…−45) and the near-field sensors sit on
the **front edge**. That is a **~280mm I2C run** — well past what I2C is
comfortable with, and a direct consequence of the rear board position chosen
for motor-cable length and CG. Rules:

1. **100kHz standard mode**, not 400kHz fast mode.
2. **2.2kΩ pull-ups**, not the usual 4.7kΩ — faster edges against the cable
   capacitance. **Drawn as `R21`/`R22` on the sensors sheet, 2026-08-30**, and
   pulled up to `+3V3_MCU` rather than `+3V3_SENS` so a tripped sensor-rail
   fuse leaves the bus defined instead of floating into the MCU.
3. **GND between SDA and SCL** in the cable (ribbon or twisted pair).
4. If it still proves marginal on the real board, the escalation is a
   **P82B715 I2C bus extender** — one more IC. Do not design it in
   speculatively; prove the need first.

### I2C address assignment

Every VL53Lxx ships at the same default address (0x29), so three on one bus
**must** be brought up one at a time: hold all XSHUT low, release one, assign
it a new address, repeat. That is 1 GPIO per sensor — up to 6 GPIOs, already
in the port definition above. STM32F411 has them to spare. A TCA9548A mux is
the alternative, but it is a whole extra IC for no benefit at this count.

### Firmware cost — where the real work is, not the schematic

| Task | Effort |
|---|---|
| I2C driver + 3-sensor XSHUT address assignment at boot | moderate |
| VL53L5CX **84KB blob** uploaded per sensor at every power-up — ~8s each at 100kHz | moderate; ST ships the ULD driver |
| Floor-plane calibration for the lower zone rows (this is also what makes them the cliff detector) | moderate |
| E-stop state machine | ~100 lines, and the valuable part |

The ULD API needs >90KB of flash — once, not per sensor. STM32F411 has 512KB,
so this is comfortable. The e-stop state machine is the part worth thinking
about carefully: it is small, but it is the only thing standing between a hung
mini PC and a 4.3kg robot that keeps driving.

### Sourcing — flagged risk

**Resolved 2026-08-28 — all three parts are locally stocked**, at RoboticsBD
(Uttara, Dhaka), the same supplier as the hex couplings:

| Part | Price | Stock | Listing |
|---|---|---|---|
| VL53L5CX ("VL53L5X V2") | BDT 2,250 | 7 | `RBD-3100` |
| VL53L1X | BDT 840 | 30 | `RBD-3912` |
| VL53L0X | BDT 450 | — | `RBD-554` |

No import needed. The generic ports remain the right design anyway — they are
now insurance against a stock-out rather than against a sourcing gap.

---

## Motor connector pinout (2026-08-28, from Yahboom MD520 product page)

Real motor being sourced: [Yahboom MD520](https://category.yahboom.net/products/md520)
(JGB37-520-family, encoder + gearbox). 6-pin connector:

| Pin | Signal |
|---|---|
| 1 | Motor power + |
| 2 | Motor power − |
| 3 | Encoder signal − (GND) |
| 4 | Encoder signal + (3.3V) |
| 5 | Encoder B phase |
| 6 | Encoder A phase |

Relevant to the `Motor_Socket` connector footprint already on the
lgdxrobot2 reference board (`LGDXRobot2_Library:Motor_Socket` ×4, see
above) — confirm its pinout matches this before reusing the footprint
as-is.

## Power architecture — decided 2026-08-29

The mini PC's input is confirmed **19V / 3.42A (65W), 5.5 × 2.5mm barrel jack**,
so the boost stage stays. The pack is a 4S LiFePO₄ of four 32140 cells.
⚠️ **The existing set is under test** — it was chronically undercharged at
13V rather than 14.6V, which is not permanent damage, so it may not need
replacing (see [battery-plan.md](battery-plan.md)).

```
4S LiFePO4  10.0-14.6V, 15.5Ah, 198Wh
     |
   [BMS]  4S 100A with balance
     |
     +--> [main switch + fuse + precharge]
             |
             +--> MOTORS ------------- raw pack, through the RELAY
             |
             +--> [BOOST 19V] -------- Mini PC, barrel jack 5.5 x 2.5
             |
             +--> [BUCK 5V] ---------- LiDAR, logic
                      |
                      +--> [3.3V LDO]  MCU, IMU, ToF sensors
```

### Motors run off the raw pack — deliberately not regulated

The pack swings 10.0–14.6V against a 12V motor rating, which looks like it
wants a regulator. It does not. **The encoders and the PID loop already close
around speed**, so when the pack sags the controller simply raises PWM. Adding
a 60W regulator would buy nothing and cost efficiency, heat and board area.
Both v1 and lgdxrobot2 run their motors this way.

### The boost stage — plain boost, and off-board

**A plain boost is enough.** The pack range 10.0–14.6V is *always* below 19V,
so it never has to buck. No buck-boost, which is simpler and more efficient.

| Efficiency | Input power | Input current at 14.6 / 12.8 / **10.0V** | Dissipates |
|---|---|---|---|
| 85% | 76.5 W | 5.24 / 5.97 / **7.65 A** | 11.5 W |
| 90% | 72.2 W | 4.95 / 5.64 / **7.22 A** | 7.2 W |
| 93% | 69.9 W | 4.79 / 5.46 / **6.99 A** | 4.9 W |

**Size the module for ≥8A input and ≥100W, not for "65W".** The worst case is
at the *bottom* of the pack, not the top — when the battery is nearly flat the
boost pulls its hardest.

⚠️ **Buying note.** The cheap "150W boost" modules built on XL6009 or SX1308
are rated optimistically and will not hold 7A input. Look for a big toroidal
inductor and a real heatsink; expect something around 65 × 50 × 25mm or
larger. **The CAD's 65 × 35 × 25mm envelope was a guess and will probably have
to grow** — measure the module before the plate is cut.

**Off-board, not on the custom PCB.** Answering open question 3:

- 65W of switching next to two motor drivers and an MCU on a 90 × 60mm board
  is a thermal and EMI problem, and this board's stated goal is *stable*.
- A module that burns out is a cheap replacement; a PCB that burns out is not.
- v1's board died. Not repeating that pattern with a 65W stage on it.

### The relay is the e-stop — confirmed from the reference schematic

`Board.kicad_sch` labels it **"E-STOP Indicator / Relay"**. That closes open
question 4: keep it, and it is the hardware end of the near-field stop chain:

```
ToF / bumper  ->  STM32  ->  relay  ->  motor power cut
                  (no Linux, no USB, no Nav2 in the path)
```

**The relay must cut the motors only, never the computer.** A stop that also
kills the mini PC destroys the log of why it stopped, and it turns every
false trigger into a full reboot. The e-stop protects people from the wheels,
not the robot from itself.

### Power budget

| Load | Typical | Peak |
|---|---|---|
| Mini PC | 30 W | 65 W |
| 4 motors | 14.4 W | 57.6 W (turning) |
| LiDAR + camera | 4.5 W | 4.5 W |
| Board + sensors | 3 W | 3 W |
| **Total** | **52 W** | **130 W** |
| Pack current | 4.1 A | 10.2 A |
| **Endurance on 198 Wh** | **≈ 3.8 h** | |

Well inside the BMS's 100A and the cells' 45A each. **The actual requirement is
30 A** — motors plus the 19 V boost reach 19.2 A in a four-wheel stall at the
10.0 V cutoff, so 30 A is the floor and the specified 100 A part clears it with
room to spare. See [battery-plan.md](battery-plan.md) §৪.

### Thermal — the open frame is what saves it

About **47 W** ends up as heat inside the chassis volume (the motors' own
losses are outside it). In a sealed box that would be a serious problem. This
chassis is **three plates on standoffs with no side panels**, so it is
essentially an open frame and convection handles it.

Two things still need watching:

1. **The boost module dissipates 7–11 W in a small package.** It needs its own
   heatsink and must not sit flat against the acrylic — PMMA softens at
   85–100 °C. The docs already carry this rule; this is the part it was
   written for.
2. **Check where the SER5 Pro's fan draws and exhausts.** It sits on the PC
   plate with the top plate 26mm above it. If it vents downward or upward
   rather than out of the back, one of those plates is in the way.

### Charging — the gap nobody had raised

There is no charge port, no charger, and nothing in the BOM. **A robot that
cannot be charged is not finished.**

| | |
|---|---|
| Charger | **14.6V CC/CV, LiFePO₄** — not a Li-ion charger, the chemistry differs |
| Current | BMS allows 8A; **3A (0.2C) is the long-life rate** |
| Time from empty | 5.2 h at 3A · 3.1 h at 5A · 1.9 h at 8A |
| Connector | **XT60.** A 5.5 × 2.5 DC jack cannot carry 8A |
| Port location | **TBD** — the rear, beside the mini PC's ports, is the obvious place, but the chassis has no side panels to panel-mount into. Needs a small bracket or a pigtail |
| Charge while running? | Depends on whether the BMS is common-port or separate-port. **Check the BMS on hand** |

### Switch, inrush and fuse — answered 2026-08-31

All three were open on 2026-08-29. Full wiring diagram in
[battery-plan.md](battery-plan.md) §৫.

1. **Main switch — a precharge resistor across it.** The boost plus the mini
   PC draw a large inrush at switch-on, and a plain toggle without precharge
   arcs and eventually welds shut. The board's *own* switch is separate and
   already fixed: the `LTC2954ITS8-2` soft power controller.
2. **Fuses — three, not one, and larger than this section guessed.** The pack
   is split at its own terminals, one branch per load: **30 A main**, then
   **20 A** to the control board and **10 A** to the 19 V boost. The 10.2 A in
   the budget above is the *typical* peak — a four-wheel stall at the 10.0 V
   cutoff reaches **19.2 A**, so a single 15 A fuse would have blown on a
   stall. These are pack-side and are distinct from the board's own polyfuses.
3. **Reverse polarity — on the board, not left to the BMS.** `Q3`, a low-side
   NMOS, opens the ground path if the pack goes on backwards, with a gate
   zener because the pack alone drives `Vgs` to 14.6 V. **The FET part itself
   is still TBD** — see [board-design.md](board-design.md) → *BOM by block*.

## Open questions for the circuit discussion

1. ~~Motor driver~~ — **decided 2026-08-29: DRV8874 ×4.** The *current*
   concern went away with mecanum (1.0A per motor, not 2.8A). The *voltage*
   one did not: TB6612FNG's absolute maximum VM is 15.0V and this pack hits
   14.6V, so it is replaced.

   **The board is a custom PCB, so the driver comes from the assembly house's
   parts library (LCSC/JLCPCB), not from a local shop.** Local stock only
   matters for modules and passives. That widens the choice considerably.

   | Part | V max | Current | Package | Control pins ×4 motors |
   |---|---|---|---|---|
   | ~~TB6612FNG~~ | **15V** | 1.2A cont | SSOP-24 | 13 |
   | **DRV8871 ×4** | **45V** | 3.6A peak | SOIC-8 PowerPAD | **8** |
   | TB67H420FTG ×2 | 47V | 1.7A/ch dual | VQFN-48 | 12 |
   | BTS7960 module ×4 | 43V | 43A | module, ~50×50mm | 16 |

   **DRV8874 ×4 is the choice** (DRV8871 was the first pick on 2026-08-29
   and is now the fallback). Both clear the voltage problem; the decider is
   **timer channels**. STM32F411 has exactly five encoder-capable timers
   (TIM1–TIM5), and four encoders take four of them. An IN1/IN2 part like the
   DRV8871 then needs **eight** PWM channels, which only fit by scattering
   them across TIM1 + TIM9 + TIM10 + TIM11 — four unsynchronised PWM phases,
   with TIM10/TIM11 forced onto PB8/PB9, the default I2C1 pins. DRV8874's
   `PMODE` pin selects **PH/EN** — one PWM plus one direction GPIO per motor —
   so all four PWMs come from **TIM1 alone** and TIM9/10/11 stay free.

   DRV8874 also brings **`IPROPI`**, an analog per-motor current output into
   the ADC: stall detection in firmware, per-wheel torque telemetry, and a
   measured check on the chassis torque calculation once the robot moves.
   Both parts have a hardware current limit set by one resistor — protection
   the TB6612FNG never had. Full reasoning: [board-design.md](board-design.md).

   TB67H420FTG is only 1.7A per channel in dual mode and comes in a VQFN-48
   that cannot be hand-soldered — worse on both counts. BTS7960 is stocked in
   Bangladesh at ~BDT 500 and is indestructible, but four 50×50mm modules is
   not an integrated board. **Avoid L298N**: 46V but ~2V of drop, so ~2W
   wasted as heat per channel.
2. ~~INA226 vs ADC divider~~ — **decided 2026-08-29: fit both.** The two ToF
   sensors already put an I2C bus on the board, so the INA226 is one more
   address on a bus that exists — near-free, and it gives real battery
   voltage, current and power for the dashboard. Keep the raw ADC divider as
   the dumb fallback for when I2C hangs.
3. ~~Where the 19V stage lives~~ — **decided 2026-08-29: a separate module,
   off-board.** See *Power architecture* above. It is a plain boost, not a
   buck-boost, because the pack never exceeds 19V.
4. ~~The relay's purpose~~ — **answered 2026-08-29.** `Board.kicad_sch` labels
   it "E-STOP Indicator / Relay". Keep it; it is the hardware end of the ToF
   and bumper stop chain, and it cuts motors only, never the computer.
5. ~~Near-field sensing~~ — **decided 2026-08-28**: 2× VL53L5CX, front centre
   and rear centre, on the STM32. See the subsystem section above.
6. ~~Cliff sensors~~ — **absorbed**: the two VL53L5CX see the floor in their
   lower zone rows. Needs firmware calibration, not extra hardware.
7. **Charging.** No charge port, no charger, nothing in the BOM. Needs a
   14.6V CC/CV LiFePO₄ charger, an XT60 port, and a decision on where the port
   physically lives given the chassis has no side panels.
8. ~~Main switch and inrush~~ — **answered 2026-08-29 from the Yahboom
   board.** A plain toggle carrying the boost + mini-PC inrush will arc and
   eventually weld. YB-ERF01 solves it with a **self-locking soft switch**:
   momentary button → OR gate → NMOS → PMOS latch on the main rail, with the
   button LED driven from a GPIO so firmware can also power the robot down.
   Copy that topology — and the part that implements it is fixed:
   **`LTC2954ITS8-2`** (2026-08-30). **The pack-side fuse rating was answered
   on 2026-08-31** — 30 A main, 20 A to the board, 10 A to the boost; see
   *Switch, inrush and fuse* above. Still open: whether the pack vendor
   supplies its own soft-start.
9. ~~Is the bumper mechanism worth building?~~ — **moot for now, 2026-08-29.**
   The pins went to devices that exist, so there is nothing to build against.
   The argument for it still stands and is worth keeping: it is the only sensor
   that catches what defeats all the others — glass, matte black surfaces, thin
   wires (IR ToF passes through glass and is swallowed by black; stereo needs
   texture). If it is ever wanted, it costs `PA15` — the last spare pin — and a
   real mechanical sub-assembly.
