"""What does the BUILT model put in the lid's own 3 mm band?

base-lid.py answers that from deck1-packing.py, which lists deck 1 and
nothing else. Three things got past it that way - Deck2, the mast foot
counted twice, and the Lidar_A1M8 body - so the list is not the model. This
asks the model.

NOT one of the five guards. It needs FreeCAD, so it cannot run in the routine
set, and it is deliberately named audit- rather than check- for that reason:

    "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" \\
        chassis/checks/audit-lid-band.py

READ ONLY. It opens the existing document, reads bounding boxes and closes
without saving. It creates no document and edits nothing - unlike
check-freecad.py, which may create one.

A bounding box is not a solid: a part whose box crosses the band may still
miss the lid in plan. Every row here is a thing to look at, not a clash.
"""

import os
import sys

import FreeCAD

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

Z0 = P.SKIRT_Z1
Z1 = P.LID_Z1


def main():
    # build-layout-v3.py writes it here; same join, not a second spelling.
    doc = FreeCAD.openDocument(
        os.path.join(paths.CAD, "chassis-layout-v3.FCStd"))
    rows = []
    for o in doc.Objects:
        shape = getattr(o, "Shape", None)
        if shape is None or shape.isNull():
            continue
        b = shape.BoundBox
        if b.ZMax <= Z0 or b.ZMin >= Z1:
            continue
        rows.append((o.Name, b.XMin, b.XMax, b.YMin, b.YMax,
                     b.ZMin, b.ZMax))
    total = len(doc.Objects)
    FreeCAD.closeDocument(doc.Name)

    out = ["WHAT CROSSES THE LID BAND", "-" * 74]
    out.append("  the lid is Z %.0f..%.0f, proud on the skirt's top edge."
               % (Z0, Z1))
    out.append("  %d of the model's %d objects have a box in that band:"
               % (len(rows), total))
    out.append("")
    out.append("  %-18s %17s %17s %15s"
               % ("object", "X", "Y", "Z"))
    for r in sorted(rows):
        out.append("  %-18s %7.1f..%-8.1f %6.1f..%-8.1f %6.1f..%-6.1f"
                   % (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))
    out.append("")
    out.append("  a box is not a solid. Each row is a thing to LOOK at.")
    print("\n".join(out))


# Called at top level, not under __name__ == "__main__": freecadcmd execs the
# file without setting that, which is why the build scripts run this way too.
main()
