"""The solid rear bar of r69 (#132): its geometry, its own numbers in the strength check, and r68 still a switch away."""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

import design_params as DP
import fea_check as F
import joint_checks as J
import stock_params_eval as SP

HERE = Path(__file__).parent
B1 = HERE / "out" / "b1"
OC8 = HERE.parent / "exports" / "oc8"


class Fake:
    """Parameter values without a build."""

    def __init__(self, values):
        self.values = values
        self.ev = lambda x, _f=F.Params.ev: _f(self, x)


def p69():
    p = SP.from_export(OC8)
    return Fake({n: p[n] for n in p.rows})


def p68():
    return Fake({k: v for k, v in dict(p69().values, rear_split=-140.0, oc_hr_x=-104.0, oc_r1_x=-157.0).items() if not k.startswith("oc_rb_tap")})


# ---- the bar itself
def test_bar_section_is_the_yamls():
    assert DP.SOLID_BAR
    s = F.load_config()["joints"]["solid_bar"]
    assert (s["A"], s["I"], s["W"]) == (400, 13333, 1333)            # 20^2, 20^4 / 12, 20^3 / 6
    assert s["bearing_w"] == 20.0 and s["mouth"] == 0.0


def test_bar_holes_meet_their_screws_and_stay_apart():
    import parts as PA
    p = SP.from_export(OC8)
    holes = PA.tapped_holes(p)
    assert len(holes) == 7                                           # R1 both sides, R2, R3; two in the main body; the grip's
    ys, zs = {x for a, x, _ in holes if a == "y"}, {x for a, x, _ in holes if a == "z"}
    for x in ys | zs:
        assert p.oc_rb_x0 + 5 < x < p.oc_rb_x1 - 5
        assert abs(x - p.rear_split) >= 10 + p.chk_oc_tap_joint - 1e-9
    assert min(abs(a - b) for a in ys for b in zs) >= p.oc_rb_tap_d + 3
    b = PA.solid_bar(p)
    gone = 2 * math.pi * 2.1 ** 2 * 20 + 3 * math.pi * 2.1 ** 2 * 10
    assert b.is_valid and b.volume == pytest.approx(168 * 400 - gone, rel=2e-3)


def test_r68_is_one_switch_away():
    """SOLID_BAR=0 gives r68's rows: the joint at -140, the old hook, no threads in the bar."""
    code = ("import stock_params_eval as S, design_params as D, json; from pathlib import Path; p = S.from_export(Path('../exports/oc8'));"
            "print(json.dumps([D.BUILD_REVISION, D.STOCK_REVISION, p.rear_split, p.hook_thickness, p.fork_hook_y, p.strap_hole_y, 'oc_rb_tap_d' in p.rows, p.chk_rear_plate]))")
    env = {k: v for k, v in os.environ.items() if k not in ("STOCK_REVISION", "OPTION_D")}
    old = json.loads(subprocess.run([sys.executable, "-c", code], cwd=HERE, env=dict(env, SOLID_BAR="0"), capture_output=True, text=True, check=True).stdout)
    assert old[:7] == ["r68", "r68", -140.0, 30.0, -158.0, -143.0, False]
    new = json.loads(subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env, capture_output=True, text=True, check=True).stdout)
    assert new[:7] == ["r70", "r70", -155.0, 5.0, -180.0, -157.0, True]
    assert new[7] == old[7]                                          # the length of pull it takes is r68's


def test_only_the_approved_rows_change():
    p = SP.from_export(OC8)
    changed = {r[0] for r in DP.SOLID_BAR_ROWS}
    assert changed == {"rear_split", "oc_rb_tap_d", "oc_rb_tap_depth", "hook_root_drop", "hook_thickness", "fork_hook_y", "fork_core_y", "strap_hole_x",
                       "strap_hole_y", "chk_strap_hole_low", "chk_fork_arm_sweep", "chk_rear_plate", "chk_oc_tap_cross", "chk_oc_tap_joint"}
    assert not any("fit" in n for n in changed)
    assert all(p[n] >= 0 for n in changed if n.startswith("chk_"))


def test_the_fit_range_is_r68s():
    """Each measurement's range as r68 had it (fit_range.py --envelope with SOLID_BAR=0): no fit lost, none let in unchecked."""
    import fit_range
    env = fit_range.envelope()
    for k, (lo, hi) in {"G": (40, 180), "J": (55, 85), "M": (33, 46), "P": (17, 51), "AA": (349, 369), "AG": (345, 363),
                        "AH": (387, 411), "AI": (30, 500)}.items():
        assert env[k] == (lo, hi), k


def test_both_sides_get_the_better_rounded_half():
    import build123d as bd
    import kernel as K
    import parts as PA
    from types import SimpleNamespace
    R = K.Rounder()
    b = bd.Box(30, 20, 10)
    top = [e for e in b.edges() if abs(K.mid(e).Z - 5) < 1e-6 and K.mid(e).X > 14]
    lop = b.fillet(2, top)
    out = PA.same_both_sides(SimpleNamespace(cast_z=0.0), R, lop)
    assert out.is_valid and out.volume == pytest.approx(b.volume - 2 * (b.volume - lop.volume), rel=1e-6)
    assert R.notes and not R.square
    assert PA.same_both_sides(SimpleNamespace(cast_z=0.0), R, b) is b            # already the same
    assert PA.same_both_sides(SimpleNamespace(cast_z=1.0), R, lop) is lop        # a cast-off butt isn't symmetric


# ---- the strength check knows which bar is where
def test_each_end_gets_its_own_bar():
    cfg = F.load_config()
    slotted, solid = cfg["joints"]["beam"], cfg["joints"]["solid_bar"]
    assert J.bar_of(cfg, p69(), "front") == slotted and J.bar_of(cfg, p68(), "rear") == slotted
    new = J.bar_of(cfg, p69(), "rear")
    assert new["W"] == solid["W"] and new["Rp02"] == 240 and new["E"] == slotted["E"] and new["threaded"]


def test_solid_bar_stress_by_hand():
    """250 N, 295 mm behind the joint face, on 1333 mm3: 55.4 MPa, SF 4.3 at 240 MPa."""
    r = J.run(F.load_config(), p69(), "PAHT-CF")["systems"]["hook_tip_hang"]
    assert r["beam_MPa"] == pytest.approx(250 * 295.1 / 1333, rel=0.01)
    assert r["beam_sf"] == pytest.approx(240 / r["beam_MPa"], abs=0.02)


def test_r68_layout_still_fails_at_the_hook_with_a_t6_bar():
    """The slotted rear beam gave 0.92 as 6063-T5. With the spec sheet's 6063-T6 (r70) it is 1.47, still below 2: the solid rear bar stays."""
    r = J.run(F.load_config(), p68(), "PAHT-CF")
    assert r["systems"]["hook_tip_hang"]["beam_sf"] == 1.47 and r["slip"]["rear_main_body"]["sf"] == 1.81
    assert "stop" not in r["slip"]["rear_main_body"]


def test_thread_in_the_bar_by_hand():
    """5 mm of screw in the bar, 0.8 lost to the chamfers: 4.2 mm. Shear on the bar's side pi 5 x (4.2 / 0.8) x 0.7 = 57.7 mm2 at
    0.6 x 260 MPa: 9.0 kN. The screw's shank gives way first."""
    cfg = F.load_config()
    t = J.tapped(cfg, cfg["materials"]["PAHT-CF"], J.bar_of(cfg, p69(), "rear"))
    assert t["counted_mm"] == 4.2 and t["capacity_N"]["bar_thread"] == pytest.approx(9005, rel=0.01)
    assert t["weakest"] == "screw_shank"


def test_screws_stop_the_slide_by_hand():
    # 100 N on one M5 in a 7 mm wall: 100 / 35 = 2.857 MPa; bending 100 x 3.6 mm on a 4.134 mm core: 51.9 MPa
    r = J.screw_stop(100.0, 1, 5.0, 0.8, 7.0, 0.1, 70.0, 450.0)
    assert r["bearing_MPa"] == pytest.approx(2.857, rel=1e-3)
    assert r["bending_MPa"] == pytest.approx(360.0 / (math.pi * 4.134 ** 3 / 32), rel=1e-3)
    assert r["sf"] == pytest.approx(min(70 / r["bearing_MPa"], 450 / r["bending_MPa"]))


def test_threaded_bar_slides_on_one_face_then_stops():
    """No nuts behind lips: friction only on the print's face, 2 screws x 500 N x 0.2 = 200 N against 221 N. The screws, now
    fixed in the bar, take the rest; if one takes it all it still has to pass."""
    g = J.run(F.load_config(), p69(), "PAHT-CF")["slip"]["rear_main_body"]
    assert g["slide_off_N"] == 200 and g["sf_first_slip"] == 0.9
    assert g["stop"]["sf_all"] == pytest.approx(8.0, abs=0.1) and g["stop"]["sf_one"] == pytest.approx(4.0, abs=0.1)
    assert g["sf"] == g["stop"]["sf_one"] and g["pass"]


def test_joints_that_held_on_paper_reach_the_gate():
    r = J.run(F.load_config(), p69(), "PAHT-CF")
    for k, s in r["systems"].items():
        assert s["pass"] or s["joint"] == "front", k               # the front bar is #132's "not in this issue"


# ---- the two test prints
def test_layer_bar_breaks_where_the_formula_says():
    import build123d as bd
    import rear_bar as Q
    a, s = Q.ARM, Q.layer_bar()
    assert s.is_valid and len(s.solids()) == 1

    def section(z):
        b = (s & bd.Pos(0, 0, z) * bd.Box(200, 200, 0.02)).bounding_box().size
        return b.X, b.Y
    assert section(a["neck_z"] + 1) == pytest.approx((a["w"], a["h"]), abs=0.05)
    for z in range(11, int(a["neck_z"])):                            # thicker below the neck: the neck carries the most stress
        w, h = section(z)
        assert (a["hole_z"] - z) / (w * h * h) <= Q.arm_length() / (a["w"] * a["h"] ** 2) * 1.02, z      # tangent run-out
    assert Q.layer_stress(Q.load_kg(18.0) * Q.G) == pytest.approx(18.0)
    assert Q.layer_stress(Q.G) == pytest.approx(5.4, abs=0.05)         # the guide's MPa per kilogram
    assert Q.load_kg(18.0) == pytest.approx(3.3, abs=0.05) and Q.load_kg(35.0) == pytest.approx(6.5, abs=0.05)


def test_mouth_gauge_is_the_real_socket_and_stands_flat():
    import build123d as bd
    import rear_bar as Q
    p = SP.from_export(OC8)
    g = Q.mouth_gauge(bd.import_step(str(B1 / "main_body.step")).solids()[0], p)
    assert g.is_valid
    low = g.bounding_box().min.Y
    assert sum(f.area for f in g.faces() if f.geom_type == bd.GeomType.PLANE and abs(f.center().Y - low) < 1e-3) > 15 * 30
    overlap = lambda w: getattr(g & bd.Pos(p.rear_split + 7.5, p.oc_rb_y, 0) * bd.Box(14, w, w), "volume", 0.0)
    assert overlap(20.0) < 1e-3 < overlap(20.4)                        # a 20.0 bar goes in, a 20.4 one doesn't


def test_spare_rounds_all_sit_at_the_same_height():
    """The skin beside every bore's mouth is the comb's own side, 12.5 mm from the centre: nothing of the flare is left there."""
    import numpy as np
    import trimesh
    m, v = trimesh.load(B1 / "rear_stock.stl"), F.Params(B1).values
    side = 1 if v["round_side"] > 0 else -1
    for i in range(6):
        x = v["round_x0"] - 10 * i
        pts = np.array([[x + dx, v["round_y0"] + dy, 40.0 * side] for dx, dy in ((4.0, 0), (0, 3.6), (0, -3.6))])
        loc, _, _ = m.ray.intersects_location(pts, np.tile([0, 0, -side], (3, 1)), multiple_hits=False)
        assert len(loc) == 3 and np.abs(loc[:, 2]).max() <= v["butt_w"] / 2 + 0.03, i + 1
