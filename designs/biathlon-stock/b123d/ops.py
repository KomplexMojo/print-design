"""Builder operations used by the outer parts (forestock, hand stop, rear stock), in build123d. Each keeps the edge-picking
rules of the retired Fusion Builder method of the same name, so the same edges get rounded (oc8 rebuilds exactly).
"""

from __future__ import annotations

import math

import build123d as bd
from build123d import Pos, Vector

import kernel as K


# ---------------------------------------------------------------------------------------------------- edge tests
def ends(e):
    return e.position_at(0), e.position_at(1)


def z_edge(e):
    """Builder.z_edge: a straight edge along Z -> its (x, y)."""
    if not K.is_line(e):
        return None
    a, b = ends(e)
    if abs(a.X - b.X) < 1e-4 and abs(a.Y - b.Y) < 1e-4 and abs(a.Z - b.Z) > 0.05:
        return a.X, a.Y
    return None


def corner_edges(s, x, y, tol=0.03):
    return [e for e in s.edges() if (xy := z_edge(e)) and abs(xy[0] - x) < tol and abs(xy[1] - y) < tol]


def faces_of(e, s):
    return [f for f in s.faces() if any(e.is_same(x) for x in f.edges())]


def normal(f, p=None):
    try:
        return f.normal_at(p) if p is not None else f.normal_at(f.position_at(0.5, 0.5))
    except Exception:
        return None


def side_like(e, s):
    fs = faces_of(e, s)
    if len(fs) != 2:
        return False
    p = K.mid(e)
    for f in fs:
        n = normal(f, p)
        if n is None or abs(n.Z) <= 0.9:
            return False
    return True


def round_faces(s, half, zc=0.0, facets=False, skip_x=(), skip_y=(), skip=None, half_max=None):
    """Builder.round_faces: the sharp edges of the side faces `half` off the plane z = zc (or, with half_max, of leaning
    side faces between half and half_max); facets=True also takes the inclined belly facets (planar or not)."""
    picked = {}
    for f in s.faces():
        if f.geom_type != bd.GeomType.PLANE:
            n = normal(f)
            if not (facets and n is not None and 0.2 < abs(n.Z) < 0.95):
                continue
        else:
            n = f.normal_at()
            off = abs(f.center().Z - zc)
            if facets and 0.2 < abs(n.Z) < 0.95:
                pass
            elif half_max is not None:
                if not (abs(n.Z) > 0.9 and half - 0.01 <= off <= half_max + 0.01):
                    continue
            elif not (abs(n.Z) > 0.99 and abs(off - half) < 0.01):
                continue
        for e in f.edges():
            k = K.key(e)
            if k in picked or not K.sharp(e, s):
                continue
            if half_max is not None and side_like(e, s):
                continue
            if skip and skip(e):
                continue
            a, b = ends(e)
            if any(abs(a.Y - y) < 0.01 and abs(b.Y - y) < 0.01 for y in skip_y):
                continue
            if any(abs(a.X - x) < 0.06 and abs(b.X - x) < 0.06 for x in skip_x):
                continue
            picked[k] = e
    return list(picked.values())


def belly(s, R, label, ys, zh, w, h):
    """Builder.belly: two-distance chamfer (w on the bottom face, h on the side) of the longest straight underside edge
    at either height in ys on each side; OCCT carries it along the tangent chain as Fusion does."""
    for sg in (1, -1):
        cand = [e for e in s.edges() if K.is_line(e) and e.length > 2
                and any(all(abs(v.Y - y) < 1e-3 and abs(v.Z - sg * zh) < 1e-3 for v in ends(e)) for y in ys)]
        if not cand:
            R.square.append(f"{label}_belly side {sg}: bottom edge not found")
            continue
        e = max(cand, key=lambda e: e.length)
        bottom = [f for f in faces_of(e, s) if abs(f.normal_at(K.mid(e)).Y) > 0.9]
        try:
            s = K.one(s.chamfer(w, h, [e], bottom[0]))
        except Exception as ex:
            R.square.append(f"{label}_belly side {sg}: {ex}")
    return s


def edges_on(s, cutter, tol=1e-3):
    """Edges of s lying on the cutter's surface (the edges a cut feature made)."""
    out = []
    for e in s.edges():
        m = K.mid(e)
        try:
            if cutter.distance_to(m) < tol and cutter.distance_to(e.position_at(0.25)) < tol:
                out.append(e)
        except Exception:
            pass
    return out


# ---------------------------------------------------------------------------------------------------- shapes
def face_pts3(pts):
    return bd.Face(bd.Wire.make_polygon([Vector(*p) for p in pts]))


def slab_y(pts_xz, y0, y1):
    """Polygon in the XZ plane (x, z) extruded from y0 to y1."""
    lo, hi = min(y0, y1), max(y0, y1)
    f = face_pts3([(x, lo, z) for x, z in pts_xz])
    return bd.Solid.extrude(f, Vector(0, hi - lo, 0))


def slab_z(pts_xy, z0, z1, arcs=None):
    return K.prism_z(K.face_xy(pts_xy, arcs), z0, z1)


def round_box_y(x0, x1, z0, z1, y0, y1, r):
    """Box with its four edges along Y rounded r (a cutter whose concave corners Builder.fillet_y_edges rounds)."""
    b = K.box(x0, x1, y0, y1, z0, z1)
    return b.fillet(r, [e for e in b.edges() if K.along(e, "y")]) if r > 0 else b


def round_box_z(x0, x1, y0, y1, z0, z1, r):
    b = K.box(x0, x1, y0, y1, z0, z1)
    return b.fillet(r, [e for e in b.edges() if K.along(e, "z")]) if r > 0 else b


def frustum_x(x_plane, yc, zc, half, height, sg):
    """Builder.extrude with taper -45 deg of a square (half-width `half`) from x_plane by sg * height: a 45 degree roof."""
    h2 = max(half - height, 1e-3)
    a = bd.Wire.make_polygon([Vector(x_plane, yc + u, zc + v) for u, v in ((-half, -half), (half, -half), (half, half), (-half, half))])
    b = bd.Wire.make_polygon([Vector(x_plane + sg * height, yc + u, zc + v) for u, v in ((-h2, -h2), (h2, -h2), (h2, h2), (-h2, h2))])
    return bd.Solid.make_loft([a, b])


def sphere(c, d):
    return Pos(*c) * bd.Sphere(d / 2)
