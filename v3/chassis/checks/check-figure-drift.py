"""Catch a figure at the moment it stops being true, not by how far it moved.

check-doc-figures.py is a NEAR MISS detector and that is the whole of it: a
document figure is suspect when it is a few per cent from something the script
prints. It was measured on 2026-09-18 by mutation - take a figure a document
gets right, drift it by a known amount, ask the check whether it notices:

    drift    2 %    5 %    7 %   10 %   15 %   25 %   50 %
    caught  91 %   88 %   83 %   29 %   29 %   26 %   20 %

A cliff at the tolerance, and it is the wrong way round. A figure that moved
50 % is a worse defect than one that moved 2 %, and the check is at its best on
the smallest one. That is not a setting to turn up: widening the net to 20 %
raises detection of a 15 % drift to 87 % but adds 25 flags on a clean repo of
which about two are real - a stock 40 x 40 x 5 angle read against a computed
5.46 mm, a "4 x M6 pattern" read against a 3.4x safety margin. Unbounded gives
100 flags for the same 87 %. Proximity is a weak signal at every width, and
1 real in 12 is how a check teaches people to ignore it.

THIS ONE USES A DIFFERENT SIGNAL, AND IT IS EXACT. Every stale figure found by
hand here was found the same way: a script's output changed, and the document
still said the old thing. So keep the output. A figure that WAS printed, is NOT
printed now, and is still quoted in the document is stale by definition - no
tolerance, no waiver table, no candidate pool. 19 % and 2 % are equally visible
because neither is being measured.

It complains ONCE. Recording is deliberate, so a document that keeps a
superseded figure on purpose - power-block.md's withdrawn 966 W, print-plan.md's
640 mm TowerShell row - is flagged at the transition, judged, and never flagged
again once the new output is recorded. That is the moment the judgement is worth
asking for. --record refuses to bury an unresolved figure without --force,
because a recording made without reading it is just a louder way of not reading
it.

What it does NOT do: say a figure is right. A number nobody's script ever
printed is invisible to both checks, and 15 % of the distinctive numbers in
these documents are that. The two checks are complementary and neither is a
substitute for reading the output.

    python chassis/checks/check-figure-drift.py            every study
    python chassis/checks/check-figure-drift.py deck-load  one of them
    python chassis/checks/check-figure-drift.py --record   accept today's

THE SIM'S TESTS ARE RECORDED HERE TOO, by name, since each takes minutes:

    python chassis/checks/check-figure-drift.py sim/tilt-table      run, compare
    python chassis/checks/check-figure-drift.py --record sim/tilt-table
    python chassis/checks/check-figure-drift.py --record sim/v2/tilt-table
    python chassis/checks/check-figure-drift.py --record sim         all of v3

sim/NAME is the test run bare, on v3, and sim/v2/NAME the same with --layout
v2 (checks/sim_recordings.py). A v3 recording is held as a study's is, its
dropped figures against the documents held to it. A v2 one is v2's record:
its output must not change at all, so a re-record that prints anything else
is refused without --force, and one that prints the same says so. The plain
run, with no names, runs no sim test; it holds every sim recording to the
files and the dump it was made from instead, and its body to the hash its
header carries, so a recording edited by hand fails too, and names what
moved.

Standalone: imports no CAD, builds nothing. Exits non-zero if any figure the
scripts have stopped printing is still quoted, if a study has no recording,
or if a sim recording was made from files that have changed since or was
edited after it was made.
"""

import importlib.util
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

# The sibling check owns the text normalisation - stripping bold, folding
# N-middot-m to N.m, turning 138...250 into two numbers. Importing it is
# awkward because of the hyphen in its name, and a second copy of that
# function drifting from the first is exactly the disease both scripts exist
# to catch, so the awkward import wins.
def _sibling(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), os.path.join(paths.CHECKS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


figs = _sibling("check-doc-figures")
# And the sim's recordings, and what each was made from, have one home.
sim = _sibling("sim_recordings")

# A bare single-digit integer in program output is a count, an index or a
# section number, and its coming and going says nothing. The same bar the
# sibling check uses for untagged figures, and for the same reason.
def _distinctive(text):
    """Every number in a block of text worth holding anyone to."""
    found = {}
    for written in figs._BARE.findall(figs._normalise(text)):
        value = float(written)
        if value >= 10 or value != int(value):
            found.setdefault(round(value, 6), written)
    return found


def _lines_with(text, value):
    """The lines of a document or an output that carry this figure, a
    number in a name aside (figs.quoted_numbers)."""
    hits = []
    for line in figs._normalise(text).splitlines():
        if any(abs(v - value) < 1e-6 for v in figs.quoted_numbers(line)):
            hits.append(line.strip().encode('ascii', 'replace').decode())
    return hits


def _record_path(script):
    return os.path.join(paths.RECORDED,
                        os.path.basename(script)[:-3] + ".txt")


def compare(script, doc_path):
    """(stale, moved, gained, output, exit code) for one study.

    stale  - printed before, not printed now, still quoted in the document
    moved  - printed before, not printed now, not quoted anywhere
    gained - printed now and not before

    stale is None when there is nothing to compare against: the script failed,
    or it has never been recorded. The exit code tells those two apart, and
    the script is run once either way.
    """
    output, code = figs.run(script)
    path = _record_path(script)
    if code != 0 or not os.path.exists(path):
        return None, None, None, output, code

    before = _distinctive(io.open(path, encoding='utf-8').read())
    after = _distinctive(output)
    doc = io.open(doc_path, encoding='utf-8').read()

    stale, moved = [], []
    for value in sorted(set(before) - set(after)):
        if _lines_with(doc, value):
            stale.append(value)
        else:
            moved.append(value)
    gained = sorted(set(after) - set(before))
    return stale, moved, gained, output, code


def sim_quotes(test):
    """The texts held to a test's v3 recording: each v3 sim document whose
    recordings include it, and each item of a cited document that cites one
    (check-cited-figures.py)."""
    cites = _sibling("check-cited-figures")
    held = [d for d in sim.DOCS if test in sim.doc_tests(d)]
    out = [sim.read(sim.doc_path(d))
           for d in held if os.path.exists(sim.doc_path(d))]
    for doc in cites.LIVE:
        path = os.path.join(paths.WORKSPACE, doc)
        if not os.path.exists(path):
            continue
        page = cites.items(sim.read(path))
        for index, item in enumerate(page):
            source, _ = cites.subject(page, index, cites.cited(item))
            names = [source] if source else (cites.sources(item) or [])
            if any(kind == "sim" and name in held for kind, name in names):
                out.append(item)
    return out


def compare_sim(test, layout):
    """Run one sim test and hold it to its recording, printing what it
    found: (output, what it was made from, stale figures, changed lines),
    output None if the run failed or could not be recorded, and changed
    lines None where there is no v2 record to compare."""
    label = sim.record_name(test, layout)
    output, made = sim.run(test, layout)
    if output is None:
        print("%-32s SIM RUN FAILED - %s" % (label, made))
        return None, None, [], None
    was = sim.recorded(test, layout)
    if was is None:
        print("%-32s no recording" % label)
        return output, made, [], None
    if layout != "v3":
        changed = sim.differences(was, output)
        if not changed:
            print("%-32s ok, prints exactly what it printed" % label)
        else:
            print("%-32s CHANGED - %s's record must print what it printed"
                  % (label, layout))
            for line in changed:
                print("       %s" % line[:100].encode("ascii", "replace")
                      .decode())
        return output, made, [], changed
    before, after = _distinctive(was), _distinctive(output)
    quotes = sim_quotes(test)
    stale = [v for v in sorted(set(before) - set(after))
             if any(_lines_with(text, v) for text in quotes)]
    moved = len(set(before) - set(after)) - len(stale)
    gained = len(set(after) - set(before))
    note = ("  (%d moved on, %d new)" % (moved, gained)
            if moved or gained else "")
    print("%-32s %s%s" % (label, "%d STALE" % len(stale) if stale else "ok",
                          note))
    for value in stale:
        print("     %s is no longer printed" % figs._plain(value))
        for line in _lines_with(was, value)[:1]:
            print("       was | %s" % line[:100])
        for text in quotes:
            for line in _lines_with(text, value)[:1]:
                print("       doc | %s" % line[:100])
    return output, made, stale, None


def sim_staleness():
    """Print every sim recording against what it was made from, running
    none; return how many are stale."""
    found = sim.all_faults()
    print("\nThe sim's recordings, held to the files and the dump each was "
          "made from; no test runs here:")
    if not found:
        print("  none yet - record one by name: --record sim/NAME, or "
              "sim/v2/NAME on v2")
    stale = 0
    for name, notes in found:
        print("%-32s %s" % (name, "STALE" if notes else "current"))
        for note in notes:
            print("     %s" % note)
        stale += bool(notes)
    return stale


def main(argv):
    record = "--record" in argv
    force = "--force" in argv
    names = [a for a in argv if not a.startswith("--")]
    runs, studies = [], []
    for name in names:
        got = sim.expand(name)
        if got is None:
            studies.append(name)
        else:
            runs += got
    unknown = [sim.record_name(t, l) for t, l in runs
               if not sim.known(t, l) or not os.path.exists(sim.script(t))]
    if unknown:
        print("no such sim test: %s" % ", ".join(unknown))
        return 1

    checked = figs.pairs(studies) if studies or not runs else []
    unresolved, missing, writes = 0, 0, []

    for script, doc_path in checked:
        name = os.path.basename(doc_path)
        # A document the sibling check calls a RECORD is a record here too.
        # Holding it to today's output is the one thing it exists not to be,
        # and it would ask for a judgement already made and written down.
        if name in figs.HISTORICAL:
            print("%-32s record  (not held to its script)" % name)
            continue
        stale, moved, gained, output, code = compare(script, doc_path)

        if code != 0:
            print("%-32s SCRIPT FAILED (exit %d)" % (name, code))
            unresolved += 1
            continue
        if stale is None:
            print("%-32s no recording" % name)
            missing += 1
            writes.append((script, output))
            continue

        writes.append((script, output))
        note = ""
        if moved or gained:
            note = "  (%d moved on, %d new)" % (len(moved), len(gained))
        if not stale:
            print("%-32s ok%s" % (name, note))
            continue

        print("%-32s %d STALE%s" % (name, len(stale), note))
        unresolved += len(stale)
        doc = io.open(doc_path, encoding='utf-8').read()
        recorded = io.open(_record_path(script), encoding='utf-8').read()
        for value in stale:
            print("     %s is no longer printed" % figs._plain(value))
            for line in _lines_with(recorded, value)[:1]:
                print("       was | %s" % line[:100])
            for line in _lines_with(doc, value)[:2]:
                print("       doc | %s" % line[:100])

    sim_writes, changed, sim_missing, failed = [], [], 0, 0
    for test, layout in runs:
        output, made, stale, lines = compare_sim(test, layout)
        if output is None:
            failed += 1
            continue
        sim_writes.append((test, layout, output, made))
        unresolved += len(stale)
        sim_missing += sim.recorded(test, layout) is None
        if lines:
            changed.append(sim.record_name(test, layout))

    if record:
        if (unresolved or changed) and not force:
            if unresolved:
                print("\nrefusing to record over %d unresolved figure(s). Fix "
                      "the documents, or --force if\nthe old figure is in "
                      "them on purpose - and say which in the commit."
                      % unresolved)
            if changed:
                print("\nrefusing to record over %s: v2's output changed, and "
                      "a shared sim script\nmust leave it as it was. Find "
                      "what moved it, or --force if the change is\nmeant - "
                      "and say why in the commit." % ", ".join(changed))
            return 1
        if checked:
            if not os.path.isdir(paths.RECORDED):
                os.makedirs(paths.RECORDED)
            for script, output in writes:
                io.open(_record_path(script), "w", encoding='utf-8',
                        newline='').write(output)
            print("\nrecorded %d study output(s)" % len(writes))
        for test, layout, output, made in sim_writes:
            sim.write(test, layout, output, made)
        if runs:
            print("\nrecorded %d sim output(s)" % len(sim_writes))
        if failed:
            # Not a figure to judge, so --force does not pass it.
            print("%d sim test(s) failed and are not recorded" % failed)
        return 1 if failed else 0

    stale_sim = sim_staleness() if not names else 0
    if missing:
        print("\n%d study(s) have no recording - run with --record" % missing)
    if sim_missing:
        print("\n%d sim test(s) have no recording - run with --record"
              % sim_missing)
    if stale_sim:
        print("\n%d sim recording(s) to re-record" % stale_sim)
    trouble = ["%d figure(s) to resolve" % unresolved] if unresolved else []
    if changed:
        trouble.append("%d v2 record(s) changed" % len(changed))
    if failed:
        trouble.append("%d sim test(s) failed" % failed)
    print("\n%s" % (", ".join(trouble) if trouble else
                    "every figure the scripts have dropped is out of the "
                    "documents too"))
    return 1 if trouble or missing or sim_missing or stale_sim else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
