"""Strength zones (#125): the stretches of a part that print with denser infill, from strength_zones.yaml.

    python3 strength_zones.py out/b1           # list a build's zones, their volume in the part and the weight they add

One list for the print files (print_export.py), the strength check (fea_check.py), the weight estimate
(weight_estimate.py) and the print guide's table. Zones are convex shapes in the design frame. They change print
settings only; they are never plastic of their own.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np
import trimesh
import yaml

HERE = Path(__file__).resolve().parent
LIST = HERE / "strength_zones.yaml"
AXES = "xyz"
FAR = 1000.0                 # an open end: past any part
FACETS = 64                  # sides of a cylinder
PRINTS = {"final", "proto"}
# Bambu Studio's names (PrintConfig.cpp, sparse_infill_pattern / top_surface_pattern): at 100 % it accepts only SOLID
SOLID = {"concentric", "zig-zag", "monotonic", "monotonicline", "globalmonotonicline", "alignedrectilinear", "hilbertcurve",
         "archimedeanchords", "octagramspiral"}
SPARSE = {"concentric", "zig-zag", "grid", "line", "cubic", "triangles", "tri-hexagon", "gyroid", "honeycomb",
          "alignedrectilinear", "3dhoneycomb", "hilbertcurve", "archimedeanchords", "octagramspiral", "crosshatch"}


@dataclass(frozen=True)
class Zone:
    name: str
    infill: float            # 0 to 1
    pattern: str
    mesh: trimesh.Trimesh    # closed and convex, design frame

    @cached_property
    def planes(self):
        """(normals, offsets) of the shape's faces; inside is normal . x <= offset."""
        n = self.mesh.face_normals
        return n, np.einsum("ij,ij->i", n, self.mesh.triangles[:, 0])

    def distance(self, pts):
        """Below 0 inside, 0 on the shape's surface (exact there), above 0 outside."""
        n, d = self.planes
        return (np.atleast_2d(pts) @ n.T - d).max(axis=1)

    def contains(self, pts, tol=0.0):
        return self.distance(pts) <= tol


def load(path=LIST) -> dict:
    return yaml.safe_load(Path(path).read_text())


def values(build) -> dict:
    """A build's parameter values, from its params.json."""
    import json
    pj = json.loads((Path(build) / "params.json").read_text())
    return {k: v["value_mm"] for k, v in pj["params"].items()}


def problems(doc: dict) -> list[str]:
    """What Bambu Studio would refuse, or the print files can't hold."""
    out = []
    for part, rows in doc.items():
        names = [r["name"] for r in rows]
        if len(set(names)) != len(names):
            out.append(f"{part}: two zones with one name")
        for r in rows:
            at = f"{part}, {r['name']}"
            if not 1 <= r["infill"] <= 100:
                out.append(f"{at}: infill {r['infill']} is not a percentage")
            if r["pattern"] not in (SOLID & SPARSE if r["infill"] == 100 else SPARSE):
                out.append(f"{at}: Bambu Studio refuses {r['pattern']} at {r['infill']} %")
            if set(r["prints"]) != PRINTS:
                out.append(f"{at}: prints {r['prints']}, but a part has one print file for {' and '.join(sorted(PRINTS))}")
            if ("box" in r) == ("cylinder" in r):
                out.append(f"{at}: needs a box or a cylinder")
    return out


def _ev(x, vals) -> float:
    return float(x) if isinstance(x, (int, float)) else float(eval(str(x), {"__builtins__": {}}, vals))


def _ends(span, vals):
    lo, hi = span or (None, None)
    a, b = -FAR if lo is None else _ev(lo, vals), FAR if hi is None else _ev(hi, vals)
    return min(a, b), max(a, b)                       # an expression with a side's sign may come out either way round


def _shape(row, vals) -> trimesh.Trimesh:
    if "box" in row:
        lo, hi = np.array([_ends(row["box"].get(a), vals) for a in AXES]).T
        m = trimesh.creation.box(bounds=[lo, hi])
    else:
        c = row["cylinder"]
        k = AXES.index(c["axis"])
        lo, hi = _ends(c["span"], vals)
        m = trimesh.creation.cylinder(radius=_ev(c["d"], vals) / 2, height=hi - lo, sections=FACETS)
        m.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], np.eye(3)[k]))
        mid = [(lo + hi) / 2 if i == k else _ev(c["at"][AXES[i]], vals) for i in range(3)]
        m.apply_translation(mid)
    if not m.is_volume:
        raise RuntimeError(f"strength zone '{row['name']}' is not a closed shape")
    return m


def zones(part: str, vals, doc: dict | None = None) -> list[Zone]:
    """A part's zones for a set of parameter values (anything with vals[name]), in the order Bambu Studio applies them."""
    doc = load() if doc is None else doc
    bad = problems(doc)
    if bad:
        raise RuntimeError("strength_zones.yaml: " + "; ".join(bad))
    return [Zone(r["name"], r["infill"] / 100.0, r["pattern"], _shape(r, vals)) for r in doc.get(part, [])]


def infill_at(zs: list[Zone], pts, base: float) -> np.ndarray:
    """Infill (0 to 1) at points of the design frame: the last zone that holds the point, else the part's own."""
    out = np.full(len(pts), float(base))
    for z in zs:
        out[z.contains(pts)] = z.infill
    return out


def pieces(m: trimesh.Trimesh, zs: list[Zone]):
    """[(zone, its solid in the part, less any later zone, mask of that solid's faces that are the part's own skin)]."""
    out = []
    for i, z in enumerate(zs):
        s = trimesh.boolean.intersection([m, z.mesh], engine="manifold")
        if zs[i + 1:] and len(s.faces):
            s = trimesh.boolean.difference([s] + [o.mesh for o in zs[i + 1:]], engine="manifold")
        if not len(s.faces):
            continue
        cut = np.zeros(len(s.faces), bool)
        for o in zs[i:]:                              # a face lying on a zone's surface is a cut, not skin
            n, d = o.planes
            v = s.triangles.reshape(-1, 3) @ n.T - d
            cut |= (np.abs(v).reshape(-1, 3, len(d)).max(axis=1) < 1e-3).any(axis=1)
        out.append((z, s, ~cut))
    return out


PATTERN_NAME = {"zig-zag": "rectilinear"}


def _where(row, vals) -> str:
    """A zone's shape and place in words, for one build's values."""
    n = lambda v: f"{v:.0f}"
    if "cylinder" in row:
        c = row["cylinder"]
        at = ", ".join(f"{a.upper()} {n(_ev(v, vals))}" for a, v in c["at"].items())
        lo, hi = _ends(c["span"], vals)
        return f"cylinder {n(_ev(c['d'], vals))} mm across at {at}, {c['axis'].upper()} {n(lo)} to {n(hi)}"
    bits = []
    for a, span in row["box"].items():
        lo, hi = _ends(span, vals)
        bits.append(f"{a.upper()} {'the end' if lo == -FAR else n(lo)} to {'the end' if hi == FAR else n(hi)}")
    return "box, " + ", ".join(bits)


def guide_rows(doc: dict, vals) -> list[str]:
    """The rows of the print guide's "Strength modifiers" table, with places for one build's values."""
    return [f"| {part.replace('_', ' ').capitalize()} | {r['name'][0].upper() + r['name'][1:]} | {_where(r, vals)} | "
            f"{r['infill']} % {PATTERN_NAME.get(r['pattern'], r['pattern'])} |" for part, rows in doc.items() for r in rows]


def main(argv):
    build = Path(argv[0] if argv else "out/b1")
    import weight_estimate as W
    vals = values(build)
    for part in load():
        m = trimesh.load(build / f"{part}.stl", force="mesh")
        up = W.print_up(build, part, m)
        for z, s, _ in pieces(m, zones(part, vals)):
            lo, hi = np.clip(z.mesh.bounds, m.bounds[0], m.bounds[1]).round(1)
            print(f"{part}: {z.name}: {z.infill:.0%} {z.pattern}, X {lo[0]:g}..{hi[0]:g} Y {lo[1]:g}..{hi[1]:g} "
                  f"Z {lo[2]:g}..{hi[2]:g}, {s.volume / 1000:.1f} cm3 of the part")
        for prof in W.PROFILES:
            a, b = (W.printed_part(m, part, up, prof, zs)["g"] for zs in (zones(part, vals), []))
            print(f"  {prof}: {b:g} g without zones, {a:g} g with, {a - b:+.1f} g")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
