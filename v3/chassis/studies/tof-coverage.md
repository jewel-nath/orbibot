# ToF coverage — two wide-view sensors, front and rear

`python chassis/studies/tof-coverage.py`. Computed, not measured.

OrbiBot v3 uses two Time-of-Flight 8×8 multizone wide-field sensors — ST's
VL53L5CX — front and rear, replacing the six-sensor ring the earlier layout
carried. This study asks what the two see and what they cannot.

🔑 **The two do the job the ring was there for, and the ring could not do the
one job the two cannot either.** Tilted 6° down, each sees the whole band
from the floor to the LiDAR plane from 357 mm out; neither sees any of the
robot; both windows pass the view. What two sensors give up is the sides —
and at the sides, during a turn, neither two nor six see the band whole. The
rear sensor stands on v3's rear face, at X −279
([ADR-0030](../../docs/adr/0030-two-motors-at-the-rear-two-casters-in-front.md)).

## The evidence

Two web pages, both read on 2026-09-23, and neither is the datasheet. Every
figure the script uses is in `chassis/vendor_specs.py` with its source.

| | [ST's product page](https://www.st.com/en/imaging-and-photonics-solutions/vl53l5cx.html) | [the listing](https://store.roboticsbd.com/distance-proximity/3100-vl53l5x-v2-tof-wide-field-time-of-flight-laser-ranging-sensor-module-robotics-bangladesh.html), RBD-3100 |
|---|---|---|
| field of view | 65° diagonal, square, reducible in software | 63° diagonal |
| zones | 4×4 or 8×8 | 8×8 |
| frame rate | 60 Hz capability, in a mode it does not name | up to 60 Hz |
| range | up to 400 cm | 0–400 cm |
| supply | AVDD 2.8 or 3.3 V, IOVDD down to 1.8 V | 3–5 V |
| bus | not stated | I²C |
| size | the module, 6.4 × 3.0 × 1.5 mm | not stated, nor the mounting |

The listing calls the chip "VL53L5X" and says 63° where ST says 65°; a
listing, not a live price.

⚠️ The datasheet is not filed. ST's page links DS13754 and two application
notes that bear on this robot — AN5894 on the fields of view, AN5856 on cover
glass. What is missing is named in `vendor_specs.py`: the per-axis field, the
frame rate in each zone mode, power, the I²C address and LPn behaviour, and
the board's outline.

One side of the square field is bracketed, because the page gives only the
diagonal. Angles added in quadrature give 44.5° from 63° and 46.0° from 65°;
a flat square gives 46.9° and 48.5°. Coverage below uses the narrowest,
44.5°, because a narrow view sees less; self-view and the window use the
widest, 48.5°, because a wide view is the one that catches the robot.

The body the model draws is the filed STEP's measured envelope,
25.00 × 10.60 × 10.65 mm — an AliExpress breakout whose headers make the
10.65. Whether it is the listed board is not established.

## 1. Vertical — the tilt

The sensor's face is at Z 190, 6.5 mm behind the skirt's outer face.
Millimetres ahead of the skirt, 44.5° view:

| tilt | floor from | top reaches Z 296 | whole band beyond |
|---|---|---|---|
| 0° | 457 | 252 | 457 |
| 4° | 378 | 314 | 378 |
| 5° | 362 | 334 | 362 |
| **6°** | **347** | **357** | **357** |
| 7° | 332 | 382 | 382 |
| 8° | 319 | 410 | 410 |
| 10° | 294 | 481 | 481 |
| 15° | 243 | 824 | 824 |
| 20° | 202 | 2663 | 2663 |

6° down, `params.TOF_TILT`, is where the floor and the plane arrive closest
together — the floor at 347 mm, the plane at 357 mm, which sets the band — and
the least distance of any tilt from 0° to 20°. The wide view at the same
tilt sees the band from 319 mm.

🔴 Closer than that, a low object is seen only above the bottom edge. That is
the near field these sensors cannot cover from Z 190; the
[bumper](../build/build-layout-v3.md) meets it at the front.

## 2. Plan — the two against the old six

The front view spans the whole 500 mm lane at the sensor's own height from
608 mm ahead of the skirt, and floor to Z 296 across it from 619 mm.

The on-the-spot turning sweep, about the middle of the drive axle, is
1043 mm across and leaves 5717 cm² of floor outside the base. The old six are
taken as the same sensor at the same set-back and tilt, with the rear one on
v3's rear face, so only the count differs:

| share of the sweep seen, below Z 296 | two | six |
|---|---|---|
| at some height | 13.3 % | 21.9 % |
| whole, floor to Z 296 | 3.0 % | 3.0 % |

🔑 The ring did not close the turning gap either. The drive axle stands near
the rear and the front casters' swing sets the circle's radius, so the sweep
reaches furthest behind the rear face, at most 421 mm beyond the skirt at
180°. Only there, past the 319 mm from which even the wide view sees the
whole band, is any of it seen whole — the 3.0 % both counts share, all of it
the far rim behind the robot. At the
sides no sensor like these at Z 190 on the skirt sees it whole, however many
there are. Before turning on the spot, the rear sensor is the one that sees
the floor the front corners will swing through.

Its rim, seen at no height, in bearings from the drive axle — 0° ahead, 90°
to the left:

- by the two: 3…160° and 200…357°
- by the six: 3…24, 30…56, 80…160, 200…280, 304…330 and 336…357°

## 3. Self-view

From each corner of the module, with the wide 48.5° view — degrees outside
it, where zero or less would mean the sensor sees it:

| sensor | what it must not see | outside the view by |
|---|---|---|
| F | its casters | 55.3° |
| F | the bumper band's room | 9.9° |
| F | the cliff pair at 15° | 55.6° |
| B | the drive tyres | 61.8° |
| B | the rear cliff room | 57.1° |

A caster's sweep is taken whole: a cylinder of the wheel's swing radius from
the floor to deck 1's underside, which holds the fork as well. The bumper
band's room is the volume the band sweeps along its stroke, at rest and
pushed in: across the front from Z 60, and round each front corner to 90°
above deck 1 from Z 136, both up to Z 150
([bumper wrap](bumper-wrap.md)). Its top front edge at rest, X 339, Z 150,
is the nearest thing to the front sensor's view, and the tightest margin in
the table. The front cliff pair is drawn turned 15° forward on its blocks
([cliff view](cliff-view.md)). Behind the mast's axis there are no casters;
the rear sensor is checked against the drive tyres, which stand ahead of it
and well outside its view, and against the room reserved for a rear cliff
pair.

Neither window clips the view. At the skirt's outer face, 6.5 mm out, each
sensor needs an opening 12.7 mm wide, from 5.4 mm below its axis height to
3.6 mm above. The 28 × 16 window leaves 7.6 mm each side, 4.4 above and
2.6 below — the bottom edge is the tight one, and it is where a tilt past 6°
would run out first.

So **each sensor still sees its band**, floor to Z 296, from 357 mm out:
nothing of the robot stands in either view, the band's room wrapped 90°
round each corner, at rest and pushed in, included.

## What this means

- Two is enough for what the ring was there to do: looking ahead and behind
  below the LiDAR plane, with a window that passes the view and no self-view.
- The sides are a gap either way. Turning on the spot, no sensor at this
  height sees the band whole; two see less of it partially than six did. The
  LiDAR covers the scan plane only.
- The cliff pair stays. OrbiBot v2 dropped its cliff sensors for the
  VL53L5CX's lower zone rows; that has not been validated for v3, and seeing
  the floor is not detecting a drop.

## What this does not cover

- The sides below the LiDAR plane during a turn. §2 is the size of that gap,
  not a way to close it.
- The rear has no bumper and no cliff sensor, so reversing rests on the rear
  sensor and the LiDAR alone.
- Seeing the floor is not cliff detection. Whether the lower zone rows can
  tell a drop from a dark floor is unvalidated.
- Frame rate is reported, not turned into a speed: the page gives 60 Hz in a
  mode it does not name, and the rate in each zone mode is in the datasheet,
  which is not filed.
- A cover over the window, and crosstalk from its edges or its glass inside
  600 mm — the page's own limit for cover-glass immunity. Both are bench
  tests; see the [validation plan](../../docs/validation-plan.md).
- Black, thin and shiny targets, and the floor's own return at this tilt.
- The board's mounting. The body is the STEP's envelope and nothing holds it.
