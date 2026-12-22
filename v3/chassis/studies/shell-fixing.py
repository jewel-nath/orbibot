"""How the PETG shells above the skirt are held on, and what size bolt does it.

Run:  python chassis/studies/shell-fixing.py    (plain python - no FreeCAD)

fastener-scheme.py counted 19 joints and found that seven of ten hosts cannot
be tapped at M6. It closed on one sentence: the answer for PETG is a SMALLER
BOLT, because skirt-fixing.py's small bolts hold and it never considered
M6 - and
nothing carried that reasoning across to the shell above the skirt (the
tower then, the mast cover since 2026-09-23), the head shell or the yoke,
which are PETG too. This carries it across. Three things came back that the
sentence did not predict.

  A SMALLER BOLT BUYS EXACTLY 2x, AND THE WALL IS SHORT BY MORE THAN TEN.
  Thread strip goes with the bolt's DIAMETER and preload goes with its STRESS
  AREA, so d/As rises as the bolt shrinks, and M3 is 2.00x M6 per mm of
  engagement. That factor is exact - the material cancels out of it - and it
  is the whole of the gain. The shortfall is not exact, because it moves with
  the assumed PETG strength, and section 3 prints it. It is an order larger
  than the gain either way: no size taps a shell wall.

  AND SKIRT-FIXING NEVER TAPPED PETG AT ALL. Its thread goes into deck 1 -
  6061 sheet - and the PETG takes only a washer's lift, over a sleeve. The
  skirt works because there is METAL BEHIND IT. Above the skirt there is no
  metal behind anything, which is the actual reason the reasoning did not
  carry across, and it is not the reason that was written down.

  AND AN INSERT DOES NOT GET BETTER WITH A SMALLER BOLT, because its length
  scales with the bolt. The ratio is flat across M3 to M6. So the engagement
  cannot be bought at any size, and what has to give instead is the PRELOAD:
  these are ~25 % of proof joints, not 70 % ones, and nothing in this repo
  has ever said so. That is the FIRST-TIGHTENING figure - insert-test.py
  takes it further down again for creep, and prices the one scheme this
  study did not consider, which is bypassing the plastic with a sleeve.

WHAT IT ALSO FOUND, WHICH IS NOT ABOUT BOLTS. Before a bolt can be sized its
two faces have to meet, so section 7 measures them. On 2026-09-22 none of
the four pairs did; the fork closed one that day and the mast cover replaced
two. They are computed from the built geometry each run rather than written
down here, because a finding typed into a heading goes on being asserted
after its input moves.

WHAT IT IS NOT. It selects no fastener and sets no torque as a specification;
the torques below are what the plastic allows, which is a ceiling, not a
setting anyone has approved. The yoke's material has never been stated, so
two of these joints are computed BOTH WAYS and neither is an answer.

Section 12 takes the rear guards' screws (ADR-0032), which the build names
this study for: a locating joint on M3 inserts, held to section 4's insert
and insert-test.py's creep, and then the three ways a load could reach it -
reversing into something low, the skirt's foot coming down onto it, and a
push on its side. No design load exists for any of them, so each prints
what it gives and none is passed or failed.

Standalone: imports no CAD. Reads params.py, print-geometry.json, the
build's recorded output, the three fixing studies, insert-test.py,
drive-check.py and skirt-loads.py.
"""

import importlib.util
import json
import math
import os
import re
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P
import part_mass


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mf = _study("mast-foot-fixing")
sf = _study("skirt-fixing")
fs = _study("fastener-scheme")

PETG_F = mf.PETG_F                  # 45 MPa, ASSUMED, the low end of 45-53
# PETG's modulus, the range part_mass.E_PETG takes its optimistic end from.
E_PETG_LOW, E_PETG_HIGH = 1700.0, 2100.0     # MPa
PETG_SHEAR = fs.PETG_SHEAR
AL_SHEAR = fs.AL_SHEAR
THREAD_FACTOR = mf.THREAD_FACTOR    # 0.5 x pi x d x Le, the conservative end
PROOF_MPA = mf.GRADE[1]             # class 8.8
PRELOAD_FRAC = mf.PRELOAD_FRAC      # 0.70 of proof, the usual target
NUT_K = mf.NUT_K                    # 0.20 torque coefficient - ASSUMED
JOINT_MU = mf.JOINT_MU              # 0.20 dry - ASSUMED, and see below
RIVNUT_LE = fs.RIVNUT_LE            # 9.0 mm

# The sizes, (name, d, pitch, hole, stress area, head bearing od): M3-M5
# from params.ISO_METRIC, so no study here carries its own stress area, and
# M6 from mast-foot-fixing.py the same way. The bearing diameter under the
# head is a socket cap's head plus a little, and is ASSUMED.
BEARING_D = {"M3": 6.0, "M4": 8.0, "M5": 10.0}
BOLTS = [(m, P.ISO_METRIC[m]["d"], P.ISO_METRIC[m]["pitch"],
          P.ISO_METRIC[m]["clear"], P.ISO_METRIC[m]["As"], BEARING_D[m])
         for m in ("M3", "M4", "M5")] + [
    ("M6", mf.BOLT_D, 1.0, mf.BOLT_HOLE, mf.BOLT_AS, mf.WASHER_OD)]

# Heat-set insert length by size, params.INSERT's typical brass inserts,
# ASSUMED - a catalogue range, not a selected part. The POINT is that this
# column scales with the bolt, and a flat 12.7 for every size would have
# hidden the finding rather than shown it.
INSERT_LE = {size: v["le"] for size, v in P.INSERT.items()}

# The joints above the skirt with no owner, from fastener-scheme.py's list.
# (joint, host part, host mm, host material, what hangs on it)
HEAD_WALL = P.HEAD_WALL
JOINTS = [
    # The tower's three joints went with it on 2026-09-23: its seam, its
    # shelf to the shell and its shelf to the column. The mast cover that
    # replaced it hangs off the column the way that shelf did.
    ("mast cover to the column", "column wall", P.COL_WALL, "6061"),
    ("head shell to the yoke", "head shell wall", HEAD_WALL, "PETG"),
    # Was "column wall", 2.0 mm, because a yoke socketing OVER the tube is
    # what tilt-yoke.py assumed. The fork drawn on 2026-09-22 bolts to the
    # 6061 top plug's own flange instead, which is the easy end of ADR-0007.
    ("yoke to the column top", "6061 top plug flange", P.FORK_PLUG_T, "6061"),
]

# A sleeve needs a nut on its far side, so whether one FITS is a question
# about reach, not about strength. Per joint: what the bolt passes through,
# and whether anything can be put behind it. ("through" | "blind" | "?")
REACH = {
    "mast cover to the column": ("blind", None, "a closed tube has no inside"),
    # The fork is drawn now, so this stopped being an unknown stack and
    # became a different question: the head TURNS on the fork, so what joins
    # them is a BEARING, and no bearing is selected.
    "head shell to the yoke": ("?", None,
                               "the head turns on the fork - this is a "
                               "bearing, and none is selected"),
    "yoke to the column top": ("through", P.FORK_PLUG_T,
                               "tapped into %.0f mm of 6061, %.1f x D at M4"
                               % (P.FORK_PLUG_T,
                                  P.FORK_PLUG_T / P.FORK_BOLT_D)),
}

# The cover is a sleeve over the tube, so what stands between its bore and
# the column is its whole fixing - and nothing is drawn there.
COVER_GAP = (P.MAST_COVER_W - 2 * P.MAST_COVER_T - P.COL_SIDE) / 2.0

_PARTS = None


def parts():
    """The layout build's own output, so no mass or size here is typed."""
    global _PARTS
    if _PARTS is None:
        with open(paths.PRINT_GEOMETRY) as f:
            _PARTS = json.load(f)["parts"]
    return _PARTS


def preload_n(area):
    """The preload a bolt of that stress area is normally tightened to."""
    return PRELOAD_FRAC * PROOF_MPA * area


def strip_n(d, engagement, material):
    """Force that strips a tapped thread of that engagement, in newtons.

    mast-foot-fixing.py's expression with the diameter free instead of fixed
    at M6. Checked against fastener-scheme.py's M6-only version below, so the
    two cannot drift apart.
    """
    shear = AL_SHEAR if material == "6061" else PETG_SHEAR
    return THREAD_FACTOR * math.pi * d * engagement * shear


assert abs(strip_n(6.0, 9.0, "6061") - fs.strip_n(9.0, "6061")) < 1e-9
assert abs(strip_n(6.0, 9.0, "PETG") - fs.strip_n(9.0, "PETG")) < 1e-9


def gain_per_mm(d, area, material):
    """Ratio of preload a host gives per mm of engagement, at this size."""
    return strip_n(d, 1.0, material) / preload_n(area)


def engagement_for(d, area, material):
    """Engagement that would reach a full preload, in mm."""
    shear = AL_SHEAR if material == "6061" else PETG_SHEAR
    return preload_n(area) / (THREAD_FACTOR * math.pi * d * shear)


def pull_through(od, thickness, material):
    """Force to punch a bolt head through a wall, shearing round its edge.

    skirt-fixing.py's expression with the material free instead of fixed at
    PETG, and checked against it below the way strip_n is.
    """
    shear = AL_SHEAR if material == "6061" else PETG_SHEAR
    return math.pi * od * thickness * shear


assert abs(pull_through(12.0, 3.0, "PETG")
           - sf.pull_through(12.0, 3.0)) < 1e-9

HEAD_OD = dict((b[0], b[5]) for b in BOLTS)


def usable_preload(name, d, area, thread_mat, wall_t, wall_mat="PETG"):
    """The most a bolt here can be preloaded to, and what limits it.

    Three limits: the bolt's own target, the thread it is in, and the head
    crushing through whatever it bears on. The thread host and the bearing
    host are NOT the same part - a steel bolt into an aluminium yoke still
    bears on a PETG head shell - so they are separate arguments. Getting
    that wrong is how the yoke table below first reported a 6061 host
    limited by a PETG figure.
    """
    full = preload_n(area)
    if thread_mat == "6061":
        thread, which = strip_n(d, RIVNUT_LE, thread_mat), "rivnut"
    else:
        thread, which = strip_n(d, INSERT_LE[name], thread_mat), "insert"
    bearing = pull_through(HEAD_OD[name], wall_t, wall_mat)
    worst = min(full, thread, bearing)
    if worst == full:
        return worst, "the bolt"
    return worst, which if worst == thread else "the wall under the head"


def hangs_on(names):
    """Total modelled mass of a group of parts, in kg."""
    return sum(parts()[n]["kg"] for n in names)


def recorded_joint(name):
    """A joint the layout build recorded, or None."""
    with open(paths.PRINT_GEOMETRY) as f:
        for j in json.load(f)["joints"]:
            if j["name"] == name:
                return j
    return None


COVER_PARTS = ["Mast%s_%d" % (kind, i + 1) for kind in ("Cover", "Channel")
               for i in range(P.MAST_COVER_N)]
def _family(name):
    """A part family's names, as the layout build records them."""
    with open(paths.PRINT_GEOMETRY) as f:
        return json.load(f)["families"][name]


# Everything that tilts: the build's head module, so a part added to the
# head is counted here without anyone remembering to.
HEAD_PARTS = _family("head")


def cover_drawn():
    """Section 11: the mast cover's screws as the build draws them."""
    print("")
    print("-" * 72)
    print("  11. THE MAST COVER, AS DRAWN (ADR-0025)")
    print("-" * 72)
    j = recorded_joint("CoverScrew")
    if j is None:
        print("  !! the build records no joint for the mast cover.")
        return
    m = P.ISO_METRIC[j["size"]]
    zs = [a[2] for a in j["at"]]
    print("  each segment is a closed sleeve over the column. %d %s %s-head"
          % (j["count"], j["size"], j["head"]))
    print("  screws, %s long, each through its channel piece, the cover's"
          % ("%.0f mm" % (j["grip"] + j["engage"] + j["washer"][1])))
    print("  wall and a printed pad, into a rivnut in the column's rear wall:")
    print("")
    print("  %-14s %13s  %s" % ("segment", "Z", "screws in it"))
    held = []
    for i, (z0, z1) in enumerate(P.MAST_COVER_SPANS):
        mine = [z for z in zs if z0 < z < z1]
        held.append(len(mine))
        print("  %-14s %6.0f-%-6.0f  %d, at Z %s"
              % ("MastCover_%d" % (i + 1), z0, z1, len(mine),
                 " and ".join("%.0f" % z for z in mine)))
    band = min(zs) - P.MAST_COVER_Z0
    print("")
    if min(held) >= 2:
        print("  -> every segment is held by its own %d screws; none leans on"
              % min(held))
        print("     another, and the channel is held by them too.")
    else:
        print("  !! a segment has %d screws of its own." % min(held))
    print("  -> the lowest stands at Z %.0f, %.0f mm over the LiDAR band's"
          % (min(zs), band))
    print("     top at Z %.0f: no fastener in the band." % P.MAST_COVER_Z0)

    # what stands between the head and the rivnut: all of it PETG
    petg = (P.MAST_CHANNEL_D + P.MAST_COVER_T
            + COVER_GAP - P.RIVNUT[j["size"]]["flange_t"] - D.PETG_FIT_MM)
    washer_od = j["washer"][0]
    crush = PETG_F * math.pi / 4 * (washer_od ** 2 - m["clear"] ** 2)
    through = pull_through(washer_od, P.MAST_CHANNEL_T, "PETG")
    thread = strip_n(m["d"], min(j["engage"], P.RIVNUT[j["size"]]["le"]),
                     "6061")
    full = preload_n(m["As"])
    cap = min(full, thread, crush, through)
    what = {full: "the bolt", thread: "the rivnut",
            crush: "the PETG under its washer",
            through: "its washer through the channel's plate"}[cap]
    print("")
    print("  ADR-0015 left it neither kind: its thread is metal and the")
    print("  PETG takes only the head. Here that is %.1f mm of PETG under"
          % petg)
    print("  a %.0f mm washer: the channel's plate and post, the wall and"
          % washer_od)
    print("  the pad. What each part allows:")
    print("")
    for label, f in (("the bolt, at %.0f %% of proof" % (100 * PRELOAD_FRAC),
                      full),
                     ("the rivnut's thread, %.1f mm engaged"
                      % min(j["engage"], P.RIVNUT[j["size"]]["le"]), thread),
                     ("the PETG crushed under the washer", crush),
                     ("the washer through the %.0f mm plate"
                      % P.MAST_CHANNEL_T, through)):
        print("    %-40s %6.0f N" % (label, f))
    print("")
    print("  -> %.0f N, limited by %s:" % (cap, what))
    print("     %.2f N.m at K=%.2f, a ceiling, not a setting. It is a stack"
          % (NUT_K * m["d"] * cap / 1000.0, NUT_K))
    print("     of printed plastic, so it relaxes as that creeps; nothing")
    print("     here needs the preload, since the pads bear on the column")
    print("     and on the rivnuts.")

    # someone lifting the robot by one segment: its screws in bearing
    wall = P.MAST_COVER_T + COVER_GAP - P.RIVNUT[j["size"]]["flange_t"] \
        - D.PETG_FIT_MM
    bear = PETG_F * m["d"] * wall
    per_seg = min(held) * bear
    weight = P.ROBOT_KG * 9.81
    print("")
    print("  lifted by one segment, the whole robot, %.0f N, hangs on that"
          % weight)
    print("  segment's screws bearing on its wall and pad, %.1f mm of PETG:"
          % wall)
    print("  %.0f N a screw at %.0f MPa, %.0f N for the segment: %.1fx its"
          % (bear, PETG_F, per_seg, per_seg / weight))
    print("  weight. No requirement asks for this; it is what the joint holds.")


def recorded_guard_wall():
    """The rear guard's wall as the layout build measured it on the solid,
    or None: (thickness behind the cover mm, gap to the cover mm). Read
    from the recording, as yoke-fork.py reads its gap, to check the section
    below against the part as drawn."""
    if not os.path.exists(paths.MODEL_RECORDING):
        return None
    with open(paths.MODEL_RECORDING) as f:
        text = " ".join(f.read().split())
    wall = re.search(r"([0-9.]+) behind the cover", text)
    gap = re.search(r"closes its ([0-9.]+) to the cover", text)
    if not (wall and gap):
        return None
    return float(wall.group(1)), float(gap.group(1))


def _cover_far(r):
    """How far past the tyre's outboard face the motor's outboard end cover
    reaches at radius r from the axle, mm; None past its rim."""
    pts = P.motor_cap_profile()
    best = None
    for (d0, r0), (d1, r1) in zip(pts, pts[1:]):
        if min(r0, r1) <= r <= max(r0, r1):
            if r0 == r1:
                d = max(d0, d1)
            else:
                d = d0 + (d1 - d0) * (r - r0) / (r1 - r0)
            best = d if best is None else max(best, d)
    return best


_POCKET = {}


def pocket_far(r, step=0.05):
    """The guard wall's pocket round the end cover: how far past the tyre's
    outboard face the cover grown by WELL_GAP reaches at radius r, mm, or
    None past it. Grown by g, it reaches g past every point of the cover."""
    key = int(round(r / step))
    if key not in _POCKET:
        g, n, best = P.WELL_GAP, int(round(P.WELL_GAP / step)), None
        for i in range(-n, n + 1):
            d = _cover_far(abs(key + i) * step)
            if d is not None:
                d += math.sqrt(max(0.0, g * g - (i * step) ** 2))
                best = d if best is None else max(best, d)
        _POCKET[key] = best
    return _POCKET[key]


def band_strips(x):
    """The guard's wall across its span at station x, from params, as
    z-strips one layer tall: (z, y_in, y_out). Its inner face stands
    WELL_GAP off the tyre's outer face, or deeper in the pocket round the
    end cover, with the axle at the top of its slot as the build draws it;
    its outer face is a printed fit inside the skirt wall's inner face, or
    REAR_GUARD_OUTLINE_IN inside the outline where the rear corner turns
    in, as the build trims it (ADR-0035). It stands from its
    foot to deck 1, and on up the well to the ledge between the well's
    ends. The wall alone: the blocks' faces lean in over it as they rise,
    and that is left out, so the span is the longest the wall has."""
    tyre_out = P.TRACK / 2.0 + P.TYRE_W / 2.0
    y_out = min(P.REAR_GUARD_Y[1] - D.PETG_FIT_MM,
                P.half_width(x, P.REAR_GUARD_OUTLINE_IN))
    top = P.DECK_Z
    if abs(x - P.AXLE_X) <= P.WELL_X - D.PETG_FIT_MM:
        top = P.SKIRT_Z0 - P.REAR_GUARD_LEDGE_GAP
    dz = part_mass.LAYER_H
    out = []
    for k in range(int(round((top - P.REAR_GUARD_Z0) / dz))):
        z = P.REAR_GUARD_Z0 + (k + 0.5) * dz
        far = pocket_far(math.hypot(x - P.AXLE_X, z - P.REAR_GUARD_AXLE_Z))
        y_in = P.REAR_GUARD_WALL_Y
        if far is not None:
            y_in = max(y_in, tyre_out + far)
        out.append((z, y_in, y_out))
    return out


def band_section(strips, printed):
    """A wall section's bending stiffness against a side push, N.mm2, and
    its farthest fibre from the neutral axis, mm. Printed, each strip is
    part_mass's sandwich, generous to the infill: the guard's perimeters
    solid on both faces, its solid layers at the top and the bottom, and
    infill between."""
    walls, layers, infill, _why = part_mass.SOLID["RearGuard_L"]
    skin, cap = walls * part_mass.LINE_W, layers * part_mass.LAYER_H
    dz = part_mass.LAYER_H
    z0, z1 = strips[0][0] - dz / 2.0, strips[-1][0] + dz / 2.0
    bits = []                         # (y from, y to, modulus fraction)
    for z, y_in, y_out in strips:
        solid = (not printed or y_out - y_in <= 2 * skin
                 or min(z - z0, z1 - z) < cap)
        if solid:
            bits.append((y_in, y_out, 1.0))
        else:
            bits += [(y_in, y_in + skin, 1.0),
                     (y_in + skin, y_out - skin, infill),
                     (y_out - skin, y_out, 1.0)]
    area = sum((b - a) * f for a, b, f in bits) * dz
    y_bar = sum((b - a) * f * (a + b) / 2.0 for a, b, f in bits) * dz / area
    second = sum(f * ((b - a) ** 3 / 12.0 + (b - a) * ((a + b) / 2.0 - y_bar)
                      ** 2) for a, b, f in bits) * dz
    reach = max(max(s[2] for s in strips) - y_bar,
                y_bar - min(s[1] for s in strips))
    return part_mass.E_PETG * second, reach


def band_span():
    """The wall's span between the blocks' faces at its foot, where they
    stand farthest apart, as the build takes it, mm."""
    return 2.0 * math.sqrt(P.REAR_GUARD_R ** 2
                           - (P.REAR_GUARD_Z0 - P.REAR_GUARD_AXLE_Z) ** 2)


def band_profile(step=0.5):
    """Where the wall is thin and where thick, from params: (its thinnest
    mm, out to what distance either side of the axle the whole section is
    that thin, from what distance ahead of it the whole section is past
    the cover's cone, how thick that is beside the cover's flange, and the
    least thickness at the back block's foot)."""
    def widths(dx):
        return [b - a for _z, a, b in band_strips(P.AXLE_X + dx)]
    thinnest = min(widths(0.0))
    flange = (P.REAR_GUARD_Y[1] - D.PETG_FIT_MM - P.TRACK / 2.0
              - P.TYRE_W / 2.0 - P.MOTOR_CAP_FLANGE_L - P.WELL_GAP)
    dx = 0.0
    while max(widths(dx + step)) <= thinnest + 0.05:
        dx += step
    thin_to = dx
    while min(widths(dx)) < flange - 0.05:
        dx += step
    return thinnest, thin_to, dx, flange, min(widths(-band_span() / 2.0))


def band_push(printed=False, uniform=None, steps=200):
    """The side push at mid-span that closes the wall's WELL_GAP to the
    cover, ends pinned and ends fixed: {ends: (N, the most bending stress
    over the span under it then MPa, where that is in mm from the back
    end, the push at which that stress first reaches PETG_F N, and the
    moment at the back end, mid-span and the front end under the closing
    push N.mm)}.
    Unit-load integration along the span, so the section may vary;
    `uniform` holds one section the whole way, as the build does with the
    thinnest. The stress is the farthest fibre's, E times the curvature
    times its reach, which the skins carry when printed: the wall alone,
    since this beam does not resolve where the wall meets a block."""
    span = band_span()
    ds = span / steps
    rows = []                    # (s / L, unit moment, EI, reach, weight)
    for i in range(steps + 1):
        s = i * ds
        ei, c = uniform or band_section(
            band_strips(P.AXLE_X - span / 2.0 + s), printed)
        weight = ds / 2.0 if i in (0, steps) else ds
        rows.append((s / span, min(s, span - s) / 2.0, ei, c, weight))
    # Fixed ends: end moments a.(1 - s/L) + b.(s/L) per newton of push that
    # leave both ends' slopes at zero.
    k11 = sum(w * (1 - u) ** 2 / ei for u, _m, ei, _c, w in rows)
    k12 = sum(w * (1 - u) * u / ei for u, _m, ei, _c, w in rows)
    k22 = sum(w * u * u / ei for u, _m, ei, _c, w in rows)
    r1 = -sum(w * m * (1 - u) / ei for u, m, ei, _c, w in rows)
    r2 = -sum(w * m * u / ei for u, m, ei, _c, w in rows)
    det = k11 * k22 - k12 * k12
    a, b = (r1 * k22 - r2 * k12) / det, (k11 * r2 - k12 * r1) / det
    out = {}
    for ends, moment in (("pinned", lambda u, m: m),
                         ("fixed", lambda u, m: m + a * (1 - u) + b * u)):
        flex = sum(w * moment(u, m) * m / ei for u, m, ei, _c, w in rows)
        push = P.WELL_GAP / flex
        # stress per newton of push at each station, and its most
        per_n, at = max((part_mass.E_PETG * abs(moment(u, m)) / ei * c,
                         u * span) for u, m, ei, c, _w in rows)
        ends_mid = tuple(push * abs(moment(rows[i][0], rows[i][1]))
                         for i in (0, steps // 2, steps))
        out[ends] = (push, push * per_n, at, PETG_F / per_n, ends_mid)
    return out


def recorded_tolerance_gap():
    """The least gap from the end cover to the guard with the tyre and its
    cover at the drawing's tolerance, as the layout build printed it, mm;
    None if the recording does not carry it."""
    if not os.path.exists(paths.MODEL_RECORDING):
        return None
    with open(paths.MODEL_RECORDING) as f:
        text = " ".join(f.read().split())
    found = re.search(r"at tolerance .*? the guard ([0-9.]+) / ([0-9.]+)",
                      text)
    return float(found.group(2)) if found else None


def _where(at, span):
    """Where along the wall a station `at` mm from its back end is."""
    if at < 1.0:
        return "the back block's foot"
    if at > span - 1.0:
        return "the front block's foot"
    if abs(at - span / 2.0) < 1.0:
        return "mid-span"
    return "%.0f mm %s the axle" % (abs(at - span / 2.0),
                                    "behind" if at < span / 2.0 else "ahead of")


def guard_drawn():
    """Section 12: the rear guards' screws as the build draws them."""
    print("")
    print("-" * 72)
    print("  12. THE REAR GUARDS, AS DRAWN (ADR-0032)")
    print("-" * 72)
    j = recorded_joint("RearGuardScrew")
    if j is None:
        print("  !! the build records no joint for the rear guards.")
        return
    # Loaded here, not at the top: insert-test.py loads this study itself.
    it = _study("insert-test")
    size, m = j["size"], P.ISO_METRIC[j["size"]]
    guards = [n for n in _family("rear_guard") if n.startswith("RearGuard_")]
    screws = [n for n in _family("fixings") if n.startswith("RearGuardScrew_")]
    per = j["count"] // len(guards)
    kg = parts()[guards[0]]["kg"]
    length = parts()[screws[0]]["bbox"][2]
    engage = min(j["engage"], INSERT_LE[size])
    print("  not a shell above the skirt: a joint that only locates its")
    print("  part, which ADR-0015 gives an %s insert, so section 4's"
          % size)
    print("  insert is what holds it. Each guard hangs under deck 1 round")
    print("  its tyre on %d %s x %.0f %s screws, flush in deck 1's top,"
          % (per, size, length, j["head"]))
    print("  into heat-set inserts in its blocks: %d in all. The head sits"
          % j["count"])
    print("  in deck 1's %.0f mm 6061, so the PETG carries only the insert's"
          % P.DECK_T)
    print("  thread, %.1f mm of it:" % engage)
    print("")
    first = strip_n(m["d"], engage, "PETG")
    crept = first * it.CREEP_FRAC
    full = preload_n(m["As"])
    for label, f in (("the bolt, at %.0f %% of proof" % (100 * PRELOAD_FRAC),
                      full),
                     ("the insert, first tightened", first),
                     ("the insert, once the PETG has crept", crept)):
        print("    %-40s %6.0f N  %4.2f N.m"
              % (label, f, NUT_K * m["d"] * f / 1000.0))
    set_nm = D.INSERT_M3_TORQUE_MAX_NM
    set_n = set_nm * 1000.0 / (NUT_K * m["d"])
    print("")
    print("  -> ADR-0015's provisional %.1f N.m is %.0f N at K=%.2f: under"
          % (set_nm, set_n, NUT_K))
    print("     the first-tightening strip, over the crept hold, as that")
    print("     ADR says of every M3 insert. The coupon settles it.")
    weight = kg * 9.81
    print("")
    print("  what hangs on it: the guard's own %.3f kg, %.2f N, %.2f N a"
          % (kg, weight, weight / per))
    print("  screw. The crept hold is %.0fx that." % (crept * per / weight))
    print("  pulled straight down, one guard's %d inserts hold %.0f N once"
          % (per, crept * per))
    print("  crept. No requirement asks for this; it is what the joint holds.")
    print("  !! NO DESIGN LOAD EXISTS FOR IT. The tyre runs clear of it at")
    print("     both ends of its slot, so driving puts nothing on it, and a")
    print("     foot or a kick on it is bounded by nothing. ADR-0032 holds")
    print("     the guard to a gap rule now and a guarding standard before")
    print("     the build; neither states a force. What could reach it:")
    guard_cases(per, crept, first)


def guard_cases(per, crept, first):
    """Section 12's three load cases on one guard, each what it gives."""
    dc = _study("drive-check")
    sl = _study("skirt-loads")

    # A. Reversing into something low. Between the guard's foot and deck
    # 1's underside nothing stands farther back than the guard's back, so
    # an obstacle that tall meets it first. The most the drive can push is
    # what its tyres grip, drive-check's traction figure.
    grip = dc.MU_TRACTION * dc.DRIVE_SHARE * dc.MASS * 9.81
    hold = per * JOINT_MU * crept
    held_first = per * JOINT_MU * first
    size = P.REAR_GUARD_SCREW_M
    od, le = P.INSERT[size]["od"], INSERT_LE[size]
    bear = PETG_F * od * le
    print("")
    print("  A. REVERSING INTO SOMETHING %.0f TO %.0f mm TALL, between the"
          % (P.REAR_GUARD_Z0, P.DECK_Z))
    print("     guard's foot and deck 1's underside: its back meets it first.")
    print("     The drive pushes no harder than its tyres grip, %.0f N in"
          % grip)
    print("     drive-check.py: mu %.1f, untested, at a %.0f%% share of its"
          % (dc.MU_TRACTION, 100 * dc.DRIVE_SHARE))
    print("     %.1f kg, the model and its arm allowance. That bounds it from"
          % dc.MASS)
    print("     above: pushed low behind the axle, the robot lifts weight off")
    print("     its drive tyres. One guard, an obstacle at one side, holds by")
    print("     friction under deck 1, its %d inserts' clamp at mu %.2f:"
          % (per, JOINT_MU))
    print("       first tightened %6.0f N" % held_first)
    print("       once crept      %6.0f N   %.1fx the grip"
          % (hold, hold / grip))
    if hold >= grip:
        print("     -> it holds by friction, crept, at drive-check's grip.")
    else:
        print("     !! crept, friction gives way under the drive's grip.")
    print("     Past friction - a harder push, a grippier floor - the screws")
    print("     take it in shear, their countersunk heads located in deck 1,")
    print("     and each insert bears on the PETG round it: %.0f N an insert"
          % bear)
    print("     at %.0f MPa over its %.1f x %.1f mm, %.0f N a guard. PETG in"
          % (PETG_F, od, le, per * bear))
    print("     bearing under brass is untested (insert-test.py). A skirting")
    print("     board across the back meets both guards and halves it; a wall")
    print("     taller than deck 1's underside meets the skirt, the lid and")
    print("     deck 1 first, each guard trimmed %.1f mm inside the outline"
          % P.REAR_GUARD_OUTLINE_IN)
    print("     at its back and round the corner (ADR-0035). Grip bounds")
    print("     a steady push only: backing into it at speed, the robot's")
    print("     momentum stops in what the guard and the obstacle give, with")
    print("     no bumper behind, which restrained-push.py bounds by the")
    print("     stop's length.")

    # B. The skirt's foot coming down onto the guard's top.
    print("")
    print("  B. THE GUARD'S TOP UNDER THE SKIRT'S FOOT, %.1f mm under the"
          % P.REAR_GUARD_LEDGE_GAP)
    run = max(g["len"] for g in sl.unsupported_runs())
    print("     flange over the well. It bears only once the foot's %.0f mm"
          % run)
    fixed_mm, pinned_mm = sl.run_deflection()
    print("     run over the well comes DOWN %.1f mm. skirt-loads.py's %.1f"
          % (P.REAR_GUARD_LEDGE_GAP, fixed_mm))
    print("     to %.1f mm at a %.0f N hand is the run pushed SIDEWAYS, along"
          % (pinned_mm, sl.HAND_N))
    print("     the gap and not across it: a side push slides the foot over")
    wall_h = P.SKIRT_Z1 - P.SKIRT_Z0
    down = P.SKIRT_T * wall_h ** 3 / 12.0 / sl.run_section()[0]
    print("     the guard and does not close it. Bent down, the %.0f mm deep"
          % wall_h)
    print("     wall alone is %.0fx stiffer in a strip model than the run is"
          % down)
    print("     sideways, so in normal use the foot over the well stays on")
    print("     the keyed lid, not on the guard. No study bounds a load")
    print("     pressing the run down. If one closed the gap, the guard would")
    print("     carry the foot and its inserts would be pulled in TENSION, the")
    print("     outboard pair most, the band standing outboard of every screw:")
    print("     %.0f N for the guard once crept, before any prying."
          % (per * crept))
    print("     !! THE v3.9 SKIRT FEA MUST MODEL THIS CONTACT, OR EXCLUDE IT")
    print("        BY SHOWING THE GAP STAYS OPEN under the loads it applies.")

    # C. A push on the guard's side, toward the end cover.
    print("")
    thinnest, thin_to, thick_from, flange, back = band_profile()
    span = band_span()
    print("  C. A SIDE PUSH ON THE BAND at mid-span, toward the end cover,")
    print("     to close its %.1f mm gap over the %.0f mm between the"
          % (P.WELL_GAP, span))
    print("     blocks' faces at its foot. Its section, from params, is")
    print("     %.1f mm across its whole height only within +-%.0f mm of the"
          % (thinnest, thin_to))
    print("     axle, behind the cover's end face; from +-%.0f mm, past the"
          % thick_from)
    print("     cover's cone, it is %.1f to %.1f, less behind the axle where"
          % (flange, P.REAR_GUARD_WALL - D.PETG_FIT_MM))
    print("     the rear corner turns the outline in: %.1f at the back"
          % back)
    print("     block's foot.")
    seen = recorded_guard_wall()
    if seen is None:
        print("     !! the build's recording carries no measured wall to check")
        print("        this section against.")
    elif abs(seen[0] - thinnest) > 0.05 or abs(seen[1] - P.WELL_GAP) > 0.05:
        print("     !! the build measures %.1f mm and a %.2f mm gap on the"
              % seen)
        print("        solid; params give %.1f and %.1f."
              % (thinnest, P.WELL_GAP))
    else:
        print("     The build measures the same %.1f mm and %.2f mm gap on"
              % seen)
        print("     the solid.")
    thin = band_section(band_strips(P.AXLE_X), False)
    rows = (("thinnest, the whole span", band_push(uniform=thin)),
            ("as drawn, solid PETG", band_push()),
            ("as drawn, printed", band_push(printed=True)))
    print("")
    print("     the push at mid-span that closes the gap; the most bending")
    print("     stress over the span under it, the wall alone - the junction")
    print("     into the block is not resolved; and the push at which that")
    print("     stress first reaches PETG's %.0f MPa:" % PETG_F)
    print("")
    print("     %-25s %-23s %s" % ("", "ends pinned", "ends fixed"))
    print("     %-25s %6s %7s %7s  %6s %7s %7s"
          % ("", "closes", "peak", "yields", "closes", "peak", "yields"))
    print("     %-25s %6s %7s %7s  %6s %7s %7s"
          % ("", "N", "MPa", "N", "N", "MPa", "N"))
    for label, r in rows:
        print("     %-25s %6.0f %7.0f %7.0f  %6.0f %7.0f %7.0f"
              % (label, r["pinned"][0], r["pinned"][1], r["pinned"][3],
                 r["fixed"][0], r["fixed"][1], r["fixed"][3]))
    walls, _layers, infill, _why = part_mass.SOLID["RearGuard_L"]
    drawn, printed = rows[1][1], rows[2][1]
    print("")
    for ends in ("pinned", "fixed"):
        solid_at = _where(drawn[ends][2], span)
        printed_at = _where(printed[ends][2], span)
        print("     Ends %s, the peak is at %s." % (ends, solid_at)
              if solid_at == printed_at else
              "     Ends %s, the peak is at %s solid, %s printed."
              % (ends, solid_at, printed_at))
    back, mid, front = (m / 1000.0 for m in drawn["fixed"][4])
    print("     Fixed, solid, the closing push puts %.1f N.m on the back end,"
          % back)
    print("     %.1f on the front and %.1f at mid-span." % (front, mid))
    strips = band_strips(P.AXLE_X - span / 2.0 + drawn["fixed"][2])
    print("     At the peak, %s, the wall is %.1f mm thick"
          % (_where(drawn["fixed"][2], span),
             min(b - a for _z, a, b in strips)))
    print("     over the %.0f mm it stands."
          % (len(strips) * part_mass.LAYER_H))
    print("     Printed is %.0f %% infill inside %d walls, part_mass's"
          % (100 * infill, walls))
    print("     sandwich, which is generous to infill, at E %.0f MPa,"
          % part_mass.E_PETG)
    print("     part_mass's figure, near the top of PETG's %.0f-%.0f."
          % (E_PETG_LOW, E_PETG_HIGH))
    thin_push = rows[0][1]["pinned"][0]
    print("     The build takes the thinnest section the whole span, so its")
    print("     figures are LOWER BOUNDS ON THE SOLID PART only. Printed, as")
    print("     drawn, the pinned push is %.0f N, under the build's %.0f, and"
          % (printed["pinned"][0], thin_push))
    print("     at E %.0f it is %.0f N; a lower infill modulus fraction"
          % (E_PETG_LOW, printed["pinned"][0] * E_PETG_LOW / part_mass.E_PETG))
    tol = recorded_tolerance_gap()
    if tol is None:
        print("     lowers it further, and so does the gap the build prints at")
        print("     the drawing's tolerance.")
    else:
        print("     lowers it further, and so does the %.1f mm gap the build"
              % tol)
        print("     prints at the drawing's tolerance: %.0f N at E %.0f."
              % (printed["pinned"][0] * tol / P.WELL_GAP, part_mass.E_PETG))
    deck_span = 2.0 * math.sqrt(P.REAR_GUARD_R ** 2
                                - (P.DECK_Z - P.REAR_GUARD_AXLE_Z) ** 2)
    ratio = span / deck_span
    print("     The span is %.0f mm at the guard's foot, where the blocks'"
          % span)
    print("     faces stand farthest apart, and %.0f at deck 1's underside."
          % deck_span)
    print("     Over the shorter span a uniform wall closes the gap at %.2fx"
          % ratio ** 3)
    print("     the push and %.2fx the stress - it goes as one over the"
          % ratio ** 2)
    print("     span squared - and first yields at %.2fx the force. So the"
          % ratio)
    print("     closing push and its stress are floors, as is the force at")
    print("     first yield.")
    for ends in ("pinned", "fixed"):
        _push, stress, at, yields, _moments = drawn[ends]
        if stress > PETG_F:
            print("     !! ENDS %s, THE BAND YIELDS BEFORE ITS GAP CLOSES:"
                  % ends.upper())
            print("        %.0f MPa solid at %s, against the"
                  % (stress, _where(at, span)))
            print("        %.0f MPa this study assumes for PETG, first reached"
                  % PETG_F)
            print("        at %.0f N; printed, %.0f MPa, first reached at %.0f N."
                  % (yields, printed[ends][1], printed[ends][3]))
        else:
            print("     Ends %s, it closes the gap at %.0f MPa, under PETG's"
                  " %.0f."
                  % (ends, stress, PETG_F))
    print("     Real ends, two screws a block under deck 1, lie between.")
    print("     Closed, the band leans on the turning cover. Nothing bounds a")
    print("     push there: a foot or a kick.")


def main():
    print("")
    print("=" * 72)
    print("  HOLDING ON THE PETG SHELLS ABOVE THE SKIRT")
    print("=" * 72)
    print("  fastener-scheme.py left the joints above the skirt with no")
    print("  study and said the answer for PETG was a smaller bolt. There")
    print("  were five until the mast cover replaced the tower on")
    print("  2026-09-23, which took three away and added one:")
    print("")
    print("  %-30s %-18s %6s %s"
          % ("joint", "host", "mm", "material"))
    for joint, host, t, mat in JOINTS:
        print("  %-30s %-18s %6.1f %s" % (joint, host, t, mat))

    print("")
    print("-" * 72)
    print("  1. WHY SKIRT-FIXING'S SMALL BOLT DOES NOT CARRY ACROSS")
    print("-" * 72)
    print("  skirt-fixing.py holds a %.0f mm PETG flange down with an %s,"
          % (P.SKIRT_FLANGE_T, P.SKIRT_BOLT_M))
    print("  and it works. Read what its thread goes INTO:")
    print("")
    print("  %-6s %16s %16s %10s"
          % ("bolt", "in %.0f mm 6061" % P.DECK_T,
             "in %.1f mm PETG" % P.MAST_COVER_T, "the ratio"))
    for name, d, _p, _h, area, _w in BOLTS:
        al = strip_n(d, P.DECK_T, "6061")
        pg = strip_n(d, P.MAST_COVER_T, "PETG")
        print("  %-6s %14.0f N %14.0f N %9.1fx" % (name, al, pg, al / pg))
    print("")
    print("  the deck is METAL, a sleeve carries the preload through the")
    print("  flange, and the PETG takes only the washer's lift. THE SKIRT")
    print("  WORKS BECAUSE THERE IS METAL BEHIND IT. Above the skirt there is")
    print("  no metal behind anything, and that - not the bolt size - is why")
    print("  the reasoning did not carry.")

    print("")
    print("-" * 72)
    print("  2. WHAT A SMALLER BOLT ACTUALLY BUYS")
    print("-" * 72)
    print("  strip goes with the bolt's DIAMETER, preload with its STRESS")
    print("  AREA, so d/As is the whole of it and it rises as the bolt")
    print("  shrinks. Per mm of engagement, against M6:")
    print("")
    print("  %-6s %8s %10s %14s %12s"
          % ("bolt", "d/As", "per mm", "vs M6", "preload"))
    base = gain_per_mm(BOLTS[-1][1], BOLTS[-1][4], "PETG")
    for name, d, _p, _h, area, _w in BOLTS:
        g = gain_per_mm(d, area, "PETG")
        print("  %-6s %8.4f %10.4f %13.2fx %10.0f N"
              % (name, d / area, g, g / base, preload_n(area)))
    gain = gain_per_mm(BOLTS[0][1], BOLTS[0][4], "PETG") / base
    print("")
    print("  -> M3 is %.2fx M6. That is the entire gain, and it is real."
          % gain)

    print("")
    print("-" * 72)
    print("  3. AND IT IS NOWHERE NEAR ENOUGH")
    print("-" * 72)
    print("  tapped straight into a %.1f mm shell wall:" % P.MAST_COVER_T)
    print("")
    print("  %-6s %12s %12s %16s"
          % ("bolt", "vs preload", "short by", "wall it wants"))
    for name, d, _p, _h, area, _w in BOLTS:
        r = strip_n(d, P.MAST_COVER_T, "PETG") / preload_n(area)
        print("  %-6s %11.2fx %11.1fx %13.1f mm"
              % (name, r, 1.0 / r, engagement_for(d, area, "PETG")))
    worst = 1.0 / (strip_n(BOLTS[-1][1], P.MAST_COVER_T, "PETG")
                   / preload_n(BOLTS[-1][4]))
    best = 1.0 / (strip_n(BOLTS[0][1], P.MAST_COVER_T, "PETG")
                  / preload_n(BOLTS[0][4]))
    if best > 1.0:
        print("")
        print("  !! NO SIZE TAPS A SHELL WALL. M6 is %.1fx short and M3 is"
              % worst)
        print("     still %.1fx short - the %.2fx is exactly the difference"
              % (best, gain))
        print("     between those two and it changes nothing. The wall is")
        print("     %.1f mm and the smallest bolt wants %.1f."
              % (P.MAST_COVER_T, engagement_for(BOLTS[0][1], BOLTS[0][4], "PETG")))
    else:
        print("")
        print("  M3 reaches a full preload in the %.1f mm wall at %.2fx, so"
              % (P.MAST_COVER_T, strip_n(BOLTS[0][1], P.MAST_COVER_T, "PETG")
                 / preload_n(BOLTS[0][4])))
        print("  a tapped shell wall is available at the small sizes.")

    print("")
    print("-" * 72)
    print("  4. AND AN INSERT DOES NOT GET BETTER WITH A SMALLER BOLT")
    print("-" * 72)
    print("  a heat-set insert replaces the wall's thread with a longer one.")
    print("  Its LENGTH SCALES WITH THE BOLT, so both sides of the ratio")
    print("  move together:")
    print("")
    print("  %-6s %10s %12s %12s %10s"
          % ("bolt", "insert mm", "strips at", "preload", "ratio"))
    ratios = []
    for name, d, _p, _h, area, _w in BOLTS:
        le = INSERT_LE[name]
        r = strip_n(d, le, "PETG") / preload_n(area)
        ratios.append(r)
        print("  %-6s %10.1f %10.0f N %10.0f N %9.2fx"
              % (name, le, strip_n(d, le, "PETG"), preload_n(area), r))
    spread = max(ratios) - min(ratios)
    print("")
    if spread < 0.10:
        print("  !! FLAT. %.2fx to %.2fx across the whole range, a spread of"
              % (min(ratios), max(ratios)))
        print("     %.2f. Going smaller does not buy an insert anything,"
              % spread)
        print("     because the engagement shrinks with the bolt. The")
        print("     engagement CANNOT BE BOUGHT AT ANY SIZE.")
    else:
        print("  the ratio moves %.2f across the range, from %.2fx to %.2fx,"
              % (spread, min(ratios), max(ratios)))
        print("  so the size does change what an insert is worth here.")

    print("")
    print("-" * 72)
    print("  5. SO WHAT GIVES IS THE PRELOAD, NOT THE THREAD")
    print("-" * 72)
    print("  if the engagement cannot rise, the preload has to come down.")
    print("  What a %.1f mm PETG wall with an insert actually allows:"
          % P.MAST_COVER_T)
    print("")
    print("  %-6s %12s %12s %10s %14s"
          % ("bolt", "allowed", "of proof", "usual", "torque at K=%.2f"
             % NUT_K))
    for name, d, _p, _h, area, _w in BOLTS:
        cap, _lim = usable_preload(name, d, area, "PETG", P.MAST_COVER_T)
        print("  %-6s %10.0f N %10.0f %% %8.0f %% %11.2f N.m"
              % (name, cap, 100.0 * cap / (PROOF_MPA * area),
                 PRELOAD_FRAC * 100.0, NUT_K * d * cap / 1000.0))
    print("")
    print("  !! EVERY PETG JOINT ABOVE THE SKIRT IS A REDUCED-PRELOAD JOINT,")
    print("     and no document in this repo says so. A class 8.8 bolt")
    print("     torqued to its catalogue figure strips its insert before it")
    print("     is tight. The torques above are a CEILING the plastic sets,")
    print("     not a specification anyone has approved.")
    print("     And what limits each one is worth reading:")
    for name, d, _p, _h, area, _w in BOLTS:
        cap, lim = usable_preload(name, d, area, "PETG", P.MAST_COVER_T)
        print("       %-4s %6.0f N, limited by %s" % (name, cap, lim))

    print("")
    print("-" * 72)
    print("  6. WHAT THE LOW PRELOAD COSTS: FRICTION, AND THE SHOVE")
    print("-" * 72)
    print("  params.SHOVE_N is %.0f N with the hand at Z %.0f. That is the"
          % (P.SHOVE_N, P.HEAD_Z))
    print("  HEAD - restrained-push.py applied it there and carried it down")
    print("  to the mast foot. Every joint in this study is BETWEEN the hand")
    print("  and that foot, and none of them was asked what it saw.")
    print("  It is the case the base is to hold without yield (ADR-0018): a")
    print("  robot that cannot tip, against a wall with a stop behind a caster")
    print("  too tall to climb, or with its base pinned down (ADR-0019).")
    print("")
    print("  a bolted joint takes shear on friction. At mu %.2f:" % JOINT_MU)
    print("")
    print("  %-6s %14s %14s %12s"
          % ("bolt", "at full preload", "at what PETG", "bolts for"))
    print("  %-6s %14s %14s %12s"
          % ("", "", "allows", "%.0f N" % P.SHOVE_N))
    for name, d, _p, _h, area, _w in BOLTS:
        cap, _lim = usable_preload(name, d, area, "PETG", P.MAST_COVER_T)
        full = JOINT_MU * preload_n(area)
        red = JOINT_MU * cap
        print("  %-6s %12.0f N %12.0f N %6d -> %d"
              % (name, full, red, math.ceil(P.SHOVE_N / full),
                 math.ceil(P.SHOVE_N / red)))
    m4 = [b for b in BOLTS if b[0] == "M4"][0]
    cap4, _l = usable_preload("M4", m4[1], m4[4], "PETG", P.MAST_COVER_T)
    n_full = math.ceil(P.SHOVE_N / (JOINT_MU * preload_n(m4[4])))
    n_red = math.ceil(P.SHOVE_N / (JOINT_MU * cap4))
    print("")
    if n_red > n_full:
        print("  -> the reduced preload is not an academic point. It takes")
        print("     the M4 count from %d to %d for the same shove, and the"
              % (n_full, n_red))
        print("     bolts still have to FIT on a %.1f mm wall." % P.MAST_COVER_T)
    else:
        print("  -> the reduced preload does not change the M4 count: %d"
              % n_full)
    print("     mu %.2f is mast-foot-fixing.py's, for dry aluminium. PETG"
          % JOINT_MU)
    print("     on PETG is usually higher, so this is the pessimistic end -")
    print("     but nobody has measured it and it is not a design value.")
    print("     !! AND FRICTION IS NOT THE ONLY MECHANISM. A bolt also takes")
    print("        shear by BEARING on its hole, which needs no preload at")
    print("        all and is the usual answer in plastic. insert-test.py")
    print("        works both out side by side and bearing wins at every")
    print("        size, so the counts above are the pessimistic reading of")
    print("        a joint that has a better mechanism available.")

    print("")
    print("-" * 72)
    print("  7. DO THE TWO FACES OF EACH JOINT EVEN MEET?")
    print("-" * 72)
    print("  before a bolt can be sized, its two faces have to meet. Across")
    print("  the cover's bore, and in Y for the fork, which stands beside")
    print("  the head rather than behind it:")
    print("")
    # Both of these read the lumped box until 2026-09-22. The fork moved
    # them: it stands BESIDE the head in Y rather than behind it in X, and
    # it lands on the 6061 plug rather than floating over the tube.
    yoke_col = 0.0
    head_yoke = P.FORK_GAP
    # Since ADR-0025 the cover's pads stand in its gap, the printed fit off
    # the column and the rivnuts, and its screws draw that fit shut.
    cover_col = 0.0 if recorded_joint("CoverScrew") else COVER_GAP
    rows = [("head shell side face to a fork arm", head_yoke,
             "%.2f kg of head, and it TURNS" % hangs_on(HEAD_PARTS)),
            ("fork to the 6061 plug", yoke_col, "all of that, again"),
            ("mast cover to the column", cover_col,
             "%.2f kg of cover and channel" % hangs_on(COVER_PARTS))]
    print("  %-33s %8s  %s" % ("faces", "clear", "what hangs on it"))
    for label, g, load in rows:
        print("  %-33s %5.1f mm  %s" % (label, g, load))
    print("")
    open_ = [r for r in rows if r[1] > 0.0]
    if cover_col == 0.0:
        print("  the cover's %.1f mm gap round the column is spanned by its"
              % COVER_GAP)
        print("  pads, which its screws draw onto the column and the rivnuts")
        print("  (ADR-0025, section 11).")
    else:
        print("  !! nothing in the model spans the cover's gap. It clears the")
        print("     column by %.1f mm all round: a %.0f mm sleeve over a %.0f"
              % (COVER_GAP, P.MAST_COVER_W, P.COL_SIDE))
        print("     mm tube, which is where its clip or its screws must go.")
    if open_:
        print("  %d of %d has a gap, and the head's %.1f mm is not a defect:"
              % (len(open_), len(rows), P.FORK_GAP))
        print("  it is RUNNING CLEARANCE - the head turns on the fork, so what")
        print("  it is missing is the BEARING, not a bolt. The fork's own joint")
        print("  to the column lands on the 6061 plug, metal on metal, 0.0 mm.")
    else:
        print("  every pair meets. The joints can be sized on contact.")

    print("")
    print("-" * 72)
    print("  8. THE COLUMN SIDE IS THE EASY ONE")
    print("-" * 72)
    print("  the %.1f mm 6061 column wall cannot be tapped either - it is"
          % P.COL_WALL)
    print("  %.2fx at M6. But metal takes a rivnut, and a rivnut in metal"
          % (strip_n(6.0, P.COL_WALL, "6061") / preload_n(mf.BOLT_AS)))
    print("  is a different answer from an insert in plastic:")
    print("")
    print("  %-6s %12s %14s %12s"
          % ("bolt", "tapped", "rivnut %.0f mm" % RIVNUT_LE, "vs preload"))
    for name, d, _p, _h, area, _w in BOLTS:
        tap = strip_n(d, P.COL_WALL, "6061") / preload_n(area)
        riv = strip_n(d, RIVNUT_LE, "6061") / preload_n(area)
        print("  %-6s %11.2fx %13.2fx %11s"
              % (name, tap, riv, "ok" if riv >= 1.0 else "SHORT"))
    print("")
    print("  -> a rivnut clears a full preload at every size. The column")
    print("     side of both column joints is solved; the PETG side is not,")
    print("     and the two sides of one bolt want different preloads.")

    print("")
    print("-" * 72)
    print("  9. AND THE YOKE HAS A MATERIAL NOW")
    print("-" * 72)
    print("  part_mass.py excluded TiltYoke for having no material stated.")
    print("  The fork drawn on 2026-09-22 has one: TiltFork is PETG at")
    print("  100 %s infill, ColumnTopPlug and ForkSleeves are 6061." % "%")
    print("  It is one side of two joints and carries %.2f kg of head. The"
          % hangs_on(HEAD_PARTS))
    print("  THREAD goes in the yoke and the head shell only takes the")
    print("  bearing, so the yoke's material decides one side and the")
    print("  %.1f mm PETG head wall caps the other whatever it is:"
          % HEAD_WALL)
    print("")
    print("  %-6s %13s %13s %10s  %s"
          % ("bolt", "printed", "machined", "gain", "what caps the metal one"))
    same, caps = [], []
    for name, d, _p, _h, area, _w in BOLTS:
        pg, _a = usable_preload(name, d, area, "PETG", HEAD_WALL)
        al, lim = usable_preload(name, d, area, "6061", HEAD_WALL)
        print("  %-6s %11.0f N %11.0f N %9.2fx  %s"
              % (name, pg, al, al / pg, lim))
        if abs(al - pg) < 1.0:
            same.append(name)
            if lim not in caps:
                caps.append(lim)
    print("")
    print("  that is the decision which sizes these two joints, and it has")
    print("  never been made. A printed yoke is an insert joint; a machined")
    print("  one is a rivnut joint and the head shell's own wall becomes")
    print("  the limit instead.")
    if same:
        print("  !! and at %s it stops mattering: %s caps"
              % (", ".join(same), " and ".join(caps)))
        print("     both hosts at the same figure, so the yoke's material")
        print("     changes nothing there. Where the decision is worth")
        print("     making is wherever that is NOT the binding limit.")
    else:
        print("  the material changes the answer at every size.")

    print("")
    print("-" * 72)
    print("  10. WHAT THE OWNER DECIDED, AND WHAT IT MAKES OF THIS")
    print("-" * 72)
    print("  decisions.py, ADR-0007: the scheme is a %s, and where a"
          % D.SHELL_FIX_SCHEME)
    print("  sleeve cannot reach it is a %s. So the preload above is"
          % D.SHELL_FIX_BLIND_METAL)
    print("  no longer the ceiling - the clamp path is metal and the bolt")
    print("  goes to a FULL preload, which is what the tilt fork's sleeves")
    print("  already do. And the yoke is %s." % D.YOKE_MATERIAL)
    print("")
    print("  but a sleeve needs a nut on its far side, and that is a")
    print("  question about REACH, not about strength:")
    print("")
    print("  %-30s %-9s %s" % ("joint", "verdict", "why"))
    kinds = {}
    for joint, _host, _t, _mat in JOINTS:
        kind, _grip, why = REACH[joint]
        kinds[kind] = kinds.get(kind, 0) + 1
        head = "  %-30s %-9s " % (joint, kind)
        for i, line in enumerate(textwrap.wrap(why, 28)):
            print("%s%s" % (head if i == 0 else " " * len(head), line))
    print("")
    thru = kinds.get("through", 0)
    print("  !! %d OF %d JOINTS CAN TAKE A SLEEVE." % (thru, len(JOINTS)))
    if kinds.get("blind", 0):
        metal = [j for j, (k, _g, _w) in REACH.items()
                 if k == "blind" and dict((a, d) for a, _b, _c, d
                                          in JOINTS)[j] == "6061"]
        plastic = [j for j, (k, _g, _w) in REACH.items()
                   if k == "blind" and j not in metal]
        print("     %d are blind. %d of those are into METAL, where a %s"
              % (kinds["blind"], len(metal), D.SHELL_FIX_BLIND_METAL))
        print("     already reached a full preload in section 8 - the")
        print("     decision changes nothing there and nothing is open.")
        if plastic:
            print("     !! BUT %d IS BLIND INTO PLASTIC: %s."
                  % (len(plastic), ", ".join(plastic)))
            print("        A sleeve cannot serve it, so section 5's ceiling")
            print("        and insert-test.py's creep still govern that one")
            print("        joint - unless the shelf grows a turned-up tab")
            print("        and the joint becomes a through-joint. That is a")
            print("        REDESIGN and it is not drawn.")
    if kinds.get("?", 0):
        print("     %d cannot be answered with a bolt at all: the head"
              % kinds["?"])
        print("     TURNS on the fork, so that joint is a bearing, and no")
        print("     bearing is selected.")
    print("")

    cover_drawn()
    guard_drawn()

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  - it SELECTS nothing. No size, length, head type, grade or")
    print("    torque is chosen here: sections 11 and 12 read the mast")
    print("    cover's and the rear guards' screws from the model, and set")
    print("    no torque for them.")
    print("  - no design load exists for any of them. The shove is a bound")
    print("    on a pusher, which the base is to hold without yield")
    print("    (ADR-0018), and the handling case - someone lifting the robot")
    print("    by the mast - is not bounded by anything.")
    print("  - PETG at %.0f MPa is ASSUMED, the low end of 45-53, and every"
          % PETG_F)
    print("    PETG figure moves with it. Printed parts are weaker across")
    print("    the layers than in them and an insert loads them that way.")
    print("  - the insert lengths are typical parts, not selected ones, and")
    print("    section 4's finding is about how they SCALE, which holds")
    print("    whatever the exact lengths are.")
    print("  - it considers only THREADS: tap, rivnut, insert. It does not")
    print("    consider bypassing the plastic, which is what the tilt fork")
    print("    does - a 6061 sleeve through its plate puts the clamp")
    print("    path in metal and restores a full preload. insert-test.py")
    print("    prices that against a blind insert; neither study ranks them.")
    print("  - the preload figures above are what the plastic holds when it")
    print("    is FIRST tightened. PETG creeps, and insert-test.py puts the")
    print("    sustained figure near a third of them.")
    print("  - it adds no hole to the CAD; the cover's and the guards' are")
    print("    the build's.")
    print("=" * 72)


if __name__ == "__main__":
    main()
