"""The MuJoCo model of the sim's layout, built from export-sim-model.py's dump.

    import sim_model
    model = sim_model.load()

The layout is chosen as this module is imported (sim_layout.py): v3, the
drawn design, from the live params.py and out/v3/sim/, unless told v2, which
reads v2's frozen params.py and out/v2/sim/. LAYOUT says which.

Bodies: the chassis on a free joint, carrying every part that does not move on
it; the head on its tilt hinge; each hub motor's tyre on its axle, with the
motor's ends that turn with it; each caster's swivel on its stem and its wheel
on its axle. Masses and inertias are the CAD's, summed per body. Contact uses
simple shapes - cylinders for the tyres, spheres for the caster wheels, a
box each for the base and the head, for the column a capsule on v2 and on v3
a box round its tube and one round its mast cover (COLUMN), and on v3 a box
for each drawn part that stands proud of them (PROUD) - while the CAD's meshes
are only drawn. Everything under ASSUMED below is a stand-in until a
test or a selected part replaces it.

xml() builds whatever the parts hold, so a study can hand it a changed copy of
the dump: a caster stands at each corner whose wheel is in the parts, a part
the study moved carries its "shift" (mm) so its mesh is drawn where it went,
and a part with no mesh adds its mass alone.
"""

import functools
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import sim_layout
# Before params: v2 reads its snapshot (build/v2/README.md), v3 the live files.
LAYOUT = sim_layout.choose()
import decisions as D
import params as P
import part_mass
import vendor_specs as V

# The head's tilting parts. TiltServo stays on the fork: which side of the
# slip clutch the motor sits on is not decided (ADR-0011).
HEAD = ("HeadShell", "Display_7in", "HeadSpeaker", "HeadCamera")
# What turns with each tyre, by name less its side: the hub motor's rotor and
# its ends. v2 draws no outboard end cover; v3 draws it as MotorCap_.
WHEEL = ("Tyre_", "MotorCan_") + (("MotorCap_",) if LAYOUT == "v3" else ())
# Each caster corner's stem X, as "FL". v2's frozen params.py has no
# CASTER_PAIRS, so its front and rear pairs go by name.
if LAYOUT == "v2":
    STEM_X = {c: P.CASTER_F if c[0] == "F" else P.CASTER_R for c in ("FL", "FR", "RL", "RR")}
else:
    STEM_X = {tag + side: x for tag, x, _y in P.CASTER_PAIRS for side in "LR"}
CORNERS = tuple(STEM_X)
# The drive axle's X: v2's stands under the mast's axis.
AXLE_X = 0.0 if LAYOUT == "v2" else P.AXLE_X
# The caster wheel's diameter, mm: v3's as its build draws it; v2's MJCF as it was.
CASTER_WHEEL_D = V.CASTER_WHEEL_D if LAYOUT == "v2" else P.CASTER_D
# v3's column as drawn: the bare tube from the lid up to the mast cover, and the
# cover's square section. A capsule's round end stood 8 mm proud of the fork plate.
COLUMN = {} if LAYOUT == "v2" else {
    "column": (tuple("MastCover_%d" % (k + 1) for k in range(P.MAST_COVER_N)), None),
    "column_tube": (("Column",), ("below", "column")),
}
# v3's drawn parts that stand proud of the column's and the head's shapes. Each
# box, like the column's, is its parts' bounding box in the dump: whole, or only
# its top or bottom this thick, mm, or only what stands above or below another
# box - a box round the whole fork would stand its arms ahead of the head, and
# one round a whole bolt would stand round its shank.
PROUD = {} if LAYOUT == "v2" else {
    "lidar": (("Lidar_A1M8",), None),
    "d435": (("DepthCam_D435",), None),
    "d435_tongue": (("D435Tongue",), None),
    "d435_screw": (("D435Screw_1",), ("below", "d435_tongue")),
    "plug_flange": (("ColumnTopPlug",), ("top", P.FORK_PLUG_T)),
    "fork_plate": (("TiltFork",), ("bottom", P.FORK_FLANGE_T)),
    # The bolts' heads on the plate, one on each corner of the FORK_BOLT square.
    **{"fork_bolt_%d" % k: (("ForkBolt_%d" % k,), ("above", "fork_plate")) for k in (1, 2, 3, 4)},
}
BOXES = {**COLUMN, **PROUD}

# ASSUMED, none of it tested.
TYRE_MU = 0.8               # drive-check.py's MU_TRACTION, rubber on carpet
FLOOR_MU = 0.8
SWIVEL_DAMPING = 0.005      # N.m.s/rad, a caster's swivel bearing
CASTER_DAMPING = 0.0005     # N.m.s/rad, a caster wheel's axle
DRIVE_KV = 20.0             # N.m per rad/s, the driver's speed loop
TILT_KP = 5.0               # N.m/rad, the tilt drive's position loop
TILT_LIMIT_NM = 2.0         # the slip clutch's torque; no part selected

# Contact: the floor and anything placed in the world collide with the robot;
# the robot's own shapes never collide with each other.
WORLD = 'contype="1" conaffinity="1"'
ROBOT = 'contype="2" conaffinity="1" group="3"'


def dump():
    """The CAD dump's parts by name; a study changes a copy and hands it to xml()."""
    if not os.path.exists(paths.SIM_PARTS):
        where = os.path.relpath(paths.SIM_PARTS, paths.WORKSPACE).replace("\\", "/")
        raise SystemExit("no CAD dump of %s at %s - run export-sim-model.py with %s=%s"
                         % (LAYOUT, where, sim_layout.VARIABLE, LAYOUT))
    saved = json.load(open(paths.SIM_PARTS))
    now = paths.model_fingerprint(LAYOUT, P, part_mass, D)
    stale = sorted(k for k in now if now[k] != saved["_inputs"].get(k))
    if stale:
        # A refusal, not a warning: a test run on a stale dump looks like evidence.
        raise SystemExit("the CAD dump predates %s - rebuild %s and re-run "
                         "export-sim-model.py" % (", ".join(stale), LAYOUT))
    return saved["parts"]


def _centre(part):
    b = part["bbox"]
    return np.array([(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2])


def box(parts, shape):
    """A COLUMN or PROUD shape's box in the CAD frame, mm: its low and high corners."""
    names, cut = BOXES[shape]
    b = np.array([parts[n]["bbox"] for n in names], float)
    lo, hi = b[:, :3].min(axis=0), b[:, 3:].max(axis=0)
    if cut is not None:
        how, by = cut
        if how == "top":
            lo[2] = hi[2] - by
        elif how == "bottom":
            hi[2] = lo[2] + by
        elif how == "above":
            lo[2] = box(parts, by)[1][2]
        else:
            hi[2] = box(parts, by)[0][2]
    return lo, hi


def _frames(parts):
    """Each moving body's origin (mm, CAD frame), its parent, and its parts."""
    frames = {"head": dict(origin=np.array([D.TILT_AXIS_X, 0.0, P.HEAD_Z]),
                           parent="chassis", parts=list(HEAD))}
    for side in "LR":
        frames["wheel_" + side] = dict(origin=_centre(parts["Tyre_" + side]), parent="chassis",
                                       parts=[n + side for n in WHEEL])
    for c in CORNERS:
        if "CasterWheel_" + c not in parts:
            continue
        axle = _centre(parts["CasterWheel_" + c])
        stem_x = STEM_X[c]
        # Drawn trailing straight back, so the axle sits one trail behind the stem.
        assert abs(stem_x - P.CASTER_TRAIL - axle[0]) < 0.01, c
        frames["swivel_" + c] = dict(origin=np.array([stem_x, axle[1], P.DECK_Z]),
                                     parent="chassis", parts=["CasterSwivel_" + c])
        frames["caster_" + c] = dict(origin=axle, parent="swivel_" + c,
                                     parts=["CasterWheel_" + c])
    moving = set(n for f in frames.values() for n in f["parts"])
    frames["chassis"] = dict(origin=np.zeros(3), parent="world",
                             parts=sorted(n for n in parts if n not in moving))
    return frames


def _inertial(parts, names, origin):
    """Mass, centre (m, from the body origin) and inertia about that centre."""
    sol = [s for n in names for s in parts[n]["solids"]]
    m = sum(s["m"] for s in sol)
    c = sum(s["m"] * np.array(s["c"]) for s in sol) / m / 1000.0
    inertia = np.zeros((3, 3))
    for s in sol:
        d = np.array(s["c"]) / 1000.0 - c
        inertia += np.array(s["I"]) + s["m"] * (d @ d * np.eye(3) - np.outer(d, d))
    full = (inertia[0, 0], inertia[1, 1], inertia[2, 2], inertia[0, 1], inertia[0, 2], inertia[1, 2])
    return m, c - origin / 1000.0, full


def _v(a):
    return " ".join("%.6g" % x for x in a)


def _body_xml(name, frames, parts, inner):
    f = frames[name]
    parent = frames.get(f["parent"])
    pos = (f["origin"] - (parent["origin"] if parent else 0.0)) / 1000.0
    m, c, full = _inertial(parts, f["parts"], f["origin"])
    out = ['<body name="%s" pos="%s">' % (name, _v(pos)),
           '<inertial pos="%s" mass="%.6g" fullinertia="%s"/>' % (_v(c), m, _v(full))]
    out += inner
    for shape, (names, _cut) in BOXES.items():
        if names[0] in f["parts"]:
            lo, hi = box(parts, shape)
            out.append('<geom name="%s" type="box" size="%s" pos="%s" %s/>'
                       % (shape, _v((hi - lo) / 2000.0), _v(((hi + lo) / 2.0 - f["origin"]) / 1000.0), ROBOT))
    for n in f["parts"]:
        if not parts[n].get("mesh"):
            continue
        # The meshes are in the CAD frame, so each is shifted back by the body's origin.
        at = np.asarray(parts[n].get("shift", (0.0, 0.0, 0.0)), float) - f["origin"]
        out.append('<geom class="visual" mesh="%s" pos="%s" rgba="%s"/>'
                   % (n, _v(at / 1000.0), _v(parts[n]["rgba"])))
    for child, cf in frames.items():
        if cf["parent"] == name:
            out += _body_xml(child, frames, parts, _joints_and_shapes(child))
    out.append("</body>")
    return out


def _joints_and_shapes(name):
    """The joint that frees a body, and the shapes it touches the world with."""
    r_tyre, w_tyre = P.TYRE_D / 2000.0, P.TYRE_W / 2000.0
    r_cast = CASTER_WHEEL_D / 2000.0
    lo, hi = (math.radians(a) for a in P.HEAD_TILT)
    if name == "chassis":
        # A square-cornered box over the base's span: its corners stand outside the rounded outline.
        half = ((P.BASE_XF - P.BASE_XR) / 2000.0, P.BASE_Y / 1000.0, (P.LID_Z1 - P.DECK_Z) / 2000.0)
        shapes = ['<freejoint name="root"/>',
                  '<geom name="base" type="box" size="%s" pos="%s" %s/>'
                  % (_v(half), _v(((P.BASE_XF + P.BASE_XR) / 2000.0, 0, (P.LID_Z1 + P.DECK_Z) / 2000.0)), ROBOT)]
        if LAYOUT == "v2":
            col_top = (P.HEAD_Z - P.COL_TOP_GAP) / 1000.0
            shapes.append('<geom name="column" type="capsule" size="%.4f" fromto="0 0 %.4f 0 0 %.4f" %s/>'
                          % (P.MAST_COVER_W / 2000.0, P.LID_Z1 / 1000.0, col_top, ROBOT))
        return shapes
    if name == "head":
        # Negative tilt looks down at a seated face (params.HEAD_TILT): about -Y.
        return ['<joint name="head_tilt" type="hinge" axis="0 -1 0" range="%.5f %.5f"/>' % (lo, hi),
                '<geom name="head" type="box" size="%s" %s/>'
                % (_v((P.HEAD_L / 2000.0, P.HEAD_W / 2000.0, P.HEAD_H / 2000.0)), ROBOT)]
    if name.startswith("wheel_"):
        return ['<joint name="%s" type="hinge" axis="0 1 0"/>' % name,
                '<geom name="tyre_%s" type="cylinder" size="%.4f %.4f" euler="1.5708 0 0" friction="%g" %s/>'
                % (name[-1], r_tyre, w_tyre, TYRE_MU, ROBOT)]
    if name.startswith("swivel_"):
        return ['<joint name="%s" type="hinge" axis="0 0 1" damping="%g" armature="1e-4"/>'
                % (name, SWIVEL_DAMPING)]
    if name.startswith("caster_"):
        # A sphere: one contact patch, as a crowned caster tyre turns on. A flat
        # cylinder touches at both rims and scrubs when it swivels, which in the
        # sim dragged the robot from 0.8 to 0.1 m/s as the casters flipped.
        return ['<joint name="%s" type="hinge" axis="0 1 0" damping="%g" armature="1e-4"/>'
                % (name, CASTER_DAMPING),
                '<geom name="caster_tyre_%s" type="sphere" size="%.4f" friction="%g" %s/>'
                % (name[-2:], r_cast, TYRE_MU, ROBOT)]
    raise KeyError(name)


def xml(parts=None):
    """The model's MJCF, from the dump or from a study's changed copy of it."""
    return _dump_xml() if parts is None else _xml(parts)


@functools.lru_cache(maxsize=None)
def _dump_xml():
    # Read and checked once a process: a test builds the model hundreds of times.
    return _xml(dump())


def _xml(parts):
    frames = _frames(parts)
    meshes = "\n".join('<mesh name="%s" file="%s" inertia="shell"/>' % (n, p["mesh"])
                       for n, p in sorted(parts.items()) if p.get("mesh"))
    body = "\n".join(_body_xml("chassis", frames, parts, _joints_and_shapes("chassis")))
    rated = V.MOTOR_RATED_RPM * 2 * math.pi / 60.0
    lo, hi = (math.radians(a) for a in P.HEAD_TILT)
    return """<mujoco model="orbibot-{layout}">
<compiler angle="radian" meshdir="{meshdir}" inertiafromgeom="false" autolimits="true"/>
<option timestep="0.001" integrator="implicitfast" cone="elliptic" impratio="10"/>
<visual>
  <global offwidth="1920" offheight="1080" azimuth="135" elevation="-15"/>
  <quality shadowsize="4096" offsamples="8"/>
  <headlight ambient="0.35 0.35 0.35" diffuse="0.45 0.45 0.45" specular="0.1 0.1 0.1"/>
  <map znear="0.01" zfar="50"/>
</visual>
<default>
  <mesh scale="0.001 0.001 0.001"/>
  <default class="visual"><geom type="mesh" contype="0" conaffinity="0" group="1"/></default>
</default>
<asset>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.93 0.95 0.98" rgb2="0.72 0.78 0.85" width="512" height="512"/>
  <texture name="grid" type="2d" builtin="checker" rgb1="0.86 0.86 0.84" rgb2="0.80 0.80 0.78" width="512" height="512"/>
  <material name="grid" texture="grid" texrepeat="2 2" texuniform="true"/>
{meshes}
</asset>
<worldbody>
  <light name="sun" pos="1 -1 4" dir="-0.2 0.25 -1" directional="true" castshadow="false" diffuse="0.45 0.45 0.45"/>
  <!-- the shadow comes from a spot that follows the robot: a directional light's shadow map speckles the far floor -->
  <light name="spot" mode="trackcom" pos="0.6 -0.6 4" dir="-0.15 0.15 -1" cutoff="40" exponent="4" castshadow="true" diffuse="0.4 0.4 0.4"/>
  <geom name="floor" type="plane" size="0 0 0.05" material="grid" friction="{floor_mu} 0.005 0.0001" {world}/>
  <camera name="front" mode="targetbody" target="chassis" pos="2.4 -2.0 1.3"/>
{body}
</worldbody>
<actuator>
  <velocity name="drive_L" joint="wheel_L" kv="{kv}" ctrlrange="{nrated:.4f} {rated:.4f}" forcerange="{npeak} {peak}"/>
  <velocity name="drive_R" joint="wheel_R" kv="{kv}" ctrlrange="{nrated:.4f} {rated:.4f}" forcerange="{npeak} {peak}"/>
  <position name="head_tilt" joint="head_tilt" kp="{tilt_kp}" dampratio="1" ctrlrange="{lo:.5f} {hi:.5f}" forcerange="-{tilt_nm} {tilt_nm}"/>
</actuator>
</mujoco>
""".format(layout=LAYOUT, meshdir=paths.SIM_MESHES.replace("\\", "/"), meshes=meshes, body=body,
           floor_mu=FLOOR_MU, world=WORLD, kv=DRIVE_KV, rated=rated, nrated=-rated,
           peak=P.PEAK_TORQUE, npeak=-P.PEAK_TORQUE, tilt_kp=TILT_KP, lo=lo, hi=hi,
           tilt_nm=TILT_LIMIT_NM)


def load():
    import mujoco
    return mujoco.MjModel.from_xml_string(xml())
