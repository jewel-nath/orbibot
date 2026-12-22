"""A linear FEA of v2's skirt and its lid, the panels as one ring and the
lid plates bolted to their seat, under the shove on a 100 mm hand and under
a wall's reaction on the lid's edge.

Run:  "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/fea-skirt-v2.py

Frozen with v2: it reads the snapshot in build/v2/frozen/ through
paths.freeze, so a v3 edit cannot move it (build/v2/README.md).

Plan steps 3.3 and 3.4. ADR-0020 holds each skirt panel to the restrained
shove, params.SHOVE_N, on a hand decisions.SKIRT_PUSH_WIDTH_MM square
anywhere on it, without yield, with the lid tying the panel's top edge; and a
shove against a wall lands on the lid's edge, which is to hold it without
yield too (ADR-0018). This takes the eight panels as the v2 build draws them
(ADR-0028) - wall, foot flange, seat, seam strip and the lid nuts' blocks
under the seat, cut for the ToF windows and the bolts - as one ring coupled
at its seams, with the eight lid plates on the seat, and pushes that hand
round it, low and high. ADR-0021 took the wall to 4 mm on this model's
figures, when the ring was four panels. It takes well over an hour, so
record-build.py runs it only when named.

THE IDEALISATION:
  - each panel is second-order tetrahedra, meshed by gmsh, and each lid
    plate one layer of 15-node wedges through its thickness, solved by
    CalculiX (chassis/fea.py). PETG is linear elastic, E part_mass.E_PETG,
    Poisson's ratio ASSUMED
  - each panel carries its own seam strip, root and nose, at the seam it
    starts at, with the nose's printed fit closed: that step is a sliver no
    tetrahedron can mesh, and closing it thins the root by only the fit
  - each lid nut's block under the seat is meshed solid, and the lid bolts'
    sleeve pockets are left uncut in the seat and the plate: they lie under
    the clamps' rigid patches, and cutting them would only crowd the mesh
    where the far field does not look
  - THE SEAMS as drawn. A panel ends at a tangent point, where the next
    panel's strip nose stands behind it, so an inward push bears on the
    nose. The end's inner edge is tied to the nose, normal to the flat that
    meets the corner there, along
    the line where the nose springs from its root: a line and not the whole
    lap, since a strip that only laps holds neither a pull nor a turn. The
    report prints each seam's push, and any pull, which the lap would open
  - THE LID as base_shell.lid() cuts it, bolted to its panel's seat at
    base_shell.lid_bolts(). Each bolt is a rigid patch LID_CLAMP_OD across
    on the plate's top, where its head clamps, and a rigid core as wide
    through the seat and its block down to the nut's face, which the sleeve
    and the nut hold, joined by stiff springs, whose forces are the bolt's
    shear and tension. The plates touch nothing else. Where they meet each
    other they are OPEN in one model and KEYED in the other (ADR-0023): the
    two plates tied across the seam line over each key's neck, through the
    plate's whole thickness, so the tie's force is the key's and the key's
    own stress is the hand formula's in key_stress()
  - the foot in two models that bound it. ON ITS BOLTS: each foot bolt a
    rigid tie over its washer on the flange, fixed to the deck, and nothing
    else, so the flange between bolts may lift and sink. BEARING: the
    flange's underside held wherever deck 1 is under it as well, so it can
    neither lift nor sink. The bolts are the build's own,
    base_shell.foot_bolts()
  - the hand is a square patch on the wall's outer face, pushing in along
    its normal, as a pressure spread consistently over the faces: every
    STATION round the ring, and at each seam flush with either side of it
    and across it, on the keyed lid, as ADR-0023 draws it
  - THE KEYS' FIT. A key bears only once its plates have slid past each
    other by its printed fit, so every hand is pushed on the open lid as
    well, to find how far they slide at the keys. The share of a hand taken
    before the keys at two seams bear is the fit over that slide, and under
    each hand each panel answers to its keyed figures plus that hand's share
    of its open-lid ones
  - THE WALL: restrained-push.py's reaction on the lid's edge, straight
    back against a wall with a stop behind a rear caster, spread evenly
    along the rear face's straight edge, in both lid models
PRINTED STANDING, a panel's layers lie flat. A wall bending up and down, as
it spans between the foot and the lid, pulls across its layers, which bond at
about half the in-layer strength; bending round the outline stays in them. So
each answers to its own figure: mast-foot-fixing.py's PETG_INTERLAYER across
the layers and PETG_F along them, in tension. A lid plate prints flat, so its
own bending and stretching stay in its layers, and it answers to PETG_F. A
peak where the wall meets its flange, its seat or its strip root's edge, a
sharp inside corner in the model, has no limit and grows with the mesh, so
each also reports its FAR FIELD, 1.5 thicknesses clear of those corners, the
ToF windows, every bolt, the ends of the lid nuts' blocks, the seam lines,
the lid's square opening's corners, its loaded edge and its keys' ties.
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
import Part

import decisions
import params as P
import part_mass
from fea import TOL, Model, face_at, mesh_face, say, solve
from v2 import base_shell, sensors


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# PETG's figures and the bolt table are mast-foot-fixing's; where deck 1 is
# under the foot is skirt-loads', which holds its walk to the solid model;
# the wall's reaction is restrained-push's.
mf = _study("mast-foot-fixing")
sl = _study("skirt-loads")
rp = _study("restrained-push")
lm = _study("lidar-mount")

E_PETG = part_mass.E_PETG
NU_PETG = 0.38                   # ASSUMED, the middle of PETG's 0.37-0.40
ALONG, ACROSS = mf.PETG_F, mf.PETG_INTERLAYER
HAND = decisions.SKIRT_PUSH_WIDTH_MM
NEED = decisions.SKIRT_PANEL_MIN
PUSH = P.SHOVE_N
WALL_N = rp.wall_reactions()[0]
T = P.SKIRT_T
CLEAR = 1.5                      # far field, thicknesses clear
STATION = 50.0                   # mm between hands round the ring
WASHER_R = P.SKIRT_WASHER_OD / 2.0
CLAMP_R = P.LID_CLAMP_OD / 2.0
MESH_H, FINER_H = 6.0, 4.5
# A seam's tie, per pair of nodes, and a lid bolt's, per bolt: stiff against
# the parts, soft enough that the force reads back from the displacements.
SEAM_K = 1.0e4                   # N/mm
BOLT_K = 1.0e5                   # N/mm
BATCH = 24                       # load steps per CalculiX run, to bound memory
FOOTS = ("on its bolts", "bearing")
LIDS = ("open", "keyed")
# A key's neck, bent in the plate's plane by the force along its seam; and
# what a lid bolt's sleeve bears on in the plate and the seat (ADR-0015).
KEY_Z = P.LID_KEY_T * P.LID_KEY_NECK ** 2 / 6.0
KEY_FIT = decisions.PETG_FIT_MM  # each key's pocket, larger all round
HELD_CAP = (ALONG * P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.LID_BOLT_M]["d"]
            * min(P.LID_T, P.SKIRT_SEAT_T))
Z_FOOT = P.SKIRT_Z0 + P.SKIRT_FLANGE_T
Z_SEAT = P.SKIRT_Z1 - P.SKIRT_SEAT_T
Z_NUT = (Z_SEAT - P.ISO_METRIC[P.LID_BOLT_M]["nut_m"]
         - decisions.PETG_FIT_MM)      # the lid nut's lower face
FLAT_Y = P.BASE_Y - P.SKIRT_R    # the rear face's straight edge, +- this
# A lid nut's block: its lowest point on the wall, and the farthest the wall
# it stands on reaches from its bolt, at the block's end, on the outer face.
Z_BLOCK = base_shell.nut_block_bottom()
BLOCK_R = math.hypot(P.LID_NUT_BLOCK / 2.0, P.SKIRT_T + P.SKIRT_SEAT / 2.0)


# ------------------------------------------------------------- the outline
def outline(x, y):
    """(depth inboard of the skirt's outer face, the outward normal)."""
    cx = min(max(x, P.BASE_XR + P.SKIRT_R), P.BASE_XF - P.SKIRT_R)
    cy = min(max(y, -(P.BASE_Y - P.SKIRT_R)), P.BASE_Y - P.SKIRT_R)
    vx, vy = x - cx, y - cy
    r = math.hypot(vx, vy)
    return P.SKIRT_R - r, (vx / r, vy / r) if r > 1e-9 else (0.0, 0.0)


def stations():
    """(x, y, outward normal, tangent) of each hand round the ring: every
    STATION, and at each seam flush with either side of it and across it."""
    walk = list(sl.walk(0.0, step=1.0))
    along, s = [], 0.0
    for p in walk:
        along.append(s + p[3] / 2.0)
        s += p[3]
    targets = list(np.arange(0.0, s, STATION))
    owner = [sl.panel_of(p[0], p[1]) for p in walk]
    for i in range(len(walk)):
        if owner[i] != owner[i - 1]:
            at = along[i] - walk[i][3] / 2.0
            targets += [at - HAND / 2.0, at, at + HAND / 2.0]
    along = np.array(along)
    out = []
    for t in sorted(tt % s for tt in targets):
        x, y, n_in, _ds, _r = walk[int(np.argmin(np.abs(along - t)))]
        n = (-n_in[0], -n_in[1])
        out.append((x, y, n, (-n[1], n[0])))
    return out


def seam_of(letter, end):
    """The seam a panel starts at, or with `end` the one it ends at: (the
    coordinate index across it, its station, the side the panel lies on).
    The DOF normal to the flat at the end seam is 2 minus the index."""
    i = P.SKIRT_PANELS.index(letter)
    axis, at, sign = P.SKIRT_SEAMS[(i + end) % len(P.SKIRT_SEAMS)]
    # a panel keeps what is beyond the seam it starts at, before its end
    side = (1 if sign > 0 else -1) * (-1 if end else 1)
    return (0 if axis == "X" else 1), at, side


# ---------------------------------------------------------------- the model
FACES = ((0, 1, 2, 4, 5, 6), (0, 1, 3, 4, 8, 7), (1, 2, 3, 5, 9, 8),
         (0, 2, 3, 6, 9, 7))      # a C3D10's faces: corners, then midsides
# A C3D15's side faces, by its bottom edge: that edge's two corners, then the
# four midside nodes a uniform edge load goes to.
SIDES = ((0, 1, (6, 9, 12, 13)), (1, 2, (7, 10, 13, 14)),
         (2, 0, (8, 11, 14, 12)))


def outer_faces(m, name):
    """The panel's faces on the wall's outer surface, as (midside nodes,
    area, centre)."""
    out = []
    for _e, ns in m.parts[[p[0] for p in m.parts].index(name)][2]:
        for face in FACES:
            pts = [m.nodes[ns[i]] for i in face[:3]]
            if all(abs(outline(p[0], p[1])[0]) < 1e-3 for p in pts):
                a, b, c = (np.array(p) for p in pts)
                area = 0.5 * float(np.linalg.norm(np.cross(b - a, c - a)))
                out.append(([ns[i] for i in face[3:]], area, (a + b + c) / 3))
    return out


def hand(faces, st, z0):
    """A square hand centred on the station, from z0 up: the nodal forces of
    PUSH spread over it as a uniform pressure. On six-node triangles that is
    a third of each face's share at each midside."""
    x, y, n, t = st
    chosen = [(mid, area) for mid, area, c in faces
              if abs((c[0] - x) * t[0] + (c[1] - y) * t[1]) <= HAND / 2
              and (c[0] - x) * n[0] + (c[1] - y) * n[1] > -HAND / 2
              and z0 <= c[2] <= z0 + HAND]
    total = sum(a for _m, a in chosen)
    if total < 0.5 * HAND * HAND:
        return None
    force = {}
    for mid, area in chosen:
        for node in mid:
            force[node] = force.get(node, 0.0) + PUSH * area / total / 3.0
    return force


def wall(m, lids):
    """WALL_N along +X on the lid's rear edge, spread evenly along the rear
    face's straight run and shared among each side face's four midside
    nodes. Returns {node: force}."""
    edges = []
    for name in lids:
        for _e, ns in m.parts[[p[0] for p in m.parts].index(name)][2]:
            for a, b, mids in SIDES:
                pa, pb = m.nodes[ns[a]], m.nodes[ns[b]]
                if all(abs(p[0] - P.BASE_XR) < TOL and abs(p[1]) <= FLAT_Y
                       + TOL for p in (pa, pb)):
                    edges.append((math.hypot(pa[1] - pb[1], pa[0] - pb[0]),
                                  [ns[i] for i in mids]))
    total = sum(length for length, _m in edges)
    assert total > FLAT_Y, "the wall found no lid edge"
    force = {}
    for length, mids in edges:
        for node in mids:
            force[node] = force.get(node, 0.0) + WALL_N * length / total / 4.0
    return force


def line_at(m, nodes, tied, letter, end):
    """The inner edge of a panel's wall along its start or end seam, between
    the flanges: where a strip nose meets the end it backs."""
    k, at, _side = seam_of(letter, end)
    return [n for n in nodes if n not in tied
            and abs(outline(*m.nodes[n][:2])[0] - T) < TOL
            and abs(m.nodes[n][k] - at) < TOL
            and Z_FOOT - TOL <= m.nodes[n][2] <= Z_SEAT + TOL]


def key_ties(m, h):
    """Node pairs across each key's neck, base_shell.lid_keys(): each node of
    the tab's plate on the seam line within the neck, to its nearest on the
    pocket's plate at the same height within a mesh size. Returns [(tag, the
    coordinate index across the seam, [(tab node, pocket node)])]."""
    out = []
    for t, q, k, at, _side, c in base_shell.lid_keys():
        def on(tag, k=k, at=at, c=c):
            return [n for n in m.members["BaseLid_" + tag]
                    if abs(m.nodes[n][k] - at) < TOL
                    and abs(m.nodes[n][1 - k] - c) <= P.LID_KEY_NECK / 2 + TOL]
        tab, pocket = on(t), on(q)
        pb = np.array([m.nodes[n] for n in pocket])
        pairs = []
        for n in tab:
            p = np.array(m.nodes[n])
            d = np.where(np.abs(pb[:, 2] - p[2]) < TOL,
                         np.linalg.norm(pb - p, axis=1), 1e9)
            j = int(np.argmin(d))
            if d[j] < h:
                pairs.append((n, pocket[j]))
        assert pairs, "no nodes at the key %s|%s %+.0f" % (t, q, c)
        out.append(("%s|%s %+.0f" % (t, q, c), k, pairs))
    return out


def key_stress(across, along):
    """(the worst stress at a key's neck, its flank's bearing), MPa: bent at
    its root by the force along the seam, acting halfway along its reach,
    and pulled through its neck by the force across it."""
    bend = along * P.LID_KEY_REACH / 2.0 / KEY_Z
    pull = across / (P.LID_KEY_NECK * P.LID_KEY_T)
    return bend + pull, along / (P.LID_KEY_REACH * P.LID_KEY_T)


def build(panels, lids, h, work, foot, lid, hands, only=None):
    """The ring and its lid in one foot model and one lid model, with a step
    for every hand if `hands`, or only for the hands whose labels are in
    `only`, and then the wall. Returns (model, load labels,
    foot bolts as (x, y, reference node, rotation node), skirt seams as
    (name, DOF, [(end node, nose node)]), lid bolts as (x, y, plate's
    reference, seat's reference), the keys as key_ties() gives them)."""
    m = Model(E_PETG, NU_PETG)
    names = [n for n, _s, _k in panels]
    for name, shape, _kg in panels:
        m.solid(name, shape, h, work, curvature=True)
    plates = [n for n, _s, _k in lids]
    for name, shape, _kg in lids:
        nodes, tris = mesh_face(name, face_at(shape, "z", P.LID_Z0, -1), h)
        m.plate(name, nodes, tris, (0, 0, 1), P.LID_T)

    bolts = []
    for _tag, x, y in base_shell.foot_bolts():
        ns = m.pick(names, lambda p, x=x, y=y: (
            abs(p[2] - P.SKIRT_Z0) < TOL or abs(p[2] - Z_FOOT) < TOL)
            and math.hypot(p[0] - x, p[1] - y) <= WASHER_R + TOL)
        if ns:
            ref, rot = m.tie("bolt%+.0f%+.0f" % (x, y), ns,
                             (x, y, P.SKIRT_Z0))
            bolts.append((x, y, ref, rot))
    held = []
    for tag, x, y in base_shell.lid_bolts():
        def near(p, x=x, y=y):
            return math.hypot(p[0] - x, p[1] - y) <= CLAMP_R + TOL
        top = m.pick(["BaseLid_" + tag],
                     lambda p: abs(p[2] - P.LID_Z1) < TOL and near(p))
        under = m.pick(["BaseSkirt_" + tag],
                       lambda p: Z_NUT - TOL <= p[2] <= P.SKIRT_Z1 + TOL
                       and near(p))
        assert top and under, "lid bolt at %+.0f, %+.0f misses" % (x, y)
        lref, lrot = m.tie("head%+.0f%+.0f" % (x, y), top, (x, y, P.LID_Z1))
        sref, srot = m.tie("nut%+.0f%+.0f" % (x, y), under, (x, y, Z_SEAT))
        for dof in (1, 2, 3):
            m.link(lref, sref, dof, k=BOLT_K)
            m.link(lrot, srot, dof, turns=True)
        held.append((x, y, lref, sref))
    tied = set(n for _name, ns, _r, _o in m.rigid for n in ns)
    bed = [n for name in names for n in m.members[name]
           if abs(m.nodes[n][2] - P.SKIRT_Z0) < TOL
           and n not in tied and sl.on_deck(*m.nodes[n][:2])]
    bcs = ["%d, 1, 3, 0.0" % n for _x, _y, ref, rot in bolts
           for n in (ref, rot)]
    if foot == "bearing":
        bcs += ["%d, 3, 3, 0.0" % n for n in bed]

    seams = []
    for i, a in enumerate(names):
        b = names[(i + 1) % len(names)]
        la, lb = a.rsplit("_", 1)[1], b.rsplit("_", 1)[1]
        dof = 2 - seam_of(la, True)[0]
        end = line_at(m, m.members[a], tied, la, True)
        nose = sorted(line_at(m, m.members[b], tied, lb, False))
        assert end and nose, "no seam line at %s|%s" % (la, lb)
        z = np.array([m.nodes[n][2] for n in nose])
        pairs = [(n, nose[int(np.argmin(np.abs(z - m.nodes[n][2])))])
                 for n in end]
        for na, nb in pairs:
            m.link(na, nb, dof, k=SEAM_K)
        seams.append((la + "|" + lb, dof, pairs))
    # on the open lid the keys' pairs are only watched, for the slide
    joins = key_ties(m, h)
    for _tag, _k, pairs in (joins if lid == "keyed" else ()):
        for na, nb in pairs:
            for dof in (1, 2, 3):
                m.link(na, nb, dof, k=SEAM_K)
    # the lid where the LiDAR's adapter is bolted through it (ADR-0024)
    m.lidar = sorted(m.pick(["BaseLid_F"], lambda p: abs(
        p[2] - P.LID_Z1) < TOL and any(
        math.hypot(p[0] - P.LIDAR_X - dx, p[1] - dy) <= CLAMP_R + TOL
        for dx, dy in P.LIDAR_BOLTS)))
    assert m.lidar, "no lid nodes at the LiDAR's bolts"
    m.watch = sorted(set(m.lidar + [ref for _x, _y, ref, _rot in bolts]
                         + [n for _x, _y, a, b in held for n in (a, b)]
                         + [n for _s, _d, pairs in seams
                            for pair in pairs for n in pair]
                         + [n for _s, _k, pairs in joins
                            for pair in pairs for n in pair]))

    labels = []
    if hands:
        faces = []
        for name in names:
            faces += outer_faces(m, name)
        for st in stations():
            for z0, height in ((P.SKIRT_Z0, "low"),
                               (P.SKIRT_Z1 - HAND, "high")):
                if only is not None and (st[0], st[1], height) not in only:
                    continue
                force = hand(faces, st, z0)
                if force is None:
                    continue
                n_out = st[2]
                loads = []
                for node, f in sorted(force.items()):
                    loads.append("%d, 1, %.6f" % (node, -f * n_out[0]))
                    loads.append("%d, 2, %.6f" % (node, -f * n_out[1]))
                m.steps.append((bcs, loads))
                labels.append((st[0], st[1], height))
    m.steps.append((bcs, ["%d, 1, %.6f" % (node, f)
                          for node, f in sorted(wall(m, plates).items())]))
    labels.append(None)
    return m, labels, bolts, seams, held, joins


def far(p, bolts, held, windows, letter):
    """1.5 wall thicknesses clear of the wall's corners with its flange, its
    seat and its strip root's edge, of a ToF window, of every bolt, of the
    ends of the lid nuts' blocks and of the lines at both seams."""
    k = CLEAR * T
    if not (Z_FOOT + k <= p[2] <= Z_SEAT - k):
        return False
    if p[2] >= Z_BLOCK - k and any(
            math.hypot(p[0] - x, p[1] - y) < BLOCK_R + k
            for x, y, _a, _b in held):
        return False
    if any(math.hypot(p[0] - x, p[1] - y) < WASHER_R + k
           for x, y, _r, _o in bolts):
        return False
    if any(math.hypot(p[0] - x, p[1] - y) < CLAMP_R + k
           for x, y, _a, _b in held):
        return False
    i, at, side = seam_of(letter, False)
    if abs(side * (p[i] - at) - P.SKIRT_LAP) <= k:
        return False
    for end in (False, True):
        i, at, _side = seam_of(letter, end)
        if abs(p[i] - at) <= k:
            return False
    return not any(bb.XMin - k <= p[0] <= bb.XMax + k
                   and bb.YMin - k <= p[1] <= bb.YMax + k
                   and bb.ZMin - k <= p[2] <= bb.ZMax + k for bb in windows)


def far_lid(p, held):
    """1.5 plate thicknesses clear of every lid bolt's clamp, of the corners
    of the square opening deck 2 fills, of the edge the wall loads and of
    each key's tie, whose force the model puts on a line."""
    k = CLEAR * P.LID_T
    if any(math.hypot(p[0] - x, p[1] - y) < CLAMP_R + k
           for x, y, _a, _b in held):
        return False
    c = P.DECK2_XY / 2.0
    if any(math.hypot(p[0] - sx * c, p[1] - sy * c) < k
           for sx in (1, -1) for sy in (1, -1)):
        return False
    if any(abs(p[i] - at) < k and abs(p[1 - i] - mid) < P.LID_KEY_NECK / 2 + k
           for _t, _q, i, at, _s, mid in base_shell.lid_keys()):
        return False
    return not (p[0] - P.BASE_XR < k and abs(p[1]) <= FLAT_Y + k)


def slide(u, joins):
    """How far the open lid's plates slide past each other at the keys, in
    the lid's plane, mm: at the seam that slides second most, since the
    plate under a hand is held only once the keys at two of its seams
    bear."""
    worst = {}
    for tag, _k, pairs in joins:
        seam = tag.split()[0]
        s_mm = max(math.hypot(u[nb][0] - u[na][0], u[nb][1] - u[na][1])
                   for na, nb in pairs)
        worst[seam] = max(worst.get(seam, 0.0), s_mm)
    return sorted(worst.values(), reverse=True)[1]


def run(panels, lids, h, work, foot, lid, windows, hands=True, only=None):
    """Build the ring and its lid and solve it BATCH steps at a time, over
    every hand or those `only` names,
    keeping only the worst of each figure, over the hands and apart for the
    wall. Returns a dict: 'panel' {name: {figure: (MPa, hand, where)}},
    'lid' (MPa, hand, where), 'bolt' the worst foot bolt pull (N, hand,
    (x, y)), 'held' the worst lid bolt shear and tension ((N, hand, (x, y))
    each), 'seam' {seam: [push, pull]}, 'joins' each key's force on the
    keyed lid, 'slide' on the open lid the least slide() over the hands
    (mm, hand) and 'slides' each hand's, 'each' each hand's far fields
    {hand: {panel: {figure: MPa}}}, 'wall' the same figures under the wall
    with the foot bolts' shear, and the model's nodes and steps."""
    m, labels, bolts, seams, held, joins = build(panels, lids, h, work, foot,
                                                  lid, hands, only)
    steps = m.steps
    names = [n for n, _s, _k in panels]
    plates = [n for n, _s, _k in lids]
    panel = {}
    for name in names:
        ids = sorted(m.members[name])
        pts = [m.nodes[n] for n in ids]
        normal = [outline(p[0], p[1]) for p in pts]
        panel[name] = dict(
            ids=ids, pts=pts,
            wall=np.array([0.0 <= d <= T + TOL for d, _n in normal]),
            every=np.ones(len(ids), bool),
            keep=np.array([far(p, bolts, held, windows,
                               name.rsplit("_", 1)[1]) for p in pts]),
            # the outline's own tangent, for the stress along the layers
            tan=np.array([(-n[1], n[0]) for _d, n in normal]))
    lid_ids = sorted(n for name in plates for n in m.members[name])
    lid_pts = [m.nodes[n] for n in lid_ids]
    lid_keep = np.array([far_lid(p, held) for p in lid_pts])

    def blank():
        return dict(
            panel=dict((name, dict((key, (0.0, None, None)) for key in
                                   ("across, far", "across, peak",
                                    "along, far", "along, peak")))
                       for name in names),
            lid=(0.0, None, None), bolt=(0.0, None, None),
            shear=(0.0, None, None), held=[(0.0, None, None),
                                           (0.0, None, None)],
            seam=dict((tag, [0.0, 0.0]) for tag, _d, _p in seams),
            joins={}, slide=(float("inf"), None), lidar=(0.0, 0.0),
            each={}, slides={})

    out = {"hands": blank(), "wall": blank()}
    for first in range(0, len(steps), BATCH):
        m.steps = steps[first:first + BATCH]
        stress, react, disp = solve(m, work, "ring")
        for j, s in enumerate(stress):
            label = labels[first + j]
            best = out["wall" if label is None else "hands"]
            for name in names:
                q = panel[name]
                rows = np.array([s[n] for n in q["ids"]])
                sxx, syy, szz, sxy = (rows[:, 0], rows[:, 1], rows[:, 2],
                                      rows[:, 3])
                tan = q["tan"]
                s_tt = (tan[:, 0] ** 2 * sxx + tan[:, 1] ** 2 * syy
                        + 2 * tan[:, 0] * tan[:, 1] * sxy)
                for key, v, mask in (("across, far", szz, q["keep"]),
                                     ("across, peak", szz, q["wall"]),
                                     ("along, far", s_tt, q["keep"]),
                                     ("along, peak", s_tt, q["every"])):
                    i = int(np.argmax(np.where(mask, v, -1e9)))
                    if v[i] > best["panel"][name][key][0]:
                        best["panel"][name][key] = (float(v[i]), label,
                                                    q["pts"][i])
                    if label is not None and key.endswith("far"):
                        best["each"].setdefault(label, {}).setdefault(
                            name, {})[key] = float(v[i])
            rows = np.array([s[n] for n in lid_ids])
            # the larger principal stress in the plate's own plane
            mean = (rows[:, 0] + rows[:, 1]) / 2.0
            s1 = mean + np.hypot((rows[:, 0] - rows[:, 1]) / 2.0, rows[:, 3])
            i = int(np.argmax(np.where(lid_keep, s1, -1e9)))
            if s1[i] > best["lid"][0]:
                best["lid"] = (float(s1[i]), label, lid_pts[i])
            for x, y, r, _o in bolts:
                f = react[j][r]
                if -f[2] > best["bolt"][0]:
                    best["bolt"] = (-f[2], label, (x, y))
                if math.hypot(f[0], f[1]) > best["shear"][0]:
                    best["shear"] = (math.hypot(f[0], f[1]), label, (x, y))
            u = disp[j]
            for x, y, a, b in held:
                f = [BOLT_K * (u[a][d] - u[b][d]) for d in range(3)]
                for k, v in enumerate((math.hypot(f[0], f[1]), f[2])):
                    if v > best["held"][k][0]:
                        best["held"][k] = (v, label, (x, y))
            for tag, dof, pairs in seams:
                # inward on the nose: the end moving in past it
                push = sum(SEAM_K * (u[nb][dof - 1] - u[na][dof - 1])
                           * outline(*m.nodes[na][:2])[1][dof - 1]
                           for na, nb in pairs)
                best["seam"][tag][0] = max(best["seam"][tag][0], push)
                best["seam"][tag][1] = max(best["seam"][tag][1], -push)
            for tag, k, pairs in (joins if lid == "keyed" else ()):
                f = [sum(SEAM_K * (u[nb][d] - u[na][d]) for na, nb in pairs)
                     for d in range(2)]
                was = best["joins"].get(tag, (0.0, 0.0))
                best["joins"][tag] = (max(was[0], abs(f[k])),
                                      max(was[1], abs(f[1 - k])))
            if lid == "open" and label is not None:
                s_mm = slide(u, joins)
                best["slides"][label] = s_mm
                if s_mm < best["slide"][0]:
                    best["slide"] = (s_mm, label)
            if label is None:
                n = float(len(m.lidar))
                best["lidar"] = tuple(sum(u[a][i] for a in m.lidar) / n
                                      for i in range(2))
        del stress, react, disp
    out["nodes"], out["steps"] = len(m.nodes), len(steps)
    return out


def validate(work):
    """The tetrahedra against a hand cantilever of the wall's own section:
    the wall's height x 30 mm x the wall, held at one end and pushed 10 N at
    the other, at both mesh sizes. Returns {h: worst error along its middle
    half}."""
    L, B, F = P.SKIRT_Z1 - P.SKIRT_Z0, 30.0, 10.0
    out = {}
    for h in (MESH_H, FINER_H):
        m = Model(E_PETG, NU_PETG)
        m.solid("strip", Part.makeBox(L, B, T), h, work)
        root = m.pick(["strip"], lambda p: abs(p[0]) < TOL)
        tip = m.pick(["strip"], lambda p: abs(p[0] - L) < TOL)
        r_ref, r_rot = m.tie("root", root, (0, B / 2, T / 2))
        t_ref, _t = m.tie("tip", tip, (L, B / 2, T / 2))
        m.watch = [r_ref]
        m.steps.append((["%d, 1, 3, 0.0" % r_ref, "%d, 1, 3, 0.0" % r_rot],
                        ["%d, 3, %.1f" % (t_ref, -F)]))
        stress, _r, _u = solve(m, work, "strip")
        errs = []
        for n, s in stress[0].items():
            x, y, z = m.nodes[n]
            if L / 4 <= x <= 3 * L / 4 and abs(z - T) < TOL \
                    and B / 4 <= y <= 3 * B / 4:
                errs.append(s[0] / (6 * F * (L - x) / (B * T ** 2)) - 1.0)
        out[h] = min(errs)
    return out


def margin(best):
    """The lower of a panel's two far-field margins."""
    return min(ACROSS / best["across, far"][0], ALONG / best["along, far"][0])


def worst_panel(best):
    """(panel, its margin) of the least margin among the panels."""
    return min(((name, margin(b)) for name, b in best.items()),
               key=lambda r: r[1])


def main():
    # the lid bolts' small cuts lie under their clamps' ties, so they go
    # uncut, and the keys are ties across the seam line, so they go undrawn
    panels = base_shell.skirt(sensors.tof_windows(), fit=0.0, holes=False)[0]
    lids = base_shell.lid(keys=False, holes=False)[0]
    windows = [s.BoundBox for s in sensors.tof_windows().Solids]
    work = tempfile.mkdtemp(prefix="fea-skirt-v2-")
    runs, opens, walls = {}, {}, {}
    try:
        check = validate(work)
        for foot in FOOTS:
            runs[foot] = run(panels, lids, MESH_H, work, foot, "keyed",
                             windows)
            opens[foot] = run(panels, lids, MESH_H, work, foot, "open",
                              windows)
            walls[(foot, "keyed")] = runs[foot]["wall"]
            walls[(foot, "open")] = opens[foot]["wall"]
        # the mesh check, on the keyed lid in the foot model that governs, at
        # the hands that govern each figure there, and the wall
        worst = min(FOOTS, key=lambda f: worst_panel(
            runs[f]["hands"]["panel"])[1])
        best = runs[worst]["hands"]
        governing = set(b[key][1] for b in best["panel"].values()
                        for key in ("across, far", "along, far"))
        governing |= set([best["lid"][1], best["bolt"][1],
                          best["held"][0][1]])
        governing.discard(None)
        finer = run(panels, lids, FINER_H, work, worst, "keyed", windows,
                    only=governing)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    names = [n for n, _s, _k in panels]
    n_held = len(base_shell.lid_bolts())
    n_keys = len(base_shell.lid_keys())

    print("")
    print("=" * 72)
    print("  FEA OF THE v2 SKIRT RING AND ITS LID - linear, computed, not tested")
    print("=" * 72)
    say("the %d panels as the build draws them, %.0f mm walls, in "
        "second-order tetrahedra, and the %d %.0f mm lid plates in one "
        "layer of 15-node wedges, all PETG, E %.0f MPa, Poisson %.2f "
        "ASSUMED, %d nodes at %g mm; each panel's end tied to the next "
        "panel's strip nose; the lid clamped to the seat by %d %s bolts at "
        "%.0f mm at most, its plates joined by ADR-0023's %d keys, and in a "
        "second model open to each other at their seams; the foot on its %d "
        "%s bolts, and in a second model bearing on deck 1 as well."
        % (len(panels), T, len(lids), P.LID_T, E_PETG, NU_PETG,
           runs[FOOTS[0]]["nodes"], MESH_H,
           n_held, P.LID_BOLT_M, P.LID_BOLT_PITCH, n_keys,
           len(base_shell.foot_bolts()), P.SKIRT_BOLT_M))
    say("the loads: %.0f N on a %.0f mm square hand, every %.0f mm round the "
        "ring and at each seam, low and high, on the keyed lid and again on "
        "the open one: %d hands; and a wall's %.0f N on the lid's rear edge, "
        "straight back "
        "(restrained-push.py), in both lid models."
        % (PUSH, HAND, STATION, runs[FOOTS[0]]["steps"] - 1, WALL_N))
    say("the check: a %.0f x 30 x %.0f mm strip held at one end, 10 N at the "
        "other, in the same tetrahedra: its surface stress along the middle "
        "half comes out %s of the hand beam's, at %s mm."
        % (P.SKIRT_Z1 - P.SKIRT_Z0, T,
           " and ".join("%+.1f %%" % (100 * check[h])
                        for h in sorted(check, reverse=True)),
           " and ".join("%g" % h for h in sorted(check, reverse=True))))

    print("")
    print("PRINTED STANDING, ON THE KEYED LID - across the layers %.0f MPa, "
          "along them %.0f MPa; needs %.1fx" % (ACROSS, ALONG, NEED))
    print("-" * 72)
    print("  %-12s %-13s %18s %18s" % ("panel", "foot", "across, far",
                                       "along, far"))
    for name in names:
        for foot in FOOTS:
            b = runs[foot]["hands"]["panel"][name]
            a, g = b["across, far"][0], b["along, far"][0]
            print("  %-12s %-13s %6.1f MPa %5.2fx %6.1f MPa %5.2fx"
                  % (name, foot, a, ACROSS / a, g, ALONG / g))
    low = min(worst_panel(runs[f]["hands"]["panel"])[1] for f in FOOTS)
    say("the least of them %.2fx: %s." % (
        low, "HELD without yield" if low >= NEED else "SHORT of the %.1fx "
        "ADR-0020 asks" % NEED))
    print("")
    for name in names:
        for foot in FOOTS:
            b = runs[foot]["hands"]["panel"][name]
            _v, (hx, hy, height), p = b["across, far"]
            say("%s, %s: across the layers worst at X %+.0f, Y %+.0f, Z %.0f, "
                "the hand %s at X %+.0f, Y %+.0f; peak at a corner %.0f MPa."
                % (name, foot, p[0], p[1], p[2], height, hx, hy,
                   b["across, peak"][0]))

    print("")
    print("THE KEYS' FIT - %.1f mm all round, printed" % KEY_FIT)
    print("-" * 72)
    fit_low = None
    for foot in FOOTS:
        s_mm, (hx, hy, height) = opens[foot]["hands"]["slide"]
        say("%s: on the open lid, a hand slides the plates past each other "
            "at the keys of two seams by %.1f mm at the least, the hand %s "
            "at X %+.0f, Y %+.0f, so the fit lets %.0f %% of that hand in "
            "before they bear." % (foot, s_mm, height, hx, hy,
                                   100 * min(1.0, KEY_FIT / s_mm)))
        keyed, opened = runs[foot]["hands"], opens[foot]["hands"]
        for label, each in keyed["each"].items():
            share = min(1.0, KEY_FIT / opened["slides"][label])
            for name, k in each.items():
                o = opened["each"][label][name]
                least = min(ACROSS / (k["across, far"]
                                      + share * o["across, far"]),
                            ALONG / (k["along, far"]
                                     + share * o["along, far"]))
                if fit_low is None or least < fit_low[0]:
                    fit_low = (least, name, foot, label, share)
    open_low = min(worst_panel(opens[f]["hands"]["panel"])[1] for f in FOOTS)
    least, name, foot, (hx, hy, height), share = fit_low
    say("adding to each panel's worst on the keyed lid, hand by hand, that "
        "hand's share of its worst on the open lid, the least panel is at "
        "%.2fx, %s, %s, the hand %s at X %+.0f, Y %+.0f, whose share is "
        "%.0f %%: %s. Open throughout, with no key bearing, the least would "
        "be %.2fx." % (least, name, foot, height, hx, hy, 100 * share,
                       "HELD without yield" if least >= NEED
                       else "SHORT of the %.1fx ADR-0020 asks" % NEED,
                       open_low))

    print("")
    print("THE LID UNDER THE HANDS, KEYED - printed flat, along its layers "
          "%.0f MPa" % ALONG)
    print("-" * 72)
    for foot in FOOTS:
        b = runs[foot]["hands"]
        v, (hx, hy, height), p = b["lid"]
        say("%s: the plates' far field at most %.1f MPa, %.2fx, at X %+.0f, "
            "Y %+.0f, the hand %s at X %+.0f, Y %+.0f." % (
                foot, v, ALONG / v, p[0], p[1], height, hx, hy))
        (sv, _sl, (sx, sy)), (tv, _tl, (tx, ty)) = b["held"]
        say("%s: a lid bolt's shear at most %.0f N, at X %+.0f, Y %+.0f; its "
            "tension at most %.0f N, at X %+.0f, Y %+.0f." % (
                foot, sv, sx, sy, tv, tx, ty))

    print("")
    print("THE WALL - %.0f N on the lid's rear edge, straight back" % WALL_N)
    print("-" * 72)
    print("  %-13s %-7s %12s %16s %11s %11s" % (
        "foot", "lid", "least panel", "lid plates", "lid bolt", "foot bolt"))
    print("  %-13s %-7s %12s %16s %11s %11s" % (
        "", "seams", "", "", "shear", "shear"))
    for foot in FOOTS:
        for lid in LIDS:
            w = walls[(foot, lid)]
            name, mg = worst_panel(w["panel"])
            print("  %-13s %-7s %6s %5.2fx %5.1f MPa %5.2fx %9.0f N %9.0f N"
                  % (foot, lid, name.rsplit("_", 1)[1], mg, w["lid"][0],
                     ALONG / w["lid"][0], w["held"][0][0], w["shear"][0]))
    for foot in FOOTS:
        for lid in LIDS:
            w = walls[(foot, lid)]
            name, _mg = worst_panel(w["panel"])
            b = w["panel"][name]
            key = ("across, far" if ACROSS / b["across, far"][0]
                   <= ALONG / b["along, far"][0] else "along, far")
            q, p = b[key][2], w["lid"][2]
            say("%s, %s: %s worst %s the layers at X %+.0f, Y %+.0f, Z %.0f; "
                "the lid's far field at X %+.0f, Y %+.0f; a lid bolt pulls "
                "at most %.0f N, a foot bolt %.0f N." % (
                    foot, lid, name, key.split(",")[0], q[0], q[1], q[2],
                    p[0], p[1], w["held"][1][0], w["bolt"][0]))
    keyed = [walls[(f, "keyed")] for f in FOOTS]
    butted = min(worst_panel(walls[(f, "open")]["panel"])[1] for f in FOOTS)
    low = min(worst_panel(w["panel"])[1] for w in keyed)
    lid_low = ALONG / max(w["lid"][0] for w in keyed)
    butted_held = max(walls[(f, "open")]["held"][0][0] for f in FOOTS)
    butted_low = min(butted, HELD_CAP / butted_held)
    say("with the plates butted the least panel is at %.2fx and a lid bolt "
        "takes %.0f N, %.2fx what its sleeve bears: %s. Keyed, the least "
        "panel is at %.2fx and the lid's plates at %.2fx: %s." % (
            butted, butted_held, HELD_CAP / butted_held,
            "SHORT, and the keys are what hold it" if butted_low < NEED
            else "held, and the keys add to it", low, lid_low,
            "HELD without yield" if min(low, lid_low) >= NEED
            else "SHORT of the %.1fx ADR-0018 asks" % NEED))

    print("")
    print("THE KEYS - %d, a %.0f mm neck, %.0f mm head and %.0f mm reach, %.0f "
          "mm deep; along the layers %.0f MPa" % (
              n_keys, P.LID_KEY_NECK, P.LID_KEY_HEAD, P.LID_KEY_REACH,
              P.LID_KEY_T, ALONG))
    print("-" * 72)
    print("  %-13s %-12s %8s %8s %16s %16s" % (
        "foot", "key", "across", "along", "at its neck", "flank bearing"))
    key_low = None
    for foot in FOOTS:
        for tag, (across, along) in sorted(walls[(foot, "keyed")]["joins"]
                                           .items()):
            neck, flank = key_stress(across, along)
            print("  %-13s %-12s %6.0f N %6.0f N %6.1f MPa %5.2fx "
                  "%6.1f MPa %5.2fx" % (foot, tag, across, along, neck,
                                        ALONG / neck, flank, ALONG / flank))
            least = min(ALONG / neck, ALONG / flank)
            if key_low is None or least < key_low[0]:
                key_low = (least, foot, tag)
    hand_low = None
    for foot in FOOTS:
        for tag, (across, along) in runs[foot]["hands"]["joins"].items():
            neck, flank = key_stress(across, along)
            least = min(ALONG / neck, ALONG / flank)
            if hand_low is None or least < hand_low[0]:
                hand_low = (least, foot, tag)
    # a lid bolt's shear, under the hands and the wall, on the keyed lid
    shears = [(runs[f]["hands"]["held"][0], "a hand, %s" % f) for f in FOOTS]
    shears += [(walls[(f, "keyed")]["held"][0], "the wall, %s" % f)
               for f in FOOTS]
    (held_n, _l, (hx, hy)), held_on = max(shears, key=lambda r: r[0][0])
    say("the least key %.2fx under the wall, %s, %s, and %.2fx under the "
        "hands, %s, %s. A lid bolt's sleeve bears on %.0f mm of PETG, %.0f N "
        "at %.0f MPa; the most a lid bolt takes is %.0f N, under %s, at X "
        "%+.0f, Y %+.0f: %.2fx." % (
            key_low[0], key_low[2], key_low[1], hand_low[0], hand_low[2],
            hand_low[1], min(P.LID_T, P.SKIRT_SEAT_T), HELD_CAP, ALONG,
            held_n, held_on, hx, hy, HELD_CAP / held_n))
    # the pedestal under the lid, which the model leaves out (ADR-0024)
    fwd, back = lm.lid_move_allowed()
    for foot in FOOTS:
        ux, uy = walls[(foot, "keyed")]["lidar"]
        move, allow = math.hypot(ux, uy), (fwd if ux >= 0 else back)
        say("%s: the lid at the LiDAR's bolts moves %.3f mm over deck 1, %s; "
            "the pedestal takes that up to %.2f mm (lidar-mount.py): %.1fx."
            % (foot, move, "forward" if ux >= 0 else "rearward", allow,
               allow / move))
    held_all = min(low, lid_low, key_low[0], HELD_CAP / held_n)
    say("under the wall, the panels, the lid, its keys and its bolts at "
        "%.2fx at the least: %s." % (
            held_all, "HELD without yield" if held_all >= NEED
            else "SHORT of the %.1fx ADR-0018 asks" % NEED))

    print("")
    print("THE SEAMS - each end on the next panel's strip nose")
    print("-" * 72)
    print("  %-6s %24s %24s" % ("seam", "leans on it, at most",
                                "pulls it, at most"))
    for tag in runs[FOOTS[0]]["hands"]["seam"]:
        push = max(runs[f]["hands"]["seam"][tag][0] for f in FOOTS)
        pull = max(runs[f]["hands"]["seam"][tag][1] for f in FOOTS)
        print("  %-6s %22.0f N %22.0f N" % (tag, push, pull))
    say("a push is the lap in compression, as it is drawn to work. A pull is "
        "a hand that draws an end off its nose, which the lap would let go: "
        "for that hand the end is freer than modelled.")

    print("")
    print("THE FOOT BOLTS")
    print("-" * 72)
    for foot in FOOTS:
        v, (hx, hy, height), (x, y) = runs[foot]["hands"]["bolt"]
        say("%s: the worst pull under a hand %.0f N, on the bolt at X %+.0f, "
            "Y %+.0f, the hand %s at X %+.0f, Y %+.0f." % (foot, v, x, y,
                                                          height, hx, hy))
    for w, foot in zip(keyed, FOOTS):
        v, _l, (x, y) = w["bolt"]
        say("%s: the worst pull under the wall, on the keyed lid, %.0f N, on "
            "the bolt at X %+.0f, Y %+.0f." % (foot, v, x, y))
    pull = max([runs[f]["hands"]["bolt"][0] for f in FOOTS]
               + [w["bolt"][0] for w in keyed])
    say("skirt-fixing.py sizes the bolt to the largest, under a hand or the "
        "wall, %.0f N." % pull)
    for line in P.stale(("SKIRT_BOLT_PULL_N", pull, 0.5)):
        print(line)

    print("")
    print("THE MESH CHECK - the foot %s, at %g then %g mm, %d nodes, at the %d"
          % (worst, MESH_H, FINER_H, finer["nodes"], finer["steps"] - 1))
    print("hands that govern at %g mm, and the wall" % MESH_H)
    print("-" * 72)
    for name in names:
        for key in ("across, far", "along, far"):
            a = runs[worst]["hands"]["panel"][name][key][0]
            b = finer["hands"]["panel"][name][key][0]
            print("  %-12s %-12s %8.1f -> %8.1f MPa  %+5.1f %%"
                  % (name, key, a, b, 100.0 * (b / a - 1.0)))
    print("  under the hands, then under the wall:")
    for label, a, b, unit in (
            ("the lid, hands", runs[worst]["hands"]["lid"][0],
             finer["hands"]["lid"][0], "MPa"),
            ("the worst foot bolt", runs[worst]["hands"]["bolt"][0],
             finer["hands"]["bolt"][0], "N"),
            ("the worst lid bolt", runs[worst]["hands"]["held"][0][0],
             finer["hands"]["held"][0][0], "N"),
            ("keyed wall, least panel", worst_panel(
                walls[(worst, "keyed")]["panel"])[1],
             worst_panel(finer["wall"]["panel"])[1], "x"),
            ("keyed wall, the lid", walls[(worst, "keyed")]["lid"][0],
             finer["wall"]["lid"][0], "MPa"),
            ("keyed wall, worst key", max(
                math.hypot(*f) for f in walls[(worst, "keyed")]["joins"]
                .values()), max(math.hypot(*f) for f in
                                finer["wall"]["joins"].values()), "N"),
            ("keyed wall, lid bolt", walls[(worst, "keyed")]["held"][0][0],
             finer["wall"]["held"][0][0], "N")):
        print("  %-25s %8.1f -> %8.1f %-4s %+5.1f %%"
              % (label, a, b, unit, 100.0 * (b / a - 1.0)))

    print("")
    print("WHAT THIS DOES NOT COVER")
    print("-" * 72)
    for line in ("the seam strips' own give. The tie makes the nose's line "
                 "and the end's move together; a nose flexing, or the "
                 "printed fit, lets an end move in further first.",
                 "contact. The foot bears on deck 1 only as the two models "
                 "say, and the lid bears on the seat only at its bolts. Its "
                 "plates meet only at the keys' ties, not along the rest of "
                 "a seam, where butting would carry a push; a key's printed "
                 "fit is closed, and the open lid prices what it lets in as "
                 "if the keys at two seams then bore at once.",
                 "the LiDAR's pedestal, which ties the lid to deck 1: "
                 "lidar-mount.py holds it to the lid's movement here.",
                 "the wall at any heading but straight back, which loads "
                 "another plate's edge; and the "
                 "bolts' own strength, prying and preload - skirt-fixing.py "
                 "sizes the foot's - and the ToF sensors behind their "
                 "windows.",
                 "printed PETG's real anisotropy beyond the two strengths, "
                 "its creep, and any test."):
        say(line, bullet=True)


main()
