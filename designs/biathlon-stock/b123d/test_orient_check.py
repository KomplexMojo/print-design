"""Tests for orient_check.py: positions, supports and faces against hand figures; points on the right faces of every
build that is here; the CalculiX re-judging on a bar; and the third-party tool against its own published result."""

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
import trimesh

import fea_check as F
import orient_check as OC
import print_export as PE

HERE = Path(__file__).parent
# the committed build, and any other fit built on this machine (ignored by git): right-handed, athletes, sweep
BUILDS = [HERE / "out" / "b1"] + sorted(p.parent for g in ("rh", "athletes/*", "sweep/*") for p in (HERE / "out").glob(f"{g}/params.json"))


def block(lo, hi):
    return trimesh.creation.box(bounds=[lo, hi])


def table():
    """A slab of 40 x 30 x 5 on a leg of 10 x 10 x 20."""
    return trimesh.boolean.union([block((-20, -15, 20), (20, 15, 25)), block((-5, -5, 0), (5, 5, 20.0))])


# ---------------------------------------------------------------------------------------------------- positions
@pytest.mark.parametrize("up", [(0, 0, 1), (0, 0, -1), (1, 0, 0), (0, -1, 0), (0.3, -0.5, 0.8)])
def test_turn_puts_the_build_direction_up(up):
    R = OC.turn(up)
    assert np.allclose(R[:3, :3] @ (np.array(up) / np.linalg.norm(up)), (0, 0, 1))
    assert np.linalg.det(R[:3, :3]) == pytest.approx(1)


@pytest.mark.parametrize("size, up, fits", [((300, 300, 300), (0, 0, 1), True), ((400, 50, 50), (0, 0, 1), True),    # 400 goes on the diagonal
                                            ((400, 50, 50), (1, 0, 0), False), ((400, 300, 50), (0, 0, 1), False)])
def test_plate_fit(size, up, fits):
    assert OC.fits_plate(trimesh.creation.box(extents=size), up) is fits


def test_current_position_is_the_one_print_export_uses():
    m = trimesh.load(BUILDS[0] / "rear_stock.stl")
    assert np.allclose(OC.current_up("rear_stock", m), (-1, 0, 0))          # butt up, joint face on the plate
    assert np.allclose(OC.current_up("rear_stock", m), F.layer_normal("rear_stock", BUILDS[0]))


def test_todays_position_is_always_compared():
    """Also where it isn't one of the axes: the standing block stands on its raked front face, 3.2 degrees off."""
    m = trimesh.load(BUILDS[0] / "standing_block.stl")
    now = OC.current_up("standing_block", m)
    ups = OC.positions(m, now)
    assert np.allclose(ups[0], now) and np.allclose(np.linalg.norm(ups, axis=1), 1)
    close = ups @ ups.T - 2 * np.eye(len(ups))
    assert close.max() < np.cos(np.radians(3)) + 1e-9
    for axis in np.vstack([np.eye(3), -np.eye(3)]):
        assert (ups @ axis).max() > np.cos(np.radians(3.5))


# ---------------------------------------------------------------------------------------------------- supports
def test_supports_of_a_table():
    s = OC.supports(table(), (0, 0, 1), [], [])
    assert s["cm3"] == pytest.approx((40 * 30 - 100) * 20 / 1000, rel=0.03)             # 22.0, as in the tool's README
    assert s["channel_cm3"] == 0
    assert s["visible_support_cm2"] == pytest.approx(11.0, rel=0.02)
    assert s["visible_plate_cm2"] == pytest.approx(1.0, rel=0.02)                         # the foot of the leg
    assert OC.supports(table(), (0, 0, -1), [], [])["cm3"] == 0


def test_supports_inside_a_beam_channel_are_counted_and_hidden():
    """A 20 x 20 channel through a 40 x 40 x 100 block, lying down: its roof hangs over 20 mm, all of it in the channel."""
    m = trimesh.boolean.difference([block((0, -20, -20), (100, 20, 20)), block((-1, -10, -10), (101, 10, 10))])
    s = OC.supports(m, (0, 0, 1), [np.array([[0, 100], [-11, 11], [-11, 11.0]])], [])
    assert s["cm3"] == pytest.approx(40, rel=0.03) and s["channel_cm3"] == pytest.approx(s["cm3"])
    assert s["visible_support_cm2"] == 0 and s["visible_plate_cm2"] == pytest.approx(40, rel=0.02)
    assert s["visible"] == [{"side": "left", "touches": "plate", "cm2": pytest.approx(40, rel=0.02)}]
    assert OC.supports(m, (1, 0, 0), [], [])["cm3"] == 0                                # standing on its end: none


@pytest.mark.parametrize("gap", [0.0, 0.2])
def test_a_mating_face_on_the_plate_is_not_visible(gap):
    m = block((0, -20, -20), (100, 20, 20))
    s = OC.supports(m, (-1, 0, 0), [], [block((100 + gap, -20, -20), (250, 20, 20))])
    assert s["visible_plate_cm2"] == 0


def test_accepted_overhangs_are_kept_apart():
    """An overhang the print guide lives with today is not counted as support or as a marked face."""
    s = OC.supports(table(), (0, 0, 1), [], [], accepted=lambda r: True)
    assert s["cm3"] == 0 and s["visible_support_cm2"] == 0 and s["accepted_cm3"] == pytest.approx(22.0, rel=0.03)


def test_rear_stock_today_prints_without_supports_as_the_guide_says():
    build = BUILDS[0]
    m = OC.part_mesh(build, "rear_stock")
    others = [OC.part_mesh(build, p) for p in ("main_body", "bungee_clamp")]
    s = OC.supports(m, (-1, 0, 0), OC.channel_boxes(F.load_config(), F.Params(build), "rear_stock"), others, accepted=OC.accepted_today(build, "rear_stock"))
    assert s["visible_support_cm2"] < 0.5 and s["channel_cm3"] == 0 and s["visible_plate_cm2"] < 0.5
    assert s["accepted_cm3"] > 100                           # what a slicer would add if every one of them were painted


# ---------------------------------------------------------------------------------------------------- held faces and loads
@pytest.mark.parametrize("build", BUILDS, ids=lambda b: b.name)
def test_points_land_on_the_faces_the_cases_name(build):
    cfg, P = F.load_config(), F.Params(build)
    seen = set()
    for name, cs in cfg["cases"].items():
        why = OC.not_for_the_tool(cs)
        if why:
            continue
        m = OC.part_mesh(build, cs["part"])
        setup = OC.setup(build, name, cs, cfg, P, m)
        for kind in ("hold", "pull"):
            pts = np.array(setup[kind])
            assert 1 <= len(pts) <= OC.MOST_POINTS, (name, kind)
            _, d, _ = trimesh.proximity.closest_point(m, pts)
            assert d.max() < 1e-3, (name, kind)                                         # on the part
        assert np.linalg.norm(setup["force"]) > 0
        box = P.box(cs["load"]["box"])
        assert F.in_box(np.array(setup["pull"]), box + [-0.01, 0.01]).all(), name
        on_beam = F.near_meshes(np.array(setup["hold"]), F.hardware_paths(build, cs["support"].get("hardware", [])), 0.9)
        in_boxes = np.any([F.in_box(np.array(setup["hold"]), P.box(b) + [-0.01, 0.01]) for b in cs["support"].get("boxes", [])] or [on_beam], axis=0)
        assert (on_beam | in_boxes).all(), name
        seen.add(cs["part"])
    assert seen == {"main_body", "forestock", "rear_stock", "hand_stop", "grip_guard", "standing_block"}


def test_hook_tip_load_is_on_the_last_15_mm():
    build = BUILDS[0]
    cfg, P = F.load_config(), F.Params(build)
    s = OC.setup(build, "hook_tip_up", cfg["cases"]["hook_tip_up"], cfg, P, OC.part_mesh(build, "rear_stock"))
    assert max(p[0] for p in s["pull"]) <= P.ev("-lop_heel - hook_reach + 15")


def test_a_point_on_the_wrong_face_stops_the_check():
    m = block((0, 0, 0), (10, 10, 10))
    top, side = (m.triangles[m.face_normals[:, k] > 0.9] for k in (2, 0))
    want = {"at": np.array([(x, y, 10.0) for x in range(11) for y in range(11)]), "n": np.tile([0, 0, 1.0], (121, 1))}
    assert OC.landed("case", "held", top, want) == pytest.approx(1)
    with pytest.raises(SystemExit, match="case.*held.*wrong face"):
        OC.landed("case", "held", side, want)                                               # it starts at the right face's edge


def test_every_held_place_gets_a_point():
    """The grip is held at its screw seat and under its front tab: both, although the tab's face is only partly named."""
    build = BUILDS[0]
    cfg, P = F.load_config(), F.Params(build)
    hold = np.array(OC.setup(build, "grip_pull", cfg["cases"]["grip_pull"], cfg, P, OC.part_mesh(build, "grip_guard"))["hold"])
    for b in cfg["cases"]["grip_pull"]["support"]["boxes"]:
        assert F.in_box(hold, P.box(b)).any()


# ---------------------------------------------------------------------------------------------------- the choice
def costs(**c):
    return lambda up: c["xyz"[int(np.argmax(np.abs(up)))]]


def test_choice_takes_the_fewest_marks_among_equally_strong():
    ups = np.eye(3)
    marks = {"x": {"visible_support_cm2": 0, "cm3": 0}, "y": {"visible_support_cm2": 50, "cm3": 10}, "z": {"visible_support_cm2": 20, "cm3": 90}}
    up, cost = OC.choose(ups, np.array([1.0, 4.0, 3.9]), np.array([True, True, True]), costs(**marks))
    assert np.allclose(up, (0, 0, 1)) and cost == {1: marks["y"], 2: marks["z"]}
    up, _ = OC.choose(ups, np.array([1.0, 4.0, 3.9]), np.array([True, True, False]), costs(**marks))        # z doesn't fit the plate
    assert np.allclose(up, (0, 1, 0))


# ---------------------------------------------------------------------------------------------------- CalculiX
@pytest.fixture(scope="module")
def bar(tmp_path_factory):
    """A bar 60 x 10 x 10 along X, held at one end and pulled along its length, solved with its layers across the pull."""
    if not F.find_ccx():
        pytest.skip("CalculiX not installed")
    pytest.importorskip("gmsh")
    from build123d import Box, Pos, export_step
    b = tmp_path_factory.mktemp("bar")
    shutil.copy(BUILDS[0] / "params.json", b)
    export_step(Pos(30, 0, 0) * Box(60, 10, 10), str(b / "bar.step"))
    block((0, -5, -5), (60, 5, 5)).export(b / "bar.stl")
    wide = [-1e9, 1e9]
    cfg = F.load_config()
    cfg["cases"] = {"pull": {"part": "bar", "support": {"boxes": [{"x": [-1, 0.01], "y": wide, "z": wide}]},
                             "load": {"box": {"x": [59.99, 61], "y": wide, "z": wide}, "force": [1000, 0, 0]}}}
    cfg["settings"]["mesh_size_part"]["bar"] = 2.5
    import yaml
    (b / "cases.yaml").write_text(yaml.safe_dump(cfg))
    return b


def test_layers_turned_change_the_safety_factor_as_by_hand(bar):
    """1000 N on 100 mm2 is 10 MPa. PAHT-CF: 35 MPa across the layers, 70 along them."""
    before = PE.orientation, F.element_util, F.heat_map, {p.name for p in bar.iterdir()}
    across = OC.solve(bar, "bar", (1, 0, 0), ["pull"], cfg_path=bar / "cases.yaml")
    along = OC.solve(bar, "bar", (0, 0, 1), ["pull"], cfg_path=bar / "cases.yaml")
    assert across.sf["pull"] == pytest.approx(3.5, rel=0.04) and along.sf["pull"] == pytest.approx(7.0, rel=0.04)
    # the quick estimate from one solution, for the direction it was solved in and for another
    assert across.estimate((1, 0, 0))["pull"] == pytest.approx(across.sf["pull"], rel=0.005)
    assert across.estimate((0, 0, 1))["pull"] == pytest.approx(along.sf["pull"], rel=0.04)
    assert (PE.orientation, F.element_util, F.heat_map, {p.name for p in bar.iterdir()}) == before     # nothing left behind in the build


def test_flat_elements_are_left_out():
    """Gmsh puts a tetrahedron with no volume in the right-handed main body and CalculiX stops on it. Leaving it out loses no
    material, but the node only it had goes from the surface too, or a load could land on a node nothing holds."""
    nodes = np.arange(60.0).reshape(20, 3)
    tets = np.array([np.arange(10), np.r_[0:4, 10:16]])                      # nodes 10 to 15 belong to the flat one only
    tris = np.array([[0, 1, 2, 4, 5, 6], [0, 1, 3, 10, 5, 6]])
    n, t, s, q, left_out = OC.without_flat(nodes, tets, tris, np.array([0.5, 1e-12]))
    assert left_out == 1 and len(n) == 20 and t.tolist() == [list(range(10))] and s.tolist() == [tris[0].tolist()] and q.tolist() == [0.5]
    same = OC.without_flat(nodes, tets, tris, np.array([0.5, 6e-4]))         # thin, but CalculiX takes it: the mesh stays as it is
    assert same[4] == 0 and same[1] is tets and same[2] is tris


# ---------------------------------------------------------------------------------------------------- the third-party tool
def test_missing_tool_says_what_to_do(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        OC.check_tool(tmp_path / "nothing")
    assert "--get-tool" in str(e.value) and "optional" in str(e.value)


def test_a_changed_tool_is_refused(tmp_path):
    for f in OC.TOOL_FILES:
        (tmp_path / f).write_text("# not the pinned file\n")
    with pytest.raises(SystemExit, match="pinned"):
        OC.check_tool(tmp_path)


def test_nothing_in_the_build_needs_the_tool():
    for f in HERE.glob("*.py"):
        if f.name not in ("orient_check.py", "orient_runner.py", "test_orient_check.py"):
            assert "orient_check" not in f.read_text() and "orient_runner" not in f.read_text(), f.name


@pytest.mark.skipif(not OC.has_tool(), reason="print-orientation not here (orient_check.py --get-tool)")
def test_the_tool_gives_its_published_result_for_a_pulled_bar(tmp_path):
    """Its README: a bar 60 x 10 x 10 mm pulled along its length, 100 % lying flat and 10 % standing."""
    block((0, 0, 0), (60, 10, 10)).export(tmp_path / "bar.stl")
    r = OC.ask_tool(tmp_path / "bar.stl", {"pull": {"hold": [[0, 5, 5]], "pull": [[60, 5, 5]], "force": [1, 0, 0]}}, voxel=1.0)
    flat, standing = r.strength((0, 0, 1)), r.strength((1, 0, 0))
    assert flat == pytest.approx(100, abs=1) and standing == pytest.approx(10, abs=2)


def test_the_report_says_it_is_advice_and_what_is_not_modelled():
    text = OC.LIMITS.lower()
    for word in ("advice", "shear between layers", "infill", "breaking load"):
        assert word in text


def test_report_covers_both_hands_and_every_part_with_a_case():
    way = {"up": [-1, 0, 0], "name": "back up", "sf": {"a": 1.5, "b": 3.0}, "cost": {"cm3": 0.0, "accepted_cm3": 9.0, "channel_cm3": 0.0,
           "visible_support_cm2": 0.0, "visible_plate_cm2": 0.0, "visible": []}, "tool": 11.0}
    side = dict(way, up=[0, 0, 1], name="right up", sf={"a": 4.0, "b": 3.5}, tool=100.0, cost=dict(way["cost"], cm3=248.0, channel_cm3=31.0,
                visible_support_cm2=172.0, visible=[{"side": "left", "touches": "support", "cm2": 172.0}]))
    part = {"now": way, "best": side, "tool_way": side, "skipped": {}, "any_tilt": 3.6,
            "tried": [dict(name="right up", up=[0, 0, 1], fits=True, estimate=3.4, cost=side["cost"]), dict(name="back up", up=[-1, 0, 0], fits=True, estimate=1.5),
                      dict(name="bottom up", up=[0, -1, 0], fits=True, estimate=3.3, cost=side["cost"])]}
    parts = ("main_body", "forestock", "rear_stock", "hand_stop", "grip_guard", "standing_block")
    r = {"builds": {n: {"hand": h, "geometry": {"revision": "r68", "params": "x", "parts": {}}, "parts": {p: part for p in parts}}
                                  for n, h in (("b1", "left"), ("rh", "right"))}}
    text = OC.report_md(r, 2.0)
    assert OC.LIMITS in text and text.count("| rear_stock |") >= 2 and "left-handed" in text and "right-handed" in text
    for word in ("1.5", "3.5", "31", "left 172", "11 %", "100 %", "2.3 times", "about 3.60", "| bottom up | 3.30 |"):
        assert word in text, word
    assert "did not run" not in text and "| back up | 1.50 |" not in text
    del r["builds"]["rh"]["parts"]["hand_stop"]
    assert "NOT CHECKED: hand_stop" in OC.report_md(r, 2.0)
    r["builds"]["rh"]["parts"]["grip_guard"] = {k: v for k, v in part.items() if k not in ("tool_way", "skipped")}
    assert "print-orientation did not run for rh grip_guard" in OC.report_md(r, 2.0)


def test_proof_prints_in_another_plastic_do_not_decide():
    """The PETG proof print is weaker in every position; the position is chosen for the plastic the part is made of."""
    cost = {"cm3": 0.0, "accepted_cm3": 0.0, "channel_cm3": 0.0, "visible_support_cm2": 0.0, "visible_plate_cm2": 0.0, "visible": []}
    now = {"up": [0, 0, 1], "name": "right up", "sf": {"hook": 2.2, "proof_hook": 1.1}, "tool": None, "cost": cost}
    best = dict(now, name="top up", up=[0, 1, 0], sf={"hook": 4.4, "proof_hook": 1.8})
    p = {"now": now, "best": best, "any_tilt": 4.5, "proof": ["proof_hook"]}
    assert OC.weakest(now, p) == (2.2, "hook")
    v = OC.verdict(p, 2.0)
    assert "2.0 times" in v and "Proof print in PETG" in v and "1.10 now, 1.80" in v
    cases = F.load_config()["cases"]
    assert OC.proof_cases({k: c for k, c in cases.items() if c["part"] == "rear_stock"}) == ["proof_hook_tip", "proof_top_hook"]


def test_solved_parts_are_kept_and_the_tool_can_come_later(tmp_path, monkeypatch):
    build = tmp_path / "b1"
    build.mkdir()
    shutil.copy(BUILDS[0] / "params.json", build)
    calls = []
    way = {"up": [0, 0, 1], "name": "right up", "sf": {"a": 3.0}, "tool": None, "cost": {"cm3": 0.0, "accepted_cm3": 0.0, "channel_cm3": 0.0,
           "visible_support_cm2": 0.0, "visible_plate_cm2": 0.0, "visible": []}}
    monkeypatch.setattr(OC, "compare", lambda b, part, *a: calls.append(("compare", part)) or {"now": way, "best": way, "any_tilt": 3.0})
    monkeypatch.setattr(OC, "add_tool", lambda b, part, cfg, p, *a: calls.append(("tool", part)) or dict(p, skipped={}, tool_way=way))
    monkeypatch.setattr(OC, "check_tool", lambda folder: folder)
    OC.main([str(build), "--no-tool", "--part", "hand_stop"])
    OC.main([str(build), "--part", "hand_stop"])
    OC.main([str(build), "--part", "hand_stop"])
    assert calls == [("compare", "hand_stop"), ("tool", "hand_stop")]
    v = json.loads((build / "params.json").read_text())                                        # another fit: nothing old is kept
    v["params"]["lop"]["value_mm"] += 1
    (build / "params.json").write_text(json.dumps(v))
    OC.main([str(build), "--no-tool", "--part", "hand_stop"])
    assert calls[2:] == [("compare", "hand_stop")]


def test_extra_positions_are_solved_once_and_listed(tmp_path, monkeypatch):
    build = tmp_path / "b1"
    build.mkdir()
    shutil.copy(BUILDS[0] / "params.json", build)
    cost = {"cm3": 0.0, "accepted_cm3": 0.0, "channel_cm3": 0.0, "visible_support_cm2": 0.0, "visible_plate_cm2": 0.0,
            "visible": [{"side": "left", "touches": "plate", "cm2": 0.3}]}
    way = {"up": [0, 0, 1], "name": "right up", "sf": {"a": 3.0}, "tool": None, "cost": cost}
    tried = [{"name": "left up", "up": [0, 0, -1], "fits": True, "estimate": 3.1}, {"name": "top up", "up": [0, 1, 0], "fits": False, "estimate": 9.0}]
    calls = []
    monkeypatch.setattr(OC, "compare", lambda *a: {"now": way, "best": way, "any_tilt": 3.0, "tried": tried})
    monkeypatch.setattr(OC, "solve_also", lambda b, part, cfg, t, *a: calls.append(t["name"]) or dict(way, name=t["name"], sf={"a": 3.2}))
    for _ in range(2):
        OC.main([str(build), "--no-tool", "--part", "hand_stop", "--also", "hand_stop=left up"])
    assert calls == ["left up"]
    text = (build / "orientation" / "report.md").read_text()
    assert "| hand_stop | left up (also solved) | 3.20 |" in text and "0 cm²" not in text
    for wrong in ("hand_stop=top up", "hand_stop=nowhere", "hand_stop", "nothing=left up"):      # doesn't fit, not tried, not a position, no part
        with pytest.raises(SystemExit, match="--also"):
            OC.main([str(build), "--no-tool", "--part", "hand_stop", "--also", wrong])
