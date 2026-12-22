# FROZEN with v2. chassis/fea.py as it stood at commit fa64337, when v2 was
# frozen at step v3.1 of chassis/design-plan.md. A process that calls
# paths.freeze("v2") reads this copy, so a v3 edit to the live file cannot
# move v2. Never edit it: check-build-scripts.py holds it to this hash.
# frozen code_hash=97eaa4f3bd89
# See build/v2/README.md.
"""The finite-element machinery the v2 FEAs share: gmsh meshes, a CalculiX
deck of plates, solids, rigid ties and springs, and the solver's results read
back by node.

Imported by build/fea-base-v2.py and build/fea-skirt-v2.py, and run only
under FreeCAD's freecadcmd, which bundles gmsh and CalculiX. A plate is its
face in second-order triangles, extruded through its thickness into one layer
of 15-node wedges - the element CalculiX itself expands a shell into; a solid
is second-order tetrahedra. Parts join only through what a model ties.
"""
import os
import shutil
import subprocess

import FreeCAD as App
import numpy as np
import ObjectsFem
import Part
from FreeCAD import Vector
from femmesh.gmshtools import GmshTools

import paths

CCX = os.path.join(os.path.dirname(paths.FREECADCMD), "ccx.exe")
CPUS = 8
TOL = 1e-4
# A link between two ties, N/mm along an axis and N.mm/rad about one: far
# stiffer than the plates, not so stiff that the solve loses digits.
LINK_K = (1e8, 1e11)

_doc = None


# ------------------------------------------------------------------ meshing
def _document():
    global _doc
    if _doc is None:
        _doc = App.newDocument("fea")
    return _doc


def _gmsh(name, shape, h, dimension, curvature=False):
    doc = _document()
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    m = ObjectsFem.makeMeshGmsh(doc, name + "_mesh")
    m.Shape = o
    m.CharacteristicLengthMax = "%g mm" % h
    m.ElementOrder = "2nd"
    m.ElementDimension = dimension
    # gmsh puts twelve elements round every circle unless told not to, and a
    # hole a rigid tie covers needs none of them
    m.MeshSizeFromCurvature = 12 if curvature else 0
    # midside nodes bent onto a curve can turn a thin wall's tetrahedron
    # inside out; straight ones miss a 150 mm arc by 0.01 mm at 3 mm. Netgen's
    # optimiser then takes out the slivers a wall one element thick leaves.
    m.SecondOrderLinear = curvature
    m.OptimizeNetgen = curvature
    # gmsh names a fresh temporary folder on every run; kept out of the
    # output so that a recording of it can compare equal
    App.Console.SetStatus("Console", "Msg", False)
    try:
        doc.recompute()
        tool = GmshTools(m)
        err = tool.create_mesh()
    finally:
        App.Console.SetStatus("Console", "Msg", True)
    work = getattr(tool, "working_dir", "")
    if work and os.path.basename(work).startswith("fcfem_"):
        shutil.rmtree(work, ignore_errors=True)
    assert not err, err
    return m.FemMesh


def mesh_face(name, face, h):
    """A planar face in second-order triangles: ({node: Vector}, [6 nodes])."""
    fm = _gmsh(name, face, h, "2D")
    nodes = dict((n, Vector(v.x, v.y, v.z)) for n, v in fm.Nodes.items())
    tris = [list(fm.getElementNodes(e)) for e in fm.Faces]
    assert tris and all(len(t) == 6 for t in tris), name
    return nodes, tris


def face_at(shape, axis, value, sign):
    """The planar face of `shape` normal to `axis` at `value`, facing `sign`."""
    for f in shape.Faces:
        if not isinstance(f.Surface, Part.Plane):
            continue
        if (abs(getattr(f.normalAt(0, 0), axis) - sign) < 1e-6
                and abs(getattr(f.CenterOfMass, axis) - value) < 1e-6):
            return f
    raise ValueError("no face at %s = %s" % (axis, value))


class Model:
    """Parts, rigid ties, supports and load steps, written as one deck."""

    def __init__(self, e_mpa, nu):
        self.e_mpa, self.nu = e_mpa, nu
        self.nodes = {}
        self.parts = []          # (name, element type, [(id, [nodes])])
        self.members = {}        # part -> its nodes
        self.rigid = []          # (name, [nodes], ref, rot)
        self.links = []          # (dof, turns, node, node, stiffness)
        self.steps = []          # (boundary lines, load lines)
        self.watch = []          # nodes whose reactions are printed
        self._n = self._e = 1

    def node(self, xyz):
        n = self._n
        self.nodes[n] = (xyz[0], xyz[1], xyz[2])
        self._n += 1
        return n

    def plate(self, name, nodes, tris, normal, t):
        """Extrude a face mesh through t along `normal`: one layer of
        C3D15, the face its bottom."""
        nrm = Vector(normal).normalize()
        corners = set(n for tri in tris for n in tri[:3])
        bot, top, mid = {}, {}, {}
        for n, p in nodes.items():
            bot[n] = self.node(p)
            top[n] = self.node(p + nrm * t)
            if n in corners:
                mid[n] = self.node(p + nrm * (t / 2.0))
        elems = []
        for a, b, c, ab, bc, ca in tris:
            # the bottom face must wind so that its normal points up the
            # extrusion, into the element
            pa, pb, pc = nodes[a], nodes[b], nodes[c]
            if (pb - pa).cross(pc - pa).dot(nrm) < 0:
                b, c, ab, ca = c, b, ca, ab
            elems.append((self._e, [bot[a], bot[b], bot[c], top[a], top[b],
                                    top[c], bot[ab], bot[bc], bot[ca],
                                    top[ab], top[bc], top[ca],
                                    mid[a], mid[b], mid[c]]))
            self._e += 1
        self.parts.append((name, "C3D15", elems))
        self.members[name] = set(bot.values()) | set(top.values()) \
            | set(mid.values())

    def solid(self, name, shape, h, work, curvature=False):
        """A solid in second-order tetrahedra, through FreeCAD's own writer
        so the node order is the one CalculiX reads."""
        path = os.path.join(work, name + ".inp")
        _gmsh(name, shape, h, "3D", curvature).write(path)
        remap, elems, mode, row = {}, [], None, []
        for line in open(path):
            line = line.strip()
            if not line or line.startswith("**"):
                continue
            if line.startswith("*"):
                word = line.upper()
                mode = ("node" if word.startswith("*NODE") else
                        "elem" if word.startswith("*ELEMENT") else None)
                assert mode != "elem" or "C3D10" in word, line
                continue
            vals = [v for v in line.split(",") if v.strip()]
            if mode == "node":
                remap[int(vals[0])] = self.node([float(v) for v in vals[1:4]])
            elif mode == "elem":
                row += [int(v) for v in vals]
                if len(row) >= 11:
                    elems.append((self._e, [remap[n] for n in row[1:11]]))
                    self._e += 1
                    row = []
        self.parts.append((name, "C3D10", elems))
        self.members[name] = set(remap.values())

    def pick(self, names, test):
        return set(n for p in names for n in self.members[p]
                   if test(self.nodes[n]))

    def tie(self, name, members, ref_xyz):
        """A rigid body over `members`: returns its (reference, rotation)
        nodes, which carry its forces and its moments."""
        assert members, name
        ref, rot = self.node(ref_xyz), self.node(ref_xyz)
        self.rigid.append((name, sorted(members), ref, rot))
        return ref, rot

    def link(self, a, b, dof, turns=False, k=None):
        """Two nodes held together along one axis, or about it when `turns`:
        a spring between them, LINK_K stiff unless `k` says otherwise. A tie
        is joined by its reference nodes, or its rotation nodes."""
        self.links.append((dof, turns, a, b, k))

    def write(self, path):
        out = ["*NODE, NSET=NALL"]
        out += ["%d, %.6f, %.6f, %.6f" % ((n,) + self.nodes[n])
                for n in sorted(self.nodes)]
        for name, etype, elems in self.parts:
            out.append("*ELEMENT, TYPE=%s, ELSET=E_%s" % (etype, name))
            for e, ns in elems:
                text = ", ".join(str(n) for n in ns)
                if len(ns) > 10:    # a data line holds at most 16 entries
                    text = "%s,\n%s" % (", ".join(str(n) for n in ns[:10]),
                                        ", ".join(str(n) for n in ns[10:]))
                out.append("%d, %s" % (e, text))
        for name, _t, _e in self.parts:
            out += ["*MATERIAL, NAME=M_%s" % name, "*ELASTIC",
                    "%.1f, %.3f" % (self.e_mpa, self.nu),
                    "*SOLID SECTION, ELSET=E_%s, MATERIAL=M_%s" % (name, name)]

        def nset(name, nodes):
            out.append("*NSET, NSET=%s" % name)
            out.extend(", ".join(str(n) for n in nodes[i:i + 12])
                       for i in range(0, len(nodes), 12))

        for name, nodes, ref, rot in self.rigid:
            nset("R_" + name.replace(" ", "_"), nodes)
            out.append("*RIGID BODY, NSET=R_%s, REF NODE=%d, ROT NODE=%d"
                       % (name.replace(" ", "_"), ref, rot))
        # springs, because CalculiX fails on an *EQUATION over a rigid
        # body's reference node
        e = self._e
        groups = sorted(set((d, t, k) for d, t, _a, _b, k in self.links),
                        key=lambda g: (g[0], g[1], g[2] or 0.0))
        for dof, turns, k in groups:
            tag = "L_%s%d" % ("R" if turns else "T", dof)
            if k is not None:
                tag += "_K%.0f" % k
            out.append("*ELEMENT, TYPE=SPRING2, ELSET=%s" % tag)
            for d, t, a, b, kk in self.links:
                if (d, t, kk) == (dof, turns, k):
                    out.append("%d, %d, %d" % (e, a, b))
                    e += 1
            stiff = LINK_K[1 if turns else 0] if k is None else k
            out += ["*SPRING, ELSET=%s" % tag, "%d, %d" % (dof, dof),
                    "%.1E" % stiff]
        nset("WATCH", self.watch)
        for bcs, loads in self.steps:
            out += ["*STEP", "*STATIC", "*BOUNDARY, OP=NEW"] + bcs
            out += ["*CLOAD, OP=NEW"] + loads
            out += ["*NODE FILE", "U", "*EL FILE", "S",
                    "*NODE PRINT, NSET=WATCH", "U, RF", "*END STEP"]
        with open(path, "w") as f:
            f.write("\n".join(out) + "\n")


def solve(model, work, job):
    """Run CalculiX on the deck; returns each step's stress by node, and the
    watched nodes' reactions and displacements."""
    inp = os.path.join(work, job + ".inp")
    model.write(inp)
    env = dict(os.environ, OMP_NUM_THREADS=str(CPUS),
               CCX_NPROC_EQUATION_SOLVER=str(CPUS))
    done = subprocess.run([CCX, "-i", job], cwd=work, capture_output=True,
                          text=True, env=env)
    errors = [line for line in done.stdout.splitlines() if "ERROR" in line]
    assert "Job finished" in done.stdout, ("\n".join(errors)
                                           or done.stdout[-2000:])
    stress, mode = [], None
    with open(os.path.join(work, job + ".frd")) as f:
        for line in f:
            if line.startswith(" -4"):
                mode = line[5:13].strip()
                if mode == "STRESS":
                    stress.append({})
            elif line.startswith(" -3"):
                mode = None
            elif mode == "STRESS" and line.startswith(" -1"):
                body = line[13:85]
                stress[-1][int(line[3:13])] = [float(body[k:k + 12])
                                               for k in range(0, 72, 12)]
    react, disp, cur = [], [], None
    with open(os.path.join(work, job + ".dat")) as f:
        for line in f:
            if "forces (fx,fy,fz)" in line:
                cur = {}
                react.append(cur)
            elif "displacements (vx,vy,vz)" in line:
                cur = {}
                disp.append(cur)
            elif cur is not None and len(line.split()) == 4:
                n, a, b, c = line.split()
                cur[int(n)] = (float(a), float(b), float(c))
    assert len(stress) == len(react) == len(disp) == len(model.steps)
    return stress, react, disp


def von_mises(s):
    """Von Mises of stress rows (sxx, syy, szz, sxy, syz, szx)."""
    sxx, syy, szz, sxy, syz, szx = np.asarray(s, dtype=float).T
    return np.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2
                          + (szz - sxx) ** 2)
                   + 3.0 * (sxy ** 2 + syz ** 2 + szx ** 2))


# ---------------------------------------------------------------- the check
def validate(work, e_mpa, nu):
    """The pipeline against a hand cantilever: a 100 x 20 x 6 plate held
    rigid at one end and pushed 100 N at the other, through the same wedges,
    ties and reader as a model. Node by node along its middle half, on the
    surface and the middle half of the width. Returns (worst error, nodes)."""
    L, B, T, F = 100.0, 20.0, 6.0, 100.0
    m = Model(e_mpa, nu)
    nodes, tris = mesh_face("Beam", Part.makePlane(L, B, Vector(0, -B / 2,
                                                               -T / 2)), 2.5)
    m.plate("Beam", nodes, tris, (0, 0, 1), T)
    root = m.pick(["Beam"], lambda p: abs(p[0]) < TOL)
    tip = m.pick(["Beam"], lambda p: abs(p[0] - L) < TOL)
    r_ref, r_rot = m.tie("root", root, (0, 0, 0))
    t_ref, _t_rot = m.tie("tip", tip, (L, 0, 0))
    m.watch = [r_ref]
    m.steps.append((["%d, 1, 3, 0.0" % r_ref, "%d, 1, 3, 0.0" % r_rot],
                    ["%d, 3, %.1f" % (t_ref, -F)]))
    stress, _r, _u = solve(m, work, "beam")
    errs = []
    for n, s in stress[0].items():
        x, y, z = m.nodes[n]
        if L / 4 <= x <= 3 * L / 4 and abs(abs(z) - T / 2) < TOL \
                and abs(y) <= B / 4:
            errs.append(abs(s[0]) / (6 * F * (L - x) / (B * T ** 2)) - 1.0)
    return max(errs, key=abs), len(errs)


def say(text, bullet=False):
    """Print a sentence wrapped to the report's width, or a bullet."""
    lead, line = ("- " if bullet else ""), ""
    for word in text.split():
        if line and len(line) + len(word) + 1 > (66 if bullet else 68):
            print("  " + lead + line)
            lead, line = ("  " if bullet else ""), word
        else:
            line = (line + " " + word).strip()
    print("  " + lead + line)
