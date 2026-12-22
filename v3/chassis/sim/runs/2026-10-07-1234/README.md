# Sim run 2026-10-07-1234

Every MuJoCo test of OrbiBot v2, run in one go. Computed, not measured: the
sim is a cross-check on the studies, and the physical tests in the
validation plan still stand. What each result means is in the test's
document, linked from its heading.

| | |
|---|---|
| Commit | fa64337, with 10 uncommitted changes in chassis/ |
| MuJoCo | 3.14.0, Python 3.14.0, Windows-11 |
| Re-run | `python chassis/sim/record-run.py` |

## Videos

Recorded from MuJoCo at true speed, 1920 × 1080, with the live viewer's numbers.

| video | what it shows |
|---|---|
| tilt-table-backward-swung.mp4 | A table tilts under the parked robot until it tips backward, the rear casters swung in: the worst case |
| tilt-table-left.mp4 | The same, tipping to its left |
| accel-brake-pull-cap.mp4 | Pulling away at the 2.71 m/s² cap: the tyres grip and it stays flat |
| accel-brake-pull-max.mp4 | Pulling away at the motors' full torque: the tyres slip before it can tip |
| accel-brake-stop-max.mp4 | Stopping from 0.8 m/s as hard as the motors can |
| head-push-backward-swung.mp4 | A steady push at the head, growing until it tips, in its least stable state |
| head-push-most-stable.mp4 | The same at its most stable heading, with every caster trailing out |
| head-push-shove.mp4 | A quick shove it rides out, then a harder one that tips it |
| motor-torque-carpet.mp4 | From rest to cruise on carpet, with each motor's torque against its rating |
| motor-torque-ramp.mp4 | The same up a 5° ramp |
| motor-torque-step.mp4 | Into a 20 mm step at cruise, as built: the front casters climb, the drive tyres lose the floor, it stops |
| motor-torque-step-springs.mp4 | The same slowly, the drive wheels on 12 mm springs: they keep the floor, and every wheel gets up |

## Results

### Model check: it weighs and stands as the CAD does

From [model-check.txt](model-check.txt):

```text
as drawn                       sim        CAD
  mass, kg                  28.587     28.580
  CG height, mm             245.33     245.32
  CG ahead of axle, mm       15.50      15.50
standing, after 3 s
  lean                       0.045 deg
  sink into the floor         0.21 mm
  caster_FL                   12.9 N    4.6 %
  caster_FR                   12.8 N    4.6 %
  caster_RL                    0.3 N    0.1 %
  caster_RR                    0.3 N    0.1 %
  wheel_L                    127.5 N   45.5 %
  wheel_R                    126.6 N   45.2 %
  sum                        280.4 N against a weight of 280.4 N
  on the drive wheels         90.6 %  (set by the ASSUMED contact stiffness, not a measurement)
  speed                         70 x real time
```

### Tilt table: how steep a table it stands on

From [tilt-table.txt](tilt-table.txt):

```text
Tilt table, brakes on: the steepest table the robot stands on
  tips           casters                paper     sim    sim - paper
  forward        trailing back          33.03°   32.68°   -0.35°
  forward-left   trailing back          42.60°   42.06°   -0.54°
  left           trailing back          37.43°   39.70°   +2.27°
  back-left      trailing back          38.96°   39.45°   +0.49°
  backward       trailing back          43.87°   43.62°   -0.26°
  back-right     trailing back          39.14°   39.63°   +0.49°
  right          trailing back          37.61°   39.89°   +2.27°
  forward-right  trailing back          42.60°   42.20°   -0.40°
  backward       rear pair swung in     32.70°   32.21°   -0.49°
  base-envelope.py's bound, backward with the rear pair swung in: 32.37°
  ASSUMED: rigid robot, brakes holding, the table's grip mu 1.5
```

### Accel and brake: can it tip itself over?

From [accel-brake.txt](accel-brake.txt):

```text
Pull away from rest to 0.8 m/s, casters turned in (after a reverse)
  limit                    reached   tyres     pitch   result
  0.50 m/s² (design)       0.50    grip      0.00°   stays flat
  2.71 m/s² (the cap)      2.75    grip      0.35°   stays flat
  4.00 m/s²                3.26    slip      0.43°   stays flat
  6.00 m/s²                3.35    slip      0.46°   stays flat
  no limit                 3.38    slip      0.54°   rocks 0.5°, settles
  paper: the tyres slip above 3.63 m/s²; on the rear casters alone takes 6.22 m/s²

Stop from 0.8 m/s going forward, casters trailing back
  limit                    reached   tyres     pitch   stops in  result
  0.50 m/s² (design)       0.50    grip      0.12°     634 mm  stays flat
  2.71 m/s² (the cap)      2.81    grip      0.33°     114 mm  stays flat
  4.00 m/s²                3.09    slip      0.35°     104 mm  stays flat
  5.00 m/s² (cliff stop)   3.14    slip      0.37°     102 mm  stays flat
  no limit                 3.21    slip      0.44°     100 mm  stays flat
  paper: the tyres slip above 3.37 m/s²; on the front casters alone takes 6.38 m/s²

Stop from 0.8 m/s in reverse, casters trailing forward
  limit                    reached   tyres     pitch   stops in  result
  0.50 m/s² (design)       0.50    grip      0.00°     634 mm  stays flat
  2.71 m/s² (the cap)      2.82    grip      0.35°     113 mm  stays flat
  4.00 m/s²                3.36    slip      0.43°      95 mm  stays flat
  5.00 m/s² (cliff stop)   3.47    slip      0.45°      92 mm  stays flat
  no limit                 3.54    slip      0.52°      90 mm  rocks 0.5°, settles
  paper: the tyres slip above 3.63 m/s²; on the rear casters alone takes 6.22 m/s²

No limit, against the tyres' grip (contacts at MuJoCo's default softness)
  grip     pull: sim   paper     stop: sim   paper   stops in   worst pitch
  0.6         3.04      3.19         2.80     2.91     114 mm      0.42°
  0.8         3.38      3.63         3.21     3.37     100 mm      0.54°
  1.0         3.71      3.96         3.52     3.72      91 mm      0.56°
  1.2         3.78      4.21         3.79     4.00      85 mm      0.56°
No limit, against contact softness (grip 0.8)
  time constant   pull     stop    worst pitch
  0.005 s         3.55     3.18      0.09°
  0.020 s         3.38     3.21      0.54°
  0.050 s         3.26     3.60      2.29°

The cliff stop (build-layout-v2.py): a 117 mm warning, 20 ms latency
  assumed brake 5.00 m/s²: stops in time up to 0.99 m/s
  the sim's hardest stop 3.21 m/s²: up to 0.80 m/s
  - arithmetic on assumed figures, not a speed limit

  caster-stability.py's backward figure, the CG taken on the axle: 5.598 m/s²
  ASSUMED: rigid robot, no rolling resistance, the driver's speed loop (sim_model.py)
```

### Head push: how hard a push at the head tips it

From [head-push.txt](head-push.txt):

```text
A level push at the head, wheels held: the largest the robot stands under
  pushed         casters               paper      sim    sim - paper   study
  forward        trailing back         37.2 N   36.8 N     -1.3 %     
  forward-left   trailing back         52.7 N   51.8 N     -1.6 %     
  left           trailing back         43.8 N   47.4 N     +8.0 %     
  back-left      trailing back         46.3 N   47.2 N     +1.9 %     
  backward       trailing back         55.1 N   54.6 N     -0.9 %     
  back-right     trailing back         46.6 N   47.5 N     +1.8 %     
  right          trailing back         44.1 N   47.6 N     +7.9 %     
  forward-right  trailing back         52.7 N   51.9 N     -1.5 %     
  backward-swung rear pair swung in    36.8 N   36.1 N     -1.8 %      36.3 N
  most-stable    all trailing out      69.3 N   68.2 N     -1.6 %      70.6 N
  study: deck-load.py, from point contacts and the packed CG

A shove, backward with the rear pair swung in: the smallest half-sine peak that tips it
  lasting    peak     impulse   x the steady push
  0.10 s    193.6 N    12.3 N.s     5.36
  0.25 s     91.3 N    14.5 N.s     2.53
  0.50 s     59.6 N    19.0 N.s     1.65
  1.00 s     46.1 N    29.4 N.s     1.28

The same, against contact softness
  time constant   steady push   0.25 s shove
  0.005 s           36.6 N        95.8 N
  0.020 s           36.1 N        91.3 N
  0.050 s           32.9 N        87.9 N

  ASSUMED: rigid robot, wheels held, the floor's grip mu 0.8, the push at the tilt axis
```

### Motor torque: can the motors drive it, and over a step?

From [motor-torque.txt](motor-torque.txt):

```text
Torque per drive wheel on carpet, N.m: the motor is rated 6, peak 18
                                    as drawn            with the arm allowance
  case                          28.6 kg: paper  sim   33.6 kg: paper  sim
  speeding up at 0.5 m/s²              2.80  3.02           3.29  3.51
  cruising at 0.8 m/s                  2.18  2.21           2.57  2.58
  5° ramp, cruising                    3.23  3.26           3.80  3.82
  wheel speed cruising: 87 RPM, 55 % of the rated 160
  tyres: slip at most 0.001 m/s while cruising (slipping above 0.05)
  carpet check: towing the robot at 0.8 m/s, motors off, takes 50.96 N against mu 0.18 x its weight, 50.48 N

Into a square step on carpet: how far it gets
                             5 mm             10 mm            15 mm            20 mm            
  as built, 0.2 m/s          held: front      held: front      held: front      held: front      
  as built, 0.8 m/s          held: front      held: front      held: front      held: front      
  springs 3 mm, 0.2 m/s      all wheels up    held: front      held: front      held: front      
  springs 6 mm, 0.2 m/s      all wheels up    all wheels up    held: front      held: front      
  springs 12 mm, 0.2 m/s     all wheels up    all wheels up    all wheels up    all wheels up    
  springs: each drive wheel on one with this much travel; the model as built has none
  a rigid chassis lifts the drive axle 56 % of the step's height as the front casters climb: 2.8 mm at 5, 5.6 mm at 10, 8.4 mm at 15, 11.1 mm at 20
  a lone drive wheel pressed slowly on a square edge climbs it on grip alone at a grip of 0.36 at 5 mm, 0.53 at 10 mm, 0.68 at 15 mm, 0.83 at 20 mm; the tyre's here is 0.8
  drive-check.py's torque to lift a drive wheel over 20 mm: 3.10-7.76 N.m as drawn, inside the motor's 18

  ASSUMED: carpet rolling mu 0.18, tyre grip 0.8, the driver's speed loop (sim_model.py),
  a rigid robot on stiff contacts, a square step, the drive wheels' springs
```
