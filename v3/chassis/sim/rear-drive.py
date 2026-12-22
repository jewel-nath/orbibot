"""Two drive wheels at the rear and two casters in front: v3 as drawn, or v2's parts moved.

    python chassis/sim/rear-drive.py                          # v3's floor runs, numbers only
    python chassis/sim/rear-drive.py --view protector         # watch v3 into a cable protector
    python chassis/sim/rear-drive.py --view turn --video turn.mp4   # record it instead
    python chassis/sim/rear-drive.py --layout v2              # v2 against layouts A and B
    python chassis/sim/rear-drive.py --layout v2 --view protector --arrangement A
    python chassis/sim/rear-drive.py --list                   # the arrangements and the runs

On v3, the drawn design (ADR-0030), it runs on the drawn model the floor runs
layout B had: from rest on carpet, a 20 mm step and a cable protector slowly,
at the cruise cap and at full speed, forward and in reverse, and again with
each motor held to the pack's 2C torque; a 5 mm bump under one wheel, parked
and at speed; and turning on the spot, against base-envelope.py's turning
circle. The tilt table, the push at the head and pulling away and stopping
are the other tests' own, run on v3 by each.

On v2 (--layout v2) it is the study that chose the rear drive. v2 stands on
six rigid wheels, its drive wheels between two caster pairs, so a caster pair
climbing a step lifts the drive tyres off the floor (motor-torque.md). These
arrangements put the drive wheels at the rear and keep only the front
casters. They are v2's CAD dump rearranged, not new CAD:

- A: the drive axle as far back as v2's R150 rear corners let the tyres go
- B: the axle at X -180, behind a rear grown to X -280 with R50 corners

In both, each motor moves to the new axle with everything that holds it on -
dropout, tie bracket, spacer and axle parts - and the rear casters go. B's
grown rear adds deck 1, lid and skirt at the drawn parts' own mass per area of
the outline and per length of its edge. The spine stays under the mast: how
the structure reaches a rear axle is not designed. B's base still collides as
v2's box, and nothing in these runs touches it.

On v2 each arrangement runs the sim's own tests - the tilt table, a push at
the head, pulling away and stopping - then what the change is for: a 20 mm
step and a cable protector, slowly and at full speed, forward and in reverse;
a 5 mm bump under one wheel, parked and at speed; and turning on the spot.
Last come the acceleration cap by caster-stability.py's rule and the
cliff-stop speed by accel-brake.py's.
"""

import argparse
import copy
import functools
import importlib.util
import math
import os
import sys

import mujoco
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_model
import sim_run
from sim_model import D, P, paths
from sim_run import G


def _load(path):
    """A study or test by its path: their file names have hyphens, so no import."""
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if sim_model.LAYOUT == "v2":
    # v2's report runs these tests on A and B as well; on v3 each test runs itself.
    tilt = _load(os.path.join(paths.SIM, "tilt-table.py"))
    push = _load(os.path.join(paths.SIM, "head-push.py"))
    drive = _load(os.path.join(paths.SIM, "accel-brake.py"))
motor = _load(os.path.join(paths.SIM, "motor-torque.py"))
# Through paths.study, so each study is the layout's own: v2's frozen copy, as
# sim_model's P is, or v3's live one.
if sim_model.LAYOUT == "v2":
    stability = _load(paths.study("caster-stability.py"))
else:
    envelope = _load(paths.study("base-envelope.py"))
pack = _load(paths.study("pack-architecture.py"))

CLEAR = 10.0            # mm, ASSUMED: how far inside the base outline a tyre stays
B_AXLE = -180.0         # B's axle: v2's backward tip, and a nose that takes more torque to lift than the motors have
B_REAR = -280.0         # B's rear edge: the tyre and CLEAR behind that axle, rounded out
B_CORNER = 50.0         # B's rear corners: tight enough to keep the tyre CLEAR inside
REAR_CASTERS = ("CasterSwivel_RL", "CasterSwivel_RR", "CasterWheel_RL", "CasterWheel_RR")
MOTOR_PARTS = ("Tyre_", "MotorCan_", "Axle_", "AxleNut_", "AxleSpacer_", "Dropout_", "TieBracket_", "TieBolt_")
TYRE_R = P.TYRE_D / 2.0

DIRECTIONS = {0: "forward", 45: "forward-left", 90: "left", 135: "back-left", 180: "backward"}
SHOVES_S = (0.1, 0.25)
SLOW, CRUISE = motor.SLOW, P.TARGET_MS
STEP_H = P.STEP_MM / 1000.0
BEVEL, TOP = 0.040, 0.040   # m, ASSUMED: a cable protector's ramps and its flat top
BUMP_H = 0.005          # a cord or a rug's edge under one wheel
BAR_W = 0.030
TURN_RATE = 1.0         # rad/s, ASSUMED: turning on the spot
TURN_ACCEL = 2.0        # rad/s², ASSUMED
TURNS = 2
GONE_OVER_DEG = 45.0
OBSTACLE_RGBA = [0.25, 0.25, 0.28, 1.0]


def arcs(corners, n=24):
    """An outline from above, mm, through its corner arcs, each (centre X, centre Y,
    radius), counter-clockwise from the front left: FL, BL, BR, FR."""
    return [(cx + r * math.cos(math.radians(a0 + 90.0 * i / n)), cy + r * math.sin(math.radians(a0 + 90.0 * i / n)))
            for (cx, cy, r), a0 in zip(corners, (0, 90, 180, 270)) for i in range(n + 1)]


def outline(rear, corner, n=24):
    """v2's base from above, mm: its front, and a rear edge at x = rear with corners of radius corner."""
    f, y = P.SKIRT_R, P.BASE_Y
    return arcs(((P.BASE_XF - f, y - f, f), (rear + corner, y - corner, corner),
                 (rear + corner, corner - y, corner), (P.BASE_XF - f, f - y, f)), n)


def area_centroid(pts):
    a, c = 0.0, np.zeros(2)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        k = x0 * y1 - x1 * y0
        a += k
        c += k * np.array([x0 + x1, y0 + y1])
    return a / 2.0, c / (3.0 * a)


def edge_centroid(pts):
    total, c = 0.0, np.zeros(2)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        p, q = np.asarray(p), np.asarray(q)
        length = np.linalg.norm(q - p)
        total += length
        c += length * (p + q) / 2.0
    return total, c / total


def fits(axle, rear, corner):
    """Whether a tyre, seen from above, stays CLEAR inside the rear of an outline."""
    x, y = axle - TYRE_R, P.TRACK / 2.0 + P.TYRE_W / 2.0
    cx, cy = rear + corner, P.BASE_Y - corner
    if x < rear + CLEAR or y > P.BASE_Y - CLEAR:
        return False
    return x >= cx or y <= cy or math.hypot(x - cx, y - cy) <= corner - CLEAR


def furthest_back(rear, corner):
    x = 0.0
    while fits(x - 1.0, rear, corner):
        x -= 1.0
    return x


if sim_model.LAYOUT == "v2":
    A_AXLE = furthest_back(P.BASE_XR, P.SKIRT_R)
    assert fits(B_AXLE, B_REAR, B_CORNER)
    ARRANGEMENTS = {
        "v2": dict(title="v2 as drawn: drive wheels mid-way, four casters",
                   axle=0.0, rear=P.BASE_XR, corner=P.SKIRT_R),
        "A": dict(title="A: drive axle at X %.0f inside v2's R%.0f rear" % (A_AXLE, P.SKIRT_R),
                  axle=A_AXLE, rear=P.BASE_XR, corner=P.SKIRT_R),
        "B": dict(title="B: drive axle at X %.0f, rear edge X %.0f with R%.0f corners" % (B_AXLE, B_REAR, B_CORNER),
                  axle=B_AXLE, rear=B_REAR, corner=B_CORNER),
    }
    for _lay in ARRANGEMENTS.values():
        _lay["outline"] = outline(_lay["rear"], _lay["corner"])
else:
    ARRANGEMENTS = {
        "v3": dict(title="v3 as drawn: drive axle at X %.0f, rear edge X %.0f, corners R%.0f in front and R%.0f"
                         " at the rear" % (P.AXLE_X, P.BASE_XR, P.CORNER_RF, P.CORNER_RR),
                   axle=P.AXLE_X, outline=arcs(P.corners())),
    }
NAMES = tuple(ARRANGEMENTS)


def _mass(parts, prefix):
    sol = [s for n, p in parts.items() if n.startswith(prefix) for s in p["solids"]]
    m = sum(s["m"] for s in sol)
    return m, sum(s["m"] * s["c"][2] for s in sol) / m


def growth(parts, rear, corner):
    """What a grown rear adds as point masses: deck 1 and the lid at their drawn mass
    per area of v2's outline, the skirt at its mass per length of that outline's edge.
    Each is the new outline less the old, so it moves the CG where the grown rear
    would; the skirt's lands outside the robot, as a difference of two edges can."""
    old, new = outline(P.BASE_XR, P.SKIRT_R), outline(rear, corner)
    (a0, c0), (a1, c1) = area_centroid(old), area_centroid(new)
    (l0, k0), (l1, k1) = edge_centroid(old), edge_centroid(new)
    plate = (c1 * a1 - c0 * a0) / (a1 - a0)
    edge = (k1 * l1 - k0 * l0) / (l1 - l0)
    solids = []
    for prefix, share, at in (("Deck1", (a1 - a0) / a0, plate), ("BaseLid_", (a1 - a0) / a0, plate),
                              ("BaseSkirt_", (l1 - l0) / l0, edge)):
        m, z = _mass(parts, prefix)
        solids.append(dict(m=m * share, c=[at[0], at[1], z], I=np.zeros((3, 3)).tolist()))
    return dict(solids=solids, rgba=[0.0, 0.0, 0.0, 0.0], mesh=None)


def layout(axle, rear=None, corner=None):
    """v2's dump rearranged: each motor and what holds it on at the drive axle x = axle
    (mm), the rear casters gone, and, if rear is given, the rear grown to it."""
    parts = copy.deepcopy(sim_model.dump())
    for name in REAR_CASTERS:
        del parts[name]
    shift = np.array([axle, 0.0, 0.0])
    for name, part in parts.items():
        if name.startswith(MOTOR_PARTS):
            part["shift"] = shift.tolist()
            for s in part["solids"]:
                s["c"] = (np.asarray(s["c"]) + shift).tolist()
            b = part["bbox"]
            part["bbox"] = [b[0] + axle, b[1], b[2], b[3] + axle, b[4], b[5]]
    if rear is not None:
        parts["RearGrowth"] = growth(parts, rear, corner)
    return parts


@functools.lru_cache(maxsize=None)
def parts_of(name):
    """An arrangement's parts for sim_run.spec(); None is the layout's dump as it stands."""
    if name == sim_model.LAYOUT:
        return None
    lay = ARRANGEMENTS[name]
    grown = (lay["rear"], lay["corner"]) if lay["rear"] != P.BASE_XR else (None, None)
    return layout(lay["axle"], *grown)


def settled(name, seconds=1.0):
    model = sim_run.spec(parts_of(name)).compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    while data.time < seconds:
        mujoco.mj_step(model, data)
    return model, data


@functools.lru_cache(maxsize=None)
def standing(name):
    """Mass, kg; CG X and Z, mm; and the share of the weight on the drive tyres."""
    model, data = settled(name)
    loads = sim_run.wheel_loads(model, data)
    m = sum(model.body_mass)
    cg = data.subtree_com[model.body("chassis").id] * 1000.0
    return m, cg[0], cg[2], (loads["wheel_L"] + loads["wheel_R"]) / (m * G)


@functools.lru_cache(maxsize=None)
def reach(name):
    """How far the wheels reach ahead of and behind the chassis origin, standing, m."""
    model = sim_run.spec(parts_of(name)).compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    xs = [(data.body(w).xpos[0], motor.radius(w)) for w in sim_run.wheels(model)]
    return max(x + r for x, r in xs), min(x - r for x, r in xs)


def pitch_up(data):
    """Nose-up pitch, degrees, as accel-brake.py reads it."""
    return math.degrees(math.asin(max(-1.0, min(1.0, data.body("chassis").xmat[6]))))


def yaw(data):
    m = data.body("chassis").xmat
    return math.atan2(m[3], m[0])


def drive_both(model, data, left, right):
    data.ctrl[model.actuator("drive_L").id] = left
    data.ctrl[model.actuator("drive_R").id] = right


# ------------------------------------------------------------- the obstacles

def lay(spec, kind, near, sign):
    """A step or a cable protector across the floor, its near edge at x = near (m),
    reaching away from the robot along sign; returns the x every wheel must pass."""
    friction = [sim_model.FLOOR_MU, 0.005, 0.0001]
    if kind == "step":
        spec.worldbody.add_geom(name="step", type=mujoco.mjtGeom.mjGEOM_BOX, size=[1.0, 1.0, STEP_H / 2.0],
                                pos=[near + sign * 1.0, 0.0, STEP_H / 2.0], rgba=OBSTACLE_RGBA,
                                contype=1, conaffinity=1, friction=friction)
        return near
    xs, zs = (0.0, BEVEL, BEVEL + TOP, 2 * BEVEL + TOP), (0.0, STEP_H, STEP_H, 0.0)
    verts = [v for y in (-1.0, 1.0) for x, z in zip(xs, zs) for v in (near + sign * x, y, z)]
    spec.add_mesh(name="protector", uservert=verts, scale=[1.0, 1.0, 1.0])
    spec.worldbody.add_geom(name="step", type=mujoco.mjtGeom.mjGEOM_MESH, meshname="protector",
                            rgba=OBSTACLE_RGBA, contype=1, conaffinity=1, friction=friction)
    return near + sign * xs[-1]


def drive_cap():
    """The torque each motor keeps with the driver capped so the pack stays inside
    its 2C rating, N.m: pack-architecture.py's figure for the selected 8S1P."""
    e = pack.electrics(D.PACK_S, 1)
    return pack.capped_torque(e["a_lo"], e["v_knee"])[0]


def run_up(speed):
    """From rest to speed at the design rate, then motor-torque.py's lead at speed."""
    return speed * speed / (2.0 * P.ACCEL_MS2) + speed * motor.LEAD_S


def crossing(name, kind, speed, sign, cap=None):
    """Driving at an obstacle from rest on carpet, forward (sign +1) or in reverse, the
    motors held to cap N.m if given: the model, its data, the control for each step,
    and a test that every wheel is past."""
    ahead, behind = reach(name)
    near = (ahead if sign > 0 else behind) + sign * run_up(speed)
    spec = sim_run.spec(parts_of(name))
    beyond = lay(spec, kind, near, sign)
    motor.round_tyres(spec)
    if cap is not None:
        for actuator in ("drive_L", "drive_R"):
            spec.actuator(actuator).forcerange = [-cap, cap]
    model = spec.compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    wheels = [(model.body(w).id, motor.radius(w)) for w in sim_run.wheels(model)]

    def control(m, d):
        motor.carpet(m, d)
        w = sign * min(speed, P.ACCEL_MS2 * max(0.0, d.time - motor.START_S)) / motor.R
        drive_both(m, d, w, w)

    def past(d):
        if sign > 0:
            return min(d.xpos[b][0] - r for b, r in wheels) > beyond
        return max(d.xpos[b][0] + r for b, r in wheels) < beyond

    end = motor.START_S + 4.0 * (abs(beyond) + 0.5) / speed + 3.0
    return model, data, control, past, end


@functools.lru_cache(maxsize=None)
def cross(name, kind, speed, sign, cap=None):
    """What happened - over, held, or gone over backward or forward - with the most the
    nose rose and fell on the way, degrees, when it was decided, s, and the most
    torque a motor gave once moving, N.m."""
    model, data, control, past, end = crossing(name, kind, speed, sign, cap)
    up = down = peak = 0.0
    while data.time < end:
        control(model, data)
        mujoco.mj_step(model, data)
        pitch = pitch_up(data)
        up, down = max(up, pitch), min(down, pitch)
        if data.time > motor.START_S + 0.3:
            peak = max(peak, *map(abs, motor.torques(model, data)))
        if abs(pitch) > GONE_OVER_DEG:
            return "goes over", up, down, data.time, peak
        if past(data):
            return "over", up, down, data.time, peak
    return "held at the " + motor.held_by(model, data), up, down, data.time, peak


# --------------------------------------------------------------- the bumps

def bump_parked(name):
    """A 5 mm bump under one wheel at a time, parked with the brakes on: each drive
    tyre's load on the flat, N, and the least left on one, with the wheel on the bump."""
    parts = parts_of(name)
    flat_model, flat = settled(name, 2.0)
    flat_loads = sim_run.wheel_loads(flat_model, flat)
    worst = (math.inf, None)
    for wheel in sim_run.wheels(flat_model):
        xy = flat.body(wheel).xpos[:2]
        spec = sim_run.spec(parts)
        spec.worldbody.add_geom(name="bump", type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.05, 0.05, BUMP_H / 2.0],
                                pos=[xy[0], xy[1], BUMP_H / 2.0], contype=1, conaffinity=1)
        for j in sim_run.wheel_joints(spec):
            sim_run.lock(spec, j)
        model = spec.compile()
        data = mujoco.MjData(model)
        data.qpos[2] += 0.01        # dropped on from just above, so no wheel starts inside the bump
        mujoco.mj_forward(model, data)
        while data.time < 2.0:
            mujoco.mj_step(model, data)
        loads = sim_run.wheel_loads(model, data)
        worst = min(worst, (min(loads["wheel_L"], loads["wheel_R"]), wheel))
    return (flat_loads["wheel_L"] + flat_loads["wheel_R"]) / 2.0, worst


def bar(name, speed=CRUISE):
    """At speed over a 5 mm bar under the left wheels only, both motors told the
    same speed: how far the heading swings, degrees, and the least load on a drive tyre, N."""
    ahead, _ = reach(name)
    near = ahead + run_up(speed)
    spec = sim_run.spec(parts_of(name))
    spec.worldbody.add_geom(name="bar", type=mujoco.mjtGeom.mjGEOM_BOX, size=[BAR_W / 2.0, 0.30, BUMP_H / 2.0],
                            pos=[near + BAR_W / 2.0, 0.33, BUMP_H / 2.0], rgba=OBSTACLE_RGBA,
                            contype=1, conaffinity=1)
    motor.round_tyres(spec)
    model = spec.compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    wheels = [(model.body(w).id, motor.radius(w)) for w in sim_run.wheels(model)]
    before, least = None, math.inf
    while data.time < 30.0:
        loads = motor.carpet(model, data)
        w = min(speed, P.ACCEL_MS2 * max(0.0, data.time - motor.START_S)) / motor.R
        drive_both(model, data, w, w)
        mujoco.mj_step(model, data)
        leading = max(data.xpos[b][0] + r for b, r in wheels)
        trailing = min(data.xpos[b][0] - r for b, r in wheels)
        if before is None and leading > near - 0.05:
            before = yaw(data)
        if before is not None and trailing < near + BAR_W + 0.05:
            least = min(least, loads["wheel_L"], loads["wheel_R"])
        if trailing > near + BAR_W + 0.3:
            break
    return math.degrees(yaw(data) - before), least


# ------------------------------------------------------------ the turn

def turning(name):
    """Turning on the spot from rest on carpet, about the middle of the drive axle:
    the model, its data, the control, and the base outline's corners in the chassis frame."""
    model = sim_run.spec(parts_of(name)).compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    wheel = TURN_RATE * P.TRACK / 2000.0 / motor.R

    def control(m, d):
        motor.carpet(m, d)
        w = wheel * min(1.0, TURN_ACCEL * d.time / TURN_RATE)
        drive_both(m, d, -w, w)
    pts = np.array([(x / 1000.0, y / 1000.0, 0.0) for x, y in ARRANGEMENTS[name]["outline"]])
    return model, data, control, pts


def swept_paper(name):
    lay_ = ARRANGEMENTS[name]
    return 2.0 * max(math.hypot(x - lay_["axle"], y) for x, y in lay_["outline"])


def band_reach(cx, cy, r, axle):
    """How far from the middle of the drive axle the bumper band's face reaches, mm,
    round a front corner centred at (cx, cy) with the face r from that centre, over
    the BAND_WRAP it wraps."""
    return max(math.hypot(cx + r * math.cos(math.radians(a)) - axle, cy + r * math.sin(math.radians(a)))
               for a in np.linspace(0.0, P.BAND_WRAP, 551))


def turning_circle(name):
    """base-envelope.py's turning circle about the middle of the drive axle, mm:
    what the casters' swing sweeps, as the CAD stands, and with the bumper band
    built to its reserved room, its face BAND_OUT off the skirt across the front
    and BAND_WRAP round each front corner. v3's is the live study's own."""
    lay_ = ARRANGEMENTS[name]
    if name == "v3":
        circle = envelope.turning_circle(envelope.TODAY)
        cx, cy, r = P.corners()[0]
        return circle, max(circle, 2.0 * band_reach(cx, cy, r + P.BAND_OUT, lay_["axle"]))
    deck = swept_paper(name) / 2.0
    pivots = [(P.CASTER_F, P.CASTER_YF)] + ([(P.CASTER_R, P.CASTER_YR)] if name == "v2" else [])
    casters = max(math.hypot(x - lay_["axle"], y) + P.CASTER_SWING for x, y in pivots)
    r, cx, cy = P.SKIRT_R + P.BAND_OUT, P.BASE_XF - P.SKIRT_R, P.BASE_Y - P.SKIRT_R
    band = band_reach(cx, cy, r, lay_["axle"])
    return 2.0 * max(deck, casters), 2.0 * max(deck, casters, band)


def turn(name):
    """The circle the base sweeps, mm across; how far the turn's centre wanders, mm;
    and the most torque a motor gave, N.m."""
    model, data, control, pts = turning(name)
    axle = np.array([ARRANGEMENTS[name]["axle"] / 1000.0, 0.0, 0.0])
    body = data.body("chassis")
    centre = (body.xpos + body.xmat.reshape(3, 3) @ axle)[:2].copy()
    swept = turned = peak = 0.0
    last = yaw(data)
    while turned < TURNS * math.tau and data.time < 30.0:
        control(model, data)
        mujoco.mj_step(model, data)
        now = yaw(data)
        turned += abs((now - last + math.pi) % math.tau - math.pi)
        last = now
        peak = max(peak, *map(abs, motor.torques(model, data)))
        rot = body.xmat.reshape(3, 3)
        swept = max(swept, max(np.linalg.norm((body.xpos + rot @ p)[:2] - centre) for p in pts))
    wander = np.linalg.norm((body.xpos + body.xmat.reshape(3, 3) @ axle)[:2] - centre)
    return 2000.0 * swept, 1000.0 * wander, peak


# ------------------------------------------------------- the ramp and the cap

def ramp_lift(name, rate):
    """Pulling away up a 1:12 ramp at rate: the most the nose lifts off the ramp, degrees."""
    deg = math.degrees(math.atan(stability.RAMP_SLOPE))
    case = dict(speed=CRUISE, ramp=deg)
    model, data = motor.build(case, parts=parts_of(name))
    motor.place(model, data, case)
    normal = np.array([-math.sin(math.radians(deg)), 0.0, math.cos(math.radians(deg))])
    lift = 0.0
    while data.time < motor.START_S + CRUISE / rate + 1.0:
        motor.carpet(model, data)
        w = min(CRUISE, rate * max(0.0, data.time - motor.START_S)) / motor.R
        drive_both(model, data, w, w)
        mujoco.mj_step(model, data)
        if data.time > motor.START_S:
            lift = max(lift, sim_run.angle_between(sim_run.up(data), normal))
    return lift


def cap(name, back=0.0):
    """caster-stability.py's cap for a rear-drive layout: the commanded acceleration that
    holds the backward-tip demand on the steepest ramp 1.5x inside the angle available,
    the drive axle being the edge it tips over; with the CG moved back by back, mm."""
    m, cg_x, cg_z, _ = standing(name)
    reach_mm = cg_x - back - ARRANGEMENTS[name]["axle"]
    return stability.accel_for_demand(math.degrees(math.atan2(reach_mm, cg_z)) / 1.5)


# ------------------------------------------------------------------ report

def row(label, cells, width=26, label_width=34):
    print("  %-*s%s" % (label_width, label, "".join("%-*s" % (width, c) for c in cells)))


def crossing_cell(what, up, down, peak):
    if what.startswith("held"):
        return "%s, %.1f N.m" % (what, peak)
    return "%s, %+.0f/%+.0f°, %.1f N.m" % (what, up, down, peak)


CROSSINGS = [(kind, sign, way) for kind in ("step", "protector") for sign, way in ((+1, "forward"), (-1, "reverse"))]


def report_v2():
    print("Rear drive: two motors at the rear and two casters in front, against v2")
    for name in NAMES:
        print("  %-3s %s" % (name, ARRANGEMENTS[name]["title"]))
    grown = sum(s["m"] for s in parts_of("B")["RearGrowth"]["solids"])
    print("  B's grown rear adds %.2f kg of deck, lid and skirt (estimated from the drawn parts)" % grown)
    print()
    row("", NAMES)
    row("mass", ["%.2f kg" % standing(n)[0] for n in NAMES])
    row("CG X, Z", ["%+.1f, %.1f mm" % standing(n)[1:3] for n in NAMES])
    row("weight on the drive tyres", ["%.0f %%" % (100.0 * standing(n)[3]) for n in NAMES])
    print()

    print("Tilt table, brakes on: the steepest table it stands on, sim (paper)")
    worst = {}
    for direction, label in DIRECTIONS.items():
        cells = []
        for name in NAMES:
            model, data, swivel = tilt.build(False, parts_of(name))
            paper = tilt.paper_angle(model, data, swivel, direction)
            sim = tilt.sim_angle(model, data, swivel, direction, paper)
            worst[name] = min(worst.get(name, (math.inf, "")), (sim, label))
            cells.append("%.1f° (%.1f°)" % (sim, paper))
        row(label + ", casters trailing back", cells)
    model, data, swivel = tilt.build(True)
    paper = tilt.paper_angle(model, data, swivel, 180)
    sim = tilt.sim_angle(model, data, swivel, 180, paper)
    worst["v2"] = min(worst["v2"], (sim, "backward, rear pair swung in"))
    row("backward, rear casters swung in", ["%.1f° (%.1f°)" % (sim, paper), "no rear casters", "no rear casters"])
    row("least", ["%.1f° %s" % worst[n] for n in NAMES])
    print()

    print("A steady push at the head, growing until it tips: sim (paper)")
    least = {}
    for direction, label in DIRECTIONS.items():
        cells = []
        for name in NAMES:
            model, data = push.build(parts=parts_of(name))
            case = dict(heading=direction, swivel=push.TRAILING_BACK, casters="trailing back")
            force, balance = push.paper(model, data, case)
            sim = push.sim_force(model, data, case, balance, force)
            least[name] = min(least.get(name, (math.inf, None)), (sim, direction))
            cells.append("%.1f N (%.1f)" % (sim, force))
        row(label, cells)
    model, data = push.build()
    case = push.CASES["backward-swung"]
    force, balance = push.paper(model, data, case)
    sim = push.sim_force(model, data, case, balance, force)
    row("backward, rear casters swung in", ["%.1f N (%.1f)" % (sim, force), "no rear casters", "no rear casters"])
    worst_case = {"v2": case}
    for name in ("A", "B"):
        worst_case[name] = dict(heading=least[name][1], swivel=push.TRAILING_BACK, casters="trailing back")
    for duration in SHOVES_S:
        cells = []
        for name in NAMES:
            model, data = push.build(parts=parts_of(name))
            force, balance = push.paper(model, data, worst_case[name])
            peak = push.shove_peak(model, data, worst_case[name], balance, duration, 3.0 * force / duration ** 0.5)
            cells.append("%.0f N (%.1f N.s)" % (peak, peak * 2.0 * duration / math.pi))
        row("shove for %.2f s at the least stable" % duration, cells)
    print()

    print("Pulling away and stopping from %.1f m/s (accel-brake.py's runs), with what it does" % CRUISE)
    stops = {}
    for kind, label in (("pull", "pulling away"), ("rev-stop", "stopping in reverse"), ("stop", "stopping")):
        for rate in (P.ACCEL_CAP_MS2, 4.0, None):
            cells = []
            for name in NAMES:
                model, data = drive.build(parts=parts_of(name))
                r = drive.run(model, data, kind, rate)
                if kind == "stop" and rate is None:
                    stops[name] = r
                cells.append(drive.verdict(r).replace(", settles", ""))
            row("%s at %s" % (label, drive.describe(rate).replace(" (the cap)", ", the cap")), cells)
    row("most the tyres stop it at", ["%.2f m/s², in %.0f mm" % (stops[n]["reached"], 1000 * stops[n]["travel"])
                                      for n in NAMES])
    row("stops inside the cliff warning from", ["%.2f m/s" % drive.cliff_speed(stops[n]["reached"]) for n in NAMES])
    row("1:12 ramp, pulling away at the cap", ["nose lifts %.1f°" % ramp_lift(n, P.ACCEL_CAP_MS2) for n in NAMES])
    print("  the cliff warning is accel-brake.py's: %.0f mm ahead of the front casters, %.0f ms latency"
          % (1000 * drive.CLIFF_WARN, 1000 * drive.CLIFF_LATENCY))
    print()

    print("A %.0f mm step and a cable protector (%.0f mm bevels, %.0f mm top), from rest on carpet"
          % (P.STEP_MM, 1000 * BEVEL, 1000 * TOP))
    print("  each cell: what happened, the most the nose rose and fell, the most torque a motor gave")
    runs = [(kind, sign, way, speed) for kind, sign, way in CROSSINGS for speed in (SLOW, CRUISE)]
    for kind, sign, way, speed in runs:
        cells = []
        for name in NAMES:
            what, up, down, _, peak = cross(name, kind, speed, sign)
            cells.append(crossing_cell(what, up, down, peak))
        row("%s, %s, %.1f m/s" % (kind, way, speed), cells, width=38)
    capped = drive_cap()
    print("  B with the driver capped to keep the pack inside 2C, %.2f N.m a motor (pack-architecture.py):"
          % capped)
    for kind, sign, way, speed in runs:
        what, up, down, _, peak = cross("B", kind, speed, sign, capped)
        row("%s, %s, %.1f m/s" % (kind, way, speed), [crossing_cell(what, up, down, peak)], width=38)
    print()

    print("A %.0f mm bump under one wheel" % (1000 * BUMP_H))
    parked = {n: bump_parked(n) for n in NAMES}
    row("parked: each drive tyre on the flat", ["%.0f N" % parked[n][0] for n in NAMES])
    row("least left on one, bump under", ["%.0f N, %s" % parked[n][1] for n in NAMES])
    bars = {n: bar(n) for n in NAMES}
    row("at %.1f m/s, a bar under the left wheels" % CRUISE,
        ["turns %+.1f°, least %.0f N" % bars[n] for n in NAMES])
    print()

    print("Turning on the spot, about the middle of the drive axle")
    row("turning circle, base-envelope.py's", ["%.0f mm" % turning_circle(n)[0] for n in NAMES])
    row("with the bumper band built", ["%.0f mm" % turning_circle(n)[1] for n in NAMES])
    turns = {n: turn(n) for n in NAMES}
    print("  and in the sim, at %.1f rad/s, %d full turns on carpet:" % (TURN_RATE, TURNS))
    row("the base outline sweeps: sim (paper)", ["%.0f mm (%.0f)" % (turns[n][0], swept_paper(n)) for n in NAMES])
    row("the turn's centre wanders", ["%.0f mm" % turns[n][1] for n in NAMES])
    row("most torque from a motor", ["%.1f N.m" % turns[n][2] for n in NAMES])
    print()

    print("The acceleration cap, by caster-stability.py's rule: the backward-tip demand on a 1:12 ramp")
    print("held 1.5x inside the angle available. v2's is params.ACCEL_CAP_MS2, with the CG taken at its")
    print("drive axle, where four casters put it; a rear-drive layout tips back over its drive axle.")
    for name in ("A", "B"):
        m, cg_x, cg_z, _ = standing(name)
        back = cg_x - ARRANGEMENTS[name]["axle"]
        print("  %s: the CG %.1f mm ahead of the axle, %.1f mm up: %.1f° available, cap %.2f m/s² (%.2f with"
              " the CG 10 mm further back)" % (name, back, cg_z, math.degrees(math.atan2(back, cg_z)),
                                               cap(name), cap(name, 10.0)))
        print("     its nose lifts in a free start above %.2f m/s²; with the wheels blocked it takes %.1f N.m,"
              " the motors have %.0f" % (G * back / cg_z, m * G * back / 1000.0, 2 * P.PEAK_TORQUE))
    print("  v2: params.ACCEL_CAP_MS2 = %.2f m/s²" % P.ACCEL_CAP_MS2)
    print()
    print("  ASSUMED: everything sim_model.py, motor-torque.py and accel-brake.py assume; a tyre %.0f mm"
          " inside the outline;" % CLEAR)
    print("  the protector's shape; turning at %.1f rad/s; B's grown rear by the drawn parts' mass per area;"
          % TURN_RATE)
    print("  the motors' mounts moved whole to the new axle, the spine left under the mast")


def report_v3():
    name = "v3"
    speeds = (SLOW, D.CRUISE_CAP_MS, CRUISE)
    line = functools.partial(row, label_width=44)
    print("Rear drive on v3 as drawn: two motors at the rear and two casters in front")
    print("  %s" % ARRANGEMENTS[name]["title"])
    m, cg_x, cg_z, share = standing(name)
    print("  %.2f kg; CG X %+.1f, Z %.1f mm, %.1f mm ahead of the drive axle; %.0f %% of the weight on"
          " the drive tyres" % (m, cg_x, cg_z, cg_x - ARRANGEMENTS[name]["axle"], 100.0 * share))
    print()

    print("A %.0f mm step and a cable protector (%.0f mm bevels, %.0f mm top), from rest on carpet"
          % (P.STEP_MM, 1000 * BEVEL, 1000 * TOP))
    print("  each cell: what happened, the most the nose rose and fell, the most torque a motor gave")
    labels = ["%.2f m/s%s" % (v, ", the cruise cap" if v == D.CRUISE_CAP_MS else "") for v in speeds]
    capped = drive_cap()
    for title, limit in (("the motors at their %.0f N.m peak" % P.PEAK_TORQUE, None),
                         ("the driver capped to keep the pack inside 2C, %.2f N.m a motor (pack-architecture.py)"
                          % capped, capped)):
        print("  %s:" % title)
        line("", labels, width=38)
        for kind, sign, way in CROSSINGS:
            cells = []
            for v in speeds:
                what, up, down, _, peak = cross(name, kind, v, sign, limit)
                cells.append(crossing_cell(what, up, down, peak))
            line("%s, %s" % (kind, way), cells, width=38)
    print()

    print("A %.0f mm bump under one wheel" % (1000 * BUMP_H))
    flat, (least, wheel) = bump_parked(name)
    line("parked: each drive tyre on the flat", ["%.0f N" % flat])
    line("least left on one, bump under", ["%.0f N, %s" % (least, wheel)])
    for v in speeds[1:]:
        line("at %.2f m/s, a bar under the left wheels" % v, ["turns %+.1f°, least %.0f N" % bar(name, v)])
    print()

    print("Turning on the spot, about the middle of the drive axle")
    circle, banded = turning_circle(name)
    line("turning circle, base-envelope.py's", ["%.0f mm" % circle])
    line("with the bumper band built", ["%.0f mm" % banded])
    swept, wander, peak = turn(name)
    print("  and in the sim, at %.1f rad/s, %d full turns on carpet:" % (TURN_RATE, TURNS))
    line("the base outline sweeps: sim (paper)", ["%.0f mm (%.0f)" % (swept, swept_paper(name))])
    line("the turn's centre wanders", ["%.0f mm" % wander])
    line("most torque from a motor", ["%.1f N.m" % peak])
    print()
    print("  ASSUMED: everything sim_model.py and motor-torque.py assume; the protector's shape; turning at"
          " %.1f rad/s" % TURN_RATE)


# ------------------------------------------------------------------ watching

VIEWS = {
    "protector": ("into a 20 mm cable protector at %.1f m/s" % CRUISE, "protector", CRUISE, +1),
    "protector-slow": ("into a 20 mm cable protector at %.1f m/s" % SLOW, "protector", SLOW, +1),
    "reverse": ("backing over a 20 mm cable protector at %.1f m/s" % CRUISE, "protector", CRUISE, -1),
    "turn": ("turning on the spot at %.1f rad/s" % TURN_RATE, None, None, None),
}
if sim_model.LAYOUT == "v3":
    VIEWS["protector-cap"] = ("into a 20 mm cable protector at the %.2f m/s cruise cap" % D.CRUISE_CAP_MS,
                              "protector", D.CRUISE_CAP_MS, +1)


def view(what, name, close_at=None, video=None):
    title, kind, speed, sign = VIEWS[what]
    title = "Layout %s %s" % (name, title)
    if kind is None:
        model, data, control, _ = turning(name)
        close_at = close_at or math.tau / TURN_RATE + 2.0
        axle = (ARRANGEMENTS[name]["axle"] / 1000.0, 0.0, 0.6)
        camera = (axle, 2.6, 120.0, -35.0)
    else:
        model, data, control, _, end = crossing(name, kind, speed, sign)
        if close_at is None:
            close_at = min(end, cross(name, kind, speed, sign)[3] + 2.5)
        camera = ((0.0, 0.0, 0.8), 2.9, 90.0, -5.0, model.body("chassis").id)

    def overlay(d):
        loads = sim_run.wheel_loads(model, d)
        tl, tr = motor.torques(model, d)
        return ("%s\nLayout\nSpeed\nNose pitch\nMotor torque, left / right\nLoad on drive tyres, left / right"
                % title,
                "\n%s\n%.2f m/s\n%+.1f°\n%.1f / %.1f N·m\n%.0f / %.0f N"
                % (ARRANGEMENTS[name]["title"].split(": ", 1)[1], abs(motor.speed(d)), pitch_up(d),
                   tl, tr, loads["wheel_L"], loads["wheel_R"]))

    sim_run.play(model, data, control, overlay, camera=camera, close_at=close_at, video=video)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", choices=sorted(VIEWS), metavar="RUN", help="watch one run")
    ap.add_argument("--arrangement", choices=NAMES, default=NAMES[-1],
                    help="with --view: which arrangement (v2's are v2, A and B)")
    ap.add_argument("--list", action="store_true", help="list the arrangements and the runs")
    ap.add_argument("--video", metavar="FILE", help="with --view: record an .mp4 instead of opening the viewer")
    args = ap.parse_args()
    if args.list:
        for name in NAMES:
            print("%-3s %s" % (name, ARRANGEMENTS[name]["title"]))
        for what, (title, *_rest) in VIEWS.items():
            print("--view %-15s %s" % (what, title))
    elif args.view:
        view(args.view, args.arrangement, video=args.video)
    elif sim_model.LAYOUT == "v2":
        report_v2()
    else:
        report_v3()


if __name__ == "__main__":
    main()
