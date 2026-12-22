# The aluminium deck is a conductor under everything live

`python chassis/studies/deck-bonding.py`

[ADR-0004](../../docs/adr/0004-aluminium-deck.md) notes that an aluminium deck
is a conductive plane under the battery, driver and PC — usually an advantage
for grounding, and a hazard if a live terminal can touch it
([power-block.md](power-block.md)). This study addresses that question, and
chooses no bonding scheme, no fuse and no insulator.

## It is not a shock hazard, and that is the finding

**29.2 V** at full charge, against the **60 V** below which a DC system is not
a shock hazard to a person. So ADR-0004's question is not an insulation
question at all. It is: **where does the current go on the first fault, and is
anything in that path rated to interrupt it?**

## What sits on the deck, and what is between

Four modelled items have their underside flush with the deck's top face.

| item | X | Y |
|---|---|---|
| LiDAR pedestal | 189…280 | −51…51 |
| battery pack, 8S | −218…−78 | −66…66 |
| column base plug | −60…60 | −60…60 |
| driver ZLAC8015D | 67…98 | −75…75 |

🔴 **What is modelled between any of them and the deck: only the pack's
printed PETG tray**, a 3 mm floor under its cells, which insulates them from
it. Its bars, over the cells on printed pads, are 6061 screwed into the deck
([hold-downs](hold-downs.md)). The mini PC and the power block stand on 6061
trays screwed into it too, so neither is flush with the deck, but under each
the tray **is** the deck, electrically, and nothing is drawn between the power
block's unselected parts and its tray.

Under the deck hang the rear guards
([ADR-0032](../../docs/adr/0032-a-printed-guard-all-round-each-rear-tyre.md)):
printed PETG, each on steel M3 screws through the deck into brass heat-set
inserts in the guard, 8 in all. The screws and inserts touch the deck and the
guard, and the guard is plastic, so they join the deck to nothing it was not
already joined to.

## The numbers behind the question

| | |
|---|---|
| dead short across the pack | **859 to 1197 A** |
| what the robot draws continuously | 19.7 A at the LiFePO4 knee |
| so the fault is | **44 to 61×** the load |
| 500 mm run across 400 mm of the sheet | **9.0 µΩ**, 1116× less than the rest of the loop |
| the pack holds | **1428 kJ** |
| all of it into the deck's own 3.93 kg | **405 K** — from room temperature, short of 6061's **582 °C** solidus |

## Cell resistance, and why the low end is the dangerous one

Cell resistance is taken from the owner's 32140 listing, **1.8–3.0 mΩ** (AC
1 kHz), plus an assumed **10 mΩ** of busbar, cable and contact.

**A lower-resistance cell is the dangerous one here**, which is the opposite
of the usual intuition. For what the pack may *deliver* the weak end is the
safe read; for what a *fault* passes it is the strong end.

The conclusion about bonding does not turn on the exact figure — at either end
of the band the deck is still the best conductor in the loop. **The fuse
specification does.** An interrupt rating is the one fuse property that cannot
be recovered from by trying again, and every fuse on this pack must clear
**1197 A**.

⚠️ **Still not a datasheet.** It is a retailer listing describing the 32140
format generally, and **AC 1 kHz impedance is not DC internal resistance** —
it is usually the lower of the two, so the true DC figure is probably somewhat
higher and the fault somewhat lower than printed. The assumed **10 mΩ** of
busbar, cable and contact is unchanged.

⚠️ The 405 K is the **energy available**, not a prediction. A BMS, a fuse or
the fault itself would intervene long first, and **none of those three is
designed**. The figure is there to size the question, not to answer it.

> The deck is not a barrier and not a weak link in a fault path. It is the best
> busbar on the robot.

## The two topologies, and what each costs

**Bonded** — the deck tied to pack negative.

- a positive-to-deck touch is a dead short, so it blows a fuse and announces
  itself on the **first** fault;
- one defined reference for shields, the driver case and the PC;
- ⚠️ every negative-side fault becomes a current path through the structure,
  including through the caster and mast bolts;
- 🔴 the fuse must be **at the pack**, not downstream — a short from the pack's
  own positive terminal to the deck bypasses anything further along.

**Floating** — the deck tied to nothing.

- the first fault, either polarity, does nothing at all;
- 🔴 and is **undetected**, so the *second* fault is the dead short, with both
  faults live at once and no warning that the first ever happened;
- 🔴 detecting it needs insulation monitoring — a circuit nobody has drawn, and
  outside this repo's scope today.

## What this does not do

- **This decides nothing**: no bonding scheme, no fuse rating, no insulator
  under any part, no standoff height.
- **The ZLAC8015D's terminals are measured** from its vendor STEP, and the
  model stands it terminal face up, **97 mm** over the deck. Where its cables
  run is not decided, so whether a live conductor can reach the deck is
  unknown. Its case sits on the deck either way.
- **Per-branch fusing** is [branch-protection.md](branch-protection.md)'s and
  [fuse-families.md](fuse-families.md)'s. The fuse this study says must sit
  at the pack is placed by
  [ADR-0006](../../docs/adr/0006-8s-pack-capped-driver-post-fuse.md), not
  here: an MRBF on the battery post, where a bonded deck needs it. It has both
  ends of a rating: it carries the whole bus at the driver cap, **36.0 A**,
  under the cell listing's optimistic 45 A, and fuse-families.md finds three
  families that cover it. The upper end is a retailer listing's, not a filed
  datasheet's. **The charge port is still in no document.**
- **No test, no measurement, no circuit.** Geometry from the model, energy and
  resistance from first principles, the cell resistance from a retailer
  listing and the loop's 10 mΩ assumed.
