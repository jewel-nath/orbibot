"""Where can the front casters go, and what does each position cost?

v3 stands on its drive tyres at the rear and two swivel casters in front
(ADR-0030), so with the drive axle fixed at params.AXLE_X four things move
together when the front pivots move:

  1. turning circle   - twice the swept radius about the middle of the drive
                        axle. The owner's 800 mm target is set aside
                        (ADR-0030), so the search holds it to the model's own
  2. passage width    - twice the widest point. 600 mm stands. The bumper
                        band, wrapped to the side (ADR-0034), sets the robot's;
                        what the casters move is their own term, a caster
                        swivelled sideways or the base, whichever is wider,
                        and that is what the search reports
  3. tip margin       - the all-heading support bound. The drive axle sets its
                        rear edge, the front pair its front and side edges
  4. mounting         - whether the caster's mount lands on the deck at all

and 500 mm of passage if it can be had.

Standalone: imports no CAD, builds nothing.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

HALF_TRACK, TRAIL = P.TRACK / 2, P.CASTER_TRAIL
CAST_D, CAST_W = P.CASTER_D, P.CASTER_W
# Pivot to the far corner of a swivelled wheel. Treating the tyre as a
# zero-width LINE - TRAIL + CAST_D/2 - under-reports the swept radius, and near
# a target that is the difference between a pass and a fail.
SWING = P.CASTER_SWING
# The top plate and its bolt edge distance come from params.py, shared with
# scale-drawing.py.
PLATE_L, PLATE_W = P.CASTER_PLATE_L, P.CASTER_PLATE_W
EDGE = P.CASTER_PLATE_EDGE
MOUNT_MIN = P.CASTER_MOUNT_MIN           # least useful clearance from a mount to the deck edge
BOSS = P.CASTER_BOSS_R                   # the stem caster's washer/boss radius

# What a swivelling caster must not sweep into. The wheel reaches SWING round
# its pivot from the floor to Z 100, and two things share that height: the
# front bumper (Z 60..130) and the drive tyres.
BUMP = (P.BUMP_X0, P.BUMP_X1, P.BUMP_Y)          # X0..X1, |Y| <= BUMP_Y
TYRE = (P.TYRE_D / 2, HALF_TRACK - P.TYRE_W / 2, HALF_TRACK + P.TYRE_W / 2)
# A third thing sits above that height and looks down through it: the cliff
# pair. A wheel under one blinds it, so its footprint is kept clear in plan
# view.


def cliff_footprint():
    """A front cliff body's plan footprint at +Y, X0, X1, Y0, Y1: the body
    hung from its pivot, params.CLIFF_X / CLIFF_Z, at its top's centre, swept
    over every aim from straight down to CLIFF_AIM's steeper end, since a
    reprinted block may take any of them (ADR-0034)."""
    xs = [x for k in range(201)
          for x, _z in P.cliff_body_xz(P.CLIFF_AIM[1] * k / 200.0)]
    return (min(xs), max(xs),
            P.CLIFF_Y - P.CLIFF_W / 2, P.CLIFF_Y + P.CLIFF_W / 2)


CLIFF = cliff_footprint()
SWEEP_MIN = 5.0                          # least gap from a sweep to any of them


def _cliff_view():
    """cliff-view.py, for its block's plan against the casters' sweep."""
    spec = importlib.util.spec_from_file_location(
        "cliff_view", paths.study("cliff-view.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

# The bumper band's face at the side, wrapped round each front corner
# (ADR-0034). No caster position moves it.
BAND_HALF = P.band_face_y(min(P.BAND_WRAP, 90.0))

# The deck outline, its front corners rounded at CORNER_RF and its rear ones
# at CORNER_RR.
BASE_XR, BASE_XF, BASE_Y = P.BASE_XR, P.BASE_XF, P.BASE_Y
CORNER_RF, CORNER_RR = P.CORNER_RF, P.CORNER_RR

# A layout here is its mirrored caster pairs, each (X, Y on the left). The
# model's are params.CASTER_PAIRS, so this study checks the same stations
# build-layout-v3.py builds from: the front pair alone, the drive axle
# carrying the rear.
TODAY = tuple((x, y) for _name, x, y in P.CASTER_PAIRS)
# Where ADR-0003 put the front casters, X and Y. The plate is judged there,
# because it is the only place its reach and stability were ever argued for.
ADR3 = (265.0, 205.0)

# The packed robot. params.py is the one home for these; this used to keep
# its own copy, and a copy goes stale the moment the model moves.
CG_Z, CG_X = P.PACKED_CG_MM, P.PACKED_CG_X

# The passage target is params.PASSAGE_MAX, which the build holds the band
# to; 500 mm is the stretch the plan asks after.
PASS_TARGET, PASS_STRETCH = P.PASSAGE_MAX, 500.0

_N = 720
_DIRS = [(math.cos(i * math.tau / _N), math.sin(i * math.tau / _N))
         for i in range(_N)]


# --------------------------------------------------------------- deck outline

def clearance(x, y, xr=BASE_XR, xf=BASE_XF, hy=BASE_Y, rf=CORNER_RF,
              rr=CORNER_RR):
    """Signed distance from (x, y) to the rounded-rectangle deck edge, its
    front corners at rf and its rear ones at rr."""
    ay = abs(y)
    # past both of a corner's tangent points, its arc is the edge
    if x > xf - rf and ay > hy - rf:
        return rf - math.hypot(x - (xf - rf), ay - (hy - rf))
    if x < xr + rr and ay > hy - rr:
        return rr - math.hypot(x - (xr + rr), ay - (hy - rr))
    return min(xf - x, x - xr, hy - ay)


def plate_clearance(cx, cy, across=False, **deck):
    """Worst corner clearance for the top plate, plus its bolt edge distance."""
    hl = (PLATE_W if across else PLATE_L) / 2 + EDGE
    hw = (PLATE_L if across else PLATE_W) / 2 + EDGE
    return min(clearance(cx + sx * hl, cy + sy * hw, **deck)
               for sx in (1, -1) for sy in (1, -1))


def mount_state(pairs, **deck):
    """How each mounting style fares. Pivots are symmetric in y, so test each
    pair's left one."""
    out = {}
    for name, fn in (("plate fore-aft", lambda x, y: plate_clearance(x, y, False, **deck)),
                     ("plate across", lambda x, y: plate_clearance(x, y, True, **deck)),
                     ("stem", lambda x, y: clearance(x, y, **deck) - BOSS)):
        out[name] = min(fn(x, y) for x, y in pairs)
    return out


def tyre_inside(**deck):
    """How far the drive tyres stand inside the outline in plan, at the least,
    mm. The outline is convex, so a tyre's footprint is nearest it at a
    corner of the footprint."""
    return min(clearance(P.AXLE_X + sx * TYRE[0], sy * y, **deck)
               for sx in (1, -1) for sy in (1, -1) for y in TYRE[1:])


# ------------------------------------------------------------ the four checks

def _golden(fn, lo, hi):
    ratio = (math.sqrt(5) - 1) / 2
    c, d = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    for _ in range(60):
        if fn(c) < fn(d):
            hi, d = d, c
            c = hi - ratio * (hi - lo)
        else:
            lo, c = c, d
            d = lo + ratio * (hi - lo)
    return fn((lo + hi) / 2), (lo + hi) / 2


def _terms(pairs, cg_x, theta):
    """The drive tyres' and the casters' reach along the normal at theta, each
    less the CG's: a caster is assumed swivelled to minimize its own, its
    contact TRAIL nearer the centre than its pivot - the conservative case."""
    nx, aby = math.cos(theta), abs(math.sin(theta))
    drive = P.AXLE_X * nx + HALF_TRACK * aby - cg_x * nx
    caster = max(x * nx + y * aby for x, y in pairs) - TRAIL - cg_x * nx
    return drive, caster


def margins(pairs, cg_x=CG_X):
    """Smallest distance from the CG to the support polygon over all
    headings, and the smallest at an edge a caster sets - the front and the
    sides, every edge but the one between the drive tyres, which the axle
    alone sets and no caster position changes."""
    def f(t):
        return max(_terms(pairs, cg_x, t))
    step = math.tau / _N
    vals = [f(i * step) for i in range(_N)]
    worst, front = 1e9, 1e9
    for i, v in enumerate(vals):
        if v <= vals[i - 1] and v <= vals[(i + 1) % _N]:
            m, t = _golden(f, (i - 1) * step, (i + 1) * step)
            worst = min(worst, m)
            drive, caster = _terms(pairs, cg_x, t)
            if caster >= drive - 1e-6:
                front = min(front, m)
    return worst, front


def worst_margin(pairs, cg_x=CG_X):
    """Smallest distance from the CG to the support polygon, over all headings."""
    return margins(pairs, cg_x)[0]


def sweep_clearance(pairs):
    """Least gap from a swivelling wheel's reach to the bumper, to the drive
    tyres and to the cliff sensors' footprint, in that order. Everything is
    symmetric in y, so test each pair's left pivot."""
    def to_box(x, y, x0, x1, y0, y1):
        return math.hypot(max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1))
    bump = min(to_box(x, y, BUMP[0], BUMP[1], -BUMP[2], BUMP[2])
               for x, y in pairs) - SWING
    tyre = min(to_box(x, y, P.AXLE_X - TYRE[0], P.AXLE_X + TYRE[0], TYRE[1],
                      TYRE[2]) for x, y in pairs) - SWING
    cliff = min(to_box(x, y, *CLIFF) for x, y in pairs) - SWING
    return bump, tyre, cliff


def deck_sweep(xf=BASE_XF, xr=BASE_XR, hy=BASE_Y, rf=CORNER_RF, rr=CORNER_RR):
    """The radius the deck's own outline sweeps about the drive axle. Its
    corners are ROUNDED, so it is a corner centre's distance plus that
    corner's radius - not the enclosing sharp rectangle's."""
    return max(math.hypot(cx - P.AXLE_X, cy) + r
               for cx, r in ((xf - rf, rf), (xr + rr, rr))
               for cy in (hy - r, -(hy - r)))


def turning_circle(pairs, xf=BASE_XF, xr=BASE_XR, hy=BASE_Y, rf=CORNER_RF,
                   rr=CORNER_RR):
    """Spinning about the middle of the drive axle (params.AXLE_X), what
    circle does the robot sweep: the deck's outline or a caster's swing."""
    reach = max(math.hypot(x - P.AXLE_X, y) for x, y in pairs) + SWING
    return 2 * max(deck_sweep(xf, xr, hy, rf, rr), reach)


def caster_width(pairs, hy=BASE_Y):
    """The casters' own term in the passage: a caster swivelled sideways or
    the base, whichever is wider. The band stands outside both."""
    return 2 * max(hy, max(y for _x, y in pairs) + SWING)


def passage_width(pairs, hy=BASE_Y):
    """(the robot's width at rest, what sets it): the skirt, the casters'
    swing or the band as wrapped."""
    half = {"the skirt": hy, "the casters": max(y for _x, y in pairs) + SWING,
            "the band": BAND_HALF}
    what = max(half, key=half.get)
    return 2 * half[what], what


def tip(margin):
    return math.degrees(math.atan2(margin, CG_Z))


# ------------------------------------------------------------------- reporting

def line(label, pairs, turn_hold):
    worst, front = margins(pairs)
    t, w = turning_circle(pairs), caster_width(pairs)
    best = max(mount_state(pairs).values())
    (cf, cy) = pairs[0]
    return ("  %-26s %5.0f %5.0f  %6.1f %6.1f %6.2f  %5.0f%s %4.0f%s %7.1f"
            % (label, cf, cy, worst, front, tip(front),
               t, " " if t <= turn_hold else "!",
               w, " " if w <= PASS_TARGET else "!", best))


def search(turn_hold):
    """Every front pair on a 5 mm grid that passes the passage, the sweeps,
    a mount and, if turn_hold is set, turns no wider than it; by style."""
    best_by_style = {k: [] for k in ("plate fore-aft", "plate across", "stem")}
    for cf in [x * 5.0 for x in range(30, 57)]:          # 150 .. 280
        for cy in [x * 5.0 for x in range(20, 43)]:      # 100 .. 210
            pairs = ((cf, cy),)
            t, w = turning_circle(pairs), caster_width(pairs)
            if w > PASS_TARGET or (turn_hold is not None and t > turn_hold + 1e-9):
                continue
            if min(sweep_clearance(pairs)) < SWEEP_MIN:
                continue
            mnt = mount_state(pairs)
            if max(mnt.values()) < MOUNT_MIN:
                continue
            worst, front = margins(pairs)
            for style, clear in mnt.items():
                if clear >= MOUNT_MIN:
                    best_by_style[style].append((front, worst, cf, cy, t, w,
                                                 clear))
    return best_by_style


def main():
    adr3 = (ADR3,)
    turn_hold = turning_circle(TODAY)
    radius = ("%.0f" % CORNER_RF if CORNER_RF == CORNER_RR
              else "%.0f front, %.0f rear" % (CORNER_RF, CORNER_RR))
    print("THE PLATE AT ADR-0003's FRONT STATION, and why it does not mount")
    print("  deck %.0f x %.0f, corner radius %s. Front caster pivots at (%.0f, "
          "+-%.0f); the drive axle at X %.0f carries the rear."
          % (BASE_XF - BASE_XR, 2 * BASE_Y, radius, ADR3[0], ADR3[1], P.AXLE_X))
    print("  caster trail %.0f mm, ASSUMED - every margin and sweep below "
          "moves with it." % TRAIL)
    print("  %-12s clearance to the deck edge: %+7.1f mm"
          % ("front pivot", clearance(*ADR3)))
    print("  a %.0f x %.0f plate needs its outer corner inside too, so it is "
          "worse again:" % (PLATE_L, PLATE_W))
    for nm, v in sorted(mount_state(adr3).items()):
        print("    %-16s %+7.1f mm" % (nm, v))
    print("  -> the corner radius is what blocks it, not the overall size.")
    print("  a swivelling wheel there clears the bumper by %.1f mm, the "
          "tyres by %.1f and the" % sweep_clearance(adr3)[:2])
    print("  cliff sensors' footprint by %.1f." % sweep_clearance(adr3)[2])
    print("")

    print("CANDIDATES.  ! marks a missed target or a wider turn than the model's;")
    print("  the margins are the all-heading worst and the least at an edge the")
    print("  casters set, whose tip angle follows; the last column is the best")
    print("  mounting clearance. The width is the casters' own term: the band,")
    print("  wrapped to the side, makes the robot %.0f mm wide wherever they stand"
          % (2 * BAND_HALF))
    print("  %-26s %5s %5s  %6s %6s %6s  %6s %5s %7s"
          % ("", "front", "Y", "worst", "front", "tip", "turn", "width", "mount"))
    print("  " + "-" * 84)
    for label, *pos in (
            ("ADR-0003's front",) + ADR3,
            ("Y in to half-track 190", ADR3[0], 190.0),
            ("Y in to 160", ADR3[0], 160.0),
            ("Y 160, front in to 230", 230.0, 160.0),
            ("Y 150, front 215", 215.0, 150.0),
            ("Y 140, front 200", 200.0, 140.0),
            ("Y 120, front 190", 190.0, 120.0)):
        print(line(label, (tuple(pos),), turn_hold))
    print(line("the model", TODAY, turn_hold))
    print("")

    print("SEARCH: the casters' own width <= %.0f, the turn no wider than the"
          % PASS_TARGET)
    print("  model's %.0f, the mount %.0f mm clear of the deck edge, and a swivelling"
          % (turn_hold, MOUNT_MIN))
    print("  wheel %.0f mm clear of the bumper, the tyres and the cliff sensors'"
          % SWEEP_MIN)
    print("  footprint. The band's %.0f mm passes wherever the casters stand, so it"
          % (2 * BAND_HALF))
    print("  rules out none. Grid 5 mm over the front pair, the drive axle fixed;")
    print("  ranked by the least margin at an edge the casters set, per mounting")
    print("  style.")
    print("  ! that footprint is the sensor's body, X %.1f..%.1f and Y %.1f..%.1f,"
          % CLIFF)
    print("    swept over every aim from straight down to %.0f deg forward about its"
          % P.CLIFF_AIM[1])
    print("    pivot. Its view widens below it and no cliff sensor is selected, so a")
    print("    real one needs more clearance than this: a lower bound on the")
    print("    requirement, not a pass.")
    best_by_style = search(turn_hold)
    for style in ("plate fore-aft", "plate across", "stem"):
        rows = sorted(best_by_style[style], reverse=True)
        print("")
        print("  %s -- %d positions qualify" % (style, len(rows)))
        if not rows:
            print("    none. This caster cannot be mounted inside the targets.")
            continue
        print("    %5s %5s  %6s %6s %6s  %6s %5s %6s"
              % ("front", "Y", "worst", "front", "tip", "turn", "width", "clear"))
        for front, worst, cf, cy, t, w, clear in rows[:5]:
            print("    %5.0f %5.0f  %6.1f %6.1f %6.2f  %6.0f %5.0f %6.1f"
                  % (cf, cy, worst, front, tip(front), t, w, clear))
    best_tip = {s: tip(max(r)[0]) for s, r in best_by_style.items() if r}
    if best_by_style["stem"]:
        # The ranking is nearly flat near the top, and the best cell moves
        # with the CG, so report how far the model is from it, not a match.
        bf, bw, cf, cy = max(best_by_style["stem"])[:4]
        mf = margins(TODAY)[1]
        (tf, tyf) = TODAY[0]
        gap = tip(bf) - tip(mf)
        print("")
        if bw < bf - 0.05:
            print("  the all-heading worst there is %.1f mm, the backward tip over"
                  % bw)
            print("  the drive axle, which no caster position changes: every")
            print("  position that keeps its casters' edges outside it ties on it,")
            print("  and the ranking is the casters' own edges'.")
        print("  best stem position %.0f / %.0f, tip %.2f deg; the model's %.0f / %.0f"
              % (cf, cy, tip(bf), tf, tyf))
        print("  is %.2f deg below it, %s 0.1 deg of it, with %+.0f mm of front"
              % (gap, "within" if gap <= 0.1 else "NOT within", tf - cf))
        print("  support and %+.1f mm of mount clearance against it."
              % (mount_state(TODAY)["stem"] - mount_state(((cf, cy),))["stem"]))
        free = search(None)["stem"]
        if free:
            ff, _fw, fx, fy, ft = max(free)[:5]
            print("  with the turn left free, the best is %.0f / %.0f, tip %.2f deg,"
                  % (fx, fy, tip(ff)))
            print("  turning in %.0f mm." % ft)
    plates = [v for s, v in best_tip.items() if s != "stem"]
    if "stem" in best_tip and plates:
        print("")
        print("  a stem beats the best plate by %.2f deg."
              % (best_tip["stem"] - max(plates)))
    print("")

    print("THE STRETCH TARGET, %.0f mm gap" % PASS_STRETCH)
    print("  the base itself is %.0f mm wide, so the gap has %.0f mm to spare "
          "before the casters are even asked about."
          % (2 * BASE_Y, PASS_STRETCH - 2 * BASE_Y))
    cy_max = (PASS_STRETCH / 2) - SWING
    print("  a caster swivelled sideways reaches Y + %.0f, so Y <= %.0f."
          % (SWING, cy_max))
    print("  at Y %.0f the half-track is still %.0f, so the drive tyres, not "
          "the casters, hold the width." % (cy_max, HALF_TRACK))
    print("  and the band, wrapped to the side, is %.0f mm wide on its own."
          % (2 * BAND_HALF))
    print("")

    print("FORE-AFT, which no target asked about but which exists anyway")
    (cf, cy) = TODAY[0]
    print("  at the model's front pair, X %.0f, Y %.0f, a caster swivels to pivot"
          % (cf, cy))
    print("  +- %.0f:" % SWING)
    print("    reversed, driving backward: reaches X %.0f against a deck edge "
          "at %.0f -> %.0f mm proud"
          % (cf + SWING, BASE_XF, (cf + SWING) - BASE_XF))
    side = max(y for _x, y in TODAY) + SWING
    own = caster_width(TODAY)
    if side <= BASE_Y:
        print("    sideways it reaches Y %.0f, inside the %.0f deck edge, so the "
              "base is wider." % (side, BASE_Y))
    else:
        print("    sideways it reaches Y %.0f, past the %.0f deck edge: the "
              "casters' own width" % (side, BASE_Y))
        print("    is %.0f mm, not the base's." % own)
    width, what = passage_width(TODAY)
    assert (math.isclose(width, P.passage_width()[0])
            and what == P.passage_width()[1]), "params.passage_width() disagrees"
    print("    the band, wrapped %.0f deg round each corner, stands out to Y %.1f,"
          % (P.BAND_WRAP, BAND_HALF))
    print("    so the robot is %.0f mm wide, set by %s, %s the %.0f target."
          % (width, what, "inside" if width <= PASS_TARGET else "OUTSIDE",
             PASS_TARGET))
    bump, tyre, cliff = sweep_clearance(TODAY)
    print("    its wheels clear the bumper by %.1f mm, the tyres by %.1f and "
          "the cliff" % (bump, tyre))
    print("    sensors' footprint by %.1f%s" % (cliff, "." if cliff >= SWEEP_MIN
          else ": !! under the %.0f mm the search holds every" % SWEEP_MIN))
    if cliff < SWEEP_MIN:
        print("    other position to.")
    cv = _cliff_view()
    blocks = [cv.block_sweep_gap(a) for a in P.CLIFF_AIM]
    view, _aim = cv.view_sweep_gap()
    print("    apart from that rule, each cliff body's printed block stands")
    print("    %s mm off the whole sweep in plan, printed for %s deg,"
          % (" / ".join("%.2f" % g for g, _w in blocks),
             " / ".join("%.0f" % a for a in P.CLIFF_AIM)))
    print("    the sweep taken up to the casters' mounting face, Z %.0f; nearest"
          % P.CASTER_H)
    print("    %s. That is a part's clearance: the" % blocks[0][1])
    print("    %.0f mm rule keeps a wheel from under what looks down, the body,"
          % SWEEP_MIN)
    print("    and the view below it clears the sweep by %.2f mm at the cone"
          % view)
    print("    params.CLIFF_CONE_MAX allows (cliff-view.py); the block stands")
    print("    above the wheel's Z %.0f top, from Z %.0f, and sees nothing, so the"
          % (P.CASTER_D, P.CLIFF_BLOCK_Z0))
    print("    rule is not its. The build holds it clear of the sweep.")
    assert min(g for g, _w in blocks) > 0, "a cliff block meets the casters' sweep"
    assert view > 0, "a front cliff sensor's view meets the casters' sweep"
    print("    a stem's %.0f mm boss there clears the deck edge by %.1f mm."
          % (BOSS, mount_state(TODAY)["stem"]))
    if cy > BASE_Y - CORNER_RF:
        print("  in reverse it reaches X %.0f; the band's front strip, |Y| <= %.0f"
              % (cf + SWING, BASE_Y - CORNER_RF))
        print("  from Z %.0f, stands ahead of it at X %.0f at rest, but at the "
              "caster's Y %.0f" % (P.BAND_Z0, BASE_XF + P.BAND_OUT, cy))
        print("  the band runs above deck 1, from Z %.0f, so an obstacle lower than"
              % (P.DECK_Z + P.DECK_T))
        print("  that meets the caster first.")
    print("  behind, the drive tyres stand %.1f mm inside the outline in plan,"
          % tyre_inside())
    print("  at X %.0f +- %.1f; the base's rear edge is at X %.0f."
          % (P.AXLE_X, TYRE[0], BASE_XR))
    deck = 2 * deck_sweep()
    print("  turning on the spot about the middle of the drive axle, the robot")
    print("  sweeps %.0f mm: %s. The deck's own outline sweeps %.0f."
          % (turn_hold, "the casters' swing sets it" if turn_hold > deck
             else "the deck's outline sets it", deck))
    cx, cy = BASE_XF - CORNER_RF, BASE_Y - CORNER_RF
    far = math.degrees(math.atan2(cy, cx - P.AXLE_X))
    band = 2 * (math.hypot(cx - P.AXLE_X, cy) + CORNER_RF + P.BAND_OUT)
    print("  built to its reserved room, the band would sweep %.0f mm; its farthest"
          % band)
    print("  point is %.1f deg round each corner, so wrapping it to the side does"
          % far)
    print("  not change that.")
    print("")

    print("WHAT IT WOULD TAKE TO MOUNT THE PLATE AT ADR-0003's FRONT STATION")
    need_x = ADR3[0] + PLATE_L / 2 + EDGE
    need_y = ADR3[1] + PLATE_W / 2 + EDGE
    print("  a fore-aft plate at (%.0f, %.0f) wants deck out to X %+.1f and "
          "Y %.1f." % (ADR3[0], ADR3[1], need_x, need_y))
    print("  that is %.0f mm longer and %.0f mm wider than deck 1 - and %.0f mm "
          "wide breaks the %.0f mm gap on the base alone."
          % (need_x - BASE_XF, 2 * (need_y - BASE_Y), 2 * need_y, PASS_STRETCH))
    for r in (150.0, 120.0, 90.0, 60.0):
        v = plate_clearance(ADR3[0], ADR3[1], False, rf=r)
        print("    corner radius %3.0f -> plate clearance %+7.1f mm" % (r, v))
    print("  no radius rescues it: the plate corner is past the flat edges too.")
    grown = turning_circle(adr3, xf=need_x, hy=need_y)
    adr3_t = turning_circle(adr3)
    print("  turning is no objection: grown, the deck sweeps %.0f mm against"
          % grown)
    print("    the %.0f it sweeps ungrown, because the casters set the circle,"
          " not the" % adr3_t)
    print("    deck's corners. The objection is the %.0f mm width."
          % (2 * need_y))


if __name__ == "__main__":
    main()
