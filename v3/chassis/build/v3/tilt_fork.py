"""The tilt fork over the column top, ADR-0008.

The axis sits on the column centreline, so the yoke cannot be a rear bracket:
it reaches PAST the head on both sides. yoke-fork.py sized the arms and the
joint; this draws what it sized.

Three parts, because the load path changes material twice: a printed fork,
a 6061 plug whose spigot goes down INSIDE the bore, and the four sleeves the
bolts actually clamp, so their preload stands in metal (ADR-0007). Its bolt
pattern is the interface a future, larger head has to match.
"""
import Part
from FreeCAD import Vector

import params as P
from .mast import COL_Z1, camera_taps, cross_holes

FORK_IN = P.HEAD_W / 2.0 + P.FORK_GAP       # arm inner face
FORK_HALF = FORK_IN + P.FORK_ARM_T          # arm outer face - half the fork
FORK_Z0 = COL_Z1 + P.FORK_PLUG_T            # the base sits on the plug flange
FORK_Z1 = P.HEAD_Z + P.FORK_BOSS_D / 2.0    # the arms end at the boss


def plug(z1):
    """6061 plug: a flange on the tube top, a spigot down inside the bore.

    The spigot is what puts the couple into the tube wall, and it is inside
    the bore rather than around the tube.
    """
    sp = P.COL_SIDE - 2 * P.COL_WALL - 2 * P.FORK_PLUG_FIT
    out = Part.makeBox(sp, sp, P.FORK_PLUG_H,
                       Vector(-sp / 2, -sp / 2, z1 - P.FORK_PLUG_H))
    out = out.fuse(Part.makeBox(
        P.FORK_PLUG_W, P.FORK_PLUG_W, P.FORK_PLUG_T,
        Vector(-P.FORK_PLUG_W / 2, -P.FORK_PLUG_W / 2, z1)))
    # the cable way, which is why the spigot is a tube and not a bar
    out = out.cut(Part.makeCylinder(
        P.FORK_CABLE_D / 2, P.FORK_PLUG_H + P.FORK_PLUG_T + 2,
        Vector(0, 0, z1 - P.FORK_PLUG_H - 1)))
    # M4 tapped pilots: full flange thickness is 1.5 x D.
    for sx in (-1, 1):
        for sy in (-1, 1):
            out = out.cut(Part.makeCylinder(
                P.FORK_TAP_D / 2, P.FORK_PLUG_T + 2,
                Vector(sx * P.FORK_BOLT, sy * P.FORK_BOLT, z1 - 1)))
    return camera_taps(cross_holes(out, z1, spigot=True))


def fork(z0, z1):
    """Base plate, two arms and two bearing bosses, as one printed part."""
    # Grown past the square in X to carry the tilt end stops' posts.
    assert (P.FORK_PLATE_XR >= P.FORK_FLANGE / 2
            and P.FORK_PLATE_XF >= P.FORK_FLANGE / 2)
    out = Part.makeBox(P.FORK_PLATE_XR + P.FORK_PLATE_XF, 2 * FORK_HALF,
                       P.FORK_FLANGE_T,
                       Vector(-P.FORK_PLATE_XR, -FORK_HALF, z0))
    for sy in (-1, 1):
        y0 = FORK_IN if sy > 0 else -FORK_HALF
        out = out.fuse(Part.makeBox(
            P.FORK_ARM_D, P.FORK_ARM_T, z1 - (z0 + P.FORK_FLANGE_T),
            Vector(-P.FORK_ARM_D / 2, y0, z0 + P.FORK_FLANGE_T)))
        out = out.fuse(Part.makeCylinder(
            P.FORK_BOSS_D / 2, P.FORK_ARM_T, Vector(0, y0, P.HEAD_Z),
            Vector(0, 1, 0)))
    # The four re-entrant X-side roots carry fore/aft arm bending.
    # Select by geometry, not OCC edge numbers; do not round into the head.
    out = out.removeSplitter()
    roots = []
    for edge in out.Edges:
        bb = edge.BoundBox
        if (abs(bb.ZMin - (z0 + P.FORK_FLANGE_T)) < 1e-6
                and bb.ZLength < 1e-6 and bb.XLength < 1e-6
                and abs(abs(bb.XMin) - P.FORK_ARM_D / 2) < 1e-6
                and abs(bb.YLength - P.FORK_ARM_T) < 1e-6):
            roots.append(edge)
    assert len(roots) == 4, "Expected four arm-to-plate root edges"
    out = out.makeFillet(P.FORK_ROOT_R, roots)
    assert out.isValid(), "Invalid fork root fillets"
    # the tilt bore, through both arms. NO BEARING IS SELECTED.
    out = out.cut(Part.makeCylinder(
        P.FORK_BORE_D / 2, 2 * FORK_HALF + 2,
        Vector(0, -FORK_HALF - 1, P.HEAD_Z), Vector(0, 1, 0)))
    # pockets for the four sleeves
    for sx in (-1, 1):
        for sy in (-1, 1):
            out = out.cut(Part.makeCylinder(
                P.FORK_SLEEVE_OD / 2 + P.FORK_SLEEVE_FIT, P.FORK_FLANGE_T + 2,
                Vector(sx * P.FORK_BOLT, sy * P.FORK_BOLT, z0 - 1)))
    return out


def sleeves(z0):
    """The four 6061 tubes the fork's bolts clamp, so the preload stands in
    metal (ADR-0007)."""
    out = None
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = Vector(sx * P.FORK_BOLT, sy * P.FORK_BOLT, z0)
            s = Part.makeCylinder(P.FORK_SLEEVE_OD / 2, P.FORK_FLANGE_T,
                                  c).cut(
                Part.makeCylinder(P.FORK_SLEEVE_ID / 2, P.FORK_FLANGE_T + 2,
                                  c + Vector(0, 0, -1)))
            out = s if out is None else out.fuse(s)
    return out


def parts():
    top = plug(COL_Z1)
    assert top.isValid() and len(top.Solids) == 1
    assert P.FORK_PLUG_T >= 1.5 * P.FORK_BOLT_D
    assert P.FORK_CROSS_LE >= 1.5 * P.FORK_BOLT_D
    assert P.FORK_CROSS_DP < (P.COL_SIDE - 2 * P.COL_WALL
                              - 2 * P.FORK_PLUG_FIT - P.FORK_CABLE_D) / 2
    # 0.15 was the placeholder box's literal, kept as print-plan.py's anchor.
    # The plug and the sleeves get none, because the box had no metal in it
    # to be typed.
    return [("ColumnTopPlug", top, 0.0),
            ("TiltFork", fork(FORK_Z0, FORK_Z1), 0.15),
            ("ForkSleeves", sleeves(FORK_Z0), 0.0)]
