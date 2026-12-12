"""Option C drawing set: dimensioned orthographic views and sections from the Fusion STL exports.

Fusion's API cannot make native drawings, so this builds A3 sheets from the exported meshes:
visible-edge views (hidden lines removed by ray test), outline, ordinate X dimensions from the
design frame (X forward along the bore, 0 at the trigger; Y up, 0 on the bore; Z to the right),
sections at the beam screws, title block and notes.

    python3 make_drawings.py ../exports/oc6 out.pdf
"""
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MPoly, Rectangle
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString
from shapely.ops import polygonize, unary_union
import trimesh

A3 = (420.0, 297.0)
MM = 1 / 25.4
INK = "#111111"
THIN = 0.25
THICK = 0.7
HW = "#2a6fb0"

# view frames: (u axis, v axis, viewer direction)
VIEWS = {
    "right": (np.array([1, 0, 0]), np.array([0, 1, 0]), np.array([0, 0, 1])),
    "left": (np.array([-1, 0, 0]), np.array([0, 1, 0]), np.array([0, 0, -1])),
    "top": (np.array([1, 0, 0]), np.array([0, 0, -1]), np.array([0, 1, 0])),
    "bottom": (np.array([1, 0, 0]), np.array([0, 0, 1]), np.array([0, -1, 0])),
    "rear": (np.array([0, 0, 1]), np.array([0, 1, 0]), np.array([-1, 0, 0])),
    "front": (np.array([0, 0, -1]), np.array([0, 1, 0]), np.array([1, 0, 0])),
}


def silhouette(mesh, view):
    u, v, _ = VIEWS[view]
    P = np.stack([mesh.vertices @ u, mesh.vertices @ v], axis=1)
    tris = P[mesh.faces]
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    area = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    polys = shapely.polygons(tris[area > 1e-4])
    return unary_union(polys).buffer(0.02).buffer(-0.02)


def visible_edges(mesh, view, angle_deg=25.0):
    u, v, d = VIEWS[view]
    fn = mesh.face_normals
    adj = mesh.face_adjacency
    ang = mesh.face_adjacency_angles
    facing = (fn @ d) > 1e-3
    fa, fb = facing[adj[:, 0]], facing[adj[:, 1]]
    sharp = (ang > np.radians(angle_deg)) & (fa | fb)
    sil = fa ^ fb  # silhouette edges
    keep = sharp | sil
    edges = mesh.face_adjacency_edges[keep]
    if len(edges) == 0:
        return []
    V = mesh.vertices
    segs = []
    # sample 3 points per edge; visible if any sample is unoccluded
    ts = np.array([0.2, 0.5, 0.8])
    pts = (V[edges[:, 0]][:, None, :] * (1 - ts)[None, :, None] + V[edges[:, 1]][:, None, :] * ts[None, :, None])
    flat = pts.reshape(-1, 3) + d * 0.05
    dirs = np.tile(d, (len(flat), 1))
    hit = mesh.ray.intersects_any(flat, dirs).reshape(-1, 3)
    vis = ~hit.all(axis=1)
    for (a, b), ok in zip(edges, vis):
        if ok:
            segs.append(((V[a] @ u, V[a] @ v), (V[b] @ u, V[b] @ v)))
    return segs


def section(mesh, x):
    """Section in the YZ plane at X, seen looking toward the muzzle (u = Z, v = Y)."""
    x = x + 0.013  # stay off vertex planes
    sec = mesh.section([1, 0, 0], [x, 0, 0])
    if sec is None:
        return None
    T = np.eye(4)
    T[:3, :3] = [[0, 0, 1], [0, 1, 0], [1, 0, 0]]
    T[2, 3] = -x
    p2, _ = sec.to_2D(to_2D=T)
    polys = list(p2.polygons_full)
    return unary_union(polys) if polys else None


class Sheet:
    def __init__(self, pdf, title, part, material, sheet_no, total, rev, scale_note):
        self.pdf = pdf
        self.fig = plt.figure(figsize=(A3[0] * MM, A3[1] * MM))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, A3[0])
        self.ax.set_ylim(0, A3[1])
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        ax = self.ax
        ax.add_patch(Rectangle((10, 10), 400, 277, fill=False, lw=THICK, ec=INK))
        # title block
        x0, y0, w = 250, 10, 160
        rows = [("TITLE", title), ("PART", part), ("MATERIAL", material),
                ("SOURCE", f"Fusion doc \"Biathlon Stock Option C clean\", build {rev}"),
                ("UNITS / SCALE", f"mm  /  {scale_note}  /  third-angle"),
                ("DATE / SHEET", f"{date.today().isoformat()}  /  {sheet_no} of {total}")]
        h = 6.0
        ax.add_patch(Rectangle((x0, y0), w, h * len(rows), fill=False, lw=THICK, ec=INK))
        for i, (k, val) in enumerate(reversed(rows)):
            yy = y0 + i * h
            ax.plot([x0, x0 + w], [yy, yy], lw=THIN, c=INK)
            ax.text(x0 + 1.5, yy + 3, k, fontsize=4.5, va="center", color="#555")
            ax.text(x0 + 30, yy + 3, val, fontsize=6.2 if k != "TITLE" else 7.5, va="center",
                    weight="bold" if k in ("TITLE", "PART") else "normal")
        ax.plot([x0 + 28, x0 + 28], [y0, y0 + h * len(rows)], lw=THIN, c=INK)
        self.tb_top = y0 + h * len(rows)

    # --- geometry helpers (page mm) ---
    def tf(self, origin, s):
        return lambda u, v: (origin[0] + s * u, origin[1] + s * v)

    def draw_view(self, mesh, view, origin, s, label, edges=True, hw=None, fill=None, clip=True, center=False):
        sil = silhouette(mesh, view)
        if center:
            bx = sil.bounds
            origin = (origin[0] - s * (bx[0] + bx[2]) / 2, origin[1] - s * (bx[1] + bx[3]) / 2)
        T = self.tf(origin, s)
        from shapely.geometry import box
        cb = box(*sil.bounds).buffer(0.5)
        self._poly(sil, T, lw=THICK, fill=fill)
        if edges:
            for (a, b) in visible_edges(mesh, view):
                pa, pb = T(*a), T(*b)
                self.ax.plot([pa[0], pb[0]], [pa[1], pb[1]], lw=THIN * 0.8, c="#333")
        for m in hw or []:
            hs = silhouette(m, view)
            if clip:
                hs = hs.intersection(cb)
            if not hs.is_empty:
                self._poly(hs, T, lw=0.45, color=HW, fill="#dbe8f5cc", z=3)
        b = sil.bounds
        lo, hi = T(b[0], b[1]), T(b[2], b[3])
        self.ax.text((lo[0] + hi[0]) / 2, min(lo[1], hi[1]) - 13, label, ha="center", fontsize=6.5,
                     weight="bold")
        return sil, T

    def _poly(self, g, T, lw, color=INK, fill=None, z=2, hatch=None):
        geoms = getattr(g, "geoms", [g])
        flat = []
        for p in geoms:
            flat.extend(getattr(p, "geoms", [p]))
        for p in flat:
            if p.is_empty or p.geom_type != "Polygon":
                continue
            for ring in [p.exterior, *p.interiors]:
                xy = np.array([T(*c) for c in ring.coords])
                self.ax.plot(xy[:, 0], xy[:, 1], lw=lw, c=color, zorder=z)
            if fill or hatch:
                ext = np.array([T(*c) for c in p.exterior.coords])
                self.ax.add_patch(MPoly(ext, closed=True, fc=fill or "none", ec="none", hatch=hatch,
                                        zorder=z - 0.5, lw=0))
                for ring in p.interiors:
                    xy = np.array([T(*c) for c in ring.coords])
                    self.ax.add_patch(MPoly(xy, closed=True, fc="white", ec="none", zorder=z - 0.4))

    def draw_section(self, mesh, x, origin, s, label, hw=None):
        T = self.tf(origin, s)
        g = section(mesh, x)
        if g is None:
            return
        plt.rcParams["hatch.linewidth"] = 0.25
        self._poly(g, T, lw=0.5, fill="white", hatch="//////")
        for m in hw or []:
            h = section(m, x)
            if h is not None:
                self._poly(h, T, lw=0.45, color=HW, fill="#b8d2ec", z=3)
        b = g.bounds
        lo, hi = T(b[0], b[1]), T(b[2], b[3])
        # width / height dims
        self.hdim(lo[0], hi[0], lo[1] - 4, f"{b[2]-b[0]:.1f}")
        self.vdim(lo[1], hi[1], hi[0] + 4, f"{b[3]-b[1]:.1f}")
        self.ax.text((lo[0] + hi[0]) / 2, lo[1] - 11, label, ha="center", fontsize=6, weight="bold")

    # --- dimensions ---
    def hdim(self, x1, x2, y, text, ext_from=None):
        ax = self.ax
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<|-|>", lw=THIN, color=INK,
                                                            shrinkA=0, shrinkB=0, mutation_scale=4))
        ax.text((x1 + x2) / 2, y + 0.8, text, ha="center", va="bottom", fontsize=5.2)
        if ext_from is not None:
            for x, yy in zip((x1, x2), ext_from):
                ax.plot([x, x], [yy, y], lw=THIN * 0.6, c="#555")

    def vdim(self, y1, y2, x, text, ext_from=None):
        ax = self.ax
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<|-|>", lw=THIN, color=INK,
                                                            shrinkA=0, shrinkB=0, mutation_scale=4))
        ax.text(x + 0.8, (y1 + y2) / 2, text, ha="left", va="center", fontsize=5.2, rotation=90)
        if ext_from is not None:
            for y, xx in zip((y1, y2), ext_from):
                ax.plot([xx, x], [y, y], lw=THIN * 0.6, c="#555")

    def ordinates(self, xs, T, y_from, y_base, labels=None):
        """Ordinate X dimensions (design frame) under a side view."""
        xs = sorted(xs, key=lambda t: t[0])
        last = -1e9
        for i, (x, lab) in enumerate(xs):
            px, py = T(x, y_from)
            self.ax.plot([px, px], [py - 1, y_base], lw=THIN * 0.6, c="#555", ls=(0, (4, 1.5)))
            self.ax.text(px, y_base - 0.8, f"{x:g}", rotation=90, ha="center", va="top", fontsize=4.8)
            if lab:
                self.ax.text(px + 0.6, y_base + 1.0, lab, rotation=90, ha="left", va="bottom",
                             fontsize=3.8, color="#444")

    def notes(self, x, y, title, lines, w=150, fs=5.2):
        self.ax.text(x, y, title, fontsize=6.3, weight="bold", va="top")
        yy = y - 4.5
        for ln in lines:
            self.ax.text(x, yy, ln, fontsize=fs, va="top", wrap=True)
            yy -= fs * 0.62
        return yy

    def table(self, x, y, cols, widths, rows, fs=4.8, rh=3.6):
        ax = self.ax
        xs = np.cumsum([x] + widths)
        allr = [cols] + rows
        for i, r in enumerate(allr):
            yy = y - i * rh
            for j, c in enumerate(r):
                ax.text(xs[j] + 0.8, yy - rh / 2, str(c), fontsize=fs, va="center",
                        weight="bold" if i == 0 else "normal")
            ax.plot([x, xs[-1]], [yy - rh, yy - rh], lw=THIN * 0.6, c="#777")
        ax.add_patch(Rectangle((x, y - rh * len(allr)), xs[-1] - x, rh * len(allr), fill=False,
                               lw=THIN, ec=INK))
        for xx in xs[1:-1]:
            ax.plot([xx, xx], [y, y - rh * len(allr)], lw=THIN * 0.6, c="#777")
        return y - rh * len(allr)

    def save(self):
        self.pdf.savefig(self.fig)
        plt.close(self.fig)


def frame_box(sheet, sil, T, label_axes=("X", "Y")):
    b = sil.bounds
    lo, hi = T(b[0], b[1]), T(b[2], b[3])
    return b, lo, hi


def main(exp_dir, out_pdf, png_dir=None):
    exp = Path(exp_dir)
    rev = exp.name
    P = {k: v.get("value_mm", v.get("value")) for k, v in json.load(open(exp / "params.json"))["params"].items()}
    load = lambda n: trimesh.load(exp / n, force="mesh")
    parts = {n: load(f"{n}.stl") for n in ("rear_stock", "main_body", "forestock", "bungee_clamp")}
    hwd = exp / "hardware"
    hwm = {f.stem: trimesh.load(f, force="mesh") for f in sorted(hwd.glob("*.stl"))}
    front_beam = hwm["hardware_beams_01"]
    rear_beam = hwm["hardware_beams_02"]
    fore_hw = [hwm[f"hardware_beams_{i:02d}"] for i in range(3, 11)]
    rear_hw = [hwm[f"hardware_beams_{i:02d}"] for i in range(11, 17)]
    act_hw = [hwm[f"hardware_bought_{i:02d}"] for i in range(7, 13)]
    bung_hw = [hwm[f"hardware_bought_{i:02d}"] for i in range(1, 7)]
    total = 5
    pdf = PdfPages(out_pdf)
    pages = []

    def finish(sh, name):
        if png_dir:
            sh.fig.savefig(Path(png_dir) / f"{name}.png", dpi=110)
        sh.save()

    # ---------------- Sheet 1: assembly ----------------
    sh = Sheet(pdf, "Option C stock, assembly", "rear_stock + main_body + forestock + bungee_clamp + 2020 beams",
               "PAHT-CF (final) / PLA, PETG (proto); 6063 Al 2020 V-slot", 1, total, rev, "1:5 (views)")
    allm = trimesh.util.concatenate(list(parts.values()))
    s = 0.2
    sil, T = sh.draw_view(allm, "right", (20 + 455 * s, 262), s, "RIGHT SIDE (assembled, beams shown blue)",
                          hw=[front_beam, rear_beam])
    b = sil.bounds
    sh.hdim(T(b[0], 0)[0], T(b[2], 0)[0], T(0, b[3])[1] + 8, f"{b[2]-b[0]:.1f} overall",
            ext_from=(T(b[0], b[3])[1], T(b[2], b[3])[1]))
    sh.vdim(T(0, b[1])[1], T(0, b[3])[1], T(b[2], 0)[0] + 6, f"{b[3]-b[1]:.1f}")
    sh.ordinates([(P["rear_split"], "rear joint"), (215, "front joint"), (0, "trigger X0"),
                  (P["oc_fb_x0"], "beam F"), (P["oc_fb_x1"], ""), (P["oc_rb_x0"], "beam R"),
                  (P["oc_rb_x1"], ""), (round(b[0], 1), ""), (round(b[2], 1), "")], T, b[1], T(0, b[1])[1] - 5)
    sil2, T2 = sh.draw_view(allm, "top", (20 + 455 * s, 168), s, "TOP", hw=[front_beam, rear_beam])
    b2 = sil2.bounds
    sh.vdim(T2(0, b2[1])[1], T2(0, b2[3])[1], T2(b2[2], 0)[0] + 6, f"{b2[3]-b2[1]:.1f}")
    # exploded side
    ex = []
    for n, dx in (("rear_stock", -40), ("main_body", 0), ("forestock", 40), ("bungee_clamp", -40)):
        m = parts[n].copy()
        m.apply_translation([dx, 0, 0])
        ex.append(m)
    fb = front_beam.copy(); fb.apply_translation([0, 0, 0])
    exm = trimesh.util.concatenate(ex)
    sil3, T3 = sh.draw_view(exm, "right", (20 + 495 * s, 128), s, "EXPLODED (joints opened 40 mm)",
                            edges=False, hw=[front_beam, rear_beam], fill="#f2f2f2")
    for n, dx, lab in (("rear_stock", -40, "1"), ("main_body", 0, "2"), ("forestock", 40, "3")):
        bb = parts[n].bounds
        cx, cy = T3((bb[0][0] + bb[1][0]) / 2 + dx, bb[1][1])
        sh.ax.text(cx, cy + 6, lab, ha="center", va="center", fontsize=6,
                   bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=INK, lw=0.4))
    rows = [
        ["1", "rear_stock", "printed, PAHT-CF", "1", "prints upright on the joint face, beam opening down"],
        ["2", "main_body (+ action_cradle, lower_unit)", "printed, PAHT-CF", "1", "the 'heart'; both beams bonded in"],
        ["3", "forestock (+ hand_stop)", "printed, PAHT-CF", "1", "prints upright on the joint face"],
        ["4", "bungee_clamp", "printed, PAHT-CF", "1", "print flat"],
        ["5", "2020 V-slot, front beam", "6063 Al", "1", f"{P['oc_fb_len']:g} mm, X {P['oc_fb_x0']:g} to {P['oc_fb_x1']:g}, Y {P['oc_fb_y']:g}"],
        ["6", "2020 V-slot, rear beam", "6063 Al", "1", f"{P['oc_rb_len']:g} mm (rest of 500 bar), X {P['oc_rb_x0']:g} to {P['oc_rb_x1']:g}, Y {P['oc_rb_y']:g}"],
        ["7", "Slide-in T-nut M5, 2020 V-slot", "steel", "7", "slide in from beam free end"],
        ["8", "DIN 7984 M5 (x10 1, x12 2, x16 1, x20 2, x35 1)", "A2", "7", "beam screws F1 F3 sling F4 R1 R2 R3"],
        ["9", "DIN 7984 M6 x 25", "A2", "2", "action bedding bolts"],
        ["10", "Al tube 10 x 1.5, cut 17", "Al", "2", "bedding pillars, bonded"],
        ["11", "DIN 7984 M5 x 20 + ISO 4032 M5 nut", "A2", "2+2", "bungee clamp"],
        ["12", "Structural epoxy Al-PAHT-CF", "", "~12 ml", "beams + pillars, 0.2 mm bond line"],
    ]
    sh.ax.text(225, 285, "PARTS (see PARTS.md items 1, 16, 18-21 for Option C)", fontsize=6.3, weight="bold", va="top")
    sh.table(225, 280, ["#", "Item", "Material", "Qty", "Note"], [6, 58, 20, 9, 92], rows, fs=4.3, rh=3.4)
    sh.notes(14, 62, "NOTES", [
        "Frame: X forward along the bore, 0 at the trigger; Y up, 0 on the bore axis; Z to the shooter's right.",
        "All X values on these sheets are design-frame ordinates, not part-local. Views are from the STL exports",
        f"of build {rev}; dimensions not shown are taken from the CAD model / params.json.",
    ])
    finish(sh, "sheet1-assembly")

    # ---------------- part sheets ----------------
    specs = [
        dict(n="main_body", title="Main body (heart)", s=0.5, sec=[(-100, "A-A  X -100 (rear beam socket)"),
             (35, "B-B  X 35 (rear bedding bolt)"), (180, "C-C  X 180 (front beam socket)")],
             hw=[front_beam, rear_beam] + act_hw,
             ords=[(-140, "rear joint"), (P["oc_rb_x1"], "rear beam end"), (0, "trigger"),
                   (35.4, "rear act. bolt"), (120.5, "front act. bolt"), (P["oc_fb_x0"], "front beam end"),
                   (215, "front joint"), (P["grip_front_x"], "grip front"), (P["blk_front_x"], "block front")],
             notes=["Joined with action_cradle and lower_unit for printing (one body, no fasteners).",
                    f"Front beam bonded X {P['oc_fb_x0']:g} to 215 (75 mm in heart), rear beam X -140 to {P['oc_rb_x1']:g}.",
                    "Printed ribs fill all four V-slots; 0.2 mm epoxy line (oc_fit). Ribs cut only at T-nuts.",
                    "Bedding pillars Al 10 x 1.5 x 17 bonded, DIN 7984 M6 x 25 from below, heads recessed.",
                    "Fits H2S diagonally (355 long). Print orientation per stock-print presets.",
                    "IBU: keep marking panel X 150-200 clear; grip 100 exempt from 140 depth rule."]),
        dict(n="forestock", title="Forestock (with hand stop)", s=0.5, sec=[(228, "A-A  X 228 (screw F1)"),
             (300, "B-B  X 300 (screw F3, mag pad)"), (371.5, "C-C  X 371.5 (hand stop, sling bolt)"),
             (400, "D-D  X 400 (harness boss, F4)")],
             hw=[front_beam] + fore_hw,
             ords=[(215, "front joint"), (P["oc_f1_x"], "F1 M5x20"), (P["oc_f3_x"], "F3 M5x10"),
                   (371.5, "sling M5x35"), (400, "F4 M5x16"), (P["oc_fb_x1"], "beam end"),
                   (round(parts['forestock'].bounds[1][0], 1), "tip")],
             notes=["Prints upright on the joint face (X 215), beam opening down.",
                    "Slides over the front beam; 7 T-nuts slide in from the beam's free end first.",
                    "Screw holes slotted +/-1 mm along X except F1 (fixed).",
                    "Hand stop printed with the part; sling tab slides into its slot (sling_type).",
                    "Harness T-slot boss on the side opposite the mags, mouth toward the butt.",
                    "Spare mag slots 36 x 9.5 x 42, rounded mouths, printed retention bump."]),
        dict(n="rear_stock", title="Rear stock (butt)", s=0.5, sec=[(-157, "A-A  X -157 (screw R1, side)"),
             (-190, "B-B  X -190 (screw R2)"), (-226, "C-C  X -226 (screw R3)"), (-255, "D-D  X -255 (butt core)")],
             hw=[rear_beam] + rear_hw + bung_hw,
             ords=[(-140, "rear joint"), (P["oc_r1_x"], "R1 M5x12"), (P["oc_r2_x"], "R2 M5x12"),
                   (P["oc_r3_x"], "R3 M5x20"), (P["oc_rb_x0"], "beam end"), (-270, "bungee clamp"),
                   (round(parts['rear_stock'].bounds[0][0], 1), "butt plate")],
             notes=[f"Prints upright on the joint face (X -140), 315 tall, beam opening down.",
                    f"LOP {P['lop']:g} (athlete-fitted). Butt {P['butt_w']:g} wide, plate flange 40, core pad {P['oc_pad_w']:g}.",
                    "Rear beam channel takes 167-169 mm (rest of the 500 bar after the 330 cut).",
                    "Bungee: two 9.5 holes 28 apart, cords clamped under bungee_clamp (M5 x 20 + nuts).",
                    "Cheek height and length follow the athlete; all else fixed."]),
    ]
    for i, sp in enumerate(specs, start=2):
        m = parts[sp["n"]]
        sh = Sheet(pdf, f"Option C, {sp['title']}", sp["n"], "PAHT-CF (final) / PLA or PETG (proto)", i, total,
                   rev, f"1:2 (views), {'1:2' if sp['n'] == 'main_body' else '3:4'} (sections)")
        s = sp["s"]
        ss = 0.5 if sp["n"] == "main_body" else 0.75
        bb = m.bounds
        L = bb[1][0] - bb[0][0]
        x_org = 30 - bb[0][0] * s
        sil, T = sh.draw_view(m, "right", (x_org, 270 - bb[1][1] * s), s, "RIGHT SIDE", hw=sp["hw"])
        b = sil.bounds
        sh.hdim(T(b[0], 0)[0], T(b[2], 0)[0], T(0, b[3])[1] + 8, f"{b[2]-b[0]:.1f}",
                ext_from=(T(b[0], b[3])[1], T(b[2], b[3])[1]))
        sh.vdim(T(0, b[1])[1], T(0, b[3])[1], T(b[0], 0)[0] - 7, f"{b[3]-b[1]:.1f}",
                ext_from=(T(b[0], b[1])[0], T(b[0], b[3])[0]))
        sh.ordinates(sp["ords"], T, b[1], T(0, b[1])[1] - 6)
        # bore axis
        y0 = T(0, 0)[1]
        sh.ax.plot([T(b[0], 0)[0] - 4, T(b[2], 0)[0] + 4], [y0, y0], lw=0.3, c="#c33", ls=(0, (8, 2, 1, 2)))
        sh.ax.text(T(b[2], 0)[0] + 5, y0, "bore Y0", fontsize=4.5, color="#c33", va="center")
        top_y = T(0, b[1])[1] - 48
        sil2, T2 = sh.draw_view(m, "bottom", (x_org, top_y), s, "BOTTOM", hw=sp["hw"])
        b2 = sil2.bounds
        sh.vdim(T2(0, b2[1])[1], T2(0, b2[3])[1], T2(b2[2], 0)[0] + 5, f"{b2[3]-b2[1]:.1f}")
        # section cuts marked on side view
        for x, lab in sp["sec"]:
            px = T(x, 0)[0]
            sh.ax.plot([px, px], [T(0, b[1])[1] - 2, T(0, b[3])[1] + 2], lw=0.35, c="#c33", ls=(0, (6, 2)))
            sh.ax.text(px, T(0, b[3])[1] + 3, lab.split()[0][0], color="#c33", fontsize=5.5, ha="center")
        # sections at 1:1 in a row along the bottom-right
        sx = 25
        for x, lab in sp["sec"]:
            g = section(m, x)
            if g is None:
                continue
            gb = g.bounds
            w = (gb[2] - gb[0]) * ss
            if sx + w > 245:
                # overflow: right column, between notes and title block
                org = (330 - (gb[0] + gb[2]) / 2 * ss, 64 - gb[1] * ss)
                sh.draw_section(m, x, org, ss, lab, hw=sp["hw"])
                break
            org = (sx - gb[0] * ss, 34 - gb[1] * ss)
            sh.draw_section(m, x, org, ss, lab, hw=sp["hw"])
            sx += w + 26
        # end view
        sil3, T3 = sh.draw_view(m, "rear", (330, 268 - bb[1][1] * s), s, "VIEW FROM REAR (1:2)", hw=sp["hw"])
        sh.notes(255, 150, "NOTES", sp["notes"])
        # key params
        rows = [[k, f"{P[k]:g}"] for k in sorted(P) if k.startswith("oc_")][:0]
        finish(sh, f"sheet{i}-{sp['n']}")

    # ---------------- Sheet 5: beams + bungee clamp ----------------
    sh = Sheet(pdf, "Option C, beams and bungee clamp", "2020 V-slot front/rear beam, bungee_clamp",
               "6063 Al V-slot / PAHT-CF", 5, total, rev, "1:2 (beams), 2:1 (clamp, profile)")
    for j, (bm, name, scr, yo) in enumerate(((front_beam, "FRONT BEAM", [(P["oc_f1_x"], "F1"), (P["oc_f3_x"], "F3"), (371.5, "sling"), (400, "F4")], 240),
                                            (rear_beam, "REAR BEAM", [(P["oc_r1_x"], "R1 (side)"), (P["oc_r2_x"], "R2"), (P["oc_r3_x"], "R3")], 160))):
        bb = bm.bounds
        s = 1.0 if j else 0.5
        x_org = 30 - bb[0][0] * s
        sil, T = sh.draw_view(bm, "right", (x_org, yo), s, f"{name}  (scale {'1:1' if j else '1:2'})", edges=False,
                              fill="#dbe8f5")
        b = sil.bounds
        sh.hdim(T(b[0], 0)[0], T(b[2], 0)[0], T(0, b[3])[1] + 6, f"{b[2]-b[0]:.0f}",
                ext_from=(T(b[0], b[3])[1], T(b[2], b[3])[1]))
        sh.ordinates([(round(b[0], 1), "end"), (round(b[2], 1), "end")] + scr, T, b[1], T(0, b[1])[1] - 5)
        sh.ax.text(T(b[2], 0)[0] + 4, T(0, (b[1] + b[3]) / 2)[1],
                   f"bonded in heart: X {'140-215' if not j else '-140 to -68'}", fontsize=4.8, va="center")
    # V-slot profile at 2:1 from params
    cx, cy, k = 80, 55, 2.0
    w = P["oc_w"]
    sq = Polygon([(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2)])
    vw, tw, d = P["oc_v_w"], P["oc_slot_w"], P["oc_slot_d"]
    cuts = []
    for ang in range(4):
        slot = Polygon([(-vw / 2, w / 2 + 0.01), (vw / 2, w / 2 + 0.01), (tw / 2, w / 2 - 1.8), (3.8, w / 2 - 3.0),
                        (3.8, w / 2 - d + 0.7), (3.1, w / 2 - d), (-3.1, w / 2 - d), (-3.8, w / 2 - d + 0.7),
                        (-3.8, w / 2 - 3.0), (-tw / 2, w / 2 - 1.8)])
        cuts.append(shapely.affinity.rotate(slot, 90 * ang, origin=(0, 0)))
    prof = sq.difference(unary_union(cuts)).difference(Polygon(LineString([(0, 0), (0, 0.001)]).buffer(2.1)))
    T = sh.tf((cx, cy), k)
    sh._poly(prof, T, lw=0.5, fill="#dbe8f5", color=HW)
    sh.hdim(T(-w / 2, 0)[0], T(w / 2, 0)[0], T(0, -w / 2)[1] - 5, f"{w:g}")
    sh.hdim(T(-vw / 2, 0)[0], T(vw / 2, 0)[0], T(0, w / 2)[1] + 4, f"{vw:g} face")
    sh.hdim(T(-tw / 2, 0)[0], T(tw / 2, 0)[0], T(0, w / 2)[1] - 1.8 * k - 3, f"{tw:g} throat")
    sh.vdim(T(0, w / 2 - d)[1], T(0, w / 2)[1], T(w / 2, 0)[0] + 5, f"{d:g} deep")
    sh.ax.text(cx, cy - w * k / 2 - 14, "2020 V-SLOT PROFILE (2:1, nominal; centre bore 4.2, tapped M5)",
               ha="center", fontsize=5.8, weight="bold")
    sh.ax.text(cx, cy - w * k / 2 - 18, "Slot form simplified; caliper check of 9.2 face / 6.2 throat still open.",
               ha="center", fontsize=4.6, color="#a33")
    # bungee clamp
    bc = parts["bungee_clamp"]
    sil, T = sh.draw_view(bc, "rear", (300, 215), 2.0, "BUNGEE CLAMP (2:1, view along X)", center=True)
    b = sil.bounds
    sh.hdim(T(b[0], 0)[0], T(b[2], 0)[0], T(0, b[1])[1] - 5, f"{b[2]-b[0]:.1f}")
    sh.vdim(T(0, b[1])[1], T(0, b[3])[1], T(b[2], 0)[0] + 5, f"{b[3]-b[1]:.1f}")
    sil, T = sh.draw_view(bc, "top", (350, 215), 2.0, "TOP", center=True)
    b = sil.bounds
    sh.hdim(T(b[0], 0)[0], T(b[2], 0)[0], T(0, b[1])[1] - 5, f"{b[2]-b[0]:.1f}")
    sh.notes(250, 125, "CUTTING AND ASSEMBLY", [
        "One 500 mm 2020 V-slot bar, ONE cut at 330 mm: front beam 330, rear beam = remainder (~168).",
        "Deburr cut ends; abrade and degrease the bonded lengths (front X 140-215, rear X -140 to -68).",
        "Bond both beams into the heart with structural epoxy; ribs fill the slots, 0.2 mm line.",
        "Slide the 7 M5 T-nuts in from the free ends (they do not drop in), then fit forestock / rear stock",
        "and line each nut up through its screw hole. Screws DIN 7984 A2, heads recessed.",
    ])
    finish(sh, "sheet5-beams")
    pdf.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
