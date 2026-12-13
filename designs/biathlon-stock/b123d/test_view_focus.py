"""view.py: the FEA panel's "Show in viewer" pin (stress bands, markers, camera on the spot)."""
import json

import view


def test_focus_camera_looks_at_the_spot_from_its_side():
    assert view.focus_camera(None) == {}
    cam = view.focus_camera({"at": [100, -20, -30]})
    assert cam["target"] == (100.0, -20.0, -30.0) and cam["position"][2] < -30      # left-side spot, seen from the left
    assert view.focus_camera({"at": [100, -20, 30]})["position"][2] > 30


def test_pin_records_fea_and_focus(tmp_path, monkeypatch):
    b = tmp_path / "R66-X"
    b.mkdir()
    (b / "stock_assembly.step").write_text("x")
    monkeypatch.setattr(view, "SUPPORT", tmp_path / "s")
    monkeypatch.setattr(view, "PIN", tmp_path / "s" / "pinned.json")
    view.main(["--pin", str(b), "--fea", "--focus", "1,2,3", "--from", "4,5,6", "--label", "hook"])
    doc = json.loads(view.PIN.read_text())
    assert doc["fea"] and doc["focus"] == {"at": [1.0, 2.0, 3.0], "from": [4.0, 5.0, 6.0], "label": "hook"}
    view.main(["--pin", str(b)])
    assert "fea" not in json.loads(view.PIN.read_text())      # the plain "Open the 3D viewer" pin stays plain


def test_markers_added_only_with_a_spot():
    assert view.with_focus([("a", None, (1, 1, 1))], None) == [("a", None, (1, 1, 1))]
    names = [n for n, *_ in view.with_focus([], {"at": [0, 0, 0], "from": [10, 0, 0]})]
    assert names == ["marker_at", "marker_at_halo", "marker_from", "marker_from_halo"]
