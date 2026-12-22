# The pack stays 8S, the driver is capped, and the fuse sits on the battery post

**Status: decided by the owner, 2026-09-22. Not implemented and not
validated.** No register has been written to any driver, no fuse is bought,
no BMS is chosen. [docs/current-baseline.md](../current-baseline.md) carries the cap and the fuse
position as the current design. Of the two values the decisions handed
forward, the `2012h` overload factor is set by
[ADR-0031](0031-tilt-stop-protector-peak-current-and-t-spine.md) at 124 %,
with `2015h` at 12.9 A at most, the setting following the built robot's
weighed CG and the bench-measured torque per amp
([ADR-0033](0033-driver-across-in-front-of-the-column-and-peak-from-the-weighed-cg.md)), and the BMS cutoff
remains open there. The cap's margins below rest on the repo's working
Kt, 1.27 N·m/A, and the motor's torque per amp of driver current is
unmeasured, and the motor's drawing gives 1.0 N·m/A, so the step margin
the cap leaves rests on it
([drive check](../../chassis/studies/drive-check.md)).

## Decision

Three decisions taken together, because they interlock: 8S only works
because the driver is capped, the cap only matters because the pack is the
tightest part, and the fuse position follows from the fault current that
same pack makes.

1. **The pack stays 8S1P.** 12S1P is rejected.
2. **The driver's rated-current register (`2014h`) is capped at 10.4 A per
   channel**, not 8.3 A.
3. **The pack fuse is an MRBF on the battery post.**

Nothing is bought, nothing is contacted, no part number is chosen.

## Why

**8S vs 12S.** 12S1P buys a higher floor and a slightly lower CG (277.9 mm
vs 282.8 mm), but costs a different BMS, a different charger, four more
cells needing 66 mm more width on a deck with 132 mm spare, and both DC-DC
converters — a 43.8 V full pack is outside their 24 V input. The remaining
argument for 12S, that 8S1P's loaded terminal sits 1.2 V under the driver's
20 V minimum, only held at a 2.5 V/cell BMS cutoff, the bottom of the cell.
At a 2.8 V/cell cutoff the pack clears the driver's floor by +1.2 V instead.
**The 20 V floor is a BMS setting, not a consequence of series count**, so
raising the cutoff keeps 8S viable.

**The driver cap.** The driver's rated-current register lets the drive
branch be limited at source, for no parts and no space. 8.3 A (2C) looks
conservative, but its margin is measured against *nominal* motor Kt, and the
motor's own drawing carries ±10%: at the low end the margin is 15%, against
a peak case that is itself statically indeterminate. 10.4 A sits inside the
cell listing's 2C–3C band on its own terms (2.40C, not the 2.51C first
computed — pack current is not linear in phase current) and holds 1.44× even
at Kt −10%, against 8.3 A's 1.15×.

The cap alone does not protect the pack: `2014h` sets the *rated* current,
but the driver's overload factor (`2012h`, default 200% for 3.0 s) still
permits 20.8 A for 3 s — 26.42 N·m per motor, past the filed motor curve's
last plotted point (22.76 N·m at 60.6 A / 4.04C). `2012h` has to come down as
part of this decision for the cap to be a real pack-protection scheme, not a
cosmetic one.

**The fuse.** A short from the pack's own positive terminal to the deck
bypasses any fuse placed downstream, so the main fuse has to sit at the
pack. A blade fuse cannot break the fault current at all (1000 A interrupt
rating against 859–1197 A), and every fuse family that can starts at 30 A —
too coarse for the small branches. An MRBF (5000 A at 32 V, 30–300 A, about
25 × 25 × 13 mm, terminal-mounted) covers the main fault current and costs
the power-block tray no packing depth, because it is not in the tray at all.

## Consequences

The power block's corner no longer needs 25–26 mm of depth for a pack fuse;
[chassis/studies/branch-protection.md](../../chassis/studies/branch-protection.md) and [chassis/studies/power-block.md](../../chassis/studies/power-block.md) are
drawn against the post-mounted main. BMS sizing is now against the **capped**
drive's 36.0 A rather than the uncapped 50.1 A peak. No mechanical dimension
changes: nothing in chassis/params.py moves, the CAD is untouched, and mass
and CG are unaffected. The cell's C rating and internal resistance, and every
fuse's AIC, come from retailer listings rather than datasheets — the same
class of source that overstated this project's motor torque by a third
elsewhere ([components.md](../../components.md)) — so the fault-current range above is not a
settled number.

## What stays open

- The **BMS cutoff**, which must sit at or above 2.8 V/cell and is now
  load-bearing; how much usable capacity that gives up is unknown without a
  filed discharge curve.
- The **`2012h` overload factor**, without which the `2014h` cap is
  cosmetic; it needs the driver's actual overload behaviour understood
  first, specifically whether it applies to the configured rating or the
  hardware's.
- **How the four small branches are fused** — none needs more than 15.2 A,
  but no fuse family with adequate breaking capacity goes below 30 A, and
  whether a tested series/cascade rating behind the main lets them use
  lower-AIC parts, or they are fused on their converters' output side
  instead, is undecided.
