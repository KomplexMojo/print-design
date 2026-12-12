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
    assert a["bedding_bolt_front"][0] - a["bedding_bolt_rear"][0] == pytest.approx(85.1, abs=0.01)   # calipers c-c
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
