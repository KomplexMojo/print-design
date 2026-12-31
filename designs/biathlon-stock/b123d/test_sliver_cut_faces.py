"""Thin edges at the cut face of the harness and bungee test prints pass (Darren 2026-12-31, #108); nowhere else."""
import json

import pytest
import trimesh

import kernel as K
import sliver_check as SC

X0, X1 = -290.0, -240.0
ROWS = {"tp_bungee_x0": X0, "tp_bungee_x1": X1, "tp_harness_x0": X0, "tp_harness_x1": X1}


def _build(tmp_path, name, wall_at, params=True):
    """A block from X0 to X1 with a slot that leaves a 0.4 mm wall whose near face is at wall_at."""
    def box(a, b, h):
        return trimesh.creation.box(bounds=[[a, -h, -h], [b, h, h + (0 if h == 10 else 20)]])
    m = trimesh.boolean.difference([box(X0, X1, 10), box(wall_at + 0.4, wall_at + 5, 6)], engine="manifold")
    if wall_at > X0:
        m = trimesh.boolean.difference([m, box(wall_at - 5, wall_at, 6)], engine="manifold")
    m = K.refine_long_edges(m, 3)
    d = tmp_path / "fit" if name.startswith(("test_", "coupon_")) else tmp_path
    d.mkdir(exist_ok=True)
    m.export(d / f"{name}.stl")
    if params:
        (tmp_path / "params.json").write_text(json.dumps({"params": {k: {"value_mm": v} for k, v in ROWS.items()}}))
    return tmp_path


@pytest.mark.parametrize("name", ["test_harness", "test_bungee"])
def test_thin_edge_at_the_cut_of_a_test_print_passes(tmp_path, name):
    ok, rows = SC.check(_build(tmp_path, name, X0), {})
    assert rows and ok and all("cut face" in r["why"] for r in rows)


@pytest.mark.parametrize("name", ["forestock", "rear_stock", "main_body", "coupon_rear_end"])
def test_same_thin_edge_on_a_real_part_or_coupon_fails(tmp_path, name):
    ok, rows = SC.check(_build(tmp_path, name, X0), {})
    assert rows and not ok and all(not r["ok"] for r in rows)


def test_thin_wall_away_from_the_cut_fails_on_a_test_print(tmp_path):
    ok, rows = SC.check(_build(tmp_path, "test_bungee", X0 + 20), {})
    assert rows and not ok


def test_thin_wall_running_in_from_the_cut_fails(tmp_path):
    """A thin wall that only starts at the cut and runs into the piece is not a cut edge."""
    fin = trimesh.creation.box(bounds=[[X0, 0, 10], [X0 + 8, 0.4, 20]])
    body = trimesh.creation.box(bounds=[[X0, -10, -10], [X1, 10, 10.5]])
    m = K.refine_long_edges(trimesh.boolean.union([body, fin], engine="manifold"), 3)
    _build(tmp_path, "test_bungee", X0)
    m.export(tmp_path / "fit" / "test_bungee.stl")
    ok, rows = SC.check(tmp_path, {})
    assert rows and not ok


def test_unknown_cut_planes_fail(tmp_path):
    ok, rows = SC.check(_build(tmp_path, "test_bungee", X0, params=False), {})
    assert rows and not ok
