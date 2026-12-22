"""Measure every vendor part's real envelope, so the model can be held to it.

chassis/parts/vendor/ holds supplier geometry; build-layout.py models each of
those parts as a plain box or cylinder. Nothing compared the two until
2026-09-18.

This is the FreeCAD half: it opens each file and writes the measured envelope
to out/vendor-envelopes.json. The other half - a check that holds the model's
boxes to those envelopes without CAD - is NOT written. This docstring and
paths.py both named a checks/check-vendor-envelopes.py until 2026-09-18; the
comparison exists, but a person did it, and it is in parts/vendor/README.md.

    "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" chassis/build/measure-vendor.py

Three traps this has already fallen into. All three produced a plausible wrong
number rather than an error, so they are worth knowing if the output ever
looks odd:

  - Shape.BoundBox is NOT tight on curved surfaces. It is built from the
    control hull, so it over-reports a round part. The hub motor read
    179.68 mm across a tyre that is exactly 173.00, and the 32140 cell read
    34.64 across a true 32.00. optimalBoundingBox() is the real measurement
    and BoundBox is only the fallback; the JSON records which was used.
  - An App::Part CONTAINS its children, so summing every object in the
    document counts the same solid two or three times. lidar-rplidar-a1.FCStd
    read 429 cm3 that way against a true 143. Only root objects are measured.
  - An App::Plane or App::Line carries an unbounded BoundBox, and uniting one
    into the total makes every dimension 2e98. They are skipped.
"""

import datetime
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

import FreeCAD
import Part

INFINITE = 1e6          # mm; a datum's box is ~1e98, a real part is < 1e3


def _usable(shape):
    """The tight box of a shape with real extent, or None.

    Returns (box, tight) - tight is False when optimalBoundingBox could not
    run and the loose control-hull box had to do, which over-reports curves.
    """
    if shape is None or shape.isNull() or not shape.Faces:
        return None
    box = shape.BoundBox
    if not box.isValid():
        return None
    if max(box.XLength, box.YLength, box.ZLength) > INFINITE:
        return None
    try:
        return shape.optimalBoundingBox(), True
    except Exception:
        return box, False


def _roots(doc):
    """Objects nothing else contains. Children are already inside their parent."""
    contained = set()
    for obj in doc.Objects:
        for child in getattr(obj, "Group", []) or []:
            contained.add(child.Name)
    return [o for o in doc.Objects if o.Name not in contained]


def measure_fcstd(path):
    doc = FreeCAD.openDocument(path)
    try:
        box, volume, bodies, tight = None, 0.0, 0, True
        for obj in _roots(doc):
            shape = getattr(obj, "Shape", None)
            found = _usable(shape)
            if found is None:
                continue
            bodies += 1
            volume += shape.Volume
            tight = tight and found[1]
            box = found[0] if box is None else box.united(found[0])
        return box, volume, bodies, tight
    finally:
        FreeCAD.closeDocument(doc.Name)


def measure_step(path):
    shape = Part.read(path)
    found = _usable(shape)
    if found is None:
        return None, shape.Volume, 0, True
    return found[0], shape.Volume, len(shape.Solids) or 1, found[1]


def main():
    out = {}
    for path in sorted(glob.glob(os.path.join(paths.VENDOR, "*"))):
        name = os.path.basename(path)
        if name.lower().endswith(".md"):
            continue
        try:
            if name.lower().endswith(".fcstd"):
                box, volume, bodies, tight = measure_fcstd(path)
            else:
                box, volume, bodies, tight = measure_step(path)
        except Exception as exc:
            print("  %-26s FAILED: %s" % (name, exc))
            continue
        if box is None:
            print("  %-26s no solid geometry" % name)
            continue
        out[name] = {
            "mm": [round(box.XLength, 2), round(box.YLength, 2),
                   round(box.ZLength, 2)],
            "cm3": round(volume / 1000.0, 2),
            "bodies": bodies,
            "tight": tight,
        }
        print("  %-26s %7.2f x %7.2f x %7.2f mm   %8.1f cm3   %2d %s"
              % (name, box.XLength, box.YLength, box.ZLength,
                 volume / 1000.0, bodies, "" if tight else "LOOSE"))

    if not os.path.isdir(paths.OUT):
        os.makedirs(paths.OUT)
    with open(paths.VENDOR_ENVELOPES, "w") as handle:
        json.dump({"_source": "measure-vendor.py",
                   "_built": datetime.date.today().isoformat(),
                   "parts": out}, handle, indent=1, sort_keys=True)
        handle.write("\n")
    print("")
    print("wrote %s, %d parts"
          % (os.path.basename(paths.VENDOR_ENVELOPES), len(out)))


# Called unconditionally: freecadcmd does not set __name__ to "__main__", which
# is why build-layout.py and build-spine.py also run at module level.
main()
