"""Advisory FEA strength check of a build (Darren 2026-12-12: CalculiX + Gmsh, beso hints, advisory only).

    python3 fea_check.py out/b1                     # every case in fea_cases.yaml, PAHT-CF
    python3 fea_check.py out/b1 --material PLA      # prototype material
    python3 fea_check.py out/b1 --case sling_prone  # one case (repeatable)
    python3 fea_check.py out/b1 --moves             # move-material suggestions for every part, not only SF < 4
    python3 fea_check.py out/b1 --beso              # also a beso topology density map (needs BESO_DIR; slow:
                                                    # ~25 CalculiX runs per case, use --mesh-size 8-10)

Runs after the invariants, overhang and sliver gates and before print_export. Per load case it meshes the loaded
part's STEP with Gmsh (tet10), gives it a transversely isotropic printed material aligned to that part's print
orientation (print_export.orientation), holds the surfaces that touch the aluminium backbone and the neighbouring
part, applies the load and solves it in CalculiX. It writes out/<build>/fea/:
  report.md                  pass/fail per case (safety factor on the layer direction), pocket candidates + levers
  <case>.png                 heat map of utilisation (side and top view)
  candidates.png             where material carries almost nothing in every case (outside locked zones and skin)
  results.json               the numbers
Exit 1 if a case is below the safety factor in fea_cases.yaml. It never changes geometry: removal goes through
Darren (diagram first) as a parameter change.

Needs: ccx (CalculiX 2.2x: `brew install costerwi/homebrew-calculix/calculix-ccx` or the ccx in FreeCAD.app; CCX env var to override), and
pip gmsh. beso (github.com/calculix/beso, LGPL) is optional: BESO_DIR points at a checkout.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
CASES = HERE / "fea_cases.yaml"

# gmsh tet10 node order -> CalculiX C3D10 (Abaqus) order: the last two mid-edge nodes swap
GMSH_TO_CCX_TET10 = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]


# ---------------------------------------------------------------------------------------------------- params / config
class Params:
    """Build parameters (out/<build>/params.json) as names for the yaml expressions."""

    def __init__(self, build: Path):
        pj = json.loads((build / "params.json").read_text())
        self.values = {k: v["value_mm"] for k, v in pj["params"].items()}

    def ev(self, x):
        if isinstance(x, (int, float)):
            return float(x)
        return float(eval(str(x), {"__builtins__": {}, "abs": abs, "min": min, "max": max, "math": math}, self.values))

    def box(self, b):
        return np.array([[self.ev(b[a][0]), self.ev(b[a][1])] for a in "xyz"])


def load_config(path=CASES):
    return yaml.safe_load(Path(path).read_text())


# ---------------------------------------------------------------------------------------------------- material frame
def layer_normal(part: str, build: Path) -> np.ndarray:
    """Unit vector, in the design frame, across the print layers of `part` (printer Z in its print orientation)."""
    sys.path.insert(0, str(HERE))
    import trimesh
    import print_export as pe
    m = trimesh.load(build / f"{part}.stl")
    R, _ = pe.orientation(part, m)
    n = np.linalg.inv(R[:3, :3]) @ np.array([0.0, 0.0, 1.0])
    return n / np.linalg.norm(n)


def orientation_axes(n: np.ndarray):
    """Two in-plane axes a, b with a x b = n (CalculiX *ORIENTATION, SYSTEM=RECTANGULAR takes a and b; local 3 = n)."""
    t = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    a = np.cross(t, n)
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    return a, b


def engineering_constants(mat):
    """Transversely isotropic: 1, 2 in the layer plane, 3 across layers. Returns the 9 CalculiX constants."""
    Exy, Ez, nu = mat["E_xy"], mat["E_z"], mat["nu"]
    # nu_ij = -eps_j / eps_i under stress in i (CalculiX convention); nu_31 = nu_13 * E3 / E1 follows by symmetry
    G12 = Exy / (2 * (1 + nu))
    G13 = G23 = Ez / (2 * (1 + nu))
    return [Exy, Exy, Ez, nu, nu, nu, G12, G13, G23]


def utilisation(S: np.ndarray, n: np.ndarray, mat) -> np.ndarray:
    """Utilisation per stress tensor row (sxx, syy, szz, sxy, syz, szx): the worst of in-plane von Mises / S_xy,
    tension across the layers / S_z and shear on the layer plane / T_z. 1.0 = at the datasheet strength."""
    sxx, syy, szz, sxy, syz, szx = S.T
    vm = np.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2) + 3 * (sxy ** 2 + syz ** 2 + szx ** 2))
    T = np.stack([np.stack([sxx, sxy, szx], -1), np.stack([sxy, syy, syz], -1), np.stack([szx, syz, szz], -1)], -2)
    tn = T @ n                                   # traction on the layer plane
    sn = tn @ n                                  # normal across layers
    tau = np.linalg.norm(tn - sn[:, None] * n[None, :], axis=1)
    return np.maximum.reduce([vm / mat["S_xy"], np.clip(sn, 0, None) / mat["S_z"], tau / mat["T_z"]])


# ---------------------------------------------------------------------------------------------------- mesh
def mesh_part(step: Path, size: float, size_min: float, curvature: int = 12):
    """Tet10 mesh of a part. Returns nodes (N,3), tets (E,10) as 0-based node rows in CalculiX order, and the
    surface triangles (F,6: 3 corners then 3 mid-edge nodes). Meshes the STEP; if Gmsh can't (it fails on some
    periodic faces, e.g. the hand stop), it remeshes the STL's surface instead."""
    import gmsh
    try:
        return _gmsh_mesh(step, size, size_min, from_stl=False, curvature=curvature)
    except Exception as e:                                   # noqa: BLE001 (gmsh raises plain Exception)
        stl = step.with_suffix(".stl")
        print(f"  mesh: STEP failed ({e}); meshing {stl.name}")
        return _gmsh_mesh(stl, size, size_min, from_stl=True)


def _gmsh_mesh(path: Path, size, size_min, from_stl, curvature=12):
    import gmsh
    gmsh.initialize(["", "-v", "1"])
    try:
        gmsh.model.add("part")
        if from_stl:
            gmsh.merge(str(path))
            gmsh.model.mesh.classifySurfaces(math.radians(30), True, True, math.pi)
            gmsh.model.mesh.createGeometry()
            loop = gmsh.model.geo.addSurfaceLoop([t for _, t in gmsh.model.getEntities(2)])
            gmsh.model.geo.addVolume([loop])
            gmsh.model.geo.synchronize()
        else:
            gmsh.model.occ.importShapes(str(path))
            gmsh.model.occ.synchronize()
            gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", curvature)   # elements per 2 pi; 0 = off
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", size_min)
        gmsh.option.setNumber("Mesh.Algorithm3D", 10)       # HXT, parallel
        gmsh.option.setNumber("Mesh.Optimize", 1)
        gmsh.option.setNumber("Mesh.OptimizeNetgen", 1)     # fewer flat slivers
        gmsh.option.setNumber("General.NumThreads", os.cpu_count() or 4)
        gmsh.model.mesh.generate(3)
        gmsh.option.setNumber("Mesh.SecondOrderLinear", 1)   # straight mid-edge nodes: no inverted tets on curves
        gmsh.model.mesh.setOrder(2)
        tags, coords, _ = gmsh.model.mesh.getNodes()
        nodes = coords.reshape(-1, 3)
        row = np.zeros(int(tags.max()) + 1, dtype=np.int64)
        row[tags.astype(np.int64)] = np.arange(len(tags))
        etypes, _, enodes = gmsh.model.mesh.getElements(3)
        tets = [np.asarray(en, dtype=np.int64).reshape(-1, 10) for et, en in zip(etypes, enodes) if et == 11]
        etags = np.concatenate([np.asarray(t) for et, t in zip(etypes, gmsh.model.mesh.getElements(3)[1]) if et == 11])
        if not tets:
            raise RuntimeError("no tetrahedra")
        quality = np.asarray(gmsh.model.mesh.getElementQualities(etags.tolist(), "minSICN"))
        tets = row[np.concatenate(tets)][:, GMSH_TO_CCX_TET10]
        tris = [np.asarray(en, dtype=np.int64).reshape(-1, 6) for et, en in zip(*gmsh.model.mesh.getElements(2)[::2])
                if et == 9]
        tris = row[np.concatenate(tris)]
        return nodes, tets, tris, quality
    finally:
        gmsh.finalize()


def load_weights(nodes, tris):
    """Consistent nodal shares of a uniform traction over quadratic triangles: corners 0, mid-edge nodes 1/3 of
    each face's area share. Returns {node row: fraction of the total force}."""
    p = nodes[tris[:, :3]]
    area = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    w = {}
    for t, a in zip(tris, area / area.sum()):
        for k in t[3:]:
            w[int(k)] = w.get(int(k), 0.0) + a / 3
    return w


def in_box(pts, box):
    return np.all((pts >= box[:, 0]) & (pts <= box[:, 1]), axis=1)


def near_meshes(pts, paths, tol):
    """Mask of points within tol of any of the meshes."""
    import trimesh
    mask = np.zeros(len(pts), bool)
    for p in paths:
        m = trimesh.load(p)
        lo, hi = m.bounds[0] - tol, m.bounds[1] + tol
        cand = np.where(np.all((pts >= lo) & (pts <= hi), axis=1))[0]
        if len(cand) == 0:
            continue
        _, d, _ = trimesh.proximity.closest_point(m, pts[cand])
        inside = m.contains(pts[cand]) if m.is_watertight else np.zeros(len(cand), bool)
        mask[cand[(d <= tol) | inside]] = True
    return mask


def surface_distance(mesh, pts, spacing=0.5):
    """Approximate distance from each point to the mesh surface (KD-tree on an even surface sample; error
    about spacing / 2). trimesh's exact closest_point runs out of memory on the bigger parts."""
    import trimesh
    from scipy.spatial import cKDTree
    count = int(min(3e6, mesh.area / spacing ** 2))
    sample, _ = trimesh.sample.sample_surface_even(mesh, count, radius=spacing * 0.7)
    d, _ = cKDTree(np.vstack([sample, mesh.vertices])).query(pts, workers=-1)
    return d


def hardware_paths(build: Path, globs):
    hw = sorted((build / "hardware").glob("*.stl"))
    return [p for p in hw if any(fnmatch.fnmatch(p.stem, g) for g in globs)]


# ---------------------------------------------------------------------------------------------------- CalculiX
def write_inp(path: Path, nodes, tets, fixed, loaded, force, mat, n, extra_elsets=None, solver="ITERATIVE CHOLESKY"):
    a, b = orientation_axes(n)
    c = engineering_constants(mat)
    with open(path, "w") as f:
        f.write("*HEADING\nbiathlon stock fea_check\n*NODE, NSET=NALL\n")
        for i, p in enumerate(nodes, 1):
            f.write(f"{i},{p[0]:.6f},{p[1]:.6f},{p[2]:.6f}\n")
        f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
        for i, t in enumerate(tets, 1):
            f.write(f"{i}," + ",".join(str(int(v) + 1) for v in t) + "\n")
        for name, ids in (extra_elsets or {}).items():
            f.write(f"*ELSET, ELSET={name}\n")
            for k in range(0, len(ids), 16):
                f.write(",".join(str(int(v) + 1) for v in ids[k:k + 16]) + "\n")
        f.write("*NSET, NSET=FIXED\n")
        for k in range(0, len(fixed), 16):
            f.write(",".join(str(int(v) + 1) for v in fixed[k:k + 16]) + "\n")
        f.write("*ORIENTATION, NAME=LAYERS, SYSTEM=RECTANGULAR\n")
        f.write(",".join(f"{v:.6f}" for v in (*a, *b)) + "\n")
        f.write("*MATERIAL, NAME=PRINTED\n*ELASTIC, TYPE=ENGINEERING CONSTANTS\n")
        f.write(",".join(f"{v:.6g}" for v in c[:8]) + "\n" + f"{c[8]:.6g}\n")
        f.write(f"*DENSITY\n{mat['density'] * 1e-9:.4e}\n")
        f.write("*SOLID SECTION, ELSET=EALL, MATERIAL=PRINTED, ORIENTATION=LAYERS\n\n")
        f.write("*BOUNDARY\nFIXED,1,3\n")
        f.write(f"*STEP\n*STATIC, SOLVER={solver}\n*CLOAD\n")
        F_ = np.asarray(force, float)
        if not isinstance(loaded, dict):                      # plain node list: equal shares
            loaded = {int(k): 1.0 / len(loaded) for k in loaded}
        for nid, w in loaded.items():
            for dof in range(3):
                if F_[dof] and w:
                    f.write(f"{int(nid) + 1},{dof + 1},{F_[dof] * w:.6e}\n")
        f.write("*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n")


def find_ccx():
    """CCX env var, else ccx on PATH, else the newest versioned binary (Homebrew's costerwi tap installs ccx_2.23)."""
    if os.environ.get("CCX"):
        return os.environ["CCX"]
    if shutil.which("ccx"):
        return shutil.which("ccx")
    for d in os.environ.get("PATH", "").split(os.pathsep) + ["/opt/homebrew/bin", "/usr/local/bin"]:
        found = sorted(Path(d).glob("ccx_2.*")) if Path(d).is_dir() else []
        if found:
            return str(found[-1])
    return None


def run_ccx(job: Path):
    ccx = find_ccx()
    if not ccx:
        raise SystemExit("fea_check: CalculiX not found (brew install costerwi/homebrew-calculix/calculix-ccx, or set CCX=/path/to/ccx)")
    env = dict(os.environ, OMP_NUM_THREADS=str(os.cpu_count() or 4), CCX_NPROC_EQUATION_SOLVER=str(os.cpu_count() or 4))
    r = subprocess.run([ccx, "-i", job.stem], cwd=job.parent, env=env, capture_output=True, text=True)
    (job.parent / f"{job.stem}.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or "ERROR" in r.stdout:
        raise RuntimeError(f"ccx failed for {job.name}, see {job.stem}.log")


def read_frd(path: Path, n_nodes: int):
    """Nodal displacement (N,3) and stress (N,6: sxx syy szz sxy syz szx) from a CalculiX .frd (ASCII)."""
    U = np.zeros((n_nodes, 3))
    S = np.zeros((n_nodes, 6))
    block = None
    with open(path) as f:
        for line in f:
            if line.startswith(" -4"):
                name = line[5:13].strip()
                block = {"DISP": U, "STRESS": S}.get(name)
            elif line.startswith(" -3"):
                block = None
            elif block is not None and line.startswith(" -1"):
                nid = int(line[3:13])
                vals = [float(line[13 + 12 * k:25 + 12 * k]) for k in range(block.shape[1])]
                block[nid - 1] = vals
    return U, S


def element_util(S_nodes, tets, n, mat):
    """Utilisation per element: mean of its corner-node utilisations (smooth heat map) and its node max."""
    u_nodes = utilisation(S_nodes, n, mat)
    corner = u_nodes[tets[:, :4]]
    return u_nodes, corner.mean(1), u_nodes[tets].max(1)


def critical_distance_peak(cent, u, vol, mask, radius, top=3000):
    """Design peak by the volume method of the theory of critical distances: the highest utilisation averaged over a
    sphere of `radius` round an element. Point peaks at sharp corners grow without limit as the mesh refines; the
    averaged value settles, so the gate doesn't depend on mesh size. Returns (peak, where)."""
    from scipy.spatial import cKDTree
    idx = np.where(mask)[0]
    if len(idx) == 0:
        return 0.0, [0.0, 0.0, 0.0]
    cand = idx[np.argsort(u[idx])[-top:]]
    tree = cKDTree(cent[idx])
    best, where = 0.0, cent[cand[-1]]
    for i, nb in zip(cand, tree.query_ball_point(cent[cand], radius, workers=-1)):
        nb = idx[nb]
        val = float((u[nb] * vol[nb]).sum() / vol[nb].sum())
        if val > best:
            best, where = val, cent[i]
    return best, where


def tet_volumes(nodes, tets):
    p = nodes[tets[:, :4]]
    return np.abs(np.einsum("ij,ij->i", p[:, 1] - p[:, 0], np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 0]))) / 6.0


# ---------------------------------------------------------------------------------------------------- candidates
def candidates(part, nodes, tets, util_max, cfg, P, build, surf_dist):
    """Elements that carry almost nothing in every case, outside locked zones, the skin and hardware."""
    st = cfg["settings"]
    cent = nodes[tets[:, :4]].mean(1)
    free = util_max < st["low_util"]
    free &= surf_dist > st["skin"]
    for lb in cfg.get("locked", {}).get(part, []):
        free &= ~in_box(cent, P.box(lb))
    hw = hardware_paths(build, ["*"])
    free &= ~near_meshes(cent, hw, st["hardware_lock"])
    return free, cent


def move_suggestions(hot, idle, sf):
    """Pair each hot spot with the biggest unused idle group under a different, unlocked lever: add material at the
    one, remove about the same from the other."""
    ok = lambda g: g.get("lever") and not g["lever"].get("locked")
    out, used, added = [], set(), set()      # a lever is either added to or trimmed, never both
    for h in sorted([g for g in hot if ok(g)], key=lambda g: -g.get("util_max", 0)):
        if h["lever"]["what"] in used:
            continue
        free = [i for i, g in enumerate(idle) if ok(g) and g["lever"]["what"] not in used | added | {h["lever"]["what"]}]
        if not free:
            continue
        k = max(free, key=lambda i: idle[i]["cm3"])
        used.add(idle[k]["lever"]["what"])
        added.add(h["lever"]["what"])
        trade = round(min(idle[k]["cm3"] * 0.5, max(h["cm3"], 2.0)), 1)
        out.append({"thicken": h["lever"], "at": h["centre"], "trim": idle[k]["lever"], "trim_at": idle[k]["centre"],
                    "cm3": trade, "sf_now": round(sf, 2)})
    return out


def lever_groups(part, cent, vol, mask, cfg, P, min_cm3, util=None):
    """Elements grouped by their nearest lever (the parameter that would thicken or pocket them)."""
    levers = [lv for lv in cfg.get("levers", []) if lv["part"] == part]
    if not mask.any():
        return []
    pts, v = cent[mask], vol[mask]
    if levers:
        at = np.array([[P.ev(x) for x in lv["at"]] for lv in levers])
        idx = np.argmin(np.linalg.norm(pts[:, None, :] - at[None, :, :], axis=2), axis=1)
    else:
        idx = np.zeros(len(pts), int)
    out = []
    for k in np.unique(idx):
        sel = idx == k
        cm3 = v[sel].sum() / 1000
        if cm3 < min_cm3:
            continue
        q = pts[sel]
        lv = levers[k] if levers else None
        g = {"cm3": round(float(cm3), 1), "centre": q.mean(0).round(1).tolist(),
             "min": q.min(0).round(1).tolist(), "max": q.max(0).round(1).tolist(),
             "lever": {"what": lv["what"], "params": lv["params"], "locked": bool(lv.get("locked"))} if lv else None}
        if util is not None:
            g["util_max"] = round(float(util[mask][sel].max()), 4)
        out.append(g)
    return sorted(out, key=lambda c: -c["cm3"])


# ---------------------------------------------------------------------------------------------------- images
def heat_map(path, title, cent, val, vmax=1.0, boxes=()):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    order = np.argsort(val)
    fig, axs = plt.subplots(2, 1, figsize=(11, 6.5), constrained_layout=True)
    for ax, (i, j, lab) in zip(axs, ((0, 1, "side (X, Y)"), (0, 2, "top (X, Z)"))):
        sc = ax.scatter(cent[order, i], cent[order, j], c=np.clip(val[order], 0, vmax), s=3, cmap="viridis",
                        vmin=0, vmax=vmax, linewidths=0)
        for b in boxes:
            ax.add_patch(Rectangle((b["min"][i], b["min"][j]), b["max"][i] - b["min"][i], b["max"][j] - b["min"][j],
                                   fill=False, ec="#d6336c", lw=1.2))
        ax.set_aspect("equal")
        ax.set_title(lab, fontsize=9, loc="left", color="#444")
        ax.tick_params(labelsize=7)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.colorbar(sc, ax=axs, shrink=0.8, label="utilisation (1 = datasheet strength)")
    fig.suptitle(title, fontsize=11, x=0.02, ha="left")
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------------------------------------------- viewer layers
# Bands of utilisation relative to the part's design peak (1 / SF), low to high. view.py --fea colours them.
VIEW_BANDS = [(0.0, 0.1, "idle"), (0.1, 0.25, "low"), (0.25, 0.5, "mid"), (0.5, 1.0, "high"), (1.0, 1e9, "peak")]


def write_view_layers(folder: Path, part, nodes, tris, u_nodes, peak):
    """The part's FE surface split into stress bands, one STL per band (fea/view/<part>__<band>.stl), so the 3D viewer
    can show where the part works hard (high, peak: at or above the design peak, mostly at load and support points) and
    where material idles. Uses the FE surface (a few MB a build), not the print STL."""
    import trimesh
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{part}__*.stl"):
        old.unlink()
    rel = u_nodes / peak if peak > 0 else u_nodes
    corners = tris[:, :3]
    tri_rel = rel[corners].mean(1)
    for lo, hi, name in VIEW_BANDS:
        sel = (tri_rel >= lo) & (tri_rel < hi)
        if sel.any():
            m = trimesh.Trimesh(vertices=nodes, faces=corners[sel], process=False)
            m.remove_unreferenced_vertices()
            m.export(folder / f"{part}__{name}.stl")


# ---------------------------------------------------------------------------------------------------- beso (optional)
def run_beso(work: Path, inp: Path, design_ids, mat, mass_goal=0.6):
    """beso (github.com/calculix/beso) on one case's deck: DESIGN elements may go, LOCKED stay. Returns the final
    state (1 kept, 0 removed) per element, or None when BESO_DIR is not set."""
    bd = os.environ.get("BESO_DIR")
    if len(design_ids) == 0:
        print("  beso: the whole part is locked, skipped")
        return None
    if not bd:
        print("  beso: BESO_DIR not set, skipped")
        return None
    run = (work / "beso").resolve()
    run.mkdir(exist_ok=True)
    for f in Path(bd).glob("beso_*.py"):
        if f.name != "beso_conf.py":
            shutil.copy(f, run / f.name)
    shutil.copy(inp, run / inp.name)
    ccx = find_ccx()
    elastic = "*ELASTIC \\n" + f"{mat['E_xy']:.6g}, {mat['nu']}"
    (run / "beso_conf.py").write_text(f'''
path = "{run}"
path_calculix = "{ccx}"
file_name = "{inp.name}"
elset_name = "DESIGN"
domain_optimized[elset_name] = True
domain_density[elset_name] = [{mat['density'] * 1e-9 * 1e-6:.3e}, {mat['density'] * 1e-9:.3e}]
domain_thickness[elset_name] = [1.0, 1.0]
domain_offset[elset_name] = 0.0
domain_orientation[elset_name] = []
domain_FI[elset_name] = []
domain_material[elset_name] = ["*ELASTIC \\n{mat['E_xy'] * 1e-6:.6g}, {mat['nu']}", "{elastic}"]
domain_same_state[elset_name] = False
elset_name = "LOCKED"
domain_optimized[elset_name] = False
domain_density[elset_name] = [{mat['density'] * 1e-9 * 1e-6:.3e}, {mat['density'] * 1e-9:.3e}]
domain_thickness[elset_name] = [1.0, 1.0]
domain_offset[elset_name] = 0.0
domain_orientation[elset_name] = []
domain_FI[elset_name] = []
domain_material[elset_name] = ["*ELASTIC \\n{mat['E_xy'] * 1e-6:.6g}, {mat['nu']}", "{elastic}"]
domain_same_state[elset_name] = False
mass_goal_ratio = {mass_goal}
filter_list = [["simple", "auto"]]
optimization_base = "stiffness"
iterations_limit = 25
save_iteration_results = 0
save_resulting_format = "csv"
cpu_cores = 0
''')
    r = subprocess.run([sys.executable, "beso_main.py"], cwd=run, capture_output=True, text=True)
    (run / "beso.log").write_text(r.stdout + r.stderr)
    csvs = sorted(run.glob("*state*.csv")) or sorted(run.glob("*.csv"))
    if r.returncode != 0 or not csvs:
        print("  beso: failed, see beso/beso.log")
        return None
    states = {}
    rows = csvs[-1].read_text().splitlines()
    col = [h.strip() for h in rows[0].split(",")].index("element_state")
    for line in rows[1:]:
        parts = [p.strip() for p in line.split(",")]
        if parts and parts[0].isdigit():
            states[int(parts[0])] = float(parts[col])
    return states


# ---------------------------------------------------------------------------------------------------- main
def run(build: Path, case_names=None, material=None, beso=False, cfg_path=CASES, mesh_size=None, keep=False, moves_always=False):
    cfg = load_config(cfg_path)
    st = cfg["settings"]
    P = Params(build)
    mat_name = material or cfg["default_material"]
    mat = cfg["materials"][mat_name]
    work = build / "fea"
    work.mkdir(exist_ok=True)
    cases = {k: v for k, v in cfg["cases"].items() if not case_names or k in case_names}
    results = {"build": build.name, "material": mat_name, "sf_min": st["sf_min"], "cases": {}, "parts": {}}
    old = work / "results.json"
    if case_names and old.exists():                          # a partial run updates the last full report
        prev = json.loads(old.read_text())
        if prev.get("material") == mat_name:
            results["cases"].update({k: v for k, v in prev["cases"].items() if k not in cases})
            results["parts"].update(prev.get("parts", {}))
    meshes, per_part_util, per_part_hot, per_part_nodes = {}, {}, {}, {}
    for name, cs in cases.items():
        t0 = time.time()
        part = cs["part"]
        if part not in meshes:
            size = mesh_size or st.get("mesh_size_part", {}).get(part, st["mesh_size"])
            nodes, tets, tris, quality = mesh_part(build / f"{part}.step", size, min(st["mesh_min"], size / 2))
            import trimesh
            sm = trimesh.load(build / f"{part}.stl")
            cent = nodes[tets[:, :4]].mean(1)
            sd = surface_distance(sm, cent)
            meshes[part] = (nodes, tets, tris, sd, layer_normal(part, build), quality)
        nodes, tets, tris, sd, n, quality = meshes[part]
        surf = np.unique(tris)
        sp = nodes[surf]
        held = near_meshes(sp, hardware_paths(build, cs["support"].get("hardware", [])), st["support_tol"])
        for b in cs["support"].get("boxes", []):
            held |= in_box(sp, P.box(b))
        fixed = surf[held]
        is_held = np.zeros(len(nodes), bool)
        is_held[fixed] = True
        lbox = P.box(cs["load"]["box"])
        ltris = tris[np.all(in_box(nodes[tris.reshape(-1)], lbox).reshape(-1, 6), axis=1) & ~is_held[tris].any(1)]
        if len(fixed) == 0 or len(ltris) == 0:
            raise SystemExit(f"fea_check: case {name}: {len(fixed)} held nodes / {len(ltris)} loaded faces; fix fea_cases.yaml")
        loaded = load_weights(nodes, ltris)
        force = [P.ev(v) for v in cs["load"]["force"]]
        cent = nodes[tets[:, :4]].mean(1)
        locked = np.zeros(len(tets), bool)
        for lb in cfg.get("locked", {}).get(part, []):
            locked |= in_box(cent, P.box(lb))
        locked |= sd <= st["skin"]
        inp = work / f"{name}.inp"
        write_inp(inp, nodes, tets, fixed, loaded, force, mat, n,
                  extra_elsets={"DESIGN": np.where(~locked)[0], "LOCKED": np.where(locked)[0]},
                  solver=st.get("solver", "SPOOLES"))
        try:
            run_ccx(inp)
        except RuntimeError:                               # direct solver out of memory: rerun with the iterative one
            print(f"  {name}: {st.get('solver', 'SPOOLES')} failed, retrying with ITERATIVE CHOLESKY (slower)")
            write_inp(inp, nodes, tets, fixed, loaded, force, mat, n,
                      extra_elsets={"DESIGN": np.where(~locked)[0], "LOCKED": np.where(locked)[0]},
                      solver="ITERATIVE CHOLESKY")
            run_ccx(inp)
        U, S = read_frd(work / f"{name}.frd", len(nodes))
        u_nodes, u_el, u_el_max = element_util(S, tets, n, mat)
        from scipy.spatial import cKDTree
        d_bc, _ = cKDTree(nodes[fixed]).query(cent, workers=-1)
        away = d_bc > st["bc_margin"]                      # stress at the held edges is singular (loads are spread)
        away &= quality >= st["min_quality"]               # a flat sliver tet gives a false hot spot
        vol_el = tet_volumes(nodes, tets)
        peak, worst = critical_distance_peak(cent, u_el, vol_el, away, st["avg_radius"])
        sf = 1.0 / peak if peak > 0 else float("inf")
        heat_map(work / f"{name}.png", f"{name}: {part}, {mat_name}, {np.linalg.norm(force):.0f} N "
                 f"(design SF {sf:.1f})", cent, u_el, vmax=max(0.5, min(1.0, 2 * peak)))
        results["cases"][name] = {
            "part": part, "why": cs.get("why", ""), "force_N": [round(f, 1) for f in force],
            "held_nodes": int(len(fixed)), "loaded_faces": int(len(ltris)),
            "elements": int(len(tets)), "design_peak_util": round(peak, 4), "raw_max_util": round(float(u_el_max.max()), 4),
            "safety_factor": round(sf, 2), "pass": bool(sf >= st["sf_min"]),
            "worst_at": worst.round(1).tolist(), "max_disp_mm": round(float(np.linalg.norm(U, axis=1).max()), 3),
            "seconds": round(time.time() - t0, 1)}
        per_part_util[part] = np.maximum(per_part_util.get(part, np.zeros(len(tets))), u_el)
        per_part_nodes[part] = np.maximum(per_part_nodes.get(part, np.zeros(len(nodes))), u_nodes)
        per_part_hot[part] = np.maximum(per_part_hot.get(part, np.zeros(len(tets))), np.where(away, u_el, 0.0))
        if beso:
            states = run_beso(work, inp, np.where(~locked)[0], mat)
            if states:
                keep = np.array([states.get(i + 1, 1.0) for i in range(len(tets))])
                heat_map(work / f"{name}_beso.png", f"{name}: beso density hint (1 kept, 0 removable)", cent, keep)
                results["cases"][name]["beso_removed_cm3"] = round(float(tet_volumes(nodes, tets)[keep < 0.5].sum() / 1000), 1)
        if not keep:
            for ext in ("inp", "frd", "dat", "cvg", "sta", "12d"):
                (work / f"{name}.{ext}").unlink(missing_ok=True)
        print(f"  {name:16s} {part:11s} SF {sf:6.2f} {'PASS' if sf >= st['sf_min'] else 'FAIL'}  ({time.time() - t0:.0f} s)")

    all_boxes = []
    for part, u in per_part_util.items():
        nodes, tets, tris, sd, n, _ = meshes[part]
        free, cent = candidates(part, nodes, tets, u, cfg, P, build, sd)
        vol = tet_volumes(nodes, tets)
        cl = lever_groups(part, cent, vol, free, cfg, P, st["cluster_min_cm3"])
        part_sf = min(c["safety_factor"] for c in results["cases"].values() if c["part"] == part)
        peak_u = 1.0 / part_sf if part_sf > 0 else 0.0
        uh = per_part_hot[part]                             # away from held faces and bad tets
        hot = lever_groups(part, cent, vol, uh >= st["hot_frac"] * peak_u, cfg, P, 0.0, util=uh)
        moves = move_suggestions(hot, cl, part_sf) if (moves_always or part_sf < st["sf_comfort"]) else []
        results["parts"][part] = {"volume_cm3": round(float(vol.sum() / 1000), 1), "sf": part_sf,
                                  "candidate_cm3": round(float(vol[free].sum() / 1000), 1), "groups": cl,
                                  "hot_spots": hot, "moves": moves}
        all_boxes += [dict(c, part=part) for c in cl]
        heat_map(work / f"candidates_{part}.png", f"{part}: max utilisation over its cases; pink boxes = pocket candidates by lever",
                 cent, u, vmax=0.5, boxes=cl)
        write_view_layers(work / "view", part, nodes, tris, per_part_nodes[part], 1.0 / part_sf if part_sf else 1.0)
    (work / "results.json").write_text(json.dumps(results, indent=1))
    (work / "report.md").write_text(report_md(results, cfg))
    return results


def report_md(r, cfg):
    st = cfg["settings"]
    L = [f"# FEA strength check: {r['build']} ({r['material']})", "",
         "Advisory (Darren 2026-12-12). Loads are estimates; the safety factor is on the weakest printed direction "
         f"(layers), gate {st['sf_min']}. Design peak = highest utilisation averaged over a {st['avg_radius']} mm sphere "
         "(critical-distance volume method, so it doesn't depend on mesh size), "
         f"for elements more than {st['bc_margin']} mm from the held surfaces, where stress is singular; the raw max "
         "is in results.json).", "",
         "| Case | Part | Load (N) | Design SF | Result | Worst at (X, Y, Z) | Max disp (mm) |", "|---|---|---|---|---|---|---|"]
    for k, c in r["cases"].items():
        L.append(f"| {k} | {c['part']} | {c['force_N']} | {c['safety_factor']} | {'pass' if c['pass'] else '**FAIL**'} | "
                 f"{c['worst_at']} | {c['max_disp_mm']} |")
    L += ["", "## Suggestions (advice only)", "",
          "Regions below "
          f"{st['low_util']:.0%} utilisation in every case, deeper than {st['skin']} mm, outside locked zones and "
          f"{st['hardware_lock']} mm from any bought part. Interior material is already infill, so a candidate is worth a "
          "pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram "
          "and Darren's OK, as a parameter change, then the normal gates.", ""]
    L += ["## Move material (strength for the same weight)", "",
          f"Parts below SF {st['sf_comfort']} get suggestions to thicken their hot spots (utilisation at least "
          f"{st['hot_frac']:.0%} of the part's peak) with material taken from idle regions, so weight stays the same. "
          "Volumes are a starting size, not a calculation: rerun the check after the change.", ""]
    any_move = False
    for part, p in r["parts"].items():
        hs = ", ".join(f"{h['lever']['what'] if h.get('lever') else 'no lever'} (peak {h.get('util_max', 0):.2f})"
                       for h in p.get("hot_spots", [])[:3])
        if p.get("moves"):
            any_move = True
            L.append(f"### {part} (SF {p['sf']})")
            for m in p["moves"]:
                th = f"{m['thicken']['what']} ({', '.join(m['thicken']['params'])})" if m["thicken"] else "hot spot"
                tr = f"{m['trim']['what']} ({', '.join(m['trim']['params'])})" if m["trim"] else "idle region"
                L.append(f"- Add about {m['cm3']} cm³ at the {th} near {m['at']}; remove the same from the {tr} "
                         f"near {m['trim_at']}.")
            L.append("")
        else:
            L.append(f"- {part}: SF {p.get('sf', '?')}, no reinforcement needed. Hot spots: {hs or 'none'}.")
    if not any_move:
        L.append("")
    L += ["## Idle material by lever", ""]
    for part, p in r["parts"].items():
        L.append(f"### {part}: {p['candidate_cm3']} of {p['volume_cm3']} cm³ below threshold")
        if not p["groups"]:
            L.append("Nothing large enough to matter.")
        for c in p["groups"][:8]:
            lv = c.get("lever")
            L.append(f"- {c['cm3']} cm³ around {c['centre']} (X {c['min'][0]}..{c['max'][0]}), nearest lever: "
                     + (f"{lv['what']} ({', '.join(lv['params'])})" if lv else "none defined"))
        L.append("")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", type=Path)
    ap.add_argument("--case", action="append")
    ap.add_argument("--material")
    ap.add_argument("--mesh-size", type=float)
    ap.add_argument("--beso", action="store_true")
    ap.add_argument("--moves", action="store_true", help="move-material suggestions for every part, whatever its SF")
    ap.add_argument("--keep", action="store_true", help="keep the CalculiX deck and results (.inp, .frd) in fea/")
    a = ap.parse_args(argv)
    r = run(a.build, a.case, a.material, a.beso, mesh_size=a.mesh_size, keep=a.keep, moves_always=a.moves)
    print(f"report: {a.build / 'fea' / 'report.md'}")
    return 0 if all(c["pass"] for c in r["cases"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
