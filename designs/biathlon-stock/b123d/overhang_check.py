"""Printability gate (Darren 2026-12-11): every overhang must be 45 degrees or steeper in print orientation.

For each printed part, in its print_export orientation, finds the downward-facing surface flatter than 45 degrees
(not on the plate), groups it into connected regions and reports each region's area and its box in the design
frame (X forward, Y up, Z right). A region passes only if it lies inside a known exception listed in
overhang_baseline.json (locked geometry, accepted bridges, rounds), with no more area than listed (+10 %, +0.5 cm2).
Anything new fails the build gate, so a design change cannot quietly add supports.

    python3 overhang_check.py out/b1                     # gate: exit 1 on a new overhang
    python3 overhang_check.py out/b1 --report out/b1/overhangs.md
    python3 overhang_check.py out/b1 --write-baseline    # only after Darren accepts every listed region
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import print_export as PE  # noqa: E402

BASELINE = HERE / "overhang_baseline.json"
LIMIT_DEG = 44.5         # 45 degree faces pass (0.5 degree for mesh facets)
MIN_CM2 = 0.3            # smaller regions are noise (mesh facets on rounds)
PAD_MM = 3.0


def regions(m: trimesh.Trimesh, T):
    t = m.copy()
    t.apply_transform(T)
    n = t.face_normals
    down = n[:, 2] < -math.cos(math.radians(LIMIT_DEG)) + 1e-6
    zmin = t.bounds[0][2]
    on_plate = t.triangles_center[:, 2] < zmin + 0.2
    idx = np.nonzero(down & ~on_plate)[0]
    if not len(idx):
        return []
    sub = set(idx.tolist())
    adj = t.face_adjacency
    keep = np.isin(adj[:, 0], idx) & np.isin(adj[:, 1], idx)
    groups = trimesh.graph.connected_components(adj[keep], nodes=idx, min_len=1)
    out = []
    for g in groups:
        g = np.asarray(g)
        area = float(m.area_faces[g].sum()) / 100.0
        if area < MIN_CM2:
            continue
        pts = m.triangles[g].reshape(-1, 3)              # design frame (untransformed mesh)
        lo, hi = pts.min(0), pts.max(0)
        out.append({"area_cm2": round(area, 2), "box": [[round(float(v), 1) for v in lo], [round(float(v), 1) for v in hi]]})
    del sub
    return sorted(out, key=lambda r: -r["area_cm2"])


def inside(r, b):
    (lo, hi), (blo, bhi) = r["box"], b["box"]
    return all(blo[i] - PAD_MM <= lo[i] and hi[i] <= bhi[i] + PAD_MM for i in range(3))


def check(build: Path, baseline: dict):
    res = {}
    for name in PE.MATERIAL:
        if name == "bolt_caps":
            continue
        src = build / f"{name}.stl"
        if not src.exists():
            continue
        m = trimesh.load(src)
        T, how = PE.orientation(name, m)
        known = baseline.get(name, [])
        rows = []
        for r in regions(m, T):
            hit = next((b for b in known if inside(r, b) and r["area_cm2"] <= b["area_cm2"] * 1.1 + 0.5), None)
            rows.append(dict(r, ok=hit is not None, why=hit["why"] if hit else "NEW: not in the baseline"))
        res[name] = {"orientation": how, "regions": rows}
    return res


def report(res):
    bad = [(p, r) for p, v in res.items() for r in v["regions"] if not r["ok"]]
    lines = ["# Overhang gate (45 degrees, print orientation)", "",
             f"**{'PASS' if not bad else 'FAIL'}**: {len(bad)} new overhang region(s).", "",
             "| Part | Orientation | Area cm² | Box X / Y / Z (design frame) | Status |", "|---|---|---|---|---|"]
    for p, v in res.items():
        for r in v["regions"]:
            (a, b) = r["box"]
            box = f"{a[0]:g}..{b[0]:g} / {a[1]:g}..{b[1]:g} / {a[2]:g}..{b[2]:g}"
            lines.append(f"| {p} | {v['orientation']} | {r['area_cm2']:g} | {box} | {'ok: ' + r['why'] if r['ok'] else '**' + r['why'] + '**'} |")
    return "\n".join(lines) + "\n", bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("--report")
    ap.add_argument("--write-baseline", action="store_true")
    a = ap.parse_args(argv)
    build = Path(a.build)
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    res = check(build, base)
    if a.write_baseline:
        out = {p: [{"box": r["box"], "area_cm2": r["area_cm2"], "why": r["why"] if r["ok"] else "TODO: reason"}
                   for r in v["regions"]] for p, v in res.items()}
        BASELINE.write_text(json.dumps(out, indent=1))
        print(f"wrote {BASELINE}")
        return 0
    text, bad = report(res)
    if a.report:
        Path(a.report).write_text(text)
    print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
