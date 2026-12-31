"""Weight and balance of a rear bar test design against b1 (issue #129), from the live weight_estimate.py. That file counts
every 20 x 20 bar at the slotted bar's catalogue weight and all 14 T-nuts, so the solid bar is put right here.

    python3 trials/rear_bar/weight.py rb1
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path[:0] = [str(LIVE), str(HERE)]

import trimesh  # noqa: E402

import weight_estimate as W  # noqa: E402

REAR_TNUTS = 7          # PARTS.md: four in the rear stock, two in the main body, one for the grip guard


def swap(total_g, cg_x, out, into):
    """Mass and balance point after taking out and putting in lists of (g, x)."""
    m = total_g + sum(g for g, _ in into) - sum(g for g, _ in out)
    return m, (total_g * cg_x + sum(g * x for g, x in into) - sum(g * x for g, x in out)) / m


def rear_bar(build):
    """(length, centre x, volume mm3) of the rear 20 x 20 bar in a build's hardware."""
    for f in sorted((Path(build) / "hardware").glob("hardware_beams_*.stl")):
        m = trimesh.load(f)
        if m.extents[0] > 100 and m.bounds[1][0] < 0:
            return float(m.extents[0]), float(m.centroid[0]), float(m.volume)
    raise SystemExit(f"no rear bar in {build}")


def weigh(build, solid):
    e = W.estimate(Path(build))
    L, x, vol = rear_bar(build)
    out = {}
    for k, p in e["profiles"].items():
        g, cg = p["rifle_ready_g"], p["rifle_cg"][0]
        if solid:
            nuts = next(r for r in e["hardware"] if "T-nuts" in r["item"])
            g, cg = swap(g, cg, [(W.VSLOT_G_PER_M * L / 1000, x), (REAR_TNUTS * W.TNUT_G, nuts["x"])],
                         [(vol * W.DENSITY["aluminium"][0] / 1000, x)])
        out[k] = {"rifle_g": round(g), "balance_x": round(cg, 1), "printed": {r["part"]: r["g"] for r in p["printed"]},
                  "bar_g": round(vol * 2.7 / 1000 if solid else W.VSLOT_G_PER_M * L / 1000)}
    return out


def main():
    name = sys.argv[1]
    a, b = weigh(LIVE / "out" / "b1", False), weigh(HERE / "out" / name, True)
    for k in a:
        d = {n: round(b[k]["printed"][n] - a[k]["printed"][n], 1) for n in a[k]["printed"] if abs(b[k]["printed"][n] - a[k]["printed"][n]) > 0.5}
        print(f"{k}: rifle {a[k]['rifle_g']} -> {b[k]['rifle_g']} g ({b[k]['rifle_g'] - a[k]['rifle_g']:+d}), balance X "
              f"{a[k]['balance_x']} -> {b[k]['balance_x']}, rear bar {a[k]['bar_g']} -> {b[k]['bar_g']} g, printed {d}")


if __name__ == "__main__":
    main()
