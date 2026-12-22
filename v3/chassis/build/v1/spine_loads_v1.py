# FROZEN. chassis/studies/spine-loads.py as it stood when v1 was frozen, after commit
# 119343d. v1's builds read this and nothing live, so a v2 edit to the
# live file cannot move v1. Never edit it: v1's recordings hold its hash.
# See build/v1/README.md.
# Only its imports differ: it reads params_v1, not params.
"""What the spine, the dropout plates and the tie bracket carry.

Run:  python chassis/studies/spine-loads.py    (plain python - no FreeCAD)

WHY THIS FILE EXISTS. Every figure here used to live inside build/build-spine.py,
which needs FreeCAD. checks/check-build-scripts.py can only READ a script it
cannot run, and check-doc-figures.py pairs a study with the document beside it -
build-spine.py had no document, and the numbers it owns were quoted in
studies/deck-load.md, which is paired with deck-load.py. So they were reachable
from neither side, and on 2026-09-19 all seven of the stress figures in that
document turned out to be a generation behind, computed at a design moment of
159.7 N.m rather than the 162.2 params.py has held since 2026-09-17. Every
MARGIN was unchanged, which is the only reason no decision moved.

None of this arithmetic ever needed FreeCAD: it is params.py from end to end.
build-spine.py imports this module and prints from it, so there is one
implementation and the guards can see it.

THE ONE THING THIS CANNOT DO ALONE is weigh the tie bracket, because that is
a solid with a chamfer on it. It computes the nominal section instead, and
build-spine.py passes the model's own mass into main() when it calls it.
"""

import math
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(_HERE)))   # chassis/
sys.path.insert(0, _HERE)                                      # build/v1/
import paths                                    # noqa: F401  (layout contract)
import params_v1 as P

ALU = P.MATERIALS["6061-T6 aluminium"]
YIELD = ALU["yield_mpa"]

# --------------------------------------------------- geometry, all from params
SPAN = 2 * (P.TRACK / 2.0 - P.BRK_OFF)          # dropout face to dropout face

# The axle's two flats react motor torque as a couple; they bear on the plate
# over the chord the flat cuts across the thread.
FLAT_CHORD = 2 * math.sqrt((P.AXLE_THREAD_D / 2) ** 2 - (P.AXLE_FLAT / 2) ** 2)
BEARING_AREA = FLAT_CHORD * P.BRK_T
F_PEAK = P.PEAK_TORQUE / (P.AXLE_FLAT / 1000.0)
F_CONT = P.CONT_TORQUE / (P.AXLE_FLAT / 1000.0)

# The wheel hangs BRK_OFF outboard, bending the plate out of its own plane.
M_CANT = P.WHEEL_LOAD * (P.BRK_OFF / 1000.0)    # N.m
Z_SEC = P.BRK_W * P.BRK_T ** 2 / 6.0            # mm3
I_SEC = P.BRK_W * P.BRK_T ** 3 / 12.0           # mm4
LEVER = P.SPINE_Z0 - P.AXLE_Z                   # axle up to the spine

F_TIE = M_CANT * 1000.0 / LEVER                 # each dropout top tips inboard
ARM = SPAN / 2.0 - P.MAST_BOLT                  # bolt row to the dropout tab

TIE_BOLT_Y = SPAN / 2 - 25                      # the deck bolt the leg shares
TIE_LEVER = abs((P.TRACK / 2 - P.BRK_OFF - P.BRK_T) - TIE_BOLT_Y)
TIE_EDGE = P.TIE_LEG - TIE_LEVER                # that bolt to the leg's free edge
Z_TIE = P.TIE_LEN * P.TIE_T ** 2 / 6.0


def tie_kg_from_section():
    """The angle's mass from its nominal section - two legs less the overlap.

    build-spine.py weighs the solid instead and passes it in. They differ by
    about a per cent, because the modelled bracket has a chamfer the section
    does not; the solid is the one to believe and this is the sanity check.
    """
    return (P.TIE_LEG * P.TIE_T + (P.TIE_LEG - P.TIE_T) * P.TIE_T) \
        * P.TIE_LEN / 1000.0 * ALU["density"] / 1000.0


def fore_aft_stress(thickness, bolt):
    """Stress in the spine from the mast couple, fore-aft.

    The couple is a force pair between the two bolt COLUMNS at X +-bolt. Each
    column carries it on two bolts, and the spine spans Y to the dropouts. The
    strip is taken as half the spine width, which is conservative.
    """
    return ((P.MAST_DESIGN_NM * 1000.0 / (2 * bolt)) / 2.0 * ARM
            / ((P.SPINE_W / 2.0) * thickness ** 2 / 6.0))


def spine_kg(thickness):
    return P.SPINE_W * SPAN * thickness / 1000.0 * ALU["density"] / 1000.0


# What would move the fore-aft margin, and what each costs. Neither option is
# adopted: 8 mm moves BRK_T, which both dropouts share.
OPTIONS = (("as built, 6 mm, bolts at +-45", P.SPINE_T, P.MAST_BOLT),
           ("8 mm spine, same bolts", 8.0, P.MAST_BOLT),
           ("6 mm, bolts at +-55 on a wider foot", P.SPINE_T, 55.0),
           ("8 mm and +-55 together", 8.0, 55.0))


def main(tie_kg=None):
    """Print the three load cases. build-spine.py calls this with the solid."""
    if tie_kg is None:
        tie_kg = tie_kg_from_section()

    print("")
    print("=" * 66)
    print("  spine assembly")
    print("=" * 66)
    print("  dropout plate      %.0f x %.0f x %.0f mm, %d off"
          % (P.BRK_W, P.SPINE_Z0 - P.BRK_Z0, P.BRK_T, 2))
    print("  spine plate        %.0f x %.0f x %.0f mm"
          % (P.SPINE_W, SPAN, P.SPINE_T))
    print("  axle slot          %.2f wide x %.0f travel  (flats are %.0f across)"
          % (P.AXLE_FLAT + 2 * P.SLOT_FIT, P.SLOT_ADJUST, P.AXLE_FLAT))
    print("  joint              %d tabs per plate, %.0f wide, through the spine"
          % (P.TAB_N, P.TAB_W))
    print("")
    print("  torque reaction    %.0f N peak / %.0f N continuous, across the flats"
          % (F_PEAK, F_CONT))
    print("  bearing area       %.1f mm2  (%.2f chord x %.0f plate)"
          % (BEARING_AREA, FLAT_CHORD, P.BRK_T))
    print("  cantilever moment  %.1f N.m  (%.0f N at %.0f mm outboard)"
          % (M_CANT, P.WHEEL_LOAD, P.BRK_OFF))
    print("")
    print("  %-20s %-10s %-10s %-9s %-9s %s"
          % ("material", "bearing", "bending", "tip defl", "both plates",
             "verdict"))
    for name, m in sorted(P.MATERIALS.items()):
        bear = F_PEAK / BEARING_AREA
        bend = M_CANT * 1000.0 / Z_SEC
        defl = M_CANT * 1000.0 * LEVER ** 2 / (2 * m["e_mpa"] * I_SEC)
        vol = (2 * (P.BRK_W * (P.SPINE_Z0 - P.BRK_Z0) * P.BRK_T)
               + P.SPINE_W * SPAN * P.SPINE_T)
        kg = vol / 1000.0 * m["density"] / 1000.0
        worst = max(bear, bend)
        print("  %-20s %-10s %-10s %-9s %-9s %s"
              % (name,
                 "%.1f MPa" % bear,
                 "%.1f MPa" % bend,
                 "%.3f mm" % defl,
                 "%.2f kg" % kg,
                 "OK, %.0fx margin" % (m["yield_mpa"] / worst)))
    print("")
    print("  spine, which nothing used to check")
    print("  " + "-" * 62)
    print("  tie load           %.0f N per side, %.2f MPa over %.0f x %.0f mm"
          % (F_TIE, F_TIE / (P.SPINE_W * P.SPINE_T), P.SPINE_W, P.SPINE_T))

    # Side: the couple is between the two bolt ROWS at Y +-MAST_BOLT, so the
    # whole spine width resists it and the dropouts react a smaller pair.
    m_side = (P.MAST_DESIGN_NM * 1000.0 / SPAN) * ARM
    z_side = P.SPINE_W * P.SPINE_T ** 2 / 6.0
    for lbl, sig, b in (("fore-aft", fore_aft_stress(P.SPINE_T, P.MAST_BOLT),
                         P.SPINE_W / 2.0),
                        ("sideways", m_side / z_side, P.SPINE_W)):
        print("  mast couple, %-8s %6.1f MPa over a %.0f mm strip, %.1fx margin"
              % (lbl, sig, b, YIELD / sig))

    print("")
    print("  fore-aft is the thinnest margin anywhere in the chassis. What moves it")
    print("  %-34s %8s %8s %9s" % ("", "stress", "margin", "cost"))
    base_kg = spine_kg(P.SPINE_T)
    for lbl, t, bolt in OPTIONS:
        s = fore_aft_stress(t, bolt)
        print("  %-34s %6.1f MPa %6.1fx %+8.3f kg"
              % (lbl, s, YIELD / s, spine_kg(t) - base_kg))
    print("  the cost is 6061 at Z %.0f, below the CG, so it lowers it. Neither"
          % (P.SPINE_Z0 + P.SPINE_T / 2))
    print("  option is adopted: 8 mm moves BRK_T, which the dropouts share.")
    print("")
    print("  %.1f N.m is the design case: the robot tips at %.1f N of push in its"
          % (P.MAST_DESIGN_NM, P.MAST_TIP_N))
    print("  least stable heading but resists %.1f N in its most stable one, and"
          % P.MAST_TIP_MAX_N)
    print("  the structure has to survive the second. x2 for a shove. It is NOT a")
    print("  ceiling if the robot cannot tip - a wall, a sill, a jammed caster or")
    print("  a pull DOWN on the head are all outside it. See chassis/studies/deck-load.md.")
    print("  At the old 60 mm width the foot's bolts at +-%.0f would not have"
          % P.MAST_BOLT)
    print("  landed on the spine at all, and the 3 mm sheet would have carried the")
    print("  couple alone - deck-load.py prices that margin.")

    print("")
    print("  the tie bracket, which is what now holds the tab joint down")
    print("  " + "-" * 62)
    # A side push at the head is a couple about X. The spine reacts it as a
    # force pair at the two dropouts, so one is pulled UP off its tabs. Until
    # 2026-09-17 the joint was a slip fit and nothing carried this at all.
    print("  %-30s %8s %9s %9s %8s"
          % ("", "uplift", "per bolt", "heel", "margin"))
    for lbl, nm in (("mast couple, %.1f N.m design" % P.MAST_DESIGN_NM,
                     P.MAST_DESIGN_NM),
                    ("restrained shove, %.1f N.m" % P.SHOVE_NM, P.SHOVE_NM)):
        up = nm * 1000.0 / SPAN
        sig = up * TIE_LEVER / Z_TIE
        print("  %-30s %6.0f N %7.0f N %6.1f MPa %6.1fx"
              % (lbl, up, up / 2.0, sig, YIELD / sig))
    lift = (P.MOTOR_KG + P.BRK_W * (P.SPINE_Z0 - P.BRK_Z0) * P.BRK_T / 1000.0
            * ALU["density"] / 1000.0) * 9.81
    print("  %-30s %6.0f N %7.0f N %6s %7s"
          % ("lifted by the mast, per side", lift, lift / 2.0, "-", "-"))
    print("")
    print("  %.0f x %.0f x %.0f angle, %.0f long, %.3f kg each. The section is set"
          % (P.TIE_LEG, P.TIE_LEG, P.TIE_T, P.TIE_LEN, tie_kg))
    print("  by BOLT EDGE DISTANCE and by what is stock, not by stress:")
    slot_r = (P.AXLE_FLAT + 2 * P.SLOT_FIT) / 2.0
    slot_gap = (math.hypot(P.TIE_BOLT_X,
                           P.TIE_BOLT_Z - (P.AXLE_Z + P.SLOT_ADJUST / 2))
                - slot_r - 3.3)
    for lbl, e in (("spine bolt to the leg's free edge", TIE_EDGE),
                   ("plate bolt to the leg's free end", P.TIE_LEG / 2),
                   ("plate bolt to the AXLE SLOT", slot_gap)):
        print("    %-34s %5.1f mm  %.2f x hole  %s"
              % (lbl, e, e / 6.6, "ok" if e / 6.6 >= 1.5 else "TIGHT"))
    print("")
    print("  it takes NO new hole in the spine: the two deck-to-spine bolts on")
    print("  each side get longer and pass through the horizontal leg to their")
    print("  nuts. The TABS are unchanged and still carry the %.0f N tie load in"
          % F_TIE)
    print("  bearing - the bracket adds the uplift path they never had.")
    print("")
    print("  PETG for comparison: ~50 MPa yield but it CREEPS - the continuous")
    print("  %.1f MPa bearing is the number that rules it out, not the peak."
          % (F_CONT / BEARING_AREA))
    print("=" * 66)


if __name__ == "__main__":
    main()
    print("")
    print("  Run this way, the tie bracket's mass is its NOMINAL SECTION.")
    print("  build-spine.py weighs the solid instead and passes that in; the")
    print("  chamfer makes it the lighter of the two. Every other figure above")
    print("  is params.py from end to end and needs no CAD at all.")
