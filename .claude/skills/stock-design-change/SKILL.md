---
name: "stock-design-change"
description: "Apply a design change to the build123d biathlon stock in print-design: build, verify, export print files, update the print guide, push for the viewer, and after the PR merges ask Darren whether to export it to the drive. Use for any change Darren requests to the stock."
---

# Stock design change (build123d)

Source of truth: `designs/biathlon-stock/b123d/` in KomplexMojo/print-design. Everything lives there: parameters (`design_params.py`, `stock_params.py`), invariants, tests and `HANDOFF.md`. The Fusion build was removed (PR 67); any CAD app is a STEP viewer only. Read `b123d/HANDOFF.md` first.

## Before changing
- Treat a pinned image comment as a change request on the current build. If its spot is unclear, ask in one line.
- If Darren asks for options, sketch them and post a decision card. Change nothing until he picks.
- Locked: every action and barrel interface (measured 1827F), IBU limits (the marking panel is a flat sticker area), and bought parts in round catalogue sizes. Flag anything that would touch these.
- Style: no hard angles or flat-faced add-on blocks. Steps become S-curves of two rounds, and print chamfers are cut into the part rather than added as wedges.
- Printability: aim for zero supports. Every overhang must be 45° or steeper in the real print orientation (teardrop or diamond tops, 45° roofs). Keep the strength and the smooth, curved style.

## Do the change
1. Edit the parameters and part modules, with each parameter defined before anything uses it.
2. Build the whole stock from `b123d/`: `python3 stock.py --out out/b1`. Every part must be valid and its STL must close. If a cut opens the mesh somewhere else, call `solid.clean()` after the cut.
3. From `b123d/`: `python3 invariants.py --export out/b1` (all must pass), `python3 -m pytest -q`, then `python3 overhang_check.py out/b1` and `python3 sliver_check.py out/b1` (no new regions), then `python3 clash_check.py out/b1` and the left/right gate in `HANDOFF.md` step 4, then `fea_check.py out/b1` (every load case SF >= 2; read the pocket candidates in `out/b1/fea/report.md`, they are advice only). If a check fails, fix the change, or post a decision card if the fix needs a design choice.
4. Run `python3 print_export.py out/b1`. It writes the 3MF and STL files plus print-orientation images (`print/<part>.png`, `print/plates.png`).
5. Update `PRINT_GUIDE.md` and the Claude Doc print guide, plus README and PARTS.md.
6. Commit to a PR (attribution lines) and push. The viewer service picks it up. It does NOT export to the drive.

## After the PR merges: ask for the export
- The drive export is by command only. When a PR that changes the design is merged, ask Darren with a decision card whether to export it, naming the version (`auto_export.py --dry-run` prints it, e.g. `biathlon_stock_v1_<PR>_<issue>`).
- Only on his yes, on his Mac with `/Volumes/Darren_Ditto_Ext` mounted: `.venv/bin/python designs/biathlon-stock/b123d/auto_export.py`. It makes the full render first (`render.py --image --all`: left, right, top, bottom, front, back, iso left and iso right, about 2 min) and writes it into the version folder with the print files.
- The full render happens only as part of an accepted export. Never render after a change or on a version bump without his yes. If he says no, export and render nothing.
- Report the version folder in one line. Don't post the render images unless he asks.

## Report
Keep it to one or two lines: what changed, that the checks pass, and the PR link. No renders or diagrams unless Darren asks. He reviews in the viewer. `render.py out/<tag> --image` gives a shaded image when he asks for one.
