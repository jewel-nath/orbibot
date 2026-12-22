"""Hold the build scripts' printed figures to the last time they were built.

    python chassis/checks/record-build.py            compare all but the frozen
    python chassis/checks/record-build.py NAME...    compare only these
    python chassis/checks/record-build.py --record   accept today's output

IT REBUILDS THE CAD, which nothing else in checks/ does. The only way to see
what a build script prints is to run it, so the .FCStd, the flat patterns and
the data files each one writes are rewritten. That is why this is
record-build.py and not check-*.py: it is not in the guard set and no other
check calls it. v1's two builds and v2's are frozen and run only when named
(FROZEN).

WHY IT EXISTS. check-figure-drift.py holds every study to its last accepted
output by an exact signal - a figure that WAS printed, is NOT printed now, and
is still quoted in a document is stale by definition, with no tolerance and no
candidate pool. Nothing did that for build/. Measured 2026-09-19: the four
build scripts print 308 distinctive figures between them and 108 of those
were in no recording at all - the measured envelope of the motor STEP at
1043.6 cm3, the drawing's 1.73 : 1 wheel ratio, most of the model's mass
table. Nothing could tell when one of them changed.

WHAT IS STRIPPED BEFORE RECORDING, AND WHY EACH ONE HAD TO BE.

  FreeCAD's banner and progress bars. They go to STDOUT, not stderr, and land
  after the script's own output. build-layout.py's raw output holds 242
  distinctive figures and 200 of its own. The 42 between them are 38 progress
  percentages, the banner's version date and copyright years, and the byte
  size below - fewer than the 52 countable percentages printed, because 14 of
  those happen to equal a figure the script really prints.

  The saved file's BYTE SIZE. Measured by running build-spine.py four times
  with nothing changed at all: 20134, 20135, 20136 and 20140 bytes, while
  every geometry figure was identical each time. A zip's stored timestamps
  are not reproducible. A recording that kept the size would report a drift
  on every rebuild, which is the fastest way to teach someone to ignore it.

  This machine's home directory. Five lines print an absolute path and a
  recording is committed, so on any other clone all five would differ.

THE DOCUMENT SIDE IS DELIBERATELY WIDE. A dropped figure is looked for in
active documents. Identifiers, incompatible units, exact historical clauses
and figures verified against another cited source are excluded. Unattributed
claims remain in scope. The recorder still checks numeric presence rather
than proving that a document's row describes the same physical quantity.
A build that reads the live params.py is not held to the documents about a
frozen layout (paths.FROZEN_DOCS), which quote that layout's own figures.

A BUILD THAT FAILS IS A FAILURE. freecadcmd exits 0 when the script it runs
raises - an assert in a build included - and prints "Exception while
processing file" with the message instead, so that line counts as a failed
run whatever the exit code says.

Exits non-zero if any figure a build script has stopped printing is still
quoted, if a script has no recording, or if a build fails.
"""

import datetime
import glob
import hashlib
import importlib.util
import io
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths


def _sibling(name):
    """Import a check by its hyphenated filename.

    Both siblings are imported rather than copied: check-figure-drift.py owns
    the figure extraction and the stale/moved rule, and check-build-scripts.py
    already knows which scripts need FreeCAD. A second copy of either drifting
    from the first is the disease all of these exist to catch.
    """
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), os.path.join(paths.CHECKS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


drift = _sibling("check-figure-drift")
builds = _sibling("check-build-scripts")
cites = _sibling("check-cited-figures")

# Exact, unchanged claims that collided when the fork mass moved. Never
# waive a value across a document: the same number in a current build
# claim must still fail. These are history or a different physical item.
OTHER_CLAIMS = {
    ("chassis/studies/print-plan.md", 3.1):
        "That was 3.1 mm until",             # superseded CG change
    ("docs/current-baseline.md", 11.2):
        "5.59 m/s2 - 11.2x",                 # earlier tipping comparison
    ("docs/current-baseline.md", 184.0):
        "184 mm to 115",                     # earlier bumper comparison
    ("order-plan.md", 165.0):
        "front +225, rear -165, Y +/-100",   # candidate caster position
    ("chassis/studies/shell-splitting.md", 212.0):
        ("spans Y 168 to 212", "Y 212 and the outline"),  # tyre envelope
    ("chassis/parts/vendor/README.md", 28.0):
        "a 40 x 28 x 16 mounting window",    # ToF mounting envelope
    ("components.md", 60.0):
        "against -20-+60 for discharge",     # cell temperature range
}


def claim_text(text):
    """ASCII comparison for the exact unrelated clauses above."""
    text = drift.figs._normalise(text)
    for code, replacement in ((0x2192, "->"), (0x2212, "-"),
                              (0x2013, "-"), (0x2014, "-"),
                              (0x00b1, "+/-")):
        text = text.replace(chr(code), replacement)
    return " ".join(text.split())

_BANNER = re.compile(r"^(FreeCAD [\d.]+, Libs:"
                     r"|\(C\) \d{4}-\d{4} FreeCAD contributors"
                     r"|FreeCAD is free and open-source"
                     r"|Importing project files"
                     r"|Postprocessing"
                     r"|Recompute)")
_PROGRESS = re.compile(r"\(\s*\d+\s*%\)")
_BYTES = re.compile(r"\s*\(\d+ bytes\)")
# What freecadcmd prints, with exit code 0, when the script it runs raises.
_FAILED = re.compile(r"^Exception while processing file: .*$", re.M)


# What each build script's OUTPUT actually depends on, as paths under
# chassis/: modules it reads VALUES from, hashed by value_hash - a live
# one's functions by their code as well - and code it runs, hashed by
# code_hash. Explicit, because measure-vendor.py does not read
# params.py at all: hashing it there would make a vendor measurement read as
# stale every time a chassis dimension moved, and a guard that cries wolf gets
# switched off. Its inputs are the supplier files instead, handled in inputs().
# A study a build loads by name, _study("NAME"), is code it runs, and
# test-record-build.py fails if one is missing here.
#
# v1's two builds are frozen: they read the snapshot in build/v1/ and nothing
# live, so a v2 edit to params.py cannot read as a change to v1, and an edit
# to the snapshot does. build-spine.py prints spine-loads' whole load table
# through an import, which is why the frozen copy of that is code it runs.
#
# v2 is frozen too, through paths.freeze: its build and its FEAs read the
# snapshot in build/v2/frozen/, which is what is hashed for them. v2's
# assembly is hashed with every part module in build/v2/ - a path ending in a
# slash stands for every .py in that folder, and not in the snapshot below
# it - so a change to one part shows. fcstd_gui.py frames the GUI view and
# the layout builds print the framing, so it is code they run too; v1's
# recordings predate that and are left as they were frozen.
V2_SNAPSHOT = "build/v2/frozen/"

DEPENDS = {
    "build-layout.py": {"values": ("build/v1/params_v1.py",
                                   "build/v1/part_mass_v1.py")},
    "build-layout-v2.py": {"values": (V2_SNAPSHOT + "params.py",
                                      V2_SNAPSHOT + "part_mass.py",
                                      V2_SNAPSHOT + "decisions.py"),
                           "code": ("build/v2/", "fcstd_gui.py")},
    # v3's build takes PETG's strength from the study that owns it.
    "build-layout-v3.py": {"values": ("params.py", "part_mass.py",
                                      "decisions.py"),
                           "code": ("build/v3/", "fcstd_gui.py",
                                    "studies/mast-foot-fixing.py")},
    "build-spine.py": {"values": ("build/v1/params_v1.py",),
                       "code": ("build/v1/spine_loads_v1.py",)},
    "measure-vendor.py": {},
    "scale-drawing.py": {"values": ("params.py",)},
    # An FEA meshes v2's own parts, through the modules it imports and
    # nothing else, so a colour or a part it never meshes leaves it current.
    # The studies it takes figures from are code it runs.
    "fea-base-v2.py": {"values": (V2_SNAPSHOT + "params.py",
                                  V2_SNAPSHOT + "decisions.py",
                                  V2_SNAPSHOT + "vendor_specs.py"),
                       "code": (V2_SNAPSHOT + "fea.py", "build/v2/__init__.py",
                                "build/v2/base_shell.py",
                                "build/v2/casters.py", "build/v2/decks.py",
                                "build/v2/drive.py", "build/v2/hold_downs.py",
                                "build/v2/mast_foot.py",
                                "build/v2/sensors.py", "build/v2/shapes.py",
                                V2_SNAPSHOT + "studies/mast-foot-fixing.py",
                                V2_SNAPSHOT + "studies/restrained-push.py")},
    "fea-skirt-v2.py": {"values": (V2_SNAPSHOT + "params.py",
                                   V2_SNAPSHOT + "part_mass.py",
                                   V2_SNAPSHOT + "decisions.py",
                                   V2_SNAPSHOT + "vendor_specs.py"),
                        "code": (V2_SNAPSHOT + "fea.py", "build/v2/__init__.py",
                                 "build/v2/base_shell.py",
                                 "build/v2/casters.py", "build/v2/decks.py",
                                 "build/v2/drive.py", "build/v2/sensors.py",
                                 "build/v2/shapes.py",
                                 V2_SNAPSHOT + "studies/mast-foot-fixing.py",
                                 V2_SNAPSHOT + "studies/lidar-mount.py",
                                 V2_SNAPSHOT + "studies/restrained-push.py",
                                 V2_SNAPSHOT + "studies/skirt-fixing.py",
                                 V2_SNAPSHOT + "studies/skirt-loads.py")},
}

# Rebuilt only when named. A run with no names compares every other build
# and leaves v1 and v2 alone, because the plan rebuilds each twice in all:
# when it was frozen, and in the final audit.
FROZEN = ("build-layout.py", "build-spine.py", "build-layout-v2.py")

# Run only when named as well, because each run takes minutes: an FEA
# solves several meshes. check-build-scripts.py still says when its
# recording was made from inputs that have moved.
ON_DEMAND = ("fea-base-v2.py", "fea-skirt-v2.py")


def clean(text):
    """A build script's own output, with everything not reproducible gone."""
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if _PROGRESS.search(line):
            continue
        line = line.rstrip()
        if _BANNER.match(line.strip()):
            continue
        if paths.WORKSPACE in line:
            line = line.replace(paths.WORKSPACE + os.sep, "")
            line = line.replace(paths.WORKSPACE + "/", "")
            line = line.replace("\\", "/")
        out.append(_BYTES.sub("", line))
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out) + "\n"


def _digest(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _module(rel):
    """The module at a path under chassis/, loaded for its values."""
    spec = importlib.util.spec_from_file_location(
        "_input_" + os.path.basename(rel)[:-3],
        os.path.join(paths.ROOT, *rel.split("/")))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def inputs(name):
    """{what it reads: hash}, for the header, so a recording can go stale.

    check-build-scripts.py reads these back. Without them a recording ages in
    silence: params.py moves, nobody has FreeCAD to hand, and the file goes on
    describing a robot that no longer exists.
    """
    # code_hash, not source_hash: a recording holds what a script PRINTS, and
    # a comment cannot change that. See the note in paths.py - hashing the raw
    # text made correcting a stale comment cost a 1.7 MB CAD rebuild, so the
    # comment stayed wrong instead.
    got = {"build/" + name: paths.code_hash(os.path.join(paths.BUILD, name))}
    for rel in DEPENDS[name].get("values", ()):
        got[rel] = paths.value_hash(_module(rel))
    for rel in DEPENDS[name].get("code", ()):
        folder = os.path.join(paths.ROOT, *rel.rstrip("/").split("/"))
        if rel.endswith("/"):
            for py in sorted(f for f in os.listdir(folder) if f.endswith(".py")):
                got[rel + py] = paths.code_hash(os.path.join(folder, py))
        else:
            got[rel] = paths.code_hash(folder)
    if name == "measure-vendor.py":
        # Its output IS the supplier geometry. Name and size catches a file
        # replaced by a new revision, which is the case that matters here.
        # The README is skipped, as measure-vendor.py skips it.
        seen = sorted((os.path.basename(p), os.path.getsize(p))
                      for p in glob.glob(os.path.join(paths.VENDOR, "*"))
                      if not p.lower().endswith(".md"))
        got["parts/vendor"] = _digest(repr(seen))
    return got


def header(name, got=None):
    """The recording's first two lines; got is inputs() taken before the run."""
    got = inputs(name) if got is None else got
    return ("# build/%s recorded %s by checks/record-build.py\n"
            "# inputs %s\n"
            % (name, datetime.date.today().isoformat(),
               " ".join("%s=%s" % kv for kv in sorted(got.items()))))


def body(text):
    """A recording without its header.

    The header carries hexadecimal hashes and a date, and every one of those
    is a run of digits. Read as figures they would pollute the very pool this
    exists to keep exact.
    """
    return "\n".join(line for line in text.splitlines()
                     if not line.startswith("#"))


def record_path(name):
    return os.path.join(paths.RECORDED_BUILD, name[:-3] + ".txt")


def run(name):
    """Run one build script with the interpreter it actually needs."""
    path = os.path.join(paths.BUILD, name)
    if builds.needs_freecad(path):
        if not os.path.exists(paths.FREECADCMD):
            return None, ("freecadcmd is not at %s - set ORBIBOT_FREECADCMD"
                          % paths.FREECADCMD)
        argv = [paths.FREECADCMD, path]
    else:
        argv = [sys.executable, path]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run(argv, capture_output=True, text=True,
                          encoding="utf-8", errors="replace",
                          cwd=paths.ROOT, env=env)
    why = failure(done.returncode, done.stdout, done.stderr)
    if why:
        return None, why
    return clean(done.stdout + done.stderr), None


def failure(code, stdout, stderr):
    """Why a finished run failed, or None: a non-zero exit, or the exception
    freecadcmd reports while exiting 0."""
    if code != 0:
        return "exit %d: %s" % (code, (stderr or "").strip()[-110:])
    raised = _FAILED.search("%s\n%s" % (stdout or "", stderr or ""))
    if raised:
        return "raised: %s" % raised.group(0).strip()[-110:]
    return None


def reads_live(name):
    """Does a build read the live params.py, not a frozen layout's copy?"""
    return "params.py" in DEPENDS[name].get("values", ())


def documents():
    """Every active document. Archived prose is not a current claim."""
    found = [p.replace("\\", "/") for p in
             glob.glob(os.path.join(paths.WORKSPACE, "**", "*.md"),
                       recursive=True)]
    return sorted(p for p in found if not any(
        part in p for part in ("/archive/", "/assets/", "/.claude/",
                               "/node_modules/", "/output/"))
                  and os.path.basename(p) != "brief.md")


def quoted_in(value, docs, source=None, cache=None, before=""):
    """Live claims, excluding identifiers and verified other authorities.

    The study guards own a study's figures; a value still printed by that
    authority is not a stale build citation. Explicit build citations take
    precedence. Unattributed prose stays in scope. ADRs preserve history, as
    they do in check-cited-figures.py.
    """
    cache = {} if cache is None else cache
    units = {u for v, u, _ in drift.figs.figures(before) if v == value}
    out = []
    for path in docs:
        rel = os.path.relpath(path, paths.WORKSPACE).replace("\\", "/")
        if (rel.startswith("docs/adr/") or rel == "chassis/design-plan.md"
                or os.path.basename(path) in drift.figs.HISTORICAL):
            continue
        text = io.open(path, encoding="utf-8", errors="replace").read()
        page = cites.items(text)
        for index, item in enumerate(page):
            clause = OTHER_CLAIMS.get((rel, value))
            if clause:
                clauses = (clause,) if isinstance(clause, str) else clause
                for phrase in clauses:
                    if phrase in claim_text(item):
                        item = claim_text(item).replace(phrase, "")
            # _lines_with accepts embedded digits; CiA301 is not a CG.
            normal = drift.figs._normalise(item)
            tokens = re.findall(
                r"(?<![\w.])[XYZM]?(\d+(?:\.\d+)?)(?!\d|\.\d)",
                normal)
            if not any(abs(float(t) - value) < 1e-6 for t in tokens):
                continue
            item_units = {u for v, u, _ in drift.figs.figures(item)
                          if v == value}
            # A mass cannot be a tip angle; an ampere cannot be a percent.
            # Untyped table cells remain in scope, rather than guessed.
            if units and item_units and units.isdisjoint(item_units):
                continue
            money = re.findall(r"\$\s*(\d+(?:\.\d+)?)", item)
            if value == int(value) and "$" not in before:
                if (sum(float(t) == value for t in money)
                        == sum(float(t) == value for t in tokens)):
                    continue
            authority, _ = cites.subject(page, index, cites.cited(item))
            # Local links inside studies/ use just a basename. Resolve
            # those too, and retain every explicit authority in an item.
            authorities = set()
            if authority:
                authorities.add(authority)
            for target in re.findall(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)",
                                     item):
                linked = os.path.normpath(os.path.join(
                    os.path.dirname(path), target))
                for kind, folder in (("studies", paths.STUDIES),
                                     ("build", paths.BUILD),
                                     ("sim", paths.SIM)):
                    name = os.path.basename(linked)[:-3]
                    if os.path.dirname(linked) == folder and (
                            kind != "sim" or name in cites.sim.DOCS):
                        authorities.add((kind, name))
            if authority is None and rel.startswith("chassis/studies/"):
                name = os.path.splitext(os.path.basename(path))[0]
                if os.path.exists(paths.study(name + ".py")):
                    authorities.add(("studies", name))
            # v3's sim documents are the sim recordings' own.
            name = os.path.splitext(os.path.basename(path))[0]
            if rel.startswith("chassis/sim/") and name in cites.sim.DOCS:
                authorities.add(("sim", name))
            verified_elsewhere = False
            if source not in authorities:
                for authority in authorities:
                    output, code = cites.output(authority, cache)
                    if code == 0 and value in drift._distinctive(output):
                        verified_elsewhere = True
                        break
            if verified_elsewhere:
                continue
            # Every quote, not the first: a --force judged on one line must
            # not wave through another in the same document.
            lines = drift._lines_with(item, value)
            if lines:
                out.append((rel, lines[0]))
    return out


def selected(argv):
    """The build scripts a run takes: the ones named, else all but the
    frozen ones and the ones run on demand."""
    return ([a for a in argv if not a.startswith("--")]
            or [n for n in builds.scripts()
                if n not in FROZEN + ON_DEMAND])


def main(argv):
    record = "--record" in argv
    force = "--force" in argv
    names = selected(argv)

    print("This RUNS the build scripts: cad/, parts/flat/ and out/ are")
    print("rewritten. Every other check here only reads.")
    skipped = [n for n in FROZEN if n not in names]
    if skipped:
        print("v1 and v2 are frozen, so %s run only when named."
              % ", ".join(skipped))
    slow = [n for n in ON_DEMAND if n not in names]
    if slow:
        print("%s %s, so %s only when named." % (
            " and ".join(slow),
            "take minutes" if len(slow) > 1 else "takes minutes",
            "they run" if len(slow) > 1 else "it runs"))
    print("")

    docs = documents()
    # A live layout's figures are no claim on the documents about a frozen
    # one, which quote that layout's own.
    live_docs = [p for p in docs if paths.frozen_doc(
        os.path.relpath(p, paths.WORKSPACE).replace("\\", "/")) is None]
    unresolved, missing, failed, writes = 0, 0, 0, []
    citation_cache = {}

    for name in sorted(names):
        # Stamped before the run, so an input edited while it runs is caught
        # rather than attested.
        stamp = inputs(name)
        output, fault = run(name)
        if output is None:
            print("%-22s FAILED - %s" % (name, fault))
            failed += 1
            continue
        if inputs(name) != stamp:
            print("%-22s its inputs changed while it ran - run it again"
                  % name)
            unresolved += 1
            continue

        path = record_path(name)
        if not os.path.exists(path):
            print("%-22s no recording  (%d figures)"
                  % (name, len(drift._distinctive(output))))
            missing += 1
            writes.append((name, stamp, output))
            continue

        was = body(io.open(path, encoding="utf-8").read())
        before = drift._distinctive(was)
        after = drift._distinctive(output)
        dropped = sorted(set(before) - set(after))
        gained = sorted(set(after) - set(before))

        source = ("build", name[:-3])
        claims = {v: quoted_in(v, live_docs if reads_live(name) else docs,
                               source, citation_cache, was)
                  for v in dropped}
        stale = [v for v in dropped if claims[v]]
        moved = [v for v in dropped if v not in stale]
        writes.append((name, stamp, output))

        note = ""
        if moved or gained:
            note = "  (%d moved on, %d new)" % (len(moved), len(gained))
        if not stale:
            print("%-22s ok%s" % (name, note))
            continue

        print("%-22s %d STALE%s" % (name, len(stale), note))
        unresolved += len(stale)
        for value in stale:
            print("     %s is no longer printed" % before[value])
            for line in drift._lines_with(was, value)[:1]:
                print("       was | %s" % line[:96])
            for doc, line in claims[value]:
                print("       %-20s | %s" % (doc[-20:], line[:74]))

    if failed:
        # Not a figure to judge, so --force does not pass it.
        print("\n%d build script(s) failed%s" % (
            failed, " - nothing is recorded" if record else ""))
        return 1
    if record:
        if unresolved and not force:
            print("\nrefusing to record over %d unresolved figure(s). Fix the"
                  " documents, or --force\nif the old figure is in them on "
                  "purpose - and say which in the commit." % unresolved)
            return 1
        if not os.path.isdir(paths.RECORDED_BUILD):
            os.makedirs(paths.RECORDED_BUILD)
        for name, stamp, output in writes:
            io.open(record_path(name), "w", encoding="utf-8",
                    newline="").write(header(name, stamp) + output)
        print("\nrecorded %d build output(s)" % len(writes))
        return 0

    if missing:
        print("\n%d build script(s) have no recording - run with --record"
              % missing)
    if unresolved:
        print("\n%d figure(s) to resolve" % unresolved)
    elif missing < len(names):
        # Only say it when something was actually compared. A run with no
        # recordings at all has dropped nothing, and saying so would be a
        # clean bill of health issued without looking at anything.
        print("\nevery figure the build scripts have dropped is out of the "
              "documents too")
    return 1 if unresolved or missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
