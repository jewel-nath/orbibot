# v2, frozen

v2 is the six-wheel layout as it stood when the v3 migration began
([ADR-0030](../../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)):
the hub motors between two caster pairs. [build-layout-v2.py](../build-layout-v2.py)
assembles it from the part modules here, one per family
([ADR-0016](../../../docs/adr/0016-v2-build-and-fabrication.md));
[fea-base-v2.py](../fea-base-v2.py) and [fea-skirt-v2.py](../fea-skirt-v2.py)
mesh its parts; and the [sim](../../sim/README.md) runs its six-wheel tests on
it. All of them read the snapshot in `frozen/` and nothing live, so a v3 change
to `params.py` or to a study cannot move v2. The step was v3.1 of the
[chassis plan](../../design-plan.md).

| in `frozen/` | a copy of |
|---|---|
| `params.py`, `part_mass.py`, `decisions.py`, `vendor_specs.py` | the files of those names in `chassis/` |
| `fea.py` | `chassis/fea.py`, the FEAs' mesher and solver |
| `studies/` | the thirteen studies v2's readers load: `mast-foot-fixing`, `restrained-push`, `skirt-loads` and `lidar-mount` for the FEAs, `caster-stability` and `pack-architecture` for `sim/rear-drive.py`, and the seven those load - `deck-load`, `print-plan`, `deck1-packing`, `battery-packing`, `power-block`, `drive-check` and `skirt-fixing` |

Each is the file as it stood at commit fa64337, byte for byte under a header
saying so, so each copy's code hashes the same as the live file's did then and
the four value modules' values hash the same too. `paths.freeze("v2")`, in
[paths.py](../../paths.py), puts `frozen/` first where Python looks for a
module, so `import params` in a part module finds the copy, and makes
`paths.study()` return the copy of a study. The part modules are unchanged;
importing them in a process that has not frozen is refused, and so is a
freeze whose snapshot lacks one of the five modules, which would otherwise be
read live.

v2's build writes `cad/chassis-layout-v2.FCStd`, the data in `out/v2/` and the
previews `parts/flat/deck1-v2.dxf`, `spine-v2.dxf` and `dropout-v2.dxf`, and
`sim/export-sim-model.py` dumps that CAD for the sim into `out/v2/sim/`.
**Nothing is printed or cut from them.**

- Never edit a file here or in `frozen/`. `record-build.py` holds v2's
  build to the hashes of what it reads, and `check-build-scripts.py` holds
  the snapshot to its list and each copy to its file at fa64337, and the two
  FEA scripts to their code at the freeze, so an edit, a deletion or an
  addition shows - and its advice is to put it back, not to rebuild.
- `record-build.py` runs v2's build only when it is named, and the FEAs, as
  before, only when named. Neither FEA has run since the freeze, so their
  recordings read as stale until one does, and the base FEA's predates its
  last changes too; the plan runs FEAs on v3 at step v3.9, as new scripts.
- `paths.py` and `fcstd_gui.py` are shared with the other layouts, so a
  change to either has to leave v2's builds printing what they print.
- The sim's own scripts in `sim/` are not frozen: a change to one changes
  what v2's tests print, and has to be checked against them.
- Retiring v2 is the owner's call.
