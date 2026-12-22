"""The fixing library: fasteners as solids, the holes and pockets they need,
and a record of every joint the model makes.

A bolt's length is taken from its grip, and a nut is reached by a socket, so
each stack carries the room that socket needs. Sleeves, heat-set inserts,
rivnuts and captive-nut pockets take params.py's typical parts; none is
selected.

Every joint is a Joint record: the parts it passes, head first, and what each
does to the bolt; the fastener and its class (ADR-0015); where each one
stands; what turns each end; the assembly step it is made at, and what of
that step goes on after it; and the study that checks it.
build-layout-v3.py holds each record to the solids - the holes line up
through every part it names and no other, each head and nut has room, each
drawn fastener meets nothing else, and a tool reaches each one at its step
(tool_paths.py) - and writes the records into print-geometry.json, where
fastener-scheme.py counts them.

Every fastener the robot is bought with is drawn, and the model weighs it as
steel where it stands. A product's own - the motor's axle nut, the caster's
stem and the LiDAR's screws - is in that product's mass, so it is not
weighed again.
"""
import collections
import math

import FreeCAD
import Part
from FreeCAD import Vector

import decisions as D
import params as P
from .base_shell import foot_bolts, lid_bolts, nut_turn
from .casters import CAST_HEAD_T, STATIONS
from .drive import axle_faces, deck_bolts, dropout_holes, stem_bolts
from .hold_downs import (DRV_INTO_WEB, PACK_POSTS, driver_foot_bolts,
                         driver_holes, drv_point)
from .mast import COL_Z1, RIVNUT, SCREW_Y, cover_screw_z
from .mast_foot import cross_bolts
from .rear_guard import screws as guard_screws
from .sensors import D435_BASE_X, D435_CHEEK_OUT
from .shapes import SIDES
from .tilt_fork import FORK_Z0

# ISO 4762 socket head cap screw lengths a supplier stocks, mm.
LENGTHS = (8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50)
# The socket that turns a nut, outside diameter over the nut's across-flats:
# a 1/4-inch-drive 10 mm socket is about 16 across. ASSUMED, not a tool
# anyone has chosen.
SOCKET_OVER_NUT = 1.6

# The order the robot goes together in. A joint names the step it is made
# at, so each tool's path can be checked against what is on by then.
ASSEMBLY = (
    ("drive", "each motor's axle into its dropout's slot and its nut "
              "tightened, then each tie bracket onto its dropout over the "
              "nut"),
    ("deck", "the T-spine over the dropouts' tabs, and deck 1 onto it, "
             "bolted through the cross-bar to the tie brackets and through "
             "the stem"),
    ("guard", "each rear guard, its inserts set, slid in from the side under "
              "deck 1 round its tyre with the wheel on, and screwed down "
              "through deck 1 into its inserts (ADR-0032)"),
    ("casters", "the front casters up to deck 1, each by its stem"),
    ("cliff", "each front cliff sensor, screwed to its block on the bench, "
              "up under deck 1's front edge, its cable up through its hole, "
              "and the block screwed up through its sleeves into the deck's "
              "own thread from below (ADR-0034)"),
    ("mast", "the base plug onto deck 1 and the spine, and the column, its "
             "rivnuts set, onto the plug"),
    ("shroud", "the mast shroud down over the column onto the base plug's "
               "flange, each foot screwed through its sleeve into the "
               "flange's thread (ADR-0027)"),
    ("skirt", "the eight skirt panels down onto deck 1's edge, each bolted "
              "through its foot into the deck's own thread, and each lid "
              "bolt's nut and washer slid into its block under the seat"),
    ("pedestal", "the LiDAR's pedestal onto deck 1, its foot bolted into the "
                 "deck's own thread behind the bumper's slide room, and the "
                 "LiDAR bolts' nuts slid into its flange's blocks"),
    ("driver", "the driver's upright onto deck 1 in front of the base "
               "plug, its two feet screwed into the deck's thread, and the "
               "driver bolted to it by its own flange (ADR-0026, ADR-0033)"),
    ("leads", "each motor's lead clipped under the spine, its slack looped "
              "under deck 1, up through its hole and plugged into its "
              "channel's end of the driver; the driver's supply and the "
              "brake resistor's wires made at its ends; and its top plugs "
              "made, their wires led back over the upright into the "
              "column's cables' room: all before the mini PC goes in beside "
              "the right end, and the top plugs before deck 2 closes over "
              "them"),
    ("payload", "the pack into its tray under its bars, each screwed down "
                "through a post; the power block's tray onto its spacers; and "
                "the PC's tray, the PC in its frame and the shelf plate over "
                "it, screwed down through all of them into deck 1"),
    ("lid", "the eight lid plates onto the skirt's seat, the corner plates "
            "before the face plates that cover their keys, each bolted "
            "through its sleeves to the nut in its block under the seat"),
    ("lidar", "the LiDAR, screwed to its adapter on the bench, onto "
              "BaseLid_F, bolted down through it into the pedestal's flange "
              "(ADR-0024)"),
    ("deck2", "deck 2 down over the column into the lid's opening, onto "
              "the shroud, screwed into the inserts in its top corners"),
    ("slide", "the mast cover's three segments slid down over the "
              "column's top, loose, to stand on deck 2 below the top plug's "
              "bolts (ADR-0025)"),
    ("fork", "the top plug into the column, and the fork onto the plug"),
    ("cover", "each segment slid up to its place, the top one first, and "
              "screwed through its channel piece into the column's rivnuts"),
    ("camera", "the D435's bracket onto the top segment's face, bolted "
               "through its sleeves into the top plug; the camera, screwed to "
               "its tongue on the bench, pitched and locked by the pivot "
               "screws"),
)
STEPS = tuple(s for s, _what in ASSEMBLY)
# A part is on from the first step a joint that passes it is made at, or
# else one that carries it; these go on before any such joint, or at a step
# though no joint holds them yet.
PLACED = {"MastRivnuts": "mast", "ShroudInserts": "shroud",
          "MastCover_": "slide", "Cliff_": "cliff"}
# Parts no joint holds yet, and what their fixing waits on.
OPEN = {"Cliff_": "its screws to its block wait on the sensor"}
# A captive nut goes into its block at its joint's step, before the parts
# over it; these go in earlier, before a later step closes over the block.
NUTS_IN = {"LidBolt": "skirt", "LidarBolt": "pedestal"}
# Made on the bench, with only the joint's own parts to hand.
BENCH = ("LidarScrew", "D435Screw")
# The motor's own nut is drawn as AxleNut_, not under its joint's name.
DRAWN_AS = {"Axle": "AxleNut"}

Joint = collections.namedtuple("Joint", (
    "name",       # the joint's name, and its drawn fasteners' prefix
    "kind",       # "nut", "captive" (a nut held in a pocket), "tapped",
                  # "stem" (the caster's own) or "axle"
    "size",       # a params.ISO_METRIC size
    "cls",        # "clamped" or "locating", ADR-0015's classes, or
                  # "rivnut": a thread in metal, the PETG taking only the
                  # head, which ADR-0015 gives the mast cover
    "parts",      # head first: (part, "clear" or "tap"); "_" ends either side
    "at",         # each one: (x, y, z, nx, ny, nz), head face and axis in
    "grip",       # head face to the nut's face, or to the thread
    "engage",     # thread in the tapped part, 0 to a nut
    "washers",    # a washer under the head, and under the nut
    "step",       # the ASSEMBLY step it is made at
    "head_tool",  # what turns the head, and from where
    "nut_tool",   # what holds the far end, and from where
    "drawn",      # the fastener is drawn, not only its holes
    "head",       # "socket", a socket head, "button", a low one, or
                  # "countersunk", in the part
    "washer",     # (od, t) under the head where it is not the size's own
    "turns",      # a captive nut's turn about Z in its pocket, each, degrees
    "study",      # the study that checks its load path, or None; one whose
                  # script is not written yet is a pending step, not a check
    "off",        # parts of its own step that go on after it is made
), defaults=("socket", None, None, None, ()))


HEADS = {"countersunk": P.COUNTERSUNK, "button": P.BUTTON}


def hex_key(size, head="socket"):
    return "%g mm hex key" % (HEADS[head][size] if head in HEADS
                              else P.thread(size))["key"]


def head_dims(size, head="socket"):
    """A head's diameter and height above its bearing face: an ISO 4762
    socket head is as high as its bolt's diameter."""
    if head == "button":
        b = P.BUTTON[size]
        return b["head_d"], b["head_k"]
    m = P.thread(size)
    return m["head_d"], m["d"]


def socket(size):
    return "%g mm socket" % P.ISO_METRIC[size]["nut_s"]


def spanner(size):
    return "%g mm open spanner" % P.ISO_METRIC[size]["nut_s"]


def tapped_length(grip, engage, washer_t):
    """The shortest stocked bolt through a washer and `grip` that fills
    `engage` of thread."""
    need = washer_t + grip + engage
    return min(n for n in LENGTHS if n >= need)


def length_for(grip, size, head="socket"):
    """The shortest stocked bolt through `grip`, two washers and a nut with
    two threads showing past it. A countersunk screw's length runs from the
    top of its head, which sits in the part, and it has no washer there."""
    m = P.ISO_METRIC[size]
    need = grip + 2 * m["washer_t"] + m["nut_m"] + 2 * m["pitch"]
    if head == "countersunk":
        need -= m["washer_t"] + sink(size)
    return min(n for n in LENGTHS if n >= need)


def _rim(size):
    """A countersunk head's short cylinder above its 90 degree cone."""
    c, d = P.COUNTERSUNK[size], P.ISO_METRIC[size]["d"]
    return c["head_k"] - (c["head_d"] - d) / 2.0


def sink(size):
    """How far a countersunk head's top sits under the face: its cone seats
    where the 90 degree countersink narrows to the head's diameter, and its
    rim stands above that."""
    c = P.COUNTERSUNK[size]
    out = (c["csk_d"] - c["head_d"]) / 2.0 - _rim(size)
    assert out >= -1e-9, "the countersink leaves the %s head proud" % size
    return out


def _place(shape, at, n):
    """A solid drawn on +Z from the origin, moved to stand at `at` along the
    unit axis `n`."""
    out = shape.copy()
    out.transformShape(
        FreeCAD.Placement(at, FreeCAD.Rotation(Vector(0, 0, 1), n)).toMatrix())
    return out


def _ring(od, bore, h, z0=0.0):
    return Part.makeCylinder(od / 2, h, Vector(0, 0, z0)).cut(
        Part.makeCylinder(bore / 2, h + 2, Vector(0, 0, z0 - 1)))


def _hex(across, h, z0=0.0):
    r = across / math.sqrt(3.0)
    pts = [Vector(r * math.cos(math.radians(30 + 60 * i)),
                  r * math.sin(math.radians(30 + 60 * i)), z0)
           for i in range(7)]
    return Part.Face(Part.makePolygon(pts)).extrude(Vector(0, 0, h))


# ------------------------------------------------ the fastener's own solids
# Each is drawn in a local frame: its bearing face at z = 0, its axis +Z
# pointing into the joint, then placed at `at` along `n`.

def sleeve(at, n, length, size):
    """ADR-0007's 6061 sleeve, bored to the bolt's clearance."""
    m = P.ISO_METRIC[size]
    return _place(_ring(P.SLEEVE_OD_OVER_D * m["d"], m["clear"], length),
                  at, n)


def insert(at, n, size):
    """A brass heat-set insert seated flush with the face, bored as a thread
    is drawn, to its tap drill."""
    i = P.INSERT[size]
    return _place(_ring(i["od"], P.ISO_METRIC[size]["tap"], i["le"]), at, n)


def rivnut(at, n, size, wall):
    """A flat-head rivnut: its flange on the face, its body through a wall
    `wall` thick and on to its thread's length, bored to the tap drill."""
    r = P.RIVNUT[size]
    tap = P.ISO_METRIC[size]["tap"]
    body = _ring(r["hole"], tap, max(r["le"], wall))
    flange = _ring(r["flange_od"], tap, r["flange_t"], -r["flange_t"])
    return _place(body.fuse(flange).removeSplitter(), at, n)


def nut(at, n, size, turn=0.0):
    """A hex nut, its face at `at`, bored to the bolt, turned `turn` degrees
    about its axis."""
    m = P.ISO_METRIC[size]
    body = _hex(m["nut_s"], m["nut_m"]).cut(
        Part.makeCylinder(m["d"] / 2, m["nut_m"] + 2, Vector(0, 0, -1)))
    body.rotate(Vector(0, 0, 0), Vector(0, 0, 1), turn)
    return _place(body, at, n)


# ------------------------------------------- the holes and pockets they need
# Tools to cut from a part. Each starts 1 mm outside the face, so the cut is
# clean, and runs `depth` into the part along `n`.

def clear_hole(at, n, depth, size):
    return _place(Part.makeCylinder(P.ISO_METRIC[size]["clear"] / 2,
                                    depth + 1, Vector(0, 0, -1)), at, n)


def tap_hole(at, n, depth, size):
    """A tapped hole, drawn as its tap drill, as every thread here is."""
    return _place(Part.makeCylinder(P.ISO_METRIC[size]["tap"] / 2,
                                    depth + 1, Vector(0, 0, -1)), at, n)


def sleeve_pocket(at, n, length, size):
    """The printed pocket a sleeve locates in, SLEEVE_FIT per side."""
    od = P.SLEEVE_OD_OVER_D * P.ISO_METRIC[size]["d"] + 2 * P.SLEEVE_FIT
    return _place(Part.makeCylinder(od / 2, length + 2, Vector(0, 0, -1)),
                  at, n)


def insert_pocket(at, n, size):
    """The printed hole an insert is melted into: its pocket diameter, and
    INSERT_MELT deeper than the insert so the melt has somewhere to go."""
    i = P.INSERT[size]
    return _place(Part.makeCylinder(i["pocket"] / 2,
                                    i["le"] + P.INSERT_MELT + 1,
                                    Vector(0, 0, -1)), at, n)


def insert_boss(at, n, size):
    """The printed boss round an insert, INSERT_BOSS_OVER_OD its diameter,
    as deep as its pocket and INSERT_FLOOR under that."""
    i = P.INSERT[size]
    return _place(Part.makeCylinder(P.INSERT_BOSS_OVER_OD * i["od"] / 2,
                                    i["le"] + P.INSERT_MELT + P.INSERT_FLOOR),
                  at, n)


def melt_ring(size):
    """The plastic an insert displaces when it is melted into its pocket:
    the ring between the pocket and the insert's outside, its length deep.
    An insert drawn in its part overlaps the part by this, mm3."""
    i = P.INSERT[size]
    return math.pi / 4 * (i["od"] ** 2 - i["pocket"] ** 2) * i["le"]


def rivnut_hole(at, n, depth, size):
    return _place(Part.makeCylinder(P.RIVNUT[size]["hole"] / 2, depth + 1,
                                    Vector(0, 0, -1)), at, n)


def nut_pocket(at, n, size):
    """A printed pocket that holds a nut captive, PETG_FIT per side, and as
    deep as the nut."""
    m = P.ISO_METRIC[size]
    fit = D.PETG_FIT_MM
    return _place(_hex(m["nut_s"] + 2 * fit, m["nut_m"] + fit + 1, -1), at, n)


# ----------------------------------------------------- a bolt and its stack

def _washer(m, x, y, z0):
    return Part.makeCylinder(m["washer_od"] / 2, m["washer_t"],
                             Vector(x, y, z0)).cut(
        Part.makeCylinder(m["clear"] / 2, m["washer_t"] + 2,
                          Vector(x, y, z0 - 1)))


def countersunk_head(size):
    """An ISO 10642 head in the local frame, its top `sink` under the face:
    a short rim at the head's diameter, then a 90 degree cone to the
    shank."""
    c, d = P.COUNTERSUNK[size], P.ISO_METRIC[size]["d"]
    z_rim, rim = sink(size), _rim(size)
    head = Part.makeCone(c["head_d"] / 2, d / 2, (c["head_d"] - d) / 2,
                         Vector(0, 0, z_rim + rim))
    if rim > 1e-9:
        head = head.fuse(Part.makeCylinder(c["head_d"] / 2, rim,
                                           Vector(0, 0, z_rim)))
    return head.removeSplitter()


def bolt_stack(x, y, z_top, grip, size, head="socket"):
    """A bolt on the face at z_top, through `grip` mm of plate, and a washer
    and nut on the face below: a socket head on a washer, or a countersunk
    head in the top part's countersink.

    Returns (solid, length, the nut's lower face). The nut is drawn threaded
    onto the shank as one solid, so the stack is a single part.
    """
    m = P.ISO_METRIC[size]
    length = length_for(grip, size, head)
    z_under = z_top - grip
    if head == "countersunk":
        out = _place(countersunk_head(size), Vector(x, y, z_top),
                     Vector(0, 0, -1))
        z_head = z_top - sink(size)
    else:
        z_head = z_top + m["washer_t"]
        out = _washer(m, x, y, z_top)
        out = out.fuse(Part.makeCylinder(m["head_d"] / 2, m["d"],
                                         Vector(x, y, z_head)))
    out = out.fuse(Part.makeCylinder(m["d"] / 2, length,
                                     Vector(x, y, z_head - length)))
    out = out.fuse(_washer(m, x, y, z_under - m["washer_t"]))
    z_nut = z_under - m["washer_t"] - m["nut_m"]
    out = out.fuse(nut(Vector(x, y, z_nut), Vector(0, 0, 1), size))
    out = out.removeSplitter()
    return out, length, z_nut


def _headed(x, y, z_top, size, washer, length, head="socket"):
    """A bolt `length` long, socket or button head, on a washer (od, t) on
    the face at z_top, or on the face itself if `washer` is None, pointing
    down."""
    m = P.thread(size)
    od, t = washer or (0.0, 0.0)
    z_head = z_top + t
    head_d, head_k = head_dims(size, head)
    out = Part.makeCylinder(head_d / 2, head_k, Vector(x, y, z_head))
    if t:
        out = out.fuse(Part.makeCylinder(od / 2, t, Vector(x, y, z_top)).cut(
            Part.makeCylinder(m["clear"] / 2, t + 2,
                              Vector(x, y, z_top - 1))))
    return out.fuse(Part.makeCylinder(m["d"] / 2, length,
                                      Vector(x, y, z_head - length)))


def tapped_stack(x, y, z_top, grip, engage, size, washer):
    """A socket-head bolt on a washer (od, t) on the face at z_top, through
    `grip` into a thread `engage` deep. Returns (solid, length)."""
    length = tapped_length(grip, engage, washer[1])
    return _headed(x, y, z_top, size, washer, length).removeSplitter(), length


def nut_stack(size, grip, length):
    """A socket-head bolt on a washer, through `grip` to a washer and a nut
    on the far face, drawn pointing down from its face at the origin."""
    m = P.ISO_METRIC[size]
    out = _headed(0, 0, 0, size, (m["washer_od"], m["washer_t"]), length)
    out = out.fuse(_washer(m, 0, 0, -grip - m["washer_t"]))
    out = out.fuse(nut(Vector(0, 0, -grip - m["washer_t"] - m["nut_m"]),
                       Vector(0, 0, 1), size))
    return out.removeSplitter()


def captive_stack(x, y, z_top, grip, size, washer, turn):
    """A socket-head bolt on a washer (od, t) on the face at z_top, through
    `grip` to the same washer and a nut held in a pocket under it, the nut
    turned `turn` degrees to sit square in it, with two threads showing past
    it. Returns (solid, length)."""
    m = P.ISO_METRIC[size]
    od, t = washer
    need = 2 * t + grip + m["nut_m"] + 2 * m["pitch"]
    length = min(n for n in LENGTHS if n >= need)
    out = _headed(x, y, z_top, size, washer, length)
    z_under = z_top - grip - t
    out = out.fuse(Part.makeCylinder(od / 2, t, Vector(x, y, z_under)).cut(
        Part.makeCylinder(m["clear"] / 2, t + 2, Vector(x, y, z_under - 1))))
    out = out.fuse(nut(Vector(x, y, z_under - m["nut_m"]), Vector(0, 0, 1),
                       size, turn))
    return out.removeSplitter(), length


SKIRT_WASHER = (P.SKIRT_WASHER_OD, P.SKIRT_WASHER_T)
# the lid bolt's washer is the foot's, LID_CLAMP_OD across
LID_WASHER = (P.LID_CLAMP_OD, P.SKIRT_WASHER_T)
LID_GRIP = P.LID_T + P.SKIRT_SEAT_T


def skirt_bolts():
    """The skirt's foot bolts, as (name, x, y, the flange's top face)."""
    z = P.SKIRT_Z0 + P.SKIRT_FLANGE_T
    return [("SkirtBolt_%s%d" % (tag, k + 1), x, y, z)
            for tag in P.SKIRT_PANELS
            for k, (x, y) in enumerate((bx, by) for t, bx, by in foot_bolts()
                                       if t == tag)]


def skirt_sleeves():
    """The skirt's foot sleeves, one solid: each through the flange, from
    deck 1 to the washer. They are the skirt's, as the fork's are the
    fork's, so the joint record finds them among the parts."""
    out = None
    for _name, x, y, _z in skirt_bolts():
        one = sleeve(Vector(x, y, P.SKIRT_Z0), Vector(0, 0, 1),
                     P.SKIRT_FLANGE_T, P.SKIRT_BOLT_M)
        out = one if out is None else out.fuse(one)
    return out


def lid_fasteners():
    """The lid's bolts, as (name, x, y, the lid's top face)."""
    return [("LidBolt_%s%d" % (tag, k + 1), x, y, P.LID_Z1)
            for tag in P.SKIRT_PANELS
            for k, (x, y) in enumerate((bx, by) for t, bx, by in lid_bolts()
                                       if t == tag)]


def lid_sleeves():
    """The lid's sleeves, one solid: each through a lid plate and the seat
    under it, from the nut to the washer."""
    out = None
    for _name, x, y, z in lid_fasteners():
        one = sleeve(Vector(x, y, z - LID_GRIP), Vector(0, 0, 1), LID_GRIP,
                     P.LID_BOLT_M)
        out = one if out is None else out.fuse(one)
    return out


LIDAR_GRIP = P.LIDAR_ADAPTER_T + P.LID_T + P.SKIRT_SEAT_T


def lidar_fasteners():
    """The LiDAR adapter's bolts, as (name, x, y, the adapter's top face)."""
    return [("LidarBolt_%d" % (k + 1), P.LIDAR_X + dx, dy,
             P.LID_Z1 + P.LIDAR_ADAPTER_T)
            for k, (dx, dy) in enumerate(P.LIDAR_BOLTS)]


def lidar_sleeves():
    """The LiDAR mount's sleeves, one solid: each adapter bolt's through
    BaseLid_F and the pedestal's flange, from the nut to the adapter, and
    each foot bolt's through the pedestal's tab."""
    out = None
    for _name, x, y, _z in lidar_fasteners():
        one = sleeve(Vector(x, y, P.LID_Z0 - P.SKIRT_SEAT_T), Vector(0, 0, 1),
                     P.LID_T + P.SKIRT_SEAT_T, P.LIDAR_BOLT_M)
        out = one if out is None else out.fuse(one)
    for _name, x, y, _z in pedestal_fasteners():
        out = out.fuse(sleeve(Vector(x, y, P.DECK_Z + P.DECK_T),
                              Vector(0, 0, 1), P.SKIRT_FLANGE_T,
                              P.SKIRT_BOLT_M))
    return out


def lidar_nut_turn(y):
    """The turn that sets a drawn hex square in a pedestal nut's slot, which
    runs along Y."""
    return (90.0 if y > 0 else -90.0) - 30.0


def pedestal_fasteners():
    """The pedestal's foot bolts, as (name, x, y, the foot tab's top face)."""
    return [("PedestalBolt_%d" % (k + 1), P.LIDAR_X + dx, dy,
             P.DECK_Z + P.DECK_T + P.SKIRT_FLANGE_T)
            for k, (dx, dy) in enumerate(P.LIDAR_FOOT_BOLTS)]


# The mast cover's screws (ADR-0025): each from its head on the channel
# piece's rear face, through the channel's post, the cover's wall and its pad,
# and the printed fit the screw draws shut, to the rivnut's flange.
COVER_SCREW = P.ISO_METRIC[P.MAST_COVER_SCREW_M]
COVER_WASHER = (COVER_SCREW["washer_od"], COVER_SCREW["washer_t"])
COVER_X = -P.MAST_COVER_W / 2 - P.MAST_CHANNEL_D
COVER_GRIP = -P.COL_SIDE / 2 - RIVNUT["flange_t"] - COVER_X
COVER_LENGTH = tapped_length(COVER_GRIP, 1.5 * COVER_SCREW["d"],
                             COVER_WASHER[1])
# what the stocked length puts into the rivnut, which must hold all of it
COVER_ENGAGE = COVER_LENGTH - COVER_WASHER[1] - COVER_GRIP
assert COVER_ENGAGE <= RIVNUT["le"], "the cover screw runs out of its rivnut"
INTO_COLUMN = Vector(1, 0, 0)


def cover_screws():
    """The cover's screws, as (name, x, y, z): each head's face on its
    channel piece, from the bottom."""
    return [("CoverScrew_%d" % (k + 1), COVER_X, SCREW_Y, z)
            for k, z in enumerate(cover_screw_z())]


# The D435's bracket (step 3.6): two countersunk bolts from the base's face
# through its sleeves, the cover's wall, the column's and the spigot's fit,
# into the top plug's spigot, no deeper than its cross bolts' thread; and a
# pivot screw through each cheek into the tongue, which locks it.
D435_M = P.ISO_METRIC[P.D435_BOLT_M]
D435_SPIGOT_X = (P.COL_SIDE - 2 * P.COL_WALL) / 2 - P.FORK_PLUG_FIT
D435_GRIP = D435_BASE_X[1] - D435_SPIGOT_X
D435_LENGTH = max(n for n in LENGTHS
                  if n - sink(P.D435_BOLT_M) - D435_GRIP <= P.FORK_CROSS_LE)
D435_ENGAGE = D435_LENGTH - sink(P.D435_BOLT_M) - D435_GRIP
assert D435_ENGAGE >= D435_M["d"], "the D435 bracket's bolts barely engage"
D435_WASHER = (D435_M["washer_od"], D435_M["washer_t"])
PIVOT_GRIP = P.D435_CHEEK_T + P.D435_FIT
PIVOT_LENGTH = tapped_length(PIVOT_GRIP, 1.5 * D435_M["d"], D435_WASHER[1])
PIVOT_ENGAGE = PIVOT_LENGTH - D435_WASHER[1] - PIVOT_GRIP
INTO_PLUG = Vector(-1, 0, 0)


def d435_bolts():
    """The bracket's base bolts, as (name, x, y, z) on the base's face."""
    return [("D435Bolt_%d" % (k + 1), D435_BASE_X[1], 0.0, z)
            for k, z in enumerate(P.D435_BOLT_Z)]


def d435_pivots():
    """The pivot screws, as (name, y of the cheek's outer face, inward
    axis)."""
    return [("D435Pivot_L", D435_CHEEK_OUT, Vector(0, -1, 0)),
            ("D435Pivot_R", -D435_CHEEK_OUT, Vector(0, 1, 0))]


def d435_sleeves():
    """The bracket's sleeves, one solid, each from the column's face through
    the top segment's front wall to the base."""
    out = None
    for _name, _x, y, z in d435_bolts():
        one = sleeve(Vector(P.COL_SIDE / 2, y, z), Vector(1, 0, 0),
                     P.MAST_COVER_W / 2 - P.COL_SIDE / 2, P.D435_BOLT_M)
        out = one if out is None else out.fuse(one)
    return out


def countersunk_screw(size, length):
    """A countersunk screw in the local frame, pointing +Z into the part,
    its head's top `sink` under the face."""
    return countersunk_head(size).fuse(Part.makeCylinder(
        P.ISO_METRIC[size]["d"] / 2, length,
        Vector(0, 0, sink(size)))).removeSplitter()


def cover_rivnuts():
    """The cover's rivnuts in the column's rear wall, one solid."""
    out = None
    for _name, _x, y, z in cover_screws():
        one = rivnut(Vector(-P.COL_SIDE / 2, y, z), INTO_COLUMN,
                     P.MAST_COVER_SCREW_M, P.COL_WALL)
        out = one if out is None else out.fuse(one)
    return out.removeSplitter()


# Deck 1's hold-downs (ADR-0026). A screw into the deck's own thread stops at
# its underside, so it engages the deck's whole 6 mm; params.py sets each
# stack's height from the screw's length. The driver's own screws go through
# its flange, with no washer, which the housing leaves no room for, into its
# upright's thread; the upright's foot screws have none either, so they fill
# the deck.
HOLD = P.ISO_METRIC[P.HOLD_M]
HOLD_WASHER = (HOLD["washer_od"], HOLD["washer_t"])
DECK_TOP = P.DECK_Z + P.DECK_T


def _into_deck(length, grip, above):
    """What a HOLD_M screw `length` long engages in deck 1, `above` being
    its washer or its countersunk head's sink."""
    engage = length - above - grip
    assert HOLD["d"] <= engage <= P.DECK_T + 1e-9, "a hold-down misses the deck"
    return engage


DRIVER_GRIP = P.DRV_FLANGE_T
DRIVER_LENGTH = tapped_length(DRIVER_GRIP, P.DRV_WEB_T, 0.0)
DRIVER_ENGAGE = DRIVER_LENGTH - DRIVER_GRIP
assert DRIVER_ENGAGE <= P.DRV_WEB_T, "the driver's screws run out of the web"
INTO_WEB = DRV_INTO_WEB
FOOT_LENGTH = max(n for n in LENGTHS if n - P.DRV_FOOT_T <= P.DECK_T)
FOOT_ENGAGE = _into_deck(FOOT_LENGTH, P.DRV_FOOT_T, 0.0)
PACK_GRIP = P.PACK_BAR_Z1 - DECK_TOP
PACK_ENGAGE = _into_deck(P.PACK_SCREW_L, PACK_GRIP, HOLD["washer_t"])
POWER_GRIP = P.POWER_Z0 - DECK_TOP
POWER_ENGAGE = _into_deck(P.POWER_SCREW_L, POWER_GRIP, sink(P.HOLD_M))
SHELF_GRIP = P.SHELF_Z0 - DECK_TOP
SHELF_ENGAGE = _into_deck(P.SHELF_SCREW_L, SHELF_GRIP, HOLD["washer_t"])


def driver_screws():
    """The driver's screws, as (name, x, y, z): each head's face on the
    flange, pointing into the upright."""
    return [("DriverBolt_%d" % (k + 1),)
            + tuple(drv_point(u, P.DRV_FLANGE_T, w))
            for k, (u, w) in enumerate(driver_holes()[0])]


# The front cliff blocks (ADR-0034): two screws each, up from under the block
# through its sleeves into deck 1's own thread, each filling the deck and
# stopping at its top face, on a large washer under the block.
CLIFF_WASHER = (P.CLIFF_WASHER_OD, P.CLIFF_WASHER_T)
CLIFF_GRIP = P.DECK_Z - P.CLIFF_BLOCK_Z0
CLIFF_ENGAGE = _into_deck(P.CLIFF_SCREW_L, CLIFF_GRIP, CLIFF_WASHER[1])
INTO_DECK = Vector(0, 0, 1)


def cliff_screws():
    """The front cliff blocks' screws, as (name, x, y, the block's
    underside), each pointing up."""
    return [("CliffBolt_%s%d" % (tag, k + 1), x, sy * y, P.CLIFF_BLOCK_Z0)
            for tag, sy in SIDES
            for k, (x, y) in enumerate(P.CLIFF_BLOCK_SCREWS)]


def cliff_sleeves():
    """The front cliff blocks' sleeves, one solid, each through its block
    from the washer up to deck 1."""
    out = None
    for _name, x, y, z in cliff_screws():
        one = sleeve(Vector(x, y, z), INTO_DECK, CLIFF_GRIP, P.HOLD_M)
        out = one if out is None else out.fuse(one)
    return out


def hold_screws():
    """The screws down into deck 1's thread, as (name, x, y, the face each
    stands on, length, head)."""
    out = [("DriverFootBolt_%d" % (k + 1), x, y, DECK_TOP + P.DRV_FOOT_T,
            FOOT_LENGTH, "socket")
           for k, (x, y) in enumerate(driver_foot_bolts())]
    for prefix, points, z, length, head in (
            ("PackBolt", PACK_POSTS, P.PACK_BAR_Z1, P.PACK_SCREW_L, "socket"),
            ("PowerTrayBolt", P.POWER_POSTS, P.POWER_Z0, P.POWER_SCREW_L,
             "countersunk"),
            ("ShelfBolt", P.PC_POSTS, P.SHELF_Z0, P.SHELF_SCREW_L, "socket")):
        out += [("%s_%d" % (prefix, k + 1), x, y, z, length, head)
                for k, (x, y) in enumerate(points)]
    return out

# The joints drawn from their holes' positions: each tie bracket's bolts to
# its dropout, the base and top plugs' cross bolts through the column's wall,
# the fork's bolts into the top plug's flange, and the camera's tripod screw.
# Each is (name, x, y, z, axis), the head's face and the axis into the joint.
TIE_GRIP = P.TIE_SEAT_T + P.BRK_T      # the head in the leg's spot-face
# A tie bolt's tip stands in the gap between its dropout and the motor's
# inboard end, which turns. So it is the longest stocked bolt whose tip keeps
# decisions.WHEEL_GAP_MIN off the plane of that end's face, CAN_POKE past the
# tyre, which bounds the whole end, and it has to fill its nut: the usual two
# threads past the nut would take the tip nearer that plane than that. The
# build prints the tip's true gap to the end, which is wider.
TIE_M = P.ISO_METRIC[P.TIE_BOLT_M]
# the dropout's face to the plane of the inboard end's face
TIE_ROOM = P.BRK_OFF - P.TYRE_W / 2.0 - P.CAN_POKE
TIE_TIP = dict((n, n - TIE_M["washer_t"] - TIE_GRIP) for n in LENGTHS)
TIE_LENGTH = max(n for n in LENGTHS
                 if TIE_TIP[n] <= TIE_ROOM - D.WHEEL_GAP_MIN)
assert TIE_TIP[TIE_LENGTH] >= TIE_M["washer_t"] + TIE_M["nut_m"], \
    "a tie bolt does not fill its nut"
FORK_WASHER = P.ISO_METRIC[P.FORK_BOLT_M]["washer_t"]
# through the flange's own thread, so its tip stands past the flange's face
FORK_LENGTH = tapped_length(P.FORK_FLANGE_T, P.FORK_PLUG_T, FORK_WASHER)
TRIPOD_GRIP = P.D435_TONGUE_UP + P.D435_TONGUE_DOWN


def tie_bolts():
    out = []
    for sgn in (1, -1):
        y_head = sgn * (P.TRACK / 2.0 - P.BRK_OFF - P.BRK_T - P.TIE_SEAT_T)
        for x, z, _d in dropout_holes():
            out.append((x, y_head, z, Vector(0, sgn, 0)))
    return [("TieBolt_%d" % (k + 1),) + t for k, t in enumerate(out)]


def plug_cross_bolts():
    face = P.COL_SIDE / 2.0
    out = []
    for axis, sign, off, z in cross_bolts():
        if axis == "x":
            out.append((sign * face, off, z, Vector(-sign, 0, 0)))
        else:
            out.append((off, sign * face, z, Vector(0, -sign, 0)))
    return [("PlugCrossBolt_%d" % (k + 1),) + t for k, t in enumerate(out)]


def fork_cross_bolts():
    face = P.COL_SIDE / 2.0
    out = []
    for inset in (P.FORK_CROSS_END, P.FORK_PLUG_H - P.FORK_CROSS_END):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            out.append((dx * face, dy * face, COL_Z1 - inset,
                        Vector(-dx, -dy, 0)))
    return [("ForkCrossBolt_%d" % (k + 1),) + t for k, t in enumerate(out)]


def fork_bolts():
    return [("ForkBolt_%d" % (k + 1), sx * P.FORK_BOLT, sy * P.FORK_BOLT,
             FORK_Z0 + P.FORK_FLANGE_T, Vector(0, 0, -1))
            for k, (sx, sy) in enumerate((sx, sy) for sx in (1, -1)
                                         for sy in (1, -1))]


def tripod_screws():
    return [("D435Screw_1", P.D435_X0 + P.D435_L / 2, 0.0,
             P.D435_PIVOT_Z - P.D435_TONGUE_DOWN, Vector(0, 0, 1))]


# Deck 2 and the mast shroud (ADR-0027): each shroud foot by a bolt through
# its sleeve into the base plug's flange, as the skirt's feet go into deck 1,
# and deck 2 by a screw from its counterbore into an insert in the shroud.
SHROUD_ENGAGE = (tapped_length(P.SHROUD_FOOT_T, P.DECK_T, SKIRT_WASHER[1])
                 - SKIRT_WASHER[1] - P.SHROUD_FOOT_T)
assert SHROUD_ENGAGE < P.PLUG_T, "a shroud bolt runs out of the flange"
DECK2_M = P.ISO_METRIC[P.DECK2_SCREW_M]
DECK2_WASHER = (DECK2_M["washer_od"], DECK2_M["washer_t"])
DECK2_GRIP = P.DECK2_T - P.DECK2_CB
DECK2_ENGAGE = P.DECK2_SCREW_L - DECK2_WASHER[1] - DECK2_GRIP
assert 1.5 * DECK2_M["d"] <= DECK2_ENGAGE <= P.INSERT[P.DECK2_SCREW_M]["le"]


def shroud_bolts():
    """The shroud's foot bolts, as (name, x, y, the tab's top face)."""
    return [("ShroudBolt_%d" % (k + 1), x, y, P.COL_Z0 + P.SHROUD_FOOT_T)
            for k, (x, y) in enumerate(P.SHROUD_FEET)]


def deck2_screws():
    """Deck 2's screws, as (name, x, y, each counterbore's floor)."""
    a, z = P.DECK2_SCREW_AT, P.DECK2_Z0 + DECK2_GRIP
    return [("Deck2Screw_%d" % (k + 1), sx * a, sy * a, z)
            for k, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1),
                                          (-1, -1)))]


def shroud_sleeves():
    """The shroud's foot sleeves, one solid, each through its tab."""
    out = None
    for _name, x, y, _z in shroud_bolts():
        one = sleeve(Vector(x, y, P.COL_Z0), Vector(0, 0, 1),
                     P.SHROUD_FOOT_T, P.SHROUD_BOLT_M)
        out = one if out is None else out.fuse(one)
    return out


def shroud_inserts():
    """Deck 2's inserts, one solid, each flush with the shroud's top."""
    out = None
    for _name, x, y, _z in deck2_screws():
        one = insert(Vector(x, y, P.DECK2_Z0), Vector(0, 0, -1),
                     P.DECK2_SCREW_M)
        out = one if out is None else out.fuse(one)
    return out


# The rear guards (ADR-0032): countersunk screws down from deck 1's top,
# flush, through the deck into heat-set inserts in the guards' blocks. The
# shortest stocked screw that fills 1.5 x d of its insert's thread; its tip
# may run on past the insert into the pocket's melt room, short of its floor.
GUARD_M = P.ISO_METRIC[P.REAR_GUARD_SCREW_M]
GUARD_INSERT = P.INSERT[P.REAR_GUARD_SCREW_M]
GUARD_TIP = dict((n, n - sink(P.REAR_GUARD_SCREW_M) - P.DECK_T)
                 for n in LENGTHS)
GUARD_LENGTH = min(n for n in LENGTHS
                   if min(GUARD_TIP[n], GUARD_INSERT["le"])
                   >= 1.5 * GUARD_M["d"])
GUARD_ENGAGE = min(GUARD_TIP[GUARD_LENGTH], GUARD_INSERT["le"])
assert GUARD_TIP[GUARD_LENGTH] < GUARD_INSERT["le"] + P.INSERT_MELT, \
    "a rear guard's screw bottoms in its insert's pocket"


def rear_guard_screws():
    """The rear guards' screws, as (name, x, y, deck 1's top face)."""
    count = {}
    out = []
    for side, x, y in guard_screws():
        count[side] = count.get(side, 0) + 1
        out.append(("RearGuardScrew_%s%d" % (side, count[side]), x, y,
                    P.DECK_Z + P.DECK_T))
    return out


def rear_guard_inserts():
    """The rear guards' inserts, one solid, each flush with its guard's
    top, against deck 1's underside."""
    out = None
    for _name, x, y, _z in rear_guard_screws():
        one = insert(Vector(x, y, P.DECK_Z), Vector(0, 0, -1),
                     P.REAR_GUARD_SCREW_M)
        out = one if out is None else out.fuse(one)
    return out


# Parts a joint holds without passing through them, by the joint that holds
# them: a bought product's own pieces, and the pads its hold-down clamps.
CARRIED = {"Tyre_": "Axle", "MotorCan_": "Axle", "MotorCap_": "Axle",
           "Axle_": "Axle", "CasterWheel_": "CasterStem",
           "Driver_Terminals": "DriverBolt",
           "PackPads": "PackBolt", "MiniPCPads": "ShelfBolt"}


def socket_reach(x, y, z_nut, size, z_floor=0.0):
    """The room a socket and its extension need to reach a nut from below:
    a cylinder from the nut's lower face down to the floor."""
    od = SOCKET_OVER_NUT * P.ISO_METRIC[size]["nut_s"]
    return Part.makeCylinder(od / 2, z_nut - z_floor, Vector(x, y, z_floor))


def spine_bolts():
    """The bolts down through deck 1 to nuts under it, as (name, x, y, face
    they stand on, grip, size, head): the four mast bolts through the plug's
    flange, deck 1 and the spine's pad; the four deck bolts through deck 1,
    the spine's cross-bar and a tie bracket's leg; and the bolts through
    deck 1 and the spine's stem."""
    out = []
    z_deck = P.DECK_Z + P.DECK_T
    grip_mast = P.PLUG_T + P.DECK_T + P.SPINE_T
    grip_deck = P.DECK_T + P.SPINE_T + P.TIE_T
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            out.append(("MastBolt_%d" % i, sx * P.MAST_BOLT, sy * P.MAST_BOLT,
                        P.COL_Z0, grip_mast, P.MAST_BOLT_M, "socket"))
    for k, (x, y) in enumerate(deck_bolts()):
        out.append(("DeckBolt_%d" % (k + 1), x, y, z_deck, grip_deck,
                    P.SPINE_BOLT_M, "socket"))
    for k, (x, y) in enumerate(stem_bolts()):
        out.append(("StemBolt_%d" % (k + 1), x, y, z_deck,
                    P.DECK_T + P.SPINE_T, P.SPINE_STEM_BOLT_M,
                    P.SPINE_STEM_BOLT_HEAD))
    return out


def axle_parts(sgn):
    """The spacer from the motor's collar to the dropout, and the washer and
    nut the motor ships with, on the dropout's inboard face."""
    y_collar, _y_flats, _y_end = axle_faces(sgn)
    y_out = sgn * (P.TRACK / 2.0 - P.BRK_OFF)          # dropout, outboard
    y_in = y_out - sgn * P.BRK_T                       # and inboard
    n_in = Vector(0, -sgn, 0)                          # toward the centre
    at_out = Vector(P.AXLE_X, y_collar, P.AXLE_Z)
    gap = abs(y_collar - y_out)
    spacer = _place(_ring(P.AXLE_COLLAR_D, P.AXLE_SPACER_BORE, gap).cut(
        Part.makeCylinder(P.AXLE_SPACER_CB / 2, P.AXLE_SPIGOT_L + 1.5,
                          Vector(0, 0, -1))), at_out, n_in)
    at_in = Vector(P.AXLE_X, y_in, P.AXLE_Z)
    stack = _ring(P.AXLE_WASHER_OD, P.AXLE_THREAD_D, P.AXLE_WASHER_T).fuse(
        _hex(P.AXLE_NUT_S, P.AXLE_NUT_M, P.AXLE_WASHER_T).cut(
            Part.makeCylinder(P.AXLE_THREAD_D / 2, P.AXLE_WASHER_T
                              + P.AXLE_NUT_M + 2, Vector(0, 0, -1))))
    return spacer, _place(stack.removeSplitter(), at_in, n_in)


def parts():
    """The stacks, and each one's socket room as (name, solid, x, y, length,
    size) for the assembly to check."""
    stacks, reach = [], []
    for name, x, y, z_top, grip, size, head in spine_bolts():
        solid, length, z_nut = bolt_stack(x, y, z_top, grip, size, head)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
        reach.append(("Res_Socket_%s" % name, socket_reach(x, y, z_nut, size),
                      length, size))
    for name, x, y, z_top in skirt_bolts():
        solid, _length = tapped_stack(x, y, z_top, P.SKIRT_FLANGE_T, P.DECK_T,
                                      P.SKIRT_BOLT_M, SKIRT_WASHER)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z_top in lid_fasteners():
        solid, _length = captive_stack(x, y, z_top, LID_GRIP, P.LID_BOLT_M,
                                       LID_WASHER, nut_turn(x, y))
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z_top in lidar_fasteners():
        solid, _length = captive_stack(x, y, z_top, LIDAR_GRIP,
                                       P.LIDAR_BOLT_M, LID_WASHER,
                                       lidar_nut_turn(y))
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z_top in pedestal_fasteners():
        solid, _length = tapped_stack(x, y, z_top, P.SKIRT_FLANGE_T, P.DECK_T,
                                      P.SKIRT_BOLT_M, SKIRT_WASHER)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z in d435_bolts():
        solid = _place(countersunk_screw(P.D435_BOLT_M, D435_LENGTH),
                       Vector(x, y, z), INTO_PLUG)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, y, n in d435_pivots():
        solid = _place(_headed(0, 0, 0, P.D435_BOLT_M, D435_WASHER,
                               PIVOT_LENGTH).removeSplitter(),
                       Vector(P.D435_PIVOT_X, y, P.D435_PIVOT_Z), -n)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    # drawn pointing down, then turned to point into the column
    for name, x, y, z in cover_screws():
        solid = _place(_headed(0, 0, 0, P.MAST_COVER_SCREW_M, COVER_WASHER,
                               COVER_LENGTH, "button").removeSplitter(),
                       Vector(x, y, z), -INTO_COLUMN)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z in driver_screws():
        solid = _place(_headed(0, 0, 0, P.HOLD_M, None,
                               DRIVER_LENGTH).removeSplitter(),
                       Vector(x, y, z), -INTO_WEB)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z, length, head in hold_screws():
        if head == "countersunk":
            solid = _place(countersunk_screw(P.HOLD_M, length),
                           Vector(x, y, z), Vector(0, 0, -1))
        else:
            washer = None if name.startswith("DriverFoot") else HOLD_WASHER
            solid = _headed(x, y, z, P.HOLD_M, washer,
                            length).removeSplitter()
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    # drawn pointing down from the washer's face, then turned to point up
    for name, x, y, z in cliff_screws():
        solid = _place(_headed(0, 0, 0, P.HOLD_M, CLIFF_WASHER,
                               P.CLIFF_SCREW_L).removeSplitter(),
                       Vector(x, y, z), -INTO_DECK)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z_top in shroud_bolts():
        solid, _length = tapped_stack(x, y, z_top, P.SHROUD_FOOT_T,
                                      SHROUD_ENGAGE, P.SHROUD_BOLT_M,
                                      SKIRT_WASHER)
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z_top in deck2_screws():
        solid = _headed(x, y, z_top, P.DECK2_SCREW_M, DECK2_WASHER,
                        P.DECK2_SCREW_L, "button").removeSplitter()
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    for name, x, y, z_top in rear_guard_screws():
        solid = _place(countersunk_screw(P.REAR_GUARD_SCREW_M, GUARD_LENGTH),
                       Vector(x, y, z_top), Vector(0, 0, -1))
        assert solid.isValid() and len(solid.Solids) == 1, name
        stacks.append((name, solid, 0.0))
    tie = nut_stack(P.TIE_BOLT_M, TIE_GRIP, TIE_LENGTH)
    fork = _headed(0, 0, 0, P.FORK_BOLT_M,
                   (P.ISO_METRIC[P.FORK_BOLT_M]["washer_od"], FORK_WASHER),
                   FORK_LENGTH)
    for points, shape in (
            (tie_bolts(), tie),
            (plug_cross_bolts(), _headed(0, 0, 0, P.PLUG_CROSS_M, None,
                                         P.PLUG_CROSS_L)),
            (fork_cross_bolts(), _headed(0, 0, 0, P.FORK_BOLT_M, None,
                                         P.FORK_CROSS_L, P.FORK_CROSS_HEAD)),
            (fork_bolts(), fork),
            (tripod_screws(), _headed(0, 0, 0, P.D435_TRIPOD, None,
                                      P.D435_TRIPOD_SCREW_L))):
        shape = shape.removeSplitter()
        for name, x, y, z, n in points:
            solid = _place(shape, Vector(x, y, z), -n)
            assert solid.isValid() and len(solid.Solids) == 1, name
            stacks.append((name, solid, 0.0))
    for side, sgn in SIDES:
        spacer, axle_nut = axle_parts(sgn)
        for name, solid in (("AxleSpacer_" + side, spacer),
                            ("AxleNut_" + side, axle_nut)):
            assert solid.isValid() and len(solid.Solids) == 1, name
            stacks.append((name, solid, 0.0))
    return stacks, reach


# ------------------------------------------------------------- the records

def joints():
    """Every joint whose holes the model draws."""
    down = (0, 0, -1)
    out = []
    by = {"MastBolt": [], "DeckBolt": [], "StemBolt": []}
    grips = {}
    for name, x, y, z_top, grip, _size, _head in spine_bolts():
        kind = name.split("_")[0]
        by[kind].append((x, y, z_top) + down)
        grips[kind] = grip
    out.append(Joint(
        "MastBolt", "nut", P.MAST_BOLT_M, "clamped",
        (("ColumnBasePlug", "clear"), ("Deck1", "clear"), ("Spine", "clear")),
        tuple(by["MastBolt"]), grips["MastBolt"], 0.0, True, "mast",
        hex_key(P.MAST_BOLT_M) + ", from above",
        socket(P.MAST_BOLT_M) + ", from below", True,
        study="mast-foot-fixing"))
    # Checked by v3's base FEA, the chassis plan's step v3.9, which is not
    # written yet, so nothing checks this joint now: v2's FEA meshed v2's
    # spine, not the T-spine's cross-bar these pass.
    out.append(Joint(
        "DeckBolt", "nut", P.SPINE_BOLT_M, "clamped",
        (("Deck1", "clear"), ("Spine", "clear"), ("TieBracket_", "clear")),
        tuple(by["DeckBolt"]), grips["DeckBolt"], 0.0, True, "deck",
        hex_key(P.SPINE_BOLT_M) + ", from above",
        socket(P.SPINE_BOLT_M) + ", from below", True, study="fea-base-v3"))
    out.append(Joint(
        "StemBolt", "nut", P.SPINE_STEM_BOLT_M, "clamped",
        (("Deck1", "clear"), ("Spine", "clear")),
        tuple(by["StemBolt"]), grips["StemBolt"], 0.0, True, "deck",
        hex_key(P.SPINE_STEM_BOLT_M, P.SPINE_STEM_BOLT_HEAD) + ", from above",
        socket(P.SPINE_STEM_BOLT_M) + ", from below", True,
        P.SPINE_STEM_BOLT_HEAD, study="spine-loads"))

    # Each rear guard up under deck 1, by countersunk screws from the deck's
    # top into M3 heat-set inserts in its blocks (ADR-0032), ADR-0015's
    # locating class: the guard carries no clamp, only a push on it. It names
    # shell-fixing.py, the study of the locating joints on M3 inserts, which
    # checks it in its section 12. ADR-0032 also holds the guard to a
    # published guarding standard before the build.
    out.append(Joint(
        "RearGuardScrew", "tapped", P.REAR_GUARD_SCREW_M, "locating",
        (("Deck1", "clear"), ("RearGuard_", "clear"),
         ("RearGuardInserts", "tap")),
        tuple((x, y, z) + down for _n, x, y, z in rear_guard_screws()),
        P.DECK_T, GUARD_ENGAGE, False, "guard",
        hex_key(P.REAR_GUARD_SCREW_M, "countersunk") + ", from above, before "
        "the skirt goes on", "none, a heat-set insert in the guard", True,
        "countersunk", study="shell-fixing"))

    # Each skirt panel's foot into deck 1's own thread, from above, through
    # a sleeve in the flange that carries the clamp.
    out.append(Joint(
        "SkirtBolt", "tapped", P.SKIRT_BOLT_M, "clamped",
        (("SkirtSleeves", "clear"), ("BaseSkirt_", "clear"),
         ("Deck1", "tap")),
        tuple((x, y, z) + down for _n, x, y, z in skirt_bolts()),
        P.SKIRT_FLANGE_T, P.DECK_T, True, "skirt",
        hex_key(P.SKIRT_BOLT_M) + ", from above",
        "none, a tapped hole", True, "socket", SKIRT_WASHER,
        study="skirt-fixing"))

    # Each lid plate onto its panel's seat, through a sleeve in both, to a
    # nut slid into a block under the seat (ADR-0020). Checked by v3's skirt
    # FEA, step v3.9, which is not written yet, so nothing checks this joint
    # now: v2's FEA priced v2's lid bolts, not these.
    lid = lid_fasteners()
    out.append(Joint(
        "LidBolt", "captive", P.LID_BOLT_M, "clamped",
        (("LidSleeves", "clear"), ("BaseLid_", "clear"),
         ("BaseSkirt_", "clear")),
        tuple((x, y, z) + down for _n, x, y, z in lid), LID_GRIP, 0.0, True,
        "lid", hex_key(P.LID_BOLT_M) + ", from above",
        "none, the nut is held in its block", True, "socket", LID_WASHER,
        tuple(nut_turn(x, y) for _n, x, y, _z in lid), "fea-skirt-v3"))

    # The LiDAR's adapter down through BaseLid_F into the pedestal's flange,
    # to nuts held in its blocks (ADR-0024), and the pedestal's foot into
    # deck 1's own thread, as the skirt's is.
    lidar = lidar_fasteners()
    out.append(Joint(
        "LidarBolt", "captive", P.LIDAR_BOLT_M, "clamped",
        (("LidarAdapter", "clear"), ("LidarSleeves", "clear"),
         ("BaseLid_F", "clear"), ("LidarPedestal", "clear")),
        tuple((x, y, z) + down for _n, x, y, z in lidar), LIDAR_GRIP, 0.0,
        True, "lidar", hex_key(P.LIDAR_BOLT_M) + ", from above",
        "none, the nut is held in its block", True, "socket", LID_WASHER,
        tuple(lidar_nut_turn(y) for _n, _x, y, _z in lidar), "lidar-mount"))
    out.append(Joint(
        "PedestalBolt", "tapped", P.SKIRT_BOLT_M, "clamped",
        (("LidarSleeves", "clear"), ("LidarPedestal", "clear"),
         ("Deck1", "tap")),
        tuple((x, y, z) + down for _n, x, y, z in pedestal_fasteners()),
        P.SKIRT_FLANGE_T, P.DECK_T, True, "pedestal",
        hex_key(P.SKIRT_BOLT_M) + ", from above",
        "none, a tapped hole", True, "socket", SKIRT_WASHER,
        study="lidar-mount"))
    # The LiDAR's own countersunk screws, up through the adapter into the
    # thread in its legs' feet; fitted on the bench, and not drawn.
    out.append(Joint(
        "LidarScrew", "tapped", P.LIDAR_LEG_M, "locating",
        (("LidarAdapter", "clear"), ("Lidar_A1M8", "tap")),
        tuple((P.LIDAR_X + dx, dy, P.LID_Z1, 0, 0, 1)
              for dx, dy in P.LIDAR_LEGS),
        P.LIDAR_ADAPTER_T, P.LIDAR_SCREW_L - P.LIDAR_ADAPTER_T, False,
        "lidar", "a T8 driver, from under the adapter",
        "none, the LiDAR's own thread", False, "countersunk",
        study="lidar-mount"))

    def placed(points):
        return tuple((x, y, z) + tuple(n) for _n, x, y, z, n in points)

    # Each tie bracket's leg to its dropout: head on the leg's inboard face,
    # nut on the dropout's outboard face, in the gap before the motor's
    # inboard end.
    out.append(Joint(
        "TieBolt", "nut", P.TIE_BOLT_M, "clamped",
        (("TieBracket_", "clear"), ("Dropout_", "clear")),
        placed(tie_bolts()), TIE_GRIP, 0.0, True, "drive",
        hex_key(P.TIE_BOLT_M) + ", from inboard",
        spanner(P.TIE_BOLT_M) + ", from the side, between the dropout and "
        "the motor's inboard end", True, study="caster-dropout-fixing"))

    # The base plug's cross bolts and the top plug's, through the column's
    # wall into its plug's spigot.
    out.append(Joint(
        "PlugCrossBolt", "tapped", P.PLUG_CROSS_M, "clamped",
        (("Column", "clear"), ("ColumnBasePlug", "tap")),
        placed(plug_cross_bolts()), P.COL_WALL + P.SPIGOT_FIT,
        P.PLUG_CROSS_ENGAGE, False, "mast",
        hex_key(P.PLUG_CROSS_M) + ", from outside the column",
        "none, a tapped hole", True, study="mast-foot-fixing"))
    out.append(Joint(
        "ForkCrossBolt", "tapped", P.FORK_BOLT_M, "clamped",
        (("Column", "clear"), ("ColumnTopPlug", "tap")),
        placed(fork_cross_bolts()), P.COL_WALL + P.FORK_PLUG_FIT,
        P.FORK_CROSS_ENGAGE, False, "fork",
        hex_key(P.FORK_BOLT_M, P.FORK_CROSS_HEAD)
        + ", from outside the column",
        "none, a tapped hole", True, P.FORK_CROSS_HEAD, study="yoke-fork"))

    # The D435's bracket into the top plug through the cover, the tongue on
    # its pivots, and the camera on the tongue by its own tripod thread,
    # fitted on the bench and not drawn.
    out.append(Joint(
        "D435Bolt", "tapped", P.D435_BOLT_M, "clamped",
        (("D435Bracket", "clear"), ("D435Sleeves", "clear"),
         ("MastCover_%d" % P.MAST_COVER_N, "clear"), ("Column", "clear"),
         ("ColumnTopPlug", "tap")),
        tuple((x, y, z) + tuple(INTO_PLUG) for _n, x, y, z in d435_bolts()),
        D435_GRIP, D435_ENGAGE, False, "camera",
        hex_key(P.D435_BOLT_M, "countersunk") + ", from the front, the "
        "camera off", "none, a tapped hole", True, "countersunk",
        study="d435-bracket", off=("D435Tongue", "DepthCam_D435")))
    out.append(Joint(
        "D435Pivot", "tapped", P.D435_BOLT_M, "clamped",
        (("D435Bracket", "clear"), ("D435Tongue", "tap")),
        tuple((P.D435_PIVOT_X, y, P.D435_PIVOT_Z) + tuple(n)
              for _n, y, n in d435_pivots()),
        PIVOT_GRIP, PIVOT_ENGAGE, True, "camera",
        hex_key(P.D435_BOLT_M) + ", from each side, under the camera",
        "none, a tapped hole", True, "socket", D435_WASHER,
        study="d435-bracket"))
    tripod = P.thread(P.D435_TRIPOD)
    out.append(Joint(
        "D435Screw", "tapped", P.D435_TRIPOD, "clamped",
        (("D435Tongue", "clear"), ("DepthCam_D435", "tap")),
        placed(tripod_screws()), TRIPOD_GRIP,
        P.D435_TRIPOD_SCREW_L - TRIPOD_GRIP, False, "camera",
        "%g mm hex key, from under the tongue" % tripod["key"],
        "none, the camera's own thread", True, study="d435-bracket"))

    # Each mast-cover segment by two screws through its channel piece into
    # rivnuts in the column's rear wall (ADR-0025).
    out.append(Joint(
        "CoverScrew", "tapped", P.MAST_COVER_SCREW_M, "rivnut",
        (("MastChannel_", "clear"), ("MastCover_", "clear"),
         ("Column", "clear"), ("MastRivnuts", "tap")),
        tuple((x, y, z) + tuple(INTO_COLUMN)
              for _n, x, y, z in cover_screws()),
        COVER_GRIP, COVER_ENGAGE, True, "cover",
        hex_key(P.MAST_COVER_SCREW_M, "button") + ", from behind",
        "none, a rivnut in the column", True, "button", COVER_WASHER,
        study="shell-fixing"))

    # The fork's plate onto the top plug's flange, through its sleeves.
    out.append(Joint(
        "ForkBolt", "tapped", P.FORK_BOLT_M, "clamped",
        (("ForkSleeves", "clear"), ("TiltFork", "clear"),
         ("ColumnTopPlug", "tap")), placed(fork_bolts()), P.FORK_FLANGE_T,
        P.FORK_PLUG_T, True, "fork", hex_key(P.FORK_BOLT_M) + ", from above",
        "none, a tapped hole", True, study="yoke-fork"))

    # Each motor's shaft through its dropout's slot, clamped by the nut it
    # ships with against a spacer on its collar. The shaft is the motor's,
    # drawn as a part, so only the nut's room is checked here.
    out.append(Joint(
        "Axle", "axle", "M16", "clamped",
        (("AxleSpacer_", "clear"), ("Dropout_", "clear")),
        tuple((P.AXLE_X, sgn * (P.TRACK / 2.0 - P.BRK_OFF - P.BRK_T),
               P.AXLE_Z, 0, -sgn, 0) for sgn in (1, -1)),
        0.0, 0.0, True, "drive",
        "none; the flats in the slot hold the shaft",
        "%g mm socket, from inboard, the tie bracket off" % P.AXLE_NUT_S,
        True, study="caster-dropout-fixing", off=("TieBracket_",)))

    # The caster's own stem bolt, up through its swivel head and deck 1 to a
    # nut on top. The stem is ASSUMED, so its head is the seller's.
    z_head = P.CASTER_H - CAST_HEAD_T
    out.append(Joint(
        "CasterStem", "stem", P.CASTER_BOLT_M, "clamped",
        (("CasterSwivel_", "clear"), ("Deck1", "clear")),
        tuple((x, y, z_head, 0, 0, 1) for _n, x, y in STATIONS),
        P.DECK_Z + P.DECK_T - z_head, 0.0, True, "casters",
        "the caster's own, pending the seller",
        socket(P.CASTER_BOLT_M) + ", from above", False,
        study="caster-dropout-fixing"))

    # Deck 1's hold-downs (ADR-0026): the driver by its own flange into its
    # upright, and the upright's foot, the pack's bars through their posts,
    # the power block's tray through its spacers and the shelf plate through
    # its spacers and the PC's tray, all into deck 1's own thread. A printed
    # tray or frame round a post is passed, not clamped.
    held = {}
    for name, x, y, z, _length, _head in hold_screws():
        held.setdefault(name.split("_")[0], []).append((x, y, z) + down)
    key = hex_key(P.HOLD_M) + ", from above"
    out.append(Joint(
        "DriverFootBolt", "tapped", P.HOLD_M, "clamped",
        (("DriverBracket", "clear"), ("Deck1", "tap")),
        tuple(held["DriverFootBolt"]), P.DRV_FOOT_T, FOOT_ENGAGE, False,
        "driver", key, "none, a tapped hole", True, study="hold-downs"))
    out.append(Joint(
        "DriverBolt", "tapped", P.HOLD_M, "clamped",
        (("Driver_ZLAC8015D", "clear"), ("DriverBracket", "tap")),
        tuple((x, y, z) + tuple(INTO_WEB) for _n, x, y, z in driver_screws()),
        DRIVER_GRIP, DRIVER_ENGAGE, False, "driver",
        hex_key(P.HOLD_M) + ", from in front of the driver, before the mini "
        "PC goes in", "none, a tapped hole", True, study="hold-downs"))
    out.append(Joint(
        "PackBolt", "tapped", P.HOLD_M, "clamped",
        (("PackBars", "clear"), ("PackPosts", "clear"),
         ("Battery_Tray", "clear"), ("Deck1", "tap")),
        tuple(held["PackBolt"]), PACK_GRIP, PACK_ENGAGE, True, "payload",
        key, "none, a tapped hole", True, "socket", HOLD_WASHER,
        study="hold-downs"))
    out.append(Joint(
        "PowerTrayBolt", "tapped", P.HOLD_M, "clamped",
        (("PowerTray", "clear"), ("PowerSpacers", "clear"), ("Deck1", "tap")),
        tuple(held["PowerTrayBolt"]), POWER_GRIP, POWER_ENGAGE, False,
        "payload", hex_key(P.HOLD_M, "countersunk") + ", from above, the "
        "block off its tray", "none, a tapped hole", True, "countersunk",
        study="hold-downs", off=("PowerBlock",)))
    out.append(Joint(
        "ShelfBolt", "tapped", P.HOLD_M, "clamped",
        (("ShelfPlate", "clear"), ("MiniPCSpacers", "clear"),
         ("MiniPCFrame", "clear"), ("MiniPCTray", "clear"),
         ("Deck1", "tap")),
        tuple(held["ShelfBolt"]), SHELF_GRIP, SHELF_ENGAGE, True, "payload",
        key, "none, a tapped hole", True, "socket", HOLD_WASHER,
        study="hold-downs"))
    # Each front cliff block up under deck 1, through its sleeves into the
    # deck's own thread from below (ADR-0034), as the hold-downs go in from
    # above; its body's screws to it wait on the sensor (OPEN). hold-downs.py
    # is the study of what is screwed into deck 1's thread, and it does not
    # read this joint yet.
    out.append(Joint(
        "CliffBolt", "tapped", P.HOLD_M, "clamped",
        (("CliffSleeves", "clear"), ("CliffBlock_", "clear"),
         ("Deck1", "tap")),
        tuple((x, y, z) + tuple(INTO_DECK) for _n, x, y, z in cliff_screws()),
        CLIFF_GRIP, CLIFF_ENGAGE, True, "cliff",
        hex_key(P.HOLD_M) + ", from below", "none, a tapped hole", True,
        "socket", CLIFF_WASHER, study="hold-downs"))
    # Deck 2 and the mast shroud (ADR-0027): the shroud's feet into the base
    # plug's flange, clamped through sleeves, and deck 2 into the shroud's
    # inserts, ADR-0015's locating class.
    out.append(Joint(
        "ShroudBolt", "tapped", P.SHROUD_BOLT_M, "clamped",
        (("ShroudSleeves", "clear"), ("MastShroud", "clear"),
         ("ColumnBasePlug", "tap")),
        tuple((x, y, z) + down for _n, x, y, z in shroud_bolts()),
        P.SHROUD_FOOT_T, SHROUD_ENGAGE, True, "shroud",
        hex_key(P.SHROUD_BOLT_M) + ", from above, deck 2 off",
        "none, a tapped hole", True, "socket", SKIRT_WASHER,
        study="deck2-fixing"))
    out.append(Joint(
        "Deck2Screw", "tapped", P.DECK2_SCREW_M, "locating",
        (("Deck2", "clear"), ("MastShroud", "clear"),
         ("ShroudInserts", "tap")),
        tuple((x, y, z) + down for _n, x, y, z in deck2_screws()),
        DECK2_GRIP, DECK2_ENGAGE, True, "deck2",
        hex_key(P.DECK2_SCREW_M, "button") + ", from above",
        "none, a heat-set insert in the shroud", True, "button",
        DECK2_WASHER, study="deck2-fixing"))
    assert all(j.step in STEPS for j in out)
    assert set(PLACED.values()) | set(NUTS_IN.values()) <= set(STEPS)
    names = set(j.name for j in out)
    assert set(NUTS_IN) | set(BENCH) | set(DRAWN_AS) <= names
    assert all(j.study for j in out), "a joint no study checks"
    assert set(CARRIED.values()) <= set(j.name for j in out)
    return out


def matches(pattern, name):
    """A record's part name, where one ending in '_' stands for either
    side's part."""
    return name.startswith(pattern) if pattern.endswith("_") \
        else name == pattern


# ------------------------------------------------------ the check, on solids

def probes(j):
    """For each fastener in `j`: (shank, ring, head room, nut room).

    The shank is the bolt's own diameter through the clear parts and its tap
    drill through the thread, and must meet none of the parts it names. The
    ring stands just outside the clearance hole and must meet each of them.
    The rooms are a washer and head outside the head's face, or a
    countersunk head's own cone inside it, and a washer, nut and two threads
    beyond the far face; a tapped joint has no nut, and a caster's stem head
    is the seller's. A captive nut's room is its washer, the nut itself,
    square in its pocket, and the bolt's end past it, so its pocket must be
    cut to them. A
    motor's axle is its shaft, a
    part of the model: only its nut's room is taken, from the dropout's
    inboard face, with the nut the motor ships with.
    """
    m = P.thread(j.size)
    washer_od, washer_t = j.washer or (m["washer_od"], m["washer_t"])
    washer = washer_t if j.washers else 0.0
    out = []
    for i, (x, y, z, nx, ny, nz) in enumerate(j.at):
        at, n = Vector(x, y, z), Vector(nx, ny, nz)
        if j.kind == "axle":
            od = 2 * max(P.AXLE_WASHER_OD / 2,
                         P.AXLE_NUT_S / math.sqrt(3.0))
            room = _ring(od, P.AXLE_THREAD_D,
                         P.AXLE_WASHER_T + P.AXLE_NUT_M)
            out.append((None, None, None, _place(room, at, n)))
            continue
        shank = Part.makeCylinder(m["d"] / 2, j.grip)
        if j.engage:
            shank = shank.fuse(Part.makeCylinder(
                m["tap"] / 2, j.engage, Vector(0, 0, j.grip)))
        ring = _ring(m["washer_od"], m["clear"] + 0.6, j.grip + j.engage)
        head = None
        if j.head == "countersunk":
            head = countersunk_head(j.size)
        elif j.kind != "stem":
            head_d, head_k = head_dims(j.size, j.head)
            head = Part.makeCylinder(head_d / 2, head_k,
                                     Vector(0, 0, -washer - head_k))
            if washer:
                head = head.fuse(Part.makeCylinder(
                    washer_od / 2, washer, Vector(0, 0, -washer)))
        tail = None
        if j.kind in ("nut", "stem"):
            tail = Part.makeCylinder(
                m["washer_od"] / 2 if washer else m["nut_s"] / 2,
                washer + m["nut_m"] + 2 * m["pitch"], Vector(0, 0, j.grip))
        placed = [None if s is None else _place(s, at, n)
                  for s in (shank, ring, head, tail)]
        if j.kind == "captive":
            # drawn where it stands, since its turn is about Z: the washer
            # against the far face, the nut on it and the bolt's end
            assert abs(abs(nz) - 1.0) < 1e-9, "a captive nut stands on Z"
            z_face = z + nz * j.grip
            wash = washer if j.washers else 0.0
            z_w = z_face if nz > 0 else z_face - wash
            z_lo = z_w + wash if nz > 0 else z_w - m["nut_m"]
            tail = _hex(m["nut_s"], m["nut_m"])
            tail.rotate(Vector(0, 0, 0), Vector(0, 0, 1), j.turns[i])
            tail.translate(Vector(x, y, z_lo))
            if wash:
                tail = tail.fuse(Part.makeCylinder(washer_od / 2, wash,
                                                   Vector(x, y, z_w)))
            z_end = z_lo + m["nut_m"] if nz > 0 else z_lo - 2 * m["pitch"]
            placed[3] = tail.fuse(Part.makeCylinder(
                m["d"] / 2, 2 * m["pitch"], Vector(x, y, z_end)))
        out.append(tuple(placed))
    return out


def selftest():
    """A test joint of each kind the library draws, built on scratch plates
    and held to the same rules as the model's joints. Returns the kinds it
    built."""
    size, t = "M4", 3.0
    m = P.ISO_METRIC[size]
    at, n = Vector(0, 0, 0), Vector(0, 0, -1)
    plate = Part.makeBox(40, 40, t, Vector(-20, -20, -t))
    lower = Part.makeBox(40, 40, t, Vector(-20, -20, -2 * t))
    shank = _place(Part.makeCylinder(m["d"] / 2, 2 * t), at, n)
    done = []

    # a sleeve through two PETG plates, to a nut
    pocketed = [p.cut(sleeve_pocket(at, n, 2 * t, size))
                for p in (plate, lower)]
    s = sleeve(at, n, 2 * t, size)
    assert all(s.common(p).Volume < 1e-6 for p in pocketed)
    assert s.common(shank).Volume < 1e-6
    assert m["washer_od"] > P.SLEEVE_OD_OVER_D * m["d"], "no bearing on it"
    assert nut(Vector(0, 0, -2 * t), n, size).common(s).Volume < 1e-6
    done.append("sleeve")

    # an insert in a boss, whose melt is the ring between pocket and od
    boss = insert_boss(at, n, size).cut(insert_pocket(at, n, size))
    i = insert(at, n, size)
    melt = melt_ring(size)
    assert abs(i.common(boss).Volume - melt) < 0.01 * melt
    done.append("insert")

    # a rivnut in a 2 mm wall, the bolt through a plate into it
    wall = Part.makeBox(40, 40, P.COL_WALL, Vector(-20, -20, -P.COL_WALL))
    wall = wall.cut(rivnut_hole(at, n, P.COL_WALL, size))
    r = rivnut(at, n, size, P.COL_WALL)
    assert r.common(wall).Volume < 1e-6
    thread = _place(Part.makeCylinder(m["tap"] / 2, P.RIVNUT[size]["le"]),
                    at, n)
    assert thread.common(r).Volume < 1e-6
    done.append("rivnut")

    # a nut held captive in a printed pocket
    holder = Part.makeBox(40, 40, m["nut_m"] + 2, Vector(-20, -20, 0))
    holder = holder.cut(nut_pocket(at, Vector(0, 0, 1), size))
    assert nut(at, Vector(0, 0, 1), size).common(holder).Volume < 1e-6
    done.append("nut pocket")
    for solid in (s, i, r):
        assert solid.isValid() and len(solid.Solids) == 1
    return done
