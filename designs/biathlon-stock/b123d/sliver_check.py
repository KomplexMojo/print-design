"""Sliver gate (Darren 2026-12-12 rule): never make thin slivers, i.e. blades or feather edges of material that are
too thin to print or handle (a seam grazing a curve, a fill that runs out in a wedge).

For each printed part, casts a ray inward from every triangle (along the reversed normal) and measures how far it runs
through material: the local wall thickness. Triangles thinner than THIN_MM are grouped into connected regions; a
region whose area is over MIN_MM2 is a sliver. A region passes only if it lies inside a known exception listed in
sliver_baseline.json (a functional thin skin, e.g. a cap's snap bead), with no more area than listed (+25 %, +2 mm2).
Anything else new fails the gate. One exception (Darren 2026-12-31): a thin edge at the cut face of the harness or
bungee test print (at_cut_face); every stock part and the coupons stay strict.

    python3 sliver_check.py out/b1                     # gate: exit 1 on a new sliver
    python3 sliver_check.py out/b1 --report out/b1/slivers.md
    python3 sliver_check.py out/b1 --write-baseline    # only after Darren accepts every listed region
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import follow as FO  # noqa: E402
import print_export as PE  # noqa: E402

HERE = Path(__file__).resolve().parent
BASELINE = HERE / "sliver_baseline.json"
PARTS = ["main_body", "forestock", "rear_stock", "grip_guard", "standing_block", "hand_stop", "bungee_clamp", "fit_cradle", "fit_cradle_short",
         "test_harness", "test_bungee",
         "coupon_main_front", "coupon_main_rear", "coupon_fore_end", "coupon_rear_end"]          # test prints (fit/): checked against their parent part (print_export.PARENT)
THIN_MM = 0.8      # thinner than two 0.4 mm perimeters
MIN_MM2 = 4.0      # smaller regions are the last fraction of a mm at an ordinary acute edge
BAND_MM = 1.2      # narrower (area / length) is the thin rim along an ordinary edge of 35 degrees or more (0.8 / tan 35), not a blade
PAD_MM = 2.0


def thickness(m: trimesh.Trimesh):
    """Per triangle: is the wall behind it thinner than THIN_MM? A point half that far inside the part is closer to
    some other surface than to its own triangle exactly when the opposite wall is nearer than THIN_MM (a nearest-
    point query: casting rays through long parts was too slow). Returns ~2 x that distance (THIN_MM where thick)."""
    c, n = m.triangles_center, m.face_normals
    q = c - n * (THIN_MM / 2)
    t = np.full(len(c), THIN_MM)
    for i in range(0, len(c), 20000):
        _, d, tri = trimesh.proximity.closest_point(m, q[i:i + 20000])
        own = tri == np.arange(i, i + len(tri))
        thin = (~own) & (d < THIN_MM / 2 - 0.02)
        t[i:i + len(tri)][thin] = (THIN_MM / 2 + d[thin])
    return t


def regions(m: trimesh.Trimesh):
    t = thickness(m)
    idx = np.nonzero(t < THIN_MM - 1e-6)[0]
    if not len(idx):
        return []
    adj = m.face_adjacency
    keep = np.isin(adj[:, 0], idx) & np.isin(adj[:, 1], idx)
    out = []
    for g in trimesh.graph.connected_components(adj[keep], nodes=idx, min_len=1):
        g = np.asarray(sorted(g))
        area = float(m.area_faces[g].sum())
        pts = m.triangles[g].reshape(-1, 3)
        if area < MIN_MM2 or area / max(np.ptp(pts, axis=0).max(), 1e-6) < BAND_MM:
            continue
        out.append(dict(area_mm2=round(area, 1), min_mm=round(float(t[g].min()), 2),
                        box=[[round(float(v), 1) for v in pts.min(0)], [round(float(v), 1) for v in pts.max(0)]]))
    return out


def inside(r, b):
    lo, hi = np.array(b["box"][0]) - PAD_MM, np.array(b["box"][1]) + PAD_MM
    return (np.all(np.array(r["box"][0]) >= lo) and np.all(np.array(r["box"][1]) <= hi)
            and r["area_mm2"] <= b["area_mm2"] * 1.25 + 2)


def lettering(build: Path):
    """The marking deboss (name, club, serial) on the forestock: its letters change with every athlete and serial,
    and Darren accepted their thin rims as printed by Arachne + Detect thin walls (2026-12-12 card). A forestock
    region within the deboss depth, inside the marking band on the marking side, passes as lettering (template
    phase 2, 2026-12-12: a new serial must not need a new baseline entry)."""
    pj = build / "params.json"
    if not pj.exists():
        return None
    v = {n: r["value_mm"] for n, r in json.loads(pj.read_text())["params"].items()}
    if not all(k in v for k in ("mark_x0", "mark_x1", "mark_side", "mark_depth")):
        return None
    return v["mark_x0"] - 2, v["mark_x1"] + 2, v["mark_side"], v["mark_depth"]


def is_lettering(r, band):
    if band is None:
        return False
    x0, x1, side, depth = band
    lo, hi = r["box"]
    return (x0 <= lo[0] and hi[0] <= x1 and hi[2] - lo[2] <= depth + 0.05 and lo[2] * side > 25)


CUT_PARTS = {"test_harness": ("tp_harness_x0", "tp_harness_x1"), "test_bungee": ("tp_bungee_x0", "tp_bungee_x1")}
CUT_MM = 2.0       # a cut edge lies wholly this close to the cut; a thin wall running further into the piece is not one


def at_cut_face(r, name, v):
    """A thin edge left where the harness or bungee test print is cut out of the stock (Darren 2026-12-31, #108:
    accepted on these two test prints only; it may print rough). The parent part itself is still checked in full."""
    cuts = [v[k] for k in CUT_PARTS.get(name, ()) if v and k in v]
    return any(all(abs(corner[0] - c) <= CUT_MM for corner in r["box"]) for c in cuts)


def check(build: Path, baseline: dict):
    rows, ok = [], True
    band = lettering(build)
    fitted = FO.values(build)
    for name in PARTS:
        f = build / f"{name}.stl" if (build / f"{name}.stl").exists() else build / "fit" / f"{name}.stl"
        base = PE.PARENT.get(name, name)
        if not f.exists():
            continue
        for r in regions(trimesh.load(f)):
            hit = None
            for mv in FO.moves(fitted, base):                # the identity first; then the fit's displacements
                b = next((b for b in baseline.get(base, []) if inside(r, dict(b, box=FO.moved(b["box"], *mv)))), None)
                if b is not None:
                    hit = {"why": FO.note(b["why"], *mv)}
                    break
            if hit is None and base == "forestock" and is_lettering(r, band):
                hit = {"why": "marking lettering (deboss rims, Arachne; Darren 2026-12-12)"}
            if hit is None and at_cut_face(r, name, fitted):
                hit = {"why": "cut face of a test print, may print rough (Darren 2026-12-31)"}
            rows.append(dict(r, part=name, ok=hit is not None, why=hit["why"] if hit else "NEW: not in the baseline"))
            ok &= hit is not None
    return ok, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=Path)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--write-baseline", action="store_true")
    a = ap.parse_args()
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    ok, rows = check(a.build, base)
    if a.write_baseline:
        out = {}
        for r in rows:
            out.setdefault(r["part"], []).append(dict(box=r["box"], area_mm2=r["area_mm2"],
                                                      why=r["why"] if r["ok"] else "TODO: why Darren accepted it"))
        BASELINE.write_text(json.dumps(out, indent=1))
    new = sum(not r["ok"] for r in rows)
    lines = [f"# Sliver check ({a.build.name})", "",
             f"**{'PASS' if ok else 'FAIL'}**: {new} new sliver region(s) (walls under {THIN_MM} mm over {MIN_MM2} mm2).", "",
             "| part | area mm2 | thinnest mm | box X / Y / Z | status |", "|---|---|---|---|---|"]
    for r in rows:
        bx = " / ".join(f"{lo}..{hi}" for lo, hi in zip(*r["box"]))
        lines.append(f"| {r['part']} | {r['area_mm2']} | {r['min_mm']} | {bx} | {'ok: ' + r['why'] if r['ok'] else '**' + r['why'] + '**'} |")
    text = "\n".join(lines) + "\n"
    if a.report:
        a.report.write_text(text)
    print(text)
    sys.exit(0 if ok or a.write_baseline else 1)


if __name__ == "__main__":
    main()
