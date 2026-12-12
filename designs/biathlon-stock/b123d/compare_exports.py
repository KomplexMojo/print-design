"""Check that two builds of the stock (stock.py --out DIR) hold the same geometry, part by part.

Used to prove a change to the build code that should not move anything (a refactor) really did not, and to check that
a partial rebuild gives the same parts as a full one.

    python3 compare_exports.py out/b1 out/b1-new

For every printed part in either export: volume, bounding box, and the volume of the symmetric difference of the two
solids (manifold3d). A part passes when the symmetric difference is under --tol mm^3 (default 1, for tessellation) and
the bounding boxes agree to 0.01 mm. Hardware bodies are compared by count, volume and bounding box. Parameters must
have the same values. Exit 1 on any difference.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

try:
    import manifold3d as m3d
    import trimesh
except ImportError as e:  # pragma: no cover
    raise SystemExit(f"compare_exports needs trimesh and manifold3d: pip install trimesh manifold3d ({e})")


def solid(path: Path):
    mesh = trimesh.load_mesh(path)
    m = m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                              tri_verts=np.asarray(mesh.faces, np.uint32)))
    if m.status() != m3d.Error.NoError:
        raise ValueError(f"{path.name}: not a closed solid ({m.status()})")
    return mesh, m


def compare_part(a: Path, b: Path, tol: float) -> tuple[bool, str]:
    ma, sa = solid(a)
    mb, sb = solid(b)
    va, vb = sa.volume(), sb.volume()
    sym = (sa - sb).volume() + (sb - sa).volume()
    bb = float(np.max(np.abs(np.asarray(ma.bounds) - np.asarray(mb.bounds))))
    ok = sym <= tol and bb <= 0.01
    return ok, f"vol {va:.1f} / {vb:.1f} mm3, sym diff {sym:.3f} mm3, bbox diff {bb:.4f} mm"


def compare(a: Path, b: Path, tol: float = 1.0, log=print, allow_new=False) -> bool:
    good = True
    parts = sorted({p.name for p in a.glob("*.stl")} | {p.name for p in b.glob("*.stl")})
    for name in parts:
        pa, pb = a / name, b / name
        if not (pa.exists() and pb.exists()):
            log(f"FAIL {name}: only in {a.name if pa.exists() else b.name}")
            good = False
            continue
        ok, msg = compare_part(pa, pb, tol)
        log(f"{'ok  ' if ok else 'FAIL'} {name}: {msg}")
        good &= ok
    ha, hb = sorted((a / "hardware").glob("*.stl")), sorted((b / "hardware").glob("*.stl"))
    if len(ha) != len(hb):
        log(f"FAIL hardware: {len(ha)} bodies / {len(hb)} bodies")
        good = False
    else:
        bad = [p.name for p, q in zip(ha, hb) if not compare_part(p, q, tol)[0]]
        log(f"{'ok  ' if not bad else 'FAIL'} hardware: {len(ha)} bodies" + (f", differ: {', '.join(bad)}" if bad else ""))
        good &= not bad
    ja, jb = (json.loads((d / "params.json").read_text())["params"] for d in (a, b))
    new = sorted(set(jb) - set(ja)) if allow_new else []
    if new:
        log(f"note parameters only in {b.name} (--allow-new): {', '.join(new)}")
    diff = sorted(n for n in set(ja) | set(jb)
                  if n not in new and (n not in ja or n not in jb or abs(ja[n]["value_mm"] - jb[n]["value_mm"]) > 1e-6))
    log(f"{'ok  ' if not diff else 'FAIL'} parameters: {len(ja)} / {len(jb)}" + (f", differ: {', '.join(diff[:20])}" if diff else ""))
    return good and not diff


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--tol", type=float, default=1.0, help="largest symmetric difference per part, mm^3")
    ap.add_argument("--allow-new", action="store_true", help="rows added in b (a refactor that adds parameters) are listed, not a failure")
    args = ap.parse_args(argv)
    ok = compare(args.a, args.b, args.tol, allow_new=args.allow_new)
    print("SAME GEOMETRY" if ok else "GEOMETRY DIFFERS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
