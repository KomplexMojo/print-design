"""Results of the recommended rear bar test design against b1, as tables (issue #129), from the runs of check.py.

    python3 trials/rear_bar/results.py rb1       # -> out/rb1/results.md

Fails if a solve is off by more energy than the live limit, or if a result doesn't belong to the geometry on disk.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path[:0] = [str(LIVE), str(HERE)]

import check as C  # noqa: E402
import fea_check as F  # noqa: E402

SCATTER = 0.10          # two meshes of one part differ by about this much (PR 128)
SAME = ("forestock", "hand_stop", "grip_guard", "standing_block")      # this design leaves their geometry as it is


def load(folder, geometry=None):
    """{case: result}, joints, with the energy and geometry checks."""
    f = Path(folder) / "results.json"
    if not f.exists():
        return {}, {}
    r = json.loads(f.read_text())
    tol = F.load_config()["settings"]["energy_tol"]
    off = {k: c["energy_error"] for k, c in r["cases"].items() if c["energy_error"] > tol}
    if off:
        raise SystemExit(f"{f}: energy off by more than {tol}: {off}")
    if geometry is not None and F.stale(r, geometry):
        raise SystemExit(f"{f}: {F.stale(r, geometry)}")
    return r["cases"], r["joints"]


def hand(name):
    out, g = HERE / "out" / name, F.geometry_stamp(HERE / "out" / name)
    a, j = load(out / "fea", g)
    b, _ = load(out / "fea-front", g)
    return {**a, **b}, j


def with_scatter(sf):
    return round(sf * (1 - SCATTER), 2)


def main():
    name = sys.argv[1]
    out = HERE / "out" / name
    b1 = json.loads((LIVE / "out" / "b1" / "fea" / "results.json").read_text())
    ref, _ = load(HERE / "out" / "b1-ref" / "fea")
    left, joints = hand(name)
    right, jr = hand(name + "-rh")
    cfg = F.load_config()
    L = [f"# Results: test design {name}", "", "Estimates for a qualified person to review, not a rating. Not for live ammunition. "
         "Loads, limits, materials and method are those of `fea_cases.yaml`; every solve meets its 0.1 % energy limit.", "",
         "## Printed parts", "", f"\"Less scatter\" takes {SCATTER:.0%} off the lower hand: two meshes of a part can differ by that much.", "",
         "| Case | Part | Plastic | b1 | Left hand | Right hand | Less scatter | Weakest at (left) |", "|---|---|---|---|---|---|---|---|"]
    missing = []
    for k, cs in cfg["cases"].items():
        old = ref.get(k, b1["cases"][k])
        if cs["part"] in SAME:
            continue
        if k not in left or k not in right:
            missing.append(k)
            continue
        a, b = left[k]["safety_factor"], right[k]["safety_factor"]
        L.append(f"| {k} | {cs['part']} | {left[k]['material']} | {old['safety_factor']} | {a} | {b} | {with_scatter(min(a, b))} | {left[k]['worst_at']} |")
    L += ["", f"Not run: {', '.join(missing) or 'nothing'}. The cases on {', '.join(SAME)} are b1's: their geometry doesn't change.", "",
          "## Rear bar", "", "Yield 240 MPa (6061-T6 or 6082-T6 minimum, rounded down). Worst of the three assumed wall stiffnesses.", "",
          "| Load | Moment (N·m) | Bar stress (MPa) | Bar SF | b1 at 65 (T4) / 110 (T5) / 170 (T6) MPa | Pressure SF, b1 | Pressure SF | Movement b1 (mm) | Movement (mm) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, s in joints["systems"].items():
        o = b1["joints"]["systems"][k]
        L.append(f"| {k} | {s['moment_Nm']} | {s['beam_MPa']} | {min(s['beam_sf'], jr['systems'][k]['beam_sf'])} | "
                 f"{65 / o['beam_MPa']:.2f} / {110 / o['beam_MPa']:.2f} / {170 / o['beam_MPa']:.2f} | {o['bearing_sf']} | {s['bearing_sf']} | {o['move_mm']} | {s['move_mm']} |")
    t, g = joints["tnut"], joints["slip"]["rear_main_body"]
    sc = cfg["joints"]["screw"]
    P = F.Params(out)
    wall = P.ev("oc_w / 2 - oc_tip + oc_hs_len") - P.ev("oc_w / 2 + oc_sock_fit")
    two, one = (C.screw_stop(g["pull_N"], n, sc["d"], wall, 0.1, cfg["materials"]["PAHT-CF"]["S_xy"], sc["Rp02"]) for n in (2, 1))
    L += ["", "## Screws", "", f"Main body on the rear bar, {g['pull_N']} N straight back. Friction alone still gives only {g['sf_first_slip']} "
          f"(one face, no nuts). Then the part moves by the hole play, up to about {sc['hole_d'] - sc['d']:g} mm, and the two side screws, now threaded into the bar, stop it: "
          f"SF {min(two['sf_bearing'], two['sf_bending']):.1f} on both screws, {min(one['sf_bearing'], one['sf_bending']):.1f} if one takes it all "
          f"(screw bending {two['bending_MPa']:.0f} MPa, print bearing {two['bearing_MPa']:.1f} MPa).", "",
          f"Thread in the bar: {t['counted_mm']} mm counted, holds {t['capacity_N']['bar_thread']} N. One screw's weakest link is its shank, {t['weakest_N']} N. "
          f"Torque limit from the plastic under the head: {t['max_torque_Nm']} N·m, as before.", ""]
    L += ["## The socket result against its assumptions", "", "`rear_socket_hook_down`, left hand.", "", "| Change | SF | Weakest at |", "|---|---|---|"]
    for tag, what in (("", "as reported"), ("-soft", "wall stiffness 0.2"), ("-stiff", "wall stiffness 1.5"), ("-fine", "0.9 mm mesh at the mouth"), ("-coarse", "2.5 mm mesh at the mouth"),
                      ("-bed", "2 mm mesh at the action bed's edge, the weakest spot"), ("-stiffine", "wall stiffness 1.5 and a 0.9 mm mesh at the mouth")):
        c, _ = load(out / f"fea{tag}", F.geometry_stamp(out))
        if "rear_socket_hook_down" in c:
            c = c["rear_socket_hook_down"]
            L.append(f"| {what} | {c['safety_factor']} | {c['worst_at']} |")
    text = "\n".join(L) + "\n"
    (out / "results.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
