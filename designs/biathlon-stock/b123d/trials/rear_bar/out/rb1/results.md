# Results: test design rb1

Estimates for a qualified person to review, not a rating. Not for live ammunition. Loads, limits, materials and method are those of `fea_cases.yaml`; every solve meets its 0.1 % energy limit.

## Printed parts

"Less scatter" takes 10% off the lower hand: two meshes of a part can differ by that much.

| Case | Part | Plastic | b1 | Left hand | Right hand | Less scatter | Weakest at (left) |
|---|---|---|---|---|---|---|---|
| butt_hook_proof | rear_stock | PAHT-CF | 10.15 | 9.43 | 9.8 | 8.49 | [-374.5, -134.6, 8.8] |
| recoil | main_body | PAHT-CF | 456.65 | 452.41 | 448.05 | 403.25 | [8.3, -16.4, -19.9] |
| shoulder_push | rear_stock | PAHT-CF | 21.28 | 20.9 | 21.67 | 18.81 | [-336.3, 0.8, 2.0] |
| cheek_press | rear_stock | PAHT-CF | 106.67 | 112.34 | 114.23 | 101.11 | [-277.5, -24.1, 11.7] |
| grip_torque | main_body | PAHT-CF | 64.94 | 65.19 | 59.12 | 53.21 | [-77.0, -50.4, 17.8] |
| hook_tip_up | rear_stock | PAHT-CF | 2.22 | 4.14 | 4.37 | 3.73 | [-237.2, -60.8, 0.4] |
| hook_tip_down | rear_stock | PAHT-CF | 2.15 | 4.51 | 4.66 | 4.06 | [-374.5, -134.6, 8.8] |
| proof_hook_tip | rear_stock | PETG | 1.1 | 2.31 | 2.36 | 2.08 | [-374.5, -134.6, 8.8] |
| proof_top_hook | rear_stock | PETG | 3.06 | 3.18 | 3.04 | 2.74 | [-383.0, 32.0, -7.8] |
| butt_side_knock | rear_stock | PAHT-CF | 3.97 | 4.03 | 4.63 | 3.63 | [-250.6, -19.6, 10.0] |
| rear_channel_hook | rear_stock | PAHT-CF | 2.22 | 3.77 | 3.75 | 3.38 | [-226.0, -66.6, 4.8] |
| rear_socket_hook_up | main_body | PAHT-CF | 1.96 | 2.56 | 2.49 | 2.24 | [6.4, -17.2, -19.9] |
| rear_socket_hook_down | main_body | PAHT-CF | 1.58 | 2.46 | 2.46 | 2.21 | [-154.7, -45.3, 10.4] |
| rear_socket_side | main_body | PAHT-CF | 5.46 | 5.42 | 5.49 | 4.88 | [4.1, -17.9, -22.8] |
| front_socket_hand | main_body | PAHT-CF | 4.5 | 4.84 | 4.63 | 4.17 | [214.6, -18.5, -9.3] |
| front_socket_side | main_body | PAHT-CF | 5.86 | 5.84 | 5.68 | 5.11 | [213.4, -19.7, -11.2] |

Not run: nothing. The cases on forestock, hand_stop, grip_guard, standing_block are b1's: their geometry doesn't change.

## Rear bar

Yield 240 MPa (6061-T6 or 6082-T6 minimum, rounded down). Worst of the three assumed wall stiffnesses.

| Load | Moment (N·m) | Bar stress (MPa) | Bar SF | b1 at 65 (T4) / 110 (T5) / 170 (T6) MPa | Pressure SF, b1 | Pressure SF | Movement b1 (mm) | Movement (mm) |
|---|---|---|---|---|---|---|---|---|
| butt_hook_proof | 74.0 | 55.6 | 4.32 | 0.55 / 0.92 / 1.43 | 2.57 | 6.44 | 6.82 | 4.84 |
| hook_tip_hang | 74.0 | 55.6 | 4.32 | 0.55 / 0.92 / 1.43 | 2.57 | 6.44 | 6.82 | 4.84 |
| shoulder_push | 7.2 | 5.4 | 44.43 | 5.91 / 10.00 / 15.45 | 14.61 | 23.29 | 2.03 | 1.84 |
| cheek_press | 11.7 | 11.8 | 20.33 | 2.43 / 4.10 / 6.34 | 8.98 | 20.51 | 1.81 | 1.5 |
| butt_side_knock | 33.1 | 24.9 | 9.63 | 1.20 / 2.03 / 3.14 | 4.57 | 11.08 | 3.36 | 2.58 |
| rear_harness_pull | 1.1 | 1.4 | 173.73 | 21.67 / 36.67 / 56.67 | 43.07 | 76.97 | 0.74 | 0.65 |
| proof_hook_tip | 73.8 | 55.3 | 4.34 | 0.55 / 0.93 / 1.43 | 1.9 | 3.55 | 4.06 | 3.16 |
| proof_hook_tip_free20 | 78.8 | 59.1 | 4.06 | 0.51 / 0.87 / 1.34 | 1.9 | 3.55 | 5.28 | 3.71 |
| proof_top_hook | 64.0 | 48.0 | 5.0 | 0.63 / 1.06 / 1.64 | 2.19 | 4.04 | 3.2 | 2.5 |

## Screws

Main body on the rear bar, 221 N straight back. Friction alone still gives only 0.9 (one face, no nuts). Then the part moves by the hole play, up to about 0.5 mm, and the two side screws, now threaded into the bar, stop it: SF 8.0 on both screws, 4.0 if one takes it all (screw bending 57 MPa, print bearing 3.2 MPa).

Thread in the bar: 4.2 mm counted, holds 9005 N. One screw's weakest link is its shank, 5112 N. Torque limit from the plastic under the head: 1.15 N·m, as before.

## The socket result against its assumptions

`rear_socket_hook_down`, left hand.

| Change | SF | Weakest at |
|---|---|---|
| as reported | 2.46 | [-154.7, -45.3, 10.4] |
| wall stiffness 0.2 | 2.55 | [6.4, -17.2, -19.9] |
| wall stiffness 1.5 | 2.14 | [-154.4, -45.6, 10.4] |
| 0.9 mm mesh at the mouth | 2.38 | [-154.7, -45.0, 10.2] |
| 2.5 mm mesh at the mouth | 2.33 | [-154.7, -45.0, 10.5] |
| 2 mm mesh at the action bed's edge, the weakest spot | 2.46 | [-154.7, -45.3, 10.4] |
| wall stiffness 1.5 and a 0.9 mm mesh at the mouth | 2.05 | [-154.8, -44.7, 10.2] |
