# Board Outline — the mechanical interface

**Decided 2026-09-03. `120 × 90 mm`, 1.6 mm, four layers, plain rectangle with
R3 corners, four M3 holes on a `110 × 80 mm` pattern.**

The outline was deliberately left open on 2026-08-29 — *design the best board
and let the chassis adapt*. The chassis is now a custom design of its own, so
the constraint never came back, and the outline is set here from what the board
actually needs.

This file is the **chassis's side of the contract**: size, holes, and which
edge every cable leaves from. Everything else about the board is in
[board-design.md](board-design.md); the copper rules are in
[layout-rules.md](layout-rules.md).

---

## The number, and how it was reached

Two things set a board's size: **how much area the parts need**, and **how much
edge the connectors need**. Both were counted rather than guessed.

### Area — 176 components

| | |
|---|---|
| Sum of every courtyard, all 176 parts | **3,316 mm²** |
| × 3.0, the placement factor for a zoned 4-layer board with thermal copper and 14 through-hole connectors | **9,950 mm²** |
| **120 × 90** | **10,800 mm²** — 8 % of headroom |

### Edge — 15 connectors

Connector body width plus a 3 mm gap, grouped by the zone each belongs to:

| Edge | Connectors | Needs | Has (after corner keepouts) | Full |
|---|---|---|---|---|
| Motor | `J13` + `J5`–`J8` | 81 mm | 103 mm | 79 % |
| Sensor | `J1`, `J9`, `J10`, `J11`, `J15` | 72 mm | 103 mm | 70 % |
| Service | `J2`, `J3`, `J4` | 42 mm | 73 mm | 58 % |
| Power | `J12`, `J14` | 26 mm | 73 mm | 36 % |

### Why not 100 × 100, which is JLCPCB's cheaper tier

It fits — but only just, and it fails on the one thing this board learned the
hard way. **The motor edge would be 96 % full.** Four 6-pin JST plugs plus the
power button leave 3 mm between neighbours, and 3 mm is not enough for the
**pinout legend the silkscreen now has to carry**. That requirement is not a
preference: it exists because [the motor port was drawn exactly
reversed](board-design.md) and nothing on the board would have said so. A
labelled connector is the check that catches it next time.

The same edge also has to receive four **4 mm-wide** `VM_Motor` traces and
their 2920 fuses. At 96 % occupancy there is nowhere for that copper to land.

⚠️ **This costs money and it is worth saying so.** JLCPCB prices 4-layer
prototypes at a fixed low rate up to 100 × 100 mm and by area above it, so
120 × 90 is a real step up in board cost. It buys a labelled connector on every
cable, room for the power copper, and four motor drivers that are not shoulder
to shoulder. On this board — whose whole premise is *the last one died, this
one must not* — that is the right side of the trade.

For scale: Yahboom's equivalent board is 94.6 × 67.2 mm = 6,360 mm², for two
motor drivers instead of four, no 25 W buck, and no relay.

---

## The outline

| | |
|---|---|
| Shape | **Plain rectangle**, no cutouts, no notches |
| Size | **120.0 × 90.0 mm** |
| Corners | **R3.0 mm**, rounded — free on a routed outline, and it stops corner chipping and cable abrasion |
| Thickness | **1.6 mm** |
| Copper | 4 layers, 2 oz outer / 0.5 oz inner (see [layout-rules.md](layout-rules.md)) |
| Origin | Drill/place origin at the **top-left corner of the outline**, so the board is `(0, 0)` to `(120, 90)` and every number below transfers straight into chassis CAD |

Nothing about the board wants a non-rectangular shape, and a rectangle is
stronger, cheaper to route, and trivial to mount. If the chassis later needs a
notch, it is a small change to make then — not a shape to invent now.

---

## Mounting holes

**Four M3, 5.0 mm in from each edge — a `110 × 80 mm` pattern.**

| Hole | Position |
|---|---|
| `H1` | `(5, 5)` |
| `H2` | `(115, 5)` |
| `H3` | `(5, 85)` |
| `H4` | `(115, 85)` |

| | |
|---|---|
| Drill | **3.2 mm**, M3 clearance |
| Keepout | **6.5 mm diameter** — no copper, no parts, no silkscreen |
| Plating | **NPTH — unplated, no copper ring** |

**Why unplated.** Plating would stiffen the barrel a little, and on many boards
the holes get tied to `GND` for chassis bonding. Neither argument survives here.
The chassis plates are **acrylic**, so there is no chassis to bond to and
nothing to gain. And this board's `GND` carries the **pack return at 12 A** — a
grounded hole puts that net on four metal standoffs and their screws, where any
later contact with something conductive becomes a battery path through the
mounting hardware. An M3 screw with a washer through 1.6 mm of four-layer FR4
does not need the barrel.

⚠️ If a **metal** chassis is ever used, this is the decision to re-open — but
it would be re-opened as *bond the board to the chassis deliberately, at one
point*, not as *plate all four holes*.

**Four, not six.** The longest unsupported edge is 110 mm, which a 1.6 mm
four-layer board spans without meaningful flex under a JST insertion force, and
the two heavy screw-torque parts — the terminal blocks — sit on the power edge
between two of the holes. If bench experience ever shows flex, the fix is a
nylon support standoff under the centre, which needs **no hole and no respin**.

---

## Which edge carries what

Each edge has exactly one job. That is what keeps 12 A out of the logic zone
and puts every cable where the thing it connects to actually is.

```
                 SENSOR EDGE  (y = 0)   -- quiet
      +--o--------------------------------------------o--+
      |  J9 ToF-F   J10 ToF-R   J11 OLED  J15 E-stop  J1 USB-C
  P   |                                                   |  S
  O   |            LOGIC / QUIET  zone                    |  E   J2 SWD
  W   |                                                   |  R   J3 UART
  E   |- - - - - - - - - - - - - - - - - - - - - - - - - -|  V   J4 spare
  R   |            y ~ 40, single ground tie              |  I
      |                                                   |  C
  J12 |            POWER / NOISY  zone                    |  E
  J14 |                                                   |
      +--o--------------------------------------------o--+
         J13 btn   J5 M1   J6 M2   J7 M3   J8 M4
                 MOTOR EDGE  (y = 90)  -- noisy
```

| Edge | Job | Connectors, in order |
|---|---|---|
| **Power** `x = 0` | Everything heavy, at one end, so the high-current copper stays in one corner | `J12` pack in (12 A), `J14` 5 V host out (5 A). Both sit in the power half, `y > 40` |
| **Motor** `y = 90` | The four motor cables and the power button | `J13` power button, then `J5`–`J8` motors left to right, **in wheel order** |
| **Sensor** `y = 0` | Long external cables that must never run near the switcher | `J9` ToF front, `J10` ToF rear, `J11` OLED, `J15` e-stop, `J1` USB-C |
| **Service** `x = 120` | The three headers you only touch at a bench, grouped where a hand can reach them | `J2` SWD, `J3` debug UART, `J4` spare I/O. All in the logic half, `y < 40` |

**`J1` USB-C sits at the service end of the sensor edge**, so the host cable
and the debug headers leave from the same corner — one bundle to the mini PC,
not two.

⚠️ **The two terminal blocks are horizontal-entry `MKDS-3` parts**, so the wire
enters parallel to the board and needs ~15 mm of clear space beyond the power
edge. That is a chassis clearance, not a board one.

### Suggested first placement

Starting points only — real placement will move these, and the order above is
the part that is decided:

| Edge | Positions |
|---|---|
| Power `x = 0` | `J12` at `y 55`, `J14` at `y 75` |
| Motor `y = 90` | `J13` at `x 14`; `J5`–`J8` at `x 38, 58, 78, 98` (20 mm pitch) |
| Sensor `y = 0` | `J9 20`, `J10 40`, `J11 58`, `J15 74`, `J1 100` |
| Service `x = 120` | `J2 y 14`, `J3 y 25`, `J4 y 36` |

---

## The zone divide

The floorplan in [board-design.md](board-design.md) splits the board into a
noisy half and a quiet half. On this outline that divide is a **horizontal line
at `y ≈ 40`**, ±5 mm as placement demands:

| | Area | Courtyard sum | Density |
|---|---|---|---|
| **Logic / quiet**, `y 0…40` | 4,800 mm² | ~1,250 mm² | ×3.8 — loose, because the MCU's 0.5 mm fan-out and the USB pair need room |
| **Power / noisy**, `y 40…90` | 6,000 mm² | ~2,050 mm² | ×2.9 — tighter, and most of the difference is copper pour rather than parts |

Splitting the board across its **long** axis is what makes this work: each zone
gets a full 120 mm edge of its own, so no connector has to wrap a corner into
the other zone's territory.

**The single-point ground tie sits on that line at `x ≈ 20`** — beside where
the pack return enters at `J12`. Every ampere of motor return current then
reaches the pack terminal without ever passing under the MCU, which is the
whole reason the zones exist.

### Rough order within the power zone

Pack in at the west, and the chain runs east:

```
J12 -> TVS -> Q3 -> R44 shunt / INA226 -> Q4 -> LTC2954
                                            |
       LM61460 + L1 + C37  ......  K1 relay -+
                                            |
   4x DRV8874, each with its bulk cap and 2920 fuse
                                            |
                              J5  J6  J7  J8
```

---

## Keepouts and silkscreen

| | |
|---|---|
| Mounting holes | 6.5 mm diameter clear of copper, parts and silkscreen |
| Board edge | 0.3 mm copper-to-edge, everywhere |
| `SW_NODE` | Smallest possible copper, and **do not pour it** — see [layout-rules.md](layout-rules.md) |
| **Every external connector** | **Its pinout printed on the silkscreen beside it**, with pin 1 marked. This is a locked requirement, not a nicety — the motor port was drawn reversed and nothing on the board would have said so |
| Thermal copper | `U10` buck, four `DRV8874` pads, `Q3`/`Q4` tabs and both SOT-223 LDOs all need pour area on the outer layers. This is why the power zone gets the deeper half |

---

## What this means for the chassis

The board now has a real outline, and three things in the chassis documents are
written against the old **90 × 60 mm placeholder**. They are placeholders, not
errors — but they have to be re-cut against this outline before anything is
laser-cut.

Keeping the board centred where it already sits — X −90, Y 0 — the numbers
come out like this:

| Chassis item | Written for the 90 × 60 placeholder | Against a 120 × 90 board |
|---|---|---|
| Controller envelope, `chassis/components.md` | X −135…−45, **Y ±30** | X unchanged, **Y ±60** |
| Controller standoffs, `chassis/assembly.md` | 4 × M3 at `(−129, ±24)`, `(−51, ±24)` — a 78 × 48 pattern | **`(−130, ±55)` and `(−50, ±55)`** — 110 × 80. X barely moves; Y doubles outward |
| 19 V boost converter, `(−123, 36)` … `(−68, 61)` | beside the controller | ✅ **Resolved 2026-09-06.** It was inside the controller's footprint, and the real module measures **65 × 48 × 22** — bigger than the 35 × 65 × 25 assumed. No free region of the bottom deck fits it, so it now **hangs under the PC plate**, over this board, 6.38 mm clear. Its four bottom-plate standoffs are deleted |
| PC-plate 45 mm standoffs at `(−133, ±58)`, `(−50, ±58)` | clear of it | ✅ **Resolved 2026-09-06 by deleting them.** Both sat inside this board, and no free Y band was left on the bottom deck to move them to. That `(−50, ±58)` lands 3 mm from the controller hole at `(−50, ±55)` turned out to be the answer rather than the problem: the PC plate's rear now **stacks on this board's own four holes** — 15 mm M–F below, board clamped, 28.4 mm above. The board must be removed before the PC plate |
| Plate-joining coupling nuts, `(±115, ±64)`, `(±49, ±64)` | — | ✓ Clear, by 4 mm |
| 75 mm plate standoffs at `(−100, ±69)` | — | ✓ Clear |
| Battery, X −45…95 | — | ✓ Clear — different X range |

### Orientation — the 90 mm axis runs fore-aft

**Mount the board with its 120 mm edge across the robot and its 90 mm edge
along the direction of travel.** That is not arbitrary: `chassis/components.md`
§ *Why the controller went to the rear* solved the position for a board that
is **90 mm along X**, and found a 175 mm worst-case motor lead inside the
confirmed 200 mm cable — so keeping 90 mm on that axis **keeps that whole
analysis valid**, and only the cross-axis width changes.

It also puts the motor edge across the robot, so the four motor cables fan out
to the four corners symmetrically instead of all leaving from one side.

⚠️ Which way the motor edge faces — forward or rearward — is a **chassis
decision**, and it trades cable length against the CG that
`chassis/components.md` balanced to **+0.9 mm**. Do not change it from the
board side.

---

## Still open

| | |
|---|---|
| ~~The outline is not in the PCB file~~ | **Applied 2026-09-03.** The first attempt was correctly refused — only the KiCad *project manager* held the IPC socket, so `open_board_count` was 0 and Konnect would not fall back to a file edit while a live KiCad might hold the board. With the board itself open, the outline, the four holes and all **176 footprints** went in: 150 nets, 0 conflicts |
| Re-cutting the chassis against this | The four rows in the table above |
| ~~`K1`'s four contact holes~~ | **Cut 2026-09-05** — `0.6 × 2.5 mm` and `0.7 × 2.5 mm` slots, by hand in the footprint editor, verified in **both** the library and the board file (the board needed a second *Update Footprints from Library* to catch up) |
| USB differential-pair gap | Still `null`; hand entry in KiCad's Board Setup |
| ~~Placement~~ | **Done 2026-09-03** — all 176 placed by zone, 0 overlaps. Two findings came out of it; see [layout-rules.md](layout-rules.md) → *Placement* |

### How it was applied, for the next time

Close KiCad completely, then open **`circuit/orbibot-controller.kicad_pcb` in
the PCB editor as the only KiCad process** — the arrangement `CLAUDE.md`
records as the one that answers over IPC. Then, in this order:

1. `add_board_outline` — 120 × 90, `corner_radius: 3`
2. `update_pcb_from_schematic` — dry run, then apply with the plan revision
3. `add_mounting_hole` ×4 — **after** the import, not before

⚠️ **Step 3 must come last.** Mounting holes carry no schematic identity, so
four of them look to the importer like four components with the same empty
path, and the update refuses with `duplicate_board_identity`. They were added
first, deleted, and re-added after the import.
