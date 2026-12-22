"""Do the build scripts still run, and does anything name them?

The other four guards hold numbers to other numbers. None of them opens
build/, and on 2026-09-18 that showed: the reorganisation gave
scale-drawing.py `paths.OUT` and never gave it `import paths`, so every run
from the evening of 2026-09-17 ended in NameError. It sat broken for a day
because nothing ran it and chassis/README.md had never named it - the only
script in build/ the README left out was the only one that broke.

WHY py_compile IS NOT ENOUGH. A name used but never bound is not a syntax
error. The file compiles, imports, and dies at the line that reaches for it -
which, in a script whose work happens at the end, is after everything expensive
has already run. That is the class of bug this catches, and it is the only
static check here.

The definition side is deliberately OVER-generous: every name bound anywhere
in the module counts, whatever its scope. A stricter reading would flag names
that are genuinely fine - a comprehension variable, a value assigned in one
branch - and a guard that cries wolf gets switched off. Over-generous still
catches the real case, because `paths` was bound NOWHERE.

MOST CANNOT BE RUN HERE. build-layout, build-layout-v2, build-layout-v3,
build-spine, measure-vendor and the FEAs need FreeCAD's own interpreter, and
so do the layouts' part modules, so this check reads them and does not run
them. That is a
weaker statement and it is made in the output rather than hidden: run them
with freecadcmd after anything they touch moves.

Standalone: imports no CAD, builds nothing. Exits non-zero on any failure.
"""

import ast
import builtins
import io
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

# A script that reaches for FreeCAD cannot run under this interpreter.
FREECAD = ("FreeCAD", "Part", "Draft", "Mesh", "Import")

ALWAYS = {"__file__", "__name__", "__doc__", "__builtins__", "__spec__",
          "__package__", "__loader__", "__debug__"}


def bound_names(tree):
    """Every name this module binds, anywhere, at any scope."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            out.add(node.id)
        elif isinstance(node, ast.arg):
            out.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                               ast.ClassDef)):
            out.add(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            out.update(node.names)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            out.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                # "import os.path" binds "os"; "import x as y" binds "y".
                out.add(alias.asname or alias.name.split(".")[0])
    return out


def unbound(path):
    """Names the module reads that it never binds. The paths.OUT case."""
    tree = ast.parse(io.open(path, encoding="utf-8").read(), path)
    known = bound_names(tree) | set(dir(builtins)) | ALWAYS
    seen = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
                and node.id not in known):
            seen.setdefault(node.id, node.lineno)
    return sorted(seen.items(), key=lambda kv: kv[1])


def needs_freecad(path, seen=None):
    """Does a script reach FreeCAD - itself, or through a module of this
    repo that it imports, as the FEAs do through chassis/fea.py?"""
    seen = set() if seen is None else seen
    if path in seen:
        return False
    seen.add(path)
    tree = ast.parse(io.open(path, encoding="utf-8").read(), path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        else:
            continue
        for name in names:
            top = name.split(".")[0]
            if top in FREECAD:
                return True
            if any(needs_freecad(f, seen) for f in _local(top)):
                return True
    return False


def _local(top):
    """The files of this repo a top-level import name can mean: a module in
    chassis/ or build/, or every module of a package there."""
    out = []
    for folder in (paths.ROOT, paths.BUILD):
        if os.path.isfile(os.path.join(folder, top + ".py")):
            out.append(os.path.join(folder, top + ".py"))
        package = os.path.join(folder, top)
        if os.path.isdir(package):
            out += [os.path.join(package, f) for f in sorted(os.listdir(package))
                    if f.endswith(".py")]
    return out


def scripts():
    return sorted(f for f in os.listdir(paths.BUILD) if f.endswith(".py"))


def layouts():
    """Each layout a build-layout-vN.py assembles from part modules: "v2", ...

    v1's build predates the part modules, so it is not one of them."""
    out = []
    for name in scripts():
        if not re.match(r"build-layout-v\d+\.py$", name):
            continue
        version = name[len("build-layout-"):-3]
        if os.path.exists(os.path.join(paths.BUILD, version, "__init__.py")):
            out.append(version)
    return out


def modules():
    """Each layout's part modules, as "v2/name.py". The assembly runs them,
    so they are read here for the same unbound-name fault, and not run: they
    need FreeCAD."""
    return ["%s/%s" % (version, name) for version in layouts()
            for name in sorted(os.listdir(os.path.join(paths.BUILD, version)))
            if name.endswith(".py")]


def run(path):
    """Exit status and the last line of output, for a script we can run."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run([sys.executable, path], capture_output=True,
                          text=True, env=env, cwd=paths.ROOT)
    tail = (done.stderr or done.stdout or "").strip().splitlines()
    return done.returncode, tail[-1] if tail else ""


# A rectangle SVG will not draw. The spec makes a negative width or height an
# error and the element is simply not rendered - so the shape is absent from
# the page and present in the file, which is the one failure a person looking
# at a drawing cannot see. scale-drawing.py mirrors its front and plan views
# by negating a coordinate, which hands the far side x1 below x0, and four
# shapes - the right caster, the right tyre twice and the right wheel well -
# were missing for the whole life of the file. Running a script is not the
# same as looking at what it wrote.
_BAD_RECT = re.compile(r'<rect[^>]*\b(?:width|height)="-')


# What each runnable script writes, so the check can open it. Only the SVG is
# here: the JSON files come from the FreeCAD scripts, which this cannot run.
OUTPUTS = {"scale-drawing.py": ("scale-drawing.svg",)}


def svg_faults(path):
    """Shapes in an SVG that will not render."""
    if not os.path.exists(path):
        return ["never written - run the script that makes it"]
    text = io.open(path, encoding="utf-8").read()
    n = len(_BAD_RECT.findall(text))
    if n:
        return ["%d rect(s) with a negative width or height - SVG draws "
                "NOTHING for those" % n]
    return []


# The JSON files each layout's build writes, paths.model_data(); the studies
# read the live model's. The build records what it was built FROM; if that
# no longer matches, eight studies are computing today's parameters against
# yesterday's robot and the other guards will report it as stale DOCUMENTS -
# which is the wrong repair, sixty-eight figures' worth.


def snapshot_modules(version):
    """A frozen layout's params, part_mass and decisions, from its snapshot.

    Loaded under names of their own, so this process's live modules stay as
    they are. None of the three imports another file of this repo, so
    nothing live is mixed in."""
    import importlib.util
    out = []
    for name in ("params", "part_mass", "decisions"):
        spec = importlib.util.spec_from_file_location(
            "_%s_%s" % (version, name),
            os.path.join(paths.snapshot(version), name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out.append(mod)
    return out


def model_faults():
    """Files a built model was made from that have changed since.

    A frozen layout's data is held to its snapshot, which no live edit can
    move, and any other layout's to the live files."""
    import decisions
    import params
    import part_mass
    notes = []
    for version in layouts():
        frozen = os.path.isdir(paths.snapshot(version))
        if frozen:
            try:
                modules = snapshot_modules(version)
            except FileNotFoundError as e:
                notes.append("%s's snapshot has no %s - see %s/frozen/ above"
                             % (version, os.path.basename(e.filename or "?"),
                                version))
                continue
        else:
            modules = (params, part_mass, decisions)
        notes += data_faults(version,
                             paths.model_fingerprint(version, *modules),
                             frozen)
    return notes


def data_faults(version, want, frozen=False):
    """One layout's data files against what it should have been built from.

    For a frozen layout the repair is to put back what changed: rebuilding
    would make the change part of the frozen record."""
    notes = []
    script = "build-layout-%s.py" % version
    for path in paths.model_data(version):
        name = "%s/%s" % (version, os.path.basename(path))
        if not os.path.exists(path):
            notes.append("%s is missing - run %s" % (name, script))
            continue
        got = json.load(io.open(path, encoding="utf-8")).get("_inputs")
        if got is None:
            notes.append("%s predates the input fingerprint - rebuild it"
                         % name)
            continue
        moved = [f for f in sorted(set(want) | set(got))
                 if want.get(f) != got.get(f)]
        if moved and frozen:
            notes.append("%s was built from a different %s - %s is frozen, "
                         "so put back what changed (build/%s/README.md)"
                         % (name, " and ".join(moved), version, version))
        elif moved:
            notes.append("%s was built from a different %s - rerun "
                         "%s with freecadcmd"
                         % (name, " and ".join(moved), script))
    return notes


# The line a snapshot copy states its code's hash on. A comment, so outside
# the hash it states.
_FROZEN_HASH = re.compile(r"^# frozen code_hash=([0-9a-f]{12})\s*$", re.M)


# What each frozen layout's snapshot must hold, and the commit its copies are
# exact copies of. Kept here, outside the copies, so a copy that is edited
# and re-stamped, deleted, or added cannot vouch for itself: git holds what
# each one has to be.
SNAPSHOT_OF = {
    "v2": ("fa64337", (
        "params.py", "part_mass.py", "decisions.py", "vendor_specs.py",
        "fea.py",
        "studies/battery-packing.py", "studies/caster-stability.py",
        "studies/deck-load.py", "studies/deck1-packing.py",
        "studies/drive-check.py", "studies/lidar-mount.py",
        "studies/mast-foot-fixing.py", "studies/pack-architecture.py",
        "studies/power-block.py", "studies/print-plan.py",
        "studies/restrained-push.py", "studies/skirt-fixing.py",
        "studies/skirt-loads.py")),
}

# A frozen layout's scripts that read its snapshot but are not copies of
# anything, by code hash. Its build is held by its own recording; its FEAs,
# whose recordings go stale only "on demand", are held here.
FROZEN_SCRIPTS = {
    "v2": {"fea-base-v2.py": "752074ea4198",
           "fea-skirt-v2.py": "b41aec312c32"},
}


def snapshot_copies(version):
    """Every .py file in a frozen layout's snapshot, as a path inside it."""
    root = paths.snapshot(version)
    out = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        out += [os.path.relpath(os.path.join(folder, f), root)
                .replace("\\", "/") for f in sorted(files) if f.endswith(".py")]
    return out


def at_commit(commit, rel):
    """A file under chassis/ as it stood at a commit, or None if git cannot say."""
    done = subprocess.run(["git", "show", "%s:chassis/%s" % (commit, rel)],
                          capture_output=True, cwd=paths.ROOT)
    return done.stdout if done.returncode == 0 else None


def snapshot_faults(version):
    """A frozen layout's snapshot against what it has to be.

    Every listed copy there and nothing else; each, past its comment header,
    its file at the freeze's commit byte for byte but for line endings, and
    matching the hash its header states; and each script frozen in place at
    its code hash. Anything else means what reads the snapshot - the frozen
    build, its FEAs, the sim - has quietly moved."""
    commit, want = SNAPSHOT_OF[version]
    root = paths.snapshot(version)
    have = snapshot_copies(version)
    notes = ["%s/frozen/%s is missing - restore it from %s"
             % (version, rel, commit) for rel in want if rel not in have]
    notes += ["%s/frozen/%s is no part of the snapshot - remove it"
              % (version, rel) for rel in have if rel not in want]
    for rel in want:
        if rel not in have:
            continue
        path = os.path.join(root, *rel.split("/"))
        with open(path, "rb") as f:
            copy = f.read().replace(b"\r\n", b"\n")
        stated = _FROZEN_HASH.search(copy.decode("utf-8"))
        then = at_commit(commit, rel)
        if then is None:
            notes.append("%s/frozen/%s cannot be read at %s from git"
                         % (version, rel, commit))
            continue
        then = then.replace(b"\r\n", b"\n")
        header = copy[:len(copy) - len(then)]
        if (not copy.endswith(then)
                or any(line and not line.startswith(b"#")
                       for line in header.split(b"\n"))
                or not stated or stated.group(1) != paths.code_hash(path)):
            notes.append("%s/frozen/%s differs from %s at %s - put it back"
                         % (version, rel, rel, commit))
    for name, code in sorted(FROZEN_SCRIPTS.get(version, {}).items()):
        if paths.code_hash(os.path.join(paths.BUILD, name)) != code:
            notes.append("%s was edited after %s was frozen - put it back"
                         % (name, version))
    return notes


def recording_faults():
    """Build recordings made from inputs that have changed since.

    checks/record-build.py keeps each build script's last accepted output, and
    that is the only thing holding its 308 printed figures to anything. But it
    needs FreeCAD, so it is run by hand and a recording can age in silence:
    params.py moves, nobody has FreeCAD open, and the file goes on describing
    a robot that no longer exists. The recording states what it was made from;
    this re-computes those hashes and says when they no longer match.

    Same shape as model_faults() above and for the same reason, on a different
    artefact: one guards the JSON the studies read, this guards the text the
    figures are compared against.
    """
    notes, stale = [], set()
    rec = recorder()
    # Each layout's build first: whether it is current decides what a stale
    # FEA of that layout is told below.
    order = sorted(scripts(), key=lambda n: not n.startswith("build-layout"))
    for name in order:
        path = os.path.join(paths.RECORDED_BUILD, name[:-3] + ".txt")
        if not os.path.exists(path):
            notes.append("%s has no recorded output - run "
                         "checks/record-build.py --record" % name)
            continue
        try:
            want = rec.inputs(name)
        except FileNotFoundError as e:
            notes.append("%s reads %s, which is missing"
                         % (name, os.path.relpath(e.filename or "?",
                                                  paths.ROOT)))
            continue
        got = {}
        for line in io.open(path, encoding="utf-8"):
            if not line.startswith("#"):
                break
            if line.startswith("# inputs "):
                got = dict(pair.split("=", 1)
                           for pair in line[9:].split())
        if not got:
            notes.append("%s's recording predates the input header - "
                         "re-record it" % name)
            continue
        moved = [f for f in sorted(want) if want[f] != got.get(f)]
        if moved:
            stale.add(name)
        reads = rec.DEPENDS.get(name, {}).get("values", ())
        snapshots = sorted({r.split("/")[1] for r in reads if "/frozen/" in r})
        frozen = name in rec.FROZEN or snapshots
        unmoved = snapshots and not any(
            snapshot_faults(v) or "build-layout-%s.py" % v in stale
            for v in snapshots)
        if moved and unmoved and not name.startswith("build-layout"):
            # Its snapshot and pinned scripts pass, and its layout's build -
            # which holds the part modules - is current, so nothing it reads
            # has moved since the freeze: the recording is the older thing.
            notes.append("%s was recorded from a different %s - it is frozen,"
                         " and its snapshot and its layout's build pass, so the"
                         " recording predates the freeze; run it by name to"
                         " renew it"
                         % (name, " and ".join(moved)))
        elif moved and frozen:
            notes.append("%s was recorded from a different %s - it is frozen,"
                         " so put back what changed, and re-record only after"
                         " a deliberate change to how it reads its inputs"
                         % (name, " and ".join(moved)))
        elif moved:
            notes.append("%s was recorded from a different %s - rerun "
                         "checks/record-build.py" % (name, " and ".join(moved)))
    return notes


def document_faults():
    """A build document's figures against the recording of its script.

    build/ was outside every figure guard, and check-doc-figures.py said so in
    its own closing note: its scripts need FreeCAD and they have no documents.
    record-build.py fixed the first half on 2026-09-20 by keeping what they
    print. This is the second half - a build script MAY now have a document
    beside it, and it is held to the recording rather than to a live run, so
    this still needs no FreeCAD.

    The recording is the right authority precisely because it is not live.
    recording_faults() above already says when a recording has aged; if it is
    current, holding a document to it is holding the document to the model.
    Two guards in series, each saying one thing.

    build-layout.md was the first, and writing it found three results that no
    active document carried: four solid interference pairs in the tower, a
    bumper sized for 4.0 m/s2 against a tip check that assumes 6.4, and the
    column's 25.6 N/mm and 19.2 Hz first mode.

    FOUR RULES, the first borrowed and the other three only a build document
    can bear. Until 2026-10-08 it read only figures with a unit beside them,
    so the tables in build-layout-v3.md were never checked: a guard gap's
    11.88 turned to 12.88 passed, and so did a guard block's 8.69 turned
    to 8.96.
      - check-doc-figures.py's near_misses(): a figure a few per cent off
        what the recording prints with the same unit, a coordinate 3 % or
        3 mm off one on its axis, and a table row drifted from the line it
        transcribes (row_misses).
      - Every number in a table row, label included, printed somewhere in
        the recording (unprinted_cells). No tolerance, so a cell moved by
        any amount is seen. A row that transcribes nothing is a row of such
        cells, so dead_rows() would only say it twice.
      - Every coordinate in the live model's prose, "Z 109.84", printed
        somewhere in the recording (unprinted_coordinates), since 2026-10-09.
      - Every bolt designation, M6 x 20, printed by the recording (bolts).
    WHAT IT STILL CANNOT SEE: a figure moved onto another number the
    recording prints - 11.88 written as the 10.99 two rows up, or M6 x 20 as
    the M6 x 25 the build names as the bolt it rejected - and a figure in
    prose with no unit and no axis: a count, "22 foot bolts", or "all 33
    printed parts". Absence is noise outside a table, so those are read by
    a person, and the cited documents' counts by check-cited-figures.py.

    Returns (notes, rotten). rotten is every DOC_WAIVED key, of a document
    checked here, that waived nothing - reported, as the other guards report
    theirs, so a waiver cannot outlive its figure and wait to hide a new one.
    """
    notes, used, seen = [], set(), set()
    cdf = figure_reader()
    for name in scripts():
        doc = os.path.join(paths.BUILD, name[:-3] + ".md")
        if not os.path.exists(doc):
            continue
        rec = os.path.join(paths.RECORDED_BUILD, name[:-3] + ".txt")
        if not os.path.exists(rec):
            notes.append("%s has a document and no recording to hold it to"
                         % name)
            continue
        # body() drops the recording's own '# inputs ...' header, whose
        # hashes are full of digits that are not figures.
        output = recorder().body(io.open(rec, encoding="utf-8").read())
        text = io.open(doc, encoding="utf-8").read()
        doc_name = name[:-3] + ".md"
        seen.add(doc_name)

        def waived(value, unit):
            key = (doc_name, value, unit)
            if key in DOC_WAIVED:
                used.add(key)
                return True
            return False

        flagged = set()
        for value, unit, printed in cdf.near_misses(output, text):
            flagged.add(value)
            if not waived(value, unit):
                notes.append("%s:%s says %s%s and the recording has %s"
                             % (doc_name, _line_of(cdf, text, value, unit),
                                cdf._plain(value),
                                " " + unit if unit else " in a table row",
                                cdf._plain(printed)))
        for line, value, _row in cdf.unprinted_cells(output, text):
            if value not in flagged and not waived(value, ""):
                notes.append("%s:%d has %s in a table row, and the recording "
                             "prints it nowhere"
                             % (doc_name, line, cdf._plain(value)))
        # The live model's document only: a frozen layout's carries inputs
        # it was built from, its caster pivots' Y among them, as written.
        if paths.frozen_doc("chassis/build/" + doc_name) is None:
            for line, value, axis in cdf.unprinted_coordinates(output, text):
                if value not in flagged and not waived(value, axis):
                    notes.append("%s:%d has %s %s, and the recording prints "
                                 "it nowhere"
                                 % (doc_name, line, axis, cdf._plain(value)))
        printed_bolts = set(bolt for _n, bolt, _l in cdf.bolts(output))
        for line, bolt, _text in cdf.bolts(text):
            written = "M%d x %d" % bolt
            if bolt not in printed_bolts and not waived(written, "bolt"):
                notes.append("%s:%d names %s, and the recording never does"
                             % (doc_name, line, written))
    rotten = [k for k in sorted(DOC_WAIVED) if k[0] in seen and k not in used]
    return notes, rotten


def _line_of(cdf, text, value, unit):
    """The first line of a document carrying a figure, for the reader."""
    for number, line in enumerate(text.splitlines(), 1):
        if unit:
            hit = any(u == unit and abs(v - value) < 1e-6
                      for v, u, _p in cdf.figures(line))
        else:
            hit = any(abs(v - value) < 1e-6
                      for v in cdf._numbers(cdf._normalise(line)))
        if hit:
            return number
    return "?"


def figure_reader():
    """check-doc-figures.py, for its reading of a figure and nothing else.

    Lazily, like recorder(): this check must keep working with no FreeCAD, and
    an import failure has to be a fault rather than a traceback.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "check_doc_figures", os.path.join(paths.CHECKS,
                                          "check-doc-figures.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Deliberate, keyed (document, value as written, unit). Same contract as the
# other guards': the reason is the point. A table cell's unit is "", and a
# bolt is keyed (document, "M6 x 20", "bolt").
DOC_WAIVED = {
    ('build-layout-v2.md', 18.0, 'mm'):
        "params.SKIRT_LAND, where the foot flange's and the seat's inner "
        "edges stand, which ADR-0021 kept; the build prints their 14 mm "
        "widths, not the land. The 17 it meets is the deck bolts' grip.",
    ('build-layout-v2.md', 8.0, 'mm'):
        "v1's deck 1 thickness, the envelope v2 moved off, which the build "
        "does not print. The 8.2 it meets is the lowered mast cover's "
        "clearance under the top plug's cross bolts.",
    ('build-layout-v2.md', 68.0, 'mm'):
        "params.SHROUD_W, the mast shroud's square, which the build does "
        "not print. The 64 it meets is the top segment's slide down onto "
        "deck 2.",
    ('build-layout-v3.md', 68.0, 'mm'):
        "params.SHROUD_W, the mast shroud's square, which the build does "
        "not print. The 64 it meets is the top segment's slide down onto "
        "deck 2.",
    ('build-layout-v2.md', 227.0, 'Z'):
        "the foot of the column's cable window, Z 227 to 247, which the "
        "build cuts and does not print. The 225 it meets is the spigot's "
        "top.",
}


def on_demand(note):
    """Whether a stale-recording note is about a script the recorder runs
    only when named. Such a script takes minutes, so its recording going
    stale is said and left to that run to clear, not counted as a fault."""
    return note.split(" ", 1)[0] in recorder().ON_DEMAND


def recorder():
    """record-build.py, imported for its input hashes and nothing else.

    It is imported lazily: importing it runs no build, but this check is the
    one thing in the repo that must keep working when FreeCAD is not
    installed, and a failure to import must be a fault and not a traceback.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "record_build", os.path.join(paths.CHECKS, "record-build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    readme = io.open(os.path.join(paths.ROOT, "README.md"),
                     encoding="utf-8").read()
    bad = 0

    for name in scripts():
        path = os.path.join(paths.BUILD, name)
        notes = []

        for missing, line in unbound(path):
            notes.append("line %d uses '%s', which nothing in the file binds"
                         % (line, missing))

        if needs_freecad(path):
            state = "read only - needs freecadcmd"
        else:
            code, tail = run(path)
            if code:
                notes.append("exit %d: %s" % (code, tail[:80]))
                state = "RAN AND FAILED"
            else:
                state = "ran"
                # And then LOOK at what it wrote. Running is not enough: a
                # drawing can run clean and still be missing shapes.
                for out_name in OUTPUTS.get(name, ()):
                    notes.extend(svg_faults(os.path.join(paths.OUT, out_name)))
                if not notes:
                    state = "ran, output checked"

        # The README is how a person finds a script at all. The one it left
        # out is the one that broke.
        if name not in readme:
            notes.append("chassis/README.md never names it, so nobody runs it")

        print("  %-22s %s" % (name, "PROBLEM" if notes else state))
        for note in notes:
            print("       %s" % note)
        bad += len(notes)

    for name in modules():
        notes = ["line %d uses '%s', which nothing in the file binds"
                 % (line, missing)
                 for missing, line in unbound(os.path.join(paths.BUILD, name))]
        print("  %-22s %s" % (name, "PROBLEM" if notes else
                              "read only - a %s part module"
                              % name.split("/")[0]))
        for note in notes:
            print("       %s" % note)
        bad += len(notes)

    for version in layouts():
        if not os.path.isdir(paths.snapshot(version)):
            continue
        notes = snapshot_faults(version)
        commit, want = SNAPSHOT_OF[version]
        print("  %-22s %s" % (version + "/frozen/", "PROBLEM" if notes else
                              "%d copies, each as at %s" % (len(want), commit)))
        for note in notes:
            print("       %s" % note)
        bad += len(notes)

    print("")
    for note in model_faults():
        print("  %-22s %s" % ("out/*.json", "STALE"))
        print("       %s" % note)
        bad += 1

    for note in recording_faults():
        late = on_demand(note)
        print("  %-22s %s" % ("recorded/build/",
                              "STALE, run on demand" if late else "STALE"))
        print("       %s" % note)
        if late:
            print("       - rerun it by name before quoting its figures")
        else:
            bad += 1

    # A build script may have a document beside it. Held to the recording
    # rather than to a live run, so this still needs no FreeCAD.
    behind, rotten = document_faults()
    for note in behind:
        print("  %-22s %s" % ("build/*.md", "BEHIND"))
        print("       %s" % note)
        bad += 1
    for doc, value, unit in rotten:
        print("  %-22s %s" % ("DOC_WAIVED", "MATCHES NOTHING"))
        print("       %s's waiver for %s %s - remove it"
              % (doc, value, unit))
        bad += 1

    print("")
    print("%d build script(s) checked. %s"
          % (len(scripts()),
             "All sound." if not bad else "%d problem(s)." % bad))
    print("  Reading a script is weaker than running it, and running it is")
    print("  weaker than reading what it wrote. The ones that need FreeCAD")
    print("  are only read here; run them with freecadcmd when their geometry")
    print("  moves - and the JSON files they write are checked against")
    print("  the parameters they were built from, which is not the same as")
    print("  being checked against the solid. What they PRINT is held by")
    print("  checks/record-build.py, which this can only tell you is out of")
    print("  date; only that script, with FreeCAD, can tell you what moved.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
