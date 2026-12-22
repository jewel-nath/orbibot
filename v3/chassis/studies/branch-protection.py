"""No fuse is modelled now. The BOM asks for four. What do they cost?

Run:  python chassis/studies/branch-protection.py   (plain python - no FreeCAD)

power-block.md has carried "per-branch fusing is still in no document" since it
was written, and deck-bonding.py named it again on 2026-09-20 as the thing its
own conclusion needs. components.md carries "BMS + compatible charger + branch
fuses" as a single TBD line whose rating was said to be blocked on the
ZLAC8015D's output current limit. On 2026-09-20 that limit was FOUND, in the
V4 manual's own 2.1 Electrical Index - see chassis/vendor_specs.py. It does
not unblock the rating, because it is MOTOR-side and a fuse is PACK-side, but
it does bound how long an overload can last, and that is a fuse input.

THE RATING WAS BLOCKED, AND FOR THE DRIVE BRANCH IT NO LONGER IS - see the
redraw note below. A fuse sits between two numbers: the branch's real peak,
which it must pass indefinitely, and the conductor's limit, below which it
must open. This works out which of those two numbers exists for each branch,
derives the one requirement that was ALWAYS fully determined - the interrupt
rating - and then asks what branch fuses cost the power block, which is a
packing question and this repo's own.

REDRAWN 2026-09-22, AFTER ADR-0006. Three owner decisions landed and two of
them are this study's inputs: the driver's rated current is CAPPED, and the
pack's main fuse mounts ON the battery terminal instead of in the block.

What that changed here, and it is more than a number:

  THE DRIVE BRANCH CAN NOW BE RATED. This study's headline was "not one of
  them can be rated", because a fuse sits between the branch's real peak and
  the conductor's limit and the drive branch had neither. The cap SETS the
  peak. It is a configured number rather than a measured one, but it is the
  first upper bound this branch has ever had.

  THE MAIN FUSE IS NO LONGER A PACKING COST HERE. It left power-block.py's
  PARTS the same day. What it did NOT do is free the corner: the tray was
  still 120 x 114 x 70 mm at exactly one station. Removing 70 x 30 x 25 mm
  took the flat layout from 285 to 251 mm and the stack from 3+5 parts to
  3+4, and changed no verdict. Worth stating plainly, because the decision
  was expected to buy more than it did.

  AND THE CAP ALONE DOES NOT BOUND THE TRANSIENT. 2012h allows 200 % of
  rated for 3.0 s by default, and a fuse is chosen off a time-current curve
  whose knee is that 3 s overload. ADR-0031 sets the most a channel peaks
  at - 2012h at 124 % and 2015h at 12.9 A - and ADR-0033 sets each
  channel's peak at or below that, from the weighed CG and the torque per
  amp the bench measures. A fuse is priced at the most, which the filed
  curve can price. It is a setting until a locked-wheel bench test confirms
  the driver clamps there, and until then the hardware's 30 A is the bound
  that stands.

WHAT THIS IS. Currents from power-block.py's filed motor curve and its hotel
list, the fault current from deck-bonding.py, the cap and the peak from
decisions.py, conductors from first principles, and the packing from
power-block.py's own search. It chooses no fuse, no rating, no position and
no conductor.
"""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import vendor_specs as V


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Both are imported rather than retyped. This study exists because the block's
# packing and the pack's fault current had never been asked in one place.
pb = _study("power-block")
db = _study("deck-bonding")
# Which of the pack's ways out fit deck 1 is pack-architecture.py's geometry.
pa = _study("pack-architecture")
# The motor's torque per amp of driver current is unmeasured; its range is
# caster-stability.py's.
cs = _study("caster-stability")

# Copper at room temperature. A textbook property, not a project decision.
RHO_CU = 1.68e-8                  # ohm.m

# ASSUMED. A converter of this class is 88-93 %; the branch current on the pack
# side scales inversely with it, so it is named rather than buried.
DCDC_EFF = 0.90

# Which rail each hotel load sits on. power-block.py models exactly two
# converters - 24 to 19 V and 24 to 5 V - so the bus has four branches and no
# more. The PC's rail is stated by its own supply; the rest is ASSUMED, and
# the split only moves current between two branches, never the total.
RAIL = {
    "mini PC, SER5 Pro": "19 V",
    "7 in display": "5 V",
    "LiDAR A1M8": "5 V",
    "D435 depth camera": "5 V",
    "ToF ring, cliff pair, ESP32": "5 V",
    "driver logic and fans": "24 V",
}

# A run long enough to reach the far corner of the deck and back. ASSUMED;
# nothing in the model routes a cable.
RUN_M = 1.0

# Cross-sections a person actually buys, in mm2. Not a selection.
SECTIONS = (1.5, 2.5, 4.0, 6.0, 10.0)

# ASSUMED typical parts, the way power-block.py's PARTS are: a four-way blade
# fuse block against four separate inline holders. Neither is ordered.
#
# !! AND ON 2026-09-21 THE BLADE FAMILY STOPPED QUALIFYING. An ATO/ATC blade
# fuse interrupts 1000 A and this pack's dead short is up to 1197 - see
# fuse-families.py, which asks which families can actually break it. These two
# entries are kept because the PACKING question they answer is unchanged: a
# MIDI/AMI holder is 52 x 28 x 25 mm against the inline blade holder's
# 50 x 22 x 20, so the depth these cost is the right order either way. What
# they are NOT any more is a part that could be fitted.
BLOCK_4WAY = ("4-way blade fuse block", 75.0, 55.0, 30.0, 0.070)
INLINE_ONE = ("inline blade holder", 50.0, 22.0, 20.0, 0.030)

# The pack MAIN fuse, as power-block.py's PARTS carried it until 2026-09-22,
# when ADR-0006 moved it onto the battery terminal. Kept here so this study
# can print the BEFORE beside the AFTER and own that record itself - the same
# move deck-bonding.py makes with its fault current. A figure a document
# quotes as history has to be a figure some script still prints, or
# check-figure-drift.py is right to call it stale.
MAIN_FUSE_WAS = ("the pack main, before it moved", 70.0, 30.0, 25.0, 0.080)


def branches():
    """Every branch off the pack bus, as (name, watts, what bounds its peak)."""
    drive = pb.MOTOR_N * pb.motor_pin(pb.CONT_NM)[0]
    out = [("drive, %d x motor via the driver" % pb.MOTOR_N, drive,
            "the driver as set: at most %.1f A/ch motor-side, %.1f s"
            % (peak_phase_a(), V.DRV_OVLD_S))]
    for rail in ("19 V", "5 V"):
        watts = sum(w for n, w, _, _ in pb.HOTEL_W if RAIL[n] == rail)
        out.append(("DC-DC 24 to %s rail" % rail, watts / DCDC_EFF,
                    "the converter's rating, which is not specified"))
    watts = sum(w for n, w, _, _ in pb.HOTEL_W if RAIL[n] == "24 V")
    out.append(("driver logic and fans", watts, "assumed, and small"))
    return out


def amps(watts):
    """Branch current at the LiFePO4 knee, the worst case for current."""
    return watts / pb.V_MIN


def drive_envelope_amps():
    """The drive branch at power-block.py's envelope, its expression not mine.

    That study takes the LAST row of the filed curve - the most input power
    anywhere on it, at 10.2 RPM - and divides by the knee. It labels the
    result "not a verified ceiling" and so does this.

    Until ADR-0006 this WAS the drive branch's peak, for want of any other.
    It is kept because it is still what the hardware can ask for if nobody
    writes the register, and because the cap should be read against it.
    """
    return pb.MOTOR_N * pb.CURVE_24V[-1][3] / pb.V_MIN


def pack_amps_at(phase_a, with_hotel, volts=None, kt=V.MOTOR_KT_NM_PER_A):
    """Current when each motor is held to `phase_a` of phase current.

    Through the filed curve, not by scaling: torque is phase x Kt, the curve
    gives that torque's input WATTS per motor, and watts over volts is amps.

    with_hotel picks WHICH current, and the two are not interchangeable:
      False  the DRIVE BRANCH alone - what a fuse on that branch carries.
      True   the whole BUS - what the pack supplies and the BMS sees.
    Mixing them is an easy error and was made once in this very redraw: the
    branch figure was compared against drive_envelope_amps(), which excludes
    the hotel, and the ratio printed was meaningless.

    Scaling linearly from a known point is a different error and was also
    made once - ADR-0006's first draft read 37.6 A for the 10.4 A cap that
    way. The curve's efficiency falls as torque rises. Returns None above
    the curve, which is the filed data running out, not a failure.
    """
    volts = pb.V_MIN if volts is None else volts
    nm = phase_a * kt
    if nm > pb.CURVE_24V[-1][0]:
        return None
    watts = pb.MOTOR_N * pb.motor_pin(nm)[0]
    if with_hotel:
        watts += sum(w for _n, w, _i, _w in pb.HOTEL_W)
    return watts / volts


def drive_peak_amps():
    """The DRIVE BRANCH's peak: the cap, now that there is one.

    ADR-0006 set the driver's rated output current (2014h) to
    decisions.DRV_CAP_A. That is what the branch can draw continuously, so
    it is what a fuse on it must pass indefinitely - the first upper bound
    this branch has ever had. Excludes the hotel, because the hotel is not
    on this branch; drive_envelope_amps() excludes it too, so the two are
    comparable.
    """
    got = pack_amps_at(D.DRV_CAP_A, with_hotel=False)
    return drive_envelope_amps() if got is None else got


def bus_peak_amps():
    """Everything the PACK supplies at the cap: drive branch plus hotel.

    This is the figure to compare against the cell's C rating and to size a
    BMS from, because the pack carries the hotel whether or not the drive
    branch's fuse does.
    """
    got = pack_amps_at(D.DRV_CAP_A, with_hotel=True)
    return drive_envelope_amps() + amps(
        sum(w for _n, w, _i, _w in pb.HOTEL_W)) if got is None else got


def peak_phase_a():
    """The most each channel's peak phase current is set to (ADR-0031).

    The cap is on RATED current, and 2012h lets a channel past it for
    DRV_OVLD_S seconds. No filed document says whether 2012h multiplies the
    configured rating or the hardware's, so 2015h is set to clamp it either
    way and the peak is the lower of the two. ADR-0033 sets it lower if the
    weighed CG asks, at the measured torque per amp; a fuse takes the most.
    """
    return min(D.DRV_CAP_A * D.DRV_OVLD_PC_SET / 100.0, D.DRV_PEAK_A_SET)


def overload_amps():
    """The set peak, as (phase A, N.m, pack A or None).

    A SETTING until the locked-wheel bench test confirms the driver clamps
    there. pack A is the whole bus, and comes back None when the filed curve
    cannot reach the torque - the data running out, not a figure.
    """
    phase = peak_phase_a()
    return (phase, phase * V.MOTOR_KT_NM_PER_A,
            pack_amps_at(phase, with_hotel=True))


def _span(lo, hi):
    """'94' when the two ends agree, '94 to 100' when they do not."""
    if round(lo) == round(hi):
        return "%.0f" % lo
    return "%.0f to %.0f" % (lo, hi)


def drop(section_mm2, current):
    """Volts lost in a round trip of that section at that current."""
    ohms = RHO_CU * (2 * RUN_M) / (section_mm2 * 1e-6)
    return ohms * current


def fuse_count():
    """How many fuses the bus needs, against how many the block models."""
    modelled = len([p for p in pb.PARTS if "fuse" in p[0]])
    return len(branches()), modelled


def last_depth_that_lands(others, width, start):
    """The deepest tray of that width with anywhere on deck 1 to stand.

    Asked as a sweep rather than two spot checks, because the interesting
    number is not whether the fused block fits - it is how much depth the
    unfused one has spare.
    """
    last = None
    for d in range(int(start), int(start) + 60):
        if pb.hosts(others, width, float(d), 3.0):
            last = float(d)
        else:
            break
    return last


def tray_width():
    """The corner's width, from power-block.py's own corner search."""
    _area, box = pb.corner()
    return box.x1 - box.x0


def block_fits(extra, width):
    """Does the power block still fit its corner with `extra` parts added?

    The shallowest tray `width` wide that this search finds, from the
    largest part's short side up - no shallower tray holds that part either
    way round - to 80 mm past the reserved depth. power-block.py's own
    search, not a second copy of it: a fit it FINDS is a proof, a fit it
    MISSES proves nothing, so a shallower tray may still exist.
    """
    foot = [(l, w, h) for _, l, w, h, _, _ in pb.PARTS if l]
    foot += [(l, w, h) for _, l, w, h, _ in extra]
    bz = pb.BOX_Z1 - pb.BOX_Z0
    by = pb.BOX_Y1 - pb.BOX_Y0
    floor = max(min(l, w) for l, w, _h in foot)
    best = None
    for trial in range(int(floor), int(by) + 81):
        if pb.two_layer_fit(foot, width, float(trial), bz):
            best = float(trial)
            break
    return best


def main():
    need, modelled = fuse_count()
    print("")
    print("=" * 72)
    print("  %s MODELLED. THE BOM ASKS FOR %d BRANCH FUSES."
          % ("NO FUSE IS" if not modelled else "ONE FUSE IS" if modelled == 1
             else "%d FUSES ARE" % modelled, need))
    print("=" * 72)
    lo, hi = db.fault_amps()
    print("  the pack          %dS LiFePO4, %.1f V full, %.1f V knee, %.1f Ah"
          % (pb.PACK_S, pb.V_FULL, pb.V_MIN, pb.PACK_AH))
    print("  a dead short      %.0f to %.0f A   (deck-bonding.py)" % (lo, hi))
    print("")

    print("  THE BRANCHES OFF THE PACK BUS, at the knee where current is worst")
    print("    %-34s %7s %7s" % ("", "W", "A"))
    total = 0.0
    for name, watts, _bound in branches():
        total += watts
        print("    %-34s %7.0f %7.1f" % (name[:34], watts, amps(watts)))
    print("    %-34s %7.0f %7.1f" % ("all of it", total, amps(total)))
    hotel = sum(w for _, w, _, _ in pb.HOTEL_W)
    bus = pb.MOTOR_N * pb.motor_pin(pb.CONT_NM)[0] + hotel
    print("    power-block.py prints %.1f A for the same robot. The"
          % amps(bus))
    print("    difference is the converters' own loss, %.0f W at an ASSUMED"
          % (total - bus))
    print("    %.0f %%: that study counts a hotel watt at the load, and a"
          % (DCDC_EFF * 100.0))
    print("    fuse on the pack side sees it through the converter.")
    print("")
    print("    WHAT BOUNDS EACH PEAK - the number a fuse must pass:")
    for name, _w, bound in branches():
        print("      %-32s %s" % (name[:32], bound))

    print("")
    print("-" * 72)
    print("  THE ONE REQUIREMENT THAT IS FULLY DETERMINED TODAY")
    print("-" * 72)
    print("  EVERY fuse on this pack must INTERRUPT %.0f TO %.0f A." % (lo, hi))
    print("  That is not the rating, it is the breaking capacity: what the")
    print("  fuse must be able to clear without arcing over. It follows from")
    print("  the pack and the loop alone, so no missing datasheet blocks it,")
    print("  and it applies to the smallest branch as much as to the drive.")
    print("  A fuse that opens at 5 A still has the whole pack behind it.")

    print("")
    print("-" * 72)
    print("  THE DRIVE BRANCH CAN NOW BE RATED. THE OTHER THREE CANNOT.")
    print("-" * 72)
    print("  A fuse sits between two numbers: the branch's real peak, which")
    print("  it must pass indefinitely, and the conductor's limit, below")
    print("  which it must open.")
    print("")
    print("  !! UNTIL 2026-09-22 NEITHER EXISTED FOR ANY BRANCH, and this")
    print("     section said so. ADR-0006 capped the driver's rated output")
    print("     current at %.1f A per channel (2014h), and a cap IS a peak."
          % D.DRV_CAP_A)
    print("     The drive branch's fuse must pass %.1f A on the pack side:"
          % drive_peak_amps())
    print("       %.1f A phase x %.4f N.m/A = %.2f N.m per motor,"
          % (D.DRV_CAP_A, V.MOTOR_KT_NM_PER_A,
             D.DRV_CAP_A * V.MOTOR_KT_NM_PER_A))
    print("       read through the filed curve's own Pin column for two")
    print("       motors, over the %.1f V knee. The %.1f W of hotel is not"
          % (pb.V_MIN, sum(w for _n, w, _i, _w in pb.HOTEL_W)))
    print("       on this branch.")
    print("     It is a CONFIGURED number, not a measured one. What it is")
    print("     not is absent, which is what it was.")
    print("")
    print("  AGAINST WHAT IT REPLACED: power-block.py's envelope is %.1f A,"
          % drive_envelope_amps())
    print("  the last row of a 24 V test at 10.2 RPM divided by a 20 V pack")
    print("  it never ran at - an order of magnitude, that study says, not a")
    print("  rating. The cap is %.0f %% of it."
          % (100.0 * drive_peak_amps() / drive_envelope_amps()))
    print("")
    ov_phase, ov_nm, ov_pack = overload_amps()
    print("  !! THE CAP ALONE DOES NOT BOUND THE TRANSIENT, AND A FUSE IS")
    print("     CHOSEN OFF A TRANSIENT. 2012h is an overload FACTOR, %.0f %%"
          % V.DRV_OVLD_PC)
    print("     of rated for %.1f s by default, and vendor_specs.py notes"
          % V.DRV_OVLD_S)
    print("     DRV_RATED_A x DRV_OVLD_PC is DRV_PEAK_A exactly - the")
    print("     overload is designed in, not a fault.")
    print("  -> ADR-0031 SETS THE MOST A CHANNEL PEAKS AT: 2012h at %.0f %%"
          % D.DRV_OVLD_PC_SET)
    print("     of the %.1f A rating and 2015h, the maximum current, at %.1f A."
          % (D.DRV_CAP_A, D.DRV_PEAK_A_SET))
    print("     No filed document says whether 2012h multiplies the")
    print("     configured rating or the hardware's %.0f A, where %.0f %% is"
          % (V.DRV_RATED_A, D.DRV_OVLD_PC_SET))
    print("     %.1f A, so 2015h clamps it either way. ADR-0033 sets each"
          % (V.DRV_RATED_A * D.DRV_OVLD_PC_SET / 100.0))
    print("     channel's peak at or below that, from the weighed CG and the")
    print("     torque per amp the bench measures; a fuse is priced at the")
    print("     most. At %.1f A a channel gives %.2f N.m"
          % (ov_phase, ov_nm))
    print("     per motor at the working Kt and %.2f at Kt +%.0f %% - the"
          % (ov_nm * (1.0 + V.MOTOR_KE_TOL), 100.0 * V.MOTOR_KE_TOL))
    print("     motor's rated %.0f N.m peak; that Kt is UNMEASURED, below."
          % pb.PEAK_NM)
    if ov_pack is None:
        print("     THE FILED CURVE STOPS AT %.2f N.m AND CANNOT PRICE IT."
              % pb.CURVE_24V[-1][0])
    else:
        print("     THE FILED CURVE PRICES IT: %.1f A on the pack side for the"
              % ov_pack)
        print("     whole bus at the %.1f V knee, %.1f A of it the drive"
              % (pb.V_MIN, pack_amps_at(ov_phase, with_hotel=False)))
        print("     branch, for up to %.1f s." % V.DRV_OVLD_S)
    print("     It is a SETTING, not a measurement. Nothing is written to a")
    print("     driver yet, and the locked-wheel bench test in")
    print("     docs/validation-plan.md confirms the driver clamps there.")
    hw_nm = V.DRV_PEAK_A * V.MOTOR_KT_NM_PER_A
    hw_pack = pack_amps_at(V.DRV_PEAK_A, with_hotel=True)
    print("     Until it does, the bound that stands is the hardware's %.0f A"
          % V.DRV_PEAK_A)
    if hw_pack is None:
        print("     per channel for %.1f s, %.2f N.m per motor - past the filed"
              % (V.DRV_OVLD_S, hw_nm))
        print("     curve's %.2f N.m, so nothing filed prices it."
              % pb.CURVE_24V[-1][0])
    else:
        print("     per channel for %.1f s, %.2f N.m per motor, %.1f A on the"
              % (V.DRV_OVLD_S, hw_nm, hw_pack))
        print("     pack side.")
    print("")
    # The build reserves the supply's wires at the left channel's end only.
    up_cap = pack_amps_at(D.DRV_CAP_A, with_hotel=False, kt=cs.KT_UPPER)
    print("  THE DRIVER'S SUPPLY PLUG. The build takes the driver's supply at")
    print("  its left channel's end alone (params.driver_end_rooms(),")
    print("  ASSUMED). The manual gives a DC and a GND place at each end, 3.1.1")
    print("  and 3.1.2, and both quick-start guides, 2.1, say either end may")
    print("  supply the driver, or both together. Fed at one end, its one DC")
    print("  and one GND place carry the whole drive branch, both channels:")
    print("       at the cap, continuously                %5.1f A"
          % drive_peak_amps())
    print("       at the set peak, for up to %.1f s        %5.1f A"
          % (V.DRV_OVLD_S, pack_amps_at(ov_phase, with_hotel=False)))
    print("       at the cap, at the upper %.3f N.m/A    %s"
          % (cs.KT_UPPER, "past the filed curve" if up_cap is None
             else "%5.1f A" % up_cap))
    print("     the first two at the working Kt. NO FILED DOCUMENT RATES THE")
    print("     PLUG OR ITS PLACES: neither the manual nor the drawing gives a")
    print("     terminal's current. It is unknown, a question for the")
    print("     supplier; fed at both ends, each end carries about half,")
    print("     shared by its wires' resistance.")
    print("")
    print("  THE OTHER THREE BRANCHES ARE UNCHANGED AND STILL UNRATEABLE.")
    print("  Neither converter has a specified rating, and no conductor is")
    print("  chosen anywhere in this repo, so both ends are missing there.")
    print("")
    print("  ON THE MOTOR-SIDE / PACK-SIDE CONFUSION, which this study had")
    print("  to work through before any of the above: 2.1 gives %.0f A per"
          % V.DRV_RATED_A)
    print("  channel continuous and")
    print("  %.0f A for %.1f s, but that is MOTOR-side phase current and a"
          % (V.DRV_PEAK_A, V.DRV_OVLD_S))
    print("  fuse sits PACK-side. Converting needs the motor's Kt - %.3f"
          % V.MOTOR_KT_NM_PER_A)
    print("  N.m/A, found the same day on the motor's own drawing. It turns")
    print("  out not to bite: the driver's %.0f A rated is %.2f N.m, MORE"
          % (V.DRV_RATED_A, V.DRV_RATED_A * V.MOTOR_KT_NM_PER_A))
    print("  than the motor's %.0f N.m peak, so at the HARDWARE rating the"
          % pb.PEAK_NM)
    print("  MOTOR binds first - at the working Kt. At the drawing's %.1f N.m/A"
          % cs.KT_DRAWING)
    print("  it is %.2f N.m, under that peak, and the driver's rating binds"
          % (V.DRV_RATED_A * cs.KT_DRAWING))
    print("  first; the cap binds before either. Capping the driver was")
    print("  available as a move either way: the register had room.")
    print("  AND IT GIVES THE OTHER AXIS TOO. A fuse is chosen off a")
    print("  time-current curve, and until 2026-09-20 this study had no")
    print("  time. The driver faults on Overload after %.1f s at %.0f%% of"
          % (V.DRV_OVLD_S, D.DRV_OVLD_PC_SET))
    print("  rated as set, so a load-side overcurrent on this branch CANNOT")
    print("  outlast %.1f s. The drive fuse must therefore NOT open before"
          % V.DRV_OVLD_S)
    print("  the driver does, or it turns the driver's own recoverable fault")
    print("  into a dead robot. Only a real short outlasts it, and that is")
    print("  the interrupt case.")
    print("")
    print("  THE PACK-SIDE FUSE NOW HAS BOTH ENDS, AND A HOME. deck-bonding")
    print("  showed it has to sit AT the pack, because a short from the")
    print("  pack's own positive terminal to the deck bypasses anything")
    print("  downstream. ADR-0006 put it there: %s, on the"
          % D.PACK_FUSE_FAMILY)
    print("  battery terminal, so it is no longer in the block at all -")
    print("  power-block.py's PARTS lost its %.0f x %.0f x %.0f mm holder the"
          % MAIN_FUSE_WAS[1:4])
    print("  same day. Its rating must be above the pack-level peak and below")
    print("  the pack's own discharge limit, and until 2026-09-21 the upper")
    print("  bound did not exist. The owner's 32140 listing gives it.")
    lo_c, hi_c = V.CELL_C_DISCHARGE
    pack_lo, pack_hi = lo_c * V.CELL_AH_LISTED, hi_c * V.CELL_AH_LISTED
    # THE BUS figure, not the drive branch's: the pack carries the hotel too.
    peak = bus_peak_amps()
    print("    the pack is %dS1P, so ONE string carries everything:"
          % pb.PACK_S)
    print("    max continuous discharge  %.0fC to %.0fC = %.0f to %.0f A"
          % (lo_c, hi_c, pack_lo, pack_hi))
    print("    the whole bus at the cap                   %.1f A" % peak)
    print("    of which the drive branch is                %.1f A"
          % drive_peak_amps())
    print("    the same branch uncapped                   %.1f A"
          % drive_envelope_amps())
    if ov_pack is not None:
        print("    the whole bus at the set peak, %.1f s       %.1f A"
              % (V.DRV_OVLD_S, ov_pack))
    print("")
    # The verdict is computed, not written. At the uncapped 60.6 A the pack
    # was over both bands and this study said so in prose; at the cap it is
    # inside 3C. A finding typed as prose goes on being asserted after the
    # input that made it true has moved - fuse-families.py was caught doing
    # exactly that by its own break test on 2026-09-21.
    if peak > pack_hi:
        print("  !! THE PACK IS THE TIGHTEST THING IN THE CHAIN. %.1f A is"
              % peak)
        print("     above the conservative %.0f A and above the optimistic"
              % pack_lo)
        print("     %.0f. The driver allows more, the motor allows more, and"
              % pack_hi)
        print("     the pack does not. A fuse cannot fix this.")
    elif peak > pack_lo:
        print("  -> THE CAP PUT THE BUS INSIDE THE PACK'S BAND.")
        print("     %.1f A is above the conservative %.0f A but below the"
              % (peak, pack_lo))
        print("     optimistic %.0f - %.2fC on a cell the listing rates"
              % (pack_hi, peak / V.CELL_AH_LISTED))
        print("     %.0fC to %.0fC. Uncapped, the drive branch alone was"
              % (lo_c, hi_c))
        print("     %.1f A, over both." % drive_envelope_amps())
        print("     THE PACK IS STILL THE TIGHTEST THING IN THE CHAIN - the")
        print("     driver and the motor both allow more, and what changed")
        print("     is that the driver is now TOLD not to ask. That is a")
        print("     configured restraint, not headroom the pack grew.")
    else:
        print("  -> the whole bus sits under even the conservative %.0f A."
              % pack_lo)
    # Every bus figure above takes the working Kt, which is not measured.
    print("  !! ALL AT THE WORKING Kt. The motor's torque per amp of driver")
    print("     current is UNMEASURED (vendor_specs.py). The cap, %.1f A, on"
          % D.DRV_CAP_A)
    print("     the whole bus at the %.1f V knee, at caster-stability.py's"
          % pb.V_MIN)
    print("     three cases:")
    for kt, _why in cs.KT_CASES:
        bus = pack_amps_at(D.DRV_CAP_A, with_hotel=True, kt=kt)
        print("       %.3f N.m/A  %5.2f N.m  %s"
              % (kt, D.DRV_CAP_A * kt, "past the filed curve" if bus is None
                 else "%5.1f A, %.2fC" % (bus, bus / V.CELL_AH_LISTED)))
    lo, hi = cs.KT_DRAWING, cs.KT_UPPER
    for _ in range(40):
        mid = (lo + hi) / 2.0
        bus = pack_amps_at(D.DRV_CAP_A, with_hotel=True, kt=mid)
        lo, hi = (mid, hi) if bus is not None and bus <= pack_hi else (lo, mid)
    print("     so the cap keeps the bus under the optimistic %.0f A only up"
          % pack_hi)
    print("     to %.2f N.m/A. The locked-wheel bench test measures it."
          % lo)
    print("     The listing quotes CONTINUOUS only - it states no pulse")
    print("     rating, so nothing here licenses a brief excursion, and the")
    if ov_pack is None:
        print("     set peak above is exactly such an excursion.")
    else:
        print("     set peak above is exactly such an excursion: %.1f A, %.2fC,"
              % (ov_pack, ov_pack / V.CELL_AH_LISTED))
        if ov_pack > pack_hi:
            print("     over even the optimistic %.0f A." % pack_hi)
        elif ov_pack > pack_lo:
            print("     above the conservative %.0f A and %.1f A under the"
                  " optimistic %.0f." % (pack_lo, pack_hi - ov_pack, pack_hi))
        else:
            print("     under even the conservative %.0f A." % pack_lo)
    fit2 = ["%dS" % s for s in pa.SERIES_CANDIDATES
            if pa.best_arrangement(2 * s)]
    print("     pack-architecture.py priced the three ways out: 2P")
    print("     %s, 12S was rejected by ADR-0006,"
          % ("fits deck 1 at %s" % " and ".join(fit2) if fit2
             else "fits deck 1 at no series count it tries"))
    print("     and bringing the peak down is the one that was taken.")
    print("  !! AND THE PART MODELLED HERE CANNOT BREAK THE FAULT. An")
    print("     ATO/ATC blade fuse interrupts 1000 A against the %.0f A"
          % max(db.fault_amps()))
    print("     above. fuse-families.py works through which families can:")
    print("     MIDI/AMI at 2000, MRBF at 5000, ANL at 6000, Class T at")
    print("     20000 - and not one of them starts below 30 A, because they")
    print("     are battery-MAIN fuses. Not one covers a %.1f A branch."
          % min(a for _n, a in ((n2, amps(w)) for n2, w, _x in branches())))
    print("     The blade block stays costed here because the PACKING")
    print("     question is unchanged - a MIDI holder is 52 x 28 x 25 against")
    print("     the blade holder's %.0f x %.0f x %.0f - but it is not a part"
          % INLINE_ONE[1:4])
    print("     that could be fitted, and the fix is a topology question")
    print("     rather than a bigger fuse. fuse-families.py lays that out.")
    print("")
    # The window runs from what the fuse must pass, the bus at the cap, to
    # the pack's discharge limit, which the listing gives only as a band.
    if peak >= pack_hi:
        print("  SELECTIVITY HAS NO WINDOW. The whole bus at the cap, %.1f A,"
              % peak)
        print("  is at or above even the optimistic %.0f A." % pack_hi)
    else:
        print("  SELECTIVITY IS SIZABLE NOW, between %.1f A and %.0f A, a"
              % (peak, pack_hi))
        print("  window %.1f A wide." % (pack_hi - peak))
        if peak >= pack_lo:
            print("  At the conservative %.0f A there is none: the bus at the"
                  % pack_lo)
            print("  cap already sits above it.")
        else:
            print("  At the conservative %.0f A it is %.1f A wide."
                  % (pack_lo, pack_lo - peak))
        if ov_pack is not None and peak < ov_pack < pack_hi:
            print("  The set peak, %.1f A for up to %.1f s, sits %.1f A under"
                  " the top." % (ov_pack, V.DRV_OVLD_S, pack_hi - ov_pack))
        print("  It is a LISTING's range, not a datasheet's number.")
    print("  Nothing here picks a fuse from it.")

    print("")
    print("-" * 72)
    print("  THE CONDUCTOR, FROM FIRST PRINCIPLES")
    print("-" * 72)
    drive_a = amps(branches()[0][1])
    peak_a = drive_peak_amps()
    print("  volts lost in a %.1f m round trip of copper, at the drive"
          % (2 * RUN_M))
    print("  branch's %.1f A continuous and at its capped %.1f A:"
          % (drive_a, peak_a))
    print("    %8s %10s %10s %10s" % ("mm2", "at cont.", "at peak", "% of bus"))
    for sec in SECTIONS:
        print("    %8.1f %9.2f V %9.2f V %9.1f %%"
              % (sec, drop(sec, drive_a), drop(sec, peak_a),
                 drop(sec, peak_a) / pb.V_MIN * 100.0))
    print("  this is RESISTIVE DROP ONLY. It says nothing about what the")
    print("  insulation will take, which is what an ampacity table is for,")
    print("  and no cable is specified here.")

    print("")
    print("-" * 72)
    print("  WHAT IT COSTS THE BLOCK, WHICH IS THIS REPO'S OWN QUESTION")
    print("-" * 72)
    width = tray_width()
    reserved = pb.BOX_Y1 - pb.BOX_Y0
    # block_fits() is a search, so each depth is computed ONCE and reused.
    arrangements = (("a %s" % BLOCK_4WAY[0], [BLOCK_4WAY]),
                    ("%d %ss" % (need, INLINE_ONE[0]), [INLINE_ONE] * need))
    base = block_fits([], width)
    depths = [block_fits(extra, width) for _n, extra in arrangements]
    # BEFORE and AFTER, so this study owns the record rather than a document
    # quoting a number no script prints any more.
    was_base = block_fits([MAIN_FUSE_WAS], width)
    was = [block_fits([MAIN_FUSE_WAS] + extra, width)
           for _n, extra in arrangements]
    now = [d for d in depths if d]
    then = [d for d in was if d]
    print("  %d branches need a fuse each, and power-block.py now models %d."
          % (need, modelled))
    if modelled == 0:
        print("  !! IT USED TO MODEL ONE - a %.0f x %.0f x %.0f mm 'fuse"
              % MAIN_FUSE_WAS[1:4])
        print("     holder + fuse', ANL or MIDI, one size above peak. That")
        print("     was the PACK MAIN, and ADR-0006 moved it onto the battery")
        print("     terminal on 2026-09-22. So the block now models NO fuse")
        print("     at all, and all %d branch fuses are missing from it."
              % need)
        if now and was_base and base:
            print("     The main being gone %s: it"
                  % ("does not pay for them" if min(now) > was_base
                     else "pays for them"))
            print("     %s, and the fuses"
                  % ("took the bare block from %.0f to %.0f mm"
                     % (was_base, base) if was_base > base
                     else "left the bare block at %.0f mm" % base))
            print("     below want %.0f at the least." % min(now))
    else:
        print("  So %d more are missing from the block entirely."
              % (need - modelled))
    print("")
    for (name, extra), got in zip(arrangements, depths):
        kg = sum(p[4] for p in extra)
        if got is None:
            print("  %-34s no fit found in %.0f mm x up to %d mm"
                  % ("as " + name, width, int(reserved) + 80))
        else:
            print("  %-34s needs %3.0f mm of depth, %+.0f mm, %+.3f kg"
                  % ("as " + name, got, got - base, kg))
    inside = len([d for d in [base] + depths if d and d <= reserved])
    print("  against the %.0f mm the bare block needs in the same %.0f mm"
          % (base, width))
    print("  width, each the shallowest tray the search finds from the")
    print("  largest part's short side up. The model reserves %.0f mm, and"
          % reserved)
    print("  %s fit inside it."
          % ("all %d" % inside if inside == 1 + len(depths)
             else "%d of these %d" % (inside, 1 + len(depths))))
    print("  power-block.py's own search is used, so a fit FOUND is a")
    print("  proof and a fit MISSED is not a proof of impossible.")
    print("")
    print("  AND WHAT IT WAS, with the pack main still in the block:")
    for (name, _extra), got in zip(arrangements, was):
        if got is None or was_base is None:
            print("    %-32s no fit found" % ("as " + name))
        else:
            print("    %-32s needed %3.0f mm, %+.0f mm on a %.0f mm block"
                  % ("as " + name, got, got - was_base, was_base))
    if now and then:
        print("    so the block with its branch fuses needed %s mm then"
              % _span(min(then), max(then)))
        print("    and needs %s now." % _span(min(now), max(now)))
        print("    The main leaving %s."
              % ("took that DOWN, not away" if max(now) < max(then)
                 else "did not take that down"))

    print("")
    others = pb.neighbours()
    deepest = max(now)
    rows = [(d, len(pb.hosts(others, width, d, 3.0)),
             len(pb.hosts(others, width, d, 3.0, in_x=True)))
            for d in sorted(set([base, reserved] + now))]
    # A shallower tray lands wherever a deeper one does, so the sweep for
    # the deepest starts at the deepest row that landed.
    landed = [d for d, n, _strict in rows if n]
    last = (last_depth_that_lands(others, width, max(landed))
            if landed else None)
    took = [n for (n, _e), d in zip(arrangements, depths)
            if d and last and d <= last]
    missed = [n for n, _e in arrangements if n not in took]
    # Computed, not typed: "no depth to give" stayed in the prose here after
    # the corner widened and a margin opened.
    if last is None:
        print("  AND THE DECK HAS NO PLACE FOR THE BLOCK AT ALL.")
    elif not took:
        print("  AND THE DECK HAS NO DEPTH TO GIVE.")
    elif missed:
        print("  AND THE DECK HAS THE DEPTH FOR ONE OF THEM, NOT BOTH.")
    else:
        print("  AND THE DECK HAS THE DEPTH FOR EITHER.")
    print("  power-block.py's hosts(), not a second copy: every 1 mm station")
    print("  on deck 1, asking 3 mm to every neighbour and to the deck edge.")
    print("    %-20s %10s %10s"
          % ("tray, %.0f mm wide" % width, "stations", "strict"))
    for d, n, strict in rows:
        print("    %.0f x %-14.0f %10d %10d" % (width, d, n, strict))
    if last is None:
        print("  !! THE BARE BLOCK LANDS NOWHERE at the %.0f mm the search"
              % base)
        print("  finds it needs, so there is no depth margin to report. That")
        print("  is a harder result than this study was written for, and")
        print("  power-block.py is where to read it.")
    else:
        res = [r for r in rows if r[0] == reserved][0]
        print("  %s %.0f mm IS THE DEEPEST TRAY THAT LANDS AT ALL. The model"
              % ("!!" if missed else "->", last))
        print("  reserves %.0f, which lands at %d station(s) and at %d with"
              % (reserved, res[1], res[2]))
        print("  3 mm demanded in X as well. The margin in depth is %.0f mm"
              % (last - base))
        print("  past the %.0f the bare block needs and %.0f past the"
              % (base, last - reserved))
        print("  reservation, and the fuses the BOM asks for want %s of it."
              % _span(min(now) - base, deepest - base))
    print("")
    print("  THAT IS NOT A VERDICT ON THE FUSES. deck-bonding.py already")
    print("  argued the MAIN fuse belongs at the pack rather than in this")
    print("  block, because a short from the pack's own positive terminal to")
    print("  the deck bypasses anything downstream - so the pack end may be")
    print("  where the branch fuses belong too, and no study puts them there")
    print("  yet. Reshaping the block, moving it, or fusing at the pack are")
    print("  all open, and none is chosen here.")
    if not took:
        print("  What is established is that the corner cannot absorb them.")
    elif missed:
        print("  What is established is that the corner takes the depth of")
        print("  %s and not of %s."
              % (" or ".join(took), " or ".join(missed)))
    else:
        print("  What is established is that the corner takes either.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  this decides nothing: no fuse, no rating, no breaking capacity")
    print("  part, no conductor, no branch-fuse position, no fuse-block")
    print("  choice, no routing. The main fuse's place is ADR-0006's.")
    print("  The rail split is assumed for two of the four branches")
    print("  and only moves current between them. The %.1f m run is assumed;"
          % RUN_M)
    print("  nothing in the model routes a cable. The converters are boxes")
    print("  with a mass and no electrical specification. What would firm up")
    print("  the main fuse's window is ONE filed document that does not")
    print("  exist: a 32140 cell datasheet. Both figures that blocked this on")
    print("  2026-09-20 morning - the driver's current limit and the motor's")
    print("  Kt - were found by the afternoon, in files already on disk.")
    print("=" * 72)


if __name__ == "__main__":
    main()
