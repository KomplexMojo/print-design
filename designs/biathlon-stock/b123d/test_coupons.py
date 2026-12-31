"""Beam-fit coupons (#106): 40 mm of each beam socket and channel end, cut from the b1 parts, printed as they are."""

import json
from pathlib import Path

import numpy as np
import pytest
import trimesh

import overhang_check
import print_export as PE
import sliver_check

B1 = Path(__file__).parent / "out" / "b1"
P = {k: v["value_mm"] for k, v in json.loads((B1 / "params.json").read_text())["params"].items()}
# coupon: parent part, beam mesh, the closed end of its socket or channel (design X)
COUPONS = {
    "coupon_main_front": ("main_body", "hardware_beams_01", P["oc_fb_x0"] - P["oc_end_gap"]),
    "coupon_main_rear": ("main_body", "hardware_beams_02", P["oc_rb_x1"] + P["oc_end_gap"]),
    "coupon_fore_end": ("forestock", "hardware_beams_01", P["oc_fb_x1"] + P["oc_end_gap"]),
    "coupon_rear_end": ("rear_stock", "hardware_beams_02", P["oc_rb_x0"] - P["oc_end_gap"]),
}


def mesh(name):
    return trimesh.load(B1 / "fit" / f"{name}.stl")


@pytest.mark.parametrize("name", COUPONS)
def test_40mm_of_the_parent_across_the_closed_end(name):
    parent, _, end = COUPONS[name]
    m = mesh(name)
    x0, x1 = m.bounds[:, 0]
    assert x1 - x0 == pytest.approx(40.0, abs=0.01)
    assert x0 + 5 <= end <= x1 - 5                       # the end wall and most of the slot are in it
    assert PE.PARENT[name] == parent
    assert np.allclose(PE.orientation(name, m)[0], PE.orientation(parent, m)[0])     # prints the same way up
    whole = trimesh.load(B1 / f"{parent}.stl")
    common = trimesh.boolean.intersection([m, whole], engine="manifold")
    assert common.volume == pytest.approx(m.volume, rel=1e-3)                        # cut from it, nothing added


@pytest.mark.parametrize("name", COUPONS)
def test_the_beam_fits_the_slot(name):
    _, beam, _ = COUPONS[name]
    hit = trimesh.boolean.intersection([mesh(name), trimesh.load(B1 / "hardware" / f"{beam}.stl")], engine="manifold")
    assert abs(hit.volume) < 1.0
    box = trimesh.load(B1 / "hardware" / f"{beam}.stl").bounding_box.to_mesh()     # and the slot really is round the beam
    near = trimesh.boolean.intersection([mesh(name), box], engine="manifold")
    if beam == "hardware_beams_02" and P.get("oc_rb_tap_d"):                       # r69's solid rear bar: no slots, no ribs,
        assert abs(near.volume) < 1.0                                              # so its whole 20 x 20 section is clear
        for axis in (1, 2):                                                        # and a wall on both sides of it, close by
            for sign in (1, -1):
                off = np.zeros(3)
                off[axis] = sign * (P["oc_fit"] + P["oc_roof_gap"] + 0.1)
                moved = box.copy()
                moved.apply_translation(off)
                wall = trimesh.boolean.intersection([mesh(name), moved], engine="manifold")
                assert wall.volume > 10.0, (axis, sign)
    else:
        assert near.volume > 50.0                                                  # the ribs that reach into the V-slots


def test_overhang_and_sliver_gates_cover_the_coupons():
    res = overhang_check.check(B1, json.loads(overhang_check.BASELINE.read_text()))
    ok, rows = sliver_check.check(B1, json.loads(sliver_check.BASELINE.read_text()))
    for name in COUPONS:
        assert name in res, name
        assert not [r for r in res[name]["regions"] if not r["ok"]], name
        assert name in sliver_check.PARTS
    assert not [r for r in rows if r["part"] in COUPONS and not r["ok"]]
