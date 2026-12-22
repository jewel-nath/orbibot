# The v1 layout, frozen

`"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-layout.py`

It builds v1, which is **frozen**: it reads the snapshot of its inputs in
[build/v1/](v1/README.md), never the live `params.py`, and writes
`cad/chassis-layout-v1.FCStd` and its own data in `out/v1/`. What it prints is
held by [its recording](../checks/recorded/build/build-layout.txt), and it is
rebuilt only in the final audit, to compare.

The model the studies read is v3, and
[build-layout-v3.md](build-layout-v3.md) reports what it computes. When v2 was
first built it matched v1 solid for solid and figure for figure; everything
the [migration plans](../design-plan.md) change after that is changed in the
later layouts, never in v1. Nothing is printed or cut from v1.
