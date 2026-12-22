"""What holds deck 1's payload down (ADR-0026): 6061 parts screwed into the
deck's own M4 thread, and the printed parts that locate each item on them.

- The driver, across the robot in front of the base plug (ADR-0033), bolts
  by its own flange to an upright machined from 6061 behind it, whose two
  feet run back beside the plug's flange and are screwed into deck 1.
- The pack stands in a printed tray whose lips locate the cells, under two
  6061 bars on printed pads, each bar's ends screwed down through a post.
  Deck 1 is tapped for the posts at every station of the pack's rows.
- The power block stands on a 6061 tray over the front-left caster's stem
  nut, on four spacers, each screwed through into deck 1 by a countersunk
  screw flush in the tray.
- The mini PC stands on a 6061 tray over the front-right caster's stem nut,
  inside a printed frame, under the shelf plate, which presses printed pads
  onto its top. One long screw at each of four posts clamps the plate, the
  tray and their spacers to deck 1.

Where each stands is params.py's; what each holds is hold-downs.py's. The
screws are drawn by fixings.py.
"""
import Part
from FreeCAD import Vector

import params as P
from .decks import countersink

M = P.ISO_METRIC[P.HOLD_M]
POST_R = P.SLEEVE_OD_OVER_D * M["d"] / 2    # the spacers are the sleeves' tube
POCKET_R = POST_R + P.SLEEVE_FIT            # a printed part round one
LUG_R = POST_R + 3.0
TAB_R = POST_R + 4.0
DECK_TOP = P.DECK_Z + P.DECK_T


def _post(x, y, z0, z1):
    return Part.makeCylinder(POST_R, z1 - z0, Vector(x, y, z0)).cut(
        Part.makeCylinder(M["clear"] / 2, z1 - z0 + 2, Vector(x, y, z0 - 1)))


def _posts(points, z0, z1):
    out = None
    for x, y in points:
        one = _post(x, y, z0, z1)
        out = one if out is None else out.fuse(one)
    return out


def _bored(shape, points, r):
    bb = shape.BoundBox
    for x, y in points:
        shape = shape.cut(Part.makeCylinder(
            r, bb.ZLength + 2, Vector(x, y, bb.ZMin - 1)))
    return shape.removeSplitter()


def _checked(shape, pieces=1):
    assert shape.isValid() and len(shape.Solids) == pieces
    return shape


# ------------------------------------------------------------------ the pack
PACK_X = (P.PACK_X_REAR, P.PACK_X_REAR + P.PACK_L)
PACK_BAR_X = P.PACK_BAR_X
PACK_POSTS = [(x, sy * P.PACK_POST_Y) for x in PACK_BAR_X for sy in (1, -1)]
# every station's posts, which deck 1 is tapped for; the drawn pack's among
# them
PACK_ROWS = [(x, sy * P.PACK_POST_Y) for x in P.PACK_ROW_X for sy in (1, -1)]
assert all(p in PACK_ROWS for p in PACK_POSTS)
PACK_TOP = DECK_TOP + P.PACK_H
# What moves with the pack from one station to another.
PACK_GROUP = ("Battery_8S", "Battery_Tray", "PackPads", "PackBars",
              "PackPosts")


def pack_tray():
    """The cells' floor, the lips round them and a lug round each post."""
    x0, x1 = PACK_X[0] - P.PACK_FIT, PACK_X[1] + P.PACK_FIT
    y1 = P.PACK_W / 2 + P.PACK_FIT
    t, h = P.PACK_LIP_T, P.PACK_TRAY_T + P.PACK_LIP_H
    out = Part.makeBox(x1 - x0 + 2 * t, 2 * (y1 + t), h,
                       Vector(x0 - t, -y1 - t, DECK_TOP)).cut(
        Part.makeBox(x1 - x0, 2 * y1, h, Vector(x0, -y1,
                                                DECK_TOP + P.PACK_TRAY_T)))
    for x, y in PACK_POSTS:
        out = out.fuse(Part.makeCylinder(LUG_R, P.PACK_TRAY_T,
                                         Vector(x, y, DECK_TOP)))
    return _checked(_bored(out, PACK_POSTS, POCKET_R))


def pack_bars():
    """Two bars across the pack, each end bored for its screw."""
    z0 = P.PACK_BAR_Z1 - P.HOLD_T
    half = P.PACK_POST_Y + M["washer_od"] / 2 + 1.5
    out = None
    for x in PACK_BAR_X:
        bar = Part.makeBox(P.PACK_BAR_W, 2 * half, P.HOLD_T,
                           Vector(x - P.PACK_BAR_W / 2, -half, z0))
        out = bar if out is None else out.fuse(bar)
    return _checked(_bored(out, PACK_POSTS, M["clear"] / 2), 2)


def pack_pads():
    """A printed pad under each bar, across the cells' tops."""
    out = None
    for x in PACK_BAR_X:
        pad = Part.makeBox(P.PACK_BAR_W, P.PACK_W, P.PACK_BAR_Z1 - P.HOLD_T
                           - PACK_TOP, Vector(x - P.PACK_BAR_W / 2,
                                              -P.PACK_W / 2, PACK_TOP))
        out = pad if out is None else out.fuse(pad)
    return _checked(out, 2)


def pack_posts():
    return _checked(_posts(PACK_POSTS, DECK_TOP, P.PACK_BAR_Z1 - P.HOLD_T), 4)


# ----------------------------------------------------------- the power block
def power_tray():
    """The block's tray, countersunk for its screws, which the block stands
    over."""
    out = Part.makeBox(P.POWER_X1 - P.POWER_X0, P.POWER_Y1 - P.POWER_Y0,
                       P.HOLD_T, Vector(P.POWER_X0, P.POWER_Y0,
                                        P.POWER_Z0 - P.HOLD_T))
    out = _bored(out, P.POWER_POSTS, M["clear"] / 2)
    for x, y in P.POWER_POSTS:
        out = out.cut(countersink(x, y, P.HOLD_M, P.POWER_Z0))
    return _checked(out.removeSplitter())


def power_spacers():
    return _checked(_posts(P.POWER_POSTS, DECK_TOP, P.POWER_Z0 - P.HOLD_T), 4)


# ----------------------------------------------------------------- the PC
PC_IN = (P.PC_X0 - P.PC_FIT, P.PC_X1 + P.PC_FIT,
         P.PC_Y0 - P.PC_FIT, P.PC_Y1 + P.PC_FIT)
PC_OUT = (PC_IN[0] - P.PC_FRAME_T, PC_IN[1] + P.PC_FRAME_T,
          PC_IN[2] - P.PC_FRAME_T, PC_IN[3] + P.PC_FRAME_T)
PC_PAD, PC_PAD_IN = 15.0, 5.0       # each pad's side, in from the PC's corner


def _pc_plate(z1):
    """The tray and the shelf plate: the frame's outline and a tab round
    each post, bored for its screw."""
    x0, x1, y0, y1 = PC_OUT
    out = Part.makeBox(x1 - x0, y1 - y0, P.HOLD_T,
                       Vector(x0, y0, z1 - P.HOLD_T))
    for x, y in P.PC_POSTS:
        out = out.fuse(Part.makeCylinder(TAB_R, P.HOLD_T,
                                         Vector(x, y, z1 - P.HOLD_T)))
    return _checked(_bored(out, P.PC_POSTS, M["clear"] / 2))


def pc_tray():
    return _pc_plate(P.PC_Z0)


def shelf_plate():
    return _pc_plate(P.SHELF_Z0)


def pc_spacers():
    """Under the tray, and from the tray up to the shelf plate."""
    return _checked(_posts(P.PC_POSTS, DECK_TOP, P.PC_Z0 - P.HOLD_T).fuse(
        _posts(P.PC_POSTS, P.PC_Z0, P.SHELF_Z0 - P.HOLD_T)), 8)


def pc_frame():
    """A printed ring round the PC's feet, on the tray, and a lug round each
    upper spacer, which locates it."""
    x0, x1, y0, y1 = PC_OUT
    i0, i1, j0, j1 = PC_IN
    h = P.PC_FRAME_H
    out = Part.makeBox(x1 - x0, y1 - y0, h, Vector(x0, y0, P.PC_Z0)).cut(
        Part.makeBox(i1 - i0, j1 - j0, h + 2, Vector(i0, j0, P.PC_Z0 - 1)))
    for x, y in P.PC_POSTS:
        out = out.fuse(Part.makeCylinder(LUG_R, h, Vector(x, y, P.PC_Z0)))
    return _checked(_bored(out, P.PC_POSTS, POCKET_R))


def pc_pads():
    """Four printed pads on the PC's top corners, under the shelf plate."""
    z0 = P.PC_Z0 + P.PC_H
    h = P.SHELF_Z0 - P.HOLD_T - z0
    out = None
    for x in (P.PC_X0 + PC_PAD_IN, P.PC_X1 - PC_PAD_IN - PC_PAD):
        for y in (P.PC_Y0 + PC_PAD_IN, P.PC_Y1 - PC_PAD_IN - PC_PAD):
            pad = Part.makeBox(PC_PAD, PC_PAD, h, Vector(x, y, z0))
            out = pad if out is None else out.fuse(pad)
    return _checked(out, 4)


# -------------------------------------------------------------- the driver
# The driver's own frame: u along its length from its left channel's end to
# its right's, v forward from its flange's base, w up from its back on deck
# 1. Across the robot with its base facing the base plug (ADR-0033), u runs
# from +Y to -Y, so the right channel's end, which carries RES, faces the
# right motor. Everything of the driver and its upright is drawn in it.
DRV_END_U = {"L": 0.0, "R": P.DRV_L}        # each channel's end
DRV_INTO_WEB = Vector(-1, 0, 0)             # through the flange, -v


def drv_point(u, v, w):
    """A point given in the driver's frame."""
    return Vector(P.DRV_X0 + v, P.DRV_Y1 - u, DECK_TOP + w)


def drv_box(u0, u1, v0, v1, w0, w1):
    """A box given by its ranges in the driver's frame."""
    return Part.makeBox(v1 - v0, u1 - u0, w1 - w0, drv_point(u1, v0, w0))


def drv_bore(u, w, r, v0, v1):
    """A bore of radius r along v, from v0 to v1, at (u, w)."""
    return Part.makeCylinder(r, v1 - v0, drv_point(u, v0, w), Vector(1, 0, 0))


def drv_conn(end, box):
    """A connector on the ledge at a channel's end, from its (in from the
    end, down from the terminal face, up from the flange's face) ranges."""
    (a, b), (d0, d1), (u0, u1) = box
    u = (a, b) if end == "L" else (P.DRV_L - b, P.DRV_L - a)
    return drv_box(u[0], u[1], P.DRV_FLANGE_T + u0, P.DRV_FLANGE_T + u1,
                   P.DRV_H - d1, P.DRV_H - d0)


def driver_holes():
    """The flange holes that take a screw, as (u, w), and the one that
    cannot."""
    used, blocked = [], []
    for end, u in (("L", P.DRV_HOLE_IN), ("R", P.DRV_L - P.DRV_HOLE_IN)):
        for down in P.DRV_HOLE_DOWN:
            hole = (u, P.DRV_H - down)
            if (end, down) == P.DRV_HOLE_BLOCKED:
                blocked.append(hole)
            else:
                used.append(hole)
    return used, blocked


# The web runs DRV_WEB_EXT past each of the driver's ends.
DRV_WEB_U = (-P.DRV_WEB_EXT, P.DRV_L + P.DRV_WEB_EXT)


def driver_foot_bolts():
    """(x, y) of each foot's bolt, behind the web at either end."""
    v = -P.DRV_WEB_T - P.DRV_FOOT_BOLT_X
    u0, u1 = DRV_WEB_U
    return [(p.x, p.y) for p in (drv_point(u, v, 0.0) for u in (
        u0 + P.DRV_FOOT_W / 2, u1 - P.DRV_FOOT_W / 2))]


def driver_web_tool_holes():
    """(u, w) of each hole through the web on one of the base plug's upper
    front cross bolts' axes."""
    from .mast_foot import cross_bolts
    return [(P.DRV_Y1 - off, z - DECK_TOP)
            for axis, sign, off, z in cross_bolts()
            if axis == "x" and sign > 0 and z == max(P.PLUG_Z_X)]


def driver_bracket():
    """The upright the driver's flange bolts to: a web, windowed, tapped for
    the driver's screws and holed on the base plug's upper front cross
    bolts' axes, and a foot back from each end bored for its own."""
    used, _blocked = driver_holes()
    w1 = max(w for _u, w in used) + P.DRV_WEB_OVER
    t, length = P.DRV_WEB_T, P.DRV_L
    u0, u1 = DRV_WEB_U
    out = drv_box(u0, u1, -t, 0.0, 0.0, w1)
    top_rail = P.DRV_WEB_OVER + 8.0
    out = out.cut(drv_box(P.DRV_STRIP, length - P.DRV_STRIP, -t - 1, 1.0,
                          P.DRV_RAIL, w1 - top_rail))
    for f0 in (u0, u1 - P.DRV_FOOT_W):
        out = out.fuse(drv_box(f0, f0 + P.DRV_FOOT_W, -t - P.DRV_FOOT_L, -t,
                               0.0, P.DRV_FOOT_T))
    for u, w in used:
        out = out.cut(drv_bore(u, w, M["tap"] / 2, -t - 1, 1.0))
    for u, w in driver_web_tool_holes():
        out = out.cut(drv_bore(u, w, P.DRV_WEB_TOOL_D / 2, -t - 1, 1.0))
    for x, y in driver_foot_bolts():
        out = out.cut(Part.makeCylinder(M["clear"] / 2, P.DRV_FOOT_T + 2,
                                        Vector(x, y, DECK_TOP - 1)))
    return _checked(out.removeSplitter())


# What holds each item on deck 1, by the joints fixings.py records. The
# power block's contents are not selected, so what holds them to their tray
# is not drawn; the tray is.
HELD = {"Battery_8S": ("PackBolt",),
        "Driver_ZLAC8015D": ("DriverBolt", "DriverFootBolt"),
        "MiniPC_SER5Pro": ("ShelfBolt",),
        "ControlShelf": ("ShelfBolt",),
        "PowerBlock": ("PowerTrayBolt",)}


def parts():
    """The hold-downs. The tray keeps the pack's assumed tray mass as a
    typed figure beside the one its printed volume gives."""
    return [
        ("Battery_Tray", pack_tray(), P.PACK_TRAY_KG),
        ("PackPads", pack_pads(), 0.0),
        ("PackBars", pack_bars(), 0.0),
        ("PackPosts", pack_posts(), 0.0),
        ("DriverBracket", driver_bracket(), 0.0),
        ("PowerTray", power_tray(), 0.0),
        ("PowerSpacers", power_spacers(), 0.0),
        ("MiniPCTray", pc_tray(), 0.0),
        ("MiniPCSpacers", pc_spacers(), 0.0),
        ("MiniPCFrame", pc_frame(), 0.0),
        ("MiniPCPads", pc_pads(), 0.0),
        ("ShelfPlate", shelf_plate(), 0.0),
    ]


def power_mount_kg():
    """What the power block's tray and spacers weigh in 6061, which its
    assigned mass already carries."""
    import part_mass
    cm3 = (power_tray().Volume + power_spacers().Volume) / 1000.0
    return cm3 * part_mass.AL6061 / 1000.0
