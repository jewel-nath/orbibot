"""Every joint in the robot: what holds it, what its thread gives, and what
its fasteners weigh - read from the model.

Run:  python chassis/studies/fastener-scheme.py    (plain python - no FreeCAD)

build-layout-v3.py records every joint the model makes (build/v3/fixings.py)
and writes the records into print-geometry.json: the parts each one passes,
its fastener's size, count and kind, how deep it threads, the assembly step
and the study that checks it. This reads them and types no joint of its own.
The build also writes what holds each part, so a part no joint holds is
listed open here rather than forgotten, with what its fixing waits on as
the build's recording gives it.

Four things come out of it:

  THE JOINTS, counted from the model, each with the study that checks it.
  A study whose script is not written yet, or a frozen layout's, which
  never saw this model's joint, is named but not counted as a check.

  THE THREAD EACH TAPPED JOINT GIVES, at its own size. A thread in the
  robot's own metal must not strip before its screw is preloaded:
  mast-foot-fixing.py's expression, imported rather than retyped.

  WHAT A HOST COULD GIVE a joint not yet designed, at M6. Every printed wall
  and the column tube are too thin to tap, and an insert does not rescue
  PETG.

  WHAT THE FASTENERS WEIGH, AND WHERE. The build draws every fastener the
  robot is bought with and weighs it as steel where it stands, so the mass
  budget and every CG figure carry them. A product's own - the motor's axle
  nut, the caster's stem, the LiDAR's screws - is in its product's mass.

WHAT IT IS NOT. It selects no grade beyond the class 8.8 the studies
assume, sets no torque and checks no joint's load: each joint's study does
that. A joint the model does not make is not here. The open list catches a
part with no joint at all, not one that needs a second.
"""

import importlib.util
import io
import json
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import part_mass


def model():
    """print-geometry.json, as build-layout-v3.py wrote it."""
    with open(paths.PRINT_GEOMETRY) as f:
        return json.load(f)


def standing(study):
    """How the study a joint names stands: "run", a live script that checks
    it; "pending", a script not written yet, a later step of the chassis
    plan; or "frozen", a frozen layout's script, which never saw this
    model's joint."""
    if not study:
        return "none"
    for folder, rel in ((paths.STUDIES, "chassis/studies/"),
                        (paths.BUILD, "chassis/build/")):
        if os.path.exists(os.path.join(folder, study + ".py")):
            return "frozen" if paths.frozen_doc(rel + study + ".md") else "run"
    return "pending"


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The thread arithmetic is mast-foot-fixing.py's, imported, not retyped:
# skirt-fixing.py and shell-fixing.py take it from here.
mf = _study("mast-foot-fixing")

BOLT_D = mf.BOLT_D                  # 6.0 mm, the size the host sweep prices
PRELOAD_FRAC = mf.PRELOAD_FRAC      # 0.70 of proof, the usual target
THREAD_FACTOR = mf.THREAD_FACTOR    # 0.5 x pi x d x Le, the conservative end
PROOF_MPA = mf.GRADE[1]             # class 8.8
PETG_F = mf.PETG_F                  # 45 MPa, ASSUMED, the low end of 45-53

AL = P.MATERIALS["6061-T6 aluminium"]
AL_SHEAR = 0.577 * AL["yield_mpa"]  # von Mises, as caster-dropout-fixing has
PETG_SHEAR = 0.577 * PETG_F         # the same rule on a material it fits less

# Every distinct thing a fastener could thread into, with the thickness the
# model gives it. (host, material, mm, where the thickness comes from)
HOSTS = [
    ("spine plate", "6061", P.SPINE_T, "params.SPINE_T"),
    ("dropout plate", "6061", P.BRK_T, "params.BRK_T"),
    ("tie bracket leg", "6061", P.TIE_T, "params.TIE_T"),
    ("base plug flange", "6061", P.PLUG_T, "params.PLUG_T"),
    ("deck 1 sheet", "6061", P.DECK_T, "params.DECK_T, ADR-0004"),
    ("column wall", "6061", P.COL_WALL, "params.COL_WALL"),
    ("skirt panel wall", "PETG", P.SKIRT_T, "params.SKIRT_T"),
    ("skirt foot flange", "PETG", P.SKIRT_FLANGE_T, "params.SKIRT_FLANGE_T"),
    ("base lid plate", "PETG", P.LID_T, "params.LID_T"),
    ("skirt lid seat", "PETG", P.SKIRT_SEAT_T, "params.SKIRT_SEAT_T"),
    ("mast cover wall", "PETG", P.MAST_COVER_T, "params.MAST_COVER_T"),
    ("head shell wall", "PETG", P.HEAD_WALL, "params.HEAD_WALL"),
    ("fork column plug", "6061", P.FORK_PLUG_T, "params.FORK_PLUG_T"),
    ("plug spigot", "6061", P.FORK_CROSS_LE, "params.FORK_CROSS_LE"),
    ("base plug spigot", "6061", P.PLUG_CROSS_LE, "params.PLUG_CROSS_LE"),
    ("D435 tongue", "6061", P.D435_TONGUE_W / 2, "params.D435_TONGUE_W"),
    ("driver upright web", "6061", P.DRV_WEB_T, "params.DRV_WEB_T"),
]

# A rivnut and a heat-set insert both replace the host's own thread with a
# longer one. These are the engagements they GIVE at M6, params.py's typical
# parts, both ASSUMED rather than a selection.
RIVNUT_LE = P.RIVNUT["M6"]["le"]
INSERT_LE = P.INSERT["M6"]["le"]


def matches(pattern, name):
    """fixings.matches, which imports FreeCAD: a pattern ending in '_' stands
    for either side's part."""
    return name.startswith(pattern) if pattern.endswith("_") \
        else name == pattern


def preload_n(size="M6"):
    """What a class 8.8 bolt of that size is normally tightened to, N."""
    return PRELOAD_FRAC * PROOF_MPA * P.thread(size)["As"]


def strip_n(engagement, material, size="M6"):
    """Force that strips a tapped thread of that engagement, in newtons.

    mast-foot-fixing.py's expression: a conservative half of the pitch
    cylinder shears, at the host material's shear strength.
    """
    shear = AL_SHEAR if material == "6061" else PETG_SHEAR
    return THREAD_FACTOR * math.pi * P.thread(size)["d"] * engagement * shear


def tappable(thickness, material):
    """Can this host hold a TAPPED M6 at full preload? (ratio, verdict)."""
    ratio = strip_n(thickness, material) / preload_n()
    return ratio, ratio >= 1.0


def options(thickness, material):
    """What can actually make the thread here, cheapest first."""
    out = []
    if tappable(thickness, material)[1]:
        out.append("tap it")
    out.append("nut + washer")
    if material == "6061" and thickness <= 4.0:
        out.append("rivnut")
    if material == "PETG":
        out.append("heat-set insert")
    return out


def fasteners(data, joint):
    """A joint's drawn fasteners: each is named for its joint."""
    return [n for n in data["families"]["fixings"]
            if n.split("_")[0] == joint]


def threads(data):
    """Each tapped joint as (name, size, engagement, host, ratio or None,
    what threads it): the ratio of its strip force to its screw's preload
    where the thread is the robot's own 6061."""
    out = []
    for j in data["joints"]:
        if j["kind"] != "tapped":
            continue
        host = next(p for p, role in j["parts"] if role == "tap")
        rho = part_mass.METAL.get(host)
        if rho == part_mass.AL6061:
            ratio, what = (strip_n(j["engage"], "6061", j["size"])
                           / preload_n(j["size"])), "6061"
        elif rho == part_mass.STEEL:
            ratio, what = None, "the rivnut's own"
        elif rho == part_mass.BRASS:
            ratio, what = None, "the insert's own"
        else:
            ratio, what = None, "the product's own"
        out.append((j["name"], j["size"], j["engage"], host, ratio, what))
    return out


def weighed(data):
    """(how many, kg, CG Z, CG X) of the fasteners the model weighs."""
    parts = data["parts"]
    names = [n for j in data["joints"] for n in fasteners(data, j["name"])
             if parts[n]["kg"]]
    m = sum(parts[n]["kg"] for n in names)
    return (len(names), m, sum(parts[n]["kg"] * parts[n]["z"] for n in names)
            / m, sum(parts[n]["kg"] * parts[n]["x"] for n in names) / m)


def unheld(data):
    """The parts no joint holds, by the family that drew them."""
    fixings = set(data["families"]["fixings"])
    out = []
    for family, names in data["families"].items():
        rest = [n for n in names
                if n not in fixings and n not in data["held"]]
        if rest:
            out.append((family, rest))
    return out


def open_reasons():
    """(how many parts the build counts no joint holding, and what each
    open fixing waits on as it records it), from the build's recording:
    the reasons live in the build's own fixings module, which needs CAD."""
    with io.open(paths.MODEL_RECORDING, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for k, line in enumerate(lines):
        if line.strip().startswith("held by no joint"):
            count = int(line.split("joint")[1].split()[0])
            rest = []
            for more in lines[k + 1:]:
                if not more.startswith(" " * 21):
                    break
                rest.append(more.strip())
            # the list of names, then each reason from its own line on
            starts = [i for i, r in enumerate(rest) if ", each:" in r]
            reasons = [" ".join(rest[i:j]) for i, j
                       in zip(starts, starts[1:] + [len(rest)])]
            return count, reasons
    raise SystemExit("the recording has no 'held by no joint' block")


def main():
    data = model()
    joints, parts = data["joints"], data["parts"]
    print("")
    print("=" * 72)
    print("  EVERY JOINT IN THE MODEL: WHAT HOLDS IT, AND WHAT IT WEIGHS")
    print("=" * 72)
    drawn = [j for j in joints if j["drawn"]]
    n_all = sum(j["count"] for j in joints)
    n_drawn = sum(j["count"] for j in drawn)
    open_parts = sum(len(ns) for _f, ns in unheld(data))
    print("  the model's joints         %d, %d fasteners"
          % (len(joints), n_all))
    print("  drawn                      %d joints, %d fasteners"
          % (len(drawn), n_drawn))
    print("  not drawn, a product's own %s"
          % ", ".join(j["name"] for j in joints if not j["drawn"]))
    print("  weighed                    %d fasteners; the motor's axle nuts"
          % weighed(data)[0])
    print("                             are drawn, and in its own mass")
    stands = dict((j["name"], standing(j["study"])) for j in joints)
    print("  each checked by a study    %d of %d"
          % (sum(1 for s in stands.values() if s == "run"), len(joints)))
    waits = {"pending": "waits on %s, not written yet",
             "frozen": "names %s, a frozen layout's, not this one's",
             "none": "names no study%s"}
    for j in joints:
        if stands[j["name"]] != "run":
            print("    %-14s %s" % (j["name"], waits[stands[j["name"]]]
                                    % (j["study"] or "")))
    print("  parts no joint holds       %d, listed at the end" % open_parts)

    print("")
    print("-" * 72)
    print("  THE JOINTS, as build-layout-v3.py records them")
    print("-" * 72)
    print("  %-14s %3s %-6s %-7s %5s  %s"
          % ("joint", "n", "size", "kind", "g", "checked by"))
    for j in joints:
        g = 1000.0 * sum(parts[n]["kg"] for n in fasteners(data, j["name"]))
        print("  %-14s %3d %-6s %-7s %5s  %s"
              % (j["name"], j["count"], j["size"], j["kind"],
                 "%.0f" % g if g else "-", (j["study"] or "NONE") + (
                     "" if stands[j["name"]] == "run"
                     else ", " + stands[j["name"]])))

    print("")
    print("-" * 72)
    print("  THE THREAD EACH TAPPED JOINT GIVES, at its own size")
    print("-" * 72)
    print("  a thread in the robot's own 6061 must not strip before its screw")
    print("  is preloaded to %.0f %% of its class 8.8 proof: mast-foot-fixing's"
          % (PRELOAD_FRAC * 100.0))
    print("  expression, on every tapped joint in the model.")
    print("")
    print("  %-14s %-6s %8s  %-15s %s"
          % ("joint", "size", "engages", "into", "strips at, vs preload"))
    rows = threads(data)
    for name, size, engage, host, ratio, what in rows:
        if ratio is None:
            tail = what
        else:
            tail = "%5.2f kN, %.2fx" % (
                strip_n(engage, "6061", size) / 1000.0, ratio)
        print("  %-14s %-6s %5.1f mm  %-15s %s"
              % (name, size, engage, host, tail))
    ours = [(r, n) for n, _s, _e, _h, r, _w in rows if r is not None]
    least, least_name = min(ours)
    print("")
    print("  the least is %s, at %.2fx: %s" % (
        least_name, least,
        "every thread in 6061 holds\n  its screw's full preload" if least >= 1.0
        else "!! A THREAD STRIPS BEFORE\n  ITS SCREW IS PRELOADED"))

    print("")
    print("-" * 72)
    print("  WHAT A HOST COULD GIVE A NEW JOINT, at M%.0f" % BOLT_D)
    print("-" * 72)
    print("  a tapped thread must not strip before the bolt is preloaded to")
    print("  %.0f %% of proof, which is %.2f kN at M%.0f."
          % (PRELOAD_FRAC * 100.0, preload_n() / 1000.0, BOLT_D))
    print("")
    print("  %-20s %5s %7s %9s %8s  %s"
          % ("host", "mm", "x D", "strips at", "vs load", "what works"))
    for name, mat, t, _src in HOSTS:
        ratio, ok = tappable(t, mat)
        print("  %-20s %5.1f %6.2fx %7.2f kN %7.2fx  %s"
              % (name, t, t / BOLT_D, strip_n(t, mat) / 1000.0, ratio,
                 ", ".join(options(t, mat))))
    print("")
    thin = [n for n, m, t, _s in HOSTS if not tappable(t, m)[1]]
    print("  !! %d OF %d HOSTS CANNOT BE TAPPED AT M%.0f."
          % (len(thin), len(HOSTS), BOLT_D))
    for line in textwrap.wrap(", ".join(thin) + ".", 64):
        print("     " + line)
    print("     It is not one part's problem: EVERY printed wall in the robot")
    print("     and the column tube are in the same position, and a thin")
    print("     6061 host can take a rivnut where the PETG ones want a")
    print("     heat-set insert - a different part, a different tool and a")
    print("     different failure mode.")
    print("     A rivnut gives %.0f mm of engagement and an insert %.1f:"
          % (RIVNUT_LE, INSERT_LE))
    short = []
    for label, le, mat in (("rivnut in 6061", RIVNUT_LE, "6061"),
                           ("insert in PETG", INSERT_LE, "PETG")):
        r = strip_n(le, mat) / preload_n()
        print("       %-18s %.2f kN, %.2fx the preload  %s"
              % (label, strip_n(le, mat) / 1000.0, r,
                 "clears it" if r >= 1.0 else "STILL SHORT"))
        if r < 1.0:
            short.append((label, r))
    if short:
        print("")
        print("  !! AND AN INSERT DOES NOT RESCUE PETG.")
        need = preload_n() / (THREAD_FACTOR * math.pi * BOLT_D * PETG_SHEAR)
        for label, r in short:
            print("       %s reaches %.2fx. A full M%.0f preload would want"
                  % (label, r, BOLT_D))
            print("       %.0f mm of engagement in PETG, against the %.1f an"
                  % (need, INSERT_LE))
            print("       insert gives and the %.1f mm the wall even is."
                  % min(t for _n, m, t, _s in HOSTS if m == "PETG"))
        print("     SO A BIGGER THREAD IS NOT THE ANSWER FOR PETG, and nor")
        print("     is a smaller one: shell-fixing.py finds a smaller bolt buys")
        print("     exactly 2x where the wall is 13x short. skirt-fixing.py's")
        print("     %s works because its thread is in METAL, deck 1's."
              % P.SKIRT_BOLT_M)

    print("")
    print("-" * 72)
    print("  WHAT THE FASTENERS WEIGH, AND WHERE")
    print("-" * 72)
    count, fm, fz, fx = weighed(data)
    m, z, x = P.ROBOT_KG, P.CG_MM, P.CG_X_MM
    print("  the build weighs every drawn fastener as steel at %.2f g/cm3,"
          % part_mass.STEEL)
    print("  by its own solid, where it stands; a shank drawn at its full")
    print("  diameter overstates a thread a little.")
    print("  %d fasteners weigh %.3f kg, %.1f %% of the %.2f kg robot,"
          % (count, fm, 100.0 * fm / m, m))
    print("  their CG at Z %.0f mm and X %+.0f mm." % (fz, fx))
    by = sorted(((sum(parts[n]["kg"] for n in fasteners(data, j["name"])),
                  j["name"]) for j in joints), reverse=True)
    for line in textwrap.wrap("heaviest: %s." % ", ".join(
            "%s %.0f g" % (name, 1000.0 * kg) for kg, name in by[:4]), 68):
        print("  " + line)
    bare = m - fm
    bare_z, bare_x = (m * z - fm * fz) / bare, (m * x - fm * fx) / bare
    print("  without them the robot would be %.2f kg, CG Z %.1f, X %+.2f:"
          % (bare, bare_z, bare_x))
    print("  they take the CG %.1f mm %s and %.2f mm %s."
          % (abs(z - bare_z), "down" if z < bare_z else "up",
             abs(x - bare_x), "forward" if x > bare_x else "back"))

    print("")
    print("-" * 72)
    print("  PARTS NO JOINT HOLDS")
    print("-" * 72)
    print("  a part is held by a joint that passes it, by one that carries")
    print("  it (a product's own pieces, the pads a hold-down clamps), or by")
    print("  deck 1's hold-downs. These have none yet:")
    for family, names in unheld(data):
        for k, line in enumerate(textwrap.wrap(", ".join(names), 53)):
            print("    %-12s %s" % ("" if k else family, line))
    count, reasons = open_reasons()
    open_names = [n for _f, ns in unheld(data) for n in ns]
    assert count == len(open_names), \
        "the build counts %d parts no joint holds, this %d" % (
            count, len(open_names))
    print("  the build counts %d too, and records what waits:" % count)
    for reason in reasons:
        for k, line in enumerate(textwrap.wrap(reason, 64)):
            print("    %s%s" % ("" if not k else "  ", line))
    print("  !! Their fixings are open, and so is what those fixings weigh.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  it selects no grade beyond the class 8.8 the studies assume and")
    print("  no torque, and checks no joint's load: the study each row")
    print("  names does. The joints are the model's, so one the model does")
    print("  not make is not here; the open list catches a part with no")
    print("  joint at all, not one that needs a second. PETG at %.0f MPa is"
          % PETG_F)
    print("  ASSUMED, the low end of 45-53, and every PETG figure moves")
    print("  with it. The rivnut and insert engagements are typical parts,")
    print("  not chosen ones.")
    print("=" * 72)


if __name__ == "__main__":
    main()
