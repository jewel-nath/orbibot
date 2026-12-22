# MCU Pin Map — STM32F446RET6, LQFP-64

**This file is the source of truth for pin assignment.** The KiCad schematic's
net names and the firmware's `#define`s both come from the `Net name` column
below, so they cannot disagree — which is the failure v1 spent real time on
(`hardware-doc.md` recorded a schematic showing M2 on PA9/PA10 while the
working firmware used PB0/PB1, resolved only by reading the code).

## ✅ Validated

```
$ python circuit/validate-pinmap.py
MCU     : STM32F446R(C-E)Tx
Package : LQFP64   I/O: 50
Checked : 46 assignments

All 46 assignments valid against ST's official pin data.
46 of 50 I/O assigned; 1 spare (PA15).
Reserved: PH0/PH1 (25 MHz HSE, required for USB), PB2 (BOOT1).
EXTI    : line 2 PD2, line 5 PB5, line 10 PA10, line 11 PC11, line 15 PC15 -- all distinct.
```

[`validate-pinmap.py`](validate-pinmap.py) checks this map against
[**STMicroelectronics/STM32_open_pin_data**](https://github.com/STMicroelectronics/STM32_open_pin_data)
— ST's own machine-readable pin database, and **the same data STM32CubeMX is
built on**. For each assignment it confirms the pin exists on LQFP-64, the
signal is available on that pin, the alternate-function number is the one ST
specifies, no pin is used twice, and **no two interrupt inputs share an EXTI
line** — see below for why that last one had to be added.

A second script, [`validate-schematic.py`](validate-schematic.py), closes the
other half: it checks that **every signal in this file appears as a net label
on the MCU sheet, and that the sheet carries no signal this file does not
name.** Together they mean the pin map cannot drift from either ST's silicon
or the schematic.

```
$ python circuit/validate-schematic.py
Schematic and pin map agree on all 44 signals.
```

That makes the map **verified without installing CubeMX**, and re-verifiable
by anyone in one command. CubeMX is still wanted later — for clock-tree
configuration and to generate the firmware's init code — but it is no longer
what stands between this map and the schematic.

Reasoning behind the choices: [board-design.md](board-design.md) → *Pin
planning*.

---

## Budget

| | |
|---|---|
| GPIO on LQFP-64 | 50 |
| Less `PH0`/`PH1` — 25 MHz HSE crystal, required for USB | −2 |
| Less `PB2` — BOOT1, tied low | −1 |
| **Usable** | **47** |
| **Assigned** | **46** |
| **Spare** | **1** — `PA15`, broken out to a header. `PC14` was the third until the BMI088 claimed it for a second chip select on 2026-09-01, and `PC15` was the second until the e-stop claimed it on 2026-09-02 |

### What changed to make it fit

The bumper inputs are **dropped**, not deferred-with-pins-reserved. Two commits
ago the margin looked like it allowed them; a careful count of the LQFP-64
package says otherwise. By this project's own rule — *a pin exists because a
named device needs it* — the bumper does not exist, so it does not get pins.
If it is ever built, it needs `PA15`, the last spare.

`IPROPI` was the other candidate for cutting and is **kept**, deliberately.
Per-wheel current is worth four pins here: v1 logged *"M4 reports 12–15% fewer
encoder ticks… suggests extra friction somewhere"* and never resolved it.
Per-wheel current would have answered that in a minute, and this robot's
drivetrain decision rests on a torque calculation that has already been wrong
once.

---

## Port A

| Pin | Net name | Function | Peripheral | AF |
|---|---|---|---|---|
| PA0 | `ENC3_A` | Encoder M3, channel A | TIM5_CH1 | AF2 |
| PA1 | `ENC3_B` | Encoder M3, channel B | TIM5_CH2 | AF2 |
| PA2 | `DBG_TX` | Debug UART transmit | USART2_TX | AF7 |
| PA3 | `DBG_RX` | Debug UART receive | USART2_RX | AF7 |
| PA4 | `BAT_SENSE` | Battery divider, 15k/3.9k | ADC1_IN4 | analog |
| PA5 | `IPROPI_M1` | M1 current sense | ADC1_IN5 | analog |
| PA6 | `ENC2_A` | Encoder M2, channel A | TIM3_CH1 | AF2 |
| PA7 | `ENC2_B` | Encoder M2, channel B | TIM3_CH2 | AF2 |
| PA8 | `ENC1_A` | Encoder M1, channel A | TIM1_CH1 | AF1 |
| PA9 | `ENC1_B` | Encoder M1, channel B | TIM1_CH2 | AF1 |
| PA10 | `IMU_INT` | BMI088 **gyro** data-ready (INT3) | EXTI10 | GPIO in |
| PA11 | `USB_DM` | USB-C data − | OTG_FS_DM | AF10 |
| PA12 | `USB_DP` | USB-C data + | OTG_FS_DP | AF10 |
| PA13 | `SWDIO` | Debug | SWD | — |
| PA14 | `SWCLK` | Debug | SWD | — |
| PA15 | — | **spare** | | |

## Port B

| Pin | Net name | Function | Peripheral | AF |
|---|---|---|---|---|
| PB0 | `IPROPI_M2` | M2 current sense | ADC1_IN8 | analog |
| PB1 | `IPROPI_M3` | M3 current sense | ADC1_IN9 | analog |
| PB2 | — | BOOT1, tied low | — | — |
| PB3 | `MOT_nSLEEP` | **E-stop fast path** — all four drivers | GPIO out | — |
| PB4 | `TOF1_XSHUT` | Front ToF reset | GPIO out | — |
| PB5 | `TOF_INT` | Both ToF, wired-OR | **EXTI5** | GPIO in |
| PB6 | `ENC4_A` | Encoder M4, channel A | TIM4_CH1 | AF2 |
| PB7 | `ENC4_B` | Encoder M4, channel B | TIM4_CH2 | AF2 |
| PB8 | `I2C_SCL` | ToF ×2, INA226, OLED | I2C1_SCL | AF4 |
| PB9 | `I2C_SDA` | ToF ×2, INA226, OLED | I2C1_SDA | AF4 |
| PB10 | `RELAY_EN` | **E-stop hard path** — cuts motor VM | GPIO out | — |
| PB12 | `IMU_CS_A` | BMI088 **accelerometer** chip select (CSB1) | GPIO out | — |
| PB13 | `IMU_SCK` | | SPI2_SCK | AF5 |
| PB14 | `IMU_MISO` | | SPI2_MISO | AF5 |
| PB15 | `IMU_MOSI` | | SPI2_MOSI | AF5 |

*(`PB11` does not exist on LQFP-64 — that position is `VCAP_1`.)*

## Port C

| Pin | Net name | Function | Peripheral | AF |
|---|---|---|---|---|
| PC0 | `DIR_M1` | M1 direction | GPIO out | — |
| PC1 | `DIR_M2` | M2 direction | GPIO out | — |
| PC2 | `DIR_M3` | M3 direction | GPIO out | — |
| PC3 | `DIR_M4` | M4 direction | GPIO out | — |
| PC4 | `IPROPI_M4` | M4 current sense | ADC1_IN14 | analog |
| PC5 | `BUZZER` | | GPIO out | — |
| PC6 | `PWM_M1` | M1 speed | **TIM8_CH1** | AF3 |
| PC7 | `PWM_M2` | M2 speed | **TIM8_CH2** | AF3 |
| PC8 | `PWM_M3` | M3 speed | **TIM8_CH3** | AF3 |
| PC9 | `PWM_M4` | M4 speed | **TIM8_CH4** | AF3 |
| PC10 | `TOF2_XSHUT` | Rear ToF reset | GPIO out | — |
| PC11 | `MOT_nFAULT` | All four drivers, wired-OR | EXTI11 | GPIO in |
| PC12 | `PWR_KILL` | MCU powers the robot down | GPIO out | — |
| PC13 | `LED_HB` | Heartbeat | GPIO out | — |
| PC14 | `IMU_CS_G` | BMI088 **gyroscope** chip select (CSB2) | GPIO out | — |
| PC15 | `ESTOP_SENSE` | Physical e-stop pressed (NC contact opens) | **EXTI15** | GPIO in |

## Port D

| Pin | Net name | Function | Peripheral | AF |
|---|---|---|---|---|
| PD2 | `PWR_INT` | Power button pressed (from LTC2954) | EXTI2 | GPIO in |

---

## Timers

**All four PWMs on one timer, all four encoders on their own** — the thing the
F411 could not do, and the reason for moving to the F446.

| Timer | Use | Pins |
|---|---|---|
| **TIM8** | **PWM ×4** — one timer, four channels, one register write | PC6–PC9 |
| TIM1 | Encoder M1 | PA8, PA9 |
| TIM3 | Encoder M2 | PA6, PA7 |
| TIM5 | Encoder M3 | PA0, PA1 |
| TIM4 | Encoder M4 | PB6, PB7 |
| TIM2 | **free** — 32-bit, ideal for a microsecond time base | — |
| TIM9/10/11/12/13/14 | free | — |

On the F411 this did not work: four encoders had to take TIM1/3/4/5 (TIM2 and
TIM5 both need PA0/PA1, so only one of them can be an encoder), leaving the
PWMs scattered across TIM2, TIM9, TIM10 and TIM11. **TIM8 is what the F446 buys.**

---

## Motor numbering — one number, everywhere

v1's numbering never lined up: M1 used TIM2 for its encoder and TIM8 for PWM,
M2 used TIM4 and TIM8, M3 used TIM5 and TIM1, M4 used TIM3 and TIM1 — and the
connectors were labelled HAL1–HAL4 in a *fourth* order.

Here, everything carrying a `1` belongs to motor 1:

| | M1 | M2 | M3 | M4 |
|---|---|---|---|---|
| PWM | PC6 | PC7 | PC8 | PC9 |
| DIR | PC0 | PC1 | PC2 | PC3 |
| Current | PA5 | PB0 | PB1 | PC4 |
| Encoder | PA8/PA9 | PA6/PA7 | PA0/PA1 | PB6/PB7 |
| Connector | `J_M1` | `J_M2` | `J_M3` | `J_M4` |
| Driver | `U_M1` | `U_M2` | `U_M3` | `U_M4` |

The encoder *timers* differ (TIM1/3/5/4) because the package forces it — but
no name does. Silkscreen, schematic net, firmware `#define` and connector
label all read `M1`.

⚠️ **Which physical wheel is M1 is a separate decision**, made once and written
into `chassis/components.md` — front-left by convention. Do not let the
schematic and the URDF disagree about it.

---

## The EXTI rule, and the collision it caught

**EXTI line *N* is fed by pin *N* of exactly one port.** `SYSCFG_EXTICR[N]`
selects which port, so `PA10` and `PC10` can never both raise an interrupt:
whichever is written to `EXTICR` last takes the line, and the other simply
stops firing. There is no error, no fault, no log line — the interrupt just
never arrives.

🔴 **This map had that collision until 2026-09-02.** `IMU_INT` was on `PA10`
and `TOF_INT` on `PC10`, both EXTI10. Whichever was initialised second would
have worked, and the other would have been silently dead — and one of the two
is the **firmware-level e-stop**, the ToF interrupt whose whole purpose is to
stop the robot without waiting for Linux.

The fix costs nothing, because a reset line does not need an interrupt:

| Signal | Was | Now | Why it works |
|---|---|---|---|
| `TOF_INT` | `PC10`, EXTI10 | **`PB5`, EXTI5** | EXTI5 was unclaimed |
| `TOF2_XSHUT` | `PB5` | **`PC10`** | A plain GPIO output; no EXTI line needed |

No pin was spent on the fix — though `PC15` went to the e-stop input the same
day, leaving `PA15` as the only spare.

**`PC15` is the right pin for that input, weak as it is.** `PC13`–`PC15` sit
behind the backup-domain power switch and can only source or sink about 3 mA,
which rules them out for driving anything — but an input with a 10 k pull-up
draws none of it. Spending the weak pin on the e-stop keeps `PA15`, with its
timer, SPI and UART functions, free for whatever comes next.

**Worth naming plainly: the project's own tooling walked straight past this.**
`validate-pinmap.py` checked every pin against ST's database and passed,
because each pin *individually* was legal. The defect only exists in the
*relationship* between two pins. That check is now part of the script, and it
fails on the old arrangement:

```
FAIL  EXTI10 is claimed by PA10 (IMU_INT) and PC10 (TOF_INT) -- SYSCFG_EXTICR
      maps a line to one port only, so only one of them can ever interrupt
```

---

## How this avoids each of v1's pin problems

| v1's problem | Avoided by |
|---|---|
| PA11 shared between M1 PWM and USB_DM, so USB and motor 1 could never both work | `PA11`/`PA12` carry **USB only**. Motor PWM is on PC6–PC9 |
| Encoder 1 on PA15/PB3, needing JTAG disabled and a partial remap | **No encoder touches a JTAG pin.** PB3/PB4/PB5 carry plain GPIO, where losing JTAG costs nothing and SWD on PA13/PA14 is untouched |
| M4 driven from TIM1 `CH2N`/`CH3N` complementary outputs | **Four PWMs, not eight** — TIM8's ordinary channels. No `BDTR`, no `MOE`, no `CHxN` |
| Hardware I2C1 (PB6/PB7) colliding with the TIM4 encoder, forcing bit-banged I2C | I2C1 on **PB8/PB9**, TIM4 encoder keeps PB6/PB7. Real hardware I2C with DMA |
| Two partial remaps to reach pins | STM32F4 uses a per-pin `AFR` field. **There is no remap to get wrong** |
| Schematic and firmware disagreeing | **This file, and the `.ioc` beside it.** One source for both |
| Motor / timer / connector numbering in three different orders | The table above |

---

## Open

1. ~~Validate the map~~ — **done**, see above. The `.ioc` still has to be
   generated when the firmware phase opens, for the clock tree and init code;
   it is no longer a prerequisite for the schematic.
2. **`VBUS` sensing is not wired.** The USB device stack runs without it; the
   cost is that the D+ pull-up stays asserted when unplugged. If that turns out
   to matter, `PA15` takes it.
3. **Decide which physical wheel is M1** and record it in
   `chassis/components.md` before the URDF exists.
