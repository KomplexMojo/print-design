"""Tool set v1 (issue #89): comb spacers follow the build's parameters and fit their slot."""
import pytest

import tool_set as T

P, DOC = T.load("out/b1")


def _train(beam, nuts):
    gaps = T.spacer_lengths(beam, nuts)
    return gaps, sum(gaps) + T.TN["len"] * len(nuts)


@pytest.mark.parametrize("sid", list(T.slots(P)))
def test_train_fills_the_beam_less_end_gap(sid):
    s = T.slots(P)[sid]
    gaps, total = _train(s["beam"], s["nuts"])
    assert total == pytest.approx(abs(s["beam"][1] - s["beam"][0]) - T.TN["end_gap"])
    assert all(g >= 0 for g in gaps)


@pytest.mark.parametrize("sid", list(T.slots(P)))
def test_each_nut_centres_on_its_screw(sid):
    s = T.slots(P)[sid]
    x0 = s["beam"][0]
    gaps = T.spacer_lengths(s["beam"], s["nuts"])
    pos = 0.0
    for gap, x in zip(gaps, sorted(s["nuts"], key=lambda v: abs(v - x0))):
        pos += gap
        assert pos + T.TN["len"] / 2 == pytest.approx(abs(x - x0))
        pos += T.TN["len"]


def test_lengths_follow_parameters():
    q = dict(P, oc_tf_x=P["oc_tf_x"] + 5, harness_front_position=P["harness_front_position"] - 20)
    a, b = T.slots(P), T.slots(q)
    assert T.spacer_lengths(b["FB-B"]["beam"], b["FB-B"]["nuts"])[0] == pytest.approx(
        T.spacer_lengths(a["FB-B"]["beam"], a["FB-B"]["nuts"])[0] + 5)
    far = [k for k in a if k.startswith("FB-") and len(a[k]["nuts"]) == 2][0]
    assert T.spacer_lengths(b[far]["beam"], b[far]["nuts"])[-1] == pytest.approx(
        T.spacer_lengths(a[far]["beam"], a[far]["nuts"])[-1] + 20)


def test_handedness_moves_the_harness_nut_across():
    a, b = T.slots(P), T.slots(dict(P, mag_side=-P["mag_side"]))
    assert len(a["FB-L"]["nuts"]) == len(b["FB-R"]["nuts"]) and len(a["FB-R"]["nuts"]) == len(b["FB-L"]["nuts"])
    assert len(a["FB-L"]["nuts"]) != len(a["FB-R"]["nuts"])


def test_overlapping_nuts_refused():
    with pytest.raises(ValueError):
        T.spacer_lengths((0.0, 100.0), [20.0, 30.0])
