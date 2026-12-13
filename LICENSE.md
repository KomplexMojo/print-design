# Licence

Copyright (c) 2026 KomplexMojo and contributors.

> **Academic use only. Any real use is at your own risk.** See [DISCLAIMER.md](DISCLAIMER.md). Neither licence below
> gives any warranty, and both exclude liability to the extent the law allows.

This repository is under two licences: one for the hardware design and one for the software tools around it.

## The design: CERN-OHL-S-2.0

The stock and the other printed parts are licensed under the
**CERN Open Hardware Licence Version 2 - Strongly Reciprocal** ([LICENSES/CERN-OHL-S-2.0.txt](LICENSES/CERN-OHL-S-2.0.txt)).
If you make or share a changed version of the design, you must publish its source under the same licence.

It covers everything under `designs/` (models, parameters, outlines, sections, drawings, print files, renders, print
guides, briefs and notes), except the files listed under MIT below. In `designs/biathlon-stock/b123d/` these
geometry files are design source:

`stock.py`, `heart.py`, `parts.py`, `kernel.py`, `ops.py`, `outline.py`, `sections.py`, `stock_params.py`,
`stock_params_eval.py`, `design_params.py`, `action_template.py`, `build.py`, and the YAML and Markdown that describe the
design.

The "Source" of the design, as the licence uses the word, is the build123d source and its parameters. Exported STEP,
STL and 3MF files are "Products" of it.

## The software: MIT

The tools that check, export, view and serve the design are licensed under the **MIT License**
([LICENSES/MIT.txt](LICENSES/MIT.txt)):

- everything outside `designs/` (`printloop/`, `printer/` scripts and presets, `.claude/`), except `printer/profiles/*.json`, which are Bambu Lab's (see the notices);
- `designs/_template/`;
- in `designs/biathlon-stock/b123d/`: `auto_export.py`, `build_athlete.py`, `builder_service.py`, `clash_check.py`,
  `compare_exports.py`, `devtool.py`, `disclaimer.py`, `fea_check.py`, `fidelity.py`, `fit_range.py`, `follow.py`,
  `invariants.py`, `lr_check.py`, `make_param_table.py`, `overhang_check.py`, `print_export.py`, `render.py`,
  `sliver_check.py`, `sliver_review.py`, `sweep.py`, `verify.py`, `view.py` and every `test_*.py`.

A file whose header names its own licence (an `SPDX-License-Identifier` line) follows that header.

## Not covered

Third-party material keeps its own terms, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Brand names
(Anschütz, IBU, Bambu Lab, Larsen) are trademarks of their owners and are used only to say what the design fits.
