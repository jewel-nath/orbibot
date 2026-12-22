# Sourcing — JLCPCB assembly

**Status: audited 2026-08-31; IMU line re-sourced 2026-09-01.** Every component on the board was matched
against JLCPCB's catalogue (780,423 parts, queried offline from Konnect's local
cache). **56 of 58 lines are sourced**, covering **150 of the 152** components
that get assembled.

This document exists because the board is going to **JLCPCB with PCBA**, which
turns "is this a good part?" into "is this a good part *that JLCPCB stocks*?"
Nothing before this pass had checked the second half.

---

## The build split

| | Count | Who fits it |
|---|---|---|
| **SMD** | 156 | **JLCPCB assembles** |
| **Through-hole** | 14 | **Hand-soldered** — 6× JST-PH 6-pin, 3× JST-PH 4-pin, 3× pin header, 2× terminal block |
| **Through-hole** | +1 | `K1`, the relay |
| Bare test pads | 5 | nothing to buy — `TP1`–`TP5` are copper |
| **Total** | **176** | |

*Counts re-derived from the sheets on 2026-09-02, after the e-stop port added
four SMD passives and a third JST-PH 4-pin connector.*

**Every through-hole part is a connector, plus the relay.** Letting JLCPCB do
the SMT and hand-soldering the rest is the cheaper and simpler order: JLCPCB's
through-hole assembly costs more and its through-hole catalogue is much
thinner, while 2.0 mm-pitch connectors and a relay with six fat terminals are
the most forgiving hand-soldering there is.

**This also demotes the `K1` blocker.** A hand-soldered relay never has to be
in JLCPCB's library at all — it still needs a footprint for the board, but it
is no longer a sourcing question. See [footprints.md](footprints.md).

## Basic, Preferred, Extended — where the money is

JLCPCB charges a **one-time feeder fee (~$3) per Extended part**, and nothing
for **Basic** or **Preferred**. With 58 distinct lines that difference is worth
real money, so the selection is tier-first: a free Basic part beats a nicer
Extended one unless the design actually needs the difference.

| Tier | Lines | |
|---|---|---|
| **Basic** | **31** | no fee |
| **Preferred** | **1** | no fee |
| Extended | 24 | ~$72 in feeder fees |
| Not yet chosen | 2 | |

Parts cost for one board, sourced lines only: **~$52**.

⚠️ **Eight of those lines were Extended until the selection logic was
corrected.** The first pass ranked dielectric quality above the fee tier, so a
10 µF 0805 X7R Extended part beat the Basic X5R one — eight times over, for
about $24 and no engineering benefit at this board's temperature range. Tier
now outranks dielectric, and dielectric only breaks ties within a tier.


---

## The part numbers are in the schematic — 2026-09-02

Until now this file was the only place a part number existed, and **three of
176 components** carried one in KiCad. That is a second source of truth waiting
to drift, and JLCPCB's assembly service cannot read a Markdown table.

**Every component that has a chosen part now carries `LCSC` and `MPN` fields in
the sheets** — 169 of them, written through the Konnect MCP tools and verified
component-by-component against the table below. The seven without are the five
bare test pads, which are copper and have nothing to buy, and `J1` and `BZ1`,
which are still to choose.

The hand-soldered connectors were not in this audit, because JLCPCB does not
fit them. They are looked up in the same catalogue anyway, so the board can be
ordered from one list:

| Part | LCSC | Fits |
|---|---|---|
| JST `B6B-PH-K-S(LF)(SN)`, 6-pin vertical | `C131342` | `J5`–`J10` |
| JST `B4B-PH-K-S(LF)(SN)`, 4-pin vertical | `C131334` | `J11`, `J13`, `J15` |
| `PZ254V-11-04P`, 2.54 mm 1×4 header | `C2691448` | `J2`–`J4` |
| `WJ500V-5.08-2P`, 5.08 mm 2-pin terminal block | `C8465` | `J12`, `J14` |
| Fujitsu `FBR53ND12-Y-HW-RW` relay | `C1222338` | `K1` |

### Regenerating the BOM

The BOM is **not committed** — it is generated from the sheets, so it cannot go
stale:

```bash
kicad-cli sch export bom \
  --fields 'Reference,Value,Footprint,LCSC,MPN' \
  --labels 'Designator,Comment,Footprint,LCSC Part #,MPN' \
  --group-by 'Value,Footprint,LCSC' \
  -o bom.csv circuit/orbibot-controller.kicad_sch
```

Those column names are the ones JLCPCB's assembly upload expects, so the file
goes up as it comes out. It currently produces **78 grouped lines**.

---

## The mapping — every sourced line

| Qty | Value | Package | LCSC | Tier | Stock | Part |
|---|---|---|---|---|---|---|
| 29 | 100nF | 0603 | `C14663` | **Basic** | 69,972,820 | CC0603KRX7R9BB104 |
| 17 | 1k | 0603 | `C21190` | **Basic** | 32,375,218 | 0603WAF1001T5E |
| 8 | 100R | 0603 | `C22775` | **Basic** | 15,144,458 | 0603WAF1000T5E |
| 8 | 10k | 0603 | `C25804` | **Basic** | 32,776,417 | 0603WAF1002T5E |
| 6 | 100k | 0603 | `C25803` | **Basic** | 23,677,379 | 0603WAF1003T5E |
| 5 | 10uF | 0805 | `C15850` | **Basic** | 7,946,216 | CL21A106KAYNNNE |
| 4 | 1.5k | 0603 | `C22843` | **Basic** | 3,284,497 | 0603WAF1501T5E |
| 4 | 10nF | 0603 | `C57112` | **Basic** | 9,220,624 | 0603B103K500NT |
| 4 | 1uF | 0805 | `C28323` | **Basic** | 4,276,243 | CL21B105KBFNNNE |
| 4 | 22nF | 0603 | `C21122` | **Basic** | 1,349,995 | CL10B223KB8NNNC |
| 2 | 10R | 0603 | `C22859` | **Basic** | 10,310,569 | 0603WAF100JT5E |
| 2 | 12pF | 0603 | `C38523` | **Basic** | 911,096 | CL10C120JB8NNNC |
| 2 | 2.2k | 0603 | `C4190` | **Basic** | 3,616,216 | 0603WAF2201T5E |
| 3 | 4.7k | 0603 | `C23162` | **Basic** | 28,991,511 | 0603WAF4701T5E |
| 2 | 4.7uF | 0805 | `C1779` | **Basic** | 2,863,983 | CL21A475KAQNNNE |
| 2 | 5.1k | 0603 | `C23186` | **Basic** | 17,338,325 | 0603WAF5101T5E |
| 1 | 0R | 0603 | `C21189` | **Basic** | 22,581,061 | 0603WAF0000T5E |
| 1 | 12k | 0603 | `C22790` | **Basic** | 1,738,758 | 0603WAF1202T5E |
| 1 | 15k | 0603 | `C22809` | **Basic** | 5,055,115 | 0603WAF1502T5E |
| 1 | 1N4148W | SOD-123 | `C81598` | **Basic** | 1,819,700 | 1N4148W |
| 1 | 22pF | 0603 | `C1653` | **Basic** | 3,340,445 | CL10C220JB8NNNC |
| 1 | 25MHz | SMD3225-4P | `C9006` | **Basic** | 169,810 | X322525MOB4SI |
| 1 | 3.9k | 0603 | `C23018` | **Basic** | 1,249,625 | 0603WAF3901T5E |
| 1 | 330R | 0603 | `C23138` | **Basic** | 4,846,953 | 0603WAF3300T5E |
| 1 | 5V_ON | 0603 | `C2286` | **Basic** | 5,277,766 | KT-0603R |
| 1 | AO3400A | SOT-23 | `C20917` | **Basic** | 1,133,828 | AO3400A |
| 1 | BOOT0 | SMD | `C318884` | **Basic** | 942,637 | TS-1187A-B-A-B |
| 1 | HEARTBEAT | 0603 | `C2286` | **Basic** | 5,277,766 | KT-0603R |
| 1 | MMBT3904 | SOT-23 | `C20526` | **Basic** | 465,575 | MMBT3904(RANGE:100-300) |
| 1 | RESET | SMD | `C318884` | **Basic** | 942,637 | TS-1187A-B-A-B |
| 1 | VM_ON | 0603 | `C2286` | **Basic** | 5,277,766 | KT-0603R |
| 1 | 18V | SOD-123 | `C19077414` | **Preferred** | 842,017 | BZT52C18 |
| 4 | 47uF/25V | 1210 | `C7432791` | Extended | 165,033 | HGC1210R5476M250NSVK |
| 4 | 5A/30V | 2920 | `C19078763` | Extended | 44,229 | 2920L500/30GR |
| 4 | DRV8874PWP | HTSSOP-16 | `C1855818` | Extended | 10,664 | DRV8874PWPR |
| 2 | 10uF/50V | 1210 | `C5156756` | Extended | 496,998 | FS32X106K101EGG |
| 2 | 47uF/16V | 1210 | `C5440143` | Extended | 144,939 | CS3225X7R476K160NRL |
| 2 | TLV1117-33 | SOT-223 | `C42411812` | Extended | 2,368 | TLV1117-33IDCYR-HXY |
| 1 | 16.2k | 0603 | `C22885` | Extended | 117,469 | 0603WAF1622T5E |
| 1 | 1N4007 | SMA | `C20754788` | Extended | 1,446,686 | 1N4007 M7 |
| 1 | 24.9k | 0603 | `C2930080` | Extended | 752,294 | FRC0603F2492TS |
| 1 | 1mR 1W | 0612 | `C1517439` | Extended | 9,266 | WSKW06121L000FEA |
| 1 | 33.2k | 0603 | `C2933200` | Extended | 108,908 | FRC0603F3322TS |
| 1 | 4.7uH | SMD,7.7x6.6mm | `C47327217` | Extended | 46,029 | APS0650M4R7A |
| 1 | 470uF/25V | SMD,D8xL10mm | `C46550466` | Extended | 145,227 | MA25V470M8x10 |
| 1 | 500mA/72V | 1812 | `C42376300` | Extended | 9,540 | 1812L050/72GR |
| 1 | 7A/16V | 2920 | `C22363535` | Extended | 7,420 | 2920L700/16GR |
| 1 | BMI088 | LGA-16 | `C194919` | Extended | 6,345 | BMI088 |
| 1 | INA226 | MSOP-10 | `C49851` | Extended | 81,612 | INA226AIDGSR |
| 1 | LM61460AANRJRR | VQFN-14 | `C2864505` | Extended | 1,744 ⚠️ | LM61460AANRJRR |
| 1 | LTC2954ITS8-2 | TSOT-23-8 | `C580656` | Extended | 885 ⚠️ | LTC2954ITS8-2#TRPBF |
| 1 | SMAJ15A | SMA | `C353478` | Extended | 44,700 | SMAJ15A |
| 1 | STM32F446RET6 | LQFP-64 | `C69336` | Extended | 558 ⚠️ | STM32F446RET6 |
| 1 | USBLC6-2SC6 | SOT-23-6 | `C2687116` | Extended | 103,654 | USBLC6-2SC6 |
| 1 | power path 40V 10mR | TO-252 | `C5443652` | Extended | 31,395 | AP40P04K |
| 1 | rev-prot 40V 4.1mR | TO-252 | `C53055310` | Extended | 4,969 | HB04N060S |
| 1 | **5V active** | SMD | — | **none** | — | ⛔ still to choose |
| 1 | **USB-C** | SMD | — | **none** | — | ⛔ still to choose |

---

## What the audit found — five things that block layout

Each of these changes a **footprint**, which is why the audit had to run before
placement rather than after it.

### 1 · The Kelvin shunt is effectively unavailable — closed 2026-09-02

`R44` was drawn on `R_Shunt_Vishay_WSK2512` — a **4-terminal** land pattern,
chosen deliberately so the INA226 taps the shunt outside the current path.

**`WSK25122L000FEA`, the exact 2 mΩ part, has 51 in stock.** The whole WSK2512
range is in double digits. It cannot be assembled.

| Option | Cost |
|---|---|
| **2-terminal 2 mΩ** — `C7420017` FPM253WFR002TML, 147,703 in stock, ±1% | Footprint changes to a plain 2512. **Kelvin sensing is lost** — the sense traces must instead meet the pad edges by layout discipline |
| **Vishay `WSKW06121L000FEA`** (`C1517439`, 9,266 in stock, $0.85) — 1 mΩ, still 4-terminal | **Chosen.** Keeps Kelvin, JLCPCB assembles it, and KiCad already ships the land pattern |
| Hand-solder the WSK2512 | Keeps the value exactly, one more hand-soldered part |

**Decided: the `WSKW0612`.** The property worth protecting was the Kelvin
connection, not the 2 mΩ *value* — so the value moved and the topology stayed.

At 1 mΩ the shunt reads **12 mV at 12 A and 20 mV at the 20 A peak**, still
well inside the INA226's ±81.92 mV window, and the converter's 2.5 µV LSB gives
**2.5 mA of resolution** — two orders of magnitude finer than anything this
robot needs to know. Halving the resistance also halves the burden voltage and
the heat: **0.14 W continuous instead of 0.29 W**, and 0.40 W instead of 0.80 W
at peak, which is why a 1 W part sits comfortably here.

⚠️ **Firmware pays for this with one constant** — the INA226 `CAL` register,
which encodes the shunt value.

A genuine 4-terminal part was worth hunting for. Vishay's `WSK1216`
(`C844476`, 1 mΩ, **3 W**, ±50 ppm/°C) is the better resistor on paper, but
KiCad ships no footprint for it and it would have to be authored; the
`WSKW0612` is the same manufacturer and topology, needs no drawing, and has six
times the stock.

### 2 · The bulk capacitor is the wrong can size — closed 2026-09-03

`C37` was drawn on `CP_Elec_10x10` (⌀10 × 10 mm). Every stocked 470 µF/25 V SMD
aluminium is **⌀8 × 10 mm** (`C46550466`, 145,227 in stock). **Now on
`Capacitor_SMD:CP_Elec_8x10`**, which KiCad ships.

### 3 · The inductor is drawn for a part that does not carry the current — closed 2026-09-03

`L1` was on the Bourns `SRP7028A` land, 7.3 × 6.6 mm. The stocked 4.7 µH parts
that carry the buck's 6 A are **7.7 × 6.6 mm** — `C47327217` APS0650M4R7A,
24.7 mΩ, 46,029 in stock.

⚠️ **This entry had the two current ratings the wrong way round.** It read
"7.07 A saturation / 10.1 A rms". The Coilank APS-series datasheet is explicit —
*"DC current (Irms) that will cause an approximate ΔT of 40 °C"* and *"DC
current (Isat) that will cause Lo to drop approximately 40 %"* — and the
APS0650M4R7A line reads **Irms 7.07 A, Isat 10.1 A**. LCSC's product page
confirms Isat 10.1 A. It is the right way round that matters: **the rule is
Isat ≥ the buck's high-side current limit (~9–10 A), and 10.1 A clears it**,
where 7.07 A would not have.

**The land had to be authored** — `orbibot:L_Coilank_APS0650_7.7x6.6mm`. KiCad
ships nothing for this outline, and the Bourns land is not a substitute: both
span 8.4 mm with 3.5 mm-tall pads, but Bourns leaves a **2.5 mm gap** where the
APS0650 wants **3.6 mm**, so its pads would run 0.9 mm in under the moulded
core. From the datasheet's own land drawing (F = 8.4 span, G = 3.5 pad height,
H = 3.6 gap): **2.4 × 3.5 mm pads at ±3.0 mm**, which puts 0.35 mm of toe and
heel around a 1.7 mm terminal — a textbook land.

### 4 · The tactile switches may not match their footprint — closed 2026-09-03

`SW1`/`SW2` were drawn on Panasonic `EVQPUJ/EVQPUA`, a 3.5 × 2.9 mm body with
pads at ±2.625 / ±0.85 mm. The Basic part `C318884` TS-1187A is **5.1 × 5.1 mm**
with pads at ±3.0 / ±1.875 mm — not close, and it would not have soldered.

**KiCad ships the exact land**: `Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A`,
which names the same XKB datasheet. Both footprints number their four pads as
two nets, 1 and 2, so the swap needed no rewiring.

### 5 · `Q3` and `Q4` — the open check failed, and both parts changed

The footprint was never the problem: `TO-252-3_TabPin2` carries pads 1, 2 and 3
plus a 6.4 × 5.8 mm tab on pin 2, so it takes a TO-252-2L part as happily as a
3-lead one. **The `Rds(on)` check the audit deferred is what failed.**

| | Was | Now | Why |
|---|---|---|---|
| `Q3` reverse-protect NMOS | `C341717` NCEP1520K, **65 mΩ** | **`C53055310` HB04N060S, 4.1 mΩ**, 40 V / 85 A, ±20 V Vgs, 4,969 in stock, **$0.246** | See below |
| `Q4` power-path PMOS | `C7499852` 40P30, **25 mΩ** | **`C5443652` AP40P04K, 10 mΩ**, 40 V / 40 A, 31,395 in stock, $0.254 | Same fault, smaller |

**`Q3` at 65 mΩ was a defect twice over.** It sits low-side, source on `GND` and
drain on `PACK_RTN`, so its resistance is in the **ground return of the whole
board**:

| | 65 mΩ | **4.1 mΩ** |
|---|---|---|
| Dissipation at 4 A | 1.04 W | **0.07 W** |
| Dissipation at 12 A (four wheels stalled) | **9.36 W** | **0.59 W** |
| Board GND lifted above pack negative, 4 A | 260 mV | **16 mV** |
| Board GND lifted above pack negative, 12 A | **780 mV** | **49 mV** |

9.36 W in a DPAK is not survivable, and the ground shift is the quieter
problem: the battery divider `R47`/`R48` measures `VBAT` against **board** GND,
so 780 mV of offset is a 5 % error on a 14.6 V reading — arriving exactly when
the robot is stalled and the reading matters most. The replacement is **16 times
lower and costs less than the part it replaces**.

`Q4` is the same fault an order smaller: 3.6 W at a 12 A stall, against 1.44 W
for the AP40P04K. Both keep the **40 V** class the audit chose against the TVS's
24.4 V clamp, and both keep the same land.

## Four parts are thin in stock

Not blockers, but they decide themselves if left too long.

| Part | Stock | |
|---|---|---|
| ~~`ICM-20948`~~ | ~~128~~ | **Resolved 2026-09-01 — replaced by the Bosch `BMI088`** (`C194919`, 6,345 in stock, $10.08). TDK put the ICM-20948 end-of-life, so no stock number could have made it safe. See [components.md](components.md) → *IMU* |
| `LTC2954ITS8-2` | 885 | The soft power switch |
| `STM32F446RET6` | 558 | The MCU |
| `LM61460AANRJRR` | 1,744 | The 5 V buck — and one of the two footprints authored for this board |

## Two lines still to choose

| | |
|---|---|
| `J1` USB-C receptacle | The schematic names a specific 16-pin part; needs matching against what JLCPCB stocks in that exact land pattern |
| `BZ1` 5 V active buzzer | Height and footprint both matter; pick against the real part |

## One thing to check that is not a part

`Y1` is `C9006`, a **12 pF load** crystal, and `C9`/`C10` are 12 pF. With
`CL = C/2 + Cstray`, 12 pF caps give the crystal about 10 pF, not 12. The error
is tens of ppm against USB Full Speed's ±2500 ppm budget, so **it does not
break anything** — but 16 pF caps would be exactly right, and they cost the
same. Worth changing while the schematic is open.

## Assembly constraints to carry into layout

- **Keep every SMD part on the top side.** Single-side assembly is
  substantially cheaper than double, and nothing here needs a bottom side.
- **Leave edge clearance for JLCPCB's rails, and place fiducials.**
- **Confirm 2 oz outer copper is available with PCBA** at order time, together
  with the minimum trace/space that comes with it — see
  [layout-rules.md](layout-rules.md).

## How this was produced

`bom.py`, `match.py` and `audit.py` in a scratch folder: the BOM is read
straight from the four schematic sheets, resistors and capacitors are matched
**numerically** (parsed from the description, not by string), and everything
else by manufacturer part number. Re-runnable against a refreshed catalogue.

⚠️ **The LCSC numbers are not in the schematic yet.** Only `U1` carries one.
Until each component gets an `LCSC` property, a BOM export is not usable for
assembly — that is the next pass.
