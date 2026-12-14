# FEA strength check: b1 (PAHT-CF)

Advisory (Darren 2026-12-12). Loads are estimates; the safety factor is on the weakest printed direction (layers), gate 2.0. Design peak = highest utilisation averaged over a 2.0 mm sphere (critical-distance volume method, so it doesn't depend on mesh size), for elements more than 3.0 mm from the held surfaces, where stress is singular; the raw max is in results.json).

| Case | Part | Load (N) | Design SF | Result | Worst at (X, Y, Z) | Max disp (mm) |
|---|---|---|---|---|---|---|
| harness_hang | forestock | [200.0, 0.0, 100.0] | 38.19 | pass | [404.9, -25.1, 32.1] | 0.01 |
| sling_prone | hand_stop | [-230.0, -95.0, 0.0] | 33.83 | pass | [363.0, -63.6, -20.6] | 0.01 |
| butt_hook_proof | rear_stock | [0.0, 250.0, 0.0] | 10.39 | pass | [-394.6, -160.2, 4.0] | 1.094 |
| recoil | main_body | [-50.0, -20.0, 0.0] | 571.59 | pass | [6.8, -17.1, -20.3] | 0.002 |

## Suggestions (advice only)

Regions below 5% utilisation in every case, deeper than 2.0 mm, outside locked zones and 4.0 mm from any bought part. Interior material is already infill, so a candidate is worth a pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram and Darren's OK, as a parameter change, then the normal gates.

## Move material (strength for the same weight)

Parts below SF 4.0 get suggestions to thicken their hot spots (utilisation at least 50% of the part's peak) with material taken from idle regions, so weight stays the same. Volumes are a starting size, not a calculation: rerun the check after the change.

- forestock: SF 38.19, no reinforcement needed. Hot spots: harness boss walls and lip (peak 0.03).
- hand_stop: SF 33.83, no reinforcement needed. Hot spots: sling slot floor (peak 0.04).
- rear_stock: SF 10.39, no reinforcement needed. Hot spots: lower butt hook section (peak 0.14).
- main_body: SF 571.59, no reinforcement needed. Hot spots: action bed (peak 0.00).

## Idle material by lever

### forestock: 132.4 of 464.6 cm³ below threshold
- 66.1 cm³ around [287.9, -33.4, 8.9] (X 235.0..374.3), nearest lever: forend depth / belly (forend_fore_depth, belly_h)
- 51.4 cm³ around [464.2, -25.6, -1.4] (X 420.0..491.7), nearest lever: forend nose (forend_tip, tip_rake)
- 14.9 cm³ around [392.9, -28.8, 13.1] (X 357.4..434.3), nearest lever: harness boss walls and lip (mini_wall, mini_boss_h, mini_lip_t)

### hand_stop: 0.0 of 55.9 cm³ below threshold
Nothing large enough to matter.

### rear_stock: 140.4 of 460.2 cm³ below threshold
- 69.3 cm³ around [-286.4, -34.1, 0.2] (X -335.1..-211.5), nearest lever: rear stock teardrop windows (fork_drop_r, fork_drops_r)
- 38.0 cm³ around [-317.8, -72.1, 0.0] (X -335.1..-283.5), nearest lever: fork lower arm into the hook root (fork_arm_t, fork_arm_r)
- 32.9 cm³ around [-209.1, -22.7, 0.2] (X -252.9..-160.1), nearest lever: rear stock body width (butt_w)

### main_body: 66.5 of 603.1 cm³ below threshold
- 42.2 cm³ around [56.9, -30.8, -2.6] (X -40.0..167.0), nearest lever: action bed (act_bed_w)
- 24.3 cm³ around [-80.9, -31.4, -4.7] (X -125.0..-35.6), nearest lever: wrist behind the action (wrist_sweep)

