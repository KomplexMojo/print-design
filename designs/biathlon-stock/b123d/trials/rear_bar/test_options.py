"""Hand calculations of the rear bar options (#129)."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fea_check as F  # noqa: E402
import options as O  # noqa: E402


def test_bar_stress_is_moment_over_modulus():
    s, _ = O.bar(O.E_AL * 13333.0, 1333.3)
    assert s == pytest.approx(250 * 310.1 / 1333.3, rel=0.01)        # the peak moment is the one at the joint face
    live = F.load_config()["joints"]
    assert O.SOLID_RP02 == live["solid_bar"]["Rp02"]
    # the study's slotted bar is r68's, as it was decided on; the live one is the T-slot bar since r70, 3 % stiffer
    assert O.VSLOT[:2] == (6530.0, 653.0) and live["beam"]["W"] == pytest.approx(O.VSLOT[1], rel=0.05)
    assert O.rating(1.5) == 187.5


def test_cores_share_by_stiffness():
    assert O.vslot_with_core(4.0) == pytest.approx(69000 * 6530 / (69000 * 6530 + 205000 * math.pi * 4 ** 4 / 64), rel=1e-4)
    assert O.slots_filled() < 0.6 < O.vslot_with_core(4.0)
