# FROZEN with v2. chassis/studies/battery-packing.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=8991ad26c731
# See build/v2/README.md.
"""Can deck 1 hold an 8S 32140 pack, and where should it sit?

Standalone geometric study. Imports no CAD, builds nothing, modifies nothing.
Coordinates are millimetres in the layout frame (X forward, Y left, Z up,
origin on the floor under the drive axle); masses are kilograms.

Eight cells, 8S1P. This works out the envelope eight need, where on deck 1
it fits, and what it costs in CG. The model carries option A, two
layers of four, and params.py carries its envelope and mass.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

# ----------------------------------------------------------------- the cell
# MEASURED on v2's own cells on 2026-09-06: they are 33 mm across, not the 32
# the "32140" name implies.
# See assets/orbibot-v2/circuit/battery-pack-spec.md. Four across measured
# 132.5 mm including the interconnect tab, so the pitch below folds that in.
CELL_D = 33.0
CELL_L = 140.0
CELL_PITCH = 132.5 / 4          # 33.125, from the measured four-across figure
CELL_KG = 1.200 / 4             # 0.300, from the measured four-cell mass
CELL_AH = 15.5
CELL_V = 3.2
SERIES = 8

# Everything that is not a cell, ASSUMED. The BMS and the balancer are NOT
# here: they are in deck1-packing.py's power block, and an earlier version
# budgeted them in both places - 0.20 kg counted twice. One block owns a
# component, and the power block owns these.
BUSBAR_KG = 0.12
TRAY_KG = 0.20
WIRING_KG = 0.10
TRAY_T = 3.0                    # tray floor under the cells

# ------------------------------------------------------------- deck 1 shape
# From params.py, not typed: deck1-packing.py imports deck_half_width() from
# here, so both studies measure the model's own deck.
BASE_XR, BASE_XF, BASE_Y = P.BASE_XR, P.BASE_XF, P.BASE_Y
SKIRT_R, SKIRT_T = P.SKIRT_R, P.SKIRT_T
DECK_TOP = P.SKIRT_Z0           # DECK_Z + DECK_T, the deck's top face

# What the skirt puts in the way, measured in from the OUTER outline. The wall
# alone above the flange; wall PLUS flange for anything standing on the deck,
# because each skirt panel turns a flange inboard at its foot and that is what
# an item near the edge meets first. See params.py and shell-splitting.md.
WALL_INSET = SKIRT_T
FOOT_INSET = SKIRT_T + P.SKIRT_FLANGE
FOOT_Z1 = DECK_TOP + P.SKIRT_FLANGE_T

# The candidates are compared at the ADOPTED rear-face station, where the
# pack actually goes, so this study and the model cannot drift apart. The
# earliest station the deck allows lands on the rear fillet's tangent, where
# the usable width pinches to its narrowest.
CAND_X_REAR = P.PACK_X_REAR
WELL_X0, WELL_X1, WELL_Y = -P.WELL_X, P.WELL_X, P.WELL_Y   # wheel-well cuts
MAST_FOOT_X = -P.MAST_FOOT / 2  # the base plug flange's rear face; the pack stops short
TOF_Z = P.TOF_Z                 # the ToF sensors' height in the skirt

# ------------------------------------------------------------- the robot now
# The MODELLED robot.
ROBOT_KG, ROBOT_CG = P.ROBOT_KG, P.CG_MM

# the rear contact behind the CG: the pivot less the trail, plus the CG's lead
REAR_MARGIN = abs(P.CASTER_R) - P.CASTER_TRAIL + P.CG_X_MM


def deck_half_width(x, inset=None):
    """Half-width of deck 1 at station x, following the R150 corner fillet and
    the wheel-well cuts.

    `inset` is how far in from the OUTER outline the skirt stands in the way.
    It defaults to the wall; pass FOOT_INSET for anything whose bottom is on
    the deck, which has to clear the foot flange as well.

    The skirt is subtracted only where the deck edge IS the outer outline.
    At a wheel well the deck has been cut back to Y 145 while the skirt stays
    out at Y 250, so there is no wall to clear there - the tyre is the next
    thing outboard, and it does not start until Y 168. Inside a well this
    therefore returns the DECK edge, not a gap to the skirt.

Returns -1 where there is no interior at all, so a station past
    either end - or inside a corner arc - cannot read as a fit.
    """
    if inset is None:
        inset = WALL_INSET
    if not BASE_XR + inset <= x <= BASE_XF - inset:
        return -1.0                 # past the inner face of the end wall
    # The corner arcs of the inner outline share their centres with the outer
    # ones and simply lose the wall thickness from the radius. Taking 3 mm off
    # the outer half-width instead is only right on the straight sections; an
    # earlier version did that and read 27 mm too wide at the rear corners.
    inner_r = SKIRT_R - inset
    if x < BASE_XR + SKIRT_R:
        dx = (BASE_XR + SKIRT_R) - x
    elif x > BASE_XF - SKIRT_R:
        dx = x - (BASE_XF - SKIRT_R)
    else:
        dx = 0.0
    if dx > inner_r:
        return -1.0                 # inside the corner arc, no interior here
    half = (BASE_Y - SKIRT_R) + math.sqrt(inner_r ** 2 - dx ** 2)
    if WELL_X0 <= x <= WELL_X1:
        half = min(half, WELL_Y)
    return half


def layout(name, across, layers, x_rear):
    """One candidate arrangement of SERIES cells lying on their sides, axes
    along X, `across` per layer in Y."""
    assert across * layers == SERIES
    width = across * CELL_PITCH
    height = TRAY_T + layers * CELL_D
    x_front = x_rear + CELL_L
    # The pack is a rectangle, so the binding station is whichever end of it
    # the deck is narrowest at.
    # The pack's tray is on the deck, in the flange's own Z band, so the
    # flange is what it has to clear - not the wall 15 mm further out.
    clear = min(deck_half_width(x, FOOT_INSET) for x in
                (x_rear, x_front, (x_rear + x_front) / 2))
    # The tray's own mass rests on the deck; the cells sit a layer and a half
    # above it. The model has the two as separate bodies, so the
    # model and this study agree by construction.
    cg_z = pack_centroid_z(layers)
    return dict(name=name, across=across, layers=layers, width=width,
                height=height, x_rear=x_rear, x_front=x_front,
                clear=2 * clear, fits=width <= 2 * clear,
                top_z=DECK_TOP + height, cg_z=cg_z)


def pack_centroid_z(layers):
    """Mass-weighted centroid of a pack of this many layers, sitting on the
    deck. The tray's own mass rests on the deck; the cells sit above it, and
    charging the tray's weight to the cells reads about 2.4 mm high."""
    cells_z = DECK_TOP + TRAY_T + layers * CELL_D / 2
    rest_kg = SERIES * CELL_KG + BUSBAR_KG + WIRING_KG
    return ((TRAY_KG * (DECK_TOP + TRAY_T / 2) + rest_kg * cells_z)
            / (TRAY_KG + rest_kg))


# The model carries option A, so back it out and every candidate below
# is added to the same pack-less robot. Option A then reproduces the model
# exactly, which checks that this study and the CAD describe the same thing.
BARE_KG = ROBOT_KG - P.PACK_KG
BARE_MOMENT = ROBOT_KG * ROBOT_CG - P.PACK_KG * pack_centroid_z(2)


def cg_after(pack_kg, pack_cg_z):
    """Robot CG with this pack in place of the one the model carries."""
    mass = BARE_KG + pack_kg
    return mass, (BARE_MOMENT + pack_kg * pack_cg_z) / mass


def main():
    pack_kg = SERIES * CELL_KG + BUSBAR_KG + TRAY_KG + WIRING_KG
    print("CELL (measured on v2, 2026-09-06): %.1f dia x %.0f mm, %.3f kg, "
          "%.1f Ah" % (CELL_D, CELL_L, CELL_KG, CELL_AH))
    print("PACK %dS1P: %.1f V nominal, %.1f Ah, %.0f Wh, %.3f kg (computed; "
          "cells measured, the rest assumed)"
          % (SERIES, SERIES * CELL_V, CELL_AH, SERIES * CELL_V * CELL_AH,
             pack_kg))

    print("")
    print("CANDIDATES (pack rear face at X %.0f, the adopted station)"
          % CAND_X_REAR)
    print("-" * 68)
    cands = [layout("A  two layers of four", 4, 2, CAND_X_REAR),
             layout("B  one layer of eight", 8, 1, CAND_X_REAR)]

    # Option A is what the model carries, so params.py carries its
    # envelope and mass. X_REAR is not checked here: this study reports at
    # CAND_X_REAR and the adopted station is -218, moved clear of the rear ToF.
    for _line in P.stale(("PACK_L", CELL_L, 0.05),
                         ("PACK_W", cands[0]["width"], 0.05),
                         ("PACK_H", cands[0]["height"], 0.05),
                         ("PACK_KG", pack_kg, 0.005)):
        print(_line)
    for c in cands:
        mass, cg = cg_after(pack_kg, c["cg_z"])
        tip = math.degrees(math.atan2(REAR_MARGIN, cg))
        print("  %s" % c["name"])
        print("    envelope        %.0f x %.1f x %.1f mm  (X %.0f to %.0f)"
              % (CELL_L, c["width"], c["height"], c["x_rear"], c["x_front"]))
        print("    deck clear here %.1f mm  ->  %s"
              % (c["clear"], "FITS, %.1f mm spare" % (c["clear"] - c["width"])
                 if c["fits"] else "DOES NOT FIT"))
        print("    pack top        Z %.1f  (ToF sensors at Z %.0f -> %s)"
              % (c["top_z"], TOF_Z,
                 "below them" if c["top_z"] < TOF_Z else "above them"))
        print("    pack centroid   Z %.1f" % c["cg_z"])
        print("    robot           %.2f kg, CG Z %.2f mm, rear tip %.2f deg"
              % (mass, cg, tip))
        # The BMS, balancer, contactor and fuses want to sit next to the cells,
        # not across the robot from them: it keeps the high-current loop short.
        beside = (c["clear"] - c["width"]) / 2
        print("    beside the pack %.1f mm per side over its %.0f mm length "
              "-> %s" % (beside, CELL_L,
                         "room for the BMS and power block"
                         if beside >= 60 else "too narrow for the BMS"))

    base_tip = math.degrees(math.atan2(REAR_MARGIN, ROBOT_CG))
    print("")
    print("  for reference, today's model: %.1f kg, CG %.1f, rear tip %.2f deg"
          % (ROBOT_KG, ROBOT_CG, base_tip))
    print("  the pack gets heavier but sits low, so CG falls either way")

    print("")
    print("WHERE ONE LAYER OF EIGHT WOULD FIT")
    print("-" * 68)
    b = cands[1]
    for x in sorted((-235.0, CAND_X_REAR, -220.0, -200.0, -150.0,
                     -100.0, -90.0)):
        mark = ""
        if x < b["x_rear"]:
            mark = "  (behind the pack)"
        elif x > b["x_front"]:
            mark = "  (ahead of the pack)"
        # -1 is the sentinel for "no interior here at all", which is true of
        # anything behind the foot flange's inner edge at X -222.
        clear = deck_half_width(x, FOOT_INSET)
        print("    X %+7.1f   deck clear %9s   need %.1f%s"
              % (x, "off the deck" if clear < 0 else "%6.1f mm" % (2 * clear),
                 b["width"], mark))
    print("    pack front face X %.0f stops %.0f mm short of the column base "
          "plug's flange"
          % (b["x_front"], MAST_FOOT_X - b["x_front"]))
    print("    rear casters pivot at X %.0f but hang BELOW the deck "
          "(Z %.0f-%.0f); the pack sits above it at Z %.0f+"
          % (P.CASTER_R, P.CASTER_D, P.DECK_Z, DECK_TOP))

    # Where along X does the widest option have the most room? Too far back
    # and the rear corner fillet closes in; too far forward and the wheel
    # wells do.
    print("")
    print("  best rear-face station for one layer of eight:")
    best = None
    for i in range(int((MAST_FOOT_X - CELL_L - BASE_XR) * 10)):
        x_rear = BASE_XR + i / 10.0
        spare = min(2 * deck_half_width(x, FOOT_INSET) for x in
                    (x_rear, x_rear + CELL_L / 2, x_rear + CELL_L)) - b["width"]
        if best is None or spare > best[1]:
            best = (x_rear, spare)
    print("    X %+.1f gives %.1f mm total spare (%.1f per side); "
          "X %.1f gives %.1f"
          % (best[0], best[1], best[1] / 2, CAND_X_REAR,
             min(2 * deck_half_width(x, FOOT_INSET)
                 for x in (CAND_X_REAR, -160.0, -90.0)) - b["width"]))


if __name__ == "__main__":
    main()
