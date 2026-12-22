# ADR-0023 — Hidden printed keys join the lid's seams

**Status: accepted by the owner, 2026-09-28. In params.py and the v2 build**
(`decisions.LID_SEAMS_KEYED`). The [skirt FEA](../../chassis/build/fea-skirt-v2.md)
holds the keyed lid under a wall's 2703 N at 1.28× at worst, at a key, with
the least panel at 2.55× and a lid bolt at 2.62× what its sleeve bears, and
the keys under a hand at 7.78× ([ADR-0029](0029-the-skirt-holds-the-hand-on-the-keyed-lid.md)). The pricing below was made on 20 lid
bolts, no nut blocks and four plates. Since
[ADR-0028](0028-every-printed-part-on-the-owners-p2s.md) the lid is eight
plates, the four corner plates carrying the tabs and the four face plates
the pockets. Computed, not tested.

## Decision

| | |
|---|---|
| the joint | **two printed dovetail keys at each of the four lid seams** |
| where they are | a **2 mm** tab in the plates' lower face, in a pocket a 0.2 mm printed fit larger all round, under an unbroken **0.8 mm** top skin, so the lid's top shows the same straight seam line |
| which plate carries them | **B and F carry the tabs, L and R the pockets**: L and R go on last and come off first, and every plate still lifts straight off |
| parts added | **none**; nothing is fitted under the lid |

## Why

**Butted plates fail under a wall.** A wall's reaction lands on the lid's
rear edge, 2714 N straight back
([restrained push](../../chassis/studies/restrained-push.md)). With the four
plates only touching, the rear plate carries it alone through its five bolts
into the rear panel's top, and the rear panel yields across its layers: in
the [skirt FEA](../../chassis/build/fea-skirt-v2.md) it is at 0.67× with the
foot on its bolts and 0.77× with the foot bearing on deck 1, and one lid bolt
takes 2325 N. With the plates bonded into one, the lid carries the wall to
the side walls in its own plane, and the least panel is at 2.93×.

**Almost any joint does what bonding does.** The FEA was run again with
each seam as a spring:

| a seam's stiffness | least panel | lid plates | a lid bolt |
|---|---:|---:|---:|
| butted | 0.67× | 1.04× | 2325 N |
| about 120 N/mm | 1.85× | 3.30× | 917 N |
| about 1.2 kN/mm | 2.87× | 5.21× | 463 N |
| bonded | 2.93× | 6.02× | 470 N |

A joint a hundredth as stiff as bonding already gives the bonded figures.
So a joint's play hardly matters either: butted, the rear plate slides more
than 7 mm past the right one under the wall, so a 0.2 mm printed fit closes
before 3 % of the push has gone in.

**What a joint has to carry**, bonded, with the foot on its bolts:

| seam | across | along |
|---|---:|---:|
| B\|R | 816 N | 1400 N |
| L\|B | 793 N | 382 N |
| L\|F | 749 N | 76 N |
| R\|F | 331 N | 222 N |

Only a wall straight back is modelled. A wall at another heading loads
another plate's edge, so all four seams take the same keys, sized to B|R.

**The keys.** The lid prints flat, so a key is loaded along its layers,
against 45 MPa. The force along the seam bends it at its root, and the force
across the seam pulls it through its neck.

- **Priced by hand:** a 25 mm neck and a 35 mm head, with B|R's force shared
  evenly by its two keys, 408 N across and 700 N along each. A key reached
  33.4 MPa, a margin of 1.35×.
- **The FEA's split is uneven:** one of B|R's keys takes 754 N across and
  662 N along. With a 25 mm neck it was at 1.16×.
- **The sizes decided:** so each key has a **30 mm neck** at the seam line, a
  **40 mm head** and a 15 mm reach, and is 2 mm deep. The same forces then
  give about 1.5×.
- **The flank:** it bears at 23.3 MPa or less, a margin of 1.93× or more.

## Why not the others

| | |
|---|---|
| full-depth printed keys | half as much section again, so **1.5 times** the hidden key's margin, and simpler to print, but each seam shows a dovetail's outline on the lid's top |
| 6061 splice plates under each seam | three bare M4 a side is exactly **1.0×** at B\|R, and two sleeved ones 1.33×. That adds 16 to 24 bolt heads on the lid's top. Under the F\|L seam, the driver's live terminals reach Z 246.3, 3.7 mm under the lid, where no aluminium can go, and the control shelf is 10 mm under the R\|F seam |
| butted seams, with a stiffer rear panel | one lid bolt would still take 2325 N, over four times what an M4 bears in the 3 mm plate |

## Consequences

- Each key plate prints so that its key needs no support. B and F print
  top up, with the tab on the bed. L and R print top down, with the pocket
  open upward.
- The skirt FEA models each key as a tie across the seam over its neck. It
  reports each key's force and holds the key to these hand formulas.
- A key has never been tested. [The validation plan](../validation-plan.md)
  gets a coupon of one key, pulled across and along its seam.
- A key's printed fit and PETG's creep under a steady load are ASSUMED.
