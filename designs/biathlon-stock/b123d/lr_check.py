"""Left/right check: a right-handed build must be the mirror image of the left-handed one.

Handedness is a parameter (face_side, with bolt_dir, mag_side and the harness side following it), so building the same
athlete with the sides swapped must give the same stock mirrored across the bore's centre plane (Z -> -Z), part by
part. The only places allowed to differ: the marking deboss (its text reads the right way round on both sides, so
it is not a mirror image) and the residuals in lr_baseline.json, each with its reason. Anything else that differs means a feature that
does not follow the handedness switches, or a cut that behaves differently on one side (the r66 hand stop feather lip).

    python3 lr_check.py out/b1 out/rh          # exit 1 on a difference outside the exceptions
    python3 lr_check.py out/b1 out/rh --report out/rh/lr_check.md

For each printed part: mirror the second build's STL, take both symmetric differences (manifold3d), split them into
connected pieces, and drop pieces under --tol mm3 (tessellation). A piece fully inside an exception box passes.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

import compare_exports as CE

HERE = Path(__file__).resolve().parent
PARTS = ["main_body", "forestock", "rear_stock", "grip_guard", "standing_block", "hand_stop", "bungee_clamp", "bolt_caps"]


def _marking_box(p):
    """The marking band on the mag-side skin of the forestock, both sides (text reads the right way on each)."""
    return ("forestock", (p["mark_x0"] - 5, p["mark_x1"] + 5), (-80.0, 20.0), (-60.0, 60.0), "marking text (reads the right way round on both sides)")


BASELINE = HERE / "lr_baseline.json"


def exceptions(params: dict):
    """The marking band, plus the known residuals in lr_baseline.json (each with its reason; add one only with a
    reason a reviewer accepts, never to pass a feature that should follow the handedness switches)."""
    v = {n: r["value_mm"] for n, r in params.items()}
    out = [_marking_box(v)]
    if BASELINE.exists():
        for e in json.loads(BASELINE.read_text()):
            out.append((e["part"], tuple(e["box"][0]), tuple(e["box"][1]), tuple(e["box"][2]), e["reason"], e["mm3"]))
    return out


SKIN_MM = 0.05     # a difference piece thinner than this on average (2 V / A) is tessellation, not geometry


def pieces(m):
    out = []
    for q in m.decompose():
        vol = q.volume()
        if vol <= 0 or 2 * vol / max(q.surface_area(), 1e-9) < SKIN_MM:
            continue
        lo, hi = q.bounding_box()[:3], q.bounding_box()[3:]
        out.append((vol, np.asarray(lo), np.asarray(hi)))
    return out


def mirrored(mesh):
    import manifold3d as m3d
    v = np.asarray(mesh.vertices, np.float64).copy()
    v[:, 2] *= -1
    f = np.asarray(mesh.faces, np.uint32)[:, ::-1].copy()     # mirroring flips the winding
    return m3d.Manifold(m3d.Mesh(vert_properties=v.astype(np.float32), tri_verts=f))


def check(a: Path, b: Path, tol: float = 2.0):
    pa = json.loads((a / "params.json").read_text())["params"]
    pb = json.loads((b / "params.json").read_text())["params"]
    sides = {k: (pa[k]["value_mm"], pb[k]["value_mm"]) for k in ("face_side", "bolt_dir") if k in pa and k in pb}
    rows, ok = [], True
    if not all(x == -y for x, y in sides.values()):
        return False, [f"the two builds must have opposite sides: {sides}"]
    exc = exceptions(pa)
    for name in PARTS:
        fa, fb = a / f"{name}.stl", b / f"{name}.stl"
        if not (fa.exists() and fb.exists()):
            if fa.exists() != fb.exists():
                ok = False
                rows.append(f"| {name} | only in one build | | FAIL |")
            continue
        _, sa = CE.solid(fa)
        mb, _ = CE.solid(fb)
        sb = mirrored(mb)
        bad, passed, total = [], [], 0.0
        for diff in (sa - sb, sb - sa):
            for vol, lo, hi in pieces(diff):
                if vol < tol:
                    continue
                total += vol
                hit = next((e for e in exc if e[0] == name and e[1][0] <= lo[0] and hi[0] <= e[1][1]
                            and e[2][0] <= lo[1] and hi[1] <= e[2][1] and e[3][0] <= lo[2] and hi[2] <= e[3][1]
                            and (len(e) < 6 or vol <= e[5] * 1.25 + 2)), None)
                box = f"{lo[0]:.1f}..{hi[0]:.1f} / {lo[1]:.1f}..{hi[1]:.1f} / {lo[2]:.1f}..{hi[2]:.1f}"
                (passed if hit else bad).append((vol, box, hit[4] if hit else ""))
        ok &= not bad
        for vol, box, why in bad:
            rows.append(f"| {name} | {vol:.1f} | {box} | **FAIL: not a mirror image** |")
        for vol, box, why in passed:
            rows.append(f"| {name} | {vol:.1f} | {box} | ok: {why} |")
        if not bad and not passed:
            rows.append(f"| {name} | 0 | | ok: mirror image (vol {sa.volume():.0f} / {sb.volume():.0f} mm3) |")
    return ok, rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("left")
    ap.add_argument("right")
    ap.add_argument("--tol", type=float, default=2.0, help="ignore difference pieces under this many mm3 (tessellation)")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    ok, rows = check(Path(a.left), Path(a.right), a.tol)
    text = (f"# Left/right check ({Path(a.left).name} vs mirrored {Path(a.right).name})\n\n"
            f"**{'PASS' if ok else 'FAIL'}**\n\n| part | mm3 | box X / Y / Z | status |\n|---|---|---|---|\n"
            + "\n".join(rows) + "\n")
    if a.report:
        Path(a.report).write_text(text)
    print(text)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
