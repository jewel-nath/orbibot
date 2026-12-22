"""What happens to the mast foot when the robot goes over?

Every load case in this project was static or quasi-static until this one, and
each ended with the same line: no fall case has been run. This runs one.

CORRECTED 2026-09-17 after review. The first version made two mistakes that
pulled the same way, and together they overstated the mast foot by about 5x:

  1. It took the crown's stopping force and applied it as force x lever at the
     foot. That treats the mast as if it were held still. It is not - it is
     decelerating with the rest of the robot, and its own inertia RELIEVES the
     foot. The internal moment at a section is the external force beyond the
     cut MINUS the inertia beyond the cut.
  2. It rotated the whole fall about one fixed axis, the support's rear
     edge, and noted in passing that the base's rear corner reaches the floor
     at about 60 degrees. That corner becomes the pivot, and the energy
     released to crown impact is much lower - even with no energy lost at the
     corner.

Both are computed properly here, and the single-pivot figure is kept beside
them for comparison. Each pivot after the first is on the floor: the base's
rear bottom edge, until the rear face lies flat, and then the lid's rear
edge, until the head lands.

v3 tips backward over its drive axle (ADR-0030), and a drive tyre is round:
as the body pitches the tyre rolls, its contact stays under the axle, and the
axle stays the tyre's radius above the floor. So the body turns about the
axle, not about a point on the floor. The push that starts the tip is the
same either way, since at the start the contact is under the axle; what
follows is not.

It can go over any edge of its support, so the energy to tip is computed
over each: backward over the drive axle, sideways over each slanting edge
from a tyre to a front caster, and forward over the casters. The least sets
how easily it goes over. Only the backward fall is followed to the mast
foot; sideways the energy at the crown's impact is computed and the rest is
not, since the model's data carries no part's Y.

Every part is a point mass at its own centroid, so each part's inertia about
its own centre is left out. That understates I, which overstates the angular
acceleration for a given force - conservative for the impact.

Standalone: imports no CAD, builds nothing.
"""

import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

G = 9.81

# The tipping line: the support's rear edge, params.REAR_SUPPORT_X, which is
# the drive axle. Its tyre rolls, so the body turns about the axle itself.
assert math.isclose(P.REAR_SUPPORT_X, P.AXLE_X), \
    "the drive axle is no longer the support's rear edge"
EDGE = (P.AXLE_X, P.AXLE_Z)

# The base's rear edge, deck 1's underside there, which lands next and takes
# the pivot with it; and the lid's rear edge, at the rear face's top, which
# lands as that face lies flat on the floor and takes it again.
CORNER = (P.BASE_XR, P.DECK_Z)
LID_EDGE = (P.BASE_XR, P.LID_Z1)

CROWN = (0.0, P.HEAD_Z + P.HEAD_H / 2)   # the highest point, which reaches
HEAD_Z0 = P.HEAD_Z - P.HEAD_H / 2        # the floor; and the head's bottom
DECK_TOP = P.DECK_Z + P.DECK_T   # the mast foot's seat, and the section cut
CUT = (0.0, DECK_TOP)

# Above the cut but not on the column: the LiDAR, its adapter and the
# adapter's bolts, which stand on the lid and its pedestal; and the proud lid
# and its sleeves, which belong to the skirt. The lid's seat is not modelled.
OFF_MAST = ("Lidar_A1M8", "LidarAdapter", "LidSleeves") + tuple(
    "BaseLid_" + tag for tag in P.SKIRT_PANELS)
OFF_MAST_PREFIX = ("LidarBolt_",)


def on_mast(name):
    """Whether a part above the cut is carried by the column."""
    return name not in OFF_MAST and not name.startswith(OFF_MAST_PREFIX)

# The unknown. A head shell crushing, a floor flexing, a column bending: nobody
# has measured any of it, so the answer is a curve over this.
STOP_MM = (1.0, 5.0, 10.0, 25.0, 50.0, 100.0)

# The casters' headings swept for the side edge, as the build sweeps them:
# each caster's contact one trail from its pivot, opposite the way it last
# rolled.
CASTER_SWEEP = 3600

# Sideways, the body comes to rest on the lid's side edge and on what of the
# head stands farthest out: the head's shell over its tilt, or the fork's
# arms, which reach past it.
FORK_HALF = P.HEAD_W / 2.0 + P.FORK_GAP + P.FORK_ARM_T
FORK_TOP = P.HEAD_Z + P.FORK_BOSS_D / 2.0

# Backward, what of the head and its fork stands farthest out over the lid's
# rear edge: the fork's plate's rear top edge, on the plug's flange on the
# column's top (build/v3/tilt_fork.py), and the head's shell, its edges
# rounded HEAD_EDGE_R, tilted top back as far as its range goes either way
# round, since which end looks up is the tilt drive's to fix.
FORK_PLATE = (-P.FORK_PLATE_XR,
              P.HEAD_Z - P.COL_TOP_GAP + P.FORK_PLUG_T + P.FORK_FLANGE_T)
HEAD_BACK = sorted(set(abs(t) for t in P.HEAD_TILT))

# The caster's trail: params.CASTER_TRAIL assumes it; vendor_specs.py's note
# scales 45 to 55 mm off the caster's side view, which is not to scale.
TRAIL_SCALED = (45.0, 55.0)
# The CG's offset across: the model's data carries no part's Y, so the CG is
# taken on the centreline. ASSUMED, a pack or a payload a little off it.
CG_Y_OFF = 5.0


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, path))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def bodies():
    """The packed robot as (name, kg, x, z) point masses, as deck-load.py sees it."""
    pp = _load("print_plan", "print-plan.py")
    d1 = _load("deck1_packing", "deck1-packing.py")
    with open(paths.MODEL_VOLUMES) as f:
        mv = json.load(f)["parts"]
    with open(paths.PRINT_GEOMETRY) as f:
        pg = json.load(f)["parts"]

    # part_mass.py's rule for every part it covers, deck 1 as the sheet.
    fixed = {n: pp.mass_of(n, pg[n])
             for n in list(pp.SHELL) + list(pp.SOLID) + list(pp.METAL)}

    # Whatever deck1-packing.py takes out of the model, taken out here too.
    # This was a typed ("Battery_8S", "Electronics") until 2026-09-18, and on
    # the day the real pack entered the model it started dropping 2.62 kg that
    # nothing put back - the rebuild read 22.59 kg against params' 25.21.
    replaced = tuple(n for n, _kg, _cz, _cx, _why in d1.REMOVED)
    out = [(n, fixed.get(n, p["kg"]), p["x"], p["z"])
           for n, p in mv.items()
           if n not in replaced and fixed.get(n, p["kg"]) > 0]
    out += [(i.name, i.kg, i.cx, i.cz) for i in d1.MOVED + d1.MISSING]
    return out


def polar(p, pivot):
    u, w = p[0] - pivot[0], p[1] - pivot[1]
    return math.hypot(u, w), math.atan2(u, w)


def world(p, pivot, theta):
    """Body point -> position relative to a pivot resting on the floor."""
    r, a = polar(p, pivot)
    return r * math.sin(a - theta), r * math.cos(a - theta)


def landing_angle(p, pivot, height):
    """Body rotation at which point p reaches the floor, the pivot standing
    height above it."""
    r, a = polar(p, pivot)
    return a + math.acos(-height / r)


def stages(cg):
    """The fall, pivot by pivot, to the crown's impact: (what it turns
    about, the pivot, the body rotation at which the stage ends, the CG's
    height above the floor at its start and at its end, mm). The first
    starts with the CG over the axle; each later pivot is on the floor.

    The first landing is params.fall_plane()'s at the tyre's nominal radius.
    The rear guards are cut to the same plane at TYRE_FALL_ALLOW less, which
    turns it in toward the axle, so they stay behind this one."""
    plan = (("the drive axle", EDGE, P.TYRE_D / 2.0,
             P.fall_plane(EDGE[1])[0]),
            ("the base's rear bottom edge", CORNER, 0.0,
             landing_angle(LID_EDGE, CORNER, 0.0)),
            ("the lid's rear edge", LID_EDGE, 0.0,
             landing_angle(CROWN, LID_EDGE, 0.0)))
    out, theta = [], polar(cg, EDGE)[1]
    for label, pivot, height, end in plan:
        r, a = polar(cg, pivot)
        out.append((label, pivot, end, height + r * math.cos(a - theta),
                    height + r * math.cos(a - end)))
        theta = end
    # each pivot lands where the last stage ends, so the CG does not jump
    for one, two in zip(out, out[1:]):
        assert abs(one[4] - two[3]) < 1e-6
    return out


def inertia(b, pivot):
    return sum(m * ((x - pivot[0]) ** 2 + (z - pivot[1]) ** 2) for _, m, x, z in b)


def section_moment(b, pivot, theta, hit, force_n, cut, beyond):
    """Internal moment at `cut` while `force_n` acts upward at `hit`.

    Free body of everything beyond the cut: the floor's force on it, less its
    own d'Alembert inertia. Impulsive term only - the centripetal component is
    radial and an order below the tangential one here.
    """
    r_hit, _ = polar(hit, pivot)
    alpha = force_n * r_hit * 1000.0 / inertia(b, pivot)      # rad/s2
    cx, cz = world(cut, pivot, theta)
    hx, hz = world(hit, pivot, theta)
    m = (hx - cx) * force_n                                   # the floor's force
    for _, kg, x, z in beyond:
        r, a = polar((x, z), pivot)
        f = kg * alpha * r / 1000.0                           # N, tangential
        tx, tz = -math.cos(a - theta), math.sin(a - theta)
        px, pz = world((x, z), pivot, theta)
        m += (px - cx) * (f * tz) - (pz - cz) * (f * tx)
    return abs(m) / 1000.0, alpha


def impact(b):
    """The fall, to the crown's impact, with no energy lost at a landing:
    the angular velocity about the last pivot, rad/s, the crown's radius
    from it, mm, and that pivot. hold-downs.py reads the base's
    deceleration from these."""
    m_tot = sum(x[1] for x in b)
    cg = (sum(x[1] * x[2] for x in b) / m_tot,
          sum(x[1] * x[3] for x in b) / m_tot)
    run = stages(cg)
    ke = m_tot * G * (run[0][3] - run[-1][4]) / 1000.0
    pivot = run[-1][1]
    return (math.sqrt(2 * ke * 1e6 / inertia(b, pivot)),
            polar(CROWN, pivot)[0], pivot)


def _inside(a, b, p):
    """How far p stands from the line through a and b in plan, mm."""
    return (abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))
            / math.dist(a, b))


def side_edge(cg_x, tyre_out=0.0, n=CASTER_SWEEP, trail=None, cg_y=0.0):
    """The slanting side edge nearest the CG: the left one, the right its
    mirror. It runs from the left tyre's contact, on its centreline or
    tyre_out mm outboard of it, to the left front caster's, one trail from
    its pivot, swept over the way that caster last rolled; the CG stands
    cg_y toward it. Returns (the CG's distance inside it in plan mm, the
    tyre's contact, the caster's, the heading it last rolled deg)."""
    trail = P.CASTER_TRAIL if trail is None else trail
    tx, ty = max(P.DRIVE_CONTACTS, key=lambda c: c[1])
    tyre = (tx, ty + tyre_out)
    px, py = max(P.CASTERS, key=lambda c: c[1])
    best = None
    for i in range(n):
        h = i * math.tau / n
        c = (px - trail * math.cos(h), py - trail * math.sin(h))
        d = _inside(tyre, c, (cg_x, cg_y))
        if best is None or d < best[0]:
            best = (d, tyre, c, math.degrees(h))
    return best


def floor_rise(d, h, r=0.0):
    """How far a CG h high must rise to pass over an edge d away in plan,
    the body turning about a line r above the floor: a point contact on the
    floor at r 0, a rolling wheel's axle at its radius."""
    return math.hypot(d, h - r) - (h - r)


def tilted_rise(a, b, g):
    """How far the point g must rise for the body to turn over the line
    through the points a and b, (x, y, z) mm: the foot of g on that line,
    plus its distance from it times the cosine of the line's slope."""
    e = [b[i] - a[i] for i in range(3)]
    n = math.sqrt(sum(c * c for c in e))
    e = [c / n for c in e]
    t = sum((g[i] - a[i]) * e[i] for i in range(3))
    foot = [a[i] + t * e[i] for i in range(3)]
    rho = math.sqrt(sum((g[i] - foot[i]) ** 2 for i in range(3)))
    return foot[2] + rho * math.sqrt(1.0 - e[2] ** 2) - g[2]


def edges(cg):
    """The energy to tip over each edge of the support, as (edge, how the
    body turns, the CG's rise mm, the tilt-table angle deg). The casters'
    contacts at their worst; each wheel a point at its centreline unless
    named."""
    cg_x, h = cg
    back_d = cg_x - P.AXLE_X
    r_back = math.hypot(back_d, h - P.AXLE_Z)
    out = [("backward, over the drive axle", "about the axle, the tyres "
            "rolling", r_back - (h - P.AXLE_Z), math.degrees(math.atan2(back_d, h)))]
    d, tyre, c, _heading = side_edge(cg_x)
    r_c = P.CASTER_D / 2.0
    g = (cg_x, 0.0, h)
    out.append(("sideways, over a tyre-to-caster edge", "about the support's "
                "own points", floor_rise(d, h), math.degrees(math.atan2(d, h))))
    out.append(("sideways, over a tyre-to-caster edge", "the caster's wheel "
                "rolling across it", tilted_rise(
                    (tyre[0], tyre[1], 0.0), (c[0], c[1], r_c), g), None))
    d_out, tyre_o, c_o, _h = side_edge(cg_x, P.TYRE_W / 2.0)
    out.append(("sideways, over a tyre-to-caster edge", "on the tread's "
                "outboard edge", floor_rise(d_out, h), None))
    out.append(("sideways, over a tyre-to-caster edge", "both", tilted_rise(
        (tyre_o[0], tyre_o[1], 0.0), (c_o[0], c_o[1], r_c), g), None))
    fwd_d = P.FRONT_SUPPORT_X - cg_x
    out.append(("forward, over the casters", "about the support's own points",
                floor_rise(fwd_d, h), math.degrees(math.atan2(fwd_d, h))))
    out.append(("forward, over the casters", "the casters' wheels rolling",
                floor_rise(fwd_d, h, r_c), None))
    return out


def side_barriers(cg, m_tot):
    """The energy to tip sideways about the support's own points, J, at the
    scaled trail's ends, with the CG CG_Y_OFF toward the edge, and both."""
    def joules(trail=None, cg_y=0.0):
        d = side_edge(cg[0], trail=trail, cg_y=cg_y)[0]
        return m_tot * G * floor_rise(d, cg[1]) / 1000.0
    return {"trail": [joules(t) for t in TRAIL_SCALED],
            "off": joules(cg_y=CG_Y_OFF),
            "both": joules(max(TRAIL_SCALED), CG_Y_OFF)}


def side_landing(cg):
    """The body on its side as the crown lands: the lid's side edge and
    what of the head stands farthest out, on the floor. Returns (what
    lands, the CG's height then mm, the crown's radius from the lid's side
    edge mm, how far past the side face lying flat the body has turned
    deg)."""
    lid = (P.BASE_Y, P.LID_Z1)
    r_edge = P.HEAD_EDGE_R
    lo, hi = P.HEAD_TILT
    # (what, y, z, the radius it is rounded to): the head's top outboard
    # corners, their rounding's centre, and the fork's arm, square
    cands = []
    for i in range(int(round((hi - lo) / 0.5)) + 1):
        t = math.radians(lo + 0.5 * i)
        z = max(P.HEAD_Z - x * math.sin(t) + (P.HEAD_H / 2.0 - r_edge)
                * math.cos(t) for x in (-P.HEAD_L / 2.0 + r_edge,
                                        P.HEAD_L / 2.0 - r_edge))
        cands.append(("the head's top corner, tilted %+.1f deg"
                      % math.degrees(t), P.HEAD_W / 2.0 - r_edge, z, r_edge))
    cands.append(("the fork's arm", FORK_HALF, FORK_TOP, 0.0))

    def turn(c):
        d = math.hypot(lid[0] - c[1], c[2] - lid[1])
        return math.atan2(lid[0] - c[1], c[2] - lid[1]) - math.asin(c[3] / d)
    first = min(cands, key=turn)
    alpha = turn(first)
    # the floor runs from the lid's side edge, turned alpha past the side face
    ey, ez = -math.sin(alpha), math.cos(alpha)
    gy, gz = -lid[0], cg[1] - lid[1]
    height = abs(ey * gz - ez * gy)
    return (first[0], height, math.hypot(lid[0] - first[1], first[2] - lid[1]),
            math.degrees(alpha))


def head_corner(back, sx=-1, sz=1):
    """The centre of the head shell's rounding at one corner in XZ, the head
    tilted `back` deg top back: sx -1 its rear, sz +1 its top."""
    r, t = P.HEAD_EDGE_R, math.radians(back)
    x, z = sx * (P.HEAD_L / 2.0 - r), sz * (P.HEAD_H / 2.0 - r)
    return (x * math.cos(t) - z * math.sin(t),
            P.HEAD_Z + x * math.sin(t) + z * math.cos(t))


def back_landings(cg, m_tot):
    """Backward, about the lid's rear edge: what of the head and its fork
    reaches the floor, and when, as (what, body rotation deg, its radius
    from the edge mm, the energy then J, where it touches (x, z)). The
    crown, the study's own, last."""
    run = stages(cg)
    m_g = m_tot * G / 1000.0
    out = []
    cands = [("the fork's plate, its rear top edge", FORK_PLATE, 0.0)]
    cands += [("the head's rear top edge, tilted %.0f deg top back" % t,
               head_corner(t), P.HEAD_EDGE_R) for t in HEAD_BACK]
    cands.append(("the crown", CROWN, 0.0))
    for what, c, r in cands:
        rr, a = polar(c, LID_EDGE)
        th = a + math.acos(r / rr)
        r_cg, a_cg = polar(cg, LID_EDGE)
        ke = m_g * (run[0][3] - r_cg * math.cos(a_cg - th))
        hit = (c[0] - r * math.sin(th), c[1] - r * math.cos(th))
        out.append((what, math.degrees(th), rr, ke, hit))
    return out


def main():
    b = bodies()
    m_tot = sum(x[1] for x in b)
    cg = (sum(x[1] * x[2] for x in b) / m_tot,
          sum(x[1] * x[3] for x in b) / m_tot)

    print("THE ROBOT THIS FALL IS COMPUTED ON")
    print("-" * 72)
    print("  rebuilt from %d bodies: %.3f kg, CG X %+.2f, CG Z %.2f"
          % (len(b), m_tot, cg[0], cg[1]))
    print("  params.py PACKED_* say    %.3f kg, CG X %+.2f, CG Z %.2f."
          % (P.PACKED_KG, P.PACKED_CG_X, P.PACKED_CG_MM))
    print("  the %.0f g difference is rounding on both sides - this rebuild"
          % (abs(m_tot - P.PACKED_KG) * 1000))
    print("  sums the JSON's per-part figures and params stores two decimals.")
    print("  It is not a missing part.")

    r_cg, a_cg = polar(cg, EDGE)
    rise = r_cg - (cg[1] - EDGE[1])
    print("")
    print("HOW HARD IS IT TO PUSH IT OVER?")
    print("-" * 72)
    print("  the drive axle is at X %+.0f, Z %.1f, its tyre rolling as the body"
          % EDGE)
    print("  pitches. The CG is %.2f mm ahead of it, so it swings about the axle"
          % (cg[0] - EDGE[0]))
    print("  on a %.1f mm radius, %.2f deg from vertical: the body has to pitch"
          % (r_cg, math.degrees(a_cg)))
    print("  that far before the CG passes over the axle. On a tilt table the")
    print("  floor tilts instead, and it tips at %.2f deg."
          % math.degrees(math.atan2(cg[0] - EDGE[0], cg[1])))
    barrier = m_tot * G * rise / 1000.0
    print("  to go over, the CG rises %.1f mm: a %.2f J barrier, which is a"
          % (rise, barrier))
    print("  2 kg object dropped %.0f mm." % (barrier / (2.0 * G) * 1000.0))

    print("")
    print("OVER EVERY EDGE OF THE SUPPORT")
    print("-" * 72)
    d_side, tyre, caster, heading = side_edge(cg[0])
    print("  the support's edges, its casters' contacts at their worst. Sideways")
    print("  the edge slants from a tyre's contact, X %+.0f, Y %+.0f, to a front"
          % tyre)
    print("  caster's, X %+.1f, Y %+.1f, that caster having last rolled at %.1f"
          % (caster[0], caster[1], heading))
    print("  deg; the CG stands %.2f mm inside it in plan. Each side mirrors the"
          % d_side)
    print("  other.")
    print("")
    print("  %-37s %-36s %8s %7s %6s"
          % ("", "", "CG", "energy", "tilt"))
    print("  %-37s %-36s %8s %7s %6s"
          % ("", "", "rises mm", "J", "deg"))
    tips = edges(cg)
    for edge, how, up, tilt in tips:
        print("  %-37s %-36s %8.2f %7.2f %6s"
              % (edge, how, up, m_tot * G * up / 1000.0,
                 "-" if tilt is None else "%.2f" % tilt))
    least = min(tips, key=lambda r: r[2])
    joules = [m_tot * G * r[2] / 1000.0 for r in tips]
    side = [j for r, j in zip(tips, joules) if r[0].startswith("sideways")]
    print("")
    print("  the tilt is the tilt table's, the floor tilting instead. A wheel at")
    print("  its centreline is the support's own point, which the build's tip")
    print("  angles take. As the body rolls sideways the tyre's contact moves out")
    print("  across its %.0f mm tread, and at its worst heading the caster's wheel"
          % P.TYRE_W)
    print("  rolls straight across the edge, its axle %.0f mm up the pivot at that"
          % (P.CASTER_D / 2.0))
    print("  end: each raises the barrier, and the tyre's section, which no filed")
    print("  drawing gives, decides how far.")
    print("  -> the least is %s, about the support's own points:"
          % least[0].split(",")[0])
    print("     %.2f J, the CG rising %.2f mm, against %.2f J backward. With the"
          % (m_tot * G * least[2] / 1000.0, least[2], barrier))
    print("     caster's wheel rolling across the edge, as it does at that")
    print("     heading, sideways still costs %s backward, %.2f J; on the"
          % ("less than" if side[1] < barrier else "more than", side[1]))
    print("     tread's outboard edge it costs %.2f J, and with both %.2f J."
          % (side[2], side[3]))
    print("     Which way costs least turns on the tyre's section; at the")
    print("     support's own points it is %s." % least[0].split(",")[0])
    side_j = side_barriers(cg, m_tot)
    print("  the least sideways is the least over every way the caster last")
    print("  rolled, at params.CASTER_TRAIL's %.0f mm, ASSUMED. Scaled off the"
          % P.CASTER_TRAIL)
    print("  caster's side view the trail is %.0f to %.0f mm, where it is %.2f to"
          % (TRAIL_SCALED + (min(side_j["trail"]),)))
    print("  %.2f J; with the CG %.0f mm off the centreline toward the edge, %.2f"
          % (max(side_j["trail"]), CG_Y_OFF, side_j["off"]))
    print("  J, and with both %.2f J. So tipping sideways costs %.2f to %.2f J."
          % (side_j["both"], side_j["both"], m_tot * G * least[2] / 1000.0))

    print("")
    print("AND THEN IT FALLS - IN THREE STAGES, NOT ONE")
    print("-" * 72)
    run = stages(cg)
    # one fixed axis, on the floor under the axle, all the way down
    floor = (EDGE[0], 0.0)
    r_f, a_f = polar(cg, floor)
    ke_single = m_tot * G * (r_f - r_f * math.cos(
        a_f - landing_angle(CROWN, floor, 0.0))) / 1000.0

    print("  the base's rear bottom edge, deck 1's underside at (%.0f, %.0f),"
          % CORNER)
    print("  reaches the floor first, after %.1f deg, and the pivot moves to it."
          % math.degrees(run[0][2]))
    print("  At %.1f deg the rear face lies flat on the floor, and the pivot"
          % math.degrees(run[1][2]))
    print("  moves to its top, the lid's rear edge at (%.0f, %.0f), until the"
          % LID_EDGE)
    print("  crown lands at %.1f deg. Each pivot after the first is on the"
          % math.degrees(run[2][2]))
    print("  floor, and no energy is lost at a landing.")
    print("")
    print("  %-42s %9s %9s %8s" % ("", "ends at", "CG falls", "energy"))
    for i, (label, _pivot, end, z0, z1) in enumerate(run):
        print("  %-42s %5.1f deg %6.1f mm %6.2f J"
              % ("stage %d, about %s" % (i + 1, label), math.degrees(end),
                 z0 - z1, m_tot * G * (z0 - z1) / 1000.0))
    ke = m_tot * G * (run[0][3] - run[-1][4]) / 1000.0
    print("  %-42s %9s %9s %6.2f J" % ("at crown impact", "", "", ke))
    print("")
    backs = back_landings(cg, m_tot)
    print("  the crown is not what lands first. About the lid's rear edge:")
    for what, deg, rr, joule, _hit in backs:
        print("    %-52s %7.2f deg %7.1f mm %6.2f J" % (what, deg, rr, joule))
    first = min(backs, key=lambda r: r[1])
    print("  so the stage ends at %.2f deg, %.1f mm from the edge, with %.2f J:"
          % (first[1], first[2], first[3]))
    print("  %s. With the head level" % first[0])
    print("  the fork's plate lands first, at %.2f deg, with %.2f J. This study"
          % (backs[0][1], backs[0][3]))
    print("  keeps the crown, which lands last and so brings the most energy;")
    print("  the mast foot below says which loads the foot harder.")
    print("")
    print("  ! as the rear face lands the CG stands %.1f mm inside the lid's"
          % (LID_EDGE[1] - cg[1]))
    print("    edge, so a landing that took the fall's energy would leave the")
    print("    robot on its back; keeping it all is the conservative end.")
    ratio = ke_single / ke
    print("  ! about ONE fixed axis on the floor under the axle, all the way")
    print("    down - a body the floor never meets - it would be %.2f J, %.2fx"
          % (ke_single, ratio))
    if ratio >= 1.0:
        print("    the three stages, even with NO energy lost at a landing.")
    else:
        print("    the three stages: the rolling tyre lifts the CG higher before")
        print("    it goes over, so one fixed axis on the floor is not the bound.")
    omega, r_crown, pivot = impact(b)
    i_last = inertia(b, pivot)
    th_last = run[-1][2]
    assert abs(omega - math.sqrt(2 * ke * 1e6 / i_last)) < 1e-9
    print("")
    print("  inertia about the lid's rear edge  %8.0f kg.mm2" % i_last)
    print("  crown radius from it               %8.1f mm" % r_crown)
    print("  angular velocity at impact         %8.2f rad/s" % omega)
    print("  the crown arrives at               %8.2f m/s"
          % (omega * r_crown / 1000.0))

    print("")
    print("SIDEWAYS, TO THE CROWN")
    print("-" * 72)
    lands, z_end, r_side, past = side_landing(cg)
    crest = [cg[1] + r[2] for r in tips if r[0].startswith("sideways")]
    ke_side = [m_tot * G * (c - z_end) / 1000.0 for c in crest]
    print("  over a slanting edge the landings on the way are three-dimensional")
    print("  and are not computed. The body comes to rest on its side face and")
    print("  turns on over the lid's side edge, Y %.0f, Z %.0f, until the head's"
          % (P.BASE_Y, P.LID_Z1))
    print("  end lands %.2f deg past the side face lying flat, %.1f mm from that"
          % (past, r_side))
    print("  edge: %s, the head's corners being rounded" % lands)
    print("  R%.0f." % P.HEAD_EDGE_R)
    print("  The CG then stands %.2f mm off the floor, so with no energy lost at"
          % z_end)
    print("  a landing the head's end arrives with %.2f J from the crest over the"
          % ke_side[0])
    print("  support's own points, and up to %.2f J from the highest crest"
          % max(ke_side))
    print("  above; backward it is %.2f J." % ke)
    print("  ! its speed and what it does to the mast foot are NOT computed: they")
    print("    need the inertia about the lid's side edge, and the model's data")
    print("    gives each part's X and Z but not its Y.")

    print("")
    print("WHAT THAT DOES TO THE MAST FOOT")
    print("-" * 72)
    # above the base's top, as deck-load.py cuts it
    upper = [x for x in b if x[3] >= P.SKIRT_Z1 and on_mast(x[0])]
    print("  the backward fall, the one followed to the crown. The foot is a")
    print("  SECTION of a body that is all decelerating together,")
    print("  so what it carries is the floor's force on everything above it")
    print("  LESS that mass's own inertia. %.2f kg stands above the cut."
          % sum(x[1] for x in upper))
    print("")
    demo = section_moment(b, pivot, th_last, CROWN, ke / 0.100, CUT, upper)
    print("  at %.0f mm of stopping distance, to show the two terms:"
          % 100.0)
    print("    force on the crown                    %8.1f N" % (ke / 0.100))
    print("    angular deceleration                  %8.1f rad/s2" % demo[1])
    print("    net internal moment at the foot       %8.1f N.m" % demo[0])
    print("    the same force x the %.3f m lever      %8.1f N.m  <- held still"
          % ((CROWN[1] - DECK_TOP) / 1000.0,
             ke / 0.100 * (CROWN[1] - DECK_TOP) / 1000.0))
    print("  force x lever treats the mast as if it were held still; its own")
    print("  inertia relieves the foot.")
    print("")
    print("  %-12s %10s %12s %12s" % ("stopping", "force", "at the foot",
                                      "vs design"))
    print("  %-12s %10s %12s %12s" % ("distance", "N", "N.m",
                                      "%.1f N.m" % P.MAST_DESIGN_NM))
    rows = []
    for d in STOP_MM:
        f = ke / (d / 1000.0)
        m, _ = section_moment(b, pivot, th_last, CROWN, f, CUT, upper)
        rows.append((d, f, m))
        print("  %-12s %10.0f %12.0f %11.1fx"
              % ("%.0f mm" % d, f, m, m / P.MAST_DESIGN_NM))
    best = rows[-1][2] / P.MAST_DESIGN_NM
    ratios = []
    for what, deg, _rr, joule, hit in backs[:-1]:
        ratios += [section_moment(b, pivot, math.radians(deg), hit,
                                  joule / (d / 1000.0), CUT, upper)[0] / m
                   for d, _f, m in rows]
    print("  landing on what lands first instead, the fork's plate or the head")
    print("  tilted back, the foot sees %.2f to %.2f times these at the same"
          % (min(ratios), max(ratios)))
    print("  stopping distance: the crown's figures are %s."
          % ("the larger, so they are kept" if max(ratios) <= 1.0
             else "NOT the larger everywhere"))

    print("")
    print("WHAT THIS MEANS")
    print("-" * 72)
    least_j = m_tot * G * least[2] / 1000.0
    print("  1. Tipping costs only %.1f J, %s at the support's own points, and"
          % (least_j, least[0].split(",")[0]))
    print("     %.1f J at the caster's scaled trail with the CG %.0f mm off the"
          % (side_j["both"], CG_Y_OFF))
    print("     centreline; the CG only has to rise %.1f mm. Backward over the"
          % least[2])
    print("     drive axle it costs %.1f J, the CG rising %.1f mm. That is the"
          % (barrier, rise))
    print("     real problem: this robot goes over easily, and in more than one")
    print("     direction.")
    print("  2. The mast foot's load spans %.1fx to %.0fx the design case"
          % (best, rows[0][2] / P.MAST_DESIGN_NM))
    print("     across the stopping distances above, and at the generous end")
    print("     it is INSIDE it. It is not proven either way, because the")
    print("     stopping distance is unmeasured and the answer turns entirely")
    print("     on it.")
    print("  3. A fall is not a section-sizing question - a factor of %.0f"
          % (rows[0][2] / rows[-1][2]))
    print("     between the ends of that table is not something a thicker")
    print("     spine addresses. It is a don't-fall-over problem, or an")
    print("     absorb-it-elsewhere problem.")
    print("")
    print("WHAT THIS IS NOT")
    print("-" * 72)
    for line in ("a stress. It is a moment against a moment. The section "
                 "checks are deck-load.md's strips, spine-loads.md's hand "
                 "model and the chassis plan's v3.9 base FEA.",
                 "an impact analysis. Force = energy / distance is the crudest "
                 "model there is. No contact stiffness, no wave, no plastic "
                 "hinge, no idea which part yields first.",
                 "a prediction of the stopping distance, which is the whole "
                 "answer and is unmeasured. The table is a range.",
                 "an energy balance at the landings. Taking ZERO loss at "
                 "each is conservative; a real corner strike, or a face "
                 "landing flat, absorbs some.",
                 "a fall followed sideways or forward to the mast foot. The "
                 "energy to tip is computed over every edge, and sideways "
                 "the energy at the crown's impact; the landings about a "
                 "slanting edge, the inertia about a side edge and the "
                 "foot's load sideways are not, since the model's data "
                 "carries no part's Y. A forward fall's landing on the "
                 "bumper is the forward rigid-wall stop's question.",
                 "the tyre's section. Sideways the tyre's contact moves out "
                 "across its tread; its profile is on no filed drawing, so "
                 "the barrier there is given at the centreline, a floor, and "
                 "at the tread's outboard edge.",
                 "the tyres slipping. Stage 1 takes the drive tyres rolling "
                 "or turning freely about the axle; a tyre that skids moves "
                 "the pivot.",
                 "a drop test. Nothing here has been built, dropped or "
                 "measured."):
        first = True
        for chunk in _wrap(line, 68):
            print("  %s %s" % ("-" if first else " ", chunk))
            first = False


def _wrap(text, w):
    out, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > w:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        out.append(line)
    return out


if __name__ == "__main__":
    main()
