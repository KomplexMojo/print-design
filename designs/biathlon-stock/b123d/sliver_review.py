"""Review aid for the sliver gate (Darren 2026-12-12): no geometry changes.

Writes, for the regions sliver_check.py finds in a build:
- <build>/review/thin_spots.png   contact sheet, one numbered tile per region, thin faces in red
- <build>/review/thin_spots.step  one red marker box per region; view.py shows it as its own "thin_spots" layer
- <build>/review/thin_spots.md    the numbered list (part, box, area, thinnest wall, baseline note)

    python3 sliver_review.py out/b1
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render  # noqa: E402
import sliver_check as S  # noqa: E402

PAD = 15.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=Path)
    a = ap.parse_args()
    out = a.build / "review"
    out.mkdir(exist_ok=True)
    base = json.loads(S.BASELINE.read_text()) if S.BASELINE.exists() else {}
    tiles, rows = [], []
    for name in S.PARTS:
        f = a.build / f"{name}.stl"
        if not f.exists():
            continue
        m = trimesh.load(f)
        t = S.thickness(m)
        thin = t < S.THIN_MM - 1e-6
        for r in S.regions(m):
            k = len(rows) + 1
            hit = next((b for b in base.get(name, []) if S.inside(r, b)), None)
            rows.append(dict(r, n=k, part=name, why=hit["why"] if hit else "NEW"))
            lo, hi = np.array(r["box"][0]) - PAD, np.array(r["box"][1]) + PAD
            v = m.triangles                                     # whole triangles inside the box (no long slivers)
            sel = np.all((v >= lo) & (v <= hi), axis=(1, 2))
            sub = m.submesh([np.nonzero(sel)[0]], append=True)
            col = np.tile([0.78, 0.74, 0.66], (len(sub.faces), 1))
            col[thin[sel]] = [0.85, 0.1, 0.1]
            png = out / f"spot_{k:02d}.png"
            # look at the spot from the side its thin faces face
            nrm = m.face_normals[thin & sel].mean(0) if (thin & sel).any() else np.array([0, 1, 0])
            azim = math.degrees(math.atan2(nrm[0], nrm[2])) - 90
            elev = max(-60, min(60, math.degrees(math.asin(max(-1, min(1, nrm[1] / (np.linalg.norm(nrm) or 1)))))))
            render.draw(sub, png, "", elev, azim, width=600, colors=col)
            tiles.append((k, name, r, png))
    # contact sheet
    cols = 4
    rws = max(1, math.ceil(len(tiles) / cols))
    fig, axs = plt.subplots(rws, cols, figsize=(cols * 5, rws * 5.2))
    for ax in np.ravel(axs):
        ax.axis("off")
    for ax, (k, name, r, png) in zip(np.ravel(axs), tiles):
        ax.imshow(plt.imread(png))
        (x0, y0, z0), (x1, y1, z1) = r["box"]
        ax.set_title(f"#{k} {name}\nX {x0:.0f}..{x1:.0f}  Y {y0:.0f}..{y1:.0f}  Z {z0:.0f}..{z1:.0f}\n"
                     f"{r['area_mm2']} mm2, thinnest {r['min_mm']} mm", fontsize=9)
    fig.suptitle(f"Thin spots (walls under {S.THIN_MM} mm, red) in build {a.build.name}: review aid, geometry unchanged",
                 fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(out / "thin_spots.png", dpi=90)
    # marker boxes for the viewer
    import build123d as bd
    marks = []
    for r in rows:
        (x0, y0, z0), (x1, y1, z1) = r["box"]
        bx = bd.Box(x1 - x0 + 3, y1 - y0 + 3, z1 - z0 + 3).moved(bd.Location(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))
        bx.label = f"thin_spot_{r['n']:02d}_{r['part']}"
        bx.color = bd.Color(0.9, 0.1, 0.1)
        marks.append(bx)
    if marks:
        comp = bd.Compound(children=marks)
        comp.label = "thin_spots"
        bd.export_step(comp, str(out / "thin_spots.step"))
    lines = ["# Thin spots for review", "", f"Walls under {S.THIN_MM} mm forming a blade (sliver_check.py). Image: "
             "`thin_spots.png`; viewer layer `thin_spots` (red boxes).", "",
             "| # | part | box X / Y / Z | area mm2 | thinnest mm | status |", "|---|---|---|---|---|---|"]
    for r in rows:
        bx = " / ".join(f"{lo}..{hi}" for lo, hi in zip(*r["box"]))
        lines.append(f"| {r['n']} | {r['part']} | {bx} | {r['area_mm2']} | {r['min_mm']} | {r['why']} |")
    (out / "thin_spots.md").write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} regions -> {out}")


if __name__ == "__main__":
    main()
