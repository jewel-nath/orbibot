"""What the T-spine, the dropout plates and the tie bracket carry.

Run:  python chassis/studies/spine-loads.py    (plain python - no FreeCAD)

WHY THIS FILE EXISTS. Every figure here used to live inside build/build-spine.py,
which needs FreeCAD. checks/check-build-scripts.py can only READ a script it
cannot run, and check-doc-figures.py pairs a study with the document beside it -
build-spine.py had no document, and the numbers it owns were quoted in
studies/deck-load.md, which is paired with deck-load.py. So they were reachable
from neither side, and on 2026-09-19 all seven of the stress figures in that
document turned out to be a generation behind, computed at a design moment of
159.7 N.m rather than the 162.2 params.py has held since 2026-09-17. Every
MARGIN was unchanged, which is the only reason no decision moved.

None of this arithmetic ever needed FreeCAD: it is params.py from end to end.
build-spine.py, v1's, prints from its own frozen copy.

v3's drive axle stands 180 mm behind the mast's base plug (ADR-0030), on one
T-shaped 6061 plate (ADR-0031): a pad under the plug, a stem running back
from it, and a cross-bar on the axle that caps the dropouts. So the mast's
moment now travels along the stem before it reaches the wheels, and the stem
is the new member here. It is a HAND MODEL, its assumptions printed with it;
the chassis plan's v3.9 FEA sizes the plate.

EVERY HEADING. The straight cases below are params.py alone. The sweep after
them takes each contact's force at every heading, in the design case and
under the held shove, from deck-load.py's load cases, which read the
model's masses; it is what each member's margin is.

THE ONE THING THIS CANNOT DO ALONE is weigh the drawn tie bracket, a solid
notched round the axle's nut and drilled and spot-faced for its bolts. It
computes the nominal section, and quotes the build's weighing of the solid
beside it.
"""

import functools
import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import params as P
import vendor_specs as V

ALU = P.MATERIALS["6061-T6 aluminium"]
YIELD = ALU["yield_mpa"]
G = 9.81

# --------------------------------------------------- geometry, all from params
SPAN = 2 * (P.TRACK / 2.0 - P.BRK_OFF)          # dropout face to dropout face

# The axle's two flats react motor torque as a couple; they bear on the plate
# over the chord the flat cuts across the thread.
FLAT_CHORD = 2 * math.sqrt((P.AXLE_THREAD_D / 2) ** 2 - (P.AXLE_FLAT / 2) ** 2)
BEARING_AREA = FLAT_CHORD * P.BRK_T
F_PEAK = P.PEAK_TORQUE / (P.AXLE_FLAT / 1000.0)
F_CONT = P.CONT_TORQUE / (P.AXLE_FLAT / 1000.0)

# The tyre's centre plane stands BRK_ARM outboard of the plate's mid-plane,
# bending the plate out of its own plane. BRK_OFF, to the plate's face, is
# the axle's own lever.
M_CANT = P.WHEEL_LOAD * (P.BRK_ARM / 1000.0)    # N.m
Z_SEC = P.BRK_W * P.BRK_T ** 2 / 6.0            # mm3
I_SEC = P.BRK_W * P.BRK_T ** 3 / 12.0           # mm4
LEVER = P.SPINE_Z0 - P.AXLE_Z                   # axle up to the spine

F_TIE = M_CANT * 1000.0 / LEVER                 # each dropout top tips inboard

TIE_BOLT_Y = P.SPINE_BOLT_Y                     # the deck bolt the leg shares
TIE_LEVER = abs((P.TRACK / 2 - P.BRK_OFF - P.BRK_T) - TIE_BOLT_Y)
TIE_EDGE = P.TIE_LEG - TIE_LEVER                # that bolt to the leg's free edge
Z_TIE = P.TIE_LEN * P.TIE_T ** 2 / 6.0

# The upright leg is notched up from its foot round the axle's nut, as
# build/v3/drive.py's tie_bracket() cuts it: a half circle NUT_ROOM clear of
# the nut's corners, centred at the slot's top setting.
NUT_ROOM = P.TIE_NOTCH_ROOM
NOTCH_R = P.AXLE_NUT_S / math.sqrt(3.0) + NUT_ROOM
NOTCH_Z = P.AXLE_Z + P.SLOT_ADJUST / 2.0
assert NOTCH_Z < P.TIE_BOLT_Z < NOTCH_Z + NOTCH_R
# Each plate bolt to the notch's arch, its nearest edge, and the leg's
# section along X through both bolts, net of their holes and the notch.
NOTCH_EDGE = math.hypot(P.TIE_BOLT_X, P.TIE_BOLT_Z - NOTCH_Z) - NOTCH_R
LEG_NET = (P.TIE_LEN - 2 * P.ISO_METRIC[P.TIE_BOLT_M]["clear"]
           - 2 * math.sqrt(NOTCH_R ** 2 - (P.TIE_BOLT_Z - NOTCH_Z) ** 2))
# The leg's free edge, and its root: the horizontal leg's inner face.
LEG_FOOT_Z = P.SPINE_Z0 - P.TIE_LEG
LEG_ROOT_Z = P.SPINE_Z0 - P.TIE_T
# Each plate bolt's head sits in a spot-face on the leg's inboard face, the
# leg TIE_SEAT_T thick under it, as drive.py's tie_bracket() cuts it: half a
# millimetre round the washer. Its rim stops short of the root, the notch and
# the free edge, so those keep the whole TIE_T; only a section across the
# bolts crosses it.
SEAT_R = P.TIE_SEAT_R
SEAT_TO_ROOT = LEG_ROOT_Z - P.TIE_BOLT_Z - SEAT_R
SEAT_TO_NOTCH = NOTCH_EDGE - SEAT_R
SEAT_TO_FOOT = P.TIE_BOLT_Z - LEG_FOOT_Z - SEAT_R
assert min(SEAT_TO_ROOT, SEAT_TO_NOTCH, SEAT_TO_FOOT) > 0.0


def leg_bolt_line_z():
    """The upright leg's bending modulus across its plate bolts, mm3: LEG_NET
    along X, TIE_T thick but TIE_SEAT_T in each spot-face round a bolt's
    hole, cut from the inboard face; taken about the section's own centroid,
    its farther face the extreme fibre."""
    thin = 2 * (2 * SEAT_R - P.ISO_METRIC[P.TIE_BOLT_M]["clear"])
    # (width, thickness), each from the leg's outboard face, on the plate
    parts = ((LEG_NET - thin, P.TIE_T), (thin, P.TIE_SEAT_T))
    area = sum(w * t for w, t in parts)
    zc = sum(w * t * t / 2.0 for w, t in parts) / area
    i = sum(w * t ** 3 / 12.0 + w * t * (t / 2.0 - zc) ** 2 for w, t in parts)
    return i / max(zc, P.TIE_T - zc)

# The T-spine (ADR-0031): the cross-bar SPINE_W along X, centred on the axle,
# across the dropouts; the pad and the stem SPINE_STEM_W across Y, from the
# pad's front edge back to the cross-bar.
BAR_X1 = P.AXLE_X + P.SPINE_W / 2.0             # the cross-bar's front edge
STEM_L = P.SPINE_PAD_X1 - BAR_X1                # the pad and the stem, along X
STEM_HALF = P.SPINE_STEM_W / 2.0

# The side couple crosses the stem in front of the cross-bar, where deck 1 is
# cut back to the wheel wells if they reach it: the narrowest section of the
# plug-to-axle path.
CUT_X = BAR_X1
DECK_CUT_W = (2 * P.WELL_Y if abs(CUT_X - P.AXLE_X) < P.WELL_X
              else 2 * P.half_width(CUT_X))

# A side push at the head is held at the floor, and the tyres carry its whole
# moment there, TRACK apart. Each tyre's contact stands BRK_OFF outboard of
# its dropout's face, so each arm of the cross-bar carries its tyre's force
# from the contact to the stem's edge on SIDE_LEVER - less the tyre's side
# force times the bar's height, which a tyre lifted off the floor does not
# have.
SIDE_LEVER = P.TRACK / 2.0 - STEM_HALF          # a tyre's contact to the stem's edge
BAR_Z = P.SPINE_Z0 + P.SPINE_T / 2.0            # the cross-bar's mid-plane, off the floor
TAB_ARM = BAR_Z - P.TIE_BOLT_Z                  # the tabs down to the bracket's plate bolts


def tie_kg_from_section():
    """The angle's mass from its nominal section - two legs less the overlap.

    The drawn solid is lighter by its notch, its holes and its spot-faces;
    the solid is the one to believe and this is the sanity check.
    """
    return (P.TIE_LEG * P.TIE_T + (P.TIE_LEG - P.TIE_T) * P.TIE_T) \
        * P.TIE_LEN / 1000.0 * ALU["density"] / 1000.0


def drawn_tie_kg():
    """The drawn tie bracket's mass, kg, as the build weighs it."""
    return deck_load().volumes()["TieBracket_L"]["kg"]


def tspine_mm3():
    """The T-spine's plate, solid: the pad and the stem, and the cross-bar."""
    return (P.SPINE_STEM_W * STEM_L + P.SPINE_W * SPAN) * P.SPINE_T


def torsion_j(b, t):
    """St Venant's torsion constant of a flat strip, b wide and t thick, mm4."""
    return b * t ** 3 / 3.0 * (1.0 - 0.630 * t / b)


def stem_torsion_mpa(torque_nmm):
    """The peak shear, MPa, the side couple puts in the plug-to-axle path at
    the cut, for three ways of carrying it: deck 1 alone; the stem and deck 1
    as separate plates, sharing by stiffness; and bolted into one, a plate
    twice as thick over the stem's width with deck 1 beyond it."""
    t = P.SPINE_T
    j_deck = torsion_j(DECK_CUT_W, P.DECK_T)
    j_stem = torsion_j(P.SPINE_STEM_W, t)
    alone = torque_nmm * P.DECK_T / j_deck
    apart = torque_nmm * max(t, P.DECK_T) / (j_deck + j_stem)
    j_one = (torsion_j(P.SPINE_STEM_W, t + P.DECK_T)
             + torsion_j(max(DECK_CUT_W - P.SPINE_STEM_W, 1e-9), P.DECK_T))
    one = torque_nmm * (t + P.DECK_T) / j_one
    return alone, apart, one


def held_forward_pull(push=P.SHOVE_N):
    """What a base held down at its wheels and pushed forward pulls them down
    with, N: statics about the casters' contacts, trailing behind their
    pivots as after driving forward - the shorter arm, so the larger pull."""
    x_c = P.FRONT_SUPPORT_X
    return max(0.0, (push * P.HEAD_Z - P.PACKED_KG * G * (x_c - P.PACKED_CG_X))
               / (x_c - P.AXLE_X))


def side_push(nm):
    """A side push at the head, N, from its moment at the foot, and the
    vertical force each tyre then carries, N, up on one and down on the
    other: the push held at the floor, its whole moment there on the tyres."""
    push = nm / P.SHOVE_LEVER_M
    return push, push * P.HEAD_Z / P.TRACK


def joint_couple(force_n):
    """How the tab joint carries the moment a tyre's vertical force puts on
    it, BRK_ARM outboard of the plate's mid-plane: (moment N.m, the couple's
    force N, the tabs' bearing MPa, the bracket's upright leg in bending
    MPa). The tabs bear in the cross-bar's notches at its mid-plane and the
    bracket's two bolts into the plate TAB_ARM below; the leg carries its
    share to its heel, taken at the bar's underside, which is further than
    its root (leg_ways())."""
    m = force_n * P.BRK_ARM / 1000.0
    f = m * 1000.0 / TAB_ARM
    return (m, f, f / (P.TAB_N * P.TAB_W * P.SPINE_T),
            f * (P.SPINE_Z0 - P.TIE_BOLT_Z) / Z_TIE)


def leg_ways():
    """The upright leg under the joint's moment, each way round, as a share
    of the stress joint_couple() takes for it: (pulling on its bolts, at its
    root; the plate bearing on its free edge, at its root; the same across
    its bolts, on LEG_NET and its spot-faces). Bearing, the plate's contact
    can reach the free edge, on a longer arm from the tabs but a longer
    lever to the root."""
    taken = (P.SPINE_Z0 - P.TIE_BOLT_Z) / TAB_ARM / Z_TIE
    pull = (LEG_ROOT_Z - P.TIE_BOLT_Z) / TAB_ARM / Z_TIE
    arm = BAR_Z - LEG_FOOT_Z
    bear = (LEG_ROOT_Z - LEG_FOOT_Z) / arm / Z_TIE
    across = (P.TIE_BOLT_Z - LEG_FOOT_Z) / arm / leg_bolt_line_z()
    return pull / taken, bear / taken, across / taken


def stem_bending_mpa(force_n, x):
    """The bending stress, MPa, at station x in front of the axle, when the
    axle carries force_n up or down: the stem and deck 1 as separate plates
    of one thickness, bending together."""
    deck_w = (2 * P.WELL_Y if abs(x - P.AXLE_X) < P.WELL_X
              else 2 * P.half_width(x))
    z = (P.SPINE_STEM_W * P.SPINE_T ** 2 + deck_w * P.DECK_T ** 2) / 6.0
    return force_n * (x - P.AXLE_X) / z


def vm(sigma, tau):
    return math.sqrt(sigma ** 2 + 3.0 * tau ** 2)


# ----------------------------------------------------------- every heading
@functools.lru_cache(maxsize=None)
def deck_load():
    """deck-load.py, whose load cases give each floor contact's force at
    every heading. Loaded once, when first asked for: it loads this
    study in turn."""
    spec = importlib.util.spec_from_file_location(
        "deck_load", paths.study("deck-load.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod



WHEELS = ("TL", "TR")
Z_BAR = P.SPINE_W * P.SPINE_T ** 2 / 6.0
# Each dropout plate out of its plane, through its bracket's two bolt holes,
# where the tyre's offset moment is whole: the slot's net section is wider.
Z_DROPOUT = ((P.BRK_W - 2 * P.ISO_METRIC[P.TIE_BOLT_M]["clear"])
             * P.BRK_T ** 2 / 6.0)
# The stem's stations, every millimetre from the cross-bar's front edge to
# the pad's rear edge, where the base plug's bolts have put the couple in.
STATIONS = tuple(float(x) for x in range(int(math.ceil(BAR_X1)),
                                         int(math.floor(-P.SPINE_PAD_X1)) + 1))

# The pack's tapped rows stand over the cross-bar, drilled clear under each
# tap (ADR-0033): along each row, Y +-PACK_POST_Y, a line of holes across the
# bar's own chord, inside the stem's width, where the arm's moment turns into
# the stem's twist. Deck 1 lies on the bar there, tapped over each hole.
PACK_HOLES = tuple(x for x in P.PACK_ROW_X
                   if P.AXLE_X - P.SPINE_W / 2.0 <= x <= BAR_X1)
PACK_CLEAR = P.ISO_METRIC[P.HOLD_M]["clear"]
PACK_TAP = P.ISO_METRIC[P.HOLD_M]["tap"]
PACK_LEVER = P.TRACK / 2.0 - P.PACK_POST_Y        # a tyre's contact to the row
CHORD = P.SPINE_PAD_X1 - (P.AXLE_X - P.SPINE_W / 2.0)   # the plate along it
PACK_READINGS = (
    ("stem", "the bar alone, the stem picking up its twist"),
    ("bolts", "deck 1's share leaving the bar at its bolts"),
    ("with", "deck 1 bending with the bar at the row"))


def stem_width(x):
    """The stem's width at station x, mm, its root's radii included where
    it meets the cross-bar."""
    r, dx = P.SPINE_ROOT_R, x - BAR_X1
    if 0.0 <= dx <= r:
        return P.SPINE_STEM_W + 2.0 * (r - math.sqrt(max(0.0, r * r
                                                         - (r - dx) ** 2)))
    return P.SPINE_STEM_W


def deck_width(x):
    """Deck 1's width at station x, mm: between the wheel wells where they
    cut it, with the radius at each well's inner corner, and otherwise its
    outline's."""
    a, wx, r = P.AXLE_X, P.WELL_X, P.WELL_R
    if abs(x - a) >= wx:
        return 2.0 * P.half_width(x)
    dx = abs(x - a) - (wx - r)
    if dx <= 0.0:
        return 2.0 * P.WELL_Y
    return 2.0 * (P.WELL_Y + r - math.sqrt(max(0.0, r * r - dx * dx)))


@functools.lru_cache(maxsize=None)
def stem_section(x):
    """The stem and deck 1 at station x, as plates apart: (the stem's width,
    deck 1's, their bending modulus together mm3, their St Venant constants
    together mm4)."""
    sw, dw = stem_width(x), deck_width(x)
    return (sw, dw, (sw * P.SPINE_T ** 2 + dw * P.DECK_T ** 2) / 6.0,
            torsion_j(sw, P.SPINE_T) + torsion_j(dw, P.DECK_T))


def axle_force(c, side):
    """What a tyre hands its dropout in load state c, N, up positive: its
    contact's force, less the motor's own weight where that adds to it."""
    r, w = c.R[side], c.k * P.MOTOR_KG * G
    return r if abs(r) >= abs(r - w) else r - w


def stem_mpa(c, x):
    """The stem and deck 1 at station x, plates apart, von Mises MPa: the
    wheels' force bending them on its lever from the axle, the parts behind
    weighing in where the wheels pull, and the wheels' couple twisting
    them, shared by St Venant's J."""
    dl = deck_load()
    m = dl.larger((c.R["TL"] + c.R["TR"]) * (x - P.AXLE_X),
                  -c.k * dl.weight_beyond(x, -1)[1])
    t = (c.R["TL"] - c.R["TR"]) * P.TRACK / 2.0
    _sw, _dw, z, j = stem_section(x)
    return vm(m / z, t * max(P.SPINE_T, P.DECK_T) / j)


def stem_halves_mpa(c, x):
    """The same section, each wheel's moment on its own half and no twist:
    the reading deck-load.py takes forward of the pad, MPa."""
    dl = deck_load()
    wm = c.k * dl.weight_beyond(x, -1)[1]
    z = stem_section(x)[2]
    return max(abs(dl.larger(c.R[s] * (x - P.AXLE_X), -wm / 2.0))
               for s in WHEELS) / (z / 2.0)


def worst_station(kind, stress=stem_mpa):
    """The stem's worst section over its stations and every load state of a
    kind: (MPa, the state, the station)."""
    best = (None, None, None)
    for x in STATIONS:
        s, c = deck_load().worst(lambda c, x=x: stress(c, x), kind)
        if best[0] is None or s > best[0] + 1e-9:
            best = (s, c, x)
    return best


def bar_mpa(c):
    """The cross-bar at the stem's edge, MPa: each arm carrying its tyre's
    force from the contact in to the stem's edge, with no side force on
    that tyre to take some back - the bound."""
    return max(abs(axle_force(c, s)) for s in WHEELS) * SIDE_LEVER / Z_BAR


def dropout_mpa(c):
    """The dropout plates out of their plane through their bracket's bolt
    holes, MPa: the tyre's force on its BRK_ARM offset from the plate's
    mid-plane."""
    return max(abs(axle_force(c, s)) for s in WHEELS) * P.BRK_ARM / Z_DROPOUT


def tabs_mpa(c):
    """The tabs bearing in the cross-bar's notches under the joint's
    couple, MPa."""
    return max(joint_couple(abs(axle_force(c, s)))[2] for s in WHEELS)


def leg_mpa(c):
    """The tie bracket's upright leg bending under the joint's couple, MPa,
    whichever way round it bears."""
    return max(joint_couple(abs(axle_force(c, s)))[3] for s in WHEELS)


def uplift_n(c):
    """The pull that draws a dropout down off its tabs, N, where a tyre is
    held down: what the tie bracket carries. None where neither is."""
    pulls = [-axle_force(c, s) for s in WHEELS if axle_force(c, s) < 0.0]
    return max(pulls) if pulls else None


def heel_mpa(c):
    """The tie bracket bending at its heel under that pull, MPa, or None."""
    up = uplift_n(c)
    return None if up is None else up * TIE_LEVER / Z_TIE


def couple_n(c):
    """The joint's couple, N: the tabs' bearing force and its reaction in
    the bracket's two bolts into the plate."""
    return max(joint_couple(abs(axle_force(c, s)))[1] for s in WHEELS)


def deck_shares():
    """Deck 1's shares at the straight cases' cut, the stem and deck 1 as
    plates apart (stem_torsion_mpa): (of the fore-aft bending, by their
    second moments; of the twist, by St Venant's J)."""
    i_d = DECK_CUT_W * P.DECK_T ** 3
    i_s = P.SPINE_STEM_W * P.SPINE_T ** 3
    j_d = torsion_j(DECK_CUT_W, P.DECK_T)
    j_s = torsion_j(P.SPINE_STEM_W, P.SPINE_T)
    return i_d / (i_d + i_s), j_d / (j_d + j_s)


def pack_levers(reading):
    """The levers, mm, on which the part of the tyres' forces alike on both
    and the part opposite bend the cross-bar about X at the pack's row, in
    one of PACK_READINGS. The stem picks up its twist between its edge and
    the row as a plate in torsion does, half at its edges and half across
    its width, which at the row is the same as an even pick-up. "bolts"
    takes deck 1's shares of both off the bar at its deck bolts, outboard
    of the row, the stem the rest across its width; the others leave deck
    1 out of the levers and the alike part on its whole lever."""
    y, yb = P.PACK_POST_Y, P.SPINE_BOLT_Y
    half, ht = P.SPINE_STEM_W / 2.0, P.TRACK / 2.0
    stem = ht * (half - y) / half
    if reading != "bolts":
        return PACK_LEVER, PACK_LEVER - stem
    s_b, s_t = deck_shares()
    return (PACK_LEVER - s_b * (yb - y)
            - (1.0 - s_b) * (half - y) ** 2 / (2.0 * half),
            PACK_LEVER - s_t * ht * (yb - y) / yb - (1.0 - s_t) * stem)


def pack_row_mpa(c, reading, holes=True):
    """The cross-bar along the pack's row, Y +-PACK_POST_Y, through its
    clearance holes, MPa, in one of PACK_READINGS. The tyres' forces split
    into a part alike on both, which bends the bar about X as a beam on the
    stem, and a part opposite, whose twist the stem and deck 1 carry on
    forward; pack_levers() says what each reading takes off on the way to
    the row. "stem" and "bolts" carry what is left on the bar's own chord;
    "with" bends deck 1 with it over that chord, net of its taps."""
    fl, fr = axle_force(c, "TL"), axle_force(c, "TR")
    alike, apart = (fl + fr) / 2.0, (fl - fr) / 2.0
    lever_a, lever_t = pack_levers(reading)
    n = len(PACK_HOLES) if holes else 0
    z = (P.SPINE_W - n * PACK_CLEAR) * P.SPINE_T ** 2 / 6.0
    if reading == "with":
        z += (P.SPINE_W - n * PACK_TAP) * P.DECK_T ** 2 / 6.0
    m = max(abs(alike * lever_a + f * lever_t) for f in (apart, -apart))
    return m / z


def member_sweep():
    """Each member's worst over every heading, in the design case and under
    the held shove: [(member, design (MPa, state), shove (MPa, state), the
    stations if a member has them, the v3.9 FEA's far field replaces it)]."""
    dl = deck_load()
    stem_d, stem_s = worst_station("design"), worst_station("shove")
    out = [("the pad and stem with deck 1", stem_d[:2], stem_s[:2],
            (stem_d[2], stem_s[2]), "FEA")]
    for name, fn in (("the cross-bar at the stem's edge", bar_mpa),
                     ("the dropout plates, at their bracket's bolts",
                      dropout_mpa),
                     ("the tabs, in bearing", tabs_mpa),
                     ("the tie bracket's heel", heel_mpa),
                     ("the tie bracket's upright leg", leg_mpa)):
        out.append((name, dl.worst(fn, "design"), dl.worst(fn, "shove"),
                    None, "FEA"))
    return out


def base_rows():
    """The T-spine's, the dropouts' and the tie brackets' rows in the table
    of every link the mast's couple crosses, mast-foot-fixing.py's: (link,
    design margin, its heading, shove margin, its heading, "FEA": the v3.9
    base FEA's far field replaces them). A member no state loads carries
    None."""
    rows = []
    for name, (sd, cd), (ss, cs), _at, fea in member_sweep():
        rows.append((name, YIELD / sd if sd else None, cd.deg if cd else None,
                     YIELD / ss if ss else None, cs.deg if cs else None, fea))
    return rows


def mast_foot_fixing():
    """mast-foot-fixing.py, for the M6's preload. Loaded when asked for: it
    loads this study in turn, for the table of every link."""
    spec = importlib.util.spec_from_file_location(
        "mast_foot_fixing", paths.study("mast-foot-fixing.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stem_holes(x):
    """The width the stem's own holes take from its section at station x,
    mm, placed from params.py as the build places them: its bolts up
    through deck 1, a pair across it at each of SPINE_STEM_BOLT_X, and the
    motors' lead clips' taps, a pair at each of LEAD_CLIP_X."""
    # every one of them stands inside the stem's width, so each pair cuts
    # a station that crosses it twice
    assert P.SPINE_STEM_BOLT_IN > 0.0 and P.LEAD_LANE_Y < P.SPINE_STEM_W / 2.0
    holes = [(bx, P.ISO_METRIC[P.SPINE_STEM_BOLT_M]["clear"])
             for bx in P.SPINE_STEM_BOLT_X for _side in (1, -1)]
    holes += [(cx, P.ISO_METRIC[P.LEAD_CLIP_M]["tap"])
              for cx in P.LEAD_CLIP_X for _side in (1, -1)]
    return sum(2.0 * math.sqrt(max(0.0, (d / 2.0) ** 2 - (x - hx) ** 2))
               for hx, d in holes)


def restrained_push():
    """restrained-push.py, for a stop's reaction at a wall behind."""
    spec = importlib.util.spec_from_file_location(
        "restrained_push", paths.study("restrained-push.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tyre_press(c):
    """How hard a tyre presses on the floor in load state c, N, or None."""
    v = max(c.R[s] for s in WHEELS)
    return v if v > 0.0 else None


def tyre_held(c):
    """How hard a tyre is held down in load state c, N, or None."""
    v = min(c.R[s] for s in WHEELS)
    return -v if v < 0.0 else None


def every_heading():
    """Print each member's worst over every heading in both cases, what the
    hand model leaves open, and each against the base plates' targets."""
    dl = deck_load()
    sweep = member_sweep()
    print("")
    print("  EVERY HEADING")
    print("  " + "-" * 62)
    print("  each contact's force at every heading is deck-load.py's Case 5,")
    print("  the weight in: the design case the free-standing tip there,")
    print("  doubled; the held shove on the restraint that reaches the")
    print("  heading, at each end of its side couple's split; each caster in")
    print("  each of its trail states. Each member at its worst:")
    print("")
    print("    %-44s %25s %25s" % ("", "the design case", "the held shove"))

    def cell(s, c):
        if s is None:
            return "%25s" % "not loaded"
        return "%6.1f MPa %5.2fx %3d deg" % (s, YIELD / s, c.deg)
    for name, (sd, cd), (ss, cs), _at, _fea in sweep:
        print("    %-44s %s %s" % (name, cell(sd, cd), cell(ss, cs)))
    print("")
    for name, (sd, cd), (ss, cs), _at, _fea in sweep:
        print("    %s:" % name)
        for kind, c in (("design", cd), ("shove", cs)):
            if c is None:
                print("      %-7s no state loads it" % kind)
                continue
            first, second = dl.describe(c)
            print("      %-7s %s" % (kind, first))
            print("      %-7s %s" % ("", second))

    (_sd, _cd), (ss, cs) = sweep[0][1], sweep[0][2]
    xd, xs = sweep[0][3]
    sw, dw, z, j = stem_section(xs)
    print("")
    print("  the pad and stem's worst section is at X %+.0f in the design case"
          % xd)
    print("  and X %+.0f under the shove, where the stem is %.0f mm wide and"
          % (xs, sw))
    print("  deck 1 %.0f mm, between the wheel wells where their corners' radii"
          % dw)
    print("  begin to widen it. It crosses none of the stem's own holes; the most")
    print("  they take from any station is %.1f mm, at X %+.0f, its bolts up"
          % max((stem_holes(x), x) for x in STATIONS))
    print("  through deck 1.")
    print("  in the design case nothing holds a tyre down: the tie bracket's")
    print("  heel carries only a motor's own weight, doubled, %.0f N, hanging"
          % (P.SHOVE_FACTOR * P.MOTOR_KG * G))
    print("  from its dropout once a forward tip has lifted the tyres.")
    hd, hs = (worst_station(k, stem_halves_mpa)[0] for k in ("design", "shove"))
    print("  each wheel's moment on its own half of the stem and deck 1, the")
    print("  reading deck-load.py takes forward of the pad, is at %.2fx and"
          % (YIELD / hd))
    print("  %.2fx: behind the pad the twist, not the halves, governs."
          % (YIELD / hs))
    t = (cs.R["TL"] - cs.R["TR"]) * P.TRACK / 2.0
    share = torsion_j(dw, P.DECK_T) / j
    mf = mast_foot_fixing()
    preload = mf.PRELOAD_FRAC * mf.GRADE[1] * P.ISO_METRIC[P.SPINE_BOLT_M]["As"]
    per_bolt = t * share / (2.0 * P.SPINE_BOLT_Y) / 2.0
    m = dl.larger((cs.R["TL"] + cs.R["TR"]) * (xs - P.AXLE_X),
                  -cs.k * dl.weight_beyond(xs, -1)[1])
    alone = vm(m / (sw * P.SPINE_T ** 2 / 6.0),
               t * P.SPINE_T / torsion_j(sw, P.SPINE_T))
    print("  apart, deck 1 carries %.0f %% of the shove's twist there, and it"
          % (100.0 * share))
    print("  reaches the cross-bar through the four deck bolts, as a pull on")
    print("  the two on one side: %.0f N each, %.1fx below their %.2f kN"
          % (per_bolt, preload / per_bolt, preload / 1000.0))
    print("  preload. Were deck 1's share lost, the stem alone would be at")
    print("  %.2fx." % (YIELD / alone))
    print("  the push's side force is left out; on a base held at its wheels")
    print("  it leaves at the tyres, the casters swivelling free, and taken")
    print("  there it takes back the bar's height over the head's, %.1f %% of"
          % (100.0 * BAR_Z / P.HEAD_Z))
    print("  the twist.")

    y, r, half = P.SPINE_BOLT_Y, P.SPINE_ROOT_R, P.SPINE_STEM_W / 2.0
    ext = (r - math.sqrt(max(0.0, r * r - (half + r - y) ** 2))
           if half <= y <= half + r else 0.0)
    net = P.SPINE_W + ext - 2 * P.ISO_METRIC[P.SPINE_BOLT_M]["clear"]
    print("  the cross-bar's section through its deck bolts' holes, Y +-%.0f,"
          % y)
    print("  %.0f mm in from the tyre and %.1f mm net with the stem's root"
          % (P.TRACK / 2.0 - y, net))
    print("  radius, is at %.2f of the stress at the stem's edge."
          % (((P.TRACK / 2.0 - y) / net) / (SIDE_LEVER / P.SPINE_W)))

    press_d = dl.worst(tyre_press, "design")
    press_s, c_press = dl.worst(tyre_press, "shove")
    held_s, c_held = dl.worst(tyre_held, "shove")
    turn = dl.worst(lambda c: max(abs(axle_force(c, s)) for s in WHEELS),
                    "shove")[0]
    print("")
    print("  a tyre presses on the floor with at most %.0f N in the design"
          % press_d[0])
    print("  case and %.0f N under the held shove, at %d deg, and is held down"
          % (press_s, c_press.deg))
    print("  with at most %.0f N, at %d deg. Each loads the motor's shaft at"
          % (held_s, c_held.deg))
    print("  its dropout's face on the tyre's %.0f mm offset, %.1f N.m at most."
          % (P.BRK_OFF, turn * P.BRK_OFF / 1000.0))
    rated = V.MOTOR_MAX_LOAD_KG_PAIR / 2.0 * G
    print("  The motor drawing's maximum load is %.0f kg a pair, %.0f kg or"
          % (V.MOTOR_MAX_LOAD_KG_PAIR, V.MOTOR_MAX_LOAD_KG_PAIR / 2.0))
    print("  %.0f N a motor, with no static, rolling or shock qualifier and no"
          % rated)
    print("  axial or moment rating. Against it a tyre's load is %.2fx in the"
          % (press_d[0] / rated))
    print("  design case, %.2fx pressed under the held shove and %.2fx held"
          % (press_s / rated, held_s / rated))
    print("  down: what the rating covers is the vendor's to say.")

    _lid, stop = restrained_push().wall_reactions(end=-1)
    side = stop / 2.0
    net = P.BRK_W - 2 * P.ISO_METRIC[P.TIE_BOLT_M]["clear"]
    tau = side * P.BRK_ARM * P.BRK_T / torsion_j(net, P.BRK_T)
    tau_whole = side * P.BRK_ARM * P.BRK_T / torsion_j(P.BRK_W, P.BRK_T)
    print("")
    print("  AT A WALL BEHIND a stop too tall for the tyres to climb holds them")
    print("  (restrained-push.py): its %.0f N goes in at their axle. Shared by"
          % stop)
    print("  both tyres, %.0f N a side, %.0f mm outboard of each dropout's mid-"
          % (side, P.BRK_ARM))
    print("  plane, it twists the plate about Z, %.1f N.m on its section"
          % (side * P.BRK_ARM / 1000.0))
    print("  through the bracket's bolts, %.1f mm net, %.0f MPa by St Venant,"
          % (net, vm(0.0, tau)))
    print("  %.2fx; on the plate's whole %.0f mm, as restrained-push.py takes"
          % (YIELD / vm(0.0, tau), P.BRK_W))
    print("  it, %.2fx. The stop behind one tyre alone, the whole %.0f N on"
          % (YIELD / vm(0.0, tau_whole), stop))
    print("  it, is a second load case, restrained-push.py's. Shared, its tabs")
    print("  bear on their notches' ends at %.1f MPa, and it bends in its own"
          % (side / (P.TAB_N * P.BRK_T * P.SPINE_T)))
    print("  plane at %.1f MPa. The tie bracket, bolted to it, takes some of"
          % (side * (P.SPINE_Z0 - P.AXLE_Z) / (P.BRK_T * P.BRK_W ** 2 / 6.0)))
    print("  the twist; restrained-push.py carries its leg, with the stop at")
    print("  one tyre, and mast-foot-fixing.py's last table with it.")

    lost = len(PACK_HOLES) * PACK_CLEAR
    print("")
    print("  THE CROSS-BAR ALONG THE PACK'S ROWS. Each row, Y +-%.2f, crosses"
          % P.PACK_POST_Y)
    print("  the bar's own %.0f mm chord with %d clearance holes, %.1f mm of"
          % (P.SPINE_W, len(PACK_HOLES), lost))
    print("  it, %.1f %%, and the plate's whole %.0f mm along the row %.1f %%."
          % (100.0 * lost / P.SPINE_W, CHORD, 100.0 * lost / CHORD))
    print("  It stands %.2f mm inside the stem's edge, where the arm's moment"
          % (half - P.PACK_POST_Y))
    print("  turns into the stem's twist, and deck 1, tapped over each hole,")
    print("  lies on it. How much of the moment is left at the row, and on")
    print("  how much plate, is the plate's own to say. By hand, three")
    print("  readings, each at its own worst state:")
    print("")
    print("    %-52s %10s %10s" % ("", "design", "shove"))
    for reading, words in PACK_READINGS:
        got = [dl.worst(lambda c: pack_row_mpa(c, reading), k)[0]
               for k in ("design", "shove")]
        print("    %-52s %9.2fx %9.2fx" % (words, YIELD / got[0], YIELD / got[1]))
    got = [dl.worst(lambda c: pack_row_mpa(c, "stem", holes=False), k)[0]
           for k in ("design", "shove")]
    print("    %-52s %9.2fx %9.2fx" % ("the first with no holes",
                                       YIELD / got[0], YIELD / got[1]))
    s_b, s_t = deck_shares()
    print("  between its edge and the row the stem picks up its twist as a")
    print("  plate in torsion does, half at its edges and half across its")
    print("  width. The first reading leaves deck 1 out; the second gives it")
    print("  the shares the stem's section has, %.0f %% of the twist and %.0f %%"
          % (100.0 * s_t, 100.0 * s_b))
    print("  of the fore-aft bending, taken off the bar at its deck bolts,")
    print("  Y +-%.0f, outboard of the row; the third bends it with the bar"
          % P.SPINE_BOLT_Y)
    print("  over the bar's chord, net of its %.1f mm taps. The second is the"
          % PACK_TAP)
    print("  best by hand. The stem's root radii and its plate beside the")
    print("  bar, which carry some of the row's moment, are left out of all")
    print("  three. The readings straddle both targets, so the line is")
    print("  unsettled: the v3.9 base FEA, which models the holes, is to take")
    print("  it, Y +-%.2f through the bar's %d holes, against both."
          % (P.PACK_POST_Y, len(PACK_HOLES)))

    print("")
    print("  against the base plates' targets (ADR-0019), %.0fx and %.1fx:"
          % (D.BASE_PLATE_MIN_DESIGN, D.BASE_PLATE_MIN_SHOVE))

    def verdict(m, target):
        if m is None:
            return "%14s" % "not loaded"
        return "%7.2fx %-6s" % (m, "met" if m >= target else "MISSED")
    met = True
    for name, md, _ad, ms, _as, _fea in base_rows():
        met = met and all(m is None or m >= t for m, t in (
            (md, D.BASE_PLATE_MIN_DESIGN), (ms, D.BASE_PLATE_MIN_SHOVE)))
        print("    %-44s %s %s" % (name, verdict(md, D.BASE_PLATE_MIN_DESIGN),
                                   verdict(ms, D.BASE_PLATE_MIN_SHOVE)))
    lo_d, hi_d, lo_s, hi_s = pack_row_bracket()
    print("    %-44s %14s %14s" % ("the cross-bar along the pack's rows",
                                   "%.2f to %.2fx" % (lo_d, hi_d),
                                   "%.2f to %.2fx" % (lo_s, hi_s)))
    print("  the last unsettled by hand; %s, as a floor:"
          % ("every other row met" if met else "a row above MISSED"))
    print("  flat strips with no stress raiser, which the v3.9 FEA's far field")
    print("  replaces.")


def pack_row_bracket():
    """The cross-bar along the pack's row: for each case, the margin in the
    harshest and the mildest of PACK_READINGS, (design lo, hi, shove lo,
    hi), each at its own worst state."""
    dl, out = deck_load(), []
    for kind in ("design", "shove"):
        got = [YIELD / dl.worst(lambda c, r=r: pack_row_mpa(c, r), kind)[0]
               for r, _w in PACK_READINGS]
        out += [min(got), max(got)]
    return tuple(out)


def main(tie_kg=None):
    """Print the load cases. A build that has the solid passes its mass."""
    if tie_kg is None:
        tie_kg = tie_kg_from_section()

    print("")
    print("=" * 66)
    print("  the T-spine and the dropouts")
    print("=" * 66)
    print("  dropout plate      %.0f x %.0f x %.0f mm, %d off"
          % (P.BRK_W, P.SPINE_Z0 - P.BRK_Z0, P.BRK_T, 2))
    print("  T-spine, 6061      one %.0f mm plate under deck 1 (ADR-0031):"
          % P.SPINE_T)
    print("    pad and stem     %.0f across Y, X %+.0f back to %+.0f"
          % (P.SPINE_STEM_W, P.SPINE_PAD_X1, BAR_X1))
    print("    cross-bar        %.0f along X on the axle, X %+.0f to %+.0f, %.0f"
          % (P.SPINE_W, P.AXLE_X - P.SPINE_W / 2, BAR_X1, SPAN))
    print("                     across the dropouts; %.3f kg solid"
          % (tspine_mm3() / 1000.0 * ALU["density"] / 1000.0))
    print("  axle slot          %.2f wide x %.0f travel  (flats are %.0f across)"
          % (P.AXLE_FLAT + 2 * P.SLOT_FIT, P.SLOT_ADJUST, P.AXLE_FLAT))
    print("  joint              %d tabs per plate, %.0f wide, through the cross-bar"
          % (P.TAB_N, P.TAB_W))
    print("")
    print("  torque reaction    %.0f N peak / %.0f N continuous, across the flats"
          % (F_PEAK, F_CONT))
    print("  bearing area       %.1f mm2  (%.2f chord x %.0f plate)"
          % (BEARING_AREA, FLAT_CHORD, P.BRK_T))
    print("  cantilever moment  %.1f N.m  (%.0f N at %.0f mm, the tyre's centre"
          % (M_CANT, P.WHEEL_LOAD, P.BRK_ARM))
    print("                     plane to the plate's mid-plane)")
    print("")
    print("  %-20s %-10s %-10s %-9s %-11s %s"
          % ("material", "bearing", "bending", "tip defl", "with spine",
             "verdict"))
    for name, m in sorted(P.MATERIALS.items()):
        bear = F_PEAK / BEARING_AREA
        bend = M_CANT * 1000.0 / Z_SEC
        defl = M_CANT * 1000.0 * LEVER ** 2 / (2 * m["e_mpa"] * I_SEC)
        vol = 2 * (P.BRK_W * (P.SPINE_Z0 - P.BRK_Z0) * P.BRK_T) + tspine_mm3()
        kg = vol / 1000.0 * m["density"] / 1000.0
        worst = max(bear, bend)
        print("  %-20s %-10s %-10s %-9s %-11s %s"
              % (name,
                 "%.1f MPa" % bear,
                 "%.1f MPa" % bend,
                 "%.3f mm" % defl,
                 "%.2f kg" % kg,
                 "OK, %.0fx margin" % (m["yield_mpa"] / worst)))

    print("")
    print("  the cross-bar")
    print("  " + "-" * 62)
    print("  tie load           %.0f N per side, %.2f MPa over %.0f x %.0f mm"
          % (F_TIE, F_TIE / (P.SPINE_W * P.SPINE_T), P.SPINE_W, P.SPINE_T))
    # Side: the stem hands the side couple to the cross-bar over its own
    # width; from the stem's edge out, each arm of the cross-bar alone
    # carries its tyre's force, from the contact BRK_OFF outboard of the
    # dropout's face in to the stem's edge.
    print("  sideways the push is held at the floor and its whole moment there")
    print("  rests on the tyres, %.0f mm apart. Each arm of the cross-bar carries"
          % P.TRACK)
    print("  its tyre's force from the contact in to the stem's edge, Y +-%.0f,"
          % STEM_HALF)
    print("  %.0f mm, the contact standing %.0f mm outboard of the dropout's face,"
          % (SIDE_LEVER, P.BRK_OFF))
    print("  less the tyre's side force x the bar's %.0f mm above the floor:"
          % BAR_Z)
    print("")
    print("    %-22s %9s %27s %18s" % ("at the stem's edge", "per tyre",
                                      "one tyre lifted, the bound",
                                      "side force shared"))
    for lbl, nm in (("mast couple, design", P.MAST_DESIGN_NM),
                    ("restrained shove", P.SHOVE_NM)):
        push, v = side_push(nm)
        bound = v * SIDE_LEVER / 1000.0
        shared = bound - push / 2.0 * BAR_Z / 1000.0
        sig, sig_s = bound * 1000.0 / Z_BAR, shared * 1000.0 / Z_BAR
        print("    %-22s %7.0f N %6.1f N.m %5.1f MPa %5.2fx %6.1f N.m %5.2fx"
              % (lbl, v, bound, sig, YIELD / sig, shared, YIELD / sig_s))
    print("")
    print("  a base pinned at its wheels lifts one tyre off the floor and holds")
    print("  it down: that tyre has no side force, so its arm takes the whole")
    print("  lever. That is the bound the sweep at the end takes too, the design")
    print("  moment taken the same way here. With both tyres gripping and the side")
    print("  force shared, the bar's height takes some back. Both carry the")
    print("  whole couple to the wheels; the v3.9 FEA finds how much of it goes")
    print("  through deck 1 to the casters instead. These straight cases leave")
    print("  the weight out; the sweep at the end takes it in, at every heading.")

    print("")
    print("  the plug-to-axle path, through the stem")
    print("  " + "-" * 62)
    print("  the mast's base plug stands on the pad at X 0 and the dropouts")
    print("  hang from the cross-bar at X %+.0f, so whatever the wheels react"
          % P.AXLE_X)
    print("  crosses the stem. The straight cases take its section at the")
    print("  cross-bar's front edge, X %+.0f: the stem, %.0f x %.0f mm, its root's"
          % (CUT_X, P.SPINE_STEM_W, P.SPINE_T))
    print("  radii left out, and deck 1 above it, %.0f x %.0f mm%s;"
          % (DECK_CUT_W, P.DECK_T, " between the wells"
             if DECK_CUT_W == 2 * P.WELL_Y else ""))
    print("  the sweep at the end finds the worst station.")
    print("")
    print("  SIDEWAYS the couple is a torque along the stem. Both are flat")
    print("  plates, so St Venant's J = b t^3 / 3 each, and three ways of")
    print("  carrying it bracket the truth; von Mises, sqrt 3 x the shear:")
    print("")
    print("    %-34s %15s %15s" % ("", "design", "shove"))
    out = {}
    for lbl, nm in (("design", P.MAST_DESIGN_NM), ("shove", P.SHOVE_NM)):
        out[lbl] = stem_torsion_mpa(nm * 1e3)
    for i, lbl in enumerate(("deck 1 alone, no stem",
                             "the stem and deck 1, apart",
                             "bolted into one plate")):
        d, s = out["design"][i], out["shove"][i]
        print("    %-34s %5.0f MPa %5.2fx %5.0f MPa %5.2fx"
              % (lbl, vm(0, d), YIELD / vm(0, d), vm(0, s), YIELD / vm(0, s)))
    print("")
    print("  apart, they share it by J, as plates the bolts join without making")
    print("  them one; bolted closely along the stem they act nearer one plate.")
    print("  The twist is each moment at deck 1: with the side force out at the")
    print("  tyres, as a base held at its wheels has it, the twist at the stem")
    print("  is %.1f %% more. The sweep leaves the side force out, the"
          % (100.0 * ((P.HEAD_Z - BAR_Z) / (P.HEAD_Z - P.DECK_Z - P.DECK_T)
                      - 1.0)))
    print("  conservative end, and takes the twist as the head's height times")
    print("  the push.")
    print("  The design moment is taken whole as a side couple, its worst share,")
    print("  on a held base. No free-standing tip twists the base that hard: none")
    print("  of its contacts can pull, so at the tip the most the wheels carry is")
    print("  the doubled weight on one tyre, which is the sweep's design case.")

    print("")
    print("  FORE-AFT the drive axle carries a force, and the stem bends:")
    x_pad = -P.SPINE_PAD_X1
    tip = P.SHOVE_FACTOR * P.PACKED_KG * G
    pull = held_forward_pull()
    print("    %-38s %8s %13s %13s" % ("", "at axle", "X %+.0f" % CUT_X,
                                       "X %+.0f" % x_pad))
    for lbl, f in (("the design case, tipping backward", tip),
                   ("the shove held, pushed forward", pull)):
        a, b = stem_bending_mpa(f, CUT_X), stem_bending_mpa(f, x_pad)
        print("    %-38s %6.0f N %5.0f MPa %5.1fx %5.0f MPa %5.1fx"
              % (lbl, f, a, YIELD / a, b, YIELD / b))
    print("  at the tip the axle carries the robot's whole weight, doubled;")
    print("  held down at its wheels and pushed forward, the casters carry the")
    print("  couple about the axle line and the wheels pull down. Pushed")
    print("  backward a base held at its wheels tips about its axle; pinned at")
    print("  its casters, the wheels push up, and the sweep at the end takes it.")

    print("")
    print("  THE HAND MODEL'S ASSUMPTIONS: the robot rigid, each wheel a point")
    print("  on the floor; the stem and deck 1 flat strips, their torsion St")
    print("  Venant's, which a short wide plate held at both ends exceeds, so")
    print("  it is the low end; no stress raiser at the stem's root, the wells'")
    print("  corners or a bolt hole, which the FEA has; the side couple whole on")
    print("  the wheels and the fore-aft whole on the casters, each the worse")
    print("  share; the push's own force left out, since its arm up to each")
    print("  plate takes some of the moment back. The skirt and the lid, a")
    print("  closed box over deck 1, are far stiffer in twist than these open")
    print("  plates and are left out too: the conservative end for the plates,")
    print("  and a load on the skirt that no study yet takes. A floor, not a")
    print("  target: the v3.9 FEA sizes the plate.")

    print("")
    print("  the tie bracket, which is what holds the tab joint down")
    print("  " + "-" * 62)
    # A side push at the head is a couple about X. The tyres react it as a
    # force pair, so one dropout is pulled UP off its tabs, and turned about
    # X too, its tyre standing BRK_ARM outboard of the plate's mid-plane.
    cases = (("mast couple, %.1f N.m design" % P.MAST_DESIGN_NM,
              P.MAST_DESIGN_NM),
             ("restrained shove, %.1f N.m" % P.SHOVE_NM, P.SHOVE_NM))
    print("  %-30s %8s %9s %9s %8s"
          % ("", "uplift", "per bolt", "heel", "margin"))
    for lbl, nm in cases:
        up = side_push(nm)[1]
        sig = up * TIE_LEVER / Z_TIE
        print("  %-30s %6.0f N %7.0f N %6.1f MPa %6.1fx"
              % (lbl, up, up / 2.0, sig, YIELD / sig))
    lift = (P.MOTOR_KG + P.BRK_W * (P.SPINE_Z0 - P.BRK_Z0) * P.BRK_T / 1000.0
            * ALU["density"] / 1000.0) * G
    print("  %-30s %6.0f N %7.0f N %6s %7s"
          % ("lifted by the mast, per side", lift, lift / 2.0, "-", "-"))
    print("")
    print("  the uplift is the tyre's own force, the side couple over the")
    print("  track. The tyre's centre plane stands %.0f mm outboard of its"
          % P.BRK_ARM)
    print("  plate's mid-plane, so the joint also carries that force x %.0f mm"
          % P.BRK_ARM)
    print("  about X. The tabs, bearing in the cross-bar's notches at its")
    print("  mid-plane, and the bracket's two bolts into the plate, %.0f mm"
          % TAB_ARM)
    print("  below, take it as a couple, and the bracket's upright leg bends")
    print("  with it about its heel:")
    print("")
    print("  %-30s %9s %8s %9s %10s %7s"
          % ("", "moment", "couple", "tabs", "leg", "margin"))
    for lbl, nm in cases:
        m, f, tabs, leg = joint_couple(side_push(nm)[1])
        print("  %-30s %5.1f N.m %6.0f N %5.1f MPa %6.1f MPa %6.2fx"
              % (lbl.split(",")[0], m, f, tabs, leg, YIELD / leg))
    print("  the tabs' fit and the bolts' clearance let the joint turn before")
    print("  it bears, and how the tabs, the leg and the deck bolts share it is")
    print("  the v3.9 FEA's: a hand model, the whole moment on the couple.")
    pull, bear, across = leg_ways()
    print("  the leg's row takes the couple's force %.0f mm above its bolts, at"
          % (P.SPINE_Z0 - P.TIE_BOLT_Z))
    print("  the bar's underside. Its root is the horizontal leg's inner face,")
    print("  Z %.0f, %.0f mm above them, so pulling on its bolts the leg is at"
          % (LEG_ROOT_Z, LEG_ROOT_Z - P.TIE_BOLT_Z))
    print("  %.2f of the row's stress there. The other way round the plate may"
          % pull)
    print("  bear on the leg as low as its free edge, Z %.0f, on a longer arm"
          % LEG_FOOT_Z)
    print("  from the tabs: %.2f of the row's stress at its root, and %.2f"
          % (bear, across))
    print("  across its bolts, where its section is %.1f mm net of their holes"
          % LEG_NET)
    print("  and of the notch round the axle's nut, and %.0f mm thick in each"
          % P.TIE_SEAT_T)
    print("  bolt's spot-face, R%.1f round its hole. The row bounds both. The"
          % SEAT_R)
    print("  root takes the leg's whole %.0f mm: the spot-faces stop %.1f mm"
          % (P.TIE_T, SEAT_TO_ROOT))
    print("  below it.")
    print("")
    print("  %.0f x %.0f x %.0f angle, %.0f long, %.3f kg each. Its legs' %.0f mm"
          % (P.TIE_LEG, P.TIE_LEG, P.TIE_T, P.TIE_LEN, tie_kg, P.TIE_LEG))
    print("  are set by BOLT EDGE DISTANCE and by what is stock, and its %.0f mm"
          % P.TIE_T)
    print("  by the stop at one tyre at a wall behind, where the upright leg")
    print("  takes the dropout's twist (restrained-push.py, ADR-0035):")
    spine_hole = P.ISO_METRIC[P.SPINE_BOLT_M]["clear"]
    plate_hole = P.ISO_METRIC[P.TIE_BOLT_M]["clear"]
    slot_r = (P.AXLE_FLAT + 2 * P.SLOT_FIT) / 2.0
    # to the slot's straight run between its two end centres, less its radius
    dz = P.TIE_BOLT_Z - P.AXLE_Z
    slot_gap = (math.hypot(P.TIE_BOLT_X,
                           dz - max(-P.SLOT_END_C, min(P.SLOT_END_C, dz)))
                - slot_r - plate_hole / 2)
    for lbl, e, hole in (
            ("cross-bar bolt to the leg's free edge", TIE_EDGE, spine_hole),
            ("plate bolt to the leg's free end", P.TIE_LEG / 2, plate_hole),
            ("plate bolt to the leg's NUT NOTCH", NOTCH_EDGE, plate_hole),
            ("plate bolt to the AXLE SLOT", slot_gap, plate_hole)):
        print("    %-37s %5.1f mm  %.2f x hole  %s"
              % (lbl, e, e / hole, "ok" if e / hole >= 1.5 else "TIGHT"))
    for lbl, e in (("its spot-face's rim to the NUT NOTCH", SEAT_TO_NOTCH),
                   ("its spot-face's rim to the free end", SEAT_TO_FOOT)):
        print("    %-37s %5.1f mm  the leg's whole %.0f mm beyond"
              % (lbl, e, P.TIE_T))
    print("  each plate bolt's head sits in a spot-face, R%.1f and %.0f mm deep"
          % (SEAT_R, P.TIE_T - P.TIE_SEAT_T))
    print("  in the leg's inboard face, so the bolt keeps the grip a %.0f mm leg"
          % P.TIE_SEAT_T)
    print("  gives it; its rim reaches no edge, so each edge distance above")
    print("  stands on the leg's whole %.0f mm." % P.TIE_T)
    print("  the notch is a half circle R%.2f, %.0f mm round the axle nut's"
          % (NOTCH_R, NUT_ROOM))
    print("  corners, centred at Z %.1f, the slot's top setting, and"
          % NOTCH_Z)
    print("  running down to the leg's foot: each plate bolt's nearest edge.")
    print("")
    print("  it takes NO new hole in the cross-bar: its two deck bolts on each")
    print("  side get longer and pass through the horizontal leg to their")
    print("  nuts. The TABS carry the %.0f N tie load in bearing, and with the"
          % F_TIE)
    print("  bracket the joint's moment; the bracket carries the uplift.")

    every_heading()

    print("")
    print("  PETG for comparison: ~50 MPa yield but it CREEPS - the continuous")
    print("  %.1f MPa bearing is the number that rules it out, not the peak."
          % (F_CONT / BEARING_AREA))
    print("=" * 66)


if __name__ == "__main__":
    main()
    print("")
    print("  Run this way, the tie bracket's mass is its NOMINAL SECTION. The")
    print("  drawn solid, notched round the axle's nut and drilled and")
    print("  spot-faced for its bolts, weighs %.3f kg in the build's"
          % drawn_tie_kg())
    print("  model-volumes.json, and is the one to believe. Every other figure")
    print("  above needs no CAD: the straight cases are params.py from end to")
    print("  end, and the sweep adds the model's masses, through deck-load.py.")
