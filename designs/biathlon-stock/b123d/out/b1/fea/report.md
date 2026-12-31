# Strength check: b1 (PAHT-CF, walls + infill)

**Estimates for a qualified person to review, not a rating. Not for live ammunition** (epic #102).

Geometry: revision r68, parameters `4879252d5c90`, STEP hashes bungee_clamp `5668de5a790d`, forestock `2c4ed310b2e0`, grip_guard `2dc266b6f274`, hand_stop `32925b9716c1`, main_body `8105803b6338`, rear_stock `3903d0614c09`, standing_block `9f71cfc8b07c`. `fea_check.py <build> --check-version` says whether these results still belong to the build.

Below the gate (SF 2.0): proof_hook_tip, rear_socket_hook_up, rear_socket_hook_down, joints/systems: forend_side_knock, joints/systems: butt_hook_proof, joints/systems: hook_tip_hang, joints/systems: proof_hook_tip, joints/systems: proof_hook_tip_free20, joints/systems: proof_top_hook, joints/slip: rear_main_body, joints/drops: butt_flat, joints/drops: hook_tip, joints/drops: nose_side, joints/drops: butt_side, joints/drops: block_down.
Not run: nothing, every case ran.

## Printed parts

Loads are estimates; the safety factor is on the weakest printed direction (layers), gate 2.0. Design peak = highest utilisation averaged over a 2.0 mm sphere (critical-distance volume method, so it doesn't depend on mesh size), for elements more than 3.0 mm from the held surfaces, where stress is singular; the raw max is in results.json). Walls are solid plastic; behind them infill of density d counts as d^2.0 of the stiffness and d^1.5 of the strength.

Strength zones counted as solid, read back from the print files: forestock: hand stop key pocket and sling bolt, harness boss; main_body: front side screw, right, front side screw, left, rear side screw, right, rear side screw, left, underside screw; rear_stock: hook, comb arm and struts.

| Case | Part | Why | Load (N) | Plastic | Design SF | Result | Worst at (X, Y, Z) | Infill SF | Max disp (mm) |
|---|---|---|---|---|---|---|---|---|---|
| harness_hang | forestock | rifle (~4 kg) carried on the back, muzzle up, 5 g ski shock on the harness boss, plus a side pull | [200.0, 0.0, 100.0] | PAHT-CF, 40% | 32.45 | pass | [404.9, -24.1, 32.3] (walls) | 154.06 | 0.013 |
| sling_prone | hand_stop | prone sling pull on the hand stop slot, toward the shooter and down | [-230.0, -95.0, 0.0] | PAHT-CF, 100% | 31.83 | pass | [363.0, -63.6, -20.6] (walls) | - | 0.01 |
| butt_hook_proof | rear_stock | 250 N proof load up into the lower butt hook (armpit) | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 10.27 | pass | [-392.9, -159.7, 0.8] (walls) | 40.59 | 1.123 |
| recoil | main_body | .22 LR recoil through the action bed (small; checks the bed and the backbone seats) | [-50.0, -20.0, 0.0] | PAHT-CF, 50% | 446.79 | pass | [9.2, -16.3, -20.8] (walls) | 927.21 | 0.003 |
| forend_hand_prone | forestock | prone, the support hand presses up behind the hand stop | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 234.16 | pass | [316.6, -44.8, 11.5] (infill) | 234.16 | 0.002 |
| forend_side_knock | forestock | knocked sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 82.14 | pass | [472.7, -18.9, -1.3] (walls) | 104.34 | 0.01 |
| shoulder_push | rear_stock | butt plate pushed into the shoulder | [300.0, 0.0, 0.0] | PAHT-CF, 40% | 20.91 | pass | [-336.6, 1.1, -2.2] (walls) | 126.04 | 0.248 |
| cheek_press | rear_stock | cheek on the comb, down and toward the face side | [0.0, -80.0, -40.0] | PAHT-CF, 40% | 107.02 | pass | [-276.9, -23.6, 11.8] (walls) | 547.67 | 0.047 |
| grip_torque | main_body | trigger hand twists and pulls the grip (the grip is its own part now; this is its load arriving on the main body's underside) | [-150.0, -100.0, 60.0] | PAHT-CF, 50% | 62.98 | pass | [-70.3, -49.9, 18.6] (walls) | 119.26 | 0.009 |
| hook_tip_up | rear_stock | 250 N up at the bottom hook's tip (JNT-9), the last 15 mm only | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 2.18 | pass | [-411.4, -160.7, -3.2] (walls) | 4.35 | 4.072 |
| hook_tip_down | rear_stock | 25 kg hung from the bottom hook's tip, final plastic | [0.0, -250.0, 0.0] | PAHT-CF, 40% | 2.11 | pass | [-419.4, -149.8, 2.6] (walls) | 9.49 | 4.072 |
| proof_hook_tip | rear_stock | proof load D5, 25 kg hung from the bottom hook's tip, PETG | [0.0, -250.0, 0.0] | PETG, 40% | 1.09 | **FAIL** | [-419.4, -149.8, 2.6] (walls) | 4.13 | 6.654 |
| proof_top_hook | rear_stock | proof load D5, 25 kg hung from the top hook's tip, PETG | [0.0, -250.0, 0.0] | PETG, 40% | 3.07 | pass | [-374.9, 15.0, 3.8] (walls) | 5.16 | 1.946 |
| butt_side_knock | rear_stock | knocked sideways at the butt, same force as at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 3.88 | pass | [-250.7, -21.1, 8.7] (walls) | 11.51 | 2.655 |
| rear_channel_hook | rear_stock | the beam prying in the rear stock's channel, 250 N up at the bottom hook's tip | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 2.18 | pass | [-411.4, -160.7, -3.2] (walls) | 6.69 | 3.106 |
| front_channel_side | forestock | the beam prying in the forestock's channel, 150 N sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 29.45 | pass | [350.5, -40.4, 22.5] (walls) | 35.57 | 0.13 |
| rear_socket_hook_up | main_body | the rear beam prying in the main body's socket, 250 N up at the bottom hook's tip | [0.0, 250.0, 0.0] | PAHT-CF, 50% | 1.92 | **FAIL** | [-139.7, -26.7, 10.4] (walls) | 5.78 | 3.209 |
| rear_socket_hook_down | main_body | the same, 25 kg hung from the hook's tip | [0.0, -250.0, 0.0] | PAHT-CF, 50% | 1.51 | **FAIL** | [-139.7, -45.3, 10.4] (walls) | 5.76 | 3.304 |
| rear_socket_side | main_body | the rear beam prying in its socket, 150 N sideways at the butt | [0.0, 0.0, -150.0] | PAHT-CF, 50% | 5.49 | pass | [4.2, -17.8, -23.0] (walls) | 11.89 | 1.369 |
| front_socket_hand | main_body | the front beam prying in its socket, support hand 250 N up | [0.0, 250.0, 0.0] | PAHT-CF, 50% | 4.73 | pass | [214.2, -18.5, 9.7] (walls) | 15.13 | 0.301 |
| front_socket_side | main_body | the front beam prying in its socket, 150 N sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 50% | 5.73 | pass | [214.7, -19.9, -10.7] (walls) | 12.62 | 0.406 |
| grip_pull | grip_guard | trigger hand pulls down, forward and sideways on the grip (grip_torque's force, worst signs) | [150.0, -100.0, 60.0] | PAHT-CF, 60% | 8.59 | pass | [-90.9, -56.4, -2.5] (walls) | 18.76 | 0.82 |
| guard_side_knock | grip_guard | trigger guard bar knocked sideways | [0.0, 0.0, -150.0] | PAHT-CF, 60% | 6.53 | pass | [49.5, -49.6, -7.0] (walls) | 20.05 | 0.847 |
| block_palm | standing_block | standing, the rifle's weight on the palm with a 5 g jolt (4.5 kg x 9.81 x 5 = 221 N, rounded up) | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 145.81 | pass | [41.1, -104.7, 7.5] (infill) | 145.81 | 0.003 |
| block_side | standing_block | block knocked sideways at its bottom edge | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 58.99 | pass | [43.5, -100.7, 15.8] (walls) | 73.12 | 0.016 |

## Joints (PAHT-CF)

Hand calculations (`joint_checks.py`), gate SF 2.0. Loads, sizes, friction and strengths are assumptions listed in `fea_cases.yaml` under `joints:`.

### Beams and sockets

Bar yield 110 MPa (6063-T5 minimum, unconfirmed: from memory, and the bar's temper is not known). The T6 column uses 170 MPa, also unconfirmed, and is not gated on. Section modulus 653 mm³, unconfirmed. The beam is taken to carry the whole moment. Worst of three wall stiffnesses. Movement is at the load point from the joint alone; the play part goes away while the screws hold.

| Load | Joint | Force (N) | Moment (N·m) | Beam stress (MPa) | Beam SF (T5) | Beam SF if T6 | Socket pressure (MPa) | Pressure SF | Movement (mm) | of it play (mm) | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| harness_hang | front | [200.0, 0.0, 100.0] | 12.6 | 20.5 | 5.36 | 8.28 | 8.12 | 8.62 | 1.42 (up to 1.6) | 0.78 | pass |
| sling_prone | front | [-230.0, -95.0, 0.0] | 23.3 | 35.7 | 3.08 | 4.76 | 11.03 | 6.35 | 1.69 (up to 1.93) | 0.66 | pass |
| forend_hand_prone | front | [0.0, 250.0, 0.0] | 24.9 | 38.3 | 2.87 | 4.44 | 13.41 | 5.22 | 1.12 (up to 1.33) | 0.42 | pass |
| forend_side_knock | front | [0.0, 0.0, -150.0] | 39.1 | 59.9 | 1.84 | 2.84 | 15.85 | 4.42 | 3.72 (up to 4.31) | 1.1 | **FAIL** |
| butt_hook_proof | rear | [0.0, 250.0, 0.0] | 77.7 | 119.0 | 0.92 | 1.43 | 27.29 | 2.57 | 6.82 (up to 8.53) | 2.15 | **FAIL** |
| hook_tip_hang | rear | [0.0, -250.0, 0.0] | 77.7 | 119.0 | 0.92 | 1.43 | 27.29 | 2.57 | 6.82 (up to 8.53) | 2.15 | **FAIL** |
| shoulder_push | rear | [300.0, 0.0, 0.0] | 7.2 | 11.0 | 9.98 | 15.42 | 4.79 | 14.61 | 2.03 (up to 2.23) | 1.63 | pass |
| cheek_press | rear | [0.0, -80.0, -40.0] | 13.0 | 26.8 | 4.11 | 6.35 | 7.8 | 8.98 | 1.81 (up to 2.03) | 1.01 | pass |
| butt_side_knock | rear | [0.0, 0.0, -150.0] | 35.4 | 54.2 | 2.03 | 3.14 | 15.3 | 4.57 | 3.36 (up to 4.04) | 1.63 | pass |
| rear_harness_pull | rear | [-221.0, 0.0, 0.0] | 1.1 | 3.0 | 36.67 | 56.67 | 1.63 | 43.07 | 0.74 (up to 0.77) | 0.78 | pass |
| proof_hook_tip | rear | [0.0, -250.0, 0.0] | 77.5 | 118.7 | 0.93 | 1.43 | 15.82 | 1.9 | 4.06 (up to 4.64) | 1.29 | **FAIL** |
| proof_hook_tip_free20 | rear | [0.0, -250.0, 0.0] | 82.5 | 126.4 | 0.87 | 1.35 | 15.82 | 1.9 | 5.28 (up to 5.86) | 1.29 | **FAIL** |
| proof_top_hook | rear | [0.0, -250.0, 0.0] | 67.8 | 103.8 | 1.06 | 1.64 | 13.71 | 2.19 | 3.2 (up to 3.63) | 1.13 | **FAIL** |

### T-nut grip

Screw thread in the nut: 3.2 mm of 4.2 mm, 2.4 mm counted. One screw lets go at: nut thread 7917 N, screw thread 9818 N, screw shank 5112 N, slot lips 1467 N. Weakest: slot lips.
The design gives no tightening torque. 1.0 N·m is assumed: 1000 N of clamp, 500 N kept after the plastic settles, 30.3 MPa under the head (SF 2.31). Above 1.15 N·m the head pressure SF drops below 2.0.

| Screw | Pull (N) | Weakest | Holds (N) | SF | Result |
|---|---|---|---|---|---|
| sling_bolt | 261 | slot lips | 1467 | 5.62 | pass |
| grip_screw | 339 | slot lips | 1467 | 4.32 | pass |
| block_lock | 244 | head on print | 2309 | 9.47 | pass |

### Slip along the beams

Only screw friction stops a part from sliding off its beam. SF is on sliding off; first slip is the start of play.

| Group | Screws | Pull (N) | From | First slip SF | Slide-off SF | Torque needed for SF 2 (N·m) | Torque limit (N·m) | Result |
|---|---|---|---|---|---|---|---|---|
| front_forestock | 4 | 200 | harness_hang | 2.0 | 4.0 | 0.5 | 1.15 | pass |
| front_main_body | 3 | 200 | harness_hang | 1.5 | 3.0 | 0.67 | 1.15 | pass |
| rear_rear_stock | 4 | 221 | rear_harness_pull | 1.81 | 3.62 | 0.55 | 1.15 | pass |
| rear_main_body | 2 | 221 | rear_harness_pull | 0.9 | 1.81 | 1.1 | 1.15 | **FAIL** |

### Standing block dovetail

150 N sideways at the block's bottom edge plus the rifle's weight pulling it off. Neck bending 4.11 MPa, tail pull 288.75 N, lip shear 0.91 MPa: SF 7.4 (pass).

### Proof load: predicted movement at the hook tip

For comparison with the reading in issue #117. Tight: the screws hold the play out. Loose: all the play plus the softest walls. Springback should return everything but the play. Load a few kg first and zero there, or the play reads as permanent set.

| Load | Part flex (mm) | Beam and walls (mm) | Play (mm) | Total, tight (mm) | Total, loose (mm) | Part SF | Beam SF |
|---|---|---|---|---|---|---|---|
| hook_tip: bottom hook, vice at the joint face, 250 N | 5.75 | 2.77 | 1.29 | 8.5 | 10.4 | 1.09 | 0.93 (**past yield: it may stay bent**) |
| hook_tip_free20: bottom hook, 20 mm of bare beam, 250 N | 5.75 | 3.99 | 1.29 | 9.7 | 11.6 | 1.09 | 0.87 (**past yield: it may stay bent**) |
| top_hook: top hook, vice at the joint face, 250 N | 1.66 | 2.07 | 1.13 | 3.7 | 5.3 | 3.07 | 1.06 |

### Drops

Whole rifle (4.5 kg), rigid floor, all the energy into the part named (and the beam where the landing bends a joint). Pessimistic for snow or mud. Elastic only: past SF 1 the aluminium bends and the plastic cracks.

| Landing | Limit | Height at SF 1 (mm) | Height at SF 2 (mm) | Target (mm) | Peak force there (N) | SF there | Result |
|---|---|---|---|---|---|---|---|
| butt_flat: straight down on the butt plate | rear_stock | 136.2 | 34.0 | 1000 | 17044 | 0.37 | **FAIL** |
| hook_tip: down on the bottom hook's tip | beam | 19.6 | 4.9 | 1000 | 1687 | 0.14 | **FAIL** |
| nose_side: falls over sideways onto the nose | beam | 15.1 | 3.8 | 500 | 1633 | 0.17 | **FAIL** |
| butt_side: falls over sideways onto the butt | beam | 26.4 | 6.6 | 500 | 1370 | 0.22 | **FAIL** |
| block_down: down on the standing block | standing_block | 105.0 | 26.2 | 500 | 79594 | 0.46 | **FAIL** |


## Suggestions (advice only)

Regions below 5% utilisation in every case, deeper than 2.0 mm, outside locked zones and 4.0 mm from any bought part. Interior material is already infill, so a candidate is worth a pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram and Darren's OK, as a parameter change, then the normal gates.

## Move material (strength for the same weight)

Parts below SF 4.0 get suggestions to thicken their hot spots (utilisation at least 50% of the part's peak) with material taken from idle regions, so weight stays the same. Volumes are a starting size, not a calculation: rerun the check after the change.

- forestock: SF 29.45, no reinforcement needed. Hot spots: harness boss walls and lip (peak 0.05), forend depth / belly (peak 0.04), forend nose (peak 0.03).
- hand_stop: SF 31.83, no reinforcement needed. Hot spots: sling slot floor (peak 0.05).
### rear_stock (SF 2.11)
- Add about 6.0 cm³ at the lower butt hook section (hook_thickness, hook_tip_t, hook_sweep_r) near [-404.6, -153.1, -0.1]; remove the same from the rear stock teardrop windows (fork_drop_r, fork_drops_r) near [-286.5, -34.9, 0.1].

- main_body: SF 1.51, **below the gate**, and no lever here to move material with. Hot spots: wrist behind the action (peak 1.35), action bed (peak 0.47).
- grip_guard: SF 6.53, no reinforcement needed. Hot spots: no lever (peak 0.27).
- standing_block: SF 58.99, no reinforcement needed. Hot spots: no lever (peak 0.02).
## Idle material by lever

### forestock: 144.0 of 461.7 cm³ below threshold
- 67.3 cm³ around [288.1, -32.4, 6.9] (X 235.0..374.8), nearest lever: forend depth / belly (forend_fore_depth, belly_h)
- 56.7 cm³ around [461.1, -26.2, -2.3] (X 415.5..491.5), nearest lever: forend nose (forend_tip, tip_rake)
- 20.0 cm³ around [395.1, -28.9, 4.4] (X 358.2..434.1), nearest lever: harness boss walls and lip (mini_wall, mini_boss_h, mini_lip_t)

### hand_stop: 0.0 of 55.9 cm³ below threshold
Nothing large enough to matter.

### rear_stock: 111.2 of 459.1 cm³ below threshold
- 52.3 cm³ around [-286.5, -34.9, 0.1] (X -334.9..-217.4), nearest lever: rear stock teardrop windows (fork_drop_r, fork_drops_r)
- 37.4 cm³ around [-318.9, -71.9, -0.0] (X -335.1..-284.2), nearest lever: fork lower arm into the hook root (fork_arm_t, fork_arm_r)
- 21.5 cm³ around [-194.5, -26.6, 0.4] (X -248.6..-160.0), nearest lever: rear stock body width (butt_w)

### main_body: 14.1 of 554.8 cm³ below threshold
- 12.5 cm³ around [132.8, -46.3, -0.4] (X -38.1..147.0), nearest lever: action bed (act_bed_w)

### grip_guard: 156.2 of 216.0 cm³ below threshold
- 156.2 cm³ around [-36.0, -90.7, 0.2] (X -117.0..47.7), nearest lever: none defined

### standing_block: 34.6 of 55.3 cm³ below threshold
- 34.6 cm³ around [46.9, -105.2, 0.1] (X 4.5..70.4), nearest lever: none defined

