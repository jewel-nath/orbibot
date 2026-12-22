"""A flat part's face as DXF entities, and the check that the file says so.

A laser cuts the outline, every cut-out and every hole of a sheet part, so the
face a part is cut from is walked edge by edge into lines, arcs and circles on
the cut layer (ADR-0016). A hole that is drilled rather than cut, or that
waits on a supplier, goes on a layer of its own, so a job run from the cut
layer cannot cut it. dxf.py writes them; check() reads the file back and
holds it to the face it came from.
"""
import math

import Part

from . import dxf


def top_face(shape):
    """The shape's highest face whose normal points up: what is cut."""
    flat = [f for f in shape.Faces
            if isinstance(f.Surface, Part.Plane)
            and f.normalAt(0, 0).z > 0.999]
    return max(flat, key=lambda f: f.CenterOfMass.z)


def bottom_face(shape):
    """The shape's lowest face whose normal points down: what is cut when
    the top face is countersunk, since a countersink does not open it."""
    flat = [f for f in shape.Faces
            if isinstance(f.Surface, Part.Plane)
            and f.normalAt(0, 0).z < -0.999]
    return min(flat, key=lambda f: f.CenterOfMass.z)


def _ccw(a0, am, a1):
    """Going counter-clockwise from a0, is am reached before a1?"""
    return (am - a0) % 360.0 < (a1 - a0) % 360.0


def _near(p, q, tol=1e-3):
    return math.hypot(p[0] - q[0], p[1] - q[1]) < tol


def entities(face, drawing, layer, circle_layer=None):
    """Every edge of a flat face onto `drawing`, in the face's own X and Y.

    A full circle goes on circle_layer(x, y, diameter) where that names a
    layer, and on `layer` where it returns None.
    """
    for e in face.Edges:
        c = e.Curve
        if isinstance(c, (Part.Line, Part.LineSegment)):
            p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
            drawing.line(layer, (p0.x, p0.y), (p1.x, p1.y))
        elif isinstance(c, Part.Circle):
            o, r = c.Center, c.Radius
            if e.isClosed():
                on = circle_layer and circle_layer(o.x, o.y, 2 * r)
                drawing.circle(on or layer, (o.x, o.y), r)
                continue
            p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
            pm = e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)
            ang = [math.degrees(math.atan2(p.y - o.y, p.x - o.x)) % 360.0
                   for p in (p0, pm, p1)]
            a0, am, a1 = ang
            if not _ccw(a0, am, a1):
                a0, a1 = a1, a0
            drawing.arc(layer, (o.x, o.y), r, a0, a1)
        else:
            raise ValueError("a flat part's edge is a %s" % type(c).__name__)


def _piece(e):
    """An outline entity as points from one end to the other; an arc at a
    point per half degree."""
    if e["type"] == "LINE":
        return [(e["10"], e["20"]), (e["11"], e["21"])]
    a0, a1 = e["50"], e["51"]
    sweep = (a1 - a0) % 360.0
    n = max(2, int(sweep * 2))
    return [(e["10"] + e["40"] * math.cos(math.radians(a0 + sweep * i / n)),
             e["20"] + e["40"] * math.sin(math.radians(a0 + sweep * i / n)))
            for i in range(n + 1)]


def _loops(pieces):
    """Chain the pieces end to end into closed loops of points, or fail if
    any is left open."""
    out, left = [], list(pieces)
    while left:
        loop = list(left.pop(0))
        while not (len(loop) > 2 and _near(loop[-1], loop[0])):
            for i, p in enumerate(left):
                if _near(p[0], loop[-1]) or _near(p[-1], loop[-1]):
                    loop += (p if _near(p[0], loop[-1]) else p[::-1])[1:]
                    del left[i]
                    break
            else:
                raise AssertionError("a loop is open at %.3f, %.3f"
                                     % loop[-1])
        out.append(loop)
    return out


def _area(points):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1)
                   in zip(points, points[1:]))) / 2.0


def check(path, face, holes, version, units, cut_layer, marks=()):
    """Read the file back and hold it to the face: the version and units
    decisions.py names, one closed outline enclosing the face's own area, a
    closed loop for each cut-out that is not a round hole, at that
    opening's area, and exactly the part's holes - centre, diameter and
    layer - and marks, circles that are not openings in the face, such as
    a countersink's diameter.

    holes and marks are (x, y, diameter, layer). Returns (outline pieces,
    cut-outs, [(diameter, layer, count)]).
    """
    header, ents = dxf.read(path)
    assert header.get("$ACADVER") == dxf.ACADVER[version], header
    assert header.get("$INSUNITS") == str(dxf.INSUNITS[units]), header
    outline = [e for e in ents if e.get("layer") == cut_layer
               and e["type"] in ("LINE", "ARC")]
    loops = sorted(_loops([_piece(e) for e in outline]), key=_area,
                   reverse=True)
    want_area = Part.Face(face.OuterWire).Area
    assert abs(_area(loops[0]) - want_area) < 1e-4 * want_area, (
        "the outline encloses %.1f mm2, the face %.1f" % (_area(loops[0]),
                                                           want_area))
    cutouts = sorted(Part.Face(w).Area for w in face.Wires
                     if not w.isSame(face.OuterWire)
                     and not (len(w.Edges) == 1
                              and isinstance(w.Edges[0].Curve, Part.Circle)))
    got = sorted(_area(lp) for lp in loops[1:])
    assert len(got) == len(cutouts) and all(
        abs(a - b) < 1e-3 * b for a, b in zip(got, cutouts)), (
        "cut-outs of %s mm2 in the file, %s in the face" % (got, cutouts))
    circles = [(e["10"], e["20"], 2 * e["40"], e["layer"]) for e in ents
               if e["type"] == "CIRCLE"]
    assert len(circles) == len(holes) + len(marks), (len(circles), len(holes),
                                                    len(marks))
    for x, y, d, layer in list(holes) + list(marks):
        found = [c for c in circles if _near(c[:2], (x, y))
                 and abs(c[2] - d) < 1e-6 and c[3] == layer]
        assert len(found) == 1, "hole %.1f at %.3f, %.3f on %s: %d in the " \
            "file" % (d, x, y, layer, len(found))
    assert len(face.Wires) == 1 + len(cutouts) + len(holes), (
        "the face has other openings")
    counts = {}
    for _x, _y, d, layer in circles:
        key = (round(d, 3), layer)
        counts[key] = counts.get(key, 0) + 1
    return len(outline), len(cutouts), sorted(
        ((d, layer, n) for (d, layer), n in counts.items()), reverse=True)
