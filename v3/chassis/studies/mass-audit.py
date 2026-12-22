"""Which modelled masses can actually be true?

Standalone. Imports no CAD and builds nothing; it reads model-volumes.json,
which carries each part's volume and centroid from a headless layout build
run (see the _source note in that file).

The test is one a mass cannot argue with. A part cannot weigh more than its own
volume times the density of the material it is made of. No infill assumption,
no process assumption - if the implied density exceeds the material's, the
figure is wrong whatever the part turns out to be.

The cap this reports is therefore a LOWER bound on the error. A printed part is
walls and infill, solid only where the print plan sets 100 % infill, so its
real mass is at most solid's - how far under depends on its walls and infill.
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import part_mass

PETG = part_mass.PETG      # g/cm3, the candidate print material
AL6061 = part_mass.AL6061  # components.md: 6 mm 6061-T6 spine and dropouts
STEEL = part_mass.STEEL    # the fasteners and the rivnuts

# Printed shell and structure. Everything else is bought, and a bought part has
# no single density to test against - those are checked by eye against vendor
# figures instead, and the ones that fail are called out in the report.
# The groups are part_mass.py's own, so a part the rule weighs is a part
# this tests.
PRINTED = set(part_mass.SHELL) | set(part_mass.SOLID)
METAL = part_mass.METAL
with open(paths.PRINT_GEOMETRY) as _f:
    FASTENERS = set(json.load(_f)["families"]["fixings"]) - set(METAL)

# model-volumes.json rounds each mass to 0.1 g and each volume to 0.01 cm3,
# so a part at exactly its material's density can read over it: a fraction
# of a per cent on a large one, and a few per cent on a screw of a gram or
# two.
ROUNDING = 1.01
HALF_GRAM = 0.00005            # kg, half the rounding step

# Bought parts whose implied density is impossible for any real assembly.
# Lead is 11.34 g/cm3 and nothing in a robot head is denser than that. This is
# a DIFFERENT test from the material cap above: it has no single density to
# check against, so it flags implausibility rather than proving impossibility,
# and its replacement figure is an assumption, not a cap.
IMPLAUSIBLE_DENSITY = 8.0

# Parts whose modelled volume and mass describe different things, and why.
# Each is a mass-to-geometry mismatch, not an impossible part, so it is
# listed rather than tested.
EXCLUDED = {
    "Bumper": "sprung assembly, not a solid printed part",
}

# A camera module and two microphones, itemised in place of one lumped figure.
# ASSUMED, like every other line that is not the mini PC.
HEADCAM_KG = 0.04


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(paths.MODEL_VOLUMES) as f:
        return json.load(f)


def limit(name):
    if name in EXCLUDED:
        return None, "not tested"
    if name in PRINTED:
        return PETG, "PETG"
    if name in METAL:
        return METAL[name], part_mass.METAL_NAMES[METAL[name]]
    if name in FASTENERS:
        return STEEL, "steel"
    return None, "bought"


def main():
    data = load()
    parts = data["parts"]
    print("Volumes from %s. Masses are the layout build's own kg arguments."
          % data["_built"])
    print("Tested against PETG %.2f, 6061-T6 %.2f and steel %.2f g/cm3."
          % (PETG, AL6061, STEEL))

    print("")
    print("MASSES THAT EXCEED THEIR OWN MATERIAL")
    print("-" * 72)
    caps = {}
    for name in sorted(parts):
        p = parts[name]
        rho = p["kg"] * 1000.0 / p["cm3"]
        lim, mat = limit(name)
        if lim and p["kg"] - HALF_GRAM > p["cm3"] * lim / 1000.0 * ROUNDING:
            caps[name] = p["cm3"] * lim / 1000.0
            print("  %-15s %6.3f kg in %8.1f cm3 = %6.2f g/cm3, but %s is "
                  "%.2f" % (name, p["kg"], p["cm3"], rho, mat, lim))
            print("  %-15s solid %s would be %.3f kg - over by %.3f"
                  % ("", mat, caps[name], p["kg"] - caps[name]))
    print("  %d parts, %.3f kg of mass that cannot exist"
          % (len(caps), sum(parts[n]["kg"] - caps[n] for n in caps)))

    # A part printed at 100 % infill is weighed as solid PETG, so it stands
    # on the limit above rather than under it, inside the rounding allowance.
    solid = sorted(n for n, rule in part_mass.SOLID.items()
                   if rule[2] >= 1.0 and n in parts)
    if solid:
        print("")
        print("PRINTED SOLID, SO ON THE LIMIT")
        print("-" * 72)
        for name in solid:
            p = parts[name]
            print("  %-15s %6.3f kg in %7.1f cm3 = %5.2f g/cm3 - %s"
                  % (name, p["kg"], p["cm3"], p["kg"] * 1000.0 / p["cm3"],
                     part_mass.SOLID[name][3]))
        each = "each" if len(solid) > 1 else "it"
        print("  100 %% infill: the rule weighs %s as solid PETG, %.2f g/cm3,"
              % (each, PETG))
        print("  so %s stands on the limit, inside the rounding allowance."
              % each)

    print("")
    print("NOT TESTED, AND WHY")
    print("-" * 72)
    for name, why in sorted(EXCLUDED.items()):
        p = parts[name]
        print("  %-15s %6.3f kg in %7.1f cm3 = %5.2f g/cm3 - %s"
              % (name, p["kg"], p["cm3"], p["kg"] * 1000.0 / p["cm3"], why))

    print("")
    print("BOUGHT PARTS AT IMPLAUSIBLE DENSITY")
    print("-" * 72)
    for name in sorted(parts):
        p = parts[name]
        if limit(name)[0] is not None:
            continue
        rho = p["kg"] * 1000.0 / p["cm3"]
        if rho > IMPLAUSIBLE_DENSITY:
            print("  %-15s %6.3f kg in %6.1f cm3 = %6.2f g/cm3 - over the "
                  "%.1f flag" % (name, p["kg"], p["cm3"], rho,
                                 IMPLAUSIBLE_DENSITY))
    caps["HeadCamera"] = HEADCAM_KG

    print("")
    print("TOO LIGHT FOR THE MATERIAL IT IS SUPPOSED TO BE")
    print("-" * 72)
    light = 0
    for name in sorted(METAL):
        p = parts[name]
        rho = p["kg"] * 1000.0 / p["cm3"]
        if rho < METAL[name] * 0.8:
            light += 1
            print("  %-15s %6.3f kg in %6.1f cm3 = %6.2f g/cm3; solid 6061-T6 "
                  "would be %.3f" % (name, p["kg"], p["cm3"], rho,
                                     p["cm3"] * AL6061 / 1000.0))
            print("  %-15s and solid steel would be %.3f kg"
                  % ("", p["cm3"] * STEEL / 1000.0))
    if not light:
        print("  none: every metal part is at its material's density")

    print("")
    print("WHAT CAPPING EVERY IMPOSSIBLE FIGURE DOES")
    print("-" * 72)
    m = sum(p["kg"] for p in parts.values())
    mz = sum(p["kg"] * p["z"] for p in parts.values())
    mx = sum(p["kg"] * p["x"] for p in parts.values())
    print("  as modelled   %.3f kg   CG Z %.1f   CG X %+.1f" % (m, mz/m, mx/m))
    for name, cap in caps.items():
        d = cap - parts[name]["kg"]
        m += d
        mz += d * parts[name]["z"]
        mx += d * parts[name]["x"]
    print("  capped        %.3f kg   CG Z %.1f   CG X %+.1f" % (m, mz/m, mx/m))
    # The model's own CG, as params carries it from the build: the json rounds
    # each mass to 0.1 g, enough to move a summed CG X by 0.01 mm.
    for label, x, z in (("as modelled", P.CG_X_MM, P.CG_MM),
                        ("capped", mx/m, mz/m)):
        # the CG's lead on the support's rear edge, both in the model frame
        d = x - P.REAR_SUPPORT_X
        print("  %-13s rear margin %.2f mm, tip %.2f deg"
              % (label, d, math.degrees(math.atan2(d, z))))
    print("  the support's rear edge is X %.0f (params.REAR_SUPPORT_X)%s"
          % (P.REAR_SUPPORT_X,
             ", the drive axle," if math.isclose(P.REAR_SUPPORT_X, P.AXLE_X)
             else "."))
    if math.isclose(P.REAR_SUPPORT_X, P.AXLE_X):
        print("  so the rear margin is the CG's lead over it, the nose rule's d.")
    print("  this is a WHAT-IF, not a corrected mass. It caps any part too heavy")
    print("  for its material and substitutes one assumed figure for HeadCamera.")

    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location(
        "deck1_packing", os.path.join(here, "deck1-packing.py"))
    d1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d1)
    print("")
    print("AND WITH THE DECK-1 PACKING ON TOP OF THAT")
    print("-" * 72)
    if not (d1.REMOVED or d1.MOVED or d1.MISSING):
        print("  nothing to add: deck1-packing.py moves nothing, so the capped "
              "robot is the packed one")
        return
    for _name, kg, cz, cx, why in d1.REMOVED:
        m -= kg
        mz -= kg * cz
        mx -= kg * cx
    for it in d1.MOVED + d1.MISSING:
        m += it.kg
        mz += it.kg * it.cz
        mx += it.kg * it.cx
    d = mx / m - P.REAR_SUPPORT_X
    print("  capped + packed  %.3f kg   CG Z %.1f   CG X %+.1f"
          % (m, mz/m, mx/m))
    print("  %-16s rear margin %.2f mm, tip %.2f deg"
          % ("", d, math.degrees(math.atan2(d, mz/m))))


if __name__ == "__main__":
    main()
