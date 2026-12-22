"""Run every sim test and keep what it found - the numbers, the videos and how it was run.

    python chassis/sim/record-run.py                # everything on v3, the drawn design, about twenty minutes
    python chassis/sim/record-run.py --no-video     # the numbers only
    python chassis/sim/record-run.py --layout v2    # v2's set: v2 against layouts A and B

Writes output/sim-runs/<date>-<time>/, a record to share that no later run
overwrites:

    README.md   when, on which layout, from which commit and with what; every result; the videos
    *.txt       each test's output, exactly as it prints it
    videos/     one .mp4 per demo, recorded from MuJoCo with the viewer's numbers

Each test runs as its own process, exactly as by hand and on the layout this
run chose (sim_layout.py), so the record is what anyone re-running one script
will see. Videos need ffmpeg on the PATH.
"""

import argparse
import datetime
import os
import platform
import subprocess
import sys

import mujoco

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import sim_layout
# The run's layout, chosen once: each test it starts inherits it through the environment.
LAYOUT = sim_layout.choose()

# (script, output file, arguments, title); each test's document shares its name.
TESTS = {
    "v2": (
        ("view-model", "model-check", ("--check",), "Model check: it weighs and stands as the CAD does"),
        ("tilt-table", "tilt-table", (), "Tilt table: how steep a table it stands on"),
        ("accel-brake", "accel-brake", (), "Accel and brake: can it tip itself over?"),
        ("head-push", "head-push", (), "Head push: how hard a push at the head tips it"),
        ("motor-torque", "motor-torque", (), "Motor torque: can the motors drive it, and over a step?"),
        ("rear-drive", "rear-drive", (), "Rear drive: two motors at the rear, two casters in front"),
    ),
    "v3": (
        ("view-model", "model-check", ("--check",), "Model check: it weighs and stands as the CAD does"),
        ("tilt-table", "tilt-table", (), "Tilt table: how steep a table it stands on"),
        ("accel-brake", "accel-brake", (), "Accel and brake: can it tip itself over?"),
        ("head-push", "head-push", (), "Head push: how hard a push at the head tips it"),
        ("motor-torque", "motor-torque", (), "Motor torque: can the motors drive it, and over a step?"),
        ("rear-drive", "rear-drive", (), "Rear drive: steps, cable protectors, bumps and the turn on the floor"),
        ("overhang", "overhang", (), "Overhang: an edge above the lid, and what the tilt-stop must do"),
    ),
}
# v2's captions are its record's, figures and all; v3's carry none, so no run can contradict them.
VIDEOS = {
    "v2": (
        ("tilt-table", "tilt-table-backward-swung", ("--view", "180", "--swung"),
         "A table tilts under the parked robot until it tips backward, the rear casters swung in: the worst case"),
        ("tilt-table", "tilt-table-left", ("--view", "90"),
         "The same, tipping to its left"),
        ("accel-brake", "accel-brake-pull-cap", ("--view", "pull-cap"),
         "Pulling away at the 2.71 m/s² cap: the tyres grip and it stays flat"),
        ("accel-brake", "accel-brake-pull-max", ("--view", "pull-max"),
         "Pulling away at the motors' full torque: the tyres slip before it can tip"),
        ("accel-brake", "accel-brake-stop-max", ("--view", "stop-max"),
         "Stopping from 0.8 m/s as hard as the motors can"),
        ("head-push", "head-push-backward-swung", ("--view", "backward-swung"),
         "A steady push at the head, growing until it tips, in its least stable state"),
        ("head-push", "head-push-most-stable", ("--view", "most-stable"),
         "The same at its most stable heading, with every caster trailing out"),
        ("head-push", "head-push-shove", ("--view", "shove"),
         "A quick shove it rides out, then a harder one that tips it"),
        ("motor-torque", "motor-torque-carpet", ("--view", "carpet"),
         "From rest to cruise on carpet, with each motor's torque against its rating"),
        ("motor-torque", "motor-torque-ramp", ("--view", "ramp"),
         "The same up a 5° ramp"),
        ("motor-torque", "motor-torque-step", ("--view", "step"),
         "Into a 20 mm step at cruise, as built: the front casters climb, the drive tyres lose the floor, it stops"),
        ("motor-torque", "motor-torque-step-springs", ("--view", "step-slow", "--travel", "12"),
         "The same slowly, the drive wheels on 12 mm springs: they keep the floor, and every wheel gets up"),
        ("rear-drive", "rear-drive-v2-protector", ("--view", "protector", "--arrangement", "v2"),
         "v2 into a 20 mm cable protector at 0.8 m/s: held at the front casters"),
        ("rear-drive", "rear-drive-A-protector", ("--view", "protector", "--arrangement", "A"),
         "Layout A, the motors at the rear inside v2's rounded rear: the hit throws its nose up and it goes over"
         " backward"),
        ("rear-drive", "rear-drive-B-protector", ("--view", "protector", "--arrangement", "B"),
         "Layout B, the motors further back (drawn in v2's shell): its nose rocks up about 10° and it drives on"),
        ("rear-drive", "rear-drive-B-reverse", ("--view", "reverse", "--arrangement", "B"),
         "Layout B backing over the protector at 0.8 m/s: over, its nose within 3°"),
        ("rear-drive", "rear-drive-B-turn", ("--view", "turn", "--arrangement", "B"),
         "Layout B turning on the spot, about the middle of its rear axle"),
    ),
    "v3": (
        ("rear-drive", "rear-drive-protector", ("--view", "protector"),
         "Into the cable protector at the brief's cruise speed"),
        ("rear-drive", "rear-drive-protector-cap", ("--view", "protector-cap"),
         "The same at the cruise cap, the speed it will drive at"),
        ("rear-drive", "rear-drive-reverse", ("--view", "reverse"),
         "Backing over the cable protector at the brief's cruise speed"),
        ("rear-drive", "rear-drive-turn", ("--view", "turn"),
         "Turning on the spot, about the middle of its rear axle"),
        ("tilt-table", "tilt-table-backward", ("--view", "180"),
         "A table tilts under the parked robot until it tips backward, over its drive axle"),
        ("head-push", "head-push-backward", ("--view", "backward"),
         "A steady push at the head, growing until it tips the robot backward"),
        ("accel-brake", "accel-brake-stop-max", ("--view", "stop-max"),
         "Stopping from the brief's cruise speed as hard as the motors can"),
        ("overhang", "overhang-desk", ("--view", "desk"),
         "Into a desk's edge at the cruise cap, the drive pushing on"),
        ("overhang", "overhang-desk-stop", ("--view", "desk-stop"),
         "The same, braked at the latest pitch from which the stop still saves it"),
    ),
}
DESIGN = {"v2": "v2, frozen on its snapshot", "v3": "v3, the drawn design"}


def run(script, args):
    """One test as its own process; its output, or the run stops with its error."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, os.path.join(paths.SIM, script + ".py")] + list(args)
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          cwd=paths.WORKSPACE, env=env)
    if done.returncode != 0:
        raise SystemExit("%s %s failed:\n%s" % (script, " ".join(args), done.stderr))
    return done.stdout


def git(*args):
    return subprocess.run(["git"] + list(args), capture_output=True, text=True,
                          cwd=paths.WORKSPACE).stdout.strip()


def provenance():
    changed = [l for l in git("status", "--porcelain", "--", "chassis").splitlines() if l]
    commit = git("rev-parse", "--short", "HEAD")
    if changed:
        commit += ", with %d uncommitted change%s in chassis/" % (len(changed), "s" * (len(changed) > 1))
    rerun = "python chassis/sim/record-run.py" + ("" if LAYOUT == sim_layout.DEFAULT else " --layout " + LAYOUT)
    return [("Layout", DESIGN[LAYOUT]),
            ("Commit", commit),
            ("MuJoCo", "%s, Python %s, %s" % (mujoco.__version__, platform.python_version(),
                                              platform.platform(terse=True))),
            ("Re-run", "`%s`" % rerun)]


def readme(stamp, info, results, videos):
    rel = os.path.relpath(paths.SIM, os.path.join(paths.SIM_RUNS, stamp)).replace("\\", "/")
    out = ["# Sim run %s" % stamp, "",
           "Every MuJoCo test of OrbiBot %s, run in one go. Computed, not measured: the" % LAYOUT,
           "sim is a cross-check on the studies, and the physical tests in the",
           "validation plan still stand. What each result means is in the test's",
           "document, linked from its heading.", "",
           "| | |", "|---|---|"]
    out += ["| %s | %s |" % row for row in info]
    if videos:
        out += ["", "## Videos", "",
                "Recorded from MuJoCo at true speed, 1920 × 1080, with the live viewer's numbers.", "",
                "| video | what it shows |", "|---|---|"]
        out += ["| [%s.mp4](videos/%s.mp4) | %s |" % (name, name, title) for name, title in videos]
    out += ["", "## Results"]
    for (script, name, _, title), text in zip(TESTS[LAYOUT], results):
        doc = "%s/%s.md" % (rel, script)
        heading = "[%s](%s)" % (title, doc) if os.path.exists(os.path.join(paths.SIM, script + ".md")) else title
        out += ["", "### " + heading, "", "From [%s.txt](%s.txt):" % (name, name), "", "```text",
                text.rstrip(), "```"]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-video", action="store_true", help="the numbers only")
    args = ap.parse_args()
    stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
    folder = os.path.join(paths.SIM_RUNS, stamp)
    os.makedirs(folder)     # a second run in the same minute stops here, not overwrites
    info = provenance()

    results = []
    for script, name, script_args, title in TESTS[LAYOUT]:
        print("running", script, *script_args, flush=True)
        text = run(script, script_args)
        if "WARNING" in text:
            print(text)
            raise SystemExit("stopped: the CAD dump is stale - re-run export-sim-model.py first")
        with open(os.path.join(folder, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(text)
        results.append(text)

    videos = []
    if not args.no_video:
        os.mkdir(os.path.join(folder, "videos"))
        for script, name, script_args, title in VIDEOS[LAYOUT]:
            print("recording", name, flush=True)
            run(script, list(script_args) + ["--video", os.path.join(folder, "videos", name + ".mp4")])
            videos.append((name, title))

    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(stamp, info, results, videos))
    print("kept in", os.path.relpath(folder, paths.WORKSPACE))


if __name__ == "__main__":
    main()
