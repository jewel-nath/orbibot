"""What the front cliff pair sees at each aim, and what stands in its view.

Run:  python chassis/studies/cliff-view.py    (plain python - no FreeCAD)

ADR-0034 puts each front cliff sensor on a printed block with its aim built
in: drawn at params.CLIFF_AIM_SET forward of straight down, re-aimed by
reprinting within params.CLIFF_AIM. Its body hangs from a pivot across Y at
its top's centre, params.CLIFF_X / CLIFF_Z, and turns about it
(params.cliff_face). Its view is the CAD's: taken from anywhere on the
body's face, since the chosen sensor's optics may stand anywhere on it - the
face swept by a cone either side of the axis. This asks, aim by aim:

  1. AIM        where the axis meets the floor, the warning it gives ahead
                of the front contact patches with the casters trailing,
                sideways and leading, and the range along the axis
  2. VIEW       the widest cone that misses each thing below deck 1 near
                it; how far the view at params.CLIFF_CONE_MAX stands off the
                casters' sweep, and the block off it
  3. NOTCH      how high the band's bottom edge must rise in front of each
                sensor, and over what width
  4. BODY FIT   whether the turned body stays under deck 1 and inside its
                edge, and clear of the casters' sweep in plan
  5. REAR PAIR  the same function aimed backward from the reserved room
  6. STOPPING   arithmetic for a stop inside the warning at the sim's stop -
                NOT a safe speed
  7. MISSED     what the axis does not show: an edge met obliquely, the
                spot's trailing edge, each case's latency budget, and what
                the front pair does not cover
  8. COSTS      the oblique return, the range, the robot's pitch on the
                axle's slot and on a cable protector
  9. CANDIDATES vendors' figures for sensors a cliff mount might take,
                against this mount's cone, range and body

No cliff sensor is selected: the body is params.py's placeholder and
CLIFF_CONE_MAX the widest cone the one chosen may have.

Standalone: imports no CAD, builds nothing. Reads params.py and
decisions.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import params as P

AIMS = (0.0, P.CLIFF_AIM[0], sum(P.CLIFF_AIM) / 2.0, P.CLIFF_AIM[1])
L, W, H = P.CLIFF_L, P.CLIFF_W, P.CLIFF_H
CONE = P.CLIFF_CONE_MAX
G = 9.81

# The band, front strip only: below deck 1 it runs across the front face,
# |Y| <= CY, and round the corners it stays above deck 1, behind the face.
CY = P.BASE_Y - P.CORNER_RF
BAND_IN = P.BASE_XF + P.BAND_TOL               # its back, at full stroke
BAND_REST = BAND_IN + P.BUMP_TRAVEL            # its back, at rest

# Each front caster's contact patch, its wheel trailing its pivot whichever
# way it last rolled: behind it driving forward, beside it after a turn, ahead
# of it after a reverse.
PATCHES = (("trailing", P.CASTER_F - P.CASTER_TRAIL),
           ("sideways", P.CASTER_F),
           ("leading", P.CASTER_F + P.CASTER_TRAIL))
assert abs(PATCHES[0][1] - P.FRONT_SUPPORT_X) < 1e-9

# Stopping arithmetic, from params.py: the sim's stop and the latency are
# neither measured, and none of it is a limit. The cap is the owner's
# commanded cruise, which stands until a measured stop replaces it.
STOP_A = P.SIM_STOP_A
LATENCY = P.TOF_LATENCY
CRUISE_CAP = D.CRUISE_CAP_MS

# The bevelled cable protector ADR-0031 takes as the 20 mm obstacle, for the
# pitch it gives with a wheel's axle on its top.
PROTECTOR = P.STEP_MM

# Sensors a cliff mount might take, from their vendors' documents, which
# cliff-view.md's selection notes cite; none is selected or tested. Each:
# name, full field of view deg (None where not given), the farthest range
# it is given to, mm, its body L x W x H mm where it is sold as one (None
# for a chip on a board the block would be drawn for), and its shortest
# and default ranging time, ms (None where not given).
CANDIDATES = (
    ("VL53L0X", 25.0, 2000.0, None, (20.0, 33.0)),
    ("VL53L1X", 27.0, 4000.0, None, None),
    ("VL6180X", None, 100.0, None, None),
    ("GP2Y0A51SK0F", None, 150.0, (27.0, 13.2, 14.2), None),
    ("TCRT5000", None, 15.0, None, None),
)


# ------------------------------------------------ the view, from the face

def local(aim, p, y=P.CLIFF_Y):
    """A point's (u, v, w) in the face's frame at `aim`: u along the face
    forward, v across it in Y, w down the axis from the face."""
    fx, fz = P.cliff_face(aim)
    a = math.radians(aim)
    dx, dz = p[0] - fx, p[2] - fz
    return (dx * math.cos(a) + dz * math.sin(a), p[1] - y,
            dx * math.sin(a) - dz * math.cos(a))


def off_face(u, v):
    """How far (u, v) stands outside the face, in its plane."""
    return math.hypot(max(abs(u) - L / 2, 0.0), max(abs(v) - W / 2, 0.0))


def view_angle(aim, p):
    """The least cone, either side of the axis, that takes the point in from
    somewhere on the face: 0 straight in front of it, 90 beside or behind."""
    u, v, w = local(aim, p)
    if w <= 0.0:
        return 90.0
    return math.degrees(math.atan2(off_face(u, v), w))


def view_gap(aim, p, cone=CONE, grow=0.0):
    """How far the point stands outside the view at `aim`: the face, grown by
    `grow`, swept by a cone `cone` deg either side of the axis. Exact: in the
    plane of the axis and the point's offset from the face, the view is a
    wedge from the face's edge."""
    u, v, w = local(aim, p)
    s = off_face(u, v) - grow
    t = math.radians(cone)
    if w >= 0.0 and s <= w * math.tan(t):
        return 0.0
    if s * math.sin(t) + w * math.cos(t) >= 0.0:
        return s * math.cos(t) - w * math.sin(t)
    return math.hypot(max(s, 0.0), w)


def refine(f, start, periodic, n):
    """The least of f over the unit cube near `start`, by a shrinking
    pattern search; f is convex, or near it, over the solids here."""
    at, h = list(start), 1.0 / n
    cur = f(*at)
    for _ in range(60):
        for i in range(3):
            for step in (-h, -h / 2, h / 2, h):
                trial = list(at)
                trial[i] += step
                trial[i] = (trial[i] % 1.0 if periodic[i]
                            else min(1.0, max(0.0, trial[i])))
                val = f(*trial)
                if val < cur:
                    cur, at = val, trial
        h *= 0.7
    return cur


def least(f, point, periodic=(False, False, False), n=16):
    """The least of f over a solid given as point(u, v, w), each in 0..1: a
    coarse grid, then the best few refined."""
    grid = [k / float(n) for k in range(n + 1)]
    coarse = sorted((f(point(u, v, w)), (u, v, w))
                    for u in grid for v in grid for w in grid)
    return min(refine(lambda u, v, w: f(point(u, v, w)), s, periodic, n)
               for _v, s in coarse[:6])


def box_point(box):
    x0, x1, y0, y1, z0, z1 = box
    return lambda u, v, w: (x0 + u * (x1 - x0), y0 + v * (y1 - y0),
                            z0 + w * (z1 - z0))


def boxes_cone(aim, boxes):
    """The widest cone, from anywhere on the face, that misses every box."""
    return min(least(lambda p: view_angle(aim, p), box_point(b))
               for b in boxes)


def wheel_reach(z):
    """A caster wheel's reach from its pivot at height z, swivelling: the
    tyre's outer corner at that height, the trail ahead of it."""
    r = P.CASTER_D / 2.0
    half_chord = math.sqrt(max(0.0, r * r - (z - r) ** 2))
    return math.hypot(P.CASTER_TRAIL + half_chord, P.CASTER_W / 2.0)


def caster_solid(whole):
    """The front-left caster's sweep, the sensor on its side: the wheel's
    real swept solid, or with `whole` the full cylinder of its swing to
    CASTER_H, the build's sweep."""
    cx, cy = P.CASTER_F, P.CASTER_YF
    if whole:
        def pt(u, v, w):
            r, t = u * P.CASTER_SWING, 2 * math.pi * v
            return cx + r * math.cos(t), cy + r * math.sin(t), w * P.CASTER_H
    else:
        def pt(u, v, w):
            z = w * P.CASTER_D
            r, t = u * wheel_reach(z), 2 * math.pi * v
            return cx + r * math.cos(t), cy + r * math.sin(t), z
    return pt


def view_sweep_gap(grow=0.0):
    """(the least gap, mm, and the aim) from the view at CLIFF_CONE_MAX, the
    face grown by `grow`, to the casters' whole sweep, over the aims the
    build samples."""
    return min((least(lambda p, a=a: view_gap(a, p, grow=grow),
                      caster_solid(True), (False, True, False)), a)
               for a in P.cliff_view_aims())


def caster_cone(aim, whole):
    return least(lambda p: view_angle(aim, p), caster_solid(whole),
                 (False, True, False))


def band_boxes(back, notch=None):
    """The band's front strip as boxes, its back at X `back`: whole, or with
    a square notch (|Y| inboard, its bottom edge's Z) about each sensor out
    to the strip's end."""
    x0, x1 = back, back + P.BAND_T
    z0, z1 = P.BAND_Z0, P.BAND_Z1
    if notch is None:
        return [(x0, x1, -CY, CY, z0, z1)]
    ya, nz = notch
    out = [(x0, x1, -ya, ya, z0, z1)]
    for sy in (1, -1):
        y_lo, y_hi = sorted((sy * ya, sy * CY))
        out.append((x0, x1, y_lo, y_hi, nz, z1))
    return out


def notch_edge_z(aim, x, grow=0.0, cone=CONE):
    """Where the view's forward edge, from the face's front edge grown by
    `grow`, crosses the plane X = x on the sensor's line: params.band_notch_z
    with the face grown."""
    a = math.radians(aim)
    fx, fz = P.cliff_face(aim)
    ex, ez = fx + (L / 2 + grow) * math.cos(a), fz + (L / 2 + grow) * math.sin(a)
    return ez - (x - ex) / math.tan(math.radians(aim + cone))


def notch_span(grow=0.0, z=P.BAND_Z0, cone=CONE, step=0.05):
    """params.band_notch_span(), the face grown by `grow`: (|Y| inboard,
    |Y| outboard) of the view where it crosses height z inside the band's
    stroke, at every aim the build samples."""
    t = math.tan(math.radians(cone))
    x0, x1 = BAND_IN, P.BASE_XF + P.BAND_OUT
    n = int(round((x1 - x0) / step))
    reach = 0.0
    for aim in P.cliff_view_aims():
        a = math.radians(aim)
        fx, fz = P.cliff_face(aim)
        for k in range(n + 1):
            dx, dz = x0 + (x1 - x0) * k / n - fx, z - fz
            w = dx * math.sin(a) - dz * math.cos(a)
            off = max(abs(dx * math.cos(a) + dz * math.sin(a)) - L / 2, 0.0)
            spread = grow + w * t
            if w > 0 and off <= spread:
                reach = max(reach, math.sqrt(spread ** 2 - off ** 2))
    half = W / 2 + reach
    return P.CLIFF_Y - half, P.CLIFF_Y + half


# ------------------------------------------------ the body and its block

def footprint(aims):
    """The turned body's plan extent over `aims`: X0, X1, Y0, Y1 at +Y."""
    xs = [x for a in aims for x, _z in P.cliff_body_xz(a)]
    return min(xs), max(xs), P.CLIFF_Y - W / 2, P.CLIFF_Y + W / 2


def rect_gap(px, py, box):
    """A point's gap in plan to a box (X0, X1, Y0, Y1)."""
    x0, x1, y0, y1 = box
    return math.hypot(max(x0 - px, 0.0, px - x1), max(y0 - py, 0.0, py - y1))


def sweep_gap(box):
    """A box's least gap in plan to the front-left caster's sweep."""
    return rect_gap(P.CASTER_F, P.CASTER_YF, box) - P.CASTER_SWING


# The block's pad round each screw: its sleeve's pocket and a wall, as the
# build draws it (build/v3/sensors.py).
POCKET_R = (P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.HOLD_M]["d"]
            + 2 * P.SLEEVE_FIT) / 2.0
PAD_R = POCKET_R + P.CLIFF_BLOCK_WALL


def block_front(aim):
    """X of the block's front face: over the body's top front edge, or short
    of it where the block over the body's top would be thinner than
    CLIFF_BLOCK_SKIN."""
    a = math.radians(aim)
    edge = P.CLIFF_X + L / 2 * math.cos(a)
    return min(edge, P.CLIFF_X + (P.DECK_Z - P.CLIFF_Z - P.CLIFF_BLOCK_SKIN)
               / math.tan(a)) if aim > 0 else edge


def block_sweep_gap(aim):
    """The block's least gap in plan to the front-left caster's sweep, and
    what is nearest. The block, Z CLIFF_BLOCK_Z0 up to deck 1, stands within
    the sweep's height, so the plan gap is the gap. Its plan: a capsule
    round its two screws, a box from the front screw forward, and the box
    over the body with its shoulder behind it."""
    cx, cy = P.CASTER_F, P.CASTER_YF
    (xr, yr), (xf, yf) = P.CLIFF_BLOCK_SCREWS
    x_back = P.CLIFF_X - L / 2 * math.cos(math.radians(aim)) \
        - P.CLIFF_BLOCK_SHOULDER
    x_front = block_front(aim)
    y0, y_out = P.CLIFF_BLOCK_Y0, P.CLIFF_Y + W / 2
    ex, ey = xf - xr, yf - yr
    k = max(0.0, min(1.0, ((cx - xr) * ex + (cy - yr) * ey) / (ex * ex + ey * ey)))
    gaps = [(math.hypot(cx - xr - k * ex, cy - yr - k * ey) - PAD_R,
             "the capsule round its screws"),
            (rect_gap(cx, cy, (xf, x_front, y0, yf + PAD_R)),
             "the box from its front screw forward"),
            (rect_gap(cx, cy, (x_back, x_front, y0, y_out)),
             "the shoulder's outboard rear corner")]
    gap, what = min(gaps)
    return gap - P.CASTER_SWING, what


# ------------------------------------------------ stops and pitch

def v_stop(warning_mm, brake=STOP_A, latency=LATENCY):
    """The speed whose stop, after `latency`, ends inside the warning."""
    d = warning_mm / 1000.0
    return brake * (-latency + math.sqrt(latency ** 2 + 2 * d / brake))


def latency_budget(warning_mm, v=CRUISE_CAP, brake=STOP_A):
    """How long, s, the stop path may take from `v` for a stop at `brake` to
    end inside the warning; negative where the braking alone overruns it."""
    return (warning_mm / 1000.0 - v * v / (2 * brake)) / v


def rotate(p, about, deg):
    """(x, z) turned `deg` nose up about a point."""
    d = math.radians(deg)
    x, z = p[0] - about[0], p[1] - about[1]
    return (about[0] + x * math.cos(d) - z * math.sin(d),
            about[1] + x * math.sin(d) + z * math.cos(d))


def raise_by(p, about, dz):
    """The turn, deg nose up, about `about` that raises p by dz."""
    lo, hi = -15.0, 15.0
    rising = rotate(p, about, hi)[1] > rotate(p, about, lo)[1]
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if (rotate(p, about, mid)[1] < p[1] + dz) == rising:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def pitched(aim, about, deg):
    """With the chassis turned `deg` nose up about `about`, (the floor
    spot's X, the range along the axis): the body and its aim turn with it."""
    fx, fz = rotate(P.cliff_face(aim), about, deg)
    a = math.radians(aim + deg)
    return fx + fz * math.tan(a), fz / math.cos(a)


def main():
    print("THE FRONT CLIFF PAIR, from params.py")
    print("-" * 74)
    print("  pivot X %.0f, Y +-%.0f, Z %.0f, %.0f mm under deck 1;"
          % (P.CLIFF_X, P.CLIFF_Y, P.CLIFF_Z, P.DECK_Z - P.CLIFF_Z))
    print("  a %.0f x %.0f x %.0f mm placeholder body below it. Aimable %.0f to %.0f"
          % ((L, W, H) + P.CLIFF_AIM))
    print("  deg forward, drawn at %.0f. The front casters' contact patches stand"
          % P.CLIFF_AIM_SET)
    print("  at X %s with the casters %s,"
          % (" / ".join("%.0f" % x for _n, x in PATCHES),
             " / ".join(n for n, _x in PATCHES)))
    print("  on their ASSUMED %.0f mm trail." % P.CASTER_TRAIL)
    print("  Its view, the CAD's: from anywhere on its %.0f x %.0f face, a cone"
          % (L, W))
    print("  either side of its axis.")

    print("")
    print("1. AIM - where each sensor's axis meets the floor")
    print("-" * 74)
    print("   aim    face X, Z     floor X   warning, mm, the casters    range along")
    print("   deg       mm           mm      trailing sideways leading  the axis mm")
    range0 = P.cliff_face(0.0)[1]
    for a in AIMS:
        fx, fz = P.cliff_face(a)
        fl = P.cliff_floor(a)
        rng = fz / math.cos(math.radians(a))
        print("   %4.1f  %5.1f, %5.1f    %6.1f     %6.1f   %6.1f  %6.1f    %6.1f, %+4.1f %%"
              % ((a, fx, fz, fl) + tuple(fl - x for _n, x in PATCHES)
                 + (rng, 100.0 * (rng / range0 - 1.0))))
    print("  the warning is the floor spot's lead on the contact patch,")
    print("  params.cliff_warning() with the casters trailing; the range is")
    print("  against straight down's.")

    print("")
    print("2. VIEW - the widest cone, either side of the axis, that misses each,")
    print("   from anywhere on the face, deg")
    print("-" * 74)
    print("  0 means something stands straight in front of the face")
    rest = band_boxes(BAND_REST)
    full = band_boxes(BAND_IN)
    springs = (P.SLIDE_UNDER[0], P.SLIDE_UNDER[1], -P.SLIDE_UNDER[3],
               P.SLIDE_UNDER[3], P.SLIDE_UNDER[4], P.SLIDE_UNDER[5])
    placeholder = (P.BUMP_X0, P.BUMP_X1, -P.BUMP_Y, P.BUMP_Y,
                   P.BUMP_Z0, P.BUMP_Z1)
    print("   aim   wheel  sweep  band in,   band at  springs'  placeholder")
    print("   deg   solid  whole  no notch   rest     room      bumper")
    for a in AIMS:
        print("   %4.1f  %5.1f  %5.1f  %6.1f     %5.1f    %5.1f     %5.1f"
              % (a, caster_cone(a, False), caster_cone(a, True),
                 boxes_cone(a, full), boxes_cone(a, rest),
                 boxes_cone(a, [springs]), boxes_cone(a, [placeholder])))
    print("  the wheel solid is the tyre's swept shape to Z %.0f, the whole sweep"
          % P.CASTER_D)
    print("  a cylinder of the %.1f mm swing to Z %.0f, the build's; the band's front"
          % (P.CASTER_SWING, P.CASTER_H))
    print("  strip is |Y| <= %.0f, Z %.0f to %.0f, its back at X %.0f pushed in and %.0f"
          % (CY, P.BAND_Z0, P.BAND_Z1, BAND_IN, BAND_REST))
    print("  at rest; the springs' room and the placeholder as params.py reserves")
    print("  them, before the build cuts each clear of the view.")
    loft = 0.01     # the build's view solids grow the face this much
    gap, gap_aim = view_sweep_gap()
    gap_loft, _a = view_sweep_gap(loft)
    print("  the view at a %.0f deg cone, at the %d aims the build samples across"
          % (CONE, P.CLIFF_VIEW_AIMS))
    print("  %.0f to %.0f deg, stands %.2f mm off the casters' sweep at the least, at"
          % (P.CLIFF_AIM + (gap,)))
    print("  %.1f deg; %.2f with the face grown %.2f mm, as the build's solids are"
          % (gap_aim, gap_loft, loft))
    print("  for their loft.")
    assert gap > 0, "a front cliff sensor's view meets the casters' sweep"
    for a in P.CLIFF_AIM:
        bg, what = block_sweep_gap(a)
        print("  the block, printed for %.0f deg, stands %.2f mm off the sweep in plan,"
              % (a, bg))
        print("  nearest %s." % what)
    print("  the block stands above the wheel's Z %.0f top and sees nothing: its"
          % P.CASTER_D)
    print("  gap is a part's clearance, not a view's.")

    print("")
    print("3. NOTCH - the band's bottom edge in front of each sensor")
    print("-" * 74)
    print("  how high it must stand on the sensor's line for the view's forward")
    print("  edge, from the face's front edge, to pass under the band's back at")
    print("  full stroke, X %.0f (params.band_notch_z), Z mm:" % BAND_IN)
    print("   aim deg   cone 10   cone 12.5   cone 15 deg")
    for a in P.CLIFF_AIM:
        print("   %5.1f     %6.2f    %6.2f      %6.2f"
              % ((a,) + tuple(P.band_notch_z(a, c) for c in (10.0, 12.5, 15.0))))
    nz = P.band_notch_z()
    assert abs(nz - max(P.band_notch_z(a) for a in P.cliff_view_aims())) < 1e-9
    print("  the notch is sized at %.0f deg, the steeper end, for a %.0f deg cone:"
          % (P.CLIFF_AIM[1], CONE))
    print("  Z %.2f." % nz)
    grow = P.CLIFF_VIEW_MARGIN
    # the build reads the room's bottom 0.01 mm inside the band's back
    room_z = max(notch_edge_z(a, BAND_IN + 0.01, grow) for a in P.cliff_view_aims())
    print("  the build cuts the band's room by the view with the face grown %.1f mm"
          % grow)
    print("  (params.CLIFF_VIEW_MARGIN): on the sensor's line, just inside the band's")
    print("  back at full stroke, the room's bottom stands at Z %.2f, %.2f over it."
          % (room_z, room_z - nz))
    span = P.band_notch_span()
    assert all(abs(a - b) < 1e-9 for a, b in zip(span, notch_span()))
    cut = notch_span(grow)
    print("  at the band's bottom edge, Z %.0f, over the whole stroke and every aim"
          % P.BAND_Z0)
    print("  sampled, the view spans |Y| %.1f to %.1f (params.band_notch_span()), and"
          % span)
    print("  with the face grown, %.1f to %.1f: the room is cut from %.1f to the front"
          % (cut[0], cut[1], cut[0]))
    print("  face's end, %.1f, %.1f mm of the strip; past that end the band stands"
          % (CY, CY - cut[0]))
    print("  above deck 1 anyway.")
    notched_in = band_boxes(BAND_IN, (cut[0], room_z))
    notched_rest = band_boxes(BAND_REST, (cut[0], room_z))
    print("  with a square notch to those figures, the widest cone that misses the")
    print("  band, deg:")
    print("   aim deg   pushed in   at rest")
    for a in AIMS[1:]:
        print("   %5.1f     %6.2f      %6.2f"
              % (a, boxes_cone(a, notched_in), boxes_cone(a, notched_rest)))
    steps = [P.CLIFF_AIM[0] + (P.CLIFF_AIM[1] - P.CLIFF_AIM[0]) * k / 20.0
             for k in range(21)]
    worst = min(boxes_cone(a, notched_in) for a in steps)
    print("  at every aim in %.0f to %.0f deg, by 0.25 deg, at least %.2f deg against"
          % (P.CLIFF_AIM + (worst,)))
    print("  params.CLIFF_CONE_MAX %.1f." % CONE)
    assert worst >= CONE - 1e-3, "the notched band stands in the view"

    print("")
    print("4. BODY FIT - the turned body against deck 1 and the casters' sweep")
    print("-" * 74)
    print("   aim deg   top Z   front X   back X   gap to the sweep in plan")
    for a in (0.0, 5.0, 10.0) + AIMS[1:]:
        xs = [x for x, _z in P.cliff_body_xz(a)]
        zs = [z for _x, z in P.cliff_body_xz(a)]
        print("   %5.1f    %6.2f   %6.2f   %6.2f     %5.2f"
              % (a, max(zs), max(xs), min(xs), sweep_gap(footprint([a]))))
    fine = [P.CLIFF_AIM[1] * k / 200.0 for k in range(201)]
    top = max(z for a in fine for _x, z in P.cliff_body_xz(a))
    front = max(x for a in fine for x, _z in P.cliff_body_xz(a))
    print("  over every aim 0 to %.0f deg the body stays under deck 1 (Z %.0f), its"
          % (P.CLIFF_AIM[1], P.DECK_Z))
    print("  top at most Z %.2f, and inside deck 1's edge (X %.0f), its front at most"
          % (top, P.BASE_XF))
    print("  X %.2f; its plan footprint over them clears the sweep by %.2f mm."
          % (front, sweep_gap(footprint(fine))))
    assert top < P.DECK_Z and front < P.BASE_XF, "the turned body leaves deck 1"

    print("")
    print("5. THE REAR PAIR - the same function, aimed backward, from the room")
    print("-" * 74)
    print("  pivot X %.0f, Y +-%.0f, Z %.0f (reserved, no sensor selected); the drive"
          % (P.REAR_CLIFF_X, P.REAR_CLIFF_Y, P.REAR_CLIFF_Z))
    print("  tyres' contact at X %.0f." % P.REAR_SUPPORT_X)
    for a in P.CLIFF_AIM:
        fl = P.cliff_floor(a, P.REAR_CLIFF_X, P.REAR_CLIFF_Z, back=True)
        print("   aim %4.1f deg backward: floor X %6.1f, %5.1f mm behind the contact"
              % (a, fl, P.REAR_SUPPORT_X - fl))

    print("")
    print("6. STOPPING - arithmetic, NOT a safe speed")
    print("-" * 74)
    print("  params.SIM_STOP_A, %.2f m/s2, is the hardest the sim's tyres stop the"
          % STOP_A)
    print("  drawn v3 from %.1f m/s, at an ASSUMED tyre grip of %.1f (params.SIM_GRIP):"
          % (P.TARGET_MS, P.SIM_GRIP))
    print("  a sim, not a measured stop. The speed whose stop at it, after an")
    print("  ASSUMED %.0f ms (params.TOF_LATENCY), ends inside the warning, m/s:"
          % (LATENCY * 1000))
    print("   aim    the casters trailing   sideways          leading")
    print("   deg    warning mm   m/s       warning   m/s     warning   m/s")
    for a in AIMS[1:]:
        fl = P.cliff_floor(a)
        print("   %4.1f    %6.1f      %4.2f      %6.1f    %4.2f    %6.1f    %4.2f"
              % ((a,) + tuple(v for _n, x in PATCHES
                              for v in (fl - x, v_stop(fl - x)))))
    lever = P.FRONT_SUPPORT_X - P.CG_X_MM
    base = P.FRONT_SUPPORT_X - P.AXLE_X
    grip_a = P.SIM_GRIP * G * lever / (base + P.SIM_GRIP * P.CG_MM)
    assert STOP_A <= grip_a
    print("  the rear tyres brake alone: at that grip they stop the modelled robot")
    print("  at no more than %.2f m/s2, its CG %.1f mm behind the front patches and"
          % (grip_a, lever))
    print("  %.1f up, %.0f from them to the axle, so no harder stop is set against"
          % (P.CG_MM, base))
    print("  the warning. None of it is a speed limit: the %.2f m/s cruise cap"
          % CRUISE_CAP)
    print("  (decisions.CRUISE_CAP_MS) stands until stops are measured.")

    print("")
    print("7. MISSED - what the axis does not show")
    print("-" * 74)
    fl = P.cliff_floor(P.CLIFF_AIM_SET)
    lead = fl - P.FRONT_SUPPORT_X
    dy = P.CASTER_YF - P.CLIFF_Y
    zero = math.degrees(math.atan(lead / dy))
    print("  an edge met obliquely, at alpha off square: the sensor on the side it")
    print("  reaches first sees it, and the caster outboard of it, %.0f mm further"
          % dy)
    print("  out, meets it %.0f x tan(alpha) sooner: the lead, at %.0f deg, trailing,"
          % (dy, P.CLIFF_AIM_SET))
    print("  is %.1f - %.0f tan(alpha), mm:" % (lead, dy))
    cases = [("square, trailing", lead), ("square, sideways", fl - PATCHES[1][1]),
             ("square, leading", fl - PATCHES[2][1])]
    for alpha in (15.0, 30.0, 45.0, 60.0):
        oblique = lead - dy * math.tan(math.radians(alpha))
        print("   alpha %4.1f deg  %6.1f" % (alpha, oblique))
        cases.append(("oblique %.0f deg, trailing" % alpha, oblique))
    print("  none left past %.1f deg." % zero)
    a = math.radians(P.CLIFF_AIM_SET)
    fx, fz = P.cliff_face(P.CLIFF_AIM_SET)
    rear_c = fx + fz * math.tan(a - math.radians(CONE))
    ex = fx - L / 2 * math.cos(a)
    ez = fz - L / 2 * math.sin(a)
    rear_e = ex + ez * math.tan(a - math.radians(CONE))
    print("  the spot's trailing edge: a sensor may not report the drop until its")
    print("  spot has crossed it. The %.0f deg cone's rear edge, at %.0f deg aim, meets"
          % (CONE, P.CLIFF_AIM_SET))
    print("  the floor at X %.1f from the face's centre, %.1f mm ahead of the trailing"
          % (rear_c, rear_c - P.FRONT_SUPPORT_X))
    print("  patch, and at X %.1f, %.1f, from its rear edge, where the optics may"
          % (rear_e, rear_e - P.FRONT_SUPPORT_X))
    print("  stand.")
    cases += [("trailing edge, from the face's centre", rear_c - P.FRONT_SUPPORT_X),
              ("trailing edge, from its rear edge", rear_e - P.FRONT_SUPPORT_X)]
    braking = 1000.0 * CRUISE_CAP ** 2 / (2 * STOP_A)
    print("  each case's lead, the speed a stop at SIM_STOP_A after %.0f ms ends"
          % (LATENCY * 1000))
    print("  inside it from, and the latency budget at the %.2f m/s cap, whose stop"
          % CRUISE_CAP)
    print("  at SIM_STOP_A takes %.1f mm itself; a sim's stop, NOT a safe speed:"
          % braking)
    print("   case                                    lead mm   m/s   budget ms")
    for name, d in cases:
        budget = latency_budget(d)
        print("   %-38s  %6.1f    %4.2f   %s"
              % (name, d, v_stop(d), "%5.0f" % (1000 * budget) if budget >= 0
                 else " none, %.1f mm short" % (braking - d)))
    print("  'none': from the cap, the braking alone overruns that lead.")
    print("  the front pair does not cover spinning on the spot or reversing: both")
    print("  look forward from the front edge. Spinning, the casters and the band's")
    print("  corners swing out sideways past where they look; reversing, the drive")
    print("  tyres lead, and the rear pair's room (section 5) holds no sensor.")

    print("")
    print("8. COSTS - what aiming forward gives up")
    print("-" * 74)
    print("  the floor return comes back %.0f to %.0f deg off the floor's normal, so a"
          % P.CLIFF_AIM)
    print("  shiny or dark floor is a bench test for the sensor chosen; the range")
    print("  along the axis is longer (section 1).")
    span_x = P.FRONT_SUPPORT_X - P.AXLE_X
    tilt = max(math.degrees(math.atan(dz / span_x)) for _n, dz in P.SLOT_SETTINGS)
    print("  the axle's slot, +-%.0f mm, tilts the chassis +-%.2f deg about the front"
          % (max(dz for _n, dz in P.SLOT_SETTINGS), tilt))
    print("  contact patch, and the floor spot moves with it:")
    patch = (P.FRONT_SUPPORT_X, 0.0)
    for a in AIMS:
        up = pitched(a, patch, tilt)[0] - P.cliff_floor(a)
        down = pitched(a, patch, -tilt)[0] - P.cliff_floor(a)
        print("   aim %4.1f deg  %+5.2f mm at the top of the slot, %+5.2f at the bottom"
              % (a, up, down))
    caster_axle = (P.FRONT_SUPPORT_X, P.CASTER_D / 2.0)
    drive_axle = (P.AXLE_X, P.AXLE_Z)
    nose_up = raise_by(caster_axle, drive_axle, PROTECTOR)
    nose_down = raise_by(drive_axle, caster_axle, PROTECTOR)
    print("  the %.0f mm cable protector (params.STEP_MM, ADR-0031), a wheel on its"
          % PROTECTOR)
    print("  top, lifts that wheel's axle by its height:")
    print("  under the casters the chassis turns %+.2f deg about the drive axle,"
          % nose_up)
    print("  under the tyres %+.2f deg about the casters' axles. The range along the"
          % nose_down)
    print("  axis and the floor spot then move, mm:")
    print("   aim deg   under the casters        under the tyres")
    for a in AIMS[1:]:
        x0, r0 = P.cliff_floor(a), P.cliff_face(a)[1] / math.cos(math.radians(a))
        xc, rc = pitched(a, drive_axle, nose_up)
        xt, rt = pitched(a, caster_axle, nose_down)
        print("   %5.1f     range %+5.1f, spot %+5.1f   range %+5.1f, spot %+5.1f"
              % (a, rc - r0, xc - x0, rt - r0, xt - x0))
    xc, rc = pitched(P.CLIFF_AIM_SET, drive_axle, nose_up)
    r0 = P.cliff_face(P.CLIFF_AIM_SET)[1] / math.cos(math.radians(P.CLIFF_AIM_SET))
    drop = (rc - r0) * math.cos(math.radians(P.CLIFF_AIM_SET))
    print("  a drop d on a flat floor lengthens the range by d / cos(aim), so at")
    print("  %.0f deg the casters on the protector read as a %.1f mm drop: a cliff"
          % (P.CLIFF_AIM_SET, drop))
    print("  threshold under %+.1f mm over the floor's range stops the robot on the"
          % (rc - r0))
    print("  protector, and one over it misses a drop shallower than %.1f mm. Under"
          % drop)
    print("  the tyres the range shortens: it reads as a rise, not a cliff. Pitch")
    print("  while braking is not computed.")

    print("")
    print("9. CANDIDATES - vendors' figures against this mount, none tested")
    print("-" * 74)
    far = P.CLIFF_AIM[1]
    need = P.cliff_face(far)[1] / math.cos(math.radians(far))
    need_up = pitched(far, drive_axle, raise_by(caster_axle, drive_axle,
                                                PROTECTOR))[1]
    print("  each against the %.0f deg cone either side of its axis, the %.1f mm"
          % (CONE, need))
    print("  range along the axis at %.0f deg (%.1f with the casters on the"
          % (far, need_up))
    print("  protector), the %.0f x %.0f x %.0f mm placeholder body, and the ASSUMED"
          % (L, W, H))
    print("  %.0f ms latency:" % (LATENCY * 1000))
    for name, fov, reach, body, timing in CANDIDATES:
        notes = []
        if fov:
            notes.append("field of view %.0f deg, %.1f either side: %s"
                         % (fov, fov / 2, "inside the cone" if fov / 2 <= CONE
                            else "WIDER than the cone"))
        notes.append("given to %.0f mm: %s" % (
            reach, "past the range, on the protector too" if reach >= need_up
            else "past the range, SHORT on the protector" if reach >= need
            else "SHORT of the range"))
        if body:
            fits = all(b <= p for b, p in zip(sorted(body), sorted((L, W, H))))
            notes.append("its body %.1f x %.1f x %.1f mm %s the placeholder"
                         % (body + ("fits" if fits else "fits no way round",)))
        if timing:
            notes.append("ranging %.0f ms at the least, %.0f by default, against"
                         " the %.0f" % (timing + (LATENCY * 1000,)))
        print("   %-13s %s" % (name, notes[0]))
        for n in notes[1:]:
            print("   %-13s %s" % ("", n))


if __name__ == "__main__":
    main()
