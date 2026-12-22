"""The robot's frames and footprint for ROS, computed again from params.py
and held to the model's export, out/v3/robot-frames.json.

Run:  python chassis/studies/robot-frames.py    (plain python - no FreeCAD)

build-layout-v3.py reads each frame off the solid it is on, holds it to
params.py and writes robot-frames.json (the chassis plan's step v3.7). No
ROS package exists yet: the file is the export the software phase will read.
This study works every value in it out again from params.py and decisions.py
alone, by its own route where there is one, and prints both and their
difference:

  1. THE FILE       what it was built from, and whether that is still
                    today's params.py, part_mass.py, decisions.py and build
                    scripts; it refuses a stale file
  2. FRAMES         each frame's xyz, rpy, range and status, each status one
                    of the words the file's own note defines
  3. SLOT SETTINGS  base_link's height and the chassis's pitch at each of the
                    axle's slot settings, solved by bisection, with the
                    casters trailing, sideways and leading; what the tyre's
                    tolerance does to both
  4. FOOTPRINT      the plan at rest - the skirt, the band at rest and its
                    tails' travel - as lines and arcs, against the file's
                    points; the turning radii
  5. FOR ROS        params.nav_footprint(), the coarse polygon the file gives
                    a navigation stack: that it encloses the plan, the
                    band's rooms and the casters' swing, by how much, and in
                    the form ROS 2's footprint parameter takes

Every difference must be within 0.05 mm and 0.01 deg, or the study fails.
The conventions are REP 103's: x forward, y left, z up, rpy about the fixed
axes, so pitch is nose down positive, and a sensor's x is the way it looks.
The origin, base_footprint, is the floor under the middle of the drive axle
with the slot at its middle setting.

Standalone: imports no CAD, builds nothing. Reads params.py, decisions.py,
part_mass.py (the staleness check only) and the JSON.
"""

import io
import json
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import params as P
import part_mass

MM_TOL = 0.05           # mm, the most a length may differ
DEG_TOL = 0.01          # deg, the most an angle may differ

# Each frame's status, in the words the file's note defines: owned is in
# hand; selected is chosen and not yet bought; placeholder is drawn but not
# chosen, or chosen and drawn at an assumed station; reserved is room kept
# for a part; not placed is a part with no place yet.
STATUS = {
    "base_link": "selected",        # the drive axle: the selected motors
    "lidar": "owned",               # RPLIDAR A1M8
    "d435": "owned",                # RealSense D435
    "d435_bottom_screw": "owned",   # its tripod thread
    "tof_front": "selected",        # VL53L5CX, the owner's plan
    "tof_rear": "selected",
    "cliff_front_l": "placeholder",  # no cliff sensor selected
    "cliff_front_r": "placeholder",
    "cliff_rear_l": "reserved",     # a room, no sensor (ADR-0031)
    "cliff_rear_r": "reserved",
    "caster_l": "placeholder",      # chosen, its stem version and station
    "caster_r": "placeholder",      # ASSUMED
    "wheel_l": "selected",
    "wheel_r": "selected",
    "head_tilt": "placeholder",     # no tilt drive selected
    "imu": "not placed",            # in the control shelf's reserved box
}
STATUS_WORDS = ("owned", "selected", "placeholder", "reserved", "not placed")


# ----------------------------------------------------------------- the file
def load():
    """The file, refused if it was built from anything other than today's
    inputs: paths.model_fingerprint(), the check every model file carries."""
    data = json.load(io.open(paths.ROBOT_FRAMES, encoding="utf-8"))
    want = paths.model_fingerprint("v3", P, part_mass, D)
    got = data.get("_inputs") or {}
    moved = sorted(f for f in set(want) | set(got) if want.get(f) != got.get(f))
    return data, moved


def ros(x, y, z):
    """A model point, mm, as mm from base_footprint; a trigonometric -0
    printed as 0."""
    return tuple(round(v, 9) + 0.0 for v in (x - P.AXLE_X, y, z))


# ------------------------------------------------------------------- frames
def frames():
    """Every frame from params.py: {name: (xyz mm, rpy deg, range deg or
    None)}. A range is {axis: (lo, hi)}."""
    out = {}
    out["base_link"] = (ros(P.AXLE_X, 0.0, P.AXLE_Z), (0, 0, 0), None)
    out["lidar"] = (ros(P.LIDAR_X, 0.0, P.SCAN_Z), (0, 0, 0), None)
    out["d435"] = (ros(P.D435_PIVOT_X, 0.0, P.D435_PIVOT_Z), (0, 0, 0),
                   {"pitch": P.D435_PITCH})
    # its tripod thread, in the middle of its bottom face, drawn level; it
    # swings with the camera's pitch about the pivot
    out["d435_bottom_screw"] = (ros(P.D435_X0 + P.D435_L / 2, 0.0,
                                    P.DEPTH_CAM_Z - P.D435_H / 2), (0, 0, 0),
                                {"pitch": P.D435_PITCH})
    for tag, px, py, deg in P.TOF_RING:
        b = math.radians(deg)
        yaw = math.degrees(math.atan2(math.sin(b), math.cos(b)))
        out[{"F": "tof_front", "B": "tof_rear"}[tag]] = (
            ros(px - P.TOF_FACE_IN * math.cos(b),
                py - P.TOF_FACE_IN * math.sin(b), P.TOF_Z),
            (0, P.TOF_TILT, yaw), None)
    # A cliff sensor looks down its axis, so its x is pitched down a right
    # angle less its aim; a reprinted block takes any aim in CLIFF_AIM.
    aim = P.CLIFF_AIM_SET
    cliff_range = {"pitch": (90.0 - P.CLIFF_AIM[1], 90.0 - P.CLIFF_AIM[0])}
    fx, fz = P.cliff_face(aim)
    corners = P.cliff_body_xz(aim)
    mid = ((corners[2][0] + corners[3][0]) / 2, (corners[2][1] + corners[3][1]) / 2)
    assert math.hypot(fx - mid[0], fz - mid[1]) < 1e-9, \
        "params.cliff_face() is not the middle of cliff_body_xz()'s face"
    for tag, sy in (("l", 1), ("r", -1)):
        out["cliff_front_" + tag] = (ros(fx, sy * P.CLIFF_Y, fz),
                                     (0, 90.0 - aim, 0), cliff_range)
    # the rear pair's at the face of the front pair's body hung in their
    # room, turned the same aim backward
    rx, rz = P.cliff_face(aim, P.REAR_CLIFF_X, P.REAR_CLIFF_Z, back=True)
    for tag, sy in (("l", 1), ("r", -1)):
        out["cliff_rear_" + tag] = (ros(rx, sy * P.REAR_CLIFF_Y, rz),
                                    (0, 90.0 - aim, 180.0), cliff_range)
    (_name, cx, cy), = P.CASTER_PAIRS
    for tag, sy in (("l", 1), ("r", -1)):
        out["caster_" + tag] = (ros(cx, sy * cy, P.CASTER_H), (0, 0, 0),
                                {"yaw": (-180.0, 180.0)})
    for tag, sy in (("l", 1), ("r", -1)):
        out["wheel_" + tag] = (ros(P.AXLE_X, sy * P.TRACK / 2, P.AXLE_Z),
                               (0, 0, 0), None)
    out["head_tilt"] = (ros(0.0, 0.0, P.HEAD_Z), (0, 0, 0),
                        {"pitch": P.HEAD_TILT})
    out["imu"] = (ros((P.PC_X0 + P.PC_X1) / 2, (P.PC_Y0 + P.PC_Y1) / 2,
                      (P.SHELF_Z0 + P.SHELF_Z1) / 2), (0, 0, 0), None)
    return out


def ang(a):
    """An angle's difference brought into -180..180 deg."""
    return (a + 180.0) % 360.0 - 180.0


# ------------------------------------------------------------ slot settings
def slot_turn(dz, patch_x=P.FRONT_SUPPORT_X, radius=P.AXLE_Z):
    """The chassis's turn, rad, nose up positive, about the front contact
    patches at patch_x when the axle stands dz up its slot: bisected until
    the axle, turned with the chassis, stands the wheel's `radius` over the
    floor."""
    span = patch_x - P.AXLE_X

    def axle_z(t):
        # the axle, (-span, AXLE_Z + dz) from the contact, turned by t
        return -span * math.sin(t) + (P.AXLE_Z + dz) * math.cos(t)
    lo, hi = -0.3, 0.3
    for _ in range(200):
        mid = (lo + hi) / 2
        if axle_z(mid) > radius:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def slot_settings():
    """{setting: (base_link Z mm, pitch deg)}: base_link, the chassis point
    the axle's middle stands at in the middle setting, turned with it."""
    span = P.FRONT_SUPPORT_X - P.AXLE_X
    out = {}
    for name, dz in P.SLOT_SETTINGS:
        t = slot_turn(dz)
        out[name] = (-span * math.sin(t) + P.AXLE_Z * math.cos(t),
                     -math.degrees(t))
    return out


# ---------------------------------------------------------------- footprint
# An outline is a list of pieces, counter-clockwise from the front face's
# right end, in mm from base_footprint: ("line", a, b) or
# ("arc", centre, r, from deg, to deg).
def outline(band):
    """The base outline, params.corners(), with the band at rest round the
    front if `band`: the outline grown by BAND_OUT round the front corners,
    and along each side the tail's travel back to its end at full stroke,
    params.band_tail_x(), then forward along its inner face to its guide's
    back end and in to the skirt there."""
    assert not band or P.BAND_WRAP == 90.0, "the footprint takes the band to the side"
    (xf, yf, rf), (xr, yr, rr) = P.corners()[:2]
    grow = P.BAND_OUT if band else 0.0
    rg, xface = rf + grow, P.BASE_XF + grow
    xf, xr = xf - P.AXLE_X, xr - P.AXLE_X
    xface, xrear = xface - P.AXLE_X, P.BASE_XR - P.AXLE_X
    side = xf
    out = [("line", (xface, -yf), (xface, yf)),
           ("arc", (xf, yf), rg, 0.0, 90.0)]
    if band:
        tail = P.band_tail_x(P.BUMP_TRAVEL)[0] - P.AXLE_X
        y_in = yf + rg - P.BAND_T
        side = P.BAND_GUIDE_X[0] - P.AXLE_X
        out += [("line", (xf, yf + rg), (tail, yf + rg)),
                ("line", (tail, yf + rg), (tail, y_in)),
                ("line", (tail, y_in), (side, y_in)),
                ("line", (side, y_in), (side, P.BASE_Y))]
    out += [("line", (side, P.BASE_Y), (xr, P.BASE_Y)),
            ("arc", (xr, yr), rr, 90.0, 180.0),
            ("line", (xrear, yr), (xrear, -yr)),
            ("arc", (xr, -yr), rr, 180.0, 270.0),
            ("line", (xr, -P.BASE_Y), (side, -P.BASE_Y))]
    if band:
        out += [("line", (side, -P.BASE_Y), (side, -y_in)),
                ("line", (side, -y_in), (tail, -y_in)),
                ("line", (tail, -y_in), (tail, -(yf + rg))),
                ("line", (tail, -(yf + rg)), (xf, -(yf + rg)))]
    out.append(("arc", (xf, -yf), rg, 270.0, 360.0))
    return out


def band_rooms():
    """The plan of the band's rooms that stand by the sides, as rectangles
    (X0, X1, Y0, Y1) in base_footprint, each side: its tail's travel and its
    guide on the side panel."""
    y_out = P.BASE_Y + P.BAND_OUT
    tail = (P.band_tail_x(P.BUMP_TRAVEL)[0], P.band_tail_x(0.0)[1],
            y_out - P.BAND_T, y_out)
    guide = P.BAND_GUIDE_X + (P.BASE_Y, y_out - P.BAND_T)
    out = []
    for x0, x1, y0, y1 in (tail, guide):
        for sy in (1, -1):
            ya, yb = sorted((sy * y0, sy * y1))
            out.append((x0 - P.AXLE_X, x1 - P.AXLE_X, ya, yb))
    return out


def on_arc(c, r, deg):
    return (c[0] + r * math.cos(math.radians(deg)),
            c[1] + r * math.sin(math.radians(deg)))


def ends(piece):
    """A piece's two end points."""
    if piece[0] == "line":
        return piece[1], piece[2]
    _k, c, r, a0, a1 = piece
    return on_arc(c, r, a0), on_arc(c, r, a1)


def dist_to(piece, p):
    """A point's least distance to a piece."""
    if piece[0] == "line":
        (ax, ay), (bx, by) = piece[1], piece[2]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy)
                         / (dx * dx + dy * dy)))
        return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)
    _k, c, r, a0, a1 = piece
    a = math.degrees(math.atan2(p[1] - c[1], p[0] - c[0])) % 360.0
    if a0 - 1e-9 <= a <= a1 + 1e-9 or (a1 == 360.0 and a < 1e-9):
        return abs(math.hypot(p[0] - c[0], p[1] - c[1]) - r)
    return min(math.dist(p, e) for e in ends(piece))


def dist_to_outline(pieces, p):
    return min(dist_to(q, p) for q in pieces)


def area(pieces):
    """The area inside an outline: the shoelace sum of each piece, an arc's
    by its exact integral of x dy - y dx."""
    total = 0.0
    for piece in pieces:
        if piece[0] == "line":
            (ax, ay), (bx, by) = piece[1], piece[2]
            total += ax * by - bx * ay
        else:
            _k, (cx, cy), r, a0, a1 = piece
            t0, t1 = math.radians(a0), math.radians(a1)
            total += (r * r * (t1 - t0)
                      + cx * r * (math.sin(t1) - math.sin(t0))
                      - cy * r * (math.cos(t1) - math.cos(t0)))
    return total / 2.0


def perimeter(pieces):
    return sum(math.dist(*ends(q)) if q[0] == "line"
               else q[2] * math.radians(q[4] - q[3]) for q in pieces)


def polygon_area(pts):
    return sum(a[0] * b[1] - b[0] * a[1]
               for a, b in zip(pts, pts[1:] + pts[:1])) / 2.0


def farthest(pieces, q=(0.0, 0.0)):
    """How far an outline reaches from q, base_footprint's origin: an arc's
    far point where the line from q through its centre crosses it, or an
    end."""
    best = 0.0
    for piece in pieces:
        best = max(best, max(math.dist(q, e) for e in ends(piece)))
        if piece[0] == "arc":
            _k, c, r, a0, a1 = piece
            a = math.degrees(math.atan2(c[1] - q[1], c[0] - q[0])) % 360.0
            if a0 <= a <= a1:
                best = max(best, math.dist(q, c) + r)
    return best


def inside(poly, p, tol):
    """Whether p is inside the polygon or within tol of its edge."""
    for a, b in zip(poly, poly[1:] + poly[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        if dx == dy == 0:
            continue
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy)
                         / (dx * dx + dy * dy)))
        if math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) <= tol:
            return True
    crossings = 0
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x > p[0]:
                crossings += 1
    return crossings % 2 == 1


def margin_inside(poly, p):
    """How far inside the polygon p stands from its nearest edge, mm."""
    best = float("inf")
    for a, b in zip(poly, poly[1:] + poly[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy)
                         / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
    return best if inside(poly, p, 0.0) else -best


def samples(pieces, step=0.5):
    """Points along an outline about `step` mm apart."""
    out = []
    for piece in pieces:
        if piece[0] == "line":
            a, b = piece[1], piece[2]
            n = max(1, int(math.dist(a, b) / step))
            out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                    for k in range(n + 1)]
        else:
            _k, c, r, a0, a1 = piece
            n = max(1, int(r * math.radians(a1 - a0) / step))
            out += [on_arc(c, r, a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return out


# ---------------------------------------------------------------------- run
def main():
    data, moved = load()
    print("THE ROBOT'S FRAMES FOR ROS, from params.py, against the model's export")
    print("-" * 74)
    print("  %s, written by %s on %s"
          % (os.path.relpath(paths.ROBOT_FRAMES, paths.ROOT).replace("\\", "/"),
             data["_source"], data["_built"]))
    if moved:
        print("  !! STALE: built from a different %s." % " and ".join(moved))
        print("     Rerun build-layout-v3.py with freecadcmd; until then this file")
        print("     is not today's robot, and nothing here is checked.")
        raise SystemExit(1)
    print("  built from today's params.py, part_mass.py, decisions.py and build")
    print("  scripts (paths.model_fingerprint). In the file %s and %s, axes"
          % (data["units"]["length"], data["units"]["angle"]))
    print(textwrap.fill("%s; printed here in mm and deg. The origin is %s."
                        % (data["axes"], data["origin"]), width=74,
                        initial_indent="  ", subsequent_indent="  "))
    print("  every difference is held to %.2f mm and %.2f deg." % (MM_TOL, DEG_TOL))

    worst_mm = worst_deg = 0.0
    print("")
    print("1. FRAMES - from params.py, and the file's, mm and deg")
    print("-" * 74)
    mine = frames()
    theirs = data["frames"]
    assert set(mine) == set(theirs), sorted(set(mine) ^ set(theirs))
    note = data["_note"]
    undefined = [w for w in STATUS_WORDS if "%s is " % w not in note]
    assert not undefined, "the file's note defines no %s" % undefined
    for name in mine:
        xyz, rpy, rng = mine[name]
        f = theirs[name]
        assert f["parent"] == "base_footprint", name
        assert f["status"] == STATUS[name], (name, f["status"])
        fxyz = [1000.0 * v for v in f["xyz"]]
        frpy = [math.degrees(v) for v in f["rpy"]]
        dxyz = [abs(a - b) for a, b in zip(xyz, fxyz)]
        drpy = [abs(ang(a - b)) for a, b in zip(rpy, frpy)]
        print("  %s, %s" % (name, STATUS[name]))
        print("    params   X %8.3f  Y %8.3f  Z %8.3f   roll %6.2f  pitch %6.2f"
              "  yaw %7.2f" % (tuple(xyz) + tuple(rpy)))
        print("    file     X %8.3f  Y %8.3f  Z %8.3f   roll %6.2f  pitch %6.2f"
              "  yaw %7.2f" % (tuple(fxyz) + tuple(frpy)))
        print("    diff       %8.3f    %8.3f    %8.3f        %6.4f        %6.4f"
              "      %6.4f" % (tuple(dxyz) + tuple(drpy)))
        worst_mm = max([worst_mm] + dxyz)
        worst_deg = max([worst_deg] + drpy)
        assert (rng is None) == (f["range"] is None), name
        if rng:
            (axis, (lo, hi)), = rng.items()
            (faxis, (flo, fhi)), = f["range"].items()
            assert axis == faxis, (name, axis, faxis)
            flo, fhi = math.degrees(flo), math.degrees(fhi)
            d = max(abs(lo - flo), abs(hi - fhi))
            worst_deg = max(worst_deg, d)
            print("    range    %s %.2f..%.2f, the file's %.2f..%.2f, diff %.4f"
                  % (axis, lo, hi, flo, fhi, d))
    print("  every frame's parent is base_footprint, and each status is the one")
    print("  this study expects, a word the file's note defines:")
    print("  %s." % ", ".join(STATUS_WORDS))
    (px, _py, pz), (sx, _sy, sz) = mine["d435"][0], mine["d435_bottom_screw"][0]
    print("  d435_bottom_screw stands %.1f mm ahead of d435 and %.1f above it, and"
          % (sx - px, sz - pz))
    print("  swings with the camera's pitch about it.")

    print("")
    print("2. SLOT SETTINGS - the chassis turned about the front contact patches")
    print("-" * 74)
    print("  the axle set dz up its slot, the chassis turned about X %.0f until"
          % P.FRONT_SUPPORT_X)
    print("  the axle stands %.1f mm over the floor, bisected; base_link's height"
          % P.AXLE_Z)
    print("  and the pitch, nose down positive:")
    print("   setting    dz mm   base_link Z mm   file      diff    pitch deg"
          "  file     diff")
    slots = slot_settings()
    for name, dz in P.SLOT_SETTINGS:
        z, pitch = slots[name]
        fs = data["slot_settings"][name]
        fz, fp = 1000.0 * fs["base_link_z"], math.degrees(fs["pitch"])
        print("   %-8s  %+6.1f      %8.3f     %8.3f   %6.3f    %+6.3f   %+6.3f"
              "  %6.4f" % (name, dz, z, fz, abs(z - fz), pitch, fp,
                           abs(pitch - fp)))
        worst_mm = max(worst_mm, abs(z - fz))
        worst_deg = max(worst_deg, abs(pitch - fp))
    top = max(dz for _n, dz in P.SLOT_SETTINGS)
    patches = (("trailing", P.FRONT_SUPPORT_X),
               ("sideways", P.CASTER_F),
               ("leading", P.CASTER_F + P.CASTER_TRAIL))
    heading = [abs(math.degrees(slot_turn(top, x))) for _n, x in patches]
    print("  each caster's wheel trails its pivot whichever way it last rolled, so")
    print("  its contact patch stands at X %s with the casters"
          % " / ".join("%.0f" % x for _n, x in patches))
    print("  %s:" % " / ".join(n for n, _x in patches))
    print("  the top and bottom settings pitch the chassis %s deg."
          % " / ".join("%.2f" % d for d in heading))
    filed = " / ".join("%.2f" % d for d in heading)
    assert filed in note, "the file's note gives other heading pitches"
    r_tol = P.TYRE_D_TOL / 2.0
    z_tol = max(abs(slot_settings()["middle"][0] - z) for z in (
        P.AXLE_Z + r_tol, P.AXLE_Z - r_tol))
    tyre = max(abs(math.degrees(slot_turn(0.0, radius=P.AXLE_Z + d)))
               for d in (r_tol, -r_tol))
    print("  the tyre's diameter, %.0f +-%.0f mm (params.TYRE_D_TOL), puts the axle"
          % (P.TYRE_D, P.TYRE_D_TOL))
    print("  and base_link at Z %.1f +-%.1f mm and pitches the chassis +-%.2f deg,"
          % (P.AXLE_Z, z_tol, tyre))
    print("  the casters trailing.")

    print("")
    print("3. FOOTPRINT - the outline as lines and arcs, against the file's points")
    print("-" * 74)
    rest, skirt = outline(True), outline(False)
    pts = [(1000.0 * x, 1000.0 * y) for x, y in data["footprint"]["at_rest"]]
    signed = []
    for p in pts:
        d = dist_to_outline(rest, p)
        signed.append(-d if inside(samples(rest), p, 0.0) and d > 1e-9 else d)
    corners = [e for q in rest for e in ends(q)]
    missing = max(min(math.dist(e, p) for p in pts) for e in corners)
    a, pa = area(rest), polygon_area(pts)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    print("  at rest: the skirt, the band at rest round the front and its tails'")
    print("  travel along each side, back to X %.0f, then in along each tail's"
          % (P.band_tail_x(P.BUMP_TRAVEL)[0] - P.AXLE_X))
    print("  inner face to its guide's back end, X %.0f, and in to the skirt;"
          % (P.BAND_GUIDE_X[0] - P.AXLE_X))
    print("  %d pieces from params.py, X %.1f..%.1f, Y +-%.1f mm."
          % (len(rest), min(e[0] for e in corners), max(e[0] for e in corners),
             max(e[1] for e in corners)))
    print("  the file's %d points, counter-clockwise from the front face's right"
          % len(pts))
    print("  end, X %.1f..%.1f, Y +-%.1f mm: every one outside the outline, by"
          % (min(xs), max(xs), max(ys)))
    print("  %.4f to %.4f mm, the build's plan grown a little, its corners met"
          % (min(signed), max(signed)))
    print("  square, before it is sampled: within %.2f mm, or %.4f at a corner."
          % (MM_TOL, MM_TOL * math.sqrt(2.0)))
    print("  each corner and arc end has a point within %.4f mm. Area %.0f mm2"
          % (missing, a))
    print("  against the points' %.0f." % pa)
    corner = MM_TOL * math.sqrt(2.0) + 1e-6
    assert pa > 0, "the file's footprint is not counter-clockwise"
    assert math.dist(pts[0], ends(rest[0])[0]) <= corner, \
        "the file's footprint does not start at the front face's right end"
    assert min(signed) >= -1e-3, "a point of the file's stands inside the outline"
    assert max(signed) <= corner, "a point of the file's stands off the outline"
    assert missing <= corner, \
        "a corner of the outline has no point of the file's near it"
    print("  at rest the band stands %.0f mm proud of the skirt round the front,"
          % P.BAND_OUT)
    print("  wrapped to the side; each tail runs on along the side, %.0f mm long,"
          % P.BAND_TAIL)
    print("  its travel stopping at X %.0f, and its guide stands behind it on the"
          % (P.band_tail_x(P.BUMP_TRAVEL)[0] - P.AXLE_X))
    print("  side panel.")

    print("")
    print("  turning radius, from base_footprint's origin, mm:")
    radii = {"deck": farthest(skirt),
             "casters": max(math.hypot(x - P.AXLE_X, y) for x, y in P.CASTERS)
             + P.CASTER_SWING,
             "band": farthest(rest)}
    for key, what in (("deck", "deck 1, the base outline"),
                      ("casters", "the casters' swing"),
                      ("band", "the band at rest")):
        f = 1000.0 * data["footprint"]["turning_radius"][key]
        print("    %-26s %8.3f   the file's %8.3f   diff %.4f"
              % (what, radii[key], f, abs(radii[key] - f)))
        worst_mm = max(worst_mm, abs(radii[key] - f))
    swing = [(x - P.AXLE_X + P.CASTER_SWING * math.cos(math.radians(a)),
              y + P.CASTER_SWING * math.sin(math.radians(a)))
             for x, y in P.CASTERS for a in range(0, 360, 1)]
    ring = samples(rest)
    assert all(inside(ring, p, 0.0) for p in swing),         "a caster swivelling reaches past the at-rest footprint"
    print("  the casters' swing, %.1f mm round each pivot, stays inside the"
          % P.CASTER_SWING)
    print("  at-rest outline, %.1f mm off it at its nearest, so the footprint"
          % min(dist_to_outline(rest, p) for p in swing))
    print("  holds a caster swivelling.")

    print("")
    print("4. FOR ROS - params.nav_footprint(), the file's nav")
    print("-" * 74)
    nav_m = P.nav_footprint()
    filed = data["footprint"]["nav"]
    assert len(filed) == len(nav_m) and all(
        abs(a - b) < 1e-9 for p, q in zip(nav_m, filed) for a, b in zip(p, q)), \
        "the file's nav is not params.nav_footprint()"
    nav = [(1000.0 * x, 1000.0 * y) for x, y in nav_m]
    assert polygon_area(nav) > 0, "the nav footprint is not counter-clockwise"
    rooms = band_rooms()
    room_pts = [(x, y) for x0, x1, y0, y1 in rooms
                for x in (x0, x1) for y in (y0, y1)]
    checks = (("the outline at rest", samples(rest)),
              ("the file's points", pts),
              ("the band's tails' travel and guides", room_pts),
              ("the casters' swing", swing))
    print("  %d points, counter-clockwise from the front face's right end, X"
          % len(nav))
    print("  %.1f..%.1f, Y +-%.1f mm: %.1f mm (params.NAV_PAD) outside the plan at"
          % (min(p[0] for p in nav), max(p[0] for p in nav),
             max(p[1] for p in nav), P.NAV_PAD))
    print("  rest, each arc circumscribed by %d straight pieces at the front and"
          % P.NAV_ARC_SEGMENTS[0])
    print("  %d at the rear (params.NAV_ARC_SEGMENTS). The file's nav is it. It"
          % P.NAV_ARC_SEGMENTS[1])
    print("  encloses, the least margin inside its edges:")
    least = float("inf")
    for what, ps in checks:
        m = min(margin_inside(nav, q) for q in ps)
        least = min(least, m)
        print("    %-38s %6.2f mm" % (what, m))
    assert least > 0, "params.nav_footprint() leaves something out"
    print("  every part stands inside the outline at rest, the build holds, so")
    print("  inside this too, by %.2f mm or more." % least)
    print("")
    print('  footprint: "[%s]"' % ", ".join(
        "[%s, %s]" % tuple(("%.6f" % v).rstrip("0").rstrip(".") for v in p)
        for p in nav_m))

    print("")
    print("RESULT")
    print("-" * 74)
    print("  the largest difference: %.4f mm and %.4f deg, against %.2f and %.2f;"
          % (worst_mm, worst_deg, MM_TOL, DEG_TOL))
    assert worst_mm <= MM_TOL and worst_deg <= DEG_TOL, \
        "robot-frames.json and params.py disagree"
    print("  -> robot-frames.json agrees with params.py frame by frame.")
    print("  The LiDAR's yaw is not filed, so its frame's x is the model's +X.")
    print("  Nothing here is measured; it is the model, computed.")


if __name__ == "__main__":
    main()
