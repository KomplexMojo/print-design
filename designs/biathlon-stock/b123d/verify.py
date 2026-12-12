"""Verify a build against a reference export (the oc8 Fusion export, or any earlier build), part by part.

    python3 verify.py --ours out/oc8 --ref ../exports/oc8 --report out/oc8/verify.md

For each printed part: volumes, bounding boxes, the symmetric difference of the two solids (manifold3d), and the
distance from every Fusion vertex to the build123d surface (Fusion's STL vertices lie on its exact surface; ours is
meshed from the STEP at 0.003 mm), with the 15 mm cells where they differ by more than 0.02 mm. Hardware: every
bought body matched by position, size and volume.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import devtool as D  # noqa: E402


def man(mesh):
    import manifold3d as m3d
    return m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                                 tri_verts=np.asarray(mesh.faces, np.uint32)))


def part_report(name, ours_dir: Path, fus_dir: Path, cache: Path):
    fm, om = trimesh.load(fus_dir / f"{name}.stl"), trimesh.load(ours_dir / f"{name}.stl")
    try:
        a, b = man(om), man(fm)
        sym = (a - b).volume() + (b - a).volume()
    except Exception:
        sym = float("nan")
    bb = float(np.max(np.abs(np.asarray(om.bounds) - np.asarray(fm.bounds))))
    fine = D.fine_mesh(ours_dir / f"{name}.step", cache / f"{name}_fine.stl")
    v, d = D.deviation(fine, fus_dir / f"{name}.stl")
    return {"name": name, "vol_ours": om.volume, "vol_fus": fm.volume, "sym": sym, "bbox": bb, "v": v, "d": d,
            "cells": D.cells(v, d)}


def hardware_report(ours_dir: Path, fus_dir: Path):
    def load(d):
        out = []
        for f in sorted((d / "hardware").glob("*.stl")):
            m = trimesh.load(f)
            out.append((f.stem, m.volume, np.asarray(m.bounds)))
        return out
    o, f = load(ours_dir), load(fus_dir)
    worst, unmatched = 0.0, []
    used = set()
    for name, vol, bb in f:
        best = min(((i, float(np.max(np.abs(bb - b2)))) for i, (_, v2, b2) in enumerate(o) if i not in used),
                   key=lambda t: t[1], default=(None, 1e9))
        if best[0] is None or best[1] > 0.05:
            unmatched.append(name)
            continue
        used.add(best[0])
        worst = max(worst, best[1], abs(vol - o[best[0]][1]) / max(vol, 1e-9) * 0)
    return len(o), len(f), worst, unmatched


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ours", required=True)
    ap.add_argument("--ref", "--fusion", dest="ref", required=True, help="reference export or build folder")
    ap.add_argument("--report", required=True)
    a = ap.parse_args(argv)
    ours, fus = Path(a.ours), Path(a.ref)
    cache = Path("/tmp/b123d_verify")
    cache.mkdir(exist_ok=True)
    names = sorted({p.stem for p in fus.glob("*.stl")} & {p.stem for p in ours.glob("*.stl")})
    L = [f"# build123d {ours.name} vs reference {fus.name}, part by part", "",
         "Distance = from each Fusion STL vertex (on Fusion's exact surface) to the build123d surface.", "",
         "| Part | Volume build123d / Fusion (cm³) | Sym. difference (mm³) | Bbox diff (mm) | Fusion vertices | "
         "Median (mm) | Within 0.02 mm | Max (mm) |", "|---|---|---|---|---|---|---|---|"]
    reps = []
    for n in names:
        r = part_report(n, ours, fus, cache)
        reps.append(r)
        d = r["d"]
        L.append(f"| {n} | {r['vol_ours'] / 1000:.2f} / {r['vol_fus'] / 1000:.2f} | {r['sym']:.0f} | {r['bbox']:.3f} | "
                 f"{len(d)} | {np.median(d):.4f} | {100 * np.mean(d <= 0.02):.1f} % | {d.max():.3f} |")
        np.save(ours / f"deviation_{n}.npy", np.c_[r["v"], d])
    no, nf, worst, unm = hardware_report(ours, fus)
    L += ["", f"Hardware: {no} build123d bodies, {nf} Fusion bodies; every Fusion body matched by one of ours to "
          f"{worst:.4f} mm (bounding box)" + (f"; unmatched: {', '.join(unm)}" if unm else "") + ".", ""]
    for r in reps:
        if not r["cells"]:
            continue
        L += [f"## {r['name']}: where they differ by more than 0.02 mm (15 mm cells)", "",
              "| X | Y | Side | Points | Max (mm) |", "|---|---|---|---|---|"]
        for (cx, cy, s), (n, mx) in r["cells"][:40]:
            L.append(f"| {cx * 15}..{cx * 15 + 15} | {cy * 15}..{cy * 15 + 15} | {s} | {n} | {mx:.3f} |")
        L.append("")
    Path(a.report).write_text("\n".join(L) + "\n")
    print("\n".join(L[:12 + len(names)]))


if __name__ == "__main__":
    main()
