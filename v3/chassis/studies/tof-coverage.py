"""Is a front and a rear VL53L5CX enough, and where do they have to look?

The owner's plan, 2026-09-23: two wide-view multizone ToF sensors, front and
rear, in place of the six-sensor ring the model carried. This asks what the
two see and what they cannot:

  1. VERTICAL   at TOF_Z, how far out the floor enters the view, how far out
                the top edge reaches the LiDAR plane, and so from what
                distance the whole band between them is seen, for tilts from
                0 to 20 deg. It picks the tilt.
  2. PLAN       the two against the old six, how far out the front view spans
                the whole 500 mm lane, and the part of the on-the-spot turning
                sweep that neither sensor sees.
  3. SELF-VIEW  whether a sensor sees the casters' sweep or the drive tyres
                on its side, the bumper band's room, a cliff pair, or the
                edges of its own window.

Standalone: imports no CAD, builds nothing. It reads params.py and
vendor_specs.py, and takes the stem proposal, the outline and the turning
circle from base-envelope.py rather than restating them.
"""

import importlib.util
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import vendor_specs as V

_spec = importlib.util.spec_from_file_location(
    "base_envelope", paths.study("base-envelope.py"))
be = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(be)

# THE PAGE GIVES A DIAGONAL, NOT A SIDE. A square field's side lies between
# two readings of its diagonal: angles added in quadrature, d / sqrt 2, and a
# flat square, 2 atan(tan(d / 2) / sqrt 2). ST says 65 and the listing 63, so
# the side is bracketed four ways. Coverage takes the NARROWEST, because a
# narrow view sees less; self-view and the window take the WIDEST, because a
# wide view is the one that catches the robot.
def side_half(diag_deg, flat):
    """Half of one side of a square field, radians, from its diagonal."""
    h = math.radians(diag_deg / 2.0)
    return math.atan(math.tan(h) / math.sqrt(2.0)) if flat else h / math.sqrt(2.0)


DIAGS = (V.TOF_LISTING_FOV_DIAG_DEG, V.TOF_FOV_DIAG_DEG)
NARROW = min(side_half(d, f) for d in DIAGS for f in (False, True))
WIDE = max(side_half(d, f) for d in DIAGS for f in (False, True))

TILTS = range(0, 21)
LANE_Y = P.BASE_Y                        # half of the 500 mm lane
SWEEP_R = be.turning_circle(be.TODAY) / 2.0     # about the drive axle

# The ring build-layout.py drew until 2026-09-23, kept as the thing the two
# are compared with - taken as the same sensor, at the same face set-back and
# tilt, so that only the count differs. Its rear sensor stands where the
# model's does, on v3's rear face (ADR-0030).
OLD_RING = [("F", 299.0, 0.0, 0.0), ("FL", 252.0, 202.0, 45.0),
            ("FR", 252.0, -202.0, -45.0), ("L", 30.0, 249.0, 90.0),
            ("R", 30.0, -249.0, -90.0)] + [
                s for s in P.TOF_RING if s[0] == "B"]


def station(tag):
    """A sensor of the model's own ring, by its tag."""
    found = [s for s in P.TOF_RING if s[0] == tag]
    assert len(found) == 1, "params.TOF_RING has no single %s" % tag
    return found[0]


TWO = [station("F"), station("B")]


def axes(bearing, tilt):
    """The view's forward, lateral and up unit vectors."""
    b, t = math.radians(bearing), math.radians(tilt)
    return ((math.cos(t) * math.cos(b), math.cos(t) * math.sin(b), -math.sin(t)),
            (-math.sin(b), math.cos(b), 0.0),
            (math.sin(t) * math.cos(b), math.sin(t) * math.sin(b), math.cos(t)))


def face(px, py, bearing):
    """The sensor's face centre, TOF_FACE_IN inboard of its ring station."""
    b = math.radians(bearing)
    return (px - P.TOF_FACE_IN * math.cos(b), py - P.TOF_FACE_IN * math.sin(b),
            P.TOF_Z)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def setback(origin, bearing):
    """How far the skirt's outer face is ahead of the sensor's face."""
    b = math.radians(bearing)
    s = 0.0
    while be.clearance(origin[0] + s * math.cos(b), origin[1] + s * math.sin(b)) > 0:
        s += 0.01
    return s


def excess(point, origin, ax, half):
    """Degrees by which a point lies outside a square view; <= 0 is inside."""
    d = [p - o for p, o in zip(point, origin)]
    f = dot(d, ax[0])
    if f <= 1e-9:
        return 90.0
    return math.degrees(max(math.atan(abs(dot(d, ax[1])) / f),
                            math.atan(abs(dot(d, ax[2])) / f)) - half)


def column(x, y, origin, ax, half):
    """The heights of a vertical line at (x, y) that the view holds, or None.

    Every condition of a square view is linear in z along a vertical line, so
    the answer is an exact interval rather than a sample.
    """
    T = math.tan(half)
    dx, dy = x - origin[0], y - origin[1]
    fwd, lat, up = ax
    a = fwd[0] * dx + fwd[1] * dy - fwd[2] * origin[2]
    u0 = up[0] * dx + up[1] * dy - up[2] * origin[2]
    lo, hi = -1e9, 1e9
    for c0, c1 in ((abs(lat[0] * dx + lat[1] * dy) / T - a + 1e-9, -fwd[2]),
                   (u0 - T * a, up[2] - T * fwd[2]),
                   (-u0 - T * a, -up[2] - T * fwd[2])):
        if abs(c1) < 1e-12:
            if c0 > 0:
                return None
        elif c1 > 0:
            hi = min(hi, -c0 / c1)
        else:
            lo = max(lo, -c0 / c1)
    lo, hi = max(lo, 0.0), min(hi, P.SCAN_Z)
    return (lo, hi) if lo <= hi else None


def aperture(origin, ax):
    """The four corners of the sensor module's face."""
    w, h = V.TOF_MODULE_MM[0] / 2.0, V.TOF_MODULE_MM[1] / 2.0
    return [tuple(o + sl * w * l + su * h * u
                  for o, l, u in zip(origin, ax[1], ax[2]))
            for sl in (-1, 1) for su in (-1, 1)]


def box_skin(x0, x1, y0, y1, z0, z1, step=2.0):
    """Points on a box's six faces."""
    def span(a, b):
        n = max(int((b - a) / step), 1)
        return [a + (b - a) * i / n for i in range(n + 1)]
    xs, ys, zs = span(x0, x1), span(y0, y1), span(z0, z1)
    pts = [(x, y, z) for x in (x0, x1) for y in ys for z in zs]
    pts += [(x, y, z) for y in (y0, y1) for x in xs for z in zs]
    pts += [(x, y, z) for z in (z0, z1) for x in xs for y in ys]
    return pts


def sweep_skin(cx, cy, step=2.0):
    """A caster's swept volume, taken whole: a cylinder of the wheel's swing
    radius from the floor to deck 1's underside, which holds the fork too."""
    r, top = P.CASTER_SWING, P.CASTER_H
    n = int(2 * math.pi * r / step)
    pts = [(cx + r * math.cos(2 * math.pi * i / n),
            cy + r * math.sin(2 * math.pi * i / n), k * step)
           for i in range(n) for k in range(int(top / step) + 1)]
    for rr in [r * j / 12.0 for j in range(12)]:
        m = max(int(2 * math.pi * rr / step), 1)
        pts += [(cx + rr * math.cos(2 * math.pi * i / m),
                 cy + rr * math.sin(2 * math.pi * i / m), z)
                for i in range(m) for z in (0.0, top)]
    return pts


def band_skin(step=2.0):
    """The bumper band's reserved room, the volume it sweeps along its
    stroke: across the front from BAND_Z0, round each front corner to
    BAND_WRAP above deck 1, both up to BAND_Z1 (ADR-0034)."""
    cx, cy = P.BASE_XF - P.CORNER_RF, P.BASE_Y - P.CORNER_RF
    x_in, x_rest = P.BASE_XF + P.BAND_TOL, P.BASE_XF + P.BAND_OUT
    pts = box_skin(x_in, x_rest, -cy, cy, P.BAND_Z0, P.BAND_Z1, step)
    z0 = P.DECK_Z + P.DECK_T
    zs = [z0 + (P.BAND_Z1 - z0) * k / 4.0 for k in range(5)]
    back = P.CORNER_RF + P.BAND_TOL + P.BUMP_TRAVEL     # its back at rest
    for k in range(int(P.BAND_WRAP) + 1):
        p = math.radians(P.BAND_WRAP * k / int(P.BAND_WRAP))
        for r in (back, P.CORNER_RF + P.BAND_OUT):
            for s in (0.0, P.BUMP_TRAVEL / 2.0, P.BUMP_TRAVEL):
                x, y = cx + r * math.cos(p) - s, cy + r * math.sin(p)
                pts += [(x, sy * y, z) for sy in (1, -1) for z in zs]
    return pts


def cliff_skin(y, aim, step=1.0):
    """Points on a front cliff body centred on Y `y`, hung from its pivot and
    turned `aim` deg forward: params.cliff_body_xz()'s section run across Y.
    Each point of the unturned box is carried to the turned section by where
    it sits between the section's top rear corner and its top front and face
    rear ones."""
    l, w, h = P.CLIFF_L, P.CLIFF_W, P.CLIFF_H
    (x0, z0), (x1, z1), _face_front, (x3, z3) = P.cliff_body_xz(aim)
    out = []
    for u, v, t in box_skin(-l / 2, l / 2, -w / 2, w / 2, -h, 0.0, step):
        s, d = (u + l / 2) / l, -t / h
        out.append((x0 + s * (x1 - x0) + d * (x3 - x0), y + v,
                    z0 + s * (z1 - z0) + d * (z3 - z0)))
    return out


def clearance_deg(points, origin, ax):
    """How far outside the wide view the nearest point is, from any corner
    of the module."""
    return min(excess(p, o, ax, WIDE) for o in aperture(origin, ax)
               for p in points)


def window_need(origin, ax, bearing, s):
    """The opening the wide view needs at the skirt's outer face: the half
    width, and the top and bottom about TOF_Z."""
    b = math.radians(bearing)
    along = (math.cos(b), math.sin(b), 0.0)
    T = math.tan(WIDE)
    lat, zs = [], []
    for o in aperture(origin, ax):
        for p in (-T, T):
            for q in (-T, T):
                d = tuple(f + p * l + q * u for f, l, u in zip(*ax))
                lam = (s - dot([a - c for a, c in zip(o, origin)], along)) / dot(d, along)
                hit = [a + lam * c for a, c in zip(o, d)]
                lat.append(abs(dot([a - c for a, c in zip(hit, origin)], ax[1])))
                zs.append(hit[2] - P.TOF_Z)
    return max(lat), max(zs), min(zs)


def sweep_cover(ring, tilt):
    """Of the turning sweep outside the base: the share each ring sees at some
    height below SCAN_Z, and the share it sees whole, floor to SCAN_Z."""
    views = [(face(px, py, b), axes(b, tilt)) for _t, px, py, b in ring]
    n = some = whole = 0
    step = 5.0
    k = int(SWEEP_R / step) + 1
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            dx, y = i * step, j * step          # from the drive axle
            x = P.AXLE_X + dx
            if math.hypot(dx, y) > SWEEP_R or be.clearance(x, y) >= 0:
                continue
            n += 1
            spans = [column(x, y, o, ax, NARROW) for o, ax in views]
            if any(spans):
                some += 1
            if any(s and s[0] <= 0.0 and s[1] >= P.SCAN_Z for s in spans):
                whole += 1
    return n * step * step, some / float(n), whole / float(n)


def rim(bearing):
    """The turning sweep's rim at a bearing from the drive axle, degrees."""
    b = math.radians(bearing)
    return P.AXLE_X + SWEEP_R * math.cos(b), SWEEP_R * math.sin(b)


def sweep_reach():
    """How far beyond the skirt the turning sweep reaches, at most."""
    return max(-be.clearance(*rim(a / 10.0)) for a in range(3600))


def sweep_reach_bearing():
    """The bearing from the drive axle, degrees, at which it reaches that far."""
    return max(range(3600), key=lambda a: -be.clearance(*rim(a / 10.0))) / 10.0


def unseen_bearings(ring, tilt):
    """Whole degrees of the sweep's rim that no sensor sees at any height."""
    views = [(face(px, py, b), axes(b, tilt)) for _t, px, py, b in ring]
    return [a for a in range(360)
            if not any(column(*rim(a), o, ax, NARROW) for o, ax in views)]


def runs(degrees):
    """Consecutive whole degrees, wrapped at 360, as (first, last) pairs."""
    if not degrees:
        return []
    out, start, prev = [], degrees[0], degrees[0]
    for a in degrees[1:]:
        if a != prev + 1:
            out.append((start, prev))
            start = a
        prev = a
    out.append((start, prev))
    if len(out) > 1 and out[0][0] == 0 and out[-1][1] == 359:
        out = [(out[-1][0], out[0][1])] + out[1:-1]
    return out


def main():
    print("EVIDENCE - two web pages read 2026-09-23, and neither is the datasheet")
    print("-" * 74)
    print("  ST's page: %.0f deg diagonal square field, %d or %d zones, %.0f Hz"
          % (V.TOF_FOV_DIAG_DEG, V.TOF_ZONES[0], V.TOF_ZONES[1],
             V.TOF_RATE_MAX_HZ))
    print("    capability in a mode it does not name, up to %.0f mm, %.0f nm, a"
          % (V.TOF_RANGE_MAX_MM, V.TOF_EMITTER_NM))
    print("    %.1f x %.1f x %.1f mm module, AVDD %.1f or %.1f V with IOVDD down"
          % (V.TOF_MODULE_MM + V.TOF_AVDD_V))
    print("    to %.1f V, and immune to cover-glass crosstalk beyond %.0f mm."
          % (V.TOF_IOVDD_V, V.TOF_XTALK_FREE_MM))
    print("  the listing, RBD-3100: %.0f deg diagonal, up to %.0f Hz, %.1f to %.1f V,"
          % ((V.TOF_LISTING_FOV_DIAG_DEG, V.TOF_LISTING_RATE_HZ)
             + V.TOF_LISTING_V))
    print("    %s. No board size and no mounting." % V.TOF_LISTING_BUS)
    print("  one side of the square field, from each diagonal:")
    for d in DIAGS:
        print("    %.0f deg diagonal: %.1f deg in quadrature, %.1f deg as a flat square"
              % (d, 2 * math.degrees(side_half(d, False)),
                 2 * math.degrees(side_half(d, True))))
    print("  coverage below uses %.1f deg, self-view and the window %.1f deg."
          % (2 * math.degrees(NARROW), 2 * math.degrees(WIDE)))
    with open(paths.VENDOR_ENVELOPES) as f:
        step_mm = json.load(f)["parts"]["tof-vl53l5cx.step"]["mm"]
    body = (P.TOF_BODY_L, P.TOF_BODY_W, P.TOF_BODY_H)
    print("  the model's body %.2f x %.2f x %.2f mm %s the filed STEP's %s mm."
          % (body + ("is" if sorted(body) == sorted(step_mm) else "is NOT",
                     " x ".join("%.2f" % v for v in step_mm))))

    fwd_tag = station("F")
    o = face(*fwd_tag[1:])
    s_front = setback(o, fwd_tag[3])
    rise = P.SCAN_Z - P.TOF_Z

    print("")
    print("1. VERTICAL - the centre of the view, at Z %.0f, facing the floor"
          % P.TOF_Z)
    print("-" * 74)
    print("  distances in mm ahead of the skirt, which is %.1f mm ahead of the"
          % s_front)
    print("  sensor's face; the %.1f deg view" % (2 * math.degrees(NARROW)))
    print("   tilt   floor from   top reaches Z %.0f   whole band beyond"
          % P.SCAN_Z)
    rows = []
    for t in TILTS:
        tr = math.radians(t)
        floor = P.TOF_Z / math.tan(tr + NARROW) - s_front
        top = (rise / math.tan(NARROW - tr) - s_front if NARROW > tr
               else float("inf"))
        rows.append((max(floor, top), t, floor, top))
        print("   %4d   %10.0f   %18s   %17.0f"
              % (t, floor, "%.0f" % top if top < 1e8 else "never",
                 max(floor, top)))
    band, best, _f, _t = min(rows)
    print("  the least is at %d deg: the whole band from %.0f mm."
          % (best, band))
    chosen = [r for r in rows if r[1] == P.TOF_TILT]
    if best == P.TOF_TILT:
        print("  params.TOF_TILT is %.0f deg, that tilt." % P.TOF_TILT)
    else:
        print("  !! params.TOF_TILT is %.0f deg, which gives %.0f mm; this picks %d"
              % (P.TOF_TILT, chosen[0][0] if chosen else float("nan"), best))
    tr = math.radians(P.TOF_TILT)
    wide_band = max(P.TOF_Z / math.tan(tr + WIDE),
                    rise / math.tan(WIDE - tr)) - s_front
    print("  the %.1f deg view at the same tilt sees it from %.0f mm."
          % (2 * math.degrees(WIDE), wide_band))

    print("")
    print("2. PLAN - the two against the old six, at %.0f deg" % P.TOF_TILT)
    print("-" * 74)
    ax = axes(fwd_tag[3], P.TOF_TILT)
    along = ax[0][0], ax[0][1]
    flat = math.hypot(*along)
    lane_mid = lane_band = None
    for mm in range(1, 5000):
        x = o[0] + (s_front + mm) * along[0] / flat
        edge = [column(x, sy * LANE_Y, o, ax, NARROW) for sy in (1, -1)]
        if lane_mid is None and all(e and e[0] <= P.TOF_Z <= e[1] for e in edge):
            lane_mid = mm
        if all(e and e[0] <= 0.0 and e[1] >= P.SCAN_Z for e in edge):
            lane_band = mm
            break
    print("  the front view spans the whole %.0f mm lane at the sensor's own"
          % (2 * LANE_Y))
    print("  height from %d mm ahead of the skirt, and floor to Z %.0f across it"
          % (lane_mid, P.SCAN_Z))
    print("  from %d mm." % lane_band)
    area, some2, whole2 = sweep_cover(TWO, P.TOF_TILT)
    _a, some6, whole6 = sweep_cover(OLD_RING, P.TOF_TILT)
    print("  the on-the-spot turning sweep, %.0f mm across, leaves %.0f cm2"
          % (2 * SWEEP_R, area / 100.0))
    print("  outside the base. Below Z %.0f:" % P.SCAN_Z)
    print("    %-30s %6s %6s" % ("share of it seen", "two", "six"))
    print("    %-30s %5.1f%% %5.1f%%" % ("at some height", 100 * some2, 100 * some6))
    print("    %-30s %5.1f%% %5.1f%%" % ("whole, floor to Z %.0f" % P.SCAN_Z,
                                         100 * whole2, 100 * whole6))
    reach = sweep_reach()
    if reach < wide_band:
        print("  it reaches at most %.0f mm beyond the skirt, and even the wide"
              % reach)
        print("  view sees the whole band only from %.0f, so no sensor like these"
              % wide_band)
        print("  at Z %.0f on the skirt sees any of it whole, however many there"
              % P.TOF_Z)
        print("  are.")
    else:
        at = sweep_reach_bearing()
        print("  it reaches at most %.0f mm beyond the skirt, at %.0f deg - %s -"
              % (reach, at, "behind the rear face" if math.cos(math.radians(at)) < 0
                 else "ahead of the front face"))
        print("  and past %.0f mm even the wide view sees the whole band, so only"
              % wide_band)
        print("  that far rim is seen whole, never the sides.")
    for label, ring in (("two", TWO), ("six", OLD_RING)):
        gaps = runs(unseen_bearings(ring, P.TOF_TILT))
        print("  its rim, seen at no height by the %s: %s deg" % (
            label, ", ".join("%d..%d" % g for g in gaps) if gaps else "none"))
    print("  bearings from the drive axle, 0 ahead and 90 to the left.")

    print("")
    print("3. SELF-VIEW - the %.1f deg view, from each corner of the module"
          % (2 * math.degrees(WIDE)))
    print("-" * 74)
    print("  degrees outside the view; zero or less means the sensor sees it")
    worst = 90.0
    for tag, sign in (("F", 1), ("B", -1)):
        _t, px, py, b = station(tag)
        o = face(px, py, b)
        ax = axes(b, P.TOF_TILT)
        # the casters on the sensor's own side of the mast's axis
        pivots = tuple(("its casters", x, y) for _name, x, y in P.CASTER_PAIRS
                       if sign * x > 0)
        items = []
        for label, cx, cy in pivots:
            pts = sweep_skin(cx, cy) + sweep_skin(cx, -cy)
            items.append((label, clearance_deg(pts, o, ax)))
        if sign * P.AXLE_X > 0:
            items.append(("the drive tyres", clearance_deg(
                [q for sy in (1, -1) for q in box_skin(
                    P.AXLE_X - P.TYRE_D / 2, P.AXLE_X + P.TYRE_D / 2,
                    sy * P.TRACK / 2 - P.TYRE_W / 2,
                    sy * P.TRACK / 2 + P.TYRE_W / 2, 0.0, P.TYRE_D)],
                o, ax)))
        if sign > 0:
            items.append(("the bumper band's room",
                          clearance_deg(band_skin(), o, ax)))
            items.append(("the cliff pair at %.0f deg" % P.CLIFF_AIM_SET,
                          clearance_deg(
                              [q for sy in (1, -1) for q in cliff_skin(
                                  sy * P.CLIFF_Y, P.CLIFF_AIM_SET)],
                              o, ax)))
        else:
            room = P.REAR_CLIFF_ROOM
            items.append(("the rear cliff room", clearance_deg(
                [q for sy in (1, -1) for q in box_skin(
                    P.REAR_CLIFF_X - room[0] / 2, P.REAR_CLIFF_X + room[0] / 2,
                    sy * P.REAR_CLIFF_Y - room[1] / 2,
                    sy * P.REAR_CLIFF_Y + room[1] / 2,
                    P.DECK_Z - room[2], P.DECK_Z)], o, ax)))
        for label, c in items:
            worst = min(worst, c)
            print("  %s  %-28s %6.1f deg%s"
                  % (tag, label, c, "  !! IT SEES IT" if c <= 0 else ""))
        if sign > 0:
            near = min(band_skin(), key=lambda q: min(
                excess(q, c, ax, WIDE) for c in aperture(o, ax)))
            print("     the band's room: across the front from Z %.0f, round each"
                  % P.BAND_Z0)
            print("     corner above deck 1 from Z %.0f, both to Z %.0f; nearest the"
                  % (P.DECK_Z + P.DECK_T, P.BAND_Z1))
            edge = (near[0] == P.BASE_XF + P.BAND_OUT and near[2] == P.BAND_Z1)
            print("     view at X %.0f, Z %.0f%s" % (near[0], near[2],
                  ", its top front edge at rest" if edge else ""))
    print("  the window each needs at the skirt's outer face, from the module:")
    tight = 1e9
    for tag in ("F", "B"):
        _t, px, py, b = station(tag)
        o = face(px, py, b)
        s = setback(o, b)
        half_w, top, bottom = window_need(o, axes(b, P.TOF_TILT), b, s)
        spare = (P.TOF_WIN_W / 2 - half_w, P.TOF_WIN_H / 2 - top,
                 P.TOF_WIN_H / 2 + bottom)
        tight = min(tight, min(spare))
        print("    %s  %.1f mm out: %.1f wide, Z %+.1f to %+.1f about TOF_Z;"
              % (tag, s, 2 * half_w, bottom, top))
        print("       the %.0f x %.0f window leaves %.1f each side, %.1f above,"
              " %.1f below"
              % (P.TOF_WIN_W, P.TOF_WIN_H, spare[0], spare[1], spare[2]))
    print("  -> %s" % ("neither sensor sees the robot, and both windows pass"
                       " the view" if worst > 0 and tight > 0 else
                       "!! TWO SENSORS DO NOT WORK AS DRAWN"))
    if worst > 0 and tight > 0:
        print("     so each still sees its band, floor to Z %.0f, from %.0f mm out;"
              % (P.SCAN_Z, chosen[0][0]))
        print("     the band's room wrapped %.0f deg round each corner, at rest and"
              % P.BAND_WRAP)
        print("     pushed in, included.")

    print("")
    print("WHAT THIS DOES NOT COVER")
    print("-" * 74)
    for line in (
            "the sides below the LiDAR plane during a turn. Section 2 is the "
            "size of that gap, not a way to close it.",
            "the rear has no bumper and no cliff sensor, so reversing rests "
            "on the rear ToF and the LiDAR alone.",
            "seeing the floor is not cliff detection. Whether the lower zone "
            "rows can tell a drop from a dark floor is unvalidated, so the "
            "cliff pair stays.",
            "frame rate is reported, not turned into a speed: the page gives "
            "%.0f Hz in a mode it does not name, and the rate in each zone "
            "mode is in the datasheet, which is not filed." % V.TOF_RATE_MAX_HZ,
            "a cover over the window, and crosstalk from its edges or its "
            "glass inside %.0f mm - both are bench tests."
            % V.TOF_XTALK_FREE_MM,
            "black, thin and shiny targets, and the floor's own return at "
            "this tilt."):
        words, row = line.split(), "  -"
        for w in words:
            if len(row) + len(w) + 1 > 72:
                print(row)
                row = "   "
            row += " " + w
        print(row)


if __name__ == "__main__":
    main()
