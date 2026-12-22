"""The casters, a pair at each of params.CASTER_PAIRS' stations: the assumed
stem version of Ahmed Engineering's 100 mm swivel, which the owner has asked
the seller for (params.py).

Two bodies per caster: CasterSwivel is the steel - shim washer, swivel head,
ball race, fork and axle, bored for one stem bolt - and CasterWheel the tyre.
Drawn driving forward, so each wheel trails CASTER_TRAIL behind its pivot: the
pose the assembly's front support is taken in.

The height and the wheel are the confirmed plate drawing's figures. The stem
mount is assumed, and the race, fork and axle are scaled off that drawing or
assumed; nothing is sized against them.
"""
import Part
from FreeCAD import Vector

import params as P
from .shapes import tube

CAST_RACE_D, CAST_RACE_ID, CAST_RACE_H = 63.0, 40.0, 10.0  # scaled, both views
CAST_FORK_T   = 2.5     # pressed steel legs and crown
CAST_FORK_GAP = 3.0     # hub spacer, each side of the tyre
CAST_CROWN    = 60.0    # crown length along X, inside the race
CAST_AXLE_D   = 8.0     # M8, through both legs and the hub
CAST_BOSS_D   = 28.0    # where each leg wraps the axle
CAST_NUT_D, CAST_NUT_T = 13.0, 6.0   # bolt head one side, nut the other
CAST_HEAD_T   = 3.0     # swivel head top, the face the shim bears on
# The drawing gives no mass, so the placeholder's 0.65 kg per caster stands.
# It was split for the plate version; with no plate the swivel is lighter, so
# the figure is on the heavy side.
CAST_SWIVEL_KG, CAST_WHEEL_KG = 0.45, 0.20

# (name suffix, pivot x, pivot y), in params.CASTER_PAIRS' order, the left
# of each pair first.
STATIONS = [(tag + ("L" if sy > 0 else "R"), x, sy * y)
            for tag, x, y in P.CASTER_PAIRS
            for sy in (1, -1)]


def swivel(px, py):
    """Shim, head, race, fork and axle for the caster pivoting at (px, py)."""
    z_head = P.CASTER_H - CAST_HEAD_T
    z_race = z_head - CAST_RACE_H
    ax, az = px - P.CASTER_TRAIL, P.CASTER_D / 2.0
    body = Part.makeCylinder(P.CASTER_BOSS_R, CAST_HEAD_T + P.CASTER_SHIM,
                             Vector(px, py, z_head))
    body = body.cut(Part.makeCylinder(P.CASTER_BOLT_D / 2,
                                      CAST_HEAD_T + P.CASTER_SHIM + 2,
                                      Vector(px, py, z_head - 1)))
    body = body.fuse(
        Part.makeCylinder(CAST_RACE_D / 2, CAST_RACE_H, Vector(px, py, z_race))
        .cut(Part.makeCylinder(CAST_RACE_ID / 2, CAST_RACE_H + 2,
                               Vector(px, py, z_race - 1))))
    y_in = P.CASTER_W / 2 + CAST_FORK_GAP            # a leg's inner face
    span = y_in + CAST_FORK_T                        # and its outer face
    body = body.fuse(Part.makeBox(CAST_CROWN, 2 * span, CAST_FORK_T,
                                  Vector(px - CAST_CROWN / 2, py - span,
                                         z_race - CAST_FORK_T)))
    # Each leg runs from the crown down and back to the axle - the trail.
    for y0 in (py + y_in, py - span):
        outline = Part.makePolygon([
            Vector(px - CAST_CROWN / 2, y0, z_race),
            Vector(px + CAST_CROWN / 2, y0, z_race),
            Vector(ax + CAST_BOSS_D / 2, y0, az),
            Vector(ax - CAST_BOSS_D / 2, y0, az),
            Vector(px - CAST_CROWN / 2, y0, z_race)])
        body = body.fuse(Part.Face(outline).extrude(Vector(0, CAST_FORK_T, 0)))
        body = body.fuse(tube(CAST_BOSS_D / 2, CAST_FORK_T, (ax, y0, az)))
    body = body.fuse(tube(CAST_AXLE_D / 2, 2 * span, (ax, py - span, az)))
    for y0 in (py - span - CAST_NUT_T, py + span):
        body = body.fuse(tube(CAST_NUT_D / 2, CAST_NUT_T, (ax, y0, az)))
    body = body.removeSplitter()
    assert body.isValid() and len(body.Solids) == 1
    return body


def wheel(px, py):
    """The tyre, on the floor, bored for the axle it turns on."""
    ax, az = px - P.CASTER_TRAIL, P.CASTER_D / 2.0
    return tube(P.CASTER_D / 2, P.CASTER_W, (ax, py - P.CASTER_W / 2, az)).cut(
        tube(CAST_AXLE_D / 2, P.CASTER_W + 2,
             (ax, py - P.CASTER_W / 2 - 1, az)))


def parts():
    out = []
    for n, x, y in STATIONS:
        out.append(("CasterWheel_%s" % n, wheel(x, y), CAST_WHEEL_KG))
        out.append(("CasterSwivel_%s" % n, swivel(x, y), CAST_SWIVEL_KG))
    return out
