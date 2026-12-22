"""Is 0.90 kg in 123 x 105 x 70 mm a credible power block, or just a number?

deck1-packing.py reserves a box on deck 1 for "BMS, balancer, contactor, fuses,
precharge, 19V and 5V converters" and gives it 0.90 kg. Nothing was ever behind
either figure - no part, no dimension, no current.

This does two things it can do without buying anything:

  1. derives the CURRENT the block has to carry, from the motor drawing and the
     loads already in components.md, instead of assuming a BMS rating
  2. lays a representative set of parts into the reserved envelope and checks
     they fit, so the footprint is tested rather than trusted

!! Every part below is a TYPE with typical dimensions, not a selected product.
   Nothing here is a purchase, a recommendation or a vendor figure. The point
   is whether a block like this fits and weighs what was reserved.

Standalone: imports no CAD, builds nothing.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import params as P
import paths
import vendor_specs as V

# --- the pack, from components.md / battery-packing.md
PACK_S, CELL_V_NOM, CELL_V_FULL, PACK_AH = 8, 3.2, 3.65, 15.5
V_NOM = PACK_S * CELL_V_NOM
V_FULL = PACK_S * CELL_V_FULL
V_MIN = PACK_S * 2.5                      # LiFePO4 knee, not a measured cutoff

# --- the motors. The first version of this study assumed a flat 80% drive
# efficiency. The filed 24 V load curve for this exact motor says the motor
# alone never reaches 80% anywhere: its best point is 69.5% at 3.59 N.m, and by
# 6 N.m it is down to ~66%. Assuming 80% for motor AND driver was therefore
# above the motor's own ceiling. Measured rows are used instead.
# vendor/zltech/motor-zllg65asm250-4096-v2.0/curve-24v.pdf, VENDOR-REPORTED, not ours.
MOTOR_N = 2
CONT_NM, CONT_RPM = P.CONT_TORQUE, V.MOTOR_RATED_RPM
PEAK_NM, PEAK_RPM = P.PEAK_TORQUE, V.MOTOR_PEAK_RPM
# The bus the curve was measured at. Named because three places said it:
# this comment, the table's name and a print below. The pack is not at
# this voltage - studies/regen.py needs the difference.
CURVE_V = 24.0
# (torque N.m, speed rpm, Pout W, Pin W, efficiency %) at that bus.
CURVE_24V = [(3.59, 179.2, 67.32, 96.89, 69.5),     # the curve's best point
             (5.11, 166.2, 88.87, 132.04, 67.3),
             (5.79, 160.6, 97.30, 146.88, 66.2),
             (6.47, 155.4, 105.37, 163.33, 64.5),
             (13.50, 101.9, 144.05, 321.81, 44.8),  # the curve's most Pout
             (18.71, 56.7, 111.07, 456.35, 24.3),
             (22.76, 10.2, 24.31, 561.11, 4.3)]     # the curve's most Pin
# Of the electrical loss, the DRIVER's share is what heats the skirt -
# the motors hang outside it. A servo driver of this class is 95-97%; 96% is
# ASSUMED here, and the rest of the loss is taken to be in the motor.
DRIVER_EFF = 0.96

# --- everything else that runs off the pack. All ASSUMED except the PC's
# envelope, which follows its 19 V / 3.42 A supply.
# (name, watts, inside the skirt?, why). The flag matters: the first
# version of this study counted EVERY hotel watt as heat in the skirt, and the
# display, LiDAR and depth camera are all on the mast or the head.
HOTEL_W = [
    ("mini PC, SER5 Pro", 65.0, True, "its 19 V 3.42 A supply is 65 W"),
    ("7 in display", 5.0, False, "assumed; on the head"),
    ("LiDAR A1M8", 2.5, False, "assumed; on its pedestal above the skirt"),
    ("D435 depth camera", 2.0, False, "assumed; on the mast"),
    ("ToF ring, cliff pair, ESP32", 5.0, True, "assumed"),
    ("driver logic and fans", 10.0, True, "assumed"),
]

# --- the reserved envelope, from params.py - the box the layout build builds
# and deck1-packing.py checks. It was typed here until 2026-09-23. It stands
# on its tray over the front-left caster's stem nut (ADR-0026).
BOX_X0, BOX_X1 = P.POWER_X0, P.POWER_X1
BOX_Y0, BOX_Y1 = P.POWER_Y0, P.POWER_Y1
BOX_Z0 = P.POWER_Z0
BOX_Z1 = BOX_Z0 + P.POWER_H
RESERVED_KG = P.POWER_KG
# The searches' west bound along X. A wheel well's front end where a well
# stands ahead of the column's base plug, as v2's did beside the block; on v3
# the wells are behind the drive axle, so the plug's front face, the deck's
# electronics staying ahead of the column.
WELL_FRONT = P.AXLE_X + P.WELL_X
if WELL_FRONT > P.MAST_FOOT / 2.0:
    WEST_X, WEST_NAME = WELL_FRONT, "the wheel well"
else:
    WEST_X, WEST_NAME = P.MAST_FOOT / 2.0, "the column base plug's front face"
CLEAR = 4.0                               # air between parts, for wiring

# --- a representative block. (name, L, W, H mm, kg, why this size)
PARTS = [
    ("BMS, 8S common port", 100.0, 60.0, 15.0, 0.150,
     "typical 8S 60 A board; rating derived below"),
    ("active balancer, 8S", 85.0, 55.0, 15.0, 0.080,
     "capacitive 1.2 A class"),
    ("main contactor", 45.0, 40.0, 45.0, 0.120,
     "or an anti-spark switch; sized by the peak current"),
    # THE PACK'S MAIN FUSE USED TO BE HERE, as a 70 x 30 x 25 mm holder at
    # 0.080 kg, "ANL or MIDI, one size above peak". It left the block on
    # 2026-09-22 by ADR-0006: an MRBF mounts ON the battery terminal, which
    # is where deck-bonding.py requires it anyway, because a short from the
    # pack's own positive post to the deck bypasses anything downstream.
    # That is 25 mm of depth given back to a corner that had none.
    ("precharge R + relay", 50.0, 25.0, 25.0, 0.050,
     "inrush into the driver's bus capacitance"),
    ("DC-DC 24 to 19 V", 65.0, 50.0, 25.0, 0.120,
     "the PC's supply, 100 W class"),
    ("DC-DC 24 to 5 V", 50.0, 30.0, 15.0, 0.050,
     "sensors and logic, 25 W class"),
    ("busbars + terminals", 80.0, 30.0, 20.0, 0.100,
     "pack, drive and hotel taps"),
    ("mounting plate, standoffs, wiring", 0.0, 0.0, 0.0, P.POWER_MOUNT_KG,
     "no footprint of its own; it is what everything sits on"),
]


def _wrap(text, width):
    out, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        out.append(line)
    return out


def skirt_heat():
    """Watts landing INSIDE the skirt: (hotel load in there, driver loss).

    Only the hotel loads that are actually in there, plus the driver's share
    of the electrical loss. The motors hang outside the skirt and the display,
    LiDAR and depth camera are on the mast. studies/skirt-thermal.py turns
    this into a temperature and must not type it a second time.
    """
    inside_hotel = sum(w for _, w, ins, _ in HOTEL_W if ins)
    return inside_hotel, MOTOR_N * motor_pin(CONT_NM)[0] * (1.0 - DRIVER_EFF)


def drive_watts(nm, rpm):
    return MOTOR_N * nm * rpm * 2 * math.pi / 60.0


def motor_pin(nm):
    """Input power per motor at a given torque, read off the filed 24 V curve.

    Linear between the two bracketing measured rows. Vendor-reported, at 24.00 V
    - the pack's own voltage is not what the test ran at, so this is a power
    figure, and the pack current is taken from it separately.
    """
    rows = sorted(CURVE_24V)
    for (t0, n0, _, p0, e0), (t1, n1, _, p1, e1) in zip(rows, rows[1:]):
        if t0 <= nm <= t1:
            f = (nm - t0) / (t1 - t0)
            return p0 + f * (p1 - p0), n0 + f * (n1 - n0), e0 + f * (e1 - e0)
    raise ValueError("%.2f N.m is off the filed curve" % nm)


def shelf_rows(rects, side):
    """Depth used by a tallest-first shelf pack of (w, d) rectangles."""
    depth = x = rowd = 0.0
    for w, d in sorted(rects, key=lambda r: -r[1]):
        if w > side:
            return 1e9
        if x and x + CLEAR + w > side:
            depth += rowd + CLEAR
            x = rowd = 0.0
        x += (CLEAR if x else 0.0) + w
        rowd = max(rowd, d)
    return depth + rowd


_ORDERS = (lambda r: -r[0] * r[1], lambda r: -max(r),
           lambda r: -min(r), lambda r: -(r[0] + r[1]))


def pack_into(rects, width, deep):
    """Can these (w, d) rectangles all be placed in one width x deep tray?

    Maximal rectangles, best-short-side fit, under four orderings and with
    either rotation of every part. Stronger than shelf_rows above, which
    forces rows and so wastes the space beside a deep part: measured
    2026-09-19, the shelf pack needs 120 x 125 for this block and this finds
    a placement in 120 x 114 - which is the difference between the deck
    corner taking the block and not.

    Every part is padded by CLEAR on both sides and the tray grown by CLEAR,
    so two neighbours end up CLEAR apart and the outermost sits on the edge.
    """
    free = [(0.0, 0.0, width + CLEAR, deep + CLEAR)]
    for w, d in rects:
        w, d = w + CLEAR, d + CLEAR
        best = None
        for fx, fy, fw, fd in free:
            for ww, dd in ((w, d), (d, w)):
                if ww <= fw + 1e-9 and dd <= fd + 1e-9:
                    short = min(fw - ww, fd - dd)
                    if best is None or short < best[0]:
                        best = (short, fx, fy, ww, dd)
        if best is None:
            return False
        _, x, y, ww, dd = best
        ux0, uy0, ux1, uy1 = x, y, x + ww, y + dd
        cut = []
        for fx, fy, fw, fd in free:
            fx1, fy1 = fx + fw, fy + fd
            if ux0 >= fx1 or ux1 <= fx or uy0 >= fy1 or uy1 <= fy:
                cut.append((fx, fy, fw, fd))
                continue
            if ux0 > fx:
                cut.append((fx, fy, ux0 - fx, fd))
            if ux1 < fx1:
                cut.append((ux1, fy, fx1 - ux1, fd))
            if uy0 > fy:
                cut.append((fx, fy, fw, uy0 - fy))
            if uy1 < fy1:
                cut.append((fx, uy1, fw, fy1 - uy1))
        free = [a for a in cut
                if not any(b is not a and b[0] <= a[0] + 1e-9
                           and b[1] <= a[1] + 1e-9
                           and b[0] + b[2] >= a[0] + a[2] - 1e-9
                           and b[1] + b[3] >= a[1] + a[3] - 1e-9 for b in cut)]
    return True


def two_layer_fit(parts, width, deep, height):
    """A two-layer arrangement of parts in a width x deep tray, or None.

    Every split of the parts between the layers, and within each layer every
    rotation and four orderings. Returns (stacked height, lower count, upper
    count).

    ASYMMETRIC: the placement inside each layer is a heuristic, so a fit it
    FINDS is a proof that one exists, and a fit it MISSES proves nothing.
    Read a "no" as "this search did not find one", never as "none exists".

    TRAYS ARE RECTANGLES. Until 2026-09-19 this took one `side` and only
    square trays were ever asked about, which is why the corner - 120 x 110 -
    was written off as "not a proof of impossible" and left there.
    """
    for bits in range(1 << len(parts)):
        lo = [p for i, p in enumerate(parts) if bits >> i & 1]
        up = [p for i, p in enumerate(parts) if not bits >> i & 1]
        if not lo or not up:
            continue
        h = max(p[2] for p in lo) + max(p[2] for p in up)
        if h > height:
            continue
        ok = True
        for group in (lo, up):
            placed = False
            for key in _ORDERS:
                if pack_into(sorted([(l, w) for l, w, _ in group], key=key),
                             width, deep):
                    placed = True
                    break
            if not placed:
                ok = False
                break
        if ok:
            return h, len(lo), len(up)
    return None


def shelf_pack(items, w_limit, h_limit):
    """Lay parts out in rows on the plate. Returns rows and the depth used."""
    rows, row, row_w, row_d, depth = [], [], 0.0, 0.0, 0.0
    for name, l, w in items:
        if row and row_w + l + CLEAR > w_limit:
            rows.append((row, row_d))
            depth += row_d + CLEAR
            row, row_w, row_d = [], 0.0, 0.0
        row.append((name, l, w))
        row_w += l + (CLEAR if row_w else 0.0)
        row_d = max(row_d, w)
    if row:
        rows.append((row, row_d))
        depth += row_d
    return rows, depth


_DECK1 = None


def deck1():
    """deck1-packing.py, loaded once.

    Lazy because importing it RUNS it, and this study is imported by others.
    It lived inside main() until 2026-09-20, when hosts() came out to module
    level and needed it there.
    """
    global _DECK1
    if _DECK1 is None:
        spec = importlib.util.spec_from_file_location(
            "deck1_packing", paths.study("deck1-packing.py"))
        _DECK1 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_DECK1)
    return _DECK1


def reserved():
    """The room the model reserves round the driver (ADR-0033), as boxes the
    searches keep clear of as they do a part. It holds nothing, but a tray
    standing in it would stand in the cables' way.

    The column's cables: params.column_cable_room(), the boxes the layout
    build's payload.cable_room() draws. Each motor's lead: its tube round
    params.motor_lead_route(), cut into pieces no longer than its radius,
    each boxed with the radius round it, so a sloping run is not boxed
    whole. Only a box that reaches the block's band of Z is kept."""
    d1 = deck1()
    name = "the column's cables' reserved room"
    out = [d1.Item(name, x0, x1, y0, y1, z0, z1, 0.0)
           for x0, x1, y0, y1, z0, z1 in P.column_cable_room()]
    r = P.LEAD_ROOM_D / 2
    for sy, side in ((1, "left"), (-1, "right")):
        name = "the %s motor's lead's reserved room" % side
        for line in P.motor_lead_route(sy):
            for a, b in zip(line, line[1:]):
                n = max(1, int(math.ceil(math.dist(a, b) / r)))
                for i in range(n):
                    p = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
                    q = [a[k] + (b[k] - a[k]) * (i + 1) / n for k in range(3)]
                    out.append(d1.Item(
                        name, min(p[0], q[0]) - r, max(p[0], q[0]) + r,
                        min(p[1], q[1]) - r, max(p[1], q[1]) + r,
                        min(p[2], q[2]) - r, max(p[2], q[2]) + r, 0.0))
    return [o for o in out if o.z1 > BOX_Z0 and o.z0 < BOX_Z1]


def neighbours():
    """Everything on deck 1 that is not the power block itself, and the
    room reserved round the driver."""
    d1 = deck1()
    return [i for i in d1.KEEP + d1.MOVED + d1.FIXED
            if i.name != "power block"] + reserved()


def change(d, more, less, what):
    """A signed difference in words: '7 mm more width', 'no more depth'."""
    if abs(d) < 0.5:
        return "no more %s" % what
    return "%.0f mm %s %s" % (abs(d), more if d > 0 else less, what)


def hosts(others, w, d, gap, in_x=False):
    """Every 1 mm position on deck 1 for a w x d tray, one per station.

    The corner search lets boxes TOUCH their neighbours - it only asks
    overlaps(). This asks for `gap` to every neighbour in all three axes, and
    for the same gap to the deck edge that search already keeps.

    WITH in_x IT ASKS FOR THE GAP IN X TOO, by testing a box inflated on every
    side. clearance() samples the deck's half-width across the box's X span
    and compares it to the box's widest Y, so it cannot see how close the
    box's WEST FACE comes to a wheel well, where the deck steps in to WELL_Y
    in one millimetre.

    Its stations start at WEST_X.

    Module level rather than a closure inside main() since 2026-09-20, so
    branch-protection.py can ask it about a DEEPER tray instead of writing a
    second copy of the same search.
    """
    d1 = deck1()
    found = []
    for x0 in range(int(math.floor(WEST_X)), 200):
        for y0 in range(60, 170):
            p = d1.Item("power block", float(x0), float(x0 + w),
                        float(y0), float(y0 + d), BOX_Z0, BOX_Z1,
                        RESERVED_KG)
            probe = p
            if in_x:
                probe = d1.Item("probe", p.x0 - gap, p.x1 + gap,
                                p.y0 - gap, p.y1 + gap, BOX_Z0, BOX_Z1,
                                RESERVED_KG)
            if probe.clearance() < (0.0 if in_x else gap):
                continue
            if all(max(o.x0 - p.x1, p.x0 - o.x1, o.y0 - p.y1,
                       p.y0 - o.y1, o.z0 - p.z1, p.z0 - o.z1) >= gap
                   for o in others):
                found.append(p)
                break
    return found


def corner():
    """The largest clash-free box on the block's corner, as (mm2, box).

    Maximises AREA on a 5 mm grid, keeping 3 mm to the deck edge; boxes may
    touch their neighbours. Module level so branch-protection.py reads the
    corner's width here instead of typing it.
    """
    d1 = deck1()
    others = neighbours()
    best = None
    for x0 in range(int(math.floor(WEST_X)), 200, 5):
        for x1 in range(int(x0) + 60, 300, 5):
            for y0 in range(90, 130, 5):
                for y1 in range(int(y0) + 60, 250, 5):
                    prop = d1.Item("power block", float(x0), float(x1),
                                   float(y0), float(y1), BOX_Z0, BOX_Z1,
                                   RESERVED_KG)
                    if prop.clearance() < 3.0:
                        continue
                    if any(prop.overlaps(o) for o in others):
                        continue
                    a = (x1 - x0) * (y1 - y0)
                    if best is None or a > best[0]:
                        best = (a, prop)
    return best


def main():
    bx, by, bz = BOX_X1 - BOX_X0, BOX_Y1 - BOX_Y0, BOX_Z1 - BOX_Z0
    print("WHAT THE BLOCK HAS TO CARRY")
    print("-" * 72)
    print("  pack %dS: %.1f V nominal, %.1f V full, %.1f V at the LiFePO4 knee"
          % (PACK_S, V_NOM, V_FULL, V_MIN))
    pin1, rpm1, eff1 = motor_pin(CONT_NM)
    w_cont = MOTOR_N * pin1
    hotel = sum(w for _, w, _, _ in HOTEL_W)
    print("  drive, continuous  %2d x %.1f N.m off the filed 24 V curve:"
          % (MOTOR_N, CONT_NM))
    print("    %.1f W in per motor at %.0f%% and %.0f RPM = %.0f W for two"
          % (pin1, eff1, rpm1, w_cont))
    print("    (an assumed %.0f%% would have said %.0f W - %.0f%% low, and above"
          % (80.0, drive_watts(CONT_NM, CONT_RPM) / 0.80,
             100 * (1 - drive_watts(CONT_NM, CONT_RPM) / 0.80 / w_cont)))
    print("     the %.1f%% this motor reaches at its very best point)" % 69.5)
    print("")
    print("  drive, peak        !! %.0f N.m at %.0f RPM IS NOT ON THAT CURVE."
          % (PEAK_NM, PEAK_RPM))
    print("    at %.0f V the motor makes %.0f RPM at %.1f N.m, and its most"
          % (CURVE_V, 56.7, 18.71))
    print("    mechanical output ANYWHERE is %.0f W at %.1f N.m / %.0f RPM."
          % (144.05, 13.50, 101.9))
    print("    %.0f N.m x %.0f RPM would be %.0f W out of a motor that has"
          % (PEAK_NM, PEAK_RPM, drive_watts(PEAK_NM, PEAK_RPM) / MOTOR_N))
    print("    never been measured above %.0f. So the peak the first version" % 144.05)
    print("    of this study derived was a torque x speed product, not an")
    print("    operating point, and it is WITHDRAWN.")
    w_peak = MOTOR_N * CURVE_24V[-1][3]
    print("    the curve's own worst input is %.0f W per motor - at %.1f N.m"
          % (CURVE_24V[-1][3], CURVE_24V[-1][0]))
    print("    and %.1f RPM, which is the END of the test, not a stall,"
          % CURVE_24V[-1][1])
    print("    %.0f W for two. That is the honest envelope - and the" % w_peak)
    print("    DRIVER's own limit is FILED after all: %.0f A per channel"
          % V.DRV_RATED_A)
    print("    continuous, %.0f A for %.1f s. But that is MOTOR-SIDE current"
          % (V.DRV_PEAK_A, V.DRV_OVLD_S))
    print("    and this row is PACK-SIDE watts, so it does not cap it here.")
    print("  everything else:")
    for name, w, inside, why in HOTEL_W:
        print("    %-30s %5.1f W   %-3s %s"
          % (name, w, "in" if inside else "out", why))
    print("    %-30s %5.1f W" % ("total", hotel))
    print("")
    print("  %-22s %7s %7s   at the knee, the worst case"
          % ("", "at %.1f V" % V_NOM, "at %.1f V" % V_MIN))
    for lbl, w in (("continuous", w_cont + hotel), ("peak", w_peak + hotel)):
        print("  %-22s %6.1f A %6.1f A" % (lbl, w / V_NOM, w / V_MIN))
    i_peak = (w_peak + hotel) / V_MIN
    print("")
    print("  ! that peak row is NOT a verified ceiling. It is the last row of")
    print("    a 24 V test, at %.1f RPM rather than a true stall, divided by a"
          % CURVE_24V[-1][1])
    print("    %.0f V pack the test never ran at. Treat it as an order of" % V_MIN)
    print("    magnitude, not a rating.")
    print("  -> %.0f A. The usual %.0f A 8S board no longer has margin over"
          % (i_peak, 60.0))
    print("     that - the first version of this study said %.0f A and called"
          % 52.8)
    print("     %.0f A comfortable." % 60.0)
    print("  !! AND THAT WHOLE SIZING IS AGAINST A DEMAND THE PACK CANNOT")
    print("     MEET. This study said %.0f A was the next size up and %.0f"
          % (100.0, 40.0))
    print("     was out, which sized the BMS against what the DRIVE would")
    print("     like. The cell listing caps the pack at %.0f to %.0f A, so a"
          % (V.CELL_C_DISCHARGE[0] * V.CELL_AH_LISTED,
             V.CELL_C_DISCHARGE[1] * V.CELL_AH_LISTED))
    print("     %.0f A board is sized for current that cannot physically"
          % 100.0)
    print("     arrive, and %.0f A is only 'out' if the pack is allowed to"
          % 40.0)
    print("     exceed its own rating. A BMS belongs against what the PACK")
    print("     can deliver, not what the drive can ask for - and if the")
    print("     driver is capped to hold %.0f A, %.0f A has margin."
          % (V.CELL_C_DISCHARGE[0] * V.CELL_AH_LISTED, 40.0))
    print("     Sizing it is still the owner's; the BASIS is what changed.")
    print("  !! but this is the most the motor was ever measured drawing, at")
    print("     the end of a torque sweep, and a real peak is brief - and the")
    print("     driver will not hold it. The V4 manual's 2.1 Electrical Index")
    print("     gives %.0f A per channel continuous and %.0f A for %.1f s"
          % (V.DRV_RATED_A, V.DRV_PEAK_A, V.DRV_OVLD_S))
    print("     before an Overload fault, so the drive branch is peak-limited")
    print("     AND time-limited. Turning that into a PACK-side amp needs the")
    print("     motor's Kt - which the drawing DOES carry; see below.")
    print("     Regen is still not modelled at all - though 2.1's %.0f V"
          % V.DRV_OV_TRIP)
    print("     overvoltage trip against a %.1f V full pack is a great deal"
          % V_FULL)
    print("     of headroom - and the BMS has to survive it either way.")
    print("")
    print("  !! AND THE WORST CASE SITS ON THE DRIVER'S MINIMUM INPUT.")
    print("     Every 'at %.1f V' figure above is the LiFePO4 knee. 2.1 puts"
          % V_MIN)
    print("     the driver's minimum input at %.0f V - the same number - with"
          % V.DRV_VIN_MIN)
    print("     its undervoltage trip %.0f V lower. So the worst case this"
          % (V.DRV_VIN_MIN - V.DRV_UV_TRIP))
    print("     study computes is the last volt the driver is rated for, and")
    print("     nothing in this repo says the pack may not go below it.")

    r_lo, r_hi = (m * PACK_S / 1000.0 for m in V.CELL_DCIR_MOHM)
    # the curve row nearest the motor's OWN rated peak, not the sweep's end
    on_rating = min(CURVE_24V, key=lambda r: abs(r[0] - PEAK_NM))
    w_near = MOTOR_N * on_rating[3] + hotel
    print("")
    print("  !! AND THE CELLS' OWN RESISTANCE STRADDLES THAT MINIMUM.")
    print("     The 32140 listing gives %.1f-%.1f mohm a cell, so %.1f-%.1f"
          % (V.CELL_DCIR_MOHM[0], V.CELL_DCIR_MOHM[1],
             r_lo * 1000, r_hi * 1000))
    print("     mohm for the string. THE REPO NEVER SAYS WHETHER ITS %.1f V"
          % V_MIN)
    print("     IS OPEN-CIRCUIT OR UNDER LOAD, and that gap is now:")
    for amps in (w_cont + hotel, w_near, w_peak + hotel):
        a = amps / V_MIN
        print("       at %5.1f A   sag %.2f to %.2f V"
              % (a, a * r_lo, a * r_hi))
    print("     Read as open-circuit, the terminal under load is BELOW the")
    print("     driver's %.0f V minimum in every one of those rows. Read as"
          % V.DRV_VIN_MIN)
    print("     loaded, the cells are still above 2.5 V and the pack has")
    print("     usable charge left. Those are different robots, and the")
    print("     difference is which number the BMS cuts off on.")

    lo_c, hi_c = V.CELL_C_DISCHARGE
    pack_lo, pack_hi = lo_c * V.CELL_AH_LISTED, hi_c * V.CELL_AH_LISTED
    print("")
    print("  !! AND THE PACK CANNOT GIVE THE PEAK. 8S1P, so one string")
    print("     carries all of it: %.0fC to %.0fC is %.0f to %.0f A"
          % (lo_c, hi_c, pack_lo, pack_hi))
    print("     continuous, against %.1f A at the motor's rated peak and"
          % (w_near / V_MIN))
    print("     %.1f A at the curve's end. Both are over even the optimistic"
          % i_peak)
    print("     %.0f A, and the listing states NO pulse rating at all."
          % pack_hi)
    print("     The pack is the tightest thing in this chain - tighter than")
    print("     the driver, tighter than the motor. branch-protection.py")
    print("     says what that does to the fuse; the fix is not a fuse, and")
    print("     pack-architecture.py prices the ones that are.")

    kt = V.MOTOR_KT_NM_PER_A
    row = CURVE_24V[-1]
    near = on_rating
    print("")
    print("  !! AND THE MOTOR BINDS BEFORE THE DRIVER DOES.")
    print("     The drawing's back-EMF constant is %.3f V/RPM, so Kt is"
          % V.MOTOR_KE_V_PER_RPM)
    print("     %.3f N.m/A. The driver's %.0f A rated is then %.2f N.m per"
          % (kt, V.DRV_RATED_A, V.DRV_RATED_A * kt))
    print("     wheel - MORE than the motor's own %.0f N.m peak, which needs"
          % PEAK_NM)
    print("     only %.2f A. Neither driver current is the binding limit."
          % (PEAK_NM / kt))
    drawn = PEAK_NM / V.MOTOR_PEAK_A
    print("     THAT Kt IS A WORKING FIGURE: the motor's torque per amp of")
    print("     driver current is UNMEASURED (vendor_specs.py). At the")
    print("     drawing's own %.0f A for %.0f N.m, %.1f N.m/A, the driver's %.0f A"
          % (V.MOTOR_PEAK_A, PEAK_NM, drawn, V.DRV_RATED_A))
    print("     is %.2f N.m, under the motor's peak, and the driver binds"
          % (V.DRV_RATED_A * drawn))
    print("     first; caster-stability.py carries the range.")
    print("     AND THE ROW THE ENVELOPE COMES FROM IS OFF THE MOTOR'S")
    print("     RATING. %.2f N.m is %.0f%% above the drawing's %.0f N.m peak,"
          % (row[0], 100 * (row[0] / PEAK_NM - 1), PEAK_NM))
    print("     needing %.2f A. The nearest row that is ON the rating is"
          % (row[0] / kt))
    print("     %.2f N.m, and two motors plus hotel there draw %.1f A at"
          % (near[0], w_near / V_NOM))
    print("     %.1f V and %.1f A at %.1f V - against the %.1f A above."
          % (V_NOM, w_near / V_MIN, V_MIN, i_peak))
    print("     THIS IS NOT A NEW RECOMMENDATION. Sizing the BMS is the")
    print("     owner's, and Kt carries the vendor's own +/-%.0f%%, which"
          % (100 * V.MOTOR_KE_TOL))
    print("     nothing here propagates. It is reported because the number")
    print("     the %.1f A rests on is a test point the motor is not rated"
          % i_peak)
    print("     for, and until today nothing said so.")

    print("")
    print("DOES A BLOCK LIKE THAT FIT THE RESERVED BOX?")
    print("-" * 72)
    print("  reserved  X %.0f..%.0f  Y %.0f..%.0f  Z %.0f..%.0f  = %.0f x %.0f "
          "x %.0f mm" % (BOX_X0, BOX_X1, BOX_Y0, BOX_Y1, BOX_Z0, BOX_Z1,
                         bx, by, bz))
    print("")
    print("  %-34s %-18s %7s" % ("part", "L x W x H", "kg"))
    total_kg, tallest = 0.0, 0.0
    flat = []
    for name, l, w, h, kg, why in PARTS:
        total_kg += kg
        if l:
            flat.append((name, l, w))
            tallest = max(tallest, h)
            print("  %-34s %3.0f x %3.0f x %3.0f %7.3f" % (name, l, w, h, kg))
        else:
            print("  %-34s %-18s %7.3f" % (name, "no footprint", kg))
    print("  %-34s %-18s %7.3f   reserved %.3f, %+.3f"
          % ("total", "", total_kg, RESERVED_KG, total_kg - RESERVED_KG))

    plan_need = sum(l * w for _, l, w in flat)
    plan_have = bx * by
    print("")
    print("  plan area wanted %.0f mm2 against %.0f mm2 of box floor - %.2fx."
          % (plan_need, plan_have, plan_need / plan_have))
    rows, depth = shelf_pack(flat, bx, by)
    print("  one layer, laid out in rows across the %.0f mm width:" % bx)
    for row, d in rows:
        print("    %-58s %3.0f deep" % (", ".join(n for n, _, _ in row), d))
    print("  needs %.0f mm of depth against %.0f. It does NOT fit flat."
          % (depth, by))

    print("")
    print("  two layers, splitting on height - the box is %.0f mm tall:" % bz)
    short = sorted([p for p in PARTS if p[1] and p[3] <= 25.0],
                   key=lambda p: -p[1] * p[2])
    tall = [p for p in PARTS if p[1] and p[3] > 25.0]
    lower = [(n, l, w) for n, l, w, h, kg, why in short[0::2]] +             [(n, l, w) for n, l, w, h, kg, why in tall]
    upper = [(n, l, w) for n, l, w, h, kg, why in short[1::2]]
    fits = True
    for lbl, group in (("lower", lower), ("upper", upper)):
        r, d = shelf_pack(group, bx, by)
        h = max((p[3] for p in PARTS if p[0] in [g[0] for g in group]),
                default=0.0)
        print("    %-6s %-46s %3.0f deep, %2.0f tall"
              % (lbl, ", ".join(n for n, _, _ in group)[:46], d, h))
        if d > by:
            fits = False
    stack = max((p[3] for p in PARTS if p[1] and p[3] > 25.0), default=0.0)         + max((p[3] for p in PARTS if p[1] and p[3] <= 25.0), default=0.0)
    print("  stacked height %.0f mm against %.0f available." % (stack, bz))
    print("  -> %s, in the RESERVED box" % ("two layers fit the depth" if fits
                                           else "even two layers do not fit"))
    print("     (rows only, no rotation - a proper search follows below)")

    # The corner search runs here, well above where its answer is printed,
    # because three sentences in between describe the corner. They used to be
    # typed - a 125 mm tray, 20 mm of missing depth - and they were right when
    # the corner was 125 square. The skirt's foot flange shrank it on
    # 2026-09-18 and the sentences did not move.
    d1 = deck1()
    others = neighbours()
    a, prop = corner()
    corner_side = min(prop.x1 - prop.x0, prop.y1 - prop.y0)

    print("")
    print("  WHAT SQUARE TRAY DOES TAKE IT, IN TWO LAYERS")
    foot = [(l, w, h) for _, l, w, h, _, _ in PARTS if l]
    works = []
    for side in (by, bx, 125.0, 145.0):
        r = two_layer_fit(foot, side, side, bz)
        if r:
            works.append(side)
        print("    %3.0f x %3.0f x %.0f  %s"
              % (side, side, bz,
                 "%.0f mm stacked, %d + %d parts" % r if r
                 else "this search found none - not a proof of none"))
    smallest = min(works) if works else None

    # THE CORNER IS NOT A SQUARE, and until 2026-09-19 nothing asked it as
    # anything else. The search above maximises AREA on a 5 mm grid; the
    # packing wants a WIDTH and a DEPTH, which is a different question with a
    # different answer.
    corner_w, corner_d = prop.x1 - prop.x0, prop.y1 - prop.y0
    corner_fit = two_layer_fit(foot, corner_w, corner_d, bz)
    need_d = None
    for trial in range(int(by), int(corner_d) + 61):
        if two_layer_fit(foot, corner_w, float(trial), bz):
            need_d = float(trial)
            break

    places = hosts(others, corner_w, need_d, 3.0) if need_d else []
    strict = (hosts(others, corner_w, need_d, 3.0, in_x=True)
              if need_d else [])
    home = places[0] if places else None
    print("  ! an earlier version of this study projected a %.0f%% area"
          % 55.0)
    print("    utilisation and concluded the deck corner was 25% short. That")
    print("    was the utilisation figure doing all the work, and the")
    print("    projection is withdrawn either way.")
    if corner_fit:
        print("    the eight bare rectangles DO fit the corner box, %.0f x %.0f,"
              % (corner_w, corner_d))
        print("    in two layers.")
    else:
        print("    !! and since the skirt's foot flange the largest-area")
        print("       corner box, %.0f x %.0f, does not take them either."
              % (corner_w, corner_d))

    print("")
    print("  BUT A TRAY IS A RECTANGLE, AND AREA IS THE WRONG THING TO MAXIMISE")
    if need_d:
        print("    at the corner's %.0f mm width the shallowest tray this"
              % corner_w)
        print("    search finds, from the reserved depth up, is %.0f mm deep:"
              % need_d)
        print("    %.0f mm stacked, %d + %d parts."
              % two_layer_fit(foot, corner_w, need_d, bz))
        if need_d > corner_d:
            print("    the largest-AREA box is %.0f deep, so it misses by %.0f mm"
                  % (corner_d, need_d - corner_d))
            print("    - and a %.0f x %.0f box has MORE area than the %.0f x %.0f"
                  % (corner_w, need_d, corner_w, corner_d))
            print("      one the area search returned, which a 5 mm grid could")
            print("      not see.")
        else:
            print("    the largest-AREA box is %.0f deep, %.0f mm more than that."
                  % (corner_d, corner_d - need_d))
    if home:
        print("    AND THE DECK HAS A PLACE FOR IT, at X %.0f..%.0f Y %.0f..%.0f,"
              % (home.x0, home.x1, home.y0, home.y1))
        print("    keeping 3 mm to the deck edge AND 3 mm to every neighbour,")
        print("    which the corner search above does not ask for at all.")
        print("    reserved today is %.0f x %.0f at X %.0f..%.0f: the tray"
              % (bx, by, BOX_X0, BOX_X1))
        print("    wants %s and %s, shifted %.0f mm in X."
              % (change(corner_w - bx, "more", "less", "width"),
                 change(need_d - by, "more", "less", "depth"),
                 BOX_X0 - home.x0))
        print("")
        if len(places) == 1:
            print("    !! IT IS ONE POSITION, NOT A MARGIN. 1 X station takes")
            print("       it, and the west face lands %.0f mm from %s"
                  % (home.x0 - WEST_X, WEST_NAME))
        else:
            print("    %d X stations take it, so it has room to move. The first"
                  % len(places))
            print("       lands %.0f mm from %s" % (home.x0 - WEST_X, WEST_NAME))
        if WEST_X == WELL_FRONT:
            print("       at X %.0f, where the deck steps from Y %.0f to Y %.0f."
                  % (d1.bp.WELL_X1,
                     d1.deck_half_width(d1.bp.WELL_X1 + 1.0,
                                        d1.bp.FOOT_INSET),
                     d1.bp.WELL_Y))
        else:
            print("       at X %.0f, the searches' west bound; the wheel wells"
                  % WEST_X)
            print("       are behind the drive axle, their front end at X %.0f,"
                  % WELL_FRONT)
            print("       so the deck runs on at full width west of it.")
        print("       Ask for the same 3 mm in X too and %s."
              % ("nothing on this frontier fits" if not strict
                 else "%d station(s) still do" % len(strict)))
        if len(places) == 1:
            print("       So the shape is right and the margin is not.")
    elif need_d:
        print("    but no 1 mm position on the deck takes a %.0f x %.0f tray"
              % (corner_w, need_d))
        print("    with 3 mm to everything, so this does not settle it.")

    print("")
    print("  !! but a packing is not a wiring layout: no bend radius, no")
    print("     connector overhang, no service access, and no separation")
    print("     between the pack's %.0f V and the 5 V side. The stacked height"
          % V_FULL)
    print("     is also exactly the %.0f mm the box gives it over its tray."
          % bz)
    print("     This is a geometry result, not a feasible build.")

    print("")
    print("SO WHERE DOES IT GO?")
    print("-" * 72)
    if home:
        print("  two layers in a %.0f x %.0f x %.0f tray at X %.0f..%.0f"
              % (corner_w, need_d, bz, home.x0, home.x1))
        print("  Y %.0f..%.0f. The reserved %.0f x %.0f wants %s and"
              % (home.y0, home.y1, bx, by,
                 change(corner_w - bx, "more", "less", "width")))
        print("  %s, and the deck has somewhere to put that."
              % change(need_d - by, "more", "less", "depth"))
        if len(places) == 1:
            print("  !! but only one station does, %.0f mm off %s, so"
                  % (home.x0 - WEST_X, WEST_NAME))
            print("     this says the corner is not hopeless - it does NOT say")
            print("     the block has been placed. Nothing here is decided.")
        else:
            print("  %d stations take it with 3 mm to everything: a margin, but"
                  % len(places))
            print("  it does NOT say the block has been placed. Nothing here is")
            print("  decided.")
    else:
        print("  two layers, and a tray about %.0f mm square. The reserved box"
              % smallest)
        print("  is %.0f x %.0f, so the %.0f mm depth is what has to grow."
              % (bx, by, by))
    print("")
    print("  the largest clash-free box on that corner of the deck, keeping")
    print("  3 mm to the edge, is X %.0f..%.0f Y %.0f..%.0f = %.0f x %.0f."
          % (prop.x0, prop.x1, prop.y0, prop.y1,
             prop.x1 - prop.x0, prop.y1 - prop.y0))
    print("    %.0f mm2, and two layers in it: %s"
          % (a, "%.0f mm stacked, %d + %d parts" % corner_fit
             if corner_fit else "NO - this is what the flange cost"))
    print("    reserved today is %.0f x %.0f = %.0f mm2, %.0f mm2 less"
          % (bx, by, bx * by, a - bx * by))
    print("")
    print("  what bounds it on three sides:")
    if WEST_X == WELL_FRONT:
        print("    west   the WHEEL WELL - past X %.0f the deck only reaches Y %.0f"
              % (d1.bp.WELL_X1, P.WELL_Y))
    else:
        print("    west   the searches' bound, %s at X %.0f;"
              % (WEST_NAME, WEST_X))
        print("           the wheel wells are behind the drive axle, from X %.0f,"
              % WELL_FRONT)
        print("           so this side is not boxed in by the deck any more")
    # Only the ToF ring ever stood east of the corner; it was typed here
    # until 2026-09-23 and went stale when the ring lost its corner sensors.
    east = [o for o in others if o.name.startswith("ToF_")
            and o.x0 >= prop.x1 and o.y0 < prop.y1 and o.y1 > prop.y0]
    print("    east   %s" % ("".join("%s at X %.0f..%.0f, Y %.0f..%.0f, and "
                                  % (o.name, o.x0, o.x1, o.y0, o.y1)
                                  for o in east)
                          + "the deck edge, where the front arc turns in"))
    # The driver stood south of the corner until ADR-0033 turned it across
    # the robot; whatever stands there now is found, not typed.
    south = max((o for o in others if o.y1 <= prop.y0
                 and o.x0 < prop.x1 and o.x1 > prop.x0
                 and o.z0 < prop.z1 and o.z1 > prop.z0),
                key=lambda o: (o.y1, min(o.x1, prop.x1) - max(o.x0, prop.x0)))
    print("    south  %s, out to Y %.0f at X %.0f..%.0f, Z %.0f..%.0f"
          % (south.name, south.y1, south.x0, south.x1, south.z0, south.z1))
    print("  -> so the block is NOT one flat tray - that much stands.")
    if home and len(places) == 1:
        print("     It is two levels in %.0f x %.0f, and the deck has one"
              % (corner_w, need_d))
        print("     station for it with 3 mm to the edge and to every")
        print("     neighbour. What has to change is the reserved box's")
        print("     SHAPE, not the deck - but a single station %.0f mm off"
              % (home.x0 - WEST_X))
        print("     %s is a fit, not a margin." % WEST_NAME)
    elif home:
        print("     It is two levels in %.0f x %.0f, and the deck has %d"
              % (corner_w, need_d, len(places)))
        print("     stations for it with 3 mm to the edge and to every")
        print("     neighbour, now its tray stands above the skirt's foot")
        print("     flange. What has to change is the reserved box's shape,")
        print("     not the deck.")
    elif corner_fit:
        print("     It is two levels in the corner box as it stands.")
    else:
        print("     The corner does not take it in any proportion this search")
        print("     has tried, so something else has to move.")

    print("")
    print("WHAT IS STILL NOT ANYWHERE")
    print("-" * 72)
    inside_hotel, driver_loss = skirt_heat()
    heat = inside_hotel + driver_loss
    for line in (
            "the charge port and its inlet - no position, no mass, no current",
            "the main switch and an e-stop, which belong on the skirt, not here",
            "regen: the pack has to absorb braking energy or the driver has to "
            "dump it, and neither a brake resistor nor a limit is modelled",
            "thermal: of %.0f W drawn continuously, about %.0f W becomes heat "
            "INSIDE the skirt - %.0f W of hotel load that is actually in "
            "there plus %.0f W of driver loss at an ASSUMED %.0f%%. The motors "
            "hang outside, and the display, LiDAR and depth camera are on the "
            "mast; an earlier version of this study counted all of them and "
            "said %.0f W. ADR-0004 has just put an aluminium deck under it. "
            "skirt-thermal.py turns this into a temperature; there is still "
            "no vent and no fan."
            % (w_cont + hotel, heat, inside_hotel, driver_loss,
               100 * DRIVER_EFF,
               hotel + drive_watts(CONT_NM, CONT_RPM) * (1 / 0.80 - 1)),
            "per-branch fusing, earth bonding to that aluminium deck, and "
            "whether a live terminal can reach it"):
        first = True
        for chunk in _wrap(line, 68):
            print("  %s %s" % ("-" if first else " ", chunk))
            first = False

if __name__ == "__main__":
    main()
