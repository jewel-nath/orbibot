# Overhang: an edge above the lid, and what the tilt-stop must do

`python chassis/sim/overhang.py` prints the tables below; it takes some
minutes. `--view desk` plays v3 driving into a desk's edge at the cruise cap
with the drive pushing on, `--view desk-stop` the same braked at the latest
trigger that saves it, `--video FILE.mp4` records either instead of opening
the viewer, and `--list` names them. It runs on v3 only: v2 tips back over
its rear casters, not its drive axle, so `--layout v2` is refused.

v3 tips back over its drive axle, so as its nose lifts its tyres keep their
load and their grip. [ADR-0031](../../docs/adr/0031-tilt-stop-protector-peak-current-and-t-spine.md)
found that layout B could drive itself over backward when its mast met a
desk's front edge, chose a software tilt-stop over an anti-tip skid, and left
the stop's pitch limit to the software phase. The review's runs it cites are
not in the repo. This test is that case on the drawn v3: what an edge above
the lid does to the robot, how late a stop can still save it, and where the
robot wedges with no stop acting at all. All of it is **computed** on the
model, on **ASSUMED** contact and grip; none of it is tested.

## What it does

- **The edge.** A rigid slab 25 mm thick, its underside h above the floor and
  its front edge square to the path or turned 30° or 60°, gripping the robot
  at 0.5 (ASSUMED); its grip is put on every contact with it.
- **What it can meet** is the model's contact shapes, `sim_model.py`'s, each
  a box round its parts' bounding box in the CAD dump. Above the lid's top at
  Z 252: the column's bare tube up to Z 320, out to X 20, and its mast cover
  from there to Z 1071, out to X 27; the LiDAR on the lid's front, Z 255 to
  310, out to X 281; the camera's screw head, Z 1020 to 1026, and tongue,
  Z 1026 to 1037; the depth camera, Z 1037 to 1062, out to X 57; the top
  plug's flange, Z 1071 to 1077; the tilt fork's plate, Z 1077 to 1089, out
  to X 62; the fork bolts' heads, Z 1089 to 1094; and the head from Z 1095.
- **The runs.** From rest on carpet, as the [motor test](motor-torque.md)
  drives - its carpet, its speed loop, the design rate up to speed - at its
  slow approach, 0.20 m/s, and at the cruise cap, 0.75 m/s, each motor at its
  18 N.m peak or capped to 10.55 N.m, the pack's 2C torque
  (`rear-drive.py`'s `drive_cap()`), and the drive keeps pushing. h runs every
  50 mm from just above the lid to the head's top, and is found to 4 mm at
  the ends of each range that goes past its balance, for every edge and
  speed, the motors at their peak.
- **Going over** is the [tilt table](tilt-table.md)'s rule: leaning 10.0°
  past its balance. On the level a round tyre rolls as the robot rocks back,
  so its contact stays under the axle and the robot balances when its CG
  stands over the axle: 28.65 kg, its CG 143.6 mm ahead of the drive axle and
  160.9 mm above it, it balances at 41.7° nose-up. That is steeper than the
  tilt table's tip, where the braked tyre cannot roll. The balance is the
  **point of no return**: past it, with nothing holding it, the robot falls,
  and a cell's time is from first contact to it.
- **Pinned** is a robot held up past its balance by the slab, its base
  wedged under it. It goes over once it is pulled out, so it counts as going
  past its balance.
- **The head** tilts on a slip clutch of 2 N.m, ASSUMED: no part is chosen.
  Every run in which the edge touched the head is run again with its tilt
  held, and the heights past its balance are given as those either takes
  past it.
- **The push that tips it** is the edge's mean push over the robot's first 2°
  of pitch. At 0.20 m/s it is a push; at the cap it is the hit. The paper
  figure beside it is the slow push that tips it, sliding down the shape at
  the edge's grip, levered about the drive tyres' contact against the weight.
- **The tilt-stop.** The drive pushes until the base's pitch reaches a
  trigger, then it either **brakes** - speed command 0, its speed loop at the
  18 N.m limit - or **releases** - no torque, the wheels free. For every case
  that goes past its balance - each edge and speed, at the coarse heights and
  at each range's ends, the motors at their peak, the head free - the latest
  trigger that saves it is found to 0.25°, among the pitches the push passed
  through, each tried from the state saved as the push reached it. It is
  found on carpet, and on a hard floor - no carpet drag, the tyres' grip 0.8
  as `accel-brake.py`'s - wherever that run goes past its balance too.
  **Saved** is the most it pitches after the stop staying 1.0° short of its
  balance (ASSUMED): without that margin the latest trigger closes on the
  balance itself, where the outcome rests on the contact's noise.
- **The edge's grip** is swept at the cruise cap where the stop binds: from
  0.20 to 0.80 on each edge, and down to 0.00 on edges turned 42.5° to 60°.
  At each binding case the triggers are then tried one by one, 0.25° apart,
  rather than halved.
- **The wedges.** Each run that stays up is held at rest 4 s more: for each
  shape the edge bears on, its steady push, the drive tyres' load, and what
  holds the drive back, its torque at the limit or its tyres' grip as they
  spin. Where the edge bears on the LiDAR, that push is given in the LiDAR's
  own frame, across, down and as a moment about its adapter.
- **The rest.** For the case that binds a brake on carpet and for the desk,
  the robot braked on carpet at the latest trigger that saves it, held 4 s,
  then under each of a pull at the head, held 8 s; a ramp and a slope, the
  floor tilted in over 10 s, then held 8 s; the drive unpowered, watched
  30 s; and the drive backing it out.

## What it found

**It drives itself over at a desk's edge.** At the 715 mm edge
ADR-0031 names, square and at the peak, it goes OVER 3.01 s after first
contact at 0.20 m/s, the edge pushing 90 N as it starts to tip, and OVER
0.75 s after at the cap, the hit 418 N. The column last touches the edge at
40.8° at 0.20 m/s and 36.7° at the cap: past that only the drive and the
robot's own swing lift it.

**The heights that take it past its balance**, the motors at their peak and
the head free or held:

| the edge | at 0.20 m/s | at 0.75 m/s, the cruise cap |
|---|---|---|
| square to the path | 559 to 906, 1031 to 1088 and 1119 to 1156 mm | 559 to 1084 and 1119 to 1222 mm |
| turned 30° | 559 to 947 and 1119 to 1156 mm | 559 to 1084 and 1119 to 1219 mm |
| turned 60° | 559 to 962 and 1122 to 1153 mm | 559 to 1088 and 1122 to 1219 mm |

- **Up to 550 mm the LiDAR holds it up.** Its box stands proud of the lid's
  front up to Z 310: an edge at 300 mm meets it head-on and the robot barely
  tips; from 350 mm the column meets the edge first, the robot tips back,
  and the LiDAR rises into the slab's underside and wedges there, up 5.3° at
  350 mm to 39.3° at 550 mm at 0.20 m/s, short of its balance. The lower end
  of the heights that take it over is 559 mm on every edge.
- **The column**, from 600 to 900 mm, takes it past its balance on every
  edge at both speeds with the motors at their peak: square, 2.48 s after
  first contact at 600 mm to 3.64 s at 850 mm at 0.20 m/s, pinned at 900 mm,
  and 0.61 s to 0.97 s at the cap. The push that tips it at 0.20 m/s falls
  from 119 N to 65 N over those heights, against the paper's 91 N to 57 N;
  at the cap the hit falls from 650 N to 228 N.
- **Under the column's top** the camera's screw head, its tongue and the
  depth camera stand proud of it. At 950 and 1000 mm the square edge leaves
  the robot up at 0.20 m/s, at 35.6° and 25.2°, the camera's screw head
  bearing on it, and takes it over at the cap; at 1050 mm the edge meets the
  depth camera and takes it over at both speeds.
- **Between about 1088 and 1119 mm** the edge meets the head's foot, and the
  fork bolts' heads or the fork's plate bear on it: the robot barely tips,
  up 1.9° at 0.20 m/s square at 1100 mm, and wedges there, the drive pushing
  on (below). Held, the head does not take it over there either.
- **The head.** At 1150 mm it goes OVER at both speeds; at 1200 mm only at
  the cap; above, it stays up. At the cap the upper end is 1212 mm with the
  head free, and higher with it held.
- **Capping the torque** to 10.55 N.m changes no outcome at the square edge.
  Turned 60°, capped at 0.20 m/s, it stays up at 600 and 650 mm, where at
  the peak it goes over.

**What the tilt-stop must do.** At 0.20 m/s the push is slow, so a stop
almost up to the balance saves it: braked by 40.3° to 40.5° on either floor,
released by 40.0° to 40.5° on carpet and 35.3° to 39.8° on a hard floor. At
the cap the robot's swing carries it on past the stop, and the lowest edges
bind. Each limit is stated with the edge grip it takes:

- **At the edge's ASSUMED grip of 0.5**, a brake binds at 32.0° of base
  pitch, on a 60°-turned edge 559 mm up on a hard floor, and 33.0° on
  carpet; a release at 16.3°, on a 30°-turned edge there on a hard floor,
  and at 28.8° on carpet, on the 60°-turned edge. On the square edge the
  least brake is 38.0°, at 950 mm.
- **The braking limit has no floor**: it falls as the edge's grip falls,
  and is still falling at a frictionless edge. From a 0.20 grip up - a grip
  below it is ASSUMED unusual for PETG on a painted or laminate edge - **a
  braking stop must act by 20.1° of base pitch, 0.34 s after first contact,
  pitching 78°/s**, on a 52.5°-turned edge 559 mm up at the cap, on a hard
  floor, the edge gripping at 0.20. Over every grip swept, down to 0.00,
  **it must act by 12.3°, 0.25 s after first contact, pitching 64°/s**, on
  a 45°-turned edge at the same height and speed, on carpet.
- **A release** binds the same way: from a 0.20 grip up **a release must act
  by 14.0° of base pitch, 0.26 s after first contact, pitching 72°/s**, on
  the 52.5°-turned edge on a hard floor; over every grip, **by 10.5°, 0.22 s
  after first contact, pitching 61°/s**, on the 45°-turned edge on carpet,
  the edge gripping at 0.00.
- **Tried one by one** at the binding cases, with the ASSUMED 1.0° margin:
  at a 0.20 grip every brake trigger to 20.05° saves it and every one from
  20.29° fails; at 0.00, every one to 12.26° saves it and every one from
  12.52° fails.

A release rests on the floor's drag: released, the wheels roll free, and on
carpet `motor-torque.py`'s ASSUMED drag holds them back where a hard floor
does not. These are limits with nothing in hand but the 1.0° margin: the
software phase sets its pitch limit below them by what its own detection and
the driver take, at the pitch rate the tables give, and that phase owns the
margin. They are a pitch limit and a reaction time computed on the model,
not a safe speed, and not derived from any sensor's frame rate. ADR-0031's
review reported how far the robot pitched after a stop at its own trigger;
this test reports the latest trigger instead.

**Wedges the tilt-stop never sees.** A run that stays up is a wedge: the
edge holds the robot and the drive pushes on. The steady push is what the
drive puts through the part for as long as it pushes, and it is robust;
neither the driver's overload timing nor a stall detection is modelled.
Short of the 20.1° braking trigger, so that a tilt-stop set there never
acts, the robot wedges under an edge 300 to 450 mm up, on the LiDAR or the
column; at 1100 mm, on the fork bolts' heads or the fork's plate; and turned
60° at 1300 mm, on the head. At 300 and 350 mm, at 400 mm turned, and at
1100 and 1300 mm it stays short of the 12.3° trigger too. At 1100 mm the
fork bolts' heads take up to 2253 N steady, the drive tyres carrying
2461 N; the head turned 60° at 1300 mm takes the stiffest, 2415 N, and
4037 N at a 10 ms contact against MuJoCo's default 20 ms: where the stiffer
contact moves it, the push is locked in by friction and the contact sets it
as much as the drive does. The tilt-stop does not act there, so the owner
chose a **stall stop**: the software stops the drive when it pushes without
moving, within a time a bench test sets
([ADR-0036](../../docs/adr/0036-stop-the-drive-when-it-pushes-without-moving.md)).

**The LiDAR**, in its own frame. Where the robot wedges on it short of the
20.1° trigger, 300 to 450 mm up, the steady push across it reaches 330 N
and its moment about the adapter's underside 11.8 N.m, inside the 515 N and
15.6 N.m the [LiDAR's mount](../studies/lidar-mount.md) is sized for, while
it also presses down, up to 388 N, which that study does not size. At
550 mm, above that trigger, it reaches 895 N across and 31.6 N.m. The most
push on it in any run, 1071 N at 0.20 m/s and 2851 N at the cap, where the
robot brings 0.57 J and 8.06 J, is an impact this model cannot size: at a
10 ms contact the cap's is 5891 N.

**A saved robot has little in hand at rest.** Braked on carpet at the latest
trigger that saves it, the edge gripping at 0.5, the binding case leans at
rest at 36.1°, 5.6° short of its balance, and the desk's at 40.7°, 1.0°
short. The least steady pull back at the head that takes it over is 5.4 N
and 1.0 N. With the floor tilted in over 10 s, the binding case holds facing
up the 1:12 ramp, 4.8°, with 0.9° in hand, and up a 1° slope with 4.6°,
while the desk's goes past its balance on both. Unpowered, carpet's drag
holds either, at 27.8° and 40.4° after 30 s, while on a hard floor each
drops back onto its wheels, in 1.0 s and 2.5 s. Backing out at 0.10 m/s
stands it up, in 3.4 s and 5.4 s. The stop keeps its ASSUMED 1.0° margin
only on the most it pitches after it: **the stop alone does not hold it;
backing out does.**

## The tables

From a run on the drawn v3:

```text
Overhang: v3 drives forward from rest on carpet into an edge above it, and keeps pushing
  the edge: a rigid slab 25 mm thick, its underside h above the floor, square to the path or turned,
  gripping the robot at 0.5; carpet, tyres and drive as motor-torque.py's; each motor at its 18 N.m
  peak, or capped to 10.55 N.m to keep the pack inside 2C (rear-drive.py's drive_cap())
  the robot, standing: 28.65 kg, its CG 143.6 mm ahead of the drive axle and 160.9 mm above it, so on
  the level it balances on its rear tyres at 41.7° nose-up; 10.0° past that it has gone over (tilt-table.py's rule)
  what an edge can meet, sim_model.py's shapes: the lid's top at Z 252, and above it, each with its
  span in Z and its front X, mm:
    the column's bare tube  Z from the lid to 320, X 20
    the LiDAR               Z 255 to 310, X 281
    the column              Z 320 to 1071, X 27
    the camera's screw head Z 1020 to 1026, X 49
    the camera's tongue     Z 1026 to 1037, X 57
    the depth camera        Z 1037 to 1062, X 57
    the top plug's flange   Z 1071 to 1077, X 52
    the tilt fork's plate   Z 1077 to 1089, X 62
    the fork bolts' heads   Z 1089 to 1094, X 46
    the head                Z 1095 to 1305, X 30
  h every 50 mm from just above the lid to the head's top
  each cell: OVER, with the time from first contact to its balance lean, the point of no return;
  or it stays up, or is pinned under the slab past its balance, with the most it pitches; and the
  edge's mean push over its first 2° of pitch, as it starts to tip

Edge square to the path
  h mm   meets, at Z           paper 0.20 m/s, peak            0.20 m/s, capped          0.75 m/s, peak            0.75 m/s, capped
  300    lidar 300             646 N up 0.1°, barely tips      up 0.0°, barely tips      up 0.1°, barely tips      up 0.0°, barely tips
  350    column 350            183 N up 5.3°, 301 N            up 5.2°, 224 N            up 5.6°, 641 N            up 5.3°, 429 N
  400    column 400            152 N up 12.0°, 239 N           up 12.0°, 218 N           up 12.6°, 780 N           up 12.4°, 448 N
  450    column 450            130 N up 19.5°, 196 N           up 19.5°, 188 N           up 20.1°, 832 N           up 20.1°, 571 N
  500    column 500            114 N up 28.2°, 163 N           up 28.2°, 162 N           up 28.6°, 808 N           up 28.6°, 617 N
  550    column 550            101 N up 39.3°, 141 N           up 39.2°, 138 N           up 39.6°, 742 N           up 39.6°, 598 N
  600    column 600             91 N OVER 2.48 s, 119 N        OVER 2.48 s, 119 N        OVER 0.61 s, 650 N        OVER 0.62 s, 547 N
  650    column 650             83 N OVER 2.71 s, 105 N        OVER 2.71 s, 105 N        OVER 0.67 s, 536 N        OVER 0.68 s, 488 N
  700    column 700             76 N OVER 2.94 s, 94 N         OVER 2.94 s, 94 N         OVER 0.73 s, 447 N        OVER 0.73 s, 435 N
  750    column 750             70 N OVER 3.18 s, 85 N         OVER 3.18 s, 85 N         OVER 0.79 s, 370 N        OVER 0.79 s, 370 N
  800    column 800             65 N OVER 3.41 s, 77 N         OVER 3.41 s, 77 N         OVER 0.85 s, 310 N        OVER 0.85 s, 310 N
  850    column 850             60 N OVER 3.64 s, 70 N         OVER 3.64 s, 70 N         OVER 0.91 s, 264 N        OVER 0.91 s, 264 N
  900    column 900             57 N pinned 42.7°, 65 N        pinned 42.7°, 65 N        OVER 0.97 s, 228 N        OVER 0.97 s, 228 N
  950    column 950             53 N up 35.6°, 60 N            up 35.6°, 60 N            OVER 1.22 s, 193 N        OVER 1.24 s, 193 N
  1000   d435_screw 1000        51 N up 25.2°, 57 N            up 25.2°, 57 N            OVER 1.42 s, 94 N         OVER 1.45 s, 94 N
  1050   d435 1050              48 N OVER 4.73 s, 54 N         OVER 4.73 s, 54 N         OVER 1.11 s, 156 N        OVER 1.11 s, 156 N
  1100   head 1100              45 N up 1.9°, barely tips      up 1.8°, barely tips      up 2.1°, 1945 N           up 2.1°, 1617 N
  1150   head 1175              42 N OVER 5.07 s, 38 N         OVER 5.07 s, 38 N         OVER 1.28 s, 84 N         OVER 1.28 s, 84 N
  1200   head 1225              40 N up 35.3°, 43 N            up 35.3°, 43 N            OVER 1.45 s, 103 N        OVER 1.45 s, 103 N
  1250   head 1250              39 N up 28.8°, 46 N            up 28.8°, 46 N            up 31.6°, 101 N           up 31.6°, 101 N
  1300   head 1300              38 N up 19.9°, 37 N            up 19.9°, 37 N            up 21.8°, 88 N            up 21.8°, 88 N
  paper: the slow push that tips it, sliding down the shape at 0.5, levered about the drive tyres'
  contact against the weight
  at 0.20 m/s and its peak it goes past its balance for h 559 to 906 and 1031 to 1088 and 1119 to 1156 mm
    head free, 559 to 906 and 1031 to 1088 and 1119 to 1156 mm; head locked, 559 to 906 and 1031 to 1088 and 1119 to 1156 mm
  at 0.75 m/s and its peak it goes past its balance for h 559 to 1084 and 1119 to 1222 mm
    head free, 559 to 1084 and 1119 to 1212 mm; head locked, 559 to 1084 and 1119 to 1222 mm

Edge turned 30°
  h mm   meets, at Z          0.20 m/s, peak            0.20 m/s, capped          0.75 m/s, peak            0.75 m/s, capped
  300    lidar 309            up 5.8°, 208 N            up 4.3°, 77 N             up 5.9°, 117 N            up 5.8°, 115 N
  350    column 350           up 5.2°, 300 N            up 5.2°, 222 N            up 5.5°, 587 N            up 5.3°, 453 N
  400    column 400           up 12.0°, 253 N           up 12.0°, 211 N           up 12.5°, 626 N           up 12.3°, 479 N
  450    column 450           up 19.5°, 218 N           up 19.5°, 192 N           up 20.1°, 665 N           up 20.0°, 536 N
  500    column 500           up 28.2°, 181 N           up 28.1°, 173 N           up 28.7°, 661 N           up 28.7°, 536 N
  550    column 550           up 39.3°, 155 N           up 39.2°, 152 N           up 39.6°, 635 N           up 39.6°, 523 N
  600    column 600           OVER 2.49 s, 135 N        OVER 2.50 s, 136 N        OVER 0.63 s, 574 N        OVER 0.64 s, 496 N
  650    column 650           OVER 2.72 s, 119 N        OVER 2.72 s, 119 N        OVER 0.68 s, 507 N        OVER 0.69 s, 451 N
  700    column 700           OVER 2.96 s, 108 N        OVER 2.96 s, 108 N        OVER 0.74 s, 446 N        OVER 0.75 s, 403 N
  750    column 750           OVER 3.19 s, 97 N         OVER 3.19 s, 97 N         OVER 0.80 s, 384 N        OVER 0.80 s, 361 N
  800    column 800           OVER 3.42 s, 89 N         OVER 3.42 s, 89 N         OVER 0.86 s, 333 N        OVER 0.86 s, 318 N
  850    column 850           OVER 3.65 s, 82 N         OVER 3.65 s, 82 N         OVER 0.92 s, 287 N        OVER 0.92 s, 281 N
  900    column 900           OVER 3.89 s, 75 N         OVER 3.89 s, 75 N         OVER 0.98 s, 246 N        OVER 0.98 s, 246 N
  950    column 950           up 41.6°, 70 N            up 38.8°, 70 N            OVER 1.27 s, 216 N        OVER 1.29 s, 216 N
  1000   d435_screw 1000      up 27.7°, 63 N            up 27.8°, 63 N            OVER 1.36 s, 143 N        OVER 1.75 s, 143 N
  1050   d435 1050            up 38.4°, 63 N            up 37.1°, 63 N            OVER 1.61 s, 171 N        OVER 1.57 s, 171 N
  1100   head 1100            up 2.0°, barely tips      up 1.9°, barely tips      up 2.1°, 453 N            up 2.1°, 1561 N
  1150   head 1175            OVER 5.09 s, 42 N         OVER 5.09 s, 42 N         OVER 1.28 s, 98 N         OVER 1.28 s, 98 N
  1200   head 1200            up 35.3°, 50 N            up 35.3°, 50 N            OVER 1.45 s, 125 N        OVER 1.45 s, 125 N
  1250   head 1250            up 28.8°, 55 N            up 28.8°, 55 N            up 31.5°, 122 N           up 31.5°, 122 N
  1300   head 1300            up 19.9°, 43 N            up 19.9°, 43 N            up 21.8°, 106 N           up 21.8°, 106 N
  at 0.20 m/s and its peak it goes past its balance for h 559 to 947 and 1119 to 1156 mm
    head free, 559 to 947 and 1119 to 1156 mm; head locked, 559 to 947 and 1119 to 1156 mm
  at 0.75 m/s and its peak it goes past its balance for h 559 to 1084 and 1119 to 1219 mm
    head free, 559 to 1084 and 1119 to 1212 mm; head locked, 559 to 1084 and 1119 to 1219 mm

Edge turned 60°
  h mm   meets, at Z          0.20 m/s, peak            0.20 m/s, capped          0.75 m/s, peak            0.75 m/s, capped
  300    lidar 310            up 0.0°, barely tips      up 0.0°, barely tips      up 0.2°, barely tips      up 0.0°, barely tips
  350    column 350           up 5.2°, 255 N            up 0.6°, barely tips      up 5.1°, 386 N            up 0.4°, barely tips
  400    column 400           up 12.0°, 242 N           up 5.3°, 39 N             up 12.1°, 392 N           up 2.4°, 56 N
  450    column 450           up 19.3°, 246 N           up 19.4°, 149 N           up 18.3°, 407 N           up 19.5°, 258 N
  500    column 500           up 27.7°, 214 N           up 27.9°, 146 N           up 26.1°, 354 N           up 28.2°, 276 N
  550    column 550           up 39.3°, 190 N           up 18.3°, 143 N           up 38.7°, 310 N           up 39.6°, 275 N
  600    column 600           OVER 3.47 s, 169 N        up 15.3°, 138 N           OVER 0.70 s, 262 N        OVER 0.89 s, 253 N
  650    column 650           OVER 3.73 s, 152 N        up 37.4°, 134 N           OVER 0.75 s, 218 N        OVER 0.89 s, 232 N
  700    column 700           OVER 3.77 s, 138 N        OVER 5.92 s, 132 N        OVER 0.81 s, 199 N        OVER 0.88 s, 216 N
  750    column 750           OVER 3.98 s, 127 N        OVER 4.21 s, 125 N        OVER 0.88 s, 208 N        OVER 0.91 s, 208 N
  800    column 800           OVER 4.16 s, 116 N        OVER 4.14 s, 116 N        OVER 0.94 s, 196 N        OVER 0.96 s, 194 N
  850    column 850           OVER 4.29 s, 108 N        OVER 4.28 s, 108 N        OVER 1.00 s, 177 N        OVER 1.01 s, 177 N
  900    column 900           OVER 4.44 s, 100 N        OVER 4.44 s, 100 N        OVER 1.06 s, 161 N        OVER 1.07 s, 161 N
  950    column 950           OVER 4.51 s, 93 N         OVER 4.50 s, 93 N         OVER 1.13 s, 145 N        OVER 1.13 s, 145 N
  1000   column 1000          up 28.1°, 86 N            up 28.1°, 86 N            OVER 1.18 s, 128 N        OVER 1.18 s, 128 N
  1050   plug_flange 1050     up 27.7°, 76 N            up 27.8°, 76 N            OVER 2.04 s, 124 N        OVER 2.02 s, 124 N
  1100   head 1125            up 2.7°, 58 N             up 2.6°, 58 N             up 2.8°, 83 N             up 2.7°, 83 N
  1150   head 1175            pinned 42.3°, 61 N        pinned 42.2°, 61 N        OVER 1.36 s, 89 N         OVER 1.36 s, 89 N
  1200   head 1225            up 35.3°, 67 N            up 35.3°, 67 N            OVER 1.55 s, 99 N         OVER 1.55 s, 99 N
  1250   head 1250            up 28.8°, 72 N            up 28.8°, 72 N            up 31.5°, 96 N            up 31.5°, 96 N
  1300   head 1302            up 0.0°, barely tips      up 0.0°, barely tips      up 21.9°, 88 N            up 21.9°, 88 N
  at 0.20 m/s and its peak it goes past its balance for h 559 to 962 and 1122 to 1153 mm
    head free, 559 to 962 and 1122 to 1153 mm; head locked, 559 to 962 and 1128 to 1153 mm
  at 0.75 m/s and its peak it goes past its balance for h 559 to 1088 and 1122 to 1219 mm
    head free, 559 to 1088 and 1122 to 1212 mm; head locked, 559 to 1088 and 1122 to 1219 mm

  the ranges past its balance are found to 4 mm, the motors at their peak, with the head free and
  locked - every run in which the edge touched the head run again with its tilt held - and given as
  the heights either takes past it: the head's slip clutch, 2 N.m, is ASSUMED, no part chosen

A desk's edge 715 mm up (ADR-0031's), square, each motor at its peak: at 0.20 m/s OVER 3.01 s, 90 N; at 0.75 m/s OVER 0.75 s, 418 N
  the column last touches the edge at 40.8° at 0.20 m/s and 36.7° at 0.75 m/s; past that only the drive and its own swing lift it

What the tilt-stop must do: the drive pushes until the base's pitch reaches a trigger, then it
  brakes - speed command 0, its speed loop at the 18 N.m limit - or releases - no torque, the wheels free
  the latest trigger that saves it, to 0.25°, for every case that goes past its balance: each edge and
  speed, at the coarse heights and at each range's ends, each motor at its peak, the head free; on
  carpet, and on a hard floor - no carpet drag, the tyres' grip 0.8 as accel-brake.py's - where its
  run goes past its balance too; saved, the most it pitches after the stop stays 1.0° short of its
  41.7° balance (ASSUMED margin); the edge gripping at 0.5
  each cell: the trigger, the time from first contact to it, and the pitch rate there
  edge square to the path, at 0.20 m/s
  h mm   carpet, braked       carpet, released     hard floor, braked   hard floor, released
  559    40.3° 2.20 s  16°/s  40.0° 2.18 s  16°/s  40.5° 2.09 s  17°/s  35.3° 1.80 s  19°/s
  600    40.5° 2.39 s  15°/s  40.0° 2.36 s  15°/s  40.5° 2.26 s  15°/s  35.5° 1.95 s  17°/s
  650    40.5° 2.62 s  13°/s  40.3° 2.60 s  13°/s  40.5° 2.48 s  14°/s  35.5° 2.13 s  15°/s
  700    40.5° 2.84 s  12°/s  40.3° 2.82 s  12°/s  40.5° 2.69 s  13°/s  35.5° 2.31 s  14°/s
  750    40.5° 3.06 s  11°/s  40.3° 3.04 s  11°/s  40.5° 2.90 s  11°/s  35.5° 2.49 s  13°/s
  800    40.5° 3.28 s  10°/s  40.3° 3.26 s  10°/s  40.5° 3.12 s  11°/s  35.5° 2.66 s  11°/s
  850    40.5° 3.51 s   9°/s  40.3° 3.48 s   9°/s  40.5° 3.33 s  10°/s  35.5° 2.84 s  11°/s
  900    40.5° 3.73 s   9°/s  40.3° 3.70 s   9°/s  40.5° 3.55 s   9°/s  35.5° 3.02 s  10°/s
  906    40.5° 3.76 s   8°/s  40.3° 3.73 s   9°/s  40.5° 3.57 s   9°/s  35.5° 3.04 s  10°/s
  1031   40.5° 4.47 s   7°/s  40.3° 4.44 s   8°/s  40.5° 4.25 s   8°/s  36.3° 3.51 s   8°/s
  1050   40.5° 4.55 s   8°/s  40.3° 4.52 s   8°/s  40.5° 4.33 s   8°/s  35.3° 3.75 s  12°/s
  1088   40.5° 4.74 s   7°/s  40.3° 4.70 s   7°/s  40.5° 4.51 s   7°/s  35.3° 3.84 s   9°/s
  1119   40.5° 4.70 s   7°/s  40.3° 4.66 s   7°/s  40.5° 4.47 s   7°/s  35.3° 3.77 s   8°/s
  1150   40.3° 4.81 s   7°/s  40.5° 4.85 s   6°/s  40.5° 4.61 s   7°/s  36.3° 4.02 s   7°/s
  1156   40.5° 4.91 s   4°/s  40.5° 4.91 s   4°/s  40.5° 4.67 s   5°/s  39.8° 4.54 s   7°/s
  edge square to the path, at 0.75 m/s
  h mm   carpet, braked       carpet, released     hard floor, braked   hard floor, released
  559    38.5° 0.52 s  67°/s  32.3° 0.43 s  72°/s  38.5° 0.51 s  68°/s  17.0° 0.22 s  73°/s
  600    39.0° 0.57 s  60°/s  33.1° 0.47 s  65°/s  39.0° 0.56 s  61°/s  16.8° 0.23 s  71°/s
  650    39.3° 0.63 s  53°/s  33.8° 0.53 s  58°/s  39.3° 0.62 s  54°/s  17.0° 0.26 s  67°/s
  700    39.5° 0.69 s  48°/s  34.3° 0.58 s  53°/s  39.3° 0.67 s  49°/s  17.3° 0.28 s  61°/s
  750    39.5° 0.74 s  44°/s  34.8° 0.64 s  47°/s  39.5° 0.73 s  45°/s  17.3° 0.30 s  57°/s
  800    39.5° 0.80 s  40°/s  35.0° 0.69 s  43°/s  39.5° 0.79 s  41°/s  17.3° 0.32 s  53°/s
  850    39.5° 0.85 s  38°/s  35.5° 0.75 s  40°/s  39.5° 0.84 s  38°/s  17.3° 0.34 s  50°/s
  900    39.5° 0.91 s  35°/s  35.8° 0.80 s  37°/s  39.5° 0.90 s  35°/s  17.3° 0.36 s  47°/s
  950    38.0° 1.16 s  64°/s  37.5° 0.94 s   5°/s  38.1° 1.15 s  68°/s  37.5° 0.93 s   6°/s
  1000   39.8° 1.36 s  32°/s  36.8° 1.27 s  35°/s  40.0° 1.35 s  33°/s  27.8° 0.74 s   9°/s
  1050   40.3° 1.06 s  31°/s  38.8° 1.01 s  32°/s  40.3° 1.04 s  32°/s  18.0° 0.44 s  41°/s
  1084   40.0° 1.17 s  29°/s  36.3° 1.05 s  33°/s  40.0° 1.16 s  30°/s  18.8° 0.48 s  39°/s
  1119   39.3° 1.14 s  27°/s  36.3° 1.03 s  29°/s  39.3° 1.13 s  27°/s  17.0° 0.48 s  40°/s
  1150   39.8° 1.20 s  26°/s  39.0° 1.17 s  26°/s  38.8° 1.15 s  27°/s  17.3° 0.48 s  37°/s
  1200   40.5° 1.37 s  15°/s  40.0° 1.34 s  16°/s  40.5° 1.34 s  16°/s  35.5° 1.09 s  25°/s
  1212   40.5° 1.59 s   6°/s  40.5° 1.59 s   6°/s  40.5° 1.52 s   7°/s  38.8° 1.33 s  11°/s
  edge turned 30°, at 0.20 m/s
  h mm   carpet, braked       carpet, released     hard floor, braked   hard floor, released
  559    40.5° 2.23 s  16°/s  40.0° 2.20 s  17°/s  40.5° 2.10 s  17°/s  35.3° 1.81 s  18°/s
  600    40.5° 2.41 s  15°/s  40.0° 2.38 s  15°/s  40.5° 2.27 s  15°/s  35.5° 1.96 s  16°/s
  650    40.5° 2.63 s  13°/s  40.3° 2.61 s  13°/s  40.5° 2.48 s  14°/s  35.5° 2.14 s  15°/s
  700    40.5° 2.85 s  12°/s  40.3° 2.83 s  12°/s  40.5° 2.70 s  13°/s  35.5° 2.31 s  14°/s
  750    40.5° 3.07 s  11°/s  40.3° 3.05 s  11°/s  40.5° 2.91 s  11°/s  35.5° 2.49 s  13°/s
  800    40.5° 3.29 s  10°/s  40.3° 3.27 s  10°/s  40.5° 3.12 s  11°/s  35.5° 2.67 s  11°/s
  850    40.5° 3.52 s   9°/s  40.3° 3.49 s   9°/s  40.5° 3.34 s  10°/s  35.5° 2.85 s  11°/s
  900    40.5° 3.74 s   9°/s  40.3° 3.71 s   9°/s  40.5° 3.55 s   9°/s  35.5° 3.03 s  10°/s
  947    40.5° 6.28 s  15°/s  40.0° 6.25 s  16°/s  -                    -
  1119   40.5° 4.71 s   7°/s  40.3° 4.67 s   7°/s  40.5° 4.50 s   7°/s  35.3° 3.79 s   8°/s
  1150   40.3° 4.82 s   7°/s  40.5° 4.86 s   6°/s  40.5° 4.64 s   7°/s  36.5° 4.08 s   7°/s
  1156   40.5° 4.92 s   4°/s  40.5° 4.92 s   4°/s  40.5° 4.69 s   5°/s  39.8° 4.56 s   7°/s
  edge turned 30°, at 0.75 m/s
  h mm   carpet, braked       carpet, released     hard floor, braked   hard floor, released
  559    38.5° 0.53 s  67°/s  32.3° 0.44 s  72°/s  38.6° 0.52 s  68°/s  16.3° 0.22 s  80°/s
  600    39.0° 0.58 s  60°/s  33.1° 0.48 s  65°/s  39.1° 0.56 s  61°/s  16.8° 0.24 s  72°/s
  650    39.3° 0.63 s  54°/s  33.8° 0.53 s  57°/s  39.3° 0.62 s  55°/s  17.0° 0.26 s  67°/s
  700    39.3° 0.69 s  48°/s  34.3° 0.59 s  52°/s  39.3° 0.67 s  49°/s  17.3° 0.28 s  62°/s
  750    39.3° 0.74 s  44°/s  34.8° 0.64 s  48°/s  39.3° 0.73 s  45°/s  17.6° 0.31 s  57°/s
  800    39.5° 0.80 s  41°/s  35.0° 0.69 s  44°/s  39.3° 0.78 s  41°/s  17.5° 0.33 s  53°/s
  850    39.5° 0.86 s  37°/s  35.5° 0.75 s  40°/s  39.5° 0.84 s  38°/s  17.5° 0.35 s  50°/s
  900    39.5° 0.91 s  35°/s  35.8° 0.81 s  38°/s  39.5° 0.90 s  35°/s  17.5° 0.37 s  47°/s
  950    38.5° 0.96 s  10°/s  38.5° 0.96 s  10°/s  40.0° 1.22 s  38°/s  38.5° 0.95 s  12°/s
  1000   39.8° 1.31 s  43°/s  35.5° 1.21 s  46°/s  39.8° 1.28 s  46°/s  30.3° 0.78 s  11°/s
  1050   39.8° 1.54 s  31°/s  37.3° 1.42 s  21°/s  40.5° 1.50 s  25°/s  28.0° 0.78 s   2°/s
  1084   40.0° 1.19 s  29°/s  36.5° 1.07 s  33°/s  40.0° 1.17 s  29°/s  19.8° 0.51 s  38°/s
  1119   39.3° 1.14 s  27°/s  36.3° 1.04 s  28°/s  39.3° 1.13 s  27°/s  17.3° 0.49 s  39°/s
  1150   39.0° 1.17 s  26°/s  39.0° 1.17 s  26°/s  38.8° 1.15 s  27°/s  17.5° 0.49 s  37°/s
  1200   40.5° 1.37 s  16°/s  40.0° 1.34 s  16°/s  40.5° 1.35 s  16°/s  35.5° 1.09 s  25°/s
  1212   40.5° 1.62 s   5°/s  40.5° 1.62 s   5°/s  40.5° 1.55 s   6°/s  39.0° 1.36 s  10°/s
  edge turned 60°, at 0.20 m/s
  h mm   carpet, braked       carpet, released     hard floor, braked   hard floor, released
  559    40.5° 3.16 s  16°/s  40.0° 3.13 s  16°/s  40.5° 2.78 s  17°/s  35.5° 2.50 s  18°/s
  600    40.5° 3.38 s  15°/s  40.0° 3.35 s  15°/s  40.5° 2.99 s  15°/s  35.5° 2.68 s  17°/s
  650    40.5° 3.64 s  13°/s  40.3° 3.62 s  13°/s  40.5° 3.12 s  14°/s  35.5° 2.77 s  15°/s
  700    40.5° 3.67 s  12°/s  40.3° 3.64 s  12°/s  40.5° 3.28 s  13°/s  35.5° 2.90 s  14°/s
  750    40.5° 3.86 s  11°/s  40.3° 3.84 s  11°/s  40.5° 3.47 s  11°/s  35.8° 3.08 s  13°/s
  800    40.5° 4.03 s  10°/s  40.3° 4.01 s  10°/s  40.5° 3.60 s  10°/s  35.8° 3.17 s  11°/s
  850    40.5° 4.16 s   9°/s  40.3° 4.13 s   9°/s  40.5° 3.76 s  10°/s  35.8° 3.29 s  11°/s
  900    40.5° 4.29 s   9°/s  40.3° 4.26 s   9°/s  40.5° 3.93 s   9°/s  35.8° 3.43 s  10°/s
  950    40.5° 4.40 s  12°/s  40.3° 4.38 s  10°/s  40.5° 4.04 s  11°/s  39.5° 3.96 s  12°/s
  962    40.5° 4.41 s  13°/s  40.3° 4.39 s  11°/s  40.5° 4.05 s  12°/s  39.5° 3.97 s  11°/s
  1122   40.5° 6.63 s   7°/s  40.3° 6.59 s   7°/s  40.5° 6.34 s   7°/s  35.3° 5.63 s   8°/s
  1150   40.3° 6.64 s   7°/s  40.5° 6.68 s   6°/s  40.5° 6.35 s   7°/s  36.3° 5.76 s   7°/s
  1153   40.3° 6.65 s   6°/s  40.5° 6.69 s   6°/s  40.5° 6.36 s   6°/s  37.8° 5.97 s   7°/s
  edge turned 60°, at 0.75 m/s
  h mm   carpet, braked       carpet, released     hard floor, braked   hard floor, released
  559    33.0° 0.53 s  66°/s  28.8° 0.47 s  67°/s  32.0° 0.50 s  69°/s  18.0° 0.31 s  75°/s
  600    36.8° 0.63 s  62°/s  33.0° 0.56 s  59°/s  35.8° 0.59 s  60°/s  18.1° 0.32 s  71°/s
  650    39.1° 0.70 s  61°/s  34.0° 0.62 s  60°/s  38.8° 0.68 s  64°/s  18.5° 0.34 s  64°/s
  700    39.5° 0.77 s  50°/s  35.0° 0.68 s  53°/s  39.5° 0.74 s  53°/s  19.3° 0.37 s  57°/s
  750    39.3° 0.83 s  45°/s  35.0° 0.73 s  42°/s  39.3° 0.81 s  41°/s  20.8° 0.41 s  51°/s
  800    38.5° 0.86 s  41°/s  35.3° 0.79 s  43°/s  38.5° 0.84 s  42°/s  22.8° 0.48 s  44°/s
  850    38.5° 0.91 s  37°/s  35.5° 0.84 s  40°/s  38.8° 0.90 s  38°/s  24.3° 0.55 s  38°/s
  900    38.8° 0.97 s  35°/s  35.8° 0.89 s  37°/s  38.8° 0.95 s  36°/s  23.5° 0.56 s  36°/s
  950    39.8° 1.07 s  34°/s  37.8° 1.02 s  30°/s  39.8° 1.04 s  35°/s  27.5° 0.70 s  40°/s
  1000   39.8° 1.13 s  46°/s  37.8° 1.09 s  36°/s  39.8° 1.09 s  46°/s  31.5° 0.88 s  27°/s
  1050   40.3° 1.99 s  27°/s  38.3° 1.92 s  29°/s  39.8° 1.90 s  31°/s  29.0° 1.21 s   9°/s
  1088   39.8° 1.35 s  28°/s  36.5° 1.24 s  32°/s  40.0° 1.32 s  29°/s  22.3° 0.71 s  36°/s
  1122   39.3° 1.27 s  27°/s  36.5° 1.17 s  29°/s  39.3° 1.24 s  27°/s  19.8° 0.65 s  33°/s
  1150   39.0° 1.25 s  26°/s  39.0° 1.25 s  26°/s  40.0° 1.27 s  26°/s  19.3° 0.59 s  34°/s
  1200   40.5° 1.47 s  15°/s  40.3° 1.45 s  15°/s  40.5° 1.43 s  16°/s  35.5° 1.18 s  25°/s
  1212   40.5° 1.71 s   5°/s  40.5° 1.71 s   5°/s  40.5° 1.64 s   7°/s  39.0° 1.45 s  10°/s

  the least trigger on each edge, and its case (h mm, m/s)
  edge                 carpet, braked       carpet, released     hard floor, braked   hard floor, released
  square to the path   38.0° (950, 0.75)    32.3° (559, 0.75)    38.1° (950, 0.75)    16.8° (600, 0.75)
  turned 30°           38.5° (950, 0.75)    32.3° (559, 0.75)    38.6° (559, 0.75)    16.3° (559, 0.75)
  turned 60°           33.0° (559, 0.75)    28.8° (559, 0.75)    32.0° (559, 0.75)    18.0° (559, 0.75)

The edge's grip, ASSUMED 0.5, swept from 0.20 to 0.80 where the stop binds, and down to 0.00 on
  the edges turned 42.5° to 60°: at the 0.75 m/s cruise cap, on each edge above and turned 42.5°, 45°, 47.5°, 50°, 52.5°, 55°, 57.5°, at
  the lowest height that goes past its balance - at a grip under 0.20, at that grip's own lowest too -
  at 0.5 and where the edge's least braking trigger stands at 0.5, wherever it goes past at that
  grip too, h mm: 0°, 559 and 950; 30°, 559 and 950; 42.5°, 559; 45°, 559; 47.5°, 559; 50°, 559; 52.5°, 559; 55°, 559; 57.5°, 559; 60°, 559
  at 0.5 the slow approach's least braking trigger is 40.3°, the cap's 32.0°, and each edge's least at
  the cap stands at h 950, 950, 559 mm, against the low end of its range, 559, 559, 559 mm
  each cell: the least of the latest triggers that save it over those edges and heights, its edge
  and h, mm; - where no run there goes past its balance
  grip   carpet, braked       carpet, released     hard floor, braked   hard floor, released
  0.00   12.3° (45°, 559)     10.5° (45°, 559)     12.3° (45°, 559)     12.3° (42.5°, 559)
  0.05   14.3° (47.5°, 559)   12.3° (47.5°, 559)   14.3° (47.5°, 559)   12.6° (45°, 559)
  0.10   17.0° (50°, 559)     14.5° (50°, 559)     16.8° (50°, 559)     12.8° (47.5°, 559)
  0.15   19.3° (52.5°, 559)   16.8° (50°, 559)     19.0° (50°, 559)     13.3° (50°, 559)
  0.20   20.5° (52.5°, 559)   18.0° (52.5°, 559)   20.1° (52.5°, 559)   14.0° (52.5°, 559)
  0.25   23.0° (55°, 559)     20.3° (55°, 559)     22.3° (55°, 559)     14.5° (52.5°, 559)
  0.30   25.8° (55°, 559)     22.5° (55°, 559)     24.5° (55°, 559)     15.3° (52.5°, 559)
  0.35   28.0° (57.5°, 559)   24.6° (57.5°, 559)   27.0° (57.5°, 559)   15.8° (52.5°, 559)
  0.40   30.0° (57.5°, 559)   26.5° (57.5°, 559)   28.8° (57.5°, 559)   16.3° (0°, 559)
  0.45   31.8° (57.5°, 559)   27.8° (57.5°, 559)   30.5° (57.5°, 559)   16.3° (30°, 559)
  0.50   33.0° (60°, 559)     28.8° (60°, 559)     32.0° (60°, 559)     16.3° (30°, 559)
  0.60   35.0° (60°, 559)     30.8° (60°, 559)     34.0° (60°, 559)     16.3° (0°, 559)
  0.80   37.3° (52.5°, 559)   32.3° (50°, 559)     36.0° (60°, 559)     16.5° (0°, 559)

  over every grip swept, down to 0.00:
  a braking stop must act by 12.3° of base pitch, 0.25 s after first contact, pitching 64°/s
    (45°-turned edge, h 559 mm, 0.75 m/s, on carpet, the edge gripping at 0.00)
    at that grip, on the edges beside it: turned 42.5°, 20.5°, turned 47.5°, 19.0°
    the least at each grip: 0.00 12.3°, 0.05 14.3°, 0.10 16.8°, 0.15 19.0°, 0.20 20.1°, 0.25 22.3°; still falling at 0.00, a frictionless edge
    soonest, 0.24 s after first contact, by 12.3°, pitching 65°/s
    (45°-turned edge, h 559 mm, 0.75 m/s, on a hard floor, the edge gripping at 0.00)
    tried trigger by trigger at the binding case, 0.25° apart, rather than halved:
    with the ASSUMED 1.0° margin, every trigger to 12.26° saves it, and every one from 12.52° fails;
    past its balance, none to 12.26° takes it there, and every one from 38.80° does; between, some do and some do not
  from a 0.20 grip up - below it the grip is ASSUMED unusual for PETG on a painted or laminate edge:
  a braking stop must act by 20.1° of base pitch, 0.34 s after first contact, pitching 78°/s
    (52.5°-turned edge, h 559 mm, 0.75 m/s, on a hard floor, the edge gripping at 0.20)
    at that grip, on the edges beside it: turned 50°, 24.6°, turned 55°, 21.8°
    with the edge gripping at its ASSUMED 0.5, by 32.0° (60°-turned edge, h 559 mm, 0.75 m/s, on a hard floor)
    tried trigger by trigger at the binding case, 0.25° apart, rather than halved:
    with the ASSUMED 1.0° margin, every trigger to 20.05° saves it, and every one from 20.29° fails;
    past its balance, none to 20.76° takes it there, and every one from 40.07° does; between, some do and some do not
  over every grip swept, down to 0.00:
  a release must act by 10.5° of base pitch, 0.22 s after first contact, pitching 61°/s
    (45°-turned edge, h 559 mm, 0.75 m/s, on carpet, the edge gripping at 0.00)
    at that grip, on the edges beside it: turned 42.5°, 12.3°, turned 47.5°, 15.5°
    the least at each grip: 0.00 10.5°, 0.05 12.3°, 0.10 12.8°, 0.15 13.3°, 0.20 14.0°, 0.25 14.5°; still falling at 0.00, a frictionless edge
    soonest, 0.21 s after first contact, by 16.0°, pitching 79°/s
    (square edge, h 559 mm, 0.75 m/s, on a hard floor, the edge gripping at 0.20)
    tried trigger by trigger at the binding case, 0.25° apart, rather than halved:
    with the ASSUMED 1.0° margin, every trigger to 10.52° saves it, and every one from 10.76° fails;
    past its balance, none to 10.52° takes it there, and every one from 32.84° does; between, some do and some do not
    on carpet by 10.5° (45°-turned edge, h 559 mm, 0.75 m/s, the edge gripping at 0.00);
    on a hard floor by 12.3° (42.5°-turned edge, h 559 mm, 0.75 m/s, the edge gripping at 0.00):
    released, the wheels roll free, so a release rests on the floor's drag - on carpet,
    motor-torque.py's ASSUMED drag
  from a 0.20 grip up - below it the grip is ASSUMED unusual for PETG on a painted or laminate edge:
  a release must act by 14.0° of base pitch, 0.26 s after first contact, pitching 72°/s
    (52.5°-turned edge, h 559 mm, 0.75 m/s, on a hard floor, the edge gripping at 0.20)
    at that grip, on the edges beside it: turned 50°, 14.0°, turned 55°, 15.3°
    soonest, 0.21 s after first contact, by 16.0°, pitching 79°/s
    (square edge, h 559 mm, 0.75 m/s, on a hard floor, the edge gripping at 0.20)
    with the edge gripping at its ASSUMED 0.5, by 16.3° (30°-turned edge, h 559 mm, 0.75 m/s, on a hard floor)
    tried trigger by trigger at the binding case, 0.25° apart, rather than halved:
    with the ASSUMED 1.0° margin, every trigger to 14.01° saves it, and every one from 14.30° fails;
    past its balance, none to 14.30° takes it there, and every one from 24.02° does; between, some do and some do not
    on carpet by 18.0° (52.5°-turned edge, h 559 mm, 0.75 m/s, the edge gripping at 0.20);
    on a hard floor by 14.0° (52.5°-turned edge, h 559 mm, 0.75 m/s, the edge gripping at 0.20):
    released, the wheels roll free, so a release rests on the floor's drag - on carpet,
    motor-torque.py's ASSUMED drag
  a pitch limit and a reaction time computed on the model, with the edge's and the tyres' grip
  ASSUMED: not a safe speed, and not from any sensor's frame rate. The driver's braking is its
  speed loop and its torque limit only; its real braking behaviour is not modelled

Where an edge wedges it, the drive pushing on: each run above that stays up, held at rest 4 s more
  each cell, for each shape the edge bears on, its steady push, N, the mean over that time; then the
  drive tyres' load, N, what holds the drive back - its torque, at the limit, or the tyres' grip, as
  they spin (left/right where they differ) - and the base's pitch
  edge                 h mm   pushes on               0.20 m/s, peak            0.20 m/s, capped          0.75 m/s, peak            0.75 m/s, capped
  square to the path   300    the LiDAR               300 N                     256 N                     313 N                     252 N
                              the drive tyres         379 N, grip, 0.1°         349 N, torque, -0.0°      386 N, grip, 0.0°         352 N, torque, 0.0°
  square to the path   350    the column              411 N                     242 N                     427 N                     241 N
                              the LiDAR               230 N                     101 N                     230 N                     101 N
                              the drive tyres         548 N, torque, 5.1°       404 N, torque, 5.1°       549 N, torque, 5.1°       404 N, torque, 5.1°
  square to the path   400    the column              416 N                     245 N                     424 N                     246 N
                              the LiDAR               301 N                     146 N                     300 N                     146 N
                              the drive tyres         667 N, torque, 11.9°      477 N, torque, 11.9°      669 N, torque, 11.9°      477 N, torque, 11.9°
  square to the path   450    the column              428 N                     251 N                     428 N                     255 N
                              the LiDAR               413 N                     216 N                     412 N                     216 N
                              the drive tyres         834 N, torque, 19.4°      579 N, torque, 19.4°      834 N, torque, 19.4°      581 N, torque, 19.4°
  square to the path   500    the column              441 N                     261 N                     467 N                     279 N
                              the LiDAR               622 N                     346 N                     622 N                     346 N
                              the drive tyres         1103 N, torque, 28.1°     745 N, torque, 28.1°      1126 N, torque, 28.1°     762 N, torque, 28.1°
  square to the path   550    the column              335 N                     214 N                     358 N                     218 N
                              the LiDAR               1104 N                    649 N                     1112 N                    651 N
                              the drive tyres         1546 N, torque, 39.3°     1034 N, torque, 39.2°     1571 N, torque, 39.3°     1038 N, torque, 39.2°
  square to the path   950    the camera's screw head 188 N                     190 N                     -                         -
                              the drive tyres         105 N, grip, 35.5°        105 N, grip, 35.5°        OVER                      OVER
  square to the path   1000   the camera's screw head -                         211 N                     -                         -
                              the drive tyres         not held, 25.2°           78 N, grip, 24.9°         OVER                      OVER
  square to the path   1100   the fork bolts' heads   2132 N                    1175 N                    2253 N                    1237 N
                              the head                35 N                      36 N                      174 N                     171 N
                              the drive tyres         2372 N, torque, 1.9°      1428 N, torque, 1.8°      2461 N, torque, 2.0°      1456 N, torque, 1.9°
  turned 30°           350    the column              271 N                     215 N                     246 N                     214 N
                              the LiDAR               211 N                     107 N                     149 N                     106 N
                              the drive tyres         474 N, grip/torque, 5.1°  395 N, torque, 5.1°       379 N, grip/torque, 5.1°  394 N, torque, 5.1°
  turned 30°           400    the column              324 N                     228 N                     272 N                     221 N
                              the LiDAR               285 N                     155 N                     202 N                     159 N
                              the drive tyres         614 N, grip/torque, 11.9° 469 N, torque, 11.9°      493 N, grip/torque, 11.8° 465 N, torque, 11.9°
  turned 30°           450    the column              376 N                     219 N                     382 N                     218 N
                              the LiDAR               424 N                     225 N                     423 N                     228 N
                              the drive tyres         804 N, torque, 19.4°      562 N, torque, 19.4°      807 N, torque, 19.4°      559 N, torque, 19.4°
  turned 30°           500    the column              345 N                     201 N                     369 N                     211 N
                              the LiDAR               628 N                     351 N                     626 N                     350 N
                              the drive tyres         1035 N, torque, 28.1°     705 N, torque, 28.1°      1050 N, torque, 28.1°     708 N, torque, 28.1°
  turned 30°           550    the column              217 N                     141 N                     229 N                     144 N
                              the LiDAR               1079 N                    633 N                     1082 N                    634 N
                              the drive tyres         1441 N, torque, 39.3°     970 N, torque, 39.2°      1453 N, torque, 39.3°     972 N, torque, 39.2°
  turned 30°           1100   the fork bolts' heads   2115 N                    1172 N                    2220 N                    1250 N
                              the head                45 N                      40 N                      180 N                     174 N
                              the drive tyres         2355 N, torque, 2.0°      1425 N, torque, 1.9°      2432 N, torque, 2.0°      1474 N, torque, 1.9°
  turned 60°           350    the column              229 N                     -                         238 N                     -
                              the LiDAR               102 N                     -                         93 N                      -
                              the drive tyres         346 N, grip/torque, 5.1°  not held, 0.6°            353 N, grip/torque, 5.1°  not held, 0.4°
  turned 60°           400    the column              225 N                     -                         227 N                     -
                              the LiDAR               133 N                     -                         134 N                     -
                              the drive tyres         410 N, grip/torque, 11.8° not held, 5.3°            398 N, grip/torque, 11.7° not held, 2.4°
  turned 60°           450    the column              215 N                     172 N                     201 N                     161 N
                              the LiDAR               194 N                     243 N                     189 N                     76 N
                              the drive tyres         466 N, grip/torque, 19.2° 515 N, torque, 19.4°      445 N, grip/torque, 17.3° 359 N, grip/torque, 19.2°
  turned 60°           500    the column              195 N                     -                         173 N                     -
                              the LiDAR               290 N                     -                         277 N                     -
                              the drive tyres         544 N, grip/torque, 27.7° not held, 27.9°           523 N, grip/torque, 25.3° not held, 28.2°
  turned 60°           550    the column              219 N                     -                         170 N                     -
                              the LiDAR               1079 N                    -                         710 N                     628 N
                              the drive tyres         1441 N, torque, 39.3°     not held, 18.3°           1005 N, grip/torque, 38.7°865 N, torque, 39.2°
  turned 60°           1100   the tilt fork's plate   837 N                     418 N                     807 N                     -
                              the head                74 N                      51 N                      96 N                      -
                              the drive tyres         1075 N, grip/torque, 2.7° 672 N, grip/torque, 2.6°  1048 N, grip/torque, 2.5° not held, 2.7°
  turned 60°           1300   the head                2415 N                    1978 N                    -                         -
                              the drive tyres         2571 N, torque, -0.0°     2027 N, torque, -0.1°     not held, 21.9°           not held, 21.9°
  the steady push is what the drive puts through the part for as long as it pushes: neither the
  driver's overload timing nor a stall detection is modelled
  the stiffest: the head, 60°-turned edge, h 1300 mm, at 0.20 m/s, the motors at their peak:
  2415 N, the drive tyres carrying 2571 N; at a 10 ms contact, against MuJoCo's default 20 ms, 4037 N
  held short of the 20.1° braking trigger, from a 0.20 grip up, so a tilt-stop set there never acts:
  each such edge and h, its run with the stiffest steady push, the most it pitches - marked * where
  that is short of the 12.3° trigger over every grip too - and its push at MuJoCo's default contact
  and at a 10 ms one
    square to the path   300    the LiDAR               0.75 m/s, peak        0.1°*   313 N, 310 N
    square to the path   350    the column              0.75 m/s, peak        5.6°*   427 N, 420 N
    square to the path   400    the column              0.75 m/s, peak        12.6°   424 N, 411 N
    square to the path   450    the column              0.20 m/s, peak        19.5°   428 N, 431 N
    square to the path   1100   the fork bolts' heads   0.75 m/s, peak        2.1°*   2253 N, 2166 N
    turned 30°           350    the column              0.20 m/s, peak        5.2°*   271 N, 313 N
    turned 30°           400    the column              0.20 m/s, peak        12.0°*  324 N, 325 N
    turned 30°           450    the LiDAR               0.20 m/s, peak        19.5°   424 N, 430 N
    turned 30°           1100   the fork bolts' heads   0.75 m/s, peak        2.1°*   2220 N, 2157 N
    turned 60°           350    the column              0.75 m/s, peak        5.1°*   238 N, 233 N
    turned 60°           400    the column              0.75 m/s, peak        12.1°*  227 N, 223 N
    turned 60°           450    the LiDAR               0.20 m/s, capped      19.4°   243 N, 246 N
    turned 60°           1100   the tilt fork's plate   0.20 m/s, peak        2.7°*   837 N, 808 N
    turned 60°           1300   the head                0.20 m/s, peak        0.0°*   2415 N, 4037 N
  where the stiffer contact moves it, the push is locked in by friction and the contact sets it as
  much as the drive does

The LiDAR, where an edge wedges on it, each motor at its peak, in its own frame, the robot's: the
  steady push on it, with the least and most of its means over each 0.25 s of the 4 s held; the push
  across the lid and down into it, and its moment about the adapter's underside on the LiDAR's axis
  (X 245, Z 253), each as that least and most
  edge                 h mm   speed     steady push         across        down          moment
  square to the path   300    0.20 m/s  300 N (286-315)     272-297 N     88-106 N      9.2-10.0 N.m
                              0.75 m/s  313 N (245-354)     234-330 N     71-133 N      9.3-11.8 N.m
  square to the path   350    0.20 m/s  230 N (230-231)     20-27 N       229-230 N     6.5-6.8 N.m
                              0.75 m/s  230 N (229-237)     2-45 N        229-236 N     6.9-10.7 N.m
  square to the path   400    0.20 m/s  301 N (300-304)     62-79 N       294-294 N     5.8-6.7 N.m
                              0.75 m/s  300 N (299-300)     43-62 N       294-296 N     6.7-7.9 N.m
  square to the path   450    0.20 m/s  413 N (412-417)     137-161 N     385-388 N     4.2-5.7 N.m
                              0.75 m/s  412 N (412-417)     137-158 N     385-388 N     4.4-5.7 N.m
  square to the path   500    0.20 m/s  622 N (622-624)     294-344 N     520-548 N     0.2-2.3 N.m
                              0.75 m/s  622 N (622-623)     277-293 N     549-558 N     2.3-3.5 N.m
  square to the path   550    0.20 m/s  1104 N (1046-1167)  763-877 N     578-883 N     13.0-30.2 N.m
                              0.75 m/s  1112 N (1045-1171)  762-826 N     640-888 N     12.8-25.1 N.m
  turned 30°           350    0.20 m/s  211 N (205-225)     94-115 N      182-194 N     0.3-1.3 N.m
                              0.75 m/s  149 N (135-174)     47-70 N       127-159 N     1.7-3.5 N.m
  turned 30°           400    0.20 m/s  285 N (283-292)     126-137 N     254-258 N     2.3-2.5 N.m
                              0.75 m/s  202 N (141-298)     62-160 N      126-257 N     1.8-3.2 N.m
  turned 30°           450    0.20 m/s  424 N (421-436)     197-242 N     363-372 N     1.6-2.6 N.m
                              0.75 m/s  423 N (421-431)     195-226 N     367-373 N     1.6-2.7 N.m
  turned 30°           500    0.20 m/s  628 N (625-639)     362-432 N     471-509 N     3.0-8.4 N.m
                              0.75 m/s  626 N (624-630)     357-393 N     492-512 N     2.6-5.3 N.m
  turned 30°           550    0.20 m/s  1079 N (1059-1105)  810-895 N     568-752 N     20.2-31.6 N.m
                              0.75 m/s  1082 N (1058-1109)  807-885 N     581-760 N     19.8-30.5 N.m
  turned 60°           350    0.20 m/s  102 N (100-105)     49-50 N       87-92 N       0.8-1.0 N.m
                              0.75 m/s  93 N (91-102)       46-47 N       78-91 N       0.7-1.1 N.m
  turned 60°           400    0.20 m/s  133 N (131-136)     74-76 N       109-113 N     0.9-1.3 N.m
                              0.75 m/s  134 N (134-134)     75-75 N       111-111 N     1.2-1.2 N.m
  turned 60°           450    0.20 m/s  194 N (193-195)     116-118 N     154-155 N     0.9-1.0 N.m
                              0.75 m/s  189 N (189-190)     120-121 N     145-147 N     0.3-0.3 N.m
  turned 60°           500    0.20 m/s  290 N (279-297)     180-199 N     214-221 N     0.2-0.9 N.m
                              0.75 m/s  277 N (276-277)     195-197 N     195-196 N     1.7-1.8 N.m
  turned 60°           550    0.20 m/s  1079 N (1059-1103)  811-889 N     577-748 N     20.4-30.9 N.m
                              0.75 m/s  710 N (303-1079)    229-828 N     198-692 N     3.6-24.3 N.m
  lidar-mount.py sizes the mount for 515 N across it at Z 283.3, 15.6 N.m about the adapter's underside
  the ranges show how each moves as the contact settles: the split across and down, and the moment
  it sets, more than the total
  the most push on it in any run, its impact, is one this model cannot size:
  1071 N at 0.20 m/s and 2851 N at 0.75 m/s, where the robot brings 0.57 J and 8.06 J (½mv²)
  at a 10 ms contact against MuJoCo's default 20 ms, the 0.75 m/s one (30°-turned edge, h 550 mm) is 5891 N
  against 2851 N

A saved robot at rest, the edge gripping at 0.5: braked on carpet at the latest trigger that saves it,
  held 4 s, then under each of these, the drive braked unless said: a pull held 8 s; the floor
  tilted in over 10 s, then held 8 s; the drive unpowered, watched 30 s; backing out, 8 s
  the binding case, the one that binds a braked stop on carpet at that grip: 60°-turned edge, h 559 mm, 0.75 m/s
  the desk: square edge, h 715 mm, 0.75 m/s
                                            the binding case              the desk
  its most pitch after the stop             40.6°                         40.7°
  leaning, at rest                          36.1°, 5.6° short             40.7°, 1.0° short
  the least steady pull back at the head    5.4 N                         1.0 N
  facing up the 1:12 ramp (4.8°)            holds, 0.9° in hand           past its balance
  facing up a 1° slope                      holds, 4.6° in hand           past its balance
  unpowered on carpet                       holds, at 27.8° after 30 s    holds, at 40.4° after 30 s
  unpowered on a hard floor                 on its wheels in 1.0 s        on its wheels in 2.5 s
  backing out at 0.10 m/s                   on its wheels in 3.4 s        on its wheels in 5.4 s
  the stop keeps its ASSUMED 1.0° margin on the most it pitches; at rest it has only the reserve
  above: the stop alone does not hold it - what takes it past its balance:
    the binding case: a 5.4 N pull at the head
    the desk: a 1.0 N pull at the head, the 1:12 ramp, a 1° slope
  backing out at 0.10 m/s stands it up

  ASSUMED: everything sim_model.py and motor-torque.py assume; the slab rigid, 25 mm thick and
  gripping at 0.5, and from 0.00 to 0.80 where the stop binds; the head's slip clutch at 2 N.m, no
  part chosen; the carpet's drag, on which a release rests, and a hard floor as none; a stop saved
  only 1.0° short of its balance; contact only with the model's shapes - the base's box, the
  column's two, the head's, and the boxes round the parts that stand proud of them, each from its
  parts' bounding box in the CAD dump: the LiDAR, the depth camera, the camera's tongue,
  the camera's screw head, the top plug's flange, the tilt fork's plate, the fork bolts' heads
  the boxes square off round parts: the LiDAR's head, its front corners 14.5 mm out; the mast cover's
  rounded corners, 2.5 mm out; the fork bolts' heads and the camera's screw head, up to 2.0 mm
  not covered: the parts drawn with no shape of their own - the depth camera's bracket and pivots,
  out to X 40.5 behind its tongue's 55.0; the fork's arms beside the head, out to Y 110.5 against the
  head's 97.5; the trigger search with the drive capped or the head locked; a desk that gives, or
  one with a modesty panel or a drawer below its top
```

## How far to trust it

- **ASSUMED**: everything `sim_model.py` and `motor-torque.py` assume - the
  tyres' grip, the carpet's drag, the driver's speed loop as a pure gain -
  and here the slab rigid and 25 mm thick, gripping at 0.5 and, where the
  stop binds, at 0.00 to 0.80; the head's slip clutch at 2 N.m, no part
  chosen; the carpet's drag, on which a release rests, and a hard floor as
  none; and a stop saved only 1.0° short of its balance.
- **The driver's braking** is its speed loop and its torque limit only: its
  real braking behaviour, its ramps and its faults, is not modelled, and nor
  is any power-off brake, its overload timing or a stall detection. The stop
  takes effect at the trigger itself: the time to detect the pitch and to
  act is the software phase's to set, below the triggers here.
- **Only the model's shapes meet the edge**: the base's box, the column's
  two, the head's, and the boxes round the parts that stand proud of them,
  each from its parts' bounding box in the CAD dump. The boxes square off
  round parts: the LiDAR's head, its front corners 14.5 mm out; the mast
  cover's rounded corners, 2.5 mm out; the fork bolts' heads and the
  camera's screw head, up to 2.0 mm. Drawn with no shape of their own, and
  so not covered: the depth camera's bracket and pivots, out to X 40.5
  behind its tongue's 55.0; and the fork's arms beside the head, out to
  Y 110.5 against the head's 97.5.
- **Impacts are the sim's least reliable part**, as in the
  [rear-drive runs](rear-drive.md): the hit at the cap and the most push on
  a part are hits this model cannot size, resting on contact softness MuJoCo
  assumes. The steady push in a wedge is what the drive puts through the
  part while it pushes, and is robust, but where a stiffer contact moves it
  the contact sets it as much as the drive does.
- **Not covered**: the trigger search with the drive capped or the head
  held; slab thicknesses other than 25 mm; a desk that gives, or one with a
  modesty panel or a drawer below its top; the robot's sensors and whether
  they see the edge in time. The
  [validation plan](../../docs/validation-plan.md) tests the stop at a desk
  edge on the built robot, and the backing out after it.
