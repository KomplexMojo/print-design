# Strength check: b1 (PAHT-CF, walls + infill)

**Estimates for a qualified person to review, not a rating. Not for live ammunition** (epic #102).

Geometry: revision r69, parameters `834f1667a2ea`, STEP hashes bungee_clamp `5668de5a790d`, forestock `8c171e70d5fb`, grip_guard `af071fe46093`, hand_stop `3c6924544414`, main_body `d971af730e75`, rear_stock `2c1e097f64fe`, standing_block `9f71cfc8b07c`. `fea_check.py <build> --check-version` says whether these results still belong to the build.

Below the gate (SF 2.0): joints/systems: forend_side_knock, joints/drops: butt_flat, joints/drops: hook_tip, joints/drops: nose_side, joints/drops: butt_side, joints/drops: block_down.
Not run: nothing, every case ran.

## Printed parts

Loads are estimates; the safety factor is on the weakest printed direction (layers), gate 2.0. Design peak = highest utilisation averaged over a 2.0 mm sphere (critical-distance volume method, so it doesn't depend on mesh size), for elements more than 3.0 mm from the held surfaces, where stress is singular; the raw max is in results.json). Walls are solid plastic; behind them infill of density d counts as d^2.0 of the stiffness and d^1.5 of the strength.

Strength zones counted as solid, read back from the print files: forestock: hand stop key pocket and sling bolt, harness boss; main_body: front side screw, right, front side screw, left, rear side screw, right, rear side screw, left, underside screw; rear_stock: hook, comb arm and struts.

| Case | Part | Why | Load (N) | Plastic | Design SF | Result | Worst at (X, Y, Z) | Infill SF | Max disp (mm) |
|---|---|---|---|---|---|---|---|---|---|
| harness_hang | forestock | rifle (~4 kg) carried on the back, muzzle up, 5 g ski shock on the harness boss, plus a side pull | [200.0, 0.0, 100.0] | PAHT-CF, 40% | 31.82 | pass | [402.6, -21.5, 27.0] (walls) | 155.88 | 0.013 |
| sling_prone | hand_stop | prone sling pull on the hand stop slot, toward the shooter and down | [-230.0, -95.0, 0.0] | PAHT-CF, 100% | 31.82 | pass | [363.0, -63.6, -20.6] (walls) | - | 0.01 |
| butt_hook_proof | rear_stock | 250 N proof load up into the lower butt hook (armpit) | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 9.77 | pass | [-374.3, -135.6, 9.2] (walls) | 38.03 | 1.006 |
| recoil | main_body | .22 LR recoil through the action bed (small; checks the bed and the backbone seats) | [-50.0, -20.0, 0.0] | PAHT-CF, 50% | 447.61 | pass | [8.7, -16.2, -20.3] (walls) | 853.63 | 0.003 |
| forend_hand_prone | forestock | prone, the support hand presses up behind the hand stop | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 277.19 | pass | [311.2, -41.7, -16.8] (walls) | 252.99 | 0.002 |
| forend_side_knock | forestock | knocked sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 82.46 | pass | [472.0, -18.2, -0.7] (walls) | 93.3 | 0.011 |
| shoulder_push | rear_stock | butt plate pushed into the shoulder | [300.0, 0.0, 0.0] | PAHT-CF, 40% | 20.52 | pass | [-336.1, 0.9, 2.3] (walls) | 111.32 | 0.25 |
| cheek_press | rear_stock | cheek on the comb, down and toward the face side | [0.0, -80.0, -40.0] | PAHT-CF, 40% | 108.39 | pass | [-277.6, -24.2, 11.6] (walls) | 634.1 | 0.047 |
| grip_torque | main_body | trigger hand twists and pulls the grip (the grip is its own part now; this is its load arriving on the main body's underside) | [-150.0, -100.0, 60.0] | PAHT-CF, 50% | 59.62 | pass | [-74.3, -50.4, 18.3] (walls) | 97.75 | 0.009 |
| hook_tip_up | rear_stock | 250 N up at the bottom hook's tip (JNT-9), the last 15 mm only | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 4.53 | pass | [-236.3, -61.2, 0.4] (infill) | 4.53 | 2.599 |
| hook_tip_down | rear_stock | 25 kg hung from the bottom hook's tip, final plastic | [0.0, -250.0, 0.0] | PAHT-CF, 40% | 4.68 | pass | [-374.3, -135.6, 9.2] (walls) | 9.7 | 2.599 |
| proof_hook_tip | rear_stock | proof load D5, 25 kg hung from the bottom hook's tip, PETG | [0.0, -250.0, 0.0] | PETG, 40% | 2.42 | pass | [-374.3, -135.6, 9.2] (walls) | 4.26 | 4.479 |
| proof_top_hook | rear_stock | proof load D5, 25 kg hung from the top hook's tip, PETG | [0.0, -250.0, 0.0] | PETG, 40% | 3.16 | pass | [-382.6, 32.1, -0.2] (walls) | 5.32 | 1.932 |
| butt_side_knock | rear_stock | knocked sideways at the butt, same force as at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 4.14 | pass | [-251.5, -19.0, 11.6] (walls) | 9.66 | 2.651 |
| rear_channel_hook | rear_stock | the beam prying in the rear stock's channel, 250 N up at the bottom hook's tip | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 3.49 | pass | [-224.9, -67.4, 5.4] (walls) | 5.17 | 1.6 |
| front_channel_side | forestock | the beam prying in the forestock's channel, 150 N sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 30.04 | pass | [350.6, -38.8, 21.2] (walls) | 40.59 | 0.13 |
| rear_socket_hook_up | main_body | the rear beam prying in the main body's socket, 250 N up at the bottom hook's tip | [0.0, 250.0, 0.0] | PAHT-CF, 50% | 2.61 | pass | [-154.3, -26.4, 10.4] (walls) | 5.61 | 3.626 |
| rear_socket_hook_down | main_body | the same, 25 kg hung from the hook's tip | [0.0, -250.0, 0.0] | PAHT-CF, 50% | 2.41 | pass | [-154.7, -45.3, 10.4] (walls) | 5.58 | 3.685 |
| rear_socket_side | main_body | the rear beam prying in its socket, 150 N sideways at the butt | [0.0, 0.0, -150.0] | PAHT-CF, 50% | 5.51 | pass | [2.6, -18.1, -22.3] (walls) | 11.15 | 1.513 |
| front_socket_hand | main_body | the front beam prying in its socket, support hand 250 N up | [0.0, 250.0, 0.0] | PAHT-CF, 50% | 4.83 | pass | [214.2, -18.5, 9.7] (walls) | 14.04 | 0.301 |
| front_socket_side | main_body | the front beam prying in its socket, 150 N sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 50% | 5.62 | pass | [214.7, -19.9, -10.7] (walls) | 14.26 | 0.407 |
| grip_pull | grip_guard | trigger hand pulls down, forward and sideways on the grip (grip_torque's force, worst signs) | [150.0, -100.0, 60.0] | PAHT-CF, 60% | 8.59 | pass | [-90.9, -56.4, -2.5] (walls) | 18.76 | 0.82 |
| guard_side_knock | grip_guard | trigger guard bar knocked sideways | [0.0, 0.0, -150.0] | PAHT-CF, 60% | 6.53 | pass | [49.5, -49.6, -7.0] (walls) | 20.05 | 0.847 |
| block_palm | standing_block | standing, the rifle's weight on the palm with a 5 g jolt (4.5 kg x 9.81 x 5 = 221 N, rounded up) | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 146.0 | pass | [41.1, -104.7, 7.5] (infill) | 146.0 | 0.003 |
| block_side | standing_block | block knocked sideways at its bottom edge | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 58.89 | pass | [43.5, -100.7, 15.8] (walls) | 72.94 | 0.016 |

## Joints (PAHT-CF)

Hand calculations (`joint_checks.py`), gate SF 2.0. Loads, sizes, friction and strengths are assumptions listed in `fea_cases.yaml` under `joints:`.

### Beams and sockets

Slotted bar: yield 110 MPa (6063-T5 minimum, unconfirmed: from memory, and the bar's temper is not known). The T6 column uses 170 MPa, also unconfirmed, and is not gated on. Section modulus 653 mm³, unconfirmed.
Rear bar: yield 240 MPa (solid 6061-T6 or 6082-T6 bar, minimum, rounded down; from web search results, the certificate must confirm it). Section modulus 1333 mm³, plain geometry.
The bar is taken to carry the whole moment. Worst of three wall stiffnesses. Movement is at the load point from the joint alone; the play part goes away while the screws hold.

| Load | Joint | Force (N) | Moment (N·m) | Bar stress (MPa) | Bar SF | Bar SF if T6 | Socket pressure (MPa) | Pressure SF | Movement (mm) | of it play (mm) | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| harness_hang | front | [200.0, 0.0, 100.0] | 12.6 | 20.5 | 5.36 | 8.28 | 8.12 | 8.62 | 1.42 (up to 1.6) | 0.78 | pass |
| sling_prone | front | [-230.0, -95.0, 0.0] | 23.3 | 35.7 | 3.08 | 4.76 | 11.03 | 6.35 | 1.69 (up to 1.93) | 0.66 | pass |
| forend_hand_prone | front | [0.0, 250.0, 0.0] | 24.9 | 38.3 | 2.87 | 4.44 | 13.41 | 5.22 | 1.12 (up to 1.33) | 0.42 | pass |
| forend_side_knock | front | [0.0, 0.0, -150.0] | 39.1 | 59.9 | 1.84 | 2.84 | 15.85 | 4.42 | 3.72 (up to 4.31) | 1.1 | **FAIL** |
| butt_hook_proof | rear | [0.0, 250.0, 0.0] | 74.0 | 55.6 | 4.32 | as given | 10.87 | 6.44 | 4.84 (up to 6.15) | 2.14 | pass |
| hook_tip_hang | rear | [0.0, -250.0, 0.0] | 74.0 | 55.6 | 4.32 | as given | 10.87 | 6.44 | 4.84 (up to 6.15) | 2.14 | pass |
| shoulder_push | rear | [300.0, 0.0, 0.0] | 7.2 | 5.4 | 44.43 | as given | 3.01 | 23.29 | 1.84 (up to 2.02) | 1.59 | pass |
| cheek_press | rear | [0.0, -80.0, -40.0] | 11.7 | 11.8 | 20.33 | as given | 3.41 | 20.51 | 1.5 (up to 1.66) | 0.94 | pass |
| butt_side_knock | rear | [0.0, 0.0, -150.0] | 33.1 | 24.9 | 9.63 | as given | 6.32 | 11.08 | 2.58 (up to 3.1) | 1.59 | pass |
| rear_harness_pull | rear | [-221.0, 0.0, 0.0] | 1.1 | 1.4 | 173.73 | as given | 0.91 | 76.97 | 0.65 (up to 0.67) | 0.7 | pass |
| proof_hook_tip | rear | [0.0, -250.0, 0.0] | 73.8 | 55.3 | 4.34 | as given | 8.46 | 3.55 | 3.16 (up to 4.0) | 1.46 | pass |
| proof_hook_tip_free20 | rear | [0.0, -250.0, 0.0] | 78.8 | 59.1 | 4.06 | as given | 8.46 | 3.55 | 3.71 (up to 4.55) | 1.46 | pass |
| proof_top_hook | rear | [0.0, -250.0, 0.0] | 64.0 | 48.0 | 5.0 | as given | 7.43 | 4.04 | 2.5 (up to 3.12) | 1.26 | pass |

### T-nut grip

Screw thread in the nut: 3.2 mm of 4.2 mm, 2.4 mm counted. One screw lets go at: nut thread 7917 N, screw thread 9818 N, screw shank 5112 N, slot lips 1467 N. Weakest: slot lips.
The design gives no tightening torque. 1.0 N·m is assumed: 1000 N of clamp, 500 N kept after the plastic settles, 30.3 MPa under the head (SF 2.31). Above 1.15 N·m the head pressure SF drops below 2.0.

Rear bar, no nuts: 5.0 mm of screw in the bar's own thread, 4.2 mm counted. One screw lets go at: bar thread 9005 N, screw thread 17182 N, screw shank 5112 N.

| Screw | Pull (N) | Weakest | Holds (N) | SF | Result |
|---|---|---|---|---|---|
| sling_bolt | 261 | slot lips | 1467 | 5.62 | pass |
| grip_screw | 339 | head on print | 2309 | 6.81 | pass |
| block_lock | 244 | head on print | 2309 | 9.47 | pass |

### Slip along the beams

With T-nuts only screw friction stops a part from sliding off its bar. SF is on sliding off; first slip is the start of play.

| Group | Screws | Pull (N) | From | First slip SF | Slide-off SF | Torque needed for SF 2 (N·m) | Torque limit (N·m) | Result |
|---|---|---|---|---|---|---|---|---|
| front_forestock | 4 | 200 | harness_hang | 2.0 | 4.0 | 0.5 | 1.15 | pass |
| front_main_body | 3 | 200 | harness_hang | 1.5 | 3.0 | 0.67 | 1.15 | pass |
| rear_rear_stock | 4 | 221 | rear_harness_pull | 1.81 | 3.8 | 1.1 | 1.15 | pass |
| rear_main_body | 2 | 221 | rear_harness_pull | 0.9 | 3.98 | 2.21 | 1.15 | pass |

Threads in the rear bar: after the first slip the part moves by the hole's play at most, then the screws stand in the way. Their Slide-off SF above is for one screw taking the whole pull; the torque needed is for friction alone, and they don't depend on it.

| Group | Print wall against the screw (mm) | Play (mm) | Bearing (MPa) | Screw bending (MPa) | SF, one screw | SF, all screws |
|---|---|---|---|---|---|---|
| rear_rear_stock | 4.8 | 0.5 | 9.2 | 83 | 3.8 | 15.2 |
| rear_main_body | 6.9 | 0.5 | 6.4 | 113 | 3.98 | 7.96 |

### Standing block dovetail

150 N sideways at the block's bottom edge plus the rifle's weight pulling it off. Neck bending 4.11 MPa, tail pull 288.75 N, lip shear 0.91 MPa: SF 7.4 (pass).

### Proof load: predicted movement at the hook tip

For comparison with the reading in issue #117. Tight: the screws hold the play out. Loose: all the play plus the softest walls. Springback should return everything but the play. Load a few kg first and zero there, or the play reads as permanent set.

| Load | Part flex (mm) | Beam and walls (mm) | Play (mm) | Total, tight (mm) | Total, loose (mm) | Part SF | Beam SF |
|---|---|---|---|---|---|---|---|
| hook_tip: bottom hook, vice at the joint face, 250 N | 3.9 | 1.7 | 1.46 | 5.6 | 7.9 | 2.42 | 4.34 |
| hook_tip_free20: bottom hook, 20 mm of bare beam, 250 N | 3.9 | 2.25 | 1.46 | 6.2 | 8.5 | 2.42 | 4.06 |
| top_hook: top hook, vice at the joint face, 250 N | 1.64 | 1.24 | 1.26 | 2.9 | 4.8 | 3.16 | 5.0 |

### Drops

Whole rifle (4.5 kg), rigid floor, all the energy into the part named (and the beam where the landing bends a joint). Pessimistic for snow or mud. Elastic only: past SF 1 the aluminium bends and the plastic cracks.

| Landing | Limit | Height at SF 1 (mm) | Height at SF 2 (mm) | Target (mm) | Peak force there (N) | SF there | Result |
|---|---|---|---|---|---|---|---|
| butt_flat: straight down on the butt plate | rear_stock | 133.2 | 33.3 | 1000 | 16910 | 0.36 | **FAIL** |
| hook_tip: down on the bottom hook's tip | beam | 262.2 | 65.6 | 1000 | 2154 | 0.5 | **FAIL** |
| nose_side: falls over sideways onto the nose | beam | 15.1 | 3.8 | 500 | 1633 | 0.17 | **FAIL** |
| butt_side: falls over sideways onto the butt | rear_stock | 88.3 | 22.1 | 500 | 1522 | 0.41 | **FAIL** |
| block_down: down on the standing block | standing_block | 105.3 | 26.3 | 500 | 79594 | 0.46 | **FAIL** |


## Suggestions (advice only)

Regions below 5% utilisation in every case, deeper than 2.0 mm, outside locked zones and 4.0 mm from any bought part. Interior material is already infill, so a candidate is worth a pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram and Darren's OK, as a parameter change, then the normal gates.

## Move material (strength for the same weight)

Parts below SF 4.0 get suggestions to thicken their hot spots (utilisation at least 50% of the part's peak) with material taken from idle regions, so weight stays the same. Volumes are a starting size, not a calculation: rerun the check after the change.

- forestock: SF 30.04, no reinforcement needed. Hot spots: harness boss walls and lip (peak 0.05), forend depth / belly (peak 0.04), forend nose (peak 0.02).
- hand_stop: SF 31.82, no reinforcement needed. Hot spots: sling slot floor (peak 0.05).
### rear_stock (SF 3.49)
- Add about 2.5 cm³ at the rear stock teardrop windows (fork_drop_r, fork_drops_r) near [-238.3, -51.0, 3.9]; remove the same from the rear stock body width (butt_w) near [-190.1, -31.5, 0.1].
- Add about 2.3 cm³ at the lower butt hook section (hook_thickness, hook_tip_t, hook_sweep_r) near [-387.1, -144.0, 0.3]; remove the same from the fork lower arm into the hook root (fork_arm_t, fork_arm_r) near [-322.1, -68.8, 0.1].

- main_body: SF 2.41, no lever here to move material with. Hot spots: wrist behind the action (peak 0.76), action bed (peak 0.47).
- grip_guard: SF 6.53, no reinforcement needed. Hot spots: no lever (peak 0.27).
- standing_block: SF 58.89, no reinforcement needed. Hot spots: no lever (peak 0.02).
## Idle material by lever

### forestock: 143.4 of 461.7 cm³ below threshold
- 66.8 cm³ around [288.8, -32.5, 7.0] (X 235.0..374.5), nearest lever: forend depth / belly (forend_fore_depth, belly_h)
- 56.6 cm³ around [461.2, -26.1, -2.2] (X 416.2..491.5), nearest lever: forend nose (forend_tip, tip_rake)
- 20.1 cm³ around [396.5, -28.5, 4.5] (X 358.8..434.3), nearest lever: harness boss walls and lip (mini_wall, mini_boss_h, mini_lip_t)

### hand_stop: 0.0 of 55.9 cm³ below threshold
Nothing large enough to matter.

### rear_stock: 116.6 of 454.2 cm³ below threshold
- 56.0 cm³ around [-288.1, -37.5, 0.0] (X -334.0..-217.6), nearest lever: rear stock teardrop windows (fork_drop_r, fork_drops_r)
- 32.4 cm³ around [-190.1, -31.5, 0.1] (X -248.4..-160.0), nearest lever: rear stock body width (butt_w)
- 28.2 cm³ around [-322.1, -68.8, 0.1] (X -335.1..-294.7), nearest lever: fork lower arm into the hook root (fork_arm_t, fork_arm_r)

### main_body: 14.1 of 573.9 cm³ below threshold
- 12.5 cm³ around [133.6, -45.8, -1.1] (X -35.3..148.8), nearest lever: action bed (act_bed_w)

### grip_guard: 156.2 of 216.0 cm³ below threshold
- 156.2 cm³ around [-36.0, -90.7, 0.2] (X -116.9..47.7), nearest lever: none defined

### standing_block: 34.6 of 55.3 cm³ below threshold
- 34.6 cm³ around [46.9, -105.2, 0.1] (X 4.5..70.4), nearest lever: none defined

