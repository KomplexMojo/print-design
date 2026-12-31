"""The live geometry gates on a test design (issue #129): invariants, overhangs, slivers, clashes.

    python3 trials/rear_bar/gates.py rb1        # -> out/rb1/gates.md, exit 1 on anything not listed below

The live baselines and limits are used as they are. What the test design does differently is listed in EXPECTED, with the
b1 feature it comes from, and is reported as "needs Darren's OK", never as a pass.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path[:0] = [str(LIVE), str(HERE)]

import clash_check as CC  # noqa: E402
import invariants as INV  # noqa: E402
import overhang_check as OV  # noqa: E402
import sliver_check as SL  # noqa: E402

PAD = 1.0       # mm round each listed box
EXPECTED = {
    "invariants": {"option-c-backbone": "Darren's decision of 2026-12-08 puts the rear joint at X -140; this design moves it to -155"},
    "overhangs": [
        dict(part="main_body", box=[[-155, -57, -24], [44, -50, 24]], area=51.0,
             why="b1's accepted underside behind the grip (42.8 cm2), 15 mm longer"),
        dict(part="rear_stock", box=[[-370, -172, -11], [-331, -117, 11]], area=14.0,
             why="b1's accepted fork arm where it meets the hook (11.4 cm2), 23 mm further back and 2.3 cm2 larger with the thicker root")],
    "slivers": [
        dict(part="rear_stock", box=[[-178, -42, 20], [-166, -30, 22]], area=15.0, why="b1's accepted thin rim round the R1 cap, 15 mm further back"),
        dict(part="rear_stock", box=[[-178, -42, -22], [-166, -30, -20]], area=15.0, why="the same on the other side")],
}


def expected(kind, part, box, area):
    for e in EXPECTED[kind]:
        lo, hi = e["box"]
        if e["part"] == part and area <= e["area"] and all(lo[i] - PAD <= box[0][i] and box[1][i] <= hi[i] + PAD for i in range(3)):
            return e["why"]
    return None


def judge(build):
    """[(gate, what, detail, status)] for everything the live gates don't accept."""
    rows = []
    inv = INV.run_all(build)
    for r in inv:
        if not r.ok:
            rows.append(("invariants", r.id, r.detail, EXPECTED["invariants"].get(r.id)))
    ov = OV.check(build, json.loads(OV.BASELINE.read_text()))
    for part, v in ov.items():
        for r in v["regions"]:
            if not r["ok"]:
                rows.append(("overhangs", part, f"{r['area_cm2']} cm2 at {r['box']}", expected("overhangs", part, r["box"], r["area_cm2"])))
    _, sl = SL.check(build, json.loads(SL.BASELINE.read_text()))
    for r in sl:
        if not r["ok"]:
            rows.append(("slivers", r["part"], f"{r['area_mm2']} mm2 at {r['box']}", expected("slivers", r["part"], r["box"], r["area_mm2"])))
    _, cl, _ = CC.check(build)
    for c, x, y, v, b, s in cl:
        if s.startswith("**"):
            rows.append(("clashes", f"{x} / {y}", f"{v:.1f} mm3 {b}", None))
    n = {"invariants": len(inv), "overhangs": sum(len(v["regions"]) for v in ov.values()), "slivers": len(sl), "clashes": len(cl)}
    return n, rows


def main():
    build = HERE / "out" / sys.argv[1]
    n, rows = judge(build)
    bad = [r for r in rows if r[3] is None]
    L = [f"# Geometry gates on the test design {build.name}", "", f"**{len(bad)} unexplained, {len(rows) - len(bad)} that need Darren's OK.** "
         "Live gates and baselines, unchanged (`gates.py`). Checked: " + ", ".join(f"{v} {k}" for k, v in n.items()) + ".", "",
         "| Gate | Where | Found | Status |", "|---|---|---|---|"]
    L += [f"| {g} | {w} | {d} | {'needs OK: ' + s if s else '**FAIL**'} |" for g, w, d, s in rows]
    (build / "gates.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
