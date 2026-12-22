# FROZEN with v2. chassis/studies/mast-foot-fixing.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=07e4b5fb9895
# See build/v2/README.md.
"""The column's base plug, and the four bolts that hold the whole upper body on.

ADR-0012 put the mast's moment on METAL all the way to the spine. The column
stands on a machined 6061 plug - a flange on deck 1 and a solid spigot up
inside the tube, joined to it by sixteen cross bolts - and the four mast bolts
clamp the flange through deck 1 and the spine to nuts. From the top:

    column, 40 x 40 x 2 6061 tube        the cable window in its front face
      16 cross bolts, bearing in its 2 mm wall
    the plug's spigot, solid 6061        up inside the tube
    the plug's flange, 6061              on deck 1
      4 mast bolts, through-bolt and nut
    deck 1, 6061-T6 sheet                clamped between
    spine, 6 mm 6061-T6                  the plates are build/fea-base-v2.py's

Every link is checked in the design case and under the restrained shove,
from EVERY heading, against the margins the owner set at the load-path gate
and ADR-0018 kept: decisions.MAST_PLUG_MIN_DESIGN and MAST_PLUG_MIN_SHOVE. A
square tube is weakest when bent across its diagonal, and a square bolt
pattern loads one corner bolt hardest the same way, so a push along an axis
is not the worst.

fastener-scheme.py, insert-test.py, shell-fixing.py and skirt-fixing.py
import this study's bolt figures and its PETG properties, so they stay here.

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
import decisions as D


def deck_load():
    """deck-load.py, for the push at which deck 1's section yields."""
    spec = importlib.util.spec_from_file_location(
        "deck_load", paths.study("deck-load.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DECK_T = P.DECK_T                # the sheet, ADR-0017
SEAT_Z = P.DECK_Z + DECK_T       # the flange's underside: deck 1's top face

# The mast bolt, coarse, through deck 1 and the spine to a nut.
BOLT = P.ISO_METRIC[P.MAST_BOLT_M]
BOLT_D, BOLT_PITCH, BOLT_HOLE = BOLT["d"], BOLT["pitch"], BOLT["clear"]
BOLT_AS = BOLT["As"]             # tensile stress area, mm2
WASHER_OD = BOLT["washer_od"]
GRADE = ("8.8", 580.0, 640.0)    # name, proof MPa, yield MPa
PRELOAD_FRAC = 0.70              # of proof, the usual target
NUT_K = 0.20                     # torque coefficient, dry steel - ASSUMED
BOLT_SHEAR = 0.6 * 800.0         # MPa, class 8.8 - ASSUMED, 0.6 of tensile

# 0.5 x pi x d x Le is the conservative end of the usual approximations for
# internal thread shear area; some references use 0.6. Stated, not hidden.
THREAD_FACTOR = 0.5
JOINT_MU = 0.20                  # aluminium on aluminium, dry - ASSUMED

AL = P.MATERIALS["6061-T6 aluminium"]
AL_SHEAR = 0.577 * AL["yield_mpa"]          # von Mises

# PETG, for the shroud here and for the studies that import these.
PETG_F = 45.0                    # MPa tensile - the low end of 45-53, ASSUMED
# Interlayer (Z) strength, the weak direction. PETG bonds between layers at
# roughly half its in-plane value; the exact figure depends on the print and
# is NOT measured here.
PETG_INTERLAYER = 25.0
PETG_CREEP = 15.0                # MPa a printed part may sit under for years -
                                 # ASSUMED

# The two loads, as the push at the head that makes each one, so both load
# every height of the joint the same way.
DESIGN_NM = P.MAST_DESIGN_NM                # deck-load.py, free-standing push
SHOVE_N = P.SHOVE_N                         # restrained-push.py, 75 kg adult
LEVER_M = P.SHOVE_LEVER_M                   # the hand at the head, to deck 1
CASES = (("design", DESIGN_NM / LEVER_M), ("shove", SHOVE_N))
TARGET = {"design": D.MAST_PLUG_MIN_DESIGN, "shove": D.MAST_PLUG_MIN_SHOVE}

CROSS = P.ISO_METRIC[P.PLUG_CROSS_M]
SPIGOT = P.COL_SIDE - 2 * P.COL_WALL - 2 * P.SPIGOT_FIT
HEADINGS = range(0, 360)         # degrees; 1 deg finds the diagonal exactly


# T-stub prying (Struik and de Back; AISC 15th ed. Part 9), inverted to give
# the bolt force for a KNOWN tension instead of checking a capacity.
#
#   b  clear distance from the material that PULLS - the stem - to the bolt
#   a  bolt to the flange's nearest free edge, which is where it can pry against
#   p  tributary length of flange per bolt
#   t  flange thickness at the bolt
#
# t_c is the thickness at which the flange carries T in bending with no edge
# contact at all. At or above it the bolt sees T and nothing more.
def prying(t_bolt, b, a, t, p, hole=BOLT_HOLE, f=PETG_F):
    """Returns (factor, t_c, rho, delta, alpha, bound)."""
    bp = b - BOLT_D / 2.0
    ap = min(a, 1.25 * b) + BOLT_D / 2.0
    rho = bp / ap
    delta = 1.0 - hole / p
    t_c = math.sqrt(4.0 * t_bolt * bp / (p * f))
    alpha = max(0.0, min(1.0, ((t_c / t) ** 2 - 1.0) / delta))
    return 1.0 + delta * alpha * rho, t_c, rho, delta, alpha, bound_of(delta, rho)


def bound_of(delta, rho):
    """The prying ceiling, for an infinitely flexible flange."""
    return 1.0 + delta * rho


def moment_nmm(push_n, z):
    """What a push at the head bends the column with at height z."""
    return push_n * (P.HEAD_Z - z)


def tube_section(cuts):
    """(A, x_bar, y_bar, Ixx, Iyy, Ixy) of the tube with cuts in its walls.

    Each cut is (face, centre, width): a hole of that width through the wall
    on face '+x', '-x', '+y' or '-y', centred that far along the face from
    its middle. Sharp corners, as the repo's I = 73365 mm4 takes them. Iyy is
    about the Y axis, so it carries a moment from a fore-aft push.
    """
    h, w = P.COL_SIDE / 2.0, P.COL_WALL
    rects = [(-h, h, -h, h, 1), (-(h - w), h - w, -(h - w), h - w, -1)]
    for face, c, width in cuts:
        s = 1 if face[0] == "+" else -1
        lo, hi = sorted((s * (h - w), s * h))
        if face[1] == "x":
            rects.append((lo, hi, c - width / 2, c + width / 2, -1))
        else:
            rects.append((c - width / 2, c + width / 2, lo, hi, -1))
    area = [g * (x1 - x0) * (y1 - y0) for x0, x1, y0, y1, g in rects]
    a = sum(area)
    xb = sum(ai * (r[0] + r[1]) / 2 for ai, r in zip(area, rects)) / a
    yb = sum(ai * (r[2] + r[3]) / 2 for ai, r in zip(area, rects)) / a
    iyy = sum(ai * ((r[1] - r[0]) ** 2 / 12 + ((r[0] + r[1]) / 2 - xb) ** 2)
              for ai, r in zip(area, rects))
    ixx = sum(ai * ((r[3] - r[2]) ** 2 / 12 + ((r[2] + r[3]) / 2 - yb) ** 2)
              for ai, r in zip(area, rects))
    ixy = sum(ai * ((r[0] + r[1]) / 2 - xb) * ((r[2] + r[3]) / 2 - yb)
              for ai, r in zip(area, rects))
    return a, xb, yb, ixx, iyy, ixy


def peak_stress(cuts, m_nmm):
    """The worst bending stress over every heading, and the heading.

    The cuts are symmetric about at least one axis, so Ixy is zero and each
    heading's stress is two plain bending terms; it peaks at a corner of the
    tube, which no cut here removes.
    """
    _a, xb, yb, ixx, iyy, ixy = tube_section(cuts)
    assert abs(ixy) < 1e-6 * iyy
    h = P.COL_SIDE / 2.0
    best = (0.0, 0)
    for k in HEADINGS:
        c, s = math.cos(math.radians(k)), math.sin(math.radians(k))
        for x in (-h, h):
            for y in (-h, h):
                sig = abs(m_nmm * (c * (x - xb) / iyy + s * (y - yb) / ixx))
                if sig > best[0]:
                    best = (sig, k)
    return best


def holes(faces):
    """The cross-bolt holes one level puts through the given faces."""
    return [(f, s * P.PLUG_CROSS_OFF, CROSS["clear"])
            for f in faces for s in (1, -1)]


def cross_bolt_n(push_n, levels):
    """The worst cross bolt of one bearing set, in N.

    An elastic bolt group: four bolts at each of its two levels, the moment a
    couple about their centroid, the shear shared by all eight. A push along
    the set's own axis is its worst - one at an angle is shared with the
    other set - so this is the heading that sizes it.
    """
    zc = sum(levels) / len(levels)
    s = 4 * sum((z - zc) ** 2 for z in levels)
    mc = moment_nmm(push_n, zc)
    return max(mc * abs(z - zc) / s for z in levels) + push_n / 8.0


def bearing_cap():
    """What one cross bolt bears in the column's own wall, in N."""
    return AL["yield_mpa"] * CROSS["d"] * P.COL_WALL


def mast_bolt_n(push_n):
    """The most tension any mast bolt takes, over every heading, and where.

    Elastic about the pattern's centre. Across the diagonal one corner bolt
    carries the whole tension side, which is why an axis push is not the
    worst: row to row it is M / 180 per bolt, corner to corner M / 127.
    """
    m = moment_nmm(push_n, SEAT_Z)
    pts = [(sx * P.MAST_BOLT, sy * P.MAST_BOLT)
           for sx in (-1, 1) for sy in (-1, 1)]
    best = (0.0, 0)
    for k in HEADINGS:
        c, s = math.cos(math.radians(k)), math.sin(math.radians(k))
        d = [x * c + y * s for x, y in pts]
        t = m * max(d) / sum(v * v for v in d)
        if t > best[0]:
            best = (t, k)
    return best


# The flange as a T-stub: the spigot is its stem. The bolt sits off the
# spigot's corner, so the clear distance to it is diagonal, and that longer
# lever is paired with the NEAREST free edge. Both are the conservative
# choices.
B_LEVER = math.sqrt(2.0) * (P.MAST_BOLT - SPIGOT / 2.0)
A_LEVER = P.MAST_FOOT / 2.0 - P.MAST_BOLT
FLANGE_P = P.MAST_FOOT / 2.0     # the tributary per bolt: half the edge


def main():
    fy = AL["yield_mpa"]
    rows = []                    # (link, design x, shove x)

    print("THE JOINT")
    print("-" * 72)
    print("  column             %.0f x %.0f x %.0f 6061 tube from Z %.0f"
          % (P.COL_SIDE, P.COL_SIDE, P.COL_WALL, P.COL_Z0))
    print("  cable window       %.0f x %.0f in its front face, Z %.0f - %.0f"
          % (P.COL_WIN_W, P.COL_WIN_Z1 - P.COL_WIN_Z0, P.COL_WIN_Z0,
             P.COL_WIN_Z1))
    print("  base plug, 6061    %.0f square x %.0f flange on deck 1, Z %.0f - %.0f;"
          % (P.MAST_FOOT, P.PLUG_T, SEAT_Z, P.COL_Z0))
    print("                     a solid %.1f spigot up to Z %.0f"
          % (SPIGOT, P.COL_Z0 + P.PLUG_H))
    print("  cross bolts        16 x %s, two a face: front and rear at Z %.0f, %.0f;"
          % (P.PLUG_CROSS_M, P.PLUG_Z_X[0], P.PLUG_Z_X[1]))
    print("                     sides at Z %.0f, %.0f; %.1f mm of thread in the spigot"
          % (P.PLUG_Z_Y[0], P.PLUG_Z_Y[1], P.PLUG_CROSS_ENGAGE))
    print("  mast bolts         4 x %s at X, Y +-%.0f, through deck 1 and the"
          % (P.MAST_BOLT_M, P.MAST_BOLT))
    print("                     spine to a nut (%s, ADR-0012)"
          % D.MAST_FOOT_BOLTING)
    print("")
    print("  targets, decisions.py: the weakest link at %.1fx in the design"
          % TARGET["design"])
    print("  case and %.1fx under the restrained shove, from any heading."
          % TARGET["shove"])

    print("")
    print("1. WHAT THE JOINT CARRIES")
    print("-" * 72)
    for name, v in CASES:
        print("  %-7s %6.1f N at the head, Z %.0f: %6.1f N.m at deck 1, %6.1f at"
              " the upper cross bolts"
              % (name, v, P.HEAD_Z, moment_nmm(v, SEAT_Z) / 1000.0,
                 moment_nmm(v, P.COL_FREE_Z0) / 1000.0))
    print("  the design case is deck-load.py's %.1f N.m, a push at its most stable"
          % DESIGN_NM)
    print("  heading doubled for a shove; the shove is restrained-push.py's %.0f N,"
          % SHOVE_N)
    print("  what a 75 kg adult's shoes can hold against a robot that cannot")
    print("  tip. Either can come from any side.")

    print("")
    print("2. THE CROSS BOLTS - bearing in the tube's 2 mm wall")
    print("-" * 72)
    cap = bearing_cap()
    print("  one %s bears %.0f N on %.0f mm of 6061 at yield. Bearing only: the"
          % (P.PLUG_CROSS_M, cap, P.COL_WALL))
    print("  spigot's own contact with the bore, and the clamp's friction, carry")
    print("  load too and are not credited, so every figure here is a floor.")
    print("")
    print("  %-26s %12s %16s %16s" % ("", "levels, Z", "design", "shove"))
    for lbl, levels in (("a fore-aft push, sides", P.PLUG_Z_Y),
                        ("a sideways push, front+rear", P.PLUG_Z_X)):
        f = dict((n, cross_bolt_n(v, levels)) for n, v in CASES)
        print("  %-26s %5.0f, %4.0f %8.0f N %5.1fx %8.0f N %5.2fx"
              % (lbl, levels[0], levels[1], f["design"], cap / f["design"],
                 f["shove"], cap / f["shove"]))
        rows.append(("cross bolts, %s" % lbl.split(",")[0][2:],
                     cap / f["design"], cap / f["shove"]))
    worst_f = max(cross_bolt_n(SHOVE_N, lv) for lv in (P.PLUG_Z_X, P.PLUG_Z_Y))
    shear = BOLT_SHEAR * CROSS["As"]
    print("")
    print("  the bolt itself, in shear at its thread: %.1f kN against %.0f N, %.1fx."
          % (shear / 1000.0, worst_f, shear / worst_f))
    strip = (THREAD_FACTOR * math.pi * CROSS["d"] * P.PLUG_CROSS_ENGAGE
             * AL_SHEAR)
    pre = PRELOAD_FRAC * GRADE[1] * CROSS["As"]
    print("  its thread in the spigot, %.1f mm: strips at %.1f kN, %.2fx a full"
          % (P.PLUG_CROSS_ENGAGE, strip / 1000.0, strip / pre))
    print("  %.2f kN preload, so the cross bolts take a full preload."
          % (pre / 1000.0))

    print("")
    print("3. THE TUBE - where it is cut")
    print("-" * 72)
    print("  the tube's own section falls to the cross-bolt holes and to the")
    print("  cable window, and the worst heading is across the diagonal, where")
    print("  the corners are furthest out.")
    print("")
    print("  %-30s %6s %16s %16s" % ("section", "Z", "design", "shove"))
    sections = (("the tube itself, above the plug", P.COL_FREE_Z0, []),
                ("front and rear holes", P.PLUG_Z_X[1],
                 holes(("+x", "-x"))),
                ("side holes", P.PLUG_Z_Y[1], holes(("+y", "-y"))),
                ("the cable window", P.COL_WIN_Z0,
                 [("+x", 0.0, P.COL_WIN_W)]))
    for lbl, z, cuts in sections:
        out = {}
        for n, v in CASES:
            sig, k = peak_stress(cuts, moment_nmm(v, z))
            out[n] = (sig, k)
        print("  %-30s %6.0f %7.1f MPa %5.1fx %7.1f MPa %5.2fx  at %d deg"
              % (lbl, z, out["design"][0], fy / out["design"][0],
                 out["shove"][0], fy / out["shove"][0], out["shove"][1]))
        rows.append(("tube, %s" % lbl.replace("the tube itself, ", ""),
                     fy / out["design"][0], fy / out["shove"][0]))
    axis = moment_nmm(SHOVE_N, P.COL_FREE_Z0) * (P.COL_SIDE / 2) / tube_section([])[4]
    print("")
    print("  ! along an axis the plain tube is at %.0f MPa under the shove, %.2fx;"
          % (axis, fy / axis))
    print("    across the diagonal it is %.2fx. The column's own section, not the"
          % (fy / peak_stress([], moment_nmm(SHOVE_N, P.COL_FREE_Z0))[0]))
    print("    joint, is what the shove comes closest to.")

    print("")
    print("4. THE SPIGOT, where it meets the flange")
    print("-" * 72)
    z_sq = SPIGOT ** 3 / (6.0 * math.sqrt(2.0))      # across its diagonal
    for n, v in CASES:
        sig = moment_nmm(v, P.COL_Z0) / z_sq
        print("  %-7s %6.1f MPa  %5.2fx" % (n, sig, fy / sig))
    sig_d = moment_nmm(CASES[0][1], P.COL_Z0) / z_sq
    sig_s = moment_nmm(SHOVE_N, P.COL_Z0) / z_sq
    rows.append(("spigot at the flange", fy / sig_d, fy / sig_s))
    print("  solid %.1f square, bent across its diagonal, carrying the whole moment"
          % SPIGOT)
    print("  at Z %.0f." % P.COL_Z0)

    print("")
    print("5. THE MAST BOLTS - through-bolt and nut, ADR-0012")
    print("-" * 72)
    proof = GRADE[1] * BOLT_AS
    preload = PRELOAD_FRAC * proof
    t = dict((n, mast_bolt_n(v)) for n, v in CASES)
    print("  the moment at deck 1 becomes tension in the bolts on one side and")
    print("  bearing on the other. Row to row it is shared by two bolts; across")
    print("  the diagonal ONE corner bolt takes it, which is the worst heading:")
    print("")
    for n in ("design", "shove"):
        print("    %-7s %6.0f N on the worst bolt, at %d deg" % (n, t[n][0], t[n][1]))
    print("")
    print("  an M%.0f grade %s proofs at %.1f kN and takes a %.2f kN preload."
          % (BOLT_D, GRADE[0], proof / 1000.0, preload / 1000.0))

    print("")
    print("  PRYING - the flange as a 6061 T-stub, the spigot its stem")
    print("  the bolt sits off the spigot's corner, so the clear distance to it")
    print("  is diagonal, %.1f mm, paired with the NEAREST free edge, %.0f mm."
          % (B_LEVER, A_LEVER))
    print("")
    print("  %-38s %7s %7s %8s %8s" % ("", "t mm", "t_c mm", "alpha", "factor"))
    variants = (("half the edge per bolt", FLANGE_P),
                ("p = 2b", 2 * B_LEVER),
                ("a strip two washers wide", 2 * WASHER_OD))
    built = None
    for lbl, pp in variants:
        f, t_c, rho, delta, alpha, bound = prying(t["shove"][0], B_LEVER,
                                                  A_LEVER, P.PLUG_T, pp,
                                                  f=fy)
        if built is None:
            built = (f, t_c, bound)
        print("  %-38s %7.1f %7.2f %8.2f %8.3f" % (lbl, P.PLUG_T, t_c, alpha, f))
    factor, t_c, bound = built
    print("")
    print("  on half the edge, t_c is %.2f mm against a %.0f mm flange, so alpha"
          % (t_c, P.PLUG_T))
    print("  clips to zero: the bolt sees the tension and nothing more. The narrow")
    print("  strip is a bound, not the flange; the ceiling is 1 + delta.rho = %.3f."
          % bound)
    fl = {}
    for n in ("design", "shove"):
        tc = prying(t[n][0], B_LEVER, A_LEVER, P.PLUG_T, FLANGE_P, f=fy)[1]
        fl[n] = (P.PLUG_T / tc) ** 2
    print("  the flange's own bending, (t / t_c)^2: design %.1fx, shove %.2fx."
          % (fl["design"], fl["shove"]))
    rows.append(("flange, as a T-stub", fl["design"], fl["shove"]))

    print("")
    sep = dict((n, preload / (factor * t[n][0])) for n in ("design", "shove"))
    print("  SEPARATION, at a full preload and prying %.3f:" % factor)
    print("    design %.1fx, shove %.2fx" % (sep["design"], sep["shove"]))
    rows.append(("mast bolts, separation", sep["design"], sep["shove"]))
    slip = {}
    for n, v in CASES:
        slip[n] = 4 * preload * JOINT_MU / v
    print("  SLIP: 4 bolts x %.2f kN x mu %.2f = %.1f kN of friction, against the"
          % (preload / 1000.0, JOINT_MU, 4 * preload * JOINT_MU / 1000.0))
    print("    push itself as shear: design %.0fx, shove %.1fx"
          % (slip["design"], slip["shove"]))
    rows.append(("mast bolts, slip", slip["design"], slip["shove"]))
    t_full = NUT_K * preload * BOLT_D / 1000.0
    print("  the usual preload takes %.1f N.m of torque." % t_full)

    print("")
    print("6. DOES THE %.0f mm SHEET CARRY A BEARING LOAD? - ADR-0004's question"
          % DECK_T)
    print("-" * 72)
    print("  No: the deck is CLAMPED between the flange and the spine, not hung")
    print("  off the bolts. Under the moment it sees compression through its")
    print("  thickness, which 6061 does not care about. Bearing appears only if")
    print("  the joint SLIPS - and section 5 has it held by friction - but even")
    print("  then:")
    print("")
    for n, v in CASES:
        per = v / 4.0
        brg = per / (BOLT_HOLE * DECK_T)
        print("    %-7s %5.0f N per bolt -> %5.1f MPa on the sheet, %.0fx"
              % (n, per, brg, fy / brg))

    print("")
    print("7. EDGE DISTANCES")
    print("-" * 72)
    print("  %-34s %8s %8s %s" % ("", "to edge", "x hole", ""))
    for lbl, e in (("mast bolt to the flange's edge", P.MAST_FOOT / 2 - P.MAST_BOLT),
                   ("mast bolt to the spine's X edge",
                    P.SPINE_W / 2 - P.MAST_BOLT),
                   ("spine's own deck bolt to that edge",
                    P.SPINE_W / 2 - P.SPINE_BOLT_X),
                   ("cross bolt to the tube's corner",
                    P.COL_SIDE / 2 - P.PLUG_CROSS_OFF),
                   ("cross bolt to the tube's foot",
                    P.PLUG_Z_Y[0] - P.COL_Z0)):
        hole = CROSS["clear"] if lbl.startswith("cross") else BOLT_HOLE
        r = e / hole
        print("  %-34s %6.1f mm %7.2f  %s" % (lbl, e, r, "ok" if r >= 1.5 else "TIGHT"))
    print("")
    tear = 2 * (P.SPINE_W / 2 - P.MAST_BOLT - BOLT_HOLE / 2) * P.SPINE_T
    print("  tear-out toward the spine's edge: %.0f mm2 at %.0f MPa gives %.1f kN"
          % (tear, AL_SHEAR, tear * AL_SHEAR / 1000.0))
    print("  against %.0f N of shove shear per bolt - %.0fx."
          % (SHOVE_N / 4, tear * AL_SHEAR / (SHOVE_N / 4)))

    print("")
    print("8. THE SHROUD - deck 2's support")
    print("-" * 72)
    print("  printed PETG, %.0f square in %.0f mm walls, standing on the flange"
          % (P.SHROUD_W, P.SHROUD_T))
    print("  on four feet screwed into its thread, with deck 2 screwed onto its")
    print("  top at Z %.0f (ADR-0027). Nothing else loads it. deck2-fixing.py"
          % P.DECK2_Z0)
    print("  holds both to a %.0f N hand pressing down anywhere on deck 2."
          % P.SHOVE_N)

    print("")
    print("THE MARGINS AGAINST THE TARGETS")
    print("-" * 72)
    print("  %-38s %10s %10s" % ("link", "design", "shove"))
    for lbl, md, ms in rows:
        print("  %-38s %9.1fx %9.2fx" % (lbl, md, ms))
    wd = min(rows, key=lambda r: r[1])
    ws = min(rows, key=lambda r: r[2])
    print("")
    print("  weakest in the design case: %s, %.1fx - target %.1fx, %s"
          % (wd[0], wd[1], TARGET["design"],
             "met" if wd[1] >= TARGET["design"] else "MISSED"))
    print("  weakest under the shove:    %s, %.2fx - target %.1fx, %s"
          % (ws[0], ws[2], TARGET["shove"],
             "met" if ws[2] >= TARGET["shove"] else "MISSED"))
    print("  below the flange, deck 1 carries the couple out to the casters;")
    print("  on a base held down at its wheels its section at the spine's edge")
    print("  reaches yield at %.0f N of push, nominal (deck-load.py), and"
          % deck_load().deck_yield_push(P.DECK_T))
    print("  build/fea-base-v2.py computes the plates, deck 1 doubled by the")
    print("  spine's ears, against both targets.")

    print("")
    print("WHAT THIS DOES NOT COVER")
    print("-" * 72)
    for line in ("contact. The cross bolts are credited in bearing only: the "
                 "spigot bearing on the bore and the clamp's friction are not, "
                 "and in clearance holes the bolts need not share the load "
                 "evenly, which the elastic group assumes.",
                 "the joint's give. The column's stiffness is taken from a "
                 "fixed base at its upper cross bolts; the bolts' clearance, the "
                 "spigot's fit and the flange all add some.",
                 "the plates below the flange - deck 1, the spine and the "
                 "dropouts. build/fea-base-v2.py computes them; deck-load.py "
                 "carries deck 1's statics.",
                 "the tube's corner radius. Sharp corners are taken, which puts "
                 "the diagonal's extreme fibre furthest out - the conservative "
                 "end.",
                 "fatigue, thread galling, loosening, or whether a thread lock "
                 "or a locking nut is wanted.",
                 "assembly access, beyond the build's own check: it draws the "
                 "four bolts and their nuts under the spine and finds a "
                 "socket's room from below clear of every part. The cross "
                 "bolts are reached through the shroud's windows.",
                 "any test. The thread shear area is an approximation, the "
                 "torque coefficient is assumed, and nothing has been built."):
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
