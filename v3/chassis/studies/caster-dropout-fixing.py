"""The other two fixings ADR-0004 lists, and what is missing from them.

The mast foot bolts into 6 mm of the T-spine's pad. The casters and the
dropouts do not: the two front casters land on bare deck sheet with nothing
under them, and the dropouts reach deck 1 through the T-spine's cross-bar on
the drive axle - or are supposed to.

Two questions, and they turn out to be different in kind:

  CASTERS   is one stem bolt through the sheet strong enough, can it be
            tapped, and does its boss land? Arithmetic, and comfortable.

  DROPOUTS  what holds the tab-and-slot joint together, and what the two M6
            holes in each plate are for. The tabs carry shear; a tie bracket,
            bolted through those holes, carries the uplift and, with the
            tabs, the moment the tyre's offset puts on the joint.

Standalone: imports no CAD, builds nothing.
"""

import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import vendor_specs as V

G = 9.81
PACKED_KG = P.PACKED_KG
DECK_T = P.DECK_T               # the sheet, ADR-0004
DECK_Z = P.DECK_Z                # its underside, and the caster mounting plane

# M6 8.8, the tie bracket's bolts into each dropout plate, Part B
_TIE = P.ISO_METRIC[P.TIE_BOLT_M]
BOLT_D, BOLT_HOLE = _TIE["d"], _TIE["clear"]
PROOF_MPA = 580.0
PRELOAD_FRAC, THREAD_FACTOR = 0.70, 0.5

# The stem caster's one bolt, M12 8.8, on a boss that bears on the deck's
# underside. params.py assumes both until the seller's stem drawing exists.
_STEM = P.ISO_METRIC[P.CASTER_BOLT_M]
STEM_D, STEM_HOLE, STEM_AS = _STEM["d"], _STEM["clear"], _STEM["As"]
BOSS_R = P.CASTER_BOSS_R
CAST_D = V.CASTER_WHEEL_D
# The caster's catalogue page rates it twice: the 120 kg vendor_specs.py
# files, and its own row's 80 kg. Every ratio to the rating is taken on the
# first.
CATALOGUE_ROW_KG = V.CASTER_LOAD_KG_ROW

# Two drive tyres on the axle line and two casters ahead of it: the load
# share is statics, set by the modelled CG, which nobody has weighed yet.
STEP_MM = P.STEP_MM              # cable protectors, the obstacle that exists
HEADINGS = (0, 15, 30, 45, 60, 75, 90)   # a held shove's, deg from ahead

AL = P.MATERIALS["6061-T6 aluminium"]
AL_SHEAR = 0.577 * AL["yield_mpa"]


def climb_ratio(wheel_d, step):
    """Horizontal push to roll a wheel over a step, as a multiple of its load."""
    r = wheel_d / 2.0
    return math.sqrt(2 * r * step - step ** 2) / (r - step)


def caster_share(x_c):
    """The share of the robot's weight the casters carry with their contacts
    at station x_c, the drive tyres on the axle line taking the rest."""
    return (P.PACKED_CG_X - P.AXLE_X) / (x_c - P.AXLE_X)


def held_caster(push, heading_deg, x_c):
    """The near caster's load, N, on a base held down at its drive wheels and
    pushed at the head at a heading from ahead, its contact at x_c:
    (shared, alone). Moments about the axle line put the push's fore-aft
    couple and the weight's on the casters together. Shared, the base is
    rigid: the two casters, at one station, take that equally and the held
    wheels the whole side couple. Alone, the casters take the side couple
    too, until the far one lifts and the near one carries everything. The
    truth turns on how the plates between them twist, which the v3.9 FEA
    settles. Pushed backward the casters lift and the held base tips: no
    held case reaches them that way."""
    h = math.radians(heading_deg)
    fore = ((push * P.HEAD_Z * math.cos(h)
             + PACKED_KG * G * (P.PACKED_CG_X - P.AXLE_X))
            / (x_c - P.AXLE_X))
    if fore <= 0.0:
        return 0.0, 0.0
    side = push * P.HEAD_Z * abs(math.sin(h)) / (2.0 * P.CASTER_YF)
    return fore / 2.0, min(fore, fore / 2.0 + side)


def restrained_push():
    """restrained-push.py, for the stop's reaction on the casters at a wall."""
    spec = importlib.util.spec_from_file_location(
        "restrained_push", paths.study("restrained-push.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def spine_loads():
    """spine-loads.py, for the side couple at the tyres and the tab joint's
    couple, which it checks the members for."""
    spec = importlib.util.spec_from_file_location(
        "spine_loads", paths.study("spine-loads.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def caster_up(c):
    """How hard the more loaded caster presses on the floor in a load state
    of deck-load.py's Case 5, N, or None where neither does."""
    v = max(c.R["CL"], c.R["CR"])
    return v if v > 0.0 else None


def caster_pull(c):
    """How hard a pinned caster is pulled down in a load state, N, or None
    where neither is."""
    v = min(c.R["CL"], c.R["CR"])
    return -v if v < 0.0 else None


def stem_bolt_n(up, across, arm):
    """The stem bolt's tension, N, for a load up at the caster's contact,
    one trail off the stem (negative: a pull down), and one across its
    wheel at arm below the mount. Pressed up, the boss tips about its edge
    nearer the contact; pulled down, about its far edge, and the bolt holds
    the pull as well."""
    lever = (P.CASTER_TRAIL - BOSS_R if up >= 0.0
             else P.CASTER_TRAIL + BOSS_R)
    return (abs(up) * lever + across * arm) / BOSS_R


def preload_n():
    """An M6 8.8's preload, N: the tie bracket's bolts and the deck bolts."""
    return PRELOAD_FRAC * PROOF_MPA * _TIE["As"]


def base_rows():
    """The tie brackets' bolts' row in the table of every link the mast's
    couple crosses, mast-foot-fixing.py's: (link, design margin, its
    heading, shove margin, its heading, what settles it). Separation: the
    worse of the bracket's two bolts into the plate under the joint's
    couple, and the two deck bolts through its leg under the uplift."""
    sl = spine_loads()
    dl, out = sl.deck_load(), []
    for kind in ("design", "shove"):
        f, c_f = dl.worst(sl.couple_n, kind)
        up, c_u = dl.worst(sl.uplift_n, kind)
        got = [(preload_n() / (f / 2.0), c_f.deg)]
        if up is not None:
            got.append((preload_n() / (up / 2.0), c_u.deg))
        out.append(min(got))
    return [("the tie bracket's bolts, separation", out[0][0], out[0][1],
             out[1][0], out[1][1], "test")]


def edge_clearance(x, y):
    """Distance from (x, y) in to deck 1's rounded outline; the same test as
    base-envelope.py's clearance()."""
    # past both of a corner's tangent points, its arc is the edge
    for (cx, cy, r), (sx, sy) in zip(P.corners(),
                                     ((1, 1), (-1, 1), (-1, -1), (1, -1))):
        if sx * (x - cx) > 0 and sy * (y - cy) > 0:
            return r - math.hypot(x - cx, y - cy)
    return min(P.BASE_XF - x, x - P.BASE_XR, P.BASE_Y - abs(y))


def main():
    print("PART A - THE CASTERS, INTO BARE %.0f mm SHEET" % DECK_T)
    print("=" * 72)
    print("  the two casters sit at the deck's front corners with NOTHING under")
    print("  them - no spine, no rib, just the sheet. So this is the case")
    print("  ADR-0004 was really asking about.")

    print("")
    print("1. WHAT ONE CASTER ACTUALLY CARRIES")
    print("-" * 72)
    total = PACKED_KG * G
    print("  the robot weighs %.0f N, on two drive tyres on the axle line and"
          % total)
    print("  %d casters ahead of it, so the split is statics: the casters carry"
          % len(P.CASTERS))
    print("  the CG's %.1f mm lead over the axle against their contacts' reach,"
          % (P.PACKED_CG_X - P.AXLE_X))
    print("  which the trail moves with the way each caster last rolled:")
    print("")
    ratio = climb_ratio(CAST_D, STEP_MM)
    print("    %-30s %7s %10s %12s %12s"
          % ("caster contact", "both", "per caster", "climb push",
             "on the mount"))
    print("    %-30s %7s %10s %12s %12s"
          % ("", "", "N", "N at %.0f mm" % STEP_MM, "N.m"))
    worst_v = worst_m = 0.0
    for label, x_c in (("behind its pivot, X %+.0f" % (P.CASTER_F - P.CASTER_TRAIL),
                        P.CASTER_F - P.CASTER_TRAIL),
                       ("ahead of it, X %+.0f" % (P.CASTER_F + P.CASTER_TRAIL),
                        P.CASTER_F + P.CASTER_TRAIL)):
        share = caster_share(x_c)
        v = total * share / len(P.CASTERS)
        h = v * ratio
        m = h * (DECK_Z / 1000.0)
        worst_v, worst_m = max(worst_v, v), max(worst_m, m)
        print("    %-30s %6.0f%% %10.1f %12.1f %12.2f"
              % (label, 100 * share, v, h, m))
    print("")
    print("  the climb push is %.2fx the caster's load, from rolling a %.0f mm"
          % (ratio, CAST_D))
    print("  wheel over a %.0f mm step, and it acts at the floor - so the mount"
          % STEP_MM)
    print("  sees it x the %.0f mm mounting height." % DECK_Z)

    print("")
    print("2. WHAT THE ONE STEM BOLT SEES")
    print("-" * 72)
    # the boss tips about its far edge, so the bolt at its centre holds the
    # moment on a lever of one boss radius
    t_bolt = worst_m * 1000.0 / BOSS_R
    print("  worst case above: %.1f N down and %.2f N.m of overturning, held"
          % (worst_v, worst_m))
    print("  by one M%.0f through a %.0f mm boss that tips about its edge."
          % (STEM_D, 2 * BOSS_R))
    print("")
    print("  %-34s %10.1f N" % ("tension in the bolt, from the moment", t_bolt))
    print("  %-34s %10.1f N" % ("shear in the bolt, from the climb push",
                                worst_m / (DECK_Z / 1000.0)))
    proof = PROOF_MPA * STEM_AS
    print("  %-34s %10.0f N  the bolt is at %.2f%% of it"
          % ("an M%.0f 8.8 proofs at" % STEM_D, proof, 100 * t_bolt / proof))
    print("")
    rp = restrained_push()
    # the casters' contacts trailing behind their pivots, as after driving
    # forward: the shorter arm about the axle, so the larger load
    x_c = P.FRONT_SUPPORT_X
    print("  the shove held down at the drive wheels, swept over headings from")
    print("  ahead, the weight's share included, each caster's contact at X %+.0f:"
          % x_c)
    print("")
    print("    %-8s %22s %26s" % ("heading", "rigid base, shared",
                                  "near caster alone, bound"))
    for deg in HEADINGS:
        shared, alone = held_caster(P.SHOVE_N, deg, x_c)
        print("    %4d deg %8.0f N %5.2fx rated %10.0f N %5.2fx rated"
              % (deg, shared, shared / G / V.CASTER_LOAD_KG,
                 alone, alone / G / V.CASTER_LOAD_KG))
    fine = [held_caster(P.SHOVE_N, d / 2.0, x_c) for d in range(181)]
    at_shared = max(range(181), key=lambda d: fine[d][0]) / 2.0
    at_alone = max(range(181), key=lambda d: fine[d][1]) / 2.0
    top_shared, top_alone = fine[int(2 * at_shared)][0], fine[int(2 * at_alone)][1]
    print("  on the catalogue row's own %.0f kg every ratio here is %.2fx higher."
          % (CATALOGUE_ROW_KG, V.CASTER_LOAD_KG / CATALOGUE_ROW_KG))
    print("")
    print("  the rigid base's most is %.0f N, at %.0f deg; the bound's is %.0f N"
          % (top_shared, at_shared, top_alone))
    print("  at %.1f deg, both held at the drive wheels. Pushed backward a base"
          % at_alone)
    print("  held there tips; pinned at its casters, they pull instead.")
    sl = spine_loads()
    dl = sl.deck_load()
    up_max, c_up = dl.worst(caster_up, "shove")
    pull_max, c_pull = dl.worst(caster_pull, "shove")
    print("")
    print("  over every heading, each trail state and every restraint of the")
    print("  held shove (deck-load.py, Case 5), a caster is pressed hardest,")
    print("  %.0f N, at %d deg, %s:" % (up_max, c_up.deg, c_up.trail))
    print("  %s, %s; the far one is then" % (c_up.restraint, c_up.share))
    print("  pulled down with %.0f N. A caster is pulled hardest, %.0f N, at"
          % (-min(c_up.R["CL"], c_up.R["CR"]), pull_max))
    print("  %d deg, %s: %s," % (c_pull.deg, c_pull.trail, c_pull.restraint))
    print("  %s." % c_pull.share)
    print("")
    print("  the load cases load a near caster far harder than a step. Its")
    print("  contact trails %.0f mm off the stem, so a load up tips the boss"
          % P.CASTER_TRAIL)
    print("  about its edge nearer the contact, %.0f mm in, and a load across"
          % (P.CASTER_TRAIL - BOSS_R))
    print("  bends it over the height it acts below the mount; a pull down")
    print("  tips it about its far edge, %.0f mm out, and the bolt holds the"
          % (P.CASTER_TRAIL + BOSS_R))
    print("  pull too:")
    print("")
    _lid, stop = rp.wall_reactions(end=1)
    cases = (
        # at the tip one caster can carry the whole doubled weight, and the
        # push goes out at its contact if the wheels do not take it
        ("the design case, one caster at the tip", P.SHOVE_FACTOR * total,
         P.SHOVE_FACTOR * P.MAST_TIP_MAX_N, DECK_Z),
        ("the shove held, rigid base, %.0f deg" % at_shared, top_shared, 0.0,
         DECK_Z),
        ("the shove held, caster alone, %.0f deg" % at_alone, top_alone, 0.0,
         DECK_Z),
        ("the shove held, every heading, %d deg" % c_up.deg, up_max, 0.0,
         DECK_Z),
        ("a caster pinned and pulled, %d deg" % c_pull.deg, -pull_max, 0.0,
         DECK_Z),
        ("the shove, a stop behind it at a wall", total / 2.0, stop / 2.0,
         DECK_Z - rp.WHEEL_R))
    print("    %-40s %7s %8s %9s %7s"
          % ("", "up", "across", "tension", "proof"))
    t_worst = t_bolt
    for label, up, across, arm in cases:
        t_case = stem_bolt_n(up, across, arm)
        t_worst = max(t_worst, t_case)
        print("    %-40s %5.0f N %6.0f N %7.0f N %6.1f%%"
              % (label, up, across, t_case, 100 * t_case / proof))
    print("  the design case puts the robot's whole weight, doubled, on the")
    print("  caster it tips about, with the push at its contact should the")
    print("  wheels not take it; the held-down shove's casters carry its")
    print("  couple about the axle line (deck-load.py, Cases 4 and 5), and a")
    print("  base pinned at its casters pulls one down; at a wall ahead a stop")
    print("  holds the casters back (restrained-push.py).")
    print("")
    print("  the caster's filed rating, %.0f kg - its catalogue page's own row"
          % V.CASTER_LOAD_KG)
    print("  says less (vendor_specs.py) - against what it carries up:")
    over = []
    for label, up, _across, _arm in cases:
        kg = up / G
        if up < 0.0:
            print("    %-40s pulled %.1f kg: in no rating" % (label, -kg))
            continue
        if kg > V.CASTER_LOAD_KG:
            over.append(label)
        print("    %-40s %6.1f kg, %.2fx it%s"
              % (label, kg, kg / V.CASTER_LOAD_KG,
                 "  OVER" if kg > V.CASTER_LOAD_KG else ""))
    print("  on the catalogue row's own %.0f kg each is %.2fx higher: the rigid"
          % (CATALOGUE_ROW_KG, V.CASTER_LOAD_KG / CATALOGUE_ROW_KG))
    print("  base's at %.2fx, over it, and the worst at %.2fx. A stop's push"
          % (top_shared / G / CATALOGUE_ROW_KG,
             max(up for _l, up, _a, _r in cases) / G / CATALOGUE_ROW_KG))
    print("  across its wheel is in no rating, nor a swivel pulled apart by a")
    print("  pinned caster.")
    print("")
    print("  -> the bolt is far from its proof load in every case, so this")
    print("     fixing is not strength-limited.%s"
          % (" The caster itself may be:" if over else ""))
    if over:
        print("     %d of the held shove's cases put more on it than its rating,"
              % len(over))
        print("     the rigid base %s. How the twist splits between the"
              % ("among them" if top_shared / G > V.CASTER_LOAD_KG
                 else "not among them"))
        print("     casters and the wheels is the v3.9 FEA's to find.")

    print("")
    print("3. BUT CAN %.0f mm SHEET BE TAPPED?" % DECK_T)
    print("-" * 72)
    a3 = THREAD_FACTOR * math.pi * STEM_D * DECK_T
    strip3 = a3 * AL_SHEAR
    preload = PRELOAD_FRAC * proof
    print("  %.0f mm of engagement is %.2f x D. Thread shear area %.1f mm2,"
          % (DECK_T, DECK_T / STEM_D, a3))
    print("  stripping at %.2f kN against a %.2f kN preload - %.2fx."
          % (strip3 / 1000.0, preload / 1000.0, strip3 / preload))
    print("")
    print("  -> you cannot even TIGHTEN a bolt into a tapped %.0f mm hole."
          % DECK_T)
    print("     The thread goes before the bolt is preloaded: a nut and washer")
    print("     on top of the deck, or a doubler.")
    print("")
    print("  what the alternatives hold, against the largest bolt tension")
    print("  above, %.0f N:" % t_worst)
    print("")
    washer_od = _STEM["washer_od"]
    pull = math.pi * washer_od * DECK_T * AL_SHEAR
    brg = STEM_HOLE * DECK_T * AL["yield_mpa"]
    for lbl, cap, note in (
            ("nut + %.0f mm washer" % washer_od, pull, "sheet pull-through"),
            ("bearing on the hole", brg, "if it slips into contact")):
        print("    %-28s %8.1f kN  %6.0fx  %s"
              % (lbl, cap / 1000.0, cap / t_worst, note))
    print("")
    print("  -> %.0fx to spare at the least. The sheet holds a fastening"
          % (min(pull, brg) / t_worst))
    print("     easily; what it cannot do is hold a THREAD.")

    print("")
    print("4. EDGE DISTANCE AND THE BOSS")
    print("-" * 72)
    need = 1.5 * STEM_HOLE
    worst = min(edge_clearance(x, y) for _name, x, y in P.CASTER_PAIRS)
    print("  a bolt wants %.1f mm to any free edge (1.5 x hole). The worst"
          % need)
    print("  stem centre is %.1f mm inside deck 1's rounded outline - %s -"
          % (worst, "ok" if worst >= need else "TIGHT"))
    print("  and its %.0f mm boss clears the edge by %.1f mm."
          % (2 * BOSS_R, worst - BOSS_R))
    print("")
    print("  ! the stem version, its M%.0f bolt and its %.0f mm boss are ASSUMED."
          % (STEM_D, 2 * BOSS_R))
    print("    The owner has asked the seller for it; nothing here is a")
    print("    drawing yet, and one delivered caster settles it.")

    print("")
    print("PART B - THE DROPOUTS")
    print("=" * 72)
    print("  the dropout plates do not bolt to deck 1 directly. Each has %d"
          % P.TAB_N)
    print("  tabs %.0f mm wide on top, which pass UP through slots in the"
          % P.TAB_W)
    print("  T-spine's cross-bar on the drive axle; the cross-bar then bolts to")
    print("  deck 1, and its stem runs forward to the pad under the base plug.")
    print("  So the load path is dropout -> tab -> cross-bar -> stem and deck.")

    print("")
    print("5. WHAT SECURES THE TAB JOINT")
    print("-" * 72)
    print("  the slots are cut %.1f mm oversize, so the tabs are a SLIP FIT, and"
          % (2 * P.TAB_FIT))
    print("  a slip fit carries shear and nothing else. A tie bracket carries")
    print("  the rest.")
    print("")
    tie = sl.F_TIE
    shear_area = P.TAB_N * P.TAB_W * P.BRK_T
    up_design = sl.side_push(P.MAST_DESIGN_NM)[1]
    up_shove = sl.side_push(P.SHOVE_NM)[1]
    print("  what the joint has to carry:")
    print("    %-38s %8.0f N per side"
          % ("the dropout tie load, sideways", tie))
    print("    %-38s %8.0f N per side"
          % ("uplift, mast couple %.1f N.m" % P.MAST_DESIGN_NM, up_design))
    print("    %-38s %8.0f N per side"
          % ("uplift, restrained shove %.1f N.m" % P.SHOVE_NM, up_shove))
    held_fwd = rp.hold_down()[0]
    print("    %-38s %8.0f N per side"
          % ("pull, the shove held, pushed forward", held_fwd / 2.0))
    # every heading, the weight in, the motor's own weight hanging on its
    # dropout where its tyre is held down (spine-loads.py's sweep)
    both, c_both = dl.worst(sl.uplift_n, "shove")
    turn, c_turn = dl.worst(
        lambda c: max(abs(sl.axle_force(c, s)) for s in sl.WHEELS), "shove")
    print("    %-38s %8.0f N per side"
          % ("the shove held, at its worst heading", both))
    print("    %-38s %8.1f N.m per side"
          % ("and its moment about X, at the joint", sl.joint_couple(turn)[0]))
    print("  the last two over every heading, the weight in (deck-load.py,")
    print("  Case 5), the motor's own weight hanging on a dropout whose tyre is")
    print("  held down:")
    for what, c in (("the pull", c_both), ("the moment", c_turn)):
        print("    %-10s at %d deg, %s, %s," % (what, c.deg, c.trail,
                                              c.restraint))
        print("    %-10s %s" % ("", c.share))
    print("  the uplift is the side couple, carried back from the base plug by")
    print("  the T-spine's stem and reaching the floor at the tyres, %.0f mm"
          % P.TRACK)
    print("  apart (spine-loads.py). Fore-aft the drive axle is the support's")
    print("  rear edge: a backward tip presses the dropouts down, and a base held")
    print("  down at its wheels and pushed forward pulls them up, its casters")
    print("  carrying the couple about the axle line from their contacts behind")
    print("  their pivots. Each tyre's centre plane stands %.0f mm outboard of"
          % P.BRK_ARM)
    print("  its plate's mid-plane, so whatever it carries up or down turns the")
    print("  joint about X as well. The v3.9 FEA computes the tie brackets for")
    print("  these.")
    print("")
    print("  the TABS take the shear: %d x %.0f x %.0f = %.0f mm2 at %.0f MPa is"
          % (P.TAB_N, P.TAB_W, P.BRK_T, shear_area, AL_SHEAR))
    print("  %.1f kN, %.0fx the tie load, and they locate the two plates against"
          % (shear_area * AL_SHEAR / 1000.0, shear_area * AL_SHEAR / tie))
    print("  each other.")
    print("")
    print("  THE TIE BRACKET: one %.0f x %.0f x %.0f 6061 angle per dropout, %.0f"
          % (P.TIE_LEG, P.TIE_LEG, P.TIE_T, P.TIE_LEN))
    print("  long, in the open space under the cross-bar. Its vertical leg bolts")
    print("  to the plate, spot-faced down to %.0f mm under each bolt's head;"
          % P.TIE_SEAT_T)
    print("  its horizontal leg is threaded onto the two")
    print("  deck-to-spine bolts that already pass through there, so the SPINE")
    print("  gets no new hole and the deck pattern does not move. spine-loads.py")
    print("  checks it:")
    print("")
    z_tie, lever = sl.Z_TIE, sl.TIE_LEVER
    print("    %-30s %9s %11s %8s" % ("", "uplift", "at the heel", "margin"))
    cases = (("mast couple, design", up_design),
             ("restrained shove", up_shove),
             ("the shove held, worst heading", both))
    for lbl, up in cases:
        sig = up * lever / z_tie
        print("    %-30s %7.0f N %8.1f MPa %6.1fx"
              % (lbl, up, sig, AL["yield_mpa"] / sig))
    print("")
    proof6 = PROOF_MPA * _TIE["As"]
    print("  the joint's moment goes into the tabs, bearing in the cross-bar's")
    print("  notches, and the bracket's two M%.0f into the plate, %.0f mm below,"
          % (BOLT_D, sl.TAB_ARM))
    print("  as a couple. One way round the plate's foot bears on the bracket's")
    print("  leg; the other it pulls on the two bolts, each to:")
    print("")
    print("    %-30s %9s %8s %9s %7s" % ("", "moment", "couple", "per bolt",
                                       "proof"))
    for lbl, up in cases[:-1] + (("the shove held, worst heading", turn),):
        m, f, _tabs, _leg = sl.joint_couple(up)
        print("    %-30s %5.1f N.m %6.0f N %7.0f N %6.1f%%"
              % (lbl, m, f, f / 2.0, 100 * f / 2.0 / proof6))
    print("  of an M%.0f 8.8's %.0f N proof, each case's whole moment taken"
          % (BOLT_D, proof6))
    print("  either way round. The tabs' bearing and the leg's bending under")
    print("  it are spine-loads.py's.")
    _link, sep_d, deg_d, sep_s, deg_s, _how = base_rows()[0]
    print("  against their %.2f kN preload, the worse of these two bolts and"
          % (preload_n() / 1000.0))
    print("  the deck bolts through the leg, each pair taking half the pull,")
    print("  holds the shove at %.1fx from separating, at %d deg, and the"
          % (sep_s, deg_s))
    print("  design case at %.1fx, at %d deg. Prying and slip need contact, which"
          % (sep_d, deg_d))
    print("  only the push test has (docs/validation-plan.md).")
    print("")
    print("  -> the legs' width is set by bolt edge distance and by what is")
    print("     stock, and their %.0f mm by the stop at one tyre at a wall behind"
          % P.TIE_T)
    print("     (restrained-push.py). It costs %.3f kg per side at Z %.0f - below"
          % ((P.TIE_LEG * P.TIE_T + (P.TIE_LEG - P.TIE_T) * P.TIE_T)
             * P.TIE_LEN / 1000.0 * AL["density"] / 1000.0,
             P.SPINE_Z0 - P.TIE_LEG / 2))
    print("     the CG, so it lowers it.")

    print("")
    print("6. THE BRACKET'S BOLTS")
    print("-" * 72)
    print("  two %.1f mm holes per plate, at X +-%.0f about the axle, inboard of"
          % (BOLT_HOLE, P.TIE_BOLT_X))
    print("  the deck bolts above them so a socket reaches past, and at Z %.0f"
          % P.TIE_BOLT_Z)
    print("  from the bracket's vertical leg, their axis along Y - horizontal,")
    print("  through the plate's thickness, for bolts into that leg. The leg")
    print("  is notched up from its foot round the axle's nut, R%.2f, and the"
          % sl.NOTCH_R)
    print("  notch is each bolt's nearest edge.")
    print("")
    slot_r = (P.AXLE_FLAT + 2 * P.SLOT_FIT) / 2.0
    # to the slot's straight run between its two end centres, less its radius
    dz = P.TIE_BOLT_Z - P.AXLE_Z
    gap = (math.hypot(P.TIE_BOLT_X, dz - max(-P.SLOT_END_C,
                                             min(P.SLOT_END_C, dz)))
           - slot_r - BOLT_HOLE / 2)
    for lbl, e in (("bolt to the axle slot", gap),
                   ("bolt to the bracket leg's free end", P.TIE_LEG / 2),
                   ("bolt to the leg's notch round the nut", sl.NOTCH_EDGE)):
        print("  %-38s %6.1f mm  %.2f x hole  %s"
              % (lbl, e, e / BOLT_HOLE, "ok" if e / BOLT_HOLE >= 1.5 else "TIGHT"))
    for lbl, e in (("its spot-face's rim to the free end", sl.SEAT_TO_FOOT),
                   ("its spot-face's rim to the notch", sl.SEAT_TO_NOTCH)):
        print("  %-38s %6.1f mm  the leg's whole %.0f mm beyond"
              % (lbl, e, P.TIE_T))
    print("")
    print("  each bolt's head sits on its washer in a spot-face, R%.1f, the leg"
          % sl.SEAT_R)
    print("  %.0f mm thick under it, so the bolt grips %.0f mm: the leg there and"
          % (P.TIE_SEAT_T, P.TIE_SEAT_T + P.BRK_T))
    print("  the %.0f mm plate. The rim reaches no edge, so each edge distance"
          % P.BRK_T)
    print("  above stands on the leg's whole %.0f mm (spine-loads.py)." % P.TIE_T)

    print("")
    print("WHAT THIS MEANS")
    print("-" * 72)
    print("  1. The CASTER fixing is comfortable on strength and cannot be")
    print("     tapped. One stem bolt with a nut and washer, or a doubler,")
    print("     and its boss lands on the deck - on an ASSUMED stem caster.")
    if over:
        print("     The caster itself may be over its rating under the held-down")
        print("     shove: the bound says so, and the v3.9 FEA decides it.")
    print("  2. The DROPOUT fixing is the tab joint for shear and the tie")
    print("     bracket for uplift, bolted through the two horizontal M%.0f holes"
          % BOLT_D)
    print("     in each plate; the tabs and the bracket take the joint's moment")
    print("     between them as a couple.")
    print("")
    print("WHAT THIS DOES NOT COVER")
    print("-" * 72)
    for line in ("the caster as delivered. The stem version, its bolt and "
                 "its boss are assumed until the seller's drawing arrives; "
                 "resize this then.",
                 "how the uplift really splits. Section 5 puts the WHOLE "
                 "mast couple into the two dropouts, sideways, and section "
                 "2 brackets the casters' share of a held shove. The v3.9 "
                 "FEA computes the split: the casters take part of a "
                 "sideways couple through deck 1, so taking all of it on "
                 "either side is the conservative end, not the true one.",
                 "getting a spanner to the tie bracket's nuts, under the "
                 "T-spine's cross-bar at the drive axle.",
                 "the load share between tyres and casters, which rests on "
                 "the modelled CG until the robot is weighed.",
                 "a dynamic obstacle strike. The climb ratio is the STATIC "
                 "force to roll over a step, not what hitting one at "
                 "speed does. threshold-crossing.py takes a threshold "
                 "crossed at the cruise cap both ways, and the strike of "
                 "reversing over a step on the dropouts.",
                 "the caster's fork and swivel under a stop's push across "
                 "its wheel, which only the seller can rate.",
                 "local plate bending of the sheet under the caster's "
                 "footprint. deck-load.py checks the span; this is the patch.",
                 "the dropout-to-motor interface and the axle flats, which "
                 "spine-loads.py does check.",
                 "any test."):
        first = True
        for chunk in _wrap(line, 68):
            print("  %s %s" % ("-" if first else " ", chunk))
            first = False


def _wrap(text, w):
    out, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > w:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        out.append(line)
    return out


if __name__ == "__main__":
    main()
