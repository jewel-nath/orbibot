# v1, frozen

v1 is the chassis layout as it stood when the v2 migration began
([ADR-0016](../../../docs/adr/0016-v2-build-and-fabrication.md)). Its two
builds, [build-layout.py](../build-layout.py) and
[build-spine.py](../build-spine.py), read the three files here and nothing
live, so a v2 change to `params.py` cannot move v1.

| file | a copy of |
|---|---|
| `params_v1.py` | `chassis/params.py` |
| `part_mass_v1.py` | `chassis/part_mass.py` |
| `spine_loads_v1.py` | `chassis/studies/spine-loads.py`, which `build-spine.py` prints |

Each is the file as it stood after commit 119343d, under a header saying so;
only `spine_loads_v1.py`'s imports differ, to read `params_v1`. The copies'
value hashes equal the originals', and both builds print what they printed
before the freeze, apart from the paths of the files they write.

v1 writes `cad/chassis-layout-v1.FCStd`, `cad/spine-assembly-v1.FCStd`, the
data in `out/v1/`, and `parts/flat/spine-v1.dxf` and `dropout-v1.dxf`.
**Nothing is printed or cut from them.**

- Never edit a file here. `record-build.py` holds v1's recordings to these
  files' hashes, so an edit shows as a stale recording.
- `record-build.py` runs v1's builds only when they are named. v1 is rebuilt
  once more, in the final audit, to compare; it is not re-recorded.
- `paths.py` and `fcstd_gui.py` are shared with the later layouts, so a
  change to either has to leave v1's builds printing what they print.
- Retiring v1 is the owner's call.
