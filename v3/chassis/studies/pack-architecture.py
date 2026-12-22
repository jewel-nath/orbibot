"""The pack cannot supply the drive's peak. What do the alternatives cost?

Run:  python chassis/studies/pack-architecture.py   (plain python - no FreeCAD)

branch-protection.py and power-block.py both reached the same wall on
2026-09-21: the owner's 32140 listing gives 2C-3C continuous, which on an
8S1P string is 30 to 45 A, and the drive's peak is 50.1 A at the motor's own
rated torque and 60.6 A at the end of the filed curve. The pack is the
tightest thing in the chain - tighter than the driver, tighter than the motor.
Three ways out were named and none was priced: bring the peak down, go 2P, or
change the cell. This prices them.

GEOMETRY IS CHECKED BEFORE ELECTRICITY, because it is the harder constraint
and it eliminates candidates outright. From deck 1's top to where the skirt
closes is all the height there is, and the deck's usable width is
battery-packing.py's, imported rather than re-derived.

WATTS ARE THE BUS-INDEPENDENT QUANTITY. A different pack voltage does not
change what the wheels need, it changes the current that delivers it. So every
demand here is taken in watts from power-block.py's filed curve and divided by
each candidate's own voltage.

NOTHING IS CHOSEN. No pack, no cell, no current limit, no BMS.
"""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P
import vendor_specs as V


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pb = _study("power-block")
bp = _study("battery-packing")
dc = _study("drive-check")

# The deck 1 band anything standing on the deck has to live in.
DECK_TOP = P.SKIRT_Z0             # the deck's top face
SKIRT_TOP = P.SKIRT_Z1            # 250, where the skirt closes
HEADROOM = SKIRT_TOP - DECK_TOP

# The cell, from battery-packing.py's MEASURED geometry and vendor_specs.py's
# LISTED electricals. The two sources are deliberately separate: the sizes
# were measured on v2's own cells and the currents come off a retailer page.
CELL_D, CELL_L = bp.CELL_D, bp.CELL_L
CELL_PITCH, CELL_KG = bp.CELL_PITCH, bp.CELL_KG
TRAY_T = bp.TRAY_T

# Every pack is measured HELD, the way params.py holds the one the model
# carries (ADR-0026): the tray's fit and lip beside the cells, and a pad at
# its minimum under a 6061 bar over them. The bars' posts stand outside the
# lips, and where a bigger pack's posts would go is not drawn, so they are
# reported against the room left rather than counted.
LIP_SIDE = P.PACK_FIT + P.PACK_LIP_T
BAR_OVER = P.HOLD_PAD_MIN + P.HOLD_T
_POST_R = P.SLEEVE_OD_OVER_D * P.ISO_METRIC[P.HOLD_M]["d"] / 2
POST_OUT = P.PACK_POST_Y + _POST_R - P.PACK_W / 2 - LIP_SIDE    # a side

# Candidate series counts. 8S is today. 12S is the top of what the driver's
# filed 20-48 V input allows: 12 x 3.65 = 43.8 V full, inside 48 with room,
# where 14S would be 51.1 V and out. 10S is the step between.
SERIES_CANDIDATES = (8, 10, 12)
PARALLEL_CANDIDATES = (1, 2)


def arrangements(cells):
    """Every (across, layers) that could hold this many cells, tidiest first.

    Cells lie on their sides with axes along X, so `across` sets the pack's Y
    width and `layers` its height - the same convention battery-packing.py
    uses for the 8S case, and option A there is (4, 2).
    """
    out = []
    for layers in range(1, cells + 1):
        if cells % layers:
            continue
        out.append((cells // layers, layers))
    return sorted(out, key=lambda al: abs(al[0] - 2 * al[1]))


def fits(across, layers, x_rear=P.PACK_X_REAR):
    """(fits, width, height, top_z, clear) for one arrangement on deck 1,
    held: lips beside the cells, a pad and a bar over them."""
    width = across * CELL_PITCH + 2 * LIP_SIDE
    height = TRAY_T + layers * CELL_D + BAR_OVER
    x_front = x_rear + CELL_L
    clear = 2 * min(bp.deck_half_width(x, bp.FOOT_INSET) for x in
                    (x_rear, x_front, (x_rear + x_front) / 2))
    top_z = DECK_TOP + height
    return (width <= clear and top_z <= SKIRT_TOP,
            width, height, top_z, clear)


def best_arrangement(cells):
    """The tidiest arrangement of this many cells that fits, or None."""
    for across, layers in arrangements(cells):
        ok, width, height, top_z, clear = fits(across, layers)
        if ok:
            return dict(across=across, layers=layers, width=width,
                        height=height, top_z=top_z, clear=clear)
    return None


def pack_cg_z(cells, layers):
    """Centroid of a pack of this shape, by battery-packing.py's own rule."""
    cells_z = DECK_TOP + TRAY_T + layers * CELL_D / 2.0
    rest_kg = cells * CELL_KG + bp.BUSBAR_KG + bp.WIRING_KG
    return ((bp.TRAY_KG * (DECK_TOP + TRAY_T / 2.0) + rest_kg * cells_z)
            / (bp.TRAY_KG + rest_kg))


def pack_kg(cells):
    return cells * CELL_KG + bp.BUSBAR_KG + bp.TRAY_KG + bp.WIRING_KG


def demand_w():
    """The three operating points, in WATTS at the bus. Bus-independent."""
    hotel = sum(w for _n, w, _i, _w in pb.HOTEL_W)
    on_rating = min(pb.CURVE_24V, key=lambda r: abs(r[0] - pb.PEAK_NM))
    return (("continuous, 6.0 N.m",
             pb.MOTOR_N * pb.motor_pin(pb.CONT_NM)[0] + hotel),
            ("at the motor's rated 18 N.m peak",
             pb.MOTOR_N * on_rating[3] + hotel),
            ("at the curve's end, 22.76 N.m",
             pb.MOTOR_N * pb.CURVE_24V[-1][3] + hotel))


def electrics(series, parallel):
    """Everything voltage- and current-wise about one candidate."""
    v_nom = series * bp.CELL_V
    v_full = series * V.CELL_V_CHARGE_MAX
    v_knee = series * 2.5
    ah = parallel * V.CELL_AH_LISTED
    # Series adds resistance, parallel divides it.
    r_lo, r_hi = (series * m / parallel / 1000.0 for m in V.CELL_DCIR_MOHM)
    amps = tuple(c * ah for c in V.CELL_C_DISCHARGE)
    return dict(series=series, parallel=parallel, cells=series * parallel,
                v_nom=v_nom, v_full=v_full, v_knee=v_knee, ah=ah,
                wh=ah * v_nom, r_lo=r_lo, r_hi=r_hi,
                a_lo=amps[0], a_hi=amps[1])


def driver_window(e):
    """Does the pack stay inside the driver's filed 20-48 V input?"""
    notes = []
    if e["v_full"] > V.DRV_VIN_MAX:
        notes.append("FULL %.1f V IS OVER THE DRIVER'S %.0f V MAX"
                     % (e["v_full"], V.DRV_VIN_MAX))
    if e["v_knee"] < V.DRV_VIN_MIN:
        notes.append("knee %.1f V is under the %.0f V minimum"
                     % (e["v_knee"], V.DRV_VIN_MIN))
    elif e["v_knee"] == V.DRV_VIN_MIN:
        notes.append("knee sits EXACTLY on the %.0f V minimum"
                     % V.DRV_VIN_MIN)
    return notes


def capped_torque(pack_amps, volts):
    """Wheel torque per motor if the pack may give only this much.

    Works backwards through the filed curve: the watts the pack can deliver,
    less the hotel, split between two motors, then read as a torque off the
    curve's own Pin column. Returns (N.m, phase amps) or None if even the
    curve's first row is already over.
    """
    hotel = sum(w for _n, w, _i, _w in pb.HOTEL_W)
    per_motor = (pack_amps * volts - hotel) / pb.MOTOR_N
    if per_motor <= pb.CURVE_24V[0][3]:
        return None
    prev = pb.CURVE_24V[0]
    for row in pb.CURVE_24V[1:]:
        if row[3] >= per_motor:
            span = row[3] - prev[3]
            f = (per_motor - prev[3]) / span if span else 0.0
            nm = prev[0] + f * (row[0] - prev[0])
            return nm, nm / V.MOTOR_KT_NM_PER_A
        prev = row
    return pb.CURVE_24V[-1][0], pb.CURVE_24V[-1][0] / V.MOTOR_KT_NM_PER_A


def main():
    print("")
    print("=" * 72)
    print("  THE PACK IS THE TIGHTEST THING. WHAT DO THE WAYS OUT COST?")
    print("=" * 72)
    print("  cell sizes MEASURED (battery-packing.py); cell currents from a")
    print("  retailer LISTING (vendor_specs.py), which is weaker evidence and")
    print("  gives ranges rather than numbers. Every C figure below is a band.")
    misfits = [(s, p) for s in SERIES_CANDIDATES for p in PARALLEL_CANDIDATES
               if best_arrangement(s * p) is None]
    print("  deck 1 runs Z %.0f to %.0f under the lid - %.0f mm of headroom."
          % (DECK_TOP, SKIRT_TOP, HEADROOM))
    print("  Geometry goes first because it eliminates outright: %d of the %d"
          % (len(misfits), len(SERIES_CANDIDATES) * len(PARALLEL_CANDIDATES)))
    print("  candidates below %s not fit, and the rest are priced."
          % ("does" if len(misfits) == 1 else "do"))

    print("")
    print("-" * 72)
    print("  WHAT THE DRIVE ASKS FOR, IN WATTS")
    print("-" * 72)
    print("  Watts do not care what the pack voltage is. These are")
    print("  power-block.py's, off the filed 24 V curve.")
    print("")
    for label, w in demand_w():
        print("    %-34s %7.1f W" % (label, w))

    print("")
    print("-" * 72)
    print("  GEOMETRY FIRST, BECAUSE IT ELIMINATES")
    print("-" * 72)
    print("  cells lie on their sides, axes along X: `across` sets the pack's")
    print("  width in Y, `layers` its height. The model carries %d across x %d"
          % (round(P.PACK_W / CELL_PITCH),
             round((P.PACK_H - TRAY_T) / CELL_D)))
    print("  layers, and every pack is measured HELD, as params.py holds")
    print("  that one: its tray's fit and lip add %.1f mm each side, and a"
          % LIP_SIDE)
    print("  pad and a bar %.0f mm on top." % BAR_OVER)
    print("")
    print("    %-9s %6s %-14s %8s %8s %9s  %s"
          % ("config", "cells", "arrangement", "width", "height", "top Z",
             ""))
    survivors = []
    for s in SERIES_CANDIDATES:
        for p in PARALLEL_CANDIDATES:
            cells = s * p
            best = best_arrangement(cells)
            name = "%dS%dP" % (s, p)
            if best is None:
                tried = arrangements(cells)[:3]
                why = []
                for across, layers in tried:
                    _ok, wdt, hgt, top, clear = fits(across, layers)
                    if wdt > clear:
                        why.append("%dx%d too wide (%.1f > %.1f)"
                                   % (across, layers, wdt, clear))
                    else:
                        why.append("%dx%d too tall (top Z %.0f > %.0f)"
                                   % (across, layers, top, SKIRT_TOP))
                print("    %-9s %6d %-14s %8s %8s %9s  DOES NOT FIT"
                      % (name, cells, "-", "-", "-", "-"))
                for line in why:
                    print("    %-9s %s" % ("", line))
                continue
            print("    %-9s %6d %-14s %6.1f mm %6.1f mm %8.1f  fits; spare"
                  " %.0f across, %.0f up"
                  % (name, cells, "%d across x %d" % (best["across"],
                                                      best["layers"]),
                     best["width"], best["height"], best["top_z"],
                     best["clear"] - best["width"],
                     SKIRT_TOP - best["top_z"]))
            survivors.append((s, p, best))

    print("")
    # The verdict is computed: this said "2P IS GEOMETRICALLY IMPOSSIBLE"
    # under its own table after the wheel wells moved and 2P fitted.
    two = [(s, best) for s, p, best in survivors if p == 2]
    lost = ["%dS" % s for s in SERIES_CANDIDATES
            if s not in [s_ for s_, _b in two]]
    if not two:
        print("  !! 2P IS GEOMETRICALLY IMPOSSIBLE ON DECK 1, at every")
        print("     series count. Doubling the cells doubles either the")
        print("     height or the width, and there is no room in either:")
        print("     %.0f mm of headroom holds %d layers of %.0f mm cell over"
              % (HEADROOM, int((HEADROOM - TRAY_T - BAR_OVER) // CELL_D),
                 CELL_D))
        print("     a %.0f mm tray and under the bars, and the deck is not"
              % TRAY_T)
        print("     wide enough to lay them out flat instead. So more cells")
        print("     in parallel, one of the three ways out, is out.")
    else:
        print("  -> 2P FITS DECK 1 AT %s%s."
              % (" AND ".join("%dS" % s for s, _b in two),
                 ", NOT AT %s" % " OR ".join(lost) if lost else ""))
        for s, best in two:
            print("     %dS2P: %.1f mm across held, against %.1f of deck; its"
                  % (s, best["width"], best["clear"]))
            print("     bars top out at Z %.0f, under the lid's %.0f."
                  % (best["top_z"], SKIRT_TOP))
        side = min(best["clear"] - best["width"] for _s, best in two) / 2.0
        print("     That leaves %.1f mm a side for the bars' posts, which"
              % side)
        print("     stand %.1f mm past the lip on the pack the model carries."
              % POST_OUT)
        if side < POST_OUT - 0.5:
            print("  !! SO A 2P PACK'S POSTS CANNOT STAND WHERE THAT ONE'S")
            print("     DO: its hold-down has to be re-drawn, and is not.")
        elif side < POST_OUT + 0.5:
            print("  !! EXACTLY THE ROOM THEY TAKE, WITH NOTHING TO SPARE:")
            print("     a 2P pack's posts would sit at the edge of the deck's")
            print("     clear width, and its hold-down is not drawn.")
        else:
            print("     so they have room.")
        print("     More cells in parallel stays one of the three ways out.")

    print("")
    print("-" * 72)
    print("  WHAT SURVIVES, ELECTRICALLY")
    print("-" * 72)
    for s, p, best in survivors:
        e = electrics(s, p)
        name = "%dS%dP" % (s, p)
        print("")
        print("  %s - %d cells, %d across x %d layers"
              % (name, e["cells"], best["across"], best["layers"]))
        print("    %-24s %.1f V nominal, %.1f full, %.1f at the knee"
              % ("voltage", e["v_nom"], e["v_full"], e["v_knee"]))
        print("    %-24s %.1f Ah, %.0f Wh" % ("capacity", e["ah"], e["wh"]))
        print("    %-24s %.1f to %.1f A continuous (%.0fC-%.0fC)"
              % ("the pack can give", e["a_lo"], e["a_hi"],
                 V.CELL_C_DISCHARGE[0], V.CELL_C_DISCHARGE[1]))
        print("    %-24s %.1f to %.1f mohm"
              % ("string resistance", e["r_lo"] * 1000, e["r_hi"] * 1000))
        for note in driver_window(e):
            print("    !! %s" % note)
        print("    what the drive draws, at the knee - the worst case:")
        worst_ok = True
        for label, w in demand_w():
            a = w / e["v_knee"]
            verdict = "ok" if a <= e["a_lo"] else (
                "over %.0fC" % V.CELL_C_DISCHARGE[0] if a <= e["a_hi"]
                else "OVER BOTH")
            if a > e["a_lo"]:
                worst_ok = False
            print("      %-32s %6.1f A   %s" % (label, a, verdict))
        peak_w = demand_w()[1][1]
        a = peak_w / e["v_knee"]
        print("    sag at %.1f A            %.2f to %.2f V -> %.2f to %.2f V"
              % (a, a * e["r_lo"], a * e["r_hi"],
                 e["v_knee"] - a * e["r_hi"], e["v_knee"] - a * e["r_lo"]))
        print("    %-24s %.1f to %.1f %% of the bus, and %+.1f V clear of"
              % ("which is", 100 * a * e["r_lo"] / e["v_knee"],
                 100 * a * e["r_hi"] / e["v_knee"],
                 e["v_knee"] - a * e["r_hi"] - V.DRV_VIN_MIN))
        print("    %-24s the driver's %.0f V minimum"
              % ("", V.DRV_VIN_MIN))
        kg = pack_kg(e["cells"])
        cg = pack_cg_z(e["cells"], best["layers"])
        mass, robot_cg = bp.cg_after(kg, cg)
        print("    %-24s %.2f kg, centroid Z %.1f" % ("pack", kg, cg))
        print("    %-24s %.2f kg, CG Z %.1f mm (today %.2f / %.1f)"
              % ("robot becomes", mass, robot_cg, P.ROBOT_KG, P.CG_MM))
        print("    %-24s %s" % ("verdict",
              "clears the conservative band" if worst_ok
              else "does NOT clear %.0fC at every point"
                   % V.CELL_C_DISCHARGE[0]))

    print("")
    print("-" * 72)
    print("  THE THIRD WAY OUT: BRING THE PEAK DOWN")
    print("-" * 72)
    print("  The driver's rated current is a REGISTER, not a fixed property.")
    print("  CANopen 2014h and RS485 2063h set it anywhere in 0 to %.1f A, so"
          % V.DRV_RATED_A)
    print("  the drive branch can be capped at source. This is the only one")
    print("  of the three that costs no parts and no space.")
    print("")
    print("    %-10s %10s %12s %14s %12s"
          % ("config", "pack 2C", "torque cap", "phase current", "of 18 N.m"))
    for s, p, _best in survivors:
        e = electrics(s, p)
        got = capped_torque(e["a_lo"], e["v_knee"])
        if got is None:
            print("    %-10s %8.1f A   %s" % ("%dS%dP" % (s, p), e["a_lo"],
                                              "below the curve's first row"))
            continue
        nm, amps = got
        print("    %-10s %8.1f A %10.2f N.m %11.2f A %10.0f %%"
              % ("%dS%dP" % (s, p), e["a_lo"], nm, amps,
                 100.0 * nm / pb.PEAK_NM))
    print("  each phase current is the torque cap over the working %.3f N.m/A."
          % V.MOTOR_KT_NM_PER_A)
    print("  The motor's torque per amp of driver current is UNMEASURED")
    print("  (vendor_specs.py), so the driver setting that gives each cap is")
    print("  too; the torque caps are the filed curve's and do not move.")
    print("")
    print("")
    sags = {}
    for s, p, _best in survivors:
        e = electrics(s, p)
        a = demand_w()[1][1] / e["v_knee"]
        sags.setdefault(p, set()).add("%.2f-%.2f V" % (a * e["r_lo"],
                                                       a * e["r_hi"]))
    per_p = ", ".join("%s at %dP" % (min(v), p)
                      for p, v in sorted(sags.items()))
    if all(len(v) == 1 for v in sags.values()):
        print("  !! THE SAG IN VOLTS IS THE SAME AT EVERY SERIES COUNT -")
        print("     %s - because the watts are fixed:" % per_p)
        print("     current falls as voltage rises and the string")
        print("     resistance rises in step, so I x R does not move; only")
        print("     the string count does. What changes is what it is a")
        print("     fraction OF, and how far the knee sits above the driver's")
        print("     %.0f V floor." % V.DRV_VIN_MIN)
    else:
        print("  !! THE SAG IN VOLTS MOVES WITH THE SERIES COUNT here: %s."
              % "; ".join("%dP %s" % (p, ", ".join(sorted(v)))
                          for p, v in sorted(sags.items())))
    print("")
    print("  Read that as what each pack could sustain INDEFINITELY inside")
    print("  the conservative 2C. What the robot actually NEEDS is")
    print("  drive-check.py's, and as of 2026-09-21 it computes all three:")
    print("")
    need = (("cruise + accelerate, flat",
             dc.straight_force(2) * P.TYRE_D / 2000.0),
            ("a %.0f deg ramp at cruise" % dc.BRIEF_RAMP_DEG,
             dc.ramp_torque(dc.BRIEF_RAMP_DEG)),
            ("a SQUARE %.0f mm step, worst share" % P.STEP_MM,
             dc.step_torque(P.STEP_MM, dc.STEP_SHARE[1])))
    print("    %-34s %10s %12s %12s"
          % ("what the robot needs", "N.m", "8S1P cap", "12S1P cap"))
    caps = {}
    for s_, p_, _b in survivors:
        e = electrics(s_, p_)
        got = capped_torque(e["a_lo"], e["v_knee"])
        caps["%dS%dP" % (s_, p_)] = got[0] if got else 0.0
    for label, nm in need:
        print("    %-34s %10.2f %11.1fx %11.1fx"
              % (label, nm, caps["8S1P"] / nm, caps["12S1P"] / nm))
    worst_label, worst = max(need, key=lambda n: n[1])
    spare = 100 * (caps["8S1P"] / worst - 1)
    print("")
    if spare >= 0:
        print("  !! SO THE 8S1P CAP IS ENOUGH. %.2f N.m covers the worst of"
              % caps["8S1P"])
        print("     those - %s, at %.2f N.m - with %.0f %%"
              % (worst_label, worst, spare))
        print("     to spare, and brief.md calls the real obstacle a RAMP,")
        print("     which costs %.2f and leaves %.1f times."
              % (need[1][1], caps["8S1P"] / need[1][1]))
        print("     ON THIS EVIDENCE 12S IS NOT NEEDED TO MAKE THE PACK WORK.")
    else:
        print("  !! THE 8S1P CAP IS NOT ENOUGH. %.2f N.m is %.0f %% short of"
              % (caps["8S1P"], -spare))
        print("     the worst of those - %s, at %.2f N.m."
              % (worst_label, worst))
    e8 = electrics(8, 1)
    loaded = e8["v_knee"] - demand_w()[1][1] / e8["v_knee"] * e8["r_hi"]
    if loaded < V.DRV_VIN_MIN:
        print("     What 12S still buys is the %.0f V floor - 8S1P's loaded"
              % V.DRV_VIN_MIN)
        print("     terminal at the knee sits %.1f V under it - a separate"
              % (V.DRV_VIN_MIN - loaded))
        print("     argument from torque, and ADR-0006 answered it with")
        print("     the BMS cutoff, at least %.1f V a cell in decisions.py,"
              % D.BMS_CUTOFF_MIN_V_CELL)
        print("     rather than with the series count.")
    if spare >= 0 and worst_label == need[2][0]:
        print("  !! AND THE MARGIN IS SMALLEST WHERE THE MODEL IS WEAKEST.")
        print("     The %.2f N.m step assumes the moment to START the climb:"
              % worst)
        print("     no impact from arriving at speed and no tyre deformation,")
        print("     on a load share that is statically indeterminate, and")
        print("     %.0f %% is all that holds it. The ramp reading leaves %.1f"
              % (spare, caps["8S1P"] / need[1][1]))
        print("     times, and nothing here says which to design to.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  this chooses nothing: the series count, the single string and")
    print("  the driver cap are ADR-0006's, and no pack, cell or BMS is")
    print("  selected. The C rating is a RETAILER LISTING's range and no")
    print("  datasheet is filed, so every current here inherits that.")
    print("  The 2C-3C band is CONTINUOUS - the listing states no pulse")
    print("  rating, so no brief excursion is licensed by anything here.")
    print("  Geometry is deck 1 only, at the pack's adopted station. A pack")
    print("  that does not fit there might fit somewhere this does not look,")
    print("  and moving it is a CG and a packing question both.")
    print("  A higher series count is NOT free: more cells, more balancing,")
    print("  a different BMS, a different charger, and BOTH DC-DC CONVERTERS")
    print("  - power-block.py models them as 24-to-19 and 24-to-5, and a")
    print("  %.1f V full pack is outside that input. All of it lands in the"
          % (12 * V.CELL_V_CHARGE_MAX))
    print("  power block, whose depth to spare branch-protection.py prints.")
    b8, b12 = best_arrangement(8), best_arrangement(12)
    if b8 and b12:
        print("  12S1P's four more cells want %.0f mm more width on the same"
              % (b12["width"] - b8["width"]))
        print("  deck, which the table above finds, %.0f mm still to spare."
              % (b12["clear"] - b12["width"]))
    print("  Motor efficiency is NOT claimed to improve with bus voltage.")
    print("  The filed 36 V and 48 V curves do read higher, but they are load")
    print("  sweeps at their own speeds; the motors here are sized at the")
    print("  brief's %.1f m/s, and phase current is set by torque through Kt"
          % P.TARGET_MS)
    print("  either way.")
    print("=" * 72)


if __name__ == "__main__":
    main()
