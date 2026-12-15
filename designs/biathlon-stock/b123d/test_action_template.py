"""Action template (action_template.py): the template picks by action_type, its anchors follow the measured preset,
its keep-solid zones are solid in the built main body, and the fit cradle carries its pins and recoil bar.

    python3 -m pytest -q test_action_template.py        (zones and cradle read out/b1; skipped if it is not built)
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import action_template as AT  # noqa: E402
import stock  # noqa: E402

B1 = HERE / "out" / "b1"


@pytest.fixture(scope="module")
def p():
    return stock.load_params(stock.SP.STOCK / "exports" / "oc8", None, False)[0]


def test_template_picked_by_action_type(p):
    t = AT.template_for(p)
    assert isinstance(t, AT.Anschutz1827F) and t.measured
    with pytest.raises(ValueError, match="phase 4"):
        AT.template_for(p.override(action_type="2"))


def test_anchors_follow_the_preset(p):
    a = AT.template_for(p).anchors()
    assert a["bedding_bolt_front"][0] - a["bedding_bolt_rear"][0] == pytest.approx(85.31, abs=0.01)   # calipers + gauge frame c-c (2026-12-14)
    assert a["action_rear"][0] < a["trigger_slot_rear"][0] < a["trigger_blade"][0] < a["bedding_bolt_rear"][0]
    assert a["bedding_bolt_rear"][0] < a["recoil_key"][0] < a["mag_well_rear"][0] < a["mag_well_front"][0]
    assert a["mag_well_front"][0] < a["bedding_bolt_front"][0] < a["action_front"][0]
    assert a["bolt_travel_end"][0] == pytest.approx(p.action_rear - p.act_bolt_travel)


@pytest.mark.skipif(not (B1 / "main_body.step").exists(), reason="out/b1 not built")
def test_keep_solid_zones_are_solid(p):
    import build123d as bd
    m = bd.import_step(str(B1 / "main_body.step")).solids()[0]
    for name, z in AT.template_for(p).keep_solid():
        assert z.volume > 50, name
        assert (z - m).volume < 1.0, f"keep-solid zone {name} is cut into"


@pytest.mark.skipif(not (B1 / "fit" / "fit_cradle.step").exists(), reason="fit cradle not built")
def test_fit_cradle(p):
    import build123d as bd
    c = bd.import_step(str(B1 / "fit" / "fit_cradle.step")).solids()
    assert len(c) == 1 and c[0].is_valid
    c = c[0]
    r = p.act_bed_r
    for x in (p.act_screw_front_x, p.act_screw_rear_x):       # bedding pins stand in the bed
        assert c.is_inside(bd.Vector(x, -r + p.fitc_pin_h / 2, 0)), f"no pin at X {x}"
    kx = p.act_key_x + p.act_key_w / 2                          # recoil bar where the steel key sits
    assert c.is_inside(bd.Vector(kx, -r + p.fitc_key_proud - 0.5, 0))
    assert not c.is_inside(bd.Vector(kx + p.act_key_w, -r + 1, 0))          # bed clear beside it
    assert not c.is_inside(bd.Vector((p.mag_well_x0 + p.mag_well_x1) / 2, -40, 0))   # magazine well open
    bb = c.bounding_box()
    assert bb.max.Y <= p.stock_top_y + 1e-3 and bb.size.X <= 336 and bb.size.Z <= 316


def test_anchor_rows_drive_the_generic_parts(p):
    """Phase 2: the block, beams, guard leg and spare mags hang off the template's anchor rows, not act_* directly."""
    rows = p.rows
    for name, anchor in (("oc_fb_x0", "anc_action_front_x"), ("oc_rb_x1", "anc_trig_nose_x"), ("blk_front_x", "anc_mag_drop_x"),
                         ("blk_rear_x", "anc_trig_slot_front_x"), ("blk_dip_x", "anc_mag_release_x"),
                         ("guard_front_x", "anc_trig_open_front_x"), ("mag_holder_start", "anc_spare_mags_x")):
        assert anchor in rows[name][1], name
    moved = p.override(anc_mag_drop_x="85 mm", anc_spare_mags_x="262 mm", anc_action_front_x=f"{p.anc_action_front_x + 10} mm")
    assert moved.blk_front_x == pytest.approx(p.blk_front_x + 10)
    assert moved.mag_holder_start == pytest.approx(p.mag_holder_start + 10)
    assert moved.oc_fb_x0 == pytest.approx(p.oc_fb_x0 + 10)
    a = AT.template_for(p).anchors()
    assert a["mag_drop"][0] == pytest.approx(p.blk_front_x + 2) and a["spare_mags"][0] == pytest.approx(p.mag_holder_start)


def test_barrel_profile_floats(p):
    """Phase 3: the channel is the largest measured barrel station plus the free-float gap (1827F: Ø28)."""
    prof = AT.template_for(p).barrel_profile()
    assert prof[0][0] == pytest.approx(p.action_front) and prof[0][2] == pytest.approx(24.2)
    assert all(d / 2 + p.brl_float_min <= p.barrel_r + 1e-9 for _, _, d in prof)
    assert p.barrel_r == pytest.approx(14.0)


@pytest.mark.skipif(not (B1 / "standing_block.step").exists(), reason="out/b1 not built")
def test_envelope_catches_a_block_under_the_magazine(p):
    """The clash gate's envelope: the block as built clears the magazine's drop path; 5 mm further forward it does not."""
    import build123d as bd
    import clash_check as C
    env = dict(AT.template_for(p).envelope())
    blk = bd.import_step(str(B1 / "standing_block.step")).solids()[0]
    assert C._overlap(env["magazine_drop"], blk)[0] == 0
    assert C._overlap(env["magazine_drop"], bd.Pos(5, 0, 0) * blk)[0] > 100
