"""Soft visual check: compare the rendered views of a build to the approved golden views.

This never fails a build. It flags views that changed more than the threshold and writes a diff overlay for each,
so a reviewer looks at what moved. The hard checks are the geometry invariants (invariants.py).

    python3 snapshot_diff.py --candidate ../views-r48                  # report to ../out/snapshots-r48/
    python3 snapshot_diff.py --candidate ../views-r48 --approve        # after Darren approves: new golden views

Metric per view: SSIM on a grey, 1000 px wide copy, and the share of pixels whose grey level moved by more than
PIXEL_DELTA. A view is flagged when SSIM < SSIM_MIN or changed share > CHANGED_MAX. The overlay shows the golden
view faded, with pixels that changed in red (removed) and blue (added, i.e. darker in the candidate).
"""

from __future__ import annotations

import argparse
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).parent
DESIGN = HERE.parent
GOLDEN = DESIGN / "views-golden"
WIDTH = 1000
PIXEL_DELTA = 24          # grey levels (0-255)
SSIM_MIN = 0.985
CHANGED_MAX = 0.004       # 0.4 % of the image


@dataclass
class ViewDiff:
    name: str
    ssim: float
    changed: float
    flagged: bool
    overlay: Path | None
    note: str = ""


def _grey(path: Path, size=None) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    if Image.open(path).mode in ("RGBA", "LA"):
        bg.paste(im, mask=Image.open(path).convert("RGBA").split()[-1])
        im = bg
    if size is None:
        size = (WIDTH, round(im.height * WIDTH / im.width))
    im = im.resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    return np.asarray(im.convert("L"), dtype=np.float64)


def ssim(a: np.ndarray, b: np.ndarray) -> float:
    try:
        from skimage.metrics import structural_similarity
        return float(structural_similarity(a, b, data_range=255))
    except ImportError:  # global SSIM fallback
        c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
        ma, mb = a.mean(), b.mean()
        va, vb, cov = a.var(), b.var(), ((a - ma) * (b - mb)).mean()
        return float(((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))


def overlay(a: np.ndarray, b: np.ndarray, out: Path) -> None:
    base = 255 - (255 - a) * 0.35                       # faded golden view
    rgb = np.stack([base] * 3, axis=-1)
    d = b - a
    lighter = d > PIXEL_DELTA                            # material gone (stock is darker than the background)
    darker = d < -PIXEL_DELTA                            # material added
    rgb[lighter] = (220, 30, 30)
    rgb[darker] = (30, 80, 230)
    Image.fromarray(rgb.astype(np.uint8)).save(out)


def compare(golden: Path, candidate: Path, out_dir: Path) -> list[ViewDiff]:
    out_dir.mkdir(parents=True, exist_ok=True)
    res = []
    for g in sorted(golden.glob("*.png")):
        c = candidate / g.name
        if not c.exists():
            res.append(ViewDiff(g.stem, 0.0, 1.0, True, None, "view missing from the candidate"))
            continue
        a = _grey(g)
        b = _grey(c, size=(a.shape[1], a.shape[0]))
        s = ssim(a, b)
        ch = float((np.abs(b - a) > PIXEL_DELTA).mean())
        flag = s < SSIM_MIN or ch > CHANGED_MAX
        ov = out_dir / f"{g.stem}-diff.png"
        overlay(a, b, ov)
        res.append(ViewDiff(g.stem, s, ch, flag, ov))
    for c in sorted(candidate.glob("*.png")):
        if not (golden / c.name).exists():
            res.append(ViewDiff(c.stem, 1.0, 0.0, True, None, "new view, no golden yet"))
    return res


def report(res: list[ViewDiff], golden: Path, candidate: Path) -> str:
    flagged = [r for r in res if r.flagged]
    lines = [f"# Snapshot diff: {candidate.name} vs {golden.name}", "",
             (f"**WARN**: {len(flagged)} of {len(res)} views changed beyond the threshold. Look at the overlays "
              "(red = material removed, blue = added) and approve or fix." if flagged else
              f"**OK**: all {len(res)} views within the threshold."), "",
             f"Threshold: SSIM ≥ {SSIM_MIN}, changed pixels ≤ {CHANGED_MAX:.1%}. Soft check: it never blocks a commit.", "",
             "| | View | SSIM | Changed | Overlay |", "|---|---|---|---|---|"]
    for r in res:
        link = f"![{r.name}]({r.overlay.name})" if r.overlay and r.flagged else (r.overlay.name if r.overlay else r.note)
        lines.append(f"| {'WARN' if r.flagged else 'ok'} | {r.name} | {r.ssim:.4f} | {r.changed:.2%} | {link} |")
    return "\n".join(lines) + "\n"


def approve(candidate: Path, golden: Path = GOLDEN) -> None:
    golden.mkdir(parents=True, exist_ok=True)
    for old in golden.glob("*.png"):
        old.unlink()
    for c in sorted(candidate.glob("*.png")):
        shutil.copy2(c, golden / c.name)
    (golden / "SOURCE.txt").write_text(f"approved from {candidate.name}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--candidate", type=Path, required=True, help="folder of rendered views, e.g. ../views-r48")
    ap.add_argument("--golden", type=Path, default=GOLDEN)
    ap.add_argument("--out", type=Path, help="report folder (default ../out/snapshots-<candidate>)")
    ap.add_argument("--approve", action="store_true", help="copy the candidate views over the golden views")
    a = ap.parse_args(argv)
    if a.approve:
        approve(a.candidate, a.golden)
        print(f"golden views now from {a.candidate.name}")
        return 0
    out = a.out or DESIGN / "out" / f"snapshots-{a.candidate.name.removeprefix('views-')}"
    res = compare(a.golden, a.candidate, out)
    text = report(res, a.golden, a.candidate)
    (out / "report.md").write_text(text)
    print(text)
    print(f"overlays and report in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
