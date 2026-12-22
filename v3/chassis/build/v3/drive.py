"""The drive: two hub motors, their dropout plates, the T-spine they hang
from and the tie brackets that hold them down to it (ADR-0031). The wheels,
the dropouts, the tie brackets and the spine's cross-bar are placed from the
drive axle's station, params.AXLE_X; the spine's pad, under the base plug,
and the mast bolts through it from the mast's axis at X 0.

Each motor is drawn as what turns: its tyre and its two ends, the inboard
end to the vendor's STEP and the outboard end cover to its drawing and STEP.
The inboard end keeps the part name MotorCan_, which the build's checks, the
palette and the frozen v2 know; params.CAN_POKE, its length past the tyre,
keeps the old "can" name too, which the frozen v2 and a study also read.

The spine, the dropouts and the brackets are drawn as they are cut and
drilled: the dropouts' tabs stand up through notches in the cross-bar's
ends, and every bolt that joins the four has its hole. Their flat patterns
are written by build-layout-v3.py from the lists below.
"""
import functools
import math

import Part
from FreeCAD import Vector

import params as P
from .shapes import SIDES, half_section, revolved, tube

# The cross-bar's length across Y: dropout face to dropout face.
SPAN = 2 * (P.TRACK / 2.0 - P.BRK_OFF)


def plate_y0(sgn):
    """The low-Y face of the dropout plate on the `sgn` side."""
    y_face = sgn * (P.TRACK / 2.0 - P.BRK_OFF)
    return y_face - P.BRK_T if sgn > 0 else y_face


def tab_x():
    """Where each tab stands along X, spread over the plate's width."""
    return [P.AXLE_X + (i - (P.TAB_N - 1) / 2.0) * (P.BRK_W / 2.0)
            for i in range(P.TAB_N)]


def dropout_holes():
    """(x, z, diameter) of the dropout's bolt holes: the two its tie bracket
    bolts through, clear of the slot."""
    d = P.ISO_METRIC[P.TIE_BOLT_M]["clear"]
    return [(P.AXLE_X + x, P.TIE_BOLT_Z, d)
            for x in (-P.TIE_BOLT_X, P.TIE_BOLT_X)]


def spine_holes():
    """(x, y, diameter) of the spine's holes: the four deck bolts through
    the cross-bar, which run on through the tie brackets, the four mast
    bolts through the pad, the stem's bolts, and a clearance hole under each
    tap in deck 1 that stands over the plate."""
    clear = P.ISO_METRIC[P.SPINE_BOLT_M]["clear"]
    out = [(x, y, clear) for x, y in deck_bolts()]
    clear = P.ISO_METRIC[P.MAST_BOLT_M]["clear"]
    out += [(sx * P.MAST_BOLT, sy * P.MAST_BOLT, clear)
            for sx in (1, -1) for sy in (1, -1)]
    clear = P.ISO_METRIC[P.SPINE_STEM_BOLT_M]["clear"]
    out += [(x, y, clear) for x, y in stem_bolts()]
    out += [(x, y, P.ISO_METRIC[bolt]["clear"])
            for x, y, bolt in tap_clearances()]
    return out


def clip_taps():
    """(x, y, tap drill) of the holes tapped up into the spine's underside
    for the motors' leads' clips, along each lead's lane (params.LEAD_CLIP_X)."""
    tap = P.ISO_METRIC[P.LEAD_CLIP_M]["tap"]
    return [(x, sy * P.LEAD_LANE_Y, tap) for x in P.LEAD_CLIP_X
            for sy in (1, -1)]


def deck_bolts():
    """(x, y) of the four bolts down through deck 1 and the cross-bar to the
    tie brackets under it, one near each corner of the bar."""
    return [(P.AXLE_X + sx * P.SPINE_BOLT_X, sy * P.SPINE_BOLT_Y)
            for sx in (1, -1) for sy in (1, -1)]


def stem_bolts():
    """(x, y) of the stem's bolts up through deck 1: a pair across the stem
    at each of SPINE_STEM_BOLT_X."""
    y = P.SPINE_STEM_W / 2 - P.SPINE_STEM_BOLT_IN
    return [(x, sy * y) for x in P.SPINE_STEM_BOLT_X for sy in (1, -1)]


@functools.lru_cache(maxsize=None)
def tap_clearances():
    """(x, y, bolt) of each tap through deck 1 that stands over the spine,
    as the pack's posts do. The spine is cut clear under each, so a thread
    tapped through deck 1 runs out free and no screw's tip bears on the
    plate."""
    from .decks import taps     # deck 1's taps follow the payload
    plan = _outline()
    z = P.SPINE_Z0 + P.SPINE_T / 2.0
    return tuple((x, y, bolt) for _what, x, y, _d, bolt in taps()
                 if plan.isInside(Vector(x, y, z), 1e-6, True))


def _fillet(cx, cy, qx, qy, r, z0, t):
    """The material that rounds a re-entrant corner with radius r: the
    square from the arc's centre (cx, cy) toward (qx, qy), less the disc."""
    xs, ys = sorted((cx, cx + qx * r)), sorted((cy, cy + qy * r))
    return Part.makeBox(r, r, t, Vector(xs[0], ys[0], z0)).cut(
        Part.makeCylinder(r, t + 2, Vector(cx, cy, z0 - 1)))


def dropout(y0):
    """A dropout plate from below the axle up to the spine: its slot, its
    tabs and its tie bracket's bolt holes.

    The slot's width is the axle's ACROSS-FLATS, not the thread diameter: a
    slot as wide as the thread would let the axle spin in it, reacting no
    torque. Its ends are half circles of that width, so its corners
    concentrate no stress and the axle seats at either end of its travel;
    the thread's round stands past the flats, so each end's centre is set
    where the flats' corners just meet it, the axle SLOT_ADJUST / 2 from
    the middle (params.SLOT_END_C).
    """
    plate = Part.makeBox(P.BRK_W, P.BRK_T, P.SPINE_Z0 - P.BRK_Z0,
                         Vector(P.AXLE_X - P.BRK_W / 2, y0, P.BRK_Z0))
    # tabs on top, up through the spine's notches, so the plates locate each
    # other instead of leaving it to the bolts
    for x in tab_x():
        plate = plate.fuse(Part.makeBox(P.TAB_W, P.BRK_T, P.SPINE_T,
                                        Vector(x - P.TAB_W / 2, y0,
                                               P.SPINE_Z0)))
    # drawn as its outline, so each end is one arc in the flat pattern
    r, c = (P.AXLE_FLAT + 2 * P.SLOT_FIT) / 2.0, P.SLOT_END_C

    def at(dx, dz):
        return Vector(P.AXLE_X + dx, y0 - 1, P.AXLE_Z + dz)
    slot = Part.Face(Part.Wire([
        Part.LineSegment(at(r, -c), at(r, c)).toShape(),
        Part.Arc(at(r, c), at(0, c + r), at(-r, c)).toShape(),
        Part.LineSegment(at(-r, c), at(-r, -c)).toShape(),
        Part.Arc(at(-r, -c), at(0, -c - r), at(r, -c)).toShape()]))
    plate = plate.cut(slot.extrude(Vector(0, P.BRK_T + 2, 0)))
    for x, z, d in dropout_holes():
        plate = plate.cut(Part.makeCylinder(d / 2, P.BRK_T + 2,
                                            Vector(x, y0 - 1, z),
                                            Vector(0, 1, 0)))
    return plate.removeSplitter()


@functools.lru_cache(maxsize=None)
def _outline():
    """The T-spine's plan, uncut: the cross-bar, SPINE_W along X round the
    drive axle and SPAN across; the stem and the pad, SPINE_STEM_W across,
    from the bar forward to the pad's front edge under the base plug; and a
    radius at each corner where the stem meets the bar."""
    z0, th = P.SPINE_Z0, P.SPINE_T
    x_rear = P.AXLE_X - P.SPINE_W / 2
    x_bar = P.AXLE_X + P.SPINE_W / 2         # the bar's front edge
    half, r = P.SPINE_STEM_W / 2, P.SPINE_ROOT_R
    assert SPAN / 2 >= half + r, "the bar is too short for the stem's root"
    assert x_bar <= -P.SPINE_PAD_X1, "the stem has no length"
    s = Part.makeBox(P.SPINE_W, SPAN, th, Vector(x_rear, -SPAN / 2, z0))
    s = s.fuse(Part.makeBox(P.SPINE_PAD_X1 - x_rear, 2 * half, th,
                            Vector(x_rear, -half, z0)))
    for sy in (1, -1):
        s = s.fuse(_fillet(x_bar + r, sy * (half + r), -1, -sy, r, z0, th))
    return s.removeSplitter()


def spine():
    """The T-spine, one 6 mm 6061 plate under deck 1 (ADR-0031): the pad
    under the base plug, drilled for the mast bolts; the stem, bolted up
    into deck 1; and the cross-bar round the drive axle, notched at each end
    for the dropouts' tabs and drilled for its deck bolts, which run on
    through the tie brackets. It is cut clear under every tap in deck 1
    above it, and tapped from below for the motors' leads' clips."""
    s = _outline()
    w, t = P.TAB_W + 2 * P.TAB_FIT, P.BRK_T + 2 * P.TAB_FIT
    for sgn in (1, -1):
        y0 = plate_y0(sgn) - P.TAB_FIT
        for x in tab_x():
            s = s.cut(Part.makeBox(w, t, P.SPINE_T + 2,
                                   Vector(x - w / 2, y0, P.SPINE_Z0 - 1)))
    for x, y, d in spine_holes() + clip_taps():
        s = s.cut(Part.makeCylinder(d / 2, P.SPINE_T + 2,
                                    Vector(x, y, P.SPINE_Z0 - 1)))
    s = s.removeSplitter()
    assert s.isValid() and len(s.Solids) == 1
    return s


def tie_bracket(sgn):
    """One stock 6061 angle under the cross-bar, holding a dropout down.

    The dropout tabs pass up through the bar, and a slip fit carries shear
    and no uplift: a side push at the head would lift one dropout off. The
    angle's vertical leg bolts to the plate; the deck bolts on that side run
    on through its horizontal leg to their nuts, so it needs no new hole in
    the spine.
    """
    y_in = sgn * (P.TRACK / 2.0 - P.BRK_OFF - P.BRK_T)
    y_v = min(y_in, y_in - sgn * P.TIE_T)
    x0 = P.AXLE_X - P.TIE_LEN / 2
    leg_v = Part.makeBox(P.TIE_LEN, P.TIE_T, P.TIE_LEG,
                         Vector(x0, y_v, P.SPINE_Z0 - P.TIE_LEG))
    leg_h = Part.makeBox(P.TIE_LEN, P.TIE_LEG, P.TIE_T,
                         Vector(x0, min(y_in, y_in - sgn * P.TIE_LEG),
                                P.SPINE_Z0 - P.TIE_T))
    ang = leg_v.fuse(leg_h)
    # A U-notch up from the leg's foot, so the motor's shaft and its nut pass
    # it over the slot's whole adjustment, with a millimetre round the nut.
    r = P.AXLE_NUT_S / math.sqrt(3.0) + P.TIE_NOTCH_ROOM
    z_arc = P.AXLE_Z + P.SLOT_ADJUST / 2
    z_foot = P.SPINE_Z0 - P.TIE_LEG
    ang = ang.cut(Part.makeBox(2 * r, P.TIE_T + 2, z_arc - z_foot + 1,
                               Vector(P.AXLE_X - r, y_v - 1,
                                      z_foot - 1)).fuse(
        Part.makeCylinder(r, P.TIE_T + 2, Vector(P.AXLE_X, y_v - 1, z_arc),
                          Vector(0, 1, 0))))
    # Each tie bolt's head sits in a spot-face, the leg TIE_SEAT_T thick under
    # it, a millimetre wider than its washer.
    y_face = y_in - sgn * P.TIE_T
    spot = P.TIE_T - P.TIE_SEAT_T
    spot_r = P.TIE_SEAT_R
    for x, z, d in dropout_holes():
        ang = ang.cut(Part.makeCylinder(d / 2, P.TIE_T + 2,
                                        Vector(x, y_v - 1, z),
                                        Vector(0, 1, 0)))
        if spot > 0:
            ang = ang.cut(Part.makeCylinder(
                spot_r, spot + 1.0, Vector(x, y_face - sgn * 1.0, z),
                Vector(0, sgn, 0)))
    d = P.ISO_METRIC[P.SPINE_BOLT_M]["clear"]
    for x, y in deck_bolts():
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
                  (P.AXLE_X, min(y_in, y_flats), P.AXLE_Z))
    n = abs(y_flats - y_end)
    y0 = min(y_flats, y_end)
    shaft = tube(P.AXLE_THREAD_D / 2, n, (P.AXLE_X, y0, P.AXLE_Z)).common(
        Part.makeBox(P.AXLE_FLAT, n, P.AXLE_THREAD_D,
                     Vector(P.AXLE_X - P.AXLE_FLAT / 2, y0,
                            P.AXLE_Z - P.AXLE_THREAD_D / 2)))
    return spigot.fuse(shaft).removeSplitter()


def tyre(sgn, d=P.TYRE_D, w=P.TYRE_W, dx=0.0):
    """The tyre on the `sgn` side, `d` across and `w` wide about its
    centreline, its axle `dx` along X from AXLE_X."""
    y0 = sgn * P.TRACK / 2.0 - w / 2.0
    return tube(d / 2.0, w, (P.AXLE_X + dx, y0, P.AXLE_Z))


def cap(sgn, dy=0.0, dx=0.0, axle_z=P.AXLE_Z):
    """The motor's outboard end cover on the `sgn` side, which turns with the
    tyre (params.motor_cap_profile()): from the tyre's outboard face, moved
    `dy` further outboard and `dx` along X, round the axle at axle_z."""
    y_face = sgn * (P.TRACK / 2.0 + P.TYRE_W / 2.0 + dy)
    x = P.AXLE_X + dx
    return revolved(half_section(P.motor_cap_profile(), x, y_face, axle_z,
                                 sgn), x, axle_z)


def inboard_end(sgn, dy=0.0, dx=0.0, axle_z=P.AXLE_Z):
    """The motor's inboard end on the `sgn` side, which turns with the tyre
    (params.motor_inboard_profile()): from the tyre's inboard face, moved
    `dy` further inboard and `dx` along X, round the axle at axle_z."""
    y_face = sgn * (P.TRACK / 2.0 - P.TYRE_W / 2.0 - dy)
    x = P.AXLE_X + dx
    return revolved(half_section(P.motor_inboard_profile(), x, y_face,
                                 axle_z, -sgn), x, axle_z)


def slot_play(dz):
    """How far the axle can stand across its slot either way, set dz from
    the slot's middle: SLOT_FIT while the flats' corners are between the
    slot's straight sides, less once they are in an end's arc, and none at
    full travel, where the arc centres it (dropout())."""
    r = (P.AXLE_FLAT + 2 * P.SLOT_FIT) / 2.0
    corner = math.sqrt((P.AXLE_THREAD_D / 2.0) ** 2 - (P.AXLE_FLAT / 2.0) ** 2)
    # how far the flats' corners stand past the end arc's centre
    past = abs(dz) + corner - P.SLOT_END_C
    if past <= 0.0:
        return P.SLOT_FIT
    across = math.sqrt(max(0.0, r * r - past * past)) - P.AXLE_FLAT / 2.0
    return max(0.0, across)


def parts():
    # the tabs stand in the spine's notches, not past its ends
    assert (max(abs(x - P.AXLE_X) for x in tab_x()) + P.TAB_W / 2
            <= P.BRK_W / 2)
    out = []
    for side, sgn in SIDES:
        out.append(("Tyre_%s" % side, tyre(sgn), P.MOTOR_KG))
        # its two ends, CAN_POKE inboard of the tyre and MOTOR_CAP_L outboard;
        # their mass is in the tyre's MOTOR_KG
        out.append(("MotorCan_%s" % side, inboard_end(sgn), 0.0))
        out.append(("MotorCap_%s" % side, cap(sgn), 0.0))
        out.append(("Axle_%s" % side, axle(sgn), 0.0))
        out.append(("Dropout_%s" % side, dropout(plate_y0(sgn)), 0.22))
    # Each wheel hangs BRK_OFF outboard of its plate, so each plate wants to
    # tip its top inboard; the spine is what stops it.
    out.append(("Spine", spine(), 0.13))
    for side, sgn in SIDES:
        out.append(("TieBracket_%s" % side, tie_bracket(sgn), 0.0))
    return out
