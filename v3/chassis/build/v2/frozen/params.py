# FROZEN with v2. chassis/params.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=fb412ae546d9
# See build/v2/README.md.
"""Geometry shared between the chassis layout and the individual parts.

v2's part modules in build/v2/ import this, and so does every study; v1's
two builds read a frozen copy in build/v1/. One home is why the dropout slot
cannot be 12mm in one file and 18 in the other.

That is not hypothetical. The layout carried an 18mm slot against a 12mm
axle flat until 2026-09-10 - a slot the axle would simply have spun in,
reacting no torque at all. The numbers below are the single place they live.

Frame: X forward, Y left, Z up. Origin on the floor, on the drive axle.
"""

import math

# ------------------------------------------------------ ISO metric fasteners
# The sizes every joint draws from, so a hole and the bolt through it cannot
# disagree. Standard values: clearance holes ISO 273 MEDIUM, tap drills for a
# 6H thread, hex nuts ISO 4032, plain washers ISO 7089, socket heads ISO 4762
# and the hex key that turns them, and the tensile stress area As, mm2. Medium is the one choice here - fine
# and coarse exist - and it suits a laser-cut hole held to the cut tolerance
# in decisions.py. Pitches are coarse: the axle's M16 x 1.5 is fine, and it
# is AXLE_THREAD_D, not drawn from this table.
ISO_METRIC = {
    size: dict(zip(("d", "pitch", "clear", "tap", "nut_s", "nut_m",
                    "washer_od", "washer_t", "head_d", "As", "key"), row))
    for size, row in (
        ("M2.5", (2.5, 0.45, 2.9, 2.05, 5.0, 2.0, 6.0, 0.5, 4.5, 3.39, 2.0)),
        ("M3",  (3.0, 0.50, 3.4, 2.5, 5.5, 2.4, 7.0, 0.5, 5.5, 5.03, 2.5)),
        ("M4",  (4.0, 0.70, 4.5, 3.3, 7.0, 3.2, 9.0, 0.8, 7.0, 8.78, 3.0)),
        ("M5",  (5.0, 0.80, 5.5, 4.2, 8.0, 4.7, 10.0, 1.0, 8.5, 14.2, 4.0)),
        ("M6",  (6.0, 1.00, 6.6, 5.0, 10.0, 5.2, 12.0, 1.6, 10.0, 20.1, 5.0)),
        ("M8",  (8.0, 1.25, 9.0, 6.8, 13.0, 6.8, 16.0, 1.6, 13.0, 36.6, 6.0)),
        ("M10", (10.0, 1.50, 11.0, 8.5, 16.0, 8.4, 20.0, 2.0, 16.0, 58.0,
                 8.0)),
        ("M12", (12.0, 1.75, 13.5, 10.2, 18.0, 10.8, 24.0, 2.5, 18.0, 84.3,
                 10.0)),
        ("M16", (16.0, 2.00, 17.5, 14.0, 24.0, 14.8, 30.0, 3.0, 24.0, 157.0,
                 14.0)),
    )}

# Brass heat-set inserts, one typical part per size, NONE SELECTED: the
# outside diameter, the length, which is the thread's engagement, and the
# hole it is pressed into. A boss round one is INSERT_BOSS_OVER_OD times its
# outside diameter, the usual rule for a printed boss, with INSERT_FLOOR of
# material left under a blind one. All ASSUMED.
INSERT = {
    size: dict(zip(("od", "le", "pocket"), row))
    for size, row in (
        ("M3", (4.6, 5.7, 4.0)),
        ("M4", (6.0, 8.1, 5.6)),
        ("M5", (7.1, 9.5, 6.4)),
        ("M6", (8.2, 12.7, 8.0)),
    )}
INSERT_BOSS_OVER_OD = 2.0
INSERT_FLOOR = 2.0

# Blind rivet nuts for thin metal, one typical flat-head part per size, NONE
# SELECTED: the hole, the flange's diameter and thickness, and the thread's
# engagement. All ASSUMED.
RIVNUT = {
    size: dict(zip(("hole", "flange_od", "flange_t", "le"), row))
    for size, row in (
        ("M3", (5.0, 8.0, 0.8, 9.0)),
        ("M4", (6.0, 9.0, 1.0, 9.0)),
        ("M5", (7.0, 10.0, 1.0, 9.0)),
        ("M6", (9.0, 12.0, 1.5, 9.0)),
    )}

# ADR-0007's 6061 sleeve through a PETG part: bored to the bolt's clearance,
# twice the bolt's diameter outside, as the fork's are, and located in its
# printed pocket with SLEEVE_FIT per side.
SLEEVE_OD_OVER_D = 2.0
SLEEVE_FIT = 0.1

# ---------------------------------------------------------------- the wheel
AXLE_Z      = 86.5      # fixed by the wheel: TYRE_D / 2
TYRE_D      = 173.0     # ZLLG65ASM250-4096 V2.0, from its drawing
TYRE_W      = 44.0
CAN_D       = 116.0     # motor can
TRACK       = 380.0     # tyre centrelines
MOTOR_KG    = 3.75      # each, from the drawing

# ------------------------------------------------------------- the axle end
# From the vendor drawing, 2026-09-10, and its STEP. A single shaft, which
# the dropout's slot takes on its flats.
AXLE_THREAD_D = 16.0    # M16 x 1.5
AXLE_FLAT     = 12.0    # ACROSS FLATS - this is what reacts the torque
AXLE_LEN      = 43.0    # the shaft past the collar's face, to its end
CAN_POKE      = 19.0    # the can and its collar, past the tyre's inboard face
# What the STEP draws on the shaft: the 25 mm collar it stands out of, at the
# can's face; a plain 17 mm spigot 3 mm past it, where the flats start; and
# the nut it ships with, on a washer keyed to the flats.
AXLE_COLLAR_D  = 25.0
AXLE_SPIGOT_D  = 17.0
AXLE_SPIGOT_L  = 3.0
AXLE_NUT_S     = 24.0   # across flats
AXLE_NUT_M     = 13.0
AXLE_WASHER_OD = 25.0
AXLE_WASHER_T  = 4.0
# The dropout stands inboard of the collar, so a 6061 spacer fills the gap,
# counterbored over the spigot, and the nut clamps the dropout against it.
# ASSUMED: whether the collar is meant to take that clamp is the vendor's to
# say, and a delivered motor settles it.
AXLE_SPACER_BORE = 16.5
AXLE_SPACER_CB   = 17.5     # the counterbore, AXLE_SPIGOT_L + 0.5 deep

# ------------------------------------------------------- the dropout plate
BRK_OFF     = 55.0      # plate face, inboard of the tyre centreline
BRK_T       = 6.0       # plate thickness - metal, decided 2026-09-10
BRK_W       = 80.0      # plate width, along X
BRK_Z0      = 56.5      # plate bottom = AXLE_Z - 30
SLOT_ADJUST = 20.0      # vertical travel of the axle in its slot: +/-10mm
SLOT_FIT    = 0.15      # clearance per side, so the flats still bear

# ------------------------------------------------------------- the spine
DECK_Z      = 130.0     # deck 1 underside - the casters hang from it
# 120 along X, not 60. The tie between the dropout tops only ever needed 60;
# what wants 120 is the MAST FOOT, which is 120 square and sits directly on
# top. At 60 the foot overhung the spine by 30 mm fore-aft and its couple
# landed in the 3 mm deck sheet instead of in 6 mm structure. See
# chassis/studies/deck-load.md and docs/adr/0004-aluminium-deck.md.
SPINE_W     = 120.0     # along X
SPINE_T     = BRK_T
SPINE_Z0    = DECK_Z - BRK_T    # the spine sits UNDER deck 1, not in it
TAB_W       = 20.0      # dropout tabs through the spine, along X
TAB_N       = 2         # tabs per dropout
TAB_FIT     = 0.15      # per side, a tab in its notch: both laser-cut
MAST_FOOT   = 120.0     # the base plug's flange, square, on deck 1
MAST_BOLT   = 45.0      # its bolt pattern, +/-MAST_BOLT in both X and Y
MAST_BOLT_M = "M6"      # through deck 1 and the spine, to a nut
# The four bolts that hold deck 1 to the spine, one near each of its
# corners, on through the tie brackets under it: 12 mm in from the spine's
# X edges and 25 mm in from its Y ends.
SPINE_BOLT_M = "M6"
SPINE_BOLT_X = SPINE_W / 2 - 12.0
SPINE_BOLT_Y = (TRACK / 2.0 - BRK_OFF) - 25.0

# ------------------------------------------------- the dropout tie bracket
# The tabs pass up through the spine and until 2026-09-17 NOTHING held them
# there: no weld, no bolt, no pin. A slip fit carries shear and nothing else,
# and a side push at the head lifts one dropout clean off the spine. Picking
# the robot up by its mast does the same. See chassis/studies/caster-dropout-fixing.md.
#
# One stock 6061 angle per dropout closes it, in the open space under the
# spine. It needs NO new hole in the spine: the two deck-to-spine bolts on
# that side get longer and pass through its horizontal leg on the way to
# their nuts. Its vertical leg takes the two bolts already cut in the dropout
# plate - the ones whose comment claimed they reached deck 1.
#
# The section is set by bolt edge distance and by what is stock, not by
# stress: build-spine.py reports 12x on the design case.
TIE_LEG     = 40.0      # 40 x 40 x 5 angle, both legs from the heel
TIE_T       = 5.0
TIE_LEN     = 120.0     # along X - long enough to reach both deck bolts
TIE_BOLT_X  = BRK_W / 2 - 12    # into the dropout plate, clear of the slot
TIE_BOLT_Z  = SPINE_Z0 - TIE_LEG / 2     # mid-height of the vertical leg
TIE_BOLT_M  = "M6"      # those two, through the leg and the plate

# ------------------------------------------------------ the column's section
# The fixed mast: one 6061 tube from the base plug to the head. Both its plugs
# are spigots in its bore, so the fit they share is the tube's.
COL_SIDE      = 40.0    # 40 x 40 x 2 square tube
COL_WALL      = 2.0
SPIGOT_FIT    = 0.2     # per side, a plug's spigot in the bore

# ---------------------------------------------------- the column's base plug
# ADR-0012: the mast's moment reaches the spine through METAL only. The column
# stands on a machined 6061 plug - a flange on deck 1 that the four mast bolts
# clamp through deck 1 and the spine to nuts, and a solid spigot up inside the
# tube, joined to it by cross bolts as the column-top plug is. How high the
# spigot reaches is set by the cable window, with the column's foot below.
# mast-foot-fixing.py checks every link against decisions.MAST_PLUG_MIN_*.
#
# The cross bolts bear on the tube's 2 mm wall, and that bearing is what caps
# the joint, so there are two per face on two levels. The bolts through the
# side faces take a fore-aft push and those through the front and rear faces
# a sideways one. The two sets sit PLUG_STAGGER apart, because a solid spigot
# is tapped from all four faces and taps square to each other at one level
# would meet inside it.
PLUG_T         = 10.0   # the flange
PLUG_CROSS_M   = "M6"   # sixteen, the mast bolts' size
PLUG_CROSS_OFF = 9.0    # each hole from its face's centre line
PLUG_CROSS_END = 10.0   # hole centres from the tube's foot and the spigot's top
PLUG_STAGGER   = 8.0
PLUG_CROSS_L   = 12     # M6 x 12 socket head, no washer
PLUG_CROSS_LE  = 10.0   # full thread tapped into the spigot
PLUG_CROSS_DP  = 12.0   # drill and runout
# The thread each fills, past the tube's wall and the spigot's fit: no
# stocked length fills 9 exactly, and a 12 in a 9 mm thread would jam in
# its runout.
PLUG_CROSS_ENGAGE = PLUG_CROSS_L - COL_WALL - SPIGOT_FIT
assert 1.5 * ISO_METRIC[PLUG_CROSS_M]["d"] <= PLUG_CROSS_ENGAGE <= PLUG_CROSS_LE

# What is left of the printed foot: a shroud round the tube, standing on the
# flange. It holds deck 2 up, as the foot's cap did, and carries nothing else;
# its windows reach the cross bolts, and the front one lets the cables out.
SHROUD_W       = 68.0   # outside, square
SHROUD_T       = 3.0    # walls and top plate: seven lines at 0.42, so solid
SHROUD_WIN_W   = 34.0   # each face's window, across the heads and washers

# --------------------------------------------------------------- the loads
# Both from the motor's real specification, see components.md section 3.
PEAK_TORQUE = 18.0      # N.m
CONT_TORQUE = 6.0       # N.m
WHEEL_LOAD  = 155.0     # N per wheel, ~31kg robot with most of it on the tyres

# ------------------------------------------------------------ the casters
# The wheel is Ahmed Engineering's 100 mm swivel, whose top-plate drawing the
# owner confirmed; its figures are quoted in vendor_specs.py. The MODEL carries
# a STEM version of the same wheel, which the owner has asked the seller for
# and which does not exist yet: no top plate mounts on deck 1 inside the
# turning and passage targets with its wheels clear of the bumper
# (chassis/studies/base-envelope.md). Everything stem-specific below is
# ASSUMED until the seller answers.
#
# TRAIL is the offset from the swivel axis to the wheel centre. It is what
# makes a caster follow, and it means the contact patch is NOT under the
# mounting bolt: driving forward, the wheel trails BEHIND its axis, so the
# front support the robot actually stands on is CAST_F - TRAIL.
# ASSUMED 40 mm, a standard figure: catalogue 100 mm swivels 128 mm tall list
# 34-41 mm (Colson 34, Keystone 37 and 40, Core Castors 41; read 2026-09-24).
# A longer trail is the conservative side for both tipping and swing. The
# seller's drawing does not dimension it, and scaled, its side and plan views
# disagree by nearly two to one - see vendor_specs.py.
#
# SWING is how far the wheel reaches from that axis as it turns, which is the
# clear circle the shell has to leave around each caster. It is the pivot-to-
# far-CORNER distance, not trail + radius: a tyre is not a zero-width line.
CASTER_D     = 100.0
CASTER_TRAIL = 40.0     # ASSUMED - no vendor figure
CASTER_W     = 32.0

# H is floor to the caster's mounting face, and deck 1's underside is 2 mm
# higher. A shim takes it up rather than the deck coming down to meet it: the
# drawing allows +-1 to 2 mm on every figure, so each corner is shimmed at
# assembly anyway. The stem version is assumed to keep the plate version's
# height.
CASTER_H     = 128.0
CASTER_SHIM  = DECK_Z - CASTER_H
assert CASTER_SHIM >= 0.0, "the caster is taller than deck 1 is high"

# The stem version's mount: one bolt up through the swivel head and deck 1,
# on a boss and shim washer that bear on the deck's underside. ASSUMED, not
# a vendor figure. The boss is what has to land inside the deck outline.
CASTER_BOSS_R  = 25.0   # boss and washer radius
CASTER_BOLT_M  = "M12"  # the one stem bolt
CASTER_BOLT_D  = ISO_METRIC[CASTER_BOLT_M]["d"]
CASTER_MOUNT_MIN = 5.0  # least clearance from the boss to the deck edge

# The confirmed top plate, 115 x 85 on 85 x 65 hole centres with four 11 mm
# holes. The model does not carry it; base-envelope.py and scale-drawing.py
# keep it to show why it does not mount.
CASTER_PLATE_L = 115.0
CASTER_PLATE_W = 85.0
CASTER_PLATE_T = 3.0
CASTER_HOLES   = (85.0, 65.0)   # hole centres, along L and along W
CASTER_HOLE_D  = 11.0
CASTER_PLATE_EDGE = 10.0        # bolt edge distance assumed around it
CASTER_SWING = math.hypot(CASTER_TRAIL + CASTER_D / 2.0, CASTER_W / 2.0)

# THE PIVOT STATIONS, read by every script that places a caster.
# PROVISIONAL: the front pair is within 0.1 deg of base-envelope.py's best
# stem position once a swivelling wheel is checked against the bumper, the
# drive tyres and the cliff sensors, kept for its front support, which the
# collision case in build-layout-v2.py needs. The rear pair stands inboard of
# it (ADR-0022): a wheel trailing toward a wall holds the base off it, and
# from here the lid still meets the wall before the head. They stand or fall
# with the stem caster. ADR-0003 set the count, four, on +265 / -200 / +-205,
# where the stem's boss is off the deck.
CASTER_F     = 215.0    # front pivot, X
CASTER_R     = -180.0   # rear pivot, X
CASTER_YF    = 170.0    # front pivots, +- from the centreline
CASTER_YR    = 103.0    # rear pivots, +- from the centreline

# ------------------------------------------------ the base outline and skirt
# The shape everything on deck 1 lives inside, and the wall that closes it.
# Typed in FOUR files until 2026-09-18 - build-layout.py, scale-drawing.py,
# base-envelope.py and (as SKIRT_TOP) deck1-packing.py - which is how
# base-envelope.py came to call the corner radius CORNER_R while the file that
# builds it called the same 150 mm SKIRT_R.
#
# 540 x 500 at R150. The rounding is NOT what sets the turning circle: a
# caster sweeps further than any corner of this outline at every caster
# position tried, so the deck's corners never touch the swept circle. See
# chassis/studies/base-envelope.md, which withdrew the opposite claim.
#
# The skirt is a WALL, open top and bottom: the casters swivel below it and
# a swivelling wheel reaches past deck 1's edge, so wrapping them was never
# possible. 4 mm of PETG (ADR-0021), and it does not fit the print bed in one
# piece - 540 mm across a 420 mm machine. At 3 mm the wall yielded across its
# layers, spanning from its foot to the lid, under the shove on a 100 mm
# hand (fea-skirt-v2.py).
# Deck 1 is 6061-T6 sheet (ADR-0004), 6 mm thick (ADR-0017): every fore-aft
# couple reaches the floor through it and its casters, and 3 mm fell short. The
# model draws it at that thickness: what the layout stands on is what a bolt
# bears on and what conducts, so one figure serves all three.
DECK_T      = 6.0
BASE_XR     = -240.0    # rear edge
BASE_XF     = 300.0     # front edge - longer ahead of the axle, on purpose
BASE_Y      = 250.0     # half width
SKIRT_R     = 150.0     # corner radius, deck 1 and skirt alike
SKIRT_T     = 4.0       # printed wall
# The foot flange and the lid's seat reach this far in from the outer face
# whatever the wall is, so a thicker wall takes their width and moves nothing
# inside: the LiDAR pedestal, the driver and deck 1's contents were placed
# against an 18 mm band.
SKIRT_LAND  = 18.0
SKIRT_Z0    = DECK_Z + DECK_T   # sits on deck 1's top face
SKIRT_Z1    = 250.0     # stops at deck 2 - the waist is the GAP above it

# Base lid plate: preserve the existing waist plate and pedestal dimensions
# in one home so the lid openings cannot drift from the parts they clear.
DECK2_XY = 200.0        # existing square waist tie, also the lid's central opening
DECK2_T = 8.0          # existing waist tie thickness; no change to Deck2
LIDAR_PEDESTAL_R = 35.0 # the tube's outside radius; clears the front ToF
LID_T = 3.0            # solid PETG plate; its own figure since ADR-0021
LID_Z0 = SKIRT_Z1      # proud: preserve the driver's headroom below the rim
LID_Z1 = LID_Z0 + LID_T # the LiDAR's adapter stands on it (ADR-0024)
DECK2_Z0 = LID_Z0      # deck 2 fills the lid's central opening, on the shroud
WAIST_Z0 = DECK2_Z0 + DECK2_T   # its top: the LiDAR's open waist starts here

# THE WHEEL WELLS. Deck 1 is cut back to WELL_Y over +-WELL_X so the tyres can
# pass: the tyre spans Y 168..212 and its top is at Z 173, well above deck 1,
# so the deck cannot be there and cannot bridge over it either.
#
# Typed in THREE files until 2026-09-18 - build-layout.py as a 200 x 110 box at
# (-100, 145), battery-packing.py as WELL_X0/X1/Y, and shell-splitting.py in
# the sentence that explains what stands over them.
#
# They are why the skirt's foot flange does not close: the skirt is out at
# BASE_Y and the deck is back at WELL_Y over this span, so the two side panels
# have air under 41-44% of their feet. build-layout-v2.py measures it per
# panel.
WELL_X      = 100.0     # half-length of the cut along X
WELL_Y      = 145.0     # the deck edge inside a well
WELL_R      = 15.0      # deck 1's radius at each well's inner corner

# DECK 1'S DOUBLERS, plan step 3.2, the owner's choice of 2026-09-26. The base
# FEA finds deck 1 yielding just outboard of the spine's edge, where the
# casters' load comes round the wells into the deck between them. The spine
# grows an EAR at each of its four corners: 6 mm 6061 under deck 1, from the
# spine's end out past the wells' ends, bolted to the deck near its tip. Cut in
# one piece with the spine, so nothing is joined where the moment crosses the
# spine's edge. Not pads on top of the deck: the front pair would stop at the
# wells' ends, short of the mini PC and the power block, and deck 1 peaks
# where a pad ends.
SPINE_EAR_X  = 125.0    # each ear's end along X, at both ends of the spine
SPINE_EAR_Y0 = 65.0     # its inner edge; the deck's middle carries little
SPINE_EAR_Y1 = WELL_Y   # its outer edge, flush with deck 1's at the well
SPINE_EAR_ROOT_R = 30.0     # where the ear leaves the spine's end
SPINE_EAR_STEP_R = 10.0     # where it passes the dropout's face
SPINE_EAR_BOLT_M = "M6"     # through deck 1 and the ear, to a nut
SPINE_EAR_BOLT_IN = 10.0    # their row, in from the ear's end
SPINE_EAR_BOLT_Y = (75.0, 105.0, 135.0)
# Countersunk, because the front ears' bolts sit under the mini PC and the
# power block: a head on deck 1 would stand in them.
SPINE_EAR_BOLT_HEAD = "countersunk"

# ISO 10642 hexagon socket countersunk screws, 90 degrees: the head's largest
# diameter and its height, the hex key, and the countersink drilled after
# cutting so that the head's top sits flush. Typical; none selected.
COUNTERSUNK = {"M6": {"head_d": 12.0, "head_k": 3.3, "key": 4.0,
                      "csk_d": 12.6},
               "M4": {"head_d": 8.0, "head_k": 2.3, "key": 2.5,
                      "csk_d": 8.6},
               # ISO 10642 stops at M3; this is ISO 14581's head, a T8 drive
               "M2.5": {"head_d": 4.7, "head_k": 1.5, "key": 1.5,
                        "csk_d": 5.6}}

# ISO 7380-1 hexagon socket button heads: the head's diameter and height, and
# the hex key. Low, for a head that stands in a narrow gap. Typical; none
# selected.
BUTTON = {size: dict(zip(("head_d", "head_k", "key"), row))
          for size, row in (("M3", (5.7, 1.65, 2.0)),
                            ("M4", (7.6, 2.2, 2.5)))}

# The one inch thread a bought part imposes: the D435's tripod mount, 1/4-20
# UNC, with a socket cap screw's head and the same fields as ISO_METRIC. The
# clearance is a close fit and the tap drill a #7. Typical; none selected.
UNC = {
    size: dict(zip(("d", "pitch", "clear", "tap", "nut_s", "nut_m",
                    "washer_od", "washer_t", "head_d", "As", "key"), row))
    for size, row in (
        ("1/4-20", (6.35, 1.27, 6.6, 5.1, 11.11, 5.56, 15.88, 1.65, 9.53,
                    20.5, 4.76)),
    )}


def thread(size):
    """A thread's row, metric or the one UNC size."""
    return ISO_METRIC[size] if size in ISO_METRIC else UNC[size]

# ------------------------------------------- how the skirt comes apart
# 540 mm across the P2S's 256 mm bed (ADR-0028), so it is EIGHT panels, cut
# at all eight tangent points, where a flat face runs into a corner arc:
# each corner is a panel and each flat face is a panel, and every seam sits
# on a line the outline already has. Seven equal pieces are the fewest that
# fit once each carries the foot's land and a seam's lap, but their seams
# land wherever the division puts them, one on a ToF window until the set is
# turned. chassis/studies/shell-splitting.py prints both.
#
# A cut plane here is just a corner centre's own station, because a fillet is
# tangent at its centre's coordinate: the front face's straight ends at the Y
# of the front corners and the left face's at the X of the rear ones. Inner
# and outer faces are tangent at the same station, so ONE plane cuts the
# whole wall thickness square.
#
# Walked counter-clockwise from the front face, each seam is its axis, its
# station, and the sign of the walk crossing it. A panel keeps what is BEYOND
# the seam it starts at and BEFORE the seam it ends at; panel_sides() says
# how a flat face, between two parallel seams, is kept to its own side.
SKIRT_SEAMS = [("Y",  BASE_Y - SKIRT_R,   +1),   # front face -> front-left arc
               ("X",  BASE_XF - SKIRT_R,  -1),   # front-left arc -> left face
               ("X",  BASE_XR + SKIRT_R,  -1),   # left face  -> rear-left arc
               ("Y",  BASE_Y - SKIRT_R,   -1),   # rear-left arc -> rear face
               ("Y", -(BASE_Y - SKIRT_R), -1),   # rear face  -> rear-right arc
               ("X",  BASE_XR + SKIRT_R,  +1),   # rear-right arc -> right face
               ("X",  BASE_XF - SKIRT_R,  +1),   # right face -> front-right arc
               ("Y", -(BASE_Y - SKIRT_R), +1)]   # front-right arc -> front face
# Panel i runs from seam i to seam i+1: a corner, named for the two faces it
# joins, or a flat face.
SKIRT_PANELS = ["FL", "L", "BL", "B", "BR", "R", "FR", "F"]


def on_side(seam, sign, x, y):
    """Is (x, y) on one side of a seam's cut plane: +1 the side the walk goes
    TO, -1 the side it comes FROM?"""
    axis, at, walk = seam
    v = x if axis == "X" else y
    return v >= at if sign * walk > 0 else v <= at


def panel_sides(i):
    """The half-spaces panel i keeps, as (seam, sign): beyond the seam it
    starts at and before the one it ends at. A flat face's two seams are
    parallel, so they bound a band right across the base; it keeps beyond the
    seam before it too, which holds it to its own side."""
    a, b = SKIRT_SEAMS[i], SKIRT_SEAMS[(i + 1) % len(SKIRT_SEAMS)]
    out = [(a, +1), (b, -1)]
    if a[0] == b[0]:
        out.append((SKIRT_SEAMS[i - 1], +1))
    return out


def panel_at(x, y):
    """The panel that owns a point on the outline."""
    for i, tag in enumerate(SKIRT_PANELS):
        if all(on_side(s, sign, x, y) for s, sign in panel_sides(i)):
            return tag
    return None

# The seam itself, built like the old tower's and for the same reason: ADR-0002
# approved removable panels, so it has to come apart. A vertical strip of wall
# stands inboard at each seam and the next panel simply overlaps it, so every
# panel lifts STRAIGHT UP off deck 1. That is what lets the ring close at
# all - a lap that had to slide round the ring could never take its last
# panel.
#
# The strip is in two parts, and the tower's was not until 2026-09-18. Its
# ROOT, on its own panel's side of the seam, springs from the wall's own inner
# face, so it is joined to the panel that carries it. Its NOSE, reaching past
# the seam, steps back by the printed fit - that step IS the clearance the
# next panel slides over. Offset the whole strip by wall+fit, as the tower's
# was, and it floats free of the panel it belongs to.
# It sits at the seam each panel STARTS at, not the one it ends at, and its
# nose reaches SKIRT_LAP past it: a side face's 240 mm flat prints 255 mm
# long, the longest panel on the bed (shell-splitting.py).
SKIRT_LAP        = 15.0   # the strip reaches this far each side of the seam
SKIRT_SPIGOT_FIT = 0.2    # clearance per side, printed

# How a panel is held down. The mast cover hangs off the COLUMN; nothing reaches
# the skirt, which stands on deck 1 and on nothing else, so its fixing has to
# be at its foot. A thin wall standing on a deck edge offers a land only as
# wide as itself - a line, not a joint - so each panel turns an inboard flange
# at the bottom and is screwed down through that.
#
# It costs nothing in print orientation: a panel prints STANDING, so the
# flange lies flat in the first layers rather than overhanging, and an 18 mm
# foot under the wall is the bed adhesion that wall wants anyway.
#
# It does cost deck 1 area - SKIRT_FLANGE off the usable floor all the way
# round, in the band Z SKIRT_Z0 .. SKIRT_Z0 + SKIRT_FLANGE_T.
# build-layout-v2.py checks what that fouls rather than assuming it fouls
# nothing.
#
# The spigot starts ABOVE the flange so the two flanges can butt at a seam
# without the nose landing on one.
SKIRT_FLANGE   = SKIRT_LAND - SKIRT_T   # inboard, from the wall's inner face
SKIRT_FLANGE_T = 3.0

# The foot bolts: an M4 through the flange into deck 1's own thread, 1.5 x D
# of it in the 6 mm sheet (ADR-0020's candidate; skirt-fixing.py sizes it).
# Each stands on the flange's centreline where deck 1 is under it, EDGE clear
# of every edge and hole in the deck and BOSS clear of a caster's stem, whose
# boss stands under the deck. Each run that leaves is cut into equal pitches
# no longer than PITCH, END in from either end.
SKIRT_BOLT_M     = "M4"
# It carries a clamp, so ADR-0015 puts a 6061 sleeve through the PETG, which
# a bolt's preload would crush; the flange's uplift then bears on a washer
# wider than the sleeve, ISO 7093-1's large series.
SKIRT_WASHER_OD  = 12.0
SKIRT_WASHER_T   = 1.0
SKIRT_BOLT_PITCH = 75.0
SKIRT_BOLT_END   = 15.0
SKIRT_BOLT_EDGE  = 8.0     # 2 x D
SKIRT_BOLT_BOSS  = 30.0    # the boss's 25 mm radius, the tap drill and 3 mm

# And the same answer at the TOP, for the lid. ADR-0009 chose it: a lid laid
# on the wall's top edge has the same thin land the foot was given a flange
# to escape, so the skirt turns a second inboard flange and the lid lands on
# 18 mm instead of the wall's own 4. It is a SEAT, not a lip on the lid: a lid
# piece prints flat where a panel prints standing, so a lip would overhang
# where this does not - it lies in the last layers of a standing panel
# exactly as the foot lies in the first.
#
# build-layout-v2.py prints the part nearest it and what the seat leaves that
# part. base-lid.py says what the driver leaves between its top and the
# skirt's, the figure ADR-0009 set the lid's height by.
#
# The spigot stops BELOW it, as it starts above the foot flange and for the
# same reason: the seam strip laps 15 mm into the NEXT panel, and a strip
# still standing at Z 250 would be inside that panel's seat. Between the two
# flanges is the only height a lap can have.
SKIRT_SEAT   = SKIRT_LAND - SKIRT_T     # inboard, from the wall's inner face
SKIRT_SEAT_T = 3.0

# The lid's bolts, clamping each plate to its panel's seat (ADR-0020): a
# sleeved bolt down through the plate and the seat into a nut held under
# it, on the seat's centreline, EDGE clear of the LiDAR pedestal's hole and
# the clamp clear of the seam strips below the seat. Each run is cut into
# equal pitches no longer than PITCH, END in from either end, as the foot's
# are. PROVISIONAL: the skirt FEA prices them with the lid (plan step 3.4).
LID_BOLT_M     = "M4"
LID_CLAMP_OD   = 12.0    # what the head and the nut hold, as the foot's washer
LID_BOLT_PITCH = 100.0
LID_BOLT_END   = 15.0
LID_BOLT_EDGE  = 8.0     # 2 x D
# The nut is held in a block under the seat, slid in from inboard through a
# slot, so it cannot fall when the bolt is out. It sits on a LID_CLAMP_OD
# washer, in a wider slot over the nut's, because a nut is narrower than the
# sleeve's pocket and would hold nothing but the sleeve: the washer is what
# the seat bears on when the lid is pulled up. The block runs from the wall
# almost to the seat's edge, and its underside slopes 45 degrees up to its
# own end so a panel printed standing needs no support under it.
LID_NUT_BLOCK  = 16.0    # along the seat
LID_NUT_FLOOR  = 2.0     # under the nut, bored for the bolt's end
LID_NUT_SHORT  = 1.0     # short of the seat's edge: no sliver on a corner arc

# The keys across each lid seam (ADR-0023): two dovetails at each seam, at
# its thirds, in the plates' lower LID_KEY_T under an unbroken top skin. The
# plates named in decisions.LID_KEY_TABS carry the tabs, the others the
# pockets, cut a printed fit larger all round.
LID_KEY_T      = 2.0     # the skin over a key is LID_T less this
LID_KEY_NECK   = 30.0    # the tab's width at the seam line
LID_KEY_HEAD   = 40.0    # and at its far end, so it holds a pull across
LID_KEY_REACH  = 15.0    # how far past the seam it runs
LID_KEYS       = 2       # per seam

# ------------------------------------------------------------- the mast cover
# 04B / Warm Simple, owner-approved 2026-09-16 (ADR-0002): a slim straight
# square cover, 52 mm outside, round the 40 mm column, in three segments
# with a grey cable channel down the back. It replaced a tower on
# 2026-09-23 - a shell tapering from 280 to 180 mm, with ribs, two shelves and
# the electronics inside, drawn before 04B and never matching it.
#
# It hangs off the COLUMN and starts ABOVE the LiDAR band, so nothing but the
# bare tube crosses the scan plane.
MAST_COVER_W    = 52.0   # outside, square - the 04B brief's figure
MAST_COVER_T    = 2.5    # the wall; print-plan.py sets its perimeters
MAST_COVER_R    = 6.0    # outside corner radius
MAST_COVER_Z0   = 320.0  # the top of the LiDAR band
MAST_COVER_N    = 3      # segments, as 04B draws them
MAST_COVER_SEAM = 1.0    # gap between two segments
# The cable channel on the rear face: a plate standing proud on two legs.
MAST_CHANNEL_W, MAST_CHANNEL_D = 16.0, 6.0
MAST_CHANNEL_T, MAST_CHANNEL_LEG = 2.0, 1.5
# How a segment holds on (ADR-0025). Each is a closed sleeve, slid over the
# column before the top plug goes in. Two screws on its rear face, each
# through its channel piece, the cover's wall and a printed pad inside it,
# into a rivnut in the column's rear wall: the channel has no fixing of its
# own. They stand beside the channel's cable lane, MAST_COVER_SCREW_END in
# from each end of a segment, which keeps the top one's rivnut under the top
# plug's spigot.
MAST_COVER_SCREW_M   = "M3"
MAST_COVER_SCREW_END = 70.0
MAST_COVER_PAD       = 9.0    # the pad round each screw, square
# Locating pads inside each end of a segment centre it on the column, with
# the printed fit to spare, on its front and side faces - off their middles,
# where the top plug's cross-bolt heads stand.
MAST_COVER_LOC_W  = 2.0
MAST_COVER_LOC_L  = 15.0
MAST_COVER_LOC_AT = 12.0      # from the face's middle

# ------------------------------------------- the exterior above the skirt
# The column, the head and what hangs off them. Typed in build-layout.py AND
# scale-drawing.py until 2026-09-18 - thirteen figures in two files, agreeing
# by luck rather than by construction, exactly as the base outline did before
# it moved here. The drawing exists so a ratio can be read off the page rather
# than believed, and it cannot do that while it draws a robot of its own.
# The column's foot stands on the base plug's flange, and the plug's spigot
# rises inside it to just under the cable window: the cables come down the
# bore and bend out through the tube's front face, toward the PC, the driver
# and the power block, below deck 2 and inside the shroud. Above the upper
# cross bolts the tube stands alone, which is its free length.
COL_Z0      = DECK_Z + DECK_T + PLUG_T
COL_WIN_W   = 20.0
COL_WIN_Z1  = DECK2_Z0 - SHROUD_T         # under the shroud's top plate
COL_WIN_Z0  = COL_WIN_Z1 - COL_WIN_W      # a square window
PLUG_H      = COL_WIN_Z0 - 2.0 - COL_Z0   # the spigot, from the flange up
# The cross bolts' levels: through the front and rear faces, then the sides.
PLUG_Z_X    = (COL_Z0 + PLUG_CROSS_END + PLUG_STAGGER,
               COL_Z0 + PLUG_H - PLUG_CROSS_END)
PLUG_Z_Y    = (COL_Z0 + PLUG_CROSS_END, PLUG_Z_X[1] - PLUG_STAGGER)
COL_FREE_Z0 = max(PLUG_Z_X[1], PLUG_Z_Y[1])
# The column has to STOP below the head, not inside it. At 50 the top sat at
# Z 1450 with the head spanning 1400-1600 - a 50 mm interference nobody had
# checked, because the head was a lumped box and boxes do not complain.
#
# 110 was not enough either, and for the same reason one level down: at 110
# the head's own TILT SWEEP reaches Z 1091.46 against a column top of 1090,
# so the fork had 1.46 mm to live in and yoke-fork.py found there is no room
# for a joint there at all. ADR-0008 takes 128.5, which leaves 20 mm of clear
# space under that sweep; the D435 at Z 1050 caps it near 133.5, so the
# window is narrow and this sits in the middle of it.
#
# It is NOT free: the arm from the column top to the tilt axis goes 110 to
# 128.5 mm, so the moment a shove puts into the joint rises with it. Making
# room for the joint makes the joint work harder.
COL_TOP_GAP = 128.5     # column top = HEAD_Z - this, clear of the head

# The head is one moving joint above the wheels and nothing else. The 300 mm
# lift was dropped: the tilt alone reaches a seated face (-17 deg at 1 m) and
# a standing one (+9 deg), and dropping it took 1.4 kg off the tallest part of
# the robot, which is where mass hurts most.
HEAD_Z      = 1200.0    # head centre of mass = display centre = tilt axis
# The mast cover's segments, (z0, z1) from the bottom, to the column's top.
MAST_COVER_SPANS = tuple(
    (MAST_COVER_Z0 + i * (s + MAST_COVER_SEAM),
     MAST_COVER_Z0 + i * (s + MAST_COVER_SEAM) + s)
    for s in [(HEAD_Z - COL_TOP_GAP - MAST_COVER_Z0
               - (MAST_COVER_N - 1) * MAST_COVER_SEAM) / MAST_COVER_N]
    for i in range(MAST_COVER_N))
HEAD_L, HEAD_W, HEAD_H = 55.0, 195.0, 210.0   # 7in panel + bezel + shell
# The head's tilt, its only degree of freedom, in degrees. -20..+10 since
# ADR-0010: that still covers both faces above, and 30 deg of sweep instead
# of 40 is a quarter less energy for the end stops to take. It was -25..+15,
# typed separately in build-layout.py and tilt-yoke.py.
HEAD_TILT   = (-20.0, 10.0)
# The shell's outer edge radius. Its faces are flat only inside it, so a
# stop has to catch a face within HEAD_H / 2 - this of the axis.
HEAD_EDGE_R = 10.0
# The shell's printed wall. The head is the one shell whose wall was typed in
# the build rather than shared, and two studies typed it again.
HEAD_WALL   = 2.5

# --------------------------------------------------- the tilt fork, ADR-0008
# The axis sits on the column centreline, so the yoke cannot be the rear
# bracket it was: it has to reach PAST the head on both sides. yoke-fork.py
# owns the arithmetic and its caveats; these are the sections it reached.
#
# The arm bends about Y, so its DEPTH in X carries the load and its thickness
# in Y only sets how wide the fork gets. 10 x 40 reaches 3.6x against PETG's
# assumed 45 MPa - which is the IN-PLANE figure, so the part has to print
# lying on its side, layers along the bending rather than across it.
FORK_ARM_T    = 10.0    # arm thickness, Y
FORK_ARM_D    = 40.0    # arm depth, X - the section that does the work
FORK_GAP      = 3.0     # arm to head, each side. ASSUMED, not a fitted value
# The base is a FLANGE, not a socket: a face joint takes the moment as a
# couple across it, so no depth into the column is needed. 110 is the shroud's
# own width, so the plate caps it; 4 bolts see 414 N each at a 515 N shove.
FORK_FLANGE   = 110.0   # square, in plan
FORK_FLANGE_T = 12.0    # yoke-fork.py: plate strip/torsion screen, 3x target
FORK_ROOT_R   = 14.0    # yoke-fork.py: shoulder Kt estimate, X-side roots
FORK_BOLT     = 40.0    # bolt pattern, +-FORK_BOLT in both X and Y
# The plate runs past that square in X for the end stops, 2026-09-23: an
# upright post stands beyond the head's bottom edge at each tilt limit, and
# at -20 that edge is already behind the square. tilt-stops.py section 9
# sizes the posts decisions.py chose and checks these cover them, with about
# 1 mm to spare. FORK_FLANGE stays the square core yoke-fork.py screens.
FORK_PLATE_XR = 78.0    # plate's rear edge, mm behind the axis
FORK_PLATE_XF = 60.0    # and its front edge, mm ahead of it
# ADR-0008's joint: a 6061 plug whose spigot goes down INSIDE the bore.
# tilt-yoke.py had every socket clashing with ColumnShroud, which is true of a
# socket OUTSIDE the tube - the shroud is a shell around it, so a spigot in
# the bore never meets it. 60 mm reaches 2.00x on the M4s in the tube wall.
FORK_PLUG_H   = 60.0    # spigot, down inside the tube
FORK_PLUG_T   = 6.0     # yoke-fork.py: 1.5xD; lowers plate for sweep
FORK_PLUG_FIT = SPIGOT_FIT   # per side, spigot to bore
FORK_CABLE_D  = 20.0    # cable way up through the plug
# yoke-fork.py section 9: smaller flange retains 3x PETG plate screen.
FORK_SWEEP_MIN = 1.90   # yoke-fork.py: preserve pre-lightening clearance
FORK_PLUG_W   = 100.0   # independent of the printed fork plate width
# yoke-fork.py section 9: two levels, four faces; real couple is 44 mm.
FORK_BOLT_M    = "M4"   # the plug's and the fork's bolts
FORK_CROSS_END = 8.0    # hole centres inset from both spigot ends
FORK_CROSS_N   = 8      # two bolts per level for each horizontal axis
FORK_CROSS_LE  = 6.0    # full M4 thread, blind bottoming tap
FORK_CROSS_DP  = 7.3    # total drill/runout envelope; 0.5 cable ligament
FORK_CROSS_L   = 8      # M4 x 8 button head: a 10 would bottom in the drill
FORK_CROSS_ENGAGE = FORK_CROSS_L - COL_WALL - FORK_PLUG_FIT
assert FORK_CROSS_ENGAGE <= FORK_CROSS_LE
FORK_TAP_D     = ISO_METRIC[FORK_BOLT_M]["tap"]  # threads drawn as bores
FORK_CROSS_D   = ISO_METRIC[FORK_BOLT_M]["clear"]  # the column wall only
# Their heads stand in the mast cover's gap round the column: a socket head
# is taller than the gap, a button head is not.
FORK_CROSS_HEAD = "button"
# The tilt bearing. NO BEARING IS SELECTED and no drive is selected either, so
# this is a hole of a plausible size rather than a fit, and nothing is
# computed from it. It is here so the part has a bore instead of a promise.
FORK_BORE_D   = 16.0
FORK_BOSS_D   = 34.0
# M4, from yoke-fork.py: 414 N per bolt at a 515 N shove against 3565 N
# of proof. The sleeve is there for ADR-0007's reason - the tension has
# to stand in metal, so the PETG only sees the washer capping its hole.
FORK_BOLT_D     = ISO_METRIC[FORK_BOLT_M]["d"]
FORK_SLEEVE_OD  = SLEEVE_OD_OVER_D * FORK_BOLT_D   # 6061 tube, cut per bolt
FORK_SLEEVE_ID  = ISO_METRIC[FORK_BOLT_M]["clear"]
FORK_SLEEVE_FIT = SLEEVE_FIT   # clearance per side in the printed pocket

# Slamtec A1M8, on its pedestal in the waist between the lid and the mast
# cover, where nothing but the column crosses the scan plane. This is why temi, Pudu
# and Keenon all have a narrow band here - it is the LiDAR, not styling.
# Its spin axis, far enough forward that the column hides little.
LIDAR_X     = 245.0
# The unit as the owner's v2 planning measured it, 2026-09-05, from its spin
# axis: the round head forward, the belt-driven pod rearward, where its cable
# leaves. Its bottom LIDAR_LEG_H is four legs with its board and motor hanging
# between them, so it is drawn as its whole footprint to its full height.
LIDAR_HEAD_R = 35.0     # the round head, on the spin axis
LIDAR_POD_X  = -61.17   # the pod's rear end
LIDAR_BODY_Y = 35.0     # its half-width, head and pod alike
LIDAR_BODY_H = 54.6
LIDAR_LEG_H  = 30.0
LIDAR_LEG_D  = 5.0
LIDAR_LEG_M  = "M2.5"   # the thread up each leg's foot
LIDAR_LEGS   = ((-42.0, 20.0), (-42.0, -20.0), (28.0, 27.5), (28.0, -27.5))
LIDAR_BEAM   = 40.0     # the beam, above the legs' feet
# ADR-0024: a 3 mm 6061 adapter on the lid's top carries it, screwed up into
# its legs on the bench and bolted by four M4 outside its body, down through
# BaseLid_F into the pedestal's top flange. From the spin axis again.
LIDAR_ADAPTER_T = 3.0
LIDAR_ADAPTER_X = (-66.0, 35.0)     # under the body, and the cable's hole
LIDAR_ADAPTER_EARS = (28.0, 51.0)   # round the bolts: half-length, half-width
LIDAR_BOLT_M = "M4"
LIDAR_BOLTS  = ((-20.0, 43.0), (-20.0, -43.0), (20.0, 43.0), (20.0, -43.0))
LIDAR_SCREW_L = 6.0     # its own countersunk M2.5; the legs' thread ASSUMED
LIDAR_CABLE  = (-53.0, 16.0)        # ASSUMED: where its lead leaves, the hole
# ADR-0024 raised it by the adapter, onto the lid's top; ADR-0009 had its
# feet on the lid's top face itself. No requirement sets the scan height
# tighter than "about 290".
LIDAR_Z0    = LID_Z1 + LIDAR_ADAPTER_T
LIDAR_Z1    = LIDAR_Z0 + LIDAR_BODY_H
SCAN_Z      = LIDAR_Z0 + LIDAR_BEAM
# The pedestal (ADR-0024): a printed tube from deck 1 to a top flange under
# BaseLid_F, whose nuts the adapter's bolts reach. Its foot is a tab bolted
# into deck 1's thread behind the bumper's slide room, where no hole may go.
LIDAR_PEDESTAL_WALL = 3.0
LIDAR_PEDESTAL_TOP  = (32.0, 51.0)  # the flange: half-length, half-width
LIDAR_PEDESTAL_FOOT = (-56.0, -20.0, 25.0)  # the tab: from, to, half-width
LIDAR_FOOT_BOLTS    = ((-44.0, 17.0), (-44.0, -17.0))

D435_L, D435_W, D435_H = 25.0, 90.0, 25.0     # RealSense D435 body
DEPTH_CAM_Z = 1050.0    # its centre, pitched level; fixed to the column
# Intel's published mass and nominal depth field, not filed; and the tripod
# thread in its bottom, centred, whose depth is ASSUMED until measured.
D435_KG = 0.072
D435_VFOV = 58.0        # degrees, the validation plan's figure
D435_TRIPOD = "1/4-20"
D435_TRIPOD_DEPTH = 5.5
D435_TRIPOD_SCREW_L = 15.875    # 5/8 inch, through the tongue into it
# The bracket (step 3.6): a 6061 base on the top segment's front face,
# bolted by two countersunk M4 through 6061 sleeves in the cover into the top
# plug's spigot, midway between its cross-bolt levels, with a cheek each
# side. Between the cheeks a 6061 tongue carries the camera on its tripod
# thread and pitches it down on two M4 through the cheeks, which lock it at
# the angle set when they are tightened. The camera's bottom stays
# D435_TONGUE_UP off the pivot at every angle, so nothing of the bracket's
# inside that radius behind the pivot ever meets it.
D435_PITCH = (0.0, 40.0)            # degrees down from level: the range
D435_BOLT_M = "M4"
D435_BOLT_PITCH = 22.0              # the two base bolts' spacing, vertical
D435_BOLT_Z = tuple(HEAD_Z - COL_TOP_GAP - FORK_PLUG_H / 2
                    + s * D435_BOLT_PITCH / 2 for s in (-1, 1))
D435_BASE_T = 3.0
D435_BASE_EDGE = 8.0                # the base past each bolt
D435_CHEEK_T = 3.0
D435_TONGUE_W = 24.0                # between the cheeks
D435_TONGUE_UP = 6.0                # the pivot, under the camera's bottom
D435_TONGUE_DOWN = 5.0              # and the tongue under the pivot
D435_FIT = 0.1                      # per side, the tongue between the cheeks
D435_GAP = 1.0                      # the camera's back off the base, level
D435_X0 = MAST_COVER_W / 2 + D435_BASE_T + D435_GAP       # its back, level
D435_PIVOT_X = (MAST_COVER_W / 2 + D435_BASE_T + D435_GAP / 2
                + D435_TONGUE_UP)   # the tongue's round end clears the base
D435_PIVOT_Z = DEPTH_CAM_Z - D435_H / 2 - D435_TONGUE_UP

# The bumper hangs below deck 1's front edge, between the front casters. It is
# what turns the forward-collision case from marginal to comfortable: 0.8 m/s
# into a rigid wall is 6.4 m/s2 in 50 mm, but 30 mm of bumper travel makes it
# ~4.0, and the front support needed falls in the same ratio -
# build-layout-v2.py prints both figures.
#
# This comment quoted that pair and it went stale twice: 211 and 132 until
# 2026-09-20, then 184 and 115 while the model printed 197 and 123. A comment
# is not a figure and no guard here reads one, so it holds none now.
BUMP_TRAVEL = 30.0
BUMP_X1     = 300.0
BUMP_X0     = BUMP_X1 - BUMP_TRAVEL
BUMP_Y      = 72.0      # narrow enough for the cliff pair to sit outboard of
                        # it, and still clear of the casters' swing
BUMP_Z0, BUMP_Z1 = 60.0, 130.0

# ------------------------------------------------ the bumper band's room
# ADR-0013's band is not designed: its slides, springs and switches, how low it
# reaches and how far round the corners it wraps are the bumper phase's to
# choose. The room it needs is RESERVED now so that deck 1's holes and the
# skirt's fixings keep out of it. A proposal, not a design: the owner confirms
# or changes it when the band is drawn.
#
# Measured off the skirt's outer face: at full stroke the band's back is
# BAND_TOL off it, at rest BUMP_TRAVEL further out, and its face BAND_T in front
# of that. Across the front face it may reach down to BAND_Z0; round the
# corners it stays above deck 1, where the swivelling casters cannot reach it.
# The build reports what the reserved band would do to the turning circle and
# the passage width.
BAND_TOL   = 5.0        # left between band and skirt at full stroke
BAND_T     = 4.0        # the band's own wall
BAND_OUT   = BAND_TOL + BUMP_TRAVEL + BAND_T   # its face at rest, off the skirt
BAND_WRAP  = 55.0       # deg round each front corner, short of the wrap at
                        # which the band would set the passage width - the
                        # build prints it; ADR-0013's figure was for a band
                        # with no tolerance or wall
BAND_Z0    = BUMP_Z0    # the lowest it may reach, across the front face
BAND_Z1    = 150.0      # the highest, under the front ToF's view
# The slides, in either of two places the bumper phase chooses between: under
# deck 1 between the cliff pair, where the placeholder hangs, or inside the
# skirt at each front corner, above the deck. (X0, X1, |Y|0, |Y|1, Z0, Z1);
# the corner zone is clipped to the skirt's inside by the build.
SLIDE_UNDER  = (220.0, BASE_XF, 0.0, BUMP_Y, BUMP_Z0, DECK_Z)
SLIDE_CORNER = (240.0, BASE_XF, BASE_Y - SKIRT_R, BASE_Y,
                DECK_Z + DECK_T, BAND_Z1)

# ------------------------------------------------------- the ToF ring
# Two wide-view VL53L5CX, front and rear, each looking outward through a
# window - the owner's plan of 2026-09-23, checked in tof-coverage.md. There
# were six until then, with FL, FR, L and R on the corners and sides. A skirt
# joint must not land on one, which is why they live here rather than only in
# build-layout.py. Name, X, Y, and the outward bearing in degrees.
TOF_Z    = 190.0        # low in the skirt, below the LiDAR plane
TOF_RING = [("F", 299.0, 0.0, 0.0), ("B", -239.0, 0.0, 180.0)]
TOF_WIN_W = 28.0        # the window's width across the wall
TOF_WIN_H = 16.0
# The body is the filed STEP's measured envelope, tof-vl53l5cx.step in
# out/vendor-envelopes.json: a 25 x 10.6 board, 10.65 through it with its
# headers. Mounted facing outward, so L is the depth along the bearing.
TOF_BODY_L, TOF_BODY_W, TOF_BODY_H = 10.65, 25.0, 10.6
TOF_FACE_IN = 5.5       # the sensor's face, inboard of its ring station
# Pitched down, the tilt tof-coverage.py chose on 2026-09-23: the least
# distance at which the whole band from the floor to SCAN_Z is in view.
TOF_TILT = 6.0          # degrees below horizontal

# ------------------------------------------------------- the cliff pair
# Two sensors under deck 1's front edge, looking straight down. As far forward
# as deck 1 reaches, because every millimetre here is warning distance - and
# the warning is only the gap to the front CONTACT PATCH, which the caster's
# trail pulls back behind its pivot. Here rather than in build-layout.py since
# 2026-09-23: a swivelling caster wheel under one blinds it, and
# base-envelope.py keeps the wheels' sweep out of their footprint.
CLIFF_X   = 292.0
CLIFF_Y   = 90.0        # outboard of the bumper, inboard of the caster swing
CLIFF_Z   = 128.0       # hanging just below deck 1, looking straight down
# The body below CLIFF_Z, X x Y x Z. A placeholder: no cliff sensor is selected.
CLIFF_L, CLIFF_W, CLIFF_H = 13.0, 25.0, 10.0

# ------------------------------------------------------------- the 8S pack
# DECIDED by chassis/studies/battery-packing.md: two layers of four 33 x 140 cells on
# their sides, axes along X. The envelope and the mass are that study's own
# output copied back here, and it checks them with stale() when it runs.
#
# The model carried a 140 x 132 x 36 box at 2.4 kg until 2026-09-18. That was
# v2's FOUR-cell envelope with an eight-cell label on it: 0.5 mm too narrow
# for four across and 33 mm too short for a second layer.
#
# X_REAR is not the station the study reports at. It swept candidates and
# printed at -230; the pack was then moved forward to -218 because its
# Z band runs through the rear ToF sensor's body, and
# deck1-packing.py checks that it stops short of it. That move is the
# adopted position, so it is the one modelled.
#
# The tray is split out because its mass sits ON the deck while the cells sit
# a layer and a half above it. One uniform box would put the whole pack at
# the box's middle, and the study once put it at the cells' height, which
# charged the tray's own weight to the cells.
PACK_L       = 140.0    # cell length - the pack's X extent
PACK_W       = 132.5    # 4 x 33.125 measured pitch, interconnect tab included
PACK_H       = 69.0     # 3 mm tray floor + two layers of 33 mm cell
PACK_X_REAR  = -218.0
PACK_KG      = 2.82     # 8 measured cells at 0.300 + busbars, tray and wiring
PACK_TRAY_T  = 3.0      # tray floor under the cells
PACK_TRAY_KG = 0.20     # of the 2.82, and it is ASSUMED - no tray is designed

# ------------------------------------------------------ the ZLAC8015D driver
# MEASURED from chassis/parts/vendor/driver-zlac8015d.step on 2026-09-18, not
# typed from a datasheet. The BODY is 150 x 97 x 31. Four terminals, each
# 10.6 x 19.2 x 11.75, stand 13.30 mm off one of its 150 x 31 faces and span
# 43.5 mm of the length between them.
#
# Until that measurement the model reserved the body alone, and that is the
# whole clearance story: the driver stands on its narrow side on the deck
# top and the skirt closes over it, and the real 110.30 leaves a few mm the
# body alone did not - before any cable bend radius. base-lid.py prints
# how many. It fits. It is not a clearance.
#
# DRV_CONN is reserved across the WHOLE face rather than at the terminals'
# own 43.5 mm, because which way the driver faces and where its cables run
# are not decided. It is a space reservation, not the shape of the part.
#
# Two bodies, not one, for the same reason the battery pack is two: the 0.4 kg
# is in the body and the terminals are hollow, so a single 110.30 box would
# put the driver's mass 6.65 mm too high.
DRV_L        = 150.0    # along X
DRV_W        = 31.0     # along Y - the narrow side it stands on
DRV_H        = 97.0     # the body alone
DRV_CONN     = 13.30    # the terminals, past one 150 x 31 face
DRV_X        = 130.0    # its origin on deck 1
DRV_Y        = 60.0

# ------------------------------------------------ the electronics on deck 1
# Down from the tower on 2026-09-23, to where chassis/studies/deck1-packing.py
# placed them. The PC is the owned SER5 Pro and its mass is recorded: 125 x
# 110 x 40 on 2.5 mm feet, 455 g, the vendor file's size. The shelf over it
# and the power block are RESERVED boxes at ASSUMED masses - nothing in either
# is selected, and the power block's box is the wrong shape for its parts
# (power-block.md). The PC and the power block stand on trays, and the PC's
# shelf holds it down; the heights are the hold-downs', below (ADR-0026).
PC_X0, PC_X1 = 105.5, 230.5
PC_Y0, PC_Y1 = -166.5, -56.5
PC_H     = 42.5         # on its feet
PC_KG    = 0.455
SHELF_Z1 = 240.0        # hub, ESP32, IMU, USB-CAN, cabling, from the shelf plate up
SHELF_KG = 0.77
SHELF_MOUNT_KG = 0.20   # of SHELF_KG: its brackets and plate, now drawn
POWER_X0, POWER_X1 = 105.0, 228.0
POWER_Y0, POWER_Y1 = 95.0, 200.0
POWER_H  = 70.0         # from its tray
POWER_KG = 0.90
POWER_MOUNT_KG = 0.150  # of POWER_KG: plate, standoffs and wiring, power-block.py

# ------------------------------------------------------ deck 1's hold-downs
# ADR-0026. Every item on deck 1 is held by 6061 parts screwed into the deck's
# own M4 thread, as the skirt's feet are, and each screw's length is chosen so
# it fills the deck's 6 mm and stops at its underside. Screws are ISO 4762 on
# an M4 washer; lengths past 50 are DIN 912's, ASSUMED stocked. Spacers and
# posts are 6061 tube, the sleeves' size, cut to length.
HOLD_M = "M4"
HOLD_T = 3.0            # 6061 plate: the trays, the shelf plate, the pack's bars
HOLD_PAD_MIN = 1.0      # thinnest printed pad over an item, sized at assembly


def held_face(length):
    """The face a HOLD_M screw `length` long stands on, on its washer, when
    its tip is at deck 1's underside."""
    return DECK_Z + length - ISO_METRIC[HOLD_M]["washer_t"]


# The front casters' stem nuts stand a washer, a nut and two threads off the
# deck's top, the room fixings.probes() takes; the PC's tray and the power
# block's clear it by HOLD_OVER_NUT.
_STEM = ISO_METRIC[CASTER_BOLT_M]
STEM_NUT_TOP = DECK_Z + DECK_T + _STEM["washer_t"] + _STEM["nut_m"] \
    + 2 * _STEM["pitch"]
HOLD_OVER_NUT = 1.0

# The pack: a printed tray with lips round the cells, and two 6061 bars
# across the top on printed pads, each end screwed down through a post.
PACK_LIP_T, PACK_LIP_H = 3.0, 10.0  # the lips, and their height over the floor
PACK_FIT = 0.5                      # cells to lips, each side
PACK_BAR_W = 20.0
# Each bar's centre, in from the pack's rear end. The front one stops short
# of the spine's rear ears, whose bolts deck 1 is countersunk for, the rear
# one's posts clear the rear casters' bosses, and the two stand either side
# of the cells' middle.
PACK_BAR_X = (PACK_X_REAR + 55.0, PACK_X_REAR + 88.0)
PACK_SCREW_L = 80.0
PACK_BAR_Z1 = held_face(PACK_SCREW_L)
PACK_POST_Y = (PACK_W / 2 + PACK_FIT + PACK_LIP_T + 1.0    # a web to the lip
               + SLEEVE_OD_OVER_D * ISO_METRIC[HOLD_M]["d"] / 2)
assert PACK_BAR_Z1 - HOLD_T - (DECK_Z + DECK_T + PACK_H) >= HOLD_PAD_MIN

# The power block: a tray on four spacers, each screwed through into deck 1
# by a countersunk screw flush in the tray, since the block stands on it. An
# M4 ISO 10642 head's top sits flush in its countersink (fixings.sink()).
POWER_POSTS = ((135.0, 103.0), (135.0, 192.0), (190.0, 103.0), (190.0, 192.0))
POWER_SCREW_L = 30.0
POWER_Z0 = DECK_Z + POWER_SCREW_L
assert POWER_Z0 - HOLD_T >= STEM_NUT_TOP + HOLD_OVER_NUT

# The PC: a tray on four spacers, the PC on it inside a printed frame, and
# the shelf plate over it on four more, pressing printed pads onto its top.
# One long screw at each post clamps the plate, the tray and both spacers.
PC_POSTS = ((110.0, -48.0), (175.0, -48.0), (110.0, -176.0), (182.0, -176.0))
PC_SPACER_L = 18.0      # under the tray
PC_Z0 = DECK_Z + DECK_T + PC_SPACER_L + HOLD_T
assert PC_Z0 - HOLD_T >= STEM_NUT_TOP + HOLD_OVER_NUT
PC_FRAME_T, PC_FRAME_H, PC_FIT = 3.0, 8.0, 0.5
SHELF_SCREW_L = 75.0
SHELF_Z0 = held_face(SHELF_SCREW_L)     # the shelf plate's top
assert SHELF_Z0 - HOLD_T - (PC_Z0 + PC_H) >= HOLD_PAD_MIN

# The driver bolts flat to a machined 6061 upright on its -Y side by its own
# mounting flange: 5 mm, at its 150 x 97 base, holed 4.25 mm in from each
# end and 13.25 and 78.75 mm from the terminal face - measured from its STEP
# and its drawing. The hole at the front end, 78.75 down, is 2.8 mm under a
# connector, where no key reaches, so it takes no screw. The upright has a
# foot to the rear, clear of the LiDAR pedestal, screwed into deck 1.
DRV_FLANGE_T = 5.0
DRV_HOLE_IN = 4.25
DRV_HOLE_DOWN = (13.25, 78.75)
DRV_HOLE_BLOCKED = (+1, 78.75)      # (end, +1 the front one; down)
# Above its bottom 5 mm the housing stops 8.5 mm short of each end of the
# flange, so the holes stand on an open ledge that the screws and their key
# come down onto. Connectors stand on the ledges: one at each end, and one
# over the front end's lower hole. Each is (in from the end, down from the
# terminal face, up from the flange's face), as three ranges. Measured from
# the STEP on 2026-09-29.
DRV_LEDGE = 8.5
DRV_BASE_RAIL = 5.0
DRV_END_CONN = ((0.6, 19.0), (41.1, 66.5), (6.2, 21.4))    # on both ends
DRV_HOLE_CONN = ((1.0, 17.2), (72.6, 81.1), (2.8, 13.9))   # the front end
DRV_WEB_T = 5.0
DRV_WEB_OVER = 7.0                  # the web above its top hole
DRV_FOOT_L, DRV_FOOT_W, DRV_FOOT_T = 50.0, 14.0, 6.0
DRV_FOOT_BOLT_X = (10.0, 40.0)      # from the driver's rear end

# Deck 2 and the mast shroud (ADR-0027). The shroud stands on the base plug's
# flange on four foot tabs beside its side windows, each screwed through a
# 6061 sleeve into the flange's own thread, as the skirt's feet are into
# deck 1. Deck 2 is screwed down onto the shroud's top into M3 heat-set
# inserts in the shroud's four inner corners, each head in a counterbore so
# it stands below deck 2's top, where the mast cover's segments rest.
SHROUD_BOLT_M = SKIRT_BOLT_M
SHROUD_FOOT = 14.0                  # each tab, square
SHROUD_FOOT_T = SKIRT_FLANGE_T
SHROUD_FOOT_X = 25.0                # beside the side windows
SHROUD_FEET = tuple((sx * SHROUD_FOOT_X, sy * (SHROUD_W + SHROUD_FOOT) / 2)
                    for sx in (1, -1) for sy in (1, -1))
assert SHROUD_FOOT_X - SHROUD_FOOT / 2 > SHROUD_WIN_W / 2
DECK2_SCREW_M = "M3"
DECK2_SCREW_AT = 27.0               # +-X, +-Y
DECK2_SCREW_L = 10.0                # ISO 7380 button head, on its washer
DECK2_CB_D, DECK2_CB = 8.0, 4.0     # each head's counterbore, and its depth
assert (DECK2_CB >= ISO_METRIC[DECK2_SCREW_M]["washer_t"]
        + BUTTON[DECK2_SCREW_M]["head_k"])
# What slides down over the column clears it by a millimetre a side, past the
# flanges of the mast cover's rivnuts: deck 2's hole and the shroud's bore.
COL_PASS = COL_SIDE + 2.0
assert (COL_PASS - COL_SIDE) / 2 > RIVNUT[MAST_COVER_SCREW_M]["flange_t"]

# Its ELECTRICAL rating is NOT here, it is in chassis/vendor_specs.py. This
# file is hashed whole by paths.value_hash, so every addition to it marks
# every FreeCAD recording stale and asks for a rebuild that rewrites tracked
# .FCStd binaries. That price is worth paying for a number the CAD reads and
# is pure cost for one it does not, so what the CAD reads lives here and
# filed vendor data lives there.

# ------------------------------------------------- the drive requirement
# What the drivetrain has to deliver, used by drive-check.py. These three are
# OUTPUTS of build-layout-v2.py, copied back here so the drive check and
# every study can run without FreeCAD. build-layout-v2.py calls stale() on
# them at the end of its own run - see the bottom of this file - so a geometry
# change cannot leave them behind quietly.
ROBOT_KG     = 28.58    # modelled mass, its fasteners included
CG_MM        = 245.32   # modelled CG height, build-layout-v2.py
CG_X_MM      = 15.50    # modelled CG, fore/aft of the drive axle

# The PACKED robot: the model weighed by print-plan.py's printing plan, with
# whatever deck1-packing.py still proposes to move. Since the mast migration
# on 2026-09-23 it proposes nothing - the model carries the battery and the
# electronics itself - so these differ from the three above only by that
# plan's weighing, within a gram and a hundredth of a millimetre. Outputs of
# print-plan.py, which checks them; deck-load.py checks PACKED_MARGIN.
PACKED_KG    = 28.59
PACKED_CG_MM = 245.33
PACKED_CG_X  = 15.50
PACKED_MARGIN = 155.50  # worst all-heading support margin, deck-load.py
ARM_ALLOW_KG = 5.0      # the brief's allowance for a future robot arm
ROLL_MU      = 0.18     # rubber on low-pile office carpet
TARGET_MS    = 0.8      # the brief's cruise speed

# The mast foot's design moment, an OUTPUT of chassis/studies/deck-load.py copied
# back here so the studies can check against it. A push at head height is
# bounded while the robot is free to tip, but the bound is a RANGE: the support
# polygon is not a circle and a caster trails whichever way it last rolled, so
# the robot goes over at MAST_TIP_N in its least stable heading and resists up
# to MAST_TIP_MAX_N in its most stable one. Stability uses the first; structure
# has to survive the second. The x2 is for a shove rather than a steady lean
# and IS an assumption. A restraint that stops the tip is the restrained shove
# below, not a larger design case (ADR-0018).
SHOVE_FACTOR   = 2.0    # ASSUMED: a shove rather than a lean, deck-load.py
MAST_TIP_N     = 36.3   # least stable heading: the robot tips here first
MAST_TIP_MAX_N = 70.6   # most stable heading: the most it can be pushed
MAST_DESIGN_NM = 150.3  # at the foot, that larger push x2
# The restrained shove, from chassis/studies/restrained-push.py: a 75 kg adult on
# shoes at mu 0.7, pushing a robot that CANNOT tip - against a wall with a
# stop behind a caster too tall for its wheel to climb, or with its base
# pinned down (ADR-0019). The structure is to hold it without yield
# (ADR-0018). Several scripts check against it, so it lives here.
SHOVE_N        = 515.0  # restrained-push.py asserts this still matches
# The hand at the head's centre, down to the mast foot's seat on deck 1.
SHOVE_LEVER_M  = (HEAD_Z - (DECK_Z + DECK_T)) / 1000.0
SHOVE_NM       = SHOVE_N * SHOVE_LEVER_M
ACCEL_MS2    = 0.5      # comfortable indoor acceleration

# The cap on COMMANDED acceleration, an output of caster-stability.py:
# what keeps the demanded tip angle 1.5x inside the angle four casters actually
# have. It is a controller limit, not one physics provides - the motors can
# deliver about seven times it. deck-load.py typed its own copy of this until
# 2026-09-18, by which point the copy said 2.75 and the audit said 2.70.
ACCEL_CAP_MS2 = 2.71
STEP_MM      = 20.0     # cable protectors - the obstacle that actually exists

# The most any one of the skirt's foot bolts pulls, under the shove on a
# 100 mm hand, from build/fea-skirt-v2.py, which runs only when named.
# skirt-fixing.py sizes the bolt to it.
SKIRT_BOLT_PULL_N = 824.7

# ------------------------------------------------- keeping the copies honest
# Everything from ROBOT_KG down is an OUTPUT of another script, kept here so a
# study can run without FreeCAD and without importing four other studies. A
# copy goes stale the moment the geometry moves, and on 2026-09-18 four files
# were still carrying 26.8 kg / 277.0 mm - two generations behind - because
# nothing ever compared them.
#
# So the script that COMPUTES each value calls stale() on it and prints what
# comes back. It WARNS rather than raising: a real geometry change invalidates
# every one of these at once, and a script that refuses to run cannot tell you
# what to put here instead. The warning carries the new value, so updating this
# file is copying a number rather than hunting for it.
#
# Which values those are, and what each is measured in. This was a comment
# until 2026-09-18 and it had already rotted: it listed ten values and named
# four scripts, while caster-stability.py had been copying back ACCEL_CAP_MS2
# and battery-packing.py the four PACK_* for weeks. A comment cannot be
# checked, so this is data now - stale() refuses a name that is not in it, and
# checks/check-shared-figures.py holds the cross-cutting documents to it.
#
# The unit is here because these are the figures the documents quote, and a
# figure without its unit cannot be found in prose. SHOVE_N is deliberately
# absent: restrained-push.py ASSERTS it rather than copying it back, because
# it is derived from that study's own constants and cannot go stale from a
# geometry change.
COPIED = {
    "ROBOT_KG": "kg",          # build-layout-v2.py
    "CG_MM": "mm",
    "CG_X_MM": "mm",
    "PACKED_KG": "kg",         # print-plan.py
    "PACKED_CG_MM": "mm",
    "PACKED_CG_X": "mm",
    "PACKED_MARGIN": "mm",     # deck-load.py
    "MAST_TIP_N": "N",
    "MAST_TIP_MAX_N": "N",
    "MAST_DESIGN_NM": "N.m",
    "ACCEL_CAP_MS2": "m/s2",   # caster-stability.py
    "PACK_L": "mm",            # battery-packing.py
    "PACK_W": "mm",
    "PACK_H": "mm",
    "PACK_KG": "kg",
    "SKIRT_BOLT_PULL_N": "N",  # fea-skirt-v2.py
}


def stale(*checks):
    """Which copied-back values no longer match what the caller just computed.

    Each check is (name, computed value, tolerance), and the tolerance is
    HALF the stored value's last digit - 0.005 where it is written to two
    places, 0.05 where it is written to one. That is the tolerance that makes
    the check mean "the stored number is still the right rounding of the
    computed one". A full step is too loose by exactly the amount that matters:
    159.2 against a computed 159.103 passes at 0.1 and is still the wrong
    digit. Returns the lines to print, empty when every copy is good.
    """
    out = []
    for name, value, tol in checks:
        # Not in COPIED means the registry has rotted again, which is exactly
        # how it got out of date while it was a comment.
        assert name in COPIED, "%s is copied back but not in COPIED" % name
        have = globals()[name]          # KeyError on a typo, deliberately
        if abs(value - have) > tol:
            out.append("  !! params.%s is %s - UPDATE IT to %.4f"
                       % (name, have, value))
    return out


# Material properties, for the checks the part scripts print.
# 6061-T6 was not chosen over mild steel yet - both are reported.
MATERIALS = {"6061-T6 aluminium": dict(yield_mpa=276.0, e_mpa=69000.0,
                                       density=2.70),
             "mild steel S275":   dict(yield_mpa=275.0, e_mpa=200000.0,
                                       density=7.85)}
