# Where the 8S pack goes

Computed geometry study. Reproduce with `python chassis/studies/battery-packing.py`
(standard library only; it imports no CAD and builds nothing). Its selected
envelope is what `params.py` and the CAD carry; nothing has been ordered.

## The cell is Ø33, not Ø32

Measured on v2's own cells on 2026-09-06 — see
`assets/orbibot-v2/circuit/battery-pack-spec.md`. Four across is 132.5 mm
including the interconnect tab.

| | |
|---|---|
| Cell | Ø33 × 140 mm, 0.300 kg, 15.5 Ah at 3.2 V (measured) |
| Pack | 8S1P — 25.6 V nominal, 29.2 V full, 15.5 Ah, 397 Wh |
| Pack mass | 2.820 kg, with busbars, tray and wiring (the non-cell parts are assumed) |

The BMS and balancer are not in this figure; the power block owns them.

## Selected: two layers of four

| | A — two layers of four (selected) | B — one layer of eight |
|---|---|---|
| Envelope | 140 × 132.5 × 69.0 mm | 140 × 265.0 × 36.0 mm |
| Tray, across its lips | 139.5 mm | 272.0 mm |
| Position | X −218…−78, Y ±66.25, on deck 1 to Z 205 | X −218…−78, Y ±132.5, on deck 1 to Z 172 |
| Pack centroid | Z 169.6 | Z 154.2 |
| Robot | 28.65 kg, CG Z 247.72, rear tip 30.05° | 28.65 kg, CG Z 246.21, rear tip 30.20° |
| Spare deck width beside it | 75.2 mm per side | 9.0 mm per side |

🔑 CG does not decide this. The two put the CG at Z 247.72 and 246.21 and
tip backward at 30.05° and 30.20° — inside any honest uncertainty on an
unmeasured model. What decides it is the 75.2 mm of deck left beside the
pack's tray in A, where the BMS, balancer, contactor and fuses go, keeping the
high-current loop short. Option B leaves 9.0 mm per side: too narrow for the
BMS, and narrower than the drawn tray's hold-down posts, so B would need a
hold-down of its own ([pack architecture](pack-architecture.md)).

Option B fits at the adopted station: its tray needs 272.0 mm of deck clear,
the cells' 265.0 with the tray's fit and lips, and gets 290.0, with 18.0 mm to
spare. The study finds that by reading deck 1's
clear width, inside the skirt's foot flange, at each station where the
geometry changes it and at the pack's own faces, every station placed by
the geometry rather than typed:

| X | there | deck clear |
|---:|---|---:|
| −262.0 | the rear foot flange's inner edge | 400.0 mm |
| −261.9 | the wheel wells' rear end | 290.0 mm |
| −230.0 | the rear corners' tangent | 290.0 mm |
| −218.0 | the pack's rear face | 290.0 mm |
| −148.0 | the pack's middle | 290.0 mm |
| −98.1 | the wheel wells' front end | 290.0 mm |
| −78.0 | the pack's front face | 464.0 mm |
| −60.0 | the base plug's rear face | 464.0 mm |

The wells hold the deck to 290 mm along their whole length, so B has the same
18.0 mm wherever it stands over them, at X −262 as at the adopted −218. What
closes on it is the wheel-well deck cut at Y 145, whose edge stands
`params.WELL_GAP` inboard of the plane of the motor's inboard end's face; the
end rises through deck 1 over the wells, beside the pack. The end narrows
inboard of its flange, so the cut could move outboard by what the build
prints between deck 1 and the end, less `WELL_GAP`, and give a little of that
width back. Nothing moves it yet.

The pack's front face at X −78 stops 18 mm short of the column base plug's
flange. It stands over the wheel wells, where deck 1 is cut back to Y 145,
and over the T-spine's cross-bar under the deck; no caster is under it
([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)).

28.65 kg / CG Z 247.72 above is the whole robot: this study and
[deck 1 packing](deck1-packing.md) compute the same robot.

## Not settled here

- Cell length with terminals and busbars. 140 mm is the bare cell; real
  hardware adds roughly 5–8 mm per end. The bare cells' front face stops
  18 mm short of the base plug's flange; [deck 1 packing](deck1-packing.md)
  checks the drawn tray against it: at the drawn station its lip leaves
  14.5 mm, and 9.5 to 6.5 mm with 5 to 8 mm busbar ends.
- Whether v2's four cells are reusable. They were charged to 13.0–13.5 V
  instead of 14.6 V, which does no permanent damage, but a capacity test
  comes first. Four reusable cells still leaves four to buy.
- BMS, balancer, tray and wiring masses are assumed, not selected parts. The
  model draws the tray, printed PETG under two 6061 bars, and computes its mass
  from its volume ([hold-downs](hold-downs.md)); this study keeps its assumed tray.
- Cell compression, venting and service access.
- Thermal behaviour. Peak draw is about 36 A for the pair of motors, 2.3C on
  a 15.5 Ah cell — comfortable for LiFePO₄, not measured here.

Nothing above is a measured or built result, and no cell has been ordered.
