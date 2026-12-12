"""Shaded views of the build123d heart, and a deviation map against the Fusion export (matplotlib, no GUI).

    python3 render.py out/oc8            # reads out/oc8/main_body.stl (+ fusion_vertex_deviation.npy if fidelity ran)
    python3 render.py out/b1 --stock     # views/10..15: whole stock, flat-shaded check views
    python3 render.py out/b1 --image     # render/stock_iso_left.png + stock_iso_right.png: shaded image of the stock
    python3 render.py out/b1 --image --all   # full render: left, right, top, bottom, front, back, iso left, iso right

--image --all is the full render. It runs only as part of the drive export, when Darren says yes to the export prompt
(auto_export.py calls it; Darren 2026-12-12), never per change. Nothing is posted in replies unless he asks.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

HERE = Path(__file__).resolve().parent

# (file, title, elevation, azimuth, zoom box or None); frame X forward, Y up, Z right -> plotted as (X, Z, Y)
VIEWS = [
    ("01_left_side.png", "Left side (bolt side)", 0, -90, None),
    ("02_right_side.png", "Right side", 0, 90, None),
    ("03_top_inlet.png", "Top: action inlet, mag well, trigger pocket", 90, -90, None),
    ("04_bottom.png", "Bottom", -90, -90, None),
    ("05_iso_left_above.png", "Iso, left above", 28, -125, None),
    ("06_iso_right_below.png", "Iso, right below", -25, 55, None),
    ("07_inlet_closeup.png", "Action inlet close-up, cut at Y -40 (iso, bolt side)", 40, -115, ((-110, 142), (-40, 5), (-26, 26))),
]


def shade(mesh, elev, azim):
    n = mesh.face_normals
    el, az = np.radians(elev), np.radians(azim)
    view = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])     # plot axes (X, Z, Y)
    light = view + np.array([0.3, -0.2, 0.6])
    light /= np.linalg.norm(light)
    nn = n[:, [0, 2, 1]]
    lam = np.clip(nn @ light, 0, 1)
    c = 0.35 + 0.6 * lam
    return np.c_[c * 0.80, c * 0.78, c * 0.72, np.ones_like(c)]


def _rotation(elev, azim):
    """Camera rotation for plot axes (X, Z, Y): looking from azimuth/elevation like matplotlib's view_init."""
    el, az = np.radians(elev), np.radians(azim)
    view = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])        # toward the camera
    up = np.array([0.0, 0.0, 1.0]) if abs(np.sin(el)) < 0.99 else np.array([-np.sin(az), np.cos(az), 0.0]) * np.sign(np.sin(el))
    right = np.cross(up, view)
    right /= np.linalg.norm(right)
    up = np.cross(view, right)
    return np.stack([right, up, view])


def draw(mesh, path, title, elev, azim, box=None, width=1800, colors=None):
    """Z-buffered software render (matplotlib's own 3D sorts whole triangles and shows the wrong ones in front)."""
    m = mesh
    R = _rotation(elev, azim)
    P = m.vertices[:, [0, 2, 1]] @ R.T                      # screen x, screen y, depth (toward camera)
    lo, hi = P.min(0), P.max(0)
    pad = 0.04 * (hi[:2] - lo[:2]).max()
    sc = (width - 1) / ((hi[0] - lo[0]) + 2 * pad)
    W, H = width, int(((hi[1] - lo[1]) + 2 * pad) * sc) + 1
    px = (P[:, 0] - lo[0] + pad) * sc
    py = (hi[1] + pad - P[:, 1]) * sc
    zb = np.full((H, W), -np.inf)
    img = np.ones((H, W, 3))
    n = m.face_normals[:, [0, 2, 1]] @ R.T
    light = np.array([-0.35, 0.55, 0.75])
    light /= np.linalg.norm(light)
    lam = np.abs(n @ light)
    col = 0.30 + 0.62 * lam
    base = np.array([0.80, 0.78, 0.71])
    bases = colors if colors is not None else np.tile(base, (len(m.faces), 1))
    for f, c, base in zip(m.faces, col, bases):
        xs, ys, zs = px[f], py[f], P[f, 2]
        x0_, x1_ = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), W - 1)
        y0_, y1_ = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), H - 1)
        if x1_ < x0_ or y1_ < y0_:
            continue
        gx, gy = np.meshgrid(np.arange(x0_, x1_ + 1) + 0.5, np.arange(y0_, y1_ + 1) + 0.5)
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-12:
            continue
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        if not inside.any():
            continue
        z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
        sub = zb[y0_:y1_ + 1, x0_:x1_ + 1]
        upd = inside & (z > sub)
        sub[upd] = z[upd]
        img[y0_:y1_ + 1, x0_:x1_ + 1][upd] = base * c
    # outline: darken pixels where depth jumps (silhouettes and creases)
    z = np.where(np.isfinite(zb), zb, np.nan)
    edge = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a_ = z[: H - dy, : W - dx]
        b_ = z[dy:, dx:]
        jump = (np.isnan(a_) != np.isnan(b_)) | (np.abs(a_ - b_) > 2.0 / 1)
        edge[: H - dy, : W - dx] |= np.nan_to_num(jump, nan=0).astype(bool)
    img[edge] = img[edge] * 0.35
    fig = plt.figure(figsize=(W / 150, H / 150 + 0.4), dpi=150)
    ax = fig.add_axes([0, 0, 1, H / (H + 60)])
    ax.imshow(img, interpolation="antialiased")
    ax.set_axis_off()
    fig.suptitle(title, y=0.995, fontsize=10)
    fig.savefig(path)
    plt.close(fig)


def deviation_map(fusion_stl, dev, path):
    v = trimesh.load(fusion_stl).vertices
    fig, axs = plt.subplots(2, 1, figsize=(16, 9), dpi=110)
    for ax, side, title in ((axs[0], v[:, 2] < 0, "left half (Z < 0)"), (axs[1], v[:, 2] >= 0, "right half (Z ≥ 0)")):
        q, d = v[side], dev[side]
        order = np.argsort(d)
        sc = ax.scatter(q[order, 0], q[order, 1], c=np.clip(d[order], 0, 1.5), cmap="viridis", s=6, vmin=0, vmax=1.5)
        ax.set_aspect("equal")
        ax.set_title(f"Fusion oc8 vertices coloured by distance to the build123d surface (mm), side view, {title}")
        ax.set_xlabel("X (mm, 0 = trigger)")
        ax.set_ylabel("Y (mm, 0 = bore)")
        fig.colorbar(sc, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(out_dir, fusion_stl=None):
    out = Path(out_dir)
    import build123d as bd
    sys.path.insert(0, str(HERE))
    import kernel as K
    rm = out / "views" / "_render.stl"
    (out / "views").mkdir(exist_ok=True)
    K.export_stl(bd.import_step(str(out / "main_body.step")), rm, tol=0.03, ang=0.2, max_edge=None)
    mesh = trimesh.load(rm)
    (out / "views").mkdir(exist_ok=True)
    solid = bd.import_step(str(out / "main_body.step"))
    for f, title, el, az, box in VIEWS:
        m = mesh
        if box:      # clip the solid itself, so no long triangle pokes out of the close-up
            (x0, x1), (y0, y1), (z0, z1) = box
            part = solid & K.box(x0, x1, y0, y1, z0, z1)
            K.export_stl(K.one(part), rm, tol=0.02, ang=0.15, max_edge=None)
            m = trimesh.load(rm)
        draw(m, out / "views" / f, f"build123d heart: {title}", el, az)
    dev = out / "fusion_vertex_deviation.npy"
    if dev.exists():
        deviation_map(fusion_stl or (HERE.parent / "exports" / "oc8" / "main_body.stl"), np.load(dev), out / "views" / "08_deviation_map.png")
    rm.unlink()


STOCK_VIEWS = [
    ("10_stock_left.png", "Whole stock, left side (bolt side)", 0, -90),
    ("11_stock_right.png", "Whole stock, right side", 0, 90),
    ("12_stock_top.png", "Whole stock, top", 90, -90),
    ("13_stock_bottom.png", "Whole stock, bottom", -90, -90),
    ("14_stock_iso_left.png", "Whole stock, iso left above", 28, -125),
    ("15_stock_iso_right_below.png", "Whole stock, iso right below", -25, 55),
]
PART_COLORS = {"main_body": (0.80, 0.78, 0.71), "forestock": (0.62, 0.72, 0.80), "rear_stock": (0.74, 0.80, 0.64),
               "hand_stop": (0.86, 0.66, 0.52), "grip_guard": (0.80, 0.70, 0.55), "standing_block": (0.72, 0.62, 0.50), "bungee_clamp": (0.70, 0.62, 0.80),
               "bolt_caps": (0.55, 0.55, 0.55),
               "beams": (0.82, 0.82, 0.86)}


def stock_views(out_dir):
    """Every printed part plus the aluminium beams, one colour per part."""
    import build123d as bd
    sys.path.insert(0, str(HERE))
    import kernel as K
    out = Path(out_dir)
    (out / "views").mkdir(exist_ok=True)
    tmp = out / "views" / "_part.stl"
    meshes, cols = [], []
    srcs = [(n, out / f"{n}.step") for n in PART_COLORS if (out / f"{n}.step").exists()]
    srcs += [("beams", f) for f in sorted((out / "hardware").glob("hardware_beams*.stl"))]
    for name, f in srcs:
        if f.suffix == ".stl":
            m = trimesh.load(f)
        else:
            K.export_stl(bd.import_step(str(f)), tmp, tol=0.08, ang=0.3, max_edge=None, watertight=False)
            m = trimesh.load(tmp)
        meshes.append(m)
        cols.append(np.tile(PART_COLORS[name], (len(m.faces), 1)))
    tmp.unlink(missing_ok=True)
    mesh = trimesh.util.concatenate(meshes)
    colors = np.vstack(cols)
    for f, title, el, az in STOCK_VIEWS:
        draw(mesh, out / "views" / f, f"build123d {out.name}: {title}", el, az, width=2400, colors=colors)



# ---------------------------------------------------------------- shaded image of the completed stock (--image)
# (file, elevation, azimuth); same camera convention as VIEWS, plot axes (X, Z, Y)
IMAGE_VIEWS = {
    "left": ("stock_left.png", 0, -90),            # from -Z, the shooter's left
    "right": ("stock_right.png", 0, 90),           # from +Z, the shooter's right
    "top": ("stock_top.png", 90, -90),
    "bottom": ("stock_bottom.png", -90, -90),
    "front": ("stock_front.png", 0, 0),            # from +X, the muzzle end
    "back": ("stock_back.png", 0, 180),            # from -X, the butt end
    "iso_left": ("stock_iso_left.png", 22, -128),
    "iso_right": ("stock_iso_right.png", 22, 128),
}
IMAGE_DEFAULT = ("iso_left", "iso_right")
IMAGE_ALL = tuple(IMAGE_VIEWS)                     # the full render, made by the drive export (Darren 2026-12-12)
SPECULAR = {"beams": (0.55, 60.0), "bolt_caps": (0.35, 40.0)}      # (strength, shininess); printed parts below
PRINT_SPEC = (0.18, 24.0)                                           # satin print surface


def _stock_meshes(out, tol=0.04):
    """Each printed part (STEP) plus the beams (STL), smooth-shaded with creases kept: (mesh, colour, spec)."""
    import build123d as bd
    sys.path.insert(0, str(HERE))
    import kernel as K
    tmp = out / "render" / "_part.stl"
    srcs = [(n, out / f"{n}.step") for n in PART_COLORS if (out / f"{n}.step").exists()]
    srcs += [("beams", f) for f in sorted((out / "hardware").glob("hardware_beams*.stl"))]
    if not srcs:
        raise SystemExit(f"no part STEP files in {out}: run stock.py --out {out} first")
    parts = []
    for name, f in srcs:
        if f.suffix == ".stl":
            m = trimesh.load(f)
        else:
            K.export_stl(bd.import_step(str(f)), tmp, tol=tol, ang=0.15, max_edge=None, watertight=False)
            m = trimesh.load(tmp)
        m.merge_vertices()
        m = m.smooth_shaded                                   # splits vertices at creases, smooth elsewhere
        parts.append((m, PART_COLORS[name], SPECULAR.get(name, PRINT_SPEC)))
    tmp.unlink(missing_ok=True)
    return parts


def shaded_image(parts, path, elev, azim, width=2400, ss=2):
    """Z-buffered render with per-pixel smooth normals, key/fill/rim light, satin highlights, a soft ground
    shadow and an outline, supersampled ss x for anti-aliasing (numpy + PIL only)."""
    from PIL import Image, ImageDraw, ImageFilter
    R = _rotation(elev, azim)
    V = np.vstack([m.vertices for m, _, _ in parts])[:, [0, 2, 1]]          # plot axes (X, Z, Y)
    N = np.vstack([m.vertex_normals for m, _, _ in parts])[:, [0, 2, 1]]
    F, off = [], 0
    for m, _, _ in parts:
        F.append(m.faces + off)
        off += len(m.vertices)
    F = np.vstack(F)
    base = np.vstack([np.tile(c, (len(m.faces), 1)) for m, c, _ in parts])
    spec = np.vstack([np.tile(s, (len(m.faces), 1)) for m, _, s in parts])
    # soft shadow on a floor under the stock: vertices dropped straight down, slightly toward the back
    floor = V[:, 2].min() - 4.0
    S = V.copy()
    S[:, 0] += 0.05 * (V[:, 2] - floor)
    S[:, 1] += 0.08 * (V[:, 2] - floor)
    S[:, 2] = floor
    P, PS = V @ R.T, S @ R.T                                  # screen x, screen y, depth toward camera
    both = np.vstack([P, PS])
    lo, hi = both.min(0), both.max(0)
    pad = 0.05 * (hi[:2] - lo[:2]).max()
    W = width * ss
    sc = (W - 1) / ((hi[0] - lo[0]) + 2 * pad)
    H = int(((hi[1] - lo[1]) + 2 * pad) * sc) + 1
    to_px = lambda Q: np.c_[(Q[:, 0] - lo[0] + pad) * sc, (hi[1] + pad - Q[:, 1]) * sc]
    px, sp = to_px(P), to_px(PS)
    zb = np.full((H, W), -np.inf)
    fid = np.full((H, W), -1, np.int64)
    b0, b1 = np.zeros((H, W)), np.zeros((H, W))
    for i, f in enumerate(F):
        xs, ys, zs = px[f, 0], px[f, 1], P[f, 2]
        x0_, x1_ = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), W - 1)
        y0_, y1_ = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), H - 1)
        if x1_ < x0_ or y1_ < y0_:
            continue
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0_, x1_ + 1) + 0.5, np.arange(y0_, y1_ + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        inside = (w0 >= -1e-9) & (w1 >= -1e-9) & (w0 + w1 <= 1 + 1e-9)
        if not inside.any():
            continue
        z = w0 * zs[0] + w1 * zs[1] + (1 - w0 - w1) * zs[2]
        sl = np.s_[y0_:y1_ + 1, x0_:x1_ + 1]
        upd = inside & (z > zb[sl])
        zb[sl][upd] = z[upd]
        fid[sl][upd] = i
        b0[sl][upd], b1[sl][upd] = w0[upd], w1[upd]
    # background: soft vertical gradient, then the blurred shadow footprint
    t = np.linspace(0, 1, H)[:, None, None]
    img = (np.array([0.97, 0.97, 0.98]) * (1 - t) + np.array([0.86, 0.87, 0.89]) * t) * np.ones((1, W, 1))
    mask = Image.new("L", (W, H), 0)
    draw_ = ImageDraw.Draw(mask)
    for f in F[::2] if len(F) > 400_000 else F:           # footprint only; every other face is plenty when dense
        draw_.polygon([tuple(sp[j]) for j in f], fill=255)
    mask = np.asarray(mask.filter(ImageFilter.GaussianBlur(radius=18 * ss)), float) / 255.0
    img *= (1 - 0.32 * mask)[..., None]
    # surface shading at every covered pixel
    hit = fid >= 0
    fi, w0, w1 = fid[hit], b0[hit], b1[hit]
    tri = F[fi]
    n = N[tri[:, 0]] * w0[:, None] + N[tri[:, 1]] * w1[:, None] + N[tri[:, 2]] * (1 - w0 - w1)[:, None]
    n = n @ R.T
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    n[n[:, 2] < 0] *= -1                                       # two-sided
    unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
    key, fill = unit([-0.45, 0.65, 0.62]), unit([0.70, -0.05, 0.55])
    half = unit(key + np.array([0.0, 0.0, 1.0]))
    amb = 0.22 + 0.10 * n[:, 1]                                # sky above, floor below
    dif = 0.68 * np.clip(n @ key, 0, None) + 0.20 * np.clip(n @ fill, 0, None)
    rim = 0.18 * (1 - np.clip(n[:, 2], 0, 1)) ** 3
    ks, sh = spec[fi, 0], spec[fi, 1]
    hl = ks * np.clip(n @ half, 0, None) ** sh
    col = base[fi] * (amb + dif)[:, None] + (hl + rim)[:, None]
    img[hit] = np.clip(col, 0, 1) ** (1 / 1.12)
    # outline where depth jumps (silhouettes and deep creases)
    z = np.where(hit, zb, np.nan)
    edge = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a_, b_ = z[: H - dy, : W - dx], z[dy:, dx:]
        jump = (np.isnan(a_) != np.isnan(b_)) | (np.abs(a_ - b_) > 2.5)
        edge[: H - dy, : W - dx] |= np.nan_to_num(jump, nan=0).astype(bool)
    img[edge] *= 0.45
    out = Image.fromarray((img * 255).astype(np.uint8)).resize((W // ss, H // ss), Image.LANCZOS)
    out.save(path, optimize=True)
    return path


def stock_image(out_dir, views=IMAGE_DEFAULT, width=2400):
    """The completed stock (every printed part plus the beams) as shaded images in out/<tag>/render/."""
    out = Path(out_dir)
    (out / "render").mkdir(exist_ok=True)
    parts = _stock_meshes(out)
    written = []
    for v in views:
        f, el, az = IMAGE_VIEWS[v]
        written.append(shaded_image(parts, out / "render" / f, el, az, width=width))
        print(written[-1])
    return written


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=str(HERE / "out" / "oc8"), help="build folder, e.g. out/b1")
    ap.add_argument("--stock", action="store_true", help="flat-shaded whole-stock check views (views/10..15)")
    ap.add_argument("--image", action="store_true", help="shaded image(s) of the completed stock (render/)")
    ap.add_argument("--view", action="append", choices=sorted(IMAGE_VIEWS), help="with --image; repeatable "
                    f"(default {' + '.join(IMAGE_DEFAULT)})")
    ap.add_argument("--all", action="store_true", help="with --image: every view (" + ", ".join(IMAGE_ALL) + ")")
    ap.add_argument("--width", type=int, default=2400, help="with --image: pixels across (default 2400)")
    a = ap.parse_args()
    if a.image:
        stock_image(a.out, IMAGE_ALL if a.all else tuple(a.view or IMAGE_DEFAULT), a.width)
    elif a.stock:
        stock_views(a.out)
    else:
        main(a.out)
