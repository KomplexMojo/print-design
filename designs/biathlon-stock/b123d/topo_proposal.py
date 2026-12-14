"""Topology proposal per part (Darren card 2026-12-13): BESO on CalculiX, ADVISORY only.

    python3 topo_proposal.py out/b1 --zones           # locked-zone diagram only (fea/topo/zones.png), seconds
    python3 topo_proposal.py out/b1                   # BESO per part, SF re-check, proposal STLs (long)
    python3 topo_proposal.py out/b1 --part forestock --material PLA

Each part keeps its locked zones (fea_cases.yaml `locked:` + `topology.locked:`, material within hardware_lock of a
bought part) and may lose the rest. BESO (github.com/calculix/beso, LGPL; BESO_DIR = a checkout) removes the least
loaded material step by step under every load case of the part (gate cases + `topology.cases`). Each mass level is
then re-solved with quadratic tets: solid walls and an infill core from the part's print profile (topology.print;
Darren 2026-12-13), layer direction from its print orientation, fea_check's utilisation. The lightest level that
keeps SF >= sf_min in every case is the proposal. --resume reuses a part's finished beso run (mesh saved with it);
--redraw re-makes the STLs and PNGs from saved runs without solving. It writes out/<build>/fea/topo/:

    zones.png                        locked (by reason) vs design material
    <part>__windows.stl              the lightest passing shape, cut through (viewer: view.py --topo)
    <part>__panel.stl                the same with a centred web kept: recessed panels, outline kept
    <part>__<variant>.png            side views: proposal over the current part
    results.json, report.md          mass now / proposed, saved, SF per case per level

It never changes geometry. An approved shape is rebuilt in build123d under the design rules (smooth curves, 45 deg
visible overhangs, no slivers), through the normal diagram-first checklist.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fea_check as fc  # noqa: E402

ZONE_COLORS = {
    "design": "#4caf50",
    "action and barrel interface": "#e53935", "barrel channel": "#e53935",
    "IBU marking panel (flat sticker area)": "#8e24aa",
    "rear joint dovetail": "#1e88e5", "front joint dovetail": "#1e88e5", "front joint": "#1e88e5",
    "spare-mag slots": "#fb8c00", "harness boss and T-slot": "#6d4c41",
    "grip guard joint (V key and M5 bore)": "#1e88e5", "hand stop seat (fit-driven)": "#fdd835", "cheek comb (fit-driven)": "#fdd835",
    "butt plate and hooks": "#fdd835", "spare rounds": "#fb8c00",
    "bungee pass-through and clamp": "#6d4c41",
    "backbone, T-nuts, screws (bought parts)": "#546e7a",
    "outer skin": "#bdbdbd",
}


def config(cfg_path=fc.CASES):
    cfg = fc.load_config(cfg_path)
    return cfg, cfg["settings"], cfg["topology"]


def zone_boxes(part, cfg, P):
    """[(why, box)] for every locked box of a part: the gate's and the topology extras."""
    out = []
    for lb in cfg.get("locked", {}).get(part, []) + (cfg["topology"]["locked"].get(part) or []):
        out.append((lb["why"], P.box(lb)))
    return out


def hardware_tree(build, spacing=1.0):
    """KD-tree on an even surface sample of every bought part (beams, T-nuts, screws, pillars)."""
    import trimesh
    from scipy.spatial import cKDTree
    pts = []
    for p in sorted((build / "hardware").glob("*.stl")):
        m = trimesh.load(p)
        n = int(max(200, min(2e5, m.area / spacing ** 2)))
        s, _ = trimesh.sample.sample_surface_even(m, n, radius=spacing * 0.7)
        pts.append(np.vstack([s, m.vertices]))
    return cKDTree(np.vstack(pts))


def classify(part, pts, cfg, st, P, hw_tree, surf_d=None, skin_locked=False):
    """Reason per point: the first locked box it falls in, else bought-part proximity, else skin, else design."""
    why = np.full(len(pts), "design", dtype=object)
    for name, box in zone_boxes(part, cfg, P):
        sel = (why == "design") & fc.in_box(pts, box)
        why[sel] = name
    d, _ = hw_tree.query(pts, workers=-1)
    why[(why == "design") & (d <= st["hardware_lock"])] = "backbone, T-nuts, screws (bought parts)"
    if skin_locked and surf_d is not None:
        why[(why == "design") & (surf_d <= st["skin"])] = "outer skin"
    return why


# ---------------------------------------------------------------------------------------------------- drawing
def draw_mesh(ax, verts, faces, colors, view, alpha=1.0, edge=None):
    """Painter's-algorithm projection of a triangle mesh. view: 'left' (from +Z), 'right' (from -Z), 'bottom'
    (from -Y), 'top' (from +Y). Simple Lambert shading on the given face colours."""
    from matplotlib.collections import PolyCollection
    from matplotlib.colors import to_rgb
    ax_map = {"left": (0, 1, 2, 1), "right": (0, 1, 2, -1), "bottom": (0, 2, 1, -1), "top": (0, 2, 1, 1)}
    i, j, k, s = ax_map[view]
    tri = verts[faces]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    facing = nrm[:, k] * s > 0
    depth = tri[:, :, k].mean(1) * s
    order = np.argsort(depth)
    order = order[facing[order]]
    light = np.array([0.3, 0.5, 0.8])
    light = light / np.linalg.norm(light)
    v = np.zeros(3)
    v[k] = s
    shade = 0.55 + 0.45 * np.clip(np.abs(nrm @ v), 0, 1)
    rgb = np.array([to_rgb(c) for c in colors])
    fc_ = np.clip(rgb * shade[:, None], 0, 1)
    x = tri[order][:, :, i]
    y = tri[order][:, :, j] if view in ("left", "right") else tri[order][:, :, j] * (-1 if view == "top" else 1)
    if view == "right":
        x = -x
    pc = PolyCollection(np.stack([x, y], -1), facecolors=fc_[order], edgecolors=edge or "none", linewidths=0.1,
                        alpha=alpha)
    ax.add_collection(pc)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")


def zones_diagram(build: Path, parts, cfg, st, topo, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import trimesh
    from matplotlib.patches import Patch
    P = fc.Params(build)
    hw = hardware_tree(build)
    face = "left" if P.values.get("face_side", 1) > 0 else "right"
    other = "right" if face == "left" else "left"
    fig, axes = plt.subplots(len(parts), 3, figsize=(22, 4.2 * len(parts)),
                             gridspec_kw={"width_ratios": [1, 1, 1]})
    used = set()
    stats = {}
    for r, part in enumerate(parts):
        m = trimesh.load(build / f"{part}.stl")
        cen = m.triangles_center
        why = classify(part, cen, cfg, st, P, hw)
        used |= set(why)
        cols = [ZONE_COLORS.get(w, "#9e9e9e") for w in why]
        area = m.area_faces
        stats[part] = {w: round(float(area[why == w].sum() / area.sum() * 100), 1) for w in set(why)}
        for c, view in enumerate([face, other, "bottom"]):
            ax = axes[r, c] if len(parts) > 1 else axes[c]
            draw_mesh(ax, m.vertices, m.faces, cols, view)
            side = {"left": "face side (left, +Z)", "right": "mag side (right, -Z)"}.get(view, "from below")
            if view in ("left", "right") and P.values.get("face_side", 1) < 0:
                side = {"left": "mag side (left, +Z)", "right": "face side (right, -Z)"}[view]
            ax.set_title(f"{part.replace('_', ' ')}: {side}  (design area {stats[part].get('design', 0):.0f}% of surface)",
                         fontsize=11)
    handles = [Patch(color=ZONE_COLORS.get(w, "#9e9e9e"), label=("free to optimise" if w == "design" else w))
               for w in ZONE_COLORS if w in used]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=11, frameon=False)
    fig.suptitle("Topology proposal: locked zones (kept exactly) vs green = free for BESO to remove or keep. "
                 "Hand stop and grip guard: fully locked.", fontsize=14)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "zones.png", dpi=90)
    plt.close(fig)
    (out / "zones.json").write_text(json.dumps(stats, indent=1))
    return out / "zones.png", stats


# ---------------------------------------------------------------------------------------------------- load cases
def part_cases(part, cfg, topo):
    """Every load case on a part: the gate's (fea_cases `cases:`) then the proposal's extras (`topology.cases`)."""
    out = {k: v for k, v in cfg["cases"].items() if v["part"] == part}
    out.update({k: v for k, v in (topo.get("cases") or {}).items() if v["part"] == part})
    return out


def case_bcs(cs, nodes, tris, build, st, P):
    """(fixed node rows, loaded surface triangles (F,6), force) of a case on a mesh, as fea_check builds them."""
    surf = np.unique(tris)
    sp = nodes[surf]
    held = fc.near_meshes(sp, fc.hardware_paths(build, cs["support"].get("hardware", [])), st["support_tol"])
    for b in cs["support"].get("boxes", []):
        held |= fc.in_box(sp, P.box(b))
    fixed = surf[held]
    is_held = np.zeros(len(nodes), bool)
    is_held[fixed] = True
    lbox = P.box(cs["load"]["box"])
    ltris = tris[np.all(fc.in_box(nodes[tris.reshape(-1)], lbox).reshape(-1, 6), axis=1) & ~is_held[tris].any(1)]
    force = np.array([P.ev(v) for v in cs["load"]["force"]])
    return fixed, ltris, force


def corner_weights(nodes, ltris):
    """Uniform traction over linear triangles: each corner gets a third of its face's area share."""
    p = nodes[ltris[:, :3]]
    area = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    w = {}
    for t, a in zip(ltris[:, :3], area / area.sum()):
        for k in t:
            w[int(k)] = w.get(int(k), 0.0) + a / 3
    return w


def _ids(f, ids):
    ids = list(ids)
    for k in range(0, len(ids), 16):
        f.write(",".join(str(int(v)) for v in ids[k:k + 16]) + "\n")


def write_beso_deck(path, nodes, tets, design, bcs, mat):
    """Linear-tet (C3D4) multi-step deck for beso: elsets DESIGN / LOCKED, one *STEP per load case, each with its
    own supports (OP=NEW). Corner nodes only, renumbered. Isotropic in-plane stiffness (a topology hint)."""
    corner = np.unique(tets[:, :4])
    new = np.full(len(nodes), -1, np.int64)
    new[corner] = np.arange(1, len(corner) + 1)
    with open(path, "w") as f:
        f.write("*HEADING\nbiathlon stock topo_proposal\n*NODE, NSET=NALL\n")
        q = np.round(nodes[corner] * 1024) / 1024       # binary-exact coordinates: beso's filter sectors key on them
        for i, p in zip(new[corner], q):
            f.write(f"{i},{p[0]:.6f},{p[1]:.6f},{p[2]:.6f}\n")
        f.write("*ELEMENT, TYPE=C3D4, ELSET=EALL\n")
        for i, t in enumerate(tets[:, :4], 1):
            f.write(f"{i}," + ",".join(str(int(new[v])) for v in t) + "\n")
        f.write("*ELSET, ELSET=DESIGN\n")
        _ids(f, np.where(design)[0] + 1)
        f.write("*ELSET, ELSET=LOCKED\n")
        _ids(f, np.where(~design)[0] + 1)
        for k, (fixed, ltris, force) in enumerate(bcs):
            f.write(f"*NSET, NSET=FIX{k}\n")
            _ids(f, new[np.intersect1d(fixed, corner)])
        f.write(f"*MATERIAL, NAME=PRINTED\n*ELASTIC\n{mat['E_xy']:.6g},{mat['nu']}\n")
        f.write(f"*DENSITY\n{mat['density'] * 1e-9:.4e}\n*SOLID SECTION, ELSET=EALL, MATERIAL=PRINTED\n\n")
        for k, (fixed, ltris, force) in enumerate(bcs):
            f.write("*STEP\n*STATIC, SOLVER=SPOOLES\n*BOUNDARY, OP=NEW\n" + f"FIX{k},1,3\n*CLOAD, OP=NEW\n")
            for nid, w in corner_weights(nodes, ltris).items():
                for dof in range(3):
                    if force[dof]:
                        f.write(f"{new[nid]},{dof + 1},{force[dof] * w:.6e}\n")
            f.write("*NODE FILE\nU\n*END STEP\n")


BESO_DOMAIN = """
elset_name = "{name}"
domain_optimized[elset_name] = {opt}
domain_density[elset_name] = {rho}
domain_thickness[elset_name] = [1.0, 1.0]
domain_offset[elset_name] = 0.0
domain_orientation[elset_name] = []
domain_FI[elset_name] = []
domain_material[elset_name] = ["{soft}", "{hard}"]
domain_same_state[elset_name] = False
"""

BESO_CONF = """
path = "{path}"
path_calculix = "{ccx}"
file_name = "{deck}"
{domains}
mass_goal_ratio = {goal}
filter_list = [["simple", {frange}]]
optimization_base = "stiffness"
iterations_limit = {limit}
mass_removal_ratio = 0.04
mass_addition_ratio = 0.015
save_iteration_results = 1
save_solver_files = ""
save_resulting_format = "csv"
cpu_cores = 0
"""


def run_beso(work: Path, deck: Path, mat, mass_goal, limit, frange):
    """beso on the deck (stiffness, all steps). Returns [(iteration, {element: state})], every iteration."""
    bd = os.environ.get("BESO_DIR")
    if not bd:
        raise SystemExit("topo_proposal: set BESO_DIR to a checkout of github.com/calculix/beso")
    for f in Path(bd).glob("beso_*.py"):
        if f.name != "beso_conf.py":
            shutil.copy(f, work / f.name)
    rho = f"[{mat['density'] * 1e-15:.3e}, {mat['density'] * 1e-9:.3e}]"
    soft = f"*ELASTIC \\n{mat['E_xy'] * 1e-6:.6g}, {mat['nu']}"
    hard = f"*ELASTIC \\n{mat['E_xy']:.6g}, {mat['nu']}"
    doms = "".join(BESO_DOMAIN.format(name=nm, opt=o, rho=rho, soft=soft, hard=hard)
                   for nm, o in (("DESIGN", True), ("LOCKED", False)))
    (work / "beso_conf.py").write_text(BESO_CONF.format(path=work.resolve(), ccx=fc.find_ccx(), deck=deck.name, frange=frange,
                                                        domains=doms, goal=mass_goal, limit=limit))
    env = dict(os.environ, OMP_NUM_THREADS=str(os.cpu_count() or 4), MPLBACKEND="Agg")
    r = subprocess.run([sys.executable, "beso_main.py"], cwd=work, capture_output=True, text=True, env=env)
    (work / "beso.log").write_text(r.stdout + r.stderr)
    return read_states(work)


def read_states(work: Path):
    """beso's element states per iteration (file<i>.csv), as [(iteration, {element: state})]."""
    out = []
    for csv in sorted(work.glob("*.csv")):
        it = "".join(ch for ch in csv.stem.rsplit("_", 1)[-1] if ch.isdigit())
        rows = csv.read_text().splitlines()
        head = [h.strip() for h in rows[0].split(",")]
        c = head.index("element_state")
        st = {}
        for line in rows[1:]:
            p = [x.strip() for x in line.split(",")]
            if p and p[0].isdigit():
                st[int(p[0])] = float(p[c])
        out.append((int(it) if it else 0, st))
    if not out:
        raise RuntimeError(f"beso produced no results, see {work / 'beso.log'}")
    return sorted(out, key=lambda x: x[0])


# ---------------------------------------------------------------------------------------------------- result shape
def keep_connected(tets, keep, anchor_nodes):
    """Drop kept islands that touch no support node (they would float)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    idx = np.where(keep)[0]
    cor = tets[idx, :4]
    n = int(tets.max()) + 1
    rows = np.repeat(np.arange(len(idx)), 4)
    g = coo_matrix((np.ones(rows.size), (rows, cor.reshape(-1))), shape=(len(idx), n)).tocsr()
    _, lab = connected_components(g @ g.T, directed=False)
    good = np.unique(lab[np.isin(cor, anchor_nodes).any(1)])
    out = np.zeros_like(keep)
    out[idx[np.isin(lab, good)]] = True
    return out


def boundary_mesh(nodes, tets, keep, smooth=6):
    """Outer surface of the kept tets as a trimesh, lightly smoothed for viewing (Taubin, keeps volume)."""
    import trimesh
    t = tets[keep][:, :4]
    faces = np.vstack([t[:, [0, 2, 1]], t[:, [0, 1, 3]], t[:, [1, 2, 3]], t[:, [0, 3, 2]]])
    key = np.sort(faces, 1)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    outer = faces[cnt[inv.ravel()] == 1]
    m = trimesh.Trimesh(vertices=nodes, faces=outer, process=True)
    m.remove_unreferenced_vertices()
    if smooth:
        trimesh.smoothing.filter_taubin(m, iterations=smooth)
    m.fix_normals()
    return m


def proposal_surface(nodes, tets, keep, part_mesh=None, pitch=1.0, sigma=0.7, seed=0, max_faces=60000):
    """Clean, smooth outer surface of a proposal for the viewer: the kept tets rasterised on a voxel grid (random
    points in each tet, about 4 per voxel volume), a light Gaussian blur, then marching cubes. Tet faces straight
    from BESO make spikes where kept elements touch only at an edge."""
    import trimesh
    from scipy.ndimage import gaussian_filter
    from skimage.measure import marching_cubes
    rng = np.random.default_rng(seed)
    t = tets[keep][:, :4]
    p = nodes[t]                                              # (E, 4, 3)
    vol = np.abs(np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), p[:, 3] - p[:, 0])) / 6
    k = np.maximum(1, np.ceil(4 * vol / pitch ** 3)).astype(int)
    e = np.repeat(np.arange(len(t)), k)
    w = -np.log(rng.random((len(e), 4)))                      # uniform barycentric (Dirichlet 1,1,1,1)
    w /= w.sum(1, keepdims=True)
    pts = np.einsum("ij,ijk->ik", w, p[e])
    lo = nodes.min(0) - 2 * pitch
    ijk = np.floor((pts - lo) / pitch).astype(int)
    shape = np.ceil((nodes.max(0) + 2 * pitch - lo) / pitch).astype(int) + 1
    grid = np.zeros(shape, np.float32)
    grid[tuple(ijk.T)] = 1.0
    v, f, _, _ = marching_cubes(gaussian_filter(grid, sigma), 0.5)
    m = trimesh.Trimesh(vertices=v * pitch + lo + pitch / 2, faces=f, process=True)
    if len(m.faces) > max_faces:                              # keep the committed STLs small (a few MB)
        try:
            m = m.simplify_quadric_decimation(face_count=max_faces)
        except Exception as e:  # noqa: BLE001 (optional fast_simplification)
            print(f"  proposal surface not decimated: {e}")
    m.fix_normals()
    return m


def infill_material(mat, ps, law):
    """Effective properties of the infill core: E * rho^E_exp, strengths * rho^S_exp (estimate)."""
    r = ps["infill"]
    e, s = r ** law["E_exp"], r ** law["S_exp"]
    return dict(mat, E_xy=mat["E_xy"] * e, E_z=mat["E_z"] * e, S_xy=mat["S_xy"] * s, S_z=mat["S_z"] * s,
                T_z=mat["T_z"] * s, density=mat["density"] * r)


def wall_mask(nodes, tets, walls_mm):
    """Elements within the wall thickness of the shape's own outer surface (the slicer's perimeters)."""
    import trimesh
    from scipy.spatial import cKDTree
    m = boundary_mesh(nodes, tets, np.ones(len(tets), bool), smooth=0)
    count = int(min(2e6, m.area / 0.6 ** 2))
    smp, _ = trimesh.sample.sample_surface_even(m, count, radius=0.4)
    d, _ = cKDTree(np.vstack([smp, m.vertices])).query(nodes[tets[:, :4]].mean(1), workers=-1)
    return d <= walls_mm


def write_check_deck(path, nodes, tets, wall, fixed, loaded, force, mat, core, n, solver):
    """Quadratic-tet deck with two sections: WALL (solid) and CORE (infill), both transversely isotropic on the
    layer direction; element stresses printed per integration point (.dat) so each element is judged by its own
    material."""
    a, b = fc.orientation_axes(n)
    with open(path, "w") as f:
        f.write("*HEADING\nbiathlon stock topo_proposal check\n*NODE, NSET=NALL\n")
        for i, p in enumerate(nodes, 1):
            f.write(f"{i},{p[0]:.6f},{p[1]:.6f},{p[2]:.6f}\n")
        f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
        for i, t in enumerate(tets, 1):
            f.write(f"{i}," + ",".join(str(int(v) + 1) for v in t) + "\n")
        for name, sel in (("WALL", wall), ("CORE", ~wall)):
            f.write(f"*ELSET, ELSET={name}\n")
            _ids(f, np.where(sel)[0] + 1)
        f.write("*NSET, NSET=FIXED\n")
        _ids(f, np.asarray(fixed) + 1)
        f.write("*ORIENTATION, NAME=LAYERS, SYSTEM=RECTANGULAR\n" + ",".join(f"{v:.6f}" for v in (*a, *b)) + "\n")
        for name, m in (("WALL", mat), ("CORE", core)):
            c = fc.engineering_constants(m)
            f.write(f"*MATERIAL, NAME=M{name}\n*ELASTIC, TYPE=ENGINEERING CONSTANTS\n")
            f.write(",".join(f"{v:.6g}" for v in c[:8]) + "\n" + f"{c[8]:.6g}\n")
            f.write(f"*SOLID SECTION, ELSET={name}, MATERIAL=M{name}, ORIENTATION=LAYERS\n\n")
        f.write(f"*BOUNDARY\nFIXED,1,3\n*STEP\n*STATIC, SOLVER={solver}\n*CLOAD\n")
        for nid, w in loaded.items():
            for dof in range(3):
                if force[dof] and w:
                    f.write(f"{int(nid) + 1},{dof + 1},{force[dof] * w:.6e}\n")
        f.write("*EL PRINT, ELSET=EALL, GLOBAL=YES\nS\n*END STEP\n")


def read_dat_stress(path, n_el):
    """Mean integration-point stress per element from the .dat (sxx syy szz sxy sxz syz), returned in
    fea_check's order (sxx, syy, szz, sxy, syz, szx)."""
    acc = np.zeros((n_el, 6))
    cnt = np.zeros(n_el)
    on = False
    with open(path) as f:
        for line in f:
            if line.lstrip().startswith("stresses"):
                on = True
                continue
            if not on:
                continue
            p = line.split()
            if len(p) == 8:
                e = int(p[0]) - 1
                v = [float(x) for x in p[2:]]
                acc[e] += [v[0], v[1], v[2], v[3], v[5], v[4]]
                cnt[e] += 1
    return acc / np.maximum(cnt, 1)[:, None]


def check_sf(work: Path, tag, nodes, tets, keep, bcs, mat, core, walls_mm, n, st, solver="SPOOLES"):
    """Quadratic-tet re-solve of the kept shape under every case, walls solid and core infill (print settings);
    design-peak SF per case (fea_check's critical-distance rules)."""
    from scipy.spatial import cKDTree
    sub = tets[keep]
    used = np.unique(sub)
    new = np.full(len(nodes), -1, np.int64)
    new[used] = np.arange(len(used))
    nn, tt = nodes[used], new[sub]
    cent = nn[tt[:, :4]].mean(1)
    vol = fc.tet_volumes(nn, tt)
    wall = wall_mask(nn, tt, walls_mm)
    mass_g = float((vol[wall].sum() * mat["density"] + vol[~wall].sum() * core["density"]) / 1000)
    out = []
    for k, (fixed, ltris, force) in enumerate(bcs):
        fx = new[fixed[np.isin(fixed, used)]]
        lt = ltris[np.all(np.isin(ltris, used), 1)]
        if len(fx) == 0 or len(lt) == 0:
            out.append(0.0)                                  # load or support removed: fails
            continue
        inp = work / f"chk_{tag}_{k}.inp"
        lw = fc.load_weights(nn, new[lt])
        write_check_deck(inp, nn, tt, wall, fx, lw, force, mat, core, n, solver)
        try:
            fc.run_ccx(inp)
        except RuntimeError:
            write_check_deck(inp, nn, tt, wall, fx, lw, force, mat, core, n, "ITERATIVE CHOLESKY")
            fc.run_ccx(inp)
        S = read_dat_stress(inp.with_suffix(".dat"), len(tt))
        u = np.where(wall, fc.utilisation(S, n, mat), fc.utilisation(S, n, core))
        d_bc, _ = cKDTree(nn[fx]).query(cent, workers=-1)
        peak, _ = fc.critical_distance_peak(cent, u, vol, d_bc > st["bc_margin"], st["avg_radius"])
        out.append(1.0 / peak if peak > 0 else float("inf"))
        for ext in ("inp", "frd", "dat", "cvg", "sta", "12d", "log"):
            inp.with_suffix("." + ext).unlink(missing_ok=True)
    return out, mass_g


def panel_keep(cent, design, keep, frac, cell=4.0):
    """Recessed-panel variant (like the rear stock's 50 % panel): where BESO removed design material, keep a centred
    web of `frac` of the local thickness (across Z), so the outline stays and only the faces are pressed in."""
    key = np.floor(cent[:, :2] / cell).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    zmin = np.full(inv.max() + 1, np.inf)
    zmax = np.full(inv.max() + 1, -np.inf)
    np.minimum.at(zmin, inv, cent[:, 2])
    np.maximum.at(zmax, inv, cent[:, 2])
    mid, half = (zmin + zmax)[inv] / 2, (zmax - zmin)[inv] * frac / 2
    return keep | (design & ~keep & (np.abs(cent[:, 2] - mid) <= half))


def side_views(path, part, current, proposal, locked, mass_txt):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(21, 5))
    for ax, view in zip(axes, ("left", "right", "bottom")):
        draw_mesh(ax, current.vertices, current.faces, ["#e0e0e0"] * len(current.faces), view, alpha=0.35)
        draw_mesh(ax, proposal.vertices, proposal.faces, ["#43a047"] * len(proposal.faces), view)
        ax.set_title(view)
    fig.suptitle(f"{part.replace('_', ' ')}: BESO proposal (green) over the current part (pale); {mass_txt}", fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


# ---------------------------------------------------------------------------------------------------- main run
def run(build: Path, parts, material, cfg, st, topo, out: Path, resume=False):
    import trimesh
    out.mkdir(parents=True, exist_ok=True)
    P = fc.Params(build)
    mat_name = material or cfg["default_material"]
    mat = cfg["materials"][mat_name]
    pr = topo["print"]
    pset = pr["material_set"].get(mat_name, "final")
    hw = hardware_tree(build)
    res_path = out / "results.json"
    results = json.loads(res_path.read_text()) if res_path.exists() else {}
    if results.get("material") != mat_name:
        results = {}
    results.update({"build": build.name, "material": mat_name, "print_set": pset, "sf_min": st["sf_min"],
                    "skin_locked": bool(topo.get("skin_locked")), "panel_web": topo.get("panel_web", 0.5),
                    "parts": results.get("parts", {})})
    for part in parts:
        t0 = time.time()
        ps = pr["sets"][pset][part]
        core = infill_material(mat, ps, pr["infill_law"])
        print(f"{part}: meshing ({pset} print: {ps['walls_mm']} mm walls, {ps['infill'] * 100:.0f}% {ps['pattern']})",
              flush=True)
        size = (topo.get("mesh_size_part") or {}).get(part, topo.get("mesh_size", st["mesh_size"]))
        work = out / f"beso_{part}"
        saved_mesh = work / "mesh.npz"                        # HXT meshing is not repeatable: keep the mesh with beso's states
        if resume and saved_mesh.exists():
            z = np.load(saved_mesh)
            nodes, tets, tris = z["nodes"], z["tets"], z["tris"]
        else:
            nodes, tets, tris, _ = fc.mesh_part(build / f"{part}.step", size, min(st["mesh_min"], size / 2),
                                                 (topo.get("mesh_curvature_part") or {}).get(part, 12))
        cur = trimesh.load(build / f"{part}.stl")
        cent = nodes[tets[:, :4]].mean(1)
        sd = fc.surface_distance(cur, cent) if topo.get("skin_locked") else None
        why = classify(part, cent, cfg, st, P, hw, sd, bool(topo.get("skin_locked")))
        design = why == "design"
        cases = part_cases(part, cfg, topo)
        bcs = [case_bcs(cs, nodes, tris, build, st, P) for cs in cases.values()]
        for name, (fx, lt, _) in zip(cases, bcs):
            if len(fx) == 0 or len(lt) == 0:
                raise SystemExit(f"topo_proposal: case {name}: {len(fx)} held nodes / {len(lt)} loaded faces")
        n = fc.layer_normal(part, build)
        vol = fc.tet_volumes(nodes, tets)
        deck = work / f"{part}.inp"
        reuse = resume and saved_mesh.exists() and len(list(work.glob("file*.csv"))) > 1
        if not reuse:
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            np.savez_compressed(saved_mesh, nodes=nodes, tets=tets, tris=tris)
            write_beso_deck(deck, nodes, tets, design, bcs, mat)
        goals = sorted(topo["mass_goals"], reverse=True)
        print(f"{part}: {len(tets)} tets, {vol[design].sum() / vol.sum() * 100:.0f}% of volume free, {len(bcs)} cases; "
              f"beso to {goals[-1]}", flush=True)
        if reuse:                                             # an interrupted run: same mesh, keep beso's states
            its = read_states(work)
        else:
            its = run_beso(work, deck, mat, goals[-1], topo.get("iterations_limit", 60),
                           float(2 ** np.ceil(np.log2(1.5 * size))))   # power of two: exact sector arithmetic
        print(f"{part}: beso {len(its)} iterations ({time.time() - t0:.0f} s)", flush=True)
        dvol = vol[design].sum()
        anchors = np.unique(np.concatenate([b[0] for b in bcs]))
        solver = st.get("solver", "SPOOLES")
        full_keep = np.ones(len(tets), bool)
        sfs, m_full = check_sf(work, "full", nodes, tets, full_keep, bcs, mat, core, ps["walls_mm"], n, st, solver)
        base = {"variant": "current", "goal": 1.0, "iteration": 0, "volume_cm3": round(vol.sum() / 1000, 1),
                "mass_g": round(m_full), "sf": dict(zip(cases, [round(s, 2) for s in sfs])),
                "pass": bool(min(sfs) >= st["sf_min"])}
        print(f"  current: {base['mass_g']} g printed, min SF {min(sfs):.2f}", flush=True)
        levels = [base]
        best = {}
        for g in sorted(goals):                               # lightest first; a variant stops at its first pass
            if len(best) == 2:
                break
            hit = None
            for it, states in its:
                keep = np.array([states.get(i + 1, 1.0) >= 0.5 for i in range(len(tets))]) | ~design
                if vol[keep & design].sum() <= g * dvol + 1e-6:
                    hit = (it, keep)
                    break
            if hit is None:
                continue
            it, keep = hit
            win = keep_connected(tets, keep, anchors)
            variants = {"windows": win,
                        "panel": keep_connected(tets, panel_keep(cent, design, win, topo.get("panel_web", 0.5)), anchors)}
            for vname, kp in variants.items():
                if vname in best:
                    continue
                sfs, m = check_sf(work, f"{vname}{g:.2f}", nodes, tets, kp, bcs, mat, core, ps["walls_mm"], n, st, solver)
                rec = {"variant": vname, "goal": g, "iteration": it, "volume_cm3": round(vol[kp].sum() / 1000, 1),
                       "mass_g": round(m), "sf": dict(zip(cases, [round(s, 2) for s in sfs])),
                       "pass": bool(min(sfs) >= st["sf_min"])}
                levels.append(rec)
                print(f"  {vname} {g:.2f} (it {it}): {rec['mass_g']} g, min SF {min(sfs):.2f}", flush=True)
                if rec["pass"] and (vname not in best or rec["mass_g"] < best[vname][1]["mass_g"]):
                    best[vname] = (kp, rec)
        summary = {}
        np.savez_compressed(work / "keep.npz", **{v: kp for v, (kp, _) in best.items()})   # re-draw without re-solving
        for vname, (kp, rec) in best.items():
            surf = proposal_surface(nodes, tets, kp, cur)
            surf.export(out / f"{part}__{vname}.stl")
            saved = base["mass_g"] - rec["mass_g"]
            txt = (f"{base['mass_g']} g -> {rec['mass_g']} g printed in {mat_name} (-{saved} g, "
                   f"{saved / base['mass_g'] * 100:.0f}%), min SF {min(rec['sf'].values()):.1f}")
            side_views(out / f"{part}__{vname}.png", part, cur, surf, None,
                       f"{vname}: {txt}")
            summary[vname] = dict(rec, saved_g=saved, saved_pct=round(saved / base["mass_g"] * 100, 1), summary=txt)
            print(f"{part} {vname}: {txt}", flush=True)
        results["parts"][part] = {"levels": levels, "proposals": summary, "print": ps,
                                  "cases": {k: v.get("why", "") for k, v in cases.items()},
                                  "seconds": round(time.time() - t0)}
        res_path.write_text(json.dumps(results, indent=1))
        (out / "report.md").write_text(report_md(results))
        for f in work.glob("*"):                              # keep the beso log and conf only
            if f.name not in ("beso.log", "beso_conf.py", "Mass.png", "mesh.npz") and not f.name.startswith("file"):
                shutil.rmtree(f) if f.is_dir() else f.unlink()
        print(f"{part}: done ({time.time() - t0:.0f} s)", flush=True)
    (out / "report.md").write_text(report_md(results))
    return 0


def report_md(r):
    L = [f"# Topology proposal: {r['build']} ({r['material']}, {r['print_set']} print settings, advisory)", "",
         f"BESO on CalculiX; locked zones kept; every level re-checked with quadratic tets, solid walls and infill core "
         f"(print settings below), layer direction from the print orientation, at SF >= {r['sf_min']}. Two variants "
         f"per level: windows (cut through) and panel (recessed both faces, {r['panel_web'] * 100:.0f}% web, outline "
         "kept). Proposals never change geometry; an approved shape is rebuilt in build123d under the design rules.", "",
         "| part | print | now | windows | panel |", "|---|---|---|---|---|"]
    for part, p in r["parts"].items():
        now = p["levels"][0]
        cells = []
        for v in ("windows", "panel"):
            x = p["proposals"].get(v)
            cells.append(f"{x['mass_g']} g (-{x['saved_pct']}%), SF {min(x['sf'].values()):.1f}" if x else "none passes")
        ps = p["print"]
        L.append(f"| {part} | {ps['walls_mm']} mm walls, {ps['infill'] * 100:.0f}% {ps['pattern']} | {now['mass_g']} g, "
                 f"SF {min(now['sf'].values()):.1f} | " + " | ".join(cells) + " |")
    for part, p in r["parts"].items():
        names = list(p["levels"][0]["sf"])
        L += ["", f"## {part}", "", "Cases: " + "; ".join(f"{k} ({v})" for k, v in p["cases"].items()), "",
              "| variant | goal | iteration | volume | printed mass | " + " | ".join(names) + " | pass |",
              "|---" * (6 + len(names)) + "|"]
        for lv in p["levels"]:
            L.append(f"| {lv['variant']} | {lv['goal']} | {lv['iteration']} | {lv['volume_cm3']} cm3 | {lv['mass_g']} g | "
                     + " | ".join(f"{s:.1f}" for s in lv["sf"].values()) + f" | {'yes' if lv['pass'] else 'no'} |")
    return "\n".join(L) + "\n"


def redraw(build: Path, parts, cfg, st, topo, out: Path):
    """Re-make each proposal's STL and PNG from the saved mesh and beso states (no solving), e.g. after a change
    to how the surface is drawn. Uses the iteration results.json recorded for each variant."""
    import trimesh
    P = fc.Params(build)
    hw = hardware_tree(build)
    results = json.loads((out / "results.json").read_text())
    for part in parts:
        rp = results["parts"].get(part)
        work = out / f"beso_{part}"
        if not rp or not (work / "mesh.npz").exists():
            print(f"{part}: no saved mesh or results, run it first")
            continue
        z = np.load(work / "mesh.npz")
        nodes, tets = z["nodes"], z["tets"]
        cur = trimesh.load(build / f"{part}.stl")
        cent = nodes[tets[:, :4]].mean(1)
        design = classify(part, cent, cfg, st, P, hw) == "design"
        states = dict(read_states(work))
        cases = part_cases(part, cfg, topo)
        anchors = np.unique(np.concatenate([case_bcs(cs, nodes, z["tris"], build, st, P)[0] for cs in cases.values()]))
        for vname, rec in rp["proposals"].items():
            s = states[rec["iteration"]]
            keep = np.array([s.get(i + 1, 1.0) >= 0.5 for i in range(len(tets))]) | ~design
            keep = keep_connected(tets, keep, anchors)
            if vname == "panel":
                keep = keep_connected(tets, panel_keep(cent, design, keep, topo.get("panel_web", 0.5)), anchors)
            surf = proposal_surface(nodes, tets, keep, cur)
            surf.export(out / f"{part}__{vname}.stl")
            side_views(out / f"{part}__{vname}.png", part, cur, surf, None, f"{vname}: {rec['summary']}")
            print(f"{part} {vname}: redrawn")


# ---------------------------------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", type=Path)
    ap.add_argument("--zones", action="store_true", help="locked-zone diagram only")
    ap.add_argument("--part", action="append")
    ap.add_argument("--material")
    ap.add_argument("--mesh-size", type=float, help="override topology.mesh_size (mm)")
    ap.add_argument("--iterations", type=int, help="override topology.iterations_limit")
    ap.add_argument("--goals", type=float, nargs="+", help="override topology.mass_goals")
    ap.add_argument("--redraw", action="store_true", help="re-make the proposal STLs and PNGs from saved results")
    ap.add_argument("--resume", action="store_true", help="reuse a part's finished beso states (same mesh settings)")
    ap.add_argument("--out", type=Path, help="output folder (default <build>/fea/topo)")
    a = ap.parse_args(argv)
    cfg, st, topo = config()
    if a.mesh_size:
        topo["mesh_size"] = a.mesh_size
        topo["mesh_size_part"] = {}
    if a.iterations:
        topo["iterations_limit"] = a.iterations
    if a.goals:
        topo["mass_goals"] = a.goals
    parts = a.part or topo["parts"]
    out = a.out or a.build / "fea" / "topo"
    if a.zones:
        png, stats = zones_diagram(a.build, parts, cfg, st, topo, out)
        print(png)
        print(json.dumps(stats, indent=1))
        return 0
    if a.redraw:
        return redraw(a.build, parts, cfg, st, topo, out)
    return run(a.build, parts, a.material, cfg, st, topo, out, a.resume)


if __name__ == "__main__":
    sys.exit(main())
