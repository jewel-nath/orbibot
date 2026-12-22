# ADR-0013 — The bumper is a sprung band with 30 mm of working travel

**Status: accepted by the owner, 2026-09-24. Not implemented.** The model's
bumper is a box flush with the skirt's front face, so it has no working
travel today.
[ADR-0034](0034-band-to-the-sides-and-cliff-pair-aimed-forward.md) settles
how far round the corners the band wraps, to each side, and how low it
reaches in front of the front cliff pair, where its bottom edge is notched;
v3 reserves the band's room to it. With its stand-off tolerance and its
wall the band reaches past the casters, and sets both the turning circle and
the robot's width; v3's
[build layout](../../chassis/build/build-layout-v3.md) prints both.
On v3 the forward tip does not rest on the band: no rigid wall puts the
robot over forward at the cruise cap. Its travel would keep the rear tyres
down for an instant in a hit only over a stop a little longer than it gives
braking evenly on its own
([caster stability](../../chassis/studies/caster-stability.md)).

## Decision

| | |
|---|---|
| `BUMPER` | **a sprung band on guided slides, with switch sensing** |
| `BUMPER_TRAVEL_MIN` | **30 mm** of working travel |

## Why

**The forward tip relies on the bumper.** Stopping 0.8 m/s dead in 50 mm
against a rigid wall is 6.4 m/s² and needs 171 mm of front support; the
stem-caster stations give 163. The bumper's 30 mm of travel stretches the stop
to 80 mm and 4.0 m/s², and the support needed falls to 107
([build layout](../../chassis/build/build-layout.md)). The owner accepted that
trade to get a caster that mounts, which made 30 mm of working travel a
requirement rather than a parameter.

**04B already draws the answer.** The approved concept has a dark band
across the front of the base, round the corners. The band rides on guided
slides with return springs, its face standing ahead of the skirt at rest by
its working travel plus a tolerance, and switches close when it moves.
Travel only helps if it is used: to bring 25 kg from 0.8 m/s to rest at
4.0 m/s² the band has to push back about 100 N through its stroke — real
springs, not a switch return — or the switches have to stop the drive inside
the stroke.

The alternatives were a sliding front skirt panel, which keeps the 540 mm
outline but moves the deck's front edge and the cliff pair back about 30 mm
and puts the front ToF window on a moving part, and a foam or TPU block,
which has no moving parts but needs about 45–50 mm of material for 30 mm of
stroke and stiffens as it crushes.

## Consequences

- At rest the robot is longer at the front by the band's stand-off: its
  travel, a tolerance and its wall. Wrapped round each front corner to the
  side (ADR-0034), the band sets the robot's width, inside the 600 mm
  target, and with its room the turning circle, which it reaches a little
  way round each corner
  ([bumper wrap](../../chassis/studies/bumper-wrap.md),
  [base envelope](../../chassis/studies/base-envelope.md)).
- The band cannot sense every contact. Its face at rest stands outside a
  front caster swivelled outward, but round each corner, past an angle the
  friction at its guides and along its face sets, a hit square to it jams
  the band, which then guards and does not sense
  ([bumper wrap](../../chassis/studies/bumper-wrap.md), ADR-0034). A
  reversed front caster reaches 6 mm past the skirt's face, which is about
  where the band's stroke ends, so the collision case holds for trailing
  casters, which is how the robot drives forward.
- A band on the skirt, above the deck, misses obstacles lower than the deck,
  which the placeholder at Z 60–130 covered between the casters. How low the
  band reaches across the front is decided in the bumper phase, but for the
  notch in front of each front cliff sensor, which ADR-0034 sets.
- The band's envelope — at rest, at full stroke, and its slides on the deck —
  is reserved in the first phase, so that deck 1's holes and the skirt's
  fixings stay out of it.
- The band has to clear the casters' swivel sweep, the cliff sensors' view
  and the front ToF window.
- Switch sensing is contact detection, not obstacle avoidance, and the stop
  path has to work without the PC.

## What stays open

The spring rate and preload, the switches and the slides; the tolerance on
the band's standing-off distance; how low it reaches across the front,
outside the notches ADR-0034 sets. The rigid-wall check puts the stopping
force at the floor, the conservative case; a band higher up would tip the
robot less, and nothing credits that.
