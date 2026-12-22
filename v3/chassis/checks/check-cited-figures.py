"""Hold a cross-cutting document to the source it NAMES.

check-doc-figures.py holds each study document to its own script. Nothing held
the documents above them - the baseline, the inventory, the READMEs, the order
plan, the validation plan - and those are where a figure goes to be read. docs/current-baseline.md
was hand-audited once, on 2026-09-19, and seven figures in six places were
stale.

THREE EARLIER DESIGNS FAILED, and all three failed the same way: they pooled
every study's output together and asked whether a figure appeared anywhere in
it. A union pool cannot guard a cross-cutting document. With twenty-two
scripts printing thousands of numbers, almost everything is near something -
12.3 collided with a 12.30 mm axle slot and 44.0 with a 44.0 N.m tipping
moment, and the two real defects underneath went out with the noise.

WHAT CHANGED IS THE POOL. These documents CITE the study they are quoting, by
a markdown link, and a link narrows the pool to one script - the same move
that made the table-row path work in the sibling check. An item that links
exactly one study is held to that study and nothing else. In an item that
links several, each figure is held to the one its clause links or whose
printed line shares its words (attribute()); one neither settles is held to
the item's sources together, up to MAX_SOURCES of them, and past that to
nothing, which the output counts rather than dropping it in silence.

MEASURED BEFORE IT WAS WRITTEN, 2026-09-20. It found one defect on its first
run that nothing else here could see: current-baseline.md attributed 25.69 kg
to deck1-packing, which prints 25.68. The figure was right and the CITATION
was wrong, which is a class of error a pool can never find, because the pool
contains both studies.

HOW MUCH IT SEES IS PRINTED, NOT TYPED, because a coverage figure in a
docstring is a figure nothing checks. On the day inheritance was added it was
246 of 513 - 48 %, up from 24 % when only an item's own link counted. It is
about half the surface, not the whole of it, and this check does not close the
gap it names.

AN ADR IS HELD WHERE IT CITES A SOURCE, since 2026-10-09. They were left out
as decision records, and that made them the one place a live figure could
slip unread: a reviewer changed ADR-0034's 578 mm passage to 588 and its
notch to Z 95, and nothing looked. An ADR that records a superseded figure
on purpose links the record's own source, a frozen build or the sim, or
none; one that quotes today's says which study prints it. Its status line
speaks for today and carries no figure at all - it LINKS the study or build
document that owns one (status_figures()), since a near-miss rule cannot see
a figure that has moved far: ADR-0018's status said 4.3x for a plug at 3.7x.
A citation to a HISTORICAL STUDY is skipped - that script is not its
document's authority, so it is not a cross-document one either.

THE SIM IS HELD BY ITS RECORDINGS, as a build is, since its tests take
minutes (sim_recordings.py). A figure beside a link to v3's sim documents,
v3-in-the-sim.md or overhang.md, is held to the v3 recordings as one beside
a study's link is to its output. v3-in-the-sim.md itself is held whole and
strictly: every item to them as well as to what it cites, and every figure
one they print, since its figures are pasted from them - but one the link
beside it says is another document's. A figure the frozen record vouches for,
beside a link to one of v2's sim records or in a column or a row of that
document's tables for B or v2, is held to v2's recordings, and to nothing
while they are unrecorded: to the layout's own column and lines where its
clause, column or row names B, A or v2 (sim_recordings.layout_cells()), and
a cell's figures to one cell of it together. A column headed as a difference
is the document's own arithmetic, worked again from its row's v3 and B cells
(difference_flags()).

WHAT IT CANNOT SEE, measured 2026-10-08 by replaying a reviewer's slips, and
again 2026-10-09. A figure with no unit, beside it or after the range or list
it ends, is not read: "up to 11.88" in the inventory could become 10.99,
which the cited build also prints, and pass twice over. A coordinate, "Z
98.1", is read on its axis, and a count, "161 fasteners", against the counts
its sources and COUNTERS print (counts()); a bolt's length is not: "M6 x 20"
reads as a 6x margin, and 13 of the 23 designations in held items are named
by a build the item does not cite, so holding them to the cited source would
be noise. A figure moved onto another number its source prints passes, and
so does one moved past the near-miss band (cdf.near) unless its link stands
right after it (direct()): the plan's cliff pivot "6 mm under deck 1"
written 8, a sentence away from its citation, was not seen.

Standalone: imports no CAD, builds nothing. Exits non-zero if anything is
unwaived.
"""

import glob
import importlib.util
import io
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths


def _sibling(name):
    """check-doc-figures.py, whose reading of a figure is the one to share.

    Imported rather than copied: the unit list, the ISO-date strip, the
    near-miss rule and the rounding test are all decisions with a history, and
    a second copy of them is the disease both checks exist to treat.
    """
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), os.path.join(paths.CHECKS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cdf = _sibling("check-doc-figures")
sim = _sibling("sim_recordings")

# Documents that are meant to track the scripts, and the ADRs (documents()).
# validation-plan.md joined on 2026-09-22. It was in NO guard's list and had
# never been checked: it quoted drive-check's worst step at 8.26 N.m and the
# margin standing on it at 28 %, both a generation behind. A document that
# says what a measurement would unblock is exactly one that quotes studies.
#
# README.md, caster-supplier-query.md and vendor/README.md joined on
# 2026-10-08. The README's mass and CG line could be changed by half a
# kilogram and pass: check-shared-figures needs two parameters on a line,
# and that line carries one.
LIVE = ["docs/current-baseline.md", "components.md", "chassis/README.md",
        "order-plan.md", "docs/validation-plan.md",
        "chassis/design-plan.md", "README.md", "caster-supplier-query.md",
        "vendor/README.md"]
ADRS = "docs/adr/*.md"
# v3's sim document: each of its figures is one the v3 sim's recordings
# print (SIM_V3 below).
SIM_DOCS = ["chassis/sim/%s.md" % d for d in sim.CITED_DOCS]

# studies/ AND build/. A build script's document is held to its recording by
# check-build-scripts.py, so a figure quoted out of one is held transitively -
# but only if this check knows the link is a citation at all. Until it did,
# an item naming build-layout.md counted as naming NOTHING, inherited its
# neighbour, and the bumper's 115 mm was reported against a tray depth of 114.
# Found by this check on its own author's text, 2026-09-20.
_LINK = re.compile(r'\]\(([^)]*?(studies|build)/([a-z0-9-]+)\.md)[^)]*\)')
# AND THE SIM, since step v3.10: a link to one of v3's sim documents
# (sim_recordings.DOCS) cites the v3 recordings it is held to, as ("sim",
# its name). From inside sim/ the link is the bare file name.
_SIM_LINK = re.compile(r'\]\((?:[^)\s]*?sim/)?(%s)\.md(?:#[^)\s]*)?\)'
                       % "|".join(re.escape(d) for d in sim.DOCS))
SIM_V3 = ("sim", sim.CITED_DOCS[0])


def linked(text, start=0, end=None):
    """Every source a stretch of text links, as (kind, name)."""
    end = len(text) if end is None else end
    out = set((m.group(2), m.group(3))
              for m in _LINK.finditer(text, start, end))
    out.update(("sim", m.group(1))
               for m in _SIM_LINK.finditer(text, start, end))
    return out


# A bullet, a numbered point, a heading or a table row starts a new claim.
# These documents are written that way, and splitting on blank lines instead
# put twenty studies into four paragraphs.
_START = re.compile(r'^(\s*[-*+]\s|\s*\d+\.\s|#{1,6}\s|\|)')
_HEAD = re.compile(r'^#{1,6}\s')
_ROW = re.compile(r'^\s*\|')

# How many items after a citation still count as being about it. An item that
# links nothing inherits the last study named above it, because a section
# keeps its subject for a few bullets and then stops.
#
# MEASURED 2026-09-20, and the knee is sharp. Inheriting with no limit at all
# reaches 168 more figures but 13 flags, nine of them MIS-ATTRIBUTIONS - the
# README's own mutation-test table inherits drive-check.py and every
# percentage in it is reported against an unrelated study. At 3 the flags are
# 6 and every one is legitimate: a record the document calls a record, two
# figures written coarser than the script prints them, and a withdrawn pair.
# At 4 a seventh appears and it is a mis-attribution, a bending-stiffness
# ratio charged to caster-dropout-fixing. So 3, and it is a measurement.
#
# Inheritance is for items that link NOTHING. One that links two studies has
# its own citations, and letting it inherit a third was worth 2 extra flags,
# both wrong. Nor does an item inherit from one that links several.
INHERIT = 3

# AN ITEM THAT CITES SEVERAL SOURCES held each figure to all of them at once
# until 2026-10-09, up to this many. A pool lets a slip land on another
# source's figure: validation-plan.md's 1.2 mm of lead could become 1.3, a
# clearance the build prints, and pass. So a figure is held to the source
# attribute() finds for it, and only one it cannot place is held to the pool,
# which stays bounded here: on 2026-10-08, 36 items cited two to four sources
# and their pooled output made three flags, one stale; past four there were
# two items and four figures, too few to measure, so a pool that wide holds
# nothing.
MAX_SOURCES = 4

# A FIGURE CITED DIRECTLY IS ONE ITS SOURCE PRINTS. The near-miss rule stops
# at 8 per cent, and a reviewer moved the cliff block's "4.1 g each,
# computed ([build layout](...))" to 4.6, 12 % off, and a margin by 25 %,
# and both passed. Absence alone is noise - the inventory quotes vendor
# volts and owner's targets beside the study it cites - but the last figure
# before a link in its clause is the one the link vouches for, so that
# figure must be printed by the linked source, to the precision it prints,
# or by one of the links stacked with it, "([a](...), [b](...))". Measured
# on the documents as they stood: 160 such figures, 9 not printed, 4 of
# them stale, 2 the second link of a stack, which is why a stack counts,
# and 3 a vendor's or another study's figure standing further back than
# DIRECT_REACH characters, link targets aside: "inside its 3.75 kg: the
# cover from the vendor's drawing and STEP, the inboard end from the STEP".
#
# A wider band gated on shared words was tried first and lost: at 35 % over
# a line sharing a word with the figure's clause it made 22 flags with 1
# real, since "deck" or "foot" is on every other line.
#
# How far either side of a figure its words are read, in characters, within
# its clause; a clause ends at ; or | or a full stop. And how far off a
# printed figure may be for its line to say which source a figure is from.
CONTEXT = 80
_CLAUSE = re.compile(r'[;|%s]|\.(?=\s|$)' % chr(0x2014))
ATTRIBUTE_BAND = 0.35
# Only commas, spaces and brackets between two links of a stack.
_STACK = re.compile(r'^[\s,()]*$')
_TARGET = re.compile(r'\]\([^)]*\)')
DIRECT_REACH = 60

# A count below this is a part's own - "its two screws", "4 M4" - and moves
# with nothing the build totals, so only larger ones are held.
COUNT_MIN = 6
# The build totals the model's joints, fasteners, taps and the parts no
# joint holds, and fastener-scheme counts them again, so a count is held to
# them as well as to its item's own sources: "Eight parts are held by no
# joint" stood in an item citing three studies that print no such count.
# Not in an item citing a frozen layout's build, whose counts are its own.
COUNTERS = [("build", "build-layout-v3"), ("studies", "fastener-scheme")]

# A TABLE IS ONE CLAIM, though each row is an item. Under a caption that
# cites one source and rows that link nothing, every row is about that
# source, however long the table runs; the header and the |---| line used
# up the three on their own. Found 2026-10-08: the chassis plan's "what the
# build reports" table held its first row and none of the six below it, so a
# drive tyre's clearance could be changed and pass. A row past INHERIT
# still takes its caption's source, and only when no row between links
# anything - a table whose rows cite their own is not one claim.

# Deliberate, keyed (document, value as written, unit) -> why. Every one is a
# figure the cited study does not print and that belongs there anyway. A
# count's unit is its noun, "fastener".
WAIVED = {
    ('components.md', 16.0, 'mm'):
        "params.FORK_BORE_D, the tilt bore the fork was drawn with - a "
        "plausible hole, not a fit, because no bearing is selected. It "
        "is a PARAMETER, not tilt-yoke.py output, and the 15.5 it "
        "collides with is that study's head-CG offset.",
    ('components.md', 15.0, 'Ah'):
        "the 32140 listing's NOMINAL capacity, quoted in a clause whose "
        "whole point is that it DISAGREES with the 15.5 Ah this row and "
        "battery-packing.py both carry. The listing also gives a 14.5 Ah "
        "minimum. Deliberately unreconciled: a retailer listing is weaker "
        "evidence than whatever 15.5 came from, and choosing between them "
        "is the owner's. Delete this waiver when one of them wins.",
    ('components.md', 4.5, 'mm'):
        "the sleeves' bore, the M4 clearance hole in params.ISO_METRIC, "
        "which d435-bracket.py does not print. The 4.8 it meets is the "
        "bracket bolts' thread in the top plug's spigot.",
    ('docs/current-baseline.md', 800.0, 'mm'):
        "the owner's turning target, which ADR-0030 set aside for the "
        "rear-drive layout: a requirement, not a figure any source "
        "computes. The 856.5 it meets is the column's free length above "
        "the base plug's cross bolts, in the build's recording.",
    # --- met once a value printed with another unit stopped vouching for
    # one, 2026-10-09, and the column header's unit was read
    ('docs/current-baseline.md', 2.0, 'mm'):
        "the column tube's 2 mm wall, its stock size, which "
        "column-stiffness.py does not print. The 1.89 it meets is the "
        "head's sway at 1600 mm, a cell under its table's 'sway mm'.",
    ('order-plan.md', 30.0, 'V'):
        "the 19 V buck's input window, 20 to 30 V, a requirement for the "
        "part to buy that no source computes. The 29.2 it meets is the "
        "driver's overvoltage trip in regen.py.",
    ('chassis/design-plan.md', 21.0, 'mm'):
        "how far the PC's top rose at v2's step 3.7, which v2's build does "
        "not print. The 22 it meets is a mast bolt's grip through deck 1 "
        "and the spine.",
}


def plain(text):
    """Document prose safe for a cp1252 console.

    These documents are full of emoji and en dashes and this prints their
    lines verbatim. A Windows console raises UnicodeEncodeError on the first
    one, which turns a report into a traceback - and the report is the whole
    point of printing the line.
    """
    return text.encode("ascii", "replace").decode()


def documents():
    """LIVE, v3's sim document if it exists, then every ADR, by path from
    the workspace."""
    adrs = sorted(os.path.relpath(p, paths.WORKSPACE).replace("\\", "/")
                  for p in glob.glob(os.path.join(paths.WORKSPACE, ADRS)))
    written = [d for d in SIM_DOCS
               if os.path.exists(os.path.join(paths.WORKSPACE, d))]
    return LIVE + written + adrs


def items(text):
    """Each bullet, heading or table row, with the lines that continue it."""
    return [item for _first, item in numbered_items(text)]


def numbered_items(text):
    """items(), each with the number of its first line."""
    out, cur, first = [], [], 0
    for number, line in enumerate(text.splitlines(), 1):
        if _START.match(line) or not line.strip():
            if cur:
                out.append((first, "\n".join(cur)))
            cur, first = ([line], number) if line.strip() else ([], 0)
        elif cur:
            cur.append(line)
        else:
            cur, first = [line], number
    if cur:
        out.append((first, "\n".join(cur)))
    return [(f, b) for f, b in out if b.strip()]


# AN ADR IS HELD WHILE IT IS BEING WRITTEN. Its Context and Why record the
# figures a decision was taken on, and held to today's output they are
# noise: on the ADRs as they stood, 45 flags, every one a record - v1's CG
# "from 282 to 280 mm", v2's sim stops. What is new in one, or changed since
# the last commit - a new ADR, or an amendment for today's model - is what
# speaks for today, and where a reviewer's slips went. So an ADR's items
# are held where they touch a line git reports as added or changed.
def changed_lines(doc):
    """The line numbers of a document added or changed since HEAD: every
    line if git does not track it, none if git cannot say."""
    path = os.path.join(paths.WORKSPACE, doc)
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", doc],
                             capture_output=True, cwd=paths.WORKSPACE)
    if tracked.returncode != 0:
        known = subprocess.run(["git", "rev-parse", "--git-dir"],
                               capture_output=True, cwd=paths.WORKSPACE)
        if known.returncode != 0:
            return set()
        return set(range(1, 1 + io.open(path, encoding="utf-8").read()
                         .count("\n") + 1))
    diff = subprocess.run(["git", "diff", "-U0", "HEAD", "--", doc],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=paths.WORKSPACE)
    out = set()
    for m in re.finditer(r'^@@ -\S+ \+(\d+)(?:,(\d+))? @@', diff.stdout,
                         re.M):
        start, length = int(m.group(1)), int(m.group(2) or 1)
        out.update(range(start, start + length))
    return out


def subject(items_, index, own):
    """The study this item is held to: its own citation, or an inherited one.

    Returns (name, inherited). Walks back at most INHERIT items, stopping at a
    heading, which resets the subject, and at any item that links something;
    a table row past that takes its table's caption (see the note above).
    """
    if own:
        return own, False
    if linked(items_[index]):
        return None, False                # it cites, just not one live study
    for back in range(1, INHERIT + 1):
        j = index - back
        if j < 0:
            return None, False
        if _HEAD.match(items_[j].strip()) or not items_[j].strip():
            return None, False
        name = cited(items_[j])
        if name:
            return name, True
        if linked(items_[j]):
            return None, False
    name = caption(items_, index)
    return name, name is not None


def caption(items_, index):
    """The one source a table row's caption cites, or None.

    The caption is the item just above the table's first row. None when this
    item is not a row, when any row above it in the table links anything, or
    when the caption is a heading, which resets the subject.
    """
    if not _ROW.match(items_[index]):
        return None
    j = index - 1
    while j >= 0 and _ROW.match(items_[j]):
        if linked(items_[j]):
            return None
        j -= 1
    if j < 0 or _HEAD.match(items_[j].strip()):
        return None
    return cited(items_[j])


def cited(item):
    """The one source this item names, as (kind, name), or None.

    None when it names nothing, or several, or something with no script
    behind it. A HISTORICAL study is None too: that script is not its own
    document's authority, so it is not a cross-document one either.
    """
    names = linked(item)
    if len(names) != 1:
        return None
    source = names.pop()
    return source if _live(source) else None


def sources(item):
    """Every source this item names, sorted, or None.

    None when it names nothing, or when any one of them has nothing behind
    it to hold a figure to: held to the rest, that one's figures would be
    read against sources that never computed them.
    """
    names = sorted(linked(item))
    return names if names and all(_live(n) for n in names) else None


def _live(source):
    """Whether a source has a script, or a recording, that can hold a figure.
    A v3 sim document always has: one whose recordings are missing is a
    source that fails (output()), since a figure that cites it must be held."""
    kind, name = source
    if kind == "sim":
        return True
    if kind == "build":
        return os.path.exists(os.path.join(paths.RECORDED_BUILD,
                                           name + ".txt"))
    if name + ".md" in cdf.HISTORICAL:
        return False
    return os.path.exists(paths.study(name + ".py"))


def output(source, cache):
    """The cited source's output: a study run, or a build script's recording.

    A build script needs FreeCAD, so its RECORDING is the authority here -
    the same choice check-build-scripts.py makes, and for the same reason.
    recording_faults() there already says when a recording has aged, so the
    two guards in series hold the document to the model.

    The sim's tests take minutes, so they are held by their recordings too:
    a v3 sim document's, as ("sim", name), or for a failed source why it
    has none; and one of v2's sim records', as (RECORD, name), the figures
    a document quotes from it. check-figure-drift.py says when one has aged.
    """
    if source in cache:
        return cache[source]
    kind, name = source
    if kind == "sim":
        text, why = sim.doc_output(name)
        cache[source] = (text, 0) if why is None else (why, 1)
    elif kind == RECORD:
        text = sim.record_output(name)
        cache[source] = (text, 0) if text is not None else ("", 1)
    elif kind == "build":
        rec = os.path.join(paths.RECORDED_BUILD, name + ".txt")
        # Not recorded yet: nothing to hold a figure to, like a failed run.
        if not os.path.exists(rec):
            cache[source] = ("", 1)
            return cache[source]
        raw = io.open(rec, encoding="utf-8").read()
        cache[source] = (recorder().body(raw), 0)
    else:
        cache[source] = cdf.run(paths.study(name + ".py"))
    return cache[source]


def recorder():
    """record-build.py, for body() - it strips the recording's own header."""
    spec = importlib.util.spec_from_file_location(
        "record_build", os.path.join(paths.CHECKS, "record-build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _label(source):
    """A source as a report names it: a study or a build by its name, the
    sim by its recordings' folder."""
    kind, name = source
    if kind == "sim":
        return "sim (%s)" % name
    if kind == RECORD:
        test, _, layout = name.partition(":")
        return (RECORD if test == "*" else "%s/%s" % (RECORD, test)) + (
            " (%s)" % layout if layout else "")
    return name


# A length in mm printed on an axis vouches for the same length in a
# document, "CG X -36.5 mm"; a coordinate is vouched for on its axis only,
# since a Y 86 is not the 86 mm a motor's CG stands at.
_KIN = {'mm': ('mm', 'X', 'Y', 'Z')}


class Printed(object):
    """What one source, or an item's sources together, print: every figure
    with the words of its line, the bare numbers, and the counts."""

    def __init__(self, sources, text):
        self.sources = sources
        self.name = "+".join(_label(s) for s in sources)
        self.text = text
        self.lines = cdf.printed_lines(text)
        self.by_unit = {}
        for value, unit, places, _words in self.lines:
            self.by_unit.setdefault(unit, {}).setdefault(value, places)
        self.bare = cdf.bare_figures(text)
        self.untagged = cdf.untagged_figures(text)
        self.counts = {}
        for _at, n, noun in cdf.counts(text):
            self.counts.setdefault(noun, set()).add(n)

    def prints(self, value, unit, places):
        """Whether this prints the figure: with its unit or, for a length
        in mm, on an axis; with none; or to more decimals than the document
        writes it. An x vouches for anything and anything for an x, since
        "240.0 x 190.0" reads as one."""
        same = self.by_unit.get(unit, {})
        return (value in self.untagged
                or (unit == 'x' and value in self.bare)
                or any(value in self.by_unit.get(u, {})
                       for u in _KIN.get(unit, (unit,)) + ('x',))
                or any(cdf._same_figure(value, places, p, pl)
                       for p, pl in same.items()))

    def miss(self, value, unit, places):
        """The printed figure a document's figure is a near miss of, or None."""
        if self.prints(value, unit, places):
            return None
        close = cdf.near(value, places, unit, self.by_unit.get(unit, {}))
        return min(close, key=lambda p: abs(value - p)) if close else None

    def unprinted(self, value, unit, places):
        """Whether a figure is printed nowhere here with its unit, or with
        none, to the precision this prints it - for a figure its link
        vouches for. "5.2 %" does not vouch for a block's 5.2 g."""
        return not (cdf.is_printed(value, places, self.by_unit.get(unit, {}),
                                   finer=False)
                    or cdf.is_printed(value, places, self.untagged,
                                      finer=False))

    def holds(self, value, unit, places):
        """unprinted()'s opposite, for a strictly held figure: printed with
        its unit or a kin of it, to the precision it is written, or with no
        unit - but not by a recording that prints the number only with
        another. "20 mm" written "20 kg" passed on a bare 20 a table printed
        elsewhere. Each recording of several in parts answers for itself:
        accel-brake's bare 3.56, a stop in m/s2, is not undone by overhang's
        3.56 s."""
        kin = set(_KIN.get(unit, (unit,))) | {unit, 'x'}
        if unit in _KIN['mm']:
            kin |= set(_KIN['mm'])
        if any(cdf.is_printed(value, places, self.by_unit.get(u, {}),
                              finer=False) for u in kin):
            return True
        return any(part.untagged_only(value, places, kin)
                   for part in getattr(self, "parts", None) or [self])

    def untagged_only(self, value, places, kin):
        """Whether this prints a number with no unit, and with none but
        the units in kin."""
        other = any(cdf.is_printed(value, places, figures, finer=False)
                    for u, figures in self.by_unit.items() if u not in kin)
        return not other and cdf.is_printed(value, places, self.untagged,
                                            finer=False)

    def nearest(self, value, unit):
        """The printed figure of its unit nearest a figure, or None."""
        same = [p for p in self.by_unit.get(unit, {}) if p]
        return min(same, key=lambda p: abs(value - p)) if same else None

    def score(self, value, unit, places, words):
        """How strongly a figure reads as this source's, to compare: the
        words its likeliest printed line shares with the figure's own, one
        more if this prints the figure itself, and then how close that
        line's figure is, nearer first."""
        best = (0, -1.0)
        for v, u, _p, line in self.lines:
            if u == unit and v and abs(value - v) / abs(v) <= ATTRIBUTE_BAND:
                best = max(best, (len(words & line), -abs(value - v) / abs(v)))
        return (best[0] + (1 if self.prints(value, unit, places) else 0),
                best[1])


def clause(text, at):
    """(start, end) of the clause around position `at`."""
    start = max([m.end() for m in _CLAUSE.finditer(text, 0, at)] or [0])
    after = _CLAUSE.search(text, at)
    return start, after.start() if after else len(text)


def context(text, at):
    """The words around position `at`, within its clause, link targets
    aside: an ADR's file name is a sentence of words that are not its."""
    start, end = clause(text, at)
    before = _TARGET.sub("]", text[start:at])[-CONTEXT:]
    after = _TARGET.sub("]", text[at:end])[:CONTEXT]
    return cdf._words(before + after)


# Any markdown link, and what a figure it vouches for is held to. One quoted
# from v2's sim records - "The tyres alone stop v2 at 3.21 m/s2 ([rear
# drive](...sim/rear-drive.md))", beside a study that prints 3.00 - is the
# record's, (RECORD, its name), held to v2's recording of that test once it
# is recorded and to nothing before; one beside any other frozen document
# that is no source is ELSEWHERE, held to nothing. A link to any other
# document, an ADR, is OTHER: its figure is that document's, which only the
# strict rule for v3's sim document (held()) has to know.
_ANY_LINK = re.compile(r'\[[^\]]*\]\(([^)\s]+)\)')
ELSEWHERE = ("frozen", "")
RECORD = "sim/v2"
OTHER = ("other", "")


def _vouches(target):
    """The source a link's target is: a study's, a build's or the v3 sim's;
    (RECORD, name) for one of v2's sim records; ELSEWHERE for another frozen
    document that is no source; OTHER for any other document; or None."""
    m = _LINK.search("](%s)" % target)
    if m:
        return (m.group(2), m.group(3))
    m = _SIM_LINK.search("](%s)" % target)
    if m:
        return ("sim", m.group(1))
    path = target.split("#")[0]
    tail = "/" + "/".join(path.split("/")[-2:])
    for docs in paths.FROZEN_DOCS.values():
        for doc in docs:
            if doc.endswith(tail):
                return ((RECORD, doc[len("chassis/sim/"):-3])
                        if doc.startswith("chassis/sim/") else ELSEWHERE)
    return OTHER if path.endswith(".md") else None


def _record(source):
    """Whether a link's source is a frozen record's, not a live source."""
    return source == ELSEWHERE or source[0] == RECORD


def direct(text, found):
    """{figure's start: what its link vouches for} - the last figure before
    a link, or a stack of them, in its clause and within DIRECT_REACH: the
    sources the stack names, or the records alone. found is figures_at(text).
    """
    out, links = {}, list(_ANY_LINK.finditer(text))
    for i, m in enumerate(links):
        if i and _STACK.match(text[links[i - 1].end():m.start()]):
            continue                      # inside a stack, counted with it
        j = i
        while j + 1 < len(links) and _STACK.match(
                text[links[j].end():links[j + 1].start()]):
            j += 1
        vouch = set(v for v in (_vouches(l.group(1)) for l in links[i:j + 1])
                    if v)
        start, _end = clause(text, m.start())
        before = [at for at, _v, _u, _p in found if start <= at < m.start()]
        if not vouch or not before:
            continue
        last = max(before)
        if len(_TARGET.sub("]", text[last:m.start()])) <= DIRECT_REACH:
            # A source the stack names first, else a record, else OTHER.
            live = set(v for v in vouch if not _record(v) and v != OTHER)
            kept = set(v for v in vouch if _record(v))
            out.setdefault(last, set()).update(live or kept or vouch)
    return out


# A TABLE IN v3's SIM DOCUMENT sets v3 beside the frozen record, a column
# or a row each, and its header or the row's label says whose figures they
# are. One that links one of v2's sim records, or names B, layout A or v2,
# and not v3, quotes the record: its cells are held to that record's
# recording, as a figure beside a link to it is - B's and A's to their own
# columns of rear-drive's, the one test that runs them, and v2's to its own
# in every one of v2's. Held to the whole recording, 11 of 11 of a
# reviewer's swaps of a B figure for A's or v2's passed. A column headed as
# a difference is the document's arithmetic on the others in its row, which
# no run prints, and is worked again from them (difference_flags()).
_RECORD_COLUMN = re.compile(r'(?<![\w-])(B)(?![\w-])|\blayout (A)\b'
                            r'|(?<![\w-])(v2)(?![\w-])')
_LIVE_COLUMN = re.compile(r'(?<![\w-])v3(?![\w-])')
_DIFFERENCE_COLUMN = re.compile(r'\bdiffer|\bchange|\bagainst\b|\bvs\b', re.I)
# The test whose v2 recording prints the layouts only it runs, and the
# layout's column: sim_recordings.record_cells() takes "test:layout".
_RECORD_OF = {"B": "rear-drive", "A": "rear-drive", "v2": "*"}


def _of_layout(source, layout):
    """A record's source narrowed to one layout's column, (RECORD,
    "name:layout"); any other source as it is."""
    if layout is None or source[0] != RECORD or ":" in source[1]:
        return source
    return (RECORD, "%s:%s" % (source[1], layout))


def _named_layout(words):
    """The layout a stretch of text names last, B, A or v2, or None - and
    None where v3 is named after it."""
    named = list(_RECORD_COLUMN.finditer(words))
    if not named:
        return None
    live = [m.start() for m in _LIVE_COLUMN.finditer(words)]
    if live and max(live) > named[-1].start():
        return None
    return next(g for g in named[-1].groups() if g)


def _cells(text):
    """(start, end) of each cell of a table row, its label first: the
    positions of the bars either side of it."""
    bars = [m.start() for m in re.finditer(r'\|', text)]
    return list(zip(bars, bars[1:]))


def _quotes(cell):
    """What a header cell, or a row's label, says its figures are, as
    written: the record (RECORD, name) whose figures they are, "difference"
    for the document's own arithmetic, or None for the sim's."""
    words = _TARGET.sub("]", cell)
    links = [v for v in (_vouches(m.group(1)) or OTHER
                         for m in _ANY_LINK.finditer(cell)) if v[0] == RECORD]
    named = _RECORD_COLUMN.search(words)
    if _DIFFERENCE_COLUMN.search(words):
        return "difference"
    if _LIVE_COLUMN.search(words) or not (links or named):
        return None
    layout = next(g for g in named.groups() if g) if named else None
    return _of_layout(links[0] if links else (RECORD, _RECORD_OF[layout]),
                      layout)


def columns(header):
    """What each column of a table quotes, by its header row: _quotes() of
    each cell."""
    text = cdf._normalise(header)
    return [_quotes(text[start + 1:end]) for start, end in _cells(text)]


def _cell_quotes(text, header):
    """For each cell of a normalised table row, (start, end, what it
    quotes): its column's, else what the row's label says - a row for B, in
    a table of layouts by row."""
    kinds, cells = columns(header), _cells(text)
    row = _quotes(text[cells[0][0] + 1:cells[0][1]]) if cells else None
    return [(a, b, (kinds[i] if i < len(kinds) and kinds[i] else None)
             or (row if i else None)) for i, (a, b) in enumerate(cells)]


def attribute(text, at, value, unit, places, pool):
    """The one Printed of an item's several that a figure at `at` is held
    to, or None.

    The source its own clause links, if it links one; else the one whose
    printed line, carrying a figure of its unit near it, shares the most of
    its words, a source that prints the figure itself counting one more and
    the nearer figure settling a tie - and only if it shares something.
    """
    start, end = clause(text, at)
    here = linked(text, start, end)
    named = [p for p in pool if p.sources[0] in here]
    if len(here) == 1 and len(named) == 1:
        return named[0]
    words = context(text, at)
    scores = [p.score(value, unit, places, words) for p in pool]
    best = max(scores)
    if best[0] and scores.count(best) == 1:
        return pool[scores.index(best)]
    return None


def count_source(text, at, noun, sources):
    """(name, the counts of its noun) a count at `at` is held to: those of
    the source its clause links, if that one counts its noun, else of every
    source given that does; or None."""
    start, end = clause(text, at)
    here = linked(text, start, end)
    counting = [p for p in sources if noun in p.counts]
    named = [p for p in counting if p.sources[0] in here]
    if len(named) == 1:
        counting = named
    if not counting:
        return None
    return ("+".join(p.name for p in counting),
            set(n for p in counting for n in p.counts[noun]))


def held(item, pool, counters=(), records=False, record_of=None, header=None,
         strict=False):
    """(flags, held, wide) for one item and its sources' Printed.

    flags are (source name, value, unit, what it prints) for each figure or
    count that looks stale; held counts the figures held to anything; wide
    the figures in an item citing more than MAX_SOURCES that nothing placed.
    A count is held to the item's sources and to counters, the Printed of
    COUNTERS, together. With records, a line quoting history on purpose,
    cdf.RECORD, is not held: "the room was reserved 55 deg" in an ADR.

    record_of gives the Printed of one of v2's sim records, (RECORD, name),
    or of all of them, (RECORD, "*"), or None while it is unrecorded: a
    figure its link says is the record's, or its column under header or its
    row's label (_cell_quotes()), is held to that - to one layout's column
    and lines, (RECORD, "name:layout"), where its column, its row or the
    words of its clause before it name the layout, and a cell's figures to
    one cell of that column together (_apart()). strict holds every other
    figure as the one beside a link is, printed by the pool to the
    precision it is written and with its own unit (Printed.holds()), unless
    the link beside it is another document's: for v3's sim document, whose
    figures are pasted from its recordings. A count there is one the pool
    prints, where the pool counts its noun at all. A column under header
    headed as a difference is worked again from its row
    (difference_flags()).
    """
    text = cdf._normalise(item)
    union = pool[0] if len(pool) == 1 else None
    if 1 < len(pool) <= MAX_SOURCES:
        union = Printed([s for p in pool for s in p.sources],
                        "\n".join(p.text for p in pool))
    by_source = dict((p.sources[0], p) for p in pool)
    found = [f for f in cdf.figures_at(text)
             if not (records and _on_record(text, f[0]))]
    vouched = direct(text, found)
    quoted = _cell_quotes(text, header) if header else []
    flags, n_held, wide, flagged, together = [], 0, 0, set(), {}
    for at, value, unit, places in found:
        cell, column = next((((a, b), q) for a, b, q in quoted if a < at < b),
                            (None, None))
        if column == "difference":
            continue
        vouch = vouched.get(at, set())
        if column is not None and not vouch:
            vouch = {column}
        if vouch and all(_record(v) for v in vouch):
            if column is None:
                start = clause(text, at)[0]
                layout = _named_layout(_TARGET.sub("]", text[start:at]))
            else:
                layout = column[1].partition(":")[2] or None
            vouch = set(_of_layout(v, layout) for v in vouch)
            got = [p for p in (record_of(v) if record_of else None
                               for v in sorted(vouch) if v != ELSEWHERE) if p]
            if not got:
                continue                  # the record's figure, unrecorded
            n_held += 1
            if column is not None:
                together.setdefault(cell, []).append(
                    (value, unit, places, got[0]))
            if value not in flagged and all(
                    _missing(p, value, unit, places, strict) for p in got):
                flagged.add(value)
                printed = (got[0].miss(value, unit, places)
                           or got[0].nearest(value, unit))
                flags.append((got[0].name, value, unit, "nothing like it"
                              if printed is None else printed))
            continue
        if strict and vouch == {OTHER}:
            continue                      # the linked document's figure
        stack = [by_source[s] for s in sorted(vouch) if s in by_source]
        one = (pool[0] if len(pool) == 1
               else attribute(text, at, value, unit, places, pool))
        if one is None and union is None and not stack:
            wide += 1
            continue
        n_held += 1
        if value in flagged:
            continue                      # "Z 98.1 mm" is one figure
        printed, by = None, one or union
        if stack and all(_missing(p, value, unit, places, strict)
                         for p in stack):
            by = stack[0]
            printed = by.miss(value, unit, places) or by.nearest(value, unit)
            printed = "nothing like it" if printed is None else printed
        elif by is not None:
            printed = by.miss(value, unit, places)
            if (printed is None and strict and not stack and all(
                    _missing(p, value, unit, places, True) for p in pool)):
                printed = by.nearest(value, unit) or "nothing like it"
        if printed is not None:
            flagged.add(value)
            flags.append((by.name, value, unit, printed))
    for figs in together.values():
        flags += _apart(figs, flagged, strict)
    if header:
        flags += difference_flags(text, header)
    others = [p for p in counters if p.sources[0] not in by_source]
    for at, n, noun in cdf.counts(text):
        if records and _on_record(text, at):
            continue
        held_to = (count_source(text, at, noun, pool + others)
                   if n >= COUNT_MIN else None)
        if held_to and strict and n not in held_to[1]:
            printed = min(held_to[1], key=lambda c: abs(n - c))
        else:
            printed = count_miss(n, held_to[1]) if held_to else None
        if printed is not None:
            flags.append((held_to[0], float(n), noun, printed))
    return flags, n_held, wide


def _apart(figs, flagged, strict):
    """Flags for a record's cell whose figures no one cell of its layout
    prints together: B's capped crossing, "+10/-12 deg, 10.5 N.m", written
    with its uncapped fall, "-6 deg", passed figure by figure. figs is
    [(value, unit, places, the layout's Printed)]; flagged is updated."""
    cells = getattr(figs[0][3], "cells", None)
    if len(figs) < 2 or not cells:
        return []

    def kept(cell):
        return [not _missing(cell, v, u, p, strict) for v, u, p, _s in figs]
    best = max(cells, key=lambda cell: sum(kept(cell)))
    out = []
    for (value, unit, _p, source), ok in zip(figs, kept(best)):
        if not ok and value not in flagged:
            flagged.add(value)
            out.append((source.name, value, unit,
                        "it, but in no one cell with the rest"))
    return out


# A DIFFERENCE IS WORKED AGAIN FROM ITS ROW. A column headed as a difference
# sets v3 against the record: (v3 - B) / B as a per cent, v3 - B in the
# row's unit, or "none" for one that rounds to nothing; no run prints it,
# and a reviewer's +3.6 % written +9.6 %, and a "none" written +40 %, passed
# while it was not held. Each part of such a cell is worked from the nearest
# v3 column and record column to its left, from their figures of one unit
# taken in order, and held to it at the precision it is written.
_SIGNED = re.compile(r'(?<![\w.])([+\-])?(\d+(?:\.\d+)?)\s*(' + cdf._UPAT
                     + r')(?![A-Za-z0-9])')
DIFFERENCE = "its row's v3 against B"


def _signed(cell):
    """(value, unit, places) of each figure of a normalised cell with a
    unit, signed as written."""
    out = []
    for m in _SIGNED.finditer(cell.replace(chr(0x2212), "-")):
        value, unit, places = cdf._figure(m.group(2), m.group(3))
        out.append((-value if m.group(1) == "-" else value, unit, places))
    return out


def _pairs(now, was):
    """(v3's, the record's, unit) for the figures of two cells, the first
    of each unit with the first, the second with the second."""
    out = []
    for unit in set(u for _v, u, _p in now):
        out += [(a, b, unit) for a, b in zip(
            [v for v, u, _p in now if u == unit],
            [v for v, u, _p in was if u == unit])]
    return out


def difference_flags(text, header):
    """(DIFFERENCE, value, unit, what the row works out to) for each part of
    a normalised row's difference cells that its v3 and record cells do not
    give; "none" is held as 0 %, or as two cells written the same."""
    if cdf._SEP.match(text.strip()):
        return []
    head = cdf._normalise(header)
    kinds = columns(header)
    live = [bool(_LIVE_COLUMN.search(_TARGET.sub("]", head[a + 1:b])))
            for a, b in _cells(head)]
    cells = [text[a + 1:b].strip() for a, b in _cells(text)]
    flags = []
    for i, kind in enumerate(kinds):
        if kind != "difference" or i >= len(cells) or not cells[i]:
            continue
        rec = next((j for j in range(i - 1, -1, -1)
                    if kinds[j] not in (None, "difference")), None)
        now = next((j for j in range(i - 1, -1, -1)
                    if live[j] and kinds[j] is None), None)
        none = cells[i].lower() == "none"
        said = [(0.0, "%", 1)] if none else _signed(cells[i])
        if rec is None or now is None or not said:
            flags.append((DIFFERENCE, 0.0, cells[i][:20],
                          "nothing to work it from"))
            continue
        pairs = _pairs(_signed(cells[now]), _signed(cells[rec]))
        if none and not pairs and cells[now] == cells[rec]:
            continue                      # "stays flat" against "stays flat"
        for value, unit, places in said:
            if unit == "%":
                worked = [100.0 * (a - b) / abs(b) for a, b, _u in pairs if b]
            else:
                worked = [a - b for a, b, u in pairs if u == unit]
            step = 0.5 * 10 ** -places + 1e-9
            if not any(abs(value - w) <= step for w in worked):
                flags.append((DIFFERENCE, value, unit, round(min(
                    worked, key=lambda w: abs(value - w)), places)
                    if worked else "nothing to work it from"))
    return flags


def _missing(source, value, unit, places, strict):
    """Whether a source fails to print a figure held to it exactly: by
    Printed.holds() for a strictly held document, else by unprinted()."""
    if strict:
        return not source.holds(value, unit, places)
    return source.unprinted(value, unit, places)


def record_figures(text, found, header=None):
    """The starts of the figures in a normalised text that the frozen
    record vouches for, by the link beside each or, in a row under header,
    its column; found is figures_at(text). check-shared-figures.py holds
    none of these to the live params."""
    vouched = direct(text, found)
    out = set(at for at, v in vouched.items() if all(_record(s) for s in v))
    if header:
        quoted = _cell_quotes(text, header)
        out.update(at for at, _v, _u, _p in found if any(
            a < at < b and q not in (None, "difference")
            for a, b, q in quoted))
    return out


def table_headers(text):
    """{line index: the header row of its table} for each row of a table
    in a text, by its lines; a header row has none."""
    out, head = {}, None
    for index, line in enumerate(text.splitlines()):
        if not _ROW.match(line):
            head = None
        elif head is None:
            head = line
        else:
            out[index] = head
    return out


def _on_record(text, at):
    """Whether position `at` stands on a line quoting history on purpose."""
    start = text.rfind("\n", 0, at) + 1
    end = text.find("\n", at)
    return bool(cdf.RECORD.search(text[start:end if end >= 0 else len(text)]))


def count_miss(n, printed):
    """The printed count a document's count looks stale against, or None:
    one it is not, within 2 or 10 % of it."""
    if n in printed:
        return None
    close = [c for c in printed if abs(n - c) <= max(2, 0.1 * c)]
    return min(close, key=lambda c: abs(n - c)) if close else None


# THE STATUS LINE CARRIES NO FIGURE. It says what is decided, drawn, built
# or superseded, and LINKS the study or build document that owns a figure.
# A date, an ADR's number and a step, v3.7, are not figures here. Held, as
# an ADR's items are, on the lines changed since the last commit: on
# 2026-10-09 the ADRs' unchanged status lines carried 59 figures between
# them, counted here and left until each is next edited.
_STATUS = re.compile(r'^\*\*Status\b.*?(?=\n\s*\n|\Z)', re.S | re.M)


def status_figures(text, lines=None):
    """(line number, figure as written, unit) for each figure an ADR's
    status paragraph carries, on the given line numbers only if any."""
    m = _STATUS.search(text)
    if not m:
        return []
    first = text.count("\n", 0, m.start()) + 1
    out = []
    for i, line in enumerate(m.group(0).splitlines()):
        if lines is not None and first + i not in lines:
            continue
        for value, unit, _places in cdf.figures(line):
            out.append((first + i, value, unit))
    return out


def read_printed(source, cache, printed_cache):
    """A source's Printed, read once, or None if it does not run. One read
    from several recordings carries each recording's Printed too, as parts,
    and one layout's column of a record the Printed of each of its cells
    and lines, as cells."""
    if source not in printed_cache:
        text, code = output(source, cache)
        printed = None if code else Printed([source], text)
        if printed and source[0] == "sim":
            printed.parts = [Printed([source], sim.recorded(t, "v3"))
                             for t in sim.doc_tests(source[1])]
        if printed and source[0] == RECORD:
            printed.parts = [Printed([source], t)
                             for t in sim.record_texts(source[1])]
            if ":" in source[1]:
                printed.cells = [Printed([source], t)
                                 for t in sim.record_cells(source[1])]
        printed_cache[source] = printed
    return printed_cache[source]


def frozen(source):
    """Whether a source is a frozen layout's build document."""
    kind, name = source
    return kind == "build" and paths.frozen_doc(
        "chassis/build/%s.md" % name) is not None


def failure(source, cache):
    """Why a source has nothing to hold a figure to, for the report."""
    text, code = output(source, cache)
    if source[0] == "sim":
        return text
    return "%s FAILED (%s)" % (source[1], "not recorded" if source[0] in (
        "build", RECORD) else "exit %d" % code)


def check(doc, cache, printed_cache):
    """One document's (loud, items held, figures held, figures, wide items,
    wide figures, used waivers, failed sources). loud is (source, value,
    unit, printed, item) for each unwaived flag.

    v3's sim document is held to the v3 sim's recordings in every item, as
    well as to what the item cites, and strictly (held()); a figure the
    frozen record vouches for, there or in any document, to v2's."""
    whole = sim.read(os.path.join(paths.WORKSPACE, doc))
    changed = changed_lines(doc) if doc.startswith("docs/adr/") else None
    strict = doc in SIM_DOCS
    numbered = numbered_items(whole)
    page = [item for _first, item in numbered]
    # By line, so a blank line between two tables ends the first.
    headers = table_headers(whole) if strict else {}
    counters = [p for p in (read_printed(s, cache, printed_cache)
                            for s in COUNTERS) if p]

    def record_of(source):
        return read_printed(source, cache, printed_cache)

    loud, used, failed = [], set(), []
    n = held_here = total = wide = wide_figures = 0
    for index, (first, item) in enumerate(numbered):
        if changed is not None and not changed.intersection(
                range(first, first + item.count("\n") + 1)):
            continue                      # an ADR's record, as committed
        total += len(cdf.figures(item))
        source, _borrowed = subject(page, index, cited(item))
        names = [source] if source else (sources(item) or [])
        if strict:
            names = [SIM_V3] + [s for s in names if s != SIM_V3]
        if not names:
            continue
        pool = [read_printed(s, cache, printed_cache) for s in names]
        if None in pool:
            failed += [why for why in (failure(s, cache) for s, p in
                                       zip(names, pool) if p is None)
                       if why not in failed]
            continue
        # The build's and fastener-scheme's counts are the model's; a frozen
        # build's and the sim's documents count their own.
        flags, got, unplaced = held(
            item, pool, [] if any(frozen(s) or s[0] == "sim" for s in names)
            else counters, changed is not None, record_of,
            headers.get(first - 1), strict)
        n += 1
        held_here += got
        if unplaced:
            wide += 1
            wide_figures += unplaced
        for name, value, unit, shown in flags:
            if (doc, value, unit) in WAIVED:
                used.add((doc, value, unit))
            else:
                loud.append((name, value, unit, shown, item))
    return loud, n, held_here, total, wide, wide_figures, used, failed


def report(doc, loud, n, held_here, total, wide):
    """Print one document's line, and its flags."""
    share = 100.0 * held_here / total if total else 0.0
    skipped = ("; %d item(s) citing more than %d sources partly held"
               % (wide, MAX_SOURCES)) if wide else ""
    if not loud:
        print("%-34s ok, %2d item(s), %3d of %3d figures (%2.0f %%)%s"
              % (doc, n, held_here, total, share, skipped))
        return
    print("%-34s %d SUSPECT of %d item(s), %d of %d figures (%.0f %%)%s"
          % (doc, len(loud), n, held_here, total, share, skipped))
    for name, value, unit, printed, item in loud:
        print("     doc %-11s %-5s %s prints %s"
              % (cdf._plain(value), unit, name,
                 printed if isinstance(printed, str) else cdf._plain(printed)))
        lines = item.splitlines()
        if unit in cdf.COUNT_NOUNS:
            hits = [l for l in lines if (value, unit) in
                    [(n, noun) for _at, n, noun in cdf.counts(l)]]
        else:
            hits = [l for l in lines if re.search(
                r"(?<![\d.])%s(?![\d]|\.\d)" % re.escape(cdf._plain(value)),
                cdf._normalise(l))]
        print("       | %s" % plain((hits or lines)[0].strip()[:104]))


def main(argv):
    docs = [d for d in argv if not d.startswith("-")] or documents()
    cache, printed_cache, unwaived, used, seen = {}, {}, 0, set(), set()
    covered = figures_seen = wide_items = wide_figures = records = 0
    status_flags, legacy = [], 0
    for doc in docs:
        if not os.path.exists(os.path.join(paths.WORKSPACE, doc)):
            print("%-34s MISSING" % doc)
            unwaived += 1
            continue
        seen.add(doc)
        if doc.startswith("docs/adr/"):
            whole = io.open(os.path.join(paths.WORKSPACE, doc),
                            encoding="utf-8").read()
            changed = changed_lines(doc)
            status_flags += [(doc,) + f
                             for f in status_figures(whole, changed)]
            legacy += len(status_figures(whole)) - len(
                status_figures(whole, changed))
        loud, n, got, total, wide, unplaced, waived, failed = check(
            doc, cache, printed_cache)
        for why in failed:
            print("%-34s %s" % (doc, why))
        unwaived += len(failed) + len(loud)
        used |= waived
        covered += got
        figures_seen += total
        wide_items += wide
        wide_figures += unplaced
        if doc.startswith("docs/adr/") and not total and not loud:
            records += 1
            continue
        report(doc, loud, n, got, total, wide)

    if records:
        print("%-34s %d unchanged since the last commit: records, not held"
              % ("docs/adr/", records))
    if status_flags:
        print("\n%d figure(s) in an ADR's status line, which links the "
              "document that owns a figure instead:" % len(status_flags))
        for doc, line, value, unit in status_flags:
            print("     %s:%d  %s %s" % (doc, line, cdf._plain(value), unit))
    if legacy:
        print("\n  %d figure(s) stand in ADR status lines unchanged since the "
              "last commit,\n  held when each is next edited." % legacy)

    rotten = [k for k in sorted(WAIVED) if k[0] in seen and k not in used]
    if rotten:
        print("\n%d waiver(s) match nothing any more:" % len(rotten))
        for doc, value, unit in rotten:
            print("     %-34s %s %s" % (doc, cdf._plain(value), unit))

    share = 100.0 * covered / figures_seen if figures_seen else 0.0
    print("\n  %d of %d figures held, %.0f %%. The rest are in an item that"
          % (covered, figures_seen, share))
    print("  names no study and follows none within %d, and they are read by"
          % INHERIT)
    print("  nobody but a person. %d item(s) cite more than %d sources, and"
          % (wide_items, MAX_SOURCES))
    print("  %d of their figure(s) are among the rest: each is held only to"
          % wide_figures)
    print("  the source its clause or its words name, and these named none.")

    unwaived += len(status_flags)
    print("\n%s" % ("every cited figure matches the source it names"
                    if not unwaived else
                    "%d figure(s) to resolve" % unwaived))
    return 1 if unwaived or rotten else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
