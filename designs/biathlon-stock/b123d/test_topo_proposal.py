"""Tests for topo_proposal.py: config, print-setting materials, result shaping (no CalculiX or beso needed)."""

import numpy as np
import pytest

import topo_proposal as T

MAT = dict(E_xy=4200, E_z=2400, nu=0.35, S_xy=70, S_z=35, T_z=22, density=1.06)


def test_config_has_print_sets_for_every_optimised_part():
    cfg, st, topo = T.config()
    for s in topo["print"]["sets"].values():
        assert set(topo["parts"]) <= set(s)
    assert topo["skin_locked"] is False                      # Darren card 2026-12-13: windows allowed
    for name, cs in topo["cases"].items():
        assert cs["part"] in topo["parts"], name


def test_infill_core_is_weaker_and_lighter():
    core = T.infill_material(MAT, {"infill": 0.4}, {"E_exp": 2.0, "S_exp": 1.5})
    assert core["E_xy"] == pytest.approx(4200 * 0.16)
    assert core["S_z"] == pytest.approx(35 * 0.4 ** 1.5)
    assert core["density"] == pytest.approx(1.06 * 0.4)


def _bar(nx=6):
    """A 1 x 1 x nx bar of unit cubes, each cut into 5 tets (corner nodes only, padded to 10 columns)."""
    nodes = np.array([[x, y, z] for x in range(nx + 1) for y in (0, 1) for z in (0, 1)], float)
    idx = lambda x, y, z: x * 4 + y * 2 + z  # noqa: E731
    tets = []
    for x in range(nx):
        c = [idx(x + i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        for t in ((0, 1, 2, 4), (1, 3, 2, 7), (1, 4, 5, 7), (2, 4, 7, 6), (1, 2, 4, 7)):
            tets.append([c[i] for i in t])
    tets = np.array(tets)
    return nodes, np.hstack([tets, tets[:, :4], tets[:, :2]])


def test_keep_connected_drops_floating_islands():
    nodes, tets = _bar()
    keep = np.ones(len(tets), bool)
    keep[10:15] = False                                       # cut the bar at cube 2
    anchors = np.array([0, 1, 2, 3])                          # held at x = 0
    out = T.keep_connected(tets, keep, anchors)
    assert out[:10].all() and not out[10:].any()


def test_boundary_mesh_of_a_cube_is_closed():
    nodes, tets = _bar(1)                                     # one cube: the 5-tet split's faces all match
    m = T.boundary_mesh(nodes, tets, np.ones(len(tets), bool), smooth=0)
    assert m.is_watertight and len(m.faces) == 12
    assert abs(m.volume) == pytest.approx(1.0)


def test_panel_keeps_a_centred_web_where_a_window_opened():
    rng = np.random.default_rng(1)
    cent = np.column_stack([rng.uniform(0, 40, 4000), rng.uniform(0, 40, 4000), rng.uniform(-10, 10, 4000)])
    design = np.ones(len(cent), bool)
    keep = np.zeros(len(cent), bool)                           # everything removed: a through window
    out = T.panel_keep(cent, design, keep, 0.5)
    assert np.all(np.abs(cent[out, 2]) <= 5.5)                # web about half the 20 mm thickness
    assert out.mean() == pytest.approx(0.5, abs=0.08)


def test_read_dat_stress_reorders_shear(tmp_path):
    p = tmp_path / "x.dat"
    p.write_text(" stresses (elem, integ.pnt.,sxx,syy,szz,sxy,sxz,syz) for set EALL and time  0.1E+01\n\n"
                 "         1   1  1.0E+00  2.0E+00  3.0E+00  4.0E+00  5.0E+00  6.0E+00\n"
                 "         1   2  3.0E+00  2.0E+00  3.0E+00  4.0E+00  5.0E+00  6.0E+00\n")
    S = T.read_dat_stress(p, 1)
    assert S[0].tolist() == [2.0, 2.0, 3.0, 4.0, 6.0, 5.0]   # (sxx, syy, szz, sxy, syz, szx)
