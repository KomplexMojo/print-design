# FEA strength check: b1 (PAHT-CF)

Advisory (Darren 2026-12-12). Loads are estimates; the safety factor is on the weakest printed direction (layers), gate 2.0. Design peak = highest utilisation averaged over a 2.0 mm sphere (critical-distance volume method, so it doesn't depend on mesh size), for elements more than 3.0 mm from the held surfaces, where stress is singular; the raw max is in results.json).

| Case | Part | Load (N) | Design SF | Result | Worst at (X, Y, Z) | Max disp (mm) |
|---|---|---|---|---|---|---|
| harness_hang | forestock | [200.0, 0.0, 100.0] | 38.22 | pass | [403.9, -33.1, 32.1] | 0.01 |
| sling_prone | hand_stop | [-230.0, -95.0, 0.0] | 33.84 | pass | [363.0, -63.6, 20.6] | 0.01 |
| butt_hook_proof | rear_stock | [0.0, 250.0, 0.0] | 10.6 | pass | [-395.5, -160.2, 5.4] | 1.168 |
| recoil | main_body | [-50.0, -20.0, 0.0] | 586.27 | pass | [6.3, -17.3, -19.9] | 0.002 |

## Suggestions (advice only)

Regions below 5% utilisation in every case, deeper than 2.0 mm, outside locked zones and 4.0 mm from any bought part. Interior material is already infill, so a candidate is worth a pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram and Darren's OK, as a parameter change, then the normal gates.

## Move material (strength for the same weight)

Parts below SF 4.0 get suggestions to thicken their hot spots (utilisation at least 50% of the part's peak) with material taken from idle regions, so weight stays the same. Volumes are a starting size, not a calculation: rerun the check after the change.

### forestock (SF 38.22)
- Add about 2.0 cm³ at the harness boss walls and lip (mini_wall, mini_boss_h, mini_lip_t) near [403.2, -30.0, 30.0]; remove the same from the forend depth / belly (forend_fore_depth, belly_h) near [287.8, -33.7, 8.9].

- hand_stop: SF 33.84, no reinforcement needed. Hot spots: sling slot floor (peak 0.04).
### rear_stock (SF 10.6)
- Add about 6.7 cm³ at the lower butt hook section (hook_thickness, hook_tip_t, hook_sweep_r) near [-387.6, -152.4, 0.2]; remove the same from the rear stock teardrop windows (fork_drop_r, fork_drops_r) near [-276.2, -34.6, 0.3].
- Add about 2.0 cm³ at the fork lower arm into the hook root (fork_arm_t, fork_arm_r) near [-324.9, -44.6, -0.1]; remove the same from the rear stock body width (butt_w) near [-209.3, -22.6, 0.4].

- main_body: SF 586.27, no reinforcement needed. Hot spots: action bed (peak 0.00).
## Idle material by lever

### forestock: 170.6 of 498.0 cm³ below threshold
- 90.7 cm³ around [287.8, -33.7, 8.9] (X 235.0..374.5), nearest lever: forend depth / belly (forend_fore_depth, belly_h)
- 64.4 cm³ around [464.3, -25.9, -1.2] (X 419.4..491.8), nearest lever: forend nose (forend_tip, tip_rake)
- 15.6 cm³ around [389.1, -29.3, 11.7] (X 357.1..434.1), nearest lever: harness boss walls and lip (mini_wall, mini_boss_h, mini_lip_t)

### hand_stop: 0.0 of 55.9 cm³ below threshold
Nothing large enough to matter.

### rear_stock: 151.6 of 470.7 cm³ below threshold
- 68.8 cm³ around [-276.2, -34.6, 0.3] (X -335.1..-210.9), nearest lever: rear stock teardrop windows (fork_drop_r, fork_drops_r)
- 49.9 cm³ around [-314.6, -73.7, 0.1] (X -335.1..-283.4), nearest lever: fork lower arm into the hook root (fork_arm_t, fork_arm_r)
- 32.9 cm³ around [-209.3, -22.6, 0.4] (X -253.0..-160.0), nearest lever: rear stock body width (butt_w)

### main_body: 81.9 of 630.2 cm³ below threshold
- 57.6 cm³ around [58.3, -30.4, -2.5] (X -39.5..187.1), nearest lever: action bed (act_bed_w)
- 24.3 cm³ around [-80.5, -31.3, -5.1] (X -125.0..-35.6), nearest lever: wrist behind the action (wrist_sweep)

