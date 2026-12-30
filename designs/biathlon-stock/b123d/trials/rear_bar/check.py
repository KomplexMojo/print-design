"""Strength check of a test design (issue #129): the live fea_check.py and joint_checks.py with their own loads, limits,
materials and method. Only the facts about the rear bar change: its section, its alloy, and threads instead of T-nuts.

    python3 trials/rear_bar/check.py rb1                                   # every case in fea_cases.yaml on rb1
    python3 trials/rear_bar/check.py rb1 --case rear_socket_hook_down      # one case; keeps the others
    python3 trials/rear_bar/check.py rb1 --case rear_socket_hook_down --wall 1.5 --mesh 0.9 --tag stiff    # what-if
    python3 trials/rear_bar/check.py b1 --case rear_socket_hook_down       # the live stock, for comparison

Writes out/<name>/fea/ and fea-front/ (the front bar's joints; what-ifs: fea-<tag>/). The live stock's own report is never touched.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path[:0] = [str(LIVE), str(HERE)]

import fea_check as F  # noqa: E402
import joint_checks as J  # noqa: E402

# 6061-T6 / 6082-T6 solid bar. Yield: the lower of 6061-T6 241 MPa (35 ksi, Aluminum Association table 11.1) and 6082-T6
# 250 MPa (EN 755-2, bar up to 20 mm), rounded down. WEB: both read in search results, the pages themselves are blocked here
SOLID_RP02, SOLID_RM = 240, 260
BEVEL_GAP = 0.3             # the bar's bevel is this much larger than the corner fill in the print


def solid_section(w, c):
    """Area, second moment and section modulus of a w x w bar with its four corners bevelled by c (exact)."""
    # each corner: a triangle c x c / 2 with its centroid c / 3 from both faces
    A = w * w - 2 * c * c
    I = w ** 4 / 12 - 4 * (c ** 4 / 36 + c * c / 2 * (w / 2 - c / 3) ** 2)
    return A, I, I / (w / 2)


def tapped(cfg, mat):
    """joint_checks.tnut for a screw straight into the bar's own thread: no nut, no slot lips."""
    t, sc = cfg["joints"]["tnut"], cfg["joints"]["screw"]
    counted = max(0.0, t["tip"] - t["lead_loss"])
    nut_a, scr_a = J.thread_shear_areas(sc["d"], sc["pitch"], counted)
    cap = {"bar_thread": nut_a * 0.6 * cfg["joints"]["beam"]["Rm"], "screw_thread": scr_a * 0.6 * sc["Rm"],
           "screw_shank": sc["area"] * sc["Rp02"] * sc["head_factor"]}
    ring = J.ring_area(sc["head_d"], sc["hole_d"])
    head, clamp = ring * mat["S_xy"], J.clamp_force(sc["torque"], sc["K"], sc["d"])
    return {"engagement_mm": round(t["tip"], 2), "counted_mm": round(counted, 2), "capacity_N": {k: round(v) for k, v in cap.items()},
            "weakest": min(cap, key=cap.get), "weakest_N": round(min(cap.values())), "head_on_print_N": round(head),
            "assumed_torque_Nm": sc["torque"], "clamp_N": round(clamp), "kept_clamp_N": round(clamp * sc["kept"]),
            "head_pressure_MPa": round(clamp / ring, 1), "sf_head_pressure": round(head / clamp, 2),
            "max_torque_Nm": round(head / cfg["settings"]["sf_min"] * sc["K"] * sc["d"] / 1000, 2)}


def screw_stop(pull, n, d, wall, hole_gap, S_bear, Rp02):
    """n screws threaded into the bar, standing in the print's holes: the part can only slide by crushing the print or
    bending the screws. Each screw is a cantilever from the bar's face, loaded evenly over the print's wall."""
    f = pull / n
    bearing = f / (d * wall)
    d1 = d - 1.0825 * 0.8
    bend = f * (hole_gap + wall / 2) / (math.pi * d1 ** 3 / 32)
    return {"bearing_MPa": bearing, "bending_MPa": bend, "sf_bearing": S_bear / bearing, "sf_bending": Rp02 / bend}


def side_of(cfg, end):
    """The yaml with only one bar's joints in it (`beam` holds one bar, and only the rear one changes): "front" keeps the
    live bar; "rear" also keeps every case that has no joint."""
    cfg = copy.deepcopy(cfg)
    j = cfg["joints"]
    j["systems"] = {k: v for k, v in j["systems"].items() if v["joint"] == end}
    j["slip_groups"] = {k: v for k, v in j["slip_groups"].items() if v["joint"] == end}
    j["fasteners"] = {k: v for k, v in j["fasteners"].items() if (k == "grip_screw") == (end == "rear")}
    j["drops"] = {k: v for k, v in j["drops"].items() if v.get("system", "") in j["systems"] or (end == "front" and "system" not in v)}
    j["proof"] = j["proof"] if end == "rear" else {}
    cfg["cases"] = {k: v for k, v in cfg["cases"].items() if v.get("joint", {}).get("name", "rear") == end}
    return cfg


def config(design, end="rear"):
    """The live yaml for one end's joints, with the rear bar's own numbers. design None: the live stock, as it is."""
    cfg = side_of(F.load_config(), end)
    if not design or not design["solid"] or end == "front":
        return cfg
    b, c = cfg["joints"]["beam"], design["corner_c"] + BEVEL_GAP if design["corner_c"] else 0.0
    A, I, W = solid_section(20.0, c)
    b.update(I=round(I), W=round(W), A=round(A), Rp02=SOLID_RP02, Rp02_T6=SOLID_RP02, Rm=SOLID_RM, mouth=0.0,
             bearing_w=round(20.0 - 2 * c, 2), Rp02_source="solid 6061-T6 or 6082-T6 bar, minimum, rounded down")
    return cfg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("--case", action="append")
    ap.add_argument("--wall", type=float, help="wall stiffness behind the bar (fea_cases.yaml joints.foundation.nominal)")
    ap.add_argument("--mesh", type=float, help="mesh size at the socket's mouth, mm")
    ap.add_argument("--bed", type=float, help="mesh size at the action bed's edge over the rear bolt, mm")
    ap.add_argument("--tag")
    a = ap.parse_args(argv)
    if (a.wall or a.mesh or a.bed) and not a.tag:
        ap.error("a what-if needs --tag, so it never replaces the design's own report")
    if a.name == "b1":
        build, design, out = LIVE / "out" / "b1", None, HERE / "out" / "b1-ref"
    else:
        build = HERE / "out" / a.name
        design, out = json.loads((build / "build_report.json").read_text())["trial"], build
    live_tnut = J.tnut
    for end in ("rear", "front"):
        cfg = config(design, end)
        names = [c for c in a.case if c in cfg["cases"]] if a.case else list(cfg["cases"])
        if not names:
            continue
        if a.wall:
            cfg["joints"]["foundation"]["nominal"] = a.wall
        if a.mesh:
            cfg["settings"]["refine"]["main_body"][0]["size"] = a.mesh
        if a.bed:
            cfg["settings"]["refine"]["main_body"] += [{"x": [-8, 17], "y": [-26, -8], "z": z, "size": a.bed} for z in ([-26, -12], [12, 26])]
        to = out / ("fea" + ("-front" if end == "front" else "") + (f"-{a.tag}" if a.tag else ""))
        to.mkdir(parents=True, exist_ok=True)
        (to / "cases.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
        J.tnut = tapped if design and design["solid"] and end == "rear" else live_tnut
        r = F.run(build, names, cfg_path=to / "cases.yaml", out=to)
        print({k: (v["safety_factor"], v["worst_at"], v["energy_error"]) for k, v in r["cases"].items()})


if __name__ == "__main__":
    main()
