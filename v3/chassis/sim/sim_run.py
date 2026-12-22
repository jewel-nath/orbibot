"""What the sim's scripts share: the editable robot, its wheel loads, its pose, the viewer loop and its recorder."""

import math
import shutil
import subprocess
import time
import weakref

import mujoco
import mujoco.viewer
import numpy as np

import sim_model

G = 9.81


def spec(parts=None):
    """The robot as an MjSpec, for a test to add its own scene to before compiling;
    parts is a changed copy of the CAD dump, to build another layout."""
    return mujoco.MjSpec.from_string(sim_model.xml(parts))


# Each model's wheels, and the wheel each geom is on, read once: tests ask every step.
_WHEELS = weakref.WeakKeyDictionary()


def _wheel_table(model):
    table = _WHEELS.get(model)
    if table is None:
        names = tuple(model.body(i).name for i in range(model.nbody))
        found = tuple(n for n in names if n.startswith(("wheel_", "caster_")))
        table = _WHEELS[model] = (found, tuple(names[b] if names[b] in found else None for b in model.geom_bodyid))
    return table


def wheels(model):
    """The bodies the robot stands on: its drive wheels and caster wheels."""
    return _wheel_table(model)[0]


def wheel_joints(spec):
    """A spec's drive wheel, caster wheel and swivel joints, in that order."""
    names = [j.name for j in spec.joints]
    return [n for kind in ("wheel_", "caster_", "swivel_") for n in names if n.startswith(kind)]


def corners(model):
    """The corners that have a caster, as "FL"."""
    names = (model.joint(i).name for i in range(model.njnt))
    return tuple(n[len("swivel_"):] for n in names if n.startswith("swivel_"))


def lock(spec, joint, at=0.0):
    """Hold a joint at a fixed angle - a brake on a wheel, or a caster's swivel pinned.
    The angle stays editable after compiling, as model.eq("lock_" + joint).data[0]."""
    eq = spec.add_equality(type=mujoco.mjtEq.mjEQ_JOINT, name="lock_" + joint, name1=joint)
    eq.data[0] = at


def wheel_loads(model, data):
    """Normal force on each wheel body from whatever it stands on, N."""
    found, wheel_of = _wheel_table(model)
    loads = dict.fromkeys(found, 0.0)
    force = np.zeros(6)
    ends = data.contact.geom
    for i in range(data.ncon):
        on = [wheel_of[g] for g in ends[i] if wheel_of[g] is not None]
        if on:
            mujoco.mj_contactForce(model, data, i, force)
            for body in on:
                loads[body] += force[0]
    return loads


def wheel_contacts(model, data):
    """Where each wheel touches whatever it stands on: one mean point per wheel body."""
    names = wheels(model)
    touch = {}
    for i in range(data.ncon):
        c = data.contact[i]
        for g in (c.geom1, c.geom2):
            body = model.body(model.geom_bodyid[g]).name
            if body in names:
                touch.setdefault(body, []).append(c.pos.copy())
    return {b: np.mean(p, axis=0) for b, p in touch.items()}


def _turn(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def hull(points):
    """Convex hull of 2D points, counter-clockwise."""
    pts = sorted(map(tuple, points))

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and _turn(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out
    lower, upper = half(pts), half(reversed(pts))
    return [np.array(p) for p in lower[:-1] + upper[:-1]]


def exit_distance(c, u, poly):
    """How far a ray from c along u runs before leaving the polygon."""
    best = math.inf
    for a, b in zip(poly, poly[1:] + poly[:1]):
        e, d = b - a, a - c
        det = -u[0] * e[1] + e[0] * u[1]
        if abs(det) < 1e-12:
            continue
        t = (-d[0] * e[1] + e[0] * d[1]) / det
        s = (u[0] * d[1] - d[0] * u[1]) / det
        if t > 0 and -1e-9 <= s <= 1 + 1e-9:
            best = min(best, t)
    return best


def heading(deg):
    """A unit vector on the floor: 0 forward, 90 to the robot's left."""
    a = math.radians(deg)
    return np.array([math.cos(a), math.sin(a)])


def up(data, body="chassis"):
    """A body's own up axis, in the world."""
    return data.body(body).xmat.reshape(3, 3)[:, 2].copy()


def angle_between(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b))))))


def axis_quat(axis, deg):
    half = math.radians(deg) / 2.0
    return np.r_[math.cos(half), np.asarray(axis, float) * math.sin(half)]


def aim(cam, lookat, distance, azimuth, elevation, track=None):
    """Point a viewer's or renderer's camera; track (a body id) is follow()'s."""
    cam.lookat[:] = lookat
    cam.distance, cam.azimuth, cam.elevation = distance, azimuth, elevation


def follow(cam, data, camera):
    """Keep a camera aimed with aim()'s arguments on its tracked body, if any:
    the lookat is then an offset from that body's origin. MuJoCo's own tracking
    camera centres on the body's CG and drops the offset asked for, which put
    the robot's head at the top edge of the frame."""
    if len(camera) > 4 and camera[4] is not None:
        cam.lookat[:] = data.xpos[camera[4]] + np.asarray(camera[0])


def arrow(scn, tail, tip, rgba=(0.85, 0.15, 0.1, 1.0), width=0.02):
    """Draw an arrow into a viewer's scene - a force, say."""
    g = scn.geoms[scn.ngeom]
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_ARROW, np.zeros(3), np.zeros(3),
                        np.eye(3).ravel(), np.asarray(rgba, np.float32))
    mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_ARROW, width,
                         np.asarray(tail, float), np.asarray(tip, float))
    # MuJoCo 3.14 draws an arrow half as long as the connector sizes it.
    g.size[2] *= 2.0
    scn.ngeom += 1


def _font(size, bold=False):
    from PIL import ImageFont
    try:
        return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def _draw_overlay(image, title, text):
    """The viewer's top-left panel, drawn onto a video frame: labels left, values right."""
    from PIL import ImageDraw
    labels, values = title.split("\n"), text.split("\n")
    values += [""] * (len(labels) - len(values))
    k = image.height / 720.0     # sized for 720p, scaled to the frame
    head, body = _font(round(24 * k), bold=True), _font(round(20 * k))
    draw = ImageDraw.Draw(image, "RGBA")
    pad, line, gap = round(12 * k), round(28 * k), round(24 * k)
    label_w = max(draw.textlength(t, font=body) for t in labels[1:] or [""])
    value_w = max(draw.textlength(t, font=body) for t in values)
    width = max(label_w + gap + value_w, 420 * k)
    # A long title wraps to the rows' width, so the panel stays clear of the robot.
    words, title_lines = labels[0].split(), [""]
    for word in words:
        trial = (title_lines[-1] + " " + word).strip()
        if title_lines[-1] and draw.textlength(trial, font=head) > width:
            title_lines.append(word)
        else:
            title_lines[-1] = trial
    width = max(width, max(draw.textlength(t, font=head) for t in title_lines)) + 2 * pad
    labels = title_lines + labels[1:]
    values = [""] * (len(title_lines) - 1) + values
    draw.rectangle((0, 0, width, 2 * pad + line * len(labels)), fill=(20, 24, 30, 170))
    for i, (label, value) in enumerate(zip(labels, values)):
        y = pad + i * line
        draw.text((pad, y), label, font=head if i < len(title_lines) else body, fill=(255, 255, 255))
        draw.text((pad + label_w + gap, y), value, font=body, fill=(255, 214, 120))


def record(path, model, data, control, overlay, camera, seconds, decorate=None,
           fps=30, size=(1920, 1080)):
    """Render a test offscreen to an MP4, at true speed, for this many sim seconds.

    Takes play()'s callbacks and draws the overlay into each frame. Needs ffmpeg
    on the PATH; the file is H.264, so a browser or a phone plays it.
    """
    from PIL import Image
    if shutil.which("ffmpeg") is None:
        raise SystemExit("recording needs ffmpeg on the PATH")
    w, h = size
    encoder = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", path],
        stdin=subprocess.PIPE)
    cam = mujoco.MjvCamera()
    aim(cam, *camera)
    sim0 = data.time
    with mujoco.Renderer(model, h, w) as renderer:
        for frame in range(int(round((seconds - sim0) * fps)) + 1):
            while data.time < sim0 + frame / fps:
                control(model, data)
                mujoco.mj_step(model, data)
            follow(cam, data, camera)
            renderer.update_scene(data, camera=cam)
            if decorate is not None:
                decorate(renderer.scene, data)
            image = Image.fromarray(renderer.render())
            _draw_overlay(image, *overlay(data))
            encoder.stdin.write(image.tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("ffmpeg failed writing %s" % path)
    print("wrote", path)


def play(model, data, control, overlay, camera, speed=1.0, close_at=None, decorate=None,
         video=None):
    """Run a test live in the viewer, in real time, until the window is closed.

    control(model, data) runs before every physics step; overlay(data) returns
    the (title, text) pair drawn top-left after every frame; camera is aim()'s
    arguments after the camera. decorate(scene, data), if given, draws extra
    shapes each frame, such as arrow(). close_at, in sim seconds, closes the
    window itself - for a smoke test. The side panels start hidden; Tab shows them.
    With video, an .mp4 path, the same run is recorded up to close_at instead.
    """
    if video is not None:
        return record(video, model, data, control, overlay, camera, close_at, decorate)
    frame = 1.0 / 60.0
    viewer = mujoco.viewer.launch_passive(model, data, show_left_ui=False, show_right_ui=False)
    aim(viewer.cam, *camera)
    # The sim follows the wall clock, so it plays at true speed even when frames drop.
    wall0, sim0 = time.perf_counter(), data.time
    while viewer.is_running() and (close_at is None or data.time < close_at):
        start = time.perf_counter()
        target = sim0 + (start - wall0) * speed
        with viewer.lock():
            while data.time < target:
                control(model, data)
                mujoco.mj_step(model, data)
            follow(viewer.cam, data, camera)
            title, text = overlay(data)
            if decorate is not None:
                viewer.user_scn.ngeom = 0
                decorate(viewer.user_scn, data)
        # Outside the lock: set_texts takes it too, and would hang the window.
        viewer.set_texts((mujoco.mjtFontScale.mjFONTSCALE_100,
                          mujoco.mjtGridPos.mjGRID_TOPLEFT, title, text))
        viewer.sync()
        time.sleep(max(0.0, frame - (time.perf_counter() - start)))
    viewer.close()
    # Let the viewer's thread release its window before Python tears down,
    # or the exit can crash on Windows.
    time.sleep(1.0)
