"""What the tilt yoke has to do, and why it cannot be drawn where it is.

Run:  python chassis/studies/tilt-yoke.py    (plain python - no FreeCAD)

ADR-0007 decided the yoke is PRINTED and that made designing it the next
piece of work: shell-fixing.py cannot size two of its five joints while the
yoke is a lumped 30 x 120 x 120 box, and the box floats - 10 mm clear of the
column and 2.5 clear of the head. It is the last placeholder in the robot and
the only moving joint above the wheels hangs on it. Nothing had ever worked
out what it carries.

THE SERVO HAS A HOLDING TORQUE AND A COMMENT SAYS IT DOES NOT. build-layout.py
lays the head out about the tilt axis and concludes "0.3 kg at 15mm is
0.04 N.m of imbalance - nothing to the servo". That 15 mm is a Z offset, and
gravity acts along Z, so upright it produces NO moment at all - the figure is
wrong in method as well as in size. What produces the moment is the offset
across X, and the head's centre of mass sits 50 mm in FRONT of a pivot that
is a rear bracket. That is 0.69 N.m, it barely moves through the tilt range,
and it never goes to zero.

AND A SHOVE BACKDRIVES IT. params.SHOVE_N lands at Z 1200, which is the tilt
axis - so a push exactly on the axis turns it not at all and a push at the
head's top or bottom edge is 54 N.m about it, seventy-eight times the holding
torque. No servo is selected, nothing states a holding torque, and CLAUDE.md
forbids assuming a power-off brake.

AND THE JOINT THAT WOULD FIX IT LANDS INSIDE THE SHROUD. Carrying the shove
down to the column needs the yoke to socket over it, and the depth that takes
is computed below - but ColumnShroud covered the column from Z 960 to its top
at 1090. The socket and the shroud wanted the same space. ADR-0008 answered
it with a plug inside the tube, and the shroud itself went with the tower on
2026-09-23; section 6 keeps the shroud as it was, as the record of why.

WHAT THIS IS NOT. It draws nothing and changes no geometry. It reports what
the part has to do and where the room is not, which is what mast-foot-fixing.py
did before the mast foot stopped being a block. It selects no servo, no
bearing, no bolt and no section.

Standalone: imports no CAD. Reads params.py, print-geometry.json, part_mass.py
and decisions.py.
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P
import part_mass

# build-layout.py's, not params.py's - the yoke's own dimensions have never
# been shared, which is part of why nothing checked them.
YOKE_L, YOKE_W = 30.0, 120.0        # depth in X, width in Y
YOKE_H = 120.0                      # and its height, COL_Z1 up past the axis
YOKE_WALL = 2.5                     # if printed as a shell, same as the head
# ColumnShroud as build-layout.py built it until 2026-09-23, when the mast
# cover replaced it. Held here so section 6 stays the record of ADR-0008.
SHROUD_T = 2.5                      # its wall
SHROUD_Z0 = 960.0                   # its bottom, where the tower ended
HEAD_TILT = P.HEAD_TILT             # degrees, the head's only freedom

def _family(name):
    """A part family's names, as the layout build records them."""
    with open(paths.PRINT_GEOMETRY) as f:
        return json.load(f)["families"][name]


# Everything that tilts: the build's head module, so a part added to the
# head is counted here without anyone remembering to.
HEAD_PARTS = _family("head")
COL_Z1 = P.HEAD_Z - P.COL_TOP_GAP   # column top, derived
PETG_F = 45.0                       # MPa - ASSUMED, as everywhere else here
EDGE_MIN = 1.5                      # x diameter, skirt-fixing.py's
BOLTS = [("M3", 3.0), ("M4", 4.0), ("M5", 5.0), ("M6", 6.0)]

# What build-layout.py's comment claims the servo holds, and the two numbers
# it is built from. Quoted so the arithmetic can be redone rather than
# argued with.
COMMENT_KG, COMMENT_MM, COMMENT_NM = 0.300, 15.0, 0.04

_PARTS = None


def parts():
    global _PARTS
    if _PARTS is None:
        with open(paths.PRINT_GEOMETRY) as f:
            _PARTS = json.load(f)["parts"]
    return _PARTS


def head_cg():
    """(kg, CG x, CG z) of everything that tilts, from the build's output."""
    p = parts()
    m = sum(p[n]["kg"] for n in HEAD_PARTS)
    return (m,
            sum(p[n]["kg"] * p[n]["x"] for n in HEAD_PARTS) / m,
            sum(p[n]["kg"] * p[n]["z"] for n in HEAD_PARTS) / m)


def axis_x():
    """Where the tilt axis is in X, from the yoke the model draws.

    Nothing states it. The yoke is a solid box and the axis has to be inside
    it, so its mid-depth is the least arbitrary reading - and the two other
    readings are printed beside it so the choice is visible rather than
    hidden.
    """
    return -(P.HEAD_L / 2.0) - 2.5 - YOKE_L / 2.0


def holding_nm(deg, ax=None):
    """Gravity moment the tilt drive holds at this angle, in N.m.

    The lever is the HORIZONTAL distance from the axis to the centre of
    mass, so a Z offset only contributes once the head is tilted. Getting
    that backwards is what the comment above did.
    """
    m, cx, cz = head_cg()
    ax = axis_x() if ax is None else ax
    r = math.radians(deg)
    lever = (cx - ax) * math.cos(r) + (cz - P.HEAD_Z) * math.sin(r)
    return m * 9.81 * lever / 1000.0


def shove_about_axis(z):
    """Moment a restrained shove puts on the tilt axis from height z."""
    return P.SHOVE_N * abs(z - P.HEAD_Z) / 1000.0


def shove_at_column():
    """The same shove carried down to the column top, in N.m."""
    return P.SHOVE_N * (P.HEAD_Z - COL_Z1) / 1000.0


def section_mpa(shelled):
    """Bending stress in the yoke's own section under that moment."""
    b, h = YOKE_W, YOKE_L
    i = b * h ** 3 / 12.0
    if shelled:
        i -= (b - 2 * YOKE_WALL) * (h - 2 * YOKE_WALL) ** 3 / 12.0
    return shove_at_column() * 1000.0 / (i / (h / 2.0))


def bearing_n(d, t, material="PETG"):
    """Shear a bolt shank passes into a wall by bearing on it.

    ADR-0007 made these joints pinned rather than clamped, so this is the
    mechanism the whole scheme now rests on - see insert-test.py, which also
    records that nothing has ever tested it.
    """
    f = PETG_F if material == "PETG" else P.MATERIALS["6061-T6 aluminium"][
        "yield_mpa"]
    return f * d * t


def socket_depth(d, per_row):
    """How far the yoke must reach down the column, in mm.

    The shove's moment becomes a couple across two bolt rows. Spacing them
    is the only way to bring the force down to what the printed wall bears,
    and the socket has to be that spacing plus an edge distance at each end.
    """
    f = per_row * bearing_n(d, YOKE_WALL)
    return shove_at_column() * 1000.0 / f + 2 * EDGE_MIN * d


def shroud_span():
    """(bottom, top) of ColumnShroud in Z - it is built between these."""
    return SHROUD_Z0, COL_Z1


# The three parts that replaced the box on 2026-09-22, and what the box
# carried until then. The fork is printed, the plug and its sleeves are not -
# which is the half of the joint this study never priced.
FORK_PARTS = _family("tilt_fork")
PLACEHOLDER_KG = 0.150

# THE RECORD, not a live computation: the range this study published on
# 2026-09-22, when the yoke was still a lumped box and the only question was
# what infill it would take. It is kept because the drawn part came out ABOVE
# its own heaviest end, and that is worth being able to read.
BOX_BAND_KG = (0.232, 0.633)
BOX_BAND_CG = (2.7, 15.5)


def fork_as_drawn():
    """(kg, cm3, mass-weighted Z) of the three parts, from the model."""
    p = parts()
    kg = sum(p[n]["kg"] for n in FORK_PARTS)
    cm3 = sum(p[n]["cm3"] for n in FORK_PARTS)
    z = sum(p[n]["kg"] * p[n]["z"] for n in FORK_PARTS) / kg
    return kg, cm3, z


def cg_without_fork():
    """The robot's CG if the fork went back to being the placeholder box.

    Not a design - it is what the rest of the model would read, so the
    drawing's cost can be stated as a difference rather than asserted.
    """
    p = parts()
    tot = sum(v["kg"] for v in p.values())
    mom = sum(v["kg"] * v["z"] for v in p.values())
    kg, _, z = fork_as_drawn()
    d = PLACEHOLDER_KG - kg
    return (mom + d * z) / (tot + d)


def main():
    m, cx, cz = head_cg()
    print("")
    print("=" * 72)
    print("  WHAT THE TILT YOKE HAS TO DO")
    print("=" * 72)
    print("  ADR-0007 decided it is %s. It is the last lumped placeholder"
          % D.YOKE_MATERIAL)
    print("  in the robot, it floats at both ends, and the only moving joint")
    print("  above the wheels hangs on it.")
    print("")
    print("  %-26s %s" % ("as drawn",
                          "%.0f x %.0f x %.0f solid box"
                          % (YOKE_L, YOKE_W, YOKE_H)))
    print("  %-26s %s" % ("its mass", "%.3f kg, DRAWN 2026-09-22"
                          % fork_as_drawn()[0]))
    print("  %-26s %s" % ("what tilts on it", "%.3f kg of head" % m))
    print("  %-26s %s" % ("tilt range", "%+.0f to %+.0f deg" % HEAD_TILT))
    print("  %-26s %s" % ("joints waiting on it",
                          "2 of shell-fixing.py's 5"))

    print("")
    print("-" * 72)
    print("  1. THE HOLDING TORQUE, AND THE COMMENT THAT SAYS THERE IS NONE")
    print("-" * 72)
    print("  build-layout.py lays the head out about the axis and concludes:")
    print("    \"%.1f kg at %.0fmm is %.2f N.m of imbalance - nothing to the"
          % (COMMENT_KG, COMMENT_MM, COMMENT_NM))
    print("     servo.\"")
    print("")
    print("  that %.0f mm is a Z offset. Gravity acts along Z, so upright it"
          % COMMENT_MM)
    print("  is not a lever at all:")
    print("")
    for deg in (0.0, HEAD_TILT[0]):
        v = COMMENT_KG * 9.81 * COMMENT_MM * abs(math.sin(math.radians(deg)))
        print("    the display alone at %+5.0f deg   %.4f N.m" % (deg,
                                                                  v / 1000.0))
    print("")
    print("  what DOES make a lever is the offset across X, and nothing")
    print("  computed it. The head's centre of mass is at X %+.2f and the"
          % cx)
    print("  axis is a REAR bracket:")
    print("")
    print("  %-26s %10s %12s" % ("axis taken at", "X", "holding"))
    for label, ax in (("the yoke's mid-depth", axis_x()),
                      ("the yoke's front face", -(P.HEAD_L / 2.0) - 2.5),
                      ("the head's back face", -(P.HEAD_L / 2.0))):
        print("  %-26s %9.1f %9.3f N.m" % (label, ax, holding_nm(0.0, ax)))
    print("")
    real = holding_nm(0.0)
    if real > COMMENT_NM:
        print("  !! %.3f N.m AGAINST THE COMMENT'S %.2f - %.0f TIMES IT, and"
              % (real, COMMENT_NM, real / COMMENT_NM))
        print("     it is not the same quantity. The comment balanced the")
        print("     head in the one direction gravity cannot pull it. The")
        print("     head is a %.2f kg cantilever %.0f mm in front of its own"
              % (m, cx - axis_x()))
        print("     pivot, and that is what the drive holds.")
    else:
        print("  the computed figure is %.3f N.m, inside the comment's %.2f."
              % (real, COMMENT_NM))

    print("")
    print("-" * 72)
    print("  2. THROUGH THE TILT RANGE")
    print("-" * 72)
    print("  the Z offset does become a lever once the head leans - the CG")
    print("  is %.1f mm below the axis - but it never turns the sign:"
          % abs(cz - P.HEAD_Z))
    print("")
    print("  %-12s %12s %12s" % ("angle", "lever", "holding"))
    for deg in (HEAD_TILT[0], -10.0, 0.0, HEAD_TILT[1]):
        r = math.radians(deg)
        lever = (cx - axis_x()) * math.cos(r) + (cz - P.HEAD_Z) * math.sin(r)
        print("  %+11.0f deg %9.1f mm %9.3f N.m" % (deg, lever,
                                                    holding_nm(deg)))
    lo = min(holding_nm(d) for d in (HEAD_TILT[0], -10.0, 0.0, HEAD_TILT[1]))
    print("")
    print("  -> it never drops below %.3f N.m. There is no angle at"
          % lo)
    print("     which the drive can be let go, so whatever holds it holds")
    print("     it the whole time - and NO SERVO IS SELECTED. TiltServo")
    print("     is a %.2f kg box, %.0f %% of the head it is supposed to"
          % (parts()["TiltServo"]["kg"],
             100.0 * parts()["TiltServo"]["kg"] / m))
    print("     move, and nothing"
          " in components.md names a part or a torque.")

    print("")
    print("-" * 72)
    print("  3. AND A SHOVE BACKDRIVES IT")
    print("-" * 72)
    print("  params.SHOVE_N is %.0f N and it lands at Z %.0f, which IS the"
          % (P.SHOVE_N, P.HEAD_Z))
    print("  tilt axis. Where on the head it lands decides everything:")
    print("")
    print("  %-24s %10s %14s" % ("applied at", "Z", "about the axis"))
    hz = P.HEAD_H / 2.0
    for label, z in (("the head's top edge", P.HEAD_Z + hz),
                     ("the display centre", P.HEAD_Z + 15.0),
                     ("the axis itself", P.HEAD_Z),
                     ("the head's bottom edge", P.HEAD_Z - hz)):
        print("  %-24s %9.0f %11.1f N.m" % (label, z, shove_about_axis(z)))
    worst = shove_about_axis(P.HEAD_Z + hz)
    print("")
    print("  !! %.1f N.m against %.3f of holding: %.0f TIMES. A shove on the"
          % (worst, real, worst / real))
    print("     head's edge turns the tilt whatever the drive is, unless the")
    print("     drive is self-locking or braked - and CLAUDE.md forbids")
    print("     assuming a power-off brake. Nothing states one either way.")
    print("     This is not a failure: it may be the RIGHT behaviour, a")
    print("     head that gives rather than breaks. But it is undecided,")
    print("     and a head that gives has to have somewhere to give TO.")

    print("")
    print("-" * 72)
    print("  4. THE SECTION IS NOT THE PROBLEM")
    print("-" * 72)
    print("  the shove also has to reach the column. From Z %.0f down to the"
          % P.HEAD_Z)
    print("  column top at %.1f is %.1f mm, so the yoke's own section carries"
          % (COL_Z1, P.HEAD_Z - COL_Z1))
    print("  %.1f N.m:" % shove_at_column())
    print("")
    print("  %-28s %12s %12s" % ("section", "stress", "vs PETG"))
    for label, shelled in (("solid, %.0f x %.0f" % (YOKE_W, YOKE_L), False),
                           ("shelled at %.1f mm" % YOKE_WALL, True)):
        mpa = section_mpa(shelled)
        print("  %-28s %9.2f MPa %10.1fx" % (label, mpa, PETG_F / mpa))
    print("")
    print("  -> both clear it comfortably. The box is generous for what it")
    print("     carries, which is why the section was never the question.")

    print("")
    print("-" * 72)
    print("  5. THE JOINT TO THE COLUMN IS")
    print("-" * 72)
    print("  %.1f N.m into a %.0f mm tube. ADR-0007 made this joint PINNED,"
          % (shove_at_column(), P.COL_SIDE))
    print("  so the moment is a couple across two bolt rows and what limits")
    print("  each bolt is the printed wall BEARING on it - %.0f MPa x d x"
          % PETG_F)
    print("  %.1f mm. Spacing the rows is the only way down:" % YOKE_WALL)
    print("")
    print("  %-6s %10s %14s %14s"
          % ("bolt", "per bolt", "2 bolts", "4 bolts"))
    print("  %-6s %10s %14s %14s"
          % ("", "bears", "socket", "socket"))
    fit2, fit4 = [], []
    for name, d in BOLTS:
        d2, d4 = socket_depth(d, 1), socket_depth(d, 2)
        print("  %-6s %8.0f N %8.0f mm %s %8.0f mm %s"
              % (name, bearing_n(d, YOKE_WALL),
                 d2, "ok" if d2 <= YOKE_H else "NO",
                 d4, "ok" if d4 <= YOKE_H else "NO"))
        (fit2 if d2 <= YOKE_H else []).append(name)
        (fit4 if d4 <= YOKE_H else []).append(name)
    print("")
    print("  the yoke is %.0f mm tall, so that is the socket it has"
          % YOKE_H)
    print("  room for. %d of %d sizes fit on two bolts and %d of %d on four."
          % (len(fit2), len(BOLTS), len(fit4), len(BOLTS)))
    if len(fit4) > len(fit2):
        print("  -> doubling the bolts halves the spacing, and that is what")
        print("     brings %s inside the part. This chooses none of them."
              % ", ".join(n for n in fit4 if n not in fit2))
    elif fit4:
        print("  -> the bolt count does not change which sizes fit.")
    else:
        print("  -> no arrangement here fits inside the part.")

    print("")
    print("-" * 72)
    print("  6. BUT THE SOCKET LANDS INSIDE THE SHROUD")
    print("-" * 72)
    z0, z1 = shroud_span()
    print("  A RECORD: ColumnShroud went with the tower on 2026-09-23.")
    print("  a socket reaches DOWN the column, and today the yoke starts")
    print("  exactly AT the column top - the overlap is 0 mm. ColumnShroud")
    print("  is built from Z %.0f to Z %.0f, which is the column's whole"
          % (z0, z1))
    print("  top. So the socket wants space the shroud already has:")
    print("")
    print("  %-6s %12s %14s %s" % ("bolt", "socket", "reaches to Z", "clash"))
    clash = []
    for name, d in BOLTS:
        dep = socket_depth(d, 2)
        reach = COL_Z1 - dep
        hit = reach < z1
        print("  %-6s %10.0f mm %12.0f %s"
              % (name, dep, reach, "INSIDE the shroud" if hit else "clear"))
        if hit:
            clash.append(name)
    print("")
    if clash:
        print("  !! %d OF %d CLASH. Every socket deep enough to carry the"
              % (len(clash), len(BOLTS)))
        print("     moment starts inside the shroud, because the shroud")
        print("     covers the column to its very top. Three ways out and")
        print("     this study picks none: end the shroud lower, let the")
        print("     yoke sit OVER the shroud at a bigger diameter, or put a")
        print("     metal insert in the column top and bolt to that instead")
        print("     - which is the mast foot's answer turned upside down.")
        print("     the middle one is not free: it moves the bearing host")
        print("     from a %.1f mm 6061 tube to a %.1f mm PRINTED shell, and"
              % (P.COL_WALL, SHROUD_T))
        print("     %.0f MPa against %.0f takes each M4 bolt from %.0f N to"
              % (PETG_F, P.MATERIALS["6061-T6 aluminium"]["yield_mpa"],
                 bearing_n(4.0, P.COL_WALL, "6061")))
        print("     %.0f." % bearing_n(4.0, SHROUD_T))
    else:
        print("  -> no socket reaches the shroud; the joint has its room.")

    print("")
    print("-" * 72)
    print("  7. AND WHAT IT WEIGHS, WHICH THE DRAWING NOW SAYS")
    print("-" * 72)
    kg, cm3, z = fork_as_drawn()
    cg_now = sum(v["kg"] * v["z"] for v in parts().values()) / sum(
        v["kg"] for v in parts().values())
    print("  the fork was drawn on 2026-09-22, so this stopped being a")
    print("  range. %.0f cm3 across %d parts, %.3f kg at Z %.0f:"
          % (cm3, len(FORK_PARTS), kg, z))
    print("")
    print("  %-22s %10s %12s %12s" % ("", "kg", "vs the box", "robot CG"))
    for label, lo_kg, lo_cg in (("the box, 25 % infill", BOX_BAND_KG[0],
                                 BOX_BAND_CG[0]),
                                ("the box, solid", BOX_BAND_KG[1],
                                 BOX_BAND_CG[1])):
        print("  %-22s %9.3f %11.3f %+11.1f mm"
              % (label, lo_kg, lo_kg - PLACEHOLDER_KG, lo_cg))
    print("  %-22s %9.3f %11.3f %+11.1f mm"
          % ("AS DRAWN", kg, kg - PLACEHOLDER_KG, cg_now - cg_without_fork()))
    print("")
    print("  !! THE DRAWN PART IS HEAVIER THAN THIS STUDY'S OWN WORST CASE.")
    print("     The band above priced a PRINTED BOX and the joint needed")
    print("     metal: ColumnTopPlug is %.3f kg of 6061 on its own, which is"
          % parts()["ColumnTopPlug"]["kg"])
    print("     %.0f %% of the whole fork and was in no estimate anywhere."
          % (100.0 * parts()["ColumnTopPlug"]["kg"] / kg))
    print("")
    print("  all of it at Z %.0f. The column and head carry most of the" % z)
    print("  robot's moment (build-layout-v3.md has the shares), so this is the")
    print("  worst place on the robot to add any - and the arms print at")
    print("  100 % infill because yoke-fork.py's stresses are taken on the")
    print("  section the CAD shows.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  - THIS STUDY still draws nothing, but the FORK IS DRAWN: the")
    print("    box became TiltFork, ColumnTopPlug and ForkSleeves on")
    print("    2026-09-22. Sections 1 to 3 below were computed about a REAR")
    print("    BRACKET, which is the axis ADR-0008 replaced, so they are")
    print("    the record of why it was moved rather than live figures.")
    print("  - sections 5 and 6 are SUPERSEDED by yoke-fork.md. Its finding")
    print("    was that a socket outside the tube clashes with the shroud")
    print("    and a spigot INSIDE the bore never meets it, so the three")
    print("    ways past the shroud were answers to the wrong question.")
    print("  - it still selects no servo, no bearing and no drive, and")
    print("    the end stops ADR-0008 made load-bearing are not designed.")
    print("  - the tilt axis's X was not stated anywhere when this was")
    print("    written. ADR-0008 states it: X %.1f, on the column"
          % D.TILT_AXIS_X)
    print("    centreline. The holding figures above are for the old one.")
    print("  - the head's mass is the MODELLED one and four of its five")
    print("    parts are assigned masses, not weighed. The servo among")
    print("    them, and it is the part that does not exist.")
    print("  - no dynamics. A head that is accelerated, or stopped, asks")
    print("    more of the drive than a head that is held, and nothing")
    print("    here or anywhere else in this repo computes that.")
    print("  - PETG at %.0f MPa is ASSUMED, as it is in every study that"
          % PETG_F)
    print("    touches this material.")
    print("=" * 72)


if __name__ == "__main__":
    main()
