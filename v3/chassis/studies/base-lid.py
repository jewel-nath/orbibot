"""What a base lid has to clear, and what it weighs.

ADR-0002 names the exterior as a "flat lid and removable base panels", and
design-plan.md's brief says "simple split base panels and flat lid". The panels
were built on 2026-09-18. The LID was not modelled until 2026-09-22 and nothing
said so: the skirt was a 112 mm wall around an open box, closed only by Deck2,
a 200 x 200 waist plate in the middle of a 540 x 500 outline.

It mattered beyond appearance. power-block.md said 92 W of heat "lands inside
the closed skirt" - a skirt that was not closed. deck1-packing.py measured every
item against the skirt's 250 mm top as though something were there. The battery,
the mini PC, the power block and the driver sat in an open tray under a robot
whose head is at 1200.

THE PLATE IS BUILT NOW - eight BaseLid_* solids in build-layout-v3.py, proud on the
skirt rim, with the strip beside Deck2 fused to F. This study is what sized it
and it is kept as the arithmetic behind that part, not as a report that the
base is open. It decides nothing about the SEAT: ADR-0009 chose a top
flange on the skirt, and the build draws it.

WHAT THIS SETTLES AND WHAT IT DOES NOT. It settles what a lid has to clear,
which side of the skirt line it has to sit on, whether it fits the bed, whether
the obvious split closes the top - it does not - and what it weighs in each of the two materials this
project has already chosen between once. It does NOT design it: the build
draws its fixings and keys, and nothing here seals, vents or hinges it, or
decides printed against sheet. It reads the items from deck1-packing.py rather than retyping
them, because the last three days of this project were spent finding figures
that had been typed twice.

Standalone: imports no CAD. Reads deck1-packing.py for what is on the deck and
params.py for the outline.
"""

import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import decisions as D
import paths
import params as P
import part_mass

BED = part_mass.BED

LID_T = P.LID_T                 # a solid printed plate
# The driver standing on its narrow side: its body and the terminals past it.
DRIVER_NEEDS = P.DRV_H + P.DRV_CONN
SHEET_T = P.DECK_T              # or deck 1's 6061-T6 sheet, the same gauge
AL6061 = part_mass.AL6061       # g/cm3
REACH = 5.0                     # an item this close to the skirt top is at it

# Openings build-layout-v3.py makes with makeCylinder, not makeBox. deck1-packing
# stores every item as a box, so a bounding box is all this study can read and
# a round opening would be over-cut by the four corners. The RADIUS is not
# duplicated here - it is the item's own half-width; only the SHAPE is.
ROUND = ("LiDAR pedestal",)


def load_deck():
    """deck1-packing.py's items, so this study cannot hold a different deck."""
    spec = importlib.util.spec_from_file_location(
        "deck1_packing", paths.study("deck1-packing.py"))
    d1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d1)
    return d1.KEEP + d1.MOVED + d1.FIXED


def above_deck():
    """What params places ABOVE deck 1 that can still cross the lid plane.

    deck1-packing.py is this study's whole view of the world and it lists
    deck 1 ONLY. That is why Deck2 went unseen until 2026-09-22 and the LiDAR
    BODY until later the same day: a part does not have to stand on deck 1 to
    stand in the lid. Anything added to the model above deck 1 has to
    be added here as well. checks/audit-lid-band.py is what checks it: it
    opens the BUILT document and reports every object whose box crosses the
    lid band, which is the only way to find what a list of deck 1 cannot say.
    It needs FreeCAD, so it is not one of the five guards and this study
    cannot call it - run it by hand when anything above deck 1 moves.

    (name, half-width, z0, z1). The LiDAR's reach is its pod's, from its
    spin axis, and since ADR-0024 it and its adapter stand on the lid's top,
    with the pedestal's flange under it.
    """
    return [("LiDAR adapter", max(-P.LIDAR_ADAPTER_X[0],
                                  P.LIDAR_ADAPTER_EARS[1]),
             P.LID_Z1, P.LID_Z1 + P.LIDAR_ADAPTER_T),
            ("LiDAR A1M8 body", -P.LIDAR_POD_X, P.LIDAR_Z0, P.LIDAR_Z1)]


def radii():
    """The outline's corner radii as the report names them: one R where the
    front and rear agree, both where they do not."""
    if P.CORNER_RF == P.CORNER_RR:
        return "R%.0f" % P.CORNER_RF
    return "R%.0f front, R%.0f rear" % (P.CORNER_RF, P.CORNER_RR)


def fits(w, l):
    """Does a w x l plate lie flat on the bed at some yaw? Returns the spare."""
    best = None
    for k in range(181):
        a = math.radians(k * 0.5)
        c, s = abs(math.cos(a)), abs(math.sin(a))
        bw, bl = w * c + l * s, w * s + l * c
        if bw <= BED[0] and bl <= BED[1]:
            spare = min(BED[0] - bw, BED[1] - bl)
            if best is None or spare > best[0]:
                best = (spare, k * 0.5)
    return best


def main():
    out = []
    p = out.append

    top = P.SKIRT_Z1
    d2 = _deck2_box()
    d2w, d2l, d2t = d2[1] - d2[0], d2[3] - d2[2], d2[4]
    inner = P.outline_area(P.SKIRT_T)

    p("WHAT IS OPEN")
    p("-" * 74)
    p("  the base outline at Z %.0f is %.0f x %.0f, %s: %.0f cm2 inside the"
      % (top, P.BASE_XF - P.BASE_XR, 2 * P.BASE_Y, radii(), inner / 100.0))
    p("  skirt wall. Deck2 is a %.0f x %.0f waist plate and covers %.0f cm2."
      % (d2w, d2l, d2w * d2l / 100.0))
    p("  -> %.0f cm2, %.0f%% of the compartment, is open to the sky."
      % ((inner - d2w * d2l) / 100.0,
         100.0 * (inner - d2w * d2l) / inner))
    p("  Deck2's size is params.py's DECK2_XY; it is a WAIST TIE between")
    p("  the column and the skirt, not a cover, and print-plan.py says so.")
    p("")

    p("WHAT REACHES THE LID PLANE")
    p("-" * 74)
    p("  anything whose top is within %.0f mm of Z %.0f has to be gone round,"
      % (REACH, top))
    p("  stood on, or let through:")
    p("")
    p("  %-24s %-22s %8s   %s"
      % ("item", "X / Y it occupies", "top Z", "what the lid does"))
    items = sorted(load_deck(), key=lambda i: -i.z1)
    through = []
    for i in items:
        if i.z1 < top - REACH:
            continue
        gap = top - i.z1
        if gap < -1e-6:
            what = "LET IT THROUGH - a hole"
            through.append(i)
        elif gap < 1e-6:
            # it stops at the lid's underside: the lid, or Deck2, stands on it
            what = "stops under it"
        elif gap < LID_T:
            what = "FOULS an inset lid by %.1f mm" % (LID_T - gap)
        else:
            what = "clears by %.1f mm" % gap
        p("  %-24s %-22s %8.0f   %s"
          % (i.name, "%.0f..%.0f / %.0f..%.0f" % (i.x0, i.x1, i.y0, i.y1),
             i.z1, what))
    rest = max(i.z1 for i in items if i.z1 < top - REACH)
    p("  everything else on deck 1 stops at Z %.0f or below." % rest)
    p("")

    tight = [i for i in items if 0.0 < top - i.z1 < LID_T]
    p("AND WHAT STANDS ON WHAT GOES THROUGH")
    p("-" * 74)
    band1 = top + LID_T
    p("  a hole big enough for the part that REACHES the lid is not big")
    p("  enough for whatever that part CARRIES. deck1-packing.py lists deck")
    p("  1 only, so anything above it is invisible here unless named in")
    p("  above_deck():")
    p("")
    clash = []
    for name, r, z0, z1 in above_deck():
        if z1 <= top or z0 >= band1:
            p("  %-24s Z %.0f..%.0f - clear of the lid band."
              % (name, z0, z1))
            continue
        near = sorted(through, key=lambda i: abs((i.x0 + i.x1) / 2.0 - P.LIDAR_X))
        host = near[0] if near else None
        hole = (host.x1 - host.x0) if host else 0.0
        p("  %-24s Z %.0f..%.0f, %.1f across" % (name, z0, z1, 2.0 * r))
        p("     stands on %s, whose hole is %.0f across"
          % (host.name if host else "nothing", hole))
        if 2.0 * r <= hole + 1e-9:
            p("     -> the hole already clears it.")
        else:
            clash.append((name, r, hole, host))
            p("     X the lid would be solid from r %.0f to r %.1f through"
              % (hole / 2.0, r))
            p("       its whole %.0f mm, and the body is there." % LID_T)
    if clash:
        p("")
        p("  two ways out, and this picks neither:")
        for name, r, hole, host in clash:
            extra = math.pi * (r * r - (hole / 2.0) ** 2)
            p("   a. open the hole to %.1f: %.0f cm2 more sky, and the lid"
              % (2.0 * r, extra / 100.0))
            p("      then stands clear of %s, so it cannot FIX it either."
              % (host.name if host else "it"))
            p("   b. lift the body to Z %.0f, clearing by %.0f mm: geometry,"
              % (band1, band1 - P.LIDAR_Z0))
            p("      so params.py and the CAD migration, not a study.")
    p("")

    p("ON TOP OF THE SKIRT, OR INSET INTO IT")
    p("-" * 74)
    p("  an INSET lid sits in the band Z %.0f..%.0f, taking the top %.0f mm of"
      % (top - LID_T, top, LID_T))
    p("  the compartment. It is the flush look ADR-0002 draws and it is what")
    p("  the skirt's own top edge wants.")
    if tight:
        p("  X it does not fit. %d item(s) are inside that band already:"
          % len(tight))
        for i in tight:
            p("       %-22s top Z %.0f, %.2f mm under the skirt line"
              % (i.name, i.z1, top - i.z1))
        p("     the driver is the binding one and it was already the binding")
        p("     one: deck1-packing.py reports it needs %.2f of the %.0f mm"
          % (DRIVER_NEEDS, top - P.SKIRT_Z0))
        p("     between the deck top and the skirt, leaving %.2f."
          % (top - P.SKIRT_Z0 - DRIVER_NEEDS))
    else:
        p("  -> nothing is in that band; an inset lid is geometrically free.")
    p("")
    p("  a PROUD lid sits at Z %.0f..%.0f, on the skirt's top edge, and clears"
      % (top, top + LID_T))
    p("  everything on deck 1. It shows a %.0f mm line all the way round that"
      % LID_T)
    p("  the flush one does not.")
    over = min(top + LID_T, top + d2t) - top
    p("  ! but Deck2 stands Z %.0f..%.0f over its own %.0f cm2, so a proud lid"
      % (top, top + d2t, d2w * d2l / 100.0))
    p("    wants %.0f mm that are already full. The lid is cut AROUND Deck2 -"
      % over)
    p("    which the mass below already assumes and the table above never")
    p("    said, because Deck2 is not a deck 1 item and load_deck() only")
    p("    reads deck 1.")
    if tight:
        p("  -> NOT DECIDED. The %.2f mm is what makes it a real choice rather"
          % (top - P.SKIRT_Z0 - DRIVER_NEEDS))
        p("     than a preference, and moving the driver would reopen it.")
    else:
        p("  -> PROUD is ADR-0009's choice, made while the driver stood in the")
        p("     inset band. With deck 1 at its own %.0f mm it stands %.2f mm"
          % (P.DECK_T, top - P.SKIRT_Z0 - DRIVER_NEEDS))
        p("     under the skirt line, so the flush lid is open again: the")
        p("     owner's to reopen, not this study's.")
    p("")

    p("WHAT THE LID SITS ON")
    p("-" * 74)
    ix0, ix1 = P.BASE_XR + P.SKIRT_T, P.BASE_XF - P.SKIRT_T
    iy0, iy1 = -(P.BASE_Y - P.SKIRT_T), P.BASE_Y - P.SKIRT_T
    p("  the skirt is a %.0f mm wall, so a lid laid on its top edge has a"
      % P.SKIRT_T)
    p("  %.0f mm land all the way round. params.py already refuses that at"
      % P.SKIRT_T)
    p("  the skirt's FOOT - \"a thin wall standing on a deck edge offers a")
    p("  land only as wide as itself - a line, not a joint\" - which is why")
    p("  every panel turns a %.0f mm inboard flange and is screwed down"
      % P.SKIRT_FLANGE)
    p("  through it.")
    p("")
    ring = inner - P.outline_area(P.SKIRT_T + P.SKIRT_SEAT)
    p("  the same answer at the TOP is a ring %.0f mm inboard:"
      % P.SKIRT_SEAT)
    p("    %.0f cm2, %.3f kg in %.0f mm PETG, and it lands in the band"
      % (ring / 100.0,
         ring * P.SKIRT_SEAT_T / 1000.0 * part_mass.PETG / 1000.0,
         P.SKIRT_SEAT_T))
    p("    Z %.0f..%.0f - the band an inset lid would itself take."
      % (top - P.SKIRT_SEAT_T, top))
    p("")
    near = []
    for i in items:
        if not (0.0 < top - i.z1 < P.SKIRT_SEAT_T + LID_T):
            continue
        near.append((min(i.x0 - ix0, ix1 - i.x1,
                         i.y0 - iy0, iy1 - i.y1), i.name))
    if not near:
        p("  -> nothing on deck 1 reaches that band, so the flange is free.")
    else:
        near.sort()
        p("  what is already in that band, and how far it is from the wall:")
        for gap, name in near:
            p("    %-24s %6.1f mm -> a %.0f mm flange %s"
              % (name, gap, P.SKIRT_SEAT,
                 "CLEARS it by %.1f" % (gap - P.SKIRT_SEAT)
                 if gap > P.SKIRT_SEAT else
                 "FOULS it by %.1f" % (P.SKIRT_SEAT - gap)))
        p("  ! measured to the straight faces, not the corner arcs.")
    p("  -> ADR-0009 put this flange on the skirt, and the model draws it;")
    p("     each plate is bolted to it through sleeves (ADR-0020), and the")
    p("     plates are keyed to each other across their seams (ADR-0023).")
    p("")

    p("DOES IT FIT THE BED?")
    p("-" * 74)
    w, l = P.BASE_XF - P.BASE_XR, 2 * P.BASE_Y
    one = fits(w, l)
    p("  one piece is %.0f x %.0f: %s"
      % (w, l, "fits, %.0f mm spare at %.0f deg" % one if one
         else "DOES NOT FIT the %.0f x %.0f bed at any yaw" % BED[:2]))
    p("")
    p("  the skirt is already %d panels, cut on params.SKIRT_SEAMS: each"
      % len(P.SKIRT_PANELS))
    p("  corner and each flat face, every seam on a flat at or beside a")
    p("  tangent point. A lid cut on the SAME planes has its seams where the")
    p("  eye already expects them, and each panel keeps its own lid:")
    p("")
    p("  %-8s %-14s %-28s %s"
      % ("panel", "lid piece", "on the bed", "vs the skirt panel"))
    built = _built_boxes("BaseSkirt_")
    agree = 0
    pieces = []
    for i, tag in enumerate(P.SKIRT_PANELS):
        ext = _piece_extent(i)
        pieces.append(ext)
        pw, pl = ext[1] - ext[0], ext[3] - ext[2]
        r = fits(pw, pl)
        # The claim above is that a lid piece is its skirt panel seen from
        # above. That is checkable: a corner panel's own box differs from
        # this one by the spigot, SKIRT_LAP, on exactly one axis and nothing
        # on the other. A flat face's panel is a wall, so only its length
        # along the face compares, and that by the spigot. Asserting it and
        # checking it are not the same thing.
        bw, bl = built.get("BaseSkirt_%s" % tag, (0.0, 0.0))
        sides = P.panel_sides(i)
        if len(sides) > 2:
            k = 0 if sides[0][0][0] == "X" else 1
            ok = abs(abs((bw, bl)[k] - (pw, pl)[k]) - P.SKIRT_LAP) < 0.51
        else:
            d = sorted((abs(bw - pw), abs(bl - pl)))
            ok = abs(d[0]) < 0.51 and abs(d[1] - P.SKIRT_LAP) < 0.51
        agree += 1 if ok else 0
        p("  %-8s %-14s %-28s %s"
          % (tag, "%.0f x %.0f" % (pw, pl),
             "fits, %.0f mm spare at %.0f deg" % r if r else "DOES NOT FIT",
             ("%.0f x %.0f, + the %.0f mm spigot" if len(P.panel_sides(i)) < 3
              else "%.0f x %.0f, its length + the %.0f mm spigot")
             % (bw, bl, P.SKIRT_LAP)
             if ok else "%.0f x %.0f - DOES NOT MATCH" % (bw, bl)))
    p("  -> the lid's pieces and the skirt's panels agree on %d of %d."
      % (agree, len(P.SKIRT_PANELS)))
    # What goes on the bed is the plate as built: ADR-0023's tabs reach past
    # their plates' seams, and F carries the strip beside Deck2, so those
    # are larger than the cut above.
    plates = _built_boxes("BaseLid_")
    p("")
    p("  as built, which is what goes on the bed:")
    misfit = 0
    for tag in P.SKIRT_PANELS:
        bw, bl = plates["BaseLid_%s" % tag]
        r = fits(bw, bl)
        misfit += r is None
        p(("  %-8s %-14s %-28s %s"
           % (tag, "%.0f x %.0f" % (bw, bl),
              "fits, %.0f mm spare at %.0f deg" % r if r else "DOES NOT FIT",
              "with its key tabs" if tag in D.LID_KEY_TABS
              else "with the strip beside Deck2" if tag == "F"
              else "")).rstrip())
    p("  -> %s of the %d plates %s the bed."
      % ("all" if not misfit else "%d" % (len(P.SKIRT_PANELS) - misfit),
         len(P.SKIRT_PANELS), "fit" if not misfit else "fit; the rest MISS"))
    p("")

    p("AND DO THE %d PIECES MEET EACH OTHER?" % len(P.SKIRT_PANELS))
    p("-" * 74)
    p("  the table above holds each piece against the BED and against its own")
    p("  skirt panel. Neither check can see two pieces at once. Each piece is")
    p("  two or three half-spaces, and they cut a RING - the skirt is a wall")
    p("  with no middle, so the pieces tile it exactly. A lid is a plate.")
    p("")
    gap = _uncovered(pieces)
    left = _uncovered(pieces + [d2])
    if gap[0] <= 0.0:
        p("  -> the pieces cover the outline between them: nothing open.")
    else:
        p("  %-28s %7.0f cm2  X %.0f..%.0f / Y %.0f..%.0f"
          % ("open between the pieces", gap[0] / 100.0,
             gap[1], gap[2], gap[3], gap[4]))
        p("  %-28s %7.0f cm2  (a %.0f x %.0f tie plate)"
          % ("Deck2 lies under", (gap[0] - left[0]) / 100.0, d2w, d2l))
        if left[0] <= 0.0:
            p("  -> Deck2 covers all of it - but it is a TIE, not a cover, and")
            p("     print-plan.py says so. The lid still does not close.")
        else:
            p("  X %-26s %7.0f cm2  X %.0f..%.0f / Y %.0f..%.0f"
              % ("STILL OPEN", left[0] / 100.0,
                 left[1], left[2], left[3], left[4]))
            # what stands under it is found, not typed, so a part moved
            # under the opening is named
            under = [(i.name, min(min(i.x1, left[2]) - max(i.x0, left[1]),
                                  min(i.y1, left[4]) - max(i.y0, left[3])))
                     for i in items
                     if i.x0 < left[2] and i.x1 > left[1]
                     and i.y0 < left[4] and i.y1 > left[3]]
            if under:
                p("     nothing spans it. Under its edge:")
                for name, depth in under:
                    p("       %-24s %.1f mm in" % (name, depth))
            else:
                p("     nothing spans it, and nothing on deck 1 stands under it.")
        p("  the seams are the SKIRT's cut. Carrying them onto a plate needs")
        p("  another piece, a piece extended past its seam, or a cut that is")
        p("  not the skirt's. Only the middle one is priced here.")
        p("")
        rect = (left[2] - left[1]) * (left[4] - left[3])
        if abs(rect - left[0]) > 1.0:
            p("  ! what is open is not ONE rectangle, so the table below")
            p("    would be pricing a bounding box rather than the region.")
        else:
            box = (left[1], left[2], left[3], left[4])
            p("  WHICH PIECE COULD TAKE IT. A piece may only take a region it")
            p("  TOUCHES, and the whole of this one's border is already a seam")
            p("  line or the Deck2 opening - so no NEW seam is drawn either")
            p("  way. What changes is the piece's size on the bed:")
            p("")
            p("  %-8s %-12s %-14s %s"
              % ("piece", "was", "would become", "on the bed"))
            for tag, ext in zip(P.SKIRT_PANELS, pieces):
                if not _adjacent(ext, box):
                    p("  %-8s %-12s %-14s does not touch it"
                      % (tag, "%.0f x %.0f"
                         % (ext[1] - ext[0], ext[3] - ext[2]), "-"))
                    continue
                nw = max(ext[1], box[1]) - min(ext[0], box[0])
                nl = max(ext[3], box[3]) - min(ext[2], box[2])
                r = fits(nw, nl)
                p("  %-8s %-12s %-14s %s"
                  % (tag, "%.0f x %.0f" % (ext[1] - ext[0], ext[3] - ext[2]),
                     "%.0f x %.0f" % (nw, nl),
                     "fits, %.0f mm spare at %.0f deg" % r if r
                     else "DOES NOT FIT"))
            p("  -> this study still picks none of them.")
    p("")

    p("WHAT IT WEIGHS")
    p("-" * 74)
    cuts = [(d2[0], d2[1], d2[2], d2[3])]
    cuts += [(i.x0, i.x1, i.y0, i.y1) for i in through]
    stray = [b for b in cuts
             for c in ((b[0], b[2]), (b[1], b[2]), (b[0], b[3]), (b[1], b[3]))
             if not _in_outline(*c)]
    lid_area = inner - _union_area(cuts)
    # A round opening cuts pi/4 of its box. Exact only where its box touches
    # no other, because the sweep above has already resolved the overlaps.
    corners, shared = 0.0, []
    for i in through:
        if i.name not in ROUND:
            continue
        box = (i.x0, i.x1, i.y0, i.y1)
        others = [b for b in cuts if b != box]
        if _union_area(others + [box]) < _union_area(others) + _union_area(
                [box]) - 1e-6:
            shared.append(i.name)
            continue
        d = i.x1 - i.x0
        corners += d * d * (1.0 - math.pi / 4.0)
    lid_area += corners
    vol = lid_area * LID_T / 1000.0
    petg = vol * part_mass.PETG / 1000.0
    sheet = lid_area * SHEET_T / 1000.0 * AL6061 / 1000.0
    p("  plan area to cover           %8.0f cm2  (less Deck2 and %d hole(s),"
      % (lid_area / 100.0, len(through)))
    p("                                          overlap counted once)")
    if corners:
        p("    of which %.0f cm2 is the corners a ROUND opening does not cut"
          % (corners / 100.0))
    for name in shared:
        p("  ! %s is round and overlaps another opening, so its" % name)
        p("    corners are left in the cut rather than guessed at.")
    if stray:
        p("  ! %d opening corner(s) fall outside the skirt's inner face, so"
          % len(stray))
        p("    the rectangle above is not the area actually cut.")
    p("  printed PETG, %.0f mm solid    %8.3f kg  (%.0f cm3)"
      % (LID_T, petg, vol))
    p("  %.0f mm 6061-T6 sheet           %8.3f kg" % (SHEET_T, sheet))
    lid_z = top + LID_T / 2
    p("  either way it sits at Z %.0f, %s the CG at %.0f, so it %s it."
      % (lid_z, "above" if lid_z > P.CG_MM else "BELOW", P.CG_MM,
         "raises" if lid_z > P.CG_MM else "LOWERS"))
    p("  %.3f kg is %.1f%% of the %.2f kg model."
      % (petg, 100.0 * petg / P.ROBOT_KG, P.ROBOT_KG))
    p("  ! neither figure includes a fastener, a boss, a seal or a stiffener,")
    p("    and a 3 mm PETG plate %.0f mm across is not stiff - deck 1 was"
      % max(w, l))
    p("    3 mm PETG once and became 6061 sheet for exactly that reason.")
    p("")

    p("WHAT THIS DOES NOT SETTLE")
    p("-" * 74)
    p("  - HEAT. power-block.md puts ~92 W inside this compartment and says")
    p("    the skirt is closed. It is not closed yet, and closing it is what")
    p("    makes that number a question. No vent, no fan and no computed rise")
    p("    exist, and this study does not invent one.")
    p("  - SEALING and ingress: not a requirement anyone has stated.")
    p("  - The mast shroud reaches Z %.0f, the lid's underside, with deck 2"
      % P.DECK2_Z0)
    p("    on it, so the lid is cut around deck 2. The LiDAR's pedestal stops")
    p("    there too, under BaseLid_F, whose adapter bolts down into its")
    p("    flange (ADR-0024). Nothing asks for the lid to stand on the shroud:")
    p("    its structural tie is to the skirt.")

    print("\n".join(out))


def _built_boxes(prefix):
    """Each built part's plan footprint whose name starts with `prefix`, from
    build-layout-v3.py's output.

    The lid's pieces are claimed to be the skirt's panels seen from above, and
    the built panels are what that claim is checked against; the built lid
    plates, keys and all, are what goes on the bed.
    """
    import io
    import json
    with io.open(paths.PRINT_GEOMETRY, encoding="utf-8") as f:
        parts = json.load(f)["parts"]
    out = {}
    for name, v in parts.items():
        if name.startswith(prefix):
            b = v["bbox"]
            out[name] = (b[0], b[1])
    return out


def _deck2_box():
    """Deck2's plan extent, read from the built model, not typed as 200.

    build-layout-v3.py centres it on the column, so its size is the whole of its
    position. The study named DECK2_XY in prose and typed the number four
    times; this is the parameter the convention asks for.
    """
    import io
    import json
    with io.open(paths.PRINT_GEOMETRY, encoding="utf-8") as f:
        b = json.load(f)["parts"]["Deck2"]["bbox"]
    # it fills the lid's opening: the printed fit round it is not a hole
    x, y = b[0] / 2.0 + D.PETG_FIT_MM, b[1] / 2.0 + D.PETG_FIT_MM
    return -x, x, -y, y, b[2]


def _uncovered(boxes):
    """The plan region none of `boxes` covers: (area, x0, x1, y0, y1).

    Every box is axis-aligned, so the distinct edge coordinates cut the plane
    into cells that are each wholly inside or wholly outside every box. One
    point per cell is then exact, not a sample.

    The sweep runs over the outline's bounding RECTANGLE, so a gap that
    reached a filleted corner would read slightly large - open, never closed.
    """
    xs = sorted({P.BASE_XR, P.BASE_XF}.union(
        v for b in boxes for v in b[:2] if P.BASE_XR < v < P.BASE_XF))
    ys = sorted({-P.BASE_Y, P.BASE_Y}.union(
        v for b in boxes for v in b[2:] if -P.BASE_Y < v < P.BASE_Y))
    area, lo, hi = 0.0, [None, None], [None, None]
    for xa, xb in zip(xs, xs[1:]):
        for ya, yb in zip(ys, ys[1:]):
            cx, cy = (xa + xb) / 2.0, (ya + yb) / 2.0
            if any(b[0] < cx < b[1] and b[2] < cy < b[3] for b in boxes):
                continue
            area += (xb - xa) * (yb - ya)
            lo = [xa if lo[0] is None else min(lo[0], xa),
                  ya if lo[1] is None else min(lo[1], ya)]
            hi = [xb if hi[0] is None else max(hi[0], xb),
                  yb if hi[1] is None else max(hi[1], yb)]
    return area, lo[0], hi[0], lo[1], hi[1]


def _in_outline(x, y):
    """Is a point inside the skirt's INNER face, fillets included?

    Used to check that every opening is clear of the corner arcs, because
    the area sums below treat an opening as a plain rectangle.
    """
    half = P.half_width(x, P.SKIRT_T)
    return half is not None and abs(y) <= half + 1e-9


def _union_area(boxes):
    """Area covered by AT LEAST ONE box, counting overlap ONCE.

    The same cell sweep _uncovered uses, and it exists for the same reason:
    the openings in this lid are not disjoint. The mast shroud sits wholly
    inside Deck2's footprint, so subtracting each opening's own area in turn
    would remove it twice. A solid
    modeller cuts the shared area once; arithmetic has to be told to.
    """
    xs = sorted({v for b in boxes for v in b[:2]})
    ys = sorted({v for b in boxes for v in b[2:4]})
    area = 0.0
    for xa, xb in zip(xs, xs[1:]):
        for ya, yb in zip(ys, ys[1:]):
            cx, cy = (xa + xb) / 2.0, (ya + yb) / 2.0
            if any(b[0] < cx < b[1] and b[2] < cy < b[3] for b in boxes):
                area += (xb - xa) * (yb - ya)
    return area


def _adjacent(box, other):
    """Do two axis-aligned boxes share a boundary of positive length?

    A piece can only take the leftover if it TOUCHES it. Attaching a region
    to a piece it does not reach makes one part in two places.
    """
    ox = min(box[1], other[1]) - max(box[0], other[0])
    oy = min(box[3], other[3]) - max(box[2], other[2])
    meet_x = abs(box[1] - other[0]) < 1e-9 or abs(box[0] - other[1]) < 1e-9
    meet_y = abs(box[3] - other[2]) < 1e-9 or abs(box[2] - other[3]) < 1e-9
    return (meet_x and oy > 0.0) or (meet_y and ox > 0.0)


def _half(seam, sign):
    """One side of a seam's cut plane, as an (axis, lo, hi) span.

    The same rule build-layout-v3.py cuts the skirt with: +1 is the side the walk
    goes TO, -1 the side it comes FROM. Written in plan rather than as a solid,
    because a lid is flat and a bounding box is all the bed question needs.
    """
    axis, at, walk = seam
    big = 10000.0
    return (axis, at, big) if sign * walk > 0 else (axis, -big, at)


def _piece_extent(i):
    """WHERE a lid piece cut on the skirt's own two seams lies: x0,x1,y0,y1.

    A panel runs from one seam station to the next, so the lid's pieces are
    the skirt's pieces seen from above - which is the point: one seam line
    serves the wall and the lid, and the eye sees one joint, not two.

    This returned the SIZE and threw the position away. A size fits a bed and
    matches a skirt panel; only a position can say whether the eight pieces
    meet each other, and they do not.
    """
    lo = {"X": P.BASE_XR, "Y": -P.BASE_Y}
    hi = {"X": P.BASE_XF, "Y": P.BASE_Y}
    for seam, sign in P.panel_sides(i):
        axis, a, b = _half(seam, sign)
        lo[axis] = max(lo[axis], a)
        hi[axis] = min(hi[axis], b)
    return lo["X"], hi["X"], lo["Y"], hi["Y"]


if __name__ == "__main__":
    main()
