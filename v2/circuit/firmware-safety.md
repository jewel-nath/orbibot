# Firmware Safety Requirements

**Written 2026-09-03, while the board is still on the screen.**

The firmware phase is not open and no `src/` tree exists yet. This file is
written anyway, because most of what is in it is only obvious *now* — while
the reason each resistor is there is still fresh. Every requirement below is
a consequence of a hardware choice already made, and every one of them is
cheap to honour if it is known before the first line of firmware and
expensive to discover afterwards.

**This is not a firmware design.** It says nothing about control loops,
kinematics, or the ROS2 bridge. It is the list of things the firmware is not
allowed to get wrong, and the constants it has to use.

> **Read with:** [pin-map.md](pin-map.md) for the pin names,
> [board-design.md](board-design.md) for why each circuit is shaped the way
> it is.

---

## 1 · The safe state

**Safe means: no torque at any wheel, and the robot still awake enough to say
why.** Not powered down — a robot that cuts its own logic rail cannot report
a fault, cannot answer the host, and cannot be told to recover.

| | In the safe state |
|---|---|
| `MOT_nSLEEP` (PB3) | **low** — all four DRV8874 outputs Hi-Z |
| `RELAY_EN` (PB10) | **low** — relay open, `VM` removed from the motors |
| `PWM_M1`–`PWM_M4` | 0 % duty, and the timer stopped, not merely set to zero |
| `PWR_KILL` (PC12) | **high** — the board stays powered |
| Buzzer | audible, so a person in the room knows |

---

## 2 · The safe state is also the hardware's default — checked

This is the single most important property of the board, and it is worth
stating as a checked fact rather than a hope. **After any reset — power-on,
`NRST`, watchdog, or a crash that resets — every GPIO returns to its reset
state, and for each safety-relevant pin that state is the safe one:**

| Pin | State after reset | Held there by | Result |
|---|---|---|---|
| PB3 `MOT_nSLEEP` | floating — it is `JTDO`, the one debug pin ST leaves without a pull | **the DRV8874's own internal pulldown on `nSLEEP`** | Drivers sleep, outputs Hi-Z |
| PB10 `RELAY_EN` | input, floating | **`R37`, 100 kΩ, on `Q2`'s gate** | Relay opens, `VM` removed |
| PC12 `PWR_KILL` | input, floating | **`R43`, 100 kΩ pull-up to `+3V3_MCU`** | Board stays on |
| PC6–PC9 `PWM_M*` | input, floating | — | Irrelevant: the drivers are already asleep |

**So a watchdog reset is a recovery, not a hazard.** The chip stops driving,
the relay drops, motor power goes away, the logic rail survives, and firmware
restarts into a board that is doing nothing. That is exactly the behaviour a
watchdog is worth having, and it only holds because all three pull resistors
above exist. **None of them is optional — do not delete one in layout to save
a part.**

⚠️ **`PB4` and `PA15` are the exception, and they are pulled the *wrong* way.**
ST brings `PB4` (`NJTRST`) and `PA15` (`JTDI`) out of reset **with pull-ups
enabled**. `PB4` is `TOF1_XSHUT`, so the front ToF sensor is released from
reset before a single instruction of ours runs — see §7. `PA15` is the spare
pin; whatever is put on it later must tolerate being high at boot.

---

## 3 · Boot, in order

The order matters, and one step in it has a deadline.

| # | Step | Why here |
|---|---|---|
| 1 | **Set the `PWR_KILL` output register high *before* switching PC12 to output** | See FS-1. Getting this backwards switches the robot off during its own boot |
| 2 | Clocks, then `IWDG` | The watchdog should be running before anything that can hang |
| 3 | Drive `MOT_nSLEEP` low and `RELAY_EN` low — **explicitly**, not by omission | Reset state and intent should not have to be told apart by reading a datasheet |
| 4 | ADC, `VREFINT`, first battery reading | Refuse to arm on a pack already below the warning threshold |
| 5 | I2C: INA226 `CAL`, then the two ToF sensors' address sequence (§7) | |
| 6 | SPI: BMI088 accelerometer **and** gyro, both chip selects | |
| 7 | Read `ESTOP_SENSE`. **If it reads pressed, stay in the safe state** | The button may still be latched down from the last run |
| 8 | Encoders, timers, then — and only then — `MOT_nSLEEP` high and `RELAY_EN` high | Arming is the last thing that happens, never the first |

⏱ **Step 1 has a 512 ms deadline.** The `LTC2954ITS8-2` turns the board on and
then expects `KILL` to be high; if it is not, it switches the board back off.
`R43` makes that deadline independent of how fast firmware boots — **but only
for as long as firmware does not actively drive the pin low.**

---

## 4 · The four ways the motors stop

| | Path | Time | Survives a hung MCU? |
|---|---|---|---|
| **1 · Fast** | firmware → `MOT_nSLEEP` low → four H-bridges Hi-Z | **microseconds** | No |
| **2 · Hard** | firmware → `RELAY_EN` low → relay opens → `VM` gone | 5–10 ms | No |
| **3 · Button** | e-stop contact A opens → `Q2`'s gate falls → relay opens | 5–10 ms | **Yes — no firmware in the path** |
| **4 · Reset** | watchdog or `NRST` → the pull resistors in §2 | reset time | **Yes** |

**Paths 1 and 2 always fire together.** Path 1 does the stopping; path 2 is
the backstop for the one case path 1 cannot cover — a driver that has failed
shorted. No event justifies one without the other.

---

## 5 · The requirements

### Power and shutdown

| | Requirement |
|---|---|
| **FS-1** | **`PC12` (`PWR_KILL`) must have its output register set high before the pin is switched to output mode.** The reset value of `ODR` is 0, so configuring the pin as a push-pull output first drives `KILL` low and the `LTC2954` switches the robot off in the middle of its own boot. Safer still: configure it **open-drain**, so the pin can only ever pull down deliberately |
| **FS-2** | Never assert `PWR_KILL` as a fault response. It is a *user* shutdown — a robot that powers itself off cannot report why it did |
| **FS-3** | `PWR_INT` (PD2, EXTI2) means **the user asked to shut down**. Handle it as: enter the safe state → tell the host over USB → wait for the host to confirm or time out → *then* assert `PWR_KILL` |
| **FS-4** | Below **11.0 V** pack, send the host a shutdown request and sound the buzzer. The BMS cuts at **10.0 V**, and the ~20 minutes between them exist so the mini PC's filesystem survives. Use a running average — a motor inrush dip must not trigger it |
| **FS-5** | Never arm the motors on a pack already below 11.0 V |

### Stopping

| | Requirement |
|---|---|
| **FS-6** | Every stop drives **both** `MOT_nSLEEP` low **and** `RELAY_EN` low. Never one alone |
| **FS-7** | `ESTOP_SENSE` (PC15, EXTI15) low = **button pressed**. The contacts are normally closed, so an unplugged or cut cable also reads pressed. **That is correct and must not be "fixed"** |
| **FS-8** | After an e-stop, **do not re-arm automatically.** Require the button released *and* an explicit command from the host. A robot that restarts itself when the button pops back up is the classic industrial injury |
| **FS-9** | `TOF_INT` (PB5, EXTI5) is the **firmware-level e-stop** — the whole reason the ToF sensors are on the STM32 and not on the mini PC. It must stop the robot without waiting for Linux, USB, or Nav2 |
| **FS-10** | `MOT_nFAULT` (PC11, EXTI11) is wired-OR from all four drivers, so it says *a* driver faulted, never *which*. Stop first, diagnose second — `IPROPI` and the encoders identify the wheel afterwards |
| **FS-11** | Loss of host communication for a configurable timeout is a stop condition. The mini PC crashing must not leave the wheels turning |
| **FS-12** | `EN` = 0 **brakes** on the DRV8874, it does not coast (datasheet Table 3). Wanting a wheel to freewheel means `nSLEEP` low, not zero duty — know which one is being asked for |

### Watchdog

| | Requirement |
|---|---|
| **FS-13** | `IWDG` enabled, fed from **one place** — the main control loop, never a timer interrupt. A watchdog fed by an interrupt keeps a dead main loop alive, which is worse than no watchdog |
| **FS-14** | The hard-fault handler drives `MOT_nSLEEP` and `RELAY_EN` low and then spins, letting the watchdog reset the chip. It must not try to log over I2C or USB first |

---

## 6 · The constants — computed here so they are computed once

Every number below comes from a component value on the schematic. If a
component value changes, this table is where the change lands, and firmware
reads from here.

### Battery — `BAT_SENSE`, PA4, ADC1_IN4

Divider `R47` 15 kΩ / `R48` 3.9 kΩ, ratio **0.20635**.

| | |
|---|---|
| Scale | **3.905 mV per count**, at a 3.300 V reference |
| Full scale | 15.99 V — 14.6 V sits at **3739** counts, with room above |
| Warning, 11.0 V (FS-4) | **2817** counts |
| BMS cutoff, 10.0 V | **2561** counts |

### Motor current — `IPROPI_M1`–`M4`, PA5 / PB0 / PB1 / PC4

`A_IPROPI` = 450 µA/A into `R_IPROPI` = 1.5 kΩ → **0.675 V per amp**.

| | |
|---|---|
| Scale | **1.194 mA per count** |
| Full scale | **4.889 A** — above the 3 A stall, below the driver's own trip |
| Cruise, 0.54 A | 452 counts |
| Stall, 3.0 A | 2513 counts |
| Driver `ITRIP`, ≈3.5 A | 2932 counts — **a hardware limit, not a firmware one** |

⚠️ `IMODE` is strapped for quad-level 1, so the driver **chops** at `ITRIP`
and does **not** raise `nFAULT` for it. Sustained current near 2513 counts is
a stalled wheel that firmware has to notice on its own; `nFAULT` will not
tell it.

### Pack current and power — INA226, I2C `0x40`

Shunt `R44` = **1 mΩ** (Vishay `WSKW06121L000FEA`, Kelvin).

| | |
|---|---|
| `CAL` register | **2048** |
| Current LSB | **2.5 mA** — exactly the shunt ADC's own resolution at 1 mΩ, so no bits are invented |
| Power LSB | **62.5 mW** |
| Bus voltage LSB | 1.25 mV, range to 40.96 V |
| Current range | ±81.9 A, against a 20 A peak rail |

🔴 **`CAL` is a function of the shunt, and the shunt changed.** It was 2 mΩ
until 2026-09-02, and `CAL` = 1024 was correct for that part. **Against the
1 mΩ part now fitted, `CAL` = 1024 makes the chip report exactly half the true
current** — an over-current or over-discharge check written that way reads 6 A
while 12 A flows. Anything that sets `CAL` must compute it from the shunt
value, never carry a number forward.

### The reference itself

The LQFP-64 F446 has **no separate `VREF+` pin** — it is bonded to `VDDA`. So
every ADC reading above is ratiometric to the `+3V3_MCU` LDO output, and that
LDO's tolerance appears directly as error in the battery and current readings.

**Measure `VREFINT` (ADC channel 17) against its factory calibration value and
scale from the result**, instead of assuming 3.300 V. It costs one extra
conversion and takes the LDO out of the measurement.

---

## 7 · Pins with a trap in them

| Pin | Trap |
|---|---|
| **PB3** `MOT_nSLEEP` | Comes out of reset as `JTDO`, in alternate-function mode. Debug with **SWD only** — enabling full JTAG takes this pin, and with it the fast stop |
| **PB4** `TOF1_XSHUT` | Comes out of reset as `NJTRST` **with a pull-up**, so the front ToF is already running before firmware starts. Both sensors power up at the same I2C address, so the address sequence must begin by driving *both* `XSHUT` lines low — not by assuming they are still held in reset |
| **PC10** `TOF2_XSHUT` | Plain GPIO, floating at reset — so the two ToF sensors do **not** start in the same state as each other |
| **PC12** `PWR_KILL` | FS-1 |
| **PC13**–**PC15** | Behind the backup-domain switch: about 3 mA of drive, and slow. `LED_HB` is fine and `ESTOP_SENSE` is an input, so it cares even less. **Nothing that has to drive a real load belongs here** |
| **PB10** `RELAY_EN` | The relay coil draws 77 mA for as long as the robot drives — about 1.9 % of the pack over a run. It is a GPIO, so **a PWM hold after pull-in** cuts that to roughly a third. Optional, and free |
| **PA15** | The only spare pin, and it comes out of reset pulled up |

---

## 8 · Bench mode

⚠️ **With `J15` empty the motors cannot run** — both e-stop contacts are
normally closed, so an absent button is a pressed button. For bench work:

- **a shunt across `J15` pins 1–2** restores the relay's gate drive
- **a shunt across `J15` pins 3–4**, or handle `ESTOP_SENSE` reading pressed
  inside a deliberate bench mode

**A bench mode must announce itself** — on the debug UART, on the OLED, and
with the buzzer. It must never be the default build, and it must never be
reachable by accident.

---

## 9 · Still open

| | Blocked on |
|---|---|
| Exact `LTC2954ITS8-2` timing beyond the 512 ms `KILL` deadline — the forced-off hold time, and what the part does if `KILL` is never asserted after `INT` | Reading the datasheet at firmware time. The 512 ms figure is the one this board was designed around; it is recorded in [board-design.md](board-design.md) |
| Encoder counts per output revolution | **Bench measurement.** The JGB37-520's hall PPR is recorded nowhere in this repo, and it should be counted on a real motor rather than taken from a vendor page |
| Host protocol — the shutdown request of FS-3 and FS-4, and the comms timeout of FS-11 | The ROS2 phase, which is not open |
| Measured motor stall current | Bench list. `R_IPROPI` and `V_REF` were sized against a 3 A datasheet figure |
