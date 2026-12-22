# FROZEN with v2. chassis/studies/skirt-loads.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=443720dffa20
# See build/v2/README.md.
"""What a skirt panel has to carry, and what holds it over a wheel well.

shell-splitting.md found on 2026-09-18 that the foot flange does not close:
41 to 44 per cent of each side panel's foot has no deck under it, because the
wheel wells are there. It laid out three ways to answer that and chose none,
which was right - but it put no number against any of them, and a choice
between three options with no numbers is not a choice.

This puts numbers on them. It does NOT choose, and it does not design a
fastener.

WHERE THE LOADS COME FROM. Nothing here is invented. E_PETG and the PETG
strengths are part_mass.py's and mast-foot-fixing.py's; the push bound is
params.SHOVE_N, which restrained-push.py derives from a 75 kg adult at mu 0.7
and which ADR-0020 made a skirt panel's load, on a 100 mm hand. This strip
model reports the load at which a run reaches creep and yield;
build/fea-skirt-v2.py is what holds the whole skirt to that load.

IT IS A STRIP MODEL AND THAT IS ALL IT IS. The panel is a curved shell with a
free top edge, and this treats its unsupported run as a prismatic beam between
two supports. Real plate action, shear lag, the corner arcs' stiffness and the
free edge are all outside it. deck-load.py's spine margins are the same kind of
model and carry the same warning. No FEA has been run and nothing has been
tested.

THE GEOMETRY IS CHECKED BEFORE ANYTHING IS COMPUTED FROM IT. The flange's
footing is worked out here from params.py and compared against the figure
the layout build measured in the solid model. If those disagree the rest is
worthless, so the comparison is printed first.

AND THAT CHECK IS WEAKER THAN IT FIRST READ. It said "everything below is
measured off the same robot", which it cannot know: with SKIRT_T changed from
3 to 6 and the model not rebuilt, all four still agreed, because the footing
percentage hardly moves with wall thickness. It proves the walk reproduces the
solid, not that the solid is current. check-build-scripts.py answers the second
question and this one no longer claims to.

Standalone: imports no CAD. Reads out/v2/print-geometry.json and params.py.
"""

import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import part_mass

E_PETG, E_AL = part_mass.E_PETG, part_mass.E_AL

# mast-foot-fixing.py's, and its caveats travel with them.
PETG_F = 45.0            # MPa tensile, the low end of 45-53, ASSUMED
PETG_CREEP = 15.0        # MPa a printed part may sit under for years

SHEET_T_AL = P.DECK_T     # mm, deck 1's gauge, if a strip is added in metal
TYRE_CLEAR = 4.0         # mm a strip would keep off a spinning tyre, CHOSEN

STEP = 0.25              # mm along the foot, and across it


# ------------------------------------------------------------- the outline

def segments(d):
    """The inset outline as straights and arcs, counter-clockwise.

    Inset d from the base outline, which is what an offset of the skirt wall
    is. Each entry carries what a walk needs: where it starts, how long it is,
    and which way is inward.
    """
    x0, x1 = P.BASE_XR + d, P.BASE_XF - d
    y0, y1 = -(P.BASE_Y - d), P.BASE_Y - d
    r = P.SKIRT_R - d
    return [
        ("line", (x1, y0 + r), (x1, y1 - r), (-1.0, 0.0)),
        ("arc", (x1 - r, y1 - r), r, (0.0, 90.0)),
        ("line", (x1 - r, y1), (x0 + r, y1), (0.0, -1.0)),
        ("arc", (x0 + r, y1 - r), r, (90.0, 180.0)),
        ("line", (x0, y1 - r), (x0, y0 + r), (1.0, 0.0)),
        ("arc", (x0 + r, y0 + r), r, (180.0, 270.0)),
        ("line", (x0 + r, y0), (x1 - r, y0), (0.0, 1.0)),
        ("arc", (x1 - r, y0 + r), r, (270.0, 360.0)),
    ]


def walk(d, step=STEP):
    """Points along the inset outline: (x, y, inward normal, ds, radius).

    The radius is 0.0 on a straight. The docstring named only the first four
    until 2026-09-19, when skirt-thermal.py imported this and unpacked what
    the docstring promised rather than what the code yields.
    """
    for seg in segments(d):
        if seg[0] == "line":
            _, a, b, n = seg
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(1, int(round(length / step)))
            for j in range(k):
                t = (j + 0.5) / k
                yield (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                       n, length / k, 0.0)
        else:
            _, c, r, (a0, a1) = seg
            length = r * math.radians(a1 - a0)
            k = max(1, int(round(length / step)))
            for j in range(k):
                ang = math.radians(a0 + (a1 - a0) * (j + 0.5) / k)
                nx, ny = -math.cos(ang), -math.sin(ang)
                yield (c[0] + r * math.cos(ang), c[1] + r * math.sin(ang),
                       (nx, ny), length / k, r)


def panel_of(x, y):
    """Which skirt panel owns a point, by params.SKIRT_SEAMS' own rule."""
    return P.panel_at(x, y)


def on_deck(x, y):
    """Is there deck 1 under this point? The wheel wells are the only holes."""
    return not (abs(x) <= P.WELL_X and abs(y) >= P.WELL_Y)


# --------------------------------------------------------------- sections

def l_section(wall_t, wall_h, flange_w, flange_t):
    """(I, c) of the wall-plus-foot-flange angle, bent by a horizontal load.

    The load is perpendicular to the wall, so the wall contributes only its
    own thickness cubed and the flange, lying flat across the load, adds
    the rest. The flange was drawn as a bolt land.
    """
    # Measured inward from the wall's outer face: the wall spans 0..wall_t,
    # the flange wall_t..wall_t + flange_w.
    a_w, y_w = wall_t * wall_h, wall_t / 2.0
    a_f, y_f = flange_w * flange_t, wall_t + flange_w / 2.0
    ybar = (a_w * y_w + a_f * y_f) / (a_w + a_f)
    i = (wall_h * wall_t ** 3 / 12.0 + a_w * (y_w - ybar) ** 2
         + flange_t * flange_w ** 3 / 12.0 + a_f * (y_f - ybar) ** 2)
    c = max(ybar, wall_t + flange_w - ybar)
    return i, c


def main():
    out = []
    p = out.append

    with io.open(paths.PRINT_GEOMETRY, encoding="utf-8") as f:
        parts = json.load(f)["parts"]

    # ---------------------------------------------- geometry, checked first
    p("THE GEOMETRY, CHECKED AGAINST THE SOLID MODEL")
    p("-" * 74)
    area_on, area_all = {}, {}
    for x, y, (nx, ny), ds, r in walk(P.SKIRT_T):
        tag = panel_of(x, y)
        if tag is None:
            continue
        n = STEP / 2.0
        while n < P.SKIRT_FLANGE:
            px, py = x + nx * n, y + ny * n
            # On an arc the band narrows inward; on a straight it does not.
            da = ds * STEP * ((r - n) / r if r else 1.0)
            area_all[tag] = area_all.get(tag, 0.0) + da
            if on_deck(px, py):
                area_on[tag] = area_on.get(tag, 0.0) + da
            n += STEP

    p("  the foot flange is %.0f mm wide, %.0f mm inboard of the outer face."
      % (P.SKIRT_FLANGE, P.SKIRT_T))
    p("  what sits over deck 1, worked out here against what the layout build")
    p("  measured in the solid:")
    p("")
    p("  %-16s %10s %10s %8s" % ("panel", "here", "model", "agree"))
    agree = 0
    for tag in P.SKIRT_PANELS:
        name = "BaseSkirt_%s" % tag
        here = 100.0 * area_on.get(tag, 0.0) / area_all[tag]
        model = parts[name].get("foot_on_deck")
        ok = model is not None and abs(here - model) < 0.5
        agree += 1 if ok else 0
        p("  %-16s %9.1f%% %9.1f%% %8s"
          % (name, here, model if model is not None else -1,
             "yes" if ok else "NO"))
    p("  -> %d of %d. %s"
      % (agree, len(P.SKIRT_PANELS),
         "The walk here reproduces the solid."
         if agree == len(P.SKIRT_PANELS) else
         "STOP - the rest of this study is worthless."))
    p("  !! that is NOT a check that the model is current. Tested 2026-09-19:")
    p("     with SKIRT_T changed 3 -> 6 and build-layout NOT re-run, these")
    p("     four read 58.2 / 97.6 / 56.0 / 100.0 and still agreed, because")
    p("     the footing barely moves with wall thickness. What does say so is")
    p("     check-build-scripts.py, which compares the model's recorded")
    p("     inputs against today's.")
    p("")

    # ------------------------------------------------ the unsupported run
    p("THE UNSUPPORTED RUNS")
    p("-" * 74)
    p("  A SEAM IS NOT A SUPPORT. It is where two panels meet, so a gap in the")
    p("  deck does not stop at one - the run is measured along the outline and")
    p("  the panels are recorded afterwards.")
    p("")
    gaps, cur = [], None
    for x, y, _n, ds, _r in walk(P.SKIRT_T + P.SKIRT_FLANGE / 2.0):
        if on_deck(x, y):
            if cur:
                gaps.append(cur)
                cur = None
        else:
            if cur is None:
                cur = {"len": 0.0, "a": (x, y), "b": (x, y), "tags": []}
            cur["len"] += ds
            cur["b"] = (x, y)
            t = panel_of(x, y)
            if t and t not in cur["tags"]:
                cur["tags"].append(t)
    if cur:
        gaps.append(cur)
    # The walk starts mid-segment, so a run crossing the start shows up as two.
    if len(gaps) > 1 and not on_deck(*gaps[0]["a"]) and not on_deck(*gaps[-1]["b"]):
        first, last = gaps[0], gaps[-1]
        if math.hypot(first["a"][0] - last["b"][0],
                      first["a"][1] - last["b"][1]) < 2 * STEP:
            last["len"] += first["len"]
            last["b"] = first["b"]
            for t in first["tags"]:
                if t not in last["tags"]:
                    last["tags"].append(t)
            gaps = gaps[1:]

    sensors = dict((n, (x, y)) for n, x, y, _b in P.TOF_RING)
    p("  %9s   %-24s %-10s %s"
      % ("run", "from .. to", "panels", "sensors in it"))
    spans, held_any = {}, []
    for g in sorted(gaps, key=lambda g: -g["len"]):
        held = [n for n, (sx, sy) in sensors.items() if not on_deck(sx, sy)
                and panel_of(sx, sy) in g["tags"]]
        held_any += held
        for t in g["tags"]:
            spans[t] = max(spans.get(t, 0.0), g["len"])
        p("  %8.0f mm  %-24s %-10s %s"
          % (g["len"],
             "X %.0f,%.0f .. %.0f,%.0f"
             % (g["a"][0], g["a"][1], g["b"][0], g["b"][1]),
             "+".join(g["tags"]),
             ", ".join("ToF %s" % s for s in held) or "none"))
    p("")
    split = [g for g in gaps if len(g["tags"]) > 1]
    if split:
        p("  !! %d of the %d runs %s a PANEL SEAM inside it - %s. The joint"
          % (len(split), len(gaps), "has" if len(split) == 1 else "have",
             " and ".join("+".join(g["tags"]) for g in split)))
        p("     there is a 15 mm printed spigot with no fastener drawn, and it")
        p("     is carrying the span rather than standing beside it.")
        if len(split) < len(gaps):
            p("     The other side has its seam on solid deck: the seams walk")
            p("     round the outline, so the two sides are NOT mirror images.")
    else:
        p("  every seam lands on deck.")
    p("")
    if held_any:
        p("  a sensor sits in the middle of a run, which is the least")
        p("  supported place on the part.")
        p("")

    # ------------------------------------------------------- the section
    p("WHAT THE RUN IS, AS A SECTION")
    p("-" * 74)
    wall_h = P.SKIRT_Z1 - P.SKIRT_Z0
    i_wall = wall_h * P.SKIRT_T ** 3 / 12.0
    z_wall = i_wall / (P.SKIRT_T / 2.0)
    i_l, c_l = l_section(P.SKIRT_T, wall_h, P.SKIRT_FLANGE, P.SKIRT_FLANGE_T)
    z_l = i_l / c_l
    p("  a horizontal push is perpendicular to the wall, so the wall's %.0f mm"
      % (P.SKIRT_Z1 - P.SKIRT_Z0))
    p("  of height buys almost nothing - only its own %.0f mm cubed." % P.SKIRT_T)
    p("")
    p("  %-34s %10s %10s" % ("", "I mm4", "Z mm3"))
    p("  %-34s %10.0f %10.0f"
      % ("bare wall, %.0f x %.0f" % (P.SKIRT_T, wall_h), i_wall, z_wall))
    p("  %-34s %10.0f %10.0f"
      % ("wall + the %.0f mm foot flange" % P.SKIRT_FLANGE, i_l, z_l))
    p("  -> the flange makes it %.0fx stiffer and %.1fx stronger."
      % (i_l / i_wall, z_l / z_wall))
    if z_l > 1.05 * z_wall:
        p("  !! the flange was drawn as a BOLT LAND. On this model it is the")
        p("     only reason the unsupported run is not hopeless.")
    else:
        p("  !! the flange was drawn as a BOLT LAND. On this model it stiffens")
        p("     the unsupported run, and its strength is the wall's own.")
    p("")

    # ---------------------------------------------------------- the loads
    span = max(spans.values())
    p("WHAT LOAD THE RUN TAKES, AT A %.0f mm SPAN" % span)
    p("-" * 74)
    p("  a load pushed against the middle of the worst run. Ends fixed and")
    p("  ends pinned bracket the real case: the run joins more wall at both")
    p("  ends, and that wall is bolted down, so the truth is nearer fixed.")
    p("")
    p("  %-22s %12s %12s %12s"
      % ("", "creep 15 MPa", "yield 45 MPa", "at SHOVE"))
    for label, mfac in (("ends fixed, M = PL/8", 8.0),
                        ("ends pinned, M = PL/4", 4.0)):
        f_creep = PETG_CREEP * z_l * mfac / span
        f_yield = PETG_F * z_l * mfac / span
        s_shove = P.SHOVE_N * span / (mfac * z_l)
        p("  %-22s %9.0f N %10.0f N %9.0f MPa"
          % (label, f_creep, f_yield, s_shove))
    p("")
    p("  params.SHOVE_N is %.0f N - what a 75 kg adult in mu 0.7 shoes can put"
      % P.SHOVE_N)
    p("  into the robot before sliding, from restrained-push.py. It is a bound")
    p("  on the PUSHER, and ADR-0020 made it a skirt panel's load, on a")
    p("  100 mm hand, held without yield. The numbers above are a strip")
    p("  model's; build/fea-skirt-v2.py holds the skirt to that load.")
    p("")
    ref = 100.0
    for label, dfac in (("ends fixed", 192.0), ("ends pinned", 48.0)):
        d = ref * span ** 3 / (dfac * E_PETG * i_l)
        p("  at a %.0f N hand: %s deflect %.1f mm at midspan" % (ref, label, d))
    p("  ! a sensor that moves changes where it looks. How much of that is")
    p("    translation and how much is tilt needs a plate model, not this.")
    p("")

    # -------------------------------------------------------- the options
    p("THE THREE OPTIONS, WITH NUMBERS")
    p("-" * 74)
    tyre_out = P.TRACK / 2.0 + P.TYRE_W / 2.0
    strip_w = P.BASE_Y - (tyre_out + TYRE_CLEAR)
    i_strip = SHEET_T_AL * strip_w ** 3 / 12.0
    ei_strip = E_AL * i_strip
    ei_panel = E_PETG * i_l
    p("  A. DECK 1 GROWS A STRIP OUTBOARD OF THE TYRE")
    p("     the tyre's outer face is Y %.0f and the outline is %.0f, so a"
      % (tyre_out, P.BASE_Y))
    p("     strip keeping %.0f mm off a spinning tyre is %.0f mm wide."
      % (TYRE_CLEAR, strip_w))
    p("     in %.0f mm 6061 that is EI %.2e N.mm2 against the panel's %.2e -"
      % (SHEET_T_AL, ei_strip, ei_panel))
    p("     %.0fx, so the strip would carry essentially all of it." % (ei_strip / ei_panel))
    p("     against it: it changes the outline of a part ADR-0004 settled,")
    p("     and %.0f mm is what stands between it and a moving tyre."
      % TYRE_CLEAR)
    p("")
    p("  B. ACCEPT THE CANTILEVER")
    p("     the numbers above are what that buys. Nothing is added and")
    p("     nothing is redecided.")
    p("")
    p("  C. FIX THE SIDE PANELS SOMEWHERE OTHER THAN THE FOOT")
    p("     nothing reaches them. Deck2 is %.0f x %.0f at the centre, %.0f mm"
      % (200.0, 200.0, P.BASE_Y - 100.0))
    p("     short of the side wall, and the dropout plates are at the axle.")
    p("     Not drawn, and it would be new structure either way.")
    p("")
    p("  D. THE LID, WHICH ADR-0020 CHOSE.")
    lid_span = P.SKIRT_Z1 - P.SKIRT_Z0
    p("     A lid fixed to the panel's TOP edge turns the run on its")
    p("     side: the wall would span %.0f mm vertically instead of %.0f mm"
      % (lid_span, span))
    p("     horizontally, and span enters deflection cubed - %.2fx."
      % ((lid_span / span) ** 3))
    p("     !! that is an ORDER OF MAGNITUDE claim from a strip model. The")
    p("        owner chose it: the lid ties every panel's top edge, and the")
    p("        skirt FEA models the run hanging from it.")
    p("")

    p("WHAT THIS IS NOT")
    p("-" * 74)
    p("  - not a plate model. The panel is a curved shell with a FREE top")
    p("    edge and this treats a strip of it as a prismatic beam.")
    p("  - no fastener. Bolt count, pitch, size and edge distance are all")
    p("    undrawn, and this says nothing about how many screws the supported")
    p("    part of the foot needs.")
    p("  - no test, and no FEA.")
    p("  - PETG at %.0f MPa is ASSUMED, the low end of 45-53, and printed"
      % PETG_F)
    p("    parts are weaker across the layers than in them.")

    print("\n".join(out))


if __name__ == "__main__":
    main()
