"""Tilt a table under the parked robot until it tips over, from eight directions.

    python chassis/sim/tilt-table.py                   # every direction, numbers only
    python chassis/sim/tilt-table.py --view 180        # watch it tip backward
    python chassis/sim/tilt-table.py --view side-edge  # v3: over the side edge, casters turned in
    python chassis/sim/tilt-table.py --view 180 --swung --layout v2
    python chassis/sim/tilt-table.py --view 180 --video tip.mp4   # record it instead

Run as a real tilt-table test is: brakes on and a gripping top (mu 1.5), so
the robot tips rather than rolls or slides. A direction is the way it tips:
0 forward, 90 to its left, 180 backward. The casters are pinned as they stand
after driving forward, trailing back. Then the worst state the casters can
stand in:

- v2: --swung turns the rear pair ahead of their stems, as after a reverse -
  the worst case base-envelope.py sizes on.
- v3 has no rear casters; it tips backward over its drive axle, which no
  caster changes. Its casters set the side edge, from a drive tyre to a
  caster, and "side-edge" tips it there with every caster turned in along
  that edge's normal, the state caster-stability.py's all-heading bound takes.

"Paper" answers the same question from geometry: the CG's distance to the edge
of the contact patches along the tilt, over its height. "Sim" is the
steepest table the robot stands on for 4 s, found by halving; each trial
tilts the table smoothly from level, since a robot set down on a tilted table
gets a jolt that tips it early.
"""

import argparse
import importlib.util
import math
import os
import sys

import mujoco
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_model
import sim_run
from sim_model import paths

TABLE_MU = 1.5
RAMP_PEAK_DEG_S = 2.0   # each trial's tilt, smooth from level
HOLD_S = 4.0
TIPPED_DEG = 10.0       # leaning this far off the table, it is going over
SLID_MM = 30.0
RESOLUTION_DEG = 0.05
RAMP_DEG_S = 2.0        # the table's speed in the viewer
AFTER_S = 4.0           # a recording runs on this long after the tip
DIRECTIONS = {0: "forward", 45: "forward-left", 90: "left", 135: "back-left",
              180: "backward", 225: "back-right", 270: "right", 315: "forward-right"}
SIDE_EDGE = "side-edge"


def _load(path):
    """A study by its path: its file name has hyphens, so no import."""
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def side_edge(stability, n=1440):
    """caster-stability.py's all-heading bound at the side edge, on the left:
    its outward normal, degrees, and the CG's margin to it, mm. Between the
    front edge at 0 and the drive axle at 180 its one interior minimum is
    there, each caster's contact one trail in from its pivot along the normal."""
    step = math.pi / n
    v = [stability.bound(i * step) for i in range(n + 1)]
    i = next(k for k in range(1, n) if v[k] <= v[k - 1] and v[k] <= v[k + 1])
    margin, theta = stability.golden_min(stability.bound, (i - 1) * step, (i + 1) * step)
    return math.degrees(theta), margin


# The worst state the casters can stand in, beside the eight directions as
# parked: (direction, rear pair swung, every caster turned to, radians), its
# words, and the study's bound for it, degrees.
if sim_model.LAYOUT == "v2":
    WORST_ROWS = [((180, True, None), "backward", "rear pair swung in")]
    # base-envelope.py's all-heading bound: backward, the rear casters swung in.
    BOUNDS = {(180, True, None): ("base-envelope.py's bound, backward with the rear pair swung in", 32.37)}
else:
    _stability = _load(paths.study("caster-stability.py"))
    _side, _margin = side_edge(_stability)
    SIDE = (_side, False, math.radians(_side))
    WORST_ROWS = [(SIDE, "side edge", "turned in")]
    BOUNDS = {
        (180, False, None): ("caster-stability.py's bound, backward over the drive axle, which no"
                             " caster changes",
                             math.degrees(math.atan2(_stability.backward_margin(), _stability.HEIGHT))),
        SIDE: ("its bound at the side edge, the normal %.1f° round to the left with every caster turned"
               " in along it, the sideways tip base-envelope.py and build-layout-v3.py print" % _side,
               math.degrees(math.atan2(_margin, _stability.HEIGHT))),
    }


def build(swung, parts=None, turned=None):
    """The table and the robot on it, its wheels braked and its casters pinned:
    trailing back, the rear pair turned ahead with swung, or every caster
    turned to roll along `turned` radians, its contact one trail behind."""
    spec = sim_run.spec(parts)
    spec.geom("floor").pos = [0.0, 0.0, -1.6]   # below the table's edge at its steepest
    # MuJoCo's soft friction lets a parked body creep; this pass removes the creep.
    spec.option.noslip_iterations = 20
    table = spec.worldbody.add_body(name="table", mocap=True)
    # Big enough that the robot, once over, lies on it.
    table.add_geom(name="table", type=mujoco.mjtGeom.mjGEOM_BOX, size=[1.6, 1.6, 0.02],
                   pos=[0.0, 0.0, -0.02], friction=[TABLE_MU, 0.005, 0.0001],
                   rgba=[0.62, 0.52, 0.40, 1.0], contype=1, conaffinity=1)
    joints = sim_run.wheel_joints(spec)
    swivel = {j[7:]: math.pi if swung and j[7] == "R" else 0.0 for j in joints if j.startswith("swivel_")}
    if swung and not any(c[0] == "R" for c in swivel):
        raise SystemExit("--swung turns the rear casters, and this layout has none")
    if turned is not None:
        swivel = dict.fromkeys(swivel, turned)
    for j in joints:
        sim_run.lock(spec, j, swivel[j[7:]] if j.startswith("swivel_") else 0.0)
    model = spec.compile()
    return model, mujoco.MjData(model), swivel


def tilt_axis(direction):
    # Turning about z x u lowers the table's +u side.
    a = math.radians(direction)
    return (-math.sin(a), math.cos(a), 0.0)


def set_table(model, data, direction, deg):
    q = sim_run.axis_quat(tilt_axis(direction), deg)
    data.mocap_quat[model.body("table").mocapid[0]] = q
    normal = np.zeros(3)
    mujoco.mju_rotVecQuat(normal, np.array([0.0, 0.0, 1.0]), q)
    return q, normal


def place(model, data, swivel, direction, deg):
    """The robot parked on the table, already tilted; the table pivots under its origin."""
    mujoco.mj_resetData(model, data)
    for c, a in swivel.items():
        data.joint("swivel_" + c).qpos[0] = a
    q, normal = set_table(model, data, direction, deg)
    data.joint("root").qpos[3:7] = q
    mujoco.mj_forward(model, data)
    return normal


def outcome(model, data, swivel, direction, deg):
    place(model, data, swivel, direction, 0.0)
    ramp = max(1.0, 1.5 * deg / RAMP_PEAK_DEG_S)
    start = None
    while data.time < ramp + HOLD_S:
        tau = min(1.0, data.time / ramp)
        _, normal = set_table(model, data, direction, deg * tau * tau * (3.0 - 2.0 * tau))
        mujoco.mj_step(model, data)
        if sim_run.angle_between(sim_run.up(data), normal) > TIPPED_DEG:
            return "tips"
        if start is None and tau >= 1.0:
            start = data.body("chassis").xpos.copy()
    slid = np.linalg.norm(data.body("chassis").xpos - start) * 1000.0
    return "slides" if slid > SLID_MM else "stands"


def sim_angle(model, data, swivel, direction, guess):
    lo, hi = max(0.0, guess - 6.0), guess + 6.0
    if outcome(model, data, swivel, direction, lo) != "stands":
        lo = 0.0
    if outcome(model, data, swivel, direction, hi) != "tips":
        hi = 60.0
    assert outcome(model, data, swivel, direction, hi) == "tips"
    while hi - lo > RESOLUTION_DEG:
        mid = (lo + hi) / 2.0
        result = outcome(model, data, swivel, direction, mid)
        assert result != "slides", "slid at %.1f deg: the table's grip is too low" % mid
        lo, hi = (mid, hi) if result == "stands" else (lo, mid)
    return (lo + hi) / 2.0


def paper_angle(model, data, swivel, direction):
    """Tip angle from where the wheels touch the level table, and the CG."""
    place(model, data, swivel, direction, 0.0)
    while data.time < 1.0:
        mujoco.mj_step(model, data)
    touch = sim_run.wheel_contacts(model, data)
    assert len(touch) == len(sim_run.wheels(model)), "a wheel is off the table: %s" % sorted(touch)
    poly = sim_run.hull([p[:2] for p in touch.values()])
    cg = data.subtree_com[model.body("chassis").id]
    r = sim_run.exit_distance(cg[:2], sim_run.heading(direction), poly)
    return math.degrees(math.atan2(r, cg[2]))


def report():
    print("Tilt table, brakes on: the steepest table the robot stands on")
    print("  tips           casters                paper     sim    sim - paper")
    rows = [((d, False, None), DIRECTIONS[d], "trailing back") for d in DIRECTIONS] + WORST_ROWS
    built = {}
    for (direction, swung, turned), tips, casters in rows:
        if (swung, turned) not in built:
            built[swung, turned] = build(swung, turned=turned)
        model, data, swivel = built[swung, turned]
        paper = paper_angle(model, data, swivel, direction)
        sim = sim_angle(model, data, swivel, direction, paper)
        print("  %-14s %-20s %7.2f° %7.2f°   %+5.2f°" % (tips, casters, paper, sim, sim - paper))
    for words, deg in BOUNDS.values():
        print("  %s: %.2f°" % (words, deg))
    print("  ASSUMED: rigid robot, brakes holding, the table's grip mu %.1f" % TABLE_MU)


def view(direction, swung, close_at=None, video=None, turned=None):
    model, data, swivel = build(swung, turned=turned)
    paper = paper_angle(model, data, swivel, direction)
    if (direction, swung, turned) in BOUNDS:
        paper = BOUNDS[direction, swung, turned][1]     # the study's own figure, where there is one
    sim = sim_angle(model, data, swivel, direction, paper)
    tips = DIRECTIONS[direction] if direction in DIRECTIONS else "over the side edge, casters turned in"
    place(model, data, swivel, direction, 0.0)
    state = {"deg": 0.0, "over": False}

    def control(m, d):
        if not state["over"] and d.time > 1.0:
            state["deg"] = RAMP_DEG_S * (d.time - 1.0)
        _, normal = set_table(m, d, direction, state["deg"])
        if sim_run.angle_between(sim_run.up(d), normal) > TIPPED_DEG:
            state["over"] = True

    def overlay(d):
        status = "TIPPED OVER" if state["over"] else "standing"
        return ("Tilt table - tipping %s\nTable angle\nPaper calculation\nSimulation tip point\nRobot"
                % tips,
                "\n%.1f°\n%.1f°\n%.1f°\n%s" % (state["deg"], paper, sim, status))

    if video and close_at is None:
        close_at = 1.0 + sim / RAMP_DEG_S + AFTER_S
    # Side-on to the tilt, so the table's slope reads as a slope, and aimed a
    # little downhill so the fall stays in the frame.
    lookat = tuple(0.4 * sim_run.heading(direction)) + (0.6,)
    sim_run.play(model, data, control, overlay,
                 camera=(lookat, 4.0, direction + 90.0, -6.0), close_at=close_at,
                 video=video)


def main():
    ap = argparse.ArgumentParser()
    if sim_model.LAYOUT == "v2":
        ap.add_argument("--view", type=int, choices=sorted(DIRECTIONS), help="watch one direction")
    else:
        ap.add_argument("--view", choices=[str(d) for d in sorted(DIRECTIONS)] + [SIDE_EDGE],
                        help="watch one direction, or the side edge with the casters turned in")
    ap.add_argument("--swung", action="store_true", help="rear casters swung in, as after a reverse")
    ap.add_argument("--video", metavar="FILE", help="with --view: record an .mp4 instead of opening the viewer")
    args = ap.parse_args()
    if args.view is None:
        report()
    elif args.view == SIDE_EDGE:
        if args.swung:
            ap.error("--swung turns v2's rear casters; the side edge turns v3's front ones")
        view(SIDE[0], False, video=args.video, turned=SIDE[2])
    else:
        view(int(args.view), args.swung, video=args.video)


if __name__ == "__main__":
    main()
