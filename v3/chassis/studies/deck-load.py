"""Is deck 1 thick enough, and what actually decides that?

ADR-0004 chose 6061-T6 sheet by comparing it with a tiled PETG deck. That is a
comparison, not a sizing, and the record says so. This sizes it, and derives
the design case every mast study checks against.

Five cases, each closed form, each with its assumption named. None of this is
plate theory; the strips ignore the two-way action a real plate has. Case 4
is the one that sizes the sheet: v3 stands on its drive tyres at the rear and
two casters in front (ADR-0030), and the mast's base plug stands on the
T-spine's pad (ADR-0031), so a fore-aft couple reaches the front casters
through deck 1 alone, forward of the pad, and the drive axle through the
T-spine, behind it (spine-loads.py). Its statics here are the nominal the
v3.9 FEA's stress gathers above. Case 5 takes both of the cases the base
plates answer to at every heading, and its load cases are the ones
spine-loads.py, caster-dropout-fixing.py and mast-foot-fixing.py read.

Standalone: imports no CAD, builds nothing. Geometry from params.py and
print-geometry.json; masses from print-plan.py so there is one source.
"""

import collections
import functools
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

_spec = importlib.util.spec_from_file_location(
    "print_plan", os.path.join(HERE, "print-plan.py"))
pp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pp)

G = 9.81
DECK_T_MODEL = P.DECK_T             # deck 1 as modelled
PETG_DECK_T = 8.0                   # the printed deck ADR-0004 rejected
CANDIDATES = (3.0, 4.0, 5.0, 6.0)
YIELD = P.MATERIALS["6061-T6 aluminium"]["yield_mpa"]

# Support layout. The deck's hard support near the centre is the T-SPINE:
# its pad under the base plug, X +-SPINE_PAD_X1 and as wide as its stem, and
# its cross-bar on the drive axle, SPINE_W along X, which caps both dropout
# plates. The casters carry the front corners.
PAD_X1, STEM_HALF_Y = P.SPINE_PAD_X1, P.SPINE_STEM_W / 2
BAR_X0 = P.AXLE_X - P.SPINE_W / 2          # the cross-bar's rear edge
CAST_F = P.CASTER_F
MAST_FOOT = P.MAST_FOOT
HEAD_Z = P.HEAD_Z                   # push height: the head's centre
DECK_TOP = P.DECK_Z + DECK_T_MODEL

# Parts whose CG sits under deck 1's underside but which hang from it, so
# their weight bends the plate: the rear guards on their screws (ADR-0032),
# the front cliff pair on their printed blocks, screwed up into it through
# their sleeves (ADR-0034), and the bumper placeholder under its front edge,
# whose mount is not designed and which nothing else would hold. Each part
# here is in the model, and so is each fastener HUNG_SCREWS names.
HUNG = ("RearGuard_L", "RearGuard_R", "RearGuardInserts",
        "Cliff_L", "Cliff_R", "CliffBlock_L", "CliffBlock_R", "CliffSleeves",
        "Bumper")
HUNG_SCREWS = ("CliffBolt_",)


def hangs(name):
    """Whether a part under deck 1's underside hangs from it."""
    return name in HUNG or name.startswith(HUNG_SCREWS)

# A person pushing a FREE-STANDING robot is bounded: past a certain force it
# tips instead of loading its own structure any further. But which bound? The
# support polygon is not a circle, so the reaction point can travel further in
# some headings than others, and a caster's contact sits TRAIL either side of
# its pivot depending on which way it last rolled. The SMALLEST of those is when
# the robot tips first - a stability figure. The LARGEST is how hard it can be
# pushed before it goes over, and that is the one the structure has to survive.
# The first version of this study used the smallest, which is backwards.
DYNAMIC_FACTOR = P.SHOVE_FACTOR
PACKED_KG, PACKED_CG_Z, PACKED_CG_X = (P.PACKED_KG, P.PACKED_CG_MM,
                                       P.PACKED_CG_X)
TRAIL, HALF_TRACK = P.CASTER_TRAIL, P.TRACK / 2.0
# v2's base FEA (build/fea-base-v2.md, "By hand"): deck 1's far field over
# its hand nominal across the wells, the least and the most of its rows in
# both joint models. v2 is frozen, and there its spine's ears doubled deck 1,
# which v3's T-spine does not do forward of the pad: a guide to v3, not v3's.
V2_FAR_OVER_NOMINAL = (0.73, 0.85)
# params.MAST_DESIGN_NM and MAST_TIP_N are this study's result, copied back
# there so the mast studies can check against them. Keep them in step.


def geom():
    with open(paths.PRINT_GEOMETRY) as f:
        return json.load(f)["parts"]


def volumes():
    with open(paths.MODEL_VOLUMES) as f:
        return json.load(f)["parts"]


def corrected_masses(pg):
    """part_mass.py's rule for every part it covers, deck 1 as the sheet."""
    return {n: pp.mass_of(n, pg[n])
            for n in list(pp.SHELL) + list(pp.SOLID) + list(pp.METAL)}


def strip_stress(moment_nmm, width_mm, t):
    return moment_nmm / (width_mm * t * t / 6.0)


def contact_x(end):
    """How far from the axle line the near support reacts, forward (end +1)
    or backward (-1): each caster's contact one trail out from its pivot.
    Backward it is the drive axle itself, 0."""
    rolled = math.pi if end > 0 else 0.0        # away from that end
    return max(end * (x - P.AXLE_X) for x, _y in P.support(rolled))


def section_x(end):
    """Deck 1's section toward an end, as a distance from the axle line: where
    the T-spine stops, the pad's front edge forward and the cross-bar's rear
    edge backward. None when the near support does not stand beyond it, so
    its reaction reaches the axle or the plug through the T-spine, not
    deck 1: backward, the near support is the axle itself."""
    edge = end * ((PAD_X1 if end > 0 else BAR_X0) - P.AXLE_X)
    return edge if contact_x(end) > edge else None


def design_edge_moment(end):
    """N.mm across deck 1's section in the design case, statically
    consistent, or None where deck 1 is not in the path. At the tip the near
    support carries the robot's whole weight, the far one having lifted, and
    the x2 for a shove doubles every load of that state - the weight's
    reaction with it."""
    edge = section_x(end)
    if edge is None:
        return None
    return DYNAMIC_FACTOR * PACKED_KG * G * (contact_x(end) - edge)


def held_edge_moment_per_n(end):
    """N.mm across the same section per N of push at the head, on a base
    held down at its wheels - the restrained shove's case - or None. Statically
    determinate: the wheels stand on the axle line and carry no moment, so
    the near casters carry the push's couple about it. Pushed backward there
    is nothing behind the axle to carry it: held at its wheels the base still
    tips, at the free-standing push, so no held case exists that way."""
    edge, x_c = section_x(end), contact_x(end)
    if edge is None or x_c <= 0.0:
        return None
    return HEAD_Z * (1.0 - edge / x_c)


def edge_width(end=1):
    """Deck 1's width at its section toward an end: between the wheel wells
    where they cut it, otherwise its outline's."""
    x = P.AXLE_X + end * (section_x(end) or 0.0)
    if abs(x - P.AXLE_X) < P.WELL_X:
        return 2 * P.WELL_Y
    return 2 * P.half_width(x)


def deck_yield_push(t):
    """The push at the head, N, at which deck 1's section of a t mm deck
    reaches yield on a base held down at its wheels, from its worse end.
    restrained-push.py and mast-foot-fixing.py quote it."""
    pushes = [YIELD * edge_width(e) * t * t / 6.0 / held_edge_moment_per_n(e)
              for e in (1, -1) if held_edge_moment_per_n(e) is not None]
    assert pushes, "no held-down case loads deck 1"
    return min(pushes)


def free_tip_push(end):
    """The push at the head, N, that tips the free-standing robot over its
    support toward an end, with its contacts trailing inward."""
    rolled = 0.0 if end > 0 else math.pi        # toward that end
    edge = end * max(end * x for x, _y in P.support(rolled))
    return PACKED_KG * G * end * (edge - PACKED_CG_X) / HEAD_Z


def support_margins(n=7200):
    """How far the ground reaction point can travel from the CG, per heading.

    Pushing horizontally moves that point away from the CG; the robot tips when
    it leaves the support polygon. Returns (smallest, largest, heading of the
    largest). The smallest takes every caster contact TRAIL nearer the centre
    than its pivot, the largest TRAIL further out - a caster trails whichever
    way it last rolled, so both are ordinary states, not contrived ones.
    """
    lo, hi, at = 1e9, -1e9, 0.0
    for i in range(n):
        nx, ny = math.cos(i * math.tau / n), math.sin(i * math.tau / n)
        base = max(x * nx + y * abs(ny) for _name, x, y in P.CASTER_PAIRS)
        drive = P.AXLE_X * nx + HALF_TRACK * abs(ny)
        cg = PACKED_CG_X * nx
        lo = min(lo, max(drive, base - TRAIL) - cg)
        out = max(drive, base + TRAIL) - cg
        # A heading and its mirror tie exactly; keep the first, or the
        # heading reported flips on a last-digit change.
        if out > hi + 1e-9:
            hi, at = out, i * 360.0 / n
    return lo, hi, at


# ------------------------------------------- the load cases, every heading
# Every base plate the mast's couple crosses answers to two cases (ADR-0018,
# ADR-0019): the free-standing tip doubled, and the restrained shove. Both
# are built here at every heading, as each floor contact's force, so the
# studies that check the plates read them from one place.
W_N = PACKED_KG * G
HEADINGS = range(360)       # deg from straight ahead, toward the left, +Y
WHEELS, CASTERS = ("TL", "TR"), ("CL", "CR")
NAMES = {"TL": "the left tyre", "TR": "the right tyre",
         "CL": "the left caster", "CR": "the right caster"}
# The restraints that reach the held shove (ADR-0019, restrained-push.py).
# Held down at its drive wheels, the casters resting on the floor, it holds a
# push forward; the drive axle is the support's rear edge, so pushed backward
# it needs its casters pinned, the drive wheels resting. Pinned at all four,
# it holds any push, and any of its contacts can pull.
HELD_AT_WHEELS = "held at its drive wheels"
PINNED_AT_CASTERS = "pinned at its casters"
PINNED_DOWN = "pinned at all four"

LoadCase = collections.namedtuple(
    "LoadCase", "kind deg trail restraint share push R at k")
LoadCase.__doc__ = """One load state: kind "design" or "shove", the heading
in degrees, the casters' trail state, the restraint and how the side couple
splits, the push at the head N, each contact's force N (up positive), each
contact's (x, y), and the factor on the weight - 2 in the design case."""


def heading(deg):
    a = math.radians(deg)
    return (math.cos(a), math.sin(a))


def trail_states(u):
    """The ways each caster's contact can stand one trail off its pivot, as
    (name, unit vector from the pivot), both casters alike, for a push along
    the unit vector u. A caster trails behind the way it last rolled, so each
    is an ordinary state."""
    return (("trailing back", (-1.0, 0.0)),          # after driving forward
            ("trailing forward", (1.0, 0.0)),        # after a reverse
            ("toward the push", (-u[0], -u[1])),     # pressed in along it
            ("away from the push", (u[0], u[1])))    # rolled toward the pusher


def contact_points(t):
    """{contact: (x, y)}: the drive tyres' on the axle line, and each
    caster's one trail along the unit vector t off its pivot."""
    (xr, yr), (xl, yl) = P.DRIVE_CONTACTS
    out = {"TR": (xr, yr), "TL": (xl, yl)}
    for name, (x, y) in zip(("CR", "CL"), P.CASTERS):
        out[name] = (x + TRAIL * t[0], y + TRAIL * t[1])
    return out


def _ray_exit(at, origin, d):
    """Where the ray from origin along the unit vector d leaves the support
    of the contacts at: (distance mm, the two contacts at the ends of that
    edge, how far along it from the first, 0 to 1)."""
    names = {(round(x, 9), round(y, 9)): n for n, (x, y) in at.items()}
    hull = P.support_polygon(list(at.values()))
    best = None
    for a, b in zip(hull, hull[1:] + hull[:1]):
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        ax, ay = a[0] - origin[0], a[1] - origin[1]
        s = (ax * ey - ay * ex) / den
        k = (ax * d[1] - ay * d[0]) / den
        if s > 1e-9 and -1e-9 <= k <= 1 + 1e-9 and (best is None
                                                     or s < best[0]):
            best = (s, a, b, min(1.0, max(0.0, k)))
    s, a, b, k = best
    return (s, names[(round(a[0], 9), round(a[1], 9))],
            names[(round(b[0], 9), round(b[1], 9))], k)


def tip_state(deg, trail):
    """The free-standing robot at the point of tipping when pushed level at
    the head toward heading deg: (the push N, {contact: N}, {contact: (x,
    y)}). The push moves the floor's reaction from under the CG along the
    heading, and the robot tips when it reaches the support's edge; the
    contacts at the ends of that edge then carry its whole weight."""
    at = contact_points(trail[1])
    s, na, nb, k = _ray_exit(at, (PACKED_CG_X, 0.0), heading(deg))
    r = dict.fromkeys(at, 0.0)
    r[na] += W_N * (1.0 - k)
    r[nb] += W_N * k
    return W_N * s / HEAD_Z, r, at


def tip_push_down(deg, trail, beta):
    """The level part of a push at the head, N, that tips the free-standing
    robot toward heading deg when the push also leans beta deg below the
    level: its downward part bears at the head, over the mast's axis, and
    steadies the robot. None where the push's line meets the floor inside
    the support, so that it cannot tip the robot at all."""
    if beta == 0:
        return tip_state(deg, trail)[0]
    u, at = heading(deg), contact_points(trail[1])
    tb = math.tan(math.radians(beta))
    q = (HEAD_Z / tb * u[0], HEAD_Z / tb * u[1])     # the line on the floor
    if P.support_margin(list(at.values()), q) > 0.0:
        return None
    g = (PACKED_CG_X, 0.0)
    span = math.hypot(q[0] - g[0], q[1] - g[1])
    s = _ray_exit(at, g, ((q[0] - g[0]) / span, (q[1] - g[1]) / span))[0]
    lam = s / span
    return W_N * lam / ((1.0 - lam) * tb)


def held_states(deg, trail, push=P.SHOVE_N):
    """The held shove at heading deg on each restraint that holds it there,
    as [(restraint, share, {contact: N}, {contact: (x, y)})].

    The fore-aft couple and the weight are statics between the axle line
    and the casters' station. The side couple splits between the wheels and
    the casters by how the plates twist, which only an FEA finds, so both
    ends of what the restraint allows are returned: the casters taking none
    of it, and as much as they can while each resting contact still presses
    on the floor - all of it, where that limit is not reached."""
    u, at = heading(deg), contact_points(trail[1])
    x_t, x_c = P.AXLE_X, at["CL"][0]
    f_c = (HEAD_Z * push * u[0] + W_N * (PACKED_CG_X - x_t)) / (x_c - x_t)
    f_t = W_N - f_c
    m = HEAD_Z * push * u[1]                # N.mm about X, the left side up
    y_l, y_r = at["CL"][1], at["CR"][1]
    half = P.TRACK / 2.0

    def split(lam):
        m_c = lam * m
        m_t = m - m_c
        return {"TL": f_t / 2.0 + m_t / (2.0 * half),
                "TR": f_t / 2.0 - m_t / (2.0 * half),
                "CL": (m_c - y_r * f_c) / (y_l - y_r),
                "CR": (y_l * f_c - m_c) / (y_l - y_r)}

    shares = []
    if f_c >= 0.0:                  # the casters rest; the wheels can pull
        cap = (y_l if m > 0 else y_r) * f_c
        hi = 1.0 if abs(m) < 1e-9 else min(1.0, cap / m)
        shares += [(HELD_AT_WHEELS, 0.0)] + (
            [(HELD_AT_WHEELS, hi)] if hi > 1e-9 else [])
    if f_t >= 0.0:                  # the wheels rest; the casters can pull
        lo = 0.0 if abs(m) < 1e-9 else max(0.0, 1.0 - half * f_t / abs(m))
        shares += [(PINNED_AT_CASTERS, lo), (PINNED_AT_CASTERS, 1.0)]
    shares += [(PINNED_DOWN, 0.0), (PINNED_DOWN, 1.0)]     # any can pull
    return [(res, _share(res, lam), split(lam), at) for res, lam in shares]


def _share(restraint, lam):
    """How a held shove's side couple splits, in words."""
    if lam < 1e-9:
        return "the wheels taking the twist"
    if lam > 1.0 - 1e-9:
        return "the casters taking the twist"
    return ("the far caster lifting" if restraint == HELD_AT_WHEELS
            else "the far wheel lifting")


def _tipping(r):
    """The contacts a tip state stands on, in words: each carrying a per
    cent or more of the weight, so a push within a hair of a corner is said
    to tip about it."""
    on = [n for n in ("CL", "CR", "TL", "TR") if r[n] > 0.01 * W_N]
    if set(on) == set(CASTERS):
        return "tipping about the front casters"
    if set(on) == set(WHEELS):
        return "tipping about the drive axle"
    return "tipping about " + " and ".join(NAMES[n] for n in on)


@functools.lru_cache(maxsize=None)
def load_cases(kind):
    """Every load state of a kind, "design" or "shove", at every heading and
    in every trail state: the design case is the free-standing tip there with
    the push and the weight doubled (ADR-0018), and the shove 515 N at the
    head on whichever restraint holds it, at both ends of its side couple's
    split."""
    out = []
    for deg in HEADINGS:
        for trail in trail_states(heading(deg)):
            if kind == "design":
                push, r, at = tip_state(deg, trail)
                k = DYNAMIC_FACTOR
                out.append(LoadCase(kind, deg, trail[0], "free-standing",
                                    _tipping(r), k * push,
                                    {n: k * v for n, v in r.items()}, at, k))
            else:
                out += [LoadCase(kind, deg, trail[0], res, share, P.SHOVE_N,
                                 r, at, 1.0)
                        for res, share, r, at in held_states(deg, trail)]
    return tuple(out)


def worst(stress, kind):
    """The worst a member sees, over every load state of a kind: (its
    figure, the state), or (None, None) where no state loads it. stress
    takes a LoadCase and returns a figure, or None where it is not loaded.
    A heading and its mirror tie; the first, toward the left, is kept."""
    best, at = None, None
    for c in load_cases(kind):
        s = stress(c)
        if s is not None and (best is None or s > best + 1e-9):
            best, at = s, c
    return best, at


def describe(c):
    """A load state in words, as two lines: its heading and trail state,
    then its restraint and how it shares."""
    return ("%d deg, %s," % (c.deg, c.trail),
            "%s, %s" % (c.restraint, c.share))


@functools.lru_cache(maxsize=None)
def part_weights():
    """(N, X) of every part of the robot, at one g, from the model."""
    pg, mv = geom(), volumes()
    fixed = corrected_masses(pg)
    return tuple((fixed.get(n, p["kg"]) * G, p["x"]) for n, p in mv.items())


@functools.lru_cache(maxsize=None)
def weight_beyond(x, end):
    """The weight of the parts beyond station x toward an end, N, and its
    moment about x, N.mm, both at one g: what a section's free body on that
    side carries besides its contacts. The model is mirror-symmetric, so
    they add no twist."""
    ws = [(w, end * (xi - x)) for w, xi in part_weights()
          if end * (xi - x) > 0.0]
    return sum(w for w, _a in ws), sum(w * a for w, a in ws)


def larger(m, extra):
    """m, or m with extra added where that makes it larger in size: the
    weight beyond a section counted where it adds to the moment there, and
    left out where it takes some back."""
    return m + extra if abs(m + extra) > abs(m) else m


@functools.lru_cache(maxsize=None)
def spine_loads():
    """spine-loads.py, for St Venant's constant and von Mises. Loaded once,
    when first asked for: it loads this study in turn, for the load
    cases."""
    spec = importlib.util.spec_from_file_location(
        "spine_loads", paths.study("spine-loads.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def restrained_push():
    """restrained-push.py, for the head's corners over its tilt."""
    spec = importlib.util.spec_from_file_location(
        "restrained_push", paths.study("restrained-push.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod



def deck_edge_mpa(c, t=DECK_T_MODEL):
    """Deck 1's section at the T-spine pad's front edge in load state c, for
    a t mm sheet, MPa: (nominal, its whole width bending and twisting, von
    Mises; each caster's moment on the half of the section on its side, with
    no share across the centreline). The casters bring their load in at Y
    +-CASTER_YF, outside the pad's width, so a twist forward of the pad is
    carried by the two halves bending opposite ways at least as much as by
    the whole width twisting."""
    x_e = PAD_X1
    wm = c.k * weight_beyond(x_e, 1)[1]
    own = [c.R[n] * (c.at[n][0] - x_e) for n in CASTERS]
    twist = sum(c.R[n] * c.at[n][1] for n in CASTERS)
    b = edge_width(1)
    z = b * t * t / 6.0
    sl = spine_loads()
    nominal = sl.vm(larger(sum(own), -wm) / z,
                    twist * t / sl.torsion_j(b, t))
    half = max(abs(larger(m, -wm / 2.0)) for m in own) / (z / 2.0)
    return nominal, half


def deck_yield_push_held(t=DECK_T_MODEL):
    """The push at the head, N, at which deck 1's section at the pad's front
    edge reaches yield on its near half, at the held shove's worst heading,
    trail state and restraint: the held shove of Case 5 grown until it
    yields, the weight with it."""
    def peak(push):
        return max(deck_edge_mpa(LoadCase("shove", d, tr[0], res, sh, push,
                                          r, at, 1.0), t)[1]
                   for d in HEADINGS for tr in trail_states(heading(d))
                   for res, sh, r, at in held_states(d, tr, push))
    lo, hi = 0.0, 20.0 * P.SHOVE_N
    for _ in range(30):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if peak(mid) < YIELD else (lo, mid)
    return hi


def design_audit(hi, at, design):
    """Print what the design case rests on: whether its margin is the
    support's largest with each caster swivelling on its own, and what the
    push's height, its angle and the robot's mass do to it."""
    lever = (HEAD_Z - DECK_TOP) / 1000.0
    piv = max(math.hypot(x - PACKED_CG_X, y) for x, y in P.CASTERS)
    away = ("away from the push", heading(at))
    p_ray = tip_state(at, away)[0]
    print("")
    print("  THE DESIGN CASE, AUDITED")
    print("  - its margin is the farthest any floor contact can stand from the")
    print("    CG: a front caster's pivot, %.1f mm off, and its contact one"
          % piv)
    print("    trail further out along that line, %.1f mm. Each caster swivels"
          % (piv + TRAIL))
    print("    on its own, as caster-stability.py's bound() takes them, so the")
    print("    near one trailing straight out along the push reaches it. Cast")
    print("    along the push to the support's edge at %.0f deg, that state"
          % at)
    print("    tips at %.1f N, the same." % p_ray)
    print("  - it is reached only with the near caster held from rolling. At")
    print("    the tip that caster carries the robot's whole weight and the")
    print("    push's whole force, and on carpet it rolls on at %.1f N, so the"
          % (P.ROLL_MU * W_N))
    print("    %.1f N tip needs a sill under it or a jam: the states the list"
          % p_ray)
    print("    below says still tip.")
    rp = restrained_push()
    top = max(z for _x, _y, z in rp.HEAD_CORNERS)
    m_top = DYNAMIC_FACTOR * W_N * hi / 1000.0 * (top - DECK_TOP) / top
    print("  - its push is at the head's centre, Z %.0f. At the head's highest"
          % HEAD_Z)
    print("    corner, Z %.0f with the head tilted %.0f deg, the same tip puts"
          % (top, rp.HEAD_TILT))
    print("    %.1f N.m on deck 1, %.1f %% more."
          % (m_top, 100.0 * (m_top / design - 1.0)))
    print("  - its push is level. Leaning down as well, the push's downward")
    print("    part bears over the mast's axis and steadies the robot, so the")
    print("    tip needs more of it, at its most stable heading:")
    print("")
    print("      %-18s %14s %16s" % ("below the level", "level part",
                                     "on deck 1, x%.0f" % DYNAMIC_FACTOR))
    headings = list(HEADINGS) + [at, 360.0 - at]
    grow = {}
    for beta in (0, 15, 30, 45):
        p_h = max(v for v in (tip_push_down(d, tr, beta) for d in headings
                              for tr in trail_states(heading(d)))
                  if v is not None)
        grow[beta] = DYNAMIC_FACTOR * p_h * lever
        print("      %-18s %12.1f N %12.1f N.m" % ("%d deg" % beta, p_h,
                                                 grow[beta]))
    r0 = _ray_exit(contact_points(away[1]), (0.0, 0.0), heading(at))[0]
    near = min(_ray_exit(contact_points(tr[1]), (0.0, 0.0), heading(d))[0]
               for d in HEADINGS for tr in trail_states(heading(d)))
    print("    so it grows %.0f %% at 30 deg below the level and %.0f %% at 45."
          % (100.0 * (grow[30] / grow[0] - 1.0),
             100.0 * (grow[45] / grow[0] - 1.0)))
    print("    Steeper than %.1f deg at that heading, and %.1f deg at every one,"
          % (math.degrees(math.atan(HEAD_Z / r0)),
             math.degrees(math.atan(HEAD_Z / near))))
    print("    the push's line meets the floor inside the support and no tip")
    print("    bounds it: only the person does, the restrained shove.")

    def far(cg_x):
        return max(math.hypot(x - cg_x, y) for x, y in P.CASTERS) + TRAIL
    print("  - its mass is the model's, %.2f kg, not weighed. The tip grows"
          % PACKED_KG)
    print("    with the weight: each kilogram more at the same CG adds %.1f %%,"
          % (100.0 / PACKED_KG))
    print("    and the CG 10 mm further back %.1f %% more."
          % (100.0 * (far(PACKED_CG_X - 10.0) / far(PACKED_CG_X) - 1.0)))
    print("  - its lever is the head's height over deck 1, %.3f m, for the"
          % lever)
    print("    column and the plug. The plates below take their loads from the")
    print("    floor's reactions, so theirs is the head's whole height, %.3f m"
          % (HEAD_Z / 1000.0))
    print("    (Case 5).")


def every_heading():
    """Print Case 5, deck 1's section over every heading in both cases, and
    return its margins: ((nominal design, nominal shove), (near half design,
    near half shove))."""
    print("")
    print("CASE 5  EVERY HEADING - the two cases every base plate answers to")
    print("-" * 72)
    print("  each is taken at every heading from 0 to 359 deg, 0 straight")
    print("  ahead, with each caster's contact one trail off its pivot in four")
    print("  states: trailing back, as after driving forward; trailing")
    print("  forward, after a reverse; toward the push, as once the base has")
    print("  pressed in along it; and away from the push, as when it last")
    print("  rolled toward the pusher.")
    print("    the design case: the free-standing robot at the point of")
    print("    tipping at that heading, its weight on the contacts it tips")
    print("    about, the push and the weight both doubled (ADR-0018).")
    print("    the held shove, %.0f N at the head, on the restraint that"
          % P.SHOVE_N)
    print("    reaches that heading (ADR-0019):")
    held_max = math.degrees(math.acos(
        -W_N * (PACKED_CG_X - P.AXLE_X) / (HEAD_Z * P.SHOVE_N)))
    pinned = sorted(math.degrees(math.acos(
        W_N * (xc - PACKED_CG_X) / (HEAD_Z * P.SHOVE_N)))
        for xc in (P.CASTER_F - TRAIL, P.CASTER_F + TRAIL))
    print("      %s, the casters resting, within %.1f deg"
          % (HELD_AT_WHEELS, held_max))
    print("      of ahead; %s, the wheels resting, past %.1f to"
          % (PINNED_AT_CASTERS, pinned[0]))
    print("      %.1f deg off ahead as the casters trail, round to straight"
          % pinned[1])
    print("      back; and %s, at every heading." % PINNED_DOWN)
    print("    its side couple splits between the wheels and the casters by")
    print("    how the plates twist, which only an FEA finds, so both ends of")
    print("    what the restraint allows are taken: the casters carrying none")
    print("    of it, and as much as they can with each resting contact down,")
    print("    or all of it where every contact is pinned.")
    print("  the push's own force leaves at the floor, and its arm up to each")
    print("  plate takes some of the moment there back, so it is left out of")
    print("  every member: the conservative end. The parts beyond a section")
    print("  weigh on it, counted where its support pulls and left out where")
    print("  it pushes.")
    print("")
    print("  deck 1 at the pad's front edge, X %+.0f, %.0f mm wide:"
          % (PAD_X1, edge_width(1)))
    print("    %-28s %25s %25s" % ("", "the design case", "the held shove"))
    out, why = [], []
    for i, label in ((0, "nominal, bending and twist"),
                     (1, "each caster on its own half")):
        d, cd = worst(lambda c, i=i: deck_edge_mpa(c)[i], "design")
        s, cs = worst(lambda c, i=i: deck_edge_mpa(c)[i], "shove")
        out.append((YIELD / d, YIELD / s))
        why.append((label, cd, cs))
        print("    %-28s %6.1f MPa %5.2fx %3d deg %6.1f MPa %5.2fx %3d deg"
              % (label, d, YIELD / d, cd.deg, s, YIELD / s, cs.deg))
    for label, cd, cs in why:
        print("    %s:" % label)
        for kind, c in (("design", cd), ("shove", cs)):
            first, second = describe(c)
            print("      %-7s %s" % (kind, first))
            print("      %-7s %s" % ("", second))
    print("  each caster on its own half, under the held shove, by restraint:")
    for res in (HELD_AT_WHEELS, PINNED_AT_CASTERS, PINNED_DOWN):
        s, c = worst(lambda c, res=res: (deck_edge_mpa(c)[1]
                                         if c.restraint == res else None),
                     "shove")
        print("    %-28s %6.1f MPa %5.2fx %3d deg, %s"
              % (res, s, YIELD / s, c.deg, c.share))
    print("  the casters bring their load in at Y +-%.0f, outside the pad's"
          % P.CASTER_YF)
    print("  Y +-%.0f, and only %.0f mm ahead of it at the most, so a twist"
          % (STEM_HALF_Y, max(P.CASTER_F + TRAIL - PAD_X1, 0.0)))
    print("  forward of the pad bends the section's two halves opposite ways")
    print("  more than it twists the whole: the near half is the harsher")
    print("  reading. Both are nominal, with no stress raiser: the pad's")
    print("  corners, where the casters' load turns into it, gather it above")
    print("  both, and the v3.9 FEA's far field replaces them.")
    half_s = out[1][1]
    other = worst(lambda c: (deck_edge_mpa(c)[1] if c.restraint == PINNED_DOWN
                             and c.share == _share(PINNED_DOWN, 0.0)
                             else None), "shove")[0]
    lo, hi = V2_FAR_OVER_NOMINAL
    print("  the near half's least, %.2fx, is conservative against the far"
          % half_s)
    print("  field: it takes the casters carrying the whole side couple on a")
    print("  base pinned at all four, one end of the split; at the other end,")
    print("  the wheels taking it, the near half's least is %.2fx." % (
        YIELD / other))
    print("  v2's base FEA put deck 1's far field at %.2f to %.2f of its hand"
          % (lo, hi))
    print("  nominal (fea-base-v2.md), where its spine's ears doubled deck 1,")
    print("  which v3's T-spine does not do forward of the pad; on those ratios")
    print("  the near half's far field would be about %.2f to %.2fx, a guide"
          % (half_s / hi, half_s / lo))
    print("  and not v3's figure. Neither reading bounds the peak at the pad's")
    print("  corners.")
    print("")
    back = [c for c in load_cases("shove") if c.deg == 180]
    print("  PUSHED STRAIGHT BACK the held shove needs its casters pinned:")
    for trail in ("trailing back", "trailing forward"):
        c = next(c for c in back if c.trail == trail)
        print("    %-17s the casters pull down with %5.0f N between them,"
              % (trail, -(c.R["CL"] + c.R["CR"])))
        print("    %-17s the drive wheels press on the floor with %5.0f N"
              % ("", c.R["TL"] + c.R["TR"]))
    nb = max(deck_edge_mpa(c)[0] for c in back)
    hb = max(deck_edge_mpa(c)[1] for c in back)
    print("  forward of the pad deck 1 carries the casters' pull back to the")
    if abs(nb - hb) < 1e-6:
        print("  plug, bending the other way, at %.2fx, nominal and on its near"
              % (YIELD / nb))
        print("  half alike, at the worse trail.")
    else:
        print("  plug, bending the other way, at %.2fx nominal and %.2fx on its"
              % (YIELD / nb, YIELD / hb))
        print("  near half, at the worse trail.")
    print("  The parts on it ahead of the pad add their weight to the pull.")
    print("  Behind the pad the stem and deck 1 carry the wheels' push to the")
    print("  plug, and the dropouts press up into the cross-bar")
    print("  (spine-loads.py); the casters' stem bolts take their pull")
    print("  (caster-dropout-fixing.py).")
    print("")
    f_half = deck_yield_push_held()
    print("  on its near half the section yields at %.0f N of push at the"
          % f_half)
    print("  held shove's worst heading, %.2fx the shove; nominal across its"
          % (f_half / P.SHOVE_N))
    print("  whole width, straight ahead, held at its wheels with the weight")
    print("  left out, at %.0f N." % deck_yield_push(DECK_T_MODEL))
    return out[0], out[1]


def base_rows():
    """Deck 1's rows in the table of every link the mast's couple crosses,
    mast-foot-fixing.py's: (link, design margin, its heading, shove margin,
    its heading, "FEA": the v3.9 base FEA's far field replaces them)."""
    rows = []
    for i, label in ((0, "deck 1 at the pad's edge, nominal"),
                     (1, "deck 1 at the pad's edge, near half")):
        d, cd = worst(lambda c, i=i: deck_edge_mpa(c)[i], "design")
        s, cs = worst(lambda c, i=i: deck_edge_mpa(c)[i], "shove")
        rows.append((label, YIELD / d, cd.deg, YIELD / s, cs.deg, "FEA"))
    return rows


def main():
    pg, mv = geom(), volumes()
    fixed = corrected_masses(pg)
    kg = lambda n: fixed.get(n, mv[n]["kg"])

    area = pg["Deck1"]["cm3"] * 1000.0 / DECK_T_MODEL       # mm2
    missing = [n for n in HUNG if n not in mv] + [
        n for n in HUNG_SCREWS if not any(m.startswith(n) for m in mv)]
    if missing:
        sys.exit("deck-load: the model has no %s" % ", ".join(missing))
    hung = sum(kg(n) for n in mv if hangs(n))
    below = sum(kg(n) for n, p in mv.items()
                if p["z"] < P.DECK_Z and not hangs(n))
    # Everything above the underside, plus whatever deck1-packing.py still
    # proposes to add, less what it would take out. Nothing, since the model
    # carries the packing (2026-09-23).
    spec = importlib.util.spec_from_file_location(
        "deck1_packing", os.path.join(HERE, "deck1-packing.py"))
    d1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d1)
    above = sum(kg(n) for n, p in mv.items()
                if p["z"] >= P.DECK_Z or hangs(n))
    # The removals were a typed "- 2.40 - 1.90" until 2026-09-18. The 2.40 was
    # the placeholder battery box, which the model no longer has, so it had
    # started subtracting mass from a robot that had none to give.
    above += (sum(i.kg for i in d1.MOVED + d1.MISSING)
              - sum(k for _n, k, _cz, _cx, _why in d1.REMOVED))
    q = above * G / (area / 1e6)                            # N/m2

    print("WHAT THE DECK ACTUALLY CARRIES")
    print("-" * 72)
    print("  %.2f kg sits BELOW the underside on the running gear - tyres,"
          % below)
    print("  casters, dropouts and the T-spine with its tie brackets - and its")
    print("  load reaches the floor without passing through the plate in")
    print("  bending.")
    print("  %.2f kg more sits below it but hangs FROM it - the rear guards on"
          % hung)
    print("  their screws, the cliff pair on their blocks and the bumper")
    print("  placeholder - so the plate carries it.")
    print("  the plate holds up %.2f kg over %.4f m2 = %.0f N/m2, %.0f kgf/m2"
          % (above, area / 1e6, q, q / G))

    print("")
    print("CASE 1  DISTRIBUTED LOAD OVER THE LONGEST CLEAR SPAN")
    print("-" * 72)
    span = CAST_F - PAD_X1
    print("  the T-spine's pad ends at X %+.0f and the front caster is at"
          % PAD_X1)
    print("  X %+.0f, so" % CAST_F)
    print("  the longest clear run is %.0f mm. Simply supported, per mm of"
          % span)
    print("  width, which ignores two-way plate action and end continuity.")
    print("")
    print("  %-22s %9s %9s %9s" % ("", "stress", "margin", "sag"))
    w = q / 1e6                                             # N per mm2 of plate
    for t in CANDIDATES:
        m = w * span * span / 8.0                           # N.mm per mm width
        s = strip_stress(m, 1.0, t)
        i = t ** 3 / 12.0
        d = 5 * w * span ** 4 / (384 * P.MATERIALS["6061-T6 aluminium"]["e_mpa"] * i)
        print("  %-22s %6.2f MPa %8.0fx %7.2f mm"
              % ("%.0f mm 6061-T6" % t, s,
                 P.MATERIALS["6061-T6 aluminium"]["yield_mpa"] / s, d))
    t = PETG_DECK_T
    m = w * span * span / 8.0
    s = strip_stress(m, 1.0, t)
    d = 5 * w * span ** 4 / (384 * pp.E_PETG * (t ** 3 / 12.0))
    print("  %-22s %6.2f MPa %8s %7.2f mm   and it creeps"
          % ("%.0f mm PETG, for scale" % PETG_DECK_T, s, "-", d))
    print("")
    print("  -> the span is not what sizes this deck. It is not close.")

    print("")
    print("CASE 2  THE MAST FOOT, AND THE LOAD IT CAN ACTUALLY SEE")
    print("-" * 72)
    # Above Z250 is not the same as ON THE MAST. The LiDAR stands on its own
    # pedestal at the deck's front edge, on its adapter bolted down through
    # the lid, not on the column, so none of that reaches the mast foot, and
    # counting it here loads the foot with mass it never sees. The proud lid
    # and its sleeves are above the height cut but belong to the skirt, not
    # the mast.
    OFF_MAST = ("Lidar_A1M8", "LidarAdapter", "LidSleeves") + tuple(
        "BaseLid_" + tag for tag in P.SKIRT_PANELS)
    OFF_MAST_SCREWS = ("LidarBolt_",)

    def off_mast(name):
        return name in OFF_MAST or name.startswith(OFF_MAST_SCREWS)
    # The cut is the top of the base. The base plug and the shroud stand
    # below it, on deck 1, so their own inertia is left out - under 1 % of
    # the upper body's moment at the foot.
    mast = [n for n, p in mv.items()
            if p["z"] >= P.SKIRT_Z1 and not off_mast(n)]
    mast_kg = sum(kg(n) for n in mast)
    mast_z = sum(kg(n) * mv[n]["z"] for n in mast) / mast_kg
    lever = mast_z - DECK_TOP
    print("  %.2f kg stands ON THE MAST with its CG at Z %.0f, all of it"
          % (mast_kg, mast_z))
    print("  landing on one %.0f mm foot at the origin. Excludes the %.2f kg"
          % (MAST_FOOT, sum(kg(n) for n in mv
                            if mv[n]["z"] >= P.SKIRT_Z1 and off_mast(n))))
    print("  of LiDAR on its own pedestal, with its adapter and bolts, and the")
    print("  skirt lid with its sleeves. Its overturning moment:")
    for lbl, a in (("0.5 m/s2, the design accel", 0.5),
                   ("%.2f m/s2, the accel cap" % P.ACCEL_CAP_MS2,
                    P.ACCEL_CAP_MS2)):
        print("    %-28s %6.1f N.m" % (lbl, mast_kg * a * lever / 1000.0))
    print("")
    print("  a person leaning on the head is bigger than either, and while the")
    print("  robot is FREE TO TIP it is bounded - past some force it rotates")
    print("  instead of loading its structure harder. But the bound depends on")
    print("  the push heading and on which way each caster happens to trail:")
    print("")
    lo, hi, at = support_margins()

    def bound(margin):
        restore = PACKED_KG * G * margin / 1000.0
        p = restore / (HEAD_Z / 1000.0)
        return restore, p, p * (HEAD_Z - DECK_TOP) / 1000.0

    print("    %-38s %9s %7s %9s"
          % ("", "restoring", "push", "the foot"))
    for lbl, margin in (("smallest %.0f mm - it tips here first" % lo, lo),
                        ("largest %.0f mm, at heading %.0f deg" % (hi, at), hi)):
        r, p, m = bound(margin)
        # N.m, not Nm: check-doc-figures.py reads the unit beside a figure,
        # and this was the one script writing torque a different way. Six of
        # this document's torques were judged against a pool of three because
        # of it - the same failure as a study and its document not sharing a
        # name, one level down.
        print("    %-38s %6.1f N.m %5.1f N %6.1f N.m" % (lbl, r, p, m))
    p_tip = bound(lo)[1]
    m_tip = bound(hi)[2]
    design = m_tip * DYNAMIC_FACTOR
    # These four are this study's outputs, and the mast studies check against
    # the copies in params.py.
    for line in P.stale(("PACKED_MARGIN", lo, 0.005),
                        ("MAST_TIP_N", p_tip, 0.05),
                        ("MAST_TIP_MAX_N", bound(hi)[1], 0.05),
                        ("MAST_DESIGN_NM", design, 0.05)):
        print(line)
    print("    %-38s %6s    %5s   %6.1f N.m  <- DESIGN"
          % ("x%.1f for a shove, not a steady lean" % DYNAMIC_FACTOR,
             "", "", design))
    design_audit(hi, at, design)
    print("")
    print("  ! TWO withdrawals sit here. The first version of this study")
    print("    assumed a 100-300 N push and sized the deck against it; the")
    print("    robot is on the floor first, so those moments are unreachable.")
    print("    The second took the SMALLEST margin as the ceiling. That is the")
    print("    stability figure - the force that tips it soonest - and using it")
    print("    as a structural maximum understated the case by %.1fx."
          % (hi / lo))
    print("")
    print("  ! and the bound holds only while the robot can tip, which")
    print("    chassis/studies/restrained-push.py examines:")
    print("      a jammed caster    NO. Jamming stops ROLLING, not overturning;")
    print("      or a doorsill      the robot still goes over at %.1f N."
          % P.MAST_TIP_N)
    print("      a downward pull    NO. It acts inside the support polygon and")
    print("                         cannot tip the robot at all.")
    print("      a wall alone, or   NO. The robot slides out from it and goes")
    print("      a cable protector  over, at a larger push; a wheel climbs the")
    print("      behind the contact protector.")
    print("      nearest it")
    print("      a wall and a stop  YES, and so does a pinned base: the")
    print("      behind it too tall restrained shove, which the structure is to")
    print("      to climb           hold without yield (ADR-0018).")
    print("      held down at the   only FORWARD: the axle is the support's")
    print("      drive wheels       rear edge, so pushed backward it still tips,")
    print("                         at %.1f N." % free_tip_push(-1))

    print("")
    print("CASE 3  WHERE THE FLANGE PUTS THAT COUPLE: THE T-SPINE'S PAD")
    print("-" * 72)
    print("  the foot turns its moment into a couple across its %.0f mm width,"
          % MAST_FOOT)
    print("  and what carries it is whatever hard structure sits under the foot")
    print("  edge. The T-spine's pad (ADR-0031) stands under deck 1 at Z %.0f-%.0f,"
          % (P.SPINE_Z0, P.SPINE_Z0 + P.SPINE_T))
    print("  X +-%.0f, Y +-%.0f, directly beneath it, and runs back as the stem"
          % (PAD_X1, STEM_HALF_Y))
    print("  to the cross-bar on the drive axle.")
    print("")
    over_x = max(0.0, MAST_FOOT / 2 - PAD_X1)
    over_y = max(0.0, MAST_FOOT / 2 - STEM_HALF_Y)
    print("    fore-aft  foot edge X +-%.0f, %.0f mm past the pad's edge"
          % (MAST_FOOT / 2, over_x))
    print("    sideways  foot edge Y +-%.0f, %.0f mm past it, %.0f mm inside"
          % (MAST_FOOT / 2, over_y, STEM_HALF_Y - MAST_FOOT / 2))
    print("  so the whole foot lands on 6 mm of metal, and its bolts at X,Y +-%.0f"
          % P.MAST_BOLT)
    print("  go through the pad.")
    print("")
    yld = P.MATERIALS["6061-T6 aluminium"]["yield_mpa"]
    f = design * 1000.0 / MAST_FOOT                 # N, the couple's edge force
    print("  at the %.1f N.m design case the foot edge pushes with %.0f N."
          % (design, f))
    print("  deck stress there, cantilevering d mm to the pad (MPa, then the")
    print("  margin on %.0f MPa yield):" % yld)
    reach = (over_x, 30.0, 50.0, 72.0)
    print("  %-10s" % "" + "".join("%16s" % ("d = %.0f mm" % d) for d in reach))
    for t in CANDIDATES:
        row = "  %-10s" % ("%.0f mm sheet" % t)
        for d in reach:
            st = strip_stress(f * d, MAST_FOOT, t)
            row += "%10.0f %4s" % (st, "-" if st == 0 else
                                   ("%.1fx" % (yld / st)) if st < yld else "FAIL")
        print(row)
    print("")
    print("  d = %.0f is the foot on the pad as drawn; d = 30 and 50 a pad that"
          % over_x)
    print("  much shorter than the foot; d = 72 the deck carrying it alone, with")
    print("  no pad under the foot.")

    print("")
    print("CASE 4  WHERE THE COUPLE REACHES THE FLOOR - what sizes the sheet")
    print("-" * 72)
    print("  the drive tyres stand on the axle line at X %+.0f, under the"
          % P.AXLE_X)
    print("  T-spine's cross-bar, and a wheel on a floor hands the chassis a")
    print("  force and no moment. A fore-aft couple therefore reaches the floor")
    print("  through the drive axle and the front casters, each caster reacting")
    print("  at its contact, one trail out from its pivot. Forward of the pad,")
    print("  deck 1 alone carries the casters' reaction back to it: its section")
    print("  at the pad's front edge, X %+.0f, is %.0f mm wide. Behind the pad"
          % (PAD_X1, edge_width(1)))
    print("  the near support is the axle itself, which hangs from the T-spine:")
    print("  its stem carries that reaction to the plug (spine-loads.py), and")
    print("  deck 1 has no section in that path.")
    print("")
    print("    the design case: at the tip the near support carries the robot's")
    print("    whole weight, and the x%.1f doubles it with the push;"
          % DYNAMIC_FACTOR)
    print("    the restrained shove, %.0f N on a base held down at its wheels:"
          % P.SHOVE_N)
    print("    the near casters carry the push's couple about the axle line.")
    print("    Pushed backward the held base has nothing behind the axle: it")
    print("    falls back to the free-standing tip, %.1f N at the head, which"
          % free_tip_push(-1))
    print("    the design case bounds.")
    print("")

    def nm(v):
        return "%8.1f N.m" % (v / 1000.0) if v is not None else "%12s" % "-"
    held = [held_edge_moment_per_n(e) for e in (1, -1)]
    print("  %-30s %12s %12s" % ("", "forward", "backward"))
    print("  %-30s %s %s" % ("the design case", nm(design_edge_moment(1)),
                             nm(design_edge_moment(-1))))
    print("  %-30s %s %s" % (("the shove, held down",)
                             + tuple(nm(P.SHOVE_N * h if h is not None else None)
                                     for h in held)))
    print("  backward: %s" % ("on the T-spine, not deck 1"
                              if design_edge_moment(-1) is None else "deck 1"))
    ends = [e for e in (1, -1) if design_edge_moment(e) is not None]
    worst = max(ends, key=lambda e: design_edge_moment(e) / edge_width(e))
    m_design = design_edge_moment(worst)
    held_ends = [e for e in (1, -1) if held_edge_moment_per_n(e) is not None]
    worst_h = max(held_ends,
                  key=lambda e: held_edge_moment_per_n(e) / edge_width(e))
    m_shove = P.SHOVE_N * held_edge_moment_per_n(worst_h)
    print("")
    print("  %-14s %22s %22s" % ("", "the design case", "the shove, held down"))
    for t in CANDIDATES:
        s = strip_stress(m_design, edge_width(worst), t)
        s_shove = strip_stress(m_shove, edge_width(worst_h), t)
        print("  %-14s %8.0f MPa %8.2fx %8.0f MPa %8.2fx%s"
              % ("%.0f mm sheet" % t, s, YIELD / s, s_shove, YIELD / s_shove,
                 "  <- modelled" if t == DECK_T_MODEL else ""))
    print("")
    print("  nominal, across one section's whole width. The casters bring their")
    print("  load in at Y +-%.0f and the pad takes it at Y +-%.0f, so the stress"
          % (P.CASTER_YF, STEM_HALF_Y))
    print("  gathers toward the pad's corners above this nominal; the v3.9 FEA's")
    print("  far field is the figure the sheet answers to. Case 5 takes the")
    print("  weight in, and every heading.")

    swept = every_heading()

    print("")
    print("WHAT THIS MEANS")
    print("-" * 72)
    short = yld / strip_stress(f * 30.0, MAST_FOOT, DECK_T_MODEL)
    print("  1. The span never sizes this deck: it passes by a factor of tens.")
    print("  2. Under the flange the T-spine's pad takes the couple: it is as")
    print("     long as the foot, and one 30 mm shorter would load this sheet at")
    print("     the flange's edge at %.1fx." % short)
    sheet_kg = pg["Deck1"]["cm3"] * pp.AL6061 / 1000.0
    print("  3. The couple still has to reach the floor. Forward it does so")
    print("     through this sheet and the front casters, and that is what sizes")
    print("     it: its section at the pad's front edge is at %.2fx nominal in"
          % (YIELD / strip_stress(m_design, edge_width(worst), DECK_T_MODEL)))
    print("     the design case and %.2fx under the restrained shove, as"
          % (YIELD / strip_stress(m_shove, edge_width(worst_h), DECK_T_MODEL)))
    print("     modelled, %.0f mm (ADR-0017) and %.3f kg. Backward the T-spine"
          % (DECK_T_MODEL, sheet_kg))
    print("     carries it to the drive axle (spine-loads.py).")
    (nd, ns), (hd, hs) = swept
    print("  4. At every heading, the weight in, the section holds the design")
    print("     case at %.2fx nominal and %.2fx on its near half, and the held"
          % (nd, hd))
    print("     shove at %.2fx and %.2fx. The near half under the shove is the"
          % (ns, hs))
    print("     least: a shove well off ahead on a pinned base, whose twist")
    print("     goes forward through this sheet to the casters. It clears 1.0x")
    print("     by hand, nominally, at the conservative end of the split; the")
    print("     v3.9 FEA's far field decides, and the pad's corners, which no")
    print("     reading here bounds, are the first place it must look.")
    print("  5. What is NOT covered: the robot tipping and landing. Tipping")
    print("     needs only %.0f N, which is easy to reach, and an impact is far"
          % p_tip)
    print("     larger than any static case above; nor where a wall's reaction")
    print("     lands, on the lid and the skirt (restrained-push.py).")


if __name__ == "__main__":
    main()
