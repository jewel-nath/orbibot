"""Drive on carpet, up a ramp and into a step, and read what the motors deliver.

    python chassis/sim/motor-torque.py               # every case, numbers only
    python chassis/sim/motor-torque.py --view step   # watch one case live
    python chassis/sim/motor-torque.py --view step --travel 12 --layout v2   # drive wheels on springs
    python chassis/sim/motor-torque.py --view carpet --arm       # with the arm allowance
    python chassis/sim/motor-torque.py --view step --video step.mp4   # record it instead
    python chassis/sim/motor-torque.py --list        # the case names

drive-check.py sizes the motor on three cases; this drives the same three and
reads what the drive wheels' speed loops actually deliver:

- carpet: from rest to 0.8 m/s at 0.5 m/s2, then cruising
- ramp: the same up a 5 degree slope, drive-check.py's ramp
- step: into a square step, slowly and at cruise, 5 to 20 mm

The floor is low-pile carpet throughout: rolling resistance, a drag on every
wheel's axle of mu 0.18 times its load times its radius, so its total is 0.18
of the weight whatever the load share. (MuJoCo's own rolling friction lets each
contact hold a moment, which stood the robot on one tyre.) Carpet and ramp run
as drawn and with drive-check.py's 5 kg arm allowance, which it sizes on, at
the robot's CG. "Paper" is drive-check.py's formula at the same mass.

A step on v2 is decided by geometry, not torque: its drive wheels sit between
the caster pairs, so a rigid chassis lifts them off the floor as the front
casters climb. "Travel" is how far a drive wheel can follow the floor down
while still pressing on it - its tyre's squash, the chassis's give, or a
suspension. The model as built has none; here each drive wheel can be put on a
spring with this much travel, preloaded to its standing load. The spring is
crude: at the end of its travel it knocks, and at cruise the knocks decide the
outcome, so springs are run only on the slow approach, and no peak torque is
read from them. v3 has nothing behind its drive axle, so the front casters
climbing pitch the body about it and the tyres keep the floor: its report runs
no springs.
"""

import argparse
import functools
import importlib.util
import math
import os
import sys
import weakref

import mujoco
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_model
import sim_run
from sim_model import P, V, paths
from sim_run import G

R = P.TYRE_D / 2000.0
R_CASTER = sim_model.CASTER_WHEEL_D / 2000.0
TRAIL = P.CASTER_TRAIL / 1000.0
CRUISE = P.TARGET_MS
SLOW = 0.2              # m/s, ASSUMED: a careful approach to a step; nothing sets one
RAMP_DEG = 5.0          # drive-check.py's BRIEF_RAMP_DEG
STEP_H = P.STEP_MM / 1000.0
STEPS_MM = (5.0, 10.0, 15.0, P.STEP_MM)
TRAVELS_MM = (0.0, 3.0, 6.0, 12.0)
START_S = 0.5           # standing still first, so the robot settles on its wheels
CRUISE_S = 1.5
LEAD_S = 0.5            # at speed before the front casters meet the step
PAST_M = 0.45           # the chassis this far past the edge: every wheel is up
SLIP_MS = 0.05
ROLL_W0 = 0.1           # rad/s: the carpet's drag fades in over this much wheel speed
# Front to back, the order the wheels meet a step; v3 has no rear casters.
GROUPS = (("front casters", ("caster_FL", "caster_FR")), ("drive wheels", ("wheel_L", "wheel_R")))
if "RL" in sim_model.CORNERS:
    GROUPS += (("rear casters", ("caster_RL", "caster_RR")),)


def _load(path):
    """A study by its path: its file name has hyphens, so no import."""
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# drive-check.py's band, one wheel's share of the weight: v2's frozen copy, or v3's live one.
STEP_SHARE = _load(paths.study("drive-check.py")).STEP_SHARE
if sim_model.LAYOUT == "v3":
    stability = _load(paths.study("caster-stability.py"))

CASES = {
    "carpet": dict(title="From rest to %.1f m/s on carpet" % CRUISE, speed=CRUISE),
    "ramp": dict(title="Up a %.0f° ramp on carpet" % RAMP_DEG, speed=CRUISE, ramp=RAMP_DEG),
    "step-slow": dict(title="Into a %.0f mm step at %.1f m/s" % (P.STEP_MM, SLOW), speed=SLOW, step=STEP_H),
    "step": dict(title="Into a %.0f mm step at %.1f m/s" % (P.STEP_MM, CRUISE), speed=CRUISE, step=STEP_H),
}


def step_edge(speed):
    """Where the step starts: the front casters meet it LEAD_S after reaching speed."""
    front = P.CASTER_F / 1000.0 - TRAIL + R_CASTER
    return front + speed * speed / (2.0 * P.ACCEL_MS2) + speed * LEAD_S


def axle_lift(h):
    """How far v2's rigid chassis lifts the drive axle, between its casters trailing
    back, when the front casters stand on a step of h and the rear ones on the floor."""
    front, rear = P.CASTER_F / 1000.0 - TRAIL, P.CASTER_R / 1000.0 - TRAIL
    return h * -rear / (front - rear)


def body_pitch(h_mm):
    """v3's nose-up pitch, degrees, about its drive axle on the floor, its front
    casters trailing back on a step of h_mm: caster-stability.py's pose_pitch()."""
    return math.degrees(stability.pose_pitch(caster_up=h_mm))


def edge_grip(h):
    """The tyre grip a lone drive wheel needs to climb a square edge of h, pressed
    slowly against it: the tangent of the angle its contact makes with the vertical.
    A whole robot can do better, rocking as it climbs."""
    return math.tan(math.acos((R - h) / R))


@functools.lru_cache(maxsize=None)
def standing_load():
    """Each drive tyre's load parked on the floor, as the rigid model shares it."""
    model, data = build(CASES["carpet"])
    while data.time < 1.0:
        mujoco.mj_step(model, data)
    loads = sim_run.wheel_loads(model, data)
    return (loads["wheel_L"] + loads["wheel_R"]) / 2.0


def spring_wheels(spec, travel):
    """Put each drive wheel on a vertical spring with this much travel, preloaded
    so it carries its standing load where the rigid model puts it."""
    for side in "LR":
        body = spec.body("wheel_" + side)
        spec.delete(spec.joint("wheel_" + side))
        # The wheel's own weight sits below the spring, so the spring carries the rest.
        held = standing_load() - body.mass * G
        k = held / travel
        body.add_joint(name="travel_" + side, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1],
                       range=[-travel, travel], stiffness=k, springref=-travel,
                       damping=2.0 * math.sqrt(k * body.mass),
                       solref_limit=[0.05, 1.0])   # a soft end stop: a hard one flipped the robot
        # The axle after the slide, so the slide stays vertical as the wheel turns.
        body.add_joint(name="wheel_" + side, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 1, 0])


def round_tyres(spec):
    """Give each drive tyre a capsule's collision shape for a step. MuJoCo meets a
    cylinder with a box's edge along the box face's normal, as if against a wall,
    which stalled tyres short of edges they climb; a capsule along the axle meets the
    edge along the line to its axle. Only for a straight run: its rounded ends would
    move a sideways tip edge outboard."""
    for g in spec.geoms:
        if g.name.startswith("tyre_"):
            g.type = mujoco.mjtGeom.mjGEOM_CAPSULE
            g.size = [R, P.TYRE_W / 2000.0, 0.0]


def build(case, arm=False, travel=0.0, parts=None):
    spec = sim_run.spec(parts)
    if case.get("ramp"):
        # Turned about -Y, the floor rises ahead of the robot.
        spec.geom("floor").quat = sim_run.axis_quat((0.0, 1.0, 0.0), -case["ramp"])
    if case.get("step"):
        h = case["step"]
        spec.worldbody.add_geom(name="step", type=mujoco.mjtGeom.mjGEOM_BOX,
                                size=[1.0, 1.0, h / 2.0], pos=[step_edge(case["speed"]) + 1.0, 0.0, h / 2.0],
                                rgba=[0.55, 0.57, 0.62, 1.0], contype=1, conaffinity=1,
                                friction=[sim_model.FLOOR_MU, 0.005, 0.0001])
        round_tyres(spec)
    if arm:
        b = spec.body("chassis").add_body(name="arm_allowance",
                                          pos=[P.CG_X_MM / 1000.0, 0.0, P.CG_MM / 1000.0])
        b.explicitinertial = True
        b.mass, b.inertia = P.ARM_ALLOW_KG, [1e-3, 1e-3, 1e-3]
    if travel:
        spring_wheels(spec, travel)
    model = spec.compile()
    return model, mujoco.MjData(model)


def place(model, data, case):
    mujoco.mj_resetData(model, data)
    if case.get("ramp"):
        data.joint("root").qpos[3:7] = sim_run.axis_quat((0.0, 1.0, 0.0), -case["ramp"])
    mujoco.mj_forward(model, data)


def radius(wheel):
    return R if wheel.startswith("wheel_") else R_CASTER


# Each model's wheels with their axle's dof and radius, read once: carpet() runs every step.
_AXLES = weakref.WeakKeyDictionary()


def carpet(model, data):
    """Rolling resistance: each wheel's axle dragged by mu x its load x its radius."""
    loads = sim_run.wheel_loads(model, data)
    axles = _AXLES.get(model)
    if axles is None:
        axles = _AXLES[model] = [(w, model.joint(w).dofadr[0], radius(w)) for w in loads]
    for wheel, dof, r in axles:
        drag = P.ROLL_MU * loads[wheel] * r
        data.qfrc_applied[dof] = -drag * math.tanh(data.qvel[dof] / ROLL_W0)
    return loads


def drive(model, data, case):
    """Carpet, then the speed command: still, then 0.5 m/s2 up to the case's speed."""
    loads = carpet(model, data)
    w = min(case["speed"], P.ACCEL_MS2 * max(0.0, data.time - START_S)) / R
    data.ctrl[model.actuator("drive_L").id] = w
    data.ctrl[model.actuator("drive_R").id] = w
    return loads


def torques(model, data):
    return (data.actuator_force[model.actuator("drive_L").id],
            data.actuator_force[model.actuator("drive_R").id])


def speed(data):
    """The robot's speed along its own heading."""
    return float(np.dot(data.qvel[:3], data.body("chassis").xmat.reshape(3, 3)[:, 0]))


def slip(data):
    rim = (data.joint("wheel_L").qvel[0] + data.joint("wheel_R").qvel[0]) / 2.0 * R
    return abs(rim - speed(data))


def held_by(model, data):
    """The rearmost wheel group touching the step: the one it is held up at."""
    step = model.geom("step").id
    touching = set()
    for c in data.contact[:data.ncon]:
        if step in (c.geom1, c.geom2):
            touching.add(model.body(model.geom_bodyid[c.geom1 if c.geom2 == step else c.geom2]).name)
    held = [name for name, wheels in GROUPS if touching & set(wheels)]
    return held[-1] if held else "nothing"


def run(model, data, case):
    """Drive one case: the torque per wheel speeding up and cruising, or over a
    step whether it gets every wheel up and, if not, where it is held."""
    place(model, data, case)
    reach = START_S + case["speed"] / P.ACCEL_MS2
    edge = step_edge(case["speed"]) if case.get("step") else None
    end = reach + CRUISE_S if edge is None else START_S + 4.0 * (edge + PAST_M) / case["speed"] + 3.0
    accel, cruise, rpm = [], [], []
    slipped = 0.0
    while data.time < end:
        drive(model, data, case)
        mujoco.mj_step(model, data)
        t = data.time
        tl, tr = torques(model, data)
        if START_S + 0.3 < t < reach - 0.1:
            accel.append((tl + tr) / 2.0)
        if t > reach + 0.5 and edge is None:
            cruise.append((tl + tr) / 2.0)
            rpm.append((data.joint("wheel_L").qvel[0] + data.joint("wheel_R").qvel[0]) / 2.0)
            slipped = max(slipped, slip(data))
        if edge is not None and data.body("chassis").xpos[0] > edge + PAST_M:
            return dict(climbed=True)
    if edge is not None:
        return dict(climbed=False, held=held_by(model, data))
    return dict(accel=np.mean(accel), cruise=np.mean(cruise), rpm=np.mean(rpm) * 60.0 / math.tau,
                slip=slipped)


def paper(case, mass):
    """drive-check.py's torque per driven wheel: speeding up and cruising, or for
    a step the band to lift one drive wheel over its edge."""
    if case.get("step"):
        h = case["step"]
        arm = math.sqrt(2.0 * R * h - h * h)
        return tuple(s * mass * G * arm for s in STEP_SHARE)
    rad = math.radians(case.get("ramp", 0.0))
    resist = mass * G * (math.sin(rad) + P.ROLL_MU * math.cos(rad))
    return (resist + mass * P.ACCEL_MS2) / 2.0 * R, resist / 2.0 * R


def tow(model, data, v=CRUISE):
    """The force that tows the robot at a steady v with its motors off: the carpet's drag."""
    saved = model.actuator_gainprm.copy(), model.actuator_biasprm.copy()
    for n in ("drive_L", "drive_R"):
        model.actuator_gainprm[model.actuator(n).id, 0] = 0.0
        model.actuator_biasprm[model.actuator(n).id, 2] = 0.0
    mujoco.mj_resetData(model, data)
    chassis = model.body("chassis").id
    held, forces = 50.0, []
    while data.time < 10.0:
        e = v - data.qvel[0]
        held += 200.0 * e * model.opt.timestep
        data.xfrc_applied[chassis, 0] = 300.0 * e + held
        carpet(model, data)
        mujoco.mj_step(model, data)
        if data.time > 6.0:
            forces.append(data.xfrc_applied[chassis, 0])
    model.actuator_gainprm[:], model.actuator_biasprm[:] = saved
    data.xfrc_applied[:] = 0.0
    return float(np.mean(forces))


def report():
    found = {}
    for arm in (False, True):
        for name in ("carpet", "ramp"):
            model, data = build(CASES[name], arm)
            found[name, arm] = sum(model.body_mass), run(model, data, CASES[name])
    print("Torque per drive wheel on carpet, N.m: the motor is rated %.0f, peak %.0f"
          % (P.CONT_TORQUE, P.PEAK_TORQUE))
    print("                                    as drawn            with the arm allowance")
    print("  case                          %.1f kg: paper  sim   %.1f kg: paper  sim"
          % (found["carpet", False][0], found["carpet", True][0]))
    for label, name, key in (("speeding up at %.1f m/s²" % P.ACCEL_MS2, "carpet", "accel"),
                             ("cruising at %.1f m/s" % CRUISE, "carpet", "cruise"),
                             ("%.0f° ramp, cruising" % RAMP_DEG, "ramp", "cruise")):
        cells = []
        for arm in (False, True):
            mass, r = found[name, arm]
            p = paper(CASES[name], mass)
            cells.append("%12.2f %5.2f" % (p[0] if key == "accel" else p[1], r[key]))
        print("  %-28s %s   %s" % (label, cells[0], cells[1]))
    r = found["carpet", False][1]
    print("  wheel speed cruising: %.0f RPM, %.0f %% of the rated %.0f"
          % (r["rpm"], 100.0 * r["rpm"] / V.MOTOR_RATED_RPM, V.MOTOR_RATED_RPM))
    print("  tyres: slip at most %.3f m/s while cruising (slipping above %.2f)"
          % (max(r["slip"] for _, r in found.values()), SLIP_MS))
    model, data = build(CASES["carpet"])
    print("  carpet check: towing the robot at %.1f m/s, motors off, takes %.2f N against"
          " mu %.2f x its weight, %.2f N" % (CRUISE, tow(model, data), P.ROLL_MU,
                                             P.ROLL_MU * sum(model.body_mass) * G))
    print()

    print("Into a square step on carpet: how far it gets")
    print("  %-26s %s" % ("", "".join("%-17s" % ("%.0f mm" % h) for h in STEPS_MM)))
    rows = [("as built, %.1f m/s" % v, v, 0.0) for v in (SLOW, CRUISE)]
    if sim_model.LAYOUT == "v2":
        rows += [("springs %.0f mm, %.1f m/s" % (t, SLOW), SLOW, t) for t in TRAVELS_MM if t]
    for label, v, travel in rows:
        cells = []
        for h_mm in STEPS_MM:
            case = dict(speed=v, step=h_mm / 1000.0)
            model, data = build(case, travel=travel / 1000.0)
            r = run(model, data, case)
            cells.append("all wheels up" if r["climbed"] else
                         {"front casters": "held: front", "drive wheels": "front up only",
                          "rear casters": "rear held"}.get(r["held"], "bounced off"))
        print("  %-26s %s" % (label, "".join("%-17s" % c for c in cells)))
    if sim_model.LAYOUT == "v2":
        print("  springs: each drive wheel on one with this much travel; the model as built has none")
        print("  a rigid chassis lifts the drive axle %.0f %% of the step's height as the front casters"
              " climb: %s" % (100.0 * axle_lift(1.0), ", ".join("%.1f mm at %.0f" % (1000.0 * axle_lift(h / 1000.0), h)
                                                                 for h in STEPS_MM)))
    else:
        print("  with nothing behind the drive axle, the front casters climbing pitch the body about it and"
              " the tyres keep the floor: %s (caster-stability.py's pose_pitch())"
              % ", ".join("%.2f° at %.0f mm" % (body_pitch(h), h) for h in STEPS_MM))
    print("  a lone drive wheel pressed slowly on a square edge climbs it on grip alone at a grip of %s;"
          " the tyre's here is %.1f"
          % (", ".join("%.2f at %.0f mm" % (edge_grip(h / 1000.0), h) for h in STEPS_MM), sim_model.TYRE_MU))
    lo, hi = paper(CASES["step"], found["carpet", False][0])
    print("  drive-check.py's torque to lift a drive wheel over %.0f mm: %.2f-%.2f N.m as drawn,"
          " inside the motor's %.0f" % (P.STEP_MM, lo, hi, P.PEAK_TORQUE))
    print()
    print("  ASSUMED: carpet rolling mu %.2f, tyre grip %.1f, the driver's speed loop (sim_model.py),"
          % (P.ROLL_MU, sim_model.TYRE_MU))
    print("  a rigid robot on stiff contacts, a square step%s"
          % (", the drive wheels' springs" if sim_model.LAYOUT == "v2" else ""))


def view(name, arm=False, travel=0.0, close_at=None, video=None):
    case = CASES[name]
    model, data = build(case, arm, travel)
    place(model, data, case)
    state = {"peak": 0.0, "loads": dict.fromkeys(sim_run.wheels(model), 0.0)}

    def control(m, d):
        state["loads"] = drive(m, d, case)
        if d.time > START_S + 0.3:
            state["peak"] = max(state["peak"], *map(abs, torques(m, d)))

    def overlay(d):
        tl, tr = torques(model, d)
        loads = state["loads"]
        return ("%s\nRobot\nDrive wheels\nSpeed\nMotor torque, left / right\nMotor rated / peak\n"
                "Load on drive tyres, left / right\nTyres" % case["title"],
                "\n%.1f kg%s\n%s\n%.2f m/s\n%.1f / %.1f N·m\n%.0f / %.0f N·m\n%.0f / %.0f N\n%s"
                % (sum(model.body_mass), " with arm allowance" if arm else "",
                   "on %.0f mm springs" % (travel * 1000.0) if travel else "rigid, as built",
                   speed(d), tl, tr, P.CONT_TORQUE, P.PEAK_TORQUE,
                   loads["wheel_L"], loads["wheel_R"], "slipping" if slip(d) > SLIP_MS else "gripping"))

    if video and close_at is None:
        reach = START_S + case["speed"] / P.ACCEL_MS2
        # A step clip runs long enough to show the robot held, or over it.
        close_at = reach + CRUISE_S + 1.0 if not case.get("step") else \
            reach + (step_edge(case["speed"]) + PAST_M) / case["speed"] + 3.0
    # Side-on, following the robot.
    sim_run.play(model, data, control, overlay,
                 camera=((0.0, 0.0, 0.8), 2.9, 90.0, -5.0, model.body("chassis").id),
                 close_at=close_at, video=video)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", choices=sorted(CASES), metavar="CASE", help="watch one case")
    ap.add_argument("--arm", action="store_true", help="with the 5 kg arm allowance")
    ap.add_argument("--travel", type=float, default=0.0, metavar="MM",
                    help="put the drive wheels on springs with this much travel")
    ap.add_argument("--list", action="store_true", help="list the case names")
    ap.add_argument("--video", metavar="FILE", help="with --view: record an .mp4 instead of opening the viewer")
    args = ap.parse_args()
    if args.list:
        for name, case in CASES.items():
            print("%-10s %s" % (name, case["title"]))
    elif args.view:
        view(args.view, args.arm, args.travel / 1000.0, video=args.video)
    else:
        report()


if __name__ == "__main__":
    main()
