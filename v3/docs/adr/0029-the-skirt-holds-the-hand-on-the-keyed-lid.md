# ADR-0029 — The skirt holds the hand on the keyed lid

**Status: accepted by the owner, 2026-10-01. In the skirt FEA**
(`decisions.SKIRT_HANDS_ON_KEYED_LID`). The
[skirt FEA](../../chassis/build/fea-skirt-v2.md) holds the panels to the hand
at 1.51× on the keyed lid, and at 1.47× with each hand's share that the keys'
fit lets in added; open throughout, it would be at 0.95×. Computed, not
tested.

## Context

[ADR-0020](0020-structural-lid-and-skirt-load.md) holds every skirt panel to
the restrained shove, 515 N on a 100 mm hand anywhere on it, without yield,
with the lid tying the panels' top edges. The
[skirt FEA](../../chassis/build/fea-skirt-v2.md) pushed that hand on a lid
whose plates are open to each other, as if
[ADR-0023](0023-hidden-keys-join-the-lid-seams.md)'s keys carried nothing,
because that holds the seat least. With four plates it held at 1.31×.

[ADR-0028](0028-every-printed-part-on-the-owners-p2s.md) cut the skirt and
the lid into eight. Plan step 3.12 ran the FEA on them, and on the open lid
the skirt fell short:

- **0.95×** at worst, on the rear-right corner panel with the foot on its
  bolts, and about 0.86× on the finer mesh. The right face was at 0.98×.
- The worst points stood just above the foot, beside the seams in the side
  runs.

**Why.** The left and right faces run over the wheel wells. About a fifth
of each one's foot has deck under it, so each stands on one foot bolt. On an
open lid, each seam's end is held at the top only by its own plate. Under a
hand the eight plates then slide **17 to 22 mm** past each other at the keys,
about 100 times a key's 0.2 mm printed fit. So a real key bears within the
first one or two per cent of a hand, and the open lid is a state the drawn
lid does not reach.

On the keyed lid, as ADR-0023 draws it, the same hands gave:

| | foot on its bolts | foot bearing |
|---|---:|---:|
| the least panel, 6 mm mesh | **1.51×**, the front face | 1.65×, the right face |
| the least panel, 4.5 mm mesh | **1.50×** | 1.61× |
| the least key under the hands | 7.8× | 9.2× |
| a lid bolt under the hands | 4.9× what its sleeve bears | 5.0× |
| the worst foot bolt's pull under the hands | 126 N | 48 N |

## Options the owner was given

- **Hold the hand on the keyed lid, as drawn.** No design change. The open
  lid stays in the FEA, to measure how far its plates slide at the keys, and
  the share of a hand the fit lets in before they bear is added on top. The
  worst foot bolt pull becomes the wall's on the keyed lid, about 825 N, and
  the bolt about 3.1× it. The push test must be made on a keyed lid.
- **Keep the open lid, and a 5 mm wall.** The least panel at 1.86× on the
  6 mm mesh, its finer check not run; about 206 cm³ more PETG, some 0.26 kg;
  ADR-0021, the mass chain and every recording re-run. The foot bolt at 2.0×
  of a 1312 N pull.

## Decision

**ADR-0020's hand is held on the keyed lid.** The skirt FEA pushes every
hand on the lid with its plates keyed, in both foot models. It also pushes
every hand on the open lid, and under each hand takes the slide at the keys
of the seam that slides second most: the plate under a hand is held once the
keys at two of its seams bear. The fit over that slide is the share of that
hand taken before they bear. Under each hand, each panel answers to its
worst on the keyed lid plus that hand's share of its worst on the open one.

The wall's case is unchanged: it is held on the keyed lid, and the open lid
shows the keys are what hold it.

## Consequences

- **No part changes.** The wall stays 4 mm, the keys as ADR-0023 draws them.
- **The keys carry the hand.** A key printed loose, broken or left out
  leaves its plates nearly free, and the side faces with them. The
  [validation plan](../validation-plan.md)'s push test is made on a keyed
  lid, and checks that each key seats.
- **The foot bolts' pull** falls, since a keyed lid holds the panels' tops
  in place. `params.SKIRT_BOLT_PULL_N` takes the worst under a hand or the
  wall, and [skirt fixing](../../chassis/studies/skirt-fixing.md) sizes the
  bolt to it.
- **Still linear.** The keys bear one by one as the fit closes; the share
  above takes the second seam's slide, as if every key there bore at once.
  Only contact, or the push test, follows them in turn.
