"""What every part of this robot weighs, and the one rule that decides it.

Extracted from print-plan.py on 2026-09-17 so that BUILD scripts can use the
same rule the studies do. Until now print-plan.py owned it, build-layout.py
could not import it, and so build-layout.py carried typed mass literals that
every study then had to correct around - five times over. See the CAD migration
note in chassis/design-plan.md.

Four kinds of part, and they are not weighed the same way:

  SHELL   the CAD volume is already a 2.4-3 mm printed wall. At a 0.42 mm line
          width that is six or seven lines, so perimeters fill it and there is
          no infill region at all. Mass is volume x density, full stop.

  SOLID   the CAD is a solid plate, block or rib that will be printed hollow.
          Mass = density x (solid skin + infill x whatever is left). The skin
          is not one thickness: a slicer puts solid LAYERS on horizontal faces
          and PERIMETERS on vertical ones, so the two are computed separately
          from each face's orientation.

  METAL   cut or extruded, so volume x density and nothing else.

  FASTENER every bolt, screw, washer and nut the build draws, class 8.8
          steel, volume x density. A shank is drawn at its full diameter,
          which overstates a thread a little.

Anything not in one of those is EXCLUDED, with a reason. An excluded part
has no rule here and its mass has to come from somewhere else.

Importable: no CAD, no file reads, no printing.
"""

PETG = 1.27              # g/cm3
AL6061 = 2.70
STEEL = 7.85
BRASS = 8.50
# each metal's name, for a report
METAL_NAMES = {AL6061: "6061-T6", STEEL: "steel", BRASS: "brass"}

# The owner's Bambu Lab P2S (ADR-0028), from its published specification.
BED = (256.0, 256.0, 256.0)
NOZZLE, LINE_W, LAYER_H = 0.4, 0.42, 0.20

E_PETG, E_AL = 2000.0, 69000.0   # MPa; PETG is the optimistic end of 1.7-2.1

# Parts whose modelled volume is already a printed wall. Perimeters must be set
# to fill it - an infill percentage inside a 2.5 mm wall would leave voids in
# the only structure the part has.
SHELL = {
    # Flat plates print with solid layers throughout, per base-lid.md.
    "BaseLid_F": "solid PETG lid plate with the central strip attached; "
                 "sleeve holes, key pockets",
    "BaseLid_L": "solid PETG lid plate, LID_T; sleeve holes, key pockets",
    "BaseLid_B": "solid PETG lid plate, LID_T; sleeve holes, key pockets",
    "BaseLid_R": "solid PETG lid plate, LID_T; sleeve holes, key pockets",
    "BaseLid_FL": "solid PETG corner plate, LID_T; sleeve holes, key tabs",
    "BaseLid_BL": "solid PETG corner plate, LID_T; sleeve holes, key tabs",
    "BaseLid_BR": "solid PETG corner plate, LID_T; sleeve holes, key tabs",
    "BaseLid_FR": "solid PETG corner plate, LID_T; sleeve holes, key tabs",
    "BaseSkirt_F":  "4.0 mm wall, SKIRT_T - the front face",
    "BaseSkirt_L":  "4.0 mm wall, SKIRT_T - the left face",
    "BaseSkirt_B":  "4.0 mm wall, SKIRT_T - the rear face",
    "BaseSkirt_R":  "4.0 mm wall, SKIRT_T - the right face",
    "BaseSkirt_FL": "4.0 mm wall, SKIRT_T - the front-left corner",
    "BaseSkirt_BL": "4.0 mm wall, SKIRT_T - the rear-left corner",
    "BaseSkirt_BR": "4.0 mm wall, SKIRT_T - the rear-right corner",
    "BaseSkirt_FR": "4.0 mm wall, SKIRT_T - the front-right corner",
    "HeadShell":    "2.5 mm wall",
    "MastCover_1":  "2.5 mm wall, MAST_COVER_T - the lowest segment; its pads",
    "MastCover_2":  "2.5 mm wall, MAST_COVER_T; its pads",
    "MastCover_3":  "2.5 mm wall, MAST_COVER_T - the top segment; its pads",
    "MastChannel_1": "2.0 mm plate on two 1.5 mm legs and two posts",
    "MastChannel_2": "2.0 mm plate on two 1.5 mm legs and two posts",
    "MastChannel_3": "2.0 mm plate on two 1.5 mm legs and two posts",
    "MastShroud":   "3.0 mm walls and top plate, SHROUD_T, its foot tabs and "
                    "insert blocks - carries only deck 2",
    "Battery_Tray": "3.0 mm floor and lips under and round the cells, which "
                    "it insulates from deck 1",
    "PackPads":     "1.2 mm strips under the pack's bars, sized at assembly",
    "MiniPCFrame":  "3.0 mm ring round the PC's feet, on its tray",
    "MiniPCPads":   "1.7 mm pads on the PC's top, sized at assembly",
}

# walls, top/bottom solid layers, infill fraction, and why.
SOLID = {
    "Deck2":         (4, 5, 0.30, "waist tie plate, in bending between column and skirt"),
    "LidarPedestal": (3, 4, 0.15, "a tube; it holds the LiDAR's adapter up"),
    # 100%, because every stress in yoke-fork.py is taken on the solid
    # 10 x 40 arm the CAD shows, so at any lower infill the margin would be
    # computed on a section that does not exist. It is also why it prints
    # LYING DOWN - the 45 MPa behind that margin is the in-plane figure.
    "TiltFork":      (5, 6, 1.00, "the head hangs off two printed arms"),
    # Deck 2's rule, because the guard only locates (ADR-0015) and the four
    # walls wrap each insert's boss. The side push the build prints is
    # computed on the solid section, which this infill weakens.
    "RearGuard_L":   (4, 5, 0.30, "rear guard round the left drive tyre"),
    "RearGuard_R":   (4, 5, 0.30, "rear guard round the right drive tyre"),
    # Deck 2's rule too: the sleeves carry the clamp, and the block only
    # holds a sensor of a few grams at its aim (ADR-0034).
    "CliffBlock_L":  (4, 5, 0.30, "the left front cliff sensor's block"),
    "CliffBlock_R":  (4, 5, 0.30, "the right front cliff sensor's block"),
}

# Deck 1 is 6 mm 6061-T6 sheet, ADR-0017, drawn at its own thickness. The
# column is the tube alone, its holes and cable window cut: both its plugs are
# parts of their own, machined from solid - see mast-foot-fixing.md and
# yoke-fork.md.
METAL = {"Deck1": AL6061, "Column": AL6061,
         "Dropout_L": AL6061, "Dropout_R": AL6061, "Spine": AL6061,
         "ForkSleeves": AL6061, "SkirtSleeves": AL6061,
         "LidSleeves": AL6061, "LidarAdapter": AL6061,
         "LidarSleeves": AL6061,
         "D435Bracket": AL6061, "D435Tongue": AL6061,
         "D435Sleeves": AL6061,
         # deck 1's hold-downs, ADR-0026: plate, tube and a machined upright
         "DriverBracket": AL6061, "PackBars": AL6061, "PackPosts": AL6061,
         "PowerTray": AL6061, "PowerSpacers": AL6061,
         "MiniPCTray": AL6061, "MiniPCSpacers": AL6061, "ShelfPlate": AL6061,
         "ColumnTopPlug": AL6061, "ColumnBasePlug": AL6061,
         "TieBracket_L": AL6061, "TieBracket_R": AL6061,
         "AxleSpacer_L": AL6061, "AxleSpacer_R": AL6061,
         # pressed steel rivnuts and brass heat-set inserts, ASSUMED, as
         # the typical parts are
         "MastRivnuts": STEEL, "ShroudInserts": BRASS,
         "RearGuardInserts": BRASS,
         "ShroudSleeves": AL6061, "CliffSleeves": AL6061}

# Not printed, or not a single solid part. No rule here covers them.
EXCLUDED = {
    "Bumper": "sprung assembly, not a solid printed part",
    "AxleNut_L": "the washer and nut the motor ships with, in MOTOR_KG",
    "AxleNut_R": "the washer and nut the motor ships with, in MOTOR_KG",
    "MotorCap_L": "the motor's outboard end cover, in MOTOR_KG",
    "MotorCap_R": "the motor's outboard end cover, in MOTOR_KG",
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


def mass_of(name, p, fastener=False):
    """The one mass this project stands behind for `name`, or None if excluded.

    `p` is that part's geometry: cm3, and for SOLID parts cm2 and cm2_h too.
    `fastener` says the build drew it as one.
    """
    if name in SHELL:
        return p["cm3"] * PETG / 1000.0
    if name in SOLID:
        w, l, inf, _ = SOLID[name]
        return printed_mass(p, w, l, inf)[0]
    if name in METAL:
        return p["cm3"] * METAL[name] / 1000.0
    if fastener and name not in EXCLUDED:
        return p["cm3"] * STEEL / 1000.0
    return None


def plate_EI(thickness, E, skin=0.0, infill=1.0):
    """Bending stiffness per mm of width. A printed plate is a sandwich: solid
    skins top and bottom, infill between, so the core contributes only its
    fraction - generously, since unaligned infill does less than that."""
    core = max(0.0, thickness - 2 * skin)
    return E * ((thickness ** 3 - core ** 3) + infill * core ** 3) / 12.0
