"""What stands on deck 1 inside the base: the 8S pack, the driver, the mini PC,
the control shelf over it and the power block. Where each sits is params.py's,
from chassis/studies/battery-packing.md and deck1-packing.md and, for the
driver, ADR-0033; what holds each down, the pack's tray among it, is
hold_downs.py's (ADR-0026). The room reserved for the motors' leads to the
driver and for the column's cables round it is here too.
"""
import math

import Part
from FreeCAD import Vector

import params as P
from .hold_downs import (DRV_END_U, driver_holes, drv_bore, drv_box,
                         drv_conn, drv_point, power_mount_kg)


def driver_body():
    """The driver as its STEP has it, in its own frame (hold_downs.py): the
    flange, the housing on it short of each end but along its base rail, and
    the connectors on the ledges that leaves."""
    length, t = P.DRV_L, P.DRV_FLANGE_T
    out = drv_box(0.0, length, 0.0, P.DRV_W, 0.0, P.DRV_BASE_RAIL)
    out = out.fuse(drv_box(0.0, length, 0.0, t, 0.0, P.DRV_H))
    out = out.fuse(drv_box(P.DRV_LEDGE, length - P.DRV_LEDGE, t, P.DRV_W,
                           0.0, P.DRV_H))
    for end in DRV_END_U:
        out = out.fuse(drv_conn(end, P.DRV_END_CONN))
    out = out.fuse(drv_conn(P.DRV_HOLE_BLOCKED[0], P.DRV_HOLE_CONN))
    used, blocked = driver_holes()
    for u, w in used + blocked:
        out = out.cut(drv_bore(u, w, P.ISO_METRIC[P.HOLD_M]["clear"] / 2,
                               -1.0, t + 1.0))
    return out.removeSplitter()


def channel_end(end):
    """Where a channel's end of the driver stands: its middle, on the end's
    face."""
    return drv_point(DRV_END_U[end], P.DRV_W / 2, P.DRV_H / 2)


def _tube(points, r, bend_r=0.0):
    """A tube of radius r along a polyline, its two ends cut square: a
    cylinder each run and, at each corner, a ball, or with bend_r a bend of
    that radius round it, which the legs must hold (params.bend_room())."""
    pts = [Vector(*p) for p in points]
    cut = [0.0] + [bend_r * math.tan(t / 2)
                   for t in P.route_corners(points)] + [0.0]
    out = None
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        d = b - a
        d.normalize()
        a0, b0 = a + d * cut[k], b - d * cut[k + 1]
        piece = Part.makeCylinder(r, (b0 - a0).Length, a0, d)
        if k and not bend_r:
            piece = piece.fuse(Part.makeSphere(r, a))
        elif k:
            # the bend at a: the tube's section revolved about the bend's
            # axis, from the last leg's end to this one's start
            d0 = a - pts[k - 1]
            d0.normalize()
            n = d0.cross(d)
            n.normalize()
            inward = n.cross(d0)
            centre = a - d0 * cut[k] + inward * bend_r
            disc = Part.Face(Part.Wire(Part.makeCircle(r, a - d0 * cut[k],
                                                       d0)))
            piece = piece.fuse(disc.revolve(centre, n, math.degrees(
                math.acos(max(-1.0, min(1.0, d0.dot(d)))))))
        out = piece if out is None else out.fuse(piece)
    return out.removeSplitter()


def lead_room(sy):
    """The room reserved for the motor's lead on the `sy` side, round
    params.motor_lead_route(): the jacket's corners bent at LEAD_BEND_R,
    the branches' past the split square."""
    run, branch = P.motor_lead_route(sy)
    r, split = P.LEAD_ROOM_D / 2, run.index(branch[0])
    x, y = P.LEAD_LOOP
    loop = Part.makeCylinder(P.LEAD_LOOP_D / 2, P.LEAD_LOOP_T, Vector(
        x, sy * y, P.DECK_Z - 1.0 - P.LEAD_LOOP_T))
    return _tube(P.lead_jacket(sy), r, P.LEAD_BEND_R).fuse(
        Part.makeSphere(r, Vector(*branch[0]))).fuse(
        _tube(run[split:], r)).fuse(_tube(branch, r)).fuse(
        loop).removeSplitter()


def cable_room():
    """The room reserved for the column's cables, params.column_cable_room():
    out of the shroud's front window, across behind the driver's upright and
    round each of the driver's ends to the mini PC's frame's rear face."""
    return _boxes(P.column_cable_room())


def _boxes(boxes):
    """One solid of (x0, x1, y0, y1, z0, z1) boxes."""
    out = None
    for x0, x1, y0, y1, z0, z1 in boxes:
        box = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))
        out = box if out is None else out.fuse(box)
    return out.removeSplitter()


def reservations():
    """(name, shape) of the room reserved round the driver: each motor's
    lead, the column's cables, its top plugs' wires among them, and the
    wires from the other places at its ends."""
    return ([("Res_MotorLead_L", lead_room(1)),
             ("Res_MotorLead_R", lead_room(-1)),
             ("Res_ColumnCables", cable_room())]
            + [(name, _boxes(boxes)) for name, boxes in P.driver_end_rooms()])


def parts():
    top = P.DECK_Z + P.DECK_T
    batt_y = -P.PACK_W / 2
    power_kg = P.POWER_KG - power_mount_kg()
    assert power_kg >= P.POWER_KG - P.POWER_MOUNT_KG, \
        "the power block's tray outweighs what its mass allows for it"
    return [
        # The cells, on their tray's floor; the tray is weighed as drawn.
        ("Battery_8S",
         Part.makeBox(P.PACK_L, P.PACK_W, P.PACK_H - P.PACK_TRAY_T,
                      Vector(P.PACK_X_REAR, batt_y, top + P.PACK_TRAY_T)),
         P.PACK_KG - P.PACK_TRAY_KG),
        # Its flange's base faces the base plug, holed for the screws to its
        # upright.
        ("Driver_ZLAC8015D", driver_body(), 0.4),
        # The plugs on its top face, J3, J4 and J5, reserved over their own
        # span. No mass: the 0.4 kg above is the whole driver, and hanging
        # it on one 110.30 box would put the centroid 6.65 mm too high.
        ("Driver_Terminals", drv_box(
            P.DRV_TOP_CONN[0][0], P.DRV_TOP_CONN[0][1],
            P.DRV_FLANGE_T + P.DRV_TOP_CONN[1][0],
            P.DRV_FLANGE_T + P.DRV_TOP_CONN[1][1], P.DRV_H,
            P.DRV_H + P.DRV_CONN), 0.0),
        # The PC's mass is recorded; the shelf's contents and the power block
        # are reserved boxes at assumed masses - see params.py. Each gives up
        # what its drawn mount now weighs: the shelf its brackets and plate,
        # the power block its tray and spacers.
        ("MiniPC_SER5Pro",
         Part.makeBox(P.PC_X1 - P.PC_X0, P.PC_Y1 - P.PC_Y0, P.PC_H,
                      Vector(P.PC_X0, P.PC_Y0, P.PC_Z0)), P.PC_KG),
        ("ControlShelf",
         Part.makeBox(P.PC_X1 - P.PC_X0, P.PC_Y1 - P.PC_Y0,
                      P.SHELF_Z1 - P.SHELF_Z0,
                      Vector(P.PC_X0, P.PC_Y0, P.SHELF_Z0)),
         P.SHELF_KG - P.SHELF_MOUNT_KG),
        ("PowerBlock",
         Part.makeBox(P.POWER_X1 - P.POWER_X0, P.POWER_Y1 - P.POWER_Y0,
                      P.POWER_H, Vector(P.POWER_X0, P.POWER_Y0, P.POWER_Z0)),
         power_kg),
    ]
