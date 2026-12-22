"""Settings the OWNER has decided, as numbers a study can read.

Importable: no CAD, no file reads, no printing.

Three files carry numbers and they are not the same kind of number:

  params.py        GEOMETRY the CAD is built from. Hashed by value, so every
                   addition marks the build recordings stale.
  vendor_specs.py  what a SUPPLIER DOCUMENT states, quoted not derived.
  decisions.py     what the OWNER CHOSE, which is neither. A cap on a driver
                   register is not a property of the driver and not a
                   dimension of the robot.

Each entry names the ADR that decided it. A value here is a decision, so it
changes when the owner changes it and not when a study finds something.

Hashed by value into the model fingerprint of a layout built from it,
because a build reads its DXF conventions here: adding or changing an entry
marks that layout's recording stale (paths.model_fingerprint). v2 is frozen
and reads its own copy in build/v2/frozen/, so an edit here does not move it.
"""

# --- ADR-0006, 2026-09-22 ------------------------------------------------
# The pack stays 8S1P. 12S was priced by pack-architecture.py and rejected:
# it needs a different BMS, a different charger and both DC-DC converters,
# and the 20 V floor that was its last argument turned out to be a BMS
# cutoff setting rather than a consequence of the series count.
PACK_S = 8

# CANopen 2014h / RS485 2063h, the driver's RATED output current per channel.
# vendor_specs.DRV_RATED_A is 15.0 and the register's range stops there; this
# is what it is SET to. 10.4 A is 2.40C on this pack through the filed curve
# at the working Kt, inside the cell listing's own 2C-3C band. Over
# drive-check's 9.11 N.m square step it holds 1.30x at the working Kt -10 %,
# and only 1.03x at the motor drawing's 1.0 N.m/A -10 %: the motor's torque
# per amp of driver current is UNMEASURED (vendor_specs.py), and the
# locked-wheel bench test in docs/validation-plan.md measures it.
#
# NOT the conservative 8.30 A that lands exactly on 2C: its 16 % margin is
# against the working Kt's nominal, and at -10 % that is 4 % against a worst
# case which is itself statically indeterminate.
DRV_CAP_A = 10.4

# CANopen 2012h, the overload FACTOR as a percentage of rated, range 0-300,
# and 2015h, the MAXIMUM output current per channel, in amps. Both set by
# ADR-0031, 2026-10-07, closing the hole ADR-0006 left open:
# vendor_specs.DRV_OVLD_PC is 200 % for DRV_OVLD_S seconds by default, so
# capping 2014h alone does not bound what a channel draws on a transient.
#
# Each channel peaks at 12.9 A at most, which is 124 % of the 10.4 A above.
# With the working Kt 10 % high, 12.9 A x Kt is the motor's rated 18 N.m peak,
# and layout v3's nose rule is a moment against that: m g d >= 2 x I_peak x Kt
# x 1.1. That Kt is UNMEASURED: caster-stability.py prints the rule from the
# drawing's 1.0 to about 1.8 N.m per driver amp, and ADR-0033 sets the peak
# from the weighed CG and the bench test's measured torque per amp.
#
# 2015h is set as well because no filed document says whether 2012h applies
# to the CONFIGURED rating or the hardware's 15.0 A, where 124 % would be
# 18.6 A; 2015h clamps either way. So a study takes the peak as the LOWER of
# DRV_CAP_A x DRV_OVLD_PC_SET / 100 and DRV_PEAK_A_SET. It is a setting, not
# a measurement: nothing is written to a driver yet, and the locked-wheel
# bench test in docs/validation-plan.md confirms the driver clamps there.
DRV_OVLD_PC_SET = 124
DRV_PEAK_A_SET = 12.9

# The BMS's low-voltage cutoff, in volts PER CELL. A minimum, not a choice:
# at 2.8 the pack's loaded terminal clears the driver's 20.0 V minimum by
# 1.20 V even at the full uncapped peak, and at power-block.py's 2.5 V knee
# it sits 1.20 V UNDER. What cutoff is actually set, and what it costs in
# usable capacity, is open - no discharge curve is filed.
BMS_CUTOFF_MIN_V_CELL = 2.8

# The pack's main fuse mounts ON the battery terminal, not in the power
# block. deck-bonding.py requires it at the pack: a short from the pack's own
# positive post to the deck bypasses anything downstream. fuse-families.py
# found MRBF is the family built for that and the only one that both breaks
# the fault and costs the tray nothing.
#
# It names a FAMILY, not a part. Nothing is selected and nothing is bought.
PACK_FUSE_AT_POST = True
PACK_FUSE_FAMILY = "MRBF terminal"

# --- ADR-0007, 2026-09-22 ------------------------------------------------
# How a bolt gets its thread where the host is PETG. Not an insert: a 6061
# COMPRESSION LIMITER through the plastic, so the clamp path is metal and
# the preload never touches the polymer.
#
# shell-fixing.py found no bolt size taps a 2.5 mm shell wall and an insert
# does not improve with size, which put every PETG joint above the skirt at
# about a quarter of a class 8.8 bolt's proof load. insert-test.py then found
# the sustained figure is about a third of THAT, because PETG creeps. A
# sleeve removes the whole question: mast-foot-fixing.py already uses one and
# runs 2.6x under the 6061 yield at a FULL preload.
#
# The cost was stated and accepted: a sleeve needs a nut on the far side, so
# the joint has to be reachable from both, and it puts a fastener head on a
# surface ADR-0002 approved for its appearance.
#
# It is a SCHEME, not a part. No sleeve length, bolt size or head type is
# selected, and the joints that cannot take one are named in ADR-0007.
SHELL_FIX_SCHEME = "6061 sleeve"

# Where a sleeve cannot reach - a closed section with no inside - the answer
# stays the rivnut shell-fixing.py already priced at a full preload. That is
# not a separate decision; it is what the scheme reduces to in metal.
SHELL_FIX_BLIND_METAL = "rivnut"

# The tilt yoke is PRINTED, not machined. part_mass.py has excluded it since
# it was drawn because its "material never stated"; that is now decided.
#
# It is the cheaper and more repairable of the two and it keeps the head
# interface a printed part, which ADR-0002's modular construction wants. What
# it costs is not yet computable: the modelled yoke is a lumped 30 x 120 x
# 120 box, so its 432 cm3 is a placeholder volume rather than a design, and
# under part_mass.py's own rules that box spans 0.202 kg at 25 % infill to
# 0.549 kg solid against the 0.150 kg placeholder. All of it sits at Z 1150.
#
# part_mass.py is NOT edited to match. Its EXCLUDED note is a value inside
# the model fingerprint - changing the string alone moves part_mass.py's
# hash and marks every build recording stale - so it is closed by the
# deliberate CAD migration, not by this decision.
YOKE_MATERIAL = "PETG"

# --- ADR-0008, 2026-09-22 ------------------------------------------------
# The tilt axis moves onto the COLUMN CENTRELINE. It was drawn 45 mm behind
# the head in a rear bracket, and the head's centre of mass is 4.96 mm off
# the column line - so the pivot was put 45 mm away from a load that was
# already over it. tilt-yoke.py: that costs 0.644-0.694 N.m of holding torque
# across the whole tilt range; on the column line it is 0.045-0.097, a factor
# of ten.
#
# NOT through the centre of mass itself. Perfectly balanced, the moment
# changes SIGN through the range - the head wants to fall forward at one end
# and backward at the other, so there is no rest position and backlash shows
# as slop. A small consistent pull is easier to live with than zero.
TILT_AXIS_X = 0.0

# The tilt drive is BACK-DRIVABLE. A shove on the head's edge is 54.1 N.m
# about this axis; self-locking does not remove that load, it only chooses
# which part absorbs it, and a gearbox that holds 54.1 N.m would sit at
# Z 1150 where mass costs most. Let the head turn.
#
# This only works because TILT_AXIS_X moved: a back-drivable head that is not
# balanced droops whenever it is not powered. At 0.05-0.10 N.m gearbox
# friction holds it, so no brake and no worm.
#
# It puts the load on the END STOPS instead, and those are NOT designed.
# Compliant stops are what this decision implies and nothing has sized them.
TILT_DRIVE_SELF_LOCKING = False

# The fork bolts to a machined 6061 top plug: a spigot DOWN INSIDE the column
# tube, bolted through its walls, presenting a flange at the column top.
#
# tilt-yoke.py reported that every socket deep enough to carry the moment
# started inside ColumnShroud. That was true of a socket on the OUTSIDE of
# the tube. The shroud is a shell around the column, so a spigot inside the
# 36 mm bore never meets it - the clash was with the wrong surface. And a
# stub projecting UP does not work either: yoke-fork.py found the head's own
# tilt sweep already reaches Z 1091.46, which is 1.46 mm above the column
# top, so there is nothing to project into.
YOKE_COLUMN_JOINT = "6061 top plug, spigot inside the tube"

# What the fork needs the column top to come down to, in mm of COL_TOP_GAP.
# APPLIED 2026-09-22, the last of the queued CAD migrations. 128.5 buys 20 mm
# of clear space under the head's sweep - 19.96 in the built model, the 0.04
# being the rounding of a parameter held to the half-millimetre; the D435 at
# Z 1050 caps it near 133.5, so the window is narrow.
#
# It cost what ADR-0008 said it would: the arm from the column top to the tilt
# axis went 110 to 128.5, so the moment a shove puts into the joint rose 17 %,
# 56.6 to 66.2 N.m. What it bought back was not asked for - a column 18 mm
# shorter is 7 % stiffer, 25.6 to 27.4 N/mm, and its 0.02 kg came off the
# tallest part of the robot.
COL_TOP_GAP_WANTED = 128.5


# --- ADR-0009, 2026-09-22 ------------------------------------------------
# The LiDAR body RISES 3 mm, out of the lid's own band. base-lid.py found
# that a hole big enough for the part reaching the lid is not big enough for
# what that part CARRIES: the pedestal's opening is 70 across, and the
# Lidar_A1M8 standing on it is 96.8 and runs Z 250..305 - it starts AT the
# lid plane, so a proud lid at 250..253 would be solid from r 35 to r 48.4
# with the body already there.
#
# The alternative was opening the hole to 96.8. Rejected on two counts: it
# costs 35 cm2 more sky in a compartment the lid exists to CLOSE - and
# skirt-thermal.py puts 60 C in a 25 C room with the top open, by the stack
# alone through the inlet the wells leave - and it leaves the lid standing
# clear of the pedestal all round, so fastener-scheme.md's hostless pedestal
# joint would stay hostless even after the lid is drawn.
#
# APPLIED to params.py on 2026-09-22, in a migration narrow enough to review:
# this one number and the rebuild it forces. COL_TOP_GAP_WANTED is NOT in it -
# that moves the column top, the yoke and the head, and bundling the two would
# have made a one-number change unreviewable inside a large diff.
#
# It carried the pedestal and the scan height with it, as expected:
# LIDAR_SCAN_Z is 293 now and deck1-packing.py derives it from LIDAR_Z0
# instead of typing it. The pedestal grew 112 to 115 mm and the model went
# 25.46 to 25.47 kg, which rippled into 36 figures across 8 documents.
LIDAR_Z0_WANTED = 253.0

# The lid gets a SEAT, and it is a flange on the SKIRT rather than a lip on
# the lid. The skirt is a 3 mm wall, so a lid laid on its top edge has a
# 3 mm land - and params.py already refuses exactly that reasoning at the
# skirt's FOOT, in the comment that gave every panel its 15 mm inboard
# flange. The same answer at the top is a ring 263 cm2 and 0.100 kg in 3 mm
# PETG, landing in Z 247..250.
#
# The driver decides this one too, as it decided flush against proud: it is
# the only thing in that band and it stands 17.0 mm from the skirt's inner
# face, so a 15 mm flange clears it by 2.0 mm. The part that ruled the flush
# lid out on 1.70 permits its seat by 2.0.
#
# A lid-side lip was the alternative and is unpriced: a lid piece prints
# flat where a skirt panel prints standing, so a lip overhangs where the
# skirt's foot flange does not.
LID_SEAT = "top flange on the skirt, reaching SKIRT_LAND in"


# --- ADR-0010, 2026-09-23 ------------------------------------------------
# The tilt range narrows to -20..+10, and it lives in params.py as HEAD_TILT
# because the CAD sweeps it. tilt-stops.py priced three ways past the end
# stops' give and this is the one that costs no part: params.py already put
# a seated face at -17 and a standing one at +9, both inside. 30 deg of sweep
# instead of 40 is a quarter less energy for the stops.
#
# The end stops BEAR ON THE PLATE, not on the arms. With the head held on its
# stop, tilt-stops.py section 7 found a stop on the arms takes the printed
# arm root to 1.59x against its 3x target; bearing on the plate, the arms
# carry only what yoke-fork.py sized. The column-top joint carries the held
# head's whole lever either way. NOT designed: no feature, no material and
# no travel is chosen by this.
TILT_STOP_BEARS_ON = "plate"

# The stops are built for the JOINT'S CAP, not the held push: a stop sized
# only to hold the push needs the whole 30 deg range as give to take a shove
# (tilt-stops.py section 5), so the realistic peak is near the cap - 2333 N
# on the shorter lever. Posts 80 mm wide along Y. That sets how far the plate
# grows, params.FORK_PLATE_XR/XF. NOT designed: the post's material, give,
# root and joint to the plate; nor whether the plug flange grows under it.
TILT_STOP_PEAK = "joint cap"
TILT_STOP_POST_W = 80.0


# --- ADR-0011, 2026-09-24 ------------------------------------------------
# The head tilts on a MOTOR, and software decides the angle: the robot tilts
# itself on a decision from its camera, through ROS 2. That keeps what
# dropping the lift relied on - the tilt alone reaches a seated face at -17
# deg and a standing one at +9 - for a remote caller, not only for someone
# standing at the robot.
#
# ADR-0008 still stands: the drive is BACK-DRIVABLE, so a shove turns the
# head to its stops. A shove on the head's edge is 54.1 N.m about the axis,
# far past anything a small geared motor is built to be driven by, so a SLIP
# CLUTCH sits between the motor and the head. It slips above what holding and
# moving the head need and below what the gears take. The owner confirmed the
# geared motor and the clutch over a direct-drive gimbal motor, which holds
# only while powered, and a servo without one, which reverses ADR-0008.
#
# The angle sensor reads the HEAD, not the motor, so a slip cannot lose the
# angle.
#
# Nothing is selected: no motor, gearbox, clutch, bearing or angle sensor.
# The mechanical interface is a drive that takes a position command and
# reports the angle; the ROS 2 side is a later phase.
TILT_DRIVE = "geared motor"
TILT_COMMAND = "software: camera and ROS 2"
TILT_DRIVE_PROTECTION = "slip clutch"
TILT_ANGLE_SENSOR = "head side of the clutch"

# --- ADR-0012, 2026-09-24 ------------------------------------------------
# The mast's overturning moment reaches the spine through METAL only. The
# column runs down through the mast foot to a 6061 plug and base flange on
# deck 1, joined to the tube by radial cross bolts as the column-top plug is,
# and the four mast bolts pass through that flange, deck 1 and the spine.
# The PETG foot leaves the load path; what is left of it is a shroud.
#
# Until now the column BUTTED onto the PETG foot's cap, which carries no
# moment, and under the 515 N restrained shove the foot's box wall is at
# 1.4x across its layers (mast-foot-fixing.py section 7). The price is a
# longer free column, fixed at the deck rather than at a base the butt joint
# never provided, so the stiffness column-stiffness.py reports will fall.
MAST_COLUMN_JOINT = "column to deck 1 on a 6061 base plug"

# The mast bolts go THROUGH the spine to a nut, not into a tapped thread. The
# 6 mm spine is 1.0 x D of engagement at M6, which strips at 1.10x to 1.32x
# of a full preload depending on the area factor taken; a nut gives the full
# preload and holds the joint against separation under the shove
# (mast-foot-fixing.py). The price is a spanner under the spine, from below,
# whenever the mast comes off.
MAST_FOOT_BOLTING = "through-bolt + nut"

# What the base plug has to reach, set at the load-path phase's gate on
# 2026-09-25 and kept by ADR-0018: its weakest link at 3x in the design case,
# and the restrained shove HELD, from any heading. The shove is the most a
# standing adult can push, and a wall with a stop behind a caster too tall to
# climb reaches it as a pinned base does (ADR-0019), so holding it without
# yield is the requirement; the design case keeps the 3x screen the printed
# parts use.
# Every link counts: the cross bolts' bearing in the tube wall, the tube's net
# section at their holes and at the cable window, the spigot, the flange and
# the mast bolts. mast-foot-fixing.py prints each one against these.
MAST_PLUG_MIN_DESIGN = 3.0
MAST_PLUG_MIN_SHOVE = 1.0

# --- ADR-0019, 2026-09-26 ------------------------------------------------
# The plates the mast's couple crosses on its way to the floor - deck 1, the
# spine, the dropouts, the tie brackets and the plug's flange - answer to the
# plug's pair, in the base FEA's far field: 3x in the design case and the
# restrained shove held without yield. One rule for the whole load path.
# fea-base-v2.py prints each of v2's plates against these, and the chassis
# plan's step v3.9 holds v3's to them in v3's own base FEA.
BASE_PLATE_MIN_DESIGN = 3.0
BASE_PLATE_MIN_SHOVE = 1.0

# --- ADR-0013, 2026-09-24 ------------------------------------------------
# The bumper is a SPRUNG BAND: 04B's dark band across the front and round
# the corners, on guided slides with return springs and switches, its face
# standing proud of the skirt at rest by its whole working travel.
#
# The travel is a REQUIREMENT, not a parameter to trade. On v3 the forward tip
# does not rest on it - no rigid wall puts the robot over forward at the
# cruise cap - but its stop is what would keep the rear tyres down for an
# instant in a hit, and this travel, braking evenly on its own, falls a
# little short of the stop that takes (caster-stability.py). The bumper phase has to show this much stroke on
# the solids, with nothing rigid met before the band has used it.
BUMPER = "sprung band, guided slides, switch sensing"
BUMPER_TRAVEL_MIN = 30.0     # mm of working travel, the owner's requirement

# --- ADR-0014, 2026-09-24 ------------------------------------------------
# The closed base is cooled by a FAN BLOWING IN through a filter. The box is
# then slightly pressurised, so air leaves by the foot gap at the wheel wells
# instead of entering there with the floor's dust. vent-options.py prints
# why: by the stack alone the foot gap holds any passive opening above the
# sealed band's low end, though with the walls in parallel every lid vent
# beats sealing; only forced air gets near the mini PC's assumed intake
# limit. The rear guards (ADR-0032) narrow that outlet: the flow a rise
# needs is unchanged, but the outlet's share of the fan's pressure grows.
# vent-options.py prints each figure.
#
# Nothing is selected: no fan, filter, grille or position. vent-options.py
# sizes the airflow; the fan's own curve through its opening is not known.
COOLING = "filtered intake fan"
COOLING_PRESSURISED = True

# --- ADR-0015, 2026-09-24 ------------------------------------------------
# How a joint into PETG is made, by what it carries. A joint that CARRIES A
# CLAMP keeps ADR-0007's 6061 sleeve, with a nut or a rivnut at the far end -
# SHELL_FIX_SCHEME above, unchanged. A PETG-to-PETG joint that only LOCATES a
# cosmetic part - a lid plate on its seat, the cable channel on the cover, a
# sensor cover - takes a brass heat-set insert, because a sleeve and a nut
# there buy a preload nothing asks for. A mast-cover segment is neither: its
# thread is a rivnut in the column (SHELL_FIX_BLIND_METAL) and the PETG only
# takes the head. Each joint's class is set joint by joint when the fixings
# are drawn; a lid that ties the side panels' top edges would be clamped.
PETG_FIX_CLAMPED = SHELL_FIX_SCHEME
PETG_FIX_UNCLAMPED = "M3 heat-set insert"
# PROVISIONAL, until the insert coupon. insert-test.py predicts an M3 insert
# in PETG strips near 0.42 N.m at first tightening and holds about 0.14 N.m
# once the plastic has crept. The owner set half the strip torque - the rule
# the tapped-spine option used - which is still above the crept hold, so the
# coupon keeps its creep test as well.
INSERT_M3_TORQUE_MAX_NM = 0.2

# --- ADR-0016, 2026-09-24 ------------------------------------------------
# Who makes the parts, and the conventions the v3 outputs follow.
# Printed: on the owner's own Bambu Lab P2S since ADR-0028 - part_mass.BED,
# 0.4 mm nozzle, enclosed - selected, not yet bought. Metal: a fiber-laser
# service for the 6 mm 6061, not yet engaged; ADR-0017 took deck 1 to 6 mm,
# which left no 3 mm plate to cut.
PRINTER = "Bambu Lab P2S, the owner's"
METAL_CUT = "fiber laser, 6 mm 6061"
# One DXF per part, 1:1 in millimetres, closed outlines and true circles, the
# cut on one layer. A hole smaller than the plate is thick, and every tapped
# hole, is drilled after cutting and marked so, rather than laser-cut.
DXF_VERSION = "R2000"
DXF_UNITS = "mm"
DXF_CUT_LAYER = "CUT"
# Tolerances to design to. The laser holds its outline to CUT_TOL; a new
# printed PETG clearance or sliding fit leaves PETG_FIT per side. The fits
# params.py already names keep their values until the fit coupon settles
# them - among them the sleeve pockets at 0.1 per side, which LOCATE a sleeve
# rather than let it slide.
CUT_TOL_MM = 0.1
PETG_FIT_MM = 0.2

# How v2 and v3 are built. One module per part family returns named solids
# from params.py, and one assembly script adds them, checks them and writes
# every output. v1 and v2 are FROZEN: each builds from a snapshot of its own
# inputs, in build/v1/ and build/v2/frozen/, so params.py is v3's without
# moving either.
# FreeCAD scripting stays; ADR-0005's build123d stays proposed.
V2_BUILD = "part modules + assembly"
V1_FROZEN = True
CAD_TOOLCHAIN = "FreeCAD scripting"

# --- ADR-0020, 2026-09-26 ------------------------------------------------
# The lid is STRUCTURAL: clamped to every skirt panel's top edge through its
# seat, so its joints are the clamped class above. skirt-loads.py priced the
# runs over the wheel wells, where a side panel's foot has no deck: a strip
# of deck 1 outboard of the tyre fills the foot gap the fan's air leaves by,
# and the bare cantilever reaches yield under the shove. Held at its top as
# well as its foot, a wall carries far less at its foot, and the lid can take
# a wall's reaction round to the side walls.
LID_TIES_SKIRT = True
LID_FIX = PETG_FIX_CLAMPED
# The lid stays PROUD, on the skirt's top edge and its seat, as ADR-0009 drew
# it. An inset lid would clear the driver by 0.70 mm, under a print's and a
# sheet's tolerance, where the proud one keeps 3.70.
LID_PROUD = True
# What a skirt panel holds: the restrained shove, params.SHOVE_N, spread on a
# hand this wide, anywhere on the skirt, without yield (ADR-0018's rule).
SKIRT_PUSH_WIDTH_MM = 100.0
SKIRT_PANEL_MIN = 1.0

# --- ADR-0022, 2026-09-27 ------------------------------------------------
# A caster's wheel trailing toward a wall reaches past the lid's outline and
# holds the base off the wall, so the base tips back about that wheel until
# something higher meets it. It is to be the lid, which is built to take a
# wall's reaction, and never the head: the rear casters stand inboard
# (params.CASTER_PAIRS' rear pair) so that it is. restrained-push.py checks
# it at every heading.
WALL_MEETS_LID_FIRST = True

# --- ADR-0023, 2026-09-28 ------------------------------------------------
# The lid's plates are joined across each seam by printed keys, hidden under
# an unbroken top skin, so the lid carries a wall's reaction to the side
# walls in its own plane. Since ADR-0028 the four corner plates carry the
# tabs and the four face plates the pockets, so a face plate lifts off first.
LID_SEAMS_KEYED = True
LID_KEY_TABS = ("FL", "BL", "BR", "FR")

# --- ADR-0024, 2026-09-28 ------------------------------------------------
# The LiDAR stands on a 6061 adapter plate on the lid's top, screwed up into
# its own legs on the bench and bolted down through BaseLid_F into its
# pedestal's top flange, so the LiDAR and then the plate come off from above.
# It rises by the adapter; ADR-0009 had its feet on the lid's top face. The
# pedestal's foot is bolted behind the bumper's slide room.
LIDAR_ON_ADAPTER = True

# --- ADR-0025, 2026-09-28 ------------------------------------------------
# The mast cover's segments are closed sleeves, as 04B draws them, slid over
# the column before the top plug goes in, so a segment comes off the robot
# only once the head, the fork and the plug are off. Each is held by two M3
# screws through its piece of the cable channel into rivnuts in the column,
# so the channel has no fixing of its own.
MAST_COVER_CLOSED = True
MAST_CHANNEL_ON_COVER_SCREWS = True

# --- ADR-0026, 2026-09-29 ------------------------------------------------
# Every item on deck 1 is held by 6061 parts screwed into the deck's own M4
# thread: the driver bolted by its flange to an upright, the pack in a
# printed tray under two bars, the power block on a tray, and the mini PC on
# a tray under the shelf plate that holds it down. The PC's tray and the
# power block's stand over the front casters' stem nuts, which lifts both.
HOLD_DOWNS_6061_INTO_DECK = True
TRAYS_OVER_STEM_NUTS = True

# --- ADR-0027, 2026-09-29 ------------------------------------------------
# Deck 2 holds the restrained shove, params.SHOVE_N, on a hand
# SKIRT_PUSH_WIDTH_MM square pressing down anywhere on it, without yield. It
# is screwed down onto the mast shroud into heat-set inserts, a locating
# joint that holds the plate's rocking; the shroud's feet are screwed through
# 6061 sleeves into the base plug's flange, so the load reaches the metal.
DECK2_HOLDS_SHOVE_DOWN = True
DECK2_MIN = 1.0
DECK2_FIX = PETG_FIX_UNCLAMPED
SHROUD_FIX = PETG_FIX_CLAMPED

# --- ADR-0028, 2026-10-01 ------------------------------------------------
# Every printed part is printed on the owner's own Bambu Lab P2S, a 256 mm
# cube, rather than at the print service. The base shell, too big for it in
# four panels and four plates, is cut into eight of each at the outline's
# eight tangent points; the corner plates carry the lid's key tabs.
PRINT_ALL_ON_P2S = True

# --- ADR-0029, 2026-10-01 ------------------------------------------------
# ADR-0020's hand is held on the lid as ADR-0023 draws it, its plates keyed
# to each other, not on a lid whose keys carry nothing: unkeyed, the eight
# plates slide past each other far beyond a key's printed fit before it
# bears. fea-skirt-v2.py adds the share of a hand the fit lets in.
SKIRT_HANDS_ON_KEYED_LID = True

# --- ADR-0030, 2026-10-07 ------------------------------------------------
# The commanded cruise until a measured stop replaces it (ADR-0030); not a
# safe speed.
CRUISE_CAP_MS = 0.75

# --- ADR-0031, 2026-10-07 ------------------------------------------------
# Each drive tyre and its motor can clear deck 1 and the skirt's foot flange
# by a true 4 mm, measured round the tyre and not in plan, at both ends of
# the dropout's slot. params.WELL_GAP sizes the wells to it; this is what the
# v3 build holds the moved solids to, so a well drawn to a smaller gap fails
# rather than passing on its own figure.
WHEEL_GAP_MIN = 4.0

# --- ADR-0032, 2026-10-08 ------------------------------------------------
# One printed guard a side wraps each drive tyre: behind it, outboard of it
# and in front of it, WHEEL_GAP_MIN off its swept envelope at both ends of
# the slot, so at the drawing's nominal tyre no gap between the turning tyre
# or motor and a fixed edge within a finger's reach, past the guard or up the
# strip, closes below it. The strip of each well inboard of the tyre stays
# open from below, as the base's air inlet; it is closed if the
# guarding-standard check fails. The rear corner panels' foot over the wells
# stays on the keyed lid; the v3.9 skirt FEA checks it, and the same part
# grows a rail under the foot only if it fails.
REAR_GUARD_ALL_ROUND = True
# What the guard is held to: that gap rule now, and a published guarding
# standard before anything is built (docs/validation-plan.md).
GUARD_STANDARD_BEFORE_BUILD = True

# --- ADR-0033, 2026-10-09 ------------------------------------------------
# The driver turns across the robot in front of the column, each end facing its
# own motor. Both motors' 600 mm cables reach it if the 600 runs from the
# shaft's end; from the motor's inboard face both are short (motor-leads.py).
DRIVER_ACROSS_AHEAD_OF_COLUMN = True
# The pack's tapped rows trim the built CG only finely. If the weighed CG
# leads the drive axle by less than the nose rule asks, at the torque per amp
# the locked-wheel bench test measures, each channel's peak current is set
# below DRV_PEAK_A_SET until the rule holds, and the acceleration cap is
# recomputed from the weighed CG. DRV_PEAK_A_SET stays the most a channel is
# set to.
PEAK_FROM_WEIGHED_CG = True

# --- ADR-0034, 2026-10-09 ------------------------------------------------
# The bumper band wraps each front corner to the side in one piece, on slides
# along X, each end running on as a tail in a guide on the side panel that
# gives the band a long guide base. Past params.band_jam() a hit square to it
# no longer drives it back, so there it guards and does not sense; the
# motors' current limit and ADR-0031's no-progress check stand behind a held
# push.
BAND_WRAPS_TO_SIDE = True
# Each front cliff sensor sits on a printed block with its aim built in,
# re-aimed by reprinting within params.CLIFF_AIM, and drawn at its low end.
CLIFF_BLOCK_FIXED_AIM = True
# The band's bottom edge rises in front of each front cliff sensor, so a cone
# of params.CLIFF_CONE_MAX either side of its axis, from anywhere on the
# sensor's face, misses the band pushed fully in, at every aim a reprinted
# block may take.
BAND_CLEARS_CLIFF_VIEW = True

# --- ADR-0035, 2026-10-13 ------------------------------------------------
# Crossing a 20 mm cable protector at the cruise cap bends the column's foot
# hard enough to fail it in fatigue, by hand on the assumed life, and no
# change to the column meets that life: only a slower crossing does
# (threshold-crossing.py). So known
# thresholds are crossed slowly, a requirement on the software phase, its
# speed set from the crossing test and the v3.9 FEA, not from arithmetic;
# and the column's cable window is a round hole, params.COL_WIN_R.
SLOW_KNOWN_THRESHOLDS = True
# A skirting board 112-130 mm tall meets the rear guards' backs first. The
# guards stay printed and replaceable: the insert test, not yet run, is to
# prove their inserts' bearing, the software phase reverses slowly near walls with the
# rear ToF watching, a hard shove may break one, and the bumper phase
# checks a broken guard cannot jam its tyre.
REVERSE_SLOWLY_NEAR_WALLS = True
REAR_GUARDS_REPLACEABLE = True


# --- docs/validation-plan.md, 2026-09-24 --------------------------------
# A setting for a TEST, not the design, so it has no ADR. The mechanical
# validation step before any cosmetic printing carries a dummy head at the
# head's CG on the tilt axis. The modelled head is 1.41 kg, four of its five
# parts assigned rather than weighed, and this covers it with a margin. The
# margin is only 6 %: once the tilt parts are selected their filed masses
# replace the placeholder, and if the head then outweighs this, it goes back
# to the owner.
VALIDATION_HEAD_KG = 1.5
