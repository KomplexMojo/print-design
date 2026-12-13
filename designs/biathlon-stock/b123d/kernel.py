"""Small build123d helpers for the stock (they keep the operation rules of the retired Fusion Builder, so the oc8
reference rebuilds exactly), in the design frame:
X forward along the bore (0 at the trigger), Y up (0 on the bore), Z to the shooter's right. Millimetres.

Every rounding goes through Rounder, which works like Builder.fillet / round_faces: a set that will not round as one
feature is split in halves until each part rounds, edges that still fail get 1/2 then 1/4 of the radius, and whatever
is left square is reported (never silently dropped)."""

from __future__ import annotations

import math
import os

import build123d as bd
from build123d import Axis, Pos, Vector

TOL = 1e-3


# ---------------------------------------------------------------------------------------------------- 2D outlines
def _arc_mid(a, b, r, way=1):
    """Middle point of the arc from a to b of radius r, bulging toward +normal of the chord (Builder.poly)."""
    ax, ay = a
    bx, by = b
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    ch = math.hypot(bx - ax, by - ay)
    s = r - math.sqrt(max(r * r - (ch / 2) ** 2, 0))
    nx, ny = (by - ay) / ch, -(bx - ax) / ch
    return cx + way * s * nx, cy + way * s * ny


def away(a, b, c):
    """Builder.away: +1 / -1 so the arc a -> b bulges away from the point c."""
    nx, ny = b[1] - a[1], -(b[0] - a[0])
    return 1 if nx * ((a[0] + b[0]) / 2 - c[0]) + ny * ((a[1] + b[1]) / 2 - c[1]) > 0 else -1


def wire(pts, arcs=None, closed=True):
    """pts: (u, v) numbers. arcs: {i: r or (r, way)} turns segment i -> i+1 into an arc (Builder.poly)."""
    arcs = arcs or {}
    n = len(pts)
    edges = []
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-9:
            continue
        if i in arcs:
            r, way = arcs[i] if isinstance(arcs[i], tuple) else (arcs[i], 1)
            m = _arc_mid(a, b, r, way)
            edges.append(bd.Edge.make_three_point_arc((*a, 0), (*m, 0), (*b, 0)))
        else:
            edges.append(bd.Edge.make_line((*a, 0), (*b, 0)))
    return bd.Wire(edges)


def face_xy(pts, arcs=None):
    """A face in the side view (sketch u = X, v = Y, on the XY plane)."""
    return bd.Face(wire(pts, arcs))


def prism_z(face, z0, z1):
    """Extrude an XY face from z0 to z1."""
    lo, hi = min(z0, z1), max(z0, z1)
    return Pos(0, 0, lo) * bd.extrude(face, amount=hi - lo, dir=(0, 0, 1))


def prism_sym(face, width):
    return prism_z(face, -width / 2, width / 2)


def face_yz_sketch(pts, arcs=None):
    """A face from a Fusion yz_sketch's own coordinates (sketch x = -Z, sketch y = Y), lying on X = 0."""
    loc = bd.Location(bd.Plane(origin=(0, 0, 0), x_dir=(0, 0, -1), z_dir=(1, 0, 0)))
    return bd.Face(wire(pts, arcs)).moved(loc)


def prism_x(face_on_x0, x0, length):
    """Extrude a face lying on X = 0 from x0 by length along +X (negative length goes -X)."""
    lo = x0 if length >= 0 else x0 + length
    return Pos(lo, 0, 0) * bd.extrude(face_on_x0, amount=abs(length), dir=(1, 0, 0))


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def cyl_y(x, z, d, y_top, depth):
    """Vertical round hole body: diameter d at (x, z), from y_top down by depth (Builder.drill)."""
    c = bd.Cylinder(d / 2, depth, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    return Pos(x, y_top, z) * bd.Rot(-90, 0, 0) * c    # local +Z -> +Y, top at y_top


def cyl_z(x, y, d, z0, z1):
    lo, hi = min(z0, z1), max(z0, z1)
    return Pos(x, y, lo) * bd.Cylinder(d / 2, hi - lo, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def fuse(a, b):
    """a + b as one solid; checks the boolean really added b (OCCT can silently drop an argument)."""
    if not (a.is_valid and b.is_valid):
        raise RuntimeError("fuse of an invalid solid")
    out = one(a + b)
    va, vb = a.volume, b.volume
    inter = a & b
    vi = inter.volume if inter is not None else 0.0      # touching faces only: OCCT returns no shape
    if abs(out.volume - (va + vb - vi)) > 1e-2 * max(1.0, va + vb) * 1e-3 + 0.5 or not out.is_valid:
        out = one((a.clean() + b.clean()).clean())
        if out.volume < max(va, vb) - 1e-3 and fine_volume(out) < max(fine_volume(a), fine_volume(b)) - 1e-3:
            raise RuntimeError(f"fuse lost material: {va:.0f} + {vb:.0f} -> {out.volume:.0f}")
    return out


FUZZY = []      # fuzzy tolerances a boolean needed (mm)


def _fuzzy(a, b, op, fuzz):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    algo = {"cut": BRepAlgoAPI_Cut, "fuse": BRepAlgoAPI_Fuse}[op]()
    algo.SetFuzzyValue(fuzz)
    return one(a._bool_op((a,), (b,), algo))


def cut(a, b):
    """a - b as one solid; checks the result is not larger than a and did not vanish."""
    out = a - b
    if not out.solids():
        raise RuntimeError("cut left nothing")
    out = one(out)
    if not out.is_valid:
        for fz in (1e-5, 1e-4, 1e-3):
            out = _fuzzy(a, b, "cut", fz)
            if out.is_valid:
                FUZZY.append(fz)
                break
        else:
            raise RuntimeError("cut gave an invalid solid")
    if out.volume > a.volume * (1 + 1e-5) + 1:     # volume of curved faces is computed to ~1e-5
        va, vo = fine_volume(a), fine_volume(out)    # OCCT's default volume can be ~1 % off on fillet faces
        if vo > va * (1 + 1e-6) + 0.1 and mesh_volume(out) > mesh_volume(a) + 0.1:
            # OCCT's volume integral can also misjudge a large trimmed face (range sweep 2026-12-13: the name cut on
            # the mag pad at AG 355 / AH 430 read +18 mm3, its watertight mesh -10 mm3); the mesh has the last word
            raise RuntimeError(f"cut grew the part: {va:.0f} -> {vo:.0f}")
    return out


def mesh_volume(s):
    """Volume of the solid's watertight STL (same mesh settings both sides of a comparison)."""
    import tempfile, trimesh
    with tempfile.TemporaryDirectory() as d:
        export_stl(s, f"{d}/v.stl", tol=0.01)
        return trimesh.load(f"{d}/v.stl").volume


def fine_volume(s):
    """Volume at 1e-7 relative precision (Solid.volume uses OCCT's coarse default)."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(s.wrapped, g, 1e-7, False, False)
    return g.Mass()


def key(e):
    """Stable identity of an edge (its middle point), for de-duplicating without hash() ordering."""
    m = e.position_at(0.5)
    return (round(m.X, 4), round(m.Y, 4), round(m.Z, 4))


def one(shape):
    """The single solid of a result (largest if a cut left slivers)."""
    sols = shape.solids()
    if not sols:
        raise RuntimeError("empty result")
    return max(sols, key=lambda s: s.volume)


# ---------------------------------------------------------------------------------------------------- edge tests
def mid(e):
    return e.position_at(0.5)


def sharp(e, solid, ang=0.08):
    """Builder.sharp: the two faces meet at more than ~4.6 degrees at the edge's middle."""
    fs = [f for f in solid.faces() if any(e.is_same(x) for x in f.edges())]
    if len(fs) != 2:
        return False
    p = mid(e)
    try:
        n1, n2 = fs[0].normal_at(p), fs[1].normal_at(p)
    except Exception:
        return False
    return n1.get_angle(n2) * math.pi / 180 > ang


def is_line(e):
    return e.geom_type == bd.GeomType.LINE


def along(e, axis: str, tol=1e-4):
    """Straight edge parallel to X, Y or Z."""
    if not is_line(e):
        return False
    a, b = e.position_at(0), e.position_at(1)
    d = {"x": (a.Y - b.Y, a.Z - b.Z, a.X - b.X), "y": (a.X - b.X, a.Z - b.Z, a.Y - b.Y),
         "z": (a.X - b.X, a.Y - b.Y, a.Z - b.Z)}[axis]
    return abs(d[0]) < tol and abs(d[1]) < tol and abs(d[2]) > 0.05


def cut_corner_edges(s, cutter, tol=1e-3):
    """Builder.fillet_y_edges: the sharp straight vertical (along Y) edges that lie on the faces a box cut made."""
    bb = cutter.bounding_box()
    out = []
    for e in s.edges():
        if not along(e, "y"):
            continue
        m = mid(e)
        inside = (bb.min.X - tol <= m.X <= bb.max.X + tol and bb.min.Z - tol <= m.Z <= bb.max.Z + tol
                  and bb.min.Y - tol <= m.Y <= bb.max.Y + tol)
        on_wall = min(abs(m.X - bb.min.X), abs(m.X - bb.max.X), abs(m.Z - bb.min.Z), abs(m.Z - bb.max.Z)) < tol
        if inside and on_wall and sharp(e, s):
            out.append(e)
    return out


# ---------------------------------------------------------------------------------------------------- rounding
class Rounder:
    def __init__(self):
        self.notes: list[str] = []       # rounds that took a smaller radius
        self.square: list[str] = []      # rounds left square (cosmetic simplifications)
        self.crashes = 0                 # fillet attempts that crashed the kernel (caught in a child process)
        self.carve = True                # allow fillet_contours' carve fallback

    def _try(self, solid, edges, r):
        """OCCT's fillet can crash the process on some edge sets: probe in a forked child first, then do it here."""
        if not edges:
            return None
        pid = os.fork()
        if pid == 0:
            ok = False
            try:
                s = one(solid.fillet(r, edges))
                ok = s.is_valid and s.volume > 0
            except BaseException:
                pass
            os._exit(0 if ok else 1)
        _, status = os.waitpid(pid, 0)
        if not (os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0):
            self.crashes += int(os.WIFSIGNALED(status))
            return None
        try:
            out = solid.fillet(r, edges)
            s = one(out)
            if not s.is_valid or s.volume <= 0:
                return None
            return s
        except Exception:
            return None

    def fillet(self, solid, edges, r, label, split=True):
        """Round edges; on failure split and shrink like Builder.round_faces. Returns the new solid."""
        edges = list(edges)
        if not edges:
            self.square.append(f"{label}: no edges found")
            return solid
        s = self._try(solid, edges, r)
        if s is not None:
            return s
        if not split:
            self.square.append(f"{label}: left square ({len(edges)} edges, r {r:g})")
            return solid
        pts = [mid(e) for e in edges]
        solid, bad = self._split(solid, pts, r)
        for frac in (2, 4):
            if not bad:
                break
            solid, still = self._split(solid, bad, r / frac)
            if len(still) < len(bad):
                self.notes.append(f"{label}: {len(bad) - len(still)} edges took 1/{frac} of r {r:g}")
            bad = still
        if bad and self.carve:
            # last resort: where OCCT cannot end a round at a vertex, round everything but a small cube there
            still = []
            for q in bad:
                if not self.find(solid, [q]):
                    continue        # a neighbour's round took it
                out, carved = fillet_contours(solid, lambda s, q=q: [(e, r) for e in self.find(s, [q])], r, carve=2.5 * r)
                if out is None:
                    still.append(q)
                    continue
                solid = out
                if carved:
                    self.square.append(f"{label}: round at ({q.X:.0f},{q.Y:.0f},{q.Z:.0f}) stops short of a "
                                       f"{2.5 * r:g} mm cube at " + " ".join(f"({x:.0f},{y:.0f},{z:.0f})" for x, y, z in carved))
            bad = still
        if bad:
            self.square.append(f"{label}: {len(bad)} of {len(pts)} edges left square at "
                               + " ".join(f"({p.X:.0f},{p.Y:.0f},{p.Z:.0f})" for p in bad))
        return solid

    @staticmethod
    def find(solid, pts):
        out = []
        for p in pts:
            best = min(solid.edges(), key=lambda e: e.distance_to(p))
            if best.distance_to(p) < 0.05:
                out.append(best)
        return out

    def _split(self, solid, pts, r):
        if not pts:
            return solid, []
        edges = self.find(solid, pts)
        if edges:
            s = self._try(solid, edges, r)
            if s is not None:
                return s, []
        if len(pts) == 1:
            return solid, pts
        h = len(pts) // 2
        solid, bad1 = self._split(solid, pts[:h], r)
        solid, bad2 = self._split(solid, pts[h:], r)
        return solid, bad1 + bad2


# ---------------------------------------------------------------------------------------------------- export
def export_stl(solid, path, tol=0.02, ang=0.1, max_edge=20.0, watertight=True):
    """Watertight STL (see _export_stl); if OCCT's mesh at tol leaves a gap, retry finer, then with a coarser angular
    deflection (the split main body's notch-sweep round meshes open at 0.1 rad at every tol, closed at 0.3), before
    giving up. The linear deflection tol still sets the accuracy."""
    for a in (ang, 0.3):
        for t in (tol, tol * 0.75, tol * 0.5):
            try:
                return _export_stl(solid, path, t, a, max_edge, watertight)
            except RuntimeError as ex:
                err = ex
    raise err


def _export_stl(solid, path, tol=0.02, ang=0.1, max_edge=20.0, watertight=True):
    """Watertight STL: one OCCT mesh of the whole solid (shared edges), near-coincident vertices merged and the
    zero-area triangles that leaves dropped. Returns the trimesh (raises if it is still open)."""
    import trimesh
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.StlAPI import StlAPI_Writer
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location
    s = solid.wrapped
    # OCCT occasionally leaves a face untriangulated at a fine angular deflection (a "null triangulation", which
    # opens the mesh); the linear deflection tol keeps the accuracy, so a coarser angle is tried for those
    for a in (ang, 0.2, 0.35, 0.5):
        BRepTools.Clean_s(s)
        BRepMesh_IncrementalMesh(s, tol, False, a, False)
        if all((t := BRep_Tool.Triangulation_s(f.wrapped, TopLoc_Location())) is not None and t.NbTriangles() > 0
               for f in solid.faces()):
            break
    w = StlAPI_Writer()
    w.ASCIIMode = False
    w.Write(s, str(path))
    m = trimesh.load(str(path))
    m.merge_vertices(digits_vertex=5)
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    if max_edge:
        m = refine_long_edges(m, max_edge)
    if watertight and not m.is_watertight:
        raise RuntimeError(f"{path}: mesh not watertight")
    m.export(str(path))
    return m


def refine_long_edges(m, max_len):
    """Split every edge longer than max_len at its middle, re-triangulating both neighbours (conforming, stays
    watertight). Flat faces stay exact; it only adds vertices. OCCT puts no vertices along straight edges, while the
    Fusion exports have them every few cm, and invariants.py's no-snag check builds its outline hull from vertices."""
    import numpy as np
    import trimesh
    V, F = np.asarray(m.vertices, float), np.asarray(m.faces, int)
    for _ in range(12):
        e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1)
        ue, inv = np.unique(e, axis=0, return_inverse=True)
        ln = np.linalg.norm(V[ue[:, 0]] - V[ue[:, 1]], axis=1)
        split = ln > max_len
        if not split.any():
            break
        mid_idx = -np.ones(len(ue), int)
        mid_idx[split] = np.arange(split.sum()) + len(V)
        V = np.vstack([V, (V[ue[split, 0]] + V[ue[split, 1]]) / 2])
        em = mid_idx[np.asarray(inv).ravel()].reshape(-1, 3)          # mid vertex on edges (a,b), (b,c), (c,a), or -1
        out = []
        for (a, b, c), (mab, mbc, mca) in zip(F, em):
            n = int(mab >= 0) + int(mbc >= 0) + int(mca >= 0)
            if n == 0:
                out.append((a, b, c))
            elif n == 3:
                out += [(a, mab, mca), (mab, b, mbc), (mca, mbc, c), (mab, mbc, mca)]
            elif n == 1:
                if mab >= 0:
                    out += [(a, mab, c), (mab, b, c)]
                elif mbc >= 0:
                    out += [(a, b, mbc), (a, mbc, c)]
                else:
                    out += [(a, b, mca), (mca, b, c)]
            else:
                if mca < 0:      # ab and bc split
                    out += [(a, mab, c), (mab, b, mbc), (mab, mbc, c)]
                elif mab < 0:    # bc and ca split
                    out += [(a, b, mca), (b, mbc, mca), (mca, mbc, c)]
                else:            # ca and ab split
                    out += [(a, mab, mca), (mab, b, c), (mab, c, mca)]
        F = np.array(out, int)
    return trimesh.Trimesh(V, F, process=False)


def cut_all(a, b):
    """a - b keeping every piece (Fusion keeps every body a cut leaves)."""
    out = a - b
    return sorted(out.solids(), key=lambda s: -s.volume)


# ---------------------------------------------------------------------------------------------------- contour fillets
GRADE_ORIENTED = True


def _mk_fillet(s, pick, r_default):
    """One BRepFilletAPI_MakeFillet: pick(s) -> [(edge, radius or (r_start, r_end))]. Each picked edge starts a contour
    (OCCT always carries a contour on along tangent edges, as Fusion's chain option does); edges of a contour that were
    not picked get r_default, picked ones their own (graded) radius. Returns (solid or None, faulty vertex points)."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from OCP.TopExp import TopExp
    sel = pick(s)
    mk = BRepFilletAPI_MakeFillet(s.wrapped)
    for e, _ in sel:
        if mk.Contour(e.wrapped) == 0:
            mk.Add(r_default, e.wrapped)
    for ic in range(1, mk.NbContours() + 1):
        for j in range(1, mk.NbEdges(ic) + 1):
            E = mk.Edge(ic, j)
            rr = next((r for e, r in sel if E.IsSame(e.wrapped)), r_default)
            if callable(rr):        # radius as a function of x, graded along the edge
                ra = rr(BRep_Tool.Pnt_s(TopExp.FirstVertex_s(E, GRADE_ORIENTED)).X())
                rb = rr(BRep_Tool.Pnt_s(TopExp.LastVertex_s(E, GRADE_ORIENTED)).X())
                if abs(ra - rb) < 0.005:
                    mk.SetRadius(ra, ic, j)
                else:
                    mk.SetRadius(ra, rb, ic, j)
            else:
                mk.SetRadius(rr, ic, j)
    try:
        mk.Build()
        ok = mk.IsDone()
    except Exception:
        ok = False
    if ok:
        sh = mk.Shape()
        out = one(bd.Solid(sh) if sh.ShapeType() == 2 else bd.Compound(sh))
        if out.is_valid:
            return out, []
    faulty = []
    for i in range(1, mk.NbFaultyVertices() + 1):
        q = BRep_Tool.Pnt_s(mk.FaultyVertex(i))
        faulty.append((q.X(), q.Y(), q.Z()))
    return None, faulty


def _forked(fn):
    """Run fn() in a child first (OCCT fillets can crash the process); returns its JSON-able result, or None."""
    import json
    rfd, wfd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(rfd)
        try:
            res = fn()
            os.write(wfd, json.dumps(res).encode())
        except BaseException:
            pass
        os._exit(0)
    os.close(wfd)
    data = b""
    while chunk := os.read(rfd, 65536):
        data += chunk
    os.close(rfd)
    os.waitpid(pid, 0)
    return json.loads(data) if data else None


def fillet_contours(s, pick, r_default, carve=None):
    """Contour fillet (see _mk_fillet). If OCCT cannot end a contour at some vertex, a cube of side `carve` round each
    faulty vertex is taken out, the rest is filleted, and the cube's original (sharp) material is put back: the round is
    then missing only inside those small cubes. Returns (solid or None, carved vertex points)."""
    probe = _forked(lambda: (lambda o: [o[0] is not None, o[1]])(_mk_fillet(s, pick, r_default)))
    if probe is None:
        return None, []
    if probe[0]:
        return _mk_fillet(s, pick, r_default)[0], []
    faulty = probe[1]
    if not faulty or not carve:
        return None, []
    h = carve / 2
    boxes = [box(x - h, x + h, y - h, y + h, z - h, z + h) for x, y, z in faulty]
    s2 = s
    for b in boxes:
        s2 = cut(s2, b)
    probe = _forked(lambda: _mk_fillet(s2, pick, r_default)[0] is not None)
    if not probe:
        return None, []
    out = _mk_fillet(s2, pick, r_default)[0]
    for b in boxes:
        piece = s & b
        for sol in piece.solids():
            out = fuse(out, sol)
    return out, faulty
