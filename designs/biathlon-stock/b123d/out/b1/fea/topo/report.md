# Topology proposal: b1 (PAHT-CF, final print settings, advisory)

BESO on CalculiX; locked zones kept; every level re-checked with quadratic tets, solid walls and infill core (print settings below), layer direction from the print orientation, at SF >= 2.0. Two variants per level: windows (cut through) and panel (recessed both faces, 50% web, outline kept). Proposals never change geometry; an approved shape is rebuilt in build123d under the design rules.

| part | print | now | windows | panel |
|---|---|---|---|---|
| main_body | 5.0 mm walls, 50% gyroid | 577 g, SF 100.8 | 517 g (-10.4%), SF 99.2 | 523 g (-9.4%), SF 99.3 |
| forestock | 3.7 mm walls, 40% gyroid | 429 g, SF 32.4 | 315 g (-26.6%), SF 31.1 | 347 g (-19.1%), SF 31.1 |
| rear_stock | 3.7 mm walls, 35% gyroid | 371 g, SF 8.9 | 308 g (-17.0%), SF 9.2 | 341 g (-8.1%), SF 9.2 |

## main_body

Cases: recoil (.22 LR recoil through the action bed (small; checks the bed and the backbone seats)); grip_torque (trigger hand twists and pulls the grip (carried by the grip guard into the main body underside))

| variant | goal | iteration | volume | printed mass | recoil | grip_torque | pass |
|---|---|---|---|---|---|---|---|
| current | 1.0 | 0 | 630.6 cm3 | 577 g | 527.0 | 100.8 | yes |
| windows | 0.25 | 55 | 523.8 cm3 | 517 g | 507.9 | 99.2 | yes |
| panel | 0.25 | 55 | 531.5 cm3 | 523 g | 518.3 | 99.3 | yes |

## forestock

Cases: harness_hang (rifle (~4 kg) carried on the back, muzzle up, 5 g ski shock on the harness boss, plus a side pull); forend_hand_prone (prone, the support hand presses up under the forend behind the hand stop (rifle weight + sling tension)); forend_side_knock (rifle knocked sideways at the nose (range rack, fall on the snow))

| variant | goal | iteration | volume | printed mass | harness_hang | forend_hand_prone | forend_side_knock | pass |
|---|---|---|---|---|---|---|---|---|
| current | 1.0 | 0 | 498.7 cm3 | 429 g | 32.4 | 254.6 | 85.0 | yes |
| windows | 0.25 | 55 | 326.6 cm3 | 315 g | 31.1 | 250.5 | 69.9 | yes |
| panel | 0.25 | 55 | 365.8 cm3 | 347 g | 31.1 | 251.5 | 71.8 | yes |

## rear_stock

Cases: butt_hook_proof (250 N proof load up into the lower butt hook (armpit)); shoulder_push (butt plate pushed into the shoulder (recoil + hold, standing and prone)); cheek_press (cheek weld on the comb, down and toward the face side)

| variant | goal | iteration | volume | printed mass | butt_hook_proof | shoulder_push | cheek_press | pass |
|---|---|---|---|---|---|---|---|---|
| current | 1.0 | 0 | 459.3 cm3 | 371 g | 8.9 | 14.5 | 74.7 | yes |
| windows | 0.25 | 55 | 348.1 cm3 | 308 g | 9.2 | 13.9 | 51.6 | yes |
| panel | 0.25 | 55 | 387.5 cm3 | 341 g | 9.2 | 13.6 | 71.1 | yes |
