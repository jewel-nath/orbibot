# Footprints — the assignment pass

**Status: applied — 2026-08-31.** 169 `Footprint` fields were written into the
four sheets through the Konnect MCP tools, and every name was re-checked
against the installed KiCad 10 footprint libraries afterwards: all resolve to
a real `.kicad_mod`. Footprints take no part in ERC, so the result is
unchanged — **0 errors, 1 known `pin_to_pin` warning on `PB2`**.

**175 of 176 components carry a footprint.** Three footprints had to be
authored into this project's own library, `circuit/orbibot.pretty/` — `U10`'s
and `L1`'s, because KiCad does not ship those packages at all, and the
DRV8874's, because **the shipped footprint that looked right turns out to be
for a different TI land pattern** (see open item 3), and `K1`'s, because every
relay KiCad ships is a small-signal part. **There are no blanks left as of
2026-09-03.**

| | |
|---|---|
| Components | 176 |
| Footprint assigned | **176** — complete, 2026-09-03 |
| Footprints authored for this project | **4** — `U10`, `L1`, `U3`–`U6`, and `K1` |
| Components on a project-authored footprint | 7 — `U3`, `U4`, `U5`, `U6`, `U10`, `L1`, `K1` |
| Still open | **0 blanks.** One caveat remains inside `K1` — see below |

---

## Sizing policy, and why

**Signal passives are 0603.** It is the JLCPCB Basic-library sweet spot, it is
still reworkable by hand, and this board has no density problem — the outline is
an output of the layout, not a constraint. Bigger packages are used only where a
voltage or current rating forces them:

| Where | Size | Forced by |
|---|---|---|
| `C47`, `C48` — buck input, 10 µF **50 V** | 1210 | DC-bias derating. A 25 V part at 14.6 V loses most of its capacitance; the input cap of a 6 A buck cannot afford that |
| `C50`, `C51` — buck output, 47 µF 16 V | 1210 | TI's own 400 kHz design table calls for 2 × 47 µF ceramic |
| `C13`, `C18`, `C23`, `C28` — driver bulk, 47 µF/25 V | 1210 | Sits on `VM` at 14.6 V, so it needs a 25 V part |
| `C37` — 470 µF / 25 V pack bulk | `CP_Elec_8x10` | Electrolytic; no ceramic makes sense at this value. ⌀8 mm, not ⌀10 — every stocked part in this value is the smaller can |
| `R44` — 1 mΩ shunt | 0612 Kelvin | **4-terminal**, see below |
| `F1`–`F4`, `F6` — 5 A and 7 A polyfuses | 2920 | A PPTC at this current is physically large, and the rating was corrected on 2026-08-31 (see [board-design.md](board-design.md) → *The fuse ratings were wrong*) |
| `Q3`, `Q4` — ≥20 A FETs | TO-252 (DPAK) | 12 A continuous through the pack path. ⚠️ The land was fine; **the parts were not** — both were replaced on 2026-09-03 on `Rds(on)`, see [sourcing.md](sourcing.md) finding 5 |
| `L1` — 4.7 µH | 7.3 × 6.6 mm | Saturation current, see below |

### Three choices worth defending

**`R44` is a 4-terminal Kelvin shunt, not an ordinary chip resistor.**
`Resistor_SMD:R_Shunt_Vishay_WSKW0612` breaks the two sense pads out separately
from the two current-carrying pads. Fitting a plain 2-terminal part here would
put the sense connection in series with the current path and make the INA226
reading meaningless — the whole point of a milliohm shunt is that its signal is
tiny compared to any stray resistance.

⚠️ **The land pattern changed on 2026-09-02**, from
`R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm` to the 0612 one, when the shunt
became a **1 mΩ `WSKW06121L000FEA`**. The driver was availability, not geometry
— see [sourcing.md](sourcing.md). Both KiCad footprints number their pads the
same way, **1 and 4 carrying current, 2 and 3 sensing**, so the swap needed no
rewiring: `Device:R_Shunt` maps onto either one unchanged.

**`L1`'s land is authored, and it is 7.7 × 6.6 mm.**
TI's rule is that the inductor's saturation current must be at least the
device's **high-side switch current limit** — not the 6 A output rating. For the
LM61460 that is roughly 9–10 A, which rules out the 6 × 6 mm parts. The part
that clears it is the Coilank **`APS0650M4R7A`**, Isat 10.1 A, Irms 7.07 A,
24.7 mΩ.

KiCad ships no land for that outline, and the Bourns `SRP7028A` one it used to
sit on is not a substitute: same 8.4 mm span and 3.5 mm pad height, but a
**2.5 mm gap where this part wants 3.6 mm**, so its pads would reach 0.9 mm in
under the moulded core. `orbibot:L_Coilank_APS0650_7.7x6.6mm` takes the numbers
from the datasheet's own land drawing — **2.4 × 3.5 mm pads at ±3.0 mm**.

**The DRV8874 footprint is authored, not one of KiCad's nine.**
This started as a deferred check — "confirm the paste aperture before fab" —
and the check failed. KiCad ships nine `HTSSOP-16-1EP_4.4x5mm` variants, none
of which is the DRV8874's land pattern. Full working in open item 3 below.

---

## The full mapping

| Footprint | Qty | References | Values |
|---|---|---|---|
| `Resistor_SMD:R_0603_1608Metric` | 60 | R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, … | 0R, 1.5k, 100R, 100k, 10R, 10k, 12k, 15k, 16.2k, 1k, 2.2k, … |
| `Capacitor_SMD:C_0603_1608Metric` | 40 | C1, C2, C3, C4, C5, C9, C10, C11, C12, C14, C15, C16, C17, C19, C20, C21, C22, C24, C25, C26, C27, C29, … | 100nF, 10nF, 12pF, 22nF, 22pF |
| `Capacitor_SMD:C_0805_2012Metric` | 11 | C6, C7, C8, C40, C42, C54, C55, C56, C57, C59, C60 | 10uF, 1uF, 4.7uF |
| `Capacitor_SMD:C_1210_3225Metric` | 8 | C13, C18, C23, C28, C47, C48, C50, C51 | 10uF/50V, 47uF/16V, 47uF/25V |
| `Connector_JST:JST_PH_B6B-PH-K_1x06_P2.00mm_Vertical` | 6 | J5, J6, J7, J8, J9, J10 | MOTOR_M1, MOTOR_M2, MOTOR_M3, MOTOR_M4, TOF1_FRONT, … |
| `Fuse:Fuse_2920_7451Metric` | 5 | F1, F2, F3, F4, F6 | 5A/30V, 7A/16V |
| `TestPoint:TestPoint_Pad_D1.5mm` | 5 | TP1, TP2, TP3, TP4, TP5 | +3V3_MCU, +3V3_SENS, +5V, GND, VM_RAW |
| `orbibot:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.46x3.55mm_PWP0016J` | 4 | U3, U4, U5, U6 | DRV8874PWP |
| `Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical` | 3 | J11, J13, J15 | ESTOP, OLED_I2C, PWR_BUTTON |
| `Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical` | 3 | J2, J3, J4 | DEBUG_UART, SPARE_IO, SWD |
| `LED_SMD:LED_0603_1608Metric` | 3 | D1, D6, D7 | 5V_ON, HEARTBEAT, VM_ON |
| `Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A` | 2 | SW1, SW2 | BOOT0, RESET |
| `Diode_SMD:D_SMA` | 2 | D3, D4 | 1N4007, SMAJ15A |
| `Diode_SMD:D_SOD-123` | 2 | D2, D5 | 18V, 1N4148W |
| `Package_TO_SOT_SMD:SOT-223-3_TabPin2` | 2 | U11, U12 | TLV1117-33 |
| `Package_TO_SOT_SMD:SOT-23` | 2 | Q1, Q2 | AO3400A, MMBT3904 |
| `Package_TO_SOT_SMD:TO-252-3_TabPin2` | 2 | Q3, Q4 | power path 40V 10mR, rev-prot 40V 4.1mR |
| `TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal` | 2 | J12, J14 | 5V_OUT, PACK_IN |
| `Buzzer_Beeper:Buzzer_CUI_CPT-9019S-SMT` | 1 | BZ1 | 5V active |
| `Capacitor_SMD:CP_Elec_8x10` | 1 | C37 | 470uF/25V |
| `Connector_USB:USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A` | 1 | J1 | USB-C |
| `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm` | 1 | Y1 | 25MHz |
| `Fuse:Fuse_1812_4532Metric` | 1 | F5 | 500mA/72V |
| `Package_LGA:Bosch_LGA-16_4.5x3mm_P0.5mm_LayoutBorder7x1y_ClockwisePinNumbering` | 1 | U7 | BMI088 |
| `Package_QFP:LQFP-64_10x10mm_P0.5mm` | 1 | U1 | STM32F446RET6 |
| `Package_SO:MSOP-10_3x3mm_P0.5mm` | 1 | U9 | INA226 |
| `Package_TO_SOT_SMD:SOT-23-6` | 1 | U2 | USBLC6-2SC6 |
| `Package_TO_SOT_SMD:TSOT-23-8` | 1 | U8 | LTC2954ITS8-2 |
| `Resistor_SMD:R_Shunt_Vishay_WSKW0612` | 1 | R44 | 1mR 1W |
| `orbibot:Relay_SPST-NO_Fujitsu_FBR53-HW` | 1 | K1 | FBR53ND12-Y-HW-RW |
| `orbibot:L_Coilank_APS0650_7.7x6.6mm` | 1 | L1 | 4.7uH |
| `orbibot:Texas_VQFN-HR-14_4x3.5mm_P0.5mm_RJR0014A` | 1 | U10 | LM61460AANRJRR |

---

## The open items

### 1 · ~~`U10` — the LM61460 footprint has to be authored~~ — done

**`orbibot:Texas_VQFN-HR-14_4x3.5mm_P0.5mm_RJR0014A`**, authored 2026-08-31
into `circuit/orbibot.pretty/` (a new project footprint library, registered in
`circuit/fp-lib-table` under the same `orbibot` nickname the symbol library
already uses). The name follows KiCad's own convention for this package family
— compare the shipped `Texas_VQFN-HR-20_3x2.5mm_P0.5mm_RQQ0011A` — rather than
the placeholder this document originally reserved.

**How the geometry was obtained.** Reading dimensions off a rendered drawing
and deciding by eye which feature each one applies to is how footprints go
quietly wrong. Instead the pad outlines were pulled out of the datasheet PDF as
**vector geometry** (page 56, *Example Board Layout*, drawing 4223976/H): the
128 blue path segments stitch into exactly 14 closed shapes — 4 L-shaped corner
pads and 10 rectangles — and the drawing's own `SCALE: 25X` was confirmed
against pad 10, which measures 170.08 PDF units for a stated 2.4 mm, giving
70.866 units/mm exactly.

The origin was fixed **twice, independently**: the pad envelope's centre lands
at the same point as the `(1.85)` dimension measured from the left pad column
to the PKG centreline. Every other dimension the drawing states — `(0.45)`,
`(0.5)`, `(0.3)`, `(0.525)`, `(1)` — then falls out of the extracted geometry
with no residual.

Pin numbering was checked against **Figure 6-1** in the datasheet rather than
inferred from position, and it agrees: pin 10 (`SW`) is the 2.4 mm bar, `VIN1`
/`VIN2` and `PGND1`/`PGND2` are the symmetric pairs, and the four L-shaped pads
are the corner anchors 1, 5, 9 and 11.

**L-shaped pads are two overlapping rectangles sharing one pad number** — the
same technique KiCad's own library uses for this package family. The union area
of each pair was checked against the area of TI's polygon and matches exactly,
so the decomposition adds no copper and loses none.

⚠️ **One cosmetic gap.** KiCad writes `(duplicate_pad_numbers_are_jumpers no)`
on all 15,447 of its shipped footprints; the MCP tool that authored this one has
no way to emit that line, and a `.kicad_*` file is never text-edited here. `no`
is KiCad's own default when the line is absent, so the behaviour is correct as
written, and KiCad will add the line itself the first time the footprint is
saved from the footprint editor.

**Still open: there is no 3D model.** TI publishes a STEP for the RJR package;
it is worth attaching before the mechanical fit of the board is checked.

#### Why this package needed authoring at all

The LM61460 is in TI's **VQFN-HR-14 (RJR)**, a *HotRod* flip-chip package.
**KiCad 10 does not ship it** — the closest matches in `Package_DFN_QFN` are
ordinary VQFN parts with different pin counts and pitches, and none is a
substitute. KiCad ships VQFN-HR in **-10, -12 and -20** — but not -14.

Two things make it unlike a normal QFN:

- **HotRod packages have no exposed thermal pad.** Heat leaves through the
  pins themselves, which is why `VIN1`/`VIN2`, `PGND1`/`PGND2` and `SW` are
  duplicated. The footprint must give those pins real copper, and the layout
  must treat them as thermal paths, not just electrical ones.
- The pads are **not** a uniform peripheral ring; the HotRod layout is
  asymmetric. Copy the dimensioned drawing exactly.

Body is **4.0 × 3.5 mm**; the land pattern is wider than the body in both axes
(pads reach ±2.20 × ±1.95 mm), so the courtyard is 4.9 × 4.4 mm and there is no
room for a silkscreen outline along the sides. Silk is therefore four corner
ticks plus a filled pin-1 triangle, the closest of which clears the nearest pad
by 0.232 mm against KLC's 0.20 mm minimum.

### 2 · `K1` — authored 2026-09-03, with one hole shape still to cut

**The part is settled: Fujitsu `FBR53ND12-Y-HW-RW`, LCSC `C1222338`** — see
[board-design.md](board-design.md) → *The relay* for why. KiCad ships nothing
for it; every relay footprint in the library is a small signal relay (Schrack
RYII, AXICOM IM, FRT5), so this one was drawn from the datasheet like `U10`
was: **`orbibot:Relay_SPST-NO_Fujitsu_FBR53-HW`**.

| Checked | Result |
|---|---|
| Pad numbers | `13`, `14`, `A1`, `A2` — match `Relay:Relay_SPST-NO`'s pins exactly |
| Contacts paralleled | pads `13` and `14` each placed **twice**, one pad number, as the 40 A rating requires |
| Body | 15.7 × 12.3 mm ✓ |
| Courtyard | 16.2 × 12.9 mm, and it encloses both the body and every pad ✓ |
| Worst silk-to-pad clearance | **0.240 mm** against KLC's 0.20 mm ✓ — the silk outline is broken either side of the coil pads, which reach 0.05 mm past the body |

| Contact holes | **`0.6 × 2.5 mm` slots on pad `13`, `0.7 × 2.5 mm` on pad `14`**, long axis vertical, cut 2026-09-05 ✓ |

**The slots had to be cut by hand, and that was designed for.** No MCP tool can
emit `(drill oval …)`, and text-editing a `.kicad_mod` is forbidden, so the
footprint was authored with **round drills at the slot's width** — 0.6 and
0.7 mm. That is deliberately *too small* for the blade terminal: if the step
had been forgotten the part simply would not fit at hand-assembly, where an
over-large ⌀2.5 round hole would have looked fine and made a weak 12 A joint
instead. The four holes were cut to Fujitsu's dimensions in KiCad's footprint
editor on 2026-09-05 and verified against the library file — 4 × `drill oval`, every
hole inside its copper.

⚠️ **The board needed a second refresh, and got one.** The footprint editor
writes the *library*; the drill file is generated from the *board*, and
`orbibot-controller.kicad_pcb` kept `K1`'s pre-slot copy — round `0.6` and
`0.7` mm — until Tools → *Update Footprints from Library…* was run again on
2026-09-05. **Both now carry `oval 0.6 2.5` and `oval 0.7 2.5`, verified in
the board file.** The undersized placeholder drills did their job: the
omission announced itself as a `lib_footprint_mismatch` instead of reaching
the fab. Any future edit to a `.kicad_mod` needs the same second step.

Three things make it more than a routine through-hole part:

- **Six terminals in three different sizes** — COM 2.2 × 0.26 mm, N.O.
  2.2 × 0.4 mm, coil 1.0 × 0.3 mm — so the holes are slots, not one drill
  repeated. Fujitsu gives a dimensioned PC-board mounting-hole layout.
- **`#4` and `#5` must be shorted on the PCB**, and `#1`/`#2` are internally
  common. Following the symbol, that makes pads `13` (×2, the COM pair), `14`
  (×2, the N.O. pair) and `A1`/`A2` — duplicate pad numbers again, this time
  because the datasheet demands the short.
- ⚠️ Because same-numbered pads count as already connected, **KiCad will not
  raise a ratsnest for the `#4`–`#5` link**. Both pads land on `VM` and will
  normally be joined by the pour anyway, but the layout has to confirm it
  rather than assume it.

The symbol already on the sheet, `Relay:Relay_SPST-NO`, uses IEC terminal
marking (`13`/`14`/`A1`/`A2`) — the same convention as KiCad's own THT relay
footprints — so no new symbol is needed, only the mapping above.

#### ⛔ Blocked: no MCP tool can make a slotted hole

**The geometry is fully solved (below) but the footprint could not be
written.** `create_footprint` and `edit_footprint_pad` both take `drill` as a
single diameter; KiCad needs `(drill oval 2.5 0.6)` for a slot, and nothing in
the Konnect surface emits it. A `.kicad_*` file is never text-edited in this
project, so the block stops here rather than being worked around.

**Substituting round holes was considered and rejected.** A 0.26 mm-thick blade
in a ⌀2.5 mm round hole is loose, and this is the 40 A power path — the joint
quality is the entire reason the FBR53 was chosen over a cheaper relay. A bad
hole would give back what the part selection bought.

**Two ways forward:** draw it by hand in KiCad's footprint editor from the
table below (a few minutes' work, since every number is already solved), or
wait for a Konnect release that emits oval drills.

#### The solved geometry

Taken from Fujitsu's *PC Board Mounting Hole Layout*, pulled out as vector
geometry rather than read off the page. The drawing is **anisotropic** — it
exports at 6.278 units/mm in X but 5.772 in Y — which per-axis calibration
caught and which reading dimensions by eye would not have. Calibrated against
the slot widths (0.6, 0.7) in X and the slot length (2.5) in Y, then confirmed
by the body rectangle measuring exactly **15.7 × 12.3 mm**, and by every stated
spacing — `2.5`, `10.6`, `(1.25)`, `4`, `6`, `10` — falling out with no
residual.

⚠️ Fujitsu draws it as a **BOTTOM VIEW**; the table below is already mirrored
into the top view a KiCad footprint uses. Origin is the body centre.

| Terminal | Part pins | Pad number | Position (mm) | Hole | Copper pad |
|---|---|---|---|---|---|
| COM | 1, 2 | `13` ×2 | (+6.50, ∓2.00) | slot **2.5 × 0.6**, long axis vertical | ≈3.3 × 1.5 |
| N.O. | 4, 5 | `14` ×2 | (−6.60, ∓3.00) | slot **2.5 × 0.7**, long axis vertical | ≈3.3 × 1.6 |
| Coil | 3 | `A1` | (+4.00, −5.00) | round **⌀1.3** | ≈⌀2.4 |
| Coil | 6 | `A2` | (+4.00, +5.00) | round **⌀1.3** | ≈⌀2.4 |

Body outline 15.7 × 12.3 mm, 14 mm tall. Hole tolerances are `+0.1/−0` and the
layout tolerance is ±0.1. Courtyard ≈ 16.2 × 12.9 mm (the coil pads reach
±6.2 mm in Y, just past the body's ±6.15). The copper-pad sizes above are a
starting suggestion, not Fujitsu's — the datasheet specifies holes only.

### 3 · ~~DRV8874 paste aperture~~ — checked, and it failed

The DRV8874's package drawing is **`PWP0016J`** (TI 4223595/A, printed in the
datasheet). Reading it against KiCad's library:

| | copper EP | solder-mask window | paste area | signal pad | column |
|---|---|---|---|---|---|
| **TI `PWP0016J` — required** | 3.4 × 5 | **2.46 × 3.55, mask-defined** | **8.73 mm²** | 1.5 × 0.45 | ±2.9 |
| `EP3.4x5mm` *(what was assigned)* | 3.4 × 5 | 3.4 × 5 — the whole pad | 11.09 mm² in 12 windows | 1.05 × 0.45 | ±2.775 |
| `Mask2.78x3.37mm` | 3.4 × 5 | 2.78 × 3.37 | 6.09 mm² | 1.575 × 0.4 | ±2.8625 |
| `Mask2.46x2.31mm` | 3.4 × 5 | 2.46 × 2.31 | 3.68 mm² | 1.575 × 0.4 | ±2.8625 |
| `Mask2.66x2.46mm` | 3.4 × 5 | 2.66 × 2.46 | 4.24 mm² | 1.575 × 0.4 | ±2.8625 |
| `Mask3x3mm` | 3.4 × 5 | 3 × 3 | 4.45 mm² | 1.05 × 0.45 | ±2.775 |
| `EP3x3mm` | 3 × 3 | 3 × 3 | 5.86 mm² | 1.55 × 0.4 | ±2.875 |

**None of them is `PWP0016J`.** KiCad's variants carry `PWP0016C`,
`PWP0016M`, DRV8833 and DRV8800 patterns — read their `descr` fields and they
say so. The one that was assigned is the DRV8833's.

Two things were wrong with it, and both matter:

- **TI mask-defines this pad.** The copper land is 3.4 × 5 but the solder mask
  opening is only 2.46 × 3.55 — the drawing labels it *"SOLDER MASK DEFINED
  PAD"* and shades the rest *"METAL COVERED BY SOLDER MASK"*. The assigned
  footprint exposed the full 3.4 × 5, so molten solder could spread across an
  area 95 % larger than TI intends. On a part whose thermal path *is* that
  joint, that is a float-and-tilt risk, not a cosmetic one.
- **Paste volume was 27 % over**, and spread outside the intended window.

So the footprint was authored:
**`orbibot:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.46x3.55mm_PWP0016J`**
— copper `F.Cu` only at 3.4 × 5, a separate 2.46 × 3.55 `F.Mask` aperture, a
matching 2.46 × 3.55 `F.Paste` aperture (TI's 0.125 mm-stencil figure), and
signal pads at TI's own 1.5 × 0.45 on ±2.9. Worst silk-to-pad clearance
0.220 mm against KLC's 0.20 mm.

**Thermal vias are still deliberately not in the footprint.** TI shows twelve
⌀0.2 mm vias on a 1.35 × 1.3 mm grid; they belong to the layout, where the
stack-up and the pour are known. ⚠️ *They are not optional for a driver at
this current — put them in.*

⚠️ **If the stencil is not 0.125 mm**, TI's own table gives the aperture:
2.75 × 3.97 at 0.1 mm, 2.25 × 3.24 at 0.15 mm, 2.08 × 3.00 at 0.175 mm. The
footprint carries the 0.125 mm figure, which is JLCPCB's usual.

### 4 · ~~Two value strings should be tightened~~ — done

`C13`, `C18`, `C23`, `C28` now read **`47uF/25V`**, not a bare `47uF`. They sit
on `VM` at 14.6 V, and the bare value invites a 16 V part once the BOM is
generated. `C47`/`C48` already read `10uF/50V` and were left alone.

---

## How it was applied, and what is left

`batch_edit_schematic_components` set the `Footprint` field one sheet at a
time — `mcu` 26, `motors` 48 (the four `47uF` values in the same write),
`sensors` 29, `power` 66. `U1` already carried its LQFP-64 from when the sheet
was drawn. `U10` and `U3`–`U6` were then repointed at the two footprints
authored into `circuit/orbibot.pretty/`.

**`K1` closed the set on 2026-09-03**, and the empty-`Footprint`-is-loud
policy proved itself on the way: the first attempt to pull the schematic into
the PCB failed with *"netlist node is missing footprint"*, naming exactly the
one part that had no land. The board now carries **all 176 footprints**.

Carried forward into the PCB layout, from the work above:

- ⚠️ **Thermal vias under the four DRV8874s** — TI shows twelve ⌀0.2 mm on a
  1.35 × 1.3 mm grid. Not in the footprint by choice; they must be in the
  layout.
- ⚠️ **Real copper between `K1`'s two N.O. pads.** Fujitsu requires the two
  contacts paralleled, and KiCad will not raise a ratsnest for it because they
  share a pad number.
- ⚠️ **Thermal copper for `U10`.** A HotRod has no thermal pad; the heat leaves
  through the duplicated `VIN`/`PGND`/`SW` pins, so those need pour, not
  tracks.
- **Neither authored footprint has a 3D model.** TI publishes STEP files for
  both packages; worth attaching before the mechanical fit is checked.
