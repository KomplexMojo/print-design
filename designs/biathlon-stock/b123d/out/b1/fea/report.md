# Strength check: b1 (PAHT-CF, walls + infill)

**Estimates for a qualified person to review, not a rating. Not for live ammunition** (epic #102).

Geometry: revision r70, parameters `374d2d49e269`, STEP hashes bungee_clamp `5668de5a790d`, forestock `43c4ad0efd82`, grip_guard `af071fe46093`, hand_stop `3c6924544414`, main_body `31d29d8525d7`, rear_stock `2c1e097f64fe`, standing_block `9f71cfc8b07c`. `fea_check.py <build> --check-version` says whether these results still belong to the build.

Below the gate (SF 2.0): joints/drops: butt_flat, joints/drops: hook_tip, joints/drops: nose_side, joints/drops: butt_side, joints/drops: block_down.
Not run: nothing, every case ran.

## Printed parts

Loads are estimates; the safety factor is on the weakest printed direction (layers), gate 2.0. Design peak = highest utilisation averaged over a 2.0 mm sphere (critical-distance volume method, so it doesn't depend on mesh size), for elements more than 3.0 mm from the held surfaces, where stress is singular; the raw max is in results.json). Walls are solid plastic; behind them infill of density d counts as d^2.0 of the stiffness and d^1.5 of the strength.

Strength zones counted as solid, read back from the print files: forestock: hand stop key pocket and sling bolt, harness boss; main_body: front side screw, right, front side screw, left, rear side screw, right, rear side screw, left, underside screw; rear_stock: hook, comb arm and struts.

| Case | Part | Why | Load (N) | Plastic | Design SF | Result | Worst at (X, Y, Z) | Infill SF | Max disp (mm) |
|---|---|---|---|---|---|---|---|---|---|
| harness_hang | forestock | rifle (~4 kg) carried on the back, muzzle up, 5 g ski shock on the harness boss, plus a side pull | [200.0, 0.0, 100.0] | PAHT-CF, 40% | 33.56 | pass | [404.8, -23.7, 32.3] (walls) | 140.94 | 0.013 |
| sling_prone | hand_stop | prone sling pull on the hand stop slot, toward the shooter and down | [-230.0, -95.0, 0.0] | PAHT-CF, 100% | 31.83 | pass | [363.0, -63.6, -20.6] (walls) | - | 0.01 |
| butt_hook_proof | rear_stock | 250 N proof load up into the lower butt hook (armpit) | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 9.77 | pass | [-374.3, -135.6, 9.2] (walls) | 40.4 | 1.007 |
| recoil | main_body | .22 LR recoil through the action bed (small; checks the bed and the backbone seats) | [-50.0, -20.0, 0.0] | PAHT-CF, 50% | 446.78 | pass | [8.7, -16.2, -20.3] (walls) | 908.91 | 0.003 |
| forend_hand_prone | forestock | prone, the support hand presses up behind the hand stop | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 283.99 | pass | [306.0, -42.6, -16.2] (walls) | 295.06 | 0.002 |
| forend_side_knock | forestock | knocked sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 73.01 | pass | [471.9, -18.1, -0.1] (walls) | 99.26 | 0.01 |
| shoulder_push | rear_stock | butt plate pushed into the shoulder | [300.0, 0.0, 0.0] | PAHT-CF, 40% | 21.28 | pass | [-338.8, 3.3, -3.8] (walls) | 114.2 | 0.25 |
| cheek_press | rear_stock | cheek on the comb, down and toward the face side | [0.0, -80.0, -40.0] | PAHT-CF, 40% | 109.32 | pass | [-277.1, -23.0, 8.1] (walls) | 635.27 | 0.047 |
| grip_torque | main_body | trigger hand twists and pulls the grip (the grip is its own part now; this is its load arriving on the main body's underside) | [-150.0, -100.0, 60.0] | PAHT-CF, 50% | 62.41 | pass | [-79.3, -51.1, 17.3] (walls) | 107.95 | 0.009 |
| hook_tip_up | rear_stock | 250 N up at the bottom hook's tip (JNT-9), the last 15 mm only | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 4.68 | pass | [-374.3, -135.6, 9.2] (walls) | 4.77 | 2.595 |
| hook_tip_down | rear_stock | 25 kg hung from the bottom hook's tip, final plastic | [0.0, -250.0, 0.0] | PAHT-CF, 40% | 4.68 | pass | [-374.3, -135.6, 9.2] (walls) | 10.21 | 2.595 |
| proof_hook_tip | rear_stock | proof load D5, 25 kg hung from the bottom hook's tip, PETG | [0.0, -250.0, 0.0] | PETG, 40% | 2.42 | pass | [-374.3, -135.6, 9.2] (walls) | 4.46 | 4.471 |
| proof_top_hook | rear_stock | proof load D5, 25 kg hung from the top hook's tip, PETG | [0.0, -250.0, 0.0] | PETG, 40% | 3.17 | pass | [-382.0, 32.0, 6.4] (walls) | 5.57 | 1.928 |
| butt_side_knock | rear_stock | knocked sideways at the butt, same force as at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 3.75 | pass | [-250.5, -20.8, 9.8] (walls) | 8.64 | 2.651 |
| rear_channel_hook | rear_stock | the beam prying in the rear stock's channel, 250 N up at the bottom hook's tip | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 3.65 | pass | [-226.4, -66.4, -4.8] (walls) | 7.06 | 1.6 |
| front_channel_side | forestock | the beam prying in the forestock's channel, 150 N sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 31.66 | pass | [418.6, -35.6, 24.1] (walls) | 35.51 | 0.131 |
| rear_socket_hook_up | main_body | the rear beam prying in the main body's socket, 250 N up at the bottom hook's tip | [0.0, 250.0, 0.0] | PAHT-CF, 50% | 2.47 | pass | [4.4, -17.7, -19.7] (walls) | 5.82 | 3.635 |
| rear_socket_hook_down | main_body | the same, 25 kg hung from the hook's tip | [0.0, -250.0, 0.0] | PAHT-CF, 50% | 2.46 | pass | [4.4, -17.7, -19.7] (walls) | 5.8 | 3.693 |
| rear_socket_side | main_body | the rear beam prying in its socket, 150 N sideways at the butt | [0.0, 0.0, -150.0] | PAHT-CF, 50% | 5.48 | pass | [3.9, -17.9, -22.8] (walls) | 12.44 | 1.51 |
| front_socket_hand | main_body | the front beam prying in its socket, support hand 250 N up | [0.0, 250.0, 0.0] | PAHT-CF, 50% | 4.8 | pass | [214.7, -18.5, 9.1] (walls) | 15.4 | 0.31 |
| front_socket_side | main_body | the front beam prying in its socket, 150 N sideways at the nose | [0.0, 0.0, -150.0] | PAHT-CF, 50% | 5.92 | pass | [214.2, -38.8, -12.4] (walls) | 11.43 | 0.411 |
| grip_pull | grip_guard | trigger hand pulls down, forward and sideways on the grip (grip_torque's force, worst signs) | [150.0, -100.0, 60.0] | PAHT-CF, 60% | 8.59 | pass | [-90.9, -56.4, -2.5] (walls) | 18.76 | 0.82 |
| guard_side_knock | grip_guard | trigger guard bar knocked sideways | [0.0, 0.0, -150.0] | PAHT-CF, 60% | 6.53 | pass | [49.5, -49.6, -7.0] (walls) | 20.05 | 0.847 |
| block_palm | standing_block | standing, the rifle's weight on the palm with a 5 g jolt (4.5 kg x 9.81 x 5 = 221 N, rounded up) | [0.0, 250.0, 0.0] | PAHT-CF, 40% | 146.69 | pass | [41.1, -104.7, 7.5] (infill) | 146.69 | 0.003 |
| block_side | standing_block | block knocked sideways at its bottom edge | [0.0, 0.0, -150.0] | PAHT-CF, 40% | 59.02 | pass | [43.5, -100.7, 15.8] (walls) | 72.87 | 0.016 |

## Joints (PAHT-CF)

Hand calculations (`joint_checks.py`), gate SF 2.0. Loads, sizes, friction and strengths are assumptions listed in `fea_cases.yaml` under `joints:`.

### Beams and sockets

Slotted bar: yield 170 MPa (6063-T6 by the seller's spec sheet, minimum of EN 755-2 from web search results; no certificate). The T6 column uses 170 MPa, also unconfirmed, and is not gated on. Section modulus 670 mm³, unconfirmed.
Rear bar: yield 240 MPa (solid 6061-T6 or 6082-T6 bar, minimum, rounded down; from web search results, the certificate must confirm it). Section modulus 1333 mm³, plain geometry.
The bar is taken to carry the whole moment. Worst of three wall stiffnesses. Movement is at the load point from the joint alone; the play part goes away while the screws hold.

| Load | Joint | Force (N) | Moment (N·m) | Bar stress (MPa) | Bar SF | Bar SF if T6 | Socket pressure (MPa) | Pressure SF | Movement (mm) | of it play (mm) | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| harness_hang | front | [200.0, 0.0, 100.0] | 12.6 | 20.1 | 8.45 | 8.45 | 10.17 | 6.88 | 1.41 (up to 1.59) | 0.78 | pass |
| sling_prone | front | [-230.0, -95.0, 0.0] | 23.3 | 34.8 | 4.88 | 4.88 | 13.81 | 5.07 | 1.67 (up to 1.91) | 0.66 | pass |
| forend_hand_prone | front | [0.0, 250.0, 0.0] | 24.9 | 37.3 | 4.56 | 4.56 | 16.78 | 4.17 | 1.11 (up to 1.33) | 0.42 | pass |
| forend_side_knock | front | [0.0, 0.0, -150.0] | 39.1 | 58.4 | 2.91 | 2.91 | 19.82 | 3.53 | 3.68 (up to 4.27) | 1.1 | pass |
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

Screw thread in the nut: 3.2 mm of 4.2 mm, 2.4 mm counted. One screw lets go at: nut thread 7917 N, screw thread 9818 N, screw shank 5112 N, slot lips 2334 N. Weakest: slot lips.
The design gives no tightening torque. 1.0 N·m is assumed: 1000 N of clamp, 500 N kept after the plastic settles, 30.3 MPa under the head (SF 2.31). Above 1.15 N·m the head pressure SF drops below 2.0.

Rear bar, no nuts: 5.0 mm of screw in the bar's own thread, 4.2 mm counted. One screw lets go at: bar thread 9005 N, screw thread 17182 N, screw shank 5112 N.

| Screw | Pull (N) | Weakest | Holds (N) | SF | Result |
|---|---|---|---|---|---|
| sling_bolt | 261 | head on print | 2309 | 8.85 | pass |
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
| hook_tip_free20: bottom hook, 20 mm of bare beam, 250 N | 3.9 | 2.25 | 1.46 | 6.1 | 8.4 | 2.42 | 4.06 |
| top_hook: top hook, vice at the joint face, 250 N | 1.64 | 1.24 | 1.26 | 2.9 | 4.8 | 3.17 | 5.0 |

### Drops

Whole rifle (4.5 kg), rigid floor, all the energy into the part named (and the beam where the landing bends a joint). Pessimistic for snow or mud. Elastic only: past SF 1 the aluminium bends and the plastic cracks.

| Landing | Limit | Height at SF 1 (mm) | Height at SF 2 (mm) | Target (mm) | Peak force there (N) | SF there | Result |
|---|---|---|---|---|---|---|---|
| butt_flat: straight down on the butt plate | rear_stock | 143.3 | 35.8 | 1000 | 16908 | 0.38 | **FAIL** |
| hook_tip: down on the bottom hook's tip | beam | 262.0 | 65.5 | 1000 | 2154 | 0.5 | **FAIL** |
| nose_side: falls over sideways onto the nose | beam | 37.2 | 9.3 | 500 | 1645 | 0.27 | **FAIL** |
| butt_side: falls over sideways onto the butt | rear_stock | 72.5 | 18.1 | 500 | 1522 | 0.37 | **FAIL** |
| block_down: down on the standing block | standing_block | 105.8 | 26.4 | 500 | 79777 | 0.46 | **FAIL** |


## Suggestions (advice only)

Regions below 5% utilisation in every case, deeper than 2.0 mm, outside locked zones and 4.0 mm from any bought part. Interior material is already infill, so a candidate is worth a pocket or a larger window only where it also cuts print time or weight. Any change goes through a diagram and Darren's OK, as a parameter change, then the normal gates.

## Move material (strength for the same weight)

Parts below SF 4.0 get suggestions to thicken their hot spots (utilisation at least 50% of the part's peak) with material taken from idle regions, so weight stays the same. Volumes are a starting size, not a calculation: rerun the check after the change.

- hand_stop: SF 31.83, no reinforcement needed. Hot spots: sling slot floor (peak 0.05).
- forestock: SF 31.66, no reinforcement needed. Hot spots: harness boss walls and lip (peak 0.05), forend depth / belly (peak 0.04), forend nose (peak 0.03).
### rear_stock (SF 3.65)
- Add about 2.9 cm³ at the rear stock teardrop windows (fork_drop_r, fork_drops_r) near [-239.4, -50.2, 4.0]; remove the same from the rear stock body width (butt_w) near [-189.7, -31.6, 0.2].
- Add about 3.1 cm³ at the lower butt hook section (hook_thickness, hook_tip_t, hook_sweep_r) near [-387.9, -144.9, 0.3]; remove the same from the fork lower arm into the hook root (fork_arm_t, fork_arm_r) near [-322.0, -68.8, 0.1].

- main_body: SF 2.46, no lever here to move material with. Hot spots: wrist behind the action (peak 0.77), action bed (peak 0.47).
- grip_guard: SF 6.53, no reinforcement needed. Hot spots: no lever (peak 0.27).
- standing_block: SF 59.02, no reinforcement needed. Hot spots: no lever (peak 0.02).
## Idle material by lever

### hand_stop: 0.0 of 55.9 cm³ below threshold
Nothing large enough to matter.

### forestock: 145.9 of 459.4 cm³ below threshold
- 68.8 cm³ around [288.0, -32.2, 7.3] (X 235.0..374.5), nearest lever: forend depth / belly (forend_fore_depth, belly_h)
- 57.2 cm³ around [461.9, -25.8, -2.7] (X 415.7..491.9), nearest lever: forend nose (forend_tip, tip_rake)
- 19.9 cm³ around [395.2, -29.1, 4.6] (X 358.5..434.3), nearest lever: harness boss walls and lip (mini_wall, mini_boss_h, mini_lip_t)

### rear_stock: 116.2 of 454.2 cm³ below threshold
- 56.1 cm³ around [-287.6, -37.3, -0.0] (X -334.2..-219.1), nearest lever: rear stock teardrop windows (fork_drop_r, fork_drops_r)
- 31.9 cm³ around [-189.7, -31.6, 0.2] (X -249.3..-160.0), nearest lever: rear stock body width (butt_w)
- 28.2 cm³ around [-322.0, -68.8, 0.1] (X -335.1..-294.7), nearest lever: fork lower arm into the hook root (fork_arm_t, fork_arm_r)

### main_body: 14.2 of 572.8 cm³ below threshold
- 12.3 cm³ around [134.1, -46.2, -0.3] (X -35.9..147.0), nearest lever: action bed (act_bed_w)

### grip_guard: 156.3 of 216.0 cm³ below threshold
- 156.3 cm³ around [-36.0, -90.7, 0.2] (X -116.9..47.7), nearest lever: none defined

### standing_block: 34.6 of 55.3 cm³ below threshold
- 34.6 cm³ around [46.9, -105.2, 0.1] (X 4.5..70.4), nearest lever: none defined

