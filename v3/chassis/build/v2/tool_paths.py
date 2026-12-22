"""The tools that make each joint, as solids, for step 3.10's check: every
fastener goes in along its axis and is turned by a tool whose path meets
nothing on by the step its joint is made at.

None of the tools is chosen. Each is a typical one, sized from what it
turns, and the figures below are ASSUMED. At each end of a fastener they are
tried in this order, and the first that meets nothing is the one reported:

- at a hex socket: a DRIVER on the fastener's axis, a hex bit on a shaft
  with a handle past it; an L-KEY, ISO 2936's, its short leg in the socket
  and its long leg swung through the 60 degrees that brings the next flat
  round, then the other way about; a LONG DRIVER; then a BALL-END driver
  tilted off the axis, up to BALL_TILT, short then long.
- at a nut: a SOCKET on an extension, on its axis, then an OPEN SPANNER in
  the nut's plane, swung through the 30 degrees a 15 degree head turned over
  each stroke needs.
- a captive nut is carried along its slot and lifted away on a rod.

Which parts are on at a step is the build's to say; this draws the tools.
"""
import math

import FreeCAD
import Part
from FreeCAD import Vector

import params as P
from . import fixings as F

# What a tool may share with a part and still only touch it, mm3.
TOUCH = 0.05

DRIVERS = (100.0, 200.0)    # a hex driver's shaft, and a long one's
HANDLE = (30.0, 100.0)      # a driver's handle, across and long
BALL_TILT = 25              # the most a ball end turns a socket off its axis
TILT_STEP = 5
AZIMUTH_STEP = 30
# ISO 2936's long and short legs, by key; the 1/4-20's 3/16 inch key takes
# the 5 mm key's, and the LiDAR's T8 an L-key of the 1.5's size.
KEY_LEGS = {1.5: (45.0, 14.0), 2.0: (50.0, 16.0), 2.5: (56.0, 18.0),
            3.0: (63.0, 20.0), 4.0: (70.0, 25.0), 4.76: (80.0, 28.0),
            5.0: (80.0, 28.0)}
KEY_SWING = 60.0
SOCKET_LONG = 30.0          # a socket, from its mouth to its drive
EXTENSION = (12.0, 100.0)   # a 1/4 inch drive extension, across and long
# An open spanner, over the flats it takes: its head across, its thickness
# and its shank's width; and its length, 10 flats and 40 mm.
SPANNER_HEAD, SPANNER_T, SPANNER_W = 2.4, 0.45, 1.0
SPANNER_L = (10.0, 40.0)
SPANNER_SWING = 30.0
SPANNER_STEP = 15
NUT_SLIDE = 30.0            # how far a captive nut is carried along its slot
ROD = (8.0, 300.0)          # what carries it, across, and how far up it lifts


def _placed(shape, at, n):
    """A solid drawn on +Z from the origin, moved to `at` with +Z along n."""
    out = shape.copy()
    out.transformShape(
        FreeCAD.Placement(at, FreeCAD.Rotation(Vector(0, 0, 1), n)).toMatrix())
    return out


def _frame(n):
    """Two unit vectors square to n and to each other."""
    a = Vector(1, 0, 0) if abs(n.x) < 0.9 else Vector(0, 1, 0)
    u = n.cross(a)
    u.normalize()
    v = n.cross(u)
    v.normalize()
    return u, v


def _axis(j, i):
    x, y, z, nx, ny, nz = j.at[i]
    return Vector(x, y, z), Vector(nx, ny, nz)


def _washer(j):
    m = P.thread(j.size)
    return (j.washer or (m["washer_od"], m["washer_t"])) if j.washers \
        else (0.0, 0.0)


def key(j):
    """The hex key that turns the joint's head."""
    table = F.HEADS[j.head] if j.head in F.HEADS else None
    return (table[j.size] if table else P.thread(j.size))["key"]


def head_top(j, i):
    """Where the key enters fastener i's head, and the joint's axis: a
    countersunk head's top is under the face, any other on its washer."""
    at, n = _axis(j, i)
    if j.head == "countersunk":
        return at + n * F.sink(j.size), n
    return at - n * (_washer(j)[1] + F.head_dims(j.size, j.head)[1]), n


def head_d(j):
    return (P.COUNTERSUNK[j.size]["head_d"] if j.head == "countersunk"
            else F.head_dims(j.size, j.head)[0])


def insertion(j, i, length):
    """The room fastener i takes going in: its head's diameter, from where
    the head seats, out along its axis for its length."""
    top, n = head_top(j, i)
    return Part.makeCylinder(head_d(j) / 2, length, top, -n)


def _shaft(k):
    """A hex bit's shaft: the key across its corners, and a millimetre."""
    return k / math.cos(math.radians(30)) + 1.0


def _driver(top, d, shaft, k):
    tool = Part.makeCylinder(_shaft(k) / 2, shaft, top, d)
    return tool.fuse(Part.makeCylinder(HANDLE[0] / 2, HANDLE[1],
                                       top + d * shaft, d))


def _l_key(top, out, k, azimuth, long_in=False):
    """An L-key, one leg in the socket along the axis and the other swung
    through KEY_SWING from `azimuth` at its end."""
    legs = KEY_LEGS[k]
    leg, arm_r = legs if long_in else legs[::-1]
    s = _shaft(k)
    tool = Part.makeCylinder(s / 2, leg)
    arm = Part.makeCylinder(arm_r, s, Vector(0, 0, leg - s / 2),
                            Vector(0, 0, 1), KEY_SWING)
    arm.rotate(Vector(0, 0, 0), Vector(0, 0, 1), azimuth)
    return _placed(tool.fuse(arm), top, out)


def head_tools(j, i):
    """(what, solid) for each tool that could turn fastener i's head, in
    the order they are tried."""
    top, n = head_top(j, i)
    out, k = -n, key(j)
    yield "a driver on its axis", _driver(top, out, DRIVERS[0], k)
    for long_in, what in ((False, "an L-key"),
                          (True, "an L-key, its long leg in")):
        for az in range(0, 360, AZIMUTH_STEP):
            yield what, _l_key(top, out, k, az, long_in)
    yield "a long driver on its axis", _driver(top, out, DRIVERS[1], k)
    u, v = _frame(out)
    for tilt in range(TILT_STEP, BALL_TILT + 1, TILT_STEP):
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        for az in range(0, 360, AZIMUTH_STEP):
            a = math.radians(az)
            d = out * c + (u * math.cos(a) + v * math.sin(a)) * s
            for shaft, what in zip(DRIVERS, ("a ball-end driver",
                                             "a long ball-end driver")):
                yield "%s %d deg off its axis" % (what, tilt), \
                    _driver(top, d, shaft, k)


def nut_face(j, i):
    """Fastener i's nut: its bearing face, the axis out of the joint there,
    and its flats."""
    at, n = _axis(j, i)
    if j.kind == "axle":
        return at + n * P.AXLE_WASHER_T, n, P.AXLE_NUT_S
    return (at + n * (j.grip + _washer(j)[1]), n,
            P.thread(j.size)["nut_s"])


def _socket(face, n, s, bore):
    """A socket over the nut, bored for the thread past it, on an extension
    with a handle."""
    od = F.SOCKET_OVER_NUT * s
    tool = Part.makeCylinder(od / 2, SOCKET_LONG, face, n).cut(
        Part.makeCylinder(bore / 2, SOCKET_LONG, face, n))
    p = face + n * SOCKET_LONG
    tool = tool.fuse(Part.makeCylinder(EXTENSION[0] / 2, EXTENSION[1], p, n))
    return tool.fuse(Part.makeCylinder(HANDLE[0] / 2, HANDLE[1],
                                       p + n * EXTENSION[1], n))


def _spanner(face, n, s, azimuth):
    """An open spanner on the nut, in its plane, open round the nut, swung
    through SPANNER_SWING from `azimuth`."""
    t, w = SPANNER_T * s, SPANNER_W * s
    length = SPANNER_L[0] * s + SPANNER_L[1]
    tool = Part.makeCylinder(SPANNER_HEAD * s / 2, t)
    tool = tool.fuse(Part.makeCylinder(length, t, Vector(0, 0, 0),
                                       Vector(0, 0, 1), SPANNER_SWING))
    for a in (0.0, SPANNER_SWING):
        bar = Part.makeBox(length, w, t, Vector(0, -w / 2, 0))
        bar.rotate(Vector(0, 0, 0), Vector(0, 0, 1), a)
        tool = tool.fuse(bar)
    tool = tool.cut(Part.makeCylinder(s / math.sqrt(3.0) + 0.1, t + 2,
                                      Vector(0, 0, -1)))
    tool.rotate(Vector(0, 0, 0), Vector(0, 0, 1), azimuth)
    return _placed(tool, face, n)


def nut_tools(j, i):
    """(what, solid) for each tool that could turn fastener i's nut."""
    face, n, s = nut_face(j, i)
    bore = (P.AXLE_THREAD_D if j.kind == "axle" else P.thread(j.size)["d"]) + 1
    yield "a socket on its axis", _socket(face, n, s, bore)
    for az in range(0, 360, SPANNER_STEP):
        yield "an open spanner", _spanner(face, n, s, az)


def nut_path(j, i):
    """The room a captive nut and its washer take, carried in along their
    slot from NUT_SLIDE out, and the rod that lifts away from there. The
    slot runs out along the hex's corner at its turn plus 30 degrees, as
    shapes.nut_block() cuts it."""
    at, n = _axis(j, i)
    assert abs(n.z + 1.0) < 1e-9, "a captive nut's bolt comes down"
    m = P.thread(j.size)
    od, t = _washer(j)
    a = math.radians(j.turns[i] + 30.0)
    e = Vector(math.cos(a), math.sin(a), 0)
    z_face = at.z - j.grip
    z_nut = z_face - t - m["nut_m"]
    r = m["nut_s"] / math.sqrt(3.0)
    out = None
    for z0, h, across, round_ in ((z_face - t, t, od, True),
                                  (z_nut, m["nut_m"], m["nut_s"], False)):
        for k in (0.0, NUT_SLIDE):
            p = Vector(at.x, at.y, z0) + e * k
            if round_:
                piece = Part.makeCylinder(across / 2, h, p)
            else:
                piece = Part.Face(Part.makePolygon([
                    p + Vector(r * math.cos(a + math.radians(60 * q)),
                               r * math.sin(a + math.radians(60 * q)), 0)
                    for q in range(7)])).extrude(Vector(0, 0, h))
            out = piece if out is None else out.fuse(piece)
        box = Part.makeBox(NUT_SLIDE, across, h,
                           Vector(0, -across / 2, 0))
        box.rotate(Vector(0, 0, 0), Vector(0, 0, 1), math.degrees(a))
        box.translate(Vector(at.x, at.y, z0))
        out = out.fuse(box)
    p = Vector(at.x, at.y, z_face) + e * NUT_SLIDE
    return out.fuse(Part.makeCylinder(ROD[0] / 2, ROD[1], p))


def meets(tool, obstacles):
    """The first of (name, shape) the tool shares more than a touch with, or
    None."""
    box = tool.BoundBox
    for name, shape in obstacles:
        if box.intersect(shape.BoundBox) and \
                tool.common(shape).Volume > TOUCH:
            return name
    return None


def first_clear(tools, obstacles):
    """(what, ()) for the first tool that meets nothing, or (None, every
    part the tools met)."""
    blocked = set()
    for what, tool in tools:
        hit = meets(tool, obstacles)
        if hit is None:
            return what, ()
        blocked.add(hit)
    return None, tuple(sorted(blocked))
