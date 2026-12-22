"""Make a console-built .FCStd open visibly in the FreeCAD GUI.

`freecadcmd` writes only Document.xml and the shape files - no
GuiDocument.xml - so the GUI invents view providers on open and lands with a
camera zoomed to nothing. The symptom is a full model tree above an empty 3D
view, with the status bar reading something like "10.53 mm x 4.14 mm". That
readout is the giveaway: it is the camera, not the geometry.

Setting the Data-level `obj.Visibility = True` is worth doing but does NOT
fix it on its own. Writing this file does.

It is also the only way a headless script can set colour and transparency,
which are ViewProvider properties and so have nowhere else to live.
"""
import zipfile

# The standard FreeCAD isometric view orientation.
ISO_ORIENTATION = "0.42565624 0.17591989 0.33985114 0.82236319"
ISO_K = 0.5773502692            # 1/sqrt(3)


def packed_colour(rgb):
    """FreeCAD stores a colour as one unsigned 32-bit RGBA word.

    rgb is an "#rrggbb" string. The low byte is alpha, and 255 is opaque -
    the default grey 0.8/0.8/0.8 packs to 3435973887, which is 0xCCCCCCFF.
    """
    v = int(rgb.lstrip("#"), 16)
    return ((v >> 16 & 0xFF) << 24 | (v >> 8 & 0xFF) << 16
            | (v & 0xFF) << 8 | 0xFF)


def write_gui_document(path, objects, bbox, transparency=None, colours=None):
    """Inject a GuiDocument.xml into an already-saved .FCStd.

    objects      object names, in tree order
    bbox         FreeCAD BoundBox covering the model, used to frame the camera
    transparency optional {name: percent}
    colours      optional {name: "#rrggbb"}
    Returns the orthographic view height it chose, in mm.
    """
    transparency = transparency or {}
    colours = colours or {}

    cx = (bbox.XMin + bbox.XMax) / 2.0
    cy = (bbox.YMin + bbox.YMax) / 2.0
    cz = (bbox.ZMin + bbox.ZMax) / 2.0
    height = max(bbox.XLength, bbox.YLength, bbox.ZLength) * 1.2
    dist = height * 2.5
    px, py, pz = cx + ISO_K * dist, cy - ISO_K * dist, cz + ISO_K * dist

    vps = []
    for name in objects:
        props = ['<Property name="Visibility" type="App::PropertyBool" '
                 'status="1"><Bool value="true"/></Property>']
        if name in transparency:
            props.append('<Property name="Transparency" '
                         'type="App::PropertyPercent"><Integer value="%d"/>'
                         '</Property>' % transparency[name])
        # ShapeColor last: FreeCAD 1.x restores properties in file order and
        # setting it is what repaints the ShapeAppearance material underneath.
        if name in colours:
            props.append('<Property name="ShapeColor" '
                         'type="App::PropertyColor"><PropertyColor '
                         'value="%d"/></Property>' % packed_colour(colours[name]))
        vps.append('<ViewProvider name="%s" expanded="0">'
                   '<Properties Count="%d" TransientCount="0">%s</Properties>'
                   '</ViewProvider>' % (name, len(props), "".join(props)))

    # Coin3D parses this whitespace-delimited, and an XML attribute collapses
    # newlines to spaces anyway - so join with spaces and skip the escaping.
    camera = " ".join(["OrthographicCamera {",
                       "viewportMapping ADJUST_CAMERA",
                       "position %.3f %.3f %.3f" % (px, py, pz),
                       "orientation " + ISO_ORIENTATION,
                       "nearDistance %.3f" % (dist * 0.1),
                       "farDistance %.3f" % (dist * 3.0),
                       "aspectRatio 1",
                       "focalDistance %.3f" % dist,
                       "height %.3f" % height,
                       "}"])

    xml = "".join(['<?xml version="1.0" encoding="utf-8"?>',
                   '<Document SchemaVersion="1" ProgramVersion="1.1" '
                   'FileVersion="1">',
                   '<ViewProviderData Count="%d">' % len(vps), "".join(vps),
                   '</ViewProviderData>',
                   '<Camera settings="%s"/>' % camera,
                   '</Document>'])

    # zipfile cannot add to an archive in place, so rebuild it
    keep = []
    with zipfile.ZipFile(path, "r") as z:
        for info in z.infolist():
            if info.filename != "GuiDocument.xml":
                keep.append((info.filename, z.read(info.filename)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, data in keep:
            z.writestr(fn, data)
        z.writestr("GuiDocument.xml", xml)
    return height


def model_bbox(doc):
    """BoundBox covering every shape in the document."""
    bb = doc.Objects[0].Shape.BoundBox
    for o in doc.Objects:
        bb.add(o.Shape.BoundBox)
    return bb
