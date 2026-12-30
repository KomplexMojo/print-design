"""Advisory check: which way up does each printed part print strongest? (issue #124, Darren 2026-12-29)

    python3 orient_check.py --get-tool               # once: fetch the third-party tool, pinned to one commit
    python3 orient_check.py out/b1 out/rh            # left- and right-handed build; report in out/b1/orientation/
    python3 orient_check.py out/b1 --part rear_stock # one part (repeatable)
    python3 orient_check.py out/b1 --no-tool         # only our own CalculiX comparison
    python3 orient_check.py out/b1 --also "rear_stock=left up"   # solve another of the positions tried as well

It is advice. It changes no print position, geometry or gate, and nothing in the build calls it.

Two judgements side by side, both on the held faces and loads of fea_cases.yaml:
  1. print-orientation (github.com/RawMechatronicsOrg/3d-printing-tools, MIT): how hard the layers are pulled apart in
     about 1400 positions. It is not copied into this repository: --get-tool puts it in tools/third_party/ (ignored by git;
     PRINT_ORIENTATION_DIR to override) and every run checks the files against the pinned commit.
  2. fea_check.py's CalculiX check, solved again with the layers turned: safety factors with walls, infill and shear.
For each position worth comparing: does it fit the H2S plate, how much support, how much of it inside the beam channels, and
which visible faces touch the plate or supports (45 degree rule and hidden faces as in overhang_check.py).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fea_check as FC  # noqa: E402
import overhang_check as OV  # noqa: E402
import print_export as PE  # noqa: E402

COMMIT = "8fd900e49b0f7b8c14b37d12182806ab6d49b06a"
TOOL_URL = f"https://raw.githubusercontent.com/RawMechatronicsOrg/3d-printing-tools/{COMMIT}"
TOOL_FILES = {                                               # sha256 at that commit; its example parts are not fetched
    "elastic.py": "ea9de078ee98f17d132cafaa2e2886edd99e42ced2aa0e4cf5d2b2c6c1a6fc18",
    "judge.py": "28774a539ce1bfb4eab3bbef6a7a98e5f9379bc241af5b51096c12d18ce8cbba",
    "loads.py": "de43ff5a8271eb821e2a664dfe79377c0cfb5730a8d13dba1ea4273b95009ecf",
    "mesh.py": "1e9687e144ca6bc3771c040738e84944ba6d700a8f1e450979ae836e32c86148",
    "orient.py": "619b6fe512674e97a4c1ddea33c15ccaac57c9fdb20146dc020a861833b1aaba",
    "picture.py": "6696c16fa97d33dd20f8b5b7e8b15d1a5b379e8a5b1853989055f8f586882c42",
    "voxels.py": "207134f72675b6852df26b8f7a92bd22a2c4602089531ff66e7cbc63ab0b02c5",
    "LICENSE": "d97bac6b896a18f5392d333237f01534a9f77f21280fe0f95ef52382647e3556"}

NO_VOLUME = 1e-6      # an element of lower quality (1 is ideal) is flat; the worst that CalculiX does take here has 6e-4
FINE = 3.0            # mm: faces are cut this fine to see which of it a case names
FLAT_SHARE = 0.003    # a flat region is a face of its own from this share of the surface (the tool's rule)
SMOOTH_DEG = 30.0     # smaller angles join triangles into one smooth face (the tool's rule)
SPILL = 5.0           # mm: what the tool takes counts as in the region up to this far past its edge, facing the same way
MOSTLY = 0.5          # a face stands for a held or loaded region if at least this share of it lies in the region
SMALL = 0.02          # faces with less than this share of the region are left out
SPOT = 0.08           # of a sculpted skin the tool takes a spot of this share of the part's diagonal round the point
MOST_POINTS, MOST_SPOTS = 40, 8
BETTER = 1.25         # "clearly better": this many times the current safety factor
EQUAL = 1.05          # positions this close in strength count as equal; supports decide
SAMPLES = 4000        # points on the overhanging faces, for the supports' volume
SIDES = {(0, 1): "front", (0, -1): "back", (1, 1): "top", (1, -1): "bottom", (2, 1): "right", (2, -1): "left"}   # shooter's

LIMITS = """**This is advice from estimates.** It changes no print position; Darren decides. The stock is not for live ammunition (epic #102).

What print-orientation does not model: **shear between layers**, **infill** and walls (it takes solid plastic, equally strong in all
directions), and the **breaking load** (it only ranks positions of one part against each other). Its maker has not broken a part to check it.
What the CalculiX comparison does not model is in `STRENGTH_METHOD.md`: bad layer bonding, cold, wet or old nylon, impact, loads acting
together. Supports are our estimate from the 45 degree rule, not a slice."""


# ---------------------------------------------------------------------------------------------------- the tool's files
def tool_dir() -> Path:
    return Path(os.environ.get("PRINT_ORIENTATION_DIR") or HERE.parents[2] / "tools" / "third_party" / "print-orientation")


def check_tool(folder: Path) -> Path:
    """The folder, if it holds exactly the pinned files; else stop and say what to do."""
    missing = [f for f in TOOL_FILES if not (folder / f).is_file()]
    if missing:
        raise SystemExit(f"orient_check: the print-orientation tool is not in {folder} (missing {', '.join(missing)}). It is optional: the build "
                         "and its gates work without it. Get it with `python3 orient_check.py --get-tool`, or leave it out with --no-tool")
    wrong = [f for f, h in TOOL_FILES.items() if hashlib.sha256((folder / f).read_bytes()).hexdigest() != h]
    if wrong:
        raise SystemExit(f"orient_check: {', '.join(wrong)} in {folder} is not the pinned version (commit {COMMIT[:7]}). "
                         "Read the change before you trust it, or fetch the pinned one with --get-tool")
    return folder


def has_tool() -> bool:
    try:
        return bool(check_tool(tool_dir()))
    except SystemExit:
        return False


def get_tool(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for f in TOOL_FILES:
        with urllib.request.urlopen(f"{TOOL_URL}/{f if f == 'LICENSE' else 'print-orientation/' + f}", timeout=60) as r:
            (folder / f).write_bytes(r.read())
    return check_tool(folder)


# ---------------------------------------------------------------------------------------------------- positions
def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def turn(up):
    """4x4 rotation that puts the build direction (design frame) on the printer's Z."""
    return trimesh.geometry.align_vectors(unit(up), [0, 0, 1])


def current_up(part, m):
    """Build direction of the position print_export uses, in the design frame."""
    R, _ = PE.orientation(part, m)
    return R[:3, :3].T @ np.array([0, 0, 1.0])


def fits_plate(m, up) -> bool:
    """print_export.fit_on_plate's rule (2 mm free all round, any turn on the plate), quick enough for many positions."""
    p = m.convex_hull.vertices @ turn(up)[:3, :3].T
    a = np.radians(np.arange(0, 90.5, 0.5))[:, None]
    x, y = p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a)
    flat = ((np.ptp(x, 1) <= PE.PLATE[0] - 4) & (np.ptp(y, 1) <= PE.PLATE[1] - 4)).any()
    return bool(flat and np.ptp(p[:, 2]) <= PE.PLATE[2])


def positions(m, now, least=0.02):
    """Build directions worth comparing: today's, the six axis positions, and those in which the part stands on a flat side of its convex
    hull (at least this share of the hull). No two within 3 degrees."""
    h = m.convex_hull
    key, which = np.unique(np.round(h.face_normals, 2), axis=0, return_inverse=True)
    area = np.bincount(which.ravel(), h.area_faces)
    big = [-unit(key[k]) for k in np.argsort(-area) if area[k] >= least * h.area]
    out = [unit(now)]
    for u in [*np.vstack([np.eye(3), -np.eye(3)]), *big]:
        if all(u @ v < np.cos(np.radians(3)) for v in out):
            out.append(u)
    return np.array(out)


def spread(count=48):
    """Directions spread evenly over the half sphere: layers are as strong either end up."""
    k = np.arange(count) + 0.5
    z, a = k / count, k * np.pi * (3 - 5 ** 0.5)
    return np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)


def name_up(up):
    k = int(np.argmax(np.abs(up)))
    side = SIDES[(k, 1 if up[k] > 0 else -1)]
    return f"{side} up" + ("" if abs(up[k]) > 0.9995 else f", tilted {np.degrees(np.arccos(min(abs(up[k]), 1))):.0f}°")


# ---------------------------------------------------------------------------------------------------- supports and faces
def channel_boxes(cfg, P, part):
    """Boxes round the beam's channel in this part, or both sockets of the main body (design frame)."""
    import joint_checks as JC
    out = []
    for n in ("front", "rear"):
        j = JC.joint_def(cfg, P, n)
        if part == "main_body":
            ends = (j["face_x"], j["face_x"] - j["out"] * j["socket_len"])
        elif part == j["part"]:
            ends = (j["face_x"], j["face_x"] + j["out"] * j["channel_len"])
        else:
            continue
        w = cfg["joints"]["half_w"] + 1
        out.append(np.array([[min(ends) - 1, max(ends) + 1], [j["yc"] - w, j["yc"] + w], [j["zc"] - w, j["zc"] + w]]))
    return out


def _facing_material(meshes, pts, dirs):
    """Points that look at material within overhang_check's hiding distance."""
    hit = np.zeros(len(pts), bool)
    for o in meshes:
        loc, ray, _ = o.ray.intersects_location(pts + 0.05 * dirs, dirs, multiple_hits=False)
        if len(ray):
            hit[ray[np.linalg.norm(loc - pts[ray], axis=1) < OV.HIDE_MM]] = True
    return hit


def _hidden(m, g, others):
    """overhang_check's rule, and faces that lie against another part: there its rays start inside the neighbour."""
    if OV.hidden(m, g, others):
        return True
    k = np.asarray(g)[np.linspace(0, len(g) - 1, min(len(g), 400)).astype(int)]
    pts, n = m.triangles_center[k], m.face_normals[k]
    hit = np.zeros(len(k), bool)
    for o in others:
        loc, ray, _ = o.ray.intersects_location(pts - 0.5 * n, n, multiple_hits=False)
        if len(ray):
            hit[ray[np.linalg.norm(loc - pts[ray], axis=1) < 1.0]] = True
    return hit.mean() >= OV.HIDE_FRAC


def accepted_today(build, part):
    """Whether overhang_baseline.json accepts a region: overhangs Darren lives with in the current position (most print without support)."""
    known, moves = json.loads(OV.BASELINE.read_text()).get(part, []), OV.FO.moves(OV.FO.values(build), part)
    return lambda r: any(OV.inside(r, dict(b, box=OV.FO.moved(b["box"], *mv))) and r["area_cm2"] <= b["area_cm2"] * 1.1 + 0.5
                         for mv in moves for b in known)


def supports(m, up, channels, others, accepted=lambda region: False):
    """What a position costs: support volume if every overhang flatter than 45 degrees gets one (all, inside the beam channels, and apart from
    those the ones under an accepted overhang), and the visible faces that touch the plate, hang on a support or have one standing on them.
    m and others in the design frame, as assembled."""
    R = turn(up)
    down = -unit(up)
    seen = {}

    def note(normal, touches, cm2):
        k = int(np.argmax(np.abs(normal)))
        key = (SIDES[(k, 1 if normal[k] > 0 else -1)], touches)
        seen[key] = seen.get(key, 0.0) + cm2

    # on the plate, one connected patch at a time
    low = (m.vertices @ -down).min()
    plate = np.flatnonzero((m.triangles_center @ -down < low + 0.2) & (m.face_normals @ down > 0.9))
    if len(plate):
        adj = m.face_adjacency
        adj = adj[np.isin(adj, plate).all(1)]
        for g in trimesh.graph.connected_components(adj, nodes=plate, min_len=1):
            if not _hidden(m, g, others):
                note((m.face_normals[g] * m.area_faces[g, None]).sum(0), "plate", m.area_faces[g].sum() / 100)
    # overhangs flatter than 45 degrees, but for short bridges
    w, known = np.zeros(len(m.faces)), np.zeros(len(m.faces), bool)
    for r in OV.regions(m, R):
        if "bridge_mm" in r:
            continue
        g = np.asarray(r["_faces"])
        w[g] = m.area_faces[g] * (m.face_normals[g] @ down)
        known[g] = accepted(r)
        if not known[g[0]] and not _hidden(m, g, others):
            note((m.face_normals[g] * m.area_faces[g, None]).sum(0), "support", m.area_faces[g].sum() / 100)
    total, volume = w.sum(), dict.fromkeys(("all", "accepted", "channel"), 0.0)
    if total > 0:
        pts, face = trimesh.sample.sample_surface(m, SAMPLES, face_weight=w, seed=1)
        drop, old = pts @ -down - low, known[face]
        loc, ray, tri = m.ray.intersects_location(pts + 0.02 * down, np.tile(down, (len(pts), 1)), multiple_hits=False)
        channel = np.zeros(len(pts), bool)
        for b in channels:
            channel |= FC.in_box(pts, b)
        each = total / len(pts)                                          # mm2 of plan area a point stands for
        if len(ray):
            drop[ray] = np.linalg.norm(loc - pts[ray], axis=1)
            n = m.face_normals[tri]
            for k in np.flatnonzero(~old[ray] & ~channel[ray] & ~_facing_material([m] + others, loc, n)):
                note(n[k], "support standing on it", each / 100)
        volume = {k: float(drop[sel].sum() * each / 1000) for k, sel in (("all", ~old), ("accepted", old), ("channel", channel & ~old))}
    vis = [{"side": s, "touches": t, "cm2": round(float(a), 1)} for (s, t), a in sorted(seen.items(), key=lambda x: -x[1]) if a >= 0.5]
    tot = lambda *t: round(float(sum(a for (_, how), a in seen.items() if how in t)), 1)
    return {"cm3": round(volume["all"], 1), "channel_cm3": round(volume["channel"], 1), "accepted_cm3": round(volume["accepted"], 1),
            "visible_support_cm2": tot("support", "support standing on it"), "visible_plate_cm2": tot("plate"), "visible": vis}


# ---------------------------------------------------------------------------------------------------- cases for the tool
_MESHES = {}


def part_mesh(build: Path, part: str):
    key = (Path(build).resolve(), part)
    if key not in _MESHES:
        _MESHES[key] = trimesh.load(Path(build) / f"{part}.stl")
    return _MESHES[key]


def not_for_the_tool(cs):
    """Why the tool can't take a case (it needs faces that don't move and a plain force), or ''."""
    if "joint" in cs or cs["support"].get("free") or "load" not in cs:
        return "loaded by the beam's pressure along the channel, not by a force on a face"
    return ""


def faces_of(m):
    """Number of the smooth face each triangle belongs to, split up as the tool does: large flats on their own, the rest where it
    joins smoothly."""
    adj, ang, n = m.face_adjacency, np.degrees(m.face_adjacency_angles), len(m.faces)
    flat = trimesh.graph.connected_component_labels(adj[ang < 1.0], n)
    big = np.bincount(flat, m.area_faces)[flat] >= FLAT_SHARE * m.area
    same = flat[adj[:, 0]] == flat[adj[:, 1]]
    return trimesh.graph.connected_component_labels(adj[same | ((ang < SMOOTH_DEG) & ~big[adj].any(1))], n)


def cut_fine(m, _kept={}):
    """A mesh in triangles of at most FINE mm: middles, areas and the original triangle of each. Kept, every case on a part asks for it."""
    if id(m) not in _kept:
        v, f, src = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, FINE, max_iter=12, return_index=True)
        t = v[f]
        _kept[id(m)] = m, t.mean(1), np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2, src
    return _kept[id(m)][1:]


def on_hardware(pts, paths, tol, _kept={}):
    """Points within tol of a bought part's surface (to about 0.2 mm). fea_check.near_meshes is exact but takes a minute a case here."""
    from scipy.spatial import cKDTree
    hit = np.zeros(len(pts), bool)
    for p in paths:
        if p not in _kept:
            h = trimesh.load(p)
            q, _ = trimesh.sample.sample_surface(h, int(min(1e6, 8 * h.area)) + 1, seed=1)
            _kept[p] = h.bounds, cKDTree(np.vstack([q, h.vertices]))
        (lo, hi), tree = _kept[p]
        some = np.flatnonzero(((pts >= lo - tol) & (pts <= hi + tol)).all(1) & ~hit)
        if len(some):
            hit[some] = tree.query(pts[some], distance_upper_bound=tol, workers=-1)[0] <= tol
    return hit


def points_on(m, wanted_of):
    """Points that stand for a region: one for each face that lies mostly in it, and where that leaves most of the region out (a sculpted
    skin, of which the tool takes a spot round each point) points spread over the rest. wanted_of(points) -> mask. Also its middle."""
    mid, area, src = cut_fine(m)
    want = wanted_of(mid)
    if not want.any():
        return [], None
    face = faces_of(m)[src]
    whole, part = np.bincount(face, area), np.bincount(face, area * want)
    out, left = [], want.copy()

    def middle_of(sel):
        c = np.average(mid[sel], axis=0, weights=area[sel])
        return mid[sel[np.argmin(np.linalg.norm(mid[sel] - c, axis=1))]]

    for k in np.argsort(-part)[:MOST_POINTS - MOST_SPOTS]:
        if part[k] >= SMALL * part.sum() and part[k] >= MOSTLY * whole[k]:
            out.append(middle_of(np.flatnonzero(want & (face == k))))
            left &= face != k
    if area[left].sum() > (1 - MOSTLY) * part.sum():
        spot = SPOT * np.linalg.norm(m.extents)
        for _ in range(MOST_SPOTS):
            sel = np.flatnonzero(left)
            if not len(sel):
                break
            k = src[sel]                                             # a point stands for the surface that looks its way
            c = middle_of(sel)
            n = m.face_normals[k[np.argmin(np.linalg.norm(mid[sel] - c, axis=1))]]
            out.append(c)
            left[sel[(np.linalg.norm(mid[sel] - c, axis=1) <= spot) & (m.face_normals[k] @ n > 0)]] = False
            left[sel[(mid[sel] == c).all(1)]] = False
            if area[left].sum() < 0.1 * part.sum():
                break
    return [p.tolist() for p in out], np.average(mid[want], axis=0, weights=area[want])


def setup(build, name, cs, cfg, P, m):
    """A load case as the tool takes it: points on the held and loaded faces, the force and where it acts. want: the surface the case
    names, to check what the tool makes of the points."""
    su, tol = cs["support"], cfg["settings"]["support_tol"]
    boxes, hw = [P.box(b) for b in su.get("boxes", [])], FC.hardware_paths(build, su.get("hardware", []))
    load = P.box(cs["load"]["box"])
    places = ([lambda p: on_hardware(p, hw, tol)] if hw else []) + [lambda p, b=b: FC.in_box(p, b) for b in boxes]     # each gets its own points
    held = lambda p: np.any([q(p) for q in places], axis=0)

    def loaded(p):
        mask = FC.in_box(p, load)
        mask[mask] = ~held(p[mask])
        return mask
    hold = [p for q in places for p in points_on(m, q)[0]]
    pull, at = points_on(m, loaded)
    if not hold or not pull:
        raise SystemExit(f"orient_check: case {name}: no {'held' if not hold else 'loaded'} face found; look at fea_cases.yaml")
    mid, _, src = cut_fine(m)
    want = {kind: {"at": mid[sel], "n": m.face_normals[src[sel]]} for kind, sel in (("held", held(mid)), ("loaded", loaded(mid)))}
    return {"hold": hold, "pull": pull, "force": [P.ev(v) for v in cs["load"]["force"]], "at": at.tolist(), "want": want}


def landed(name, kind, triangles, want):
    """Share of what the tool took that lies on the surface the case names. Stops if most of it doesn't."""
    from scipy.spatial import cKDTree
    v, f = trimesh.remesh.subdivide_to_size(triangles.reshape(-1, 3), np.arange(3 * len(triangles)).reshape(-1, 3), FINE, max_iter=12)
    t = v[f]
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(c, axis=1) / 2
    n = c / (2 * area[:, None]).clip(1e-12)
    ok = np.zeros(len(t), bool)
    for k in np.unique(np.argmax(np.abs(n), 1) * 2 + (np.take_along_axis(n, np.argmax(np.abs(n), 1)[:, None], 1)[:, 0] > 0)):
        axis, sign = k // 2, 1 if k % 2 else -1                       # faces that look roughly one way, against those named that do too
        mine = (np.argmax(np.abs(n), 1) == axis) & (n[:, axis] * sign > 0)
        same = want["n"][:, axis] * sign > 0.5
        if same.any():
            ok[mine] = cKDTree(want["at"][same]).query(t[mine].mean(1), distance_upper_bound=SPILL)[0] <= SPILL
    share = float(area[ok].sum() / area.sum())
    if share < MOSTLY:
        raise SystemExit(f"orient_check: case {name}: {kind} points landed on the wrong face, only {share:.0%} of what the tool took is on "
                         "the surface fea_cases.yaml names")
    return share


class Answer:
    """What the tool said about one part. up, support (cm3), stands: per position; risk: MPa on the worst layer, per case and position."""

    def __init__(self, z):
        self.up, self.support, self.stands = z["up"], z["support"], z["stands"]
        self.voxel, self.cm3, self.thin, self.thin_limit = z["info"]
        self.risk = {k[5:]: z[k] for k in z.files if k.startswith("risk/")}
        self.taken = {k: z[k] for k in z.files if k.startswith(("held/", "loaded/"))}
        self.worst = np.max(list(self.risk.values()), axis=0)
        self.usable = self.stands.copy()

    def only(self, usable):
        self.usable = self.stands & usable
        return self

    def index(self, up):
        k = int(np.argmax(self.up @ unit(up)))
        if self.up[k] @ unit(up) < np.cos(np.radians(2)):
            raise KeyError(f"the tool did not judge {np.round(up, 2).tolist()}")
        return k

    def strength(self, up):
        """How well the layers hold in the worst case, % of the strongest usable position."""
        return float(100 * self.worst[self.usable].min() / self.worst[self.index(up)])

    def suggested(self):
        """The tool's own rule over the usable positions: weaker counts once, supports twice their share of the part."""
        use = np.flatnonzero(self.usable)
        return self.up[use[np.argmin(self.worst[use] * (1 + 2 * self.support[use] / self.cm3))]]


def ask_tool(stl, cases, ups=(), voxel=None, folder=None) -> Answer:
    folder = check_tool(folder or tool_dir())
    with tempfile.TemporaryDirectory() as tmp:
        job, ans = Path(tmp) / "job.json", Path(tmp) / "answer.npz"
        job.write_text(json.dumps({"stl": str(Path(stl).resolve()), "voxel": voxel, "ups": [list(map(float, u)) for u in ups],
                                   "cases": {n: {k: v for k, v in c.items() if k != "want"} for n, c in cases.items()}}))
        r = subprocess.run([sys.executable, str(HERE / "orient_runner.py"), str(folder), str(job), str(ans)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"orient_check: {Path(stl).name}: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'the tool failed'}")
        with np.load(ans) as z:
            a = Answer(z)
    a.landed = {f"{n}, {kind}": landed(n, kind, a.taken[f"{kind}/{n}"], c["want"][kind]) for n, c in cases.items() if "want" in c
                for kind in ("held", "loaded")}
    return a


# ---------------------------------------------------------------------------------------------------- CalculiX, layers turned
class Solved:
    """One part solved with its layers across `up`. sf: safety factor per case, as fea_check reports it. The stresses are kept, so other layer
    directions can be estimated from them without solving again (stiffness across the layers is lower, so it is an estimate)."""

    def __init__(self, up, results, seen):
        self.up, self.results, self.seen = unit(up), results, seen
        self.sf = {k: c["safety_factor"] for k, c in results["cases"].items() if k in seen}

    def estimate(self, up):
        out = {}
        for name, s in self.seen.items():
            u = FC.utilisation(s["S"].reshape(-1, 6), unit(up), s["mat"]).reshape(s["S"].shape[:2]) / s["strength"][:, None]
            peak, _ = FC.critical_distance_peak(s["cent"], u.mean(1), s["vol"], s["mask"], s["radius"])
            out[name] = 1 / peak if peak > 0 else float("inf")
        return out


@contextlib.contextmanager
def _noting_stresses(seen):
    """Notes the stresses fea_check judges, case by case, and leaves its pictures out. Put back afterwards."""
    names = ("element_util", "critical_distance_peak", "heat_map", "write_view_layers")
    kept = {n: getattr(FC, n) for n in names}
    now = {}

    def element_util(S, tets, n, mat, strength, n_nodes):
        now.update(S=S, mat=mat, strength=strength)
        return kept["element_util"](S, tets, n, mat, strength, n_nodes)

    def critical_distance_peak(cent, u, vol, mask, radius, **kw):
        now.update(cent=cent, vol=vol, mask=mask, radius=radius)
        return kept["critical_distance_peak"](cent, u, vol, mask, radius, **kw)

    def heat_map(path, *a, **kw):                                # fea_check draws one per case, straight after judging it
        if now:
            seen[Path(path).stem] = dict(now)
            now.clear()

    FC.heat_map, FC.write_view_layers = heat_map, (lambda *a, **kw: None)
    FC.element_util, FC.critical_distance_peak = element_util, critical_distance_peak
    try:
        yield
    finally:
        for n, f in kept.items():
            setattr(FC, n, f)


def without_flat(nodes, tets, tris, quality):
    """The mesh without tetrahedra that have no volume, and how many there were. Gmsh makes one in the right-handed main body (2e-12 mm3,
    at any mesh size) and CalculiX stops on it. Surface triangles on a node that no element has any more go too."""
    flat = quality < NO_VOLUME
    if not flat.any():
        return nodes, tets, tris, quality, 0
    has = np.zeros(len(nodes), bool)
    has[tets[~flat]] = True
    return nodes, tets[~flat], tris[has[tris].all(1)], quality[~flat], int(flat.sum())


@contextlib.contextmanager
def _leaving_out_flat_elements():
    kept = FC.mesh_part

    def mesh_part(step, *a, **kw):
        *mesh, n = without_flat(*kept(step, *a, **kw))
        if n:
            print(f"  {Path(step).stem}: left out {n} element(s) without volume", flush=True)
        return tuple(mesh)

    FC.mesh_part = mesh_part
    try:
        yield
    finally:
        FC.mesh_part = kept


def solve(build: Path, part, up, cases, cfg_path=FC.CASES, jobs=1) -> Solved:
    """fea_check on one part with its layers across `up` (its --layers), in a folder of its own: out/<build>/fea is not touched."""
    seen = {}
    with tempfile.TemporaryDirectory() as tmp, _noting_stresses(seen), _leaving_out_flat_elements():
        r = FC.run(build, list(cases), cfg_path=cfg_path, jobs=jobs, layers={part: unit(up)}, out=Path(tmp))
    if set(seen) != set(cases):
        raise SystemExit(f"orient_check: {part}: no result for {', '.join(sorted(set(cases) - set(seen)))}")
    return Solved(up, r, seen)


# ---------------------------------------------------------------------------------------------------- one part
def choose(ups, sf, fits, cost_of):
    """The position to compare with today's: of those that fit the plate and are as strong as the strongest, the one that marks the fewest
    visible faces, then takes the fewest supports. Also what each of those costs, by its number."""
    use = np.flatnonzero(fits)
    top = sf[use].max()
    costs = {k: cost_of(ups[k]) for k in use if sf[k] >= top / EQUAL}
    k = min(costs, key=lambda k: (round(costs[k]["visible_support_cm2"]), costs[k]["cm3"]))
    return ups[k], costs


def surroundings(build: Path, part, cfg):
    """A part's mesh, its cases, today's build direction, and what supports() needs: a function of the build direction."""
    m = part_mesh(build, part)
    cases = {k: c for k, c in cfg["cases"].items() if c["part"] == part}
    others = [part_mesh(build, p) for p in PE.MATERIAL if p not in (part, "bolt_caps") and (build / f"{p}.stl").exists()]
    channels, now, known = channel_boxes(cfg, FC.Params(build), part), current_up(part, m), accepted_today(build, part)
    return m, cases, now, lambda up: supports(m, up, channels, others, known if unit(up) @ now > 0.9999 else (lambda r: False))


def proof_cases(cases):
    """Cases on a test print in another plastic than the part's own (PETG proof load): shown, but they don't choose the position."""
    return [k for k, c in cases.items() if c.get("material")]


def as_way(up, sf, cost, pct=None):
    return {"up": [round(float(x), 5) for x in up], "name": name_up(up), "sf": sf, "cost": cost, "tool": pct}


def compare(build: Path, part, cfg, jobs=1) -> dict:
    """Today's position against the best that fits the plate, by CalculiX: each solved with its own layers."""
    m, cases, now, cost_of = surroundings(build, part, cfg)
    ups = positions(m, now)
    fits = np.array([fits_plate(m, u) for u in ups])
    print(f"{build.name} {part}: {len(cases)} cases, {len(ups)} positions, {fits.sum()} fit the plate", flush=True)
    first = solve(build, part, now, cases, jobs=jobs)
    proof = proof_cases(cases)
    quick = lambda some: np.array([min(v for k, v in first.estimate(u).items() if k not in proof) for u in some])
    out = {"proof": proof, "now": as_way(now, first.sf, cost_of(now)), "any_tilt": round(float(quick(spread()).max()), 2)}
    sf = quick(ups)
    out["tried"] = [{"name": name_up(u), "up": [round(float(x), 5) for x in u], "fits": bool(f), "estimate": round(float(q), 2)}
                    for u, f, q in zip(ups, fits, sf)]
    up, costs = choose(ups, sf, fits, cost_of)
    for k, c in costs.items():
        out["tried"][k]["cost"] = c
    if up @ now > 0.9999:
        return dict(out, best=out["now"])
    print(f"{build.name} {part}: best looks {name_up(up)}, solving it", flush=True)
    return dict(out, best=as_way(up, solve(build, part, up, cases, jobs=jobs).sf, cost_of(up)))


def find_also(items, part, p):
    """The positions of `part` that --also names ("part=position"), out of those compare() tried."""
    out = []
    for name in (n for q, _, n in (i.partition("=") for i in items) if q == part):
        t = next((t for t in p.get("tried", []) if t["name"] == name and t["fits"]), None)
        if not t:
            fit = ", ".join(t["name"] for t in p.get("tried", []) if t["fits"])
            raise SystemExit(f"orient_check: --also {part}={name}: not a position that was tried and fits the plate. Those are: {fit}")
        out.append(t)
    return out


def solve_also(build: Path, part, cfg, t, jobs=1) -> dict:
    """One more position, solved in CalculiX: the strongest is not always the one worth printing."""
    _, cases, _, cost_of = surroundings(build, part, cfg)
    print(f"{build.name} {part}: also solving {t['name']}", flush=True)
    return as_way(t["up"], solve(build, part, t["up"], cases, jobs=jobs).sf, cost_of(t["up"]))


def add_tool(build: Path, part, cfg, p, jobs=1) -> dict:
    """print-orientation's view of the positions compare() found, and its own pick, solved in CalculiX too if it is another one."""
    m, cases, now, cost_of = surroundings(build, part, cfg)
    P = FC.Params(build)
    skipped = {k: why for k, c in cases.items() if (why := not_for_the_tool(c))}
    given = {k: setup(build, k, c, cfg, P, m) for k, c in cases.items() if k not in skipped}
    ways = [w["up"] for w in (p["now"], p["best"], *p.get("also", []))]
    a = ask_tool(build / f"{part}.stl", given, ways)
    a.only(np.array([fits_plate(m, u) for u in a.up]))
    p = dict(p, skipped=skipped, landed={k: round(v, 2) for k, v in a.landed.items()}, voxel_mm=round(float(a.voxel), 2),
             thin_share=round(float(a.thin), 3))
    for k in ("now", "best"):
        p[k] = dict(p[k], tool=round(a.strength(p[k]["up"]), 1))
    if "also" in p:
        p["also"] = [dict(w, tool=round(a.strength(w["up"]), 1)) for w in p["also"]]
    up = a.suggested()
    p["tool_way"] = next((p[k] for k in ("now", "best") if unit(p[k]["up"]) @ up > np.cos(np.radians(5))), None)
    if not p["tool_way"]:
        print(f"{build.name} {part}: print-orientation picks {name_up(up)}, solving it", flush=True)
        p["tool_way"] = as_way(up, solve(build, part, up, cases, jobs=jobs).sf, cost_of(up), round(a.strength(up), 1))
    return p


# ---------------------------------------------------------------------------------------------------- report
def weakest(way, p):
    """Lowest safety factor of a position of part p in the part's own plastic, and its case."""
    return min((v, k) for k, v in way["sf"].items() if k not in p.get("proof", []))


def _faces(way):
    return "; ".join(f"{v['side']} {v['cm2']:.0f} cm² ({v['touches']})" for v in way["cost"]["visible"] if v["cm2"] >= 1) or "none"


def verdict(p, sf_min):
    (a, case), (b, case_b) = weakest(p["now"], p), weakest(p["best"], p)
    if p["best"] == p["now"] or b < BETTER * a:
        return f"No position is clearly stronger (best {b:.2f} against {a:.2f} now). Nothing to gain from turning it."
    c = p["best"]["cost"]
    text = (f"**{p['best']['name']} is {b / a:.1f} times as strong** in the weakest case: SF {b:.2f} ({case_b}) against {a:.2f} ({case}) now. "
            f"It costs about {c['cm3']:.0f} cm³ of supports, {c['channel_cm3']:.0f} cm³ of them inside the beam channels, and marks visible "
            f"faces: {_faces(p['best'])}.")
    text += f" Today's position already meets the gate ({sf_min})." if a >= sf_min else f" Today's position is below the gate ({sf_min})."
    if p.get("proof"):
        x, y = (min(p[w]["sf"][k] for k in p["proof"]) for w in ("now", "best"))
        text += f" Proof print in PETG: SF {x:.2f} now, {y:.2f} there."
    return text


def report_md(r, sf_min):
    need = sorted({c["part"] for c in FC.load_config()["cases"].values()})
    L = ["# Which way up does each part print strongest?", "", LIMITS, ""]
    without = [f"{n} {part}" for n, b in r["builds"].items() for part, p in b["parts"].items() if "tool_way" not in p]
    if without:
        L += [f"**print-orientation did not run for {', '.join(without)}**, so its column is empty there. The safety factors don't depend on it.", ""]
    L += ["- **SF**: CalculiX safety factor in the weakest load case, solved with the layers of that position (`fea_check.py`, loads of `fea_cases.yaml`), "
          "in the part's final plastic. The PETG proof print is listed per case below.",
          "- **Layers**: print-orientation's figure, % of the strongest position that stands and fits the H2S plate, worst load case.",
          "- **Supports**: if every overhang flatter than 45° got one. *Accepted* are overhangs of today's position in `overhang_baseline.json`; the "
          "print guide prints most of them without.",
          "- Two meshes of the same part can differ by about 10 %, so smaller differences mean nothing.", ""]
    for n, b in r["builds"].items():
        g = b["geometry"]
        L += [f"## {n}, {b['hand']}-handed", "", f"Geometry: revision {g['revision']}, parameters `{g['params']}`.", ""]
        missing = [p for p in need if p not in b["parts"]]
        if missing:
            L += [f"**NOT CHECKED: {', '.join(missing)}**", ""]
        L += ["| Part | Position | SF | Weakest case | Layers | Supports cm³ | In beam channels cm³ | Visible faces marked |", "|---|---|---|---|---|---|---|---|"]
        for part, p in b["parts"].items():
            ways = [("now", p["now"])]
            if p["best"] != p["now"]:
                ways.append(("best", p["best"]))
            if p.get("tool_way") and p["tool_way"] not in (p["now"], p["best"]):
                ways.append(("the tool's pick", p["tool_way"]))
            ways += [("also solved", w) for w in p.get("also", [])]
            for what, w in ways:
                sf, case = weakest(w, p)
                c = w["cost"]
                extra = f" (+{c['accepted_cm3']:.0f} accepted)" if c["accepted_cm3"] else ""
                L.append(f"| {part} | {w['name']} ({what}) | {sf:.2f} | {case} | {'–' if w['tool'] is None else format(w['tool'], '.0f') + ' %'} | "
                         f"{c['cm3']:.0f}{extra} | {c['channel_cm3']:.0f} | {_faces(w)} |")
        L.append("")
        for part, p in b["parts"].items():
            L.append(f"- **{part}**: {verdict(p, sf_min)} The best of any tilt, plate or not, would reach about {p['any_tilt']:.2f} (estimate).")
            close = [t for t in p.get("tried", []) if "cost" in t]
            if p["best"] != p["now"] and len(close) > 1:
                L += ["", f"  Positions of the {part} about as strong (SF estimated from the stresses of today's solution):", "",
                      "  | Position | SF, estimate | Supports cm³ | In beam channels cm³ | Visible faces marked |", "  |---|---|---|---|---|"]
                L += [f"  | {t['name']} | {t['estimate']:.2f} | {t['cost']['cm3']:.0f} | {t['cost']['channel_cm3']:.0f} | {_faces(t)} |" for t in close]
                L.append("")
        L += ["", "Safety factor per case, in the order of the table's positions:", ""]
        for part, p in b["parts"].items():
            ways = [p["now"]] + ([p["best"]] if p["best"] != p["now"] else []) + p.get("also", [])
            L.append(f"- {part} ({' / '.join(w['name'] for w in ways)}): " + ", ".join(
                f"{k} " + " / ".join(f"{w['sf'][k]:.2f}" for w in ways) for k in p["now"]["sf"]))
        skipped = {k: why for p in b["parts"].values() for k, why in p.get("skipped", {}).items()}
        if skipped:
            L += ["", f"Judged by CalculiX only, print-orientation can't take them: {', '.join(skipped)} ({next(iter(skipped.values()))})."]
        L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("builds", type=Path, nargs="*", help="build folders; the report goes to the first one's orientation/")
    ap.add_argument("--part", action="append")
    ap.add_argument("--no-tool", action="store_true", help="leave print-orientation out")
    ap.add_argument("--get-tool", action="store_true", help="fetch the pinned print-orientation and stop")
    ap.add_argument("--jobs", type=int, default=1, help="CalculiX cases side by side; one at a time uses the faster direct solver")
    ap.add_argument("--also", action="append", default=[], metavar="PART=POSITION", help="solve this position too, named as in results.json")
    a = ap.parse_args(argv)
    if a.get_tool:
        print(f"print-orientation at {COMMIT[:7]} is in {get_tool(tool_dir())}")
        return 0
    if not a.builds:
        ap.error("name at least one build, e.g. out/b1")
    if not a.no_tool:
        check_tool(tool_dir())
    cfg = FC.load_config()
    parts = [p for p in dict.fromkeys(c["part"] for c in cfg["cases"].values()) if not a.part or p in a.part]
    for item in a.also:
        if "=" not in item or item.partition("=")[0] not in parts:
            raise SystemExit(f"orient_check: --also {item}: want PART=POSITION, with a part that has a load case and is checked in this run")
    out = a.builds[0] / "orientation"
    out.mkdir(exist_ok=True)
    f = out / "results.json"
    r = {"commit": COMMIT, "cases": hashlib.sha256(FC.CASES.read_bytes()).hexdigest()[:12], "builds": {}}
    if f.exists():                                           # solved parts stay while loads and geometry are the same: delete the file to redo
        old = json.loads(f.read_text())
        r["builds"] = old["builds"] if all(old.get(k) == r[k] for k in ("commit", "cases")) else {}
    for build in a.builds:
        stamp = FC.geometry_stamp(build)
        b = r["builds"].get(build.name)
        if not b or FC.stale(b, stamp):
            b = r["builds"][build.name] = {"hand": "left" if PE.face_side(build) > 0 else "right", "geometry": stamp, "parts": {}}
        for part in parts:
            for step in ("compare", "also", "tool"):
                p = b["parts"].get(part)
                if step == "compare" and not p:
                    b["parts"][part] = compare(build, part, cfg, a.jobs)
                elif step == "also":
                    known = {w["name"] for w in (p["now"], p["best"], *p.get("also", []))}
                    for t in find_also(a.also, part, p):
                        if t["name"] not in known:
                            p.setdefault("also", []).append(solve_also(build, part, cfg, t, a.jobs))
                elif step == "tool" and not a.no_tool and "tool_way" not in p:
                    b["parts"][part] = add_tool(build, part, cfg, p, a.jobs)
                f.write_text(json.dumps(r, indent=1))
                (out / "report.md").write_text(report_md(r, cfg["settings"]["sf_min"]))
    print(f"report: {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
