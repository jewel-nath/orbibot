# 2026-10-13, v3 videos for the project page

Eight runs of the drawn v3 (layout `v3`, the CAD dump in `chassis/out/v3/sim/`),
rendered for the project-update page with the tests' own `--view` runs and the
text overlay turned off; the turn's camera is lowered so the floor is not washed
out. The tests and their figures are unchanged: the full record of the run is
`record-run.py`'s, and its figures are the recordings in
`chassis/checks/recorded/sim/`.

| video | the test's view |
|---|---|
| `v3-protector.mp4` | `rear-drive.py --view protector-cap` |
| `v3-reverse.mp4` | `rear-drive.py --view reverse` |
| `v3-turn.mp4` | `rear-drive.py --view turn` |
| `v3-tilt.mp4` | `tilt-table.py --view 180` |
| `v3-push.mp4` | `head-push.py --view backward` |
| `v3-stop.mp4` | `accel-brake.py --view stop-max` |
| `v3-desk.mp4` | `overhang.py --view desk` |
| `v3-desk-stop.mp4` | `overhang.py --view desk-stop` |

`posters/` holds a still from each, for the page.
