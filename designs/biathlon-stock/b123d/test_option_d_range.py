"""Issue #108: a front harness far forward (AH above 419) leaves the nose panel narrower than its two corner rounds."""
import json

import pytest

import design_params as DP
import fit_range
import kernel as K
import parts as PA
import stock_params_eval as SP
import sweep


def _params(tmp_path, hand="left", **m):
    f = tmp_path / "fit.json"
    f.write_text(json.dumps(sweep.record(hand, **m)))
    assert fit_range.problems(f) == []                   # the fit app and builder accept this record
    return SP.from_fit(f)


def _nose_width(p):
    s = DP.OPTION_D_PANELS["fore_nose"]
    return p.ev(s["x1"]) - p.ev(s["x0"])


def _panels(p):
    """The forestock's panels cut into a plain block (seconds, not a whole build)."""
    R = K.Rounder()
    blank = K.one(K.box(p.front_split, p.forend_tip, -60, 0, -p.body_width / 2, p.body_width / 2))
    return blank, PA.option_d_panels(p, R, blank, "forestock"), R


@pytest.mark.parametrize("hand", ["left", "right"])
@pytest.mark.parametrize("ah", [419.5, 420, 424])
def test_nose_too_short_for_its_panel_stays_solid(tmp_path, hand, ah):
    p = _params(tmp_path, hand, AG=363, AH=ah)
    blank, f, R = _panels(p)
    assert f.is_valid and f.volume < blank.volume        # the side panel is still cut
    nose = K.box(p.harness_front_position + 20, p.forend_tip, -60, 0, -p.body_width / 2, p.body_width / 2)
    assert (f & nose).volume == pytest.approx(nose.volume, rel=1e-6)
    assert [n for n in R.notes if "fore_nose left out" in n]
    assert not [n for n in R.notes if "fore_side left out" in n]


@pytest.mark.parametrize("ag, ah", [(350, 400), (363, 419)])
def test_nose_panel_kept_where_it_fits(tmp_path, ag, ah):
    p = _params(tmp_path, AG=ag, AH=ah)
    assert _nose_width(p) >= 2 * p.ev(DP.OPTION_D_PANELS["fore_nose"]["corner_r"])
    _, f, R = _panels(p)
    assert f.is_valid and not [n for n in R.notes if "left out" in n]
    assert len([n for n in R.notes if "option D fore_nose" in n]) == 2


def test_open_mesh_of_a_test_print_uses_its_step_copy(tmp_path, monkeypatch):
    """Hand stop 345: the harness test print's own mesh was open and stopped the build; its STEP copy meshes closed."""
    import build123d as bd
    import stock
    piece = bd.Solid.make_box(10, 10, 10)
    real, seen = K.export_stl, []

    def open_once(s, path, *a, **k):
        seen.append(s)
        if s is piece:
            raise RuntimeError(f"{path}: mesh not watertight")
        return real(s, path, *a, **k)
    monkeypatch.setattr(K, "export_stl", open_once)
    stock.export_test_print(piece, tmp_path, "test_harness")
    assert (tmp_path / "test_harness.stl").exists() and len(seen) == 2


def test_closed_mesh_of_a_test_print_is_used_directly(tmp_path, monkeypatch):
    import build123d as bd
    import stock
    piece, seen = bd.Solid.make_box(10, 10, 10), []
    monkeypatch.setattr(K, "export_stl", lambda s, path: seen.append(s))
    stock.export_test_print(piece, tmp_path, "test_harness")
    assert len(seen) == 1 and seen[0] is piece
