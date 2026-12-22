"""The front bumper: the placeholder box below deck 1's front edge, and the
room reserved for the band that replaces it.

ADR-0013 decided a sprung band with 30 mm of working travel, standing proud of
the skirt by its travel and a tolerance; ADR-0034 wraps it round each front
corner to the side, in one piece on slides along X. The box is flush with the
skirt, so as drawn it has none; the bumper phase replaces it. Until then the
band's room - where it moves with the tail each end runs on along the side,
its slides, its springs and switches, and the guide on each side panel that
holds its tail - is RESERVED here from params.py, so nothing else is put in
it. The front cliff sensors' view is cut from the band's room, the springs'
room and the placeholder in it.
"""
import math

import Part
from FreeCAD import Vector

import params as P
from . import sensors
from .shapes import SIDES, outline

Z_DECK = P.DECK_Z + P.DECK_T


def _clear_of_views(shape):
    """A shape with each front cliff sensor's view cut from it, at every aim
    params.cliff_view_aims() samples, the face grown by
    params.CLIFF_VIEW_MARGIN so the aims between them are clear too."""
    for _tag, sy in SIDES:
        for view in sensors.cliff_views(sy, grow=P.CLIFF_VIEW_MARGIN):
            shape = shape.cut(view)
    shape = shape.removeSplitter()
    assert shape.isValid() and len(shape.Solids) == 1
    return shape


def parts():
    return [("Bumper", _clear_of_views(
        Part.makeBox(P.BUMP_TRAVEL, 2 * P.BUMP_Y, P.BUMP_Z1 - P.BUMP_Z0,
                     Vector(P.BUMP_X1 - P.BUMP_TRAVEL, -P.BUMP_Y,
                            P.BUMP_Z0))), 0.3)]


def _corner(sy, z0, z1):
    """Where one front corner's wall may be, on the side `sy`, from z0 to z1:
    the wall at rest, BAND_OUT - BAND_T to BAND_OUT off the skirt from the
    front face's tangent round to BAND_WRAP, swept back along X through its
    stroke. Exact, not stepped: each row across X of the wall at rest is one
    span, and the sweep runs its back end BUMP_TRAVEL further back. So the
    room is bounded in front by the outer arc, behind by the inner arc and
    the end's line, both moved back, and across by the end's outer corner."""
    h = z1 - z0
    cx, cy = P.BASE_XF - P.CORNER_RF, P.BASE_Y - P.CORNER_RF
    r_out = P.CORNER_RF + P.BAND_OUT
    r_in = r_out - P.BAND_T
    big = 2 * r_out
    wrap = math.radians(P.BAND_WRAP)
    # in front: the outer arc's disc, and everything behind its centre
    out = Part.makeCylinder(r_out, h, Vector(cx, cy, z0)).fuse(
        Part.makeBox(big, big, h, Vector(cx - big, cy, z0)))
    out = out.common(Part.makeBox(2 * big, r_out * math.sin(wrap), h,
                                  Vector(cx - big, cy, z0)))
    # behind: on the wall's side of the end's line, moved back, and past
    # the inner arc, moved back
    side = Part.makeBox(2 * big, big, h, Vector(-big, -big, 0))
    side.rotate(Vector(0, 0, 0), Vector(0, 0, 1), P.BAND_WRAP)
    side.translate(Vector(cx - P.BUMP_TRAVEL, cy, z0))
    out = out.common(side).cut(Part.makeCylinder(
        r_in, h + 2, Vector(cx - P.BUMP_TRAVEL, cy, z0 - 1)))
    if sy < 0:
        out = out.mirror(Vector(0, 0, 0), Vector(0, 1, 0))
    return out


def _side_strip(sy, x0, x1, y0, y1):
    """A box on the side `sy`, X x0..x1 and |Y| y0..y1, at the corners'
    height, from deck 1's top to BAND_Z1."""
    return Part.makeBox(x1 - x0, y1 - y0, P.BAND_Z1 - Z_DECK,
                        Vector(x0, y0 if sy > 0 else -y1, Z_DECK))


def tail(sy, stroke=0.0):
    """The tail on the side `sy`, `stroke` mm along its travel: straight on
    along -X from the band's 90 deg point, in the band's wall."""
    x0, x1 = P.band_tail_x(stroke)
    return _side_strip(sy, x0, x1, P.BASE_Y + P.BAND_OUT - P.BAND_T,
                       P.BASE_Y + P.BAND_OUT)


def band_space():
    """Where the band may be, between full stroke and rest: the front face
    from BAND_Z0, round each corner above deck 1, and each end's tail along
    the side over its whole travel, to BAND_Z1, with each front cliff
    sensor's view cut from it, so the band's bottom edge rises clear of it
    there (params.band_notch_z())."""
    flat = P.BASE_Y - P.CORNER_RF                # the front face's half-length
    room = Part.makeBox(P.BAND_OUT - P.BAND_TOL, 2 * flat,
                        P.BAND_Z1 - P.BAND_Z0,
                        Vector(P.BASE_XF + P.BAND_TOL, -flat, P.BAND_Z0))
    for _tag, sy in SIDES:
        x0 = P.band_tail_x(P.BUMP_TRAVEL)[0]
        room = room.fuse(_corner(sy, Z_DECK, P.BAND_Z1)).fuse(_side_strip(
            sy, x0, P.BAND_END_X, P.BASE_Y + P.BAND_OUT - P.BAND_T,
            P.BASE_Y + P.BAND_OUT))
    return _clear_of_views(room)


def band_guide(sy):
    """The room for the guide on the side panel `sy` that holds the band's
    tail in Y and Z: from the skirt's outer face out to the tail, over
    params.BAND_GUIDE_X, where the tail always is, at the corners' height.
    The bumper phase designs the guide in it - a channel, or a pin in a
    slot."""
    assert P.BAND_WRAP == 90.0, "the guides need the band wrapped to the side"
    x0, x1 = P.BAND_GUIDE_X
    return _side_strip(sy, x0, x1, P.BASE_Y,
                       P.BASE_Y + P.BAND_OUT - P.BAND_T)


def slide_spaces():
    """The slides' room: inside the skirt at each front corner, inboard of
    its foot flange; and under deck 1 between the cliff pair, now for the
    band's springs and switches, clear of the cliff sensors' view."""
    x0, x1, y0, y1, z0, z1 = P.SLIDE_UNDER
    under = _clear_of_views(
        Part.makeBox(x1 - x0, 2 * y1, z1 - z0, Vector(x0, -y1, z0)))
    x0, x1, y0, y1, z0, z1 = P.SLIDE_CORNER
    inside = P.SKIRT_T + P.SKIRT_FLANGE
    room = outline(inside, z0, z1)
    corners = [room.common(Part.makeBox(x1 - x0, y1 - y0, z1 - z0,
                                        Vector(x0, y0 if sy > 0 else -y1, z0)))
               for _tag, sy in SIDES]
    return [("Res_BandSlides", under),
            ("Res_BandSlides_L", corners[0]),
            ("Res_BandSlides_R", corners[1])]


def reservations():
    """(name, shape) for every reserved volume, band first."""
    return ([("Res_BandSpace", band_space())] + slide_spaces()
            + [("Res_BandGuide_%s" % tag, band_guide(sy))
               for tag, sy in SIDES])
