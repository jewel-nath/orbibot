"""What it takes for the robot NOT to tip, and what a push does then.

chassis/studies/deck-load.py bounds a push on the head by tipping: past a
certain force the robot rotates instead of loading its structure harder, so
the mast foot sees at most params.MAST_DESIGN_NM with a x2 shove factor. That
bound has one condition: the robot has to be FREE to go over.

This asks which restraints defeat it. A jammed caster or a doorsill does not:
it stops the robot rolling, not overturning. A wall alone does not either:
the robot slides out from it and goes over, and a cable protector behind the
caster nearest the wall is climbed. A wall with a stop behind that wheel tall
enough that it cannot climb it does - beside a drive tyre at a side wall, a
cable protector is - and so does a base pinned down. Then the
push is bounded by the pusher alone: params.SHOVE_N, the restrained shove,
which the structure is to hold without yield (ADR-0018).

v3 stands on its drive tyres at the rear and two casters in front
(ADR-0030), so the wheel nearest a wall behind it is a drive tyre, and a base
held down at its drive wheels is held only against a push forward: the axle
is its rear edge.

Five things are checked:

  1. Does the robot tip before it rolls? If it rolls away, nobody can load it.
  2. A wall against the base: the push at which the robot slides out from
     it, by what the contact nearest the wall does.
  3. The restrained shove, and what yields first under it.
  4. A wall behind the robot, heading by heading: what meets it first, the
     push at which the robot slides out, whether the lid meets it before the
     head, and with a stop at the tyres, the reactions and how each tyre's
     share reaches the structure, link by link.
  5. A vertical load on the head - leaning, sitting, lifting - which tipping
     never bounded in the first place.

Standalone: imports no CAD, builds nothing. It reads the model's own plan,
robot-frames.json, for what reaches farthest toward a wall.
"""

import importlib.util
import json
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
# carries for mast-foot-fixing.py and the other studies to check against. It is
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

# A caster's wheel, which a stop behind it holds until the wheel climbs it;
# and a drive tyre, which a stop holds the same way.
WHEEL_R = V.CASTER_WHEEL_D / 2.0
TYRE_R = P.TYRE_D / 2.0
STEP_MM = P.STEP_MM              # a cable protector, the obstacle that exists


def climb_resistance(h, r=WHEEL_R):
    """What a stop h mm tall holds a wheel of radius r back with, as a
    multiple of the wheel's load: the reaction runs from the stop's edge
    through the axle, so it is the cotangent of that line's angle. None once
    the stop reaches the axle, where the wheel cannot climb it at all."""
    if h >= r:
        return None
    s = (r - h) / r
    return math.sqrt(1.0 - s * s) / s


def tyre_stop_hold(stop_c, u):
    """What a stop behind a drive tyre holds it back with, as a multiple of
    its load, the base sliding out along -u; None where it holds outright.
    The tyre crosses a stop only by rolling over it, along X: met sideways,
    its sidewall bears on the stop and cannot climb it. So to move one unit
    along u it rolls 1 / |u_x| over the stop's edge, and the climb's hold
    grows by that, without limit as the push turns straight across. Never
    less than a free tyre's own slide, which a stop cannot make easier."""
    if stop_c is None or abs(u[0]) < 1e-6:
        return None
    return max(stop_c / abs(u[0]), TYRE_MU * abs(u[1]))


def outline_reach(u):
    """How far the base's rounded outline reaches along the unit vector u."""
    return max(cx * u[0] + cy * u[1] + r for cx, cy, r in P.corners())


def contacts(trail_along):
    """The floor contacts, as (kind, x, y). A caster's contact sits one trail
    from its pivot along trail_along, the way it last rolled; a tyre's is
    its centreline under the axle."""
    out = [("caster", x + P.CASTER_TRAIL * trail_along[0],
            y + P.CASTER_TRAIL * trail_along[1]) for x, y in P.CASTERS]
    return out + [("wheel", x, y) for x, y in P.DRIVE_CONTACTS]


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
    return slide_push_at(s_near, s_cg, s_wall, c, z_r, wall_mu, WALL_Z)


def slide_push_at(s_near, s_cg, s_wall, c, z_r, wall_mu, z_wall):
    """slide_push() with the wall's contact at height z_wall instead of the
    lid's edge: a ledge on the wall that meets the base lower down."""
    w = PACKED_KG * G
    q = wall_mu * ((s_wall - s_near) - c * (z_wall - z_r)) / (1.0 + c * wall_mu)
    p = w * ((s_near - s_cg) + c * (z_wall - z_r) + q * c) / (PUSH_Z - z_wall - q)
    if wall_mu * (p + c * w) / (1.0 + c * wall_mu) > w:
        return None
    return p


def slide_out(wall_mu=0.0, stop_h=STEP_MM, n=3600, headings=None):
    """The push at the head that starts the robot sliding out from a wall,
    worst heading, for each thing the contact nearest the wall can do.
    Returns {case: (push N, heading deg)}, the push infinite where a stop
    holds outright. headings, in degrees, replaces the sweep of n.

    Against a wall the robot cannot tip about its casters: the base would
    swing into the wall. Nor can it pivot on the lid's edge and lift its whole
    base, because the wall's friction would then have to hold its whole
    weight. What it can do is slide out, slide_push()'s mechanism."""
    best = {}
    stop = climb_resistance(stop_h)
    tyre_stop = climb_resistance(stop_h, TYRE_R)
    angles = ([i * math.tau / n for i in range(n)] if headings is None
              else [math.radians(d) for d in headings])
    for a in angles:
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
                # a free tyre rolls along X and only its share across that
                # slides; one its motor holds grips every way
                cases = [("a free drive wheel", TYRE_MU * abs(u[1]), 0.0),
                         ("a drive wheel its motor holds", TYRE_MU, 0.0)]
                if tyre_stop is not None:
                    cases.append(("a drive wheel against a stop",
                                  tyre_stop_hold(tyre_stop, u), TYRE_R))
            for case, c, z_r in cases:
                p = (math.inf if c is None
                     else slide_push(s, s_cg, s_wall, c, z_r, wall_mu))
                # The model is mirror-symmetric, so a heading and its mirror
                # tie; keep the first unless another beats it by more than
                # rounding, or the worst heading flips on a last-digit change.
                if p is not None and p > best.get(case, (0.0, 0.0))[0] + 1e-9:
                    best[case] = (p, math.degrees(a))
    return best


def tyre_stop_band(stop_h=STEP_MM):
    """How far off straight across, deg, a stop stop_h tall beside a drive
    tyre at a frictionless side wall still holds the push to the shove."""
    def held(off):
        got = slide_out(stop_h=stop_h, headings=[90.0 + off, 270.0 - off])
        return got.get("a drive wheel against a stop",
                       (0.0, 0.0))[0] >= P.SHOVE_N
    lo, hi = 0.0, 90.0
    for _ in range(30):
        mid = (lo + hi) / 2.0
        if held(mid):
            lo = mid
        else:
            hi = mid
    return lo


def stop_for_shove(case="a caster against a stop", r=WHEEL_R, headings=None):
    """The shortest stop behind a wheel of radius r at which the push to climb
    it, at its worst heading, or over the headings given, and against a
    frictionless wall, reaches the shove."""
    lo, hi = 0.0, r
    for _ in range(40):
        h = (lo + hi) / 2.0
        got = slide_out(stop_h=h, n=720,
                        headings=headings).get(case, (0.0, 0.0))[0]
        if got < P.SHOVE_N:
            lo = h
        else:
            hi = h
    return hi


def wheel_overhang():
    """How far a caster's wheel reaches past the lid's outline when it trails
    toward the wall, (worst mm, worst heading deg, straight ahead mm): the
    casters stand in front."""
    def past(u):
        return (max(x * u[0] + y * u[1] for k, x, y in contacts(u)
                    if k == "caster") + WHEEL_R - outline_reach(u))
    worst = (0.0, 0.0)
    for i in range(720):
        a = i * math.tau / 720
        u = (math.cos(a), math.sin(a))
        worst = max(worst, (past(u), math.degrees(a)))
    return worst[0], worst[1], past((1.0, 0.0))


def tyre_inside():
    """How far the drive tyres stand inside the base's outline in plan, at
    the least, mm: a wall reaches the outline before a tyre where positive."""
    def reach(u):
        return max((x + sx * TYRE_R) * u[0] + (y + sy * P.TYRE_W / 2.0) * u[1]
                   for x, y in P.DRIVE_CONTACTS for sx in (-1, 1)
                   for sy in (-1, 1))
    return min(outline_reach(u) - reach(u)
               for u in ((math.cos(i * math.tau / 720),
                          math.sin(i * math.tau / 720)) for i in range(720)))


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
    forward and backward: statics about the near support's edge, the casters'
    contacts trailing inward as after driving that way - the shorter arm
    about the axle, so the larger pull. None where the near support is the
    axle line itself, behind which nothing holds it: held at its wheels it
    still tips that way, at the free push."""
    push = P.SHOVE_N if push is None else push
    w = PACKED_KG * G
    out = []
    for end in (1, -1):
        x_c = P.FRONT_SUPPORT_X if end > 0 else P.REAR_SUPPORT_X
        arm = end * (x_c - P.AXLE_X)            # the wheels' pull, on the axle
        lever = end * (x_c - P.PACKED_CG_X)     # the weight's, at the CG
        out.append((push * PUSH_Z - w * lever) / arm if arm > 0.0 else None)
    return out


def free_tip(end):
    """The push at the head that tips the free-standing robot toward an end,
    N, its contacts trailing inward."""
    edge = P.FRONT_SUPPORT_X if end > 0 else P.REAR_SUPPORT_X
    return PACKED_KG * G * end * (edge - P.PACKED_CG_X) / PUSH_Z


def wall_reactions(push=None, end=-1):
    """Straight back against a wall (end -1) or straight ahead (+1), the
    wheels nearest it held from sliding out by a stop too tall for them to
    climb: behind, the drive tyres; ahead, the casters, trailing inward as
    they trail once the base has pressed into the wall, the state in which
    no wheel reaches past the lid's outline. Returns (the wall's push on the
    lid's edge, the stop's on those wheels), N, from statics about the
    stop's line, which runs through their axle."""
    push = P.SHOVE_N if push is None else push
    near = P.REAR_SUPPORT_X if end < 0 else P.FRONT_SUPPORT_X
    z_r = TYRE_R if math.isclose(near, P.AXLE_X) else WHEEL_R
    # the weight's lever: the CG inside that end of the support
    lever = end * (near - P.PACKED_CG_X)
    lid = ((push * (PUSH_Z - z_r) - PACKED_KG * G * lever)
           / (WALL_Z - z_r))
    return lid, lid - push


# ---------------------------------------------------- a wall behind the robot
# The rear half of the headings, 0 ahead. The model is mirrored side to side,
# so the tables print 90 to 180 and each heading stands for its mirror too.
REAR = (90.0, 270.0)
REAR_ROWS = (90.0, 95.0, 100.0, 105.0, 120.0, 135.0, 150.0, 165.0, 180.0)
REAR_STEP = 0.1                  # deg, the sweep behind every rear-half figure

# robot-frames.json draws its plan at a 0.05 mm chord outside every arc, so a
# part leads the outline only by more than that.
CHORD = 0.05

# The motor's drawing's "Maximum Load (KG/2sets)", a motor's half of it: it
# names no direction, duty or factor, and no filed document rates the hub's
# bearings, its axle's moment or an axial load.
MOTOR_MAX_LOAD_N = V.MOTOR_MAX_LOAD_KG_PAIR / 2.0 * G

# The motor's axle where it leaves the dropout: params.AXLE_THREAD_D's
# M16 x 1.5, ASSUMED from params.py's own note, cut by the flats that bear in
# the slot, params.AXLE_FLAT across. Its least section is the thread's minor
# diameter, ISO 68-1's d - 1.22687 p, inside the flats.
AXLE_PITCH = 1.5
AXLE_ROOT_R = (P.AXLE_THREAD_D - 1.22687 * AXLE_PITCH) / 2.0

# How far apart the dropout's two tabs stand along X: build/v3/drive.py's
# tab_x(), the plate's width spread over its tabs.
TAB_SPACING = P.BRK_W / P.TAB_N

# The tabs stand in the cross-bar's notches with TAB_FIT a side, so they bear
# on the notches' sides once the plate has turned that far about the
# vertical at a tab's far corner, tab_x()'s outermost plus half a tab; until
# then the tie bolts and the bracket's leg take the whole twist.
TAB_FAR_X = (P.TAB_N - 1) / 2.0 * (P.BRK_W / 2.0) + P.TAB_W / 2.0
TAB_TURN = P.TAB_FIT / TAB_FAR_X

# The tie bracket's upright leg under one bolt's pull: ASSUMED to work over
# half its length, the bolt's share of it. spine-loads.py takes the whole
# length under the couple both bolts carry together.
LEG_UNDER_BOLT = P.TIE_LEN / 2.0
# The bolt's pull on the leg, a cantilever from its heel: how far the plate
# turns under it, and so the pull at which the tabs start to bear.
LEG_ARM = P.SPINE_Z0 - P.TIE_BOLT_Z
LEG_K = 3.0 * E_AL * (LEG_UNDER_BOLT * P.TIE_T ** 3 / 12.0) / LEG_ARM ** 3
LEG_PULL_AT_TABS = TAB_TURN * P.TIE_BOLT_X * LEG_K

# The axle's clamp on the dropout: the spacer on its outboard face, the
# collar's width across, and the axle's washer on its inboard face, both
# bored for the thread. The slot is longer than they are wide, so they bear
# on the plate only beside it.
CLAMP_R = min(P.AXLE_COLLAR_D, P.AXLE_WASHER_OD) / 2.0
CLAMP_BORE_R = max(P.AXLE_SPACER_BORE, P.AXLE_THREAD_D) / 2.0
SLOT_HALF_W = (P.AXLE_FLAT + 2 * P.SLOT_FIT) / 2.0
SLOT_LEN = 2.0 * (P.SLOT_END_C + SLOT_HALF_W)
assert SLOT_LEN > 2.0 * CLAMP_R, "the clamp now bears past the slot's ends"
# The plate beside the slot, bent about the vertical between the clamp's
# edge and a tie bolt: the bolt's point reaction spreads at 45 deg over that
# gap, from its washer's width (the best estimate) or from a point (the low
# end), and at most the plate's whole height carries it. ASSUMED spread.
PLATE_H = P.SPINE_Z0 - P.BRK_Z0
_BOLT_GAP = P.TIE_BOLT_X - CLAMP_R
BESIDE_SLOT_H = (P.ISO_METRIC[P.TIE_BOLT_M]["washer_od"] + 2.0 * _BOLT_GAP,
                 2.0 * _BOLT_GAP, PLATE_H)
# The dropout's net width through the tie bolts' holes, for its twist.
PLATE_NET_W = P.BRK_W - 2 * P.ISO_METRIC[P.TIE_BOLT_M]["clear"]

# A skirting board or a ledge on the wall, as tall as the rear guards stand:
# from their foot to deck 1's underside.
LEDGE_Z = (P.REAR_GUARD_Z0, P.DECK_Z)


def footprint():
    """The model's plan at rest, robot-frames.json's at_rest: every part and
    the bumper band's reserved room, in the model's frame, mm. The frames
    are relative to the floor under the drive axle's middle."""
    with open(paths.ROBOT_FRAMES) as f:
        rest = json.load(f)["footprint"]["at_rest"]
    return [(1000.0 * x + P.AXLE_X, 1000.0 * y) for x, y in rest]


def frames():
    """robot-frames.json: the sensors' frames and the slot's settings."""
    with open(paths.ROBOT_FRAMES) as f:
        return json.load(f)


def unit(deg):
    return math.cos(math.radians(deg)), math.sin(math.radians(deg))


def rear_headings(step=REAR_STEP):
    """90 to 180 deg, the rear half's own side; its mirror ties."""
    n = int(round((180.0 - REAR[0]) / step))
    return [REAR[0] + i * step for i in range(n + 1)]


def outline_point(deg):
    """Where the base's outline meets a wall at a heading: (x, y), and the
    skirt panels there. Square on, the flat face between the corners'
    tangent points meets it whole, and its middle stands for it."""
    u = unit(deg)
    best = outline_reach(u)
    hits = [(cx + r * u[0], cy + r * u[1]) for cx, cy, r in P.corners()
            if cx * u[0] + cy * u[1] + r > best - 1e-9]
    if len(hits) > 1:
        x = sum(h[0] for h in hits) / len(hits)
        y = sum(h[1] for h in hits) / len(hits)
        ys = sorted(set(round(h[1], 6) for h in hits))
        xs = sorted(set(round(h[0], 6) for h in hits))
        # the face's panels, sampled a millimetre in from its ends, so a
        # seam at a tangent point does not name the next panel
        if len(ys) > 1:         # a face along Y: the rear (or front) face
            at = [(x, yy) for yy in (ys[0] + 1.0, 0.0, ys[-1] - 1.0)]
        else:                   # a face along X: a side face
            at = [(xx, ys[0]) for xx in (xs[0] + 1.0, (xs[0] + xs[-1]) / 2.0,
                                         xs[-1] - 1.0)]
        tags = []
        for px, py in at:
            tag = P.panel_at(px, py)
            if tag not in tags:
                tags.append(tag)
        return (x, y), tags, hits
    x, y = hits[0]
    return (x, y), [P.panel_at(x, y)], hits


def caster_lead(deg):
    """How far a front caster's wheel, trailing toward the wall, reaches past
    the outline at a heading, mm; negative inside it."""
    u = unit(deg)
    return (max(x * u[0] + y * u[1] for k, x, y in contacts(u)
                if k == "caster") + WHEEL_R - outline_reach(u))


def band_lead(deg, plan=None):
    """How far the model's plan at rest, the band's reserved room with it,
    reaches past the outline at a heading, mm, its chord taken off; 0 where
    it does not by a hundredth of a millimetre."""
    plan = footprint() if plan is None else plan
    u = unit(deg)
    lead = max(x * u[0] + y * u[1] for x, y in plan) - outline_reach(u) - CHORD
    return lead if lead > 0.01 else 0.0


def lead_span(lead):
    """(from, to, most) of the rear headings over which lead(deg) > 0."""
    on = [(d, lead(d)) for d in rear_headings()]
    on = [(d, v) for d, v in on if v > 0.0]
    if not on:
        return None
    return on[0][0], on[-1][0], max(v for _d, v in on)


def slot_pitch():
    """{setting: (pitch deg, nose up or down)}: how far the chassis turns
    with the axle at each end of its slot, robot-frames.json's own figure.
    Its pitch is REP 103's, nose down positive."""
    out = {}
    for name, s in frames()["slot_settings"].items():
        out[name] = math.degrees(s["pitch"])
    return out


def pitch_rad(name):
    """slot_pitch()'s setting `name`, rad."""
    return math.radians(slot_pitch()[name])


def _reach(v, corners):
    """How far a rounded outline, as (centre X, centre Y, radius) arcs,
    reaches along v, mm; v need not be a unit vector."""
    n = math.hypot(v[0], v[1])
    return max(cx * v[0] + cy * v[1] + r * n for cx, cy, r in corners)


def in_well(x, y):
    """Whether a point in plan stands in a wheel well, where deck 1 is cut
    back: over AXLE_X +- WELL_X, from the side edge in to WELL_Y."""
    return abs(x - P.AXLE_X) < P.WELL_X - 1e-9 and abs(y) > P.WELL_Y + 1e-9


def deck1_reach(v):
    """How far deck 1's own plan reaches along v, mm: the outline cut back at
    each wheel well, as build/v3/decks.py's wells() cut it. Each arc's
    farthest point counts unless a well took it; then the outline's points
    at the well's ends do. The model's data files carry no outline of deck
    1, so this is the same parameters the build cuts it by."""
    n = math.hypot(v[0], v[1])
    best = []
    for cx, cy, r in P.corners():
        x, y = cx + r * v[0] / n, cy + r * v[1] / n
        if not in_well(x, y):
            best.append(x * v[0] + y * v[1])
    for x in (P.AXLE_X - P.WELL_X, P.AXLE_X + P.WELL_X):
        h = P.half_width(x)
        best += [x * v[0] + h * v[1], x * v[0] - h * v[1]]
    return max(best)


def deck1_inset(deg):
    """How far deck 1's edge stands inside the outline at a heading, mm."""
    u = unit(deg)
    return outline_reach(u) - deck1_reach(u)


def deck1_strip_end():
    """Where deck 1's rear strip ends beside each well, (x, y) on its corner
    arc, and the heading past which the outline meets the wall on the strip,
    deg: up to it the outline's corner stands over the well."""
    x = P.AXLE_X - P.WELL_X
    y = P.half_width(x)
    cx, cy, _r = P.corners()[1]
    return (x, y), math.degrees(math.atan2(y - cy, x - cx))


# The rear guards, as build/v3/rear_guard.py draws them: trimmed
# params.REAR_GUARD_OUTLINE_IN inside the outline at their back and round the
# rear corner (ADR-0035), their outer face a printed fit inside the skirt
# wall's inner face, and their back a printed fit inside the fall plane. Each
# guard's blocks and wall stand under deck 1, and the wall's top runs on up
# through the well, between its ends a fit in, to just under the skirt's foot.
GUARD_FIT = D.PETG_FIT_MM
GUARD_IN = P.REAR_GUARD_OUTLINE_IN
GUARD_OUTER_Y = P.REAR_GUARD_Y[1] - GUARD_FIT
GUARD_Z = (P.REAR_GUARD_Z0, P.DECK_Z)
GUARD_TOP = P.SKIRT_Z0 - P.REAR_GUARD_LEDGE_GAP
GUARD_WELL_X = (P.AXLE_X - P.WELL_X + GUARD_FIT,
                P.AXLE_X + P.WELL_X - GUARD_FIT)


def guard_back_x(z):
    """rear_guard.py's back_x(): each guard's back at height z, a printed fit
    inside the fall plane at params.FALL_R, at whichever slot setting puts
    the plane farthest forward."""
    out = []
    for _name, dz in P.SLOT_SETTINGS:
        (ex, ez), (nx, nz) = P.fall_line(P.AXLE_Z + dz, P.FALL_R)
        out.append(ex + (GUARD_FIT - (z - ez) * nz) / nx)
    return max(out)


def guard_reach(v, z, inset=GUARD_IN):
    """How far the left rear guard reaches along v at height z, mm, v in the
    rear-left quarter. Under deck 1 its plan is its back at guard_back_x(z)
    or `inset` inside the rear face, whichever is farther in, its outer face
    at GUARD_OUTER_Y as far forward as its front block's end, and round the
    corner between them the outline's arc `inset` mm in. Above deck 1's
    underside only the wall's top stands, between the well's ends."""
    n = math.hypot(v[0], v[1])
    cx, cy, r = P.corners(inset)[1]
    if z > P.DECK_Z:
        x_lo, x_hi, y_lo = GUARD_WELL_X[0], GUARD_WELL_X[1], P.REAR_GUARD_WALL_Y
    else:
        x_lo = max(guard_back_x(z), P.BASE_XR + inset)
        x_hi, y_lo = P.REAR_GUARD_X[1], P.REAR_GUARD_Y[0]

    def arc_y(x):
        return cy + math.sqrt(max(r * r - (x - cx) ** 2, 0.0)) if x < cx \
            else math.inf
    pts = [(x_lo, y_lo), (x_lo, min(GUARD_OUTER_Y, arc_y(x_lo))),
           (x_hi, GUARD_OUTER_Y)]
    if GUARD_OUTER_Y > cy:
        pts.append((max(x_lo, cx - math.sqrt(max(r * r - (GUARD_OUTER_Y - cy)
                                                 ** 2, 0.0))), GUARD_OUTER_Y))
    x, y = cx + r * v[0] / n, cy + r * v[1] / n
    if x >= x_lo and y <= GUARD_OUTER_Y:
        pts.append((x, y))
    return max(px * v[0] + py * v[1] for px, py in pts)


GUARD_ZS = [GUARD_Z[0] + i for i in range(int(GUARD_TOP - GUARD_Z[0]) + 1)]


def guard_back_inset(z, deg=180.0, inset=GUARD_IN):
    """How far a rear guard stands inside the outline at height z and a
    heading, mm, upright with the axle in the middle of its slot."""
    u = unit(deg)
    return outline_reach(u) - guard_reach(u, z, inset)


def guard_trim_z():
    """The height, mm, below which the fall plane's cut sets a rear guard's
    back, and above which REAR_GUARD_OUTLINE_IN does: guard_back_x() leans
    forward going down."""
    lo, hi = GUARD_Z
    for _ in range(50):
        mid = (lo + hi) / 2.0
        if guard_back_x(mid) > P.BASE_XR + GUARD_IN:
            lo = mid
        else:
            hi = mid
    return hi


def guard_built():
    """The left rear guard's built extents, mm, from print-geometry.json's
    bounding box: ((back X, front X), (inner Y, outer Y), (foot Z, top Z)).
    The box gives sizes only, so each is laid from an end the trim does not
    move: the front block's end, the inner face and the foot."""
    with open(paths.PRINT_GEOMETRY) as f:
        bx, by, bz = json.load(f)["parts"]["RearGuard_L"]["bbox"]
    return ((P.REAR_GUARD_X[1] - bx, P.REAR_GUARD_X[1]),
            (P.REAR_GUARD_Y[0], P.REAR_GUARD_Y[0] + by),
            (P.REAR_GUARD_Z0, P.REAR_GUARD_Z0 + bz))


def guard_give(deg, z_face=WALL_Z, inset=GUARD_IN):
    """How far the face at z_face must give way, pressed back, before a rear
    guard meets a wall at a heading, mm: the base turning nose up about the
    stop's line at the axle's height, the axle in the middle of its slot and
    the tyre rigid, so each point presses in as far as it stands above the
    stop. The guard's nearest point over its height decides it."""
    return min(guard_back_inset(z, deg, inset) * (z_face - TYRE_R)
               / (z - TYRE_R) for z in GUARD_ZS)


def guard_lead(deg, pitch, inset=GUARD_IN):
    """How far a rear guard reaches past (+) or stands inside (-) what of the
    outline stands flush, at a heading with the chassis pitched by `pitch`,
    rad, REP 103's, nose down positive: the skirt and the lid from Z 136 to
    the lid's top on the outline, and deck 1, Z 130 to 136, on its own
    plan. A pitch moves a point at height z along X by z sin(pitch)."""
    u = unit(deg)
    c, s = math.cos(pitch), math.sin(pitch)
    v = (c * u[0], u[1])
    lift = s * u[0]
    flush = max([_reach(v, P.corners()) + z * lift
                 for z in (P.SKIRT_Z0, WALL_Z)]
                + [deck1_reach(v) + z * lift
                   for z in (P.DECK_Z, P.DECK_Z + P.DECK_T)])
    return max(guard_reach(v, z, inset) + z * lift for z in GUARD_ZS) - flush


def rear_parts():
    """What else could meet a wall behind, as (name, [(x, y, z)], note):
    each part's plan corners from params.py, at its highest and lowest."""
    tyre_y = (P.TRACK / 2.0 - P.TYRE_W / 2.0, P.TRACK / 2.0 + P.TYRE_W / 2.0)
    fork_y = P.HEAD_W / 2.0 + P.FORK_GAP + P.FORK_ARM_T
    fork_top = P.HEAD_Z + P.FORK_BOSS_D / 2.0
    cover = P.MAST_COVER_W / 2.0
    out = [
        ("the drive tyres",
         [(P.AXLE_X + sx * TYRE_R, sy * y, z) for sx in (-1, 1)
          for sy in (-1, 1) for y in tyre_y for z in (0.0, P.TYRE_D)],
         "their tread"),
        ("the motors' outboard end covers", motor_cover_points(),
         "params.motor_cap_profile() turned about the axle"),
        ("the rear ToF's body, its face's corners", tof_rear_corners(),
         "pitched TOF_TILT down, so its top edge leans out"),
        ("the LiDAR",
         [(P.LIDAR_X + P.LIDAR_POD_X, sy * P.LIDAR_BODY_Y, z)
          for sy in (-1, 1) for z in (P.LIDAR_Z0, P.LIDAR_Z0 + P.LIDAR_BODY_H)]
         + [(P.LIDAR_X + P.LIDAR_HEAD_R * math.cos(a),
             P.LIDAR_HEAD_R * math.sin(a), P.LIDAR_Z0 + P.LIDAR_BODY_H)
            for a in (i * math.tau / 72 for i in range(72))],
         "its pod and its head"),
        ("the mast cover",
         [(sx * cover, sy * cover, z) for sx in (-1, 1) for sy in (-1, 1)
          for z in (P.MAST_COVER_SPANS[0][0], P.MAST_COVER_SPANS[-1][1])],
         "square, its corners' radius left out"),
        ("the tilt fork",
         [(x, sy * fork_y, fork_top) for x in (-P.FORK_ARM_D / 2.0,
                                               P.FORK_ARM_D / 2.0)
          for sy in (-1, 1)]
         + [(-P.FORK_PLATE_XR, sy * fork_y, FORK_PLATE_TOP)
            for sy in (-1, 1)],
         "its arms' tops and its plate's rear top edge"),
        ("the head, tilted up to %.0f deg either way" % HEAD_TILT,
         HEAD_CORNERS, "its shell's corners"),
    ]
    return out


# The tilt fork's plate stands on the plug's flange, on the column's top:
# build/v3/tilt_fork.py's FORK_Z0, and its top FORK_FLANGE_T above it.
FORK_PLATE_TOP = (P.HEAD_Z - P.COL_TOP_GAP + P.FORK_PLUG_T + P.FORK_FLANGE_T)


def motor_cover_points(profile=None):
    """Each motor's outboard end cover as points, (x, y, z): its half
    section, params.motor_cap_profile(), turned about the axle, each of its
    corners at the front, the back, the top and the bottom of its circle.
    The plan's reach along a heading is at one of them."""
    profile = P.motor_cap_profile() if profile is None else profile
    y0 = P.TRACK / 2.0 + P.TYRE_W / 2.0
    return [(P.AXLE_X + dx * r, sy * (y0 + d), P.AXLE_Z + dz * r)
            for d, r in profile for sy in (-1, 1)
            for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1))]


def motor_cover_box():
    """The cover as a box, its flange's radius all along its length: the
    conservative stand-in for its profile."""
    return motor_cover_points(((0.0, P.MOTOR_CAP_FLANGE_R),
                               (P.MOTOR_CAP_L, P.MOTOR_CAP_FLANGE_R)))


def tof_rear_corners():
    """The rear ToF's body at its outward face, robot-frames.json's frame:
    the face's corners, TOF_BODY_W across and TOF_BODY_H tall, the face
    pitched TOF_TILT down, so its top edge leans out past the frame's
    centre and the bottom edge in. The body runs on inboard of the face."""
    tof = frames()["frames"]["tof_rear"]["xyz"]
    x0, z0 = 1000.0 * tof[0] + P.AXLE_X, 1000.0 * tof[2]
    t = math.radians(P.TOF_TILT)
    h = P.TOF_BODY_H / 2.0
    return [(x0 - s * h * math.sin(t), sy * P.TOF_BODY_W / 2.0,
             z0 + s * h * math.cos(t)) for s in (-1, 1) for sy in (-1, 1)]


def part_inset(points):
    """(least distance inside the outline over the rear half, mm, its
    heading, its height; the least lean about the lid's edge at which a
    point above the lid would reach the wall, deg, or None)."""
    best, lean = None, None
    for deg in rear_headings(1.0):
        u = unit(deg)
        s_wall = outline_reach(u)
        for x, y, z in points:
            s = x * u[0] + y * u[1]
            if best is None or s_wall - s < best[0]:
                best = (s_wall - s, deg, z)
            if z > WALL_Z:
                a = math.degrees(math.atan2(s_wall - s, z - WALL_Z))
                lean = a if lean is None else min(lean, a)
    return best + (lean,)


def band_lean(proud, z_top=P.BAND_Z1):
    """A base held off a side wall by the band's room, `proud` mm out of the
    side face, its top edge at z_top, leaning toward the wall about that
    edge as it slides out: (lean at which the lid's edge reaches the wall,
    at which the head or the fork does), deg."""
    pivot = (P.BASE_Y + proud, z_top)
    lid = math.degrees(math.atan2(proud, WALL_Z - z_top))
    high = [(abs(y), z) for _x, y, z in HEAD_CORNERS]
    fork_y = P.HEAD_W / 2.0 + P.FORK_GAP + P.FORK_ARM_T
    high.append((fork_y, P.HEAD_Z + P.FORK_BOSS_D / 2.0))
    head = min(math.degrees(math.atan2(pivot[0] - y, z - pivot[1]))
               for y, z in high)
    return lid, head


def band_proud_for_lid(z_top=P.BAND_Z1):
    """The most the band's room may stand out of the side face, mm, for the
    lid's edge to reach a side wall before the head or the fork."""
    lo, hi = 0.0, P.BAND_OUT
    for _ in range(50):
        mid = (lo + hi) / 2.0
        lid, head = band_lean(mid, z_top)
        if lid < head:
            lo = mid
        else:
            hi = mid
    return lo


def wall_reactions_at(deg, push=None, z_wall=WALL_Z, z_stop=None):
    """wall_reactions() at any heading in the rear half: the wall square to
    the heading, the push at the head toward it, the drive tyres held from
    sliding away by a stop too tall to climb. Statics in the plane of the
    heading about the stop's line, the far side lifting - straight back the
    casters, across the far tyre and caster - so the weight acts on the near
    tyre's line. Off straight back the robot needs a second floor contact
    to stand, which keeps a share of the weight farther from the wall and
    so adds a little to both reactions; this leaves it out. Returns (on the
    wall, on the stop, the weight's lever mm, the heading's unit vector)."""
    push = P.SHOVE_N if push is None else push
    z_stop = TYRE_R if z_stop is None else z_stop
    u = unit(deg)
    s_near = max(x * u[0] + y * u[1] for x, y in P.DRIVE_CONTACTS)
    lever = s_near - P.PACKED_CG_X * u[0]
    lid = ((push * (PUSH_Z - z_stop) - PACKED_KG * G * lever)
           / (z_wall - z_stop))
    return lid, lid - push, lever, u


assert all(math.isclose(a, b) for a, b in
           zip(wall_reactions_at(180.0)[:2], wall_reactions(end=-1))), \
    "wall_reactions_at() straight back is not wall_reactions()"


def deck_edge_share(push=None):
    """When the wall's reaction stays on the lid's edge, as taken here: the
    lid's edge, pressed back, must give way no more than 1 / ratio times as
    far as the tyre squashes against the stop for the same force, or deck
    1's edge reaches the wall too, low down. A nose-up turn about the stop
    presses the rear face into the wall in proportion to the height above
    it, so with the lid's edge alone carrying L the deck's top edge stays
    off while k_lid / k_tyre >= a L / (S (b - a)), a and b the deck's top
    and the lid's edge above the stop."""
    lid, stop, _lever, _u = wall_reactions_at(180.0, push)
    a = P.DECK_Z + P.DECK_T - TYRE_R
    b = WALL_Z - TYRE_R
    return a * lid / (stop * (b - a))


def axle_section():
    """The axle's least section: a circle of radius AXLE_ROOT_R cut by the
    flats at +-AXLE_FLAT / 2. (I about the vertical, x across the flats,
    the way a push along X bends it; I about X, the way a load up bends it;
    and the section's outline, for the peak of the two together)."""
    r, f = AXLE_ROOT_R, min(P.AXLE_FLAT / 2.0, AXLE_ROOT_R)

    def i_vert(x):          # integral of x^2 * 2 sqrt(r^2 - x^2)
        s = math.sqrt(max(r * r - x * x, 0.0))
        return 2.0 * ((x * (2 * x * x - r * r) * s) / 8.0
                      + r ** 4 / 8.0 * math.asin(x / r))

    def i_horiz(x):         # integral of 2/3 (r^2 - x^2)^(3/2)
        s = math.sqrt(max(r * r - x * x, 0.0))
        return 2.0 / 3.0 * ((x * (5 * r * r - 2 * x * x) * s) / 8.0
                            + 3.0 * r ** 4 / 8.0 * math.asin(x / r))
    iz = i_vert(f) - i_vert(-f)
    ix = i_horiz(f) - i_horiz(-f)
    edge = [(r * math.cos(t), r * math.sin(t))
            for t in (i * math.tau / 720 for i in range(720))]
    edge = [(max(-f, min(f, x)), z) for x, z in edge]
    return iz, ix, edge


def axle_stress(sx, v):
    """The bending stress at the axle's least section, MPa: the stop's push
    sx along X and the tyre's load v, both at the tyre's centreline,
    params.BRK_OFF outboard of the dropout's face."""
    iz, ix, edge = axle_section()
    mz, mx = P.BRK_OFF * sx, P.BRK_OFF * v
    return max(abs(mz * x / iz + mx * z / ix) for x, z in edge)


def spine_loads():
    """spine-loads.py, whose sections and tab-joint couple the load path
    below uses."""
    spec = importlib.util.spec_from_file_location(
        "spine_loads", paths.study("spine-loads.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def caster_dropout_fixing():
    """caster-dropout-fixing.py, for its tie bolts' proof load. It loads
    this study inside its own main(), not at import."""
    spec = importlib.util.spec_from_file_location(
        "caster_dropout_fixing", paths.study("caster-dropout-fixing.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Each link a tyre's share crosses, from the tyre to the cross-bar, as (name,
# what it is, the model in a few words, what it is held to). sx is the
# share's push in the tyre's plane, sy along its axle, v the floor's load up
# on the tyre.
LINKS = (
    ("motor", "the motor", "its radial load, against the drawing's maximum",
     "rating"),
    ("axle", "the motor's axle", "bent at the dropout's face, both ways at "
     "once", "stress"),
    ("slot", "the dropout's slot", "the axle's flats bearing in it", "yield"),
    ("twist", "the dropout, twisted", "about the vertical, axle to cross-bar, "
     "St Venant's on its net section through the tie bolts' holes: a "
     "strip's formula, which a plate this short and wide does not obey, "
     "kept as a cross-check", "yield"),
    ("beside slot", "the dropout beside its slot", "bent about the vertical "
     "at the clamp's edge, held at the tie bolts, on the bolt's 45 deg "
     "spread", "yield"),
    ("cantilever", "the dropout, bent out of its plane", "from the cross-bar, "
     "its whole width", "yield"),
    ("tab ends", "the tabs on their notches' ends", "bearing, in the plate's "
     "plane", "yield"),
    ("tab sides", "the tabs on their notches' sides", "bearing, the twist's "
     "couple or the joint's", "yield"),
    ("bolt", "the worst tie bolt", "both couples on it one way round, the "
     "twist's share up to the tabs' bearing, of its proof", "proof"),
    ("leg", "the tie bracket's upright leg", "at its heel, the couple and one "
     "bolt's pull, the twist's share up to the tabs' bearing", "yield"),
    ("bar, in plane", "the cross-bar, in its plane", "at the stem's edge",
     "yield"),
    ("bar, across", "the cross-bar, out of its plane", "at the stem's edge, "
     "the tyre's load and its axial push", "yield"),
)


def _kind(name):
    return dict((n, k) for n, _what, _m, k in LINKS)[name]


def _what(name):
    return dict((n, w) for n, w, _m, _k in LINKS)[name]


def side_share():
    """The share of the weight on the tyre nearest a side wall: the casters
    fore-aft, as after driving, the near caster still on the floor, since
    the CG stands ahead of the axle and the tyre alone cannot carry it."""
    return ((P.FRONT_SUPPORT_X - P.PACKED_CG_X)
            / (P.FRONT_SUPPORT_X - P.AXLE_X))


def clamp_arm(n=2000):
    """How far from the axle the clamp's twist bears on each side of the
    slot, mm. The clamp twists the plate about the vertical as a pressure
    growing with x across its annulus, CLAMP_BORE_R to CLAMP_R, and the
    annulus bears only where |x| passes the slot's half width, so its
    resultant stands at the ratio of the moments of x^2 and x there."""
    num = den = 0.0
    dx = (CLAMP_R - SLOT_HALF_W) / n
    for i in range(n):
        x = SLOT_HALF_W + (i + 0.5) * dx
        h = 2.0 * (math.sqrt(CLAMP_R ** 2 - x * x)
                   - math.sqrt(max(CLAMP_BORE_R ** 2 - x * x, 0.0)))
        num += x * x * h
        den += x * h
    return num / den


def beside_slot(mz):
    """The dropout bent about the vertical by the twist mz, N.mm, as a beam
    along X held at its tie bolts, +-TIE_BOLT_X, the clamp's couple coming
    in at +-clamp_arm(). The bending is antisymmetric, so nothing bends it
    at the axle itself; it is most at the clamp's edge, where only the bolt's
    reaction acts. Returns (the moment at the slot's edge and at the clamp's
    edge, as fractions of mz; the stress at the slot's edge on the
    ligaments' height above and below the slot, MPa; and at the clamp's edge
    on each of BESIDE_SLOT_H, MPa)."""
    xc, xb = clamp_arm(), P.TIE_BOLT_X
    reaction, push = mz / (2.0 * xb), mz / (2.0 * xc)
    m_slot = reaction * (xb - SLOT_HALF_W) - push * (xc - SLOT_HALF_W)
    m_clamp = reaction * (xb - CLAMP_R)
    ligament = PLATE_H - SLOT_LEN
    return (m_slot / mz, m_clamp / mz,
            m_slot / (ligament * P.BRK_T ** 2 / 6.0),
            [m_clamp / (h * P.BRK_T ** 2 / 6.0) for h in BESIDE_SLOT_H])


def leg_pull(per_bolt):
    """The twist's pull on each tie bolt that the bracket's leg takes, N:
    all of it until the plate has turned the tabs' fit, TAB_TURN, at
    LEG_PULL_AT_TABS; past that the tabs, bearing, take the rest. Rigid
    tabs and the leg's own bending alone, the stiffest the bolts' path can
    be: the plate's flex and the bolts' seating let the tabs bear sooner,
    and the tabs' corners crush a little, so the leg's share is a hand
    estimate either way."""
    return min(per_bolt, LEG_PULL_AT_TABS)


def plate_turn(sx):
    """How far the dropout turns about the vertical, rad, while the bracket's
    leg alone takes the twist of sx, N, in the tyre's plane: each bolt's
    pull over the leg's stiffness, over the bolts' half spacing."""
    per_bolt = P.BRK_ARM * sx / (2.0 * P.TIE_BOLT_X)
    return per_bolt / LEG_K / P.TIE_BOLT_X


def seat_check(bolt_n, sl):
    """The leg at a tie bolt's spot-face under the bolt's force bolt_n, N:
    (the bending stress at the spot-face's rim, MPa, the bolt's force on its
    arm there over LEG_UNDER_BOLT at TIE_SEAT_T less the bolt's hole, the
    least section with the most moment; and the force, N, that would shear
    the seat out round the head or its washer, the smaller)."""
    m6 = P.ISO_METRIC[P.TIE_BOLT_M]
    z = (LEG_UNDER_BOLT - m6["clear"]) * P.TIE_SEAT_T ** 2 / 6.0
    ring = math.pi * min(m6["head_d"], m6["washer_od"])
    return (bolt_n * sl.SEAT_R / z,
            ring * P.TIE_SEAT_T * YIELD / math.sqrt(3.0))


def tyre_path(sx, sy, v, sl=None, proof=None, tabs_bear=True):
    """{link: (value, unit)} for one tyre's share: sx in its plane, sy along
    its axle, both at the axle's height, and v up through it from the floor.

    The stop's push meets the tyre at the axle's height, so it acts through
    the axle at the tyre's centreline, BRK_ARM outboard of the dropout's
    mid-plane: in the tyre's plane it loads the dropout in its plane and
    twists it about the vertical by sx x BRK_ARM; along the axle it bends
    the dropout out of its plane from the cross-bar. The axle itself bends
    at the plate's face, BRK_OFF in. Hand models, no stress raiser or hole.
    With tabs_bear False the bracket's leg takes the whole twist."""
    sl = spine_loads() if sl is None else sl
    if proof is None:
        cdf = caster_dropout_fixing()
        proof = cdf.PROOF_MPA * cdf._TIE["As"]
    mz = P.BRK_ARM * sx                      # about the vertical, N.mm
    m_plate = P.BRK_ARM * v + (P.SPINE_Z0 - P.AXLE_Z) * sy
    m_joint = P.BRK_ARM * v + (sl.BAR_Z - P.AXLE_Z) * sy
    # joint_couple() is linear in its force, so its figures per N.mm of
    # moment hold whatever lever it takes the force on
    m_one, c_one, _tabs, l_one = sl.joint_couple(1.0)
    couple = c_one * m_joint / (1000.0 * m_one)
    leg = l_one * m_joint / (1000.0 * m_one)
    per_bolt = mz / (2.0 * P.TIE_BOLT_X)
    on_leg = leg_pull(per_bolt) if tabs_bear else per_bolt
    out = {
        "motor": (math.hypot(sx, v), "N"),
        "axle": (axle_stress(sx, v), "MPa"),
        "slot": (sx / sl.BEARING_AREA, "MPa"),
        "twist": (math.sqrt(3.0) * mz * P.BRK_T
                  / sl.torsion_j(PLATE_NET_W, P.BRK_T), "MPa"),
        "beside slot": (beside_slot(mz)[3][0] if mz > 0.0 else 0.0, "MPa"),
        "cantilever": (m_plate / sl.Z_SEC, "MPa"),
        "tab ends": (sx / (P.TAB_N * P.BRK_T * P.SPINE_T), "MPa"),
        "tab sides": (max(mz / TAB_SPACING / (P.TAB_W * P.SPINE_T),
                          (couple + sy) / (P.TAB_N * P.TAB_W * P.SPINE_T)),
                      "MPa"),
        "bolt": (on_leg + couple / 2.0, "N"),
        "leg": (leg + on_leg * LEG_ARM
                / (LEG_UNDER_BOLT * P.TIE_T ** 2 / 6.0), "MPa"),
        "bar, in plane": (sx * sl.SIDE_LEVER
                          / (P.SPINE_T * P.SPINE_W ** 2 / 6.0), "MPa"),
        "bar, across": ((v * sl.SIDE_LEVER + sy * (sl.BAR_Z - P.AXLE_Z))
                        / (P.SPINE_W * P.SPINE_T ** 2 / 6.0), "MPa"),
    }
    return out, proof


def link_margin(name, value, proof):
    """A link's figure against what holds it: a stress's margin on yield, a
    bolt's share of its proof, the motor's share of its filed load, or None
    for the axle, whose material no filed document gives."""
    kind = _kind(name)
    if kind == "yield":
        return YIELD / value if value > 0 else math.inf
    if kind == "proof":
        return value / proof
    if kind == "rating":
        return value / MOTOR_MAX_LOAD_N
    return None


def stem_moment(x_s, deg=180.0):
    """The fore-aft moment the wall's couple sends forward through deck 1 and
    the T-spine's stem at station x_s, N.mm, straight back: the rear of the
    base as a free body, the wall at the lid's edge, the stop at the axle and
    the weight on the tyres, taken about deck 1's underside. The weights
    behind x_s are left out; they take a little of it back."""
    lid, stop, _lever, _u = wall_reactions_at(deg)
    w = PACKED_KG * G
    z0 = P.DECK_Z
    # the wall pushes the lid's edge forward, the stop pushes the tyres back
    # at the axle's height, and the floor holds the tyres up
    return abs(-(WALL_Z - z0) * lid + (TYRE_R - z0) * stop
               + (P.AXLE_X - x_s) * w)


def yaw_offset(free_mu, push=None):
    """Straight back, a stop behind one tyre alone: how far across the rear
    face the wall's resultant has to stand, on that tyre's side, for the
    robot not to turn, |Y| mm. The casters lift, so each tyre carries half
    the weight, and the free one grips along X at free_mu: it takes that
    much of the stop's push and turns the other way. Yaw about the middle:
    wall x Y = (stop - grip) x TRACK/2 - grip x TRACK/2."""
    lid, stop, _lever, _u = wall_reactions_at(180.0, push)
    grip = free_mu * PACKED_KG * G / 2.0
    return P.TRACK / 2.0 * (stop - 2.0 * grip) / lid


def free_wall_tyre(factor=P.SHOVE_FACTOR):
    """What a free-standing robot at a wall behind brings to a tyre, at the
    push that slides it out, its motor holding the tyre so it grips at
    TYRE_MU every way, x factor for a shove: [(sx, sy, v)], N, straight back
    with both tyres on the axle line sharing the weight, and straight across
    with the near tyre taking side_share() of it."""
    w = PACKED_KG * G
    back = w / 2.0
    across = w * side_share()
    return [(factor * TYRE_MU * back, 0.0, factor * back),
            (0.0, factor * TYRE_MU * across, factor * across)]


def shell_fixing():
    """shell-fixing.py, for what each rear guard's screws hold."""
    spec = importlib.util.spec_from_file_location(
        "shell_fixing", paths.study("shell-fixing.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def guard_holds():
    """What one rear guard holds, N, as shell-fixing.py's section 12 works it:
    by friction under deck 1 once its inserts have crept, and in bearing,
    each insert on the PETG round it."""
    sh = shell_fixing()
    j = sh.recorded_joint("RearGuardScrew")
    guards = [n for n in sh._family("rear_guard") if n.startswith("RearGuard_")]
    per = j["count"] // len(guards)
    size = j["size"]
    engage = min(j["engage"], sh.INSERT_LE[size])
    it = sh._study("insert-test")
    crept = sh.strip_n(P.ISO_METRIC[size]["d"], engage, "PETG") * it.CREEP_FRAC
    bear = sh.PETG_F * P.INSERT[size]["od"] * sh.INSERT_LE[size]
    return per * sh.JOINT_MU * crept, per * bear


def reverse_press(z_b, mu=TYRE_MU):
    """Reversing into a skirting board z_b mm tall with the motors still
    driving: the push on it, N, at most the tyres' grip. The board's push
    tips the robot nose down onto its casters, whose contacts trail ahead of
    their pivots after rolling backward, so the tyres keep less of the
    weight: F = mu W (x_c - x_cg) / (L + mu z_b), L from the axle to the
    casters' contacts."""
    w = PACKED_KG * G
    x_c = max(x for x, _y in P.support(math.pi))
    return mu * w * (x_c - P.PACKED_CG_X) / (x_c - P.AXLE_X + mu * z_b)


def strike_stop(speed, force):
    """The even stop, mm, over which `force` N brings the robot, rigid,
    moving at `speed` m/s, to rest: its kinetic energy over that force."""
    return 1000.0 * 0.5 * PACKED_KG * speed ** 2 / force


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
    # the round window's whole width at its foot, a bound on its own sections
    for name, z, cuts, note in (
            ("column, at its cable window", P.COL_WIN_Z0,
             [("+x", 0.0, 2.0 * P.COL_WIN_R)],
             "its %.0f mm round hole, whole at its foot: a bound"
             % (2.0 * P.COL_WIN_R)),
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


def outline_where(deg):
    """What of the outline meets a wall at a heading, in words, and its
    skirt panels."""
    (x, y), tags, hits = outline_point(deg)
    if len(hits) > 1:
        xs, ys = [h[0] for h in hits], [h[1] for h in hits]
        if max(ys) - min(ys) > 1.0:
            return ("the rear face, X %+.0f, Y %+.0f to %+.0f"
                    % (x, min(ys), max(ys))), tags
        return ("the side face, Y %+.0f, X %+.0f to %+.0f"
                % (y, min(xs), max(xs))), tags
    return "a rear corner, X %+.0f, Y %+.0f" % (x, y), tags


def _cell(name, value, margin):
    """One case's cell of the load-path table, 16 wide."""
    kind = _kind(name)
    if value <= 0.0:
        return "%16s" % "-"
    if kind == "rating":
        return "%7.0f N %5.0f%%" % (value, 100.0 * margin)
    if kind == "proof":
        return "%7.0f N %5.1f%%" % (value, 100.0 * margin)
    if kind == "stress":
        return "%9.0f MPa   " % value
    return "%6.1f MPa %5.2fx" % (value, margin)


def rear_wall():
    """Section 4: a wall behind the robot, heading by heading."""
    w = PACKED_KG * G
    plan = footprint()
    print("")
    print("4. A WALL BEHIND THE ROBOT - what meets it, what holds it, where it goes")
    print("-" * 72)
    print("  the rear half of the headings, %.0f to %.0f deg, 0 ahead. The model"
          % REAR)
    print("  is mirrored side to side, so 90 to 180 stands for both sides. A flat")
    print("  wall square to the heading, the robot upright, the drawn model;")
    print("  every figure over the half is swept at %.1f deg." % REAR_STEP)

    # ---------------------------------------------------------------- a
    print("")
    print("  a. WHAT MEETS IT FIRST")
    (sx, sy), strip_deg = deck1_strip_end()
    deck_in = [(deck1_inset(d), d) for d in rear_headings()]
    worst_in = max(deck_in)
    print("    the skirt's face and the lid's edge stand flush with the outline at")
    print("    every heading, and deck 1's edge with them but over a wheel well:")
    print("    its rear strip ends at X %+.1f, Y %+.1f beside each well, and the"
          % (sx, sy))
    print("    well runs to X %+.1f, so past %.0f and up to %.1f deg, where the"
          % (P.AXLE_X + P.WELL_X, REAR[0], strip_deg))
    print("    outline's corner stands over the well, deck 1 stands inside it, up")
    print("    to %.2f mm at %.0f deg. There a wall meets the skirt's L-corner,"
          % worst_in)
    print("    whose foot runs over the well with no deck under it, and the lid;")
    print("    elsewhere it meets the outline over its whole height at once,")
    print("    deck 1's underside to the lid's top, Z %.0f to %.0f:"
          % (P.DECK_Z, WALL_Z))
    print("")
    print("    %-8s %-42s %13s  %s" % ("heading", "where the outline meets it",
                                       "deck 1 inside", "panels"))
    for deg in REAR_ROWS:
        where, tags = outline_where(deg)
        print("    %3.0f deg  %-42s %10.2f mm  %s"
              % (deg, where, deck1_inset(deg), ", ".join(tags)))
    cs = lead_span(caster_lead)
    bs = lead_span(lambda d: band_lead(d, plan))
    print("")
    if cs:
        print("    a front caster's wheel, trailing toward the wall, reaches past the")
        print("    outline from %.1f to %.1f deg only, by up to %.1f mm, low down, Z 0"
              % cs)
        print("    to %.0f; the base then leans onto the lid (c below)." % P.CASTER_D)
    if bs:
        print("    the band's reserved room, robot-frames.json's plan at rest,")
        print("    reaches past it at the side from %.1f to %.1f deg, by up to %.1f mm,"
              % bs)
        print("    at Z %.0f to %.0f. The drawn bumper is flush with the skirt."
              % (P.DECK_Z + P.DECK_T, P.BAND_Z1))
    pitch = slot_pitch()
    p_top, p_bot = (math.tan(math.radians(abs(pitch[k])))
                    for k in ("top", "bottom"))
    print("    the slot's setting turns the chassis: with the axle at the top of")
    print("    its slot it pitches %.2f deg nose up, so the lid's edge meets a wall"
          % abs(pitch["top"]))
    print("    straight behind first and deck 1's top edge stands %.2f mm off it;"
          % ((WALL_Z - P.DECK_Z - P.DECK_T) * p_top))
    print("    at the bottom, %.2f deg nose down, deck 1's underside meets it first"
          % abs(pitch["bottom"]))
    print("    and the lid's underside stands %.2f mm off. Where deck 1 stands"
          % ((P.LID_Z0 - P.DECK_Z) * p_bot))
    print("    inside the outline, up to %.1f deg, the skirt's foot, Z %.0f, meets"
          % (strip_deg, P.SKIRT_Z0))
    print("    it first at the bottom instead. In the middle of the slot all of")
    print("    them meet it at once.")
    print("")
    print("    how far inside the outline the rest stand, at their nearest over")
    print("    the half, and the lean about the lid's edge at which a part above")
    print("    the lid would reach the wall:")
    print("")
    print("    %-44s %8s %8s %9s" % ("", "inside", "at", "lean"))
    print("    %-44s %8s %8s %9s" % ("", "mm", "deg", "deg"))
    lean_min = None
    for name, points, _note in rear_parts():
        ins, deg, _z, lean = part_inset(points)
        lean_min = lean if lean_min is None else (
            lean_min if lean is None else min(lean_min, lean))
        print("    %-44s %8.2f %8.0f %9s"
              % (name, ins, deg, "-" if lean is None else "%.1f" % lean))
    for z, label in ((GUARD_TOP, "the rear guards' wall top, in the well, Z %.0f"),
                     (GUARD_Z[1], "the rear guards, at deck 1, Z %.0f"),
                     (GUARD_Z[0], "the rear guards, at their foot, Z %.0f")):
        least = min(guard_back_inset(z, d) for d in rear_headings())
        at = min(d for d in rear_headings()
                 if guard_back_inset(z, d) < least + 0.005)
        print("    %-44s %8.2f %8.0f %9s" % (label % z, least, at, "-"))
    box = part_inset(motor_cover_box())
    print("    the covers as a box, their flange's radius all along, would stand")
    print("    %.1f mm inside at %.0f deg: a conservative stand-in for their profile."
          % box[:2])
    on_trim = [d for d in rear_headings()
               if guard_back_inset(GUARD_Z[0], d) < GUARD_IN + 0.005]
    trim_z = guard_trim_z()
    settings = dict((s, min((-guard_lead(d, pitch_rad(s)), d)
                            for d in rear_headings()))
                    for s in ("top", "middle", "bottom"))
    guard_least = min(settings.values())
    (bx0, bx1), (_by0, by1), (_bz0, bz1) = guard_built()
    as_drawn = (abs(bx0 - (P.BASE_XR + GUARD_IN)) < 0.05
                and abs(by1 - GUARD_OUTER_Y) < 0.05 and abs(bz1 - GUARD_TOP) < 0.05)
    print("    straight back the guards' backs stand %.2f mm inside the rear face"
          % guard_back_inset(GUARD_Z[1]))
    print("    at deck 1 and %.2f mm at their foot: the build trims them %.1f mm,"
          % (guard_back_inset(GUARD_Z[0]), GUARD_IN))
    print("    params.REAR_GUARD_OUTLINE_IN, inside the outline at their back and")
    print("    round the rear corner, and cuts them a printed fit, %.1f mm, inside"
          % GUARD_FIT)
    print("    the fall plane at r %.1f, which passes through deck 1's rear bottom"
          % P.FALL_R)
    print("    edge and leans in below it, so below Z %.1f the fall plane sets the"
          % trim_z)
    print("    back. From %.1f to %.1f deg each guard's corner face stands upright,"
          % (on_trim[0], on_trim[-1]))
    print("    %.2f mm inside, from Z %.0f to %.0f, and at deck 1 on to straight back;"
          % ((GUARD_IN,) + GUARD_Z))
    print("    over the well its wall's top, up to Z %.0f, stands as far in. With"
          % GUARD_TOP)
    print("    the chassis pitched by the slot a guard stands %.2f mm or more inside"
          % guard_least[0])
    print("    what of the outline stands flush, at every heading: %.2f mm with the"
          % settings["top"][0])
    print("    axle at the top of its slot, %.2f in the middle and %.2f at the bottom,"
          % (settings["middle"][0], settings["bottom"][0]))
    print("    there at %.0f deg. The built guard's box, print-geometry.json's, runs"
          % settings["bottom"][1])
    print("    X %+.1f to %+.1f: its back %.2f mm inside the rear face, %s."
          % (bx0, bx1, bx0 - P.BASE_XR,
             "as drawn here" if as_drawn else "NOT as drawn here"))
    print("    -> nothing meets a wall behind before the base's outline but a")
    print("       caster's wheel within %.1f deg of across and the band's room if"
          % ((cs[1] - REAR[0]) if cs else 0.0))
    print("       a band is built to it; every part above the lid stands %.1f deg"
          % lean_min)
    print("       of lean or more inside the lid's edge.")

    # ---------------------------------------------------------------- b
    print("")
    print("  b. BACKED AGAINST IT, WHEN IT SLIDES OUT")
    print("    a frictionless wall, the casters fore-aft, so a drive tyre is the")
    print("    contact nearest the wall at every heading here; held is a push that")
    print("    reaches the shove, %.0f N:" % P.SHOVE_N)
    print("")
    print("    %-8s %11s %11s %13s %14s"
          % ("heading", "a free", "its motor", "a %.0f mm" % STEP_MM,
             "the stop that"))
    print("    %-8s %11s %11s %13s %14s"
          % ("", "tyre", "holds it", "protector", "holds the shove"))
    for deg in REAR_ROWS:
        got = slide_out(headings=[deg])
        cells = []
        for case in ("a free drive wheel", "a drive wheel its motor holds",
                     "a drive wheel against a stop"):
            p = got.get(case, (None,))[0]
            cells.append("%11s" % ("-" if p is None else "held"
                                   if p >= P.SHOVE_N else "%.1f N" % p))
        h = stop_for_shove("a drive wheel against a stop", TYRE_R,
                           headings=[deg])
        print("    %3.0f deg %s %13s %11.1f mm"
              % (deg, " ".join(cells[:2]), cells[2].strip(), h))
    sweep = {}
    for deg in rear_headings(0.5):
        got = slide_out(headings=[deg])
        for case in ("a free drive wheel", "a drive wheel its motor holds"):
            if case in got:
                sweep.setdefault(case, []).append((got[case][0], deg))
    free, held = sweep["a free drive wheel"], sweep["a drive wheel its motor holds"]
    print("")
    print("    over the half a free tyre slides out at %.1f to %.1f N and one its"
          % (min(free)[0], max(free)[0]))
    print("    motor holds at %.1f to %.1f N, the most at %.0f deg; a %.0f mm cable"
          % (min(held)[0], max(held)[0], max(held)[1], STEP_MM))
    print("    protector holds the shove only within %.0f deg of across, and"
          % tyre_stop_band())
    print("    straight back a stop has to stand %.1f mm tall. Where a caster's"
          % stop_for_shove("a drive wheel against a stop", TYRE_R,
                           headings=[180.0]))
    caster = slide_out(headings=[REAR[0]])
    if "a caster that rolls away" in caster:
        print("    wheel is nearest, trailing toward a wall across, it rolls away at")
        print("    %.1f N, slides jammed at %.1f N and climbs a protector at %.1f N."
              % (caster["a caster that rolls away"][0],
                 caster["a jammed caster"][0],
                 caster["a caster against a stop"][0]))
    print("    -> backed against a wall, only a stop at the tyres holds the robot")
    print("       to the shove; otherwise it slides out, and the push stays the")
    print("       free-standing robot's.")

    # ---------------------------------------------------------------- c
    print("")
    print("  c. THE LID BEFORE THE HEAD (decisions.WALL_MEETS_LID_FIRST)")
    rear_leans = [r for r in wall_lean() if REAR[0] <= r[0] <= REAR[1]]
    lid_first = all(r[2] < r[3] for r in rear_leans)
    if rear_leans:
        most = max(rear_leans, key=lambda r: r[2])
        tight = min(rear_leans, key=lambda r: r[3] - r[2])
        print("    where a caster's wheel holds the base off, it leans up to %.1f deg"
              % most[2])
        print("    onto the lid, under %.0f to %.0f N at the head, the lid %.2f deg"
              % (min(r[4] for r in rear_leans), max(r[4] for r in rear_leans),
                 abs(tight[3] - tight[2])))
        print("    of lean %s the head at the least, the head tilted up to %.0f deg"
              % ("ahead of" if lid_first else "BEHIND", HEAD_TILT))
        print("    either way. Elsewhere the lid's edge meets the wall upright, and")
    else:
        print("    the lid's edge meets the wall upright at every rear heading, and")
    head = part_inset(HEAD_CORNERS)
    print("    the head stands %.1f deg of lean inside it at the least."
          % head[3])
    b_lid, b_head = band_lean(P.BAND_OUT)
    print("    the band's room, were a band built to it, would hold the base off a")
    print("    side wall %.1f mm at Z %.0f to %.0f, its tails held across in their"
          % (P.BAND_OUT, P.DECK_Z + P.DECK_T, P.BAND_Z1))
    print("    guides, which do not travel that way. A base sliding out and")
    print("    leaning on its top edge would bring the head or the fork to the")
    print("    wall at %.1f deg of lean, %s the lid at %.1f deg; the lid leads only"
          % (b_head, "before" if b_head < b_lid else "after", b_lid))
    print("    while the room stands %.1f mm or less out of the side."
          % band_proud_for_lid())
    print("    -> on the drawn model decisions.WALL_MEETS_LID_FIRST %s at every"
          % ("holds" if lid_first and head[3] > 0 else "is BROKEN"))
    print("       rear heading; a band built to its room would %s it at a side"
          % ("break" if b_head < b_lid else "keep"))
    print("       wall.")

    # ---------------------------------------------------------------- d
    print("")
    h_hold = stop_for_shove("a drive wheel against a stop", TYRE_R,
                            headings=[180.0])
    print("  d. HELD BY A STOP AT THE TYRES - the reactions, heading by heading")
    print("    a stop that holds the tyres from sliding away, %.1f mm tall or more"
          % h_hold)
    print("    straight back, met at the axle's height, %.1f mm, or below it with"
          % TYRE_R)
    print("    its push through the axle; one %.0f mm tall or more meets the guards"
          % P.REAR_GUARD_Z0)
    print("    first (g). The wall's reaction is taken at the lid's edge, Z %.0f,"
          % WALL_Z)
    print("    where a nose-up turn about the stop presses hardest, and the wall's")
    print("    friction, dragged down there as it turns, would only take some")
    print("    back. Statics in the heading's plane about the stop's line, the")
    print("    far side lifting, the shove %.0f N at the head:" % P.SHOVE_N)
    print("")
    print("    %-8s %-36s %8s %8s %8s %8s"
          % ("heading", "the wall meets", "wall", "stop", "in the", "along"))
    print("    %-8s %-36s %8s %8s %8s %8s"
          % ("", "", "N", "N", "plane N", "axle N"))
    reactions = {}
    for deg in REAR_ROWS:
        lid, stop, _lever, u = wall_reactions_at(deg)
        reactions[deg] = (lid, stop, u)
        where, _tags = outline_where(deg)
        print("    %3.0f deg  %-36s %8.0f %8.0f %8.0f %8.0f"
              % (deg, where, lid, stop, stop * abs(u[0]), stop * abs(u[1])))
    lid180, stop180, _l, _u = wall_reactions_at(180.0)
    lid90, stop90, _l, _u = wall_reactions_at(90.0)
    sweep_lid = [wall_reactions_at(d)[0] for d in rear_headings()]
    print("")
    print("    over the half the wall takes %.0f to %.0f N, the most straight back."
          % (min(sweep_lid), max(sweep_lid)))
    print("    How the stop's force splits between the tyres turns on where the")
    print("    stop meets them: straight back two tyres may share it, and a stop")
    print("    behind one tyre alone, a foot jammed there, puts it all on that")
    print("    tyre; at an angle the far tyre lifts. The load path takes both.")
    y_held, y_free = yaw_offset(TYRE_MU), yaw_offset(0.0)
    edge = P.BASE_Y - P.CORNER_RR
    print("    with the stop at one tyre the wall's reaction cannot be even: for")
    print("    the robot not to turn, its resultant stands on that tyre's side, at")
    print("    |Y| %.0f mm with the free tyre's motor holding it at mu %.1f, or %.0f"
          % (y_held, TYRE_MU, y_free))
    print("    mm with it rolling free, of the straight edge's +-%.0f. Spread evenly"
          % edge)
    print("    it covers Y %+.0f to %+.0f, or %+.0f to %+.0f, of the rear face."
          % (2 * y_held - edge, edge, 2 * y_free - edge, edge))
    kept = P.SHOVE_N * (PUSH_Z - TYRE_R) / (WALL_Z - TYRE_R)
    pinned = wall_reactions_at(180.0, z_stop=0.0)
    print("    were the casters to keep their share of the weight, both reactions")
    print("    straight back would rise %.1f %%; a base pinned at its tyres, at the"
          % (100.0 * (kept / lid180 - 1.0)))
    print("    floor, takes %.0f N on the wall and %.0f N at the pins, less."
          % pinned[:2])

    # ---------------------------------------------------------------- e
    sl = spine_loads()
    cdf = caster_dropout_fixing()
    proof = cdf.PROOF_MPA * cdf._TIE["As"]
    k = P.SHOVE_FACTOR
    share = side_share()
    cases = (("the shove, back, shared", (stop180 / 2.0, 0.0, w / 2.0)),
             ("the shove, one tyre, back", (stop180, 0.0, w / 2.0)),
             ("the shove, one tyre, across", (0.0, stop90, w * share)))
    free_cases = free_wall_tyre(k)
    print("")
    print("  e. WHERE A TYRE'S SHARE GOES - the tyre to the cross-bar")
    print("    each tyre takes its share of the stop's push at the axle's height")
    print("    and its load up from the floor, both at its centreline, %.0f mm"
          % P.BRK_ARM)
    print("    outboard of the dropout's mid-plane and %.0f mm of its face, where"
          % P.BRK_OFF)
    print("    the axle bends. So the push in the tyre's plane twists the dropout")
    print("    about the vertical as well as loading it in its plane, and the push")
    print("    along the axle bends it out of its plane.")
    print("    Straight back the tyres share the weight; across, the near tyre")
    print("    takes %.3f of it, the near caster the rest, since the CG stands"
          % share)
    print("    ahead of the axle. Free-standing at a wall each tyre grips at mu %.1f"
          % TYRE_MU)
    print("    every way, its motor holding, as the robot slides out: x%.0f for a"
          % k)
    print("    shove, the worse of back and across, against %.0fx."
          % D.BASE_PLATE_MIN_DESIGN)
    print("")
    print("    %-14s %16s %16s %16s %16s"
          % ("", "the shove,", "the shove,", "the shove,", "free-standing"))
    print("    %-14s %16s %16s %16s %16s"
          % ("", "back, shared", "one tyre, back", "one tyre, across",
             "x%.0f, vs %.0fx" % (k, D.BASE_PLATE_MIN_DESIGN)))
    under, values = [], {}
    for name, _what_, _model, kind in LINKS:
        cells = []
        for label, (sx, sy, v) in cases:
            value = tyre_path(sx, sy, v, sl, proof)[0][name][0]
            margin = link_margin(name, value, proof)
            cells.append(_cell(name, value, margin))
            if kind == "yield" and margin < D.BASE_PLATE_MIN_SHOVE:
                under.append((name, label, margin))
            values.setdefault(name, []).append(value)
        fv = max(tyre_path(sx, sy, v, sl, proof)[0][name][0]
                 for sx, sy, v in free_cases)
        fm = link_margin(name, fv, proof)
        cells.append(_cell(name, fv, fm))
        if kind == "yield" and fm < D.BASE_PLATE_MIN_DESIGN:
            under.append((name, "free-standing x%.0f" % k, fm))
        print("    %-14s %s" % (name, "".join(cells)))
    print("")
    for name, what, model, _k in LINKS:
        print("      %-14s %s, %s" % (name, what, model))
    # a heading between the two ends that loads a link harder
    print("")
    between = []
    for name, _what_, _model, kind in LINKS:
        ends = max(values[name][1:])
        best = (0.0, None)
        for deg in rear_headings(1.0):
            _lid, stop, _lever, u = wall_reactions_at(deg)
            v = w * (0.5 + (share - 0.5) * abs(u[1]))
            value = tyre_path(stop * abs(u[0]), stop * abs(u[1]), v, sl,
                              proof)[0][name][0]
            if value > best[0]:
                best = (value, deg)
        if best[0] > ends * 1.001:
            between.append((name, best[1], best[0],
                            link_margin(name, best[0], proof)))
    if between:
        print("    between the two ends, one tyre, its weight taken in proportion:")
        for name, deg, value, margin in between:
            print("      %s takes the most at %.0f deg: %s"
                  % (_what(name), deg, _cell(name, value, margin).strip()))
            if _kind(name) == "yield" and margin < D.BASE_PLATE_MIN_SHOVE:
                under.append((name, "one tyre, %.0f deg" % deg, margin))
    print("    %s link takes the most straight back or straight across."
          % ("every other" if between else "every"))

    # the two links a hand model settles least: the plate beside its slot,
    # and the bracket's leg against the tabs
    f_slot, f_clamp, s_lig, s_beside = beside_slot(P.BRK_ARM * stop180)
    print("")
    print("    the dropout beside its slot, one tyre, straight back. The slot,")
    print("    %.1f x %.1f mm, is longer than the clamp is wide, %.0f mm, so the"
          % (2 * SLOT_HALF_W, SLOT_LEN, 2 * CLAMP_R))
    print("    clamp bears only beside it, %.2f mm out on each side; held at the"
          % clamp_arm())
    print("    tie bolts, +-%.0f mm, the plate bends antisymmetrically, nothing at"
          % P.TIE_BOLT_X)
    print("    the axle, %.3f of the twist at the slot's edge and %.3f at the"
          % (f_slot, f_clamp))
    print("    clamp's edge. On the ligaments above and below the slot, %.1f mm,"
          % (PLATE_H - SLOT_LEN))
    print("    the slot's edge is at %.1f MPa, %.2fx; at the clamp's edge %.1f MPa,"
          % (s_lig, YIELD / s_lig, s_beside[0]))
    print("    %.2fx, on the bolt's reaction spread at 45 deg from its washer, %.0f"
          % (YIELD / s_beside[0], BESIDE_SLOT_H[0]))
    print("    mm, the table's figure: %.2fx spread from a point, %.0f mm, to %.2fx"
          % (YIELD / s_beside[1], BESIDE_SLOT_H[1], YIELD / s_beside[2]))
    print("    on the plate's whole height, %.1f mm. Once the tabs bear they take"
          % BESIDE_SLOT_H[2])
    print("    part of the reaction at the plate's top edge, farther out; the")
    print("    v3.9 FEA settles it. St Venant's torsion, the table's twist, is a")
    print("    strip's formula, for a member long against its width: this plate")
    print("    is %.1f mm tall from the axle to the cross-bar and %.0f mm wide, so"
          % (P.SPINE_Z0 - P.AXLE_Z, P.BRK_W))
    print("    it bends rather than twists, and the twist row is a cross-check.")
    leg_rows = []
    for deg in rear_headings(1.0):
        _lid, stop, _lever, u = wall_reactions_at(deg)
        v = w * (0.5 + (share - 0.5) * abs(u[1]))
        args = (stop * abs(u[0]), stop * abs(u[1]), v, sl, proof)
        got = tyre_path(*args)[0]
        leg_rows.append((got["leg"][0],
                         tyre_path(*args, tabs_bear=False)[0]["leg"][0], deg,
                         plate_turn(stop * abs(u[0])), got["bolt"][0]))
    leg_on, _off, leg_deg, turn, _bolt = max(leg_rows)
    leg_alone = max(r[1] for r in leg_rows)
    bears = [r[2] for r in leg_rows if r[3] > TAB_TURN]
    turn_back = plate_turn(stop180)
    worst_bolt = max(r[4] for r in leg_rows)
    seat_mpa, seat_shear = seat_check(worst_bolt, sl)
    print("")
    print("    the tie bracket's upright leg and the tabs. The tabs stand in their")
    print("    notches with %.2f mm a side, so they bear once the plate has turned"
          % P.TAB_FIT)
    print("    %.5f rad, at a tab's far corner, %.0f mm out (%.4f at its middle);"
          % (TAB_TURN, TAB_FAR_X, P.TAB_FIT / (TAB_FAR_X - P.TAB_W / 2.0)))
    print("    until then the bolts and the leg take the whole twist. The leg, a")
    print("    %.0f mm cantilever %.0f mm from its heel to the bolts, %.0f mm wide,"
          % (P.TIE_T, LEG_ARM, LEG_UNDER_BOLT))
    print("    turns the plate %.5f rad straight back, one tyre, and %.5f rad at"
          % (turn_back, turn))
    print("    %.0f deg, where the push along the axle adds the joint's couple:"
          % leg_deg)
    if bears:
        print("    the tabs bear from %.0f to %.0f deg and share the twist there; the"
              % (bears[0], bears[-1]))
        print("    leg is at its worst at %.0f deg, %.1f MPa, %.2fx, and %.1f MPa, %.2fx,"
              % (leg_deg, leg_on, YIELD / leg_on, leg_alone, YIELD / leg_alone))
        print("    were the tabs never to bear.")
    else:
        print("    the tabs do not bear at any heading, so the leg takes the whole")
        print("    twist, at its worst at %.0f deg, %.1f MPa, %.2fx."
              % (leg_deg, leg_on, YIELD / leg_on))
    print("    that is the leg alone, the stiffest the bolts' path can be: the")
    print("    plate's flex and the bolts' seating let the tabs bear sooner, and so")
    print("    does a tighter cut. At %.0f deg they bear once the fit is %.2f mm a"
          % (leg_deg, turn * TAB_FAR_X))
    print("    side or less, and straight back %.2f, while the cut's %.1f mm on"
          % (turn_back * TAB_FAR_X, D.CUT_TOL_MM))
    print("    each edge moves the fit %.1f mm either way. Either way the leg takes"
          % (2.0 * D.CUT_TOL_MM))
    print("    less, so by hand %.2fx is its least margin; the v3.9 base FEA,"
          % (YIELD / leg_alone))
    print("    with contact, settles the share.")
    print("    under each bolt's head the leg is spot-faced to %.0f mm, R%.1f: the"
          % (P.TIE_SEAT_T, sl.SEAT_R))
    print("    worst bolt's %.0f N bends it there at most %.1f MPa, %.2fx, at the"
          % (worst_bolt, seat_mpa, YIELD / seat_mpa))
    print("    spot-face's rim, taking the whole %.0f mm at %.0f mm less the bolt's"
          % (LEG_UNDER_BOLT, P.TIE_SEAT_T))
    print("    hole, so the heel governs; and the seat would shear out round the")
    print("    head at %.0f N, past the bolt's own proof, %.0f N."
          % (seat_shear, proof))
    print("")
    print("    forward of the cross-bar the couple goes on through the T-spine's")
    print("    stem and deck 1 to the base plug, the plates apart, spine-loads.py's")
    print("    section, straight back:")
    for x_s, where in ((P.AXLE_X + P.SPINE_W / 2.0, "the cross-bar's front edge"),
                       (-P.SPINE_PAD_X1, "the pad's rear edge")):
        m = stem_moment(x_s)
        sig = sl.stem_bending_mpa(m / (x_s - P.AXLE_X), x_s)
        if YIELD / sig < D.BASE_PLATE_MIN_SHOVE:
            under.append(("the stem and deck 1", "X %+.0f" % x_s, YIELD / sig))
        print("      at X %+.0f, %-27s %6.1f N.m %6.1f MPa %5.2fx"
              % (x_s, where, m / 1000.0, sig, YIELD / sig))
    print("    the weights behind each section are left out, which takes a")
    print("    little back. spine-loads.py loads the stem backward with no held")
    print("    case; held at a wall behind, this one does.")
    motor = [link_margin("motor", values["motor"][i], proof)
             for i in range(len(cases))]
    axle = max(values["axle"])
    print("")
    print("    -> under the held shove at a wall behind:")
    for name, label, margin in under:
        print("       !! %s, %s: %.2fx, under its %.1fx."
              % (_what(name), label.replace("the shove, ", ""), margin,
                 D.BASE_PLATE_MIN_DESIGN if label.startswith("free")
                 else D.BASE_PLATE_MIN_SHOVE))
    print("       !! the motor's radial load is %.0f%% of the %.1f kg a motor, half"
          % (100.0 * motor[0], V.MOTOR_MAX_LOAD_KG_PAIR / 2.0))
    print("          the %.0f kg a pair its drawing gives as its maximum load,"
          % V.MOTOR_MAX_LOAD_KG_PAIR)
    print("          shared straight back, and %.0f%% on one tyre; that figure"
          % (100.0 * max(motor)))
    print("          names no direction, duty or factor. Across, the stop's")
    print("          %.0f N runs along the axle, an axial load nothing filed"
          % stop90)
    print("          rates.")
    print("       !! the axle's bending at the dropout reaches %.0f MPa on one"
          % axle)
    print("          tyre, which no filed document rates: its material is not")
    print("          given.")
    free_ok = not any(label.startswith("free") for _n, label, _m in under)
    print("       every other link holds the shove at %.1fx by hand, and the"
          % D.BASE_PLATE_MIN_SHOVE)
    print("       free-standing robot at a wall, x%.0f, %s %.0fx at every link."
          % (k, "holds" if free_ok else "does NOT hold", D.BASE_PLATE_MIN_DESIGN))
    print("       the two a hand model settles least: the dropout beside its slot,")
    print("       %.2fx (%.2f to %.2fx), and the tie bracket's leg, %.2fx at %.0f deg,"
          % (YIELD / s_beside[0], YIELD / s_beside[1], YIELD / s_beside[2],
             YIELD / leg_on, leg_deg))
    print("       %s: for the v3.9 base FEA, with contact."
          % ("the tabs not bearing" if not bears else
             "%.2fx were the tabs never to bear" % (YIELD / leg_alone)))
    if under:
        print("       each figure under its target is a hand model's; the v3.9 base")
        print("       FEA, with contact, settles them.")

    # ---------------------------------------------------------------- f
    ratio = deck_edge_share()
    low = wall_reactions_at(180.0, z_wall=P.DECK_Z)
    over_well = [wall_reactions_at(d)[0] for d in rear_headings()
                 if REAR[0] < d < strip_deg]
    on_strip = [wall_reactions_at(d)[0] for d in rear_headings()
                if strip_deg <= d < 180.0]
    well_heads = [d for d in rear_headings() if REAR[0] < d < strip_deg]
    behind = min(guard_back_inset(z, d) for d in well_heads for z in GUARD_ZS)
    print("")
    print("  f. FOR THE v3.9 FEAs - what the rear face and the lid's edge take")
    print("    the skirt FEA takes the wall's reaction on the lid's edge, Z %.0f to"
          % P.LID_Z0)
    print("    %.0f: straight back %.0f N along the rear face's straight edge, Y %+.0f"
          % (WALL_Z, lid180, -edge))
    print("    to %+.0f, over BR, B and BL, and with the stop at one tyre the same"
          % edge)
    print("    force with its resultant at |Y| %.0f to %.0f mm, on that tyre's side;"
          % (y_held, y_free))
    print("    at a rear corner, on a vertical line down BL's corner at the point")
    print("    the table above gives, taken at its top: from %.1f deg on to straight"
          % strip_deg)
    print("    back %.0f to %.0f N, from the lid to deck 1, and up to %.1f deg,"
          % (min(on_strip), max(on_strip), strip_deg))
    print("    where the corner stands over the well, %.0f to %.0f N from the lid"
          % (min(over_well), max(over_well)))
    print("    down the skirt's L-corner to its foot, Z %.0f, with no deck under it,"
          % P.SKIRT_Z0)
    print("    and the rear guards %.1f mm behind it (g); and up to %.0f N"
          % (behind, max(WALL_MU) * lid180))
    print("    along the wall with it, at the wall's mu %.1f. The base FEA takes the"
          % max(WALL_MU))
    print("    stop's push at each tyre's axle, up to %.0f N on one tyre straight"
          % stop180)
    print("    back and %.0f N along its axle across, with the tyre's load up."
          % stop90)
    print("    where the wall's reaction lands is a contact question: it stays on")
    print("    the lid's edge while that edge, pressed back, gives way no more than")
    print("    %.2f times as far as the tyre squashes against the stop for the same"
          % (1.0 / ratio))
    print("    force. Past that deck 1's edge meets the wall too, and were all of")
    print("    it to land there, Z %.0f, the wall would take %.0f N and the stop"
          % (P.DECK_Z, low[0]))
    print("    %.0f N. The v3.9 FEA, with contact, decides it; the skirt and lid"
          % low[1])
    print("    check itself is v3.9's.")

    # ---------------------------------------------------------------- g
    friction, bearing = guard_holds()
    front_lead = P.REAR_GUARD_X[1] - (P.AXLE_X + TYRE_R)
    print("")
    print("  g. THE REAR GUARDS (ADR-0032, ADR-0035, shell-fixing.py section 12)")
    print("    straight back their backs stand %.2f mm inside the rear face at deck"
          % guard_back_inset(LEDGE_Z[1]))
    print("    1's underside, Z %.0f, and %.2f mm at their foot, Z %.0f, so a flat"
          % (LEDGE_Z[1], guard_back_inset(LEDGE_Z[0]), LEDGE_Z[0]))
    print("    wall there meets deck 1's edge, whose 6061 takes it, before them.")
    print("    One guard holds %.0f N by friction once its inserts have crept, and"
          % friction)
    print("    its inserts bear %.0f N in the PETG, untested. A wall behind meets"
          % bearing)
    print("    them three ways:")
    ledge = []
    for z_b in LEDGE_Z:
        s_wall = -P.BASE_XR - guard_back_inset(z_b)
        s_near = -P.AXLE_X
        p = slide_push_at(s_near, -P.PACKED_CG_X, s_wall, TYRE_MU, 0.0, 0.0, z_b)
        n_wall = p + TYRE_MU * w
        held_lid = wall_reactions_at(180.0, z_wall=z_b)[0]
        ledge.append((p, n_wall / 2.0, held_lid / 2.0, reverse_press(z_b) / 2.0))
    lo = [min(r[i] for r in ledge) for i in range(4)]
    hi = [max(r[i] for r in ledge) for i in range(4)]
    torque_push = 2.0 * P.PEAK_TORQUE / (TYRE_R / 1000.0)
    cap = D.CRUISE_CAP_MS
    print("    - a skirting board or a ledge %.0f to %.0f mm tall, standing out more"
          % LEDGE_Z)
    print("      than the guards are set in, meets their backs first, as section")
    print("      12's case A. Free-standing, the motors holding the tyres, the base")
    print("      slides out about it at %.1f to %.1f N at the head, %.0f to %.0f N on"
          % (lo[0], hi[0], lo[1], hi[1]))
    print("      each guard: %s the %.0f N it holds by friction. Reversing into it"
          % ("inside" if hi[1] <= friction else "PAST", friction))
    print("      with the motors still driving, the tyres' grip at mu %.1f presses"
          % TYRE_MU)
    print("      each guard with %.0f to %.0f N, or %.0f to %.0f N on one alone, %s"
          % (lo[3], hi[3], 2.0 * lo[3], 2.0 * hi[3],
             "inside" if 2.0 * hi[3] <= friction else "PAST"))
    print("      its friction, the board's push tipping the robot onto its casters;")
    print("      the motors' peak torque would push harder, %.0f N, than the tyres"
          % torque_push)
    print("      grip. Struck moving, the guards alone stop the robot, taken rigid:")
    print("      at the %.2f m/s cruise cap, its %.2f J, they stay inside their"
          % (cap, 0.5 * PACKED_KG * cap ** 2))
    print("      friction only over an even stop of %.1f mm or more, and inside"
          % strike_stop(cap, 2.0 * friction))
    print("      their inserts' bearing over %.2f mm or more; nothing measured gives"
          % strike_stop(cap, 2.0 * bearing))
    print("      the stop's length. Held by a stop at the tyres, the shove would")
    print("      put %.0f to %.0f N on each, past its friction and %s its inserts'"
          % (lo[2], hi[2], "inside" if hi[2] <= bearing else "past"))
    print("      bearing: the guards give way until the rear face meets the wall.")
    print("    - a stop %.0f mm tall or more in front of the tyres meets each guard's"
          % LEDGE_Z[0])
    print("      front block %.1f mm before its tyre, so the guard takes the stop's"
          % front_lead)
    print("      push first: %.0f N a guard straight back, shared, %.0f N on one,"
          % (stop180 / 2.0, stop180))
    print("      past its friction and %s its inserts' bearing."
          % ("inside" if stop180 <= bearing else "PAST"))
    give_lid = min(guard_give(d) for d in well_heads)
    give_foot = min(guard_give(d, P.SKIRT_Z0) for d in well_heads)
    ahead = min(guard_back_inset(z, d) for z in GUARD_ZS
                for d in rear_headings() if d >= strip_deg)
    print("    - a wall at a rear corner: each guard stands %.2f mm inside the"
          % GUARD_IN)
    print("      outline round the corner, and %.2f mm or more at every heading and"
          % guard_least[0])
    print("      slot setting (a). Up to %.1f deg, over the well, the skirt's"
          % strip_deg)
    print("      L-corner and the lid take a wall with no deck under them, and a")
    print("      guard meets it only once the lid's edge has given way %.1f mm and"
          % give_lid)
    print("      the skirt's foot %.1f mm, the base turning nose up about the stop,"
          % give_foot)
    print("      the axle in the middle of its slot and the tyre rigid; from there")
    print("      on deck 1's edge, flush, stands %.2f mm ahead of it. So the skirt,"
          % ahead)
    print("      the lid and deck 1 take a wall at a rear corner, and the v3.9 skirt")
    print("      FEA the L-corner over the well.")
    print("    -> ADR-0035 decided the guards: they stay printed and replaceable")
    print("       (decisions.REAR_GUARDS_REPLACEABLE). The insert test, not yet")
    print("       run, is to prove their inserts' bearing; the software phase")
    print("       reverses slowly near walls, the rear ToF watching")
    print("       (decisions.REVERSE_SLOWLY_NEAR_WALLS); a hard shove against a")
    print("       skirting board may break one, and the bumper phase checks that")
    print("       a broken guard cannot jam its tyre.")
    return {"stop": stop180, "under": under, "motor": max(motor),
            "lid_first": lid_first, "axle": axle, "guard_in": guard_least[0],
            "give": give_lid, "leg": (YIELD / leg_on, leg_deg)}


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
    print("2. A WALL AGAINST THE BASE - it bounds the push until a stop holds a wheel")
    print("-" * 72)
    print("  with its back to a wall the robot cannot tip about the wheels")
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
            ("a free drive wheel", "a free drive wheel"),
            ("a jammed caster", "a jammed caster"),
            ("a drive wheel its motor holds", "a drive wheel its motor holds"),
            ("a caster against a stop",
             "a caster against a %.0f mm stop" % STEP_MM),
            ("a drive wheel against a stop",
             "a drive wheel against a %.0f mm stop" % STEP_MM))
    print("    %-36s %26s" % ("", "the wall's friction"))
    print("    %-36s %s %10s" % ("the contact nearest the wall",
                                 " ".join("%8.1f" % m for m in WALL_MU),
                                 "heading"))
    for case, label in rows:
        if not any(case in r for r in by_mu):
            continue
        cells = " ".join(("%8s" % "held" if r[case][0] >= P.SHOVE_N
                          else "%6.1f N" % r[case][0]) if case in r
                         else "%8s" % "-" for r in by_mu)
        print("    %-36s %s %6.0f deg" % (label, cells, worst[case][1]))
    h_shove = stop_for_shove()
    h_tyre = stop_for_shove("a drive wheel against a stop", TYRE_R,
                            headings=[180.0])
    held_off = tyre_stop_band()
    print("")
    print("  the tyre's %.1f, across its rolling direction when free and every"
          % TYRE_MU)
    print("  way when its motor holds it, the jammed caster's %.1f and the"
          % JAMMED_MU)
    print("  wall's friction are ASSUMED; the heading is the frictionless")
    print("  wall's, 0 ahead; held is a push that reaches the shove. A %.0f mm"
          % STEP_MM)
    print("  stop - a cable protector - is climbed behind a caster, which swivels")
    print("  to roll over it: it holds the wheel back with %.2f times its load."
          % climb_resistance(STEP_MM))
    print("  A drive tyre crosses a stop only by rolling over it, along X: met")
    print("  sideways, its sidewall bears on the stop and cannot climb it. Straight")
    print("  back the stop holds it with %.2f times its load, and the hold grows"
          % climb_resistance(STEP_MM, TYRE_R))
    print("  as the push turns across, so beside a tyre at a side wall, within")
    print("  %.0f deg of straight across, the %.0f mm stop holds the push to the"
          % (held_off, STEP_MM))
    print("  shove. A stop at least %.0f mm tall behind a caster, or %.0f mm"
          % (h_shove, h_tyre))
    print("  behind a drive tyre at a wall straight behind, lets the push reach")
    print("  the shove, %.0f N; one as tall as the wheel's radius, %.0f and"
          % (P.SHOVE_N, WHEEL_R))
    print("  %.0f mm, cannot be climbed at all: a raised threshold, furniture,"
          % TYRE_R)
    print("  a foot jammed there. Then only the person bounds the push - the")
    print("  restrained shove below.")
    print("  behind the robot no wheel reaches past the outline: the drive tyres")
    print("  stand %.1f mm inside it in plan, so a wall behind meets the rear"
          % tyre_inside())
    print("  face, and the lid's edge at its top, first.")
    over, over_deg, over_ahead = wheel_overhang()
    leans = wall_lean()
    if not leans:
        print("  no caster's wheel reaches past the lid's outline at any heading.")
    else:
        print("  ! trailing toward a wall a front caster's wheel reaches past the")
        print("    lid's outline, %.0f mm straight ahead and up to %.0f mm at %.0f"
              % (over_ahead, over, over_deg))
        print("    deg, so the wall can meet the wheel, low down, before the lid.")
        print("    The wheel then sits in the corner of the floor and the wall and")
        print("    turns on its axle, so the base tips back about it until")
        print("    something higher meets the wall:")
        first = max(leans, key=lambda r: min(r[2], r[3]))
        lead = min(leans, key=lambda r: r[3] - r[2])
        held = lead[3] > lead[2]
        print("      a push of %.0f to %.0f N at the head starts it, and less"
              % (min(r[4] for r in leans), max(r[4] for r in leans)))
        print("      keeps it going, since the weight's arm shortens as it leans;")
        print("      it leans up to %.1f deg, at %.0f deg, where the far side"
              % (min(first[2], first[3]), first[0]))
        print("      lifts about %.0f mm and drops back when the push ends;"
              % first[5])
        print("      with the head tilted up to %.0f deg either way, the %s meets"
              % (HEAD_TILT, "lid" if held else "HEAD"))
        print("      the wall first at %s heading, %.2f deg %s the head"
              % ("every" if held else "some", abs(lead[3] - lead[2]),
                 "ahead of" if held else "BEHIND"))
        print("      at the least, at %.0f deg: decisions.WALL_MEETS_LID_FIRST %s."
              % (lead[0], "holds" if held == D.WALL_MEETS_LID_FIRST else
                 "is BROKEN"))
        print("    These pushes then take the lid's edge.")

    print("")
    print("3. THE RESTRAINED SHOVE - to be held without yield (ADR-0018)")
    print("-" * 72)
    print("  a wall with a stop that tall behind the wheel nearest it, or a base")
    print("  pinned down, defeats the tip. Then the push is bounded by the pusher")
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
    for end, label in ((1, "forward"), (-1, "backward")):
        pull = held[(0, 1)[end < 0]]
        if pull is None:
            print("  pushed %s, a base held down at its wheels is not held at"
                  % label)
            print("  all: the drive axle is its rear edge and nothing stands")
            print("  behind it, so it tips about the held wheels at %.1f N, the"
                  % free_tip(end))
            print("  free-standing push. Only a base pinned at its casters, or a")
            print("  stop at a wall behind it, takes the shove that way.")
        else:
            print("  pushed %s, held down at its wheels, the base needs %.0f N"
                  % (label, pull))
            print("  pulling them down, %.1f times a %.0f kg person's weight: a"
                  % (pull / person, PERSON_KG[1]))
            print("  pinned base, not a foot on it.")
    lid, stop = wall_reactions(end=-1)
    lid_f, stop_f = wall_reactions(end=1)
    print("  against a wall the reaction lands on the lid's edge. Straight back,")
    print("  the drive tyres held by a stop too tall for them to climb, it is")
    print("  %.0f N there and %.0f N on the stop, shared by the tyres and taken"
          % (lid, stop))
    print("  up into the dropouts. Straight ahead, the casters held by a stop")
    print("  and trailing inward, as they do once the base has pressed in, it")
    print("  is %.0f N on the lid's edge and %.0f N on the stop, shared by the"
          % (lid_f, stop_f))
    print("  casters. The lid is clamped to the skirt's top edges (ADR-0020);")
    print("  section 4 takes a wall behind at every heading, and the v3.9 FEAs")
    print("  take these into the base and the skirt.")

    print("")
    print("  WHAT BREAKS FIRST")
    print("  " + "-" * 68)
    a_col, i_col, z_col = col_section()
    dl = deck_load()
    f_deck = dl.deck_yield_push(P.DECK_T)
    members = column_members() + [
        ("deck 1, at the pad's edge", f_deck, f_deck * lever,
         "%.0f x %.0f mm, its whole width, nominal"
         % (dl.edge_width(1), P.DECK_T))]
    members.sort(key=lambda m: m[1])
    print("    %-28s %10s %10s  %s" % ("", "push at", "moment", "section"))
    print("    %-28s %10s %10s" % ("", "yield, N", "N.m"))
    for name, f, m, note in members:
        print("    %-28s %10.0f %10.1f  %s" % (name, f, m, note))
    print("")
    print("    the column's rows are at their worst heading, the diagonal or")
    print("    near it. Deck 1's is pushed forward on a base held down at its")
    print("    wheels, each caster reacting one trail out from its pivot, at the")
    print("    T-spine's pad's front edge, and it is statics across one section:")
    print("    the stress gathers toward the pad's corners above that nominal.")
    print("    The T-spine under a held side shove is spine-loads.py's, and the")
    print("    v3.9 FEA holds every plate to the shove.")
    print("")
    weak = members[0]
    print("    -> first to yield: %s, at %.0f N of push - %.2fx the shove."
          % (weak[0], weak[1], weak[1] / f_typ))

    rear = rear_wall()

    print("")
    print("5. A VERTICAL LOAD ON THE HEAD - which tipping never bounded")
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
    slid = [v[0] for v in worst.values() if v[0] < P.SHOVE_N]
    print("  2. A wall breaks it only with a stop behind the wheel nearest it:")
    print("     at least %.0f mm tall behind a caster, or %.0f behind a drive"
          % (h_shove, h_tyre))
    print("     tyre at a wall straight behind; beside a drive tyre at a side")
    print("     wall a cable protector is enough. Otherwise the robot slides out")
    print("     from it at %.0f to %.0f N, a cable protector behind a caster"
          % (min(slid), max(slid)))
    print("     included.")
    print("  3. Then, as with a pinned base, the push is the person's:")
    print("     about %.0f N for a %.0f kg adult, which the structure is to"
          % (f_typ, PERSON_KG[1]))
    print("     hold without yield (ADR-0018). First to yield under it: %s."
          % weak[0])
    print("  4. Behind the robot the base's outline meets a wall first. Held")
    print("     there by a stop at its tyres, the shove puts up to %.0f N on the"
          % rear["stop"])
    print("     stop, and each tyre's share runs through the motor's axle and its")
    print("     dropout to the cross-bar.")
    if rear["under"]:
        n = len(rear["under"])
        print("     By hand, one tyre taking it all, %s:"
              % ("one link falls under its target" if n == 1 else
                 "%s links fall under their targets"
                 % (("two", "three", "four")[n - 2] if n <= 4 else str(n))))
        for name, label, margin in rear["under"]:
            print("       %s, %.2fx, %s;"
                  % (_what(name), margin, label.replace("the shove, ", "")))
    else:
        print("     By hand every link holds it at %.1fx, the tie bracket's upright"
              % D.BASE_PLATE_MIN_SHOVE)
        print("     leg at %.2fx at %.0f deg." % rear["leg"])
    print("     the motor carries up to %.0f%% of its drawing's maximum load. A"
          % (100.0 * rear["motor"]))
    print("     band built to its room would hold the base off a side wall far")
    print("     enough for the head to meet the wall first. Each rear guard")
    print("     stands %.2f mm or more inside the outline at every heading and"
          % rear["guard_in"])
    print("     slot setting, so the skirt, the lid and deck 1 take a wall at a")
    print("     rear corner (ADR-0035).")
    print("  5. Whether it yields there is a push test's question: every")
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
                 "shove on the skirt's weakest side run, and section 4 gives "
                 "the v3.9 skirt FEA the wall's reactions to take.",
                 "a check of the casters under a stop's reaction. "
                 "caster-dropout-fixing.py takes each front caster's share "
                 "on its stem bolt; the wheels, forks and swivels only the "
                 "seller can rate.",
                 "an FEA of the dropouts, the tie brackets and the cross-bar "
                 "under a stop's push. Section 4's load path is hand models "
                 "with no stress raiser, hole, contact, bolt slip or prying; "
                 "how the twist shares between the tabs and the bracket, and "
                 "the stop's push between the tyres, is the v3.9 base FEA's.",
                 "a rating of the motor. Only the vendor can say what the "
                 "hub's bearings and its axle take; its drawing's maximum "
                 "load names no direction and no duty.",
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
