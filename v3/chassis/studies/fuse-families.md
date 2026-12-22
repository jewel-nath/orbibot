# Every fuse here must interrupt 1197 A. Which families can?

`python chassis/studies/fuse-families.py`

[deck-bonding.md](deck-bonding.md) computes the dead short at **859–1197 A**
and [branch-protection.md](branch-protection.md) calls it the one requirement
that is fully determined. That makes a question worth asking: **which fuse
families can actually break it?**

## The part this repo has been costing space for cannot do it

`branch-protection.py` models a four-way **blade** fuse block and four inline
**blade** holders. A standard ATO/ATC blade fuse interrupts **1000 A**.

**The requirement is 1197 A — short by 197 A, or 20 %.**

And no arrangement of them fixes it: **paralleling fuses does not add breaking
capacity**, it splits the current after the arc has to be quenched in each one.

⚠️ This is not a modelling error — the blade block was sized to a lower
fault-current figure; it is the cell-resistance assumption behind that figure,
not the part, that has since changed.

## The families

| family | AIC | quoted at | amp range | holder mm | |
|---|---:|---:|---|---|---|
| ATO/ATC blade | 1000 A | 32 V | 1–40 A | 19 × 5 × 18 | fails |
| MAXI blade | 1000 A | 32 V | 20–120 A | 29 × 8 × 34 | fails |
| MIDI / AMI bolt-down | **2000 A** | 32 V | 30–200 A | 52 × 28 × 25 | ok |
| MRBF terminal | **5000 A** | 32 V | 30–300 A | **25 × 25 × 13** | ok |
| ANL | **6000 A** | 32 V | 35–750 A | 82 × 30 × 30 | ok |
| Class T | **20000 A** | 125 V | 110–400 A | 100 × 45 × 45 | ok |

⚠️ **Every figure here is from a web listing, not a filed datasheet.**
Littelfuse's own asset server refuses an automated fetch, so no datasheet was
read directly. These are standard *family* properties rather than one part's,
so they are almost certainly the right numbers — but they are **not evidence**
by this repo's own standard. `components.md` already records what a listing is
worth here: ZLTECH's overstated its motor's torque by a third against the
drawing.

## And the ones that can break it do not go low enough

| branch | amps | families that cover it |
|---|---:|---|
| drive, 2 × motor via the driver | 15.2 A | **none** |
| DC-DC 24 → 19 V rail | 3.6 A | **none** |
| DC-DC 24 → 5 V rail | 0.8 A | **none** |
| driver logic and fans | 0.5 A | **none** |
| the pack main, the whole bus | **36.0 A** | MIDI/AMI, MRBF, ANL |

The pack main sits on the battery post, upstream of every branch, so it
carries the whole bus at the driver cap: the drive branch and the hotel
together.

**Four of the five have no family at all.** Every family with the breaking
capacity starts at **30 A**, because they are all *battery-main* fuses. The
branches needing 0.5 to 15.2 A are served only by the blade family — the one
that cannot break the fault.

**That is the real shape of this problem.** It is not "choose a bigger fuse".
It is that **a small fuse with a whole pack behind it is a hard part to buy.**

## What that points at, without deciding it

**One main fuse at the post, and the rest fed behind it.** deck-bonding already
concluded the pack fuse must sit *at* the pack, because a short from the pack's
own positive terminal to the deck bypasses anything downstream. The **MRBF**
family is built for exactly that — 5000 A at 32 V, 30–300 A, in a block about
**25 × 25 × 13 mm that mounts on the terminal**.

**And it costs the tray nothing.** branch-protection's whole packing problem
is whether four more fuses fit the depth the power block's corner has.
**A fuse on the battery post is not in the power block at all.**

🔴 **What is not established, and it is the crux:** whether a main fuse lets the
small branch fuses be lower-AIC parts. In mains practice that is a **series**
or **cascade** rating, and it is valid only for **combinations the maker has
tested** — it is not something you may reason your way into. Nothing here tests
it and no combination is filed.

The alternative needs no such argument: **fuse the small rails on the output
side of their converters**, where the available fault current is whatever the
converter can pass rather than what the pack can. ⚠️ That changes what the
branches *are*, so branch-protection's four would have to be re-drawn.

## What this does not do

- **Selects nothing, buys nothing, contacts nobody.** No part number appears
  here, only families.
- Every AIC, amp range and dimension is from a **web listing**. Treat the whole
  table as provisional and re-check any family before it is chosen.
- The **1197 A** it is all measured against is itself computed from a *listed*
  cell resistance and an **assumed 10 mΩ** of busbar, cable and contact — see
  [deck-bonding.md](deck-bonding.md). A real loop resistance would move it.
- Dimensions are the **holder or block**, not the installed envelope: no cable
  bend radius, no terminal access, no cover swing.
- **Selectivity is not computed here.** Whether a main fuse and a branch fuse
  discriminate is a time-current question, and
  [branch-protection.md](branch-protection.md) still owns it.
