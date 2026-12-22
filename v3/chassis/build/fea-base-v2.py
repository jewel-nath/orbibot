"""A linear FEA of v2's base structure under the pushes that load the mast.

Run:  "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/fea-base-v2.py

Frozen with v2: it reads the snapshot in build/v2/frozen/ through
paths.freeze, so a v3 edit cannot move it (build/v2/README.md).

Plan steps 2.4 and 3.2. The plates a push on the head crosses on its way
to the floor: deck 1, the spine with the four ears that double deck 1, both
dropouts, both tie brackets and the base plug's flange, built from v2's own
part modules, meshed by gmsh and solved by CalculiX, both bundled with
FreeCAD. It found that every fore-aft couple reaches the floor through deck
1 and its casters rather than through the spine and the dropouts, which is
what sized deck 1 (ADR-0017). It takes the better part of an hour, so
record-build.py runs it only when named.

THE IDEALISATION, which every figure below inherits:
  - each plate is its face in second-order triangles, extruded through its
    thickness into one layer of 15-node wedges - the element CalculiX itself
    expands a shell into; the angles are second-order tetrahedra
  - the parts touch nowhere. They are joined only at the bolts, over each
    washer's area on the faces a bolt clamps, no contact and no preload, in
    two joint models that bound friction. BONDED: each bolt is one rigid
    tie through its stack and never slips, so the plates it joins act as
    one. SLIPPED: every bolted joint has slipped, so each bolt holds its
    plates together along its axis and in tilt and nothing in their plane,
    except one statically determinate pair of bolts per interface that
    carries the net force across it. Each plate answers to the worse of
    the two, and the bolts' forces in each say which the joints can hold.
    A third model slips the ears' bolts alone, a state between the two
  - the spigot is rigid over its footprint on the flange, and the loads go
    in there: the push at the head as a force and its moment, and in the
    design case the robot's weight, doubled, at its CG
  - each caster is rigid over its 50 mm boss and holds the deck up at its
    contact, one trail out along X from its pivot - the front pair forward,
    the rear pair back - and nothing more: it turns and rolls
  - each wheel is rigid from the slot's flats down to where its tyre meets
    the floor, and the floor holds that point in X, Y and Z and in no
    rotation. A wheel on a floor hands the chassis a force and no moment,
    whatever its motor does: a holding motor's torque is the tyre's grip
    times the radius, which only moves that grip from the axle to the floor
  - deck 1's M4 taps, for the skirt's feet, the LiDAR pedestal and the
    hold-downs, are left undrilled. Each is a 3.3 mm drill, finer than the
    deck's mesh, and carries only its own part's load, which no case here
    applies; drilled, they would double the mesh past what this CalculiX
    solves. The far field keeps clear of each as it does of a tie
  - 6061-T6 throughout, linear elastic, and nothing measured

FOUR SETS OF CASES:
  - every support on the floor, a unit push fore-aft and sideways: where the
    moment goes while no caster has lifted
  - THE DESIGN CASE, statically consistent: the robot at the point of
    tipping, which puts its whole weight on the contacts it tips about, with
    the push and the weight both doubled for a shove. Five states - tipping
    about the front-left caster alone, the front pair, the rear-left caster,
    the rear pair and the left wheel. The wheels stay held in X and Y, so
    the push's own force goes out through them, as a holding motor lets it
  - THE RESTRAINED SHOVE on a base held down at its wheels: the wheels held
    as the floor holds them and able to pull, the casters only pushing, so
    at each heading the one caster set in which every caster pushes and
    every other lifts clear carries it
  - THE STOP AT A WALL: each rear caster's share of a stop's reaction,
    toward the wall through its wheel's axle, against deck 1's rear edge held
    along X where the wall's push comes in through the lid and the skirt's
    foot - where that reaction goes into deck 1
Each plate answers to decisions.BASE_PLATE_MIN_DESIGN and _SHOVE (ADR-0019).
The model is symmetric about the centreline, so the left side covers both.
A peak at a rigid tie's edge is singular in this model and grows with the
mesh, and the mesh is too coarse to resolve the wells' corner radii, so each
part also reports its FAR FIELD at two clearances from every tie, 1.5 and 3
plate thicknesses, and clear of those radii. The mesh check holds the far
field still; the two clearances show how much the figure owes to where the
line is drawn.
"""
import importlib.util
import math
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
paths.freeze("v2")

import numpy as np

import decisions as D
import params as P
from fea import TOL, Model, face_at, mesh_face, say, solve, validate, \
    von_mises
from v2 import casters, decks, drive, mast_foot


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The metal joints' bolt grade, preload and friction are that study's, and
# a stop's reaction at a wall is restrained-push's.
mf = _study("mast-foot-fixing")
rp = _study("restrained-push")

AL = P.MATERIALS["6061-T6 aluminium"]
FY, E_AL, NU_AL = AL["yield_mpa"], AL["e_mpa"], 0.33
W = P.PACKED_KG * 9.81
CG = (P.PACKED_CG_X, 0.0)
SHOVE_N = P.SHOVE_N
WASHER_R = P.ISO_METRIC[P.MAST_BOLT_M]["washer_od"] / 2.0
CLEAR = (1.5, 3.0)       # far-field clearances from a tie, plate thicknesses
CORNER_R = 10.0          # the far field keeps this clear of a well's corner
TAPS = [(x, y, d / 2.0) for _w, x, y, d, _b in decks.taps()]
HELD_HEADINGS = np.radians(np.arange(0.0, 181.0, 2.0))

# The joint models: the two bounds, and the ears' bolts slipping alone.
JOINTS = ("bonded", "slipped", "ears")
PRELOAD_MPA = mf.PRELOAD_FRAC * mf.GRADE[1]     # over a bolt's stress area
# Straight back against a wall, a stop holds the rear casters' wheels from
# sliding out: its reaction, shared by them, runs toward the wall through
# each wheel's axle, and the wall holds deck 1's rear edge through the lid
# and the skirt's foot.
STOP_N = rp.wall_reactions()[1]
STOP_Z = rp.WHEEL_R
FOOT = P.SKIRT_T + P.SKIRT_FLANGE

# Element sizes by part, mm, and the finer set the mesh check repeats with.
MESH = {"Deck1": 6.0, "Spine": 3.0, "Flange": 4.0, "Dropout": 3.0, "Tie": 4.0}
# The finer mesh refines one plate at a time: both at once, some 455 000
# nodes, and this CalculiX fails before it solves.
FINER = {"Deck1": dict(MESH, Deck1=4.0), "Spine": dict(MESH, Spine=2.0)}

PARTS = ("Spine", "Deck1", "Flange", "Dropout_L", "Dropout_R",
         "TieBracket_L", "TieBracket_R")
THICK = {"Spine": P.SPINE_T, "Deck1": P.DECK_T, "Flange": P.PLUG_T,
         "Dropout_L": P.BRK_T, "Dropout_R": P.BRK_T,
         "TieBracket_L": P.TIE_T, "TieBracket_R": P.TIE_T}

# The design case's tip states: (label, the contacts the robot tips about).
TIPS = (("the front-left caster", ("FL",)), ("the front pair", ("FL", "FR")),
        ("the rear-left caster", ("RL",)), ("the rear pair", ("RL", "RR")),
        ("the left wheel", ("wheel L",)))

# The casters a held-down shove can leave in compression, headings 0 to 180.
HELD = (("FL", "FR"), ("FL",), ("FL", "FR", "RL"), ("FL", "RL"),
        ("RL", "FL", "RR"), ("RL",), ("RL", "RR"))

CASTERS = ("FL", "FR", "RL", "RR")

# What the finer mesh repeats: the steps the headline figures come from.
CHECKED = (("design", "the front pair"), ("design", "the front-left caster"),
           ("held", ("FL", "FR"), "x"), ("held", ("FL", "FR"), "y"),
           ("held", ("RL", "RR"), "x"), ("held", ("RL", "RR"), "y"))

# ----------------------------------------------------------------- the base
def contacts():
    """(name, x, y) of every floor contact: each caster one trail out along X
    from its pivot, each wheel where its tyre's centreline meets the floor."""
    out = [(n, x + math.copysign(P.CASTER_TRAIL, x), y)
           for n, x, y in casters.STATIONS]
    return out + [("wheel " + s, 0.0, sg * P.TRACK / 2.0)
                  for s, sg in (("L", 1), ("R", -1))]


def tip_states():
    """Each design state as (label, contacts, push direction, push N): the
    push that just tips the robot about those contacts, W d / H, with d the
    CG's distance from the tip line along the push, doubled for a shove."""
    where = dict((n, (x, y)) for n, x, y in contacts())
    out = []
    for label, names in TIPS:
        pts = [where[n] for n in names]
        if len(pts) == 1:
            ux, uy = pts[0][0] - CG[0], pts[0][1] - CG[1]
        else:
            # square to the line through the pair, away from the CG
            ux, uy = pts[1][1] - pts[0][1], pts[0][0] - pts[1][0]
            if (pts[0][0] - CG[0]) * ux + (pts[0][1] - CG[1]) * uy < 0:
                ux, uy = -ux, -uy
        norm = math.hypot(ux, uy)
        u = (ux / norm, uy / norm)
        d = (pts[0][0] - CG[0]) * u[0] + (pts[0][1] - CG[1]) * u[1]
        out.append((label, names, u, P.SHOVE_FACTOR * W * d / P.HEAD_Z))
    return out


def build(h, work, keys=None, joints="bonded"):
    """The base structure at element sizes h in one of the JOINTS models,
    with the steps named by keys, or every step. Returns the model, the
    supports as (name, x, y, node), the patches the far field keeps clear
    of, the steps' keys and the bolts."""
    assert joints in JOINTS, joints
    m = Model(E_AL, NU_AL)
    z_seat = P.DECK_Z + P.DECK_T
    top = z_seat + P.PLUG_T
    plates = (("Spine", drive.spine(), "z", P.SPINE_Z0, (0, 0, 1), P.SPINE_T,
               h["Spine"]),
              ("Deck1", decks.deck1(tapped=False), "z", P.DECK_Z, (0, 0, 1),
               P.DECK_T,
               h["Deck1"]),
              ("Flange", mast_foot.plug(), "z", z_seat, (0, 0, 1), P.PLUG_T,
               h["Flange"]))
    for name, shape, axis, at, normal, t, size in plates:
        nodes, tris = mesh_face(name, face_at(shape, axis, at, -1), size)
        m.plate(name, nodes, tris, normal, t)
    for side, sgn in (("L", 1), ("R", -1)):
        y0 = drive.plate_y0(sgn)
        nodes, tris = mesh_face("Dropout_" + side,
                                face_at(drive.dropout(y0), "y", y0, -1),
                                h["Dropout"])
        m.plate("Dropout_" + side, nodes, tris, (0, 1, 0), P.BRK_T)
        m.solid("TieBracket_" + side, drive.tie_bracket(sgn), h["Tie"], work)

    patches = []                 # (x, y, radius) in plan

    def around(x0, y0, r):
        return lambda p: math.hypot(p[0] - x0, p[1] - y0) <= r + TOL

    def on_z(z):
        return lambda p: abs(p[2] - z) < TOL

    bolts = []      # (group, name, size, [(part, nodes)] from the head,
                    #  pull, the bolt's centre on its axis)

    def bolt(group, name, size, stack, at, axis=3, pull=(0, 0, -1),
             plane=None):
        """A bolt through `stack` in this joint model. Bonded, one tie
        through it all; slipped, a tie on each part, held to the next along
        the bolt's axis and in tilt, and in the plane only as `plane` names
        ({part: axes} for the interface under that part). `pull` points
        from the head's part toward the rest: a force on it that way is the
        bolt's tension."""
        assert all(ns for _p, ns in stack), name
        bolts.append((group, name, size, stack, pull, at))
        if joints == "bonded" or (joints == "ears" and group != "ear"):
            m.tie(name, set().union(*(ns for _p, ns in stack)), at)
            return
        ends = [m.tie("%s_%s" % (name, part), ns, at) for part, ns in stack]
        tilts = [d for d in (1, 2, 3) if d != axis]
        for (part, _ns), (ru, ou), (rl, ol) in zip(stack, ends, ends[1:]):
            m.link(ru, rl, axis)
            for d in tilts:
                m.link(ou, ol, d, turns=True)
            if joints == "slipped":
                for d in (plane or {}).get(part, ()):
                    m.link(ru, rl, d)

    def pair(sx, parts, both, one):
        """A statically determinate pair across each named interface: the
        bolt at +X held along both in-plane axes, the one at -X along one."""
        return dict((part, both if sx > 0 else one) for part in parts)

    # The bolts: the mast bolts clamp the flange, deck 1 and the spine; the
    # deck bolts deck 1, the spine and a tie bracket's leg; and the ear bolts
    # deck 1 and one of the spine's ears. The mast bolts' +Y pair carries the
    # net force from the flange to deck 1 and on to the spine, and each
    # leg's two deck bolts the spine's to that leg.
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = sx * P.MAST_BOLT, sy * P.MAST_BOLT
            near = around(x, y, WASHER_R)
            bolt("mast", "mast%+d%+d" % (sx, sy), P.MAST_BOLT_M,
                 [("Flange", m.pick(["Flange"], lambda p: on_z(z_seat)(p)
                                    and near(p))),
                  ("Deck1", m.pick(["Deck1"], near)),
                  ("Spine", m.pick(["Spine"], lambda p: on_z(P.DECK_Z)(p)
                                   and near(p)))],
                 (x, y, z_seat),
                 plane=pair(sx, ("Flange", "Deck1"), (1, 2), (2,))
                 if sy > 0 else None)
            patches.append((x, y, WASHER_R))
            x, y = sx * P.SPINE_BOLT_X, sy * P.SPINE_BOLT_Y
            near = around(x, y, WASHER_R)
            leg = "TieBracket_" + ("L" if sy > 0 else "R")
            bolt("deck", "deck%+d%+d" % (sx, sy), P.SPINE_BOLT_M,
                 [("Deck1", m.pick(["Deck1"], lambda p: on_z(P.DECK_Z)(p)
                                   and near(p))),
                  ("Spine", m.pick(["Spine"], lambda p: near(p) and (
                      on_z(P.DECK_Z)(p) or on_z(P.SPINE_Z0)(p)))),
                  (leg, m.pick([leg], lambda p: on_z(P.SPINE_Z0)(p)
                               and near(p)))],
                 (x, y, P.DECK_Z), plane=pair(sx, ("Spine",), (1, 2), (2,)))
            patches.append((x, y, WASHER_R))
    ear_r = P.ISO_METRIC[P.SPINE_EAR_BOLT_M]["washer_od"] / 2.0
    for x, y in drive.ear_bolts():
        near = around(x, y, ear_r)
        bolt("ear", "ear%+d%+d" % (x, y), P.SPINE_EAR_BOLT_M,
             [("Deck1", m.pick(["Deck1"], lambda p: near(p) and (
                 on_z(P.DECK_Z)(p) or on_z(z_seat)(p)))),
              ("Spine", m.pick(["Spine"], lambda p: near(p) and (
                  on_z(P.SPINE_Z0)(p) or on_z(P.DECK_Z)(p))))],
             (x, y, P.DECK_Z))
        patches.append((x, y, ear_r))
    # The tie bolts run along Y through a plate's inboard face and the leg.
    for side, sgn in (("L", 1), ("R", -1)):
        y_face = sgn * (P.TRACK / 2.0 - P.BRK_OFF - P.BRK_T)
        for x, z, _d in drive.dropout_holes():
            def near(p, x=x, z=z, y_face=y_face):
                return (abs(p[1] - y_face) < TOL
                        and math.hypot(p[0] - x, p[2] - z) <= WASHER_R + TOL)
            bolt("tie", "tie%s%+d" % (side, x), P.TIE_BOLT_M,
                 [("Dropout_" + side, m.pick(["Dropout_" + side], near)),
                  ("TieBracket_" + side, m.pick(["TieBracket_" + side],
                                                near))],
                 (x, y_face, z), axis=2, pull=(0, -sgn, 0),
                 plane=pair(x, ("Dropout_" + side,), (1, 3), (3,)))
    # The loads go in through the spigot, rigid over its footprint.
    half = mast_foot.SPIGOT / 2.0
    ns = m.pick(["Flange"], lambda p: on_z(top)(p) and abs(p[0]) <= half + TOL
                and abs(p[1]) <= half + TOL)
    load_ref, load_rot = m.tie("spigot", ns, (0.0, 0.0, top))
    # The supports: each caster rigid over its boss, reacting at its contact;
    # each wheel rigid from the slot's flats to its tyre's contact.
    stands, turns = [], {}
    for name, x, y in contacts():
        if name.startswith("wheel"):
            flat = P.AXLE_FLAT / 2.0 + P.SLOT_FIT
            ns = m.pick(["Dropout_" + name[-1]],
                        lambda p: abs(abs(p[0]) - flat) < TOL
                        and abs(p[2] - P.AXLE_Z) <= P.AXLE_THREAD_D / 2 + TOL)
        else:
            px = x - math.copysign(P.CASTER_TRAIL, x)
            ns = m.pick(["Deck1"], lambda p: on_z(P.DECK_Z)(p)
                        and around(px, y, P.CASTER_BOSS_R)(p))
            patches.append((px, y, P.CASTER_BOSS_R))
        ref, rot = m.tie(name, ns, (x, y, 0.0))
        stands.append((name, x, y, ref))
        turns[name] = rot
    m.watch = [ref for _n, _x, _y, ref in stands]
    # deck 1's underside along its straight rear edge, under the skirt's foot
    wall = sorted(m.pick(["Deck1"], lambda p: on_z(P.DECK_Z)(p)
                         and p[0] <= P.BASE_XR + FOOT + TOL
                         and abs(p[1]) <= P.BASE_Y - P.SKIRT_R + TOL))
    assert wall, "no rear edge"
    m.watch += sorted(n for _g, _n, _s, stack, _p, _a in bolts
                      for _part, ns in stack for n in ns)

    arm = P.HEAD_Z - top

    def loads(u, f, weight=0.0):
        """A push f along u at the head, as a force and its moment at the
        spigot, and a weight at the CG: one line per node and direction."""
        force = (f * u[0], f * u[1], -weight)
        moment = (-f * arm * u[1] - weight * CG[1],
                  f * arm * u[0] + weight * CG[0], 0.0)
        return (["%d, %d, %.6f" % (load_ref, i + 1, v)
                 for i, v in enumerate(force) if v]
                + ["%d, %d, %.6f" % (load_rot, i + 1, v)
                   for i, v in enumerate(moment) if v])

    def held_up(names):
        """The wheels held in X, Y and Z, and the named casters in Z."""
        out = []
        for name, _x, _y, ref in stands:
            if name.startswith("wheel"):
                out.append("%d, 1, 3, 0.0" % ref)
            elif name in names:
                out.append("%d, 3, 3, 0.0" % ref)
        return out

    every = [("all", "x"), ("all", "y")]
    every += [("held", s, axis) for s in HELD for axis in ("x", "y")]
    every += [("design", label) for label, _names in TIPS]
    every += [("stop",)]
    tips = dict((label, (names, u, f)) for label, names, u, f in tip_states())
    keys = every if keys is None else list(keys)
    for key in keys:
        if key[0] == "stop":
            # each rear caster's share, toward the wall at its axle: the
            # force at its contact and the moment that lifts it to the axle;
            # the wheels and the rear casters hold it up, and the wall holds
            # deck 1's rear edge along X under the skirt's foot
            f = -STOP_N / 2.0
            refs = dict((n, r) for n, _x, _y, r in stands)
            bcs = ["%d, 2, 3, 0.0" % r for n, r in refs.items()
                   if n.startswith("wheel")]
            bcs += ["%d, 3, 3, 0.0" % refs[n] for n in ("RL", "RR")]
            bcs += ["%d, 1, 1, 0.0" % n for n in wall]
            m.steps.append((bcs, ["%d, 1, %.6f" % (refs[n], f)
                                  for n in ("RL", "RR")]
                            + ["%d, 2, %.6f" % (turns[n], f * STOP_Z)
                               for n in ("RL", "RR")]))
        elif key[0] == "design":
            names, u, f = tips[key[1]]
            m.steps.append((held_up(names),
                            loads(u, f, P.SHOVE_FACTOR * W)))
        else:
            u = (1.0, 0.0) if key[-1] == "x" else (0.0, 1.0)
            names = ("FL", "FR", "RL", "RR") if key[0] == "all" else key[1]
            m.steps.append((held_up(names), loads(u, 1.0)))
    return m, stands, patches, keys, bolts


def corner(p):
    """Within CORNER_R of the radius at a wheel well's inner corner: the
    quarter circle between the well's end and its inner edge."""
    for sx in (1, -1):
        for sy in (1, -1):
            cx = sx * (P.WELL_X - P.WELL_R)
            cy = sy * (P.WELL_Y + P.WELL_R)
            dx, dy = p[0] - cx, p[1] - cy
            if (dx * sx >= -TOL and dy * sy <= TOL
                    and math.hypot(dx, dy) - P.WELL_R < CORNER_R):
                return True
    return False


def far(part, p, patches, k):
    """k plate thicknesses clear of every rigid tie, of the wells' corners
    and, on deck 1, of its undrilled taps."""
    t = THICK[part]
    # the patches are plan circles: they clear the flat plates, and a tie
    # bracket's horizontal leg, not a plate standing on edge
    flat = part in ("Spine", "Deck1", "Flange") or (
        part.startswith("TieBracket") and p[2] >= P.SPINE_Z0 - P.TIE_T - TOL)
    if flat and any(math.hypot(p[0] - x, p[1] - y) < r + k * t
                    for x, y, r in patches):
        return False
    half = mast_foot.SPIGOT / 2.0
    if part == "Flange" and max(abs(p[0]), abs(p[1])) < half + k * t:
        return False
    if part == "Deck1" and (corner(p) or any(
            math.hypot(p[0] - x, p[1] - y) < r + k * t for x, y, r in TAPS)):
        return False
    if part.startswith(("Dropout", "TieBracket")):
        if any(math.hypot(p[0] - x, p[2] - z) < WASHER_R + k * t
               for x, z, _d in drive.dropout_holes()):
            return False
        flat = P.AXLE_FLAT / 2.0 + P.SLOT_FIT
        if (abs(p[0]) < flat + k * t and abs(p[2] - P.AXLE_Z)
                < P.SLOT_ADJUST / 2 + flat + k * t):
            return False
    return True


# ------------------------------------------------------------ post-processing
def z_by_key(table, stands, keys):
    """Each step's vertical value at every support - its reaction, or its
    displacement - by step key."""
    return dict((key, dict((name, step[ref][2]) for name, _x, _y, ref
                           in stands)) for key, step in zip(keys, table))


def held_combos(fz, uz, headings=HELD_HEADINGS, push=SHOVE_N):
    """The restrained shove at each heading, as (label, [(key, factor)],
    caster set, heading), on the caster set a held-down base really leaves
    on the floor there: every caster in it pushing down on the floor, every
    caster out of it lifting clear. Where two sets both hold, at the edge of
    a band, they are the same state and the larger is taken."""
    out = []
    for h in headings:
        c, s = math.cos(h), math.sin(h)
        valid = []
        for names in HELD:
            def along(table, n):
                return (c * table[("held", names, "x")][n]
                        + s * table[("held", names, "y")][n])
            if (all(along(fz, n) >= -1e-9 for n in names)
                    and all(along(uz, n) >= -1e-9
                            for n in CASTERS if n not in names)):
                valid.append(names)
        assert valid, "no caster set holds at %.0f deg" % math.degrees(h)
        names = max(valid, key=len)
        out.append(("%.0f deg on %s" % (math.degrees(h), "+".join(names)),
                    [(("held", names, "x"), push * c),
                     (("held", names, "y"), push * s)], names, h))
    return out


def envelope(m, stress, keys, patches, combos, parts=PARTS):
    """Per part, over the load combinations: the peak, the far field at each
    clearance and deck 1 at its wells' corners, as (MPa, combination, where)."""
    index = dict((key, k) for k, key in enumerate(keys))
    out = {}
    for part in parts:
        ids = sorted(n for n in m.members[part] if n in stress[0])
        pts = [m.nodes[n] for n in ids]
        rows = dict((key, np.array([stress[index[key]][n] for n in ids]))
                    for key in set(k for _l, parts_ in combos for k, _f in parts_))
        masks = {"peak": np.ones(len(ids), bool)}
        for k in CLEAR:
            masks["far %.1f" % k] = np.array([far(part, p, patches, k)
                                              for p in pts])
        if part == "Deck1":
            masks["corner"] = np.array([corner(p) for p in pts])
        best = dict((name, (-1.0, None, None)) for name in masks)
        for label, terms in combos:
            s = sum(f * rows[key] for key, f in terms)
            v = von_mises(s)
            for name, mask in masks.items():
                i = int(np.argmax(np.where(mask, v, -1.0)))
                if v[i] > best[name][0]:
                    best[name] = (float(v[i]), label, pts[i])
        out[part] = best
    return out


def bolt_forces(react, bolts, keys, cases):
    """Per (bolt group, case): across any one interface of its bolts, the
    largest force in the plane it clamps and the largest tension, each as
    (N, bolt, interface, combination). And per ("across", case), for each
    interface between two parts, its net force and twist in that plane
    against the friction of every bolt that clamps it: (interface, bolts,
    friction N, friction N.mm, the share of it they take, N, N.mm,
    combination)."""
    index = dict((key, k) for k, key in enumerate(keys))

    def combo(arr, terms):
        return sum(f * arr[index[key]] for key, f in terms)

    across = {}         # interface -> [(size, centre, axis, force by step)]
    out = {}
    for group, name, size, stack, pull, at in bolts:
        axis = np.array(pull, dtype=float)
        # the force the bolt puts on each part of its stack, by step
        on = [np.array([[step[n] for n in ns] for step in react]).sum(axis=1)
              for _p, ns in stack]
        upper = np.zeros_like(on[0])
        for k in range(len(stack) - 1):
            upper = upper + on[k]
            where = "%s|%s" % (stack[k][0], stack[k + 1][0])
            across.setdefault(where, []).append((size, np.array(at), axis,
                                                 upper.copy()))
            for case, combos in cases.items():
                best = out.setdefault((group, case), {
                    "shear": (0.0, "", "", ""), "tension": (0.0, "", "", "")})
                for label, terms in combos:
                    force = combo(upper, terms)
                    along = float(np.dot(force, axis))
                    shear = math.sqrt(max(float(np.dot(force, force))
                                          - along ** 2, 0.0))
                    if shear > best["shear"][0]:
                        best["shear"] = (shear, name, where, label)
                    if along > best["tension"][0]:
                        best["tension"] = (along, name, where, label)
    for where, rows in sorted(across.items()):
        axis = rows[0][2]
        centre = np.mean([c for _s, c, _a, _f in rows], axis=0)
        grip = [mf.JOINT_MU * PRELOAD_MPA * P.ISO_METRIC[s]["As"]
                for s, _c, _a, _f in rows]
        f_cap = sum(grip)
        t_cap = sum(g * float(np.linalg.norm(np.cross(c - centre, axis)))
                    for g, (_s, c, _a, _f) in zip(grip, rows))
        for case, combos in cases.items():
            best = (-1.0, 0.0, 0.0, "")
            for label, terms in combos:
                net, twist = np.zeros(3), 0.0
                for _s, c, _a, f in rows:
                    fi = combo(f, terms)
                    fi = fi - np.dot(fi, axis) * axis
                    net = net + fi
                    twist += float(np.dot(np.cross(c - centre, fi), axis))
                size = float(np.linalg.norm(net))
                share = size / f_cap + abs(twist) / t_cap
                if share > best[0]:
                    best = (share, size, twist, label)
            out.setdefault(("across", case), []).append(
                (where, len(rows), f_cap, t_cap) + best)
    return out


# Fore-aft on its own, for the statics and the mesh check; the mesh check
# repeats these and each part's worst heading.
MESH_ROWS = ("design, the front pair", "design, front-left caster",
             "held, forward", "held, backward")
FORE = (("design, the front pair", [(("design", "the front pair"), 1.0)]),
        ("design, the rear pair", [(("design", "the rear pair"), 1.0)]),
        ("design, front-left caster",
         [(("design", "the front-left caster"), 1.0)]),
        ("held, forward", [(("held", ("FL", "FR"), "x"), SHOVE_N)]),
        ("held, backward", [(("held", ("RL", "RR"), "x"), -SHOVE_N)]))


def analyse(m, stands, patches, keys, bolts, stress, react, disp, rows=None):
    """What the report needs from one run, so that its stresses can go: at
    the base mesh every case, and at the finer one only the mesh rows."""
    out = {"nodes": len(m.nodes),
           "elements": sum(len(e) for _n, _t, e in m.parts),
           "sizes": dict((g, s) for g, _n, s, _st, _p, _a in bolts)}
    if rows is None:
        fz = z_by_key(react, stands, keys)
        uz = z_by_key(disp, stands, keys)
        design = [(label, [(("design", label), 1.0)]) for label, _n in TIPS]
        held = held_combos(fz, uz)
        shove = [(label, terms) for label, terms, _n, _h in held]
        stop = [("the stop at a wall", [(("stop",), 1.0)])]
        out.update(fz=fz, held=held,
                   design=envelope(m, stress, keys, patches, design),
                   shove=envelope(m, stress, keys, patches, shove),
                   stop=envelope(m, stress, keys, patches, stop),
                   bolts=bolt_forces(react, bolts, keys,
                                     {"design": design, "shove": shove,
                                      "stop": stop}))
        terms = dict(shove)
        rows = [(label, t) for label, t in FORE if label in MESH_ROWS]
        shown = []
        for part, name in (("Deck1", "deck 1's"), ("Spine", "spine's")):
            label = out["shove"][part]["far 1.5"][1]
            if label not in shown:
                rows.append(("held, %s worst" % name, terms[label]))
                shown.append(label)
        out["rows"] = rows
        out["fore"] = dict((label, envelope(m, stress, keys, patches,
                                            [(label, t)], ("Deck1", "Spine")))
                           for label, t in FORE)
    for _label, t in rows:
        assert all(key in keys for key, _f in t), "a mesh row lacks a step"
    out["mesh"] = dict((label, envelope(m, stress, keys, patches, [(label, t)],
                                        ("Deck1", "Spine")))
                       for label, t in rows)
    return out


def main():
    work = tempfile.mkdtemp(prefix="fea-base-v2-")
    runs = {}
    try:
        err, n_val = validate(work, E_AL, NU_AL)
        for joints in JOINTS:
            for tag, h, keys in ((("base", MESH, None),)
                                 + tuple(("finer " + part, FINER[part],
                                          CHECKED) for part in FINER)):
                if tag != "base" and joints == "ears":
                    continue
                built = build(h, work, keys, joints)
                stress, react, disp = solve(built[0], work,
                                            tag.replace(" ", "-"))
                rows = runs[("base", joints)]["rows"] if tag != "base" \
                    else None
                runs[(tag, joints)] = analyse(*built, stress=stress,
                                              react=react, disp=disp,
                                              rows=rows)
                del built, stress, react, disp
    finally:
        shutil.rmtree(work, ignore_errors=True)

    base = dict((j, runs[("base", j)]) for j in JOINTS)
    bonded, slipped = base["bonded"], base["slipped"]
    fz = bonded["fz"]
    names = [n for n, _x, _y in casters.STATIONS]
    where = dict((n, (x, y)) for n, x, y in contacts())
    states = tip_states()
    title = {"bonded": "BONDED joints", "slipped": "SLIPPED joints"}

    def worse(case, parts=PARTS):
        """Per part and figure, the worse of the two bounds, and which."""
        out = {}
        for part in parts:
            out[part] = {}
            for key in bonded[case][part]:
                a, b = bonded[case][part][key], slipped[case][part][key]
                out[part][key] = (a + ("bonded",) if a[0] >= b[0]
                                  else b + ("slipped",))
        return out

    print("")
    print("=" * 72)
    print("  FEA OF THE v2 BASE STRUCTURE - linear, computed, not tested")
    print("=" * 72)
    print("  CalculiX, meshed by gmsh; %d nodes and %d elements at the base"
          % (bonded["nodes"], bonded["elements"]))
    print("  mesh. Deck 1, the spine, the flange and the dropouts as")
    print("  extruded 15-node wedges, the tie brackets as 10-node tetrahedra,")
    print("  joined only at the washers, in two joint models that bound")
    print("  friction: BONDED, every bolt one rigid tie that never slips, and")
    print("  SLIPPED, every joint slid, held only along and about its bolts'")
    print("  axes and by one determinate pair per interface in its plane (the")
    print("  idealisation is in the docstring).")
    print("")
    print("  the check: a 100 x 20 x 6 cantilever, 100 N at its tip, through")
    print("  the same wedges and ties. Its surface stress along the middle")
    print("  half is within %.2f %% of the hand beam at every one of %d nodes."
          % (100.0 * abs(err), n_val))

    print("")
    print("WHERE THE MOMENT GOES - every support on the floor")
    print("-" * 72)
    step = fz[("all", "x")]
    print("  per N of fore-aft push, each support's reaction, bonded:")
    print("    front casters %+.2f / %+.2f N, rear casters %+.2f / %+.2f N,"
          % tuple(step[n] for n in names))
    print("    wheels %+.2f / %+.2f N." % (step["wheel L"], step["wheel R"]))
    moved = max(abs(slipped["fz"][key][n] - fz[key][n])
                for key in (("all", "x"), ("all", "y")) for n in step)
    print("  slipped joints move none of them by more than %.2f N per N."
          % moved)
    pitch = sum(step[n] * x for n, x, _y in contacts())
    print("  the casters' couple is %.0f N.mm, the push's moment about the"
          % pitch)
    print("  floor %.0f: the wheels stand on the axle line and carry none of"
          % P.HEAD_Z)
    print("  it, so every fore-aft couple reaches the floor through deck 1 and")
    print("  its casters. The push's own force goes out through the wheels.")
    side = fz[("all", "y")]
    roll = dict((kind, sum(side[n] * y for n, _x, y in contacts()
                           if n.startswith(kind)))
                for kind in ("wheel", "F", "R"))
    total = sum(roll.values())
    print("  sideways, the wheels take %.0f %% of the moment and the casters"
          % (100.0 * roll["wheel"] / total))
    print("  %.0f %%." % (100.0 * (roll["F"] + roll["R"]) / total))

    def table(res, title):
        print("")
        print("  %s - von Mises against %.0f MPa" % (title, FY))
        print("  %-13s %13s %13s %13s" % ("part", "peak", "far, 1.5t",
                                           "far, 3t"))
        for part in PARTS:
            cells = []
            for key in ("peak", "far 1.5", "far 3.0"):
                s = res[part][key][0]
                cells.append("%4.0f %6.2fx" % (s, FY / s))
            print("  %-13s %s" % (part, " ".join("%13s" % c for c in cells)))

    def verdict(res, target, case):
        short = ["%s %.2fx %s" % (part, FY / res[part]["far 1.5"][0],
                                  res[part]["far 1.5"][3])
                 for part in PARTS if FY / res[part]["far 1.5"][0] < target]
        print("  against the plates' %.1fx %s (ADR-0019), far field at 1.5t,"
              % (target, case))
        print("  the worse of the two joint models:")
        print("    %s" % ("short: " + ", ".join(short) if short
                          else "every plate meets it"))

    def peaks(res, verb):
        for part in ("Deck1", "Spine"):
            _v, label, p, joints = res[part]["far 1.5"]
            say("%s's far field peaks at X %+.0f, Y %+.0f, %s %s, %s."
                % ("deck 1" if part == "Deck1" else "the spine", p[0], p[1],
                   verb, label, joints))
        v, label, _p, joints = res["Deck1"]["corner"]
        say("within %.0f mm of a well's corner radius, deck 1 reaches %.0f "
            "MPa, %s %s, %s." % (CORNER_R, v, verb, label, joints))

    print("")
    print("THE DESIGN CASE - free-standing, at the tip, x%.1f for a shove"
          % P.SHOVE_FACTOR)
    print("-" * 72)
    print("  at the tip the robot's whole weight is on the contacts it tips")
    print("  about. Both loads doubled: the push that just tips it, and its")
    print("  weight, %.0f N, at its CG:" % (P.SHOVE_FACTOR * W))
    print("")
    print("    %-24s %8s %8s %16s %12s" % ("tipping about", "push", "heading",
                                             "on those", "elsewhere"))
    for label, tipnames, u, f in states:
        r = fz[("design", label)]
        on = sum(r[n] for n in tipnames)
        off = max(abs(v) for n, v in r.items() if n not in tipnames)
        heading = math.degrees(math.atan2(u[1], u[0]))
        # A heading a rounding error below zero would print as -0.
        heading = heading if abs(heading) >= 0.5 else 0.0
        print("    %-24s %6.1f N %6.0f deg %14.0f N %10.1f N"
              % (label, f, heading, on, off))
    print("")
    print("  the tip contacts carry all of the weight and nothing else carries")
    print("  any: the state is in balance, as the tip is. The push's own force")
    print("  goes out through the wheels, held as a holding motor holds them;")
    print("  friction at the tip contacts would take some of it, and a little")
    print("  off deck 1's section.")
    for joints in ("bonded", "slipped"):
        table(base[joints]["design"],
              "the worst of the five states, %s" % title[joints])
    res_d = worse("design")
    verdict(res_d, D.BASE_PLATE_MIN_DESIGN, "in the design case")
    peaks(res_d, "tipping about")

    print("")
    print("THE RESTRAINED SHOVE - %.0f N on a base held down at its wheels"
          % SHOVE_N)
    print("-" * 72)
    print("  the wheels held as the floor holds them and able to pull, the")
    print("  casters only pushing. At each heading from 0 to 180 degrees the")
    print("  caster set that carries it is the one in which every caster")
    print("  pushes and every other lifts clear:")

    def bands(held):
        out = []
        for _label, _terms, subset, h in held:
            if out and out[-1][2] == subset:
                out[-1][1] = h
            else:
                out.append([h, h, subset])
        return out

    for joints in ("bonded", "slipped"):
        if joints == "slipped" and bands(slipped["held"]) == bands(
                bonded["held"]):
            print("  the same in both joint models.")
            break
        if joints == "slipped":
            print("  and with the joints slipped:")
        for a, b, subset in bands(base[joints]["held"]):
            print("    %3.0f to %3.0f deg   %s"
                  % (math.degrees(a), math.degrees(b), " + ".join(subset)))
    for joints in ("bonded", "slipped"):
        table(base[joints]["shove"], "the worst heading, %s" % title[joints])
    res_h = worse("shove")
    verdict(res_h, D.BASE_PLATE_MIN_SHOVE, "under the shove")
    peaks(res_h, "pushed from")
    for part in ("Deck1", "Spine"):
        f = SHOVE_N * FY / res_h[part]["far 1.5"][0]
        print("  %s far field, at 1.5t, yields at a held-down push of %.0f N."
              % ("deck 1's" if part == "Deck1" else "the spine's", f))

    print("")
    print("THE STOP AT A WALL - where a stop's reaction goes into deck 1")
    print("-" * 72)
    say("straight back against a wall, a stop holds the rear casters' "
        "wheels from sliding out with %.0f N (restrained-push.py): %.0f N "
        "each, toward the wall through its wheel's axle, %.0f mm up. Here "
        "that alone, against deck 1's rear edge, held along X under the "
        "skirt's foot where the wall's push comes in through the lid: where "
        "the stop's reaction goes into deck 1, round the rear casters' "
        "bosses. The lid's own edge is step 3.4."
        % (STOP_N, STOP_N / 2.0, STOP_Z))
    for joints in ("bonded", "slipped"):
        table(base[joints]["stop"], "the stop, %s" % title[joints])
    res_s = worse("stop")
    verdict(res_s, D.BASE_PLATE_MIN_SHOVE, "under the stop, as the shove")
    for part in ("Deck1", "Spine"):
        _v, _label, p, joints = res_s[part]["far 1.5"]
        say("%s's far field peaks at X %+.0f, Y %+.0f, %s."
            % ("deck 1" if part == "Deck1" else "the spine", p[0], p[1],
               joints))

    print("")
    print("BY HAND - deck 1's section at the spine's edge")
    print("-" * 72)
    edge = P.SPINE_W / 2.0
    z_deck = 2 * P.WELL_Y * P.DECK_T ** 2 / 6.0
    print("  between the wells deck 1 is %.0f x %.0f mm. Beyond the spine's"
          % (2 * P.WELL_Y, P.DECK_T))
    print("  edge, X +-%.0f, statics fixes the moment on deck 1 and the ears"
          % edge)
    print("  together from the casters' reactions, whatever the joints do:")
    print("  %-24s %10s %9s  %s" % ("", "", "", "FEA far field, 1.5t:"))
    print("  %-24s %10s %9s  %-14s %s" % ("", "moment", "nominal", "bonded",
                                         "slipped"))
    for label, key, ends in (
            ("design, the front pair", ("design", "the front pair"), "F"),
            ("design, the rear pair", ("design", "the rear pair"), "R"),
            ("held, forward", ("held", ("FL", "FR"), "x"), "F"),
            ("held, backward", ("held", ("RL", "RR"), "x"), "R")):
        scale = 1.0 if key[0] == "design" else SHOVE_N
        moment = sum(abs(fz[key][n]) * scale * (abs(where[n][0]) - edge)
                     for n in names if n[0] == ends)
        nominal = moment / z_deck
        va = bonded["fore"][label]["Deck1"]["far 1.5"][0]
        vb = slipped["fore"][label]["Deck1"]["far 1.5"][0]
        print("  %-24s %6.1f N.m %5.0f MPa  %3.0f MPa %.2fx  %3.0f MPa %.2fx"
              % (label, moment / 1000.0, nominal, va, va / nominal, vb,
                 vb / nominal))
    print("  the nominal is deck 1 alone across the wells. The ears take part")
    print("  of it wherever they double the deck, and the far field is what")
    print("  is left gathered round the wells' corners and the bolts.")

    print("")
    print("THE SPINE")
    print("-" * 72)
    print("  the spine's ears double deck 1 out past the wells' inner ends,")
    print("  so deck 1's moment crosses the spine on its way to the casters.")
    print("  Its far field, at 1.5t:")
    for joints in ("bonded", "slipped"):
        for case in ("design", "shove"):
            v, label, p = base[joints][case]["Spine"]["far 1.5"]
            print("    %-7s %-6s %3.0f MPa %.2fx at X %+4.0f, Y %+4.0f, %s"
                  % (joints, case, v, FY / v, p[0], p[1], label))
    for case in ("design", "shove"):
        a = bonded[case]["Spine"]["far 1.5"][0]
        b = slipped[case]["Spine"]["far 1.5"][0]
        print("  %s, the %s model governs it." % (
            "in the design case" if case == "design" else "under the shove",
            "bonded" if a >= b else "slipped"))

    print("")
    print("THE BOLTS - what each joint model asks of them")
    print("-" * 72)
    print("  %s class %s at %.0f %% of proof, mu %.2f on the faces - ASSUMED"
          % ("every bolt", mf.GRADE[0], 100.0 * mf.PRELOAD_FRAC, mf.JOINT_MU))
    say("(mast-foot-fixing.py). In the plane it clamps a joint holds only "
        "by friction, the preload times mu across each interface, until it "
        "slips; the tension is against the preload itself, before prying, "
        "which the ties cannot show (see below).")
    sizes = bonded["sizes"]
    long_name = {"mast": "mast bolts", "deck": "deck bolts",
                 "ear": "ear bolts", "tie": "tie bolts"}
    cases = ("design", "shove", "stop")
    over = []
    for group in ("mast", "deck", "ear", "tie"):
        pre = PRELOAD_MPA * P.ISO_METRIC[sizes[group]]["As"]
        grip = mf.JOINT_MU * pre
        print("")
        print("  the %s, %s: preload %.2f kN, %.2f kN of friction per"
              % (long_name[group], sizes[group], pre / 1000.0, grip / 1000.0))
        print("  interface, and one bolt's worst")
        print("    %-16s %-19s %s" % ("", "in the plane", "tension"))
        for joints in ("bonded", "slipped"):
            for case in cases:
                row = base[joints]["bolts"][(group, case)]
                s, v = row["shear"][0], row["tension"][0]
                print("    %-8s %-7s %-19s %s"
                      % (joints, case,
                         "%5.2f kN %5.2fx" % (s / 1000.0, grip / s)
                         if s > 1.0 else "none",
                         "%4.2f kN %5.1fx" % (v / 1000.0, pre / v)
                         if v > 1.0 else "none"))
                if joints == "bonded" and s > grip:
                    over.append(long_name[group])
    print("")
    bonded_over = [long_name[g] for g in ("mast", "deck", "ear", "tie")
                   if long_name[g] in over]
    if bonded_over:
        text = ", the ".join(bonded_over[:-1])
        text = (text + " and the " if text else "") + bonded_over[-1]
        say("bonded, the %s ask more of their friction than it holds, so "
            "those joints slip and the bonded model is not what they do."
            % text)
    else:
        say("bonded, every joint holds on its friction.")
    print("")
    say("slipped, each bolt carries only the net force across its interface, "
        "which friction at every bolt that clamps it shares. Against all of "
        "it, the share the net force and the twist about the bolts' centre "
        "take, the two added:")
    print(("    %-22s %5s %9s   %s" % ("interface", "bolts", "friction",
                                      "   ".join("%-6s" % c for c in cases)))
          .rstrip())
    worst = (0.0, "", "")
    rows = dict((c, dict((r[0], r) for r in slipped["bolts"][("across", c)]))
                for c in cases)
    for where in sorted(rows["design"]):
        r = rows["design"][where]
        cells = []
        for case in cases:
            share = rows[case][where][4]
            cells.append("%-6s" % ("%.2fx" % (1.0 / share) if share > 0.01
                                   else ">100x"))
            if share > worst[0]:
                worst = (share, where, case)
        print(("    %-22s %5d %6.1f kN   %s"
               % (where, r[1], r[2] / 1000.0, "   ".join(cells))).rstrip())
    say("so the slipped model is %s: the nearest is %s, %s, at %.2fx."
        % ("a state the joints can reach" if worst[0] < 1.0
           else "NOT a state the joints can reach", worst[1], worst[2],
           1.0 / worst[0]))
    t_min = min((PRELOAD_MPA * P.ISO_METRIC[sizes[g]]["As"]
                 / max(base[j]["bolts"][(g, c)]["tension"][0], 1e-9),
                 long_name[g], j, c)
                for g in ("mast", "deck", "ear", "tie")
                for j in ("bonded", "slipped") for c in cases)
    say("no bolt's tension comes within %.1fx of its preload: the %s, %s, "
        "%s." % t_min)

    print("")
    print("THE EARS SLIPPING ALONE - a state between the two")
    print("-" * 72)
    ears = base["ears"]
    grip = mf.JOINT_MU * PRELOAD_MPA
    print("  the ears' bolts slipped and every other bolt holding. The")
    print("  plates' stress need not lie between the two bounds:")
    print("    %-14s %-18s %-12s %-9s %s" % ("", "far field, 1.5t", "at X, Y",
                                           "bonded", "slipped"))
    for case in ("design", "shove"):
        for part in ("Spine", "Deck1"):
            v, label, p = ears[case][part]["far 1.5"]
            print("    %-7s %-6s %3.0f MPa, %5.2fx  %+4.0f, %+4.0f  %3.0f MPa"
                  "   %3.0f MPa" % (case, part, v, FY / v, p[0], p[1],
                                    bonded[case][part]["far 1.5"][0],
                                    slipped[case][part]["far 1.5"][0]))
    for group in ("mast", "deck"):
        for case in ("design", "shove"):
            s = ears["bolts"][(group, case)]["shear"]
            cap = grip * P.ISO_METRIC[sizes[group]]["As"]
            print("    the %s then carry %5.2f kN in the plane, %-7s %.2fx"
                  " friction" % (long_name[group], s[0] / 1000.0, case + ",",
                                 cap / s[0]))
    say("where that is under 1x the state cannot hold, and the joints go on "
        "toward the slipped model. The friction states between are not "
        "computed.")

    print("")
    print("THE MESH CHECK - deck 1 at %g, then %g mm; the spine at %g, then "
          "%g mm" % (MESH["Deck1"], FINER["Deck1"]["Deck1"], MESH["Spine"],
                     FINER["Spine"]["Spine"]))
    print("-" * 72)
    say("each plate refined in a run of its own, every other part at its "
        "base size, repeating the steps the headline figures come from, in "
        "both joint models. Far field at 1.5t and 3t, base -> finer:")
    moves, corners = [], []
    for joints in ("bonded", "slipped"):
        a_run = base[joints]
        for label, _t in a_run["rows"]:
            for part in ("Deck1", "Spine"):
                a = a_run["mesh"][label][part]
                b = runs[("finer " + part, joints)]["mesh"][label][part]
                cells = []
                for key in ("far 1.5", "far 3.0"):
                    va, vb = a[key][0], b[key][0]
                    change = 100.0 * (vb / va - 1.0)
                    moves.append(abs(change))
                    cells.append("%3.0f->%3.0f %+5.1f%%" % (va, vb, change))
                print("  %-7s %-25s %-5s %s  %s"
                      % (joints, label, "deck1" if part == "Deck1"
                         else "spine", cells[0], cells[1]))
                if part == "Deck1":
                    va, vb = a["corner"][0], b["corner"][0]
                    corners.append(100.0 * (vb / va - 1.0))
    say("the far fields move by %.1f %% at most. Deck 1 at the wells' "
        "corner radii moves by %+.1f to %+.1f %%: the radius is drawn, but "
        "its %g mm elements do not resolve it, so that figure is shown and "
        "not used." % (max(moves), min(corners), max(corners), MESH["Deck1"]))

    print("")
    print("WHAT THIS DOES NOT COVER")
    print("-" * 72)
    for line in ("contact. The parts touch only at the washers, so a plate "
                 "pressing on another elsewhere is not credited, and a tie "
                 "never lets go, and it carries a moment across its washer "
                 "as if the plates were one there. So a joint's prying, its "
                 "faces parting where a plate pivots on an edge beyond its "
                 "bolts, is not shown: the ear bolts stand %.0f mm in from "
                 "each ear's end." % P.SPINE_EAR_BOLT_IN,
                 "friction between the bounds: bolts that hold on it while "
                 "others slip, and the slip itself, up to each hole's "
                 "clearance.",
                 "the weight's own path. The design case puts the robot's "
                 "doubled weight in at its CG, through the plug, where most "
                 "of it really sits on the deck and the wheels: that routes "
                 "more of it through deck 1 than it carries.",
                 "where a restraint really holds. The restrained shove holds "
                 "the base down at its wheels, as a pinned base is held; a "
                 "wall with a stop behind a caster reacts it on the lid's "
                 "edge and on the stop instead. THE STOP AT A WALL takes the "
                 "stop's share into deck 1; the push and the lid's edge "
                 "together are step 3.4's.",
                 "the base shell and the skirt, which are PETG and fixed to "
                 "deck 1. They would stiffen it; leaving them out is "
                 "conservative for deck 1 and says nothing about them.",
                 "the dropouts' tabs in the spine's slots, a slip fit that "
                 "carries shear the model leaves to the tie bolts.",
                 "the column, its cross bolts and the fixings: "
                 "mast-foot-fixing.py checks those.",
                 "fatigue, a fall, and any test. It is linear and computed; "
                 "only a push test validates it."):
        say(line, bullet=True)


main()
