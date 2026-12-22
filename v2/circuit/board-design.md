# Control Board — Design

The working design for OrbiBot v2's custom control board. `components.md` (in
this folder) holds the part-by-part status table; **this file holds the
architecture** — how the blocks fit together, why, and what each one costs in
MCU pins.

Three reference boards feed into this, each used differently:

| Reference | Used for |
|---|---|
| `assets/lgdxrobot2-design/Board` | The starting schematic — STM32F411, motor sockets, relay, IMU |
| `assets/yahboom-ros-robot-controller` | **The same class of board, fully documented** — 4× single H-bridge, protection topology, soft power switch, and a real fault case |
| `assets/orbibot-legacy` | v1. Ran a Yahboom ROSMaster board. **It died.** |

---

## Schematic — build state

The KiCad project is `orbibot-controller.kicad_pro`: an A3 root sheet and four
hierarchical sheets. **All four are built.** Re-derive this table with the
three commands below rather than trusting it — but it was true at the last
commit.

| Sheet | State | Holds |
|---|---|---|
| `mcu.kicad_sch` | **built** | STM32F446RET6, all 44 signal nets, 25 MHz crystal, decoupling, `NRST`/`BOOT0` buttons, USB-C + USBLC6, heartbeat LED, SWD and spare-pin headers |
| `motors.kicad_sch` | **built** | 4× DRV8874 in PH/EN mode with their strapping, `IPROPI` filters and motor ports |
| `sensors.kicad_sch` | **built** | BMI088 on SPI2 with `PS` grounded for SPI and both `SDO` pins tied to `IMU_MISO`, 2× 6-pin ToF port, OLED port, I2C pull-ups, buzzer + driver, e-stop relay + driver + flyback |
| `power.kicad_sch` | **built** | Pack input + TVS + low-side reverse-polarity NMOS, LTC2954 soft power switch driving a PMOS path, INA226 + Kelvin shunt, battery divider, LM61460 5 V buck, both 3V3 LDOs with `+3V3_SENS` fused, 5 V host output, rail LEDs, 5 test points |

### Three checks, all green

```
python circuit/validate-pinmap.py     # 44 assignments valid against ST's pin data
python circuit/validate-schematic.py  # schematic labels == pin-map signals
kicad-cli sch erc --severity-all circuit/orbibot-controller.kicad_sch
```

**ERC: 0 errors, 1 warning — 2026-08-30.** The schematic is electrically
complete. It went 21 → 9 → 0 as the sensors and then the power sheet closed
their halves of the design.

The one remaining warning is a **known false positive, and it should stay**:

| Rule | What it says | Why it is not a defect |
|---|---|---|
| `pin_to_pin` | `U1` pin 28 (`PB2`, bidirectional) shares a net with `#FLG01` (power output) | `PB2` **is** `BOOT1` and the F446 requires it tied low. The "power output" is the `PWR_FLAG` on `GND`. KiCad flags any bidirectional pin sharing a net with a power output; tying `BOOT1` to ground is the correct and only design. Do not "fix" this by lifting `PB2` |

`kicad-cli sch erc` returns exit code 0 and the netlist exports clean:
**176 components, no duplicate references.** (172 until 2026-09-01, when the IMU change dropped the ICM20948's `REGOUT` capacitor; 176 from 2026-09-02, when the e-stop port added five.)

**Footprints are assigned — 176 of 176; the set closed 2026-09-03.** Every
name resolves, against the installed KiCad 10 libraries or against this
project's own `circuit/orbibot.pretty/`. `K1` was the last blank, and its land
is now authored from Fujitsu's drawing. Footprints do not participate in
ERC, so the result above is unchanged by this pass. See
[footprints.md](footprints.md).

### Next session starts here

1. ~~Sensors sheet~~ — **done 2026-08-30.**
2. ~~Power sheet~~ — **done 2026-08-30.** Schematic complete, 0 ERC errors.
3. ~~Footprints~~ — **applied 2026-08-31**, 175 of 176, mapping and reasoning
   in **[footprints.md](footprints.md)**. The `LM61460`'s VQFN-HR-14 land
   pattern was authored from TI's own drawing into `circuit/orbibot.pretty/`,
   a new project footprint library, and so was the **DRV8874's** — the deferred
   paste-aperture check failed, because none of KiCad's nine
   `HTSSOP-16-1EP_4.4x5mm` variants is this part's `PWP0016J` land pattern.
   ~~`K1`'s footprint~~ — **authored 2026-09-03, slots cut 2026-09-05.** No
   MCP tool can emit a slotted hole, so the four contact holes were finished by
   hand in KiCad's footprint editor — see [footprints.md](footprints.md).
4. **PCB layout**. The outline is no longer part of its output — it was
   decided on 2026-09-03 as **120 × 90 mm**, see
   [board-outline.md](board-outline.md). **Net classes are already in place**
   — eight of them, sized from IPC-2221 and applied to the project file on
   2026-08-31; see **[layout-rules.md](layout-rules.md)**, which also carries
   the via counts and the per-net routing rules. The one decision still open
   there is **1 oz vs 2 oz outer copper**, and it matters: at 1 oz the 12 A
   rail needs 6.11 mm of width, at 2 oz it needs 3.05 mm.

⚠️ **One cosmetic defect is outstanding**, on the *motors* sheet, not the two
new ones: `check_schematic_overlaps` reports the four encoder series-resistor
pairs (`R7`/`R8`, `R10`/`R11`, `R13`/`R14`, `R16`/`R17`) sitting 5.08 mm apart
when a vertical `Device:R` is 7.62 mm tall, so each pair visibly intersects.
**Electrically correct** — the netlist is validated — purely a drawing problem.
Fixing it means moving a resistor *and* re-placing its two pin-anchored labels,
so it is a deliberate small cleanup, not a quick nudge.

**Read [*Cross-sheet connection*](#cross-sheet-connection--global-labels-not-sheet-pins)
before touching any sheet** — it records the KiCad traps that cost real time on
all four.

---

## Device inventory — settled before any pin is assigned

> **Rule: a pin exists on this board because a named device needs it.**
> Not because something might one day be plugged in.

Yahboom's board carries four PWM servo headers, a serial-bus servo interface,
an OLED port, CAN, an SBUS receiver input, an RGB header and a Type-C power
output — because it is a **product sold to many customers who each attach
something different**. OrbiBot is one robot with a known parts list. Every port
it does not need is a connector that cannot short, a stub that cannot ring, and
a pin that stays free.

### 1 · Electrically connected to this board

| Device | Qty | Interface | MCU pins |
|---|---|---|---|
| JGB37-520 gearmotor | 4 | 2 power wires, through the driver | — |
| Hall encoder (inside the motor) | 4 | A/B quadrature, `+3V3_SENS`, GND | **8** |
| DRV8874 driver | 4 | PWM + DIR each, `nFAULT` wired-OR, `IPROPI` to ADC | **13** |
| VL53L5CX ToF | 2 | shared I2C + XSHUT + INT each | **6** |
| BMI088 IMU | 1 | SPI2 + 2× CS + INT | **6** |
| INA226 power monitor | 1 | on the same I2C — no extra pins | 0 |
| E-stop relay | 1 | GPIO | **1** |
| Buzzer | 1 | GPIO | **1** |
| Battery divider | 1 | ADC | **1** |
| Soft power switch | 1 | button sense + button LED | **2** |
| Heartbeat LED | 1 | GPIO | **1** |
| USB link to the mini PC | 1 | USB OTG FS, native | **2** |
| SWD header | 1 | — | **2** |
| **0.96" OLED status display** | 1 | **shares the same I2C bus** — one more address | **0** |
| **Debug UART header** | 1 | USART TX/RX | **2** |
| | | **Total** | **44** |

The last two were confirmed on 2026-08-29. The OLED is close to free in pins —
it joins the I2C bus the ToF sensors already put on the board — and earns its
connector by showing IP address, battery percentage, mode and error code
without opening a laptop while the robot is moving. The debug UART matters
because USB is carrying the protocol to the mini PC, so it is the only way to
get log output off the board while that link is busy.

### 2 · On the mini PC — this board has no part in them

**Both confirmed by the maintainer, 2026-08-29.**

| Device | Why it is not our problem |
|---|---|
| RealSense D435 | USB 3 to the mini PC, **bus-powered by it**. No wire reaches this PCB |
| RPLIDAR A1 — *data* | **USB to the mini PC** through its own adapter |

Neither appears in this board's pin budget, its connector list or its BOM.
The board's only relationship with them is the 5 V question below.

### 3 · Power only, no signal

| Device | From |
|---|---|
| RPLIDAR A1 — *power* | **The mini PC's USB, same cable as its data — decided 2026-08-29.** One cable instead of two, and no ground loop: powering it from this board while its data ground returns through USB would give it two ground paths. The SER5 Pro's USB 3 ports supply 900 mA against the A1's ~500 mA. **The A1 leaves this board's BOM entirely** |
| Beelink SER5 Pro | **19 V from the off-board boost**, straight from the pack. Never touches this PCB |
| Charger | Off-board, into the pack |

**Consequence for the 5 V rail:** it loses its largest load. What remains is
the two 3.3 V LDOs (~0.35 A), the buzzer (0.03 A) and the OLED (~0.02 A) —
**about 0.4 A, down from 1.0 A**. A 1 A buck would suffice for the logic alone;
smaller, cooler and cheaper. (The relay coil used to be counted here at 0.07 A.
It is not on this rail any more — an automotive relay big enough to break
12 A DC has a 12 V coil, so it runs off `VM_RAW`.) The A1's 2.5 W moves
inside the mini PC's 65 W envelope rather than sitting beside it.

### 4 · Deliberately absent — what Yahboom has and we delete

| Their feature | Cost on their board | Why we drop it |
|---|---|---|
| 4× PWM servo headers | 4 pins, 4 resistors, 2 connectors | **No servos on this robot** |
| Serial-bus servo | 2 pins, 74HC126 + inverter, a fuse, **and the entire 6.8 V rail** | Same |
| OLED display port | 2 pins, connector, pull-ups | The mini PC has a display output. A status screen is the dashboard's job |
| CAN transceiver | 2 pins, SN65HVD230, 120 Ω, connector | v1 had it and could never use it — pin conflicts with USB and motors |
| SBUS receiver | 1 pin, inverter transistor, connector | This is not an RC vehicle |
| RGB light header | 1 pin, resistor, connector | Decoration |
| Type-C PD output | IP2723T, power FET, connector | Our mini PC takes 19 V from the pack, not 5 V from the board |
| Micro-USB + CH340N bridge | 2 pins, an IC on the 3.3 V rail | **F411 has native USB** |
| 6.8 V rail (MP2225) | A whole buck converter | Existed only for the servos |

**Removed: ~12 MCU pins, ~8 ICs, ~8 connectors, and one complete power rail.**

Each of those connectors was also a way into the board. Yahboom's own fault
case is a *connector* fault. Fewer ports is not only fewer pins — on a board
whose stated goal is **stable**, it is fewer ways to fail.

### 5 · Deferred, with pins reserved only if they are free

| | Status |
|---|---|
| Bumper microswitches ×2 | **Gone — the condition fired.** The rule was *reserve 2 pins only from the spare pool; if the count is tight, they go*. The count came out tight: 44 of 47 usable pins. See [pin-map.md](pin-map.md) |
| Spare sensor ports | See below |

### 6 · How many sensor ports? — 6 was too many

The earlier plan was **six** generic ToF ports with two populated. That is the
same "someone might attach something" reasoning this section rejects, and it is
expensive: six ports need **12 pins** (XSHUT + INT each) for hardware that does
not exist. It is the single largest speculative block in the budget.

| Ports | Pins | Verdict |
|---|---|---|
| 6 (2 populated) | 12 | ❌ Reserves 8 pins for hardware that does not exist |
| 4 (2 populated, 2 spare) | 8 | ❌ Was the choice until the OLED, the debug UART and the bumper claimed the margin |
| **2 — exactly what exists** | **4** | ✅ **Decided 2026-08-29** |

**Decision: two ports, both populated.** Six went to four when the speculative
half was questioned; four went to two when three *real* devices were confirmed
on the same day and the margin had to pay for them.

That is the principle working correctly rather than a retreat — **real devices
outrank hypothetical ones for the same pins.** The honest cost: adding the
corner VL53L1X sensors later means a board respin. The two ToF sensors that
exist are the ones the design carries.

---

## ⚠️ The rule this board is built around

**Yahboom's YB-ERF01 V3.0 has one 3.3V rail, from one AMS1117 LDO, feeding:**

```
MCU · IMU · CAN · CH340N USB bridge · SWD · I2C pull-ups
     · and the VCC of all four encoder cables
```

A single short anywhere on that rail produces three symptoms at once — the LDO
cooks, USB never enumerates, and the encoders go silent — and the board is dead
until it is found. Their own troubleshooting guide names the most likely cause:
**a motor connector plugged in backwards swaps VCC and GND, and shorts the 3.3V
rail through the encoder module.**

That is a cable fault, outside the board, killing the MCU.

> ### Rule: anything that leaves the board on a cable gets its own rail.

| Rail | Feeds | Why |
|---|---|---|
| **+3V3_MCU** | MCU, IMU, USB, SWD | Never leaves the PCB. Must survive anything. |
| **+3V3_SENS** | 6× sensor ports, 4× encoder VCC | Goes out on cables that can be reversed, pinched or shorted |

Separate LDO, separate decoupling, and a **resettable fuse on `+3V3_SENS`**.
A reversed motor plug then trips one fuse instead of killing the robot — and
the MCU stays alive to *report* it, which is the whole point.

This extends the rule already in `components.md` ("do not hang the ToF sensors
off the BlackPill's AMS1117") from the sensors to the encoders. Yahboom's fault
case is the evidence it was written for.

---

## Block diagram

Net names are the ones actually on the schematic, so this reads directly
against `power.kicad_sch`.

```
 PACK 10.0-14.6V --J12--+-- D4 TVS --+-- Q3 low-side NMOS (reverse protect)
   4S1P LiFePO4         |            |      = board GND
                        |          C37 470uF
                     VBAT_P
                        |
                  Q4 PMOS path <--- U8 LTC2954-2  <--- power button J13
                        |            (EN, INT, KILL)      |
                     VM_SW           PWR_INT / PWR_KILL <-+--> MCU
                        |
                  R44 1mR shunt --> U9 INA226 (I2C 0x40)
                        |
                     VM_RAW ---------+-------------------+---------------+
                        |            |                   |               |
              K1 relay (e-stop)  U10 LM61460         R47/R48         D6 rail LED
                        |        5V buck 6A          divider            + TP1
                       VM            |                  |
                        |          +5V --+-- F6 -- J14 5V host out (Pi 5)
   +-- F1 -- U3 DRV8874 -- M1        |    +-- D7 rail LED + TP2
   +-- F2 -- U4 DRV8874 -- M2        |    +-- buzzer, power-button LED
   +-- F3 -- U5 DRV8874 -- M3        |
   +-- F4 -- U6 DRV8874 -- M4    +---+---+
                                 |       |
                        U11 TLV1117  U12 TLV1117
                                 |       |
                          +3V3_MCU   +3V3_SENS -- F5 polyfuse
                                 |       |
                     MCU, IMU,   |       2x ToF port, OLED port,
                     INA226, USB, SWD    4x encoder VCC

 OFF-BOARD:  pack --> [BOOST 19V, >=100W] --> mini PC   (never touches this PCB)
             RPLIDAR A1 and RealSense D435 --> mini PC USB, bus-powered by it
```

---

## Motor drive — DRV8874, in PH/EN mode

`components.md` open question 1 picked DRV8871 on voltage grounds. **The part
changes to DRV8874; the reasoning that rejected the TB6612FNG is unchanged.**

| | TB6612FNG | DRV8871 | **DRV8874** |
|---|---|---|---|
| V max | **15 V** ✗ | 45 V | **37 V** ✓ |
| Current | 1.2 A cont | 3.6 A pk | **6 A pk** |
| Control | PWM+IN1+IN2 | IN1/IN2 | **PH/EN selectable** |
| **Timer channels, ×4 motors** | 4 | **8** | **4** |
| MCU pins, ×4 motors | 13 | 8 | **8** |
| Current sense | none | limit only | **limit + IPROPI analog out** |
| Package | SSOP-24 | SOIC-8 | HTSSOP-16 PowerPAD |

**The deciding factor is timer channels, not pins.** STM32F411 has exactly five
encoder-capable timers (TIM1–TIM5) — there is no TIM6/7/8 on this part.

On an LQFP-64 F411 the four encoders have to be **TIM1 (PA8/PA9), TIM3, TIM4
and TIM5** — TIM2 and TIM5 both need PA0/PA1 for CH1/CH2, so only one of them
can be an encoder, and TIM1 is forced in to make four. That leaves:

| | Encoders | PWM needed | PWM left over | Verdict |
|---|---|---|---|---|
| DRV8871 (IN1/IN2) | TIM1,3,4,5 | **8** | TIM2(≤4) + TIM9(2) + TIM10(1) + TIM11(1) | **Only fits by using complementary outputs or PA11 — the exact traps v1 hit** |
| **DRV8874 (PH/EN)** | TIM1,3,4,5 | **4** | TIM2 alone covers it | **Fits with room** |

⚠️ **TIM1's four channels are PA8, PA9, PA10, PA11 — and PA11 is USB_DM.**
Four PWMs cannot come from TIM1 while the board also has USB. This is not a
theoretical clash: v1's board put M1's PWM on PA11 and the firmware notes
record that USB and motor 1 are mutually exclusive.

DRV8874's `PMODE` pin selects **PH/EN**: one PWM plus one direction GPIO per
motor. Four PWMs then fit on **TIM2 alone** (CH1/CH2/CH3/CH4 → PA5, PB3, PB10,
PA3), or on TIM9 CH1/CH2 + TIM10 + TIM11 if PB3 is to be kept clear. Either way
they are plain general-purpose PWM channels — **no advanced-timer complementary
outputs, no `BDTR`/`MOE` setup, no partial remaps.**

`IPROPI` is the bonus: an analog current output per motor into the ADC. **Real
per-wheel current** — stall detection in firmware, torque telemetry on the
dashboard, and a measured check on the whole torque calculation once the robot
actually moves.

37 V still covers a 4S Li-ion pack at 16.8 V with better than 2× margin, so the
lighter-battery option in `battery-pack-spec.md` stays open.

**Fallback if DRV8874 cannot be sourced:** DRV8871 ×4 with the tight timer map
above; or, for the build-from-local-modules path, BTS7960 ×4 — at the cost of
four 50 × 50 mm modules instead of an integrated board.

---

### DRV8874 configuration — every value from TI's datasheet (SLVSF66A)

The part is not in KiCad's library, so its symbol is authored in
`orbibot.kicad_sym` from the datasheet's own pin table rather than from memory.

| Setting | Value | Why |
|---|---|---|
| **`PMODE`** | **tied to GND** | Datasheet Table 2: `PMODE` = logic low latches **PH/EN mode**. Logic high would give PWM mode and cost four more timer channels — the whole reason this part was chosen |
| **`IMODE`** | **tied to GND** | Table 6 Quad-Level 1: fixed off-time current regulation, automatic retry, and **`nFAULT` on overcurrent only**. Quad-Level 2 also asserts `nFAULT` during ordinary current chopping, which would make a wired-OR fault line chatter whenever a wheel worked hard. `IPROPI` already reports per-motor load, so `nFAULT` is kept for genuine faults |
| **`R_IPROPI`** | **1.5 kΩ** | Sets the ADC scale. With `A_IPROPI` = 450 µA/A: cruising 0.54 A → 0.37 V, turning 1.0 A → 0.68 V, stall 3.0 A → 2.03 V, ADC full scale at 4.9 A |
| **`V_REF`** | **2.37 V**, from 4.7 kΩ / 12 kΩ off `+3V3_MCU` | Sets the current limit. Datasheet Equation 3: `ITRIP × A_IPROPI = V_VREF / R_IPROPI` → **ITRIP ≈ 3.5 A**, just above the motors' 3 A stall. One divider feeds all four drivers |
| **`CPH`–`CPL`** | **22 nF**, X5R/X7R, VM-rated | Datasheet-specified charge-pump flying capacitor |
| **`VCP`–`VM`** | **100 nF**, X5R/X7R, 16 V | Datasheet-specified charge-pump reservoir |
| **`IPROPI`–GND** | **10 nF** | Datasheet's recommended transient filter, so switching spikes do not trip current regulation early |
| **`nFAULT`** | 10 kΩ pull-up to `+3V3_MCU` | Open-drain output; all four wired-OR onto one MCU pin |
| **`nSLEEP`** | driven by `MOT_nSLEEP` | Internal pulldown, so the outputs are Hi-Z until firmware enables them. This is the e-stop's fast path |

**PH/EN truth table (datasheet Table 3), worth knowing before firmware:**

| `nSLEEP` | `EN` | `PH` | Result |
|---|---|---|---|
| 0 | X | X | Sleep, H-bridge Hi-Z |
| 1 | **0** | X | **Brake — low-side slow decay**, not coast |
| 1 | 1 | 0 | Reverse |
| 1 | 1 | 1 | Forward |

`EN` = 0 brakes rather than coasting, which is the behaviour a wheeled robot
wants when PWM goes to zero.

---

## MCU pin budget

Taken straight from the device inventory above — **42 pins for devices that
exist**, nothing reserved for hypothetical ones.

> ⚠️ **Superseded by [pin-map.md](pin-map.md).** This table is the F411-era
> budget that led to the MCU choice, kept for the reasoning. The final count is
> **46 assigned, 1 spare** on an F446: PWM moved from TIM2 to TIM8, and the
> bumper came out. Where the two disagree, the pin map wins — it is the
> machine-validated one.

| Block | Pins | Notes |
|---|---|---|
| Motor PWM ×4 | 4 | TIM2 CH1–4 — *not* TIM1, whose CH4 is PA11/USB_DM |
| Motor DIR ×4 | 4 | plain GPIO |
| Motor nFAULT | 1 | four open-drain outputs wired-OR onto one pin |
| Motor `IPROPI` ×4 | 4 | ADC — per-wheel current |
| Encoders ×4 | 8 | TIM1/3/4/5 in encoder mode |
| IMU SPI2 + 2×CS + INT | 6 | BMI088 — separate accel and gyro dies, so two chip selects. Both reference boards used the ICM20948's single CS |
| I2C | 2 | 2 ToF + INA226 on one bus |
| ToF XSHUT ×2 + INT ×2 | 4 | the two sensors that exist |
| Relay (e-stop) | 1 | direct to MCU, never through an expander |
| Battery ADC | 1 | divider — the fallback for when I2C hangs |
| Buzzer | 1 | |
| Soft power switch | 2 | button sense + button LED |
| USB | 2 | **native on F411 — no CH340N needed** |
| SWD | 2 | |
| Heartbeat LED | 1 | PC13 |
| OLED status display | 0 | shares the I2C bus above |
| Debug UART | 2 | log output while USB carries the protocol |
| ~~Bumper ×2~~ | ~~2~~ | **dropped** — the margin did not survive the LQFP-64 count |
| **Total** | **44** | |

| Package | Usable GPIO | Verdict |
|---|---|---|
| BlackPill module | **31** | ❌ **15 short.** Not viable |
| **STM32F411RET6, LQFP-64** | **~50** | ✅ **~4 genuinely spare**, broken out to a header |

**The BlackPill is out** — fifteen pins short of devices that definitely exist,
not a marginal call. Trimming the sensor ports bought margin; it was never
going to save the module.

The remaining ~4 pins are **deliberately unallocated**. They are the answer to
the next thing that turns out to be needed, and they exist because six
speculative sensor ports were cut down to the two that are real.

**STM32F411RET6 in LQFP-64** it is, needing its own 25 MHz crystal, USB,
BOOT0/reset and LDO — everything the module used to provide. **This is what
Yahboom does** (STM32F103RCT6, LQFP-64) and what v1 therefore ran.

⚠️ **The remaining MCU question is F411 vs F446, not module vs chip** — same
LQFP-64 footprint, so it does not block drawing the schematic. See the timer
note below.

---

## ⚠️ Pin planning — the lesson from v1's firmware

v1 ran an STM32F103RCT6 on a board someone else had pinned. The firmware in
`assets/orbibot-legacy/src/orbibot_rosmaster_firmware` records what that cost.
**Every one of these is a pin-assignment problem, not a coding problem:**

| # | What v1 hit | Where |
|---|---|---|
| 1 | **PA11 is both TIM8_CH1 (M1 PWM) and USB_DM.** "USB only active during programming — no conflict during normal operation." In other words **USB and motor 1 could never both work**, so runtime comms went through USART1 + a CH340 bridge instead | `hardware-doc.md` → Pin Conflict Notes |
| 2 | **Encoder 1 needs PA15/PB3, which are JTAG pins.** Required `GPIO_PartialRemap1_TIM2` *and* disabling JTAG in firmware | `orbibot_config.h:372` |
| 3 | **M4's PWM runs on TIM1 `CH2N`/`CH3N` — complementary outputs.** Advanced-timer channels meant for dead-time bridge control, used as ordinary PWM. Needs `BDTR`/`MOE` configuration, and one motor behaves differently from the other three | `orbibot_config.h:361-366` |
| 4 | **Hardware I2C1 (PB6/PB7) collides with the TIM4 encoder.** The OLED had to fall back to **bit-banged software I2C** on PA2/PA3 — CPU time, no DMA, timing-fragile under FreeRTOS | `orbibot_config.h:429` |
| 5 | **Two different partial remaps** (`GPIO_PartialRemap_TIM1`, `GPIO_PartialRemap1_TIM2`) just to reach the pins. A wrong remap produces silence, not an error | `hal_gpio.c:12-16` |
| 6 | **The schematic and the firmware disagreed.** Schematic showed M2 on PA9/PA10; the working firmware used PB0/PB1. Resolved by reverse-engineering the code | `hardware-doc.md` → Pin Conflict Notes |
| 7 | **Nothing lines up.** M1→TIM2 enc/TIM8 PWM, M2→TIM4/TIM8, M3→TIM5/TIM1, M4→TIM3/TIM1 — and the connectors are labelled HAL1–HAL4 in yet another order | `orbibot_config.h:378-381` |

**The root cause of 1, 3 and 5 is one thing: eight PWM channels.** Driving
IN1/IN2 for four motors needs eight timer channels *on top of* four encoder
timers, and an F103 does not have that many convenient ones. Everything else —
the complementary outputs, the remaps, sacrificing USB — was the price of
squeezing them in.

**PH/EN halves it to four.** That is the single biggest reason the driver
choice matters, and it is worth more than the voltage margin.

### The F411 is a step *down* in timers — know this before committing

| | Encoder-capable timers |
|---|---|
| STM32F103RCT6 — **v1's chip** | TIM1–TIM5, **TIM8** = **6** |
| STM32F411 — the reference board's chip | TIM1–TIM5 = **5** (no TIM6/7/8) |
| **STM32F446RET6** — pin-compatible with F411RE in LQFP-64 | TIM1–TIM5, **TIM8** = **6** |

Four encoders take four of the five, and on LQFP-64 **TIM2 and TIM5 both need
PA0/PA1**, so only one of them can be an encoder — TIM1 is forced into the set.
It works, but there is exactly one spare timer.

**If the pin map turns out tight, `STM32F446RET6` is a drop-in on the same
footprint** — same LQFP-64, same core family, same toolchain, and it brings
TIM8 back. Worth pricing at LCSC alongside the F411 before the footprint is
placed, because after that it is a respin.

### Pin map

**Moved to [pin-map.md](pin-map.md)** and reworked for the F446, where TIM8
puts all four PWMs on one timer. The table below is the F411 version, kept
only to show what the F446 changed.

Provisional either way — **nothing is committed until CubeMX validates it**.

| Function | Pins | Peripheral |
|---|---|---|
| Encoder M1 | PA8, PA9 | TIM1 CH1/CH2 |
| Encoder M2 | PC6, PC7 | TIM3 CH1/CH2 |
| Encoder M3 | PB6, PB7 | TIM4 CH1/CH2 |
| Encoder M4 | PA0, PA1 | TIM5 CH1/CH2 |
| Motor PWM ×4 | PA5, PB3, PB10, PA3 | **TIM2 CH1–CH4** |
| Motor DIR ×4 | PC0, PC1, PC2, PC3 | GPIO |
| `IPROPI` current ×4 | PC4, PC5, PB0, PB1 | ADC1 |
| Battery divider | PA4 | ADC1_IN4 |
| IMU SPI2 + INT | PB12–PB15, PA10 | SPI2 |
| I2C — 2 ToF + INA226 + OLED | PB8, PB9 | I2C1 |
| Debug UART | PA2, PA15 | USART2 |
| USB to mini PC | PA11, PA12 | USB OTG FS |
| SWD | PA13, PA14 | — |
| Heartbeat LED | PC13 | GPIO |

**How this map avoids each of v1's seven problems:**

| v1's problem | Avoided by |
|---|---|
| 1 · PA11 shared with USB | PA11/PA12 are **USB only**. No motor function anywhere near them |
| 2 · JTAG pins for an encoder | Encoders use PA8/9, PC6/7, PB6/7, PA0/1 — **no JTAG pins**. PB3 carries a PWM output, where losing JTAG costs nothing and SWD still works |
| 3 · Complementary outputs | **Four PWMs, not eight.** TIM2's ordinary channels. `CH1N`/`CH2N`/`CH3N` never used |
| 4 · I2C1 vs TIM4 encoder | I2C1 remapped to **PB8/PB9**; TIM4's encoder keeps PB6/PB7. Real hardware I2C, DMA-capable — no bit-banging |
| 5 · Partial remaps | STM32F4 uses a per-pin `AFR` field, not F1-style global remaps. There is no remap to get wrong |
| 6 · Schematic ≠ firmware | **The `.ioc` file becomes the source of truth** — see below |
| 7 · Scrambled numbering | **M1–M4 fixed once**, and connector J1–J4, driver U1–U4, encoder timer and firmware index all carry the same number. Written into the schematic as net names |

### The rule that prevents problem 6 from ever happening again

> **Build the pin map in STM32CubeMX first. Draw the schematic from the `.ioc`.**

v1 inherited a board and had to discover its pinout by reading working
firmware. **We are drawing this board, so the pin map is an input, not a
finding.** CubeMX knows the exact package, the full alternate-function table
and has a conflict solver — it will refuse an assignment that cannot work,
at a point where changing it costs nothing.

Commit the `.ioc` to `circuit/` next to the KiCad project. When firmware
starts, it is generated from the same file the schematic was drawn from, so
they cannot disagree.

## Sourcing — checked at LCSC, 2026-08-29

The board is a custom PCB, so the active parts come from the assembly house's
library rather than a local shop.

| Part | LCSC | Qty | Unit | Line | Stock |
|---|---|---|---|---|---|
| **STM32F446RET6** | `C69336` | 1 | **$5.22** | $5.22 | in stock |
| **DRV8874PWPR** | `C1855818` | 4 | **$1.18** | **$4.71** | 9,859 |
| **USBLC6-2SC6** | `C7519` | 1 | **$0.09** | $0.09 | 42,930 |
| | | | **Key actives** | **≈ $10** | |

**All three confirmed in stock.** About $10 for the parts that decide the
board's character — the MCU, the four motor drivers and the USB protection.

### ~~Still to price~~ — priced and settled 2026-08-30

Checked against the JLCPCB parts database (780,423 parts, cached locally).

| Part | Outcome |
|---|---|
| 5 V synchronous buck | **`LM61460AANRJRR`**, LCSC `C2864505`, $1.87, 1,744 in stock |
| Pushbutton on/off controller | **`LTC2954ITS8-2`**, LCSC `C580656`, $6.91, 885 in stock |
| 3.3 V LDO ×2 | **`TLV1117-33IDCYR`**, LCSC `C37359`, $0.44 |
| Relay, ≥30 A DC | **`FBR53ND12-Y-HW-RW`** (Fujitsu), LCSC `C1222338`, $1.47, 7,800 in stock |
| Connectors, passives | Commodity |

**The controller was the contested one, and the answer was decided on merit.**
The earlier note here warned that the LTC2954 might be too expensive and named
Yahboom's six-passive discrete latch as the fallback. It *is* expensive —
**$6.91, more than the STM32 at $5.22, and an Extended-library part** — and the
fallback was offered. The maintainer's call: *choose the better module, not the
cheaper one.* So the one-IC design stands: debounce, latch and a forced-off
timer inside a single part, running directly off the 2.7–26.4 V pack rail.

`MAX16054`, the alternative the old note suggested, was **ruled out on its own
datasheet**: 2.7–5.5 V supply, so it cannot sit on a 14.6 V pack rail at all.
`LTC2951` is the same price with far worse stock.

**Why `LM61460` over the $0.45 `SY8205FCC`** — the same merit rule, and the
reasoning is worth keeping because it is a voltage-margin argument, not a
brand one:

| | SY8205FCC | **LM61460** |
|---|---|---|
| Price | $0.45 | $1.87 |
| Vin max | 30 V | **36 V** |
| Headroom over the SMAJ15A's **24.4 V clamp** | 5.6 V | **11.6 V** |
| Current | 5 A | **6 A** — 20% over the Pi 5's 5 A, not 100% of rating |
| Switching frequency | fixed 500 kHz | **adjustable 200 k–2.2 MHz** |

On a rail shared with four H-bridges, the margin above the TVS clamp is the
whole argument. TI's `TPS54560` was rejected on a different ground: at $1.06 it
is **asynchronous**, needing an external Schottky that burns ~2 W at 5 A.

**F446 versus F411 is settled by this table**: at $5.22 the F446RET6 costs
about a dollar more than an F411RET6 for 180 MHz instead of 100, and TIM8 —
which is what puts all four PWMs on one timer. On a board where the MCU is
$5 of a bill dominated by connectors and a 5 A inductor, taking the smaller
part to save a dollar would be a bad trade.

---

## Build and service — everything on the PCB

Stated by the maintainer, 2026-08-29: **minimise hand work in the electronics.**
No flying leads, no soldered-on wires, no external programmer for a routine
firmware update. Every connection is a connector, every control is a button,
and every rail has a test point.

### Firmware goes in over the same USB-C cable

STM32F411 has a **DFU bootloader in system memory, permanently, from the
factory**. With `BOOT0` pulled high at reset the chip enumerates as a USB DFU
device — so `dfu-util` or STM32CubeProgrammer flashes it **over the same USB-C
cable that carries the robot protocol**.

| On the board | Why |
|---|---|
| **`BOOT0` button** | Hold it, tap RESET, the board comes up in DFU |
| **`RESET` button** | Also the normal "restart the MCU" control |
| **SWD header** | Stays — for breakpoint debugging, not for flashing |

Yahboom fitted both buttons (S2 reset, S4 BOOT0) and they were right to.
**Routine updates need no ST-Link and no wires** — the cable is already
plugged in.

### USB-C, and what it needs to be a device

The host link is **USB-C**, working with either the mini PC or a Raspberry Pi.
F411's USB is Full Speed, which USB-C carries without any extra silicon:

| Part | Why |
|---|---|
| **2× 5.1 kΩ from CC1/CC2 to GND** | How a USB-C *device* announces itself. Without them the host never powers or enumerates the port |
| **USBLC6-2SC6** | One IC covering D+, D− and VBUS for ESD. Replaces three discrete TVS diodes |
| **`VBUS` sensed, never driven** | The board runs from the pack. VBUS goes to the MCU through a divider as a "host is connected" input **and nowhere else** — back-feeding 5 V into a host's port is how boards damage laptops |

### 5 V output — so the board can run a Raspberry Pi

The board must be able to power a Pi instead of the mini PC. That makes the
5 V rail the second-largest power stage on the board:

| Host | Needs |
|---|---|
| Raspberry Pi 5 | **5 V @ 5 A (25 W)** |
| Raspberry Pi 4B | 5 V @ 3 A (15 W) |
| Mini PC configuration | 5 V @ ~0.5 A — logic only |

**Sized for 5 A.** Two configurations, one board: with the mini PC the 19 V
boost feeds the PC and this rail only runs logic; with a Pi the boost is not
fitted at all and this rail is the whole compute supply.

⚠️ **Deliver it on its own connector, not through the Pi's GPIO header.**
The header's 5 V pins are not rated for 5 A each, and back-powering a Pi
through them bypasses its input protection. A dedicated 2-pin 5 A output with
thick copper is the safe route; a Pi 5 at full load wants doubled conductors.

⚠️ **This is the one place the "no high power on this board" rule bends.**
The 19 V/65 W boost stays off-board because it dissipates 7–11 W. A 12 V → 5 V
synchronous buck at 25 W dissipates about **2.2 W** — a 2.4:1 step-down is far
easier than a step-up, and 2.2 W is manageable next to an MCU with careful
layout. It is a real cost, taken deliberately, and it is part of why the power zone
gets the deeper half of the outline.

### As integrated as possible

| Function | Discrete way | **What we fit** |
|---|---|---|
| Soft power switch | Yahboom: button + OR gate + NMOS + PMOS + resistors, ~6 parts | **`LTC2954ITS8-2`** — debounce, latch and a forced-off timer in one IC. (`MAX16054` was the other candidate and is **ruled out**: 2.7–5.5 V supply, so it cannot sit on a 14.6 V pack rail) |
| 5 V rail | Controller + external FETs + catch diode | **Synchronous buck with the FETs inside** — 1 IC + 1 inductor |
| USB ESD | 3 discrete TVS | **USBLC6-2SC6** — 1 IC |
| Motor drive | H-bridge + shunt + comparator + limit circuit | **DRV8874** — sense, limit and protection integrated |
| Battery V / I / P | Shunt + op-amp + ADC | **INA226** |
| IMU | 3 separate sensors | **BMI088** (6-axis; magnetometer dropped — see *The IMU*) |

**Where discrete is still right, and why:**

| | |
|---|---|
| **Main reverse-polarity and inrush** | Integrated eFuses stop around 5 A. This rail carries **12 A continuous, 20 A peak**, so it stays a discrete NMOS plus TVS and bulk capacitance. Stated as a limit, not an oversight |
| **Two 3.3 V LDOs** | Deliberately *not* combined — splitting them is the whole point of the rail rule above |

### The IMU — BMI088, replacing an end-of-life part, 2026-09-01

Both reference boards and v1 all carry the **ICM-20948**, and **TDK has put it
end-of-life**. No stock number makes that safe: a board whose whole point is to
outlive v1's cannot be anchored to a part that becomes unbuyable. The schematic
was the cheapest place this decision would ever be made, so it was made there.

**The chosen part is the Bosch `BMI088`** — LCSC `C194919`, genuine Bosch,
well stocked, and **$10.08 against the ICM-20948's $18.81**: cheaper than the
part it replaces.

#### Why not the ICM-42688-P

It is the better sensor on paper — 2.8 mdps/√Hz against the BMI088's
0.014 °/s/√Hz, and it is the drone industry's default. It fails on
**availability of a genuine part**: the real TDK device is thin and expensive
at JLCPCB, while the well-stocked, cheap listing is a **Tokmas clone**. This
board already rejected an HXY clone for the 3.3 V LDO; accepting one for the
navigation sensor would be worse.

#### Why noise density is the wrong headline for this robot

Drone forums rank IMUs by noise because a drone closes an 8 kHz control loop on
raw gyro data. This robot does not. It yaws at about 1 rad/s and fuses the gyro
with wheel odometry in an EKF at 50 Hz, which **averages noise away**.

What actually shows up as Nav2 heading drift over a half-hour run is **gyro bias
moving with temperature** — and this board puts four H-bridges and a 6 A buck
in the same copper as the IMU. So the ranking for this design is temperature
stability and vibration robustness first, noise density last.

| | BMI088 |
|---|---|
| Gyro TCO | **±0.015 °/s/K** |
| Gyro ZRO | ±1 °/s over lifetime |
| Noise density | 0.014 °/s/√Hz |
| Range | −40…+85 °C |

Bosch names *"drone and robotics applications"* and mobile platforms as the
design target, and **vibration robustness is the headline feature** — it uses
**separate accelerometer and gyroscope dies**, which is exactly why it rejects
vibration. Mecanum rollers on a hard floor buzz continuously.

#### What it costs, and what it does not

**It costs one pin.** Two dies means two chip selects — `CSB1` for the
accelerometer, `CSB2` for the gyro — so the IMU goes from 5 pins to 6.
**`PC14`** takes the gyro select, leaving `PA15` and `PC15` spare. `PC14` was
chosen over `PA15` deliberately: it is an oscillator pin with weak drive and no
useful alternate functions, which is irrelevant for a chip select and would be
a waste of `PA15`'s capability. `J4`'s spare-header pin 2 loses its signal and
carries a no-connect.

**It costs no drawing work.** KiCad ships the Bosch LGA-16 footprint — its own
description cites the BMI088 datasheet, page 55 — so unlike every alternative
considered, neither a symbol nor a footprint had to be authored from scratch.

**It is 6-axis, and the magnetometer is dropped deliberately.** A magnetometer
sitting beside four motors and a steel chassis is not a heading reference
indoors; `robot_localization` runs `use_mag: false` for exactly this reason. If
one is ever wanted, it hangs off the existing I²C bus.

#### Three wiring details that are easy to get wrong

1. **`PS` must be grounded** to select SPI. Left floating or high, the part
   comes up in I²C and the bus does nothing.
2. **`SDO1` and `SDO2` both tie to `IMU_MISO`.** Each die has its own data
   output and tri-states it when its `CSB` is high, so they share the line —
   this is Bosch's own recommended wiring, not a shortcut.
3. **`INT1`/`INT2` belong to the accelerometer; `INT3`/`INT4` to the
   gyroscope** — the reverse of what the pin ordering suggests. `IMU_INT` takes
   **`INT3`, the gyro data-ready**, because the gyro is what the heading
   estimate rides on; the accelerometer is read in the same ISR at a matched
   ODR. The other three interrupts carry no-connects.

⚠️ **The symbol is authored into `orbibot.kicad_sym` rather than taken from
KiCad's library.** KiCad's stock `Sensor_Motion:BMI088` types both `SDO` pins
as plain outputs, so tying them together — the correct wiring — is an ERC
error. The project's copy types them **tri-state**, which is what the datasheet
describes, and names each pin with the die it belongs to so the `INT` mapping
above cannot be misread.

### The e-stop button — the one stop that does not trust firmware

**Added 2026-09-02.** The board had two e-stop stages and both of them ran
through the MCU: firmware pulls `nSLEEP` low, firmware opens the relay. A hung
main loop, a crashed task or a corrupt image disables both. For a robot that
drives itself around a room, that is the wrong failure mode, and it is the one
gap an independent review named.

`J15` takes a **latching mushroom button with two NC contacts**:

| Contact | Wired to | What it does |
|---|---|---|
| **A** — `ESTOP_A` → `ESTOP_B` | In series with the relay's gate drive, between `RELAY_EN` and `R36` | Opening it lets `R37` (100 k) pull `Q2`'s gate to ground. `Q2` turns off, the coil de-energises, the relay drops out and `VM` is cut from the motors. **No firmware runs in this path** |
| **B** — `ESTOP_SNS` | `PC15` via a 10 k pull-up and a 4.7 k series resistor | Firmware sees the press on **EXTI15** and can stop cleanly, log it, and refuse to re-arm until the button is released |

```
   PB10 RELAY_EN --[R59 100R]-- ESTOP_A --> J15.1
                                              |
                                        [ E-STOP contact A, NC ]
                                              |
   Q2 gate <-- [R36 100R] -- ESTOP_B <---- J15.2       R37 100k gate -> GND

   +3V3_SENS --[R60 10k]--+-- ESTOP_SNS --> J15.3
                          |                   |
                       [C62 100nF]      [ E-STOP contact B, NC ]
                          |                   |
                         GND            J15.4 GND
                          |
                    [R61 4.7k] --> PC15 (EXTI15)
```

**Why the gate drive, and not the coil supply.** Breaking the coil supply would
have meant `VM_RAW` — up to 14.6 V — on the button cable, and moving the
flyback diode so the coil's energy still had a loop to decay into when the
contact opened. Breaking the gate drive instead keeps the cable at **3.3 V
logic**, leaves `D3` exactly where it is, and needs no rework of the coil at
all. `R59` and `R36` sit either side of the connector so the MCU pin is
protected on the way out and the gate node stays local, where a 100 k
pull-down can hold it.

**Both contacts are normally closed, so a cut cable stops the robot.** That is
the whole point of NC wiring: the safe state is the one that needs no
electricity and no intact wire.

⚠️ **The board will not drive motors with `J15` empty.** That follows directly
from the above and is the correct behaviour, but it has to be written down:
**for bench work without a button, fit a 2-pin shunt across `J15` pins 1–2.**
Pin 3 may be left open; the MCU then reads e-stop-pressed and firmware should
be able to ignore that in a bench mode, or a second shunt across pins 3–4
clears it.

**What this does not do.** It cuts motor power in relay time, roughly 10 ms.
It does not pull `nSLEEP`, which is the microsecond path and stays a firmware
job — see [firmware-safety.md](firmware-safety.md) for what firmware owes this
circuit. Against a human thumb that difference does not exist, and the mechanical
stop is the one that has to work when nothing else does.

### Test points

Bring `VM`, `+5V`, `+3V3_MCU`, `+3V3_SENS` and `GND` out as labelled pads.
Yahboom's fault case was diagnosed by measuring rail resistance; that should
take a probe tip, not a hunt for somewhere to clip onto.

### The motor port — one plug per motor, power and encoder together

**Kept, four of them.** Both reference boards do this and both are right: the
JGB37-520 leaves the factory with a single 6-pin lead carrying motor power and
encoder together, so one plug per motor means **no splicing, no adapter, no
soldered wire** — exactly the hand-work this board is trying to remove.

| Pin | Signal | Goes to |
|---|---|---|
| 1 | **Motor +** | DRV8874 OUT1 |
| 2 | **Motor −** | DRV8874 OUT2 |
| 3 | **GND** | |
| 4 | **Encoder VCC** | **`+3V3_SENS`** — the fused rail, never the MCU rail |
| 5 | **Encoder B** | 1 kΩ series → MCU timer input |
| 6 | **Encoder A** | 1 kΩ series → MCU timer input |

This is the **motor's own pin order**, read off the MD520 wiring diagram, and
the board is wired to match it pin-for-pin — because the supplied lead is
**straight-through**, pin 1 at the motor arriving at pin 1 at the board. The
maintainer confirmed that on the physical cable on 2026-09-02.

#### 🔴 This table was reversed until 2026-09-02 — and the schematic followed it

The old table read `1 = Encoder A … 6 = Motor +`, the exact mirror of the truth,
under the note *"confirmed against the Yahboom MD520 product page."* It had not
been. The four motor connectors were drawn from it, so this was a **defect in
the board, not a slip in a document** — and it would have fired on every motor,
every time, because it was the designed pinout rather than an accident:

| What lands where | Consequence |
|---|---|
| **14.6 V motor drive onto the encoder inputs** | Through the 1 kΩ series resistors into the STM32's ESD clamp — **≈ 10.6 mA injected** against ST's ±5 mA per-pin limit |
| **Encoder VCC and GND swapped** | The encoder is powered backwards and conducts through its own ESD diodes: a short across `+3V3_SENS` |

That is precisely the failure this board's **split 3.3 V rail** was copied from
Yahboom to survive. It was caught before layout, and cost twenty-four net
labels to fix.

**Pin 4 is where Yahboom's board dies.** Their encoder VCC is the shared 3.3 V
rail, so a plug inserted backwards swaps VCC and GND and shorts it through the
encoder. Three things stop that here:

1. **`+3V3_SENS`, separately fused** — a reversed plug trips one polyfuse and
   the MCU stays alive to report it
2. **A polarised, latching connector** (PH-6P has a keyed shell) plus a
   silkscreen pin-1 marker and per-motor labelling `M1`–`M4`
3. **The whole pinout printed on the silkscreen beside each port** — a layout
   requirement, and cheap insurance against exactly the error above

### Every connection, and the connector that carries it

Nothing on this list is a soldered wire.

| # | Connection | Connector |
|---|---|---|
| 1 | Battery in, 12 A | XT60 or 5.08 mm screw terminal |
| 2 | Motor ×4 — power **and** encoder in one plug | PH-6P |
| 3 | ToF ×2 | 6-pin JST |
| 4 | OLED | 4-pin JST |
| 5 | Host data | **USB-C** |
| 6 | **5 V host output, up to 5 A** | 2-pin, heavy copper |
| 7 | Debug UART | 4-pin |
| 8 | SWD | 4-pin |
| 9 | Power button + its LED | 4-pin, or on-board |
| 10 | Buzzer, `BOOT0`, `RESET`, status LEDs | **on the board itself** |

---

## What makes this the *best* board, not just a working one

**The outline was no longer a constraint** (maintainer, 2026-08-29): design the
best board, and the chassis adapts to it. That unblocked four decisions that
were being squeezed. The outline that came back out of them is **120 × 90 mm** —
see [board-outline.md](board-outline.md).

### 1 · Four layers, not two

The single largest quality decision on this board. It carries a **25 W
switching converter**, four **H-bridges** chopping motor current at 20 kHz, and
in the same copper a **quadrature encoder**, an **I2C bus** and an **ADC**
reading millivolt-level current signals.

| | 2-layer | **4-layer** |
|---|---|---|
| Ground | Poured where routing allows, cut by every trace | **Uninterrupted plane on layer 2** |
| Return path | Wanders, and its loop area is what radiates | Directly under every signal — smallest possible loop |
| Power | Traces | Plane on layer 3, low impedance |
| Cost at JLCPCB | baseline | **a few dollars more for a small run** |

**A solid ground plane directly beneath the signal layer is what stops the
buck and the motor drivers from talking to the encoders and the I2C bus.**
On two layers that plane has holes in it wherever a trace crosses, and the
return current detours around them — which is exactly how a switching
converter injects noise into an encoder line. It is worth far more than its
cost, and it removes the failure mode that is hardest to debug afterwards.

### 2 · A floorplan with the noise on one side

Now that area is available, the board is laid out in **zones** rather than
packed:

```
   +-------------------------+--------------------------+
   |  POWER / NOISY          |  LOGIC / QUIET           |
   |                         |                          |
   |  Pack in, TVS, NMOS     |  MCU + 25 MHz crystal    |
   |  Power switch IC        |  IMU (SPI)               |
   |  5 V buck + inductor    |  3V3_MCU LDO             |
   |  4x DRV8874 + bulk caps |  3V3_SENS LDO            |
   |  Relay                  |  USB-C, SWD, UART        |
   |  Motor connectors x4    |  ToF / OLED connectors   |
   +-------------------------+--------------------------+
              ^ single-point ground tie between zones
```

| Rule | Why |
|---|---|
| Motor connectors on the power side | 12 A never crosses the logic zone |
| Sensor and host connectors on the quiet side | Long external cables stay away from the switcher |
| **Ground: one plane, one tie point between zones** | Motor return current must not flow under the MCU. Not a split plane — a single plane with the high-current return deliberately steered |
| `IPROPI` filters next to the MCU, not the driver | The analog signal is referenced to the ADC's ground |
| Bulk capacitance at each driver | 47 µF local per driver plus 470 µF at the input; the switching loop must be physically tiny |

### 3 · A two-stage e-stop, because a relay alone is not enough

The documented stop path is *ToF/bumper → STM32 → relay → motor power cut*.
Two problems with the relay on its own:

⚠️ **DC contact rating.** This rail is **12 A continuous, 20 A peak**, and it
is inductive. A common SRD-style relay is rated 10 A at 30 V DC — **under
what it would have to break**. DC arcs do not self-extinguish the way AC does,
so an undersized relay welds shut, and an e-stop welded shut is worse than no
e-stop. **Specify an automotive relay rated ≥30 A DC**, or accept the fast
path below as the primary stop.

⚠️ **Speed.** A relay takes 5–10 ms to open.

**The fix costs one GPIO and no new parts: DRV8874 has an `nSLEEP` pin.**

| Stage | Path | Time | Stops |
|---|---|---|---|
| **1 · Fast** | STM32 → all four `nSLEEP` low → outputs Hi-Z | **microseconds** | Everything the drivers control |
| **2 · Hard** | STM32 → relay → VM removed | 5–10 ms | Also a driver that has failed shorted |

Both fire together from the same event. Stage 1 does the stopping; stage 2 is
the backstop for the case stage 1 cannot cover. **`nSLEEP` is a pin the
drivers already have** — not wiring it up would be leaving safety on the
table.

#### The relay — `FBR53ND12-Y-HW-RW`, chosen 2026-08-31

Fujitsu **FBR53-HW**, LCSC `C1222338`, $1.47, 7,800 in stock. SPST-NO, 12 V
coil off `VM_RAW`, 15.7 × 12.3 × 14 mm, AgSnO₂ contacts, −40 to +125 °C,
through-hole reflow (THR) so it goes through the same reflow as the rest of
the board.

**It answers the DC question with a number, not a hope.** Most "30 A" PCB
relays on the market are rated *30 A at 250 VAC* and say nothing useful about
DC, which is exactly the trap this section warned about. Fujitsu instead rates
the part **40 A at 14 VDC** — our actual rail voltage — and publishes a
*maximum allowable switching* curve: at 14 V it allows roughly **100 A**. The
20 A peak this rail can present therefore sits about **5× inside the DC arc
limit**, and that margin is the whole reason to prefer this part over a
cheaper relay whose DC behaviour is undocumented.

Contact resistance is **1.2 mΩ** (Fujitsu's own figure, measured at 7 A), so
12 A continuous costs about 0.17 W across the contacts. Several of the cheaper
candidates quote 100 mΩ instead.

| Checked | Result |
|---|---|
| Break 20 A at 14.6 VDC | Allowed ≈100 A at 14 V. **5× margin** |
| Carry 12 A continuously | Rated 40 A; inside the flat region of the carry-time curve |
| Contacts paralleled | ⚠️ **The datasheet requires `#4` and `#5` to be shorted on the PCB** — the 40 A rating assumes it. Both become one pad number in the footprint, and the layout must still put real copper between them |
| Coil at a full pack (14.6 V) | 1.28 W against 860 mW rated — a 22 % overvoltage. Fujitsu's curves put the resulting coil rise near 48 °C, so ~88 °C at 40 °C ambient, inside the class-H 125 °C winding. **Acceptable, not ideal** |
| Coil at an empty pack (10.0 V) | Must-operate is 7.3 V at 20 °C but **10.4 V at 125 °C**. At a realistic ~88 °C coil it is ≈9.25 V, leaving **0.75 V of margin** against the 10.0 V pack floor. Thin only at the very bottom of discharge — and the failure is the safe one: the relay does not close, so the motors stay unpowered. It cannot weld shut this way |

⚠️ **The coil is energised the whole time the robot drives** — 77 mA, ~1 W,
about **1.9 % of the 198 Wh pack** over a full run. `RELAY_EN` is a GPIO, so
**firmware can drop to a PWM hold after pull-in** and cut that to roughly a
third. No hardware change is needed; it is written here so the option is not
rediscovered later.

**Why the resistive-load rating is not a problem.** Fujitsu rates the contacts
against a resistive load, and four motors are inductive. It matters less than
it looks: stage 1 pulls `nSLEEP` low in microseconds, so by the time the
contacts part 5–10 ms later the drivers are already Hi-Z and the winding
current has decayed through their body diodes. **The relay normally opens a
circuit that is already dead.** It only breaks real inductive current in the
one case stage 1 cannot cover — a driver failed shorted — which is rare, and
is what the 5× arc margin is being kept for.

### The TVS standoff, checked — tight, and kept

Every voltage rating on this board is chosen against the SMAJ15A's **24.4 V
clamp**, and that number is well documented here. Its **standoff** voltage
never was, so:

| | |
|---|---|
| `V_RWM` (standoff) | **15.0 V** |
| Pack maximum | **14.6 V** — 4S LiFePO₄ at full charge |
| Margin | **0.4 V, 2.7 %** |
| `V_BR` min | 16.7 V at 25 °C; roughly 15.7 V at 85 °C |

Ordinary practice wants 10 % over the maximum working voltage, and this has
2.7 %. It is nonetheless **valid**: 14.6 V is below `V_RWM`, so the TVS is not
conducting, and even at 85 °C the breakdown stays above the pack. Leakage at
`V_RWM` is ≤ 1 µA.

**It is kept deliberately.** The alternative, an `SMAJ16A`, buys 9.6 % standoff
margin but raises the clamp from **24.4 V to 26.0 V** — and that clamp is what
every downstream part's rating was picked against. Trading documented
downstream headroom for standoff margin that is not actually short would be the
wrong way round.

⚠️ **This assumes the pack is never charged above 14.6 V.** A charger that
overshoots to 15 V or more puts the TVS into conduction and it will heat. If
the charging arrangement ever changes, this is the part to re-check.

### The fuse ratings were wrong — all three, 2026-08-31

A polyfuse is only protection if it holds the current the circuit legitimately
draws. Checked against the numbers already in this document, none of the three
ratings did.

| | Was | Now | What was wrong |
|---|---|---|---|
| `F1`–`F4` motor rail | `2 A` | **5 A hold / 30 V** | The motors stall at **3 A** and `ITRIP` is deliberately set to **3.5 A**, so the driver *regulates* there. A 2 A part holds only 1.5 A at 50 °C — **it would have tripped every time a wheel stalled**, leaving that wheel dead until it cooled |
| `F5` `+3V3_SENS` | `500 mA` | **500 mA hold / 72 V** | The current was right. The **voltage** was not specified, and the cheap 0.5 A parts are rated **6 V** — but a reversed 6-pin motor plug can put `OUT1` at 14.6 V onto the encoder VCC pin and therefore onto this rail. A 6 V part would be destroyed by *the exact fault it exists to catch* |
| `F6` 5 V host output | `5 A hold` | **7 A hold / 16 V** | This rail is sized for a Raspberry Pi 5 drawing **5 A**, and a 5 A-hold part holds only **3.8 A at 50 °C**. The fuse would have tripped on the load the rail was specified for |

**Where the derating comes from.** PPTC hold current is specified at 23 °C and
falls with ambient — Littelfuse's standard curve is ×0.85 at 40 °C and ×0.76 at
50 °C. Every "was" figure above passes at 23 °C on paper and fails in a warm
chassis, which is why the check has to be done at temperature rather than
against the nameplate.

| Part | Nominal | Holds at 40 °C | Holds at 50 °C | Must carry |
|---|---|---|---|---|
| `F1`–`F4` | 5 A | 4.25 A | **3.80 A** | 3.5 A (`ITRIP`) |
| `F5` | 500 mA | 425 mA | **380 mA** | ~300 mA |
| `F6` | 7 A | 5.95 A | **5.32 A** | 5 A (Pi 5) |

⚠️ **7 A is the ceiling for `F6`** — no PPTC above 7 A is stocked at JLCPCB in a
suitable voltage. At 50 °C that leaves only 6 % margin over the Pi 5's 5 A
peak. It is positive, and the Pi is rarely at peak, but if a Pi 5 is ever
actually fitted this is the number to re-check against a real measurement.

⚠️ **`F1`–`F4` grow from 1812 to 2920** and `F5` from 1206 to 1812. Their
footprints were updated with them.

If nuisance trips ever appear on a motor rail, `2920L600/30GR` (6 A) is the
next size up; it holds 4.56 A at 50 °C at the cost of tripping later on a
genuine short.

### 4 · Protection on every path that leaves the board

Yahboom's fault came in through a connector. The audit is per-connector, not
per-rail:

| Path | Protection |
|---|---|
| Pack input | TVS, reverse-polarity NMOS, bulk capacitance, fuse |
| Motor output ×4 | Resettable fuse per driver, driver current limit, `nFAULT` back to the MCU |
| Encoder A/B ×8 | 1 kΩ series resistors |
| Encoder VCC | `+3V3_SENS`, separately fused |
| ToF / OLED cables | `+3V3_SENS`, series resistors on SDA/SCL, short stubs |
| USB-C | USBLC6-2SC6, VBUS sensed but never driven |
| 5 V host output | Its own fuse — a shorted Pi cable must not take the robot down |
| Relay coil | Flyback diode |

---

## Cross-sheet connection — global labels, not sheet pins

The four sheets are pages of one flat design, not a nested hierarchy: the MCU
talks to the motors, the sensors and the power stage over what is effectively
one signal bus. **Cross-sheet nets are therefore global labels**, and the
sheet structure is there to keep each page readable rather than to define
interfaces.

The alternative — hierarchical labels plus sheet pins — would mean drawing
about fifty wires between four boxes on the root sheet. That is more
ceremony and *less* readable, and it documents nothing the net names do not
already say.

| Net kind | How it crosses sheets |
|---|---|
| `GND` | **Stock `power:GND` symbol**, one per sheet. Coexists with the local labels already at each pin, so the sixty-odd of them stay put |
| `VM`, `VM_RAW`, `+3V3_MCU`, `+3V3_SENS` | **Global labels** — KiCad has no stock power symbol for these names, and the split-rail design needs the names to stay distinct |
| `+5V` | **Stock `power:+5V` symbol**, one per sheet that uses it, plus local labels — exactly like `GND`. An earlier draft of this file said to use a global label here "for one consistent convention"; that was **wrong and ERC caught it**. See trap 3 |
| Signals (`PWM_M1`, `ENC1_A`, `I2C_SCL`, …) | **Global labels** |
| Sheet-local nets (`NRST`, `OSC_IN`, `M1_CPH`, …) | Plain local labels — they never leave their page |

⚠️ **Five traps worth writing down**, every one hit while drawing these sheets:

1. **A local and a global label of the same name on one sheet is an ERC
   warning** (`same_local_global_label`). Converting a net means *replacing*
   the local labels, not adding a global one alongside.
2. **Two labels at the same coordinate cannot be deleted by position** — the
   tool cannot tell them apart. So the delete has to come **before** the add.
   Recovering from it means reading the label UUIDs out of the file and
   deleting by UUID.
3. ⚠️ **`same_local_global_label` is design-wide, not sheet-wide.** A *global*
   label `+5V` on the sensors sheet collided with *local* `+5V` labels on the
   power sheet, even though no single sheet held both. **Rule: if a net name has
   a stock `power:` symbol, use that symbol + local labels on every sheet, and
   never a global label of that name anywhere.** If it has no stock symbol, use
   global labels everywhere. Never mix the two styles for one name.
4. ⚠️ **`PWR_FLAG` does not propagate through a passive part.** `VM` had a flag
   and the four `DRV8874` `VM` pins still reported `power_pin_not_driven` —
   because each driver sits behind its own polyfuse on `VM_M1`…`VM_M4`, which
   are four *separate* nets. **Any net that reaches a `power_in` pin through
   only passive parts needs its own flag.** This board needs nine:
   `GND`, `VBAT_P`, `VM_RAW`, `+5V`, `+3V3_SENS`, and `VM_M1`–`VM_M4`.
   `+3V3_MCU` needs none — the LDO's `VO` pin is a real `power_out`.
5. **Multi-line schematic text is bottom-anchored** — it grows *upward* from the
   y you give it. Three annotation blocks were placed off the top of the page
   before this was noticed; one started at y = −1.9 mm. Check the rendered
   extents, do not trust the anchor.

**Verifying all this without opening KiCad:** `kicad-cli sch export netlist`
plus a short parse is the ground truth for connectivity, but note that KiCad
**omits power symbols and `PWR_FLAG`s from the exported netlist**, so a net that
is properly driven still shows no driver there. ERC is the authority on driving;
the netlist is the authority on what connects to what.

---

## Design rules copied from Yahboom's board

Verified against `YB-ERF01_V3.0_Board_Guide.html`, which was itself checked
against the `ERF01v3.0.Sch` netlist.

| Rule | Their implementation | Why we copy it |
|---|---|---|
| **1 kΩ series resistor on every signal that leaves the board** | R35/R37, R41/R42, R44/R46, R51/R52 on the encoder A/B lines; 1 kΩ on each driver input and servo signal | Limits current into an MCU pin when a cable shorts. Costs eight resistors. **Not** pull-ups — their board has none |
| **One resettable fuse per motor driver** | F1/F3/F4/F5, nSMD150 | One shorted driver trips its own fuse. "One motor is dead" stays a different problem from "the board is dead". ⚠️ **The topology is copied, not the rating** — their `nSMD150` holds 1.5 A, which suits their smaller motors. Ours hold 5 A because these motors stall at 3 A and `ITRIP` sits at 3.5 A |
| **TVS + bulk cap on the power input** | D4 SMAJ15A, C27 470 µF/25 V | Motor inrush and inductive kick must not reach the rails |
| **Low-side NMOS for reverse polarity** | Q3 NCEP3090GU | A backwards battery opens the ground path instead of destroying the board |
| **Self-locking soft power switch** | SW1 → SN74LVC1G32 OR gate → NMOS → PMOS latch, with a firmware-controlled button LED | **Answers open question 8.** A plain toggle carrying the boost + mini-PC inrush will arc and eventually weld. A latching FET switch does not — and firmware can turn the robot off |
| **Rail-presence LEDs** | D13 = VM, D15 = 5 V, D12 = heartbeat | You can see how far power got before reaching for a probe |
| **Battery divider sized to land just under 3.3 V at full charge** | 10 k / 3.3 k → 3.126 V at 12.6 V | **Ours must be resized**: our pack is 14.6 V full, not 12.6 V. 10 k/3.3 k would give 3.62 V and clip the ADC. **Use 15 k / 3.9 k → 3.01 V at 14.6 V** |

### Where we deliberately differ

| | Yahboom YB-ERF01 | OrbiBot v2 |
|---|---|---|
| 3.3 V rail | **One**, everything on it | **Two** — MCU rail and cable/sensor rail, separately fused |
| USB | F103 + CH340N bridge, both on the 3.3 V rail | **F446 native USB** — one less IC, one less failure mode |
| Encoder VCC | +3.3 V, same rail as the MCU | **+3V3_SENS**, behind a polyfuse |
| High-power conversion | 5 V and 6.8 V bucks on-board | 5 V on-board; **19 V / 65 W stays off-board** |
| Servo interface | 4× PWM + serial bus | Not needed — no servos on this robot |
| CAN | SN65HVD230 fitted | Dropped. v1 had it and could never use it |

---

## Bill of materials by block

Status: **Known** (decided) / **TBD** (open — the note says what is blocking it).

### A · Power input and protection

| Item | Ref | Qty | Status |
|---|---|---|---|
| XT60 or 2-pin 5.08 mm screw terminal, pack input | `J12` | 1 | **TBD** — must match the pack the vendor builds |
| TVS diode, SMAJ15A class | `D4` | 1 | **Known.** Clamps at **24.4 V**, which is the number every downstream part's voltage rating is chosen against. **Standoff checked 2026-08-31 — tight but valid, see below** |
| Bulk electrolytic, 470 µF / 25 V | `C37` | 1 | **Known** — sits *after* the reverse-polarity FET, so a backwards pack cannot reverse-bias it |
| Reverse-polarity NMOS, low-side, **≥40 V, ≤5 mΩ** | `Q3` | 1 | **Known — part fixed 2026-09-03.** `HB04N060S`, LCSC `C53055310`, 40 V / 85 A, **4.1 mΩ**, ±20 V Vgs, $0.246. ⚠️ **`Rds(on)` is the spec that matters here, not current rating** — this FET is in the ground return of the whole board, so its resistance both burns power and lifts board GND above the pack. The audit's first pick, the `NCEP1520K`, was 65 mΩ: **9.4 W and 780 mV of ground offset at a 12 A stall**, against 0.59 W and 49 mV now |
| Gate resistor 1 k + 18 V zener on `Q3` | `R38`,`D5` | 2 | **Known — 2026-08-30.** The pack alone drives Vgs to 14.6 V against a typical ±20 V limit; the zener is the margin |
| **Pushbutton on/off controller — `LTC2954ITS8-2`** | `U8` | 1 | **Known — part fixed 2026-08-30.** LCSC `C580656`, $6.91, 885 in stock, TSOT-23-8, −40…+85 °C. **The `-2` suffix is not optional**: its `EN` is the open-drain *high-voltage* output meant to pull a PMOS gate down. The `-1`'s is low-leakage, for a DC/DC enable pin. Chosen on merit over the discrete latch — see *Still to price* |
| PMOS power path, **≥40 V, ≤12 mΩ** | `Q4` | 1 | **Known — part fixed 2026-09-03.** `AP40P04K`, LCSC `C5443652`, 40 V / 40 A, **10 mΩ**, $0.254. 40 V rather than 30 V because the TVS clamps at 24.4 V. Was the `40P30` at 25 mΩ — 3.6 W at a 12 A stall, against 1.44 W now |
| PMOS gate network — 100 k pull-up, 10 k series, 100 nF | `R39`,`R40`,`C39` | 3 | **Known — 2026-08-30.** Slews the gate over ~1 ms so the PMOS soft-starts into the downstream capacitance instead of arcing it in |
| `ONT` / `PDT` timing caps — 100 nF, 1 µF | `C41`,`C42` | 2 | **Known — 2026-08-30.** 0.64 s hold-to-start, 6.4 s hold-to-force-off, at the datasheet's 6.4 s/µF |
| `INT` / `KILL` pull-ups — 10 k, 100 k to `+3V3_MCU` | `R42`,`R43` | 2 | **Known — 2026-08-30.** ⚠️ `R43` is load-bearing: `KILL` **must be high within 512 ms of turn-on** or the LTC2954 switches the board back off. The pull-up means that does not depend on how fast firmware boots |
| Power button + LED, 4-pin | `J13`,`R41` | 2 | **Known.** The LED runs off `+5V` through 330 Ω — it costs no MCU pin, and the pin map has none spare for it |
| Resettable fuse, motor rail | `F1`–`F4` | 4 | **Known — fixed 2026-08-31.** `2920L500/30GR`, LCSC `C19078763`, **5 A hold / 30 V**, 31 mΩ, $0.16. The earlier `2 A` placeholder was a defect — see *The fuse ratings were wrong* above |
| Resettable fuse, `+3V3_SENS` | `F5` | 1 | **Known — part fixed 2026-08-31.** `1812L050/72GR`, LCSC `C42376300`, **500 mA hold / 72 V**, 150 mΩ, $0.12. The 500 mA was right; the **voltage rating** is the point — see *The fuse ratings were wrong* above |
| Resettable fuse, 5 V host output | `F6` | 1 | **Known — fixed 2026-08-31.** `2920L700/16GR`, LCSC `C22363535`, **7 A hold / 16 V**, 15 mΩ, $0.21. The earlier `5 A hold` could not pass the Pi 5's own 5 A once warm — see *The fuse ratings were wrong* above |

### B · Rails

| Item | Ref | Qty | Status |
|---|---|---|---|
| **Synchronous buck — `LM61460AANRJRR`, 36 V / 6 A** | `U10` | 1 | **Known — part fixed 2026-08-30.** LCSC `C2864505`, $1.87, 1,744 in stock, VQFN-14-HR. Chosen on merit, not price — see below |
| Buck passives — L 4.7 µH, 2×47 µF out, 2×10 µF/50 V in, `RT` 33.2 k, `RFBT` 100 k, `RFBB` 24.9 k, `CFF` 22 pF, `RFF` 1 k, `CBOOT` 100 nF, `RBOOT` 0 Ω, `CVCC`/`CBIAS` 1 µF | `L1`, `C47`–`C55`, `R49`–`R53` | 15 | **Known — 2026-08-30.** Every value is TI's own 400 kHz / 5 V row in datasheet Table 9-2; `RT` 33.2 k is the datasheet's own 400 kHz entry. `VREF` = 1.0 V, so 100 k/24.9 k → **5.016 V** |
| Buck `EN` undervoltage lockout — 100 k / 16.2 k | `R54`,`R55` | 2 | **Known — 2026-08-30.** `VEN` = 1.263 V → trips at **~9.1 V**, below the BMS cutoff, so a flat pack stops the buck cleanly instead of motorboating |
| `PGOOD` pull-up 100 k | `R56` | 1 | **Known** — probe point; no MCU pin is spare for it |
| LDO 3.3 V ×2 — **`TLV1117-33IDCYR`** | `U11`,`U12` | 2 | **Known — part fixed 2026-08-30.** LCSC `C37359`, $0.44, SOT-223, 800 mA. Preferred over the AMS1117: **75 dB PSRR and real thermal shutdown**. SOT-223 matters — `+3V3_SENS` dissipates (5−3.3)×0.3 ≈ 0.51 W, too much for SOT-23-5 |
| LDO caps — 10 µF in/out + 100 nF each | `C56`–`C61` | 6 | **Known.** `C60`/`C61` sit **before** `F5`: an LDO needs its output cap local, not behind a fuse |
| INA226 + **1 mΩ Kelvin shunt** + sense filter | `U9`,`R44`–`R46`,`C43`,`C44` | 6 | **Known — 2026-08-30, shunt re-valued 2026-09-02.** Vishay `WSKW06121L000FEA`, LCSC `C1517439`. 1 mΩ → 12 mV at 12 A, 20 mV at the 20 A peak, inside the ±81.92 mV input range. Was 2 mΩ, whose Kelvin part cannot be bought in assembly quantities. I2C `0x40` |
| Battery divider **15 k / 3.9 k** + filter cap | `R47`,`R48`,`C46` | 3 | **Known** — 14.6 V → 3.01 V, just under the ADC top |
| Rail LEDs: `VM_RAW`, 5 V (heartbeat is on the MCU sheet) | `D6`,`D7`,`R57`,`R58` | 4 | **Known** |
| Rail test points | `TP1`–`TP5` | 5 | **Known** — `VM_RAW`, `+5V`, `+3V3_MCU`, `+3V3_SENS`, `GND` |

### C · MCU

| Item | Qty | Status |
|---|---|---|
| **STM32F446RET6, LQFP-64** | 1 | **Known — 2026-08-29.** LCSC `C69336`, $5.22. The F411 and the BlackPill were both ruled out — see *The F411 is a step down in timers* |
| 25 MHz crystal + caps | 1 | **Known — 2026-08-29.** The chip *is* bare, so this is no longer conditional: `Y1` plus `C4`/`C5`, drawn on the MCU sheet. `PH0`/`PH1` are reserved for it, and USB will not run without it |
| SWD header, 4-pin | 1 | **Known** — debugging only; flashing goes over USB-C DFU |
| **`BOOT0` button + `RESET` button** | 2 | **Known — 2026-08-29.** On-board, as Yahboom fitted them. Together they select the factory DFU bootloader |
| Rail test points: VM, 5V, 3V3_MCU, 3V3_SENS, GND | 5 | **Known — 2026-08-29** |

### D · Motor drive ×4

| Item | Qty | Status |
|---|---|---|
| DRV8874PWPR | 4 | **Known.** LCSC `C1855818`, $1.18, 9,859 in stock. **Not in KiCad's library** — symbol authored in `orbibot.kicad_sym` from the datasheet pin table |
| `RIPROPI` current-sense resistor | 4 | **Known — 1.5 kΩ.** Stall (3 A) lands at 2.03 V; ADC full scale at 4.9 A |
| `VREF` divider 4.7 kΩ / 12 kΩ + 100 nF | 1 set | **Known — 2.37 V**, shared by all four drivers. ITRIP ≈ 3.5 A |
| Charge-pump caps: 22 nF (CPH–CPL), 100 nF (VCP–VM) | 4 each | **Known** — datasheet-specified |
| `IPROPI` filter cap, 10 nF | 4 | **Known** — datasheet-recommended |
| `nFAULT` pull-up, 10 kΩ | 1 | **Known** — open-drain, all four wired-OR |
| Decoupling, 100 nF + 47 µF/25 V per driver | 4 sets | **Known.** The 25 V part is not optional — these sit on `VM` at 14.6 V |
| Resettable fuse per driver | 4 | **Known** — 2 A hold, one shorted driver trips only its own |
| 1 kΩ series resistors, driver inputs | 8 | **Known** |
| Motor connector, PH-6P | 4 | **Known** — pinout already confirmed against the Yahboom MD520 |

### E · Encoders

| Item | Qty | Status |
|---|---|---|
| 1 kΩ series resistors, A/B lines | 8 | **Known** — Yahboom's rule |
| VCC from `+3V3_SENS` | — | **Known** |

### F · Sensors

| Item | Qty | Status |
|---|---|---|
| **BMI088**, SPI + 2× CS + INT | 1 | **Known — changed 2026-09-01**, replacing the ICM20948 which TDK has put end-of-life. On `+3V3_MCU`, not `+3V3_SENS`: it never leaves the PCB, so it does not belong behind the cable fuse. LCSC `C194919`, $10.08 — *cheaper* than the part it replaces |
| BMI088 decoupling — `VDD`, `VDDIO` 100 nF | 2 | **Known — 2026-09-01.** `C34`/`C35`, unchanged from the ICM20948. Its third cap (`C36`, on `REGOUT`) was deleted: the BMI088 has no internal regulator to bypass |
| 6-pin sensor port (3V3_SENS, GND, SDA, SCL, XSHUT, INT) | 2 | **Known** — both populated |
| 0.96" OLED, I2C, 4-pin connector | 1 | **Known — 2026-08-29.** Shares the sensor I2C bus; costs no MCU pins. Pinout follows the ToF port's order — 1 `+3V3_SENS`, 2 `GND`, 3 `SDA`, 4 `SCL` |
| I2C pull-ups, **2.2 k** | 2 | **Known.** Not 4.7 k — `components.md` § *The one real design risk* sizes them against a ~280 mm cable run to the front sensor. Pulled up to **`+3V3_MCU`**, so a tripped `+3V3_SENS` fuse leaves the bus defined instead of floating into the MCU |
| Series resistors on each cable branch — 100 Ω on `SDA`/`SCL`, 1 kΩ on `XSHUT`/`INT` | 10 | **Known — 2026-08-30.** Per-connector, so a shorted cable cannot drive an MCU pin. 100 Ω on I2C keeps `VOL` well under `VIL` against a 2.2 k pull-up; the Yahboom 1 kΩ rule applies unchanged to the static lines |
| `TOF_INT` pull-up, 10 k | 1 | **Known — 2026-08-30.** The VL53L5CX interrupt is open-drain and both sensors are wired-OR onto one MCU pin, so the net needs a pull-up or it floats. To `+3V3_MCU`, for the same reason as the bus |
| VL53L5CX modules | 2 | **Known** — front centre, rear centre |

### G · Safety and UI

| Item | Qty | Status |
|---|---|---|
| Relay, **automotive, ≥30 A DC, 12 V coil** | 1 | **Known — part chosen 2026-08-31.** `FBR53ND12-Y-HW-RW` (Fujitsu FBR53-HW), LCSC `C1222338`, $1.47 — 40 A at 14 VDC across two paralleled N.O. contacts, 12 V coil at 1.8 W. E-stop stage 2, cuts motors only. See *The relay* above. ⛔ Its **footprint is the one blank left on the board** — the slotted terminal holes cannot be written through the MCP tools; geometry solved in [footprints.md](footprints.md) |
| Relay driver — logic-level NMOS + 100 Ω gate resistor + **100 k gate pull-down** | 1 set | **Known — 2026-08-30.** The pull-down is what makes the stop fail-safe: a reset or unprogrammed MCU cannot energise the relay, so motors stay unpowered by default |
| Relay coil flyback diode | 1 | **Known** — coil runs off `VM_RAW`, **not `+5V`**: a relay rated to break this rail is an automotive part, and those have 12 V coils |
| **E-stop button port** — `J15`, 4-pin JST PH | 1 | **Known — 2026-09-02.** Two NC contacts. One breaks the relay's gate-drive path, so motor power dies with no firmware involved; the other tells the MCU. See *The e-stop button* above |
| E-stop conditioning — 100 Ω series out, 10 k pull-up, 4.7 k series in, 100 nF | 4 | **Known — 2026-09-02.** `R59`–`R61`, `C62`. The 4.7 k holds a fault on the sense cable to 2.3 mA, inside ST's ±5 mA injection limit |
| ~~Bumper inputs, RC debounce~~ | — | **Dropped — see [pin-map.md](pin-map.md) § *What changed to make it fit*.** Not deferred-with-pins-reserved: a careful LQFP-64 count left no room, and by this board's own rule a pin exists because a named device needs it. `PA15` — the last spare — takes it if the mechanism is ever built |
| Active buzzer, 5 V + NPN + base pull-down + flyback | 1 set | **Known** |

### H · Communication

| Item | Qty | Status |
|---|---|---|
| **USB-C receptacle**, USB 2.0 | 1 | **Known — 2026-08-29.** Host link, and the DFU flashing path. Works with the mini PC or a Pi |
| 5.1 kΩ CC1/CC2 pull-downs | 2 | **Known** — required for a USB-C device to enumerate |
| **USBLC6-2SC6** ESD array | 1 | **Known** — one IC for D+, D− and VBUS |
| **5 V output connector**, 5 A | 1 | **Known — 2026-08-29.** Powers a Raspberry Pi. Its own connector, **not** the Pi GPIO header |
| Debug UART header, 4-pin | 1 | **Known — 2026-08-29.** The only log path while USB carries the protocol |

---

## Open items, in the order they block work

1. ~~Validate the pin map~~ — **done 2026-08-29.** Full map in
   **[pin-map.md](pin-map.md)**, checked by [`validate-pinmap.py`](validate-pinmap.py)
   against ST's own pin database: **46 assignments valid, 1 spare.** The
   schematic can be drawn from it.
2. ~~MCU~~ — **decided: `STM32F446RET6`**, `C69336`, $5.22, in stock. Same
   LQFP-64 footprint as the F411RET6 but 180 MHz instead of 100 and **TIM8**,
   which is what lets all four PWMs sit on one timer's four channels. The
   BlackPill is ruled out on pin count.
3. ~~DRV8874 sourcing and `PMODE` strapping~~ — **done 2026-08-29.**
   `C1855818`, **$1.18** each, 9,859 in stock. `PMODE` tied low for PH/EN is
   confirmed against datasheet Table 2, and the `orbibot:DRV8874PWP` symbol is
   drawn and used four times on the motors sheet.
4. **Current-limit and `RIPROPI` resistor values** — need the motors' measured
   stall current, which is on the bench list.
5. ~~5 V buck part~~ — **fixed 2026-08-30: `LM61460AANRJRR`**, LCSC
   `C2864505`, 36 V / 6 A synchronous, 400 kHz. The 36 V rating was chosen
   against the input TVS's 24.4 V clamp on a rail shared with four H-bridges.
6. ~~Board outline~~ — **released as a constraint 2026-08-29.** The 90 × 60 mm
   target is withdrawn: *"সাইজ নিয়ে চিন্তা করা দরকার নাই, আগে বেস্ট circuit
   board বানানো"*. The board is laid out for four layers, zoned grounding and
   proper thermal copper, and the **chassis adapts to the result**. The outline
   becomes an output of the layout, reported back to `chassis/components.md`
   once the floorplan is real. **Answered 2026-09-03: `120 × 90 mm`**, 1.6 mm,
   R3 corners, four M3 holes on a `110 × 80` pattern — see
   **[board-outline.md](board-outline.md)**. Of the two re-checks it named, the
   **200 mm motor lead still passes** (the 90 mm axis stays fore-aft, so the
   chassis's 175 mm figure is unchanged), and the **mounting holes move** to
   (−130, ±55) and (−50, ±55) — which displaced the 19 V boost and two PC-plate
   standoffs. **Both resolved 2026-09-06**: the boost hangs under the PC plate,
   and the two standoffs are deleted because the plate's rear now stacks on
   these same four holes.
7. **Where the charge port lives** — still unsolved; the chassis has no side
   panels to mount into.
