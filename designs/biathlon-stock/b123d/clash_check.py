"""Clash / keep-solid gate (template phase 2, 2026-12-12): one generic check that works for any action template.

1. keep-solid: every zone the template needs solid round the action (template.keep_solid(): bed walls, washer
   shoulders, key seat, trigger ledge) is solid main body. A beam, screw, window or marking cut into it fails.
2. envelope: nothing printed or bought enters the space the action, its moving parts and the floating barrel take
   (template.envelope(): receiver less its bolt holes and key slot, bolt travel behind it, bolt handle, safety,
   trigger group, magazine and its drop path, the steel key, the barrel plus its free-float gap). A standing block
   under the magazine, a beam into the trigger pocket or a channel too tight for the barrel fails.
3. assembly: no two bodies of the stock overlap (printed parts with each other and with the beams and bought
   hardware; hardware with hardware is not checked: a screw sits in its nut). Known, accepted overlaps are listed in
   clash_baseline.json with a reason; a new one fails.

    python3 clash_check.py out/b1                        # exit 1 on a clash
    python3 clash_check.py out/b1 --report out/b1/clashes.md
    python3 clash_check.py out/b1 --write-baseline       # only with Darren's OK for every listed overlap

The build's own params.json (its athlete and sides) picks the parameters; the body list comes from its
stock_assembly.step (one child per printed part, plus 'beams' and 'hardware').
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import build123d as bd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import action_template as AT  # noqa: E402
import stock  # noqa: E402

BASELINE = HERE / "clash_baseline.json"
TOL = 0.5          # mm3: smaller overlaps are boolean noise on touching faces
PAD = 0.0


def bodies(build: Path):
    """(name, solid) for every printed solid, beam and bought part in the build's assembly."""
    a = bd.import_step(str(build / "stock_assembly.step"))
    out = []
    for c in a.children:
        sols = c.solids()
        if c.label in ("beams", "hardware"):
            for i, s in enumerate(sols):
                bb = s.bounding_box()
                out.append((f"{c.label}@{bb.center().X:.0f},{bb.center().Y:.0f},{bb.center().Z:.0f}", s, c.label))
        else:
            for i, s in enumerate(sols):
                out.append((c.label if len(sols) == 1 else f"{c.label}#{i}", s, "printed"))
    return out


def _overlap(a, b):
    ba, bb = a.bounding_box(), b.bounding_box()
    if (ba.max.X < bb.min.X or bb.max.X < ba.min.X or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y
            or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z):
        return 0.0, None
    try:
        i = a & b
        if i is None:              # build123d gives None for an empty intersection
            return 0.0, None
        sols = i.solids() if hasattr(i, "solids") else [x for y in i for x in y.solids()]
        v = sum(s.volume for s in sols)
        if v > 0:
            i = bd.Compound(sols)
    except Exception:          # pragma: no cover  (OCCT boolean failure: report it, never pass it silently)
        return float("nan"), None
    return v, (i.bounding_box() if v > 0 else None)


def _box(bb):
    return f"{bb.min.X:.1f}..{bb.max.X:.1f} / {bb.min.Y:.1f}..{bb.max.Y:.1f} / {bb.min.Z:.1f}..{bb.max.Z:.1f}" if bb else ""


def check(build: Path):
    p = stock.load_params(build, None, False)[0]
    t = AT.template_for(p)
    bs = bodies(build)
    main = next(s for n, s, k in bs if n == "main_body")
    rows, fails = [], 0
    # 1. keep-solid zones
    for name, z in t.keep_solid():
        miss = (z - main).volume
        ok = miss < 1.0
        fails += not ok
        rows.append(("keep-solid", name, "main_body", miss, "", "ok" if ok else "**FAIL: cut into**"))
    # 2. the action's envelope
    for zn, z in t.envelope():
        for n, s, kind in bs:
            v, bb = _overlap(z, s)
            if v != v or v > TOL:
                fails += 1
                rows.append(("envelope", zn, n, v, _box(bb), "**FAIL: enters the action's space**"))
    # 3. assembly overlaps
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else []
    found = []
    for i, (na, sa, ka) in enumerate(bs):
        for nb, sb, kb in bs[i + 1:]:
            if ka != "printed" and kb != "printed":
                continue
            if na.split("#")[0] == nb.split("#")[0]:
                continue
            v, bb = _overlap(sa, sb)
            if v != v or v > TOL:
                found.append((na, nb, v, bb))
    for na, nb, v, bb in found:
        hit = next((e for e in base if {e["a"], e["b"]} == {_kind(na), _kind(nb)} and _inside(bb, e["box"])
                    and v <= e["mm3"] * 1.25 + 2), None)
        fails += hit is None
        rows.append(("assembly", na, nb, v, _box(bb), f"ok: {hit['reason']}" if hit else "**NEW: not in the baseline**"))
    return fails, rows, found


def _kind(n):
    """Baseline key: printed parts by name, beams/hardware by kind only (their positions are in the box)."""
    return n.split("@")[0].split("#")[0]


def _inside(bb, box, pad=2.0):
    if bb is None:
        return True
    (x0, x1), (y0, y1), (z0, z1) = box
    return (x0 - pad <= bb.min.X and bb.max.X <= x1 + pad and y0 - pad <= bb.min.Y and bb.max.Y <= y1 + pad
            and z0 - pad <= bb.min.Z and bb.max.Z <= z1 + pad)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("--report")
    ap.add_argument("--write-baseline", action="store_true")
    a = ap.parse_args(argv)
    build = Path(a.build)
    fails, rows, found = check(build)
    if a.write_baseline:
        BASELINE.write_text(json.dumps([
            {"a": _kind(na), "b": _kind(nb), "mm3": round(v, 1),
             "box": [[round(bb.min.X, 1), round(bb.max.X, 1)], [round(bb.min.Y, 1), round(bb.max.Y, 1)],
                     [round(bb.min.Z, 1), round(bb.max.Z, 1)]], "reason": "TODO"}
            for na, nb, v, bb in found], indent=1))
    text = (f"# Clash / keep-solid check ({build.name})\n\n**{'PASS' if not fails else f'FAIL: {fails}'}**\n\n"
            "| check | zone / body | body | mm3 | box X / Y / Z | status |\n|---|---|---|---|---|---|\n"
            + "\n".join(f"| {c} | {x} | {y} | {v:.1f} | {b} | {s} |" for c, x, y, v, b, s in rows) + "\n")
    if a.report:
        Path(a.report).write_text(text)
    print(text)
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
