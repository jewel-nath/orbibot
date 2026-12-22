# FROZEN. chassis/params.py as it stood when v1 was frozen, after commit
# 119343d. v1's builds read this and nothing live, so a v2 edit to the
# live file cannot move v1. Never edit it: v1's recordings hold its hash.
# See build/v1/README.md.
"""Geometry shared between the chassis layout and the individual parts.

Both build-layout.py and build-spine.py import this, so the dropout slot
cannot be 12mm in one file and 18 in the other.

That is not hypothetical. The layout carried an 18mm slot against a 12mm
axle flat until 2026-09-10 - a slot the axle would simply have spun in,
reacting no torque at all. The numbers below are the single place they live.

Frame: X forward, Y left, Z up. Origin on the floor, on the drive axle.
"""

import math

# ---------------------------------------------------------------- the wheel
AXLE_Z      = 86.5      # fixed by the wheel: TYRE_D / 2
TYRE_D      = 173.0     # ZLLG65ASM250-4096 V2.0, from its drawing
TYRE_W      = 44.0
CAN_D       = 116.0     # motor can
TRACK       = 380.0     # tyre centrelines
MOTOR_KG    = 3.75      # each, from the drawing

# ------------------------------------------------------------- the axle end
# From the vendor drawing, 2026-09-10. Single shaft, bicycle-style dropout.
AXLE_THREAD_D = 16.0    # M16 x 1.5
AXLE_FLAT     = 12.0    # ACROSS FLATS - this is what reacts the torque
AXLE_LEN      = 43.0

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
MAST_FOOT   = 120.0     # the column foot's side, sitting on deck 1
MAST_BOLT   = 45.0      # its bolt pattern, +/-MAST_BOLT in both X and Y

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

# ------------------------------------------------ the mast foot's section
# Until 2026-09-17 the foot was a solid 120 x 120 x 112 block with a typed
# 1.0 kg - no wall, no flange, nothing a printer would make. mast-foot-fixing.py
# therefore had to ASSUME a x1.5 prying factor on the tension bolts, because
# there was no flange stiffness to compute one from. These are that section.
#
# MAST_BOX is what sets prying: the box wall is the T-stub's stem, so the
# clear distance from the wall corner to the bolt is the prying lever. At 76 it
# is 9.9 mm against a 14 mm thick flange-plus-boss, which is why the computed
# factor comes out at 1.00. A smaller box would move the wall away from the
# bolts and put prying back. It is also the limit on bolt access: 7 mm of
# clear radius around each bolt head, which an M6 socket just fits.
MAST_FLANGE_T = 8.0     # base flange, bolted through deck 1 into the spine
MAST_WALL     = 5.0     # box wall - 5 mm is 12 lines at 0.42, so it prints solid
MAST_BOX      = 76.0    # box outer, square, standing on the flange
MAST_BOSS_D   = 26.0    # bolt boss, local thickening at each bolt
MAST_BOSS_H   = 6.0     # above the flange, so the flange is 14 mm at the bolt
MAST_CAP_T    = 20.0    # top cap. The column BUTTS onto it, so it is in
                        # bending across the bore - 6 mm was not close.
MAST_BORE     = 36.0    # cable way through the cap = the column's own bore

# The column that stands on that cap. Here rather than in build-layout.py
# because the cap's thickness is decided by the column's footprint, and
# mast-foot-fixing.py checks it.
COL_SIDE      = 40.0    # 40 x 40 x 2 square tube
COL_WALL      = 2.0

# The bolts cannot clamp PETG: a 6 mm bolt at its usual preload puts ~100 MPa
# under the washer, and PETG yields around 50. So the clamp path is metal
# only - a plain 6061 sleeve through each boss, bolt head and washer on the
# sleeve, sleeve on deck 1. See chassis/studies/mast-foot-fixing.md section 5.
MAST_SLEEVE_OD = 12.0   # 6061 tube, one cut length per bolt
MAST_SLEEVE_ID = 6.6    # M6 clearance, same as the holes below it
MAST_SLEEVE_FIT = 0.1   # clearance per side in the printed boss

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
CASTER_BOLT_D  = 12.0   # M12 stem bolt, clearance hole in deck 1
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
# PROVISIONAL: within 0.1 deg of base-envelope.py's best stem position once a
# swivelling wheel is checked against the bumper, the drive tyres and the
# cliff sensors, and kept here for its front support, which the collision
# case in build-layout.py needs. They stand or fall with the stem caster. ADR-0003 set the count, four, on
# +265 / -200 / +-205, where the stem's boss is off the deck.
CASTER_F     = 215.0    # front pivot, X
CASTER_R     = -185.0   # rear pivot, X
CASTER_Y     = 170.0    # both pivots, +- from the centreline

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
# possible. 3 mm of PETG, and it does not fit the print bed in one piece -
# 540 mm across a 420 mm machine.
DECK_T      = 8.0       # deck 1's ENVELOPE in the model, NOT the sheet
# The sheet itself, ADR-0004. Two names because they are two things: the
# envelope is what the layout reserves in Z, this is what a bolt bears on
# and what conducts. It was typed 3.0 in caster-dropout-fixing.py and
# again in mast-foot-fixing.py until 2026-09-19, and skirt-thermal.py read
# the 8 mm envelope for the deck's conduction, which is neither.
DECK_SHEET_T = 3.0
BASE_XR     = -240.0    # rear edge
BASE_XF     = 300.0     # front edge - longer ahead of the axle, on purpose
BASE_Y      = 250.0     # half width
SKIRT_R     = 150.0     # corner radius, deck 1 and skirt alike
SKIRT_T     = 3.0       # printed wall
SKIRT_Z0    = DECK_Z + DECK_T   # sits on deck 1's top face
SKIRT_Z1    = 250.0     # stops at deck 2 - the waist is the GAP above it

# Base lid plate: preserve the existing waist plate and pedestal dimensions
# in one home so the lid openings cannot drift from the parts they clear.
DECK2_XY = 200.0        # existing square waist tie, also the lid's central opening
DECK2_T = 8.0          # existing waist tie thickness; no change to Deck2
LIDAR_PEDESTAL_R = 35.0 # existing cylinder radius; clears the front ToF
LID_T = SKIRT_T        # solid PETG plate of the study's chosen wall thickness
LID_Z0 = SKIRT_Z1      # proud: preserve the driver's headroom below the rim
LID_Z1 = LID_Z0 + LID_T # ADR-0009 places the LiDAR body at this top face

# THE WHEEL WELLS. Deck 1 is cut back to WELL_Y over +-WELL_X so the tyres can
# pass: the tyre spans Y 168..212 and its top is at Z 173, well above the deck
# at Z 130..138, so the deck cannot be there and cannot bridge over it either.
#
# Typed in THREE files until 2026-09-18 - build-layout.py as a 200 x 110 box at
# (-100, 145), battery-packing.py as WELL_X0/X1/Y, and shell-splitting.py in
# the sentence that explains what stands over them.
#
# They are why the skirt's foot flange does not close: the skirt is out at
# BASE_Y and the deck is back at WELL_Y over this span, so the two side panels
# have air under 41-44% of their feet. build-layout.py measures it per panel.
WELL_X      = 100.0     # half-length of the cut along X
WELL_Y      = 145.0     # the deck edge inside a well

# ------------------------------------------- how the skirt comes apart
# 540 mm across a 420 mm bed, so it is FOUR panels - the fewest that fits
# however it is cut. WHERE they meet is chassis/studies/shell-splitting.py's
# answer: the four ALTERNATE tangent points, where a flat face runs into a
# corner arc. Each panel is then one flat face plus one corner and both its
# seams sit on a line the outline already has.
#
# The corner-centre split leaves MORE bed - 67 mm against 36 - and could not
# be used while the six-sensor ToF ring had FL at (252, 202), all but on the
# front-left arc's own midpoint, and FR mirroring it. The SENSORS picked this
# cut, not the bed. The ring has been two sensors since 2026-09-23, which
# leaves the corner split clear; these seams have not been re-decided.
#
# A cut plane here is just a corner centre's own station, because a fillet is
# tangent at its centre's coordinate: the front face's straight ends at the Y
# of the front corners and the left face's at the X of the rear ones. Inner
# and outer faces are tangent at the same station, so ONE plane cuts the
# whole wall thickness square.
#
# Walked counter-clockwise from the front face, each seam is its axis, its
# station, and the sign of the walk crossing it. A panel keeps what is BEYOND
# the seam it starts at and BEFORE the seam it ends at - two half-spaces, and
# that is the whole of the cut.
SKIRT_SEAMS = [("Y",  BASE_Y - SKIRT_R,   +1),   # front face -> front-left arc
               ("X",  BASE_XR + SKIRT_R,  -1),   # left face  -> rear-left arc
               ("Y", -(BASE_Y - SKIRT_R), -1),   # rear face  -> rear-right arc
               ("X",  BASE_XF - SKIRT_R,  +1)]   # right face -> front-right arc
# Panel i runs from seam i to seam i+1 and is named for the FLAT FACE it
# carries; the corner arc running into that face comes with it.
SKIRT_PANELS = ["L", "B", "R", "F"]

# The seam itself, built like the old tower's and for the same reason: ADR-0002
# approved removable panels, so it has to come apart. A vertical strip of wall
# stands inboard at each seam and the next panel simply overlaps it, so every
# panel lifts STRAIGHT UP off deck 1. That is what lets a ring of four close
# at all - a lap that had to slide round the ring could never take its last
# panel.
#
# The strip is in two parts, and the tower's was not until 2026-09-18. Its
# ROOT, on its own panel's side of the seam, springs from the wall's own inner
# face, so it is joined to the panel that carries it. Its NOSE, reaching past
# the seam, steps back by the printed fit - that step IS the clearance the
# next panel slides over. Offset the whole strip by wall+fit, as the tower's
# was, and it floats free of the panel it belongs to.
# It sits at the seam each panel STARTS at, not the one it ends at. A panel is
# one flat face plus the corner running into it, so the end seam is at the far
# end of that flat and points ALONG the panel's long axis, while the start
# seam is at right angles to it. Either way the nose projects 15 mm; on the
# start seam those 15 mm land on the SHORT side, which doubles the worst
# panel's room on the bed - 30 mm square rather than 15.
SKIRT_LAP        = 15.0   # the strip reaches this far each side of the seam
SKIRT_SPIGOT_FIT = 0.2    # clearance per side, printed

# How a panel is held down. The mast cover hangs off the COLUMN; nothing reaches
# the skirt, which stands on deck 1 and on nothing else, so its fixing has to
# be at its foot. A 3 mm wall standing on a deck edge offers a 3 mm land -
# a line, not a joint - so each panel turns an inboard flange at the bottom
# and is screwed down through that.
#
# It costs nothing in print orientation: a panel prints STANDING, so the
# flange lies flat in the first layers rather than overhanging, and an 18 mm
# foot under a 112 mm wall is the bed adhesion that wall wants anyway.
#
# It does cost deck 1 area - SKIRT_FLANGE off the usable floor all the way
# round, in the band Z SKIRT_Z0 .. SKIRT_Z0 + SKIRT_FLANGE_T. build-layout.py
# checks what that fouls rather than assuming it fouls nothing.
#
# The spigot starts ABOVE the flange so the two flanges can butt at a seam
# without the nose landing on one.
#
# WHAT IS NOT MODELLED: the screws, and any boss, insert or hole for them -
# here as everywhere else in this model.
SKIRT_FLANGE   = 15.0   # inboard, from the wall's inner face
SKIRT_FLANGE_T = 3.0

# And the same answer at the TOP, for the lid. ADR-0009 chose it: a lid laid
# on the wall's top edge has the same 3 mm land the foot was given a flange
# to escape, so the skirt turns a second inboard flange and the lid lands on
# 18 mm instead of 3. It is a SEAT, not a lip on the lid: a lid piece prints
# flat where a panel prints standing, so a lip would overhang where this does
# not - it lies in the last layers of a standing panel exactly as the foot
# lies in the first.
#
# It fits in the band an INSET lid could not have had. The driver is the only
# thing in it and stands 17.0 mm off the wall's inner face, so 15 clears it by
# 2.0 - the part whose 1.70 mm ruled the flush lid out permits its seat.
#
# The spigot stops BELOW it, as it starts above the foot flange and for the
# same reason: the seam strip laps 15 mm into the NEXT panel, and a strip
# still standing at Z 250 would be inside that panel's seat. Between the two
# flanges is the only height a lap can have.
SKIRT_SEAT   = 15.0     # inboard, from the wall's inner face
SKIRT_SEAT_T = 3.0

# ------------------------------------------------------------- the mast cover
# 04B / Warm Simple, owner-approved 2026-09-16 (ADR-0002): a slim straight
# square cover, 52 mm outside, round the 40 mm column, in three removable
# segments with a grey cable channel down the back. It replaced a tower on
# 2026-09-23 - a shell tapering from 280 to 180 mm, with ribs, two shelves and
# the electronics inside, drawn before 04B and never matching it.
#
# It hangs off the COLUMN and starts ABOVE the LiDAR band, so nothing but the
# bare tube crosses the scan plane. How a segment holds on is NOT drawn: no
# clip, screw or insert is modelled.
MAST_COVER_W    = 52.0   # outside, square - the 04B brief's figure
MAST_COVER_T    = 2.5    # 4 walls at a 0.6 nozzle
MAST_COVER_R    = 6.0    # outside corner radius
MAST_COVER_Z0   = 320.0  # the top of the LiDAR band
MAST_COVER_N    = 3      # segments, as 04B draws them
MAST_COVER_SEAM = 1.0    # gap between two segments
# The cable channel on the rear face: a plate standing proud on two legs.
MAST_CHANNEL_W, MAST_CHANNEL_D = 16.0, 6.0
MAST_CHANNEL_T, MAST_CHANNEL_LEG = 2.0, 1.5

# ------------------------------------------- the exterior above the skirt
# The column, the head and what hangs off them. Typed in build-layout.py AND
# scale-drawing.py until 2026-09-18 - thirteen figures in two files, agreeing
# by luck rather than by construction, exactly as the base outline did before
# it moved here. The drawing exists so a ratio can be read off the page rather
# than believed, and it cannot do that while it draws a robot of its own.
COL_Z0      = 250.0     # column foot, on deck 2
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
HEAD_L, HEAD_W, HEAD_H = 55.0, 195.0, 210.0   # 7in panel + bezel + shell
# The head's tilt, its only degree of freedom, in degrees. -20..+10 since
# ADR-0010: that still covers both faces above, and 30 deg of sweep instead
# of 40 is a quarter less energy for the end stops to take. It was -25..+15,
# typed separately in build-layout.py and tilt-yoke.py.
HEAD_TILT   = (-20.0, 10.0)
# The shell's outer edge radius. Its faces are flat only inside it, so a
# stop has to catch a face within HEAD_H / 2 - this of the axis.
HEAD_EDGE_R = 10.0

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
FORK_PLUG_FIT = 0.2     # per side, spigot to bore
FORK_CABLE_D  = 20.0    # cable way up through the plug
# yoke-fork.py section 9: smaller flange retains 3x PETG plate screen.
FORK_SWEEP_MIN = 1.90   # yoke-fork.py: preserve pre-lightening clearance
FORK_PLUG_W   = 100.0   # independent of the printed fork plate width
# yoke-fork.py section 9: two levels, four faces; real couple is 44 mm.
FORK_CROSS_END = 8.0    # hole centres inset from both spigot ends
FORK_CROSS_N   = 8      # two bolts per level for each horizontal axis
FORK_CROSS_LE  = 6.0    # full M4 thread, blind bottoming tap
FORK_CROSS_DP  = 7.3    # total drill/runout envelope; 0.5 cable ligament
FORK_TAP_D     = 3.3    # M4 pilot; threads represented by drilled bores
FORK_CROSS_D   = 4.5    # clearance in the column wall only
# The tilt bearing. NO BEARING IS SELECTED and no drive is selected either, so
# this is a hole of a plausible size rather than a fit, and nothing is
# computed from it. It is here so the part has a bore instead of a promise.
FORK_BORE_D   = 16.0
FORK_BOSS_D   = 34.0
# M4, from yoke-fork.py: 414 N per bolt at a 515 N shove against 3565 N
# of proof. The sleeve is there for ADR-0007's reason - the tension has
# to stand in metal, so the PETG only sees the washer capping its hole.
FORK_BOLT_D     = 4.0
FORK_SLEEVE_OD  = 8.0   # 6061 tube, one cut length per bolt
FORK_SLEEVE_ID  = 4.5   # M4 clearance
FORK_SLEEVE_FIT = 0.1   # clearance per side in the printed pocket

# Slamtec A1M8, on its pedestal in the waist between the lid and the mast
# cover, where nothing but the column crosses the scan plane. This is why temi, Pudu
# and Keenon all have a narrow band here - it is the LiDAR, not styling.
LIDAR_X     = 245.0     # far enough forward that the column hides little
LIDAR_R     = 48.4      # A1M8 body
# ADR-0009, 2026-09-22: the body was at Z 250, which is the skirt top and so
# the LID's own plane. A hole big enough for the 70 mm pedestal is not big
# enough for the 96.8 mm body standing on it, so the lid would have been solid
# where the body is. Raised 3 mm, clearing the lid's top face. The pedestal
# grows with it - build-layout.py derives its height - and so does the scan
# height, which no requirement sets tighter than "about 290".
LIDAR_Z0    = 253.0
LIDAR_Z1    = 308.0
# The A1M8's scan plane, about 40 mm up its body. build-layout.py and
# deck1-packing.py each derived it for themselves until 2026-09-23.
SCAN_Z      = LIDAR_Z0 + 40.0

D435_L, D435_W, D435_H = 25.0, 90.0, 25.0     # RealSense D435 body
DEPTH_CAM_Z = 1050.0    # fixed to the column, looking forward and down

# The bumper hangs below deck 1's front edge, between the front casters. It is
# what turns the forward-collision case from marginal to comfortable: 0.8 m/s
# into a rigid wall is 6.4 m/s2 in 50 mm, but 30 mm of bumper travel makes it
# ~4.0, and the front support needed falls in the same ratio - build-layout.py
# prints both figures.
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
# Z 138..207 band runs through the rear ToF sensor's body, and
# deck1-packing.py checks that it stops short of it. That move is the
# adopted position, so it is the one modelled.
#
# The tray is split out because its mass sits ON the deck while the cells sit
# a layer and a half above it. One uniform box puts the whole 2.82 kg at
# Z 172.5; the tray at Z 139.5 and everything else at Z 174 give 171.55. The
# study had it at 174, which charged the tray's own weight to the cells.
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
# whole clearance story: the driver stands on its narrow side from the deck
# top at Z 138 and the skirt closes at Z 250, so 97 left 15 mm of headroom
# and the real 110.30 leaves 1.70 - before any cable bend radius. It fits. It
# is not a clearance.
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
# placed them. The PC is the owned SER5 Pro and its mass is recorded: 126 x
# 113 x 40 on 2.5 mm feet, 455 g. The shelf over it and the power block are
# RESERVED boxes at ASSUMED masses - nothing in either is selected, and the
# power block's box is the wrong shape for its parts (power-block.md).
PC_X0, PC_X1 = 105.0, 231.0
PC_Y0, PC_Y1 = -168.0, -55.0
PC_H     = 45.0         # from the deck top
PC_KG    = 0.455
SHELF_Z0, SHELF_Z1 = 190.0, 240.0   # hub, ESP32, IMU, USB-CAN, brackets, cabling
SHELF_KG = 0.77
POWER_X0, POWER_X1 = 105.0, 228.0
POWER_Y0, POWER_Y1 = 95.0, 200.0
POWER_H  = 70.0         # from the deck top
POWER_KG = 0.90

# Its ELECTRICAL rating is NOT here, it is in chassis/vendor_specs.py. This
# file is hashed whole by paths.value_hash, so every addition to it marks
# every FreeCAD recording stale and asks for a rebuild that rewrites tracked
# .FCStd binaries. That price is worth paying for a number the CAD reads and
# is pure cost for one it does not, so what the CAD reads lives here and
# filed vendor data lives there.

# ------------------------------------------------- the drive requirement
# What the drivetrain has to deliver, used by drive-check.py. These three are
# OUTPUTS of build-layout.py, copied back here so the drive check and every
# study can run without FreeCAD. build-layout.py calls stale() on them at the
# end of its own run - see the bottom of this file - so a geometry change
# cannot leave them behind quietly.
ROBOT_KG     = 25.02    # modelled mass, including the solid PETG lid plates
CG_MM        = 262.18   # modelled CG height, build-layout.py
CG_X_MM      = 12.24    # modelled CG, fore/aft of the drive axle

# The PACKED robot: the model with whatever deck1-packing.py still proposes
# to move. Since the mast migration on 2026-09-23 it proposes nothing - the
# model carries the battery and the electronics itself - so these equal the
# three above until a new proposal is added there. Outputs of print-plan.py,
# which checks them; deck-load.py checks PACKED_MARGIN.
PACKED_KG    = 25.02
PACKED_CG_MM = 262.17
PACKED_CG_X  = 12.24
PACKED_MARGIN = 157.24  # worst all-heading support margin, deck-load.py
ARM_ALLOW_KG = 5.0      # the brief's allowance for a future robot arm
ROLL_MU      = 0.18     # rubber on low-pile office carpet
TARGET_MS    = 0.8      # the brief's cruise speed

# The mast foot's design moment, an OUTPUT of chassis/studies/deck-load.py copied
# back here so build-spine.py can check the spine against it. A push at head
# height is bounded while the robot is free to tip, but the bound is a RANGE:
# the support polygon is not a circle and a caster trails whichever way it last
# rolled, so the robot goes over at MAST_TIP_N in its least stable heading and
# resists up to MAST_TIP_MAX_N in its most stable one. Stability uses the
# first; structure has to survive the second. The x2 is for a shove rather than
# a steady lean and IS an assumption. Nothing here covers a restrained push -
# against a wall, on a sill, or pulling down on the head.
MAST_TIP_N     = 32.2   # least stable heading: the robot tips here first
MAST_TIP_MAX_N = 62.3   # most stable heading: the most it can be pushed
MAST_DESIGN_NM = 132.3  # at the foot, that larger push x2
# The restrained shove, from chassis/studies/restrained-push.py: a 75 kg adult on
# shoes at mu 0.7, pushing a robot that CANNOT tip because there is a wall
# behind it. It is not an accepted design load - it is the case that
# escapes the tipping bound above, and it is still open. Three scripts
# check against it, so it lives here rather than in each of them.
SHOVE_N        = 515.0  # restrained-push.py asserts this still matches
SHOVE_LEVER_M  = 1.062  # hand at Z 1200 down to the foot seat at Z 138
SHOVE_NM       = SHOVE_N * SHOVE_LEVER_M
ACCEL_MS2    = 0.5      # comfortable indoor acceleration

# The cap on COMMANDED acceleration, an output of caster-stability.py:
# what keeps the demanded tip angle 1.5x inside the angle four casters actually
# have. It is a controller limit, not one physics provides - the motors can
# deliver about seven times it. deck-load.py typed its own copy of this until
# 2026-09-18, by which point the copy said 2.75 and the audit said 2.70.
ACCEL_CAP_MS2 = 2.61
STEP_MM      = 20.0     # cable protectors - the obstacle that actually exists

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
    "ROBOT_KG": "kg",          # build-layout.py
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
