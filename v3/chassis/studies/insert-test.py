"""The test that turns the preload ceiling into a number, and what it misses.

Run:  python chassis/studies/insert-test.py    (plain python - no FreeCAD)

shell-fixing.py put a ceiling on every PETG joint above the skirt: an insert
strips before the bolt is tight, so the joint lives at roughly a quarter of
proof and 0.42 to 2.94 N.m. validation-plan.md then asked for one insert to
be pulled out of one printed boss. This designs that test - and found two
things while designing it that change what the test should be.

  THE CEILING IS THREE ASSUMPTIONS DEEP. PETG at 45 MPa is assumed, the
  insert's length is a typical part rather than a chosen one, and the torque
  comes from a nut factor of 0.20 that is assumed as well. A pull test
  measures past the first two. Only a torque-to-failure test measures past
  all three, because it produces the builder's number directly instead of
  converting a force into one.

  AND NEITHER OF THOSE MEASURES CREEP, WHICH LOOKS LIKE THE REAL LIMIT.
  mast-foot-fixing.py already carries the number: PETG_CREEP, what a printed
  part may sit under for years. Held against the same von Mises rule this
  repo uses everywhere else, sustained is a THIRD of short-term - so the
  ceiling is nearer 8 % of proof than 25 %, and a five-minute pull cannot
  see it. A sustained-load leg is cheap in money and expensive in time, and
  nothing else answers it.

AND TWO THINGS SHELL-FIXING MISSED. The tilt fork meets this exact problem and
does not reduce its preload at all - a 6061 SLEEVE through its plate puts the
clamp path in metal, and the PETG sits beside the load rather than in it.
That option is open to any joint with access to both sides, and it makes all
three tests moot for that joint. And shear does not need the preload either:
a bolted plastic joint normally takes shear in BEARING, not friction, which
is a far better answer than shell-fixing's friction count suggested.

WHAT THIS IS NOT. It runs no test and reports no measurement. Every figure
here is a PREDICTION of what a test would find, and the point of the test is
that the prediction is not evidence. It selects no insert, no bolt and no
scheme, and the coupon's boss is an assumed proportion rather than a part
anyone has bought.

Standalone: imports no CAD. Reads params.py and three sibling studies.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mf = _study("mast-foot-fixing")
sh = _study("shell-fixing")
thermal = _study("skirt-thermal")

BOLTS = sh.BOLTS
PETG_F = mf.PETG_F                  # 45 MPa - ASSUMED, the low end of 45-53
PETG_CREEP = mf.PETG_CREEP          # 15 MPa sustained - ASSUMED
NUT_K = mf.NUT_K                    # 0.20 - ASSUMED
JOINT_MU = mf.JOINT_MU              # 0.20 - ASSUMED
WALL = P.MAST_COVER_T               # the wall the shells are printed at
AL = P.MATERIALS["6061-T6 aluminium"]

# The same von Mises factor this repo applies to a yield everywhere else,
# applied to the sustained figure instead. That is the whole derivation, and
# it is an assumption laid on top of an assumption - which is the reason the
# sustained leg of the test exists rather than a calculation.
CREEP_SHEAR = 0.577 * PETG_CREEP
CREEP_FRAC = CREEP_SHEAR / sh.PETG_SHEAR

# Heat-set insert OUTSIDE diameters, params.INSERT's typical parts - ASSUMED,
# like the lengths, and the coupon has to be redrawn around whatever insert
# is actually bought.
INSERT_OD = {size: v["od"] for size, v in P.INSERT.items()}

# The coupon's boss is params.py's rule, twice the insert's outside
# diameter, the usual one for a heat-set insert in a printed boss - ASSUMED,
# and redrawn round the insert actually bought.
BOSS_RATIO = P.INSERT_BOSS_OVER_OD
BOSS_FLOOR = P.INSERT_FLOOR         # material left under a blind insert

# What a torque driver can actually set. A workshop torque wrench starts
# around 5 N.m; a precision driver covers roughly this band. Stated because
# the answer below lands under it, not to specify a tool.
DRIVER_MIN_NM = 0.1
DRIVER_MAX_NM = 2.0

SAMPLES = 5                         # per configuration - see main()


def short_term(name, d, area):
    """What shell-fixing.py says the joint holds when first tightened."""
    return sh.usable_preload(name, d, area, "PETG", WALL)[0]


def sustained(name, d, area):
    """The same joint after the plastic has had years to relax."""
    return short_term(name, d, area) * CREEP_FRAC


def torque_nm(d, force):
    """Tightening torque for a preload, through the assumed nut factor."""
    return NUT_K * d * force / 1000.0


def bearing_n(d):
    """Shear the bolt shank can pass into the wall by bearing on it.

    The other way a bolted joint takes shear, and the one that does not
    depend on preload at all - which is why plastic joints are normally
    designed this way round.
    """
    return PETG_F * d * WALL


SLEEVE_RATIO = P.SLEEVE_OD_OVER_D   # the fork's 8 mm over M4


def sleeve(d, hole):
    """A 6061 compression limiter at the bolt's FULL preload.

    Same proportions as params.FORK_SLEEVE - outside diameter over bolt
    diameter as the tilt fork has it, bore at the clearance hole. Returns
    (od, area, stress); the od is returned rather than recomputed at the
    print, which is how the table once showed a 12 mm sleeve beside the
    area of a 7.8 mm one.
    """
    od = SLEEVE_RATIO * d
    area = math.pi * (od ** 2 - hole ** 2) / 4.0
    return od, area, sh.preload_n(_area_of(d)) / area


def _area_of(d):
    for _n, bd, _p, _h, area, _w in BOLTS:
        if abs(bd - d) < 1e-9:
            return area
    raise KeyError(d)


def coupon(name):
    """(insert od, insert length, boss od, boss depth) in mm."""
    od, le = INSERT_OD[name], sh.INSERT_LE[name]
    return od, le, BOSS_RATIO * od, le + BOSS_FLOOR


def main():
    print("")
    print("=" * 72)
    print("  THE TEST THAT SETTLES THE PRELOAD CEILING")
    print("=" * 72)

    print("")
    print("-" * 72)
    print("  1. WHAT TODAY'S CEILING IS MADE OF")
    print("-" * 72)
    print("  shell-fixing.py's answer for a %.1f mm PETG wall, and every"
          % WALL)
    print("  assumption standing under it:")
    print("")
    print("  %-24s %-12s %s" % ("input", "value", "comes from"))
    for label, val, src in (
            ("PETG tensile strength", "%.0f MPa" % PETG_F,
             "ASSUMED, low end of 45-53"),
            ("insert length", "%.1f-%.1f mm" % (min(sh.INSERT_LE.values()),
                                                max(sh.INSERT_LE.values())),
             "typical part, not chosen"),
            ("nut factor K", "%.2f" % NUT_K, "ASSUMED, dry steel"),
            ("sustained stress", "%.0f MPa" % PETG_CREEP, "ASSUMED")):
        print("  %-24s %-12s %s" % (label, val, src))
    print("")
    print("  %-6s %12s %12s %s" % ("bolt", "holds", "torque", "of proof"))
    for name, d, _p, _h, area, _w in BOLTS:
        st = short_term(name, d, area)
        print("  %-6s %10.0f N %9.2f N.m %7.0f %%"
              % (name, st, torque_nm(d, st),
                 100.0 * st / (sh.PROOF_MPA * area)))
    print("")
    print("  a PULL test measures past the first two. Only a TORQUE test")
    print("  measures past all three, because the builder's number IS a")
    print("  torque and converting a force into one needs K again.")

    print("")
    print("-" * 72)
    print("  2. THE COUPON")
    print("-" * 72)
    print("  no part in the model has a boss for an insert or a sleeve, so")
    print("  the coupon's is ASSUMED:")
    print("  %.1fx the insert's outside diameter, the usual rule for a heat-set"
          % BOSS_RATIO)
    print("  insert in a printed boss, with %.0f mm left under a blind insert:"
          % BOSS_FLOOR)
    print("")
    print("  %-6s %10s %10s %10s %10s"
          % ("bolt", "insert od", "length", "boss od", "boss deep"))
    for name, _d, _p, _h, _a, _w in BOLTS:
        od, le, bd, dp = coupon(name)
        print("  %-6s %9.1f %9.1f %9.1f %9.1f" % (name, od, le, bd, dp))
    print("")
    print("  !! THE BOSS IS THE TEST'S FIRST PROBLEM. No shell in this model")
    print("     has one. The coupon cannot be cut from the robot, it has to")
    print("     be DESIGNED, and the design it needs is a decision nobody has")
    print("     made - so the test either fixes a boss size or measures one")
    print("     that the robot may not end up using.")
    print("")
    print("  print it in the orientation the real part is printed in. A shell")
    print("  wall stands up, so the layers are horizontal and the insert goes")
    print("  in sideways; a coupon printed flat has its layers the other way")
    print("  and is a different test.")
    print("  %d samples per configuration. That is enough to see scatter and"
          % SAMPLES)
    print("  not enough to set a design allowable. All of one size in ONE")
    print("  print job if the sizes are being compared, SEPARATE jobs if")
    print("  job-to-job variation is the question - one print cannot give")
    print("  both answers.")

    print("")
    print("-" * 72)
    print("  3. TEST A - TIGHTEN TO FAILURE")
    print("-" * 72)
    print("  bolt into the insert, wind it up until something gives, record")
    print("  the torque and WHICH THING gave: the insert spun, the insert")
    print("  pulled, the boss split, or the head sank in. Four modes and the")
    print("  arithmetic only predicts two of them.")
    print("")
    print("  %-6s %12s %14s" % ("bolt", "predicted", "tool band"))
    inside = []
    for name, d, _p, _h, area, _w in BOLTS:
        t = torque_nm(d, short_term(name, d, area))
        ok = DRIVER_MIN_NM <= t <= DRIVER_MAX_NM
        print("  %-6s %9.2f N.m %14s"
              % (name, t, "precision driver" if ok else "outside it"))
        if ok:
            inside.append(name)
    print("")
    print("  a workshop torque wrench starts near 5 N.m and cannot set any")
    print("  of these. A precision driver covers %.1f to %.1f N.m and %d of"
          % (DRIVER_MIN_NM, DRIVER_MAX_NM, len(inside)))
    print("  the %d sizes land inside it - so the tool is the cheap part of"
          % len(BOLTS))
    print("  this test, but it is not the tool most people already own.")

    print("")
    print("-" * 72)
    print("  4. TEST B - PULL IT STRAIGHT OUT")
    print("-" * 72)
    print("  what shell-fixing.py actually computed is an axial force, so")
    print("  this is the leg that checks the ARITHMETIC rather than the")
    print("  builder's number. The coupon's boss sits in a hole in a plate,")
    print("  the load goes on the bolt, the plate holds the boss's shoulder.")
    print("")
    print("  %-6s %10s %12s %16s"
          % ("bolt", "force", "hung mass", "on a 10:1 lever"))
    for name, d, _p, _h, area, _w in BOLTS:
        f = short_term(name, d, area)
        print("  %-6s %8.0f N %10.1f kg %13.1f kg"
              % (name, f, f / 9.81, f / 98.1))
    print("")
    print("  hanging the mass directly is honest and needs no calibration -")
    print("  it is also %.0f kg at the smallest size and out of reach at the"
          % (short_term("M3", 3.0, _area_of(3.0)) / 9.81))
    print("  largest. A lever divides it by its ratio and costs a plank, a")
    print("  pivot and a measurement of the two arms. Driving the bolt with")
    print("  the torque driver from test A is easier still and reintroduces")
    print("  K, which is one of the things being measured - so it is the one")
    print("  method that cannot close this.")

    print("")
    print("-" * 72)
    print("  5. AND NEITHER OF THEM MEASURES CREEP")
    print("-" * 72)
    print("  mast-foot-fixing.py carries PETG_CREEP = %.0f MPa, what a"
          % PETG_CREEP)
    print("  printed part may sit under for years. The same von Mises factor")
    print("  this repo uses for a yield gives")
    print("  %.2f MPa of sustained shear against %.2f at first tightening:"
          % (CREEP_SHEAR, sh.PETG_SHEAR))
    print("")
    print("  %-6s %11s %11s %10s %10s"
          % ("bolt", "first hour", "years", "of proof", "N.m"))
    for name, d, _p, _h, area, _w in BOLTS:
        su = sustained(name, d, area)
        print("  %-6s %9.0f N %9.0f N %8.1f %% %9.2f"
              % (name, short_term(name, d, area), su,
                 100.0 * su / (sh.PROOF_MPA * area), torque_nm(d, su)))
    print("")
    if CREEP_FRAC < 1.0:
        print("  !! SUSTAINED IS %.2f OF SHORT-TERM, so the ceiling is nearer"
              % CREEP_FRAC)
        print("     %.0f %% of proof than the %.0f %% shell-fixing.py printed,"
              % (100.0 * sustained("M3", 3.0, _area_of(3.0))
                 / (sh.PROOF_MPA * _area_of(3.0)),
                 100.0 * short_term("M3", 3.0, _area_of(3.0))
                 / (sh.PROOF_MPA * _area_of(3.0))))
        print("     and A FIVE-MINUTE PULL CANNOT SEE IT. Test C is the same")
        print("     coupon under a constant load for as long as there is")
        print("     patience for, measuring how far the bolt relaxes. It is")
        print("     the cheapest test on this page in money and the only")
        print("     expensive one in time.")
    else:
        print("  sustained is %.2f of short-term, so the plastic's own"
              % CREEP_FRAC)
        print("  strength binds before creep does and there is no creep leg")
        print("  to run - a short pull would be the whole test.")

    print("")
    print("-" * 72)
    print("  6. WHAT THE LOW PRELOAD DOES AND DOES NOT COST")
    print("-" * 72)
    print("  shell-fixing.py counted bolts for a %.0f N shove on FRICTION."
          % P.SHOVE_N)
    print("  Redone at the sustained preload, and beside the other way a")
    print("  bolted joint takes shear - the shank BEARING on the hole, which")
    print("  needs no preload at all:")
    print("")
    print("  %-6s %14s %14s %12s"
          % ("bolt", "on friction", "on bearing", "which wins"))
    # Compared SIZE BY SIZE. The first version of this held the worst
    # friction count against the best bearing count, which is a rigged
    # comparison and said "bearing" even where friction won.
    won = []
    for name, d, _p, _h, area, _w in BOLTS:
        nf = math.ceil(P.SHOVE_N / (JOINT_MU * sustained(name, d, area)))
        nb = math.ceil(P.SHOVE_N / bearing_n(d))
        print("  %-6s %9d bolt%s %9d bolt%s %12s"
              % (name, nf, "s" if nf != 1 else " ", nb,
                 "s" if nb != 1 else " ",
                 "bearing" if nb < nf else "friction"))
        if nb < nf:
            won.append((name, nf, nb))
    print("")
    if len(won) == len(BOLTS):
        gap = max(nf for _n, nf, _nb in won)
        print("  -> FRICTION IS NOT THE MECHANISM HERE, at any size. It")
        print("     wants up to %d bolts where bearing wants %d, and bearing"
              % (gap, max(nb for _n, _nf, nb in won)))
        print("     does not decay. That is the standard answer for a")
        print("     plastic joint, and shell-fixing.py's friction count read")
        print("     worse than the joint really is. What the preload is")
        print("     still FOR is tension - prying lifts the plate off - and")
        print("     keeping the joint from rattling. Neither goes away.")
    elif won:
        print("  -> bearing wins at %s and friction at the rest, so the"
              % ", ".join(n for n, _f, _b in won))
        print("     mechanism depends on the size chosen.")
    else:
        print("  -> friction carries it in no more bolts than bearing at any")
        print("     size, so the preload is doing the work after all.")

    print("")
    print("-" * 72)
    print("  7. AND THE OPTION THAT WOULD MAKE ALL THREE TESTS MOOT")
    print("-" * 72)
    print("  the tilt fork met this exact problem and did NOT reduce its")
    print("  preload. params.FORK_SLEEVE is a %.0f x %.1f x %.0f 6061 tube"
          % (P.FORK_SLEEVE_OD, P.FORK_SLEEVE_ID, P.FORK_FLANGE_T))
    print("  through the fork's plate: bolt head and washer on the sleeve,")
    print("  sleeve on metal, PETG beside the load path instead of in it. Same sleeve")
    print("  proportions at the other sizes, at each bolt's FULL preload:")
    print("")
    print("  %-6s %10s %10s %12s %s"
          % ("bolt", "sleeve od", "area", "stress", "vs 6061 yield"))
    over = []
    for name, d, _p, hole, area, _w in BOLTS:
        od, a, mpa = sleeve(d, hole)
        print("  %-6s %9.1f %9.0f %9.0f MPa %10.2fx"
              % (name, od, a, mpa, AL["yield_mpa"] / mpa))
        if mpa > AL["yield_mpa"]:
            over.append(name)
    print("")
    if not over:
        print("  -> a sleeve carries a FULL preload at every size, so the")
        print("     ceiling, the creep and all three tests stop applying to")
        print("     any joint that gets one.")
    else:
        print("  -> the sleeve is over yield at %s." % ", ".join(over))
    print("     IT IS NOT FREE. It needs access to BOTH sides to fit a nut,")
    print("     and it puts a fastener head on the outside of a shell whose")
    print("     appearance ADR-0002 approved. A blind insert keeps the")
    print("     surface clean and costs the preload; a sleeve keeps the")
    print("     preload and costs the surface. That is an owner's choice")
    print("     between two things this study can price and not rank.")

    print("")
    print("-" * 72)
    print("  8. AND THE OWNER TOOK THE SLEEVE")
    print("-" * 72)
    print("  decisions.py, ADR-0007: the scheme is a %s. So for"
          % D.SHELL_FIX_SCHEME)
    print("  every joint that gets one, the ceiling in section 1, the creep")
    print("  in section 5 and tests A, B and C all stop applying - the")
    print("  clamp path is metal and the plastic carries no preload.")
    print("")
    print("  THAT IS NOT ALL OF THEM. A joint that only LOCATES a part - a")
    print("  sensor cover, say - takes a %s" % D.PETG_FIX_UNCLAMPED)
    print("  instead (ADR-0015), because a sleeve and a nut there buy a")
    print("  preload nothing asks for. Everything above governs those joints,")
    print("  and their torque, %.1f N.m, is PROVISIONAL until this coupon, so"
          % D.INSERT_M3_TORQUE_MAX_NM)
    print("  the test is NARROWED rather than retired: the M3 insert, with its")
    print("  creep leg, instead of a sweep over sizes.")
    print("")
    print("  and the tests do not disappear even where the sleeve wins.")
    print("  Test C measured a joint RELAXING; a sleeved joint cannot relax")
    print("  because the metal carries the preload, but the plastic still")
    print("  bears the bolt in shear, and NOTHING here or anywhere else in")
    print("  this repo has tested PETG in bearing under a steel shank.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  - IT RUNS NO TEST. Every figure here is a prediction of what a")
    print("    test would find, and the whole point is that a prediction is")
    print("    not evidence. Nothing here is a measured result.")
    print("  - it selects no insert, no bolt, no boss and no scheme, and the")
    print("    coupon's boss is an assumed proportion rather than a part")
    print("    anyone has bought. Redraw it around the real insert.")
    print("  - the creep leg rests on ASSUMED sustained stress carried")
    print("    through an assumed shear factor. It says the effect is large")
    print("    enough to go and look; it does not say how large.")
    # skirt-thermal's own figures, so they cannot go stale here
    heat = thermal.geometry()
    sealed_lo, sealed_hi = thermal.sealed_band(heat)
    open_top = thermal.vented_rise(heat["inlet"], heat["outlet"],
                                   heat["height"], thermal.HEAT_W)
    print("  - NO TEMPERATURE, and that is the gap most likely to matter.")
    print("    skirt-thermal.py bounds the skirt's inside at %.0f to %.0f"
          % (thermal.AMBIENT_C + sealed_lo, thermal.AMBIENT_C + sealed_hi))
    print("    deg C with the lid sealing the top, and puts it at %.0f with"
          % (thermal.AMBIENT_C + open_top))
    print("    the top open, by the stack alone through the %.0f cm2 its"
          % (heat["inlet"] / 100.0))
    print("    wells leave at the %s of the axle's slot - a case neither"
          % heat["worst"])
    print("    built, the lid being on, nor chosen, ADR-0014's fan blowing")
    print("    in. Each is one lumped air temperature, not the boss's own,")
    print("    against a PETG softening point of %.0f. Strength and"
          % thermal.PETG_SOFTEN_C)
    print("    creep both fall long before softening. Every figure here is")
    print("    at room temperature, no test above changes that, and a warm")
    print("    coupon is a different test from a cold one.")
    print("  - no vibration, no thermal cycling, no repeated assembly. An")
    print("    insert that survives one tightening may not survive five.")
    print("=" * 72)


if __name__ == "__main__":
    main()
