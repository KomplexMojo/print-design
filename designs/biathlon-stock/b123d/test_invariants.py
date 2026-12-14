"""Design invariants as pytest: one test per locked constraint, run on the current build (out/b1).

    python3 -m pytest designs/biathlon-stock/b123d -q
    STOCK_EXPORT_DIR=designs/biathlon-stock/b123d/out/oc8 python3 -m pytest designs/biathlon-stock/b123d -q

The mutation tests at the bottom break a known-good export on purpose (move a part, block the magazine, flip
a side) and check that the right constraint fails by name, so we know the invariants actually bite. They start from
exports/r63, the last build with separate action_cradle and lower_unit bodies, which the mutations move one by one.
"""

import copy
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
inv = pytest.importorskip("invariants")
m3d = pytest.importorskip("manifold3d")

SPEC = inv.load_spec()
CHECKS = list(inv.iter_checks(SPEC))
EXPORT = Path(os.environ["STOCK_EXPORT_DIR"]) if os.environ.get("STOCK_EXPORT_DIR") else inv.newest_export()
BASELINE = inv.DESIGN / "exports" / "r63"       # known-good export the mutation tests start from (r63: spare rounds and bungee clamp raised 5 mm)
# r63 predates the review fixes approved 2026-12-08 (F-08 bungee 8, F-09 grip 100, F-02 mag row X 252): it is known
# to fail only this check until the next regular export becomes the baseline
BASELINE_GAPS = {"measured-params"}   # the later washer, trigger slot, dip and factory opening checks need their own
# parameter rows (needs_param), so they skip on r63 and on the oc8 reference


@pytest.fixture(scope="module")
def model():
    return inv.Model.load(EXPORT, SPEC)


@pytest.mark.parametrize("group,chk", CHECKS, ids=[c["id"] for _, c in CHECKS])
def test_invariant(model, group, chk):
    if chk["id"] in BASELINE_GAPS and model.export.resolve() == BASELINE.resolve():
        pytest.xfail("r63 baseline predates the 2026-12-08 review fixes")
    r = inv.run_check(model, group, chk)
    if r.skipped:
        pytest.skip(r.detail)
    assert r.ok, f"[{r.id}] {r.constraint}: {r.detail}"


def test_ids_unique():
    ids = [c["id"] for _, c in CHECKS]
    assert len(ids) == len(set(ids))


def test_every_check_names_its_constraint():
    for _, c in CHECKS:
        assert c.get("constraint") and c["kind"] in inv.KINDS, c["id"]


# ---------------------------------------------------------------- mutation tests


@pytest.fixture(scope="module")
def base():
    if not BASELINE.exists():
        pytest.skip("baseline export r63 not present")
    return inv.Model.load(BASELINE, SPEC)


def failing(mdl):
    return {r.id for g, c in CHECKS if not (r := inv.run_check(mdl, g, c)).ok}


def mutate(mdl, **parts):
    m = copy.copy(mdl)
    m.parts = dict(mdl.parts)
    m.parts.update(parts)
    m.params = copy.deepcopy(mdl.params)
    return m


def test_baseline_passes(base):
    assert failing(base) == BASELINE_GAPS


def test_moving_the_action_inlet_1mm_is_caught(base):
    m = mutate(base, main_body=base.parts["main_body"].translate([1.0, 0, 0]),
               action_cradle=base.parts["action_cradle"].translate([1.0, 0, 0]))
    broken = failing(m)
    assert {"front-bolt-bore", "rear-bolt-bore"} <= broken, broken


def test_block_under_the_magazine_is_caught(base):
    lump = m3d.Manifold.cube([10, 20, 10]).translate([90, -100, -5])
    m = mutate(base, lower_unit=base.parts["lower_unit"] + lump)
    assert "mag-free-drop" in failing(m)


def test_deeper_block_breaks_ibu_140(base):
    m = mutate(base, lower_unit=base.parts["lower_unit"].translate([0, -30, 0]))
    assert "ibu-depth-140" in failing(m)


def test_trigger_pocket_recentred_is_caught(base):
    m = mutate(base, action_cradle=base.parts["action_cradle"].translate([0, 0, 1.2]),
               main_body=base.parts["main_body"].translate([0, 0, 1.2]))
    broken = failing(m)
    assert {"trigger-pocket-clear", "trigger-pocket-wall-far-side"} & broken, broken


def test_mag_side_flip_without_geometry_is_caught(base):
    m = mutate(base)
    m.params["mag_side"]["value_mm"] = 1
    broken = failing(m)
    assert any(b.startswith("mag-slot-clear") for b in broken), broken


def test_locked_param_edit_is_caught(base):
    m = mutate(base)
    m.params["act_screw_rear_x"]["value_mm"] = 38.0     # front bolt moved to the card-A check (2026-12-14)
    assert "locked-action-params" in failing(m)


def test_failure_names_the_constraint(base):
    m = mutate(base, lower_unit=base.parts["lower_unit"].translate([0, -30, 0]))
    text = inv.report([inv.run_check(m, g, c) for g, c in CHECKS], BASELINE)
    assert "ibu-depth-140" in text and "IBU depth below the bore" in text and "lower_unit" in text
