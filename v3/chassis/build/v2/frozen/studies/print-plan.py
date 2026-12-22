# FROZEN with v2. chassis/studies/print-plan.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=0cc3a4876074
# See build/v2/README.md.
"""What each printed part weighs once walls and infill are decided.

The [mass audit](mass-audit.md) could only prove a figure impossible: a part
cannot exceed its own volume times its material's density. It said nothing
about what a part actually weighs, because a printed part is walls and infill
and nobody had chosen either. This chooses them, and turns every printed mass
into a computed number instead of a typed one.

Two kinds of part, and they are not decided the same way:

  SHELL   the CAD volume is already a 2.4-3 mm wall. At a 0.42 mm line width
          that is six or seven lines, so perimeters fill it and there is no
          infill region at all. The wall thickness IS the decision, and it was
          made in the layout build. Mass is volume x density, full stop.

  SOLID   the CAD is a solid plate, block or rib that will be printed hollow.
          Mass = density x (solid skin + infill x whatever is left).

The skin is not one thickness. A slicer puts solid LAYERS on horizontal faces
and PERIMETERS on vertical ones, so the two are computed separately from the
face-orientation split in print-geometry.json.

Standalone: imports no CAD, builds nothing.
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

# The mass rule itself lives in part_mass.py so that BUILD scripts can use the
# same one - build-layout.py could not import it from here, which is why it
# carried typed mass literals. Re-exported, so anything importing this module
# keeps working.
from part_mass import (                                  # noqa: F401
    PETG, AL6061, BED, NOZZLE, LINE_W, LAYER_H, SHELL, SOLID, METAL, EXCLUDED,
    E_PETG, E_AL, METAL_NAMES, printed_mass, plate_EI, mass_of)

# The printed deck ADR-0004 rejected, priced here for the record: an 8 mm
# PETG plate at the walls, tops and infill a structural plate gets.
PRINTED_DECK_T = 8.0
PRINTED_DECK = (4, 8, 0.35, "primary structural plate; everything lands on it")

# the rear contact behind the axle: the pivot less the trail
REAR_MARGIN = abs(P.CASTER_R) - P.CASTER_TRAIL


def was(p):
    """What build-layout.py used to type in for this part.

    0.0 for a part that did not exist then, so that a part ADDED by the
    CAD migration counts as a full addition here rather than a zero
    change. Every part that predates 2026-09-17 carries a literal."""
    return p.get("typed_kg", 0.0)


def typed_robot(parts):
    """The same geometry, weighed the way build-layout.py used to type it.

    This is the "before" the section below compares against, and it is
    COMPUTED rather than typed. It used to be the literal 26.8 / 277.0 / 4.0
    with a comment claiming params.py as its source - which was false twice
    over: params.py had moved on twice by 2026-09-17, and a fixed literal
    cannot follow the geometry.

    It has to follow it, because the deltas do. Total moment is
    sum(new_kg * z), which splits into sum(typed_kg * z) plus
    sum((new_kg - typed_kg) * z) at the SAME z. So the anchor's centroid is
    taken on today's shapes, and the comparison is like with like: one set of
    geometry, weighed two ways. The old literal compared today's geometry
    against a robot whose shapes no longer exist, and was 27 g and 0.5 mm out
    because of it.

    Three cases per part: a literal, if it has one; nothing, if the migration
    ADDED the part, since it did not exist to be typed; otherwise its own
    mass, because no rule ever touched it and it is the same in both.
    """
    ruled = set(SHELL) | set(SOLID) | set(METAL)
    m = mz = mx = 0.0
    for name, p in parts.items():
        if "typed_kg" in p:
            kg = p["typed_kg"]
        elif name in ruled:
            continue
        else:
            kg = p["kg"]
        m += kg
        mz += kg * p["z"]
        mx += kg * p["x"]
    return m, mz / m, mx / m


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(paths.PRINT_GEOMETRY) as f:
        return json.load(f)


def fits(bbox, yaw_steps=901):
    """Does any orientation of this bounding box stand on the bed?

    Axis permutations alone are not the whole set: a part can also be YAWED
    about the vertical, which trades one footprint axis against the other and
    lets a long thin part sit on the bed diagonally. Ignoring that made the
    deck-1 record claim no orientation fits when a 45 degree one does. Yaw is
    swept here rather than assumed away, and the caller is told which.

    It returns the ROOMIEST pose, not the first that passes. Sweeping upward
    from zero, the first yaw to pass is the one that barely passes, so every
    yawed part reported nothing to spare and a real fit looked like a lucky
    one. TowerRibs read 0 mm of margin that way and has 16 mm at 45 degrees.
    """
    best = None
    for up in range(3):
        d = list(bbox)
        h = d.pop(up)
        if h > BED[2]:
            continue
        a, b = d
        for k in range(yaw_steps):
            th = math.radians(k * 90.0 / (yaw_steps - 1))
            c, s = abs(math.cos(th)), abs(math.sin(th))
            x, y = a * c + b * s, a * s + b * c
            if x <= BED[0] and y <= BED[1]:
                spare = min(BED[0] - x, BED[1] - y)
                if best is None or spare > best[0]:
                    best = (spare, th, up)
    if best is None:
        return False, None, None
    return True, best[1], best[2]


def footprint(bbox, yaw, up):
    """The bed rectangle a box occupies in the pose fits() settled on.

    It takes the standing axis from fits() rather than assuming it is the
    middle dimension. For Deck1 and TowerRibs it happens to be, which is
    exactly how an assumption like that survives.
    """
    d = list(bbox)
    d.pop(up)
    a, b = d
    c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
    return a * c + b * s, a * s + b * c


def piece_boxes(p):
    """The boxes a printer is actually asked to make.

    One entry per disconnected solid. Until 2026-09-18 this asked the bed
    about the box around the WHOLE object, which for TowerRibs is the box
    around eight separate sticks - 262 x 262 x 560, a shape that is not a
    part and that nobody would ever print. Its real pieces are 12 mm
    square in section.
    """
    return p.get("pieces") or [p["bbox"]]


def printed_deck(d1):
    """The sheet's geometry grown to a PRINTED_DECK_T plate.

    Exact for a plate with vertical edges: the top and bottom faces stay as
    they are, and the volume and the edge faces scale with the thickness.
    """
    k = PRINTED_DECK_T / P.DECK_T
    return {"cm3": d1["cm3"] * k, "cm2_h": d1["cm2_h"],
            "cm2": d1["cm2_h"] + (d1["cm2"] - d1["cm2_h"]) * k,
            "bbox": d1["bbox"][:2] + [PRINTED_DECK_T]}


def deck1_masses(d1):
    """(the printed deck's mass, the sheet's), kg."""
    w, l, inf, _ = PRINTED_DECK
    return printed_mass(printed_deck(d1), w, l, inf)[0], mass_of("Deck1", d1)


def deck1_decision(d1):
    """Deck 1 is 540 mm across and the bed is 420. Printed means joints."""
    w, l, inf, _ = PRINTED_DECK
    pd = printed_deck(d1)
    printed, al = deck1_masses(d1)
    ei_p = plate_EI(PRINTED_DECK_T, E_PETG, skin=l * LAYER_H, infill=inf)
    ei_a = plate_EI(P.DECK_T, E_AL)
    ok, yaw, _ = fits(pd["bbox"])
    print("  Deck1 is the hard one - it is the primary structure, 540 mm")
    print("  across a %.0f mm bed." % BED[0])
    if ok:
        b = sorted(pd["bbox"], reverse=True)
        print("  ! an earlier version of this record said no orientation fits.")
        print("    That was wrong: standing the %.0f mm dimension up and yawing"
              % b[1])
        print("    the %.0f x %.0f section %.0f deg gives a %.0f x %.0f footprint,"
              % (b[0], b[2], math.degrees(yaw),
                 b[0]*math.cos(yaw) + b[2]*math.sin(yaw),
                 b[0]*math.sin(yaw) + b[2]*math.cos(yaw)))
        print("    inside %.0f x %.0f with %.0f mm of the %.0f mm height left."
              % (BED[0], BED[1], BED[2] - b[1], BED[2]))
        print("    So the bed is NOT what rules printing out. What does: a")
        print("    %.0f mm plate stood on its %.0f mm edge for a %.0f mm print"
              % (b[1], b[2], b[1]))
        print("    puts every layer line across the bending it has to carry,")
        print("    needs support over its whole area, and has no height margin.")
        print("    Printing it flat still means TILING, and the joints land in")
        print("    the load path the mast and the dropouts share.")
    else:
        print("  No orientation fits, so printing it means tiling, and the")
        print("  joints land in the load path the mast and dropouts share.")
    print("    printed, %.0f mm at %d walls / %d tops / %.0f%%: %.3f kg, EI %.0f N.mm"
          % (PRINTED_DECK_T, w, l, 100 * inf, printed, ei_p))
    print("    %.0f mm 6061-T6 sheet, one piece:          %.3f kg, EI %.0f N.mm"
          % (P.DECK_T, al, ei_a))
    print("    the sheet is %.2fx stiffer for %+.3f kg, and that mass sits at"
          % (ei_a / ei_p, al - printed))
    print("    Z %.0f, so it LOWERS the CG. PETG also creeps under a load this"
          % d1["z"])
    print("    deck carries permanently; 6061 does not.")
    print("  DECIDED: %.0f mm 6061-T6. See docs/adr/0004-aluminium-deck.md."
          % P.DECK_T)
    return al


def main():
    data = load()
    parts = data["parts"]
    print("Geometry from %s. Bed %.0f x %.0f x %.0f, %.1f mm nozzle, %.2f mm "
          "line, %.2f mm layer." % (data["_built"], BED[0], BED[1], BED[2],
                                    NOZZLE, LINE_W, LAYER_H))

    print("")
    print("DOES IT FIT THE BED?")
    print("-" * 74)
    misfits, split = [], []
    for name in sorted(set(SHELL) | set(SOLID)):
        p = parts[name]
        boxes = piece_boxes(p)
        n = p.get("solids", 1)
        worst = max(boxes, key=lambda b: max(b))
        shown = " x ".join("%.0f" % v for v in worst)
        ok, yaw, up = fits(worst)
        # Two different questions. fits() now answers "how roomy is the best
        # pose", which is 45 degrees for almost anything; what is worth
        # flagging is a part that does not fit SQUARE on the bed at all.
        square = fits(worst, yaw_steps=2)[0]
        note = "" if n == 1 else "  (largest of %d pieces)" % n
        if not ok:
            misfits.append(name)
            print("  %-15s %-20s NO - the longest axis is %.0f mm%s"
                  % (name, shown, max(worst), note))
        elif not square:
            print("  %-15s %-20s only yawed %.0f deg on the bed%s"
                  % (name, shown, math.degrees(yaw), note))
            # How much bed is left matters as much as whether it fits. A
            # machine loses a few mm to clips, skirt and purge line, so a
            # couple of mm of margin is not a fit anyone should plan on.
            fx, fy = footprint(worst, yaw, up)
            print("  %-15s %-20s   %.0f x %.0f used, %.0f and %.0f mm spare"
                  % ("", "", fx, fy, BED[0] - fx, BED[1] - fy))
        if n > 1:
            split.append((name, n, p["bbox"], worst))
    print("  %d of %d printed parts do not fit and must be split or made "
          "another way." % (len(misfits), len(SHELL) + len(SOLID)))
    for name, n, whole, worst in split:
        print("  ! %s is not one part. It is %d disconnected solids, and"
              % (name, n))
        print("    the %s box is around all %d of them - a shape nobody"
              % (" x ".join("%.0f" % v for v in whole), n))
        print("    prints. The largest piece is %s."
              % " x ".join("%.0f" % v for v in worst))
    deck1_decision(parts["Deck1"])

    print("")
    print("SHELLS - the wall thickness was the decision, so mass follows")
    print("-" * 74)
    print("  %-15s %8s %8s %8s %8s  %s"
          % ("part", "cm3", "literal", "by rule", "change", "wall"))
    new = {}
    for name, why in sorted(SHELL.items()):
        p = parts[name]
        kg = p["cm3"] * PETG / 1000.0
        new[name] = kg
        print("  %-15s %8.1f %8.3f %8.3f %+8.3f  %s"
              % (name, p["cm3"], was(p), kg,
                 kg - was(p), why))

    print("")
    print("SOLIDS - walls and infill chosen by what the part has to do")
    print("-" * 74)
    print("  %-15s %5s %5s %6s %8s %8s %8s"
          % ("part", "walls", "tops", "infill", "was kg", "now kg", "change"))
    for name, (w, l, inf, why) in sorted(SOLID.items()):
        p = parts[name]
        kg, skin, core = printed_mass(p, w, l, inf)
        new[name] = kg
        print("  %-15s %5d %5d %5.0f%% %8.3f %8.3f %+8.3f"
              % (name, w, l, 100 * inf, was(p), kg, kg - was(p)))
        print("  %-15s skin %.0f cm3 + %.0f%% of %.0f cm3 core   %s"
              % ("", skin, 100 * inf, core, why))

    print("")
    print("METAL - not printed, so it is simply volume x density")
    print("-" * 74)
    for name, rho in sorted(METAL.items()):
        p = parts[name]
        kg = p["cm3"] * rho / 1000.0
        new[name] = kg
        print("  %-15s %8.1f cm3 %8.3f -> %8.3f %+8.3f  %s"
              % (name, p["cm3"], was(p), kg, kg - was(p),
                 METAL_NAMES[rho]))

    print("")
    print("WHAT IT DOES TO THE ROBOT")
    print("-" * 74)
    d_m = sum(new[n] - was(parts[n]) for n in new)
    d_mz = sum((new[n] - was(parts[n])) * parts[n]["z"] for n in new)
    d_mx = sum((new[n] - was(parts[n])) * parts[n]["x"] for n in new)
    print("  %-22s %+8.3f kg" % ("mass change", d_m))
    base_m, base_z, base_x = typed_robot(parts)   # computed, see typed_robot
    m = base_m + d_m
    m_z, m_x = base_m * base_z + d_mz, base_m * base_x + d_mx
    z, x = m_z / m, m_x / m
    print("  %-22s %8.2f kg   CG Z %.1f   CG X %+.1f"
          % ("as modelled", base_m, base_z, base_x))
    print("  %-22s %8.2f kg   CG Z %.1f   CG X %+.1f"
          % ("with this print plan", m, z, x))
    print("  %-22s %8.2f kg   CG Z %+.1f   CG X %+.1f"
          % ("change", d_m, z - base_z, x - base_x))
    for lbl, zz, xx in (("as modelled", base_z, base_x), ("with the plan", z, x)):
        d = REAR_MARGIN + xx
        print("  %-22s rear margin %.2f mm, tip %.2f deg"
              % (lbl, d, math.degrees(math.atan2(d, zz))))
    print("")
    def weighed(rows):
        kg = sum(k for k, _z in rows)
        return kg, (sum(k * zz for k, zz in rows) / kg if kg else 0.0)
    gain = weighed([(new[n] - was(parts[n]), parts[n]["z"]) for n in new
                    if new[n] > was(parts[n])])
    loss = weighed([(was(parts[n]) - new[n], parts[n]["z"]) for n in new
                    if new[n] < was(parts[n])])
    print("  what gains mass, %.2f kg, sits at Z %.0f on average and what loses"
          % gain)
    print("  it, %.2f kg, at Z %.0f, so making the masses honest %s the CG."
          % (loss + ("RAISES" if z > base_z else "LOWERS",)))
    print("  New parts are included.")

    print("")
    print("PARTS THAT GET HEAVIER, WHICH THE MASS AUDIT COULD NOT SEE")
    print("-" * 74)
    print("  it only tested for masses too heavy for their material. These are")
    print("  too light for the part they describe:")
    heavier = [n for n in sorted(new) if new[n] > parts[n]["kg"] + 0.005]
    for name in heavier:
        p = parts[name]
        print("    %-15s %.3f -> %.3f kg  (%.2f g/cm3 typed, %.2f needed)"
              % (name, was(p), new[name], was(p) * 1000 / p["cm3"],
                 new[name] * 1000 / p["cm3"]))
    if not heavier:
        print("    none: the model already weighs every part by the rule.")

    print("")
    print("AND WITH THE DECK-1 PACKING ON TOP")
    print("-" * 74)
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location(
        "deck1_packing", os.path.join(here, "deck1-packing.py"))
    d1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d1)
    # Its own removal list, not a copy of one. This typed (2.40, 156.0, -160.0)
    # for the placeholder battery box until 2026-09-18, and kept typing it
    # after build-layout.py started modelling the real pack - which would have
    # taken 2.40 kg out of a robot that no longer had a box to take it from.
    for _name, kg, cz, cx, _why in d1.REMOVED:
        m -= kg
        m_z = m_z - kg * cz
        m_x = m_x - kg * cx
    for it in d1.MOVED + d1.MISSING:
        m += it.kg
        m_z += it.kg * it.cz
        m_x += it.kg * it.cx
    z, x = m_z / m, m_x / m
    print("  %-22s %8.2f kg   CG Z %.1f   CG X %+.1f" % ("packed", m, z, x))
    d = REAR_MARGIN + x
    print("  %-22s rear margin %.2f mm, tip %.2f deg"
          % ("", d, math.degrees(math.atan2(d, z))))
    # params.PACKED_* are these three. Every study that asks what the real
    # robot does reads them from there rather than recomputing this.
    for line in P.stale(("PACKED_KG", m, 0.005), ("PACKED_CG_MM", z, 0.005),
                        ("PACKED_CG_X", x, 0.005)):
        print(line)
    print("  since the mast migration on 2026-09-23 the model carries the")
    print("  packing, so this is the model itself until deck1-packing.py")
    print("  proposes a move again. deck1-packing.py once quoted 27.45 kg at")
    print("  CG Z 264.0 here because it started from a typed 26.8.")

    print("")
    print("SENSITIVITY: what if the infill guesses are wrong?")
    print("-" * 74)
    # Deck 1 is metal, so it is not part of what an infill choice can move.
    still_printed = list(SOLID)

    def printed_total(scale):
        t = sum(printed_mass(parts[n], SOLID[n][0], SOLID[n][1],
                             min(1.0, SOLID[n][2] * scale))[0]
                for n in still_printed)
        return t + sum(parts[n]["cm3"] * PETG / 1000.0 for n in SHELL)

    base = printed_total(1.0)
    print("  %-12s %11s %9s" % ("infill", "printed kg", "vs plan"))
    for scale in (0.5, 0.75, 1.0, 1.5, 2.0):
        tot = printed_total(scale)
        print("  %-12s %11.3f %+9.3f" % ("x %.2f" % scale, tot, tot - base))
    half = printed_total(0.5)
    print("  halving every infill takes off %.2f kg, %.0f%% of the printed mass."
          % (base - half, 100 * (base - half) / base))
    print("  So the infill numbers are ASSUMPTIONS that matter, not rounding.")
    print("  They are chosen by role, not measured, and no load case has been")
    print("  run on any of them - printing.md already says structural")
    print("  acceptance comes from a test, not an infill percentage.")


if __name__ == "__main__":
    main()
