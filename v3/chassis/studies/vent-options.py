"""The lid closed the chimney. What does reopening it cost?

Run:  python chassis/studies/vent-options.py    (plain python - no FreeCAD)

skirt-thermal.py computed the rise and said, in its own closing lines, that it
designs no vent and chooses nothing. The lid was built on 2026-09-22 and the
seat the same day, so the case that study called "sealed" is now the CAD. This
prices the ways back out. It still chooses nothing.

Three are on the table and nobody has costed any of them: a vent in the lid, a
louvre in the skirt wall, a fan. This is to branch-protection/power-block what
pack-architecture.py was to them - the ways out named and never priced.

WHAT THIS INHERITS. Every number comes from skirt-thermal.py: the heat, the
geometry, the stack solver, the sealed bound and the two run in parallel.
Nothing is retyped, so a
change to the film-coefficient band or to the heat moves both studies at once.
The band is a BAND, and every figure here carries it.

WHAT THIS IS NOT. No CFD, no test, no measurement, no component junction
temperature, no dust or ingress rating, no acoustic figure, and no ambient
specification - there still is none. A vent area is not a vent: no louvre
pitch, blade angle, free-area ratio, screen or filter is designed, and a
screen alone can take half the free area back.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import decisions as D


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


st = _study("skirt-thermal")

G = st.geometry()
WATTS = st.HEAT_W
AMBIENT = st.AMBIENT_C

# What a vent would be cut into. The lid follows the outer rim, so its own
# area is larger than the opening it closed; the opening is what a vent
# reopens, and the plate is what there is to cut.
OPENING_MM2 = G["outlet"]

# Where a louvre could sit in the wall, as a height above the foot inlet.
# The ToF ring's windows are at TOF_Z and a louvre cannot share that band.
LOUVRE_Z = (240.0, 230.0, 210.0)

# Air, as skirt-thermal has it. Imported rather than restated.
RHO, CP = st.RHO, st.CP

# A small axial fan's own draw, W. ASSUMED - no fan is selected, and this is
# here because a fan is not free: it adds to the load it is clearing.
FAN_W = 1.5


def vent_for(rise_k, inlet_mm2, height_mm, watts):
    """The outlet area that would give this rise, or None if unreachable.

    Inverts skirt-thermal's stack solver. Two openings in series can never
    beat the smaller of them, so past a point no outlet is big enough and
    this returns None - which is the finding, not a failure.
    """
    k = watts / rise_k ** 1.5
    a_eff = k / (RHO * CP * st.DISCHARGE * math.sqrt(
        2 * st.G * (height_mm / 1000.0) / (AMBIENT + 273.15)))
    a_in = inlet_mm2 / 1e6
    if a_eff >= a_in:
        return None
    # 1/a_eff^2 = 1/a_in^2 + 1/a_out^2
    return 1e6 / math.sqrt(1.0 / a_eff ** 2 - 1.0 / a_in ** 2)


def fan_flow(rise_k, watts):
    """Volume flow for a forced rise, m3/h and CFM. dT = W / (rho cp Q)."""
    q = watts / (RHO * CP * rise_k)          # m3/s
    return q * 3600.0, q * 2118.88


def main():
    sealed_lo, sealed_hi = st.sealed_band(G)
    open_rise = st.vented_rise(G["inlet"], OPENING_MM2, G["height"], WATTS)
    ceiling = st.vented_rise(G["inlet"], 1e12, G["height"], WATTS)

    print("")
    print("=" * 72)
    print("  WHAT IT COSTS TO REOPEN THE LOOP THE LID CLOSED")
    print("=" * 72)
    print("  heat inside        %.0f W, ambient %.0f C assumed (no spec)"
          % (WATTS, AMBIENT))
    spread = sorted(a for a, _z in G["by_setting"].values())
    print("  the box today      inlet %.0f cm2 at the foot, outlet ZERO"
          % (G["inlet"] / 100.0))
    print("                     (%.0f to %.0f over the axle's slot, the %s"
          % (spread[0] / 100.0, spread[-1] / 100.0, G["worst"]))
    print("                     setting worst for heat and taken here; the")
    print("                     rear guards close %.0f cm2 of the %.0f the"
          % (G["guards"] / 100.0, G["unguarded"] / 100.0))
    print("                     wells would leave there without them)")
    print("                     -> no stack, bounded by %.0f to %.0f K"
          % (sealed_lo, sealed_hi))
    print("                     -> %.0f to %.0f C, and PETG softens at %.0f"
          % (AMBIENT + sealed_lo, AMBIENT + sealed_hi, st.PETG_SOFTEN_C))

    print("")
    print("-" * 72)
    print("  FIRST: THE INLET IS THE BOTTLENECK")
    print("-" * 72)
    print("  the foot gap is %.0f cm2 and the top the lid closes is %.0f -"
          % (G["inlet"] / 100.0, OPENING_MM2 / 100.0))
    print("  %.0f times it. Two openings in series can never beat the"
          % (OPENING_MM2 / G["inlet"]))
    print("  smaller, so an INFINITE outlet over this inlet gives %.1f K"
          % ceiling)
    print("  against the %.1f K the fully open top gives, by the stack"
          % open_rise)
    print("  alone. The whole %.0f cm2 is worth %s."
          % (OPENING_MM2 / 100.0, "under 0.1 K" if open_rise - ceiling < 0.1
             else "%.1f K" % (open_rise - ceiling)))
    print("")
    print("  ! SO THE STACK'S VENTILATION IS NOT THE LID'S TO GIVE. It is")
    print("    the foot's, and the lid only has to not block it. Whatever a")
    print("    vent is worth below, the foot caps it, not the vent's own area.")

    print("")
    print("-" * 72)
    print("  OPTION 1: A VENT IN THE LID")
    print("-" * 72)
    print("  read against the sealed band, %.0f to %.0f K, the walls alone"
          % (sealed_lo, sealed_hi))
    print("  with no flow, and the %.1f K the whole open top gives by the"
          % open_rise)
    print("  stack alone. Neither bound includes the other path, so each row")
    print("  also carries both at once: the stack, and the walls with the")
    print("  lid less the vent, at the same film band.")
    print("")
    print("  %8s %8s %8s  %-14s %s" % ("vent", "of the", "stack", "both paths",
                                       "stack alone"))
    print("  %8s %8s %8s  %-14s %s" % ("cm2", "opening", "alone K", "K",
                                       "against the band"))
    rows = []
    for cm2 in (25, 50, 100, 150, 200, 300, 500, 1000):
        area = cm2 * 100.0
        r = st.vented_rise(G["inlet"], area, G["height"], WATTS)
        both = st.combined_rise(G["inlet"], area, G["height"], WATTS,
                                st.surfaces(G, OPENING_MM2 - area))
        rows.append((cm2, both))
        if r >= sealed_hi:
            verdict = "above it"
        elif r >= sealed_lo:
            verdict = "inside it"
        else:
            verdict = "%.0f K under its low end" % (sealed_lo - r)
        print("  %8.0f %7.1f%% %8.1f  %4.1f to %-6.1f %s"
              % (cm2, 100.0 * area / OPENING_MM2, r, both[0], both[1], verdict))
    open_both = st.combined_rise(G["inlet"], OPENING_MM2, G["height"], WATTS,
                                 st.surfaces(G, 0.0))
    print("  %8s %7.0f%% %8.1f  %4.1f to %-6.1f %s"
          % ("no lid", 100.0, open_rise, open_both[0], open_both[1],
             "inside it" if sealed_lo <= open_rise < sealed_hi else ""))
    print("  %8s %8s %8s  %4.1f to %-6.1f %s"
          % ("sealed", "0.0%", "-", sealed_lo, sealed_hi, "the band itself"))
    print("")
    # Where the curve turns, by the stack alone: below the first area a vent
    # does no better than the sealed bound's low end; past the second it is
    # within a kelvin of what the inlet allows at all.
    knee_lo = vent_for(sealed_lo, G["inlet"], G["height"], WATTS)
    knee_hi = vent_for(ceiling + 1.0, G["inlet"], G["height"], WATTS)
    # The least vent whose stack alone beats even the band's high end, the
    # worst the closed box might do.
    beats_hi = vent_for(sealed_hi, G["inlet"], G["height"], WATTS)
    smallest, (first_lo, first_hi) = rows[0]
    every = all(lo < sealed_lo and hi < sealed_hi for _cm2, (lo, hi) in rows)
    coolest, (cool_lo, cool_hi) = min(rows, key=lambda row: row[1][0])
    if knee_lo is not None:
        print("  ! THE STACK ALONE'S KNEE IS %.0f TO %.0f cm2. Below about %.0f"
              % (knee_lo / 100.0, knee_hi / 100.0, knee_lo / 100.0))
        print("    the stack alone is worth less than the sealed bound's own")
        print("    low end; past %.0f it is within 1 K of the inlet's own"
              % (knee_hi / 100.0))
        print("    ceiling and the extra area is spent on nothing.")
    else:
        print("  ! THE STACK-ONLY BOUND NEVER FALLS BELOW THE WALLS-ONLY LOW")
        print("    END. The inlet's own ceiling, %.1f K under an infinite"
              % ceiling)
        print("    outlet, is above the sealed band's %.0f K. Stack alone, from"
              % sealed_lo)
        print("    %.0f cm2 a vent beats the band's bad end, %.0f K, and past %.0f"
              % (beats_hi / 100.0, sealed_hi, knee_hi / 100.0))
        print("    the rise is within 1 K of the ceiling.")
    print("  ! NEITHER BOUND INCLUDES THE OTHER PATH. Run in parallel at the")
    if every:
        print("    same film band, every vent here beats sealing end for end:")
        print("    %.0f cm2 by %.1f K at the band's low end and %.1f at its high."
              % (smallest, sealed_lo - first_lo, sealed_hi - first_hi))
    else:
        print("    same film band, not every vent here beats sealing end for")
        print("    end.")
    print("    The coolest row is %.0f cm2, %.1f to %.1f K: past it the lid's"
          % (coolest, cool_lo, cool_hi))
    print("    conduction lost to a larger vent outweighs what the extra area")
    print("    carries, and with no lid at all it is %.1f to %.1f K. One"
          % open_both)
    print("    lumped air temperature and the same film band: where the box")
    print("    really sits, only a measurement says.")
    print("")
    print("  The same question the other way round - pick a rise, read the")
    print("  area the stack alone takes:")
    print("")
    # The sealed band's ends among steps down past the inlet's ceiling,
    # which no outlet can beat, hottest first.
    for target in sorted((sealed_hi, sealed_lo, ceiling + 2.0, ceiling + 1.0,
                          ceiling + 0.5, ceiling - 0.2), reverse=True):
        a = vent_for(target, G["inlet"], G["height"], WATTS)
        if a is None:
            print("  %6.1f K   NO AREA REACHES IT" % target)
        else:
            print("  %6.1f K %8.0f cm2  (%.1f%% of the opening)"
                  % (target, a / 100.0, 100.0 * a / OPENING_MM2))
    print("  the inlet's own ceiling is %.1f K, and no outlet can beat it."
          % ceiling)
    print("")
    refused = 35.0         # cm2, ADR-0009's LiDAR hole, refused
    # The range a vent is worth having in by the stack alone: from where it
    # beats the sealed band's low end, or failing that its high end, to the
    # knee's top.
    worth = knee_lo if knee_lo is not None else beats_hi
    print("  WHAT IT COSTS: sky in the compartment the lid exists to close.")
    print("  ADR-0009 refused %.0f cm2 of it to keep the pedestal's host, so"
          % refused)
    print("  the stack alone's %.0f to %.0f is %.0f to %.0f times a cost"
          % (worth / 100.0, knee_hi / 100.0, worth / 100.0 / refused,
             knee_hi / 100.0 / refused))
    print("  already refused once - and the lid is the one surface a person")
    print("  looks down onto, which is ADR-0002's subject and not this")
    print("  study's.")

    print("")
    print("-" * 72)
    print("  OPTION 2: A LOUVRE IN THE SKIRT WALL")
    print("-" * 72)
    print("  A louvre sits BELOW the top, so the stack is shorter. Rise goes")
    print("  as the cube root of height, which is a weak dependence.")
    print("")
    print("  %8s %8s %12s %12s" % ("at Z", "stack", "200 cm2", "300 cm2"))
    for z in LOUVRE_Z:
        h = z - P.SKIRT_Z0
        r200 = st.vented_rise(G["inlet"], 20000.0, h, WATTS)
        r300 = st.vented_rise(G["inlet"], 30000.0, h, WATTS)
        print("  %8.0f %7.0f %11.1f K %11.1f K" % (z, h, r200, r300))
    print("  %8s %7.0f %11.1f K %11.1f K"
          % ("lid", G["height"],
             st.vented_rise(G["inlet"], 20000.0, G["height"], WATTS),
             st.vented_rise(G["inlet"], 30000.0, G["height"], WATTS)))
    print("")
    low = min(LOUVRE_Z)
    cost = (st.vented_rise(G["inlet"], 20000.0, low - P.SKIRT_Z0, WATTS)
            - st.vented_rise(G["inlet"], 20000.0, G["height"], WATTS))
    print("  ! DROPPING THE OUTLET TO Z %.0f COSTS %.1f K at 200 cm2. What"
          % (low, cost))
    print("    rules a louvre is what else is in that wall: the ToF ring's %d"
          % len(P.TOF_RING))
    print("    windows at Z %.0f, the LiDAR waist slot, and the seam strips"
          % P.TOF_Z)
    print("    that lap %.0f mm past every seam. None is modelled here."
          % P.SKIRT_LAP)
    print("  AND IT LETS DUST IN AT HEIGHT, onto deck 1, where a vent in a")
    print("  horizontal lid lets it fall in and a louvre can be angled to")
    print("  shed it. Neither is designed and neither is rated.")

    print("")
    print("-" * 72)
    print("  OPTION 3: A FAN")
    print("-" * 72)
    print("  Forced flow does not care about the stack. dT = W / (rho cp Q).")
    print("")
    print("  %10s %12s %10s" % ("air rise", "m3/h", "CFM"))
    for target in (10.0, 15.0, 20.0, 25.0):
        m3h, cfm = fan_flow(target, WATTS + FAN_W)
        print("  %8.0f K %11.1f %10.1f" % (target, m3h, cfm))
    print("")
    print("  ! THESE ARE SMALL. A 40 mm fan is rated near 10 CFM and an")
    print("    80 mm near 30, both FREE AIR - through an opening they give")
    print("    less, by an amount their own curve sets and nothing here")
    print("    models. The %.1f W assumed above is added to the load first,"
          % FAN_W)
    print("    because a fan clears its own heat before anything else.")
    print("  AND A FAN STILL NEEDS THE HOLES. It moves air between two")
    print("  openings; with one of them shut it stirs the box and pumps")
    print("  nothing. Every row above assumes the foot gap stays open.")
    if D.COOLING_PRESSURISED:
        unguarded = G["unguarded"]
        print("  ! BLOWING IN, THE FOOT GAP IS THE FAN'S OUTLET, and with the")
        print("    axle at the %s of its slot the rear guards close %.0f of"
              % (G["worst"], G["guards"] / 100.0))
        print("    the %.0f cm2 it would be without them, leaving %.0f. The flow"
              % (unguarded / 100.0, G["inlet"] / 100.0))
        print("    a rise needs does not change; the outlet's own share of the")
        print("    pressure that pushes it goes as one over its area squared,")
        print("    %.1f times what it would be without them. What that costs in"
              % ((unguarded / G["inlet"]) ** 2))
        print("    flow only the fan's curve says, and no fan, filter or grille")
        print("    is selected.")

    print("")
    print("-" * 72)
    print("  AND IF THE FOOT CLOSES TOO")
    print("-" * 72)
    print("  skirt-loads.md option A grows deck 1 outboard of the tyre and")
    print("  closes the foot. It was proposed for load, not for heat.")
    print("")
    print("  ! IT WOULD TAKE THE INLET, WHICH IS THE ONE THAT MATTERS. A")
    print("    vent in the lid with no inlet is not a loop, a louvre high in")
    print("    the wall with no inlet is not a loop, and a fan across one")
    print("    hole is not a loop. Every option on this page would then need")
    print("    a NEW inlet cut somewhere else, and none is proposed.")
    print("  So the two changes are not independent, which is what")
    print("  skirt-thermal.py found and this does not improve on.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  This chooses nothing. decisions.py, ADR-0014: the owner chose a")
    print("  %s%s." % (D.COOLING, ", blowing in so the foot gap is the outlet"
                       if D.COOLING_PRESSURISED else ""))
    print("  Nothing is selected: no fan, no area, no position, no screen, no")
    print("  filter and no ambient.")
    print("  A vent AREA is not a vent. Free-area ratio, louvre pitch and")
    print("  blade angle, a dust screen and an ingress rating all take some")
    print("  of it back, and a screen alone can take half.")
    print("  No component is checked at its own junction. The mini PC's")
    print("  %.0f C intake in skirt-thermal.py is assumed, not filed."
          % st.PC_INTAKE_C)
    print("  The sealed bound is a BAND, %.0f to %.0f K, and every"
          % (sealed_lo, sealed_hi))
    print("  verdict above is read against it, not against a number.")
    print("=" * 72)


if __name__ == "__main__":
    main()
