"""How the base resists tipping, the acceleration cap that follows, and the
forward rigid-wall stop.

v3 stands on two drive tyres at the rear and two swivel casters in front
(ADR-0030), so the drive axle is the support's rear edge: a forward
acceleration tips the robot backward over the axle itself, with the tyres
still loaded and gripping. A wall met driving forward leans it the other
way, onto the casters' contacts; build-layout-v3.py prints that check from
params.wall_stop_accel() and wall_stop_need(), and this audits it and bounds,
by energy and by angular momentum, whether any wall can tip the robot over.

Standalone point-contact geometry: no CAD import, build or modification; the
spread of the built CG reads each part's mass and centroid from the model's
print geometry. All inputs are computed or provisional, never measured.
Coordinates in mm, masses in kg. Heading is the wheel rolling direction,
measured from +X towards +Y. Contact = pivot - trail * heading unit vector.
"""

import importlib.util
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import params as P
import part_mass
import vendor_specs as V


# The modelled robot, from params.py; the casters, the drive tyres and the
# support they make are params.py's too. The CG is the model's, in its frame:
# X from the mast's axis, where the drive axle no longer stands.
MASS = P.ROBOT_KG
HEIGHT = P.CG_MM
HALF_TRACK = P.TRACK / 2.0
TRAIL = P.CASTER_TRAIL
CG = (P.CG_X_MM, 0.0)

# ADR-0003's comparison target, which the v3 plan keeps for the backward tip
# over the drive axle.
TIP_TARGET_DEG = 27.0

# This study's grip and cap arithmetic is for a layout whose drive axle is the
# support's rear edge. A caster behind the axle would make it v2's case again.
assert math.isclose(P.REAR_SUPPORT_X, P.AXLE_X), \
    "the drive axle is no longer the support's rear edge"


def golden_min(fn, lo, hi):
    ratio = (math.sqrt(5) - 1) / 2
    c, d = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    for _ in range(80):
        if fn(c) < fn(d):
            hi, d = d, c
            c = hi - ratio * (hi - lo)
        else:
            lo, c = c, d
            d = lo + ratio * (hi - lo)
    x = (lo + hi) / 2
    return fn(x), x


def bound(theta, cg=CG):
    """The CG's margin to the support along the outward normal at theta.

    For a unit outward normal n, each independently swivelling caster can
    minimize its projection to p.n - trail. The drive contacts do not move.
    Thus min over headings and normals commutes. This is an all-heading
    envelope, not an assumption that casters always swivel synchronously."""
    nx, ny = math.cos(theta), math.sin(theta)
    return max(max(x * nx + y * ny for x, y in P.DRIVE_CONTACTS),
               max(x * nx + y * ny for x, y in P.CASTERS) - TRAIL) - (
                   cg[0] * nx + cg[1] * ny)


def worst_heading(cg=CG):
    """The all-heading worst margin and the normal's heading, degrees."""
    samples = 7200
    step = math.tau / samples
    values = [bound(i * step, cg) for i in range(samples)]
    candidates = [golden_min(lambda t: bound(t, cg), (i - 1) * step,
                             (i + 1) * step)
                  for i, value in enumerate(values)
                  if value <= values[(i - 1) % samples]
                  and value <= values[(i + 1) % samples]]
    result, theta = min(candidates)
    # All casters aligned with the limiting normal realize the bound.
    assert math.isclose(result, P.support_margin(P.support(theta), cg),
                        abs_tol=1e-7)
    return result, math.degrees(theta) % 360


def backward_margin(cg=CG):
    """How far the CG leads the drive axle: the backward tip's margin. No
    caster stands behind the axle, so no heading changes it."""
    return cg[0] - P.REAR_SUPPORT_X


# A worst-margin number compares layouts, but it hides which heading produced
# it, and the headings do not have equal demands. A forward acceleration tips
# the robot BACKWARD, over the drive axle, whatever the all-heading worst is.
#
# An earlier version of this file used params.ROLL_MU = 0.18 as a traction
# coefficient. 0.18 is a ROLLING RESISTANCE coefficient - the force to keep a
# wheel turning - and drive-check.py uses it that way. Traction is a
# different property; drive-check.py assumes 0.8 for it, itself untested.
#
# Nor can a slope and a peak acceleration be added independently: on a gradient
# the same traction budget has to carry gravity along the slope first.
TRACTION_MU = 0.8       # drive-check.py's assumption. NOT measured.
RAMP_SLOPE = 1 / 12.0   # steepest US accessibility ramp, which has its own
                        # existing-site exceptions and is not a measurement of
                        # any floor this robot will run on.
DESIGN_ACCEL = 0.5      # params.py ACCEL_MS2, what the robot is meant to do
GRAVITY = 9.81


def rear_demand(accel, slope=RAMP_SLOPE):
    """Backward-tip demand in degrees: how far the resultant of gravity and
    the inertial force leans from the surface normal the robot stands on.

    Adding atan(slope) to atan(accel/g) is NOT this, and an earlier version
    did exactly that. In the ramp frame the down-slope component is
    accel + g*sin(theta) and the normal component is g*cos(theta); the angle
    between them is what tips the robot."""
    theta = math.atan(slope)
    return math.degrees(math.atan2(accel + GRAVITY * math.sin(theta),
                                   GRAVITY * math.cos(theta)))


def accel_for_demand(demand_deg, slope=RAMP_SLOPE):
    """Inverse of rear_demand: the acceleration that produces a given lean."""
    theta = math.atan(slope)
    return (GRAVITY * math.cos(theta) * math.tan(math.radians(demand_deg))
            - GRAVITY * math.sin(theta))


def grip_lean(mu, reach, span):
    """The most lean the drive tyres can put on the robot before they slip,
    deg, or None if they hold all the way to the tip.

    With the drive axle as the rear edge, pushing harder moves weight ONTO
    the drive tyres, off the casters the robot leans away from. Moments about
    the drive contact give
        N_caster * span = m g cos(theta) reach - m (a + g sin(theta)) h
    and the tyres hold while m (a + g sin(theta)) <= mu (m g cos(theta) -
    N_caster), so
        (a + g sin(theta)) / (g cos(theta)) <= mu (span - reach) / (span - mu h).
    That is a lean, the same on every slope. A tip needs reach / h, and the
    tyres reach it once mu >= reach / h: then nothing but the command stops
    the tip. reach runs from the drive axle to the CG, span from it to the
    casters' contacts."""
    if mu >= reach / HEIGHT or mu * HEIGHT >= span:
        return None
    return math.degrees(math.atan(mu * (span - reach) / (span - mu * HEIGHT)))


def peak_current():
    """Each drive channel's peak current, A: the lower of the overload
    setting and the clamp, as decisions.py has it. ADR-0033 makes it the most
    a channel is set to; the setting itself follows the weighed CG."""
    return min(D.DRV_CAP_A * D.DRV_OVLD_PC_SET / 100.0, D.DRV_PEAK_A_SET)


# TORQUE PER AMP OF DRIVER CURRENT IS UNMEASURED (vendor_specs.py). Three
# cases, nominal. Each use takes the drawing's +/-10 % the way that is
# conservative for it: up for the nose rule, which ADR-0031 writes as
# Kt x 1.1, and down for climbing.
KT_DRAWING = P.PEAK_TORQUE / V.MOTOR_PEAK_A
assert math.isclose(KT_DRAWING, P.CONT_TORQUE / V.MOTOR_RATED_A)
KT_WORKING = V.MOTOR_KT_NM_PER_A
# The working figure as per peak amp, with the driver's amps RMS. Read as a
# line-to-line RMS back-EMF, the drawing's 0.133 V/RPM would reach 2.20 N.m
# per RMS amp, but then 24 V would stop the motor near 24 / (0.133 x sqrt 2)
# = 128 RPM, and the filed 24 V sweep runs free at 206.7.
KT_UPPER = KT_WORKING * math.sqrt(2.0)
KT_CASES = (
    (KT_DRAWING, "the drawing's 6 A for 6 N.m and 18 A for 18 N.m"),
    (KT_WORKING, "the working figure, the back-EMF constant in SI units"),
    (KT_UPPER, "the working figure as per peak amp, the driver's amps RMS"))
RULE_TOL = 1.0 + V.MOTOR_KE_TOL
CLIMB_TOL = 1.0 - V.MOTOR_KE_TOL
LEVEL = (0.0, 0.0)


def motor_torque(amps, kt=KT_WORKING, tol=RULE_TOL):
    """One motor's torque at `amps` of driver current, N.m: `kt` N.m an
    amp, taken `tol` times."""
    return amps * kt * tol


def nose_arm(lead, pose, height=HEIGHT):
    """The weight's arm about the drive axle, mm, the body at `pose`, its
    (pitch, roll) in radians: rolled about its own X, then pitched nose-up.
    A point `lead` ahead of the axle and `height` up has the arm lead x cos
    pitch x cos roll less its height over the axle x sin pitch, whatever its
    Y."""
    pitch, roll = pose
    return (lead * math.cos(pitch) * math.cos(roll)
            - (height - P.AXLE_Z) * math.sin(pitch))


def nose_lead(pose=LEVEL, mass=MASS, height=HEIGHT, i_peak=None,
              kt=KT_WORKING):
    """The CG's least lead over the drive axle by ADR-0031's nose rule, mm:
    m g d >= 2 x I_peak x Kt x 1.1, d the weight's arm about the axle with
    the wheels wedged and the body at `pose`."""
    torque = 2.0 * motor_torque(peak_current() if i_peak is None else i_peak,
                                kt)
    pitch, roll = pose
    return ((torque * 1000.0 / (mass * GRAVITY)
             + (height - P.AXLE_Z) * math.sin(pitch))
            / (math.cos(pitch) * math.cos(roll)))


def peak_for_lead(lead, pose, mass=MASS, height=HEIGHT, kt=KT_WORKING):
    """The peak current at which a CG `lead` mm ahead of the drive axle just
    holds the nose rule at `pose`, A."""
    return (mass * GRAVITY * nose_arm(lead, pose, height) / 1000.0
            / (2.0 * motor_torque(1.0, kt)))


# The cable protector params.STEP_MM names, ASSUMED. Only its length is
# used here.
PROTECTOR_LEN = 2 * P.STEP_BEVEL + P.STEP_TOP
# A caster's wheel trails behind its pivot driving forward, and ahead of it
# once it has rolled backward.
TRAILS = ((TRAIL, "trailing back"), (-TRAIL, "trailing forward"))
assert all(math.isclose(x, P.CASTER_F) for x, _y in P.CASTERS)


def pose_pitch(caster_up=0.0, tyre_up=0.0, trail=TRAIL):
    """The body's nose-up pitch, radians, turning about the drive axle with
    the casters' wheels standing `caster_up` mm and the tyres `tyre_up` mm
    off the floor, each caster's wheel `trail` behind its pivot."""
    ux = P.CASTER_F - trail - P.AXLE_X
    uz = P.CASTER_D / 2.0 - P.AXLE_Z
    return (math.asin((uz + caster_up - tyre_up) / math.hypot(ux, uz))
            - math.atan2(uz, ux))


def wheel_centres(trail=TRAIL):
    """The wheels' centres in the body, mm: the right tyre, the left tyre,
    the left caster and the right caster, each caster's wheel `trail`
    behind its pivot."""
    x = P.CASTER_F - trail
    return ((P.AXLE_X, -HALF_TRACK, P.AXLE_Z),
            (P.AXLE_X, HALF_TRACK, P.AXLE_Z),
            (x, P.CASTER_YF, P.CASTER_D / 2.0),
            (x, -P.CASTER_YF, P.CASTER_D / 2.0))


assert sorted(P.CASTERS) == [(P.CASTER_F, -P.CASTER_YF),
                             (P.CASTER_F, P.CASTER_YF)]


def _turned(v, k, angle):
    """v turned by `angle` about the unit axis k (Rodrigues)."""
    c, s = math.cos(angle), math.sin(angle)
    kv = sum(a * b for a, b in zip(k, v))
    kxv = (k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2],
           k[0] * v[1] - k[1] * v[0])
    return tuple(v[i] * c + kxv[i] * s + k[i] * kv * (1.0 - c)
                 for i in range(3))


def oblique_rest(trail=TRAIL, up=P.STEP_MM):
    """The robot across the protector obliquely, the right tyre and the left
    caster on its top: lifted `up` and turned about the line through those
    two wheels' centres until the left tyre's is back at its radius over the
    floor. Each wheel's contact is under its centre. Returns (pose, {name:
    world point}), the pose as nose_arm takes it."""
    rt, lt, lc, rc = wheel_centres(trail)
    d = [b - a for a, b in zip(rt, lc)]
    k = [v / math.sqrt(sum(w * w for w in d)) for v in d]
    rel = [a - b for a, b in zip(lt, rt)]
    # the left tyre's centre, turned, sits c0 + a cos + b sin over the right's
    c0 = k[2] * sum(a * b for a, b in zip(k, rel))
    a, b = rel[2] - c0, k[0] * rel[1] - k[1] * rel[0]
    lift = math.acos((-up - c0) / math.hypot(a, b))
    angle = min((math.atan2(b, a) + s * lift for s in (1, -1)),
                key=lambda t: abs((t + math.pi) % math.tau - math.pi))

    def world(p):
        t = _turned([u - v for u, v in zip(p, rt)], k, angle)
        return (rt[0] + t[0], rt[1] + t[1], rt[2] + t[2] + up)

    # the third row of the turn: z = x sin pitch + (y sin roll + z cos roll)
    # cos pitch, whatever the heading
    row = [_turned(e, k, angle)[2] for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    pose = (math.asin(row[0]), math.atan2(row[1], row[2]))
    pts = dict(zip(("right tyre", "left tyre", "left caster",
                    "right caster"), map(world, (rt, lt, lc, rc))))
    pts["CG"] = world((CG[0], CG[1], HEIGHT))
    return pose, pts


def lean_inside(pts, a, b, up=P.STEP_MM):
    """The CG's horizontal distance inside the line through wheels a and b's
    contacts, mm, and the lean that would carry it over, deg."""
    (ax, ay, _az), (bx, by, _bz) = pts[a], pts[b]
    cx, cy, cz = pts["CG"]
    inside = abs((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) / math.hypot(
        bx - ax, by - ay)
    return inside, math.degrees(math.atan2(inside, cz - up))


def crossing_angles(dx, dy, run):
    """Two contacts dx along and dy across the robot apart: the angle off
    square at which they line up across the protector, and the angles
    between which both stand within `run` of each other across it, deg."""
    mid = math.degrees(math.atan2(dx, dy))
    half = math.degrees(math.asin(run / math.hypot(dx, dy)))
    return mid, mid - half, mid + half


def nose_poses():
    """ADR-0031's named poses for the nose rule, as (what, [(variant, pose)]).
    Crossing square, the protector is shorter than the drive axle's reach to
    the casters' contacts, so one pair stands on its top and the other on
    the floor; a tyre wedged at its bevel's foot is the level case. Crossing
    obliquely, a tyre and the opposite caster stand on it together."""
    step = P.STEP_MM
    return (
        ("on the level, the tyres wedged at the protector's foot",
         [("", LEVEL)]),
        ("the casters on the %.0f mm protector's top, the tyres on the floor"
         % step, [(how, (pose_pitch(caster_up=step, trail=t), 0.0))
                  for t, how in TRAILS]),
        ("the tyres on the protector's top, the casters on the floor",
         [(how, (pose_pitch(tyre_up=step, trail=t), 0.0))
          for t, how in TRAILS]),
        ("a tyre and the opposite caster on its top, crossing it obliquely",
         [(how, oblique_rest(t)[0]) for t, how in TRAILS]),
        ("facing up the 1:%.0f ramp" % (1 / RAMP_SLOPE),
         [("", (math.atan(RAMP_SLOPE), 0.0))]),
    )


def worse(variants, mass=MASS, height=HEIGHT, i_peak=None, kt=KT_WORKING):
    """The variant's pose that asks the most lead."""
    return max((p for _how, p in variants),
               key=lambda p: nose_lead(p, mass, height, i_peak, kt))


def cap_lead(height=HEIGHT):
    """The CG's least lead over the drive axle at which params.ACCEL_CAP_MS2
    holds the demand 1.5x inside the backward tip's angle on the ramp, mm."""
    return math.tan(math.radians(1.5 * rear_demand(P.ACCEL_CAP_MS2))) * height


def named_leads(mass=MASS, height=HEIGHT, i_peak=None, kt=KT_WORKING):
    """Every lead the CG must keep over the drive axle, mm, as (what, pose,
    lead): the nose rule in each named pose at its worse caster trail, then
    the acceleration cap's rule, whose pose is None."""
    out = []
    for what, variants in nose_poses():
        pose = worse(variants, mass, height, i_peak, kt)
        out.append((what, pose, nose_lead(pose, mass, height, i_peak, kt)))
    out.append(("the %.2f m/s2 acceleration cap" % P.ACCEL_CAP_MS2, None,
                cap_lead(height)))
    return out


def pitched_tip(pitch, lead=None, height=HEIGHT):
    """The backward tip's angle, deg, with the body pitched `pitch` rad
    nose-up about the drive axle: the CG's lead and height over the tyres'
    contacts, which stay under the axle, so the pitch costs the tip less
    than its own angle."""
    lead = backward_margin() if lead is None else lead
    x = nose_arm(lead, (pitch, 0.0), height)
    z = (P.AXLE_Z + lead * math.sin(pitch)
         + (height - P.AXLE_Z) * math.cos(pitch))
    return math.degrees(math.atan2(x, z))


# The forward rigid-wall stop, params.wall_stop_accel() and wall_stop_need():
# square into a rigid wall, stopped evenly over the ASSUMED
# params.WALL_STOP_MM, the robot rigid and the wall's force at the floor.
# Driving forward the casters trail back, so the front support is their
# contacts, params.FRONT_SUPPORT_X.
FRONT = P.FRONT_SUPPORT_X - CG[0]
SPEEDS = ((P.TARGET_MS, "the brief's, which the motors are sized at"),
          (D.CRUISE_CAP_MS, "the cruise cap (decisions.CRUISE_CAP_MS), a "
           "commanded cap, not a safe speed"))
# Where a square wall can meet the front, from the floor up: the band's room
# and the placeholder bumper under deck 1, the skirt's front face and the
# lid's edge.
assert P.BAND_Z0 == P.BUMP_Z0
WALL_AT = (("the floor, the check", 0.0),
           ("the band's room's foot, and the placeholder's", P.BAND_Z0),
           ("the placeholder's top", P.BUMP_Z1),
           ("the skirt's front face, its foot", P.SKIRT_Z0),
           ("the band's room's top", P.BAND_Z1),
           ("the skirt's front face, its top", P.SKIRT_Z1),
           ("the lid's edge", P.LID_Z1))


def least_stop(speed, height=HEIGHT, front=FRONT):
    """The shortest even stop, mm, that keeps the rear tyres down."""
    return speed ** 2 * height / (2.0 * GRAVITY * front) * 1000.0


def stop_tyre_load(accel, height=HEIGHT):
    """The drive tyres' load, N, while `accel` m/s2 stops the robot with the
    stop's force at the floor: moments about the casters' contacts."""
    span = P.FRONT_SUPPORT_X - P.AXLE_X
    return (MASS * GRAVITY * FRONT - MASS * accel * height) / span


def envelope(at):
    """The all-heading worst margin of the plan point `at`, mm, and its
    outward normal, deg: worst_heading() at a coarser sampling."""
    samples = 1440
    step = math.tau / samples
    i = min(range(samples), key=lambda k: bound(k * step, at))
    value, theta = golden_min(lambda t: bound(t, at), (i - 1) * step,
                              (i + 1) * step)
    return value, math.degrees(theta) % 360


def oblique_point(speed, mu, psi, height=HEIGHT):
    """Where the resultant of the weight and the stop's inertia meets the
    floor, (X, Y), for a wall met `psi` rad off square: the speed along its
    normal stopped evenly over params.WALL_STOP_MM, and its friction `mu`
    along it until the slide stops, the robot not turning (ASSUMED)."""
    a_n = P.wall_stop_accel(speed * math.cos(psi))
    f = min(mu, math.tan(psi))
    k = height * a_n / GRAVITY
    return (CG[0] + k * (math.cos(psi) + f * math.sin(psi)),
            CG[1] + k * (math.sin(psi) - f * math.cos(psi)))


def oblique_least(speed, mu):
    """The least margin over wall angles, as ((casters trailing back, angle
    deg), (all-heading worst, angle deg), (the slanting side edge's least,
    angle deg)). A side edge binds where the all-heading worst's normal is
    not straight ahead."""
    rows = []
    for deg in range(90):
        at = oblique_point(speed, mu, math.radians(deg))
        trailing = P.support_margin(P.support(0.0), at)
        worst, normal = envelope(at)
        rows.append((deg, trailing, worst, normal))
    back = min(rows, key=lambda r: r[1])
    every = min(rows, key=lambda r: r[2])
    sided = {r[0] for r in rows if 10.0 < r[3] < 170.0}
    side = min((r for r in rows if r[0] in sided), key=lambda r: r[2])
    # Refine only towards a neighbour where a side edge still binds, so the
    # front edge's margin past the crossover is never read as the side's.
    lo = side[0] - 1 if side[0] - 1 in sided else side[0]
    hi = side[0] + 1 if side[0] + 1 in sided else side[0]
    value, psi = golden_min(
        lambda p: envelope(oblique_point(speed, mu, p))[0],
        math.radians(lo), math.radians(hi))
    return ((back[1], back[0]), (every[2], every[0]),
            (value, math.degrees(psi)))


def head_lag(speed, head_z=P.HEAD_Z, stop_mm=P.WALL_STOP_MM):
    """What the head swinging on its column can add to the front support a
    stop asks, mm, and the stop's duration and the column's first period,
    s. An even stop that starts at once and lasts past half that period
    swings the head to twice its share, undamped: a bound. The head's
    effective mass and the column's are column-stiffness.py's, the head
    taken at its own height (ASSUMED), and the robot grows with the
    column."""
    cs = _study("column-stiffness")
    accel = P.wall_stop_accel(speed, stop_mm)
    mass = MASS + cs.tube_kg(head_z) - cs.tube_kg(P.HEAD_Z)
    extra = cs.effective_kg(head_z) * head_z * accel / (mass * GRAVITY)
    return extra, speed / accel, 1.0 / cs.frequency(head_z)


def over_energy(reach, height=HEIGHT, mass=MASS):
    """The work, J, that lifts the CG over a support edge `reach` mm from it
    in plan, and the CG's rise, mm."""
    rise = math.hypot(reach, height) - height
    return mass * GRAVITY * rise / 1000.0, rise


def pitch_inertia(pivot_x=P.FRONT_SUPPORT_X):
    """The robot's pitch inertia about a line across it on the floor at X
    `pivot_x`, kg.m2: the model's parts as points at their centroids, from
    its print geometry. Each part's own inertia is left out, which only
    lowers it."""
    with open(paths.PRINT_GEOMETRY) as f:
        parts = json.load(f)["parts"]
    return sum(q["kg"] * ((q["x"] - pivot_x) ** 2 + q["z"] ** 2)
               for q in parts.values()) / 1e6


def turn_energy(speed, spin_kgm=0.0, inertia=None):
    """The most energy, J, the robot can turn over the casters' contacts
    with after meeting a wall at `speed` m/s, taken rigid: its angular
    momentum about them, its momentum on the CG's height plus `spin_kgm`
    times the speed for its spinning wheels, over twice its pitch inertia
    about them. A wall's force at or above the floor only takes some away."""
    inertia = pitch_inertia() if inertia is None else inertia
    momentum = speed * (MASS * HEIGHT / 1000.0 + spin_kgm)
    return momentum ** 2 / (2.0 * inertia)


def tyre_lift(energy, front=FRONT, height=HEIGHT):
    """The CG's rise, mm, and the rear tyres' lift, mm, when the robot turns
    over the casters' contacts until `energy` J is all in the CG's height."""
    rise = energy / (MASS * GRAVITY) * 1000.0
    reach = math.hypot(front, height)
    pitch = math.atan2(front, height) - math.acos((height + rise) / reach)
    back = P.FRONT_SUPPORT_X - P.AXLE_X
    return rise, (back * math.sin(pitch) + P.AXLE_Z * math.cos(pitch)
                  - P.TYRE_D / 2.0)


# What the model weighs but nobody has weighed, for the spread of the built
# CG: (what, the model's part names or name prefixes, low, high, unit,
# ASSUMPTION). "kg" ranges are over the parts' modelled total, shared in
# proportion; "of" ranges are fractions of it. The ranges are this study's.
SPREAD = (
    ("casters x2", ("CasterSwivel_", "CasterWheel_"), -0.60, 0.20, "kg",
     "0.65 kg a caster is the plate caster's placeholder; no drawing gives "
     "the stem version's, and the mass audit finds its swivel heavier than "
     "solid steel, so the low side is the likelier, down to 0.35 kg a "
     "caster, the light end of a stem caster's 0.35-0.45 kg"),
    ("power block", ("PowerBlock",), -0.25, 0.25, "kg",
     "a reserved box: no BMS, contactor, fuse, precharge or converter is "
     "selected"),
    ("control shelf's contents", ("ControlShelf",), -0.15, 0.15, "kg",
     "hub, ESP32, IMU, USB-CAN and cabling, each assumed"),
    ("front bumper", ("Bumper",), -0.15, 0.20, "kg",
     "a placeholder box for ADR-0013's sprung band, slides, springs and "
     "switches"),
    ("driver", ("Driver_ZLAC8015D",), -0.10, 0.10, "kg",
     "no filed document gives its mass"),
    ("printed PETG", None, -0.10, 0.10, "of",
     "part_mass.py's rule against the real walls, infill and filament"),
    ("deck 1 sheet", ("Deck1",), -0.04, 0.04, "of",
     "a 6 mm plate's thickness tolerance, about 0.25 mm"),
    ("tilt drive", ("TiltServo",), -0.15, 0.15, "kg",
     "a placeholder: no motor, gearbox, clutch, bearing or sensor is "
     "selected"),
    ("head speaker", ("HeadSpeaker",), -0.15, 0.15, "kg", "a placeholder"),
    ("head camera and mics", ("HeadCamera",), None, 0.0, "kg",
     "denser than lead; down to the mass audit's assumed figure"),
    ("7 in display", ("Display_7in",), -0.05, 0.05, "kg",
     "owned, not weighed"),
    ("unmodelled cables", (), 0.0, 0.50, "kg",
     "the pack's and the driver's power leads and the mast's bundle to the "
     "head, beyond the shelf's 0.25 kg of cabling; none is drawn, so all of "
     "it is put at X 0, Z 300"),
)
CABLES_AT = (0.0, 300.0)


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def spread(pose):
    """Each SPREAD line as (what, kg, x, z, (low, high) kg, (low, high) of
    the nose rule's margin at `pose`, kg.mm, assumption, (low, high) as
    fractions or None), the model's parts
    read from its print geometry. A mass m at (x, z) adds m times its own arm
    about the axle to the margin, whatever else changes."""
    with open(paths.PRINT_GEOMETRY) as f:
        parts = json.load(f)["parts"]
    petg = set(part_mass.SHELL) | set(part_mass.SOLID)
    cam_kg = _study("mass-audit").HEADCAM_KG
    out = []
    for what, names, lo, hi, unit, why in SPREAD:
        if names is None:
            chosen = [n for n in parts if n in petg]
        else:
            chosen = [n for n in parts if any(n.startswith(k) for k in names)]
        kg = sum(parts[n]["kg"] for n in chosen)
        if chosen:
            x = sum(parts[n]["kg"] * parts[n]["x"] for n in chosen) / kg
            z = sum(parts[n]["kg"] * parts[n]["z"] for n in chosen) / kg
            # the parts' own arms, so a scaled group keeps its spread
            moment = sum(parts[n]["kg"] * nose_arm(parts[n]["x"] - P.AXLE_X,
                                                   pose, parts[n]["z"])
                         for n in chosen)
        else:
            x, z = CABLES_AT
            moment = 0.0
        if lo is None:
            lo = cam_kg - kg
        share = (lo, hi) if unit == "of" else None
        if share:
            lo, hi = lo * kg, hi * kg
        arm = (moment / kg if kg else
               nose_arm(x - P.AXLE_X, pose, z))
        out.append((what, kg, x, z, (lo, hi), (lo * arm, hi * arm), why,
                    share))
    return out


def row(label, d, height):
    return (f"{label}: margin {d:.3f} mm (computed), "
            f"tip {math.degrees(math.atan2(d, height)):.3f} deg (computed), "
            f"h27 {d / math.tan(math.radians(27)):.3f} mm (computed), "
            f"h32 {d / math.tan(math.radians(32)):.3f} mm (computed)")


def main():
    # Closed-form checks of the hull arithmetic on a symmetric pair, with and
    # without trail.
    a, b = 220.0, HALF_TRACK
    drives = [(0.0, -b), (0.0, b)]
    assert math.isclose(P.support_margin(drives + [(a, 0.0), (-a, 0.0)], (0.0, 0.0)),
                        a * b / math.hypot(a, b), abs_tol=1e-10)
    expected = (a - TRAIL) * b / math.hypot(a - TRAIL, b)
    for trail in (TRAIL, -TRAIL):       # last rolled forward, then backward
        pair = [(a - trail, 0.0), (-a - trail, 0.0)]
        assert math.isclose(P.support_margin(drives + pair, (0.0, 0.0)), expected,
                            abs_tol=1e-10)
    back = backward_margin()
    # The envelope straight back is the drive axle, whatever the casters do.
    assert math.isclose(back, bound(math.pi), abs_tol=1e-9)

    print(f"two drive tyres at X {P.AXLE_X:.0f} and {len(P.CASTERS)} casters "
          f"at X {P.CASTER_F:+.0f}, Y +-{P.CASTER_YF:.0f}: "
          f"{MASS:.3f} kg (computed), CG X {CG[0]:+.3f} mm, CG Z {HEIGHT:.3f} mm "
          f"(computed)")
    for label, degrees in (("forward", 0), ("reverse", 180), ("mid-swivel", 90)):
        contacts = P.support(math.radians(degrees))
        print(row(label, P.support_margin(contacts, CG), HEIGHT))
    worst, theta = worst_heading()
    print(row(f"all-heading worst at {theta:.3f} deg (computed)", worst, HEIGHT))
    # Common-heading grid cannot fall below the independent-heading bound.
    for i in range(3600):
        angle = i * math.tau / 3600
        assert P.support_margin(P.support(angle), CG) >= worst - 1e-7
    print(row("backward, over the drive axle", back, HEIGHT))
    for x in (-10.0, 10.0):
        cg = (CG[0] + x, CG[1])
        d, at = worst_heading(cg)
        print(row(f"CG X {x:+.1f} mm (assumed) worst, at {at:.0f} deg", d, HEIGHT))
    print(row("half-track limiting ceiling", HALF_TRACK, HEIGHT))
    tread = (HALF_TRACK - P.TYRE_W / 2.0, HALF_TRACK + P.TYRE_W / 2.0)
    print(f"  the margins take each tyre's contact on its centreline, so the "
          f"half-track is the ceiling sideways for a caster station inboard "
          f"of it, at its worst heading. That is conservative: the model's "
          f"tyre is a flat {P.TYRE_W:.0f} mm tread, Y {tread[0]:.0f} to "
          f"{tread[1]:.0f}, and as the body rolls its contact moves out "
          f"toward the outer edge, {tread[1]:.1f} mm")
    if math.isclose(worst, back, abs_tol=1e-6):
        print("the all-heading worst is the backward tip over the drive axle")
    else:
        print(f"the all-heading worst is at {theta:.1f} deg, {back - worst:.1f} mm "
              f"inside the backward tip: a side edge, from a drive tyre to a "
              f"caster, which no forward acceleration loads")

    avail = math.degrees(math.atan2(back, HEIGHT))
    print(f"the backward tip over the drive axle: {avail:.3f} deg against "
          f"ADR-0003's {TIP_TARGET_DEG:.0f} deg comparison target, "
          f"{'PASS' if avail >= TIP_TARGET_DEG else 'FAIL'}")
    a_tip = GRAVITY * back / HEIGHT
    print(f"tipping backward needs {a_tip:.3f} m/s2 (computed) of forward "
          f"acceleration on the level, against the design acceleration of "
          f"{DESIGN_ACCEL:.2f} m/s2 (params.py) a factor of {a_tip / DESIGN_ACCEL:.1f}")
    print(f"demand at the design acceleration on the steepest ramp: "
          f"{rear_demand(DESIGN_ACCEL):.3f} deg (computed) against "
          f"{avail:.3f} deg available")

    span = P.FRONT_SUPPORT_X - P.AXLE_X     # the drive axle to the casters'
    need = back / HEIGHT                    # contacts, trailing as it drives
    print("the tyres do NOT slip first: pushing harder moves weight off the "
          "casters onto the drive tyres, so their grip grows as the demand "
          "rises. Moments about the drive contact, the most lean the tyres "
          "can give, on any slope:")
    for mu in (0.6, TRACTION_MU, 1.0, 1.2):
        lean = grip_lean(mu, back, span)
        if lean is None:
            print(f"  traction {mu:.1f} (assumed): the tyres hold to the tip at "
                  f"{avail:.3f} deg, {a_tip:.3f} m/s2 on the level and "
                  f"{accel_for_demand(avail):.3f} on the ramp, TIPS")
        else:
            print(f"  traction {mu:.1f} (assumed): at most {lean:.3f} deg "
                  f"(computed) against {avail:.3f} deg, tyres reach "
                  f"{accel_for_demand(lean, 0.0):.3f} m/s2 on the level and "
                  f"{accel_for_demand(lean):.3f} on the ramp, PASSES")
    print(f"  the tyres reach the tip at any traction of {need:.3f} or more, the "
          f"CG's lead over its height; the casters' contacts stand {span:.0f} mm "
          f"ahead of the axle")

    # The cap is what stands between the robot and a backward tip. Find the
    # cap that keeps a stated margin.
    print("the commanded acceleration is capped. NOTE the criterion:")
    print("  this divides the AVAILABLE ANGLE, which is not the same as a\n  safety factor on the overturning moment, and it bounds the COMMANDED\n  value - tracking error and overshoot are not modelled here.")
    caps = {}
    for factor in (1.5, 2.0):
        target = avail / factor
        cap = accel_for_demand(target)
        caps[factor] = cap
        print(f"  demand held to {target:.2f} deg ({factor:.1f}x inside the "
              f"angle): commanded acceleration under {cap:.2f} m/s2 (computed)")
    back_10 = math.degrees(math.atan2(back - 10.0, HEIGHT))
    print(f"  with the CG 10 mm (assumed) further back the 1.5x cap is "
          f"{accel_for_demand(back_10 / 1.5):.2f} m/s2 (computed)")
    # params.ACCEL_CAP_MS2 is the controller's cap. ADR-0030 keeps 2.71 until
    # v3 is computed again and brings it down if v3's own figure is lower, so
    # this asks for a new copy only then. deck-load.py reads it from there.
    ratio = math.tan(math.radians(1.5 * rear_demand(P.ACCEL_CAP_MS2)))
    print(f"  the controller's cap, params.ACCEL_CAP_MS2, is {P.ACCEL_CAP_MS2:.2f} "
          f"m/s2 (ADR-0030); v3's own 1.5x figure is {caps[1.5]:.2f} m/s2, so "
          f"the cap {'holds' if caps[1.5] >= P.ACCEL_CAP_MS2 else 'MUST COME DOWN'}")
    print(f"  it holds while the CG leads the axle by at least {ratio:.3f} of its "
          f"height, {cap_lead():.1f} mm: {need:.3f} here, "
          f"{back - ratio * HEIGHT:+.1f} mm of lead to spare")
    if caps[1.5] < P.ACCEL_CAP_MS2:
        for line in P.stale(("ACCEL_CAP_MS2", caps[1.5], 0.005)):
            print(line)

    # The cap's audit: what its rule reads, the driving that makes the same
    # demand, the protector's pose, and the room a command has to overshoot.
    print(f"  the cap's rule reads v3's own CG, X {CG[0]:+.2f} and Z "
          f"{HEIGHT:.2f} mm (params.py, from build-layout-v3.py), the drive "
          f"axle at X {P.AXLE_X:.0f} as the support's rear edge, and the "
          f"1:{1 / RAMP_SLOPE:.0f} ramp; the mass does not enter it")
    at_cap = rear_demand(P.ACCEL_CAP_MS2)
    print(f"  braking while reversing is a forward acceleration, the same "
          f"backward demand, and backing down the ramp and braking is the "
          f"ramp case itself, {at_cap:.2f} deg at the cap; backing up it, the "
          f"slope takes the demand down to "
          f"{rear_demand(P.ACCEL_CAP_MS2, -RAMP_SLOPE):.2f} deg. So the cap "
          f"must bound braking in reverse too, an emergency stop included: "
          f"the tyres hold to the tip, so nothing else does")
    fwd = math.degrees(math.atan2(FRONT, HEIGHT))
    print(f"  braking while driving forward leans the robot onto the casters' "
          f"contacts, {fwd:.2f} deg away with them trailing: facing down the "
          f"ramp the cap is held {fwd / at_cap:.2f}x inside it")
    level_cap = rear_demand(P.ACCEL_CAP_MS2, 0.0)
    print(f"  the casters on the {P.STEP_MM:.0f} mm protector's top pitch the "
          f"body nose-up about the drive axle and bring the backward tip "
          f"nearer; the tyres' contacts stay under the axle, so the pitch "
          f"costs the tip less than its own angle. At the cap:")
    for t, how in TRAILS:
        pitch = pose_pitch(caster_up=P.STEP_MM, trail=t)
        tip = pitched_tip(pitch)
        print(f"    {how}: pitch {math.degrees(pitch):+.2f} deg, the tip "
              f"{tip:.2f} deg, {avail - tip:.2f} deg nearer; on the level the "
              f"cap's {level_cap:.2f} deg is held {tip / level_cap:.2f}x "
              f"inside it, {'PASS' if tip >= 1.5 * level_cap else 'FAIL'}")
    pitch = pose_pitch(caster_up=P.STEP_MM)
    prot_tip = pitched_tip(pitch)
    print(f"    outside ADR-0031's poses, the casters trailing back on a "
          f"protector on the 1:{1 / RAMP_SLOPE:.0f} ramp, pitch "
          f"{math.degrees(pitch):+.2f} deg to it: {at_cap:.2f} deg against "
          f"{prot_tip:.2f} deg, held {prot_tip / at_cap:.2f}x, "
          f"{'PASS' if prot_tip >= 1.5 * at_cap else 'FAIL'}; 1.5x holds there "
          f"only under {accel_for_demand(prot_tip / 1.5):.2f} m/s2. ADR-0031 "
          f"names no such pose, so it is no requirement here; it is printed "
          f"so it is seen")

    def over(a):
        return 100.0 * (a / P.ACCEL_CAP_MS2 - 1.0)

    print(f"  tracking error and overshoot are not modelled: the actual "
          f"acceleration may run over the {P.ACCEL_CAP_MS2:.2f} cap by "
          f"{over(accel_for_demand(avail)):.0f} % on the ramp, to "
          f"{accel_for_demand(avail):.3f} m/s2, and "
          f"{over(accel_for_demand(avail, 0.0)):.0f} % on the level, to "
          f"{accel_for_demand(avail, 0.0):.3f}, before the robot tips; with "
          f"the casters on the protector's top, by "
          f"{over(accel_for_demand(prot_tip, 0.0)):.0f} % on the level and "
          f"{over(accel_for_demand(prot_tip)):.0f} % on the ramp")
    if caps[1.5] >= P.ACCEL_CAP_MS2:
        print(f"  so the cap does not come down: v3's own 1.5x figure, "
              f"{caps[1.5]:.2f} m/s2, is {caps[1.5] - P.ACCEL_CAP_MS2:.2f} "
              f"above it, {back - ratio * HEIGHT:.1f} mm of lead. Nor is it "
              f"raised to {caps[1.5]:.2f}: that is the owner's call. It is "
              f"recomputed from the weighed CG (ADR-0033), and v3's own "
              f"braking runs in the sim (chassis/sim/accel-brake.py) leave "
              f"the {D.CRUISE_CAP_MS:.2f} m/s cruise cap where it is")
    else:
        print(f"  so the cap MUST COME DOWN to v3's own {caps[1.5]:.2f} m/s2")

    # The forward rigid-wall stop, params.wall_stop_accel and wall_stop_need,
    # the check build-layout-v3.py prints, audited.
    print(f"the forward rigid-wall stop: square into a rigid wall and stopped "
          f"evenly over {P.WALL_STOP_MM:.0f} mm, params.WALL_STOP_MM, ASSUMED "
          f"- nothing drawn gives it: the placeholder bumper is flush with the "
          f"skirt, so the drawn robot stops in what its parts give, and the "
          f"band's {P.BUMP_TRAVEL:.0f} mm of travel is a requirement - the "
          f"robot rigid and the wall's force at the floor. The check asks "
          f"whether the rear tyres stay down through the stop; whether any "
          f"wall can put the robot over is the bounds' question, below. "
          f"Driving forward the casters trail back, so the front support is "
          f"their contacts at X {P.FRONT_SUPPORT_X:+.0f}, {FRONT:.1f} mm ahead "
          f"of the CG:")
    # Nothing ahead of the casters' trailing contacts sets the forward edge.
    assert math.isclose(FRONT, bound(0.0), abs_tol=1e-9)
    (fast, _why), (slow, _why) = SPEEDS
    stops = {}
    for speed, why in SPEEDS:
        a = P.wall_stop_accel(speed)
        stops[speed] = (a, P.wall_stop_need(HEIGHT, a))
        print(f"  at {speed:.2f} m/s, {why}: {a:.1f} m/s2 (computed) over the "
              f"ASSUMED {P.WALL_STOP_MM:.0f} mm, needs "
              f"{stops[speed][1]:.1f} mm, {FRONT - stops[speed][1]:.1f} mm to "
              f"spare, {'PASS' if FRONT >= stops[speed][1] else 'FAIL'}")
    band = P.WALL_STOP_MM + P.BUMP_TRAVEL
    soft = {s: (P.wall_stop_accel(s, band),
                P.wall_stop_need(HEIGHT, P.wall_stop_accel(s, band)))
            for s in (fast, slow)}
    print(f"  with the band's travel braking it evenly as well, {band:.0f} mm: "
          f"{soft[fast][0]:.1f} m/s2 and {soft[fast][1]:.1f} mm at "
          f"{fast:.2f} m/s, {soft[slow][0]:.1f} m/s2 and {soft[slow][1]:.1f} "
          f"mm at {slow:.2f}")
    spring = 2.0 * stops[fast][0]
    spring_ask = P.wall_stop_need(HEIGHT, spring)
    print(f"  the least even stop that keeps the rear tyres down is "
          f"{least_stop(fast):.1f} mm at {fast:.2f} m/s and "
          f"{least_stop(slow):.1f} mm at {slow:.2f}. An even stop is the "
          f"gentlest any stop of its length can be; a spring's, linear, peaks "
          f"at twice it, so it needs twice the length, "
          f"{2.0 * least_stop(fast):.1f} and {2.0 * least_stop(slow):.1f} mm: "
          f"{spring:.1f} m/s2 over {P.WALL_STOP_MM:.0f} mm at {fast:.2f} m/s, "
          f"asking {spring_ask:.1f} mm, "
          f"{'PASS' if FRONT >= spring_ask else 'FAIL'}")
    print(f"  that length is the band's to give: its {P.BUMP_TRAVEL:.0f} mm of "
          f"travel (ADR-0013's requirement), braking evenly on its own, is "
          f"{least_stop(fast) - P.BUMP_TRAVEL:.1f} mm short of it at "
          f"{fast:.2f} m/s and {least_stop(slow) - P.BUMP_TRAVEL:.1f} mm at "
          f"{slow:.2f}. The flush placeholder has no travel, so on the model "
          f"as drawn only its parts and the wall give, and the rear tyres "
          f"lift for an instant in a hit")
    print(f"  where the wall's force acts: above the floor the overturning arm "
          f"is the CG's height less the force's, so the floor's figure is the "
          f"most any share of the stop between the wall and the tyres' "
          f"braking can ask, and it stays the check. Asked of the front "
          f"support at {fast:.2f} / {slow:.2f} m/s:")
    for what, z in WALL_AT:
        ask = [P.wall_stop_need(HEIGHT, stops[s][0], z) for s in (fast, slow)]
        note = ""
        if z > HEIGHT:
            note = (f": over the CG, a backward tip over the drive axle, "
                    f"{-ask[0]:.1f} of the {back:.1f} mm lead")
        elif z == P.BAND_Z0:
            note = (f", {100.0 * (1.0 - ask[0] / stops[fast][1]):.1f} % under "
                    f"the floor's")
        print(f"    Z {z:3.0f}  {what:46s} {ask[0]:6.1f} / {ask[1]:6.1f} mm"
              f"{note}")
    print(f"    the placeholder is flush with the skirt's face, so a square "
          f"wall meets them together, from Z {P.BUMP_Z0:.0f} to the lid's "
          f"edge; the band, as reserved, would stand {P.BAND_OUT:.0f} mm proud "
          f"of them at rest, its back still {P.BAND_TOL:.0f} mm off the skirt "
          f"at full stroke, so it alone would take the wall, from Z "
          f"{P.BAND_Z0:.0f} to {P.BAND_Z1:.0f}")
    heads = [(how, max(x for x, _y in P.support(math.radians(deg))) - CG[0])
             for how, deg in (("trailing back", 0), ("mid-swivel", 90),
                              ("leading, as just after a reverse", 180))]
    print("  the casters' heading: the front support is "
          + ", ".join(f"{v:.1f} mm {how}" for how, v in heads)
          + f"; trailing back is the all-heading worst. A trailing caster's "
            f"wheel is pushed back along the line through its pivot, so the "
            f"stop does not swing it; one leading swings round to trail as "
            f"the robot drives forward, its contact moving back from X "
            f"{P.CASTER_F + TRAIL:+.0f} to {P.FRONT_SUPPORT_X:+.0f}, never "
            f"behind it")
    print(f"  an oblique wall, met off square: it stops the speed along its "
          f"normal over the same {P.WALL_STOP_MM:.0f} mm, and its friction "
          f"works along it until the slide stops, the robot taken not to turn "
          f"and its tyres not to resist the slide (ASSUMED). The least margin "
          f"over every wall angle from 0 to 89 deg, the casters trailing back "
          f"/ at their all-heading worst:")
    side_more = True
    for speed in (fast, slow):
        for mu in P.BAND_FACE_MU:
            (m_t, d_t), (m_a, d_a), (m_s, d_s) = oblique_least(speed, mu)
            side_more = side_more and m_s > m_a
            print(f"    {speed:.2f} m/s, wall friction {mu:.1f} "
                  f"(params.BAND_FACE_MU, ASSUMED): {m_t:.1f} / {m_a:.1f} mm, "
                  f"at {d_t:.0f} / {d_a:.0f} deg; the slanting side edge, "
                  f"all-heading, at least {m_s:.1f} mm, at {d_s:.0f} deg")
    print("    so the square wall is the least"
          + (", and where the slanting side edge binds it keeps more"
             if side_more else ", but a side edge comes nearer: SEE ABOVE"))
    stand = stop_tyre_load(0.0)
    print(f"  the drive tyres: standing they carry {stand:.1f} N, a push of "
          f"{P.SIM_GRIP * stand:.0f} N at the sim's grip {P.SIM_GRIP:.1f} "
          f"(params.SIM_GRIP, ASSUMED); the stop moves weight off them, to "
          f"{stop_tyre_load(stops[fast][0]):.1f} N at {stops[fast][0]:.1f} "
          f"m/s2. Driving or braking, they push at the floor, so the floor's "
          f"figure holds whatever they do; with the wall's force above the "
          f"floor their push adds to it, which helps, and braking takes the "
          f"arm back toward the floor's")
    print(f"  after the stop a held push tips the robot backward only off a "
          f"contact that stays above {back / P.SIM_GRIP:.1f} mm, the lead over "
          f"the grip, as the nose lifts; a flat wall's moves down to the "
          f"front's lowest edge, Z {P.BAND_Z0:.0f}, so that is an overhang, "
          f"ADR-0031's tilt-stop case")
    cs = _study("column-stiffness")
    lag = {s: head_lag(s) for s in (fast, slow)}
    lag_band, _t, _p = head_lag(fast, stop_mm=band)
    assert all(t >= period / 2.0 for _x, t, period in lag.values())
    lag_spare = {s: FRONT - stops[s][1] - lag[s][0] for s in (fast, slow)}
    print(f"  the head on its column (column-stiffness.py): the ASSUMED "
          f"{P.WALL_STOP_MM:.0f} mm stop lasts "
          f"{lag[fast][1]:.3f} s at {fast:.2f} m/s and {lag[slow][1]:.3f} s at "
          f"{slow:.2f}, more than half the column's {lag[fast][2]:.3f} s "
          f"first period, at {cs.frequency(P.HEAD_Z):.2f} Hz, so a stop "
          f"that starts at once swings the head to twice its share, undamped: "
          f"a bound. Its {cs.effective_kg(P.HEAD_Z):.3f} kg, taken at the "
          f"head's Z {P.HEAD_Z:.0f} (ASSUMED), then asks up to "
          f"{lag[fast][0]:.1f} mm more at {fast:.2f} m/s, "
          f"{lag_spare[fast]:+.1f} mm to spare, and {lag[slow][0]:.1f} mm "
          f"more at {slow:.2f}, {lag_spare[slow]:+.1f} mm to spare; with the "
          f"band's travel braking too, {lag_band:.1f} mm more at {fast:.2f} "
          f"m/s, {FRONT - soft[fast][1] - lag_band:+.1f} mm to spare")
    tall = float(cs.HEADS[-1])
    lag_tall, _t, period_tall = head_lag(fast, tall)
    spare_tall, _has = cs.tallest_spare()
    print(f"  at the tallest head the build sweeps, {tall:.0f} mm, "
          f"{1.0 / period_tall:.2f} Hz, it asks up to {lag_tall:.1f} mm more "
          f"at {fast:.2f} m/s, against the {spare_tall:.1f} mm of front support "
          f"the build's recording gives that row to spare")
    rise_j, rise = over_energy(FRONT)
    with open(paths.PRINT_GEOMETRY) as f:
        wheels = sum(q["kg"] for n, q in json.load(f)["parts"].items()
                     if n.startswith("CasterWheel_"))
    turning = 2.0 * P.MOTOR_KG + wheels
    ke = {s: 0.5 * MASS * s ** 2 for s in (fast, slow)}
    ke_all = {s: 0.5 * (MASS + turning) * s ** 2 for s in (fast, slow)}
    v_energy = math.sqrt(2.0 * rise_j / (MASS + turning))
    print(f"  going over: the CG must rise {rise:.2f} mm over the casters' "
          f"contacts, {rise_j:.2f} J (computed). The robot carries "
          f"{ke[fast]:.2f} J at {fast:.2f} m/s and {ke[slow]:.2f} J at "
          f"{slow:.2f}, and at most {ke_all[fast]:.2f} J / {ke_all[slow]:.2f} "
          f"J with its motors' {2.0 * P.MOTOR_KG:.2f} kg and its caster "
          f"wheels' "
          f"{wheels:.2f} kg counted as if each spun its whole mass at its rim. "
          f"While its tyres are down it only slows, and once they lift the "
          f"drive adds nothing, so square on no stop of any length or shape, "
          f"the head's lag included, puts it over forward below "
          f"{v_energy:.2f} m/s")
    assert ke_all[fast] < rise_j

    # By angular momentum about the casters' contacts. Until the rear tyres
    # lift the robot does not turn, so its angular momentum about them is
    # its momentum on the CG's height, which falls as it slows; after, the
    # wall's force and the weight only take some away. The wheels' spin is
    # the same sense as a forward tip, and braking them passes it to the body.
    inertia = pitch_inertia()
    spin = (2.0 * P.MOTOR_KG * P.TYRE_D + wheels * P.CASTER_D) / 2000.0
    e_body = {s: turn_energy(s, 0.0, inertia) for s in (fast, slow)}
    e_spin = {s: turn_energy(s, spin, inertia) for s in (fast, slow)}
    v_body = fast * math.sqrt(rise_j / e_body[fast])
    v_mom = fast * math.sqrt(rise_j / e_spin[fast])
    lift = {s: tyre_lift(e_spin[s]) for s in (fast, slow)}
    print(f"  by angular momentum about the casters' contacts, the robot taken "
          f"rigid: until the rear tyres lift it does not turn, so its angular "
          f"momentum about them is its momentum on the CG's height, which "
          f"falls as it slows; after, the wall's force, at or above the "
          f"floor, and the weight only take some away, so it turns over the "
          f"contacts with no more than it met the wall with. About them its "
          f"pitch inertia is at least {inertia:.2f} kg.m2, the model's parts "
          f"as points with their own inertia left out. That leaves it at "
          f"most {e_body[fast]:.2f} J at {fast:.2f} m/s and "
          f"{e_body[slow]:.2f} J at {slow:.2f}, and {e_spin[fast]:.2f} J / "
          f"{e_spin[slow]:.2f} J with the motors' and the caster wheels' spin "
          f"counted at their rims and all passed to the body, against "
          f"{rise_j:.2f} J: no square wall puts it over forward below "
          f"{v_mom:.2f} m/s ({v_body:.2f} without the spin)")
    print(f"  the same bound caps the lift: the CG rises at most "
          f"{lift[fast][0]:.1f} mm and the rear tyres {lift[fast][1]:.1f} mm "
          f"at {fast:.2f} m/s, {lift[slow][0]:.1f} and {lift[slow][1]:.1f} mm "
          f"at {slow:.2f}")
    assert e_spin[fast] < rise_j

    # An oblique wall can push it over another edge: the least energy over
    # any edge of the support is fall-case.py's.
    what, how, edge_rise, _tilt = min(
        _study("fall-case").edges((CG[0], HEIGHT)), key=lambda e: e[2])
    least_j = MASS * GRAVITY * edge_rise / 1000.0
    v_side = math.sqrt(2.0 * least_j / (MASS + turning))
    print(f"  an oblique wall can push it over another edge: the least energy "
          f"over any edge of the support is {what}, {how}, {least_j:.2f} J, "
          f"the CG rising {edge_rise:.2f} mm (fall-case.py), against at most "
          f"{ke_all[fast]:.2f} J / {ke_all[slow]:.2f} J: no wall at any angle "
          f"puts it over below {v_side:.2f} m/s, the drive taken to add no "
          f"work once it hits (ASSUMED)")
    assert ke_all[fast] < least_j
    print(f"  so the forward tip does not rest on the bumper: no rigid wall, "
          f"square or oblique, puts the robot over at either speed, whatever "
          f"the bumper does. What rests on the stop is only whether the rear "
          f"tyres stay down through it: an even stop of at least "
          f"{least_stop(fast):.1f} mm at {fast:.2f} m/s and "
          f"{least_stop(slow):.1f} mm at {slow:.2f}, twice that if "
          f"spring-like, which the band's travel has to give. Under the "
          f"check's ASSUMED {P.WALL_STOP_MM:.0f} mm, even, they stay down at "
          f"both speeds without the band"
          + "".join(f"; with the head's lag at {s:.2f} m/s they "
                    + ("stay down" if lag_spare[s] >= 0.0 else "LIFT")
                    for s in (fast, slow)))

    i_peak = peak_current()
    torque = 2.0 * motor_torque(i_peak)
    print(f"the nose rule (ADR-0031), m g d >= 2 x I_peak x Kt x 1.1, at the "
          f"working Kt of {KT_WORKING:.3f} N.m/A, which is UNMEASURED (below): "
          f"two motors at {i_peak:.1f} A with it {100 * V.MOTOR_KE_TOL:.0f} % "
          f"high give {torque:.1f} N.m. With the wheels wedged the body turns "
          f"about the drive axle, so in each pose the weight's arm is the lead "
          f"x cos pitch x cos roll less the CG's {HEIGHT - P.AXLE_Z:.1f} mm "
          f"over the axle x sin pitch. The CG leads the axle by {back:.1f} mm:")
    for what, variants in nose_poses():
        if len(variants) > 1:
            print(f"  {what}:")
        for how, pose in variants:
            need = nose_lead(pose)
            ratio = MASS * GRAVITY * nose_arm(back, pose) / 1000.0 / torque
            roll = (f", roll {math.degrees(abs(pose[1])):.2f} deg"
                    if pose[1] else "")
            print(f"{'    ' + how if how else '  ' + what}: pitch "
                  f"{math.degrees(pose[0]):+.2f} deg{roll}, asks {need:.1f} mm, "
                  f"{back - need:+.1f} to spare, moment ratio {ratio:.3f}, "
                  f"{'PASS' if back >= need else 'FAIL'}")

    # Crossing square, the protector is too short for a tyre and a caster;
    # crossing obliquely, a tyre and the opposite caster line up on it.
    span_back = P.CASTER_F - TRAIL - P.AXLE_X
    assert PROTECTOR_LEN < span_back
    print(f"  the protector, {PROTECTOR_LEN:.0f} mm long over its bevels and "
          f"{P.STEP_TOP:.0f} mm across its top (ASSUMED, as the rear-drive sim "
          f"crossed it), is shorter than the {span_back:.0f} mm from the axle "
          f"to the casters' contacts, so crossing it square the casters and "
          f"the tyres are never on it together. Crossing it obliquely they "
          f"are:")
    for t, how in TRAILS:
        dx, dy = P.CASTER_F - t - P.AXLE_X, HALF_TRACK + P.CASTER_YF
        mid, lo, hi = crossing_angles(dx, dy, PROTECTOR_LEN)
        _mid, top_lo, top_hi = crossing_angles(dx, dy, P.STEP_TOP)
        print(f"    {how}: a tyre and the opposite caster line up across it "
              f"at {mid:.1f} deg off square, stand on it together from "
              f"{lo:.1f} to {hi:.1f} deg, and on its top from {top_lo:.1f} to "
              f"{top_hi:.1f}")
    own = math.degrees(math.atan2(span_back, HALF_TRACK - P.CASTER_YF))
    print(f"    a tyre and its own side's caster line up only at {own:.1f} deg, "
          f"driving nearly along it")
    pose, pts = oblique_rest()
    air = pts["right caster"][2] - P.CASTER_D / 2.0
    # it rests on the left tyre: the CG is on that tyre's side of the diagonal
    (ax, ay, _z), (bx, by, _z) = pts["right tyre"], pts["left caster"]
    side = [(bx - ax) * (pts[n][1] - ay) - (by - ay) * (pts[n][0] - ax)
            for n in ("CG", "left tyre")]
    assert air > 0 and side[0] * side[1] > 0
    inside, lean = lean_inside(pts, "right tyre", "left caster")
    rt, _lt, lc, _rc = wheel_centres()
    flat = abs((lc[0] - rt[0]) * (CG[1] - rt[1])
               - (lc[1] - rt[1]) * (CG[0] - rt[0])) / math.hypot(
                   lc[0] - rt[0], lc[1] - rt[1])
    print(f"  on its top, trailing back, the robot rests on three wheels, the "
          f"raised tyre and caster and the other tyre, with the other caster "
          f"{air:.1f} mm in the air: pitch {math.degrees(pose[0]):+.2f} deg, "
          f"roll {math.degrees(abs(pose[1])):.2f} deg. The CG stands "
          f"{inside:.1f} mm inside the diagonal from the raised tyre to the "
          f"raised caster, a lean of {lean:.1f} deg before it rocks onto its "
          f"fourth wheel ({flat:.1f} mm and "
          f"{math.degrees(math.atan2(flat, HEIGHT)):.1f} deg with the body "
          f"level; the pose's own tilt adds the rest)")
    ramp = math.atan(RAMP_SLOPE)
    pose = worse([(how, (ramp + pose_pitch(caster_up=P.STEP_MM, trail=t),
                         0.0)) for t, how in TRAILS])
    need = nose_lead(pose)
    print(f"  outside ADR-0031's poses: a protector or a threshold ON the "
          f"1:{1 / RAMP_SLOPE:.0f} ramp, the casters on its top, pitch "
          f"{math.degrees(pose[0]):+.2f} deg, asks {need:.1f} mm, "
          f"{back - need:+.1f} to spare, {'PASS' if back >= need else 'FAIL'}. "
          f"ADR-0031 names no such pose, so it is no requirement here; it is "
          f"printed so it is seen")
    leads = sorted(named_leads(), key=lambda r: -r[2])
    print("  every lead the CG must keep, the binding one first:")
    for k, (what, _pose, need) in enumerate(leads):
        print(f"    {need:6.1f} mm  {what}, {back - need:+.1f} to spare"
              + (", BINDS" if k == 0 else ""))
    bind_what, bind_pose, _lead = next(r for r in leads if r[1] is not None)
    spare = back - leads[0][2]

    # The torque per amp the rule rests on is not measured, so every use is
    # printed across the three cases, not only at the working figure.
    rule = [kt for kt, _why in KT_CASES]
    names = ("the drawing's", "the working figure", "the upper case")
    print(f"the motor's torque per amp of DRIVER current is UNMEASURED "
          f"(vendor_specs.py). Three cases, each taken "
          f"{100 * V.MOTOR_KE_TOL:.0f} % up for the nose rule and "
          f"{100 * V.MOTOR_KE_TOL:.0f} % down for climbing, N.m/A:")
    for kt, why in KT_CASES:
        print(f"  {kt:.3f}, {kt * RULE_TOL:.2f} in the rule and "
              f"{kt * CLIMB_TOL:.2f} climbing: {why}")
    print("  the working figure overstates the drawing's, which is "
          "conservative for the nose rule and optimistic for climbing; it "
          "understates the upper case, which is the reverse. So each use "
          "below is printed at all three")

    # ADR-0033: the peak current follows the weighed CG, never above 12.9 A.
    print(f"the peak current (ADR-0033) is set from the WEIGHED CG, at most "
          f"{D.DRV_PEAK_A_SET:.1f} A a channel; nothing is written to a driver. "
          f"At the model's {MASS:.2f} kg and CG Z {HEIGHT:.1f} the nose rule "
          f"binds {bind_what}. What it asks at the rule's three figures, and "
          f"the least and the most torque a motor across the cases:")
    print(f"  {'peak':>8} {'asks, mm, at':>14}"
          + "".join(f"{kt * RULE_TOL:7.2f}" for kt in rule)
          + f"   {'least, N.m':>10} {'most, N.m':>10}")
    for amps in (i_peak, 12.5, 12.0, 11.5, 11.0, 10.0, 9.0, 8.0):
        print(f"  {amps:6.1f} A {'':>14}"
              + "".join(f"{nose_lead(bind_pose, i_peak=amps, kt=kt):7.1f}"
                        for kt in rule)
              + f"   {motor_torque(amps, KT_DRAWING, CLIMB_TOL):10.1f} "
                f"{motor_torque(amps, KT_UPPER):10.1f}")
    tenths = [nose_lead(bind_pose, i_peak=1.1, kt=kt)
              - nose_lead(bind_pose, i_peak=1.0, kt=kt) for kt in rule]
    holds = [peak_for_lead(back, bind_pose, kt=kt) for kt in rule]
    stands = [n for n, h in zip(names, holds) if h >= D.DRV_PEAK_A_SET]
    print(f"  each 0.1 A is {tenths[0]:.2f} .. {tenths[2]:.2f} mm of lead, "
          f"{tenths[1]:.2f} at the working figure. The model's own {back:.1f} "
          f"mm just holds at " + " / ".join(f"{h:.2f}" for h in holds)
          + f" A: the {D.DRV_PEAK_A_SET:.1f} A ceiling stands at "
          + " and ".join(stands) + "; "
          + "; ".join(f"at {n} the peak comes down to {h:.1f} A"
                      for n, h in zip(names, holds)
                      if h < D.DRV_PEAK_A_SET))
    # What the sim held each motor to and what it did, READ from its record.
    crossed, runs = _study("threshold-crossing").sim_crossings()["capped"]
    short = []
    for way in ("step, forward", "step, reverse", "protector, forward",
                "protector, reverse"):
        if way not in runs:
            short.append(f"the {way} not run")
        short += [f"the {way} {what} at {v:.2f} m/s"
                  for v, (what, _up, _down) in runs.get(way, {}).items()
                  if what != "over"]
    did = ("crossed the step and the protector, both ways and at every speed "
           "it ran" if not short else
           "did NOT cross all it ran: " + "; ".join(short))
    takes = [crossed / motor_torque(1.0, kt, CLIMB_TOL) for kt in rule]
    print(f"  v3's own sim (chassis/sim/rear-drive.py, recorded in "
          f"checks/recorded/sim/) {did}, with each motor held to "
          f"{crossed:.2f} N.m, the driver capped to keep the pack inside 2C "
          f"(pack-architecture.py); that takes "
          + ", ".join(f"{a:.1f} A at {kt * CLIMB_TOL:.2f} N.m/A"
                      for a, kt in zip(takes, rule))
          + f". At the drawing's figure every row under {takes[0]:.1f} A gives "
            f"less torque than the crossing took")
    print(f"  so no one setting covers the range: the crossing at the "
          f"drawing's figure needs {takes[0]:.1f} A, and the nose rule at the "
          f"upper case holds only to {holds[2]:.1f} A. The bench test's "
          f"measured torque per amp is what closes it "
          f"(docs/validation-plan.md)")
    below = [peak_for_lead(cap_lead(), bind_pose, kt=kt) for kt in rule]
    print(f"  the {P.ACCEL_CAP_MS2:.2f} m/s2 cap's rule asks {cap_lead():.1f} mm "
          f"from the CG's height alone, which no current changes. "
          f"{bind_what[0].upper() + bind_what[1:]}, the rule asks less below "
          + " / ".join(f"{b:.2f}" for b in below) + " A: from there down the "
          f"cap's rule binds, so lowering the peak further buys nothing for "
          f"the nose rule's sake"
          + ("" if below[0] < D.DRV_PEAK_A_SET else
             f", and at the drawing's figure that is every setting up to "
             f"the {D.DRV_PEAK_A_SET:.1f} A ceiling")
          + ". A weighed lead under it brings the cap down, recomputed from "
            "the weighed CG")

    # ADR-0033: the weighed CG sets the peak, so the weighing has to resolve
    # a margin this small.
    on_casters = MASS * back / span
    per_caster = span * (MASS - on_casters) / MASS ** 2
    per_tyre = span * on_casters / MASS ** 2
    scale = 0.05        # kg a scale, ASSUMED
    rss = scale * math.sqrt(2 * per_caster ** 2 + 2 * per_tyre ** 2)
    worst = scale * 2 * (per_caster + per_tyre)
    print(f"what the weighing must resolve, since the peak is set from it "
          f"(ADR-0033):")
    print(f"  the binding margin is {spare:.1f} mm of lead. On four scales, one "
          f"under each wheel, the casters trailed back over the {span:.0f} mm "
          f"span, each kg misread under a caster moves the lead "
          f"{per_caster:.2f} mm and under a tyre {per_tyre:.2f} mm: at "
          f"+-{scale:.2f} kg a scale (ASSUMED) it is known to +-{rss:.2f} mm "
          f"root-sum-square and +-{worst:.2f} mm at worst. To hold "
          f"{spare:.1f} mm at worst each scale must read to "
          f"+-{spare / (2 * (per_caster + per_tyre)):.3f} kg")
    print(f"  weighed at the final slot setting: each mm the axle's setting "
          f"lowers the rear pitches the body nose-up about the casters' "
          f"contacts and takes {(HEIGHT - P.AXLE_Z) / span:.3f} mm of lead, the "
          f"CG's {HEIGHT - P.AXLE_Z:.1f} mm over the axle over the {span:.0f} "
          f"mm span")
    dz = 5.0
    ask_dz = nose_lead(bind_pose, height=HEIGHT + dz) - nose_lead(bind_pose)
    print(f"  the CG's height needs its own weighing, one end raised: "
          f"+-{dz:.0f} mm of it moves the cap's rule by "
          f"+-{cap_lead(HEIGHT + dz) - cap_lead():.1f} mm and the binding "
          f"ask by +-{ask_dz:.1f} mm")

    # ADR-0033: how far the built CG may land from the model's.
    margin = MASS * nose_arm(back, bind_pose) - torque * 1000.0 / GRAVITY
    per_mm = MASS * math.cos(bind_pose[0]) * math.cos(bind_pose[1])
    rows = spread(bind_pose)
    print(f"how far the built CG may land from the model's: each ASSUMED mass, "
          f"the range this study gives it, and what it moves the nose rule's "
          f"margin {bind_what}, the weight's moment about the drive axle less "
          f"the motors'. Nothing here is weighed:")
    for what, kg, x, z, (lo, hi), (m_lo, m_hi), why, share in rows:
        of = (f" ({100 * share[0]:+.0f} .. {100 * share[1]:+.0f} %)"
              if share else "")
        print(f"  {what:25s} {kg:6.3f} kg at X {x:+5.0f}, Z {z:5.0f}: "
              f"{lo:+.2f} .. {hi:+.2f} kg{of}, {m_lo:+5.0f} .. {m_hi:+4.0f} "
              f"kg.mm, {m_lo / per_mm:+5.1f} .. {m_hi / per_mm:+4.1f} mm")
        print(f"      ASSUMED: {why}")
    low = sum(min(r[5]) for r in rows)
    high = sum(max(r[5]) for r in rows)
    rss_lo = math.sqrt(sum(min(r[5]) ** 2 for r in rows))
    rss_hi = math.sqrt(sum(max(r[5]) ** 2 for r in rows))
    print(f"  every line at its low end: {low:+.0f} kg.mm, {low / per_mm:+.1f} mm "
          f"of lead; at its high end: {high:+.0f} kg.mm, {high / per_mm:+.1f} mm")
    print(f"  root-sum-square, the lines taken as independent (ASSUMED): "
          f"{-rss_lo:+.0f} .. {rss_hi:+.0f} kg.mm, {-rss_lo / per_mm:+.1f} .. "
          f"{rss_hi / per_mm:+.1f} mm")
    print(f"  the model's margin is {margin:+.0f} kg.mm, {margin / per_mm:+.1f} "
          f"mm of lead, and each 0.1 A of peak current is "
          + " / ".join(f"{2.0 * motor_torque(0.1, kt) * 1000.0 / GRAVITY:.1f}"
                       for kt in rule)
          + " kg.mm at the rule's three figures. The peak the rule then "
            "allows, A:")
    print(f"    {'':34s}" + "".join(f"{kt * RULE_TOL:7.2f}" for kt in rule))
    for label, delta in (("the model's CG", 0.0),
                         ("at the root-sum-square's low end", -rss_lo),
                         ("with every line at its low end", low)):
        allowed = [min(D.DRV_PEAK_A_SET,
                       (MASS * nose_arm(back, bind_pose) + delta) * GRAVITY
                       / 1000.0 / (2.0 * motor_torque(1.0, kt)))
                   for kt in rule]
        print(f"    {label:34s}" + "".join(f"{a:7.1f}" for a in allowed))
    # The level tip needs the CG's own lead and height, not the ramp's margin.
    level = spread(LEVEL)

    def built(ends):
        """The built robot's kg, lead and CG Z with each line at `ends`."""
        kg = MASS + sum(r[4][e] for r, e in zip(level, ends))
        lead = (MASS * back + sum(r[5][e] for r, e in zip(level, ends))) / kg
        z = (MASS * HEIGHT + sum(r[4][e] * r[3] for r, e in zip(level, ends)))
        return kg, lead, z / kg

    # A mass moves the CG toward itself, so it lowers the tip angle when it
    # stands under that angle from the axle's foot: take each line that way.
    ends = [0] * len(level)
    for _ in range(5):
        _kg, lead, z = built(ends)
        ends = [1 if (r[2] - P.AXLE_X) / r[3] < lead / z else 0 for r in level]
    for label, how in (("with every line at its low end", [0] * len(level)),
                       ("with each line taken the way that lowers the tip, "
                        "the masses ahead and low at their low ends and the "
                        "tall ones at their high", ends)):
        kg, lead, z = built(how)
        tip = math.degrees(math.atan2(lead, z))
        print(f"  {label}, the robot is {kg:.2f} kg, its CG {lead:.1f} mm "
              f"ahead of the axle at Z {z:.1f}: the backward tip is {tip:.2f} "
              f"deg against ADR-0003's {TIP_TARGET_DEG:.0f} deg target, which "
              f"needs {math.tan(math.radians(TIP_TARGET_DEG)) * z:.1f} mm, "
              f"{'PASS' if tip >= TIP_TARGET_DEG else 'FAIL'}")
    print("  no current changes the tip angle")
    print("  the weighed CG settles it (docs/validation-plan.md)")
    print(f"the motors could deliver far more: 2 x 18 N.m peak over an 86.5 mm "
          f"wheel radius is {2*18/0.0865/MASS:.1f} m/s2 (computed); with the "
          f"tyres holding to the tip, the controller's cap is what keeps a "
          f"command from tipping it")

    print("PASS: analytical checks, realized all-heading bounds and heading sweeps")


if __name__ == "__main__":
    main()
