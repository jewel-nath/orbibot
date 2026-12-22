"""Build chassis-layout-v2.FCStd, the v2 layout, from v2's frozen inputs.

Run:  "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-layout-v2.py

This is the assembly. The parts come from the modules in build/v2/, one per
family (ADR-0016); this adds them to one document in a fixed order, applies
part_mass.py's rule to every one, checks the whole robot - stability, reach,
footing, interference, the LiDAR's view, the head's sweep - and writes the
.FCStd and v2's two data files, in out/v2/. v2 is frozen: this reads the
snapshot in build/v2/frozen/ and not the live params.py, so a v3 edit cannot
move it; see build/v2/README.md. v1 is frozen and built by build-layout.py;
see build/v1/README.md.

Run through freecadcmd, NOT the MCP bridge. The bridge's execute_code hangs
and wedges the RPC server; freecadcmd has no GUI, no addon and no timeout,
booleans work, and the model is a script in git instead of a file nobody can
rebuild. Open the result in the GUI to look at it, and change the modules to
change it: an edit made in the GUI does not survive the next build.

Console mode has no ViewObject. Colours are written into GuiDocument.xml
from build/v2/palette.py at the end, and Visibility is set on every object,
without which everything opens hidden in the GUI.
"""
import json
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
sys.path.insert(0, paths.BUILD)
paths.freeze("v2")

import FreeCAD as App
import Part
from FreeCAD import Vector

import decisions as D
import params as P
import part_mass
from fcstd_gui import write_gui_document, model_bbox
from v2 import (base_shell, bumper, casters, decks, drive, dxf, fixings,
                flat, head, hold_downs, mast, mast_foot, palette, payload,
                sensors, tilt_fork, tool_paths)

NAME = "chassis-layout-v2"

# The cliff sensors' stopping case.
BRAKE_A = 5.0           # m/s2, asserted below the braking that tips it forward
TOF_LATENCY = 0.02      # s, ASSUMED: no stop path's latency is measured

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

# The bumper band's room, RESERVED in params.py until the band is designed.
# Drawn so the GUI shows it and the checks below can test against it, but it
# is not a part: no mass, not in the data files, and is_part() leaves it out.
reserved = bumper.reservations()
for _name, _shape in reserved:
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
_CAST = [p + t + s for t in ("F", "R") for s in ("L", "R")
         for p in ("CasterWheel_", "CasterSwivel_")]
def _fast(*joints):
    """The fasteners of the joints named."""
    return [n for n in families["fixings"] if n.split("_")[0] in joints]


GROUPS = [
    ("drive + running gear", [("hub motor + tyre    x2", ["Tyre_L", "Tyre_R"]),
                              ("caster + swivel     x4", _CAST),
                              ("dropout + axle spacer x2",
                               ["Dropout_L", "Dropout_R", "AxleSpacer_L",
                                "AxleSpacer_R"]),
                              ("spine cross-member", ["Spine"]),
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
    ("fasteners",            [("under deck 1, at dropouts",
                               _fast("MastBolt", "DeckBolt", "EarBolt",
                                     "TieBolt")),
                              ("skirt and pedestal feet",
                               _fast("SkirtBolt", "PedestalBolt")),
                              ("deck 1's hold-downs",
                               _fast("DriverFootBolt", "DriverBolt",
                                     "PackBolt", "PowerTrayBolt",
                                     "ShelfBolt")),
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

# a full-speed collision - cruise speed stopped dead in STOP_MM - is the case
# that sizes the front caster offset.
STOP_MM = 50.0
COLLISION_A = P.TARGET_MS ** 2 / (2 * STOP_MM / 1000.0)    # m/s2
SIDE_ANG_MIN = 27.0     # deg, the margin 4 casters were chosen to keep

# Sideways, the support polygon is the convex hull of all six contact
# patches, so the edge sits at whichever of the tyres and the casters is
# further out. Caster TRAIL does not enter here: driving straight, the wheels
# trail straight back, which moves their contact patches along X, not Y.
HALF_WIDTH = max(P.TRACK / 2.0, P.CASTER_YF, P.CASTER_YR)

# Fore and aft it DOES enter, and against us. A trailing caster's contact
# patch sits CASTER_TRAIL behind its swivel axis when the robot is moving
# forward - so in the forward-collision case, which is the one that sizes the
# front caster, the robot stands on CASTER_F - TRAIL, not on CASTER_F.
FRONT_SUPPORT = P.CASTER_F - P.CASTER_TRAIL
REAR_SUPPORT = abs(P.CASTER_R) - P.CASTER_TRAIL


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
    # model's own, at the section's mass per metre, on the axle.
    grow = dz / 1000.0 * mast.COL_KG_PER_M
    m += grow
    mom += grow * (COL_Z1 + dz / 2.0)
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


st = stability(P.HEAD_Z)
m_tot, cg_z = st["mass"], st["cg"]
side_ang, front_ang, rear_ang = st["side"], st["front"], st["rear"]


# Swept radius is the farthest point of the ROBOT from the pivot, which is
# the drive axle at the origin - not the farthest caster.
def radius_of(obj):
    # Tessellate rather than read the bounding box. A rounded corner does not
    # change a bounding box at all, so a bbox reading would report the square
    # figure and silently hide everything the fillet just bought.
    verts, _ = obj.Shape.tessellate(1.0)
    return max(math.hypot(v.x, v.y) for v in verts)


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
swept_cast = max(math.hypot(P.CASTER_F, P.CASTER_YF),
                 math.hypot(P.CASTER_R, P.CASTER_YR)) + P.CASTER_SWING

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
                bb.XLength, bb.YLength, bb.ZLength,
                Vector(bb.XMin, bb.YMin, bb.ZMin)))
            if common.Volume > 1.0:
                clash.append((o.Name, round(common.Volume / 1000.0, 1)))

# The foot flange takes SKIRT_FLANGE off deck 1's usable floor all the way
# round, so measure what it fouls rather than trusting the packing studies.
# And the flange has to LAND on deck 1 to be screwed to it. Deck 1 is cut back
# at the wheel wells, so the ring it stands on is not closed - measure how much
# of each panel's foot has deck under it rather than assuming.
# Against the deck's outline: the skirt's own tapped holes are under its
# bolts, not gaps in its footing.
_deck_up = decks.deck1(tapped=False)
_deck_up.translate(Vector(0, 0, P.DECK_T))    # into the flange's own Z band
footing = [(t, 100.0 * skirt_feet[t].common(_deck_up).Volume
            / skirt_feet[t].Volume) for t in P.SKIRT_PANELS]
# Into the data file, so shell-splitting.py reports it without rebuilding.
for _t, _pc in footing:
    geom["BaseSkirt_%s" % _t]["foot_on_deck"] = round(_pc, 1)


# The casters' own footing, measured on the solids rather than argued from the
# outline: whether each stem's boss, grown by CASTER_MOUNT_MIN, has deck 1
# above it all round. The stem's own hole is left out: the bolt fills it.
def caster_footing(px, py):
    disc = Part.makeCylinder(P.CASTER_BOSS_R + P.CASTER_MOUNT_MIN, P.DECK_T,
                             Vector(px, py, P.DECK_Z)).cut(
        Part.makeCylinder(P.ISO_METRIC[P.CASTER_BOLT_M]["clear"] / 2,
                          P.DECK_T + 2, Vector(px, py, P.DECK_Z - 1)))
    share = disc.common(deck).Volume / disc.Volume
    return 100.0 * share, share >= 0.999


caster_feet = [(n,) + caster_footing(x, y) for n, x, y in casters.STATIONS]
assert all(ok for _n, _pc, ok in caster_feet), \
    "a caster's boss does not stand whole on deck 1"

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
      " below is measured from it" % cg_x)

# params.py carries all three of these so drive-check.py and every study can
# run without FreeCAD. They are outputs of THIS script, so compare them here.
for _line in P.stale(("ROBOT_KG", m_tot, 0.005), ("CG_MM", cg_z, 0.005),
                     ("CG_X_MM", cg_x, 0.005)):
    print(_line)
print("")
# The bumper is the cheapest stability part in the robot: it buys margin by
# lengthening the stop, not by moving the casters further out.
soft_a = COLLISION_A * STOP_MM / (STOP_MM + P.BUMP_TRAVEL)
soft_need = cg_z * soft_a / 9.81
if st["has_front"] >= st["need_front"]:
    front_verdict = "OK"
elif st["has_front"] >= soft_need:
    front_verdict = "ONLY WITH THE BUMPER"
else:
    front_verdict = "FAIL"
print("  tip sideways       %.1f deg   (tips at %.2f m/s2)"
      % (side_ang, 9.81 * math.tan(math.radians(side_ang))))
print("  collision          %.1f m/s stopped dead in %.0f mm: %.1f m/s2"
      % (P.TARGET_MS, STOP_MM, COLLISION_A))
print("  tip forward        %.1f deg   (needs %.0fmm at %.1f m/s2, "
      "has %.0f) %s"
      % (front_ang, st["need_front"], COLLISION_A, st["has_front"],
         front_verdict))
# Printed, not left as a subtraction of two figures rounded to the millimetre.
print("                     against the rigid wall, %.1f mm of front support"
      " to spare" % (st["has_front"] - st["need_front"]))
print("                     front caster is at %.0f, but it TRAILS %.0f"
      % (P.CASTER_F, P.CASTER_TRAIL))
print("  tip rearward       %.1f deg" % rear_ang)
print("  swept radius       %.0f mm  (%.0f dia)  set by %s"
      % (swept, 2 * swept, swept_obj))
print("  caster reach       %.0f mm while it swivels to follow  (%.0f dia)"
      % (swept_cast, 2 * swept_cast))
square = math.hypot(max(P.BASE_XF, abs(P.BASE_XR)), P.BASE_Y)
print("  corner radius      %.0f mm  -  square corners would be %.0f "
      "(%.0f dia)"
      % (P.SKIRT_R, square, 2 * square))
print("  bumper             %.0f mm travel  ->  %.1f m/s2 not %.1f, "
      "so it needs %.0fmm not %.0f"
      % (P.BUMP_TRAVEL, soft_a, COLLISION_A, soft_need, st["need_front"]))
print("")
print("  axle Z             %.1f     wheel top Z %.1f"
      % (P.AXLE_Z, P.AXLE_Z + P.TYRE_D / 2))
print("  deck top Z         %.1f     arch height %.1f"
      % (P.DECK_Z + P.DECK_T, P.AXLE_Z + P.TYRE_D / 2 - P.DECK_Z))
print("  ground clearance   %.1f mm" % P.DECK_Z)
print("  width over tyres   %.0f mm   base %.0f x %.0f"
      % (P.TRACK + P.TYRE_W, P.BASE_XF - P.BASE_XR, 2 * P.BASE_Y))
print("")
print("  wheel clashes      %s" % (clash if clash else "none"))
print("  skirt foot flange  %.0f mm inboard, Z %.0f..%.0f - fouls %s"
      % (P.SKIRT_FLANGE, P.SKIRT_Z0, P.SKIRT_Z0 + P.SKIRT_FLANGE_T,
         foot if foot else "nothing on deck 1"))
print("  flange ON deck 1   %s"
      % "  ".join("%s %.0f%%" % (t, pc) for t, pc in footing))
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
print("")

# ---------------------------------------------- does anything interpenetrate
# Check every pair, not one favoured pair: the column once ended 50mm INSIDE
# the head and nothing complained, because the head was a lumped box.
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
print("  interference       %s"
      % ("none" if not pairs else "%d pairs" % len(pairs)))
for n1, n2, cc in pairs[:8]:
    print("      %-20s %-20s %8.1f cm3" % (n1, n2, cc))
print("")

# --------------------------------------- the bumper band's reserved room
# Nothing may stand in it, and it has to clear what ADR-0013 names: the
# casters' swivel sweep, the cliff pair and the floor they look down at, and
# the ToF windows. The sweep is each pivot's full swing circle up to the
# caster's mounting face; the cliff view is the column of floor under each
# placeholder body - a real sensor looks wider.
sweeps = [Part.makeCylinder(P.CASTER_SWING, P.CASTER_H, Vector(x, y, 0))
          for _n, x, y in casters.STATIONS]
cliff_cols = []
for _tag in ("L", "R"):
    _bb = doc.getObject("Cliff_" + _tag).Shape.BoundBox
    cliff_cols.append(Part.makeBox(_bb.XLength, _bb.YLength, _bb.ZMax,
                                   Vector(_bb.XMin, _bb.YMin, 0)))
print("  bumper band        RESERVED, not designed: %.0f mm travel, a %.0f mm"
      " band" % (P.BUMP_TRAVEL, P.BAND_T))
print("                     %.0f mm off the skirt at full stroke, its face"
      " %.0f mm off at rest" % (P.BAND_TOL, P.BAND_OUT))
# The placeholder Bumper is what the band replaces, so its room may hold it;
# the print says where it does.
_placeholder = doc.getObject("Bumper").Shape
for _name, _shape in reserved:
    _fouls = [o.Name for o in parts if o.Name != "Bumper"
              and _shape.BoundBox.intersect(o.Shape.BoundBox)
              and _shape.common(o.Shape).Volume > 1.0]
    _holds = _shape.common(_placeholder).Volume > 1.0
    print("    %-17s clears the sweep by %.1f, the cliff pair by %.1f and the"
          % (_name[4:], min(_shape.distToShape(s)[0] for s in sweeps),
             min(_shape.distToShape(c)[0] for c in cliff_cols)))
    print("    %-17s ToF windows by %.1f mm; fouls %s%s"
          % ("", _shape.distToShape(windows)[0],
             ", ".join(_fouls) or "nothing",
             " but the placeholder it replaces" if _holds else ""))
# What the band would do to the size targets if it were built as reserved.
_band = dict(reserved)["Res_BandSpace"]
_verts, _ = _band.tessellate(1.0)
band_r = max(math.hypot(v.x, v.y) for v in _verts)
band_y = max(abs(v.y) for v in _verts)
_cast_half = max(P.CASTER_YF, P.CASTER_YR) + P.CASTER_SWING
_flat = P.BASE_Y - P.SKIRT_R
wrap_max = math.degrees(math.asin((_cast_half - _flat)
                                  / (P.SKIRT_R + P.BAND_OUT)))
print("    it reaches %.0f mm from the axle (%.0f dia) against the casters'"
      " %.0f," % (band_r, 2 * band_r, swept_cast))
print("    and %.0f mm to the side against their %.0f; wrapped %.0f deg round"
      " each" % (band_y, _cast_half, P.BAND_WRAP))
print("    corner, where the passage width holds to %.1f deg" % wrap_max)
# The cliff clearances above are to the column under each body. A real sensor
# looks down a cone from its underside, and the band's lowest front strip
# enters that cone past this half-angle.
_cone = math.degrees(math.atan2(P.BASE_XF + P.BAND_TOL - P.CLIFF_X,
                                P.CLIFF_Z - P.CLIFF_H - P.BAND_Z0))
print("    a cliff sensor's cone wider than %.1f deg, half-angle from its"
      % _cone)
print("    centre, sees the band's front strip: no sensor is selected")
print("")

# ------------------------------------------------- deck 1's holes, and its DXF
# Each hole's bolt, as a cylinder of its own diameter through the whole stack
# it clamps, names every part that is not drilled for it yet. Each hole also
# has to keep its edge distance from the deck's outline and stay out of the
# band's reserved slide room. Cable holes come with the parts that need them.
deck_holes = decks.holes()
# its through profile: the countersinks open the top face, not the bottom
deck_face = flat.bottom_face(deck)
_z_top = P.DECK_Z + P.DECK_T
_stem = P.ISO_METRIC[P.CASTER_BOLT_M]
# The stem's bolt runs on through its washer and nut, and two threads past.
_stem_top = _z_top + _stem["washer_t"] + _stem["nut_m"] + 2 * _stem["pitch"]
_stacks = {"caster stem": (P.CASTER_H - casters.CAST_HEAD_T, _stem_top),
           "mast foot": (P.SPINE_Z0 - 1.0, _z_top + P.PLUG_T),
           "spine": (P.SPINE_Z0 - P.TIE_T - 1.0, _z_top),
           "spine ear": (P.SPINE_Z0 - 1.0, _z_top)}
_slides = [(x0, x1, y0, y1) for x0, x1, y0, y1, _z0, _z1
           in (P.SLIDE_UNDER, P.SLIDE_CORNER)]
print("  deck 1 holes       %d, each its bolt's ISO 273 medium clearance"
      % len(deck_holes))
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
for _kind in ("caster stem", "mast foot", "spine", "spine ear"):
    _n, _d, _bolt, _edge, _stops, _in = _rows[_kind]
    print("    %d x %-5.1f %-12s %-4s edge %.1f x d%s; bolt stopped by %s"
          % (_n, _d, _kind, _bolt, _edge,
             ", IN THE SLIDE ROOM" if _in else "",
             ", ".join(sorted(_stops)) or "nothing"))
print("    the caster stem holes are PENDING THE SELLER: the stem is assumed")
# The skirt's foot bolts, the pedestal's and the payload's hold-downs thread
# into the sheet itself; their joint records below hold each one to the
# parts it passes and the deck.
deck_taps = decks.taps()
assert len(set((_b, _d) for _w, _x, _y, _d, _b in deck_taps)) == 1
_tap_d = P.ISO_METRIC[P.SKIRT_BOLT_M]["d"]
_tap_edge = min(deck_face.OuterWire.distToShape(
    Part.Vertex(_x, _y, P.DECK_Z))[0] for _w, _x, _y, _d, _b in deck_taps)
_tap_by = [sum(1 for _w, _x, _y, _d, _b in deck_taps if _w.startswith(_k))
           for _k in ("skirt", "lidar")]
print("    %d x %-5.1f %s tapped through, edge %.1f x d: %d skirt, %d pedestal,"
      % (len(deck_taps), deck_taps[0][3], P.SKIRT_BOLT_M, _tap_edge / _tap_d,
         _tap_by[0], _tap_by[1]))
print("                 %d hold-down" % (len(deck_taps) - sum(_tap_by)))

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

# The preview flat patterns, as decisions.py sets them, each read back and
# held to the face it came from. None is for cutting until Phase 7 releases
# it: deck 1's caster holes are assumed and go on a layer of their own. A
# hole smaller than its plate is thick is drilled rather than cut (ADR-0016)
# and goes on DRILL.
PENDING, DRILL, CSK, TAP = "PENDING", "DRILL", "COUNTERSINK", "TAP"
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
                         (CSK, 3), (TAP, 4), ("NOTE", 7)):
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
flat_pattern("deck1-v2.dxf", deck_face,
             [(_x, _y, _d, PENDING if _w.startswith("caster") else None)
              for _w, _x, _y, _d, _b in deck_holes]
             + [(_x, _y, _d, TAP) for _w, _x, _y, _d, _b in deck_taps],
             P.DECK_T,
             "deck1-v2 PREVIEW - DO NOT CUT. The caster stem holes, layer "
             "PENDING, wait on the seller. Layer COUNTERSINK: after cutting, "
             "countersink those holes 90 deg to that diameter on the top "
             "face. Layer TAP: drill %.1f and tap %s x %.1f through."
             % (_tap["tap"], P.SKIRT_BOLT_M, _tap["pitch"]), _sinks)
flat_pattern("spine-v2.dxf", flat.top_face(doc.getObject("Spine").Shape),
             [(_x, _y, _d, None) for _x, _y, _d in drive.spine_holes()],
             P.SPINE_T,
             "spine-v2 PREVIEW - DO NOT CUT. Computed, not tested: "
             "build/fea-base-v2.md.")
# A dropout stands in the XZ plane; turned flat, its face's Y is the model's Z.
_drop = doc.getObject("Dropout_L").Shape.copy()
_drop.rotate(Vector(0, 0, 0), Vector(1, 0, 0), -90.0)
flat_pattern("dropout-v2.dxf", flat.top_face(_drop),
             [(_x, _z, _d, None) for _x, _z, _d in drive.dropout_holes()],
             P.BRK_T,
             "dropout-v2 PREVIEW - DO NOT CUT. Two off: the left and the "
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
    if o.Name.startswith(("Lidar", "Tyre_", "MotorCan_", "Axle_")):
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

# Can the robot actually stop for a cliff it has just seen? The warning is
# only the gap between the sensor and the front contact patch - and the caster
# TRAILS, so that patch is further back than the caster's mounting bolt.
warn = (P.CLIFF_X - FRONT_SUPPORT) / 1000.0
assert BRAKE_A < 9.81 * st["has_front"] / cg_z
v_cliff = BRAKE_A * (-TOF_LATENCY
                     + math.sqrt(TOF_LATENCY ** 2 + 2 * warn / BRAKE_A))
print("  cliff sensors      X %.0f, %.0fmm ahead of the front contact patch"
      % (P.CLIFF_X, warn * 1000))
print("                     stops in time up to %.2f m/s (brake %.1f m/s2, "
      "%.0fms latency)" % (v_cliff, BRAKE_A, TOF_LATENCY * 1000))
print("                     - both assumed: arithmetic, not a speed limit")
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
print("  'needs' is the caster geometry that head height demands; we have")
print("  half-width %.0f and front %.0f (after %.0fmm of caster trail and"
      % (HALF_WIDTH, st["has_front"], P.CASTER_TRAIL))
print("  the CG's %+.1f; a taller head shifts that a little)." % st["cg_x"])
print("  %-9s %-7s %-7s %-11s %-11s %-11s %s"
      % ("head mm", "CG mm", "side", "tips at", "needs half", "needs front",
         ""))
# The spare at the TALLEST row, printed rather than left as a subtraction of
# two figures the sweep has already rounded to the millimetre.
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

# --- the two data files every study reads, in v2's own folder.
_stamp = __import__("datetime").date.today().isoformat()
# What this model was built FROM, so a study can be told its data is older
# than the parameters it is reading. A date could not say that; see paths.py.
_inputs = paths.model_fingerprint("v2", P, part_mass, D)
if not os.path.isdir(paths.V2_OUT):
    os.makedirs(paths.V2_OUT)
_source = "build-layout-v2.py"
# Centroids to 0.01 mm and masses to 0.1 g. At 0.1 mm the CG print-plan.py
# sums back from this file landed 0.01 mm off the build's own, and every tip
# angle downstream of the two disagreed in its last digit; at 1 g the model's
# hundred-odd screws of a gram or two lost 7 g between them.
with open(paths.PRINT_GEOMETRY, "w") as _f:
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
with open(paths.MODEL_VOLUMES, "w") as _f:
    json.dump({"_source": _source, "_built": _stamp,
               "_inputs": _inputs,
               "parts": {n: {"kg": round(masses.get(n, 0.0), 4),
                             "cm3": round(g["cm3"], 2),
                             "x": round(COMX.get(n, 0.0), 2),
                             "z": round(COM.get(n, 0.0), 2)}
                         for n, g in sorted(geom.items())}},
              _f, indent=1)
print("  data files       out/v2/print-geometry.json and model-volumes.json"
      " rewritten")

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
