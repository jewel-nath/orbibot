# chassis/

Geometry, the scripts that compute it, and the studies built on it. The plan
this folder serves is [design-plan.md](design-plan.md). **Nothing here is
measured**: every mass, angle and margin is computed from geometry, and no
part has been built or weighed ([validation gates](../docs/validation-plan.md)).

## What is here

| | |
|---|---|
| [design-plan.md](design-plan.md) | the chassis as modelled, and what is left to complete it |
| [params.py](params.py) | shared geometry, plus outputs copied back from the studies |
| [vendor_specs.py](vendor_specs.py) | ratings a supplier document states, quoted not derived |
| [decisions.py](decisions.py) | settings the owner has decided, as numbers a study can read |
| [part_mass.py](part_mass.py) | the mass rule — walls, infill, material |
| [paths.py](paths.py) | where the folders are, so no script says it twice |
| [fcstd_gui.py](fcstd_gui.py) | makes a console-built `.FCStd` open visibly in the GUI |
| [build/](build/) | scripts that **make** CAD, and v2's two FEAs; seven of the eight need FreeCAD |
| [build/v1/](build/v1/README.md) | v1's frozen inputs, which v1's two builds read instead of the live ones |
| [build/v2/](build/v2/README.md) | v2's part modules, one per family, which `build-layout-v2.py` assembles; v2 is frozen, and its builds and the sim run with `--layout v2` read the inputs in `build/v2/frozen/` instead of the live ones |
| [build/v3/](build/v3/) | v3's part modules, which `build-layout-v3.py` assembles from the live `params.py`; v3 is the model the studies read |
| [studies/](studies/) | one script and its document per question, sharing a name |
| [sim/](sim/README.md) | a MuJoCo model built from the CAD, to watch the robot drive, tilt, get pushed and meet an edge above it: the drawn v3 by default ([v3 in the sim](sim/v3-in-the-sim.md)), and v2 frozen beside it with the rear-drive study that chose v3's layout. A cross-check, not evidence |
| [checks/](checks/) | the guards that hold documents to scripts, and the build recorder |
| [cad/](cad/) | the FreeCAD documents `build/` writes |
| [parts/vendor/](parts/vendor/) | [supplier geometry](parts/vendor/README.md) — read-only |
| [parts/flat/](parts/flat/) | flat patterns, each named with its version; nothing is cut from v1's or v2's, and v3's `deck1-v3.dxf`, `spine-v3.dxf` and `dropout-v3.dxf` are previews |
| [out/](out/) | generated files; the studies read v3's data in `out/v3/`, which also holds v3's frames and footprint for ROS and, in `out/v3/sim/`, the sim's dump of v3; v2's, with the sim's dump of it, is in `out/v2/`, and v1's in `out/v1/` |

The imported modules (`params.py`, `part_mass.py`, `paths.py`,
`fcstd_gui.py`, `vendor_specs.py`, `decisions.py`, and v2's and v3's part modules) are
snake_case because `import` cannot take a hyphen; everything else is kebab-case. A study and its
document **must** share a name — the checks pair them by it.

## Running it

A study is standalone: standard library and `params.py`, no CAD. Run it with
bytecode off, because a cached `.pyc` written in the same second as a
`params.py` edit is taken as current and the old value comes back:

```
PYTHONDONTWRITEBYTECODE=1 python chassis/studies/deck-load.py
```

The build scripts:

```
"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/build-layout-v3.py
```

- `build-layout-v3.py` builds v3 from `params.py`, through the part modules
  in `build/v3/`, and writes `cad/chassis-layout-v3.FCStd` and, in
  `out/v3/`, the two JSON files the studies read, `print-geometry.json` and
  `model-volumes.json`, and `robot-frames.json`, the frames and footprint
  ROS takes, relative to the floor under the drive axle's middle
  (`paths.ROBOT_FRAMES`): its footprint `at_rest` is the plan of every part
  and of the band's rooms, and `nav` is `params.nav_footprint()`, a coarse
  polygon just outside it for a navigation stack;
  [build-layout-v3.md](build/build-layout-v3.md) says what it reports.
- `build-layout-v2.py` builds v2 through the part modules in `build/v2/`,
  and writes `cad/chassis-layout-v2.FCStd` and its data in `out/v2/`. v2 is
  frozen: it reads the snapshot in [build/v2/frozen/](build/v2/README.md),
  not the live `params.py`; [build-layout-v2.md](build/build-layout-v2.md)
  says what it reports.
- `build-layout.py` builds v1, which is frozen: it reads
  [build/v1/](build/v1/README.md), not the live `params.py`, and writes
  `cad/chassis-layout-v1.FCStd` and its own data in `out/v1/`;
  [build-layout.md](build/build-layout.md) says what it reports.
- `build-spine.py` builds v1's spine assembly, also from `build/v1/`, and its
  flat patterns `spine-v1.dxf` and `dropout-v1.dxf` in `parts/flat/`.
- `measure-vendor.py` measures each file in `parts/vendor/` into
  `out/vendor-envelopes.json`.
- `scale-drawing.py` needs no FreeCAD; it writes `out/scale-drawing.svg`, the
  robot at true scale, for checking a concept render's proportions.
- `fea-base-v2.py` is a linear FEA of v2's base plates under the mast's
  push, solved by the CalculiX bundled with FreeCAD. It writes nothing to
  the tree and takes minutes, so the recorder runs it only when named;
  [fea-base-v2.md](build/fea-base-v2.md) says what it reports.
- `fea-skirt-v2.py` is a linear FEA of v2's skirt, its panels as one
  ring, under the shove on a 100 mm hand, the same way and also run only
  when named; [fea-skirt-v2.md](build/fea-skirt-v2.md) says what it reports.

After a FreeCAD rebuild, delete this session's `__pycache__` folders and dated
`.FCBak` backups (they are gitignored, so `git status` hides them), and
reload the `.FCStd` in the GUI if it is open there.
[ADR-0005](../docs/adr/0005-cad-scripting-library.md) proposes moving the
geometry to build123d; nothing has changed yet.

## What keeps the numbers honest

- **[part_mass.py](part_mass.py)** — the mass rule has one home, and
  the layout builds apply it, so a part cannot weigh one thing in the CAD
  and another in a study.
- **`params.stale()`** — a value copied back into `params.py` is checked by
  the script that computes it, which prints `UPDATE IT` when they disagree.
- **[check-doc-figures.py](checks/check-doc-figures.py)** — every study
  document against its own script's output, `sim/overhang.md` against its
  test's recording, and each of v2's frozen sim records, `sim/rear-drive.md`
  among them, against its test's v2 recording, a figure a record rounds or
  works out from its run waived with the reason. A figure a few per cent off a
  printed one is a near miss; tables are checked a row at a time. A unit
  written once after a range or a list ("A to B mm", "A / B mm", "A, B or
  C mm", "A, B, C mm", and "A / B / none ms", a list that ends in none)
  belongs to every figure in it, so a range's low end is read too,
  and "A to B times" is read as a ratio. A coordinate, "Z 109.0" or
  "Y ±89", is a figure held on its axis; a count, "161 fasteners" or "ten
  parts", is held to the counts the script prints; and a bare cell in a
  script's table takes the unit of the header column over it. A latency in
  `ms` is read as a unit of its own, held apart from a time in s. A small
  margin, under 2 and written to one decimal, is a near miss within 0.2 of a
  printed one, since one step of its last digit is already more than a few
  per cent. Deliberate exceptions sit in `WAIVED` with a reason, and a
  reason that names another script's figure is itself checked
  (`WAIVER_SOURCE`). The other guards read figures the same way.
- **[check-figure-drift.py](checks/check-figure-drift.py)** — exact where the
  last one is approximate: a figure a script printed, no longer prints, and a
  document still quotes is stale. It keeps each study's output in
  [checks/recorded/](checks/recorded/); `--record NAME` accepts new output,
  and `--force` accepts a flagged figure only after it has been judged. It
  records the sim's tests too, by name, since each takes minutes:
  `--record sim/NAME` runs one bare, on v3, and `--record sim/v2/NAME` with
  `--layout v2`, into `checks/recorded/sim/` and `sim/v2/`, each under a
  header naming every file the run read, by hash, and the dump's model
  fingerprint ([sim_recordings.py](checks/sim_recordings.py)), and the
  hash of its own body. A v2 output that changes is refused without
  `--force`. The plain pass runs no sim test and fails a recording whose
  inputs have moved, or whose body no longer matches its hash, as one edited
  by hand, naming them and the command that re-records it.
- **[check-shared-figures.py](checks/check-shared-figures.py)** — the
  `params.py` values that documents quote, two of them on a line, across the
  active documents; and four headline values wherever their own words stand
  beside a figure: the cliff sensor's widest cone, `CLIFF_CONE_MAX`; the
  passage, `passage_width()`; the cliff warning, `cliff_warning()`, at each
  aim; and the notch's bottom, `band_notch_z()`. The sim's gates are held
  the same way, each by its own words, to the numbers its lines in a v3
  recording print: the hardest stop, `params.SIM_STOP_A`, the cliff speeds,
  the tilt-stop's limits, the heights past its balance and the desk's edge.
  Of `sim/overhang.md` and v2's sim records it reads only the prose, not the
  output pasted in their fenced blocks, which check-doc-figures holds. A
  line quoting history on purpose ("was", "then", "old") is skipped.
- **[check-cited-figures.py](checks/check-cited-figures.py)** — in the
  baseline, both READMEs, the chassis plan, components, the order plan, the
  validation plan, the caster supplier query and `vendor/README.md`, a figure
  beside a study or build link must be one that source prints, and the last
  figure before a link is held exactly: its source must print it, to the
  precision it prints it. In an item that links two to four sources, each
  figure is held to the source its clause links or whose printed line shares
  its words, and one neither settles to them together; the output counts the
  items that link more. A count is held to the counts the build and
  `fastener-scheme` print as well. An item with no link inherits its
  neighbour's, and a table row its caption's. A link to `sim/v3-in-the-sim.md`
  or `sim/overhang.md` cites the v3 sim's recordings, and
  `v3-in-the-sim.md` itself is held whole and strictly: each of its figures
  one they print, with its unit, unless its link names another document. A
  figure quoted from v2's sim records, beside a link to one or in a table
  column or row for B or v2, is held to v2's recordings: a cell for B, A or
  v2 to its own layout's column, the figures in a cell to one printed cell
  together, and a column headed as a difference worked again from its row's
  v3 and B cells.
- **[check-build-scripts.py](checks/check-build-scripts.py)** — reads the
  build scripts and part modules it cannot run, checks each build recording
  against the hashes of the sources it was made from, and holds
  `build-layout.md`, `build-layout-v2.md`, `build-layout-v3.md`,
  `fea-base-v2.md` and `fea-skirt-v2.md` to their recordings: the near-miss
  rule, every number in a table row printed in the recording, every bolt
  designation (`M6 × 20`) printed there too, and every coordinate in the
  live model's prose, "Z 109.84", printed somewhere in its recording.
- **[record-build.py](checks/record-build.py)** — not a guard: it **runs**
  the build scripts under FreeCAD, rewriting `cad/`, `parts/flat/` and
  `out/`, and compares what they print with
  [checks/recorded/build/](checks/recorded/build/). `--record` accepts it.
  v1's and v2's builds are frozen and run only when named, and so are the
  FEAs.
  `test-record-build.py` tests it without rebuilding anything, and fails if
  a study a build loads is missing from the inputs its recording is hashed on.
  It also tests two things the guards stand on: the model's value hash,
  which covers each module's functions as well as its values, so a changed
  lead route makes the build's recording stale; and the figure reading they
  share. The sim's recordings and the rules for its documents are tested
  there too, on scratch files, with no sim test run.

**Frozen documents** are held to their own layout, not to today's.
`paths.FROZEN_DOCS` lists them file by file: v1's build and snapshot
documents, and v2's build, FEAs, snapshot and the records of its sim tests;
the sim's README and v3's sim documents beside them are live. Each is held to
its layout's copy of `params.py` and to its frozen build's recording, and a
figure a live build stops printing is not looked for in them, since they
quote their own layout's figures. A new document starts live until it is
listed.

**The ADRs** are records of what was decided, so a guard holds an ADR only
on its lines changed since the last commit, where a new ADR or an amendment
speaks for today: `check-cited-figures.py` holds their figures to the
sources they link, and `check-shared-figures.py` to `params.py`. A figure
recorded on purpose links the record's own source, a frozen build or the
sim, or stands on a line that says it is history. A status paragraph links
the study or build document that owns a current figure rather than quoting
it, and a changed one is held to carrying no figure at all.

After any change run the five guards, `test-record-build.py`, every study,
and a count of local links in the active documents. To trust a guard, break a
number on purpose and watch it get caught.

Two other scripts in `checks/` need FreeCAD and are not guards:
`audit-lid-band.py` asks the built model what sits in the lid's band, and
`check-freecad.py` tests whether FreeCAD's RPC bridge works. It creates a
document, so it is not read-only.
