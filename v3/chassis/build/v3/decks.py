"""Deck 1, which everything in the base stands on, and deck 2, the waist plate.

Deck 1 is 6 mm 6061-T6 sheet (ADR-0017), drawn at that thickness, DECK_T, with
the holes whose axis another part already fixes, the payload's hold-downs'
among them (ADR-0026), and a wheel well at each drive tyre, open to the side
with a radius at each inner corner. Cable holes are drawn with the parts that
need them. The T-spine under it (drive.py) is bolted up through it, and the
rear guards (rear_guard.py) are screwed up under it, through countersunk
holes.
"""
import math

import Part
from FreeCAD import Vector

import decisions as D
import params as P
from .casters import STATIONS
from .drive import deck_bolts, stem_bolts
from .rear_guard import screws as guard_screws
from .shapes import SIDES, outline


def holes(guards=True):
    """Deck 1's holes, as (what, x, y, diameter, bolt), with the rear guards'
    unless `guards` is False, as measuring the skirt's footing wants: their
    screws' heads fill them flush under its foot.

    The caster stems are PENDING THE SELLER: the stem version is assumed, so
    those holes are not to be cut until a delivered caster is measured. Each
    bolt's hole is its ISO 273 medium clearance. Each motor's lead comes up
    through a hole of its own, whose bolt is None; its size is ASSUMED until
    a delivered motor's plugs are measured (params.LEAD_HOLE_D). So does each
    front cliff sensor's cable, behind its block, its size ASSUMED until a
    sensor is selected (params.CLIFF_CABLE_D).
    """
    out = [("caster stem " + n, x, y,
            P.ISO_METRIC[P.CASTER_BOLT_M]["clear"], P.CASTER_BOLT_M)
           for n, x, y in STATIONS]
    clear = P.ISO_METRIC[P.MAST_BOLT_M]["clear"]
    out += [("mast foot", sx * P.MAST_BOLT, sy * P.MAST_BOLT, clear,
             P.MAST_BOLT_M) for sx in (1, -1) for sy in (1, -1)]
    clear = P.ISO_METRIC[P.SPINE_BOLT_M]["clear"]
    out += [("spine", x, y, clear, P.SPINE_BOLT_M) for x, y in deck_bolts()]
    clear = P.ISO_METRIC[P.SPINE_STEM_BOLT_M]["clear"]
    out += [("spine stem", x, y, clear, P.SPINE_STEM_BOLT_M)
            for x, y in stem_bolts()]
    if guards:
        clear = P.ISO_METRIC[P.REAR_GUARD_SCREW_M]["clear"]
        out += [("rear guard", x, y, clear, P.REAR_GUARD_SCREW_M)
                for _side, x, y in guard_screws()]
    x, y = P.LEAD_HOLE
    out += [("motor lead " + side, x, sy * y, P.LEAD_HOLE_D, None)
            for side, sy in SIDES]
    x, y = P.CLIFF_CABLE
    out += [("cliff cable " + side, x, sy * y, P.CLIFF_CABLE_D, None)
            for side, sy in SIDES]
    return out


def taps():
    """Deck 1's tapped holes, as (what, x, y, tap drill, bolt): the skirt's
    foot bolts, the LiDAR pedestal's and the payload's hold-downs thread into
    the sheet itself, the pack's posts at every station of its rows, and the
    front cliff blocks' screws, from below."""
    from .base_shell import foot_bolts
    from .hold_downs import PACK_ROWS, driver_foot_bolts
    m = P.ISO_METRIC[P.SKIRT_BOLT_M]
    held = P.ISO_METRIC[P.HOLD_M]
    return ([("skirt foot " + tag, x, y, m["tap"], P.SKIRT_BOLT_M)
             for tag, x, y in foot_bolts()]
            + [("lidar pedestal foot", P.LIDAR_X + dx, dy, m["tap"],
                P.SKIRT_BOLT_M) for dx, dy in P.LIDAR_FOOT_BOLTS]
            + [(what, x, y, held["tap"], P.HOLD_M)
               for what, points in (("driver foot", driver_foot_bolts()),
                                    ("pack row", PACK_ROWS),
                                    ("power tray", P.POWER_POSTS),
                                    ("PC post", P.PC_POSTS))
               for x, y in points]
            + [("cliff block " + side, x, sy * y, held["tap"], P.HOLD_M)
               for side, sy in SIDES for x, y in P.CLIFF_BLOCK_SCREWS])


def wells():
    """The two wheel wells, as the solids deck 1 is cut by: each from past
    the deck's side edge in to WELL_Y, over AXLE_X +- WELL_X, standing 5 mm
    past the sheet above and below."""
    r, xa = P.WELL_R, P.AXLE_X
    out = []
    for sy in (1, -1):
        y0 = P.WELL_Y if sy > 0 else -P.BASE_Y - 5.0
        well = Part.makeBox(2 * P.WELL_X, P.BASE_Y + 5 - P.WELL_Y,
                            P.DECK_T + 10,
                            Vector(xa - P.WELL_X, y0, P.DECK_Z - 5))
        # a radius at each inner corner, as a cut plate's re-entrant corner
        # wants; cut into the well rather than added to the deck, so the
        # sheet keeps one top face and one bottom face
        for sx in (1, -1):
            cx, cy = xa + sx * (P.WELL_X - r), sy * (P.WELL_Y + r)
            well = well.cut(Part.makeBox(
                r, r, P.DECK_T + 10, Vector(min(cx, xa + sx * P.WELL_X),
                                            min(cy, sy * P.WELL_Y),
                                            P.DECK_Z - 5)).cut(
                Part.makeCylinder(r, P.DECK_T + 12,
                                  Vector(cx, cy, P.DECK_Z - 6))))
        out.append(well)
    return out


def deck1(tapped=True, guards=True):
    """The base outline, cut back at the wheel wells so the tyres and their
    motors pass, and drilled for the parts that bolt through it; tapped for
    the skirt's feet unless `tapped` is False, as placing those feet wants,
    and drilled for the rear guards unless `guards` is False."""
    deck = outline(0.0, P.DECK_Z, P.DECK_Z + P.DECK_T)
    for well in wells():
        deck = deck.cut(well)
    drilled = holes(guards) + (taps() if tapped else [])
    apart(drilled)
    for _what, x, y, d, _bolt in drilled:
        deck = deck.cut(Part.makeCylinder(d / 2, P.DECK_T + 2,
                                          Vector(x, y, P.DECK_Z - 1)))
    for x, y, size in countersinks(guards):
        deck = deck.cut(countersink(x, y, size, P.DECK_Z + P.DECK_T))
    return deck


def apart(drilled, web=2.0):
    """Hold every two of deck 1's holes, a countersunk one at its
    countersink's diameter, a `web` of sheet apart."""
    sinks = dict(((x, y), P.COUNTERSUNK[size]["csk_d"])
                 for x, y, size in countersinks())
    circles = [(what, x, y, sinks.get((x, y), d))
               for what, x, y, d, _bolt in drilled]
    for i, (w0, x0, y0, d0) in enumerate(circles):
        for w1, x1, y1, d1 in circles[i + 1:]:
            assert math.hypot(x1 - x0, y1 - y0) >= (d0 + d1) / 2 + web, (
                "deck 1's %s hole at %.1f, %.1f runs into the %s hole at "
                "%.1f, %.1f" % (w0, x0, y0, w1, x1, y1))


def countersinks(guards=True):
    """(x, y, size) of each 90 degree countersink in deck 1's top face: the
    spine's stem bolts', where params.SPINE_STEM_BOLT_HEAD makes them
    countersunk, and the rear guards' screws', whose heads stand flush under
    the skirt's foot, unless `guards` is False."""
    out = []
    if P.SPINE_STEM_BOLT_HEAD == "countersunk":
        out += [(x, y, P.SPINE_STEM_BOLT_M) for x, y in stem_bolts()]
    if guards:
        out += [(x, y, P.REAR_GUARD_SCREW_M)
                for _side, x, y in guard_screws()]
    return out


def countersink(x, y, size, z_face):
    """The 90 degree cone a countersunk head of `size` sits in, at its
    diameter on the face and running on 1 mm above it, down to where it
    meets the bolt's clearance hole."""
    d = P.COUNTERSUNK[size]["csk_d"]
    clear = P.ISO_METRIC[size]["clear"]
    depth = (d - clear) / 2.0
    return Part.makeCone(clear / 2.0, d / 2.0 + 1.0, depth + 1.0,
                         Vector(x, y, z_face - depth))


def deck2():
    """The waist plate round the column, in the lid's central opening with a
    printed fit all round.

    It stands on the mast shroud's top plate, screwed down into the
    shroud's inserts, each head in a counterbore under deck 2's top
    (ADR-0027), and its top is where the LiDAR's open waist starts.
    """
    side = P.DECK2_XY - 2 * D.PETG_FIT_MM
    out = Part.makeBox(side, side, P.DECK2_T,
                       Vector(-side / 2, -side / 2, P.DECK2_Z0))
    out = out.cut(Part.makeBox(P.COL_PASS, P.COL_PASS, P.DECK2_T + 4,
                               Vector(-P.COL_PASS / 2, -P.COL_PASS / 2,
                                      P.DECK2_Z0 - 2)))
    clear = P.ISO_METRIC[P.DECK2_SCREW_M]["clear"]
    z_cb = P.DECK2_Z0 + P.DECK2_T - P.DECK2_CB
    a = P.DECK2_SCREW_AT
    for sx in (1, -1):
        for sy in (1, -1):
            out = out.cut(Part.makeCylinder(
                clear / 2, P.DECK2_T + 2,
                Vector(sx * a, sy * a, P.DECK2_Z0 - 1)))
            out = out.cut(Part.makeCylinder(
                P.DECK2_CB_D / 2, P.DECK2_CB + 1, Vector(sx * a, sy * a, z_cb)))
    return out.removeSplitter()
