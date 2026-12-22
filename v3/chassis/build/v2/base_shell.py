"""The base shell: the eight-panel PETG skirt and the eight lid plates on it.

The skirt is a wall only, open top and bottom. The casters swivel BELOW it -
each needs its whole swing circle clear and the front pair sweeps past deck
1's edge, so wrapping them was never possible. They show, which is what temi
and Pudu do.

EIGHT PANELS, not one: 540 mm of skirt across the P2S's 256 mm bed
(ADR-0028). The seams are the eight tangent points in params.SKIRT_SEAMS, so
each corner and each flat face is a panel, and the lid is cut on the same
planes. See chassis/studies/shell-splitting.md.
"""
import functools
import math

import Part
from FreeCAD import Vector

import decisions as D
import params as P
from .casters import STATIONS
from .decks import deck1
from .sensors import adapter_plan
from .shapes import nut_block, rounded_box


def ring(off, width, z0, z1):
    """A ring on the skirt's outline: `off` inboard of its outer face, `width`
    across, between two heights.

    The wall, the foot flange and both halves of every seam spigot are this
    one shape at different offsets. That is not tidiness - it is why they
    share surfaces exactly and so fuse into ONE solid rather than sitting
    beside each other.
    """
    return rounded_box(P.BASE_XR + off, P.BASE_XF - off,
                       -(P.BASE_Y - off), P.BASE_Y - off,
                       z0, z1, P.SKIRT_R - off).cut(
        rounded_box(P.BASE_XR + off + width, P.BASE_XF - off - width,
                    -(P.BASE_Y - off - width), P.BASE_Y - off - width,
                    z0 - 1, z1 + 1, P.SKIRT_R - off - width))


def _block(axis, at0, at1):
    """A block over the whole skirt, clipped on ONE axis to at0..at1."""
    lo = [P.BASE_XR - 50.0, -P.BASE_Y - 50.0, P.SKIRT_Z0 - 10.0]
    hi = [P.BASE_XF + 50.0, P.BASE_Y + 50.0, P.SKIRT_Z1 + 10.0]
    i = 0 if axis == "X" else 1
    lo[i], hi[i] = max(lo[i], at0), min(hi[i], at1)
    return Part.makeBox(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2],
                        Vector(*lo))


def _past(seam, sign):
    """One side of a seam's cut plane: +1 the side the walk goes TO, -1 the
    side it comes FROM. A plane cuts the outline in two places and this is
    what keeps a panel to the one that is its own."""
    axis, at, walk = seam
    big = 10000.0
    return (_block(axis, at, big) if sign * walk > 0
            else _block(axis, -big, at))


def _region(i, first=0):
    """Panel i's share of the outline, by params.panel_sides(): from its
    `first` half-space on, so 2 is only what holds a flat face to its own
    side of the base, or everywhere if it has none."""
    out = None
    for seam, sign in P.panel_sides(i)[first:]:
        out = _past(seam, sign) if out is None else out.common(
            _past(seam, sign))
    return out if out is not None else _block("X", -1e4, 1e4)


def skirt(windows, fit=P.SKIRT_SPIGOT_FIT, holes=True):
    """The eight panels, cut for the ToF windows and through the foot for
    their bolts' sleeves, with a block under the seat for each lid bolt's
    nut. `fit` is the strip nose's printed clearance; an FEA closes it, as
    its step is a sliver no tetrahedron can mesh. With `holes` False the
    lid bolts' sleeve pockets, nut slots and bores are left uncut, for an FEA
    that clamps the seat over them.

    Returns (parts, feet, flange, seat): each panel's own length of foot
    flange, which has to LAND on deck 1, and the whole flange and seat rings,
    which the assembly checks nothing on the deck fouls.
    """
    wall = ring(0.0, P.SKIRT_T, P.SKIRT_Z0, P.SKIRT_Z1)
    # The foot each panel is screwed down through. Nothing reaches the skirt
    # from inside - unlike the mast cover it has no column to hang off - so
    # the fixing has to be at the bottom, and a thin wall on a deck edge is a
    # line, not a land.
    flange = ring(P.SKIRT_T, P.SKIRT_FLANGE, P.SKIRT_Z0,
                  P.SKIRT_Z0 + P.SKIRT_FLANGE_T)
    # What the lid lands on - ADR-0009. The same ring as the foot, at the
    # other end of the wall, and the lid's land goes from 3 mm to 18.
    seat = ring(P.SKIRT_T, P.SKIRT_SEAT, P.SKIRT_Z1 - P.SKIRT_SEAT_T,
                P.SKIRT_Z1)
    # The seam strips run BETWEEN the two flanges: they start above the foot
    # so two flanges can butt at a seam without a nose landing on one, and
    # stop below the seat because a strip laps 15 mm into the next panel.
    # The root springs from the wall's own inner face and so is part of its
    # panel; the nose steps back by the fit, and that step is the clearance
    # the next panel takes.
    z0 = P.SKIRT_Z0 + P.SKIRT_FLANGE_T
    z1 = P.SKIRT_Z1 - P.SKIRT_SEAT_T
    root_ring = ring(P.SKIRT_T, P.SKIRT_T + fit, z0, z1)
    nose_ring = ring(P.SKIRT_T + fit, P.SKIRT_T, z0, z1)

    wall = wall.cut(windows)
    # each foot bolt's sleeve, in its printed pocket (ADR-0015)
    pocket = _sleeve_pocket(P.SKIRT_BOLT_M)
    parts, feet = [], {}
    for i, tag in enumerate(P.SKIRT_PANELS):
        a = P.SKIRT_SEAMS[i]
        region = _region(i)
        # the nose stands past the start seam, so only the rest holds it
        to = _past(P.SKIRT_SEAMS[(i + 1) % len(P.SKIRT_SEAMS)], -1).common(
            _region(i, 2))
        foot = flange.common(region)
        feet[tag] = foot
        panel = wall.common(region).fuse(foot).fuse(seat.common(region))
        for _t, x, y in (b for b in foot_bolts() if b[0] == tag):
            panel = panel.cut(Part.makeCylinder(
                pocket / 2.0, P.SKIRT_FLANGE_T + 2.0,
                Vector(x, y, P.SKIRT_Z0 - 1.0)))
        # The spigot straddles the START seam: SKIRT_LAP of root inside this
        # panel and SKIRT_LAP of nose back past the seam into the previous
        # one. The end seam would put that 15 mm along the panel's LONG axis;
        # the start seam is at right angles to the flat face.
        ax, at, walk = a
        root = _block(ax, at, at + P.SKIRT_LAP)
        nose = _block(ax, at - P.SKIRT_LAP, at)
        if walk < 0:
            root, nose = nose, root
        panel = panel.fuse(root_ring.common(region).common(root))
        panel = panel.fuse(nose_ring.common(to).common(nose))
        for _t, x, y in (b for b in lid_bolts() if b[0] == tag):
            block, cut = _nut_block(x, y)
            panel = panel.fuse(block)
            if holes:
                panel = panel.cut(cut)
        parts.append(("BaseSkirt_%s" % tag, panel,
                      0.9 / len(P.SKIRT_PANELS)))
    return parts, feet, flange, seat


@functools.lru_cache(maxsize=None)
def foot_bolts():
    """(panel, x, y) of each foot bolt, on the foot flange's centreline:
    each panel's runs with deck 1 under them, SKIRT_BOLT_EDGE clear of the
    deck's every edge and hole, SKIRT_BOLT_BOSS clear of a caster's stem,
    out of the bumper's slide room under the deck, as every hole in it is,
    and with the washer clear of the seam strips at the flange's ends. Each
    run is cut into equal pitches no longer than SKIRT_BOLT_PITCH,
    SKIRT_BOLT_END in from either end; a run too short for that takes one,
    at its middle."""
    d = P.SKIRT_T + P.SKIRT_FLANGE / 2.0
    z = P.DECK_Z + P.DECK_T
    top = [f for f in deck1(tapped=False).Faces
           if f.normalAt(0, 0).z > 0.5
           and abs(f.CenterOfMass.z - z) < 1e-6][0]
    stems = [(x, y) for _n, x, y in STATIONS]
    edge = P.SKIRT_BOLT_EDGE
    m = P.ISO_METRIC[P.SKIRT_BOLT_M]
    x0, x1, y0, y1, _z0, _z1 = P.SLIDE_UNDER
    slide = m["tap"] / 2.0
    strip = P.SKIRT_LAP + P.SKIRT_WASHER_OD / 2.0 + 1.0

    def fits(p):
        if any(math.hypot(p.x - x, p.y - y) < P.SKIRT_BOLT_BOSS
               for x, y in stems) or not top.isInside(p, 1e-6, True):
            return False
        if (x0 - slide <= p.x <= x1 + slide
                and y0 - slide <= abs(p.y) <= y1 + slide):
            return False
        v = Part.Vertex(p)
        return all(w.distToShape(v)[0] >= edge for w in top.Wires
                   if _near(w.BoundBox, p, edge))

    return _spaced(d, z, fits, strip, P.SKIRT_BOLT_PITCH, P.SKIRT_BOLT_END)


@functools.lru_cache(maxsize=None)
def lid_bolts():
    """(panel, x, y) of each lid bolt, on the seat's centreline: the clamp
    clear of the LiDAR's adapter on the lid (ADR-0024), of the seam strips
    below the seat and of every foot bolt's washer below, so nothing stands
    over a foot bolt's head. In runs spaced as the foot's are."""
    d = P.SKIRT_T + P.SKIRT_SEAT / 2.0
    strip = P.SKIRT_LAP + P.LID_CLAMP_OD / 2.0 + 1.0
    adapter = [f for f in adapter_plan(P.LID_Z1, P.LIDAR_ADAPTER_T).Faces
               if f.normalAt(0, 0).z < -0.5][0]
    off_adapter = P.LID_CLAMP_OD / 2.0 + 1.0
    feet = [(x, y) for _t, x, y in foot_bolts()]
    off_foot = (P.LID_CLAMP_OD + P.SKIRT_WASHER_OD) / 2.0 + 1.0

    def fits(p):
        on_lid = Part.Vertex(Vector(p.x, p.y, P.LID_Z1))
        return (adapter.distToShape(on_lid)[0] >= off_adapter
                and all(math.hypot(p.x - x, p.y - y) >= off_foot
                        for x, y in feet))

    return _spaced(d, P.LID_Z0, fits, strip, P.LID_BOLT_PITCH,
                   P.LID_BOLT_END)


def _spaced(inset, z, fits, strip, pitch, end):
    """(panel, x, y) of bolts on the line `inset` in from the skirt's outer
    face: each panel's runs where fits() holds, `strip` clear of the panel's
    two ends, cut into equal pitches no longer than `pitch`, `end` in from
    either end. A run too short for that takes one, at its middle."""
    loop = rounded_box(P.BASE_XR + inset, P.BASE_XF - inset,
                       -(P.BASE_Y - inset), P.BASE_Y - inset, z, z + 1.0,
                       P.SKIRT_R - inset)
    loop = [f for f in loop.Faces if f.normalAt(0, 0).z < -0.5][0].OuterWire
    out = []
    for i, tag in enumerate(P.SKIRT_PANELS):
        chain = Part.Wire(Part.__sortEdges__(
            loop.common(_region(i)).Edges))
        # a point every millimetre, in the wire's own order
        pts = chain.discretize(Number=int(math.ceil(chain.Length)) + 1)
        step = chain.Length / (len(pts) - 1)
        runs, start = [], None
        for k, p in enumerate(pts):
            if strip <= k * step <= chain.Length - strip and fits(p):
                start = k if start is None else start
                last = k
            elif start is not None:
                runs.append((start, last))
                start = None
        if start is not None:
            runs.append((start, last))
        for a, b in runs:
            span = (b - a) * step - 2 * end
            # a run too short for two bolts a useful way apart takes one
            if span < pitch / 2.0:
                at = [(a + b) / 2.0 * step]
            else:
                n = int(math.ceil(span / pitch)) + 1
                at = [a * step + end + k * span / (n - 1) for k in range(n)]
            for s in at:
                p = pts[int(round(s / step))]
                out.append((tag, round(p.x, 1), round(p.y, 1)))
    return tuple(out)


def _near(box, p, r):
    """Is p within r of a bounding box?"""
    return (box.XMin - r <= p.x <= box.XMax + r
            and box.YMin - r <= p.y <= box.YMax + r)


@functools.lru_cache(maxsize=None)
def _plates():
    """The eight lid plates cut at the seams, before any key or hole, as
    ((tag, solid), ...).

    The plate follows the outer rim and is cut at the skirt's own seam planes,
    and round what passes through its plane: Deck2, which stands on the mast
    shroud in the central opening, and the LiDAR's cable, which drops through
    BaseLid_F behind the pedestal (ADR-0024).
    """
    blank = rounded_box(P.BASE_XR, P.BASE_XF, -P.BASE_Y, P.BASE_Y,
                        P.LID_Z0, P.LID_Z1, P.SKIRT_R)
    openings = Part.makeBox(P.DECK2_XY, P.DECK2_XY, P.LID_T,
                            Vector(-P.DECK2_XY / 2, -P.DECK2_XY / 2, P.LID_Z0))
    x, d = P.LIDAR_CABLE
    openings = openings.fuse(Part.makeCylinder(
        d / 2.0, P.LID_T, Vector(P.LIDAR_X + x, 0, P.LID_Z0)))
    plate = blank.cut(openings).removeSplitter()
    pieces, covered = {}, None
    for i, tag in enumerate(P.SKIRT_PANELS):
        piece = plate.common(_region(i))
        pieces[tag] = piece
        covered = piece if covered is None else covered.fuse(piece)
    # The sole remainder is the strip beside Deck2 specified by base-lid.md.
    # Deriving it by subtraction avoids duplicating its coordinates.
    pieces["F"] = pieces["F"].fuse(plate.cut(covered)).removeSplitter()
    for tag in P.SKIRT_PANELS:
        pieces[tag] = pieces[tag].removeSplitter()

    # Check the assembly, not just each printable piece: no missing strip and
    # no double-counted material at a seam. Numerical tolerances are not sizes.
    union = pieces[P.SKIRT_PANELS[0]]
    for tag in P.SKIRT_PANELS[1:]:
        union = union.fuse(pieces[tag])
    assert plate.cut(union).Volume < 1e-6, "lid does not close"
    assert abs(sum(s.Volume for s in pieces.values()) - union.Volume) < 1e-6
    return tuple((tag, pieces[tag]) for tag in P.SKIRT_PANELS)


@functools.lru_cache(maxsize=None)
def lid_keys():
    """Each key across a lid seam (ADR-0023), as (tab plate, pocket plate,
    the coordinate index across the seam, its station, the side the pocket
    plate lies on, the key's centre along the seam). LID_KEYS at the thirds
    of every run two plates share, if it is long enough for them."""
    pieces = dict(_plates())
    out = []
    # two seams share each cut plane, one at either end of a flat face
    for axis, at in sorted(set((a, s) for a, s, _walk in P.SKIRT_SEAMS)):
        k = 0 if axis == "X" else 1
        for t in D.LID_KEY_TABS:
            for q in P.SKIRT_PANELS:
                if q in D.LID_KEY_TABS:
                    continue
                for lo, hi, side in _shared(pieces[t], pieces[q], k, at):
                    if hi - lo < (P.LID_KEYS + 1) * P.LID_KEY_HEAD:
                        continue
                    for i in range(1, P.LID_KEYS + 1):
                        c = lo + i * (hi - lo) / (P.LID_KEYS + 1)
                        out.append((t, q, k, at, side, round(c, 1)))
    return tuple(out)


def _shared(a, b, k, at):
    """The runs of the plane `at` on axis k where plates a and b meet, as
    (low, high, the side b lies on) along the other axis."""
    def lo(box, i):
        return (box.XMin, box.YMin)[i]

    def hi(box, i):
        return (box.XMax, box.YMax)[i]

    def on(s):
        return [f for f in s.Faces if abs(lo(f.BoundBox, k) - at) < 1e-6
                and abs(hi(f.BoundBox, k) - at) < 1e-6]
    j = 1 - k
    out = []
    for fa in on(a):
        for fb in on(b):
            common = fa.common(fb)
            if common.Area < 1e-6:
                continue
            box = common.BoundBox
            probe = [box.Center.x, box.Center.y, box.Center.z]
            probe[k] += 0.5
            side = 1 if b.isInside(Vector(*probe), 1e-6, True) else -1
            out.append((lo(box, j), hi(box, j), side))
    return out


def _dovetail(k, at, side, c, grow, z0, z1):
    """A key's outline across the seam `at` on axis k, from the seam line
    toward `side`: LID_KEY_NECK wide on the line, LID_KEY_HEAD wide
    LID_KEY_REACH beyond it, and running a millimetre back so it fuses to its
    own plate. `grow` enlarges it all round; it stands from z0 to z1."""
    n, h, r = P.LID_KEY_NECK / 2.0, P.LID_KEY_HEAD / 2.0, P.LID_KEY_REACH
    local = [(-1.0, -n), (0.0, -n), (r, -h), (r, h), (0.0, n), (-1.0, n)]
    pts = []
    for a, b in local + local[:1]:
        p = [0.0, 0.0, z0]
        p[k] = at + side * a
        p[1 - k] = c + b
        pts.append(Vector(*p))
    face = Part.Face(Part.makePolygon(pts))
    if grow:
        face = face.makeOffset2D(grow, join=2)
    return face.extrude(Vector(0, 0, z1 - z0))


def lid(keys=True, holes=True):
    """The eight lid plates, proud on the skirt's top edge, with each lid
    bolt's and each LiDAR adapter bolt's sleeve pocket cut unless `holes` is
    False, and, unless `keys` is
    False, the keys across their seams: a tab on one plate in the lower
    LID_KEY_T, and a pocket a printed fit larger all round in the other,
    under its skin. Returns (parts, the plates' union)."""
    pieces = dict(_plates())
    if keys:
        fit = D.PETG_FIT_MM
        for t, q, k, at, side, c in lid_keys():
            pieces[t] = pieces[t].fuse(_dovetail(
                k, at, side, c, 0.0, P.LID_Z0, P.LID_Z0 + P.LID_KEY_T))
            pieces[q] = pieces[q].cut(_dovetail(
                k, at, side, c, fit, P.LID_Z0 - 1.0,
                P.LID_Z0 + P.LID_KEY_T + fit))
    for tag, x, y in (lid_bolts() if holes else ()):
        pieces[tag] = pieces[tag].cut(Part.makeCylinder(
            _sleeve_pocket(P.LID_BOLT_M) / 2.0, P.LID_T + 2.0,
            Vector(x, y, P.LID_Z0 - 1.0)))
    # the LiDAR adapter's bolts, down through BaseLid_F into the pedestal
    for dx, dy in (P.LIDAR_BOLTS if holes else ()):
        pieces["F"] = pieces["F"].cut(Part.makeCylinder(
            _sleeve_pocket(P.LIDAR_BOLT_M) / 2.0, P.LID_T + 2.0,
            Vector(P.LIDAR_X + dx, dy, P.LID_Z0 - 1.0)))
    parts = []
    for tag in P.SKIRT_PANELS:
        piece = pieces[tag].removeSplitter()
        assert piece.isValid() and len(piece.Solids) == 1, "invalid lid " + tag
        parts.append(("BaseLid_%s" % tag, piece, 0.0))
    union = parts[0][1]
    for _name, piece, _kg in parts[1:]:
        union = union.fuse(piece)
    # a tab sits in its pocket, touching nothing
    assert abs(sum(s.Volume for _n, s, _k in parts) - union.Volume) < 1e-6
    return parts, union


def _normal(x, y):
    """The skirt outline's outward normal at a point inboard of it."""
    cx = min(max(x, P.BASE_XR + P.SKIRT_R), P.BASE_XF - P.SKIRT_R)
    cy = min(max(y, -(P.BASE_Y - P.SKIRT_R)), P.BASE_Y - P.SKIRT_R)
    return Vector(x - cx, y - cy, 0).normalize()


def nut_turn(x, y):
    """The turn about Z, in degrees, that sets a hex drawn with a corner at
    30 degrees square in the slot of the lid bolt at (x, y)."""
    n = _normal(x, y)
    return math.degrees(math.atan2(-n.y, -n.x)) - 30.0


# A lid nut's block, in from the skirt's outer face: from half a millimetre
# into the wall to LID_NUT_SHORT short of the seat's edge.
BLOCK_U = (P.SKIRT_T - 0.5, P.SKIRT_LAND - P.LID_NUT_SHORT)


def nut_block_bottom():
    """The lowest Z of a lid nut's block, where its slope meets the wall."""
    m = P.ISO_METRIC[P.LID_BOLT_M]
    floor = (P.SKIRT_Z1 - P.SKIRT_SEAT_T - P.SKIRT_WASHER_T - m["nut_m"]
             - 2 * D.PETG_FIT_MM - P.LID_NUT_FLOOR)
    return floor - (BLOCK_U[1] - BLOCK_U[0])


def _nut_block(x, y):
    """The block under the seat that holds the nut of the lid bolt at
    (x, y), from the wall to just short of the seat's edge along the
    outline's inward normal, and what is cut from the panel for that bolt:
    shapes.nut_block()'s. Returns (block, cut)."""
    n = _normal(x, y)
    d = P.SKIRT_T + P.SKIRT_SEAT / 2.0          # the bolt, in from the face
    return nut_block(Vector(x, y, 0) + n * d, -n, BLOCK_U[0], BLOCK_U[1], d,
                     P.SKIRT_Z1 - P.SKIRT_SEAT_T, P.SKIRT_SEAT_T,
                     P.LID_BOLT_M)


def _sleeve_pocket(size):
    """The printed pocket's diameter for a bolt's sleeve (ADR-0015)."""
    return (P.SLEEVE_OD_OVER_D * P.ISO_METRIC[size]["d"]
            + 2 * P.SLEEVE_FIT)
