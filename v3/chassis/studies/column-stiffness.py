"""The column's stiffness has a number and no requirement. What holds it?

Run:  python chassis/studies/column-stiffness.py   (plain python - no FreeCAD)

build-layout-v3.py prints the column's stiffness, the head's sway at the
collision deceleration and the first mode on every run, and until 2026-09-20
none of those phrases appeared in any document - the build scripts printed to
nobody. build-layout-v3.md records them now. This asks what they mean.

TWO INDEPENDENT COMPUTATIONS OF THE SAME THING. Everything here is worked from
params.py rather than read from the recording, so the agreement with what
build-layout-v3.py prints is the check - a second route to the stiffness
through a different file. Where they differ, they differ by the tip-mass
assumption and this says by how much.

WHAT IS MISSING IS NOT A NUMBER, IT IS A CRITERION. The layout build sweeps head
height against TIPPING and has a pass/fail for it - the base ran out at 1800 mm
until the lid lowered the CG on 2026-09-22; the tilt fork drawn the same day
put the taller rows back into failure. It sweeps
nothing against stiffness, because no requirement exists to sweep against. This computes the sweep and says plainly that nothing here can
call it pass or fail.

No damping is modelled anywhere, and nothing is measured.
"""

import io
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

ALU = P.MATERIALS["6061-T6 aluminium"]


def from_recording():
    """The layout build's own three figures, READ from its recording.

    They were literals here until 2026-09-22 - 25.6, 19.2 and 0.4 - so the
    "second route" compared a live computation against three typed numbers
    and went on saying they agreed exactly after the column moved. A check
    that cannot notice the thing it checks is not one.

    Matched by UNIT, not by position: a digit scan of that line picks up the
    2 in "m/s2" as a number of its own.
    """
    path = paths.MODEL_RECORDING
    with open(path) as f:
        for line in f:
            if "column stiffness" not in line:
                continue
            got = []
            for unit in ("([0-9.]+) N/mm", "([0-9.]+) Hz",
                         "([0-9.]+) mm head sway"):
                m = re.search(unit, line)
                if not m:
                    raise SystemExit("no %s in the recording" % unit)
                got.append(float(m.group(1)))
            return got[0], got[1], got[2]
    raise SystemExit("column stiffness is not in the recording")


def tallest_spare():
    """The layout build's own front-support spare at the tallest head, mm.

    Typed as "2.1 mm" in three places here until 2026-09-22, and the fork
    made it NEGATIVE - so three sentences went on saying every row passes
    while the build printed that three do not. Same disease as the three
    stiffness literals above, and the same cure.
    """
    path = paths.MODEL_RECORDING
    with open(path) as f:
        for line in f:
            if "front support spare" not in line:
                continue
            m = re.search(r"is (-?[0-9.]+) mm of ([0-9.]+)", line)
            if not m:
                raise SystemExit("the spare line changed shape")
            return float(m.group(1)), float(m.group(2))
    raise SystemExit("the front support spare is not in the recording")

# The collision case the layout build quotes its sway at: 0.8 m/s into a rigid
# wall over 50 mm. params.py owns the reasoning; this is the same case.
CRASH_A = 6.4                     # m/s2

# Top road speed, from the baseline. The wheel's rotation frequency at this
# speed is the lowest thing that excites the column continuously.
ROAD_V = 0.8                      # m/s

# Head heights the layout build already sweeps for tipping, so the two sweeps
# can be read side by side.
HEADS = (1200, 1300, 1400, 1500, 1600, 1700, 1800)


def second_moment():
    """I of the square tube, mm4."""
    a, t = P.COL_SIDE, P.COL_WALL
    return (a ** 4 - (a - 2.0 * t) ** 4) / 12.0


def tube_area():
    """Cross-sectional area of the tube wall, mm2."""
    a, t = P.COL_SIDE, P.COL_WALL
    return a * a - (a - 2.0 * t) ** 2


def length(head_z):
    """Free length of the column for a head at that height: from the base
    plug's upper cross bolts, below which the spigot holds the tube."""
    return (head_z - P.COL_TOP_GAP) - P.COL_FREE_Z0


def stiffness(head_z):
    """Tip stiffness of the cantilever, N/mm. 3EI/L**3, nothing subtler."""
    return 3.0 * ALU["e_mpa"] * second_moment() / length(head_z) ** 3


def head_kg():
    """Everything the model puts above the column's top, from the model.

    Not typed: the layout build writes model-volumes.json and this reads it, so
    a part added to the head changes this without anyone remembering to.
    """
    parts = json.load(io.open(paths.MODEL_VOLUMES, encoding="utf-8"))["parts"]
    top = P.HEAD_Z - P.COL_TOP_GAP
    return sum(q["kg"] for q in parts.values() if q["z"] >= top)


def tube_kg(head_z):
    """The column's own mass at that length."""
    return tube_area() * length(head_z) * (ALU["density"] / 1000.0) / 1000.0


def effective_kg(head_z):
    """Tip mass for the first mode: the head plus 33/140 of the tube.

    A cantilever's own mass does not all move at the tip. The Rayleigh
    factor for the first mode of a uniform cantilever with a tip mass is
    33/140 - a textbook result, not a project decision, and it is the only
    assumption between the model's masses and the frequency below.
    """
    return head_kg() + (33.0 / 140.0) * tube_kg(head_z)


def frequency(head_z):
    """First bending mode, Hz."""
    return math.sqrt(stiffness(head_z) * 1000.0
                     / effective_kg(head_z)) / (2.0 * math.pi)


def sway(head_z, accel=CRASH_A):
    """Static tip deflection under that deceleration, mm."""
    return effective_kg(head_z) * accel / stiffness(head_z)


def wheel_hz():
    """How often a drive wheel turns at road speed."""
    dia = 2.0 * P.AXLE_Z / 1000.0
    return ROAD_V / (math.pi * dia)


def main():
    print("")
    print("=" * 72)
    print("  THE COLUMN HAS A STIFFNESS AND NO REQUIREMENT")
    print("=" * 72)
    print("  %.0f x %.0f x %.0f square tube, 6061-T6, Z %.0f to %.0f; free above"
          % (P.COL_SIDE, P.COL_SIDE, P.COL_WALL, P.COL_Z0,
             P.HEAD_Z - P.COL_TOP_GAP))
    print("  the base plug's upper cross bolts at Z %.0f" % P.COL_FREE_Z0)
    print("  I = %.0f mm4, free length %.0f mm, E = %.0f MPa"
          % (second_moment(), length(P.HEAD_Z), ALU["e_mpa"]))
    print("")
    print("  WORKED FROM params.py, NOT READ FROM THE RECORDING - so the")
    print("  agreement below is a second route to the same number:")
    print("")
    print("    %-26s %12s %12s" % ("", "here", "the build"))
    bl_k, bl_f, bl_sway = from_recording()
    print("    %-26s %10.2f N/mm %9.1f N/mm"
          % ("tip stiffness", stiffness(P.HEAD_Z), bl_k))
    print("    %-26s %12.2f %12.1f"
          % ("first mode, Hz", frequency(P.HEAD_Z), bl_f))
    print("    %-26s %10.2f mm %10.1f mm"
          % ("sway at %.1f m/s2" % CRASH_A, sway(P.HEAD_Z), bl_sway))
    print("")
    print("  the stiffness agrees to %.1f %%. The frequency is %.1f %% apart,"
          % (abs(stiffness(P.HEAD_Z) - bl_k) / bl_k * 100.0,
             abs(frequency(P.HEAD_Z) - bl_f) / bl_f * 100.0))
    print("  which is the tip mass: the model puts %.3f kg above the column"
          % head_kg())
    print("  top and a cantilever adds 33/140 of its own %.2f kg at the tip,"
          % tube_kg(P.HEAD_Z))
    print("  for %.3f kg. The build's own figure is near but not the"
          % effective_kg(P.HEAD_Z))
    print("  same, and neither file says which parts it counted.")

    print("")
    print("-" * 72)
    print("  WHAT ACTUALLY SHAKES IT")
    print("-" * 72)
    print("  drive wheel at %.1f m/s          %.2f Hz" % (ROAD_V, wheel_hz()))
    print("  motor at %.0f RPM continuous     %.2f Hz"
          % (160.0, 160.0 / 60.0))
    print("  the first mode                  %.1f Hz" % frequency(P.HEAD_Z))
    print("")
    print("  So the mode sits %.0f times the wheel's rotation and %.0f times"
          % (frequency(P.HEAD_Z) / wheel_hz(),
             frequency(P.HEAD_Z) / (160.0 / 60.0)))
    print("  the motor's. Nothing periodic on this robot comes near it.")
    print("  !! A STEP IS NOT PERIODIC. Rolling a %.0f mm cable protector at"
          % 20.0)
    print("  %.1f m/s is an impulse, and an impulse excites every mode there"
          % ROAD_V)
    print("  is. What decides how long the head then rings is DAMPING, and no")
    print("  damping is modelled anywhere in this repo.")

    print("")
    print("-" * 72)
    print("  AND HEAD HEIGHT COSTS MORE HERE THAN IT COSTS THE BASE")
    print("-" * 72)
    spare, has = tallest_spare()
    print("  The layout build sweeps the same heights against TIPPING and")
    print("  has a pass/fail. The lid and the shorter column had bought")
    print("  every row a pass; the tilt fork drawn on 2026-09-22 took it")
    if spare >= 0.0:
        print("  back at the top - the tallest now has %.1f mm of %.0f."
              % (spare, has))
    else:
        print("  back at the top - the tallest now needs %.1f mm MORE than"
              % -spare)
        print("  the %.0f mm of front support it has." % has)
    print("  Stiffness goes as 1/L^3, so it falls away faster still - and")
    print("  there is nothing to fail against.")
    print("")
    print("    %6s %7s %10s %9s %9s" % ("head", "L mm", "k N/mm", "f Hz",
                                        "sway mm"))
    for hz in HEADS:
        print("    %6d %7.0f %10.2f %9.2f %9.2f"
              % (hz, length(hz), stiffness(hz), frequency(hz), sway(hz)))
    k0, k1 = stiffness(HEADS[0]), stiffness(HEADS[-1])
    print("")
    print("  over that range the stiffness falls %.1f times, the mode drops"
          % (k0 / k1))
    print("  from %.1f Hz to %.1f, and the sway grows %.1f times - while the"
          % (frequency(HEADS[0]), frequency(HEADS[-1]),
             sway(HEADS[-1]) / sway(HEADS[0])))
    print("  tipping check goes from comfortable to %.1f mm of spare."
          % spare)
    print("  Even at %d mm the mode is still %.0f times the wheel, so this is"
          % (HEADS[-1], frequency(HEADS[-1]) / wheel_hz()))
    print("  NOT a resonance finding. It is a missing criterion: no document")
    print("  says how much head sway is acceptable, or how low a first mode")
    print("  may go, so none of these rows can be called pass or fail.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  no damping, no measurement, no test, and no limit is proposed.")
    print("  The column is treated as a uniform cantilever built in at the")
    print("  base plug's upper cross bolts: the plug's own give - the bolts'")
    print("  clearance and the spigot's fit - the deck under it and the")
    print("  bracket at the top are all taken as rigid, and none of them is.")
    print("  The head is a point mass at the column's top, not at Z %.0f"
          % P.HEAD_Z)
    print("  where it actually sits, so the real sway is larger than this.")
    print("  The %.1f m/s2 is the collision case, not a driving load." % CRASH_A)
    print("=" * 72)


if __name__ == "__main__":
    main()
