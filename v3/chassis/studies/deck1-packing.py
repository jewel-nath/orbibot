"""What fits on deck 1, and where the CG lands once it does.

Standalone. Imports no CAD, builds nothing, modifies nothing. It reuses the
deck outline from battery-packing.py rather than restating it.

The baseline figures it works from are OUTPUTS of the layout build, taken from
params.py so that they follow the model instead of a date. They are computed
from geometry, not weighed. Until 2026-09-18 they were typed here as the
26.8 kg / 277.0 / +4.0 of a headless run on 2026-09-16, which was two
generations behind by then and made every figure below wrong by the same
amount.

Two things moved here, and the model carries both now. The battery box grew
to hold eight cells (see battery-packing.md), and the electronics came down
from the tower to deck 1 - the skirt already hides everything below Z 250, so
that cost no scan. The pack entered build-layout.py on 2026-09-18 and the
electronics on 2026-09-23, with the mast migration. So nothing is left to
move: the lists below that would move something are empty, and stay here
for the next proposal.
"""

import importlib.util
import json
import math
import os

import sys

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

_spec = importlib.util.spec_from_file_location(
    "battery_packing", os.path.join(_here, "battery-packing.py"))
bp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bp)

deck_half_width = bp.deck_half_width
DECK_TOP = bp.DECK_TOP

with open(paths.PRINT_GEOMETRY) as _f:
    _MODEL = json.load(_f)["parts"]


def model_kg(name):
    """A part's mass as the model weighs it."""
    return _MODEL[name]["kg"]

# The layout build's own output, via params.py. Computed, never weighed.
BASE_KG, BASE_CG_Z, BASE_CG_X = P.ROBOT_KG, P.CG_MM, P.CG_X_MM
SKIRT_TOP = P.SKIRT_Z1          # the ceiling for anything UNDER the lid
# ADR-0009 gave the base a lid on the skirt's top edge, so there are two
# ceilings now. A part built to pass THROUGH the lid may reach its top face;
# everything else still stops at the skirt. The prose below the fit checks
# said this before it was code.
LID_TOP = P.LID_Z1
THROUGH = ("LiDAR pedestal",)
# The A1M8's optical centre above its OWN base - a vendor property, not a
# layout choice, which is why params.SCAN_Z rides on LIDAR_Z0.
LIDAR_SCAN_Z = P.SCAN_Z

# Contact geometry from ADR-0003, in the model frame: the drive tyres on the
# axle, params.DRIVE_CONTACTS, and the caster pivots, params.CASTERS.
HALF_TRACK, TRAIL = P.TRACK / 2.0, P.CASTER_TRAIL


class Item:
    def __init__(self, name, x0, x1, y0, y1, z0, z1, kg, note=""):
        self.name, self.kg, self.note = name, kg, note
        self.x0, self.x1, self.y0, self.y1, self.z0, self.z1 = (
            x0, x1, y0, y1, z0, z1)

    @property
    def cx(self):
        return (self.x0 + self.x1) / 2

    @property
    def cz(self):
        return (self.z0 + self.z1) / 2

    def overlaps(self, o):
        return (self.x0 < o.x1 and o.x0 < self.x1
                and self.y0 < o.y1 and o.y0 < self.y1
                and self.z0 < o.z1 and o.z0 < self.z1)

    def clearance(self):
        """Smallest gap to the deck edge along this item's whole X span.
        Negative means it hangs off. Because deck_half_width already takes the
        skirt off, a positive figure here is also the gap to the skirt -
        which is what keeps an item out of a ToF's outward sightline.

        An item whose bottom is in the foot flange's Z band meets the FLANGE
        first, 15 mm further in than the wall; one starting above it meets
        only the wall. Nothing here knew the flange existed until 2026-09-18,
        because it did not."""
        inset = bp.FOOT_INSET if self.z0 < bp.FOOT_Z1 else bp.WALL_INSET
        steps = max(int(self.x1 - self.x0), 2)
        return min(deck_half_width(self.x0 + (self.x1 - self.x0) * i / steps,
                                   inset)
                   - max(abs(self.y0), abs(self.y1))
                   for i in range(steps + 1))


# Existing, unchanged by this study.
KEEP = [
    # The base plug's flange, and the shroud standing on it; the plug's
    # spigot is inside the shroud's box, so its whole mass is on this row.
    Item("column base plug", -P.MAST_FOOT / 2, P.MAST_FOOT / 2,
         -P.MAST_FOOT / 2, P.MAST_FOOT / 2, DECK_TOP, P.COL_Z0,
         model_kg("ColumnBasePlug"), "flange; the spigot stands inside"),
    Item("mast shroud", -P.SHROUD_W / 2, P.SHROUD_W / 2,
         -P.SHROUD_W / 2, P.SHROUD_W / 2, P.COL_Z0, P.DECK2_Z0,
         model_kg("MastShroud")),
    # ADR-0033: across the robot in front of the column, on its back
    Item("driver ZLAC8015D", P.DRV_X0, P.DRV_X1, P.DRV_Y0, P.DRV_Y1,
         DECK_TOP, DECK_TOP + P.DRV_H + P.DRV_CONN,
         model_kg("Driver_ZLAC8015D"),
         "%.0f of body plus %.2f of terminals, measured"
         % (P.DRV_H, P.DRV_CONN)),
    # ADR-0024: a tube to a flange under the lid, its foot tab rearward
    Item("LiDAR pedestal", P.LIDAR_X + P.LIDAR_PEDESTAL_FOOT[0],
         P.LIDAR_X + P.LIDAR_PEDESTAL_R,
         -P.LIDAR_PEDESTAL_TOP[1], P.LIDAR_PEDESTAL_TOP[1], DECK_TOP,
         P.LID_Z0, model_kg("LidarPedestal"),
         "tube r%.0f at X %.0f with its flange and foot, boxed here"
         % (P.LIDAR_PEDESTAL_R, P.LIDAR_X)),
    # In the model since 2026-09-18, so it is KEEP and not MOVED: its
    # footprint is still checked here, but it contributes no delta any more.
    # It used to, and this study also had to take the old 2.40 kg box back
    # out - both of which would now be counting the same pack twice.
    Item("battery pack, 8S", P.PACK_X_REAR, P.PACK_X_REAR + P.PACK_L,
         -P.PACK_W / 2, P.PACK_W / 2, DECK_TOP, DECK_TOP + P.PACK_H, P.PACK_KG,
         "rear face at params.PACK_X_REAR, on the centreline; it spans the "
         "rear ToF's Z band, so it stops short of that body"),
]
# The 1.90 kg "Electronics" block build-layout.py carried in the tower until
# 2026-09-23 was never itemised: the only recorded mass in it was the mini PC
# at 0.455 kg, and its 125x110 footprint was the PC's alone. Split here, the
# parts that are not the PC went on a shelf above it rather than inventing
# new deck area:
#   USB3 powered hub 0.20, ESP32-S3 + carrier 0.05, IMU 0.01, USB-CAN 0.06,
#   brackets and plate 0.20, internal cabling 0.25 = 0.77 kg, all ASSUMED.
# The model builds them from params.py since the mast migration, so they are
# KEEP now, like the pack: checked for fit here, and no delta.
KEEP += [
    Item("mini PC, SER5 Pro", P.PC_X0, P.PC_X1, P.PC_Y0, P.PC_Y1,
         P.PC_Z0, P.PC_Z0 + P.PC_H, P.PC_KG,
         "125 x 110 x 40 on 2.5 mm feet, 455 g - recorded, not assumed; "
         "on its tray over the front-right caster's stem nut"),
    Item("control shelf", P.PC_X0, P.PC_X1, P.PC_Y0, P.PC_Y1,
         P.SHELF_Z0, P.SHELF_Z1, P.SHELF_KG,
         "hub, ESP32, IMU, USB-CAN, brackets, cabling - all assumed"),
    # BMS, balancer, contactor, fuses, precharge, 19V and 5V converters. X
    # was pulled back from 240 to clear the front-left ToF body of the
    # six-sensor ring, which left the model on 2026-09-23; the front fillet
    # leaves 17.0 mm to the skirt at Y 200. Footprint reserved, mass ASSUMED.
    Item("power block", P.POWER_X0, P.POWER_X1, P.POWER_Y0, P.POWER_Y1,
         P.POWER_Z0, P.POWER_Z0 + P.POWER_H, P.POWER_KG,
         "BMS, balancer, contactor, fuses, precharge, 19V and 5V converters"),
]

# What this study would move, resize or add to the model. Empty since the
# mast migration: the model carries every item above. A proposal goes here
# and every study that asks for the packed robot sees it.
MOVED = []
# What this packing takes OUT of the model, as
# (part name, kg, Z, X, why). The name is the model's, so fall-case.py
# can drop the same bodies from its rebuild without naming them again.
#
# Module level because four other scripts apply these same deltas and each
# used to type its own copy: print-plan.py, deck-load.py as a bare
# "- 2.40 - 1.90", fall-case.py as a tuple of part names, and mass-audit.py
# as two typed lumps - the copy that was missed, found on 2026-09-23. A
# 2.40 kg Battery_8S box at Z 156, X -160 was the first row until 2026-09-18.
# The model carries the real pack now, so removing it here and adding it back
# would count the same cells twice - and each of those five copies got it
# wrong in its own way until they were pointed here.
REMOVED = []

# Not in the model at all. Empty since the power block went in.
MISSING = []

# ---------------------------------------------------------- what is already
# there. The model's ToF ring and cliff pair are real bodies on deck 1's
# Z band, and leaving them out of a clash test is how the first version of this
# study reported "zero clashes" while two of them were occupied. Each ToF body
# is params' TOF_BODY box, yawed to face outward and pitched down TOF_TILT, set
# back so its face is TOF_FACE_IN inboard of the ring station - as
# the layout build builds it. Each cliff body hangs from its pivot turned
# forward to its block's aim, params.cliff_body_xz(). A tilted or yawed box
# is reduced to its axis-aligned bound here, which can only over-report a
# clash, never miss one. Stations from params.py.
TOF_Z, TOF_RING = P.TOF_Z, P.TOF_RING


def tof_item(tag, px, py, deg):
    rad, tilt = math.radians(deg), math.radians(P.TOF_TILT)
    back = P.TOF_FACE_IN + P.TOF_BODY_L / 2 * math.cos(tilt)
    cx, cy = px - back*math.cos(rad), py - back*math.sin(rad)
    cz = TOF_Z + P.TOF_BODY_L / 2 * math.sin(tilt)
    hl = P.TOF_BODY_L / 2 * math.cos(tilt) + P.TOF_BODY_H / 2 * math.sin(tilt)
    hw = P.TOF_BODY_W / 2
    hz = P.TOF_BODY_L / 2 * math.sin(tilt) + P.TOF_BODY_H / 2 * math.cos(tilt)
    hx = hl*abs(math.cos(rad)) + hw*abs(math.sin(rad))
    hy = hl*abs(math.sin(rad)) + hw*abs(math.cos(rad))
    return Item("ToF_" + tag, cx-hx, cx+hx, cy-hy, cy+hy,
                cz-hz, cz+hz, 0.012, "yawed %.0f deg, bound to its AABB" % deg)


def cliff_item(tag, sy):
    xs, zs = zip(*P.cliff_body_xz(P.CLIFF_AIM_SET))
    return Item("Cliff_" + tag, min(xs), max(xs),
                sy*P.CLIFF_Y - P.CLIFF_W/2, sy*P.CLIFF_Y + P.CLIFF_W/2,
                min(zs), max(zs), 0.012,
                "turned %.0f deg, bound to its AABB" % P.CLIFF_AIM_SET)


FIXED = ([tof_item(*t) for t in TOF_RING]
         + [cliff_item(tag, sy) for tag, sy in (("L", 1), ("R", -1))])


def support(theta, cg_x):
    """Distance from the CG to the hull edge with outward normal theta,
    minimised over every caster heading. Same bound as the caster audit."""
    nx, ny = math.cos(theta), math.sin(theta)
    return (max(max(x * nx + y * ny for x, y in P.DRIVE_CONTACTS),
                max(x * nx + y * ny for x, y in P.CASTERS) - TRAIL)
            - cg_x * nx)


def worst_margin(cg_x):
    samples = 360000
    return min((support(i * math.tau / samples, cg_x), i * math.tau / samples)
               for i in range(samples))


G = 9.81


def leads_needed(kg, cg_z):
    """The CG's least leads over the drive axle, mm, as (what asks, lead):
    caster-stability.py's nose rule in each named pose and its acceleration
    cap's rule. Loaded when asked for, so the studies that read this one's
    lists do not run it."""
    spec = importlib.util.spec_from_file_location(
        "caster_stability", paths.study("caster-stability.py"))
    cs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cs)
    return [(what, lead) for what, _pitch, lead in cs.named_leads(kg, cg_z)]


# The pack as the model draws it (build/v3/hold_downs.py): the tray's lips
# stand PACK_FIT + PACK_LIP_T past each end of the cells and rise TRAY_H off
# the deck; its bars and posts stand inside its X span.
TRAY_PAST = P.PACK_FIT + P.PACK_LIP_T
TRAY_H = P.PACK_TRAY_T + P.PACK_LIP_H
# The cells' terminals and busbars past each end, mm, the tray growing with
# them. ASSUMED: battery-packing.md's "roughly 5-8 mm per end" for real
# hardware; 0 is the bare cell the tray is drawn round.
BUSBAR_E = (0.0, 5.0, 8.0)
# The pack's main terminal post, and the MRBF fuse decisions.PACK_FUSE_AT_POST
# puts on it, stand at one end, where the main lead and the nine balance leads
# of an 8S pack leave too. Past that end's busbars they take POST_E more,
# ASSUMED: no post, fuse or lead is selected or filed, so no document narrows
# it. The low end is a stud, a terminal fuse and a lug; the high end adds the
# main lead bent away. Taken over the tray's and the cells' whole height,
# since where the post stands on the end is not designed.
POST_E = (25.0, 40.0)
# What moves with the pack, by the model's part names or their prefixes.
PACK_PARTS = ("Battery_8S", "Battery_Tray", "PackPads", "PackBars",
              "PackPosts", "PackBolt_")
# Every station's bars stand on deck 1's tapped rows.
assert all(round(s + b, 6) in P.PACK_ROW_X
           for s in P.PACK_STATIONS for b in P.PACK_BAR_IN)


def pack_bodies(rear, e, post=0.0):
    """The tray and the cells with their busbars, e past each end and the
    terminal post `post` past the rear one, with the cells' rear face at X
    `rear`."""
    half = P.PACK_W / 2 + TRAY_PAST
    tray = Item("the tray", rear - e - post - TRAY_PAST,
                rear + P.PACK_L + e + TRAY_PAST, -half, half,
                DECK_TOP, DECK_TOP + TRAY_H, 0.0)
    cells = Item("the cells", rear - e - post, rear + P.PACK_L + e,
                 -P.PACK_W / 2, P.PACK_W / 2,
                 DECK_TOP + P.PACK_TRAY_T, DECK_TOP + P.PACK_H, 0.0)
    return tray, cells


def pack_blocked(rear, e, bodies=(0, 1), post=0.0):
    """What stops the pack with its cells' rear face at X `rear`, as
    (body, what) pairs; empty where it fits. `bodies` picks the tray, 0,
    and the cells, 1."""
    pack = [i for i in KEEP if i.name.startswith("battery pack")][0]
    others = [i for i in KEEP + MOVED + MISSING + FIXED if i is not pack]
    out = []
    for k in bodies:
        body = pack_bodies(rear, e, post)[k]
        if body.clearance() < 0:
            out.append((body.name, "the foot flange" if body.z0 < bp.FOOT_Z1
                        else "the skirt wall"))
        out += [(body.name, o.name) for o in others if body.overlaps(o)]
    return out


def pack_room(e, bodies=(0, 1), post=0.0):
    """The runs of X the cells' rear face can stand in with nothing else
    moved, to 0.01 mm, each as (x0, x1, what stops it behind, what stops it
    ahead): on deck 1, clear of the foot flange and the wells, and clashing
    with no other item, its Y and Z as they are."""
    def fits(rear):
        return not pack_blocked(rear, e, bodies, post)

    def edge(inside, outside):
        for _ in range(30):
            mid = (inside + outside) / 2
            inside, outside = (mid, outside) if fits(mid) else (inside, mid)
        return inside

    runs, start, last = [], None, None
    for k in range(int(math.ceil(P.BASE_XR)), int(P.BASE_XF) + 1):
        if fits(k):
            start = k if start is None else start
            last = k
        elif start is not None:
            runs.append((start, last))
            start = None
    if start is not None:
        runs.append((start, last))
    out = []
    for a, b in runs:
        x0, x1 = edge(a, a - 1.0), edge(b, b + 1.0)
        out.append((x0, x1, pack_blocked(x0 - 0.5, e, bodies, post),
                    pack_blocked(x1 + 0.5, e, bodies, post)))
    return out


def _stops(pairs):
    return ", ".join("%s stops %s" % (what if what[0].isupper()
                                      or what.startswith("the ")
                                      else "the " + what, body)
                     for body, what in pairs)


def pack_section(cg_x, cg_z, mass):
    """What v3's deck and support allow the pack. Moves nothing: ADR-0033
    keeps it at params.PACK_X_REAR."""
    moving = [n for n in _MODEL if any(n.startswith(k) for k in PACK_PARTS)]
    kg = sum(model_kg(n) for n in moving)
    per = kg / mass                     # CG travel per mm of the pack's
    lead = cg_x - P.AXLE_X
    needs = leads_needed(mass, cg_z)
    binds, floor = max(needs, key=lambda r: r[1])
    print("")
    print("WHERE THE PACK STANDS (ADR-0033) - computed, nothing moved")
    print("-" * 74)
    print("  the CG leads the drive axle, X %.0f, by %.1f mm at CG X %+.1f;"
          % (P.AXLE_X, lead, cg_x))
    print("  at %.2f kg it must lead by (caster-stability.py: ADR-0031's nose"
          % mass)
    print("  rule m g d >= 2 x I_peak x Kt x 1.1 in each named pose, at its")
    print("  worse caster trail, and the cap's rule):")
    for what, need in needs:
        print("    %6.1f mm  %s" % (need, what))
    print("  so %s binds: %s."
          % (binds, "%.1f mm to spare" % (lead - floor) if lead >= floor
                    else "%.1f mm SHORT" % (floor - lead)))
    print("  the cells, the tray, its bars, pads, posts and screws move")
    print("  together, %.3f kg in the model: the CG moves %.2f mm per 100 mm,"
          % (kg, 100.0 * per))
    print("  and each mm of lead takes %.1f mm of pack travel." % (1.0 / per))
    print("  the drawn tray is %.0f mm long, its lips %.1f mm past each end of"
          % (P.PACK_L + 2 * TRAY_PAST, TRAY_PAST))
    print("  the cells; terminals and busbars add e an end (ASSUMED:")
    print("  battery-packing.md's 5-8 mm for real hardware), the tray growing")
    print("  with them. Where the cells' rear face can stand, its Y and Z as")
    print("  they are and nothing else moved:")
    rooms = {}
    for e in BUSBAR_E:
        rooms[e] = pack_room(e)
        for x0, x1, behind, ahead in rooms[e]:
            print("    e %.0f mm: X %+.1f .. %+.1f, lead %.1f .. %.1f mm"
                  % (e, x0, x1, lead + per * (x0 - P.PACK_X_REAR),
                     lead + per * (x1 - P.PACK_X_REAR)))
            print("      behind, %s; ahead, %s" % (_stops(behind),
                                                  _stops(ahead)))
    for x0, x1, behind, ahead in pack_room(0.0, bodies=(1,)):
        print("    the bare cells, without the tray's lips: X %+.1f .. %+.1f"
              % (x0, x1))
        print("      behind, %s; ahead, %s" % (_stops(behind), _stops(ahead)))
    # The post goes at the end with room: from today's station, what each
    # end of the room leaves past the busbars.
    now = P.PACK_X_REAR
    print("  the main terminal post, with the MRBF fuse decisions.py puts on")
    print("  it, the main lead and the nine balance leads leave one end. From")
    print("  X %+.0f, the room the busbars leave past each end:" % now)
    for e in BUSBAR_E:
        x0, x1, _b, _a = next(r for r in rooms[e] if r[0] <= now <= r[1])
        print("    e %.0f mm: %.1f mm behind, %.1f ahead to the plug's flange"
              % (e, now - x0, x1 - now))
    print("  so the post goes at the REAR end. It takes %.0f-%.0f mm more"
          % POST_E)
    print("  there (ASSUMED: a stud, a terminal fuse and a lug, up to the main")
    print("  lead bent away; no post, fuse or lead is selected), over the")
    print("  tray's and the cells' whole height.")
    posted = {(e, p): pack_room(e, post=p) for e in BUSBAR_E for p in POST_E}
    pitch = sorted(set(round(b - a, 6) for a, b in
                       zip(P.PACK_ROW_X, P.PACK_ROW_X[1:])))
    print("  deck 1's tapped rows for the bars' posts, %d a side, %s mm"
          " apart, at X" % (len(P.PACK_ROW_X),
                            " / ".join("%.0f" % d for d in pitch)))
    print("    %s;" % ", ".join("%+.0f" % x for x in P.PACK_ROW_X))
    print("  the pack's stations on them, as the cells' rear face, and whether")
    print("  it fits at e = %s mm, without the post and with it:"
          % " / ".join("%.0f" % e for e in BUSBAR_E))
    print(("    %7s %9s %11s   %s"
           % ("X", "lead, mm", "vs binding",
              "   ".join("%-15s" % c for c in ["no post"] + [
                  "post %.0f mm" % p for p in POST_E]))).rstrip())
    for s in P.PACK_STATIONS:
        at = lead + per * (s - now)

        def inside(runs):
            return "yes" if any(x0 <= s <= x1 for x0, x1, _b, _a in runs) \
                else "no"
        cols = [" / ".join(inside(rooms[e]) for e in BUSBAR_E)]
        cols += [" / ".join(inside(posted[(e, p)]) for e in BUSBAR_E)
                 for p in POST_E]
        print(("    %+7.0f %9.1f %+11.1f   %s"
               % (s, at, at - floor,
                  "   ".join("%-15s" % c for c in cols))).rstrip())
    print("    today its rear face is at X %+.0f." % now)
    for p in POST_E:
        for e in BUSBAR_E:
            run = [r for r in posted[(e, p)] if r[0] <= now <= r[1]]
            if run:
                print("  post %.0f mm, e %.0f: X %+.0f keeps %.1f mm behind it"
                      % (p, e, now, now - run[0][0]))
            else:
                runs = ["X %+.1f .. %+.1f, %s" % (
                    x0, x1, "holding the station at " + ", ".join(
                        "%+.0f" % st for st in P.PACK_STATIONS
                        if x0 <= st <= x1) if any(
                            x0 <= st <= x1 for st in P.PACK_STATIONS)
                    else "which holds no row's station")
                    for x0, x1, _b, _a in posted[(e, p)]]
                print("  post %.0f mm, e %.0f: X %+.0f does NOT fit; %s"
                      % (p, e, now, "; ".join(runs) if runs
                         else "nowhere on deck 1 does"))
    need = now + (floor - lead) / per
    print("  the binding lead holds with the cells' rear face at X %+.1f or"
          % need)
    print("  forward of it. ADR-0033 keeps the pack at X %+.0f; its rows move"
          % now)
    print("  it back, giving lead away, if the built CG leads by more than the")
    print("  rule needs, and the peak current set from the weighed CG makes up")
    print("  a shortfall.")


def main():
    items = KEEP + MOVED + MISSING + FIXED
    print("DECK 1 OCCUPANCY")
    print("-" * 74)
    print("  %-22s %14s %14s %12s %6s %9s"
          % ("item", "X", "Y", "Z", "kg", "to skirt"))
    for it in items:
        print("  %-22s %6.0f..%-6.0f %6.1f..%-6.1f %5.0f..%-5.0f %6.2f %7.1f mm"
              % (it.name, it.x0, it.x1, it.y0, it.y1, it.z0, it.z1, it.kg,
                 it.clearance()))

    print("")
    print("FIT CHECKS")
    print("-" * 74)
    bad = 0
    for a, b in ((x, y) for i, x in enumerate(items) for y in items[i + 1:]):
        if a.overlaps(b):
            print("  CLASH  %s and %s" % (a.name, b.name))
            bad += 1
    for it in items:
        if it in FIXED:
            continue        # sensors live IN the skirt wall by design
        gap = it.clearance()
        if gap < 0:
            print("  OFF DECK  %s hangs %.1f mm past the edge" % (it.name, -gap))
            bad += 1
        ceiling = LID_TOP if it.name in THROUGH else SKIRT_TOP
        if it.z1 > ceiling:
            print("  TOO TALL  %s reaches Z %.0f, above the %s at %.0f"
                  % (it.name, it.z1,
                     "lid" if it.name in THROUGH else "skirt", ceiling))
            bad += 1
    print("  %d problems, %d items, tallest Z %.0f (skirt %.0f, LiDAR scan "
          "%.0f)" % (bad, len(items), max(i.z1 for i in items), SKIRT_TOP,
                     LIDAR_SCAN_Z))
    # The mast shroud and the LiDAR pedestal reach their ceiling because they
    # are BUILT to - the pedestal through the lid, ADR-0009, and the shroud to
    # the skirt line, where deck 2 stands on it in the lid's opening. The driver is a BOUGHT part that has to fit under, so its
    # headroom is the one that can be spent by a part being bigger than
    # assumed - and it has been. It is reported separately because the line
    # above only says "tallest".
    print("  driver needs %.2f mm of the %.0f from the deck top to deck 2's "
          "underside, leaving %.2f"
          % (P.DRV_H + P.DRV_CONN, P.DECK2_Z0 - DECK_TOP,
             P.DECK2_Z0 - DECK_TOP - P.DRV_H - P.DRV_CONN))
    print("  tightest gap to the deck edge %.1f mm (%s); inside a wheel well "
          "that is the deck edge, not the skirt"
          % (min(i.clearance() for i in items if i not in FIXED),
             min((i for i in items if i not in FIXED),
                 key=lambda i: i.clearance()).name))

    # Deltas against the headless build-layout figures.
    print("")
    print("WHAT THIS DOES TO THE CENTRE OF GRAVITY")
    print("-" * 74)
    mass = BASE_KG
    mom_z = BASE_KG * BASE_CG_Z
    mom_x = BASE_KG * BASE_CG_X
    for _name, kg, cz, cx, why in REMOVED:
        mass -= kg
        mom_z -= kg * cz
        mom_x -= kg * cx
        print("  - %-34s %5.2f kg at Z %3.0f, X %+5.0f" % (why, kg, cz, cx))
    for it in MOVED + MISSING:
        mass += it.kg
        mom_z += it.kg * it.cz
        mom_x += it.kg * it.cx
        print("  + %-34s %5.2f kg at Z %3.0f, X %+5.0f"
              % (it.name, it.kg, it.cz, it.cx))
    cg_z, cg_x = mom_z / mass, mom_x / mass
    pending = bool(REMOVED or MOVED or MISSING)
    print("")
    if pending:
        print("  before   %.2f kg   CG Z %.1f   CG X %+.1f"
              % (BASE_KG, BASE_CG_Z, BASE_CG_X))
        print("  after    %.2f kg   CG Z %.1f   CG X %+.1f"
              % (mass, cg_z, cg_x))
    else:
        print("  nothing: the model carries every item above, so the CG is")
        print("  the model's own - %.2f kg at CG Z %.1f, CG X %+.1f."
              % (BASE_KG, BASE_CG_Z, BASE_CG_X))

    print("")
    print("MARGINS, ALL-HEADING, WITH THE CG WHERE IT ACTUALLY LANDS")
    print("-" * 74)
    rows = [("today", BASE_CG_X, BASE_CG_Z)]
    if pending:
        rows.append(("after this packing", cg_x, cg_z))
    for label, x, z in rows:
        d, theta = worst_margin(x)
        print("  %-20s CG X %+6.1f  Z %6.1f   margin %7.2f mm   tip %.2f deg"
              % (label, x, z, d, math.degrees(math.atan2(d, z))))
        print("      %-16s rear %6.2f   front %6.2f   side %6.2f  (mm)"
              % ("", x - P.REAR_SUPPORT_X, P.FRONT_SUPPORT_X - x,
                 HALF_TRACK))

    # Rear and front margins move in opposite directions with CG X, so there
    # is a station where they meet - and the half-track caps the gain there.
    print("")
    print("  for reference, the balance point:")
    bal = (P.FRONT_SUPPORT_X + P.REAR_SUPPORT_X) / 2
    d, _ = worst_margin(bal)
    print("    CG X %+.1f would give rear = front = %.1f mm, capped by the "
          "half-track at %.0f" % (bal, bal - P.REAR_SUPPORT_X, HALF_TRACK))
    print("    worst margin there %.2f mm, tip %.2f deg at Z %.1f"
          % (d, math.degrees(math.atan2(d, cg_z)), cg_z))
    print("    NOT adopted here: moving the CG off the drive axle also moves")
    print("    load off the drive tyres, and traction is unmeasured.")

    pack_section(cg_x, cg_z, mass)


if __name__ == "__main__":
    main()
