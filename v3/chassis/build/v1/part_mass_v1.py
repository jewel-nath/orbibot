# FROZEN. chassis/part_mass.py as it stood when v1 was frozen, after commit
# 119343d. v1's builds read this and nothing live, so a v2 edit to the
# live file cannot move v1. Never edit it: v1's recordings hold its hash.
# See build/v1/README.md.
"""What every part of this robot weighs, and the one rule that decides it.

Extracted from print-plan.py on 2026-09-17 so that BUILD scripts can use the
same rule the studies do. Until now print-plan.py owned it, build-layout.py
could not import it, and so build-layout.py carried typed mass literals that
every study then had to correct around - five times over. See the CAD migration
note in chassis/design-plan.md.

Three kinds of part, and they are not weighed the same way:

  SHELL   the CAD volume is already a 2.4-3 mm printed wall. At a 0.42 mm line
          width that is six or seven lines, so perimeters fill it and there is
          no infill region at all. Mass is volume x density, full stop.

  SOLID   the CAD is a solid plate, block or rib that will be printed hollow.
          Mass = density x (solid skin + infill x whatever is left). The skin
          is not one thickness: a slicer puts solid LAYERS on horizontal faces
          and PERIMETERS on vertical ones, so the two are computed separately
          from each face's orientation.

  METAL   cut or extruded, so volume x density and nothing else.

Anything not in one of those three is EXCLUDED, with a reason. An excluded part
has no rule here and its mass has to come from somewhere else.

Importable: no CAD, no file reads, no printing.
"""

PETG = 1.27              # g/cm3
AL6061 = 2.70

# Anycubic Kobra 3 Max, from print-service-query.md. Reconfirm before ordering.
BED = (420.0, 420.0, 500.0)
NOZZLE, LINE_W, LAYER_H = 0.4, 0.42, 0.20

# Deck 1 stopped being a printed part on 2026-09-17; see ADR-0004. Its CAD
# volume is still the 8 mm envelope, so the sheet's mass scales off that.
DECK1_SHEET_T = 3.0
DECK1_ENVELOPE_T = 8.0

E_PETG, E_AL = 2000.0, 69000.0   # MPa; PETG is the optimistic end of 1.7-2.1

# Parts whose modelled volume is already a printed wall. Perimeters must be set
# to fill it - an infill percentage inside a 2.5 mm wall would leave voids in
# the only structure the part has.
SHELL = {
    # Flat plates print with solid layers throughout, per base-lid.md.
    "BaseLid_L": "solid PETG lid plate, LID_T; no seat or fastening features",
    "BaseLid_B": "solid PETG lid plate, LID_T; no seat or fastening features",
    "BaseLid_R": "solid PETG lid plate, LID_T; no seat or fastening features",
    "BaseLid_F": "solid PETG lid plate with the central strip attached",
    "BaseSkirt_F":  "3.0 mm wall, SKIRT_T - front face and the front-right corner",
    "BaseSkirt_L":  "3.0 mm wall, SKIRT_T - left face and the front-left corner",
    "BaseSkirt_B":  "3.0 mm wall, SKIRT_T - rear face and the rear-left corner",
    "BaseSkirt_R":  "3.0 mm wall, SKIRT_T - right face and the rear-right corner",
    "HeadShell":    "2.5 mm wall",
    "MastCover_1":  "2.5 mm wall, MAST_COVER_T - the lowest segment",
    "MastCover_2":  "2.5 mm wall, MAST_COVER_T",
    "MastCover_3":  "2.5 mm wall, MAST_COVER_T - the top segment",
    "MastChannel_1": "2.0 mm plate on two 1.5 mm legs, on MastCover_1",
    "MastChannel_2": "2.0 mm plate on two 1.5 mm legs, on MastCover_2",
    "MastChannel_3": "2.0 mm plate on two 1.5 mm legs, on MastCover_3",
}

# walls, top/bottom solid layers, infill fraction, and why.
SOLID = {
    "Deck1":         (4, 8, 0.35, "primary structural plate; everything lands on it"),
    "Deck2":         (4, 5, 0.30, "waist tie plate, in bending between column and skirt"),
    # 100%, decided 2026-09-18. Every stress in mast-foot-fixing.py is taken
    # on the solid block the CAD shows, and at 50% the real section was not
    # that block - so the margins were computed on a part that did not exist.
    # Filling it costs 98 g and makes them true rather than optimistic. It
    # stays PETG: the bolts already clamp through 6061 sleeves, so the one
    # thing plastic cannot do here is already done in metal.
    "MastFoot":      (5, 6, 1.00, "takes the whole column's overturning moment"),
    "LidarPedestal": (3, 4, 0.15, "a stand; it only holds the LiDAR up"),
    # 100%, for the reason MastFoot went solid on 2026-09-18: every stress
    # in yoke-fork.py is taken on the solid 10 x 40 arm the CAD shows, so
    # at any lower infill the margin would be computed on a section that
    # does not exist. It is also why it prints LYING DOWN - the 45 MPa
    # behind that margin is the in-plane figure.
    "TiltFork":      (5, 6, 1.00, "the head hangs off two printed arms"),
}

# MastSleeves is four cut lengths of 12 x 6.6 6061 tube, one per mast bolt.
# They exist because the bolts cannot clamp PETG - see mast-foot-fixing.md.
METAL = {"Dropout_L": AL6061, "Dropout_R": AL6061, "Spine": AL6061,
         "MastSleeves": AL6061, "ForkSleeves": AL6061,
         "ColumnTopPlug": AL6061,
         "TieBracket_L": AL6061, "TieBracket_R": AL6061}

# Not printed, or not a single solid part. No rule here covers them.
EXCLUDED = {
    "Column": "6061 tube plus unmodelled brackets",
    "Bumper": "sprung assembly, not a solid printed part",
}


def printed_mass(p, walls, layers, infill, rho=PETG):
    """Skin from the face split, infill in whatever volume is left.

    p carries cm3, cm2 (total area) and cm2_h (the horizontal share, from each
    face's mean |n_z|). Returns (kg, skin cm3, core cm3).
    """
    v = p["cm3"]
    skin_h = p["cm2_h"] * layers * LAYER_H / 10.0        # mm -> cm
    skin_v = (p["cm2"] - p["cm2_h"]) * walls * LINE_W / 10.0
    skin = skin_h + skin_v
    if skin >= v:                                        # perimeters meet; solid
        return v * rho / 1000.0, v, 0.0
    core = v - skin
    return (skin + infill * core) * rho / 1000.0, skin, core


def mass_of(name, p):
    """The one mass this project stands behind for `name`, or None if excluded.

    `p` is that part's geometry: cm3, and for SOLID parts cm2 and cm2_h too.
    """
    if name in SHELL:
        return p["cm3"] * PETG / 1000.0
    if name == "Deck1":                                  # a sheet now, not a print
        return (p["cm3"] * (DECK1_SHEET_T / DECK1_ENVELOPE_T)
                * AL6061 / 1000.0)
    if name in SOLID:
        w, l, inf, _ = SOLID[name]
        return printed_mass(p, w, l, inf)[0]
    if name in METAL:
        return p["cm3"] * METAL[name] / 1000.0
    return None


def plate_EI(thickness, E, skin=0.0, infill=1.0):
    """Bending stiffness per mm of width. A printed plate is a sandwich: solid
    skins top and bottom, infill between, so the core contributes only its
    fraction - generously, since unaligned infill does less than that."""
    core = max(0.0, thickness - 2 * skin)
    return E * ((thickness ** 3 - core ** 3) + infill * core ** 3) / 12.0
