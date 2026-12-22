# Head push: how hard a push at the head tips the robot

`python chassis/sim/head-push.py --layout v2` prints the tables below;
`python chassis/sim/head-push.py --layout v2 --view backward-swung` plays the worst case
live, with the push drawn as an arrow, `--view shove` plays a shove the robot
rides out and then one it does not, and `--list` names every case.

A person leans on the head: a level push at the tilt axis, Z 1200, the height
[deck load](../studies/deck-load.md) takes, so the tilt drive carries none of
it. The wheels are held, so the robot tips rather than rolls - as on carpet,
where rolling takes more than tipping does
([restrained push](../studies/restrained-push.md)), or with the drive holding
it. Each trial raises the push smoothly from nothing over 3 s and holds it for
4 s; the largest push the robot stands under is found by halving, to 0.1 N.
**Paper** is the robot's weight times the CG's distance to the edge of the six
contact patches along the push, over the push's height.

## What it found

| pushed | casters | paper | sim | sim − paper | deck load |
|---|---|---|---|---|---|
| forward | trailing back | 37.2 N | 36.8 N | −1.3 % | |
| forward-left | trailing back | 52.7 N | 51.8 N | −1.6 % | |
| left | trailing back | 43.8 N | 47.4 N | +8.0 % | |
| back-left | trailing back | 46.3 N | 47.2 N | +1.9 % | |
| backward | trailing back | 55.1 N | 54.6 N | −0.9 % | |
| back-right | trailing back | 46.6 N | 47.5 N | +1.8 % | |
| right | trailing back | 44.1 N | 47.6 N | +7.9 % | |
| forward-right | trailing back | 52.7 N | 51.9 N | −1.5 % | |
| backward | rear pair swung in | 36.8 N | 36.1 N | −1.8 % | 36.3 N |
| at 40°, the most stable | all trailing out | 69.3 N | 68.2 N | −1.6 % | 70.6 N |

- **The robot tips first at 36.1 N**, pushed backward with the rear casters
  swung in as after a reverse, against deck load's **36.3 N**. Swinging the
  rear pair in moves the CG 1.9 mm forward, as the
  [tilt table](tilt-table.md) found, which deck load does not count and this
  paper column does (36.8 N); the sim tips 1.8 % short of that.
- **The most it takes is 68.2 N**, at deck load's most stable heading with
  every caster trailing out along it, against deck load's **70.6 N**. Turning
  all four casters out moves the CG toward the push, and deck load measures to
  the corner caster's contact, which the 40° push line just misses. Deck load
  doubles its 70.6 N for the design case, so the sim's lower figure leaves
  that case on the safe side.
- **Fore and aft the sim tips 1 to 2 % early**: the contacts are soft, so the
  far wheels sink a fraction before the robot goes.
- **Sideways the sim stands about 8 % longer**, the tilt table's flat-tyre
  effect again: the robot rolls onto the tyres' outer edge, not the centre line
  the paper uses. The paper's sideways figure is the cautious one.

## A shove, not a lean

A quick shove has to be much harder than a steady lean to tip the robot. In
the least stable state, backward with the rear pair swung in, the smallest
half-sine shove that tips it:

| lasting | peak | impulse | × the steady 36.1 N |
|---|---|---|---|
| 0.10 s | 193.6 N | 12.3 N·s | 5.36 |
| 0.25 s | 91.3 N | 14.5 N·s | 2.53 |
| 0.50 s | 59.6 N | 19.0 N·s | 1.65 |
| 1.00 s | 46.1 N | 29.4 N·s | 1.28 |

The longer the push, the nearer it comes to the steady figure, so a slow,
steady lean is what tips the robot most easily. A shove counts as tipping only
once it has leaned the robot past the point where its CG crosses the edge; a
robot leaned less than that falls back.

## How far to trust it

- **Contact softness moves the worst case by about 10 %.** From a time
  constant of 5 to 50 ms the steady push that tips it runs 36.6 to 32.9 N and
  the 0.25 s shove 95.8 to 87.9 N. Softer contacts let the far wheels sink
  further first.
- **The push and the CG agree with the studies' own figures**: the steady
  cases sit within 2 % of paper fore and aft, as the tilt table does.
- **ASSUMED:** a rigid robot, the wheels held, the floor's grip μ 0.8 - it
  never slides, at up to 193.6 N - and the push level and at the tilt axis.

## What it does not cover

- **What a shove does to the structure.** Deck load bounds the push at the
  head by tipping: past 70.6 N the robot goes over instead of loading itself
  harder, and its design case doubles that for a shove. A short shove beats
  the steady bound without tipping - 91.3 N for 0.25 s, 193.6 N for 0.1 s, in
  the least stable state, and more in a stabler one. How much of that reaches
  the mast foot depends on the inertia of the parts above it, which this model
  carries in one rigid body with the base, so it neither confirms nor refutes
  the ×2.0.
- **Rolling.** The model has no rolling resistance; on a hard floor a robot
  with its wheels free rolls away from a push long before it tips
  (restrained push).
- **A wall, a stop behind a caster, or a base held down** - restrained push's
  cases.
- **The lean and the landing.** Once over, the robot falls freely; the impact
  is [fall case](../studies/fall-case.md)'s question.
