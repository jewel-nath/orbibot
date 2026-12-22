# OrbiBot V3: a telepresence robot for an office

**A design, tested in simulation only. It was never built.** I drew V3 in September and October 2026: a
low, heavy base, a slim column and a small display that tilts, for video calls around an office. The
robot that was built is [V1](../README.md).

| | | |
|---|---|---|
| <img src="media/v3-hero.png" width="250" alt="V3 in CAD from the front: a low green base, a slim column and a display head"> | <img src="media/v3-rear.png" width="250" alt="V3 in CAD from the rear"> | <img src="media/v3-underside.png" width="330" alt="V3 from below: two hub motors at the rear and two casters in front"> |

| | |
|---|---|
| Size and mass | About 1.3 m tall and 578 mm wide; 28.65 kg, computed from the CAD, not weighed |
| Drive | Two 173 mm hub motors at the rear and two swivel casters in front |
| Battery | 8 LiFePO4 cells, 25.6 V, 397 Wh |
| Head | A 7-inch display on a motorised tilt, with a RealSense D435 under it |
| Other sensors | RPLIDAR A1M8, two VL53L5CX distance sensors and two cliff sensors |
| Computer | A Beelink SER5 Pro mini PC |

## In simulation

Each video is a test of the drawn robot in MuJoCo. The tyres' grip is assumed, so these show how the
design behaves, not what a built robot was measured to do.

| | | |
|---|---|---|
| <a href="chassis/sim/runs/2026-10-13-v3-page/videos/v3-protector.mp4"><img src="chassis/sim/runs/2026-10-13-v3-page/posters/v3-protector.jpg" width="260" alt="V3 climbing a cable protector"></a><br>Over a cable protector | <a href="chassis/sim/runs/2026-10-13-v3-page/videos/v3-turn.mp4"><img src="chassis/sim/runs/2026-10-13-v3-page/posters/v3-turn.jpg" width="260" alt="V3 turning on the spot"></a><br>Turning on the spot | <a href="chassis/sim/runs/2026-10-13-v3-page/videos/v3-stop.mp4"><img src="chassis/sim/runs/2026-10-13-v3-page/posters/v3-stop.jpg" width="260" alt="V3 braking hard"></a><br>Braking hard |
| <a href="chassis/sim/runs/2026-10-13-v3-page/videos/v3-tilt.mp4"><img src="chassis/sim/runs/2026-10-13-v3-page/posters/v3-tilt.jpg" width="260" alt="V3 on a tilting table"></a><br>On a tilting table | <a href="chassis/sim/runs/2026-10-13-v3-page/videos/v3-push.mp4"><img src="chassis/sim/runs/2026-10-13-v3-page/posters/v3-push.jpg" width="260" alt="V3 pushed at the head"></a><br>Pushed at the head | <a href="chassis/sim/runs/2026-10-13-v3-page/videos/v3-desk-stop.mp4"><img src="chassis/sim/runs/2026-10-13-v3-page/posters/v3-desk-stop.jpg" width="260" alt="V3 meeting a desk's edge with its column"></a><br>Meeting a desk's edge, with its tilt stop |

## Where it stopped

- **Done:** the whole robot in CAD, drawn by scripts; its studies of strength, stability, power and
  sensors; its tests in simulation.
- **Not done:** nothing was ordered, built, weighed or measured. The project moved on in October 2026.

## What is here

| Path | What it holds |
|---|---|
| [docs/current-baseline.md](docs/current-baseline.md) | The design's intent: what was decided and what was open |
| [docs/adr/](docs/adr/) | 35 decision records, each with its reasons |
| [docs/validation-plan.md](docs/validation-plan.md) | What needed a physical test |
| [components.md](components.md), [printing.md](printing.md), [glossary.md](glossary.md) | The parts, the printed parts, the terms |
| [chassis/](chassis/README.md) | The FreeCAD files and the scripts that draw them, the studies, the checks and the simulation |

**Left out:** the makers' own manuals, drawings and CAD models, which are theirs to share, and the
older simulation videos. Some scripts read those files, so they need them back in
[chassis/parts/vendor/](chassis/parts/vendor/README.md) to run again.

## What it taught

- **Drive wheels in the middle lose their grip on a step.** The first layout stood on six wheels, and
  the casters lifted the drive wheels off the floor at a cable protector. Moving the motors to the rear
  solved it, in simulation ([the records](chassis/sim/runs/README.md)).
- **A tall robot can push itself over.** Its column can meet a desk's edge while the motors keep
  driving, so it needs a stop that watches its tilt
  ([decision 31](docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)).
