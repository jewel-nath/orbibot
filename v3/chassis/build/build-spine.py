"""Build the v1 metal spine assembly - the one part that carries everything.

Run:  "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-spine.py

Produces  chassis/cad/spine-assembly-v1.FCStd  and, if Draft is importable,
its flat patterns, parts/flat/spine-v1.dxf and dropout-v1.dxf. They are v1's
and are not for cutting: nothing is made from v1 (ADR-0016).

FROZEN with v1. It reads build/v1/params_v1.py and spine_loads_v1.py, the
snapshot taken when the v2 migration began, never the live files; see
build/v1/README.md.

Two dropout plates and a cross-member tie the drive motors to deck 1. It is
metal, decided 2026-09-10, because it is the load path: 18 N.m of peak torque
reacts as a couple across the axle's 12mm flats, and PETG creeps under the
continuous figure.

Geometry comes from the params snapshot, shared with build-layout.py. Do not
copy a number out of here into that file - import it.

It prints spine-loads' stress checks in both candidate materials, so the
steel-or-aluminium choice can be made against numbers rather than a feeling.
"""
import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
sys.path.insert(0, paths.V1)

import FreeCAD as App
import Part
from FreeCAD import Vector

import params_v1 as P
from fcstd_gui import write_gui_document, model_bbox

# spine-loads owns every load figure this assembly is checked on; v1 prints
# the frozen copy of it.
_spec = importlib.util.spec_from_file_location(
    "spine_loads_v1", os.path.join(paths.V1, "spine_loads_v1.py"))
spine_loads = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spine_loads)

HERE = os.path.dirname(os.path.abspath(__file__))
# The assembly is a CAD document; the DXFs sit with the fabricator's files,
# each named with its version, and nothing is cut from v1's.
PARTS = paths.FLAT

doc = App.newDocument("spine-assembly")


def solid(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    o.Visibility = True
    return o


# --------------------------------------------------------------- dropout
# The plate is vertical, thin in Y, so it is stiff exactly where the loads
# are: wheel weight in Z, torque reaction in the XZ plane.
def dropout(sign):
    """One dropout plate. sign is +1 for the left side."""
    y_face = sign * (P.TRACK / 2.0 - P.BRK_OFF)      # inboard face of the plate
    y0 = y_face - P.BRK_T if sign > 0 else y_face

    plate = Part.makeBox(P.BRK_W, P.BRK_T, P.SPINE_Z0 - P.BRK_Z0,
                         Vector(-P.BRK_W / 2, y0, P.BRK_Z0))

    # tabs on top, through the spine's slots - laser-cut tab and slot, so the
    # two plates locate each other instead of relying on the bolts for it
    for i in range(P.TAB_N):
        x = (i - (P.TAB_N - 1) / 2.0) * (P.BRK_W / 2.0)
        plate = plate.fuse(Part.makeBox(P.TAB_W, P.BRK_T, P.SPINE_T,
                                        Vector(x - P.TAB_W / 2, y0, P.SPINE_Z0)))

    # THE SLOT. Width is the axle's across-flats, not its thread diameter -
    # the flats have to bear on these two faces or no torque is reacted.
    w = P.AXLE_FLAT + 2 * P.SLOT_FIT
    cut = Part.makeBox(w, P.BRK_T + 2, P.SLOT_ADJUST + P.AXLE_THREAD_D,
                       Vector(-w / 2, y0 - 1,
                              P.AXLE_Z - (P.SLOT_ADJUST + P.AXLE_THREAD_D) / 2))
    # rounded ends, so the axle seats and the corners do not concentrate stress
    for dz in (-P.SLOT_ADJUST / 2, P.SLOT_ADJUST / 2):
        cut = cut.fuse(Part.makeCylinder(
            w / 2, P.BRK_T + 2, Vector(0, y0 - 1, P.AXLE_Z + dz),
            Vector(0, 1, 0)))
    plate = plate.cut(cut)

    # M6 clearance, plate to TIE BRACKET, clear of the slot.
    #
    # These two holes were labelled "plate to deck 1" until 2026-09-17, and
    # they could never have done that: they are horizontal, along Y, at
    # Z 110, and deck 1's underside is Z 130. A sideways bolt 20 mm below a
    # horizontal plate reaches nothing. Nothing else in the model used them.
    # See chassis/studies/caster-dropout-fixing.md.
    #
    # They are the tie bracket's now, and their Z comes from the bracket's
    # vertical leg rather than from a literal - 6 mm lower than the old 110.
    for x in (-P.TIE_BOLT_X, P.TIE_BOLT_X):
        plate = plate.cut(Part.makeCylinder(
            3.3, P.BRK_T + 2, Vector(x, y0 - 1, P.TIE_BOLT_Z),
            Vector(0, 1, 0)))
    return plate


for side, sgn in (("L", 1), ("R", -1)):
    solid("Dropout_%s" % side, dropout(sgn))


# ----------------------------------------------------------- tie bracket
# What holds the tab joint together. Until 2026-09-17 nothing did: the tabs
# were a slip fit, so the joint carried shear and no uplift at all, and a
# side push at the head lifts one dropout off the spine. A stock 40 x 40 x 5
# 6061 angle sits in the open space under the spine, its horizontal leg
# threaded onto the two deck-to-spine bolts that already pass through there,
# its vertical leg bolted to the dropout plate. No new hole in the spine.
def tie_bracket(sign):
    """One angle, heel in the corner between the plate face and the spine."""
    y_in = sign * (P.TRACK / 2.0 - P.BRK_OFF - P.BRK_T)   # plate inboard face
    y_v = min(y_in, y_in - sign * P.TIE_T)                # vertical leg
    y_h = min(y_in, y_in - sign * P.TIE_LEG)              # horizontal leg

    leg_v = Part.makeBox(P.TIE_LEN, P.TIE_T, P.TIE_LEG,
                         Vector(-P.TIE_LEN / 2, y_v, P.SPINE_Z0 - P.TIE_LEG))
    leg_h = Part.makeBox(P.TIE_LEN, P.TIE_LEG, P.TIE_T,
                         Vector(-P.TIE_LEN / 2, y_h, P.SPINE_Z0 - P.TIE_T))
    ang = leg_v.fuse(leg_h)

    # into the dropout plate - the same two holes the plate already has
    for x in (-P.TIE_BOLT_X, P.TIE_BOLT_X):
        ang = ang.cut(Part.makeCylinder(
            3.3, P.TIE_T + 2, Vector(x, y_v - 1, P.TIE_BOLT_Z),
            Vector(0, 1, 0)))
    # the deck-to-spine bolts pass on through - no new hole in the spine
    for x in (-P.SPINE_W / 2 + 12, P.SPINE_W / 2 - 12):
        ang = ang.cut(Part.makeCylinder(
            3.3, P.TIE_T + 2, Vector(x, sign * (span / 2 - 25),
                                     P.SPINE_Z0 - P.TIE_T - 1)))
    return ang

# ----------------------------------------------------------------- spine
# Horizontal tie between the two dropout tops. The wheel hangs BRK_OFF
# outboard of its plate, so each plate carries an out-of-plane moment and
# wants to tip its top inboard; this plate is what stops it.
span = 2 * (P.TRACK / 2.0 - P.BRK_OFF)
spine = Part.makeBox(P.SPINE_W, span, P.SPINE_T,
                     Vector(-P.SPINE_W / 2, -span / 2, P.SPINE_Z0))
for sgn in (1, -1):
    y_face = sgn * (P.TRACK / 2.0 - P.BRK_OFF)
    y0 = y_face - P.BRK_T if sgn > 0 else y_face
    for i in range(P.TAB_N):
        x = (i - (P.TAB_N - 1) / 2.0) * (P.BRK_W / 2.0)
        spine = spine.cut(Part.makeBox(
            P.TAB_W + 0.3, P.BRK_T + 0.3, P.SPINE_T + 2,
            Vector(x - (P.TAB_W + 0.3) / 2, y0 - 0.15, P.SPINE_Z0 - 1)))
# M6 clearance, spine to deck 1. The middle pair moved out to the corners
# when the spine widened - the centre is the mast foot's now.
for x in (-P.SPINE_W / 2 + 12, P.SPINE_W / 2 - 12):
    for y in (-span / 2 + 25, span / 2 - 25):
        spine = spine.cut(Part.makeCylinder(3.3, P.SPINE_T + 2,
                                            Vector(x, y, P.SPINE_Z0 - 1)))

# M6 clearance, MAST FOOT through deck 1 into the spine. This is why the
# spine is 120 wide: the foot's couple has to reach 6 mm of metal, not the
# 3 mm deck sheet. See chassis/studies/deck-load.md.
for x in (-P.MAST_BOLT, P.MAST_BOLT):
    for y in (-P.MAST_BOLT, P.MAST_BOLT):
        spine = spine.cut(Part.makeCylinder(3.3, P.SPINE_T + 2,
                                            Vector(x, y, P.SPINE_Z0 - 1)))
solid("Spine", spine)

for side, sgn in (("L", 1), ("R", -1)):
    solid("TieBracket_%s" % side, tie_bracket(sgn))

doc.recompute()

# ------------------------------------------------------------------ checks
# All of this used to live here, and none of it ever needed FreeCAD - it is
# params.py arithmetic from end to end. It moved to studies/spine-loads.py on
# 2026-09-19 so that check-doc-figures.py can hold it to a document: a script
# in build/ cannot be run by the guards, so every figure printed here was
# unreachable, and seven of them in studies/deck-load.md were a generation
# behind. One implementation, two entry points.
#
# The bracket's mass is the exception: the study has only the nominal section,
# and the modelled solid carries a chamfer. It is weighed here and passed in.
spine_loads.main(tie_kg=doc.getObject("TieBracket_L").Shape.Volume / 1000.0
                 * P.MATERIALS["6061-T6 aluminium"]["density"] / 1000.0)

# ------------------------------------------------------------------ output
if not os.path.isdir(PARTS):
    os.makedirs(PARTS)
out = os.path.join(paths.CAD, "spine-assembly-v1.FCStd")
doc.saveAs(out)
write_gui_document(out, [o.Name for o in doc.Objects], model_bbox(doc))
print("saved %s (%d bytes)" % (out, os.path.getsize(out)))

# flat patterns for the laser cutter, if Draft is available headless
try:
    import Draft
    import importDXF
    for name in ("Dropout_L", "Spine"):
        obj = doc.getObject(name)
        # the largest planar face is the one to cut
        face = max(obj.Shape.Faces, key=lambda f: f.Area)
        flat = doc.addObject("Part::Feature", name + "_flat")
        flat.Shape = face
        doc.recompute()
        dxf = os.path.join(PARTS, name.lower().replace("_l", "") + "-v1.dxf")
        importDXF.export([flat], dxf)
        print("  DXF %s  (%.0f mm2)" % (dxf, face.Area))
except Exception as exc:
    print("  DXF export unavailable headless (%s)" % exc)
    print("  Open the FCStd and use File > Export > DXF on the largest face.")
