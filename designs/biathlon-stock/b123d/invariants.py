"""Design invariants: hard pass/fail geometry checks on a build's stock bodies.

The locked reference volumes and points live in invariants.yaml. Each check names the constraint it protects,
so a failure says what broke, not just that something moved.

    python3 invariants.py                    # out/b1 (the current build), report to stdout
    python3 invariants.py --export out/b1 --report out/b1/invariants.md

Check kinds (all coordinates in the design frame, mm: X forward along the bore with 0 at the trigger,
Y up with 0 on the bore, Z to the shooter's right):
  keep_out  no material inside the region (at most max_mm3 of overlap, for mesh tessellation)
  filled    the region is at least min_fill solid (must-contact, or an exact surface position when it is a thin
            slab just inside a wall that a keep_out on the other side pins from outside)
  params    exported parameter values equal the locked numbers
  fits      every printed part fits the printer's build volume in some axis order
  hardware  every bought part sits clear of the printed material and inside the local outline (no snag)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).parent
DESIGN = HERE.parent
SPEC = HERE / "invariants.yaml"

try:
    import manifold3d as m3d
    import trimesh
except ImportError as e:  # pragma: no cover
    raise SystemExit(f"invariants need trimesh and manifold3d: pip install trimesh manifold3d ({e})")


# ---------------------------------------------------------------- loading


CURRENT = HERE / "out" / "b1"


def newest_export(root: Path = CURRENT) -> Path:
    """The default build to check: out/b1, what stock.py builds from design_params.py today."""
    if not (root / "params.json").exists():
        raise FileNotFoundError(f"no build at {root}; run stock.py --out {root.relative_to(HERE)} first")
    return root


def to_manifold(mesh: "trimesh.Trimesh") -> "m3d.Manifold":
    m = m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                              tri_verts=np.asarray(mesh.faces, np.uint32)))
    if m.status() != m3d.Error.NoError:
        raise ValueError(f"mesh is not a closed solid ({m.status()})")
    return m


@dataclass
class Model:
    export: Path
    parts: dict = field(default_factory=dict)        # name -> Manifold
    meshes: dict = field(default_factory=dict)       # name -> trimesh
    hardware: dict = field(default_factory=dict)
    params: dict = field(default_factory=dict)
    options: set = field(default_factory=set)

    @classmethod
    def load(cls, export: Path, spec: dict) -> "Model":
        mdl = cls(Path(export))
        skip = set(spec.get("ignore_parts", []))
        for f in sorted(mdl.export.glob("*.stl")):
            if f.stem in skip:
                continue
            mesh = trimesh.load(f, force="mesh")
            mdl.meshes[f.stem] = mesh
            mdl.parts[f.stem] = to_manifold(mesh)
        for f in sorted((mdl.export / "hardware").glob("*.stl")):
            mdl.hardware[f.stem] = trimesh.load(f, force="mesh")
        pj = mdl.export / "params.json"
        if pj.exists():
            mdl.params = json.loads(pj.read_text())["params"]
        br = mdl.export / "build_report.json"         # build style flags (Option D, the build style since 2026-12-14)
        if br.exists():
            meta = json.loads(br.read_text())
            meta = meta.get("meta", meta)
            mdl.options = {k for k in ("option_d",) if meta.get(k)}
        if not mdl.parts:
            raise FileNotFoundError(f"no part STLs in {mdl.export}")
        return mdl

    def value(self, ref):
        """A number, or {param: name} / {param: name, plus: n, times: k} (k * value + n) for athlete-fitted positions and
        for the features that follow a parameter (review F-10, PRN-9)."""
        if isinstance(ref, (int, float)):
            return float(ref)
        if isinstance(ref, dict) and "param" in ref:
            p = self.params.get(ref["param"])
            if p is None:
                raise KeyError(f"parameter {ref['param']} is not in params.json")
            return float(ref.get("times", 1)) * float(p["value_mm"]) + float(ref.get("plus", 0))
        raise ValueError(f"bad number {ref!r}")


# ---------------------------------------------------------------- regions

SEG = 96


def region(mdl: Model, r: dict) -> "m3d.Manifold":
    """box: {x: [a, b], y: [a, b], z: [a, b]}; cyl: {axis: x|y|z, at: [u, v], r, span: [a, b]};
    ring: cyl with r_in; bore: {from, dir, r, len} along any axis; union: [regions...]."""
    v = mdl.value
    if "union" in r:
        out = None
        for sub in r["union"]:
            s = region(mdl, sub)
            out = s if out is None else out + s
        return out
    if "box" in r:
        b = r["box"]
        lo = [min(v(b[k][0]), v(b[k][1])) for k in "xyz"]
        hi = [max(v(b[k][0]), v(b[k][1])) for k in "xyz"]
        return m3d.Manifold.cube([h - l for l, h in zip(lo, hi)]).translate(lo)
    if "bore" in r:                          # bore: {from: [x, y, z], dir: [dx, dy, dz], r, len}: a slanted cylinder
        c = r["bore"]
        o = [v(q) for q in c["from"]]
        dx, dy, dz = (float(q) for q in c["dir"])
        n = math.sqrt(dx * dx + dy * dy + dz * dz)
        dx, dy, dz = dx / n, dy / n, dz / n
        rad_poly = v(c["r"]) / math.cos(math.pi / SEG)
        body = m3d.Manifold.cylinder(v(c["len"]), rad_poly, rad_poly, SEG)
        rx, ry = -math.degrees(math.asin(dy)), math.degrees(math.atan2(dx, dz))
        return body.rotate([rx, ry, 0]).translate(o)
    if "cyl" in r:
        c = r["cyl"]
        a, b = sorted((v(c["span"][0]), v(c["span"][1])))
        rad = v(c["r"])
        # circumscribed polygon so a keep-out cylinder is never smaller than its nominal radius
        rad_poly = rad / math.cos(math.pi / SEG)
        body = m3d.Manifold.cylinder(b - a, rad_poly, rad_poly, SEG)
        if "r_in" in c:
            body = body - m3d.Manifold.cylinder(b - a + 2, v(c["r_in"]), v(c["r_in"]), SEG).translate([0, 0, -1])
        u, w = (v(c["at"][0]), v(c["at"][1]))
        axis = c["axis"]
        if axis == "z":                      # at = [x, y]
            return body.translate([u, w, a])
        if axis == "x":                      # at = [y, z]: cylinder z -> x
            return body.rotate([0, 90, 0]).translate([a, u, w])
        if axis == "y":                      # at = [x, z]: cylinder z -> y
            return body.rotate([-90, 0, 0]).translate([u, a, w])
        raise ValueError(f"bad axis {axis}")
    raise ValueError(f"unknown region {r}")


def bbox_text(m: "m3d.Manifold") -> str:
    lo, hi = np.array(m.bounding_box()[:3]), np.array(m.bounding_box()[3:])
    return "X {:.1f}..{:.1f}  Y {:.1f}..{:.1f}  Z {:.1f}..{:.1f}".format(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])


# ---------------------------------------------------------------- checks


@dataclass
class Result:
    id: str
    group: str
    constraint: str
    ok: bool
    detail: str
    source: str = ""
    skipped: bool = False


def check_region(mdl: Model, chk: dict) -> "m3d.Manifold":
    reg = region(mdl, chk["region"])
    if chk.get("_dx"):
        reg = reg.translate([chk["_dx"], 0, 0])
    m = chk.get("mirror_if")
    if m and mdl.params.get(m["param"]) and float(mdl.params[m["param"]]["value_mm"]) == float(m["equals"]):
        reg = reg.mirror([0, 0, 1])
    return reg


def _parts_for(mdl: Model, chk: dict):
    want = chk.get("parts")
    if want is None:
        return dict(mdl.parts)
    return {k: mdl.parts[k] for k in want if k in mdl.parts}


def check_keep_out(mdl: Model, chk: dict) -> tuple[bool, str]:
    reg = check_region(mdl, chk)
    limit = float(chk.get("max_mm3", 0.5))
    hits = []
    for name, part in _parts_for(mdl, chk).items():
        inter = part ^ reg
        vol = inter.volume()
        if vol > limit:
            hits.append(f"{name} {vol:.1f} mm³ at {bbox_text(inter)}")
    if hits:
        return False, "material inside: " + "; ".join(hits)
    return True, "clear"


def check_hardware_keep_out(mdl: Model, chk: dict) -> tuple[bool, str]:
    """No bought part reaches into the region (review F-10: no bolt head or nut in the IBU marking surface)."""
    if not mdl.hardware:
        return False, "no hardware/ STLs in the export"
    lo, hi = (np.array(v) for v in (check_region(mdl, chk).bounding_box()[:3], check_region(mdl, chk).bounding_box()[3:]))
    hits = [name for name, hw in mdl.hardware.items()
            if np.any(np.all((hw.vertices > lo) & (hw.vertices < hi), axis=1))]
    return (not hits), ("hardware inside: " + ", ".join(hits) if hits else "clear")


def check_filled(mdl: Model, chk: dict) -> tuple[bool, str]:
    reg = check_region(mdl, chk)
    parts = list(_parts_for(mdl, chk).values())
    solid = parts[0]
    for p in parts[1:]:
        solid = solid + p
    need = float(chk.get("min_fill", 0.95))
    fill = (solid ^ reg).volume() / reg.volume()
    if fill < need:
        return False, f"only {fill:.0%} solid (needs {need:.0%}) in {bbox_text(reg)}"
    return True, f"{fill:.0%} solid"


def check_params(mdl: Model, chk: dict) -> tuple[bool, str]:
    if not mdl.params:
        return False, "params.json missing from the export"
    bad = []
    tol = float(chk.get("tol", 0.005))
    for name, want in chk["values"].items():
        p = mdl.params.get(name)
        if p is None:
            bad.append(f"{name} missing")
        elif abs(float(p["value_mm"]) - float(want)) > tol:
            bad.append(f"{name} = {p['value_mm']} (locked {want})")
    return (not bad), ("; ".join(bad) if bad else f"{len(chk['values'])} values match")


def check_fits(mdl: Model, chk: dict) -> tuple[bool, str]:
    """Every printed part fits the build volume. With allow_rotation, a part may lie on any of its three axes and turn
    on the plate (0.25 degree steps, convex outline of its footprint), as a long part printed diagonally does."""
    vol = [float(v) for v in chk["build_volume"]]           # plate X, plate Y, height
    margin = float(chk.get("margin", 0.0))
    bad, notes = [], []
    skip = set(chk.get("skip", []))
    for name, mesh in mdl.meshes.items():
        if name in skip:            # loose small parts exported in place (option C bolt caps), printed as a batch
            continue
        size = sorted(float(s) for s in mesh.extents)
        if all(s <= v for s, v in zip(size, sorted(vol))):
            continue
        fit = None
        if chk.get("allow_rotation"):
            fit = _fits_rotated(np.asarray(mesh.vertices), vol, margin)
        if fit:
            notes.append(f"{name} fits only with its {fit[0].upper()} axis up, turned {fit[1]:.0f}° on the plate")
        else:
            bad.append(f"{name} {'×'.join(f'{s:.0f}' for s in mesh.extents)}")
    if bad:
        return False, "too big: " + "; ".join(bad)
    return True, f"{len(mdl.meshes)} parts fit" + (" (" + "; ".join(notes) + ")" if notes else "")


def _fits_rotated(pts: np.ndarray, vol: list, margin: float):
    """(axis that points up, plate angle) for the first pose whose footprint fits the plate, or None."""
    from scipy.spatial import ConvexHull      # noqa: PLC0415 (only needed for the rotated check)
    plate = (vol[0] - 2 * margin, vol[1] - 2 * margin)
    for up, (a, b) in (("z", (0, 1)), ("y", (0, 2)), ("x", (1, 2))):
        h = np.ptp(pts[:, "xyz".index(up)])
        if h > vol[2]:
            continue
        foot = pts[:, [a, b]]
        foot = foot[ConvexHull(foot).vertices]
        for deg in np.arange(0, 180, 0.25):
            t = math.radians(float(deg))
            rot = foot @ np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
            w, d = np.ptp(rot[:, 0]), np.ptp(rot[:, 1])
            if (w <= plate[0] and d <= plate[1]) or (w <= plate[1] and d <= plate[0]):
                return up, deg
    return None


def check_hardware(mdl: Model, chk: dict) -> tuple[bool, str]:
    if not mdl.hardware:
        return False, "no hardware/ STLs in the export"
    limit = float(chk.get("max_mm3", 2.0))
    margin = float(chk.get("outline_margin", 15.0))
    tol = float(chk.get("outline_tol", 0.3))
    allmesh = trimesh.util.concatenate(list(mdl.meshes.values()))
    solid = None
    for p in mdl.parts.values():
        solid = p if solid is None else solid + p
    # a bore printed undersize to be reamed to size (option B tubes, review F-06) overlaps its tube by a thin shell:
    # accepted when the overlap is no thicker than the ream allowance (thickness ~ 2 x volume / surface area)
    ream = mdl.value(chk["ream_allowance"]) if chk.get("ream_allowance") and \
        chk["ream_allowance"].get("param") in mdl.params else 0.0
    bad, reamed = [], []
    for name, hw in mdl.hardware.items():
        hm = to_manifold(hw)
        inter = hm ^ solid
        vol = inter.volume()
        if vol > limit:
            t = 2 * vol / max(inter.surface_area(), 1e-9)
            if ream > 0 and t <= 0.6 * ream:
                reamed.append(name)
            else:
                bad.append(f"{name} overlaps the print by {vol:.1f} mm³")
        lo, hi = hw.bounds[0] - margin, hw.bounds[1] + margin
        near = allmesh.vertices[np.all((allmesh.vertices >= lo) & (allmesh.vertices <= hi), axis=1)]
        if len(near) < 4:
            bad.append(f"{name} has no printed part around it")
            continue
        hull = trimesh.convex.convex_hull(near)
        d = _hull_outside(hull, hw.vertices)
        if d > tol:
            bad.append(f"{name} stands {d:.1f} mm proud of the outline ({bbox_text(hm)})")
    ok_text = f"{len(mdl.hardware)} parts recessed and clear" + (f" ({', '.join(reamed)} in reamed bores)" if reamed else "")
    return (not bad), ("; ".join(bad) if bad else ok_text)


def _hull_outside(hull: "trimesh.Trimesh", pts: np.ndarray) -> float:
    """Largest distance of any point outside a convex hull (0 if all inside), from its face planes."""
    n = hull.face_normals
    o = hull.triangles[:, 0, :]
    d = np.einsum("pk,fk->pf", pts, n) - np.einsum("fk,fk->f", o, n)
    return float(max(0.0, d.max(axis=1).max()))


KINDS = {"keep_out": check_keep_out, "filled": check_filled, "params": check_params, "fits": check_fits,
         "hardware": check_hardware, "hardware_keep_out": check_hardware_keep_out}


def load_spec(path: Path = SPEC) -> dict:
    return yaml.safe_load(path.read_text())


def iter_checks(spec: dict):
    """Each check, with a pattern {dx, count} expanded into numbered copies (id-1, id-2, ...)."""
    for group in spec["groups"]:
        for chk in group["checks"]:
            pat = chk.get("pattern")
            if not pat:
                yield group, chk
                continue
            for i in range(int(pat["count"])):
                yield group, dict(chk, id=f"{chk['id']}-{i + 1}", _dx=i * float(pat["dx"]),
                                  constraint=f"{chk['constraint']} (slot {i + 1})")


def run_check(mdl: Model, group: dict, chk: dict) -> Result:
    need = chk.get("needs_parts") or chk.get("parts") or []
    missing = [p for p in need if p not in mdl.parts]
    base = dict(id=chk["id"], group=group["name"], constraint=chk["constraint"], source=chk.get("source", ""))
    # option-specific checks: needs_param runs the check only when the export has that parameter, absent_param only
    # when it does not (option C's top-loading mag slots replace the side-loading ones)
    for key, want in (("needs_param", True), ("absent_param", False)):
        name = chk.get(key)
        if name and (name in (mdl.params or {})) != want:
            return Result(ok=True, skipped=True, detail=f"skipped: not this build option ({key} {name})", **base)
    for key, want in (("needs_option", True), ("absent_option", False)):
        name = chk.get(key)
        if name and (name in mdl.options) != want:
            return Result(ok=True, skipped=True, detail=f"skipped: not this build style ({key} {name})", **base)
    if missing and chk.get("needs_parts"):
        return Result(ok=True, skipped=True, detail=f"skipped: {', '.join(missing)} not in this export", **base)
    ok, detail = KINDS[chk["kind"]](mdl, chk)
    return Result(ok=ok, detail=detail, **base)


def run_all(export: Path | None = None, spec: dict | None = None) -> list[Result]:
    spec = spec or load_spec()
    mdl = Model.load(export or newest_export(), spec)
    return [run_check(mdl, g, c) for g, c in iter_checks(spec)]


def report(results: list[Result], export: Path) -> str:
    fails = [r for r in results if not r.ok]
    lines = [f"# Design invariants: {export.name}", "",
             f"**{'PASS' if not fails else 'FAIL'}**: {len(results) - len(fails)} of {len(results)} checks pass.", ""]
    if fails:
        lines += ["## Broken constraints", ""]
        for r in fails:
            lines.append(f"- **{r.id}** ({r.group}): {r.constraint}. {r.detail}")
        lines.append("")
    lines += ["## All checks", "", "| | Check | Constraint | Result |", "|---|---|---|---|"]
    for r in results:
        mark = "skip" if r.skipped else ("ok" if r.ok else "FAIL")
        lines.append(f"| {mark} | {r.id} | {r.constraint} | {r.detail} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--export", type=Path, help="folder with the part STLs, hardware/ and params.json")
    ap.add_argument("--report", type=Path, help="write the Markdown report here")
    a = ap.parse_args(argv)
    export = a.export or newest_export()
    res = run_all(export)
    text = report(res, export)
    if a.report:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(text)
    print(text)
    return 0 if all(r.ok for r in res) else 1


if __name__ == "__main__":
    sys.exit(main())
