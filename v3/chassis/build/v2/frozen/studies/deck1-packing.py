# FROZEN with v2. chassis/studies/deck1-packing.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=b1da30ba5ea7
# See build/v2/README.md.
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

# Contact geometry from ADR-0003, as distances from the drive axle at X 0.
HALF_TRACK, TRAIL = P.TRACK / 2.0, P.CASTER_TRAIL
CASTER_F, CASTER_R = P.CASTER_F, P.CASTER_R
PIVOTS = [(x, sy * y) for x, y in ((CASTER_F, P.CASTER_YF),
                                   (CASTER_R, P.CASTER_YR))
          for sy in (1, -1)]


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
    Item("driver ZLAC8015D", P.DRV_X, P.DRV_X + P.DRV_L,
         P.DRV_Y, P.DRV_Y + P.DRV_W,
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
         "moved forward from X -230 to stop short of the rear ToF's body, "
         "whose Z band the pack spans"),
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
# the layout build builds it. The tilted, yawed box is reduced to its
# axis-aligned bound here, which can only over-report a clash, never miss one.
# Stations from params.py; this study typed its own copy until 2026-09-23.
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


FIXED = [tof_item(*t) for t in TOF_RING] + [
    Item("Cliff_%s" % tag, P.CLIFF_X - P.CLIFF_L/2, P.CLIFF_X + P.CLIFF_L/2,
         sy*P.CLIFF_Y - P.CLIFF_W/2, sy*P.CLIFF_Y + P.CLIFF_W/2,
         P.CLIFF_Z - P.CLIFF_H, P.CLIFF_Z, 0.012)
    for tag, sy in (("L", 1), ("R", -1))]


def support(theta, cg_x):
    """Distance from the CG to the hull edge with outward normal theta,
    minimised over every caster heading. Same bound as the caster audit."""
    nx, ny = math.cos(theta), math.sin(theta)
    return (max(HALF_TRACK * abs(ny),
                max(x * nx + y * ny for x, y in PIVOTS) - TRAIL) - cg_x * nx)


def worst_margin(cg_x):
    samples = 360000
    return min((support(i * math.tau / samples, cg_x), i * math.tau / samples)
               for i in range(samples))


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
    print("  driver needs %.2f mm of the %.0f from the deck top to the skirt, "
          "leaving %.2f"
          % (P.DRV_H + P.DRV_CONN, SKIRT_TOP - DECK_TOP,
             SKIRT_TOP - DECK_TOP - P.DRV_H - P.DRV_CONN))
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
              % ("", (abs(CASTER_R) - TRAIL) + x, (CASTER_F - TRAIL) - x,
                 HALF_TRACK))

    # Rear and front margins move in opposite directions with CG X, so there
    # is a station where they meet - and the half-track caps the gain there.
    print("")
    print("  for reference, the balance point:")
    bal = ((CASTER_F - TRAIL) - (abs(CASTER_R) - TRAIL)) / 2
    d, _ = worst_margin(bal)
    print("    CG X %+.1f would give rear = front = %.1f mm, capped by the "
          "half-track at %.0f" % (bal, (abs(CASTER_R) - TRAIL) + bal,
                                  HALF_TRACK))
    print("    worst margin there %.2f mm, tip %.2f deg at Z %.1f"
          % (d, math.degrees(math.atan2(d, cg_z)), cg_z))
    print("    NOT adopted here: moving the CG off the drive axle also moves")
    print("    load off the drive tyres, and traction is unmeasured.")


if __name__ == "__main__":
    main()
