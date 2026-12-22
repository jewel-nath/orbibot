"""Hold the cross-cutting documents to params.py's copied-back values.

check-doc-figures.py pairs a study with its own script. That leaves out every
document which summarises the whole robot rather than one study - README.md,
the baseline, the design plan - and those are the documents a reader starts
from. Nothing checked them, and on 2026-09-18 that cost real work twice in one
day: README.md still said 24.98 kg / CG 280.6 and current-baseline.md still
said 159.1 N.m after a cascade had moved all three. Both were found by grepping
for the old number, which only works when you already know what it was.

WHAT IS CHECKED IS params.COPIED, NOT THE STUDIES' WHOLE OUTPUT. Matching these
documents against every figure thirteen studies print does not work: that pool
is about two thousand numbers, so almost anything is within tolerance of
something, and the first attempt flagged 85 figures of which perhaps a quarter
were real. params.COPIED is fifteen values - and they are exactly the ones that
move when geometry moves, which is what makes a summary document go stale.

TWO DISTINCT VALUES ON A LINE, NOT ONE. Even fifteen is too many to match on
unit alone, because mm is the unit of almost everything: PACK_W at 132.5 sits
within 8 % of a 130 mm deck height and a 133 mm caster, and PACKED_MARGIN at
174.7 within 8 % of a 173 mm tyre. On its own a figure cannot be told from its
neighbours. A line that carries TWO of them can: these documents quote the
robot in clusters - "25.2 kg, CG Z 266.7 mm, CG X +14.8 mm" - and a lone number
that happens to land near one parameter does not.

A RECORD IS NOT A DEFECT. These documents quote superseded figures on purpose,
and they say so: an arrow, "was", "until", "two generations behind". Those
lines are skipped. What is deliberate but unmarked goes in WAIVED with its
reason, the same way check-doc-figures.py handles its own.

An ADR is checked only where it changed since the last commit. It records the
state a decision was taken on, so holding it to today's numbers would be asking
it to stop being a record; but a new ADR, or an amendment for today's model,
speaks for today (check-cited-figures.changed_lines). A sim document that
check-doc-figures.py holds to its own recording is read for its prose only:
the output it pastes is that check's (prose()). brief.md is not checked at
all. A document about a FROZEN layout is held to that layout's snapshot of
params.py instead (paths.FROZEN_DOCS): the live values move on without it,
and the other guards hold it to its frozen build. A figure another document
quotes from v2's sim records, beside a link to one or in v3's sim document
in a table's column or row for B or v2, is the record's, and
check-cited-figures.py holds it to v2's recordings, not this to today's.

Standalone: imports no CAD, builds nothing. Exits non-zero on anything
unwaived.
"""

import glob
import importlib.util
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
import params as P

# The parsing is check-doc-figures.py's and should stay one implementation:
# the two checks have to agree about what a figure IS. importlib because the
# repo's scripts are kebab-case and import cannot take a hyphen.
_spec = importlib.util.spec_from_file_location(
    "check_doc_figures", os.path.join(paths.CHECKS, "check-doc-figures.py"))
_cdf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_cdf)
# And check-cited-figures.py's, for which lines of an ADR are new.
_spec = importlib.util.spec_from_file_location(
    "check_cited_figures", os.path.join(paths.CHECKS,
                                        "check-cited-figures.py"))
_ccf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ccf)

TOLERANCE = _cdf.TOLERANCE
MIN_DISTINCT = 2

# A line quoting history on purpose: check-doc-figures.RECORD.
RECORD = _cdf.RECORD

# Documents that are records by their nature, not summaries of today.
# output/ holds the approved concept images and their prompt notes -
# records in the same way the ADRs are, not a summary of today. .claude/
# holds the agents' rules and their git worktrees, copies of the repo that
# record-build.py's listing skips too.
SKIP = ('assets', 'output', 'node_modules', '.git', '.claude')
SKIP_FILES = {
    'brief.md': "the original request, kept unchanged on purpose",
    'CLAUDE.md': "working conventions, not figures",
    'MEMORY.md': "not part of the repo's documentation",
}

# Flags that are deliberate. Keyed (document, value, unit) -> why, exactly as
# check-doc-figures.py does it, and for the same reason: a bare exemption list
# is somewhere to hide a stale number.
WAIVED = {
    # Not records - genuine collisions the lid created by moving the CG.
    # components.md needed a SKIRT_FLANGE waiver here for one run on
    # 2026-09-22 and stopped needing it in the same change: its row
    # names the seat now, and the sentence the 15 sat in moved.
    ('chassis/sim/rear-drive.md', 27.29, 'kg'):
        "layout A's own mass - v2's parts with the motors moved back and the "
        "rear casters gone - which rear-drive.py prints, not v2's ROBOT_KG.",
    ('chassis/sim/rear-drive.md', 252.5, 'mm'):
        "layout A's own CG height, which rear-drive.py prints, not v2's.",
    ('chassis/sim/rear-drive.md', 27.89, 'kg'):
        "layout B's own mass, its grown rear included, which rear-drive.py "
        "prints, not v2's ROBOT_KG.",
    ('chassis/sim/rear-drive.md', 250.5, 'mm'):
        "layout B's own CG height, which rear-drive.py prints, not v2's.",
}


def snapshot_params(version):
    """A frozen layout's params.py, loaded under a name of its own."""
    spec = importlib.util.spec_from_file_location(
        "_%s_params" % version, paths.frozen_params(version))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def documents():
    """Every active document that no study script already accounts for."""
    out = []
    for path in sorted(glob.glob('**/*.md', root_dir=paths.WORKSPACE,
                                 recursive=True)):
        parts = path.replace('\\', '/').split('/')
        if any(p in SKIP for p in parts) or parts[-1] in SKIP_FILES:
            continue
        if os.path.dirname(path).replace('\\', '/').endswith('chassis/studies'):
            continue                      # check-doc-figures.py owns these
        out.append(path.replace('\\', '/'))
    return out


def _places(value):
    """How many decimals params.py stores this value to."""
    text = '%g' % value
    return len(text.split('.')[1]) if '.' in text else 0


def pool(params=P):
    """The copied-back values, grouped by unit, as {unit: {value: name}}."""
    out = {}
    for name, unit in params.COPIED.items():
        out.setdefault(unit, {})[round(float(getattr(params, name)), 6)] = name
    return out


def near_misses(text, by_unit, headers=None):
    """Figures on a line that look like an older copy of two shared values.

    A figure the frozen record vouches for - beside a link to one of v2's
    sim records, or in a column or row of a table under headers, {line
    index: its header row}, that quotes the record - is the record's, not a
    claim on today's params, and is left to check-cited-figures.py."""
    found = []
    for index, raw in enumerate(text.splitlines()):
        if RECORD.search(raw):
            continue
        hits = []
        line = _cdf._normalise(raw)
        figures = _cdf.figures_at(line)
        quoted = _ccf.record_figures(line, figures, (headers or {}).get(index))
        for value, unit, places in [f[1:] for f in figures
                                    if f[0] not in quoted]:
            values = by_unit.get(unit)
            if not values or value in values:
                continue                  # not a shared unit, or still right
            if any(_cdf._same_figure(value, places, v, _places(v))
                   for v in values):
                continue                  # the same figure, written finer
            near = [v for v in values
                    if abs(value - v) / abs(v) <= TOLERANCE]
            if near:
                best = min(near, key=lambda v: abs(value - v))
                hits.append((value, unit, best, values[best], raw.strip()))
        # Two DISTINCT parameters, not two figures near the same one: 128 and
        # 130 both land near PACK_W and neither is a pack dimension.
        if len(set(h[3] for h in hits)) >= MIN_DISTINCT:
            found.extend(hits)
    return found


# A STEP'S HEADLINE VALUES ARE HELD ONE AT A TIME. A value of params.COPIED
# is held only on a line carrying a second, and the step v3.7 put four
# values into every summary on their own: a reviewer made the passage 583
# mm and the cliff warning 152.2 and nothing read either. Each is held where
# the words that name it stand beside it - inside BEFORE characters ahead
# of the figure or AFTER behind it - and a figure of its unit there must be
# one of the values it may take, or far from all of them, past BAND. The
# passage's 600 is the target it is held under. The cone's band is wider
# because its slips are whole degrees: 15 written 12 is 20 % off.
def headlines(params=P):
    """{name: (units, values, words, BEFORE, AFTER, BAND)} for the headline
    values a params module defines; a frozen layout's snapshot has none."""
    if not hasattr(params, 'CLIFF_CONE_MAX'):
        return {}
    return {
        'CLIFF_CONE_MAX': (('deg',), [params.CLIFF_CONE_MAX], r'\bcone\b',
                           30, 0, 0.25),
        'passage_width()': (('mm',), [params.passage_width()[0],
                                      params.PASSAGE_MAX],
                            r'\bwide\b|\bpassage\b', 25, 12, TOLERANCE),
        'cliff_warning()': (('mm',), [params.cliff_warning(a) for a in
                                      (0.0,) + tuple(params.CLIFF_AIM)
                                      + (sum(params.CLIFF_AIM) / 2.0,)],
                            r'\bwarning\b|ahead of the front contact',
                            40, 30, TOLERANCE),
        'band_notch_z()': (('Z', 'mm'), [params.band_notch_z(a)
                                         for a in params.CLIFF_AIM],
                           r'\bnotch|bottom edge', 60, 60, TOLERANCE),
    }


def headline_misses(text, held):
    """(value, unit, nearest allowed, name, line) for each figure that its
    headline's words stand beside, near one of its values and none of them.
    A bare decimal there counts too, since a list writes its unit once:
    "148.2 mm ahead of the front contact patch, 160.1 at 20 deg". A figure
    whose clause, within its line, quotes history on purpose is skipped:
    near_misses() skips the whole line, but a table row is one line, and
    "until" in its last cell is not about its first.
    """
    found = []
    text = _cdf._normalise(text)
    tagged = _cdf.figures_at(text)
    starts = set(at for at, _v, _u, _p in tagged)
    bare = [(m.start(), float(m.group(0)), None, len(m.group(0).split('.')[1]))
            for m in _cdf._BARE.finditer(text)
            if '.' in m.group(0) and m.start() not in starts]
    for at, value, unit, places in tagged + bare:
        line_start = text.rfind('\n', 0, at) + 1
        line_end = text.find('\n', at)
        line_end = line_end if line_end >= 0 else len(text)
        start, end = _ccf.clause(text, at)
        if RECORD.search(text[max(start, line_start):min(end, line_end)]):
            continue
        line = text[line_start:line_end]
        for name, (units, values, words, before, after, band) in held.items():
            if unit is not None and unit not in units:
                continue
            if not re.search(words, text[max(0, at - before):at + after
                                         + len(_cdf._plain(value)) + 4]):
                continue
            values = [round(v, 6) for v in values]
            if value in values or any(_cdf._same_figure(
                    value, places, v, _places(v)) for v in values):
                continue
            near = [v for v in values if abs(value - v) / abs(v) <= band]
            if near:
                best = min(near, key=lambda v: abs(value - v))
                found.append((value, unit or units[0], best, name,
                              line.strip()))
    return found


# THE SIM'S GATES ARE HELD BY THEIR WORDS TOO. The summaries quote a few of
# v3's sim figures as limits - its hardest stop, the cliff speeds, what the
# tilt-stop must do - and the other guards hold a figure only to everything
# the sim's recordings print, so a gate moved onto another printed figure
# passed: the hardest stop 2.85 written as the softness sweep's 2.88, the
# tilt-stop's 38.3 deg as 39.3 or as 47.0. Each gate is the lines of a v3
# recording its own words find, and it may take any number those lines
# print, read afresh from the recording, so a re-run that moves a gate moves
# what it holds. In a document, the first figure of each of its units after
# the gate's words, within REACH characters and its sentence, or in a cell
# under a header cell carrying them, must be one of those numbers; a later
# one there only must not be a near miss of one, inside REST. A recording
# that no longer prints a gate's words is a fault, not a gate holding
# nothing.
SIM_GATES = {
    # name: (test, its recording's words, units, the documents' words,
    #        REACH, REST)
    "the sim's hardest stop": (
        "accel-brake", r"hardest stop from", ('m/s2', 'mm', 'm/s'),
        r"\bhardest\b|\bsim(?:'s tyres)? stops?\b|\bstop in the sim\b",
        70, None),
    "params.SIM_STOP_A": (
        "accel-brake", r"\bSIM_STOP_A\b", ('m/s2', 'm/s'), r"\bSIM_STOP_A\b",
        40, None),
    "the cliff speeds": (
        "accel-brake", r"ends inside the warning from", ('m/s',),
        r"\bends? inside\b", 60, TOLERANCE),
    "the tilt-stop's limits": (
        "overhang", r"must act by", ('deg', 's'), r"\bacts? by\b",
        140, TOLERANCE),
    "the heights past its balance": (
        "overhang", r"past its balance for", ('mm',),
        r"\bedge (?:anywhere )?from\b|\bpast its balance\b", 80, TOLERANCE),
    "the desk's edge": (
        "overhang", r"desk's edge", ('mm', 's'), r"\bdesk(?:'s)? edge\b",
        120, TOLERANCE),
}

# Where a gate's words stop reaching: the end of a sentence or a clause, a
# table row's end or a new item.
_BREAK = re.compile(r"[;%s]|\.(?=\s|$)|\n(?=\s*(?:\||[-*+] |#|\n|$))"
                    % chr(0x2014))


def sim_gates():
    """({name: (units, {number: places}, words, REACH, REST)}, faults): the
    numbers each of SIM_GATES may take, from the v3 recording it names, and
    why a gate holds nothing."""
    sim = _ccf.sim
    gates, faults = {}, []
    for name, (test, key, units, words, reach, rest) in sorted(
            SIM_GATES.items()):
        text = sim.recorded(test, "v3")
        if text is None:
            faults.append("%s: sim/%s is not recorded - %s"
                          % (name, test, sim.command(test, "v3")))
            continue
        lines = [line for line in _cdf._normalise(text).splitlines()
                 if re.search(key, line)]
        if not lines:
            faults.append("%s: sim/%s's recording prints no line with %r - "
                          "key the gate on what it prints" % (name, test, key))
            continue
        values = {}
        for line in lines:
            values.update(_numbers(line))
        gates[name] = (units, values, words, reach, rest)
    return gates, faults


def _numbers(line):
    """{number: places} a normalised line prints as a figure, bare or with
    a unit: not one inside a word or a unit, "m/s2" or "v3.py", nor one
    with a leading zero, "ADR-0031"."""
    out = {}
    for m in _cdf._BARE.finditer(line):
        written = m.group(0)
        if re.match(r'[A-Za-z/_]', line[m.start() - 1:m.start()]) \
                or written.startswith('0') and written[1:2].isdigit():
            continue
        out.setdefault(round(float(written), 6),
                       len(written.split('.')[1]) if '.' in written else 0)
    return out


def _record_starts(text, headers):
    """The starts of the figures in a normalised text the frozen record
    vouches for, which check-cited-figures.py holds to v2's recordings."""
    out, offset = set(), 0
    for index, line in enumerate(text.split('\n')):
        figures = _cdf.figures_at(line)
        out.update(offset + at for at in _ccf.record_figures(
            line, figures, headers.get(index)))
        offset += len(line) + 1
    return out


def _windows(text, words, reach, headers):
    """(where its words start, start, end) of each stretch a gate's words
    reach in a normalised text: from the words to REACH characters on or
    the sentence's end, and each table cell under a header cell that
    carries them."""
    out = []
    for m in re.finditer(words, text):
        stop = _BREAK.search(text, m.end())
        out.append((m.start(), m.end(), min(
            m.end() + reach, stop.start() if stop else len(text))))
    offset = 0
    for index, line in enumerate(text.split('\n')):
        head = headers.get(index)
        if head:
            tops = [head[a + 1:b] for a, b in _ccf._cells(head)]
            for i, (a, b) in enumerate(_ccf._cells(line)):
                if i < len(tops) and re.search(words, tops[i]):
                    out.append((offset + a + 1, offset + a + 1, offset + b))
        offset += len(line) + 1
    return out


def gate_misses(text, gates):
    """(value, unit, nearest allowed, gate, line) for each figure a sim
    gate holds that is none of its numbers (SIM_GATES). The record's own
    figures, beside a link to one of v2's sim records or in a table's
    column or row for B, A or v2, are not held; nor is a figure written as
    history, "was" or an arrow standing between it and the gate's words."""
    text = _cdf._normalise(text)
    headers = _ccf.table_headers(text)
    found = sorted(_cdf.figures_at(text))
    quoted = _record_starts(text, headers)
    out = []
    for name, (units, values, words, reach, rest) in sorted(gates.items()):
        for said, start, end in _windows(text, words, reach, headers):
            seen = set()
            for at, value, unit, places in found:
                if not start <= at < end or unit not in units or at in quoted:
                    continue
                if RECORD.search(text[said:at]):
                    break
                first = unit not in seen
                seen.add(unit)
                if value in values or any(_cdf._same_figure(
                        value, places, v, p) for v, p in values.items()):
                    continue
                near = [v for v in values if rest and v
                        and abs(value - v) / abs(v) <= rest]
                if first or near:
                    best = min(near or values, key=lambda v: abs(value - v))
                    line = text[text.rfind('\n', 0, at) + 1:].split('\n')[0]
                    out.append((value, unit, best, name, line.strip()))
    return sorted(set(out), key=lambda f: (f[3], f[0], f[1], f[4]))


# A DOCUMENT HELD TO ITS OWN RECORDING PASTES THAT RECORDING'S LINES, and
# check-doc-figures.py holds them there, row by row, to the recording they
# came from: sim/overhang.md, and v2's sim records. Read here as well they
# were noise - a gate's words on one printed line reached the figures of the
# next, "past its balance for h" running on to "head free, ... 1212", and a
# row of the wedge table carried two pushes near two parameters. So only
# such a document's prose is read here, where a summary's figures are, and
# the gates still hold it; its fenced blocks of output are its owner's. A
# gate reaching to a line's end inside a block would leave the other two.
_FENCE = re.compile(r'^\s*(```|~~~)')


def recorded_docs():
    """The documents check-doc-figures.py holds to a sim recording."""
    sim = _ccf.sim
    return ["chassis/sim/%s.md" % d
            for d in tuple(sim.STUDY_DOCS) + tuple(sim.record_docs())]


def prose(text):
    """A text with every line of a fenced block left empty."""
    out, inside = [], False
    for line in text.splitlines():
        fence = bool(_FENCE.match(line))
        out.append('' if inside or fence else line)
        inside ^= fence
    return '\n'.join(out)


def held_text(doc):
    """A document's text, or for an ADR only its lines changed since the
    last commit, each other line left empty; for one held to a recording,
    only its prose."""
    text = io.open(os.path.join(paths.WORKSPACE, doc), encoding='utf-8').read()
    if doc in recorded_docs():
        return prose(text)
    if not doc.startswith('docs/adr/'):
        return text
    changed = _ccf.changed_lines(doc)
    return '\n'.join(line if number in changed else ''
                     for number, line in enumerate(text.splitlines(), 1))


def main(names):
    pools = {None: pool()}
    live_headlines = headlines()
    gates, gate_faults = sim_gates()
    docs = [d for d in documents() if not names or any(n in d for n in names)]
    unwaived, used = 0, set()

    for doc in docs:
        version = paths.frozen_doc(doc)
        if version not in pools:
            pools[version] = pool(snapshot_params(version))
        by_unit = pools[version]
        text = held_text(doc)
        # v3's sim document sets v3's figures beside the record's in a table.
        flags = near_misses(text, by_unit, _ccf.table_headers(text)
                            if doc in _ccf.SIM_DOCS else None)
        # A build document transcribes its recording, which holds it closer
        # (check-build-scripts.py), and the notch's room is drawn 0.83 mm
        # over the notch it is cut for.
        if version is None and not doc.startswith('chassis/build/'):
            flags += headline_misses(text, live_headlines)
            flags += gate_misses(text, gates)
        loud = []
        for value, unit, best, name, line in flags:
            if (doc, value, unit) in WAIVED:
                used.add((doc, value, unit))
            else:
                loud.append((value, unit, best, name, line))
        if not loud:
            continue
        print("%-38s %d SUSPECT" % (doc, len(loud)))
        for value, unit, best, name, line in loud:
            print("     doc %-10s %-5s params.%-15s %s"
                  % (_cdf._plain(value), unit, name, _cdf._plain(best)))
            print("       | %s"
                  % line.encode('ascii', 'replace').decode('ascii')[:104])
        unwaived += len(loud)

    rotten = [k for k in sorted(WAIVED) if k[0] in docs and k not in used]
    if rotten:
        print("\n%d waiver(s) match nothing any more:" % len(rotten))
        for doc, value, unit in rotten:
            print("     %-38s %s %s" % (doc, _cdf._plain(value), unit))

    # paths.FROZEN_DOCS lists files, so a moved or misspelt one would leave
    # its document held to the live values with nothing said.
    absent = sorted(d for listed in paths.FROZEN_DOCS.values() for d in listed
                    if not os.path.exists(os.path.join(paths.WORKSPACE, d)))
    if absent:
        print("\n%d frozen document(s) in paths.FROZEN_DOCS do not exist:"
              % len(absent))
        for doc in absent:
            print("     %s" % doc)

    if gate_faults:
        print("\n%d of the sim's gates hold nothing:" % len(gate_faults))
        for note in gate_faults:
            print("     %s" % note)

    frozen = sum(1 for d in docs if paths.frozen_doc(d))
    print("\n%d document(s) checked against %d shared values, %d headline "
          "ones and %d of the sim's gates, %d of them about a frozen layout "
          "and held to its snapshot. %s"
          % (len(docs), len(P.COPIED), len(live_headlines), len(gates),
             frozen, "All agree." if not unwaived else
             "%d figure(s) to resolve." % unwaived))
    return 1 if unwaived or rotten or absent or gate_faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
