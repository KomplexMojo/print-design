"""Tests for fea_check.py: the material maths always; the Gmsh + CalculiX chain on a cantilever when ccx is installed."""

import shutil
from pathlib import Path

import numpy as np
import pytest

import fea_check as F

B1 = Path(__file__).resolve().parent / "out" / "b1"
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
        assert "load" in cs or "joint" in cs, name
        if "load" in cs:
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


# ---- issue #107: infill, varying pressure, floating parts, geometry version
def test_the_five_cases_from_pr_86_are_as_written():
    """Force and part of the five cases kept from commit 619c1df (issue #107's table)."""
    want = {"forend_hand_prone": ("forestock", [0, 250, 0]), "forend_side_knock": ("forestock", [0, 0, -150]),
            "shoulder_push": ("rear_stock", [300, 0, 0]), "cheek_press": ("rear_stock", [0, -80, "-40 * face_side"]),
            "grip_torque": ("main_body", [-150, -100, 60])}
    cases = F.load_config()["cases"]
    for name, (part, force) in want.items():
        assert (cases[name]["part"], cases[name]["load"]["force"]) == (part, force)


def test_every_case_says_why_and_quick_run_is_the_original_four():
    cfg = F.load_config()
    assert all(c.get("why") for c in cfg["cases"].values())
    assert set(F.pick_cases(cfg)) == {"harness_hang", "sling_prone", "butt_hook_proof", "recoil"}
    assert set(F.pick_cases(cfg, all_cases=True)) == set(cfg["cases"])
    with pytest.raises(SystemExit):
        F.pick_cases(cfg, ["no_such_case"])


def _one_triangle():
    c = np.array([[0, 0, 0], [6, 0, 0], [0, 3, 0]], float)
    return np.vstack([c, (c[0] + c[1]) / 2, (c[1] + c[2]) / 2, (c[2] + c[0]) / 2]), np.array([[0, 1, 2, 3, 4, 5]])


def test_uniform_pressure_matches_the_even_load():
    nodes, tris = _one_triangle()
    a = F.pressure_shares(nodes, tris, lambda p: np.full(len(p), 2.0))
    b = F.load_weights(nodes, tris)
    for k in range(6):
        assert a.get(k, 0) == pytest.approx(2.0 * 9.0 * b.get(k, 0), abs=1e-9)


def test_linear_pressure_keeps_force_and_moment():
    """q = x over a right triangle 6 x 3: force = A * mean x = 9 * 2 = 18 N, moment = integral of x^2 = b^3 h / 12 = 54."""
    nodes, tris = _one_triangle()
    f = F.pressure_shares(nodes, tris, lambda p: p[:, 0])
    assert sum(f.values()) == pytest.approx(18.0)
    assert sum(v * nodes[k, 0] for k, v in f.items()) == pytest.approx(54.0)


def test_infill_factors_and_weak_core():
    e, s = F.core_factors({"infill": 0.25}, {"E_exp": 2.0, "S_exp": 1.5})
    assert (e, s) == (pytest.approx(0.0625), pytest.approx(0.125))
    S = np.zeros((2, 4, 6))
    S[:, :, 0] = 10.0                                    # 10 MPa in-plane in both; the second element is core
    _, u, top = F.element_util(S, np.array([[0, 1, 2, 3], [1, 2, 3, 4]]), np.array([0, 0, 1.0]), MAT, np.array([1.0, s]), 5)
    assert u == pytest.approx([10 / 30, 10 / 30 / 0.125])
    assert top == pytest.approx(u)


def test_step_hash_ignores_the_header_date_but_not_the_geometry(tmp_path):
    body = "ISO-10303-21;\nHEADER;\nFILE_NAME('x','{}');\nENDSEC;\nDATA;\n#1 = CARTESIAN_POINT('',({},0.,0.));\nENDSEC;\n"
    for n, (d, x) in enumerate((("2026-12-15", "1."), ("2026-12-30", "1."), ("2026-12-15", "2."))):
        (tmp_path / f"{n}.step").write_text(body.format(d, x))
    h = [F.step_hash(tmp_path / f"{n}.step") for n in range(3)]
    assert h[0] == h[1] != h[2]


def test_results_of_another_geometry_are_stale():
    now = {"revision": "r68", "params": "p", "parts": {"a": "1", "b": "2"}}
    assert F.stale({"geometry": now}, now) == []
    assert F.stale({}, now)                              # the reports before issue #107 had no version at all
    assert F.stale({"geometry": dict(now, parts={"a": "1", "b": "9"})}, now)
    assert F.stale({"geometry": dict(now, params="q")}, now)


def _bar(tmp_path, size=2.5, L=100.0, b=10.0):
    from build123d import Box, Pos, export_step
    export_step(Pos(L / 2, 0, 0) * Box(L, b, b), str(tmp_path / "bar.step"))
    return F.mesh_part(tmp_path / "bar.step", size, 0.5)


@pytest.mark.skipif(not F.find_ccx(), reason="CalculiX not installed")
def test_infill_core_bar_matches_sandwich_theory(tmp_path):
    """Bar 10 x 10 pulled along its length, outer 2.5 mm solid, core 1/4 as stiff: stress in the wall and the core
    follow the stiffness, sigma_w = P / (A_w + e A_c). The core's edge is a staircase of tets, so its mean stress reads
    5 to 10 % high at any mesh size tried (2.5, 1.5, 1.0 mm): the safe side, and it must not read low."""
    pytest.importorskip("gmsh")
    nodes, tets, tris, _ = _bar(tmp_path)
    cent = nodes[tets[:, :4]].mean(1)
    core = np.maximum(np.abs(cent[:, 1]), np.abs(cent[:, 2])) < 2.5
    surf = np.unique(tris)
    held = {int(k): (1,) for k in surf[nodes[surf][:, 0] < 1e-6]}
    held |= {k: (1, 2, 3) for k in list(held)[:3]}
    loads = {k: np.array([1000.0 * w, 0, 0]) for k, w in
             F.load_weights(nodes, tris[np.all(nodes[tris][:, :, 0] > 100 - 1e-6, axis=1)]).items()}
    iso = dict(MAT, E_z=2000, nu=0.0)
    F.write_inp(tmp_path / "s.inp", nodes, tets, held, loads, None, iso, np.array([0, 0, 1.0]), core=core, core_E=0.25)
    F.run_ccx(tmp_path / "s.inp")
    S = F.read_dat_stress(tmp_path / "s.dat", len(tets)).mean(1)[:, 0]
    vol = F.tet_volumes(nodes, tets)
    mid = np.abs(cent[:, 0] - 50) < 25                   # away from both ends
    A_c = 100.0 * vol[mid & core].sum() / vol[mid].sum()  # the core's real share in this mesh
    wall = 1000.0 / (100 - A_c + 0.25 * A_c)
    mean = lambda sel: (S[sel] * vol[sel]).sum() / vol[sel].sum()
    assert mean(mid & ~core) == pytest.approx(wall, rel=0.03)
    # the solver check: stored energy = work of the loads, and a corrupted solution is caught
    U, _ = F.read_frd(tmp_path / "s.frd", len(nodes))
    ip = F.read_dat_stress(tmp_path / "s.dat", len(tets))
    work = 0.5 * sum(float(f @ U[k]) for k, f in loads.items())
    stiff = np.where(core, 0.25, 1.0)
    assert F.stored_energy(ip, vol, np.array([0, 0, 1.0]), iso, stiff) == pytest.approx(work, rel=1e-3)
    ip[: len(ip) // 20] *= 3
    assert F.stored_energy(ip, vol, np.array([0, 0, 1.0]), iso, stiff) != pytest.approx(work, rel=0.02)
    assert 0.99 < mean(mid & core) / (wall * 0.25) < 1.12


@pytest.mark.skipif(not F.find_ccx(), reason="CalculiX not installed")
def test_floating_bar_in_four_point_bending(tmp_path):
    """Loads that balance, held only by the 3-2-1 nodes: the middle carries M = 100 N x 30 mm, sigma = 6 M / b^3 =
    18 MPa at the skin. The element nearest the skin sits a little inside, so compare with M y / I there."""
    pytest.importorskip("gmsh")
    nodes, tets, tris, _ = _bar(tmp_path)
    m = F.PartMesh.__new__(F.PartMesh)
    m.nodes, m.tets, m.tris, m.surf = nodes, tets, tris, np.unique(tris)
    loads = {}
    for x, top, fy in ((0, True, -100), (100, True, -100), (30, False, 100), (70, False, 100)):
        c = nodes[tris].mean(1)
        near = tris[(np.abs(c[:, 1] - (5 if top else -5)) < 1e-6) & (np.abs(c[:, 0] - x) < 5)]
        for k, w in F.load_weights(nodes, near).items():
            loads[k] = loads.get(k, np.zeros(3)) + np.array([0, fy * w, 0])
    force, _ = F.resultant(nodes, loads)
    assert np.abs(force).max() < 1e-9
    held = F.three_two_one(m)
    assert sum(len(d) for d in held.values()) == 6
    F.write_inp(tmp_path / "f.inp", nodes, tets, held, loads, None, dict(MAT, E_z=2000), np.array([0, 0, 1.0]))
    F.run_ccx(tmp_path / "f.inp")
    S = F.read_dat_stress(tmp_path / "f.dat", len(tets)).mean(1)[:, 0]
    cent = nodes[tets[:, :4]].mean(1)
    M = -sum(f[1] * (50 - nodes[k, 0]) for k, f in loads.items() if nodes[k, 0] < 50)
    pick = (np.abs(cent[:, 0] - 50) < 8) & (np.abs(cent[:, 1]) > 3)
    fit = np.polyfit(cent[pick, 1], S[pick], 1)[0]
    assert abs(fit) == pytest.approx(abs(M) / (10 ** 4 / 12), rel=0.04)


def test_beam_pressure_on_the_real_sockets_carries_the_whole_load():
    """The pressure put on the main body's sockets adds up to the outside load: same force and same bending moments
    about the origin. The twist about the bore is left out (STRENGTH_METHOD.md), so X is not compared."""
    pytest.importorskip("gmsh")
    build = Path(__file__).parent / "out" / "b1"
    cfg, P = F.load_config(), F.Params(build)
    m = F.PartMesh.__new__(F.PartMesh)
    m.nodes, m.tets, m.tris, _ = F.mesh_part(build / "main_body.step", 10, 1.5, (), 6)
    for name in ("rear_socket_hook_up", "rear_socket_side", "front_socket_hand", "front_socket_side"):
        cs = cfg["cases"][name]
        loads, _ = F.beam_loads(m, cs, cfg, P, cfg["materials"]["PAHT-CF"], {})
        force, moment = F.resultant(m.nodes, loads)
        s = cfg["joints"]["systems"][cs["joint"]["system"]]
        want, at = np.array([P.ev(v) for v in s["force"]]), np.array([P.ev(v) for v in s["at"]])
        assert force == pytest.approx(want, abs=0.5), name
        assert moment[1:] == pytest.approx(np.cross(at, want)[1:], abs=300), name          # N mm, 0.3 N m


def test_stored_energy_by_hand_with_soft_layers():
    """1 mm3 at 10 MPa. Along the layers: 10^2 / (2 x 2000) = 0.025 N mm; across them: 10^2 / (2 x 1000) = 0.05;
    shear on the layer plane: 10^2 / (2 G), G = 1000 / 2.6: 0.13. An infill a quarter as stiff stores 4 times as much."""
    n, v = np.array([0, 0, 1.0]), np.array([1.0])
    for comp, want in ((0, 0.025), (2, 0.05), (4, 0.13)):
        S = np.zeros((1, 4, 6))
        S[:, :, comp] = 10.0
        assert F.stored_energy(S, v, n, MAT, np.array([1.0])) == pytest.approx(want)
        assert F.stored_energy(S, v, n, MAT, np.array([0.25])) == pytest.approx(4 * want)


def test_layer_direction_can_be_overridden():
    """--layers part=X,Y,Z: the direction across the layers in the stock's frame, for trying another print position."""
    got = F.parse_layers(["rear_stock=0,0,2", "forestock=1,1,0"])
    assert got["rear_stock"] == pytest.approx([0, 0, 1])
    assert np.linalg.norm(got["forestock"]) == pytest.approx(1)
    assert F.parse_layers(None) == {}
    for bad in ("rear_stock", "rear_stock=1,2", "rear_stock=0,0,0", "no_such_part=0,0,1"):
        with pytest.raises(SystemExit):
            F.parse_layers([bad], parts={"rear_stock", "forestock"})


def _attempts(*outcomes):
    left, used = list(outcomes), []

    def attempt(how):
        used.append(how)
        o = left.pop(0)
        if o is None:
            raise RuntimeError("out of memory")
        return 10.0, o, f"solution {len(used)}"
    return attempt, used


def test_a_wrong_solution_is_never_returned():
    a, used = _attempts(13.7, 10.001)                        # off 37 %, then right
    assert F.solve_checked("c", a, "SPOOLES", 0.02)[0] == "solution 2" and used == ["SPOOLES"] * 2
    a, used = _attempts(13.7, 3.0, 10.0)
    assert F.solve_checked("c", a, "SPOOLES", 0.02)[3] == "ITERATIVE CHOLESKY"
    a, used = _attempts(None, 10.0)                          # no memory: straight to the iterative solver
    assert F.solve_checked("c", a, "SPOOLES", 0.02)[0] == "solution 2" and used == ["SPOOLES", "ITERATIVE CHOLESKY"]
    for bad in ((13.0, 13.0, 13.0), (float("nan"),) * 3, (None, None)):
        with pytest.raises(SystemExit):
            F.solve_checked("c", _attempts(*bad)[0], "SPOOLES", 0.02)


def test_a_changed_load_or_strength_outdates_the_result():
    import copy
    cfg = F.load_config()
    r = {"cases": {k: {"inputs": F.inputs_hash(cfg, k), "energy_error": 0.0} for k in ("recoil", "rear_socket_side")}}
    assert F.outdated_inputs(r, cfg) == []
    for path, value, want in ((("cases", "recoil", "load", "force"), [-60, -20, 0], {"recoil"}),
                              (("materials", "PAHT-CF", "S_z"), 34, {"recoil", "rear_socket_side"}),
                              (("joints", "foundation", "nominal"), 0.6, {"rear_socket_side"})):
        c = copy.deepcopy(cfg)
        d = c
        for p in path[:-1]:
            d = d[p]
        d[path[-1]] = value
        assert set(F.outdated_inputs(r, c)) == want
    assert F.outdated_inputs({"cases": {"recoil": {}}}, cfg) == ["recoil"]
    tight = copy.deepcopy(cfg)                               # a tighter energy limit keeps sound solves, drops poor ones
    tight["settings"]["energy_tol"] = 1e-4
    assert F.outdated_inputs(r, tight) == []
    r["cases"]["recoil"]["energy_error"] = 0.01
    assert F.outdated_inputs(r, cfg) == ["recoil"]


def test_report_never_calls_a_failing_part_fine():
    cfg = F.load_config()
    r = {"build": "x", "material": "PAHT-CF", "plastic": "solid", "cases": {}, "not_run": ["recoil"],
         "geometry": {"revision": "r1", "params": "p", "parts": {"main_body": "h"}},
         "parts": {"main_body": {"sf": 1.5, "volume_cm3": 1, "candidate_cm3": 0, "groups": []},
                   "hand_stop": {"sf": 30.0, "volume_cm3": 1, "candidate_cm3": 0, "groups": []}}}
    md = F.report_md(r, cfg)
    assert "main_body: SF 1.5, **below the gate**" in md and "hand_stop: SF 30.0, no reinforcement needed" in md
    assert "revision r1" in md and "Not run: recoil" in md


# ---- #125: the strength zones come from the print files' own list
def test_print_settings_are_the_guides():
    """Infill as the weight estimate and the guide have it, walls no thicker than theirs."""
    import weight_estimate as W
    sets = F.load_config()["print"]["sets"]
    for part, p in sets["final"].items():
        _, walls, infill, _, _ = W.FINAL[part]
        assert p["infill"] == infill and p["walls_mm"] == pytest.approx(walls * 0.62, abs=0.05), part
    for part, p in sets["proto"].items():
        assert p["infill"] == W.PROTO["infill"] and p["walls_mm"] == pytest.approx(W.PROTO["walls"] * 0.42, abs=0.05), part
    assert not any("solid" in p for s in sets.values() for p in s.values())


def test_solid_zones_are_the_ones_in_the_print_file(tmp_path):
    """The check reads each zone back from the exported file. A file without it, or with it elsewhere, counts as infill."""
    import shutil
    import zipfile
    import print_export as PE
    for part, n in (("main_body", 6), ("forestock", 2), ("rear_stock", 1), ("hand_stop", 0)):
        assert len(PE.exported_zones(B1, part)) == n, part
    b = tmp_path / "b1"
    (b / "print").mkdir(parents=True)
    for f in ("rear_stock.stl", "params.json"):
        shutil.copy(B1 / f, b / f)
    assert PE.exported_zones(b, "rear_stock") == []                         # never exported
    old = zipfile.ZipFile(B1 / "print" / "rear_stock.3mf")

    def write(change, drop=()):
        with zipfile.ZipFile(b / "print" / "rear_stock.3mf", "w") as z:
            for n in old.namelist():
                if n not in drop:
                    z.writestr(n, change(old.read(n).decode()))
        return PE.exported_zones(b, "rear_stock")
    assert len(write(lambda s: s)) == 1
    assert write(lambda s: s, drop=["Metadata/model_settings.config"]) == []
    assert write(lambda s: s.replace('"100%"', '"40%"')) == []
    assert write(lambda s: s.replace("modifier_part", "normal_part")) == []
    assert write(lambda s: s.replace('type="other"><mesh><vertices><vertex x="', 'type="other"><mesh><vertices><vertex x="9')) == []


def test_core_leaves_out_solid_zones_and_keeps_the_wrist_as_infill():
    import strength_zones as Z
    m = F.PartMesh.__new__(F.PartMesh)
    m.cent = np.array([[-104.0, -36.0, 15.0], [-60.0, -30.0, 20.0], [0.0, -30.0, 20.0], [207.0, -29.0, 11.0]])
    m.depth, m.tets = np.array([9.0, 9.0, 9.0, 1.0]), np.zeros((4, 10), int)
    zs = Z.zones("main_body", Z.values(B1))
    assert m.core({"walls_mm": 5.0, "infill": 0.5}, zs).tolist() == [False, True, True, False]
    assert m.core({"walls_mm": 5.0, "infill": 0.5}, []).tolist() == [True, True, True, False]


def test_a_changed_zone_makes_its_parts_results_out_of_date(monkeypatch):
    import copy
    import strength_zones as Z
    cfg, doc = F.load_config(), Z.load()
    before = {k: F.inputs_hash(cfg, k) for k in cfg["cases"]}
    new = copy.deepcopy(doc)
    new["rear_stock"][0]["box"]["x"][1] = -250
    monkeypatch.setattr(Z, "load", lambda *a: new)
    changed = {k for k in before if F.inputs_hash(cfg, k) != before[k]}
    assert changed == {k for k, c in cfg["cases"].items() if c["part"] == "rear_stock"}


def test_flat_elements_are_dropped_and_broken_ones_refused():
    """A tetrahedron with no volume goes, with the surface triangle on a mid-edge node only it used. One with volume but
    a bad shape value is not quietly thrown away."""
    corners = np.array([[0, 0, 0], [9, 0, 0], [0, 9, 0], [0, 0, 9], [9, 9, 0]], float)

    def tet(*c):
        pairs = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))
        return list(c) + [mid.setdefault(frozenset((c[a], c[b])), 5 + len(mid)) for a, b in pairs]
    mid = {}
    tets = np.array([tet(0, 1, 2, 3), tet(0, 1, 2, 4)])          # the second lies in the plane Z = 0
    nodes = np.vstack([corners, [corners[sorted(k)].mean(0) for k in mid]])
    only_flat = mid[frozenset((1, 4))]
    tris = np.array([tets[0][[0, 1, 2, 4, 5, 6]], [0, 1, 4, 5, only_flat, mid[frozenset((0, 4))]]])
    n, t, s, q = F.without_flat(nodes, tets, tris, np.array([0.5, 2e-12]))
    assert len(n) == len(nodes) and t.tolist() == tets[:1].tolist() and s.tolist() == tris[:1].tolist() and q.tolist() == [0.5]
    same = F.without_flat(nodes, tets, tris, np.array([0.5, 6.5e-4]))
    assert same[1] is tets and same[2] is tris                   # a poor but real element stays
    with pytest.raises(SystemExit):
        F.without_flat(nodes, tets, tris, np.array([2e-12, 0.5]))
