# ADR-0034 — The bumper band wraps to the sides, and the cliff pair is aimed forward clear of it

**Status: decided by the owner, 2026-10-09, on the options below. Drawn in
v3's CAD** at the [chassis plan](../../chassis/design-plan.md)'s step v3.7,
as reserved rooms and placeholders, computed, not built
([build layout](../../chassis/build/build-layout-v3.md)). The band's end
guides, its corrected sensing range and the notch's size came after the
owner's choice, from this step's reviews; shown them, the owner kept the
one-piece band with its end guides, 2026-10-09 (see "What changed after the
choice"). It amends
[ADR-0013](0013-sprung-bumper-band.md)'s open wrap and, in front of the
cliff pair, how low the band reaches; and it is the aimable cliff mount
[ADR-0031](0031-tilt-stop-protector-peak-current-and-t-spine.md) names. No
cliff sensor is selected. The cliff arithmetic below is the stop the owner
was shown, layout B's in the sim; the sim now runs on the drawn v3, and its
stop and the speeds it gives are in
[v3 in the sim](../../chassis/sim/v3-in-the-sim.md).

## Context

The bumper band's room was reserved 55° round each front corner, short of
the wrap at which the band would set the robot's width, and the chassis plan
asked for a wrap toward 90°. The band detects a hit by sliding back along X
and closing switches. A push square to its face, partway round a corner,
drives it back only while the push's component along X beats the friction
at its guides and along its face; past an angle that friction sets, the band
jams and no switch closes
([bumper wrap](../../chassis/studies/bumper-wrap.md)).

The front cliff pair looked straight down from under deck 1's front edge,
placeholders with nothing holding them, and the plan asked for a mount
aimable 15–20° forward. Aiming forward moves the floor spot each sensor
watches further ahead of the front casters' contact patches and takes the
swivelling casters out of its view; but the band pushed in stands in the
view of a sensor aimed forward
([cliff view](../../chassis/studies/cliff-view.md)).

## Options the owner was given

The band's options and the cliff view's were shown as true-scale drawings,
and the cliff mount's as a schematic, not to scale. Each picture was drawn
before this step's reviews; the next section says what changed after.

- **The band round the corners:** one band to 90° on slides along X, which
  the picture showed sensing to about 60° and jamming past 68–79° at the
  slides' friction, and guarding beyond (recommended); stop it at about
  58°, sensing all of it and leaving the corners past it bare; or a front
  band and two separately sprung corner pieces that sense everywhere, at
  three sets of springs and switches.
- **The cliff mount:** a printed block per side with its aim built in,
  re-aimed by reprinting (recommended); or a block and a carrier on a pivot,
  locked by a screw in holes at 0, 15, 17.5 and 20°.
- **The band in the cliff sensors' view:** aim 15° forward and notch the
  band's bottom edge in front of each sensor (recommended); aim forward and
  accept that the pair is blind while the band is pushed in; or keep them
  straight down. The picture was a side view at the old pivot, with a cone
  that was drawn 12.5° either side for illustration; the notch it showed was
  about 40 mm wide, its bottom at about Z 96, and the warning was 149 mm.

## What changed after the choice

- **The band could not sense at all as first drawn.** On the corner slides
  alone, their bushing as long as the corner room allows, a hit twists the
  band and it jams from the corner's start at every friction, like a drawer
  pushed at one corner. The build gives each end a straight tail running in
  a guide on the side panel, and the sensing range is computed again with
  the friction along the band's face, which the picture left out
  (Decision 1). Shown the tails, the guides and the corrected range, the
  owner kept the one-piece band with its end guides, over separately sprung
  corner pieces or a floating band.
- **The cliff view is taken from anywhere on the sensor's face**, with the
  cone `params.CLIFF_CONE_MAX` holds a chosen sensor to, since the chosen
  sensor's optics may stand anywhere on it. That is a selection requirement
  the owner was not shown, and it sets the notch's size (Decision 3) and
  how close the view comes to the casters (Consequences).
- **The block as built** is not the schematic's: its pivot hangs below
  deck 1, behind and inboard of the old station, and the block covers the
  body out from the body's inboard face, on large washers (Decision 2).

## Decision

1. **The band wraps each front corner to the side**, in one piece, at the
   same stand-off all round, on slides along X in the rooms inside the
   skirt's front corners; past its 90° point each end runs on along the side
   as a straight 55 mm tail in a fixed guide on the side panel, which holds
   it over 25 mm. The end guides are what let it sense: on the corner slides
   alone, their 12 mm bushing jams the band from the corner's start at
   every friction. With the guides 168.5 mm from the corner slides, a push
   square to its face drives it back out to 68.2–78.7° round each corner
   while its face does not rub, and only to 41.6–52.1° if it does, at an
   **ASSUMED** μ of 0.2–0.4 at the guides and 0.5 along the face; at 60° it
   takes 3.38 to 11.00 times a head-on push, or jams. Beyond that it guards:
   it stops the hit and does not sense it. The robot becomes 578 mm wide,
   inside the 600 mm target, and the turning circle does not change
   ([bumper wrap](../../chassis/studies/bumper-wrap.md)).
2. **Each front cliff sensor sits on a printed block with its aim built
   in**, held up into deck 1's thread by two M4 × 16 through 6061 sleeves,
   each on an ISO 7093 12 × 1 washer. It is drawn at 15° forward and
   re-aimed by reprinting within 15–20°. Its pivot stands 6 mm under deck 1,
   so the block keeps 4 mm over the body for the sensor's own screws; it
   stands 2 mm behind the old station, so the turned body stays inside
   deck 1's edge at every aim, and 1 mm inboard of it, so the body keeps
   5 mm off the casters' sweep. The block covers the body out from its
   inboard face, is relieved round the tip of the front skirt panel's foot
   bolt over it, stands a 2 mm shoulder behind the body, and is printed deck
   face down ([build layout](../../chassis/build/build-layout-v3.md)).
3. **The band's bottom edge rises in front of each front cliff sensor**, so
   that a cone up to 15° either side of the sensor's axis, from anywhere on
   its 13 × 25 face, misses the band pushed fully in. It is sized at 20°,
   the range's steeper end, so a reprinted block needs no change to the
   band. On the sensor's line its bottom stands at Z 109.0, where 15° would
   need Z 105.4; and since the view spans |Y| 60.2–117.8 at the band's lower
   edge, Z 60, the band's room is cut from |Y| 59.7 to the end of its front
   face, 40.3 mm a side
   ([cliff view](../../chassis/studies/cliff-view.md)).

## Consequences

- **The warning depends on how the casters are turned.** Aimed 15° forward,
  each sensor's axis meets the floor 148.2 mm ahead of the front casters'
  contact patches with the casters trailing, as they do driving forward,
  against 115.0 straight down. Each caster's wheel trails its pivot
  whichever way it last rolled, so turned sideways its patch stands
  108.2 mm short of that spot, and leading, just after a reverse, 68.2. At
  `params.SIM_STOP_A`, 2.75 m/s², the hardest the sim's tyres stop v2's
  frozen layout B at an **ASSUMED** grip of 0.8, after an **ASSUMED** 20 ms
  of latency, a stop ends inside those from 0.85, 0.72 and 0.56 m/s; at that
  grip the rear tyres alone stop the modelled robot at no more than
  3.00 m/s². That is arithmetic against a simulated stop, **not a safe
  speed**: the 0.75 m/s cruise cap stands until stops are measured, and with
  the casters leading the braking alone from it overruns the lead by
  34.0 mm ([cliff view](../../chassis/studies/cliff-view.md)).
- **Past the jam angle nothing senses a contact**, and nothing stops a push
  on an obstacle that yields: ADR-0031's software check stops a push that
  makes no progress, and an obstacle that yields lets it progress. The
  motors' current limit only caps the force, at no more than the drive
  tyres can push, 134 N at the sim's assumed grip
  ([bumper wrap](../../chassis/studies/bumper-wrap.md)).
- **Under each notch the band does not reach down to Z 60.** Any obstacle
  lower than the notch's bottom and outboard of |Y| 59.7 passes under the
  band there, whatever its width, since the notch runs on to the end of the
  front face and the corners stand above deck 1
  ([cliff view](../../chassis/studies/cliff-view.md)). Behind the notch,
  below deck 1, a front caster swivelled inward may be the first thing it
  meets, and nothing in the band senses it.
- **The view is close to the casters.** At the 15° cone it stands 0.82 mm
  off their whole sweep at the least, over the aims from 15 to 20°. The
  block, above the wheel, sees nothing, and stands 4.21 mm off the sweep in
  plan: the 5 mm rule the casters keep is for what looks down
  ([cliff view](../../chassis/studies/cliff-view.md)).
- **A forward aim costs** an oblique floor return, so a shiny or dark floor
  is a bench test for the sensor chosen, and more sensitivity to the
  robot's pitch: the 20 mm cable protector under the casters lengthens the
  range along the axis by 29.9 mm at 15°
  ([cliff view](../../chassis/studies/cliff-view.md)). The front pair covers
  neither spinning on the spot nor reversing.
- The [build layout](../../chassis/build/build-layout-v3.md) draws each
  block, its sleeves and its screws, adds their taps and a cable hole for
  each to deck 1's preview drawing, on its pending layers, not for cutting,
  and reserves the band's room as the volume it sweeps along its stroke,
  with the notches cut from it and a room for each end guide on its side
  panel.
- `decisions.BAND_WRAPS_TO_SIDE`, `decisions.CLIFF_BLOCK_FIXED_AIM` and
  `decisions.BAND_CLEARS_CLIFF_VIEW` carry the decision;
  `params.CLIFF_CONE_MAX` holds the widest cone the chosen sensor may have,
  from anywhere on its face, and `params.BAND_TAIL`, `params.BAND_GUIDE_L`,
  `params.BAND_SLIDE_MU` and `params.BAND_FACE_MU` the tails, the guides'
  bearing and the assumed friction.

## What stays open

- Separately sprung corner pieces stay the way to sense past the jam
  angle, if the bumper phase's measured friction leaves too little.
- The end guides' design, a channel or a pin in a slot, and the friction at
  them, at the corner slides and along the band's face; the slides, springs
  and switches: the bumper phase's.
- The cliff sensor itself: a cone inside 15° either side of its axis from
  anywhere on its face, a range long enough at the steeper aim with the
  casters on the protector, and a body the block can take
  ([cliff view](../../chassis/studies/cliff-view.md)); and its screws and
  connector, its cable going up through the 8 mm hole behind the block
  ([build layout](../../chassis/build/build-layout-v3.md)).
- The rear cliff pair's mount. This block does not fit the room reserved
  for the rear pair under deck 1's rear strip
  ([build layout](../../chassis/build/build-layout-v3.md)): it needs its
  pivot 6 mm under the deck and a tongue back to its two screws, so the
  rear pair's design gives it a mount of its own or a larger room.
