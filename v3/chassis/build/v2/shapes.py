"""Solid helpers more than one part family uses."""
import math

import FreeCAD
import Part
from FreeCAD import Vector, Rotation, Placement

import decisions as D
import params as P


def rounded_box(x0, x1, y0, y1, z0, z1, r):
    """Box with its four vertical edges filleted - the base's plan shape."""
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))
    vertical = [e for e in b.Edges
                if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-6
                and abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) < 1e-6]
    return b.makeFillet(r, vertical)


def tube(r, h, base):
    """Cylinder with its axis along +Y, starting at base."""
    return Part.makeCylinder(r, h, Vector(*base), Vector(0, 1, 0))


def sq_tube(side, wall, z0, z1):
    """Hollow square tube on the Z axis, centred on X=Y=0."""
    h = z1 - z0
    outer = Part.makeBox(side, side, h, Vector(-side / 2, -side / 2, z0))
    b = side - 2 * wall
    bore = Part.makeBox(b, b, h + 2, Vector(-b / 2, -b / 2, z0 - 1))
    return outer.cut(bore)


def soft_box(x0, x1, y0, y1, z0, z1, r):
    """Box with every edge filleted."""
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))
    return b.makeFillet(r, b.Edges)


def square_shell(side, wall, r, z0, z1):
    """Rounded square tube on the Z axis, centred on X=Y=0."""
    h = side / 2.0
    return rounded_box(-h, h, -h, h, z0, z1, r).cut(
        rounded_box(-h + wall, h - wall, -h + wall, h - wall,
                    z0 - 1, z1 + 1, r - wall))


def oriented_box(l, w, h, cx, cy, cz, deg, pitch=0.0):
    """Box of l (outward) x w x h, centred at (cx,cy,cz), yawed by deg and
    pitched nose-down by pitch."""
    b = Part.makeBox(l, w, h, Vector(-l / 2, -w / 2, -h / 2))
    b.Placement = Placement(Vector(cx, cy, cz),
                            Rotation(Vector(0, 0, 1), deg).multiply(
                                Rotation(Vector(0, 1, 0), pitch)))
    return b


def nut_block(origin, e, u0, u1, d, z_top, above, size):
    """A printed block under a flange whose underside is at z_top, holding a
    nut for a bolt down through the flange, and what is cut for that bolt.
    Returns (block, cut).

    In plan it runs along the unit vector e from `origin`: from u0, where it
    springs from a wall, to u1, its open end, LID_NUT_BLOCK across, with the
    bolt at u = d. Its underside slopes 45 degrees up to u1, so a part printed
    standing on that wall needs no support under it. The cut is the nut's
    washer, LID_CLAMP_OD across, against the flange, and the nut's hex under
    it with two corners along e; the slots they slide in by from u1; the
    bore for the bolt's end through the floor under them; and the sleeve's
    pocket up through `above` of flange.
    """
    m = P.ISO_METRIC[size]
    fit = D.PETG_FIT_MM
    ring = P.SKIRT_WASHER_T + fit              # the washer's slot
    slot = m["nut_m"] + fit                    # and the nut's, under it
    floor = z_top - ring - slot - P.LID_NUT_FLOOR
    w = P.LID_NUT_BLOCK / 2.0
    # local u along e, v across it, z up
    section = Part.Face(Part.makePolygon([
        Vector(u0, -w, z_top), Vector(u1, -w, z_top),
        Vector(u1, -w, floor), Vector(u0, -w, floor - (u1 - u0)),
        Vector(u0, -w, z_top)]))
    block = section.extrude(Vector(0, 2 * w, 0))
    wide = P.LID_CLAMP_OD + 2 * fit
    z_nut = z_top - ring
    cut = Part.makeCylinder(wide / 2.0, ring, Vector(d, 0, z_nut)).fuse(
        Part.makeBox(u1 + 1.0 - d, wide, ring, Vector(d, -wide / 2.0, z_nut)))
    across = m["nut_s"] + 2 * fit
    r = across / math.sqrt(3.0)
    hexagon = Part.Face(Part.makePolygon(
        [Vector(d + r * math.cos(math.radians(60 * i)),
                r * math.sin(math.radians(60 * i)), z_nut - slot)
         for i in range(7)])).extrude(Vector(0, 0, slot))
    cut = cut.fuse(hexagon).fuse(Part.makeBox(
        u1 + 1.0 - d, across, slot, Vector(d, -across / 2.0, z_nut - slot)))
    cut = cut.fuse(Part.makeCylinder(
        m["clear"] / 2.0, P.LID_NUT_FLOOR + (u1 - u0) + 2.0,
        Vector(d, 0, floor - (u1 - u0) - 1.0)))
    pocket = P.SLEEVE_OD_OVER_D * m["d"] + 2 * P.SLEEVE_FIT
    cut = cut.fuse(Part.makeCylinder(pocket / 2.0, above + 2.0,
                                     Vector(d, 0, z_top)))
    # u along e, v along e turned a quarter anticlockwise, z up
    frame = FreeCAD.Matrix(e.x, -e.y, 0, origin.x,
                           e.y, e.x, 0, origin.y,
                           0, 0, 1, 0,
                           0, 0, 0, 1)
    out = []
    for s in (block, cut):
        s = s.copy()
        s.transformShape(frame)
        out.append(s)
    return tuple(out)
