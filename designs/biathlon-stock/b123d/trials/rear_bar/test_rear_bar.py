"""Tests for the rear bar test designs (issue #129)."""
import copy
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path[:0] = [str(LIVE), str(HERE)]

import check as C  # noqa: E402
import fea_check as F  # noqa: E402
import joint_checks as J  # noqa: E402
import options as O  # noqa: E402

SOLID = {"solid": True, "corner_c": 1.5}


# ---- hand formulas against closed forms
def test_solid_section():
    assert C.solid_section(20.0, 0.0) == pytest.approx((400.0, 13333.33, 1333.33), rel=1e-4)
    # bevelled: the same as the polygon's own shoelace sum
    h, c = 10.0, 1.8
    pts = [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]
    A, I = J.polygon_section(pts)
    assert C.solid_section(20.0, c)[:2] == pytest.approx((A, I), rel=1e-9)


def test_screw_stop_by_hand():
    # 100 N on one M5 in a 7 mm wall: 100 / 35 = 2.857 MPa; bending 100 x 3.6 mm on a 4.134 mm core: 51.9 MPa
    r = C.screw_stop(100.0, 1, 5.0, 7.0, 0.1, 70.0, 450.0)
    assert r["bearing_MPa"] == pytest.approx(2.857, rel=1e-3)
    assert r["bending_MPa"] == pytest.approx(360.0 / (math.pi * 4.134 ** 3 / 32), rel=1e-3)
    assert C.screw_stop(200.0, 2, 5.0, 7.0, 0.1, 70.0, 450.0) == pytest.approx(r)


def test_bar_stress_is_moment_over_modulus():
    s, _ = O.bar(O.E_AL * 13333.0, 1333.3)
    assert s == pytest.approx(250 * 310.1 / 1333.3, rel=0.01)        # the peak moment is the one at the joint face
    live = F.load_config()["joints"]["beam"]
    assert O.VSLOT[:2] == (live["I"], live["W"])
    assert O.rating(1.5) == 187.5


def test_cores_share_by_stiffness():
    assert O.vslot_with_core(4.0) == pytest.approx(69000 * 6530 / (69000 * 6530 + 205000 * math.pi * 4 ** 4 / 64), rel=1e-4)
    assert O.slots_filled() < 0.6 < O.vslot_with_core(4.0)


# ---- the trial changes the bar, never the loads, the limits or the method
def test_only_the_bars_own_facts_change():
    live = F.load_config()
    for end in ("rear", "front"):
        c = C.config(SOLID, end)
        for key in ("settings", "materials", "print", "locked", "levers"):
            assert c[key] == live[key], key
        for k, v in c["cases"].items():
            assert v == live["cases"][k]
        a, b = copy.deepcopy(c["joints"]), copy.deepcopy(live["joints"])
        a.pop("beam"), b.pop("beam")
        for group in ("systems", "slip_groups", "fasteners", "drops", "proof"):
            for k, v in a.pop(group).items():
                assert v == b[group][k], k
            b.pop(group)
        assert a == b
    assert C.config(SOLID, "front")["joints"]["beam"] == live["joints"]["beam"]
    assert C.config(None)["joints"]["beam"] == live["joints"]["beam"]
    new = C.config(SOLID)["joints"]["beam"]
    assert {k for k in new if new[k] != live["joints"]["beam"].get(k)} == {"I", "W", "A", "Rp02", "Rp02_T6", "Rm", "mouth", "bearing_w", "Rp02_source"}


def test_both_ends_together_cover_every_case_and_joint():
    live, r, f = F.load_config(), C.config(None, "rear"), C.config(None, "front")
    assert set(r["cases"]) | set(f["cases"]) == set(live["cases"]) and not set(r["cases"]) & set(f["cases"])
    for g in ("systems", "slip_groups", "fasteners", "drops"):
        assert set(r["joints"][g]) | set(f["joints"][g]) == set(live["joints"][g]), g
        assert not set(r["joints"][g]) & set(f["joints"][g]), g


# ---- the live stock is untouched
def test_live_code_does_not_know_the_trial():
    for f in LIVE.glob("*.py"):
        assert "rear_bar" not in f.read_text(), f.name


def test_candidate_changes_only_its_own_parameter_rows():
    import candidate as D
    import outline
    base, _ = D.ST.load_params(D.ST.SP.STOCK / "exports" / "oc8", None, False)
    p, d, ch = D.params("rb1")
    assert {k for k in p.rows if p.rows[k] != base.rows[k]} == {"rear_split", "fork_hook_y", "hook_thickness", "strap_hole_x", "strap_hole_y"}
    assert set(p.rows) == set(base.rows)
    # every fit clearance is the live one
    fits = [k for k in p.rows if "fit" in k or k in ("oc_w", "oc_roof_gap", "oc_end_gap")]
    assert len(fits) > 5 and all(p[k] == base[k] for k in fits if k in p.rows and "chk" not in k)
    # every athlete measurement and side too
    assert all(p.rows[k] == base.rows[k] for k in p.rows if k.startswith(("m_", "r_")) or k in ("face_side", "bolt_dir", "lop"))
    before = outline.outline_points()
    pts = D.outline_with(5.0)()
    assert [i for i in range(22) if pts[i] != before[i]] == [18]
    assert outline.outline_points() == before


def test_bar_holes_meet_their_screws_and_stay_apart():
    import candidate as D
    p, d, _ = D.params("rb1")
    holes = D.tapped_holes(p)
    assert len(holes) == 7                                          # 7 rear screws: 4 in the rear stock, 2 + grip in the main body
    ys = [x for a, x, _ in holes if a == "y"]
    zs = [x for a, x, s in holes if a == "z" and s > 0]
    r = D.TAP_D / 2
    for x in ys + zs:
        assert p.oc_rb_x0 + 5 < x < p.oc_rb_x1 - 5
        assert abs(x - p.rear_split) > 10                           # none at the joint face, where the bar works hardest
    assert min(abs(a - b) for a in ys for b in zs) > 2 * r + 3        # 3 mm of metal between crossing holes
    for c in (0.0, 1.8):
        b = D.drilled_bar(p, c)
        assert b.is_valid and b.volume == pytest.approx(168 * (400 - 2 * c * c), rel=0.05)


# ---- the break piece
def test_layer_bar_breaks_where_the_formula_says():
    import pieces as Q
    a = Q.ARM
    s = Q.layer_bar()
    assert s.is_valid and len(s.solids()) == 1
    import build123d as bd
    # plain section from the neck up; thicker below it, so the neck carries the highest stress
    def section(z):
        f = s & bd.Pos(0, 0, z) * bd.Box(200, 200, 0.02)
        b = f.bounding_box().size
        return b.X, b.Y
    assert section(a["neck_z"] + 1) == pytest.approx((a["w"], a["h"]), abs=0.05)
    for z in np.arange(11.0, a["neck_z"], 1.0):
        w, h = section(z)
        arm = a["hole_z"] - z
        assert arm / (w * h * h) <= Q.arm_length() / (a["w"] * a["h"] ** 2) * 1.02, z      # the run-out is tangent there
    assert Q.layer_stress(Q.load_kg(18.0) * Q.G) == pytest.approx(18.0)
    assert Q.load_kg(35.0) < 8.0                                    # stays a safe, small load in the strongest plastic
    assert s.bounding_box().min.Z == pytest.approx(0.0, abs=1e-6)


def test_weight_swap_by_hand():
    import weight as Q
    m, x = Q.swap(4000.0, 100.0, [(100.0, 0.0)], [(200.0, -150.0)])
    assert m == 4100.0 and x == pytest.approx((400000.0 - 30000.0) / 4100.0)
    L, xc, vol = Q.rear_bar(LIVE / "out" / "b1")
    assert L == pytest.approx(168.0) and xc == pytest.approx(-152.0, abs=0.5)


def test_mouth_gauge_is_the_real_socket_and_stands_flat():
    import build123d as bd
    import candidate as D
    import pieces as Q
    p, d, _ = D.params("rb1")
    main = bd.import_step(str(HERE / "out" / "rb1" / "main_body.step")).solids()[0]
    g = Q.mouth_gauge(main, p)
    assert g.is_valid
    foot = [f for f in g.faces() if f.geom_type == bd.GeomType.PLANE and f.normal_at().Y < -0.999 and abs(f.center().Y - g.bounding_box().min.Y) < 1e-3]
    assert sum(f.area for f in foot) > 15 * 30
    # a 20.0 bar goes in with the live socket clearance, a 20.4 one doesn't
    x = p.rear_split + 7.5
    bar = lambda w: bd.Pos(x, p.oc_rb_y, 0) * bd.Box(14, w, w)
    overlap = lambda w: getattr(g & bar(w), "volume", 0.0)         # nothing in common comes back as None
    assert overlap(20.0) < 1e-3 < overlap(20.4)
