"""ADR-0004 put a conductive plane under the battery. What does that mean?

Run:  python chassis/studies/deck-bonding.py     (plain python - no FreeCAD)

ADR-0004 ends its consequences list with: "an aluminium deck is a conductive
plane under the battery, driver and PC. That is usually an advantage for
grounding, and a hazard if a live terminal can touch it. Not addressed anywhere
yet." power-block.py has carried the same line since it was written. This
addresses it. It chooses no bonding scheme, no fuse and no insulator.

THE FINDING IS WHAT THE VOLTAGE MEANS, NOT WHAT IT IS. At 29.2 V this pack
cannot shock anybody - it is below every threshold for that. What it can do is
deliver a fault current into a plane that runs under every live thing on the
robot, and the plane is a better conductor than any wire on it. So the question
ADR-0004 asked is not an insulation question. It is: where does the current go
on the first fault, and is anything in that path rated to interrupt it.

WHAT THIS IS. Geometry from the model, energy and resistance from first
principles, the cells' internal resistance from a retailer LISTING rather
than a datasheet, and the rest of the loop's ASSUMED. Everything that depends
on them is printed as a band and labelled. No test, no measurement, no
circuit is drawn.
"""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P
import vendor_specs as V


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The pack is power-block.py's and the layout is deck1-packing.py's. Neither is
# retyped: this study exists because nobody had put them in the same sentence.
pb = _study("power-block")
d1 = _study("deck1-packing")

# 6061-T6 is about 40 % IACS, so ~4.3e-8 ohm.m at room temperature. Aluminium's
# specific heat is 896 J/kgK. Neither is a project decision and neither is
# filed here; both are textbook properties of the material ADR-0004 chose.
RHO_ALU = 4.3e-8          # ohm.m
CP_ALU = 896.0            # J/kgK
ALU_MELT_C = 582.0        # 6061 solidus
ROOM_C = 20.0             # where the deck starts, ASSUMED

# THE ONE ASSUMPTION THAT MATTERED, AND IT WAS WRONG THE UNSAFE WAY.
# Until 2026-09-21 this study assumed 4 to 8 milliohm per cell because no
# datasheet was filed. The owner then supplied a 32140 listing quoting
# AC 1 kHz internal resistance of 1.8 to 3.0 milliohm - roughly HALF the
# assumption, so the fault current is roughly DOUBLE what this printed. The
# figure ADR-0004 called "fully determined" went from 395-695 A to 859-1197 A.
#
# A LOW-RESISTANCE CELL IS THE DANGEROUS ONE HERE, which is the opposite of
# the intuition that a better cell is safer. For what the pack may DELIVER the
# conservative read is the weak end; for what a FAULT passes it is the strong.
#
# STILL NOT A DATASHEET. It is a retailer listing quoting the 32140 format
# generally, and AC 1 kHz impedance is not DC internal resistance - it is
# usually the LOWER of the two, so the real DC figure is probably somewhat
# higher and the fault current somewhat lower than printed. That direction is
# safe to be wrong in; the old one was not.
CELL_MOHM = V.CELL_DCIR_MOHM
LOOP_MOHM = 10.0          # busbars, cable and the contact itself, ASSUMED

# Below this a DC system is not a shock hazard to a person. The pack's full
# charge is well under it, which is the whole reason this study is about
# current and not about insulation.
SHOCK_FLOOR_V = 60.0


def on_the_deck():
    """Every modelled item whose underside IS the deck's top face."""
    items = d1.KEEP + d1.MOVED + d1.FIXED
    return [i for i in items if abs(i.z0 - d1.DECK_TOP) < 0.51]


def hung_under():
    """The joint that hangs the rear guards (ADR-0032), printed parts, under
    deck 1 on metal fixings, as the layout build recorded it, or None."""
    import io
    import json
    joints = json.load(io.open(paths.PRINT_GEOMETRY, encoding="utf-8"))
    for j in joints["joints"]:
        if j["name"] == "RearGuardScrew":
            return j
    return None


def deck_kg():
    """Deck 1's mass, as the layout build recorded it for the sheet.

    Read from the model rather than recomputed: part_mass.py owns the mass
    rule, and a second copy of it here would be one more thing to drift.
    """
    import io
    import json
    parts = json.load(io.open(paths.MODEL_VOLUMES, encoding="utf-8"))["parts"]
    return parts["Deck1"]["kg"]


def continuous_amps():
    """What the robot actually draws, the way power-block.py counts it.

    At V_MIN, the LiFePO4 knee, because that is the worst case for current
    and the figure the baseline quotes.
    """
    watts = (pb.MOTOR_N * pb.motor_pin(pb.CONT_NM)[0]
             + sum(w for _, w, _, _ in pb.HOTEL_W))
    return watts / pb.V_MIN


def sheet_resistance(length_mm, width_mm):
    """End-to-end resistance of a strip of the deck sheet."""
    area = (width_mm / 1000.0) * (P.DECK_T / 1000.0)
    return RHO_ALU * (length_mm / 1000.0) / area


def fault_amps():
    """(low, high) current a dead short across the pack could pass."""
    out = []
    for mohm in (CELL_MOHM[1], CELL_MOHM[0]):
        ohms = (pb.PACK_S * mohm + LOOP_MOHM) / 1000.0
        out.append(pb.V_FULL / ohms)
    return out[0], out[1]


def main():
    print("")
    print("=" * 72)
    print("  THE ALUMINIUM DECK IS A CONDUCTOR UNDER EVERYTHING LIVE")
    print("=" * 72)
    print("  deck 1            %.0f mm 6061-T6 sheet, %.2f kg in the model"
          % (P.DECK_T, deck_kg()))
    print("  pack              %dS LiFePO4, %.1f V full, %.1f Ah, %.0f Wh"
          % (pb.PACK_S, pb.V_FULL, pb.PACK_AH, pb.PACK_AH * pb.V_NOM))
    print("")
    print("  WHAT SITS ON IT, underside flush with the deck's top face")
    for i in sorted(on_the_deck(), key=lambda i: i.name):
        print("    %-26s X %6.0f..%-6.0f Y %6.0f..%-6.0f"
              % (i.name[:26], i.x0, i.x1, i.y0, i.y1))
    print("")
    print("  WHAT IS MODELLED BETWEEN ANY OF THEM AND THE DECK: only the")
    print("    pack's printed PETG tray, a %.0f mm floor under its cells, which"
          % d1.bp.TRAY_T)
    print("    insulates them from it. Its bars, over the cells on printed")
    print("    pads, are 6061 screwed into the deck (ADR-0026). The PC and the")
    print("    power block stand on 6061 trays screwed into it too, so under")
    print("    each the tray IS the deck, electrically, and nothing is drawn")
    print("    between the power block's unselected parts and its tray.")
    j = hung_under()
    if j:
        print("  AND UNDER IT, the rear guards (ADR-0032): printed PETG, hung")
        print("    on %d steel %s screws through the deck into brass inserts"
              % (j["count"], j["size"]))
        print("    in the guard. The screws and inserts touch the deck and the")
        print("    guard, and the guard is plastic, so they join the deck to")
        print("    nothing it was not already joined to.")

    print("")
    print("-" * 72)
    print("  IT IS NOT A SHOCK HAZARD, AND THAT IS THE POINT")
    print("-" * 72)
    print("  %.1f V full charge against the %.0f V below which a DC system"
          % (pb.V_FULL, SHOCK_FLOOR_V))
    print("  is not a shock hazard to a person. So insulation for SAFETY is")
    print("  not what ADR-0004's question is about. What it is about:")

    lo, hi = fault_amps()
    print("")
    print("  A DEAD SHORT ACROSS THE PACK PASSES %.0f TO %.0f A" % (lo, hi))
    print("    cell %.1f-%.1f mohm each, from the 32140 listing the owner"
          % CELL_MOHM)
    print("    supplied 2026-09-21 - a LISTING, and AC 1 kHz rather than DC")
    print("    plus %.0f mohm of busbar, cable and contact (ASSUMED)"
          % LOOP_MOHM)
    load = continuous_amps()
    print("    against the %.1f A this robot actually draws continuously at"
          % load)
    print("    the LiFePO4 knee. The fault is %.0f to %.0f times the load."
          % (lo / load, hi / load))
    old_lo = pb.V_FULL / ((pb.PACK_S * 8.0 + LOOP_MOHM) / 1000.0)
    old_hi = pb.V_FULL / ((pb.PACK_S * 4.0 + LOOP_MOHM) / 1000.0)
    print("")
    print("  !! THIS REPLACES %.0f TO %.0f A, AND IS THE UNSAFE DIRECTION."
          % (old_lo, old_hi))
    print("     Until 2026-09-21 this study assumed 4-8 mohm per cell with no")
    print("     datasheet. The listing's %.1f-%.1f halves that, so the fault"
          % CELL_MOHM)
    print("     roughly DOUBLES. Every fuse on this pack must interrupt")
    print("     %.0f A, not the %.0f this repo carried before it, and an"
          % (hi, old_hi))
    print("     interrupt rating is the one fuse property that cannot be")
    print("     recovered from by trying again.")

    r = sheet_resistance(500.0, 400.0)
    print("")
    print("  AND THE DECK CARRIES IT WITHOUT NOTICING. A %.0f mm run across"
          % 500.0)
    print("    %.0f mm of the sheet is %.1f microhm - %.0f times less than the"
          % (400.0, r * 1e6, (LOOP_MOHM / 1000.0) / r))
    print("    rest of the loop. The deck is not a barrier or a weak link in")
    print("    a fault path; it is the best busbar on the robot.")

    kg = deck_kg()
    joules = pb.PACK_AH * pb.V_NOM * 3600.0
    rise = joules / (kg * CP_ALU)
    print("")
    print("  THE ENERGY BEHIND IT. The pack holds %.0f kJ. Put all of that"
          % (joules / 1000.0))
    print("    into the deck's own %.2f kg and it would rise %.0f K from %.0f C"
          % (kg, rise, ROOM_C))
    print("    - %s 6061's %.0f C solidus. !! That is the ENERGY AVAILABLE,"
          % ("past" if ROOM_C + rise > ALU_MELT_C else "short of", ALU_MELT_C))
    print("    not a prediction: a BMS, a fuse or the fault itself would")
    print("    intervene long first, and none of those three is designed. The")
    print("    number is here to size the question, not to answer it.")

    print("")
    print("-" * 72)
    print("  THE TWO TOPOLOGIES, AND WHAT EACH ONE COSTS")
    print("-" * 72)
    print("  BONDED - the deck tied to pack negative.")
    print("    + a positive-to-deck touch is a dead short, so it blows a fuse")
    print("      and announces itself on the FIRST fault")
    print("    + one defined reference for shields, the driver case and the PC")
    print("    - every negative-side fault is now a current path through the")
    print("      structure, including through the caster and mast bolts")
    print("    - the fuse must be at the PACK, not downstream: a short from")
    print("      the pack's own positive terminal to the deck bypasses")
    print("      anything further along")
    print("")
    print("  FLOATING - the deck tied to nothing.")
    print("    + the first fault, either polarity, does nothing at all")
    print("    - and is undetected, so the SECOND fault is the dead short,")
    print("      with both faults live at once and no warning that the first")
    print("      ever happened")
    print("    - detecting it needs insulation monitoring, which is a circuit")
    print("      nobody has drawn and is outside this repo's scope today")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  this decides nothing: no bonding scheme, no fuse rating, no")
    print("  insulator under any part, no standoff height.")
    if D.PACK_FUSE_AT_POST:
        print("  The pack's main fuse is placed by ADR-0006, not here: an %s"
              % D.PACK_FUSE_FAMILY)
        print("  fuse on the battery post, where a bonded deck needs it.")
    print("  The ZLAC8015D's terminals are measured from its vendor STEP, and")
    print("  the model stands it terminal face up, %.0f mm over the deck."
          % P.DRV_H)
    print("  Where its cables run is not decided, so whether a live conductor")
    print("  can reach the deck is unknown. Its case sits ON it either way.")
    print("  Per-branch fusing is branch-protection.py's and")
    print("  fuse-families.py's; the charge port is still in no document.")
    print("  The cells' internal resistance is a retailer LISTING's band, AC")
    print("  1 kHz rather than DC, not a datasheet's figure.")
    # The deck's share of the loop does not involve the cells at all.
    if r < LOOP_MOHM / 1000.0:
        print("  The bonding conclusion does not turn on it: at %.0f A or"
              % lo)
        print("  %.0f A the deck is still the best conductor in the loop."
              % hi)
    print("  The fuse's interrupt rating does turn on it.")
    print("=" * 72)


if __name__ == "__main__":
    main()
