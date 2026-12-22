# Tilt table: how steep a table the robot stands on

`python chassis/sim/tilt-table.py --layout v2` prints the table below;
`python chassis/sim/tilt-table.py --layout v2 --view 180 --swung` plays the worst case
live in the viewer.

The parked robot stands on a table that tilts until it tips over, as a real
tilt-table test is run: brakes on, and a top that grips (μ 1.5), so it tips
rather than rolls or slides. Each trial tilts the table smoothly from level
and holds it for 4 s; the steepest angle it survives is found by halving, to
0.05°. **Paper** answers the same question from geometry: the CG's distance
to the edge of the six contact patches along the tilt, over the CG's height.

## What it found

| tips | casters | paper | sim | sim − paper |
|---|---|---|---|---|
| forward | trailing back | 33.03° | 32.68° | −0.35° |
| forward-left | trailing back | 42.60° | 42.06° | −0.54° |
| left | trailing back | 37.43° | 39.70° | +2.27° |
| back-left | trailing back | 38.96° | 39.45° | +0.49° |
| backward | trailing back | 43.87° | 43.62° | −0.26° |
| back-right | trailing back | 39.14° | 39.63° | +0.49° |
| right | trailing back | 37.61° | 39.89° | +2.27° |
| forward-right | trailing back | 42.60° | 42.20° | −0.40° |
| backward | rear pair swung in | 32.70° | 32.21° | −0.49° |

- **The worst case agrees within 0.2°.** Backward, with the rear casters
  swung ahead of their stems as after a reverse, the robot tips at
  **32.21°**, against [base-envelope](../studies/base-envelope.md)'s
  all-heading bound of 32.37°. Two small effects nearly cancel: swinging the
  rear casters in moves their forks and wheels forward, and the CG with them,
  1.9 mm to X +17.4 - which base-envelope, keeping the CG at +15.5, does not
  count, and which this paper column does (32.70°); and the sim tips 0.49°
  short of that.
- **Fore and aft the sim tips 0.3 to 0.5° early.** The contacts are soft, so
  the downhill wheels sink a fraction and the robot leans a little before it
  goes; the paper takes the wheels as rigid points.
- **Sideways the sim stands about 2.3° longer.** Its tyres are flat-faced
  cylinders, so the robot rolls onto their outer edge, 22 mm out from the
  centre line the paper uses. A real crowned rubber tyre sits between the
  two, so the paper's sideways figure is the cautious one.
- **The casters' swing costs 11°.** Parked after driving forward the robot
  tips backward at 43.62°; after a reverse, with the rear pair swung in, at
  32.21°. That is why base-envelope sizes on the swung state.

## What it does not cover

- **A tilt angle is a stability margin, not a slope to drive on.** Driving,
  braking and a push add their own tipping moment; those are the next tests.
- **Rigid robot.** The column does not bend and the tyres do not squash.
- **The brakes hold, and the table grips at μ 1.5.** On a real floor the
  robot would roll or slide first on most of these slopes.
- **ASSUMED** contact softness, the same for every wheel; see the
  [sim README](README.md).
