"""Fast checks for the build123d sample (no rebuild): parameter parity with the oc8 reference export, and the
committed STEP's measured features. Run: python3 -m pytest test_b123d.py"""
import math
from pathlib import Path

import pytest

import stock_params_eval as SP

HERE = Path(__file__).parent
EXPORT = HERE.parent / "exports" / "oc8"
STEP = HERE / "out" / "oc8" / "main_body.step"

# Known, explained differences between design_params.py today and the oc8 reference (see README).
KNOWN = {"act_rel_depth", "block_ramp", "rel_scoop_r", "grip_sc_x0",       # PR 54 6cb70ee, PR 55
         "top_hook_fall", "chk_comb_flat",                                     # PR 55 D6 (derived fall 35)
         "act_cbore", "act_cbore_d", "act_pillar_len", "belly_ramp", "chk_bolt_clamp", "chk_flare_bolts",  # washer, 2026-12-10
         "chk_head_action", "chk_ramp_bolt", "chk_rel_bolt", "chk_sweep_bolt", "grip_front_x", "trigger_slot_x0",  # grip fwd
         "blk_heel_x", "chk_trig_front", "finger_hole_x1", "guard_front_x", "guard_rake", "rel_front_x",
         "sweep_len",                                                          # factory opening X 27, 2026-12-11
         "trigger_slot_width", "chk_trig_rear", "chk_trig_pocket",            # trigger slot card A, 2026-12-13
         "action_front", "chk_pillar_front", "chk_oc_fb_action",   # action front 133, 2026-12-14
         "act_key_w", "act_key_x", "act_screw_front_x", "chk_key_pillar", "chk_mag_key",   # gauge frame, 2026-12-14
         "chk_butt_windows", "chk_fork_post", "chk_round_window", "chk_fork_drop_comb",  # range sweep: gated to the butt they belong to
         "mag_slot_r", "oc_mag_lead", "chk_grip_sc_flute", "mnub_proud", "chk_mark_wall",  # mag slots to caliper size, 2026-12-15
         "mag_slot_len", "mag_slot_h", "chk_oc_mag_floor", "chk_oc_mag_outer", "chk_slots_handstop", "mark_x1",
         }
# Accepted differences pinned to their value: a further change to one of these fails again (#103).
ACCEPTED = {
    "act_pillar_id": 8.0,      # fef316a, 2026-12-13: Amazon.ca has no 10 x 7 tube, Darren picked 10 x 8 (bought part only)
    "chk_pillar_bolt": 1.5,    # follows act_pillar_id: 8 - 6 mm bolt - 0.5 mm (was 0.5)
    "bcp_reach": 32.5,         # 96b0f1a, 2026-12-15, test print 1: cords would not pass, 10 mm channel replaced the
                               # 9.5 mm hole in the reach, tail 4 -> 3.5 mm so it stays put (was 32.75)
    "bcp_tail": 3.5,           # 96b0f1a (was 4)
    "chk_bcp_wall": 0.75,      # 96b0f1a: margin over the 2 mm wall, clamp bolt to cord channel (was 1.0)
    "chk_fork_bungee_win": 0.5,  # follows bcp_reach (was 0.25)
    "oc_rib_w": 5.8, "oc_rib_tip": 2.8, "oc_slot_d": 6.1,   # r70, Darren's T-slot drawing 2027-01-01 (were 8.8, 5.8, 6.0)
}
# r69 (Darren 2026-12-30, #132): the joint, the hook's root and what follows from them, pinned to four decimals
SOLID_BAR = {} if not SP.BP.SOLID_BAR else {
                 "butt_flare_x": -208.0, "chk_fork_bar_under": 12.7951, "chk_fork_bungee_under": 4.032, "chk_fork_core":
                 47.7832, "chk_fork_strap_wall": 5.3357, "chk_fork_strap_win": 34.0, "chk_oc_hr_split": 36.0,
                 "chk_oc_r2_seat": 2.8727, "chk_oc_r3_seat": 0.7964, "chk_oc_rb_bond": 27.0, "chk_strap_hole_low": 15.0,
                 "chk_strap_hole_win": 26.0, "fork_arm_r": 166.075, "fork_core_y": -70.1, "fork_cx": -213.0357, "fork_cy":
                 -233.9714, "fork_hook_x": -370.0962, "fork_hook_y": -180.0, "fork_nx": 0.1624, "fork_tip_y": -62.7986,
                 "fork_ul": 111.4792, "fork_win_low_x": -356.1081, "fork_win_r": 186.075, "hook_thickness": 5.0, "oc_hr_x":
                 -111.5, "oc_pad_x1": -175.0, "oc_r1_x": -172.0, "rear_split": -155.0, "rs_low_slope": 0.4415, "rs_strut_c":
                 18.5111, "rs_web_v": 13.1175, "rs_win_low_x": -320.5309, "strap_hole_x": -375.0962, "strap_hole_y": -157.0}
LEGACY = ("oc_v_w", "oc_pin_", "oc_pf_x", "oc_pr", "oc_nut_", "chk_oc_pin", "chk_oc_pr", "chk_oc_pf")


def test_params_match_oc8_reference():
    p = SP.from_export(EXPORT)
    bad = [d for d in p.check_against(EXPORT / "params.json")
           if d[0] not in KNOWN and not d[0].startswith(LEGACY)
           and not (d[0] in ACCEPTED and math.isclose(d[1], ACCEPTED[d[0]], abs_tol=1e-9))
           and not (d[0] in SOLID_BAR and round(d[1], 4) == SOLID_BAR[d[0]])]
    assert not bad, bad


def test_action_interface_values():
    p = SP.from_export(EXPORT)
    assert math.isclose(p.act_bed_w, 30.19, abs_tol=1e-9)
    assert math.isclose(p.act_screw_hole_d, 6.92, abs_tol=1e-9)


@pytest.fixture(scope="module")
def heart():
    import build123d as bd
    s = bd.import_step(str(STEP))
    return s if isinstance(s, bd.Solid) else s.solids()[0]


def test_step_solid(heart):
    from build import exact_volume
    assert heart.is_valid
    assert abs(exact_volume(heart) - 890531.0) < 5
    bb = heart.bounding_box()
    assert (round(bb.min.X, 2), round(bb.max.X, 2)) == (-140, 215)
    assert (round(bb.min.Z, 2), round(bb.max.Z, 2)) == (-25, 25)


@pytest.mark.parametrize("x", [120.5, 35.4])
def test_pillar_bores(heart, x):
    """Pillar bores Ø10.2 at the measured action bolt X positions (85.1 apart)."""
    import build123d as bd
    circ = [e for e in heart.edges() if e.geom_type == bd.GeomType.CIRCLE and abs(e.radius - 5.1) < 1e-6]
    assert any(abs(e.arc_center.X - x) < 1e-3 and abs(e.arc_center.Z) < 1e-3 for e in circ)


def test_shaded_image(tmp_path):
    """render.py --image draws a shaded, shadowed picture (smoke test on a box, no STEP needed)."""
    import numpy as np
    import trimesh
    from PIL import Image
    import render
    box = trimesh.creation.box((300.0, 40.0, 30.0)).smooth_shaded
    out = render.shaded_image([(box, (0.8, 0.78, 0.71), render.PRINT_SPEC)], tmp_path / "box.png", 22, -128, width=200)
    a = np.asarray(Image.open(out), float)
    assert a.shape[1] == 200 and a.std() > 10        # not blank


# ---- stock builder phase 1: a fit record drives the build (no rebuild here)
FIT = HERE / "samples" / "fit-sample.json"


def _fit(tmp_path, **changes):
    import json
    doc = json.loads(FIT.read_text())
    doc["measurements"]["AA"]["value"] = changes.pop("AA", 372)
    cad = doc.setdefault("cad_parameters", {})
    for k, v in changes.items():
        cad[k] = {"value": v}
    f = tmp_path / "fit.json"
    f.write_text(json.dumps(doc))
    return f


def test_fit_record_wins_over_prototype_rows(tmp_path):
    p = SP.from_fit(_fit(tmp_path, AA=372))
    assert p.m_AA == 372 and p.lop == 372       # params.py pins m_AA 355 (Darren's prototype); the record wins


def test_fit_choices_drive_variants(tmp_path):
    import json
    f = _fit(tmp_path, standing_block_type="slab", butt_type="skeleton", sling_type="anschutz", mag_side="right")
    p = SP.from_fit(f)
    assert (p.standing_block_type, p.butt_type, p.sling_type, p.mag_side) == (1, 1, 2, 1)
    assert p.block_drop == 28 and p.blk_saddle_sag == 0          # the slab preset rows come with it
    ch = SP.fit_choices(json.loads(f.read_text()))
    assert ch["butt_type"][1].startswith("fit record")


def test_fit_choices_default_when_missing(tmp_path):
    p = SP.from_fit(_fit(tmp_path))
    assert p.standing_block_type == SP.BP.STANDING_BLOCK_TYPE and p.butt_type == SP.BP.BUTT_TYPE
    assert p.mag_side == -p.face_side                             # away from the face


def test_fit_marking_and_serial(tmp_path):
    import json
    import stock
    doc = json.loads(_fit(tmp_path).read_text())
    doc["client"]["name"], doc["client"]["club_nation"] = "Test  Athlete", "XYZ"
    assert SP.fit_marking(doc) == ("Test Athlete", "XYZ")
    f = tmp_path / "named.json"
    f.write_text(json.dumps(doc))
    a = stock.serial(SP.from_fit(f), "Test Athlete", "XYZ", "r66")
    b = stock.serial(SP.from_fit(_fit(tmp_path, AA=373)), "Test Athlete", "XYZ", "r66")
    assert a.startswith("R66-") and a != b                        # any fitted change gives a new serial / folder
