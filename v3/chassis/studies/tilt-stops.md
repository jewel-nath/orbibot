# What stops the head, and what arrives there

`python chassis/studies/tilt-stops.py`

[ADR-0008](../../docs/adr/0008-tilt-axis-over-the-column.md) made the tilt
drive **back-drivable**, so a shove turns the head instead of loading a
gearbox. That moves the load rather than removing it: whatever ends the travel
takes it. This study bounds what arrives, finds which link runs out first, and
screens where a stop can sit. The range is **−20…+10°** and the stops bear on
the fork's plate
([ADR-0010](../../docs/adr/0010-tilt-range-and-stops-on-the-plate.md)). The
joint below is [yoke-fork.md](yoke-fork.md)'s drawn one: eight M4 cross bolts
at two levels.

## 1. The energy is bounded by the hand's own work

515 N at the head's edge, 105 mm from the axis, is **54.1 N·m**. A hand can
push it through the tilt range and no further, so its work is a **true
ceiling**; a fall or a collision has no such bound.

| | |
|---|---:|
| tilt range | −20 to +10° |
| the arc its edge travels | 55 mm |
| **work if the push is held** | **28.3 J** |

## 2. 🔴 The two assumptions behind it do not fit together

`params.SHOVE_N` is a person pushing a robot whose base is **held down**, so it
cannot tip at all. Held against a head free to turn, on **0.00528 kg·m²** of
inertia:

| | |
|---|---:|
| angular acceleration | 10234 rad/s² |
| speed at the end of travel | 103.5 rad/s |
| at the head's edge | **10.9 m/s** |
| time to get there | **10 ms** |

🔴 **No hand follows a surface at 10.9 m/s while pushing 515 N**, so the ceiling
is real and unreachable. The true figure is lower and **nobody has set how much
lower**. The base is to hold `SHOVE_N` itself without yield
([ADR-0018](../../docs/adr/0018-free-standing-design-case-and-held-shove.md));
this is its question one level on. Everything below uses the ceiling, because
designing to a number nobody has set is worse.

## 3. A hard stop, and its radius

The moment is fixed, so the stop's radius only sets its force: **1802 N** at
30 mm, **601 N** at 90 mm and **515 N** at the head's own edge, 105 mm. The arms
would offer 90 mm without a new part, but §7 rules them out, and 54.1 N·m
passes down the load path at any radius.

## 4. 🔴 A stop that decelerates raises that moment

A stop that only *holds* takes 54.1 N·m (§7). One that absorbs the energy in
less travel resists more, and since the push has ended by the time the head
arrives (§2), the fork passes the stop's moment down as a **pure couple**:

| resisting | × | flange bolt | cross bolt | |
|---:|---:|---:|---:|---|
| 54.1 N·m | 1.00× | 338 N | 614 N | ✅ |
| 108.2 N·m | 2.00× | 676 N | 1229 N | ✅ |
| 216.3 N·m | 4.00× | 1352 N | 2458 N | 🔴 cross bolts |
| 270.4 N·m | 5.00× | 1690 N | 3072 N | 🔴 cross bolts |
| 540.8 N·m | 10.00× | 3380 N | 6145 N | 🔴 cross bolts |

An M4 at a full preload is 3565 N; an M4 bearing in the 2.0 mm column wall is
**2208 N**. The drawn joint has 8 M4 through that wall into the spigot, at two
levels 44 mm apart, 2 bearing at each level for either load direction.

🔴 **The cross bolts run out first, at 194.3 N·m — 3.59× the shove**: M4s
bearing in the column tube's wall, not the stop, the flange or the arms. **The
stop cannot be made stiffer than the thing behind it.**

## 5. 🔴 How much give it needs

The stop has to absorb 28.3 J at no more than 194.3 N·m:

| resisting | give | at r=90 | of the range |
|---:|---:|---:|---:|
| 54.1 N·m | 30.0° | 47 mm | 100 % |
| 108.2 N·m | 15.0° | 24 mm | 50 % |
| **194.3 N·m** | **8.3°** | **13 mm** | **28 %** |
| 270.4 N·m | 6.0° | 9 mm | 20 % |
| 540.8 N·m | 3.0° | 5 mm | 10 % |

🔴 **At the joint's cap the stop needs 8.3°, 28 % of the tilt range** — 13 mm
of squash at r=90. A rubber bumper does not do that; a spring or a long crush
feature does, at the cost of the range it uses.

🔴 **That assumes the push has ended.** Held through the give, it also goes
through the pivot — 66.2 N·m at the column top and 515 N of shear — so the
cross bolts cap the stop at **116.8 N·m**, which needs **25.9° of give, 86 % of
the range**. That case cannot be designed to.

## 6. Three ways past it

### a. Make the joint carry more — open

The cross bolts are the cap, and they are metal on metal, the cheapest thing
here to improve. The spigot's contact on the tube wall is not credited, so
every cap is a floor. "Per level" is how many bolts bear at each of the two
levels:

| depth | per level | caps at | binding | × shove | give |
|---:|---:|---:|---|---:|---:|
| **60 mm** | **2** | **194.3 N·m** | cross bolts | **3.59×** | **8.3°** ← drawn |
| 100 mm | 2 | 370.9 N·m | cross bolts | 6.86× | 4.4° |
| 60 mm | 4 | 388.6 N·m | cross bolts | 7.19× | 4.2° |
| 100 mm | 4 | 570.3 N·m | flange | 10.55× | 2.8° |

Past 570.3 N·m the fork's four plug bolts bind instead.

### b. Take less travel — taken by ADR-0010

The energy **is** the sweep, so a narrower range is a smaller stop:

| range | sweep | energy | give |
|---|---:|---:|---:|
| −25…+15 | 40° | 37.8 J | 11.1° |
| **−20…+10** | **30°** | **28.3 J** | **8.3°** ← chosen |
| −15…+10 | 25° | 23.6 J | 7.0° |
| −15…+5 | 20° | 18.9 J | 5.6° |

`params.py`'s **seated face at −17°** and **standing one at +9°** are both
inside −20…+10, so the range cost no part and no reach in use.

### c. Set a smaller design shove for this case — open

A figure for what a hand can do to something that *moves away* would shrink
every number here (§2). It is a **decision, not a computation**.

## 7. 🔴 A stop that only holds

With the head resting on its stop at a limit and the design push at its edge,
nothing moves: `SHOVE_N` applies as it stands, and every section below the head
takes the push's **whole lever**. [yoke-fork.md](yoke-fork.md) sized a head
that **turns**, where the push goes through the pivot and the head's inertia
takes the rest:

| | turning | held | held margin |
|---|---:|---:|---:|
| column top, Z 1071.5 | 66.2 N·m | **120.3 N·m** | |
| worst cross bolt | 881 N | 1495 N | **1.48×** on 2208 N |
| worst plug bolt | 394 N | 732 N | 4.87× on 3565 N |

The arms depend on where the stop's force lands. Per arm at the plate top,
Z 1089.5, with the head held:

| stop | per arm | arm | root, Kt 1.356 |
|---|---:|---:|---:|
| bears on the arms | 55.5 N·m | 2.16× | **1.59×** |
| bears on the plate | 28.5 N·m | 4.22× | 3.11× |

🔴 **A stop on the arms takes the printed root to 1.59×** against the arms' 3×
target, so the stops bear on the plate. The arms then keep what yoke-fork.md
sized, and the plate takes the stop's force (§10).

🔴 **The cross bolts fall to 1.48× wherever the stop is**, from 2.51× on the
turning head: the push's lever reaches the column top, and the joint is below
everything.

## 8. Where on the plate a stop can catch the head

The head is only 55 mm deep, so a block under its **bottom** gets at most a
27.5 mm lever: **1966 N held, 7066 N at the joint's cap**, on a 2.5 mm shell.
An upright post beside the head does better.

At a limit the head's face **leans**, so its rounded bottom edge, 10 mm radius
(`params.HEAD_EDGE_R`), reaches out furthest and meets an upright post first,
pushing it level. The lever is how far below the axis that happens; the plate
top is Z 1089.5:

| limit | face | X | lever | post | held | at cap | over |
|---:|---|---:|---:|---:|---:|---:|---|
| −20° | rear | −58.9 mm | 83.3 mm | 27.2 mm | 649 N | 2333 N | grown |
| +10° | front | 43.7 mm | 90.5 mm | 20.0 mm | 597 N | 2147 N | flange |

"Over" is where the contact lands: the 100 mm 6061 plug flange, the plate's
110 mm square core, the part grown past it for the stops (§9), or "off" past
the plate.

🔴 **At −20° the rear reaches X −58.9, past the square's −55.0 edge before the
post has any thickness.** At +10° the front meets a post at X +43.7, 20 mm up.
A post shaped to catch the face higher up does not help: its root still stands
beyond this point, and the lever falls.

## 9. What the plate has to grow by

A post stands **beyond** the point it catches, so the plate must reach that
point plus the post's thickness. The peak force is the stop's own choice: at
least the held push, **649 N**, at most what the joint's cap lets it resist,
**2333 N** (§5's 8.3° of give), both on the shorter lever. Thickness is a
screen: plain root bending, 3× on PETG's 45 MPa, printed with the plate.

| peak | wide | rear t | reach | front t | reach | PETG | 6061 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 649 N | 50 mm | 11.9 mm | 70.8 mm | 10.2 mm | 53.9 mm | 87 g | 40 g |
| 649 N | 80 mm | 9.4 mm | 68.3 mm | 8.1 mm | 51.8 mm | 87 g | 33 g |
| 649 N | 120 mm | 7.7 mm | 66.6 mm | 6.6 mm | 50.3 mm | 91 g | 27 g |
| 2333 N | 50 mm | 22.5 mm | 81.5 mm | 19.3 mm | 63.0 mm | 180 g | 72 g |
| 2333 N | 80 mm | 17.8 mm | 76.8 mm | 15.3 mm | 59.0 mm | 167 g | 58 g |
| 2333 N | 120 mm | 14.5 mm | 73.5 mm | 12.5 mm | 56.2 mm | 165 g | 48 g |

"Reach" is how far from the axis the plate must run; the square runs 55.0 and
the flange 50.0. PETG is the plate's full-width strips past the square plus
both posts; 6061 is the flange grown under both posts, which matters only if
they stand on metal. The rear always grows, by 12 to 26 mm; the front fits
inside the square only for a held-push post. ⚠️ The price is 87 to 252 g, high
up; a tab under each post instead of a full-width strip is less.

**Chosen (`decisions.py`): posts 80 mm wide, built for the joint's cap**
(`TILT_STOP_PEAK`, `TILT_STOP_POST_W`), because a stop built only for the held
push would need the whole 30° range as give (§5). The posts need 76.8 mm behind
the axis and 59.0 ahead; the plate runs to **78.0 and 60.0**
(`params.FORK_PLATE_XR`/`XF`), the CAD builds it, and the study asserts the
plate covers the posts. 🔴 **The flange is unchanged, so the posts stand on
PETG past its 50.0 edge.**

## 10. 🔴 The plate under the chosen posts

2333 N on each 80 mm post, a 12 mm plate and no load spreading, in the
conservative unsupported strip envelope
`sigma = F/(w*t) + 6*F*(h+t/2)/(w*t^2)`. The force is horizontal, so the X
overhang adds no F*X moment; carrying F*h from the plate top to its centroid
adds F*t/2. The envelope credits no partial contact where the front footprint
overlaps the flange.

| post | root N.m | centroid N.m | plate MPa | margin |
|---|---:|---:|---:|---:|
| rear | 63.49 | 77.49 | 42.79 | 1.05x |
| front | 46.62 | 60.62 | 34.00 | 1.32x |

Both fail the 3× target on 45 MPa PETG, and that is in-plane strength; layer
tension and root fillets need testing. The local couple gives 484 N per tension
M4 rear and 379 N front before prying, and equal sharing 583 N of direct shear
per bolt; these exclude the opposing pivot reaction (§4 has the whole
assembly's couple). Hole bearing, washer pull-through and prying are open.

| full-footprint flange proposal | reach mm | growth mm | added 6061 g |
|---|---:|---:|---:|
| rear | 76.75 | 26.75 | 43.3 |
| front | 59.00 | 9.00 | 14.6 |

Together 57.9 g at the current flange width and thickness. They cover the post
footprints but **do not establish 3×**: unbonded underside contact takes no
tension, so uplift still passes through PETG to the existing M4 bolts, and no
finite growth alone reaches 3× in this model. Clamped or bonded support, or a
metal stop load path, needs contact and anchorage design first.

🔴 **The plate alone carries 818 N per post at 3×**: a stop resisting
68.1 N·m, which needs 23.8° of give, 79 % of the range. A stop built for the
joint's cap needs a metal load path, and none is designed.

## What this does not do

- **It designs no stop**: no feature, material or travel, and not the stop's own
  structure.
- The cross bolts are credited in **bearing only**; the spigot's contact on the
  tube wall is not counted, so every joint cap is a floor.
- The plate is screened, not sized: the post's root fillet, layer direction and
  joint to the plate are not designed, and contact and uplift anchorage (§10)
  are open.
- The shell where a post meets it, a line contact on its 10 mm edge radius and
  2.5 mm thick, is not checked.
- The 28.3 J ceiling is **unreachable** (§2) and used anyway. Designing to an
  unreachable bound is conservative; designing to a number nobody set is
  arbitrary.
- ⚠️ The stop is taken as **constant-force** over its give. A rubber bumper
  stiffens as it crushes, so a real one needs *more* travel for the same peak.
- The inertia is the **modelled** head's, and four of its five parts carry
  assigned masses. It changes how *fast* the head arrives, not the energy.
- Nothing here covers the head being pulled, hung on, or struck by something
  that is not a hand.
