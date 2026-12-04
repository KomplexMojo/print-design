"""Soft snapshot check: newest views-r*/ against views-golden/. Warns, never fails, when a view changed.

    STOCK_VIEWS_DIR=designs/biathlon-stock/views-r48 python3 -m pytest designs/biathlon-stock/fusion -q -rw
"""

import os
import re
import sys
import warnings
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import snapshot_diff as sd  # noqa: E402


def newest_views():
    revs = sorted((int(m.group(1)), p) for p in sd.DESIGN.glob("views-r*") if (m := re.fullmatch(r"views-r(\d+)", p.name)))
    return revs[-1][1] if revs else None


def test_views_match_golden(tmp_path):
    cand = Path(os.environ["STOCK_VIEWS_DIR"]) if os.environ.get("STOCK_VIEWS_DIR") else newest_views()
    if cand is None or not sd.GOLDEN.exists():
        pytest.skip("no views to compare")
    res = sd.compare(sd.GOLDEN, cand, tmp_path)
    flagged = [r for r in res if r.flagged]
    if flagged:
        warnings.warn(f"{len(flagged)} views differ from views-golden ({', '.join(r.name for r in flagged)}); "
                      f"run snapshot_diff.py --candidate {cand} for overlays", UserWarning)


def test_diff_flags_a_change_and_passes_identical(tmp_path):
    golden = next(sd.GOLDEN.glob("*.png"), None)
    if golden is None:
        pytest.skip("no golden views")
    g, c = tmp_path / "g", tmp_path / "c"
    g.mkdir(), c.mkdir()
    Image.open(golden).save(g / golden.name)
    Image.open(golden).save(c / golden.name)
    assert not any(r.flagged for r in sd.compare(g, c, tmp_path / "o1"))
    im = Image.open(golden).convert("RGB")
    w, h = im.size
    ImageDraw.Draw(im).rectangle([w * 0.4, h * 0.4, w * 0.5, h * 0.5], fill=(40, 40, 40))
    im.save(c / golden.name)
    res = sd.compare(g, c, tmp_path / "o2")
    assert res[0].flagged and res[0].overlay.exists()
