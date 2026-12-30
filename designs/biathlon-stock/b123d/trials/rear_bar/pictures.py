"""Pictures of a rear bar test design next to b1 (issue #129).   python3 trials/rear_bar/pictures.py rb1  -> out/rb1/compare.png"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path[:0] = [str(LIVE), str(HERE)]

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import trimesh  # noqa: E402

import fea_check as F  # noqa: E402

OLD, NEW, BAR = "#9a9a9a", "#0b5fa5", "#d9822b"


def draw(ax, mesh, normal, at, axes, **kw):
    s = mesh.section(normal, at)
    for i, d in enumerate(s.discrete if s is not None else []):
        ax.plot(d[:, axes[0]], d[:, axes[1]], label=kw.get("label") if i == 0 else None, **{k: v for k, v in kw.items() if k != "label"})


def main():
    new, old = HERE / "out" / sys.argv[1], LIVE / "out" / "b1"
    fig, (a, b) = plt.subplots(1, 2, figsize=(17, 7.5), gridspec_kw={"width_ratios": [3.1, 1]})
    for build, col, lw, lab in ((old, OLD, 1.4, "b1, now"), (new, NEW, 2.0, "test design")):
        P = F.Params(build)
        js = P.ev("rear_split")
        for i, part in enumerate(("rear_stock", "main_body")):
            m = trimesh.load(build / f"{part}.stl")
            draw(a, m, [0, 0, 1], [0, 0, 0.01], (0, 1), color=col, lw=lw, label=lab if i == 0 else None)
            if part == "main_body":
                draw(b, m, [1, 0, 0], [js + 2, 0, 0], (2, 1), color=col, lw=lw)
        a.annotate(f"joint face X {js:.0f}", (js, -17), (js + 12, 12) if build == old else (js - 12, 24), color=col, fontsize=11, ha="left" if build == old else "right",
                   arrowprops=dict(arrowstyle="-", color=col))
    P = F.Params(new)
    x0, x1, y = P.ev("oc_rb_x0"), P.ev("oc_rb_x1"), P.ev("oc_rb_y")
    a.add_patch(plt.Rectangle((x0, y - 10), x1 - x0, 20, color=BAR, alpha=0.35, lw=0))
    a.text((x0 + x1) / 2, y, "solid bar", ha="center", va="center", fontsize=11)
    b.add_patch(plt.Polygon([(-8.2, y - 10), (8.2, y - 10), (10, y - 8.2), (10, y + 8.2), (8.2, y + 10), (-8.2, y + 10), (-10, y + 8.2),
                             (-10, y - 8.2)], color=BAR, alpha=0.35, lw=0))
    a.set_xlim(-465, -55), a.set_title("Side view, cut along the middle (mm)", fontsize=12), a.legend(loc="upper right", fontsize=11, frameon=False)
    b.set_title("Main body at the joint face", fontsize=12)
    for x in (a, b):
        x.set_aspect("equal"), x.grid(alpha=0.25), x.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(new / "compare.png", dpi=110)


if __name__ == "__main__":
    main()
