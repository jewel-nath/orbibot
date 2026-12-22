"""Build chassis-layout-v3.FCStd, the v3 layout, from params.py.

Run:  "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-layout-v3.py

This is the assembly. The parts come from the modules in build/v3/, one per
family (ADR-0016); this adds them to one document in a fixed order, applies
part_mass.py's rule to every one, checks the whole robot - stability, reach,
footing, interference, the LiDAR's view, the head's sweep - and writes the
.FCStd and the two data files every study reads, in out/v3/. v2, which v3
began as, is frozen and built by build-layout-v2.py (build/v2/README.md),
and v1 by build-layout.py (build/v1/README.md).

Run through freecadcmd, NOT the MCP bridge. The bridge's execute_code hangs
and wedges the RPC server; freecadcmd has no GUI, no addon and no timeout,
booleans work, and the model is a script in git instead of a file nobody can
rebuild. Open the result in the GUI to look at it, and change the modules to
change it: an edit made in the GUI does not survive the next build.

Console mode has no ViewObject. Colours are written into GuiDocument.xml
from build/v3/palette.py at the end, and Visibility is set on every object,
without which everything opens hidden in the GUI.
"""
import importlib.util
import json
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
sys.path.insert(0, paths.BUILD)

import FreeCAD as App
import Part
from FreeCAD import Vector

import decisions as D
import params as P
import part_mass
from fcstd_gui import write_gui_document, model_bbox
from v3 import (base_shell, bumper, casters, decks, drive, dxf, fixings,
                flat, head, hold_downs, mast, mast_foot, palette, payload,
                rear_guard, sensors, shapes, tilt_fork, tool_paths)

NAME = "chassis-layout-v3"
SIDES = shapes.SIDES


def _study(name):
    """A study module, by its hyphenated filename, for a value it owns."""
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


doc = App.newDocument(NAME)
masses = {}   # object name -> kg, for the CG sum
typed = {}    # object name -> the literal the part carries beside the rule
geom = {}     # object name -> cm3, cm2, cm2_h, bbox, for print-geometry.json
# module -> the parts it drew, in print-geometry.json, so a study finds the
# head's parts, say, from the model rather than from a list of its own.
families = {}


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
    # curved face: a tyre read 179.68 across a true 173.00.
    # optimalBoundingBox() is the real measurement; the flag says which one
    # each part got, because the tight one can fail on an awkward shape.
    try:
        bb, tight = shape.optimalBoundingBox(), True
    except Exception:
        bb, tight = shape.BoundBox, False
    # A shape made of several DISCONNECTED solids is several parts to anyone
    # who has to make it, and the box around all of them is a shape nobody is
    # ever asked for. So the pieces are recorded too, and print-plan.py asks
    # the bed about those.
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


def solid(name, shape, kg=0.0, fastener=False):
    """Add a part, and take its mass from the RULE wherever one exists.

    part_mass.py owns the rule and this applies it. A literal a part carries
    beside the rule is kept as `typed`, so the two can be compared; it is the
    mass only for a part the rule does not cover.
    """
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    # Console mode has no ViewObject, and without this every object opens
    # HIDDEN in the GUI. Visibility is a Data property, so it survives the
    # save.
    o.Visibility = True
    g = geometry_of(shape)
    geom[name] = g
    derived = part_mass.mass_of(name, g, fastener)
    if derived is not None:
        masses[name] = derived
        if kg:
            typed[name] = kg
    elif kg:
        masses[name] = kg
    return o


def add(family, parts):
    for name, shape, kg in parts:
        solid(name, shape, kg, fastener=family == "fixings")
        families.setdefault(family, []).append(name)


# ------------------------------------------------------------------ the parts
# In this order, which is v1's: the order the GUI tree shows, and the order a
# tie between two parts is broken in below.
add("drive", drive.parts())
add("casters", casters.parts())
deck = decks.deck1()
add("decks", [("Deck1", deck, 3.0)])
add("rear_guard", rear_guard.parts())
add("rear_guard", [("RearGuardInserts", fixings.rear_guard_inserts(), 0.0)])
add("payload", payload.parts())
add("hold_downs", hold_downs.parts())
add("mast_foot", mast_foot.parts())
add("mast_foot", [("ShroudSleeves", fixings.shroud_sleeves(), 0.0),
                  ("ShroudInserts", fixings.shroud_inserts(), 0.0)])
add("sensors", sensors.lidar_parts())
add("decks", [("Deck2", decks.deck2(), 0.6)])
add("bumper", bumper.parts())
windows = sensors.tof_windows()
add("sensors", sensors.tof_parts())
skirt_parts, skirt_feet, skirt_flange, skirt_seat = base_shell.skirt(windows)
add("base_shell", skirt_parts)
add("base_shell", [("SkirtSleeves", fixings.skirt_sleeves(), 0.0)])
lid_parts, lid_union = base_shell.lid()
add("base_shell", lid_parts)
add("base_shell", [("LidSleeves", fixings.lid_sleeves(), 0.0)])
add("sensors", [("LidarSleeves", fixings.lidar_sleeves(), 0.0)])
print("  lid plate          %.2f cm2, %.3f cm3, %.6f kg; Z %.1f..%.1f"
      % (lid_union.Volume / P.LID_T / 100, lid_union.Volume / 1000,
         sum(masses["BaseLid_%s" % t] for t in P.SKIRT_PANELS),
         P.LID_Z0, P.LID_Z1))
add("sensors", sensors.cliff_parts())
add("sensors", [("CliffSleeves", fixings.cliff_sleeves(), 0.0)])
add("mast", mast.column_parts())
add("sensors", sensors.depth_cam_parts())
add("sensors", [("D435Sleeves", fixings.d435_sleeves(), 0.0)])
add("head", head.parts())
fork_parts = tilt_fork.parts()
add("tilt_fork", fork_parts)
plug = fork_parts[0][1]
print("  column plug        %.3f kg; CG Z %.1f mm"
      % (masses["ColumnTopPlug"], plug.Solids[0].CenterOfMass.z))
print("  plug cross joint   %d M4 x %d, Z %.2f / %.2f, thread %.2f mm, each"
      " filling %.2f"
      % (P.FORK_CROSS_N, P.FORK_CROSS_L, mast.COL_Z1 - P.FORK_CROSS_END,
         mast.COL_Z1 - P.FORK_PLUG_H + P.FORK_CROSS_END, P.FORK_CROSS_LE,
         P.FORK_CROSS_ENGAGE))
print("  base plug          %.3f kg; %.0f mm square x %.0f mm flange, spigot to"
      " Z %.0f" % (masses["ColumnBasePlug"], P.MAST_FOOT, P.PLUG_T,
                   P.COL_Z0 + P.PLUG_H))
print("  base cross joint   %d %s x %d, front and rear Z %.0f / %.0f, sides Z"
      " %.0f / %.0f,\n                     thread %.2f mm, each filling %.2f"
      % (len(mast_foot.cross_bolts()), P.PLUG_CROSS_M, P.PLUG_CROSS_L,
         P.PLUG_Z_X[0], P.PLUG_Z_X[1], P.PLUG_Z_Y[0], P.PLUG_Z_Y[1],
         P.PLUG_CROSS_LE, P.PLUG_CROSS_ENGAGE))
add("mast", mast.cover_parts())
# The cover's rivnuts, set in the column: not weighed, as no fastener is.
add("mast", [("MastRivnuts", fixings.cover_rivnuts(), 0.0)])

for _o in doc.Objects:
    if _o.Name.startswith("BaseLid_"):
        continue
    assert lid_union.common(_o.Shape).Volume < 1e-6, \
        "lid clashes with " + _o.Name

# Every fastener, drawn with its washers and nuts and weighed as steel where
# it stands, and the room a socket needs to reach each nut under the spine
# from below.
bolt_stacks, sockets = fixings.parts()
add("fixings", bolt_stacks)
for _name, _shape, _len, _size in sockets:
    _o = doc.addObject("Part::Feature", _name)
    _o.Shape = _shape
    _o.Visibility = True

# The bumper band's rooms, RESERVED in params.py until the band is designed:
# where it moves, its slides and its rests (ADR-0034). Drawn so the GUI shows
# them and the checks below can test against them, but they are not parts: no
# mass, not in the data files, and is_part() leaves them out.
reserved = bumper.reservations()
# And the sensors' rooms, the rear cliff pair's and the side windows', the
# same way (ADR-0031), and the room round the driver for the motors' leads
# and the column's cables (ADR-0033).
sensor_rooms = sensors.reservations()
driver_rooms = payload.reservations()
for _name, _shape in reserved + sensor_rooms + driver_rooms:
    _o = doc.addObject("Part::Feature", _name)
    _o.Shape = _shape
    _o.Visibility = True
# ADR-0013's travel is the owner's requirement, not a parameter to trade.
assert P.BUMP_TRAVEL >= D.BUMPER_TRAVEL_MIN

doc.recompute()

COL_Z1 = mast.COL_Z1
HEAD_TILT = P.HEAD_TILT
# The head rides up when head height changes and the column GROWS to reach
# it, which stability() adds; the head and its fork move with it, and so do
# the fasteners in them, whose every part but the column moves.
joint_recs = fixings.joints()
MOVES_WITH_HEAD = set(families["head"] + families["tilt_fork"])
MOVES_WITH_HEAD |= set(
    n for j in joint_recs
    if all(any(fixings.matches(p, m) for m in MOVES_WITH_HEAD)
           for p, _role in j.parts if p != "Column")
    for n in families["fixings"] if n.split("_")[0] == j.name)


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
_CAST = [p + n for n, _x, _y in casters.STATIONS
         for p in ("CasterWheel_", "CasterSwivel_")]
def _fast(*joints):
    """The fasteners of the joints named."""
    return [n for n in families["fixings"] if n.split("_")[0] in joints]


GROUPS = [
    ("drive + running gear", [("hub motor + tyre    x2", ["Tyre_L", "Tyre_R"]),
                              ("caster + swivel     x%d"
                               % len(casters.STATIONS), _CAST),
                              ("dropout + axle spacer x2",
                               ["Dropout_L", "Dropout_R", "AxleSpacer_L",
                                "AxleSpacer_R"]),
                              ("T-spine", ["Spine"]),
                              ("dropout tie bracket x2",
                               ["TieBracket_L", "TieBracket_R"])]),
    ("structure",            [("deck 1", ["Deck1"]),
                              ("base skirt, %d panels + sleeves"
                               % len(P.SKIRT_PANELS),
                               ["BaseSkirt_%s" % t for t in P.SKIRT_PANELS]
                               + ["SkirtSleeves"]),
                              ("base lid, %d plates + sleeves"
                               % len(P.SKIRT_PANELS),
                               ["BaseLid_%s" % t for t in P.SKIRT_PANELS]
                               + ["LidSleeves"]),
                              ("rear guards x2 + inserts",
                               ["RearGuard_L", "RearGuard_R",
                                "RearGuardInserts"]),
                              ("front bumper", ["Bumper"]),
                              ("column base plug, 6061", ["ColumnBasePlug"]),
                              ("shroud + sleeves + inserts",
                               ["MastShroud", "ShroudSleeves",
                                "ShroudInserts"])]),
    ("column + mast cover",  [("column tube + rivnuts",
                               ["Column", "MastRivnuts"]),
                              ("mast cover, %d segments" % P.MAST_COVER_N,
                               ["MastCover_%d" % (i + 1)
                                for i in range(P.MAST_COVER_N)]),
                              ("rear cable channel, %d pieces"
                               % P.MAST_COVER_N,
                               ["MastChannel_%d" % (i + 1)
                                for i in range(P.MAST_COVER_N)])]),
    ("power + compute",      [("8S LiFePO4 + tray and bars",
                               ["Battery_8S", "Battery_Tray", "PackPads",
                                "PackBars", "PackPosts"]),
                              ("mini PC + tray and frame",
                               ["MiniPC_SER5Pro", "MiniPCTray",
                                "MiniPCSpacers", "MiniPCFrame",
                                "MiniPCPads"]),
                              ("control shelf + plate",
                               ["ControlShelf", "ShelfPlate"]),
                              ("power block + tray",
                               ["PowerBlock", "PowerTray", "PowerSpacers"]),
                              ("deck 2, waist plate", ["Deck2"]),
                              ("ZLAC8015D + upright",
                               ["Driver_ZLAC8015D", "DriverBracket"])]),
    ("sensors + head",       [("ToF x%d + cliff pair x2" % len(P.TOF_RING),
                               ["ToF_%s" % t[0] for t in P.TOF_RING]
                               + ["Cliff_L", "Cliff_R"]),
                              ("cliff blocks x2 + sleeves",
                               ["CliffBlock_L", "CliffBlock_R",
                                "CliffSleeves"]),
                              ("head shell", ["HeadShell"]),
                              ("7in display panel", ["Display_7in"]),
                              ("speaker", ["HeadSpeaker"]),
                              ("camera + mics", ["HeadCamera"]),
                              ("tilt servo", ["TiltServo"]),
                              ("tilt fork + 6061 plug + sleeves x4",
                               ["TiltFork", "ColumnTopPlug",
                                "ForkSleeves"]),
                              ("RPLIDAR A1M8 + adapter + pedestal",
                               ["Lidar_A1M8", "LidarAdapter", "LidarPedestal",
                                "LidarSleeves"]),
                              ("RealSense D435 + bracket",
                               ["DepthCam_D435", "D435Bracket", "D435Tongue",
                                "D435Sleeves"])]),
    ("fasteners",            [("under deck 1, the spine's",
                               _fast("MastBolt", "DeckBolt", "StemBolt",
                                     "TieBolt")),
                              ("skirt and pedestal feet",
                               _fast("SkirtBolt", "PedestalBolt")),
                              ("the rear guards'", _fast("RearGuardScrew")),
                              ("deck 1's hold-downs",
                               _fast("DriverFootBolt", "DriverBolt",
                                     "PackBolt", "PowerTrayBolt",
                                     "ShelfBolt")),
                              ("the cliff blocks'", _fast("CliffBolt")),
                              ("lid and LiDAR adapter",
                               _fast("LidBolt", "LidarBolt")),
                              ("shroud and deck 2",
                               _fast("ShroudBolt", "Deck2Screw")),
                              ("column, fork and D435",
                               _fast("PlugCrossBolt", "ForkCrossBolt",
                                     "ForkBolt", "CoverScrew", "D435Bolt",
                                     "D435Pivot", "D435Screw"))]),
]

# A part added without a row here would vanish from the table while still
# counting in the total, so fail loudly rather than quietly under-report.
# A body with no mass never enters `masses` and so is not listed: that is how
# Ref_CGBall, Ref_CGPlane and Driver_Terminals stay out. They are geometry -
# a reference, or a clearance reservation - not part of the robot's mass.
_listed = [n for _, rows in GROUPS for _, names in rows for n in names]
assert sorted(_listed) == sorted(masses), \
    "mass table is out of date: %s" % sorted(set(masses) ^ set(_listed))

# The forward rigid-wall stop: the brief's 0.8 m/s stopped evenly in
# params.WALL_STOP_MM, an ASSUMED length nothing drawn gives yet, and the
# commanded cruise cap the same way. params.py holds the arithmetic and
# caster-stability.py audits it.
STOP_MM = P.WALL_STOP_MM
COLLISION_A = P.wall_stop_accel(P.TARGET_MS)                # m/s2
CAP_A = P.wall_stop_accel(D.CRUISE_CAP_MS)                  # m/s2
# deg, ADR-0003's comparison target, which ADR-0030 keeps for the backward
# tip over the drive axle; the side tip is held to it too
TIP_ANG_MIN = 27.0

# The support is the convex hull of the floor contacts: the drive tyres on
# the axle line, and each caster's wheel CASTER_TRAIL from its pivot,
# opposite the way it last rolled. Each caster swivels on its own, so the
# edge the robot tips over along an outward normal is the worst any heading
# gives: the tyres' reach along it, or a caster's less its whole trail. The
# side edge slants from a tyre in to a front caster, so the CG stands well
# inside the half-track. Fore and aft the trail works against the robot:
# driving forward, the front casters' wheels trail back, so a forward
# collision stands it on params.FRONT_SUPPORT_X, and it tips back over the
# drive axle, params.REAR_SUPPORT_X.
TIP_STEPS = 3600


def _support_reach(theta):
    """How far the support reaches from the origin along the outward normal
    at theta, whichever way each caster last rolled."""
    nx, ny = math.cos(theta), math.sin(theta)
    return max(max(x * nx + y * ny for x, y in P.DRIVE_CONTACTS),
               max(x * nx + y * ny for x, y in P.CASTERS) - P.CASTER_TRAIL)


def _least(fn, lo, hi):
    """fn's least value between lo and hi, which holds one, by golden
    section: (value, where)."""
    k = (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(80):
        a, b = hi - k * (hi - lo), lo + k * (hi - lo)
        if fn(a) < fn(b):
            hi = b
        else:
            lo = a
    x = (lo + hi) / 2.0
    return fn(x), x


def tip_margins(cg_x):
    """The CG's margin inside the support in plan, each way the robot can
    tip, as {way: (mm, the outward normal in radians)}: forward, rearward
    and sideways, each a least distance from the CG to the support's edge
    over every heading of the casters, named by its normal. The support is
    mirrored, so one side stands for both."""
    def margin(theta):
        return _support_reach(theta) - cg_x * math.cos(theta)
    step = 2 * math.pi / TIP_STEPS
    values = [margin(i * step) for i in range(TIP_STEPS)]
    out = {}
    for i, v in enumerate(values):
        if v > values[i - 1] or v > values[(i + 1) % TIP_STEPS]:
            continue
        m, theta = _least(margin, (i - 1) * step, (i + 1) * step)
        deg = math.degrees(theta) % 360.0
        way = ("forward" if min(deg, 360.0 - deg) < 1.0
               else "rearward" if abs(deg - 180.0) < 1.0 else "sideways")
        if way not in out or m < out[way][0]:
            out[way] = (m, theta)
    return out


def stability(head_z):
    """Mass, CG height and the tip numbers, for one head height. The head
    rides up and the column GROWS to reach it, so its mass grows too - a
    taller head is not just the same robot with the head moved."""
    dz = head_z - P.HEAD_Z
    m = mom = mom_x = 0.0
    for name, kg in masses.items():
        m += kg
        mom += kg * (COM[name] + (dz if name in MOVES_WITH_HEAD else 0.0))
        mom_x += kg * COMX[name]
    # The column grows to reach a taller head: the extra tube stands on the
    # model's own, at the section's mass per metre, on the mast's axis.
    grow = dz / 1000.0 * mast.COL_KG_PER_M
    m += grow
    mom += grow * (COL_Z1 + dz / 2.0)
    cg, cg_x = mom / m, mom_x / m
    # The levers run from the CG, not the axle: a CG ahead of it has more
    # support behind and less in front.
    tips = tip_margins(cg_x)
    front, rear = tips["forward"][0], tips["rearward"][0]
    side = tips["sideways"][0]
    assert math.isclose(front, P.FRONT_SUPPORT_X - cg_x, abs_tol=1e-6)
    assert math.isclose(rear, cg_x - P.REAR_SUPPORT_X, abs_tol=1e-6)
    return dict(mass=m, cg=cg, cg_x=cg_x, tips=tips, has_front=front,
                has_side=side, has_rear=rear,
                side=math.degrees(math.atan(side / cg)),
                front=math.degrees(math.atan(front / cg)),
                rear=math.degrees(math.atan(rear / cg)),
                # the geometry this CG demands, to compare against what we have
                need_tip=cg * math.tan(math.radians(TIP_ANG_MIN)),
                need_front=P.wall_stop_need(cg, COLLISION_A),
                need_front_cap=P.wall_stop_need(cg, CAP_A))


st = stability(P.HEAD_Z)
m_tot, cg_z = st["mass"], st["cg"]
side_ang, front_ang, rear_ang = st["side"], st["front"], st["rear"]
# The least of them is realized by every caster trailing along its normal,
# and no heading the casters share does worse: params.support's polygon.
_way = min(st["tips"], key=lambda w: st["tips"][w][0])
_least_m, _least_at = st["tips"][_way]
_cg_plan = (st["cg_x"], 0.0)
assert math.isclose(P.support_margin(P.support(_least_at), _cg_plan),
                    _least_m, abs_tol=1e-6)
assert min(P.support_margin(P.support(2 * math.pi * i / TIP_STEPS), _cg_plan)
           for i in range(TIP_STEPS)) >= _least_m - 1e-6


# Swept radius is the farthest point of the ROBOT from the pivot, which is
# the middle of the drive axle, (AXLE_X, 0) - not the farthest caster.
def radius_of(obj):
    # Tessellate rather than read the bounding box. A rounded corner does not
    # change a bounding box at all, so a bbox reading would report the square
    # figure and silently hide everything the fillet just bought.
    verts, _ = obj.Shape.tessellate(1.0)
    return max(math.hypot(v.x - P.AXLE_X, v.y) for v in verts)


# Ref_ objects are drawn annotations, not parts of the robot - the CG marker
# at the bottom of this script is one - and Res_ objects are reserved room.
# Each check skips both, so that neither can quietly put a swept radius, a
# clash or a blocked LiDAR degree into the report.
def is_part(obj):
    return not obj.Name.startswith(("Ref_", "Res_"))


parts = [o for o in doc.Objects if is_part(o)]

swept = max(radius_of(o) for o in parts)
swept_obj = max(parts, key=radius_of).Name
# And a swivel caster reaches further still while it is turning to follow.
swept_cast = max(math.hypot(x - P.AXLE_X, y)
                 for x, y in P.CASTERS) + P.CASTER_SWING

# The drive wheels at every slot setting (params.SLOT_SETTINGS): what turns
# - each tyre and its motor's inboard end and outboard end cover - as the
# solids they are, moved with the axle. The least true gap from each to every fixed
# part, deck 1 and the skirt's foot flange among them, is held to ADR-0031's
# gap and not to the WELL_GAP the wells are sized by, which would pass
# whatever it was set to. The axle's own parts, the motor's fixed half, move
# with it, the shaft in the slot, and moved, no part of a wheel meets
# anything.
TURNS = ("Tyre_", "MotorCan_", "MotorCap_")
WHEEL = TURNS + ("Axle_", "AxleSpacer_", "AxleNut_")
SLOT_ENDS = tuple(_s for _s in P.SLOT_SETTINGS if _s[1])
NEAR = 2 * D.WHEEL_GAP_MIN      # the fixed parts the report names
_fixed = [o for o in parts if not o.Name.startswith(WHEEL)]
moved = {}              # (part, setting) -> its solid with the axle there
for _set, _dz in P.SLOT_SETTINGS:
    for _side in ("L", "R"):
        for _part in WHEEL:
            _moved = doc.getObject(_part + _side).Shape.copy()
            _moved.translate(Vector(0, 0, _dz))
            moved[(_part + _side, _set)] = _moved
wheel_gaps = {}         # (part, setting, what it clears) -> mm
turn_gap = {}           # (what turns, its side, fixed part, setting) -> mm
clash = set()
for (_n, _set), _moved in moved.items():
    _part = _n[:-1]
    if _part in TURNS:
        for _what, _shape in (("deck 1", deck),
                              ("the foot flange", skirt_flange)):
            _key = (_part, _set, _what)
            wheel_gaps[_key] = min(wheel_gaps.get(_key, 1e9),
                                   _moved.distToShape(_shape)[0])
        _reach = _moved.BoundBox
        _reach.enlarge(NEAR)
        for _o in _fixed:
            if _reach.intersect(_o.Shape.BoundBox):
                _d = _moved.distToShape(_o.Shape)[0]
                if _d < NEAR:
                    turn_gap[(_part, _n[-1], _o.Name, _set)] = _d
    if _set != "middle":
        clash |= set(o.Name for o in _fixed
                     if _moved.BoundBox.intersect(o.Shape.BoundBox)
                     and _moved.common(o.Shape).Volume > 0.01)
assert min(wheel_gaps.values()) >= D.WHEEL_GAP_MIN - 1e-6, \
    "a drive wheel comes within ADR-0031's gap of deck 1 or the foot flange"
_too_near = sorted(set(k[2] for k, d in turn_gap.items()
                       if d < D.WHEEL_GAP_MIN - 1e-6))
assert not _too_near, "a fixed part stands within ADR-0031's gap of what " \
    "turns: " + ", ".join(_too_near)
assert not clash, "a drive wheel moved in its slot meets " + ", ".join(
    sorted(clash))


def nearest(what, prefix):
    """The least gap from what turns to the fixed parts named `prefix`, at
    each setting, as {setting: mm}."""
    out = {}
    for (_w, _side, _o, _set), _d in turn_gap.items():
        if _w == what and _o.startswith(prefix):
            out[_set] = min(out.get(_set, 1e9), _d)
    return out


# Every tyre inside the outline in plan, by ADR-0030's margin: the tyre's
# plan is its tight box, and the margin is its least distance to the
# outline's edge.
TYRE_INSIDE = 10.0      # mm, ADR-0030
_outline = shapes.outline(0.0, 0.0, 1.0)
_outline_edge = [f for f in _outline.Faces
                 if f.normalAt(0, 0).z < -0.5][0].OuterWire
tyre_inside = {}
for _side in ("L", "R"):
    _b = _tight(doc.getObject("Tyre_" + _side).Shape)
    _plan = Part.Face(Part.makePolygon(
        [Vector(x, y, 0) for x, y in ((_b.XMin, _b.YMin), (_b.XMax, _b.YMin),
                                      (_b.XMax, _b.YMax), (_b.XMin, _b.YMax),
                                      (_b.XMin, _b.YMin))]))
    assert _outline.isInside(Vector(_b.Center.x, _b.Center.y, 0.5), 1e-6,
                             True)
    tyre_inside[_side] = _plan.distToShape(_outline_edge)[0]
assert min(tyre_inside.values()) >= TYRE_INSIDE, \
    "a tyre stands less than ADR-0030's margin inside the outline"

# The foot flange takes SKIRT_FLANGE off deck 1's usable floor all the way
# round, so measure what it fouls rather than trusting the packing studies.
# And the flange has to LAND on deck 1 to be screwed to it. Deck 1 is cut back
# at the wheel wells, so the ring it stands on is not closed - measure how much
# of each panel's foot has deck under it rather than assuming.
# Against the deck's outline: the skirt's own tapped holes are under its
# bolts, not gaps in its footing, and nor are the rear guards' holes, whose
# screws' heads fill them flush.
_deck_up = decks.deck1(tapped=False, guards=False)
_deck_up.translate(Vector(0, 0, P.DECK_T))    # into the flange's own Z band
footing = [(t, 100.0 * skirt_feet[t].common(_deck_up).Volume
            / skirt_feet[t].Volume) for t in P.SKIRT_PANELS]
# Into the data file, so shell-splitting.py reports it without rebuilding.
for _t, _pc in footing:
    geom["BaseSkirt_%s" % _t]["foot_on_deck"] = round(_pc, 1)


def deck_round(px, py, r, hole):
    """The share of the disc of radius r round (px, py) that has deck 1
    under it, its own hole of diameter `hole` left out: a bolt fills it."""
    disc = Part.makeCylinder(r, P.DECK_T, Vector(px, py, P.DECK_Z)).cut(
        Part.makeCylinder(hole / 2, P.DECK_T + 2, Vector(px, py, P.DECK_Z - 1)))
    return disc.common(deck).Volume / disc.Volume


# The casters' own footing, measured on the solids rather than argued from the
# outline: whether each stem's boss, grown by CASTER_MOUNT_MIN, has deck 1
# above it all round.
def caster_footing(px, py):
    share = deck_round(px, py, P.CASTER_BOSS_R + P.CASTER_MOUNT_MIN,
                       P.ISO_METRIC[P.CASTER_BOLT_M]["clear"])
    return 100.0 * share, share >= 0.999


caster_feet = [(n,) + caster_footing(x, y) for n, x, y in casters.STATIONS]
assert all(ok for _n, _pc, ok in caster_feet), \
    "a caster's boss does not stand whole on deck 1"

# Every skirt foot bolt lands on deck 1, with the sheet whole round it out to
# its washer.
foot_bolt_count = {}
for _t, _x, _y in base_shell.foot_bolts():
    assert deck_round(_x, _y, P.SKIRT_WASHER_OD / 2,
                      P.ISO_METRIC[P.SKIRT_BOLT_M]["tap"]) >= 0.999, \
        "a skirt foot bolt misses deck 1"
    foot_bolt_count[_t] = foot_bolt_count.get(_t, 0) + 1
# And at least two to a panel: a panel on one bolt pivots about it.
FOOT_BOLTS_MIN = 2
assert min(foot_bolt_count.get(_t, 0) for _t in P.SKIRT_PANELS) \
    >= FOOT_BOLTS_MIN, "a skirt panel stands on fewer than two foot bolts"

foot = []
for o in parts:
    # its own bolts and sleeves stand in it; their joint record holds them
    if o.Name.startswith(("BaseSkirt_", "SkirtBolt_", "SkirtSleeves")):
        continue
    bb = o.Shape.BoundBox
    if bb.ZMin > P.SKIRT_Z0 + P.SKIRT_FLANGE_T or bb.ZMax < P.SKIRT_Z0:
        continue
    c = o.Shape.common(skirt_flange)
    if c.Volume > 1.0:
        foot.append((o.Name, round(c.Volume / 1000.0, 1)))

# The seat's own version of both questions. It takes SKIRT_SEAT off the top of
# the compartment all the way round, in a band the packing studies measured to
# SKIRT_Z1 without knowing anything was in it.
# the lid's bolts and sleeves stand in the seat; their joint record holds them
LID_OWN = ("BaseSkirt_", "BaseLid_", "LidBolt_", "LidSleeves")
seat_fouls = []
for o in parts:
    if o.Name.startswith(LID_OWN):
        continue
    bb = o.Shape.BoundBox
    if bb.ZMin > P.SKIRT_Z1 or bb.ZMax < P.SKIRT_Z1 - P.SKIRT_SEAT_T:
        continue
    c = o.Shape.common(skirt_seat)
    if c.Volume > 1.0:
        seat_fouls.append((o.Name, round(c.Volume / 1000.0, 1)))


# And what the lid actually LANDS on, measured rather than added up: the lid's
# own volume standing over the wall top and over the seat, divided by its
# thickness. A seat with no lid above it would carry nothing.
def _land_on(ring_off, ring_w):
    probe = base_shell.ring(ring_off, ring_w, P.LID_Z0, P.LID_Z1)
    return lid_union.common(probe).Volume / P.LID_T / 100.0   # cm2


land_wall = _land_on(0.0, P.SKIRT_T)
land_seat = _land_on(P.SKIRT_T, P.SKIRT_SEAT)

# Every printed part on the owner's P2S (ADR-0028): each of its pieces stands
# square on the bed one way or another. The base shell is cut for it, so its
# panels' and plates' printed sizes are shown.
printed = sorted(n for n in geom
                 if n in part_mass.SHELL or n in part_mass.SOLID)
off_bed = sorted(set(n for n in printed
                     for b in (geom[n].get("pieces") or [geom[n]["bbox"]])
                     if any(d > bed for d, bed
                            in zip(sorted(b), sorted(part_mass.BED)))))

# How far the seat COULD reach before it hit something: the distance from the
# wall's own inner face to the nearest part in the band.
_inner = base_shell.ring(P.SKIRT_T, 0.02, P.SKIRT_Z1 - P.SKIRT_SEAT_T,
                         P.SKIRT_Z1)
seat_room = None
for o in parts:
    if o.Name.startswith(LID_OWN):
        continue
    bb = o.Shape.BoundBox
    if bb.ZMin > P.SKIRT_Z1 or bb.ZMax < P.SKIRT_Z1 - P.SKIRT_SEAT_T:
        continue
    d = o.Shape.distToShape(_inner)[0]
    if seat_room is None or d < seat_room[1]:
        seat_room = (o.Name, d)

print("")
print("=" * 62)
print("  " + NAME)
print("=" * 62)
print("  objects            %d parts, %d reserved volumes"
      % (len(parts), len([o for o in doc.Objects
                          if o.Name.startswith("Res_")])))
print("  column             fixed %.0f mm, head tilts %+.0f/%+.0f deg"
      % (COL_Z1 - P.COL_Z0, HEAD_TILT[0], HEAD_TILT[1]))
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
print("  A part above Z %.0f lowers the CG when lightened; below, it "
      "raises it."
      % cg_z)
print("")

# The fore/aft support figures below are measured from the CG, not from the
# origin: the CG sits ahead of the drive axle.
cg_x = sum(masses[n] * COMX[n] for n in masses) / sum(masses.values())
print("  CG fore/aft        X %+.1f mm from the drive axle  -  the support"
      " below is measured from it" % (cg_x - P.AXLE_X))

# params.py carries all three of these so drive-check.py and every study can
# run without FreeCAD. They are outputs of THIS script, so compare them here.
for _line in P.stale(("ROBOT_KG", m_tot, 0.005), ("CG_MM", cg_z, 0.005),
                     ("CG_X_MM", cg_x, 0.005)):
    print(_line)
print("")
# The band buys margin by lengthening the stop, if its travel brakes the
# robot evenly too, not by moving the casters further out.
soft_a = P.wall_stop_accel(P.TARGET_MS, STOP_MM + P.BUMP_TRAVEL)
soft_need = P.wall_stop_need(cg_z, soft_a)
if st["has_front"] >= st["need_front"]:
    front_verdict = "OK"
elif st["has_front"] >= soft_need:
    front_verdict = "ONLY WITH THE BUMPER"
else:
    front_verdict = "FAIL"
print("  support            over every caster heading, the CG stands %.1f mm"
      " inside its side" % st["has_side"])
print("                     edge, %.1f inside its front and %.1f inside its"
      " rear, the drive axle" % (st["has_front"], st["has_rear"]))
print("  tip sideways       %.1f deg   (tips at %.2f m/s2), over the slanting"
      " side edge" % (side_ang, 9.81 * math.tan(math.radians(side_ang))))
print("  collision          %.1f m/s stopped dead in %.0f mm (ASSUMED): "
      "%.1f m/s2" % (P.TARGET_MS, STOP_MM, COLLISION_A))
print("  tip forward        %.1f deg   (needs %.0fmm at %.1f m/s2, "
      "has %.0f) %s"
      % (front_ang, st["need_front"], COLLISION_A, st["has_front"],
         front_verdict))
# Printed, not left as a subtraction of two figures rounded to the millimetre.
print("                     against the rigid wall, %.1f mm of front support"
      " to spare" % (st["has_front"] - st["need_front"]))
print("                     at the %.2f m/s cruise cap, %.1f m/s2: needs %.0fmm,"
      " %.1f mm to spare"
      % (D.CRUISE_CAP_MS, CAP_A, st["need_front_cap"],
         st["has_front"] - st["need_front_cap"]))
print("                     front caster is at %.0f, but it TRAILS %.0f"
      % (P.CASTER_F, P.CASTER_TRAIL))
print("  tip rearward       %.1f deg over the drive axle, against the %.0f"
      " ADR-0030 keeps" % (rear_ang, TIP_ANG_MIN))
assert rear_ang >= TIP_ANG_MIN and side_ang >= TIP_ANG_MIN, \
    "the robot tips under the comparison target"
print("  swept radius       %.0f mm  (%.0f dia)  set by %s"
      % (swept, 2 * swept, swept_obj))
print("  caster reach       %.0f mm while it swivels to follow  (%.0f dia)"
      % (swept_cast, 2 * swept_cast))
print("  turning circle     %.0f mm about the drive axle's middle, set by %s;"
      " with" % (2 * max(swept, swept_cast),
                 "the casters' swing" if swept_cast > swept else swept_obj))
print("                     the bumper band's reserved room, more: its section"
      " below")
# the corners at the end farther from the axle are the ones that reach out
_front = P.BASE_XF - P.AXLE_X >= P.AXLE_X - P.BASE_XR
square = math.hypot(max(P.BASE_XF - P.AXLE_X, P.AXLE_X - P.BASE_XR), P.BASE_Y)
print("  corner radius      %.0f mm  -  square corners would be %.0f "
      "(%.0f dia)"
      % (P.CORNER_RF if _front else P.CORNER_RR, square, 2 * square))
print("  bumper             %.0f mm travel  ->  %.1f m/s2 not %.1f, "
      "so it needs %.0fmm not %.0f"
      % (P.BUMP_TRAVEL, soft_a, COLLISION_A, soft_need, st["need_front"]))
print("")
print("  axle Z             %.1f     wheel top Z %.1f"
      % (P.AXLE_Z, P.AXLE_Z + P.TYRE_D / 2))
print("  deck top Z         %.1f     arch height %.1f"
      % (P.DECK_Z + P.DECK_T, P.AXLE_Z + P.TYRE_D / 2 - P.DECK_Z))
# The belly: under deck 1, inboard of the dropouts, from the cross-bar's
# front edge to where the casters' sweep starts. Its lowest part, or the
# lowest of the cables' reserved rooms, which hang there too.
_belly = Part.makeBox(
    P.CASTER_F - P.CASTER_SWING - (P.AXLE_X + P.SPINE_W / 2),
    2 * (P.TRACK / 2 - P.BRK_OFF - P.BRK_T), P.DECK_Z,
    Vector(P.AXLE_X + P.SPINE_W / 2, -(P.TRACK / 2 - P.BRK_OFF - P.BRK_T), 0))
_low = min((_tight(_c).ZMin, _o.Name) for _o in doc.Objects
           if not _o.Name.startswith(("Ref_", "Res_Socket_"))
           and _o.Shape.BoundBox.intersect(_belly.BoundBox)
           for _c in [_o.Shape.common(_belly)] if _c.Volume > 1.0)
print("  ground clearance   %.1f mm under deck 1; in the belly, X %.0f..%.0f"
      " inboard of the" % (P.DECK_Z, _belly.BoundBox.XMin,
                           _belly.BoundBox.XMax))
print("                     dropouts, the lowest is %s at Z %.1f" % (
    _low[1], _low[0]))
print("  width over tyres   %.0f mm   base %.0f x %.0f"
      % (P.TRACK + P.TYRE_W, P.BASE_XF - P.BASE_XR, 2 * P.BASE_Y))
print("")
print("  drive wheels       moved to the top, middle and bottom of the +-%.0f mm"
      " slot, the least" % (P.SLOT_ADJUST / 2))
print("                     true gap from what turns, top / middle / bottom:")
TURN_LABEL = {"Tyre_": "tyre", "MotorCan_": "inboard end",
              "MotorCap_": "cover"}
for _part in TURNS:
    print("    %-16s to deck 1 %s; to the foot flange %s"
          % (TURN_LABEL[_part],
             " / ".join("%.2f" % wheel_gaps[(_part, _set, "deck 1")]
                        for _set, _dz in P.SLOT_SETTINGS),
             " / ".join("%.2f" % wheel_gaps[(_part, _set, "the foot flange")]
                        for _set, _dz in P.SLOT_SETTINGS)))
print("                     against %.0f; moved, the wheels meet %s"
      % (D.WHEEL_GAP_MIN, ", ".join(sorted(clash)) or "nothing"))
print("    the cover        %.1f past the tyre's face: a %.1f radius flange for"
      " %.1f, then a" % (P.MOTOR_CAP_L, P.MOTOR_CAP_FLANGE_R,
                         P.MOTOR_CAP_FLANGE_L))
print("                     cone from %.1f to %.1f; the vendor's drawing and STEP"
      % P.MOTOR_CAP_CONE_R)
print("    the inboard end  %.1f past the tyre's inboard face: a %.1f radius"
      " flange for %.1f," % (P.CAN_POKE, P.MOTOR_IN_FLANGE_R,
                             P.MOTOR_IN_FLANGE_L))
print("                     a cone from %.1f to %.1f out to %.1f, then the"
      " bearing boss"
      % (P.MOTOR_IN_CONE_R + (P.MOTOR_IN_CONE_L,)))
print("                     from %.1f to %.1f; the vendor's STEP"
      % P.MOTOR_IN_BOSS_R)
# every fixed part within NEAR of the left wheel, by its least gap at any
# setting; the right wheel's are its mirror
_by_part = {}
for (_w, _side, _o, _set), _d in turn_gap.items():
    if _side == "L" and _d < _by_part.get(_o, (1e9,))[0]:
        _by_part[_o] = (_d, _w)
_rows = ["%s %.2f off the %s" % (_o, _d, TURN_LABEL[_w])
         for _o, (_d, _w) in sorted(_by_part.items(), key=lambda kv: kv[1])]
print("    near the wheels  every fixed part within twice that gap of the left"
      " one, at any setting:")
for _line in textwrap.wrap("; ".join(_rows), 66):
    print("                     " + _line)
# Each tie bolt is cut so that its tip keeps WHEEL_GAP_MIN off the plane of
# the motor's inboard end's face, CAN_POKE past the tyre (fixings.TIE_ROOM),
# which bounds the whole end. On the solids, at every slot setting, each tip
# stands farther off the end itself.
tie_gap = min(doc.getObject(_n).Shape.distToShape(
    moved[("MotorCan_" + ("L" if _y > 0 else "R"), _set)])[0]
    for _n, _x, _y, _z, _axis in fixings.tie_bolts()
    for _set, _dz in P.SLOT_SETTINGS)
# The usual length, two threads past the nut (fixings.length_for()), placed
# where the tie bolts stand: not drawn, so not held, but its tip's gap to
# that plane and, on the solids, to the end itself are printed.
TIE_USUAL = fixings.length_for(fixings.TIE_GRIP, P.TIE_BOLT_M)


def _tie_at(length, x, y, z, axis):
    out = fixings.nut_stack(P.TIE_BOLT_M, fixings.TIE_GRIP, length)
    out.transformShape(App.Placement(
        Vector(x, y, z), App.Rotation(Vector(0, 0, 1), -axis)).toMatrix())
    return out


def _corners(box):
    return (box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax)


tie_usual_gap = 1e9
for _n, _x, _y, _z, _axis in fixings.tie_bolts():
    # placed as the drawn one is, which it matches at the drawn length
    assert max(abs(_a - _b) for _a, _b in zip(
        _corners(doc.getObject(_n).Shape.BoundBox),
        _corners(_tie_at(fixings.TIE_LENGTH, _x, _y, _z,
                         _axis).BoundBox))) < 0.01, \
        "the usual tie bolt is not placed where %s is" % _n
    _usual = _tie_at(TIE_USUAL, _x, _y, _z, _axis)
    for _set, _dz in P.SLOT_SETTINGS:
        tie_usual_gap = min(tie_usual_gap, _usual.distToShape(
            moved[("MotorCan_" + ("L" if _y > 0 else "R"), _set)])[0])
_nut_past = fixings.TIE_M["washer_t"] + fixings.TIE_M["nut_m"]
print("    tie bolts        %d x %s x %d, each tip %.2f past its nut and %.2f"
      " short of"
      % (len(fixings.tie_bolts()), P.TIE_BOLT_M, fixings.TIE_LENGTH,
         fixings.TIE_TIP[fixings.TIE_LENGTH] - _nut_past,
         fixings.TIE_ROOM - fixings.TIE_TIP[fixings.TIE_LENGTH]))
print("                     the plane of the inboard end's face, %.2f off the"
      " end itself" % tie_gap)
print("                     the usual %s x %d, two threads past the nut, not"
      " drawn: its tip" % (P.TIE_BOLT_M, TIE_USUAL))
print("                     %.2f past it, %.2f short of that plane and %.2f off"
      " the end itself"
      % (fixings.TIE_TIP[TIE_USUAL] - _nut_past,
         fixings.TIE_ROOM - fixings.TIE_TIP[TIE_USUAL], tie_usual_gap))
print("  tyres in plan      %s inside the outline, against %.0f"
      % ("  ".join("%s %.1f mm" % kv for kv in sorted(tyre_inside.items())),
         TYRE_INSIDE))
print("  skirt foot flange  %.0f mm inboard, Z %.0f..%.0f - fouls %s"
      % (P.SKIRT_FLANGE, P.SKIRT_Z0, P.SKIRT_Z0 + P.SKIRT_FLANGE_T,
         foot if foot else "nothing on deck 1"))
print("  flange ON deck 1   %s"
      % "  ".join("%s %.0f%%" % (t, pc) for t, pc in footing))
print("  skirt foot bolts   %d, each on deck 1 out to its washer, at least %d"
      " a panel:" % (sum(foot_bolt_count.values()), FOOT_BOLTS_MIN))
print("                     " + " ".join(
    "%s %d" % (t, foot_bolt_count.get(t, 0)) for t in P.SKIRT_PANELS))
print("  casters            %.0f mm tall on a %.0f mm shim, wheel %.0f x %.0f"
      " trailing %.0f" % (P.CASTER_H, P.CASTER_SHIM, P.CASTER_D, P.CASTER_W,
                          P.CASTER_TRAIL))
print("  caster stems       boss + %.0f mm under deck 1  %s  %s"
      % (P.CASTER_MOUNT_MIN,
         "  ".join("%s %.0f%%" % (n, pc) for n, pc, _ in caster_feet),
         "OK" if all(ok for _, _, ok in caster_feet) else "DOES NOT MOUNT"))
print("  skirt lid seat     %.0f mm inboard, Z %.0f..%.0f - fouls %s"
      % (P.SKIRT_SEAT, P.SKIRT_Z1 - P.SKIRT_SEAT_T, P.SKIRT_Z1,
         seat_fouls if seat_fouls else "nothing under the lid"))
print("  the lid lands on   %.0f cm2 - %.0f on the wall top, %.0f on the seat"
      % (land_wall + land_seat, land_wall, land_seat))
if seat_room:
    print("  nearest to the seat %s at %.1f mm off the inner face,"
          " so %.1f mm clear of a %.0f mm seat"
          % (seat_room[0], seat_room[1], seat_room[1] - P.SKIRT_SEAT,
             P.SKIRT_SEAT))
print("  printed parts      %d, each square on the %.0f mm bed%s"
      % (len(printed), part_mass.BED[0],
         "" if not off_bed else "; NOT: " + ", ".join(off_bed)))
print("  base shell         printed X x Y x Z, mm, each panel and plate:")
for _t in P.SKIRT_PANELS:
    print("    %-3s panel %s    plate %s"
          % (_t, " x ".join("%5.1f" % d for d in geom["BaseSkirt_" + _t]["bbox"]),
             " x ".join("%5.1f" % d for d in geom["BaseLid_" + _t]["bbox"])))
assert not off_bed, "a printed part does not fit the bed"
print("")

# ---------------------------------------------- does anything interpenetrate
# Check every pair, not one favoured pair: the column once ended 50mm INSIDE
# the head and nothing complained, because the head was a lumped box.
# Concentric parts of one wheel assembly are meant to overlap. A drawn
# fastener's thread stands in its tap drill, so a fastener and a part are
# left to the drawn-fastener check below, which holds each fastener to the
# parts its joint names; two fasteners are still a pair here. Anything else
# that meets by more than a touch is a clash, but for the overlaps in KNOWN.
CONCENTRIC = ("Tyre_", "MotorCan_", "MotorCap_", "Axle_")
TOUCH = 0.01            # mm3, faces in contact rather than a clash
# Each known overlap is (why, the volume it overlaps by, mm3, and how far off
# that it may be, as a fraction of it), so one that grows or shrinks fails
# like a clash. An insert is drawn melted into its part as it is set, so it
# overlaps the part by its melt ring and by nothing else: one that breaks out
# of its boss, or one whose pocket is not cut, is the wrong volume and fails.
MELT_TOL = 0.01         # of the rings' volume, fixings.selftest()'s
# The head's placeholders stand in its shell's inner rounds. No formula gives
# that volume, a box or a cylinder in a fillet with the camera's eye cut
# through it, and the head is not designed, its fixing being Phase 4's, so
# each is held to the volume the build's recording gives it: a placeholder or
# a round that moves changes it.
HEAD_TOL = 0.01         # of that volume, wider than its printed rounding


def _rings(n, size):
    return ("%d inserts' melt rings" % n, n * fixings.melt_ring(size),
            MELT_TOL)


def _placeholder(mm3):
    return ("placeholder, in the shell's round", mm3, HEAD_TOL)


KNOWN = {
    ("MastShroud", "ShroudInserts"):
        _rings(len(fixings.deck2_screws()), P.DECK2_SCREW_M),
    ("RearGuard_L", "RearGuardInserts"):
        _rings(sum(_s == "L" for _s, _x, _y in rear_guard.screws()),
               P.REAR_GUARD_SCREW_M),
    ("RearGuard_R", "RearGuardInserts"):
        _rings(sum(_s == "R" for _s, _x, _y in rear_guard.screws()),
               P.REAR_GUARD_SCREW_M),
    ("HeadShell", "HeadSpeaker"): _placeholder(83.61),
    ("HeadShell", "HeadCamera"): _placeholder(82.49),
}
_checked = set(j.name for j in joint_recs if j.drawn and j.kind != "axle")
_fastener = set(n for n in families["fixings"]
                if n.split("_")[0] in _checked)
pairs, known = [], []
objs = list(parts)
for i, a_obj in enumerate(objs):
    for b_obj in objs[i + 1:]:
        if (a_obj.Name.startswith(CONCENTRIC)
                and b_obj.Name.startswith(CONCENTRIC)
                and a_obj.Name[-1] == b_obj.Name[-1]):
            continue
        if (a_obj.Name in _fastener) != (b_obj.Name in _fastener):
            continue
        if not a_obj.Shape.BoundBox.intersect(b_obj.Shape.BoundBox):
            continue
        v = a_obj.Shape.common(b_obj.Shape).Volume
        if v > TOUCH:
            pair = (a_obj.Name, b_obj.Name)
            pair = pair if pair in KNOWN else pair[::-1]
            (known if pair in KNOWN else pairs).append(pair + (v,))
pairs.sort(key=lambda t: -t[2])
print("  interference       %s by more than %.2f mm3%s"
      % ("no two parts meet" if not pairs
         else "%d pairs of parts MEET" % len(pairs), TOUCH,
         ", but %d known:" % len(known) if known else ""))
for n1, n2, v in pairs:
    print("      %-16s %-16s %8.2f mm3" % (n1, n2, v))
if pairs and known:
    print("                     and %d known:" % len(known))
_off_volume = []
for n1, n2, v in known:
    _why, _want, _tol = KNOWN[(n1, n2)]
    if abs(v - _want) > _tol * _want:
        _off_volume.append("%s and %s, %.2f mm3 against %.2f"
                           % (n1, n2, v, _want))
    print("      %-16s %-16s %8.2f mm3, %s" % (n1, n2, v, _why))
print("                     a fastener and a part: the drawn fasteners' check")
print("")
assert not pairs, "parts interpenetrate: " + ", ".join(
    "%s and %s" % (n1, n2) for n1, n2, _v in pairs)
assert len(known) == len(KNOWN), "a known overlap is gone: take it off KNOWN"
assert not _off_volume, "a known overlap is not the volume it is held " \
    "to: " + "; ".join(_off_volume)

# --------------------------------------- the bumper band's reserved room
# ADR-0034: one band round the front and each front corner to the side, on
# slides along X, each end running on along the side as a tail in a guide on
# the side panel. Its room is its wall and tails swept back through its
# stroke, each front cliff sensor's view cut from it; its slides stand inside
# the skirt at the front corners, its springs and switches under deck 1
# between the cliff pair, and each guide on its side panel. Nothing may stand
# in any of these rooms, and each has to clear the casters' swivel sweep -
# each pivot's full swing circle up to the caster's mounting face - the front
# cliff bodies at every aim from straight down to CLIFF_AIM's steeper end,
# their view, and the ToF and side windows.
sweeps = [Part.makeCylinder(P.CASTER_SWING, P.CASTER_H, Vector(x, y, 0))
          for _n, x, y in casters.STATIONS]
# the aim from straight down to the steeper end, in twenty steps
_aims = [P.CLIFF_AIM[1] * k / 20.0 for k in range(21)]
cliff_poses = dict(((_tag, _a), sensors.front_cliff(_sy, _a))
                   for _tag, _sy in SIDES for _a in _aims)
# each sensor's view from anywhere on its face, at the aims the rooms are
# cut clear of it at
cliff_views = dict((_tag, sensors.cliff_views(_sy)) for _tag, _sy in SIDES)
_all_views = [_v for _vs in cliff_views.values() for _v in _vs]
_side_windows = [sensors.side_window(_sy, wall=True) for _t, _sy in SIDES]


def _box_gap(a, b):
    """How far apart two bounding boxes stand, a lower bound on their
    shapes' gap."""
    d = [max(b.XMin - a.XMax, a.XMin - b.XMax, 0.0),
         max(b.YMin - a.YMax, a.YMin - b.YMax, 0.0),
         max(b.ZMin - a.ZMax, a.ZMin - b.ZMax, 0.0)]
    return math.sqrt(sum(v * v for v in d))


def _least_gap(shape, others):
    """The least gap from a shape to any of (name, shape), as (mm, name);
    one whose box alone stands farther off than the best so far is
    skipped."""
    best = (1e9, None)
    box = shape.BoundBox
    for name, other in others:
        if _box_gap(box, other.BoundBox) < best[0]:
            best = min(best, (shape.distToShape(other)[0], name))
    return best


def _meeting(shape, others, limit=TOUCH):
    """The names of (name, shape) a shape shares more than `limit` with."""
    return [name for name, other in others
            if shape.BoundBox.intersect(other.BoundBox)
            and shape.common(other).Volume > limit]


_parts = [(o.Name, o.Shape) for o in parts]
_poses = [(str(k), s) for k, s in cliff_poses.items()]
_placeholder = doc.getObject("Bumper").Shape
_rooms_band = dict(reserved)
_band = _rooms_band["Res_BandSpace"]
_bb = _tight(_band)
_tail0, _tail1 = P.band_tail_x(0.0), P.band_tail_x(P.BUMP_TRAVEL)
_y_tail = (P.BASE_Y + P.BAND_OUT - P.BAND_T, P.BASE_Y + P.BAND_OUT)
print("  bumper band        RESERVED, not designed: %.0f mm travel, a %.0f mm band,"
      % (P.BUMP_TRAVEL, P.BAND_T))
print("                     %.0f mm off the skirt at full stroke, its face %.0f mm off at"
      " rest;" % (P.BAND_TOL, P.BAND_OUT))
print("                     one piece wrapped %.0f deg round each front corner, on slides"
      % P.BAND_WRAP)
print("                     along X, each end running on along the side as a %.0f mm"
      % P.BAND_TAIL)
print("                     tail in a guide on the side panel (ADR-0034)")
print("    its room         its wall and tails at rest swept back through the stroke,"
      " exactly:")
print("                     the front from Z %.0f, the corners and tails from deck 1's"
      " top," % P.BAND_Z0)
print("                     Z %.0f, to Z %.0f; each tail at X %.0f..%.0f at rest and"
      " %.0f..%.0f" % (P.DECK_Z + P.DECK_T, P.BAND_Z1, _tail0[0], _tail0[1],
                      _tail1[0], _tail1[1]))
print("                     at full stroke, at Y +-%.0f..%.0f" % _y_tail)
print("    each room clears the casters' sweep / the cliff bodies at every aim /"
      " their")
print("                     view / the ToF windows / the side windows, mm; fouls:")
_room_fouls = []
for _name, _shape in reserved:
    _in = _meeting(_shape, [(n, s) for n, s in _parts if n != "Bumper"])
    _room_fouls += ["%s holds %s" % (_name, n) for n in _in]
    _holds = _shape.common(_placeholder).Volume > 1.0
    _view = min(_shape.distToShape(_v)[0] for _v in _all_views)
    _row = (min(_shape.distToShape(s)[0] for s in sweeps),
            _least_gap(_shape, _poses)[0], _view,
            _shape.distToShape(windows)[0],
            min(_shape.distToShape(w)[0] for w in _side_windows))
    print("      %-15s %.1f / %.1f / %.1f / %.1f / %.1f; %s%s"
          % ((_name[4:],) + _row + (", ".join(_in) or "nothing",
                                    " but the placeholder it replaces"
                                    if _holds else "")))
    if min(_row[:3]) <= 0:
        _room_fouls.append("%s meets the casters' sweep, a cliff body or "
                           "its view" % _name)
assert not _room_fouls, "; ".join(_room_fouls)
# The band's room, the springs' room and the placeholder in it are cut clear
# of each sensor's view at the aims sampled, the face grown by
# CLIFF_VIEW_MARGIN; at every aim between those, the view clears them too.
_between = P.cliff_view_aims(2 * P.CLIFF_VIEW_AIMS - 1)
_cut_clear = (("the band's room", _band),
              ("the springs' room", _rooms_band["Res_BandSlides"]),
              ("the placeholder", _placeholder))
_view_clear = dict((_n, 1e9) for _n, _s in _cut_clear)
for _tag, _sy in SIDES:
    for _a in _between:
        _v = sensors.cliff_view(_sy, _a)
        for _n, _s in _cut_clear:
            _view_clear[_n] = min(_view_clear[_n], _s.distToShape(_v)[0])
assert min(_view_clear.values()) > 0, \
    "a front cliff sensor's view, at an aim between those sampled, meets a " \
    "room cut clear of it"
print("    the view         each front cliff sensor's, from anywhere on its face,"
      " is cut")
print("                     from the band's room, the springs' room and the"
      " placeholder at")
print("                     %d aims across %.0f..%.0f deg, the face grown %.1f mm;"
      " at %d aims," % (P.CLIFF_VIEW_AIMS, P.CLIFF_AIM[0], P.CLIFF_AIM[1],
                        P.CLIFF_VIEW_MARGIN, len(_between)))
print("                     every one between included, it clears them by"
      " %s mm" % " / ".join("%.2f" % _view_clear[_n] for _n, _s in _cut_clear))
# The passage: the band, as wrapped, sets the robot's width.
passage, passage_by = P.passage_width()
band_y = max(_bb.YMax, -_bb.YMin)
assert abs(passage - 2 * band_y) < 1e-6, \
    "params.passage_width() is not the band's room's width"
assert passage <= P.PASSAGE_MAX, "the band breaks the passage target"
_cast_half = max(y for _n, _x, y in P.CASTER_PAIRS) + P.CASTER_SWING
print("    the passage      %.0f mm, set by %s: twice its room's %.1f at rest,"
      % (passage, passage_by, band_y))
print("                     against the casters' %.1f and the skirt's %.0f; the"
      " target %.0f" % (_cast_half, P.BASE_Y, P.PASSAGE_MAX))
# The turning circle: the band's room reaches farthest from the drive axle's
# middle at its front corners, at rest, on the line from the axle's middle
# through each corner's centre, which any wrap past that angle keeps.
band_r = max(math.hypot(p.x - P.AXLE_X, p.y)
             for e in _band.Edges for p in e.discretize(Distance=0.5))
_far = math.degrees(math.atan2(P.BASE_Y - P.CORNER_RF,
                               P.BASE_XF - P.CORNER_RF - P.AXLE_X))
assert P.BAND_WRAP >= _far
print("    turning circle   %.0f mm about the drive axle's middle with the band,"
      " its room" % (2 * band_r))
print("                     %.1f mm out at each front corner, at rest, %.1f deg round"
      " it: the" % (band_r, _far))
print("                     wrap past that adds nothing; the parts alone %.0f, the"
      " casters'" % (2 * swept))
print("                     swing %.0f" % (2 * swept_cast))
# The corners stand above deck 1, where no caster reaches.
_corner_part = _band.cut(Part.makeBox(
    2 * P.BAND_OUT, 2 * (P.BASE_Y - P.CORNER_RF), 2 * P.BAND_Z1,
    Vector(P.BASE_XF, -(P.BASE_Y - P.CORNER_RF), 0)))
_corner_gap = min(_corner_part.distToShape(s)[0] for s in sweeps)
print("    its corners      from Z %.0f, %.1f mm over the casters' sweep, which stops"
      " at" % (_tight(_corner_part).ZMin, _corner_gap))
print("                     their mounting face, Z %.0f" % P.CASTER_H)
# The notch in front of each front cliff sensor: on the sensor's line, at
# the band's back at full stroke, where the steeper aim's view passes under
# it highest, the room's bottom, which has to stand over params.band_notch_z();
# and at the band's bottom edge, where the room has to be cut across the
# whole of params.band_notch_span() that the front face reaches.
_x = P.BASE_XF + P.BAND_TOL + 0.01
_flat = P.BASE_Y - P.CORNER_RF
_span = P.band_notch_span()
_notch_z = max(P.band_notch_z(_a) for _a in P.cliff_view_aims())
assert abs(_notch_z - P.band_notch_z()) < 1e-9, \
    "the notch is not set by CLIFF_AIM's steeper end"
notch = {}
for _tag, _sy in SIDES:
    _line = Part.LineSegment(
        Vector(_x, _sy * P.CLIFF_Y, P.BAND_Z0 - 1.0),
        Vector(_x, _sy * P.CLIFF_Y, P.BAND_Z1 + 1.0)).toShape()
    _bottom = min(v.Point.z for v in _band.common(_line).Vertexes)
    _half = Part.makeBox(P.BAND_OUT - P.BAND_TOL, _flat, 0.5, Vector(
        P.BASE_XF + P.BAND_TOL, 0.0 if _sy > 0 else -_flat, P.BAND_Z0))
    _gone = _tight(_half.cut(_band))
    notch[_tag] = (_bottom, min(abs(_gone.YMin), abs(_gone.YMax)),
                   max(abs(_gone.YMin), abs(_gone.YMax)))
assert all(abs(a - b) < 0.05 for a, b in zip(notch["L"], notch["R"]))
_n = notch["L"]
assert _n[0] > P.band_notch_z(), \
    "the band's room stands no higher than params.band_notch_z() in front " \
    "of a cliff sensor"
assert _n[1] <= _span[0] and abs(_n[2] - _flat) < 1e-6, \
    "the band's room is not cut across the view where it crosses Z %.0f" \
    % P.BAND_Z0
print("    each notch       on each front cliff sensor's line, at the band's back at"
      " full")
print("                     stroke, X %.0f, the room's bottom stands at Z %.2f, %.2f"
      " over" % (P.BASE_XF + P.BAND_TOL, _n[0], _n[0] - P.band_notch_z()))
print("                     params.band_notch_z()'s %.2f, the view's forward edge"
      " from" % P.band_notch_z())
print("                     its face's front edge at %.0f deg; at its bottom edge,"
      " Z %.0f, over" % (P.CLIFF_AIM[1], P.BAND_Z0))
print("                     the whole stroke, the view spans Y +-%.1f..%.1f,"
      % _span)
print("                     params.band_notch_span(),")
print("                     and the room is cut from +-%.1f to the front face's end,"
      " +-%.1f:" % (_n[1], _n[2]))
print("                     %.1f mm" % (_n[2] - _n[1]))
# The tails and their guides: each tail inside the band's room at every
# stroke, and each guide's room against its tail's inner face over
# BAND_GUIDE_L or more at every stroke, from rest to full stroke, without
# standing in it.
_strokes = [P.BUMP_TRAVEL * k / 30.0 for k in range(31)]
_tail_out = _tail_in = 0.0
_engaged = 1e9
for _tag, _sy in SIDES:
    _g = _rooms_band["Res_BandGuide_" + _tag]
    for _s in _strokes:
        _t = bumper.tail(_sy, _s)
        _tail_out = max(_tail_out, _t.cut(_band).Volume)
        _tail_in = max(_tail_in, _t.common(_g).Volume)
        _t.translate(Vector(0, -_sy * 0.5, 0))
        _c = _t.common(_g)
        _engaged = min(_engaged, _tight(_c).XLength if _c.Volume > 0 else 0.0)
assert _tail_out < TOUCH, "a tail leaves the band's room"
assert _tail_in < TOUCH, "a guide's room stands in its tail"
assert _engaged >= P.BAND_GUIDE_L - 1e-6, \
    "a guide's room meets its tail over less than BAND_GUIDE_L"
_gl = _rooms_band["Res_BandGuide_L"]
_gb = _tight(_gl)
_guide_fix = _least_gap(_gl, [(n, s) for n, s in _parts
                              if n in families["fixings"]])
# it bears on its side panel and touches deck 1's edge below it
_guide_on = sorted(n for n, s in _parts
                   if _gl.BoundBox.intersect(s.BoundBox)
                   and _gl.distToShape(s)[0] < 1e-6)
_guide_near = _least_gap(_gl, [(n, s) for n, s in _parts
                               if n not in _guide_on
                               and n not in families["fixings"]])
print("    each tail        inside the band's room at every stroke")
print("    each guide       on its side panel, X %.0f..%.0f, where the tail always"
      " is, from" % (_gb.XMin, _gb.XMax))
print("                     the panel's face at Y +-%.0f out to the tail at +-%.0f,"
      " Z %.0f..%.0f:" % (_gb.YMin, _gb.YMax, _gb.ZMin, _gb.ZMax))
print("                     against the tail's inner face over %.1f mm at every"
      " stroke;" % _engaged)
print("                     touching only %s; nearest fixing %s,"
      % (" and ".join(_guide_on), _guide_fix[1]))
print("                     %.1f mm; nearest other part but a fixing %s, %.1f mm"
      % (_guide_fix[0], _guide_near[1], _guide_near[0]))
# Sensing: params.band_trip(), the band one rigid body guided in Y and Z at
# the corner slides and the end guides; and, for comparison, on the corner
# slides alone, the longest bushing their room allows.
_mu, _mf = P.BAND_SLIDE_MU, P.BAND_FACE_MU
_z_low = P.DECK_Z + P.DECK_T
_pushes = (("centre, Y 0", 0.0, 0.0),
           ("phi 0, Y %.0f" % _flat, 0.0, None),
           ("phi 30", 30.0, None), ("phi 45", 45.0, None),
           ("phi 60", 60.0, None), ("phi 75", 75.0, None))


def _cell(t):
    return "%5.2f" % t if t < 1e9 else " jams"


def _trips(end_guides):
    """The sensing table, a row per push: at the guides' height, then at the
    face's bottom, each at every slide and face friction."""
    for _label, _phi, _y in _pushes:
        _cells = [_cell(P.band_trip(_phi, m, f, z, _y, end_guides))
                  for z in (P.BAND_GUIDE_Z,
                            P.BAND_Z0 if _phi == 0.0 else _z_low)
                  for m in _mu for f in _mf]
        print("      %-14s  %s | %s" % (_label, " ".join(_cells[:4]),
                                        " ".join(_cells[4:])))


_slide_x = sum(P.BAND_SLIDE_X) / 2.0
print("    sensing          the band one rigid body guided in Y and Z at two"
      " stations")
print("                     along X, the corner slides' bushing at X %.1f and the"
      " end" % _slide_x)
print("                     guides' at X %.1f, %.1f apart (params.band_trip()); the"
      % (sum(P.BAND_GUIDE_X) / 2.0, P.BAND_GUIDE_BASE))
print("                     push square to its face, as many times a head-on push"
      " at its")
print("                     centre at the guides' Z %.0f as it takes to drive it back,"
      % P.BAND_GUIDE_Z)
print("                     the guides at mu %.1f / %.1f and the face at mu %.1f /"
      " %.1f, all" % (_mu + _mf))
print("                     ASSUMED; at the guides' Z %.0f, then at the face's bottom,"
      % P.BAND_GUIDE_Z)
print("                     Z %.0f across the front and %.0f round the corners:"
      % (P.BAND_Z0, _z_low))
print("      %-14s  %s | %s" % ("guides' mu", " ".join("%5.1f" % m for m in _mu
                                                    for f in _mf),
                               " ".join("%5.1f" % m for m in _mu for f in _mf)))
print("      %-14s  %s | %s" % ("face's mu", " ".join("%5.1f" % f for m in _mu
                                                   for f in _mf),
                               " ".join("%5.1f" % f for m in _mu for f in _mf)))
_trips(True)
_jam = [(P.band_jam(m, f), P.band_jam(m, f, _z_low)) for m in _mu for f in _mf]
print("                     past %s deg round a corner it jams,"
      % " / ".join("%.1f" % j for j, _l in _jam))
print("                     at the guides' height, and %s at the corner's"
      % " / ".join("%.1f" % l for _j, l in _jam))
print("                     bottom: there it guards and does not sense")
print("    on the slides    alone, without the end guides, on the %.0f mm bushing"
      % (P.BAND_SLIDE_X[1] - P.BAND_SLIDE_X[0]))
print("                     their room allows behind its rod's %.0f mm stroke:"
      % P.BUMP_TRAVEL)
_trips(False)
_jam_slides = [P.band_jam(m, f, end_guides=False) for m in _mu for f in _mf]
print("                     it jams from %s deg round a corner: the"
      % " / ".join("%.1f" % j for j in _jam_slides))
print("                     end guides are what let it sense")
print("")

# --------------------------------------------- the front cliff pair, aimed
# ADR-0034. Each body, hung from its pivot and turned from straight down to
# CLIFF_AIM's steeper end, forward, stays under deck 1 and inside its
# outline and meets no part but its own block, which is reprinted for each
# aim. Each block, drawn at CLIFF_AIM_SET and built again at the steeper end,
# meets nothing but its body at that aim, its sleeves, its screws and deck
# 1; it keeps each sleeve's pocket off the body, its screws off the front
# panel's foot bolts by their edge distance and the foot bolts' tips off it
# by CLIFF_RELIEF_MIN, stands between the body and any hole over it, and
# keeps its shoulder behind the body. Each sensor's view, from anywhere on
# its face at every aim sampled, meets no part.
front = {}              # what -> (least mm, where)


def _keep(what, value, where=None):
    if what not in front or value < front[what][0]:
        front[what] = (value, where)


_hits = []
for (_tag, _a), _body in cliff_poses.items():
    _own = ("Cliff_" + _tag, "CliffBlock_" + _tag)
    _pts = [v.Point for v in _body.Vertexes]
    _keep("under", min(P.DECK_Z - p.z for p in _pts), _a)
    for _p in _pts:
        _d = _outline_edge.distToShape(Part.Vertex(_p.x, _p.y, 0.0))[0]
        _keep("outline", _d if _outline.isInside(
            Vector(_p.x, _p.y, 0.5), 1e-6, True) else -_d, _a)
    _keep("sweep", min(_body.distToShape(s)[0] for s in sweeps), _a)
    _near = [(n, s) for n, s in _parts if n not in _own and n != "Deck1"]
    _hits += ["%s at %.0f deg meets %s" % (_own[0], _a, n)
              for n in _meeting(_body, _near)]
    _keep("part", *_least_gap(_body, _near))
assert not _hits, "; ".join(_hits)
assert min(front[k][0] for k in ("under", "outline", "sweep")) > 0, \
    "a front cliff body leaves deck 1's underside or outline, or meets the " \
    "casters' sweep"
_slides = dict(reserved)["Res_BandSlides"]
_skirt_bolts = [o for o in parts if o.Name.startswith("SkirtBolt_")]
_foot = [(x, y) for _t, x, y in base_shell.foot_bolts()]
_m4 = P.ISO_METRIC[P.HOLD_M]
_y_in, _y_out = P.CLIFF_Y - P.CLIFF_W / 2, P.CLIFF_Y + P.CLIFF_W / 2
# Deck 1's holes and taps over each body in plan, at any aim from straight
# down to the steeper end, as the rear room's are held: a tap whose screw
# stops at deck 1's underside may stand over it only with the block between
# them; no other hole may. The block's own screws stand behind the body.
_over, _hole_gap = {}, (1e9, None)
for _w, _hx, _hy, _hd, _hb in decks.holes() + decks.taps():
    if _w.startswith("cliff block"):
        continue
    _gap = 1e9
    for _a in _aims:
        _xs = [x for x, _z in P.cliff_body_xz(_a)]
        _gap = min(_gap, math.hypot(
            max(min(_xs) - _hx, 0.0, _hx - max(_xs)),
            max(_y_in - abs(_hy), 0.0, abs(_hy) - _y_out)) - _hd / 2)
    if _gap <= 0:
        _over[(_w, _hx, _hy)] = (-_gap, _hd)
    else:
        _hole_gap = min(_hole_gap, (_gap, _w))
assert all(_w.startswith("skirt foot") for _w, _x0, _y0 in _over), \
    "a hole in deck 1 opens over a front cliff body: %s" % sorted(_over)
block = {}              # aim -> {what: mm}
for _aim in (P.CLIFF_AIM_SET, P.CLIFF_AIM[1]):
    _row = {}
    for _tag, _sy in SIDES:
        _blk = (doc.getObject("CliffBlock_" + _tag).Shape
                if _aim == P.CLIFF_AIM_SET else sensors.cliff_block(_sy, _aim))
        _body = cliff_poses[(_tag, _aim)]
        _own = ("Cliff_" + _tag, "CliffBlock_" + _tag, "CliffSleeves",
                "CliffBolt_" + _tag, "Deck1")
        _hits = _meeting(_blk, [(n, s) for n, s in _parts
                              if not n.startswith(_own)])
        _hits += ["its body"] if _blk.common(_body).Volume > TOUCH else []
        assert not _hits, "the %s front cliff block at %.0f deg meets %s" % (
            _tag, _aim, ", ".join(_hits))
        _pockets = min(Part.makeCylinder(
            sensors.CLIFF_POCKET_R, P.DECK_Z - P.CLIFF_BLOCK_Z0,
            Vector(x, _sy * y, P.CLIFF_BLOCK_Z0)).distToShape(_body)[0]
            for x, y in P.CLIFF_BLOCK_SCREWS)
        # the least the block stands over the body's top: up its front face,
        # where the top rises nearest deck 1
        _front = sensors.cliff_block_front(_aim) - 0.01
        _up = _blk.common(Part.LineSegment(
            Vector(_front, _sy * P.CLIFF_Y, P.CLIFF_BLOCK_Z0 - 1.0),
            Vector(_front, _sy * P.CLIFF_Y, P.DECK_Z + 1.0)).toShape())
        # the shoulder behind the body's rear face, across its whole width,
        # from the block's underside up to the body's top rear edge
        _xr, _zr = P.cliff_body_xz(_aim)[0]
        _shoulder = 1e9
        for _k in range(11):
            _y = _sy * (_y_in + 0.25 + (P.CLIFF_W - 0.5) * _k / 10.0)
            for _z in (P.CLIFF_BLOCK_Z0 + 0.01, _zr - 0.01):
                _seg = _blk.common(Part.LineSegment(
                    Vector(_xr - P.CLIFF_BLOCK_SHOULDER - 1.0, _y, _z),
                    Vector(_xr + 3.0, _y, _z)).toShape())
                _shoulder = min(_shoulder, max(
                    [e.Length for e in _seg.Edges] or [0.0]))
        # each hole over the body has the block between them: straight down
        # from deck 1 at the hole's edge deepest over the body, the block
        # comes first
        _covered = 1e9
        for (_w, _hx, _hy), (_depth, _hd) in _over.items():
            if _hy * _sy < 0:
                continue
            _yd = _sy * (abs(_hy) + _hd / 2 if abs(_hy) < _y_in
                         else abs(_hy) - _hd / 2 if abs(_hy) > _y_out
                         else abs(_hy))
            _drop = Part.LineSegment(Vector(_hx, _yd, P.DECK_Z),
                                     Vector(_hx, _yd, 90.0)).toShape()
            _zb = [v.Point.z for v in _blk.common(_drop).Vertexes]
            _zs = [v.Point.z for v in _body.common(_drop).Vertexes]
            assert _zb and (not _zs or max(_zb) > max(_zs)), \
                "%s opens over the %s front cliff body past its block" % (
                    _w, _tag)
            _covered = min(_covered, (max(_zb) - max(_zs)) if _zs else 99.0)
        for _what, _v in (
                ("skin", sum(e.Length for e in _up.Edges)),
                ("shoulder", _shoulder),
                ("covered", _covered),
                ("sweep", min(_blk.distToShape(s)[0] for s in sweeps)),
                ("slides", _blk.distToShape(_slides)[0]),
                ("band", _blk.distToShape(_band)[0]),
                ("pocket", _pockets),
                ("foot tips", min(_blk.distToShape(b.Shape)[0]
                                  for b in _skirt_bolts))):
            _row[_what] = min(_row.get(_what, 1e9), _v)
    _a = math.radians(_aim)
    assert abs(_row["skin"] - (P.DECK_Z - P.CLIFF_Z - (
        sensors.cliff_block_front(_aim) - P.CLIFF_X) * math.tan(_a))) < 0.02
    _row["front"] = sensors.cliff_block_front(_aim)
    _row["edge"] = P.CLIFF_X + P.CLIFF_L / 2 * math.cos(_a)
    block[_aim] = _row
_screw_foot = min(math.hypot(x - fx, sy * y - fy)
                  for x, y in P.CLIFF_BLOCK_SCREWS for _t, sy in SIDES
                  for fx, fy in _foot)
assert _screw_foot >= P.SKIRT_BOLT_EDGE, \
    "a cliff block's screw stands within a foot bolt's edge distance"
assert min(r["sweep"] for r in block.values()) > 0
assert min(r["pocket"] for r in block.values()) > 0
assert min(r["foot tips"] for r in block.values()) >= P.CLIFF_RELIEF_MIN, \
    "a front panel foot bolt's tip stands within CLIFF_RELIEF_MIN of a block"
assert min(r["skin"] for r in block.values()) >= P.CLIFF_BLOCK_SKIN - 1e-6
assert min(r["shoulder"] for r in block.values()) \
    >= P.CLIFF_BLOCK_SHOULDER - 1e-3, "a block's shoulder is thinner than " \
    "CLIFF_BLOCK_SHOULDER behind its body"
# Each screw on its large washer fills deck 1 from below and stops at its
# top, and under it the washer's diameter is clear to the floor, the
# driver's way up to it.
_cliff_screws = fixings.cliff_screws()
assert all(abs(doc.getObject(_n).Shape.BoundBox.ZMax
               - (P.DECK_Z + P.DECK_T)) < 1e-6
           for _n, _x0, _y0, _z0 in _cliff_screws), \
    "a front cliff block's screw does not stop at deck 1's top"
_column = []
for _n, _x0, _y0, _z0 in _cliff_screws:
    _column += _meeting(Part.makeCylinder(
        P.CLIFF_WASHER_OD / 2, _z0 - P.CLIFF_WASHER_T, Vector(_x0, _y0, 0.0)),
        [(n, s) for n, s in _parts if n != _n])
assert not _column, "under a front cliff block's screw stands " + ", ".join(
    sorted(set(_column)))
(_xa, _ya), (_xb, _yb) = P.CLIFF_BLOCK_SCREWS
_washers = math.hypot(_xa - _xb, _ya - _yb) - P.CLIFF_WASHER_OD
assert _washers > 0, "a front cliff block's washers overlap"
# Each sensor's view at every aim sampled: no part in it.
_in_view = []
for _tag, _sy in SIDES:
    for _v in cliff_views[_tag]:
        _in_view += _meeting(_v, [(n, s) for n, s in _parts
                             if n != "Cliff_" + _tag])
assert not _in_view, "a front cliff sensor's view holds " + ", ".join(
    sorted(set(_in_view)))
_view_sweep = min(_v.distToShape(s)[0] for _v in _all_views for s in sweeps)
assert _view_sweep > 0, "a front cliff sensor's view meets the casters' sweep"
_view_near = (1e9, None)
for _v in cliff_views["L"]:
    _view_near = min(_view_near, _least_gap(_v, [
        (n, s) for n, s in _parts
        if not n.startswith(("Cliff_L", "CliffBlock_L"))]))
_cable = [h for h in decks.holes() if h[0].startswith("cliff cable")]
_cable_in, _cable_gap, _cable_sweep = set(), 1e9, 1e9
for _w, _x0, _y0, _d, _b in _cable:
    for _z in (P.DECK_Z - 1.0, P.DECK_Z + P.DECK_T):
        _cable_in |= set(_meeting(Part.makeCylinder(_d / 2, 1.0, Vector(
            _x0, _y0, _z)), [(n, s) for n, s in _parts
                            if n not in families["fixings"]], 0.01))
    _cable_gap = min(_cable_gap, Part.makeCylinder(
        _d / 2, 1.0, Vector(_x0, _y0, P.DECK_Z - 1.0)).distToShape(
        doc.getObject("CliffBlock_" + _w.split()[-1]).Shape)[0])
    _cable_sweep = min(_cable_sweep, min(
        math.hypot(_x0 - x, _y0 - y) for x, y in P.CASTERS)
        - P.CASTER_SWING - _d / 2)
assert not _cable_in, "a cliff cable's hole opens on " + ", ".join(
    sorted(_cable_in))
_s, _e = block[P.CLIFF_AIM_SET], block[P.CLIFF_AIM[1]]
_relief_r, _relief_d = P.CLIFF_FOOT_RELIEF
print("  front cliff pair   placeholders, no sensor selected (ADR-0034): each body"
      " %.0f x %.0f x %.0f" % (P.CLIFF_L, P.CLIFF_W, P.CLIFF_H))
print("                     hung from its pivot at X %.0f, Y +-%.0f, Z %.0f, drawn %.0f"
      " deg forward;" % (P.CLIFF_X, P.CLIFF_Y, P.CLIFF_Z, P.CLIFF_AIM_SET))
print("                     turned 0 to %.0f, it stays %.2f mm under deck 1 and %.2f"
      " inside" % (P.CLIFF_AIM[1], front["under"][0], front["outline"][0]))
print("                     its outline, %.2f off the casters' sweep in plan, at %.0f"
      " deg," % (front["sweep"][0], front["sweep"][1]))
print("                     and meets no part but its own block; nearest %s, %.2f mm"
      % (front["part"][1], front["part"][0]))
print("    its block        printed PETG, %.1f g each, Z %.1f..%.0f, up under deck 1"
      " on %d" % (1000.0 * masses["CliffBlock_L"], P.CLIFF_BLOCK_Z0, P.DECK_Z,
                  len(P.CLIFF_BLOCK_SCREWS)))
print("                     %s x %d on %.0f x %.0f washers, through 6061 sleeves the"
      " block's" % (P.HOLD_M, P.CLIFF_SCREW_L, P.CLIFF_WASHER_OD,
                    P.CLIFF_WASHER_T))
print("                     height, flush, into the deck's thread, each filling %.1f"
      " mm of it" % fixings.CLIFF_ENGAGE)
print("                     from below, its tip at the deck's top; each washer %.2f"
      " mm past" % ((P.CLIFF_WASHER_OD - 2 * sensors.CLIFF_POCKET_R) / 2))
print("                     its sleeve's pocket, the two %.2f mm apart; at X %s,"
      % (_washers, " / ".join("%.1f" % x for x, _y in P.CLIFF_BLOCK_SCREWS)))
print("                     Y +-%s; under each, its washer's diameter clear to the"
      " floor" % " / ".join("%.1f" % y for _x, y in P.CLIFF_BLOCK_SCREWS))
print("                     over the body from its inboard face out, its seat the"
      " body's top")
print("                     and rear faces at its aim, %.2f thick at its front, X"
      " %.2f, at %.0f" % (_s["skin"], _s["front"], P.CLIFF_AIM_SET))
print("                     deg; reprinted at %.0f, %.2f there, stopped at X %.2f"
      " short of the" % (P.CLIFF_AIM[1], _e["skin"], _e["front"]))
print("                     body's edge at %.2f; a shoulder %.2f / %.2f mm thick"
      " behind the" % (_e["edge"], _s["shoulder"], _e["shoulder"]))
print("                     body's rear face, its full height and width; printed"
      " deck face")
print("                     down, with no support")
_over_by = sorted(set((_w.split()[-1], _hx, abs(_hy), round(_d, 2))
                      for (_w, _hx, _hy), (_d, _hd) in _over.items()))
print("    over the body    in plan, of deck 1's holes and taps, only")
print("                     %s stand over it,"
      % ", ".join("panel %s's foot taps at X %.0f, Y +-%.1f" % (_p, _hx, _hy)
                  for _p, _hx, _hy, _d in _over_by))
print("                     %s mm over its inboard edge, each bolt's tip"
      % " / ".join("%.2f" % _d for _p, _hx, _hy, _d in _over_by))
print("                     flush with deck 1's underside; the block stands"
      " between them,")
print("                     %.2f mm thick there, relieved %.1f deep to r %.1f"
      " round the tip," % (min(_s["covered"], _e["covered"]), _relief_d,
                          _relief_r))
print("                     %.2f mm off it; the nearest other hole, %s's, is"
      " %.1f mm" % (min(_s["foot tips"], _e["foot tips"]), _hole_gap[1],
                    _hole_gap[0]))
print("                     off the body in plan")
print("                     at %.0f / %.0f deg it clears the casters' sweep by %.2f"
      " / %.2f," % (P.CLIFF_AIM_SET, P.CLIFF_AIM[1], _s["sweep"], _e["sweep"]))
print("                     the slide room by %.2f / %.2f and the band's room by"
      " %.1f / %.1f;" % (_s["slides"], _e["slides"], _s["band"], _e["band"]))
print("                     each sleeve's pocket %.2f / %.2f off the body; its"
      " screws %.1f mm" % (_s["pocket"], _e["pocket"], _screw_foot))
print("                     from the front panel's foot bolts; it meets nothing but"
      " its body,")
print("                     sleeves, screws and deck 1")
print("    its cable        up through a hole in deck 1 behind the block, %.0f mm"
      " across," % P.CLIFF_CABLE_D)
print("                     ASSUMED, a grommet in it, at X %.0f, Y +-%.1f: %.2f mm off"
      % (P.CLIFF_CABLE[0], P.CLIFF_CABLE[1], _cable_gap))
print("                     the block and %.2f off the casters' sweep in plan; it"
      " opens" % _cable_sweep)
print("                     on nothing above or below")
print("    its view         from anywhere on its face, a cone %.0f deg either side"
      " of its" % P.CLIFF_CONE_MAX)
print("                     axis, at %d aims from %.0f to %.0f deg, meets no part;"
      " %.2f mm" % (P.CLIFF_VIEW_AIMS, P.CLIFF_AIM[0], P.CLIFF_AIM[1],
                     _view_sweep))
print("                     off the casters' sweep, nearest %s, %.2f mm"
      % (_view_near[1], _view_near[0]))
print("")

# ------------------------------------------- the sensors' reserved rooms
# The rear cliff pair's room (ADR-0031): nothing stands in it and no hole of
# deck 1's opens over it, and it stays on the axle's side of the fall plane
# the rear guards keep inside, at params.FALL_R and every slot setting. The
# front pair's body, hung from the pivot and turned from straight down to
# CLIFF_AIM's steeper end, stays inside it - inside its box and that plane -
# under deck 1 and inside the outline, and it keeps clear of the wells, the
# tyres at both ends of the slot, the rear ToF and the T-spine.
_rooms = dict(sensor_rooms)
_others = [o for o in doc.Objects if not o.Name.startswith("Ref_")]


def _fouls(name, shape):
    """Every other object that stands in a room by more than a touch."""
    return [o.Name for o in _others if o.Name != name
            and shape.BoundBox.intersect(o.Shape.BoundBox)
            and shape.common(o.Shape).Volume > TOUCH]


_tyres = []
for _side in ("L", "R"):
    for _end, _dz in SLOT_ENDS:
        _t = doc.getObject("Tyre_" + _side).Shape.copy()
        _t.translate(Vector(0, 0, _dz))
        _tyres.append(_t)
_wells = decks.wells()
cliff_fouls, cliff = [], {}


def fall_margin(p):
    """How far the point p stands inside the fall plane at FALL_R, at the
    slot setting that brings the plane nearest it."""
    return min(P.fall_margin(p.x, p.z, P.AXLE_Z + _dz, P.FALL_R)
               for _set, _dz in P.SLOT_SETTINGS)


for _tag, _sy in SIDES:
    _name = "Res_CliffRear_" + _tag
    _room = _rooms[_name]
    _rb = _room.BoundBox
    cliff_fouls += _fouls(_name, _room)
    # each hole's least gap to the room in plan, its own radius taken off
    _holes = [(math.hypot(max(_rb.XMin - x, 0.0, x - _rb.XMax),
                          max(_rb.YMin - y, 0.0, y - _rb.YMax)) - d / 2, w)
              for w, x, y, d, _b in decks.holes() + decks.taps()]
    _gaps = {"hole": min(_holes),
             "wells": min(_room.distToShape(w)[0] for w in _wells),
             "tyres": min(_room.distToShape(t)[0] for t in _tyres),
             "ToF_B": _room.distToShape(doc.getObject("ToF_B").Shape)[0],
             "Spine": _room.distToShape(doc.getObject("Spine").Shape)[0]}
    # A box is in a box, or the outline, or on one side of a plane, when
    # every corner is.
    _in_room = _under = _inside = _in_fall = 1e9
    for _aim in _aims:
        for _v in sensors.rear_cliff_body(_sy, _aim).Vertexes:
            _p = _v.Point
            _in_room = min(_in_room, _p.x - _rb.XMin, _rb.XMax - _p.x,
                           _p.y - _rb.YMin, _rb.YMax - _p.y,
                           _p.z - _rb.ZMin, _rb.ZMax - _p.z)
            _in_fall = min(_in_fall, fall_margin(_p))
            _under = min(_under, P.DECK_Z - _p.z)
            _d = _outline_edge.distToShape(Part.Vertex(_p.x, _p.y, 0.0))[0]
            _inside = min(_inside, _d if _outline.isInside(
                Vector(_p.x, _p.y, 0.5), 1e-6, True) else -_d)
    _gaps.update(room=min(_in_room, _in_fall), body_fall=_in_fall,
                 room_fall=min(fall_margin(_v.Point)
                               for _v in _room.Vertexes),
                 under=_under, outline=_inside)
    for _k, _v in _gaps.items():
        if _k not in cliff or _v < cliff[_k]:
            cliff[_k] = _v
assert not cliff_fouls, "the rear cliff room holds " + ", ".join(cliff_fouls)
assert cliff["hole"][0] > 0, "a hole in deck 1 opens over the rear cliff room"
assert min(cliff["room"], cliff["under"], cliff["outline"]) >= 0, \
    "the rear cliff body leaves its room, deck 1's underside or the outline"
assert cliff["room_fall"] >= -1e-6, "the rear cliff room stands past the fall plane"
assert min(cliff[_k] for _k in ("wells", "tyres", "ToF_B", "Spine")) > 0
_rb = _rooms["Res_CliffRear_L"].BoundBox
print("  rear cliff room    RESERVED, no sensor selected: X %.0f..%.0f, Y +-%.0f"
      "..%.0f," % (_rb.XMin, _rb.XMax, _rb.YMin, _rb.YMax))
print("                     Z %.0f..%.0f, round each pivot at X %.0f, Y +-%.0f,"
      " Z %.0f;" % (_rb.ZMin, _rb.ZMax, P.REAR_CLIFF_X, P.REAR_CLIFF_Y,
                    P.REAR_CLIFF_Z))
print("                     its rear bottom edge cut to the fall plane at r %.1f,"
      " %.2f off it;" % (P.FALL_R, cliff["room_fall"]))
print("                     fouls %s" % (", ".join(cliff_fouls) or "nothing"))
print("    the body         the front pair's %.0f x %.0f x %.0f, turned 0 to %.0f"
      " deg backward," % (P.CLIFF_L, P.CLIFF_W, P.CLIFF_H, P.CLIFF_AIM[1]))
print("                     stays %.2f mm inside the room, %.2f inside the fall"
      " plane," % (cliff["room"], cliff["body_fall"]))
print("                     %.2f under deck 1 and %.2f inside the outline"
      % (cliff["under"], cliff["outline"]))
print("    it clears        the wells by %.1f, the tyres at either end of the"
      " slot by %.1f," % (cliff["wells"], cliff["tyres"]))
print("                     the rear ToF by %.1f and the T-spine by %.1f mm;"
      " deck 1's" % (cliff["ToF_B"], cliff["Spine"]))
print("                     nearest hole, %s's, is %.1f mm off it in plan"
      % (cliff["hole"][1], cliff["hole"][0]))
# Where each end of the aim the plan names looks: its lead behind the drive
# tyres' contact, against the front pair's ahead of the front contact patch.
_floor = [P.cliff_floor(a, P.REAR_CLIFF_X, P.REAR_CLIFF_Z, back=True)
          for a in P.CLIFF_AIM]
print("    its view         at %.0f to %.0f deg meets the floor at X %.1f to"
      " %.1f," % (P.CLIFF_AIM + tuple(_floor)))
print("                     %.1f to %.1f mm behind the drive tyres' contact,"
      " against the" % tuple(P.REAR_SUPPORT_X - x for x in _floor))
print("                     front pair's %.1f to %.1f ahead of the front contact"
      " patch" % tuple(P.cliff_warning(a) for a in P.CLIFF_AIM))

# The side windows (ADR-0031): over SIDE_WIN_X, at the room's height, the
# wall is one panel's plain wall - no seam, lap, spigot or nut block - and no
# fixing or other part stands in the wall or the room behind it.
_wall = base_shell.ring(0.0, P.SKIRT_T, P.SKIRT_Z0, P.SKIRT_Z1)
side_fouls, side_near = [], (1e9, None)
for _tag, _sy in SIDES:
    _name = "Res_SideWindow_" + _tag
    _band = sensors.side_window(_sy, wall=True)
    _in = _fouls(_name, _band)
    _panels = [n for n in _in if n.startswith("BaseSkirt_")]
    assert len(_panels) == 1 and abs(
        _band.common(doc.getObject(_panels[0]).Shape).Volume
        - _wall.common(_band).Volume) < 1e-3, \
        "the side window's wall is not one panel's plain wall: %s" % _panels
    side_fouls += [n for n in _in if n not in _panels]
    # the skirt aside, since the front corner's lap ends where the band does
    for _o in parts:
        if _o.Name.startswith("BaseSkirt_"):
            continue
        _d = _rooms[_name].distToShape(_o.Shape)[0]
        if _d < side_near[0]:
            side_near = (_d, _o.Name)
assert not side_fouls, "the side windows' band holds " + ", ".join(side_fouls)
print("  side windows       X %.0f..%.0f, %.0f mm of each side face, Z %.0f..%.0f:"
      " one panel's" % (P.SIDE_WIN_X + (P.SIDE_WIN_X[1] - P.SIDE_WIN_X[0],)
                        + P.SIDE_WIN_Z))
print("                     plain wall, no seam, lap, spigot, nut block or"
      " fixing in it")
print("    room             RESERVED %.0f mm in from the wall, fouls %s;"
      " nearest it" % (P.SIDE_WIN_IN, ", ".join(side_fouls) or "nothing"))
print("                     but the skirt, %s at %.1f mm, and the lid nuts'"
      % (side_near[1], side_near[0]))
print("                     blocks %.1f mm above it"
      % (base_shell.nut_block_bottom() - P.SIDE_WIN_Z[1]))
print("")

# ------------------------------------------------------- the rear guards
# ADR-0032. Each guard, on the solids: WHEEL_GAP_MIN or more off what turns
# beside it at every slot setting, as the wheels' check above holds every
# fixed part, and the gap at each edge a finger meets printed along that
# edge; its top under the skirt's foot flange along the whole well, nearer
# it than WHEEL_GAP_MIN, so no slot is open between them; every point of it
# a printed fit inside the fall plane for params.FALL_R however the axle is
# set, so the fall is unchanged, and its foot no thinner than
# REAR_GUARD_FOOT_MIN (rear_guard.guard() stops on it); its slide out
# sideways clear, the skirt off and the wheel on at either end of its slot;
# no reserved room entered; each insert inside its block; and each screw
# clear of deck 1's edge and of the skirt's foot bolts by the rule the foot
# bolts keep, its head flush where the foot is over it.
_guards = dict((_s, doc.getObject("RearGuard_" + _s).Shape)
               for _s, _sy in SIDES)
_guard_screws = fixings.rear_guard_screws()
_own = set(families["rear_guard"] + [n for n in families["fixings"]
                                      if n.startswith("RearGuardScrew_")])
guard_gap = {}          # (what turns, setting) -> mm
for _side, _sy in SIDES:
    for _set, _dz in P.SLOT_SETTINGS:
        for _what in TURNS:
            _k = (_what, _set)
            guard_gap[_k] = min(guard_gap.get(_k, 1e9), _guards[_side]
                                .distToShape(moved[(_what + _side, _set)])[0])
assert min(guard_gap.values()) >= D.WHEEL_GAP_MIN - 1e-6, \
    "a rear guard comes within ADR-0031's gap of what turns"


# The traps: each fixed edge a finger can meet where something turns past
# it, sampled along the edge on the solids, the gap at each sample the least
# true gap to what turns, so each prints as its least to most along the edge
# at each slot setting. Every one is reached from below: the guard's blocks
# under deck 1 and its wall past the guard, and deck 1's well edges, its
# inner edge among them, and the rear foot's inner edge up the open strip
# inboard of the tyre, between its motor's inboard end and the guard's blocks
# (strip_probe()).
def _on(shape, p, tol=1e-3):
    return shape.distToShape(Part.Vertex(p))[0] < tol


def trap_points(side, sy):
    """{trap: (what turns past it, the fixed solid it is on, its samples as
    groups of points, the least gap in a group being that group's)}."""
    g, mid = _guards[side], sy * P.TRACK / 2.0
    z_block = [P.REAR_GUARD_Z0 + (P.DECK_Z - P.REAR_GUARD_Z0) * _i / 18.0
               for _i in range(19)]
    z_deck = [P.DECK_Z + P.DECK_T * _i / 6.0 for _i in range(7)]
    out = {}
    for _name, _sign in (("block behind", -1), ("block in front", 1)):
        out[_name] = ("Tyre_", g, [[Vector(rear_guard.envelope_x(_z, _sign),
                                           mid, _z)] for _z in z_block])
    for _name, _sign in (("deck 1, rear edge", -1),
                         ("deck 1, front edge", 1)):
        out[_name] = ("Tyre_", deck, [[Vector(P.AXLE_X + _sign * P.WELL_X,
                                              mid, _z)] for _z in z_deck])
    # Deck 1's inner well edge, across the axle from the motor's inboard end:
    # a shear point, where the end's cone face turns in its own plane past
    # the fixed edge facing it. The gap is across the axle, so the slot only
    # moves how much of the edge the face passes. Along the edge's straight
    # run between the inner corners' radii, at each depth in the sheet.
    _run = P.WELL_X - P.WELL_R
    out["deck 1, inner edge"] = ("MotorCan_", deck, [
        [Vector(P.AXLE_X + _run * _i / 40.0, sy * P.WELL_Y, _z)
         for _z in z_deck] for _i in range(-40, 41)])
    # the foot flange's inner edge round the rear corner, from the tyre's
    # inboard face to where the edge turns along the side, at each height in
    # the flange
    _cx, _cy, _cr = P.corners(P.SKIRT_LAND)[1]
    _y0 = P.TRACK / 2.0 - P.TYRE_W / 2.0
    _ys = [_y0 + 0.5 * _i
           for _i in range(int(2 * (P.BASE_Y - P.SKIRT_LAND - _y0)) + 1)]
    out["rear foot's edge"] = ("Tyre_", skirt_flange, [
        [Vector(P.BASE_XR + P.SKIRT_LAND if _y <= _cy
                else _cx - math.sqrt(_cr ** 2 - (_y - _cy) ** 2), sy * _y,
                P.SKIRT_Z0 + P.SKIRT_FLANGE_T * _i / 3.0) for _y in _ys]
        for _i in range(4)])
    # the wall's inner face where the tyre is beside it however the axle
    # is set, but for its pocket; and the pocket round the cover, the grown
    # cover's section turned about the axle, where it is the guard's face
    _x0, _x1 = rear_guard.WELL_ENDS
    _low = P.AXLE_Z + min(_dz for _set, _dz in P.SLOT_SETTINGS)
    _wall = [Vector(_x0 + (_x1 - _x0) * _i / 40.0, sy * rear_guard.WALL_Y, _z)
             for _i in range(41)
             for _z in (P.REAR_GUARD_Z0, (P.REAR_GUARD_Z0 + P.DECK_Z) / 2.0,
                        P.DECK_Z, rear_guard.WALL_TOP)]
    out["wall, the tyre"] = ("Tyre_", g, [
        [_p] for _p in _wall
        if math.hypot(_p.x - P.AXLE_X, _p.z - _low) < P.TYRE_D / 2.0
        and _on(g, _p)])
    _section = []
    for _e in rear_guard.cap_section().OuterWire.Edges:
        for _p in _e.discretize(12):
            if (_p.z - P.REAR_GUARD_AXLE_Z > 1.0
                    and _p.y >= rear_guard.WALL_Y - 1e-6):
                _section.append((_p.y, _p.z - P.REAR_GUARD_AXLE_Z))
    _cover = []
    for _y, _r in _section:
        for _k in range(-30, 31):
            _a = math.radians(3.0 * _k)
            _p = Vector(P.AXLE_X + _r * math.sin(_a), sy * _y,
                        P.REAR_GUARD_AXLE_Z + _r * math.cos(_a))
            if P.REAR_GUARD_Z0 <= _p.z <= rear_guard.WALL_TOP and _on(g, _p):
                _cover.append([_p])
    out["wall, the cover"] = ("MotorCap_", g, _cover)
    return out


# the traps by the way a finger reaches each from below
TRAPS_PAST_GUARD = ("block behind", "block in front", "wall, the tyre",
                    "wall, the cover")
TRAPS_UP_STRIP = ("deck 1, rear edge", "deck 1, front edge",
                  "deck 1, inner edge", "rear foot's edge")
traps = {}              # (trap, setting) -> (least, most)
for _side, _sy in SIDES:
    for _trap, (_what, _host, _groups) in trap_points(_side, _sy).items():
        assert _groups and all(_on(_host, _p) for _grp in _groups[::5]
                               for _p in _grp[::5]), \
            "a trap's samples are off its edge: " + _trap
        for _set, _dz in P.SLOT_SETTINGS:
            _turns = moved[(_what + _side, _set)]
            _gs = [min(_turns.distToShape(Part.Vertex(_p))[0] for _p in _grp)
                   for _grp in _groups]
            _lo, _hi = traps.get((_trap, _set), (1e9, -1e9))
            traps[(_trap, _set)] = (min(_lo, min(_gs)), max(_hi, max(_gs)))
assert min(lo for lo, _hi in traps.values()) >= D.WHEEL_GAP_MIN - 1e-6, \
    "a trap closes below ADR-0031's gap"

# The strip inboard of each tyre, between its motor's inboard end and the
# guard's blocks, is open from the floor up through the well, so a finger
# reaches deck 1's well edges and the rear foot's edge up it. The widest
# vertical probe that passes it, from the floor to the foot flange's top, the
# height of every trap: on the left wheel, behind the axle and ahead of it,
# at either end of the slot. The right wheel's is its mirror.
STRIP_TOP = P.SKIRT_Z0 + P.SKIRT_FLANGE_T
STRIP_Y = (P.WELL_Y, P.TRACK / 2.0 - P.TYRE_W / 2.0)


def strip_probe(sign, setting):
    """The widest vertical probe up the strip on the left, behind the axle
    (sign -1) or ahead of it (+1), with the axle at `setting`: its diameter,
    mm, from a coarse grid over the well's length inboard of the tyre and a
    pattern search from the best of it."""
    x0, x1 = sorted((P.AXLE_X, P.AXLE_X + sign * P.WELL_X))
    y0, y1 = STRIP_Y
    window = Part.makeBox(x1 - x0, y1 - y0, STRIP_TOP, Vector(x0, y0, 0.0))
    # Deck 1's well edge and the tyre bound the strip across, so a probe is
    # never wider than it, and nothing farther off it can be the nearest.
    reach = (y1 - y0) / 2.0
    box = window.BoundBox
    box.enlarge(reach)
    near = [s for s in [o.Shape for o in _fixed]
            + [moved[(_w + "L", setting)] for _w in WHEEL]
            if s.BoundBox.intersect(box) and s.distToShape(window)[0] <= reach]

    def room(x, y):
        line = Part.LineSegment(Vector(x, y, 0.0),
                                Vector(x, y, STRIP_TOP)).toShape()
        return min(s.distToShape(line)[0] for s in near)
    grid = [(x0 + (x1 - x0) * (_i + 0.5) / 6.0,
             y0 + (y1 - y0) * (_j + 0.5) / 3.0)
            for _i in range(6) for _j in range(3)]
    best = max((room(_x, _y), _x, _y) for _x, _y in grid)
    step = 4.0
    while step > 0.2:
        for _dx, _dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                         (1, 1), (1, -1), (-1, 1), (-1, -1)):
            _x, _y = best[1] + step * _dx, best[2] + step * _dy
            if not (x0 <= _x <= x1 and y0 <= _y <= y1):
                continue
            _r = room(_x, _y)
            if _r > best[0] + 1e-6:
                best = (_r, _x, _y)
                break
        else:
            step /= 2.0
    return 2.0 * best[0]


strip = dict(((_sign, _set), strip_probe(_sign, _set))
             for _sign in (-1, 1) for _set, _dz in SLOT_ENDS)

# The ledge: in each slice across the well, the least opening between the
# guard and the skirt, its wall and foot flange, must be narrower than
# WHEEL_GAP_MIN all along it, so no finger passes up between them.
_skirt_over = [o.Shape for o in parts if o.Name.startswith("BaseSkirt_")]
ledge = []
_x0, _x1 = rear_guard.WELL_ENDS
for _side, _sy in SIDES:
    for _i in range(21):
        _x = _x0 + (_x1 - _x0) * _i / 20.0
        _slab = Part.makeBox(0.2, P.BASE_Y, 60.0,
                             Vector(_x - 0.1, 0.0 if _sy > 0 else -P.BASE_Y,
                                    P.REAR_GUARD_Z0))
        _gs = _guards[_side].common(_slab)
        ledge.append(min(_gs.distToShape(_k.common(_slab))[0]
                         for _k in _skirt_over
                         if _k.BoundBox.intersect(_slab.BoundBox)))
assert max(ledge) < D.WHEEL_GAP_MIN, \
    "a slot between a rear guard and the skirt's foot is open to a finger"

# A side push on the wall at mid-span, toward the cover: the force that
# closes its gap, ends pinned and ends fixed, and the bending stress then,
# taken on the wall's section behind the cover all along its span between
# the blocks' faces at the foot. The drawn wall is thicker past the cover's
# cone and thinner at the back block's foot, where the rear corner turns the
# outline in. The section is taken solid and uniform, with E_PETG at
# part_mass's optimistic end, so these figures bound nothing on the printed
# wall at the guard's partial infill: shell-fixing.py integrates the drawn
# section, solid and printed. Each stress is set against the PETG strength
# the studies take. No design load is filed: the figures are reported, not
# held.
_slice = _guards["L"].common(Part.makeBox(0.2, P.BASE_Y, 60.0, Vector(
    P.AXLE_X - 0.1, 0.0, P.REAR_GUARD_Z0))).BoundBox
wall_t, wall_h = _slice.YLength, _slice.ZLength
_span = rear_guard.envelope_x(P.REAR_GUARD_Z0, 1) \
    - rear_guard.envelope_x(P.REAR_GUARD_Z0, -1)
_close = guard_gap[("MotorCap_", "top")]
_EI = part_mass.E_PETG * wall_h * wall_t ** 3 / 12.0
push = dict((_ends, (_c * _EI * _close / _span ** 3,
                     _m * part_mass.E_PETG * wall_t * _close / _span ** 2))
            for _ends, _c, _m in (("pinned", 48.0, 6.0), ("fixed", 192.0, 12.0)))

PETG_F = _study("mast-foot-fixing").PETG_F

# The fall plane at every slot setting, held at the rolling radius FALL_R
# and printed at the drawing's nominal one too. Every plane passes through
# deck 1's rear bottom edge, so each guard's least margin is beside it, and
# its foot shows how the planes part.
_fall, _fall_foot = {}, {}       # (radius, setting) -> mm
for _side, _g in _guards.items():
    _verts, _ = _g.tessellate(0.05)
    for _r in (P.FALL_R, P.TYRE_D / 2.0):
        for _set, _dz in P.SLOT_SETTINGS:
            _ms = [(P.fall_margin(v.x, v.z, P.AXLE_Z + _dz, _r), v.z)
                   for v in _verts]
            _k = (_r, _set)
            _fall[_k] = min([_fall.get(_k, 1e9)] + [m for m, _z in _ms])
            _fall_foot[_k] = min([_fall_foot.get(_k, 1e9)]
                                 + [m for m, _z in _ms
                                    if _z < P.REAR_GUARD_Z0 + 1e-3])
assert min(_fall[(P.FALL_R, _set)] for _set, _dz in P.SLOT_SETTINGS) \
    >= D.PETG_FIT_MM - 1e-3, "a rear guard stands past the fall plane"
# Slid out sideways until its inboard end is a printed fit past the outline:
# against every part but its own and the skirt's, and what turns on its side
# at both ends of the slot.
SLIDE_OUT = P.BASE_Y + D.PETG_FIT_MM - P.REAR_GUARD_Y[0]
_skirt_own = ("BaseSkirt_", "SkirtSleeves", "SkirtBolt_")
_slide_hit = set()
for _side, _sy in SIDES:
    _sweep = rear_guard.slide(_sy, SLIDE_OUT)
    _obs = [(o.Name, o.Shape) for o in parts
            if o.Name not in _own and not o.Name.startswith(_skirt_own)]
    _obs += [("%s%s moved" % (_w, _side), moved[(_w + _side, _set)])
             for _w in TURNS for _set, _dz in SLOT_ENDS]
    _slide_hit |= set(n for n, s in _obs
                      if _sweep.BoundBox.intersect(s.BoundBox)
                      and _sweep.common(s).Volume > TOUCH)
assert not _slide_hit, "a rear guard slid out meets " + ", ".join(
    sorted(_slide_hit))
# The reserved rooms: neither guard nor its fixings stands in one.
_res = [o for o in doc.Objects if o.Name.startswith("Res_")]
_in_room = sorted(set(r.Name for n in _own for r in _res
                      if doc.getObject(n).Shape.BoundBox.intersect(
                          r.Shape.BoundBox)
                      and doc.getObject(n).Shape.common(r.Shape).Volume
                      > TOUCH))
assert not _in_room, "a rear guard stands in " + ", ".join(_in_room)
_room_near = min((_g.distToShape(r.Shape)[0], r.Name)
                 for _g in _guards.values() for r in _res)
# Each insert's boss inside its block: the least wall round an insert, to
# every face of the guard but its own pocket's and the level ones it ends
# at, down the pocket's full depth, INSERT_MELT past the insert, where the
# melt goes. A face nearer the insert's axis than its pocket is one the
# insert breaks out through, and reads as a wall under nothing.
_ins = P.INSERT[P.REAR_GUARD_SCREW_M]
_pocket_deep = _ins["le"] + P.INSERT_MELT
_walls = []
for _n, _x, _y, _z in _guard_screws:
    _g = _guards[_n[len("RearGuardScrew_")]]
    _axis = Part.LineSegment(Vector(_x, _y, P.DECK_Z - _pocket_deep),
                             Vector(_x, _y, P.DECK_Z)).toShape()
    _d = []
    for _f in _g.Faces:
        _u0, _u1, _v0, _v1 = _f.ParameterRange
        if abs(_f.normalAt((_u0 + _u1) / 2, (_v0 + _v1) / 2).z) > 0.99:
            continue
        _srf = _f.Surface
        if (isinstance(_srf, Part.Cylinder)
                and abs(_srf.Radius - _ins["pocket"] / 2.0) < 1e-6
                and abs(abs(_srf.Axis.z) - 1.0) < 1e-9
                and math.hypot(_srf.Center.x - _x,
                               _srf.Center.y - _y) < 1e-6):
            continue
        _d.append(_f.distToShape(_axis)[0])
    _walls.append(min(_d) - _ins["od"] / 2.0)
assert min(_walls) >= rear_guard.BOSS_R - _ins["od"] / 2.0 - 1e-6, \
    "a rear guard's insert stands outside its boss"
# Each screw: 2 x d from deck 1's edge, as the skirt's and the lid's bolts
# keep; the foot bolts' rule, SKIRT_BOLT_EDGE from a foot bolt to the edge of
# any hole; and under the foot, flush.
_outer = flat.bottom_face(deck).OuterWire
_gm = P.ISO_METRIC[P.REAR_GUARD_SCREW_M]
_csk = P.COUNTERSUNK[P.REAR_GUARD_SCREW_M]["csk_d"]
_screw_edge, _to_foot, _under = 1e9, (1e9, None), 0
for _n, _x, _y, _z in _guard_screws:
    _screw_edge = min(_screw_edge, _outer.distToShape(
        Part.Vertex(_x, _y, P.DECK_Z))[0])
    for _t, _fx, _fy in base_shell.foot_bolts():
        _c = math.hypot(_x - _fx, _y - _fy)
        if _c < _to_foot[0]:
            _to_foot = (_c, _t)
    _under += skirt_flange.isInside(
        Vector(_x, _y, P.SKIRT_Z0 + P.SKIRT_FLANGE_T / 2.0), 1e-6, True)
assert _screw_edge >= 2 * _gm["d"], "a rear guard's screw is near an edge"
assert _to_foot[0] - _csk / 2.0 >= P.SKIRT_BOLT_EDGE, \
    "a rear guard's countersink is within a foot bolt's edge distance"
assert max(doc.getObject(n).Shape.BoundBox.ZMax for n in _own
           if n.startswith("RearGuardScrew_")) <= P.DECK_Z + P.DECK_T + 1e-6, \
    "a rear guard's screw head stands proud of deck 1"
# How much of the wells' plan inside the foot flange's inner edge each
# guard's own solid covers at its foot, where the wall runs the well's whole
# length, its pocket round the end cover counted empty. It is not what the
# guard takes from skirt-thermal.py's inlet: that cuts the band, the tyre and
# both motor ends at the wells' narrowest plane, each slot setting.
_slab = None
for _w in decks.wells():
    _w = _w.copy()
    _w.translate(Vector(0, 0, P.REAR_GUARD_Z0 - _w.BoundBox.ZMin))
    _w = _w.common(shapes.outline(P.SKIRT_LAND, P.REAR_GUARD_Z0,
                                  P.REAR_GUARD_Z0 + 1.0))
    _slab = _w if _slab is None else _slab.fuse(_w)
guard_inlet = dict((_s, _g.common(_slab).Volume / 1.0)
                   for _s, _g in _guards.items())
# Where the slot lets the axle stand near either end: across it by
# drive.slot_play(), SLOT_FIT until the flats' corners reach the end's arc,
# less round it, and none at full travel, where the arc centres it. Sampled
# from where the corners reach the arc to full travel, either way across.
_arc = P.SLOT_END_C - math.sqrt((P.AXLE_THREAD_D / 2.0) ** 2
                                - (P.AXLE_FLAT / 2.0) ** 2)
SLOT_PLACES = []        # (dx, dz)
for _set, _end in SLOT_ENDS:
    for _k in range(5):
        _dz = math.copysign(_arc + (abs(_end) - _arc) * _k / 4.0, _end)
        _play = drive.slot_play(_dz)
        _across = (1, -1) if _play > 1e-9 else (0,)
        SLOT_PLACES += [(_s * _play, _dz) for _s in _across]
# At each, the least gap from the left wheel to deck 1, the foot flange and
# the guard: at the drawing's upper tolerance on the tyre, 175 x 45, with its
# cover moved out with its face, and at the nominal tyre with the slot's play
# alone. Printed, not held: a delivered motor is measured before deck 1 is
# cut (docs/validation-plan.md). The right wheel's are its mirror.
worst, played = {}, {}  # what it clears -> (tyre, cover) mm
for _dx, _dz in SLOT_PLACES:
    _z = P.AXLE_Z + _dz
    _big = drive.tyre(1, P.TYRE_D + P.TYRE_D_TOL, P.TYRE_W + P.TYRE_W_TOL,
                      _dx)
    _nom = drive.tyre(1, dx=_dx)
    for _s in (_big, _nom):
        _s.translate(Vector(0, 0, _dz))
    for _gaps, _tyre, _cover in (
            (worst, _big, drive.cap(1, P.TYRE_W_TOL / 2.0, _dx, _z)),
            (played, _nom, drive.cap(1, 0.0, _dx, _z))):
        for _what, _shape in (("deck 1", deck),
                              ("the foot flange", skirt_flange),
                              ("the guard", _guards["L"])):
            _was = _gaps.get(_what, (1e9, 1e9))
            _gaps[_what] = (min(_was[0], _tyre.distToShape(_shape)[0]),
                            min(_was[1], _cover.distToShape(_shape)[0]))
_gb = _tight(_guards["L"])
_m = P.ISO_METRIC[P.SKIRT_BOLT_M]


def _range(lo, hi):
    return "%.2f-%.2f" % (lo, hi) if hi - lo >= 0.005 else "%.2f" % lo


_infill = 100 * part_mass.SOLID["RearGuard_L"][2]
print("  rear guards        ADR-0032, one a side round each drive tyre, PETG"
      " at %.0f %% infill:" % _infill)
print("                     X %.1f..%.1f, Y %.0f..%.1f, Z %.0f..%.0f, %.3f kg"
      " each" % (_gb.XMin, _gb.XMax, _gb.YMin, _gb.YMax, _gb.ZMin,
                 _gb.ZMax, masses["RearGuard_L"]))
print("    off what turns   top / middle / bottom of the slot, against %.0f:"
      % D.WHEEL_GAP_MIN)
print("                     the tyre %s, the cover %s," % tuple(
    " / ".join("%.2f" % guard_gap[(_w, _set)] for _set, _dz in P.SLOT_SETTINGS)
    for _w in ("Tyre_", "MotorCap_")))
print("                     the inboard end %s" % " / ".join(
    "%.2f" % guard_gap[("MotorCan_", _set)] for _set, _dz in P.SLOT_SETTINGS))
print("    traps            the gap at each edge a finger meets, least-most"
      " along it,")
print("                     top / middle / bottom of the slot, every one reached"
      " from below,")
print("                     some past the guard and some up the strip; past the"
      " guard:")
for _trap in TRAPS_PAST_GUARD:
    print("      %-18s %s" % (_trap, " / ".join(
        _range(*traps[(_trap, _set)]) for _set, _dz in P.SLOT_SETTINGS)))
print("                     up the strip inboard of the tyre, between the motor's"
      " inboard")
print("                     end and the guard's blocks, open from the floor to"
      " the foot")
print("                     flange's top to a probe %s mm across behind the axle"
      " and"
      % " / ".join("%.1f" % strip[(-1, _set)] for _set, _dz in SLOT_ENDS))
print("                     %s ahead, top / bottom of the slot:"
      % " / ".join("%.1f" % strip[(1, _set)] for _set, _dz in SLOT_ENDS))
for _trap in TRAPS_UP_STRIP:
    print("      %-18s %s" % (_trap, " / ".join(
        _range(*traps[(_trap, _set)]) for _set, _dz in P.SLOT_SETTINGS)))
print("                     the tyre turns past each, but the cover past the"
      " wall's pocket")
print("                     and the motor's inboard end past deck 1's inner edge;")
print("                     each held to %.0f, and each goes to the guarding"
      "-standard check" % D.WHEEL_GAP_MIN)
print("                     before the build (docs/validation-plan.md)")
print("    the ledge        its top %.1f under the foot flange, out to the"
      " skirt's inner face;" % P.REAR_GUARD_LEDGE_GAP)
print("                     across the well, the widest opening between them"
      " %.2f, against %.0f" % (max(ledge), D.WHEEL_GAP_MIN))
print("    its wall         %.1f thick beside the tyre, %.1f behind the cover,"
      " %.0f tall;" % (P.REAR_GUARD_WALL - D.PETG_FIT_MM, wall_t, wall_h))
print("                     a side push at mid-span closes its %.2f to the"
      " cover at %.0f N" % (_close, push["pinned"][0]))
print("                     ends pinned, %.0f N fixed, the section at %.0f /"
      " %.0f MPa, over its"
      % (push["fixed"][0], push["pinned"][1], push["fixed"][1]))
print("                     %.0f mm span, PETG at E %.0f MPa, part_mass's"
      " optimistic end:" % (_span, part_mass.E_PETG))
print("                     on the solid %.1f section behind the cover all along,"
      " not the" % wall_t)
print("                     printed one at %.0f %% infill, which these figures do"
      " not bound;" % _infill)
print("                     shell-fixing.py integrates the drawn section, solid"
      " and printed,")
print("                     thicker past the cover's cone, thinner at the back"
      " block's foot;")
if push["fixed"][1] >= PETG_F:
    print("                     fixed, it passes PETG's assumed %.0f MPa, so the"
          " band yields" % PETG_F)
    print("                     before its gap closes; no design load is filed")
else:
    print("                     fixed, it is under PETG's assumed %.0f MPa; no"
          " design load is" % PETG_F)
    print("                     filed")
print("    the fall plane   held at a rolling radius of %.1f, the tyre's %.1f less"
      " an ASSUMED %.1f:" % (P.FALL_R, P.TYRE_D / 2.0, P.TYRE_FALL_ALLOW))
print("                     every point %.2f mm or more inside it, the least"
      " on the cut its"
      % min(_fall[(P.FALL_R, _set)] for _set, _dz in P.SLOT_SETTINGS))
print("                     back follows below its trim; at the foot, top /"
      " middle / bottom")
for _r in (P.FALL_R, P.TYRE_D / 2.0):
    print("                     of the slot, %s at %.1f" % (" / ".join(
        "%.2f" % _fall_foot[(_r, _set)] for _set, _dz in P.SLOT_SETTINGS),
        _r))
print("                     fall-case.py takes the floor at %.1f deg, at %.1f"
      % (math.degrees(P.fall_plane()[0]), P.TYRE_D / 2.0))
print("    its foot         behind the tyre %.2f mm thick, against %.1f"
      % (rear_guard.foot(), P.REAR_GUARD_FOOT_MIN))
print("    its slide        out %.1f mm sideways, the skirt off and the wheel"
      " on at either" % SLIDE_OUT)
print("                     end of its slot: meets %s; the skirt goes on"
      " after it" % (", ".join(sorted(_slide_hit)) or "nothing"))
print("    reserved rooms   it and its fixings stand in %s; the nearest, %s,"
      % (", ".join(_in_room) or "none", _room_near[1]))
print("                     %.1f mm off" % _room_near[0])
print("    its inserts      %d x %s, %.1f long in pockets %.1f deep; each boss"
      " %.1f mm across" % (len(_guard_screws), P.REAR_GUARD_SCREW_M,
                           _ins["le"], _pocket_deep, 2 * rear_guard.BOSS_R))
print("                     inside its block, the least wall round an insert"
      " down its pocket")
print("                     %.2f mm" % min(_walls))
print("    its screws       %d x %s x %d countersunk, flush, filling %.1f mm of"
      " thread," % (len(_guard_screws), P.REAR_GUARD_SCREW_M,
                    fixings.GUARD_LENGTH, fixings.GUARD_ENGAGE))
print("                     the tip %.1f mm short of its pocket's floor; deck"
      " 1's edge"
      % (fixings.GUARD_INSERT["le"] + P.INSERT_MELT
         - fixings.GUARD_TIP[fixings.GUARD_LENGTH]))
print("                     %.1f mm off at least, %.1f x d; the nearest foot"
      % (_screw_edge, _screw_edge / _gm["d"]))
print("                     bolt, %s's, %.2f mm off its countersink's edge"
      " against %.0f," % (_to_foot[1], _to_foot[0] - _csk / 2.0,
                          P.SKIRT_BOLT_EDGE))
print("                     %.2f off its washer and %.2f off its tap in plan;"
      " %d under the"
      % (_to_foot[0] - _csk / 2.0 - P.SKIRT_WASHER_OD / 2.0,
         _to_foot[0] - (_csk + _m["tap"]) / 2.0, _under))
print("                     foot flange, flush under it")
print("    their position   an insert up to %.2f mm off its hole's axis leaves"
      " the shank" % ((_gm["clear"] - _gm["d"]) / 2.0))
print("                     clear in the %.1f hole; the head centres in its"
      " %.1f countersink," % (_gm["clear"], _csk))
print("                     so off by that much it seats up to as much proud")
print("    the inlet        its own solid at its foot covers %.1f cm2 a side,"
      " %.1f both, of"
      % (guard_inlet["L"] / 100.0, sum(guard_inlet.values()) / 100.0))
print("                     the wells' plan inside the foot flange's inner edge,"
      " its pocket")
print("                     counted empty; skirt-thermal.py cuts the band, the"
      " tyre and both")
print("                     motor ends at the wells' narrowest plane, each slot"
      " setting")
print("    at tolerance     the tyre %.0f x %.0f, its cover out with its face,"
      " wherever the"
      % (P.TYRE_D + P.TYRE_D_TOL, P.TYRE_W + P.TYRE_W_TOL))
print("                     slot lets the axle stand near either end, up to %.2f"
      " across it:" % P.SLOT_FIT)
print("                     the least gap from the tyre / its cover to deck 1"
      " %.2f / %.2f," % worst["deck 1"])
print("                     the foot flange %.2f / %.2f and the guard %.2f /"
      " %.2f; printed"
      % (worst["the foot flange"] + worst["the guard"]))
print("                     at the drawing's tolerance, not held")
print("    slot play alone  the nominal tyre / cover there: deck 1 %.2f / %.2f,"
      " the foot" % played["deck 1"])
print("                     flange %.2f / %.2f and the guard %.2f / %.2f"
      % (played["the foot flange"] + played["the guard"]))
print("")

# ------------------------------------------------- deck 1's holes, and its DXF
# Each hole's bolt, as a cylinder of its own diameter through the whole stack
# it clamps, names every part that is not drilled for it yet. Each hole also
# has to keep its edge distance from the deck's outline and stay out of the
# band's reserved slide room. Cable holes come with the parts that need them:
# each motor's lead's, below the bolts', and each front cliff sensor's, held
# with its block above.
deck_holes = [_h for _h in decks.holes() if _h[4] is not None]
lead_holes = [_h for _h in decks.holes() if _h[0].startswith("motor lead")]
cable_holes = [_h for _h in decks.holes() if _h[0].startswith("cliff cable")]
assert len(deck_holes) + len(lead_holes) + len(cable_holes) == len(decks.holes())
# its through profile: the countersinks open the top face, not the bottom
deck_face = flat.bottom_face(deck)
_z_top = P.DECK_Z + P.DECK_T
_stem = P.ISO_METRIC[P.CASTER_BOLT_M]
# The stem's bolt runs on through its washer and nut, and two threads past.
_stem_top = _z_top + _stem["washer_t"] + _stem["nut_m"] + 2 * _stem["pitch"]
# A rear guard's screw passes deck 1 alone and threads into its insert,
# which the joint's record holds.
_stacks = {"caster stem": (P.CASTER_H - casters.CAST_HEAD_T, _stem_top),
           "mast foot": (P.SPINE_Z0 - 1.0, _z_top + P.PLUG_T),
           "spine": (P.SPINE_Z0 - P.TIE_T - 1.0, _z_top),
           "spine stem": (P.SPINE_Z0 - 1.0, _z_top),
           "rear guard": (P.DECK_Z, _z_top)}
_slides = [(x0, x1, y0, y1) for x0, x1, y0, y1, _z0, _z1
           in (P.SLIDE_UNDER, P.SLIDE_CORNER)]
print("  deck 1 holes       %d, each its bolt's ISO 273 medium clearance, %d for"
      " the leads" % (len(deck_holes), len(lead_holes)))
print("                     and %d for the front cliff sensors' cables"
      % len(cable_holes))
_rows = {}
for _what, _x, _y, _d, _bolt in deck_holes:
    _kind = "caster stem" if _what.startswith("caster") else _what
    _z0, _z1 = _stacks[_kind]
    _bolt_d = P.ISO_METRIC[_bolt]["d"]
    _path = Part.makeCylinder(_bolt_d / 2, _z1 - _z0, Vector(_x, _y, _z0))
    _stops = sorted(o.Name for o in parts
                    if o.Name not in families["fixings"]
                    and _path.BoundBox.intersect(o.Shape.BoundBox)
                    and _path.common(o.Shape).Volume > 1.0)
    _edge = deck_face.OuterWire.distToShape(Part.Vertex(_x, _y, P.DECK_Z))[0]
    _in_slides = any(x0 <= _x <= x1 and y0 <= abs(_y) <= y1
                     for x0, x1, y0, y1 in _slides)
    _row = _rows.setdefault(_kind, [0, _d, _bolt, 1e9, set(), False])
    _row[0] += 1
    _row[3] = min(_row[3], _edge / _bolt_d)
    _row[4].update(_stops)
    _row[5] = _row[5] or _in_slides
for _kind in ("caster stem", "mast foot", "spine", "spine stem",
              "rear guard"):
    _n, _d, _bolt, _edge, _stops, _in = _rows[_kind]
    print("    %d x %-5.1f %-12s %-4s edge %.1f x d%s; bolt stopped by %s"
          % (_n, _d, _kind, _bolt, _edge,
             ", IN THE SLIDE ROOM" if _in else "",
             ", ".join(sorted(_stops)) or "nothing"))
print("    the caster stem holes are PENDING THE SELLER: the stem is assumed")
# Each motor's lead comes up through a hole of its own beside the driver's
# end, forward of the spine's pad: nothing stands under it, and the lead's
# room passes through it clear of its edge.
_lead_edge = _lead_clear = 1e9
_under_lead = set()
for _what, _x, _y, _d, _bolt in lead_holes:
    _lead_edge = min(_lead_edge, deck_face.OuterWire.distToShape(
        Part.Vertex(_x, _y, P.DECK_Z))[0])
    _below = Part.makeCylinder(_d / 2, 1.0, Vector(_x, _y, P.DECK_Z - 1.0))
    _under_lead |= set(o.Name for o in parts
                       if o.Name not in families["fixings"]
                       and _below.BoundBox.intersect(o.Shape.BoundBox)
                       and _below.common(o.Shape).Volume > 0.01)
    # in the sheet's thickness, the room's gap to the hole's edge
    _rim = Part.makeCylinder(_d / 2 + 1.0, P.DECK_T, Vector(
        _x, _y, P.DECK_Z)).cut(Part.makeCylinder(_d / 2, P.DECK_T, Vector(
            _x, _y, P.DECK_Z)))
    _room = doc.getObject("Res_MotorLead_" + _what.split()[-1]).Shape.common(
        Part.makeCylinder(_d / 2 + 1.0, P.DECK_T - 1.0,
                          Vector(_x, _y, P.DECK_Z + 0.5)))
    _lead_clear = min(_lead_clear, _room.distToShape(_rim)[0])
assert not _under_lead, "a lead's hole opens over " + ", ".join(
    sorted(_under_lead))
assert _lead_clear > 0, "a lead's room meets its hole's edge"
print("    %d x %-5.1f motor lead  ASSUMED, edge %.0f mm, at X %.1f, Y +-%.0f;"
      " each opens on" % (len(lead_holes), P.LEAD_HOLE_D, _lead_edge,
                          P.LEAD_HOLE[0], P.LEAD_HOLE[1]))
print("                 nothing under the sheet, %.1f mm forward of the spine's"
      " pad and" % (P.LEAD_HOLE[0] - P.LEAD_HOLE_D / 2 - P.SPINE_PAD_X1))
print("                 %.1f off the driver's end, the lead's room %.1f mm"
      " inside its edge" % (P.LEAD_HOLE[1] - P.LEAD_HOLE_D / 2 - P.DRV_Y1,
                            _lead_clear))
print("    %d x %-5.1f cliff cable ASSUMED, at X %.0f, Y +-%.1f, behind each"
      " front cliff" % (len(cable_holes), P.CLIFF_CABLE_D, P.CLIFF_CABLE[0],
                        P.CLIFF_CABLE[1]))
print("                 block; each opens on nothing above or below the sheet")
# The skirt's foot bolts, the pedestal's, the payload's hold-downs and the
# front cliff blocks thread into the sheet itself; their joint records below
# hold each one to the parts it passes and the deck.
deck_taps = decks.taps()
assert len(set((_b, _d) for _w, _x, _y, _d, _b in deck_taps)) == 1
_tap_d = P.ISO_METRIC[P.SKIRT_BOLT_M]["d"]
_tap_edge = min(deck_face.OuterWire.distToShape(
    Part.Vertex(_x, _y, P.DECK_Z))[0] for _w, _x, _y, _d, _b in deck_taps)
_tap_by = [sum(1 for _w, _x, _y, _d, _b in deck_taps if _w.startswith(_k))
           for _k in ("skirt", "lidar", "cliff")]
print("    %d x %-5.1f %s tapped through, edge %.1f x d: %d skirt, %d pedestal,"
      % (len(deck_taps), deck_taps[0][3], P.SKIRT_BOLT_M, _tap_edge / _tap_d,
         _tap_by[0], _tap_by[1]))
# A thread tapped through the sheet opens on nothing past its screw's tip: no
# part stands against deck 1's underside under a tap screwed from above, so
# the spine is cut clear under each tap above it, and nothing on its top over
# a front cliff block's, screwed from below.
_blind = set()
for _w, _x, _y, _d, _b in deck_taps:
    _z = P.DECK_Z + P.DECK_T if _w.startswith("cliff") else P.DECK_Z - 1.0
    _out = Part.makeCylinder(P.ISO_METRIC[_b]["d"] / 2, 1.0,
                             Vector(_x, _y, _z))
    _blind |= set(o.Name for o in parts
                  if o.Name not in families["fixings"]
                  and _out.BoundBox.intersect(o.Shape.BoundBox)
                  and _out.common(o.Shape).Volume > 0.01)
print("                 %d hold-down, %d cliff block; each opens on nothing past"
      % (len(deck_taps) - sum(_tap_by), _tap_by[2]))
print("                 its screw's tip, under the sheet or, from below, over it,")
print("                 the spine cut clear under %d%s"
      % (len(drive.tap_clearances()),
         "" if not _blind else "; NOT: " + ", ".join(sorted(_blind))))
assert not _blind, "a tap through deck 1 is blind under a part"
# What the spine's holes take from its section, for the v3.9 FEA, which
# models them: along each of the pack's rows, a line of taps over the plate,
# over the plate's whole length and over the cross-bar's own; and across it,
# sampled every millimetre along X, the worst. Each is the drilled plate's
# section against the uncut outline's.
_spine = doc.getObject("Spine").Shape
_plain = drive._outline()


def _section(shape, axis, at, span=None):
    """The area of a solid's section square to X or Y at `at`, mm2, over
    `span` along the other axis or all of it."""
    bb = _plain.BoundBox
    if axis == "y":
        x0, x1 = span or (bb.XMin - 1, bb.XMax + 1)
        slab = Part.makeBox(x1 - x0, 0.01, bb.ZLength + 2,
                            Vector(x0, at - 0.005, bb.ZMin - 1))
    else:
        slab = Part.makeBox(0.01, bb.YLength + 2, bb.ZLength + 2,
                            Vector(at - 0.005, bb.YMin - 1, bb.ZMin - 1))
    return shape.common(slab).Volume / 0.01


_bar = (P.AXLE_X - P.SPINE_W / 2, P.AXLE_X + P.SPINE_W / 2)
_row_loss = 1.0 - _section(_spine, "y", P.PACK_POST_Y)     / _section(_plain, "y", P.PACK_POST_Y)
_bar_loss = 1.0 - _section(_spine, "y", P.PACK_POST_Y, _bar)     / _section(_plain, "y", P.PACK_POST_Y, _bar)
_sb = _plain.BoundBox
_across = max((1.0 - _section(_spine, "x", _x) / _section(_plain, "x", _x),
               _x) for _x in (_sb.XMin + 0.5 + _k
                              for _k in range(int(_sb.XLength))))
print("                 along the pack's rows, Y +-%.2f, the spine's holes take"
      " %.1f %% of" % (P.PACK_POST_Y, 100 * _row_loss))
print("                 its section, %.1f %% of the cross-bar's own %.0f mm;"
      " across it, every" % (100 * _bar_loss, P.SPINE_W))
print("                 mm along X, the most, %.1f %%, at X %.0f"
      % (100 * _across[0], _across[1]))

# Each bolt under the spine, and whether a socket reaches its nut from below:
# the socket's room may meet nothing but its own bolt.
_lens = {}
for (_name, _x, _y, _zt, _grip, _size, _head), (_rn, _room, _len, _sz) in zip(
        fixings.spine_bolts(), sockets):
    _hit = sorted(o.Name for o in parts if o.Name != _name
                  and _room.BoundBox.intersect(o.Shape.BoundBox)
                  and _room.common(o.Shape).Volume > 1.0)
    _row = _lens.setdefault((_name.split("_")[0], _size, _len, _grip, _head),
                            [0, set()])
    _row[0] += 1
    _row[1].update(_hit)
for (_kind, _size, _len, _grip, _head), (_n, _hit) in sorted(_lens.items()):
    _text = ("  %-18s %d x %s x %d%s, through %.0f mm; a socket from below "
             "meets %s" % (_kind, _n, _size, _len,
                           "" if _head == "socket" else " " + _head, _grip,
                           ", ".join(sorted(_hit)) or "nothing"))
    print(_text if len(_text) <= 88 else _text.replace(
        "; a socket", ";\n                     a socket"))

# Every joint's record, held to the solids: each bolt's shank meets none of
# the parts it names, its ring meets each of them and nothing else, and its
# head and nut have room - which deck 1's holes above take only as shanks.
print("  fixing library     test joints built: %s; holes line up"
      % ", ".join(fixings.selftest()))
_hosts = [o for o in parts if o.Name not in families["fixings"]]


def _meets(probe, limit):
    return set(o.Name for o in _hosts
               if probe.BoundBox.intersect(o.Shape.BoundBox)
               and probe.common(o.Shape).Volume > limit)


print("  joints             %d recorded, %d fasteners, each on the solids"
      % (len(joint_recs), sum(len(j.at) for j in joint_recs)))
for _j in joint_recs:
    _passed, _stopped, _room = set(), set(), set()
    for _shank, _ring, _head, _tail in fixings.probes(_j):
        if _shank is not None:
            _passed |= _meets(_ring, 0.01)
            _stopped |= _meets(_shank, 0.01)
        for _r in (_head, _tail):
            if _r is not None:
                _room |= _meets(_r, 0.5)
    # a motor's shaft is a part, so its path is the pairwise check's below
    _named = ([_p for _p, _role in _j.parts] if _j.kind != "axle"
              else [])
    _extra = sorted(n for n in _passed
                    if not any(fixings.matches(p, n) for p in _named))
    _missed = [p for p in _named
               if not any(fixings.matches(p, n) for n in _passed)]
    _verdict = []
    if _stopped:
        _verdict.append("stopped by " + ", ".join(sorted(_stopped)))
    if _extra:
        _verdict.append("also passes " + ", ".join(_extra))
    if _missed:
        _verdict.append("misses " + ", ".join(_missed))
    print("    %-14s %2d x %-3s %-6s %-7s at %-7s %s"
          % (_j.name, len(_j.at), _j.size, _j.kind, _j.cls, _j.step,
             "; ".join(_verdict) or ("lined up through %d parts"
                                     % len(_named) if _named
                                     else "the motor's shaft, a part")))
    print("    %-14s head and nut room %s"
          % ("", "meets " + ", ".join(sorted(_room)) if _room else "clear"))

# Each drawn fastener, head, washer, nut and the length it was drawn at,
# meets no part its joint does not name: the probes above take the shank
# alone, and the pairwise check passes a small overlap.
_strays, _drawn = {}, 0
for _j in joint_recs:
    if not _j.drawn or _j.kind == "axle":
        continue
    _named = [_p for _p, _role in _j.parts]
    for _n in families["fixings"]:
        if _n.split("_")[0] != _j.name:
            continue
        _drawn += 1
        _hit = sorted(n for n in _meets(doc.getObject(_n).Shape, 0.5)
                      if not any(fixings.matches(p, n) for p in _named))
        if _hit:
            _strays.setdefault(_j.name, set()).update(_hit)
print("  drawn fasteners    %d, each meeting only its joint's parts%s"
      % (_drawn, "" if not _strays else "; NOT: " + "; ".join(
          "%s meets %s" % (k, ", ".join(sorted(v)))
          for k, v in sorted(_strays.items()))))
assert not _strays, "a drawn fastener stands in a part its joint does not name"

# Every part is held by a joint: one that passes it, one that carries it
# without passing it (fixings.CARRIED), or deck 1's hold-downs (ADR-0026).
# What none holds is open; fastener-scheme.py lists it.
held = {}
for _o in _hosts:
    for _j in joint_recs:
        if any(fixings.matches(_p, _o.Name) for _p, _role in _j.parts):
            held.setdefault(_o.Name, set()).add(_j.name)
    for _p, _k in fixings.CARRIED.items():
        if fixings.matches(_p, _o.Name):
            held.setdefault(_o.Name, set()).add(_k)
for _n, _ks in hold_downs.HELD.items():
    held.setdefault(_n, set()).update(_ks)
_unheld = [o.Name for o in _hosts if o.Name not in held]
print("  held by no joint   %d parts:" % len(_unheld))
for _line in textwrap.wrap(", ".join(_unheld), 66):
    print("                     " + _line)
for _p, _why in sorted(fixings.OPEN.items()):
    _names = [n for n in _unheld if fixings.matches(_p, n)]
    assert _names, "fixings.OPEN names %s, which a joint now holds" % _p
    for _line in textwrap.wrap("%s, each: %s" % (" and ".join(_names), _why),
                               66):
        print("                     " + _line)

# ADR-0026: every item on deck 1 that has a mass is held by a joint above,
# through its own parts to the deck.
_by_name = dict((j.name, j) for j in joint_recs)
_items = [n for n in families["payload"] if masses.get(n)]
assert sorted(_items) == sorted(hold_downs.HELD), \
    "deck 1's items and their hold-downs differ: %s" % _items
print("  hold-downs         each of deck 1's %d items held into its thread:"
      % len(_items))
for _n in _items:
    print("    %-18s %s" % (_n, ", ".join(
        "%d x %s" % (len(_by_name[_k].at), _k) for _k in hold_downs.HELD[_n])))

# ADR-0025: the segments go on before the top plug, slid down loose onto
# deck 2 so that its cross bolts can go in above them, then each is slid up
# to its place. Every pad clears what it slides past, and lowered, the stack
# must stand under those bolts' heads and meet nothing on by then.
_LATER = ("MastCover_", "MastChannel_", "DepthCam_", "D435")
_later = set(families["head"] + families["tilt_fork"])
_on = [o for o in _hosts
       if not o.Name.startswith(_LATER) and o.Name not in _later]
_cross = next(j for j in joint_recs if j.name == "ForkCrossBolt")
_heads_z = min(h.BoundBox.ZMin for _s, _r, h, _t in fixings.probes(_cross))
_z, _drops, _lowered_hit, _slide_gap = P.WAIST_Z0, [], set(), 1e9
_lowered = {}
for _i, (_z0, _z1) in enumerate(mast.cover_segments()):
    _seg = doc.getObject("MastCover_%d" % (_i + 1)).Shape
    _slide_gap = min(_slide_gap, _seg.distToShape(
        doc.getObject("Column").Shape)[0], _seg.distToShape(
        doc.getObject("MastRivnuts").Shape)[0])
    _low = _seg.copy()
    _low.translate(Vector(0, 0, _z - _z0))
    _lowered["MastCover_%d" % (_i + 1)] = _low
    _drops.append(_z0 - _z)
    _lowered_hit |= set(o.Name for o in _on
                        if _low.BoundBox.intersect(o.Shape.BoundBox)
                        and _low.common(o.Shape).Volume > 0.01)
    _z += _z1 - _z0
print("  cover segments     each clears the column and its rivnuts by %.2f mm"
      " as it slides" % _slide_gap)
print("                     slid down %.0f to %.0f mm onto deck 2, the stack's"
      " top %.1f mm" % (min(_drops), max(_drops), _heads_z - _z))
print("                     under the top plug's cross-bolt heads; lowered,"
      " it meets %s" % (", ".join(sorted(_lowered_hit)) or "nothing"))
assert _heads_z > _z, "the lowered cover stands over the top plug's bolts"

# The D435 pitches on its tongue through the bracket's whole range, set up and
# then locked: camera and tongue together must meet nothing at any step, and
# the camera's nearest approach to what stands round it is printed.
_CAM = ("DepthCam_D435", "D435Tongue")
_cam = [doc.getObject(n).Shape for n in _CAM]
_round = [doc.getObject(n) for n in ("D435Bracket", "MastCover_%d"
                                     % P.MAST_COVER_N, "ColumnTopPlug")]
_hit, _near = set(), (1e9, None, None)
_lo, _hi = P.D435_PITCH
for _deg in [_lo + k * 5.0 for k in range(int((_hi - _lo) / 5.0) + 1)]:
    _posed = [sensors.d435_pose(s, _deg) for s in _cam]
    for _s in _posed:
        _hit |= set(o.Name for o in _hosts
                    if o.Name not in _CAM
                    and _s.BoundBox.intersect(o.Shape.BoundBox)
                    and _s.common(o.Shape).Volume > 0.01)
    for _o in _round:
        _d = _posed[0].distToShape(_o.Shape)[0]
        if _d < _near[0]:
            _near = (_d, _o.Name, _deg)
print("  D435 pitch         %.0f to %.0f deg down, set up and locked; camera"
      " and tongue" % (_lo, _hi))
print("                     meet %s; the camera comes nearest %s, %.2f mm,"
      % (", ".join(sorted(_hit)) or "nothing", _near[1], _near[0]))
print("                     at %.0f deg" % _near[2])

# Step 3.10: every fastener goes in along its axis, and a tool reaches it
# through nothing on by its joint's step (tool_paths.py). A part is on from
# the first step a joint that passes it is made at, or else one that carries
# it, or fixings.PLACED's step; one no joint holds is on from the start, but
# the head's, whose fixing is Phase 4's. At its own step a joint has all on
# but its record's `off`, and a fastener through a part that is off is off.
_step_at = dict((s, k) for k, s in enumerate(fixings.STEPS))
_joint_of = dict((fixings.DRAWN_AS.get(j.name, j.name), j) for j in joint_recs)


def placed_at(name):
    """The index of the step a part goes on at: -1 from the start, None
    after every step."""
    if name in families["fixings"] and name.split("_")[0] in _joint_of:
        return _step_at[_joint_of[name.split("_")[0]].step]
    for _p, _s in fixings.PLACED.items():
        if fixings.matches(_p, name):
            return _step_at[_s]
    passed = [_step_at[j.step] for j in joint_recs
              if any(fixings.matches(p, name) for p, _role in j.parts)]
    carried = [_step_at[_by_name[k].step] for k in held.get(name, ())]
    if passed or carried:
        return min(passed or carried)
    return None if name in families["head"] else -1


_placed = dict((o.Name, placed_at(o.Name)) for o in parts)


def _is_off(j, name):
    """Is `name` still to go on when joint j is made?"""
    if any(fixings.matches(p, name) for p in j.off):
        return True
    k = _joint_of.get(name.split("_")[0]) if name in families["fixings"] \
        else None
    return bool(k) and any(fixings.matches(o, p) for o in j.off
                           for p, _role in k.parts)


def _on_at(step, j=None, own=None):
    """(name, shape) of every part on at `step`, as joint j finds it."""
    s, out = _step_at[step], []
    for o in parts:
        at = _placed[o.Name]
        if o.Name == own or at is None or at > s:
            continue
        if j is not None and at == s and _is_off(j, o.Name):
            continue
        low = _step_at["slide"] <= s < _step_at["cover"]
        out.append((o.Name, _lowered[o.Name] if low and o.Name in _lowered
                    else o.Shape))
    return out


def _own(j, i):
    """The drawn solid of joint j's fastener i: the one of its name nearest
    where it stands."""
    names = [n for n in families["fixings"]
             if n.split("_")[0] == fixings.DRAWN_AS.get(j.name, j.name)]
    at = Part.Vertex(Vector(*j.at[i][:3]))
    return min(names, key=lambda n: doc.getObject(n).Shape.distToShape(
        at)[0]) if names else None


_reach, _unreached, _n_fast = {}, [], 0
for _j in sorted(joint_recs, key=lambda j: _step_at[j.step]):
    _row = _reach.setdefault(_j.name, {"step": _j.step, "head": {},
                                       "nut": {}})
    for _i in range(len(_j.at)):
        _n_fast += 1
        _mine = _own(_j, _i) if _j.drawn else None
        if _j.name in fixings.BENCH:
            _obs = [(o.Name, o.Shape) for o in parts if o.Name != _mine and (
                any(fixings.matches(p, o.Name) for p, _r in _j.parts)
                or _j.name in held.get(o.Name, ()))]
        else:
            _obs = _on_at(_j.step, _j, _mine)
        _ends = []
        if _mine and _j.kind not in ("stem", "axle"):
            _top, _n = tool_paths.head_top(_j, _i)
            _len = max((v.Point - _top).dot(_n)
                       for v in doc.getObject(_mine).Shape.Vertexes)
            _hit = tool_paths.meets(tool_paths.insertion(_j, _i, _len), _obs)
            if _hit:
                _unreached.append("%s goes in through %s" % (_mine, _hit))
        if _j.kind not in ("stem", "axle"):
            _ends.append(("head", tool_paths.head_tools(_j, _i)))
        if _j.kind in ("nut", "stem", "axle"):
            _ends.append(("nut", tool_paths.nut_tools(_j, _i)))
        for _end, _tools in _ends:
            _what, _met = tool_paths.first_clear(_tools, _obs)
            if _what is None:
                _unreached.append("%s %d's %s: every tool meets %s"
                                  % (_j.name, _i + 1, _end, ", ".join(_met)))
                continue
            _row[_end][_what] = _row[_end].get(_what, 0) + 1
        if _j.kind == "captive":
            _in = fixings.NUTS_IN.get(_j.name, _j.step)
            _hit = tool_paths.meets(tool_paths.nut_path(_j, _i),
                                    _on_at(_in, own=_mine))
            if _hit:
                _unreached.append("%s %d's nut carried in meets %s"
                                  % (_j.name, _i + 1, _hit))
            else:
                _what = "carried in at %s" % _in
                _row["nut"][_what] = _row["nut"].get(_what, 0) + 1
print("  tool paths         %d fasteners, each going in along its axis, and a"
      " tool" % _n_fast)
print("                     reaching it through nothing on at its step "
      "(tools ASSUMED):")
print("                     a driver %.0f or %.0f mm, its handle %.0f across;"
      " an L-key swung %.0f deg;"
      % (tool_paths.DRIVERS + (tool_paths.HANDLE[0], tool_paths.KEY_SWING)))
print("                     a ball end to %d deg off; a spanner swung %.0f deg;"
      " the driver's screws" % (tool_paths.BALL_TILT,
                                tool_paths.SPANNER_SWING))
print("                     on ledges %.1f mm wide past its housing"
      % P.DRV_LEDGE)
for _name, _row in _reach.items():
    for _end in ("head", "nut"):
        if _row[_end]:
            print("    %-14s %-8s %-4s %s" % (
                _name if _end == "head" or not _row["head"] else "",
                _row["step"] if _end == "head" or not _row["head"] else "",
                _end, "; ".join("%s x %d" % kv
                                for kv in sorted(_row[_end].items()))))
for _end in ("head", "nut"):
    _by_tool = {}
    for _row in _reach.values():
        for _what, _k in _row[_end].items():
            _what = _what.split(" at ")[0]
            _by_tool[_what] = _by_tool.get(_what, 0) + _k
    print("    %-4s totals      %s" % (_end, "; ".join(
        "%s %d" % kv for kv in sorted(_by_tool.items(),
                                      key=lambda kv: -kv[1]))))
for _line in _unreached:
    print("    NOT REACHED: " + _line)
assert not _unreached, "a fastener no tool reaches at its step"
# The check has to be able to fail: a driver straight down onto a skirt
# foot bolt meets the seat of its own panel.
_skirt = _by_name["SkirtBolt"]
_canary = tool_paths.meets(next(tool_paths.head_tools(_skirt, 0))[1],
                           _on_at(_skirt.step, _skirt, _own(_skirt, 0)))
print("                     a driver straight down onto %s meets %s"
      % (_own(_skirt, 0), _canary))
assert _canary and _canary.startswith("BaseSkirt_"), "the tool check sees nothing"

# Everything fitted after the skirt is lowered in past its seat: the room
# over each such part's plan, up to the seat's top, meets no panel.
_panels = [o for o in parts if o.Name.startswith("BaseSkirt_")]
_past_seat = set()
for _o in parts:
    _b = _o.Shape.BoundBox
    if (_placed[_o.Name] is None or _placed[_o.Name] <= _step_at["skirt"]
            or _b.ZMax >= P.SKIRT_Z1 - 1e-6):
        continue
    _drop = Part.makeBox(_b.XLength, _b.YLength, P.SKIRT_Z1 + 1 - _b.ZMax,
                         Vector(_b.XMin, _b.YMin, _b.ZMax))
    _past_seat |= set(p.Name for p in _panels
                      if _drop.common(p.Shape).Volume > tool_paths.TOUCH)
print("  after the skirt    every part fitted later comes down past its seat%s"
      % ("" if not _past_seat else "; NOT: " + ", ".join(sorted(_past_seat))))
assert not _past_seat, "a part fitted after the skirt meets its seat going in"
print("")

# ------------------------------ the driver, its leads and the column's cables
# ADR-0033: the driver across the robot in front of the base plug, each
# channel's end facing its own motor, the right one's carrying RES. Its
# upright clears the plug's flange; deck 2 closes over its top plugs; the
# air round it is printed, no more; the room for each motor's lead, for the
# wires at its ends and for the column's cables round them holds nothing;
# the base plug's front cross bolts, which it stands in front of, are taken
# for service with the cables' rooms counted; and it is taken out the way
# it would be.
_DRV_OWN = ("Driver_", "DriverBracket", "DriverBolt_", "DriverFootBolt_")
_DRV_BODY = ("Driver_ZLAC8015D", "Driver_Terminals")
# The cables' rooms, which a tool or a part moving must not cross: every
# reserved room but a socket's, which is a tool's own.
_cables = [(o.Name, o.Shape) for o in doc.Objects
           if o.Name.startswith("Res_") and not o.Name.startswith(
               "Res_Socket_")]


def _nearest(shape, skip, reach=40.0, among=None):
    """The part nearest a shape, but those named or prefixed in `skip`, as
    (mm, name), looking `reach` round it, among `among` or every part."""
    box = shape.BoundBox
    box.enlarge(reach)
    pool = among if among is not None else [(o.Name, o.Shape) for o in parts]
    return min([(shape.distToShape(s)[0], n) for n, s in pool
                if not n.startswith(skip)
                and box.intersect(s.BoundBox)] or [(reach, "nothing")])


# Which end carries RES, from the drawn solid: the connector over the
# blocked hole is at one end only, and that end must face the right motor.
_drv = doc.getObject("Driver_ZLAC8015D").Shape
(_ra, _rb), (_rd0, _rd1), (_ru0, _ru1) = P.DRV_HOLE_CONN
# a point in the connector clear of the housing, on its ledge
_res_at = dict((_e, hold_downs.drv_point(
    abs(hold_downs.DRV_END_U[_e] - (_ra + P.DRV_LEDGE) / 2),
    P.DRV_FLANGE_T + (_ru0 + _ru1) / 2, P.DRV_H - (_rd0 + _rd1) / 2))
    for _e in ("L", "R"))
_res_end = [_e for _e, _p in _res_at.items() if _drv.isInside(_p, 1e-6, True)]
_tyre_y = dict((_s, doc.getObject("Tyre_" + _s).Shape.BoundBox.Center.y)
               for _s in ("L", "R"))
_ends = dict((_e, payload.channel_end(_e)) for _e in ("L", "R"))
assert _res_end == ["R"] and _res_at["R"].y * _tyre_y["R"] > 0, \
    "the drawn RES connector is not at the end facing the right motor"
assert all(_ends[_s].y * _tyre_y[_s] > 0 for _s in _ends), \
    "a channel's end of the driver faces the other motor"
_bracket = doc.getObject("DriverBracket").Shape
_plug_gap = _bracket.distToShape(doc.getObject("ColumnBasePlug").Shape)[0]
_over = doc.getObject("Driver_Terminals").Shape.distToShape(
    doc.getObject("Deck2").Shape)[0]
_over_body = doc.getObject("Deck2").Shape.BoundBox.ZMin - _drv.BoundBox.ZMax
_drv_all = _drv.fuse(doc.getObject("Driver_Terminals").Shape)
_drv_near = _nearest(_drv_all, _DRV_OWN + ("ColumnBasePlug", "Deck1",
                                           "Deck2"))
# the air round it: the nearest part beyond each end, but its own
_beyond = {}
for _e, _sy in SIDES:
    _beyond[_e] = _nearest(_drv_all, _DRV_OWN, 80.0, [
        (o.Name, o.Shape) for o in parts
        if (o.Shape.BoundBox.YMin > P.DRV_Y1 - 1e-6 if _sy > 0
            else o.Shape.BoundBox.YMax < P.DRV_Y0 + 1e-6)])
_web_end = P.DRV_HOLE_IN + P.DRV_WEB_EXT - P.ISO_METRIC[P.HOLD_M]["d"] / 2
_web_top = P.DRV_WEB_OVER - P.ISO_METRIC[P.HOLD_M]["d"] / 2
print("  driver ZLAC8015D   across the robot, ADR-0033: X %.0f..%.0f, Y %.0f..%.0f,"
      % (P.DRV_X0, P.DRV_X1, P.DRV_Y0, P.DRV_Y1))
print("                     its base facing the base plug; the left channel's end"
      " at Y %+.0f" % _ends["L"].y)
print("                     faces the left motor, and the right's, at Y %+.0f,"
      " the right: its" % _ends["R"].y)
print("                     drawn RES connector is at that end")
print("    its upright      %.1f mm off the base plug's flange, its web %.0f past"
      " each end, a" % (_plug_gap, P.DRV_WEB_EXT))
print("                     foot %.0f thick back from each beside the flange,"
      " each on %d %s x %d;" % (P.DRV_FOOT_T,
                              len(hold_downs.driver_foot_bolts()) // 2,
                              P.HOLD_M, fixings.FOOT_LENGTH))
print("                     its threads %.2f mm from its ends and %.2f under"
      " its top, holed %.0f" % (_web_end, _web_top, P.DRV_WEB_TOOL_D))
print("                     on the base plug's upper front cross bolts' axes")
print("    its top plugs    J3, J4 and J5, %.1f of the %.0f from deck 1 to"
      " deck 2, which" % (P.DRV_H + P.DRV_CONN,
                          P.DECK2_Z0 - P.DECK_Z - P.DECK_T))
print("                     stands %.2f mm over them and %.1f over its body;"
      " right-angle plugs," % (_over, _over_body))
print("                     ASSUMED, their wires back over the upright into"
      " the column's cables'")
print("                     room")
print("    the air round it %.1f mm to %s in front, %.1f to %s past its left"
      % (_drv_near[0], _drv_near[1], _beyond["L"][0], _beyond["L"][1]))
print("                     end and %.1f to %s past its right; its back on its"
      " upright's"
      % (_beyond["R"][0], _beyond["R"][1]))
print("                     windowed web; no air path is checked")
assert _plug_gap > 0 and _over > 0

# Each motor's lead: its room holding nothing - it meets the driver only at
# its plugs - with what stands nearest it but the shaft it leaves, deck 1
# and the driver's body; each of the jacket's legs holding the bends at its
# ends, at LEAD_BEND_R, which its room is drawn round; and its route's length
# from the shaft's end to the terminal block's U, V and W and to the encoder
# header's mouth, its corners square and with the jacket's bent. Its loop
# room for the slack stands clear of the casters' sweep.
_lead_fouls, _lead_rows, _bend_spare = [], [], (1e9, None)
for _side, _sy in SIDES:
    _name = "Res_MotorLead_" + _side
    _room = doc.getObject(_name).Shape
    _run, _branch = P.motor_lead_route(_sy)
    _jacket = P.lead_jacket(_sy)
    _signal = _jacket + _branch[1:]
    _lead_fouls += [_n for _n in _fouls(_name, _room)]
    for _k, (_need, _has) in enumerate(P.bend_room(_jacket, P.LEAD_BEND_R)):
        _bend_spare = min(_bend_spare, (_has - _need, _k))
    _rooms_near = min((_room.distToShape(r.Shape)[0], r.Name)
                      for r in doc.Objects if r.Name.startswith("Res_")
                      and r.Name != _name)
    _bent = (P.route_length(_jacket)
             - P.route_length(_jacket, P.LEAD_BEND_R))
    _sweep = min(_room.distToShape(s)[0] for s in sweeps)
    _lead_rows.append((_side, P.route_length(_run), P.route_length(_signal),
                       _bent, _nearest(_room, ("Deck1", "Axle_") + _DRV_BODY),
                       _rooms_near, _sweep))
assert not _lead_fouls, "a motor lead's room holds " + ", ".join(_lead_fouls)
assert _bend_spare[0] >= -1e-6, \
    "a leg of a motor lead's jacket is too short for its bends"
assert min(_row[6] for _row in _lead_rows) > 0, \
    "a motor lead's room stands in a caster's sweep"
_r0 = P.motor_lead_route(1)[0]
_turn = 2 * math.pi * P.LEAD_BEND_R
print("  motor leads        RESERVED, not drawn: a %.0f mm room round each"
      " route, ASSUMED," % P.LEAD_ROOM_D)
print("                     the jacket's corners bent at %.0f, ASSUMED: out of"
      " the shaft at" % P.LEAD_BEND_R)
print("                     X %.0f, Y +-%.0f, Z %.1f, inboard to Y +-%.0f,"
      " climbing at %.0f deg" % (_r0[0][0], _r0[0][1], _r0[0][2],
                                 P.LEAD_LANE_Y, P.LEAD_CLIMB_DEG))
print("                     to Z %.0f, 1 mm under the spine, on %d clips a side"
      " at X %s;" % (P.LEAD_LANE_Z, len(P.LEAD_CLIP_X),
                     ", ".join("%.0f" % _x for _x in P.LEAD_CLIP_X)))
print("                     forward to X %.1f, out at %.0f deg and up the middle"
      " of its hole" % (_r0[3][0], P.LEAD_JOG_DEG))
print("                     beside the driver's end to the split, Z %.1f; its"
      " slack in a loop" % _r0[5][2])
print("                     room %.0f across and %.0f deep under deck 1, one"
      " turn at the bend" % (P.LEAD_LOOP_D, P.LEAD_LOOP_T))
print("                     %.1f mm; each fouls %s;" % (
    _turn, ", ".join(_lead_fouls) or "nothing"))
print("                     each leg of the jacket holds its bends, the least"
      " with %.1f mm" % _bend_spare[0])
print("                     to spare; the route to the terminal block's U, V"
      " and W and to the")
print("                     encoder header's mouth, corners square, what the"
      " jacket's bends")
print("                     take off it, what stands nearest but the shaft,"
      " deck 1 and the")
print("                     driver's body, the nearest reserved room, and the"
      " casters' sweep:")
for _side, _pw, _sig, _bent, _near, _rnear, _sweep in _lead_rows:
    print("    %s     %.1f / %.1f mm, %.1f; %s %.2f, %s %.1f, sweep %.1f" % (
        {"L": "the left's ", "R": "the right's"}[_side], _pw, _sig, _bent,
        _near[1], _near[0], _rnear[1], _rnear[0], _sweep))

# The wires from the driver's ends' other places: the supply's at the left
# end, the brake resistor's at the right, each between the end and its
# lead's rise.
_end_rows = []
for _name, _boxes in P.driver_end_rooms():
    _room = doc.getObject(_name).Shape
    _f = _fouls(_name, _room)
    assert not _f, "%s holds %s" % (_name, ", ".join(_f))
    _end_rows.append((_name[len("Res_Driver"):],
                      min((_room.distToShape(r.Shape)[0], r.Name)
                          for r in doc.Objects if r.Name.startswith("Res_")
                          and r.Name != _name),
                      _nearest(_room, _DRV_BODY)))
print("  the driver's ends  RESERVED: the supply's DC and GND at the left end,"
      " ASSUMED, forward")
print("                     to the power block's rear face, and RES's at the"
      " right, forward to")
print("                     the driver's front, the resistor not placed; each"
      " fouls nothing:")
for _what, _rnear, _near in _end_rows:
    print("    %-16s nearest room %s %.1f mm, part %s %.1f" % (
        _what, _rnear[1], _rnear[0], _near[1], _near[0]))

# The column's cables, from the shroud's front window round the driver's
# ends to the PC and the power block, and forward over the upright to the
# driver's top plugs.
_cable = doc.getObject("Res_ColumnCables").Shape
_cable_fouls = _fouls("Res_ColumnCables", _cable)
assert not _cable_fouls, "the column's cables' room holds " + ", ".join(
    _cable_fouls)
_cb = _cable.BoundBox
_cable_web = _cable.distToShape(_bracket)[0]
_cable_near = _nearest(_cable, ("MastShroud",) + _DRV_OWN)
print("  column's cables    RESERVED, not drawn: from the shroud's front window,"
      " Z %.0f..%.0f," % (P.COL_WIN_Z0, P.COL_WIN_Z1))
print("                     across behind the upright, X %.0f..%.0f, Y +-%.0f,"
      " round each end" % (_cb.XMin, P.DRV_X0 - P.DRV_WEB_T, P.COL_CABLE_Y))
print("                     %.0f off it to X %.0f, and over the upright to the"
      " top plugs; fouls"
      % (P.COL_CABLE_OFF, _cb.XMax))
print("                     %s; the upright %.2f mm under it; nearest but the"
      " shroud and the" % (", ".join(_cable_fouls) or "nothing", _cable_web))
print("                     driver, %s, %.1f mm" % (_cable_near[1],
                                                   _cable_near[0]))
assert _cable_web >= 2.0 - 1e-6, "the upright's top chafes the column's cables"

# The base plug's front cross bolts, which the driver stands in front of,
# for service rather than assembly: they go in before it, at the mast step.
# Every part is on and the cables are in their rooms; failing that, the
# driver off its upright, which it slides off forward once the mini PC's
# stack is out, since deck 2 stands over it; failing that, its upright out
# too. Deck 2 stays on: the mast cover stands on it.
_pcb = _by_name["PlugCrossBolt"]
_OFF = (("everything on", ()),
        ("the driver off", ("Driver_", "DriverBolt_")),
        ("its upright off too", _DRV_OWN))
_service, _unserviced = {}, []
for _i, _a in enumerate(_pcb.at):
    if _a[3] > -0.5:
        continue
    _mine = _own(_pcb, _i)
    for _when, _off in _OFF:
        _what, _met = tool_paths.first_clear(
            tool_paths.head_tools(_pcb, _i),
            [(o.Name, o.Shape) for o in parts if o.Name != _mine
             and not (_off and o.Name.startswith(_off))] + _cables)
        if _what is not None:
            _k = (_pcb.at[_i][2], _when, _what)
            _service[_k] = _service.get(_k, 0) + 1
            break
    else:
        _unserviced.append("%s: every tool meets %s" % (_mine, ", ".join(_met)))
print("    the base plug's  front cross bolts, for service, deck 2 on and the"
      " cables in")
print("                     their rooms:")
for (_z, _when, _what), _k in sorted(_service.items()):
    print("                     at Z %.0f, with %s, %s x %d" % (_z, _when, _what,
                                                              _k))
for _line in _unserviced:
    print("    NOT REACHED: " + _line)

# Taking the driver out: the mini PC's stack out, the driver's plugs and
# screws out, it slides forward off its upright until it clears deck 2's
# front edge, then lifts out with the front lid plates and the LiDAR off.
# Each step meets no part on by then and no cables' room.
_PC_STACK = ("MiniPC", "ControlShelf", "ShelfPlate", "ShelfBolt_")
_LIFTED = ("BaseLid_", "Lidar", "LidSleeves", "LidBolt_")
_slide = math.ceil(doc.getObject("Deck2").Shape.BoundBox.XMax
                   - _drv_all.BoundBox.XMin) + 1.0
_lift = math.ceil(P.LID_Z1 - _drv_all.BoundBox.ZMin) + 1.0
_sweep_hit = set()
for _phase, _steps, _skip in (
        ("slide", [Vector(_slide * _k / 12.0, 0, 0) for _k in range(13)],
         _PC_STACK),
        ("lift", [Vector(_slide, 0, _lift * _k / 12.0) for _k in range(13)],
         _PC_STACK + _LIFTED)):
    _obs = [(o.Name, o.Shape) for o in parts
            if not o.Name.startswith(_DRV_OWN[:1] + ("DriverBolt_",) + _skip)
            ] + [(n, s) for n, s in _cables
                 if not n.startswith(("Res_MotorLead_", "Res_DriverSupply",
                                      "Res_DriverRES"))]
    for _v in _steps:
        _moved = _drv_all.copy()
        _moved.translate(_v)
        _hit = tool_paths.meets(_moved, _obs)
        if _hit:
            _sweep_hit.add("%s, %s" % (_phase, _hit))
print("    taking it out    the mini PC's stack out and its plugs and screws"
      " out, it slides")
print("                     %.0f mm forward off its upright, clear of deck 2's"
      " front edge, and" % _slide)
print("                     lifts %.0f with the front lid plates and the LiDAR"
      " off: it meets %s"
      % (_lift, "; ".join(sorted(_sweep_hit)) or "nothing"))
assert not _sweep_hit, "the driver does not come out: " + "; ".join(
    sorted(_sweep_hit))

# The pack's rows: each station's pack, tray, bars, pads and posts, moved
# there, meets nothing, and the CG's lead over the drive axle each gives.
_pack_own = set(hold_downs.PACK_GROUP) | set(
    n for n in families["fixings"] if n.startswith("PackBolt_"))
_pack_kg = sum(masses[n] for n in _pack_own)
_stations = []
for _s in P.PACK_STATIONS:
    _dx = _s - P.PACK_X_REAR
    _hit, _gap = set(), (1e9, None)
    for _n in sorted(_pack_own):
        _sh = doc.getObject(_n).Shape.copy()
        _sh.translate(Vector(_dx, 0, 0))
        for _o in parts:
            # a post's screw stands in deck 1's tap at every station
            if _o.Name in _pack_own or (_n.startswith("PackBolt_")
                                        and _o.Name == "Deck1"):
                continue
            if (_sh.BoundBox.intersect(_o.Shape.BoundBox)
                    and _sh.common(_o.Shape).Volume > TOUCH):
                _hit.add(_o.Name)
        if not _n.startswith("PackBolt_"):
            # on deck 1's top, so what stands under it does not count
            _near = _nearest(_sh, tuple(_pack_own) + ("Deck1", "Spine"))
            _gap = min(_gap, _near)
    _stations.append((_s, _hit, _gap,
                      cg_x - P.AXLE_X + _pack_kg * _dx / m_tot))
_pack_hits = sorted(set(n for _s, h, _g, _l in _stations for n in h))
assert not _pack_hits, "the pack at a station meets " + ", ".join(_pack_hits)
_taps = len(hold_downs.PACK_ROWS)
print("  pack rows          %d taps, %d a side at Y +-%.2f, X %.0f..%.0f, %.0f mm"
      " apart; its bars" % (_taps, _taps // 2, P.PACK_POST_Y,
                            P.PACK_ROW_X[0], P.PACK_ROW_X[-1],
                            P.PACK_ROW_PITCH))
print("                     %.0f and %.0f in from its rear end; %.2f kg moves,"
      " and at each" % (P.PACK_BAR_IN + (_pack_kg,)))
print("                     station it meets nothing:")
for _s, _hit, _gap, _lead in _stations:
    print("    X %-6.0f         the CG %.1f mm ahead of the axle; nearest %s"
          " %.1f mm%s" % (_s, _lead, _gap[1], _gap[0],
                          ", drawn" if _s == P.PACK_X_REAR else ""))

# The preview flat patterns, as decisions.py sets them, each read back and
# held to the face it came from. None is for cutting until Phase 7 releases
# it: deck 1's caster holes are assumed and go on a layer of their own, with
# the front cliff sensors' cable holes, which wait on a sensor, and the cliff
# blocks' taps on one of their own beside it, as every tap is drilled rather
# than cut. A hole smaller than its plate is thick is drilled rather than cut
# (ADR-0016) and goes on DRILL.
PENDING, DRILL, CSK, TAP = "PENDING", "DRILL", "COUNTERSINK", "TAP"
PENDING_TAP = "PENDING_TAP"
if not os.path.isdir(paths.FLAT):
    os.makedirs(paths.FLAT)


def flat_pattern(fname, face, holes, thick, note, marks=()):
    """Write one part's DXF, read it back against its face, and print what
    it holds. holes are (x, y, diameter, layer); a layer of None is cut, or
    drilled where the plate is thicker than the hole. marks are circles
    that open nothing in the face, (x, y, diameter, layer), such as a
    countersink's diameter on the face it opens."""
    layers = [(x, y, d, lay or (DRILL if d < thick else D.DXF_CUT_LAYER))
              for x, y, d, lay in holes]
    drawing = dxf.Drawing(D.DXF_VERSION, D.DXF_UNITS)
    for name, colour in ((D.DXF_CUT_LAYER, 1), (DRILL, 5), (PENDING, 30),
                         (PENDING_TAP, 40), (CSK, 3), (TAP, 4), ("NOTE", 7)):
        drawing.layer(name, colour)

    def on(x, y, d):
        for hx, hy, hd, lay in layers:
            if math.hypot(x - hx, y - hy) < 1e-3 and abs(d - hd) < 1e-6:
                return lay
        return None

    flat.entities(face, drawing, D.DXF_CUT_LAYER, on)
    for x, y, d, lay in marks:
        drawing.circle(lay, (x, y), d / 2.0)
    box = face.BoundBox
    drawing.text("NOTE", (box.XMin, box.YMin - 30.0), 8.0, note)
    path = os.path.join(paths.FLAT, fname)
    drawing.save(path)
    pieces, cutouts, counts = flat.check(path, face, layers, D.DXF_VERSION,
                                         D.DXF_UNITS, D.DXF_CUT_LAYER, marks)
    print("  %-18s %s, %s: %d pieces on %s, %d cut-out%s besides the"
          % (fname, D.DXF_VERSION, D.DXF_UNITS, pieces, D.DXF_CUT_LAYER,
             cutouts, "" if cutouts == 1 else "s"))
    print("                     outline, each at the face's area; every hole at"
          " the")
    line = "model's centre:"
    for k, (d, lay, n) in enumerate(counts):
        item = "%d x %.1f on %s%s" % (n, d, lay, "," if k < len(counts) - 1
                                      else "")
        if len(line) + len(item) + 1 > 51:
            print("                     " + line)
            line = item
        else:
            line += " " + item
    print("                     " + line)


_sinks = [(_x, _y, P.COUNTERSUNK[_s]["csk_d"], CSK)
          for _x, _y, _s in decks.countersinks()]
_tap = P.ISO_METRIC[P.SKIRT_BOLT_M]
# The caster stems' holes wait on the seller, and the front cliff sensors'
# cable holes on a cliff sensor: each on PENDING, cut; the front cliff blocks'
# taps wait on it too, on PENDING_TAP, drilled and tapped.
_pending = ("caster", "cliff")
flat_pattern("deck1-v3.dxf", deck_face,
             [(_x, _y, _d, PENDING if _w.startswith(_pending) else None)
              for _w, _x, _y, _d, _b in deck_holes + lead_holes + cable_holes]
             + [(_x, _y, _d, PENDING_TAP if _w.startswith(_pending) else TAP)
                for _w, _x, _y, _d, _b in deck_taps],
             P.DECK_T,
             "deck1-v3 PREVIEW - DO NOT CUT. Layer PENDING: the caster stem "
             "holes, which wait on the seller, and the front cliff sensors' "
             "cable holes, which wait on a cliff sensor. Layer PENDING_TAP: "
             "the front cliff blocks' taps, which wait on it too, drilled and "
             "tapped as layer TAP. %sLayer TAP: drill %.1f and tap %s x %.1f "
             "through."
             % ("Layer COUNTERSINK: after cutting, countersink those holes "
                "90 deg to that diameter on the top face. " if _sinks else "",
                _tap["tap"], P.SKIRT_BOLT_M, _tap["pitch"]), _sinks)
flat_pattern("spine-v3.dxf", flat.top_face(doc.getObject("Spine").Shape),
             [(_x, _y, _d, None) for _x, _y, _d in drive.spine_holes()]
             + [(_x, _y, _d, TAP) for _x, _y, _d in drive.clip_taps()],
             P.SPINE_T,
             "spine-v3 PREVIEW - DO NOT CUT. The T-spine (ADR-0031), "
             "computed, not tested: the v3.9 base FEA sets its final size. "
             "Layer TAP: drill %.1f and tap %s x %.1f through, for the "
             "motors' leads' clips."
             % (P.ISO_METRIC[P.LEAD_CLIP_M]["tap"], P.LEAD_CLIP_M,
                P.ISO_METRIC[P.LEAD_CLIP_M]["pitch"]))
# A dropout stands in the XZ plane; turned flat, its face's Y is the model's Z.
_drop = doc.getObject("Dropout_L").Shape.copy()
_drop.rotate(Vector(0, 0, 0), Vector(1, 0, 0), -90.0)
flat_pattern("dropout-v3.dxf", flat.top_face(_drop),
             [(_x, _z, _d, None) for _x, _z, _d in drive.dropout_holes()],
             P.BRK_T,
             "dropout-v3 PREVIEW - DO NOT CUT. Two off: the left and the "
             "right are the same plate.")
print("                     - PREVIEWS, not to be cut")
print("")

# ---------------------------------------------------- what the LiDAR can see
# A 360-degree scanner, but only where the robot's own body lets it look - and
# a blind rear arc is the arc Nav2 reverses into during its recovery
# behaviour. Bin the circle at one degree and mark what each object hides.
LIDAR_XY = (P.LIDAR_X, 0.0)

blocked = [None] * 360
for o in parts:
    if o.Name.startswith(("Lidar",) + TURNS + ("Axle_",)):
        continue
    bb = o.Shape.BoundBox
    if not (bb.ZMin <= P.SCAN_Z <= bb.ZMax):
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

# What a cliff warning is: only the gap from the floor spot each sensor
# looks at back to the front contact patches - and each caster's wheel
# trails its pivot whichever way it last rolled, so that patch stands
# CASTER_TRAIL behind the pivot driving forward, beside it after a turn and
# ahead of it after a reverse (params.cliff_warning()). A stop is set
# against it only at params.SIM_STOP_A, the sim's, and that is arithmetic.
# The rear tyres brake alone; at the sim's ASSUMED grip the most they can
# stop the modelled robot at is the grip's share of the weight left on them.
_lever = P.FRONT_SUPPORT_X - cg_x
_base = P.FRONT_SUPPORT_X - P.AXLE_X
_grip_a = P.SIM_GRIP * 9.81 * _lever / (_base + P.SIM_GRIP * cg_z)
assert P.SIM_STOP_A <= _grip_a < 9.81 * st["has_front"] / cg_z, \
    "the sim's stop is past the tyres' grip, or tips the robot forward"


def stops_in(warn_mm, a):
    """The speed a stop at `a` after params.TOF_LATENCY ends inside a
    warning, m/s: arithmetic, not a limit."""
    warn = warn_mm / 1000.0
    return a * (-P.TOF_LATENCY + math.sqrt(P.TOF_LATENCY ** 2 + 2 * warn / a))


_floor = P.cliff_floor(P.CLIFF_AIM_SET)
_patches = (("trailing", P.CASTER_F - P.CASTER_TRAIL),
            ("sideways", P.CASTER_F), ("leading", P.CASTER_F + P.CASTER_TRAIL))
assert abs(_patches[0][1] - P.FRONT_SUPPORT_X) < 1e-9
_warns = [_floor - x for _n, x in _patches]
print("  cliff sensors      turned %.0f deg forward, each meets the floor at X %.1f:"
      % (P.CLIFF_AIM_SET, _floor))
print("                     the warning, ahead of the front casters' contact"
      " patches,")
print("                     %s mm with the casters %s,"
      % (" / ".join("%.1f" % w for w in _warns),
         " / ".join(_n for _n, _x in _patches)))
print("                     the patches at X %s"
      % " / ".join("%.0f" % x for _n, x in _patches))
print("    a stop           at params.SIM_STOP_A, %.2f m/s2, the drawn model's"
      " hardest in the sim" % P.SIM_STOP_A)
print("                     at an ASSUMED tyre grip of %.1f, after %.0f ms of ASSUMED"
      " latency," % (P.SIM_GRIP, P.TOF_LATENCY * 1000))
print("                     ends inside those from %s m/s: arithmetic,"
      % " / ".join("%.2f" % stops_in(w, P.SIM_STOP_A) for w in _warns))
print("                     NOT a safe speed; the %.2f m/s cruise cap stands"
      " (decisions." % D.CRUISE_CAP_MS)
print("                     CRUISE_CAP_MS)")
print("    the tyres        the rear pair alone, at that grip, stop the modelled"
      " robot at")
print("                     no more than %.2f m/s2, the CG %.1f mm behind the"
      " front patches" % (_grip_a, _lever))
print("                     and %.1f up, %.0f from them to the axle"
      % (cg_z, _base))
print("")
print("  lidar A1M8         X %.0f, scan plane Z %.0f, waist slot Z %.0f-%.0f"
      % (LIDAR_XY[0], P.SCAN_Z, P.WAIST_Z0, P.MAST_COVER_Z0))
print("  clear arc          %d deg of 360, longest run %d deg  %s"
      % (clear, longest, "OK" if clear >= 300 else "BLIND SPOT"))
for n, d in sorted(hidden.items(), key=lambda kv: -kv[1]):
    print("  blocked by         %-22s %d deg" % (n, d))
print("")
# One fixed tube standing in the base plug: above the plug's upper cross
# bolts it is a cantilever carrying the head at its tip. A wobbling head is a
# telepresence fault, not just an aesthetic one - the camera rides on it.
col_len = COL_Z1 - P.COL_Z0
free_len = COL_Z1 - P.COL_FREE_Z0
_bore = P.COL_SIDE - 2 * P.COL_WALL
i_col = (P.COL_SIDE ** 4 - _bore ** 4) / 12.0                           # mm^4
k_col = 3 * P.MATERIALS[mast.COL_MAT]["e_mpa"] * i_col / free_len ** 3  # N/mm
# 0.23 of a cantilever's own mass acts at its tip, for the first mode
head_kg = sum(masses[n] for n in MOVES_WITH_HEAD)
f_col = math.sqrt(k_col * 1000.0
                  / (head_kg + 0.23 * free_len / 1000.0 * mast.COL_KG_PER_M)
                  ) / (2 * math.pi)

print("  column             Z %.0f - %.0f  (%.0f long, %.0f sq x %.0f wall)"
      % (P.COL_Z0, COL_Z1, col_len, P.COL_SIDE, P.COL_WALL))
print("                     free above the base plug's cross bolts: %.1f mm"
      % free_len)
print("  column material    %s, %.2f kg" % (mast.COL_MAT, masses["Column"]))
print("  head               Z %.0f, tilt %+.0f to %+.0f deg - the only joint"
      % (P.HEAD_Z, HEAD_TILT[0], HEAD_TILT[1]))
print("  column stiffness   %.1f N/mm, %.1f mm head sway at %.1f m/s2, "
      "%.1f Hz first mode"
      % (k_col, head_kg * COLLISION_A / k_col, COLLISION_A, f_col))
print("  depth cam Z        %.0f  (on the column, %s)"
      % (P.DEPTH_CAM_Z,
         "fixed" if P.DEPTH_CAM_Z <= COL_Z1 else "ABOVE THE COLUMN"))
print("  head swept radius  %.0f mm  (base %.0f)"
      % (math.hypot(P.HEAD_L / 2, P.HEAD_W / 2), swept))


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
        s.rotate(Vector(0, 0, P.HEAD_Z), Vector(0, 1, 0), a)
        d = s.distToShape(other)[0]
        if d < best[0]:
            best = (d, a)
    return best


fork = doc.getObject("TiltFork").Shape
fork_gap, fork_at = head_sweep_clearance(fork)
assert fork_gap >= P.FORK_SWEEP_MIN
print("  head sweep         clears TiltFork by %.2f mm at %+.1f deg"
      % (fork_gap, fork_at))
# The arms stand FORK_GAP beside the head at every angle, so the whole-fork
# figure can hide the plate - and the plate is what the sweep closes on.
plate_top = COL_Z1 + P.FORK_PLUG_T + P.FORK_FLANGE_T
plate = fork.common(Part.makeBox(
    2 * P.FORK_FLANGE, 2 * P.FORK_FLANGE, plate_top - COL_Z1,
    Vector(-P.FORK_FLANGE, -P.FORK_FLANGE, COL_Z1)))
plate_gap, plate_at = head_sweep_clearance(plate)
print("  head sweep         clears the fork plate by %.2f mm at %+.1f deg"
      % (plate_gap, plate_at))
print("")
ABOVE = (("Column",)
         + tuple("Mast%s_%d" % (kind, i + 1) for kind in ("Cover", "Channel")
                 for i in range(P.MAST_COVER_N))
         + ("HeadShell", "Display_7in", "HeadSpeaker", "HeadCamera",
            "TiltServo", "TiltFork", "ColumnTopPlug", "ForkSleeves"))
top_kg = sum(masses[n] for n in ABOVE)
top_mom = sum(masses[n] * COM[n] for n in ABOVE)
print("  head height sweep")
print("  column + head are %.0f%% of the mass and %.0f%% of the moment."
      % (100 * top_kg / m_tot, 100 * top_mom / (m_tot * cg_z)))
print("  'needs' is the support that head height demands, for a %.0f deg tip"
      % TIP_ANG_MIN)
print("  and the rigid-wall stop; the CG has %.0f to the side edge, %.0f to"
      % (st["has_side"], st["has_rear"]))
print("  the rear and %.0f in front (after %.0fmm of caster trail, from the"
      % (st["has_front"], P.CASTER_TRAIL))
print("  CG's X %+.1f; a taller head shifts that a little)." % st["cg_x"])
print("  %-9s %-7s %-6s %-6s %-11s %-11s %s"
      % ("head mm", "CG mm", "side", "rear", "needs tip", "needs front", ""))
# The spare at the TALLEST row, printed rather than left as a subtraction of
# two figures the sweep has already rounded to the millimetre.
_tall = stability(1800.0)
print("  at 1800 the front support spare is %.1f mm of %.0f"
      % (_tall["has_front"] - _tall["need_front"], _tall["has_front"]))
for h in range(1200, 1801, 100):
    r = stability(float(h))
    steady = min(r["has_side"], r["has_rear"]) >= r["need_tip"]
    if steady and r["has_front"] >= r["need_front"]:
        verdict = "ok"
    elif steady and r["has_front"] >= P.wall_stop_need(r["cg"], soft_a):
        verdict = "only with the bumper"
    elif steady:
        verdict = "short in front"
    else:
        verdict = "tips under %.0f deg" % TIP_ANG_MIN
    print("  %-9d %-7.0f %-6.1f %-6.1f %-11s %-11s %s"
          % (h, r["cg"], r["side"], r["rear"], "%.0f mm" % r["need_tip"],
             "%.0f mm" % r["need_front"], verdict))
print("=" * 62)

# -------------------------------------------- draw the CG, don't just print it
# The CG is the single point the whole robot balances about, so mark it in the
# model. The ball is the balance point; the disc is the height plane it sits
# on, cutting the robot so the split between what is above it and what is
# below is visible at a glance. That split is the whole rule: lightening a
# part ABOVE the disc lowers the CG, below it RAISES it. No figure is quoted
# in this comment on purpose: a figure in a comment is one nothing checks.
#
# Built last, after every check has run, and named Ref_ so none of them can
# see it - see is_part() above.
CG_BALL_R = 30.0
CG_DISC_R = 260.0       # inside the swept radius, so the camera is unmoved
solid("Ref_CGPlane", Part.makeCylinder(CG_DISC_R, 2.0, Vector(0, 0, cg_z - 1)))
solid("Ref_CGBall", Part.makeSphere(CG_BALL_R, Vector(cg_x, 0, cg_z)))

# --- the two data files every study reads, in v3's own folder.
_stamp = __import__("datetime").date.today().isoformat()
# What this model was built FROM, so a study can be told its data is older
# than the parameters it is reading. A date could not say that; see paths.py.
_inputs = paths.model_fingerprint("v3", P, part_mass, D)
# Its own folder by name, not paths.PRINT_GEOMETRY: that is whichever model
# the studies read, and v3's build must write v3's files whatever that is.
_geometry, _volumes = paths.model_files("v3")
if not os.path.isdir(paths.V3_OUT):
    os.makedirs(paths.V3_OUT)
_source = "build-layout-v3.py"
# Centroids to 0.01 mm and masses to 0.1 g. At 0.1 mm the CG print-plan.py
# sums back from this file landed 0.01 mm off the build's own, and every tip
# angle downstream of the two disagreed in its last digit; at 1 g the model's
# hundred-odd screws of a gram or two lost 7 g between them.
with open(_geometry, "w") as _f:
    json.dump({"_source": _source, "_built": _stamp,
               "_inputs": _inputs,
               "_note": "typed_kg is the literal a part carries beside the "
                        "mass rule in part_mass.py. It is inert - kept so "
                        "the two can be compared.",
               "families": families,
               "assembly": [list(s) for s in fixings.ASSEMBLY],
               "joints": [dict(j._asdict(), count=len(j.at))
                          for j in joint_recs],
               "held": {n: sorted(held[n]) for n in sorted(held)},
               "reach": _reach,
               "parts": {n: dict({"cm3": round(g["cm3"], 2),
                                  "cm2": round(g["cm2"], 2),
                                  "cm2_h": round(g["cm2_h"], 2),
                                  "bbox": g["bbox"],
                                  "solids": g["solids"],
                                  "tight": g["tight"],
                                  "kg": round(masses.get(n, 0.0), 4),
                                  "x": round(COMX.get(n, 0.0), 2),
                                  "z": round(COM.get(n, 0.0), 2)},
                                 **({"pieces": g["pieces"]}
                                    if "pieces" in g else {}),
                                 **({"foot_on_deck": g["foot_on_deck"]}
                                    if "foot_on_deck" in g else {}),
                                 **({"typed_kg": typed[n]}
                                    if n in typed else {}))
                         for n, g in sorted(geom.items())}},
              _f, indent=1)
with open(_volumes, "w") as _f:
    json.dump({"_source": _source, "_built": _stamp,
               "_inputs": _inputs,
               "parts": {n: {"kg": round(masses.get(n, 0.0), 4),
                             "cm3": round(g["cm3"], 2),
                             "x": round(COMX.get(n, 0.0), 2),
                             "z": round(COM.get(n, 0.0), 2)}
                         for n, g in sorted(geom.items())}},
              _f, indent=1)

# --- robot-frames.json: the frames and the footprint ROS takes, relative to
# base_footprint, the floor under the drive axle's middle, about which v3
# turns (the chassis plan's step v3.7). Each frame is read off the solid it
# is on and held to params.py; build-layout-v3.md gives the schema.
def _ros(p):
    """A model point as metres from base_footprint, along REP 103's axes."""
    return [round((p.x - P.AXLE_X) / 1000.0, 6) + 0.0,
            round(p.y / 1000.0, 6) + 0.0, round(p.z / 1000.0, 6) + 0.0]


def _axis_of(shape, radius, along):
    """A point on the axis of a solid's cylindrical face of `radius` that
    runs along `along`."""
    for f in shape.Faces:
        s = f.Surface
        if (isinstance(s, Part.Cylinder) and abs(s.Radius - radius) < 1e-6
                and abs(abs(s.Axis.dot(along)) - 1.0) < 1e-9):
            return s.Center
    raise ValueError("no cylinder of radius %g along %s" % (radius, along))


def _face_of(shape, n):
    """The centre of a solid's plane face whose outward normal is n."""
    def facing(f):
        u0, u1, v0, v1 = f.ParameterRange
        return f.normalAt((u0 + u1) / 2, (v0 + v1) / 2).dot(n)
    f = max((f for f in shape.Faces if isinstance(f.Surface, Part.Plane)),
            key=facing)
    assert facing(f) > 1.0 - 1e-9
    return f.CenterOfMass


def _rad(deg):
    return round(math.radians(deg), 6)


def _held_to(p, x, y, z):
    assert (p - Vector(x, y, z)).Length < 1e-3, "a frame is off params.py"
    return p


frames = {}


def _frame(name, p, rpy, status, rng, source):
    frames[name] = {"parent": "base_footprint", "xyz": _ros(p),
                    "rpy": [round(a, 6) + 0.0 for a in rpy], "status": status,
                    "range": rng, "from": source}


_wheel = dict((_s, _tight(doc.getObject("Tyre_" + _s).Shape).Center)
              for _s in ("L", "R"))
_frame("base_link", _held_to((_wheel["L"] + _wheel["R"]) * 0.5, P.AXLE_X, 0.0,
                          P.AXLE_Z), (0, 0, 0), "selected", None,
       "Tyre_L and Tyre_R: the middle of their axle")
_lidar = doc.getObject("Lidar_A1M8").Shape
_c = _axis_of(_lidar, P.LIDAR_HEAD_R, Vector(0, 0, 1))
_frame("lidar", _held_to(Vector(_c.x, _c.y, _lidar.BoundBox.ZMin + P.LIDAR_BEAM),
                      P.LIDAR_X, 0.0, P.SCAN_Z), (0, 0, 0), "owned", None,
       "Lidar_A1M8: its head's axis on the scan plane, params.LIDAR_BEAM over"
       " its feet")
_c = _axis_of(doc.getObject("D435Bracket").Shape,
              P.ISO_METRIC[P.D435_BOLT_M]["clear"] / 2, Vector(0, 1, 0))
_frame("d435", _held_to(Vector(_c.x, 0.0, _c.z), P.D435_PIVOT_X, 0.0,
                     P.D435_PIVOT_Z), (0, 0, 0), "owned",
       {"pitch": [_rad(a) for a in P.D435_PITCH]},
       "D435Bracket: its pivot's bore; drawn level")
# The camera's mount, its tripod thread on its bottom face, where the
# camera's own description fixes it; drawn level, it swings with the pitch
# about the pivot above.
_t = P.thread(P.D435_TRIPOD)
_cam = doc.getObject("DepthCam_D435").Shape
_c = _axis_of(_cam, _t["tap"] / 2, Vector(0, 0, 1))
_frame("d435_bottom_screw", _held_to(
    Vector(_c.x, _c.y, _cam.BoundBox.ZMin), P.D435_X0 + P.D435_L / 2, 0.0,
    P.DEPTH_CAM_Z - P.D435_H / 2), (0, 0, 0), "owned",
    {"pitch": [_rad(a) for a in P.D435_PITCH]},
    "DepthCam_D435: its tripod thread's axis on its bottom face, drawn level;"
    " it swings with the pitch about d435, its pivot")
for _tag, _px, _py, _deg in P.TOF_RING:
    _t, _b = math.radians(P.TOF_TILT), math.radians(_deg)
    _p = _face_of(doc.getObject("ToF_" + _tag).Shape, Vector(
        math.cos(_b) * math.cos(_t), math.sin(_b) * math.cos(_t),
        -math.sin(_t)))
    assert abs(_p.z - P.TOF_Z) < 1e-3
    _frame({"F": "tof_front", "B": "tof_rear"}[_tag], _p,
           (0, _t, math.atan2(math.sin(_b), math.cos(_b))), "selected", None,
           "ToF_%s: its outward face" % _tag)
# A cliff sensor's x runs down its axis, so its pitch is a right angle less
# its aim; the range is what a reprinted block may take. Each is at its
# face's centre: the front pair's on their bodies, the rear pair's on the
# front pair's body hung in their reserved room, aimed as the front pair,
# backward.
_cliff_range = {"pitch": [_rad(90.0 - P.CLIFF_AIM[1]),
                          _rad(90.0 - P.CLIFF_AIM[0])]}
_a = math.radians(P.CLIFF_AIM_SET)
for _tag, _sy in SIDES:
    _fx, _fz = P.cliff_face(P.CLIFF_AIM_SET)
    _frame("cliff_front_" + _tag.lower(), _held_to(_face_of(
        doc.getObject("Cliff_" + _tag).Shape,
        Vector(math.sin(_a), 0, -math.cos(_a))), _fx, _sy * P.CLIFF_Y, _fz),
        (0, math.pi / 2 - _a, 0), "placeholder", _cliff_range,
        "Cliff_%s: its face, turned params.CLIFF_AIM_SET forward" % _tag)
for _tag, _sy in SIDES:
    _fx, _fz = P.cliff_face(P.CLIFF_AIM_SET, P.REAR_CLIFF_X, P.REAR_CLIFF_Z,
                            back=True)
    _frame("cliff_rear_" + _tag.lower(), _held_to(_face_of(
        sensors.rear_cliff_body(_sy, P.CLIFF_AIM_SET),
        Vector(-math.sin(_a), 0, -math.cos(_a))), _fx, _sy * P.REAR_CLIFF_Y,
        _fz), (0, math.pi / 2 - _a, math.pi), "reserved", _cliff_range,
        "Res_CliffRear_%s: the front pair's body hung in it, its face turned"
        " params.CLIFF_AIM_SET backward" % _tag)
for _n, _x0, _y0 in casters.STATIONS:
    _c = _axis_of(doc.getObject("CasterSwivel_" + _n).Shape,
                  P.CASTER_BOLT_D / 2, Vector(0, 0, 1))
    _frame("caster_" + _n[-1].lower(), _held_to(Vector(_c.x, _c.y, P.CASTER_H),
                                             _x0, _y0, P.CASTER_H),
           (0, 0, 0), "placeholder", {"yaw": [-round(math.pi, 6),
                                              round(math.pi, 6)]},
           "CasterSwivel_%s: its stem's bore, at its mounting face; the stem "
           "version and its station are ASSUMED" % _n)
for _s, _sy in SIDES:
    _frame("wheel_" + _s.lower(), _held_to(_wheel[_s], P.AXLE_X,
                                        _sy * P.TRACK / 2, P.AXLE_Z),
           (0, 0, 0), "selected", None, "Tyre_%s: its axle" % _s)
_c = _axis_of(doc.getObject("TiltFork").Shape, P.FORK_BORE_D / 2,
              Vector(0, 1, 0))
_frame("head_tilt", _held_to(Vector(_c.x, 0.0, _c.z), 0.0, 0.0, P.HEAD_Z),
       (0, 0, 0), "placeholder", {"pitch": [_rad(a) for a in HEAD_TILT]},
       "TiltFork: its bearing's bore; the range params.HEAD_TILT as the build"
       " turns the head")
_frame("imu", doc.getObject("ControlShelf").Shape.CenterOfMass, (0, 0, 0),
       "not placed", None, "ControlShelf: the reserved box params.SHELF_Z1"
       " lists it in")


# Each slot setting turns the chassis about the front contact patches,
# params.FRONT_SUPPORT_X with the casters trailing, until the drive axle, set
# that far up the slot, stands its wheel's radius over the floor: base_link's
# height and the chassis's pitch, nose down positive. Sideways or leading,
# the casters' patches stand farther forward and the same setting pitches it
# less.
def _slot_turn(patch_x, dz):
    span = patch_x - P.AXLE_X
    return (math.acos(P.AXLE_Z / math.hypot(span, P.AXLE_Z + dz))
            - math.atan2(span, P.AXLE_Z + dz)), span


slots = {}
for _set, _dz in P.SLOT_SETTINGS:
    _turn, _span = _slot_turn(P.FRONT_SUPPORT_X, _dz)
    slots[_set] = {"base_link_z": round((P.AXLE_Z * math.cos(_turn) - _span
                                         * math.sin(_turn)) / 1000.0, 6),
                   "pitch": round(-_turn, 6) + 0.0}
_dz_top = max(_dz for _set, _dz in P.SLOT_SETTINGS)
_heading_pitch = [(_n, abs(math.degrees(_slot_turn(_x, _dz_top)[0])))
                  for _n, _x in _patches]

# The footprint at rest: the plan of every part and of the band's rooms -
# where it moves, its tails' travel, its slides, springs and guides - the
# base's outline, which every part stands inside, and the upward faces of
# each room, which it stands under. The polygon runs round that plan grown
# by FOOTPRINT_TOL, at a chord of the same, so it holds every arc whole.
# The build holds every part, every room and the casters' swing inside it,
# and params.nav_footprint() round it.
FOOTPRINT_TOL = 0.05
_band_rooms = [(n, s) for n, s in reserved if n.startswith("Res_Band")]
_slabs = [shapes.outline(0.0, 0.0, 1.0)]
for _n, _s in _band_rooms:
    for _f in _s.Faces:
        if (isinstance(_f.Surface, Part.Plane)
                and _f.normalAt(0, 0).z > 1.0 - 1e-9):
            _f = _f.copy()
            _f.translate(Vector(0, 0, -_f.BoundBox.ZMin))
            _slabs.append(_f.extrude(Vector(0, 0, 1.0)))
_plan = _slabs[0].multiFuse(_slabs[1:]).removeSplitter()
_floor_face = [f for f in _plan.Faces if f.normalAt(0, 0).z < -0.5]
assert len(_floor_face) == 1, "the plan is not one outline"
# grown with its corners met square, so no corner adds a sliver of an arc
_grown = _floor_face[0].makeOffset2D(FOOTPRINT_TOL, 2, False, False, False)
_edges = _grown.OuterWire.OrderedEdges
_pts = []
for _i, _e in enumerate(_edges):
    _q = _e.discretize(Deflection=FOOTPRINT_TOL)
    # each edge's points in the wire's own order: from the last point, or
    # for the first edge, towards the next edge
    if _pts:
        _flip = (_q[-1] - _pts[-1]).Length < (_q[0] - _pts[-1]).Length
    else:
        _next = [v.Point for v in _edges[1].Vertexes]
        _flip = (min((_q[0] - p).Length for p in _next)
                 < min((_q[-1] - p).Length for p in _next))
    for _p in (_q[::-1] if _flip else _q):
        if not _pts or (_p - _pts[-1]).Length > 1e-3:
            _pts.append(_p)
if (_pts[0] - _pts[-1]).Length <= 1e-3:
    _pts.pop()
_area = sum(a.x * b.y - b.x * a.y for a, b in zip(_pts, _pts[1:] + _pts[:1]))
if _area < 0:
    _pts.reverse()
_k = _pts.index(max(_pts, key=lambda p: (round(p.x, 6), -p.y)))
_pts = _pts[_k:] + _pts[:_k]
_prism = Part.Face(Part.makePolygon(_pts + _pts[:1])).extrude(
    Vector(0, 0, 3000.0))
_prism.translate(Vector(0, 0, -1000.0))
_inside_rects = ((P.BASE_XR + P.CORNER_RR, P.BASE_XF - P.CORNER_RF, P.BASE_Y),
                 (P.BASE_XR, P.BASE_XF, P.BASE_Y - P.CORNER_RF))
_outside = []
for _n, _s in ([(o.Name, o.Shape) for o in parts] + _band_rooms
               + [("the casters' swing", s) for s in sweeps]):
    _bb = _s.BoundBox
    if any(x0 <= _bb.XMin and _bb.XMax <= x1 and max(-_bb.YMin, _bb.YMax) <= y
           for x0, x1, y in _inside_rects):
        continue
    if _s.cut(_prism).Volume > TOUCH:
        _outside.append(_n)
assert not _outside, "the footprint at rest leaves out " + ", ".join(_outside)
_at_rest = [[round((p.x - P.AXLE_X) / 1000.0, 6) + 0.0,
             round(p.y / 1000.0, 6) + 0.0] for p in _pts]
_nav = P.nav_footprint()
_nav_face = Part.Face(Part.makePolygon(
    [Vector(1000.0 * x + P.AXLE_X, 1000.0 * y, 0) for x, y in _nav + _nav[:1]]))
_rest_face = Part.Face(Part.makePolygon(
    [Vector(1000.0 * x + P.AXLE_X, 1000.0 * y, 0)
     for x, y in _at_rest + _at_rest[:1]]))
assert _rest_face.cut(_nav_face).Area < 1e-6, \
    "params.nav_footprint() does not enclose the footprint at rest"
deck_r = max(math.hypot(p.x - P.AXLE_X, p.y)
             for e in deck.Edges for p in e.discretize(Distance=0.5))
footprint = {"at_rest": _at_rest, "nav": _nav,
             "turning_radius": {"deck": round(deck_r / 1000.0, 6),
                                "casters": round(swept_cast / 1000.0, 6),
                                "band": round(band_r / 1000.0, 6)}}
with open(paths.ROBOT_FRAMES, "w") as _f:
    json.dump({"_source": _source, "_built": _stamp,
               "_inputs": _inputs,
               "_note": "Computed from the model, not measured. Every frame "
                        "is in base_footprint with the slot at its middle "
                        "setting; rpy is roll, pitch and yaw about the fixed "
                        "axes, REP 103's, so pitch is nose down positive. A "
                        "sensor's x is the way it looks: the ToF's out of "
                        "its face, a cliff sensor's down its axis. A range "
                        "is what its mount lets that rpy take: a cliff "
                        "block reprinted, the D435 pitched at commissioning, "
                        "a caster swivelling. d435_bottom_screw, the "
                        "camera's mount, is drawn level and swings with that "
                        "pitch about d435, its pivot. status: owned is in "
                        "hand; selected is chosen and not yet bought; "
                        "placeholder is drawn but not chosen, or chosen and "
                        "drawn at an assumed station; reserved is room kept "
                        "for a part; not placed is a part with no place yet. "
                        "The LiDAR's yaw is not filed, "
                        "so its x is the model's. head_tilt's range is "
                        "params.HEAD_TILT as the build turns the head about "
                        "+Y; which end looks up is the tilt drive's to fix. "
                        "slot_settings: the chassis turned about the front "
                        "casters' contact patches with the casters trailing, "
                        "params.FRONT_SUPPORT_X, until the "
                        "drive axle, set that far up its slot, stands its "
                        "wheel's radius over the floor; base_link's height "
                        "and the chassis's pitch there. The casters %s, "
                        "the top and bottom settings pitch it %s deg. "
                        "footprint: at_rest is the plan of every part and "
                        "of the bumper band's reserved rooms, the band at "
                        "rest with its tails' travel and its guides, the "
                        "casters' swing inside it, at a %.2f mm chord "
                        "outside every arc; nav is params.nav_footprint(), "
                        "a coarse polygon %.1f mm outside it, for a "
                        "navigation stack; turning_radius is how far each "
                        "reaches from the drive axle's middle."
                        % (" / ".join(_n for _n, _p in _heading_pitch),
                           " / ".join("%.2f" % _p for _n, _p
                                      in _heading_pitch),
                           FOOTPRINT_TOL, P.NAV_PAD),
               "units": {"length": "m", "angle": "rad"},
               "axes": "x forward, y left, z up (ROS REP 103)",
               "origin": "base_footprint: the floor under the middle of the "
                         "drive axle, the dropout slot at its middle "
                         "setting",
               "slot_settings": slots,
               "frames": frames,
               "footprint": footprint},
              _f, indent=1)
print("  data files       out/v3/print-geometry.json, model-volumes.json and"
      " robot-frames.json")
print("                   rewritten")
print("  robot frames       %d, from base_footprint, the floor under the drive"
      " axle's middle," % len(frames))
print("                     the slot at its middle setting; mm and deg, nose down"
      " positive:")
for _name, _f in frames.items():
    _x, _y, _z = (1000.0 * _v for _v in _f["xyz"])
    _r, _p, _w = (math.degrees(_v) for _v in _f["rpy"])
    _rng = ""
    if _f["range"]:
        (_k, (_lo, _hi)), = _f["range"].items()
        _rng = ", range %s %.1f..%.1f" % (_k, math.degrees(_lo),
                                          math.degrees(_hi))
    print("    %-17s X %6.1f Y %6.1f Z %6.1f, pitch %4.1f yaw %5.1f%s; %s"
          % (_name, _x, _y, _z, _p, _w, _rng, _f["status"]))
print("    slot settings  top / middle / bottom: base_link Z %s mm, pitch %s deg,"
      % (" / ".join("%.2f" % (1000.0 * slots[_s]["base_link_z"])
                    for _s, _dz in P.SLOT_SETTINGS),
         " / ".join("%+.2f" % math.degrees(slots[_s]["pitch"])
                    for _s, _dz in P.SLOT_SETTINGS)))
print("                   the casters trailing; %s, the ends pitch it %s deg"
      % (" / ".join(_n for _n, _p in _heading_pitch),
         " / ".join("%.2f" % _p for _n, _p in _heading_pitch)))
_xs = [p[0] for p in _at_rest]
_ys = [p[1] for p in _at_rest]
print("    footprint      at rest: %d points, X %.1f..%.1f, Y +-%.1f mm, the plan"
      " of every" % (len(_xs), 1000 * min(_xs), 1000 * max(_xs),
                     1000 * max(_ys)))
print("                   part and the band's rooms, %.2f mm outside every arc;"
      " every" % FOOTPRINT_TOL)
print("                   part, every room and the casters' swing stand inside"
      " it")
_xs = [p[0] for p in _nav]
_ys = [p[1] for p in _nav]
print("    nav            %d points, X %.1f..%.1f, Y +-%.1f mm,"
      " params.nav_footprint(), %.1f mm"
      % (len(_xs), 1000 * min(_xs), 1000 * max(_xs), 1000 * max(_ys),
         P.NAV_PAD))
print("                   outside it, round it")
print("    turning radius deck %.1f, casters %.1f, band %.1f mm"
      % tuple(1000.0 * footprint["turning_radius"][_k]
              for _k in ("deck", "casters", "band")))

print("  CG marker          Ref_CGBall at X %+.1f Z %.0f, Ref_CGPlane r %.0f"
      % (cg_x, cg_z, CG_DISC_R))
print("")

out = os.path.join(paths.CAD, NAME + ".FCStd")
doc.saveAs(out)

# Make it open visibly, see fcstd_gui.py.
bb = model_bbox(doc)
view_h = write_gui_document(out, [o.Name for o in doc.Objects], bb,
                            transparency={
                                o.Name: palette.transparency(o.Name)
                                for o in doc.Objects
                                if palette.transparency(o.Name)},
                            colours={o.Name: palette.colour(o.Name)
                                     for o in doc.Objects})

print("saved %s (%d bytes)" % (out, os.path.getsize(out)))
print("  model bbox         X %.0f..%.0f  Y %.0f..%.0f  Z %.0f..%.0f"
      % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
print("  GuiDocument.xml    written - %d objects visible, isometric camera "
      "framed to %.0f mm" % (len(doc.Objects), view_h))
