"""How much energy comes back when this robot slows down, and where it goes.

Run:  python chassis/studies/regen.py        (plain python - no FreeCAD)

docs/current-baseline.md has carried "regen is not modelled anywhere, and the
BMS has to survive it" as an open item, components.md asks a BMS to tolerate
regen "because this robot brakes constantly", and order-plan.md already has a
5 ohm / 100 W brake resistor on it. brief.md states the premise: "regenerative
braking raises DC bus voltage. This robot decelerates constantly, so the BMS
and bus need overvoltage protection." Nobody had multiplied it out.

THE FINDING IS THE FLOOR, NOT THE ROBOT. Rolling resistance on the carpet this
repo assumes takes more deceleration out of the robot than the design case asks
for, so at the design rate the motors have to DRIVE to slow down that gently -
there is nothing to regenerate. Change the floor and the answer changes sign.
No floor is a requirement anywhere; ROLL_MU is an assumption in params.py.

WHAT THIS IS. Energy and power at the shaft and at the pack, steady-state, from
the mass and speeds already in the repo. No transient, no bus model, no BMS
model, no test. It does not decide a resistor, a BMS or a controller limit.

ROLL_MU IS USED HERE AS WHAT IT IS. The baseline records a withdrawn safety
argument that read the same coefficient as a TRACTION one; rolling resistance
is what it measures and rolling resistance is what this needs. It is still an
assumed 0.18 for low-pile office carpet, not a measured value for any floor
this robot will actually cross.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import vendor_specs as V


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The pack, the motors and the filed 24 V curve are power-block.py's and are
# not retyped. This study exists because nobody had multiplied them by a speed.
pb = _study("power-block")

G = 9.81
MASS = P.PACKED_KG
R_WHEEL = P.TYRE_D / 2000.0

# Each hub motor with its tyre, params.MOTOR_KG from its drawing. Treated as a
# uniform disc, which over-states a hub motor's inertia at the rim and
# under-states the steel rotor's - the wheels are a small share of the
# total either way, so the error in it is small against everything else.
WHEEL_KG_EACH = P.MOTOR_KG

# Two speeds, because no top speed is frozen anywhere. 0.8 m/s is the figure
# params.py uses for the forward-collision case; 1.449 m/s is where the motor's
# filed continuous point (6 N.m at 160 RPM) actually puts this wheel.
SPEED_COLLISION = 0.8
SPEED_CONT = P.TYRE_D / 1000.0 * math.pi * pb.CONT_RPM / 60.0

# Floors. The first is params.ROLL_MU, the only one the repo assumes. The other
# two are textbook bands for a hard smooth floor and are NOT filed evidence -
# they are here to show which way the answer moves, not to specify a floor.
FLOORS = [("carpet, params.ROLL_MU", P.ROLL_MU),
          ("hard floor, typical", 0.015),
          ("hard floor, best case", 0.008)]

# Ramps, as a rise over a run. 1:12 is the common accessible gradient.
RAMPS = [("1:20", 1 / 20.0), ("1:12", 1 / 12.0), ("1:8", 1 / 8.0)]

# GENERATING EFFICIENCY IS NOT ON THE FILED CURVE. vendor curves are motoring
# curves and cannot be read backwards: the same iron and copper losses that
# make 66 % of the input reach the shaft take a similar bite the other way, but
# the operating point, the field and the control are all different. A band is
# used, and every pack-side figure below carries it.
GEN_EFF = (0.55, 0.70)


def free_decel(mu):
    """Deceleration a coasting robot gets from rolling resistance alone."""
    return mu * G


def kinetic(v):
    """(translational, rotating wheels) joules at this speed."""
    i_wheel = 0.5 * WHEEL_KG_EACH * R_WHEEL ** 2
    return 0.5 * MASS * v ** 2, 2 * 0.5 * i_wheel * (v / R_WHEEL) ** 2


def shaft_watts(v, decel, mu):
    """Mean mechanical power back at the shafts over a stop, or None.

    Negative means the motors have to drive forward to hold the deceleration
    down to the commanded rate, which is not braking at all.
    """
    motor_a = decel - free_decel(mu)
    if motor_a <= 0:
        return None
    return MASS * motor_a * v / 2.0


def slope_watts(v, grade, mu):
    """Steady power back at the shafts descending this grade, or None."""
    angle = math.atan(grade)
    net = MASS * G * (math.sin(angle) - mu * math.cos(angle))
    return net * v if net > 0 else None


def pack_amps(shaft_w):
    """(low, high) amps into the pack for this shaft power."""
    return tuple(shaft_w * eff * pb.DRIVER_EFF / pb.V_NOM for eff in GEN_EFF)


def main():
    print("")
    print("=" * 72)
    print("  WHAT COMES BACK WHEN THIS ROBOT SLOWS DOWN")
    print("=" * 72)
    print("  mass               %.2f kg packed, wheels %.1f mm diameter"
          % (MASS, P.TYRE_D))
    print("  pack               %dS LiFePO4, %.1f V nominal, %.1f Ah"
          % (pb.PACK_S, pb.V_NOM, pb.PACK_AH))
    print("  design decel       %.2f m/s2, capped at %.2f by tipping"
          % (P.ACCEL_MS2, P.ACCEL_CAP_MS2))
    print("")
    print("  THE WHOLE ENERGY, before any of it is lost")
    for v in (SPEED_COLLISION, SPEED_CONT):
        trans, rot = kinetic(v)
        print("    %.3f m/s        %.1f J in the body + %.1f J in the wheels"
              " = %.1f J" % (v, trans, rot, trans + rot))
    print("    the pack holds    %.0f Wh = %.0f kJ, so a full stop is %.4f%%"
          % (pb.PACK_AH * pb.V_NOM, pb.PACK_AH * pb.V_NOM * 3.6,
             100 * sum(kinetic(SPEED_CONT)) / (pb.PACK_AH * pb.V_NOM * 3600)))

    print("")
    print("-" * 72)
    print("  THE FLOOR DECIDES WHETHER THERE IS ANY REGEN AT ALL")
    print("-" * 72)
    print("  %-34s %8s %12s" % ("floor", "mu", "coasts at"))
    for label, mu in FLOORS:
        print("  %-34s %8.3f %9.2f m/s2" % (label, mu, free_decel(mu)))
    print("")
    print("  A robot coasting slower than the rate it is asked to stop at has")
    print("  to be DRIVEN to slow down that gently. The design rate is %.2f"
          % P.ACCEL_MS2)
    print("  m/s2, so regen begins only below mu = %.3f."
          % (P.ACCEL_MS2 / G))

    print("")
    print("-" * 72)
    print("  STOPPING: MEAN POWER AT THE SHAFTS")
    print("-" * 72)
    print("  %-34s %10s %10s %10s"
          % ("floor", "at %.2f" % P.ACCEL_MS2, "at 1.50", "at %.2f"
             % P.ACCEL_CAP_MS2))
    for label, mu in FLOORS:
        cells = []
        for decel in (P.ACCEL_MS2, 1.50, P.ACCEL_CAP_MS2):
            w = shaft_watts(SPEED_CONT, decel, mu)
            cells.append("drives" if w is None else "%.0f W" % w)
        print("  %-34s %10s %10s %10s" % ((label,) + tuple(cells)))
    print("  at %.3f m/s, the motor's own continuous point. 'drives' means the"
          % SPEED_CONT)
    print("  motors have to push to keep the stop that gentle.")

    best = max(w for w in
               (shaft_watts(SPEED_CONT, P.ACCEL_CAP_MS2, mu)
                for _, mu in FLOORS) if w)
    lo, hi = pack_amps(best)
    print("")
    print("  the worst of those is %.0f W at the shafts, which is %.1f to"
          % (best, lo))
    print("  %.1f A into a %.1f V pack at an ASSUMED %.0f-%.0f%% generating"
          % (hi, pb.V_NOM, 100 * GEN_EFF[0], 100 * GEN_EFF[1]))
    print("  efficiency. The cells are %.1f Ah, so that is %.2f to %.2f C."
          % (pb.PACK_AH, lo / pb.PACK_AH, hi / pb.PACK_AH))
    print("  ! the filed curve is a MOTORING curve at a %.0f V bus and cannot"
          % pb.CURVE_V)
    print("    be read backwards. This pack sits at %.1f V nominal and %.1f"
          % (pb.V_NOM, pb.V_FULL))
    print("    full, so even the motoring points are off their test voltage.")

    print("")
    print("-" * 72)
    print("  GOING DOWN A RAMP, WHICH IS THE CASE THAT LASTS")
    print("-" * 72)
    print("  %-34s %8s %8s %8s" % ("floor", "1:20", "1:12", "1:8"))
    for label, mu in FLOORS:
        cells = []
        for _, grade in RAMPS:
            w = slope_watts(SPEED_COLLISION, grade, mu)
            cells.append("drives" if w is None else "%.0f W" % w)
        print("  %-34s %8s %8s %8s" % ((label,) + tuple(cells)))
    print("  at %.1f m/s. A stop is over in under a second; a ramp is not, so"
          % SPEED_COLLISION)
    print("  this is the column a brake resistor would be sized on.")
    print("  a descent regenerates once it is steeper than mu:")
    for label, mu in FLOORS:
        print("    %-28s %.1f deg,  about 1:%.0f"
              % (label, math.degrees(math.atan(mu)), 1.0 / mu))

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES AND DOES NOT SETTLE")
    print("-" * 72)
    print("  order-plan.md carries a 5 ohm / 100 W brake resistor from the")
    print("  driver manual. Nothing above comes near 100 W. But the resistor's")
    print("  job is not the energy: it is the case where the pack will not")
    print("  take the current at all - a full pack, or a BMS that has opened")
    print("  its charge path to protect the cells. Then even %.0f W has" % best)
    print("  nowhere to go and the bus rises until something clamps it, which")
    print("  is brief.md's concern and is NOT modelled here.")
    print("")
    print("  ONE THING IS NOW FILED. The V4 manual's 2.1 Electrical Index")
    print("  puts the driver's OVERVOLTAGE trip at %.0f V. Against a %.1f V"
          % (V.DRV_OV_TRIP, pb.V_FULL))
    print("  full pack that is %.1f times the bus, so the clamp above is"
          % (V.DRV_OV_TRIP / pb.V_FULL))
    print("  very unlikely to be the DRIVER. It says nothing about what the")
    print("  pack or the BMS will take, which is the actual worry.")
    print("")
    charge_a = V.CELL_C_STANDARD * V.CELL_AH_LISTED
    print("")
    print("  AND THE CELL SAYS THE CURRENT IS FINE AND THE COLD IS NOT.")
    print("  The owner's 32140 listing gives a standard charge of %.1fC,"
          % V.CELL_C_STANDARD)
    print("  which on a %.0f Ah cell is %.1f A. The worst regen anywhere"
          % (V.CELL_AH_LISTED, charge_a))
    print("  above is about %.1f A into the pack, so charge CURRENT is not a"
          % hi)
    print("  constraint here - there is roughly %.0f times the headroom."
          % (charge_a / hi))
    print("  !! THE CONSTRAINT IS TEMPERATURE, AND IT IS NEW. That listing")
    print("  gives a DISCHARGE range of %.0f to %.0f C but a CHARGE range of"
          % V.CELL_T_DISCHARGE_C)
    print("  only %.0f to %.0f C. REGEN IS CHARGING. Below freezing a"
          % V.CELL_T_CHARGE_C)
    print("  LiFePO4 cell plates lithium and is damaged permanently, so a")
    print("  robot that regenerates at %.0f C is harming its own pack while"
          % (V.CELL_T_CHARGE_C[0] - 5.0))
    print("  driving perfectly well - the discharge range says it may BE")
    print("  there. Nothing in this repo reads a pack temperature, and no")
    print("  document says regen must be inhibited below %.0f C."
          % V.CELL_T_CHARGE_C[0])
    print("  That is a REQUIREMENT this study can state and cannot settle:")
    print("  who inhibits it - the BMS, the driver's configuration or the")
    print("  software - is a decision nobody has taken.")
    print("")
    print("  NOT SETTLED, and not decided here: whether the driver is")
    print("  configured to regenerate at all rather than freewheel; how much")
    print("  of its %.0f A/channel it will source in the other direction;"
          % V.DRV_PEAK_A)
    print("  the BMS's charge-side rating and what it does at full charge;")
    print("  any floor, ramp or duty cycle as a requirement; and a top speed,")
    print("  which is frozen nowhere.")
    print("=" * 72)


if __name__ == "__main__":
    main()
