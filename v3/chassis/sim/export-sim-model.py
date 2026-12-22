"""Dump every part of a layout for the MuJoCo model: a mesh, its mass properties, its colour.

    "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/sim/export-sim-model.py
    ORBIBOT_SIM_LAYOUT=v2 "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/sim/export-sim-model.py

The first dumps v3, the drawn design; the second v2, on its snapshot. The
layout comes from ORBIBOT_SIM_LAYOUT alone (sim_layout.py): freecadcmd does
not hand a script its arguments, so --layout cannot reach it.

Reads cad/chassis-layout-<layout>.FCStd and the masses in
out/<layout>/print-geometry.json, the build's own, so the simulated robot
weighs what its build says it does. Writes out/<layout>/sim/parts.json and one
STL per part in out/<layout>/sim/meshes/, in millimetres and the CAD's own
frame. It decides nothing about joints or bodies; sim_model.py does that.
Re-run it after every build of that layout.
"""

import json
import os
import re
import shutil
import struct
import sys
import traceback
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import sim_layout
LAYOUT = sim_layout.choose()

import FreeCAD as App
import MeshPart

CAD = os.path.join(paths.CAD, "chassis-layout-%s.FCStd" % LAYOUT)
# CG markers and reserved-room proposals: drawn in the CAD, not parts.
SKIP = ("Ref_", "Res_")
GREY = 0xB4B4B4FF


def fail(message):
    # freecadcmd drops a SystemExit's message, so print it first.
    print("FAILED: " + message)
    raise SystemExit(1)


def colours():
    gui = zipfile.ZipFile(CAD).read("GuiDocument.xml").decode()
    out = {}
    for name, body in re.findall(r'<ViewProvider name="([^"]+)"[^>]*>(.*?)</ViewProvider>', gui, re.S):
        m = re.search(r'name="ShapeColor".*?PropertyColor value="(\d+)"', body, re.S)
        c = int(m.group(1)) if m else GREY
        out[name] = [((c >> s) & 255) / 255.0 for s in (24, 16, 8)] + [1.0]
    return out


def write_stl(path, shape):
    # Light enough for built-in graphics at full frame rate. Curves are what
    # cost triangles, so a fastener's are coarse and a tyre's stay round.
    diag = shape.BoundBox.DiagonalLength
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=min(max(diag / 150.0, 0.3), 2.0),
                                  AngularDeflection=0.5 if diag < 60.0 else 0.2, Relative=False)
    points, tris = mesh.Topology
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(tris)))
        for t in tris:
            f.write(struct.pack("<3f", 0.0, 0.0, 0.0))
            for i in t:
                p = points[i]
                f.write(struct.pack("<3f", p.x, p.y, p.z))
            f.write(b"\0\0")
    return len(tris)


def solids(shape, kg):
    """Each solid's share of the part's mass, centroid (mm) and inertia about it (kg m2).

    The mass is spread evenly over the part's volume, as the build's own centroid assumes.
    """
    sols = shape.Solids
    vol = sum(s.Volume for s in sols)
    out = []
    for s in sols:
        m = kg * s.Volume / vol
        c = s.CenterOfMass
        # MatrixOfInertia is about the centroid at unit density, in mm^5.
        k = m / s.Volume * 1e-6
        I = s.MatrixOfInertia
        out.append({"m": m, "c": [c.x, c.y, c.z],
                    "I": [[I.A11 * k, I.A12 * k, I.A13 * k],
                          [I.A21 * k, I.A22 * k, I.A23 * k],
                          [I.A31 * k, I.A32 * k, I.A33 * k]]})
    return out


def main():
    geometry = json.load(open(paths.PRINT_GEOMETRY))
    masses = {n: p["kg"] for n, p in geometry["parts"].items()}
    rgba = colours()
    if os.path.isdir(paths.SIM_MESHES):
        shutil.rmtree(paths.SIM_MESHES)
    os.makedirs(paths.SIM_MESHES)

    doc = App.openDocument(CAD)
    parts, tris, worst = {}, 0, (0.0, "")
    for o in doc.Objects:
        if o.Name.startswith(SKIP) or not hasattr(o, "Shape") or o.Shape.isNull():
            continue
        if o.Name not in masses:
            fail("%s is in the CAD but not in print-geometry.json: rebuild" % o.Name)
        kg = masses[o.Name]
        sol = solids(o.Shape, kg) if kg > 0 else []
        if sol:
            # The build's centroid, to the 0.01 mm it records, is the check on this one.
            cx = sum(s["m"] * s["c"][0] for s in sol) / kg
            cz = sum(s["m"] * s["c"][2] for s in sol) / kg
            p = geometry["parts"][o.Name]
            off = max(abs(cx - p["x"]), abs(cz - p["z"]))
            worst = max(worst, (off, o.Name))
        mesh = o.Name + ".stl"
        tris += write_stl(os.path.join(paths.SIM_MESHES, mesh), o.Shape)
        b = o.Shape.BoundBox
        parts[o.Name] = {"kg": kg, "solids": sol, "rgba": rgba.get(o.Name),
                         "mesh": mesh, "bbox": [b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax]}
    App.closeDocument(doc.Name)

    missing = sorted(n for n in set(masses) - set(parts) if not n.startswith(SKIP))
    if missing:
        fail("in print-geometry.json but not the CAD: %s" % ", ".join(missing))
    with open(paths.SIM_PARTS, "w") as f:
        json.dump({"_source": "export-sim-model.py", "_built": geometry["_built"],
                   "_inputs": geometry["_inputs"], "parts": parts}, f, indent=1)
    total = sum(p["kg"] for p in parts.values())
    print("parts           %d, %d triangles" % (len(parts), tris))
    print("mass            %.4f kg" % total)
    print("centroid check  worst %.3f mm off the build's, at %s" % worst)
    if worst[0] > 0.05:
        fail("a centroid disagrees with the build's: is the CAD on disk the one it built?")


try:
    main()
except SystemExit:
    raise
except Exception:
    # freecadcmd swallows tracebacks otherwise.
    traceback.print_exc()
    raise SystemExit(1)
