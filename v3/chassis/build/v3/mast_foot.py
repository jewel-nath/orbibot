"""The column's base plug on deck 1, and the shroud round it (ADR-0012).

  ColumnBasePlug  machined 6061: a MAST_FOOT square flange on deck 1, drilled
                  for the four mast bolts, and a solid spigot PLUG_H up inside
                  the tube, tapped for sixteen cross bolts
  MastShroud      printed, what is left of the foot: it stands on the flange,
                  screwed down by four foot tabs, and holds deck 2 up on
                  heat-set inserts in its top corners (ADR-0027). Its windows
                  reach the cross bolts, and the front one lets the cables
                  out.

The cross bolts' holes are here, tapped in the spigot, and clearance in the
tube in mast.py, from the one list below; fixings.py draws the bolts.
chassis/studies/mast-foot-fixing.py sizes the joint.
"""
import Part
from FreeCAD import Vector

import params as P

# The spigot's side: the tube's bore less the fit on each side.
SPIGOT = P.COL_SIDE - 2 * P.COL_WALL - 2 * P.SPIGOT_FIT


def cross_bolts():
    """The sixteen cross bolts as (axis, sign, offset, z). A bolt runs along
    `axis` through the face on the `sign` side, `offset` along that face from
    its centre line. Through the front and rear faces they take a sideways
    push, through the sides a fore-aft one."""
    out = []
    for axis, levels in (("x", P.PLUG_Z_X), ("y", P.PLUG_Z_Y)):
        for sign in (1, -1):
            for z in levels:
                for off in (P.PLUG_CROSS_OFF, -P.PLUG_CROSS_OFF):
                    out.append((axis, sign, off, z))
    return out


def radial(axis, sign, off, z, d, depth, face):
    """A hole of diameter d running inward from a face `face` from the
    column's axis, `depth` deep, started 1 mm outside it."""
    if axis == "x":
        base, n = Vector(sign * (face + 1), off, z), Vector(-sign, 0, 0)
    else:
        base, n = Vector(off, sign * (face + 1), z), Vector(0, -sign, 0)
    return Part.makeCylinder(d / 2, depth + 1, base, n)


def plug():
    z0 = P.DECK_Z + P.DECK_T
    half = P.MAST_FOOT / 2.0
    out = Part.makeBox(P.MAST_FOOT, P.MAST_FOOT, P.PLUG_T,
                       Vector(-half, -half, z0))
    out = out.fuse(Part.makeBox(SPIGOT, SPIGOT, P.PLUG_H,
                                Vector(-SPIGOT / 2, -SPIGOT / 2, P.COL_Z0)))
    clear = P.ISO_METRIC[P.MAST_BOLT_M]["clear"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            out = out.cut(Part.makeCylinder(
                clear / 2, P.PLUG_T + 2,
                Vector(sx * P.MAST_BOLT, sy * P.MAST_BOLT, z0 - 1)))
    # threads drawn as bores, as the top plug's are
    tap = P.ISO_METRIC[P.PLUG_CROSS_M]["tap"]
    for axis, sign, off, z in cross_bolts():
        out = out.cut(radial(axis, sign, off, z, tap, P.PLUG_CROSS_DP,
                             SPIGOT / 2))
    # the shroud's feet, tapped through the flange (ADR-0027)
    foot_tap = P.ISO_METRIC[P.SHROUD_BOLT_M]["tap"]
    for x, y in P.SHROUD_FEET:
        out = out.cut(Part.makeCylinder(foot_tap / 2, P.PLUG_T + 2,
                                        Vector(x, y, z0 - 1)))
    return out.removeSplitter()


def insert_block():
    """The block in the shroud's +X +Y inner corner that holds deck 2's
    insert, as deep as the insert's boss at its inner edges. Its underside
    falls 45 degrees to the walls, so the shroud prints standing without
    support under it."""
    ins = P.INSERT[P.DECK2_SCREW_M]
    r = P.INSERT_BOSS_OVER_OD * ins["od"] / 2
    b0, b1 = P.DECK2_SCREW_AT - r, P.SHROUD_W / 2 - P.SHROUD_T
    z_top = P.DECK2_Z0 - P.SHROUD_T + 1
    z_in = P.DECK2_Z0 - (ins["le"] + P.INSERT_MELT + P.INSERT_FLOOR)
    z_low = z_in - (b1 - b0)
    out = Part.makeBox(b1 - b0, b1 - b0, z_top - z_low, Vector(b0, b0, z_low))
    # each wedge takes what lies under the 45 degree plane off one inner edge
    for along in ("x", "y"):
        pts = [(b0 - 1, z_in + 1), (b1 + 1, z_in - (b1 + 1 - b0)),
               (b1 + 1, z_low - 1), (b0 - 1, z_low - 1)]
        if along == "x":
            poly = [Vector(u, b0 - 1, z) for u, z in pts]
            dirn = Vector(0, b1 - b0 + 2, 0)
        else:
            poly = [Vector(b0 - 1, u, z) for u, z in pts]
            dirn = Vector(b1 - b0 + 2, 0, 0)
        wedge = Part.Face(Part.makePolygon(poly + poly[:1])).extrude(dirn)
        out = out.cut(wedge)
    return out


def shroud():
    h, inner = P.SHROUD_W / 2.0, P.SHROUD_W - 2 * P.SHROUD_T
    z0, z1 = P.COL_Z0, P.DECK2_Z0
    out = Part.makeBox(P.SHROUD_W, P.SHROUD_W, z1 - z0, Vector(-h, -h, z0))
    # open underneath, closed by its top plate
    out = out.cut(Part.makeBox(inner, inner, z1 - z0 - P.SHROUD_T + 1,
                               Vector(-inner / 2, -inner / 2, z0 - 1)))
    bore = P.COL_PASS
    out = out.cut(Part.makeBox(bore, bore, P.SHROUD_T + 2,
                               Vector(-bore / 2, -bore / 2,
                                      z1 - P.SHROUD_T - 1)))
    # One window a face, over that face's bolt heads and washers. The front
    # one runs on up to the top plate, over the tube's cable window.
    reach = P.ISO_METRIC[P.PLUG_CROSS_M]["washer_od"] / 2 + 1.5
    w = P.SHROUD_WIN_W
    for axis, levels in (("x", P.PLUG_Z_X), ("y", P.PLUG_Z_Y)):
        for sign in (1, -1):
            lo = min(levels) - reach
            hi = (P.COL_WIN_Z1 if (axis, sign) == ("x", 1)
                  else max(levels) + reach)
            a0 = h - P.SHROUD_T - 1 if sign > 0 else -h - 1
            if axis == "x":
                cut = Part.makeBox(P.SHROUD_T + 2, w, hi - lo,
                                   Vector(a0, -w / 2, lo))
            else:
                cut = Part.makeBox(w, P.SHROUD_T + 2, hi - lo,
                                   Vector(-w / 2, a0, lo))
            out = out.cut(cut)
    # ADR-0027: a foot tab each side of the side windows, for a bolt through
    # a sleeve into the flange, and a block in each top corner for deck 2's
    # insert
    half, t = P.SHROUD_FOOT / 2, P.SHROUD_FOOT_T
    pocket = (P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.SHROUD_BOLT_M]["d"]
              + 2 * P.SLEEVE_FIT)
    for x, y in P.SHROUD_FEET:
        y0 = (h - P.SHROUD_T) if y > 0 else -(abs(y) + half)
        out = out.fuse(Part.makeBox(P.SHROUD_FOOT, abs(y) + half - h
                                    + P.SHROUD_T, t,
                                    Vector(x - half, y0, z0)))
        out = out.cut(Part.makeCylinder(pocket / 2, t + 2,
                                        Vector(x, y, z0 - 1)))
    block = insert_block()
    for k in range(4):
        one = block.copy()
        one.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 90.0 * k)
        out = out.fuse(one)
    ins = P.INSERT[P.DECK2_SCREW_M]
    a = P.DECK2_SCREW_AT
    for sx in (1, -1):
        for sy in (1, -1):
            out = out.cut(Part.makeCylinder(
                ins["pocket"] / 2, ins["le"] + P.INSERT_MELT + 1,
                Vector(sx * a, sy * a, z1 - ins["le"] - P.INSERT_MELT)))
    return out.removeSplitter()


def parts():
    tap = P.ISO_METRIC[P.PLUG_CROSS_M]["tap"]
    # taps square to each other must miss, and opposite ones must not meet
    assert P.PLUG_STAGGER > tap + 1.0
    assert 2 * P.PLUG_CROSS_DP < SPIGOT
    assert P.PLUG_CROSS_LE >= 1.5 * P.ISO_METRIC[P.PLUG_CROSS_M]["d"]
    assert P.PLUG_CROSS_DP > P.PLUG_CROSS_LE
    # the cables bend out above the spigot, not into it
    assert P.COL_Z0 + P.PLUG_H < P.COL_WIN_Z0
    base = plug()
    assert base.isValid() and len(base.Solids) == 1
    cover = shroud()
    assert cover.isValid() and len(cover.Solids) == 1
    return [("ColumnBasePlug", base, 0.0),
            ("MastShroud", cover, 0.0)]
