"""BaseSkirt and the mast cover are bigger than the bed. How few pieces, where?

Two printed parts are bigger than the owner's Bambu Lab P2S, a 256 mm cube
(ADR-0028), and they are bigger in different ways. The skirt is twice the
bed ACROSS - a flat problem. The mast cover is LONG, taller than the
machine standing and longer than the bed's diagonal lying down, so a joint is
not a choice there, it is arithmetic.

The skirt is cut on params.SKIRT_SEAMS: each corner and each flat face is a
panel, the front corners cut at their tangent points and each rear corner
an L, its short arc and a length of each face beside it (ADR-0028, amended
at v3.4). This checks that split against the bed and against the review's
rules for the ToF and side windows.

WHAT THIS STUDY SETTLES AND WHAT IT DOES NOT. It settles how few pieces each
part needs, which joint positions are available once the features that forbid
one are taken out, and what a joint weighs. It does NOT design the joint. A
lap, a flange, a tongue, bonded or screwed - none of that is decided, and the
mass here is for the material a lap adds, not for a drawing anybody can make.

THE JOINT IS NOT ALWAYS A LOAD PATH. The mast cover hangs off the COLUMN,
as the tower did: a shell bridged across the LiDAR waist would need ribs
through the scan slot. Each segment is its own sleeve over the tube with a
gap to the next, so a seam carries nothing - but then each segment has to be
fixed to the column by itself, and nothing is drawn. The skirt has no such
escape - it stands on deck 1 and nothing else reaches it.

Standalone: imports no CAD. Reads out/v3/print-geometry.json for the masses
the layout build computed, and params.py for the geometry.
"""

import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P
import part_mass

BED = part_mass.BED             # the owner's P2S

# A joint needs land on both sides to bond or bolt to. 15 mm is the smallest
# that takes an M3 with an edge distance, and it is ASSUMED - no joint is
# designed and nothing has been tested.
LAP = 15.0
JOINT_CLEAR = 20.0              # a joint stays this far off any feature

# PETG in-plane against across the layers, from mast-foot-fixing.py.
PETG_INPLANE, PETG_INTERLAYER = 45.0, 25.0


def load():
    with io.open(paths.PRINT_GEOMETRY, encoding="utf-8") as f:
        return json.load(f)["parts"]


def lid_bolt_count():
    """How many lid bolts the build drew, from its joint records."""
    with io.open(paths.PRINT_GEOMETRY, encoding="utf-8") as f:
        joints = json.load(f)["joints"]
    return sum(len(j["at"]) for j in joints if j["name"] == "LidBolt")


# ------------------------------------------------------------- the bed

def fits(w, l, h, yaw_steps=181):
    """Does a w x l footprint, h tall, stand on the bed at some yaw?"""
    if h > BED[2]:
        return False, None
    best = None
    for k in range(yaw_steps):
        th = math.radians(k * 90.0 / (yaw_steps - 1))
        c, s = abs(math.cos(th)), abs(math.sin(th))
        x, y = w * c + l * s, w * s + l * c
        if x <= BED[0] and y <= BED[1]:
            spare = min(BED[0] - x, BED[1] - y)
            if best is None or spare > best[0]:
                best = (spare, th)
    return (True, best) if best else (False, None)


# --------------------------------------------------------- the skirt outline

def outline(n=2880):
    """The skirt's centre-line as points, and the arc length to each.

    A rounded rectangle walked at constant step. The centre line rather than
    the outer face because that is what a joint is measured along.

    It also returns where each leg STARTS, where each arc's midpoint is and
    where each of params.SKIRT_SEAMS falls, because it is the only thing that
    knows the order the legs come in. A second helper re-derived that order
    until 2026-09-18 and got it wrong twice over: it started half a straight
    earlier than this walk does, and it took each arc's midpoint half an arc
    BEFORE the arc instead of inside it. The four "corner" joints it produced
    sat in the middle of the straight runs, within 17 mm of the four equal
    ones - which is exactly why the two looked as though they agreed.
    """
    xr, xf = P.BASE_XR + P.SKIRT_T / 2, P.BASE_XF - P.SKIRT_T / 2
    hy = P.BASE_Y - P.SKIRT_T / 2
    fl, bl, br, fr = P.corners(P.SKIRT_T / 2)
    straight_x = fl[0] - bl[0]
    front_y, rear_y = fl[1] - fr[1], bl[1] - br[1]
    quarter_f, quarter_r = math.pi * fl[2] / 2, math.pi * bl[2] / 2
    # Each radius's quarters paired first, so equal radii sum as four quarters.
    total = 2 * straight_x + front_y + rear_y + 2 * (quarter_f + quarter_r)

    # Each leg: ("line", from, to) or ("arc", its corner, start angle).
    legs = [("line", (xf, fr[1]), (xf, fl[1]), front_y),
            ("arc", fl, 0.0, quarter_f),
            ("line", (fl[0], hy), (bl[0], hy), straight_x),
            ("arc", bl, math.pi / 2, quarter_r),
            ("line", (xr, bl[1]), (xr, br[1]), rear_y),
            ("arc", br, math.pi, quarter_r),
            ("line", (br[0], -hy), (fr[0], -hy), straight_x),
            ("arc", fr, -math.pi / 2, quarter_f)]

    pts, s_at, s = [], [], 0.0
    tangents, corners = [], []
    for leg in legs:
        kind, a, b, length = leg
        steps = max(2, int(round(n * length / total)))
        for i in range(steps):
            t = i / float(steps)
            if kind == "line":
                pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            else:
                ang = b + (math.pi / 2) * t
                pts.append((a[0] + a[2] * math.cos(ang),
                            a[1] + a[2] * math.sin(ang)))
            s_at.append(s + length * t)
        if kind == "arc":
            corners.append(s + length / 2)
        tangents.append(s)              # where this leg STARTS
        s += length

    # Each corner's two seams stand on the flats either side of its arc, its
    # step off the tangent points, so a stepped corner panel is an L. Corner
    # k is leg 2k + 1, and seam 7 is taken off leg 0's start, not the walk's
    # end, so that it reads 0 rather than the whole perimeter.
    seams = []
    for k, step in enumerate((P.SEAM_STEP_F, P.SEAM_STEP_R,
                              P.SEAM_STEP_R, P.SEAM_STEP_F)):
        seams += [tangents[2 * k + 1] - step,
                  tangents[(2 * k + 2) % len(legs)] + step]
    return pts, s_at, total, tangents, corners, seams


def span_box(pts, i, j):
    """The plan bounding box of the outline between two indices."""
    n = len(pts)
    k, seg = i, []
    while True:
        seg.append(pts[k % n])
        if k % n == j % n:
            break
        k += 1
    xs = [p[0] for p in seg]
    ys = [p[1] for p in seg]
    # The outline is the centre line; the wall stands either side of it, so a
    # straight run is SKIRT_T deep rather than the zero a polyline would give.
    return (max(xs) - min(xs) + P.SKIRT_T, max(ys) - min(ys) + P.SKIRT_T)


def pieces_at(pts, s_at, cuts):
    """The plan box of each piece these cuts make, in the walk's order."""
    idx = sorted(min(range(len(s_at)), key=lambda i: abs(s_at[i] - c))
                 for c in cuts)
    return [span_box(pts, idx[k], idx[(k + 1) % len(idx)])
            for k in range(len(idx))]


def worst_fit(boxes, tall):
    """The box that fits the bed worst: (box, fits, spare). One that does not
    fit at all is worse than any that does, and the longer the worse; among
    those that fit, the least spare. Not simply the longest: an L-shaped
    corner piece can be shorter than a straight one and still leave less
    bed."""
    rank = []
    for b in boxes:
        ok, best = fits(b[0], b[1], tall)
        rank.append(((1, best[0]) if ok else (0, -max(b)), tuple(b), ok,
                     best[0] if ok else None))
    _key, box, ok, spare = min(rank)
    return box, ok, spare


def split_at(pts, s_at, total, cuts):
    """The plan footprint of the piece these cuts make that fits the bed
    worst."""
    return worst_fit(pieces_at(pts, s_at, cuts), P.SKIRT_Z1 - P.SKIRT_Z0)[0]


def normal(x, y):
    """The outline's outward normal at a point on the wall's centre line:
    radial on a corner's arc, square to a flat face elsewhere."""
    for (cx, cy, _r), sx in zip(P.corners(P.SKIRT_T / 2), (1, -1, -1, 1)):
        sy = 1 if cy > 0 else -1
        d = math.hypot(x - cx, y - cy)
        if (x - cx) * sx >= 0 and (y - cy) * sy >= 0 and d > 1e-9:
            return ((x - cx) / d, (y - cy) / d)
    return min(((P.BASE_XF - x, (1.0, 0.0)), (x - P.BASE_XR, (-1.0, 0.0)),
                (P.BASE_Y - y, (0.0, 1.0)), (P.BASE_Y + y, (0.0, -1.0))))[1]


def in_run(s, a, b):
    """Is arc length s on the run from a to b, which may wrap past 0?"""
    return a <= s <= b if a <= b else (s >= a or s <= b)


def held_piece(pts, s_at, total, s0, s1):
    """A panel's plan box, from its seam at arc length s0 to the next at s1:
    the wall and its foot's land across the whole run, and its spigot's nose
    SKIRT_LAP back past s0 into the panel before it. Measured on the shape,
    so a corner piece, whose land lies inside its own box, is not grown by
    it the way a straight one is."""
    a = (s0 - P.SKIRT_LAP) % total
    xs, ys = [], []
    for (x, y), s in zip(pts, s_at):
        if not in_run(s, a, s1):
            continue
        nx, ny = normal(x, y)
        for d in (P.SKIRT_T / 2, -(P.SKIRT_LAND - P.SKIRT_T / 2)):
            xs.append(x + nx * d)
            ys.append(y + ny * d)
    return (max(xs) - min(xs), max(ys) - min(ys))


def held_at(pts, s_at, total, cuts):
    """held_piece() for each panel these cuts make, in the walk's order."""
    cuts = sorted(c % total for c in cuts)
    return [held_piece(pts, s_at, total, cuts[k], cuts[(k + 1) % len(cuts)])
            for k in range(len(cuts))]


def tof_arcs(pts, s_at, total):
    """The arc-length window each ToF sensor occupies, as (name, s0, s1)."""
    out = []
    for name, tx, ty, _deg in P.TOF_RING:
        best = min(range(len(pts)),
                   key=lambda i: (pts[i][0] - tx) ** 2 + (pts[i][1] - ty) ** 2)
        half = P.TOF_WIN_W / 2 + JOINT_CLEAR
        out.append((name, (s_at[best] - half) % total,
                    (s_at[best] + half) % total))
    return out


def blocked(s, arcs, total):
    for name, a, b in arcs:
        if a <= b:
            if a <= s <= b:
                return name
        elif s >= a or s <= b:
            return name
    return None


def radii():
    """The outline's corner radii as the report names them: one R where the
    front and rear agree, both where they do not."""
    if P.CORNER_RF == P.CORNER_RR:
        return "R%.0f" % P.CORNER_RF
    return "R%.0f front, R%.0f rear" % (P.CORNER_RF, P.CORNER_RR)


def flange_volume(f, ft):
    """One inboard flange's material, in mm3, from params alone: `f` wide and
    `ft` thick, springing from the wall's inner face.

    Closed form rather than measured, so it can be separated from the spigots
    inside a total the model reports as one number per panel. There are TWO
    of these now - the foot and ADR-0009's lid seat - and until 2026-09-22
    this took no arguments and the seat's 0.100 kg was reported as spigot.
    """
    t = P.SKIRT_T
    return (P.outline_area(t) - P.outline_area(t + f)) * ft


def nut_blocks_volume(n):
    """The lid nuts' `n` blocks under the seat, in mm3, from params alone:
    each LID_NUT_BLOCK long, from the wall's inner face to LID_NUT_SHORT
    short of the seat's edge, its underside sloping 45 degrees up to its
    end. Gross - the slots, bores and the seat's sleeve pockets stay in the
    remainder."""
    m = P.ISO_METRIC[P.LID_BOLT_M]
    h = m["nut_m"] + D.PETG_FIT_MM + P.LID_NUT_FLOOR   # at the block's end
    d = P.SKIRT_LAND - P.LID_NUT_SHORT - P.SKIRT_T
    return n * P.LID_NUT_BLOCK * d * (h + h + d) / 2.0


# ------------------------------------------------------------------ report

def skirt_section(parts):
    panels = [parts["BaseSkirt_%s" % t] for t in P.SKIRT_PANELS]
    kg = sum(q["kg"] for q in panels)
    cm3 = sum(q["cm3"] for q in panels)
    tall = P.SKIRT_Z1 - P.SKIRT_Z0
    pts, s_at, total, tangents, corners, seams = outline()
    arcs = tof_arcs(pts, s_at, total)

    print("BASESKIRT - %.0f mm across a %.0f mm bed, built in %d panels"
          % (P.BASE_XF - P.BASE_XR, BED[0], len(P.SKIRT_PANELS)))
    print("-" * 74)
    print("  a wall only, %.0f mm tall, %.1f mm thick, %.3f kg over %.0f cm3"
          % (tall, P.SKIRT_T, kg, cm3))
    print("  outline %.0f x %.0f at %s, centre-line perimeter %.0f mm"
          % (P.BASE_XF - P.BASE_XR, 2 * P.BASE_Y, radii(), total))
    print("  height is not the problem: %.0f mm stands up in a %.0f mm machine."
          % (tall, BED[2]))
    print("")
    print("  HOW FEW PIECES? Equal arcs, each piece measured in plan: the wall")
    print("  alone, and with the foot's %.0f mm land and a seam's %.0f mm lap"
          % (P.SKIRT_LAND, P.SKIRT_LAP))
    print("  added to its box, which a panel carries. Each row names the piece")
    print("  that fits the bed worst.")
    print("    %-7s %-9s %-19s %-20s %s" % ("pieces", "arc each",
                                            "worst footprint", "the wall",
                                            "with land and lap"))
    chosen = bare = None
    for n in range(2, 9):
        idx = [int(round(len(pts) * i / float(n))) for i in range(n + 1)]
        boxes = [span_box(pts, idx[i], idx[i + 1]) for i in range(n)]
        worst, ok, spare = worst_fit(boxes, tall)
        _box, held, held_spare = worst_fit(
            held_at(pts, s_at, total, [s_at[i] for i in idx[:-1]]), tall)
        print("    %-7d %-9.0f %-19s %-20s %s"
              % (n, total / n, "%.0f x %.0f" % worst,
                 "fits, %.0f mm spare" % spare if ok else "NO",
                 "fits, %.0f mm spare" % held_spare if held else "NO"))
        if ok and bare is None:
            bare = n
        if held and chosen is None:
            chosen, equal_spare = n, held_spare
    print("")
    if chosen is None:
        print("  ! no equal split up to 8 fits. The outline is not the whole")
        print("    story - an L-shaped piece spans more box than it uses.")
        return
    print("  -> %d equal pieces is the fewest the wall allows, and %d once"
          % (bare, chosen))
    print("     it carries its land and lap.")

    print("")
    print("  AND THE SPLITS THE SHAPE ITSELF SUGGESTS. A seam is easier to")
    print("  forgive where the outline already turns.")
    # Every other tangent: each panel is one flat face plus one corner. All
    # eight tangents: each corner's arc and each flat face is a panel. As
    # drawn: params.SKIRT_SEAMS, the same cut with any corner's seams stepped
    # along the flats beside it, which makes that corner panel an L.
    alt = tangents[1::2]
    stepped = (("front", P.SEAM_STEP_F, P.CORNER_RF),
               ("rear", P.SEAM_STEP_R, P.CORNER_RR))
    splits = [("at the 4 corner centres", corners),
              ("at 4 alternate tangents", alt),
              ("at the 8 tangent points", tangents)]
    if any(step for _n, step, _r in stepped):
        splits.append(("as drawn, SKIRT_SEAMS", seams))
    spare = {}
    print("    %-24s %-7s %-12s %-20s %s" % ("where", "pieces", "worst wall",
                                            "the wall", "with land and lap"))
    for label, cuts in splits:
        worst, ok, sp = worst_fit(pieces_at(pts, s_at, cuts), tall)
        _box, held, held_sp = worst_fit(held_at(pts, s_at, total, cuts), tall)
        if held:
            spare[label] = held_sp
        print("    %-24s %-7d %-12s %-20s %s"
              % (label, len(cuts), "%.0f x %.0f" % worst,
                 "fits, %.0f mm spare" % sp if ok else "NO",
                 "fits, %.0f mm spare" % held_sp if held else "NO"))
    for name, step, r in stepped:
        if step:
            print("  the %s corners' seams stand %.0f mm along the flats from"
                  % (name, step))
            print("    their tangent points, so each %s corner panel is an L:"
                  % name)
            print("    its R%.0f arc and %.0f mm of each face beside it."
                  % (r, step))
        else:
            print("  the %s corners are cut at their tangent points, each its"
                  % name)
            print("    R%.0f arc alone." % r)

    print("")
    print("  WHERE A JOINT MAY NOT GO. %d ToF windows, %.0f mm wide, and a"
          % (len(P.TOF_RING), P.TOF_WIN_W))
    print("  joint keeps %.0f mm clear of one." % JOINT_CLEAR)
    for name, a, b in arcs:
        print("    ToF %-3s blocks arc length %6.0f .. %6.0f of %.0f"
              % (name, a, b, total))
    clash = []
    for i in range(chosen):
        s = total * i / float(chosen)
        hit = blocked(s, arcs, total)
        if hit:
            clash.append((i, s, hit))
    if clash:
        print("    ! at %d equal pieces, %d joint(s) land on a sensor:"
              % (chosen, len(clash)))
        for i, s, hit in clash:
            print("      joint %d at arc %.0f is inside ToF %s's window"
                  % (i, s, hit))
        print("    so the joints cannot be evenly spaced. Sweeping the whole")
        print("    set round until every joint is clear:")
        step = total / 2880.0
        offset = None
        for k in range(2880):
            off = k * step
            if all(blocked((total * i / float(chosen) + off) % total, arcs,
                           total) is None for i in range(chosen)):
                offset = off
                break
        if offset is None:
            print("      none. %d equal pieces cannot clear %d windows;"
                  % (chosen, len(P.TOF_RING)))
            print("      the pieces have to be unequal.")
        else:
            print("      rotate the set by %.0f mm of arc and all %d clear."
                  % (offset, chosen))
    else:
        print("    at %d equal pieces every joint is already clear."
              % chosen)

    for label, cuts in splits:
        clash = [s for s in cuts if blocked(s, arcs, total)]
        print("    %s, %s"
              % (label, "every joint is clear too." if not clash
                 else "%d joint(s) land on a sensor." % len(clash)))
    print("")
    print("  WHERE THE DRAWN JOINTS LAND. Each panel is a corner or a flat")
    print("  face, and every seam stands on a flat, square to it, at or beside")
    print("  a tangent point.")
    # This study finds the seams by WALKING the outline; params.SKIRT_SEAMS
    # states them as planes and the layout build cuts on those. They have to
    # be the same lines, or this is describing a robot nothing builds.
    assert len(P.SKIRT_SEAMS) == len(seams)
    disagree = 0
    at_xy = []
    for i, s in enumerate(seams):
        j = min(range(len(s_at)), key=lambda k: abs(s_at[k] - s))
        x, y = pts[j]
        at_xy.append((x, y))
        axis, at, _walk = P.SKIRT_SEAMS[i]
        off = abs((x if axis == "X" else y) - at)
        disagree += off > 1.0
        print("    joint %d at arc %-6.0f X %+7.1f Y %+7.1f   cut plane %s "
              "%+6.0f  %s"
              % (i, s, x, y, axis, at, "ok" if off <= 1.0 else "DISAGREES"))
    print("    the walk and params.SKIRT_SEAMS %s"
          % ("agree on all %d." % len(seams) if not disagree
             else "DISAGREE on %d of the %d." % (disagree, len(seams))))

    review_rules(pts, s_at, total, tangents, seams, at_xy)

    # Which panel a sensor belongs to - which is what has to come off to
    # reach one.
    own = dict((t, []) for t in P.SKIRT_PANELS)
    for name, tx, ty, _deg in P.TOF_RING:
        k = min(range(len(pts)),
                key=lambda i: (pts[i][0] - tx) ** 2 + (pts[i][1] - ty) ** 2)
        for i in range(len(seams)):
            a, b = seams[i], seams[(i + 1) % len(seams)]
            hit = (a <= s_at[k] < b) if a < b else (s_at[k] >= a or s_at[k] < b)
            if hit:
                own[P.SKIRT_PANELS[i]].append(name)
                break

    print("")
    print("  THE %d PANELS, as modelled. Each is a corner or a flat face, and"
          % len(P.SKIRT_PANELS))
    print("  each carries its spigot at the seam it STARTS at, its nose")
    print("  reaching %.0f mm into the panel before it." % P.SKIRT_LAP)
    print("    %-14s %-18s %8s  %-24s %s"
          % ("part", "box", "kg", "on the bed", "carries"))
    misfit, least = 0, None
    # Each built panel's plan box against the one the walk predicts from
    # its two seams, its land and its spigot's nose: a CAD that has not
    # caught up with params.SKIRT_SEAMS shows here.
    predicted = [held_piece(pts, s_at, total, seams[i],
                            seams[(i + 1) % len(seams)])
                 for i in range(len(seams))]
    off = []
    for tag, q, want in zip(P.SKIRT_PANELS, panels, predicted):
        b = q["bbox"]
        ok, _best = fits(b[0], b[1], b[2])
        misfit += not ok
        if ok and (least is None or _best[0] < least[0]):
            least = (_best[0], tag)
        # 2 mm: the walk's step, and a nose the build cuts square to its
        # seam where this walks it round an arc
        if any(abs(u - v) > 2.0 for u, v in zip(b[:2], want)):
            off.append((tag, b, want))
        print("    %-14s %-18s %8.3f  %-24s %s"
              % ("BaseSkirt_" + tag, " x ".join("%.0f" % v for v in b), q["kg"],
                 ("fits, %.0f mm spare" % _best[0]) if ok
                 else "DOES NOT FIT",
                 ", ".join("ToF " + n for n in own[tag]) or "no sensor"))
    if off:
        print("    !! %d built panel(s) are not the split params.SKIRT_SEAMS"
              % len(off))
        print("       makes, so the model is not current:")
        for tag, b, want in off:
            print("       BaseSkirt_%-3s built %.0f x %.0f, the seams make %.0f x %.0f"
                  % (tag, b[0], b[1], want[0], want[1]))
    else:
        print("    each built panel's plan is the one its seams, land and nose")
        print("    make, within 2 mm.")
    print("    %s, and each is ONE solid: %s."
          % ("every panel fits the bed" if not misfit
             else "%d panel(s) DO NOT FIT the bed" % misfit,
             ", ".join("%s %d" % (t, q.get("solids", 1))
                       for t, q in zip(P.SKIRT_PANELS, panels))))
    print("    A spigot offset clear of its own panel would float, which is")
    print("    what the old tower's did until it was given a root that springs")
    print("    from the wall's own inner face.")

    print("")
    print("  HOW A PANEL IS HELD DOWN, which the mast cover never has to")
    print("  answer: it hangs off the COLUMN. Nothing reaches the skirt - it")
    print("  stands on deck 1 and on nothing else, and")
    print("  a %.0f mm wall on a deck edge is a line, not a land. So each"
          % P.SKIRT_T)
    print("  panel turns a %.0f mm flange inboard at its foot, Z %.0f..%.0f,"
          % (P.SKIRT_FLANGE, P.SKIRT_Z0, P.SKIRT_Z0 + P.SKIRT_FLANGE_T))
    print("  and is screwed down through that. A panel prints STANDING, so")
    print("  the flange lies flat in the first layers - no overhang - and an")
    print("  %.0f mm foot under a %.0f mm wall is the bed adhesion that wall"
          % (P.SKIRT_T + P.SKIRT_FLANGE, tall))
    print("  wants anyway. The spigots start above it so two flanges can butt.")
    print("  it is bolted down by %s through 6061 sleeves in the flange, into"
          % P.SKIRT_BOLT_M)
    print("  deck 1's own thread (skirt-fixing.py).")
    print("  ! the flange takes %.0f mm off deck 1's usable floor all the way"
          % P.SKIRT_FLANGE)
    print("    round. The layout build reports what that fouls, and the two")
    print("    packing studies clear it now instead of clearing the wall.")
    print("")
    print("  AND HOW MUCH OF THAT FOOT HAS DECK UNDER IT. Deck 1 is cut back")
    print("  to Y %.0f at the wheel wells, X %.0f..%.0f either side of the"
          % (P.WELL_Y, P.AXLE_X - P.WELL_X, P.AXLE_X + P.WELL_X))
    print("  drive axle, while the skirt stays out at the outline, so the ring")
    print("  the flange stands on is NOT closed. The layout build measures each")
    print("  panel's foot against the deck:")
    crossing = []
    for tag, q in zip(P.SKIRT_PANELS, panels):
        pc = q.get("foot_on_deck")
        if pc is None:
            continue
        if pc <= 95:
            crossing.append((pc, tag))
        print("    BaseSkirt_%-3s %5.1f%% of its foot is on deck 1%s"
              % (tag, pc, "" if pc > 95 else "   <-- over a wheel well"))
    if crossing:
        pc, tag = min(crossing)
        print("  ! %s cross%s a wheel well: where a foot runs over one,"
              % (", ".join("BaseSkirt_%s" % t for _p, t in sorted(
                  crossing, key=lambda c: P.SKIRT_PANELS.index(c[1]))),
                 "es" if len(crossing) == 1 else ""))
        print("    there is nothing under it to screw into. BaseSkirt_%s is the"
              % tag)
        print("    worst at %.1f%%, so %.0f%% of its foot has air under it."
              % (pc, 100 - pc))
        print("    The one-piece skirt had the same gap. ADR-0020 answers it:")
        print("    the lid ties every panel's top edge, and the run hangs from")
        print("    it. ADR-0032 keeps it so: the rear guard fills under the")
        print("    foot over each well, %.1f mm below the flange, so in"
              % P.REAR_GUARD_LEDGE_GAP)
        print("    normal use the foot still stands on the keyed lid, not on")
        print("    the guard. v3.9's skirt FEA checks the run, and the guard")
        print("    grows a rail under the foot if it fails. Each of these")
        print("    panels stands on its foot bolts behind the well")
        print("    (skirt-loads.py).")

    # The one-piece skirt it replaced, at today's wall height: the bare ring,
    # cut for the six-sensor ring it was drawn with. Computed, so it follows
    # the wall - it was a typed 0.763 kg, true only while the wall was 112 mm.
    was_windows = 6
    t = P.SKIRT_T
    ring = P.outline_area() - P.outline_area(t)
    was = ((ring * (P.SKIRT_Z1 - P.SKIRT_Z0)
            - was_windows * P.TOF_WIN_W * P.TOF_WIN_H * t)
           / 1000.0 * part_mass.PETG / 1000.0)
    flange_kg = (flange_volume(P.SKIRT_FLANGE, P.SKIRT_FLANGE_T)
                 / 1000.0 * part_mass.PETG / 1000.0)
    seat_kg = (flange_volume(P.SKIRT_SEAT, P.SKIRT_SEAT_T)
               / 1000.0 * part_mass.PETG / 1000.0)
    n_blocks = lid_bolt_count()
    block_kg = nut_blocks_volume(n_blocks) / 1000.0 * part_mass.PETG / 1000.0
    # Wall that windows no longer cut is not spigot, though a remainder
    # would call it that.
    wall_kg = ((was_windows - len(P.TOF_RING)) * P.TOF_WIN_W * P.TOF_WIN_H
               * P.SKIRT_T / 1000.0 * part_mass.PETG / 1000.0)
    print("")
    print("  WHAT IT COST, measured rather than estimated:")
    print("    one piece %.3f kg -> %d panels %.3f kg, +%.3f kg, %.0f%%."
          % (was, len(panels), kg, kg - was, 100 * (kg - was) / was))
    print("    of that the foot flange is %.3f kg, the lid seat %.3f, the %d"
          % (flange_kg, seat_kg, n_blocks))
    print("    lid nuts' blocks under it %.3f, the wall %d fewer ToF windows"
          % (block_kg, was_windows - len(P.TOF_RING)))
    print("    leave %.3f, and the %d spigots, less the lid bolts' holes, "
          "%.3f." % (wall_kg, len(panels), kg - was - flange_kg - seat_kg
                     - block_kg - wall_kg))
    print("    it sits at Z %.0f, BELOW the CG, so it lowers it. By how much"
          % panels[0]["z"])
    print("    is in the baseline; this study does not compute it.")
    print("")
    drawn = splits[-1][0]
    print("  SO: %d panels on params.SKIRT_SEAMS, and that is what is built."
          % len(P.SKIRT_PANELS))
    print("  No way of cutting four fits this bed%s."
          % ("" if "at the 8 tangent points" in spare
             else ", and nor does the cut at\n  the 8 tangent points alone"))
    print("  %d equal pieces is the fewest that carry their land and lap, but"
          % chosen)
    print("  their seams fall wherever the division puts them. The drawn seams")
    print("  stand at or beside the tangent points, on lines the shape already")
    print("  has, and their panels, land and lap included, leave %.0f mm of"
          % spare[drawn])
    print("  bed on the walk, against %d equal pieces' %.0f%s."
          % (chosen, equal_spare,
             "; as built, %.0f at the\n  least, BaseSkirt_%s" % least
             if least else ""))


def review_rules(pts, s_at, total, tangents, seams, at_xy):
    """The drawn seams against the review's two rules: every joint on a face
    with a ToF window JOINT_CLEAR clear of it, and the front half of each
    side face free of seams and laps, for a side window. A joint is its seam
    and the SKIRT_LAP of spigot either side of it, behind the wall: the
    root on its own panel's side and the nose on the other."""
    print("")
    print("  THE REVIEW'S RULES FOR THE DRAWN SEAMS. A joint is its seam and")
    print("  the %.0f mm of spigot either side of it, behind the wall."
          % P.SKIRT_LAP)
    need = P.TOF_WIN_W / 2.0 + JOINT_CLEAR
    ends = list(tangents[1:]) + [total]
    for name, tx, ty, _deg in P.TOF_RING:
        k = min(range(len(pts)),
                key=lambda i: (pts[i][0] - tx) ** 2 + (pts[i][1] - ty) ** 2)
        s = s_at[k]
        leg = max(i for i, t in enumerate(tangents) if t <= s)
        near = sorted(abs(c - s) for c in seams
                      if tangents[leg] - 1e-6 <= c <= ends[leg] + 1e-6)
        if not near:
            print("    ToF %s: no joint on its face." % name)
            continue
        lap = near[0] - P.SKIRT_LAP
        print("    ToF %s: its face's joints stand %s mm from the window's"
              % (name, " and ".join("%.0f" % d for d in near)))
        print("      centre, their laps from %.0f; the rule asks %.0f, half the"
              % (lap, need))
        print("      window and %.0f clear: %s"
              % (JOINT_CLEAR, "ok" if lap >= need - 1e-6 else "FAILS"))

    x_back, x_front = P.BASE_XR + P.CORNER_RR, P.BASE_XF - P.CORNER_RF
    x_mid = (x_back + x_front) / 2.0
    bands = []
    for side, sy in (("left", 1), ("right", -1)):
        xs = sorted(x for (x, y), (axis, _at, _w) in zip(at_xy, P.SKIRT_SEAMS)
                    if axis == "X" and y * sy > 0)
        inside = [x for x in xs if x_mid + 0.5 < x < x_front - 0.5]
        # what of the front half the laps leave clear, as intervals
        clear = [(x_mid, x_front)]
        for x in xs:
            lo, hi = x - P.SKIRT_LAP, x + P.SKIRT_LAP
            clear = [piece for a, b in clear
                     for piece in ((a, min(b, lo)), (max(a, hi), b))
                     if piece[1] - piece[0] > 1e-6]
        laps = (x_front - x_mid) - sum(b - a for a, b in clear)
        best = max(clear, key=lambda c: c[1] - c[0]) if clear else (0.0, 0.0)
        bands.append(best)
        print("    the %s face: its flat X %.0f..%.0f, %.0f mm, its front half"
              % (side, x_back, x_front, x_front - x_back))
        print("      X %.0f..%.0f; seams at X %s. %s"
              % (x_mid, x_front, ", ".join("%.0f" % x for x in xs),
                 "No seam inside the half." if not inside
                 else "%d seam(s) INSIDE the half - FAILS." % len(inside)))
        if laps > 1e-6:
            print("      ! laps take %.0f mm of it, so X %.0f..%.0f, %.0f mm, is"
                  % (laps, best[0], best[1], best[1] - best[0]))
            print("        clear of seams and laps: the seam at its front end,")
            print("        the tangent point, laps back into it.")
        else:
            print("      the whole half is clear of seams and laps.")

    # The band params.py keeps for a side window, against what is clear here.
    (w0, w1) = P.SIDE_WIN_X
    held = all(a <= w0 + 1e-6 and w1 <= b + 1e-6 for a, b in bands)
    print("    params.SIDE_WIN_X keeps X %.0f..%.0f, %.0f mm of each side face,"
          % (w0, w1, w1 - w0))
    print("      for a side window (ADR-0031): %s."
          % ("inside the clear band on both faces" if held
             else "NOT clear of seams and laps - FAILS"))
    print("      The build asserts the wall there is one panel's plain wall,")
    print("      no seam, lap, spigot, nut block or fixing, and reserves the")
    print("      room behind it, Res_SideWindow_L and _R.")


def cover_section(parts):
    """The mast cover as built: how many pieces, and what sits near a seam."""
    n = P.MAST_COVER_N
    covers = [parts["MastCover_%d" % (i + 1)] for i in range(n)]
    channels = [parts["MastChannel_%d" % (i + 1)] for i in range(n)]
    col_z1 = P.HEAD_Z - P.COL_TOP_GAP
    tall = col_z1 - P.MAST_COVER_Z0
    diag = math.hypot(BED[0], BED[1])
    seg = (tall - (n - 1) * P.MAST_COVER_SEAM) / n
    seams = [P.MAST_COVER_Z0 + (i + 1) * seg + i * P.MAST_COVER_SEAM
             for i in range(n - 1)]

    print("")
    print("MAST COVER - %.1f mm of cover in a %.0f mm machine, built as %d"
          % (tall, BED[2], n))
    print("-" * 74)
    print("  a %.0f mm square tube, %.1f mm wall, round the %.0f mm column from"
          % (P.MAST_COVER_W, P.MAST_COVER_T, P.COL_SIDE))
    print("  Z %.0f, the top of the LiDAR band, to the column top at Z %.1f."
          % (P.MAST_COVER_Z0, col_z1))
    print("  standing it is taller than the machine, and lying down it is")
    print("  longer than the bed's %.0f mm diagonal, so %d pieces is the least."
          % (diag, math.ceil(tall / BED[2])))
    print("  04B draws %d - three short removable segments - and each carries"
          % n)
    print("  its own length of the rear cable channel, cut at the same seams:")
    print("")
    print("    %-14s %-18s %8s %s" % ("part", "box", "kg", "on the bed"))
    for kind, group in (("MastCover", covers), ("MastChannel", channels)):
        for i, q in enumerate(group):
            b = q["bbox"]
            ok, best = fits(b[0], b[1], b[2])
            print("    %-14s %-18s %8.3f %s"
                  % ("%s_%d" % (kind, i + 1),
                     " x ".join("%.0f" % v for v in b), q["kg"],
                     "fits, %.0f mm spare" % best[0] if ok
                     else "DOES NOT FIT"))
    print("    %.0f pieces, %.3f kg in all."
          % (2 * n, sum(q["kg"] for q in covers + channels)))
    print("")

    cam0 = P.DEPTH_CAM_Z - P.D435_H / 2.0
    bolts = (col_z1 - P.FORK_PLUG_H + P.FORK_CROSS_END,
             col_z1 - P.FORK_CROSS_END)
    print("  WHERE THE SEAMS FALL: Z %s, %.0f mm gaps."
          % (" and ".join("%.1f" % z for z in seams), P.MAST_COVER_SEAM))
    print("    the D435 stands on the top segment's face at Z %.1f..%.1f,"
          % (cam0, cam0 + P.D435_H))
    print("    %.0f mm above the upper seam, so no seam reaches it."
          % (cam0 - seams[-1]))
    print("    the column plug's %d cross bolts, at Z %.1f and %.1f, are"
          % (P.FORK_CROSS_N, bolts[0], bolts[1]))
    print("    under the top segment: it and the two below it slide down")
    print("    onto deck 2 to reach them (ADR-0025).")
    print("")

    gap = (P.MAST_COVER_W - 2 * P.MAST_COVER_T - P.COL_SIDE) / 2.0
    print("  WHAT A SEAM CARRIES: nothing. Each segment is a sleeve %.1f mm"
          % gap)
    print("  clear of the tube all round, with a gap to the next, so each is")
    print("  fixed to the column by itself: two %s through its piece of the"
          % P.MAST_COVER_SCREW_M)
    print("  channel into rivnuts in the column (ADR-0025, shell-fixing.py).")


def orientation_section():
    print("")
    print("PRINT ORIENTATION, AND WHY THE SEAMS STAY GAPS")
    print("-" * 74)
    print("  PETG is %.0f MPa in plane and about %.0f across the layers."
          % (PETG_INPLANE, PETG_INTERLAYER))
    print("  A segment printed standing puts its layer lines AROUND the wall,")
    print("  so a hoop load is in plane and a load along the height crosses")
    print("  them. The cover's seams are horizontal, so a seam is a layer")
    print("  plane - the weakest direction of both parts. That is the case")
    print("  for hanging each segment on the column rather than on the one")
    print("  below it, and it is the only structural statement here that is")
    print("  not arithmetic. No load case has been run on the cover's fixing.")


def main():
    parts = load()
    print("SHELL SPLITTING - the printed parts bigger than the bed")
    print("Bed %.0f x %.0f x %.0f. Geometry from params.py, masses from "
          "print-geometry.json." % BED)
    print("")
    skirt_section(parts)
    cover_section(parts)
    orientation_section()
    print("")
    print("BOTH SPLITS ARE DRAWN, and the masses above are measured off")
    print("them rather than estimated. The skirt's feet are bolted to deck 1;")
    print("the skirt FEA priced v2's tangent split under the shove and has")
    print("not run on this one (v3.9). The cover's segments have no load case.")
    print("The %.0f mm lap and the %.0f mm sensor clearance remain assumptions."
          % (LAP, JOINT_CLEAR))


if __name__ == "__main__":
    main()
