"""Weight and balance estimate (weight_estimate.py) on the committed design build out/b1."""

from pathlib import Path

import pytest
import trimesh

import weight_estimate as W

B1 = Path(__file__).resolve().parent / "out" / "b1"
pytestmark = pytest.mark.skipif(not (B1 / "main_body.stl").exists(), reason="no out/b1 build")


@pytest.fixture(scope="module")
def res():
    return W.estimate(B1)


def test_zone_volumes_add_up():
    m = trimesh.load(B1 / "rear_stock.stl", force="mesh")
    a = W._zone(m, -1e4, -240.0)[0]
    b = W._zone(m, -240.0, 1e4)[0]
    assert a > 0 and b > 0
    assert a + b == pytest.approx(m.volume, rel=1e-6)


def test_hardware(res):
    items = {r["item"]: r for r in res["hardware"]}
    beams = [r for r in res["hardware"] if r["item"].startswith("20x20")]
    assert len(beams) == 2 and sum(r["g"] for r in beams) == pytest.approx(W.VSLOT_G_PER_M * 0.498, abs=2)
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
