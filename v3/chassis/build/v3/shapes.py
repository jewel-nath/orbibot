"""Solid helpers more than one part family uses."""
import math

import FreeCAD
import Part
from FreeCAD import Vector, Rotation, Placement

import decisions as D
import params as P

# The robot's two sides, each as its tag and the sign of its Y.
SIDES = (("L", 1), ("R", -1))


def rounded_box(x0, x1, y0, y1, z0, z1, r, r_rear=None):
    """Box with its four vertical edges filleted: the two at x1 to r and the
    two at x0 to r_rear, which is r unless it is given. One fillet per
    radius, so a box with one radius is one fillet; a radius of 0 leaves
    its edges square."""
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))
    ends = ((x1, r), (x0, r if r_rear is None else r_rear))
    for radius in sorted(set(size for _x, size in ends if size > 1e-9)):
        at = [x for x, size in ends if size == radius]
        vertical = []
        for e in b.Edges:
            p, q = e.Vertexes[0].Point, e.Vertexes[1].Point
            if (abs(p.x - q.x) < 1e-6 and abs(p.y - q.y) < 1e-6
                    and any(abs(p.x - x) < 1e-6 for x in at)):
                vertical.append(e)
        b = b.makeFillet(radius, vertical)
    return b


def outline(inset, z0, z1):
    """The base's plan shape, `inset` mm inside its outer face (negative:
    outside it), as a solid from z0 to z1: params.corners()' arcs on a box."""
    (_xf, _yf, r_front), (_xr, _yr, r_rear) = P.corners(inset)[:2]
    return rounded_box(P.BASE_XR + inset, P.BASE_XF - inset,
                       -(P.BASE_Y - inset), P.BASE_Y - inset, z0, z1,
                       r_front, r_rear)


def tube(r, h, base):
    """Cylinder with its axis along +Y, starting at base."""
    return Part.makeCylinder(r, h, Vector(*base), Vector(0, 1, 0))


def half_section(profile, x, y, z, sgn):
    """The face in the plane X = x of a body turned about the line along Y
    through (x, z): `profile` is its outline as (distance from y toward
    `sgn` along Y, radius)."""
    pts = [Vector(x, y + sgn * a, z + r) for a, r in profile]
    return Part.Face(Part.makePolygon(pts + pts[:1]))


def revolved(face, x, z):
    """A half section turned a full circle about the line along Y through
    (x, z)."""
    return face.revolve(Vector(x, 0, z), Vector(0, 1, 0), 360)


def fall_cut(fit, r=P.FALL_R):
    """What lies past params.fall_plane() for a rolling radius `r` at every
    slot setting, each plane moved `fit` toward the axle: what is cut by it
    stands that far or more on the axle's side."""
    out = None
    for _name, dz in P.SLOT_SETTINGS:
        (ex, ez), (nx, nz) = P.fall_line(P.AXLE_Z + dz, r)
        ux, uz = nz, -nx
        ox, oz = ex + nx * fit, ez + nz * fit
        pts = [(ox - 400 * ux, oz - 400 * uz), (ox + 400 * ux, oz + 400 * uz)]
        pts += [(px - 400 * nx, pz - 400 * nz) for px, pz in pts[::-1]]
        half = Part.Face(Part.makePolygon(
            [Vector(px, -400.0, pz) for px, pz in pts + pts[:1]])).extrude(
            Vector(0, 800, 0))
        out = half if out is None else out.fuse(half)
    return out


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
