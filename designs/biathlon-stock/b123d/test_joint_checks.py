"""Tests for joint_checks.py: every method against a closed-form or hand-worked answer, then the committed config."""
import json
import math
from pathlib import Path

import pytest

import fea_check as F
import joint_checks as J

EI = 69000.0 * 6530.0
STIFF = 1e15


# ------------------------------------------------------------------------------------------------ beam in its socket
def test_rigid_beam_in_a_socket_matches_statics():
    """A rigid peg, embedded L, force V at a lever a past the mouth, linear pressure: q_mouth = V/L (4 + 6a/L),
    q_inner = V/L (2 + 6a/L) the other way (force and moment balance on a straight-line pressure)."""
    V, a, L = 250.0, 300.0, 72.0
    r = J.solve_beam(EI=STIFF, L_socket=L, L_free=0, L_channel=96, k_socket=1000, k_channel=1000, V=V, a=a)
    assert abs(r.p_socket[r.in_socket][-1]) == pytest.approx(V / L * (4 + 6 * a / L), rel=0.03)
    assert abs(r.p_socket[0]) == pytest.approx(V / L * (2 + 6 * a / L), rel=0.03)
    assert r.p_socket[r.in_socket][-1] * r.p_socket[0] < 0


def test_long_socket_matches_hetenyi():
    """Semi-infinite beam on an elastic foundation (Hetenyi): end force V and end moment M0 give
    y0 = 2 V lam / k + 2 M0 lam^2 / k with lam = (k / 4EI)^(1/4)."""
    k, V, a = 1200.0, 100.0, 50.0
    lam = (k / (4 * EI)) ** 0.25
    r = J.solve_beam(EI=EI, L_socket=12 / lam, L_free=0, L_channel=100, k_socket=k, k_channel=1e9, V=V, a=a)
    # the channel is rigid here, so the beam leaves the socket carrying V and V * a at the mouth
    y0 = r.v[r.in_socket][-1]
    assert y0 == pytest.approx(2 * V * lam / k + 2 * V * a * lam ** 2 / k, rel=0.04)


def test_clamped_beam_with_free_length_matches_cantilever():
    """Beam clamped (stiff, no play), a free length Lf, then a rigid part gripped on it: y = V Lf^3/3EI + V a Lf^2/2EI,
    slope = V Lf^2/2EI + V a Lf/EI at the part's face."""
    V, a, Lf = 250.0, 300.0, 40.0
    r = J.solve_beam(EI=EI, L_socket=60, L_free=Lf, L_channel=96, k_socket=1e10, k_channel=1e10, V=V, a=a)
    assert r.body_y == pytest.approx(V * Lf ** 3 / (3 * EI) + V * a * Lf ** 2 / (2 * EI), rel=0.06)
    assert r.body_slope == pytest.approx(V * Lf ** 2 / (2 * EI) + V * a * Lf / EI, rel=0.05)
    assert r.M_max == pytest.approx(V * (a + Lf), rel=0.02)


def test_play_alone_gives_the_geometric_rotation():
    """Rigid beam, stiff walls, tiny load: the slope is the play taken up at both ends, 2 g / L in each length."""
    r = J.solve_beam(EI=1e11, L_socket=72, L_free=0, L_channel=96, k_socket=1e5, k_channel=1e5, V=1.0, a=300,
                     gap_socket=0.1, gap_channel=0.2)
    assert r.converged
    assert r.body_slope == pytest.approx(2 * 0.1 / 72 + 2 * 0.2 / 96, rel=0.03)


@pytest.mark.parametrize("V,a", [(250, 315), (-250, 315), (150, 260), (80, 120)])
def test_reactions_balance_the_load(V, a):
    r = J.solve_beam(EI=EI, L_socket=72, L_free=0, L_channel=96, k_socket=1200, k_channel=900, V=V, a=a,
                     gap_socket=0.1, gap_channel=0.2)
    assert r.converged
    s, ws, wc = r.s, r.w_socket, r.w_channel
    # socket pushes back with -V; its moment about the mouth balances V * a
    assert (r.p_socket * ws).sum() == pytest.approx(V, rel=1e-3)
    assert (r.p_socket * ws * (s - 72)).sum() == pytest.approx(V * a, rel=5e-3)
    assert (r.p_channel * wc).sum() == pytest.approx(-V, rel=1e-3)
    assert abs(r.M_max) >= abs(V * a) * 0.98        # the beam carries at least the moment at the joint face


# ------------------------------------------------------------------------------------------------ aluminium section
def test_corner_stress_adds_both_bending_planes_and_axial():
    sec = dict(I=6530.0, W=653.0, A=169.0)
    assert J.beam_stress(sec, Mz=65300, My=0, N=0) == pytest.approx(100.0)
    assert J.beam_stress(sec, Mz=65300, My=-65300, N=1690) == pytest.approx(210.0)


def test_modelled_section_is_near_the_published_one():
    """The model's bar has no undercut behind the lips, so it is a little heavier than a real 2020 V-slot."""
    A, I = J.polygon_section(J.model_section())
    # hand check: 20 x 20 square less four slots (6.2 x 6, plus the 45 degree mouth 1.5 x 1.5 on both sides)
    assert A == pytest.approx(400 - 4 * (6.2 * 6 + 1.5 * 1.5), rel=1e-6)
    assert 1.0 < I / 6530.0 < 1.6


# ------------------------------------------------------------------------------------------------ screw and T-nut
def test_thread_shear_areas_match_hand_calc():
    """M5 x 0.8, basic sizes: d 5, d2 4.480, D1 4.134. Le 3.2 mm = 4 turns.
    nut thread:   pi * 4 * 5     * (0.4 + (5 - 4.480) tan30)     = 62.832 * 0.7002 = 44.0 mm2
    screw thread: pi * 4 * 4.134 * (0.4 + (4.480 - 4.134) tan30) = 51.950 * 0.5998 = 31.2 mm2"""
    nut, screw = J.thread_shear_areas(5.0, 0.8, 3.2)
    assert nut == pytest.approx(44.0, abs=0.1)
    assert screw == pytest.approx(31.2, abs=0.1)


def test_tnut_engagement_is_the_issue_value():
    """Screw tip 5.0 past the face, 1.8 lip in front of the nut: 3.2 mm of the 4.2 mm nut."""
    assert J.tnut_engagement(tip=5.0, lip=1.8, nut=4.2) == pytest.approx(3.2)
    assert J.tnut_engagement(tip=7.0, lip=1.8, nut=4.2) == pytest.approx(4.2)      # never more than the nut
    assert J.tnut_engagement(tip=1.0, lip=1.8, nut=4.2) == 0.0


def test_plain_lip_matches_cantilever_formula():
    """Constant 1.8 mm lip, throat 6.2, cavity 11, nut 10 x 15: load F/2 per lip spread over 3.1 to 5.0 from the
    centre, root at 5.5, so the arm is 1.45 mm. Root section 15 x 1.8 (no spreading): W = 8.1 mm3.
    F at 110 MPa = 2 * 110 * 8.1 / 1.45 = 1229 N."""
    f = J.lip_capacity(throat=6.2, mouth=6.2, cavity=11.0, lip=1.8, nut_w=10.0, nut_l=15.0, Rp02=110.0, spread=False)
    assert f == pytest.approx(1229, rel=0.01)


def test_v_mouth_makes_the_lip_weaker_or_equal():
    kw = dict(throat=6.2, cavity=11.0, lip=1.8, nut_w=10.0, nut_l=15.0, Rp02=110.0)
    assert J.lip_capacity(mouth=9.2, **kw) <= J.lip_capacity(mouth=6.2, **kw) + 1e-6


def test_clamp_force_torque_and_head_bearing():
    # F = T / (K d): 1 N m, K 0.2, d 5 mm = 1000 N
    assert J.clamp_force(1.0, 0.2, 5.0) == pytest.approx(1000.0)
    # ring 8.5 / 5.5 = 32.99 mm2
    assert J.ring_area(8.5, 5.5) == pytest.approx(32.99, abs=0.01)


def test_slip_hand_case():
    """4 screws, 500 N kept clamp each, mu 0.2: the printed wall holds 400 N on the beam's face, and the nuts on the
    lips hold 400 N more once the 0.25 mm hole play is used up."""
    s = J.slip(n=4, clamp=500.0, mu_face=0.2, mu_nut=0.2, axial=200.0)
    assert s["first_slip_N"] == pytest.approx(400)
    assert s["slide_off_N"] == pytest.approx(800)
    assert s["sf_first_slip"] == pytest.approx(2.0)
    assert s["sf_slide_off"] == pytest.approx(4.0)


def test_drop_height_from_energy():
    """100 N gives 1 mm: U = 50 N mm at SF 5, so 1250 N mm at SF 1; 4 kg (39.24 N): 31.9 mm. SF 2 needs a quarter."""
    h1 = J.drop_height(force=100.0, disp=1.0, sf=5.0, mass=4.0)
    assert h1 == pytest.approx(1250 / (4 * 9.81), rel=1e-6)
    assert J.drop_height(force=100.0, disp=1.0, sf=5.0, mass=4.0, target_sf=2.0) == pytest.approx(h1 / 4)
    # and the same height back through the impact formula reaches the allowable force
    assert J.drop_force(height=h1, stiffness=100.0, mass=4.0) == pytest.approx(500.0, rel=0.1)


# ------------------------------------------------------------------------------------------------ dovetail
def test_dovetail_neck_hand_calc():
    """Side force 150 N, 22 mm below the neck; neck 12 wide, 48 long, one 5.5 hole: W = (48 - 5.5) 12^2 / 6 = 1020
    mm3, M = 3300 N mm, bending 3.24 MPa."""
    r = J.dovetail(side=150.0, pull=0.0, arm=22.0, neck_w=12.0, length=48.0, hole=5.5, tail_h=4.0, mount_w=32.0)
    assert r["neck_bending_MPa"] == pytest.approx(3300 / 1020, rel=1e-3)
    # the block rocks on the mount's edge 16 mm out: the tail pulls 3300 / 16 = 206 N, a direct 0.40 MPa on the neck
    assert r["tail_pull_N"] == pytest.approx(206.25)


# ------------------------------------------------------------------------------------------------ config on the build
def test_every_joint_case_evaluates_on_the_committed_build():
    build = Path(__file__).parent / "out" / "b1"
    if not (build / "params.json").exists():
        pytest.skip("no out/b1 build")
    cfg, P = F.load_config(), F.Params(build)
    r = J.run(cfg, P, "PAHT-CF")
    assert set(r["systems"]) == set(cfg["joints"]["systems"])
    for name, s in r["systems"].items():
        assert s["why"] and s["converged"], name
        assert s["beam_sf"] > 0 and math.isfinite(s["beam_MPa"]), name
    assert set(r["fasteners"]) == set(cfg["joints"]["fasteners"])
    json.dumps(r)                                    # plain numbers only
    # the known issue value comes out of the model's own sizes
    assert r["tnut"]["engagement_mm"] == pytest.approx(3.2)


def test_weaker_beam_or_bigger_load_lowers_the_factor():
    build = Path(__file__).parent / "out" / "b1"
    cfg, P = F.load_config(), F.Params(build)
    base = J.run(cfg, P, "PAHT-CF")["systems"]["butt_hook_proof"]["beam_sf"]
    import copy
    weak = copy.deepcopy(cfg)
    weak["joints"]["beam"]["Rp02"] /= 2
    assert J.run(weak, P, "PAHT-CF")["systems"]["butt_hook_proof"]["beam_sf"] == pytest.approx(base / 2, abs=0.0076)     # both are rounded to 0.01
    big = copy.deepcopy(cfg)
    big["joints"]["systems"]["butt_hook_proof"]["force"] = [0, 500, 0]
    assert J.run(big, P, "PAHT-CF")["systems"]["butt_hook_proof"]["beam_sf"] < base * 0.55


def test_proof_prediction_adds_part_beam_and_play():
    """250 N moving 2 mm stores 250 N mm. Part 2.0 + beam and walls (4.0 - 1.2) + play 1.2 = 6.0; softest walls 4.6."""
    cfg = {"joints": {"proof": {"a": dict(case="c", system="s", why="w")}}}
    cases = {"c": {"force_N": [0, -250, 0], "energy_Nmm": 250.0, "safety_factor": 3.0}}
    systems = {"s": {"move_mm": 4.0, "move_max_mm": 4.6, "of_which_play_mm": 1.2, "beam_sf": 0.9}}
    r = J.proof(cfg, cases, systems)["a"]
    assert (r["part_flex_mm"], r["total_tight_mm"], r["total_loose_mm"]) == (2.0, 4.8, 6.6)
    assert r["beam_past_yield"]


def test_catalogue_section_modulus_against_the_cad_bar():
    """The bar in the build, cut across, has W = 875 mm3, but it is drawn without the cavity behind the lips. Cut that in
    (11 wide, 1.8 to 6 deep, floor corners at 45 degrees) and W drops to about 704 at 0.47 kg/m. The catalogue value used
    must sit just under that, never above it."""
    import trimesh
    from shapely.affinity import rotate, translate
    from shapely.geometry import Polygon
    f = Path(__file__).parent / "out" / "b1" / "hardware" / "hardware_beams_01.stl"
    if not f.exists():
        pytest.skip("no out/b1 build")

    def modulus(g):
        ring = lambda r: J.polygon_section(list(r.coords)[:-1])[1]
        return (ring(g.exterior) - sum(ring(r) for r in g.interiors)) / 10
    cut, _ = trimesh.load(f).section([1, 0, 0], [300, 0, 0]).to_2D()
    g = max(cut.polygons_full, key=lambda q: q.area)
    g = translate(g, -g.centroid.x, -g.centroid.y)
    cad = modulus(g)
    slot = Polygon([(-5.5, 8.2), (5.5, 8.2), (5.5, 6.6), (2.9, 4), (-2.9, 4), (-5.5, 6.6)])
    for k in range(4):
        g = g.difference(rotate(slot, 90 * k, origin=(0, 0)))
    real, used = modulus(g), F.load_config()["joints"]["beam"]["W"]
    assert cad == pytest.approx(875, abs=5)
    assert real == pytest.approx(704, abs=5)
    assert g.area * 2.7e-3 == pytest.approx(0.456, rel=0.05)      # kg/m, the catalogue weight in weight.json
    assert 0.85 * real < used <= real


def test_the_gate_uses_the_softest_temper_the_bar_could_be():
    """The bar's temper is not known, so the gated yield must be the lowest of the listed ones, with a source."""
    bm = F.load_config()["joints"]["beam"]
    assert bm["Rp02"] <= 65 and bm["Rp02"] < bm["Rp02_T5"] < bm["Rp02_T6"]
    assert "T4" in bm["Rp02_source"] and "data sheet" in bm["Rp02_source"]
    r = J.run(F.load_config(), F.Params(Path(__file__).parent / "out" / "b1"), "PAHT-CF")
    s = r["systems"]["butt_hook_proof"]
    # hand: 250 N x 310.1 mm / 653 mm3 = 118.7 MPa; 65 / 118.7 = 0.55
    assert s["beam_sf"] == pytest.approx(0.55, abs=0.01) and s["beam_sf"] < s["beam_sf_T5"] < s["beam_sf_T6"]


def test_torque_limit_counts_the_slot_lips_too():
    """Tightening pulls the T-nut on the lips as hard as it presses the head on the print; the weaker sets the limit.
    T = K d F / SF: with lips at 867 N, 0.2 x 5 mm x 867 / 2 = 0.43 N m."""
    import copy
    cfg = F.load_config()
    mat = cfg["materials"]["PAHT-CF"]
    t = J.tnut(cfg, mat)
    assert t["torque_limited_by"] == "the slot lips"
    assert t["max_torque_Nm"] == pytest.approx(0.2 * 5 * t["capacity_N"]["slot_lips"] / 2 / 1000, abs=0.006)
    strong = copy.deepcopy(cfg)
    strong["joints"]["beam"]["Rp02"] = 500
    assert J.tnut(strong, mat)["torque_limited_by"] == "the print under the head"
