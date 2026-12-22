"""The sensors: the A1M8 LiDAR on its adapter and pedestal, the two ToF
sensors and the windows they look through, the front cliff pair aimed forward
on its printed blocks, the D435 on the column, and the room reserved for a
rear cliff pair and for side windows.

The LiDAR scans one plane, params.SCAN_Z. Everything below it - a bag, a
cable, a chair foot, the edge of a stair - is invisible to it, and that is
the job of the ToF and cliff sensors. Each ToF needs a window through the
skirt, because IR does not go through PETG. Where they all sit is params.py's.
"""
import math

import Part
from FreeCAD import Vector

import params as P
from .shapes import SIDES, fall_cut, nut_block, oriented_box


def _at(dx, dy, z=0.0):
    """A point in the LiDAR's own frame, from its spin axis."""
    return Vector(P.LIDAR_X + dx, dy, z)


def lidar_plan(z0, h):
    """The A1M8's footprint, its round head on the spin axis and its pod
    rearward, standing h from z0."""
    head = Part.makeCylinder(P.LIDAR_HEAD_R, h, _at(0, 0, z0))
    pod = Part.makeBox(-P.LIDAR_POD_X, 2 * P.LIDAR_BODY_Y, h,
                       _at(P.LIDAR_POD_X, -P.LIDAR_BODY_Y, z0))
    return head.fuse(pod).removeSplitter()


def adapter_plan(z0, h):
    """The adapter's outline (ADR-0024), under the body and round its four
    bolts, standing h from z0."""
    x0, x1 = P.LIDAR_ADAPTER_X
    ex, ey = P.LIDAR_ADAPTER_EARS
    under = Part.makeBox(x1 - x0, 2 * P.LIDAR_BODY_Y, h,
                         _at(x0, -P.LIDAR_BODY_Y, z0))
    ears = Part.makeBox(2 * ex, 2 * ey, h, _at(-ex, -ey, z0))
    return under.fuse(ears).removeSplitter()


def lidar_screw_engage():
    """How far the LiDAR's own screw threads up into a leg."""
    return P.LIDAR_SCREW_L - P.LIDAR_ADAPTER_T


def lidar_body():
    """The A1M8 as measured: its whole footprint to its full height, since
    its board and motor hang between its legs, with each leg's thread drawn
    as its tap drill."""
    body = lidar_plan(P.LIDAR_Z0, P.LIDAR_BODY_H)
    tap = P.ISO_METRIC[P.LIDAR_LEG_M]["tap"]
    for dx, dy in P.LIDAR_LEGS:
        body = body.cut(Part.makeCylinder(
            tap / 2.0, lidar_screw_engage() + 1.0, _at(dx, dy, P.LIDAR_Z0 - 1)))
    return body


def lidar_adapter():
    """The 3 mm 6061 plate on the lid's top: countersunk from below for the
    LiDAR's own screws up into its legs, bored for the four M4 down through
    the lid into the pedestal, and for the LiDAR's cable."""
    z0 = P.LID_Z1
    plate = adapter_plan(z0, P.LIDAR_ADAPTER_T)
    c = P.COUNTERSUNK[P.LIDAR_LEG_M]
    clear = P.ISO_METRIC[P.LIDAR_LEG_M]["clear"]
    for dx, dy in P.LIDAR_LEGS:
        plate = plate.cut(Part.makeCylinder(
            clear / 2.0, P.LIDAR_ADAPTER_T + 2, _at(dx, dy, z0 - 1)))
        # the 90 degree countersink, from the underside
        plate = plate.cut(Part.makeCone(
            c["csk_d"] / 2.0, 0.0, c["csk_d"] / 2.0, _at(dx, dy, z0)))
    bolt = P.ISO_METRIC[P.LIDAR_BOLT_M]["clear"]
    for dx, dy in P.LIDAR_BOLTS:
        plate = plate.cut(Part.makeCylinder(
            bolt / 2.0, P.LIDAR_ADAPTER_T + 2, _at(dx, dy, z0 - 1)))
    x, d = P.LIDAR_CABLE
    return plate.cut(Part.makeCylinder(d / 2.0, P.LIDAR_ADAPTER_T + 2,
                                       _at(x, 0, z0 - 1)))


def lidar_pedestal():
    """The printed tube from deck 1 to its top flange under BaseLid_F, with
    a block under the flange for each of the adapter's bolts, and its foot
    tab on deck 1, bored for the foot's sleeves, with a 45 degree gusset over
    it so it prints flange down."""
    z0 = P.DECK_Z + P.DECK_T
    z_top = P.LID_Z0 - P.SKIRT_SEAT_T          # the flange's underside
    r, wall = P.LIDAR_PEDESTAL_R, P.LIDAR_PEDESTAL_WALL
    tube = Part.makeCylinder(r, z_top - z0, _at(0, 0, z0))
    tx, ty = P.LIDAR_PEDESTAL_TOP
    flange = Part.makeBox(2 * tx, 2 * ty, P.SKIRT_SEAT_T, _at(-tx, -ty, z_top))
    flange = flange.fuse(Part.makeCylinder(r, P.SKIRT_SEAT_T, _at(0, 0, z_top)))
    f0, f1, fy = P.LIDAR_PEDESTAL_FOOT
    foot = Part.makeBox(f1 - f0, 2 * fy, P.SKIRT_FLANGE_T, _at(f0, -fy, z0))
    # the gusset, from the tab's outer end up into the tube at 45 degrees,
    # 3 mm clear of each foot bolt's washer
    gy = P.LIDAR_FOOT_BOLTS[0][1] - P.SKIRT_WASHER_OD / 2.0 - 3.0
    gx = -math.sqrt((r - wall) ** 2 - gy * gy)   # where the bore takes it
    zt = z0 + P.SKIRT_FLANGE_T
    gusset = Part.Face(Part.makePolygon([
        _at(f0, -gy, zt), _at(gx, -gy, zt), _at(gx, -gy, zt + gx - f0),
        _at(f0, -gy, zt)])).extrude(Vector(0, 2 * gy, 0))
    ped = tube.fuse(flange).fuse(foot).fuse(gusset)
    # the bore, open at the foot and capped under the flange
    ped = ped.cut(Part.makeCylinder(r - wall, z_top - z0 - wall + 1.0,
                                    _at(0, 0, z0 - 1)))
    for dx, dy in P.LIDAR_BOLTS:
        side = 1.0 if dy > 0 else -1.0
        u0 = math.sqrt(r * r - dx * dx) - 0.5
        block, cut = nut_block(_at(dx, 0), Vector(0, side, 0), u0,
                               ty - P.LID_NUT_SHORT, abs(dy), z_top,
                               P.SKIRT_SEAT_T, P.LIDAR_BOLT_M)
        ped = ped.fuse(block).cut(cut)
    pocket = (P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.SKIRT_BOLT_M]["d"]
              + 2 * P.SLEEVE_FIT)
    for dx, dy in P.LIDAR_FOOT_BOLTS:
        ped = ped.cut(Part.makeCylinder(pocket / 2.0, P.SKIRT_FLANGE_T + 2,
                                        _at(dx, dy, z0 - 1)))
    return ped.removeSplitter()


def lidar_parts():
    """The pedestal, the adapter and the LiDAR, bottom up (ADR-0024)."""
    return [("LidarPedestal", lidar_pedestal(), 0.15),
            ("LidarAdapter", lidar_adapter(), 0.0),
            ("Lidar_A1M8", lidar_body(), 0.19)]


def tof_windows():
    """The skirt's windows, one per ToF, as one solid to cut."""
    windows = None
    for tag, px, py, deg in P.TOF_RING:
        win = oriented_box(40.0, P.TOF_WIN_W, P.TOF_WIN_H, px, py, P.TOF_Z,
                           deg)
        windows = win if windows is None else windows.fuse(win)
    return windows


def tof_parts():
    """The ToF bodies. Each pitches about its own centre, so the centre is set
    back along the tilted axis: that keeps the face centre at TOF_Z, where
    tof-coverage.py puts it."""
    out = []
    for tag, px, py, deg in P.TOF_RING:
        rad, tilt = math.radians(deg), math.radians(P.TOF_TILT)
        back = P.TOF_FACE_IN + P.TOF_BODY_L / 2 * math.cos(tilt)
        out.append(("ToF_%s" % tag,
                    oriented_box(P.TOF_BODY_L, P.TOF_BODY_W, P.TOF_BODY_H,
                                 px - back * math.cos(rad),
                                 py - back * math.sin(rad),
                                 P.TOF_Z + P.TOF_BODY_L / 2 * math.sin(tilt),
                                 deg, P.TOF_TILT),
                    0.012))
    return out


def cliff_body(x, y, z, aim, back=False):
    """The cliff pair's placeholder body, hung from a pivot across Y at
    (x, y, z), its top's centre on it, turned `aim` deg from looking
    straight down: forward, or with `back` backward. Its section is
    params.cliff_body_xz()'s, which the studies read too."""
    y0 = y - P.CLIFF_W / 2
    pts = [Vector(px, y0, pz) for px, pz in P.cliff_body_xz(aim, x, z, back)]
    body = Part.Face(Part.makePolygon(pts + pts[:1])).extrude(
        Vector(0, P.CLIFF_W, 0))
    assert abs(body.Volume - P.CLIFF_L * P.CLIFF_W * P.CLIFF_H) < 1e-6
    return body


def front_cliff(sy, aim=P.CLIFF_AIM_SET):
    """A front cliff body on the side `sy` of the centreline, at `aim`."""
    return cliff_body(P.CLIFF_X, sy * P.CLIFF_Y, P.CLIFF_Z, aim)


# A front cliff block's pad round each screw: its sleeve's pocket and a wall.
CLIFF_POCKET_R = (P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.HOLD_M]["d"]
                  + 2 * P.SLEEVE_FIT) / 2.0
CLIFF_PAD_R = CLIFF_POCKET_R + P.CLIFF_BLOCK_WALL


def cliff_block_front(aim):
    """X of a front cliff block's front face at `aim`: over the body's top
    front edge, or short of it where the block over the body's top would be
    thinner than CLIFF_BLOCK_SKIN."""
    a = math.radians(aim)
    edge = P.CLIFF_X + P.CLIFF_L / 2 * math.cos(a)
    if a <= 0.0:
        return edge
    return min(edge, P.CLIFF_X + (P.DECK_Z - P.CLIFF_Z - P.CLIFF_BLOCK_SKIN)
               / math.tan(a))


def cliff_block(sy, aim=P.CLIFF_AIM_SET):
    """The printed block a front cliff body sits under, on the side `sy`,
    for `aim` (ADR-0034): a plate up against deck 1's underside down to
    CLIFF_BLOCK_Z0, round each screw, back along the tongue between them,
    and forward over the body from its inboard face out, from a shoulder
    CLIFF_BLOCK_SHOULDER behind its top's rear edge; its underside there cut
    to the body's top and rear faces at that aim. Bored for each screw's
    sleeve, and relieved round the tip of each front panel foot bolt that
    stands over it (CLIFF_FOOT_RELIEF). Printed deck face down, it needs no
    support."""
    from .base_shell import foot_bolts      # base_shell imports this module
    z0 = P.CLIFF_BLOCK_Z0
    h = P.DECK_Z - z0
    r = CLIFF_PAD_R
    (xr, yr), (xf, yf) = P.CLIFF_BLOCK_SCREWS
    x_back = (P.CLIFF_X - P.CLIFF_L / 2 * math.cos(math.radians(aim))
              - P.CLIFF_BLOCK_SHOULDER)
    x_front = cliff_block_front(aim)
    y0, y_out = P.CLIFF_BLOCK_Y0, P.CLIFF_Y + P.CLIFF_W / 2
    out = Part.makeCylinder(r, h, Vector(xr, yr, z0)).fuse(
        Part.makeCylinder(r, h, Vector(xf, yf, z0)))
    out = out.fuse(oriented_box(
        math.hypot(xf - xr, yf - yr), 2 * r, h, (xr + xf) / 2,
        (yr + yf) / 2, z0 + h / 2,
        math.degrees(math.atan2(yf - yr, xf - xr))))
    # from the front screw forward, and over the body with its shoulder
    out = out.fuse(Part.makeBox(x_front - xf, yf + r - y0, h,
                                Vector(xf, y0, z0)))
    out = out.fuse(Part.makeBox(x_front - x_back, y_out - y0, h,
                                Vector(x_back, y0, z0)))
    out = out.cut(front_cliff(1, aim))
    for x, y in P.CLIFF_BLOCK_SCREWS:
        out = out.cut(Part.makeCylinder(CLIFF_POCKET_R, h + 2,
                                        Vector(x, y, z0 - 1)))
    rr, depth = P.CLIFF_FOOT_RELIEF
    for _tag, x, y in foot_bolts():
        relief = Part.makeCylinder(rr, depth + 1.0,
                                   Vector(x, sy * y, P.DECK_Z - depth))
        if sy * y > 0 and relief.common(out).Volume > 0:
            out = out.cut(relief)
    if sy < 0:
        out = out.mirror(Vector(0, 0, 0), Vector(0, 1, 0))
    out = out.removeSplitter()
    assert out.isValid() and len(out.Solids) == 1
    return out


def _rounded_rect(c, eu, ev, hu, hv, r):
    """A closed wire round c, hu and hv either side of it along eu and ev,
    its corners rounded to r."""
    def at(u, v):
        return c + eu * u + ev * v
    ends = []
    for k, (su, sv) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        cu, cv = su * (hu - r), sv * (hv - r)
        t = [math.radians(90.0 * k + d) for d in (0.0, 45.0, 90.0)]
        ends.append([at(cu + r * math.cos(a), cv + r * math.sin(a))
                     for a in t])
    edges = []
    for k, (p0, pm, p1) in enumerate(ends):
        edges.append(Part.Arc(p0, pm, p1).toShape())
        edges.append(Part.LineSegment(p1, ends[(k + 1) % 4][0]).toShape())
    return Part.Wire(edges)


def cliff_view(sy, aim, cone=P.CLIFF_CONE_MAX, grow=0.01):
    """What a front cliff sensor turned `aim` deg forward may look at from
    anywhere on its body's face: the face grown by `grow`, its corners
    rounded to it, swept by a cone `cone` deg either side of the axis, on
    past the floor. A ruled loft, so its sides are planes and its corners
    cones; with the least `grow` it is the exact view, since a loft needs
    its corners' arcs."""
    fx, fz = P.cliff_face(aim)
    a = math.radians(aim)
    axis = Vector(math.sin(a), 0, -math.cos(a))
    eu, ev = Vector(math.cos(a), 0, math.sin(a)), Vector(0, 1, 0)
    c = Vector(fx, sy * P.CLIFF_Y, fz)
    h = 2.0 * fz
    far = grow + h * math.tan(math.radians(cone))
    out = Part.makeLoft(
        [_rounded_rect(c, eu, ev, P.CLIFF_L / 2 + grow, P.CLIFF_W / 2 + grow,
                       grow),
         _rounded_rect(c + axis * h, eu, ev, P.CLIFF_L / 2 + far,
                       P.CLIFF_W / 2 + far, far)], True, True)
    assert out.isValid() and len(out.Solids) == 1
    return out


def cliff_views(sy, grow=0.01, n=P.CLIFF_VIEW_AIMS):
    """One front cliff sensor's view at `n` aims across CLIFF_AIM, from
    anywhere on its face. A list, not fused: views a fraction of a degree
    apart make a solid no boolean trusts."""
    return [cliff_view(sy, a, grow=grow) for a in P.cliff_view_aims(n)]


def cliff_parts():
    """Each front cliff body, a placeholder - no cliff sensor is selected -
    turned CLIFF_AIM_SET forward, and the block it sits under (ADR-0034)."""
    return ([("Cliff_%s" % tag, front_cliff(sy), 0.012) for tag, sy in SIDES]
            + [("CliffBlock_%s" % tag, cliff_block(sy), 0.0)
               for tag, sy in SIDES])


def rear_cliff_room(sy):
    """The room RESERVED for one of a rear cliff pair (ADR-0031), on the
    side `sy` of the centreline: REAR_CLIFF_ROOM round its pivot in plan,
    down from deck 1's underside, its rear bottom edge cut to the fall plane
    the rear guards keep inside (params.FALL_R), so a sensor in it does not
    change the fall. No sensor is selected; it is room, not a part."""
    lx, ly, lz = P.REAR_CLIFF_ROOM
    return Part.makeBox(lx, ly, lz, Vector(P.REAR_CLIFF_X - lx / 2,
                                           sy * P.REAR_CLIFF_Y - ly / 2,
                                           P.DECK_Z - lz)).cut(fall_cut(0.0))


def rear_cliff_body(sy, aim):
    """The front pair's placeholder body hung from a rear pivot, turned
    `aim` degrees backward from looking straight down."""
    return cliff_body(P.REAR_CLIFF_X, sy * P.REAR_CLIFF_Y, P.REAR_CLIFF_Z,
                      aim, back=True)


def side_window(sy, wall=False):
    """The room RESERVED behind the side window on the side `sy` of the
    centreline (ADR-0031): over SIDE_WIN_X and SIDE_WIN_Z, SIDE_WIN_IN deep
    from the wall's inner face, or with `wall` from its outer face, the wall
    taken in."""
    (x0, x1), (z0, z1) = P.SIDE_WIN_X, P.SIDE_WIN_Z
    y0 = P.BASE_Y - P.SKIRT_T - P.SIDE_WIN_IN
    y1 = P.BASE_Y - (0.0 if wall else P.SKIRT_T)
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0,
                        Vector(x0, y0 if sy > 0 else -y1, z0))


def reservations():
    """(name, shape) of the sensors' reserved rooms: the rear cliff pair's
    and the side windows'."""
    return ([("Res_CliffRear_%s" % tag, rear_cliff_room(sy))
             for tag, sy in SIDES]
            + [("Res_SideWindow_%s" % tag, side_window(sy))
               for tag, sy in SIDES])


# The D435's bracket (step 3.6), in params.py's D435_* terms: the cheeks'
# inner and outer faces, and the base plate on the cover's front face.
D435_CHEEK_IN = P.D435_TONGUE_W / 2 + P.D435_FIT
D435_CHEEK_OUT = D435_CHEEK_IN + P.D435_CHEEK_T
D435_BASE_X = (P.MAST_COVER_W / 2, P.MAST_COVER_W / 2 + P.D435_BASE_T)
# The pivot's boss in each cheek, inside the radius the camera never enters.
D435_BOSS_R = P.D435_TONGUE_UP - 1.0
D435_Y = Vector(0, 1, 0)


def _along_y(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, Vector(x, y0, z), D435_Y)


def d435_pose(shape, deg):
    """A copy of the camera or its tongue pitched `deg` down about the
    pivot."""
    out = shape.copy()
    out.rotate(Vector(P.D435_PIVOT_X, 0, P.D435_PIVOT_Z), D435_Y, deg)
    return out


def d435_bracket():
    """The base on the cover's face and a cheek each side, bored for the
    pivot and countersunk from the front for the base's two bolts."""
    x0, x1 = D435_BASE_X
    z0 = min(P.D435_BOLT_Z) - P.D435_BASE_EDGE
    z1 = max(P.D435_BOLT_Z) + P.D435_BASE_EDGE
    out = Part.makeBox(x1 - x0, 2 * D435_CHEEK_OUT, z1 - z0,
                       Vector(x0, -D435_CHEEK_OUT, z0))
    px, pz = P.D435_PIVOT_X, P.D435_PIVOT_Z
    c0 = pz - P.D435_TONGUE_DOWN - 2.0
    c1 = pz + P.D435_TONGUE_UP - 0.5
    for y0, y1 in ((D435_CHEEK_IN, D435_CHEEK_OUT),
                   (-D435_CHEEK_OUT, -D435_CHEEK_IN)):
        cheek = Part.makeBox(px - x1 + 0.5, y1 - y0, c1 - c0,
                             Vector(x1 - 0.5, y0, c0))
        out = out.fuse(cheek.fuse(_along_y(D435_BOSS_R, y0, y1, px, pz)))
    m = P.ISO_METRIC[P.D435_BOLT_M]
    csk = P.COUNTERSUNK[P.D435_BOLT_M]["csk_d"]
    for z in P.D435_BOLT_Z:
        out = out.cut(Part.makeCylinder(m["clear"] / 2, x1 - x0 + 2,
                                        Vector(x0 - 1, 0, z),
                                        Vector(1, 0, 0)))
        out = out.cut(Part.makeCone(csk / 2, m["clear"] / 2,
                                    (csk - m["clear"]) / 2, Vector(x1, 0, z),
                                    Vector(-1, 0, 0)))
    out = out.cut(_along_y(m["clear"] / 2, -D435_CHEEK_OUT - 1,
                           D435_CHEEK_OUT + 1, px, pz))
    out = out.removeSplitter()
    assert out.isValid() and len(out.Solids) == 1
    return out


def d435_tongue():
    """The block the camera stands on, level: from a round end on the pivot
    forward under the camera, tapped from each side for the pivot screws and
    bored for the tripod screw."""
    px, pz = P.D435_PIVOT_X, P.D435_PIVOT_Z
    half = P.D435_TONGUE_W / 2
    z0, z1 = pz - P.D435_TONGUE_DOWN, pz + P.D435_TONGUE_UP
    x1 = P.D435_X0 + P.D435_L
    out = Part.makeBox(x1 - px, 2 * half, z1 - z0, Vector(px, -half, z0))
    end = _along_y(P.D435_TONGUE_UP, -half, half, px, pz).common(
        Part.makeBox(2 * P.D435_TONGUE_UP, 2 * half, z1 - z0,
                     Vector(px - P.D435_TONGUE_UP, -half, z0)))
    out = out.fuse(end)
    tap = P.ISO_METRIC[P.D435_BOLT_M]["tap"]
    for y0 in (half - 7.0, -half - 1.0):
        out = out.cut(_along_y(tap / 2, y0, y0 + 8.0, px, pz))
    t = P.thread(P.D435_TRIPOD)
    out = out.cut(Part.makeCylinder(t["clear"] / 2, z1 - z0 + 2,
                                    Vector(P.D435_X0 + P.D435_L / 2, 0,
                                           z0 - 1)))
    out = out.removeSplitter()
    assert out.isValid() and len(out.Solids) == 1
    return out


def d435_body():
    """The camera, pitched level, with its tripod thread in its bottom."""
    z0 = P.DEPTH_CAM_Z - P.D435_H / 2
    out = Part.makeBox(P.D435_L, P.D435_W, P.D435_H,
                       Vector(P.D435_X0, -P.D435_W / 2, z0))
    t = P.thread(P.D435_TRIPOD)
    return out.cut(Part.makeCylinder(
        t["tap"] / 2, P.D435_TRIPOD_DEPTH + 1,
        Vector(P.D435_X0 + P.D435_L / 2, 0, z0 - 1)))


def depth_cam_parts():
    """The D435 on the mast cover's front face, so navigation stays one static
    transform while the head tilts above it. A printed cover is no camera
    mount, so its 6061 bracket bolts through the cover into the top plug, and
    the camera pitches on it, set up and then locked. Drawn level."""
    return [("D435Bracket", d435_bracket(), 0.0),
            ("D435Tongue", d435_tongue(), 0.0),
            ("DepthCam_D435", d435_body(), P.D435_KG)]
