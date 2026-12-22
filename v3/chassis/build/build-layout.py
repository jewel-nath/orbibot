"""Build chassis-layout-v1.FCStd - the v1 layout, frozen.

Run:  "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-layout.py

It reads build/v1/params_v1.py and part_mass_v1.py, the snapshot taken when
the v2 migration began, and writes its data to out/v1/, so nothing v2 does to
params.py can move it. The robot is changed in v2, never here; see
build/v1/README.md and chassis/design-plan.md.

Deliberately run through freecadcmd, NOT the MCP bridge. The bridge's
execute_code hangs and wedges the RPC server, and even its typed calls only
survive one operation per server start - see CLAUDE.md, "Diagnosing a FreeCAD
hang". freecadcmd has no GUI, no addon and no timeout, booleans work, and the
model becomes a script that lives in git instead of a file nobody can rebuild.

Open the result in the FreeCAD GUI to look at it. Do not edit it there and
expect the edit to survive - change this script and re-run.

Console mode has no ViewObject. Colours are written into GuiDocument.xml
from PALETTE at the end, and Visibility is set on every object, without which
everything opens hidden in the GUI.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
sys.path.insert(0, paths.V1)

import FreeCAD as App
import Part
from FreeCAD import Vector, Rotation, Placement

from params_v1 import (AXLE_Z, TYRE_D, TYRE_W, CAN_D, TRACK, BRK_OFF, BRK_T,
                       BRK_W, BRK_Z0, SLOT_ADJUST, SLOT_FIT, AXLE_FLAT,
                       MOTOR_KG, AXLE_THREAD_D, DECK_Z, SPINE_W, SPINE_Z0,
                       MATERIALS, MAST_FOOT, MAST_BOLT, MAST_FLANGE_T,
                       MAST_WALL, MAST_BOX, MAST_BOSS_D, MAST_BOSS_H,
                       MAST_CAP_T, MAST_BORE,
                       MAST_SLEEVE_OD, MAST_SLEEVE_ID, MAST_SLEEVE_FIT,
                       COL_SIDE, COL_WALL, TIE_LEG, TIE_T, TIE_LEN,
                       DECK_T, BASE_XR, BASE_XF, BASE_Y, SKIRT_R, SKIRT_T,
                       SKIRT_Z0, SKIRT_Z1, WELL_X, WELL_Y,
                       SKIRT_SEAMS, SKIRT_PANELS,
                       SKIRT_LAP, SKIRT_SPIGOT_FIT, SKIRT_FLANGE,
                       SKIRT_FLANGE_T, SKIRT_SEAT, SKIRT_SEAT_T,
                       MAST_COVER_W, MAST_COVER_T, MAST_COVER_R, MAST_COVER_Z0,
                       MAST_COVER_N, MAST_COVER_SEAM,
                       MAST_CHANNEL_W, MAST_CHANNEL_D, MAST_CHANNEL_T,
                       MAST_CHANNEL_LEG, TOF_Z, TOF_RING, TOF_WIN_W, TOF_WIN_H,
                       TOF_BODY_L, TOF_BODY_W, TOF_BODY_H, TOF_FACE_IN,
                       TOF_TILT, CLIFF_X, CLIFF_Y, CLIFF_Z, CLIFF_L, CLIFF_W,
                       CLIFF_H)
from params_v1 import (ROBOT_KG as P_ROBOT_KG, CG_MM as P_CG_MM,
                       CASTER_D, CASTER_W, CASTER_TRAIL, CASTER_SWING,
                       CASTER_H, CASTER_SHIM, CASTER_BOSS_R, CASTER_BOLT_D,
                       CASTER_MOUNT_MIN,
                       CASTER_F, CASTER_R, CASTER_Y, TARGET_MS as P_TARGET_MS)
from params_v1 import (COL_Z0, COL_TOP_GAP, HEAD_Z, HEAD_L, HEAD_W, HEAD_H,
                       LIDAR_X, LIDAR_R, LIDAR_Z0, LIDAR_Z1, SCAN_Z,
                       D435_L, D435_W, D435_H, DEPTH_CAM_Z,
                       BUMP_TRAVEL, BUMP_X1, BUMP_Y, BUMP_Z0, BUMP_Z1)
from params_v1 import (FORK_ARM_T, FORK_ARM_D, FORK_GAP, FORK_FLANGE,
                       FORK_PLATE_XR, FORK_PLATE_XF,
                       FORK_FLANGE_T, FORK_BOLT, FORK_PLUG_H, FORK_PLUG_T,
                       FORK_PLUG_FIT, FORK_CABLE_D, FORK_BORE_D,
                       FORK_BOSS_D, FORK_SLEEVE_OD, FORK_SLEEVE_ID,
                       FORK_SLEEVE_FIT, FORK_ROOT_R, FORK_PLUG_W,
                       FORK_CROSS_END, FORK_CROSS_N, FORK_CROSS_LE,
                       FORK_CROSS_DP, FORK_TAP_D, FORK_CROSS_D)
from fcstd_gui import write_gui_document, model_bbox
import params_v1 as params
import part_mass_v1 as part_mass
from params_v1 import (DECK2_XY, DECK2_T, LIDAR_PEDESTAL_R, LID_T, LID_Z0,
                       LID_Z1)

# ---------------------------------------------------------------- parameters
# X forward, Y left, Z up. Origin: on the floor, on the drive axle centreline.
# The wheel, axle, dropout and spine dimensions come from params.py, shared
# with build-spine.py - do not redeclare one here.

# --- the base shell, 2026-09-13
# Rounding the corners is not decoration. The robot pivots about the drive
# axle at the origin, and deck 1's square corners sat 391mm from it - a 781mm
# turning circle against an office doorway of 750-900. R150 brings it to
# ~330. The skirt follows the same outline, so the two cannot disagree.

# The bumper's own figures are in params.py now - scale-drawing.py drew the
# same bumper from its own copies, and the two agreed by luck.

# --- the ToF ring and the cliff sensors
# The LiDAR scans one plane, params.SCAN_Z. Everything below it - a bag, a
# cable, a chair foot, the edge of a stair - is invisible to it, and that is
# the whole job of these. Each ToF needs a window through the skirt; IR does
# not go through PETG. Where they all sit is in params.py.
BRAKE_A   = 5.0         # m/s2 - below the 7.07 at which this CG tips forward
TOF_LATENCY = 0.02      # s, a VL53L1X-class sensor at 50 Hz



# --- the column and the head
# Architecture settled 2026-09-10 and SIMPLIFIED 2026-09-13: one FIXED
# column, a tilting head carrying the display and the telepresence camera,
# and the depth camera bolted to the column so the navigation geometry never
# moves. The 300mm lift was dropped - the tilt alone reaches a seated face
# (-17 deg at 1m) and a standing one (+9 deg), and dropping it took 1.4kg off
# the tallest part of the robot, which is where mass hurts most. There is now
# exactly one moving joint above the wheels. See design-plan.md section 2.

# Mass estimates. The geometry below gives the centroids; these give the
# weights, because a printed part's real mass depends on infill and walls.
HEAD_KG      = 1.3      # unused - the head is real geometry now
DEPTH_KG     = 0.15     # D435 + bracket
# Tube and foot brackets only. A cover used to be amortised in here over the
# column's whole length, which double-counted it, and in the waist the column
# must stay BARE to keep the LiDAR's arc. So the cover is its own part - the
# mast cover since 2026-09-23 - and this dropped 1.92 -> 1.10.
COL_KG_PER_M = 1.10     # 0.83 kg/m of 40x40x2 aluminium + ~0.3 kg of brackets

COL_MAT     = "6061-T6 aluminium"
assert COL_MAT in MATERIALS

# LCDwiki 7in HDMI Display-C, owned. 1024x600, 5-point capacitive, HDMI +
# 2x microUSB, 5V 0.62A. Measured outline from the vendor drawing.
# Head mass: panel 0.30 + speaker 0.35 + tilt servo 0.25 + camera and mic
# 0.15 + printed shell 0.25 = 1.30 kg.
# The panel is a bolt-on module on HDMI and USB, so a larger one can replace
# it without redrawing the robot - design the aperture, not the panel.
DISP_W, DISP_H, DISP_T = 164.9, 124.3, 15.15
HEAD_WALL = 2.5
# Laid out about the tilt axis: the panel is CENTRED on it, so the servo holds
# a nearly balanced head and the speaker below roughly trims the camera above.
DISP_Z    = HEAD_Z + 15.0        # 15mm above the tilt axis, to clear the
                                 # speaker below. 0.3 kg at 15mm is 0.04 N.m
                                 # of imbalance - nothing to the servo.
CAM_Z     = HEAD_Z + 92.0        # telepresence camera, above the display
SPK_Z     = HEAD_Z - 75.0        # speaker, firing forward under the display
SPK_R     = 26.0
HEAD_TILT   = params.HEAD_TILT   # deg - the head's only degree of freedom

# The waist. The A1M8 is a 360-degree scanner and the robot's own body is the
# only thing that can blind it, so the shell is pinched to an open slot at
# scan height and nothing but the column passes through it. This is why temi,
# Pudu and Keenon all have a narrow band here - it is the LiDAR, not styling.
# The scan plane itself, SCAN_Z, is in params.py.
WAIST_Z0  = 258.0        # top of deck 2 - the slot starts here
WAIST_Z1  = MAST_COVER_Z0   # and ends where the mast cover starts

# The head rides up when head height changes; the column SCALES to reach it,
# which is handled by column_of() rather than by a fixed offset.
MOVES_WITH_HEAD = {"HeadShell", "Display_7in", "HeadSpeaker",
                   "HeadCamera", "TiltServo", "TiltFork",
                   "ColumnTopPlug", "ForkSleeves"}

UNMODELLED = []      # nothing lumped any more; it is all geometry below



Y_AXIS = Rotation(Vector(1, 0, 0), -90)   # maps +Z to +Y

doc = App.newDocument("chassis-layout-v1")
masses = {}   # object name -> kg, for the CG sum
typed = {}    # object name -> the literal this script used to carry
geom = {}     # object name -> cm3 / cm2 / cm2_h / bbox, for print-geometry.json


def geometry_of(shape, samples=4):
    """Volume and the horizontal share of surface area, for the mass rule.

    A slicer puts solid LAYERS on horizontal faces and PERIMETERS on vertical
    ones, so part_mass.printed_mass needs the area split by orientation. Each
    face is weighted by the mean of |n_z| sampled over its parameter range,
    which is exact for planes and an approximation for curved faces.
    """
    a_tot = a_h = 0.0
    for f in shape.Faces:
        u0, u1, v0, v1 = f.ParameterRange
        tot = n = 0
        for i in range(samples):
            for j in range(samples):
                u = u0 + (u1 - u0) * (i + 0.5) / samples
                v = v0 + (v1 - v0) * (j + 0.5) / samples
                try:
                    tot += abs(f.normalAt(u, v).z)
                    n += 1
                except Exception:
                    pass
        a_tot += f.Area
        a_h += f.Area * (tot / n if n else 0.0)
    # Shape.BoundBox is built from the CONTROL HULL and is not tight on a
    # curved or lofted face. The old tower shell was the one lofted part and
    # read 642 mm against a true 640 - the same trap measure-vendor.py hit
    # from the other side, where a tyre read 179.68 across a true 173.00.
    # optimalBoundingBox() is the real measurement; the flag says which one
    # each part got, because the tight one can fail on an awkward shape.
    try:
        bb, tight = shape.optimalBoundingBox(), True
    except Exception:
        bb, tight = shape.BoundBox, False
    # A shape made of several DISCONNECTED solids is several parts to
    # anyone who has to make it, and the box around all of them is a
    # shape nobody is ever asked for. The old tower's ribs were eight 12 mm
    # sticks standing in a ring: their whole-shape box read 262 x 262 and no
    # piece was wider than 56. So the pieces are recorded too, and
    # print-plan.py asks the bed about those.
    pieces = [[round(b.XLength, 2), round(b.YLength, 2), round(b.ZLength, 2)]
              for b in (_tight(s) for s in shape.Solids)]
    out = {"cm3": shape.Volume / 1000.0,
           "cm2": a_tot / 100.0,
           "cm2_h": a_h / 100.0,
           "bbox": [round(bb.XLength, 2), round(bb.YLength, 2),
                    round(bb.ZLength, 2)],
           "solids": len(pieces),
           "tight": tight}
    if len(pieces) > 1:
        out["pieces"] = pieces
    return out


def _tight(shape):
    """A solid's real box, falling back to the loose one."""
    try:
        return shape.optimalBoundingBox()
    except Exception:
        return shape.BoundBox


def solid(name, shape, kg=0.0):
    """Add a part, and take its mass from the RULE wherever one exists.

    Until 2026-09-17 the kg argument was the only source, so every study had to
    correct this script's literals afterwards. part_mass.py now owns the rule
    and this script applies it; the literal is kept as `typed` so the two can
    be compared, and it is still the fallback for parts with no rule.
    """
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    # Console mode has no ViewObject, and without this every object opens
    # HIDDEN in the GUI - a full tree above an empty 3D view. Visibility is a
    # Data property, so it can be set here and it survives the save.
    o.Visibility = True
    g = geometry_of(shape)
    geom[name] = g
    derived = part_mass.mass_of(name, g)
    if derived is not None:
        masses[name] = derived
        if kg:
            typed[name] = kg
    elif kg:
        masses[name] = kg
    return o


def rounded_box(x0, x1, y0, y1, z0, z1, r):
    """Box with its four vertical edges filleted - the base's plan shape."""
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))
    vertical = [e for e in b.Edges
                if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-6
                and abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) < 1e-6]
    return b.makeFillet(r, vertical)


def tube(r, h, base):
    """Cylinder with its axis along +Y, starting at base."""
    return Part.makeCylinder(r, h, Vector(*base), Vector(0, 1, 0))


# ------------------------------------------------------------- drive motors
for side, sgn in (("L", 1), ("R", -1)):
    yc = sgn * TRACK / 2.0
    y_in = yc - sgn * TYRE_W / 2.0          # inboard face of the tyre
    y_out = yc + sgn * TYRE_W / 2.0         # outboard face
    ymin = min(y_in, y_out)

    solid("Tyre_%s" % side, tube(TYRE_D / 2, TYRE_W, (0, ymin, AXLE_Z)),
          MOTOR_KG)
    # motor can, poking 19mm inboard of the tyre
    can_y = y_in - 19.0 if sgn > 0 else y_in
    solid("MotorCan_%s" % side, tube(CAN_D / 2, 19.0, (0, can_y, AXLE_Z)))

    y_brk = sgn * (TRACK / 2.0 - BRK_OFF)   # dropout plate face
    a0 = min(y_brk, y_in)
    solid("Axle_%s" % side, tube(8.0, abs(y_in - y_brk), (0, a0, AXLE_Z)))

    # Dropout plate: metal, from below the axle up to the deck. A stand-in
    # for the real part - that is build-spine.py, which adds the tabs, the
    # bolt holes and the stress checks. Dimensions match, because both
    # import them.
    y0 = y_brk - (BRK_T if sgn > 0 else 0.0)
    plate = Part.makeBox(BRK_W, BRK_T, SPINE_Z0 - BRK_Z0,
                         Vector(-BRK_W / 2, y0, BRK_Z0))
    # THE SLOT. Its width is the axle's ACROSS-FLATS, not the thread
    # diameter. This carried 18mm against a 12mm flat until 2026-09-10 - a
    # slot the axle would have spun in, reacting no torque whatever.
    w = AXLE_FLAT + 2 * SLOT_FIT
    slot = Part.makeBox(w, BRK_T + 2, SLOT_ADJUST + AXLE_THREAD_D,
                        Vector(-w / 2, y0 - 1,
                               AXLE_Z - (SLOT_ADJUST + AXLE_THREAD_D) / 2))
    for dz in (-SLOT_ADJUST / 2, SLOT_ADJUST / 2):
        slot = slot.fuse(Part.makeCylinder(w / 2, BRK_T + 2,
                                           Vector(0, y0 - 1, AXLE_Z + dz),
                                           Vector(0, 1, 0)))
    solid("Dropout_%s" % side, plate.cut(slot), 0.22)

# Metal cross-member tying the two dropout tops together. Each wheel hangs
# BRK_OFF outboard of its plate, so each plate wants to tip its top inboard;
# this is what stops it. Real part in build-spine.py.
span = 2 * (TRACK / 2.0 - BRK_OFF)
solid("Spine", Part.makeBox(SPINE_W, span, BRK_T,
                            Vector(-SPINE_W / 2, -span / 2, SPINE_Z0)), 0.13)

# The tie bracket, added 2026-09-17. The dropout tabs pass up through the
# spine and NOTHING held them there - a slip fit carries shear and no uplift,
# and a side push at the head lifts one dropout off. One stock 6061 angle per
# side, in the open space under the spine. Real part and its checks are in
# build-spine.py; this is here so its mass and its height are in the model.
for side, sgn in (("L", 1), ("R", -1)):
    y_in = sgn * (TRACK / 2.0 - BRK_OFF - BRK_T)
    leg_v = Part.makeBox(TIE_LEN, TIE_T, TIE_LEG,
                         Vector(-TIE_LEN / 2, min(y_in, y_in - sgn * TIE_T),
                                SPINE_Z0 - TIE_LEG))
    leg_h = Part.makeBox(TIE_LEN, TIE_LEG, TIE_T,
                         Vector(-TIE_LEN / 2, min(y_in, y_in - sgn * TIE_LEG),
                                SPINE_Z0 - TIE_T))
    solid("TieBracket_%s" % side, leg_v.fuse(leg_h))

# ------------------------------------------------------------------ casters
# The stem version of Ahmed Engineering's 100 mm swivel, which the owner has
# asked the seller for (params.py). Two bodies per caster: CasterSwivel is the
# steel - shim washer, swivel head, ball race, fork and axle, bored for one
# stem bolt - and CasterWheel the tyre. Drawn driving forward, so each wheel
# trails CASTER_TRAIL behind its pivot: the pose FRONT_SUPPORT below is taken
# in.
#
# The height and the wheel are the confirmed plate drawing's figures. The
# stem mount is assumed, and the race, fork and axle are scaled off that
# drawing or assumed; nothing is sized against them.
CAST_RACE_D, CAST_RACE_ID, CAST_RACE_H = 63.0, 40.0, 10.0  # scaled, both views
CAST_FORK_T   = 2.5     # pressed steel legs and crown
CAST_FORK_GAP = 3.0     # hub spacer, each side of the tyre
CAST_CROWN    = 60.0    # crown length along X, inside the race
CAST_AXLE_D   = 8.0     # M8, through both legs and the hub
CAST_BOSS_D   = 28.0    # where each leg wraps the axle
CAST_NUT_D, CAST_NUT_T = 13.0, 6.0   # bolt head one side, nut the other
CAST_HEAD_T   = 3.0     # swivel head top, the face the shim bears on
# The drawing gives no mass, so the placeholder's 0.65 kg per caster stands.
# It was split for the plate version; with no plate the swivel is lighter, so
# the figure is on the heavy side.
CAST_SWIVEL_KG, CAST_WHEEL_KG = 0.45, 0.20


def caster_swivel(px, py):
    """Shim, head, race, fork and axle for the caster pivoting at (px, py)."""
    z_head = CASTER_H - CAST_HEAD_T
    z_race = z_head - CAST_RACE_H
    ax, az = px - CASTER_TRAIL, CASTER_D / 2.0
    body = Part.makeCylinder(CASTER_BOSS_R, CAST_HEAD_T + CASTER_SHIM,
                             Vector(px, py, z_head))
    body = body.cut(Part.makeCylinder(CASTER_BOLT_D / 2,
                                      CAST_HEAD_T + CASTER_SHIM + 2,
                                      Vector(px, py, z_head - 1)))
    body = body.fuse(
        Part.makeCylinder(CAST_RACE_D / 2, CAST_RACE_H, Vector(px, py, z_race))
        .cut(Part.makeCylinder(CAST_RACE_ID / 2, CAST_RACE_H + 2,
                               Vector(px, py, z_race - 1))))
    y_in = CASTER_W / 2 + CAST_FORK_GAP              # a leg's inner face
    span = y_in + CAST_FORK_T                        # and its outer face
    body = body.fuse(Part.makeBox(CAST_CROWN, 2 * span, CAST_FORK_T,
                                  Vector(px - CAST_CROWN / 2, py - span,
                                         z_race - CAST_FORK_T)))
    # Each leg runs from the crown down and back to the axle - the trail.
    for y0 in (py + y_in, py - span):
        outline = Part.makePolygon([
            Vector(px - CAST_CROWN / 2, y0, z_race),
            Vector(px + CAST_CROWN / 2, y0, z_race),
            Vector(ax + CAST_BOSS_D / 2, y0, az),
            Vector(ax - CAST_BOSS_D / 2, y0, az),
            Vector(px - CAST_CROWN / 2, y0, z_race)])
        body = body.fuse(Part.Face(outline).extrude(Vector(0, CAST_FORK_T, 0)))
        body = body.fuse(tube(CAST_BOSS_D / 2, CAST_FORK_T, (ax, y0, az)))
    body = body.fuse(tube(CAST_AXLE_D / 2, 2 * span, (ax, py - span, az)))
    for y0 in (py - span - CAST_NUT_T, py + span):
        body = body.fuse(tube(CAST_NUT_D / 2, CAST_NUT_T, (ax, y0, az)))
    body = body.removeSplitter()
    assert body.isValid() and len(body.Solids) == 1
    return body


def caster_wheel(px, py):
    """The tyre, on the floor, bored for the axle it turns on."""
    ax, az = px - CASTER_TRAIL, CASTER_D / 2.0
    return tube(CASTER_D / 2, CASTER_W, (ax, py - CASTER_W / 2, az)).cut(
        tube(CAST_AXLE_D / 2, CASTER_W + 2, (ax, py - CASTER_W / 2 - 1, az)))


CASTERS = []      # (name suffix, pivot x, pivot y)
for x, tag in ((CASTER_F, "F"), (CASTER_R, "R")):
    for sy in (1, -1):
        n = tag + ("L" if sy > 0 else "R")
        CASTERS.append((n, x, sy * CASTER_Y))
        solid("CasterWheel_%s" % n, caster_wheel(x, sy * CASTER_Y),
              CAST_WHEEL_KG)
        solid("CasterSwivel_%s" % n, caster_swivel(x, sy * CASTER_Y),
              CAST_SWIVEL_KG)

# ------------------------------------------------------------------- deck 1
deck = rounded_box(BASE_XR, BASE_XF, -BASE_Y, BASE_Y,
                   DECK_Z, DECK_Z + DECK_T, SKIRT_R)
for sy in (1, -1):
    y0 = WELL_Y if sy > 0 else -BASE_Y - 5.0
    deck = deck.cut(Part.makeBox(2 * WELL_X, BASE_Y + 5 - WELL_Y, DECK_T + 10,
                                 Vector(-WELL_X, y0, DECK_Z - 5)))
solid("Deck1", deck, 3.0)

# ------------------------------------------------- what deck 1 has to carry
top = DECK_Z + DECK_T
# The 8S pack, from params.py - see chassis/studies/battery-packing.md. Until
# 2026-09-18 this was a typed 140 x 132 x 36 box at 2.4 kg labelled "8x 32140,
# 2 rows of 4": v2's FOUR-cell envelope wearing an eight-cell label, 0.5 mm
# too narrow for four across and 33 mm too short for the second layer.
#
# Two bodies, because the tray's mass rests on the deck and the cells' does
# not. A single box would put all 2.82 kg at Z 172.5 and disagree with the
# study by 2.4 mm; split, both land on 171.55 by construction.
batt_y = -params.PACK_W / 2
solid("Battery_Tray",
      Part.makeBox(params.PACK_L, params.PACK_W, params.PACK_TRAY_T,
                   Vector(params.PACK_X_REAR, batt_y, top)),
      params.PACK_TRAY_KG)
solid("Battery_8S",
      Part.makeBox(params.PACK_L, params.PACK_W,
                   params.PACK_H - params.PACK_TRAY_T,
                   Vector(params.PACK_X_REAR, batt_y,
                          top + params.PACK_TRAY_T)),
      params.PACK_KG - params.PACK_TRAY_KG)
solid("Driver_ZLAC8015D",
      Part.makeBox(params.DRV_L, params.DRV_W, params.DRV_H,
                   Vector(params.DRV_X, params.DRV_Y, top)), 0.4)
# The terminals, reserved across the whole top face. They are 13.30 mm of the
# 15 mm that was under the skirt - see params.py, and parts/vendor/README.md
# for the measurement. No mass: the 0.4 kg above is the whole driver, and
# hanging it on one 110.30 box would put the centroid 6.65 mm too high.
solid("Driver_Terminals",
      Part.makeBox(params.DRV_L, params.DRV_W, params.DRV_CONN,
                   Vector(params.DRV_X, params.DRV_Y, top + params.DRV_H)))
# The electronics, down from the tower on 2026-09-23 to where deck1-packing.py
# placed them. The PC's mass is recorded; the shelf over it and the power block
# are reserved boxes at assumed masses - see params.py.
solid("MiniPC_SER5Pro",
      Part.makeBox(params.PC_X1 - params.PC_X0, params.PC_Y1 - params.PC_Y0,
                   params.PC_H, Vector(params.PC_X0, params.PC_Y0, top)),
      params.PC_KG)
solid("ControlShelf",
      Part.makeBox(params.PC_X1 - params.PC_X0, params.PC_Y1 - params.PC_Y0,
                   params.SHELF_Z1 - params.SHELF_Z0,
                   Vector(params.PC_X0, params.PC_Y0, params.SHELF_Z0)),
      params.SHELF_KG)
solid("PowerBlock",
      Part.makeBox(params.POWER_X1 - params.POWER_X0,
                   params.POWER_Y1 - params.POWER_Y0, params.POWER_H,
                   Vector(params.POWER_X0, params.POWER_Y0, top)),
      params.POWER_KG)



# --------------------------------------------------------------- the mast foot
# It was a solid 120 x 120 x 112 block with a typed 1.0 kg until 2026-09-17: no
# wall, no flange, no hole for the four bolts that hold the whole upper body on.
# mast-foot-fixing.py had to ASSUME a x1.5 prying factor because there was no
# flange to compute one from, so the foot's own section is now built.
#
# Four pieces, bottom to top:
#   flange   120 square, bolted through deck 1 into the spine at +-MAST_BOLT
#   bosses   local thickening at each bolt, and the seat the washer lands on
#   box      MAST_BOX square tube - the spreader between the bolts and the column
#   cap      thick, because the 40 mm column BUTTS onto it across a 66 mm bore
#
# The column-to-foot joint itself is NOT designed: the model shows the column
# standing on the cap, and a butt joint is not a moment connection. See
# chassis/studies/mast-foot-fixing.md.
def mast_foot(z0):
    half, box = MAST_FOOT / 2.0, MAST_BOX / 2.0
    z_wall = z0 + MAST_FLANGE_T
    z_cap = COL_Z0 - MAST_CAP_T          # the foot's top face

    foot = Part.makeBox(MAST_FOOT, MAST_FOOT, MAST_FLANGE_T,
                        Vector(-half, -half, z0))
    # hollow box, flange top to the underside of the cap
    foot = foot.fuse(
        Part.makeBox(MAST_BOX, MAST_BOX, z_cap - z_wall,
                     Vector(-box, -box, z_wall)).cut(
            Part.makeBox(MAST_BOX - 2 * MAST_WALL, MAST_BOX - 2 * MAST_WALL,
                         z_cap - z_wall + 2,
                         Vector(-box + MAST_WALL, -box + MAST_WALL, z_wall - 1))))
    # cap, with the cable way through it
    foot = foot.fuse(
        Part.makeBox(MAST_BOX, MAST_BOX, MAST_CAP_T,
                     Vector(-box, -box, z_cap)).cut(
            Part.makeBox(MAST_BORE, MAST_BORE, MAST_CAP_T + 2,
                         Vector(-MAST_BORE / 2, -MAST_BORE / 2, z_cap - 1))))
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = Vector(sx * MAST_BOLT, sy * MAST_BOLT, z0)
            foot = foot.fuse(Part.makeCylinder(
                MAST_BOSS_D / 2, MAST_FLANGE_T + MAST_BOSS_H, c))
            foot = foot.cut(Part.makeCylinder(
                MAST_SLEEVE_OD / 2 + MAST_SLEEVE_FIT,
                MAST_FLANGE_T + MAST_BOSS_H + 2, c + Vector(0, 0, -1)))
    return foot


def mast_sleeves(z0):
    """The four 6061 tubes the bolts actually clamp. Nothing else in the stack
    is metal all the way through: PETG under a preloaded M6 washer yields."""
    out = None
    for sx in (-1, 1):
        for sy in (-1, 1):
            s = Part.makeCylinder(
                MAST_SLEEVE_OD / 2, MAST_FLANGE_T + MAST_BOSS_H,
                Vector(sx * MAST_BOLT, sy * MAST_BOLT, z0)).cut(
                Part.makeCylinder(
                    MAST_SLEEVE_ID / 2, MAST_FLANGE_T + MAST_BOSS_H + 2,
                    Vector(sx * MAST_BOLT, sy * MAST_BOLT, z0 - 1)))
            out = s if out is None else out.fuse(s)
    return out


solid("MastFoot", mast_foot(top), 1.0)      # 1.0 was the placeholder literal
solid("MastSleeves", mast_sleeves(top))
# 35, not 50: a 70mm pedestal still carries a 97mm LiDAR, and 50 put the
# pedestal wall straight in front of the forward ToF.
solid("LidarPedestal", Part.makeCylinder(LIDAR_PEDESTAL_R, LIDAR_Z0 - top,
                                        Vector(LIDAR_X, 0, top)), 0.15)
solid("Lidar_A1M8", Part.makeCylinder(LIDAR_R, LIDAR_Z1 - LIDAR_Z0,
                                      Vector(LIDAR_X, 0, LIDAR_Z0)), 0.19)

# Deck 2 is the waist plate - a narrow structural tie and a cable route, not
# a shelf. The electronics it used to carry went up into the tower, out of the
# LiDAR's line of sight, and on 2026-09-23 down onto deck 1 under the lid.
solid("Deck2", Part.makeBox(DECK2_XY, DECK2_XY, DECK2_T,
                            Vector(-DECK2_XY / 2, -DECK2_XY / 2,
                                   WAIST_Z0 - DECK2_T)).cut(
    Part.makeBox(COL_SIDE + 2, COL_SIDE + 2, DECK2_T + 4,
                 Vector(-(COL_SIDE + 2) / 2, -(COL_SIDE + 2) / 2,
                        WAIST_Z0 - DECK2_T - 2))), 0.6)


# ------------------------------------------------------- the base shell
# A wall only, open top and bottom. The casters swivel BELOW it - each needs a
# 190mm clear circle and the front pair sweeps 55mm past deck 1's edge, so
# wrapping them was never possible. They show, which is what temi and Pudu do.
def _skirt_ring(off, width, z0, z1):
    """A ring on the skirt's outline: `off` inboard of its outer face, `width`
    across, between two heights.

    The wall, the foot flange and both halves of every seam spigot are this
    one shape at different offsets. That is not tidiness - it is why they
    share surfaces exactly and so fuse into ONE solid rather than sitting
    beside each other.
    """
    return rounded_box(BASE_XR + off, BASE_XF - off,
                       -(BASE_Y - off), BASE_Y - off,
                       z0, z1, SKIRT_R - off).cut(
        rounded_box(BASE_XR + off + width, BASE_XF - off - width,
                    -(BASE_Y - off - width), BASE_Y - off - width,
                    z0 - 1, z1 + 1, SKIRT_R - off - width))


def _skirt_block(axis, at0, at1):
    """A block over the whole skirt, clipped on ONE axis to at0..at1."""
    lo = [BASE_XR - 50.0, -BASE_Y - 50.0, SKIRT_Z0 - 10.0]
    hi = [BASE_XF + 50.0, BASE_Y + 50.0, SKIRT_Z1 + 10.0]
    i = 0 if axis == "X" else 1
    lo[i], hi[i] = max(lo[i], at0), min(hi[i], at1)
    return Part.makeBox(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2],
                        Vector(*lo))


def _skirt_past(seam, sign):
    """One side of a seam's cut plane: +1 the side the walk goes TO, -1 the
    side it comes FROM. A plane cuts the outline in two places and this is
    what keeps a panel to the one that is its own."""
    axis, at, walk = seam
    big = 10000.0
    return (_skirt_block(axis, at, big) if sign * walk > 0
            else _skirt_block(axis, -big, at))


skirt = _skirt_ring(0.0, SKIRT_T, SKIRT_Z0, SKIRT_Z1)
# The foot each panel is screwed down through. Nothing reaches the skirt from
# inside - unlike the mast cover it has no column to hang off - so the fixing
# has to be at the bottom, and a 3 mm wall on a deck edge is a line, not a
# land. See params.py, which also records what it costs deck 1.
skirt_flange = _skirt_ring(SKIRT_T, SKIRT_FLANGE, SKIRT_Z0,
                           SKIRT_Z0 + SKIRT_FLANGE_T)
# The seam strips. They start ABOVE the flange so two flanges can butt at a
# seam without a nose landing on one. Root and nose, as the old tower's spigot
# had them: the root springs from the wall's own inner face and so is part of
# its panel, the nose steps back by the fit and that step is the clearance the
# next panel takes.
# What the lid lands on - ADR-0009. The same ring as the foot, at the other
# end of the wall, and the lid's land goes from the wall's own 3 mm to 18.
skirt_seat = _skirt_ring(SKIRT_T, SKIRT_SEAT, SKIRT_Z1 - SKIRT_SEAT_T,
                         SKIRT_Z1)
# The strips run BETWEEN the two flanges. They stop below the seat for the
# reason they start above the foot: a strip laps 15 mm into the next panel,
# and one still standing at SKIRT_Z1 would be inside that panel's seat.
_SPIGOT_Z0 = SKIRT_Z0 + SKIRT_FLANGE_T
_SPIGOT_Z1 = SKIRT_Z1 - SKIRT_SEAT_T
_spigot_root = _skirt_ring(SKIRT_T, SKIRT_T + SKIRT_SPIGOT_FIT,
                           _SPIGOT_Z0, _SPIGOT_Z1)
_spigot_nose = _skirt_ring(SKIRT_T + SKIRT_SPIGOT_FIT, SKIRT_T,
                           _SPIGOT_Z0, _SPIGOT_Z1)

# Sprung on rails, so contact is detected before anything rigid arrives.
solid("Bumper", Part.makeBox(BUMP_TRAVEL, 2 * BUMP_Y, BUMP_Z1 - BUMP_Z0,
                             Vector(BUMP_X1 - BUMP_TRAVEL, -BUMP_Y, BUMP_Z0)),
      0.3)


# ---------------------------------------------- the ToF ring and cliff pair
def oriented_box(l, w, h, cx, cy, cz, deg, pitch=0.0):
    """Box of l (outward) x w x h, centred at (cx,cy,cz), yawed by deg and
    pitched nose-down by pitch."""
    b = Part.makeBox(l, w, h, Vector(-l / 2, -w / 2, -h / 2))
    b.Placement = Placement(Vector(cx, cy, cz),
                            Rotation(Vector(0, 0, 1), deg).multiply(
                                Rotation(Vector(0, 1, 0), pitch)))
    return b


# The body pitches about its own centre, so the centre is set back along the
# tilted axis: that keeps the face centre at TOF_Z, where tof-coverage.py
# puts it.
windows = None
for tag, px, py, deg in TOF_RING:
    win = oriented_box(40.0, TOF_WIN_W, TOF_WIN_H, px, py, TOF_Z, deg)
    windows = win if windows is None else windows.fuse(win)
    rad, tilt = math.radians(deg), math.radians(TOF_TILT)
    back = TOF_FACE_IN + TOF_BODY_L / 2 * math.cos(tilt)
    solid("ToF_%s" % tag,
          oriented_box(TOF_BODY_L, TOF_BODY_W, TOF_BODY_H,
                       px - back * math.cos(rad), py - back * math.sin(rad),
                       TOF_Z + TOF_BODY_L / 2 * math.sin(tilt), deg, TOF_TILT),
          0.012)

# FOUR PANELS, not one: 540 mm of skirt across a 420 mm machine. The seams are
# the four alternate tangent points in params.SKIRT_SEAMS - and it was the
# six-sensor ToF ring, not the bed, that ruled the roomier corner-centre split
# out. Two sensors since 2026-09-23 leave the corners free; the seams have not
# been re-decided. See chassis/studies/shell-splitting.md.
#
# Each panel is one flat face plus one corner. It keeps what is beyond the
# seam it starts at and before the seam it ends at, carries the spigot at the
# seam it STARTS at, and stands on its own length of foot flange - so every
# panel has one spigot and one plain edge, and all four lift straight up.
skirt = skirt.cut(windows)
skirt_feet = {}
for _i, _tag in enumerate(SKIRT_PANELS):
    _a = SKIRT_SEAMS[_i]
    _b = SKIRT_SEAMS[(_i + 1) % len(SKIRT_SEAMS)]
    _to = _skirt_past(_b, -1)
    _region = _skirt_past(_a, +1).common(_to)
    _foot = skirt_flange.common(_region)
    skirt_feet[_tag] = _foot            # kept: the foot has to LAND on deck 1
    # No per-panel seat figure to keep: the deck is cut back at the wheel
    # wells so a foot may hang, but the lid covers the whole outline.
    _panel = skirt.common(_region).fuse(_foot).fuse(
        skirt_seat.common(_region))
    # The spigot straddles the START seam: SKIRT_LAP of root inside this panel
    # and SKIRT_LAP of nose back past the seam into the previous one. The end
    # seam would put that 15 mm along the panel's LONG axis; the start seam is
    # at right angles to the flat face, so it lands on the short one.
    _ax, _at, _walk = _a
    _root = _skirt_block(_ax, _at, _at + SKIRT_LAP)
    _nose = _skirt_block(_ax, _at - SKIRT_LAP, _at)
    if _walk < 0:
        _root, _nose = _nose, _root
    _panel = _panel.fuse(_spigot_root.common(_to).common(_root))
    _panel = _panel.fuse(_spigot_nose.common(_to).common(_nose))
    solid("BaseSkirt_%s" % _tag, _panel, 0.9 / len(SKIRT_PANELS))

# The proud plate follows the outer rim. The study prices the inner opening;
# this includes the narrow wall-top band as well. No seat, lip or fixing is
# added. Cut overlapping openings as solids, so the mast footprint inside
# Deck2 is removed only once.
lid_blank = rounded_box(BASE_XR, BASE_XF, -BASE_Y, BASE_Y,
                         LID_Z0, LID_Z1, SKIRT_R)
lid_openings = Part.makeBox(DECK2_XY, DECK2_XY, LID_T,
                            Vector(-DECK2_XY / 2, -DECK2_XY / 2, LID_Z0))
lid_openings = lid_openings.fuse(Part.makeBox(
    MAST_FOOT, MAST_FOOT, LID_T,
    Vector(-MAST_FOOT / 2, -MAST_FOOT / 2, LID_Z0)))
lid_openings = lid_openings.fuse(Part.makeCylinder(
    LIDAR_PEDESTAL_R, LID_T, Vector(LIDAR_X, 0, LID_Z0)))
lid_plate = lid_blank.cut(lid_openings).removeSplitter()
lid_pieces = {}
lid_covered = None
for _i, _tag in enumerate(SKIRT_PANELS):
    # Use the skirt's existing seam planes without changing their positions.
    _region = _skirt_past(SKIRT_SEAMS[_i], +1).common(
        _skirt_past(SKIRT_SEAMS[(_i + 1) % len(SKIRT_SEAMS)], -1))
    _piece = lid_plate.common(_region)
    lid_pieces[_tag] = _piece
    lid_covered = _piece if lid_covered is None else lid_covered.fuse(_piece)
# The sole remainder is the strip beside Deck2 specified by base-lid.md.
# Deriving it by subtraction avoids duplicating its coordinates.
lid_pieces["F"] = lid_pieces["F"].fuse(lid_plate.cut(lid_covered)).removeSplitter()
for _tag in SKIRT_PANELS:
    _piece = lid_pieces[_tag].removeSplitter()
    assert _piece.isValid() and len(_piece.Solids) == 1, "invalid lid " + _tag
    solid("BaseLid_%s" % _tag, _piece)

# Check the assembly, not just each printable piece: no missing strip and
# no double-counted material at a seam. Numerical tolerances are not sizes.
lid_union = lid_pieces[SKIRT_PANELS[0]]
for _tag in SKIRT_PANELS[1:]:
    lid_union = lid_union.fuse(lid_pieces[_tag])
assert lid_plate.cut(lid_union).Volume < 1e-6, "lid does not close"
assert abs(sum(s.Volume for s in lid_pieces.values()) - lid_union.Volume) < 1e-6
print("  lid plate          %.2f cm2, %.3f cm3, %.6f kg; Z %.1f..%.1f"
      % (lid_union.Volume / LID_T / 100, lid_union.Volume / 1000,
         sum(masses["BaseLid_%s" % t] for t in SKIRT_PANELS), LID_Z0, LID_Z1))

for tag, sy in (("L", 1), ("R", -1)):
    solid("Cliff_%s" % tag,
          Part.makeBox(CLIFF_L, CLIFF_W, CLIFF_H,
                       Vector(CLIFF_X - CLIFF_L / 2, sy * CLIFF_Y - CLIFF_W / 2,
                              CLIFF_Z - CLIFF_H)), 0.012)


# --------------------------------------------- the column, head and body
def sq_tube(side, wall, z0, z1):
    """Hollow square tube on the Z axis, centred on X=Y=0."""
    h = z1 - z0
    outer = Part.makeBox(side, side, h, Vector(-side / 2, -side / 2, z0))
    b = side - 2 * wall
    bore = Part.makeBox(b, b, h + 2, Vector(-b / 2, -b / 2, z0 - 1))
    return outer.cut(bore)


def column_of(head_z):
    """The fixed column reaches the head, so its length - and its mass - are
    set by head height. Returns (top Z, kg, centroid Z). Used once to build
    it and again for every row of the head-height sweep, so the two agree."""
    z1 = head_z - COL_TOP_GAP
    return z1, (z1 - COL_Z0) / 1000.0 * COL_KG_PER_M, (COL_Z0 + z1) / 2.0


COL_Z1, COLUMN_KG, _ = column_of(HEAD_Z)
def cross_holes(shape, z1, spigot=False):
    """Eight radial blind taps, or the matching tube clearance holes."""
    sp = COL_SIDE - 2 * COL_WALL - 2 * FORK_PLUG_FIT
    half = sp / 2 if spigot else COL_SIDE / 2
    depth = FORK_CROSS_DP if spigot else COL_WALL
    diameter = FORK_TAP_D if spigot else FORK_CROSS_D
    for inset in (FORK_CROSS_END, FORK_PLUG_H - FORK_CROSS_END):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shape = shape.cut(Part.makeCylinder(
                diameter / 2, depth,
                Vector(dx * half, dy * half, z1 - inset),
                Vector(-dx, -dy, 0)))
    return shape


column = cross_holes(sq_tube(COL_SIDE, COL_WALL, COL_Z0, COL_Z1), COL_Z1)
solid("Column", column, COLUMN_KG)

# D435 on the FRONT of the column, so navigation stays one static transform
# while the head tilts above it. It stands on the mast cover's face since
# 2026-09-23; its bracket has to reach through the cover to the tube, because
# a printed cover is no camera mount. The bracket is not drawn.
solid("DepthCam_D435", Part.makeBox(D435_L, D435_W, D435_H,
                                    Vector(MAST_COVER_W / 2, -D435_W / 2,
                                           DEPTH_CAM_Z - D435_H / 2)), DEPTH_KG)

# The head. Display, telepresence camera, microphone and speaker on one tilt
# axis at Z 1500 - the ONLY joint above the wheels.
#
# The panel is the owned 7in LCDwiki, and it is small for telepresence. The
# thing designed to outlast it is not the aperture but the YOKE INTERFACE:
# a bigger screen means reprinting one part, not redrawing the robot.
def soft_box(x0, x1, y0, y1, z0, z1, r):
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))
    return b.makeFillet(r, b.Edges)


hx, hy = HEAD_L / 2.0, HEAD_W / 2.0
hz0, hz1 = HEAD_Z - HEAD_H / 2.0, HEAD_Z + HEAD_H / 2.0
head = soft_box(-hx, hx, -hy, hy, hz0, hz1, params.HEAD_EDGE_R).cut(
    soft_box(-hx + HEAD_WALL, hx - HEAD_WALL, -hy + HEAD_WALL, hy - HEAD_WALL,
             hz0 + HEAD_WALL, hz1 - HEAD_WALL, params.HEAD_EDGE_R - HEAD_WALL))

# Aperture through the front wall, sized on the panel's ACTIVE area; behind
# it a pocket sized on its outline, so the bezel hides the panel's border.
head = head.cut(Part.makeBox(HEAD_WALL + 4, 156.0, 88.0,
                             Vector(hx - HEAD_WALL - 2, -78.0, DISP_Z - 44.0)))
head = head.cut(Part.makeBox(DISP_T + 2, DISP_W + 1.2, DISP_H + 1.2,
                             Vector(hx - HEAD_WALL - DISP_T - 1,
                                    -(DISP_W + 1.2) / 2,
                                    DISP_Z - (DISP_H + 1.2) / 2)))
# camera eye, two microphone ports beside it, and a speaker grille below
head = head.cut(Part.makeCylinder(11.0, HEAD_WALL + 4,
                                  Vector(hx - HEAD_WALL - 2, 0, CAM_Z),
                                  Vector(1, 0, 0)))
for y in (-40.0, 40.0):
    head = head.cut(Part.makeCylinder(2.5, HEAD_WALL + 4,
                                      Vector(hx - HEAD_WALL - 2, y, CAM_Z),
                                      Vector(1, 0, 0)))
for i in range(6):
    head = head.cut(Part.makeBox(HEAD_WALL + 4, 60.0, 4.0,
                                 Vector(hx - HEAD_WALL - 2, -30.0,
                                        SPK_Z - 14.0 + i * 6.0)))
solid("HeadShell", head, 0.38)

solid("Display_7in", Part.makeBox(DISP_T, DISP_W, DISP_H,
                                  Vector(hx - HEAD_WALL - DISP_T, -DISP_W / 2,
                                         DISP_Z - DISP_H / 2)), 0.30)
solid("HeadSpeaker", Part.makeCylinder(SPK_R, 26.0,
                                       Vector(hx - HEAD_WALL - 26, 0, SPK_Z),
                                       Vector(1, 0, 0)), 0.35)
solid("HeadCamera", Part.makeBox(22.0, 20.0, 20.0,
                                 Vector(hx - HEAD_WALL - 22, -10.0,
                                        CAM_Z - 10.0)), 0.15)
# 30 deep, not 40: the display's own 15mm body reaches back to X 9.9.
solid("TiltServo", Part.makeBox(30.0, 44.0, 40.0,
                                Vector(-hx + HEAD_WALL, -22.0,
                                       HEAD_Z - 20.0)), 0.30)

# The tilt fork. ADR-0008 put the axis on the column centreline, so the yoke
# stopped being a rear bracket and had to reach PAST the head on both sides.
# yoke-fork.py sized the arms and the joint; this draws what it sized, and
# then MEASURES the one clearance it assumed rather than restating it.
#
# Three parts, because the load path changes material twice: a printed fork,
# a 6061 plug whose spigot goes down INSIDE the bore, and the four sleeves
# the bolts actually clamp - the mast foot's answer, for the same reason.
# Its bolt pattern is the interface a future, larger head has to match.
FORK_IN = HEAD_W / 2.0 + FORK_GAP          # arm inner face
FORK_HALF = FORK_IN + FORK_ARM_T           # arm outer face - half the fork
FORK_Z0 = COL_Z1 + FORK_PLUG_T             # the base sits on the plug flange
FORK_Z1 = HEAD_Z + FORK_BOSS_D / 2.0       # the arms end at the boss


def column_top_plug(z1):
    """6061 plug: a flange on the tube top, a spigot down inside the bore.

    The spigot is what puts the couple into the tube wall, and it is inside
    the bore rather than around the tube - which is the whole reason
    ColumnShroud stopped being the obstruction tilt-yoke.py found.
    """
    sp = COL_SIDE - 2 * COL_WALL - 2 * FORK_PLUG_FIT
    plug = Part.makeBox(sp, sp, FORK_PLUG_H,
                        Vector(-sp / 2, -sp / 2, z1 - FORK_PLUG_H))
    plug = plug.fuse(Part.makeBox(
        FORK_PLUG_W, FORK_PLUG_W, FORK_PLUG_T,
        Vector(-FORK_PLUG_W / 2, -FORK_PLUG_W / 2, z1)))
    # the cable way, which is why the spigot is a tube and not a bar
    plug = plug.cut(Part.makeCylinder(
        FORK_CABLE_D / 2, FORK_PLUG_H + FORK_PLUG_T + 2,
        Vector(0, 0, z1 - FORK_PLUG_H - 1)))
    # M4 tapped pilots: full flange thickness is 1.5 x D.
    for sx in (-1, 1):
        for sy in (-1, 1):
            plug = plug.cut(Part.makeCylinder(
                FORK_TAP_D / 2, FORK_PLUG_T + 2,
                Vector(sx * FORK_BOLT, sy * FORK_BOLT, z1 - 1)))
    return cross_holes(plug, z1, spigot=True)


def tilt_fork(z0, z1):
    """Base plate, two arms and two bearing bosses, as one printed part."""
    # Grown past the square in X to carry the tilt end stops' posts.
    assert FORK_PLATE_XR >= FORK_FLANGE / 2 and FORK_PLATE_XF >= FORK_FLANGE / 2
    fork = Part.makeBox(FORK_PLATE_XR + FORK_PLATE_XF, 2 * FORK_HALF,
                        FORK_FLANGE_T, Vector(-FORK_PLATE_XR, -FORK_HALF, z0))
    for sy in (-1, 1):
        y0 = FORK_IN if sy > 0 else -FORK_HALF
        fork = fork.fuse(Part.makeBox(
            FORK_ARM_D, FORK_ARM_T, z1 - (z0 + FORK_FLANGE_T),
            Vector(-FORK_ARM_D / 2, y0, z0 + FORK_FLANGE_T)))
        fork = fork.fuse(Part.makeCylinder(
            FORK_BOSS_D / 2, FORK_ARM_T, Vector(0, y0, HEAD_Z),
            Vector(0, 1, 0)))
    # The four re-entrant X-side roots carry fore/aft arm bending.
    # Select by geometry, not OCC edge numbers; do not round into the head.
    fork = fork.removeSplitter()
    roots = []
    for edge in fork.Edges:
        bb = edge.BoundBox
        if (abs(bb.ZMin - (z0 + FORK_FLANGE_T)) < 1e-6
                and bb.ZLength < 1e-6 and bb.XLength < 1e-6
                and abs(abs(bb.XMin) - FORK_ARM_D / 2) < 1e-6
                and abs(bb.YLength - FORK_ARM_T) < 1e-6):
            roots.append(edge)
    assert len(roots) == 4, "Expected four arm-to-plate root edges"
    fork = fork.makeFillet(FORK_ROOT_R, roots)
    assert fork.isValid(), "Invalid fork root fillets"
    # the tilt bore, through both arms. NO BEARING IS SELECTED.
    fork = fork.cut(Part.makeCylinder(
        FORK_BORE_D / 2, 2 * FORK_HALF + 2,
        Vector(0, -FORK_HALF - 1, HEAD_Z), Vector(0, 1, 0)))
    # pockets for the four sleeves
    for sx in (-1, 1):
        for sy in (-1, 1):
            fork = fork.cut(Part.makeCylinder(
                FORK_SLEEVE_OD / 2 + FORK_SLEEVE_FIT, FORK_FLANGE_T + 2,
                Vector(sx * FORK_BOLT, sy * FORK_BOLT, z0 - 1)))
    return fork


def fork_sleeves(z0):
    """The four 6061 tubes the fork's bolts clamp, as the mast foot's do."""
    out = None
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = Vector(sx * FORK_BOLT, sy * FORK_BOLT, z0)
            s = Part.makeCylinder(FORK_SLEEVE_OD / 2, FORK_FLANGE_T, c).cut(
                Part.makeCylinder(FORK_SLEEVE_ID / 2, FORK_FLANGE_T + 2,
                                  c + Vector(0, 0, -1)))
            out = s if out is None else out.fuse(s)
    return out


plug = column_top_plug(COL_Z1)
assert plug.isValid() and len(plug.Solids) == 1
assert FORK_PLUG_T >= 1.5 * params.FORK_BOLT_D
assert FORK_CROSS_LE >= 1.5 * params.FORK_BOLT_D
assert FORK_CROSS_DP < (COL_SIDE - 2 * COL_WALL
                        - 2 * FORK_PLUG_FIT - FORK_CABLE_D) / 2
solid("ColumnTopPlug", plug)
print("  column plug        %.3f kg; CG Z %.1f mm"
      % (masses["ColumnTopPlug"], plug.Solids[0].CenterOfMass.z))
print("  plug cross joint   %d M4, Z %.2f / %.2f, thread %.2f mm"
      % (FORK_CROSS_N, COL_Z1 - FORK_CROSS_END,
         COL_Z1 - FORK_PLUG_H + FORK_CROSS_END, FORK_CROSS_LE))
# 0.15 was the placeholder box's literal, kept as print-plan.py's
# anchor the way MastFoot keeps its 1.0. The plug and the sleeves get
# none, because the box had no metal in it to be typed.
solid("TiltFork", tilt_fork(FORK_Z0, FORK_Z1), 0.15)
solid("ForkSleeves", fork_sleeves(FORK_Z0))

# The mast cover - 04B's slim straight cover round the column, in segments,
# with the cable channel down the back. It hangs off the COLUMN and starts
# above the LiDAR band, so nothing but the bare tube crosses the scan plane.
# It replaced the tower on 2026-09-23. How a segment holds on is not drawn.
def square_shell(side, wall, r, z0, z1):
    """Rounded square tube on the Z axis, centred on X=Y=0."""
    h = side / 2.0
    return rounded_box(-h, h, -h, h, z0, z1, r).cut(
        rounded_box(-h + wall, h - wall, -h + wall, h - wall,
                    z0 - 1, z1 + 1, r - wall))


def channel_piece(z0, z1):
    """One segment's length of cable channel: a plate standing MAST_CHANNEL_D
    proud of the rear face on two legs. It is cut at the cover's own seams,
    because one 751 mm strip is longer than the bed's diagonal."""
    xb, h = -MAST_COVER_W / 2, z1 - z0
    c = Part.makeBox(MAST_CHANNEL_T, MAST_CHANNEL_W, h,
                     Vector(xb - MAST_CHANNEL_D, -MAST_CHANNEL_W / 2, z0))
    for y in (-MAST_CHANNEL_W / 2, MAST_CHANNEL_W / 2 - MAST_CHANNEL_LEG):
        c = c.fuse(Part.makeBox(
            MAST_CHANNEL_D - MAST_CHANNEL_T, MAST_CHANNEL_LEG, h,
            Vector(xb - MAST_CHANNEL_D + MAST_CHANNEL_T, y, z0)))
    c = c.removeSplitter()
    assert c.isValid() and len(c.Solids) == 1
    return c


_seg = ((COL_Z1 - MAST_COVER_Z0 - (MAST_COVER_N - 1) * MAST_COVER_SEAM)
        / MAST_COVER_N)
for _i in range(MAST_COVER_N):
    _z0 = MAST_COVER_Z0 + _i * (_seg + MAST_COVER_SEAM)
    solid("MastCover_%d" % (_i + 1),
          square_shell(MAST_COVER_W, MAST_COVER_T, MAST_COVER_R,
                       _z0, _z0 + _seg))
    solid("MastChannel_%d" % (_i + 1), channel_piece(_z0, _z0 + _seg))

for _o in doc.Objects:
    if _o.Name.startswith("BaseLid_"):
        continue
    assert lid_union.common(_o.Shape).Volume < 1e-6, "lid clashes with " + _o.Name

doc.recompute()

# ------------------------------------------------------------ verification
def com_of(shape):
    """Centroid as (x, z). A boolean can hand back a Compound, which has no
    CenterOfMass of its own, so fall back to a volume-weighted sum."""
    try:
        c = shape.CenterOfMass
        return c.x, c.z
    except AttributeError:
        sols = shape.Solids
        if sols:
            v = sum(x.Volume for x in sols)
            return (sum(x.CenterOfMass.x * x.Volume for x in sols) / v,
                    sum(x.CenterOfMass.z * x.Volume for x in sols) / v)
        b = shape.BoundBox.Center
        return b.x, b.z


# centroid of every modelled object, resolved once
_COM = dict((n, com_of(doc.getObject(n).Shape)) for n in masses)
COM = dict((n, v[1]) for n, v in _COM.items())
COMX = dict((n, v[0]) for n, v in _COM.items())

# Where the mass sits. Mass alone does not say what to lighten: a part's
# share of the tipping MOMENT scales with its height, and taking mass out
# below the CG raises the CG. Both shares are printed for that reason.
_CAST = [p + t + s for t in ("F", "R") for s in ("L", "R")
         for p in ("CasterWheel_", "CasterSwivel_")]
GROUPS = [
    ("drive + running gear", [("hub motor + tyre    x2", ["Tyre_L", "Tyre_R"]),
                              ("caster + swivel     x4", _CAST),
                              ("dropout plate       x2", ["Dropout_L",
                                                          "Dropout_R"]),
                              ("spine cross-member", ["Spine"]),
                              ("dropout tie bracket x2",
                               ["TieBracket_L", "TieBracket_R"])]),
    ("structure",            [("deck 1", ["Deck1"]),
                              ("base skirt, 4 panels",
                               ["BaseSkirt_%s" % t for t in SKIRT_PANELS]),
                              ("base lid, 4 plates",
                               ["BaseLid_%s" % t for t in SKIRT_PANELS]),
                              ("front bumper", ["Bumper"]),
                              ("mast foot", ["MastFoot"]),
                              ("mast bolt sleeves  x4", ["MastSleeves"])]),
    ("column + mast cover",  [("column tube + brackets", ["Column"]),
                              ("mast cover, %d segments" % MAST_COVER_N,
                               ["MastCover_%d" % (i + 1)
                                for i in range(MAST_COVER_N)]),
                              ("rear cable channel, %d pieces" % MAST_COVER_N,
                               ["MastChannel_%d" % (i + 1)
                                for i in range(MAST_COVER_N)])]),
    ("power + compute",      [("battery, 8S LiFePO4 + tray",
                               ["Battery_8S", "Battery_Tray"]),
                              ("mini PC, SER5 Pro", ["MiniPC_SER5Pro"]),
                              ("control shelf, assumed", ["ControlShelf"]),
                              ("power block, reserved", ["PowerBlock"]),
                              ("deck 2, waist plate", ["Deck2"]),
                              ("driver ZLAC8015D", ["Driver_ZLAC8015D"])]),
    ("sensors + head",       [("ToF x%d + cliff pair x2" % len(TOF_RING),
                               ["ToF_%s" % t[0] for t in TOF_RING]
                               + ["Cliff_L", "Cliff_R"]),
                              ("head shell", ["HeadShell"]),
                              ("7in display panel", ["Display_7in"]),
                              ("speaker", ["HeadSpeaker"]),
                              ("camera + mics", ["HeadCamera"]),
                              ("tilt servo", ["TiltServo"]),
                              ("tilt fork + 6061 plug + sleeves x4",
                               ["TiltFork", "ColumnTopPlug",
                                "ForkSleeves"]),
                              ("RPLIDAR A1M8 + pedestal",
                               ["Lidar_A1M8", "LidarPedestal"]),
                              ("RealSense D435", ["DepthCam_D435"])]),
]

# A part added without a row here would vanish from the table while still
# counting in the total, so fail loudly rather than quietly under-report.
# A body with no mass never enters `masses` and so is not listed: that is how
# Ref_CGBall, Ref_CGPlane and Driver_Terminals stay out. They are geometry -
# a reference, or a clearance reservation - not part of the robot's mass.
_listed = [n for _, rows in GROUPS for _, names in rows for n in names]
assert sorted(_listed) == sorted(masses), \
    "mass table is out of date: %s" % sorted(set(masses) ^ set(_listed))

# a full-speed collision - 0.8 m/s stopped dead in 50mm - is the case that
# sizes the front caster offset. See design-plan.md 2.
COLLISION_A = 6.4       # m/s2
SIDE_ANG_MIN = 27.0     # deg, the margin 4 casters were chosen to keep

# Sideways, the support polygon is the convex hull of all six contact
# patches, so the edge sits at whichever of the tyres and the casters is
# further out. Caster TRAIL does not enter here: driving straight, the wheels
# trail straight back, which moves their contact patches along X, not Y.
HALF_WIDTH = max(TRACK / 2.0, CASTER_Y)

# Fore and aft it DOES enter, and against us. A trailing caster's contact
# patch sits CASTER_TRAIL behind its swivel axis when the robot is moving
# forward - so in the forward-collision case, which is the one that sizes the
# front caster, the robot stands on CASTER_F - TRAIL, not on CASTER_F. Modelling
# the mounting point instead of the contact patch flattered this by 40mm.
FRONT_SUPPORT = CASTER_F - CASTER_TRAIL
REAR_SUPPORT = abs(CASTER_R) - CASTER_TRAIL


def stability(head_z):
    """Mass, CG height and the tip numbers, for one head height. The head
    rides up and the column GROWS to reach it, so its mass grows too - a
    taller head is not just the same robot with the head moved."""
    dz = head_z - HEAD_Z
    m = mom = mom_x = 0.0
    for name, kg in masses.items():
        if name == "Column":
            continue                    # scales with head height, added below
        m += kg
        mom += kg * (COM[name] + (dz if name in MOVES_WITH_HEAD else 0.0))
        mom_x += kg * COMX[name]
    _, col_kg, col_z = column_of(head_z)
    m += col_kg                         # on the axle, so no X moment
    mom += col_kg * col_z
    for _, kg, z in UNMODELLED:
        m += kg
        mom += kg * z
    cg, cg_x = mom / m, mom_x / m
    # Fore and aft the lever runs from the CG, not the axle: a CG ahead of it
    # has more support behind and less in front.
    front, rear = FRONT_SUPPORT - cg_x, REAR_SUPPORT + cg_x
    return dict(mass=m, cg=cg, cg_x=cg_x, has_front=front,
                side=math.degrees(math.atan(HALF_WIDTH / cg)),
                front=math.degrees(math.atan(front / cg)),
                rear=math.degrees(math.atan(rear / cg)),
                # the geometry this CG demands, to compare against what we have
                need_half=cg * math.tan(math.radians(SIDE_ANG_MIN)),
                need_front=cg * COLLISION_A / 9.81)


st = stability(HEAD_Z)
m_tot, cg_z = st["mass"], st["cg"]
side_ang, front_ang, rear_ang = st["side"], st["front"], st["rear"]
# Swept radius is the farthest point of the ROBOT from the pivot, which is
# the drive axle at the origin - not the farthest caster. It used to be taken
# from the caster positions alone, which quietly ignored the deck corners
# sitting 55mm further out than any of them.
def radius_of(obj):
    # Tessellate rather than read the bounding box. A rounded corner does not
    # change a bounding box at all, so a bbox reading would report the square
    # figure and silently hide everything the fillet just bought.
    verts, _ = obj.Shape.tessellate(1.0)
    return max(math.hypot(v.x, v.y) for v in verts)


# Ref_ objects are drawn annotations, not parts of the robot - the CG marker
# at the bottom of this script is one. They are built after every check runs,
# but each check skips them anyway so that moving one earlier cannot quietly
# put a swept radius, a clash or a blocked LiDAR degree into the report.
def is_part(obj):
    return not obj.Name.startswith("Ref_")


parts = [o for o in doc.Objects if is_part(o)]

swept = max(radius_of(o) for o in parts)
swept_obj = max(parts, key=radius_of).Name
# And a swivel caster reaches further still while it is turning to follow.
swept_cast = math.hypot(CASTER_F, CASTER_Y) + CASTER_SWING

# does anything foul the wheels?
wheel_boxes = []
for side, sgn in (("L", 1), ("R", -1)):
    wheel_boxes.append(doc.getObject("Tyre_%s" % side).Shape.BoundBox)
clash = []
for o in parts:
    if o.Name.startswith(("Tyre_", "MotorCan_", "Axle_", "Dropout_")):
        continue
    for bb in wheel_boxes:
        if o.Shape.BoundBox.intersect(bb):
            common = o.Shape.common(Part.makeBox(
                bb.XLength, bb.YLength, bb.ZLength, Vector(bb.XMin, bb.YMin, bb.ZMin)))
            if common.Volume > 1.0:
                clash.append((o.Name, round(common.Volume / 1000.0, 1)))

# The foot flange takes SKIRT_FLANGE off deck 1's usable floor all the way
# round. That is a new constraint on everything standing on the deck, so
# measure what it fouls rather than trusting the packing studies to have
# known about a part that did not exist when they ran.
# And the flange has to LAND on deck 1 to be screwed to it. Deck 1 is cut back
# at the wheel wells, so the ring it stands on is not closed - measure how much
# of each panel's foot has deck under it rather than assuming.
_deck_up = deck.copy()
_deck_up.translate(Vector(0, 0, DECK_T))    # into the flange's own Z band
footing = [(t, 100.0 * skirt_feet[t].common(_deck_up).Volume
            / skirt_feet[t].Volume) for t in SKIRT_PANELS]
# Into the data file, so shell-splitting.py reports it without rebuilding.
for _t, _pc in footing:
    geom["BaseSkirt_%s" % _t]["foot_on_deck"] = round(_pc, 1)


# The casters' own footing, measured on the solids rather than argued from the
# outline: whether each stem's boss, grown by CASTER_MOUNT_MIN, has deck 1
# above it all round.
def caster_footing(px, py):
    disc = Part.makeCylinder(CASTER_BOSS_R + CASTER_MOUNT_MIN, DECK_T,
                             Vector(px, py, DECK_Z))
    share = disc.common(deck).Volume / disc.Volume
    return 100.0 * share, share >= 0.999


caster_feet = [(n,) + caster_footing(x, y) for n, x, y in CASTERS]

foot = []
for o in parts:
    if o.Name.startswith("BaseSkirt_"):
        continue
    bb = o.Shape.BoundBox
    if bb.ZMin > SKIRT_Z0 + SKIRT_FLANGE_T or bb.ZMax < SKIRT_Z0:
        continue
    c = o.Shape.common(skirt_flange)
    if c.Volume > 1.0:
        foot.append((o.Name, round(c.Volume / 1000.0, 1)))

# The seat's own version of both questions. It takes SKIRT_SEAT off the top of
# the compartment all the way round, in a band the packing studies measured to
# SKIRT_Z1 without knowing anything was in it.
seat_fouls = []
for o in parts:
    if o.Name.startswith("BaseSkirt_"):
        continue
    bb = o.Shape.BoundBox
    if bb.ZMin > SKIRT_Z1 or bb.ZMax < SKIRT_Z1 - SKIRT_SEAT_T:
        continue
    c = o.Shape.common(skirt_seat)
    if c.Volume > 1.0:
        seat_fouls.append((o.Name, round(c.Volume / 1000.0, 1)))

# And what the lid actually LANDS on, measured rather than added up: the lid's
# own volume standing over the wall top and over the seat, divided by its
# thickness. A seat with no lid above it would carry nothing.
def _land_on(ring_off, ring_w):
    probe = _skirt_ring(ring_off, ring_w, LID_Z0, LID_Z1)
    return lid_union.common(probe).Volume / LID_T / 100.0   # cm2


land_wall = _land_on(0.0, SKIRT_T)
land_seat = _land_on(SKIRT_T, SKIRT_SEAT)

# How far the seat COULD reach before it hit something. ADR-0009 had 2.0 mm
# of clearance from the packing study; this measures it off the solid, as the
# distance from the wall's own inner face to the nearest part in the band.
_inner = _skirt_ring(SKIRT_T, 0.02, SKIRT_Z1 - SKIRT_SEAT_T, SKIRT_Z1)
seat_room = None
for o in parts:
    if o.Name.startswith("BaseSkirt_") or o.Name.startswith("BaseLid_"):
        continue
    bb = o.Shape.BoundBox
    if bb.ZMin > SKIRT_Z1 or bb.ZMax < SKIRT_Z1 - SKIRT_SEAT_T:
        continue
    d = o.Shape.distToShape(_inner)[0]
    if seat_room is None or d < seat_room[1]:
        seat_room = (o.Name, d)

print("")
print("=" * 62)
print("  chassis-layout-v1")
print("=" * 62)
print("  objects            %d" % len(doc.Objects))
print("  column             fixed %.0f mm, head tilts %+.0f/%+.0f deg"
      % (COL_Z1 - COL_Z0, HEAD_TILT[0], HEAD_TILT[1]))
print("  total mass         %.1f kg   (all of it modelled geometry)" % m_tot)
print("  CG height          %.0f mm" % cg_z)
print("")
print("  %-32s %6s %7s %8s %8s" % ("where the mass is", "kg", "%mass",
                                   "%moment", "its Z"))
for _title, _rows in GROUPS:
    _kg = sum(masses[n] for _, ns in _rows for n in ns)
    _mom = sum(masses[n] * COM[n] for _, ns in _rows for n in ns)
    print("  %-32s %6.2f %6.1f%% %7.1f%% %6.0f mm"
          % (_title, _kg, 100 * _kg / m_tot, 100 * _mom / (m_tot * cg_z),
             _mom / _kg))
    for _label, _ns in _rows:
        _k = sum(masses[n] for n in _ns)
        _m = sum(masses[n] * COM[n] for n in _ns)
        print("      %-28s %6.2f %6.1f%% %7.1f%% %6.0f mm"
              % (_label, _k, 100 * _k / m_tot, 100 * _m / (m_tot * cg_z),
                 _m / _k))
print("")
print("  A part above Z %.0f lowers the CG when lightened; below, it raises it."
      % cg_z)
print("")

# The fore/aft support figures below are measured from the CG, not from the
# origin. They were taken from the origin until 2026-09-23, which was right
# only while the CG sat on the drive axle; the electronics coming down onto
# deck 1 put it 16 mm ahead. It also decides whether a 3-wheel layout is even
# arguable.
cg_x = sum(masses[n] * COMX[n] for n in masses) / sum(masses.values())
print("  CG fore/aft        X %+.1f mm from the drive axle  -  the support"
      " below is measured from it" % cg_x)

# params.py carries all three of these so drive-check.py and every study can
# run without FreeCAD. They are outputs of THIS script, so compare them here.
# The old check covered two of the three on a 0.3 kg / 5 mm tolerance, which is
# loose enough to hide a change larger than the mast foot's whole mass - and it
# ran before cg_x existed, which is why CG X was never checked at all.
for _line in params.stale(("ROBOT_KG", m_tot, 0.005), ("CG_MM", cg_z, 0.05),
                          ("CG_X_MM", cg_x, 0.005)):
    print(_line)
print("")
# The bumper is the cheapest stability part in the robot: it buys margin by
# lengthening the stop, not by moving the casters further out.
soft_a = COLLISION_A * 50.0 / (50.0 + BUMP_TRAVEL)
soft_need = cg_z * soft_a / 9.81
if st["has_front"] >= st["need_front"]:
    front_verdict = "OK"
elif st["has_front"] >= soft_need:
    front_verdict = "ONLY WITH THE BUMPER"
else:
    front_verdict = "FAIL"
print("  tip sideways       %.1f deg   (tips at %.2f m/s2)"
      % (side_ang, 9.81 * math.tan(math.radians(side_ang))))
print("  tip forward        %.1f deg   (needs %.0fmm at %.1f m/s2, has %.0f) %s"
      % (front_ang, st["need_front"], COLLISION_A, st["has_front"],
         front_verdict))
print("                     front caster is at %.0f, but it TRAILS %.0f"
      % (CASTER_F, CASTER_TRAIL))
print("  tip rearward       %.1f deg" % rear_ang)
print("  swept radius       %.0f mm  (%.0f dia)  set by %s"
      % (swept, 2 * swept, swept_obj))
print("  caster reach       %.0f mm while it swivels to follow  (%.0f dia)"
      % (swept_cast, 2 * swept_cast))
square = math.hypot(max(BASE_XF, abs(BASE_XR)), BASE_Y)
print("  corner radius      %.0f mm  -  square corners would be %.0f (%.0f dia)"
      % (SKIRT_R, square, 2 * square))
print("  bumper             %.0f mm travel  ->  %.1f m/s2 not %.1f, "
      "so it needs %.0fmm not %.0f"
      % (BUMP_TRAVEL, soft_a, COLLISION_A, soft_need, st["need_front"]))
print("")
print("  axle Z             %.1f     wheel top Z %.1f" % (AXLE_Z, AXLE_Z + TYRE_D / 2))
print("  deck top Z         %.1f     arch height %.1f" % (DECK_Z + DECK_T, AXLE_Z + TYRE_D / 2 - DECK_Z))
print("  ground clearance   %.1f mm" % DECK_Z)
print("  width over tyres   %.0f mm   base %.0f x %.0f"
      % (TRACK + TYRE_W, BASE_XF - BASE_XR, 2 * BASE_Y))
print("")
print("  wheel clashes      %s" % (clash if clash else "none"))
print("  skirt foot flange  %.0f mm inboard, Z %.0f..%.0f - fouls %s"
      % (SKIRT_FLANGE, SKIRT_Z0, SKIRT_Z0 + SKIRT_FLANGE_T,
         foot if foot else "nothing on deck 1"))
print("  flange ON deck 1   %s"
      % "  ".join("%s %.0f%%" % (t, pc) for t, pc in footing))
print("  casters            %.0f mm tall on a %.0f mm shim, wheel %.0f x %.0f"
      " trailing %.0f" % (CASTER_H, CASTER_SHIM, CASTER_D, CASTER_W,
                          CASTER_TRAIL))
print("  caster stems       boss + %.0f mm under deck 1  %s  %s"
      % (CASTER_MOUNT_MIN,
         "  ".join("%s %.0f%%" % (n, pc) for n, pc, _ in caster_feet),
         "OK" if all(ok for _, _, ok in caster_feet) else "DOES NOT MOUNT"))
print("  skirt lid seat     %.0f mm inboard, Z %.0f..%.0f - fouls %s"
      % (SKIRT_SEAT, SKIRT_Z1 - SKIRT_SEAT_T, SKIRT_Z1,
         seat_fouls if seat_fouls else "nothing under the lid"))
print("  the lid lands on   %.0f cm2 - %.0f on the wall top, %.0f on the seat"
      % (land_wall + land_seat, land_wall, land_seat))
if seat_room:
    print("  nearest to the seat %s at %.1f mm off the inner face,"
          " so %.1f mm clear of a %.0f mm seat"
          % (seat_room[0], seat_room[1], seat_room[1] - SKIRT_SEAT,
             SKIRT_SEAT))
print("")

# ------------------------------------------------- does anything interpenetrate
# The wheel check above only ever looked at the wheels. The column spent this
# whole session ending 50mm INSIDE the head and nothing complained, because
# the head was a lumped box - so check every pair, not one favoured pair.
#
# Concentric parts of one wheel assembly are meant to overlap; nothing else is.
CONCENTRIC = ("Tyre_", "MotorCan_", "Axle_")
pairs = []
objs = list(parts)
for i, a_obj in enumerate(objs):
    for b_obj in objs[i + 1:]:
        if (a_obj.Name.startswith(CONCENTRIC)
                and b_obj.Name.startswith(CONCENTRIC)
                and a_obj.Name[-1] == b_obj.Name[-1]):
            continue
        if not a_obj.Shape.BoundBox.intersect(b_obj.Shape.BoundBox):
            continue
        v = a_obj.Shape.common(b_obj.Shape).Volume
        if v > 100.0:
            pairs.append((a_obj.Name, b_obj.Name, v / 1000.0))
pairs.sort(key=lambda t: -t[2])
print("  interference       %s" % ("none" if not pairs else "%d pairs" % len(pairs)))
for n1, n2, cc in pairs[:8]:
    print("      %-20s %-20s %8.1f cm3" % (n1, n2, cc))
print("")

# ---------------------------------------------------- what the LiDAR can see
# The brief puts the A1M8 on the base at 20-30cm. It is a 360-degree scanner,
# but only where the robot's own body lets it look - and a blind rear arc is
# the arc Nav2 reverses into during its recovery behaviour. Bin the circle at
# one degree and mark what each object hides.
LIDAR_XY = (LIDAR_X, 0.0)

blocked = [None] * 360
for o in parts:
    if o.Name.startswith(("Lidar", "Tyre_", "MotorCan_", "Axle_")):
        continue
    bb = o.Shape.BoundBox
    if not (bb.ZMin <= SCAN_Z <= bb.ZMax):
        continue
    ang = sorted((math.degrees(math.atan2(y - LIDAR_XY[1], x - LIDAR_XY[0]))
                  % 360.0)
                 for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax))
    # The object hides the complement of the widest gap between its corners.
    gaps = [(ang[(i + 1) % 4] - ang[i]) % 360.0 for i in range(4)]
    start = ang[(gaps.index(max(gaps)) + 1) % 4]
    for d in range(int(round(360.0 - max(gaps))) + 1):
        blocked[int(start + d) % 360] = o.Name

clear = blocked.count(None)
runs, run = [], 0
for d in list(range(360)) + list(range(360)):     # twice, to close the wrap
    run = 0 if blocked[d % 360] else run + 1
    runs.append(run)
longest = min(max(runs), 360)
hidden = {}
for n in blocked:
    if n:
        hidden[n] = hidden.get(n, 0) + 1

# Can the robot actually stop for a cliff it has just seen? The warning is
# only the gap between the sensor and the front contact patch - and the caster
# TRAILS, so that patch is further back than the caster's mounting bolt.
warn = (CLIFF_X - FRONT_SUPPORT) / 1000.0
v_cliff = BRAKE_A * (-TOF_LATENCY
                     + math.sqrt(TOF_LATENCY ** 2 + 2 * warn / BRAKE_A))
print("  cliff sensors      X %.0f, %.0fmm ahead of the front contact patch"
      % (CLIFF_X, warn * 1000))
print("                     stops in time up to %.2f m/s (brake %.1f m/s2, "
      "%.0fms latency) %s"
      % (v_cliff, BRAKE_A, TOF_LATENCY * 1000,
         "OK" if v_cliff >= P_TARGET_MS else "CAP THE SPEED"))
print("")
print("  lidar A1M8         X %.0f, scan plane Z %.0f, waist slot Z %.0f-%.0f"
      % (LIDAR_XY[0], SCAN_Z, WAIST_Z0, WAIST_Z1))
print("  clear arc          %d deg of 360, longest run %d deg  %s"
      % (clear, longest, "OK" if clear >= 300 else "BLIND SPOT"))
for n, d in sorted(hidden.items(), key=lambda kv: -kv[1]):
    print("  blocked by         %-22s %d deg" % (n, d))
print("")
# The telescoping column's stiffness was guaranteed by the 150mm overlap
# rule. One fixed tube has no overlap to check, so check the tube itself: a
# cantilever off deck 2 carrying the head at its tip. A wobbling head is a
# telepresence fault, not just an aesthetic one - the camera rides on it.
col_len = COL_Z1 - COL_Z0
_bore = COL_SIDE - 2 * COL_WALL
i_col = (COL_SIDE ** 4 - _bore ** 4) / 12.0                        # mm^4
k_col = 3 * MATERIALS[COL_MAT]["e_mpa"] * i_col / col_len ** 3     # N/mm
# 0.23 of a cantilever's own mass acts at its tip, for the first mode
head_kg = sum(masses[n] for n in MOVES_WITH_HEAD)
f_col = math.sqrt(k_col * 1000.0
                  / (head_kg + 0.23 * COLUMN_KG)) / (2 * math.pi)

print("  column             Z %.0f - %.0f  (%.0f long, %.0f sq x %.0f wall)"
      % (COL_Z0, COL_Z1, col_len, COL_SIDE, COL_WALL))
print("  column material    %s, %.2f kg" % (COL_MAT, COLUMN_KG))
print("  head               Z %.0f, tilt %+.0f to %+.0f deg - the only joint"
      % (HEAD_Z, HEAD_TILT[0], HEAD_TILT[1]))
print("  column stiffness   %.1f N/mm, %.1f mm head sway at %.1f m/s2, "
      "%.1f Hz first mode"
      % (k_col, head_kg * COLLISION_A / k_col, COLLISION_A, f_col))
print("  depth cam Z        %.0f  (on the column, %s)"
      % (DEPTH_CAM_Z, "fixed" if DEPTH_CAM_Z <= COL_Z1 else "ABOVE THE COLUMN"))
print("  head swept radius  %.0f mm  (base %.0f)"
      % (math.hypot(HEAD_L / 2, HEAD_W / 2), swept))


# The plug and the fork's plate fill the space ADR-0008 kept under the head's
# sweep, so the gap that matters is head to fork, not head to column top. Only
# the solids can say it: the shell's filleted corners sweep less than a box.
def head_sweep_clearance(other, step=0.5):
    """Least gap between the tilting head shell and a part, and its angle."""
    shell = doc.getObject("HeadShell").Shape
    best = (float("inf"), 0.0)
    for i in range(int(round((HEAD_TILT[1] - HEAD_TILT[0]) / step)) + 1):
        a = HEAD_TILT[0] + i * step
        s = shell.copy()
        s.rotate(Vector(0, 0, HEAD_Z), Vector(0, 1, 0), a)
        d = s.distToShape(other)[0]
        if d < best[0]:
            best = (d, a)
    return best


fork = doc.getObject("TiltFork").Shape
fork_gap, fork_at = head_sweep_clearance(fork)
assert fork_gap >= params.FORK_SWEEP_MIN
print("  head sweep         clears TiltFork by %.2f mm at %+.1f deg"
      % (fork_gap, fork_at))
# The arms stand FORK_GAP beside the head at every angle, so the whole-fork
# figure can hide the plate - and the plate is what the sweep closes on.
plate_top = COL_Z1 + FORK_PLUG_T + FORK_FLANGE_T
plate = fork.common(Part.makeBox(
    2 * FORK_FLANGE, 2 * FORK_FLANGE, plate_top - COL_Z1,
    Vector(-FORK_FLANGE, -FORK_FLANGE, COL_Z1)))
plate_gap, plate_at = head_sweep_clearance(plate)
print("  head sweep         clears the fork plate by %.2f mm at %+.1f deg"
      % (plate_gap, plate_at))
print("")
ABOVE = (("Column",)
         + tuple("Mast%s_%d" % (kind, i + 1) for kind in ("Cover", "Channel")
                 for i in range(MAST_COVER_N))
         + ("HeadShell", "Display_7in", "HeadSpeaker", "HeadCamera",
            "TiltServo", "TiltFork", "ColumnTopPlug", "ForkSleeves"))
top_kg = sum(masses[n] for n in ABOVE)
top_mom = sum(masses[n] * COM[n] for n in ABOVE)
print("  head height sweep")
print("  column + head are %.0f%% of the mass and %.0f%% of the moment."
      % (100 * top_kg / m_tot, 100 * top_mom / (m_tot * cg_z)))
print("  'needs' is the caster geometry that head height demands; we have")
print("  half-width %.0f and front %.0f (after %.0fmm of caster trail and"
      % (HALF_WIDTH, st["has_front"], CASTER_TRAIL))
print("  the CG's %+.1f; a taller head shifts that a little)." % st["cg_x"])
print("  %-9s %-7s %-7s %-11s %-11s %-11s %s"
      % ("head mm", "CG mm", "side", "tips at", "needs half", "needs front", ""))
# The spare at the TALLEST row, printed rather than left as a subtraction.
# build-layout.md called it 4 mm until 2026-09-22 by taking the difference of
# two figures this sweep had already rounded to the millimetre.
_tall = stability(1800.0)
print("  at 1800 the front support spare is %.1f mm of %.0f"
      % (_tall["has_front"] - _tall["need_front"], _tall["has_front"]))
for h in range(1200, 1801, 100):
    r = stability(float(h))
    wide = HALF_WIDTH >= r["need_half"]
    if wide and r["has_front"] >= r["need_front"]:
        verdict = "ok"
    elif wide and r["has_front"] >= r["cg"] * soft_a / 9.81:
        verdict = "only with the bumper"
    else:
        verdict = "needs a wider base"
    print("  %-9d %-7.0f %-7.1f %-11s %-11s %-11s %s"
          % (h, r["cg"], r["side"],
             "%.2f m/s2" % (9.81 * math.tan(math.radians(r["side"]))),
             "%.0f mm" % r["need_half"], "%.0f mm" % r["need_front"],
             verdict))
print("=" * 62)

# ------------------------------------------------ draw the CG, don't just print it
# The CG is the single point the whole robot balances about: put the robot's
# whole modelled mass there and nothing about the tipping changes. It decides
# every stability figure above, and until now it existed only as a number in
# this output - which is no use when the question is why it sits where it does.
#
# No mass or height is quoted here on purpose. This comment carried "all
# 27.7 kg" and "why is that number 306" until 2026-09-21, against an actual
# 25.46 kg and 283 mm - both printed a few lines above, both drifted, and no
# guard covers a comment. A figure in a comment is a figure nothing checks.
#
# So mark it in the model. The ball is the balance point; the disc is the
# height plane it sits on, cutting the robot so the split between what is
# above it and what is below is visible at a glance. That split is the whole
# rule: lightening a part ABOVE the disc lowers the CG, below it RAISES it.
#
# Built last, after every check has run, and named Ref_ so none of them can
# see it - see is_part() above.
CG_BALL_R  = 30.0
CG_DISC_R  = 260.0      # inside the swept radius, so the camera is unmoved
solid("Ref_CGPlane", Part.makeCylinder(CG_DISC_R, 2.0, Vector(0, 0, cg_z - 1)))
solid("Ref_CGBall", Part.makeSphere(CG_BALL_R, Vector(cg_x, 0, cg_z)))

# --- the two data files every study reads. They used to be produced by a
# scratch helper outside the repo, which meant nothing regenerated them when the
# geometry moved. They are build outputs now.
import json as _json
_here = os.path.dirname(os.path.abspath(__file__))
_stamp = __import__("datetime").date.today().isoformat()
# What this model was built FROM, so a study can be told its data is older
# than the parameters it is reading. A date could not say that; see paths.py.
# The snapshot's values are hashed under the names of the files they copy,
# and computed here rather than by paths.model_fingerprint, which moves to v2.
_inputs = {"params.py": paths.value_hash(params),
           "part_mass.py": paths.value_hash(part_mass),
           "build/build-layout.py": paths.code_hash(
               os.path.join(paths.BUILD, "build-layout.py"))}
if not os.path.isdir(paths.V1_OUT):
    os.makedirs(paths.V1_OUT)
# Centroids to 0.01 mm. At 0.1 the CG print-plan.py sums back from this file
# landed 0.01 mm off this script's own on 2026-09-23, and every tip angle
# downstream of the two disagreed in its last digit.
with open(os.path.join(paths.V1_OUT, "print-geometry.json"), "w") as _f:
    _json.dump({"_source": "build-layout.py", "_built": _stamp,
                "_inputs": _inputs,
                "_note": "typed_kg is the literal this script used to carry "
                         "before the mass rule moved to part_mass.py. It is "
                         "inert - kept so the change stays visible.",
                "parts": {n: dict({"cm3": round(g["cm3"], 2),
                                   "cm2": round(g["cm2"], 2),
                                   "cm2_h": round(g["cm2_h"], 2),
                                   "bbox": g["bbox"],
                                   "solids": g["solids"],
                                   "tight": g["tight"],
                                   "kg": round(masses.get(n, 0.0), 3),
                                   "x": round(COMX.get(n, 0.0), 2),
                                   "z": round(COM.get(n, 0.0), 2)},
                                  **({"pieces": g["pieces"]}
                                     if "pieces" in g else {}),
                                  **({"foot_on_deck": g["foot_on_deck"]}
                                     if "foot_on_deck" in g else {}),
                                  **({"typed_kg": typed[n]} if n in typed else {}))
                          for n, g in sorted(geom.items())}},
               _f, indent=1)
with open(os.path.join(paths.V1_OUT, "model-volumes.json"), "w") as _f:
    _json.dump({"_source": "build-layout.py", "_built": _stamp,
                "_inputs": _inputs,
                "parts": {n: {"kg": round(masses.get(n, 0.0), 3),
                              "cm3": round(g["cm3"], 2),
                              "x": round(COMX.get(n, 0.0), 2),
                              "z": round(COM.get(n, 0.0), 2)}
                          for n, g in sorted(geom.items())}},
               _f, indent=1)
print("  data files       out/v1/print-geometry.json and model-volumes.json"
      " rewritten")

print("  CG marker          Ref_CGBall at X %+.1f Z %.0f, Ref_CGPlane r %.0f"
      % (cg_x, cg_z, CG_DISC_R))
print("")

out = os.path.join(paths.CAD, "chassis-layout-v1.FCStd")
doc.saveAs(out)


# --------------------------------- make it open visibly, see fcstd_gui.py
# Display colours only, after the 04B / Warm Simple exterior (ADR-0002):
# sage skirt, warm ivory lid, mast cover and head. They are not material or
# filament choices. A key matches the object of that name, or NAME_suffix.
PALETTE = {
    # exterior shell
    "BaseSkirt": "#8A9783", "BaseLid": "#E8E1D6", "MastCover": "#E8E1D6",
    "HeadShell": "#F2ECE3", "MastChannel": "#6F6A63", "TiltFork": "#B8B3AB",
    # sensors, bumper and screen
    "Lidar_A1M8": "#1D1D1B", "DepthCam_D435": "#1D1D1B",
    "HeadCamera": "#1D1D1B", "ToF": "#1D1D1B", "Cliff": "#1D1D1B",
    "Bumper": "#1D1D1B", "Display_7in": "#23272B",
    "LidarPedestal": "#3A3B3D", "HeadSpeaker": "#3A3B3D",
    "TiltServo": "#3A3B3D",
    # drive and casters
    "Tyre": "#2A2A2A", "MotorCan": "#3C3D3F",
    "CasterWheel": "#505050", "CasterSwivel": "#BEBEBC",
    # 6061 structure
    "Deck1": "#A7ABAF", "Deck2": "#A7ABAF", "Spine": "#A7ABAF",
    "Dropout": "#A7ABAF", "TieBracket": "#A7ABAF", "Axle": "#A7ABAF",
    "Column": "#A7ABAF", "ColumnTopPlug": "#A7ABAF", "MastFoot": "#A7ABAF",
    "MastSleeves": "#A7ABAF", "ForkSleeves": "#A7ABAF",
    # electronics on deck 1
    "Battery_8S": "#4F6272", "Battery_Tray": "#8E9195",
    "Driver_ZLAC8015D": "#3F4246", "Driver_Terminals": "#C8893E",
    "MiniPC_SER5Pro": "#2F3236", "ControlShelf": "#8E9195",
    "PowerBlock": "#5C5F63",
    # CG reference markers
    "Ref_CGBall": "#D85A30", "Ref_CGPlane": "#F0997B",
}


def palette_colour(name):
    for key, rgb in PALETTE.items():
        if name == key or name.startswith(key + "_"):
            return rgb
    raise KeyError("no PALETTE colour for %s - add one" % name)


bb = model_bbox(doc)
view_h = write_gui_document(out, [o.Name for o in doc.Objects], bb,
                            transparency={"Ref_CGPlane": 80},
                            colours={o.Name: palette_colour(o.Name)
                                     for o in doc.Objects})

print("saved %s (%d bytes)" % (out, os.path.getsize(out)))
print("  model bbox         X %.0f..%.0f  Y %.0f..%.0f  Z %.0f..%.0f"
      % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
print("  GuiDocument.xml    written - %d objects visible, isometric camera "
      "framed to %.0f mm" % (len(doc.Objects), view_h))
