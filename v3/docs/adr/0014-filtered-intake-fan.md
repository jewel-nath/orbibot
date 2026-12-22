# ADR-0014 — The base is cooled by a fan blowing in through a filter

**Status: accepted by the owner, 2026-09-24. Not implemented.** No fan,
filter, grille or position is drawn or selected. The figures below were
computed on an earlier layout: [vent options](../../chassis/studies/vent-options.md)
prints the current ones, which the [baseline](../current-baseline.md)
carries, with the foot gap that is the fan's outlet narrowed by the rear
guards ([ADR-0032](0032-a-printed-guard-all-round-each-rear-tyre.md)).

## Decision

| | |
|---|---|
| `COOLING` | **a filtered intake fan** |
| `COOLING_PRESSURISED` | **yes** — the fan blows in, and air leaves by the foot gap |

## Why

92 W lands inside the skirt, and the lid closed the chimney: sealed, the air
rises 30 to 50 K, 55 to 75 °C inside against PETG softening at 80
([skirt thermal](../../chassis/studies/skirt-thermal.md)). The foot gap at the
wheel wells, 232 cm², was always the bottleneck, so no passive outlet does
better than 16.2 K, and a 150–300 cm² lid vent gives 24.3 to 18.9 K
([vent options](../../chassis/studies/vent-options.md)). That is 44 to 49 °C
inside a 25 °C room, above the mini PC's assumed 35 °C intake. Only forced air
gets there: a 10 K rise needs 28.4 m³/h, 16.7 CFM, which an 80 mm fan is rated
for in free air.

The fan blows **in**, through a filter, so the box runs slightly above
ambient and air leaves by the foot gap instead of entering there with the
floor's dust. Its opening is a fan-sized grille, far smaller than the 150 cm²
where a passive vent starts to be worth having.

The alternatives were a passive lid vent — in the surface people look down
on, where dust falls straight in, and four to nine times the 35 cm² that
[ADR-0009](0009-lidar-rises-and-the-lid-gets-a-seat.md) refused — and skirt
louvres, within a kelvin of a lid vent but competing with the ToF windows,
the waist slot and the seam laps for the wall.

## Consequences

- A fan, a filter and a grille to place; the 1.5 W the thermal model already
  adds for a fan; some noise; a filter to clean.
- The foot gap becomes the outlet. Option A in
  [skirt loads](../../chassis/studies/skirt-loads.md), growing deck 1 outboard
  of the tyre, would close it, so that option now has to leave an outlet.
- Through a filter and a grille the fan moves less than its free-air rating,
  by an amount only its own curve can say.

## What stays open

The fan, its position and its filter; the flow through them; an ambient
temperature, which no document specifies (25 °C is assumed); and every
component's own limit — the mini PC's 35 °C intake is assumed, not filed.
