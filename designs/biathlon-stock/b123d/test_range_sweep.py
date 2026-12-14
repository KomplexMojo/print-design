"""Range sweep (2026-12-12): fit range check, gate baselines that follow the fit, right-hand print orientation.
Fast: no build. The sweep itself (sweep.py --run) builds every case and is run by hand."""
import json
from pathlib import Path

import numpy as np

import fit_range
import follow
import print_export as PE
import stock_params_eval as SP
import sweep

HERE = Path(__file__).parent


def _write(tmp_path, doc, name="fit.json"):
    f = tmp_path / name
    f.write_text(json.dumps(doc))
    return f


def test_follow_reference_is_b1():
    v = follow.values(HERE / "out" / "b1")
    assert {k: v[k] for k in follow.REF} == follow.REF


def test_follow_identity_for_b1_and_moves_for_a_fit():
    assert follow.moves(follow.values(HERE / "out" / "b1"), "rear_stock") == [(False, 0.0, 0.0)]
    v = dict(follow.REF, lop=350.0, comb_top=15.0, face_side=-1.0)
    mv = follow.moves(v, "rear_stock")
    assert mv[0] == (True, 0.0, 0.0) and (True, 5.0, 17.0) in mv
    assert follow.moves(v, "main_body") == [(True, 0.0, 0.0)]          # only the mirror: nothing on it is fitted
    assert follow.moved([[1, 2, 3], [4, 5, 6]], True, 5, 17) == [[6, 19, -6], [9, 22, -3]]


def test_reference_athlete_in_range(tmp_path):
    assert fit_range.problems(_write(tmp_path, sweep.base_record())) == []
    assert fit_range.problems(_write(tmp_path, sweep.record("right", AA=350, P=30))) == []


def test_out_of_range_names_the_measurement(tmp_path):
    msgs = fit_range.problems(_write(tmp_path, sweep.record("left", AG=480)))
    assert len(msgs) == 1 and msgs[0].startswith("AG trigger to hand stop 480 mm is outside")
    assert "345 to 363 mm" in msgs[0]
    msgs = fit_range.problems(_write(tmp_path, sweep.record("left", AA=380)))
    assert msgs[0].startswith("AA length of pull 380 mm") and "340 mm tall" in msgs[0]


def test_high_comb_keeps_butt_and_45_degree_ramp(tmp_path):
    b1 = SP.from_export(HERE.parent / "exports" / "oc8")
    hi = SP.from_fit(_write(tmp_path, sweep.record("left", P=25)))
    assert hi.comb_top - b1.comb_top == 22
    for n in ("fork_win_top", "bungee_y_fork", "fork_tip_x"):
        assert hi[n] == b1[n]                                          # the butt under the comb stays put
    assert hi.comb_rise >= hi.comb_top - hi.wrist_top                   # ramp no steeper than 45 degrees
    assert hi.round_x0 < b1.round_x0 and hi.round_y0 == hi.comb_top - 10


def test_right_hand_main_body_prints_mirrored():
    T, how = PE.orientation("main_body", None, -1)
    assert how == "bottom down"                                         # bottom down either hand (2026-12-14)
    L, _ = PE.orientation("main_body", None, 1)
    mirror = np.diag([1, 1, -1, 1])
    flip = np.diag([1, -1, 1, 1])                                       # mirror in the print frame: Z stays up
    assert np.allclose(T, flip @ L @ mirror)
