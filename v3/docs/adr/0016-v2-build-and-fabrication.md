# ADR-0016 — v2 is built from part modules, for a named printer and laser

**Status: accepted by the owner, 2026-09-24. Implemented in part.** v1 is
frozen on a snapshot of its inputs in `chassis/build/v1/`, and its flat
patterns carry the version in their names, `spine-v1.dxf` and
`dropout-v1.dxf`, the owner's choice when it was frozen. v2 was built at
parity with v1 from part modules, then drew deck 1 as the drilled sheet,
reserved the bumper band's room and drew ADR-0012's mast load path.
FreeCAD's DXF exporter writes R14, so v2's DXFs — deck 1, the spine and the
dropouts — come from `chassis/build/v2/dxf.py`, and all three are previews.
[ADR-0017](0017-wall-bounded-design-case-and-6-mm-deck.md) took deck 1 to
6 mm, so the laser now cuts only 6 mm plate. Of ADR-0011 to ADR-0015's
designs only ADR-0012's is drawn, and neither service is engaged. Its
printer is superseded by [ADR-0028](0028-every-printed-part-on-the-owners-p2s.md):
every printed part on the owner's Bambu Lab P2S. This sets how v2 is built, how v1 stays reproducible, and the
conventions its outputs follow.

## Decision

| | |
|---|---|
| `V2_BUILD` | **one module per part family, and one assembly script** |
| `V1_FROZEN` | **v1's builds read a frozen snapshot of their own inputs** |
| `CAD_TOOLCHAIN` | **FreeCAD scripting**; [ADR-0005](0005-cad-scripting-library.md) stays proposed |
| `PRINTER` | the recorded print service's **Anycubic Kobra 3 Max**, 420 × 420 × 500, 0.4 mm nozzle, no enclosure — to be reconfirmed |
| `METAL_CUT` | a **fiber-laser** service for the 3 mm and 6 mm 6061 — not engaged |
| DXF | **R2000, mm, 1:1, one part per file**, closed outlines, true circles, the cut on layer `CUT`; a hole smaller than the plate is thick, and every tapped hole, is drilled after cutting |
| tolerances | **±0.1 mm** on a cut outline; **0.2 mm per side** for a new printed PETG clearance fit |

## Why

**Part modules.** v1's build-layout.py is one file of over 1,600 lines. v2
adds fixings, a bumper mechanism, a tilt drive, a fan and cable routes, and
parts developed side by side would collide in one file. Each module returns
named solids from params.py; the assembly adds them, applies part_mass.py,
checks interference, the bed and the fixings, and writes the `.FCStd`, the
data the studies read, one STL per printed part and one DXF per flat metal
part. Every module is hashed into v2's recording, so a change to any part
shows.

**A frozen v1.** params.py is hashed by value, so the first v2 edit to it
would move v1, and `CLAUDE.md` wants v1 kept and not edited in place. So
v1's two builds — the layout and the spine assembly, including the
spine-loads arithmetic the spine build prints — are to read a snapshot of
today's inputs and write their data to a folder of their own. params.py then
becomes v2's, and the studies follow v2. v1 is rebuilt once when it is
frozen, and has to print exactly what it recorded: that is the proof the
snapshot is faithful. After that it is rebuilt only in the final audit, to
compare, never to re-record.

**FreeCAD.** No new dependency, a known STL and DXF path, and recorders that
already run it. build123d would add 703 MB across 58 packages, pre-1.0, with
its DXF path untested.

**The makers.** The print service is the one
`print-service-query.md` records. A fiber laser
cuts 3 and 6 mm 6061 to a tighter outline than a router, needs no radius in
an internal corner, and has none of a waterjet's taper. Small holes in 6 mm
plate are drilled instead.

## Consequences

- Every v2 output carries its version: `cad/chassis-layout-v2.FCStd`,
  `parts/flat/<part>-v2.dxf`, and STLs named type-model plus v2.
- A DXF has to locate the holes the laser does not cut, so each one is drawn
  at its finished size on a layer of its own for the fabricator to drill.
- Metal that is not flat — the column tube's holes, both plugs, the sleeves,
  the tie brackets — gets a STEP file and a drawing with a hole table, not a
  DXF.
- Nothing is printed or cut from v1. Its `.FCStd` stays as it is, and its
  spine and dropout flat patterns, which carry no version in their names,
  are to be renamed with one when v1 is frozen, or marked, as the owner
  decides at that step.
- `record-build.py` and `check-build-scripts.py` learn what each build reads —
  the frozen snapshot for v1, the part modules for v2 — and
  `paths.model_fingerprint` names the build it describes.

## What stays open

The laser service itself, its smallest hole in 6 mm 6061 and whether it
compensates for kerf; reconfirming the printer; whether generated STLs are
tracked in git or treated as output to rebuild, the question ADR-0005 raised
for STEP; and when v1 is retired, which is the owner's call.
