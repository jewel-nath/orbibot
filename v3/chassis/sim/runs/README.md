# Sim records

MuJoCo records of OrbiBot: how the six-wheel base (v2) gets stuck, what the
rear-drive layout (B) changes, and the drawn v3, the design, run through the
same tests. Everything here is simulated, not measured: no robot has been
built or tested. Each folder's own README lists its results and videos and
links the documents that explain them.

| folder | what it holds | status |
|---|---|---|
| [2026-10-13-v3-page](2026-10-13-v3-page/README.md) | the drawn v3's demos for the project page: eight videos of the tests' own `--view` runs with the text overlay off, and a still of each in `posters/`; no results of its own | kept for the page; its figures are the v3 recordings in `chassis/checks/recorded/sim/` |
| [2026-10-07-1351](2026-10-07-1351/README.md) | every test: v2's six-wheel tests and the rear-drive study (layouts A and B against v2, with the driver capped and the turning circle); 6 result files, 17 videos | complete, and v2's current record |
| [2026-10-07-1316](2026-10-07-1316/README.md) | the same, before the rear-drive study gained its capped-driver and turning sections | kept; 1351 has everything it has |
| [2026-10-07-1234](2026-10-07-1234/README.md) | v2's six-wheel tests only, with the same results as 1351 | kept as the six-wheel record |
| [2026-10-04-1718](2026-10-04-1718/README.md) | the first six-wheel record | its spring rows in `motor-torque.txt` came before a tyre-contact fix in the sim and understate what springs did; its rigid v2 results match the later records |

## Why the six-wheel base gets stuck

v2 stands on six rigid wheels: its two drive wheels sit mid-way between a
front and a rear caster pair. When the front casters climb a step, the robot
pivots about the rear casters and lifts the drive axle 56 % of the step's
height, 11.1 mm at a 20 mm cable protector. The drive tyres leave the floor
and spin. In the sim v2 is held at its front casters by every step from 5 to
20 mm, slowly or at full speed, and in reverse at its rear casters. The
motors are never short of torque; the layout takes away their grip.

Layout B puts the two motors at the rear and keeps two casters in front, so
nothing behind the drive wheels can lift them. In the sim it crossed every
20 mm square step and cable protector it was given, forward and in reverse,
at 0.2 and 0.8 m/s, also with each motor held to 10.55 N·m. The slow
square-step crossings rest on the tyre grip the sim assumes, which is not
measured yet; the bevelled protector asks less of the tyres.

## The drawn v3

v3 is that layout drawn: two casters in front, two motors at the rear. On
the drawn model the sim crosses every step and protector B crossed, and at
the cruise cap too, and its tip, crossing and braking figures stay within a
few per cent of B's but the differences it names. It can also drive itself
over backward when its column or head meets an edge above it, so the
overhang test sets what the software tilt-stop must do.
chassis/sim/v3-in-the-sim.md has the
figures.

## The videos to watch

v3, all in [2026-10-13-v3-page/videos](2026-10-13-v3-page/videos):

| video | what to notice |
|---|---|
| [v3-protector.mp4](2026-10-13-v3-page/videos/v3-protector.mp4) | the drawn v3 into the cable protector at the cruise cap: the casters climb, the nose rocks and it drives on |
| [v3-reverse.mp4](2026-10-13-v3-page/videos/v3-reverse.mp4) | backing over the protector: the drive wheels climb first and pull the casters after them |
| [v3-turn.mp4](2026-10-13-v3-page/videos/v3-turn.mp4) | turning on the spot about the middle of its rear axle |
| [v3-tilt.mp4](2026-10-13-v3-page/videos/v3-tilt.mp4) | a table tilting under the parked robot until it tips backward over its drive axle |
| [v3-push.mp4](2026-10-13-v3-page/videos/v3-push.mp4) | a steady push at the head, growing until it tips the robot backward |
| [v3-stop.mp4](2026-10-13-v3-page/videos/v3-stop.mp4) | stopping from the brief's cruise speed as hard as the motors can: the tyres slip and it stays flat |
| [v3-desk.mp4](2026-10-13-v3-page/videos/v3-desk.mp4) | into a desk's edge at the cruise cap with the drive pushing on: it goes over backward |
| [v3-desk-stop.mp4](2026-10-13-v3-page/videos/v3-desk-stop.mp4) | the same, braked at the latest pitch that still saves it: it stays up, leaning on the edge |

v2 and layouts A and B, all in 2026-10-07-1351/videos:

| video | what to notice |
|---|---|
| motor-torque-step.mp4 | v2 into a 20 mm step at cruise: the front casters climb, the drive tyres lift off and spin, and it stops |
| rear-drive-v2-protector.mp4 | v2 into a 20 mm cable protector at 0.8 m/s: held at the front casters |
| rear-drive-B-protector.mp4 | layout B into the same protector: its nose rocks up about 10° and it drives on |
| rear-drive-B-reverse.mp4 | B backing over the protector: the drive wheels climb first and pull the casters after them |
| rear-drive-A-protector.mp4 | layout A, motors at the rear but only 88 mm behind the CG: it goes over backward, which is why B's axle sits further back |
| motor-torque-step-springs.mp4 | the sprung-drive-wheel option: it works in the sim, and the owner turned it down as too complex to build |

## Where the numbers are

- chassis/sim/v3-in-the-sim.md: every
  test on the drawn v3, beside B.
- chassis/sim/overhang.md: an edge above
  the lid, and what the tilt-stop must do.
- chassis/sim/motor-torque.md: why v2 is held at its casters.
- chassis/sim/rear-drive.md: layouts A and B against v2.
- ADR-0030:
  the owner's decision, what B costs (braking, turning circle, the CG rule) and
  the tests still to run.

Re-run every test with `python chassis/sim/record-run.py`, on v3 by default
or `--layout v2` for v2's set; each run writes a new dated folder here.
