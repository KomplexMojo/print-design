# Which way up does each part print strongest?

**This is advice from estimates.** It changes no print position; Darren decides. The stock is not for live ammunition (epic #102).

What print-orientation does not model: **shear between layers**, **infill** and walls (it takes solid plastic, equally strong in all
directions), and the **breaking load** (it only ranks positions of one part against each other). Its maker has not broken a part to check it.
What the CalculiX comparison does not model is in `STRENGTH_METHOD.md`: bad layer bonding, cold, wet or old nylon, impact, loads acting
together. Supports are our estimate from the 45 degree rule, not a slice.

What to do with it, written by hand: [recommendation.md](recommendation.md).

**print-orientation did not run for b1 rear_stock, b1 main_body, b1 forestock, b1 hand_stop, b1 grip_guard, b1 standing_block, rh rear_stock, rh forestock, rh hand_stop, rh main_body, rh grip_guard, rh standing_block**, so its column is empty there. The safety factors don't depend on it.

- **SF**: CalculiX safety factor in the weakest load case, solved with the layers of that position (`fea_check.py`, loads of `fea_cases.yaml`), in the part's final plastic. The PETG proof print is listed per case below.
- **Best by estimate** was picked from the stresses of today's solution and then solved. Another position can solve slightly higher.
- **Layers**: print-orientation's figure, % of the strongest position that stands and fits the H2S plate, worst load case.
- **Supports**: if every overhang flatter than 45° got one. *Accepted* are overhangs of today's position in `overhang_baseline.json`; the print guide prints most of them without.
- Two meshes of the same part can differ by about 10 %, so smaller differences mean nothing.

## b1, left-handed

Geometry: revision r68, parameters `1882d5b0ea9c`.

| Part | Position | SF | Weakest case | Layers | Supports cm³ | In beam channels cm³ | Visible faces marked |
|---|---|---|---|---|---|---|---|
| rear_stock | back up (now) | 2.19 | hook_tip_up | – | 6 (+219 accepted) | 0 | none |
| rear_stock | left up, tilted 23° (best by estimate) | 4.13 | hook_tip_down | – | 504 | 30 | right 183 cm² (support) |
| rear_stock | left up (also solved) | 4.28 | hook_tip_down | – | 248 | 37 | right 174 cm² (support); right 2 cm² (plate) |
| rear_stock | top up, tilted 26° (also solved) | 3.88 | hook_tip_down | – | 235 | 32 | bottom 92 cm² (support); back 5 cm² (support standing on it); bottom 1 cm² (plate) |
| rear_stock | bottom up (also solved) | 3.54 | rear_channel_hook | – | 478 | 35 | top 76 cm² (support); top 7 cm² (plate); bottom 6 cm² (support standing on it) |
| main_body | top up (now) | 1.60 | rear_socket_hook_down | – | 0 (+134 accepted) | 0 | bottom 33 cm² (plate) |
| main_body | bottom up, tilted 17° (best by estimate) | 1.72 | rear_socket_hook_down | – | 292 | 47 | top 147 cm² (support); right 7 cm² (support standing on it) |
| forestock | front up (now) | 29.76 | front_channel_side | – | 0 (+51 accepted) | 0 | none |
| hand_stop | front up (now) | 31.83 | sling_prone | – | 0 (+6 accepted) | 0 | back 1 cm² (plate) |
| hand_stop | right up (best by estimate) | 38.98 | sling_prone | – | 7 | 0 | left 9 cm² (plate); left 6 cm² (support); right 1 cm² (support standing on it) |
| grip_guard | bottom up (now) | 6.53 | guard_side_knock | – | 0 (+47 accepted) | 0 | none |
| grip_guard | top up, tilted 31° (best by estimate) | 8.23 | guard_side_knock | – | 66 | 0 | bottom 23 cm² (support); back 3 cm² (support standing on it); front 2 cm² (support) |
| standing_block | back up, tilted 3° (now) | 58.88 | block_side | – | 0 (+1 accepted) | 0 | front 5 cm² (plate) |

- **rear_stock**: **left up, tilted 23° is 1.9 times as strong** in the weakest case: SF 4.13 (hook_tip_down) against 2.19 (hook_tip_up) now. It costs about 504 cm³ of supports, 30 cm³ of them inside the beam channels, and marks visible faces: right 183 cm² (support). Today's position already meets the gate (2.0). Proof print in PETG: SF 1.14 now, 1.77 there. The best of any tilt, plate or not, would reach about 4.30 (estimate).
- **main_body**: No position is clearly stronger (best 1.72 against 1.60 now). Nothing to gain from turning it. The best of any tilt, plate or not, would reach about 1.98 (estimate).

  Positions of the main_body about as strong (SF estimated from the stresses of today's solution):

  | Position | SF, estimate | Supports cm³ | In beam channels cm³ | Visible faces marked |
  |---|---|---|---|---|
  | right up | 1.72 | 324 | 45 | left 198 cm² (support); left 38 cm² (plate); right 18 cm² (support standing on it) |
  | left up | 1.72 | 273 | 54 | right 166 cm² (support); right 51 cm² (plate); left 20 cm² (support standing on it) |
  | bottom up, tilted 17° | 1.72 | 292 | 47 | top 147 cm² (support); right 7 cm² (support standing on it) |

- **forestock**: No position is clearly stronger (best 29.76 against 29.76 now). Nothing to gain from turning it. The best of any tilt, plate or not, would reach about 31.73 (estimate).
- **hand_stop**: No position is clearly stronger (best 38.98 against 31.83 now). Nothing to gain from turning it. The best of any tilt, plate or not, would reach about 34.26 (estimate).

  Positions of the hand_stop about as strong (SF estimated from the stresses of today's solution):

  | Position | SF, estimate | Supports cm³ | In beam channels cm³ | Visible faces marked |
  |---|---|---|---|---|
  | right up | 34.26 | 7 | 0 | left 9 cm² (plate); left 6 cm² (support); right 1 cm² (support standing on it) |
  | left up | 34.26 | 7 | 0 | right 9 cm² (plate); right 6 cm² (support); left 1 cm² (support standing on it) |

- **grip_guard**: **top up, tilted 31° is 1.3 times as strong** in the weakest case: SF 8.23 (guard_side_knock) against 6.53 (guard_side_knock) now. It costs about 66 cm³ of supports, 0 cm³ of them inside the beam channels, and marks visible faces: bottom 23 cm² (support); back 3 cm² (support standing on it); front 2 cm² (support). Today's position already meets the gate (2.0). The best of any tilt, plate or not, would reach about 7.15 (estimate).
- **standing_block**: No position is clearly stronger (best 58.88 against 58.88 now). Nothing to gain from turning it. The best of any tilt, plate or not, would reach about 59.12 (estimate).

Safety factor per case, in the order of the table's positions:

- rear_stock (back up / left up, tilted 23° / left up / top up, tilted 26° / bottom up): butt_hook_proof 10.19 / 17.22 / 18.36 / 15.90 / 13.03, shoulder_push 21.32 / 26.06 / 27.68 / 18.32 / 18.64, cheek_press 114.04 / 130.61 / 156.62 / 120.70 / 139.83, hook_tip_up 2.19 / 4.13 / 4.28 / 3.88 / 4.07, hook_tip_down 2.21 / 4.13 / 4.28 / 3.88 / 4.07, proof_hook_tip 1.14 / 1.77 / 1.83 / 1.77 / 1.76, proof_top_hook 3.10 / 3.66 / 3.75 / 3.45 / 3.02, butt_side_knock 4.04 / 7.37 / 6.89 / 6.21 / 6.82, rear_channel_hook 2.19 / 4.13 / 4.28 / 3.88 / 3.54
- main_body (top up / bottom up, tilted 17°): recoil 444.18 / 471.76, grip_torque 63.05 / 63.31, rear_socket_hook_up 1.83 / 1.82, rear_socket_hook_down 1.60 / 1.72, rear_socket_side 5.42 / 5.17, front_socket_hand 4.67 / 4.54, front_socket_side 5.76 / 5.36
- forestock (front up): harness_hang 33.14, forend_hand_prone 232.95, forend_side_knock 80.28, front_channel_side 29.76
- hand_stop (front up / right up): sling_prone 31.83 / 38.98
- grip_guard (bottom up / top up, tilted 31°): grip_pull 8.59 / 9.17, guard_side_knock 6.53 / 8.23
- standing_block (back up, tilted 3°): block_palm 146.32, block_side 58.88

## rh, right-handed

Geometry: revision r68, parameters `5b9f9cf23159`.

| Part | Position | SF | Weakest case | Layers | Supports cm³ | In beam channels cm³ | Visible faces marked |
|---|---|---|---|---|---|---|---|
| rear_stock | back up (now) | 2.14 | hook_tip_down | – | 6 (+218 accepted) | 0 | none |
| rear_stock | left up, tilted 23° (best by estimate) | 4.23 | hook_tip_down | – | 500 | 28 | right 181 cm² (support) |
| rear_stock | left up (also solved) | 3.96 | rear_channel_hook | – | 249 | 32 | right 172 cm² (support); right 2 cm² (plate) |
| rear_stock | bottom up (also solved) | 3.76 | rear_channel_hook | – | 477 | 35 | top 76 cm² (support); bottom 7 cm² (support standing on it); top 7 cm² (plate) |
| rear_stock | top up, tilted 26° (also solved) | 3.91 | hook_tip_down | – | 232 | 33 | bottom 92 cm² (support); back 4 cm² (support standing on it); bottom 1 cm² (plate) |
| forestock | front up (now) | 25.19 | front_channel_side | – | 0 (+51 accepted) | 0 | none |
| forestock | bottom up (best by estimate) | 32.71 | front_channel_side | – | 216 | 97 | top 90 cm² (support); top 39 cm² (plate) |
| hand_stop | front up (now) | 31.83 | sling_prone | – | 0 (+6 accepted) | 0 | back 1 cm² (plate) |
| hand_stop | right up (best by estimate) | 38.98 | sling_prone | – | 7 | 0 | left 9 cm² (plate); left 6 cm² (support); right 1 cm² (support standing on it) |
| main_body | top up (now) | 1.57 | rear_socket_hook_down | – | 0 (+136 accepted) | 0 | bottom 33 cm² (plate) |
| main_body | bottom up, tilted 17° (best by estimate) | 1.67 | rear_socket_hook_down | – | 292 | 49 | top 146 cm² (support); left 6 cm² (support standing on it) |
| grip_guard | bottom up (now) | 6.52 | guard_side_knock | – | 0 (+47 accepted) | 0 | none |
| grip_guard | top up, tilted 31° (best by estimate) | 8.24 | guard_side_knock | – | 66 | 0 | bottom 23 cm² (support); back 3 cm² (support standing on it); front 2 cm² (support) |
| standing_block | back up, tilted 3° (now) | 58.82 | block_side | – | 0 (+1 accepted) | 0 | front 5 cm² (plate) |

- **rear_stock**: **left up, tilted 23° is 2.0 times as strong** in the weakest case: SF 4.23 (hook_tip_down) against 2.14 (hook_tip_down) now. It costs about 500 cm³ of supports, 28 cm³ of them inside the beam channels, and marks visible faces: right 181 cm² (support). Today's position already meets the gate (2.0). Proof print in PETG: SF 1.10 now, 1.82 there. The best of any tilt, plate or not, would reach about 4.17 (estimate).

  Positions of the rear_stock about as strong (SF estimated from the stresses of today's solution):

  | Position | SF, estimate | Supports cm³ | In beam channels cm³ | Visible faces marked |
  |---|---|---|---|---|
  | left up, tilted 16° | 4.08 | 408 | 32 | right 186 cm² (support) |
  | right up, tilted 23° | 4.17 | 510 | 29 | left 184 cm² (support) |
  | left up, tilted 23° | 4.17 | 500 | 28 | right 181 cm² (support) |

- **forestock**: **bottom up is 1.3 times as strong** in the weakest case: SF 32.71 (front_channel_side) against 25.19 (front_channel_side) now. It costs about 216 cm³ of supports, 97 cm³ of them inside the beam channels, and marks visible faces: top 90 cm² (support); top 39 cm² (plate). Today's position already meets the gate (2.0). The best of any tilt, plate or not, would reach about 31.46 (estimate).

  Positions of the forestock about as strong (SF estimated from the stresses of today's solution):

  | Position | SF, estimate | Supports cm³ | In beam channels cm³ | Visible faces marked |
  |---|---|---|---|---|
  | top up | 29.34 | 256 | 84 | bottom 137 cm² (support); bottom 6 cm² (plate) |
  | bottom up | 29.34 | 216 | 97 | top 90 cm² (support); top 39 cm² (plate) |
  | top up, tilted 3° | 29.21 | 159 | 83 | bottom 142 cm² (support); bottom 2 cm² (plate) |
  | right up, tilted 32° | 29.52 | 376 | 66 | left 198 cm² (support); left 9 cm² (plate); right 5 cm² (support standing on it) |
  | top up, tilted 15° | 28.91 | 194 | 80 | bottom 142 cm² (support); right 4 cm² (support) |

- **hand_stop**: No position is clearly stronger (best 38.98 against 31.83 now). Nothing to gain from turning it. The best of any tilt, plate or not, would reach about 34.26 (estimate).

  Positions of the hand_stop about as strong (SF estimated from the stresses of today's solution):

  | Position | SF, estimate | Supports cm³ | In beam channels cm³ | Visible faces marked |
  |---|---|---|---|---|
  | right up | 34.26 | 7 | 0 | left 9 cm² (plate); left 6 cm² (support); right 1 cm² (support standing on it) |
  | left up | 34.26 | 7 | 0 | right 9 cm² (plate); right 6 cm² (support); left 1 cm² (support standing on it) |

- **main_body**: No position is clearly stronger (best 1.67 against 1.57 now). Nothing to gain from turning it. The best of any tilt, plate or not, would reach about 2.01 (estimate).

  Positions of the main_body about as strong (SF estimated from the stresses of today's solution):

  | Position | SF, estimate | Supports cm³ | In beam channels cm³ | Visible faces marked |
  |---|---|---|---|---|
  | right up | 1.73 | 275 | 54 | left 166 cm² (support); left 51 cm² (plate); right 19 cm² (support standing on it) |
  | left up | 1.73 | 323 | 43 | right 198 cm² (support); right 38 cm² (plate); left 19 cm² (support standing on it) |
  | bottom up, tilted 17° | 1.66 | 292 | 49 | top 146 cm² (support); left 6 cm² (support standing on it) |

- **grip_guard**: **top up, tilted 31° is 1.3 times as strong** in the weakest case: SF 8.24 (guard_side_knock) against 6.52 (guard_side_knock) now. It costs about 66 cm³ of supports, 0 cm³ of them inside the beam channels, and marks visible faces: bottom 23 cm² (support); back 3 cm² (support standing on it); front 2 cm² (support). Today's position already meets the gate (2.0). The best of any tilt, plate or not, would reach about 7.14 (estimate).
- **standing_block**: No position is clearly stronger (best 58.82 against 58.82 now). Nothing to gain from turning it. The best of any tilt, plate or not, would reach about 59.06 (estimate).

Safety factor per case, in the order of the table's positions:

- rear_stock (back up / left up, tilted 23° / left up / bottom up / top up, tilted 26°): butt_hook_proof 10.15 / 17.08 / 19.09 / 13.16 / 15.77, shoulder_push 21.69 / 26.33 / 26.19 / 18.67 / 18.40, cheek_press 112.63 / 174.38 / 154.66 / 125.29 / 116.95, hook_tip_up 2.19 / 4.23 / 4.13 / 4.18 / 3.91, hook_tip_down 2.14 / 4.23 / 4.13 / 4.18 / 3.91, proof_hook_tip 1.10 / 1.82 / 1.77 / 1.80 / 1.77, proof_top_hook 3.01 / 3.64 / 3.70 / 3.06 / 3.37, butt_side_knock 4.58 / 6.95 / 6.94 / 7.37 / 5.90, rear_channel_hook 2.19 / 4.23 / 3.96 / 3.76 / 3.91
- forestock (front up / bottom up): harness_hang 32.81 / 33.36, forend_hand_prone 251.78 / 218.35, forend_side_knock 81.29 / 95.43, front_channel_side 25.19 / 32.71
- hand_stop (front up / right up): sling_prone 31.83 / 38.98
- main_body (top up / bottom up, tilted 17°): recoil 435.99 / 465.52, grip_torque 64.37 / 69.73, rear_socket_hook_up 1.93 / 1.75, rear_socket_hook_down 1.57 / 1.67, rear_socket_side 5.59 / 5.16, front_socket_hand 4.70 / 4.51, front_socket_side 5.82 / 6.08
- grip_guard (bottom up / top up, tilted 31°): grip_pull 8.56 / 9.36, guard_side_knock 6.52 / 8.24
- standing_block (back up, tilted 3°): block_palm 146.11, block_side 58.82
