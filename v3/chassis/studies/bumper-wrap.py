"""What wrapping the bumper band round the front corners does.

Run:  python chassis/studies/bumper-wrap.py    (plain python - no FreeCAD)

ADR-0034 wraps ADR-0013's band round each front corner to the side, in one
piece, at one stand-off all round, on slides along X; each end runs on along
the side as a straight tail held by a fixed guide on the side panel. Every
figure here is read from params.py's reserved room for it: the band's face
BAND_OUT off the skirt at rest, its back BAND_TOL off at full stroke,
BUMP_TRAVEL along X, BAND_TAIL and BAND_GUIDE_L. This asks:

  1. WIDTH      how wide the robot becomes by how far the band wraps, and
                where its end and its tail stand
  2. SENSING    how hard a push square to the band's face, across the front
                or partway round a corner, must be to drive the band back,
                and the angle past which it jams: on the corner slides and
                the end guides, and on the corner slides alone
  3. CASTERS    whether a caster swivelled outward pokes past the band in
                plan, and how far under the band's corner it stays
  4. TURNING    whether the wrap changes the turning circle
  5. COVERAGE   which part of the band meets an obstacle in a spin, an arc
                turn and straight ahead
  6. THE OTHER  a band whose stand-off narrows round the corner, which the
     SHAPE      owner can still ask for, and the passage it gives

THE FRICTION IS ASSUMED. No slide or guide is chosen, so
params.BAND_SLIDE_MU and BAND_FACE_MU are ranges, and every sensing figure
moves with them. Past the jam angle the band guards and does not sense;
nothing here says software senses a contact there.

Standalone: imports no CAD, builds nothing. Reads params.py, the passage
target params.PASSAGE_MAX among it, and takes the outline and the casters'
turning circle from base-envelope.py rather than restating them.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

_spec = importlib.util.spec_from_file_location(
    "base_envelope", paths.study("base-envelope.py"))
be = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(be)

G = 9.81

# The front-left corner's arc, (CX, CY) and radius R; the right is its mirror.
CX, CY = P.BASE_XF - P.CORNER_RF, P.BASE_Y - P.CORNER_RF
R = P.CORNER_RF
FACE = R + P.BAND_OUT            # the band's face at rest, from (CX, CY)
STROKE = P.BUMP_TRAVEL

# The casters, swivelling: the front-left pivot and its swing.
KX, KY = P.CASTER_F, P.CASTER_YF
SWING = P.CASTER_SWING
CASTER_HALF = max(y for _n, _x, y in P.CASTER_PAIRS) + SWING

# The ASSUMED friction's ends: at each guide's reaction, and along the face.
MUS = P.BAND_SLIDE_MU
FACE_MUS = P.BAND_FACE_MU
FRICTIONS = [(m, f) for m in MUS for f in FACE_MUS]
PAIRS = ", ".join("%.1f / %.1f" % mf for mf in FRICTIONS)

# The face's bottom: across the front, and round the corners above deck 1.
Z_FRONT, Z_CORNER = P.BAND_Z0, P.DECK_Z + P.DECK_T

# Each push square to the face: (label, phi round the corner, |Y| head-on on
# the front face or None).
PUSHES = (("centre, Y 0", 0.0, 0.0),
          ("phi 0, Y %.0f" % CY, 0.0, None),
          ("phi 30", 30.0, None), ("phi 45", 45.0, None),
          ("phi 60", 60.0, None), ("phi 75", 75.0, None))

# What the other shape keeps a caster's reach inside its face by. The
# constant stand-off keeps a little over this at its tightest, so the two
# shapes are held to the same rule.
TAPER_CASTER_GAP = 2.0


def face_point(phi, r=FACE):
    """(X, Y) of a point on the band, r from the corner centre, phi deg round."""
    p = math.radians(phi)
    return CX + r * math.cos(p), CY + r * math.sin(p)


def passage(wrap):
    """(the robot's width at rest, what sets it) with the band wrapped `wrap`
    deg. The band's face reaches its widest at the wrap or at 90 deg."""
    half = {"the skirt": P.BASE_Y, "the casters": CASTER_HALF,
            "the band": P.band_face_y(min(wrap, 90.0))}
    what = max(half, key=half.get)
    return 2 * half[what], what


def from_axle(x, y):
    return math.hypot(x - P.AXLE_X, y)


def caster_reach(phi):
    """How far from the corner centre a caster swivelled outward reaches,
    along the ray at phi deg; None where the ray misses its swing."""
    ux, uy = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    kx, ky = KX - CX, KY - CY
    b = ux * kx + uy * ky
    disc = b * b - (kx * kx + ky * ky - SWING * SWING)
    return b + math.sqrt(disc) if disc >= 0 else None


def stroke_need(phi):
    """The least back radius from the corner centre at phi deg that, moved
    STROKE back along X, still stands BAND_TOL off the skirt anywhere on the
    outline - the corner's arc or the side behind it."""
    def off(rb):
        x, y = face_point(phi, rb)
        return -be.clearance(x - STROKE, y)
    lo, hi = R, FACE
    assert off(hi) >= P.BAND_TOL, phi
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if off(mid) >= P.BAND_TOL:
            hi = mid
        else:
            lo = mid
    return hi


def taper_face(phi):
    """The other shape's face radius at phi deg: what the stroke needs, or a
    caster's reach plus TAPER_CASTER_GAP, whichever is further out."""
    need = stroke_need(phi) + P.BAND_T
    reach = caster_reach(phi)
    return max(need, reach + TAPER_CASTER_GAP) if reach else need


def cell(t):
    return "%5.2f" % t if t < float("inf") else " jams"


def trip_table(end_guides):
    """params.band_trip() for each push, at the guides' height and then at
    the face's bottom, at every slide and face friction."""
    print("   %-14s %s | %s" % ("guides' mu", " ".join("%5.1f" % m for m, _f
                                                    in FRICTIONS),
                                " ".join("%5.1f" % m for m, _f in FRICTIONS)))
    print("   %-14s %s | %s" % ("face's mu", " ".join("%5.1f" % f for _m, f
                                                   in FRICTIONS),
                                " ".join("%5.1f" % f for _m, f in FRICTIONS)))
    for label, phi, y in PUSHES:
        low = Z_FRONT if phi == 0.0 else Z_CORNER
        cells = [cell(P.band_trip(phi, m, f, z, y, end_guides))
                 for z in (P.BAND_GUIDE_Z, low) for m, f in FRICTIONS]
        print("   %-14s %s | %s" % (label, " ".join(cells[:4]),
                                    " ".join(cells[4:])))


def main():
    target = P.PASSAGE_MAX
    far_phi = math.degrees(math.atan2(CY, CX - P.AXLE_X))
    far_r = from_axle(CX, CY) + FACE
    tail0, tail1 = P.band_tail_x(0.0), P.band_tail_x(STROKE)
    y_band = P.BASE_Y + P.BAND_OUT

    print("THE BAND'S ROOM, from params.py")
    print("-" * 74)
    print("  each front corner R%.0f about (%.0f, +-%.0f); the band's face at rest"
          % (R, CX, CY))
    print("  %.0f mm off the skirt (R%.0f), its back %.0f off at full stroke and %.0f"
          % (P.BAND_OUT, FACE, P.BAND_TOL, P.BAND_TOL + STROKE))
    print("  at rest, a %.0f mm wall, a %.0f mm stroke along X. Across the front it"
          % (P.BAND_T, STROKE))
    print("  reaches down to Z %.0f; round the corners it stays above deck 1, Z %.0f"
          % (Z_FRONT, Z_CORNER))
    print("  to %.0f. params.BAND_WRAP is %.0f deg. A caster swivelled sideways"
          % (P.BAND_Z1, P.BAND_WRAP))
    print("  reaches |Y| %.1f, on its ASSUMED %.0f mm trail."
          % (CASTER_HALF, P.CASTER_TRAIL))

    print("")
    print("1. WIDTH - by how far round each corner the band wraps")
    print("-" * 74)
    print("  wrap   face |Y|  passage  set by        end at rest      end at full"
          "  end from")
    print("   deg       mm       mm                   X, Y mm          stroke X mm"
          "  the axle mm")
    for w in (60.0, 70.0, 80.0, 90.0):
        width, what = passage(w)
        ex, ey = face_point(w)
        print("  %4.1f   %7.1f  %7.1f  %-12s  %6.1f, %5.1f     %6.1f       %6.1f"
              % (w, P.band_face_y(w), width, what, ex, ey, ex - STROKE,
                 from_axle(ex, ey)))
    width, what = passage(P.BAND_WRAP)
    print("  wrapped %.0f deg the robot is %.1f mm wide, set by %s, %s the %.0f mm"
          % (P.BAND_WRAP, width, what,
             "inside" if width <= target else "OUTSIDE", target))
    print("  target; params.passage_width() gives %.1f mm, set by %s."
          % P.passage_width())
    assert width <= target, "the band breaks the passage target"
    assert math.isclose(P.passage_width()[0], width) \
        and P.passage_width()[1] == what, "params.passage_width() disagrees"
    print("  past its 90 deg point each end runs on along the side as a straight")
    print("  tail, params.BAND_TAIL %.0f mm: the %.0f mm stroke and the %.0f mm its guide"
          % (P.BAND_TAIL, STROKE, P.BAND_GUIDE_L))
    print("  holds it over, params.BAND_GUIDE_L, ASSUMED. The tail stands at X %.0f to"
          % tail0[0])
    print("  %.0f at rest and %.0f to %.0f at full stroke, |Y| %.0f to %.0f; its guide on"
          % (tail0[1], tail1[0], tail1[1], y_band - P.BAND_T, y_band))
    print("  the side panel over X %.0f to %.0f, where the tail always is."
          % P.BAND_GUIDE_X)
    assert P.BAND_GUIDE_X == (tail0[0], tail1[1])

    print("")
    print("2. SENSING - a push square to the face")
    print("-" * 74)
    xm, base = P.band_stations()
    slide_x = sum(P.BAND_SLIDE_X) / 2.0
    guide_x = sum(P.BAND_GUIDE_X) / 2.0
    print("  params.band_trip(): the band one rigid body guided in Y and Z at two")
    print("  stations along X, the corner slides' bushing at X %.1f and the end"
          % slide_x)
    print("  guides' at X %.1f, %.1f mm apart (params.BAND_GUIDE_BASE). Their"
          % (guide_x, base))
    print("  reactions carry a push's side force, its yaw and its pitch about the")
    print("  guides' Z %.0f, each shared equally by a station's left and right guide;"
          % P.BAND_GUIDE_Z)
    print("  friction mu at each, and mu_face along the face where what it meets")
    print("  slides along it, as when the robot spins, taken the way that needs the")
    print("  larger push; the springs act on the guides' line. ASSUMED: mu %.1f / %.1f"
          % MUS)
    print("  (params.BAND_SLIDE_MU), mu_face %.1f / %.1f (params.BAND_FACE_MU); no"
          % FACE_MUS)
    print("  slide or guide is chosen.")
    print("  times a head-on push at the centre at the guides' Z %.0f it takes to"
          % P.BAND_GUIDE_Z)
    print("  drive the band back, at the guides' Z %.0f | at the face's bottom, Z %.0f"
          % (P.BAND_GUIDE_Z, Z_FRONT))
    print("  across the front and %.0f round the corners; 'jams' where no push does:"
          % Z_CORNER)
    assert abs(base - (slide_x - guide_x)) < 1e-9 and base == P.BAND_GUIDE_BASE
    trip_table(True)
    jams = [P.band_jam(m, f) for m, f in FRICTIONS]
    jams_low = [P.band_jam(m, f, Z_CORNER) for m, f in FRICTIONS]
    print("  it jams past (params.band_jam), at mu / mu_face")
    print("  %s:" % PAIRS)
    print("    at the guides' height   %s deg round a corner"
          % " / ".join("%.1f" % j for j in jams))
    print("    at the corner's bottom  %s"
          % " / ".join("%.1f" % j for j in jams_low))
    print("  past that the band guards - it stops the hit - and does not sense it.")
    slide_base = P.band_stations(False)[1]
    print("")
    print("  on the corner slides alone, without the end guides: their %.0f mm"
          % slide_base)
    print("  bushing, the longest the corner room allows behind its rod's %.0f mm"
          % STROKE)
    print("  stroke, is the whole guide base:")
    trip_table(False)
    jams_slides = [P.band_jam(m, f, end_guides=False) for m, f in FRICTIONS]
    print("  it jams from %s deg round a corner, at every"
          % " / ".join("%.1f" % j for j in jams_slides))
    print("  friction: the end guides are what let it sense.")

    print("")
    print("  past the jam angle nothing senses the contact, and nothing stops a push")
    print("  on an obstacle that yields. The motors' current limit only caps the")
    print("  force, and no more than the drive tyres can push:")
    weight = P.ROBOT_KG * G
    lever = P.FRONT_SUPPORT_X - P.CG_X_MM
    span = P.FRONT_SUPPORT_X - P.AXLE_X
    load = weight * lever / span
    push = P.SIM_GRIP * load
    print("  the tyres carry %.1f N of the modelled %.2f kg standing, the CG %.1f mm"
          % (load, P.ROBOT_KG, lever))
    print("  behind the front patches, %.0f from them to the axle; at the sim's"
          % span)
    print("  ASSUMED grip %.1f (params.SIM_GRIP) they push %.0f N. A push at the"
          % (P.SIM_GRIP, push))
    print("  band's height loads them more: met at the guides' Z %.0f, %.0f N."
          % (P.BAND_GUIDE_Z, P.SIM_GRIP * weight * lever
             / (span - P.SIM_GRIP * P.BAND_GUIDE_Z)))

    print("")
    print("3. CASTERS - a front caster swivelled outward, against the band")
    print("-" * 74)
    kx, ky = KX - CX, KY - CY
    d = math.hypot(kx, ky)
    mid = math.degrees(math.atan2(ky, kx))
    half = math.degrees(math.acos((d * d + R * R - SWING * SWING) / (2 * d * R)))
    out = d + SWING - R
    print("  in plan it pokes outside the skirt's corner arc from %.1f to %.1f deg,"
          % (mid - half, mid + half))
    print("  by up to %.1f mm at %.1f deg; the band's face at rest clears it by"
          % (out, mid))
    face_gap = FACE - (d + SWING)
    print("  %.1f mm at worst, so nothing of a caster stands outside the band." % face_gap)
    strip = math.hypot(P.BASE_XF + P.BAND_TOL - KX, KY - CY) - SWING
    print("  below deck 1 the band runs across the front only, |Y| <= %.0f, and"
          % CY)
    print("  clears the swing there by %.1f mm at full stroke. Round the corners it"
          % strip)
    over = Z_CORNER - P.CASTER_H
    print("  stands above deck 1, from Z %.0f, %.0f mm over the sweep's top at Z %.0f,"
          % (Z_CORNER, over, P.CASTER_H))
    print("  so pushed in over a caster it meets nothing.")
    assert face_gap > 0 and strip > 0 and over > 0, "the band meets a caster"

    print("")
    print("4. TURNING - on the spot, about the middle of the drive axle")
    print("-" * 74)
    casters = be.turning_circle(be.TODAY)
    print("  the band's farthest point from the axle is %.1f deg round each corner,"
          % far_phi)
    print("  %.1f mm out: a %.0f mm turning circle against the casters' %.0f."
          % (far_r, 2 * far_r, casters))
    print("  Any wrap past %.1f deg reaches it, so the wrap to %.0f deg does not"
          % (far_phi, P.BAND_WRAP))
    print("  change the turning circle, and the tails, behind the corner, stand")
    print("  nearer the axle.")
    assert far_phi <= P.BAND_WRAP
    assert from_axle(tail0[1], y_band) < far_r

    print("")
    print("5. COVERAGE - which part of the band meets an obstacle first")
    print("-" * 74)
    print("  spinning on the spot: the band's face, its radius from the axle by")
    print("  the angle round the corner")
    end_r = from_axle(*face_point(min(P.BAND_WRAP, 90.0)))
    for phi in (far_phi, 30.0, 45.0, 60.0, 70.0, 80.0, 90.0):
        print("    %4.1f deg  %6.1f mm" % (phi, from_axle(*face_point(phi))))
    tail_r = from_axle(tail0[0], y_band)
    guide_r = from_axle(P.BAND_GUIDE_X[0], P.BASE_Y)
    side_r = from_axle(CX, P.BASE_Y)
    print("    the tail's face at rest, from X %.0f back to its end at X %.0f:"
          % (tail0[1], tail0[0]))
    print("              %6.1f to %.1f mm" % (end_r, tail_r))
    print("  so a post %.1f to %.1f mm from the axle meets the face, %.1f to %.1f"
          % (end_r, far_r, tail_r, end_r))
    print("  the tail, a side load its guide takes; one closer in meets the tail's")
    print("  end, its guide or the bare skirt, whose side is %.1f mm out at the"
          % guide_r)
    print("  guide's back end, X %.0f, and %.1f at the corner's tangent point."
          % (P.BAND_GUIDE_X[0], side_r))
    print("  an arc turn about a centre on the axle's line, off the robot's middle")
    print("  to the inside, leads with the outer corner at atan2(%.0f + offset, %.0f)"
          % (CY, CX - P.AXLE_X))
    print("  round it; the band takes that leading point for turn centres up to:")
    for w in (60.0, 70.0, 80.0):
        print("    wrapped %2.0f deg  %6.0f mm off"
              % (w, (CX - P.AXLE_X) * math.tan(math.radians(w)) - CY))
    print("    wrapped 90 deg  every turn centre")
    straight = math.degrees(math.asin((P.BASE_Y - CY) / FACE))
    print("  straight ahead: a post at |Y| %.0f, the skirt's widest, meets the face"
          % P.BASE_Y)
    print("  %.1f deg round the corner. Short of the jam the band senses a post"
          % straight)
    print("  out to |Y| %s mm at the guides' height,"
          % " / ".join("%.1f" % P.band_face_y(j) for j in jams))
    print("  at mu / mu_face %s," % PAIRS)
    print("  and guards the rest out to its face's %.1f; a post at |Y| %.0f is"
          % (P.band_face_y(90.0), P.BASE_Y))
    print("  past the jam at %s."
          % " and ".join("%.1f / %.1f" % mf for mf, j in zip(FRICTIONS, jams)
                         if j < straight))

    print("")
    print("6. THE OTHER SHAPE - a stand-off that narrows round the corner")
    print("-" * 74)
    print("  its face no nearer the corner centre than the %.0f mm stroke along X"
          % STROKE)
    print("  needs, with its %.0f mm off the skirt and its %.0f mm wall, nor than a"
          % (P.BAND_TOL, P.BAND_T))
    print("  caster's reach plus %.0f mm:" % TAPER_CASTER_GAP)
    print("   phi deg  stroke needs  caster + %.0f  face R  stand-off  face |Y|"
          % TAPER_CASTER_GAP)
    for phi in (0.0, 30.0, mid, 60.0, 70.0, 80.0, 90.0):
        reach = caster_reach(phi)
        f = taper_face(phi)
        print("   %5.1f    %8.1f      %8s    %6.1f   %6.1f     %6.1f"
              % (phi, stroke_need(phi) + P.BAND_T,
                 "%.1f" % (reach + TAPER_CASTER_GAP) if reach else "-",
                 f, f - R, CY + f * math.sin(math.radians(phi))))
    steps = [k / 10.0 for k in range(901)]
    by_caster = [p for p in steps if caster_reach(p)
                 and caster_reach(p) + TAPER_CASTER_GAP > stroke_need(p) + P.BAND_T]
    print("  the casters' reach sets it from %.1f to %.1f deg, the stroke elsewhere."
          % (by_caster[0], by_caster[-1]))
    widest = max(steps, key=lambda p: taper_face(p) * math.sin(math.radians(p)))
    taper_half = CY + taper_face(widest) * math.sin(math.radians(widest))
    taper_pass = 2 * max(taper_half, CASTER_HALF, P.BASE_Y)
    print("  wrapped to 90 deg it is widest at %.1f deg: a %.1f mm passage against"
          % (widest, taper_pass))
    print("  the constant stand-off's %.1f, every caster still inside its face."
          % width)
    print("  params.band_trip() takes the constant stand-off's face; a narrowing")
    print("  face moves each push's line, and its figures are not computed here.")
    assert taper_pass <= width


if __name__ == "__main__":
    main()
