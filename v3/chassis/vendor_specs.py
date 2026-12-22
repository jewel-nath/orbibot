"""Filed vendor ratings, as printed in the supplier's own document.

NOT params.py, deliberately. That file is hashed whole by paths.value_hash,
so every value added to it marks every FreeCAD recording stale and asks for a
rebuild that rewrites tracked .FCStd binaries. Adding eight inert electrical
constants there on 2026-09-20 did exactly that - five STALE reports for a
change no build script reads. A file that expensive to edit should hold only
what the CAD reads, so geometry stays in params.py and this holds the numbers
a supplier document states.

EVERY VALUE HERE IS QUOTED, NOT DERIVED. If it is not printed in a supplier
document - a file under vendor/, or a web page named with the date it was
read - it does not belong in this module. A computed figure belongs in the
study that computes it, where its working is visible.

WHAT IS MISSING IS NAMED, because a gap with a name gets filled and a gap
without one gets forgotten. See MOTOR_KT_NM_PER_A, the motor's torque per
amp, which no filed document settles.
"""

# --------------------------------------------------- the ZLAC8015D V4 driver
# vendor/zltech/driver-zlac8015d/manuals/manual.pdf, "2.1 Electrical Index",
# page 7. Confirmed twice more by the register references, which carry the
# same pair with ranges that cannot be configured past: CANopen 2014h/2015h
# and RS485 2063h/2064h.
#
# Until 2026-09-20 five documents in this repo said this limit was in no filed
# document. It was always on page 7. That page is a two-column scan whose
# table extracts raggedly, which is how it stayed missed - the lesson being
# that "in no filed document" is a claim about a search, not about a memory.
#
# PER CHANNEL, not for the driver: 2014h and 2015h each carry a separate left
# and right sub-index at these values.
#
# MOTOR-SIDE, not pack-side. The Electrical Index prints it beside the input
# voltage, 2014h reads "driver rated OUTPUT current", and torque is reported
# in the same units ("actual torque, unit 0.1 A") - so it is phase current
# into the motor. A fuse on the PACK side sees a different number.
DRV_RATED_A  = 15.0     # continuous per channel; 2014h's range stops at 150
DRV_PEAK_A   = 30.0     # 2015h's range stops at 300 - a wall, not a default
DRV_OVLD_PC  = 200.0    # 2012h overload factor, % of rated, range 0-300
DRV_OVLD_S   = 3.0      # 2016h, 300 x 10 ms, then an Overload fault 0x0008h
# DRV_RATED_A x DRV_OVLD_PC is DRV_PEAK_A exactly. Both are written out
# because they are two separate vendor statements, and their agreement is a
# cross-check - deriving one from the other would throw that away.
DRV_VIN_MIN  = 20.0     # V - and power-block.py's worst case IS 20.0 V
DRV_VIN_TYP  = 36.0     # V
DRV_VIN_MAX  = 48.0     # V
DRV_UV_TRIP  = 16.0     # V, undervoltage protection
DRV_OV_TRIP  = 75.0     # V, overvoltage - the headroom regen has

# ------------------------------------------- the ZLLG65ASM250-4096 V2.0 motor
# vendor/zltech/motor-zllg65asm250-4096-v2.0/drawing.pdf, the specification
# block, field "Back EMF Constant (V/RPM)" = 0.133 +/-10%.
#
# FOUND 2026-09-20, hours after four documents in this repo were written
# saying no file here carried a Kt. It was on the governing drawing the whole
# time, under a name nobody had grepped for - "back EMF constant" rather than
# "Kt" or "torque constant". Reading it needed the words AND the coordinates:
# pdftotext -layout interleaves that block's columns, and the value sits to
# the RIGHT of its label. That pairing was confirmed against five figures on
# the same drawing this repo already knew - 6.0 N.m rated, 18 N.m peak, 160
# RPM rated, 205 RPM peak, 3.75 kg - and IP65.
#
# MOTOR_KT_NM_PER_A below is Ke in SI units, Ke[V/RPM] x 60/(2*pi), taking
# Kt = Ke. It is a WORKING figure, NOT VERIFIED. The energy balance once cited
# for it is circular: in all four filed dyno curves I(A) is the DC SUPPLY
# current (U x I is Pin, within 1 % at 36 and 48 V and 7 % at 24 V), and
# back-EMF x that current exceeds Pout by 18-45 % at 3 N.m and over on the
# three free-running sweeps; the old "0.05 W match" took the phase current as
# T / Kt, which makes back-EMF x current equal T x omega by construction.
#
# TORQUE PER AMP OF DRIVER CURRENT IS UNMEASURED. The drawing's own current
# fields below give 1.0 N.m/A, and they match the 24 V curve's SUPPLY current
# at 6 and 18 N.m, so they may not be phase amps either. The free-running
# sweeps' T / I is 0.98-1.07 at 6 N.m and over, also against supply current.
# The driver's 2015h is motor-side phase current in a convention no filed
# document states, peak or RMS. caster-stability.py carries the range; the
# locked-wheel bench test in docs/validation-plan.md measures it.
MOTOR_KE_V_PER_RPM = 0.133        # the drawing's own field, +/-10%
# The same drawing's two speeds; its torques and mass are in params.py.
MOTOR_RATED_RPM = 160.0
MOTOR_PEAK_RPM = 205.0
# The same drawing's specification block, pdftotext -raw: "Rated Current(A)
# 6" beside "Rated Torque(N.m) 6", and "Peak Current(A) 18" beside "Peak
# Torque(N.m) 18". No tolerance and no convention printed.
MOTOR_RATED_A = 6.0
MOTOR_PEAK_A = 18.0
MOTOR_KT_NM_PER_A = MOTOR_KE_V_PER_RPM * 60.0 / (2.0 * 3.141592653589793)
# The same block: "Maximum Load (KG/2sets) 150", the most a PAIR of motors
# carries, 75 kg a motor. It does not say static, rolling or shock, and gives
# no axial or moment rating; what it is a rating of is for the vendor.
MOTOR_MAX_LOAD_KG_PAIR = 150.0

# +/-10% IS ON THE VENDOR'S OWN FIGURE. caster-stability.py and drive-check.py
# take it the way that is conservative for each use; the other consumers take
# the nominal, so a torque or current they derive from this is nominal too -
# not a bound. Anything sized against it needs that band.
MOTOR_KE_TOL = 0.10

# The motor's cable, the same drawing, page 1: "Cable length 600+-50mm", a
# leader on the jacket where it leaves the shaft. It is not a dimension with
# two ends, so the drawing does not say where it is measured from or to, nor
# how long each branch is past the jacket's split. motor-leads.py holds the
# lead's route to it.
MOTOR_CABLE_MM = 600.0
MOTOR_CABLE_TOL_MM = 50.0       # +/-, the drawing's own

# --------------------------------------------------- the 32140 LiFePO4 cell
# techshopbd.com/product/lifepo4-a-grade-32140-cylindrical-battery-3-2v-15ah,
# supplied by the owner 2026-09-21.
#
# THIS IS A RETAILER LISTING, NOT A MANUFACTURER DATASHEET, and the repo has
# been burned by that distinction before: components.md records that the
# motor's web listing overstates rated torque by 33% and speed by 25% against
# its own drawing, and says "the drawing governs". Nothing here should be read
# as a filed datasheet, and a real one is still worth asking for.
#
# THE RANGES ARE THE LISTING'S OWN and are kept as ranges. It says "2C to 3C"
# and "typically 1.8-3.0" because it describes the 32140 format generally
# rather than one manufacturer's part. Collapsing either to one number would
# be inventing a figure, and CLAUDE.md forbids propagating a guessed limit.
# SAFETY DIRECTION DIFFERS BY FIGURE: for what the pack may DELIVER the low
# end is the safe read (2C), and for FAULT current the low resistance is
# (1.8 mohm), because that is the one that passes more amps.
CELL_V_NOM_LISTED   = 3.2       # V
CELL_V_CHARGE_MAX   = 3.65      # V
CELL_V_CUTOFF       = (2.0, 2.5)  # V, "depending on manufacturer spec"
CELL_AH_LISTED      = 15.0      # nominal; the listing's MINIMUM is 14.5
CELL_AH_MIN         = 14.5      # <-- battery-packing.py and power-block.py
                                #     both carry 15.5, which is above even the
                                #     nominal. Not reconciled here.
CELL_DCIR_MOHM      = (1.8, 3.0)  # AC 1 kHz, listing's typical band; max 3.0
CELL_C_DISCHARGE    = (2.0, 3.0)  # "max continuous discharge 2C to 3C"
CELL_C_STANDARD     = 0.5       # standard charge AND discharge
CELL_CYCLES_80DOD   = (2000, 3000)
# TEMPERATURE IS NOT SYMMETRIC, and that is the constraint nothing here had.
# A LiFePO4 cell discharges to -20 C but must not be CHARGED below 0 C -
# plating below freezing is the classic way to kill one. Regen IS charging.
CELL_T_CHARGE_C     = (0.0, 45.0)
CELL_T_DISCHARGE_C  = (-20.0, 60.0)

# ------------------------------------------ the 100 mm swivel top-plate caster
# vendor/ahmed-engineering/caster-100mm-swivel-plate/drawing.png - the
# seller's drawing, which the OWNER CONFIRMED on 2026-09-23 is correct for
# the caster being bought. Its dimension table is quoted below.
#
# THE SAME FIGURES WERE RECORDED AS UNSOURCED ON 2026-09-18, when they were
# known only as an image on the seller's catalogue site and matched none of
# its dimension tables (order-plan.md). The owner's confirmation is what
# changed, not the figures. So this is an owner-confirmed supplier drawing -
# not a factory datasheet and not a measured sample - and its own note allows
# +/-1 to 2 mm on every figure.
#
# params.py still models the tyre 40 wide and the deck underside at Z 130.
# The CAD moves to these figures in a deliberate migration, not by an edit
# here.
CASTER_WHEEL_D  = 100.0         # mm
CASTER_WHEEL_W  = 32.0          # mm; params.CASTER_W models 40
CASTER_HEIGHT   = 128.0         # mm, floor to plate top; params.DECK_Z is 130
CASTER_PLATE    = (115.0, 85.0)  # mm
CASTER_PLATE_T  = 3.0           # mm
CASTER_HOLES    = (85.0, 65.0)  # mm, hole centres
CASTER_HOLE_D   = 11.0          # mm, "4-dia 11"; the plan view and photo show
                                #     slots, so there is some adjustment
CASTER_LOAD_KG  = 120.0         # per caster; the catalogue page's row says 80
CASTER_LOAD_KG_ROW = 80.0       # that row's own figure, per caster
CASTER_TOL      = (1.0, 2.0)    # mm, the drawing's "Tolerance: +/-1~2 mm"
# MISSING, by name:
# - TRAIL. No view dimensions it, and the drawing is not to scale: its wheel
#   is drawn about 83 mm across against a labelled 100. Scaled off the side
#   view the axle sits about 45-55 mm behind the swivel axis, depending on
#   which labelled dimension sets the scale; off the plan view, 83-91. So the
#   drawing cannot answer it. params.CASTER_TRAIL still assumes 40, and every
#   tip and swing figure moves with it - a STEP file or a measured sample is
#   what settles it.
# - mass, the wheel bearing (plain or ball) and the model code.

# ------------------------------------------- the VL53L5CX multizone ToF sensor
# Two web sources, both read 2026-09-23, and NEITHER IS THE DATASHEET. ST's
# product page links DS13754 (v13.0) and two notes that bear on this robot -
# AN5894 on the fields of view and AN5856 on cover glass. None is filed; the
# owner decides whether to file them.
#
# st.com/en/imaging-and-photonics-solutions/vl53l5cx.html, ST's own page.
# It states the field of view only as the DIAGONAL of a square field, and one
# frame rate, "60 Hz frame rate capability", without saying which of its two
# zone modes reaches it. The per-axis angle and the per-mode rates are in the
# datasheet, which is what is missing.
TOF_FOV_DIAG_DEG  = 65.0        # "65 deg diagonal square FoV", reducible in software
TOF_ZONES         = (16, 64)    # "either 4x4 or 8x8 separate zones"
TOF_RATE_MAX_HZ   = 60.0        # "60 Hz frame rate capability"; mode not stated
TOF_RANGE_MAX_MM  = 4000.0      # "Up to 400 cm ranging"
TOF_EMITTER_NM    = 940.0       # VCSEL, "940 nm invisible light"
TOF_MODULE_MM     = (6.4, 3.0, 1.5)   # the sensor itself, "Size: 6.4 x 3.0 x 1.5 mm"
TOF_AVDD_V        = (2.8, 3.3)  # "single 3.3 V or 2.8 V operation"
TOF_IOVDD_V       = 1.8         # "... AVDD with 1.8 V IOVDD", the split option
TOF_XTALK_FREE_MM = 600.0       # "immunity to cover glass crosstalk beyond 60 cm"
#
# store.roboticsbd.com, product reference RBD-3100, "VL53L5X V2 TOF Wide-Field
# Time of Flight Laser Ranging Sensor Module". A RETAILER LISTING, and the
# owner's candidate: it names the module "VL53L5X" and says 63 deg where ST
# says 65. BDT 2,250 and in stock that day, with no warranty - a listing, not
# a live price. It states no board size and no mounting, so the model's body
# is the filed STEP's envelope (chassis/parts/vendor/tof-vl53l5cx.step, an
# AliExpress breakout), and whether that is THIS board is not established.
TOF_LISTING_FOV_DIAG_DEG = 63.0     # "63 deg diagonal (customizable via software)"
TOF_LISTING_RATE_HZ      = 60.0     # "Up to 60Hz"
TOF_LISTING_V            = (3.0, 5.0)   # "Operates between 3V and 5V"
TOF_LISTING_BUS          = "I2C"
# MISSING, by name: the per-axis field of view, the frame rate in each zone
# mode, power draw, the I2C address and LPn behaviour, and the board's own
# outline and holes.
