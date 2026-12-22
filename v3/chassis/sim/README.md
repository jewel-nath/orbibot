# chassis/sim/

A MuJoCo model of the robot, built from the CAD, for watching it drive, tilt
its head and get pushed. It is a **cross-check on the studies, not evidence**:
a simulation is computed like everything else here, and the physical tests in
the [validation plan](../../docs/validation-plan.md) still stand.

It models two layouts, and a process runs on one:

- **v3, the drawn design, by default**: two casters in front and two hub
  motors at the rear. `sim_model.py` builds it from v3's dump and the live
  `params.py`, so it follows the drawn layout as the plan moves it.
  [v3 in the sim](v3-in-the-sim.md) is what every test finds on it.
- **v2, frozen**, by `--layout v2`: four casters round a mid-way drive axle.
  It reads v2's snapshot ([build/v2/](../build/v2/README.md)), not the live
  `params.py`, so its six-wheel tests re-run unchanged.

The scripts here are not frozen; each runs either layout but the overhang
test, which runs on v3 alone.

## What is here

| | |
|---|---|
| `sim_layout.py` | chooses the layout a process runs on, once and before `params.py` is read: `--layout v2` or `v3`, else `ORBIBOT_SIM_LAYOUT`, else v3; the choice passes to the processes it starts |
| `export-sim-model.py` | runs under FreeCAD: dumps each part of the layout's `cad/chassis-layout-<layout>.FCStd` into `out/<layout>/sim/` - one STL mesh, its mass properties and its colour, with the masses from that layout's `print-geometry.json` |
| `sim_model.py` | builds the MuJoCo model of the chosen layout from its dump, or from a study's changed copy of it: v3's from the live `params.py`, v2's from its frozen one; imported by everything else here |
| `sim_run.py` | what the tests share: the robot as an editable spec, its wheels whatever the layout, brakes, wheel loads and contact points, the live viewer loop and its arrows |
| `view-model.py` | checks that the model weighs and stands as the CAD does, then opens the viewer |
| [`tilt-table.py`](tilt-table.md) | tilts a table under the parked robot until it tips, from eight directions, against the geometry |
| [`accel-brake.py`](accel-brake.md) | pulls away and stops at rising rates, up to the motors' full torque: does it tip, or do the tyres slip? And its hardest stop against the cliff warning |
| [`head-push.py`](head-push.md) | pushes the parked robot at the head, steadily and as a shove, until it tips, against the deck-load study |
| [`motor-torque.py`](motor-torque.md) | drives on carpet, up a ramp and into a step, reading each motor's torque against the drive-check study |
| [`rear-drive.py`](rear-drive.md) | on v3, drives the drawn model over a step and a cable protector both ways, at the cruise cap among other speeds and also with each motor held to the pack's 2C torque, over a bump under one wheel, and round on the spot; on v2, the study that chose the rear drive: v2's motors moved to the rear as layouts A and B, run through the tests above against v2 |
| [`overhang.py`](overhang.md) | v3 only: drives into an edge above the lid until it goes over, and finds the latest pitch at which a tilt-stop still saves it |
| `record-run.py` | runs every test of a layout and keeps the numbers, a video of each demo and how it was run, to share |
| [v3-in-the-sim.md](v3-in-the-sim.md) | what the tests find on the drawn v3, beside layout B's record |

A test's document shares its name. `tilt-table.md`, `accel-brake.md`,
`head-push.md`, `motor-torque.md` and `rear-drive.md` are v2's frozen
records, of v2 and of layouts A and B, the rear-drive study the owner chose
v3's layout from among them; v3's figures from those tests are in
[v3-in-the-sim.md](v3-in-the-sim.md), and the overhang test's in
[overhang.md](overhang.md).

## Running it

Every script here runs on v3 unless told v2 by `--layout v2` or by
`ORBIBOT_SIM_LAYOUT=v2` (`sim_layout.py`). freecadcmd does not hand a script
its arguments, so the export is told by the variable alone. Once after each
build of a layout, then as often as wanted:

```
"C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/sim/export-sim-model.py
python chassis/sim/view-model.py

ORBIBOT_SIM_LAYOUT=v2 "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/sim/export-sim-model.py
python chassis/sim/view-model.py --layout v2
```

`pip install mujoco` first. `out/v3/sim/` and `out/v2/sim/` are regenerated,
not committed. `sim_model.py` refuses to run without its layout's dump, or
when the dump is older than that layout's build or v2's snapshot.

A test prints its numbers when run bare, and plays one case live in the
viewer with `--view`; add `--video FILE.mp4` to record that case instead of
opening the window; `--list`, where a test takes it, names the cases. `rear-drive.py --layout v2`
takes `--arrangement v2`, `A` or `B` for the case it plays.

**What the documents quote is recorded.** Each test's bare output is kept in
[checks/recorded/sim/](../checks/recorded/sim/), and its `--layout v2`
output in `checks/recorded/sim/v2/`, by
`python chassis/checks/check-figure-drift.py --record sim/NAME` or
`--record sim/v2/NAME`; the guards hold the documents to them and find a
recording stale when a file its run read moves
([chassis README](../README.md)).

## Keeping a run to share

```
python chassis/sim/record-run.py
python chassis/sim/record-run.py --layout v2
```

runs every test of the layout, as by hand, and keeps the result in
`output/sim-runs/<date>-<time>/`: each test's output as a `.txt`, an `.mp4` of
each demo in `videos/`, and a `README.md` that says when, on which layout,
from which commit and with which MuJoCo, and carries every result. Each run
gets its own folder, so an earlier record is never overwritten; `--no-video`
keeps the numbers alone. The videos are rendered by MuJoCo itself at true
speed, 1920 × 1080, with the viewer's numbers drawn in, and need `ffmpeg` on
the PATH. `output/sim-runs/` stays on this machine and is not committed;
share a run's folder directly.

## The model

- **Bodies.** The chassis on a free joint, carrying every part that does not
  move on it; the head on its tilt hinge, −20…+10° (`params.HEAD_TILT`); each
  hub motor's tyre on its axle, carrying the motor's whole mass, its stator
  and shaft included (ASSUMED); each caster's swivel on its stem and its
  wheel on its axle, one trail behind. Masses and inertias are the CAD's,
  summed per body, so the model weighs and stands where the build puts it:
  `view-model.py --check` prints the two side by side, v3's in
  [v3 in the sim](v3-in-the-sim.md) and v2's in its recording.
- **Contact.** The tyres are cylinders and the caster wheels spheres, one
  patch each as a crowned caster tyre turns on; the base is a square-cornered
  box from the lid's top down to deck 1's underside, the head a box, and the
  column a capsule on v2 and on v3 two boxes, its bare tube and its mast
  cover. On v3 a box round each drawn part that stands proud of those, from
  its parts' bounding box in the dump, meets the world too: the LiDAR, the
  depth camera, its tongue and its screw head, the column's top plug's
  flange, the tilt fork's plate and the fork bolts' heads. A box squares off
  a round part, and the camera's bracket and pivots and the fork's arms have
  no shape of their own. The CAD meshes are drawn only, so a part that is no
  contact shape meets nothing, the parts that hang below deck 1 among them.
  A step run makes the tyres capsules, which meet a square edge truly.
- **Motors.** Each drive wheel is a speed loop capped at the motor's 18 N·m
  peak and 160 RPM rated. The head tilt is a position loop capped at 2 N·m.

**ASSUMED**, every one of them, in `sim_model.py`: tyre and floor friction
0.8 (`drive-check.py`'s untested traction μ), the casters' swivel and axle
damping, the drive's speed-loop gain, and the tilt drive's gain and torque -
no tilt motor or clutch is selected. v3's casters stand on an assumed trail,
`params.CASTER_TRAIL`, until one is selected. `TiltServo` rides on the fork,
since which side of the clutch the motor sits on is not decided.

**The load on each wheel is not all a result.** Rigid contacts, six on v2
and four on v3, are more than statics settles
([caster stability](../studies/caster-stability.md)). On v3 statics still
sets the fore-aft split, from the CG's lead over the drive axle and the
casters' station, and `view-model.py --check` prints it beside the sim's;
the contact stiffness, the same at every contact, sets only how the load
divides between the diagonals. On v2 it sets the share on the drive wheels
too. A test on the robot has to measure it.
