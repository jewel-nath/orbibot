# Write the CAD in build123d, and let FreeCAD own the document

**Status: proposed, 2026-09-21. Not adopted, not installed, no script
migrated.** The working tree still has zero third-party Python dependencies
and all guards pass. Nothing in chassis/params.py, chassis/design-plan.md or
the built CAD reflects this record; it is a trial result, not a decision.
[ADR-0016](0016-v2-build-and-fabrication.md) builds v2 with FreeCAD
scripting, so this stays proposed.

## Decision (proposed)

Write chassis geometry in **build123d**, export STEP, and have `freecadcmd`
import that STEP into the `.FCStd` document FreeCAD already owns, rather than
writing geometry directly against the FreeCAD API. This would change no
geometry, no dimension and no decision: every number in chassis/params.py
stays as it is.

## Why

Two frictions prompted the trial. The tracked `.FCStd` binaries in
chassis/cad/ (1.7 MB) turn stale on every script edit and have to be
re-recorded, with an equal weight of untracked `.FCBak` beside them. And the
project runs two separate Python interpreters — system Python for studies,
FreeCAD's bundled 3.11 for builds — which has already cost real rework:
chassis/part_mass.py exists as its own module because
chassis/build/build-layout.py could not import the mass rule directly from a
study. build123d is pip-installable and runs on the same Open Cascade kernel
FreeCAD does, so the question was whether the same kernel, driven from a
different wrapper, returns the same solid.

A trial ported chassis/build-spine.py's five solids and five representative
operations from build-layout.py — fillets, ruled lofts, polygon extrusion —
into build123d and compared the resulting solids against FreeCAD's own
output, by volume and by face/solid count, both directly and after a STEP
round-trip:

- Every comparison agreed to within **2.8e-12 relative** — float noise, not
  geometry — including face and solid counts, which volume alone would not
  show.
- The agreement survives STEP: the spine's five solids matched at 1.1e-12,
  the filleted and lofted solids at 4.1e-11 worst case. The ruled loft
  degrades most through the STEP round-trip, but is still four orders of
  magnitude inside anything that matters.
- `Import.insert` recovers named objects (`Dropout_L`, `Spine`, and so on)
  from the STEP file, so the document tree survives the handoff.
- The comparison method was tested by deliberately perturbing three
  dimensions by fractions of a percent; each was caught six to eight orders
  above the noise floor, while the unaffected solids kept passing.

What the trial does **not** establish: build-layout.py itself has not been
ported — 1,326 lines against the spine script's 211, and the script's vendor
STEP import and GUI metadata were not exercised. Nothing was measured or
built, so none of this says anything about a physical part. And the DXF
export path used for the laser cutter was not compared between the two
toolchains.

## Consequences

Adopting build123d pulls in 703 MB across 58 packages — a 46 MB Open Cascade
wheel plus numpy, scipy, scikit-learn, sympy, ezdxf, fonttools and IPython —
against a repo that today imports nothing outside the standard library and
FreeCAD. build123d is also pre-1.0 (0.12.0), on a model meant to last years.
CadQuery is the past-1.0 alternative, but its documented install path
(conda-forge) does not fit a Windows box on system Python with no conda, so
it stays a fallback rather than the proposal.

A migration would also have to handle two integration details: `Import.insert`
wraps the STEP import in a `COMPOUND` object whose volume is the sum of all
its parts, which double-counts if walked naively — chassis/part_mass.py does
that kind of walk today — and an imported object keeps its name only in
`.Label`, not `.Name`, which chassis/build-spine.py currently relies on for
`.Name`.

## What stays open

Whether 703 MB and a pre-1.0 dependency are worth retiring the tracked binary
and the two-interpreter split is the owner's decision; nothing here makes
it. Before this is more than a spine-sized result: a build-layout.py port,
including its vendor STEP import; a DXF comparison, since the laser cutter's
file should not migrate on faith; and a decision on whether generated STEP
stays tracked in git or is treated as regenerable output.
