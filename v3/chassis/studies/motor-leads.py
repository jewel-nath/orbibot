"""Whether each motor's cable reaches the driver along the room kept for it.

Run:  python chassis/studies/motor-leads.py    (plain python - no FreeCAD)

ADR-0033 turned the driver across the robot so each end faces its own motor.
Both motors' cables reach it if the vendor's 600 mm runs from the shaft's
end; from the motor's inboard face both are short (WHAT MOVES IT, below).
The build reserves a
room round each lead's route, params.motor_lead_route(), with the jacket's
corners bent at params.LEAD_BEND_R, checks that nothing stands in it and
that each of the jacket's legs holds its bends, and prints its length. A
length is not a fit: the route's legs are straight lines from point to
point, which no cable follows. This holds the route, with what a real
harness needs on top of it, to the cable the motor's drawing gives.

THE CABLE IS 600 +- 50 mm, AND THAT IS ALL THE DRAWING SAYS. The figure is a
leader on the jacket, not a dimension with two ends, so it does not say what
it is measured from or to, nor how long each branch is past the split. This
study holds each plug's mating face to 600 mm from the shaft's end, where the
jacket leaves the motor, and reports the margin at the tolerance's low end.

EVERY ALLOWANCE IS ASSUMED. The vendor gives no bend radius, no diameter and
no shielding, and no harness is designed. Each is a named constant, here or
in params.py, and the output labels it.

Standalone: imports no CAD. Reads params.py and vendor_specs.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P
import vendor_specs as V

# The motor's cable, vendor_specs.MOTOR_CABLE_MM, from this drawing's page 1.
DRAWING = os.path.join(paths.WORKSPACE, "vendor", "zltech",
                       "motor-zllg65asm250-4096-v2.0", "drawing.pdf")
assert os.path.exists(DRAWING), DRAWING
CABLE = V.MOTOR_CABLE_MM
CABLE_TOL = V.MOTOR_CABLE_TOL_MM

JACKET_D = P.LEAD_JACKET_D   # ASSUMED, the motor STEP's; see params.py
# ASSUMED, params.LEAD_BEND_R: the vendor gives no bend radius. One that is
# shielded or flexes asks more, so the study also prints twice it.
BEND_R = P.LEAD_BEND_R
# ASSUMED: enough to unplug only - to draw each plug out of its header and
# lay it clear of the driver's end with the driver in place. Not enough to
# lift the driver out with the leads on. No service procedure is written.
SERVICE = 50.0

ENDS = (("power", "the power terminal block"),
        ("signal", "the encoder header"))
# Past the split the branches' corners, along each from the split.
BRANCH_TURNS = {"power": ("at the split, in to the power terminal",),
                "signal": ("at the split, up the driver's end",
                           "in to the encoder header")}
# One turn of the jacket's slack round the loop room, at the bend's radius.
TURN = 2.0 * math.pi * BEND_R


def leg_name(a, b):
    """What a leg of the jacket is, read from its direction against the
    route params.py lays: (what it is, its short name). A leg the route does
    not lay stops the study rather than shifting its label."""
    dx, dy, dz = (q - p for p, q in zip(a, b))
    flat = math.hypot(dx, dy)
    if flat < 1e-6:
        return "up through deck 1", "the rise"
    if abs(dz) > 1e-6:
        assert math.isclose(math.degrees(math.atan2(dz, flat)),
                            P.LEAD_CLIMB_DEG), (a, b)
        return "climbing at %.0f deg to the lane" % P.LEAD_CLIMB_DEG, \
            "the climb"
    if abs(dx) < 1e-6:
        return "straight out of the shaft, inboard", "the shaft's leg"
    if abs(dy) < 1e-6:
        assert math.isclose(a[2], P.LEAD_LANE_Z), (a, b)
        return "along the lane, under the spine", "the lane"
    assert math.isclose(math.degrees(math.atan2(abs(dy), dx)),
                        P.LEAD_JOG_DEG), (a, b)
    return "out at %.0f deg toward the hole" % P.LEAD_JOG_DEG, "the jog"


def jacket_legs(sy=1):
    """Each of the jacket's legs, from the shaft's end, as leg_name()."""
    jacket = P.lead_jacket(sy)
    return [leg_name(a, b) for a, b in zip(jacket, jacket[1:])]


def jacket_turns(sy=1):
    """Each of the jacket's corners, named by the legs either side."""
    legs = jacket_legs(sy)
    return ["%s into %s" % (a[1], b[1]) for a, b in zip(legs, legs[1:])]


def paths_of(sy, dz=0.0):
    """Each plug's whole path from the shaft's end, the axle `dz` above its
    middle: {end: list of (x, y, z)}. The jacket is params.lead_jacket(), up
    to the split; the power branch is the run's rest, the signal branch the
    route's own."""
    run, branch = P.motor_lead_route(sy)
    jacket = P.lead_jacket(sy)
    # Only the shaft's end moves with the axle: the lane it turns into runs
    # under the tie bracket and the spine, which are fixed to the dropouts.
    x, y, z = jacket[0]
    shaft = [(x, y, z + dz)]
    return {"power": shaft + run[1:],
            "signal": shaft + jacket[1:] + branch[1:]}


def turns(end, pts):
    """(label, angle) of each corner along an end's path."""
    labels = jacket_turns() + list(BRANCH_TURNS[end])
    angles = P.route_corners(pts)
    assert len(labels) == len(angles), (end, len(angles))
    return list(zip(labels, angles))


def bend_extra(theta, r):
    """What a bend of radius r costs over a square corner it rides outside:
    the cable keeps the corner's point on the inside of its bend, so the arc
    replaces its own chord. Exact where the legs are long."""
    return r * (theta - 2.0 * math.sin(theta / 2.0))


def short_legs(sy, r):
    """The jacket's legs too short to hold a bend of radius r at each of
    their ends, params.bend_room(): (leg, needs, has). The jacket leaves the
    shaft straight, so its first leg holds the whole of its first bend; past
    the split the branches bend."""
    legs = jacket_legs(sy)
    return [(legs[k][0], need, have) for k, (need, have)
            in enumerate(P.bend_room(P.lead_jacket(sy), r))
            if need > have + 1e-9]


def face_route(pts, r):
    """A cable tied along the faces it passes, not across the diagonals the
    route cuts through open space: each such leg's travel along X, Y and Z,
    and a square corner, bent at r, at each turn between them. An axis it
    moves along by no more than its room's radius it takes within the room.
    Returns (extra length, legs re-routed)."""
    extra, legs = 0.0, 0
    for a, b in zip(pts, pts[1:]):
        d = [abs(q - p) for p, q in zip(a, b)]
        axes = sum(1 for v in d if v > P.LEAD_ROOM_D / 2.0)
        if axes > 1:
            legs += 1
            extra += (sum(d) - math.dist(a, b)
                      + (axes - 1) * bend_extra(math.pi / 2.0, r))
    return extra, legs


def room_bends(sy, r=BEND_R):
    """What the jacket's corners bent at r inside each corner, as the build
    draws its room, take off the square route."""
    jacket = P.lead_jacket(sy)
    return P.route_length(jacket) - P.route_length(jacket, r)


def budget(sy, r=BEND_R):
    """{end: (route, bends, slot, service, faces)} on the `sy` side."""
    mid = paths_of(sy)
    out = {}
    for end, _label in ENDS:
        pts = mid[end]
        route = P.route_length(pts)
        bends = sum(bend_extra(t, r) for _l, t in turns(end, pts))
        slot = max(P.route_length(paths_of(sy, dz)[end])
                   for _name, dz in P.SLOT_SETTINGS) - route
        faces, _legs = face_route(pts, r)
        out[end] = (route, bends, slot, SERVICE, faces)
    return out


def main():
    print("THE CABLE AND THE ROUTE")
    print("-" * 72)
    print("  the motor's cable is %.0f +- %.0f mm on its drawing, page 1:"
          % (CABLE, CABLE_TOL))
    print("  %s"
          % os.path.relpath(DRAWING, paths.WORKSPACE).replace("\\", "/"))
    print("  It is a leader on the jacket, with no dimension's ends, so where")
    print("  it is measured from and to is not stated. Held here: each plug's")
    print("  mating face %.0f mm from the shaft's end, where the jacket"
          % CABLE)
    print("  leaves it.")
    run = P.motor_lead_route(1)[0]
    jacket = P.lead_jacket(1)
    print("  the route, params.motor_lead_route(): out of the shaft's end at")
    print("  X %.0f, Y +-%.0f, Z %.1f, inboard to Y +-%.0f, climbing at %.0f deg"
          % (run[0][0], run[0][1], run[0][2], P.LEAD_LANE_Y,
             P.LEAD_CLIMB_DEG))
    print("  to a lane at Z %.0f just under the spine, held by %d P-clips a"
          % (P.LEAD_LANE_Z, len(P.LEAD_CLIP_X)))
    print("  side at X %s (ASSUMED, on %s taps in the"
          % (", ".join("%+.0f" % x for x in P.LEAD_CLIP_X), P.LEAD_CLIP_M))
    print("  spine), forward to X %.1f, out at %.0f deg past a slack loop room"
          % (run[3][0], P.LEAD_JOG_DEG))
    print("  under deck 1, and up through a %.0f mm hole in deck 1 at X %.1f,"
          % ((P.LEAD_HOLE_D,) + P.LEAD_HOLE[:1]))
    print("  Y +-%.0f, to the split at Z %.1f beside the driver's end. The"
          % (P.LEAD_HOLE[1], jacket[-1][2]))
    print("  build reserves a %.0f mm room round it, ASSUMED. Its corners"
          % P.LEAD_ROOM_D)
    print("  square:")

    for sy, side in ((1, "left"), (-1, "right")):
        got = paths_of(sy)
        print("    the %-7s to %s %.1f mm,"
              % (side + "'s", ENDS[0][1], P.route_length(got["power"])))
        print("    %11s to %s %.1f mm"
              % ("", ENDS[1][1], P.route_length(got["signal"])))

    print()
    print("THE CORNERS, AT AN ASSUMED %.0f mm BEND ON THE JACKET" % BEND_R)
    print("-" * 72)
    print("  params.LEAD_BEND_R, %.1f x the %.0f mm jacket the motor's STEP"
          % (BEND_R / JACKET_D, JACKET_D))
    print("  draws; the vendor gives no radius. The build draws the jacket's")
    print("  room round each corner bent at it, inside the corner: laid on")
    print("  those bends the lead is %.1f mm shorter than its square route."
          % room_bends(1))
    print("  How it is dressed is not designed, so the long side is taken:")
    print("  each corner ridden round its outside, the arc keeping the")
    print("  corner's point inside it and replacing its own chord. The left")
    print("  lead's corners; the right's mirror them:")
    mid = paths_of(1)
    print("    corner%35s turns    the bend adds" % "")
    seen = set()
    for end, _label in ENDS:
        for label, t in turns(end, mid[end]):
            if label not in seen:
                seen.add(label)
                print("    %-40s %5.1f deg   %5.2f mm"
                      % (label, math.degrees(t), bend_extra(t, BEND_R)))
    print("  the power lead takes the first %d corners; the signal lead the"
          % (len(jacket_turns()) + 1))
    print("  first %d and the last %d. Past the split the branches bend"
          % (len(jacket_turns()), len(BRANCH_TURNS["signal"])))
    print("  tighter than the jacket, so there this is the long side.")
    print()
    print("  where a leg of the jacket is too short to hold the bend at each")
    print("  of its ends, the cable cannot follow the route and leaves its")
    print("  room, by an amount and to a place nothing checks:")
    short = short_legs(1, BEND_R)
    for leg, need, have in short:
        print("    %-30s needs %5.1f mm, has %5.1f" % (leg, need, have))
    if not short:
        spare, leg = min((have - need, jacket_legs()[k][0])
                         for k, (need, have)
                         in enumerate(P.bend_room(jacket, BEND_R)))
        print("    none; the least spare is %.1f mm, %s" % (spare, leg))

    print()
    print("WHAT EACH LEAD NEEDS, AND WHAT THE CABLE LEAVES")
    print("-" * 72)
    rows, right = budget(1), budget(-1)
    for end, _label in ENDS:
        assert all(abs(a - b) < 1e-6 for a, b in zip(rows[end], right[end]))
    print("  both sides alike, mm"
          "                     power terminal  encoder header")
    labels = ("the route, corners square",
              "+ bends at %.0f mm, ASSUMED" % BEND_R,
              "+ the axle's slot, +-%.0f mm, at its worst"
              % (P.SLOT_ADJUST / 2.0),
              "+ service slack, enough to unplug only",
              "+ tied along the faces, ASSUMED")
    for k, label in enumerate(labels):
        print("    %-40s %8.1f        %8.1f"
              % (label, rows["power"][k], rows["signal"][k]))
    need = {end: sum(rows[end]) for end, _l in ENDS}
    print("    %-40s %8.1f        %8.1f"
          % ("needs", need["power"], need["signal"]))
    low = CABLE - CABLE_TOL
    for length, what in ((low, "the drawing's low end"), (CABLE, "nominal")):
        print("    %-40s %+8.1f        %+8.1f"
              % ("left at %.0f mm, %s" % (length, what),
                 length - need["power"], length - need["signal"]))
    _x, legs = face_route(mid["signal"], BEND_R)
    print("  the slot: the axle's setting in its slot moves the shaft's end")
    print("  and not the lane it turns into, so the first leg slopes.")
    print("  the faces: %d of the jacket's legs %s open space on a"
          % (legs, "crosses" if legs == 1 else "cross"))
    print("  diagonal. Tied along the faces instead, each runs along the axes")
    print("  it crosses, with a corner bent as above at each turn between")
    print("  them: the long end of how it can be dressed, and conservative,")
    print("  since the clips hold the lane and nothing makes the climb or")
    print("  the jog follow a face.")
    worst = min((low - need[end], end) for end, _l in ENDS)[1]
    left = low - need[worst]
    print()
    print("  -> at %.0f mm, with every allowance at its long end, the %s lead"
          % (low, worst))
    if left >= 0:
        print("     has %.1f mm to spare: it reaches." % left)
    else:
        print("     is %.1f mm SHORT." % -left)
    diag = left + rows[worst][4]
    laid = diag + rows[worst][1] + room_bends(1)
    print("     Tied along the route's own diagonals, it has %+.1f mm; laid"
          % diag)
    print("     on the room's own %.0f mm bends as well, %+.1f mm."
          % (BEND_R, laid))

    print()
    print("THE SLACK AND ITS LOOP ROOM")
    print("-" * 72)
    # What the cable leaves past the signal lead's needs is stored as turns
    # of the jacket in the loop room; the power branch's extra stays past
    # the split.
    held = int(P.LEAD_LOOP_T // JACKET_D)
    print("  the build reserves a loop room under deck 1 round the foot of")
    print("  each rise, %.0f mm across and %.0f mm deep (ASSUMED): %d turns of"
          % (P.LEAD_LOOP_D, P.LEAD_LOOP_T, held))
    print("  the %.0f mm jacket at the %.0f mm bend, %.1f mm a turn, %.1f mm in all."
          % (JACKET_D, BEND_R, TURN, held * TURN))
    print("  what it holds is the service slack and whatever the cable leaves")
    print("  past the signal lead's needs, which the power lead's are under")
    print("  by %.1f mm, kept past the split:"
          % (need["signal"] - need["power"]))
    print("    %-12s %12s %20s" % ("cable", "to store", "laid on the bends"))
    for length in (low, CABLE, CABLE + CABLE_TOL):
        store = length - need["signal"] + SERVICE
        short = store + rows["signal"][4] + rows["signal"][1] + room_bends(1)
        print("    %-12s %9.1f mm %17.1f mm"
              % ("%.0f mm" % length, store, short))
    most = (CABLE + CABLE_TOL - need["signal"] + SERVICE + rows["signal"][4]
            + rows["signal"][1] + room_bends(1))
    print("  -> at most %.1f mm, %.2f turns, %s the room's %d."
          % (most, most / TURN, "inside" if most <= held * TURN else
             "OVER", held))

    print()
    print("WHAT MOVES IT")
    print("-" * 72)
    print("  if the %.0f mm is measured from the motor's inboard face, the"
          % CABLE)
    print("  shaft's %.0f mm (params.AXLE_LEN) is inside it: every margin"
          % P.AXLE_LEN)
    print("  above falls by %.0f. At %.0f the power lead keeps %+.1f mm and the"
          % (P.AXLE_LEN, low, low - need["power"] - P.AXLE_LEN))
    print("  signal lead %+.1f mm; laid on the room's own bends, %+.1f."
          % (low - need["signal"] - P.AXLE_LEN, laid - P.AXLE_LEN))
    r2 = 2.0 * BEND_R
    twice = budget(1, r2)
    print("  at a %.0f mm bend, %.0f x the jacket, the bends and the faces"
          % (r2, r2 / JACKET_D))
    print("  take %.1f / %.1f mm more: at %.0f the power lead keeps %+.1f mm"
          % (sum(twice["power"]) - need["power"],
             sum(twice["signal"]) - need["signal"], low,
             low - sum(twice["power"])))
    print("  and the signal lead %+.1f mm. But the build's room is bent at"
          % (low - sum(twice["signal"])))
    print("  %.0f, and %d of the jacket's legs are too short to hold %.0f:"
          % (BEND_R, len(short_legs(1, r2)), r2))
    for leg, need2, have in short_legs(1, r2):
        print("    %-30s needs %5.1f mm, has %5.1f" % (leg, need2, have))
    print("  there the cable leaves the route, so at %.0f these margins are"
          % r2)
    print("  not a bound.")
    print("  if each %.0f mm runs to where a plug's leads enter its back, not"
          % CABLE)
    print("  to its mating face, the plug's own body adds reach.")

    print()
    print("WHAT IS NOT KNOWN")
    print("-" * 72)
    print("  - where the %.0f mm is measured from and to, and whether both"
          % CABLE)
    print("    branches are that long or it ends at the split;")
    print("  - where the jacket splits into its phase and signal branches;")
    print("  - the jacket's diameter: the STEP draws %.0f mm, and the room"
          % JACKET_D)
    print("    round it is %.0f mm, ASSUMED;" % P.LEAD_ROOM_D)
    print("  - its bend radius, which the vendor does not give;")
    print("  - whether it is shielded, which asks a larger bend and decides")
    print("    whether the signal branch may run beside the phase leads.")
    print("  This study asks no supplier; the owner sends the questions")
    print("  (ADR-0033).")
    print()
    spare = (lambda need, have: have - need)(*P.bend_room(jacket, BEND_R)[0])
    print("  to measure on one delivered motor, before deck 1 is cut: each")
    print("  branch's length from the shaft's end to its plug's mating face,")
    print("  where the jacket splits, the jacket's diameter and each")
    print("  branch's, each plug's body, and the tightest bend the jacket")
    print("  takes laid once; the strain-relief boot's length where the")
    print("  jacket leaves the shaft, since the first leg holds its %.0f mm"
          % BEND_R)
    print("  bend with only %.1f mm to spare; and whether the motor's 3-way"
          % spare)
    print("  U/V/W phase plug mates the driver's motor terminal, or must be")
    print("  cut back to a pigtail. This study is then rerun on them, and")
    print("  the lead holes and the room are set from it.")
    print("  the harness it asks for, none designed: a clamp near the")
    print("  dropout so the shaft's exit takes no pull, and a grommet in each")
    print("  deck hole.")


if __name__ == "__main__":
    main()
