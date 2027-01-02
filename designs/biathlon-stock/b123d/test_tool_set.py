"""Tool set v1 (issue #89): comb spacers follow the build's parameters and fit their slot."""
import glob

import pytest
import trimesh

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


def beam_screws():
    """Every M5 beam screw in the build's hardware, read from the meshes, not from tool_set: [(slot id, X)]."""
    out = []
    for f in sorted(glob.glob("out/b1/hardware/hardware_beams_*.stl")):
        m = trimesh.load(f)
        ext = m.bounds[1] - m.bounds[0]
        thin = [i for i in range(3) if abs(ext[i] - 5.0) < 0.05]
        if len(thin) != 2:
            continue                                   # a beam, or a cap
        axis = 3 - sum(thin)
        mid = m.bounds.mean(axis=0)
        beam = "FB" if mid[0] > 0 else "RB"
        side = "B" if axis == 1 else ("R" if mid[2] > 0 else "L")   # Z+ is the right
        out.append((f"{beam}-{side}", float(mid[0])))
    return out


def nut_screws():
    """The beam screws that go into T-nuts: all of them, or only the front beam's when the rear bar is solid and tapped."""
    return [(sid, x) for sid, x in beam_screws() if sid.startswith("FB") or not P.get("oc_rb_tap_d")]


def test_every_beam_screw_has_a_nut_or_a_thread():
    screws, slots = nut_screws(), T.slots(P)
    assert len(beam_screws()) == 14                         # 7 in the front beam, 7 in the rear one
    assert len(screws) == (7 if P.get("oc_rb_tap_d") else 14)
    missing = [(sid, x) for sid, x in screws if not any(abs(n - x) < 0.5 for n in slots[sid]["nuts"])]
    assert not missing, f"screws with no T-nut in the combs: {missing}"
    assert sum(len(s["nuts"]) for s in slots.values()) == len(screws)


def test_a_solid_rear_bar_has_no_combs_and_no_offcut():
    r69 = dict(P, oc_rb_tap_d=4.2)
    r68 = {k: v for k, v in P.items() if k != "oc_rb_tap_d"}
    assert sorted(T.slots(r69)) == ["FB-B", "FB-L", "FB-R"]
    assert sorted(T.slots(r68)) == ["FB-B", "FB-L", "FB-R", "RB-B", "RB-L", "RB-R"]
    assert "the rest is the rear beam" in T.beam_jig_note(r68)
    assert "rest is the rear beam" not in T.beam_jig_note(r69) and "solid" in T.beam_jig_note(r69)


def test_spacers_clear_every_screw():
    slots = T.slots(P)
    for sid, x in nut_screws():
        x0, x1 = slots[sid]["beam"]
        d, pos = abs(x - x0), 0.0
        nuts = sorted(abs(n - x0) for n in slots[sid]["nuts"])
        for i, gap in enumerate(T.spacer_lengths(slots[sid]["beam"], slots[sid]["nuts"])):
            assert not (pos < d + P["cap_screw_d"] / 2 and d - P["cap_screw_d"] / 2 < pos + gap), (sid, x)
            pos += gap + T.TN["len"]


def test_spacers_clear_the_ribs():
    # the printed ribs reach oc_rib_h into the slot; the spacers lie behind the slot's lips, above its floor
    t = T.TN["t"] - 2 * P["fit_slide"]
    assert P["oc_rib_h"] < T.TN["lip"]
    assert T.TN["lip"] + t <= P["oc_slot_d"]


def test_spacers_fit_the_t_slot():
    """A spacer pressed against the lips keeps the slide fit to the slot's sides all the way down (Darren's drawing 2027-01-01)."""
    assert (T.TN["lip"], T.TN["cav_w"], T.TN["core_w"], T.TN["web"]) == (P["oc_lip_t"], P["oc_cav_w"], P["oc_core_w"], P["oc_web_t"])
    T.FIT["slide"] = P["fit_slide"]
    b = T.spacer(12.0, "")
    w = T.TN["w"] - 2 * P["fit_slide"]
    for v in b.vertices():
        depth = T.TN["lip"] + (b.bounding_box().max.Z - v.Z)          # from the bar's face
        room = min(P["oc_cav_w"] / 2, 10 - P["oc_web_t"] / 2 ** 0.5 - depth)
        assert abs(v.Y) <= room - P["fit_slide"] + 1e-6, (v.Y, depth)
    assert b.bounding_box().size.Y == pytest.approx(w)

