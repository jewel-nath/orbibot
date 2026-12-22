# Layout rules — net classes, trace widths, vias

**Status: net classes applied — 2026-08-31, re-sized the same day for 2 oz
copper, and the board's stackup and design rules set the same day.** Eight classes and eighteen patterns are written into
`orbibot-controller.kicad_pro`, covering 38 of the board's 155 nets; the other
117 fall through to `Default`. The board is now **4 copper layers** with a real
DRC floor, but still holds no components — nothing is placed or routed yet.

The KiCad project had **no net classes at all** before this pass, which means
every trace would have been routed at the 0.25 mm default. On a rail carrying
**12 A continuous** that is not a style problem, it is a fire.

---

## Where the numbers come from

Every width below is IPC-2221:

```
I = k · ΔT^0.44 · A^0.725        A in mil², I in A
k = 0.048 external, 0.024 internal
```

solved for `A` and divided by the copper thickness. The design point is
**ΔT = 20 °C rise**, the usual choice for power traces, on **2 oz outer
copper** (69.6 µm) — **decided 2026-08-31**, an upgrade from the 1 oz JLCPCB
gives by default.

| Rail | Current | 1 oz outer | **2 oz outer — the design point** | 0.5 oz **inner** |
|---|---|---|---|---|
| `VM_RAW` / `VM` — pack path | **12 A** | 6.11 mm | **3.05 mm** | 31.79 mm |
| `+5V` | 6 A | 2.35 mm | **1.17 mm** | 12.22 mm |
| `VM_M1..4`, motor outputs | 3.5 A | 1.12 mm | **0.56 mm** | 5.81 mm |
| `+3V3_SENS` | 0.5 A | 0.08 mm | **0.04 mm** | 0.40 mm |

Two things fall out of that table, and both change how the board gets laid out:

**1 · The 12 A rail is a pour, not a track.** Even at 2 oz, 3.05 mm is not a
trace anyone routes; it is a polygon. The net class carries **4.0 mm** so that
*if* a segment is ever routed as a track it is routed correctly — and so that
necking down is a deliberate act, not an accident.

**2 · Power must not be routed as tracks on the inner layers.** JLCPCB's
standard 4-layer stackup is **1 oz outer / 0.5 oz inner** — half the copper.
A 12 A *track* on 0.5 oz would need 31.8 mm. As a **plane** the inner layer is
fine (a plane is enormously wide), so the floorplan's power plane on layer 3
still works; what does not work is treating an inner layer as somewhere to run
a fat power trace. Confirm the stackup at order time.

### 2 oz outer copper — decided 2026-08-31

On a board whose defining rail is 12 A continuous, 2 oz is the
better-engineering answer: it halves every width in the table above and halves
the I²R heating in the VM pour, for a modest surcharge on a small run.

**The benefit was deliberately not spent all at once.** Halving every width
would take the entire gain as board area and give back all the thermal margin.
Instead each power class sits **above** its 20 °C width, so 2 oz buys *both* a
narrower trace and a cooler one:

| Class | 1 oz width | 20 °C needs (2 oz) | **Set to** | Actual rise |
|---|---|---|---|---|
| `VM_Power` | 6.2 mm | 3.05 mm | **4.0 mm** | **12.8 °C** |
| `Rail_5V` | 2.4 mm | 1.17 mm | **1.6 mm** | **12.0 °C** |
| `Motor_Power` | 1.2 mm | 0.56 mm | **0.8 mm** | **11.1 °C** |
| `SW_Node` | 2.4 mm | 1.17 mm | **1.2 mm** | 19.3 °C |

**`SW_Node` is the exception, on purpose.** It is the one net where *less*
copper is better, so its width tracks the requirement exactly rather than
sitting above it — same 19.3 °C as before, in **half the area**, which is half
the antenna. That is the clearest win 2 oz buys on this board.

⚠️ **Two things to confirm at order time.**

1. **Thicker copper raises the fab's minimum trace and space** (etch factor) —
   typically to about 0.15 mm. `Default` is 0.25 mm wide at 0.2 mm clearance,
   comfortably above that, but the **fan-out from the fine-pitch parts** —
   `U1` LQFP-64 at 0.5 mm pitch, `U10`'s HotRod at 0.5 mm, `U3`–`U6` HTSSOP at
   0.65 mm — is where it will bite. Run DRC against the real stackup before
   ordering.
2. **What the inner layers actually are.** 2 oz outer does not imply 2 oz
   inner, and the inner-layer numbers in the table above assume 0.5 oz.

---

## The net classes, as applied

| Class | Track | Clearance | Via drill/Ø | Nets | Why |
|---|---|---|---|---|---|
| **`VM_Power`** | 4.0 mm | 0.4 mm | 0.4 / 0.9 | `VM`, `VM_RAW`, `/Power/VBAT_P`, `/Power/VM_SW`, `/Power/PACK_RTN` | 12 A continuous, 20 A peak |
| **`SW_Node`** | 1.2 mm | 0.4 mm | 0.4 / 0.9 | `/Power/SW_NODE` | 6 A **and** the noisiest net on the board |
| **`Rail_5V`** | 1.6 mm | 0.3 mm | 0.4 / 0.9 | `+5V`, `/Power/V5_OUT` | 6 A buck output |
| **`Motor_Power`** | 0.8 mm | 0.3 mm | 0.4 / 0.9 | `/Motors/VM_M1..4`, `/Motors/M1..4_OUT1/OUT2` | 3.5 A `ITRIP` per motor |
| **`Rail_3V3`** | 0.6 mm | 0.25 mm | 0.3 / 0.6 | `+3V3_MCU`, `+3V3_SENS`, `/Power/SENS_PRE` | ~0.5 A, width set by drop not heat |
| **`Analog`** | 0.3 mm | 0.25 mm | 0.3 / 0.6 | `IPROPI_M1..4`, `BAT_SENSE`, `/Power/ISENSE_P/N`, `/Power/INA_VP/VN`, `/Power/FB_NODE`, `/Power/CFF_MID` | millivolt signals — a class so they are *visible*, not because they need copper |
| **`USB`** | 0.35 mm | 0.25 mm | 0.3 / 0.6 | `/MCU/USB_DM`, `USB_DP`, `USB_DM_CONN`, `USB_DP_CONN` | differential pair |
| `Default` | 0.25 mm | 0.2 mm | 0.3 / 0.6 | the other 117 | GPIO, I2C, SPI, encoders, PWM |

**Checked by simulation, not by eye.** The 18 patterns were matched against all
155 net names exported from the schematic: 38 nets classify, 117 fall through,
**no net matches two classes**, and no low-current net is caught by a power
pattern — in particular `VM*` correctly does *not* catch `/Power/VM_LED_A`, and
`/Motors/VM_M*` does not catch anything else.

⚠️ **Patterns are stored but not yet bound.** The board has no nets until the
schematic is pushed to the PCB. Re-run `get_netclasses` after that import and
confirm the match counts above.

---

## Vias

Barrel cross-section is `π · d · plating`; 25 µm plating, ΔT = 20 °C:

| Drill | Current per via | For 12 A | For 6 A |
|---|---|---|---|
| 0.2 mm | 1.81 A | 7 | 4 |
| **0.3 mm** | **2.44 A** | 5 | 3 |
| **0.4 mm** | **3.00 A** | 4 | 2 |

Those are the *minimum* counts at the rated rise. **Use roughly double** —
eight 0.4 mm vias wherever the 12 A rail changes layer, four for `+5V`. A via
stitch is also cheaper than it looks: they cost nothing at panel level and they
are the difference between a warm board and a hot one.

---

## Nets that need more than a width

| Net | Rule |
|---|---|
| `/Power/SW_NODE` | **Smallest possible copper area**, not the largest. It swings the full input voltage at 400 kHz; area here is an antenna. Wide enough for 6 A and no wider, and as short as `U10` → `L1` allows. Do not pour it, do not via it to another layer |
| `/Power/ISENSE_P` / `ISENSE_N` | **Kelvin pair from `R44`'s sense pads only.** Route them together, away from the 12 A path, and let them meet the INA226 as a pair. The whole reason `R44` is a 4-terminal shunt is thrown away if these tap the current path |
| `/Power/FB_NODE`, `/Power/CFF_MID` | Buck feedback. Keep short, keep away from `SW_NODE`, reference to quiet ground. `R49`/`R50` go next to the IC, not next to the load |
| `IPROPI_M1..4` | Analog, but they originate at the drivers in the noisy zone and end at the MCU's ADC. Their filters sit **at the MCU end**, referenced to the ADC's ground — already decided in [board-design.md](board-design.md) |
| `/Motors/M*_VCP`, `M*_CPH/CPL` | DRV8874 charge-pump nodes. Short, local to each driver, with their capacitors right at the pins |
| `GND` | One plane on layer 2, uninterrupted. **Not** a split plane — a single plane with the motor return current steered so it does not flow under the MCU. Single tie point between zones |
| USB pair | The STM32F446 uses **OTG_FS — 12 Mbps Full Speed**, not High Speed. 90 Ω differential is good practice but not critical at these edge rates; what matters is keeping the pair together, short, over unbroken ground, and with no stubs. Put `U2` (USBLC6) right at the connector, not near the MCU |

---

## Carried in from the footprint pass

- **Thermal vias under `U3`–`U6`.** TI shows twelve ⌀0.2 mm on a 1.35 × 1.3 mm
  grid. They are deliberately not in the footprint; they must be in the layout.
- **Real copper between `K1`'s two N.O. pads.** Fujitsu requires the two
  contacts paralleled for the 40 A rating, and KiCad raises no ratsnest for it
  because the pads share a number.
- **`U10` is a HotRod — no thermal pad.** Heat leaves through the duplicated
  `VIN1`/`VIN2`, `PGND1`/`PGND2` and `SW` pins, so those want pour and via
  stitching, not tracks.

---

## Board setup — applied 2026-08-31

Two things were wrong in the empty board file, and both would have been
expensive to find later.

**The board was two copper layers, not four.** KiCad creates a new board with
`F.Cu` and `B.Cu` only, and nothing since had changed it — so the four-layer
decision of 2026-08-29 existed in the documents and nowhere in the design. Had
layout started on it, there would have been no ground plane at all: the one
structure the whole zoned floorplan depends on.

**Every design-rule constraint was `null`**, so DRC would have run against
KiCad's built-in defaults rather than anything this board was sized for.

| Setting | Value | Why |
|---|---|---|
| `F.Cu` | signal | |
| `In1.Cu` | **power** — solid ground plane | Uninterrupted, directly under the signal layer. See *Nets that need more than a width* |
| `In2.Cu` | **power** | Power distribution. ⚠️ A plane, never a fat trace — 12 A on 0.5 oz inner copper would need 31.8 mm as a track |
| `B.Cu` | signal | |
| Min track width | **0.20 mm** | |
| Min clearance | **0.20 mm** | |
| Min via drill | **0.30 mm** | |
| Min via diameter | **0.60 mm** | |
| Min hole-to-hole | **0.50 mm** | |

**The 0.20 mm floor is a 2 oz choice, not a fab quote.** Konnect's stored
JLCPCB constraint is 0.15 mm, which is the ordinary 1 oz figure; thicker copper
etches less precisely and the real limit rises. 0.20 mm is above that rise on
any plausible stackup and costs nothing here, because the tightest net class in
the design is already `Default` at 0.25 mm wide with 0.20 mm clearance. All
eight classes were checked against this floor: **0 violations**.

⚠️ **The USB differential-pair gap is not set, and cannot be set from here.**
`create_netclass` has no diff-pair fields, so the `USB` class carries width and
clearance but no `diff_pair_gap`; KiCad will apply its own default. It has to
be entered by hand in **Board Setup → Net Classes**. This is deliberate to
leave until layout: the STM32F446 runs **OTG_FS at 12 Mbps Full Speed**, where
the pair being kept together, short and over unbroken ground matters and the
exact impedance does not — the same reasoning as in the routing table above.

---

## Placement — first pass, 2026-09-03

All 176 footprints are placed inside the outline. The method: **46 anchors set
by hand** from the floorplan — every IC, every connector, the relay, the four
drivers — and then every remaining part assigned to the anchor it shares the
**rarest nets** with, and packed around it by a spiral search that respects the
board edge, the mounting-hole keepouts and the `y = 40` zone line. Weighting by
net rarity is what stops `GND` and `+3V3_MCU` dragging everything into one
heap: a net on 97 parts says nothing about who belongs together.

| | |
|---|---|
| Placed | **176 of 176**, 0 failures |
| Logic zone / power zone | 100 / 80, **0 straddling the line** |
| Courtyard overlaps | **0** |
| Clearance violations between parts | **0** |
| Courtyard area used | 3,652 mm² of 10,800 — **34 %** |

**It is a starting layout, not a finished one.** Rotations are all 0, the
silkscreen is untouched, and nothing is routed. What it does give is every part
in the right zone, beside the IC it belongs to, with a connector arrangement
that matches [board-outline.md](board-outline.md).

### Finding 1 — the net classes fight the fine-pitch packages

DRC returns **64 clearance errors, and every one is between two pads of the
same footprint.** A netclass clearance in KiCad applies to pads as well as
tracks, so `VM_Power`'s 0.4 mm is checked against `U8`'s TSOT-23-8 pins — which
the package fixes at 0.15 mm and no layout can change.

| Package | Ref | Errors |
|---|---|---|
| LQFP-64, 0.5 mm | `U1` | 18 |
| MSOP-10, 0.5 mm | `U9` | 7 |
| TSOT-23-8 | `U8` | 6 |
| HTSSOP-16, 0.65 mm | `U3`–`U6` | 6 each |
| USB-C, 0.5 mm | `J1` | 5 |
| VQFN-HR-14 | `U10` | 2 |
| Kelvin shunt | `R44` | 2 |

**This is the bite this file predicted** — *"0.65 mm is where it will bite; run
DRC against the real stackup"*. Two ways out, and it is a decision:

| | |
|---|---|
| **a · A custom rule in `.kicad_dru`** exempting pad-to-pad inside one footprint | ✅ **Right.** The land pattern is the manufacturer's, not a layout choice, and the trace clearances keep the IPC-2221 sizing they were computed for |
| b · Lower the netclass clearances below the tightest pitch | ❌ Throws away the sizing on a 12 A rail to silence a package geometry problem |

✅ **Done 2026-09-05 — `orbibot-controller.kicad_dru`.** Two rules, one for
`clearance` and one for `hole_clearance`, both the same shape:

```
(rule "intra-footprint pad clearance"
    (constraint clearance (min 0.15mm))
    (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.Reference == B.Reference"))
```

**The floor is 0.15 mm, not 0.** That is the tightest gap any land pattern on
this board actually uses — the `LTC2954`'s TSOT-23-8 and the `INA226`'s
VSSOP-10, both exactly 0.150 mm. A footprint edited tighter than that fires
DRC again, which is the point: the rule narrows the check, it does not switch
it off.

`A.Reference == B.Reference` is true only for two pads of one footprint. All
**180 references on this board are present and unique**, so there is no blank
reference for two unrelated parts to match on — checked, not assumed.

**Result: 67 errors → 0.** The 210 silkscreen warnings are untouched.

#### How the rule was verified rather than assumed

`kicad-cli pcb drc` **silently ignores a `.kicad_dru` rule it cannot parse** —
no warning, no error, exit code 0. A rule calling an invented function
returned the same count as no rule at all. A passing DRC therefore proves
nothing by itself, so three controls were run:

| Control | Method | Result |
|---|---|---|
| Is the file read at all? | force `(min 2mm)` on every pad pair | 65 → **522** ✓ |
| Is the rule **narrow**? | that 2 mm rule, then the exemption on top of it | **all 279 same-footprint violations gone, every inter-footprint one still standing** ✓ |
| Is the check still **live**? | raise the floor 0.15 → 0.16 mm | **13 errors come back** ✓ |

The middle one is the one that matters: it is the only test that separates a
correct rule from one that quietly hides real clearance errors, and a plain
"0 violations" cannot tell them apart.

The function names came from the table compiled into `_pcbnew.dll` —
`memberOfFootprint`, `memberOfGroup`, `memberOfSheet`, `intersectsCourtyard`,
`hasNetclass`, `getField` and the rest — not from guesswork. Two forms that
read perfectly plausibly do **nothing at all, in silence**:
`A.memberOfFootprint(B.Reference)` and `A.Footprint == B.Footprint`.

Also established, because it decides what a second rule would do: **the last
matching rule wins.** The exemption placed after the 2 mm rule applied; placed
before it, it was overridden.

#### `kicad-cli` DRC does not report the same set twice

Six identical runs of the same board returned **64, 64, 65, 65, 66, 66**
errors. The 64 `clearance` violations are stable across every run; the
`hole_clearance` ones are not. `J1`'s NPTH peg against its `GND` pads `A1`,
`A12` and `B1` is **three** violations, and a given run reports nought, one or
two of them.

🔴 **A violation count is not a pass/fail signal on this board.** The 65
written down on 2026-09-03 was itself an under-count of 67. Compare the
violation *set* over a few runs, not the total.

### Finding 2 — every footprint the MCP tools write loses `attr` and `descr`

All 180 footprints on the board carry **no `(attr …)` and no `(descr …)`**,
which is why DRC reports 176 × *"does not match copy in library"*.

🔴 **`(attr smd)` versus `(attr through_hole)` is what KiCad's position-file
export uses to separate assembled parts from hand-soldered ones** — and this
board's whole manufacturing plan is that split: 156 SMD parts assembled by
JLCPCB, 14 through-hole connectors and `K1` by hand
([sourcing.md](sourcing.md)). With the field absent, the CPL file would be
wrong for **every part on the board**.

Tested three ways, and no MCP tool can restore it:

| Path | Result |
|---|---|
| `update_pcb_from_schematic` | writes footprints without either field |
| `place_component` | same |
| `update_footprints_from_library` | **refuses** — 173 conflicts, it cannot round-trip `KiLib_Generator` properties or `fp_text user` items losslessly |

**The fix is one command in the GUI: KiCad → Tools → *Update Footprints from
Library…* → update all.** It clears all 176 mismatches and restores both
fields. Do it before exporting any manufacturing file.

### Finding 3 — `K1`'s slots reached the library but not the board

✅ **Closed 2026-09-05.** The single `lib_footprint_mismatch` left after the
library refresh was `K1`, and it was not cosmetic:

| | Library `.kicad_mod` | **Board, before** | **Board, now** |
|---|---|---|---|
| pad `13` (×2) | `oval 0.6 2.5` | `0.6` round | **`oval 0.6 2.5`** ✓ |
| pad `14` (×2) | `oval 0.7 2.5` | `0.7` round | **`oval 0.7 2.5`** ✓ |

The slots were cut in the Footprint Editor, which writes the **library**. The
drill file is generated from the **board**. Ordered as it stands, `K1` comes
back with 0.6 and 0.7 mm round holes and the blade terminals do not enter.

This is the placeholder drills working exactly as intended: they were left at
the *slot's width* rather than an over-large round hole precisely so a missed
step would fail visibly at assembly instead of hiding inside a weak 12 A
joint. Here it failed even earlier, in DRC.

Fixed by running Tools → *Update Footprints from Library…* a second time.
`(attr through_hole)` survived it, the board-wide split is still
**156 `smd` / 15 `through_hole` / 9 excluded**, and `descr` is still 180 of 180.

**The board is now DRC-clean: 0 errors over four runs, 0 mismatches, and the
only warnings left are the 210 silkscreen ones** — the late-stage tidy, not a
defect. With the `hole_clearance` violations exempted the run-to-run wobble is
gone as well: all four runs returned an identical set.

⚠️ **The lesson generalises.** Editing a `.kicad_mod` changes the library
only. Any future footprint edit needs the second step, or the board keeps the
old land pattern and the drill file is quietly wrong.

### Two smaller things fixed in this pass

- `add_mounting_hole` writes `MountingHole:MountingHole_3.2mm`, which **KiCad
  10 does not have** — its names are `MountingHole_3.2mm_M3`,
  `…_M3_ISO7380` and so on. The four holes were re-placed on
  **`MountingHole_3.2mm_M3`**, which also cleared four `lib_footprint_issues`.
- Two courtyard overlaps: `J2` against `H2` by 0.03 mm — the mounting hole's
  courtyard is a **circle**, and a bounding box built from its `center`/`end`
  points alone understates it by a full radius — and `J10` against `TP5`. Both
  moved.

### What is left before routing

| | |
|---|---|
| ~~The `.kicad_dru` rule of finding 1~~ | ✅ **Done 2026-09-05** — 67 errors → 0, and the rule is verified narrow |
| ~~*Update Footprints from Library* in the GUI~~ | ✅ **Done 2026-09-05** — 156 `smd` / 15 `through_hole` / 9 excluded, matching [sourcing.md](sourcing.md) exactly |
| ~~Run it once more for `K1`~~ (finding 3) | ✅ **Done 2026-09-05** — the board carries the slots, and DRC is at **0 errors** |
| Silkscreen | 210 overlap/over-copper errors — every reference designator is still at its default position. A late-stage tidy, not a defect |
| ~~Rotations~~ | ✅ **Done 2026-09-05** — only 3 of 180 mattered: `J1` was backwards, `J12`/`J14` ran along the edge. See *Rotation pass* below |
| Routing | 434 unconnected items, as expected |

---

## Rotation pass — 2026-09-05

Every footprint came out of the placement pass at 0°. The pass asked one
question of each: **does rotation change what the part does, or only how it
looks?** Only three of 180 answered "what it does".

| Class | Count | Verdict |
|---|---|---|
| Vertical JST and pin headers (`J2`–`J11`, `J13`, `J15`) | 10 | **Leave at 0°.** The cable leaves perpendicular to the board, so rotation sets only which end pin 1 sits at — and all of them agreeing is worth more than any individual angle. `J5`–`J8` in particular must read alike, since each carries a silkscreen pinout |
| Two-terminal passives, `SW1`/`SW2`, test pads | 150+ | **Leave at 0°.** Alignment is cosmetic until the tracks exist; doing it before routing is guesswork |
| `U3`–`U6` DRV8874 | 4 | **Already correct, by luck rather than design.** Pins 1–6 — `PWM`, `DIR`, `nSLEEP`, `nFAULT`, `VREF`, `IPROPI` — sit north at y 63.7–67.0, facing the MCU; `OUT1`/`OUT2` sit south at y 68.3/67.6, facing the motor connectors. Nothing to change |
| **`J1` USB-C** | 1 | 🔴 **Was backwards.** Fixed |
| **`J12`, `J14` terminal blocks** | 2 | ⚠️ **Wire axis was wrong.** Fixed, with one thing unconfirmed |

### `J1` faced into the board

The receptacle's own geometry settles it without a datasheet:

| Feature | Local Y |
|---|---|
| Lead tips | −4.90 |
| Signal pad row | −3.745 |
| Plastic body, rear face | −3.105 (the rear shield leg) |
| Plastic body, **mouth** | **+4.18** |

Rear to mouth is **7.28 mm**, which is a standard USB-C receptacle depth, so
the mouth is unambiguously the `+4.18` face — pointing **south, into the
board**, at 0°. A cable could not have been plugged in.

Now **180° at `(100, 4.18)`**, which puts the mouth at **Y = −0.00**: flush
with the board edge, where a plug can seat. Verified from the file, not
assumed.

### `J12` and `J14` ran along the edge instead of off it

Both are *horizontal* terminal blocks — the wire enters parallel to the PCB.
At 0° that axis pointed north–south, along the west edge, so both pack and
5 V cables would have lain across the board. Now **−90°**, which turns the
axis east–west, and the poles stack in Y. Repositioned to `(6.23, 49.46)` and
`(6.23, 69.46)` so the bodies clear `F6`; both sit at X 0.43–12.63, inside
the edge.

⚠️ **Which of the two faces the wire enters is not confirmed.** KiCad cannot
answer it: the footprint's fab outline is near-symmetric about the pin row
(−5.9 and +5.3), and the 3D STEP model is a simplified block — its only
cylinders are two screw heads and two screw bores, no conductor bore at all.
−90° is the reading that puts the entry west, off the board. **If it is
wrong it is a 180° flip of two parts, and it must be checked against the
datasheet of the block actually bought** — which is still an open decision,
since `J12` has to match the battery pack's own connector.

### Finding 4 — an IPC placement edit strips `pad_prop_*`

Rotating `J1` through the IPC API cost it the four
`(property pad_prop_mechanical)` tokens on its shield legs, and it came back
as a fresh `lib_footprint_mismatch`.

**The geometry survived** — the board-lock slots are still `drill oval 0.6 1.7`
and `0.6 1.2`, at the right sizes and positions, checked in the file. Only the
metadata went.

The exposure is contained: of the **33 distinct footprints** on this board,
**one** carries `pad_prop_*` tokens at all, and it is this connector. Routing
adds tracks and vias rather than rewriting footprints, so this is a placement
hazard, not a routing one.

MCP cannot repair it — `update_footprints_from_library` refuses `J1` with
*"fp_text kind 'user' is not supported losslessly"*, the same wall as
finding 2. **Tools → Update Footprints from Library… in the GUI is the fix**,
and it preserves the new rotation and position.

🔴 The reason to bother, rather than tolerate one warning: a standing
mismatch is exactly what hid `K1`'s missing slots. A warning list only works
while it is empty.

---

## Still open

1. ~~1 oz or 2 oz outer copper~~ — **decided 2026-08-31: 2 oz**, classes
   re-sized. What remains is confirming the fab's minimum trace/space and the
   inner-layer weight at order time; see above.
   ✅ **Checked 2026-09-05 — 2 oz clears, with nothing to spare.** JLCPCB's
   capability table gives, for multilayer (4+ layer) boards:

   | Outer copper | Min track / min spacing |
   |---|---|
   | 1 oz | 0.09 / 0.09 mm (3.5 / 3.5 mil) |
   | **2 oz** | **0.15 / 0.15 mm (6 / 6 mil)** |

   Against this board:

   | | Ours | Limit | Margin |
   |---|---|---|---|
   | Narrowest netclass track | 0.25 mm (`Default`) | 0.15 mm | +0.10 |
   | Board minimum track | 0.20 mm | 0.15 mm | +0.05 |
   | Tightest netclass clearance | 0.20 mm (`Default`) | 0.15 mm | +0.05 |
   | **Tightest land pattern** | **0.150 mm** (`U8`, `U9`) | **0.150 mm** | **0.000** |
   | Solder-mask dam at that gap | 0.15 mm | 0.10 mm | +0.05 |

   **Everything we route has margin; only two purchased packages sit exactly
   on the line**, and they sit there because that is what a TSOT-23-8 and a
   VSSOP-10 measure — nothing about the layout can move them. JLCPCB's own
   SMD pad-to-pad minimum for different nets is the same 0.15 mm.

   ⚠️ **So 2 oz stands, and 0.150 mm becomes a hard floor for the whole
   project.** Any future part whose land pattern is tighter fails the fab, not
   just DRC. Conveniently the `.kicad_dru` floor written on the same day is
   also 0.15 mm — chosen from the parts, and it happens to equal the fab
   limit — so **DRC now enforces the manufacturing constraint directly**: 0
   errors means nothing on this board is below JLCPCB's 2 oz spacing.

   The definitive confirmation is free and needs no order: export Gerbers and
   drills, zip them, and upload at jlcpcb.com → *Order now* with **4 layers**
   and **outer copper 2 oz** selected. Their DFM report runs against the
   options chosen and flags anything under capability. Worth doing once now
   — an unrouted board still carries every pad, which is the part in
   question — and again after routing.
2. ~~Board outline~~ — **decided 2026-09-03: `120 × 90 mm`**, 1.6 mm, R3
   corners, four M3 holes on a `110 × 80` pattern, with one job per edge. See
   **[board-outline.md](board-outline.md)**. **It is in the `.kicad_pcb` as of
   2026-09-03**, together with the four holes and all 176 placed footprints.
3. ~~`K1`'s footprint~~ — **authored 2026-09-03, and its four contact holes
   cut to Fujitsu's slots by hand on 2026-09-05.** Closed — see
   [footprints.md](footprints.md).
4. ~~Board setup beyond net classes~~ — **stackup and design rules applied
   2026-08-31**, see above. What is left of this item is the **USB diff-pair
   gap**, which no MCP tool can write and which has to be set by hand in
   KiCad's Board Setup → Net Classes.
