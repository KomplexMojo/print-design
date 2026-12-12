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
         }
LEGACY = ("oc_pin_", "oc_pf_x", "oc_pr", "oc_nut_", "chk_oc_pin", "chk_oc_pr", "chk_oc_pf")


def test_params_match_oc8_reference():
    p = SP.from_export(EXPORT)
    bad = [d for d in p.check_against(EXPORT / "params.json")
           if d[0] not in KNOWN and not d[0].startswith(LEGACY)]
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
