# FEA strength check: b1 (PAHT-CF)

Advisory (Darren 2026-12-12). Loads are estimates; the safety factor is on the weakest printed direction (layers), gate 2.0. Design peak = highest utilisation averaged over a 2.0 mm sphere (critical-distance volume method, so it doesn't depend on mesh size), for elements more than 3.0 mm from the held surfaces, where stress is singular; the raw max is in results.json).

| Case | Part | Load (N) | Design SF | Result | Worst at (X, Y, Z) | Max disp (mm) |
|---|---|---|---|---|---|---|
| butt_hook_proof | rear_stock | [0.0, 250.0, 0.0] | 10.49 | pass | [-396.5, -160.3, -3.3] | 1.094 |
| recoil | main_body | [-50.0, -20.0, 0.0] | 589.03 | pass | [6.8, -17.1, -20.3] | 0.002 |
| harness_hang | forestock | [200.0, 0.0, 100.0] | 37.8 | pass | [403.9, -24.8, 32.1] | 0.01 |
| sling_prone | hand_stop | [-230.0, -95.0, 0.0] | 33.89 | pass | [363.0, -63.6, 20.6] | 0.01 |

## Suggestions (advice only)

Regions below 5% utilisation in every case, deeper than 2.0 mm, outside locked zones and 4.0 mm from any bought part. Interior material is already infill, so a candidate is worth a pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram and Darren's OK, as a parameter change, then the normal gates.

## Move material (strength for the same weight)

Parts below SF 4.0 get suggestions to thicken their hot spots (utilisation at least 50% of the part's peak) with material taken from idle regions, so weight stays the same. Volumes are a starting size, not a calculation: rerun the check after the change.

- rear_stock: SF 10.49, no reinforcement needed. Hot spots: lower butt hook section (peak 0.14).
- main_body: SF 589.03, no reinforcement needed. Hot spots: action bed (peak 0.00).
- forestock: SF 37.8, no reinforcement needed. Hot spots: harness boss walls and lip (peak 0.03).
- hand_stop: SF 33.89, no reinforcement needed. Hot spots: sling slot floor (peak 0.04).

## Idle material by lever

### rear_stock: 140.5 of 460.2 cm³ below threshold
- 69.6 cm³ around [-286.3, -34.0, 0.2] (X -335.0..-211.0), nearest lever: rear stock teardrop windows (fork_drop_r, fork_drops_r)
- 38.0 cm³ around [-317.9, -71.7, -0.0] (X -335.1..-283.7), nearest lever: fork lower arm into the hook root (fork_arm_t, fork_arm_r)
- 32.8 cm³ around [-208.6, -23.2, 0.2] (X -253.5..-160.1), nearest lever: rear stock body width (butt_w)

### main_body: 81.2 of 630.2 cm³ below threshold
- 56.8 cm³ around [57.9, -30.2, -2.5] (X -39.9..193.1), nearest lever: action bed (act_bed_w)
- 24.4 cm³ around [-81.4, -31.2, -4.9] (X -125.0..-35.6), nearest lever: wrist behind the action (wrist_sweep)

### forestock: 170.9 of 498.0 cm³ below threshold
- 91.0 cm³ around [288.5, -33.5, 8.9] (X 235.0..373.3), nearest lever: forend depth / belly (forend_fore_depth, belly_h)
- 64.6 cm³ around [464.7, -25.9, -1.5] (X 420.0..491.7), nearest lever: forend nose (forend_tip, tip_rake)
- 15.3 cm³ around [389.9, -29.7, 11.5] (X 357.4..434.2), nearest lever: harness boss walls and lip (mini_wall, mini_boss_h, mini_lip_t)

### hand_stop: 0.0 of 55.9 cm³ below threshold
Nothing large enough to matter.

