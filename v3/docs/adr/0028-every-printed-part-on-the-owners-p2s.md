# ADR-0028 — Every printed part on the owner's Bambu Lab P2S, the base shell in eight

**Status: accepted by the owner, 2026-10-01. The printer is selected, not
bought. In params.py and the v2 and v3 builds** (`decisions.PRINT_ALL_ON_P2S`,
`decisions.PRINTER`, `part_mass.BED`, `params.SKIRT_SEAMS`, `SKIRT_PANELS`,
`decisions.LID_KEY_TABS`). Amended on v3 at the
[chassis plan](../../chassis/design-plan.md)'s step v3.4, as
[ADR-0031](0031-tilt-stop-protector-peak-current-and-t-spine.md)'s review
asked: a rear corner's R50 arc is too short to carry a panel's land and
laps, so each rear corner panel and plate is an L, its seams 140 mm along the
faces at X −90 and Y ±60 (`params.SEAM_STEP_R`); every printed part still
fits the bed ([shell splitting](../../chassis/studies/shell-splitting.md)). On
v2's eight panels the [skirt FEA](../../chassis/build/fea-skirt-v2.md) holds
the hand only with the lid's keys counted, which
[ADR-0029](0029-the-skirt-holds-the-hand-on-the-keyed-lid.md) accepts; v3's
split waits for the plan's v3.9 FEA. Computed, not tested.

## Context

ADR-0016 named the print service's Anycubic Kobra 3 Max, 420 × 420 × 500
mm, to be reconfirmed before an order. The owner now means to buy a Bambu Lab
P2S and print the whole robot on it.

The P2S, as its published specification gives it: a **256 × 256 × 256 mm**
build volume, a 0.4 mm hardened-steel nozzle to 300 °C, a bed to 110 °C,
and an enclosed chamber that is not actively heated. Bambu Lab's own
specification page refuses an automated fetch, so these come from the
search index of that page and two independent listings, which agree. They
are to be confirmed on the delivered machine.

On that bed 15 of the 23 printed parts fit as they were. The eight that did
not are the whole base shell: the four skirt panels, 350 to 390 mm long, and
the four lid plates, 365 to 390 mm long. A 3 mm plate cannot even lie
across the bed's 362 mm diagonal.

## Options the owner was given

- **Re-split the base shell for the P2S.** The whole robot prints on it; the
  shell's seams, keys and bolts roughly double, the skirt FEA re-runs, and the
  skirt shows eight seams instead of four.
- **P2S and the print service.** The 15 that fit on the P2S, the base shell
  at the service as designed.
- **Decide later**, at the print release.

## Decision

**Every printed part is printed on the P2S.** `part_mass.BED` is its 256 mm
cube. The metal parts stay metal: deck 1, the spine and its ears, the
dropouts, the base and top plugs, the column, the trays and every other 6061
part are cut or machined as before.

**The skirt is eight panels, cut at the outline's eight tangent points**,
where each flat face runs into a corner arc. Each corner is a panel and each
flat face is a panel. Today's four seams are four of the eight, so every
seam still sits on a line the outline already has.

**The lid is eight plates, cut on the same planes.** The front plate takes
the strip beside deck 2's opening, as it did.

**The corner plates carry the lid's key tabs, and the face plates the
pockets**, so a face plate lifts off first.

The eight-way cut and the key tabs are engineering choices made to the
owner's decision, not further owner choices:

- [Shell splitting](../../chassis/studies/shell-splitting.md) finds seven
  equal pieces the fewest that fit once each carries the foot's land and a
  seam's lap. Their seams fall wherever the division puts them, and one lands
  on the rear ToF window until the set is turned. The tangent cut is
  symmetric and keeps each seam where flat meets curve.
- With the tabs on the corners, the bigger face plates come off first, as
  ADR-0023's L and R plates did.

## Consequences

- **More seams.** The skirt has 8 seams, each with its spigot. The lid has 8
  plates with two keys at each corner-to-face seam, and the lid bolts go from
  27 to 28.
- **The side panels' feet.** The left and right faces run over the wheel
  wells, so only about a fifth of each one's foot has deck under it, and each
  takes one foot bolt. They hang from the lid, as ADR-0020 has the wells' runs
  do.
- **Mass.** The robot is computed at 28.58 kg, CG Z 245.3 mm. The forward
  rigid-wall tip stays short without the bumper.
- **The skirt FEA's figures are the four-panel run** until step 3.12 runs the
  eight. The foot bolts' pull, the panels' margins, the keys and the lid
  bolts are re-priced there, and any that fail come back to the owner.
- **Looks.** The skirt shows eight seams instead of four, each where flat
  meets curve, and the lid's seams lie on the same lines. ADR-0002's exterior
  is otherwise unchanged.
- **Phase 4's head must fit the 256 mm bed.**
- The print service is no longer needed for printing; the metal is still
  cut and machined by a service.
