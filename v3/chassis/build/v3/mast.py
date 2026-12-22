"""The column and the mast cover round it.

One FIXED 40 mm square 6061 tube from the base plug on deck 1 up to the head,
and 04B's slim straight cover round it in segments, with the cable channel
down the back. The cover hangs off the COLUMN and starts above the LiDAR band,
so nothing but the bare tube crosses the scan plane. Each segment is a closed
sleeve held by two screws through its channel piece into rivnuts in the
column's rear wall (ADR-0025).
"""
import Part
from FreeCAD import Vector

import decisions as D
import params as P
from .mast_foot import cross_bolts, radial
from .shapes import sq_tube, square_shell

# The tube alone, by its section: both its plugs are parts of their own, and
# the cover is too. In the waist the column must stay BARE to keep the
# LiDAR's arc.
COL_MAT = "6061-T6 aluminium"
assert COL_MAT in P.MATERIALS
COL_KG_PER_M = ((P.COL_SIDE ** 2 - (P.COL_SIDE - 2 * P.COL_WALL) ** 2)
                * P.MATERIALS[COL_MAT]["density"] / 1000.0)


def column_of(head_z):
    """The fixed column reaches the head, so its length - and its mass - are
    set by head height. Returns (top Z, kg, centroid Z), the tube uncut; the
    model weighs the solid it builds to this, holes and window out."""
    z1 = head_z - P.COL_TOP_GAP
    return z1, (z1 - P.COL_Z0) / 1000.0 * COL_KG_PER_M, (P.COL_Z0 + z1) / 2.0


COL_Z1, COLUMN_KG, _ = column_of(P.HEAD_Z)


def cross_holes(shape, z1, spigot=False):
    """The column-top plug's joint: eight radial blind taps in the plug's
    spigot, or the matching clearance holes in the tube wall."""
    sp = P.COL_SIDE - 2 * P.COL_WALL - 2 * P.FORK_PLUG_FIT
    half = sp / 2 if spigot else P.COL_SIDE / 2
    depth = P.FORK_CROSS_DP if spigot else P.COL_WALL
    diameter = P.FORK_TAP_D if spigot else P.FORK_CROSS_D
    for inset in (P.FORK_CROSS_END, P.FORK_PLUG_H - P.FORK_CROSS_END):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shape = shape.cut(Part.makeCylinder(
                diameter / 2, depth,
                Vector(dx * half, dy * half, z1 - inset),
                Vector(-dx, -dy, 0)))
    return shape


def base_holes(shape):
    """The base plug's joint in the tube wall: a clearance hole for each of
    its cross bolts, and the window in the front face the cables leave by."""
    clear = P.ISO_METRIC[P.PLUG_CROSS_M]["clear"]
    for axis, sign, off, z in cross_bolts():
        shape = shape.cut(radial(axis, sign, off, z, clear, P.COL_WALL + 1,
                                 P.COL_SIDE / 2))
    return shape.cut(window())


def window():
    """The cable window through the tube's front face: COL_WIN_W wide, its
    corners rounded to COL_WIN_R, so at half its width it is a round hole."""
    x0 = P.COL_SIDE / 2 - P.COL_WALL - 1
    depth = P.COL_WALL + 2
    w, h, r = P.COL_WIN_W, P.COL_WIN_Z1 - P.COL_WIN_Z0, P.COL_WIN_R
    assert 0 < r <= min(w, h) / 2.0, "the window's corner radius"
    parts = []
    if w > 2 * r:
        parts.append(Part.makeBox(depth, w - 2 * r, h,
                                  Vector(x0, -w / 2 + r, P.COL_WIN_Z0)))
    if h > 2 * r:
        parts.append(Part.makeBox(depth, w, h - 2 * r,
                                  Vector(x0, -w / 2, P.COL_WIN_Z0 + r)))
    for y in (-w / 2 + r, w / 2 - r):
        for z in (P.COL_WIN_Z0 + r, P.COL_WIN_Z1 - r):
            parts.append(Part.makeCylinder(r, depth, Vector(x0, y, z),
                                           Vector(1, 0, 0)))
    out = parts[0]
    for p in parts[1:]:
        out = out.fuse(p)
    return out.removeSplitter()


# The cover's gap round the column, and what stands in it: the rivnuts'
# flanges on the rear face, and inside each segment the pads round its screws
# and the locating pads at its ends. Each clears what it slides past by the
# printed fit, so a segment slides the column's whole length, and its screws
# draw it that fit forward: its pads onto the rivnuts' flanges, and its front
# locating pads onto the column.
RIVNUT = P.RIVNUT[P.MAST_COVER_SCREW_M]
# Beside the channel's cable lane: each screw's washer against the channel's
# +Y leg, whose post it stands on.
SCREW_Y = (P.MAST_CHANNEL_W / 2 - P.MAST_CHANNEL_LEG
           - P.ISO_METRIC[P.MAST_COVER_SCREW_M]["washer_od"] / 2)


def cover_segments():
    """Each segment's (z0, z1), from the bottom."""
    assert abs(P.MAST_COVER_SPANS[-1][1] - COL_Z1) < 1e-9
    return list(P.MAST_COVER_SPANS)


def cover_screw_z(segment=None):
    """The screws' heights, two a segment, or one segment's pair."""
    spans = cover_segments()
    if segment is not None:
        spans = [spans[segment]]
    return [z for z0, z1 in spans
            for z in (z0 + P.MAST_COVER_SCREW_END,
                      z1 - P.MAST_COVER_SCREW_END)]


# The top one's rivnut must stand below the top plug's spigot in the bore.
assert (max(cover_screw_z()) + RIVNUT["hole"] / 2
        < COL_Z1 - P.FORK_PLUG_H), "a cover rivnut in the top plug's spigot"


def rivnut_holes(shape):
    """The rivnuts' holes through the column's rear wall."""
    x0 = -P.COL_SIDE / 2 - 1
    for z in cover_screw_z():
        shape = shape.cut(Part.makeCylinder(
            RIVNUT["hole"] / 2, P.COL_WALL + 2, Vector(x0, SCREW_Y, z),
            Vector(1, 0, 0)))
    return shape


# The D435's bracket bolts into the top plug's spigot through the column's
# front wall, midway between the plug's cross-bolt levels.
assert (COL_Z1 - P.FORK_PLUG_H + P.FORK_CROSS_END < min(P.D435_BOLT_Z)
        and max(P.D435_BOLT_Z) < COL_Z1 - P.FORK_CROSS_END)


def camera_holes(shape):
    """The D435 bracket bolts' clearance holes through the front wall."""
    x0 = P.COL_SIDE / 2 - P.COL_WALL - 1
    for z in P.D435_BOLT_Z:
        shape = shape.cut(Part.makeCylinder(
            P.ISO_METRIC[P.D435_BOLT_M]["clear"] / 2, P.COL_WALL + 2,
            Vector(x0, 0, z), Vector(1, 0, 0)))
    return shape


def camera_taps(shape):
    """The same bolts' blind taps in the top plug's spigot, as deep as its
    cross bolts', which leave the cable way its ligament."""
    x0 = (P.COL_SIDE - 2 * P.COL_WALL) / 2 - P.FORK_PLUG_FIT
    for z in P.D435_BOLT_Z:
        shape = shape.cut(Part.makeCylinder(
            P.ISO_METRIC[P.D435_BOLT_M]["tap"] / 2, P.FORK_CROSS_DP + 1,
            Vector(x0 + 1, 0, z), Vector(-1, 0, 0)))
    return shape


def column_parts():
    tube = camera_holes(rivnut_holes(base_holes(cross_holes(
        sq_tube(P.COL_SIDE, P.COL_WALL, P.COL_Z0, COL_Z1), COL_Z1))))
    return [("Column", tube, COLUMN_KG)]


def channel_piece(z0, z1):
    """One segment's length of cable channel: a plate standing MAST_CHANNEL_D
    proud of the rear face on two legs. It is cut at the cover's own seams,
    because one 751 mm strip is longer than the bed's diagonal."""
    xb, h = -P.MAST_COVER_W / 2, z1 - z0
    c = Part.makeBox(P.MAST_CHANNEL_T, P.MAST_CHANNEL_W, h,
                     Vector(xb - P.MAST_CHANNEL_D, -P.MAST_CHANNEL_W / 2, z0))
    for y in (-P.MAST_CHANNEL_W / 2,
              P.MAST_CHANNEL_W / 2 - P.MAST_CHANNEL_LEG):
        c = c.fuse(Part.makeBox(
            P.MAST_CHANNEL_D - P.MAST_CHANNEL_T, P.MAST_CHANNEL_LEG, h,
            Vector(xb - P.MAST_CHANNEL_D + P.MAST_CHANNEL_T, y, z0)))
    c = c.removeSplitter()
    assert c.isValid() and len(c.Solids) == 1
    return c


def _prism(n, t, profile, s0, s1):
    """A solid from a profile of (distance out from the column's axis along
    the face's outward normal n, z), taken across the face along t from s0
    to s1."""
    pts = [n * r + t * s0 + Vector(0, 0, z) for r, z in profile]
    face = Part.Face(Part.makePolygon(pts + pts[:1]))
    return face.extrude(t * (s1 - s0))


def _into_wall():
    """How far out from the axis a pad reaches: half a millimetre into the
    cover's wall, so the two fuse."""
    return P.MAST_COVER_W / 2 - P.MAST_COVER_T + 0.5


def locating_pads(z0, z1):
    """The pads inside each end of a segment, on its front and side faces,
    each tapered at 45 degrees toward the segment's middle so the top ones
    print without an overhang."""
    tip, wall = P.COL_SIDE / 2 + D.PETG_FIT_MM, _into_wall()
    dz = wall - tip
    w, L = P.MAST_COVER_LOC_W, P.MAST_COVER_LOC_L
    ends = (((wall, z0), (wall, z0 + L + dz), (tip, z0 + L), (tip, z0)),
            ((wall, z1), (wall, z1 - L - dz), (tip, z1 - L), (tip, z1)))
    faces = ((Vector(1, 0, 0), Vector(0, 1, 0)),
             (Vector(0, 1, 0), Vector(1, 0, 0)),
             (Vector(0, -1, 0), Vector(1, 0, 0)))
    out = []
    for n, t in faces:
        for s in (-P.MAST_COVER_LOC_AT, P.MAST_COVER_LOC_AT):
            for profile in ends:
                out.append(_prism(n, t, profile, s - w / 2, s + w / 2))
    return out


def screw_pad(z):
    """The pad inside a segment's rear wall round one screw, which its
    screw draws onto the rivnut's flange; its underside at 45 degrees."""
    tip = P.COL_SIDE / 2 + RIVNUT["flange_t"] + D.PETG_FIT_MM
    wall, h = _into_wall(), P.MAST_COVER_PAD / 2
    profile = ((wall, z - h - (wall - tip)), (wall, z + h), (tip, z + h),
               (tip, z - h))
    return _prism(Vector(-1, 0, 0), Vector(0, 1, 0), profile,
                  SCREW_Y - h, SCREW_Y + h)


def screw_hole(x0, x1, z):
    """A screw's clearance hole along X, from x0 to x1."""
    return Part.makeCylinder(
        P.ISO_METRIC[P.MAST_COVER_SCREW_M]["clear"] / 2, x1 - x0,
        Vector(x0, SCREW_Y, z), Vector(1, 0, 0))


def cover_segment(i):
    """One segment: the sleeve, its locating pads, and a pad and a hole for
    each of its screws."""
    assert D.MAST_COVER_CLOSED
    z0, z1 = cover_segments()[i]
    shell = square_shell(P.MAST_COVER_W, P.MAST_COVER_T, P.MAST_COVER_R,
                         z0, z1)
    for z in cover_screw_z(i):
        shell = shell.fuse(screw_pad(z))
    for pad in locating_pads(z0, z1):
        shell = shell.fuse(pad)
    x_out = -P.MAST_COVER_W / 2
    for z in cover_screw_z(i):
        shell = shell.cut(screw_hole(x_out - 1, -P.COL_SIDE / 2, z))
    if i == P.MAST_COVER_N - 1:
        shell = shell.cut(camera_pockets())
    shell = shell.removeSplitter()
    assert shell.isValid() and len(shell.Solids) == 1
    return shell


def camera_pockets():
    """The top segment's pockets for the D435 bracket's sleeves, the
    printed fit round each, through its front wall."""
    od = (P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.D435_BOLT_M]["d"]
          + 2 * P.SLEEVE_FIT)
    x0 = P.MAST_COVER_W / 2 - P.MAST_COVER_T - 1
    out = None
    for z in P.D435_BOLT_Z:
        one = Part.makeCylinder(od / 2, P.MAST_COVER_T + 2,
                                Vector(x0, 0, z), Vector(1, 0, 0))
        out = one if out is None else out.fuse(one)
    return out


def channel_posts(i):
    """A segment's channel piece: the channel, and at each screw a post from
    its plate to the cover, run into its +Y leg, with the screw's hole."""
    assert D.MAST_CHANNEL_ON_COVER_SCREWS
    z0, z1 = cover_segments()[i]
    c = channel_piece(z0, z1)
    x_face = -P.MAST_COVER_W / 2
    x_plate = x_face - P.MAST_CHANNEL_D + P.MAST_CHANNEL_T
    r = P.ISO_METRIC[P.MAST_COVER_SCREW_M]["washer_od"] / 2
    y_leg = P.MAST_CHANNEL_W / 2 - P.MAST_CHANNEL_LEG
    for z in cover_screw_z(i):
        post = Part.makeCylinder(r, x_face - x_plate + 0.5,
                                 Vector(x_plate - 0.5, SCREW_Y, z),
                                 Vector(1, 0, 0))
        post = post.fuse(Part.makeBox(
            x_face - x_plate + 0.5, y_leg + 0.5 - SCREW_Y, 2 * r,
            Vector(x_plate - 0.5, SCREW_Y, z - r)))
        c = c.fuse(post)
    for z in cover_screw_z(i):
        c = c.cut(screw_hole(x_face - P.MAST_CHANNEL_D - 1, x_face + 1, z))
    c = c.removeSplitter()
    assert c.isValid() and len(c.Solids) == 1
    return c


def cover_parts():
    """The cover's segments, each with its piece of channel."""
    out = []
    for i in range(P.MAST_COVER_N):
        out.append(("MastCover_%d" % (i + 1), cover_segment(i), 0.0))
        out.append(("MastChannel_%d" % (i + 1), channel_posts(i), 0.0))
    return out
