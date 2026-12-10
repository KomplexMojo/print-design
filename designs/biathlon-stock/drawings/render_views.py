"""Shaded orthographic markup views of each Option C part from the STL exports (no Fusion).

    python3 render_views.py ../exports/oc6 OUT_DIR

One PNG per part per view (front, right side, left side, back), light background, mm grid and
design-frame scales (X along the bore from the trigger, Y up from the bore, Z to the right).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import make_drawings as md

# (u axis, v axis, toward viewer, u label, v label, title)
VIEWS = {
    "side-right": ([1, 0, 0], [0, 1, 0], [0, 0, 1], "X (mm, from trigger, muzzle to the right)", "Y (mm, from bore)", "Right side"),
    "side-left": ([-1, 0, 0], [0, 1, 0], [0, 0, -1], "X (mm, from trigger, muzzle to the left)", "Y (mm, from bore)", "Left side"),
    "front": ([0, 0, -1], [0, 1, 0], [1, 0, 0], "Z (mm, shooter's right is to the left)", "Y (mm, from bore)", "Front (from the muzzle)"),
    "back": ([0, 0, 1], [0, 1, 0], [-1, 0, 0], "Z (mm, shooter's right is to the right)", "Y (mm, from bore)", "Back (from the butt)"),
}
LIGHT = np.array([0.35, 0.55, 0.75])
LIGHT /= np.linalg.norm(LIGHT)
BASE = np.array([0.80, 0.76, 0.68])  # warm grey, like the Fusion renders


def render(mesh, view, title, out, mag_side_note=""):
    u, v, d, ul, vl, vt = VIEWS[view]
    u, v, d = map(np.asarray, (u, v, d))
    V = mesh.vertices
    F = mesh.faces
    n = mesh.face_normals
    facing = n @ d > 0
    tri = V[F[facing]]
    nn = n[facing]
    P = np.stack([tri @ u, tri @ v], axis=-1)
    depth = (tri @ d).mean(axis=1)
    order = np.argsort(depth)
    # light fixed to the camera so every view reads the same
    cam = np.stack([u, v, d])
    ln = nn @ cam.T  # normal in camera frame
    shade = 0.35 + 0.65 * np.clip(ln @ LIGHT, 0, 1)
    cols = np.clip(BASE[None, :] * shade[:, None], 0, 1)
    pu, pv = P[..., 0], P[..., 1]
    w = pu.max() - pu.min()
    h = pv.max() - pv.min()
    pad = max(w, h) * 0.06 + 8
    fig_w = 16
    fig_h = max(6.0, min(16.0, fig_w * (h + 2 * pad) / (w + 2 * pad) + 1.2))
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=110)
    fig.patch.set_facecolor("#f7f7f4")
    ax.set_facecolor("#f7f7f4")
    pc = PolyCollection(P[order], facecolors=cols[order], edgecolors=cols[order], linewidths=0.15)
    ax.add_collection(pc)
    # crisp visible edges (hidden ones removed by ray test), same view key in make_drawings
    from matplotlib.collections import LineCollection
    segs = md.visible_edges(mesh, {"side-right": "right", "side-left": "left", "back": "rear"}.get(view, view), angle_deg=20)
    ax.add_collection(LineCollection(segs, colors="#2b2b2b", linewidths=0.7))
    ax.set_xlim(pu.min() - pad, pu.max() + pad)
    ax.set_ylim(pv.min() - pad, pv.max() + pad)
    ax.set_aspect("equal")
    # tick labels in design-frame values (axis may be flipped)
    sx = 1 if u.sum() > 0 else -1
    step = 10 if max(w, h) < 120 else 20 if max(w, h) < 400 else 50
    ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(step))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: f"{y + 0:g}"))
    ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(step))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{sx * x + 0:g}"))
    ax.grid(True, color="#d8d8d2", lw=0.6)
    ax.set_axisbelow(True)
    ax.axhline(0, color="#c33", lw=0.8, ls=(0, (8, 3, 1, 3)))
    ax.text(ax.get_xlim()[1], 1.5, "bore Y0 ", color="#c33", ha="right", va="bottom", fontsize=9)
    if view.startswith("side"):
        ax.axvline(0, color="#36c", lw=0.6, ls=":")
    ax.tick_params(labelsize=9, top=True, labeltop=True, right=True, labelright=True)
    ax.set_xlabel(ul, fontsize=10)
    ax.set_ylabel(vl, fontsize=10)
    for s in ax.spines.values():
        s.set_color("#999")
    ax.set_title(f"{title}  -  {vt}    (1 grid square = {step} mm){mag_side_note}", fontsize=13, pad=26)
    fig.tight_layout()
    fig.savefig(out, facecolor=fig.get_facecolor())
    plt.close(fig)


def main(exp, out):
    exp, out = Path(exp), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    names = {"main_body": "Main body", "forestock": "Forestock", "rear_stock": "Rear stock", "bungee_clamp": "Bungee clamp"}
    k = 0
    for n, t in names.items():
        m = trimesh.load(exp / f"{n}.stl", force="mesh")
        views = VIEWS if n != "bungee_clamp" else {"back": None, "side-right": None}
        for view in views:
            k += 1
            render(m, view, f"Option C oc6 - {t}", out / f"{n}-{view}.png")
    print(k, "images")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
