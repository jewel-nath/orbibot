# FROZEN with v2. chassis/studies/lidar-mount.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=9d863ef50745
# See build/v2/README.md.
"""How the LiDAR is held: on its adapter, bolted through the lid to its
pedestal (ADR-0024).

The A1M8 is screwed up into its own legs to a 6061 adapter plate on the
bench. The adapter stands on BaseLid_F and is bolted down through it, by four
M4 outside the LiDAR's body, into the pedestal's top flange, to nuts held on
washers in blocks under it. The pedestal is a printed tube from deck 1, its
foot a tab bolted into deck 1's thread behind the bumper's slide room.

This holds each part of that path to a push across the LiDAR, at its body's
mid-height, as large as the restrained shove (params.SHOVE_N): what the
LiDAR's own screws are asked, the adapter's bolts, and the pedestal alone,
which is the bound where the lid takes none of it. The lid takes most, in its
own plane, and the skirt FEA holds it. And it prices what the pedestal takes
when the lid moves over deck 1, as it does under a wall, so that the FEA's
movement can be held to it.

WHAT IS BORROWED. PETG's figures and the bolt grade are mast-foot-fixing.py's;
the washer's pull-through and the foot bolt's allowance, prying included, are
skirt-fixing.py's.

Standalone: imports no CAD. Reads params.py and the sibling studies.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import params as P
import part_mass


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mf = _study("mast-foot-fixing")
sf = _study("skirt-fixing")

PETG_F, ACROSS = mf.PETG_F, mf.PETG_INTERLAYER
E_PETG = part_mass.E_PETG
GRADE_PROOF = mf.GRADE[1]        # class 8.8
NEED = D.SKIRT_PANEL_MIN         # held without yield, as the shove is
PUSH = P.SHOVE_N

Z_DECK = P.DECK_Z + P.DECK_T
Z_FLANGE = P.LID_Z0 - P.SKIRT_SEAT_T         # the pedestal flange's underside
Z_PUSH = P.LIDAR_Z0 + P.LIDAR_BODY_H / 2.0
LEVER = Z_PUSH - P.LID_Z1                     # over the adapter's underside
R_OUT = P.LIDAR_PEDESTAL_R
R_IN = R_OUT - P.LIDAR_PEDESTAL_WALL
TUBE_L = Z_FLANGE - Z_DECK
TUBE_I = math.pi * (R_OUT ** 4 - R_IN ** 4) / 4.0
TUBE_Z = TUBE_I / R_OUT


def foot_allowed():
    """The applied tension one foot bolt takes, prying included. The tab is
    a T-stub: the tube lifts it, the bolt holds it and its rear tip bears on
    the deck. What one bolt holds is skirt-fixing.py's, and its prying is
    mast-foot-fixing.py's, solved for the load it pries with."""
    m = P.ISO_METRIC[P.SKIRT_BOLT_M]
    hole = P.SLEEVE_OD_OVER_D * m["d"] + 2 * P.SLEEVE_FIT
    limit = min(GRADE_PROOF * m["As"],
                sf.pull_through(P.SKIRT_WASHER_OD, P.SKIRT_FLANGE_T),
                sf.thread_pull(m["d"], P.DECK_T))
    x = P.LIDAR_FOOT_BOLTS[0][0]
    b = -R_OUT - x                          # the bolt to the tube
    a = x - P.LIDAR_PEDESTAL_FOOT[0]        # and to the tab's rear tip
    width = P.LIDAR_PEDESTAL_FOOT[2]        # the tab each bolt has
    lo, hi = 0.0, limit
    for _ in range(40):
        mid = (lo + hi) / 2.0
        if mid * mf.prying(mid, b, a, P.SKIRT_FLANGE_T, width,
                           hole=hole)[0] > limit:
            hi = mid
        else:
            lo = mid
    return lo, limit


def tube_stiffness():
    """The pedestal tube's stiffness across it at its flange, N/mm, its
    foot held: the stiff bound, since the tab holds it only partly."""
    return 3.0 * E_PETG * TUBE_I / TUBE_L ** 3


def lid_move_allowed():
    """How far the lid may move over deck 1 at the LiDAR before the
    pedestal yields, forward and rearward, in mm: its tube or its foot,
    whichever gives first."""
    cap, _limit = foot_allowed()
    n = len(P.LIDAR_FOOT_BOLTS)
    x_bolt = P.LIDAR_FOOT_BOLTS[0][0]
    f_tube = ACROSS * TUBE_Z / TUBE_L
    f_fwd = n * cap * abs(R_OUT - x_bolt) / TUBE_L
    f_back = n * cap * abs(P.LIDAR_PEDESTAL_FOOT[0] - x_bolt) / TUBE_L
    k = tube_stiffness()
    return min(f_tube, f_fwd) / k, min(f_tube, f_back) / k


def pattern_tension(points, f, lever):
    """The most any one of a bolt pattern's points is pulled when a push f
    at `lever` above it tips the pattern about its far row, over every
    heading: (N, heading in degrees)."""
    m = f * lever
    best = (0.0, 0)
    for k in range(0, 360, 5):
        c, s = math.cos(math.radians(k)), math.sin(math.radians(k))
        d = [x * c + y * s for x, y in points]
        # about the row the push leans on, the pattern's leading edge
        edge = max(d)
        arms = [edge - v for v in d]
        t = m * max(arms) / sum(a * a for a in arms)
        if t > best[0]:
            best = (t, k)
    return best


def main():
    print("THE LIDAR'S MOUNT - ADR-0024, computed, not tested")
    print("=" * 74)
    print("  a push of %.0f N across the LiDAR at Z %.1f, its body's middle,"
          % (PUSH, Z_PUSH))
    print("  %.1f mm over the adapter's underside - the restrained shove,"
          % LEVER)
    print("  params.SHOVE_N, taken as the worst a hand or a knock puts on it.")
    print("")

    print("THE LIDAR'S OWN SCREWS - its four %s legs, up through the adapter"
          % P.LIDAR_LEG_M)
    print("-" * 74)
    legs = P.LIDAR_LEGS
    t, k = pattern_tension(legs, PUSH, LEVER)
    m = P.ISO_METRIC[P.LIDAR_LEG_M]
    proof = GRADE_PROOF * m["As"]
    print("  shear %.0f N each; the worst pull %.0f N, the push at %d deg"
          % (PUSH / len(legs), t, k))
    print("  an %s class 8.8 is proofed at %.0f N; the thread in the LiDAR's"
          % (P.LIDAR_LEG_M, proof))
    print("  legs is the seller's, and %.0f mm of it is ASSUMED."
          % (P.LIDAR_SCREW_L - P.LIDAR_ADAPTER_T))
    print("")

    print("THE ADAPTER'S BOLTS - four %s, down through BaseLid_F and the"
          % P.LIDAR_BOLT_M)
    print("pedestal's flange to nuts on washers under it")
    print("-" * 74)
    bolts = P.LIDAR_BOLTS
    shear = PUSH / len(bolts)
    bear = PETG_F * P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.LIDAR_BOLT_M]["d"] \
        * min(P.LID_T, P.SKIRT_SEAT_T)
    t, k = pattern_tension(bolts, PUSH, LEVER)
    pull = sf.pull_through(P.LID_CLAMP_OD, P.SKIRT_SEAT_T)
    b_proof = GRADE_PROOF * P.ISO_METRIC[P.LIDAR_BOLT_M]["As"]
    print("  shear %.0f N each, against its sleeve bearing on 3 mm of PETG,"
          % shear)
    print("  %.0f N: %.1fx" % (bear, bear / shear))
    print("  the worst pull %.0f N, the push at %d deg, against the washer"
          % (t, k))
    print("  under its nut pulling through the flange, %.0f N: %.1fx; the bolt"
          % (pull, pull / t))
    print("  is proofed at %.0f N" % b_proof)
    print("")

    print("THE PEDESTAL ALONE - the bound where the lid takes none of it")
    print("-" * 74)
    arm = Z_PUSH - Z_DECK
    stress = PUSH * arm / TUBE_Z
    print("  a %.0f mm tube, %.0f mm wall, %.0f mm tall from deck 1: %.1f MPa"
          % (2 * R_OUT, P.LIDAR_PEDESTAL_WALL, TUBE_L, stress))
    print("  at its foot, across the layers of a part printed standing,"
          " against")
    print("  %.0f MPa: %.1fx" % (ACROSS, ACROSS / stress))
    cap, limit = foot_allowed()
    print("  a foot bolt holds %.0f N, and %.0f N applied once its tab pries"
          % (limit, cap))
    x_bolt = P.LIDAR_FOOT_BOLTS[0][0]
    front, rear = R_OUT, P.LIDAR_PEDESTAL_FOOT[0]
    n = len(P.LIDAR_FOOT_BOLTS)
    for name, edge in (("forward", front), ("rearward", rear)):
        lever = abs(edge - x_bolt)
        t = PUSH * arm / (n * lever)
        print("  pushed %s, it tips about its %s edge, %.0f mm from the"
              % (name, "front" if edge > 0 else "tab's rear", lever))
        print("    foot bolts: %.0f N each against %.0f N, prying included:"
              " %.2fx" % (t, cap, cap / t))
    print("  -> the pedestal alone does not hold a push rearward; the lid"
          " does,")
    print("     since the adapter clamps the flange to BaseLid_F, and the"
          " lid")
    print("     carries a push in its own plane to the skirt.")
    print("")

    print("THE LID MOVING OVER DECK 1 - what the pedestal takes")
    print("-" * 74)
    k_tube = tube_stiffness()
    f_tube = ACROSS * TUBE_Z / TUBE_L
    lever_f = abs(front - x_bolt)
    lever_r = abs(rear - x_bolt)
    f_fwd = n * cap * lever_f / TUBE_L
    f_back = n * cap * lever_r / TUBE_L
    print("  the tube, its foot held: %.0f N/mm at the flange (E %.0f MPa)"
          % (k_tube, E_PETG))
    for name, f in (("the tube", f_tube),
                    ("the foot, the lid moving forward", f_fwd),
                    ("the foot, the lid moving rearward", f_back)):
        print("    %-34s %6.0f N, the lid %.2f mm" % (name, f, f / k_tube))
    fwd, back = lid_move_allowed()
    print("  -> the pedestal holds the lid's movement over deck 1 at the"
          " LiDAR")
    print("     up to %.2f mm forward, as a wall straight back moves it, and"
          % fwd)
    print("     %.2f mm rearward. The skirt FEA does not model the pedestal,"
          % back)
    print("     and is to report that movement.")
    print("")

    print("WHAT THIS DOES NOT SETTLE")
    print("-" * 74)
    print("  - the LiDAR's own strength and its legs' thread: the seller's.")
    print("  - where its cable leaves its board, ASSUMED under the pod.")
    print("  - the lid's movement at the LiDAR under a wall, which the skirt")
    print("    FEA is to report; the pedestal's foot is held only partly, so")
    print("    a held foot is the stiff bound.")
    print("  - PETG at 45 and 25 MPa is ASSUMED, and nothing here is tested.")



if __name__ == "__main__":
    main()
