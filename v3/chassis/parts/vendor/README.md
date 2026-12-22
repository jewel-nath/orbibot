# parts/vendor/

> **The files themselves are not in this repository:** they are their makers' own CAD models. This page
> records what was measured from each.

Supplier geometry for the parts v3 actually uses. **Read-only** — nothing here
is edited, and a file that turns out to be wrong is replaced, not patched.

Measured with `build/measure-vendor.py`, which writes
[out/vendor-envelopes.json](../../out/vendor-envelopes.json). Re-run it after
adding a file:

```
"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/measure-vendor.py
```

## What is here, and what the model does with it

Every figure below is `optimalBoundingBox()`, not `Shape.BoundBox` — see the
warning at the end.

| file | measured | v3 models it as | |
|---|---|---|---|
| `motor-zllg65asm250.step` | tyre **Ø173.00 × 44.00**, can Ø126, M16 axle | `params.TYRE_D` / `TYRE_W` / `AXLE_Z` | ✅ exact |
| `driver-zlac8015d.step` | body **150 × 97 × 31**, with terminals **150 × 110.30 × 31** | `params.DRV_*`, body + terminals | ✅ |
| `camera-d435.step` | **25.05 × 90.00 × 25.00** | `D435_L/W/H` = 25 × 90 × 25 | ✅ 0.05 mm over |
| `mini-pc-ser5pro.FCStd` | **125.00 × 110.00 × 40.00** | components.md's recorded size | ✅ exact |
| `tof-vl53l5cx.step` | **25.00 × 10.60 × 10.65** (breakout board) | `params.TOF_BODY_*`, behind a 40 × 28 × 16 mounting window | ✅ exact |
| `cell-32140.step` | **Ø32.00 × 140.00** | nothing — superseded | 🔴 wrong size |
| `lidar-rplidar-a1.FCStd` | **96.17 × 57.70 × 70.00** | a Ø96.8 × 55 cylinder | 🔴 file not trustworthy |

All seven come from the v2 archive or the vendor directly; five are
byte-identical copies of files in `assets/orbibot-v2/`, which stays
read-only. `wheel-85mm.step` was deliberately **not** copied: v3 drives on
173 mm hub motors, so v2's 85 mm wheel is not a v3 part.

## The three that are not simply fine

🔴 **`cell-32140.step` is the Ø32 cell and the real cells are Ø33.**
Its outer cylindrical face is exactly R16.0 and its volume agrees. But
components.md records the delivered cells as **Ø33, not Ø32**, and
`params.PACK_W` is already built on the measured 33.125 mm pitch. So this file
is v2's cell and must not be used to re-derive the pack envelope. It is kept
because the 140 mm length and the terminal detail are still right.

🔴 **`lidar-rplidar-a1.FCStd` is not a usable envelope.** It measures
96.17 × **57.70** × 70.00, spanning Y −44.25…+13.45 — an A1M8 is a round
Ø96.8 body, so a bounding box that is 96 across one axis and 58 across the
other is not the whole part. It is also 70 mm tall against the 55 mm
`build-layout-v3.py` models. The **model is the better figure of the two** here,
because it is the published body size; this file needs replacing before
anything is concluded from it. Until then it is provenance, not evidence.

✅ **The ZLAC8015D's terminals are 13.30 mm, and they are reserved.** Its
body is 150 × 97 × 31 and stands on its narrow side from the deck top at
Z 136. Four terminals, each 10.6 × 19.2 × 11.75 and spanning 43.5 mm of the
length, stand **13.30 mm** off one of its 150 × 31 faces, so the part needs
Z 136…**246.30**: **3.70 mm** under deck 2, which closes over it at Z 250,
before any cable bend radius.

`params.DRV_*` owns that envelope now and `build-layout-v3.py` carries
`Driver_Terminals` as a second, zero-mass body, so the reservation is real
geometry without moving the driver's 0.4 kg up. Which way it faces is
decided ([ADR-0033](../../../docs/adr/0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)):
across the robot in front of the column, its terminal face up, each
channel's end facing its own motor, the right channel's, with the RES
connector, at −Y. Each motor's lead has a room reserved to its own end
([motor leads](../../studies/motor-leads.md)). The model reserves the plugs
on its top, J3, J4 and J5, over their own span, `DRV_TOP_CONN`: J3's and
J4's as the STEP has them, J5's from the vendor's drawing, which the STEP
leaves out. ⚠️ They are **ASSUMED** right-angle plugs, their wires
leaving toward −X back over the upright into the column's cables' room: the
drawing shows plugs whose wires leave straight up, into deck 2, and no
filed document names the plug.

## A trap worth knowing

`Shape.BoundBox` is **not tight on curved surfaces** — it is built from the
control hull and over-reports anything round. Measured that way the hub motor
reads **179.68 mm** across a tyre that is exactly **173.00**, and the 32140
cell reads **34.64** across a true **32.00**. Both look like plausible
findings and both are artefacts. `measure-vendor.py` uses
`optimalBoundingBox()` and records in its JSON which one it managed to use.
