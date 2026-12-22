"""What stops the head, and what arrives there.

Run:  python chassis/studies/tilt-stops.py    (plain python - no FreeCAD)

ADR-0008 made the tilt drive back-drivable so a shove turns the head instead
of loading a gearbox. That was the right call and it moved the load rather
than removing it: whatever ends the travel now takes it. It is the largest
undesigned load in the upper body.

THE ENERGY IS BOUNDED, WHICH IS THE GOOD NEWS. A hand pushing the head's edge
travels the arc the tilt range allows and no further, so the work it can do is
the moment times the sweep and that is a true ceiling - unlike a fall or an
impact, this number cannot grow.

AND THE TWO ASSUMPTIONS THAT PRODUCE IT DO NOT FIT TOGETHER. params.SHOVE_N is
what a person can push against a robot that CANNOT MOVE - restrained-push.py
says so in the parameter's own comment. Hold that force through the travel and
the head arrives at over 10 m/s in about 10 ms, which no hand can follow.
So the ceiling is real and unreachable, the true figure is lower, and nobody
has set how much lower. That is the same shape of open question as SHOVE_N
itself and this study does not close it.

WHAT IT DOES CLOSE is which link runs out first - the plug's cross bolts in
the column wall, not the stop - and how much give that leaves the stop. And a
case nothing was sized for: a stop that only HOLDS. With the head resting on
its stop and the push at its edge, nothing moves, so the push applies as it
stands and the column top takes its whole lever. Where the stop sits then
decides whether the printed arms take it too.

Until 2026-09-23 this read the joint as one bolt 60 mm down the spigot and put
only the stop's moment on it. That is right for a head that arrives after the
push has ended and wrong for one that is held. It reads yoke-fork.py's drawn
joint now, and the held case is new.

Standalone: imports no CAD. Reads params.py, print-geometry.json,
yoke-fork.py and shell-fixing.py.
"""

import importlib.util
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P
import part_mass


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


yf = _study("yoke-fork")
sh = _study("shell-fixing")

TILT = yf.TILT                      # params.HEAD_TILT, -20 to +10
M4_PRELOAD = sh.preload_n(yf.M4_AREA)
STOP_R = 90.0                       # a stop on the head's side face - ASSUMED
POST_W = [50.0, 80.0, 120.0]        # candidate post widths along Y, mm
RADII = [30.0, 50.0, 70.0, 90.0, 105.0]

def _family(name):
    """A part family's names, as the layout build records them."""
    with open(paths.PRINT_GEOMETRY) as f:
        return json.load(f)["families"][name]


# Everything that tilts: the build's head module, so a part added to the
# head is counted here without anyone remembering to.
HEAD_PARTS = _family("head")

_PARTS = None


def parts():
    global _PARTS
    if _PARTS is None:
        with open(paths.PRINT_GEOMETRY) as f:
            _PARTS = json.load(f)["parts"]
    return _PARTS


def inertia():
    """Rotational inertia of the head about the tilt axis, kg.m2.

    Each part as a box about its own centre plus the parallel-axis term.
    The axis is ADR-0008's, on the column centreline at Z HEAD_Z.
    """
    tot = 0.0
    for n in HEAD_PARTS:
        v = parts()[n]
        a, _b, c = v["bbox"]
        own = v["kg"] * ((a / 1000.0) ** 2 + (c / 1000.0) ** 2) / 12.0
        d2 = (v["x"] / 1000.0) ** 2 + ((v["z"] - P.HEAD_Z) / 1000.0) ** 2
        tot += own + v["kg"] * d2
    return tot


def edge_r():
    """Distance from the axis to the head's top or bottom edge, in mm."""
    return P.HEAD_H / 2.0


def applied_nm():
    """Moment a shove puts on the axis from the head's edge, in N.m."""
    return P.SHOVE_N * edge_r() / 1000.0


def sweep_rad():
    """The whole tilt range, in radians - the arc a hand can push through."""
    return math.radians(TILT[1] - TILT[0])


def energy_j(sweep=None):
    """Work a maintained shove does over that sweep, in joules."""
    return applied_nm() * (sweep_rad() if sweep is None else sweep)


def arrival():
    """(rad/s, m/s at the edge, seconds) if the moment were really held."""
    alpha = applied_nm() / inertia()
    w = math.sqrt(2.0 * alpha * sweep_rad())
    return w, w * edge_r() / 1000.0, w / alpha


def give_deg(resisting_nm, sweep=None, held=False):
    """Angle a constant-force stop of that resistance needs, in degrees.

    The head arrives carrying the push's work over the sweep. If the push
    has ended the stop absorbs only that; if it is still HELD, the stop has
    to out-resist the push as well, all the way through its give.
    """
    net = resisting_nm - (applied_nm() if held else 0.0)
    if net <= 0.0:
        return float("inf")
    return math.degrees(energy_j(sweep) / net)


def flange_bolt_n(nm):
    """Tension in one of the fork's four plug bolts, in newtons.

    For either axis two bolts at +-FORK_BOLT form a row, and the couple arm
    is row to row.
    """
    return nm * 1000.0 / (2.0 * P.FORK_BOLT) / 2.0


def flange_cap():
    """The largest moment the fork's plug bolts pass at preload, in N.m."""
    return M4_PRELOAD * 2.0 * (2.0 * P.FORK_BOLT) / 1000.0


def binding_cap(depth=None, per_level=None):
    """(the moment the joint passes as a pure couple, which link sets it).

    Whichever runs out first. The first version of this used the spigot
    unconditionally and a break test - a 400 mm spigot - made it report the
    flange as binding and then size the stop on the spigot.
    """
    return min((yf.cross_cap_nm(0.0, depth, per_level), "the cross bolts"),
               (flange_cap(), "the flange"))


def held_nm(z):
    """Moment at height z with the head held and pushed at its edge, N.m.

    Nothing turns, so the push's whole lever reaches every section below.
    """
    return P.SHOVE_N * (P.HEAD_Z + edge_r() - z) / 1000.0


def turning_nm(z):
    """The same for a head that turns freely - yoke-fork.py's case.

    The push goes through the pivot, and the head's own inertia takes the
    moment it puts about the axis.
    """
    return P.SHOVE_N * (P.HEAD_Z - z) / 1000.0


def plate_top():
    """Top of the fork's plate, where the arms spring from, Z in mm."""
    return yf.col_top() + P.FORK_PLUG_T + P.FORK_FLANGE_T


def arm_mpa(nm):
    """Nominal bending stress at one arm's root for that moment, MPa."""
    return nm * 1000.0 / (P.FORK_ARM_T * P.FORK_ARM_D ** 2 / 6.0)


def held_cap():
    """(stop moment the joint passes if the push is HELD, which link).

    The push then also goes through the pivot, so every link starts with
    the turning head's moment and shear already on it.
    """
    top, face = yf.col_top(), yf.col_top() + P.FORK_PLUG_T
    return min((yf.cross_cap_nm(P.SHOVE_N) - turning_nm(top),
                "the cross bolts"),
               (flange_cap() - turning_nm(face), "the flange"))


def head_point(xh, zh, down_deg):
    """Where a point on the head goes when it tilts, (X, Z about the axis).

    xh, zh are in the upright head, mm from the axis; down_deg is nose-down
    positive, so the head's bottom swings REARWARD when it is positive.
    """
    a = math.radians(down_deg)
    return (xh * math.cos(a) + zh * math.sin(a),
            -xh * math.sin(a) + zh * math.cos(a))


def outer_catch(limit_deg):
    """(X, Z about the axis) where an upright post on the plate meets the
    head at that limit: its outermost point, on the bottom edge radius.

    At a limit the face LEANS - at the nose-down limit the rear face's top
    is forward of its bottom - so the rounded bottom edge reaches out
    furthest and meets an upright post first, pushing it level. The lever
    about the axis is then |Z|, and a post shaped to reach up the face
    still has its root beyond this point.
    """
    s = -1.0 if limit_deg < 0 else 1.0
    r = P.HEAD_EDGE_R
    cx, cz = head_point(s * (P.HEAD_L / 2.0 - r), -(P.HEAD_H / 2.0 - r),
                        -limit_deg)
    top_x = head_point(s * (P.HEAD_L / 2.0 - r), P.HEAD_H / 2.0 - r,
                       -limit_deg)[0]
    assert s * cx > s * top_x, "the head's top edge reaches further out"
    return cx + s * r, cz


def post_height(z):
    """Height above the plate of a contact at Z about the axis, mm."""
    return P.HEAD_Z + z - plate_top()


def post_t(force_n, height, width):
    """Screening thickness of a printed post, mm: plain root bending at
    yoke-fork.py's 3x on PETG, the full contact force taken horizontal.
    """
    allow = yf.PETG_F / yf.SECONDARY_MARGIN
    return math.sqrt(6.0 * force_n * height / (width * allow))


def post_reach(force_n, width):
    """[(limit, post t, post height, plate reach)] for both stops, in mm.

    A post stands BEYOND the point it catches, so the plate has to reach
    that point plus the post's own thickness from the axis.
    """
    out = []
    for limit in TILT:
        x, z = outer_catch(limit)
        h = post_height(z)
        t = post_t(force_n, h, width)
        out.append((limit, t, h, abs(x) + t))
    return out


def plate_under_posts(force):
    """Unbonded plate: horizontal force and root couple, no tension support.

    Full-width strip, no spreading. Force acts h above the top, hence
    h+t/2 above the plate centroid. An X overhang adds no moment to an
    X-directed force. Flange contact is unilateral; growth alone cannot
    be treated as a bonded clamp under the post.
    """
    print("\n" + "-" * 72)
    print("  10. THE PLATE UNDER THE CHOSEN POSTS")
    print("-" * 72)
    w, t = D.TILT_STOP_POST_W, P.FORK_FLANGE_T
    print("  Peak %.0f N on each post; width %.0f, plate %.0f mm."
          % (force, w, t))
    print("  sigma = F/(w*t) + 6*F*(h+t/2)/(w*t^2); no spreading.")
    print("  Horizontal force: overhang does NOT add F*X to the moment.")
    print("  In-plane PETG %.0f MPa; target %.0fx. Layers remain unvalidated."
          % (yf.PETG_F, yf.SECONDARY_MARGIN))
    total, worst = 0.0, 0.0
    for name, row in zip(("rear", "front"), post_reach(force, w)):
        _limit, pt, h, reach = row
        root = force * h
        moment = force * (h + t / 2)
        stress = force / (w * t) + 6 * moment / (w * t*t)
        worst = max(worst, stress)
        growth = max(0.0, reach - P.FORK_PLUG_W / 2)
        mass = growth * P.FORK_PLUG_W * P.FORK_PLUG_T
        mass *= part_mass.AL6061 / 1000
        total += mass
        # Local couple delivered to existing bolt rows, ignoring prying.
        tension = moment / (4 * P.FORK_BOLT)
        shear = force / 4
        print("  %s: root %.2f N.m, centroid %.2f N.m"
              % (name, root / 1000, moment / 1000))
        margin = yf.PETG_F / stress
        print("    plate %.2f MPa, %.2fx: %s"
              % (stress, margin,
                 "PASS" if margin >= yf.SECONDARY_MARGIN else "FAIL"))
        print("    local M4 couple %.0f N/bolt; direct shear %.0f N/bolt"
              % (tension, shear))
        print("    full-footprint flange reach %.2f mm: +%.2f mm, +%.1f g"
              % (reach, growth, mass))
    print("  Full-footprint 6061 growth totals %.1f g; geometry unchanged."
          % total)
    print("  These are support-envelope proposals, NOT a demonstrated 3x fix.")
    print("  An underside flange bears compression, not post-root uplift.")
    print("  Existing M4 rows must take uplift through PETG; prying, washer")
    print("  pull-through and layer tension are not resolved by edge growth.")
    print("  No finite flange growth alone establishes 3x with this model.")
    print("  Bonded/clamped support or a metal stop load path needs design.")
    print("  The local bolt figures exclude the opposing pivot reaction;")
    print("  section 4 gives the whole assembly's pure-couple bolt load.")
    # The strip stress is linear in the post force, so scale to the target.
    f_ok = force * yf.PETG_F / yf.SECONDARY_MARGIN / worst
    lever = min(-outer_catch(limit)[1] for limit in TILT)
    nm = f_ok * lever / 1000.0
    give = give_deg(nm)
    print("  -> THE PLATE ALONE carries %.0f N per post at %.0fx: a stop"
          % (f_ok, yf.SECONDARY_MARGIN))
    print("     resisting %.1f N.m, which needs %.1f deg of give - %.0f %%"
          % (nm, give, 100.0 * give / (TILT[1] - TILT[0])))
    print("     of the range. A PETG plate cannot carry a stop built for")
    print("     the joint's cap; that needs a metal load path.")


def main():
    M, I = applied_nm(), inertia()
    span = TILT[1] - TILT[0]
    print("")
    print("=" * 72)
    print("  WHAT STOPS THE HEAD, AND WHAT ARRIVES THERE")
    print("=" * 72)
    print("  ADR-0008 made the drive back-drivable so a shove turns the head")
    print("  instead of loading a gearbox. That moved the load rather than")
    print("  removing it, and nothing has sized what it moved it to.")

    print("")
    print("-" * 72)
    print("  1. THE ENERGY IS BOUNDED, AND THE BOUND IS THE HAND'S OWN WORK")
    print("-" * 72)
    print("  %.0f N at the head's edge, %.0f mm from the axis, is %.1f N.m."
          % (P.SHOVE_N, edge_r(), M))
    print("  A hand can push it through the tilt range and no further:")
    print("")
    print("  %-30s %14s" % ("tilt range", "%+.0f to %+.0f deg" % TILT))
    print("  %-30s %14s" % ("the arc its edge travels",
                            "%.0f mm" % (edge_r() * sweep_rad())))
    print("  %-30s %14s" % ("work if the push is held", "%.1f J"
                            % energy_j()))
    print("")
    print("  that is a TRUE ceiling. A fall or a collision can carry any")
    print("  energy the geometry allows; this one cannot exceed what one")
    print("  person's hand does over one short arc.")

    print("")
    print("-" * 72)
    print("  2. AND THE TWO ASSUMPTIONS BEHIND IT DO NOT FIT TOGETHER")
    print("-" * 72)
    print("  params.SHOVE_N's own comment says it is a person pushing a")
    print("  robot whose base is HELD DOWN, so it cannot tip at all. Hold")
    print("  that against a head free to turn, on %.5f kg.m2 of inertia:" % I)
    print("")
    w, v, t = arrival()
    print("  %-30s %14s" % ("angular acceleration",
                            "%.0f rad/s2" % (M / I)))
    print("  %-30s %14s" % ("speed at the end of travel",
                            "%.1f rad/s" % w))
    print("  %-30s %14s" % ("  at the head's edge", "%.1f m/s" % v))
    print("  %-30s %14s" % ("time to get there", "%.0f ms" % (t * 1000.0)))
    print("")
    if v > 5.0:
        print("  !! NO HAND FOLLOWS A SURFACE AT %.1f m/s WHILE PUSHING" % v)
        print("     %.0f N. The ceiling is real and unreachable at the same"
              % P.SHOVE_N)
        print("     time: a restrained-push force cannot be maintained on")
        print("     something that is no longer restrained. The true figure")
        print("     is lower and NOBODY HAS SET HOW MUCH LOWER - which is")
        print("     SHOVE_N's own question one level on.")
        print("     Everything below uses the unreachable ceiling, because")
        print("     designing to a number nobody has set is worse.")
    else:
        print("  the head arrives at %.1f m/s, which a hand can follow,"
              % v)
        print("  the ceiling is a case as well as a bound.")

    print("")
    print("-" * 72)
    print("  3. A HARD STOP, AND WHERE TO PUT IT")
    print("-" * 72)
    print("  the only free choice in a hard stop is its RADIUS: the moment")
    print("  is fixed, so the force is the moment over the arm.")
    print("")
    print("  %-14s %14s %s" % ("stop at", "force", ""))
    for r in RADII:
        print("  %11.0f mm %11.0f N %s"
              % (r, M * 1000.0 / r,
                 "<- the head's own edge" if r == edge_r() else ""))
    print("")
    print("  far out is cheaper, and the fork's arms run beside the head all")
    print("  the way to the axis, so a stop at %.0f mm is available without a"
          % STOP_R)
    print("  new part - but read section 7 before putting it there. And the")
    print("  %.1f N.m passes down the load path either way: the radius"
          % M)
    print("  changes the local force, not the moment.")

    print("")
    print("-" * 72)
    print("  4. AND A STOP THAT DECELERATES RAISES THAT MOMENT")
    print("-" * 72)
    print("  a stop that merely HOLDS takes %.1f N.m at the stop; section 7"
          % M)
    print("  is what that does to everything below it. One that swallows the")
    print("  energy in less travel has to resist more. Section 2 says the")
    print("  push has ended by the time the head arrives, so the fork passes")
    print("  the stop's moment down as a pure couple:")
    print("")
    print("  %-12s %7s %13s %12s %13s"
          % ("resisting", "x", "flange bolt", "cross bolt", "verdict"))
    for k in (1.0, 2.0, 4.0, 5.0, 10.0):
        nm = k * M
        fb, cb = flange_bolt_n(nm), yf.cross_bolt_n(nm, 0.0)
        bad = []
        if cb > yf.cross_wall_n():
            bad.append("cross bolts")
        if fb > M4_PRELOAD:
            bad.append("flange")
        print("  %9.1f N.m %6.2fx %11.0f N %10.0f N %13s"
              % (nm, k, fb, cb, "+".join(bad) if bad else "ok"))
    print("")
    print("  an M4 at a full preload is %.0f N; an M4 bearing in the %.1f mm"
          % (M4_PRELOAD, P.COL_WALL))
    print("  column wall is %.0f N. yoke-fork.py's drawn joint puts %d M4"
          % (yf.cross_wall_n(), P.FORK_CROSS_N))
    print("  through that wall into the spigot, at two levels %.0f mm apart,"
          % yf.cross_pitch())
    print("  %d of them bearing at each level for either load direction."
          % yf.cross_bolts_per_level())
    cap, which = binding_cap()
    print("")
    print("  !! %s %s OUT FIRST, at %.1f N.m - %.2fx the shove."
          % (which.upper(), "RUN" if which.endswith("s") else "RUNS",
             cap, cap / M))
    if which == "the cross bolts":
        print("     Not the stop, not the flange, not the arms: M4s bearing")
        print("     in the %.1f mm wall of the column tube." % P.COL_WALL)
    else:
        print("     The fork's plug bolts, not the cross bolts below them.")
    print("     THE STOP CANNOT BE MADE STIFFER THAN THE THING BEHIND IT.")

    print("")
    print("-" * 72)
    print("  5. SO HOW MUCH GIVE DOES IT NEED?")
    print("-" * 72)
    print("  the stop has to absorb %.1f J at no more than %.1f N.m:"
          % (energy_j(), cap))
    print("")
    print("  %-12s %12s %14s %12s"
          % ("resisting", "give", "at r=%.0f" % STOP_R, "of the range"))
    for k in (1.0, 2.0, cap / M, 5.0, 10.0):
        nm = k * M
        g = give_deg(nm)
        print("  %9.1f N.m %9.1f deg %11.0f mm %10.0f %%"
              % (nm, g, STOP_R * math.radians(g), 100.0 * g / span))
    at_cap = give_deg(cap)
    print("")
    frac = 100.0 * at_cap / span
    if frac > 25.0:
        print("  !! AT THE JOINT'S CAP THE STOP WANTS %.1f DEG, WHICH IS"
              % at_cap)
        print("     %.0f %% OF THE WHOLE TILT RANGE - %.0f mm of squash at"
              % (frac, STOP_R * math.radians(at_cap)))
        print("     r=%.0f. A rubber bumper does not do that; a spring or a"
              % STOP_R)
        print("     long crush feature does, and both cost the range they")
        print("     use. The head would spend %.0f %% of its travel on a"
              % frac)
        print("     part that exists only for the case that never happens.")
    else:
        print("  -> %.1f deg, %.0f %% of the range. A conventional bumper"
              % (at_cap, frac))
        print("     covers that.")
    hc, hwhich = held_cap()
    hg = give_deg(hc, held=True)
    print("")
    print("  !! THAT IS IF THE PUSH HAS ENDED. Held through the give as")
    print("     well, it also goes through the pivot - %.1f N.m at the"
          % turning_nm(yf.col_top()))
    print("     column top and %.0f N of shear - so %s cap the"
          % (P.SHOVE_N, hwhich))
    print("     stop at %.1f N.m, and the stop has to out-resist the push"
          % hc)
    print("     itself: %.1f deg of give, %.0f %% of the range. The"
          % (hg, 100.0 * hg / span))
    print("     unreachable ceiling, taken one step further, cannot be")
    print("     designed to at all.")

    print("")
    print("-" * 72)
    print("  6. THREE WAYS PAST IT, AND THIS PICKS NONE")
    print("-" * 72)
    print("  a. MAKE THE JOINT CARRY MORE. The cross bolts are the cap, and")
    print("     they are metal on metal - the cheapest thing here to improve.")
    print("     The spigot's own contact on the tube wall is not credited, so")
    print("     every cap here is a floor:")
    print("")
    print("  %8s %6s %11s %13s %7s %10s"
          % ("depth", "level", "caps at", "binding", "shove", "give"))
    drawn = yf.cross_bolts_per_level()
    for depth, per in ((P.FORK_PLUG_H, drawn), (100.0, drawn),
                       (P.FORK_PLUG_H, 2 * drawn), (100.0, 2 * drawn)):
        c, link = binding_cap(depth, per)
        print("  %5.0f mm %6d %7.1f N.m %13s %6.2fx %6.1f deg%s"
              % (depth, per, c, link.replace("the ", ""), c / M,
                 give_deg(c),
                 "  <- drawn" if (depth, per) == (P.FORK_PLUG_H, drawn)
                 else ""))
    print("  'level' is how many bolts bear at each of the two levels.")
    print("")
    print("  b. TAKE LESS TRAVEL. The energy IS the sweep, so a narrower")
    print("     range is a smaller stop - and the range is a human-factors")
    print("     choice nobody has held to a requirement:")
    print("")
    print("  %-16s %10s %12s %12s" % ("range", "sweep", "energy", "give"))
    for lo, hi in ((-25.0, 15.0), (-20.0, 10.0), (-15.0, 10.0),
                   (-15.0, 5.0)):
        s = math.radians(hi - lo)
        print("  %+7.0f..%+5.0f %7.0f deg %9.1f J %9.1f deg%s"
              % (lo, hi, hi - lo, energy_j(s),
                 math.degrees(energy_j(s) / cap),
                 "  <- chosen" if (lo, hi) == TILT else ""))
    print("     -> TAKEN, ADR-0010: the range is %+.0f..%+.0f. params.py"
          % TILT)
    print("        puts a seated face at -17 and a standing one at +9, and")
    print("        both are inside it. It cost a part NOTHING and cost reach")
    print("        nobody was using.")
    print("")
    print("  c. SET A SMALLER DESIGN SHOVE FOR THIS CASE. Section 2 shows")
    print("     the ceiling cannot be reached. A figure for what a hand can")
    print("     do to something that moves away would shrink every number")
    print("     here - and it is a decision, not a computation.")

    print("")
    print("-" * 72)
    print("  7. AND A STOP THAT ONLY HOLDS IS A CASE NOTHING WAS SIZED FOR")
    print("-" * 72)
    print("  the head resting on its stop at a range limit, with the design")
    print("  push at its edge. Nothing moves, so SHOVE_N applies as it")
    print("  stands - the head IS restrained - and every section below the")
    print("  head takes the push's whole lever. yoke-fork.py sized a head")
    print("  that TURNS, where the push goes through the pivot and the")
    print("  head's own inertia takes the rest:")
    print("")
    top, face = yf.col_top(), yf.col_top() + P.FORK_PLUG_T
    cb_t = yf.cross_bolt_n(turning_nm(top), P.SHOVE_N)
    cb_h = yf.cross_bolt_n(held_nm(top), P.SHOVE_N)
    fb_t, fb_h = flange_bolt_n(turning_nm(face)), flange_bolt_n(held_nm(face))
    print("  %-24s %12s %12s %16s"
          % ("", "turning", "held", "held margin"))
    print("  %-24s %8.1f N.m %8.1f N.m"
          % ("column top, Z %.1f" % top, turning_nm(top), held_nm(top)))
    print("  %-24s %10.0f N %10.0f N %8.2fx on %.0f"
          % ("  worst cross bolt", cb_t, cb_h, yf.cross_wall_n() / cb_h,
             yf.cross_wall_n()))
    print("  %-24s %10.0f N %10.0f N %8.2fx on %.0f"
          % ("  worst plug bolt", fb_t, fb_h, M4_PRELOAD / fb_h,
             M4_PRELOAD))
    print("")
    pz = plate_top()
    kt = yf.root_kt(P.FORK_ROOT_R)
    print("  the arms depend on where the stop's force lands. Per arm, at")
    print("  the plate top, Z %.1f, with the head held:" % pz)
    print("")
    print("  %-22s %11s %10s %18s"
          % ("stop", "per arm", "arm", "root, Kt %.3f" % kt))
    for name, nm in (("bears on the arms", held_nm(pz) / 2.0),
                     ("bears on the plate", turning_nm(pz) / 2.0)):
        s = arm_mpa(nm)
        print("  %-22s %7.1f N.m %9.2fx %17.2fx"
              % (name, nm, yf.PETG_F / s, yf.PETG_F / (s * kt)))
    print("")
    root_h = yf.PETG_F / (arm_mpa(held_nm(pz) / 2.0) * kt)
    print("  !! A STOP ON THE ARMS TAKES THE PRINTED ROOT TO %.2fx, against"
          % root_h)
    print("     the %.0fx the arms were sized to, so section 3's free %.0f mm"
          % (yf.SECONDARY_MARGIN, STOP_R))
    print("     position is the wrong one. Bearing on the plate, the arms")
    print("     keep exactly what yoke-fork.py sized - and the plate takes")
    print("     the stop's force instead, which nothing here checks.")
    print("  !! AND THE CROSS BOLTS FALL TO %.2fx WHEREVER THE STOP IS."
          % (yf.cross_wall_n() / cb_h))
    print("     They were %.2fx on the turning head. It is the push's lever"
          % (yf.cross_wall_n() / cb_t))
    print("     to the column top, and the joint is below everything.")

    print("")
    print("-" * 72)
    print("  8. WHERE ON THE PLATE A STOP CAN CATCH THE HEAD")
    print("-" * 72)
    print("  ADR-0010 puts the stops on the plate. The head is only %.0f mm"
          % P.HEAD_L)
    print("  deep, so a block under its BOTTOM gets at most a %.1f mm lever:"
          % (P.HEAD_L / 2.0))
    print("  %.0f N held, %.0f N at the joint's cap - on a 2.5 mm shell. An"
          % (M * 1000.0 / (P.HEAD_L / 2.0), cap * 1000.0 / (P.HEAD_L / 2.0)))
    print("  upright post beside it does better. At a limit the face LEANS,")
    print("  so the head's rounded bottom edge, %.0f mm radius, reaches out"
          % P.HEAD_EDGE_R)
    print("  furthest and meets the post first, pushing it level; the lever")
    print("  is how far below the axis that happens. Plate top Z %.1f:"
          % plate_top())
    print("")
    print("  %-6s %6s %9s %8s %8s %8s %8s %9s"
          % ("limit", "face", "X", "lever", "post", "held", "at cap",
             "over"))
    half_p, half_f = P.FORK_FLANGE / 2.0, P.FORK_PLUG_W / 2.0
    catch = {}
    for limit in TILT:
        x, z = outer_catch(limit)
        catch[limit] = (x, z)
        edge = P.FORK_PLATE_XR if x < 0 else P.FORK_PLATE_XF
        over = ("flange" if abs(x) <= half_f else
                "square" if abs(x) <= half_p else
                "grown" if abs(x) <= edge else "OFF")
        print("  %+4.0f deg %6s %6.1f mm %5.1f mm %5.1f mm %6.0f N %6.0f N %9s"
              % (limit, "rear" if limit < 0 else "front", x, -z,
                 post_height(z), M * 1000.0 / -z, cap * 1000.0 / -z, over))
    print("")
    print("  'over' is where the CONTACT lands: the %.0f mm 6061 plug flange,"
          % P.FORK_PLUG_W)
    print("  the plate's %.0f mm square core, the part grown past it for the"
          % P.FORK_FLANGE)
    print("  stops in section 9, or 'OFF' past the plate.")
    (xr, _zr), (xf, zf) = catch[TILT[0]], catch[TILT[1]]
    print("")
    print("  -> AT %+.0f deg THE FRONT meets a post at X %+.1f, %.0f mm up."
          % (TILT[1], xf, post_height(zf)))
    print("  !! AT %+.0f deg THE REAR reaches X %+.1f - past the square's %+.1f"
          % (TILT[0], xr, -half_p))
    print("     edge before the post has any thickness at all.")
    print("  a post shaped to catch the face higher up does not help: its")
    print("  root still has to stand beyond this point, and the lever falls.")
    print("")
    print("-" * 72)
    print("  9. WHAT THE PLATE HAS TO GROW BY")
    print("-" * 72)
    lever = min(-z for _x, z in catch.values())
    lo, hi = M * 1000.0 / lever, cap * 1000.0 / lever
    print("  the post's peak force is the stop's own choice: at least the")
    print("  held push, %.0f N, and at most what the joint's cap lets it" % lo)
    print("  resist, %.0f N - section 5's %.1f deg of give - taken here on the"
          % (hi, give_deg(cap)))
    print("  shorter of the two levers. Screening thickness: plain root")
    print("  bending, %.0fx on PETG's %.0f MPa, printed with the plate."
          % (yf.SECONDARY_MARGIN, yf.PETG_F))
    print("")
    print("  %-7s %6s %7s %8s %7s %8s %7s %7s"
          % ("peak", "wide", "rear t", "reach", "front t", "reach",
             "PETG", "6061"))
    width_y = yf.fork_width(P.FORK_ARM_T)
    half_f = P.FORK_PLUG_W / 2.0
    heavy, light, grow, front_fits = 0.0, 1e9, [], []
    for f in (lo, hi):
        for w in POST_W:
            rows = post_reach(f, w)
            petg = sum(max(0.0, e - half_p) * width_y * P.FORK_FLANGE_T
                       + w * t * h for _l, t, h, e in rows)
            al = sum(max(0.0, e - half_f) for _l, _t, _h, e in rows) * (
                P.FORK_PLUG_W * P.FORK_PLUG_T)
            g_petg = petg * part_mass.PETG / 1000.0
            g_al = al * part_mass.AL6061 / 1000.0
            heavy, light = max(heavy, g_petg + g_al), min(light, g_petg)
            (_lr, tr, _hr, er), (_lf, tf, _hf, ef) = rows
            grow.append(er - half_p)
            front_fits.append((f, ef <= half_p))
            print("  %5.0f N %3.0f mm %4.1f mm %5.1f mm %4.1f mm %5.1f mm"
                  " %5.0f g %5.0f g" % (f, w, tr, er, tf, ef, g_petg, g_al))
    print("")
    print("  'reach' is how far from the axis the plate must run; the square")
    print("  runs %.1f and the flange %.1f. PETG is the plate's full-width"
          % (half_p, half_f))
    print("  strips past the square plus both posts; 6061 is the flange grown")
    print("  to reach under both posts, which only matters if they are to")
    print("  stand on metal.")
    print("")
    held_fits = all(ok for f, ok in front_fits if f == lo)
    cap_fits = any(ok for f, ok in front_fits if f == hi)
    assert held_fits and not cap_fits, "the front's verdict below is stale"
    print("  -> THE REAR ALWAYS GROWS, by %.0f to %.0f mm with the peak and"
          % (min(grow), max(grow)))
    print("     the width. The front fits inside the square for a held-push")
    print("     post; sized to the joint's cap it outgrows it too.")
    print("  -> THE PRICE: %.0f to %.0f g, high up; a tab under each post"
          % (light, heavy))
    print("     instead of a full-width strip is less.")

    (_l, tr, _h, er), (_l, tf, _h, ef) = post_reach(
        hi if D.TILT_STOP_PEAK == "joint cap" else lo, D.TILT_STOP_POST_W)
    assert er <= P.FORK_PLATE_XR and ef <= P.FORK_PLATE_XF, \
        "params.FORK_PLATE_XR/XF no longer cover the chosen posts"
    print("")
    print("  CHOSEN, decisions.py: posts %.0f mm wide, built for the %s."
          % (D.TILT_STOP_POST_W, D.TILT_STOP_PEAK))
    print("  They need %.1f mm behind the axis and %.1f ahead; the plate runs"
          % (er, ef))
    print("  to %.1f and %.1f (params), and the CAD builds it. The flange is"
          % (P.FORK_PLATE_XR, P.FORK_PLATE_XF))
    print("  unchanged, so the posts stand on PETG past its %.1f edge." % half_f)
    plate_under_posts(hi if D.TILT_STOP_PEAK == "joint cap" else lo)

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  - it DESIGNS NO STOP. No feature, no material and no travel is")
    print("    chosen, and the stop's own structure is not sized. Section 7")
    print("    says where it should not go.")
    print("  - the cross bolts are credited in BEARING ONLY. The spigot's")
    print("    contact on the tube wall carries load too and is not counted,")
    print("    so every joint cap here is a floor.")
    print("  - the plate is screened in sections 8 and 9 for where a stop can")
    print("    land and how far it must grow, not sized: the post's root")
    print("    fillet, layer direction and joint to the plate are not designed.")
    print("  - section 10 fails the unsupported plate; flange growth alone")
    print("    does not establish a clamped load path or a 3x repair.")
    print("  - the shell where a post meets it - a line contact on its %.0f mm"
          % P.HEAD_EDGE_R)
    print("    edge radius, 2.5 mm thick - is not checked.")
    print("  - the %.1f J ceiling is unreachable and this study says so in"
          % energy_j())
    print("    section 2, then uses it anyway. Designing to an unreachable")
    print("    bound is conservative; designing to a number nobody set is")
    print("    not conservative, it is arbitrary.")
    print("  - the stop is taken as CONSTANT-FORCE over its give. A rubber")
    print("    bumper is nothing of the kind - it stiffens as it crushes, so")
    print("    a real one needs more travel than these figures for the same")
    print("    peak, not less.")
    print("  - the inertia is of the MODELLED head, and four of its five")
    print("    parts carry assigned masses. It affects only how FAST the")
    print("    head arrives, not how much energy it brings.")
    print("  - nothing here covers the head being pulled, hung on, or")
    print("    struck by something that is not a hand.")
    print("=" * 72)


if __name__ == "__main__":
    main()
