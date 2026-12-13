"""Tests for fea_check.py: the material maths always; the Gmsh + CalculiX chain on a cantilever when ccx is installed."""

import shutil
from pathlib import Path

import numpy as np
import pytest

import fea_check as F

MAT = dict(E_xy=2000, E_z=1000, nu=0.3, S_xy=30, S_z=20, T_z=10, density=1.2)


def test_tet10_order_swaps_last_two_mid_nodes():
    assert F.GMSH_TO_CCX_TET10 == [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]


def test_orientation_axes_are_right_handed_about_the_layer_normal():
    for n in ([0, 0, 1.0], [1.0, 0, 0], [0, -1.0, 0], np.array([1, 1, 1.0]) / 3 ** 0.5):
        a, b = F.orientation_axes(np.array(n))
        assert np.allclose(np.cross(a, b), n)


def test_utilisation_picks_the_weakest_direction():
    n = np.array([0, 0, 1.0])
    # 10 MPa tension in-plane: von Mises 10 / 30
    assert F.utilisation(np.array([[10, 0, 0, 0, 0, 0.0]]), n, MAT)[0] == pytest.approx(10 / 30)
    # 10 MPa tension across layers: 10 / 20 beats von Mises 10 / 30
    assert F.utilisation(np.array([[0, 0, 10, 0, 0, 0.0]]), n, MAT)[0] == pytest.approx(0.5)
    # 5 MPa shear on the layer plane: 5 / 10 beats von Mises 8.66 / 30
    assert F.utilisation(np.array([[0, 0, 0, 0, 5, 0.0]]), n, MAT)[0] == pytest.approx(0.5)
    # compression across layers does not count as layer failure
    assert F.utilisation(np.array([[0, 0, -10, 0, 0, 0.0]]), n, MAT)[0] == pytest.approx(10 / 30)


def test_cases_and_locks_evaluate_on_the_committed_build():
    build = Path(__file__).parent / "out" / "b1"
    if not (build / "params.json").exists():
        pytest.skip("no out/b1 build")
    cfg = F.load_config()
    P = F.Params(build)
    for name, cs in cfg["cases"].items():
        assert (build / f"{cs['part']}.step").exists(), name
        P.box(cs["load"]["box"])
        assert len([P.ev(v) for v in cs["load"]["force"]]) == 3
        for b in cs["support"].get("boxes", []):
            P.box(b)
    for part, boxes in cfg["locked"].items():
        for b in boxes:
            P.box(b)
    for lv in cfg["levers"]:
        missing = [p for p in lv["params"] if p not in P.values]
        assert not missing, f"lever {lv['what']}: unknown params {missing}"


@pytest.mark.skipif(not F.find_ccx(), reason="CalculiX not installed")
def test_cantilever_matches_beam_theory_and_softer_layers(tmp_path):
    pytest.importorskip("gmsh")
    from build123d import Box, Pos, export_step
    L, b, h, P_ = 100.0, 10.0, 10.0, 100.0
    export_step(Pos(L / 2, 0, 0) * Box(L, b, h), str(tmp_path / "beam.step"))
    nodes, tets, tris, quality = F.mesh_part(tmp_path / "beam.step", 2.5, 0.5)
    assert quality.min() > 0
    surf = np.unique(tris)
    sp = nodes[surf]
    fixed = surf[sp[:, 0] < 1e-6]
    loaded = F.load_weights(nodes, tris[np.all(nodes[tris][:, :, 0] > L - 1e-6, axis=1)])
    assert sum(loaded.values()) == pytest.approx(1.0)
    iso = dict(MAT, E_z=2000)
    F.write_inp(tmp_path / "a.inp", nodes, tets, fixed, loaded, [0, -P_, 0], iso, np.array([0, 0, 1.0]))
    F.run_ccx(tmp_path / "a.inp")
    U, _ = F.read_frd(tmp_path / "a.frd", len(nodes))
    theory = P_ * L ** 3 / (3 * 2000 * b * h ** 3 / 12)
    assert -U[:, 1].min() == pytest.approx(theory, rel=0.03)
    # layers across the beam axis, half as stiff: about twice the deflection
    F.write_inp(tmp_path / "b.inp", nodes, tets, fixed, loaded, [0, -P_, 0], dict(MAT, E_z=1000), np.array([1.0, 0, 0]))
    F.run_ccx(tmp_path / "b.inp")
    U2, _ = F.read_frd(tmp_path / "b.frd", len(nodes))
    assert U2[:, 1].min() / U[:, 1].min() == pytest.approx(2.0, rel=0.05)


def test_move_suggestions_pair_hottest_spot_with_biggest_idle_region():
    lv = lambda w: {"what": w, "params": [w + "_p"]}
    hot = [{"cm3": 3.0, "centre": [0, 0, 0], "lever": lv("hook"), "util_max": 0.4},
           {"cm3": 1.0, "centre": [1, 0, 0], "lever": lv("arm"), "util_max": 0.2}]
    idle = [{"cm3": 5.0, "centre": [9, 0, 0], "lever": lv("width")},
            {"cm3": 40.0, "centre": [8, 0, 0], "lever": lv("windows")}]
    m = F.move_suggestions(hot, idle, 2.5)
    assert [x["thicken"]["what"] for x in m] == ["hook", "arm"]
    assert [x["trim"]["what"] for x in m] == ["windows", "width"]
    assert m[0]["cm3"] == 3.0 and m[1]["cm3"] == 2.0          # at least 2 cm3, at most half the idle region
    # never from the same lever, never a locked one
    same = F.move_suggestions([hot[0]], [{"cm3": 9.0, "centre": [0, 0, 0], "lever": lv("hook")}], 2.5)
    assert same == []
    locked = dict(hot[0], lever=dict(lv("bed"), locked=True))
    assert F.move_suggestions([locked], idle, 2.5) == []


def test_view_layers_split_the_surface_into_bands(tmp_path):
    import trimesh
    nodes = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0.5, 0, 0], [0.5, 0.5, 0], [0, 0.5, 0],
                      [1, 0.5, 0], [0.5, 1, 0]], float)
    tris = np.array([[0, 1, 2, 4, 5, 6], [1, 3, 2, 7, 8, 5]])
    u = np.array([0.0, 0.01, 0.02, 2.0, 0, 0, 0, 0, 0])          # node 3 far above the peak
    F.write_view_layers(tmp_path, "part", nodes, tris, u, peak=1.0)
    names = sorted(p.name for p in tmp_path.glob("part__*.stl"))
    assert names == ["part__high.stl", "part__idle.stl"]         # second face averages 0.68 of the peak
    assert len(trimesh.load(tmp_path / "part__idle.stl").faces) == 1
