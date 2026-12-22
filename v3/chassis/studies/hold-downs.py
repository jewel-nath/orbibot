"""Deck 1's hold-downs: what holds each item, and how hard it can be shaken
before its hold-down gives (the chassis plan's step 3.7, ADR-0026).

Every item on deck 1 is held by 6061 parts screwed into the deck's own M4
thread, and so is each front cliff sensor's printed block, up under it
through 6061 sleeves (ADR-0034). Where the screws clamp an item, or the tray
it stands on, metal to metal, it holds until the clamp gives: it slides when
its load passes the screws' preload times the friction, and it tips off when
the load's moment about its far edge passes theirs. Where an item is only
captured - the pack under its bars, the PC under the shelf plate, a cliff
block on its washers - what holds it is what it bears on: the bars or the
plate in bending, the printed lips or frame round it, the PETG under the
washers.

Each figure is an acceleration in g, the item's weight that many times over
in the worst direction, at which the first part of its path gives. There is
no criterion to hold it to. The fall case finds the base's deceleration set
by how short a distance the head stops in, which nothing has measured, so
this prints the stop at which each item's figure is reached.

WHAT IS BORROWED. The preload, the thread rule and the friction are
shell-fixing.py's, from mast-foot-fixing.py; PETG's strength across its
layers is mast-foot-fixing.py's; the fall is fall-case.py's, backward over
the drive axle, the only way over it runs.

Standalone: imports no CAD. Reads params.py, the layout build's joints and
masses, and the sibling studies.
"""

import importlib.util
import json
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mf = _study("mast-foot-fixing")
sh = _study("shell-fixing")
fc = _study("fall-case")

G = 9.81
MU = mf.JOINT_MU                    # 6061 on 6061, dry - ASSUMED
ACROSS = mf.PETG_INTERLAYER         # PETG across its layers - ASSUMED
AL_YIELD = P.MATERIALS["6061-T6 aluminium"]["yield_mpa"]
M = P.ISO_METRIC[P.HOLD_M]
DECK_TOP = P.DECK_Z + P.DECK_T

with open(paths.PRINT_GEOMETRY) as _f:
    _MODEL = json.load(_f)
JOINTS = dict((j["name"], j) for j in _MODEL["joints"])
PARTS = _MODEL["parts"]


def mass(*names):
    """Mass, and the CG's X and Z, of these parts as the build weighed them."""
    kg = sum(PARTS[n]["kg"] for n in names)
    return (kg, sum(PARTS[n]["kg"] * PARTS[n]["x"] for n in names) / kg,
            sum(PARTS[n]["kg"] * PARTS[n]["z"] for n in names) / kg)


# What a tapped thread loses at each end: the screw's tip chamfer, half to
# one pitch, and the hole's entry chamfer, a 90 deg countersink from the tap
# drill out to the major diameter - ASSUMED. Each screw stops at its
# thread's far face, so both stand inside the thread.
TIP_CHAMFER = (0.5 * M["pitch"], 1.0 * M["pitch"])
ENTRY_CHAMFER = (M["d"] - M["tap"]) / 2.0


def effective(engage):
    """(least, most) of a thread's engagement the chamfers leave, mm."""
    return (engage - TIP_CHAMFER[1] - ENTRY_CHAMFER,
            engage - TIP_CHAMFER[0] - ENTRY_CHAMFER)


def clamp(joint):
    """Each screw's preload: the usual 70 % of proof, or less where its
    thread in 6061, at the least the chamfers leave, would strip first; and
    how many there are, and the thread they fill."""
    j = JOINTS[joint]
    strip = sh.strip_n(M["d"], effective(j["engage"])[0], "6061")
    return min(sh.preload_n(M["As"]), strip), j["count"], j["engage"]


def in_g(force, kg):
    return force / (kg * G)


def bolts_at(joint):
    """Each screw's (x, y) in a joint, as the build drew it."""
    return [(a[0], a[1]) for a in JOINTS[joint]["at"]]


def bar_stations():
    """At each station deck 1 is tapped for, the pack's bars' X and the
    share of the cells the nearer bar takes, the cells' CG standing where
    the build weighed it from the pack's rear end: (station, bars, CG X,
    share). Every bar's posts must land on a tapped row."""
    _kg, x, _z = mass("Battery_8S")
    drawn = sorted(set(x for x, _y in bolts_at("PackBolt")))
    assert drawn == sorted(P.PACK_BAR_X), drawn
    out = []
    for station in P.PACK_STATIONS:
        bars = tuple(station + b for b in P.PACK_BAR_IN)
        assert all(round(b, 6) in P.PACK_ROW_X for b in bars), station
        cg = station + (x - P.PACK_X_REAR)
        share = max(cg - bars[0], bars[1] - cg) / (bars[1] - bars[0])
        out.append((station, bars, cg, share))
    return out


def bar_lift():
    """What the pack's two bars hold up, in N: each simply supported between
    its posts and loaded across the cells' width, and the nearer bar to the
    cells' middle taking its lever's share at the worst station."""
    span = 2 * P.PACK_POST_Y
    section = P.PACK_BAR_W * P.HOLD_T ** 2 / 6.0
    one = 4.0 * AL_YIELD * section / (span - P.PACK_W / 2.0)
    share = max(s for _st, _b, _x, s in bar_stations())
    return one / share, one, share


def lip(length, arm):
    """What a printed lip `length` long holds, in N, bent across its layers
    about its root by a push `arm` above it."""
    return ACROSS * length * P.PACK_LIP_T ** 2 / (6.0 * arm)


def pad_lift():
    """What the shelf plate holds up over the PC, in N: each pad's load taken
    to its nearest post by a strip of plate the pad's width, a floor under
    the plate's real strength, the worst pad for all four."""
    side = 15.0
    pads = [(x + side / 2, y + side / 2)
            for x in (P.PC_X0 + 5.0, P.PC_X1 - 5.0 - side)
            for y in (P.PC_Y0 + 5.0, P.PC_Y1 - 5.0 - side)]
    arm = max(min(math.hypot(px - x, py - y) for x, y in P.PC_POSTS)
              for px, py in pads)
    return 4 * AL_YIELD * side * P.HOLD_T ** 2 / 6.0 / arm, arm


def pry(preload, lever, height):
    """The push at a height that tips a clamped part off about its far edge,
    two screws `lever` inside it holding it down."""
    return 2 * preload * lever / height


def tip(preload, levers, height):
    """The same, each screw at its own lever from the edge it tips about."""
    return preload * sum(levers) / height


def stop_g(stop, x, z):
    """The deceleration, in g, of the base at (x, z) when the head stops in
    `stop` mm in a fall backward: fall_stop() the other way round."""
    omega, crown, pivot = fc.impact(fc.bodies())
    r, _ = fc.polar((x, z), pivot)
    return omega ** 2 * crown * r / (2.0 * stop * G * 1000.0)


# The fall case's shortest stop of the head.
FALL_STOP_MIN = min(fc.STOP_MM)

# A front cliff block's sleeves, each round its screw: their end faces are
# the metal the clamp bears on, and the clamp pivots on their edge, not on
# the printed block's face beyond them.
CLIFF_SLEEVE_R = P.SLEEVE_OD_OVER_D * M["d"] / 2.0
# What holds the block itself: each screw's ISO 7093-1 large washer, its
# ring past the sleeve's pocket bearing on the PETG; and the pocket's wall
# against the sleeve, sideways. The block is the deck's underside down to
# CLIFF_BLOCK_Z0 round each screw.
CLIFF_POCKET_D = P.SLEEVE_OD_OVER_D * M["d"] + 2 * P.SLEEVE_FIT
CLIFF_RING = math.pi / 4.0 * (P.CLIFF_WASHER_OD ** 2 - CLIFF_POCKET_D ** 2)
CLIFF_BLOCK_H = P.DECK_Z - P.CLIFF_BLOCK_Z0


def cliff_load():
    """What one front cliff block's screws hold: the block, the sensor
    placeholder hung under it and its two sleeves, as the build weighed
    them, as (kg, CG X, CG Z). The sleeves are one part for both blocks."""
    kg_b, xb, zb = mass("CliffBlock_L", "Cliff_L")
    s = PARTS["CliffSleeves"]
    kg_s = s["kg"] / 2.0
    kg = kg_b + kg_s
    return kg, (kg_b * xb + kg_s * s["x"]) / kg, (kg_b * zb + kg_s * s["z"]) / kg


def block_load():
    """What one front cliff block's washers hold up: the block and the
    sensor placeholder hung under it, as the build weighed them, as (kg,
    CG X, CG Z). The sleeves are clamped, and hang on nothing."""
    return mass("CliffBlock_L", "Cliff_L")


def block_rear():
    """X of the block's rear end, round its rear screw's pad: where deck 1
    bears down on it when a load ahead of the screws pries it."""
    return min(x for x, _y in cliff_screws()) - (CLIFF_POCKET_D / 2.0
                                                  + P.CLIFF_BLOCK_WALL)


def block_pry(x_cg):
    """How many times a downward load at x_cg the front washer bears, the
    block levering about its rear end on deck 1's underside; taken all on
    the front washer, at its screw."""
    x_f = max(x for x, _y in cliff_screws())
    rear = block_rear()
    return max(1.0, (x_cg - rear) / (x_f - rear))


def cliff_screws():
    """One front cliff block's two screws in plan, as the build drew them."""
    return [(x, y) for x, y in bolts_at("CliffBolt") if y > 0]


def cliff_tip(preload, depth, u):
    """The push, at `depth` under deck 1, that tips a front cliff block off
    along the plan direction u: it pivots on the sleeves' far edge that way,
    each screw at its own lever behind it."""
    along = [x * u[0] + y * u[1] for x, y in cliff_screws()]
    edge = max(along) + CLIFF_SLEEVE_R
    return tip(preload, [edge - a for a in along], depth)


def cliff_pull(preload, n, x_cg):
    """The pull straight down that takes a front cliff block off deck 1: the
    screws' preload, or less where the load hangs ahead of the front
    sleeve's edge and pries about it. Taken in X, where the load's offset
    from the screws is."""
    xs = [x for x, _y in cliff_screws()]
    edge = max(xs) + CLIFF_SLEEVE_R
    if x_cg <= edge:
        return n * preload
    return min(n * preload, tip(preload, [edge - x for x in xs], x_cg - edge))


def cliff_section(aim):
    """Where a front cliff block, printed for `aim`, is thinnest behind the
    sensor it holds: its section at the body's top rear corner, across the
    block's width in front of its tongue. (width, thickness, the sensor's
    centre's arm ahead of it), mm."""
    (x_r, z_r) = P.cliff_body_xz(aim)[0]
    width = P.CLIFF_Y + P.CLIFF_W / 2.0 - P.CLIFF_BLOCK_Y0
    x_s = P.CLIFF_X + P.CLIFF_H / 2.0 * math.sin(math.radians(aim))
    return width, P.DECK_Z - z_r, x_s - x_r


def cliff_bend_g(aim):
    """The acceleration, in g, at which the sensor hung under its block bends
    the block at cliff_section(), PETG across its layers."""
    width, thick, arm = cliff_section(aim)
    return in_g(ACROSS * width * thick ** 2 / 6.0 / arm, PARTS["Cliff_L"]["kg"])


def driver_edges():
    """What the driver and its upright tip about, as drawn: the feet's rear
    ends, the driver's front, and its two ends; and the web's gap to the
    base plug's flange, and the feet's to its sides."""
    web = P.DRV_X0 - P.DRV_WEB_T
    flange = P.MAST_FOOT / 2.0
    return {"rear": web - P.DRV_FOOT_L, "front": P.DRV_X1,
            "ends": (P.DRV_Y0, P.DRV_Y1),
            "web gap": web - flange,
            "foot gap": P.DRV_Y1 - P.DRV_FOOT_W - flange}


DRV_STRIP, DRV_RAIL = P.DRV_STRIP, P.DRV_RAIL


def upright_sections():
    """The driver's upright bent fore and aft, as (what, width, thickness,
    the push's arm above it, mm, and how many share it). The push at the
    upright's CG goes down the web's two end strips, from where the window
    starts, and into the two feet, each held down by its screw behind the
    web; prying on a foot's rear end gives its screw hole the same moment
    as its root."""
    _kg, _x, z = mass("Driver_ZLAC8015D", "DriverBracket")
    up = z - DECK_TOP
    strip = DRV_STRIP + P.DRV_WEB_EXT
    root = max(DRV_RAIL, P.DRV_FOOT_T)
    return [("the web's end strips, bent above the feet", strip, P.DRV_WEB_T,
             up - root, 2),
            ("a foot at its screw hole", P.DRV_FOOT_W - M["clear"],
             P.DRV_FOOT_T, up, 2),
            ("a foot's root, at the web", P.DRV_FOOT_W, P.DRV_FOOT_T, up, 2)]


def bend_g(width, thick, arm, n, kg, plastic=False):
    """The acceleration at which n sections `width` x `thick` mm, a push
    `arm` mm away, first yield, or go fully plastic, in 6061."""
    modulus = width * thick ** 2 / (4.0 if plastic else 6.0)
    return in_g(n * AL_YIELD * modulus / arm, kg)


def fall_stop(g, x, z):
    """How short a stop the head has to make, in a fall backward, for the
    base at (x, z) to decelerate at `g`: it turns about the lid's rear edge
    as the head lands."""
    omega, crown, pivot = fc.impact(fc.bodies())
    r, _ = fc.polar((x, z), pivot)
    return omega ** 2 * crown * r / (2.0 * g * G * 1000.0)


def rows():
    """Each item: (name, [(what gives, g, in the X-Z plane)], its CG). The
    flag says whether a load in the robot's X-Z plane - a fall backward -
    reaches that path; a path only a sideways load reaches says False."""
    out = []

    # the driver on its upright, and the upright on deck 1 by its two feet;
    # the driver stands on its back on the deck, so it tips with the upright
    p_d, n_d, _e = clamp("DriverBolt")
    p_f, n_f, _e = clamp("DriverFootBolt")
    kg_d, x, z = mass("Driver_ZLAC8015D")
    kg_u, xu, zu = mass("Driver_ZLAC8015D", "DriverBracket")
    edge = driver_edges()
    feet = bolts_at("DriverFootBolt")
    up = zu - DECK_TOP
    back = tip(p_f, [fx - edge["rear"] for fx, _fy in feet], up)
    fwd = tip(p_f, [edge["front"] - fx for fx, _fy in feet], up)
    side = min(tip(p_f, [abs(fy - ey) for _fx, fy in feet], up)
               for ey in edge["ends"])
    strips, hole, _root = upright_sections()
    out.append(("the driver", [
        ("slides on its upright, %d screws" % n_d, in_g(MU * n_d * p_d, kg_d),
         True),
        ("the upright slides on deck 1, %d screws" % n_f,
         in_g(MU * n_f * p_f, kg_u), True),
        ("the upright tips back off its feet's rear ends", in_g(back, kg_u),
         True),
        ("the upright tips forward about the driver's front",
         in_g(fwd, kg_u), True),
        ("the upright tips sideways about one end", in_g(side, kg_u), False),
        ("the web's end strips yield, bent above the feet",
         bend_g(*strips[1:], kg_u), True),
        ("a foot yields at its screw hole", bend_g(*hole[1:], kg_u), True),
    ], (xu, zu)))

    # the pack, captured
    lift, _one, share = bar_lift()
    kg_p, xp, zp = mass("Battery_8S", "PackPads")
    out.append(("the pack", [
        ("its bars bend, %s %.0f %%" % (
            "each taking" if abs(share - 0.5) < 1e-9 else "the nearer taking",
            100 * share), in_g(lift, kg_p), True),
        ("a side lip bends, the cells pushing its top edge",
         in_g(lip(P.PACK_L + 2 * P.PACK_FIT, P.PACK_LIP_H), kg_p), False),
        ("an end lip bends, the cells' ends flat on it",
         in_g(lip(P.PACK_W + 2 * P.PACK_FIT, P.PACK_LIP_H / 2.0), kg_p),
         True),
    ], (xp, zp)))

    # the power block's tray, clamped
    p_t, n_t, _e = clamp("PowerTrayBolt")
    kg_b, xb, zb = mass("PowerBlock", "PowerTray", "PowerSpacers")
    xs = sorted(set(x for x, _y in P.POWER_POSTS))
    ys = sorted(set(y for _x, y in P.POWER_POSTS))
    out.append(("the power block's tray", [
        ("slides, %d screws" % n_t, in_g(MU * n_t * p_t, kg_b), True),
        ("tips off its spacers", in_g(pry(p_t, min(xs[-1] - xs[0],
                                                   ys[-1] - ys[0]),
                                          zb - DECK_TOP), kg_b), True),
    ], (xb, zb)))

    # the PC's stack, clamped, and the PC in it, captured
    p_s, n_s, _e = clamp("ShelfBolt")
    stack = ("MiniPCTray", "MiniPCSpacers", "MiniPC_SER5Pro", "MiniPCFrame",
             "MiniPCPads", "ShelfPlate", "ControlShelf")
    kg_s, xk, zk = mass(*stack)
    px = sorted(set(x for x, _y in P.PC_POSTS))
    py = sorted(set(y for _x, y in P.PC_POSTS))
    out.append(("the PC and its shelf, one stack", [
        ("slides, %d screws" % n_s, in_g(MU * n_s * p_s, kg_s), True),
        ("tips off its spacers", in_g(pry(p_s, min(px[1] - px[0],
                                                   py[-1] - py[0]),
                                          zk - DECK_TOP), kg_s), True),
    ], (xk, zk)))
    kg_c, xc, zc = mass("MiniPC_SER5Pro")
    lift, _arm = pad_lift()
    frame = ACROSS * min(P.PC_X1 - P.PC_X0, P.PC_Y1 - P.PC_Y0) \
        * P.PC_FRAME_T ** 2 / (6.0 * P.PC_FRAME_H)
    out.append(("the PC in its stack", [
        ("the shelf plate bends over its pads", in_g(lift, kg_c), True),
        ("its frame's wall bends, pushed at its top edge", in_g(frame, kg_c),
         True),
    ], (xc, zc)))

    # each front cliff block's sleeves, clamped up under deck 1, carrying
    # the block and its sensor hung under it (ADR-0034)
    p_c, _n, _e = clamp("CliffBolt")
    n_c = len(cliff_screws())
    kg_k, xk, zk = cliff_load()
    depth = P.DECK_Z - zk
    dirs = [(math.cos(math.radians(a)), math.sin(math.radians(a)))
            for a in range(0, 360, 1)]
    out.append(("each cliff block's sleeves, clamped", [
        ("slide, %d screws" % n_c, in_g(MU * n_c * p_c, kg_k), True),
        ("pull off deck 1, %d screws" % n_c,
         in_g(cliff_pull(p_c, n_c, xk), kg_k), True),
        ("tip fore or aft off their edge",
         in_g(min(cliff_tip(p_c, depth, u) for u in ((1, 0), (-1, 0))),
              kg_k), True),
        ("tip off their edge, the worst way in plan",
         in_g(min(cliff_tip(p_c, depth, u) for u in dirs), kg_k), False),
    ], (xk, zk)))

    # the block itself, on its washers' rings and round its sleeves
    kg_b, xb, zb = block_load()
    pry_f = block_pry(xb)
    out.append(("each cliff block, on its washers", [
        ("the PETG under the front washer's ring crushes",
         in_g(sh.PETG_F * CLIFF_RING / pry_f, kg_b), True),
        ("the front washer punches up through the block",
         in_g(sh.pull_through(P.CLIFF_WASHER_OD, CLIFF_BLOCK_H, "PETG")
              / pry_f, kg_b), True),
        ("its pockets' walls crush on the sleeves, sideways",
         in_g(n_c * sh.PETG_F * CLIFF_POCKET_D * CLIFF_BLOCK_H, kg_b), True),
        ("the block bends behind its sensor, across its layers",
         min(cliff_bend_g(a) for a in P.CLIFF_AIM), True),
    ], (xb, zb)))
    return out


def main():
    print("")
    print("DECK 1'S HOLD-DOWNS - computed, not tested")
    print("=" * 72)
    print("  every item on deck 1 is held by 6061 parts screwed into the deck's")
    print("  own %s thread (ADR-0026). A figure is the acceleration, in g, at"
          % P.HOLD_M)
    print("  which the first part of an item's path gives, in the worst")
    print("  direction. There is no criterion for it.")

    print("")
    print("1. THE SCREWS")
    print("-" * 72)
    print("  %-15s %5s %7s %10s %7s %7s  %s"
          % ("", "count", "thread", "effective", "strips", "preload", "into"))
    for name, into in (("DriverBolt", "the upright's 6061 web"),
                       ("DriverFootBolt", "deck 1"),
                       ("PackBolt", "deck 1, through a post"),
                       ("PowerTrayBolt", "deck 1, through a spacer"),
                       ("ShelfBolt", "deck 1, through 2 spacers"),
                       ("CliffBolt", "deck 1, up through a sleeve")):
        pre, n, engage = clamp(name)
        low, high = effective(engage)
        strip = sh.strip_n(M["d"], low, "6061")
        assert strip > sh.preload_n(M["As"]), "%s strips first" % name
        print("  %-15s %5d %4.1f mm  %4.2f-%4.2f %5.0f N %5.0f N  %s"
              % (name, n, engage, low, high, strip, pre, into))
    print("  each screw stops at its thread's far face, so its tip's chamfer,")
    print("  %.2f to %.2f mm, half to one pitch, and the hole's entry chamfer,"
          % TIP_CHAMFER)
    print("  %.2f mm, a 90 deg countersink from the %.1f mm tap drill to the"
          % (ENTRY_CHAMFER, M["tap"]))
    print("  major diameter, both ASSUMED, stand inside it; at the least")
    print("  engagement each thread in 6061 strips above the %.0f N preload, %.0f %%"
          % (sh.preload_n(M["As"]), 100 * sh.PRELOAD_FRAC))
    print("  of proof. Friction at mu %.2f, ASSUMED." % MU)

    print("")
    print("2. WHAT EACH ITEM HOLDS")
    print("-" * 72)
    table = rows()
    least = None
    for item, gives, (x, z) in table:
        print("  %s, CG X %+.0f Z %.0f:" % (item, x, z))
        for what, g, _plane in gives:
            print("    %-52s %6.0f g" % (what, g))
            if least is None or g < least[2]:
                least = (item, what, g, x, z)
    item, what, g, x, z = least
    print("")
    print(textwrap.fill("-> the least is %s, at %.0f g: %s." % (item, g, what),
                        width=72, initial_indent="  ",
                        subsequent_indent="     "))
    print("     Lifting the pack is its bars' bending: the cells are captured,")
    print("     not clamped, their pads printed to the measured pack. The PC")
    print("     is the same under the shelf plate.")

    edge = driver_edges()
    slip = M["clear"] - M["d"]
    print("")
    print("  the driver's upright: its web stands %.1f mm in front of the base"
          % edge["web gap"])
    print("  plug's flange and each foot %.1f mm beside it, more than the %.1f mm"
          % (edge["foot gap"], slip))
    print("  a foot's screw can slip in its %.1f mm hole. So a slide brings the"
          % M["clear"])
    print("  screws to bear in their holes before the upright meets the flange:")
    print("  the flange is no stop for it.")

    kg_u, _x, zu = mass("Driver_ZLAC8015D", "DriverBracket")
    print("")
    print("  the upright bent fore and aft, in 6061 at its %.0f MPa yield: the"
          % AL_YIELD)
    print("  push at its CG, %.1f mm up, goes down the web's two end strips"
          % (zu - DECK_TOP))
    print("  from %.0f mm up, where the window starts, and into the two feet,"
          % max(DRV_RAIL, P.DRV_FOOT_T))
    print("  each held down by its screw %.0f mm behind the web; prying on a"
          % P.DRV_FOOT_BOLT_X)
    print("  foot's rear end gives its screw hole the same moment as its root.")
    print("    %-50s %11s %14s" % ("", "first yield", "fully plastic"))
    for what, width, thick, arm, n in upright_sections():
        print("    %-50s %9.0f g %12.0f g"
              % ("%s, %g x %g mm" % (what, width, thick),
                 bend_g(width, thick, arm, n, kg_u),
                 bend_g(width, thick, arm, n, kg_u, plastic=True)))

    print("")
    print("  the pack's bars, %.0f and %.0f mm in from its rear end, at each"
          % P.PACK_BAR_IN)
    print("  station deck 1 is tapped for:")
    print("")
    print("  %10s  %16s  %12s  %s" % ("station X", "bars at X", "cells' CG X",
                                      "the nearer bar takes"))
    for station, bars, cg, share in bar_stations():
        print("  %10.0f  %7.0f / %6.0f  %12.0f  %5.0f %%%s"
              % (station, bars[0], bars[1], cg, 100 * share,
                 "   drawn" if station == P.PACK_X_REAR else ""))
    print("  at every station each bar's posts land on one of deck 1's %d"
          % len(P.PACK_ROW_X))
    print("  tapped rows, %d taps in all." % (2 * len(P.PACK_ROW_X)))

    p_c, _n, engage = clamp("CliffBolt")
    n_c = len(cliff_screws())
    low, high = effective(engage)
    strips = [sh.strip_n(M["d"], e, "6061") for e in (low, high)]
    assert min(strips) > p_c, "a cliff screw strips first"
    kg_k, xk, zk = cliff_load()
    kg_b, xb, zb = block_load()
    pry_f = block_pry(xb)
    print("")
    print("  each front cliff block hangs under deck 1 on %d %s x %.0f, up from"
          % (n_c, P.HOLD_M, P.CLIFF_SCREW_L))
    print("  below, each on an ISO 7093-1 %.0f x %.0f washer, through a 6061 sleeve"
          % (P.CLIFF_WASHER_OD, P.CLIFF_WASHER_T))
    print("  %.0f mm across, flush with both the block's faces, into the deck's"
          % (2 * CLIFF_SLEEVE_R))
    print("  thread: %.1f mm of it, %.2f to %.2f past the chamfers, which strips at"
          % (engage, low, high))
    print("  %.0f to %.0f N, %.2f to %.2fx the %.0f N preload. The screws stand at"
          % (strips[0], strips[1], strips[0] / p_c, strips[1] / p_c, p_c))
    print("  X %s, Y +-%s."
          % (" / ".join("%.1f" % x for x, _y in cliff_screws()),
             " / ".join("%.1f" % y for _x, y in cliff_screws())))
    print("  the clamp holds the sleeves, metal to metal, and through them the")
    print("  block: %.1f g, the block %.1f, the sensor placeholder %.1f and its"
          % (1000 * kg_k, 1000 * PARTS["CliffBlock_L"]["kg"],
             1000 * PARTS["Cliff_L"]["kg"]))
    print("  two sleeves %.1f, their CG at X %.1f, %.1f mm under the deck. It tips"
          % (1000 * PARTS["CliffSleeves"]["kg"] / 2.0, xk, P.DECK_Z - zk))
    print("  on the sleeves' edge, %.1f mm round each screw." % CLIFF_SLEEVE_R)
    print("  the block itself is not clamped: it hangs on the washers, each")
    print("  holding it up by the ring of PETG past its sleeve's %.1f mm pocket,"
          % CLIFF_POCKET_D)
    print("  %.2f mm wide, %.1f mm2, the block %.1f mm deep round each screw. They"
          % ((P.CLIFF_WASHER_OD - CLIFF_POCKET_D) / 2.0, CLIFF_RING,
             CLIFF_BLOCK_H))
    print("  hold up %.1f g, the block and the sensor, their CG at X %.1f, %.1f mm"
          % (1000 * kg_b, xb, P.DECK_Z - zb))
    print("  under the deck: ahead of both screws, so the block levers about its")
    print("  rear end, X %.1f, on deck 1's underside, and the front washer bears"
          % block_rear())
    print("  %.2fx the load, taken all on it. The PETG under a ring crushes at"
          % pry_f)
    print("  %.0f N, at PETG's %.0f MPa; a washer punches up through the block at"
          % (sh.PETG_F * CLIFF_RING, sh.PETG_F))
    print("  %.0f N, sheared round its edge at %.0f MPa; sideways the pockets'"
          % (sh.pull_through(P.CLIFF_WASHER_OD, CLIFF_BLOCK_H, "PETG"),
             sh.PETG_SHEAR))
    print("  walls bear on the sleeves, %.1f x %.1f mm each, crushed at %.0f MPa;"
          % (CLIFF_POCKET_D, CLIFF_BLOCK_H, sh.PETG_F))
    print("  all ASSUMED. The sensor hangs from the block's skin over it; behind")
    print("  it, at the body's top rear corner, the block is, at each aim a")
    print("  reprint may take:")
    for a in P.CLIFF_AIM:
        width, thick, arm = cliff_section(a)
        print("    %4.1f deg   %.1f mm wide, %.2f thick, the sensor %.2f mm ahead"
              ": %.0f g" % (a, width, thick, arm, cliff_bend_g(a)))
    print("  bent across its layers at PETG's %.0f MPa, ASSUMED."
          % ACROSS)
    print("  against the fall, each way it gives over the deceleration the head")
    print("  stopping in %.0f mm, the fall case's shortest stop, gives it there:"
          % FALL_STOP_MIN)
    for item, gives, (x, z) in table:
        if not item.startswith("each cliff block"):
            continue
        worst_1mm = stop_g(FALL_STOP_MIN, x, z)
        print("    %s:" % item)
        for what, g, plane in gives:
            margin = g / worst_1mm
            print("      %-52s %6.0fx%s" % (what, margin,
                                           "" if plane else ", not in a fall"))
            assert margin > 1.0, "a cliff block gives in the fall's shortest stop"

    print("")
    print("3. AGAINST THE FALL")
    print("-" * 72)
    print("  going over backward, the base turns about the drive axle, its rear")
    print("  bottom edge and then the lid's rear edge until the head lands, and")
    print("  it stops as fast as the head does (fall-case.py). The fall stays in")
    print("  the robot's X-Z plane, so only the paths a load in that plane")
    print("  reaches count: the pack's bars and end lip, not its side lips; the")
    print("  driver's flange and its upright's slide, tipping and bending")
    print("  fore-aft, not sideways. Each takes the whole deceleration, which")
    print("  overstates a path it partly loads:")
    print("")
    print("  %-36s %8s   %s" % ("", "holds", "if the head stops in"))
    for item, gives, (x, z) in table:
        g = min(v for _w, v, plane in gives if plane)
        stop = fall_stop(g, x, z)
        print("  %-36s %6.0f g   %s" % (item, g, "%5.1f mm" % stop
                                         if stop >= 0.05 else "under 0.1 mm"))
    print("")
    print("  fall-case.md tabulates the head stopping in 1 to 100 mm and has no")
    print("  figure for how short its stop really is. An item nearer the lid's")
    print("  rear edge, the last pivot, turns slower and stops more gently.")

    print("")
    print("WHAT THIS DOES NOT SETTLE")
    print("-" * 72)
    print("  - how the power block's parts and the shelf's hold to their tray")
    print("    and plate: nothing in either is selected.")
    print("  - the pads' height, printed to the measured pack and PC at")
    print("    assembly; how hard they press is not priced.")
    print("  - a fall forward or sideways: fall-case.py gives what each costs,")
    print("    but not how hard an item on deck 1 is stopped in it.")
    print("  - how each cliff sensor is screwed to its block, into the skin")
    print("    over it: no sensor is selected. A block hangs, so its own")
    print("    weight adds 1 g to a pull down, which its figures leave out.")
    print("  - the friction and PETG's strength across its layers are ASSUMED,")
    print("    and nothing here is tested.")
    print("=" * 72)


if __name__ == "__main__":
    main()
