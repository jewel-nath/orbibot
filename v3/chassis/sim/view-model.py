"""Open the robot in MuJoCo's viewer, after checking it weighs and stands as the CAD does.

    python chassis/sim/view-model.py                    # check, then open the viewer
    python chassis/sim/view-model.py --check            # the check only
    python chassis/sim/view-model.py --snapshot a.png   # the check, and a still image
    python chassis/sim/view-model.py --check --layout v2   # v2 instead of v3

The robot is v3, the drawn design, unless --layout or ORBIBOT_SIM_LAYOUT says
v2 (sim_layout.py). Its mass and CG are checked against the figures its build
copied into params.py. On v3 the CG's lead is taken over the drive axle where
the model's wheels stand, and the axle's and the casters' stations are checked
against params.py; on v2 it is taken over sim_model.AXLE_X.

In the viewer: drag with the left mouse button to turn the camera, the right
to move it, scroll to zoom; double-click a part, then Ctrl + right-drag to push
it. The Control panel on the right drives the wheels (rad/s) and tilts the
head (rad). Space pauses, Backspace resets.
"""

import argparse
import math
import os
import sys
import time

import mujoco
import mujoco.viewer
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_model
import sim_run
from sim_model import P
from sim_run import G

SETTLE_S = 3.0


def check(model, data):
    mujoco.mj_forward(model, data)
    mass = sum(model.body_mass)
    cg = data.subtree_com[model.body("chassis").id] * 1000.0
    print("as drawn                       sim        CAD")
    print("  mass, kg              %10.3f %10.3f" % (mass, P.ROBOT_KG))
    print("  CG height, mm         %10.2f %10.2f" % (cg[2], P.CG_MM))
    if sim_model.LAYOUT == "v2":
        # The build's CG_X_MM is in the CAD frame; the lead is over the drive axle.
        lead, built_lead = cg[0] - sim_model.AXLE_X, P.CG_X_MM - sim_model.AXLE_X
        print("  CG ahead of axle, mm  %10.2f %10.2f" % (lead, built_lead))
        assert abs(mass - P.ROBOT_KG) < 0.01 and abs(cg[2] - P.CG_MM) < 0.05 \
            and abs(lead - built_lead) < 0.05, "the model does not weigh or balance as the CAD"
        return check_standing(model, data, mass, None)
    # The axle and the casters where the model's wheel bodies stand, against params.py.
    axle = sum(data.body("wheel_" + s).xpos[0] for s in "LR") * 500.0
    lead, built_lead = cg[0] - axle, P.CG_X_MM - P.AXLE_X
    solids = [s for part in sim_model.dump().values() for s in part["solids"]]
    cad_y = sum(s["m"] * s["c"][1] for s in solids) / sum(s["m"] for s in solids)
    print("  drive axle X, mm      %10.2f %10.2f" % (axle, P.AXLE_X))
    print("  CG ahead of axle, mm  %10.2f %10.2f" % (lead, built_lead))
    print("  CG off centre (Y), mm %10.2f %10.2f   (CAD: the dump's solids)" % (cg[1], cad_y))
    stations = {}
    for tag, stem_x, y in P.CASTER_PAIRS:
        for side, sign in (("L", 1.0), ("R", -1.0)):
            at = data.body("caster_" + tag + side).xpos * 1000.0
            stations[tag + side] = ((at[0], stem_x - P.CASTER_TRAIL), (at[1], sign * y))
            for axis, (sim, cad) in zip("XY", stations[tag + side]):
                print("  %-21s %10.2f %10.2f" % ("caster %s axle %s, mm" % (tag + side, axis), sim, cad))
    assert abs(mass - P.ROBOT_KG) < 0.01 and abs(cg[2] - P.CG_MM) < 0.05 \
        and abs(lead - built_lead) < 0.05 and abs(axle - P.AXLE_X) < 0.05 \
        and all(abs(a - b) < 0.05 for pair in stations.values() for a, b in pair), \
        "the model does not weigh, balance or stand as the CAD"
    # Parked on the level, the pitch moment alone sets the share on the drive axle.
    caster_x = np.mean([pair[0][0] for pair in stations.values()])
    return check_standing(model, data, mass, 1.0 - lead / (caster_x - axle))


def check_standing(model, data, mass, statics):
    """Settle it, and read its lean, its sink and its wheel loads; statics is the drive
    axle's share of the weight by the pitch moment, or None."""
    start = time.perf_counter()
    while data.time < SETTLE_S:
        mujoco.mj_step(model, data)
    wall = time.perf_counter() - start
    up = sim_run.up(data)
    sink = -data.body("chassis").xpos[2] * 1000.0
    loads = sim_run.wheel_loads(model, data)
    total = sum(loads.values())
    print("standing, after %.0f s" % SETTLE_S)
    print("  lean                  %10.3f deg" % math.degrees(math.acos(min(1.0, up[2]))))
    print("  sink into the floor   %10.2f mm" % sink)
    for body in sorted(loads):
        print("  %-21s %10.1f N  %5.1f %%" % (body, loads[body], 100.0 * loads[body] / total))
    print("  sum                   %10.1f N against a weight of %.1f N" % (total, mass * G))
    drive = sum(v for k, v in loads.items() if k.startswith("wheel_"))
    if statics is None:
        print("  on the drive wheels   %10.1f %%  (set by the ASSUMED contact stiffness,"
              " not a measurement)" % (100.0 * drive / total))
    else:
        print("  on the drive wheels   %10.1f %%  (statics: %.1f %%, from the CG's lead over the axle and"
              % (100.0 * drive / total, 100.0 * statics))
        print("%38s the casters' station; the ASSUMED contact stiffness sets only" % "")
        print("%38s the split between the diagonals)" % "")
    print("  speed                 %10.0f x real time" % (SETTLE_S / wall))


def snapshot(model, data, path):
    from PIL import Image
    with mujoco.Renderer(model, 1080, 1440) as renderer:
        cam = mujoco.MjvCamera()
        sim_run.aim(cam, (0.03, 0.0, 0.62), 2.2, -140.0, -12.0)
        renderer.update_scene(data, camera=cam)
        Image.fromarray(renderer.render()).save(path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="check only, no viewer")
    ap.add_argument("--snapshot", help="also write a still image here")
    args = ap.parse_args()
    model = sim_model.load()
    data = mujoco.MjData(model)
    check(model, data)
    if args.snapshot:
        snapshot(model, data, args.snapshot)
    if not (args.check or args.snapshot):
        mujoco.mj_resetData(model, data)
        mujoco.viewer.launch(model, data)


if __name__ == "__main__":
    main()
