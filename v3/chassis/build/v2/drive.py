"""The drive: two hub motors, their dropout plates, the spine and the tie
brackets that hold the dropouts down.

The spine, the dropouts and the brackets are drawn as they are cut and
drilled: the dropouts' tabs stand up through notches in the spine's ends, and
every bolt that joins the four has its hole. Their flat patterns are written
by build-layout-v2.py from the lists below.
"""
import math

import Part
from FreeCAD import Vector

import params as P
from .shapes import tube

# The spine's length across Y: dropout face to dropout face.
SPAN = 2 * (P.TRACK / 2.0 - P.BRK_OFF)


def plate_y0(sgn):
    """The low-Y face of the dropout plate on the `sgn` side."""
    y_face = sgn * (P.TRACK / 2.0 - P.BRK_OFF)
    return y_face - P.BRK_T if sgn > 0 else y_face


def tab_x():
    """Where each tab stands along X, spread over the plate's width."""
    return [(i - (P.TAB_N - 1) / 2.0) * (P.BRK_W / 2.0)
            for i in range(P.TAB_N)]


def dropout_holes():
    """(x, z, diameter) of the dropout's bolt holes: the two its tie bracket
    bolts through, clear of the slot."""
    d = P.ISO_METRIC[P.TIE_BOLT_M]["clear"]
    return [(x, P.TIE_BOLT_Z, d) for x in (-P.TIE_BOLT_X, P.TIE_BOLT_X)]


def spine_holes():
    """(x, y, diameter) of the spine's holes: the four deck bolts, which run
    on through the tie brackets, the four mast bolts, and each ear's row of
    bolts up into deck 1."""
    out = []
    for bx, by, size in ((P.SPINE_BOLT_X, P.SPINE_BOLT_Y, P.SPINE_BOLT_M),
                         (P.MAST_BOLT, P.MAST_BOLT, P.MAST_BOLT_M)):
        for sx in (1, -1):
            for sy in (1, -1):
                out.append((sx * bx, sy * by, P.ISO_METRIC[size]["clear"]))
    clear = P.ISO_METRIC[P.SPINE_EAR_BOLT_M]["clear"]
    out += [(x, y, clear) for x, y in ear_bolts()]
    return out


def ear_bolts():
    """(x, y) of the bolts through each of the spine's ears and deck 1: a
    row across the ear, in from its end."""
    return [(sx * (P.SPINE_EAR_X - P.SPINE_EAR_BOLT_IN), sy * y)
            for sx in (1, -1) for sy in (1, -1) for y in P.SPINE_EAR_BOLT_Y]


def _fillet(cx, cy, qx, qy, r, z0, t):
    """The material that rounds a re-entrant corner with radius r: the
    square from the arc's centre (cx, cy) toward (qx, qy), less the disc."""
    xs, ys = sorted((cx, cx + qx * r)), sorted((cy, cy + qy * r))
    return Part.makeBox(r, r, t, Vector(xs[0], ys[0], z0)).cut(
        Part.makeCylinder(r, t + 2, Vector(cx, cy, z0 - 1)))


def dropout(y0):
    """A dropout plate from below the axle up to the spine: its slot, its
    tabs and its tie bracket's bolt holes.

    The slot's width is the axle's ACROSS-FLATS, not the thread diameter. It
    carried 18 mm against a 12 mm flat until 2026-09-10 - a slot the axle
    would have spun in, reacting no torque whatever.
    """
    plate = Part.makeBox(P.BRK_W, P.BRK_T, P.SPINE_Z0 - P.BRK_Z0,
                         Vector(-P.BRK_W / 2, y0, P.BRK_Z0))
    # tabs on top, up through the spine's notches, so the plates locate each
    # other instead of leaving it to the bolts
    for x in tab_x():
        plate = plate.fuse(Part.makeBox(P.TAB_W, P.BRK_T, P.SPINE_T,
                                        Vector(x - P.TAB_W / 2, y0,
                                               P.SPINE_Z0)))
    w = P.AXLE_FLAT + 2 * P.SLOT_FIT
    slot = Part.makeBox(w, P.BRK_T + 2, P.SLOT_ADJUST + P.AXLE_THREAD_D,
                        Vector(-w / 2, y0 - 1,
                               P.AXLE_Z
                               - (P.SLOT_ADJUST + P.AXLE_THREAD_D) / 2))
    for dz in (-P.SLOT_ADJUST / 2, P.SLOT_ADJUST / 2):
        slot = slot.fuse(Part.makeCylinder(w / 2, P.BRK_T + 2,
                                           Vector(0, y0 - 1, P.AXLE_Z + dz),
                                           Vector(0, 1, 0)))
    plate = plate.cut(slot)
    for x, z, d in dropout_holes():
        plate = plate.cut(Part.makeCylinder(d / 2, P.BRK_T + 2,
                                            Vector(x, y0 - 1, z),
                                            Vector(0, 1, 0)))
    return plate.removeSplitter()


def spine():
    """The plate across the dropout tops, notched at each end for their
    tabs and drilled for the deck and mast bolts, with an ear at each corner
    that doubles deck 1 between the wheel wells (plan step 3.2)."""
    z0, th, x0 = P.SPINE_Z0, P.SPINE_T, P.SPINE_W / 2
    assert P.SPINE_EAR_Y1 > SPAN / 2 > P.SPINE_EAR_Y0
    s = Part.makeBox(P.SPINE_W, SPAN, th, Vector(-x0, -SPAN / 2, z0))
    for sx in (1, -1):
        for sy in (1, -1):
            xs = sorted((sx * x0, sx * P.SPINE_EAR_X))
            ys = sorted((sy * P.SPINE_EAR_Y0, sy * P.SPINE_EAR_Y1))
            s = s.fuse(Part.makeBox(xs[1] - xs[0], ys[1] - ys[0], th,
                                    Vector(xs[0], ys[0], z0)))
            r = P.SPINE_EAR_ROOT_R
            s = s.fuse(_fillet(sx * (x0 + r), sy * (P.SPINE_EAR_Y0 - r),
                               -sx, sy, r, z0, th))
            r = P.SPINE_EAR_STEP_R
            s = s.fuse(_fillet(sx * (x0 - r), sy * (SPAN / 2 + r),
                               sx, -sy, r, z0, th))
    w, t = P.TAB_W + 2 * P.TAB_FIT, P.BRK_T + 2 * P.TAB_FIT
    for sgn in (1, -1):
        y0 = plate_y0(sgn) - P.TAB_FIT
        for x in tab_x():
            s = s.cut(Part.makeBox(w, t, P.SPINE_T + 2,
                                   Vector(x - w / 2, y0, P.SPINE_Z0 - 1)))
    for x, y, d in spine_holes():
        s = s.cut(Part.makeCylinder(d / 2, P.SPINE_T + 2,
                                    Vector(x, y, P.SPINE_Z0 - 1)))
    return s.removeSplitter()


def tie_bracket(sgn):
    """One stock 6061 angle under the spine, holding a dropout down.

    The dropout tabs pass up through the spine, and a slip fit carries shear
    and no uplift: a side push at the head would lift one dropout off. The
    angle's vertical leg bolts to the plate; the deck bolts on that side run
    on through its horizontal leg to their nuts, so it needs no new hole in
    the spine.
    """
    y_in = sgn * (P.TRACK / 2.0 - P.BRK_OFF - P.BRK_T)
    y_v = min(y_in, y_in - sgn * P.TIE_T)
    leg_v = Part.makeBox(P.TIE_LEN, P.TIE_T, P.TIE_LEG,
                         Vector(-P.TIE_LEN / 2, y_v, P.SPINE_Z0 - P.TIE_LEG))
    leg_h = Part.makeBox(P.TIE_LEN, P.TIE_LEG, P.TIE_T,
                         Vector(-P.TIE_LEN / 2,
                                min(y_in, y_in - sgn * P.TIE_LEG),
                                P.SPINE_Z0 - P.TIE_T))
    ang = leg_v.fuse(leg_h)
    # A U-notch up from the leg's foot, so the motor's shaft and its nut pass
    # it over the slot's whole adjustment, with a millimetre round the nut.
    r = P.AXLE_NUT_S / math.sqrt(3.0) + 1.0
    z_arc = P.AXLE_Z + P.SLOT_ADJUST / 2
    z_foot = P.SPINE_Z0 - P.TIE_LEG
    ang = ang.cut(Part.makeBox(2 * r, P.TIE_T + 2, z_arc - z_foot + 1,
                               Vector(-r, y_v - 1, z_foot - 1)).fuse(
        Part.makeCylinder(r, P.TIE_T + 2, Vector(0, y_v - 1, z_arc),
                          Vector(0, 1, 0))))
    for x, z, d in dropout_holes():
        ang = ang.cut(Part.makeCylinder(d / 2, P.TIE_T + 2,
                                        Vector(x, y_v - 1, z),
                                        Vector(0, 1, 0)))
    for x, y, d in spine_holes()[:4]:
        if y * sgn > 0:
            ang = ang.cut(Part.makeCylinder(
                d / 2, P.TIE_T + 2, Vector(x, y, P.SPINE_Z0 - P.TIE_T - 1)))
    return ang.removeSplitter()


def axle_faces(sgn):
    """Along Y on the `sgn` side: the collar's face, where the flats start,
    and the shaft's end."""
    y_collar = sgn * (P.TRACK / 2.0 - P.TYRE_W / 2.0 - P.CAN_POKE)
    return (y_collar, y_collar - sgn * P.AXLE_SPIGOT_L,
            y_collar - sgn * P.AXLE_LEN)


def axle(sgn):
    """The motor's shaft, from the tyre's inboard face to its end: the plain
    spigot, then the thread, cut to its flats where the dropout takes it."""
    y_in = sgn * (P.TRACK / 2.0 - P.TYRE_W / 2.0)
    _y_collar, y_flats, y_end = axle_faces(sgn)
    spigot = tube(P.AXLE_SPIGOT_D / 2, abs(y_in - y_flats),
                  (0, min(y_in, y_flats), P.AXLE_Z))
    n = abs(y_flats - y_end)
    y0 = min(y_flats, y_end)
    shaft = tube(P.AXLE_THREAD_D / 2, n, (0, y0, P.AXLE_Z)).common(
        Part.makeBox(P.AXLE_FLAT, n, P.AXLE_THREAD_D,
                     Vector(-P.AXLE_FLAT / 2, y0,
                            P.AXLE_Z - P.AXLE_THREAD_D / 2)))
    return spigot.fuse(shaft).removeSplitter()


def parts():
    # the tabs stand in the spine's notches, not past its ends
    assert max(abs(x) for x in tab_x()) + P.TAB_W / 2 <= P.BRK_W / 2
    out = []
    for side, sgn in (("L", 1), ("R", -1)):
        yc = sgn * P.TRACK / 2.0
        y_in = yc - sgn * P.TYRE_W / 2.0         # inboard face of the tyre
        y_out = yc + sgn * P.TYRE_W / 2.0        # outboard face
        ymin = min(y_in, y_out)
        out.append(("Tyre_%s" % side,
                    tube(P.TYRE_D / 2, P.TYRE_W, (0, ymin, P.AXLE_Z)),
                    P.MOTOR_KG))
        # motor can and its collar, poking CAN_POKE inboard of the tyre
        can_y = y_in - P.CAN_POKE if sgn > 0 else y_in
        out.append(("MotorCan_%s" % side,
                    tube(P.CAN_D / 2, P.CAN_POKE, (0, can_y, P.AXLE_Z)), 0.0))
        out.append(("Axle_%s" % side, axle(sgn), 0.0))
        out.append(("Dropout_%s" % side, dropout(plate_y0(sgn)), 0.22))
    # Each wheel hangs BRK_OFF outboard of its plate, so each plate wants to
    # tip its top inboard; the spine is what stops it.
    out.append(("Spine", spine(), 0.13))
    for side, sgn in (("L", 1), ("R", -1)):
        out.append(("TieBracket_%s" % side, tie_bracket(sgn), 0.0))
    return out
