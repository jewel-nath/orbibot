"""Every fuse here must interrupt 1197 A. Which families actually can?

Run:  python chassis/studies/fuse-families.py     (plain python - no FreeCAD)

deck-bonding.py computes the dead-short current and branch-protection.py calls
it the one requirement that is fully determined. On 2026-09-21 it doubled, to
859-1197 A, when an assumed cell resistance was replaced by a listed one. That
made it worth asking a question nobody had: which fuse families can actually
break that, and do they fit?

WHAT THIS FOUND, BEFORE ANY OF THE DETAIL: branch-protection.py models a
four-way BLADE fuse block, and a standard ATO/ATC blade fuse interrupts
1000 A. The requirement is 1197. The part the study has been costing space for
cannot do the job, and no arrangement of it can.

EVERY FIGURE BELOW IS FROM A WEB LISTING OR A SEARCH RESULT, NOT A FILED
DATASHEET. Littelfuse's own asset server refuses an automated fetch, so no
datasheet could be read directly. components.md already records what a listing
is worth here: ZLTECH's overstated its motor's torque by a third against the
drawing. These are the right order and almost certainly the right numbers -
they are standard family properties, not one part's - but NOTHING here is
filed evidence and nothing is selected.

CLAUDE.md: no purchasing, no supplier contact. This names families, not parts
to buy.
"""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths


def _study(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), paths.study(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


db = _study("deck-bonding")
bprot = _study("branch-protection")

# The pack's full-charge voltage is what a fault is broken AT, so a family's
# AIC has to be read at a voltage at least this high. A fuse quoted at 14 V
# does not carry that figure to 32.
BUS_V = db.pb.V_FULL

# (family, AIC amps, AIC quoted at V, amp range lo, hi, L, W, H mm, source)
# H is the holder or block where one is needed, because that is what occupies
# the tray - a bare fuse without its holder is not a thing you can mount.
FAMILIES = [
    ("ATO/ATC blade", 1000.0, 32.0, 1.0, 40.0, 19.1, 5.1, 18.5,
     "LISTING - the family branch-protection.py models"),
    ("MAXI blade", 1000.0, 32.0, 20.0, 120.0, 29.2, 8.5, 34.3,
     "LISTING - Littelfuse 899 MAXI+ quoted 1000 A at 32 V"),
    ("MIDI / AMI bolt-down", 2000.0, 32.0, 30.0, 200.0, 51.7, 27.5, 25.0,
     "LISTING - holder 51.7 x 27.5 x 25, M5 on 30 mm centres"),
    ("MRBF terminal", 5000.0, 32.0, 30.0, 300.0, 25.4, 25.4, 12.7,
     "LISTING - block is about 1 x 1 x 1/2 in, sits ON the battery post"),
    ("ANL", 6000.0, 32.0, 35.0, 750.0, 82.0, 30.0, 30.0,
     "LISTING - AIC from Blue Sea; L/W/H are typical, not one part"),
    ("Class T", 20000.0, 125.0, 110.0, 400.0, 100.0, 45.0, 45.0,
     "LISTING - ABYC E-13 names this one for lithium installations"),
]


def required_aic():
    """The worst dead short deck-bonding.py computes."""
    return max(db.fault_amps())


def branches():
    """(name, amps) for every branch, from branch-protection.py itself."""
    out = [(n, bprot.amps(w)) for n, w, _why in bprot.branches()]
    # The main sits on the pack post, upstream of every branch: the whole bus.
    out.append(("the pack main", bprot.bus_peak_amps()))
    return out


def blade_verdict(need, blade):
    """The blade family's shortfall. Only called when it IS short."""
    print("  !! THE PART THIS REPO HAS BEEN COSTING SPACE FOR CANNOT DO IT.")
    print("     branch-protection.py models a four-way BLADE fuse block and")
    print("     four inline BLADE holders. An ATO/ATC blade interrupts")
    print("     %.0f A and the requirement is %.0f - short by %.0f A, or"
          % (blade[1], need, need - blade[1]))
    print("     %.0f %%. No arrangement of them fixes that: paralleling fuses"
          % (100.0 * (need - blade[1]) / blade[1]))
    print("     does not add breaking capacity, it splits the current AFTER")
    print("     the arc has to be quenched in each one.")
    was = db.pb.V_FULL / ((db.pb.PACK_S * 4.0 + db.LOOP_MOHM) / 1000.0)
    print("     It was never wrong to model a blade block. Until 2026-09-21")
    print("     the worst case read %.0f A on an ASSUMED cell resistance,"
          % was)
    print("     and %.0f A cleared that. The listing moved the requirement"
          % blade[1])
    print("     past the part, which is what a replaced assumption does.")


def main():
    need = required_aic()
    print("")
    print("=" * 72)
    print("  WHICH FUSE FAMILIES CAN BREAK %.0f A?" % need)
    print("=" * 72)
    print("  the requirement is deck-bonding.py's dead short at the pack's")
    print("  %.1f V full charge. It is a BREAKING CAPACITY, not a rating:"
          % BUS_V)
    print("  what the fuse must clear without arcing over, and the one fuse")
    print("  property there is no second chance at.")
    print("")
    print("  !! EVERY FIGURE BELOW IS A WEB LISTING, NOT A FILED DATASHEET.")
    print("     Littelfuse's asset server refuses an automated fetch. These")
    print("     are standard family properties rather than one part's, so")
    print("     they are almost certainly right - but they are not evidence")
    print("     by this repo's own standard, and nothing here is selected.")

    print("")
    print("-" * 72)
    print("  THE FAMILIES")
    print("-" * 72)
    print("  %-22s %9s %9s %14s %14s"
          % ("family", "AIC", "quoted at", "amp range", "holder mm"))
    for (name, aic, at_v, lo, hi, l, w, h, _src) in FAMILIES:
        ok = "OK" if aic >= need else "FAILS"
        if at_v < BUS_V:
            ok = "AIC quoted below our bus"
        print("  %-22s %7.0f A %7.0f V %5.0f to %-4.0f A %4.0f x %.0f x %-3.0f %s"
              % (name, aic, at_v, lo, hi, l, w, h, ok))

    blade = FAMILIES[0]
    print("")
    if blade[1] >= need:
        print("  THE BLADE FAMILY CLEARS IT, at %.0f A against %.0f. That was"
              % (blade[1], need))
        print("  NOT true on 2026-09-21, when this study was written against")
        print("  a %.0f A requirement - so if you are reading this, the fault"
              % 1197.0)
        print("  current has come DOWN, and the likeliest reason is that the")
        print("  cell's DC resistance was finally measured and beat the AC")
        print("  1 kHz figure the listing quotes. branch-protection.py's")
        print("  modelled blade block is a usable part again.")
    else:
        blade_verdict(need, blade)

    # everything below runs either way: whether a family COVERS a branch is a
    # separate question from whether the blade can break the fault.

    print("")
    print("-" * 72)
    # The heading states no finding, because the finding depends on `need`:
    # at 1197 A nothing covers a branch, at 503 the blade family covers them
    # all. The orphan block below says which case this run is.
    print("  WHICH FAMILY COVERS WHICH BRANCH")
    print("-" * 72)
    print("  %-34s %8s   %s" % ("branch", "amps", "families that cover it"))
    passing = [f for f in FAMILIES if f[1] >= need and f[2] >= BUS_V]
    orphans = []
    for name, amps in branches():
        cover = [f[0] for f in passing if f[3] <= max(amps, 1.0) <= f[4]]
        if not cover:
            orphans.append((name, amps))
        print("  %-34s %6.1f A   %s"
              % (name, amps, ", ".join(cover) if cover else "NONE"))
    print("")
    if orphans:
        print("  !! %d OF THEM HAVE NO FAMILY AT ALL." % len(orphans))
        print("     Every family with the breaking capacity starts at %.0f A,"
              % min(f[3] for f in passing))
        print("     because they are all battery-main fuses. The branches")
        print("     that need %.1f to %.1f A are served only by the blade"
              % (min(a for _n, a in orphans), max(a for _n, a in orphans)))
        print("     family, which is the one that cannot break the fault.")
        print("     THAT IS THE REAL SHAPE OF THIS PROBLEM. It is not")
        print("     'choose a bigger fuse' - it is that a small fuse with the")
        print("     whole pack behind it is a hard part to buy.")

    print("")
    print("-" * 72)
    print("  WHAT THAT POINTS AT, WITHOUT DECIDING IT")
    print("-" * 72)
    mrbf = [f for f in FAMILIES if f[0].startswith("MRBF")][0]
    print("  ONE MAIN FUSE AT THE POST, AND THE REST FED BEHIND IT.")
    print("  deck-bonding.py already concluded the pack fuse must sit AT the")
    print("  pack, because a short from the pack's own positive terminal to")
    print("  the deck bypasses anything downstream. The MRBF family is built")
    print("  for exactly that: %.0f A at %.0f V, %.0f to %.0f A, in a block"
          % (mrbf[1], mrbf[2], mrbf[3], mrbf[4]))
    print("  about %.0f x %.0f x %.0f mm that mounts ON the terminal."
          % (mrbf[5], mrbf[6], mrbf[7]))
    print("  !! AND IT COSTS THE TRAY NOTHING. branch-protection.py's whole")
    print("     packing problem is whether four more fuses fit the depth")
    print("     the power block's corner has. A fuse on the battery post")
    print("     is not in the power block at all.")
    print("")
    print("  WHAT IS NOT ESTABLISHED, and it is the crux: whether a main")
    print("  fuse lets the small branch fuses be lower-AIC parts. In mains")
    print("  practice that is a SERIES or CASCADE rating and it is only valid")
    print("  for COMBINATIONS THE MAKER HAS TESTED - it is not a thing you")
    print("  may reason your way into. Nothing here tests it and no")
    print("  combination is filed. The alternative needs no such argument:")
    print("  fuse the small rails on the OUTPUT side of their converters,")
    print("  where the available fault current is whatever the converter can")
    print("  pass and not what the pack can. That changes what the branches")
    print("  ARE, so branch-protection.py's four would have to be re-drawn.")

    print("")
    print("-" * 72)
    print("  WHAT THIS DOES NOT DO")
    print("-" * 72)
    print("  it selects nothing, buys nothing and contacts nobody. No part")
    print("  number appears here, only families.")
    print("  Every AIC, amp range and dimension is from a WEB LISTING. None")
    print("  was read off a manufacturer datasheet, because the one asset")
    print("  server tried refuses automated fetches. Treat the whole table as")
    print("  provisional and re-check any family before it is chosen.")
    print("  The %.0f A it is all measured against is itself computed from a"
          % need)
    print("  LISTED cell resistance and an ASSUMED 10 mohm of busbar, cable")
    print("  and contact - see deck-bonding.md. A real loop resistance would")
    print("  move it.")
    print("  Dimensions are the holder or block, not the installed envelope:")
    print("  no cable bend radius, no terminal access, no cover swing.")
    print("  Selectivity is not computed anywhere here. Whether a main fuse")
    print("  and a branch fuse discriminate is a time-current question and")
    print("  branch-protection.py still owns it.")
    print("=" * 72)


if __name__ == "__main__":
    main()
