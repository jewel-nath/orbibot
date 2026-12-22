"""The front bumper: the placeholder box below deck 1's front edge, and the
room reserved for the band that replaces it.

ADR-0013 decided a sprung band with 30 mm of working travel, standing proud of
the skirt by its travel and a tolerance. The box is flush with the skirt, so
as drawn it has none; the bumper phase replaces it. Until then the band's
room - where it moves, and its slides in either of two places - is RESERVED
here from params.py, so nothing else is put in it.
"""
import math

import Part
from FreeCAD import Vector

import params as P
from .shapes import rounded_box


def parts():
    return [("Bumper",
             Part.makeBox(P.BUMP_TRAVEL, 2 * P.BUMP_Y, P.BUMP_Z1 - P.BUMP_Z0,
                          Vector(P.BUMP_X1 - P.BUMP_TRAVEL, -P.BUMP_Y,
                                 P.BUMP_Z0)), 0.3)]


def _grown(off, z0, z1):
    """The base outline grown `off` outward, as a solid from z0 to z1."""
    return rounded_box(P.BASE_XR - off, P.BASE_XF + off,
                       -(P.BASE_Y + off), P.BASE_Y + off,
                       z0, z1, P.SKIRT_R + off)


def _wedge(sy, z0, z1):
    """The sector round one front corner's centre from the front face's
    tangent, 0 deg, to BAND_WRAP, reaching well past the band."""
    cx, cy = P.BASE_XF - P.SKIRT_R, sy * (P.BASE_Y - P.SKIRT_R)
    r = P.SKIRT_R + P.BAND_OUT + 50.0
    pts = [Vector(cx, cy, z0)]
    for i in range(7):
        a = math.radians(P.BAND_WRAP * i / 6.0)
        pts.append(Vector(cx + r * math.cos(a), cy + sy * r * math.sin(a), z0))
    pts.append(Vector(cx, cy, z0))
    return Part.Face(Part.makePolygon(pts)).extrude(Vector(0, 0, z1 - z0))


def band_space():
    """Where the band may be, between full stroke and rest: the front face
    from BAND_Z0, and round each corner above deck 1, to BAND_Z1."""
    z_deck = P.DECK_Z + P.DECK_T
    lo, hi = min(P.BAND_Z0, z_deck), P.BAND_Z1
    ring = _grown(P.BAND_OUT, lo, hi).cut(_grown(P.BAND_TOL, lo - 1, hi + 1))
    flat = P.BASE_Y - P.SKIRT_R                      # the front face's half-length
    front = Part.makeBox(P.SKIRT_R + P.BAND_OUT + 50.0, 2 * flat,
                         hi - P.BAND_Z0,
                         Vector(P.BASE_XF - P.SKIRT_R, -flat, P.BAND_Z0))
    keep = front.fuse(_wedge(1, z_deck, hi)).fuse(_wedge(-1, z_deck, hi))
    return ring.common(keep).removeSplitter()


def slide_spaces():
    """The slides' room: under deck 1 between the cliff pair, and inside the
    skirt at each front corner, inboard of its foot flange."""
    x0, x1, y0, y1, z0, z1 = P.SLIDE_UNDER
    under = Part.makeBox(x1 - x0, 2 * y1, z1 - z0, Vector(x0, -y1, z0))
    x0, x1, y0, y1, z0, z1 = P.SLIDE_CORNER
    inside = P.SKIRT_T + P.SKIRT_FLANGE
    room = rounded_box(P.BASE_XR + inside, P.BASE_XF - inside,
                       -(P.BASE_Y - inside), P.BASE_Y - inside,
                       z0, z1, P.SKIRT_R - inside)
    corners = [room.common(Part.makeBox(x1 - x0, y1 - y0, z1 - z0,
                                        Vector(x0, y0 if sy > 0 else -y1, z0)))
               for sy in (1, -1)]
    return [("Res_BandSlides", under),
            ("Res_BandSlides_L", corners[0]),
            ("Res_BandSlides_R", corners[1])]


def reservations():
    """(name, shape) for every reserved volume, band first."""
    return [("Res_BandSpace", band_space())] + slide_spaces()
