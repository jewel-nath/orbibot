"""Hold every study document to the numbers its own script prints.

Gap 1 was scripts copying params.py. Gap 2 was nothing checking those copies.
This is the same disease one level up: the documents quote figures the scripts
compute, and nothing checked those either. On 2026-09-17 mast-foot-fixing.md
was found ELEVEN figures behind its own script - the design moment had moved
157.7 -> 159.1 N.m and every figure derived from it had stayed put. None of
them could have been found by grepping, because a derived figure does not
contain the params value that moved: 876 N per bolt shares no digits with
159.2 N.m.

THE RULE IS NEAR MISS, NOT ABSENCE. A document legitimately carries numbers its
script never prints - dates, ADR numbers, vendor data, measured inputs, figures
quoted from another study - so demanding that every number appear in the output
is pure noise; the first version of this check produced 300 flags that way. A
STALE figure looks specific: same unit, a few percent off, and equal to nothing
the script prints. That is what a number looks like when it was right against an
older run of the same script.

Tolerance is 8 %. The eleven this was built from are found anywhere between 3 %
and 15 %, so they did not settle it; deck-load.md did. Its "14.64 kg over
0.2087 m2" paragraph was a whole generation behind at 13.85, which is 5.7 % -
outside a 5 % net, and found by hand instead. Widening it costs nothing but
waivers: a figure the document gets RIGHT is printed exactly and is never
flagged at any tolerance, so this number only decides how far a wrong one may
drift before it stops looking like a near miss.

AND A TABLE IS READ A ROW AT A TIME. 45 % of the numbers in these documents
live in a markdown table, where the units are in the column header rather than
beside each value - so the rule above could not see them at all, and 166 cells
sat outside the check. print-plan.md carried a 640 mm bounding box for a part
whose script prints 642 and this reported the document ok; fall-case.md's whole
stopping-distance table was a generation behind. Matching those cells one at a
time does NOT work: with no unit to narrow it the candidate pool is the entire
output, and in a table of coordinates every cell is within 8 % of something.
That produced 33 flags for about 5 real ones. A ROW is the unit that carries
meaning - a document's table row transcribes one line of output - so the row is
paired with the line it shares the most with, by figures AND by name, and a
figure missing from that line but close to something in it has drifted. 29
flags, 27 of them real.

AND A ROW PAIRS ON A SHARED FIGURE, so a row whose figures have ALL drifted
pairs with nothing and is skipped - the check going blind exactly when the
whole row is wrong. dead_rows() answers that with no pairing and no tolerance
at all: a row of two or more figures with not one of them printed anywhere is
named, and DEAD_OK carries the reason for the ones that are legitimate.

A FLAG IS NOT AUTOMATICALLY A DEFECT. Some are deliberate - a counterfactual the
document records on purpose, a figure quoted from a different study, a value
rounded to params.py's stored precision. Those go in WAIVED with the reason, and
an unused waiver is reported too, so the table cannot quietly rot into cover for
a real one.

AND IT IS A NEAR MISS DETECTOR, WHICH IS A CEILING. Mutation-tested on
2026-09-18: it catches 91 % of a 2 % drift and 20 % of a 50 % one. The cliff is
at the tolerance and it is the wrong way round, because a bigger drift is a
worse defect. That is not a setting to turn up - widening to 20 % adds 25 flags
on a clean repo of which about two are real. checks/check-figure-drift.py is
the other half: it compares each script's output against the last one recorded,
which needs no tolerance at all. Neither can say a figure is right.

A SIM TEST'S DOCUMENT IS HELD THE SAME WAY, to its recording rather than to
a run, since the test takes minutes: chassis/sim/overhang.md to
checks/recorded/sim/overhang.txt (sim_recordings.STUDY_DOCS), and each of
v2's frozen sim records, chassis/sim/rear-drive.md among them, to its test's
v2 recording (sim_recordings.record_docs()): B's 2.75 m/s2 there could be
written 2.95 and pass while no guard held them. A document that exists with
its recording missing is a fault.

Standalone: imports no CAD, builds nothing. Run with no arguments for every
study that has a document, or name one, sim/overhang or sim/v2/rear-drive
for the sim's. Exits non-zero if anything is unwaived.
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

TOLERANCE = 0.08

# How many figures a document's table row and a line of output must share
# before the row is treated as a transcription of that line. At 1 every row
# finds a partner somewhere and the check is noise again; 2 is the lowest
# that means "these are the same row" rather than "these have a number in
# common".
MIN_ROW_MATCH = 2

# Words too common to identify a row. Everything else of four letters or
# more counts: a row labelled TowerShell and an output line mentioning
# TowerShell are the same row, and that is worth more than a shared number.
_COMMON = set("""the and for with from that this than then over under into
    each some only also when what which mass margin total case load left
    right side""".split())

# Units the check understands, longest first so "N.m" wins over "N" and
# "rad/s2" over "rad/s". A number with no unit is not checked at all - that is
# what keeps dates, ADR numbers and part counts out of the noise.
UNITS = ['N.m', 'N/m2', 'kgf/m2', 'kg.mm2', 'g/cm3', 'kN', 'MPa', 'GPa', 'kg',
         'cm3', 'cm2', 'mm4', 'mm2', 'mm', 'm/s2', 'm/s', 'Wh', 'Ah',
         'rad/s2', 'rad/s', 'RPM', 'deg', 'N', 'J', 'W', 'A', 'V', 'g', 'ms',
         's', '%', 'x']

# LONGEST FIRST IS NOT A TIDINESS RULE, it is the whole of the list's meaning,
# and on 2026-09-18 a survey of what these documents actually write found four
# units missing and one of them wrong because of it. g/cm3 was absent while g
# was present, so every DENSITY was read as a mass in grams: "1.27 g/cm3" gave
# 1.27 g. mm2, cm2 and m/s were simply absent - areas and speeds were invisible
# to this check, 38 figures across the studies, including the 12 915 and 15 625
# mm2 in power-block.md that went stale and had to be caught by
# check-figure-drift.py instead. mm4 is here for the same reason: a second
# moment of area is a quantity, not a length with a stray digit.
#
# s was added 2026-09-20 with the driver's 3.0 s overload window, which is the
# first TIME any of these documents has quoted. It was measured before being
# added: across every document and every study's output, "s" matches that one
# figure and nothing else - 11 places in the documents, 6 in the output, all
# of them 3.0 s. A unit that costs nothing and guards a figure that was
# otherwise invisible. It sits after m/s and rad/s, which are longer and
# therefore matched first.
#
# ms was added 2026-10-13, when a reviewer turned the cliff stop's 66 ms
# path budget into 61 and its 20 ms latency into 25 and no guard read
# either: "20 ms" matched no unit at all. A latency in ms and a time in s
# are held apart, as they are printed; nothing scales one into the other.

# Same quantity written at a different scale. Without this, a document saying
# "4500 N preload" looks stale against a script printing "4.5 kN".
SCALE = {'kN': ('N', 1000.0), 'GPa': ('MPa', 1000.0)}

_UPAT = '|'.join(re.escape(u) for u in UNITS)
_NUM = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)\s*(' + _UPAT + r')(?![A-Za-z0-9])')
# A FIGURE AT THE END OF A SENTENCE WAS INVISIBLE HERE UNTIL 2026-09-19.
# The lookahead used to be (?![\d.]), which refuses any match followed by a
# period - so "mu = 0.051." matched nothing at all, not even 0. The period is
# there to reject a version number, 1.2.3, and it only has to reject a period
# that a DIGIT follows. Found when regen.py's own threshold, printed at the end
# of its sentence, did not appear in its recording.
#
# Measured before changing it, across the recordings and every active document:
# 126 and 314 occurrences were unreadable. Most of those values appear
# elsewhere too, so the pools grew by only 6 and 13 figures - but 6 RECORDED
# figures were visible nowhere else, which means check-figure-drift.py could
# never have noticed them being dropped, and 67 (document, figure) pairs were
# carried only on an unreadable line. That second number is the worse one: it
# decides STALE against MOVED ON, so a figure a script stopped printing, which
# its document happens to carry at the end of a sentence, was filed as moved
# on and never reported.
#
# It widens the net a little at the same time: "Updated 2026-09-16." now also
# yields 16, and a markdown list item "11. ..." yields 11. Dates already put
# 2026 and 16 into the pool whenever they are written mid-sentence, so that is
# not a new class of noise - it is the same noise, now consistent.
# A DIGIT RUN WITH LETTERS ON BOTH SIDES IS A NAME, NOT A FIGURE. Added
# 2026-09-20, when editing one line of branch-protection.py's prose dropped
# the string "ZLAC8015D" from its output and check-figure-drift.py reported
# "8015 is no longer printed" - a part number, flagged as a stale figure.
# The same pool had ESP32 exonerating 32 and D435 exonerating 435, so the
# pollution cut both ways: phantom flags AND silent exoneration.
#
# LETTERS ON BOTH SIDES, not just before. Measured over every study output
# and document, 10205 bare numbers: excluding a letter BEFORE removes 690 of
# them and takes real figures with it - Z277.000 and Z86.5 are coordinates,
# x1.5 is a thread pitch, M16 is a bolt. Requiring letters on BOTH sides
# removes 71, and all 71 are identifiers: ZLAC8015D, ZLLG65ASM250, A1M8, the
# G40A/G45A/G55A motor variants, four git hashes and the 0x0008h fault code.
# Nothing real is lost, which is why this is the rule and the wider one is
# not. It does NOT catch a name that ENDS in its digits - ESP32 and D435 are
# still in the pool - because excluding those needs the letter-before rule
# that costs the coordinates.
#
# ONE THING TO KNOW WHEN WRITING A SCRIPT: a dimension printed as "52x28x25"
# loses its MIDDLE number here, because 28 has an x on each side. Every study
# in this repo writes "140 x 132 x 36" with spaces and none was affected when
# this rule went in - the survey that measured it found no such token - but
# fuse-families.py was written with the tight form on 2026-09-21 and its
# 28 went invisible until the spaces went back. Write the spaces.
_BARE = re.compile(
    r'(?<![\d.])(?!(?<=[A-Za-z])\d+(?:\.\d+)?[A-Za-z])'
    r'\d+(?:\.\d+)?(?![\d]|\.\d)')

# A markdown table row, and the |---|---| rule under its header. Cells
# carry no unit of their own - the header does - so figures() cannot see
# them, and 45 % of every number in these documents lives in one.
_ROW = re.compile(r'^\|.*\|$')
_SEP = re.compile(r'^\|[\s:|-]+\|$')
_WORD = re.compile(r'[A-Za-z][A-Za-z_]{3,}')

# Flags that are deliberate. Keyed (document, value as the document writes it,
# unit after scaling) -> why. Every one of these is a figure that is NOT this
# script's output and is in the document on purpose. The reason is the point:
# a bare exemption list would just be somewhere to hide a stale number.
WAIVED = {
    ('print-plan.md', 255.0, 'mm'):
        "shell-splitting.py's longest skirt panel, a side face, cited here as "
        "the onward pointer. This script names only the parts that do not "
        "fit, and every panel does, so it never prints the figure. The 256 it "
        "collides with is the bed.",
    ('base-lid.md', 114.0, 'mm'):
        "the skirt wall's height, which shell-splitting.py prints. The 120 it "
        "collides with is the rear lid piece's 120 mm.",
    # --- table cells, reachable only once row_misses could see them
    ('battery-packing.md', 66.25, ''):
        "half of PACK_W. The study prints the full 132.5 and the position "
        "table writes it as Y +-66.25, which is the same figure halved for a "
        "plus-or-minus column, not a different one.",
    # --- other sources' figures quoted beside this study's own
    ('mast-foot-fixing.md', 6.0, 'x'):
        "'M6 x 12', the cross bolts' size, not a margin. The 6.1 it collides "
        "with is the mast bolts' separation margin.",
    ('print-plan.md', 0.777, 'kg'):
        "the drawn fasteners' mass, which fastener-scheme.py sums, quoted "
        "where the plan says no fastener is in its tables. The 0.760 it "
        "collides with is the column tube's typed mass in the was column.",
    # --- the low ends of ranges, read once a range carried its unit
    ('battery-packing.md', 9.5, 'mm'):
        "deck1-packing.py's lip clearance to the base plug's flange at 5 mm "
        "busbar ends, quoted with its 6.5 at 8 mm as '9.5 to 6.5 mm'. The 9 "
        "it collides with is this study's 9.0 mm per side beside the pack.",
    ('fall-case.md', 1.07, 'mm'):
        "the build's margin at the rear guard's foot at the nominal radius, "
        "the axle at the top of its slot, quoted from build-layout-v3.md as "
        "'1.07 / 1.44 / 1.76 mm'. The 1 it collides with is the 1 mm "
        "stopping distance in this study's mast-foot table.",
    ('base-envelope.md', 130.0, 'Z'):
        "deck 1's underside, where an overhanging mount would show, which "
        "the script does not print. The 128 it meets is the casters' "
        "mounting face.",
    ('spine-loads.md', 1.07, 'x'):
        "the low end of the 1.07-1.13x at which ADR-0031's review put deck 1 "
        "alone, a record no script prints, quoted beside the 1.00x this "
        "study prints for the same case. The 1.00 is what it collides with.",
    # --- v2's frozen sim records, held to their v2 recordings from
    # 2026-10-13: figures a record rounds or works out from what its run
    # printed, which never move, since v2's runs print what they printed
    ('head-push.md', 2.0, '%'):
        "'1 to 2 % early', the record's round summary of its fore-and-aft "
        "rows' sim against paper: -1.3 % forward, -0.9 % backward and -1.8 % "
        "backward with the rear pair swung in. The 1.9 it collides with is "
        "back-left's +1.9 %.",
    ('motor-torque.md', 11.0, 'mm'):
        "'about 11 mm' of drive-wheel travel, the 11.1 mm a rigid chassis "
        "lifts the axle at 20 mm, which the same record quotes exactly twice.",
    ('rear-drive.md', 1.7, 'deg'):
        "how much sooner B tips backward than v2, the record's own "
        "subtraction of the 30.5 and 32.2 deg its run prints. The 1.8 it "
        "meets is B rocking at the motors' full torque.",
    ('rear-drive.md', 2.3, 'deg'):
        "the top of the 1.2-2.3 deg the flat tyre edge adds sideways, v2's "
        "39.7 deg against its paper 37.4, worked out by the record. The 2.2 "
        "it meets is A rocking at 4 m/s2.",
    ('rear-drive.md', 8.0, 'deg'):
        "B's nose up 8 deg on the step at 0.8 m/s, the +8 of the run's "
        "'+8/-2 deg' cell, which the figure reading takes as a bare 8. The "
        "7.5 it meets is v2's heading turning over the bar.",
    ('rear-drive.md', 27.0, 'deg'):
        "the protector's 27 deg bevel, its ASSUMED 20 mm over 40, and "
        "ADR-0003's 27 deg comparison target: neither is a run's figure. The "
        "27.29 it meets is layout A's mass.",
    ('rear-drive.md', 88.0, 'mm'):
        "A's CG 87.8 mm ahead of its axle, rounded to the millimetre in the "
        "record's prose.",
    ('rear-drive.md', 148.0, 'mm'):
        "B's CG 148.3 mm ahead of its axle, rounded to the millimetre in the "
        "record's prose.",
}


# A row that transcribes nothing is a claim about the ROW, so it is waived by
# the row's own label rather than figure by figure. Every entry names
# quantities the script does not compute.
DEAD_OK = {}


# A document in studies/ with no script beside it, and why that is allowed.
# Everything else unpaired is a fault: the pairing is what runs this check, so
# a file without a partner is unchecked by construction and silently.
UNPAIRED = {}


def unpaired():
    """Scripts and documents in studies/ with no partner. Faults, not news."""
    import glob
    scripts = set(os.path.basename(p)[:-3]
                  for p in glob.glob(paths.study('*.py')))
    docs = set(os.path.basename(p)[:-3]
               for p in glob.glob(paths.study('*.md')))
    notes = []
    for n in sorted(scripts - docs):
        notes.append("%s.py has no document, so neither figure guard reads it"
                     % n)
    for n in sorted(docs - scripts):
        if n + '.md' not in UNPAIRED:
            notes.append("%s.md has no script, so nothing holds its figures"
                         % n)
    for name in sorted(UNPAIRED):
        if name[:-3] in scripts or name[:-3] not in docs:
            notes.append("%s is listed as deliberately unpaired and is not"
                         % name)
    return notes


# A waiver is a PERMANENT exemption, and nothing ever re-read one until
# 2026-09-19. Most of the reasons above are judgements - "the study's own
# subtraction", "recorded on purpose" - and no check can hold those. But a
# reason that says "this is script X's figure" or "the live one is Y" is a
# CLAIM ABOUT ANOTHER SCRIPT'S OUTPUT, and that can be run.
#
# Twelve of the twenty-four make such a claim and TWO had gone false. One
# waived deck1-packing.md's 25.095 kg as "mass-audit.py's CURRENT
# capped-plus-packed output" - that script printed 23.177 and had for two
# revisions, so a figure stayed green on the strength of a sentence about a
# number that no longer existed. The other named a tip angle of 29.98 where
# the script prints 29.63; there the document was right and only the reason
# was stale, which is the quieter version of the same fault.
#
# The figure a reason COLLIDES with is a claim too. mast-foot-fixing.md's
# reason named a 6.2 margin for a run after the script printed 6.1, and
# nothing noticed, so it is held here as well.
#
# {waiver key: (the script that must print it, the figure that must appear)}
# A build script, "build/NAME.py", is held by its recording, as
# check-build-scripts.py holds a build's document.
WAIVER_SOURCE = {
    ('print-plan.md', 255.0, 'mm'): ('shell-splitting.py', 255.0),
    ('base-lid.md', 114.0, 'mm'): ('shell-splitting.py', 114.0),
    ('print-plan.md', 0.777, 'kg'): ('fastener-scheme.py', 0.777),
    ('mast-foot-fixing.md', 6.0, 'x'): ('mast-foot-fixing.py', 6.1),
    ('battery-packing.md', 9.5, 'mm'): ('deck1-packing.py', 9.5),
    ('fall-case.md', 1.07, 'mm'): ('build/build-layout-v3.py', 1.07),
}


def waiver_faults():
    """Waivers whose reason names a figure its source no longer prints."""
    seen, notes = {}, []
    for key in sorted(WAIVER_SOURCE):
        script, figure = WAIVER_SOURCE[key]
        if key not in WAIVED:
            notes.append("%s %s %s: no such waiver now - drop its source" % key)
            continue
        if script not in seen:
            output, code = _source(script)
            seen[script] = None if code else _numbers(_normalise(output))
        if seen[script] is None:
            notes.append("%s will not run, so %s %s %s is unverified"
                         % ((script,) + key))
        elif round(figure, 6) not in seen[script]:
            notes.append("%s %s %s is waived because %s prints %s - and it "
                         "does not any more" % (key + (script, figure)))
    return notes


def _source(script):
    """A waiver source's output, and 0, or 1 if there is none: a study's
    run, or a build script's recording without its '#' header."""
    if not script.startswith("build/"):
        return run(paths.study(script))
    path = os.path.join(paths.RECORDED_BUILD,
                        os.path.basename(script)[:-3] + ".txt")
    if not os.path.exists(path):
        return "", 1
    text = io.open(path, encoding="utf-8").read()
    return "\n".join(line for line in text.splitlines()
                     if not line.startswith("#")), 0


# Documents whose figures are a RECORD of a state the model has left, not a
# description of it. Their scripts still run and still print something, but
# holding the record to today's output would erase the finding it exists to
# preserve. Each one says what happened instead.
HISTORICAL = {}


# A line quoting history on purpose. The summaries record what a figure
# used to be - that is half of what the design plan is for - and an arrow
# is how they write it; check-shared-figures.py skips such a line, and
# check-cited-figures.py such a line of an ADR.
# The arrow is built from its code point so this file stays ASCII - a
# stray non-ASCII literal on a cp1252 console is its own afternoon.
_ARROW = chr(0x2192)
RECORD = re.compile(
    _ARROW + r'|->|\bwas\b|\buntil\b|\bold\b|\bearlier\b'
    r'|\bsuperseded\b|\bwithdrawn\b|generations behind|instead of'
    r'|\bbefore\b|\bthen\b|\bused to\b|\bno longer\b', re.I)


def _normalise(text):
    """Strip the document's formatting so its figures read like the output's.

    Written with code points rather than the characters themselves: this file
    stays ASCII, the way everything else here does, because a stray non-ASCII
    literal on a cp1252 console is its own afternoon.
    """
    text = text.replace('**', '').replace('*', '')
    for code, plain in ((0x00b7, '.'), (0x22c5, '.'),    # N-middot-m
                        (0x00d7, 'x'),                   # 12.3x margin
                        (0x00b2, '2'), (0x00b3, '3'),    # m/s2, cm3
                        (0x2074, '4'),                   # mm4, a SECOND
                        # MOMENT of area and not a length. Without this the
                        # trailing superscript is not a word character, so
                        # "I 252 mm4" read as "252 mm" and skirt-loads' beam
                        # sections were judged against the robot's CG.
                        (0x00b0, 'deg'),                 # 30.1 degrees
                        (0x00a0, ' '), (0x2009, ' '), (0x202f, ' '),
                        (0x2026, '..')):
        text = text.replace(chr(code), plain)
    # A range: the script writes 138..250 and the document 138...250, and
    # the dots defeat _BARE either way - it refuses a digit run touching a
    # dot, so a version number is not read as a figure. Without this the
    # two sides of the same range disagree about whether 138 is there at
    # all, and deck1-packing's whole position table sat outside the check.
    text = re.sub(r'(?<=\d)\s*\.\.+\s*(?=[-\d])', ' to ', text)
    # A RATIO WRITTEN AS A WORD, "3.1 to 6.5 times a push", is the x the
    # outputs print, so a range or a list of them carries it too.
    text = re.sub(r'(?<=\d)\s+times\b', ' x', text)
    # AN ISO DATE IS NOT A FIGURE. Every document and half the outputs
    # carry dates, and they put the year and the day-of-month into the
    # pool: 2026, and since _BARE stopped refusing a trailing period on
    # 2026-09-19, the 19 in "built 2026-09-19." as well. On 2026-09-20
    # that fired for real - print-plan.py prints the date the model was
    # built, the day rolled over, and the drift check reported 19 as a
    # figure the script had stopped printing while print-plan.md still
    # quoted it. Measured before removing it: 31 occurrences in the
    # recordings and 526 in the documents, and NOT ONE distinct value is
    # lost - every number a date contributes is a real figure somewhere
    # else too. Pure noise, and it rolled over daily.
    text = re.sub(r'\b\d{4}-\d{2}-\d{2}\b', ' ', text)
    return re.sub(r'(?<=\d) (?=\d{3}\b)', '', text)   # 4 500 -> 4500


# A UNIT WRITTEN ONCE FOR A RANGE OR A LIST, after its last figure: "138 to
# 250 mm", "5-8 mm", "394.8 / 418.5 mm", "55 and 85 mm", "2, 4 or 6 kg".
# _NUM reads only the figure the unit touches, so the low end of every range
# was held to nothing. A bare figure joined straight to a tagged one by one
# of these takes its unit; a slash chains, "a / b / c mm". The bare figure
# must stand alone: not in a name or a path - ADR-0031, M6, adr/0006-8s,
# a leading zero's 0006 - nor after a minus sign; not a dimension's second
# factor, the 1.5 of "M16 x 1.5 / 12 mm" or the 12.6 of "12 x 12.6 and 35
# x 6.6"; and not deck 1 or 2, "took deck 1 to 6 mm". A dash has no space
# round it, since " - " is a dash between clauses, not a range.
# Measured on the active documents when it went in: 281 figures carried,
# 15 of them wrongly, 13 of those three kinds. 2 of the 268 left are still
# wrong - "9.2 A at the working 1.14 and 6.5 A", a torque per amp, and a
# "kg.mm" that _NUM already reads as kg - and prose cannot tell them apart.
#
# A LIST MAY END IN "none", AND THREE FIGURES WITH COMMAS ARE ONE, since
# 2026-10-13: "56 / 2 / none ms" read nothing at all, and "5, 10, 15 mm"
# only its 15. Two figures and a comma are two clauses as often as a list -
# "machined 6061, 0.644 kg", "v3's is 0.578, 1.8 mm of lead" - and on the
# documents as they stood 32 of the 51 they would have carried were wrong,
# judged by hand, so a comma list needs three. A coordinate, "Z 130, and
# 5.97 mm", is no member: it is read on its axis.
_ALONE = (r'(?<![\w.\-/])(?<!\d x )(?<![Dd]eck )(?<![XYZ] )(?!0\d)'
          r'\d+(?:\.\d+)?')
_RANGE_TAIL = re.compile(r'(' + _ALONE + r')(\s+to\s+|[-%s]|\s*/\s*)$'
                         % chr(0x2013))
_LIST_TAIL = re.compile(r'(' + _ALONE + r')((?:\s*,\s*' + _ALONE
                        + r')*)\s*,?\s+(?:and|or)\s+$')
_COMMA_TAIL = re.compile(r'(' + _ALONE + r')((?:\s*,\s*' + _ALONE
                         + r')+)\s*,\s*$')
_NONE = re.compile(r'\bnone\s*(' + _UPAT + r')(?![A-Za-z0-9])')
# How far back a list or a range is looked for, in characters.
_REACH = 160


def _carried(text, at):
    """The bare figures that share the unit of the figure starting at `at`,
    or of a list's "none" there, as (where it starts, the figure as
    written)."""
    out = []
    while True:
        start = max(0, at - _REACH)
        tail = (_LIST_TAIL.search(text, start, at)
                or _COMMA_TAIL.search(text, start, at))
        if tail:
            return out + [(tail.start(1), tail.group(1))] + [
                (tail.start(2) + m.start(), m.group(0))
                for m in _BARE.finditer(tail.group(2))]
        tail = _RANGE_TAIL.search(text, start, at)
        if not tail:
            return out
        out.append((tail.start(1), tail.group(1)))
        if "/" not in tail.group(2):
            return out
        at = tail.start()


# A COORDINATE IS A FIGURE: "X 290", "Y +-89", "Z 98.1", and a span of one,
# "X 95..120". It carries no unit, so a cliff sensor's pivot or the band's
# notch could move and no guard read it. Only a capital X, Y or Z standing
# alone before its number, which may be signed. Its unit is its AXIS, not
# mm, so it is held to the coordinates printed on that axis: read as mm, a
# position is near some length almost everywhere, and on the documents as
# they stood that made 67 flags, nearly all a Z height against a length.
_SIGN = r'(?:\+/-|\+-|[+\-%s%s])?' % (chr(0x00b1), chr(0x2212))
_COORD = re.compile(r'(?<![\w.\-/])([XYZ]) {0,6}' + _SIGN + r' ?(\d+(?:\.\d+)?)'
                    r'(?:\s+to\s+' + _SIGN + r'(\d+(?:\.\d+)?))?(?!\w|\.\d)')


def _figure(written, unit):
    """(value, unit, decimal places) for a figure as written, scaled."""
    value = float(written)
    places = len(written.split('.')[1]) if '.' in written else 0
    if unit in SCALE:
        unit, factor = SCALE[unit]
        value *= factor
        places = max(0, places - len('%d' % factor) + 1)
    return round(value, 6), unit, places


# A link's target is a path: "0028-every-printed-part-on-the-owners-p2s.md"
# is not 2 s, nor "0006-8s-pack" 8 s.
_LINK_TARGET = re.compile(r'\]\([^)\s]*\)')


def _outside_links(text, found):
    """found, (start, ...) tuples, less those inside a link's target."""
    spans = [m.span() for m in _LINK_TARGET.finditer(text)]
    return [f for f in found if not any(a <= f[0] < b for a, b in spans)]


def figures_at(text):
    """figures() of text already normalised, each with where it starts, so
    a reader can look at the words around it: (start, value, unit, places).
    """
    found = []
    for m in _NUM.finditer(text):
        found.append((m.start(1), m.group(1), m.group(2)))
        found += [(at, written, m.group(2))
                  for at, written in _carried(text, m.start())]
    for m in _NONE.finditer(text):
        found += [(at, written, m.group(1))
                  for at, written in _carried(text, m.start())]
    for m in _COORD.finditer(text):
        found += [(m.start(g), m.group(g), m.group(1)) for g in (2, 3)
                  if m.group(g)]
    return [(at,) + _figure(written, unit)
            for at, written, unit in _outside_links(text, found)]


def figures(text):
    """Every (value, unit, decimal places) triple, at a common scale per unit.

    The places are kept because a document that writes 18.71 N.m where the
    script prints 18.7 is not stale, it is one digit finer - and telling that
    apart from 876 against 884 is the difference between a check worth running
    and a check people learn to ignore.

    A figure in a range or a list takes the unit written after its last one
    (_carried), and a coordinate takes its axis (_COORD). What this cannot
    read: a figure with no unit at all - a count, "22 foot bolts", which
    counts() reads instead - and a unit written only in a column header,
    which header_figures() reads in a script's output.
    """
    return [f[1:] for f in figures_at(_normalise(text))]


# A COUNT IS A FIGURE TOO: "161 fasteners", "27 joints", "54 M4 holes tapped",
# "Eight parts". It carries no unit, so the model could gain a joint and
# every document go on saying 27. counts() reads a whole number, or a number
# word up to twelve, before one of COUNT_NOUNS - with up to two words or a
# thread between, "8 M3 clearance holes" - as (start, n, noun); a hole that
# is tapped is a tap. A size is not a count: "26 mm holes", or a word that is
# a unit. A script prints a count the same way, or as a label and its
# number, "joints   27 recorded".
COUNT_NOUNS = ('joint', 'fastener', 'part', 'tap', 'hole', 'screw', 'sleeve',
               'washer', 'block')
_NUMBER_WORDS = ('one two three four five six seven eight nine ten eleven '
                 'twelve').split()
_COUNT = re.compile(
    r'(?<![\w.\-/])(?<![Dd]eck )(\d{1,3}|' + '|'.join(_NUMBER_WORDS) + r')'
    r'((?:\s+(?:M\d+(?:\.\d+)?|[a-z]+(?:-[a-z]+)?)){0,2}?)\s+'
    r'(' + '|'.join(COUNT_NOUNS) + r')s?\b(\s+tapped)?', re.I)
# A label in the plural and its number, "joints   27"; "plug cross joint
# 8 M4 x 8" names the bolts in one joint, not a count of joints.
_COUNT_LABEL = re.compile(
    r"^\s*(?:[\w'.]+ )*?(" + '|'.join(COUNT_NOUNS) + r")s\s{2,}(\d{1,3})"
    r"(?![.\d])", re.I | re.M)
# "54 x 3.3  M4 tapped": a hole table's row, its count, size and thread.
_COUNT_TAPPED = re.compile(r'(?<![\w.])(\d{1,3}) x (?:\d+(?:\.\d+)? +)?'
                           r'M\d+(?:\.\d+)? +tapped\b')


def counts(text):
    """Each count in a text, as (start, n, noun)."""
    text = _normalise(text)
    out = []
    for m in _COUNT.finditer(text):
        between = m.group(2).split()
        if any(w in UNITS or w.lower() in ('mm', 'deg') for w in between):
            continue                      # a size, "26 mm holes"
        noun = m.group(3).lower()
        if noun == 'hole' and ('tapped' in between or m.group(4)):
            noun = 'tap'
        written = m.group(1).lower()
        n = (_NUMBER_WORDS.index(written) + 1 if written in _NUMBER_WORDS
             else int(written))
        out.append((m.start(1), n, noun))
    out += [(m.start(2), int(m.group(2)), m.group(1).lower())
            for m in _COUNT_LABEL.finditer(text)]
    out += [(m.start(1), int(m.group(1)), 'tap')
            for m in _COUNT_TAPPED.finditer(text)]
    return _outside_links(text, out)


# A UNIT WRITTEN ONLY OVER A COLUMN. A script's table prints its units in a
# header - "aim deg   warning mm" - and its cells bare, so a document quoting
# a cell in prose, "148.2 mm", met nothing printed in mm and a slip to 152.2
# passed. header_figures() gives a bare cell the unit of the header column
# standing over it, in the up to three lines above its table; a header
# column is a run of words two spaces from the next, since a label like
# "end at full stroke X mm" is left-aligned and its numbers right-aligned.
# A unit after a number, "at 5.0 m/s2" or "cone 15 deg", names that number,
# not a column; and a unit of one letter is not read there, since "A" is
# layout A as often as amps.
_HEAD_UNITS = [u for u in UNITS if len(u) > 1]
_HEAD = re.compile(r'(?<![\w./])(?<!\d )(' + '|'.join(
    re.escape(u) for u in _HEAD_UNITS) + r')(?![\w/])')
_CELL = re.compile(r'(?<![\w.])[+\-]?(\d+(?:\.\d+)?)(?![\w.]|\.\d)')
_COLUMN = re.compile(r'\S+(?: \S+)*')
# How far a cell may stand outside its header column, in characters.
_SLACK = 2


def _is_data(line):
    """Whether a line of output is a table row: two or more numbers, and
    numbers for at least half its words."""
    words = line.split()
    numbers = [w for w in words if re.match(r'^[+\-]?\d+(?:\.\d+)?[,;:]?$', w)]
    return len(numbers) >= 2 and 2 * len(numbers) >= len(words)


def _columns(heads):
    """(start, end, unit) of each header column that names one unit. A
    ratio's header says so in words, "Times a head-on push", and its
    cells are x."""
    out = []
    for head in heads:
        for col in _COLUMN.finditer(head):
            units = set(_HEAD.findall(col.group(0)))
            if re.search(r'\b[Tt]imes\b', col.group(0)):
                units.add('x')
            if len(units) == 1:
                out.append((col.start(), col.end(), units.pop()))
    return out


def _header_cells(lines):
    """(line index, figure, the header's text) for each bare cell of a
    table, normalised lines in, under a header column that names its unit.
    A table's header is the lines since the last blank line or row."""
    above, heads = [], None
    for index, line in enumerate(lines):
        if not line.strip():
            above, heads = [], None
            continue
        if not _is_data(line):
            above = ([] if heads is not None else above)[-2:] + [line]
            heads = None
            continue
        if heads is None:
            heads = _columns(above)
        for m in _CELL.finditer(line):
            if _NUM.match(line, m.start(1)):
                continue                  # it carries its own unit
            units = set(u for a, b, u in heads
                        if a - _SLACK < m.end() and m.start() < b + _SLACK)
            if len(units) == 1:
                yield index, _figure(m.group(1), units.pop()), " ".join(above)


def header_figures(text):
    """The bare cells of a printed table, each with its column header's unit,
    as figures() gives them."""
    return [figure for _i, figure, _head in
            _header_cells(_normalise(text).splitlines())]


def printed_lines(output):
    """Every figure an output prints with a unit, and the words of the line
    that prints it - with its header's, for a table's cell - as
    [(value, unit, places, words)]. What attributes a figure in a document
    that cites several sources to the one that prints it."""
    lines = _normalise(output).splitlines()
    out = [(value, unit, places, _words(line))
           for line in lines for value, unit, places in figures(line)]
    out += [figure + (_words(lines[index] + " " + head),)
            for index, figure, head in _header_cells(lines)]
    return out


def _words(text):
    """Words distinctive enough to say two lines are about the same thing."""
    return set(w.lower() for w in _WORD.findall(text)) - _COMMON


def _numbers(text):
    """Every number in a line, bare or tagged, as {value: decimal places}."""
    out = {}
    for written in _BARE.findall(text):
        value = round(float(written), 6)
        out.setdefault(value, len(written.split('.')[1]) if '.' in written
                       else 0)
    return out


# A NUMBER IN A NAME IS NOT A QUOTE. The drift checks ask whether a figure a
# script stopped printing is still in a document, and on 2026-10-09 "33"
# was, in an ADR-0033 link, and "250" in the motor's name, ZLLG65ASM250:
# each had to be forced past. So a number in a link's target, one written
# with a leading zero, "0033", and one that ends a run of two or more
# letters, "ASM250" or "CiA301", is left out. One letter before a number
# still counts: Z86.5 is a coordinate, M16 a bolt, x1.5 a pitch.
_NAMED = re.compile(r'(?<=[A-Za-z]{2})\d|0\d')


def quoted_numbers(line):
    """_numbers() of a normalised line, less the numbers in a name."""
    spans = [m.span() for m in _LINK_TARGET.finditer(line)]
    out = {}
    for m in _BARE.finditer(line):
        if (_NAMED.match(line, m.start())
                or any(a <= m.start() < b for a, b in spans)):
            continue
        written = m.group(0)
        out.setdefault(round(float(written), 6),
                       len(written.split('.')[1]) if '.' in written else 0)
    return out


def table_rows(text):
    """Each markdown table row of a document, as (row text, {value: places}).

    A table puts its units in the column header rather than beside each value,
    so figures() never sees its cells and nothing checked them. The cost was
    not theoretical: print-plan.md carried `280 x 280 x 640` for a part whose
    script prints 642, fall-case.md's whole stopping-distance table was a
    generation behind, and this check called both documents ok.
    """
    for line in _normalise(text).splitlines():
        row = line.strip()
        if _ROW.match(row) and not _SEP.match(row):
            nums = _numbers(row)
            if nums:
                yield row, nums


def row_misses(output, doc, anywhere):
    """Table cells that drifted, matched a ROW at a time rather than a cell.

    Checking a bare cell against every bare number the script printed does not
    work, and the first attempt showed why: with no unit to narrow it the
    candidate pool is the whole output, and in a table of coordinates every
    cell is within 8 % of something. It produced 33 flags for about 5 real
    ones - the same failure as demanding that every number appear, one level
    down.

    A row is the unit that carries meaning. A document's table row is almost
    always a transcription of one line the script prints, so the test is
    whether it still transcribes it: find the line this row shares the most
    with, and any figure in the row that is missing from it but close to
    something in it has drifted. The neighbours that still match are what make
    it evidence rather than coincidence.
    """
    lines = [(_numbers(l), _words(l)) for l in _normalise(output).splitlines()]
    lines = [(n, w) for n, w in lines if n]

    found = set()
    for row, nums in table_rows(doc):
        if len(nums) < MIN_ROW_MATCH:
            continue
        row_words = _words(row)
        best, score = None, 0
        for line, line_words in lines:
            n = len(set(nums) & set(line))
            # A shared NAME is the stronger evidence. TowerShell's row shares
            # one number with its output line - 280, written twice - and would
            # never have paired on figures alone; the label is what says they
            # are the same row, and 640 against 642 is what it then found.
            if n and (row_words & line_words):
                n += MIN_ROW_MATCH
            if n > score:
                best, score = line, n
        if score < MIN_ROW_MATCH:
            continue                      # not a transcription of any line
        for value, places in nums.items():
            if value in best or value in anywhere:
                continue                  # still right
            # A row often merges two lines of output - base-envelope.md puts
            # "115 x 85 plate" and its "-90.4 mm" clearance in one row where
            # the script prints them apart. So the ROW only narrows the
            # candidates; what exonerates a figure is being printed AT ALL.
            if any(_same_figure(value, places, p, pl)
                   for p, pl in list(best.items()) + list(anywhere.items())):
                continue                  # the same figure, written finer
            near = [p for p in best
                    if p and abs(value - p) / abs(p) <= TOLERANCE]
            if near:
                found.add((value, '', min(near, key=lambda p: abs(value - p))))
    return found

def _cells(row):
    """A table row split into its label and the rest.

    The label is a NAME and its numbers are part of the name, not figures the
    row transcribes: "6 mm, bolts at +-55", "15 %", "Beelink SER5 Pro",
    "Spine - now 120 mm wide". Counted across the checked documents on
    2026-09-20, 206 of the 1404 table figures come from a label and from
    nowhere else in its row.
    """
    parts = row.strip().strip('|').split('|')
    return parts[0].strip(), parts[1:]


def dead_rows(output, doc):
    """Table rows with not one figure the script prints ANYWHERE.

    row_misses pairs a row with the line it shares the most with, and a shared
    FIGURE is what starts that pairing: the name bonus is gated on already
    having one. Ungating it was measured on 2026-09-20 and is worse - a "Two
    casters" row pairs with the "four casters" line and its figures are
    reported against the wrong quantity, ten flags for two real ones.

    So a row whose figures have ALL drifted shares nothing with its own line,
    scores zero, and is skipped. The check goes blind exactly when the whole
    row is wrong.

    IT CAUGHT NOTHING THE DAY IT WAS ADDED, and that is worth writing down.
    The two documents whose tables ARE wholly behind their scripts -
    mass-audit.md's capped table, fifteen cells, and caster-stability.md's
    legacy comparison - are both in HISTORICAL, kept as records on purpose,
    so nothing reaches them. Every one of the four rows this finds in a
    checked document is legitimate and waived below. The gap is real and the
    guard is prospective; a guard that has never fired is also a guard whose
    only evidence is its break test, which is in git history.

    Absence per FIGURE is pure noise; the first version of this check made 300
    flags that way. Per ROW it is a different claim, because a transcription
    of a line of output shares SOMETHING with it. A row of five figures with
    not one of them printed anywhere either transcribes nothing - an input
    table, a vendor comparison, a figure from another study - or transcribed
    an older run. Which one it is cannot be computed, so this names the row
    and DEAD_OK carries the reason when the answer is the first.

    Measured across the studies before it was added: 14 rows, against 1404
    table figures and the 175 of them that reach no per-figure test at all.

    The pool here is EVERY number the output contains, not the `bare` one
    row_misses uses. That drops integers under ten because a lone 5 in
    program output is a count rather than evidence - but exoneration runs the
    other way, and any printed number at all is enough to say the row
    transcribes something.

    AND ONLY THE DATA CELLS COUNT. A number in the row's LABEL is part of its
    name - it is printed because the script names the same thing, not because
    the row still transcribes it - so letting it exonerate the row hands every
    labelled row a free pass. Four rows were shielded that way on 2026-09-20
    and two of them were really stale: caster-dropout-fixing.md's 15 % and
    30 % rows, six figures about 2 % behind a robot that went from 248 N to
    252 N, with the 50 % row beside them corrected and these two left. Their
    cells carry units and the script prints that table columnar, with the
    units in the header - so the per-unit path could not see them either.
    """
    anywhere = printed_anywhere(output)
    for row, _nums in table_rows(doc):
        label, rest = _cells(row)
        body = {}
        for cell in rest:
            body.update(_numbers(cell))
        if len(body) < MIN_ROW_MATCH:
            continue                      # one figure is not a transcription
        if any(is_printed(value, places, anywhere)
               for value, places in body.items()):
            continue
        yield label, row, sorted(body)


def printed_anywhere(output):
    """Every number the output contains, bare or tagged, as {value: places}."""
    anywhere = {}
    for line in _normalise(output).splitlines():
        for value, places in _numbers(line).items():
            anywhere.setdefault(value, places)
    return anywhere


def is_printed(value, places, anywhere, finer=True):
    """Printed exactly, or the same figure written to other decimals.

    finer=False refuses a figure written to MORE decimals than the one it
    matches. A document may round what a run printed, but digits the run
    never printed did not come from it.
    """
    return value in anywhere or any(
        (finer or pl > places) and _same_figure(value, places, p, pl)
        for p, pl in anywhere.items())


def unprinted_cells(output, doc):
    """Every number in a table row that the output prints nowhere at all.

    As (line number, value, the row as written). No pairing and no tolerance,
    so it sees what row_misses cannot: a cell moved further than 8 %, or a
    row whose every figure moved. build-layout-v3.md's guard table could have
    its 11.88 turned to 12.88, 8.4 % off, and pass.

    NOT FOR THE STUDIES, for the reason this file opens with: absence is
    noise in a document that carries inputs, vendor data and figures from
    elsewhere. Measured 2026-10-08, 54 of the studies' 2637 table cells are
    printed nowhere, 30 of them vent-options.md's input table. A BUILD
    document's table is another thing - each row transcribes the build's
    recording - and on the same day all 974 numbers in their rows, labels
    included, were printed in it EXACTLY. check-build-scripts.py holds those
    to this.

    So a cell may round what is printed and may not be finer than it. The
    rounding allowance the studies need only hid things here: a tyre's 6.24
    turned to 6.42 passed on the 6.4 m/s2 the recording prints elsewhere.
    """
    anywhere = printed_anywhere(output)
    for number, line in enumerate(doc.splitlines(), 1):
        row = _normalise(line).strip()
        if not _ROW.match(row) or _SEP.match(row):
            continue
        for value, places in sorted(_numbers(row).items()):
            if not is_printed(value, places, anywhere, finer=False):
                yield number, value, line.strip()


def unprinted_coordinates(output, doc):
    """Every coordinate in a document's prose that the output prints
    nowhere, as (line number, value, axis) - unprinted_cells() for the
    positions a build document writes outside its tables. A coordinate's
    near-miss band is 3 %, so the notch's Z 109.84 written 119.84 would
    pass it; on 2026-10-09 all 126 coordinates in build-layout-v3.md were
    printed in its recording exactly. A table row is left to
    unprinted_cells()."""
    anywhere = printed_anywhere(output)
    for number, line in enumerate(doc.splitlines(), 1):
        if _ROW.match(_normalise(line).strip()):
            continue
        for value, unit, places in figures(line):
            if unit in AXES and not is_printed(value, places, anywhere,
                                               finer=False):
                yield number, value, unit


# A bolt's designation, "M6 x 20": its diameter and its length. A thread's
# pitch, "M16 x 1.5", is not one, so a length is a whole number of 4 or more.
_BOLT = re.compile(r'(?<![A-Za-z0-9])M(\d+)\s*x\s*(\d+)(?!\d|\.\d)')


def bolts(text):
    """Each bolt designation, as (line number, (diameter, length), line).

    None of the figure rules holds a bolt's length: "M6 x 20" reads as a 6x
    margin and a bare 20. A designation the source never prints is a bolt
    the document made up or kept from an older run. It cannot see a length
    swapped for another the source does print - M6 x 20 for the M6 x 25 the
    build names as the bolt it rejected - and nothing here can.
    """
    for number, line in enumerate(text.splitlines(), 1):
        for d, length in _BOLT.findall(_normalise(line)):
            if int(length) >= 4:
                yield number, (int(d), int(length)), line.strip()


def _nearest(value, near, bare):
    """The printed figure to offer as the counterpart.

    Not simply the nearest one carrying the same unit. A columnar table prints
    its units in the header, so the real counterpart is often bare: deck-load's
    299 MPa cell is printed as a bare 299, and offering the nearest TAGGED
    value instead gave 276 - the 6061 yield, a wrong answer that reads exactly
    like a right one, and one that would have been pasted into the document.
    """
    best = min(near, key=lambda p: abs(value - p))
    closer = [p for p in bare
              if abs(value - p) < abs(value - best)
              and p and abs(value - p) / abs(p) <= TOLERANCE]
    return min(closer, key=lambda p: abs(value - p)) if closer else best


def _same_figure(a, places_a, b, places_b):
    """Is one of these just the other written to fewer decimals?

    Only when the shorter form keeps a decimal place. Without that guard, 46.6
    would pass as 47 and 3.9 as 4 - which is exactly the staleness this looks
    for, hidden by the rounding rule meant to quiet the noise.
    """
    if places_a == places_b:
        return False
    if places_a > places_b:
        a, places_a, b, places_b = b, places_b, a, places_a
    return places_a >= 1 and round(b, places_a) == round(a, places_a)


# A SMALL MARGIN moves by more than TOLERANCE in one step of its last digit:
# 0.8 against 0.9 is 12 %. So a figure under SMALL written to one decimal is
# held to the printed figures of its unit written the same way: one within
# SMALL_STEP of it that it does not equal makes it suspect. The tolerance is
# NOT widened: this reaches only figures under 2 with one decimal. Measured
# when it went in, a 0.1 slip of each such figure the studies' documents get
# right was caught 32 times in 154 by the tolerance alone and 96 with this,
# and it flagged nothing on the documents as they stood, studies' or
# cross-cutting.
SMALL = 2.0
SMALL_STEP = 0.2


def small_near(value, places, same_unit):
    """Printed figures of the same unit a small one-decimal figure is near."""
    if value >= SMALL or places != 1:
        return []
    return [p for p, pl in same_unit.items()
            if pl == 1 and 0 < abs(value - p) <= SMALL_STEP + 1e-9]


# A COORDINATE'S OWN TOLERANCE. Different features stand a few per cent
# apart on an axis - deck 1's top at Z 136, the lid's bolts at Z 145 - and
# a document quotes positions the output never prints, so at 8 % those met
# each other. At 3 %, or 3 mm where that is more, a coordinate is still held
# to the slips a reviewer made: the band's notch at Z 98.1 written 96.1, a
# sensor's Y 89 written 86. The 3 mm floor added no flag on the documents.
COORD_TOLERANCE = 0.03
COORD_STEP = 3.0
AXES = ('X', 'Y', 'Z')


def near(value, places, unit, same_unit):
    """Printed figures of the same unit that a figure is a near miss of."""
    if unit in AXES:
        return [p for p in same_unit if p and abs(value - p) <= max(
            COORD_TOLERANCE * abs(p), COORD_STEP)]
    return ([p for p in same_unit if p and abs(value - p) / abs(p) <= TOLERANCE]
            + small_near(value, places, same_unit))


def printed_figures(output):
    """What an output prints with a unit, as {unit: {value: places}}: its
    tagged figures and coordinates, and the cells under a header's unit."""
    printed = {}
    for value, unit, places, _words in printed_lines(output):
        printed.setdefault(unit, {}).setdefault(value, places)
    return printed


def bare_figures(output):
    """Every distinctive number an output prints, its unit aside, as
    {value: places}: what the near-miss rule takes as printed whatever unit
    it carries.

    A columnar table puts its units in the header, and prose writes "12.5
    per side". Only distinctive ones count - a bare SINGLE-DIGIT integer in
    program output is usually a count, an index or a section number, so its
    appearance is not evidence. Ten is where that stops being true and is
    the lowest bar that still catches the 9x box-wall margin: at 1 the
    regression finds ten of its eleven.
    """
    bare = {}
    for written in _BARE.findall(_normalise(output)):
        value = float(written)
        if value >= 10 or value != int(value):
            bare.setdefault(round(value, 6),
                            len(written.split('.')[1]) if '.' in written else 0)
    return bare


def untagged_figures(output):
    """What an output prints with no unit and no axis beside it, as
    {value: places}: bare_figures() less every number figures() reads with
    a unit, so "5.2 %" does not vouch for a document's 5.2 g."""
    out = {}
    for line in _normalise(output).splitlines():
        tagged = set(at for at, _v, _u, _p in figures_at(line))
        for m in _BARE.finditer(line):
            value = float(m.group(0))
            if m.start() not in tagged and (value >= 10 or value != int(value)):
                out.setdefault(round(value, 6), len(m.group(0).split('.')[1])
                               if '.' in m.group(0) else 0)
    return out


def misses(figures_, printed, bare):
    """(value, unit, nearest printed) for each figure that looks like an
    older run of what printed and bare hold. A figure is reported once,
    under the first unit it is read with: "Z 98.1 mm" is one figure."""
    found, seen = [], set()
    for value, unit, places in figures_:
        same_unit = printed.get(unit)
        if not same_unit or value in same_unit or value in seen:
            continue                      # never printed, or printed exactly
        if value in bare:
            continue                      # printed, just without its unit
        if any(_same_figure(value, places, p, pl)
               for p, pl in same_unit.items()):
            continue                      # the same figure, written finer
        close = near(value, places, unit, same_unit)
        if close:
            seen.add(value)
            found.append((value, unit, _nearest(value, close, bare)))
    return found


def near_misses(output, doc):
    """Document figures that look like an older run of the same script."""
    bare = bare_figures(output)
    found = set(misses(figures(doc), printed_figures(output), bare))

    # And the table cells, row by row - see row_misses for why a cell on its
    # own cannot be judged. Anything already flagged with its unit is dropped:
    # the same drift found twice is one defect, and the unit is the better
    # half of the report.
    seen = set(v for v, _u, _p in found)
    for value, unit, printed_value in row_misses(output, doc, bare):
        if value not in seen:
            found.add((value, unit, printed_value))
    return sorted(found)


def run(script):
    """The study's own output, stdout and stderr together.

    No bytecode. A .pyc is validated on (mtime, size) at one-second
    resolution, and the way this repo proves a wiring is to change one number
    in params.py and re-run - an edit like 265.0 -> 365.0 that leaves the file
    exactly the same SIZE. Two runs inside the same second then read the old
    values from cache and the break test passes while proving nothing, which
    is how drive-check.py's params wiring first appeared not to be wired at
    all on 2026-09-19. check-build-scripts.py already ran its subprocesses
    this way.
    """
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    done = subprocess.run([sys.executable, script], capture_output=True,
                          text=True, encoding='utf-8', errors='replace',
                          cwd=paths.ROOT, env=env)
    return done.stdout + done.stderr, done.returncode


def pairs(names):
    """Each study script that has a document beside it."""
    if names:
        found = [(paths.study(n + '.py'), paths.study(n + '.md'))
                 for n in names]
    else:
        found = [(p, p[:-3] + '.md') for p in sorted(glob.glob(
            paths.study('*.py'))) if os.path.exists(p[:-3] + '.md')]
    return [(s, d) for s, d in found if os.path.exists(s)]


def hold(name, output, text, used, waived_rows):
    """Print one document against its script's output; (figures to
    resolve, rows transcribing nothing)."""
    dead = 0
    # A row that transcribes NOTHING is reported on its own, because
    # there is no line to compare it against and so nothing to name as
    # the right value. It says which row; the reader runs the script.
    for label, row, values in dead_rows(output, text):
        if (name, label) in DEAD_OK:
            waived_rows.add((name, label))
            continue
        dead += 1
        print("%-32s ROW TRANSCRIBES NOTHING" % name)
        print("     %s"
              % row.strip()[:110].encode("ascii", "replace").decode())
        print("     not one of %s is printed anywhere"
              % ", ".join(_plain(v) for v in values))

    flags = near_misses(output, text)
    loud = []
    for value, unit, printed in flags:
        if (name, value, unit) in WAIVED:
            used.add((name, value, unit))
        else:
            loud.append((value, unit, printed))

    if not loud:
        print("%-32s ok%s" % (name, "" if not flags else
                              "  (%d waived)" % len(flags)))
        return 0, dead

    print("%-32s %d SUSPECT" % (name, len(loud)))
    for value, unit, printed in loud:
        print("     doc %-11s %-6s script prints %s"
              % (_plain(value), unit, _plain(printed)))
        # The line matters as much as the figure. These arrive in table
        # rows, and a neighbour in the same row that happens to match some
        # other line of the output exactly will not be flagged on its own.
        for line in _lines_with(text, value, unit)[:2]:
            # ASCII because a cp1252 console raises on the first emoji,
            # and every document here is full of them. Latent until
            # check-cited-figures.py hit it on 2026-09-20.
            print("       | %s"
                  % line[:110].encode("ascii", "replace").decode())
    return len(loud), dead


def _sim():
    """sim_recordings.py, for what a sim document is held to."""
    spec = importlib.util.spec_from_file_location(
        "sim_recordings", os.path.join(paths.CHECKS, "sim_recordings.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sim_pairs(names, sim):
    """Each sim document held as a study's is, that exists, by (name on the
    command line, path, layout): v3's, sim/NAME, to its test's v3
    recordings, and v2's records, sim/v2/NAME, to its test's v2 one, since
    a test takes minutes."""
    found = [("sim/" + d, d, "v3") for d in sim.STUDY_DOCS]
    found += [("sim/v2/" + d, d, "v2") for d in sim.record_docs()]
    return [(label, sim.doc_path(d), layout) for label, d, layout in found
            if os.path.exists(sim.doc_path(d))
            and (not names or label in names)]


def sim_output(sim, label, layout):
    """(output, None) that a sim document is held to, or ("", why)."""
    test = label.split("/")[-1]
    if layout == "v3":
        return sim.doc_output(test)
    text = sim.recorded(test, layout)
    if text is None:
        return "", "chassis/sim/%s.md is held to %s, not recorded - %s" % (
            test, label, sim.command(test, layout))
    return text, None


def main(names):
    unwaived, dead, used, waived_rows = 0, 0, set(), set()
    sim = _sim()
    studies = [n for n in names if not n.startswith("sim/")]
    checked = pairs(studies) if studies or not names else []
    for script, doc_path in checked:
        name = os.path.basename(doc_path)
        if name in HISTORICAL:
            print("%-32s record  (not held to its script)" % name)
            continue
        output, code = run(script)
        if code != 0:
            print("%-32s SCRIPT FAILED (exit %d)" % (name, code))
            unwaived += 1
            continue
        text = io.open(doc_path, encoding='utf-8').read()
        loud, rows = hold(name, output, text, used, waived_rows)
        unwaived += loud
        dead += rows

    held_sim = sim_pairs(names, sim)
    for label, doc_path, layout in held_sim:
        name = os.path.basename(doc_path)
        output, why = sim_output(sim, label, layout)
        if why:
            print("%-32s NO RECORDING - %s" % (name, why))
            unwaived += 1
            continue
        text = sim.read(doc_path)
        loud, rows = hold(name, output, text, used, waived_rows)
        unwaived += loud
        dead += rows

    # A waiver that no longer matches anything is either a figure somebody
    # fixed or one that moved again. Either way it is now cover for nothing,
    # and saying so is what stops the table rotting.
    seen = set(os.path.basename(d) for _, d in checked)
    seen |= set(os.path.basename(d) for _, d, _layout in held_sim)
    rotten = [k for k in sorted(WAIVED) if k[0] in seen and k not in used]
    rotten += [k for k in sorted(DEAD_OK)
               if k[0] in seen and k not in waived_rows]
    if rotten:
        print("\n%d waiver(s) match nothing any more:" % len(rotten))
        for key in rotten:
            print("     %-32s %s" % (key[0], " ".join(
                _plain(p) if isinstance(p, float) else str(p)
                for p in key[1:])))

    # Anything in studies/ without a partner is unchecked and silent.
    lonely = unpaired() if not names else []
    if lonely:
        print("\n%d file(s) in studies/ have no partner:" % len(lonely))
        for note in lonely:
            print("     %s" % note)

    # A waiver's REASON is a claim too. The checkable ones get run.
    stale = waiver_faults() if not names else []
    if stale:
        print("\n%d waiver(s) rest on a claim that is no longer true:"
              % len(stale))
        for note in stale:
            print("     %s" % note)

    if not names:
        print("\n  build/ is outside THIS check: its scripts need FreeCAD.")
        print("  A build script's document is held to its recording rather")
        print("  than to a live run - see check-build-scripts.py's")
        print("  document_faults(): build-layout.md and build-layout-v2.md")
        print("  for the frozen v1 and v2, build-layout-v3.md for the model.")
        print("  sim/'s tests take minutes, so its documents are held to")
        print("  their recordings: overhang.md and v2's records here, and")
        print("  v3-in-the-sim.md by check-cited-figures.py.")

    trouble = []
    if unwaived:
        trouble.append("%d figure(s) to resolve" % unwaived)
    if dead:
        trouble.append("%d row(s) transcribing nothing" % dead)
    print("\n%s" % (", ".join(trouble) if trouble
                    else "all documents match their scripts"))
    return 1 if unwaived or dead or rotten or stale or lonely else 0


def _plain(value):
    """The number as a person writes it: 884, not 884.0."""
    return ("%d" % value) if float(value).is_integer() else ("%g" % value)


def _lines_with(text, value, unit):
    """The document's own lines carrying this figure, for the reader to judge."""
    hits = []
    for line in text.splitlines():
        if unit:
            hit = any(u == unit and abs(v - value) < 1e-6
                      for v, u, _ in figures(line))
        else:
            row = _normalise(line).strip()
            hit = bool(_ROW.match(row) and not _SEP.match(row)
                       and any(abs(v - value) < 1e-6 for v in _numbers(row)))
        if hit:
            hits.append(line.strip().encode('ascii', 'replace').decode('ascii'))
    return hits


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
