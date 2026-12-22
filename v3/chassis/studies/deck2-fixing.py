"""Deck 2 and the mast shroud under a hand pressing down (ADR-0027, the
chassis plan's step 3.9).

Run:  python chassis/studies/deck2-fixing.py    (plain python - no FreeCAD)

Deck 2 is the 200 mm waist plate round the column: the lid's centre panel,
standing proud of the lid on the mast shroud's top. It is to hold the
restrained shove's 515 N as a 100 mm hand pressing down anywhere on it,
without yield. It is screwed down into heat-set inserts in the shroud's four
top corners, and the shroud's four foot tabs are screwed through 6061 sleeves
into the base plug's flange.

A hand beyond the shroud's edge does two things. It bends the plate over the
shroud's edge, and it rocks the plate about that edge, so the screws on the
far side take the plate's lift. The shroud carries the hand down to the plug,
and its far feet take the same rocking.

WHAT IS BORROWED. PETG's strengths are mast-foot-fixing.py's; the thread,
the insert and the pull-through rules are shell-fixing.py's; the plate's
section is part_mass.py's print rule for deck 2.

The plate is taken as rigid when it rocks, and in bending as a strip as
wide as the hand, which neglects the plate either side that shares the
load. Both are conservative. Standalone: imports no CAD and reads only
params.py, decisions.py and the sibling studies.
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
sh = _study("shell-fixing")
fs = _study("fastener-scheme")

HAND_N = P.SHOVE_N
HAND = D.SKIRT_PUSH_WIDTH_MM
HALF = P.DECK2_XY / 2.0 - D.PETG_FIT_MM     # deck 2's half-width
EDGE = P.SHROUD_W / 2.0                     # the shroud's outer face
SCREWS = [(sx * P.DECK2_SCREW_AT, sy * P.DECK2_SCREW_AT)
          for sx in (1, -1) for sy in (1, -1)]
FEET = list(P.SHROUD_FEET)
STEP = 5.0

WALLS, LAYERS, INFILL, _WHY = part_mass.SOLID["Deck2"]
SKIN = LAYERS * part_mass.LAYER_H
M3 = P.ISO_METRIC[P.DECK2_SCREW_M]
INSERT = P.INSERT[P.DECK2_SCREW_M]
GRIP = P.DECK2_T - P.DECK2_CB               # under each counterbore
ENGAGE = P.DECK2_SCREW_L - M3["washer_t"] - GRIP


def placements():
    """Every hand on deck 2 in one quadrant, by symmetry, as (the load that
    lands on deck 2, its centroid x, y, and its patch x0, x1, y0, y1). What
    hangs past deck 2's edge is on the lid, not on it."""
    p = HAND_N / HAND ** 2
    out = []
    n = int((HALF + HAND / 2) / STEP)
    for i in range(n + 1):
        for j in range(i + 1):
            cx, cy = i * STEP, j * STEP
            x0, x1 = max(cx - HAND / 2, -HALF), min(cx + HAND / 2, HALF)
            y0, y1 = max(cy - HAND / 2, -HALF), min(cy + HAND / 2, HALF)
            if x1 <= x0 or y1 <= y0:
                continue
            f = p * (x1 - x0) * (y1 - y0)
            out.append((f, (x0 + x1) / 2, (y0 + y1) / 2, x0, x1, y0, y1))
    return out


def section_i():
    """Deck 2's second moment of area per mm of width, as it prints: solid
    skins top and bottom and the infill between, part_mass.plate_EI's
    sandwich."""
    return part_mass.plate_EI(P.DECK2_T, 1.0, SKIN, INFILL)


def plate_mpa(x0, x1, y0, y1):
    """The plate's stress at the shroud's edge from the pressure beyond it,
    on a strip as wide as what of the hand lands there."""
    p = HAND_N / HAND ** 2
    if x1 <= EDGE:
        return 0.0
    lo = max(x0, EDGE)
    moment = p * (y1 - y0) * ((x1 - EDGE) ** 2 - (lo - EDGE) ** 2) / 2.0
    return moment / (y1 - y0) * (P.DECK2_T / 2.0) / section_i()


def pivots(edge):
    """The lines a plate or a box rocks about: its four sides and the four
    lines across its corners, each as (unit normal, distance out)."""
    out = [((sx, 0.0), edge) for sx in (1, -1)]
    out += [((0.0, sy), edge) for sy in (1, -1)]
    r = 1.0 / math.sqrt(2.0)
    out += [((sx * r, sy * r), edge * math.sqrt(2.0))
            for sx in (1, -1) for sy in (1, -1)]
    return out


def rocking(f, cx, cy, points, edge):
    """The most any one point takes when the load rocks the body about each
    line it could pivot on: each point behind the line takes a share in
    proportion to its distance from it."""
    worst = 0.0
    for (nx, ny), d in pivots(edge):
        lever = cx * nx + cy * ny - d
        if lever <= 0:
            continue
        behind = [d - (x * nx + y * ny) for x, y in points]
        behind = [l for l in behind if l > 0]
        assert behind, "nothing holds the far side down"
        worst = max(worst, f * lever * max(behind) / sum(l * l for l in behind))
    return worst


def walls():
    """The shroud's section where every face has its window, as (area,
    second moment about either axis): four corners of wall, each a leg on
    the face square to the bending, its corner included, and one along it."""
    half, t = P.SHROUD_W / 2.0, P.SHROUD_T
    w = P.SHROUD_WIN_W / 2.0
    across = t * (half - w)
    along = t * (half - t - w)
    area = 4 * (across + along)
    second = 4 * ((half - w) * (half ** 3 - (half - t) ** 3) / 3.0
                  + t * ((half - t) ** 3 - w ** 3) / 3.0)
    return area, second


def floor_t():
    """What of deck 2's floor under a counterbore is solid: its skin under
    the plate and the counterbore's own, the infill between."""
    solid = min(GRIP, 2 * SKIN)
    return solid + INFILL * (GRIP - solid)


def main():
    rows = placements()
    print("")
    print("=" * 72)
    print("  DECK 2 AND THE MAST SHROUD UNDER A HAND PRESSING DOWN")
    print("=" * 72)
    print("  %.0f N on a %.0f mm hand, anywhere on deck 2: %d placements a"
          % (HAND_N, HAND, len(rows)))
    print("  quadrant, %.0f mm apart, what hangs past its edge on the lid."
          % STEP)
    print("  deck 2 %.1f square x %.0f mm, printed %d layers of skin and %.0f %%"
          % (2 * HALF, P.DECK2_T, LAYERS, 100 * INFILL))
    print("  infill, on the shroud's %.0f mm square top; %d x %s x %.0f button"
          % (P.SHROUD_W, len(SCREWS), P.DECK2_SCREW_M, P.DECK2_SCREW_L))
    print("  heads at +-%.0f into inserts, each filling %.1f mm of one;"
          % (P.DECK2_SCREW_AT, ENGAGE))
    print("  %d x %s feet at X +-%.0f, Y +-%.0f into the plug's flange."
          % (len(FEET), P.SHROUD_BOLT_M, FEET[0][0], FEET[0][1]))

    results = []

    print("")
    print("-" * 72)
    print("  1. DECK 2 BENT OVER THE SHROUD'S EDGE")
    print("-" * 72)
    worst = max(rows, key=lambda r: plate_mpa(*r[3:]))
    mpa = plate_mpa(*worst[3:])
    print("  worst with the hand's centre at X %.0f, Y %.0f: %.1f MPa at the"
          % (worst[1], worst[2], mpa))
    print("  shroud's edge, on the strip under the hand, against %.0f MPa"
          % mf.PETG_F)
    print("  along the layers it prints flat in: %.1fx." % (mf.PETG_F / mpa))
    results.append(("deck 2 in bending", mf.PETG_F / mpa))

    print("")
    print("-" * 72)
    print("  2. DECK 2 ROCKED ON THE SHROUD'S EDGE, HELD BY ITS SCREWS")
    print("-" * 72)
    lift = max(rocking(f, cx, cy, SCREWS, EDGE)
               for f, cx, cy, *_rest in rows)
    pull = sh.strip_n(M3["d"], INSERT["le"], "PETG")
    through = sh.pull_through(M3["washer_od"], floor_t(), "PETG")
    print("  the most any screw takes: %.0f N. Against it:" % lift)
    print("    the insert, %.1f mm in the shroud      %4.0f N  %5.1fx"
          % (INSERT["le"], pull, pull / lift))
    print("    the washer through deck 2's %.1f mm    %4.0f N  %5.1fx"
          % (floor_t(), through, through / lift))
    print("    (%.1f mm under the counterbore, %.1f solid and the rest %.0f %%)"
          % (GRIP, min(GRIP, 2 * SKIN), 100 * INFILL))
    results.append(("an insert pulled out", pull / lift))
    results.append(("a head through deck 2", through / lift))

    print("")
    print("-" * 72)
    print("  3. THE SHROUD'S WALLS, WHERE EVERY FACE HAS ITS WINDOW")
    print("-" * 72)
    area, second = walls()
    # a hand off both axes bends the section about both, at its corner
    wall_mpa = max(f / area + f * (abs(cx) + abs(cy)) * (P.SHROUD_W / 2)
                   / second for f, cx, cy, *_rest in rows)
    print("  four corners, %.0f mm2, I %.0f mm4: at worst %.2f MPa, the hand"
          % (area, second, wall_mpa))
    print("  down and its levers about both axes, against %.0f MPa across"
          % mf.PETG_INTERLAYER)
    print("  the layers it prints standing in: %.1fx."
          % (mf.PETG_INTERLAYER / wall_mpa))
    results.append(("the shroud's walls", mf.PETG_INTERLAYER / wall_mpa))

    print("")
    print("-" * 72)
    print("  4. THE SHROUD ROCKED ON ITS FOOT, HELD BY ITS FEET")
    print("-" * 72)
    foot = max(rocking(f, cx, cy, FEET, EDGE) for f, cx, cy, *_rest in rows)
    tab = sh.pull_through(P.SKIRT_WASHER_OD, P.SHROUD_FOOT_T, "PETG")
    thread = fs.strip_n(6.0, "6061", P.SHROUD_BOLT_M)
    print("  the most any foot takes: %.0f N. Against it:" % foot)
    print("    the washer through its %.0f mm tab      %4.0f N  %5.1fx"
          % (P.SHROUD_FOOT_T, tab, tab / foot))
    print("    its thread in the plug's 6061         %4.0f N  %5.0fx"
          % (thread, thread / foot))
    results.append(("a foot's tab", tab / foot))
    results.append(("a foot's thread", thread / foot))

    print("")
    print("-" * 72)
    print("  AGAINST ADR-0027's %.1fx" % D.DECK2_MIN)
    print("-" * 72)
    for label, ratio in results:
        print("  %-28s %6.1fx  %s" % (label, ratio,
                                      "ok" if ratio >= D.DECK2_MIN
                                      else "!! SHORT"))
    least = min(results, key=lambda r: r[1])
    print("  the least is %s, at %.1fx." % least)

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  no FEA: the plate rocks as a rigid body and bends as a strip the")
    print("  hand's width, both conservative. A pull up on deck 2 is not a")
    print("  case, and the lid plates round it take nothing. PETG at %.0f MPa"
          % mf.PETG_F)
    print("  and %.0f across its layers, the insert and its length, are"
          % mf.PETG_INTERLAYER)
    print("  ASSUMED. The shroud's top plate is a ceiling 11 mm deep round the")
    print("  column; standing, it prints on support, and the insert blocks")
    print("  under it fall at 45 degrees so they need none.")
    print("=" * 72)


if __name__ == "__main__":
    main()
