"""How a skirt panel is held down: its foot bolts, sized to the shove.

ADR-0020 set what a skirt panel holds - the restrained shove on a 100 mm hand,
anywhere on it, without yield, with the lid tying its top edge - and ADR-0021
took the wall to 4 mm. The v3 build draws the foot: params.SKIRT_BOLT_M through
a 6061 sleeve in the flange (ADR-0015), on a large washer, into deck 1's own
thread, where base_shell.foot_bolts() places them. The skirt FEA
(build/fea-skirt-v2.py) finds what the worst of them pulls, and params.py
keeps that as SKIRT_BOLT_PULL_N. This sizes that bolt: what holds it, the
prying the FEA's tie leaves out, and the margin that leaves.

WHAT IS BORROWED. The prying model is mast-foot-fixing.py's, imported rather
than copied, and so are the PETG figures and the bolt grade.

Standalone: imports no CAD. Reads params.py, decisions.py, the build's
out/v3/print-geometry.json for where the bolts stand, and the sibling studies.
"""

import importlib.util
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import params as P

_spec = importlib.util.spec_from_file_location(
    "mast_foot_fixing", paths.study("mast-foot-fixing.py"))
mf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mf)

# skirt-loads.py knows which panel owns a point, by the seams' own rule.
_spec2 = importlib.util.spec_from_file_location(
    "skirt_loads", paths.study("skirt-loads.py"))
sl = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(sl)

PETG_F = mf.PETG_F               # 45 MPa, ASSUMED, the low end of 45-53
AL = P.MATERIALS["6061-T6 aluminium"]
GRADE_PROOF = mf.GRADE[1]        # MPa, class 8.8
THREAD_FACTOR = mf.THREAD_FACTOR  # 0.5 x pi x d x Le, the conservative end
TAP_MIN_D = 1.5                  # engagement aluminium wants, x the diameter
EDGE_MIN = 1.5                   # x diameter, the usual minimum - ASSUMED
NEED = D.SKIRT_PANEL_MIN         # held without yield, ADR-0020


def pull_through(washer_od, t):
    """Force to punch a washer through a PETG flange, in shear round it.

    The cylinder sheared is the washer's edge, t deep, through the layers
    rather than between them, so the in-layer figure applies.
    """
    return math.pi * washer_od * t * 0.577 * PETG_F


def thread_pull(d, le):
    """Force to strip an internal thread of engagement le in 6061."""
    return THREAD_FACTOR * math.pi * d * le * 0.577 * AL["yield_mpa"]


def allowed(capacity, b, t, pitch, hole):
    """The APPLIED tension a bolt of this capacity takes, prying included.

    Prying depends on the load it is prying with, so solve T x factor(T) =
    capacity by bisection rather than reading a factor off one load.
    """
    lo, hi = 0.0, capacity
    for _ in range(40):
        mid = (lo + hi) / 2.0
        if mid * mf.prying(mid, b, b, t, pitch, hole=hole)[0] > capacity:
            hi = mid
        else:
            lo = mid
    return lo


def foot_bolts():
    """(panel, x, y) of each foot bolt, as the build recorded it."""
    with io.open(paths.PRINT_GEOMETRY, encoding="utf-8") as f:
        joints = json.load(f)["joints"]
    skirt = [j for j in joints if j["name"] == "SkirtBolt"][0]
    return [(sl.panel_of(x, y), x, y) for x, y, _z, _a, _b, _c in skirt["at"]]


def main():
    out = []
    p = out.append
    m = P.ISO_METRIC[P.SKIRT_BOLT_M]
    d, hole = m["d"], P.SLEEVE_OD_OVER_D * m["d"] + 2 * P.SLEEVE_FIT
    flange_w, flange_t = P.SKIRT_FLANGE, P.SKIRT_FLANGE_T
    wall_h = P.SKIRT_Z1 - P.SKIRT_Z0
    # the bolt stands on the flange's centreline
    b = flange_w / 2.0
    bolts = foot_bolts()
    pull = P.SKIRT_BOLT_PULL_N

    p("THE JOINT AS DRAWN")
    p("-" * 74)
    p("  a %.0f mm PETG wall %.0f mm tall turns a %.0f mm flange, %.0f mm thick,"
      % (P.SKIRT_T, wall_h, flange_w, flange_t))
    p("  inboard at its foot, on deck 1 - %.0f mm 6061-T6 sheet. %d %s socket"
      % (P.DECK_T, len(bolts), P.SKIRT_BOLT_M))
    p("  heads hold it, each on a %.0f x %.0f mm washer through a 6061 sleeve"
      % (P.SKIRT_WASHER_OD, P.SKIRT_WASHER_T))
    p("  %.0f mm across in the flange, into a thread tapped through the deck:"
      % (P.SLEEVE_OD_OVER_D * d))
    p("  %s." % ", ".join("%s %d" % (t, sum(1 for o, _x, _y in bolts if o == t))
                          for t in P.SKIRT_PANELS))
    p("  the sleeve carries the bolt's preload into the deck, which the PETG")
    p("  would creep under (ADR-0015); the washer, wider than the sleeve, is")
    p("  what the flange lifts against.")
    p("")

    p("THE LOAD")
    p("-" * 74)
    p("  ADR-0020's: the restrained shove, %.0f N (params.SHOVE_N), on a hand"
      % P.SHOVE_N)
    p("  %.0f mm square anywhere on the skirt, held without yield."
      % D.SKIRT_PUSH_WIDTH_MM)
    p("  the skirt FEA's worst pull on any one bolt, over every hand and the")
    p("  wall on the keyed lid, in both of its foot models: %.0f N"
      % pull)
    p("  (params.SKIRT_BOLT_PULL_N). Its tie holds each bolt rigidly over its")
    p("  washer; the flange's tip bearing on the deck, which is what prying")
    p("  is, it takes only in one foot model. So prying goes on top of it")
    p("  here.")
    p("  ! that pull is the v2 skirt FEA's, on v2's eight panels cut at their")
    p("    tangent points. v3's split, with its L-shaped rear corners and its")
    p("    feet over the rear wells, has not been through an FEA: v3.9's")
    p("    fea-skirt-v3.py reprices it and its pull replaces this one.")
    p("")

    p("WHAT HOLDS ONE BOLT")
    p("-" * 74)
    proof = GRADE_PROOF * m["As"]
    petg = pull_through(P.SKIRT_WASHER_OD, flange_t)
    thread = thread_pull(d, P.DECK_T)
    limit = min(proof, petg, thread)
    which = ("PETG" if limit == petg else "thread" if limit == thread
             else "bolt")
    p("  %-44s %8.0f N" % ("the bolt, class 8.8 proof", proof))
    p("  %-44s %8.0f N" % ("the washer through %.0f mm of PETG" % flange_t,
                           petg))
    p("  %-44s %8.0f N" % ("its thread in %.0f mm of 6061" % P.DECK_T, thread))
    p("  -> the %s sets it, at %.0f N." % (which, limit))
    p("")

    p("PRYING")
    p("-" * 74)
    p("  the flange is a T-stub: the wall lifts it, the bolt holds it, and its")
    p("  inner tip bears down on the deck. mast-foot-fixing.py's model, with")
    p("  b = a = %.1f mm, a %.0f mm PETG flange and %.0f mm of it to each bolt,"
      % (b, flange_t, P.SKIRT_BOLT_PITCH))
    p("  the most the pattern leaves between two on a run.")
    factor = mf.prying(pull, b, b, flange_t, P.SKIRT_BOLT_PITCH, hole=hole)[0]
    held = allowed(limit, b, flange_t, P.SKIRT_BOLT_PITCH, hole)
    p("  at the FEA's %.0f N it is %.2fx: %.0f N on the bolt." % (
        pull, factor, pull * factor))
    p("  the bolt takes %.0f N applied, prying included - %.1fx the worst"
      % (held, held / pull))
    p("  pull, where ADR-0020 asks %.1fx: %s." % (
        NEED, "HELD" if held / pull >= NEED else "SHORT"))
    p("")

    p("EDGES AND THREAD")
    p("-" * 74)
    p("  bolt to the flange's inner edge  %.1f mm, %.2f x d - wants %.1f x d"
      % (b, b / d, EDGE_MIN))
    p("  thread in the deck               %.1f mm, %.2f x d - wants %.1f x d"
      % (P.DECK_T, P.DECK_T / d, TAP_MIN_D))
    p("  washer to the wall and to the flange's edge  %.1f mm each"
      % ((flange_w - P.SKIRT_WASHER_OD) / 2.0))
    p("  each hole stands %.0f mm clear of every edge and hole in deck 1, and"
      % P.SKIRT_BOLT_EDGE)
    p("  %.0f mm from a caster's stem, whose boss is under the deck."
      % P.SKIRT_BOLT_BOSS)
    p("")

    p("THE RUNS WITH NO BOLT")
    p("-" * 74)
    p("  the foot has no deck under it at the wheel wells, and no hole goes")
    p("  into the bumper's slide room under the front of the deck or within")
    p("  %.0f mm of a caster's stem. Those runs hang from the lid, which ties"
      % P.SKIRT_BOLT_BOSS)
    p("  every panel's top edge (ADR-0020); the skirt FEA holds the wall")
    p("  there. Each panel's footing and bolts are in skirt-loads.py.")
    # The panels whose foot runs over a well (ADR-0032).
    line = P.SKIRT_T + P.SKIRT_FLANGE / 2.0
    over = [t for t in P.SKIRT_PANELS if any(
        not sl.on_deck(x, y) for x, y, _n, _ds, _r in sl.walk(line)
        if sl.panel_of(x, y) == t)]
    if over and D.REAR_GUARD_ALL_ROUND:
        held = sorted(set(sum(1 for o, _x, _y in bolts if o == t)
                          for t in over))
        p("  %s, whose feet run over the wells, stand on %s foot bolts"
          % (" and ".join(over), " to ".join("%d" % n for n in held)))
        p("  each on deck 1. Over each well the rear guard fills under the")
        p("  foot, %.1f mm below the flange, so in normal use the foot still"
          % P.REAR_GUARD_LEDGE_GAP)
        p("  stands on the keyed lid, not on the guard (ADR-0032). v3.9's")
        p("  skirt FEA checks the run, and if it fails the guard grows a rail")
        p("  under the foot.")
    p("")

    p("WHAT THIS DOES NOT SETTLE")
    p("-" * 74)
    p("  - the key's path to each head. Every one stands under the lid's")
    p("    seat, and no lid bolt stands over one, so the straight path")
    p("    above each is clear once the lid is off; step 3.10 checks the")
    p("    tool's path.")
    p("  - the preload and its torque, and the sleeve's length against the")
    p("    flange's printed thickness.")
    p("  - PETG at %.0f MPa is ASSUMED, and nothing here is tested - see"
      % PETG_F)
    p("    mast-foot-fixing.md, which owns these figures and the prying model.")

    print("\n".join(out))


if __name__ == "__main__":
    main()
