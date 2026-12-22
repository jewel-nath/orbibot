# Battery Pack Specification — OrbiBot v2

A self-contained brief for a pack builder. Everything here is derived from the
measured current budget below, not estimated.

**Send the "Specification" section to the vendor. The rest is our working.**

---

## What the robot is

A 4-wheel-drive indoor autonomous mobile robot, ~5.6 kg, 280 × 260 × 177 mm.
It carries an x86 mini PC, four 12V gearmotors, a LiDAR, a depth camera and a
small STM32 control board. It runs for hours at a time indoors and is charged
between sessions.

---

## Measured current budget

Motor current is derived from the torque the chassis actually needs
(`chassis/components.md` → *Torque calculation*), not from the stall rating.

### Per motor, JGB37-520 1:30 at 12V

| Condition | Torque | Current | ×4 |
|---|---|---|---|
| Free running | 0 | 0.30 A | 1.20 A |
| Cruising on the flat | 0.42 kg·cm | 0.54 A | **2.15 A** |
| Turning in place (mecanum) | 1.26 kg·cm | 1.01 A | **4.04 A** |
| 15° slope | 1.81 kg·cm | 1.32 A | 5.27 A |
| Wheel jammed (fault) | 4.80 kg·cm | 3.00 A | **12.00 A** |

### By rail

| Rail | Load | Current | Power |
|---|---|---|---|
| **19V** | Mini PC idle | 0.53 A | 10 W |
| | Mini PC typical | 1.58 A | 30 W |
| | **Mini PC maximum** | **3.42 A** | **65 W** |
| **12V (pack)** | 4 motors cruising | 2.15 A | 26 W |
| | 4 motors turning | 4.04 A | 48 W |
| | 4 motors stalled (fault) | 12.00 A | 144 W |
| **5V** | ~~RPLIDAR A1~~ — **moved 2026-08-29** to the mini PC's USB, so its 2.5 W is now inside the 65 W above, not beside it | — | — |
| | Relay coil | 0.07 A | 0.4 W |
| | Encoders ×4 | 0.04 A | 0.2 W |
| | Buzzer | 0.03 A | 0.2 W |
| | Feed to the 3.3V LDO | 0.35 A | 1.8 W |
| **3.3V** | STM32F411 | 0.05 A | |
| | 2× VL53L5CX | 0.20 A avg, 0.30 A peak | |
| | BMI088 + INA226 | 0.004 A | |

The RealSense D435 is **not** on this list — it is USB-powered from the mini
PC, so it sits inside the 65W figure rather than beside it.

### What the cells actually see

Boost efficiency taken at 90%.

| Scenario | at 12.8V | at 10.0V (cutoff) |
|---|---|---|
| Idle, sitting still | 1.3 A | 1.7 A |
| Cruising | 5.2 A | 6.0 A |
| Turning while computing | 7.1 A | 7.9 A |
| **Worst realistic: PC max + turning** | **10.1 A** | **11.8 A** |
| Fault: PC max + all four wheels stalled | 18.1 A | 19.8 A |

### Runtime on 198 Wh

| | Draw | Runtime |
|---|---|---|
| Idle | 16.7 W | 11.9 h |
| Cruising | 67.5 W | **2.9 h** |
| Turning a lot | 92.7 W | **2.1 h** |

**2–3 hours of real driving.** Enough for development sessions. Doubling it
would mean 4S2P — another 1.2 kg on a robot already at 5.6 kg, which pushes
past what the 1:30 motors are rated to move. **Capacity stays as it is.**

---

## ⚠️ Finding that changes the board, not the pack

**The TB6612FNG motor driver on the reference design cannot run off this pack.**

| | |
|---|---|
| TB6612FNG **absolute maximum** VM | **15.0 V** |
| 4S LiFePO₄ at full charge | **14.6 V** |
| Margin | **0.4 V — 2.7%** |

That 0.4V is against an *absolute maximum*, the voltage beyond which the part
is damaged, not a recommended operating point. It leaves nothing for the
inductive spikes a brushed motor produces every time it is switched or
reversed. This is a plausible description of how v1's board died.

**Two ways out, and the pack spec depends on which:**

| | Effect on the pack |
|---|---|
| **A. Change the driver** to one rated ≥30V — **DRV8874** is the pick (37V) | Pack supplies **raw 4S** to the motors — simplest, most efficient. It also removes any voltage ceiling on the pack, which matters for the mass option below |
| B. Keep the TB6612FNG and regulate a 12V motor rail | The pack range 10.0–14.6V **straddles 12V**, so this needs a **buck-boost**, not a buck. More parts, more loss, more heat |

**Recommendation: A.** The pack stays simple, the motors run off raw cells at
full efficiency, and the driver gets 2–3× margin instead of 2.7%. It reopens
circuit open question 1, which had been closed on the assumption that current
was the only concern — voltage is the real one.

---

# Specification — for the pack builder

## Required outputs

| # | Output | Voltage | Continuous | Peak | Feeds |
|---|---|---|---|---|---|
| 1 | **Raw pack** | 10.0 – 14.6 V (4S LiFePO₄) | **12 A** | **20 A for 3 s** | Motors and the onboard 5V converter |
| 2 | **Regulated 19V** | 19.0 V ±5% | **3.5 A (65 W)** | 4 A | Mini PC, via a 5.5 × 2.5 mm barrel plug, **centre positive** |

Output 2 is a **step-up (boost)** from the pack — the pack is always below
19V, so no buck-boost is needed.

**Important on the 19V converter:** its input current is highest when the
battery is nearly flat, not when it is full. At the 10.0V cutoff it draws
**7.2 A** to deliver 65 W. Specify the converter for **≥8 A input and ≥100 W**,
with a heatsink — not "65 W".

## Two capacity options — please quote both

A **1 kg** pack was asked for. That is achievable, but not with LiFePO₄ at
this capacity: four 32140 cells weigh 1200 g before the BMS.

| | **A — LiFePO₄ (chosen)** | **B — Li-ion, ~1 kg target** |
|---|---|---|
| Configuration | 4S1P 32140 | 4S3P 18650 or 4S2P 21700 |
| Capacity | 15.5 Ah / **198 Wh** | ~10.5 Ah / **~155 Wh** |
| Pack + BMS + 19V converter | **~1.45 kg** | **~0.88 kg** |
| Cruising runtime | **2.9 h** | 2.3 h |
| Cycle life | **3000+** | ~500 |
| Full-charge voltage | 14.6 V | **16.8 V** |
| Cost | cells under test; ~2 680 ৳ if they must be replaced | new purchase |

**Option B takes ~570 g off a 5.57 kg robot.** That matters here — the motors
are rated by their maker for 4–6 kg on mecanum, and 5.0 kg sits more
comfortably inside that than 5.57 kg does.

**Option B is only safe once the motor driver is changed**, because 4S Li-ion
reaches 16.8 V — even further past the TB6612FNG's 15 V limit. With the
**DRV8874 at 37 V**, either option is fine: better than 2× margin even on the
Li-ion pack at full charge.

Please quote both.

## Cells and capacity

| | |
|---|---|
| Chemistry | **LiFePO₄** — chosen for safety and 3000+ cycle life |
| Configuration | **4S** (12.8 V nominal, 14.6 V full, 10.0 V cutoff) |
| Capacity | **15.5 Ah / 198 Wh** — four 32140 cells, **A-grade and capacity-matched** |
| Discharge requirement | 12 A continuous, 20 A for 3 s |

⚠️ **The existing four cells may be reusable — test before ordering any.** They
were charged at 13.0–13.5 V instead of 14.6 V, which leaves a LiFePO₄ cell near
20% and never triggers the BMS balancer, but does **no permanent damage**. If a
capacity test clears them the vendor can build around them. If new cells are
needed, ask for **A-grade, capacity-matched** ones — the 3000-cycle figure is
A-grade only, and "15 Ah 32140" is widely sold as a B-grade part really holding
8–10 Ah.

## Charging

| | |
|---|---|
| Charger | **14.6 V CC/CV, LiFePO₄** — *not* a Li-ion charger |
| Current | **5 A (0.33C) — ~3.8 h from empty.** 3 A (0.2C, ~6.2 h) is gentler on cycle life if an overnight charge is acceptable |
| Connector | **XT60**, or the vendor's standard — must carry 8 A |
| Charge while running | **Preferred.** Requires a common-port BMS — please confirm which type is fitted |
| Charger supplied? | Please quote with and without |

## Charge indicator

Required. In order of preference:

1. **Voltage or percentage display** on the pack
2. 4-LED bar gauge
3. Single bicolour LED (charging / charged)

## Protections required

| | |
|---|---|
| Over-charge | cut at 3.65 V per cell |
| Over-discharge | cut at 2.5 V per cell (10.0 V pack) |
| Over-current | **above 30 A** — not 20 A. Motors and the 19 V boost draw from the same pack, and they add: a four-wheel stall while the PC is at full load is **19.2 A** at the 10.0 V cutoff. A 20 A trip point sits right on that and would kill the mini PC mid-run |
| Short circuit | instant |
| Cell balancing | required |
| Temperature | required |
| Reverse polarity | required |
| **Fuse on the pack output** | **30 A** — the earlier 15 A figure was sized against the 11.8 A *realistic* worst case and would blow on the 19.2 A stall case. The BMS, not the fuse, is the fast over-current protection; per-branch fuses (20 A board, 10 A boost) do the discrimination |

## Mechanical

| | |
|---|---|
| Available envelope | **140 × 132.5 × 33 mm** on the robot's bottom deck — ⚠️ **corrected 2026-09-06** from 140 × 128 × 32, when the cells measured **Ø33 rather than Ø32**. Four across come to 132.5 (132 + ½ for the tab joining one cell to the next) |
| Orientation | Cells lying flat, in a single row of four |
| Mounting | Flat bottom face; a strap or bracket is acceptable |
| Mass budget | ~1.3 kg for cells and BMS |

If the 19V converter and charger cannot fit inside that envelope, **say so** —
they can live separately on the same deck, but we need their dimensions to
lay the plate out before it is laser-cut.

## Inrush

The 19V converter plus the mini PC draw a large surge at switch-on. Please
either include a **soft-start / precharge**, or tell us the inrush figure so
we can specify the main switch correctly.

---

## Questions to put to the vendor

1. Can you build this around our existing 4 × 32140 cells, or must they be yours?
2. Is your BMS common-port (charge and discharge on the same terminals)? Can it charge while the robot runs?
3. What are the finished dimensions and mass, including the 19V converter and charger?
4. What is the 19V converter's efficiency and its rated input current?
5. What inrush does the 19V output draw at switch-on?
6. Does the charge indicator show percentage or just a coarse state?
7. Price with and without the charger, and lead time.
