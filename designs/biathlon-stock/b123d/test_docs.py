"""The documents say what the current design, r69, is (#109, #132)."""

import re
from pathlib import Path

import yaml

import design_params as DP
import weight_estimate

B123D = Path(__file__).parent
STOCK = B123D.parent


def read(name):
    return (STOCK / name).read_text()


def test_revision_default():
    assert DP.STOCK_REVISION == "r69"


def test_weight_report_matches_the_committed_build(tmp_path):
    shown = re.findall(r"^\| (\w+) \(([\d.]+) cm3\)", (B123D / "out/b1/weight.md").read_text(), re.M)
    now = weight_estimate.estimate(B123D / "out/b1")
    volumes = {r["part"]: r["volume_cm3"] for r in now["profiles"]["final"]["printed"]}
    assert {n: float(v) for n, v in shown} == {n: round(v, 1) for n, v in volumes.items()}


def test_m5_low_head_screws_take_a_3mm_key():
    rows = [r for r in read("PARTS.md").splitlines() if "DIN 7984, M5" in r and r.startswith("|")]
    assert rows
    for r in rows:
        assert "3 mm key" in r and "4 mm key" not in r, r


def test_paht_cf_feeds_from_the_external_spool():
    feed = next(r for r in read("b123d/PRINT_GUIDE.md").splitlines() if r.startswith("| Feed |"))
    assert feed.split("|")[2].strip().lower().startswith("external spool")
    assert "external spool" in read("print-settings.md")


def test_no_tpu_or_cross_dowels_in_the_print_settings():
    text = read("print-settings.md").lower()
    assert "tpu" not in text and "dowel" not in text


def test_brief_describes_the_current_revision():
    text = read("brief.md")
    for word in ("r69", "b123d", "Option C", "1827F", "Not for live ammunition"):
        assert word in text, word
    assert "cross-dowel" not in text and "dovetail, each with steel bolts" not in text


def test_test_prints_are_logged():
    log = yaml.safe_load(read("log.yaml"))
    assert len(log) >= 5
    for e in log:
        assert e["result"] in ("success", "partial", "fail") and e["issues"] and e["source"], e


def test_design_constraints_match_the_model():
    text = read("b123d/DESIGN_CONSTRAINTS.md")
    seat = next(r for r in text.splitlines() if r.startswith("| ACT-5 |"))
    assert "20.0 × 5.0" in seat and "X 42.9" in seat and "4.5 deep" in seat
    assert "10 × 1.5" not in text
    pillars = next(r for r in text.splitlines() if r.startswith("| ACT-4 |"))
    assert "10 × 1 mm wall" in pillars and "cut 16" in pillars


def test_rear_bar_can_be_bought_and_drilled_from_the_documents():
    import stock_params_eval as SP
    p = SP.from_export(STOCK / "exports" / "oc8")
    bar = next(r for r in read("PARTS.md").splitlines() if r.startswith("| 31 |"))
    for word in ("solid square bar, 20 x 20 mm", "6082-T6", "6061-T6", "certificate", f"cut to {p.oc_rb_len:g} mm", f"drilled {p.oc_rb_tap_d:g} mm", "M5 x 0.8"):
        assert word in bar, word
    side = next(r for r in read("PARTS.md").splitlines() if r.startswith("| 21 | Low-head"))
    assert f"X {p.oc_hr_x:g} both sides" in side
    rear = next(r for r in read("PARTS.md").splitlines() if r.startswith("| 20 |"))
    assert f"X {p.oc_r1_x:g}, one each side" in rear
    guide = read("b123d/PRINT_GUIDE.md")
    assert f"X {p.rear_split:g} to 44" in guide and "rear_bar.png" in guide
    assert (B123D / "out/b1/rear_bar/rear_bar.png").exists()
