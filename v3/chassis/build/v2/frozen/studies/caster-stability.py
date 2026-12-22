# FROZEN with v2. chassis/studies/caster-stability.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=cf17c378b47b
# See build/v2/README.md.
"""How the four-caster base resists tipping, and the acceleration cap that follows.

Standalone point-contact geometry: no CAD import, build or modification. All
inputs are computed or provisional, never measured. Coordinates in mm, masses
in kg. Heading is the wheel rolling direction, measured from +X towards +Y.
Contact = pivot - trail * heading unit vector.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P


# The modelled robot and today's caster stations, from params.py.
MASS = P.ROBOT_KG
HEIGHT = P.CG_MM
HALF_TRACK = P.TRACK / 2.0
TRAIL = P.CASTER_TRAIL
DRIVES = [(0.0, -HALF_TRACK), (0.0, HALF_TRACK)]
PIVOTS = [(x, sy * y) for x, y in ((P.CASTER_F, P.CASTER_YF),
                                   (P.CASTER_R, P.CASTER_YR))
          for sy in (-1, 1)]


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def hull(points):
    points = sorted(set(points))
    halves = []
    for seq in (points, list(reversed(points))):
        half = []
        for p in seq:
            while len(half) >= 2 and cross(half[-2], half[-1], p) <= 0:
                half.pop()
            half.append(p)
        halves.append(half[:-1])
    return halves[0] + halves[1]


def margin(points, cg=(0.0, 0.0)):
    polygon = hull(points)
    return min(cross(a, b, cg) / math.dist(a, b)
               for a, b in zip(polygon, polygon[1:] + polygon[:1]))


def contacts(pivots, headings):
    return DRIVES + [(x - TRAIL * math.cos(h), y - TRAIL * math.sin(h))
                     for (x, y), h in zip(pivots, headings)]


def golden_min(fn, lo, hi):
    ratio = (math.sqrt(5) - 1) / 2
    c, d = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    for _ in range(80):
        if fn(c) < fn(d):
            hi, d = d, c
            c = hi - ratio * (hi - lo)
        else:
            lo, c = c, d
            d = lo + ratio * (hi - lo)
    x = (lo + hi) / 2
    return fn(x), x


def worst_heading(pivots, cg=(0.0, 0.0)):
    # For a unit outward normal n, each independently swivelling caster can
    # minimize its projection to p.n - trail. The drive contacts do not move.
    # Thus min over headings and normals commutes. This is an all-heading
    # envelope, not an assumption that casters always swivel synchronously.
    def support(theta):
        nx, ny = math.cos(theta), math.sin(theta)
        return max(HALF_TRACK * abs(ny),
                   max(x * nx + y * ny for x, y in pivots) - TRAIL) - (
                       cg[0] * nx + cg[1] * ny)

    samples = 7200
    step = math.tau / samples
    values = [support(i * step) for i in range(samples)]
    candidates = [golden_min(support, (i - 1) * step, (i + 1) * step)
                  for i, value in enumerate(values)
                  if value <= values[(i - 1) % samples]
                  and value <= values[(i + 1) % samples]]
    result, theta = min(candidates)
    # All casters aligned with the limiting normal realize the bound.
    assert math.isclose(result, margin(contacts(pivots, [theta] * len(pivots)), cg),
                        abs_tol=1e-7)
    return result, math.degrees(theta) % 360


# A worst-margin number compares layouts, but it hides which heading produced
# it, and the headings do not have equal demands. For four casters the worst
# heading is a straight backward tip, which forward acceleration causes.
#
# An earlier version of this file used params.ROLL_MU = 0.18 as a traction
# coefficient and concluded the tyres break away at 1.77 m/s2, below the
# acceleration that tips the robot. That was WRONG and the conclusion does not
# follow. 0.18 is a ROLLING RESISTANCE coefficient - the force to keep a wheel
# turning - and drive-check.py uses it that way. Traction is a different
# property; drive-check.py assumes 0.8 for it, itself untested.
#
# Nor can a slope and a peak acceleration be added independently: on a gradient
# the same traction budget has to carry gravity along the slope first.
TRACTION_MU = 0.8       # drive-check.py's assumption. NOT measured.
RAMP_SLOPE = 1 / 12.0   # steepest US accessibility ramp, which has its own
                        # existing-site exceptions and is not a measurement of
                        # any floor this robot will run on.
DESIGN_ACCEL = 0.5      # params.py ACCEL_MS2, what the robot is meant to do
GRAVITY = 9.81


def rear_demand(accel, slope=RAMP_SLOPE):
    """Backward-tip demand in degrees: how far the resultant of gravity and
    the inertial force leans from the surface normal the robot stands on.

    Adding atan(slope) to atan(accel/g) is NOT this, and an earlier version
    did exactly that. In the ramp frame the down-slope component is
    accel + g*sin(theta) and the normal component is g*cos(theta); the angle
    between them is what tips the robot. The error was small and conservative
    here - 7.681 against 7.659 degrees at the design acceleration - but it is
    the wrong formula, not a rounded one."""
    theta = math.atan(slope)
    return math.degrees(math.atan2(accel + GRAVITY * math.sin(theta),
                                   GRAVITY * math.cos(theta)))


def accel_for_demand(demand_deg, slope=RAMP_SLOPE):
    """Inverse of rear_demand: the acceleration that produces a given lean."""
    theta = math.atan(slope)
    return (GRAVITY * math.cos(theta) * math.tan(math.radians(demand_deg))
            - GRAVITY * math.sin(theta))


def grip_lean(mu, reach, base):
    """The most lean the drive tyres can put on the robot before they slip, deg.

    An earlier version swept a FIXED share of weight on the driven tyres and
    found the robot tips above an 80 % share. The share is not fixed: pushing
    harder moves weight off the drive wheels onto the casters the robot leans
    toward, so their grip falls as the demand rises. With the far casters off
    the floor - any load left on them takes more off the drive wheels, never
    less - moments about the near casters' contacts give
        N_drive * base = m g cos(theta) reach - m (a + g sin(theta)) h
    and the tyres hold while m (a + g sin(theta)) <= mu N_drive, so
        (a + g sin(theta)) / (g cos(theta)) <= mu reach / (base + mu h).
    That is a lean, the same on every slope. A tip needs reach / h, so the
    tyres fall short by mu h / (base + mu h): below one at any grip while the
    drive axle stands inboard of the casters (base > 0). reach runs from the
    CG to the near contacts, base from the drive axle to them."""
    return math.degrees(math.atan(mu * reach / (base + mu * HEIGHT)))


def row(label, d, height):
    return (f"{label}: margin {d:.3f} mm (computed), "
            f"tip {math.degrees(math.atan2(d, height)):.3f} deg (computed), "
            f"h27 {d / math.tan(math.radians(27)):.3f} mm (computed), "
            f"h32 {d / math.tan(math.radians(32)):.3f} mm (computed)")


def main():
    # Closed-form checks of the hull arithmetic on a symmetric pair, with and
    # without trail.
    a, b = 220.0, HALF_TRACK
    assert math.isclose(margin(DRIVES + [(a, 0), (-a, 0)]),
                        a * b / math.hypot(a, b), abs_tol=1e-10)
    pair = [(a, 0.0), (-a, 0.0)]
    expected = (a - TRAIL) * b / math.hypot(a - TRAIL, b)
    assert math.isclose(margin(contacts(pair, [0, 0])), expected, abs_tol=1e-10)
    assert math.isclose(margin(contacts(pair, [math.pi, math.pi])), expected,
                        abs_tol=1e-10)

    print(f"four casters: {MASS:.3f} kg (computed), CG {HEIGHT:.3f} mm (computed)")
    for label, degrees in (("forward", 0), ("reverse", 180), ("mid-swivel", 90)):
        headings = [math.radians(degrees)] * len(PIVOTS)
        print(row(label, margin(contacts(PIVOTS, headings)), HEIGHT))
    # Opposite swivel senses at reversal; not a kinematic steady turn.
    headings = [math.pi / 2 if x > 0 else -math.pi / 2 for x, _ in PIVOTS]
    print(row("opposed mid-swivel", margin(contacts(PIVOTS, headings)), HEIGHT))
    d4, theta4 = worst_heading(PIVOTS)
    assert math.isclose(d4, abs(P.CASTER_R) - TRAIL, abs_tol=1e-7)
    print(row(f"all-heading worst at {theta4:.3f} deg (computed)", d4, HEIGHT))
    for x in (-5.0, 5.0):
        d, _ = worst_heading(PIVOTS, (x, 0.0))
        print(row(f"CG X {x:+.1f} mm (assumed) worst", d, HEIGHT))
    # Common-heading grid cannot fall below the independent-heading bound.
    for i in range(3600):
        angle = i * math.tau / 3600
        assert margin(contacts(PIVOTS, [angle] * len(PIVOTS))) >= d4 - 1e-7
    print(row("half-track limiting ceiling", HALF_TRACK, HEIGHT))
    h4 = HEIGHT
    assert math.isclose(theta4, 180.0, abs_tol=1e-3), "worst heading moved"
    a_tip = GRAVITY * d4 / h4
    print(f"four casters: worst heading {theta4:.3f} deg (computed) is a "
          f"straight backward tip, which needs {a_tip:.3f} m/s2 (computed) of "
          f"forward acceleration")
    print(f"against the design acceleration of {DESIGN_ACCEL:.2f} m/s2 "
          f"(params.py) that is a factor of {a_tip / DESIGN_ACCEL:.1f}")
    avail = math.degrees(math.atan2(d4, h4))
    print(f"demand at the design acceleration on the steepest ramp: "
          f"{rear_demand(DESIGN_ACCEL):.3f} deg (computed) against "
          f"{avail:.3f} deg available")
    base = abs(P.CASTER_R) - TRAIL     # the drive axle to the rear contacts
    print("the tyres slip before the robot tips: pushing harder moves weight off "
          "the drive wheels onto the rear casters, so their grip falls as the "
          "demand rises. With the front casters off the floor, the most lean the "
          "tyres can give, on any slope:")
    grips = {}
    for mu in (0.6, TRACTION_MU, 1.0, 1.2):
        lean = grip_lean(mu, d4, base)
        grips[mu] = lean
        print(f"  traction {mu:.1f} (assumed): at most {lean:.3f} deg (computed) "
              f"against {avail:.3f} deg, tyres reach {accel_for_demand(lean, 0.0):.3f} "
              f"m/s2 on the level and {accel_for_demand(lean):.3f} on the ramp, "
              f"{'PASSES' if lean < avail else 'TIPS'}")
    print(f"  it closes on the available angle only as traction grows without "
          f"limit: the drive axle stands {base:.0f} mm inboard of the rear contacts")
    # The cap stays, as a limit on what is commanded. Find the cap that keeps a
    # stated margin.
    print("the commanded acceleration stays capped. NOTE the criterion:")
    print("  this divides the AVAILABLE ANGLE, which is not the same as a\n  safety factor on the overturning moment, and it bounds the COMMANDED\n  value - tracking error and overshoot are not modelled here.")
    caps = {}
    for factor in (1.5, 2.0):
        target = avail / factor
        cap = accel_for_demand(target)
        caps[factor] = cap
        print(f"  demand held to {target:.2f} deg ({factor:.1f}x inside the "
              f"angle): commanded acceleration under {cap:.2f} m/s2 (computed)")
    # params.ACCEL_CAP_MS2 is the 1.5x row. deck-load.py reads it from there.
    for line in P.stale(("ACCEL_CAP_MS2", caps[1.5], 0.005)):
        print(line)
    level = min(mu for mu in grips if accel_for_demand(grips[mu], 0.0) >= caps[1.5])
    print(f"against the tyres: on the level they can deliver the {caps[1.5]:.2f} "
          f"m/s2 cap at traction {level:.1f} and above; uphill on the steepest ramp "
          f"they reach only {accel_for_demand(grips[TRACTION_MU]):.3f} m/s2 at "
          f"{TRACTION_MU:.1f}")
    print(f"the motors could deliver far more: 2 x 18 N.m peak over an 86.5 mm "
          f"wheel radius is {2*18/0.0865/MASS:.1f} m/s2 (computed); the tyres, "
          f"not the motors, are what stop that, and the controller has to keep "
          f"its command inside them")

    print("PASS: analytical checks, realized all-heading bounds and heading sweeps")


if __name__ == "__main__":
    main()
