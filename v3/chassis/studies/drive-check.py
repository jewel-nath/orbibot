"""What the drive has to deliver, and whether the selected motor delivers it.

Run:  python chassis/studies/drive-check.py        (plain python - no FreeCAD needed)

The number that decides is not printed on any datasheet: the torque one wheel
of this robot must deliver. It falls out of mass, carpet, wheel radius and
the number of driven wheels, so it is computed here from params.py. Re-run
this before changing the motor, the wheel or the mass.

The motor figures are from its filed drawing, not the web listing, which
overstates rated torque and speed.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import decisions as D
import vendor_specs as V

import params as P

G = 9.81

BUS_V = 25.6             # 8S LiFePO4 nominal
# What stresses a motor is the pack at FULL charge, where it sits after every
# charge: LiFePO4 tops out at 3.65 V/cell.
PACK_FULL_V = BUS_V / 3.2 * 3.65
# The motor is rated 24 VDC. The driver is current-controlled, so running
# above rated voltage raises no-load speed and iron loss rather than pushing
# current through the windings: a margin, flagged past this much.
OVER_V_OK = 1.25

# TRACTION. MU_TRACTION is untested: rubber gripping low-pile carpet - a
# different property from params.ROLL_MU, which is rolling resistance.
# DRIVE_SHARE is the weight on the two driven tyres. The robot stands on the
# drive axle and one caster pair, so on a level floor it is statics: the
# CG's place between the axle and the casters' contacts, trailing as they do
# driving forward. The arm allowance is taken at the model's CG.
MU_TRACTION = 0.8
DRIVE_SHARE = ((P.FRONT_SUPPORT_X - P.CG_X_MM)
               / (P.FRONT_SUPPORT_X - P.AXLE_X))

# ZLLG65ASM250-4096 V2.0, from its drawing: torques and mass in params.py,
# speeds in vendor_specs.py, 20 V minimum and 24 VDC rated.
MOTOR = dict(name="ZLLG65ASM250-4096 V2.0", wheel_mm=P.TYRE_D,
             rated_nm=P.CONT_TORQUE, rated_rpm=V.MOTOR_RATED_RPM,
             peak_nm=P.PEAK_TORQUE, kg=P.MOTOR_KG, v_lo=20, v_hi=24)
N_DRIVEN = 2

MASS = P.ROBOT_KG + P.ARM_ALLOW_KG      # size on the heavy case, not the nice one

# The 5 deg ramp is from the original brief, a historical reference and not a
# live requirement; it is here to be compared against, not to be passed.
BRIEF_RAMP_DEG = 5.0

# How much of the robot's weight one driven wheel carries when it meets the
# obstacle. Four contacts are one more than a plane needs, so a rocking base
# moves it, and every step figure is printed across a band: from DRIVE_SHARE
# split two ways, to one wheel carrying half the robot.
STEP_SHARE = (DRIVE_SHARE / 2.0, 0.50)

# The motor's torque per amp of DRIVER current is UNMEASURED (vendor_specs.py).
# Climbing takes the low end, the drawing's own rated and peak currents, with
# the working figure beside it, each 10 % low; caster-stability.py carries the
# full range, whose high end only adds torque here.
CLIMB_KT = (("the drawing's", P.PEAK_TORQUE / V.MOTOR_PEAK_A),
            ("the working", V.MOTOR_KT_NM_PER_A))
assert CLIMB_KT[0][1] == P.CONT_TORQUE / V.MOTOR_RATED_A


def share_for_traction():
    """The fraction of weight the driven tyres need for grip to be enough.
    Mass-independent: demand and grip both scale with it."""
    return (P.ROLL_MU * G + P.ACCEL_MS2) / (MU_TRACTION * G)


def ramp_torque(deg, mass=None, n_driven=N_DRIVEN):
    """Wheel torque to hold and climb a slope at cruise, N.m."""
    mass = MASS if mass is None else mass
    rad = math.radians(deg)
    force = mass * G * (math.sin(rad) + P.ROLL_MU * math.cos(rad))
    return force / n_driven * (P.TYRE_D / 2000.0)


def step_torque(h_mm, share, mass=None):
    """Wheel torque to lift a wheel over a square step of this height.

    The wheel pivots about the step's top corner, so the resisting moment is
    the wheel's share of weight times the horizontal offset from that corner
    to the axle, sqrt(2*R*h - h^2). It is the moment to START the climb; it
    ignores the impact of arriving at speed and the tyre's deformation. A
    square step is the pessimistic reading of a cable protector, which is a
    ramp - ramp_torque() is the other model.
    """
    mass = MASS if mass is None else mass
    r = P.TYRE_D / 2000.0
    h = h_mm / 1000.0
    if h >= r:
        return None
    arm = math.sqrt(2 * r * h - h * h)
    return share * mass * G * arm


def straight_force(n_driven=N_DRIVEN):
    """Force one driven wheel puts on the floor, cruising and accelerating.
    With casters a pivot costs almost nothing: they swivel."""
    return (P.ROLL_MU * MASS * G + MASS * P.ACCEL_MS2) / n_driven


def bus_note(c):
    """Below v_lo the motor will not run; above its rated v_hi is a matter of
    degree, judged against the pack at full charge."""
    if BUS_V < c["v_lo"]:
        return "%.0fV min" % c["v_lo"]
    over = PACK_FULL_V / c["v_hi"]
    if over > OVER_V_OK:
        return "%+.0f%% V" % (100 * (over - 1))
    return "ok"


def show_requirement():
    print("")
    print("=" * 78)
    print("  what this robot needs from its drive")
    print("=" * 78)
    print("  design mass        %.1f kg modelled + %.0f kg arm allowance = "
          "%.1f kg sized on" % (P.ROBOT_KG, P.ARM_ALLOW_KG, MASS))
    print("  floor              low-pile office carpet, rolling mu %.2f"
          % P.ROLL_MU)
    print("  duty               cruise %.2f m/s, accelerating at %.2f m/s2"
          % (P.TARGET_MS, P.ACCEL_MS2))
    print("  bus                %.0f V nominal, 8S LiFePO4" % BUS_V)
    print("")
    print("  rolling %.1f N + accel %.1f N = %.1f N to be shared by the "
          "driven wheels" % (P.ROLL_MU * MASS * G, MASS * P.ACCEL_MS2,
                             P.ROLL_MU * MASS * G + MASS * P.ACCEL_MS2))
    print("")
    print("  traction limit     %.0f N of grip at a %.0f%% share against %.0f "
          "N wanted." % (MU_TRACTION * DRIVE_SHARE * MASS * G,
                         100 * DRIVE_SHARE,
                         P.ROLL_MU * MASS * G + MASS * P.ACCEL_MS2))
    print("                     Traction binds below a %.1f%% share; the "
          "level floor's" % (100 * share_for_traction()))
    print("                     statics give %.0f%%. mu %.1f untested."
          % (100 * DRIVE_SHARE, MU_TRACTION))
    print("")
    print("  %d driven wheels    %5.1f N per wheel straight  -  casters swivel, "
          "no scrub" % (N_DRIVEN, straight_force()))
    print("")


def show_motor():
    c = MOTOR
    force = straight_force()
    r = c["wheel_mm"] / 2000.0
    need_nm = force * r
    need_rpm = P.TARGET_MS / (2 * math.pi * r) * 60.0
    t_pct = 100.0 * need_nm / c["rated_nm"]
    s_pct = 100.0 * need_rpm / c["rated_rpm"]
    bus = bus_note(c)
    fails = [k for k, bad in (("torque", t_pct > 60), ("speed", s_pct > 85),
                              ("bus", bus != "ok")) if bad]
    print("-" * 78)
    print("  THE SELECTED MOTOR  -  %.1f N per wheel" % force)
    print("-" * 78)
    print("  %-26s %-10s %-10s %-7s %-5s %s"
          % ("motor", "torque", "speed", "bus", "kg", "verdict"))
    print("  %-26s %-10s %-10s %-7s %-5.2f %s"
          % (c["name"], "%.2f=%3.0f%%" % (need_nm, t_pct),
             "%.0f=%3.0f%%" % (need_rpm, s_pct), bus, c["kg"],
             "ok" if not fails else "FAILS " + "+".join(fails)))
    print("")
    print("  what one driven wheel must deliver:")
    print("     %-34s %s" % ("case", "N.m per driven wheel"))
    print("     %-34s %.2f" % ("cruise + accelerate, flat", need_nm))
    print("     %-34s %.2f" % ("a %.0f deg ramp at cruise (brief.md)"
                               % BRIEF_RAMP_DEG, ramp_torque(BRIEF_RAMP_DEG)))
    lo = step_torque(P.STEP_MM, STEP_SHARE[0])
    hi = step_torque(P.STEP_MM, STEP_SHARE[1])
    print("     %-34s %.2f to %.2f"
          % ("a SQUARE %.0f mm step" % P.STEP_MM, lo, hi))
    print("")
    print("  the step band is the load share, which a rocking base moves:")
    print("  %.0f%% of the robot on one wheel at the low end, %.0f%% at the high."
          % (100 * STEP_SHARE[0], 100 * STEP_SHARE[1]))
    print("  Against the motor's %.0f N.m rated and %.0f N.m peak, all of it is"
          % (c["rated_nm"], c["peak_nm"]))
    print("  comfortable. It matters once the DRIVER is capped to keep the pack")
    print("  inside its C rating - see pack-architecture.py - and then the")
    print("  ceiling is no longer the motor's.")
    print("")
    print("  Pass marks: torque < 60% of rated continuous, speed < 85% of")
    print("  rated, and it must run on the %.0f V bus." % BUS_V)
    print("")


def show_settings():
    """The driver's cap and peak as torque a motor over the square step, at
    each torque per amp of driver current, 10 % low."""
    step = step_torque(P.STEP_MM, STEP_SHARE[1])
    peak = min(D.DRV_CAP_A * D.DRV_OVLD_PC_SET / 100.0, D.DRV_PEAK_A_SET)
    low = 1.0 - V.MOTOR_KE_TOL
    print("-" * 78)
    print("  THE DRIVER'S SETTINGS AGAINST IT  -  torque per amp UNMEASURED")
    print("-" * 78)
    print("  decisions.py caps each channel at %.1f A (2014h) and lets it peak"
          % D.DRV_CAP_A)
    print("  at %.1f A at most for %.1f s. As torque a motor, the driver's amps"
          % (peak, V.DRV_OVLD_S))
    print("  taken %.0f %% low, over the SQUARE %.0f mm step's %.2f N.m:"
          % (100 * V.MOTOR_KE_TOL, P.STEP_MM, step))
    print("     %-26s %-19s %s" % ("N.m per driver amp", "at %.1f A" % D.DRV_CAP_A,
                                   "at %.1f A" % peak))
    for name, kt in CLIMB_KT:
        k = kt * low
        print("     %-13s %.3f, %.2f   %5.2f N.m = %.2fx   %5.2f N.m = %.2fx"
              % (name, kt, k, D.DRV_CAP_A * k, D.DRV_CAP_A * k / step,
                 peak * k, peak * k / step))
    k = CLIMB_KT[0][1] * low
    print("  at the drawing's figure the cap holds the step by %.2fx, not the"
          % (D.DRV_CAP_A * k / step))
    print("  %.2fx the working figure gives; the %.0f deg ramp's %.2f N.m keeps"
          % (D.DRV_CAP_A * CLIMB_KT[1][1] * low / step, BRIEF_RAMP_DEG,
             ramp_torque(BRIEF_RAMP_DEG)))
    print("  %.1fx even there. The locked-wheel bench test measures the torque"
          % (D.DRV_CAP_A * k / ramp_torque(BRIEF_RAMP_DEG)))
    print("  per amp (docs/validation-plan.md).")
    print("")


if __name__ == "__main__":
    show_requirement()
    show_motor()
    show_settings()
    print("=" * 78)
