"""Push the parked robot at the head, harder and harder, until it tips over.

    python chassis/sim/head-push.py                        # every case, numbers only
    python chassis/sim/head-push.py --view backward        # watch it tip, v3's least stable
    python chassis/sim/head-push.py --view backward-swung --layout v2   # v2's
    python chassis/sim/head-push.py --view shove           # a quick shove, then a harder one
    python chassis/sim/head-push.py --list                 # the case names
    python chassis/sim/head-push.py --view shove --video shove.mp4   # record it instead

A person leaning on the head: a level push at the tilt axis, Z 1200, the
height deck-load.py takes. The wheels are held, so the robot tips rather than
rolls - as on carpet, where rolling takes more than tipping does
(restrained-push.py), or with the drive holding it. On a hard floor a robot
left free rolls away first. A heading is the way the head is pushed: 0
forward, 90 to its left, 180 backward.

Beside the eight headings as parked, deck-load.py's two bounds: the least
stable state, where it tips first, and the most stable, every caster
trailing out. v2 tips first pushed backward with its rear pair swung in. v3
has no rear casters and tips first pushed backward over its drive axle,
which no caster changes; its casters' worst is the side edge, every caster
turned in along that edge's normal, as caster-stability.py's all-heading
bound takes them.

"Paper" is the robot's weight times the CG's distance to the edge of the
contact patches along the push, over the push's height. "Sim" is the largest
push the robot stands under for 4 s, found by halving; each trial raises the
push smoothly from nothing. A shove is a half-sine pulse: the table gives the
smallest peak that tips the robot in its least stable state. A trial counts
as a tip once the lean passes paper's balance by 5°; v3 prints that beside
the lean at which the robot really goes over, its CG above the drive axle.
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
from sim_model import CORNERS, P, paths
from sim_run import G

SETTLE_S = 0.5          # standing still before the push starts
RAMP_S = 3.0            # each trial's push, smooth from nothing
HOLD_S = 4.0
# Past the lean where its CG crosses the edge, a rigid robot goes over by itself.
# A shove can lean it well short of that and still let it fall back.
PAST_BALANCE_DEG = 5.0
SLID_MM = 30.0
RESOLUTION_N = 0.1
VIEW_TIP_S = 10.0       # the viewer's push reaches the sim's tip force in this time
AFTER_S = 4.0           # a recording runs on this long after the push
ARROW_M_PER_N = 0.007
SHOVES_S = (0.1, 0.25, 0.5, 1.0)
SOFTNESS_S = (0.005, 0.02, 0.05)   # contact time constants; MuJoCo's default is 0.02

TRAILING_BACK = {c: 0.0 for c in CORNERS}       # as parked after driving forward


def trailing_toward(deg):
    """Every caster's contact one trail out from its stem along this heading."""
    return {c: math.radians(deg) - math.pi for c in CORNERS}


DIRECTIONS = {0: "forward", 45: "forward-left", 90: "left", 135: "back-left",
              180: "backward", 225: "back-right", 270: "right", 315: "forward-right"}
CASES = {name: dict(heading=d, swivel=TRAILING_BACK, casters="trailing back")
         for d, name in DIRECTIONS.items()}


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


if sim_model.LAYOUT == "v2":
    # deck-load.py's two bounds: it tips first pushed backward with the rear pair
    # swung in, and takes the most at heading 40 with every caster trailing out.
    CASES["backward-swung"] = dict(heading=180, casters="rear pair swung in", study=P.MAST_TIP_N,
                                   swivel={c: math.pi if c[0] == "R" else 0.0 for c in CORNERS})
    CASES["most-stable"] = dict(heading=40, swivel=trailing_toward(40), casters="all trailing out",
                                study=P.MAST_TIP_MAX_N)
    WORST = "backward-swung"
    WORST_WORDS, SHOVE_WORDS = "backward, rear casters swung in", "backward with the rear pair swung in"
else:
    # deck-load.py's two bounds: it tips first pushed backward, over the drive
    # axle, and takes the most where its support reaches farthest, at the
    # heading it prints, every caster trailing out along it.
    CASES["backward"]["study"] = P.MAST_TIP_N
    _side, _ = side_edge(_load(paths.study("caster-stability.py")))
    CASES["side-edge"] = dict(heading=_side, swivel=dict.fromkeys(CORNERS, math.radians(_side)),
                              casters="turned in")
    _most = _load(paths.study("deck-load.py")).support_margins()[2]
    CASES["most-stable"] = dict(heading=_most, swivel=trailing_toward(_most), casters="all trailing out",
                                study=P.MAST_TIP_MAX_N)
    WORST = "backward"
    WORST_WORDS = SHOVE_WORDS = "backward, over the drive axle"


def build(softness=None, parts=None):
    spec = sim_run.spec(parts)
    # MuJoCo's soft friction lets a parked body creep; this pass removes the creep.
    spec.option.noslip_iterations = 20
    for j in sim_run.wheel_joints(spec):
        sim_run.lock(spec, j)
    if softness is not None:
        for g in spec.geoms:
            if (g.name == "floor" or g.name.startswith(("tyre_", "caster_tyre_"))
                    or g.name in ("base", "column", "head")):
                g.solref = [softness, 1.0]
    model = spec.compile()
    return model, mujoco.MjData(model)


def place(model, data, case):
    """The robot standing still, each caster it has pinned where the case turns it."""
    mujoco.mj_resetData(model, data)
    for c in sim_run.corners(model):
        a = case["swivel"][c]
        model.eq("lock_swivel_" + c).data[0] = a
        data.joint("swivel_" + c).qpos[0] = a
    mujoco.mj_forward(model, data)


def push(model, data, case, force):
    """A level push at the head's tilt axis, so the tilt drive carries none of it."""
    head = model.body("head").id
    f = np.r_[sim_run.heading(case["heading"]) * force, 0.0]
    at = data.xpos[head]
    data.xfrc_applied[head, :3] = f
    data.xfrc_applied[head, 3:] = np.cross(at - data.xipos[head], f)


def step(model, data, case, force):
    push(model, data, case, force)
    mujoco.mj_step(model, data)


def lean(data):
    return sim_run.angle_between(sim_run.up(data), np.array([0.0, 0.0, 1.0]))


def outcome(model, data, case, balance, profile, end):
    """Run a push profile (N against time since the push began) to its end."""
    place(model, data, case)
    while data.time < SETTLE_S:
        step(model, data, case, 0.0)
    start = data.body("chassis").xpos.copy()
    while data.time < SETTLE_S + end:
        step(model, data, case, profile(data.time - SETTLE_S))
        if lean(data) > balance + PAST_BALANCE_DEG:
            return "tips"
    slid = np.linalg.norm((data.body("chassis").xpos - start)[:2]) * 1000.0
    return "slides" if slid > SLID_MM else "stands"


def steady(force):
    def profile(t):
        tau = min(1.0, t / RAMP_S)
        return force * tau * tau * (3.0 - 2.0 * tau)
    return profile, RAMP_S + HOLD_S


def shove(peak, duration):
    def profile(t):
        return peak * math.sin(math.pi * t / duration) if t < duration else 0.0
    return profile, duration + HOLD_S


def bisect(trial, guess):
    """The largest force the robot stands under, by halving."""
    lo, hi = 0.85 * guess, 1.15 * guess
    if trial(lo) != "stands":
        lo = 0.0
    while trial(hi) != "tips":
        lo, hi = hi, 2.0 * hi
    while hi - lo > RESOLUTION_N:
        mid = (lo + hi) / 2.0
        result = trial(mid)
        assert result != "slides", "slid at %.1f N" % mid
        lo, hi = (mid, hi) if result == "stands" else (lo, mid)
    return (lo + hi) / 2.0


def sim_force(model, data, case, balance, guess):
    return bisect(lambda f: outcome(model, data, case, balance, *steady(f)), guess)


def shove_peak(model, data, case, balance, duration, guess):
    return bisect(lambda f: outcome(model, data, case, balance, *shove(f, duration)), guess)


def paper(model, data, case):
    """The tipping push, from where the wheels touch the floor, the CG and the
    push's height; and the lean at which the CG passes over that edge."""
    place(model, data, case)
    while data.time < 1.0:
        step(model, data, case, 0.0)
    touch = sim_run.wheel_contacts(model, data)
    assert len(touch) == len(sim_run.wheels(model)), "a wheel is off the floor: %s" % sorted(touch)
    poly = sim_run.hull([p[:2] for p in touch.values()])
    cg = data.subtree_com[model.body("chassis").id]
    r = sim_run.exit_distance(cg[:2], sim_run.heading(case["heading"]), poly)
    floor = np.mean([p[2] for p in touch.values()])
    force = sum(model.body_mass) * G * r / (data.body("head").xpos[2] - floor)
    return force, math.degrees(math.atan2(r, cg[2] - floor))


def axle_balance(model, data, case):
    """The lean at which the CG passes over the drive axle, pushed along the
    case: on a level floor a held tyre rolls as the robot leans back on it,
    so this, not paper()'s, is where v3 pushed backward goes over by itself."""
    place(model, data, case)
    while data.time < 1.0:
        step(model, data, case, 0.0)
    cg = data.subtree_com[model.body("chassis").id]
    axle = np.mean([data.body(w).xpos for w in ("wheel_L", "wheel_R")], axis=0)
    lead = float(np.dot(axle[:2] - cg[:2], sim_run.heading(case["heading"])))
    return math.degrees(math.atan2(lead, cg[2] - axle[2]))


def report():
    model, data = build()
    print("A level push at the head, wheels held: the largest the robot stands under")
    print("  pushed         casters               paper      sim    sim - paper   study")
    found = {}
    for name, case in CASES.items():
        force, balance = paper(model, data, case)
        sim = sim_force(model, data, case, balance, force)
        found[name] = sim, balance
        study = "%5.1f N" % case["study"] if "study" in case else ""
        print("  %-14s %-19s %6.1f N %6.1f N    %+5.1f %%     %s"
              % (name, case["casters"], force, sim, 100.0 * (sim / force - 1.0), study))
    print("  study: deck-load.py, from point contacts and the packed CG")
    print()
    case = CASES[WORST]
    print("A shove, %s: the smallest half-sine peak that tips it" % SHOVE_WORDS)
    print("  lasting    peak     impulse   x the steady push")
    sim, balance = found[WORST]
    for duration in SHOVES_S:
        peak = shove_peak(model, data, case, balance, duration, sim * 2.0)
        print("  %4.2f s   %6.1f N   %5.1f N.s     %4.2f"
              % (duration, peak, 2.0 * peak * duration / math.pi, peak / sim))
    if sim_model.LAYOUT == "v3":
        print("  a shove counts as a tip once the lean passes %.2f°, %.0f° past the %.2f° at which the CG"
              " crosses the tyres' contacts; on a level floor the held tyres roll as the robot leans, so it"
              " goes over by itself only past %.2f°, the CG over the drive axle: each peak reads slightly"
              " low, which is conservative"
              % (balance + PAST_BALANCE_DEG, PAST_BALANCE_DEG, balance, axle_balance(model, data, case)))
    print()
    print("The same, against contact softness")
    print("  time constant   steady push   %.2f s shove" % SHOVES_S[1])
    for tc in SOFTNESS_S:
        model, data = build(softness=tc)
        force, balance = paper(model, data, case)
        steady_n = sim_force(model, data, case, balance, force)
        peak = shove_peak(model, data, case, balance, SHOVES_S[1], steady_n * 2.0)
        print("  %5.3f s          %5.1f N       %5.1f N" % (tc, steady_n, peak))
    print()
    print("  ASSUMED: rigid robot, wheels held, the floor's grip mu 0.8, the push at the tilt axis")


def watch(model, data, case, balance, profile, title, rows, close_at=None, video=None):
    place(model, data, case)
    state = {"force": 0.0, "over": False, "worst": 0.0}

    def control(m, d):
        t = d.time - SETTLE_S
        state["force"] = 0.0 if state["over"] or t < 0 else profile(t)
        push(m, d, case, state["force"])
        state["over"] |= lean(d) > balance + PAST_BALANCE_DEG
        if not state["over"]:
            state["worst"] = max(state["worst"], lean(d))

    def overlay(d):
        status = "TIPPED OVER" if state["over"] else "standing"
        labels, values = zip(*(rows + [("Push now", "%.1f N" % state["force"]),
                                       ("Lean now / worst", "%.1f° / %.1f°" % (lean(d), state["worst"])),
                                       ("Robot", status)]))
        return title + "\n" + "\n".join(labels), "\n" + "\n".join(values)

    def decorate(scn, d):
        if state["force"] > 0.5:
            tip = d.body("head").xpos.copy()
            tail = tip - np.r_[sim_run.heading(case["heading"]), 0.0] * state["force"] * ARROW_M_PER_N
            sim_run.arrow(scn, tail, tip)

    # A little off side-on to the push, so the lean reads as a lean.
    sim_run.play(model, data, control, overlay,
                 camera=((0.0, 0.0, 0.8), 3.1, case["heading"] + 60.0, -8.0),
                 close_at=close_at, decorate=decorate, video=video)


def view(name, close_at=None, video=None):
    model, data = build()
    case = CASES[WORST if name == "shove" else name]
    force, balance = paper(model, data, case)
    sim = sim_force(model, data, case, balance, force)
    if name != "shove":
        rate = sim / VIEW_TIP_S

        def profile(t):
            return rate * t
        if video and close_at is None:
            close_at = SETTLE_S + VIEW_TIP_S + AFTER_S
        # The study's own figure, where there is one.
        watch(model, data, case, balance, profile,
              "Push at the head - %s, casters %s" % (name, case["casters"]),
              [("Paper: tips at", "%.1f N" % case.get("study", force)),
               ("Simulation: tips at", "%.1f N" % sim)], close_at, video)
        return
    # One shove the robot rides out, then a harder one it does not.
    duration = SHOVES_S[1]
    peak = shove_peak(model, data, case, balance, duration, sim * 2.0)
    soft, hard, gap = 0.9 * peak, 1.1 * peak, 4.0

    def profile(t):
        if t < duration:
            return soft * math.sin(math.pi * t / duration)
        if gap <= t < gap + duration:
            return hard * math.sin(math.pi * (t - gap) / duration)
        return 0.0
    watch(model, data, case, balance, profile,
          "A %.2f s shove at the head - %s" % (duration, WORST_WORDS),
          [("Steady push that tips it", "%.1f N" % sim), ("Shove that tips it", "%.1f N peak" % peak),
           ("First shove / second", "%.1f N / %.1f N" % (soft, hard))],
          close_at if close_at or not video else SETTLE_S + gap + duration + AFTER_S, video)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", choices=sorted(CASES) + ["shove"], metavar="CASE", help="watch one case")
    ap.add_argument("--list", action="store_true", help="list the case names")
    ap.add_argument("--video", metavar="FILE", help="with --view: record an .mp4 instead of opening the viewer")
    args = ap.parse_args()
    if args.list:
        for name, case in CASES.items():
            print("%-15s pushed toward heading %3d, casters %s" % (name, case["heading"], case["casters"]))
        print("%-15s a shove the robot rides out, then one that tips it (%s)" % ("shove", WORST))
    elif args.view:
        view(args.view, video=args.video)
    else:
        report()


if __name__ == "__main__":
    main()
