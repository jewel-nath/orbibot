"""Geometry shared between the chassis layout and the individual parts.

v3's part modules in build/v3/ import this, and so does every study; v1's
and v2's builds read frozen copies in build/v1/ and build/v2/frozen/. One
home is why the dropout slot cannot be 12mm in one file and 18 in the other.

That is not hypothetical. The layout carried an 18mm slot against a 12mm
axle flat until 2026-09-10 - a slot the axle would simply have spun in,
reacting no torque at all. The numbers below are the single place they live.

Frame: X forward, Y left, Z up. Origin on the floor, on the mast's axis; the
drive axle stands at AXLE_X.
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
# How much deeper than the insert its pocket is, so the melt has somewhere
# to go. ASSUMED, as the inserts are.
INSERT_MELT = 1.0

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
# The drawing's tolerances on them, plus or minus: a delivered motor is
# measured before deck 1 is cut (docs/validation-plan.md).
TYRE_D_TOL  = 2.0       # vendor drawing, 173 +-2
TYRE_W_TOL  = 1.0       # vendor drawing, 44 +-1
TRACK       = 380.0     # tyre centrelines
MOTOR_KG    = 3.75      # each, from the drawing
# The motor's outboard end cover, which turns with the tyre: MOTOR_CAP_L past
# the tyre's outboard face (vendor drawing, 118.2 overall), and from the
# vendor STEP a flange of MOTOR_CAP_FLANGE_R for MOTOR_CAP_FLANGE_L, stepping
# down to a cone from MOTOR_CAP_CONE_R[0] to [1] at the end face. The cone's
# line is run on over the end face's round, so the drawn cover is a touch
# larger than the real one, never smaller. Its mass is in MOTOR_KG.
MOTOR_CAP_L        = 12.6           # vendor drawing
MOTOR_CAP_FLANGE_R = 68.5           # vendor STEP
MOTOR_CAP_FLANGE_L = 2.0            # vendor STEP
MOTOR_CAP_CONE_R   = (55.5, 48.5)   # vendor STEP


def motor_cap_profile():
    """The outboard end cover's half section, as (distance past the tyre's
    outboard face, radius) round its outline from the axis and back."""
    return ((0.0, 0.0), (0.0, MOTOR_CAP_FLANGE_R),
            (MOTOR_CAP_FLANGE_L, MOTOR_CAP_FLANGE_R),
            (MOTOR_CAP_FLANGE_L, MOTOR_CAP_CONE_R[0]),
            (MOTOR_CAP_L, MOTOR_CAP_CONE_R[1]), (MOTOR_CAP_L, 0.0))


# The motor's inboard end, which also turns with the tyre, from the vendor
# STEP: a flange of MOTOR_IN_FLANGE_R for MOTOR_IN_FLANGE_L past the tyre's
# inboard face, a cone from MOTOR_IN_CONE_R[0] to [1] out to MOTOR_IN_CONE_L,
# then the bearing boss from MOTOR_IN_BOSS_R[0] to [1], ending at CAN_POKE
# (18.6 on the STEP). Each line is drawn a touch outside the STEP's, never
# inside it. Its mass is in MOTOR_KG.
MOTOR_IN_FLANGE_R = 68.5            # vendor STEP
MOTOR_IN_FLANGE_L = 2.0             # vendor STEP
MOTOR_IN_CONE_R   = (55.5, 48.5)    # vendor STEP
MOTOR_IN_CONE_L   = 14.4            # vendor STEP
MOTOR_IN_BOSS_R   = (25.0, 18.0)    # vendor STEP


def motor_inboard_profile():
    """The motor's inboard end's half section, as (distance past the tyre's
    inboard face, radius) round its outline from the axis and back."""
    return ((0.0, 0.0), (0.0, MOTOR_IN_FLANGE_R),
            (MOTOR_IN_FLANGE_L, MOTOR_IN_FLANGE_R),
            (MOTOR_IN_FLANGE_L, MOTOR_IN_CONE_R[0]),
            (MOTOR_IN_CONE_L, MOTOR_IN_CONE_R[1]),
            (MOTOR_IN_CONE_L, MOTOR_IN_BOSS_R[0]),
            (CAN_POKE, MOTOR_IN_BOSS_R[1]), (CAN_POKE, 0.0))


def motor_inboard_r(d):
    """The inboard end's radius at `d` past the tyre's inboard face, the
    larger one at a step; 0 beyond its end."""
    pts = motor_inboard_profile()[1:-1]
    best = 0.0
    for (d0, r0), (d1, r1) in zip(pts, pts[1:]):
        if d0 <= d <= d1:
            if d1 == d0:
                r = max(r0, r1)
            else:
                r = r0 + (r1 - r0) * (d - d0) / (d1 - d0)
            best = max(best, r)
    return best
# THE DRIVE AXLE'S STATION. X 0 is the mast's axis: the decks, the column,
# the base plug and the payload are placed from it. The drive wheels, their
# dropouts, tabs and tie brackets, the spine's bar between the dropouts and
# deck 1's wells are placed from AXLE_X: 180 mm behind the mast, at the rear
# (ADR-0030), on the T-shaped spine (ADR-0031).
AXLE_X      = -180.0

# ------------------------------------------------------------- the axle end
# From the vendor drawing, 2026-09-10, and its STEP. A single shaft, which
# the dropout's slot takes on its flats.
AXLE_THREAD_D = 16.0    # M16 x 1.5
AXLE_FLAT     = 12.0    # ACROSS FLATS - this is what reacts the torque
AXLE_LEN      = 43.0    # the shaft past the collar's face, to its end
CAN_POKE      = 19.0    # the motor's inboard end, past the tyre's inboard face
# What the STEP draws on the shaft: the 25 mm collar it stands out of, at the
# inboard end's face; a plain 17 mm spigot 3 mm past it, where the flats
# start; and the nut it ships with, on a washer keyed to the flats.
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
# The tyre's centre plane to the plate's mid-plane, where its top edge bears
# in the cross-bar's notches: the lever of the tyre's force on the plate and
# the tab joint. BRK_OFF stays the axle's own lever at the plate's face.
BRK_ARM     = BRK_OFF + BRK_T / 2.0
BRK_W       = 120.0     # plate width, along X: the strike of reversing
                        # over a step (ADR-0031)
BRK_Z0      = 56.5      # plate bottom = AXLE_Z - 30
SLOT_ADJUST = 10.0      # vertical travel of the axle in its slot: +/-5 mm,
                        # which keeps the rear edge at X -280 (ADR-0031)
SLOT_FIT    = 0.15      # clearance per side, so the flats still bear
# The slot's ends are half circles of its own width. The thread's round
# stands past the flats, so each end's centre is where the flats' corners
# just meet it at the end of travel: this far from the axle's middle.
SLOT_END_C  = (SLOT_ADJUST / 2.0
               + math.sqrt((AXLE_THREAD_D / 2.0) ** 2 - (AXLE_FLAT / 2.0) ** 2)
               - math.sqrt(((AXLE_FLAT + 2 * SLOT_FIT) / 2.0) ** 2
                           - (AXLE_FLAT / 2.0) ** 2))
# Where the axle can be set in its slot, as (name, how far above AXLE_Z):
# the build holds the wheels' gaps at each and the rear guards to all three.
SLOT_SETTINGS = (("top", SLOT_ADJUST / 2.0), ("middle", 0.0),
                 ("bottom", -SLOT_ADJUST / 2.0))

# ------------------------------------------------------------- the spine
DECK_Z      = 130.0     # deck 1 underside - the casters hang from it
# THE T-SPINE (ADR-0031): one laser-cut 6 mm 6061 plate under deck 1. A pad
# under the base plug takes the mast's four bolts; a stem SPINE_STEM_W wide
# runs back from it to a cross-bar centred on the drive axle, which carries
# the dropouts' tabs, their tie brackets and its own deck bolts. The bar is
# SPINE_W along X, as v2's whole spine was, and reaches the dropouts across
# Y. The stem's width is the review's plate model's: narrower, the plate
# twists between the plug and the axle under a side shove. The v3.9 FEA sets
# the final size.
SPINE_W     = 120.0     # the cross-bar, along X
SPINE_STEM_W = 200.0    # the pad and the stem, across Y
SPINE_T     = BRK_T
SPINE_Z0    = DECK_Z - BRK_T    # the spine sits UNDER deck 1, not in it
TAB_W       = 20.0      # dropout tabs through the spine, along X
TAB_N       = 2         # tabs per dropout
TAB_FIT     = 0.15      # per side, a tab in its notch: both laser-cut
MAST_FOOT   = 120.0     # the base plug's flange, square, on deck 1
SPINE_PAD_X1 = MAST_FOOT / 2.0     # the T-spine pad's front edge
MAST_BOLT   = 45.0      # its bolt pattern, +/-MAST_BOLT in both X and Y
MAST_BOLT_M = "M6"      # through deck 1 and the spine, to a nut
# The four bolts that hold deck 1 to the cross-bar, one near each of its
# corners, on through the tie brackets under it: 12 mm in from the bar's X
# edges and 25 mm in from its Y ends.
SPINE_BOLT_M = "M6"
SPINE_BOLT_X = SPINE_W / 2 - 12.0
SPINE_BOLT_Y = (TRACK / 2.0 - BRK_OFF) - 25.0
# The stem's own bolts down through deck 1 to nuts under the stem: a pair
# across the stem midway between the pad and the cross-bar, and a pair
# across the pad beside the plug's flange, each SPINE_STEM_BOLT_IN in from
# the stem's side. Socket heads on washers, as the deck bolts': nothing on
# deck 1 stands over them, and the build checks each head's room.
SPINE_STEM_BOLT_M = "M6"
SPINE_STEM_BOLT_X = ((AXLE_X + SPINE_W / 2 - SPINE_PAD_X1) / 2.0, 0.0)
SPINE_STEM_BOLT_IN = 15.0
SPINE_STEM_BOLT_HEAD = "socket"
# The plate's re-entrant corners, where the stem meets the cross-bar, are
# rounded, as a cut plate's are.
SPINE_ROOT_R = 20.0

# ------------------------------------------------- the dropout tie bracket
# The dropouts' tabs pass up through the cross-bar's notches, and a slip fit
# carries shear and nothing else: a side push at the head, or lifting the
# robot by its mast, would lift a dropout off the bar. One stock 6061 angle
# per dropout holds it down, in the open space under the bar: the two deck
# bolts on that side run on through its horizontal leg to their nuts, and
# its vertical leg bolts to the dropout plate. See
# chassis/studies/caster-dropout-fixing.md.
#
# Its 40 mm legs are set by bolt edge distance and by what is stock; its
# 6 mm thickness by the stop at one tyre at a wall behind (ADR-0035).
TIE_LEG     = 40.0      # 40 x 40 angle, both legs from the heel
TIE_T       = 6.0       # a 40 x 40 x 6 angle: its upright leg holds a
                        # stop at one tyre at a wall behind (ADR-0035)
# Under each tie bolt's head the upright leg is spot-faced down to this, so
# the bolt keeps the grip, length and tip it has through a 5 mm leg: an
# M6 x 20 fills its nut and its tip keeps WHEEL_GAP_MIN off the motor's
# inboard end, which no stock length does through the whole 6 mm.
TIE_SEAT_T  = 5.0
TIE_LEN     = 120.0     # along X - long enough to reach both deck bolts
TIE_BOLT_X  = SPINE_BOLT_X - 20.0   # into the dropout plate, clear of the
                        # slot and 20 mm inboard of the deck bolts, so a
                        # socket reaches each deck bolt's nut from below
                        # past the tie bolt's head
TIE_BOLT_Z  = SPINE_Z0 - TIE_LEG / 2     # mid-height of the vertical leg
TIE_BOLT_M  = "M6"      # those two, through the leg and the plate
# Each tie bolt's spot-face (TIE_SEAT_T), a millimetre wider than its washer.
TIE_SEAT_R  = ISO_METRIC[TIE_BOLT_M]["washer_od"] / 2.0 + 0.5
# The upright leg is notched up from its foot round the axle's nut, a half
# circle this far clear of the nut's corners at the slot's top setting.
TIE_NOTCH_ROOM = 1.0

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
# and which does not exist yet. On v2 no top plate mounted on deck 1 inside
# the turning and passage targets with its wheels clear of the bumper; with
# the 800 mm turning target gone, base-envelope.py finds stations where one
# does (chassis/studies/base-envelope.md). Everything stem-specific below is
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

# THE PIVOT STATIONS. Every script that places, counts or stands on a caster
# reads CASTER_PAIRS or CASTERS; the front pair is also CASTER_F and
# CASTER_YF. There is no rear pair: the drive axle carries the rear
# (ADR-0030).
# PROVISIONAL: ADR-0030 keeps v2's front pair. At v3's CG the backward tip
# over the drive axle governs every station base-envelope.py tries, so its
# search no longer singles this one out; it ranks the others on the casters'
# own edges (chassis/studies/base-envelope.md). It stands or falls with the
# stem caster.
CASTER_F     = 215.0    # front pivot, X
CASTER_YF    = 170.0    # front pivots, +- from the centreline
# Each mirrored pair as (name, pivot X, pivot Y on the left), front first.
CASTER_PAIRS = (("F", CASTER_F, CASTER_YF),)
# Every pivot as (X, Y): within a pair the right one, -Y, first.
CASTERS = tuple((x, sy * y) for _name, x, y in CASTER_PAIRS for sy in (-1, 1))

# THE SUPPORT, built from the caster pivots and the drive axle. A caster's
# wheel meets the floor CASTER_TRAIL behind its pivot, opposite the way it
# last rolled; the drive tyres meet it on the axle line and do not swivel.
# Every layout here is mirrored left to right.
DRIVE_CONTACTS = ((AXLE_X, -TRACK / 2.0), (AXLE_X, TRACK / 2.0))


def support(headings=0.0):
    """The floor contacts, the drive tyres' first and then every caster's in
    CASTERS' order. `headings` is the way the casters last rolled, radians
    from +X: one for all of them, or one each in CASTERS' order."""
    if isinstance(headings, (int, float)):
        headings = [headings] * len(CASTERS)
    return list(DRIVE_CONTACTS) + [
        (x - CASTER_TRAIL * math.cos(h), y - CASTER_TRAIL * math.sin(h))
        for (x, y), h in zip(CASTERS, headings)]


def support_polygon(points):
    """The convex hull of floor contacts, counter-clockwise."""
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    points = sorted(set(points))
    halves = []
    for seq in (points, list(reversed(points))):
        half = []
        for p in seq:
            while len(half) >= 2 and cross(half[-2], half[-1], p) <= 0:
                half.pop()
            half.append(p)
        halves.append(half[:-1])
    return halves[0] + halves[1]


def support_margin(points, at):
    """How far the point `at`, (X, Y), stands inside the support of
    `points`, in plan: its least distance to an edge, negative outside."""
    polygon = support_polygon(points)
    return min(((b[0] - a[0]) * (at[1] - a[1]) - (b[1] - a[1]) * (at[0] - a[0]))
               / math.dist(a, b)
               for a, b in zip(polygon, polygon[1:] + polygon[:1]))


# The support's ends with every caster trailing toward the middle: the edge
# the robot tips back over, its casters' wheels having last rolled backward,
# and the one it tips forward over, having last rolled forward.
REAR_SUPPORT_X = min(x for x, _y in support(math.pi))
FRONT_SUPPORT_X = max(x for x, _y in support(0.0))

# ------------------------------------------------ the base outline and skirt
# The shape everything on deck 1 lives inside, and the wall that closes it.
# Every script reads it from here, through corners(), half_width() and
# outline_area() where it needs the rounded shape, never from a copy.
#
# 580 x 500: 04B's R150 corners in front, and R50 at the rear, round the
# drive wheels (ADR-0030). The turning circle is about the middle of the drive
# axle, and the rear corners set it (chassis/studies/base-envelope.md).
#
# The skirt is a WALL, open top and bottom: the casters swivel below it and
# a swivelling wheel reaches past deck 1's edge, so wrapping them was never
# possible. 4 mm of PETG (ADR-0021), and it does not fit the print bed in one
# piece. At 3 mm the wall yielded across its
# layers, spanning from its foot to the lid, under the shove on a 100 mm
# hand (fea-skirt-v2.py).
# Deck 1 is 6061-T6 sheet (ADR-0004), 6 mm thick (ADR-0017): every fore-aft
# couple reaches the floor through it and its casters, and 3 mm fell short. The
# model draws it at that thickness: what the layout stands on is what a bolt
# bears on and what conducts, so one figure serves all three.
DECK_T      = 6.0
BASE_XR     = -280.0    # rear edge, 100 mm behind the drive axle (ADR-0030)
BASE_XF     = 300.0     # front edge
BASE_Y      = 250.0     # half width
# The corner radii, deck 1 and skirt alike: 04B's R150 in front, and R50 at
# the rear, tight enough to keep each tyre 10 mm inside the outline
# (ADR-0030).
CORNER_RF   = 150.0
CORNER_RR   = 50.0
SKIRT_T     = 4.0       # printed wall
# The foot flange and the lid's seat reach this far in from the outer face
# whatever the wall is, so a thicker wall takes their width and moves nothing
# inside: the LiDAR pedestal and deck 1's contents were placed against an
# 18 mm band.
SKIRT_LAND  = 18.0
SKIRT_Z0    = DECK_Z + DECK_T   # sits on deck 1's top face
SKIRT_Z1    = 250.0     # stops at deck 2 - the waist is the GAP above it


def corners(inset=0.0):
    """The outline's corner arcs as (centre X, centre Y, radius), `inset` mm
    inside its outer face (negative: outside it), counter-clockwise from the
    front left: FL, BL, BR, FR. Inset as far as a corner's radius or more,
    that corner is square: radius 0, its centre the corner itself."""
    rf, rr = max(CORNER_RF, inset), max(CORNER_RR, inset)
    yf, yr = BASE_Y - rf, BASE_Y - rr
    xf, xr = BASE_XF - rf, BASE_XR + rr
    return ((xf, yf, rf - inset), (xr, yr, rr - inset),
            (xr, -yr, rr - inset), (xf, -yf, rf - inset))


def half_width(x, inset=0.0):
    """The outline's half width at station `x`, `inset` mm inside its outer
    face; None past its ends."""
    if not BASE_XR + inset <= x <= BASE_XF - inset:
        return None
    if x < BASE_XR + CORNER_RR:
        dx, flat, r = (BASE_XR + CORNER_RR) - x, BASE_Y - CORNER_RR, CORNER_RR
    elif x > BASE_XF - CORNER_RF:
        dx, flat, r = x - (BASE_XF - CORNER_RF), BASE_Y - CORNER_RF, CORNER_RF
    else:
        return BASE_Y - inset
    return flat + math.sqrt((r - inset) ** 2 - dx ** 2)


def outline_area(inset=0.0):
    """The area inside the outline, `inset` mm in from its outer face."""
    return ((BASE_XF - BASE_XR - 2 * inset) * 2 * (BASE_Y - inset)
            - sum((1 - math.pi / 4) * r ** 2 for _x, _y, r in corners(inset)))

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

# THE WHEEL WELLS. Deck 1 is cut back to WELL_Y over AXLE_X +- WELL_X, from
# its side edge in, so each drive tyre and its motor can pass up through it:
# the tyre's top stands above the deck, so the deck can neither be there nor
# bridge over it, and each well is open to the side. The skirt's foot flange
# runs on over each well with no deck under it; build-layout-v3.py measures
# how much of each panel's foot has deck under it.
# Each well's length is the tyre's section in deck 1's underside at the top
# of the axle's slot, grown so the tyre clears the deck's edge by WELL_GAP
# measured round the tyre, not in plan: the closest approach is the deck's
# lower edge, at its depth below the tyre's top. Its inner edge stands
# WELL_GAP inboard of the plane of the motor's inboard end's face, CAN_POKE
# past the tyre. The end rises through the deck, but only its narrow bearing
# boss reaches that plane, so the end itself stands farther off deck 1;
# build-layout-v3.py prints how far.
WELL_GAP    = 4.0       # true 3D gap from the tyre to deck 1, and from the
                        # well's inner edge to the inboard end's face plane
WELL_X      = math.sqrt((TYRE_D / 2.0 + WELL_GAP) ** 2
                        - (DECK_Z - (AXLE_Z + SLOT_ADJUST / 2.0)) ** 2)
                        # half-length of the cut along X, from AXLE_X
WELL_Y      = TRACK / 2.0 - TYRE_W / 2.0 - CAN_POKE - WELL_GAP
                        # the deck edge inside a well
WELL_R      = 15.0      # deck 1's radius at each well's inner corner


def fall_plane(axle_z=AXLE_Z, r=TYRE_D / 2.0):
    """The floor, in the body's frame, at the moment the robot tipping back
    over its drive axle lands on deck 1's rear bottom edge: fall-case.py's
    first landing. The tyre rolls, so the axle stays its rolling radius `r`
    above the floor; `axle_z` is where the axle stands in its slot.

    Returns (how far the body has turned, radians; where the floor touches
    the tyre, (x, z)). The floor runs from there through (BASE_XR, DECK_Z),
    and whatever stands on the axle's side of it does not change the fall.
    """
    u, w = BASE_XR - AXLE_X, DECK_Z - axle_z
    turn = math.atan2(u, w) + math.acos(-r / math.hypot(u, w))
    return turn, (AXLE_X - r * math.sin(turn), axle_z - r * math.cos(turn))


def fall_line(axle_z=AXLE_Z, r=TYRE_D / 2.0):
    """fall_plane() in XZ: (deck 1's rear bottom edge, which is on it, and its
    unit normal toward the axle)."""
    _turn, (tx, tz) = fall_plane(axle_z, r)
    ex, ez = BASE_XR, DECK_Z
    length = math.hypot(ex - tx, ez - tz)
    nx, nz = -(ez - tz) / length, (ex - tx) / length
    if (AXLE_X - ex) * nx + (axle_z - ez) * nz < 0:
        nx, nz = -nx, -nz
    return (ex, ez), (nx, nz)


def fall_margin(x, z, axle_z=AXLE_Z, r=TYRE_D / 2.0):
    """How far (x, z) stands on the axle's side of fall_plane(), mm."""
    (ex, ez), (nx, nz) = fall_line(axle_z, r)
    return (x - ex) * nx + (z - ez) * nz


# What stands under deck 1 behind the drive tyres - the rear guards and the
# rear cliff pair's room - is held to the fall plane for a rolling radius
# TYRE_FALL_ALLOW short of TYRE_D / 2, at every slot setting: the drawing's
# 1 mm off the radius, the tyre squashed under the robot and its wear. A
# smaller radius turns the plane in toward the axle. ASSUMED: no squash or
# wear is measured.
TYRE_FALL_ALLOW = 3.0
FALL_R = TYRE_D / 2.0 - TYRE_FALL_ALLOW


# THE REAR GUARDS (ADR-0032). One printed part a side wraps each drive tyre
# where it rises through its well: a block under deck 1's rear strip behind
# the tyre, a block under the well's front edge in front of it, and a wall
# outboard of it joining the two. Each face it guards stands WELL_GAP off the
# swept envelope of what turns beside it, the tyre or the motor's outboard
# cover, at every slot setting, as the wells' edges do; so at deck 1's
# underside the blocks' faces meet the wells' edges. The build holds the
# solids to decisions.WHEEL_GAP_MIN, as it holds the wells.
#
# Behind and in front, the envelope is the tyre's section with the axle at the
# top of its slot, grown by WELL_GAP: above the axle the top of the slot is
# the nearer end, so it governs everywhere the guard is. With the axle lower
# the gap to each block's face is wider and tapers along it; the build prints
# each gap's range at every slot setting.
REAR_GUARD_R      = TYRE_D / 2.0 + WELL_GAP
REAR_GUARD_AXLE_Z = AXLE_Z + SLOT_ADJUST / 2.0
# How far it hangs under deck 1. The block behind the tyre narrows downward
# between the envelope and the fall plane at FALL_R, which it stays inside,
# and at its foot it is held to REAR_GUARD_FOOT_MIN, the skirt's own printed
# wall.
REAR_GUARD_Z0     = DECK_Z - 18.0
REAR_GUARD_FOOT_MIN = SKIRT_T
# Across Y: from the well's inner edge, so it guards the well's whole depth,
# to the skirt wall's inner face, so the wall's top lies under the foot
# flange's whole width. The wall's inner face stands WELL_GAP off the tyre's
# outer face, and is pocketed WELL_GAP round the outboard cover's envelope,
# so beside the tyre the wall is REAR_GUARD_WALL thick. Along X: from deck
# 1's rear edge to as far ahead of the axle as that edge is behind it, so the
# block in front is as long at its top as deck 1's strip behind the well is
# wide.
REAR_GUARD_Y      = (WELL_Y, BASE_Y - SKIRT_T)
REAR_GUARD_WALL_Y = TRACK / 2.0 + TYRE_W / 2.0 + WELL_GAP
REAR_GUARD_WALL   = REAR_GUARD_Y[1] - REAR_GUARD_WALL_Y
REAR_GUARD_X      = (BASE_XR, 2 * AXLE_X - BASE_XR)
# How far inside the base's outline the guard is trimmed, at its back and
# round the rear corner: far enough that a wall behind meets the skirt, the
# lid and deck 1 before it, at every heading and slot setting (ADR-0035).
REAR_GUARD_OUTLINE_IN = 2.0
# The wall's top stands this far under the skirt's foot flange: half
# decisions.WHEEL_GAP_MIN, so no finger passes between them. The foot's run
# over the well bears on it only if it comes DOWN this far; skirt-loads.py's
# 0.3-1.1 mm under a 100 N hand is that run pushed sideways, along the gap.
# No study bounds a load pressing it down: the v3.9 skirt FEA models the
# contact or shows the gap stays open (shell-fixing.py, section 12).
REAR_GUARD_LEDGE_GAP = 2.0
# Held by countersunk screws down through deck 1, flush with its top, into
# INSERT's heat-set inserts in the blocks, two a block, so four a side. The
# guard only locates, so it takes ADR-0015's M3, as deck 2 on the shroud does.
REAR_GUARD_SCREW_M = "M3"

# ISO 10642 hexagon socket countersunk screws, 90 degrees: the head's largest
# diameter and its height, the hex key, and the countersink drilled after
# cutting so that the head's top sits flush. Typical; none selected.
COUNTERSUNK = {"M6": {"head_d": 12.0, "head_k": 3.3, "key": 4.0,
                      "csk_d": 12.6},
               "M4": {"head_d": 8.0, "head_k": 2.3, "key": 2.5,
                      "csk_d": 8.6},
               "M3": {"head_d": 6.0, "head_k": 1.7, "key": 2.0,
                      "csk_d": 6.4},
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
# 580 mm across the P2S's 256 mm bed (ADR-0028), so it is EIGHT panels: each
# corner is a panel and each flat face is a panel. Seven equal pieces are the
# fewest that fit once each carries the foot's land and a seam's lap, but
# their seams land wherever the division puts them, one on a ToF window until
# the set is turned. chassis/studies/shell-splitting.py prints both.
#
# Every seam stands on a flat face, SEAM_STEP_F or SEAM_STEP_R along it from
# the tangent point where the face runs into its corner's arc, so ONE plane
# cuts the whole wall thickness square. At a step of 0 the seam is the
# tangent point itself - a corner centre's own station, because a fillet is
# tangent at its centre's coordinate - and the corner panel is its arc alone.
# A longer step makes the corner panel an L, its arc and a length of each
# face beside it: the rear corners, whose R50 arcs alone are too short to
# carry a panel's land and laps (ADR-0031). Their 140 mm step leaves each
# side face v2's 240 mm flat, the longest panel the bed takes, with its seam
# in the rear half, clear of a side window; and the rear face a 120 mm
# panel whose seams stand 60 mm from the rear ToF.
SEAM_STEP_F = 0.0       # the front corners' seams, off their tangent points
SEAM_STEP_R = 140.0     # the rear corners'
#
# Walked counter-clockwise from the front face, each seam is its axis, its
# station, and the sign of the walk crossing it. A panel keeps what is BEYOND
# the seam it starts at and BEFORE the seam it ends at; panel_sides() says
# how a flat face, between two parallel seams, is kept to its own side.
_SEAM_XF = BASE_XF - CORNER_RF - SEAM_STEP_F    # on the side faces
_SEAM_XR = BASE_XR + CORNER_RR + SEAM_STEP_R
_SEAM_YF = BASE_Y - CORNER_RF - SEAM_STEP_F     # on the front face
_SEAM_YR = BASE_Y - CORNER_RR - SEAM_STEP_R     # on the rear face
SKIRT_SEAMS = [("Y",  _SEAM_YF, +1),    # front face -> front-left corner
               ("X",  _SEAM_XF, -1),    # front-left corner -> left face
               ("X",  _SEAM_XR, -1),    # left face  -> rear-left corner
               ("Y",  _SEAM_YR, -1),    # rear-left corner -> rear face
               ("Y", -_SEAM_YR, -1),    # rear face  -> rear-right corner
               ("X",  _SEAM_XR, +1),    # rear-right corner -> right face
               ("X",  _SEAM_XF, +1),    # right face -> front-right corner
               ("Y", -_SEAM_YF, +1)]    # front-right corner -> front face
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
    parallel, so they bound a band right across the base; it also keeps its
    own side of the nearer of its two corners' seams to the centreline, so a
    face and its mirror image stay mirrored when the corners differ."""
    n = len(SKIRT_SEAMS)
    a, b = SKIRT_SEAMS[i], SKIRT_SEAMS[(i + 1) % n]
    out = [(a, +1), (b, -1)]
    if a[0] == b[0]:
        before, after = SKIRT_SEAMS[i - 1], SKIRT_SEAMS[(i + 2) % n]
        out.append((before, +1) if abs(before[1]) <= abs(after[1])
                   else (after, -1))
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
# build-layout-v3.py checks what that fouls rather than assuming it fouls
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
# build-layout-v3.py prints the part nearest it and what the seat leaves that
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
# the nut's block a printed fit clear of the seam strips below the seat (it
# is wider than the clamp). Each run is cut into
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
COL_WIN_Z0  = COL_WIN_Z1 - COL_WIN_W      # as tall as it is wide
# Its corners' radius: half its width, so the window is a round hole, which
# the bending a threshold crossing puts through the column's foot reaches
# less sharply than square corners (ADR-0035, threshold-crossing.py).
COL_WIN_R   = COL_WIN_W / 2.0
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

# The bumper hangs below deck 1's front edge, between the front casters. The
# forward tip does not rest on it: no rigid wall puts v3 over forward at the
# cruise cap (caster-stability.py). Its travel lengthens the stop, which
# would keep the rear tyres down in a hit were it a little longer than
# braking evenly over the travel gives, and the front support the build's check needs
# falls in the same ratio - build-layout-v3.py prints both figures.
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

# The forward rigid-wall stop: the robot driven square into a rigid wall and
# stopped evenly over WALL_STOP_MM, the robot rigid and the wall's force
# taken at the floor, the most any share of the stop between the wall and
# the tyres' braking can ask. ASSUMED length: nothing drawn gives it - the
# placeholder bumper is flush with the skirt, and the band's BUMP_TRAVEL is
# a requirement, not a mechanism. An even stop is the gentlest any stop of
# its length can be. build-layout-v3.py prints the check and
# caster-stability.py audits it.
WALL_STOP_MM = 50.0


def wall_stop_accel(speed, stop_mm=WALL_STOP_MM):
    """The even deceleration that stops `speed` m/s in `stop_mm`, m/s2."""
    return speed ** 2 / (2.0 * stop_mm / 1000.0)


def wall_stop_need(cg_z, accel, wall_z=0.0):
    """The front support, mm ahead of the CG in plan, that keeps the rear
    tyres down while `accel` m/s2 stops a rigid robot whose CG stands `cg_z`
    mm up, the wall's force acting `wall_z` mm up."""
    return (cg_z - wall_z) * accel / 9.81


# ------------------------------------------------ the bumper band's room
# ADR-0013's band is not designed: its slides, springs and switches and how
# low it reaches are the bumper phase's to choose. ADR-0034 wraps it round
# each front corner to the side, in one piece on slides along X. The room it
# needs is RESERVED now so that deck 1's holes and the skirt's fixings keep
# out of it.
#
# Measured off the skirt's outer face: at full stroke the band's back is
# BAND_TOL off it, at rest BUMP_TRAVEL further out, and its face BAND_T in front
# of that. Across the front face it may reach down to BAND_Z0, except where it
# rises clear of each front cliff sensor's view (band_notch_z); round the
# corners it stays above deck 1, where the swivelling casters cannot reach it.
# The build reports what the reserved band does to the turning circle and the
# passage width.
BAND_TOL   = 5.0        # left between band and skirt at full stroke
BAND_T     = 4.0        # the band's own wall
BAND_OUT   = BAND_TOL + BUMP_TRAVEL + BAND_T   # its face at rest, off the skirt
BAND_WRAP  = 90.0       # deg round each front corner: to the side (ADR-0034)
BAND_Z0    = BUMP_Z0    # the lowest it may reach, across the front face
BAND_Z1    = 150.0      # the highest, under the front ToF's view
# The slides. With the band wrapped to the side they go inside the skirt at
# each front corner, above the deck: a corner hit 150-290 mm from slides
# between the cliff pair would twist them. The room under deck 1 between the
# cliff pair, where the placeholder hangs, stays reserved for the band's
# springs and switches. (X0, X1, |Y|0, |Y|1, Z0, Z1); the corner zone is
# clipped to the skirt's inside by the build.
SLIDE_UNDER  = (220.0, BASE_XF, 0.0, BUMP_Y, BUMP_Z0, DECK_Z)
SLIDE_CORNER = (240.0, BASE_XF, BASE_Y - CORNER_RF, BASE_Y,
                DECK_Z + DECK_T, BAND_Z1)
# The longest bushing the corner room allows: from its rod's stroke behind
# it, inside the room, to where the room reaches farthest forward, the
# skirt's foot flange at the corner's start.
BAND_SLIDE_X = (SLIDE_CORNER[0] + BUMP_TRAVEL,
                BASE_XF - SKIRT_T - SKIRT_FLANGE)
# Each end of the band runs on past its 90 deg point, at the side, as a
# straight tail along -X, BAND_TAIL long, in a fixed guide on the side panel
# that holds it in Y and Z over BAND_GUIDE_L from the first millimetre of
# the stroke: the guide's bearing is where the tail always is. A one-piece
# band on the corner slides alone is twisted by an off-centre push and jams
# like a drawer (bumper-wrap.md); the end guides set it a long guide base.
# ASSUMED length: the bumper phase designs the guide.
BAND_GUIDE_L = 25.0
BAND_TAIL = BUMP_TRAVEL + BAND_GUIDE_L
BAND_END_X = BASE_XF - CORNER_RF        # each end's 90 deg point, at rest
BAND_GUIDE_X = (BAND_END_X - BAND_TAIL, BAND_END_X - BUMP_TRAVEL)
BAND_GUIDE_Z = (SLIDE_CORNER[4] + SLIDE_CORNER[5]) / 2.0   # the guides' height
# from the corner slides' bearing to the end guides'
BAND_GUIDE_BASE = sum(BAND_SLIDE_X) / 2.0 - sum(BAND_GUIDE_X) / 2.0
# ASSUMED friction: no slide or guide is chosen. BAND_SLIDE_MU at each
# guide's reaction, BAND_FACE_MU along the band's face where what it meets
# slides along it, as it does when the robot spins.
BAND_SLIDE_MU = (0.2, 0.4)
BAND_FACE_MU = (0.0, 0.5)


def band_face_y(phi):
    """|Y| of the band's face at rest, `phi` deg round a front corner."""
    return (BASE_Y - CORNER_RF
            + (CORNER_RF + BAND_OUT) * math.sin(math.radians(phi)))


def band_tail_x(stroke=0.0):
    """(X0, X1) of each end's tail, `stroke` mm along its travel."""
    return BAND_END_X - BAND_TAIL - stroke, BAND_END_X - stroke


def band_stations(end_guides=True):
    """(X midway, base) of the two stations along X that guide the band in Y
    and Z: the corner slides' bearing and the end guides', or without the
    end guides the two ends of the corner slides' bushing."""
    slide = sum(BAND_SLIDE_X) / 2.0
    if end_guides:
        return slide - BAND_GUIDE_BASE / 2.0, BAND_GUIDE_BASE
    return slide, BAND_SLIDE_X[1] - BAND_SLIDE_X[0]


def band_trip(phi, mu, mu_face=0.0, z=BAND_GUIDE_Z, y=None, end_guides=True,
              stations=None):
    """How many times a head-on push at the band's centre it takes to drive
    the band back: pushed square to its face `phi` deg round a front corner,
    its line through the corner's centre, or with `y` head-on on the front
    face at |Y| y; at height `z`; inf where it jams.

    The band is one rigid body guided in Y and Z at two stations along X,
    band_stations(), or `stations` as (X midway, base). Their Y reactions
    carry the push's side force and its yaw moment, their Z reactions its
    pitch about the guides' height; each is shared equally by the left and
    right guide of its station, so their friction adds no yaw, and the
    push's roll is not counted. Friction `mu` at each reaction and `mu_face`
    along the face, the way that needs the larger push: a spin that drags
    the face against its travel. The springs are taken to act on the guides'
    line, so a head-on push at the band's centre at the guides' height takes
    their preload alone, the push this is a multiple of."""
    xm, base = stations or band_stations(end_guides)
    if y is None:
        a = math.radians(phi)
        nx, ny = math.cos(a), math.sin(a)
        r = CORNER_RF + BAND_OUT
        px = BASE_XF - CORNER_RF + r * nx
        py = BASE_Y - CORNER_RF + r * ny
    else:
        nx, ny, px, py = 1.0, 0.0, BASE_XF + BAND_OUT, y
    worst = 0.0
    for sign in (1.0, -1.0):
        # per unit push: into the face, and its friction along it
        fx = -nx - sign * mu_face * ny
        fy = -ny + sign * mu_face * nx
        yaw = (px - xm) * fy - py * fx
        side = max(abs(fy), 2.0 * abs(yaw) / base)
        pitch = 2.0 * abs(fx) * abs(z - BAND_GUIDE_Z) / base
        net = -fx - mu * (side + pitch)
        worst = max(worst, 1.0 / net if net > 0 else float("inf"))
    return worst


def band_jam(mu, mu_face=0.0, z=BAND_GUIDE_Z, end_guides=True):
    """The angle round a front corner past which a square push jams the
    band, band_trip()'s first infinity, to 0.01 deg; 0 if it jams from the
    corner's start."""
    def jams(phi):
        return band_trip(phi, mu, mu_face, z, end_guides=end_guides) \
            == float("inf")
    if jams(0.0):
        return 0.0
    lo, hi = 0.0, 90.0
    while hi - lo > 0.005:
        mid = (lo + hi) / 2.0
        lo, hi = (lo, mid) if jams(mid) else (mid, hi)
    return hi


# mm, the plan's passage target: the robot's width at rest. base-envelope.py
# holds the casters to it and the build holds the band to it.
PASSAGE_MAX = 600.0


def passage_width():
    """(the robot's width at rest, what sets it): the skirt, the casters'
    swing or the band as wrapped."""
    half = {"the skirt": BASE_Y,
            "the casters": max(y for _n, _x, y in CASTER_PAIRS) + CASTER_SWING,
            "the band": band_face_y(min(BAND_WRAP, 90.0))}
    what = max(half, key=half.get)
    return 2 * half[what], what


# The coarse footprint a navigation stack takes: nav_footprint() stands
# NAV_PAD outside the robot's plan with the band at rest and its rooms, each
# arc circumscribed by NAV_ARC_SEGMENTS straight pieces, front and rear.
NAV_PAD = 1.0
NAV_ARC_SEGMENTS = (6, 2)


def nav_footprint(pad=NAV_PAD, segments=NAV_ARC_SEGMENTS):
    """[x, y] in metres from base_footprint, the floor under the drive
    axle's middle, counter-clockwise from its front face's right end: the
    band at rest across the front and round each front corner, its tails'
    travel along each side and the skirt behind them, with its R50 rear
    corners. Every arc is circumscribed, so the polygon encloses them."""
    assert BAND_WRAP == 90.0, "the band's tails run along the sides"

    def arc(cx, cy, r, deg0, deg1, n):
        # the corners of n tangent pieces round an arc, its ends left out:
        # they lie on the straight faces either side
        step = (deg1 - deg0) / n
        out = r / math.cos(math.radians(step / 2.0))
        return [(cx + out * math.cos(math.radians(deg0 + (k + 0.5) * step)),
                 cy + out * math.sin(math.radians(deg0 + (k + 0.5) * step)))
                for k in range(n)]

    n_front, n_rear = segments
    cx, cy = BASE_XF - CORNER_RF, BASE_Y - CORNER_RF
    rx, ry = BASE_XR + CORNER_RR, BASE_Y - CORNER_RR
    x_tail = band_tail_x(BUMP_TRAVEL)[0] - pad
    side, band = BASE_Y + pad, BASE_Y + BAND_OUT + pad
    left = (arc(cx, cy, CORNER_RF + BAND_OUT + pad, 0.0, 90.0, n_front)
            + [(x_tail, band), (x_tail, side)]
            + arc(rx, ry, CORNER_RR + pad, 90.0, 180.0, n_rear))
    # from the right front corner's first piece, on the front face's line
    pts = ([(x, -y) for x, y in left[:1]] + left
           + [(x, -y) for x, y in reversed(left[1:])])
    return [[round((x - AXLE_X) / 1000.0, 6) + 0.0, round(y / 1000.0, 6) + 0.0]
            for x, y in pts]

# ------------------------------------------------------- the ToF ring
# Two wide-view VL53L5CX, front and rear, each looking outward through a
# window - the owner's plan of 2026-09-23, checked in tof-coverage.md. There
# were six until then, with FL, FR, L and R on the corners and sides. A skirt
# joint must not land on one, which is why they live here rather than only in
# build-layout.py. Name, X, Y, and the outward bearing in degrees.
TOF_Z    = 190.0        # low in the skirt, below the LiDAR plane
# Each ring station stands 1 mm inside its face of the outline.
TOF_RING = [("F", BASE_XF - 1.0, 0.0, 0.0), ("B", BASE_XR + 1.0, 0.0, 180.0)]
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
# Two sensors under deck 1's front edge, each on a printed block with its aim
# built in, turned forward from straight down (ADR-0034). As far forward as
# deck 1 reaches, because every millimetre here is warning distance - and the
# warning is only the gap from the floor spot each looks at back to the front
# CONTACT PATCH, which the caster's trail pulls back behind its pivot.
# base-envelope.py keeps the casters' sweep out of the bodies' footprint.
#
# Each body hangs from a pivot across Y at its top's centre, CLIFF_Z, and
# turns about it. The block is reprinted to re-aim it; the build keeps the
# body clear of everything at every aim from straight down to CLIFF_AIM's
# steeper end, so a reprint inside that range needs no new check.
CLIFF_X   = 290.0       # the pivot: inside deck 1's edge at every aim
CLIFF_Y   = 89.0        # outboard of the band's slide room, and its body's
                        # footprint 5 mm or more off the casters' sweep at
                        # every aim, base-envelope.py's SWEEP_MIN
# 6 mm under deck 1, so the block has material over the body for the
# sensor's own screws: hung 3 mm under it, as the rear pair's room has it,
# the block over the body's top was 1.32 mm at 15 deg and 0.78 at 20.
CLIFF_Z   = DECK_Z - 6.0
# The body below the pivot, X x Y x Z. A placeholder: no cliff sensor is selected.
CLIFF_L, CLIFF_W, CLIFF_H = 13.0, 25.0, 10.0
# The aim the chassis plan gives a cliff mount, in degrees off straight down,
# forward at the front and backward at the rear. The front blocks are drawn
# at its low end.
CLIFF_AIM = (15.0, 20.0)
CLIFF_AIM_SET = CLIFF_AIM[0]
# The widest cone, either side of its axis, a cliff sensor may look down from
# anywhere on its face and still miss the band pushed fully in and the
# casters' sweep. ASSUMED: no sensor is selected, and the one chosen is held
# to it. The band's bottom edge rises in front of each front sensor to keep
# it at CLIFF_AIM's steeper end, so a reprinted block needs no new band
# (ADR-0034).
CLIFF_CONE_MAX = 15.0


def cliff_body_xz(aim, x=CLIFF_X, z=CLIFF_Z, back=False):
    """The four (x, z) corners of a cliff body's section, hung from a pivot
    at (x, z), its top's centre, and turned `aim` deg from straight down:
    forward, or with `back` backward. In order: its top's rear and front,
    then its face's front and rear, rear and front as it hangs unturned."""
    a = math.radians(-aim if back else aim)
    return [(x + u * math.cos(a) - w * math.sin(a),
             z + u * math.sin(a) + w * math.cos(a))
            for u, w in ((-CLIFF_L / 2, 0.0), (CLIFF_L / 2, 0.0),
                         (CLIFF_L / 2, -CLIFF_H), (-CLIFF_L / 2, -CLIFF_H))]


def cliff_face(aim, x=CLIFF_X, z=CLIFF_Z, back=False):
    """(x, z) of a cliff body's face centre, hung from a pivot at (x, z) and
    turned `aim` deg from straight down: forward, or with `back` backward."""
    a = math.radians(-aim if back else aim)
    return x + CLIFF_H * math.sin(a), z - CLIFF_H * math.cos(a)


def cliff_floor(aim, x=CLIFF_X, z=CLIFF_Z, back=False):
    """The X at which that sensor's axis meets the floor."""
    fx, fz = cliff_face(aim, x, z, back)
    return fx + fz * math.tan(math.radians(-aim if back else aim))


def cliff_warning(aim=CLIFF_AIM_SET):
    """How far ahead of the front contact patch a front sensor turned `aim`
    deg forward meets the floor: the warning a cliff gives."""
    return cliff_floor(aim) - FRONT_SUPPORT_X


# The stop the cliff warning is set against, for arithmetic, not a speed
# limit; no stop path's latency is measured. SIM_STOP_A is the hardest the
# sim's tyres stop the drawn v3 from 0.8 m/s, the brief's speed, at an
# ASSUMED tyre grip of 0.8, SIM_GRIP: chassis/sim/accel-brake.py's "the
# sim's hardest stop from 0.80 m/s" line, as recorded in
# chassis/checks/recorded/sim/accel-brake.txt. The drive tyres skid in that
# stop, so grip sets it: the best case for distance, not a stop the
# controller commands. It is copied back here, so it is in COPIED below and
# accel-brake.py calls stale() on it. SIM_GRIP is the friction
# sim_model.py gives the tyres and the floor, its TYRE_MU and FLOOR_MU. A sim
# of the drawn model at an assumed grip, not a measured stop.
TOF_LATENCY = 0.02      # s, ASSUMED
SIM_STOP_A = 2.85       # m/s2, the sim's, v3 as drawn, at SIM_GRIP
SIM_GRIP = 0.8          # the tyres' grip on the floor in the sim, ASSUMED

# Each front sensor's view is taken from anywhere on its body's face, since
# the chosen sensor's optics may stand anywhere on it: the face swept by a
# cone CLIFF_CONE_MAX either side of the axis. The rooms beside it are cut
# clear of that view at CLIFF_VIEW_AIMS aims across CLIFF_AIM, the face grown
# by CLIFF_VIEW_MARGIN, so the view at any aim between them clears them too,
# which the build checks.
CLIFF_VIEW_AIMS = 21
CLIFF_VIEW_MARGIN = 0.5


def cliff_view_aims(n=CLIFF_VIEW_AIMS):
    """n aims evenly across CLIFF_AIM, both ends included."""
    lo, hi = CLIFF_AIM
    return [lo + (hi - lo) * k / (n - 1.0) for k in range(n)]


def band_notch_z(aim=CLIFF_AIM[1], cone=CLIFF_CONE_MAX):
    """How high the band's bottom edge has to stand on a front cliff
    sensor's line for the forward edge of its view, turned `aim` deg
    forward - a cone `cone` deg either side of its axis from its face's
    front edge - to pass under the band's back at full stroke."""
    fx, fz = cliff_body_xz(aim)[2]
    return fz - (BASE_XF + BAND_TOL - fx) / math.tan(math.radians(aim + cone))


def band_notch_span(z=BAND_Z0, cone=CLIFF_CONE_MAX, step=0.05):
    """(|Y| inboard, |Y| outboard) of a front cliff sensor's view, from
    anywhere on its face, where it crosses height `z` inside the band's
    stroke, X BASE_XF + BAND_TOL to BASE_XF + BAND_OUT, at every aim in
    cliff_view_aims()."""
    t = math.tan(math.radians(cone))
    x0, x1 = BASE_XF + BAND_TOL, BASE_XF + BAND_OUT
    n = int(round((x1 - x0) / step))
    reach = 0.0
    for aim in cliff_view_aims():
        a = math.radians(aim)
        fx, fz = cliff_face(aim)
        for k in range(n + 1):
            dx, dz = x0 + (x1 - x0) * k / n - fx, z - fz
            w = dx * math.sin(a) - dz * math.cos(a)        # along the axis
            off = abs(dx * math.cos(a) + dz * math.sin(a)) - CLIFF_L / 2
            off = max(off, 0.0)                             # past the face
            if w > 0 and off <= w * t:
                reach = max(reach, math.sqrt((w * t) ** 2 - off ** 2))
    half = CLIFF_W / 2 + reach
    return CLIFF_Y - half, CLIFF_Y + half

# The room RESERVED for a rear cliff pair (ADR-0031), not a sensor: none is
# selected, so it is no part and has no mass. Under deck 1's rear strip,
# behind the wells, the front pair's body hangs from a pivot across Y, its
# top on the pivot, and turns from straight down to CLIFF_AIM's steeper end,
# backward. Each pivot stands between the rear face's foot bolts and the
# rear corner's. The room is REAR_CLIFF_ROOM, X x Y round the pivot in plan
# and Z down from deck 1's underside; the build checks the body stays in it.
REAR_CLIFF_X    = -266.0
REAR_CLIFF_Y    = 60.0
REAR_CLIFF_Z    = 127.0
REAR_CLIFF_ROOM = (20.0, 32.0, 16.0)

# ------------------------------------------------------- the side windows
# The front half of each side face is kept free of seams, laps and fixings
# for a window a future side sensor looks out of (ADR-0031): the side flat's
# front half, short of the lap the front corner's seam reaches back into it.
# The room behind it is RESERVED, not a part: SIDE_WIN_IN in from the wall's
# inner face, over SIDE_WIN_Z about the ToF ring's height, which is under the
# lid nuts' blocks. The build checks both are clear.
SIDE_WIN_X  = ((BASE_XR + CORNER_RR + BASE_XF - CORNER_RF) / 2.0,
               _SEAM_XF - SKIRT_LAP)
SIDE_WIN_IN = 20.0
SIDE_WIN_Z  = (TOF_Z - 20.0, TOF_Z + 20.0)

# ------------------------------------------------------------- the 8S pack
# DECIDED by chassis/studies/battery-packing.md: two layers of four 33 x 140 cells on
# their sides, axes along X. The envelope and the mass are that study's own
# output copied back here, and it checks them with stale() when it runs.
#
# The model carried a 140 x 132 x 36 box at 2.4 kg until 2026-09-18. That was
# v2's FOUR-cell envelope with an eight-cell label on it: 0.5 mm too narrow
# for four across and 33 mm too short for a second layer.
#
# X_REAR is v2's adopted station, which ADR-0033 keeps, on tapped rows that
# let the built CG's lead over the drive axle be trimmed (PACK_STATIONS,
# below); deck1-packing.py prints how far it can slide. Its Z band runs
# through the rear ToF sensor's body, so deck1-packing.py checks that it
# stops short of it.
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
# It stands on its back, the terminal face up, its length across the robot
# (ADR-0033): in the band of deck 1 between the base plug's flange and the
# mini PC and the power block, its mounting flange's base facing the plug.
# Each channel's power terminal block and encoder header are at its own
# short end, and the right channel's end carries the RES connector (the
# vendor's manual, section 3.1, and its CANopen quick start's photo, p. 3;
# the STEP's extra connector is at that end). Turned so, the left channel's
# end is at +Y and the right's at -Y, each facing its own motor, so both
# motors' 600 mm cables reach it.
#
# Until that measurement the model reserved the body alone, and that is the
# whole clearance story: deck 2 closes over it, and the real 110.30 of the
# 114 mm up to deck 2's underside leaves a few mm the body alone did not -
# before any cable bend radius. base-lid.py prints how many. It fits. It is
# not a clearance.
#
# The plugs on that face, J3 and J4 for the brakes and the I/O and J5 for
# CAN, are reserved over their own span, DRV_TOP_CONN, DRV_CONN tall: J3's
# and J4's as the STEP has them, J5's from the vendor's drawing, which the
# STEP leaves out. Each sits 5.8 mm down in its header, so it comes out only
# with that much room over it, which deck 2 does not leave. ASSUMED: they
# are right-angle plugs, their wires leaving toward -X, back over the
# upright into the column's cables' room (column_cable_room()); the
# vendor's drawing shows plugs whose wires leave straight up, into deck 2.
#
# Two bodies, not one, for the same reason the battery pack is two: the 0.4 kg
# is in the body and the terminals are hollow, so a single 110.30 box would
# put the driver's mass 6.65 mm too high.
#
# Where it stands, DRV_X0 to DRV_X1 and DRV_Y0 to DRV_Y1, is set with its
# upright, below.
DRV_L        = 150.0    # its length, across Y, from one channel's end to the other's
DRV_W        = 31.0     # from its flange's base forward, along X
DRV_H        = 97.0     # the body alone, up from its back on deck 1
DRV_CONN     = 13.30    # the terminals, past its top, the terminal face
# J3, J4 and J5's span: in from the left channel's end, and up from the
# flange's face. J3 and J4 from the STEP, J5's far end scaled off the drawing.
DRV_TOP_CONN = ((44.0, 107.5), (6.2, 17.9))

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
# Each bar's centre, in from the pack's rear end, as far either side of the
# cells' middle, so each bar takes half the pack.
PACK_BAR_IN = (55.0, 85.0)
assert abs(sum(PACK_BAR_IN) - PACK_L) < 1e-9
PACK_BAR_X = tuple(PACK_X_REAR + b for b in PACK_BAR_IN)
# The tapped rows (ADR-0033): deck 1 is tapped for the bars' posts at every
# station the pack may stand at, PACK_ROW_PITCH apart, so the built robot's
# CG is trimmed by moving the pack a station, with no new hole. The pack is
# drawn at PACK_X_REAR; at the other stations there are only the taps. The
# bars stand three pitches apart, so the rows share taps: 8 a side. They
# stand over the T-spine's cross-bar, which is drilled clear of them.
PACK_ROW_PITCH = 10.0
PACK_STATIONS = tuple(PACK_X_REAR + PACK_ROW_PITCH * k
                      for k in (-3, -2, -1, 0, 1))
PACK_ROW_X = tuple(sorted(set(round(s + b, 6) for s in PACK_STATIONS
                              for b in PACK_BAR_IN)))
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

# The front cliff blocks (ADR-0034). Each front cliff body sits under a
# printed PETG block with its aim built in, screwed UP into deck 1's own
# thread by two HOLD_M screws through 6061 sleeves, ADR-0015's clamped class,
# as the hold-downs above are; each fills the deck's 6 mm and stops at its
# top face, which sets the block's depth under the deck. Each sleeve runs the
# block's whole height, flush with both its faces, as every sleeve in the
# model does, so the clamp runs from the washer through the sleeve to the
# deck on metal. The washer is ISO 7093-1's large one, the skirt's feet's: it
# holds the block up by the PETG round the sleeve's pocket, 1.9 mm of it,
# where an M4's own 9 mm washer left 0.4. A tongue runs back from the body
# to the screws, between the band's slide room and the casters' sweep, and
# the block's underside over the body is the body's top and rear faces at the
# aim the block is printed for. It reaches the body's inboard face and stands
# over its whole top, with a shoulder CLIFF_BLOCK_SHOULDER thick behind its
# rear face for the block's full height. Where that would leave less than
# CLIFF_BLOCK_SKIN over the body's top, the block stops short. Where a front
# panel's foot bolt's tip, flush with deck 1's underside, stands over it,
# the block is relieved round the tip, CLIFF_FOOT_RELIEF (radius, depth), so
# the thread opens on nothing, at least CLIFF_RELIEF_MIN off it. The front
# screw stands far enough behind the body that its washer clears the body at
# every aim from straight down to CLIFF_AIM's steeper end, and the two
# washers clear each other. ASSUMED: no sensor is selected, so how it is
# screwed to its block, into the CLIFF_BLOCK_SKIN or more over its top, and
# its connector are not drawn; its cable goes up through a hole in deck 1
# behind the block, with a grommet in it.
CLIFF_SCREW_L = 16.0
CLIFF_WASHER_OD, CLIFF_WASHER_T = SKIRT_WASHER_OD, SKIRT_WASHER_T
CLIFF_BLOCK_Z0 = DECK_Z + DECK_T - CLIFF_SCREW_L + CLIFF_WASHER_T
CLIFF_BLOCK_SCREWS = ((266.5, 80.5), (276.5, 88.0))    # X, |Y|
CLIFF_BLOCK_WALL = 2.0      # round each sleeve's pocket
CLIFF_BLOCK_Y0 = CLIFF_Y - CLIFF_W / 2    # its inboard edge: the body's
CLIFF_BLOCK_SKIN = 4.0      # the least it may be over the body's top
CLIFF_BLOCK_SHOULDER = 2.0  # behind the body's rear face, full height
CLIFF_FOOT_RELIEF = (3.5, 1.0)
CLIFF_RELIEF_MIN = 0.5
CLIFF_CABLE = (254.0, 78.5)     # the cable's hole, X and |Y|
CLIFF_CABLE_D = 8.0         # ASSUMED: a grommet for a small sensor's cable

# The driver bolts flat to a machined 6061 upright behind it by its own
# mounting flange: 5 mm, at its 150 x 97 base, holed 4.25 mm in from each
# end and 13.25 and 78.75 mm from the terminal face - measured from its STEP
# and its drawing. The hole at the right channel's end, 78.75 down, is
# 2.8 mm under a connector, where no key reaches, so it takes no screw.
DRV_FLANGE_T = 5.0
DRV_HOLE_IN = 4.25
DRV_HOLE_DOWN = (13.25, 78.75)
DRV_HOLE_BLOCKED = ("R", 78.75)     # (the channel whose end it is at; down)
# Above its bottom 5 mm the housing stops 8.5 mm short of each end of the
# flange, so the holes stand on an open ledge that the screws and their key
# reach along. Connectors stand on the ledges: the power terminal block at
# each end, and one over the right channel's end's lower hole. Each is (in
# from the end, down from the terminal face, up from the flange's face), as
# three ranges. Measured from the STEP on 2026-09-29. The encoder and Hall
# header at each end, which the motor's signal plug fits, stands inside the
# housing's envelope, so the body as drawn holds it; measured from the STEP
# on 2026-10-09.
DRV_LEDGE = 8.5
DRV_BASE_RAIL = 5.0
DRV_END_CONN = ((0.6, 19.0), (41.1, 66.5), (6.2, 21.4))    # on both ends
DRV_HOLE_CONN = ((1.0, 17.2), (72.6, 81.1), (2.8, 13.9))   # the right end
DRV_SIG_CONN = ((10.5, 20.5), (17.6, 31.6), (6.3, 14.3))   # on both ends
# Each power terminal block's five 5.08 mm places: DC and GND the two
# farthest from the terminal face, U, V and W the three nearest it, as the
# manual's port tables (section 3.1) read against its photo. ASSUMED until
# a delivered driver is looked at. As (down from the terminal face) ranges.
DRV_SUPPLY_DOWN = (DRV_END_CONN[1][1] - 2 * 5.08, DRV_END_CONN[1][1])
DRV_PHASE_DOWN = (DRV_END_CONN[1][0], DRV_SUPPLY_DOWN[0])
# The upright: a web behind the flange, DRV_PLUG_GAP in front of the base
# plug's flange, running DRV_WEB_EXT past each of the driver's ends so its
# end threads keep their metal, and a foot back from each of its ends,
# beside the flange, each screwed into deck 1 by one M4 DRV_FOOT_BOLT_X
# behind the web. Its top stands DRV_WEB_OVER over its top thread, under the
# column's cables' room. It is holed on the base plug's upper front cross
# bolts' axes, DRV_WEB_TOOL_D across, so an L-key reaches them through it
# with the driver off. The feet are as thick as the clamp asks: thinner, they
# bend before the driver's clamp slips (hold-downs.py).
DRV_WEB_T = 5.0
DRV_WEB_OVER = 5.0
DRV_WEB_EXT = 4.0
DRV_WEB_TOOL_D = 11.0
# The web's window leaves a solid strip at each end round its end threads,
# and a rail along its bottom.
DRV_STRIP = 2 * DRV_HOLE_IN + 3.5
DRV_RAIL = 10.0
DRV_PLUG_GAP = 2.0
DRV_FOOT_L, DRV_FOOT_W, DRV_FOOT_T = 30.0, 13.0, 10.0  # back, across, thick
DRV_FOOT_BOLT_X = 20.0
# Where the driver stands: its base's face, its front, and its two ends,
# the right channel's first. It is centred on the robot's centreline.
DRV_X0 = MAST_FOOT / 2 + DRV_PLUG_GAP + DRV_WEB_T
DRV_X1 = DRV_X0 + DRV_W
DRV_Y0, DRV_Y1 = -DRV_L / 2, DRV_L / 2
# each foot clears the flange's side as the web clears its front
assert DRV_Y1 + DRV_WEB_EXT - DRV_FOOT_W - MAST_FOOT / 2 >= DRV_PLUG_GAP

# ------------------------------------------------------ the motors' leads
# Each motor's cable leaves the hollow shaft's inboard end and splits into a
# phase plug and a signal plug, which go to its own channel's end of the
# driver (ADR-0033). The cables are not drawn: the room each takes is
# RESERVED, a tube LEAD_ROOM_D across round motor_lead_route(), each of the
# jacket's corners bent at LEAD_BEND_R, with a loop room for its slack, and
# the build checks nothing stands in it, that each of the jacket's legs
# holds the bends at its ends, and prints its length, for motor-leads.py to
# hold to the motor's cable, 600 +- 50 mm on its drawing.
#
# The route: straight out of the shaft, inboard at the axle's height under
# the tie bracket to LEAD_LANE_Y, which passes inboard of the deck bolts'
# socket rooms and between the stem bolts' and the mast bolts'; climbing at
# LEAD_CLIMB_DEG to LEAD_LANE_Z, just under the spine, where clips hold it at
# LEAD_CLIP_X; forward under the spine to past the base plug's flange; out at
# LEAD_JOG_DEG, through its loop room, to under a hole in deck 1 beside the
# driver's end, forward of the spine's pad, so neither the stem nor a socket
# room is crossed; and straight up through the hole's middle to the phase
# places' height, where the jacket splits: the power branch turns in to the
# terminal block's U, V and W, and the signal branch rises on to the
# encoder header and turns in to it. Past the split the branches are thinner
# than the jacket and turn square in the room. Between the driver's end and
# the rise, LEAD_RISE_Y leaves room for the wires from the end's other
# places: the supply's and the brake resistor's (driver_end_rooms()).
# ASSUMED: the jacket's diameter as the motor's STEP draws its cable
# (parts/vendor/motor-zllg65asm250.step); no document gives it, and a
# delivered motor's is measured (docs/validation-plan.md).
LEAD_JACKET_D = 6.0
LEAD_ROOM_D = LEAD_JACKET_D + 2 * 2.0   # ASSUMED: 2 mm round the jacket
# ASSUMED: the vendor gives none. Five times the jacket, a usual figure for
# a cable laid once and left.
LEAD_BEND_R = 5 * LEAD_JACKET_D
LEAD_LANE_Y = 70.0      # |Y| of the run under the spine
LEAD_LANE_Z = SPINE_Z0 - LEAD_ROOM_D / 2 - 1.0  # its room 1 mm under the spine
LEAD_CLIMB_DEG = 30.0   # from the shaft's height up to the lane
LEAD_JOG_DEG = 15.0     # the turn out from the lane to under the hole
# The clips, along the lane, each a P-clip for the jacket screwed up into a
# tapped LEAD_CLIP_M hole in the spine by a screw shorter than the plate.
# ASSUMED: none is selected, and neither they nor their screws are drawn.
LEAD_CLIP_X = (-110.0, -55.0, 0.0)
LEAD_CLIP_M = "M3"
# ASSUMED: it passes a 3-way plug for the driver's 5.08 mm phase places,
# 15.24 x 15.1 in section and 21.5 across its corners, beside the 6 mm
# jacket, about 23.9 mm; the motor STEP's own plugs are smaller, its phase
# plug on the three phase wires 12 x 10 x 10 and its signal plug on the
# jacket 14.6 x 8.5 x 8. A delivered motor's plugs set it.
LEAD_HOLE_D = 26.0
LEAD_HOLE_Y = DRV_L / 2 + 2.0 + LEAD_HOLE_D / 2   # its edge 2 mm off the end
LEAD_RISE_Y = LEAD_HOLE_Y   # the rise, up the hole's middle
# The loop room for each lead's slack, under deck 1 round the foot of its
# rise: a disc one bend across, LEAD_LOOP_T deep, for two turns of the
# jacket, centred at LEAD_LOOP. ASSUMED: no slack is measured;
# motor-leads.py prices it.
LEAD_LOOP_D = 2 * LEAD_BEND_R + LEAD_ROOM_D
LEAD_LOOP_T = 14.0
LEAD_LOOP = (110.0, 70.0)       # its centre, X and |Y|
END_CONN_IN = DRV_END_CONN[0][0]    # the terminal block's face, in from the end


def _drv_entry(conn, in_from_end, down=None):
    """Where a lead meets a connector at the driver's left channel's end, its
    middle across the flange and down the terminal face, or down `down`'s
    range: on the connector's outer face, `in_from_end` true, or on the
    driver's end."""
    (a, _b), (d0, d1), (u0, u1) = conn
    d0, d1 = down or (d0, d1)
    return (DRV_X0 + DRV_FLANGE_T + (u0 + u1) / 2,
            DRV_L / 2 - (a if in_from_end else 0.0),
            DECK_Z + DECK_T + DRV_H - (d0 + d1) / 2)


# The rise stands under the power terminal block's wire entry. Each hole in
# deck 1, X and |Y|, is set back along the turn out from the lane by as far
# as the bend into the rise stands back at the sheet's middle, so the bend
# passes the hole's middle.
LEAD_RISE_X = _drv_entry(DRV_END_CONN, True)[0]
_h = DECK_Z + DECK_T / 2 - LEAD_LANE_Z
LEAD_HOLE = (LEAD_RISE_X - (LEAD_BEND_R - math.sqrt(
    LEAD_BEND_R ** 2 - (LEAD_BEND_R - _h) ** 2))
    * math.cos(math.radians(LEAD_JOG_DEG)), LEAD_HOLE_Y)


def motor_lead_route(sy):
    """The centreline of the motor lead's reserved room on the `sy` side, +1
    the left motor's, which goes to the driver's left channel's end: (its
    run from the shaft's end to the terminal block's U, V and W, its signal
    branch from the split to the encoder header's mouth at the driver's
    end), each a list of (x, y, z) with its corners square. The branch
    starts at the split, the run's point branch[0]; the jacket is the run up
    to it."""
    shaft = TRACK / 2 - TYRE_W / 2 - CAN_POKE - AXLE_LEN
    x_hole, y_rise = LEAD_RISE_X, LEAD_RISE_Y
    xp, yp, zp = _drv_entry(DRV_END_CONN, True, DRV_PHASE_DOWN)
    xs, ys, zs = _drv_entry(DRV_SIG_CONN, False)
    x_climb = AXLE_X + (LEAD_LANE_Z - AXLE_Z) / math.tan(
        math.radians(LEAD_CLIMB_DEG))
    x_jog = x_hole - (y_rise - LEAD_LANE_Y) / math.tan(
        math.radians(LEAD_JOG_DEG))
    run = [(AXLE_X, shaft, AXLE_Z), (AXLE_X, LEAD_LANE_Y, AXLE_Z),
           (x_climb, LEAD_LANE_Y, LEAD_LANE_Z),
           (x_jog, LEAD_LANE_Y, LEAD_LANE_Z), (x_hole, y_rise, LEAD_LANE_Z),
           (x_hole, y_rise, zp), (xp, yp, zp)]
    branch = [(x_hole, y_rise, zp), (xs, y_rise, zs), (xs, ys, zs)]
    return ([(x, sy * y, z) for x, y, z in run],
            [(x, sy * y, z) for x, y, z in branch])


def driver_end_rooms():
    """The room reserved for the other wires at the driver's ends, as
    (name, boxes (x0, x1, y0, y1, z0, z1)). The supply's, DC and GND, from
    the left channel's terminal block forward between the driver's end and
    the left lead's rise, and out to the power block's rear face: ASSUMED,
    the driver takes its supply at its left channel's end alone, as its
    quick-start guide (2.1) allows either end or both. And the brake resistor's, from RES at the right
    channel's end forward between the driver's end and the right lead's
    rise to the driver's front: no resistor is placed (regen.md), so where
    it runs on from there waits for it."""
    x_face = DRV_X0 + DRV_FLANGE_T
    top = DECK_Z + DECK_T + DRV_H
    y_end = DRV_L / 2
    y_out = LEAD_RISE_Y - LEAD_ROOM_D / 2 - 1.0
    u0 = DRV_END_CONN[2][0]
    za, zb = top - DRV_SUPPLY_DOWN[1], top - DRV_SUPPLY_DOWN[0]
    x_front = PC_X0 - PC_FIT - PC_FRAME_T
    supply = [(x_face + u0, x_front, y_end - END_CONN_IN, y_out, za, zb),
              (x_front - 6.0, x_front, y_end - END_CONN_IN, POWER_Y0 + 5.0,
               za, zb)]
    (a, _b), (d0, d1), (u0, _u1) = DRV_HOLE_CONN
    res = [(x_face + u0, x_front, -y_out, -(y_end - a), top - d1, top - d0)]
    return [("Res_DriverSupply", supply), ("Res_DriverRES", res)]


def lead_jacket(sy):
    """The motor lead's jacket on the `sy` side: the run from the shaft's
    end to the split."""
    run, branch = motor_lead_route(sy)
    return run[:run.index(branch[0]) + 1]


def route_corners(points):
    """The angle, radians, a polyline turns through at each inner point."""
    out = []
    for a, b, c in zip(points, points[1:], points[2:]):
        u = [q - p for p, q in zip(a, b)]
        v = [q - p for p, q in zip(b, c)]
        cos = (sum(p * q for p, q in zip(u, v))
               / (math.hypot(*u) * math.hypot(*v)))
        out.append(math.acos(max(-1.0, min(1.0, cos))))
    return out


def bend_room(points, r):
    """Each leg of a polyline whose corners are bent at r, as (what its bends
    take of it, its length): a bend takes r tan(half its turn) of each leg
    beside it, and the polyline's ends are straight."""
    cut = [0.0] + [r * math.tan(t / 2) for t in route_corners(points)] + [0.0]
    return [(cut[i] + cut[i + 1], math.dist(a, b))
            for i, (a, b) in enumerate(zip(points, points[1:]))]


def route_length(points, bend_r=0.0):
    """A polyline's length, its corners square, or each bent at bend_r: a
    bend replaces the two tangents r tan(half its turn) with its arc."""
    return (sum(math.dist(a, b) for a, b in zip(points, points[1:]))
            - sum(2 * bend_r * math.tan(t / 2) - bend_r * t
                  for t in route_corners(points)))


# The column's cables leave its window and the shroud's front window, run
# across behind the driver's upright, between it and the shroud, and round
# each of the driver's ends to the mini PC and the control shelf on the
# right and the power block on the left (ADR-0033). RESERVED, not drawn, as
# the leads' room is: in the window's band of Z, out to COL_CABLE_Y, and
# round each end COL_CABLE_OFF clear of it, to the PC's frame's rear face.
COL_CABLE_Y = 100.0     # its reach across Y, deck 2's half-width
COL_CABLE_OFF = 3.0     # off each of the driver's ends


def column_cable_room():
    """The column's cables' room as boxes, (x0, x1, y0, y1, z0, z1): across
    behind the driver's upright from the shroud's face, round each of the
    driver's ends to the mini PC's frame's rear face, and forward over the
    upright and the driver's flange to its top plugs' rear faces, for their
    wires (DRV_TOP_CONN)."""
    x0, x_web = SHROUD_W / 2, DRV_X0 - DRV_WEB_T
    x1 = PC_X0 - PC_FIT - PC_FRAME_T
    z0, z1 = COL_WIN_Z0, COL_WIN_Z1
    y, y_in = COL_CABLE_Y, DRV_L / 2 + COL_CABLE_OFF
    (a, b), (u0, _u1) = DRV_TOP_CONN
    top = DECK_Z + DECK_T + DRV_H
    return [(x0, x_web, -y, y, z0, z1),
            (x0, x1, y_in, y, z0, z1), (x0, x1, -y, -y_in, z0, z1),
            (x_web, DRV_X0 + DRV_FLANGE_T + u0, DRV_Y1 - b, DRV_Y1 - a, top,
             z1)]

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
# OUTPUTS of build-layout-v3.py, copied back here so the drive check and
# every study can run without FreeCAD. build-layout-v3.py calls stale() on
# them at the end of its own run - see the bottom of this file - so a geometry
# change cannot leave them behind quietly.
ROBOT_KG     = 28.65    # modelled mass, its fasteners included
CG_MM        = 247.72   # modelled CG height, build-layout-v3.py
CG_X_MM      = -36.70   # modelled CG's X, from the mast's axis

# The PACKED robot: the model weighed by print-plan.py's printing plan, with
# whatever deck1-packing.py still proposes to move. Since the mast migration
# on 2026-09-23 it proposes nothing - the model carries the battery and the
# electronics itself - so these differ from the three above only by that
# plan's weighing, within a gram and a hundredth of a millimetre. Outputs of
# print-plan.py, which checks them; deck-load.py checks PACKED_MARGIN.
PACKED_KG    = 28.65
PACKED_CG_MM = 247.73
PACKED_CG_X  = -36.69
PACKED_MARGIN = 143.31  # worst all-heading support margin, deck-load.py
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
MAST_TIP_N     = 33.6   # least stable heading: the robot tips here first
MAST_TIP_MAX_N = 80.5   # most stable heading: the most it can be pushed
MAST_DESIGN_NM = 171.3  # at the foot, that larger push x2
# The restrained shove, from chassis/studies/restrained-push.py: a 75 kg adult on
# shoes at mu 0.7, pushing a robot that CANNOT tip - against a wall with a
# stop behind a wheel too tall for it to climb, or with its base pinned down
# (ADR-0019). The structure is to hold it without yield
# (ADR-0018). Several scripts check against it, so it lives here.
SHOVE_N        = 515.0  # restrained-push.py asserts this still matches
# The hand at the head's centre, down to the mast foot's seat on deck 1.
SHOVE_LEVER_M  = (HEAD_Z - (DECK_Z + DECK_T)) / 1000.0
SHOVE_NM       = SHOVE_N * SHOVE_LEVER_M
ACCEL_MS2    = 0.5      # comfortable indoor acceleration

# The cap on COMMANDED acceleration, an output of caster-stability.py:
# what keeps the demanded tip angle 1.5x inside the angle the support actually
# has. It is a controller limit, not one physics provides - the motors can
# deliver over five times it, and on v3 the tyres hold to the tip. It stays
# at ADR-0030's figure, which v3's own figure, computed from v3, stands just
# above; caster-stability.py asks for a new copy only if v3's falls below it.
# It bounds braking while reversing too, an emergency stop included.
ACCEL_CAP_MS2 = 2.71
STEP_MM      = 20.0     # cable protectors - the obstacle that actually exists
# The bevelled cable protector ADR-0031 takes as the 20 mm obstacle: a ramp
# each side and a flat top, so 2 x STEP_BEVEL + STEP_TOP long, as
# chassis/sim/rear-drive.py crossed it. ASSUMED: no protector is chosen.
STEP_BEVEL   = 40.0     # each ramp's run, mm
STEP_TOP     = 40.0     # its flat top, mm

# The most any one of the skirt's foot bolts pulls, under the shove on a
# 100 mm hand, from build/fea-skirt-v2.py, which runs only when named.
# skirt-fixing.py sizes the bolt to it.
SKIRT_BOLT_PULL_N = 824.7

# ------------------------------------------------- keeping the copies honest
# Everything from ROBOT_KG down, and SIM_STOP_A by the cliff sensors, is an
# OUTPUT of another script, kept here so a study can run without FreeCAD or
# MuJoCo and without importing four other studies. A copy goes stale the
# moment the geometry moves, and on 2026-09-18 four files were still carrying
# 26.8 kg / 277.0 mm - two generations behind - because nothing ever compared
# them.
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
    "ROBOT_KG": "kg",          # build-layout-v3.py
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
    "SIM_STOP_A": "m/s2",      # sim/accel-brake.py, on v3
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
