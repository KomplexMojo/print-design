# Geometry gates on the test design rb1

**1 unexplained, 4 that need Darren's OK.** Live gates and baselines, unchanged (`gates.py`). Checked: 111 invariants, 69 overhangs, 16 slivers, 6 clashes.

| Gate | Where | Found | Status |
|---|---|---|---|
| invariants | option-c-backbone | rear_split = -155.0 (locked -140) | needs OK: Darren's decision of 2026-12-08 puts the rear joint at X -140; this design moves it to -155 |
| overhangs | main_body | 49.99 cm2 at [[-155.0, -56.1, -23.2], [43.6, -50.5, 23.2]] | needs OK: b1's accepted underside behind the grip (42.8 cm2), 15 mm longer |
| overhangs | rear_stock | 13.72 cm2 at [[-368.7, -171.6, -11.0], [-331.8, -117.8, 11.0]] | **FAIL** |
| slivers | rear_stock | 13.7 mm2 at [[-177.1, -41.0, -21.3], [-166.9, -31.0, -20.2]] | needs OK: the same on the other side |
| slivers | rear_stock | 13.7 mm2 at [[-177.1, -41.0, 20.2], [-166.9, -31.0, 21.3]] | needs OK: b1's accepted thin rim round the R1 cap, 15 mm further back |
