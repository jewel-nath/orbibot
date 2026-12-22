"""A DXF R2000 writer and reader for v2's flat parts (ADR-0016).

Lines, arcs, circles and text, each on a named layer, in millimetres, one part
per file. FreeCAD's own exporter writes R14 with the layer named after the
object, and ADR-0016 set R2000 with the cut on layer CUT, so the file is
written here instead. Plain Python, no FreeCAD: the build turns a face into
entities (build/v2/flat.py) and this only writes them.

read() parses a file back into its entities, so a build can check what it
wrote against the model rather than trust the writer.

Not yet opened in a fabricator's software. A strict reader may still object to
something no check here can see, so a real file is proven with the service
before anything is cut from it.
"""


# decisions.py names the version and the units; the header states them as
# $ACADVER and an $INSUNITS code. The writer below has R2000's structure.
ACADVER = {"R2000": "AC1015"}
INSUNITS = {"mm": 4}


class Drawing:
    def __init__(self, version, units):
        assert version in ACADVER, "this writer writes %s" % sorted(ACADVER)
        self.version, self.units = version, units
        self.layers = [("0", 7)]
        self.entities = []          # (kind, layer, data)

    def layer(self, name, colour):
        """A layer and its ACI colour, e.g. ("CUT", 1) for red."""
        if name not in [n for n, _ in self.layers]:
            self.layers.append((name, colour))

    def line(self, layer, p0, p1):
        self.entities.append(("LINE", layer, (p0, p1)))

    def arc(self, layer, centre, r, a0, a1):
        """Counter-clockwise from a0 to a1, degrees, as DXF has it."""
        self.entities.append(("ARC", layer, (centre, r, a0, a1)))

    def circle(self, layer, centre, r):
        self.entities.append(("CIRCLE", layer, (centre, r)))

    def text(self, layer, p, height, s):
        self.entities.append(("TEXT", layer, (p, height, s)))

    def save(self, path):
        with open(path, "w", encoding="ascii", newline="\r\n") as f:
            f.write(_render(self))


def _num(v):
    return "%.6f" % v


def _render(d):
    handles = iter(range(0x20, 0x100000))
    h = lambda: "%X" % next(handles)
    out = []

    def g(code, value):
        out.append("%3d" % code)
        out.append(str(value))

    def table(name, records, extra=None):
        t = h()
        g(0, "TABLE"); g(2, name); g(5, t); g(330, 0)
        g(100, "AcDbSymbolTable"); g(70, len(records))
        if extra:
            g(100, extra)
        for rec in records:
            rec(t)
        g(0, "ENDTAB")

    model, paper = h(), h()
    body = []

    # ---- ENTITIES first, into a buffer, so every handle is known before
    # the header states the next free one.
    saved, out = out, body
    for kind, layer, data in d.entities:
        g(0, kind); g(5, h()); g(330, model)
        g(100, "AcDbEntity"); g(8, layer)
        if kind == "LINE":
            (x0, y0), (x1, y1) = data
            g(100, "AcDbLine")
            g(10, _num(x0)); g(20, _num(y0)); g(30, _num(0))
            g(11, _num(x1)); g(21, _num(y1)); g(31, _num(0))
        elif kind in ("CIRCLE", "ARC"):
            (cx, cy), r = data[0], data[1]
            g(100, "AcDbCircle")
            g(10, _num(cx)); g(20, _num(cy)); g(30, _num(0)); g(40, _num(r))
            if kind == "ARC":
                g(100, "AcDbArc"); g(50, _num(data[2])); g(51, _num(data[3]))
        elif kind == "TEXT":
            (x, y), height, s = data
            g(100, "AcDbText")
            g(10, _num(x)); g(20, _num(y)); g(30, _num(0))
            g(40, _num(height)); g(1, s)
            g(100, "AcDbText")
    out = saved

    blocks = []
    saved, out = out, blocks
    for name, owner, paper_space in (("*Model_Space", model, False),
                                     ("*Paper_Space", paper, True)):
        g(0, "BLOCK"); g(5, h()); g(330, owner); g(100, "AcDbEntity")
        if paper_space:
            g(67, 1)
        g(8, "0"); g(100, "AcDbBlockBegin"); g(2, name); g(70, 0)
        g(10, _num(0)); g(20, _num(0)); g(30, _num(0)); g(3, name); g(1, "")
        g(0, "ENDBLK"); g(5, h()); g(330, owner); g(100, "AcDbEntity")
        if paper_space:
            g(67, 1)
        g(8, "0"); g(100, "AcDbBlockEnd")
    out = saved

    tables = []
    saved, out = out, tables

    def vport(t):
        g(0, "VPORT"); g(5, h()); g(330, t)
        g(100, "AcDbSymbolTableRecord"); g(100, "AcDbViewportTableRecord")
        g(2, "*Active"); g(70, 0)
        for code, value in ((10, 0), (20, 0), (11, 1), (21, 1), (12, 0),
                            (22, 0), (13, 0), (23, 0), (14, 10), (24, 10),
                            (15, 10), (25, 10), (16, 0), (26, 0), (36, 1),
                            (17, 0), (27, 0), (37, 0), (40, 1000), (41, 1.5),
                            (42, 50), (43, 0), (44, 0), (50, 0), (51, 0)):
            g(code, _num(value))
        for code, value in ((71, 0), (72, 100), (73, 1), (74, 3), (75, 0),
                            (76, 0), (77, 0), (78, 0)):
            g(code, value)

    def ltype(name, text):
        def rec(t):
            g(0, "LTYPE"); g(5, h()); g(330, t)
            g(100, "AcDbSymbolTableRecord"); g(100, "AcDbLinetypeTableRecord")
            g(2, name); g(70, 0); g(3, text); g(72, 65); g(73, 0)
            g(40, _num(0))
        return rec

    def layer(name, colour):
        def rec(t):
            g(0, "LAYER"); g(5, h()); g(330, t)
            g(100, "AcDbSymbolTableRecord"); g(100, "AcDbLayerTableRecord")
            g(2, name); g(70, 0); g(62, colour); g(6, "Continuous")
        return rec

    def style(t):
        g(0, "STYLE"); g(5, h()); g(330, t)
        g(100, "AcDbSymbolTableRecord"); g(100, "AcDbTextStyleTableRecord")
        g(2, "Standard"); g(70, 0); g(40, _num(0)); g(41, _num(1))
        g(50, _num(0)); g(71, 0); g(42, _num(2.5)); g(3, "txt"); g(4, "")

    def appid(t):
        g(0, "APPID"); g(5, h()); g(330, t)
        g(100, "AcDbSymbolTableRecord"); g(100, "AcDbRegAppTableRecord")
        g(2, "ACAD"); g(70, 0)

    def dimstyle(t):
        g(0, "DIMSTYLE"); g(105, h()); g(330, t)
        g(100, "AcDbSymbolTableRecord"); g(100, "AcDbDimStyleTableRecord")
        g(2, "Standard"); g(70, 0)

    def block_record(name, handle):
        def rec(t):
            g(0, "BLOCK_RECORD"); g(5, handle); g(330, t)
            g(100, "AcDbSymbolTableRecord"); g(100, "AcDbBlockTableRecord")
            g(2, name)
        return rec

    table("VPORT", [vport])
    table("LTYPE", [ltype("ByBlock", ""), ltype("ByLayer", ""),
                    ltype("Continuous", "Solid line")])
    table("LAYER", [layer(n, c) for n, c in d.layers])
    table("STYLE", [style])
    table("VIEW", [])
    table("UCS", [])
    table("APPID", [appid])
    table("DIMSTYLE", [dimstyle], extra="AcDbDimStyleTable")
    table("BLOCK_RECORD", [block_record("*Model_Space", model),
                           block_record("*Paper_Space", paper)])
    out = saved

    objects = []
    saved, out = out, objects
    root, group = h(), h()
    g(0, "DICTIONARY"); g(5, root); g(330, 0); g(100, "AcDbDictionary")
    g(281, 1); g(3, "ACAD_GROUP"); g(350, group)
    g(0, "DICTIONARY"); g(5, group); g(330, root); g(100, "AcDbDictionary")
    g(281, 1)
    out = saved

    g(0, "SECTION"); g(2, "HEADER")
    g(9, "$ACADVER"); g(1, ACADVER[d.version])
    g(9, "$HANDSEED"); g(5, h())
    g(9, "$INSUNITS"); g(70, INSUNITS[d.units])
    g(9, "$MEASUREMENT"); g(70, 1)          # metric
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "CLASSES"); g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "TABLES")
    out.extend(tables)
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "BLOCKS")
    out.extend(blocks)
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "ENTITIES")
    out.extend(body)
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "OBJECTS")
    out.extend(objects)
    g(0, "ENDSEC")
    g(0, "EOF")
    return "\n".join(out) + "\n"


def read(path):
    """The file's header values and its entities, parsed back from the text.

    Returns (header, entities), header as {"$NAME": value} and each entity a
    dict of its type, layer and the group codes a flat part uses.
    """
    with open(path, encoding="ascii") as f:
        lines = [s.strip() for s in f.read().splitlines()]
    pairs = list(zip(lines[0::2], lines[1::2]))
    header, entities, section, i = {}, [], None, 0
    while i < len(pairs):
        code, value = pairs[i]
        if code == "0" and value == "SECTION":
            section = pairs[i + 1][1]
            i += 2
            continue
        if section == "HEADER" and code == "9":
            header[value] = pairs[i + 1][1]
            i += 2
            continue
        if section == "ENTITIES" and code == "0" and value not in ("ENDSEC",):
            ent = {"type": value}
            i += 1
            while i < len(pairs) and pairs[i][0] != "0":
                c, v = pairs[i]
                if c == "8":
                    ent["layer"] = v
                elif c == "1":
                    ent["text"] = v
                elif c in ("10", "20", "11", "21", "40", "50", "51"):
                    ent[c] = float(v)
                i += 1
            entities.append(ent)
            continue
        i += 1
    return header, entities
