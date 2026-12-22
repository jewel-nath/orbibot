# How the PETG shells above the skirt are held on

`python chassis/studies/shell-fixing.py`

[fastener-scheme.md](fastener-scheme.md) counts every joint in the robot, and
[skirt-fixing.md](skirt-fixing.md) holds each skirt panel down with a small
bolt: **22 M4** through 6061 sleeves in the PETG foot flange, into deck 1's own
thread. The easy reading is *the answer for PETG is not a bigger thread, it is
a smaller bolt*. This asks whether that carries across to the shells above the
skirt and to the yoke. Three things come back that the reading does not
predict. §12 then takes the rear guards' screws, a joint on M3 inserts that
the build names this study for, and the three ways a load could reach a
guard.

| joint | host | mm | material |
|---|---|---:|---|
| mast cover to the column | column wall | 2.0 | 6061 |
| head shell to the yoke | head shell wall | 2.5 | PETG |
| yoke to the column top | 6061 top plug flange | 6.0 | 6061 |

## 1. skirt-fixing never taps PETG at all

| bolt | thread in 6 mm 6061 | in 2.5 mm PETG | ratio |
|---|---:|---:|---:|
| M3 | 4503 N | 306 N | 14.7× |
| M4 | 6004 N | 408 N | 14.7× |
| M5 | 7505 N | 510 N | 14.7× |
| M6 | 9005 N | 612 N | 14.7× |

🔑 skirt-fixing's thread goes into **deck 1** — 6061 sheet — a 6061 sleeve
through the flange carries the preload, and the PETG only takes the washer as
the flange lifts. **The skirt works because there is metal behind it.** Above
the skirt there is no metal behind anything, and that, not the bolt size, is
why the reasoning does not carry across. The ratio does not move with size
because it is the two hosts, not the fastener.

## 2. What a smaller bolt actually buys: exactly 2×

Strip goes with the bolt's **diameter**; preload goes with its **stress
area**. So `d/As` is the whole of it, and it rises as the bolt shrinks.

| bolt | d/As | per mm | vs M6 | full preload |
|---|---:|---:|---:|---:|
| **M3** | 0.5964 | 0.0599 | **2.00×** | 2042 N |
| M4 | 0.4556 | 0.0458 | 1.53× | 3565 N |
| M5 | 0.3521 | 0.0354 | 1.18× | 5765 N |
| M6 | 0.2985 | 0.0300 | 1.00× | 8161 N |

The gain is real and it is 2.00×.

## 3. 🔴 And no size taps a shell wall

| bolt | vs preload | short by | wall it wants |
|---|---:|---:|---:|
| M3 | 0.15× | **6.7×** | 16.7 mm |
| M4 | 0.11× | 8.7× | 21.9 mm |
| M5 | 0.09× | 11.3× | 28.3 mm |
| M6 | 0.07× | **13.3×** | 33.3 mm |

🔴 M6 is **13.3× short** and M3 is still **6.7× short**. The 2.00× is exactly
the difference between those two rows and **it changes nothing** — the wall is
2.5 mm and the smallest bolt wants 16.7.

## 4. 🔑 And an insert does not get better with a smaller bolt

A heat-set insert replaces the wall's thread with a longer one. Its **length
scales with the bolt**, so both sides of the ratio move together.

| bolt | insert | strips at | full preload | ratio |
|---|---:|---:|---:|---:|
| M3 | 5.7 mm | 697 N | 2042 N | 0.34× |
| M4 | 8.1 mm | 1321 N | 3565 N | 0.37× |
| M5 | 9.5 mm | 1937 N | 5765 N | 0.34× |
| M6 | 12.7 mm | 3108 N | 8161 N | 0.38× |

🔑 **Flat** — 0.34× to 0.38×, a spread of 0.04. Going smaller buys an insert
nothing, because the engagement shrinks with the bolt. **The engagement
cannot be bought at any size.**

## 5. 🔴 So these are reduced-preload joints, and nothing says so

If the engagement cannot rise, the preload has to come down. What a 2.5 mm
PETG wall with an insert allows:

| bolt | allowed | of proof | usual | torque at K=0.20 | limited by |
|---|---:|---:|---:|---:|---|
| M3 | 697 N | 24 % | 70 % | 0.42 N·m | the insert |
| M4 | 1321 N | 26 % | 70 % | 1.06 N·m | the insert |
| M5 | 1937 N | 24 % | 70 % | 1.94 N·m | the insert |
| M6 | 2447 N | 21 % | 70 % | 2.94 N·m | **the wall under the head** |

🔴 **Every PETG joint above the skirt is a reduced-preload joint — about a
quarter of proof, not 70 % — and no document in this repo says so.** A class
8.8 bolt torqued to its catalogue figure strips its insert before it is
tight. ⚠️ The torques above are a **ceiling the plastic sets**, not a
specification anyone has approved.

⚠️ And that is the **first-tightening** figure. PETG creeps, and
[insert-test.md](insert-test.md) puts the sustained value near a third of it —
which is also why the test that settles this cannot be a short pull.

## 6. What the low preload costs: friction, and the shove

`params.SHOVE_N` is **515 N with the hand at Z 1200** — and Z 1200 is the
**head**. [restrained-push.md](restrained-push.md) applied it there and
carried it down to the mast foot. 🔑 **Every joint in this study sits between
that hand and that foot, and none of them was ever asked what it saw.** It is
the case the base is to hold without yield
([ADR-0018](../../docs/adr/0018-free-standing-design-case-and-held-shove.md)):
a robot that cannot tip, against a wall with a stop behind a caster too tall
to climb, or with its base pinned down
([ADR-0019](../../docs/adr/0019-base-plate-targets-and-shove-restraints.md)).

A bolted joint takes shear on friction. At μ 0.20:

| bolt | at full preload | at what PETG allows | bolts for 515 N |
|---|---:|---:|---:|
| M3 | 408 N | 139 N | 2 → **4** |
| M4 | 713 N | 264 N | 1 → **2** |
| M5 | 1153 N | 387 N | 1 → **2** |
| M6 | 1632 N | 489 N | 1 → **2** |

The reduced preload is not academic: it doubles the bolt count for the same
shove, and the bolts still have to **fit on a 2.5 mm wall**. ⚠️ μ 0.20 is
[mast-foot-fixing.md](mast-foot-fixing.md)'s figure for dry aluminium. PETG on
PETG is usually higher, so this is the pessimistic end — but nobody has
measured it and it is not a design value.

🔑 **And friction is not the only mechanism.** A bolt also takes shear by
**bearing** on its hole, which needs no preload at all and is the usual answer
in plastic. [insert-test.md](insert-test.md) works both out side by side and
bearing wins at every size — so the counts above are the pessimistic reading
of a joint that has a better mechanism available.

## 7. 🔴 Do the two faces of each joint even meet?

Before a bolt can be sized, its two faces have to meet. Across the cover's
bore, and in Y for the fork, which stands beside the head rather than behind
it:

| faces | clear | what hangs on it |
|---|---:|---|
| head shell side face to a fork arm | **3.0 mm** | 1.41 kg of head, and it turns |
| fork to the 6061 plug | **0.0 mm** | all of that, again |
| mast cover to the column | **0.0 mm** | 0.50 kg of cover and channel |

The cover's **3.5 mm** gap round the column is spanned by its pads, which its
screws draw onto the column and the rivnuts
([ADR-0025](../../docs/adr/0025-closed-mast-cover-on-screws-through-the-channel.md),
§11).

✅ **1 of 3 has a gap, and it is not a defect.** The head's 3.0 mm is
**running clearance** — it turns on the fork, so what it is missing is the
**bearing**, not a bolt. The fork's own joint to the column lands on the 6061
plug, metal on metal, 0.0 mm.

## 8. The column side is the easy one

| bolt | tapped in 2.0 mm | rivnut, 9 mm | |
|---|---:|---:|---|
| M3 | 0.73× | 3.31× | ✅ |
| M4 | 0.56× | 2.53× | ✅ |
| M5 | 0.43× | 1.95× | ✅ |
| M6 | 0.37× | 1.66× | ✅ |

A rivnut clears a full preload at **every** size. ✅ The column side of both
column joints is solved — and note what that means for one bolt: **its two
ends want different preloads**, metal at 70 % and plastic at 21–26 %.

## 9. And the yoke has a material now

`part_mass.py` excluded `TiltYoke` for having no material stated. The fork
has one: `TiltFork` is PETG at 100 % infill, `ColumnTopPlug` and
`ForkSleeves` are 6061. It is one side of two joints and carries **1.41 kg**
of head. The **thread** goes in the yoke and the head shell only takes the
bearing, so the yoke's material decides one side while the 2.5 mm PETG head
wall caps the other whatever it is:

| bolt | printed yoke | machined yoke | gain | caps the metal one |
|---|---:|---:|---:|---|
| M3 | 697 N | 1224 N | **1.75×** | the wall under the head |
| M4 | 1321 N | 1631 N | 1.23× | the wall under the head |
| M5 | 1937 N | 2039 N | 1.05× | the wall under the head |
| M6 | 2447 N | 2447 N | **1.00×** | the wall under the head |

⚠️ **That decision has never been made.** A printed yoke is an insert joint; a
machined one is a rivnut joint and the head shell's own wall becomes the
limit instead. 🔑 At **M6 it stops mattering entirely** — the head wall caps
both hosts at the same figure — so the material is worth deciding at the small
sizes and worth nothing at the large ones.

## 10. What the owner decided, and what it makes of this

`decisions.py`, [ADR-0007](../../docs/adr/0007-sleeved-petg-joints-printed-yoke.md):
the scheme is a **6061 sleeve**, and where a sleeve cannot reach it is a
**rivnut**. The preload above stops being the ceiling — the clamp path is
metal and the bolt goes to a **full** preload, which is what the tilt fork's
sleeves already do. And the yoke is **PETG**.

But a sleeve needs a nut on its far side, and that is a question about
**reach**, not strength.

| joint | verdict | why |
|---|---|---|
| mast cover to the column | blind, metal | a closed tube has no inside |
| head shell to the yoke | ⚠️ **?** | the head TURNS on the fork — this is a bearing, and none is selected |
| yoke to the column top | ✅ **through, metal** | tapped into 6 mm of 6061, 1.5 × D at M4 |

**1 of 3 joints can take a sleeve.** The blind one is into **metal**, where a
rivnut already reaches a full preload in §8 — the decision changes nothing
there and nothing is open. The fork's joint to the column lands on a **6061
top plug** rather than floating over the tube — metal on metal, faces
meeting at **0.0 mm**.

⚠️ The head's joint cannot be answered with a bolt at all: the head **turns**
on the fork, so what joins them is a **bearing**, and none is selected. The
3 mm beside the head is running clearance, not a missing bolt.

## 11. The mast cover, as drawn

Each segment is a closed sleeve over the column
([ADR-0025](../../docs/adr/0025-closed-mast-cover-on-screws-through-the-channel.md)).
**6 M3 button-head screws**, 20 mm long, each through its piece of the
channel, the cover's wall and a printed pad, into a rivnut in the column's
rear wall:

| segment | Z | screws in it |
|---|---|---|
| `MastCover_1` | 320–570 | 2, at Z 390 and 500 |
| `MastCover_2` | 571–821 | 2, at Z 641 and 751 |
| `MastCover_3` | 822–1072 | 2, at Z 892 and 1002 |

✅ **Every segment is held by its own 2 screws**; none leans on another, and
the channel is held by them too. ✅ The lowest stands at Z 390, **70 mm** over
the LiDAR band's top at Z 320: **no fastener in the band**.

[ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md) left this
joint neither kind: its thread is metal and the PETG takes only the head.
Here that is **11.0 mm** of PETG under a 7 mm washer — the channel's plate
and post, the wall and the pad. What each part allows:

| | |
|---|---:|
| the bolt, at 70 % of proof | 2042 N |
| the rivnut's thread, 8.3 mm engaged | 6229 N |
| the PETG crushed under the washer | 1323 N |
| the washer through the 2 mm plate | 1142 N |

**1142 N**, limited by the washer through the channel's plate: **0.69 N·m**
at K = 0.20, a ceiling, not a setting. It is a stack of printed plastic, so it
relaxes as that creeps; nothing here needs the preload, since the pads bear
on the column and on the rivnuts.

Lifted by one segment, the whole robot, **281 N**, hangs on that segment's
screws bearing on its wall and pad, 5.0 mm of PETG: **675 N** a screw at
45 MPa, **1350 N** for the segment, **4.8×** its weight. No requirement asks
for this; it is what the joint holds.

## 12. The rear guards, as drawn

Each rear guard
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md))
is not a shell above the skirt: it only locates its part, so
[ADR-0015](../../docs/adr/0015-petg-fixings-by-what-they-carry.md) gives it an
M3 heat-set insert, and §4's insert is what holds it. It hangs under deck 1
round its tyre on **4 M3 × 12 countersunk screws**, flush in deck 1's top, into
inserts in its blocks: 8 in all. Its back and its rear corner stand
`params.REAR_GUARD_OUTLINE_IN`, **2.0 mm**, inside the outline
([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)),
so a wall behind meets the skirt, the lid and deck 1 first. The head sits in
deck 1's 6 mm 6061, so the PETG carries only the insert's thread, 5.7 mm of
it:

| | | torque at K = 0.20 |
|---|---:|---:|
| the bolt, at 70 % of proof | 2042 N | 1.23 N·m |
| the insert, first tightened | 697 N | 0.42 N·m |
| the insert, once the PETG has crept | 232 N | 0.14 N·m |

ADR-0015's provisional **0.2 N·m** is **333 N** at K = 0.20: under the
first-tightening strip and over the crept hold, as that ADR says of every M3
insert. The insert coupon settles it ([insert-test.md](insert-test.md)).

What hangs on it is the guard's own **0.081 kg**, 0.79 N, **0.20 N a
screw**; the crept hold is 1175× that. Pulled straight down, one guard's
four inserts hold **930 N** once crept. No requirement asks for this; it is
what the joint holds.

⚠️ **No design load exists for the guard.** The tyre runs clear of it at
both ends of its slot, so driving puts nothing on it, and a foot or a kick on
it is bounded by nothing. ADR-0032 holds the guard to a gap rule now and a
guarding standard before the build, and neither states a force. Three ways a
load could reach it follow; each says what it gives, and none is passed or
failed.

**A. Reversing into something 112 to 130 mm tall**, a skirting board —
between the guard's foot and deck 1's underside, where the guard's back,
though 2.0 mm inside the outline, stands farthest back and meets it first.
The drive pushes no harder than its tyres grip:
[drive-check.md](drive-check.md)'s **157 N**, at μ 0.8 (untested) on a 60 %
share of its 33.6 kg, the model and its arm allowance. That is an upper
bound: pushed low behind the axle, the robot lifts weight off its drive
tyres. One guard alone, an obstacle at one side, holds by friction under
deck 1, its four inserts' clamp at μ 0.20:

| | friction hold |
|---|---:|
| first tightened | 558 N |
| once crept | **186 N**, 1.2× the grip |

So it holds by friction, crept, at drive-check's grip — by 1.2×, on two
assumed coefficients. Past friction, under a harder push or on a grippier
floor, the screws take it in shear, their countersunk heads located in deck 1,
and each insert bears on the PETG round it: **1180 N an insert** at 45 MPa
over its 4.6 × 5.7 mm, **4720 N a guard** — and PETG bearing under brass is
untested ([insert-test.md](insert-test.md)). A skirting board across the back
meets both guards and halves the load on each; a wall taller than deck 1's
underside meets the skirt, the lid and deck 1 first. ⚠️ Grip bounds a steady
push only. Backing into it at speed, the robot's momentum stops in what the
guard and the obstacle give, with no bumper behind, which
[restrained push](restrained-push.md) bounds by the stop's length.

So the guards stay printed and replaceable
([ADR-0035](../../docs/adr/0035-cross-thresholds-slowly-round-cable-hole-6-mm-tie-bracket-clipped-guards.md)):
the [insert test](insert-test.md), not yet run, is to prove their
inserts' bearing; the
software phase reverses slowly near walls, the rear ToF watching
(`decisions.REVERSE_SLOWLY_NEAR_WALLS`); a hard shove against a skirting
board may break one, and the bumper phase checks that a broken guard cannot
jam its tyre (`decisions.REAR_GUARDS_REPLACEABLE`). No reversing speed is
set here, and no software exists.

**B. The guard's top under the skirt's foot**, 2.0 mm under the flange over
the well. It bears only once the foot's 169 mm run over the well comes
**down** 2.0 mm. [skirt-loads.md](skirt-loads.md)'s 0.3 to 1.1 mm at a 100 N
hand is the run pushed **sideways** — along the gap, not across it — so a side
push slides the foot over the guard and does not close it. Bent down, the
114 mm deep wall alone is 112× stiffer in a strip model than the run is
sideways, so in normal use the foot over the well stays on the keyed lid, not
on the guard. No study bounds a load pressing the run down. If one closed the
gap, the guard would carry the foot and its inserts would be pulled in
**tension**, the outboard pair most, since the band stands outboard of every
screw: 930 N for the guard once crept, before any prying. 🔴 **The v3.9 skirt
FEA must model this contact, or exclude it by showing the gap stays open
under the loads it applies.**

**C. A side push on the band** at mid-span, toward the end cover, to close
its 4.0 mm gap over the 176 mm between the blocks' faces at its foot. The wall
is not one section. Computed from params, it is 17.2 mm across its whole
height only within ±24 mm of the axle, where the cover's end face stands
behind it; from ±54 mm, past the cover's cone, it is 27.8 to 29.8 mm, less
behind the axle where the rear corner turns the outline in and the guard
stands 2.0 mm inside it — 13.1 mm at the back block's foot. The
[build](../build/build-layout-v3.md) measures the same 17.2 mm and 4.00 mm
gap on the solid, and takes that thinnest section the whole span. Integrated along the section as drawn — the push at mid-span that
closes the gap, the most bending stress over the span under it, and the push
at which that stress first reaches PETG's 45 MPa:

| | ends pinned: closes | peak | yields | ends fixed: closes | peak | yields |
|---|---:|---:|---:|---:|---:|---:|
| thinnest, the whole span (the build's) | 654 N | 27 MPa | 1108 N | 2615 N | 53 MPa | 2215 N |
| as drawn, solid PETG | **760 N** | 31 MPa | 1108 N | **4586 N** | **163 MPa** | **1270 N** |
| as drawn, printed | 504 N | 31 MPa | 740 N | 2868 N | 142 MPa | 907 N |

⚠️ The peak is the **wall alone; the junction into the block is not
resolved**. With ends pinned it is at mid-span, where the push is and the
section is thinnest. With ends fixed it is at the **back block's foot**: on
the solid wall the closing push puts 84.1 N·m on the back end, 171.3 on the
front and 74.4 at mid-span, and at the back block's foot the rear corner
thins the wall to 13.1 mm over the 18 mm it stands, where the front end is
29.8 mm.

Printed is 30 % infill inside four walls, part_mass's sandwich, which is
generous to infill, at E 2000 MPa — part_mass's figure, near the top of
PETG's 1700–2100. So the build's thinnest-section figures are **lower bounds
on the solid part only**. Printed as drawn, the pinned push is **504 N**,
under the build's 654; at E 1700 it is 428 N, and a lower infill modulus
fraction lowers it further, as does the 3.5 mm gap the build prints at the
drawing's tolerance (441 N at E 2000).

The span is 176 mm at the guard's foot, where the blocks' faces stand
farthest apart, and 164 mm at deck 1's underside. Over the shorter span a
uniform wall closes the gap at 1.25× the push and 1.16× the stress — the
stress at closure goes as one over the span squared — and first yields at
1.08× the force. So the closing push, its stress and the force at first yield
are all floors.

🔴 **With fixed ends the band yields before its gap closes:** 163 MPa solid
at the back block's foot, against the 45 MPa this study assumes for PETG,
first reached at **1270 N**; printed, 142 MPa, first reached at **907 N** —
and the thinnest-section figure, 53 MPa, is over it too. With pinned ends it
closes the gap at 31 MPa, under 45. The real ends, two screws a block under
deck 1, lie between. Closed, the band leans on the turning cover. Nothing
bounds a push there: a foot or a kick, and no design load is filed.

## What this does not do

- **It selects nothing** — no size, length, head type, grade or torque. §11
  and §12 read the mast cover's and the rear guards' screws from the model
  and set no torque for them.
- **No design load exists for any of them.** The shove is a bound on a pusher
  ([restrained-push.md](restrained-push.md)), which the base is to hold
  without yield ([ADR-0018](../../docs/adr/0018-free-standing-design-case-and-held-shove.md)),
  and the handling case — someone lifting the robot by the mast — is bounded
  by nothing.
- **PETG at 45 MPa is assumed**, the low end of 45–53, and every PETG figure
  moves with it. Printed parts are weaker across the layers than in them, and
  an insert loads them that way.
- The insert lengths are **typical parts, not selected ones**. Section 4's
  finding is about how they *scale*, which holds whatever the exact lengths.
- **It considers only threads** — tap, rivnut, insert. It does not consider
  *bypassing* the plastic, which is what the tilt fork does: a 6061 sleeve
  through its plate puts the clamp path in metal and restores a full
  preload. [insert-test.md](insert-test.md) prices that against a blind
  insert; neither study ranks them.
- The preload figures above are what the plastic holds when **first
  tightened**. See [insert-test.md](insert-test.md) for the sustained value.
- It adds no hole to the CAD; the cover's and the guards' are the build's.
