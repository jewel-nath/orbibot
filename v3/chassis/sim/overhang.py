"""Drive at an overhead edge and keep pushing: what it takes v3 over, and what a tilt-stop must do.

    python chassis/sim/overhang.py                      # every run, numbers only
    python chassis/sim/overhang.py --view desk          # into a desk's edge at the cruise cap, pushing on
    python chassis/sim/overhang.py --view desk-stop     # the same, braked at the latest trigger that saves it
    python chassis/sim/overhang.py --view desk --video desk.mp4   # record it instead
    python chassis/sim/overhang.py --list               # the runs it can show

v3 tips back over its drive axle, so as its nose lifts its tyres keep their
load and their grip (ADR-0031). When something above the lid meets an edge
- a desk, a shelf - and the drive keeps pushing, the edge's push and the
tyres' make a couple that can tip the robot over backward.

The world gains a rigid slab SLAB_T thick, its underside h above the floor,
its front edge square to the path or turned 30 or 60 degrees, gripping the
robot at EDGE_MU. The robot drives at it forward from rest on carpet, as
motor-torque.py drives - its carpet, its speed loop, the design rate up to
speed - at motor-torque.py's slow approach and at the cruise cap, with each
motor at its peak or held to the pack's 2C torque (rear-drive.py's
drive_cap()), and keeps pushing. h runs in H_STEP steps from just above the
lid to the head's top, and for each edge and speed, the motors at their peak,
the ends of each range of h that goes past its balance are found to H_FINE.
What the edge can meet is sim_model.py's contact shapes: the base's box, the
column's boxes, the head's box, and a box round each part that stands proud
of them (sim_model.PROUD). The push that tips it is the edge's mean push over
the first TIP_DEG of pitch: at speed it is the hit.

Going over is tilt-table.py's rule: leaning TIPPED_DEG past its balance. On
the level a round tyre rolls as the robot rocks back, so its contact stays
under the axle and the robot balances when its CG stands over the axle - the
balance lean, read off the model, steeper than the tilt table's tip, where
the braked tyre cannot roll. Its point of no return is that balance: past
it, with nothing holding it, it falls. Pinned is a robot held up by the slab
past its balance, its base wedged under it: it goes over once it is pulled
out, so it counts as going past its balance too.

The head tilts on a slip clutch whose torque, sim_model.TILT_LIMIT_NM, is
ASSUMED: no part is chosen. Every run in which the edge touches the head is
run again with the head locked, and the heights that go past its balance are
given with the head free, locked, and either.

The tilt-stop: the drive pushes until the base's pitch reaches a trigger,
then either brakes, its speed command 0 and its speed loop at the torque
limit, or releases, no torque and the wheels free. For every case that goes
past its balance - each edge and speed, at the coarse heights and the ends of
each range, the motors at their peak, the head free - the latest trigger that
saves it is found by halving among the pitches the push passed through, each
tried from the state saved as the push reached it; on carpet, and again on a
hard floor, no carpet drag and the tyres' grip as accel-brake.py's. Saved is
the most it pitches after the stop staying SAFE_DEG short of its balance:
without that margin the latest trigger closes on the balance itself, where
what happens rests on the contact's noise. Released, the wheels roll free, so
what a release saves rests on the floor's drag. The driver's braking is
modelled only as its speed loop and its torque limit.

The edge's grip moves the latest trigger most, so the search is run again
over GRIPS where the stop binds: at the cruise cap, on each edge and on more
between them (SWEEP_TURNS), at the lowest height that goes past its balance
at EDGE_MU and where the edge's least trigger stands at EDGE_MU
(sweep_heights()); and down to a frictionless edge (LOW_GRIPS) on the edges
it binds on (BIND_TURNS). The binding trigger is the least of all, and the
least from GRIPS[0] up is given too: a grip below it is ASSUMED unusual for
PETG on a painted or laminate edge. There the
outcome is not monotonic in the trigger, so at the binding case every
trigger is tried in turn, and both the latest trigger before the first that
fails and the first after which every one fails are given, with the margin
and without it. The edge's grip is EDGE_MU everywhere else.

A stop leaves the robot at rest leaning on the edge. Braked on carpet at the
latest trigger of the case that binds there at EDGE_MU, and of a desk's, it is
held WATCH_S, then: the least steady pull back at the head that takes it past
its balance; a ramp and a slope, tilted in over RAMP_S; the drive unpowered,
watched UNPOWERED_S; and the drive backing it out.

Where the edge wedges the robot short of going over with the drive pushing
on, each run is held at rest HOLD_S more, and the steady push on every shape
the edge bears on is reported, with the drive tyres' load and what holds the
drive back; on the LiDAR, in its own frame and as a moment about its
adapter's underside, beside what lidar-mount.py sizes the mount for. A wedge
held short of the trigger is one the tilt-stop never sees.
"""

import argparse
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

if sim_model.LAYOUT != "v3":
    raise SystemExit("overhang.py runs on v3: v2 tips back over its rear casters, not its drive axle")


def _load(path):
    """A test or a study by its path: their file names have hyphens, so no import."""
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rear = _load(os.path.join(paths.SIM, "rear-drive.py"))
tilt = _load(os.path.join(paths.SIM, "tilt-table.py"))
mount = _load(paths.study("lidar-mount.py"))
motor = rear.motor

SLAB_T = 0.025          # m, ASSUMED: a desk top's or a shelf's thickness
SLAB_DEEP, SLAB_WIDE = 1.6, 3.0   # m: deep enough to drive the robot under, wide enough to span its path
EDGE_MU = 0.5           # ASSUMED: the edge's grip on the robot's printed shells
GRIPS = (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.8)   # the edge's grip, swept where the stop binds
LOW_GRIPS = (0.0, 0.05, 0.1, 0.15)   # ASSUMED unusual for PETG on a painted or laminate edge: BIND_TURNS only
SLAB_RGBA = [0.62, 0.50, 0.38, 1.0]
TURNS_DEG = (0.0, 30.0, 60.0)
# The edges the stop binds on: the least grips bind it on the edges turned least.
BIND_TURNS = (42.5, 45.0, 47.5, 50.0, 52.5, 55.0, 57.5, 60.0)
SWEEP_TURNS = tuple(sorted(set(TURNS_DEG) | set(BIND_TURNS)))   # the grip sweep's edges
SPEEDS = (motor.SLOW, D.CRUISE_CAP_MS)
H_STEP = 0.050          # m, the coarse sweep
H_FINE = 0.004          # m, the ends of each range that goes past its balance, found to this
DESK_H = 0.715          # m, ADR-0031's desk edge
PUSH_M = 1.2            # m: after first contact it pushes on this far at most, then PUSH_S more
PUSH_S = 1.0
STALL_S = 1.0           # pushing this long with no change in pitch or place: stalled
HOLD_S = 4.0            # a run that stalls short of going over, held on this long for its steady loads
HOLD_EVERY = 10         # its loads read every this many steps
SPIN_MS = 0.01          # m/s: a tyre's rim this much faster than the robot is spinning
WINDOW_S = 0.25         # the held loads' least and most: over windows this long
STIFF_S = 0.010         # s: a stiffer contact than MuJoCo's default, for the loads' sensitivity to it
TRIGGER_DEG = 0.25      # the trigger pitches tried, this far apart
WATCH_S = 4.0           # after a stop
SAFE_DEG = 1.0          # ASSUMED: a stop that lets it pitch within this of its balance has not saved it
REST_S, REST_DEG = 1.0, 0.1    # after a stop, pitching less than this over that time: at rest
STAND_DEG = 2.0         # pitch under this: back on its wheels
TIP_DEG = 2.0           # the push that tips it: its mean over the first this much of pitch
FLOORS = ("carpet", "hard")
REACTIONS = ("brake", "release")
BACK_MS = 0.10          # m/s, ASSUMED: backing out from under the edge after a stop
SLOPE_DEG = 1.0         # ASSUMED: a slope a floor that looks level can have
RAMP_S = 10.0           # a slope brought in over this long, as the robot comes to stand on it
DISTURB_S = 8.0         # each disturbance of the robot at rest, held this long
UNPOWERED_S = 30.0      # the drive unpowered, watched this long
PULL_MAX_N, PULL_STEP_N = 20.0, 0.1   # the pull at the head searched up to, and to
BEAR_N = 1.0            # N: a shape the edge pushes less than this does not bear on it
ARROW_M_PER_N = 0.004
STATE = mujoco.mjtState.mjSTATE_INTEGRATION
NAMES = {"base": "the base", "column": "the column", "column_tube": "the column's bare tube",
         "lidar": "the LiDAR", "d435": "the depth camera", "d435_tongue": "the camera's tongue",
         "d435_screw": "the camera's screw head", "plug_flange": "the top plug's flange",
         "fork_plate": "the tilt fork's plate", "fork_bolts": "the fork bolts' heads", "head": "the head"}
# Drawn round the column's top with no contact shape of their own: behind the camera's tongue and screw.
CAMERA_MOUNT = ("D435Bracket", "D435Pivot_L", "D435Pivot_R")


def shape_of(geom):
    """The shape a contact geom belongs to: the fork's four bolt heads are one."""
    return "fork_bolts" if geom.startswith("fork_bolt_") else geom


PROUD = tuple(dict.fromkeys(shape_of(n) for n in sim_model.PROUD))


@functools.lru_cache(maxsize=None)
def robot():
    """The model standing on the floor: its mass, kg; its CG's lead over the drive axle
    and height above it, and the axle's X, m; its balance lean, degrees; the lid's top, m;
    each shape an edge can meet above the lid, by name - the column's, the head and the
    parts that stand proud of them - as its span in Z and its front X, m, lowest first;
    and the head's half-width, m."""
    model, data = rear.settled("v3")
    cg = data.subtree_com[model.body("chassis").id]
    axle = (data.body("wheel_L").xpos + data.body("wheel_R").xpos) / 2.0
    lead, rise = cg[0] - axle[0], cg[2] - axle[2]

    def span(g):
        x, z, size = data.geom_xpos[g][0], data.geom_xpos[g][2], model.geom_size[g]
        return z - size[2], z + size[2], x + size[0]
    shapes = {}
    for name in ("column", "column_tube", "head") + tuple(sim_model.PROUD):
        z0, z1, x = span(model.geom(name).id)
        was = shapes.get(shape_of(name), (z0, z1, x))
        shapes[shape_of(name)] = (min(z0, was[0]), max(z1, was[1]), max(x, was[2]))
    return dict(mass=float(sum(model.body_mass)), lead=lead, rise=rise, axle_x=axle[0],
                balance=math.degrees(math.atan2(lead, rise)), lid=span(model.geom("base").id)[1],
                shapes=dict(sorted(shapes.items(), key=lambda kv: kv[1][0])),
                head_half_w=float(model.geom_size[model.geom("head").id][1]))


def balance():
    return robot()["balance"]


def gone_over(pitch):
    return pitch > balance() + tilt.TIPPED_DEG


def heights():
    """The coarse sweep, m: every H_STEP from just above the lid to the head's top, and the head's level."""
    r = robot()
    head = r["shapes"]["head"]
    lo, hi = math.floor(r["lid"] / H_STEP) + 1, math.floor(head[1] / H_STEP)
    grid = [round(k * H_STEP, 4) for k in range(lo, hi + 1)]
    mid = (head[0] + head[1]) / 2.0
    return tuple(sorted(grid + ([round(mid, 3)] if min(abs(mid - h) for h in grid) > H_FINE / 2.0 else [])))


def front(h):
    """How far ahead of the chassis origin the shapes reaching the slab at h stand, m."""
    return max(x for z0, z1, x in robot()["shapes"].values() if z0 < h + SLAB_T and z1 > h)


def paper(h, z):
    """The slow push that tips it, N: a push on the shape's front at height z, m, sliding
    down it at EDGE_MU, levered about the drive tyres' contact against the weight."""
    r = robot()
    normal = r["mass"] * sim_run.G * r["lead"] / (z - EDGE_MU * (front(h) - r["axle_x"]))
    return normal * math.hypot(1.0, EDGE_MU)


def build(h, turn, speed, cap=None, head="free", mu=EDGE_MU, stiff=None):
    """The robot at rest, and the slab ahead: its edge crosses the path rear-drive.py's
    run-up ahead of whatever on the robot reaches it, turned turn degrees, gripping at mu,
    its contact's time constant stiff, s, or MuJoCo's default."""
    model = _model(h, turn, speed, cap, head, mu, stiff)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


# A run, its other floor and its trigger searches share one model; each holds its meshes.
@functools.lru_cache(maxsize=4)
def _model(h, turn, speed, cap, head, mu, stiff):
    spec = sim_run.spec()
    near = front(h) + rear.run_up(speed)
    a = math.radians(turn)
    centre = np.array([near, 0.0, h + SLAB_T / 2.0]) + SLAB_DEEP / 2.0 * np.array([math.cos(a), math.sin(a), 0.0])
    # Its priority puts the slab's own grip and contact on every contact with it.
    slab = spec.worldbody.add_geom(name="slab", type=mujoco.mjtGeom.mjGEOM_BOX,
                                   size=[SLAB_DEEP / 2.0, SLAB_WIDE / 2.0, SLAB_T / 2.0], pos=centre,
                                   quat=sim_run.axis_quat((0.0, 0.0, 1.0), turn), rgba=SLAB_RGBA,
                                   contype=1, conaffinity=1, friction=[mu, 0.005, 0.0001], priority=1)
    if stiff is not None:
        slab.solref = [stiff, 1.0]
    if head == "locked":
        sim_run.lock(spec, "head_tilt")
    if cap is not None:
        for actuator in ("drive_L", "drive_R"):
            spec.actuator(actuator).forcerange = [-cap, cap]
    return spec.compile()


def floor_drag(model, data, floor):
    """The carpet's drag on every wheel, motor-torque.py's; a hard floor has none."""
    if floor == "carpet":
        motor.carpet(model, data)


def pushing(speed, floor="carpet"):
    """The floor, then motor-torque.py's speed command: still, then the design rate up to speed, held."""
    def control(model, data):
        floor_drag(model, data, floor)
        w = min(speed, P.ACCEL_MS2 * max(0.0, data.time - motor.START_S)) / motor.R
        rear.drive_both(model, data, w, w)
    return control


def edge(model, data):
    """The slab's push on the robot, N, in the world frame: in all, and on each shape it
    touches, by name; and the shape it touches first and the height there, mm, or None."""
    slab = model.geom("slab").id
    total, f, touch, shapes = np.zeros(3), np.zeros(6), None, {}
    ends = data.contact.geom
    for i in np.flatnonzero((ends[:, 0] == slab) | (ends[:, 1] == slab)):
        c = data.contact[i]
        mujoco.mj_contactForce(model, data, i, f)
        # The contact frame's normal points from geom1 to geom2: the force on geom2 is along it.
        push = c.frame.reshape(3, 3).T @ f[:3] * (1.0 if c.geom2 != slab else -1.0)
        name = shape_of(model.geom(c.geom2 if c.geom1 == slab else c.geom1).name)
        total += push
        shapes[name] = shapes.get(name, 0.0) + push
        if touch is None:
            touch = (name, 1000.0 * c.pos[2])
    return total, shapes, touch


def lidar_load(model, data, about):
    """The slab's push on the LiDAR in the chassis's frame, N, and its moment about a point
    fixed in that frame, m, N.m."""
    slab, lidar = model.geom("slab").id, model.geom("lidar").id
    chassis = data.body("chassis")
    turn = chassis.xmat.reshape(3, 3)
    force, moment, f = np.zeros(3), np.zeros(3), np.zeros(6)
    for i in range(data.ncon):
        c = data.contact[i]
        if {c.geom1, c.geom2} != {slab, lidar}:
            continue
        mujoco.mj_contactForce(model, data, i, f)
        push = turn.T @ (c.frame.reshape(3, 3).T @ f[:3]) * (1.0 if c.geom2 == lidar else -1.0)
        force += push
        moment += np.cross(turn.T @ (c.pos - chassis.xpos) - about, push)
    return force, moment


_RUNS = {}


def drive_in(h, turn, speed, cap=None, floor="carpet", head="free", mu=EDGE_MU, stiff=None, hold=False):
    """One run, pushing on: the time of first contact, s; the shape that meets the edge
    and the height it bears at as the robot starts to tip, mm; the edge's mean push over
    its first TIP_DEG of pitch, N; the most pitch, the pitch at which it last touched the
    edge, and the pitch it came to rest at, degrees; the time from first contact to the
    balance lean, s; what happened - "over", "pinned", "up" or "clear"; every shape the
    edge touched, and the most push on each, N; whether it came to rest pushing on, and
    with hold, such a run held on (held()); and with the motors at their peak and the head
    free, the state just before each step that took the pitch past another TRIGGER_DEG, as
    (pitch, time after first contact, pitch rate in degrees/s, state), for latest()."""
    key = (h, turn, speed, cap, floor, head, mu, stiff)
    run = _RUNS.get(key)
    # A held run is the same run carried on, so it answers for an unheld one too.
    if run is None or (hold and not run["hold"] and run["stalled"]):
        run = _RUNS[key] = _drive_in(h, turn, speed, cap, floor, head, mu, stiff, hold)
    return run


def _drive_in(h, turn, speed, cap, floor, head, mu, stiff, hold):
    keep = cap is None and head == "free"
    model, data = build(h, turn, speed, cap, head, mu, stiff)
    control = pushing(speed, floor)
    pre = np.empty(mujoco.mj_stateSize(model, STATE))
    out = dict(outcome="clear", first=None, part=None, z=None, tip_n=None, most=0.0, last_touch=None,
               rest=None, stalled=False, to_balance=None, snaps=[], touched=set(), peaks={}, hold=hold,
               held=None)
    first = None
    end = motor.START_S + 2.0 * rear.run_up(speed) / speed + 2.0
    last, next_deg, samples, next_sample, pushes = 0.0, TRIGGER_DEG, [], 0.0, []
    while data.time < end:
        control(model, data)
        push, shapes, touch = edge(model, data)
        for name, f in shapes.items():
            out["touched"].add(name)
            out["peaks"][name] = max(out["peaks"].get(name, 0.0), float(np.linalg.norm(f)))
        if keep:
            mujoco.mj_getState(model, data, pre, STATE)
        mujoco.mj_step(model, data)
        pitch = rear.pitch_up(data)
        rate, last = (pitch - last) / model.opt.timestep, pitch
        if first is None:
            if touch is None:
                continue
            first = next_sample = out["first"] = data.time
            out["part"] = touch[0]
            end = first + PUSH_M / speed + PUSH_S
        t = data.time - first
        if touch is not None:
            out["last_touch"] = pitch
        if pitch < TIP_DEG:
            pushes.append(np.linalg.norm(push))
            if touch is not None:
                out["z"] = touch[1]
        out["most"] = max(out["most"], pitch)
        if out["to_balance"] is None and pitch >= balance():
            out["to_balance"] = t
        if keep and pitch >= next_deg:
            out["snaps"].append((pitch, t, rate, pre.copy()))
            next_deg = (math.floor(pitch / TRIGGER_DEG) + 1) * TRIGGER_DEG
        if gone_over(pitch):
            out["outcome"] = "over"
            break
        if data.time >= next_sample:
            next_sample += 0.1
            samples.append((data.time, pitch, data.body("chassis").xpos[:2].copy()))
            then = [s for s in samples if s[0] <= data.time - STALL_S]
            if then and abs(then[-1][1] - pitch) < 0.1 and np.linalg.norm(then[-1][2] - samples[-1][2]) < 0.002:
                out["stalled"] = True
                break
    if first is not None:
        out["tip_n"] = float(np.mean(pushes)) if out["most"] >= TIP_DEG else None
        if out["outcome"] != "over":
            out["rest"] = rear.pitch_up(data)
            out["outcome"] = "pinned" if out["rest"] > balance() else "up"
            if hold and out["stalled"]:
                out["held"] = held(model, data, control)
    return out


def held(model, data, control):
    """A run that stopped short of going over, held on HOLD_S more, pushing: on each shape
    the edge bears on, its steady push, N - the mean over that time - and the least and most
    of its means over each WINDOW_S; on the LiDAR, the push across the lid and down into
    it and its moment about the adapter's underside on the LiDAR's axis, N.m, each as the
    least and most over those windows; the drive tyres' load, N; and what holds the drive
    back: its torque, or the tyres' grip as they spin - left/right where they differ."""
    about = np.array([P.LIDAR_X, 0.0, mount.Z_PUSH - mount.LEVER]) / 1000.0
    rows, steps = [], int(round(HOLD_S / model.opt.timestep))
    for k in range(steps):
        control(model, data)
        if k % HOLD_EVERY == 0:
            _push, shapes, _touch = edge(model, data)
            loads = sim_run.wheel_loads(model, data)
            spins = [abs(data.joint(w).qvel[0] * motor.R - motor.speed(data)) for w in ("wheel_L", "wheel_R")]
            rows.append(dict(shapes=shapes, lidar=lidar_load(model, data, about) if "lidar" in shapes else None,
                             tyres=loads["wheel_L"] + loads["wheel_R"], spins=spins))
        mujoco.mj_step(model, data)
    n = int(round(WINDOW_S / model.opt.timestep / HOLD_EVERY))
    windows = [rows[k:k + n] for k in range(0, len(rows) - n + 1, n)]

    def mean(rs, name):
        return np.mean([r["shapes"].get(name, np.zeros(3)) for r in rs], axis=0)
    shapes = {}
    for name in set(s for r in rows for s in r["shapes"]):
        per = [np.linalg.norm(mean(w, name)) for w in windows]
        shapes[name] = dict(steady=float(np.linalg.norm(mean(rows, name))), lo=min(per), hi=max(per))
    lidar = None
    if any(r["lidar"] is not None for r in rows):
        zero = (np.zeros(3), np.zeros(3))
        f = [np.mean([(r["lidar"] or zero)[0] for r in w], axis=0) for w in windows]
        m = [np.mean([(r["lidar"] or zero)[1] for r in w], axis=0) for w in windows]
        parts = dict(across=[math.hypot(x[0], x[1]) for x in f], down=[-x[2] for x in f],
                     moment=[math.hypot(x[0], x[1]) for x in m])
        lidar = {k: (min(v), max(v)) for k, v in parts.items()}
    words = ["grip" if spin else "torque" for spin in np.mean([r["spins"] for r in rows], axis=0) > SPIN_MS]
    return dict(shapes=shapes, lidar=lidar, tyres=float(np.mean([r["tyres"] for r in rows])),
                limit=words[0] if words[0] == words[1] else "/".join(words))


def past_balance(r):
    return r["outcome"] in ("over", "pinned")


def past(h, turn, speed, head="free", mu=EDGE_MU):
    """Whether the run at h goes past its balance, motors at their peak, with the head free,
    locked, or either. A run whose edge never touches the head is taken as the same locked:
    the clutch carries none of the edge's push there."""
    free = past_balance(drive_in(h, turn, speed, mu=mu))
    if head == "free":
        return free
    touched = "head" in drive_in(h, turn, speed, mu=mu)["touched"]
    locked = past_balance(drive_in(h, turn, speed, head="locked", mu=mu)) if touched else free
    return locked if head == "locked" else free or locked


def react(model, data, snap, how, floor, watch=False, short=SAFE_DEG):
    """From just before the step that reached a trigger: that step, still pushing, then
    a brake or a release. Whether it saves the robot - the most it pitches after stays
    short of its balance by short - with that most pitch, and its pitch when that was
    decided, or with watch WATCH_S on."""
    mujoco.mj_setState(model, data, snap, STATE)
    mujoco.mj_step(model, data)
    ids = [model.actuator(a).id for a in ("drive_L", "drive_R")]
    held_range = model.actuator_forcerange[ids].copy()
    if how == "release":
        model.actuator_forcerange[ids] = 0.0
    start = data.time
    most = pitch = rear.pitch_up(data)
    then = (start, pitch)
    try:
        while data.time < start + WATCH_S:
            floor_drag(model, data, floor)
            rear.drive_both(model, data, 0.0, 0.0)
            mujoco.mj_step(model, data)
            pitch = rear.pitch_up(data)
            most = max(most, pitch)
            if most >= balance() - short and not watch:
                return False, most, pitch
            if data.time >= then[0] + REST_S:
                # At rest short of its balance, with the drive adding nothing: its most is settled.
                if not watch and abs(pitch - then[1]) < REST_DEG:
                    return True, most, pitch
                then = (data.time, pitch)
        return most < balance() - short, most, pitch
    finally:
        model.actuator_forcerange[ids] = held_range


def latest(h, turn, speed, how, floor="carpet", mu=EDGE_MU):
    """The latest trigger from which a brake or a release saves it, motors at their peak,
    head free: (pitch, s after first contact, pitch rate, its most pitch after, the
    trigger's place among the run's), or None if even the first trigger is too late."""
    return _latest(h, turn, speed, how, floor, mu)


@functools.lru_cache(maxsize=None)
def _latest(h, turn, speed, how, floor, mu):
    snaps = drive_in(h, turn, speed, floor=floor, mu=mu)["snaps"]
    model, data = build(h, turn, speed, mu=mu)
    tried = {}
    # A trigger SAFE_DEG short of the balance or later cannot save it; the last one before is tried first.
    top = max((i for i, s in enumerate(snaps) if s[0] < balance() - SAFE_DEG), default=-1)
    lo, hi = -1, top + 1
    if top >= 0:
        tried[top] = react(model, data, snaps[top][3], how, floor)
        lo, hi = (top, hi) if tried[top][0] else (lo, top)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        tried[mid] = react(model, data, snaps[mid][3], how, floor)
        lo, hi = (mid, hi) if tried[mid][0] else (lo, mid)
    if lo < 0:
        return None
    pitch, t, rate, _snap = snaps[lo]
    return pitch, t, rate, tried[lo][1], lo


def scan(h, turn, speed, how, floor, mu):
    """Every trigger the push passed through short of its balance, tried in turn: for
    each, its pitch and the most it pitches after the stop, degrees."""
    snaps = drive_in(h, turn, speed, floor=floor, mu=mu)["snaps"]
    model, data = build(h, turn, speed, mu=mu)
    return [(s[0], react(model, data, s[3], how, floor, short=0.0)[1]) for s in snaps if s[0] < balance()]


def scan_limits(tried, short):
    """From scan(): the latest trigger before the first whose most comes within short of
    the balance, degrees; the first from which every one does; and whether the outcome
    turns only once, between those two. None where there is no such trigger."""
    fails = [most >= balance() - short for _pitch, most in tried]
    first = next((i for i, f in enumerate(fails) if f), len(fails))
    every = next((i for i in range(len(fails)) if all(fails[i:])), len(fails))
    return (tried[first - 1][0] if first > 0 else None, tried[every][0] if every < len(fails) else None,
            first == every)


@functools.lru_cache(maxsize=None)
def at_rest(h, turn, speed):
    """Braked on carpet at the latest trigger that saves it and held WATCH_S: the model,
    its data and its state then, and the most it pitched; None if no trigger saves it."""
    s = latest(h, turn, speed, "brake")
    if s is None:
        return None
    model, data = build(h, turn, speed)
    _saved, most, _left = react(model, data, drive_in(h, turn, speed)["snaps"][s[4]][3], "brake", "carpet",
                                watch=True)
    state = np.empty(mujoco.mj_stateSize(model, STATE))
    mujoco.mj_getState(model, data, state, STATE)
    return model, data, state, most


def disturbed(rest, pull=0.0, slope=0.0, drive="braked", floor="carpet", seconds=DISTURB_S):
    """From the robot at rest after a stop: a steady pull back at the head, N; the floor and
    the edge on it tilted nose-up, degrees, as a tilted gravity brought in over RAMP_S; and
    the drive braked, unpowered, or backing out at BACK_MS; then held seconds more. Whether it
    went past its balance under that gravity, the most it pitched, the time it took to stand
    back on its wheels, s, or None, and its pitch at the end."""
    model, data, state, _most = rest
    mujoco.mj_setState(model, data, state, STATE)
    # The pose read below is derived from the state, so it is computed afresh.
    mujoco.mj_forward(model, data)
    ids = [model.actuator(a).id for a in ("drive_L", "drive_R")]
    held_range, gravity = model.actuator_forcerange[ids].copy(), model.opt.gravity.copy()
    heading = data.body("chassis").xmat.reshape(3, 3)[:, 0].copy()
    back = -np.array([heading[0], heading[1], 0.0]) / math.hypot(heading[0], heading[1])
    head = model.body("head").id
    w = -BACK_MS / motor.R if drive == "back" else 0.0
    ramp = RAMP_S if slope else 0.0
    try:
        if drive == "unpowered":
            model.actuator_forcerange[ids] = 0.0
        if floor == "hard":
            data.qfrc_applied[:] = 0.0
        start, most, stood = data.time, rear.pitch_up(data), None
        while data.time < start + ramp + seconds:
            a = math.radians(slope * (min(1.0, (data.time - start) / ramp) if ramp else 1.0))
            model.opt.gravity[:] = sim_run.G * (math.sin(a) * back - math.cos(a) * np.array([0.0, 0.0, 1.0]))
            floor_drag(model, data, floor)
            rear.drive_both(model, data, w, w)
            data.xfrc_applied[head, :3] = pull * back
            mujoco.mj_step(model, data)
            pitch = rear.pitch_up(data)
            most = max(most, pitch)
            if stood is None and pitch < STAND_DEG:
                stood = data.time - start
            if gone_over(pitch):
                break
        return most > balance() - slope, most, stood, rear.pitch_up(data)
    finally:
        model.actuator_forcerange[ids] = held_range
        model.opt.gravity[:] = gravity
        data.xfrc_applied[:] = 0.0


def least_pull(rest):
    """The least steady pull back at the head, N, to PULL_STEP_N, that takes the robot at
    rest past its balance; None if PULL_MAX_N does not."""
    if not disturbed(rest, pull=PULL_MAX_N)[0]:
        return None
    lo, hi = 0.0, PULL_MAX_N
    while hi - lo > PULL_STEP_N:
        mid = (lo + hi) / 2.0
        lo, hi = (lo, mid) if disturbed(rest, pull=mid)[0] else (mid, hi)
    return hi


@functools.lru_cache(maxsize=None)
def boundaries(turn, speed, head, coarse):
    """Where going past its balance starts and stops along h, motors at their peak, found to
    H_FINE, with the head free, locked or either (past()): a list of (from, to) spans in m,
    each end a height that goes past it."""
    falls = {h: past(h, turn, speed, head) for h in coarse}

    def edge_between(a, b):
        fa = falls[a]
        while b - a > H_FINE:
            mid = round((a + b) / 2.0, 4)
            if past(mid, turn, speed, head) == fa:
                a = mid
            else:
                b = mid
        return a, b
    spans, start = [], None
    for i, h in enumerate(coarse):
        if falls[h] and start is None:
            start = h if i == 0 else edge_between(coarse[i - 1], h)[1]
        if start is not None and (i == len(coarse) - 1 or not falls[coarse[i + 1]]):
            spans.append((start, h if i == len(coarse) - 1 else edge_between(h, coarse[i + 1])[0]))
            start = None
    return spans


@functools.lru_cache(maxsize=None)
def low_end(turn, speed, mu, coarse):
    """The lowest height that goes past its balance, motors at their peak, head free, the
    edge gripping at mu, found to H_FINE as boundaries() finds it, m; None if none does."""
    below = None
    for h in coarse:
        if past(h, turn, speed, mu=mu):
            break
        below = h
    else:
        return None
    if below is None:
        return h
    while h - below > H_FINE:
        mid = round((below + h) / 2.0, 4)
        below, h = (below, mid) if past(mid, turn, speed, mu=mu) else (mid, h)
    return h


def searched(turn, speed, coarse):
    """The heights the trigger search runs at for an edge and a speed: the coarse ones and
    the ends of each range, head free, that go past its balance."""
    ends = [h for span in boundaries(turn, speed, "free", coarse) for h in span]
    return tuple(h for h in sorted(set(coarse) | set(ends)) if past(h, turn, speed))


def sweep_heights(turn, coarse, found):
    """Where the grip sweep runs on an edge, m: the lowest height that goes past its balance
    at EDGE_MU, and the height of the edge's least braking trigger at EDGE_MU, if searched."""
    v = SPEEDS[1]
    k, _s = least(found, turn=turn, v=v, how="brake")
    return tuple(sorted(set(h for h in (low_end(turn, v, EDGE_MU, coarse), k and k[3]) if h is not None)))


def sweep(coarse, found):
    """The grip sweep at the cruise cap, on each edge at sweep_heights() and, at a grip under
    GRIPS[0], at the lowest height that goes past its balance at that grip: latest() wherever
    the run goes past its balance on that floor, as {(grip, edge, speed, h, floor, how): latest()}."""
    v, swept = SPEEDS[1], {}
    for turn in SWEEP_TURNS:
        for mu in (LOW_GRIPS if turn in BIND_TURNS else ()) + GRIPS:
            own = low_end(turn, v, mu, coarse) if mu in LOW_GRIPS else None
            for h in sorted(set(sweep_heights(turn, coarse, found)) | ({own} if own is not None else set())):
                for floor in FLOORS:
                    if past_balance(drive_in(h, turn, v, floor=floor, mu=mu)):
                        for how in REACTIONS:
                            swept[(mu, turn, v, h, floor, how)] = latest(h, turn, v, how, floor, mu)
    return swept


KEYS = ("mu", "turn", "v", "h", "floor", "how")


def least(found, **only):
    """The least trigger among the cases that match, and its case: a case that no trigger
    saves comes first; (None, None) if none match."""
    keys = [k for k in found if all(dict(zip(KEYS, k))[n] == x for n, x in only.items())]
    unsaved = [k for k in keys if found[k] is None]
    if unsaved:
        return unsaved[0], None
    return min(((k, found[k]) for k in keys), key=lambda ks: ks[1][0], default=(None, None))


# ------------------------------------------------------------------ report

def cell(r):
    push = "%.0f N" % r["tip_n"] if r["tip_n"] is not None else "barely tips"
    if r["outcome"] == "over":
        return "OVER %.2f s, %s" % (r["to_balance"], push)
    if r["outcome"] == "clear":
        return "never meets it"
    return "%s %.1f°, %s" % (r["outcome"], r["most"], push)


def stop_cell(s):
    if s is None:
        return "none saves it"
    if s == "-":
        return "-"
    return "%4.1f° %4.2f s %3.0f°/s" % s[:3]


def edge_name(turn):
    return "square to the path" if turn == 0.0 else "turned %g°" % turn


def wedged_up(r):
    """A run held at rest under the edge short of its balance, the drive pushing on."""
    return r["outcome"] == "up" and r["held"] is not None


def where_text(turn, h):
    return "%s edge, h %.0f mm" % ("square" if turn == 0.0 else "%g°-turned" % turn, 1000 * h)


def case_text(turn, h, v, floor=None, mu=None):
    on = "" if floor is None else ", %s" % ("on carpet" if floor == "carpet" else "on a hard floor")
    grip = "" if mu is None else ", the edge gripping at %.2f" % mu
    return "%s, %.2f m/s%s%s" % (where_text(turn, h), v, on, grip)


def spans_text(spans):
    return " and ".join("%.0f to %.0f" % (1000 * a, 1000 * b) for a, b in spans) or "no height"


def report():
    r = robot()
    coarse = heights()
    capped = rear.drive_cap()
    torques = ((None, "peak"), (capped, "capped"))
    shapes = r["shapes"]
    print("Overhang: v3 drives forward from rest on carpet into an edge above it, and keeps pushing")
    print("  the edge: a rigid slab %.0f mm thick, its underside h above the floor, square to the path or turned,"
          % (1000 * SLAB_T))
    print("  gripping the robot at %.1f; carpet, tyres and drive as motor-torque.py's; each motor at its %.0f N.m"
          % (EDGE_MU, P.PEAK_TORQUE))
    print("  peak, or capped to %.2f N.m to keep the pack inside 2C (rear-drive.py's drive_cap())" % capped)
    print("  the robot, standing: %.2f kg, its CG %.1f mm ahead of the drive axle and %.1f mm above it, so on"
          % (r["mass"], 1000 * r["lead"], 1000 * r["rise"]))
    print("  the level it balances on its rear tyres at %.1f° nose-up; %.1f° past that it has gone over"
          " (tilt-table.py's rule)" % (r["balance"], tilt.TIPPED_DEG))
    print("  what an edge can meet, sim_model.py's shapes: the lid's top at Z %.0f, and above it, each with its"
          % (1000 * r["lid"]))
    print("  span in Z and its front X, mm:")
    for n, (z0, z1, x) in shapes.items():
        print("    %-24sZ %s to %.0f, X %.0f" % (NAMES[n], "from the lid" if z0 < r["lid"] else "%.0f" % (1000 * z0),
                                               1000 * z1, 1000 * x))
    print("  h every %.0f mm from just above the lid to the head's top" % (1000 * H_STEP))
    print("  each cell: OVER, with the time from first contact to its balance lean, the point of no return;")
    print("  or it stays up, or is pinned under the slab past its balance, with the most it pitches; and the")
    print("  edge's mean push over its first %.0f° of pitch, as it starts to tip" % TIP_DEG)
    print()

    for turn in TURNS_DEG:
        print("Edge %s" % edge_name(turn))
        heads = ["%.2f m/s, %s" % (v, name) for v in SPEEDS for _cap, name in torques]
        paper_head = " paper " if turn == 0.0 else ""
        print("  h mm   meets, at Z          %s%s" % (paper_head, "".join("%-26s" % c for c in heads)))
        for h in coarse:
            runs = [drive_in(h, turn, v, c, hold=True) for v in SPEEDS for c, _name in torques]
            meets = "/".join(sorted(set(x["part"] for x in runs if x["part"])))
            z = runs[0]["z"]
            tips = "%4.0f N " % paper(h, z / 1000.0) if turn == 0.0 else ""
            print("  %-5.0f  %-20s %s%s" % (1000 * h, "%s %.0f" % (meets, z), tips,
                                          "".join("%-26s" % cell(x) for x in runs)))
        if turn == 0.0:
            print("  paper: the slow push that tips it, sliding down the shape at %.1f, levered about the drive tyres'"
                  % EDGE_MU)
            print("  contact against the weight")
        for v in SPEEDS:
            print("  at %.2f m/s and its peak it goes past its balance for h %s mm"
                  % (v, spans_text(boundaries(turn, v, "either", coarse))))
            print("    head free, %s mm; head locked, %s mm"
                  % (spans_text(boundaries(turn, v, "free", coarse)), spans_text(boundaries(turn, v, "locked",
                                                                                             coarse))))
        print()
    print("  the ranges past its balance are found to %.0f mm, the motors at their peak, with the head free and"
          % (1000 * H_FINE))
    print("  locked - every run in which the edge touched the head run again with its tilt held - and given as")
    print("  the heights either takes past it: the head's slip clutch, %.0f N.m, is ASSUMED, no part chosen"
          % sim_model.TILT_LIMIT_NM)
    print()

    desk = [drive_in(DESK_H, 0.0, v) for v in SPEEDS]
    print("A desk's edge %.0f mm up (ADR-0031's), square, each motor at its peak: %s" % (
        1000 * DESK_H, "; ".join("at %.2f m/s %s" % (v, cell(x)) for v, x in zip(SPEEDS, desk))))
    print("  %s last touches the edge at %s; past that only the drive and its own swing lift it"
          % (NAMES[desk[0]["part"]], " and ".join("%.1f° at %.2f m/s" % (x["last_touch"], v)
                                                              for v, x in zip(SPEEDS, desk))))
    print()

    print("What the tilt-stop must do: the drive pushes until the base's pitch reaches a trigger, then it")
    print("  brakes - speed command 0, its speed loop at the %.0f N.m limit - or releases - no torque, the wheels"
          " free" % P.PEAK_TORQUE)
    print("  the latest trigger that saves it, to %.2f°, for every case that goes past its balance: each edge and"
          % TRIGGER_DEG)
    print("  speed, at the coarse heights and at each range's ends, each motor at its peak, the head free; on")
    print("  carpet, and on a hard floor - no carpet drag, the tyres' grip %.1f as accel-brake.py's - where its"
          % sim_model.TYRE_MU)
    print("  run goes past its balance too; saved, the most it pitches after the stop stays %.1f° short of its"
          % SAFE_DEG)
    print("  %.1f° balance (ASSUMED margin); the edge gripping at %.1f" % (balance(), EDGE_MU))
    print("  each cell: the trigger, the time from first contact to it, and the pitch rate there")
    found = {}
    for turn in TURNS_DEG:
        for v in SPEEDS:
            print("  edge %s, at %.2f m/s" % (edge_name(turn), v))
            print("  h mm   %-21s%-21s%-21s%s" % ("carpet, braked", "carpet, released", "hard floor, braked",
                                                  "hard floor, released"))
            for h in searched(turn, v, coarse):
                cells = []
                for floor in FLOORS:
                    hard_over = floor == "carpet" or past_balance(drive_in(h, turn, v, floor=floor))
                    for how in REACTIONS:
                        s = latest(h, turn, v, how, floor) if hard_over else "-"
                        if s != "-":
                            found[(EDGE_MU, turn, v, h, floor, how)] = s
                        cells.append(stop_cell(s))
                print("  %-5.0f  %-21s%-21s%-21s%s" % (1000 * h, *cells))
    print()

    print("  the least trigger on each edge, and its case (h mm, m/s)")
    print("  %-21s%-21s%-21s%-21s%s" % ("edge", "carpet, braked", "carpet, released", "hard floor, braked",
                                        "hard floor, released"))
    for turn in TURNS_DEG:
        cells = []
        for floor in FLOORS:
            for how in REACTIONS:
                k, s = least(found, turn=turn, floor=floor, how=how)
                cells.append("-" if k is None else "none saves it (%.0f, %.2f)" % (1000 * k[3], k[2]) if s is None
                             else "%4.1f° (%.0f, %.2f)" % (s[0], 1000 * k[3], k[2]))
        print("  %-21s%-21s%-21s%-21s%s" % (edge_name(turn), *cells))
    print()

    swept = sweep(coarse, found)
    grip_report(found, swept, coarse)
    found.update(swept)
    usual = {k: x for k, x in found.items() if k[0] >= GRIPS[0]}
    scopes = (("over every grip swept, down to %.2f" % min(LOW_GRIPS + GRIPS), found),
              ("from a %.2f grip up - below it the grip is ASSUMED unusual for PETG on a painted or laminate"
               " edge" % GRIPS[0], usual))
    binding = {}
    for how, label in zip(REACTIONS, ("a braking stop", "a release")):
        for scope, pool in scopes:
            k, s = least(pool, how=how)
            print("  %s:" % scope)
            if k is None:
                print("  no case goes past its balance")
                continue
            if s is None:
                print("  %s saves it from no trigger (%s)" % (label, case_text(k[1], k[3], k[2], k[4], k[0])))
                continue
            binding.setdefault(how, []).append(s[0])
            binding_lines(pool, how, label, k, s, pool is found)
    print("  a pitch limit and a reaction time computed on the model, with the edge's and the tyres' grip")
    print("  ASSUMED: not a safe speed, and not from any sensor's frame rate. The driver's braking is its")
    print("  speed loop and its torque limit only; its real braking behaviour is not modelled")
    print()

    if "brake" in binding:
        wedge_report(coarse, torques, binding["brake"])
    lidar_report(coarse)
    k, s = least(found, how="brake", floor="carpet", mu=EDGE_MU)
    rest_report(k if s is not None else None)

    print("  ASSUMED: everything sim_model.py and motor-torque.py assume; the slab rigid, %.0f mm thick and"
          % (1000 * SLAB_T))
    print("  gripping at %.1f, and from %.2f to %.2f where the stop binds; the head's slip clutch at %.0f N.m, no"
          % (EDGE_MU, LOW_GRIPS[0], GRIPS[-1], sim_model.TILT_LIMIT_NM))
    print("  part chosen; the carpet's drag, on which a release rests, and a hard floor as none; a stop saved")
    print("  only %.1f° short of its balance; contact only with the model's shapes - the base's box, the" % SAFE_DEG)
    print("  column's two, the head's, and the boxes round the parts that stand proud of them, each from its")
    print("  parts' bounding box in the CAD dump: %s," % ", ".join(NAMES[n] for n in PROUD[:3]))
    print("  %s" % ", ".join(NAMES[n] for n in PROUD[3:]))
    parts = sim_model.dump()
    corner = math.sqrt(2.0) - 1.0
    heads = [sim_model.box(parts, n) for n in ("fork_bolt_1", "d435_screw")]
    print("  the boxes square off round parts: the LiDAR's head, its front corners %.1f mm out; the mast cover's"
          % (P.LIDAR_HEAD_R * corner))
    print("  rounded corners, %.1f mm out; the fork bolts' heads and the camera's screw head, up to %.1f mm"
          % (P.MAST_COVER_R * corner, max(hi[0] - lo[0] for lo, hi in heads) / 2.0 * corner))
    mount_x = max(parts[n]["bbox"][3] for n in CAMERA_MOUNT)
    tongue = sim_model.box(parts, "d435_tongue")
    fork = parts["TiltFork"]["bbox"]
    print("  not covered: the parts drawn with no shape of their own - the depth camera's bracket and pivots,")
    print("  out to X %.1f behind its tongue's %.1f; the fork's arms beside the head, out to Y %.1f against the"
          % (mount_x, tongue[1][0], fork[4]))
    print("  head's %.1f; the trigger search with the drive capped or the head locked; a desk that gives, or"
          % (1000 * r["head_half_w"]))
    print("  one with a modesty panel or a drawer below its top")


def binding_lines(pool, how, label, k, s, every):
    """The binding case of a stop among pool: its trigger, time and rate, its case, the
    soonest, how the least moves with the grip, and every trigger tried at that case."""
    print("  %s must act by %.1f° of base pitch, %.2f s after first contact, pitching %.0f°/s"
          % (label, s[0], s[1], s[2]))
    print("    (%s)" % case_text(k[1], k[3], k[2], k[4], k[0]))
    beside = [(t, least(pool, how=how, mu=k[0], turn=t)) for t in SWEEP_TURNS
              if 0.0 < abs(t - k[1]) <= max(b - a for a, b in zip(BIND_TURNS, BIND_TURNS[1:]))]
    if beside:
        print("    at that grip, on the edges beside it: %s" % ", ".join(
            "turned %g°, %s" % (t, "none goes past its balance" if j is None else "none saves it" if x is None
                                else "%.1f°" % x[0]) for t, (j, x) in beside))
    if every:
        print("    %s" % grip_trend(pool, how))
    soonest = min(((j, pool[j]) for j in pool if j[5] == how and pool[j] is not None), key=lambda js: js[1][1])
    if soonest[0] != k:
        j, q = soonest
        print("    soonest, %.2f s after first contact, by %.1f°, pitching %.0f°/s" % (q[1], q[0], q[2]))
        print("    (%s)" % case_text(j[1], j[3], j[2], j[4], j[0]))
    k5, s5 = least(pool, how=how, mu=EDGE_MU)
    if not every and s5 is not None and k5 != k:
        print("    with the edge gripping at its ASSUMED %.1f, by %.1f° (%s)"
              % (EDGE_MU, s5[0], case_text(k5[1], k5[3], k5[2], k5[4])))
    tried = scan(k[3], k[1], k[2], how, k[4], k[0])
    saved, fails, once = scan_limits(tried, SAFE_DEG)
    held_up, over, once_over = scan_limits(tried, 0.0)
    print("    tried trigger by trigger at the binding case, %.2f° apart, rather than halved:" % TRIGGER_DEG)
    print("    with the ASSUMED %.1f° margin, every trigger to %s saves it, and every one from %s fails%s;"
          % (SAFE_DEG, deg(saved), deg(fails), "" if once else ", some between"))
    print("    past its balance, none to %s takes it there, and every one from %s does%s"
          % (deg(held_up), deg(over), "" if once_over else "; between, some do and some do not"))
    if how == "release":
        kc, sc = least(pool, how=how, floor="carpet")
        kh, sh = least(pool, how=how, floor="hard")
        if sc is not None and sh is not None:
            print("    on carpet by %.1f° (%s);" % (sc[0], case_text(kc[1], kc[3], kc[2], mu=kc[0])))
            print("    on a hard floor by %.1f° (%s):" % (sh[0], case_text(kh[1], kh[3], kh[2], mu=kh[0])))
            print("    released, the wheels roll free, so a release rests on the floor's drag - on carpet,")
            print("    motor-torque.py's ASSUMED drag")


def grip_trend(pool, how):
    """How the least trigger moves as the edge's grip falls to the least swept, and whether it
    has levelled off there: its two least grips within TRIGGER_DEG, the search's step."""
    per = [(mu, least(pool, mu=mu, how=how)[1]) for mu in LOW_GRIPS + GRIPS[:2]]
    text = "the least at each grip: %s" % ", ".join("%.2f %s" % (mu, "-" if x is None else "%.1f°" % x[0])
                                                    for mu, x in per)
    per = [(mu, x[0]) for mu, x in per if x is not None]
    lowest = min(per, key=lambda m: m[1])
    if per[0][0] != LOW_GRIPS[0]:
        text += "; under %.2f no run on these edges goes past its balance" % per[0][0]
    if lowest[0] != per[0][0]:
        return text + "; least at %.2f, rising again below it" % lowest[0]
    if len(per) > 1 and abs(per[0][1] - per[1][1]) <= TRIGGER_DEG:
        return text + "; levelled off, its two least grips within %.2f°, the search's step" % TRIGGER_DEG
    return text + "; still falling at %.2f%s" % (per[0][0], ", a frictionless edge" if per[0][0] == 0.0 else "")


def deg(x):
    return "-" if x is None else "%.2f°" % x


def grip_report(found, swept, coarse):
    """The grip sweep: the least trigger at each grip, beside how its edges and heights were chosen."""
    cap, slow = SPEEDS[1], SPEEDS[0]
    lows = [low_end(turn, cap, EDGE_MU, coarse) for turn in TURNS_DEG]
    at = [least(found, turn=turn, how="brake", v=cap)[0] for turn in TURNS_DEG]
    print("The edge's grip, ASSUMED %.1f, swept from %.2f to %.2f where the stop binds, and down to %.2f on"
          % (EDGE_MU, GRIPS[0], GRIPS[-1], LOW_GRIPS[0]))
    print("  the edges turned %g° to %g°: at the %.2f m/s cruise cap, on each edge above and turned %s, at"
          % (BIND_TURNS[0], BIND_TURNS[-1], cap, ", ".join("%g°" % t for t in SWEEP_TURNS if t not in TURNS_DEG)))
    print("  the lowest height that goes past its balance - at a grip under %.2f, at that grip's own lowest too -"
          % GRIPS[0])
    print("  at %.1f and where the edge's least braking trigger stands at %.1f, wherever it goes past at that"
          % (EDGE_MU, EDGE_MU))
    print("  grip too, h mm: %s" % "; ".join("%g°, %s" % (t, " and ".join("%.0f" % (1000 * h) for h in
                                                                         sweep_heights(t, coarse, found)))
                                          for t in SWEEP_TURNS))
    _k, ss = least(found, how="brake", v=slow)
    _k, sc = least(found, how="brake", v=cap)
    if ss is not None and sc is not None:
        print("  at %.1f the slow approach's least braking trigger is %.1f°, the cap's %.1f°, and each edge's"
              " least at" % (EDGE_MU, ss[0], sc[0]))
        print("  the cap stands at h %s mm, against the low end of its range, %s mm"
              % (", ".join("-" if k is None else "%.0f" % (1000 * k[3]) for k in at),
                 ", ".join("-" if x is None else "%.0f" % (1000 * x) for x in lows)))
    print("  each cell: the least of the latest triggers that save it over those edges and heights, its edge")
    print("  and h, mm; - where no run there goes past its balance")
    print("  grip   %-21s%-21s%-21s%s" % ("carpet, braked", "carpet, released", "hard floor, braked",
                                          "hard floor, released"))
    for mu in LOW_GRIPS + GRIPS:
        cells = []
        for floor in FLOORS:
            for how in REACTIONS:
                k, s = least(swept, mu=mu, floor=floor, how=how)
                cells.append("-" if k is None else "none saves it (%g°, %.0f)" % (k[1], 1000 * k[3]) if s is None
                             else "%4.1f° (%g°, %.0f)" % (s[0], k[1], 1000 * k[3]))
        print("  %-5.2f  %-21s%-21s%-21s%s" % (mu, *cells))
    print()


def wedge_report(coarse, torques, triggers):
    """Every coarse run the edge wedges short of going over, the drive pushing on; those held
    short of the braking triggers, the least over every grip and from GRIPS[0] up."""
    least_all, trigger = min(triggers), max(triggers)
    heads = ["%.2f m/s, %s" % (v, name) for v in SPEEDS for _cap, name in torques]
    print("Where an edge wedges it, the drive pushing on: each run above that stays up, held at rest %.0f s more"
          % HOLD_S)
    print("  each cell, for each shape the edge bears on, its steady push, N, the mean over that time; then the")
    print("  drive tyres' load, N, what holds the drive back - its torque, at the limit, or the tyres' grip, as")
    print("  they spin (left/right where they differ) - and the base's pitch")
    print("  %-20s %-6s %-24s%s" % ("edge", "h mm", "pushes on", "".join("%-26s" % c for c in heads)))
    order = list(NAMES)
    wedged, stiffest = [], None
    cases = [(v, c) for v in SPEEDS for c, _name in torques]
    for turn in TURNS_DEG:
        for h in coarse:
            runs = [drive_in(h, turn, v, c, hold=True) for v, c in cases]
            up = [x for x in runs if wedged_up(x)]
            if not up:
                continue
            names = [n for n in order if any(x["held"]["shapes"].get(n, {}).get("steady", 0.0) >= BEAR_N for x in up)]
            for i, n in enumerate(names):
                cells = []
                for (v, c), x in zip(cases, runs):
                    got = x["held"]["shapes"].get(n) if wedged_up(x) else None
                    cells.append("-" if got is None else "%.0f N" % got["steady"])
                    if got is not None and (stiffest is None or got["steady"] > stiffest[0]):
                        stiffest = (got["steady"], n, turn, h, v, c, x["held"]["tyres"])
                print("  %-20s %-6s %-24s%s" % (edge_name(turn) if i == 0 else "", "%.0f" % (1000 * h) if i == 0
                                                else "", NAMES[n], "".join("%-26s" % c for c in cells)))
            cells = []
            for (v, c), x in zip(cases, runs):
                if wedged_up(x):
                    cells.append("%.0f N, %s, %.1f°" % (x["held"]["tyres"], x["held"]["limit"], x["rest"]))
                    if x["most"] < trigger:
                        push, name = max((got["steady"], n) for n, got in x["held"]["shapes"].items())
                        wedged.append((push, turn, h, v, c, name, x["most"]))
                else:
                    cells.append("OVER" if x["outcome"] == "over" else "%s %.1f°" % (x["outcome"], x["most"])
                                 if x["outcome"] == "pinned" else "never meets it" if x["outcome"] == "clear"
                                 else "not held, %.1f°" % x["most"])
            print("  %-20s %-6s %-24s%s" % ("" if names else edge_name(turn), "" if names else "%.0f" % (1000 * h),
                                            "the drive tyres", "".join("%-26s" % c for c in cells)))
    print("  the steady push is what the drive puts through the part for as long as it pushes: neither the")
    print("  driver's overload timing nor a stall detection is modelled")
    if stiffest is not None:
        n_, name, turn, h, v, c, tyres = stiffest
        stiff = drive_in(h, turn, v, c, stiff=STIFF_S, hold=True)
        again = stiff["held"]["shapes"].get(name) if wedged_up(stiff) else None
        print("  the stiffest: %s, %s, at %.2f m/s, the motors at %s:"
              % (NAMES[name], where_text(turn, h), v, "their peak" if c is None else "the cap"))
        print("  %.0f N, the drive tyres carrying %.0f N; at a %.0f ms contact, against MuJoCo's default %.0f ms, %s"
              % (n_, tyres, 1000 * STIFF_S, 1000 * slab_time_constant(),
                 "%.0f N" % again["steady"] if again is not None else cell(stiff)))
    if wedged:
        print("  held short of the %.1f° braking trigger, from a %.2f grip up, so a tilt-stop set there never acts:"
              % (trigger, GRIPS[0]))
        print("  each such edge and h, its run with the stiffest steady push, the most it pitches - marked * where")
        print("  that is short of the %.1f° trigger over every grip too - and its push at MuJoCo's default contact"
              % least_all)
        print("  and at a %.0f ms one" % (1000 * STIFF_S))
        for t in TURNS_DEG:
            for h in sorted(set(w[2] for w in wedged if w[1] == t)):
                push, _t, _h, v, c, name, most = max((w for w in wedged if w[1] == t and w[2] == h),
                                                     key=lambda w: w[0])
                again = drive_in(h, t, v, c, stiff=STIFF_S, hold=True)
                got = again["held"]["shapes"].get(name) if wedged_up(again) else None
                print("    %-20s %-6.0f %-24s%-22s%-8s%.0f N, %s" % (
                    edge_name(t), 1000 * h, NAMES[name], "%.2f m/s, %s" % (v, "peak" if c is None else "capped"),
                    "%.1f°%s" % (most, "*" if most < least_all else ""), push,
                    "%.0f N" % got["steady"] if got is not None else cell(again)))
        print("  where the stiffer contact moves it, the push is locked in by friction and the contact sets it as")
        print("  much as the drive does")
    print()


@functools.lru_cache(maxsize=None)
def slab_time_constant():
    """MuJoCo's default contact time constant, s, as the slab takes it."""
    model, _data = build(DESK_H, 0.0, SPEEDS[0])
    return float(model.geom_solref[model.geom("slab").id][0])


def lidar_report(coarse):
    """The steady push on the LiDAR where an edge wedges on it, and the hit as it meets it."""
    rows = []
    for turn in TURNS_DEG:
        for h in coarse:
            runs = [drive_in(h, turn, v, hold=True) for v in SPEEDS]
            if any(wedged_up(x) and x["held"]["lidar"] is not None for x in runs):
                rows.append((turn, h, runs))
    if not rows:
        return
    print("The LiDAR, where an edge wedges on it, each motor at its peak, in its own frame, the robot's: the")
    print("  steady push on it, with the least and most of its means over each %.2f s of the %.0f s held; the push"
          % (WINDOW_S, HOLD_S))
    print("  across the lid and down into it, and its moment about the adapter's underside on the LiDAR's axis")
    print("  (X %.0f, Z %.0f), each as that least and most" % (P.LIDAR_X, mount.Z_PUSH - mount.LEVER))
    print("  %-20s %-6s %-10s%-20s%-14s%-14s%s" % ("edge", "h mm", "speed", "steady push", "across", "down",
                                                   "moment"))
    for turn, h, runs in rows:
        for i, (v, x) in enumerate(zip(SPEEDS, runs)):
            q = x["held"]["lidar"] if wedged_up(x) else None
            s = x["held"]["shapes"].get("lidar") if q is not None else None
            cells = (["%.0f N (%.0f-%.0f)" % (s["steady"], s["lo"], s["hi"])]
                     + ["%.0f-%.0f N" % q[k] for k in ("across", "down")] + ["%.1f-%.1f N.m" % q["moment"]]
                     if s is not None else [cell(x) if x["outcome"] != "up" else "not held"])
            print("  %-20s %-6s %-10s%-20s%s" % (edge_name(turn) if i == 0 else "", "%.0f" % (1000 * h) if i == 0
                                               else "", "%.2f m/s" % v, cells[0],
                                               "".join("%-14s" % c for c in cells[1:])))
    print("  lidar-mount.py sizes the mount for %.0f N across it at Z %.1f, %.1f N.m about the adapter's underside"
          % (mount.PUSH, mount.Z_PUSH, mount.PUSH * mount.LEVER / 1000.0))
    print("  the ranges show how each moves as the contact settles: the split across and down, and the moment")
    print("  it sets, more than the total")
    hits, caps = [], (None, rear.drive_cap())
    for v in SPEEDS:
        hits.append(max(((drive_in(h, turn, v, c, hold=True)["peaks"].get("lidar", 0.0), turn, h, c)
                         for turn in TURNS_DEG for h in coarse for c in caps), key=lambda hit: hit[0]))
    m = robot()["mass"]
    print("  the most push on it in any run, its impact, is one this model cannot size:")
    print("  %s, where the robot brings %s (½mv²)"
          % (" and ".join("%.0f N at %.2f m/s" % (hit[0], v) for hit, v in zip(hits, SPEEDS)),
             " and ".join("%.2f J" % (0.5 * m * v * v) for v in SPEEDS)))
    peak, turn, h, c = hits[-1]
    stiff = drive_in(h, turn, SPEEDS[-1], c, stiff=STIFF_S)
    print("  at a %.0f ms contact against MuJoCo's default %.0f ms, the %.2f m/s one (%s) is %.0f N"
          % (1000 * STIFF_S, 1000 * slab_time_constant(), SPEEDS[-1], where_text(turn, h),
             stiff["peaks"].get("lidar", 0.0)))
    print("  against %.0f N" % peak)
    print()


def rest_report(binding):
    """A saved robot at rest: the binding braked case's on carpet at EDGE_MU, and the desk's."""
    cases = []
    if binding is not None:
        _mu, turn, v, h, _floor, _how = binding
        cases.append(("the binding case", (h, turn, v)))
    cases.append(("the desk", (DESK_H, 0.0, SPEEDS[1])))
    rests = [(label, at_rest(*c), c) for label, c in cases]
    rests = [(label, rest, c) for label, rest, c in rests if rest is not None]
    if not rests:
        return
    print("A saved robot at rest, the edge gripping at %.1f: braked on carpet at the latest trigger that saves it,"
          % EDGE_MU)
    print("  held %.0f s, then under each of these, the drive braked unless said: a pull held %.0f s; the floor"
          % (WATCH_S, DISTURB_S))
    print("  tilted in over %.0f s, then held %.0f s; the drive unpowered, watched %.0f s; backing out, %.0f s"
          % (RAMP_S, DISTURB_S, UNPOWERED_S, DISTURB_S))
    for label, _rest, (h, turn, v) in rests:
        print("  %s%s: %s" % (label, ", the one that binds a braked stop on carpet at that grip"
                              if label == "the binding case" else "", case_text(turn, h, v)))
    print("  %-42s%s" % ("", "".join("%-30s" % label for label, _r, _c in rests)))

    def row(label, values):
        print("  %-42s%s" % (label, "".join("%-30s" % x for x in values)))

    def leans(rest):
        model, data, state, _most = rest
        mujoco.mj_setState(model, data, state, STATE)
        mujoco.mj_forward(model, data)
        return rear.pitch_up(data)

    def fate(result, slope=0.0, watched=False):
        went, most, stood, end = result
        if went:
            return "past its balance"
        if stood is not None:
            return "on its wheels in %.1f s" % stood
        if watched:
            return "holds, at %.1f° after %.0f s" % (end, UNPOWERED_S)
        return "holds, %.1f° in hand" % (balance() - slope - most) if slope else "holds"

    ramp = math.degrees(math.atan(motor.stability.RAMP_SLOPE))
    climb = "the 1:%.0f ramp" % (1.0 / motor.stability.RAMP_SLOPE)
    slope = "a %.0f° slope" % SLOPE_DEG
    tries = (("facing up %s (%.1f°)" % (climb, ramp), climb, dict(slope=ramp)),
             ("facing up %s" % slope, slope, dict(slope=SLOPE_DEG)),
             ("unpowered on carpet", None, dict(drive="unpowered", seconds=UNPOWERED_S)),
             ("unpowered on a hard floor", None, dict(drive="unpowered", floor="hard", seconds=UNPOWERED_S)),
             ("backing out at %.2f m/s" % BACK_MS, None, dict(drive="back")))
    row("its most pitch after the stop", ["%.1f°" % rest[3] for _l, rest, _c in rests])
    row("leaning, at rest", ["%.1f°, %.1f° short" % (leans(rest), balance() - leans(rest)) for _l, rest, _c in rests])
    pulls = [least_pull(rest) for _l, rest, _c in rests]
    row("the least steady pull back at the head", ["over %.0f N" % PULL_MAX_N if p is None else "%.1f N" % p
                                                  for p in pulls])
    results = [[disturbed(rest, **kw) for _l, rest, _c in rests] for _label, _short, kw in tries]
    for (label, _short, kw), got in zip(tries, results):
        row(label, [fate(x, kw.get("slope", 0.0), "seconds" in kw) for x in got])
    print("  the stop keeps its ASSUMED %.1f° margin on the most it pitches; at rest it has only the reserve"
          % SAFE_DEG)
    overs = []
    for i, (label, _rest, _c) in enumerate(rests):
        over = (["a %.1f N pull at the head" % pulls[i]] if pulls[i] is not None else [])
        over += [short for (_label, short, kw), got in zip(tries, results) if "drive" not in kw and got[i][0]]
        overs.append((label, over))
    backs = results[-1]
    if any(over for _label, over in overs):
        print("  above: the stop alone does not hold it - what takes it past its balance:")
        for label, over in overs:
            print("    %s: %s" % (label, ", ".join(over) or "none of these"))
    else:
        print("  above: the stop alone holds it against all of these")
    print("  backing out at %.2f m/s %s" % (BACK_MS, "stands it up" if all(b[2] is not None and not b[0]
                                                                         for b in backs) else "does not stand it up"))
    print()


# ------------------------------------------------------------------ watching

DESK = "into a desk's edge %.0f mm up at the %.2f m/s cruise cap" % (1000 * DESK_H, SPEEDS[1])
VIEWS = {"desk": DESK + ", pushing on", "desk-stop": DESK + ", braked at the latest trigger that saves it"}


def view(what, close_at=None, video=None):
    speed = SPEEDS[1]
    run = drive_in(DESK_H, 0.0, speed)
    trigger = latest(DESK_H, 0.0, speed, "brake") if what == "desk-stop" else None
    model, data = build(DESK_H, 0.0, speed)
    control = pushing(speed)
    state = dict(braking=False, most=0.0, over=False)

    def step(m, d):
        pitch = rear.pitch_up(d)
        state["braking"] |= trigger is not None and pitch >= trigger[0]
        state["over"] |= gone_over(pitch)
        state["most"] = max(state["most"], pitch)
        if state["braking"]:
            motor.carpet(m, d)
            rear.drive_both(m, d, 0.0, 0.0)
        else:
            control(m, d)

    def overlay(d):
        push, _shapes, _touch = edge(model, d)
        tl, tr = motor.torques(model, d)
        drive = ("braked at %.1f°" % trigger[0] if state["braking"] else
                 "pushing, to brake at %.1f°" % trigger[0]) if trigger else "pushing on"
        return ("Layout v3 %s\nEdge\nSpeed\nDrive\nBase pitch, now / most\nBalance lean\nPush at the edge\n"
                "Motor torque, left / right\nRobot" % VIEWS[what],
                "\n%.0f mm up, square to the path\n%.2f m/s\n%s\n%+.1f° / %.1f°\n%.1f°\n%.0f N\n%.1f / %.1f N·m\n%s"
                % (1000 * DESK_H, abs(motor.speed(d)), drive, rear.pitch_up(d), state["most"], balance(),
                   np.linalg.norm(push), tl, tr, "GONE OVER" if state["over"] else "standing"))

    def decorate(scn, d):
        push, _shapes, touch = edge(model, d)
        if touch is not None and np.linalg.norm(push) > 1.0:
            slab = model.geom("slab").id
            at = next(c.pos.copy() for c in d.contact[:d.ncon] if slab in (c.geom1, c.geom2))
            sim_run.arrow(scn, at - push * ARROW_M_PER_N, at)

    if close_at is None:
        after = trigger[1] if trigger else (run["to_balance"] or 0.0)
        close_at = motor.START_S + 2.0 * rear.run_up(speed) / speed + after + WATCH_S
    # Side-on, following the robot.
    sim_run.play(model, data, step, overlay,
                 camera=((0.0, 0.0, 0.7), 3.4, 90.0, -5.0, model.body("chassis").id),
                 close_at=close_at, decorate=decorate, video=video)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", choices=sorted(VIEWS), metavar="RUN", help="watch one run")
    ap.add_argument("--list", action="store_true", help="list the runs it can show")
    ap.add_argument("--video", metavar="FILE", help="with --view: record an .mp4 instead of opening the viewer")
    args = ap.parse_args()
    if args.list:
        for what, title in VIEWS.items():
            print("--view %-10s %s" % (what, title))
    elif args.view:
        view(args.view, video=args.video)
    else:
        report()


if __name__ == "__main__":
    main()
