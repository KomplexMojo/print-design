"""Weight and balance estimate (weight_estimate.py) on the committed design build out/b1."""

from pathlib import Path

import numpy as np
import pytest
import trimesh

import strength_zones as Z
import weight_estimate as W

B1 = Path(__file__).resolve().parent / "out" / "b1"
pytestmark = pytest.mark.skipif(not (B1 / "main_body.stl").exists(), reason="no out/b1 build")


@pytest.fixture(scope="module")
def res():
    return W.estimate(B1)


def test_zones_split_the_part_without_overlap():
    """The zones' own solids and the rest add up to the part; overlapping zones aren't counted twice."""
    m = trimesh.load(B1 / "main_body.stl", force="mesh")
    zs = Z.zones("main_body", Z.values(B1))
    parts = Z.pieces(m, zs)
    rest = trimesh.boolean.difference([m] + [z.mesh for z in zs], engine="manifold")
    assert len(parts) == len(zs)
    assert sum(s.volume for _, s, _ in parts) + rest.volume == pytest.approx(m.volume, rel=1e-5)
    skin = sum(s.area_faces[k].sum() for _, s, k in parts)
    cut = trimesh.boolean.union([z.mesh for z in zs], engine="manifold")
    assert skin + rest.area_faces[~_on(rest, cut)].sum() == pytest.approx(m.area, rel=1e-3)


def _on(s, tool):
    """Faces of s that lie on the surface of tool."""
    return abs(trimesh.proximity.signed_distance(tool, s.triangles_center)) < 1e-3


def test_a_zone_adds_its_core_only():
    """A 40 mm cube with a full-height zone over one half: only that half's core goes from 20 % to 100 %."""
    m = trimesh.creation.box((40.0, 40.0, 40.0))
    zone = Z.Zone("half", 1.0, "zig-zag", trimesh.creation.box(bounds=[[-50, -50, -50], [0, 50, 50]]))
    up = np.array([0.0, 0.0, 1.0])
    a, b = (W.printed_part(m, "main_body", up, "proto_pla", z) for z in ([], [zone]))
    wall, flat = 4 * 0.42, 4 * 0.24
    shell = 20 * 40 * (2 * wall + 2 * flat) + 40 * 40 * wall        # two sides, top, bottom and the end
    assert b["g"] - a["g"] == pytest.approx(0.8 * 1.24e-3 * (20 * 40 * 40 - shell), abs=0.11)
    assert b["x"] < 0 == a["x"]


def test_hardware(res):
    items = {r["item"]: r for r in res["hardware"]}
    beams = [r for r in res["hardware"] if r["item"].startswith("20x20")]
    assert len(beams) == 2
    slotted, solid = (next(r for r in beams if w in r["item"]) for w in ("V-slot", "solid"))     # r69: slotted front, solid rear
    assert slotted["g"] == pytest.approx(W.VSLOT_G_PER_M * 0.330, abs=1)
    assert solid["g"] == pytest.approx(168 * 400 * 2.70e-3, rel=0.03) and solid["g"] < 168 * 400 * 2.70e-3
    assert items["Slide-in T-nuts M5 (not modelled)"]["count"] == 7
    assert items["Bedding pillars (aluminium tube)"]["count"] == 2
    assert 250 < res["hardware_g"] < 500


def test_profiles(res):
    P = res["profiles"]
    assert set(P) == {"proto_pla", "proto_petg", "final"}
    for p in P.values():
        assert sum(r["g"] for r in p["printed"]) == pytest.approx(p["printed_g"], abs=1)
        assert p["stock_g"] == pytest.approx(p["printed_g"] + res["hardware_g"], abs=1)
        assert p["rifle_no_mags_g"] == pytest.approx(p["stock_g"] + 1880 + 160 + 80, abs=1)
        assert p["ibu_ok"] == (p["rifle_no_mags_g"] >= 3500)
        assert 80 < p["rifle_cg"][0] < 200            # balance near the factory X 140, ahead of the block
    assert 1000 < P["proto_pla"]["printed_g"] < P["final"]["printed_g"] < 2500


def test_summary_is_json_ready(res):
    import json
    s = W.summary(res)
    json.dumps(s)
    assert s["ran"] and s["estimate"] and "final" in s["profiles"]
