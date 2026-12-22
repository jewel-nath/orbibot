"""The sim tests' recordings, and what each one was made from.

    checks/recorded/sim/<test>.txt      its bare run, on v3, the drawn design
    checks/recorded/sim/v2/<test>.txt   its --layout v2 run, on v2's snapshot

A sim test takes minutes, so no guard runs one. check-figure-drift.py
--record sim/<test> (or sim/v2/<test>) runs it through run() and keeps what
it printed under a header naming what the run was made from; faults()
hashes those again from the files on disk, so a recording that no longer
says what its test would print is found without running anything. The
documents about v3's sim (DOCS) are held to the v3 recordings, and a figure
quoted from v2's records to the v2 ones (record_output()).

WHAT A RUN READS IS WATCHED, NOT LISTED. rear-drive.py loads four tests and
two studies by path, v2's accel-brake.py reads a build script's text, and
the tests change at every step; a list of their inputs kept by hand would go
stale the way the recordings it guards would. So run() starts the test
under an audit hook that notes every file it opens, its imports included,
and those are what the header names. A process the test starts is not
watched; the script it runs is named.

THE HASHES ARE THE BUILD RECORDINGS' (record-build.py). A module the test
reads values from - params.py, part_mass.py, decisions.py, vendor_specs.py,
live or a snapshot's copy - is hashed by paths.value_hash, and any other
code by paths.code_hash, so a comment changes nothing. paths.py is left out:
where a file lives is no figure. A layout's data, the sim's dump among it, is
held by the model fingerprint it carries, which faults() can compute with no
dump on disk, and the dump's maker, sim/export-sim-model.py, is an input of
every run that reads one. The MuJoCo the run imported is named too, since an
upgrade can move a figure; it is compared only where MuJoCo is installed.

AND THE BODY IS HASHED, since its inputs say nothing about a hand edit: v2's
rear-drive recording took 683 mm written 693 and every guard passed, so v2's
freeze held only when a test was re-run. The header carries the hash of what
the run printed, and faults() fails a recording whose body no longer has it.

A RECORDING THAT SETS LAYOUTS SIDE BY SIDE, v2's rear-drive with v2, A and B,
is read a layout at a time (layout_cells()), so a figure quoted for B is held
to B's column and lines, not to everything the run printed: B's 2.75 m/s²
written as A's 2.78 passed while the pool was the whole recording.

Imported by the guards through its path, as they import each other. No CAD,
no MuJoCo: run() is the only thing here that starts the sim.
"""

import datetime
import difflib
import hashlib
import importlib.metadata
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

# Each test that is recorded, and the arguments of its recorded run.
TESTS = {"tilt-table": (), "accel-brake": (), "head-push": (),
         "motor-torque": (), "rear-drive": (), "overhang": (),
         "view-model": ("--check",)}
# The tests recorded on v2 as well: overhang is new with v3, and v2 has no
# record of it to keep.
V2_TESTS = ("tilt-table", "accel-brake", "head-push", "motor-torque",
            "rear-drive", "view-model")

# What in a test's output is not reproducible, and what it is recorded as:
# view-model's speed is the wall clock's.
MASKS = ((re.compile(r"\d+(?:\.\d+)?(?= x real time)"), "~"),)

# v3's sim documents, by name in sim/, and the tests whose v3 recordings each
# is held to, None for every one. A figure beside a link to one is held to
# them too (check-cited-figures.py).
DOCS = {"v3-in-the-sim": None, "overhang": ("overhang",)}
# Held as a cited document is, each figure printed by its recordings
# (check-cited-figures.py); and as a study's document is to its script
# (check-doc-figures.py).
CITED_DOCS = ("v3-in-the-sim",)
STUDY_DOCS = ("overhang",)

# The modules a test reads values from, at chassis/ or in a snapshot.
VALUES = ("params.py", "part_mass.py", "decisions.py", "vendor_specs.py")
_SNAPSHOT = re.compile(r"^build/v\d+/frozen$")

# Runs the test as `python <script> <args>` would, with an audit hook noting
# each file it opens and each script it starts, and writes them to the trace.
_WATCH = r"""
import os, runpy, sys
script, trace = sys.argv[1], sys.argv[2]
sys.argv = [script] + sys.argv[3:]
if sys.path and sys.path[0] == "":
    sys.path[0] = os.path.dirname(script)
else:
    sys.path.insert(0, os.path.dirname(script))
read = set()
def watch(event, args):
    try:
        if event == "open" and not isinstance(args[0], int):
            read.add(os.path.abspath(os.fsdecode(args[0])))
        elif (event == "subprocess.Popen"
              and not isinstance(args[1], (str, bytes))):
            read.update(os.path.abspath(a) for a in args[1]
                        if isinstance(a, str) and a.endswith(".py"))
    except Exception:
        pass
sys.addaudithook(watch)
try:
    runpy.run_path(script, run_name="__main__")
finally:
    mujoco = sys.modules.get("mujoco")
    with open(trace, "w", encoding="utf-8") as f:
        f.write("\n".join([getattr(mujoco, "__version__", "")] + sorted(read)))
"""


def _chooser():
    """sim/sim_layout.py, for the flag and the variable a sim process is
    told its layout by. Loading it chooses nothing."""
    spec = importlib.util.spec_from_file_location(
        "_sim_layout", os.path.join(paths.SIM, "sim_layout.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record_name(test, layout):
    """A recording's name, as the recorder takes it: sim/NAME, sim/v2/NAME."""
    return "sim/" + test if layout == "v3" else "sim/%s/%s" % (layout, test)


def parse_name(name):
    """(test, layout) for sim/NAME or sim/v2/NAME, or None."""
    parts = name.strip("/").split("/")
    if len(parts) == 2 and parts[0] == "sim" and parts[1] != "v2":
        return parts[1], "v3"
    if len(parts) == 3 and parts[:2] == ["sim", "v2"]:
        return parts[2], "v2"
    return None


def expand(name):
    """The (test, layout) pairs a name on the command line stands for: sim
    for every v3 test whose script exists, sim/v2 for every v2 one; None if
    the name is no sim recording's."""
    if name.strip("/") in ("sim", "sim/v2"):
        layout = "v2" if name.strip("/") == "sim/v2" else "v3"
        return [(t, layout) for t in tests(layout)]
    one = parse_name(name)
    return [one] if one else None


def script(test):
    return os.path.join(paths.SIM, test + ".py")


def tests(layout):
    """The tests recorded on a layout, those whose scripts exist."""
    names = TESTS if layout == "v3" else V2_TESTS
    return [t for t in names if os.path.exists(script(t))]


def known(test, layout):
    """Whether the recorder runs this test on this layout."""
    return test in (TESTS if layout == "v3" else V2_TESTS)


def record_path(test, layout):
    folder = paths.RECORDED_SIM if layout == "v3" else os.path.join(
        paths.RECORDED_SIM, layout)
    return os.path.join(folder, test + ".txt")


def command(test, layout):
    """The command that re-records a recording."""
    return ("python chassis/checks/check-figure-drift.py --record %s"
            % record_name(test, layout))


def recordings():
    """(test, layout) of every recording on disk."""
    out = []
    for layout in ("v3", "v2"):
        folder = os.path.dirname(record_path("x", layout))
        if os.path.isdir(folder):
            out += [(f[:-4], layout) for f in sorted(os.listdir(folder))
                    if f.endswith(".txt")]
    return out


def body(text):
    """A recording without its header, the lines at its top that start
    with '#': hashes and a date, full of digits that are no figures."""
    lines = text.splitlines(True)
    n = 0
    while n < len(lines) and lines[n].startswith("#"):
        n += 1
    return "".join(lines[n:])


def recorded(test, layout):
    """A recording's output, or None if it has none."""
    path = record_path(test, layout)
    if not os.path.exists(path):
        return None
    return body(read(path))


def read(path):
    """A text file's contents."""
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def mask(output):
    for pattern, written in MASKS:
        output = pattern.sub(written, output)
    return output


# ---------------------------------------------------------------------------
# WHAT A RECORDING WAS MADE FROM.

_loaded = [0]


def _load(path):
    """A module by its path, under a name of its own, for its values."""
    _loaded[0] += 1
    spec = importlib.util.spec_from_file_location(
        "_sim_input_%d" % _loaded[0], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def key(path):
    """A file's name in a header, its path from chassis/, or None for one no
    recording is held to: outside chassis/, paths.py, the checks' own code,
    and a layout's data, which the model fingerprint holds."""
    path = os.path.abspath(path)
    folder, name = os.path.split(path)
    if os.path.basename(folder) == "__pycache__" and name.endswith(".pyc"):
        path = os.path.join(os.path.dirname(folder),
                            name.split(".")[0] + ".py")
    try:
        rel = os.path.relpath(path, paths.ROOT).replace("\\", "/")
    except ValueError:
        return None                       # another drive
    if (rel.startswith("../") or rel == "paths.py"
            or rel.split("/")[0] in ("out", "cad", "parts")
            or (rel.startswith("checks/")
                and not rel.startswith("checks/recorded/"))):
        return None
    return rel


def data_layout(path):
    """The layout whose data, under out/<layout>/, a file is; or None."""
    try:
        rel = os.path.relpath(os.path.abspath(path), paths.OUT)
    except ValueError:
        return None
    parts = rel.replace("\\", "/").split("/")
    return parts[0] if len(parts) > 1 and parts[0] != ".." else None


def hash_of(rel):
    """A file's hash, by the rule for its kind; None if it is gone."""
    path = os.path.join(paths.ROOT, *rel.split("/"))
    if not os.path.isfile(path):
        return None
    folder, name = os.path.split(rel)
    if name.endswith(".py"):
        if name in VALUES and (folder == "" or _SNAPSHOT.match(folder)):
            return paths.value_hash(_load(path))
        return paths.code_hash(path)
    with open(path, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    if rel.startswith("checks/recorded/"):
        # A recording's own header moves with every re-record.
        data = body(data.decode("utf-8")).encode("utf-8")
    return hashlib.sha1(data).hexdigest()[:12]


def fingerprint(layout):
    """The model fingerprint a layout's data carries while it is current:
    from its snapshot's params, part_mass and decisions if it is frozen,
    else from the live ones (paths.model_fingerprint)."""
    root = paths.snapshot(layout)
    if not os.path.isdir(root):
        root = paths.ROOT
    return paths.model_fingerprint(layout, *[
        _load(os.path.join(root, name))
        for name in ("params.py", "part_mass.py", "decisions.py")])


def installed_mujoco():
    """The MuJoCo installed here, or None; read without importing it."""
    try:
        return importlib.metadata.version("mujoco")
    except importlib.metadata.PackageNotFoundError:
        return None


def body_hash(output):
    """The hash of a recording's body, what its run printed, as its header
    carries it."""
    return hashlib.sha1(output.replace("\r\n", "\n").encode("utf-8")
                        ).hexdigest()[:12]


def header(test, layout, made, output):
    """A recording's header, from what run() found the run was made from and
    what it printed."""
    argv = ["sim/%s.py" % test] + list(TESTS[test])
    if layout != "v3":
        argv += ["--layout", layout]
    lines = ["# %s recorded %s by checks/check-figure-drift.py --record %s"
             % (" ".join(argv), datetime.date.today().isoformat(),
                record_name(test, layout)),
             "# inputs " + " ".join("%s=%s" % kv
                                    for kv in sorted(made["inputs"].items()))]
    for version, model in sorted(made["models"].items()):
        lines.append("# model %s %s" % (version, " ".join(
            "%s=%s" % kv for kv in sorted(model.items()))))
    if made.get("mujoco"):
        lines.append("# mujoco %s" % made["mujoco"])
    lines.append("# body %s" % body_hash(output))
    return "\n".join(lines) + "\n"


def made_from(text):
    """What a recording's header says it was made from, as run() gives it,
    and the hash of its body: {"inputs": {file: hash}, "models": {layout:
    {file: hash}}, "mujoco": version, "body": hash}; None if it has no
    header."""
    made = {"inputs": {}, "models": {}, "mujoco": None, "body": None}
    seen = False
    for line in text.splitlines():
        if not line.startswith("#"):
            break
        words = line[1:].split()
        if words[:1] == ["inputs"]:
            made["inputs"] = dict(w.split("=", 1) for w in words[1:])
            seen = True
        elif words[:1] == ["model"] and len(words) > 1:
            made["models"][words[1]] = dict(w.split("=", 1) for w in words[2:])
        elif words[:1] in (["mujoco"], ["body"]) and len(words) > 1:
            made[words[0]] = words[1]
    return made if seen else None


def faults(test, layout, cache=None):
    """Why a recording on disk no longer says what its test would print,
    each a line naming what changed and the command that re-records it; []
    if it is current or there is none. cache keeps the hashes and the
    fingerprints between calls."""
    cache = {} if cache is None else cache
    path = record_path(test, layout)
    if not os.path.exists(path):
        return []
    name = record_name(test, layout)
    if not known(test, layout):
        return ["%s is no recording the recorder makes - delete it" % name]
    if not os.path.exists(script(test)):
        return ["%s's test, sim/%s.py, is gone - delete the recording"
                % (name, test)]
    again = command(test, layout)
    text = read(path)
    made = made_from(text)
    if made is None:
        return ["%s predates the header naming its inputs - re-record it: %s"
                % (name, again)]
    notes = []
    if made["body"] is None:
        notes.append("%s predates the hash of its body in its header - "
                     "re-record it: %s" % (name, again))
    elif made["body"] != body_hash(body(text)):
        notes.append("%s's body is not what its run printed: it was edited "
                     "after it was recorded - restore it, or re-record it: %s"
                     % (name, again))
    for k in made["inputs"]:
        if k not in cache:
            cache[k] = hash_of(k)
    now = dict((k, cache[k]) for k in made["inputs"])
    gone = sorted(k for k in now if now[k] is None)
    moved = sorted(k for k in now if now[k] is not None
                   and now[k] != made["inputs"][k])
    if gone:
        notes.append("%s read %s, which is gone - re-record it: %s"
                     % (name, " and ".join(gone), again))
    if moved:
        notes.append("%s was recorded from a different %s - re-record it: %s"
                     % (name, " and ".join(moved), again))
    for version, was in sorted(made["models"].items()):
        if ("model", version) not in cache:
            cache["model", version] = fingerprint(version)
        model = cache["model", version]
        changed = [k for k in sorted(set(model) | set(was))
                   if model.get(k) != was.get(k)]
        if changed:
            notes.append("%s ran on %s's dump made from a different %s - "
                         "rebuild %s, re-export its dump with "
                         "sim/export-sim-model.py, then re-record it: %s"
                         % (name, version, " and ".join(changed), version,
                            again))
    have = installed_mujoco()
    if made["mujoco"] and have and have != made["mujoco"]:
        notes.append("%s was recorded with MuJoCo %s and this machine has %s"
                     " - re-record it: %s"
                     % (name, made["mujoco"], have, again))
    if notes and layout != "v3":
        notes.append("%s is v2's record: re-recorded it must print the same, "
                     "and the recorder refuses a change without --force"
                     % name)
    return notes


def all_faults():
    """faults() of every recording on disk, as (name, notes)."""
    cache = {}
    return [(record_name(t, l), faults(t, l, cache)) for t, l in recordings()]


# ---------------------------------------------------------------------------
# RUNNING A TEST.

def run(test, layout):
    """Run one test as `python chassis/sim/<test>.py` would, bare for v3 and
    with --layout for another layout, and say what it was made from:
    (output, made), or (None, why) if it failed or a file it read was
    changed while it ran."""
    chooser = _chooser()
    started = datetime.datetime.now().timestamp()
    with tempfile.TemporaryDirectory() as tmp:
        trace = os.path.join(tmp, "read.txt")
        env = dict((k, v) for k, v in os.environ.items()
                   if k != chooser.VARIABLE)
        # A cache prefix of its own, so no .pyc in the tree is read or made.
        env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                   PYTHONPYCACHEPREFIX=os.path.join(tmp, "pycache"))
        argv = ([sys.executable, "-c", _WATCH, script(test), trace]
                + list(TESTS[test])
                + ([chooser.FLAG, layout] if layout != "v3" else []))
        done = subprocess.run(argv, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              cwd=paths.ROOT, env=env)
        traced = (read(trace).splitlines()
                  if os.path.exists(trace) else [])
    if done.returncode != 0:
        return None, "exit %d: %s" % (done.returncode,
                                      (done.stderr or "").strip()[-110:])
    made, why = trace_made(traced, started)
    if why:
        return None, why
    return mask(done.stdout + done.stderr), made


def trace_made(traced, started):
    """What a run read, its trace's lines in - the MuJoCo it imported, then
    each file - as made_from() gives it; and why it cannot be recorded, or
    None."""
    inputs, data, edited = {}, {}, []
    for path in traced[1:]:
        version, rel = data_layout(path), key(path)
        if not os.path.isfile(path) or not (version or rel):
            continue
        if os.path.getmtime(path) >= started:
            edited.append(path)
        if version:
            data.setdefault(version, []).append(path)
        else:
            inputs[rel] = hash_of(rel)
    models = {}
    maker = "sim/export-sim-model.py"
    for version, files in sorted(data.items()):
        model = _fingerprint_read(files) or fingerprint(version)
        models[version] = model
        dump = any(os.path.relpath(f, paths.OUT).split(os.sep)[1:2] == ["sim"]
                   for f in files)
        if dump and hash_of(maker):
            inputs[maker] = hash_of(maker)
        for k in model:
            inputs.pop(k, None)
    if edited:
        return None, ("%s changed while it ran - run it again" % " and ".join(
            sorted(key(p) or os.path.relpath(p, paths.ROOT).replace("\\", "/")
                   for p in edited)))
    return {"inputs": inputs, "models": models,
            "mujoco": traced[0] if traced else ""}, None


def _fingerprint_read(files):
    """The model fingerprint carried by the data a run read: the sim's dump
    first, else the first data file that carries one; or None."""
    dump_first = sorted(files, key=lambda p: os.path.basename(p) != "parts.json")
    for path in dump_first:
        if not path.endswith(".json"):
            continue
        try:
            got = json.loads(read(path)).get("_inputs")
        except (ValueError, AttributeError):
            continue
        if got:
            return got
    return None


def write(test, layout, output, made):
    path = record_path(test, layout)
    if not os.path.isdir(os.path.dirname(path)):
        os.makedirs(os.path.dirname(path))
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(header(test, layout, made, output) + output)


def differences(was, now, most=6):
    """The first lines of a unified diff between two outputs."""
    lines = [l.rstrip("\n") for l in difflib.unified_diff(
        was.splitlines(True), now.splitlines(True), "recorded", "now", n=0)]
    return [l for l in lines[2:] if not l.startswith("@@")][:most]


# ---------------------------------------------------------------------------
# WHAT THE DOCUMENTS ARE HELD TO.

def doc_tests(doc):
    """The tests whose v3 recordings a v3 sim document is held to."""
    want = DOCS[doc]
    return [t for t in (want or tests("v3")) if os.path.exists(script(t))]


def doc_path(doc):
    return os.path.join(paths.WORKSPACE, "chassis", "sim", doc + ".md")


def doc_output(doc):
    """(text, None): the v3 recordings a v3 sim document is held to, one
    after another; or ("", why) if the document or one of them is missing.
    A document cited is a document read, so either is a fault."""
    rel = "chassis/sim/%s.md" % doc
    if not os.path.exists(doc_path(doc)):
        return "", "%s is cited and does not exist" % rel
    want = doc_tests(doc)
    if not want:
        return "", "%s is held to %s, which does not exist" % (
            rel, " and ".join("sim/%s.py" % t for t in DOCS[doc] or ()))
    missing = [t for t in want if recorded(t, "v3") is None]
    if missing:
        return "", "%s is held to %s, not recorded - record %s" % (
            rel, " and ".join("sim/%s" % t for t in missing),
            "; ".join(command(t, "v3") for t in missing))
    return "\n\n".join(recorded(t, "v3") for t in want), None


def record_docs():
    """v2's sim records by name in sim/: each test's frozen document, held
    to its v2 recording (check-doc-figures.py)."""
    return [t for t in V2_TESTS
            if "chassis/sim/%s.md" % t in paths.FROZEN_DOCS.get("v2", ())]


# A row of layout names over a recording's columns: indented past its labels,
# and nothing else on it.
_NAMES_ROW = re.compile(r"^ {8,}(?:[A-Za-z]\w{0,3} +)+[A-Za-z]\w{0,3} *$")
_NAMED_LINE = re.compile(r"\s*(\S+?)(?:'s|:)?\s")


def layout_cells(text):
    """({layout: [each cell and line that is its own]}, [the lines every
    layout shares]) for a recording that sets layouts side by side, under a
    row of their names; None for one that does not.

    A row pads each cell to its column's width, so its cells are counted
    from the right, as wide as its last; the first starts where the names'
    row does unless the label ran over it. Each cell keeps its row's label,
    whose words and conditions are every layout's. A line of its own names
    its layout first, "B: the CG", "B's grown rear", and a line indented
    under it, or a row of one cell in the block it opens, is that one's too;
    a title at the margin, "A 5 mm bump", names none.
    """
    lines = body(text).splitlines()
    head = next((i for i, line in enumerate(lines) if _NAMES_ROW.match(line)),
                None)
    if head is None:
        return None
    names = lines[head].split()
    label_end = len(lines[head]) - len(lines[head].lstrip())
    own, shared = dict((n, []) for n in names), []
    owner, indent = None, 0
    for index, line in enumerate(lines):
        if index == head:
            continue
        if not line.strip():
            owner = None
            continue
        lead = len(line) - len(line.lstrip())
        row = (_row_cells(line, label_end, len(names))
               if line.endswith(" ") else None)
        if row:
            label, cells = row
            if len(cells) == len(names):
                for name, cell in zip(names, cells):
                    own[name].append("  %s  %s" % (label, cell))
                continue
            if owner and len(cells) == 1:
                own[owner].append("  %s  %s" % (label, cells[0]))
                continue
        m = _NAMED_LINE.match(line)
        if lead and m and m.group(1) in own:
            owner, indent = m.group(1), lead
            own[owner].append(line)
        elif owner and lead > indent:
            own[owner].append(line)
        else:
            owner = None
            shared.append(line)
    return own, shared


def _row_cells(line, label_end, most):
    """(label, [cell, ...]) of a padded row, at most `most` cells; None for
    a line that is no row."""
    gaps = [m.end() for m in re.finditer(r"\s{2,}", line.rstrip())]
    if not gaps:
        return None
    width = len(line) - gaps[-1]
    n = min(most, (len(line) - label_end) // width)
    if n < 1:
        return None
    end = len(line)
    # A label padded out to its column, or one that ran over into it.
    first = (label_end if line[label_end - 2:label_end] == "  "
             else end - n * width)
    starts = [first] + [end - k * width for k in range(n - 1, 0, -1)]
    cells = [line[a:b].strip() for a, b in zip(starts, starts[1:] + [end])]
    return line[:first].strip(), cells


def record_cells(doc):
    """What v2's recordings print for one of v2's sim records, by its name
    in sim/ - its own test's, or every test's for "*" or a document that is
    no test's - as a list of texts:
    each whole recording, or with a layout after a colon, "rear-drive:B",
    that layout's own cells and lines one by one, and the lines every layout
    shares, where a recording sets layouts side by side. None if nothing is
    recorded."""
    return [t for per in _record_units(doc) for t in per] or None


def record_texts(doc):
    """record_cells() as one text for each recording it reads; None if
    nothing is recorded."""
    return ["\n\n".join(per) for per in _record_units(doc)] or None


def _record_units(doc):
    """record_cells() a list for each recording."""
    name, _, layout = doc.partition(":")
    want = [name] if name in V2_TESTS else list(V2_TESTS)
    out = []
    for test in want:
        text = recorded(test, "v2")
        if text is None:
            continue
        split = layout_cells(text) if layout else None
        out.append(split[0][layout] + split[1]
                   if split and layout in split[0] else [text])
    return out


def record_output(doc):
    """record_cells() as one text; None if nothing is recorded."""
    texts = record_cells(doc)
    return "\n\n".join(texts) if texts else None
