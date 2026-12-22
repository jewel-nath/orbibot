"""The fork worked through, and the 1.46 mm nobody had checked.

Run:  python chassis/studies/yoke-fork.py    (plain python - no FreeCAD)

tilt-yoke.py found the yoke holds ten times more than a comment said, and
ADR-0008 answered it by moving the tilt axis onto the column centreline. That
turns the rear bracket into a FORK - arms rising past the head on both sides
to a pivot over the column. This works that shape through. It found two
things, and one of them corrects tilt-yoke.py.

THE HEAD ALREADY SWEPT INTO THE COLUMN TOP. Tilting about an axis on the
centreline swings the head's bottom corners on a 108.54 mm radius, and the
lowest they reach is Z 1091.46 - against a column top that was at 1090. That
is 1.46 mm, at -14.5 degrees, in the middle of the working range. Nothing had
checked it, because until ADR-0008 the axis was somewhere else and because
build-layout.py only ever compares boxes standing still.

THERE WAS NO ROOM FOR A JOINT THERE AT ALL, and the recommendation this study
was written to draw - a metal stub projecting UP out of the column - was
wrong: the head was in that space. What had to move was COL_TOP_GAP, and the
D435 at Z 1050 capped how far.

IT MOVED ON 2026-09-22. params.py holds 128.5, the column top is Z 1071.50,
and the sweep clears it by 19.96 mm - ADR-0008's 20, less the rounding of a
parameter held to the half-millimetre. The figures below are all at the
larger arm that bought, which costs the joint 17 %.

AND THE SHROUD WAS NEVER THE PROBLEM. tilt-yoke.py reported that every
socket deep enough to carry the moment started inside ColumnShroud. True of
a socket on the OUTSIDE of the tube - but the shroud is a shell AROUND the
column, and a spigot inside the 36 mm bore never meets it. The clash was
with the wrong surface.

WHAT THIS IS NOT. It draws nothing, changes no geometry and touches no
parameter. It sizes no bearing, selects no drive and designs no end stop -
and the end stops are what ADR-0008's back-drivable head makes load-bearing.

Standalone: imports no CAD. Reads params.py, decisions.py, print-geometry.json
and tilt-yoke.py.
"""

import importlib.util
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ty = _study("tilt-yoke")
sh = _study("shell-fixing")

# M4's stress area, from the table skirt-fixing.py owns and shell-fixing.py
# extended. Imported so the full preload here is the same number ADR-0007
# was decided on.
M4_AREA = dict((b[0], b[4]) for b in sh.BOLTS)["M4"]

AL = P.MATERIALS["6061-T6 aluminium"]
PETG_F = ty.PETG_F
TILT = ty.HEAD_TILT                 # params.HEAD_TILT, via tilt-yoke.py
ARM_CLEAR = 3.0                     # mm between the head and an arm - ASSUMED
FLANGE_EDGE = 15.0                  # mm from a flange's rim to its bolts
SPIGOT = [40.0, 60.0, 80.0]         # candidate depths inside the tube, mm
ARM_T = [8.0, 10.0]                 # candidate arm thicknesses in Y
ARM_D = [30.0, 40.0, 50.0]          # and depths in X, which carry the bending
PLATE_T = (8.0, 10.0, 12.0, 14.0, 16.0)
ROOT_RADII = (3.0, 6.0, 10.0, 14.0, 16.0)
SECONDARY_MARGIN = 3.0              # keep the arms' sizing target


def recorded_fork_gap(part="TiltFork"):
    """The layout build's measured head-to-part gap, (mm, deg), or None.

    Read from the recording rather than computed here: the head shell's
    filleted corners sweep less than the box this study models, and the
    difference is the whole margin.
    """
    path = paths.MODEL_RECORDING
    if not os.path.exists(path):
        return None
    with open(path) as f:
        for line in f:
            m = re.search(r"clears " + re.escape(part) + r" by ([0-9.]+)"
                          r" mm at ([-+0-9.]+) deg", line)
            if m:
                return float(m.group(1)), float(m.group(2))
    return None


def plate_span():
    """Arm centre to plug edge; no credit for support outside the plug."""
    return (P.HEAD_W / 2 + P.FORK_GAP + P.FORK_ARM_T / 2
            - P.FORK_PLUG_W / 2)


def plate_mpa(t, width=None):
    """Normal-load strip bending, then forward-shove equivalent stress.

    A normal force of half the shove is a separate conservative load case,
    on a strip only as wide as the arm's X depth. A forward shove instead
    gives in-plane bending and torsion from the upright arm's end moment.
    For torsion assume the full X width participates, with rectangular-bar
    tau = T / (b*t*t*(1 - 0.63*t/b)/3). Combine with in-plane bending by
    von Mises; adding the separate maxima is conservative for that model.
    This is a nominal strip/bar screen, not a plate/contact solution.
    """
    force = P.SHOVE_N / 2
    moment = force * plate_span()
    bend = 6 * moment / (P.FORK_ARM_D * t * t)
    b = P.FORK_FLANGE if width is None else width
    # Use the longer, existing study lever; no credit for plug/plate height.
    torque = arm_moment(P.COL_TOP_GAP) * 1000
    tau = 3 * torque / (b * t * t * (1 - 0.63 * t / b))
    in_plane = 6 * moment / (t * b * b)
    return bend, math.sqrt(in_plane ** 2 + 3 * tau ** 2)


def root_kt(radius, width=None):
    """Roark table 6-1, III.1b: opposite flat-bar shoulders, bending.

    Source: Roark's Formulas for Stress and Strain, chapter 6, p. 297.
    h = (D-d)/2; Kt = C1 + C2*g + C3*g^2 + C4*g^3, g = 2*h/D.
    Use only its 2 <= h/r <= 20 branch. The fork's shallow plate is NOT
    the chart's long shoulder: this is a local geometry estimate, not a
    validated factor for the finite plate. Verify by FEA or a root test.
    """
    width = P.FORK_FLANGE if width is None else width
    h = (width - P.FORK_ARM_D) / 2
    q = h / radius
    assert 2 <= q <= 20
    s = math.sqrt(q)
    c = (1.058 + 1.002 * s - 0.038 * q,
         -3.652 + 1.639 * s - 0.436 * q,
         6.170 - 5.687 * s + 1.175 * q,
         -2.558 + 3.046 * s - 0.701 * q)
    g = 2 * h / width
    return sum(v * g ** i for i, v in enumerate(c))


def secondary_structure():
    print("")
    print("-" * 72)
    print("  7. THE PLATE BETWEEN THE ARMS AND THE PLUG")
    print("-" * 72)
    print("  Each arm carries %.1f N, %.1f mm beyond the plug edge."
          % (P.SHOVE_N / 2, plate_span()))
    print("  Normal-load bending: M = F*span; Z = arm depth*t^2/6.")
    print("  A forward shove gives torsion AND in-plane plate bending;")
    print("  its equivalent stress uses the full %.0f mm plate width."
          % P.FORK_FLANGE)
    print("  Separate load cases; use the worse. No load-spreading credit")
    print("  in normal bending. Plug contact is assumed fixed at its edge.")
    print("  PETG %.0f MPa assumed; target %.0fx, as for the arms."
          % (PETG_F, SECONDARY_MARGIN))
    print("")
    # The plate grows UP into the head's sweep, so every extra millimetre
    # comes straight off the plate's own gap - not the arms' side gap.
    gap = recorded_fork_gap("the fork plate")
    ceiling = P.FORK_FLANGE_T + gap[0] if gap else float("inf")
    print("  plate t   normal MPa   forward MPa    margin    verdict")
    for t in PLATE_T:
        normal, forward = plate_mpa(t)
        margin = PETG_F / max(normal, forward)
        verdict = "PASS" if margin >= SECONDARY_MARGIN else "FAIL"
        if t > ceiling:
            verdict += ", HITS THE HEAD"
        print("  %5.0f mm %10.2f %13.2f %9.2fx    %s"
              % (t, normal, forward, margin, verdict))
    chosen = next(t for t in PLATE_T
                  if PETG_F / max(plate_mpa(t)) >= SECONDARY_MARGIN)
    print("  -> %.0f mm is the first candidate that passes; CAD uses %.0f."
          % (chosen, P.FORK_FLANGE_T))
    if gap:
        print("  !! AND IT IS BOUNDED FROM ABOVE. The head sweeps %.2f mm"
              % gap[0])
        print("     over the %.0f mm plate, so anything past %.1f mm reaches"
              % (P.FORK_FLANGE_T, ceiling))
        print("     it. The window is %.0f to %.1f mm, and CAD sits in it."
              % (chosen, ceiling))
    print("  Full-width torsion and fixed support need contact/plate FEA;")
    print("  this does not certify interlayer strength or lateral shoves.")

    print("")
    print("-" * 72)
    print("  8. THE ARM ROOT MUST HAVE A RADIUS")
    print("-" * 72)
    lever = P.COL_TOP_GAP - P.FORK_PLUG_T - P.FORK_FLANGE_T
    nominal = 6 * (P.SHOVE_N / 2) * lever
    nominal /= P.FORK_ARM_T * P.FORK_ARM_D ** 2
    print("  The actual plate top leaves %.1f mm to the pivot; nominal"
          % lever)
    print("  root stress is %.2f MPa. Roark table 6-1, III.1b gives an"
          % nominal)
    print("  elastic shoulder-fillet ESTIMATE, not a printed-part test.")
    print("  D = %.0f, d = %.0f mm; h = (D-d)/2. A sharp corner is singular."
          % (P.FORK_FLANGE, P.FORK_ARM_D))
    print("  radius      Kt     peak MPa    margin    target")
    for r in ROOT_RADII:
        kt = root_kt(r)
        peak = kt * nominal
        print("  %5.0f mm %7.3f %11.2f %9.2fx    %s"
              % (r, kt, peak, PETG_F / peak,
                 "PASS" if PETG_F / peak >= SECONDARY_MARGIN else "FAIL"))
    chosen = next(r for r in ROOT_RADII
                  if PETG_F / (root_kt(r) * nominal) >= SECONDARY_MARGIN)
    print("  -> propose %.0f mm on both X-side roots of each arm."
          % chosen)
    print("  No radius towards the head: its side gap is left intact.")
    print("  The chart assumes a long shoulder; this plate is shallow.")
    print("  Its finite support and printed layers still need FEA/testing.")


def grown_plate_screen():
    """Compare nominal screens, with mirrored shoulders as proxies.

    Roark is symmetric: mirror each actual shoulder about the arm centre.
    Neither proxy certifies the asymmetric finite plate.
    """
    print("\n  GROWN PLATE: comparison at the drawn thickness and root radius")
    old = plate_mpa(P.FORK_FLANGE_T)
    new = plate_mpa(P.FORK_FLANGE_T,
                    P.FORK_PLATE_XR + P.FORK_PLATE_XF)
    print("  Strip unchanged: %.2f MPa, %.2fx; square is conservative."
          % (new[0], PETG_F / new[0]))
    print("  Forward: square %.2f, grown %.2f MPa; conservative bar screen."
          % (old[1], new[1]))
    nominal = 6 * (P.SHOVE_N / 2) * (
        P.COL_TOP_GAP - P.FORK_PLUG_T - P.FORK_FLANGE_T)
    nominal /= P.FORK_ARM_T * P.FORK_ARM_D ** 2
    print("  Root: square Kt %.3f; mirrored actual shoulder estimates:"
          % root_kt(P.FORK_ROOT_R))
    for name, reach in (("rear", P.FORK_PLATE_XR),
                        ("front", P.FORK_PLATE_XF)):
        kt = root_kt(P.FORK_ROOT_R, 2 * reach)
        print("  %5s h %.1f mm: Kt %.3f, %.2f MPa, %.2fx"
              % (name, reach - P.FORK_ARM_D / 2, kt,
                 kt * nominal, PETG_F / (kt * nominal)))
    print("  Square root Kt is NOT conservative for both grown shoulders.")
    print("  Mirroring is a screening proxy, not an asymmetric Roark chart.")
    print("  Finite-plate FEA and printed-root tests still govern acceptance.")


def corner_r():
    """Radius of the head's bottom corners about the tilt axis, in mm.

    The axis is on the column centreline by ADR-0008, so the head is centred
    on it in X and the corner radius is the box's own half-diagonal.
    """
    return math.hypot(P.HEAD_L / 2.0, P.HEAD_H / 2.0)


def sweep_low():
    """(lowest Z the head reaches, the angle it happens at).

    Swept rather than solved: the lowest point is at the angle that brings a
    corner straight down, UNLESS the tilt range stops short of it, and a
    closed form that forgets the second case is the kind of thing this repo
    keeps finding.
    """
    hx, hz = P.HEAD_L / 2.0, P.HEAD_H / 2.0
    best, at = None, None
    n = int((TILT[1] - TILT[0]) * 10) + 1
    for i in range(n):
        deg = TILT[0] + i / 10.0
        r = math.radians(deg)
        for cx, cz in ((-hx, -hz), (hx, -hz), (-hx, hz), (hx, hz)):
            z = P.HEAD_Z - cx * math.sin(r) + cz * math.cos(r)
            if best is None or z < best:
                best, at = z, deg
    return best, at


# What ADR-0008 asked for under the sweep. The table below prices other
# values against it; this is the one it chose.
WANT_CLEAR = 20.0


def col_top(gap=None):
    """Column top Z for a given COL_TOP_GAP."""
    return P.HEAD_Z - (P.COL_TOP_GAP if gap is None else gap)


def d435_top():
    """Top of the depth camera, which is what caps the column coming down."""
    return P.DEPTH_CAM_Z + P.D435_H / 2.0


def gap_for(clear):
    """COL_TOP_GAP that leaves this much clear under the head's sweep."""
    return P.HEAD_Z - (sweep_low()[0] - clear)


def arm_moment(gap):
    """Shove moment at ONE arm's base, in N.m. Two arms share the shove."""
    return P.SHOVE_N / 2.0 * (P.HEAD_Z - col_top(gap)) / 1000.0


def arm_mpa(t, d, gap):
    """Bending stress in an arm of that section, in MPa."""
    return arm_moment(gap) * 1000.0 / (t * d * d / 6.0)


def fork_width(t):
    """Outside width of a fork whose arms pass the head, in mm."""
    return P.HEAD_W + 2.0 * (t + ARM_CLEAR)


def flange_bolt_n(width, per_row, gap):
    """Tension in one flange bolt, in newtons.

    The shove's moment is a couple across the flange: one bolt row lifts and
    the far edge bears. ADR-0007's sleeve puts that tension in metal, with
    the PETG plate beside the clamp.
    """
    arm = width - 2.0 * FLANGE_EDGE
    return P.SHOVE_N * (P.HEAD_Z - col_top(gap)) / arm / per_row


def spigot_n(depth, gap):
    """Force on one side of a spigot inside the tube, in newtons."""
    return P.SHOVE_N * (P.HEAD_Z - col_top(gap)) / depth


def cross_bolts_per_level():
    """Cross bolts at one level that bear for either horizontal load.

    Four faces per level: the two square to the load bear on the tube
    wall, and the other two only load their threads.
    """
    return P.FORK_CROSS_N // 4


def cross_pitch(depth=None):
    """Couple arm of the plug-to-tube joint, level to level, in mm."""
    return ((P.FORK_PLUG_H if depth is None else depth)
            - 2 * P.FORK_CROSS_END)


def cross_wall_n():
    """What one cross bolt bears in the column's own wall, in newtons."""
    return AL["yield_mpa"] * P.FORK_BOLT_D * P.COL_WALL


def cross_bolt_n(moment_nm, shear_n, depth=None, per_level=None):
    """Force on the worst cross bolt, for a moment at the column top.

    The moment is a couple between the two levels, and direct shear adds
    half the shear at the heavier one. Bolt bearing only: the spigot's own
    contact with the tube wall carries load too and is not credited.
    """
    per = cross_bolts_per_level() if per_level is None else per_level
    return (moment_nm * 1000.0 / cross_pitch(depth) + shear_n / 2.0) / per


def cross_cap_nm(shear_n=0.0, depth=None, per_level=None):
    """Moment at the column top that takes the worst cross bolt to its
    wall-bearing limit, in N.m. The inverse of cross_bolt_n()."""
    per = cross_bolts_per_level() if per_level is None else per_level
    return ((cross_wall_n() * per - shear_n / 2.0) * cross_pitch(depth)
            / 1000.0)



def plug_options():
    """Price the plug before drawing; dimensions are study candidates."""
    print("")
    print("-" * 72)
    print("  9. PLUG JOINT AND WEIGHT OPTIONS")
    print("-" * 72)
    sp = P.COL_SIDE - 2 * P.COL_WALL - 2 * P.FORK_PLUG_FIT
    depth, end = P.FORK_PLUG_H, P.FORK_CROSS_END
    tap, drill = P.FORK_CROSS_LE, P.FORK_CROSS_DP
    fill = P.FORK_CROSS_ENGAGE
    pitch = cross_pitch()
    force = cross_bolt_n(P.SHOVE_N * P.COL_TOP_GAP / 1000.0, P.SHOVE_N)
    cap = cross_wall_n()
    wall = (sp - P.FORK_CABLE_D) / 2
    print("  Old depth-only couple is not the bolt-centre spacing.")
    print("  %d M4: four faces, two levels, %.1f mm inset at each end."
          % (P.FORK_CROSS_N, end))
    print("  Z %.2f and %.2f; pitch %.1f mm."
          % (col_top() - end, col_top() - depth + end, pitch))
    print("  Face centres: X or Y = +/-%.1f mm, other coordinate zero."
          % (P.COL_SIDE / 2))
    print("  Per bolt %.1f N incl. direct shear; wall bearing %.2fx."
          % (force, cap / force))
    print("  Wall %.2f; full thread %.2f; drill envelope %.2f mm."
          % (wall, tap, drill))
    print("  An M4 x %d fills %.2f, %.2fxD; cable ligament %.2f mm."
          % (P.FORK_CROSS_L, fill, fill / P.FORK_BOLT_D, wall - drill))
    strip = 0.5 * math.pi * P.FORK_BOLT_D * fill
    strip *= 0.577 * AL["yield_mpa"]
    print("  Thread shear screen %.0f N, %.2fx full M4 preload."
          % (strip, strip / sh.preload_n(M4_AREA)))
    print("  Assemble with the mast cover removed; no through cable-way bolts.")
    print("  Blind bottoming tap: six full mm; the screw's tip %.1f mm"
          % (drill - fill))
    print("  short of the drill's end. Confirm the process before manufacture.")
    rho = AL["density"] / 1e6
    def mass(w, t, bore=20.0, pocket=0.0, joint=True):
        v = sp * sp * depth + w * w * t
        v -= math.pi * (bore / 2) ** 2 * (depth + t)
        # Original CAD used clearance holes where it claimed tapped holes.
        hole = P.FORK_TAP_D if joint else P.FORK_SLEEVE_ID
        v -= 4 * math.pi * (hole / 2) ** 2 * t + pocket
        if joint:
            v -= P.FORK_CROSS_N * math.pi * (hole / 2) ** 2 * drill
        return v * rho
    before = mass(110, 8, joint=False)
    print("  Baseline plug %.6f kg (old clearance-hole representation)."
          % before)
    print("  option                  kg     saved g  tap/D  gap gain mm")
    options = (("joint only", 110, 8, 20, 0),
               ("four 30x20x2 pockets", 110, 8, 20, 4800),
               ("100 square", 100, 8, 20, 0),
               ("bore 24", 110, 8, 24, 0),
               ("flange 6", 110, 6, 20, 0),
               ("100 square, flange 6", 100, 6, 20, 0))
    for name, w, t, bore, pocket in options:
        kg = mass(w, t, bore, pocket)
        print("  %-23s %.4f %8.1f %6.2f %10.1f"
              % (name, kg, (before - kg) * 1000, t / 4, 8 - t))
    print("  Pockets: underside mid-edges; leave bolt pads and rim.")
    print("  Bore 24 REJECT: wall %.2f < drill %.2f mm."
          % ((sp - 24) / 2, drill))
    print("  Largest bore with that drill is %.2f mm, zero ligament."
          % (sp - 2 * drill))
    span = P.HEAD_W / 2 + P.FORK_GAP + P.FORK_ARM_T / 2 - 100 / 2
    normal = 6 * (P.SHOVE_N / 2) * span
    normal /= P.FORK_ARM_D * P.FORK_FLANGE_T ** 2
    print("  100 square support: span %.1f, PETG %.2f MPa, %.2fx."
          % (span, normal, PETG_F / normal))
    # Corner load on a conservative diagonal strip to the spigot corner.
    reach = math.sqrt(2) * (P.FORK_BOLT - sp / 2)
    bolt = flange_bolt_n(110, 2, P.COL_TOP_GAP)
    width = 2 * (100 / 2 - P.FORK_BOLT)
    stress = 6 * bolt * reach / (width * 6 ** 2)
    print("  6 mm flange strip: %.2f MPa, yield margin %.2fx."
          % (stress, AL["yield_mpa"] / stress))
    print("  WINNER: 100 square x 6, no pockets, cable bore unchanged.")
    print("  Greatest priced saving that retains all threads and support.")
    print("  8 -> 6 trades 2.00xD for 1.50xD, lowers plate by 2 mm.")
    print("  Expected gap gain is 2 mm; CAD must measure the real sweep.")
    print("  No pocket credit without a new plate/contact stiffness check.")


def main():
    low, at = sweep_low()
    want = D.COL_TOP_GAP_WANTED
    print("")
    print("=" * 72)
    print("  THE FORK, WORKED THROUGH")
    print("=" * 72)
    print("  ADR-0008 put the tilt axis on the column centreline (X %.1f),"
          % D.TILT_AXIS_X)
    print("  made the drive %s and gave the column top a"
          % ("self-locking" if D.TILT_DRIVE_SELF_LOCKING else "BACK-DRIVABLE"))
    print("  %s." % D.YOKE_COLUMN_JOINT)
    print("  A pivot over the column means the yoke has to reach past the")
    print("  head on both sides: a FORK.")

    print("")
    print("-" * 72)
    print("  1. AND THE HEAD ALREADY SWEEPS INTO THE COLUMN TOP")
    print("-" * 72)
    print("  centred on the axis, the head's bottom corners swing on a")
    print("  %.2f mm radius. Through %+.0f to %+.0f degrees:"
          % (corner_r(), TILT[0], TILT[1]))
    print("")
    print("  %-30s %12s" % ("head bottom, upright", "Z %.2f"
                            % (P.HEAD_Z - P.HEAD_H / 2.0)))
    print("  %-30s %12s" % ("lowest it reaches, at %+.1f deg" % at,
                            "Z %.2f" % low))
    print("  %-30s %12s" % ("column top today", "Z %.2f" % col_top()))
    print("")
    clear = low - col_top()
    # One threshold used to carry a message written for 1.46 mm, so after the
    # 2026-09-22 migration it announced NO ROOM AT ALL over 19.96 - a verdict
    # its own figure disproved on the line above. The alarm is for the case
    # that has no room; the near miss on 20 is rounding, not a finding.
    if clear < 5.0:
        print("  !! %.2f mm. THERE IS NO ROOM FOR A JOINT THERE AT ALL."
              % clear)
        print("     Not a flange, not a socket, not a stub projecting up -")
        print("     which is what this study was written to draw. The head")
        print("     is in that space for part of every tilt.")
        print("     Nothing had checked it: until ADR-0008 the axis was")
        print("     45 mm behind the head, and build-layout.py compares")
        print("     boxes standing still.")
    elif clear < WANT_CLEAR:
        print("  -> %.2f mm, which is ADR-0008's %.0f less %.2f of rounding:"
              % (clear, WANT_CLEAR, WANT_CLEAR - clear))
        print("     COL_TOP_GAP is held to the half-millimetre. It was")
        print("     1.46 mm until the migration ran on 2026-09-22.")
    else:
        print("  %.2f mm of clearance, which is room for a joint." % clear)
    gap = recorded_fork_gap()
    if gap:
        print("")
        print("  !! BUT THAT SPACE IS THE JOINT NOW. The 6061 plug and the")
        print("     fork's plate fill it, and the layout build measures the")
        print("     head shell's sweep against the fork at %.2f mm, at"
              % gap[0])
        print("     %+.1f deg. That is the running clearance - the tightest"
              % gap[1])
        print("     on the robot - not the %.2f mm above." % clear)
        plate = recorded_fork_gap("the fork plate")
        if plate and plate[0] > gap[0]:
            print("     It is the arms' side gap, the same at every angle;")
            print("     the plate itself clears by %.2f mm at %+.1f deg."
                  % plate)
        print("     The build refuses to run below %.2f mm, the gap the"
              % P.FORK_SWEEP_MIN)
        print("     8 mm plug flange left.")

    print("")
    print("-" * 72)
    print("  2. SO THE COLUMN TOP HAS TO COME DOWN, AND THE D435 SAYS HOW FAR")
    print("-" * 72)
    print("  COL_TOP_GAP is %.1f. Lowering it buys space under the sweep,"
          % P.COL_TOP_GAP)
    print("  until the column stops short of the depth camera at Z %.1f:"
          % d435_top())
    print("")
    print("  %-14s %12s %14s %s"
          % ("clear space", "COL_TOP_GAP", "column top", "vs the D435"))
    ok = []
    for c in (10.0, 20.0, 25.0, 30.0, 40.0):
        g = gap_for(c)
        t = col_top(g)
        fits = t > d435_top()
        print("  %11.0f mm %11.1f %12.1f    %s"
              % (c, g, t, "clear" if fits else "CUTS IT"))
        if fits:
            ok.append((c, g))
    print("")
    if ok:
        print("  -> the window is narrow: %.0f to %.0f mm of clear space,"
              % (ok[0][0], ok[-1][0]))
        print("     COL_TOP_GAP %.1f to %.1f. decisions.py takes %.1f."
              % (ok[0][1], ok[-1][1], want))
    else:
        print("  -> no gap clears the camera; the camera has to move first.")
    print("     params.py is NOT changed. That is geometry, so it belongs to")
    print("     the deliberate CAD migration and not to a study.")

    print("")
    print("-" * 72)
    print("  3. AND IT COSTS MOMENT")
    print("-" * 72)
    print("  the shove reaches the base down a longer arm:")
    print("")
    print("  %-22s %10s %14s" % ("", "arm", "at the base"))
    for label, g in (("as built", P.COL_TOP_GAP), ("wanted", want)):
        print("  %-22s %7.1f mm %11.1f N.m"
              % (label, P.HEAD_Z - col_top(g),
                 P.SHOVE_N * (P.HEAD_Z - col_top(g)) / 1000.0))
    print("")
    if abs(P.COL_TOP_GAP - want) < 1e-9:
        print("  -> THE SAME, because the migration ran on 2026-09-22. The")
        print("     arm this study asked for is the arm the model has, and")
        print("     the %+.0f %% it cost is already in every figure below."
              % (100.0 * ((P.HEAD_Z - col_top(want))
                          / (P.HEAD_Z - col_top(110.0)) - 1.0)))
    else:
        a = P.HEAD_Z - col_top(P.COL_TOP_GAP)
        b = P.HEAD_Z - col_top(want)
        print("  -> %+.0f %%. Making room for the joint makes the joint work"
              % (100.0 * (b / a - 1.0)))
        print("     harder, and every figure below is at the larger one.")

    print("")
    print("-" * 72)
    print("  4. THE ARMS")
    print("-" * 72)
    print("  two arms share %.0f N of shove, so each carries %.1f N.m at its"
          % (P.SHOVE_N, arm_moment(want)))
    print("  base. They bend about Y, so the DEPTH IN X carries it and the")
    print("  thickness in Y only sets how wide the fork gets:")
    print("")
    print("  %-10s %10s %12s %10s %12s"
          % ("t in Y", "d in X", "stress", "vs PETG", "fork width"))
    good = []
    for t in ARM_T:
        for d in ARM_D:
            s = arm_mpa(t, d, want)
            r = PETG_F / s
            print("  %8.0f mm %8.0f mm %8.1f MPa %8.1fx %9.0f mm"
                  % (t, d, s, r, fork_width(t)))
            if r >= 3.0:
                good.append((t, d, r))
    print("")
    if good:
        print("  -> %d of %d reach 3x. The fork is %.0f to %.0f mm across"
              % (len(good), len(ARM_T) * len(ARM_D),
                 fork_width(min(ARM_T)), fork_width(max(ARM_T))))
        print("     against a %.0f mm head, and nothing else is at that"
              % P.HEAD_W)
        print("     height - the mast cover ends %.1f mm lower at %.0f wide."
              % (P.COL_TOP_GAP, P.MAST_COVER_W))
    else:
        print("  -> none of these sections reaches 3x; the arms want more")
        print("     depth than the head's own %.0f mm leaves room for."
              % P.HEAD_L)
    print("     !! A PRINTED ARM IS WEAKEST ACROSS ITS LAYERS and these are")
    print("        bending stresses. An arm printed standing up has its")
    print("        layers square to the bending and is the worst case; the")
    print("        %.0f MPa assumed here is the in-plane figure." % PETG_F)

    print("")
    print("-" * 72)
    print("  5. THE JOINT AT THE BASE IS A FLANGE, NOT A SOCKET")
    print("-" * 72)
    print("  a face joint takes the moment as a couple ACROSS the flange, so")
    print("  the arm is its width and no depth is needed at all. That is the")
    print("  column's base plug upside down, whose flange carries %.1f N.m"
          % P.MAST_DESIGN_NM)
    print("  the same way.")
    print("")
    print("  %-14s %12s %14s %12s"
          % ("flange", "bolt spacing", "2 per row", "3 per row"))
    for w in (110.0, 130.0):
        print("  %11.0f mm %9.0f mm %11.0f N %10.0f N"
              % (w, w - 2 * FLANGE_EDGE, flange_bolt_n(w, 2, want),
                 flange_bolt_n(w, 3, want)))
    print("")
    print("  an M4 at a FULL preload is %.0f N - ADR-0007's sleeve puts that"
          % sh.preload_n(M4_AREA))
    print("  tension in metal: washer on the sleeve, sleeve on the plug, the")
    print("  PETG plate beside the clamp. Every arrangement above is inside it")
    print("  by a wide margin,")
    print("  and %.0f mm matched ColumnShroud's own width, which the mast"
          % 110.0)
    print("  cover replaced on 2026-09-23.")

    print("")
    print("-" * 72)
    print("  6. AND THE METAL GOES DOWN INSIDE THE TUBE")
    print("-" * 72)
    print("  tilt-yoke.py said every socket clashed with ColumnShroud. That")
    print("  is true of a socket on the OUTSIDE of the tube. The shroud is a")
    print("  shell AROUND the column, and the tube's bore is %.0f mm square"
          % (P.COL_SIDE - 2 * P.COL_WALL))
    print("  - a spigot inside it never meets the shroud. The clash was with")
    print("  the wrong surface.")
    print("")
    print("  %-14s %14s %16s %10s"
          % ("spigot", "couple", "M4 in the wall", "margin"))
    cap = AL["yield_mpa"] * 4.0 * P.COL_WALL
    deep = []
    for s in SPIGOT:
        f = spigot_n(s, want)
        print("  %11.0f mm %11.0f N %13.0f N %9.2fx" % (s, f, cap, cap / f))
        if cap / f >= 2.0:
            deep.append(s)
    print("")
    if deep:
        print("  -> %.0f mm reaches 2x and there is nothing below to stop it"
              % min(deep))
        print("     going deeper. Section 9 uses real bolt spacing instead.")
    else:
        print("  -> none of these depths reaches 2x on the tube wall.")

    secondary_structure()
    grown_plate_screen()
    plug_options()
    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  - IT DRAWS NOTHING. It asked for COL_TOP_GAP and got it: the")
    print("    migration ran on 2026-09-22 and params.py holds %.1f, which"
          % P.COL_TOP_GAP)
    print("    is what decisions.py wanted. The layout build draws the fork;")
    print("    this study only sizes it.")
    print("  - THE END STOPS ARE NOT DESIGNED, and ADR-0008 made them")
    print("    load-bearing: a back-drivable head turns under a shove until")
    print("    something stops it, and %.1f N.m arrives at whatever that is."
          % ty.shove_about_axis(P.HEAD_Z + P.HEAD_H / 2.0))
    print("  - every joint here is sized for a head that TURNS, so the")
    print("    shove reaches the fork through the pivot. A head held on its")
    print("    stop takes the shove's whole lever instead, and the cross")
    print("    bolts and - with the stop on the arms - the arm roots fall")
    print("    well short. tilt-stops.py sizes that case.")
    print("  - no bearing is sized and no drive is selected. The root")
    print("    estimate above still needs finite-plate and layer validation.")
    print("  - the plate is screened as its %.0f mm square. It runs to X %.0f"
          % (P.FORK_FLANGE, -P.FORK_PLATE_XR))
    print("    and %+.0f for the tilt stops (tilt-stops.py section 9); the"
          % P.FORK_PLATE_XF)
    print("    comparison above re-checks the nominal screens and root proxy.")
    print("  - the head is taken as a BOX. Its corners are the fillet radius")
    print("    rounder than that in the model, so the real sweep is slightly")
    print("    smaller and the clearance slightly better than %.2f mm."
          % clear)
    print("  - arm clearance of %.0f mm beside the head is ASSUMED, and it"
          % ARM_CLEAR)
    print("    has to hold through the whole sweep, not just upright.")
    print("=" * 72)


if __name__ == "__main__":
    main()
