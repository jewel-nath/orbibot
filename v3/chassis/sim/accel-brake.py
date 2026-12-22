"""Pull away and stop at rising rates, to see whether the robot tips or its tyres slip.

    python chassis/sim/accel-brake.py                 # every case, numbers only
    python chassis/sim/accel-brake.py --view pull-max # watch one case live
    python chassis/sim/accel-brake.py --list          # the case names
    python chassis/sim/accel-brake.py --view pull-max --video pull.mp4   # record it instead

On a level hard floor the drive wheels follow a speed command that ramps at a
set rate - the controller's acceleration limit - or jumps at once ("no
limit"), which asks for the motors' full 18 N.m. Three manoeuvres, each the
worst way round for its tip:

- pull: from rest to 0.8 m/s, the casters turned as after a reverse
- stop: from 0.8 m/s forward, the casters trailing back
- rev-stop: from 0.8 m/s in reverse, the casters trailing forward

"Reached" is the average: 95 % of the speed over the time to get there, or the
speed squared over twice the stopping distance. Two paper figures go with each
manoeuvre: standing the robot on the edge it tips over takes g x that edge's
reach from the CG / the CG height, and the tyres' grip bounds the rate.

- v2's drive wheels sit between the CG and the casters, so the harder the
  robot pushes, the more weight leaves them for the casters; once the far
  pair is off the floor their grip caps the rate at
  mu g reach / (base + mu h), base being the axle's distance to the near pair.
- v3's drive axle is the support's rear edge (caster-stability.py). Braking
  forward leans it onto the casters and takes weight off the drive tyres: the
  same cap, base the axle's distance to the casters' contacts. Pulling away,
  or braking in reverse, tips it back over the axle and moves weight onto the
  tyres, which then hold to the tip at any grip over the CG's lead on its
  height (caster-stability.py's grip_lean()).

Last, the cliff stop: the speed the sim's hardest stop ends inside the cliff
warning from, after the sensor's latency - on v2 build-layout-v2.py's
warning; on v3 params.py's, with the front casters trailing, sideways and
leading (cliff-view.py), from 0.8 m/s and from the cruise cap
(decisions.CRUISE_CAP_MS). v3 also prints whether that stop skids the tyres,
which makes it grip's and the best case; what each warning needs from the
cruise cap; and the stop from it ramped at the controller's cap,
params.ACCEL_CAP_MS2.
ASSUMED: tyre grip 0.8, no rolling resistance, rigid robot.
"""

import argparse
import importlib.util
import math
import os
import re
import sys

import mujoco

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_model
import sim_run
from sim_model import D, P, paths
from sim_run import G

V = P.TARGET_MS
R = P.TYRE_D / 2000.0
START_S = 0.5
CRUISE_S = 1.0          # at speed before a stop, so the casters settle
AFTER_S = 2.0           # watched after the event
SLIP_MS = 0.05          # tyre surface faster than the robot by this: slipping
ROCK_DEG = 0.5
TIPPED_DEG = 30.0
GRIPS = (0.6, 0.8, 1.0, 1.2)
SOFTNESS_S = (0.005, 0.02, 0.05)   # contact time constants; MuJoCo's default is 0.02


def _build_constant(name):
    """A constant of build-layout-v2.py, read from its text: it needs FreeCAD to import."""
    text = open(os.path.join(paths.BUILD, "build-layout-v2.py")).read()
    return float(re.search(r"^%s\s*=\s*([\d.]+)" % name, text, re.M).group(1))


def _load(path):
    """A study by its path: its file name has hyphens, so no import."""
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Each manoeuvre's tip: its edge's reach from the CG, mm, and base, the drive
# axle's distance to the near casters' contacts (grip_bound()).
if sim_model.LAYOUT == "v2":
    CLIFF_BRAKE = _build_constant("BRAKE_A")
    CLIFF_LATENCY = _build_constant("TOF_LATENCY")
    CLIFF_WARN = (P.CLIFF_X - (P.CASTER_F - P.CASTER_TRAIL)) / 1000.0

    # Rear casters turned in sit one trail ahead of their stems; front ones trail back.
    REAR_BASE = abs(P.CASTER_R) - P.CASTER_TRAIL
    FRONT_BASE = P.CASTER_F - P.CASTER_TRAIL
    MANOEUVRES = {
        "pull": dict(sign=+1, swivel=math.pi, tips="backward", base=REAR_BASE,
                     reach=REAR_BASE + P.CG_X_MM, rates=(P.ACCEL_MS2, P.ACCEL_CAP_MS2, 4.0, 6.0, None),
                     edge="on its casters",
                     title="Pull away from rest to %.1f m/s, casters turned in (after a reverse)" % V),
        "stop": dict(sign=+1, swivel=0.0, tips="forward", base=FRONT_BASE,
                     reach=FRONT_BASE - P.CG_X_MM,
                     rates=(P.ACCEL_MS2, P.ACCEL_CAP_MS2, 4.0, CLIFF_BRAKE, None), edge="on its casters",
                     title="Stop from %.1f m/s going forward, casters trailing back" % V),
        "rev-stop": dict(sign=-1, swivel=math.pi, tips="backward", base=REAR_BASE,
                         reach=REAR_BASE + P.CG_X_MM,
                         rates=(P.ACCEL_MS2, P.ACCEL_CAP_MS2, 4.0, CLIFF_BRAKE, None), edge="on its casters",
                         title="Stop from %.1f m/s in reverse, casters trailing forward" % V),
    }
    NOTES = {P.ACCEL_MS2: " (design)", P.ACCEL_CAP_MS2: " (the cap)", CLIFF_BRAKE: " (cliff stop)"}
else:
    stability = _load(paths.study("caster-stability.py"))
    cliff = _load(paths.study("cliff-view.py"))
    CLIFF_LATENCY = P.TOF_LATENCY
    # Each front cliff sensor's floor spot, ahead of the casters' contact
    # patches trailing, sideways and leading; the first is params.cliff_warning().
    CLIFF_FLOOR = P.cliff_floor(P.CLIFF_AIM_SET)
    CLIFF_WARNS = tuple((how, (CLIFF_FLOOR - x) / 1000.0) for how, x in cliff.PATCHES)
    CLIFF_WARN = CLIFF_WARNS[0][1]
    SPAN = P.FRONT_SUPPORT_X - P.AXLE_X
    RATES = (P.ACCEL_MS2, P.ACCEL_CAP_MS2, 4.0, 6.0, None)
    # The drive axle is the rear edge, so tipping back it has no base: the
    # weight moves onto the drive tyres.
    MANOEUVRES = {
        "pull": dict(sign=+1, swivel=math.pi, tips="backward", base=None,
                     reach=stability.backward_margin(), rates=RATES, edge="over the drive axle",
                     title="Pull away from rest to %.1f m/s, casters leading (after a reverse)" % V),
        "stop": dict(sign=+1, swivel=0.0, tips="forward", base=SPAN, reach=stability.FRONT,
                     rates=RATES, edge="on its casters",
                     title="Stop from %.1f m/s going forward, casters trailing back" % V),
        "rev-stop": dict(sign=-1, swivel=math.pi, tips="backward", base=None,
                         reach=stability.backward_margin(), rates=RATES, edge="over the drive axle",
                         title="Stop from %.1f m/s in reverse, casters trailing forward" % V),
    }
    NOTES = {P.ACCEL_MS2: " (design)", P.ACCEL_CAP_MS2: " (the cap)"}


def label(rate):
    if rate is None:
        return "max"
    return "cap" if rate == P.ACCEL_CAP_MS2 else "%g" % rate


def describe(rate):
    if rate is None:
        return "no limit"
    return "%.2f m/s²%s" % (rate, NOTES.get(rate, ""))


def cases():
    return {"%s-%s" % (k, label(r)): (k, r) for k, m in MANOEUVRES.items() for r in m["rates"]}


def tip_rate(kind):
    """The rate that would stand the robot on the edge it tips over alone: on
    v2 one caster pair; on v3 the drive axle backward, the casters forward."""
    return G * MANOEUVRES[kind]["reach"] / P.CG_MM


def grip_bound(kind, mu):
    """The most the drive wheels can push before slipping, m/s²: once v2's far
    casters lift, or v3's drive tyres unload braking forward; None where v3's
    tyres take the weight and hold to the tip."""
    m = MANOEUVRES[kind]
    if m["base"] is None:
        lean = stability.grip_lean(mu, m["reach"], SPAN)
        return None if lean is None else stability.accel_for_demand(lean, 0.0)
    return mu * G * m["reach"] / (m["base"] + mu * P.CG_MM)


def schedule(kind, rate, top=V):
    """The commanded speed (signed) as a function of time, the event's start,
    and the end; top is the speed pulled away to or stopped from."""
    sign = MANOEUVRES[kind]["sign"]
    gentle = P.ACCEL_MS2
    if kind == "pull":
        t0 = START_S
        stop = t0 + (top / rate if rate else 0.0) + CRUISE_S + AFTER_S

        def speed(t):
            if t < t0:
                return 0.0
            v = top if rate is None else min(top, rate * (t - t0))
            return v if t < stop else max(0.0, top - gentle * (t - stop))
        return (lambda t: sign * speed(t)), t0, stop + top / gentle + 1.0
    t0 = START_S + top / gentle + CRUISE_S

    def speed(t):
        if t < t0:
            return min(top, gentle * max(0.0, t - START_S))
        return 0.0 if rate is None else max(0.0, top - rate * (t - t0))
    return (lambda t: sign * speed(t)), t0, t0 + (top / rate if rate else 0.0) + AFTER_S


def build(mu=None, softness=None, parts=None):
    spec = sim_run.spec(parts)
    for g in spec.geoms:
        touches = g.name == "floor" or g.name.startswith(("tyre_", "caster_tyre_"))
        if mu is not None and touches:
            g.friction[0] = mu
        if softness is not None and (touches or g.name in ("base", "column", "head")):
            g.solref = [softness, 1.0]
    model = spec.compile()
    return model, mujoco.MjData(model)


def start(model, data, kind):
    mujoco.mj_resetData(model, data)
    for c in sim_run.corners(model):
        data.joint("swivel_" + c).qpos[0] = MANOEUVRES[kind]["swivel"]
    mujoco.mj_forward(model, data)


def drive(model, data, command):
    w = command(data.time) / R
    data.ctrl[model.actuator("drive_L").id] = w
    data.ctrl[model.actuator("drive_R").id] = w


def pitch_up(data):
    """Nose-up pitch, degrees."""
    return math.degrees(math.asin(max(-1.0, min(1.0, data.body("chassis").xmat[6]))))


def tipping(kind, data):
    """Pitch the way this manoeuvre would tip the robot, degrees."""
    return pitch_up(data) * (1 if MANOEUVRES[kind]["tips"] == "backward" else -1)


def tyre_slip(data, v):
    rim = (data.joint("wheel_L").qvel[0] + data.joint("wheel_R").qvel[0]) / 2.0 * R
    return abs(rim - v)


def run(model, data, kind, rate, top=V):
    sign = MANOEUVRES[kind]["sign"]
    command, t0, end = schedule(kind, rate, top)
    start(model, data, kind)
    dt = model.opt.timestep
    x_prev = data.body("chassis").xpos[0]
    x0 = t95 = x_stop = None
    pitch = slip = 0.0
    tipped = False
    while data.time < end:
        drive(model, data, command)
        mujoco.mj_step(model, data)
        x = data.body("chassis").xpos[0]
        v, x_prev = (x - x_prev) / dt, x
        tipped |= abs(tipping(kind, data)) >= TIPPED_DEG
        if data.time < t0:
            continue
        if x0 is None:
            x0 = x
        pitch = max(pitch, tipping(kind, data))
        slip = max(slip, tyre_slip(data, v))
        if kind == "pull":
            if t95 is None and v * sign >= 0.95 * top:
                t95 = data.time
        elif x_stop is None and abs(v) < 0.005:
            x_stop = x
    if kind == "pull":
        reached, travel = 0.95 * top / (t95 - t0), None
    else:
        travel = abs(x_stop - x0)
        reached = top * top / (2.0 * travel)
    return dict(reached=reached, pitch=pitch, slip=slip, tipped=tipped, travel=travel)


def verdict(r):
    if r["tipped"]:
        return "TIPS OVER"
    return "rocks %.1f°, settles" % r["pitch"] if r["pitch"] >= ROCK_DEG else "stays flat"


def cliff_speed(brake, warn=CLIFF_WARN):
    """build-layout-v2.py's cliff arithmetic, and cliff-view.py's: the speed
    whose stop at brake, after the latency, ends inside a warning of warn m."""
    return brake * (-CLIFF_LATENCY + math.sqrt(CLIFF_LATENCY ** 2 + 2 * warn / brake))


def report():
    model, data = build()
    hardest = {}
    for kind, m in MANOEUVRES.items():
        print(m["title"])
        print("  limit                    reached   tyres     pitch   %sresult"
              % ("stops in  " if kind != "pull" else ""))
        for rate in m["rates"]:
            r = run(model, data, kind, rate)
            if rate is None:
                hardest[kind] = r
            stops = "%5.0f mm  " % (r["travel"] * 1000) if r["travel"] is not None else ""
            print("  %-22s %6.2f    %-8s %5.2f°   %s%s"
                  % (describe(rate), r["reached"], "slip" if r["slip"] > SLIP_MS else "grip",
                     r["pitch"], stops, verdict(r)))
        grip = grip_bound(kind, sim_model.TYRE_MU)
        if sim_model.LAYOUT == "v2":
            print("  paper: the tyres slip above %.2f m/s²; on the %s casters alone takes %.2f m/s²"
                  % (grip, "rear" if m["tips"] == "backward" else "front", tip_rate(kind)))
        else:
            print("  paper, caster-stability.py's rules at grip %.1f: %s; it tips %s at %.2f m/s²"
                  % (sim_model.TYRE_MU, "the tyres hold to the tip" if grip is None else
                     "the tyres slip above %.2f m/s²" % grip, m["edge"], tip_rate(kind)))
        print()

    def paper(kind, mu):
        grip = grip_bound(kind, mu)
        return "%6s" % "tip" if grip is None else "%6.2f" % grip

    print("No limit, against the tyres' grip (contacts at MuJoCo's default softness)")
    print("  grip     pull: sim   paper     stop: sim   paper   stops in   worst pitch")
    for mu in GRIPS:
        model, data = build(mu=mu)
        p, s = run(model, data, "pull", None), run(model, data, "stop", None)
        print("  %.1f       %6.2f    %s       %6.2f   %s    %4.0f mm      %4.2f°"
              % (mu, p["reached"], paper("pull", mu), s["reached"], paper("stop", mu),
                 s["travel"] * 1000, max(p["pitch"], s["pitch"])))
    if any(grip_bound("pull", mu) is None for mu in GRIPS):
        print("  tip: the tyres hold to the tip (caster-stability.py's grip_lean()), %s at %.2f m/s²"
              % (MANOEUVRES["pull"]["edge"], tip_rate("pull")))
    print("No limit, against contact softness (grip %.1f)" % sim_model.TYRE_MU)
    print("  time constant   pull     stop    worst pitch")
    for tc in SOFTNESS_S:
        model, data = build(softness=tc)
        p, s = run(model, data, "pull", None), run(model, data, "stop", None)
        print("  %5.3f s        %5.2f    %5.2f      %4.2f°"
              % (tc, p["reached"], s["reached"], max(p["pitch"], s["pitch"])))
    print()

    if sim_model.LAYOUT == "v2":
        stop = hardest["stop"]["reached"]
        print("The cliff stop (build-layout-v2.py): a %.0f mm warning, %.0f ms latency"
              % (CLIFF_WARN * 1000, CLIFF_LATENCY * 1000))
        print("  assumed brake %.2f m/s²: stops in time up to %.2f m/s" % (CLIFF_BRAKE, cliff_speed(CLIFF_BRAKE)))
        print("  the sim's hardest stop %.2f m/s²: up to %.2f m/s" % (stop, cliff_speed(stop)))
        print("  - arithmetic on assumed figures, not a speed limit")
        print()
        print("  caster-stability.py's backward figure, the CG taken on the axle: %.3f m/s²"
              % (G * REAR_BASE / P.CG_MM))
    else:
        cliff_stops(hardest["stop"])
    print("  ASSUMED: rigid robot, no rolling resistance, the driver's speed loop (sim_model.py)")


def cliff_stops(at_brief):
    """v3's cliff stop: the sim's hardest stop from the brief's speed and from
    the cruise cap, against each warning params.py's cliff sensors give; what
    each warning needs from the cruise cap; and the stop from it ramped at the
    controller's cap, with the latency each warning leaves it."""
    model, data = build()
    cap = D.CRUISE_CAP_MS
    stops = ((V, "the brief's", at_brief),
             (cap, "the cruise cap (decisions.CRUISE_CAP_MS)", run(model, data, "stop", None, top=cap)))
    hows = " / ".join(how for how, _w in CLIFF_WARNS)
    print("The cliff stop (params.cliff_floor(), cliff-view.py's contact patches): each sensor turned"
          " %.0f° forward meets the floor at X %.1f, %.0f ms latency (params.TOF_LATENCY)"
          % (P.CLIFF_AIM_SET, CLIFF_FLOOR, CLIFF_LATENCY * 1000))
    print("  the warning ahead of the front casters' contact patches: %s mm with them %s"
          % (" / ".join("%.1f" % (w * 1000) for _how, w in CLIFF_WARNS), hows))
    for top, words, r in stops:
        print("  the sim's hardest stop from %.2f m/s, %s: %.2f m/s² in %.0f mm; it ends inside"
              " the warning from %s m/s"
              % (top, words, r["reached"], r["travel"] * 1000,
                 " / ".join("%.2f" % cliff_speed(r["reached"], w) for _how, w in CLIFF_WARNS)))
    skid = all(r["slip"] > SLIP_MS for _top, _words, r in stops)
    print("  each %s" % ("skids the drive tyres: grip sets it, so it is the hardest stop the tyres give and the"
                         " best case for distance, not a stop the controller commands" if skid else
                         "holds the drive tyres to the floor: the motors set it, not grip"))
    print("  params.SIM_STOP_A, %.2f m/s², the stop from 0.80 m/s as build-layout-v3.py and cliff-view.py"
          " take it, against the warning: from %s m/s"
          % (P.SIM_STOP_A, " / ".join("%.2f" % cliff_speed(P.SIM_STOP_A, w) for _how, w in CLIFF_WARNS)))
    for note in P.stale(("SIM_STOP_A", at_brief["reached"], 0.005)):
        print(note)
    # The steady deceleration that ends inside a warning after the latency.
    rooms = [w - cap * CLIFF_LATENCY for _how, w in CLIFF_WARNS]
    assert min(rooms) > 0.0, "a warning is used up by the latency alone"
    needs = [cap * cap / (2.0 * room) for room in rooms]
    hardest = stops[1][2]["reached"]
    short = [how for (how, _w), need in zip(CLIFF_WARNS, needs) if need > hardest]
    print("  from the cruise cap, after the %.0f ms ASSUMED latency, the warning with them %s needs %s m/s²;"
          " the sim's tyres give %.2f at the ASSUMED grip %.1f%s"
          % (CLIFF_LATENCY * 1000, hows, " / ".join("%.2f" % need for need in needs), hardest,
             sim_model.TYRE_MU, ": the %s ones need more" % " and ".join(short) if short else ""))
    ramped = run(model, data, "stop", P.ACCEL_CAP_MS2, top=cap)
    left = ["%.0f" % (1000 * (w - ramped["travel"]) / cap) if w > ramped["travel"] else "none"
            for _how, w in CLIFF_WARNS]
    print("  ramped down from the cruise cap at the controller's cap, params.ACCEL_CAP_MS2 %.2f m/s²: %.2f m/s²"
          " in %.0f mm, the tyres %s; that leaves the stop path %s ms of latency inside the warning"
          " (%.0f ms ASSUMED)"
          % (P.ACCEL_CAP_MS2, ramped["reached"], ramped["travel"] * 1000,
             "slipping" if ramped["slip"] > SLIP_MS else "gripping", " / ".join(left), CLIFF_LATENCY * 1000))
    print("  - arithmetic on assumed figures, not a speed limit")
    print()
    tip = math.degrees(math.atan2(MANOEUVRES["pull"]["reach"], P.CG_MM))
    print("  caster-stability.py's backward figure, over the drive axle: %.3f m/s²" % tip_rate("pull"))
    print("  its cap's rule, the backward demand on a 1:12 ramp held 1.5x inside the %.2f° tip: %.2f m/s²;"
          " params.ACCEL_CAP_MS2 is %.2f" % (tip, stability.accel_for_demand(tip / 1.5), P.ACCEL_CAP_MS2))


def view(name, close_at=None, video=None):
    kind, rate = cases()[name]
    m = MANOEUVRES[kind]
    model, data = build()
    command, _, end = schedule(kind, rate)
    if video and close_at is None:
        close_at = end
    start(model, data, kind)
    state = {"x": data.body("chassis").xpos[0], "t": 0.0, "v": 0.0, "worst": 0.0}

    def control(mm, d):
        drive(mm, d, command)

    def overlay(d):
        dt = d.time - state["t"]
        if dt > 0:
            state["v"] = (d.body("chassis").xpos[0] - state["x"]) / dt
        state["x"], state["t"] = d.body("chassis").xpos[0], d.time
        pitch = tipping(kind, d)
        state["worst"] = max(state["worst"], pitch)
        tyres = "slipping" if tyre_slip(d, state["v"]) > SLIP_MS else "gripping"
        return ("%s\nLimit\nSpeed\nTyres\nPitch now / worst\nTips over at" % m["title"],
                "\n%s\n%.2f m/s\n%s\n%.1f° / %.1f°\n%.0f°+ (%s)"
                % (describe(rate), abs(state["v"]), tyres, pitch, state["worst"],
                   math.degrees(math.atan(m["reach"] / P.CG_MM)), m["edge"]))

    # Side-on, following the robot.
    sim_run.play(model, data, control, overlay,
                 camera=((0.0, 0.0, 0.8), 2.9, 90.0, -5.0, model.body("chassis").id),
                 close_at=close_at, video=video)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", choices=sorted(cases()), metavar="CASE", help="watch one case")
    ap.add_argument("--list", action="store_true", help="list the case names")
    ap.add_argument("--video", metavar="FILE", help="with --view: record an .mp4 instead of opening the viewer")
    args = ap.parse_args()
    if args.list:
        for name, (kind, rate) in cases().items():
            print("%-14s %s, %s" % (name, kind, describe(rate)))
    elif args.view:
        view(args.view, video=args.video)
    else:
        report()


if __name__ == "__main__":
    main()
