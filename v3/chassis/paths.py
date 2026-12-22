"""Where everything in chassis/ lives, so no script knows the layout twice.

Until 2026-09-18 this folder was flat and every script joined its own
__file__ to a bare filename. That worked, and it also meant the layout was
written down forty times. Moving one file would have been forty edits, which
is the same reason params.py exists for the geometry.

    chassis/
      design-plan.md        the plan; the entry point
      params.py             shared geometry and copied-back outputs
      part_mass.py          the mass rule
      fcstd_gui.py          makes a console-built .FCStd open visibly
      paths.py              this

      build/                scripts that MAKE CAD - they need FreeCAD
      build/v1/             v1's frozen inputs; v1's builds read only these
      build/v2/             the part modules build-layout-v2.py assembles
      build/v2/frozen/      v2's frozen inputs; a process that freezes to v2
                            reads only these
      build/v3/             the part modules build-layout-v3.py assembles
      studies/              one script and its document, side by side
      sim/                  the MuJoCo model of v3 or v2, and its tests
      checks/               things that check the other things
      checks/recorded/      each study's last accepted output, committed
      checks/recorded/build/  the same for build/, which no guard can run
      checks/recorded/sim/  the same for the sim's tests on v3, and in v2/
                            on v2, which take too long for a guard to run
      cad/                  the FreeCAD documents the build scripts write
      parts/vendor/         supplier STEP files, read-only
      parts/flat/           flat patterns for the fabricator
      out/                  generated and reproducible; delete and rebuild
      out/v1/               the data v1's layout build writes
      out/v2/               v2's
      out/v2/sim/           v2's CAD dump for the MuJoCo model; not committed
      out/v3/               v3's, which the studies read
      out/v3/sim/           v3's CAD dump for the MuJoCo model; not committed

A script outside this folder finds it the same way every time:

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import paths

Nothing here creates a directory. A build script makes the one it writes to.
"""

import os

ROOT = os.path.dirname(os.path.abspath(__file__))

# One above this folder. record-build.py needs it to take this machine's
# home directory out of a script's output before that output is committed.
WORKSPACE = os.path.dirname(ROOT)

BUILD = os.path.join(ROOT, "build")
STUDIES = os.path.join(ROOT, "studies")
CHECKS = os.path.join(ROOT, "checks")
CAD = os.path.join(ROOT, "cad")
PARTS = os.path.join(ROOT, "parts")
VENDOR = os.path.join(PARTS, "vendor")
FLAT = os.path.join(PARTS, "flat")
OUT = os.path.join(ROOT, "out")

# v1, frozen. Its two builds read the snapshot in build/v1/ rather than the
# live params.py, and write their data to out/v1/, so v2 can take params.py
# and out/ without moving v1. See build/v1/README.md.
V1 = os.path.join(BUILD, "v1")
V1_OUT = os.path.join(OUT, "v1")

# v2, frozen too: build-layout-v2.py assembles the part modules in build/v2/
# (ADR-0016) and writes its data to out/v2/. Its builds and the sim's model
# call freeze("v2") below, so they read the snapshot in build/v2/frozen/ and
# not the live params.py. See build/v2/README.md.
V2 = os.path.join(BUILD, "v2")
V2_OUT = os.path.join(OUT, "v2")

# v3: build-layout-v3.py assembles the part modules in build/v3/ from the live
# params.py, and writes its data to out/v3/ - the model the studies read.
V3 = os.path.join(BUILD, "v3")
V3_OUT = os.path.join(OUT, "v3")

# The MuJoCo model: sim/ holds its scripts, and sim/export-sim-model.py dumps
# a layout's CAD parts into SIM_OUT - one mesh each, with mass properties.
# SIM_OUT, SIM_PARTS and SIM_MESHES, below, are v3's; freeze("v2") makes them
# v2's, which is how a sim process on v2 finds its dump (sim/sim_layout.py).
SIM = os.path.join(ROOT, "sim")
# sim/record-run.py keeps each run of the sim tests here, one dated folder
# each: a record of what was found, kept on this machine and not committed.
SIM_RUNS = os.path.join(WORKSPACE, "output", "sim-runs")

# The FreeCAD console interpreter. Every build script but scale-drawing.py
# needs it, and until 2026-09-19 its path lived only in their docstrings - so
# nothing in the repo could start one. Overridable, because an install
# anywhere else is the normal case for everyone but this machine.
FREECADCMD = os.environ.get(
    "ORBIBOT_FREECADCMD",
    r"C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe")



def model_files(version):
    """A layout's two data files: (print-geometry.json, model-volumes.json)."""
    folder = os.path.join(OUT, version)
    return (os.path.join(folder, "print-geometry.json"),
            os.path.join(folder, "model-volumes.json"))


# The two build outputs every study reads: v3's. Named here because eight
# scripts open them and none of them should have to spell the folder.
PRINT_GEOMETRY, MODEL_VOLUMES = model_files("v3")


def sim_files(version):
    """A layout's CAD dump for the MuJoCo model: (its folder, parts.json,
    the meshes' folder)."""
    folder = os.path.join(OUT, version, "sim")
    return (folder, os.path.join(folder, "parts.json"),
            os.path.join(folder, "meshes"))


SIM_OUT, SIM_PARTS, SIM_MESHES = sim_files("v3")

# v3's frames and footprint for ROS, relative to the floor under the middle
# of the drive axle, which build-layout-v3.py writes from the drawn solids
# (the chassis plan's step v3.7). No other layout's build writes one.
ROBOT_FRAMES = os.path.join(V3_OUT, "robot-frames.json")


def model_data(version):
    """Every data file a layout's build writes, each stamped with what it
    was built from: model_files(), and v3's frames."""
    return model_files(version) + ((ROBOT_FRAMES,) if version == "v3"
                                   else ())

# Each study's last accepted output, one text file per script. Committed,
# because a guard that compares today against the last time needs the last
# time to survive a clone. Written only by check-figure-drift.py --record.
RECORDED = os.path.join(CHECKS, "recorded")

# The build scripts' last accepted output. Kept apart from RECORDED
# because these are not studies: no guard can re-run them, and running
# them rewrites the CAD. Written only by checks/record-build.py.
RECORDED_BUILD = os.path.join(RECORDED, "build")

# The sim tests' last accepted output, v3's here and v2's in v2/. A test takes
# minutes, so no guard runs one: each recording names the files its run read,
# and checks/sim_recordings.py holds it to them. Written only by
# check-figure-drift.py --record sim/NAME.
RECORDED_SIM = os.path.join(RECORDED, "sim")

# What the model the studies read last printed, for a study that quotes the
# build's own measurement rather than redoing it: v3's recording.
MODEL_RECORDING = os.path.join(RECORDED_BUILD, "build-layout-v3.txt")

# The vendor parts' measured envelopes, written by build/measure-vendor.py.
# Nothing reads this file yet. Both this comment and measure-vendor.py's
# docstring named a checks/check-vendor-envelopes.py until 2026-09-18, and
# no such script was ever written - the comparison against the model was
# done by hand and written into parts/vendor/README.md instead.
VENDOR_ENVELOPES = os.path.join(OUT, "vendor-envelopes.json")


def study(name):
    """A study script's path, for the scripts that load one another.

    In a frozen process STUDIES is the snapshot's, and a study the snapshot
    has no copy of is an error rather than a quiet read of the live one.
    """
    path = os.path.join(STUDIES, name)
    if _frozen is not None and not os.path.exists(path):
        raise FileNotFoundError("%s's snapshot has no copy of studies/%s"
                                % (_frozen, name))
    return path


# ---------------------------------------------------------------------------
# FROZEN VERSIONS.
#
# v1 was frozen by copying its inputs under new names and rewriting its two
# builds to import them. v2 has a build, two FEAs, twenty part modules and a
# sim that read the same files, and the studies those load read them too, so
# v2 is frozen by where Python looks instead: its snapshot holds exact copies
# under the live names, and freeze() puts the snapshot first. Each copy is
# its file as it stood at a commit, which check-build-scripts.py holds it to,
# along with the list of what the snapshot must hold.

# The live modules a snapshot holds its own copies of. None of them imports
# another file of this repo but this one, so a copy reads only the snapshot.
SNAPSHOT_MODULES = ("params", "part_mass", "decisions", "vendor_specs", "fea")

_frozen = None


def snapshot(version):
    """Where a frozen version keeps its copies of the live files."""
    return os.path.join(BUILD, version, "frozen")


def freeze(version):
    """Read version's snapshot instead of the live files, for this process.

    The snapshot goes first on sys.path, so `import params` - and each of
    SNAPSHOT_MODULES - finds its copy; STUDIES, and so study(), is the
    snapshot's; and the model files and the sim's dump are that version's
    own. Call it straight after `import paths`. A module already imported
    live would be mixed in with the snapshot, and a module the snapshot lacks
    would quietly be read live, so both raise instead. Freezing again to the
    same version does nothing; to another, it raises.
    """
    import sys
    global _frozen, STUDIES, PRINT_GEOMETRY, MODEL_VOLUMES, MODEL_RECORDING
    global SIM_OUT, SIM_PARTS, SIM_MESHES
    if _frozen == version:
        return
    if _frozen is not None:
        raise RuntimeError("paths.freeze(%r) in a process frozen to %r"
                           % (version, _frozen))
    live = [m for m in SNAPSHOT_MODULES if m in sys.modules]
    if live:
        raise RuntimeError("paths.freeze(%r) after %s was imported live"
                           % (version, ", ".join(live)))
    root = snapshot(version)
    missing = [m + ".py" for m in SNAPSHOT_MODULES
               if not os.path.exists(os.path.join(root, m + ".py"))]
    if missing:
        raise FileNotFoundError("%s's snapshot has no %s, which would be read"
                                " live" % (version, ", ".join(missing)))
    sys.path.insert(0, root)
    _frozen = version
    STUDIES = os.path.join(root, "studies")
    PRINT_GEOMETRY, MODEL_VOLUMES = model_files(version)
    SIM_OUT, SIM_PARTS, SIM_MESHES = sim_files(version)
    MODEL_RECORDING = os.path.join(RECORDED_BUILD,
                                   "build-layout-%s.txt" % version)


def frozen():
    """The version this process froze to, or None if it reads the live files."""
    return _frozen


# The documents about a frozen layout, each by its path from the workspace:
# v1's build and snapshot, and v2's build, two FEAs, snapshot and the
# records of its sim tests. They are held to the layout's own figures, never
# to the live files or a live layout's build. Listed by file, not by folder:
# sim/ holds v3's documents beside v2's records - v3-in-the-sim.md,
# overhang.md, and the README, which runs v3 bare and describes both
# layouts - and a folder rule would hold them to v2 and hide them from v3.
FROZEN_DOCS = {
    "v1": ("chassis/build/build-layout.md", "chassis/build/v1/README.md"),
    "v2": ("chassis/build/build-layout-v2.md",
           "chassis/build/fea-base-v2.md", "chassis/build/fea-skirt-v2.md",
           "chassis/build/v2/README.md",
           "chassis/sim/accel-brake.md", "chassis/sim/head-push.md",
           "chassis/sim/motor-torque.md", "chassis/sim/rear-drive.md",
           "chassis/sim/tilt-table.md"),
}


def frozen_doc(rel):
    """The frozen layout a document, by its path from the workspace, is
    about, or None."""
    for version, docs in FROZEN_DOCS.items():
        if rel in docs:
            return version
    return None


def frozen_params(version):
    """A frozen layout's copy of params.py. v1 was frozen by copying under
    new names (build/v1/README.md); a later snapshot keeps the live name."""
    if version == "v1":
        return os.path.join(V1, "params_v1.py")
    return os.path.join(snapshot(version), "params.py")


# ---------------------------------------------------------------------------
# IS THE BUILT MODEL STILL THE CURRENT ONE?
#
# Eight studies read print-geometry.json and nothing checked that it was built
# from today's params.py. Tested on 2026-09-19 by changing SKIRT_T from 3 to 6
# and NOT re-running build-layout: sixty-eight figures were flagged, every one
# of them as a stale DOCUMENT. A reader following that advice would have
# rewritten sixty-eight document figures to agree with a robot built on the
# old wall. The file carried a `_built` date and nobody compared it.
#
# WHAT IS HASHED, AND WHY NOT THE OBVIOUS THING. params.py and part_mass.py are
# hashed by their module-level VALUES, not their text: these files are edited
# for prose constantly and a comment must not make the model look stale, while
# a changed number must. Their FUNCTIONS are geometry too - the motor leads'
# route is params.motor_lead_route(), and one more waypoint in it moves the
# route by millimetres while every value stays put - so each function and
# class a live module defines is hashed by its code, as below. A build script
# has no values to read - its code IS the geometry - so each layout's
# assembly and each part module are hashed by code_hash: their text with the
# COMMENTS and blank lines taken out.
#
# It used to be hashed by source_hash, its raw text, and that was the wrong
# price to pay. Measured 2026-09-21: correcting ONE stale comment - the
# "all 27.7 kg" at build-layout.py:1247, against an actual 25.46 - changed
# source_hash and so marked the model stale, and clearing that means a rebuild
# that rewrites 1.7 MB of tracked .FCStd. So the comment stayed wrong. A guard
# that makes the honest fix expensive is a guard that buys dishonest files.
#
# Not the AST, and that reason has not changed: build-layout.py runs under
# FreeCAD's interpreter and the checks run under the system one, and ast.dump's
# output differs between Python versions. That would report every model as
# stale, for ever.
#
# code_hash sidesteps it by using tokenize ONLY to locate comment spans, then
# hashing the remaining TEXT - never a token stream. Token types renumber
# between versions and 3.12 re-tokenised f-strings entirely (PEP 701), but no
# version disagrees about where a comment is, and an f-string never contains a
# COMMENT token. Verified 2026-09-21 on FreeCAD's 3.11 and the system 3.14:
# identical hashes for all three build scripts, and identical on a file of
# nested f-strings with '#' inside them.

def value_hash(module):
    """A hash over what a module's consumers can actually read from it.

    Public module-level numbers, strings and tuples of them, and the code of
    each function and class the module defines at its top level, private ones
    included: its lines with comments and blank lines gone, as code_hash reads
    a file. Comments and line endings cannot reach it, and repr is exact for
    floats. ast only finds where each definition starts and ends; the TEXT is
    hashed, so the hash holds across interpreters (the note above).

    A FROZEN COPY - a module under build/: v1's, or a snapshot's - is hashed
    by its values alone. That is the rule every frozen recording was made
    under, and a frozen copy is only ever put back, never edited, so
    rehashing it would call those recordings stale for a change of rule and
    not of robot.
    """
    import ast
    import hashlib
    out = []
    for name in sorted(vars(module)):
        if name.startswith("_"):
            continue
        value = getattr(module, name)
        if isinstance(value, (int, float, str, bool, tuple, list, dict)):
            out.append("%s=%r" % (name, value))
    path = os.path.abspath(module.__file__)
    if not os.path.normcase(path).startswith(os.path.normcase(BUILD + os.sep)):
        text, lines = _code_lines(path)
        for node in ast.parse(text).body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.ClassDef)):
                first = min([node.lineno]
                            + [d.lineno for d in node.decorator_list])
                out.append("\n".join(line for line in
                                     lines[first - 1:node.end_lineno] if line))
    return hashlib.sha1("\n".join(out).encode("utf-8")).hexdigest()[:12]


def _code_lines(path):
    """A file's text, and its lines with each comment cut out and trailing
    space gone, one per line of the file.

    Line endings are normalised first: this repo round-trips between CRLF and
    LF, so the bytes on disk are not the same on two machines holding the same
    file. tokenize only locates the comment spans; the text with those spans
    cut out is what a hash reads. Deliberately NOT a token stream: see the
    note above for why this has to survive two interpreters.
    """
    import io
    import tokenize
    with open(path, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    text = data.decode("utf-8")
    spans = {}
    for tok in tokenize.tokenize(io.BytesIO(data).readline):
        if tok.type == tokenize.COMMENT:
            spans.setdefault(tok.start[0], []).append(
                (tok.start[1], tok.end[1]))
    lines = []
    for n, line in enumerate(text.split("\n"), 1):
        for a, b in sorted(spans.get(n, []), reverse=True):
            line = line[:a] + line[b:]
        lines.append(line.rstrip())
    return text, lines


def code_hash(path):
    """A hash of a file's CODE - its text with comments and blank lines gone,
    as _code_lines reads it.

    A DOCSTRING is not a comment and still counts. That is the conservative
    side to be on - a docstring is a runtime value, and a script whose stated
    purpose changed is worth a second look at its output.
    """
    import hashlib
    kept = [line for line in _code_lines(path)[1] if line]
    return hashlib.sha1("\n".join(kept).encode("utf-8")).hexdigest()[:12]


def model_fingerprint(version, params_module, part_mass_module,
                      decisions_module):
    """What a layout's model depends on, as {file: hash}.

    params.py, part_mass.py and decisions.py by value, each named by the file
    it was read from - a frozen version's are its snapshot's - and the
    layout's assembly and every part module in build/<version>/ by code, so a
    change to any one part shows. v1's build writes its own from its snapshot
    and does not call this.
    """
    out = {}
    for module in (params_module, part_mass_module, decisions_module):
        name = os.path.relpath(module.__file__, ROOT).replace("\\", "/")
        out[name] = value_hash(module)
    script = "build-layout-%s.py" % version
    out["build/" + script] = code_hash(os.path.join(BUILD, script))
    folder = os.path.join(BUILD, version)
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            out["build/%s/%s" % (version, name)] = code_hash(
                os.path.join(folder, name))
    return out
