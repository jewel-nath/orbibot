"""The rear guards (ADR-0032): one printed part a side round each drive tyre
where it rises through its well.

  RearGuard_L, _R   printed PETG, in the skirt's colour: a block under deck
                    1's rear strip behind the tyre, a block under the well's
                    front edge in front of it, and a wall outboard of the
                    tyre joining the two. The blocks' faces stand WELL_GAP
                    off the tyre's swept envelope, the wall's inner face
                    WELL_GAP off the tyre's outer face, and a pocket in it
                    WELL_GAP off the motor's outboard end cover. With the
                    axle at the top of its slot each of those gaps is an even
                    WELL_GAP; set lower, it is wider and tapers along the
                    face. The wall runs out under the skirt's foot flange to
                    the skirt wall's inner face, REAR_GUARD_LEDGE_GAP under
                    the flange, so no slot is left open between them.

Each slides in from the side under deck 1 with the wheel on, before the
skirt goes on: the blocks pass behind and in front of the tyre and its
cover, and the wall stays outboard of both. Each is held by two countersunk
screws a block, down through deck 1 into heat-set inserts: ADR-0015's
locating joint, on M3. This module cuts the inserts' pockets and says where
the screws stand; fixings.py draws the inserts and the screws, decks.py
drills and countersinks deck 1 for them, and build-layout-v3.py holds the
part to the tyre and the cover, to the fall plane, to the foot flange and to
its slide out sideways.
"""
import math

import Part
from FreeCAD import Vector

import decisions as D
import params as P
from .shapes import SIDES, fall_cut, half_section, outline, revolved

INSERT = P.INSERT[P.REAR_GUARD_SCREW_M]
# the boss round an insert, which has to stand inside its block
BOSS_R = P.INSERT_BOSS_OVER_OD * INSERT["od"] / 2.0
# The wall: its inner face WELL_GAP off the tyre's outer face, its outer face
# a printed fit inside the skirt wall's inner face, and its top
# REAR_GUARD_LEDGE_GAP under the foot flange, between the well's ends with a
# printed fit at each.
WALL_Y = P.REAR_GUARD_WALL_Y
OUTER_Y = P.REAR_GUARD_Y[1] - D.PETG_FIT_MM
WALL_TOP = P.SKIRT_Z0 - P.REAR_GUARD_LEDGE_GAP
WELL_ENDS = (P.AXLE_X - P.WELL_X + D.PETG_FIT_MM,
             P.AXLE_X + P.WELL_X - D.PETG_FIT_MM)


def envelope_x(z, sign):
    """The tyre's swept envelope grown by WELL_GAP, at height z: behind the
    axle (sign -1) or ahead of it (+1)."""
    return P.AXLE_X + sign * math.sqrt(
        P.REAR_GUARD_R ** 2 - (z - P.REAR_GUARD_AXLE_Z) ** 2)


def back_x(z):
    """The back of the guard at height z: a printed fit inside the fall
    plane for the rolling radius params.FALL_R, at whichever slot setting
    puts the plane farthest forward, so deck 1's edge reaches the floor
    before the guard does however the axle is set and the tyre squashed."""
    out = []
    for _name, dz in P.SLOT_SETTINGS:
        (ex, ez), (nx, nz) = P.fall_line(P.AXLE_Z + dz, P.FALL_R)
        out.append(ex + (D.PETG_FIT_MM - (z - ez) * nz) / nx)
    return max(out)


def foot():
    """The block behind the tyre at the guard's foot, along X: what is left
    between the fall plane and the tyre's envelope, mm."""
    return (envelope_x(P.REAR_GUARD_Z0, -1) - back_x(P.REAR_GUARD_Z0))


def _insert_x(sign):
    """Each block's screws stand in the middle of its section where the
    insert ends, the narrowest the insert's boss meets: behind the axle
    (sign -1), between the guard's back and the envelope; ahead (+1), between
    the envelope and the block's front face."""
    z = P.DECK_Z - INSERT["le"]
    if sign < 0:
        lo, hi = back_x(z), envelope_x(z, -1)
    else:
        lo, hi = envelope_x(z, 1), P.REAR_GUARD_X[1]
    return round((lo + hi) / 2.0, 1)


def screws():
    """(side, x, y) of each guard's screws, the back block's first, each
    block's inboard one first: one over each face of the tyre, so each
    block is held at both ends of the face it guards."""
    ys = (P.TRACK / 2.0 - P.TYRE_W / 2.0, P.TRACK / 2.0 + P.TYRE_W / 2.0)
    return tuple((side, _insert_x(sign), sy * y)
                 for side, sy in SIDES for sign in (-1, 1) for y in ys)


def _xz(points, y=0.0):
    return [Vector(x, y, z) for x, z in points]


def cap_section():
    """The left motor's outboard end cover grown by WELL_GAP, as its half
    section in the plane X = AXLE_X with the axle at the top of its slot.
    The wall stands above the axle, so there the top of the slot is the
    nearer end, as it is for the blocks; and the grown section narrows
    outboard, so the wall slides on over the cover."""
    y, z = P.TRACK / 2.0 + P.TYRE_W / 2.0, P.REAR_GUARD_AXLE_Z
    grown = half_section(P.motor_cap_profile(), P.AXLE_X, y, z,
                         1).makeOffset2D(P.WELL_GAP)
    # only the half above the axle's line is a section to turn
    reach = P.MOTOR_CAP_FLANGE_R + P.MOTOR_CAP_L + 2 * P.WELL_GAP
    half = Part.Face(Part.makePolygon(
        [Vector(P.AXLE_X, y + dy, z + dz)
         for dy, dz in ((-reach, 0), (reach, 0), (reach, reach),
                        (-reach, reach), (-reach, 0))]))
    return grown.common(half).Faces[0]


def _pocket():
    """The left wall's pocket round the motor's outboard end cover."""
    return revolved(cap_section(), P.AXLE_X, P.REAR_GUARD_AXLE_Z)


def _pieces():
    """The left guard's pieces before anything is cut from it, as (its
    section in the XZ plane at Y 0, the Y it starts at, the Y it ends at):
    each block and the wall below deck 1, and the wall's top in the well."""
    z0, z1 = P.REAR_GUARD_Z0, P.DECK_Z
    zm = (z0 + z1) / 2.0
    out = []
    for sign, x_end in ((-1, P.REAR_GUARD_X[0]), (1, P.REAR_GUARD_X[1])):
        arc = Part.Arc(*_xz([(envelope_x(z, sign), z) for z in (z1, zm, z0)]))
        a, b = arc.StartPoint, arc.EndPoint
        corner_lo, corner_hi = Vector(x_end, 0, z0), Vector(x_end, 0, z1)
        wire = Part.Wire([arc.toShape(),
                          Part.LineSegment(b, corner_lo).toShape(),
                          Part.LineSegment(corner_lo, corner_hi).toShape(),
                          Part.LineSegment(corner_hi, a).toShape()])
        out.append((Part.Face(wire), P.REAR_GUARD_Y[0], OUTER_Y))
    # the wall, from block to block at the guard's foot, where they stand
    # farthest apart, and up through the well to just under the skirt's foot
    lo, hi = envelope_x(z0, -1), envelope_x(z0, 1)
    out.append((Part.Face(Part.makePolygon(_xz(
        [(lo, z0), (hi, z0), (hi, z1), (lo, z1), (lo, z0)]))), WALL_Y,
        OUTER_Y))
    lo, hi = WELL_ENDS
    if WALL_TOP > z1:
        out.append((Part.Face(Part.makePolygon(_xz(
            [(lo, z1), (hi, z1), (hi, WALL_TOP), (lo, WALL_TOP), (lo, z1)]))),
            WALL_Y, OUTER_Y))
    return out


def _extruded(extra=0.0):
    """The left guard's pieces fused, each run out `extra` past its outer
    end, less the fall plane's far side and the wall's pocket. The pocket
    narrows outboard, so it is what the wall never sweeps however far it is
    run out."""
    out = None
    for face, y0, y1 in _pieces():
        piece = face.copy()
        piece.translate(Vector(0, y0, 0))
        piece = piece.extrude(Vector(0, y1 - y0 + extra, 0))
        out = piece if out is None else out.fuse(piece)
    return out.cut(fall_cut(D.PETG_FIT_MM)).cut(_pocket())


def _mirrored(shape, sy):
    return shape if sy > 0 else shape.mirror(Vector(0, 0, 0), Vector(0, 1, 0))


def guard(sy):
    """One guard: its pieces, REAR_GUARD_OUTLINE_IN inside the outline and
    the fall plane's far side cut away, with each insert's pocket."""
    # fixings.py reads this module's screws, so it is imported here
    from .fixings import insert_pocket
    assert foot() >= P.REAR_GUARD_FOOT_MIN - 1e-9, \
        "a rear guard's foot behind the tyre is too thin"
    out = _extruded().common(outline(P.REAR_GUARD_OUTLINE_IN,
                                     P.REAR_GUARD_Z0 - 1.0,
                                     WALL_TOP + 1.0))
    for side, x, y in screws():
        if side == "L":
            out = out.cut(insert_pocket(Vector(x, y, P.DECK_Z),
                                        Vector(0, 0, -1),
                                        P.REAR_GUARD_SCREW_M))
    out = _mirrored(out.removeSplitter(), sy)
    assert out.isValid() and len(out.Solids) == 1, "a rear guard is not one solid"
    return out


def slide(sy, distance):
    """The room the guard on the `sy` side sweeps as it slides out sideways
    by `distance`, its pieces run out along Y: a little more than the guard
    itself sweeps, since they are not trimmed to the outline."""
    return _mirrored(_extruded(distance), sy)


def parts():
    return [("RearGuard_%s" % side, guard(sy), 0.0) for side, sy in SIDES]
