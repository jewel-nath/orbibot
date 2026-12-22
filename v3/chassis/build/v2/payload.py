"""What stands on deck 1 inside the base: the 8S pack, the driver, the mini PC,
the control shelf over it and the power block. Where each sits is params.py's,
from chassis/studies/battery-packing.md and deck1-packing.md; what holds each
down, the pack's tray among it, is hold_downs.py's (ADR-0026).
"""
import Part
from FreeCAD import Vector

import params as P
from .hold_downs import driver_holes, power_mount_kg


def driver_body(top):
    """The driver as its STEP has it: the flange, the housing on it short of
    each end but along its base rail, and the connectors on the ledges that
    leaves."""
    x0, x1 = P.DRV_X, P.DRV_X + P.DRV_L
    y_face = P.DRV_Y + P.DRV_FLANGE_T
    z_top = top + P.DRV_H
    out = Part.makeBox(P.DRV_L, P.DRV_W, P.DRV_BASE_RAIL,
                       Vector(x0, P.DRV_Y, top))
    out = out.fuse(Part.makeBox(P.DRV_L, P.DRV_FLANGE_T, P.DRV_H,
                                Vector(x0, P.DRV_Y, top)))
    out = out.fuse(Part.makeBox(P.DRV_L - 2 * P.DRV_LEDGE,
                                P.DRV_W - P.DRV_FLANGE_T, P.DRV_H,
                                Vector(x0 + P.DRV_LEDGE, y_face, top)))

    def conn(end, box):
        (a, b), (d0, d1), (u0, u1) = box
        x = x0 + a if end < 0 else x1 - b
        return Part.makeBox(b - a, u1 - u0, d1 - d0,
                            Vector(x, y_face + u0, z_top - d1))

    for end in (-1, 1):
        out = out.fuse(conn(end, P.DRV_END_CONN))
    out = out.fuse(conn(1, P.DRV_HOLE_CONN))
    used, blocked = driver_holes()
    for x, z in used + blocked:
        out = out.cut(Part.makeCylinder(
            P.ISO_METRIC[P.HOLD_M]["clear"] / 2, P.DRV_FLANGE_T + 2,
            Vector(x, P.DRV_Y - 1, z), Vector(0, 1, 0)))
    return out.removeSplitter()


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
        # Its flange on the -Y face, holed for the screws to its upright.
        ("Driver_ZLAC8015D", driver_body(top), 0.4),
        # The terminals, reserved across the whole top face. No mass: the
        # 0.4 kg above is the whole driver, and hanging it on one 110.30 box
        # would put the centroid 6.65 mm too high.
        ("Driver_Terminals",
         Part.makeBox(P.DRV_L, P.DRV_W, P.DRV_CONN,
                      Vector(P.DRV_X, P.DRV_Y, top + P.DRV_H)), 0.0),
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
