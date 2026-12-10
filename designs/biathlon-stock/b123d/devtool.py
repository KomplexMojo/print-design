"""Deviation of a build123d solid from a Fusion STL: distance from every Fusion vertex to our surface (exact for the
Fusion side, our mesh at 0.003 mm), summary and the 15 mm cells where they differ."""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import trimesh
from trimesh.proximity import ProximityQuery

import kernel as K


def fine_mesh(solid_or_path, cache: Path):
    import build123d as bd
    if isinstance(solid_or_path, (str, Path)):
        s = bd.import_step(str(solid_or_path))
    else:
        s = solid_or_path
    shapes = s.solids() if hasattr(s, "solids") else [s]
    meshes = []
    for i, sol in enumerate(shapes):
        p = cache.with_name(f"{cache.stem}_{i}.stl")
        K.export_stl(sol, p, tol=0.003, ang=0.05, max_edge=0, watertight=False)
        meshes.append(trimesh.load(p))
        p.unlink()
    return trimesh.util.concatenate(meshes)


def deviation(ours_mesh, fusion_stl):
    fm = trimesh.load(fusion_stl)
    v = np.asarray(fm.vertices)
    d = np.zeros(len(v))
    pq = ProximityQuery(ours_mesh)
    for i in range(0, len(v), 20000):
        _, dd, _ = pq.on_surface(v[i:i + 20000])
        d[i:i + 20000] = dd
    return v, d


def cells(v, d, thr=0.02, size=15.0):
    c = defaultdict(lambda: [0, 0.0])
    for p, dd in zip(v, d):
        if dd > thr:
            k = (int(np.floor(p[0] / size)), int(np.floor(p[1] / size)), "+Z" if p[2] >= 0 else "-Z")
            c[k][0] += 1
            c[k][1] = max(c[k][1], dd)
    return sorted(c.items(), key=lambda kv: -kv[1][1])


def summary(v, d, thr=0.02):
    return (f"{len(v)} Fusion vertices, median {np.median(d):.4f} mm, {100 * np.mean(d <= thr):.1f} % within {thr} mm, "
            f"max {d.max():.3f} mm")


if __name__ == "__main__":
    m = fine_mesh(sys.argv[1], Path("/tmp/_dev.stl"))
    v, d = deviation(m, sys.argv[2])
    print(summary(v, d))
    for (cx, cy, s), (n, mx) in cells(v, d)[:40]:
        print(f"X {cx * 15}..{cx * 15 + 15} Y {cy * 15}..{cy * 15 + 15} {s}: {n} pts max {mx:.3f}")
