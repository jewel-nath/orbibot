"""Can deck 1 hold an 8S 32140 pack, and where should it sit?

Standalone geometric study. Imports no CAD, builds nothing, modifies nothing.
Coordinates are millimetres in the layout frame (X forward, Y left, Z up,
origin on the floor under the mast's axis, the drive axle at params.AXLE_X);
masses are kilograms.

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
BASE_XR, SKIRT_T = P.BASE_XR, P.SKIRT_T
DECK_TOP = P.SKIRT_Z0           # DECK_Z + DECK_T, the deck's top face

# What the skirt puts in the way, measured in from the OUTER outline. The wall
# alone above the flange; wall PLUS flange for anything standing on the deck,
# because each skirt panel turns a flange inboard at its foot and that is what
# an item near the edge meets first. See params.py and shell-splitting.md.
WALL_INSET = SKIRT_T
FOOT_INSET = SKIRT_T + P.SKIRT_FLANGE
FOOT_Z1 = DECK_TOP + P.SKIRT_FLANGE_T

# The candidates are compared at the ADOPTED rear-face station, where the
# pack actually goes, so this study and the model cannot drift apart.
CAND_X_REAR = P.PACK_X_REAR
# The wheel-well cuts, either side of the drive axle.
WELL_X0, WELL_X1, WELL_Y = P.AXLE_X - P.WELL_X, P.AXLE_X + P.WELL_X, P.WELL_Y
MAST_FOOT_X = -P.MAST_FOOT / 2  # the base plug flange's rear face; the pack stops short
TOF_Z = P.TOF_Z                 # the ToF sensors' height in the skirt

# ------------------------------------------------------------- the robot now
# The MODELLED robot.
ROBOT_KG, ROBOT_CG = P.ROBOT_KG, P.CG_MM

# the CG's lead on the support's rear edge, both in the model frame
REAR_MARGIN = P.CG_X_MM - P.REAR_SUPPORT_X


def deck_half_width(x, inset=None):
    """Half-width of deck 1 at station x, following the corner fillets and
    the wheel-well cuts.

    `inset` is how far in from the OUTER outline the skirt stands in the way.
    It defaults to the wall; pass FOOT_INSET for anything whose bottom is on
    the deck, which has to clear the foot flange as well.

    The skirt is subtracted only where the deck edge IS the outer outline.
    At a wheel well the deck has been cut back to Y 145 while the skirt stays
    out at Y 250, so there is no wall to clear there - the motor can is the
    next thing outboard, rising through the deck P.WELL_GAP past the cut's
    edge. Inside a well this therefore returns the DECK edge, not a gap to
    the skirt.

    Returns -1 where there is no interior at all, so a station past
    either end cannot read as a fit.
    """
    if inset is None:
        inset = WALL_INSET
    # The corner arcs of the inner outline share their centres with the outer
    # ones and simply lose the wall thickness from the radius. Taking 3 mm off
    # the outer half-width instead is only right on the straight sections; an
    # earlier version did that and read 27 mm too wide at the rear corners.
    half = P.half_width(x, inset)
    if half is None:
        return -1.0                 # past the inner face of the end wall
    if WELL_X0 <= x <= WELL_X1:
        half = min(half, WELL_Y)
    return half


def layout(name, across, layers, x_rear):
    """One candidate arrangement of SERIES cells lying on their sides, axes
    along X, `across` per layer in Y."""
    assert across * layers == SERIES
    width = across * CELL_PITCH
    # what stands on the deck: the tray, its fit and its lips round the cells
    tray = width + 2 * (P.PACK_FIT + P.PACK_LIP_T)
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
                tray=tray, height=height, x_rear=x_rear, x_front=x_front,
                clear=2 * clear, fits=tray <= 2 * clear,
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
    # CAND_X_REAR, params.PACK_X_REAR, wherever that is set.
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
        print("    tray            %.1f mm across its lips" % c["tray"])
        print("    deck clear here %.1f mm  ->  %s"
              % (c["clear"], "FITS, %.1f mm spare" % (c["clear"] - c["tray"])
                 if c["fits"] else "DOES NOT FIT"))
        print("    pack top        Z %.1f  (ToF sensors at Z %.0f -> %s)"
              % (c["top_z"], TOF_Z,
                 "below them" if c["top_z"] < TOF_Z else "above them"))
        print("    pack centroid   Z %.1f" % c["cg_z"])
        print("    robot           %.2f kg, CG Z %.2f mm, rear tip %.2f deg"
              % (mass, cg, tip))
        # The BMS, balancer, contactor and fuses want to sit next to the cells,
        # not across the robot from them: it keeps the high-current loop short.
        beside = (c["clear"] - c["tray"]) / 2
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
    # The stations where deck 1's width changes, and the pack's own: each
    # where the geometry puts it, so they move with it.
    stations = [(BASE_XR + FOOT_INSET, "the rear foot flange's inner edge"),
                (BASE_XR + P.CORNER_RR, "the rear corners' tangent"),
                (WELL_X0, "the wheel wells' rear end"),
                (WELL_X1, "the wheel wells' front end"),
                (b["x_rear"], "the pack's rear face"),
                ((b["x_rear"] + b["x_front"]) / 2.0, "the pack's middle"),
                (b["x_front"], "the pack's front face"),
                (MAST_FOOT_X, "the base plug's rear face")]
    for x, what in sorted(stations):
        # -1 is the sentinel for "no interior here at all", true of anything
        # behind the foot flange's inner edge.
        clear = deck_half_width(x, FOOT_INSET)
        print("    X %+7.1f   deck clear %9s   need %.1f   %s"
              % (x, "off the deck" if clear < 0 else "%6.1f mm" % (2 * clear),
                 b["tray"], what))
    print("    pack front face X %.0f stops %.0f mm short of the column base "
          "plug's flange"
          % (b["x_front"], MAST_FOOT_X - b["x_front"]))
    for name, x, _y in P.CASTER_PAIRS:
        if b["x_rear"] <= x <= b["x_front"]:
            print("    the %s casters pivot at X %.0f but hang BELOW the deck "
                  "(Z %.0f-%.0f); the pack sits above it at Z %.0f+"
                  % (name, x, P.CASTER_D, P.DECK_Z, DECK_TOP))

    # Where along X does the widest option have the most room? Too far back
    # and the rear corner fillet closes in; too far forward and the wheel
    # wells do.
    print("")
    print("  best rear-face station for one layer of eight:")
    best = None
    for i in range(int((MAST_FOOT_X - CELL_L - BASE_XR) * 10)):
        x_rear = BASE_XR + i / 10.0
        spare = min(2 * deck_half_width(x, FOOT_INSET) for x in
                    (x_rear, x_rear + CELL_L / 2, x_rear + CELL_L)) - b["tray"]
        if best is None or spare > best[1]:
            best = (x_rear, spare)
    print("    X %+.1f gives %.1f mm total spare (%.1f per side); "
          "X %.1f gives %.1f"
          % (best[0], best[1], best[1] / 2, CAND_X_REAR,
             min(2 * deck_half_width(x, FOOT_INSET)
                 for x in (CAND_X_REAR, CAND_X_REAR + CELL_L / 2,
                           CAND_X_REAR + CELL_L)) - b["tray"]))


if __name__ == "__main__":
    main()
