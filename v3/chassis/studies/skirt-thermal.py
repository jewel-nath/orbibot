"""How hot does the inside of the skirt get, and what closes the vent?

Run:  python chassis/studies/skirt-thermal.py    (plain python - no FreeCAD)

This computes the air rise inside the base. It designs no vent and chooses
nothing.

THE FINDING IS A COUPLING, NOT A TEMPERATURE. A chimney needs an opening at
the BOTTOM - deck 1 is cut back at the wheel wells, either side of the drive
axle at the rear, and the air comes up past the tyre between the deck's edge
and the skirt's foot flange - and one at the TOP. The modelled lid (base-lid.md) closes the top, and option A in
skirt-loads.md, which grows deck 1 outboard of the tyre, would close the
foot. Either one alone turns a ventilated box into a sealed one.

WHAT THIS IS. Steady state, hand correlations, one lumped air temperature.
No CFD, no test, no measurement, and no component-level junction temperature.
The film coefficients are a BAND, not a number, and the answer is reported as
a band. It is good for telling a ventilated box from a sealed one, which is
the question actually in front of the design; it is not good for predicting
whether a particular part survives.
"""

import bisect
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


# The heat is power-block.py's and the outline's walk is skirt-loads.py's.
# Neither is retyped here: this study exists because nobody had multiplied
# them together.
pb = _study("power-block")
sl = _study("skirt-loads")
bl = _study("base-lid")

INSIDE_HOTEL, DRIVER_LOSS = pb.skirt_heat()
HEAT_W = INSIDE_HOTEL + DRIVER_LOSS

AMBIENT_C = 25.0          # an office. Not a specification - nobody has set one
PETG_SOFTEN_C = 80.0      # glass transition, the figure print-plan.py uses
PC_INTAKE_C = 35.0        # what a mini PC wants at its inlet; ASSUMED

# Air at about 300 K.
RHO, CP, G = 1.18, 1005.0, 9.81
DISCHARGE = 0.6           # sharp-edged opening, the usual value; ASSUMED

# Natural-convection film coefficients, W/m2K, including radiation at e ~ 0.9.
# A band because that is what a hand correlation gives: the low end is still
# air against a small temperature difference, the high end a well-developed
# plume. Anything quoted from here carries both.
H_INSIDE = (5.0, 9.0)
H_OUTSIDE = (8.0, 13.0)

PETG_K = 0.20             # W/mK
ALU_K = 167.0             # 6061-T6


GRID = 0.5                # mm, the cell the wells' open area is summed on
Z_STEP = 0.5              # mm, between the planes the inlet is taken at

# THE INLET'S PLANES, ASSUMED. Air passes each well as a duct from deck 1's
# underside to its top, where the foot flange hangs over it, so the narrowest
# section over that height governs: no credit for air spreading sideways
# between planes. Below deck 1 the space between the guard's blocks is open
# to the whole underside inboard as well as from below, so it is not taken
# as part of the duct. Every closer is cut at the same plane, at each of
# params.SLOT_SETTINGS.
INLET_Z = (P.DECK_Z, P.SKIRT_Z0)

TYRE_IN = P.TRACK / 2.0 - P.TYRE_W / 2.0     # the tyre's inboard face, |Y|
TYRE_OUT = P.TRACK / 2.0 + P.TYRE_W / 2.0    # and its outboard face

# The guard's wall in the well, as build/v3/rear_guard.py draws it: from
# REAR_GUARD_WALL_Y out to a printed fit inside the skirt wall, between the
# well's ends less a printed fit at each, up to REAR_GUARD_LEDGE_GAP under
# the foot flange, and pocketed round the end cover grown by WELL_GAP with
# the axle at the top of its slot.
GUARD_Y = (P.REAR_GUARD_WALL_Y, P.REAR_GUARD_Y[1] - D.PETG_FIT_MM)
GUARD_HALF_X = P.WELL_X - D.PETG_FIT_MM
GUARD_TOP = P.SKIRT_Z0 - P.REAR_GUARD_LEDGE_GAP

# What stands in a well, in the order each is taken out.
CLOSERS = ("tyre", "inboard", "cover", "guard")


def _chord(r, h):
    """Half the chord a circle of radius r cuts at h from its centre."""
    return math.sqrt(r * r - h * h) if r > abs(h) else 0.0


def cover_r(d):
    """The motor's outboard end cover's radius at d past the tyre's outboard
    face, the larger at a step; 0 off it. params.motor_inboard_r's rule on
    params.motor_cap_profile, which has no such function of its own."""
    pts = P.motor_cap_profile()[1:-1]
    best = 0.0
    for (d0, r0), (d1, r1) in zip(pts, pts[1:]):
        if d0 <= d <= d1:
            r = (max(r0, r1) if d1 == d0
                 else r0 + (r1 - r0) * (d - d0) / (d1 - d0))
            best = max(best, r)
    return best


_POCKET = {}


def pocket_r(d, step=0.02):
    """The guard wall's pocket's radius at d past the tyre's outboard face:
    the cover grown by WELL_GAP reaches WELL_GAP past every point of it."""
    if d not in _POCKET:
        g, n = P.WELL_GAP, int(round(P.WELL_GAP / step))
        at = [d + i * step for i in range(-n, n + 1)]
        at += [a for a, _r in P.motor_cap_profile() if abs(a - d) <= g]
        _POCKET[d] = max(
            [cover_r(a) + math.sqrt(max(0.0, g * g - (a - d) ** 2))
             for a in at if 0.0 <= a <= P.MOTOR_CAP_L] or [0.0])
    return _POCKET[d]


_ROWS = {}


def _rows(inset):
    """One wheel well's plan inside the outline `inset` mm in from its outer
    face, as {row's |Y|: sorted |X - AXLE_X| of each GRID cell}: where deck
    1 is cut away (skirt-loads.py's well). Summed on the well's own shape,
    which runs into a rear corner's arc, so its depth is not one figure."""
    if inset not in _ROWS:
        rows = {}
        x = P.AXLE_X - P.WELL_X + GRID / 2.0
        while x < P.AXLE_X + P.WELL_X:
            half = P.half_width(x, inset)
            y = P.WELL_Y + GRID / 2.0
            while half is not None and y < half:
                if sl.in_well(x, y):
                    rows.setdefault(y, []).append(abs(x - P.AXLE_X))
                y += GRID
            x += GRID
        _ROWS[inset] = dict((y, sorted(ds)) for y, ds in rows.items())
    return _ROWS[inset]


def section(z, dz, closers=CLOSERS, inset=P.SKIRT_LAND):
    """Both wheel wells' open section at height z, mm2, with the axle dz
    above AXLE_Z: the well inside the outline `inset` mm in, less each of
    `closers` that stands there at z. The tyre, the motor's inboard end and
    its outboard end cover are each a chord at z of their radius at that
    |Y|; the guard's wall is closed up to its top, and its pocket open where
    the cover does not fill it. All are centred on AXLE_X."""
    axle = P.AXLE_Z + dz
    cells = 0
    for y, ds in _rows(inset).items():
        c = 0.0
        if "tyre" in closers and TYRE_IN <= y <= TYRE_OUT:
            c = _chord(P.TYRE_D / 2.0, z - axle)
        if "inboard" in closers and y < TYRE_IN:
            c = max(c, _chord(P.motor_inboard_r(TYRE_IN - y), z - axle))
        if "cover" in closers and y > TYRE_OUT:
            c = max(c, _chord(cover_r(y - TYRE_OUT), z - axle))
        cells += len(ds) - bisect.bisect_right(ds, c)
        if ("guard" in closers and z <= GUARD_TOP
                and GUARD_Y[0] <= y <= GUARD_Y[1]):
            lo = max(c, _chord(pocket_r(y - TYRE_OUT),
                               z - P.REAR_GUARD_AXLE_Z))
            if GUARD_HALF_X > lo:
                cells -= (bisect.bisect_right(ds, GUARD_HALF_X)
                          - bisect.bisect_right(ds, lo))
    return 2.0 * cells * GRID * GRID


def narrowest(dz, closers=CLOSERS):
    """The wells' narrowest section over INLET_Z with the axle dz above
    AXLE_Z, as (mm2, the height it is at)."""
    n = int(round((INLET_Z[1] - INLET_Z[0]) / Z_STEP))
    return min((section(INLET_Z[0] + k * Z_STEP, dz, closers),
                INLET_Z[0] + k * Z_STEP) for k in range(n + 1))


def geometry():
    """Every area this needs, from params.py and the studies that own them.

    THE INLET. Where deck 1 is cut back for a wheel well, the air comes up
    between the deck's edge and the skirt's foot flange, which hangs over the
    well as it runs round the whole outline - and the tyre, its motor's two
    ends and the rear guard's wall stand in it. Taken at each slot setting
    as the narrowest section over INLET_Z; "inlet" is the least of them, the
    setting worst for heat, and every figure that takes one inlet takes it."""
    height = P.SKIRT_Z1 - P.SKIRT_Z0
    perimeter = sum(p[3] for p in sl.walk(0.0))
    wall_mm2 = perimeter * height

    # Inside the wall, which is what the lid would have to cover.
    inside_mm2 = P.outline_area(P.SKIRT_T)

    open_foot_mm = sum(p[3] for p in sl.walk(0.0) if not sl.on_deck(p[0], p[1]))
    gap_deep = P.half_width(P.AXLE_X, P.SKIRT_LAND) - P.WELL_Y
    by_setting = dict((name, narrowest(dz)) for name, dz in P.SLOT_SETTINGS)
    worst = min(by_setting, key=lambda name: by_setting[name][0])
    inlet_mm2, z_at = by_setting[worst]
    dz = dict(P.SLOT_SETTINGS)[worst]
    # What each closer takes at that plane, each after the ones before it.
    steps = [section(z_at, dz, CLOSERS[:k]) for k in range(len(CLOSERS) + 1)]
    taken = dict(zip(CLOSERS, (a - b for a, b in zip(steps, steps[1:]))))
    unguarded_mm2 = narrowest(dz, CLOSERS[:-1])[0]
    # Deck 1 inside the wall, which conducts the heat through its own sheet.
    deck_mm2 = inside_mm2 - section(P.DECK_Z, 0.0, (), P.SKIRT_T)

    # THE OUTLET. base-lid.py owns what is open to the sky; Deck2 fills the
    # lid's central opening.
    outlet_mm2 = inside_mm2 - bl.DECK2_MM2 if hasattr(bl, "DECK2_MM2") \
        else inside_mm2 - P.DECK2_XY ** 2
    return dict(height=height, perimeter=perimeter, wall=wall_mm2,
                inside=inside_mm2, open_foot=open_foot_mm, gap=gap_deep,
                inlet=inlet_mm2, by_setting=by_setting, worst=worst,
                inlet_z=z_at, well=steps[0], taken=taken,
                unguarded=unguarded_mm2, guards=unguarded_mm2 - inlet_mm2,
                outlet=outlet_mm2, deck=deck_mm2)


def stack_k(inlet_mm2, outlet_mm2, height_mm):
    """The stack's heat flow per K^1.5 of rise, W: two openings in series
    give an effective area, and with either missing there is no loop."""
    if inlet_mm2 <= 0 or outlet_mm2 <= 0:
        return 0.0
    a_in, a_out = inlet_mm2 / 1e6, outlet_mm2 / 1e6
    a_eff = 1.0 / math.sqrt(1.0 / a_in ** 2 + 1.0 / a_out ** 2)
    # dT = W / (rho cp Q) and Q = Cd A sqrt(2 g h dT / T) give W = k dT^(3/2).
    return RHO * CP * DISCHARGE * a_eff * math.sqrt(
        2 * G * (height_mm / 1000.0) / (AMBIENT_C + 273.15))


def vented_rise(inlet_mm2, outlet_mm2, height_mm, watts):
    """Air temperature rise when buoyancy drives a flow through the box.

    Stack effect: the warm column inside is lighter than the air outside, so it
    leaves at the top and is replaced at the bottom. The flow depends on the
    rise and the rise depends on the flow, so solve the pair. With one of the
    openings missing there is no loop and no answer, which is the whole point
    of this study.
    """
    k = stack_k(inlet_mm2, outlet_mm2, height_mm)
    return (watts / k) ** (2.0 / 3.0) if k else None


def conductance(surfaces):
    """What the surfaces conduct away with no flow, W/K, at the film band's
    (high, low) end. Three resistances in series per surface - inside film,
    the wall itself, outside film - and the surfaces in parallel."""
    out = []
    for h_in, h_out in ((H_INSIDE[1], H_OUTSIDE[1]), (H_INSIDE[0], H_OUTSIDE[0])):
        total = 0.0
        for area_mm2, thick_mm, k in surfaces:
            a = area_mm2 / 1e6
            if a > 0:
                total += 1.0 / (1.0 / (h_in * a)
                                + (thick_mm / 1000.0) / (k * a)
                                + 1.0 / (h_out * a))
        out.append(total)
    return out[0], out[1]


def sealed_rise(surfaces, watts):
    """Air temperature rise with no flow: in through the wall and away.
    Returned as a (low, high) band from the film-coefficient band."""
    hi_c, lo_c = conductance(surfaces)
    return watts / hi_c, watts / lo_c


def surfaces(g, lid_mm2):
    """What the heat conducts out through: the skirt wall, deck 1 through
    its own sheet, and `lid_mm2` of lid."""
    return [(g["wall"], P.SKIRT_T, PETG_K), (g["deck"], P.DECK_T, ALU_K),
            (lid_mm2, P.LID_T, PETG_K)]


def sealed_band(g):
    """The sealed bound for this box, as (low, high) K: the skirt wall, deck
    1 through its own sheet, and a lid over the opening, at HEAT_W."""
    return sealed_rise(surfaces(g, g["outlet"]), HEAT_W)


def combined_rise(inlet_mm2, outlet_mm2, height_mm, watts, walls):
    """Both paths at once, as (low, high) K: the stack through the openings
    and the walls' conduction, at one lumped air temperature and the same
    film band, so W = k dT^1.5 + C dT. Neither bound includes the other."""
    k = stack_k(inlet_mm2, outlet_mm2, height_mm)
    out = []
    for c in conductance(walls):
        lo, hi = 0.0, watts / c if c else (watts / k) ** (2.0 / 3.0)
        for _ in range(60):
            mid = (lo + hi) / 2.0
            if k * mid ** 1.5 + c * mid > watts:
                hi = mid
            else:
                lo = mid
        out.append((lo + hi) / 2.0)
    return out[0], out[1]


def main():
    g = geometry()
    print("")
    print("=" * 72)
    print("  HEAT IN THE SKIRT, AND THE TWO HOLES THAT CARRY IT AWAY")
    print("=" * 72)
    print("  heat inside        %.0f W  =  %.0f W of hotel load in there"
          % (HEAT_W, INSIDE_HOTEL))
    print("                     + %.0f W of driver loss   (power-block.py)"
          % DRIVER_LOSS)
    print("  ambient            %.0f C assumed - nobody has set one"
          % AMBIENT_C)
    print("")
    print("  skirt wall         %.0f mm round x %.0f tall = %.0f cm2, %.0f mm PETG"
          % (g["perimeter"], g["height"], g["wall"] / 100.0, P.SKIRT_T))
    print("  plan inside        %.0f cm2" % (g["inside"] / 100.0))
    print("")
    print("  INLET, at the foot   the wheel wells, X %.0f..%.0f either side:"
          % (P.AXLE_X - P.WELL_X, P.AXLE_X + P.WELL_X))
    print("                       %.0f mm of the outline with no deck under"
          % g["open_foot"])
    print("                       it, open from deck 1's edge to the foot")
    print("                       flange, %.0f mm at the axle and less round"
          % g["gap"])
    print("                       the rear corner: %.0f cm2 of well, both."
          % (g["well"] / 100.0))
    print("                       Air must pass the whole well, so it is the")
    print("                       narrowest section from deck 1's underside,")
    print("                       Z %.0f, to its top, Z %.0f (ASSUMED), every"
          % INLET_Z)
    print("                       closer cut at the same plane, with the axle")
    print("                       at each slot setting (ASSUMED: where it is")
    print("                       set is not known until the wheel is fitted):")
    for name, _dz in P.SLOT_SETTINGS:
        area, z = g["by_setting"][name]
        print("                         %-7s %5.1f cm2 at Z %g%s"
              % (name, area / 100.0, z,
                 "   <- governs" if name == g["worst"] else ""))
    print("                       closed at the %s setting's Z %g, a side:"
          % (g["worst"], g["inlet_z"]))
    for label, key in (("the %.0f mm tyre" % P.TYRE_W, "tyre"),
                       ("the motor's inboard end", "inboard"),
                       ("its outboard end cover", "cover"),
                       ("the rear guard's band", "guard")):
        print("                         %-24s %5.1f cm2"
              % (label, g["taken"][key] / 200.0))
    print("                       -> %.0f cm2 at the %s, worst for heat, and"
          % (g["inlet"] / 100.0, g["worst"]))
    print("                       every figure below takes it; %.0f there"
          % (g["unguarded"] / 100.0))
    print("                       without the guards. Open: the gaps round the")
    print("                       tyre, both motor ends and the guard, and the")
    print("                       pocket's shell round the cover where the")
    print("                       cover does not fill it. The guard's %.0f mm"
          % P.REAR_GUARD_LEDGE_GAP)
    print("                       ledge under the foot flange opens its band")
    print("                       only above its top, Z %.0f, so it never"
          % GUARD_TOP)
    print("                       widens the narrowest plane.")
    print("  OUTLET, at the top   %.0f cm2 open to the sky (base-lid.py)"
          % (g["outlet"] / 100.0))
    print("  stack height         %.0f mm" % g["height"])
    print("  discharge            %.1f, a sharp-edged opening's usual value"
          % DISCHARGE)
    print("                       (ASSUMED: nothing here measures it)")

    print("")
    print("-" * 72)
    print("  WITHOUT THE LID: both holes open, so it is a chimney")
    print("-" * 72)
    rise = vented_rise(g["inlet"], g["outlet"], g["height"], HEAT_W)
    print("  air rise           %.1f K  ->  %.0f C inside a %.0f C room"
          % (rise, AMBIENT_C + rise, AMBIENT_C))
    print("                     by the stack alone, at the %s setting's inlet;"
          % g["worst"])
    for name, _dz in P.SLOT_SETTINGS:
        if name != g["worst"]:
            print("                     %.1f K at the %s's %.0f cm2"
                  % (vented_rise(g["by_setting"][name][0], g["outlet"],
                                 g["height"], HEAT_W), name,
                     g["by_setting"][name][0] / 100.0))
    print("  against            PETG softens at %.0f C, a mini PC wants its"
          % PETG_SOFTEN_C)
    print("                     intake under about %.0f C (assumed)"
          % PC_INTAKE_C)

    # Everything that could close it, and the sealed bound if anything does.
    lo, hi = sealed_band(g)

    print("")
    print("-" * 72)
    print("  SEALED: no flow, heat leaves through the walls only")
    print("-" * 72)
    print("  surfaces           wall %.0f cm2 PETG + deck %.0f cm2 6061"
          % (g["wall"] / 100.0, g["deck"] / 100.0))
    print("                     + a lid of %.0f cm2" % (g["outlet"] / 100.0))
    print("  air rise           %.0f to %.0f K  ->  %.0f to %.0f C"
          % (lo, hi, AMBIENT_C + lo, AMBIENT_C + hi))
    print("  ! the band is the film coefficients, %.0f-%.0f W/m2K inside and"
          % H_INSIDE)
    print("    %.0f-%.0f outside. A hand correlation does not do better."
          % H_OUTSIDE)

    print("")
    print("-" * 72)
    print("  WHAT EACH PROPOSED CHANGE DOES TO THE CHIMNEY")
    print("-" * 72)
    print("  %-38s %-16s %s" % ("change", "inlet / outlet", "air rise"))
    for label, inlet, outlet in (
            ("no lid", g["inlet"], g["outlet"]),
            ("the lid, as modelled", g["inlet"], 0.0),
            ("foot closed, skirt-loads.md option A", 0.0, g["outlet"]),
            ("both", 0.0, 0.0)):
        r = vented_rise(inlet, outlet, g["height"], HEAT_W)
        print("  %-38s %5.0f / %-8.0f %s"
              % (label, inlet / 100.0, outlet / 100.0,
                 "%.1f K" % r if r else "no stack - under %.0f to %.0f K"
                 % (lo, hi)))
    print("")
    print("  ! the last three rows are BOUNDED by the sealed case, not equal")
    print("    to it. One opening left still exchanges air, both ways through")
    print("    the same hole - weakly, and by nothing this models.")
    # With the lid off the box loses its lid's conduction as well.
    both_lo, both_hi = combined_rise(g["inlet"], g["outlet"], g["height"],
                                     HEAT_W, surfaces(g, 0.0))
    if rise < lo:
        print("    So they sit somewhere between %.1f K and %.0f-%.0f, and which"
              % (rise, lo, hi))
        print("    end is a question a hand correlation cannot answer.")
    else:
        print("    And the open top's %.1f K is itself inside the sealed band,"
              % rise)
        print("    %.0f-%.0f K: through the inlet left at the foot, the stack"
              % (lo, hi))
        print("    alone is no clear gain on the walls alone. Each bound leaves")
        print("    out the other path. Both at once - the stack, and the walls")
        print("    with no lid on - at the same film band: %.0f to %.0f K."
              % (both_lo, both_hi))
    print("")
    print("  Neither change was proposed for thermal reasons. A chimney needs an")
    print("  opening at BOTH ends, and the modelled lid closes the top one.")

    print("")
    print("  NOT DECIDED HERE, and not a design: no vent is drawn, no fan is")
    print("  selected, no ambient is specified and no component is checked at")
    print("  its own junction. What this says is that the modelled base, lid")
    print("  on, is not a chimney. decisions.py, ADR-0014: the owner chose a")
    print("  %s to reopen it; vent-options.md prices the ways out."
          % D.COOLING)
    print("=" * 72)


if __name__ == "__main__":
    main()
