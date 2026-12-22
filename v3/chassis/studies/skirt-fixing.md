# How a skirt panel is held down

`python chassis/studies/skirt-fixing.py`

[ADR-0020](../../docs/adr/0020-structural-lid-and-skirt-load.md) set what a
skirt panel holds: the restrained shove, 515 N on a 100 mm hand anywhere on
it, without yield, with the lid tying its top edge.
[ADR-0021](../../docs/adr/0021-four-mm-skirt-wall.md) took the wall to 4 mm.
The v3 build draws each panel's foot, and this sizes the bolt that holds it,
against the worst pull the [skirt FEA](../build/fea-skirt-v2.md) finds on any
one of them. Computed, not tested.

The prying model, the PETG figures and the bolt grade are
[mast-foot-fixing.md](mast-foot-fixing.md)'s, imported rather than copied.
Where the bolts stand is read from the build's `print-geometry.json`.

## The joint as drawn

A 4 mm PETG wall, 114 mm tall, turns a 14 mm flange 3 mm thick inboard at its
foot, on deck 1's 6 mm 6061-T6. **22 M4 socket heads** hold it, each on a
12 x 1 mm washer through a 6061 sleeve 8 mm across in the flange, into a thread
tapped through the deck: FL 3, L 4, BL 2, B 2, BR 2, R 4, FR 3, F 2.

- **The sleeve** carries the bolt's preload into the deck. The PETG would creep
  under it, which is why
  [ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md) sleeves a
  joint that carries a clamp.
- **The washer** is wider than the sleeve, ISO 7093-1's large series, and is
  what the flange lifts against.
- **The thread** is the deck's own, so nothing is reached from under the
  robot.

`base_shell.foot_bolts()` places them. Each stands on the flange's centreline
where deck 1 is under it, 8 mm clear of every edge and hole in the deck and
30 mm from a caster's stem, whose boss is under the deck. It keeps out of the
bumper's slide room under the front of the deck, as every hole in the deck
does, and keeps its washer clear of the seam strips. Each run that leaves is
cut into equal pitches of 75 mm at most, 15 mm in from either end.

## The load

The skirt FEA's worst pull on any one bolt, over every hand and the wall on
the keyed lid
([ADR-0029](../../docs/adr/0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)),
in both of its foot models: **825 N** (`params.SKIRT_BOLT_PULL_N`, a copy the
FEA keeps). The
FEA ties each bolt rigidly over its washer, and takes the flange's tip bearing
on the deck, which is what prying is, in only one of its two foot models. So
prying goes on top of it here.

## What holds one bolt

| | |
|---|---|
| the bolt, class 8.8 proof | 5092 N |
| the washer through 3 mm of PETG | **2937 N** |
| its thread in 6 mm of 6061 | 6004 N |

🔑 **The PETG sets it**, sheared round the washer's edge through the layers.

## Prying

The flange is a T-stub: the wall lifts it, the bolt holds it, and its inner
tip bears down on the deck. With the bolt 7.0 mm from each edge and 75 mm of
flange to each bolt, the most the pattern leaves between two on a run, the
prying factor at the FEA's 825 N is 1.00x. At the bolt's own limit it grows,
and the bolt takes **2572 N** applied, prying included: **3.1x** the worst
pull, where ADR-0020 asks 1.0x. **Held.**

## Edges and thread

| | | wants |
|---|---|---|
| bolt to the flange's inner edge | 7.0 mm, 1.75 x d | 1.5 x d |
| thread in the deck | 6.0 mm, 1.50 x d | 1.5 x d |
| washer to the wall, and to the flange's edge | 1.0 mm each | |

## The runs with no bolt

The foot has no deck under it at the wheel wells, and no hole goes into the
bumper's slide room or near a caster's stem. Those runs hang from the lid,
which ties every panel's top edge, and the skirt FEA holds the wall there.
Each panel's footing and bolts are listed in [skirt-loads.md](skirt-loads.md).

**The two rear corner panels, `BL` and `BR`, stand on two foot bolts
each**, both on the rear leg. Half of each one's foot runs over a wheel well,
and the strip of deck behind the well is too shallow for a bolt to keep its
edge distance where the corner turns, so its bolts stand inboard of the well.
⚠️ Over each well the rear guard fills under the foot, 2.0 mm below the
flange, so in normal use the foot still stands on the keyed lid, not on the
guard
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)):
no foot bolt goes into the guard, and the guard takes no part of the pull
sized here. v3.9's skirt FEA checks the run, and if it fails, the guard grows
a rail under the foot.

⚠️ The pull this sizes the bolt to, `params.SKIRT_BOLT_PULL_N`, is the v2
skirt FEA's, on v2's eight panels cut at their tangent points. v3's split,
its L-shaped rear corners and its feet over the rear wells have not been
through an FEA; v3.9's reprices it.

## What this does not settle

- **The key's path to each head** is the build's to check. Every head
  stands under the lid's seat, where an L-key reaches it with the skirt in
  place ([build layout](../build/build-layout-v3.md)).
- ⚠️ The preload and its torque, and the sleeve's length against the flange's
  printed thickness.
- ⚠️ PETG at **45 MPa is assumed**, and nothing here is tested.
