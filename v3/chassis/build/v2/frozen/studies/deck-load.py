# FROZEN with v2. chassis/studies/deck-load.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=a0be41c514bd
# See build/v2/README.md.
"""Is deck 1 thick enough, and what actually decides that?

ADR-0004 chose 6061-T6 sheet by comparing it with a tiled PETG deck. That is a
comparison, not a sizing, and the record says so. This sizes it, and derives
the design case every mast study checks against.

Four cases, each closed form, each with its assumption named. None of this is
plate theory; the strips ignore the two-way action a real plate has. Case 4
is the one that sizes the sheet: build/fea-base-v2.py found that every
fore-aft couple reaches the floor through deck 1 and its casters, and 3 mm fell
short (ADR-0017). Its statics here are the nominal the FEA's stress gathers
above.

Standalone: imports no CAD, builds nothing. Geometry from params.py and
print-geometry.json; masses from print-plan.py so there is one source.
"""

import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

_spec = importlib.util.spec_from_file_location(
    "print_plan", os.path.join(HERE, "print-plan.py"))
pp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pp)

G = 9.81
DECK_T_MODEL = P.DECK_T             # deck 1 as modelled
PETG_DECK_T = 8.0                   # the printed deck ADR-0004 rejected
CANDIDATES = (3.0, 4.0, 5.0, 6.0)
YIELD = P.MATERIALS["6061-T6 aluminium"]["yield_mpa"]

# Support layout. The deck's hard support near the centre is the SPINE, which
# caps both dropout plates; the casters carry the corners.
SPINE_HALF_X, SPINE_HALF_Y = P.SPINE_W / 2, P.TRACK / 2 - P.BRK_OFF
CAST_F, CAST_R = P.CASTER_F, P.CASTER_R
MAST_FOOT = P.MAST_FOOT
HEAD_Z = P.HEAD_Z                   # push height: the head's centre
DECK_TOP = P.DECK_Z + DECK_T_MODEL

# A person pushing a FREE-STANDING robot is bounded: past a certain force it
# tips instead of loading its own structure any further. But which bound? The
# support polygon is not a circle, so the reaction point can travel further in
# some headings than others, and a caster's contact sits TRAIL either side of
# its pivot depending on which way it last rolled. The SMALLEST of those is when
# the robot tips first - a stability figure. The LARGEST is how hard it can be
# pushed before it goes over, and that is the one the structure has to survive.
# The first version of this study used the smallest, which is backwards.
DYNAMIC_FACTOR = P.SHOVE_FACTOR
PACKED_KG, PACKED_CG_Z, PACKED_CG_X = (P.PACKED_KG, P.PACKED_CG_MM,
                                       P.PACKED_CG_X)
TRAIL, HALF_TRACK = P.CASTER_TRAIL, P.TRACK / 2.0
CAST_YF, CAST_YR = P.CASTER_YF, P.CASTER_YR
# params.MAST_DESIGN_NM and MAST_TIP_N are this study's result, copied back
# there so build-spine.py can check against them. Keep them in step.
SPINE_W_WAS = 60.0                  # before this study widened it


def geom():
    with open(paths.PRINT_GEOMETRY) as f:
        return json.load(f)["parts"]


def volumes():
    with open(paths.MODEL_VOLUMES) as f:
        return json.load(f)["parts"]


def corrected_masses(pg):
    """part_mass.py's rule for every part it covers, deck 1 as the sheet."""
    return {n: pp.mass_of(n, pg[n])
            for n in list(pp.SHELL) + list(pp.SOLID) + list(pp.METAL)}


def strip_stress(moment_nmm, width_mm, t):
    return moment_nmm / (width_mm * t * t / 6.0)


def contact_x(end):
    """How far from the axle line the near pair reacts, forward (end +1) or
    backward (-1): each caster's contact one trail out from its pivot."""
    return (CAST_F if end > 0 else -CAST_R) + TRAIL


def design_edge_moment(end):
    """N.mm across deck 1's section at the spine's edge in the design case,
    statically consistent. At the tip the near pair carries the robot's
    whole weight, the far pair and the wheels having lifted, and the x2 for a
    shove doubles every load of that state - the weight's reaction with it."""
    return DYNAMIC_FACTOR * PACKED_KG * G * (contact_x(end) - SPINE_HALF_X)


def held_edge_moment_per_n(end):
    """N.mm across the same section per N of push at the head, on a base
    held down at its wheels - the restrained shove's case. Statically
    determinate: the wheels stand on the axle line and carry no moment, so
    the near pair carries the push's couple about it."""
    x_c = contact_x(end)
    return HEAD_Z * (1.0 - SPINE_HALF_X / x_c)


def edge_width():
    """Deck 1 at the spine's edge, between the wheel wells."""
    return 2 * P.WELL_Y


def deck_yield_push(t):
    """The push at the head, N, at which that section of a t mm deck reaches
    yield on a base held down at its wheels, from its worse end.
    restrained-push.py quotes it."""
    moment = YIELD * edge_width() * t * t / 6.0
    return moment / max(held_edge_moment_per_n(e) for e in (1, -1))


def support_margins(n=7200):
    """How far the ground reaction point can travel from the CG, per heading.

    Pushing horizontally moves that point away from the CG; the robot tips when
    it leaves the support polygon. Returns (smallest, largest, heading of the
    largest). The smallest takes every caster contact TRAIL nearer the centre
    than its pivot, the largest TRAIL further out - a caster trails whichever
    way it last rolled, so both are ordinary states, not contrived ones.
    """
    lo, hi, at = 1e9, -1e9, 0.0
    for i in range(n):
        nx, ny = math.cos(i * math.tau / n), math.sin(i * math.tau / n)
        base = max(CAST_F * nx + CAST_YF * abs(ny),
                   CAST_R * nx + CAST_YR * abs(ny))
        cg = PACKED_CG_X * nx
        lo = min(lo, max(HALF_TRACK * abs(ny), base - TRAIL) - cg)
        out = max(HALF_TRACK * abs(ny), base + TRAIL) - cg
        if out > hi:
            hi, at = out, i * 360.0 / n
    return lo, hi, at


def main():
    pg, mv = geom(), volumes()
    fixed = corrected_masses(pg)
    kg = lambda n: fixed.get(n, mv[n]["kg"])

    area = pg["Deck1"]["cm3"] * 1000.0 / DECK_T_MODEL       # mm2
    below = sum(kg(n) for n, p in mv.items() if p["z"] < P.DECK_Z)
    # Everything above the underside, plus whatever deck1-packing.py still
    # proposes to add, less what it would take out. Nothing, since the model
    # carries the packing (2026-09-23).
    spec = importlib.util.spec_from_file_location(
        "deck1_packing", os.path.join(HERE, "deck1-packing.py"))
    d1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d1)
    above = sum(kg(n) for n, p in mv.items() if p["z"] >= P.DECK_Z)
    # The removals were a typed "- 2.40 - 1.90" until 2026-09-18. The 2.40 was
    # the placeholder battery box, which the model no longer has, so it had
    # started subtracting mass from a robot that had none to give.
    above += (sum(i.kg for i in d1.MOVED + d1.MISSING)
              - sum(k for _n, k, _cz, _cx, _why in d1.REMOVED))
    q = above * G / (area / 1e6)                            # N/m2

    print("WHAT THE DECK ACTUALLY CARRIES")
    print("-" * 72)
    print("  %.2f kg hangs BELOW the underside - tyres, casters, dropouts,"
          % below)
    print("  spine and bumper - and its load reaches the floor without passing")
    print("  through the plate in bending.")
    print("  the plate holds up %.2f kg over %.4f m2 = %.0f N/m2, %.0f kgf/m2"
          % (above, area / 1e6, q, q / G))

    print("")
    print("CASE 1  DISTRIBUTED LOAD OVER THE LONGEST CLEAR SPAN")
    print("-" * 72)
    span = CAST_F - SPINE_HALF_X
    print("  the spine ends at X %+.0f and the front caster is at X %+.0f, so"
          % (SPINE_HALF_X, CAST_F))
    print("  the longest clear run is %.0f mm. Simply supported, per mm of"
          % span)
    print("  width, which ignores two-way plate action and end continuity.")
    print("")
    print("  %-22s %9s %9s %9s" % ("", "stress", "margin", "sag"))
    w = q / 1e6                                             # N per mm2 of plate
    for t in CANDIDATES:
        m = w * span * span / 8.0                           # N.mm per mm width
        s = strip_stress(m, 1.0, t)
        i = t ** 3 / 12.0
        d = 5 * w * span ** 4 / (384 * P.MATERIALS["6061-T6 aluminium"]["e_mpa"] * i)
        print("  %-22s %6.2f MPa %8.0fx %7.2f mm"
              % ("%.0f mm 6061-T6" % t, s,
                 P.MATERIALS["6061-T6 aluminium"]["yield_mpa"] / s, d))
    t = PETG_DECK_T
    m = w * span * span / 8.0
    s = strip_stress(m, 1.0, t)
    d = 5 * w * span ** 4 / (384 * pp.E_PETG * (t ** 3 / 12.0))
    print("  %-22s %6.2f MPa %8s %7.2f mm   and it creeps"
          % ("%.0f mm PETG, for scale" % PETG_DECK_T, s, "-", d))
    print("")
    print("  -> the span is not what sizes this deck. It is not close.")

    print("")
    print("CASE 2  THE MAST FOOT, AND THE LOAD IT CAN ACTUALLY SEE")
    print("-" * 72)
    # Above Z250 is not the same as ON THE MAST. The LiDAR stands on its own
    # pedestal at the deck's front edge, not on the column, so it never
    # reaches the mast foot, and counting it here loads the foot with mass it
    # never sees. The proud lid is above the height cut but belongs to the
    # skirt, not the mast. Its seat remains a separate, unmodelled skirt
    # change. The electronics sat in the tower at Z 360 and were excluded
    # here too, until they came down to deck 1 on 2026-09-23.
    OFF_MAST = ("Lidar_A1M8",) + tuple(
        "BaseLid_" + tag for tag in P.SKIRT_PANELS)
    # The cut is the top of the base. The base plug and the shroud stand
    # below it, on deck 1, so their own inertia is left out - under 1 % of
    # the upper body's moment at the foot.
    mast = [n for n, p in mv.items()
            if p["z"] >= P.SKIRT_Z1 and n not in OFF_MAST]
    mast_kg = sum(kg(n) for n in mast)
    mast_z = sum(kg(n) * mv[n]["z"] for n in mast) / mast_kg
    lever = mast_z - DECK_TOP
    print("  %.2f kg stands ON THE MAST with its CG at Z %.0f, all of it"
          % (mast_kg, mast_z))
    print("  landing on one %.0f mm foot at the origin. Excludes the %.2f kg"
          % (MAST_FOOT, sum(kg(n) for n in OFF_MAST)))
    print("  of LiDAR on its own pedestal and the skirt lid. Its overturning")
    print("  moment:")
    for lbl, a in (("0.5 m/s2, the design accel", 0.5),
                   ("%.2f m/s2, the accel cap" % P.ACCEL_CAP_MS2,
                    P.ACCEL_CAP_MS2)):
        print("    %-28s %6.1f N.m" % (lbl, mast_kg * a * lever / 1000.0))
    print("")
    print("  a person leaning on the head is bigger than either, and while the")
    print("  robot is FREE TO TIP it is bounded - past some force it rotates")
    print("  instead of loading its structure harder. But the bound depends on")
    print("  the push heading and on which way each caster happens to trail:")
    print("")
    lo, hi, at = support_margins()

    def bound(margin):
        restore = PACKED_KG * G * margin / 1000.0
        p = restore / (HEAD_Z / 1000.0)
        return restore, p, p * (HEAD_Z - DECK_TOP) / 1000.0

    print("    %-38s %9s %7s %9s"
          % ("", "restoring", "push", "the foot"))
    for lbl, margin in (("smallest %.0f mm - it tips here first" % lo, lo),
                        ("largest %.0f mm, at heading %.0f deg" % (hi, at), hi)):
        r, p, m = bound(margin)
        # N.m, not Nm: check-doc-figures.py reads the unit beside a figure,
        # and this was the one script writing torque a different way. Six of
        # this document's torques were judged against a pool of three because
        # of it - the same failure as a study and its document not sharing a
        # name, one level down.
        print("    %-38s %6.1f N.m %5.1f N %6.1f N.m" % (lbl, r, p, m))
    p_tip = bound(lo)[1]
    m_tip = bound(hi)[2]
    design = m_tip * DYNAMIC_FACTOR
    # These four are this study's outputs, and the mast studies check against
    # the copies in params.py.
    for line in P.stale(("PACKED_MARGIN", lo, 0.005),
                        ("MAST_TIP_N", p_tip, 0.05),
                        ("MAST_TIP_MAX_N", bound(hi)[1], 0.05),
                        ("MAST_DESIGN_NM", design, 0.05)):
        print(line)
    print("    %-38s %6s    %5s   %6.1f N.m  <- DESIGN"
          % ("x%.1f for a shove, not a steady lean" % DYNAMIC_FACTOR,
             "", "", design))
    print("")
    print("  ! TWO withdrawals sit here. The first version of this study")
    print("    assumed a 100-300 N push and sized the deck against it; the")
    print("    robot is on the floor first, so those moments are unreachable.")
    print("    The second took the SMALLEST margin as the ceiling. That is the")
    print("    stability figure - the force that tips it soonest - and using it")
    print("    as a structural maximum understated the case by %.1fx."
          % (hi / lo))
    print("")
    print("  ! and the bound holds only while the robot can tip, which")
    print("    chassis/studies/restrained-push.py examines:")
    print("      a jammed caster    NO. Jamming stops ROLLING, not overturning;")
    print("      or a doorsill      the robot still goes over at %.1f N."
          % P.MAST_TIP_N)
    print("      a downward pull    NO. It acts inside the support polygon and")
    print("                         cannot tip the robot at all.")
    print("      a wall alone, or   NO. The robot slides out from it and goes")
    print("      a cable protector  over, at a larger push; a caster's wheel")
    print("      behind a caster    climbs the protector.")
    print("      a wall and a stop  YES, and so does a pinned base: the")
    print("      behind a caster    restrained shove, which the structure is to")
    print("      too tall to climb  hold without yield (ADR-0018).")

    print("")
    print("CASE 3  WHERE THE FLANGE PUTS THAT COUPLE, AND WHY THE SPINE CHANGED")
    print("-" * 72)
    print("  the foot turns its moment into a couple across its %.0f mm width,"
          % MAST_FOOT)
    print("  and what carries it is whatever hard structure sits under the foot")
    print("  edge. The spine caps both dropouts at Z %.0f-%.0f, X +-%.0f,"
          % (P.SPINE_Z0, P.SPINE_Z0 + P.SPINE_T, P.SPINE_W / 2))
    print("  Y +-%.0f, directly beneath it." % SPINE_HALF_Y)
    print("")
    print("  at the %.0f mm width this study started from:" % SPINE_W_WAS)
    print("    sideways  foot edge Y +-%.0f was over the spine (Y +-%.0f). Fine."
          % (MAST_FOOT / 2, SPINE_HALF_Y))
    print("    fore-aft  foot edge X +-%.0f was %.0f mm OUTSIDE it, so the"
          % (MAST_FOOT / 2, MAST_FOOT / 2 - SPINE_W_WAS / 2))
    print("              flange's edge loaded the sheet alone.")
    print("    the spine was %.0f wide because it reacts MOTOR torque across Y."
          % SPINE_W_WAS)
    print("    Nothing had noticed the two jobs want different shapes.")
    print("")
    print("  it is now %.0f mm, so the whole foot lands on 6 mm of metal and"
          % P.SPINE_W)
    print("  its bolts at X,Y +-%.0f have somewhere to go; at the old width"
          % P.MAST_BOLT)
    print("  they would have missed the spine entirely.")
    print("")
    yld = P.MATERIALS["6061-T6 aluminium"]["yield_mpa"]
    f = design * 1000.0 / MAST_FOOT                 # N, the couple's edge force
    print("  at the %.1f N.m design case the foot edge pushes with %.0f N."
          % (design, f))
    print("  deck stress there, cantilevering d mm to the spine (MPa, then the")
    print("  margin on %.0f MPa yield):" % yld)
    print("  %-10s" % "" + "".join("%16s" % ("d = %.0f mm" % d)
                                   for d in (0.0, 30.0, 50.0, 72.0)))
    for t in CANDIDATES:
        row = "  %-10s" % ("%.0f mm sheet" % t)
        for d in (0.0, 30.0, 50.0, 72.0):
            st = strip_stress(f * d, MAST_FOOT, t)
            row += "%10.0f %4s" % (st, "-" if st == 0 else
                                   ("%.1fx" % (yld / st)) if st < yld else "FAIL")
        print(row)
    print("")
    print("  d = 0 is the foot landing entirely on structure, which is what the")
    print("  %.0f mm spine now gives. d = 30 was the old %.0f mm spine fore-aft;"
          % (P.SPINE_W, SPINE_W_WAS))
    print("  d = 72 is the deck carrying it alone, with no spine under the foot.")

    print("")
    print("CASE 4  WHERE THE COUPLE REACHES THE FLOOR - what sizes the sheet")
    print("-" * 72)
    print("  the wheels stand on the axle line, and a wheel on a floor hands the")
    print("  chassis a force and no moment, so no fore-aft couple leaves by the")
    print("  dropouts. It goes back out of the spine into deck 1 and down its")
    print("  casters (build/fea-base-v2.py), each reacting at its contact, one")
    print("  trail out from its pivot. Deck 1's section at the spine's edge,")
    print("  X +-%.0f, is %.0f mm wide between the wells, and statics settles"
          % (SPINE_HALF_X, edge_width()))
    print("  what it carries in the two cases the structure answers to:")
    print("")
    print("    the design case: at the tip the near pair carries the robot's")
    print("    whole weight, and the x%.1f doubles it with the push;"
          % DYNAMIC_FACTOR)
    print("    the restrained shove, %.0f N on a base held down at its wheels:"
          % P.SHOVE_N)
    print("    the near pair carries the push's couple about the axle line.")
    print("")
    print("  %-30s %12s %12s" % ("", "forward", "backward"))
    print("  %-30s %8.1f N.m %8.1f N.m" % (
        "the design case", design_edge_moment(1) / 1000.0,
        design_edge_moment(-1) / 1000.0))
    print("  %-30s %8.1f N.m %8.1f N.m" % (
        "the shove, held down", P.SHOVE_N * held_edge_moment_per_n(1) / 1000.0,
        P.SHOVE_N * held_edge_moment_per_n(-1) / 1000.0))
    m_design = max(design_edge_moment(e) for e in (1, -1))
    m_shove = P.SHOVE_N * max(held_edge_moment_per_n(e) for e in (1, -1))
    print("")
    print("  %-14s %22s %22s" % ("", "the design case", "the shove, held down"))
    for t in CANDIDATES:
        s, s_shove = (strip_stress(m, edge_width(), t) for m in (m_design, m_shove))
        print("  %-14s %8.0f MPa %8.2fx %8.0f MPa %8.2fx%s"
              % ("%.0f mm sheet" % t, s, YIELD / s, s_shove, YIELD / s_shove,
                 "  <- modelled" if t == DECK_T_MODEL else ""))
    print("")
    print("  nominal, across one section. The FEA finds the stress gathering")
    print("  round the wells and into the deck bolts above it, so its far")
    print("  field, in build/fea-base-v2.md, is the figure the sheet answers to.")

    print("")
    print("WHAT THIS MEANS")
    print("-" * 72)
    old = yld / strip_stress(f * (MAST_FOOT - SPINE_W_WAS) / 2.0,
                             MAST_FOOT, DECK_T_MODEL)
    print("  1. The span never sizes this deck: it passes by a factor of tens.")
    extra = (P.SPINE_W - SPINE_W_WAS) * 2 * SPINE_HALF_Y * P.SPINE_T / 1000.0
    print("  2. Under the flange the spine takes the couple, which is why it is")
    print("     %.0f mm wide: at %.0f mm the flange's edge would load this sheet"
          % (P.SPINE_W, SPINE_W_WAS))
    print("     alone at %.1fx. The widening cost %.3f kg of 6061 at Z %.0f,"
          % (old, extra * pp.AL6061 / 1000.0, P.SPINE_Z0 + P.SPINE_T / 2))
    print("     below the CG, so it lowers it.")
    sheet_kg = pg["Deck1"]["cm3"] * pp.AL6061 / 1000.0
    print("  3. The couple still has to reach the floor, and fore-aft it does so")
    print("     through this sheet and its casters. That is what sizes it: its")
    print("     section at the spine's edge is at %.2fx nominal in the design"
          % (YIELD / strip_stress(m_design, edge_width(), DECK_T_MODEL)))
    print("     case and %.2fx under the restrained shove, as modelled, %.0f mm"
          % (YIELD / strip_stress(m_shove, edge_width(), DECK_T_MODEL),
             DECK_T_MODEL))
    print("     (ADR-0017) and %.3f kg." % sheet_kg)
    print("  4. What is NOT covered: the robot tipping and landing. Tipping")
    print("     needs only %.0f N, which is easy to reach, and an impact is far"
          % p_tip)
    print("     larger than any static case above; nor where a wall's reaction")
    print("     lands, on the lid and the skirt (restrained-push.py); nor the")
    print("     weight in the held-down case, which the casters' share of it")
    print("     would add to the near pair's moment.")


if __name__ == "__main__":
    main()
