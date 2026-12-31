"""Advisory strength check of a build (Darren 2026-12-12: CalculiX + Gmsh, beso hints, advisory only).

    python3 fea_check.py out/b1                     # the quick cases (4) + every joint hand check, PAHT-CF
    python3 fea_check.py out/b1 --all --jobs 4      # every case in fea_cases.yaml (about 26): run this for a design change
    python3 fea_check.py out/b1 --material PLA      # prototype material and print settings
    python3 fea_check.py out/b1 --case sling_prone  # one case (repeatable); keeps other results of the same geometry
    python3 fea_check.py out/b1 --solid             # solid plastic instead of walls + infill (the method before 2026-12-30)
    python3 fea_check.py out/b1 --all --out DIR --layers rear_stock=0,0,1     # another print position: layers stacked
                                                    # along that direction (stock frame); DIR keeps the real report safe
    python3 fea_check.py out/b1 --joints-only       # redo the joint hand checks on the last results (seconds), after a
                                                    # change to joint_checks.py
    python3 fea_check.py out/b1 --check-version     # do the results belong to this geometry? Exit 1 if not
    python3 fea_check.py out/b1 --moves             # move-material suggestions for every part, not only SF < 4
    python3 fea_check.py out/b1 --beso              # also a beso topology density map (needs BESO_DIR; slow:
                                                    # ~25 CalculiX runs per case, use --mesh-size 8-10; solid plastic)

Runs after the invariants, overhang and sliver gates and after print_export, because it reads the strength zones back
from the print files. Per load case it meshes the loaded
part's STEP with Gmsh (tet10), gives it a transversely isotropic printed material aligned to that part's print
orientation (print_export.orientation), solid in the walls and weaker in the infill core, holds the surfaces the case
names, applies the load and solves it in CalculiX. The joints between the parts are hand calculations in
joint_checks.py. It writes out/<build>/fea/:
  report.md                  geometry version, pass/fail per case and joint, what did not run, pocket candidates + levers
  <case>.png                 heat map of utilisation (side and top view)
  candidates_<part>.png      where material carries almost nothing in every case (outside locked zones and skin)
  results.json               the numbers, with the geometry they came from
Exit 1 if a case or joint is below the safety factor in fea_cases.yaml. It never changes geometry: removal goes through
Darren (diagram first) as a parameter change.

Needs: ccx (CalculiX 2.2x: `brew install costerwi/homebrew-calculix/calculix-ccx`, `apt install calculix-ccx`, or the
ccx in FreeCAD.app; CCX env var to override), and pip gmsh. beso (github.com/calculix/beso, LGPL) is optional: BESO_DIR
points at a checkout.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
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


# ---------------------------------------------------------------------------------------------------- geometry version
def step_hash(path: Path) -> str:
    """Short hash of a STEP's geometry: the DATA section only, so the date in the header doesn't count."""
    data = Path(path).read_bytes()
    i = data.find(b"DATA;")
    return hashlib.sha256(data[max(i, 0):]).hexdigest()[:12]


def geometry_stamp(build: Path) -> dict:
    """What geometry a result came from: design revision, a hash per part's STEP and one of the parameter values.
    No athlete name or club: results get shared."""
    pj = json.loads((build / "params.json").read_text())
    vals = json.dumps({k: v["value_mm"] for k, v in sorted(pj["params"].items())}).encode()
    parts = sorted(p for p in build.glob("*.step") if p.stem not in ("stock_assembly", "bolt_caps"))
    return {"revision": (pj.get("marking") or {}).get("revision", "?"), "params": hashlib.sha256(vals).hexdigest()[:12],
            "parts": {p.stem: step_hash(p) for p in parts}}


def inputs_hash(cfg, name) -> str:
    """Short hash of everything in the yaml that a case's result depends on: its loads and holds, the strengths, the
    print settings, the part's strength zones, the mesh settings and, for a joint case, the joint inputs."""
    import strength_zones as SZ
    cs = cfg["cases"].get(name)
    # the energy limit accepts or refuses a solve, it doesn't change one: held at its first value here, so tightening it
    # doesn't outdate sound results (outdated_inputs checks each result's own error against the limit instead)
    st = dict(cfg["settings"], energy_tol=0.02)
    use = [cs, st, cfg["materials"], cfg.get("print"), SZ.load().get(cs["part"]) if cs else None] \
         + ([cfg["joints"]] if cs and "joint" in cs else [])
    return hashlib.sha256(json.dumps(use, sort_keys=True).encode()).hexdigest()[:12]


def outdated_inputs(results: dict, cfg) -> list[str]:
    """Cases whose loads, strengths or settings changed in the yaml since they ran, or whose solve is off by more energy
    than the limit allows now."""
    return [k for k, c in results.get("cases", {}).items() if c.get("inputs") != inputs_hash(cfg, k)
            or c.get("energy_error", 1.0) > cfg["settings"]["energy_tol"]]


def stale(results: dict, stamp: dict) -> list[str]:
    """Why results do not belong to this geometry; empty when they do. Old results without a stamp are stale."""
    old = results.get("geometry")
    if not old:
        return ["the results carry no geometry version"]
    out = [f"{p}: {old['parts'].get(p, 'none')} then, {h} now" for p, h in stamp["parts"].items() if old["parts"].get(p) != h]
    if old.get("params") != stamp["params"]:
        out.append("parameters changed")
    return out


# ---------------------------------------------------------------------------------------------------- print settings
def print_profile(cfg, part, mat_name, set_name=None):
    """Walls and infill of a part: {walls_mm, infill}, or None for solid plastic."""
    pr = cfg.get("print")
    if not pr or set_name == "solid":
        return None
    return pr["sets"][set_name or pr["material_set"][mat_name]].get(part)


def core_factors(profile, law):
    """(stiffness, strength) of the infill core as a share of solid plastic: rho ** exponent."""
    return profile["infill"] ** law["E_exp"], profile["infill"] ** law["S_exp"]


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


def parse_layers(items, parts=None) -> dict:
    """["part=X,Y,Z", ...] -> {part: unit vector across the layers, in the stock's frame}."""
    out = {}
    for it in items or []:
        part, _, vec = it.partition("=")
        try:
            v = np.array([float(x) for x in vec.split(",")])
        except ValueError:
            v = np.zeros(0)
        if len(v) != 3 or np.linalg.norm(v) < 1e-9 or (parts is not None and part not in parts):
            raise SystemExit(f"fea_check: --layers {it}: want part=X,Y,Z, a part of the stock and a direction")
        out[part] = v / np.linalg.norm(v)
    return out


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
def mesh_part(step: Path, size: float, size_min: float, refine=(), curvature: int = 12):
    """Tet10 mesh of a part. Returns nodes (N,3), tets (E,10) as 0-based node rows in CalculiX order, and the
    surface triangles (F,6: 3 corners then 3 mid-edge nodes). Meshes the STEP; if Gmsh can't (it fails on some
    periodic faces, e.g. the hand stop), it remeshes the STL's surface instead. refine: [(box, size)], finer inside. curvature:
    elements round a full circle on curved faces."""
    import gmsh
    try:
        return without_flat(*_gmsh_mesh(step, size, size_min, from_stl=False, refine=refine, curvature=curvature))
    except Exception as e:                                   # noqa: BLE001 (gmsh raises plain Exception)
        stl = step.with_suffix(".stl")
        print(f"  mesh: STEP failed ({e}); meshing {stl.name}")
        return without_flat(*_gmsh_mesh(stl, size, size_min, from_stl=True, refine=refine))


FLAT = 1e-6      # minSICN: a tetrahedron flatter than this has no volume and CalculiX refuses the whole mesh


def without_flat(nodes, tets, tris, quality):
    """Drop tetrahedra with no volume, and surface triangles on nodes no element uses any more. Gmsh leaves one now and
    then (the right-handed main body: 2e-12 mm3), and CalculiX then stops with "nonpositive jacobian determinant". The
    neighbours keep meeting at the flat one's corners, so nothing opens up; anything with real volume is an error."""
    keep = quality > FLAT
    if keep.all():
        return nodes, tets, tris, quality
    vol = tet_volumes(nodes, tets)
    lost = vol[~keep].sum() / vol.sum()
    if lost > 1e-9:
        raise SystemExit(f"fea_check: {(~keep).sum()} broken elements hold {lost:.1e} of the volume; change the mesh size")
    print(f"  mesh: dropped {(~keep).sum()} flat element(s) without volume")
    tets = tets[keep]
    used = np.zeros(len(nodes), bool)
    used[tets] = True
    return nodes, tets, tris[used[tris].all(1)], quality[keep]


def _gmsh_mesh(path: Path, size, size_min, from_stl, refine=(), curvature=12):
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
            gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", curvature)
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", size_min)
        ids = []
        for box, fine in refine:
            fld = gmsh.model.mesh.field.add("Box")
            for a, ax in enumerate("XYZ"):
                gmsh.model.mesh.field.setNumber(fld, f"{ax}Min", float(max(box[a, 0], -1e4)))
                gmsh.model.mesh.field.setNumber(fld, f"{ax}Max", float(min(box[a, 1], 1e4)))
            gmsh.model.mesh.field.setNumber(fld, "VIn", fine)
            gmsh.model.mesh.field.setNumber(fld, "VOut", size)
            gmsh.model.mesh.field.setNumber(fld, "Thickness", 2 * size)
            ids.append(fld)
        if ids:
            low = gmsh.model.mesh.field.add("Min")
            gmsh.model.mesh.field.setNumbers(low, "FieldsList", ids)
            gmsh.model.mesh.field.setAsBackgroundMesh(low)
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


# 6-point rule on a triangle (degree 4): enough for a linear pressure times quadratic shape functions
_A, _B = 0.445948490915965, 0.091576213509771
TRI_PTS = np.array([[_A, _A], [1 - 2 * _A, _A], [_A, 1 - 2 * _A], [_B, _B], [1 - 2 * _B, _B], [_B, 1 - 2 * _B]])
TRI_WTS = np.array([0.223381589678011] * 3 + [0.109951743655322] * 3)


def pressure_shares(nodes, tris, pressure):
    """Nodal forces of a pressure that varies over straight-sided quadratic triangles (work-equivalent).
    pressure(points) -> MPa. Returns {node row: N}."""
    p = nodes[tris[:, :3]]
    area = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    out = {}
    for (r, s), w in zip(TRI_PTS, TRI_WTS):
        t = 1 - r - s
        N = np.array([t * (2 * t - 1), r * (2 * r - 1), s * (2 * s - 1), 4 * t * r, 4 * r * s, 4 * s * t])
        q = pressure(t * p[:, 0] + r * p[:, 1] + s * p[:, 2]) * area * w
        for k in range(6):
            for node, f in zip(tris[:, k], q * N[k]):
                out[int(node)] = out.get(int(node), 0.0) + f
    return out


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
def write_inp(path: Path, nodes, tets, fixed, loaded, force, mat, n, extra_elsets=None, solver="ITERATIVE CHOLESKY",
              core=None, core_E=1.0):
    """fixed: node rows held in X, Y, Z, or {row: (dofs)}. loaded: rows or {row: share} of `force`; with force None,
    {row: (Fx, Fy, Fz)} in N. core: mask of infill elements, core_E times as stiff as the walls."""
    a, b = orientation_axes(n)
    held = fixed if isinstance(fixed, dict) else {int(k): (1, 2, 3) for k in fixed}
    core = np.zeros(len(tets), bool) if core is None else core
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
        for name, sel in (("WALL", ~core), ("CORE", core)):
            ids = np.where(sel)[0]
            if len(ids):
                f.write(f"*ELSET, ELSET={name}\n")
            for k in range(0, len(ids), 16):
                f.write(",".join(str(int(v) + 1) for v in ids[k:k + 16]) + "\n")
        f.write("*ORIENTATION, NAME=LAYERS, SYSTEM=RECTANGULAR\n")
        f.write(",".join(f"{v:.6f}" for v in (*a, *b)) + "\n")
        for name, sel, e in (("WALL", ~core, 1.0), ("CORE", core, core_E)):
            if not sel.any():
                continue
            c = engineering_constants(dict(mat, E_xy=mat["E_xy"] * e, E_z=mat["E_z"] * e))
            f.write(f"*MATERIAL, NAME=M{name}\n*ELASTIC, TYPE=ENGINEERING CONSTANTS\n")
            f.write(",".join(f"{v:.6g}" for v in c[:8]) + "\n" + f"{c[8]:.6g}\n")
            f.write(f"*DENSITY\n{mat['density'] * 1e-9:.4e}\n")
            f.write(f"*SOLID SECTION, ELSET={name}, MATERIAL=M{name}, ORIENTATION=LAYERS\n\n")
        f.write("*BOUNDARY\n")
        for nid, dofs in held.items():
            for d in dofs:
                f.write(f"{int(nid) + 1},{d}\n")
        f.write(f"*STEP\n*STATIC, SOLVER={solver}\n*CLOAD\n")
        if force is not None:
            F_ = np.asarray(force, float)
            if not isinstance(loaded, dict):                  # plain node list: equal shares
                loaded = {int(k): 1.0 / len(loaded) for k in loaded}
            loaded = {nid: F_ * w for nid, w in loaded.items()}
        for nid, fv in loaded.items():
            for dof in range(3):
                if fv[dof]:
                    f.write(f"{int(nid) + 1},{dof + 1},{fv[dof]:.6e}\n")
        f.write("*EL PRINT, ELSET=EALL, GLOBAL=YES\nS\n")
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


def run_ccx(job: Path, threads=None):
    ccx = find_ccx()
    if not ccx:
        raise SystemExit("fea_check: CalculiX not found (brew install costerwi/homebrew-calculix/calculix-ccx, or set CCX=/path/to/ccx)")
    env = dict(os.environ, OMP_NUM_THREADS=str(threads or os.cpu_count() or 4),
               CCX_NPROC_EQUATION_SOLVER=str(threads or os.cpu_count() or 4))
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


def read_dat_stress(path: Path, n_el: int):
    """Stress at each element's 4 integration points (E, 4, 6: sxx syy szz sxy syz szx) from the .dat. Not averaged
    with neighbours, so an infill element is never judged on its wall's stress."""
    text = Path(path).read_text()
    head = text.index("stresses")
    rows = np.array(text[text.index("\n", head):].split(), float).reshape(-1, 8)
    out = np.zeros((n_el, 4, 6))
    out[rows[:, 0].astype(int) - 1, rows[:, 1].astype(int) - 1] = rows[:, [2, 3, 4, 5, 7, 6]]    # file: xy, xz, yz
    return out


def stored_energy(S_ip, vol, n, mat, stiffness) -> float:
    """Elastic energy in the elements (N mm) from their stresses. In a correct solution it equals the work of the loads,
    1/2 sum f u; a broken solve doesn't balance. stiffness: each element's share of solid plastic's."""
    a, b = orientation_axes(n)
    R = np.stack([a, b, n])
    s = S_ip.reshape(-1, 6)
    T = np.stack([np.stack([s[:, 0], s[:, 3], s[:, 5]], -1), np.stack([s[:, 3], s[:, 1], s[:, 4]], -1),
                  np.stack([s[:, 5], s[:, 4], s[:, 2]], -1)], -2)
    T = R @ T @ R.T
    E1, _, E3, n12, n13, _, G12, G13, _ = engineering_constants(mat)
    s1, s2, s3 = T[:, 0, 0], T[:, 1, 1], T[:, 2, 2]
    w = 0.5 * ((s1 ** 2 + s2 ** 2 - 2 * n12 * s1 * s2 - 2 * n13 * (s1 + s2) * s3) / E1 + s3 ** 2 / E3
               + T[:, 0, 1] ** 2 / G12 + (T[:, 0, 2] ** 2 + T[:, 1, 2] ** 2) / G13)
    return float((w.reshape(S_ip.shape[:2]).mean(1) / stiffness * vol).sum())


def element_util(S_ip, tets, n, mat, strength, n_nodes):
    """Utilisation per node (mean of its elements, for the pictures), per element (mean of its integration points) and
    the element's worst point. strength: each element's strength as a share of solid plastic."""
    u = utilisation(S_ip.reshape(-1, 6), n, mat).reshape(-1, S_ip.shape[1]) / strength[:, None]
    mean = u.mean(1)
    tot, cnt = np.zeros(n_nodes), np.zeros(n_nodes)
    np.add.at(tot, tets, mean[:, None])
    np.add.at(cnt, tets, 1.0)
    return tot / np.maximum(cnt, 1), mean, u.max(1)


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
def solve_checked(name, attempt, solver, tol):
    """Solve until the energy in the elements equals the loads' work. SPOOLES returns nonsense without an error now and then:
    twice in the first 50 or so solves of issue #107 (rear_channel_hook: SF 0.09, then 2.18), 8 times in 163 in issue
    #124 with the energy off by 3 % to 16000 %, plus one off by 0.46 %. A wrong answer usually comes
    right when solved again, so it gets one more go before the slow iterative solver; running out of memory doesn't.
    attempt(how) -> (work, stored, solution). Returns solution, work, the share it is off by, and the solver used."""
    tries, no_memory = ([solver] * 2 if solver == "SPOOLES" else [solver]) + ["ITERATIVE CHOLESKY"], set()
    for how in tries:
        if how in no_memory:
            continue
        try:
            work_done, stored, solution = attempt(how)
        except RuntimeError:
            print(f"  {name}: {how} failed", flush=True)
            no_memory.add(how)
            continue
        off = abs(stored - work_done) / max(abs(work_done), 1e-12)
        if off <= tol:                                     # also false for NaN
            return solution, work_done, off, how
        print(f"  {name}: {how} gave a wrong solution (energy off by {off:.1%})", flush=True)
    raise SystemExit(f"fea_check: case {name}: no solver gave a balanced solution")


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


# ---------------------------------------------------------------------------------------------------- one case
class PartMesh:
    """A part's mesh and what every case on it shares."""

    def __init__(self, build, part, size, size_min, refine=(), curvature=12, layers=None):
        import trimesh
        self.nodes, self.tets, self.tris, self.quality = mesh_part(build / f"{part}.step", size, size_min, refine, curvature)
        self.cent = self.nodes[self.tets[:, :4]].mean(1)
        self.depth = surface_distance(trimesh.load(build / f"{part}.stl"), self.cent)
        self.n = layer_normal(part, build) if layers is None else layers
        self.vol = tet_volumes(self.nodes, self.tets)
        self.surf = np.unique(self.tris)

    def core(self, profile, zones):
        """Infill elements: deeper than the walls and outside the 100 % strength zones. A denser zone below 100 % (the
        wrist) stays at the part's own infill, the safe side."""
        import strength_zones as SZ
        if not profile or profile["infill"] >= 1:
            return np.zeros(len(self.tets), bool)
        return (self.depth > profile["walls_mm"]) & (SZ.infill_at(zones, self.cent, profile["infill"]) < 1)


def box_loads(m: PartMesh, cs, P, is_held, name):
    """The case's own load: a force spread evenly over the surface in a box. {row: (Fx, Fy, Fz)}, faces used."""
    if "load" not in cs:
        return {}, 0
    box = P.box(cs["load"]["box"])
    tris = m.tris[np.all(in_box(m.nodes[m.tris.reshape(-1)], box).reshape(-1, 6), axis=1) & ~is_held[m.tris].any(1)]
    if len(tris) == 0:
        raise SystemExit(f"fea_check: case {name}: no loaded faces; fix fea_cases.yaml")
    F_ = np.array([P.ev(v) for v in cs["load"]["force"]])
    return {k: F_ * w for k, w in load_weights(m.nodes, tris).items()}, len(tris)


def resultant(nodes, loads):
    """Total force and moment about the origin of nodal loads."""
    if not loads:
        return np.zeros(3), np.zeros(3)
    ids, f = np.fromiter(loads, int), np.array(list(loads.values()))
    return f.sum(0), np.cross(nodes[ids], f).sum(0)


def beam_loads(m: PartMesh, cs, cfg, P, mat, own):
    """What the beam presses on this part, from joint_checks' beam model: straight-line pieces of pressure on the flat
    strips either side of each slot. side: socket (main body, load from a system) or channel (the part hangs off the
    beam and its own box load sets the moment). Returns nodal loads and the largest scaling (as a share) that made the
    meshed pressure carry exactly the beam's force and moment."""
    import joint_checks as JC
    j, J = cs["joint"], cfg["joints"]
    if j["side"] == "channel":
        F_, M_ = resultant(m.nodes, own)
        if abs(F_[0]) > 1e-6:
            raise SystemExit("fea_check: a channel case needs a load square to the bore (the joint face takes the rest)")
        # the load's line of action: a point on it (F is square to X, so X comes from the moments)
        x = M_[2] / F_[1] if abs(F_[1]) >= abs(F_[2]) else -M_[1] / F_[2]
        d0 = JC.joint_def(cfg, P, j["name"])
        load = {"joint": j["name"], "force": F_.tolist(), "at": [float(x), d0["yc"], d0["zc"]]}
    else:
        load = J["systems"][j["system"]]
    jd, _, _, res, _, _ = JC.solve_system(cfg, P, mat, None, load=load)
    bar = JC.bar_of(cfg, P, j["name"])
    half, slot = J["half_w"], bar["mouth"] / 2
    x_in = jd["face_x"] - jd["out"] * jd["socket_len"]                # the beam's inner end
    out, left = {}, 0.0
    for ax, b in res.items():
        i, o = (1, 2) if ax == "y" else (2, 1)
        c_i, c_o = (jd["yc"], jd["zc"]) if ax == "y" else (jd["zc"], jd["yc"])
        p, w = (b.p_socket, b.w_socket) if j["side"] == "socket" else (b.p_channel, b.w_channel)
        keep = w > 0
        X, q = x_in + jd["out"] * b.s[keep], p[keep]
        order = np.argsort(X)
        X, q = X[order], q[order]
        lo, hi = X[0], X[-1]
        pieces = []
        for sg in (1, -1):                                              # the wall on the + and on the - side
            on = np.maximum(q * sg, 0.0)
            if on.max() <= 1e-9:
                continue
            c = m.nodes[m.tris]                                         # (F, 6, 3)
            face = np.all((np.abs(c[:, :, i] - (c_i + sg * half)) < 0.45) & (np.abs(c[:, :, o] - c_o) < half + 0.6)
                          & (c[:, :, 0] > lo - 0.6) & (c[:, :, 0] < hi + 0.6), axis=1)
            fn = lambda pts: np.where(np.abs(pts[:, o] - c_o) >= slot, np.interp(pts[:, 0], X, on), 0.0) / bar["bearing_w"]
            sh = pressure_shares(m.nodes, m.tris[face], fn) if face.any() else {}
            tot = sum(sh.values())
            if tot <= 0:
                raise SystemExit(f"fea_check: no {j['side']} wall found on side {sg} of {ax}")
            mom = sum(f * m.nodes[k, 0] for k, f in sh.items())
            pieces.append((sg, sh, tot, mom))
        # scale the pieces so the force and the moment about the bore's cross axis are exactly the beam's
        ww = w[keep][order]
        want = np.array([(q * ww).sum(), (q * ww * X).sum()])
        A = np.array([[sg * tot for sg, _, tot, _ in pieces], [sg * mom for sg, _, _, mom in pieces]])
        scale, *_ = np.linalg.lstsq(A / np.array([[1], [100.0]]), want / np.array([1, 100.0]), rcond=None)
        left = max(left, float(np.abs(scale - 1).max()))
        for (sg, sh, _, _), k in zip(pieces, scale):
            for node, f in sh.items():
                v = out.setdefault(node, np.zeros(3))
                v[i] += sg * k * f
    return out, left


def three_two_one(m: PartMesh):
    """Six holds that stop a balanced part floating without straining it: three far-apart surface nodes."""
    p = m.nodes[m.surf]
    a = m.surf[np.argmin(p[:, 0])]
    b = m.surf[np.argmax(np.linalg.norm(p - m.nodes[a], axis=1))]
    d = (m.nodes[b] - m.nodes[a]) / np.linalg.norm(m.nodes[b] - m.nodes[a])
    off = np.linalg.norm(np.cross(p - m.nodes[a], d), axis=1)
    c = m.surf[np.argmax(off)]
    # a and b are far apart along X; c stops the turn about that line, held in the axis it would move most
    turn = np.abs(np.cross(d, m.nodes[c] - m.nodes[a]))
    return {int(a): (1, 2, 3), int(b): (2, 3), int(c): (int(np.argmax(turn)) + 1,)}


def supports(m: PartMesh, cs, build, P, st, name):
    """Node rows held, as {row: dofs}."""
    su = cs["support"]
    if su.get("free"):
        return three_two_one(m)
    sp = m.nodes[m.surf]
    held = near_meshes(sp, hardware_paths(build, su.get("hardware", [])), st["support_tol"])
    for b in su.get("boxes", []):
        held |= in_box(sp, P.box(b))
    if not held.any():
        raise SystemExit(f"fea_check: case {name}: no held nodes; fix fea_cases.yaml")
    return {int(k): (1, 2, 3) for k in m.surf[held]}


# ---------------------------------------------------------------------------------------------------- main
def pick_cases(cfg, names=None, all_cases=False):
    """Cases to run: the named ones, else every one with all_cases, else those marked quick."""
    if names:
        unknown = [n for n in names if n not in cfg["cases"]]
        if unknown:
            raise SystemExit(f"fea_check: no such case: {', '.join(unknown)}")
        return {k: v for k, v in cfg["cases"].items() if k in names}
    return {k: v for k, v in cfg["cases"].items() if all_cases or v.get("quick")}


def run(build: Path, case_names=None, material=None, beso=False, cfg_path=CASES, mesh_size=None, keep=False,
        moves_always=False, all_cases=False, solid=False, jobs=1, layers=None, out=None):
    import print_export as PE
    import strength_zones as SZ
    import joint_checks as JC
    from concurrent.futures import ThreadPoolExecutor
    from scipy.spatial import cKDTree
    cfg = load_config(cfg_path)
    st = cfg["settings"]
    P = Params(build)
    solid = solid or beso                                    # beso swaps materials itself, on a one-material deck
    mat_name = material or cfg["default_material"]
    layers = layers or {}                                    # {part: direction across the layers}, else the print position
    if layers and out is None:
        raise SystemExit("fea_check: --layers needs --out, so a what-if never replaces the build's own report")
    work = Path(out) if out else build / "fea"
    work.mkdir(parents=True, exist_ok=True)
    cases = pick_cases(cfg, case_names, all_cases)
    stamp = geometry_stamp(build)
    results = {"build": build.name, "geometry": stamp, "material": mat_name, "plastic": "solid" if solid else "walls + infill",
               "sf_min": st["sf_min"], "cases": {}, "parts": {},
               "layers_overridden": {k: np.round(v, 4).tolist() for k, v in layers.items()}}
    old = work / "results.json"
    if case_names and old.exists():                          # a partial run updates the last report of the same geometry
        prev = json.loads(old.read_text())
        if prev.get("material") == mat_name and prev.get("plastic") == results["plastic"] \
                and prev.get("layers_overridden", {}) == results["layers_overridden"] and not stale(prev, stamp):
            gone = set(outdated_inputs(prev, cfg))
            results["cases"].update({k: v for k, v in prev["cases"].items() if k not in cases and k not in gone})
            results["parts"].update(prev.get("parts", {}))
    solver = st.get("solver", "SPOOLES") if jobs == 1 else "ITERATIVE CHOLESKY"     # SPOOLES needs up to 12 GB a case
    meshes, prep, zones = {}, {}, {}
    for name, cs in cases.items():
        part = cs["part"]
        if part not in meshes:
            size = mesh_size or st.get("mesh_size_part", {}).get(part, st["mesh_size"])
            fine = [(P.box(b), b["size"]) for b in st.get("refine", {}).get(part, [])]
            meshes[part] = PartMesh(build, part, size, min(st["mesh_min"], size / 2), fine,
                                    st.get("mesh_curvature_part", {}).get(part, 12), layers.get(part))
        m = meshes[part]
        c_mat = cs.get("material", mat_name)
        mat = cfg["materials"][c_mat]
        profile = None if solid else print_profile(cfg, part, c_mat, cs.get("print_set"))
        e_core, s_core = core_factors(profile, cfg["print"]["infill_law"]) if profile else (1.0, 1.0)
        if part not in zones:
            zones[part] = PE.exported_zones(build, part)
            gone = len(SZ.load().get(part, [])) - len(zones[part])
            if gone:
                print(f"  {part}: {gone} strength zone(s) not in print/{part}.3mf, counted as infill (run print_export.py)")
        core = m.core(profile, zones[part])
        held = supports(m, cs, build, P, st, name)
        is_held = np.zeros(len(m.nodes), bool)
        if not cs["support"].get("free"):
            is_held[list(held)] = True
        loads, faces = box_loads(m, cs, P, is_held, name)
        own, left = {k: v.copy() for k, v in loads.items()}, 0.0
        if "joint" in cs:
            extra, left = beam_loads(m, cs, cfg, P, mat, own)
            for k, v in extra.items():
                if not is_held[k]:
                    loads[k] = loads.get(k, np.zeros(3)) + v
        locked = np.zeros(len(m.tets), bool)
        for lb in cfg.get("locked", {}).get(part, []):
            locked |= in_box(m.cent, P.box(lb))
        locked |= m.depth <= st["skin"]

        def deck(solver, name=name, m=m, held=held, loads=loads, mat=mat, core=core, e_core=e_core, locked=locked):
            write_inp(work / f"{name}.inp", m.nodes, m.tets, held, loads, None, mat, m.n, solver=solver, core=core, core_E=e_core,
                      extra_elsets={"DESIGN": np.where(~locked)[0], "LOCKED": np.where(locked)[0]})
        prep[name] = dict(cs=cs, m=m, mat=mat, mat_name=c_mat, core=core, s_core=s_core, e_core=e_core, held=held, loads=loads, own=own,
                          faces=faces, left=left, locked=locked, deck=deck, profile=profile)

    def solve(name):
        t0, q, m = time.time(), prep[name], prep[name]["m"]
        threads = None if jobs == 1 else max(1, (os.cpu_count() or 4) // jobs)

        def attempt(how):
            q["deck"](how)
            run_ccx(work / f"{name}.inp", threads)
            U, _ = read_frd(work / f"{name}.frd", len(m.nodes))
            S = read_dat_stress(work / f"{name}.dat", len(m.tets))
            work_done = 0.5 * sum(float(f @ U[k]) for k, f in q["loads"].items())
            return work_done, stored_energy(S, m.vol, m.n, q["mat"], np.where(q["core"], q["e_core"], 1.0)), (U, S)
        (U, S), work_done, off, how = solve_checked(name, attempt, solver, st["energy_tol"])
        return U, S, work_done, off, how, time.time() - t0

    per_part_util, per_part_hot, per_part_nodes = {}, {}, {}

    def judge(name, U, S, work_done, off, how, seconds):
        q = prep[name]
        cs, m, mat, part = q["cs"], q["m"], q["mat"], q["cs"]["part"]
        nodes, tets = m.nodes, m.tets
        u_nodes, u_el, u_el_max = element_util(S, tets, m.n, mat, np.where(q["core"], q["s_core"], 1.0), len(nodes))
        d_bc, _ = cKDTree(nodes[list(q["held"])]).query(m.cent, workers=-1)
        away = d_bc > st["bc_margin"]                      # stress at the held edges is singular (loads are spread)
        away &= m.quality >= st["min_quality"]             # a flat sliver tet gives a false hot spot
        peak, worst = critical_distance_peak(m.cent, u_el, m.vol, away, st["avg_radius"])
        sf = 1.0 / peak if peak > 0 else float("inf")
        force = resultant(nodes, q["own"])[0] if q["own"] else np.array([P.ev(v) for v in cfg["joints"]["systems"][cs["joint"]["system"]]["force"]])
        heat_map(work / f"{name}.png", f"{name}: {part}, {q['mat_name']}, {np.linalg.norm(force):.0f} N "
                 f"(design SF {sf:.1f})", m.cent, u_el, vmax=max(0.5, min(1.0, 2 * peak)))
        near = m.cent[(np.linalg.norm(m.cent - worst, axis=1) < st["avg_radius"])]
        in_core = q["core"][np.argmin(np.linalg.norm(m.cent - worst, axis=1))]
        fill, fill_at = critical_distance_peak(m.cent, u_el, m.vol, away & q["core"], st["avg_radius"])
        results["cases"][name] = {
            "part": part, "why": cs.get("why", ""), "inputs": inputs_hash(cfg, name), "force_N": [round(float(f), 1) for f in force], "material": q["mat_name"],
            "infill": q["profile"]["infill"] if q["profile"] else 1.0,
            "solid_zones": [z.name for z in zones[part] if z.infill >= 1] if q["profile"] else [], "core_share": round(float(m.vol[q["core"]].sum() / m.vol.sum()), 3),
            "held_nodes": len(q["held"]), "loaded_faces": q["faces"], "elements": int(len(tets)),
            "design_peak_util": round(peak, 4), "raw_max_util": round(float(u_el_max.max()), 4),
            "safety_factor": round(sf, 2), "pass": bool(sf >= st["sf_min"]), "worst_at": worst.round(1).tolist(),
            "worst_in": "infill" if in_core else "walls",
            "infill_safety_factor": round(1 / fill, 2) if fill > 0 else None,      # the same peak, over infill elements only
            "infill_worst_at": fill_at.round(1).tolist() if fill > 0 else None, "elements_averaged": int(len(near)),
            "max_disp_mm": round(float(np.linalg.norm(U, axis=1).max()), 3),
            "energy_Nmm": round(work_done, 3), "energy_error": round(off, 5), "solver": how, "seconds": round(seconds, 1)}
        if "joint" in cs:
            results["cases"][name]["pressure_rescale"] = round(q["left"], 3)
        if q["mat_name"] == mat_name:                      # a proof case in another material doesn't rank this one's plastic
            per_part_util[part] = np.maximum(per_part_util.get(part, np.zeros(len(tets))), u_el)
            per_part_nodes[part] = np.maximum(per_part_nodes.get(part, np.zeros(len(nodes))), u_nodes)
            per_part_hot[part] = np.maximum(per_part_hot.get(part, np.zeros(len(tets))), np.where(away, u_el, 0.0))
        if beso:
            states = run_beso(work, work / f"{name}.inp", np.where(~q["locked"])[0], mat)
            if states:
                kept = np.array([states.get(i + 1, 1.0) for i in range(len(tets))])
                heat_map(work / f"{name}_beso.png", f"{name}: beso density hint (1 kept, 0 removable)", m.cent, kept)
                results["cases"][name]["beso_removed_cm3"] = round(float(m.vol[kept < 0.5].sum() / 1000), 1)
        if not keep:
            for ext in ("inp", "frd", "dat", "cvg", "sta", "12d", "log"):
                (work / f"{name}.{ext}").unlink(missing_ok=True)
        print(f"  {name:20s} {part:14s} SF {sf:6.2f} {'PASS' if sf >= st['sf_min'] else 'FAIL'}  ({seconds:.0f} s, energy off {off:.2%})",
              flush=True)
        results["not_run"] = [k for k in cfg["cases"] if k not in results["cases"]]
        old.write_text(json.dumps(results, indent=1))        # kept if a later case is interrupted

    with ThreadPoolExecutor(max(1, jobs)) as ex:           # solves side by side, judged one at a time as they finish
        from concurrent.futures import as_completed
        done = {ex.submit(solve, name): name for name in cases}
        for fu in as_completed(done):
            judge(done[fu], *fu.result())
    (work / "spooles.out").unlink(missing_ok=True)
    results["cases"] = {k: results["cases"][k] for k in cfg["cases"] if k in results["cases"]}      # yaml order
    results["not_run"] = [k for k in cfg["cases"] if k not in results["cases"]]
    results["joints"] = JC.run(cfg, P, mat_name, results["cases"])

    all_boxes = []
    for part, u in per_part_util.items():
        nodes, tets, tris, sd = meshes[part].nodes, meshes[part].tets, meshes[part].tris, meshes[part].depth
        free, cent = candidates(part, nodes, tets, u, cfg, P, build, sd)
        vol = tet_volumes(nodes, tets)
        cl = lever_groups(part, cent, vol, free, cfg, P, st["cluster_min_cm3"])
        part_sf = min(c["safety_factor"] for c in results["cases"].values()
                      if c["part"] == part and c.get("material", mat_name) == mat_name)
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
    g = r["geometry"]
    fails = [k for k, c in r["cases"].items() if not c["pass"]]
    jr = r.get("joints") or {}
    jf = [f"{n}: {k}" for n in ("systems", "fasteners", "slip", "drops") for k, x in jr.get(n, {}).items() if not x["pass"]]
    L = [f"# Strength check: {r['build']} ({r['material']}, {r['plastic']})", "",
         "**Estimates for a qualified person to review, not a rating. Not for live ammunition** (epic #102).", "",
         f"Geometry: revision {g['revision']}, parameters `{g['params']}`, STEP hashes "
         + ", ".join(f"{k} `{v}`" for k, v in g["parts"].items())
         + ". `fea_check.py <build> --check-version` says whether these results still belong to the build.", "",
         *([f"**What-if, not the real print position.** Layers stacked along: {r['layers_overridden']} (X, Y, Z).", ""]
           if r.get("layers_overridden") else []),
         f"Below the gate (SF {st['sf_min']}): " + (", ".join(fails + [f"joints/{x}" for x in jf]) or "nothing") + ".",
         "Not run: " + (", ".join(r["not_run"]) + " (use `--all`)" if r.get("not_run") else "nothing, every case ran") + ".", "",
         "## Printed parts", "",
         "Loads are estimates; the safety factor is on the weakest printed direction "
         f"(layers), gate {st['sf_min']}. Design peak = highest utilisation averaged over a {st['avg_radius']} mm sphere "
         "(critical-distance volume method, so it doesn't depend on mesh size), "
         f"for elements more than {st['bc_margin']} mm from the held surfaces, where stress is singular; the raw max "
         "is in results.json). Walls are solid plastic; behind them infill of density d counts as d^"
         f"{cfg['print']['infill_law']['E_exp']} of the stiffness and d^{cfg['print']['infill_law']['S_exp']} of the strength.", "",
         "Strength zones counted as solid, read back from the print files: " + ("; ".join(
             f"{p}: {', '.join(z)}" for p, z in sorted({c["part"]: c.get("solid_zones", []) for c in r["cases"].values()}.items()) if z)
             or "none") + ".", "",
         "| Case | Part | Why | Load (N) | Plastic | Design SF | Result | Worst at (X, Y, Z) | Infill SF | Max disp (mm) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k, c in r["cases"].items():
        L.append(f"| {k} | {c['part']} | {c['why']} | {c['force_N']} | {c['material']}, {c['infill']:.0%} | {c['safety_factor']} | "
                 f"{'pass' if c['pass'] else '**FAIL**'} | {c['worst_at']} ({c['worst_in']}) | {c.get('infill_safety_factor') or '-'} | {c['max_disp_mm']} |")
    if jr:
        import joint_checks as JC
        L += ["", JC.report_md(jr, cfg)]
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
            sf = p.get("sf", 0)
            say = ("no reinforcement needed" if sf >= st["sf_comfort"] else "**below the gate**, and no lever here to move material with"
                   if sf < st["sf_min"] else "no lever here to move material with")
            L.append(f"- {part}: SF {p.get('sf', '?')}, {say}. Hot spots: {hs or 'none'}.")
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


def passed(r) -> bool:
    return all(c["pass"] for c in r["cases"].values()) and r["joints"]["pass"]


def redo_joints(build: Path) -> dict:
    """Joint checks again on the saved part results, for a changed joint assumption. Refuses results of another geometry."""
    import joint_checks as JC
    f = build / "fea" / "results.json"
    r = json.loads(f.read_text())
    cfg = load_config()
    why = stale(r, geometry_stamp(build)) + [f"{k}: inputs changed" for k in outdated_inputs(r, cfg)]
    if why:
        raise SystemExit("fea_check: results are out of date (" + "; ".join(why) + "), run the cases again")
    r["joints"] = JC.run(cfg, Params(build), r["material"], r["cases"])
    f.write_text(json.dumps(r, indent=1))
    (build / "fea" / "report.md").write_text(report_md(r, cfg))
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", type=Path)
    ap.add_argument("--case", action="append")
    ap.add_argument("--all", action="store_true", help="every case, not only the quick ones")
    ap.add_argument("--jobs", type=int, default=1, help="solve this many cases side by side (iterative solver, about 1.5 GB each)")
    ap.add_argument("--material")
    ap.add_argument("--solid", action="store_true", help="treat parts as solid plastic instead of walls + infill")
    ap.add_argument("--mesh-size", type=float)
    ap.add_argument("--beso", action="store_true")
    ap.add_argument("--moves", action="store_true", help="move-material suggestions for every part, whatever its SF")
    ap.add_argument("--keep", action="store_true", help="keep the CalculiX deck and results (.inp, .frd) in fea/")
    ap.add_argument("--check-version", action="store_true", help="only say whether the results belong to this geometry")
    ap.add_argument("--layers", action="append", metavar="PART=X,Y,Z", help="direction across a part's layers, for another print position; needs --out")
    ap.add_argument("--out", type=Path, help="write here instead of <build>/fea")
    ap.add_argument("--joints-only", action="store_true", help="redo only the joint hand checks on the last results")
    a = ap.parse_args(argv)
    if a.joints_only:
        r = redo_joints(a.build)
        return 0 if passed(r) else 1
    if a.check_version:
        f = a.build / "fea" / "results.json"
        why = ["no results"]
        if f.exists():
            r = json.loads(f.read_text())
            why = stale(r, geometry_stamp(a.build)) + [f"{k}: inputs changed" for k in outdated_inputs(r, load_config())]
        print("strength results: " + ("OUT OF DATE: " + "; ".join(why) if why else "current"))
        return 1 if why else 0
    r = run(a.build, a.case, a.material, a.beso, mesh_size=a.mesh_size, keep=a.keep, moves_always=a.moves, all_cases=a.all,
            solid=a.solid, jobs=a.jobs, out=a.out,
            layers=parse_layers(a.layers, {c["part"] for c in load_config()["cases"].values()}))
    print(f"report: {(a.out or a.build / 'fea') / 'report.md'}")
    return 0 if passed(r) else 1


if __name__ == "__main__":
    sys.exit(main())
