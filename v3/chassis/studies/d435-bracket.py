"""The D435's bracket: its pitch range, what the camera sees across it, and
what locks it (the chassis plan's step 3.6).

The camera stands on a 6061 tongue by its own tripod thread. The tongue
pitches between two cheeks of a 6061 bracket on two M4 pivot screws, and the
same screws lock it at the angle set when they are tightened. The bracket's
base is bolted by two countersunk M4, through 6061 sleeves in the top mast
cover segment, into the top plug's spigot.

The range is set by what the camera sees. Level, its view reaches up past the
head; pitched down, it sees the floor nearer the robot, and past some angle
the lower edge of its view takes in the robot's own front. This finds that
angle, prints what each setting sees, and holds the drawn range to it. The
setting inside the range is chosen at commissioning, not here.

WHAT IS BORROWED. The camera's depth field is Intel's published nominal, the
validation plan's figure, and its tripod thread's depth is ASSUMED. The bolt
grade, the friction and the thread rule are mast-foot-fixing.py's, through
shell-fixing.py.

Standalone: imports no CAD. Reads params.py and the sibling studies.
"""

import importlib.util
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mf = _study("mast-foot-fixing")
sh = _study("shell-fixing")

MU = mf.JOINT_MU                 # 6061 on 6061, dry - ASSUMED
HALF = P.D435_VFOV / 2.0
# The camera's centre and its front face's, from the pivot, pitched level.
CENTRE = (P.D435_X0 + P.D435_L / 2 - P.D435_PIVOT_X,
          P.DEPTH_CAM_Z - P.D435_PIVOT_Z)
LENS = (P.D435_X0 + P.D435_L - P.D435_PIVOT_X, CENTRE[1])
# What stands in front of the camera and highest: the LiDAR's head, the
# lid's front edge, and the bumper band's reserved room at rest.
FRONT = (("the LiDAR's head", P.LIDAR_X + P.LIDAR_HEAD_R, P.LIDAR_Z1),
         ("the lid's front edge", P.BASE_XF, P.LID_Z1),
         ("the bumper band's room", P.BASE_XF + P.BAND_OUT, P.BAND_Z1))


def pitched(point, deg):
    """A point on the camera, from the pivot, pitched `deg` down, in the
    robot's frame."""
    a = math.radians(deg)
    x, z = point
    return (P.D435_PIVOT_X + x * math.cos(a) + z * math.sin(a),
            P.D435_PIVOT_Z - x * math.sin(a) + z * math.cos(a))


def floor_from(deg):
    """Where the lower edge of the depth view meets the floor, X."""
    x, z = pitched(LENS, deg)
    return x + z / math.tan(math.radians(deg + HALF))


def top_at(deg, ahead):
    """How high the upper edge of the view reaches, `ahead` of the lens."""
    _x, z = pitched(LENS, deg)
    return z + ahead * math.tan(math.radians(HALF - deg))


def self_seen(deg):
    """The robot's own front parts inside the view's lower edge."""
    x, z = pitched(LENS, deg)
    edge = math.radians(deg + HALF)
    return [name for name, px, pz in FRONT
            if math.atan2(z - pz, px - x) < edge]


def first_self(step=0.1):
    """The shallowest pitch at which the robot's own front enters the view,
    and what enters first."""
    deg = 0.0
    while not self_seen(deg):
        deg += step
    return deg, self_seen(deg)


def recorded(name):
    """A joint as the layout build recorded it, so no length is typed here."""
    with open(paths.PRINT_GEOMETRY) as f:
        return next(j for j in json.load(f)["joints"] if j["name"] == name)


def pivot_lock():
    """What the two pivot screws hold, clamped: each one's preload, and the
    torque that slips the tongue - at its washer on the cheek and at the
    cheek on the tongue, each over its own annulus."""
    m = P.ISO_METRIC[P.D435_BOLT_M]
    engage = recorded("D435Pivot")["engage"]
    preload = min(sh.preload_n(m["As"]), sh.strip_n(m["d"], engage, "6061"))

    def r_eff(r_out, r_in):
        return 2.0 / 3.0 * (r_out ** 3 - r_in ** 3) / (r_out ** 2 - r_in ** 2)

    r = (r_eff(m["washer_od"] / 2, m["clear"] / 2)
         + r_eff(P.D435_TONGUE_UP - 1.0, m["clear"] / 2))
    return preload, 2 * MU * preload * r / 1000.0, engage


def base_hold():
    """The base's two bolts in the top plug's spigot: each one's preload, and
    the push down on the camera's front that pries the base off the cover
    about its lower edge."""
    m = P.ISO_METRIC[P.D435_BOLT_M]
    engage = recorded("D435Bolt")["engage"]
    preload = min(sh.preload_n(m["As"]), sh.strip_n(m["d"], engage, "6061"))
    z_edge = min(P.D435_BOLT_Z) - P.D435_BASE_EDGE
    levers = [z - z_edge for z in P.D435_BOLT_Z]
    arm = P.D435_X0 + P.D435_L - P.MAST_COVER_W / 2
    return preload, engage, preload * sum(levers) / arm


def main():
    print("")
    print("THE D435'S BRACKET - computed, not tested")
    print("=" * 72)
    print("  the camera stands on a 6061 tongue by its tripod thread, %s;"
          % P.D435_TRIPOD)
    print("  the tongue pitches between the bracket's cheeks on two %s,"
          % P.D435_BOLT_M)
    print("  %.0f mm under the camera's bottom, which lock it when tightened."
          % P.D435_TONGUE_UP)
    print("  The bracket's base is bolted by two countersunk %s through"
          % P.D435_BOLT_M)
    print("  6061 sleeves in the top segment into the top plug's spigot, at")
    print("  Z %s, between the plug's cross bolts."
          % " and ".join("%.1f" % z for z in P.D435_BOLT_Z))

    print("")
    print("1. WHAT EACH SETTING SEES")
    print("-" * 72)
    print("  the depth view is %.0f deg tall, Intel's nominal, half above"
          % P.D435_VFOV)
    print("  and half below the camera's axis. Level, the camera's centre is")
    print("  at Z %.0f and its front face at X %.1f; the base's front edge is"
          % (P.DEPTH_CAM_Z, P.D435_X0 + P.D435_L))
    print("  X %.0f." % P.BASE_XF)
    print("")
    print("  %-7s %-24s %-22s %s"
          % ("pitch", "floor seen from", "the view's top reaches",
             "the robot"))
    print("  %-7s %-24s %-22s %s"
          % ("down", "past the base's front", "1 m / 2 m ahead", "in view"))
    lo, hi = P.D435_PITCH
    for deg in range(int(lo), int(hi) + 21, 5):
        print("  %4d    %8.0f mm %14sZ %4.0f / %4.0f      %s%s"
              % (deg, floor_from(deg) - P.BASE_XF, "", top_at(deg, 1000.0),
                 top_at(deg, 2000.0), "yes" if self_seen(deg) else "no",
                 "" if deg <= hi else ", past the range"))
    first, what = first_self()
    print("")
    print("  -> the robot's own front enters the view's lower edge at %.1f"
          % first)
    print("     deg down, %s first. The range stops at %.0f, so no"
          % (" and ".join(what), hi))
    print("     setting in it looks at the robot: %s."
          % ("true" if hi < first else "FALSE"))
    print("  -> at %.0f the floor is in view from %.0f mm past the base's"
          % (hi, floor_from(hi) - P.BASE_XF))
    print("     front; level, from %.0f. The head's top is Z %.0f, and the"
          % (floor_from(lo) - P.BASE_XF, P.HEAD_Z + P.HEAD_H / 2))
    reach = [d for d in range(int(lo), int(hi) + 1, 5)
             if top_at(d, 1000.0) >= P.HEAD_Z + P.HEAD_H / 2]
    print("     view reaches it 1 m ahead from %.0f to %.0f deg down."
          % (min(reach), max(reach)))

    print("")
    print("2. THE LOCK")
    print("-" * 72)
    preload, torque, engage = pivot_lock()
    m_cam = (P.D435_KG * 9.81 * max(
        abs(pitched(CENTRE, d)[0] - P.D435_PIVOT_X) for d in (lo, hi))
        / 1000.0)
    lever = pitched(LENS, lo)[0] - P.D435_PIVOT_X
    print("  each pivot screw is tapped %.1f mm into the tongue's 6061 and"
          % engage)
    print("  clamps the cheek to it at %.0f N; the tongue slips at its washer"
          % preload)
    print("  and at the cheek, at mu %.2f, ASSUMED:" % MU)
    print("")
    print("    the two screws hold         %6.2f N.m" % torque)
    print("    the camera's own weight     %6.3f N.m at most, %.0fx"
          % (m_cam, torque / m_cam))
    print("    a push on its front face    %6.0f N, %.1f mm ahead of the pivot"
          % (torque / lever * 1000.0, lever))
    print("")
    print("  the angle is set by hand and held while the screws are")
    print("  tightened; nothing indexes it, so it is recalibrated after.")

    print("")
    print("3. THE BASE")
    print("-" * 72)
    b_pre, b_eng, b_push = base_hold()
    print("  each countersunk bolt has %.1f mm of thread in the spigot, no"
          % b_eng)
    print("  deeper than the plug's cross bolts, and clamps at %.0f N. A push"
          % b_pre)
    print("  down on the camera's front would pry the base off about its")
    print("  lower edge only at %.0f N, %.0fx the push that slips the pivot."
          % (b_push, b_push / (torque / lever * 1000.0)))

    print("")
    print("WHAT THIS DOES NOT SETTLE")
    print("-" * 72)
    print("  - the depth field and the camera's %.0f g are Intel's published"
          % (P.D435_KG * 1000))
    print("    figures, not filed; the tripod thread's %.1f mm depth is"
          % P.D435_TRIPOD_DEPTH)
    print("    ASSUMED. Measure both on the owned camera.")
    print("  - reliable detection also depends on the stream, the target and")
    print("    the light; this is geometry only, and it sets no speed.")
    print("  - which setting to run is commissioning's choice, and each one")
    print("    moves the camera's calibration.")
    print("  - the friction is ASSUMED and nothing here is tested.")
    print("=" * 72)


if __name__ == "__main__":
    main()
