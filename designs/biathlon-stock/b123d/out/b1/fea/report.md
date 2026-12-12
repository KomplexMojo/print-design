# FEA strength check: b1 (PAHT-CF)

Advisory (Darren 2026-12-12). Loads are estimates; the safety factor is on the weakest printed direction (layers), gate 2.0. Design peak = highest utilisation averaged over a 2.0 mm sphere (critical-distance volume method, so it doesn't depend on mesh size), for elements more than 3.0 mm from the held surfaces, where stress is singular; the raw max is in results.json).

| Case | Part | Load (N) | Design SF | Result | Worst at (X, Y, Z) | Max disp (mm) |
|---|---|---|---|---|---|---|
| harness_hang | forestock | [200.0, 0.0, 100.0] | 37.91 | pass | [403.9, -24.8, 32.1] | 0.01 |
| sling_prone | hand_stop | [-230.0, -95.0, 0.0] | 31.38 | pass | [362.4, -63.5, 20.4] | 0.01 |
| butt_hook_proof | rear_stock | [0.0, 250.0, 0.0] | 10.54 | pass | [-400.7, -160.5, 0.2] | 1.17 |
| recoil | main_body | [-50.0, -20.0, 0.0] | 591.29 | pass | [6.3, -17.3, -19.9] | 0.002 |

## Pocket candidates

Regions below 5% utilisation in every case, deeper than 2.0 mm, outside locked zones and 4.0 mm from any bought part. Interior material is already infill, so a candidate is worth a pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram and Darren's OK, as a parameter change, then the normal gates.

### forestock: 171.1 of 498.0 cm³ below threshold
- 171.1 cm³ around [368.6, -30.0, 4.9] (X 235.0..491.5), nearest lever: forend depth / belly (forend_fore_depth, belly_h)

### hand_stop: 0.0 of 56.2 cm³ below threshold
Nothing large enough to matter.

### rear_stock: 152.1 of 470.7 cm³ below threshold
- 119.2 cm³ around [-291.8, -50.5, 0.1] (X -335.1..-210.9), nearest lever: rear stock teardrop windows (fork_drop_r, fork_drops_r)
- 32.9 cm³ around [-209.1, -22.8, 0.2] (X -253.3..-160.0), nearest lever: rear stock body width (butt_w)

### main_body: 81.0 of 630.2 cm³ below threshold
- 81.0 cm³ around [9.3, -30.6, -3.5] (X -125.0..161.3), nearest lever: wrist behind the action (wrist_sweep)

