"""Printability gate (Darren 2026-12-11): every overhang must be 45 degrees or steeper in print orientation.

For each printed part, in its print_export orientation, finds the downward-facing surface flatter than 45 degrees
(not on the plate), groups it into connected regions and reports each region's area and its box in the design
frame (X forward, Y up, Z right). A region passes only if it lies inside a known exception listed in
overhang_baseline.json (locked geometry, accepted bridges, rounds), with no more area than listed (+10 %, +0.5 cm2).
A flat roof of at most 10 mm between walls on every side (a pocket's or counterbore's roof) is a short bridge and
passes; a ledge with a free edge never does. A region whose faces look into the part itself or another part of the assembled stock within 40 mm (internal,
mating or tucked-away faces, e.g. pockets and the inside of the trigger opening) passes too: Darren 2026-12-11, support
marks are fine where they are not seen, so geometry and orientation are not bent to avoid them. A region wholly within 1.5 mm of the plate (the lower part of a <= 4 mm round on a bottom
edge, first layers) is not counted. Anything else new fails the build gate, so a design change cannot
quietly add supports.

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
import follow as FO  # noqa: E402

BASELINE = HERE / "overhang_baseline.json"
LIMIT_DEG = 44.5         # 45 degree faces pass (0.5 degree for mesh facets)
MIN_CM2 = 0.3            # smaller regions are noise (mesh facets on rounds)
PAD_MM = 3.0
BRIDGE_MM = 10     # Bambu Studio default max bridge length
FLAT_DEG = 3       # a bridge roof is flat to within this
BED_MM = 1.5       # a region wholly this close to the plate is the lower part of a bottom edge round of r <= 4
                   # (its 45 degree point is 1.17 up): first layers, prints without support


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
    edge_faces = {}
    for fi, f in enumerate(t.faces):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            edge_faces.setdefault((min(a, b), max(a, b)), []).append(fi)
    for g in groups:
        g = np.asarray(g)
        area = float(m.area_faces[g].sum()) / 100.0
        if area < MIN_CM2 or t.triangles[g][:, :, 2].max() < zmin + BED_MM:
            continue
        pts = m.triangles[g].reshape(-1, 3)              # design frame (untransformed mesh)
        lo, hi = pts.min(0), pts.max(0)
        r = {"area_cm2": round(area, 2), "box": [[round(float(v), 1) for v in lo], [round(float(v), 1) for v in hi]]}
        r["_faces"] = g
        span = short_bridge(t, g, edge_faces)
        if span is not None:
            r["bridge_mm"] = round(span, 1)
        out.append(r)
    del sub
    return sorted(out, key=lambda r: -r["area_cm2"])


def short_bridge(t, g, edge_faces):
    """A flat roof whose outer edge meets walls that stand below it on every side (a pocket's or counterbore's roof,
    holes through it allowed) and spans at most BRIDGE_MM across: the slicer bridges it from wall to wall (Bambu
    Studio's default max bridge length is 10 mm). Returns the span, or None if it is not such a bridge."""
    if (t.face_normals[g][:, 2] > -math.cos(math.radians(FLAT_DEG))).any():
        return None
    tri = t.triangles[g].reshape(-1, 3)
    lo, hi = tri.min(0), tri.max(0)
    span = float(min(hi[0] - lo[0], hi[1] - lo[1]))
    if span > BRIDGE_MM:
        return None
    gs = set(g.tolist())
    for fi in g:
        f = t.faces[fi]
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            nb = [x for x in edge_faces.get((min(a, b), max(a, b)), []) if x != fi]
            if not nb or nb[0] in gs:
                continue
            mid = (t.vertices[a] + t.vertices[b]) / 2
            if t.triangles[nb[0]][:, 2].min() < mid[2] - 0.05 or t.face_normals[nb[0]][2] > 0.3:
                continue                                    # a wall below the roof, or a top face with material under it
            inner = all(lo[i] + 0.5 < mid[i] < hi[i] - 0.5 for i in (0, 1))
            if not inner:
                return None                                 # a free outer edge: a ledge, not a bridge
    return span


HIDE_MM = 40.0     # Darren 2026-12-11: support marks are fine on internal or less visible faces
HIDE_FRAC = 0.8


def hidden(m, g, others):
    """True if the region faces into the part itself or another part of the assembled stock: rays from its faces
    along their (design frame) normals hit material within HIDE_MM. Such a face is internal or tucked away (a pocket,
    a mating face, the inside of the trigger opening), so support there is accepted (Darren 2026-12-11)."""
    c = m.triangles_center[g] + m.face_normals[g] * 0.05
    d = m.face_normals[g]
    if len(c) > 400:
        idx = np.linspace(0, len(c) - 1, 400).astype(int)
        c, d = c[idx], d[idx]
    hit = np.zeros(len(c), bool)
    for o in [m] + others:
        loc, ri, _ = o.ray.intersects_location(c, d, multiple_hits=False)
        if len(ri):
            near = np.linalg.norm(loc - c[ri], axis=1) < HIDE_MM
            hit[ri[near]] = True
    return hit.mean() >= HIDE_FRAC


def inside(r, b):
    (lo, hi), (blo, bhi) = r["box"], b["box"]
    return all(blo[i] - PAD_MM <= lo[i] and hi[i] <= bhi[i] + PAD_MM for i in range(3))


def check(build: Path, baseline: dict):
    res = {}
    fitted = FO.values(build)
    meshes = {n: trimesh.load(build / f"{n}.stl") for n in PE.MATERIAL if n != "bolt_caps" and (build / f"{n}.stl").exists()}
    # the cradles print alone; a test print's faces are hidden or not as on its parent part (print_export.PARENT)
    others = lambda name: [] if name.startswith("fit_cradle") else [v for k, v in meshes.items() if k != PE.PARENT.get(name, name)]
    for name in PE.MATERIAL:
        if name == "bolt_caps":
            continue
        src = PE.source(build, name)
        if not src.exists():
            continue
        m = trimesh.load(src)
        T, how = PE.orientation(name, m, PE.face_side(build))
        base = PE.PARENT.get(name, name)                    # a test print is checked against its parent's baseline
        known = baseline.get(base, [])
        rows = []
        for r in regions(m, T):
            hit = None
            for mv in FO.moves(fitted, base):                # the identity first; then the fit's displacements
                b = next((b for b in known if inside(r, dict(b, box=FO.moved(b["box"], *mv)))
                          and r["area_cm2"] <= b["area_cm2"] * 1.1 + 0.5), None)
                if b is not None:
                    hit = {"why": FO.note(b["why"], *mv)}
                    break
            if hit is None and "bridge_mm" in r:
                hit = {"why": f"short bridge, {r['bridge_mm']:g} mm wall to wall (<= {BRIDGE_MM:g})"}
            if hit is None and hidden(m, r["_faces"], others(name)):
                hit = {"why": f"hidden face (internal or facing other material within {HIDE_MM:g} mm): support OK"}
            r = {k: v for k, v in r.items() if k != "_faces"}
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
