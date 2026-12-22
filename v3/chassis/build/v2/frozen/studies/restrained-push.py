# FROZEN with v2. chassis/studies/restrained-push.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=3d743294e199
# See build/v2/README.md.
"""What it takes for the robot NOT to tip, and what a push does then.

chassis/studies/deck-load.py bounds a push on the head by tipping: past a
certain force the robot rotates instead of loading its structure harder, so
the mast foot sees at most params.MAST_DESIGN_NM with a x2 shove factor. That
bound has one condition: the robot has to be FREE to go over.

This asks which restraints defeat it. A jammed caster or a doorsill does not:
it stops the robot rolling, not overturning. A wall alone does not either:
the robot slides out from it and goes over, and a cable protector behind a
caster is climbed. A wall with a stop behind a caster tall enough that its
wheel cannot climb it does, and so does a base pinned down. Then the push is
bounded by the pusher alone: params.SHOVE_N, the restrained shove, which the
structure is to hold without yield (ADR-0018).

Four things are checked:

  1. Does the robot tip before it rolls? If it rolls away, nobody can load it.
  2. A wall against the base: the push at which the robot slides out from
     it, by what the contact nearest the wall does.
  3. The restrained shove, and what yields first under it.
  4. A vertical load on the head - leaning, sitting, lifting - which tipping
     never bounded in the first place.

Standalone: imports no CAD, builds nothing.
"""

import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import params as P
import vendor_specs as V

G = 9.81
PACKED_KG = P.PACKED_KG
PUSH_Z = P.HEAD_Z                # the head's centre, where a hand lands
DECK_TOP = P.DECK_Z + P.DECK_T   # the mast foot's seat
COL_FREE_Z0 = P.COL_FREE_Z0      # the column stands alone above the base plug
COL_Z1 = P.HEAD_Z - P.COL_TOP_GAP    # and its top, under the head
COL_SIDE, COL_WALL = P.COL_SIDE, P.COL_WALL   # the square tube
HEAD_OFFSET = 50.0               # how far off the column axis a hand can lean

# A person cannot push horizontally harder than their own shoes will hold,
# unless they brace against something. Both figures are ASSUMED; the point is
# that the bound is the PUSHER, not the robot.
SHOE_MU = (0.5, 0.7)
PERSON_KG = (60.0, 75.0, 90.0)

# The 75 kg / mu 0.7 cell of the table below is the figure params.SHOVE_N
# carries for mast-foot-fixing.py and build-spine.py to check against. It is
# an OUTPUT of this study, so assert it here rather than letting a copy drift.
assert abs(SHOE_MU[1] * PERSON_KG[1] * G - P.SHOVE_N) < 0.5, (
    "params.SHOVE_N is %.1f, this study now gives %.1f"
    % (P.SHOVE_N, SHOE_MU[1] * PERSON_KG[1] * G))

# Rolling resistance. params.ROLL_MU is for low-pile carpet; a hard floor is
# far lower, and that difference decides whether the robot rolls or tips.
FLOOR_MU = (("hard floor, smooth", 0.03), ("low-pile carpet", P.ROLL_MU))

YIELD = P.MATERIALS["6061-T6 aluminium"]["yield_mpa"]
E_AL = P.MATERIALS["6061-T6 aluminium"]["e_mpa"]

# The top of the base's outline, where it meets a wall: the lid, which has
# the skirt's outline and stands on it. Nothing above it reaches that far out.
WALL_Z = P.LID_Z1

# What the floor contact nearest a wall does as the base slides out. ASSUMED:
# a tyre grips at about 0.8 across its rolling direction, and a caster that
# will not roll - jammed - slides at the same.
TYRE_MU = 0.8
JAMMED_MU = 0.8

# The wall's friction on the lid's edge as it slides down. ASSUMED: a smooth
# painted wall to a rough one.
WALL_MU = (0.0, 0.2, 0.5)

# A caster's wheel, which a stop behind it holds until the wheel climbs it.
WHEEL_R = V.CASTER_WHEEL_D / 2.0
STEP_MM = P.STEP_MM              # a cable protector, the obstacle that exists


def climb_resistance(h):
    """What a stop h mm tall holds a caster's wheel back with, as a multiple
    of the wheel's load: the reaction runs from the stop's edge through the
    axle, so it is the cotangent of that line's angle. None once the stop
    reaches the axle, where the wheel cannot climb it at all."""
    if h >= WHEEL_R:
        return None
    s = (WHEEL_R - h) / WHEEL_R
    return math.sqrt(1.0 - s * s) / s


def outline_reach(u):
    """How far the base's rounded outline reaches along the unit vector u."""
    r = P.SKIRT_R
    return max(cx * u[0] + cy * u[1] for cx in (P.BASE_XF - r, P.BASE_XR + r)
               for cy in (P.BASE_Y - r, -(P.BASE_Y - r))) + r


def contacts(trail_along):
    """The floor contacts, as (kind, x, y). A caster's contact sits one trail
    from its pivot along trail_along, the way it last rolled; a tyre's is
    its centreline under the axle."""
    out = [("caster", x + P.CASTER_TRAIL * trail_along[0],
            y + P.CASTER_TRAIL * trail_along[1])
           for x, y in ((P.CASTER_F, P.CASTER_YF), (P.CASTER_F, -P.CASTER_YF),
                        (P.CASTER_R, P.CASTER_YR), (P.CASTER_R, -P.CASTER_YR))]
    return out + [("wheel", 0.0, s * P.TRACK / 2.0) for s in (1, -1)]


def slide_push(s_near, s_cg, s_wall, c, z_r, wall_mu):
    """The push at the head that starts the base sliding out from a wall, or
    None if the wall's friction would lift the base off that contact too.

    The lid's edge slides down the wall and the floor contact nearest it
    slides away, every other contact lifting, about an instant centre at the
    lid's height above that contact. The contact holds back with c times its
    load at height z_r - its friction at the floor, or a stop's reaction
    through the axle - and the wall's friction holds the lid's edge up, so
    with N_wall = (P + c W) / (1 + c mu_wall) the work balance is
        P (H - Z_lid) = W (s_near - s_cg) + c V (Z_lid - z_r)
                        + mu_wall N_wall (s_wall - s_near)
    where V = W - mu_wall N_wall is what the contact still carries."""
    w = PACKED_KG * G
    q = wall_mu * ((s_wall - s_near) - c * (WALL_Z - z_r)) / (1.0 + c * wall_mu)
    p = w * ((s_near - s_cg) + c * (WALL_Z - z_r) + q * c) / (PUSH_Z - WALL_Z - q)
    if wall_mu * (p + c * w) / (1.0 + c * wall_mu) > w:
        return None
    return p


def slide_out(wall_mu=0.0, stop_h=STEP_MM, n=3600):
    """The push at the head that starts the robot sliding out from a wall,
    worst heading, for each thing the contact nearest the wall can do.
    Returns {case: (push N, heading deg)}.

    Against a wall the robot cannot tip about its casters: the base would
    swing into the wall. Nor can it pivot on the lid's edge and lift its whole
    base, because the wall's friction would then have to hold its whole
    weight. What it can do is slide out, slide_push()'s mechanism."""
    best = {}
    stop = climb_resistance(stop_h)
    for i in range(n):
        a = i * math.tau / n
        u = (math.cos(a), math.sin(a))
        s_cg = P.PACKED_CG_X * u[0]
        s_wall = outline_reach(u)
        # a caster trails toward the wall once the base slides out from it,
        # behind its motion, and fore-aft after driving, which leaves the
        # tyres nearest a side wall
        for state, trail in (("out", u), ("fore-aft", (-1.0, 0.0))):
            s, kind = max((x * u[0] + y * u[1], k)
                          for k, x, y in contacts(trail))
            if kind == "caster":
                cases = [("a caster that rolls away", 0.0, 0.0),
                         ("a jammed caster", JAMMED_MU, 0.0)]
                if stop is not None:
                    cases.append(("a caster against a stop", stop, WHEEL_R))
            else:
                # a tyre rolls along X; only its share across that slides
                cases = [("a drive wheel that slides sideways",
                          TYRE_MU * abs(u[1]), 0.0)]
            for case, c, z_r in cases:
                p = slide_push(s, s_cg, s_wall, c, z_r, wall_mu)
                if p is not None and p > best.get(case, (0.0, 0.0))[0]:
                    best[case] = (p, math.degrees(a))
    return best


def stop_for_shove():
    """The shortest stop behind a caster at which the push to climb it, at
    its worst heading and against a frictionless wall, reaches the shove."""
    lo, hi = 0.0, WHEEL_R
    for _ in range(40):
        h = (lo + hi) / 2.0
        if slide_out(stop_h=h, n=720)["a caster against a stop"][0] < P.SHOVE_N:
            lo = h
        else:
            hi = h
    return hi


def wheel_overhang():
    """How far a caster's wheel reaches past the lid's outline when it trails
    toward the wall, (worst mm, worst heading deg, straight back mm)."""
    worst = (0.0, 0.0)
    for i in range(720):
        a = i * math.tau / 720
        u = (math.cos(a), math.sin(a))
        reach = max(x * u[0] + y * u[1] for k, x, y in contacts(u)
                    if k == "caster") + WHEEL_R
        worst = max(worst, (reach - outline_reach(u), math.degrees(a)))
    back = -(P.CASTER_R - P.CASTER_TRAIL) + WHEEL_R + P.BASE_XR
    return worst[0], worst[1], back


# The head's corners, over its tilt range either way round, since which way
# faces a wall depends on the heading: (x, y, z) about the column's axis.
HEAD_TILT = max(abs(t) for t in P.HEAD_TILT)
HEAD_CORNERS = [
    (x * math.cos(t) + z * math.sin(t), y,
     P.HEAD_Z - x * math.sin(t) + z * math.cos(t))
    for t in (math.radians(d) for d in range(-int(HEAD_TILT),
                                             int(HEAD_TILT) + 1, 5))
    for x in (-P.HEAD_L / 2.0, P.HEAD_L / 2.0)
    for y in (-P.HEAD_W / 2.0, P.HEAD_W / 2.0)
    for z in (-P.HEAD_H / 2.0, P.HEAD_H / 2.0)]


def lean_to(s, z, s_axle, s_wall):
    """The lean about a wheel's axle - s_axle along the heading, WHEEL_R up -
    at which a point s along it, z up, reaches the wall at s_wall. None if it
    never does within 60 deg."""
    def gap(a):
        return (s_axle + (s - s_axle) * math.cos(a)
                + (z - WHEEL_R) * math.sin(a) - s_wall)
    lo, hi = 0.0, math.radians(60.0)
    if gap(hi) < 0:
        return None
    for _ in range(50):
        mid = (lo + hi) / 2.0
        if gap(mid) < 0:
            lo = mid
        else:
            hi = mid
    return math.degrees(hi)


def wall_lean(step=0.5):
    """A wall the wheel nearest it holds off the lid, heading by heading.

    That wheel sits in the corner of the floor and the wall and turns freely
    on its axle, so the base can only tip back about the axle until something
    higher meets the wall. Returns (heading deg, wheel past the outline mm,
    lean to the lid deg, lean to the head deg, the push at the head that
    starts it N, how far the far side lifts at the first contact mm) wherever
    the wheel reaches past."""
    w = PACKED_KG * G
    out = []
    for i in range(int(round(360.0 / step))):
        a = i * step
        u = (math.cos(math.radians(a)), math.sin(math.radians(a)))
        cs = [(x * u[0] + y * u[1], x, y) for k, x, y in contacts(u)
              if k == "caster"]
        s_wall = max(cs)[0] + WHEEL_R
        past = s_wall - outline_reach(u)
        if past <= 0.0:
            continue
        s_axle = s_wall - WHEEL_R
        lid = lean_to(outline_reach(u), WALL_Z, s_axle, s_wall)
        head = min(d for d in (lean_to(x * u[0] + y * u[1], z, s_axle, s_wall)
                               for x, y, z in HEAD_CORNERS) if d is not None)
        push = w * (s_axle - P.PACKED_CG_X * u[0]) / (PUSH_Z - WHEEL_R)
        far = min(x * u[0] + y * u[1] for _k, x, y in contacts(u))
        lift = (s_axle - far) * math.sin(math.radians(min(lid, head)))
        out.append((a, past, lid, head, push, lift))
    return out


def hold_down(push=None):
    """What a base held down at its wheels needs pulling them down, N, pushed
    forward and backward: statics about the near casters' contacts."""
    push = P.SHOVE_N if push is None else push
    w = PACKED_KG * G
    out = []
    for x_c, s_cg in ((P.CASTER_F + P.CASTER_TRAIL, P.PACKED_CG_X),
                      (-(P.CASTER_R - P.CASTER_TRAIL), -P.PACKED_CG_X)):
        out.append((push * PUSH_Z - w * (x_c - s_cg)) / x_c)
    return out


def wall_reactions(push=None):
    """Straight back against a wall, a rear caster held from sliding out by a
    stop and trailing inward - as it trails once the base has backed into the
    wall, and the state in which no wheel reaches past the lid's outline.
    Returns (the wall's push on the lid's edge, the stop's on the casters),
    N, from statics about the stop's line, which runs through the axle."""
    push = P.SHOVE_N if push is None else push
    z_r = WHEEL_R
    s_near = -(P.CASTER_R + P.CASTER_TRAIL)
    lid = ((push * (PUSH_Z - z_r) - PACKED_KG * G * (s_near + P.PACKED_CG_X))
           / (WALL_Z - z_r))
    return lid, lid - push


def deck_load():
    """deck-load.py, whose statics carry deck 1's section. Loaded when asked
    for: it loads this study in turn, for the wall."""
    spec = importlib.util.spec_from_file_location(
        "deck_load", paths.study("deck-load.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def col_section():
    b, t = COL_SIDE, COL_WALL
    i = (b ** 4 - (b - 2 * t) ** 4) / 12.0
    return b * b - (b - 2 * t) ** 2, i, i / (b / 2.0)


def mast_foot_fixing():
    """mast-foot-fixing.py, which checks the column and its base plug over
    every heading. Loaded when asked for: it loads this study in turn."""
    spec = importlib.util.spec_from_file_location(
        "mast_foot_fixing", paths.study("mast-foot-fixing.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def column_members():
    """The column's own weak links, as (name, push at yield N, moment N.m,
    section), each at its worst heading - mast-foot-fixing.py's arithmetic.
    Every one is linear in the push, so the yield push is the yield stress
    over the stress one newton makes."""
    mf = mast_foot_fixing()
    out = []
    for name, z, cuts, note in (
            ("column, at its cable window", P.COL_WIN_Z0,
             [("+x", 0.0, P.COL_WIN_W)], "the window in the tube's front face"),
            ("column tube, uncut", COL_FREE_Z0, [],
             "%.0f x %.0f x %.0f tube, across its diagonal"
             % (COL_SIDE, COL_SIDE, COL_WALL))):
        f = YIELD / mf.peak_stress(cuts, mf.moment_nmm(1.0, z))[0]
        out.append((name, f, f * (PUSH_Z - z) / 1000.0, note))
    cap = mf.bearing_cap()
    per_n = max(mf.cross_bolt_n(1.0, lv) for lv in (P.PLUG_Z_X, P.PLUG_Z_Y))
    f = cap / per_n
    out.append(("base plug, cross bolts", f,
                f * (PUSH_Z - COL_FREE_Z0) / 1000.0,
                "16 x %s bearing in the tube wall" % P.PLUG_CROSS_M))
    return out


def main():
    print("1. DOES IT EVEN TIP? OR DOES IT JUST ROLL AWAY")
    print("-" * 72)
    print("  a push at the head tips the robot at %.1f N in its least stable"
          % P.MAST_TIP_N)
    print("  heading. To ROLL instead it has to beat its own rolling")
    print("  resistance:")
    print("")
    for name, mu in FLOOR_MU:
        f_roll = mu * PACKED_KG * G
        print("    %-22s mu %.2f -> %5.1f N to roll   %s"
              % (name, mu, f_roll,
                 "rolls first" if f_roll < P.MAST_TIP_N else "TIPS FIRST"))
    print("")
    print("  -> on a hard floor the robot runs away from the push and nothing")
    print("     gets loaded. On carpet it goes over before it moves.")
    print("")
    print("  ! and this corrects the deck load case, which listed a JAMMED")
    print("    CASTER as an escape from the tipping bound. It is not. Jamming")
    print("    stops the robot ROLLING; it does nothing about overturning, so")
    print("    the robot still goes over at %.1f N. A jam removes rolling as"
          % P.MAST_TIP_N)
    print("    the alternative, which makes tipping MORE likely, not less.")
    print("    The same goes for a doorsill under one caster.")

    print("")
    print("2. A WALL AGAINST THE BASE - it bounds the push until a stop holds a caster")
    print("-" * 72)
    print("  with its back to a wall the robot cannot tip about the casters")
    print("  nearest it: the skirt would swing INTO the wall. Nor can it pivot")
    print("  on the lid's edge and lift its whole base: the wall's friction")
    print("  would then have to hold its whole weight. It goes over by SLIDING")
    print("  OUT - the lid's edge slides down the wall and the floor contact")
    print("  nearest it slides away, every other contact lifting - and its")
    print("  weight, that contact's hold and the wall's friction resist it.")
    print("  The push at the head, at its worst heading:")
    print("")
    by_mu = [slide_out(wall_mu=m) for m in WALL_MU]
    worst = by_mu[0]
    rows = (("a caster that rolls away", "a caster that rolls away"),
            ("a drive wheel that slides sideways",
             "a drive wheel that slides sideways"),
            ("a jammed caster", "a jammed caster"),
            ("a caster against a stop",
             "a caster against a %.0f mm stop" % STEP_MM))
    print("    %-36s %26s" % ("", "the wall's friction"))
    print("    %-36s %s %10s" % ("the contact nearest the wall",
                                 " ".join("%8.1f" % m for m in WALL_MU),
                                 "heading"))
    for case, label in rows:
        cells = " ".join(("%6.1f N" % r[case][0]) if case in r else "%8s" % "-"
                         for r in by_mu)
        print("    %-36s %s %6.0f deg" % (label, cells, worst[case][1]))
    h_shove = stop_for_shove()
    print("")
    print("  the tyre's %.1f across its rolling direction, the jammed caster's"
          % TYRE_MU)
    print("  %.1f and the wall's friction are ASSUMED; the heading is the"
          % JAMMED_MU)
    print("  frictionless wall's. A %.0f mm stop - a cable protector - is"
          % STEP_MM)
    print("  climbed: it holds the wheel back with %.2f times its load. Behind"
          % climb_resistance(STEP_MM))
    print("  a caster a stop at least %.0f mm tall lets the push reach the"
          % h_shove)
    print("  shove, %.0f N, and one %.0f mm tall, the wheel's radius, cannot be"
          % (P.SHOVE_N, WHEEL_R))
    print("  climbed at all: a raised threshold, furniture, a foot jammed")
    print("  there. Then only the person bounds the push - the restrained")
    print("  shove below.")
    over, over_deg, over_back = wheel_overhang()
    print("  ! trailing toward the wall a caster's wheel reaches past the lid's")
    print("    outline, %.0f mm straight back and up to %.0f mm at %.0f deg, so"
          % (over_back, over, over_deg))
    print("    the wall can meet the wheel, low down, before the lid. The wheel")
    print("    then sits in the corner of the floor and the wall and turns on")
    print("    its axle, so the base tips back about it until something higher")
    print("    meets the wall:")
    leans = wall_lean()
    first = max(leans, key=lambda r: min(r[2], r[3]))
    lead = min(leans, key=lambda r: r[3] - r[2])
    held = lead[3] > lead[2]
    print("      a push of %.0f to %.0f N at the head starts it, and less keeps"
          % (min(r[4] for r in leans), max(r[4] for r in leans)))
    print("      it going, since the weight's arm shortens as it leans;")
    print("      it leans up to %.1f deg, at %.0f deg, where the far side lifts"
          % (min(first[2], first[3]), first[0]))
    print("      about %.0f mm and drops back when the push ends;" % first[5])
    print("      with the head tilted up to %.0f deg either way, the %s meets"
          % (HEAD_TILT, "lid" if held else "HEAD"))
    print("      the wall first at %s heading, %.2f deg %s the head"
          % ("every" if held else "some", abs(lead[3] - lead[2]),
             "ahead of" if held else "BEHIND"))
    print("      at the least, at %.0f deg: ADR-0022 %s."
          % (lead[0], "holds" if held == D.WALL_MEETS_LID_FIRST else
             "is BROKEN"))
    print("    These pushes then take the lid's edge.")

    print("")
    print("3. THE RESTRAINED SHOVE - to be held without yield (ADR-0018)")
    print("-" * 72)
    print("  a wall with a stop that tall behind a caster, or a base pinned")
    print("  down, defeats the tip. Then the push is bounded by the pusher")
    print("  alone, and the column carries the whole moment down.")
    print("")
    lever = (PUSH_Z - DECK_TOP) / 1000.0
    col_lever = (PUSH_Z - COL_FREE_Z0) / 1000.0
    print("  the hand is at Z %.0f, the mast foot at Z %.0f, so the foot sees"
          % (PUSH_Z, DECK_TOP))
    print("  push x %.3f m. The column stands alone above the base plug's cross"
          % lever)
    print("  bolts at Z %.0f, which see push x %.3f m." % (COL_FREE_Z0, col_lever))
    print("")
    print("  how hard can a person push? Not harder than their shoes hold:")
    print("")
    print("    %-26s %s" % ("", "  ".join("mu %.1f" % m for m in SHOE_MU)))
    for kg in PERSON_KG:
        row = "    %-26s" % ("%.0f kg person" % kg)
        for mu in SHOE_MU:
            row += "  %6.0f N" % (mu * kg * G)
        print(row)
    f_typ = SHOE_MU[1] * PERSON_KG[1] * G
    print("")
    print("  the %.0f kg, mu %.1f cell is params.SHOVE_N, which the structure is"
          % (PERSON_KG[1], SHOE_MU[1]))
    print("  to hold without yield (ADR-0018). Bracing a foot or a hand removes")
    print("  even that bound.")
    print("")
    held = hold_down()
    person = PERSON_KG[1] * G
    print("  held down at its wheels, the base needs %.0f to %.0f N pulling"
          % (min(held), max(held)))
    print("  them down, %.1f to %.1f times a %.0f kg person's weight: a pinned"
          % (min(held) / person, max(held) / person, PERSON_KG[1]))
    print("  base, not a foot on it.")
    lid, stop = wall_reactions()
    print("  against a wall the reaction lands on the lid's edge. Straight back,")
    print("  a rear caster held by a %.0f mm stop and trailing inward, as it"
          % h_shove)
    print("  does once the base has backed in, it is %.0f N there, and %.0f N"
          % (lid, stop))
    print("  on the stop, shared by the rear casters. The lid is to be clamped")
    print("  to the skirt's top edges (ADR-0020), and the chassis plan's step")
    print("  3.4 checks its path; build/fea-base-v2.py takes the stop's into")
    print("  deck 1.")

    print("")
    print("  WHAT BREAKS FIRST")
    print("  " + "-" * 68)
    a_col, i_col, z_col = col_section()
    dl = deck_load()
    f_deck = dl.deck_yield_push(P.DECK_T)
    members = column_members() + [
        ("deck 1, at the spine's edge", f_deck, f_deck * lever,
         "%.0f x %.0f mm between the wells, nominal"
         % (2 * P.WELL_Y, P.DECK_T))]
    members.sort(key=lambda m: m[1])
    print("    %-28s %10s %10s  %s" % ("", "push at", "moment", "section"))
    print("    %-28s %10s %10s" % ("", "yield, N", "N.m"))
    for name, f, m, note in members:
        print("    %-28s %10.0f %10.1f  %s" % (name, f, m, note))
    print("")
    print("    the column's rows are at their worst heading, the diagonal or")
    print("    near it. Deck 1's is fore-aft on a base held down at its wheels,")
    print("    each caster reacting one trail out from its pivot, and it is")
    print("    statics across one section: build/fea-base-v2.py finds the")
    print("    stress gathering round the wells above that nominal, and holds")
    print("    deck 1's far field, doubled by the spine's ears, to the shove.")
    print("")
    weak = members[0]
    print("    -> first to yield: %s, at %.0f N of push - %.2fx the shove."
          % (weak[0], weak[1], weak[1] / f_typ))

    print("")
    print("4. A VERTICAL LOAD ON THE HEAD - which tipping never bounded")
    print("-" * 72)
    print("  a downward load at the head acts at X 0, INSIDE the support")
    print("  polygon, so it cannot tip the robot at all. It goes straight down")
    print("  the column. Three ways it happens:")
    print("")
    col_len = COL_Z1 - COL_FREE_Z0
    p_cr = math.pi ** 2 * E_AL * i_col / (2 * col_len) ** 2   # cantilever, K=2
    print("    %-28s %8s %9s %10s %12s"
          % ("", "load", "direct", "buckling", "at the foot"))
    print("    %-28s %8s %9s %10s %12s"
          % ("", "N", "MPa", "margin", "N.m"))
    for name, kg in (("someone leans a hand", 20.0),
                     ("someone leans their weight", 80.0),
                     ("someone sits on it", 100.0),
                     ("lifted by the head", PACKED_KG)):
        f = kg * G
        print("    %-28s %8.0f %9.1f %9.0fx %12.1f"
              % (name, f, f / a_col, p_cr / f, f * HEAD_OFFSET / 1000.0))
    print("")
    print("  the column is %.0f mm of %.0f x %.0f x %.0f tube, %.0f mm2 and"
          % (col_len, COL_SIDE, COL_SIDE, COL_WALL, a_col))
    print("  I = %.0f mm4; as a cantilever it buckles at %.0f N." % (i_col, p_cr))
    print("  the %.0f mm offset is a hand on the head's edge, not its centre."
          % HEAD_OFFSET)
    print("")
    print("  -> OK. Vertical loads are not a problem. Even someone sitting on")
    print("     the head is %.0fx off buckling and puts %.0f N.m in the foot,"
          % (p_cr / (100.0 * G), 100.0 * G * HEAD_OFFSET / 1000.0))
    print("     well inside the %.1f N.m design case. This one is closed."
          % P.MAST_DESIGN_NM)

    print("")
    print("WHAT THIS MEANS")
    print("-" * 72)
    print("  1. The tipping bound survives for a free-standing robot, and a")
    print("     jammed caster or a doorsill alone does not break it.")
    print("  2. A wall breaks it only with a stop at least %.0f mm tall behind"
          % h_shove)
    print("     a caster; otherwise the robot slides out from it at %.0f to"
          % min(v[0] for v in worst.values()))
    print("     %.0f N, a cable protector included."
          % max(v[0] for v in worst.values()))
    print("  3. Then, as with a pinned base, the push is the person's:")
    print("     about %.0f N for a %.0f kg adult, which the structure is to"
          % (f_typ, PERSON_KG[1]))
    print("     hold without yield (ADR-0018). First to yield under it: %s."
          % weak[0])
    print("  4. Whether it yields there is a push test's question: every")
    print("     figure above is computed.")

    print("")
    print("WHAT THIS IS NOT")
    print("-" * 72)
    for line in ("a human factors standard. The shoe-friction bound is a "
                 "physical argument, not a measured push capability, and the "
                 "friction coefficients are assumed.",
                 "a check of the base plug: mast-foot-fixing.py sizes it, "
                 "and the table above borrows its weakest links.",
                 "a check of the lid's edge and the skirt, where a wall's "
                 "reaction lands. They are printed; skirt-loads.py puts a "
                 "shove on the skirt's weakest side run, not the wall's "
                 "reaction on the lid.",
                 "a check of the casters under a stop's reaction. "
                 "caster-dropout-fixing.py takes each rear caster's share "
                 "on its stem bolt; the wheels, forks and swivels only the "
                 "seller can rate.",
                 "a dynamic case. A running shove is worse than a steady "
                 "lean and no factor is applied here at all.",
                 "a test. Nothing here has been built, pushed or measured."):
        first = True
        for chunk in _wrap(line, 68):
            print("  %s %s" % ("-" if first else " ", chunk))
            first = False


def _wrap(text, w):
    out, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > w:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        out.append(line)
    return out


if __name__ == "__main__":
    main()
