"""Fidelity of the build123d heart against a Fusion export of main_body, feature by feature.

    python3 fidelity.py --ours out/oc8/main_body.step --export ../exports/oc8 --report out/oc8/fidelity.md

Method: a Fusion STL's vertices lie exactly on Fusion's surfaces (only the triangles between them cut corners), so the
distance from every Fusion vertex to the build123d surface is the true difference between the two models at that point.
The build123d STEP is meshed at 0.003 mm for that, so the figures are good to about 0.005 mm. For each measured
feature the report gives:
  * the size and position read off the Fusion export, the same read off build123d, and the parameter value
  * the largest distance from any Fusion vertex in the feature to the build123d surface
Then the whole body: volume, symmetric difference, and every place where the two differ by more than 0.02 mm.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import trimesh
from trimesh.proximity import ProximityQuery

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import stock_params_eval as E  # noqa: E402


def load_ours(step: Path, fine: Path):
    import build123d as bd
    import kernel as K
    if not fine.exists() or fine.stat().st_mtime < step.stat().st_mtime:
        K.export_stl(bd.import_step(str(step)), fine, tol=0.003, ang=0.05)
    return trimesh.load(fine)


def in_box(v, x, y, z):
    return ((v[:, 0] > x[0]) & (v[:, 0] < x[1]) & (v[:, 1] > y[0]) & (v[:, 1] < y[1]) & (v[:, 2] > z[0]) & (v[:, 2] < z[1]))


def _c(v, i):
    return (v.X, v.Y, v.Z)[i]


def circle_fit(pts):
    """Least-squares circle through (u, v) points: centre u, centre v, diameter."""
    A = np.c_[2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))]
    b = (pts ** 2).sum(1)
    cu, cv, c = np.linalg.lstsq(A, b, rcond=None)[0]
    return cu, cv, 2 * np.sqrt(c + cu * cu + cv * cv)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ours", default=str(HERE / "out" / "oc8" / "main_body.step"))
    ap.add_argument("--export", default=str(E.STOCK / "exports" / "oc8"))
    ap.add_argument("--report", default=None)
    a = ap.parse_args(argv)
    exp, ours_step = Path(a.export), Path(a.ours)
    p = E.from_export(exp)
    fus = trimesh.load(exp / "main_body.stl")
    import build123d as bd
    solid = bd.import_step(str(ours_step))
    ours = load_ours(ours_step, ours_step.with_name("main_body_fine.stl"))
    vf, vo = np.asarray(fus.vertices), np.asarray(ours.vertices)
    d = np.abs(ProximityQuery(ours).signed_distance(vf))

    rows, lines = [], []

    def dev(mask):
        return (float(d[mask].max()) if mask.any() else float("nan")), int(mask.sum())

    def feature(name, nominal, fus_val, our_val, mask, unit="mm"):
        mx, n = dev(mask)
        rows.append((name, nominal, fus_val, our_val, mx, n))

    def extents(v, x, y, z):
        m = in_box(v, x, y, z)
        q = v[m]
        return (q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max(), q[:, 1].min()) if len(q) else (np.nan,) * 5

    fd = -p.forend_depth
    # ---- receiver bed: half-round of act_bed_r on the bore axis, action_rear..action_front
    def bed(v):
        r = np.hypot(v[:, 1], v[:, 2])
        return (v[:, 0] > p.action_rear + 1) & (v[:, 0] < p.action_front - 1) & (v[:, 1] < -0.5) & (np.abs(r - p.act_bed_r) < 0.05)
    mf, mo = bed(vf), bed(vo)
    rf = np.hypot(vf[mf, 1], vf[mf, 2])
    ro = np.hypot(vo[mo, 1], vo[mo, 2])
    feature("Receiver bed radius (Ø 30.19)", f"{p.act_bed_r:.3f}", f"{rf.min():.3f}-{rf.max():.3f}", f"{ro.min():.3f}-{ro.max():.3f}", mf)
    m = in_box(vf, (p.action_rear - 0.5, p.action_front + 0.5), (-p.act_bed_r - 0.5, 0.5), (-p.act_bed_r - 0.5, p.act_bed_r + 0.5))
    feature("Receiver bed + inlet walls, all points", "", "", "", m)

    # ---- bedding pillar bores and head counterbores (circle fits on the bore walls)
    fits = {}
    for nm, x in (("front", p.act_screw_front_x), ("rear", p.act_screw_rear_x)):
        for what, dia, y0, y1 in (("pillar bore", p.act_pillar_bore_d, -14.5, -8),
                                  ("counterbore (head seat ring)", p.act_cbore_d, fd + p.act_cbore - 0.05, fd + p.act_cbore + 0.05)):
            res = []
            for v in (vf, vo):
                r = np.hypot(v[:, 0] - x, v[:, 2])
                mm = (np.abs(r - dia / 2) < 0.1) & (v[:, 1] > y0) & (v[:, 1] < y1)
                res.append(circle_fit(v[mm][:, [0, 2]]) if mm.sum() >= 6 else (np.nan,) * 3)
            fits[(nm, what)] = res
            r = np.hypot(vf[:, 0] - x, vf[:, 2])
            mm = (np.abs(r - dia / 2) < 0.1) & (vf[:, 1] > y0) & (vf[:, 1] < y1)
            (cf, _, df_), (co, _, do_) = res
            feature(f"{nm.title()} {what} Ø / X", f"{dia:.2f} @ {x:.2f}", f"{df_:.3f} @ {cf:.3f}", f"{do_:.3f} @ {co:.3f}", mm)
    cc_f = fits[("front", "pillar bore")][0][0] - fits[("rear", "pillar bore")][0][0]
    cc_o = fits[("front", "pillar bore")][1][0] - fits[("rear", "pillar bore")][1][0]
    rows.append(("Action bolt centre to centre", f"{p.act_screw_front_x - p.act_screw_rear_x:.2f}", f"{cc_f:.3f}", f"{cc_o:.3f}",
                 abs(cc_f - cc_o), 0))

    # ---- rectangular openings: walls read from the vertices on them
    def opening(name, x0, x1, z0, z1, ys, nominal, zband=None, xband=None):
        """Each wall of a rectangular opening: build123d's planar face at that wall (read from the B-rep), and the
        Fusion vertices that lie on that face's area (within 0.3 mm of its plane), with their largest offset."""
        walls = (("X", 0, x0, -1), ("X", 0, x1, 1), ("Z", 2, z0, -1), ("Z", 2, z1, 1))
        ours_txt, fus_txt, worst, n_all = [], [], 0.0, 0
        for ax, i, val, _sg in walls:
            faces = [f for f in solid.faces() if f.geom_type == bd.GeomType.PLANE
                     and abs(abs(_c(f.normal_at(), i)) - 1) < 1e-6 and abs(_c(f.center(), i) - val) < 0.01
                     and x0 - 0.01 <= f.center().X <= x1 + 0.01 and ys[0] - 0.01 <= f.center().Y <= ys[1] + 0.01
                     and z0 - 0.01 <= f.center().Z <= z1 + 0.01]
            if not faces:
                ours_txt.append(f"{ax} {val:.2f}: -")
                fus_txt.append(f"{ax} {val:.2f}: -")
                continue
            got = _c(faces[0].center(), i)
            ours_txt.append(f"{got:.3f}")
            offs = []
            for f in faces:
                bb = f.bounding_box()
                lo, hi = [bb.min.X, bb.min.Y, bb.min.Z], [bb.max.X, bb.max.Y, bb.max.Z]
                lo[i], hi[i] = got - 0.3, got + 0.3
                m = in_box(vf, (lo[0] - 1e-3, hi[0] + 1e-3), (lo[1] - 1e-3, hi[1] + 1e-3), (lo[2] - 1e-3, hi[2] + 1e-3))
                offs += list(np.abs(vf[m, i] - got))
            n_all += len(offs)
            mx = max(offs) if offs else float("nan")
            worst = max(worst, mx) if offs else worst
            fus_txt.append(f"{len(offs)} pts, max {mx:.4f}" if offs else "no pts")
        feature(name, nominal, "walls: " + "; ".join(fus_txt), "walls " + " / ".join(ours_txt),
                in_box(vf, (x0 - 0.6, x1 + 0.6), ys, (z0 - 0.6, z1 + 0.6)))

    w = p.mag_well_width / 2 + p.fit_slide
    opening("Magazine well 60.5 x 15.5", p.mag_well_x0 - p.fit_slide, p.mag_well_x1 + p.fit_slide, -w, w, (fd + 5, 0.5),
            f"X {p.mag_well_x0 - p.fit_slide:.2f}..{p.mag_well_x1 + p.fit_slide:.2f}, Z ±{w:.2f}",
            zband=(p.act_cbore_d / 2 + 0.3, w + 0.6), xband=(p.mag_well_x0 + 6, p.mag_well_x1 - 6))
    off = p.bolt_dir * p.act_trig_off
    opening("Trigger pocket 71 x 26.2 (1.2 off centre)", p.act_trig_x0, p.act_trig_x1, off - p.act_trig_w / 2, off + p.act_trig_w / 2,
            (-p.act_trig_depth - 0.05, -10),
            f"X {p.act_trig_x0:.2f}..{p.act_trig_x1:.2f}, Z {off - p.act_trig_w / 2:.2f}..{off + p.act_trig_w / 2:.2f}",
            zband=(-p.act_trig_nose_w / 2 + 0.5, p.trigger_slot_width / 2 + 0.5), xband=(-40, -5))
    m = in_box(vf, (p.act_trig_x0 - 1, p.act_trig_x1 + 1), (-p.act_trig_depth - 0.5, -p.act_trig_depth + 0.5), (-14, 12))
    yf = vf[m, 1]
    mo_ = in_box(vo, (p.act_trig_x0 - 1, p.act_trig_x1 + 1), (-p.act_trig_depth - 0.5, -p.act_trig_depth + 0.5), (-14, 12))
    feature("Trigger pocket ledge depth below bore", f"{-p.act_trig_depth:.3f}", f"{yf.min():.3f}..{yf.max():.3f}" if len(yf) else "-",
            f"{vo[mo_, 1].min():.3f}..{vo[mo_, 1].max():.3f}" if mo_.any() else "-", m)
    opening("Trigger pocket rear nose 16 wide", p.act_trig_nose_x0, p.act_trig_x0, -p.act_trig_nose_w / 2, p.act_trig_nose_w / 2,
            (-(p.act_bed_r + p.act_trig_nose_drop) - 0.05, -p.act_bed_r + 1),
            f"X {p.act_trig_nose_x0:.2f}.., Z ±{p.act_trig_nose_w / 2:.2f}")
    opening("Trigger slot 58 x 20 (through guard)", p.trigger_slot_x0, p.trigger_slot_x1, -p.trigger_slot_width / 2,
            p.trigger_slot_width / 2, (p.finger_hole_y1 - 1.05, -p.act_trig_depth + 0.05),
            f"X {p.trigger_slot_x0:.2f}..{p.trigger_slot_x1:.2f}, Z ±{p.trigger_slot_width / 2:.2f}")
    # bolt notch: floor height and front end
    m = in_box(vf, (p.action_rear + 2, p.bolt_notch_x + p.bolt_notch_length / 2 - 4), (-p.bolt_notch_depth - 0.3, -p.bolt_notch_depth + 0.3), (-25, -p.act_bed_r - 0.5))
    mo_ = in_box(vo, (p.action_rear + 2, p.bolt_notch_x + p.bolt_notch_length / 2 - 4), (-p.bolt_notch_depth - 0.3, -p.bolt_notch_depth + 0.3), (-25, -p.act_bed_r - 0.5))
    feature("Bolt-handle notch floor (Y)", f"{-p.bolt_notch_depth:.2f}", f"{vf[m, 1].min():.3f}..{vf[m, 1].max():.3f}",
            f"{vo[mo_, 1].min():.3f}..{vo[mo_, 1].max():.3f}", m)
    # cross key seat and locating pin
    kx0, kx1, kz = p.act_key_x - p.fit_slide, p.act_key_x + p.act_key_w + p.fit_slide, p.act_key_len / 2 + p.fit_slide
    opening("Cross-key seat 5.91 x 20.5", kx0, kx1, -kz, kz, (-p.act_bed_r - p.act_key_d - 0.05, -p.act_bed_r + 1),
            f"X {kx0:.2f}..{kx1:.2f}, Z ±{kz:.2f}")
    res = []
    for v in (vf, vo):
        r = np.hypot(v[:, 0] - p.act_pin_x, v[:, 2])
        mm = (np.abs(r - p.act_pin_d / 2) < 0.05) & (v[:, 1] < -p.act_bed_r + 1.2) & (v[:, 1] > -p.act_bed_r - 6.2)
        res.append(circle_fit(v[mm][:, [0, 2]]) if mm.sum() >= 6 else (np.nan,) * 3)
    r = np.hypot(vf[:, 0] - p.act_pin_x, vf[:, 2])
    mm = (np.abs(r - p.act_pin_d / 2) < 0.05) & (vf[:, 1] < -p.act_bed_r + 1.2) & (vf[:, 1] > -p.act_bed_r - 6.2)
    feature("Locating pin hole Ø / X", f"{p.act_pin_d:.2f} @ {p.act_pin_x:.2f}", f"{res[0][2]:.3f} @ {res[0][0]:.3f}",
            f"{res[1][2]:.3f} @ {res[1][0]:.3f}", mm)
    # safety notch
    z0 = p.safety_side * (p.act_bed_r - 1)
    z1 = z0 + p.safety_side * (p.safety_d + 1)
    opening("Safety-lever notch", p.safety_x - p.safety_len / 2, p.safety_x + p.safety_len / 2, min(z0, z1), max(z0, z1),
            (-p.safety_drop - 0.05, -p.act_bed_r - 1), f"X {p.safety_x - p.safety_len / 2:.2f}..{p.safety_x + p.safety_len / 2:.2f}, Z {min(z0, z1):.2f}..{max(z0, z1):.2f}",
            xband=(p.safety_x - p.safety_len / 2 + 3, p.act_trig_x1 - 1))
    # beam sockets (section) and the heart's screw holes
    h = p.oc_w / 2 + p.oc_sock_fit
    for nm, x0, x1, yc in (("Front beam socket 20.2 sq", p.oc_fb_x0 - p.oc_end_gap, p.front_split, p.oc_fb_y),
                           ("Rear beam socket 20.2 sq", p.rear_split, p.oc_rb_x1 + p.oc_end_gap, p.oc_rb_y)):
        x, y, z = (x0 - 0.05, x1 + 0.05), (yc - h - 0.4, yc + h + 0.4), (-h - 0.4, h + 0.4)
        ef = extents(vf, x, y, z)
        eo = extents(vo, x, y, z)
        mf_ = in_box(vf, x, y, z)
        fy = vf[mf_, 1]
        oy = vo[in_box(vo, x, y, z), 1]
        feature(nm, f"Y {yc - h:.2f}..{yc + h:.2f}, Z ±{h:.2f}",
                f"Y {fy.min():.2f}..{fy.max():.2f}, Z {ef[2]:.2f}..{ef[3]:.2f}",
                f"Y {oy.min():.2f}..{oy.max():.2f}, Z {eo[2]:.2f}..{eo[3]:.2f}", mf_)
    for nm, x, yc in (("Front beam side screws", p.oc_hf_x, p.oc_fb_y), ("Rear beam side screws", p.oc_hr_x, p.oc_rb_y)):
        m = in_box(vf, (x - 6, x + 6), (yc - 6, yc + 6), (-26, -p.oc_w / 2 + 0.5)) | in_box(vf, (x - 6, x + 6), (yc - 6, yc + 6), (p.oc_w / 2 - 0.5, 26))
        feature(nm + " (M5, Ø5.5 / Ø9.5 cbore)", "", "", "", m)
    m = in_box(vf, (p.oc_tf_x - 6, p.oc_tf_x + 6), (fd - 1, p.oc_fb_bot + p.oc_rib_h + 1), (-6, 6))
    feature("T-nut screw from below (M5)", "", "", "", m)

    # ---- whole body
    import manifold3d as m3d

    def man(mesh):
        return m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32)))
    A, B = man(trimesh.load(ours_step.with_name("main_body.stl"))), man(fus)
    sym = (A - B).volume() + (B - A).volume()
    bad = d > 0.02
    clusters = defaultdict(list)
    for q, dd in zip(vf[bad], d[bad]):
        clusters[(int(q[0] // 15) * 15, int(q[1] // 15) * 15, int(np.sign(q[2])))].append(dd)

    out = []
    out.append(f"# build123d heart vs Fusion {exp.name} main_body\n")
    out.append(f"Fusion export: {exp.name}/main_body.stl ({len(vf)} vertices). build123d: {ours_step.name}, meshed at 0.003 mm.\n")
    out.append("Deviation = largest distance from a Fusion vertex in the feature to the build123d surface (Fusion's STL "
               "vertices lie on its exact surface).\n")
    out.append("| Feature | Parameter value | Fusion export | build123d | Max deviation (mm) | Fusion points |")
    out.append("|---|---|---|---|---|---|")
    for nm, nom, fv, ov, mx, n in rows:
        out.append(f"| {nm} | {nom} | {fv} | {ov} | {mx:.4f} | {n} |")
    out.append("")
    out.append(f"Whole body: volume build123d {A.volume() / 1000:.2f} cm³, Fusion {B.volume() / 1000:.2f} cm³ "
               f"(STL), symmetric difference {sym:.0f} mm³ (includes the STL's chord error on curved faces).")
    out.append(f"Fusion vertices within 0.02 mm of build123d: {(~bad).sum()} of {len(vf)} "
               f"({100 * (~bad).mean():.1f} %). Median {np.median(d):.4f} mm.\n")
    out.append("Places where they differ by more than 0.02 mm (15 mm cells; X, Y, side):\n")
    out.append("| Cell X | Cell Y | Side | Points | Max (mm) |")
    out.append("|---|---|---|---|---|")
    for k in sorted(clusters, key=lambda k: -max(clusters[k])):
        out.append(f"| {k[0]}..{k[0] + 15} | {k[1]}..{k[1] + 15} | {'+Z' if k[2] > 0 else '-Z'} | {len(clusters[k])} | {max(clusters[k]):.3f} |")
    txt = "\n".join(out) + "\n"
    if a.report:
        Path(a.report).write_text(txt)
    print(txt)
    np.save(ours_step.with_name("fusion_vertex_deviation.npy"), d)


if __name__ == "__main__":
    main()
