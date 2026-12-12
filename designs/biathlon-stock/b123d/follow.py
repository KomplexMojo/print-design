"""Gate baselines that follow the athlete (range sweep, 2026-12-12).

The overhang and sliver baselines list accepted regions as boxes in the design frame of the reference build out/b1
(the oc8 athlete, left handed). An athlete's fitted parameters move whole features without changing them: the
butt moves with the length of pull, the comb and everything hung off it (spare rounds, bungee clamp) with the
cheek height, the hand stop and the harness bosses with their measured positions, and a right-handed stock is the
mirror image. A region in an athlete build is the SAME accepted region when it fits a baseline box moved by exactly
one of those displacements, with the same area allowance as before. Nothing else is accepted: a region that is new
in kind, or larger, still fails.

    moves(params, part) -> list of (mirror_z, dx, dy) the baseline boxes are tried at
    moved(box, mirror_z, dx, dy) -> the box after that move
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path

# Fitted values of the build the baselines were taken from (out/b1, the oc8 athlete). test_b123d checks them.
REF = {"lop": 355.0, "comb_top": -2.0, "handstop_position": 350.0, "harness_front_position": 400.0,
       "harness_rear_position": -250.0, "face_side": 1.0, "round_x0": -202.0}

# Which fitted displacements can move each part's features: X shifts and Y shifts, each from a fitted parameter.
# lop: the butt moves aft as the length of pull grows (X = -lop); comb_top: the comb and what hangs off it;
# round_x0: the spare-round row, which moves back behind a high comb's longer ramp.
DX = {"rear_stock": ("-lop", "harness_rear_position", "round_x0"), "bungee_clamp": ("-lop",),
      "forestock": ("handstop_position", "harness_front_position"), "hand_stop": ("handstop_position",)}
DY = {"rear_stock": ("comb_top",)}


def values(build: Path) -> dict | None:
    pj = Path(build) / "params.json"
    if not pj.exists():
        return None
    return {n: r["value_mm"] for n, r in json.loads(pj.read_text())["params"].items()}


def _delta(v: dict, key: str) -> float:
    sign, name = (-1, key[1:]) if key.startswith("-") else (1, key)
    return sign * (v[name] - REF[name]) if name in v else 0.0


def moves(v: dict | None, part: str) -> list[tuple[bool, float, float]]:
    """(mirror_z, dx, dy) to try, the identity first. Only real displacements (over 0.05 mm) are added."""
    if v is None:
        return [(False, 0.0, 0.0)]
    mirror = v.get("face_side", REF["face_side"]) != REF["face_side"]
    dxs = {0.0} | {round(_delta(v, k), 3) for k in DX.get(part, ())}
    dys = {0.0} | {round(_delta(v, k), 3) for k in DY.get(part, ())}
    out = [(mirror, dx, dy) for dx, dy in itertools.product(sorted(dxs, key=abs), sorted(dys, key=abs))]
    return [m for i, m in enumerate(out) if m not in out[:i]]


def moved(box, mirror_z: bool, dx: float, dy: float):
    (x0, y0, z0), (x1, y1, z1) = box
    if mirror_z:
        z0, z1 = -z1, -z0
    return [[x0 + dx, y0 + dy, z0], [x1 + dx, y1 + dy, z1]]


def note(why: str, mirror_z: bool, dx: float, dy: float) -> str:
    if not (mirror_z or dx or dy):
        return why
    bits = (["mirrored (other hand)"] if mirror_z else []) + ([f"X {dx:+g}"] if dx else []) + ([f"Y {dy:+g}"] if dy else [])
    return f"{why} [same region, moved with the fit: {', '.join(bits)}]"
