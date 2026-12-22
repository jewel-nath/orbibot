"""The threshold crossing at the cruise cap, forward and in reverse.

Run:  python chassis/studies/threshold-crossing.py   (plain python - no FreeCAD)

ADR-0031 takes the bevelled 20 mm cable protector as the obstacle and asks
the v3 migration for a threshold-crossing load case: a fatigue check at the
column's cable window, and the strike of reversing over a step, which its
120 mm wide dropouts are for. v3 crosses at decisions.CRUISE_CAP_MS, the
commanded cruise cap, not a safe speed. Forward, the front casters meet the
obstacle first and the drive tyres second; in reverse, the other way round. A
square 20 mm edge is the comparison. This asks:

  1. THE MOTION   the pitch rate the geometry asks at constant speed; the
                  strike at each wheel, which changes the base's momentum
                  while the mast lags; and the free flight past a crest that
                  gravity cannot follow
  2. THE COLUMN   the moment each strike rings the column with at its cable
                  window, the drawn round hole, against a fatigue curve over
                  an assumed life
  3. THE REVERSE  each drive tyre's strike on its dropout, the tabs, the tie
     STRIKE       bracket and the cross-bar, and what the 120 mm width buys
  4. THE CASTERS  the forward strike on the casters and their one M12 bolt
  5. THE DECISION ADR-0035's for the column - the round hole, and known
                  thresholds crossed slowly - and what each alternative
                  would buy, on the same model, with the cross-bolt holes
                  every one keeps. Computed only: no geometry or parameter
                  changes here

A HAND MODEL, its assumptions printed with it. The robot is two rigid bodies
in pitch: the base, and the mast above the cable window, pinned to the base
there through the column's spring. Each wheel pair is a point in that plane,
and pitch angles are small. Over the protector the drive holds the speed and
does nothing else, so a wheel follows the floor's shape until the floor curves
down faster than gravity can pull it, then flies. A strike is the
compression of an elastic contact that does not rebound: the struck wheel
stops along the contact's normal. It is far shorter than the column's
period, so the mast turns freely at the window while it lasts: the base
takes the strike, the mast lags, and the column rings. What it leaves out -
the drive's torque loop, bounce, the column's modes past the first, the
wheels' hop as the column rings - is named where it matters. No FEA exists
for v3 (that is the chassis plan's v3.9), and nothing here is measured.

Standalone: imports no CAD, builds nothing. Reads params.py, decisions.py,
vendor_specs.py, the model's print-geometry.json and v3's sim recording of
rear-drive.py; loads column-stiffness, mast-foot-fixing, spine-loads and
caster-dropout-fixing for their arithmetic.
"""

import contextlib
import functools
import importlib.util
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import decisions as D
import part_mass
import vendor_specs as V

G = 9.81
AL = P.MATERIALS["6061-T6 aluminium"]
YIELD = AL["yield_mpa"]
E_AL = AL["e_mpa"]


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CS = _study("column-stiffness")        # the column's first mode
MFF = _study("mast-foot-fixing")       # the tube's sections, the plug
SL = _study("spine-loads")             # the tab joint and the cross-bar
CDF = _study("caster-dropout-fixing")  # the stem bolt's arithmetic

# ------------------------------------------------------------ the crossing
V_CAP = D.CRUISE_CAP_MS         # the commanded cruise cap, ADR-0030
H = P.STEP_MM                   # the obstacle's height
RAMP = math.atan2(P.STEP_MM, P.STEP_BEVEL)      # the protector's bevel
END = 2 * P.STEP_BEVEL + P.STEP_TOP             # the protector's far foot
WAYS = ("forward", "reverse")

# The wheels: the drive tyres on the axle, and the casters' wheels one trail
# behind their pivots as they roll, so ahead of them in reverse.
R_TYRE = P.TYRE_D / 2.0
R_CASTER = V.CASTER_WHEEL_D / 2.0

# What v3's own sim did over the same protector and up a square 20 mm step,
# from rest on carpet: chassis/sim/rear-drive.py, READ from its recording
# (sim_crossings()), to set beside this study's own at two of the speeds it
# crossed at, the cruise cap and the brief's. It prints its pitches in whole
# degrees, so each stands within half a degree of the sim's own.
SIM_RECORD = os.path.join(paths.RECORDED_SIM, "rear-drive.txt")
SIM_AT = (V_CAP, P.TARGET_MS)   # m/s
SIM_HALF_DEG = 0.5
_SIM_CELL = re.compile(r"(goes over|over|held at the [^,]+), "
                       r"(?:([+-]\d+)/([+-]\d+)\u00b0, )?([\d.]+) N\.m")

# --------------------------------------------- assumptions this study makes
# The contact stiffness, per wheel. ASSUMED, a range: the motor's drawing
# gives a rubber tyre of Shore A 65 +-5 and no stiffness, the caster's drawing
# a TPR wheel and none, and no protector is chosen. A tyre of that hardness
# pressed on an edge at 1 to 3 kN is taken at 400 to 600 N/mm, and a rubber
# or PVC protector in series halves it, which a hard sill does not; the
# dropout and the cross-bar's arm behind the tyre are in series with it
# (structure_k). A caster, its TPR wheel on the protector and its one bolt on
# bare 6 mm deck 1, the mount itself about 150 to 500 N/mm, is taken all in.
TYRE_K = (400.0, 600.0)         # N/mm, a tyre on a hard edge
TYRE_K_AT = (1.0, 3.0)          # kN, the force it is taken at
PROTECTOR_SHARE = 0.5           # what a soft protector in series leaves
CASTER_K = (150.0, 400.0)       # N/mm, a caster all in
# A strike's bounce, the share of its normal speed the struck wheel keeps.
# The model's strike is plastic, none; a rubber tyre's is ASSUMED 0.1 to 0.3.
# A bounce adds its share to the velocity change and so to the column's
# swing; the peak force at a stiffness, reached at the contact's deepest, it
# leaves as it is.
BOUNCE = (0.1, 0.3)
# The column's damping, for how long it rings after each event. ASSUMED 2 %
# of critical, the usual figure for a bolted metal frame; none is measured.
ZETA = 0.02
# The cable window, a round hole as wide as the window (params.COL_WIN_R, its
# corners' radius half its width; ADR-0035). Its fatigue factor, ASSUMED:
# Heywood's open hole in a strip, 2 + (1 - d/w)^3 on the net section, at the
# hole's width over the face's, 0.5, taken at 2.1, +-10 %. The bound, 3.0:
# the most that form gives any open hole, as it shrinks against its strip.
# Its peak stands at the hole's sides, at its centre's height; its whole
# width is taken at its foot, where the moment is greatest, a bound on its
# own sections, as mast-foot-fixing takes it. The v3.9 FEA computes it.
assert abs(P.COL_WIN_R - P.COL_WIN_W / 2.0) < 1e-9, "KF_WINDOW is a round hole's"
KF_WINDOW = {"low": 1.9, "best": 2.1, "high": 2.3, "bound": 3.0}
WIN_MID_Z = P.COL_WIN_Z0 + P.COL_WIN_R       # the round hole's centre
# Square corners, the comparison the round hole is set beside. ASSUMED a
# 2 mm radius, an end mill's or a laser's. An infinite-plate table for a
# square hole with rounded corners (Momcilovic et al. 2019, FME Transactions
# 47(4)), extrapolated to the window's half-width over that radius, 10,
# gives 3.2 to 3.7 on the gross section, 2.3 to 2.7 on the net; a notch of
# 2 mm in 6061 is less than fully sensitive, so 2.0 to 2.5 on the net
# section's stress. Their peak is at the window's lower corners.
SQUARE_CORNER_R = 2.0
KF_SQUARE = {"low": 2.0, "best": 2.25, "high": 2.5, "bound": 3.0}
# The cross-bolt holes, 6.6 mm through the 2 mm wall, two a face at each
# level. ASSUMED: Heywood's open hole in a strip of the holes' pitch,
# 2 + (1 - d/w)^3 on the net section, as the best; a bolt that bears in its
# hole the high end; a notch sensitivity under 1 the low end.
KF_HOLE = {"low": 2.0, "best": 2.25, "high": 3.0}
# That factor alone decides how a hole turned into a side face, or no window
# at all, compares with the drawn hole, since the holes then govern; so it is
# swung: a clamped, preloaded joint lowers it toward 1.5, a bolt that bears
# raises it toward 3.0.
KF_HOLE_SWING = (1.5, 2.0, KF_HOLE["best"], 3.0)
# The holes read as a bolted joint's detail instead: the Aluminum Design
# Manual's category B on the gross section, no factor. ASSUMED, its constants
# quoted from memory of the manual, not filed: C_f 130 ksi, m 4.84.
SN_B = (896.0, 4.84)
# The swing's heading. Square on, it is the way of travel. An oblique
# crossing meets one wheel at a time, and a single wheel's strike turns the
# base about its support's diagonal, so the swing turns up to 45 deg from
# the way of travel. ASSUMED as the worst heading a crossing can give.
OBLIQUE_DEG = 45
# The fatigue curve. ASSUMED: the Aluminum Design Manual's constant-amplitude
# curve for detail category A, plain base metal of any alloy, 6061-T6 among
# them: S_r = C_f N^(-1/m), and its constant-amplitude limit 70 MPa at
# 5 x 10^6 cycles, quoted from memory of the manual, not filed. A design
# curve in stress RANGE with no mean-stress correction; its limit is not
# taken, since each event's first swings exceed it. The window's mean stress
# is the mast's own lean, near nothing, so its ringing is fully reversed and
# its range is twice its amplitude; a strike on a dropout is one push, its
# range its peak.
SN_CF = 665.0                   # MPa, 96.5 ksi
SN_M = 6.85
SN_CAFL = (70.0, 5e6)           # MPa, cycles
# A 6061-T6 curve as the sensitivity, ASSUMED, quoted, not filed: Yahr's mean
# curve (ASME J. Pressure Vessel Technology, 1997), S_a = A / sqrt(N) + B MPa,
# halved on stress for design, so its design range is S_a.
YAHR = (14479.0, 96.5)
# The robot's life in crossings. ASSUMED: 20 threshold crossings each way a
# day - doorway sills and cable protectors on an office round - every day for
# ten years, every one taken in the worse direction; and a tenth and ten
# times that.
CROSS_EACH_WAY = 20
LIFE_DAYS = 365 * 10
LIFE_SPREAD = 10
LIFE = 2 * CROSS_EACH_WAY * LIFE_DAYS
# The axle's clamp in its slot: steel on 6061 at mu 0.2 on each of the
# dropout's two faces, and a nut factor of 0.2. ASSUMED, the values
# mast-foot-fixing takes for its own joint.
CLAMP_MU = 0.2
NUT_K = 0.2
# What the motor's drawing states of its tyre: rubber, "Tire hardness
# (shore A) 65 5". No stiffness and no shock rating.
TYRE_SHORE_A = (65.0, 5.0)

# Dropout widths to compare, along X: v2's 80, one between, and v3's.
WIDTHS = (80.0, 100.0, P.BRK_W)

# For the alternatives: the thicker stock tube, the same outside so the mast
# cover still fits; and the bore a window-less plug would need, ASSUMED as
# wide as the window, which no study has sized.
THICK_WALL = 3.0
PLUG_BORE = P.COL_WIN_W


# ------------------------------------------------------- the model's masses
def parts():
    """The model as (name, kg, x, z, bbox x, bbox z), part_mass.py's rule
    for every part it covers, as deck-load.py and fall-case.py read it."""
    with open(paths.PRINT_GEOMETRY) as f:
        pg = json.load(f)["parts"]
    out = []
    for n, p in pg.items():
        kg = part_mass.mass_of(n, p)
        kg = p["kg"] if kg is None else kg
        if kg > 0:
            out.append((n, kg, p["x"], p["z"], p["bbox"][0], p["bbox"][2]))
    return out


PARTS = parts()
MASS = P.ROBOT_KG
CG_X, CG_Z = P.CG_X_MM, P.CG_MM
# The pitch inertia about the CG, kg.m2: each part a point at its centroid,
# plus itself as a uniform block of its bounding box. ASSUMED, the block: a
# shell holds more than a solid of its size, and a sparse part less.
I_OWN = sum(kg * (bx ** 2 + bz ** 2) / 12.0
            for _n, kg, _x, _z, bx, bz in PARTS) / 1e6
I_CG = sum(kg * ((x - CG_X) ** 2 + (z - CG_Z) ** 2)
           for _n, kg, x, z, _bx, _bz in PARTS) / 1e6 + I_OWN
GYRATION = 1000.0 * math.sqrt(I_CG / MASS)                # mm

COL_TOP = P.HEAD_Z - P.COL_TOP_GAP
WIN_Z = P.COL_WIN_Z0            # the pin: the window's bottom edge


@contextlib.contextmanager
def column_wall(wall):
    """params.COL_WALL set to `wall` while column-stiffness's and
    mast-foot-fixing's section and mode functions run - they read it at call
    time - and put back after. Only an alternative's arithmetic asks another."""
    kept = P.COL_WALL
    P.COL_WALL = wall
    try:
        yield
    finally:
        P.COL_WALL = kept


def tube_area(wall):
    return P.COL_SIDE ** 2 - (P.COL_SIDE - 2.0 * wall) ** 2


def lumped(rows):
    """(kg, x, z, own pitch inertia about the CG kg.m2) of (kg, x, z, own)."""
    m = sum(r[0] for r in rows)
    x = sum(r[0] * r[1] for r in rows) / m
    z = sum(r[0] * r[2] for r in rows) / m
    return m, x, z, sum(r[0] * ((r[1] - x) ** 2 + (r[2] - z) ** 2) / 1e6
                        + r[3] for r in rows)


def bodies(wall):
    """The base and the mast, each lumped. The mast is the tube from the
    window up and everything the model puts above the LiDAR band, where the
    mast cover starts; the base is the rest. A wall other than the model's
    scales the tube's mass by its section."""
    base, mast = [], []
    for n, kg, x, z, bx, bz in PARTS:
        if n == "Column":
            kg *= tube_area(wall) / tube_area(P.COL_WALL)
            for lo, hi, into in ((P.COL_Z0, WIN_Z, base),
                                 (WIN_Z, COL_TOP, mast)):
                share = kg * (hi - lo) / (COL_TOP - P.COL_Z0)
                into.append((share, x, (lo + hi) / 2.0,
                             share * (hi - lo) ** 2 / 12.0 / 1e6))
        else:
            (mast if z >= P.MAST_COVER_Z0 else base).append(
                (kg, x, z, kg * (bx ** 2 + bz ** 2) / 12.0 / 1e6))
    return lumped(base), lumped(mast)


class Column:
    """The robot as the strike and the ring see it, for a column wall: the
    base and the mast, the mast's inertia about the pin, the column's first
    mode (column-stiffness.py's, the tube built in at the plug's upper cross
    bolts), and the height its ringing's inertia acts at."""

    def __init__(self, wall=P.COL_WALL):
        self.wall = wall
        self.base, self.mast = bodies(wall)
        m, x, z, i = self.mast
        self.kg = self.base[0] + m
        self.i_h = i + m * (x ** 2 + (z - WIN_Z) ** 2) / 1e6
        with column_wall(wall):
            self.hz = CS.frequency(P.HEAD_Z)
        self.w = 2.0 * math.pi * self.hz
        self.z_r = WIN_Z + 1000.0 * self.i_h / (m * (z - WIN_Z) / 1000.0)

    def scale(self, z):
        """The ringing's moment at height z over its moment at the window."""
        return (self.z_r - z) / (self.z_r - WIN_Z)


DRAWN = Column()
THICK = Column(THICK_WALL)


# ------------------------------------------------------------ the two pairs
class Pair:
    """A wheel pair in the way of travel's frame: s along the travel, mm."""

    def __init__(self, name, s, r):
        self.name, self.s, self.r = name, s, r


def way_sign(way):
    return 1.0 if way == "forward" else -1.0


def layout(way):
    """(the leading pair, the trailing pair, the CG's s) for a way of
    travel: s is X forward and -X in reverse. The casters' wheels trail
    behind their pivots as they roll."""
    sign = way_sign(way)
    casters = Pair("casters", sign * P.CASTER_F - P.CASTER_TRAIL, R_CASTER)
    tyres = Pair("tyres", sign * P.AXLE_X, R_TYRE)
    lead, trail = (casters, tyres) if way == "forward" else (tyres, casters)
    return lead, trail, sign * CG_X


def i_about(s_rel, z):
    """The pitch inertia about a point s_rel along the travel from the CG
    and at height z, kg.m2."""
    return I_CG + MASS * (s_rel ** 2 + (CG_Z - z) ** 2) / 1e6


# ------------------------------------------------- the base and its mast
def _solve(a, b):
    """a x = b, by elimination with partial pivoting."""
    n = len(b)
    m = [list(row) + [bb] for row, bb in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                for c in range(i, n + 1):
                    m[r][c] -= f * m[i][c]
    return [m[i][n] / m[i][i] for i in range(n)]


def _point(p, body):
    """The map from the chain's rates - the pin's s and z speeds, m/s, the
    base's pitch rate and the mast's, rad/s - to the velocity of the point
    p (s, z mm) on the base (body 2) or the mast (3); the pin at s 0."""
    rows = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]]
    rows[0][body] = -(p[1] - WIN_Z) / 1000.0
    rows[1][body] = p[0] / 1000.0
    return rows


@functools.lru_cache(maxsize=None)
def mass_matrix(col, way):
    """The chain's mass matrix in a way of travel's frame."""
    sign, mm = way_sign(way), [[0.0] * 4 for _ in range(4)]
    for (kg, x, z, i), body in ((col.base, 2), (col.mast, 3)):
        j = _point((sign * x, z), body)
        for a in range(4):
            for b in range(4):
                mm[a][b] += kg * (j[0][a] * j[0][b] + j[1][a] * j[1][b])
        mm[body][body] += i
    return tuple(tuple(row) for row in mm)


def _row(p, d):
    """The constraint row: point p on the base's velocity along d."""
    j = _point(p, 2)
    return [d[0] * j[0][k] + d[1] * j[1][k] for k in range(4)]


@functools.lru_cache(maxsize=None)
def strike(col, way, wheel, normal, other_s, v_n, locked=False):
    """A plastic strike on the wheel centre `wheel` (s, z mm, on the base)
    along the unit normal at normal speed v_n, the other pair's contact on
    the floor at s = other_s, rolling free and pressing only down; the mast
    free to turn at the window, or locked to the base. Returns: the
    effective mass along the normal, kg; the base's pitch rate change,
    rad/s, positive lifting the leading end; the mast's lag, its own change
    less the base's; the speed the robot loses once its mast follows, m/s;
    and whether the other pair lifts."""
    mm = mass_matrix(col, way)
    rows, targets = [_row(wheel, normal)], [v_n]
    if locked:
        rows.append([0.0, 0.0, -1.0, 1.0])
        targets.append(0.0)
    held = True
    for held in (True, False):
        g = rows + ([_row((other_s, 0.0), (0.0, 1.0))] if held else [])
        t = targets + ([0.0] if held else [])
        mg = [_solve(mm, r) for r in g]
        a = [[sum(r[k] * c[k] for k in range(4)) for c in mg] for r in g]
        lam = _solve(a, t)
        if not held or lam[-1] >= 0.0:
            break
    dq = [sum(l * c[k] for l, c in zip(lam, mg)) for k in range(4)]
    return dict(m=lam[0] / v_n, rate=dq[2], lag=dq[3] - dq[2],
                du=lam[0] * normal[0] / col.kg, lifts=not held)


@functools.lru_cache(maxsize=None)
def ring_pivots(col, way):
    """The share of the held base's ringing moment the column reaches as it
    rings, sqrt(I_red / I_h), I_red the inertia its spring sees: with the
    base free, pivoting on one pair's contact, and on both."""
    mm = mass_matrix(col, way)
    lead, trail, _cg = layout(way)
    e = [0.0, 0.0, -1.0, 1.0]

    def share(on):
        g = [_row((p.s, 0.0), (0.0, 1.0)) for p in on]
        x = _solve(mm, e)
        val = sum(a * b for a, b in zip(e, x))
        if g:
            mg = [_solve(mm, r) for r in g]
            a = [[sum(r[k] * c[k] for k in range(4)) for c in mg] for r in g]
            b = [sum(r[k] * x[k] for k in range(4)) for r in g]
            ab = _solve(a, b)
            val -= sum(p * q for p, q in zip(b, ab))
        return math.sqrt(1.0 / val / col.i_h)
    return {"free": share([]), lead.name: share([lead]),
            trail.name: share([trail]), "both": share([lead, trail]),
            "held": 1.0}


def ring(col, way, support):
    """The ring share for a support: free, held, or pivoting on one pair -
    'most' the pair that lets the column swing hardest, 'least' the other."""
    r = ring_pivots(col, way)
    if support in ("most", "least"):
        pick = max if support == "most" else min
        return pick(r["tyres"], r["casters"])
    return r[support]


@functools.lru_cache(maxsize=None)
def pulse_share(t_q, w):
    """The share of the impulsive bound an undamped mode at w rad/s reaches
    under a quarter sine t_q s long: a contact's compression, which a
    plastic strike ends at its deepest."""
    n, om = 200, math.pi / (2.0 * t_q)
    taus = [(k + 0.5) * t_q / n for k in range(n)]
    f = [math.sin(om * t) for t in taus]
    c = sum(fi * math.cos(w * t) for fi, t in zip(f, taus))
    s = sum(fi * math.sin(w * t) for fi, t in zip(f, taus))
    return math.hypot(c, s) / sum(f)


def per_alpha(col, way, pivot):
    """The window's quasi-static moment, N.m, per rad/s2 of the base's pitch
    about a pivot (s, z mm): the mast thrown on its lever above the window,
    and turned about its own centre."""
    m, x, z, i = col.mast
    s = way_sign(way) * x
    return i + m * ((z - pivot[1]) * (z - WIN_Z) + (s - pivot[0]) * s) / 1e6


def pair_k(name):
    """A pair's contact stiffness a wheel, all in: (soft, stiff) N/mm."""
    return TYRE_EFF if name == "tyres" else CASTER_K


def ring_cycles():
    """How many full swings at its first one a mode ringing down at ZETA is
    worth, by Miner's rule on the category A curve's slope."""
    return 1.0 / (1.0 - math.exp(-2.0 * math.pi * ZETA * SN_M))


# The power-law curves, (C_f MPa, m): the ADM's category A, and its B.
POWER_CURVES = {"adm": (SN_CF, SN_M), "adm B": SN_B}


def cycles_to(range_mpa, curve="adm"):
    """A fatigue curve: cycles to failure at a stress range."""
    if curve in POWER_CURVES:
        cf, m = POWER_CURVES[curve]
        return (cf / range_mpa) ** m
    a, b = YAHR
    return (a / (range_mpa - b)) ** 2 if range_mpa > b else float("inf")


def allowable(cycles):
    """The category A curve: the stress range allowed for a number of cycles."""
    return SN_CF * cycles ** (-1.0 / SN_M)


# ------------------------------------------------- the dropout's structure
def structure_k():
    """The bare structure behind a drive tyre's contact, N/mm at the tyre:
    the cross-bar's arm, a cantilever from the stem's edge to the plate's
    mid-plane carrying the force and its moment on BRK_ARM; and the plate
    bending out of its plane between the axle and its tabs. Plain beams:
    (bar, plate, the two in series)."""
    arm = P.BRK_ARM
    span = P.TRACK / 2.0 - arm - P.SPINE_STEM_W / 2.0
    ei = E_AL * P.SPINE_W * P.SPINE_T ** 3 / 12.0
    bar = (span ** 3 / 3.0 + arm * span ** 2 / 2.0
           + (span ** 2 / 2.0 + arm * span) * arm) / ei
    plate = arm ** 2 * (P.SPINE_Z0 - P.AXLE_Z) / (
        E_AL * P.BRK_W * P.BRK_T ** 3 / 12.0)
    return 1.0 / bar, 1.0 / plate, 1.0 / (bar + plate)


def series(*ks):
    return 1.0 / sum(1.0 / k for k in ks)


K_BAR, K_PLATE, K_STRUCT = structure_k()
TYRE_EFF = (series(TYRE_K[0] * PROTECTOR_SHARE, K_STRUCT),
            series(TYRE_K[1], K_STRUCT))


# ------------------------------------------------------------- the obstacle
def features(r):
    """The wheel centre's path over the protector, for a wheel of radius r,
    in order: its two concave kinks, where the path's slope jumps up and the
    wheel strikes, and its two convex arcs round the crests, where the path
    curves down. s 0 is the near foot."""
    b, t, a = P.STEP_BEVEL, P.STEP_TOP, RAMP
    return [dict(kind="kink", at=-r * math.tan(a / 2), slope=math.tan(a)),
            dict(kind="arc", at=b - r * math.sin(a), to=b, corner=b,
                 slope_in=math.tan(a), slope=0.0),
            dict(kind="arc", at=b + t, to=b + t + r * math.sin(a),
                 corner=b + t, slope_in=0.0, slope=-math.tan(a)),
            dict(kind="kink", at=END + r * math.tan(a / 2), slope=0.0)]


def centre_z(s, r):
    """The wheel centre's height over the protector at s, mm, and the unit
    normal from where it touches to its centre."""
    b, t = P.STEP_BEVEL, P.STEP_TOP
    poly = [(-1e4, 0.0), (0.0, 0.0), (b, H), (b + t, H), (END, 0.0),
            (1e4, 0.0)]
    best = (-1e9, (0.0, 1.0))
    for (s0, z0), (s1, z1) in zip(poly, poly[1:]):
        ln = math.hypot(s1 - s0, z1 - z0)
        ns, nz = -(z1 - z0) / ln, (s1 - s0) / ln
        foot = s - r * ns
        if s0 - 1e-9 <= foot <= s1 + 1e-9:
            z = z0 + (z1 - z0) * (foot - s0) / (s1 - s0) + r * nz
            if z > best[0]:
                best = (z, (ns, nz))
    for sv, zv in poly[1:-1]:
        if abs(s - sv) < r:
            dz = math.sqrt(r * r - (s - sv) ** 2)
            if zv + dz > best[0] + 1e-9:
                best = (zv + dz, ((s - sv) / r, dz / r))
    return best


def slope(s, r):
    """The wheel centre path's slope at s."""
    e = 0.01
    return (centre_z(s + e, r)[0] - centre_z(s - e, r)[0]) / (2 * e)


def gravity_reach(pair, other, cg_s):
    """How fast gravity alone can pull the pair's wheel down, m/s2: the
    body pitching about the other pair's axle, which rolls."""
    lh = abs(pair.s - other.s) / 1000.0
    i_p = i_about(other.s - cg_s, other.r)
    return lh * MASS * G * abs(cg_s - other.s) / 1000.0 / i_p


@functools.lru_cache(maxsize=None)
def walk(way, v, which):
    """One pair over the protector at v: the leading pair (which 0), or the
    trailing one (which 1), the other pair on the floor. Returns a dict:

        events   each strike, (what, s mm, normal speed m/s, the normal,
                 the pitch rate the floor's shape asks rad/s)
        steps    each change of pitch acceleration where the path curves
                 down, (what, s, the step rad/s2)
        flights  (where it left, where it landed, the most lift mm, s aloft)
        lift     the most the pair rose, mm
        pair, other, lh mm, reach m/s2
    """
    lead, trail, cg_s = layout(way)
    pair, other = (lead, trail) if which == 0 else (trail, lead)
    lh = abs(pair.s - other.s)
    reach = gravity_reach(pair, other, cg_s)
    r = pair.r
    out = dict(events=[], steps=[], flights=[], lift=0.0, pair=pair,
               other=other, lh=lh, reach=reach)

    def hit(what, s, rise_before, rise_after, onto=None):
        """A strike at s; at a kink the wheel goes onto a surface of slope
        `onto`, whose normal is the strike's."""
        _z, n = centre_z(s, r)
        if onto is not None:
            n = (-math.sin(math.atan(onto)), math.cos(math.atan(onto)))
        v_n = -(v * n[0] + rise_before * n[1])
        asked = (rise_after - rise_before) / (lh / 1000.0)
        out["events"].append((what, s, v_n, n, asked))

    def above(t):
        """How far the flying wheel stands above the floor's path at t."""
        z = lift_0 + 1000.0 * (rise_0 * t - 0.5 * reach * t * t)
        return z - (centre_z(s_0 + v * 1000.0 * t, r)[0] - r)

    def fly(s, lift, rise):
        nonlocal s_0, lift_0, rise_0
        s_0, lift_0, rise_0 = s, lift, rise
        t, dt = 1e-3, 2e-4
        while above(t) > 0.0:
            t += dt
            if t > 3.0:
                raise RuntimeError("the %s never landed" % pair.name)
        lo, hi = t - dt, t
        for _ in range(40):
            mid = (lo + hi) / 2.0
            lo, hi = (mid, hi) if above(mid) > 0.0 else (lo, mid)
        t = hi
        # the highest it rose: at its peak, or where it left
        t_top = min(max(rise / reach, 0.0), t)
        top = lift + 1000.0 * (rise * t_top - 0.5 * reach * t_top ** 2)
        return s + v * 1000.0 * t, rise - reach * t, top, t

    s_0 = lift_0 = rise_0 = 0.0

    feats = features(r)
    rise = v * feats[0]["slope"]
    hit("the foot", feats[0]["at"], 0.0, rise, feats[0]["slope"])
    s, i = feats[0]["at"], 1
    while i < len(feats):
        f = feats[i]
        i += 1
        if f["kind"] == "kink":
            hit("the far foot", f["at"], rise, v * f["slope"], f["slope"])
            s, rise = f["at"], v * f["slope"]
            continue
        # an arc: the downward pull it asks at each point from where the
        # wheel is, against gravity's; it leaves where the first one fails
        start = max(f["at"], s)
        left = None
        for k in range(401):
            x = start + (f["to"] - start) * k / 400.0
            cos_psi = math.sqrt(max(r * r - (x - f["corner"]) ** 2,
                                    1e-12)) / r
            ask = v * v / (r / 1000.0 * cos_psi ** 3)
            if k == 0:
                first = ask
            if ask > reach:
                left = x
                break
        if left is None:
            out["steps"].append(("follows", start, first / (lh / 1000.0)))
            s, rise = f["to"], v * f["slope"]
            out["lift"] = max(out["lift"], centre_z(s, r)[0] - r)
            continue
        lift = centre_z(left, r)[0] - r
        rise = v * (f["slope_in"] if left == f["at"] else slope(left, r))
        out["steps"].append(("leaves", left, reach / (lh / 1000.0)))
        x, vz, top, t_air = fly(left, lift, rise)
        out["flights"].append((left, x, top, t_air))
        out["lift"] = max(out["lift"], top)
        rise_on = v * slope(x, r)
        if x < P.STEP_BEVEL + P.STEP_TOP:
            where = "the landing on top"
        elif x < END:
            where = "the landing on the far ramp"
        else:
            where = "the landing past it"
        hit(where, x, vz, rise_on)
        s, rise = x, rise_on
        # carry on from where it landed, past every feature behind it
        while i < len(feats) and feats[i].get("to", feats[i]["at"]) <= x:
            i += 1
    return out


def crossing(way, v):
    """Both pairs over the protector, the leading one first."""
    return [walk(way, v, which) for which in (0, 1)]


def edge_events(way, v):
    """Each pair meeting a square edge at v: (pair, other pair, normal speed
    m/s, the normal, the pitch rate the edge's arc asks at once rad/s)."""
    lead, trail, _cg = layout(way)
    out = []
    for pair, other in ((lead, trail), (trail, lead)):
        r = pair.r
        phi = math.acos((r - H) / r)
        lh = abs(pair.s - other.s)
        out.append((pair, other, v * math.sin(phi),
                    (-math.sin(phi), math.cos(phi)),
                    v * math.tan(phi) / (lh / 1000.0)))
    return out


def struck(col, way, pair, other, n, v_n, locked=False):
    """The strike on a pair's wheel centre, standing on its own radius."""
    return strike(col, way, (pair.s, pair.r), tuple(n), other.s, v_n, locked)


def pitch(lift, lh):
    """The body's pitch, deg, with one pair lifted that far."""
    return math.degrees(math.asin(lift / lh))


def nose(way, which):
    """Which way the nose goes when that pair rises."""
    return "up" if (which == 0) == (way == "forward") else "down"


def sim_crossings(path=SIM_RECORD):
    """v3's sim over the step and the protector, READ from rear-drive.py's
    recording: {"peak" or "capped": (the torque a motor was held to, N.m,
    {"protector, forward": {m/s: (what happened, the most the nose rose and
    fell, whole deg)}})}, "capped" being the driver capped to keep the pack
    inside 2C. What happened is "over", "goes over" or "held at the ...",
    and a held crossing's pitches are None, as it prints none."""
    blocks, rows, speeds = {}, None, None
    with open(path, encoding="utf-8") as f:
        for line in f:
            text = line.strip()
            if (text.startswith(("the motors at their", "the driver capped"))
                    and text.endswith(":")):
                rows, speeds = {}, None
                held = float(re.search(r"([\d.]+) N\.m", text).group(1))
                kind = "peak" if text.startswith("the motors") else "capped"
                blocks[kind] = (held, rows)
            elif rows is None:
                continue
            elif not text:
                rows = None
            elif speeds is None:
                speeds = [float(v) for v in re.findall(r"(\d+\.\d+) m/s", text)]
            else:
                cells = _SIM_CELL.findall(text)
                if not cells or len(cells) != len(speeds):
                    raise SystemExit("a crossing row changed shape in %s: %s"
                                     % (path, text))
                label = text[:_SIM_CELL.search(text).start()].strip()
                rows[label] = {
                    v: (what, int(up) if up else None,
                        int(down) if down else None)
                    for v, (what, up, down, _torque) in zip(speeds, cells)}
    if set(blocks) != {"peak", "capped"}:
        raise SystemExit("no crossing tables in %s" % path)
    return blocks


# ---------------------------------------------------- section 2: the column
def event_moments(col, way, v, support, bounce=0.0, stiff=True):
    """Every event of a crossing at the window, as (pair, what, its moment's
    amplitude N.m). A strike: the mast's lag times the column's I_h w_n, the
    swing if the base were held, times its share as the base is supported,
    the pulse's share at the pair's stiff or soft end, and the bounce. A
    step: the mode swings about its new rest by the step's own moment."""
    out = []
    share = ring(col, way, support)
    for walked in crossing(way, v):
        pair, other = walked["pair"], walked["other"]
        k = pair_k(pair.name)[1 if stiff else 0]
        for what, _s, v_n, n, _a in walked["events"]:
            st = struck(col, way, pair, other, n, v_n)
            t_q = 0.5 * math.pi * math.sqrt(st["m"] / (2.0 * k * 1000.0))
            out.append((pair.name, what, col.i_h * col.w * abs(st["lag"])
                        * share * pulse_share(t_q, col.w) * (1.0 + bounce)))
        for what, _s, alpha in walked["steps"]:
            out.append((pair.name, "step: " + what,
                        per_alpha(col, way, (other.s, other.r)) * alpha))
    return out


class Raiser:
    """A stress raiser in the column: its section's cuts, the points on its
    outside where it peaks, its height, its fatigue factors and the fatigue
    curve it is read on."""

    def __init__(self, name, z, cuts, points, kf, wall=P.COL_WALL,
                 curve="adm"):
        self.name, self.z, self.kf, self.curve = name, z, kf, curve
        with column_wall(wall):
            _a, xb, yb, ixx, iyy, ixy = MFF.tube_section(cuts)
        assert abs(ixy) < 1e-6 * iyy

        def per(deg):
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            return max(1000.0 * abs(c * (x - xb) / iyy + s * (y - yb) / ixx)
                       for x, y in points)
        self.square = per(0)
        self.oblique, self.worst_deg = max(
            (per(k), k) for k in range(OBLIQUE_DEG + 1))

    def per_nm(self, col, case):
        """The peak stress, MPa, per N.m of the ringing's moment at the
        window: the nominal at its points, at its factor and its height."""
        nominal = self.oblique if case["oblique"] else self.square
        kf = self.kf.get(case["kf"], self.kf["high"])
        return nominal * kf * col.scale(self.z)


PLAIN_KF = {"low": 1.0, "best": 1.0, "high": 1.0}
WINDOWS = {        # a window's name, its face, its height and its factors
    "front": ("round hole", "+x", WIN_Z, KF_WINDOW),
    "square": ("square corners", "+x", WIN_Z, KF_SQUARE),
    "side": ("side hole", "+y", WIN_Z, KF_WINDOW)}


def raisers(wall, window, kf_hole=KF_HOLE, holes_on_b=False):
    """A column's raisers: its window - 'front', the drawn round hole;
    'square', square corners in its place; 'side', the round hole turned
    into a side face; or None - then the upper cross-bolt holes, which every
    one keeps, and the tube above the plug; or 'plain', that tube alone.
    kf_hole is the holes' factor, a dict or one figure; holes_on_b reads them
    instead on the gross section, on the ADM's category B."""
    h, w = P.COL_SIDE / 2.0, P.COL_WIN_W / 2.0
    corners = [(sx * h, sy * h) for sx in (1, -1) for sy in (1, -1)]
    plain = Raiser("plain tube, Z %.0f" % P.COL_FREE_Z0, P.COL_FREE_Z0, [],
                   corners, PLAIN_KF, wall)
    if window == "plain":
        return [plain]
    if not isinstance(kf_hole, dict):
        kf_hole = dict.fromkeys(("low", "best", "high"), kf_hole)
    off, d = P.PLUG_CROSS_OFF, MFF.CROSS["clear"]
    edges = (off - d / 2.0, off + d / 2.0)
    out = []
    for name, z, faces, pts in (
            ("front/rear holes", P.PLUG_Z_X[1], ("+x", "-x"),
             [(sx * h, sy * e) for sx in (1, -1) for sy in (1, -1)
              for e in edges]),
            ("side holes", P.PLUG_Z_Y[1], ("+y", "-y"),
             [(sx * e, sy * h) for sx in (1, -1) for sy in (1, -1)
              for e in edges])):
        name = "%s, Z %.0f" % (name, z)
        out.append(Raiser(name, z, [], corners, PLAIN_KF, wall, "adm B")
                   if holes_on_b else
                   Raiser(name, z, MFF.holes(faces), pts, kf_hole, wall))
    out.append(plain)
    if window is None:
        return out
    name, face, z, kf = WINDOWS[window]
    pts = [(h, w), (h, -w)] if face == "+x" else [(w, h), (-w, h)]
    return [Raiser(name, z, [(face, 0.0, P.COL_WIN_W)], pts, kf, wall)] + out


def case(support, kf, bounce=0.0, oblique=False):
    return dict(support=support, kf=kf, bounce=bounce, oblique=oblique)


# The best estimate is a band: the base pivoting on one pair or the other as
# the column rings, the factors' best, square on, plastic. The range's ends:
# the stiffer pivot, the high factor, the bounce and the worst heading; and
# the base free, the low factor, square on, plastic.
BEST_LO = case("most", "best")
BEST_HI = case("least", "best")
RANGE_LO = case("most", "high", BOUNCE[1], True)
RANGE_HI = case("free", "low")
BOUND = case("held", "bound")


def stress_margin(ranges, life, curve):
    """The factor on every range at which Miner's sum over `life` crossings
    reaches 1, each range ringing down at ZETA from its first swing; and the
    life in crossings at the ranges as they are."""
    decay = math.exp(-2.0 * math.pi * ZETA)

    def damage(f):
        d = 0.0
        for r0 in ranges:
            r = f * r0
            for _ in range(150):
                d += 1.0 / cycles_to(r, curve)
                r *= decay
        return d
    d1 = damage(1.0)
    if curve in POWER_CURVES:
        m = POWER_CURVES[curve][1]
        return (1.0 / (life * d1)) ** (1.0 / m), 1.0 / d1
    lo, hi = 1e-3, 1e3
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if damage(mid) * life < 1.0 else (lo, mid)
    return lo, (1.0 / d1 if d1 > 0 else float("inf"))


def margin(col, rs, cs, v, life=LIFE, curve=None):
    """The worse way and raiser at v: a dict of the margin on stress at
    `life` crossings, the life in crossings, the way, the raiser, its
    equivalent range MPa and its cycles a crossing on the category A
    curve. Each raiser is read on its own curve, unless `curve` names one
    for all."""
    worst = None
    for way in WAYS:
        ms = event_moments(col, way, v, cs["support"], cs["bounce"])
        for r in rs:
            per = r.per_nm(col, cs)
            ranges = [2.0 * m * per for _p, _w, m in ms if m > 0]
            f, life_x = stress_margin(ranges, life, curve or r.curve)
            if worst is None or f < worst["margin"]:
                n = ring_cycles() * len(ranges)
                s_eq = (sum(ring_cycles() * rg ** SN_M for rg in ranges)
                        / n) ** (1.0 / SN_M)
                worst = dict(margin=f, life=life_x, way=way, raiser=r.name,
                             s_eq=s_eq, n=n)
    return worst


def speed_for(col, rs, cs, life=LIFE, curve=None):
    """The crossing speed, m/s, at which the worse way and raiser just meet
    the life: arithmetic on assumptions, not a limit."""
    lo, hi = 0.01, V_CAP
    if margin(col, rs, cs, hi, life, curve)["margin"] >= 1.0:
        return hi
    for _ in range(16):
        mid = (lo + hi) / 2.0
        if margin(col, rs, cs, mid, life, curve)["margin"] >= 1.0:
            lo = mid
        else:
            hi = mid
    return lo


# -------------------------------------------- section 3: the dropout strike
def strike_force(v_n, m_eff, k, wheels=1):
    """The strike's peak at one wheel, N: the spring's at its deepest, the
    pair's effective mass behind one wheel (wheels 1), or behind both,
    sharing it (2), each at k N/mm."""
    return v_n * math.sqrt(k * 1000.0 * m_eff / wheels)


def tyre_strikes(v):
    """Every strike on the drive tyres over the protector, then at a square
    edge: (obstacle, way, what, normal speed m/s, the normal in X and Z,
    the mass with the mast free kg, with it locked kg)."""
    out = []
    for way in WAYS:
        sign = way_sign(way)
        for walked in crossing(way, v):
            pair, other = walked["pair"], walked["other"]
            if pair.name != "tyres":
                continue
            for what, _s, v_n, n, _a in walked["events"]:
                free = struck(DRAWN, way, pair, other, n, v_n)
                lock = struck(DRAWN, way, pair, other, n, v_n, True)
                out.append(("bevel", way, what, v_n, (sign * n[0], n[1]),
                            free["m"], lock["m"]))
    for way in WAYS:
        sign = way_sign(way)
        for pair, other, v_n, n, _a in edge_events(way, v):
            if pair.name == "tyres":
                free = struck(DRAWN, way, pair, other, n, v_n)
                lock = struck(DRAWN, way, pair, other, n, v_n, True)
                out.append(("square", way, "the edge", v_n,
                            (sign * n[0], n[1]), free["m"], lock["m"]))
    return out


# spine-loads' joint arithmetic, taken at BRK_ARM whatever lever it uses
JOINT_LEVER = 1000.0 * SL.joint_couple(1.0)[0]


def dropout_members(fx, fz, width=P.BRK_W):
    """Each member's margin under a force on one tyre - fx along X, fz up -
    at the tyre's centre plane, BRK_ARM from its dropout's mid-plane, the
    plate `width` along X. Yield, or proof for the bolts."""
    t = P.BRK_T
    slot = P.AXLE_FLAT + 2 * P.SLOT_FIT
    m_x = abs(fz) * P.BRK_ARM                     # N.mm, about X
    m_z = abs(fx) * P.BRK_ARM                     # N.mm, about Z
    plate = m_x / (width * t * t / 6.0)
    plate_net = m_x / ((width - slot) * t * t / 6.0)
    # in its plane: the horizontal part, at the axle, bends the plate's
    # section at the tabs' root across its width
    in_plane = abs(fx) * (P.SPINE_Z0 - P.AXLE_Z) / (t * width ** 2 / 6.0)
    # the two tabs stand half the plate's width apart (drive.tab_x)
    tab_y = m_z / (width / 2.0) / (P.TAB_W * P.SPINE_T) if fx else 0.0
    chord = 2 * math.sqrt((P.AXLE_THREAD_D / 2) ** 2 - (P.AXLE_FLAT / 2) ** 2)
    flats = abs(fx) / (chord * t)
    tabs_x = abs(fx) / (P.TAB_N * t * P.SPINE_T)
    _mj, couple, tabs_bear, leg = SL.joint_couple(
        abs(fz) * P.BRK_ARM / JOINT_LEVER)
    # the row bounds the leg's other ways, at its root and across its
    # spot-faced bolts (spine-loads' leg_ways); should one pass it, it rules
    leg *= max(1.0, *SL.leg_ways())
    proof = CDF.PROOF_MPA * P.ISO_METRIC[P.TIE_BOLT_M]["As"]
    arm = P.TRACK / 2.0 - P.SPINE_STEM_W / 2.0
    bar_bend = abs(fz) * arm / (P.SPINE_W * P.SPINE_T ** 2 / 6.0)
    bar_twist = (abs(fx) * (P.SPINE_Z0 + P.SPINE_T / 2.0 - P.AXLE_Z)
                 * P.SPINE_T / SL.torsion_j(P.SPINE_W, P.SPINE_T))
    bar = math.sqrt(bar_bend ** 2 + 3.0 * bar_twist ** 2)

    def mg(s):
        return YIELD / s if s > 0 else float("inf")
    return [("dropout plate, out of plane", mg(plate)),
            ("  the same at the slot", mg(plate_net)),
            ("dropout plate, in its plane", mg(in_plane)),
            ("tabs bearing across Y", mg(tab_y)),
            ("axle flats bearing in the slot", mg(flats)),
            ("tabs bearing along X", mg(tabs_x)),
            ("tabs in the joint's couple", mg(tabs_bear)),
            ("tie bracket's upright leg", mg(leg)),
            ("tie bolts, tension on proof", proof / (couple / 2.0)),
            ("cross-bar at the stem's edge", mg(bar))]


BAR = "cross-bar at the stem's edge"


def bar_life(v, k, wheels, locked=False):
    """The bare cross-bar's life in crossings over the protector, its worse
    way: each strike on a tyre one push, its range its peak, Miner's rule on
    the category A curve. Also the largest range a strike, MPa."""
    worst = None
    for way in WAYS:
        d, top = 0.0, 0.0
        for kind, w, _what, v_n, n, free, lock in tyre_strikes(v):
            if kind != "bevel" or w != way:
                continue
            f = strike_force(v_n, lock if locked else free, k, wheels)
            s = YIELD / dict(dropout_members(f * n[0], f * n[1]))[BAR]
            top = max(top, s)
            d += 1.0 / cycles_to(s)
        if worst is None or 1.0 / d < worst[0]:
            worst = (1.0 / d, top, way)
    return worst


def bar_speed(k, wheels):
    """The crossing speed, m/s, at which the bare bar's strikes just meet
    the assumed life."""
    lo, hi = 0.01, V_CAP
    if bar_life(hi, k, wheels)[0] >= LIFE:
        return hi
    for _ in range(30):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if bar_life(mid, k, wheels)[0] >= LIFE else (lo, mid)
    return lo


def life_text(life):
    """A life in crossings as printed: whole, or under one."""
    return "%10.0f" % life if life >= 1.0 else "%10s" % "< 1"


# ------------------------------- section 5: the decision and its alternatives
def static_margins(wall, window, bore=0.0):
    """The column's sections from the plug up, as mast-foot-fixing takes
    them, over every heading in the design case and under the shove:
    (section, design margin, shove margin), the spigot last."""
    sections = [("the tube above the plug", P.COL_FREE_Z0, []),
                ("front and rear holes", P.PLUG_Z_X[1],
                 MFF.holes(("+x", "-x"))),
                ("side holes", P.PLUG_Z_Y[1], MFF.holes(("+y", "-y")))]
    if window:
        _name, face, z, _kf = WINDOWS[window]
        sections.append(("the window", z, [(face, 0.0, P.COL_WIN_W)]))
    rows = []
    with column_wall(wall):
        for name, z, cuts in sections:
            d, s = (YIELD / MFF.peak_stress(cuts, MFF.moment_nmm(push, z))[0]
                    for _n, push in MFF.CASES)
            rows.append((name, d, s))
    a = P.COL_SIDE - 2.0 * wall - 2.0 * P.SPIGOT_FIT
    z_sq = ((a ** 4 / 12.0 - math.pi * bore ** 4 / 64.0)
            / (a / math.sqrt(2.0)))           # across its diagonal
    d, s = (YIELD * z_sq / MFF.moment_nmm(push, P.COL_Z0)
            for _n, push in MFF.CASES)
    rows.append(("the spigot at the flange", d, s))
    return rows


# ADR-0035's column first, then each alternative to it: (name, what it is,
# wall, window, the plug's bore).
ALTERNATIVES = (
    ("as drawn", "the round hole in the front face, known thresholds "
     "crossed slowly (ADR-0035)", P.COL_WALL, "front", 0.0),
    ("square", "square corners, R%.0f, in the hole's place" % SQUARE_CORNER_R,
     P.COL_WALL, "square", 0.0),
    ("side hole", "the round hole turned into a side face", P.COL_WALL,
     "side", 0.0),
    ("no window", "no window: the cables down a bore through the plug",
     P.COL_WALL, None, PLUG_BORE),
    ("3 mm", "a 40 x 40 x 3 tube, the round hole in front", THICK_WALL,
     "front", 0.0),
    ("3 mm, side", "a 40 x 40 x 3 tube, the round hole in a side face",
     THICK_WALL, "side", 0.0))


def _wrap(text, width=68):
    out, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    return out + ([line] if line else [])


def main():
    lead_f, trail_f, _c = layout("forward")
    lead_r, trail_r, _c = layout("reverse")
    lh_f, lh_r = abs(lead_f.s - trail_f.s), abs(lead_r.s - trail_r.s)
    print("THE CROSSING")
    print("-" * 72)
    print("  v3 at %.2f m/s, decisions.CRUISE_CAP_MS: the commanded cap, not a"
          % V_CAP)
    print("  safe speed. The obstacle is the bevelled cable protector,")
    print("  %.0f mm high on %.0f mm ramps, %.1f deg, with a %.0f mm top, ASSUMED"
          % (H, P.STEP_BEVEL, math.degrees(RAMP), P.STEP_TOP))
    print("  (ADR-0031); a square %.0f mm edge is the comparison." % H)
    print("  the drive tyres R%.1f at X %+.0f; the casters' wheels R%.0f, one"
          % (R_TYRE, P.AXLE_X, R_CASTER))
    print("  %.0f mm trail behind their pivots at X %+.0f: X %+.0f forward and"
          % (P.CASTER_TRAIL, P.CASTER_F, P.CASTER_F - P.CASTER_TRAIL))
    print("  X %+.0f in reverse, so the pairs stand %.0f mm apart forward and"
          % (P.CASTER_F + P.CASTER_TRAIL, lh_f))
    print("  %.0f in reverse." % lh_r)
    print("  the robot %.2f kg, CG X %+.2f, Z %.1f (params.py); its pitch"
          % (MASS, CG_X, CG_Z))
    print("  inertia about the CG %.2f kg.m2 from the model's parts, %.2f of"
          % (I_CG, I_OWN))
    print("  it the parts' own, each taken as a block of its box, ASSUMED: a")
    print("  radius of gyration of %.0f mm, most of it the mast's." % GYRATION)
    bm, bx, bz, bi = DRAWN.base
    mm_, _mx, mz, _mi = DRAWN.mast
    print("  split at the cable window, Z %.0f: the base %.2f kg, CG X %+.1f,"
          % (WIN_Z, bm, bx))
    print("  Z %.1f, %.2f kg.m2 about its own CG; the mast above it %.2f kg,"
          % (bz, bi, mm_))
    print("  CG Z %.0f, %.2f kg.m2 about the window." % (mz, DRAWN.i_h))

    # ----------------------------------------------------------------- 1
    print("")
    print("1. THE BODY'S MOTION")
    print("-" * 72)
    print("  a. WHAT THE GEOMETRY ASKS, at %.2f m/s held constant. Each pair's"
          % V_CAP)
    print("  wheel centre follows the floor offset by its radius while the")
    print("  other pair stays on the floor, so the body pitches about the other")
    print("  pair's axle. Up a ramp the rate is constant and the acceleration")
    print("  nothing; at a foot, where the path kinks up, the rate jumps at")
    print("  once - an impulse of pitch acceleration; round a crest the path")
    print("  curves down, and the wheel stays on it only while gravity can")
    print("  pull it down that fast.")
    print("")
    print("  %-18s %9s %8s %8s %9s %8s %8s"
          % ("way, pair", "on top", "foot", "crest", "gravity", "edge",
             "edge"))
    print("  %-18s %9s %8s %8s %9s %8s %8s"
          % ("", "deg", "rad/s", "m/s2", "m/s2", "rad/s", "m/s2"))
    for way in WAYS:
        for which in (0, 1):
            w = walk(way, V_CAP, which)
            pr, lh, r = w["pair"], w["lh"], w["pair"].r
            phi = math.acos((r - H) / r)
            print("  %-18s %6.2f %-2s %8.3f %8.1f %9.2f %8.3f %8.1f"
                  % ("%s, %s" % (way, pr.name), pitch(H, lh), nose(way, which),
                     V_CAP * math.tan(RAMP) / (lh / 1000.0),
                     V_CAP ** 2 / (r / 1000.0 * math.cos(RAMP) ** 3),
                     w["reach"], V_CAP * math.tan(phi) / (lh / 1000.0),
                     V_CAP ** 2 / (r / 1000.0 * math.cos(phi) ** 3)))
    print("")
    print("  'on top' is the pitch with the pair on the protector's top, H / L;")
    print("  'foot' the rate its foot asks at once, v tan a / L. 'crest' is the")
    print("  downward acceleration the crest asks of the wheel centre where its")
    print("  arc starts, v^2 / (r cos^3 a), and 'gravity' the most gravity alone")
    print("  gives it, the body pitching about the other pair's axle. 'edge' is")
    print("  the same pair for a square edge, met at the angle whose cosine is")
    print("  (r - h) / r. Every crest and every edge asks more than gravity")
    print("  gives, so at %.2f m/s every pair leaves the protector at its crest"
          % V_CAP)
    print("  and flies.")

    print("")
    print("  b. THE STRIKE. The pitch rate at the foot cannot jump with no")
    print("  force: the strike is what changes the body's momentum. Plastic,")
    print("  the other pair rolling free and pressing only down, the mast free")
    print("  to turn at the window or locked to the base:")
    print("")
    print("    %-34s %6s %6s %6s %6s %5s %6s %5s %6s"
          % ("way, pair, event", "normal", "asked", "base", "lag", "mass",
             "locked", "mass", "speed"))
    print("    %-34s %6s %6s %6s %6s %5s %6s %5s %6s"
          % ("", "m/s", "rad/s", "rad/s", "rad/s", "kg", "rad/s", "kg",
             "m/s"))
    pulses = []
    for way in WAYS:
        for w in crossing(way, V_CAP):
            pair, other = w["pair"], w["other"]
            for what, _s, v_n, n, asked in w["events"]:
                st = struck(DRAWN, way, pair, other, n, v_n)
                lk = struck(DRAWN, way, pair, other, n, v_n, True)
                for k in pair_k(pair.name):
                    pulses.append(0.5 * math.pi
                                  * math.sqrt(st["m"] / (2 * k * 1000.0)))
                print("    %-34s %6.3f %6.3f %6.3f %6.3f %5.1f %6.3f %5.1f "
                      "%6.3f%s"
                      % ("%s, %s, %s" % (way, pair.name,
                                         what.replace("the ", "")),
                         v_n, abs(asked), abs(st["rate"]), abs(st["lag"]),
                         st["m"], abs(lk["rate"]), lk["m"], abs(st["du"]),
                         " lifts" if st["lifts"] else ""))
    print("")
    print("  'asked' is the pitch rate the floor asks there at constant speed;")
    print("  'base' what the strike gives the base with the mast free, 'lag'")
    print("  how far the mast's rate falls behind it, 'mass' the effective")
    print("  mass along the strike's normal; 'locked' the same with the mast")
    print("  locked to the base, as one rigid robot. 'speed' is what the")
    print("  strike takes from the robot's once its mast follows. 'lifts': the")
    print("  strike lifts the other pair too, so nothing holds it.")
    lead, trail, _c = layout("forward")
    f0 = walk("forward", V_CAP, 0)["events"][0]
    s0 = struck(DRAWN, "forward", lead, trail, f0[3], f0[2])
    l0 = struck(DRAWN, "forward", lead, trail, f0[3], f0[2], True)
    print("")
    print("  Each strike is the contact's compression, %.1f to %.1f ms at each"
          % (1000.0 * min(pulses), 1000.0 * max(pulses)))
    print("  pair's two ends of stiffness, against the column's %.1f ms"
          % (1000.0 / DRAWN.hz))
    print("  period: over before the mast can follow, so the base takes it")
    print("  nearly alone. At the protector's foot the casters' strike gives")
    print("  the base %.3f rad/s of the %.3f asked, so a bounce of more than"
          % (abs(s0["rate"]), abs(f0[4])))
    print("  %.2f of the normal speed would throw the casters off the ramp."
          % (abs(f0[4]) / abs(s0["rate"]) - 1.0))
    print("  Locked to its mast, a robot with a radius of gyration of %.0f mm"
          % GYRATION)
    print("  would take only %.3f rad/s: that is the strike of a contact soft"
          % abs(l0["rate"]))
    print("  enough to outlast the period, and none here is. The drive's push")
    print("  then carries the casters up the ramp over its own time.")
    print("")
    print("  A square %.0f mm edge, each pair's first strike:" % H)
    print("    %-22s %6s %6s %6s %6s %5s %6s %5s %6s"
          % ("way, pair", "normal", "asked", "base", "lag", "mass", "locked",
             "mass", "speed"))
    print("    %-22s %6s %6s %6s %6s %5s %6s %5s %6s"
          % ("", "m/s", "rad/s", "rad/s", "rad/s", "kg", "rad/s", "kg", "m/s"))
    taken = []
    for way in WAYS:
        for pair, other, v_n, n, asked in edge_events(way, V_CAP):
            st = struck(DRAWN, way, pair, other, n, v_n)
            lk = struck(DRAWN, way, pair, other, n, v_n, True)
            taken.append(abs(st["du"]) / V_CAP)
            print("    %-22s %6.3f %6.3f %6.3f %6.3f %5.1f %6.3f %5.1f %6.3f%s"
                  % ("%s, %s" % (way, pair.name), v_n, asked,
                     abs(st["rate"]), abs(st["lag"]), st["m"],
                     abs(lk["rate"]), lk["m"], abs(st["du"]),
                     " lifts" if st["lifts"] else ""))
    print("  a square edge takes %.0f to %.0f %% of the speed at once, so 'the"
          % (100 * min(taken), 100 * max(taken)))
    print("  drive holds the speed' does not hold there, and no flight is")
    print("  drawn for it: a square edge is unproven until the built robot is")
    print("  tested (ADR-0031).")

    print("")
    print("  c. THE FLIGHTS over the protector, gravity alone pitching the body")
    print("  back about the other pair's axle:")
    print("")
    print("    %-20s %9s %9s %10s %10s %8s"
          % ("way, pair", "leaves", "lands", "most lift", "pitch", "aloft"))
    print("    %-20s %9s %9s %10s %10s %8s"
          % ("", "at mm", "at mm", "mm", "deg", "s"))
    for way in WAYS:
        for which, w in enumerate(crossing(way, V_CAP)):
            for s0_, s1, top, t_air in w["flights"]:
                print("    %-20s %9.1f %9.1f %10.1f %7.2f %-2s %8.3f"
                      % ("%s, %s" % (way, w["pair"].name), s0_, s1, top,
                         pitch(top, w["lh"]), nose(way, which), t_air))
    print("  s from the protector's near foot along the way of travel; its far")
    print("  foot is at s %.0f mm." % END)
    print("")
    speeds = " / ".join("%.2f" % v for v in SIM_AT)
    peak_nm, sim = sim_crossings()["peak"]

    def sim_over(row, v):
        """The most the nose rose and fell in the sim, deg, crossing over."""
        what, up, down = sim.get(row, {}).get(v, ("not run", None, None))
        if what != "over":
            raise SystemExit("the sim's %s at %.2f m/s is %s, not over: %s"
                             % (row, v, what, SIM_RECORD))
        return up, down

    print("  d. AGAINST THE SIM. v3's own sim crossed the same protector")
    print("  (chassis/sim/rear-drive.py, recorded in checks/recorded/sim/) at")
    print("  %s m/s; beside it this hand model at the same speeds, the"
          % speeds)
    print("  most each way pitched, the sim's in the whole degrees it records:")
    print("")
    print("    %-22s" % "over the protector"
          + "".join(" %10s %10s" % ("sim %.2f" % v, "hand %.2f" % v)
                    for v in SIM_AT))
    hand, sims = {}, {}
    for v in SIM_AT:
        f, rv = crossing("forward", v), crossing("reverse", v)
        hand[v] = (pitch(f[0]["lift"], f[0]["lh"]),
                   pitch(f[1]["lift"], f[1]["lh"]),
                   max(pitch(w["lift"], w["lh"]) for w in rv))
        up, down = sim_over("protector, forward", v)
        back = sim_over("protector, reverse", v)
        sims[v] = (up, -down, max(back[0], -back[1]))
    for k, label in enumerate(("forward, nose up", "forward, nose down",
                               "in reverse, within")):
        print("    %-22s" % label
              + "".join(" %6d deg %6.1f deg" % (sims[v][k], hand[v][k])
                        for v in SIM_AT))
    print("  and up a square step the nose rose %s deg in the sim."
          % " / ".join("%d" % sim_over("step, forward", v)[0] for v in SIM_AT))
    # What the closing sentences say at the sim's recorded speeds, its whole
    # degrees taken at their worst: forward under the sim, in reverse over it.
    assert all(hand[v][k] < sims[v][k] - SIM_HALF_DEG
               for v in SIM_AT for k in (0, 1))
    assert all(hand[v][2] > sims[v][2] + SIM_HALF_DEG for v in SIM_AT)
    tau = MASS * G * (CG_X - P.AXLE_X) / CG_Z * R_TYRE / 2.0 / 1000.0
    print("")
    print("  the geometry alone gives %.2f deg. The flights add the rest under"
          % pitch(H, lh_f))
    print("  gravity alone, and in reverse stand %s deg over the sim's."
          % " / ".join("%.0f" % (hand[v][2] - sims[v][2]) for v in SIM_AT))
    print("  Forward the sim's drive pushed on, at up to the motors' %.0f N.m"
          % peak_nm)
    print("  peak; with the casters off the floor a push of more than %.2f N.m"
          % tau)
    print("  a motor holds the nose up rather than letting it fall - the free")
    print("  start's tip, m g d = m a h. That is the drive's torque loop, which")
    print("  this model leaves out, and why its forward figures stand under")
    print("  the sim's at the %s m/s it recorded. That holds at those"
          % speeds)
    print("  speeds alone: the sim's fall past the crest is an impact's timing,")
    print("  and it swings with speed between and around them.")

    # ----------------------------------------------------------------- 2
    win_rs = raisers(P.COL_WALL, "front")
    hole, holes, plain = win_rs[0], win_rs[1], win_rs[3]
    square = raisers(P.COL_WALL, "square")[0]
    print("")
    print("2. THE COLUMN AT ITS CABLE WINDOW")
    print("-" * 72)
    print("  the window: a %.0f mm round hole in the %.0f x %.0f x %.0f tube's front"
          % (2 * P.COL_WIN_R, P.COL_SIDE, P.COL_SIDE, P.COL_WALL))
    print("  face, Z %.0f to %.0f, its centre Z %.0f (params.COL_WIN_R, ADR-0035)."
          % (P.COL_WIN_Z0, P.COL_WIN_Z1, WIN_MID_Z))
    print("  Through its centre a fore-aft moment stresses the front face")
    print("  %.3f MPa per N.m on mast-foot-fixing.py's cut section, %.3f on the"
          % (hole.square, plain.square))
    print("  uncut tube; the section yields at %.0f N.m nominally. Its fatigue"
          % (YIELD / hole.square))
    print("  factor at the hole's sides, ASSUMED Heywood's open hole at its")
    print("  width over the face's, %.1f: %.1f, %.1f to %.1f, on the net section;"
          % (P.COL_WIN_W / P.COL_SIDE, KF_WINDOW["best"], KF_WINDOW["low"],
             KF_WINDOW["high"]))
    print("  the bound %.1f, the most that form gives any open hole, %.0f to %.0f %%"
          % (KF_WINDOW["bound"],
             100 * (KF_WINDOW["bound"] / KF_WINDOW["high"] - 1),
             100 * (KF_WINDOW["bound"] / KF_WINDOW["low"] - 1)))
    print("  above that range. Square corners, R%.0f ASSUMED, would take %.1f to"
          % (SQUARE_CORNER_R, KF_SQUARE["low"]))
    print("  %.1f, %.2f the best, at the window's lower corners, Z %.0f."
          % (KF_SQUARE["high"], KF_SQUARE["best"], square.z))
    below = P.COL_WIN_Z0 - P.PLUG_Z_X[1] - MFF.CROSS["clear"] / 2.0
    print("  the front face's %.1f mm cross-bolt holes stand %.1f mm under the"
          % (MFF.CROSS["clear"], below))
    print("  hole's foot and %.1f mm under its sides' peak, and the spigot's end"
          % (WIN_MID_Z - P.PLUG_Z_X[1] - MFF.CROSS["clear"] / 2.0))
    print("  %.1f mm under its foot: the isolated hole's factor covers neither,"
          % (P.COL_WIN_Z0 - (P.COL_Z0 + P.PLUG_H)))
    print("  which the v3.9 FEA does. The holes are raisers of their own, at")
    print("  Z %.0f: %.3f MPa per N.m on their section, carrying %.3f of the"
          % (holes.z, holes.square, DRAWN.scale(holes.z)))
    print("  window's moment, factor %.2f, %.1f to %.1f, ASSUMED. Square on, each"
          % (KF_HOLE["best"], KF_HOLE["low"], KF_HOLE["high"]))
    print("  at its best factor, they stand at %.2f of the hole: the column's"
          % (holes.per_nm(DRAWN, BEST_LO) / hole.per_nm(DRAWN, BEST_LO)))
    print("  check is both. An oblique swing, up to %d deg from the way of"
          % OBLIQUE_DEG)
    print("  travel, ASSUMED, puts %+.0f %% per N.m on the hole's sides at its"
          % (100 * (hole.oblique / hole.square - 1)))
    print("  worst, %d deg." % hole.worst_deg)
    print("")
    print("  above it the mast, %.2f kg with its CG at Z %.0f: the tube from"
          % (mm_, mz))
    print("  the window up and everything the model puts above the LiDAR band,")
    print("  Z %.0f; %.2f kg.m2 about the window. A step in the base's pitch"
          % (P.MAST_COVER_Z0, DRAWN.i_h))
    print("  acceleration bends the window %.2f N.m per rad/s2 about the"
          % per_alpha(DRAWN, "forward", (trail_f.s, trail_f.r)))
    print("  tyres' axle, %.2f about the casters'."
          % per_alpha(DRAWN, "reverse", (trail_r.s, trail_r.r)))
    print("  the column's first mode, column-stiffness.py: %.2f Hz, a %.1f ms"
          % (DRAWN.hz, 1000.0 / DRAWN.hz))
    print("  period, its base held - the higher of its two figures.")
    print("")
    print("  HOW A STRIKE RINGS IT. The strike is over before the mast can")
    print("  follow, so the mast lags by the 'lag' of 1b. Were the base held,")
    print("  the column would then swing by I_h w_n x lag. It is not: the")
    print("  robot's weight holds the base down with at most %.0f N.m about the"
          % (MASS * G * (CG_X - P.AXLE_X) / 1000.0))
    print("  tyres' contact and %.0f about the casters', far less than the"
          % (MASS * G * (lead_f.s - CG_X) / 1000.0))
    print("  column's swing, so the base pivots on one pair, then the other,")
    print("  as the column rings. The share of the held swing it reaches,")
    print("  sqrt(I_red / I_h), I_red the inertia the column's spring sees:")
    print("")
    print("    %-10s %8s %10s %10s %10s %8s"
          % ("", "free", "on tyres", "on casters", "on both", "held"))
    for way in WAYS:
        r = ring_pivots(DRAWN, way)
        print("    %-10s %8.3f %10.3f %10.3f %10.3f %8.3f"
              % (way, r["free"], r["tyres"], r["casters"], r["both"],
                 r["held"]))
    print("  the best estimate lies between the two pivots; the base free")
    print("  and held are the range's ends. The pulse's share, over both")
    print("  ends, is %.3f to %.3f: the window barely cares how stiff the"
          % (min(pulse_share(t, DRAWN.w) for t in pulses),
             max(pulse_share(t, DRAWN.w) for t in pulses)))
    print("  contact is. The strike is plastic; a rubber tyre's bounce of %.1f"
          % BOUNCE[0])
    print("  to %.1f of its normal speed, ASSUMED, adds %.0f to %.0f %% to every"
          % (BOUNCE[1], 100 * BOUNCE[0], 100 * BOUNCE[1]))
    print("  swing, and the range's low end takes %.1f. Each event rings on at"
          % BOUNCE[1])
    print("  %.0f %% damping, ASSUMED, worth %.2f full swings at its first by"
          % (100 * ZETA, ring_cycles()))
    print("  Miner's rule on the curve's slope. A step, where a wheel leaves a")
    print("  crest, swings the mode about its new rest by the step's own moment.")
    print("")
    print("  Each event's moment amplitude at the window at %.2f m/s, with the"
          % V_CAP)
    print("  base held, pivoting on its pairs, and free; and the stress")
    print("  amplitude at the hole's sides at the stiffer pivot, factor %.1f:"
          % KF_WINDOW["best"])
    print("")
    print("    %-36s %6s %7s %7s %7s %7s %8s"
          % ("way, pair, event", "lag", "held", "pivot", "pivot", "free",
             "hole"))
    print("    %-36s %6s %7s %7s %7s %7s %8s"
          % ("", "rad/s", "N.m", "most", "least", "N.m", "MPa"))
    biggest = 0.0
    for way in WAYS:
        rows = zip(*(event_moments(DRAWN, way, V_CAP, sp)
                     for sp in ("held", "most", "least", "free")))
        lags = [abs(struck(DRAWN, way, w["pair"], w["other"], n, v_n)["lag"])
                for w in crossing(way, V_CAP)
                for _what, _s, v_n, n, _a in w["events"]]
        k = 0
        for (p, what, mh), (_a, _b, mm1), (_c, _d, mm2), (_e, _f, mf) in rows:
            biggest = max(biggest, mm1)
            if what.startswith("step"):
                lag = "%6s" % "-"
            else:
                lag = "%6.3f" % lags[k]
                k += 1
            print("    %-36s %s %7.1f %7.1f %7.1f %7.1f %8.1f"
                  % ("%s, %s, %s" % (way, p, what.replace("the ", "")),
                     lag, mh, mm1, mm2, mf, mm1 * hole.per_nm(DRAWN, BEST_LO)))
    print("  the moments at the pin, the hole's foot, where its whole width is")
    print("  taken, a bound, as mast-foot-fixing takes it: at its centre, %.0f mm"
          % (WIN_MID_Z - WIN_Z))
    print("  up, the ringing's is %.3f of them." % DRAWN.scale(WIN_MID_Z))
    print("")
    shove = MFF.moment_nmm(P.SHOVE_N, WIN_Z) / 1000.0
    print("  the largest at the stiffer pivot, %.1f N.m, is %.2f of the %.1f N.m"
          % (biggest, biggest / shove, shove))
    print("  the restrained shove puts there and %.2f of what yields the"
          % (biggest * hole.square / YIELD))
    print("  section through the hole; at its sides, factor %.1f, %.2fx their"
          % (KF_WINDOW["best"], biggest * hole.per_nm(DRAWN, BEST_LO) / YIELD))
    print("  yield.")
    low_end = max(m for way in WAYS
                  for _p, _w, m in event_moments(DRAWN, way, V_CAP, "most",
                                                 BOUNCE[1]))
    print("  At the range's low end the largest swing, %.1f N.m, takes the"
          % low_end)
    print("  hole's sides to %.2fx their yield: there they yield, and the curve"
          % (low_end * hole.per_nm(DRAWN, RANGE_LO) / YIELD))
    print("  below, which is elastic, says only how far short they fall.")
    soft = max(m for way in WAYS
               for _p, _w, m in event_moments(DRAWN, way, V_CAP, "most",
                                              stiff=False))
    print("  at each pair's soft end the largest is %.1f N.m, %.1f %% less."
          % (soft, 100 * (1 - soft / biggest)))
    print("")
    print("  THE FATIGUE CHECK. The Aluminum Design Manual's category A curve,")
    print("  S_r = %.0f N^(-1/%.2f) MPa, ASSUMED; ranges, no mean-stress"
          % (SN_CF, SN_M))
    print("  correction, the ringing fully reversed; its %.0f MPa limit at"
          % SN_CAFL[0])
    print("  %.0f x 10^6 cycles, %.1f MPa on the curve, not taken. Yahr's"
          % (SN_CAFL[1] / 1e6, allowable(SN_CAFL[1])))
    print("  6061-T6 curve, S_a = %.0f / sqrt(N) + %.1f MPa halved, as the"
          % YAHR)
    print("  sensitivity.")
    print("  The assumed life: %d crossings each way a day for %d days, %d"
          % (CROSS_EACH_WAY, LIFE_DAYS, LIFE))
    print("  crossings, each taken the worse way; and %d times that, %d."
          % (LIFE_SPREAD, LIFE * LIFE_SPREAD))
    print("")
    print("  the best estimate is a band: the base pivoting on one pair or the")
    print("  other, factor %.1f, square on, plastic. The range's low end: the"
          % KF_WINDOW["best"])
    print("  stiffer pivot, factor %.1f, a bounce of %.1f and the worst heading;"
          % (KF_WINDOW["high"], BOUNCE[1]))
    print("  its high end: the base free, factor %.1f, square on, plastic."
          % KF_WINDOW["low"])
    print("")
    print("    %-32s %7s %7s %7s %7s %7s %10s %6s"
          % ("the protector, %.2f m/s" % V_CAP, "range", "cycles", "allowed",
             "margin", "x10", "life", "Yahr"))
    print("    %-32s %7s %7s %7s %7s %7s %10s %6s"
          % ("", "MPa", "a cross", "MPa", "", "", "crossings", ""))
    table = (("round hole, stiffer pivot", [hole], BEST_LO),
             ("round hole, softer pivot", [hole], BEST_HI),
             ("cross-bolt holes, stiffer pivot", [holes], BEST_LO),
             ("cross-bolt holes, softer pivot", [holes], BEST_HI),
             ("drawn, the range's low end", win_rs, RANGE_LO),
             ("drawn, the range's high end", win_rs, RANGE_HI),
             ("drawn, held, factor %.1f, bound" % KF_WINDOW["bound"], win_rs,
              BOUND),
             ("square corners, stiffer pivot", [square], BEST_LO),
             ("square corners, softer pivot", [square], BEST_HI),
             ("uncut tube, stiffer pivot", [plain], BEST_LO),
             ("uncut tube, softer pivot", [plain], BEST_HI),
             ("uncut tube, the low end", [plain], RANGE_LO),
             ("uncut tube, the high end", [plain], RANGE_HI))
    found = {}
    for label, rs, cs in table:
        g = margin(DRAWN, rs, cs, V_CAP)
        more = margin(DRAWN, rs, cs, V_CAP, LIFE * LIFE_SPREAD)["margin"]
        yahr = margin(DRAWN, rs, cs, V_CAP, curve="yahr")["margin"]
        found[label] = (g, yahr)
        print("    %-32s %7.1f %7.2f %7.1f %6.3fx %6.3fx %s %5.2fx"
              % (label, g["s_eq"], g["n"], allowable(LIFE * g["n"]),
                 g["margin"], more, life_text(g["life"]), yahr))
    print("  'range' is a crossing's equivalent stress range, its worse way;")
    print("  'allowed' the curve's range at the assumed life's cycles; the")
    print("  margins the ratio, at that life and at ten times it, and on")
    print("  Yahr's curve at the life. 'drawn' is the column as drawn, its")
    print("  hole and the holes under it, at the worse of them. Square corners")
    print("  are the comparison: the model draws the round hole.")
    best = [margin(DRAWN, win_rs, c, V_CAP) for c in (BEST_LO, BEST_HI)]
    high = found["drawn, the range's high end"]
    print("")
    print("  -> the drawn column at %.2f m/s, its round hole and the cross-bolt"
          % V_CAP)
    print("     holes under it: the best estimate %.2f to %.2fx, the range %.2f"
          % (best[0]["margin"], best[1]["margin"],
             found["drawn, the range's low end"][0]["margin"]))
    print("     to %.2fx, %.2fx on Yahr's curve at its high end; worse %s, at"
          % (high[0]["margin"], high[1], best[0]["way"]))
    print("     the %s: %s" % (best[0]["raiser"], "MET" if best[0]["margin"]
                                >= 1.0 else "SHORT of the assumed life."))
    if best[0]["margin"] < 1.0:
        print("     Known thresholds are crossed slowly:")
        print("     decisions.SLOW_KNOWN_THRESHOLDS = %s (ADR-0035)."
              % D.SLOW_KNOWN_THRESHOLDS)
    print("     square corners would give %.2f to %.2fx; the uncut tube, the"
          % (found["square corners, stiffer pivot"][0]["margin"],
             found["square corners, softer pivot"][0]["margin"]))
    print("     best estimate %.2f to %.2fx, the range %.2f to %.2fx."
          % (found["uncut tube, stiffer pivot"][0]["margin"],
             found["uncut tube, softer pivot"][0]["margin"],
             found["uncut tube, the low end"][0]["margin"],
             found["uncut tube, the high end"][0]["margin"]))
    print("")
    v_lo = speed_for(DRAWN, win_rs, BEST_LO)
    v_hi = speed_for(DRAWN, win_rs, BEST_HI)
    print("  THE SPEED THE ARITHMETIC GIVES, the drawn column meeting the")
    print("  assumed life: %.2f to %.2f m/s on the best estimate, %.2f to %.2f"
          % (v_lo, v_hi, speed_for(DRAWN, win_rs, RANGE_LO),
             speed_for(DRAWN, win_rs, RANGE_HI)))
    print("  over the range; checked there at %.3fx. It is arithmetic on"
          % margin(DRAWN, win_rs, BEST_LO, v_lo)["margin"])
    print("  assumptions, not a limit: the software phase sets the crossing")
    print("  speed from the crossing test and the v3.9 FEA.")

    # ----------------------------------------------------------------- 3
    print("")
    print("3. THE STRIKE OF REVERSING OVER A STEP, ON THE DROPOUTS")
    print("-" * 72)
    print("  reversing at %.2f m/s each drive tyre meets the step first. Its"
          % V_CAP)
    print("  force acts from the contact through the axle, in the tyre's centre")
    print("  plane, %.0f mm from the dropout's mid-plane (params.BRK_ARM); its"
          % P.BRK_ARM)
    print("  peak, the contact's spring at its deepest, is the normal speed")
    print("  x sqrt(k m), m the effective mass behind the struck wheel and k")
    print("  everything in series under it. The bare structure behind each")
    print("  tyre: the cross-bar's arm %.0f N/mm at the tyre, the dropout plate"
          % K_BAR)
    print("  %.0f, %.0f in series. The tyre, Shore A %.0f +-%.0f on the motor's"
          % ((K_PLATE, K_STRUCT) + TYRE_SHORE_A))
    print("  drawing and no stiffness, ASSUMED %.0f to %.0f N/mm on a hard edge"
          % TYRE_K)
    print("  at %.0f to %.0f kN, halved by a rubber or PVC protector: %.0f to %.0f"
          % (TYRE_K_AT + TYRE_EFF))
    print("  N/mm a tyre all")
    print("  in, the soft end a %.0f N/mm tyre on a soft protector, the stiff"
          % TYRE_K[0])
    print("  a %.0f N/mm tyre on a hard sill. Even a rigid tyre on a rigid"
          % TYRE_K[1])
    print("  edge meets the structure's %.0f. The mass: the mast free, the"
          % K_STRUCT)
    print("  best estimate, or locked to the base, the bound. Both tyres meet")
    print("  a square-on step together, sharing it; one meets an oblique step")
    print("  alone, with the pair's mass behind it, which bounds it.")
    print("")
    print("    %-34s %6s %5s %5s %6s %6s %6s %6s %6s"
          % ("obstacle way, event", "normal", "angle", "free", "locked",
             "alone", "alone", "shared", "locked"))
    print("    %-34s %6s %5s %5s %6s %6s %6s %6s %6s"
          % ("", "m/s", "deg", "kg", "kg", "%.0f" % TYRE_EFF[0],
             "%.0f" % TYRE_EFF[1], "%.0f" % TYRE_EFF[1],
             "%.0f" % TYRE_EFF[1]))
    strikes = tyre_strikes(V_CAP)
    worst = None
    for kind, way, what, v_n, n, free, lock in strikes:
        f = strike_force(v_n, free, TYRE_EFF[1])
        print("    %-34s %6.3f %5.1f %5.1f %6.1f %6.0f %6.0f %6.0f %6.0f"
              % ("%s %s, %s" % (kind, way, what.replace("the ", "")),
                 v_n, math.degrees(math.atan2(abs(n[0]), n[1])), free, lock,
                 strike_force(v_n, free, TYRE_EFF[0]), f,
                 strike_force(v_n, free, TYRE_EFF[1], 2),
                 strike_force(v_n, lock, TYRE_EFF[1])))
        if kind == "bevel" and (worst is None or f > worst[0]):
            worst = (f, way, what, v_n, n, free, lock)
    rated = V.MOTOR_MAX_LOAD_KG_PAIR / 2.0 * G
    print("  the forces in N, each at the stiffness under it, N/mm; 'angle' is")
    print("  the force's from vertical. The motor's drawing rates the pair for")
    print("  %.0f kg (vendor_specs.MOTOR_MAX_LOAD_KG_PAIR), %.0f N a motor; it"
          % (V.MOTOR_MAX_LOAD_KG_PAIR, rated))
    print("  says nothing of a strike, nor whether that load is static or")
    print("  rolling.")
    rev = [x for x in strikes if x[0] == "bevel" and x[1] == "reverse"]
    rev_foot, rev_land = rev[0], rev[-1]
    f_rev = strike_force(rev_foot[3], rev_foot[5], TYRE_EFF[1])
    print("")
    print("  the reverse strike at the protector's foot, one tyre alone at")
    print("  %.0f N/mm: %.0f N, %.1f deg from vertical, %.2fx that rating. The"
          % (TYRE_EFF[1], f_rev,
             math.degrees(math.atan2(abs(rev_foot[4][0]), rev_foot[4][1])),
             f_rev / rated))
    print("  hardest on a tyre over the protector is the %s %s,"
          % (worst[1], worst[2].replace("the ", "")))
    print("  %.0f N, %.2fx; %.0f N with the mast locked, %.2fx."
          % (worst[0], worst[0] / rated,
             strike_force(worst[3], worst[6], TYRE_EFF[1]),
             strike_force(worst[3], worst[6], TYRE_EFF[1]) / rated))
    print("")
    print("  WHAT IT DOES, against 6061-T6's %.0f MPa yield at 1.0x, or an M6's"
          % YIELD)
    print("  proof. No ADR names a target for this load, so 1.0x is taken here;")
    print("  the margins with one tyre alone at %.0f N/mm, the mast free, and"
          % TYRE_EFF[1])
    print("  the hardest again with it locked:")
    print("")
    cases = (("reverse foot", rev_foot[3], rev_foot[4], rev_foot[5]),
             ("reverse landing", rev_land[3], rev_land[4], rev_land[5]),
             ("%s landing" % worst[1], worst[3], worst[4], worst[5]),
             ("the same, locked", worst[3], worst[4], worst[6]))
    print("    %-32s %12s %15s %15s %14s"
          % (("",) + tuple(c[0] for c in cases)))
    table = []
    for _label, v_n, n, m_eff in cases:
        f = strike_force(v_n, m_eff, TYRE_EFF[1])
        table.append(dropout_members(f * n[0], f * n[1]))
    for k, (name, _m) in enumerate(table[0]):
        cells = []
        for col, wd in zip(table, (12, 15, 15, 14)):
            m = col[k][1]
            cells.append(("%*s" % (wd, "-") if m == float("inf")
                          else "%*.2fx" % (wd - 1, m)))
        print("    %-32s %s" % (name, " ".join(cells)))
    pull, bear, across = SL.leg_ways()
    print("  the leg's row is spine-loads' joint_couple on the %.0f x %.0f x %.0f"
          % (P.TIE_LEG, P.TIE_LEG, P.TIE_T))
    print("  angle (params.TIE_T), at its heel. It bounds the leg's root, at")
    print("  %.2f and %.2f of it each way round, and its bolt line, spot-faced"
          % (pull, bear))
    print("  under the heads to %.0f mm (params.TIE_SEAT_T), at %.2f, as"
          % (P.TIE_SEAT_T, across))
    print("  spine-loads takes them.")
    print("")
    weakest = min(table[2], key=lambda x: x[1])

    def bar_at(m_eff, k):
        """The bar's margin in the hardest strike at a mass and a stiffness."""
        f = strike_force(worst[3], m_eff, k)
        return dict(dropout_members(f * worst[4][0], f * worst[4][1]))[BAR]
    print("  the weakest is the %s: %.2fx in the" % weakest)
    print("  hardest strike, %.2fx with the mast locked, %.2f to %.2fx over the"
          % (bar_at(worst[6], TYRE_EFF[1]), bar_at(worst[5], TYRE_EFF[1]),
             bar_at(worst[5], TYRE_EFF[0])))
    print("  tyre's range. Even a rigid tyre on a rigid edge, the structure's")
    print("  %.0f N/mm alone, leaves it %.2fx, %.2fx locked: the landings'"
          % (K_STRUCT, bar_at(worst[5], K_STRUCT), bar_at(worst[6], K_STRUCT)))
    print("  strikes PASS at 1.0x, on the bare bar.")
    print("")
    print("  THE AXLE IN ITS SLOT. The slot runs up and down, so a strike's")
    print("  upward part is held only by the clamp's friction unless the axle")
    print("  sits at the slot's end. At mu %.1f on both faces and a nut factor"
          % CLAMP_MU)
    print("  of %.1f, ASSUMED, on the M16 nut:" % NUT_K)
    for label, fz in (("the reverse foot", f_rev * rev_foot[4][1]),
                      ("the hardest", worst[0] * worst[4][1]),
                      ("the same, locked",
                       strike_force(worst[3], worst[6], TYRE_EFF[1])
                       * worst[4][1])):
        pre = fz / (2 * CLAMP_MU)
        print("    %-18s %6.0f N up: %4.1f kN of preload, %3.0f N.m"
              % (label, fz, pre / 1000.0,
                 NUT_K * pre * P.AXLE_THREAD_D / 1000.0))
    print("  no filed document gives the nut's torque or the shaft's grade.")
    print("")
    print("  WHAT THE %.0f mm WIDTH BUYS. The plate's out-of-plane section and"
          % P.BRK_W)
    print("  its two tabs' spacing grow with its width; the tab joint's couple,")
    print("  the tie bracket and the cross-bar do not, so it buys the plate and")
    print("  nothing past it. At %.0f N/mm, the mast locked, the bound:"
          % TYRE_EFF[1])
    print("")
    print("    %-8s %16s %16s %16s %16s"
          % ("width", "plate, foot", "plate, hardest", "slot, hardest",
             "tabs Y, foot"))
    f_rf = strike_force(rev_foot[3], rev_foot[6], TYRE_EFF[1])
    f_w = strike_force(worst[3], worst[6], TYRE_EFF[1])
    for wd in WIDTHS:
        mf = dict(dropout_members(f_rf * rev_foot[4][0],
                                  f_rf * rev_foot[4][1], wd))
        mh = dict(dropout_members(f_w * worst[4][0], f_w * worst[4][1], wd))
        print("    %-8s %15.2fx %15.2fx %15.2fx %15.2fx"
              % ("%.0f mm" % wd, mf["dropout plate, out of plane"],
                 mh["dropout plate, out of plane"],
                 mh["  the same at the slot"], mf["tabs bearing across Y"]))
    print("  'foot' is the reverse strike at the protector's foot, 'hardest'")
    print("  the %s landing." % worst[1])
    print("")
    print("  REPEATED STRIKES ON THE BARE BAR. Each crossing strikes each tyre")
    print("  at the foot and again where it lands: each one push, its range its")
    print("  peak, on the category A curve, no stress raiser, the mast free;")
    per_cross = max(len([x for x in strikes if x[0] == "bevel"
                         and x[1] == way]) for way in WAYS)
    print("  the curve allows a %.1f MPa range at the assumed life's %d"
          % (allowable(LIFE * per_cross), LIFE * per_cross))
    print("  strikes, %d a crossing:" % per_cross)
    print("")
    print("    %-30s %12s %12s %12s" % ("the bare bar, worse way",
                                        "largest MPa", "life", "speed m/s"))
    for label, k, wheels, lk in (
            ("shared, %.0f N/mm" % TYRE_EFF[0], TYRE_EFF[0], 2, False),
            ("shared, %.0f N/mm" % TYRE_EFF[1], TYRE_EFF[1], 2, False),
            ("alone, %.0f N/mm" % TYRE_EFF[0], TYRE_EFF[0], 1, False),
            ("alone, %.0f N/mm" % TYRE_EFF[1], TYRE_EFF[1], 1, False),
            ("alone, %.0f N/mm, locked" % TYRE_EFF[1], TYRE_EFF[1], 1, True)):
        life, top, _way = bar_life(V_CAP, k, wheels, lk)
        speed = "%12s" % "-" if lk else "%12.2f" % bar_speed(k, wheels)
        print("    %-30s %12.0f %s %s" % (label, top, life_text(life), speed))
    print("  against the assumed %d. UNSETTLED: the bar is taken alone, as"
          % LIFE)
    print("  spine-loads.py takes it, with deck 1 bolted over it carrying none,")
    print("  and its holes left out. Deck 1's share, which the v3.9 FEA finds,")
    print("  decides it: a share stiffens the arm and so raises the force with")
    print("  sqrt(k), and lowers the bar's stress more.")

    # ----------------------------------------------------------------- 4
    print("")
    print("4. FORWARD, THE CASTERS' STRIKE")
    print("-" * 72)
    share = CDF.caster_share(P.CASTER_F - P.CASTER_TRAIL)
    v_static = MASS * G * share / len(P.CASTERS)
    h_static = v_static * CDF.climb_ratio(V.CASTER_WHEEL_D, H)
    t_static = h_static * P.DECK_Z / CDF.BOSS_R
    proof = CDF.PROOF_MPA * CDF.STEM_AS
    rating = V.CASTER_LOAD_KG * G
    print("  caster-dropout-fixing.py: one M12 through deck 1, on a %.0f mm boss"
          % (2 * CDF.BOSS_R))
    print("  that tips about its edge; climbing a step slowly the bolt sees")
    print("  %.1f N, %.2f %% of its %.0f N proof. A strike's up force acts one"
          % (t_static, 100 * t_static / proof, proof))
    print("  trail off the stem and its push at the wheel's centre, below the")
    print("  mount: (up x %.0f + push x %.0f) / %.0f, that study's arithmetic."
          % (P.CASTER_TRAIL - CDF.BOSS_R, P.DECK_Z - R_CASTER, CDF.BOSS_R))
    print("  The caster all in, its wheel, the protector and its mount on bare")
    print("  6 mm deck 1, ASSUMED %.0f to %.0f N/mm; one caster alone, the mast"
          % CASTER_K)
    print("  free, and the stiff end again with it locked, the bound:")
    print("")
    print("    %-26s %6s %8s %8s %8s %8s %6s %8s"
          % ("forward, one caster", "normal", "up", "up", "up", "bolt",
             "proof", "rating"))
    print("    %-26s %6s %8s %8s %8s %8s %6s %8s"
          % ("", "m/s", "%.0f" % CASTER_K[0], "%.0f" % CASTER_K[1],
             "locked", "N", "%", ""))
    lead, trail, _c = layout("forward")
    rows = [("protector, " + what.replace("the ", ""), v_n, n)
            for what, _s, v_n, n, _a in walk("forward", V_CAP, 0)["events"]]
    rows += [("square edge", v_n, n) for pair, _o, v_n, n, _a
             in edge_events("forward", V_CAP) if pair.name == "casters"]
    ratios, bounds = [], []
    for label, v_n, n in rows:
        st = struck(DRAWN, "forward", lead, trail, n, v_n)
        lk = struck(DRAWN, "forward", lead, trail, n, v_n, True)
        ups = [strike_force(v_n, st["m"], k) * n[1] for k in CASTER_K]
        up_lk = strike_force(v_n, lk["m"], CASTER_K[1]) * n[1]
        push = strike_force(v_n, st["m"], CASTER_K[1]) * abs(n[0])
        t = (ups[1] * (P.CASTER_TRAIL - CDF.BOSS_R)
             + push * (P.DECK_Z - R_CASTER)) / CDF.BOSS_R
        ratios += [u / rating for u in ups]
        bounds.append(up_lk / rating)
        print("    %-26s %6.3f %8.0f %8.0f %8.0f %8.0f %5.1f%% %3.2f-%.2fx"
              % (label, v_n, ups[0], ups[1], up_lk, t, 100 * t / proof,
                 ups[0] / rating, ups[1] / rating))
    print("  the up forces in N, at the stiffness under each, N/mm; 'rating'")
    print("  is the up force over the filed %.0f kg at each end of the"
          % V.CASTER_LOAD_KG)
    print("  stiffness, the bolt at the stiff end. Over the protector the best")
    print("  estimate is %.2f to %.2fx, up to %.2fx with the mast locked, and"
          % (min(ratios[:4]), max(ratios[:4]), max(bounds[:2])))
    print("  the catalogue row's %.0f kg would raise each %.1fx. The bolt stays"
          % (V.CASTER_LOAD_KG_ROW, V.CASTER_LOAD_KG / V.CASTER_LOAD_KG_ROW))
    print("  far from its proof. The rating says nothing of a strike, so")
    print("  whether the caster's fork, axle and race take one is the seller's")
    print("  to answer, with the stem question.")

    # ----------------------------------------------------------------- 5
    print("")
    print("5. THE DECISION FOR THE COLUMN, AND WHAT EACH ALTERNATIVE BUYS")
    print("-" * 72)
    print("  ADR-0035 drew the cable window as a round hole and asks the")
    print("  software phase to cross known thresholds slowly. Each alternative")
    print("  here is on the model above at %.2f m/s, over every raiser it keeps."
          % V_CAP)
    print("  The upper cross-bolt holes, %.1f mm in the front and rear faces at"
          % MFF.CROSS["clear"])
    print("  Z %.0f and in the sides at Z %.0f, are in every one and carry %.3f"
          % (P.PLUG_Z_X[1], P.PLUG_Z_Y[1], DRAWN.scale(P.PLUG_Z_X[1])))
    print("  and %.3f of the window's moment, below it on the ringing's lever."
          % DRAWN.scale(P.PLUG_Z_Y[1]))
    print("  The tube alone is taken to carry it there: the spigot inside picks")
    print("  up its share only gradually below the upper row. Their factor")
    print("  %.2f, %.1f to %.1f, ASSUMED. The stress per N.m of the moment at"
          % (KF_HOLE["best"], KF_HOLE["low"], KF_HOLE["high"]))
    print("  each raiser's own height, square on and at the worst heading,")
    print("  before each factor:")
    print("")
    print("    %-24s %7s %13s %13s" % ("", "of the", "%.0f mm wall" % P.COL_WALL,
                                         "%.0f mm wall" % THICK_WALL))
    print("    %-24s %7s %6s %6s %6s %6s MPa"
          % ("", "moment", "square", "worst", "square", "worst"))
    rows = [(raisers(P.COL_WALL, w)[0], raisers(THICK_WALL, w)[0])
            for w in ("front", "square", "side")]
    rows += list(zip(raisers(P.COL_WALL, None), raisers(THICK_WALL, None)))
    for thin, thick in rows:
        print("    %-24s %7.3f %6.3f %6.3f %6.3f %6.3f"
              % (thin.name, DRAWN.scale(thin.z), thin.square, thin.oblique,
                 thick.square, thick.oblique))
    to_window = holes.per_nm(DRAWN, BEST_LO) / hole.per_nm(DRAWN, BEST_LO)
    print("  so square on, each at its best factor, the front and rear holes")
    print("  stand at %.2f of the drawn hole: once the hole is turned or gone,"
          % to_window)
    print("  they decide how far the column gets.")
    print("")
    col_kg, col_x, col_z = [(kg, x, z) for n, kg, x, z, _bx, _bz in PARTS
                            if n == "Column"][0]
    more = col_kg * (tube_area(THICK_WALL) / tube_area(P.COL_WALL) - 1.0)
    cg_x = (MASS * CG_X + more * col_x) / (MASS + more)
    cg_z = (MASS * CG_Z + more * col_z) / (MASS + more)
    print("  the 40 x 40 x %.0f tube, the same outside, so the %.0f mm mast"
          % (THICK_WALL, P.MAST_COVER_W))
    print("  cover still fits: its first mode %.2f Hz, not %.2f,"
          % (THICK.hz, DRAWN.hz))
    print("  which raises the strike's moment with I_h w_n, and %.2f kg.m2"
          % THICK.i_h)
    print("  about the window; %+.2f kg, the CG to Z %.1f and its lead over"
          % (more, cg_z))
    print("  the axle %.1f to %.1f mm: the build would have to be re-run. Its"
          % (CG_X - P.AXLE_X, cg_x - P.AXLE_X))
    spig = P.COL_SIDE - 2 * THICK_WALL - 2 * P.SPIGOT_FIT
    print("  spigot shrinks to %.1f mm, and the M6 x %d cross bolts would"
          % (spig, P.PLUG_CROSS_L))
    print("  engage %.1f mm, under the %.1f mm that 1.5 d asks, so the plug's"
          % (P.PLUG_CROSS_L - THICK_WALL - P.SPIGOT_FIT, 1.5 * MFF.CROSS["d"]))
    print("  taps and bolts change too. Its cross bolts bearing in the thicker")
    print("  wall:")
    with column_wall(THICK_WALL):
        cap = MFF.bearing_cap()
    for lbl, levels in (("fore-aft", P.PLUG_Z_Y), ("sideways", P.PLUG_Z_X)):
        d, sh = (cap / MFF.cross_bolt_n(push, levels)
                 for _n, push in MFF.CASES)
        print("    %-10s %.1fx design, %.2fx shove" % (lbl, d, sh))
    print("  no window: a %.0f mm bore down the plug's spigot, ASSUMED, the"
          % PLUG_BORE)
    print("  cables then through deck 1 and the T-spine's pad or out of the")
    print("  flange, which no study has placed. The spigot at the flange, over")
    print("  every heading:")
    for label, wall, bore in (("as drawn", P.COL_WALL, 0.0),
                              ("the 3 mm's", THICK_WALL, 0.0),
                              ("bored", P.COL_WALL, PLUG_BORE)):
        _n, d, sh = static_margins(wall, "front", bore)[-1]
        print("    %-13s %.1fx design, %.2fx shove" % (label, d, sh))
    print("")
    results = []
    for tag, text, wall, window, bore in ALTERNATIVES:
        col = DRAWN if wall == P.COL_WALL else THICK
        rs = raisers(wall, window)
        got = [margin(col, rs, c, V_CAP)
               for c in (BEST_LO, BEST_HI, RANGE_LO, RANGE_HI)]
        speeds = [speed_for(col, rs, c)
                  for c in (BEST_LO, BEST_HI, RANGE_LO, RANGE_HI)]
        st = static_margins(wall, window, bore)
        results.append(dict(tag=tag, text=text, col=col, wall=wall,
                            window=window, rs=rs, got=got, speeds=speeds,
                            design=min(st, key=lambda r: r[1]),
                            shove=min(st, key=lambda r: r[2])))
    print("  THE DRAWN COLUMN, THEN EACH ALTERNATIVE: margins on stress at the")
    print("  assumed life, the best estimate's band and in brackets the range;")
    print("  the speed in m/s the arithmetic gives for the life, not a limit;")
    print("  the weakest static section against the plug's %.1fx design and"
          % MFF.TARGET["design"])
    print("  %.1fx shove targets:" % MFF.TARGET["shove"])
    print("")
    print("    %-10s %-24s %-24s %-24s %s"
          % ("", "worst, square on", "at %.2f m/s" % V_CAP,
             "arithmetic speed", "static, design / shove"))
    for r in results:
        g, sp = r["got"], r["speeds"]
        print("    %-10s %-24s %.2f-%.2fx (%.2f-%.2f)    %.2f-%.2f (%.2f-%.2f)"
              "     %.1fx / %.2fx, %s"
              % (r["tag"], g[0]["raiser"], g[0]["margin"], g[1]["margin"],
                 g[2]["margin"], g[3]["margin"], sp[0], sp[1], sp[2], sp[3],
                 r["design"][1], r["shove"][2],
                 r["design"][0].replace("the ", "")))
    print("")
    for r in results:
        print("    %-10s %s; its low end at the %s" % (r["tag"], r["text"],
                                                  r["got"][2]["raiser"]))
    # on a power-law curve the margin goes as 1 / stress, so one ratio holds
    # across the band
    base = results[0]["got"][0]["margin"]
    print("")
    print("  each on stress against the drawn column, the holes' factor at")
    print("  %.2f:" % KF_HOLE["best"])
    for r in results[1:]:
        print("    %-10s %+.0f %%" % (r["tag"],
                                   100 * (r["got"][0]["margin"] / base - 1.0)))
    print("")
    print("  THE HOLES' FACTOR, the one assumption that decides how a turned")
    print("  hole or no window compares: the best estimate's band at %.2f m/s"
          % V_CAP)
    print("  as it swings, and with the holes read instead as a bolted joint's")
    print("  detail, on the ADM's category B on the gross section, S_r = %.0f"
          % SN_B[0])
    print("  N^(-1/%.2f) MPa, ASSUMED from memory of the manual:" % SN_B[1])
    print("")
    heads = ["factor %.2f" % k for k in KF_HOLE_SWING] + ["B, gross"]
    print("    %-10s" % "" + "".join("%13s" % hd for hd in heads))
    swing = {}
    for r in results:
        if r["window"] == "square":
            continue
        cells = []
        for kf in KF_HOLE_SWING + (None,):
            rs = (raisers(r["wall"], r["window"], kf) if kf is not None else
                  raisers(r["wall"], r["window"], holes_on_b=True))
            band = tuple(margin(r["col"], rs, c, V_CAP)["margin"]
                         for c in (BEST_LO, BEST_HI))
            swing[(r["tag"], kf)] = band
            cells.append("%.2f-%.2fx" % band)
        print("    %-10s" % r["tag"] + "".join("%13s" % c for c in cells))
    ceilings = [(wall, tuple(margin(col, raisers(wall, "plain"), c,
                                    V_CAP)["margin"]
                             for c in (BEST_LO, BEST_HI)))
                for wall, col in ((P.COL_WALL, DRAWN), (THICK_WALL, THICK))]
    nw = [swing[("no window", k)] for k in KF_HOLE_SWING[:2]]
    print("  at %.1f to %.1f no window reaches %.2f to %.2fx, and %.2f to %.2fx on"
          % (KF_HOLE_SWING[0], KF_HOLE_SWING[1], nw[1][0], nw[0][1],
             swing[("no window", None)][0], swing[("no window", None)][1]))
    print("  category B; at %.1f it falls to %.2f to %.2fx. Even with no raiser"
          % (KF_HOLE_SWING[-1], swing[("no window", KF_HOLE_SWING[-1])][0],
             swing[("no window", KF_HOLE_SWING[-1])][1]))
    print("  at all - no window and no holes, which the plug's cross bolts rule")
    print("  out - the plain %.0f mm tube stands at %.2f to %.2fx and a plain %.0f mm"
          % ((ceilings[0][0],) + ceilings[0][1] + (ceilings[1][0],)))
    print("  tube at %.2f to %.2fx: no change to the column a build can make"
          % ceilings[1][1])
    print("  meets the life at %.2f m/s, which only a slower crossing does."
          % V_CAP)
    print("")
    print("  THE ASSUMED LIFE, the speed the arithmetic gives for it on the")
    print("  best estimate:")
    print("")
    print("    %-10s %18s %18s %18s"
          % ("", "%d crossings" % (LIFE // LIFE_SPREAD), "%d" % LIFE,
             "%d" % (LIFE * LIFE_SPREAD)))
    for r in results:
        cells = []
        for life in (LIFE / LIFE_SPREAD, LIFE, LIFE * LIFE_SPREAD):
            cells.append("%.2f-%.2f m/s"
                         % (speed_for(r["col"], r["rs"], BEST_LO, life),
                            speed_for(r["col"], r["rs"], BEST_HI, life)))
        print("    %-10s %18s %18s %18s" % ((r["tag"],) + tuple(cells)))
    print("")
    print("  UNPLANNED CROSSINGS AT %.2f m/s, on the best estimate: how many"
          % V_CAP)
    print("  alone would use up the whole assumed life by Miner's rule, on the")
    print("  ADM's category A, with the cycles it is read at, and on Yahr's")
    print("  6061-T6 curve; and the share of the life each crossing takes on")
    print("  each:")
    print("")
    print("    %-10s %16s %16s %16s %22s"
          % ("", "ADM A", "read at", "Yahr", "each takes, %"))
    print("    %-10s %16s %16s %16s %22s"
          % ("", "crossings", "cycles", "crossings", "ADM A / Yahr"))
    for r in results:
        g = r["got"]
        yahr = [margin(r["col"], r["rs"], c, V_CAP, curve="yahr")["life"]
                for c in (BEST_LO, BEST_HI)]
        r["yahr"] = yahr
        print("    %-10s %16s %16s %16s %22s"
              % (r["tag"], "%.1f to %.1f" % (g[0]["life"], g[1]["life"]),
                 "%.0f to %.0f" % (g[0]["life"] * g[0]["n"],
                                   g[1]["life"] * g[1]["n"]),
                 "%.0f to %.0f" % tuple(yahr),
                 "%.1f-%.1f / %.2f-%.2f" % (100.0 / g[1]["life"],
                                            100.0 / g[0]["life"],
                                            100.0 / yahr[1],
                                            100.0 / yahr[0])))
    drawn = results[0]
    g = drawn["got"]
    spread = sorted(y / a["life"] for y, a in zip(drawn["yahr"], g[:2]))
    print("  for the drawn column the ADM's design curve is read at %.0f to %.0f"
          % (g[0]["life"] * g[0]["n"], g[1]["life"] * g[1]["n"]))
    print("  cycles, far below the cycles its tests cover; Yahr's curve reaches")
    print("  low cycles. The two differ %.0f to %.0f-fold there, so either gives"
          % tuple(spread))
    print("  an order, not a life: each crossing of a threshold the robot does")
    print("  not know of, at the cap, is a real cost to the column, whichever")
    print("  alternative is built.")
    print("")
    print("WHAT THIS DOES NOT COVER")
    print("-" * 72)
    for line in (
            "the drive's torque loop. The speed loop pushes harder as a "
            "strike slows the robot, which lifts the nose further than "
            "gravity alone allows (section 1d) and adds its own step at the "
            "window.",
            "bounce beyond the range taken, the tyres' and casters' give "
            "beyond one contact stiffness, the casters swivelling, and the "
            "wheels hopping as the column rings: the ring's share between "
            "a free and a pivoting base stands for them.",
            "the column's modes past the first, and the joint's give at the "
            "plug, which lowers the first.",
            "the round hole's and the cross-bolt holes' real stress "
            "concentrations, with the spigot's end under them; the "
            "spigot's share of the moment at the holes; the plates' load "
            "sharing, "
            "the tabs' fit, the bolts' slip and prying, and every hole in "
            "the dropout and the cross-bar: the v3.9 FEA's.",
            "any test. The contact stiffness, the bounce, the damping, the "
            "stress concentrations, the fatigue curves' constants, the "
            "swing's heading and the life are all ASSUMED, and nothing has "
            "been built."):
        first = True
        for chunk in _wrap(line):
            print("  %s %s" % ("-" if first else " ", chunk))
            first = False


if __name__ == "__main__":
    main()
