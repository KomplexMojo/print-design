# Weight and balance estimate, build b1

Estimate from the build's meshes and PRINT_GUIDE settings; rifle parts from published data where there is any. X forward from the trigger, Y up from the bore.

| | Prototype, PLA Basic (0.4 nozzle) | Prototype, PETG HF (0.4 nozzle) | Final, PAHT-CF (ASA caps, 0.6 nozzle) |
|---|---|---|---|
| Printed parts | 1302 g | 1312 g | 1737 g |
| Hardware (beams, screws, pillars, T-nuts) | 367 g | 367 g | 367 g |
| **Stock, complete** | **1669 g** | **1680 g** | **2104 g** |
| vs factory Bionic stock (1340 g) | +329 g | +340 g | +764 g |
| Rifle without magazines (IBU weight) | 3789 g | 3800 g | 4224 g |
| IBU minimum 3.5 kg | PASS (+289 g) | PASS (+300 g) | PASS (+724 g) |
| Rifle ready to shoot (5 loaded magazines) | 4037 g | 4047 g | 4472 g |
| Balance point X, Y (rifle ready) | 134, -19 | 134, -19 | 141, -22 |
| vs factory balance X 140 | -6 mm | -6 mm | +1 mm |

## Printed parts

| Part | proto_pla | proto_petg | final | Final settings |
|---|---|---|---|---|
| main_body (629.4 cm3) | 342 g | 344 g | 515 g | PAHT-CF, 8 walls, 50 % |
| forestock (496.7 cm3) | 290 g | 292 g | 444 g | PAHT-CF, 6 walls, 40 % |
| rear_stock (460.6 cm3) | 494 g | 498 g | 475 g | PAHT-CF, 6 walls, 40 % |
| hand_stop (56.0 cm3) | 37 g | 37 g | 59 g | PAHT-CF, 6 walls, 100 % |
| grip_guard (216.9 cm3) | 100 g | 101 g | 191 g | PAHT-CF, 8 walls, 60 % |
| standing_block (55.3 cm3) | 30 g | 30 g | 46 g | PAHT-CF, 6 walls, 40 % |
| bolt_caps (4.6 cm3) | 6 g | 6 g | 5 g | ASA, 4 walls, 40 % |
| bungee_clamp (2.3 cm3) | 3 g | 3 g | 2 g | PAHT-CF, 4 walls, 40 % |

## Hardware

| Item | g | Source |
|---|---|---|
| 20x20 V-slot beam, 330 mm | 150 | 0.456 kg/m catalogue (systeal.com 20x20 V-slot) |
| 20x20 V-slot beam, 168 mm | 77 | 0.456 kg/m catalogue (systeal.com 20x20 V-slot) |
| Screws, nuts, washers (A2, modelled) x 43 | 95 | modelled volume |
| Bedding pillars (aluminium tube) x 2 | 4 | modelled volume |
| Slide-in T-nuts M5 (not modelled) x 14 | 42 | estimate, 3 g each |

## Rifle parts

| Item | g | X | Published | Source |
|---|---|---|---|---|
| Barrelled action 1827F (receiver, bolt, trigger, barrel) | 1880 | 229 | yes | Anschütz biathlon brochure EN 2024-04, 1827 F Bionic p.5 and Comfort p.9: weight of barreled action approx. 1880 g (https://anschutznorthamerica.com/uploads/1/9/9/7/19975381/anschutz_biathlon_brochure_-_en_-_2024-04.pdf). Its balance point (X 229) is an estimate: receiver about 650 g at X -10, barrel about 1230 g at X 355. |
| Rear sight (diopter 6807 with snow cap) | 160 | -95 | estimate | estimate: Anschütz publishes no weight for the diopter |
| Front sight 6870 with snow cover | 80 | 610 | estimate | estimate: the brochure gives only that it is 100 g lighter than the 6865 |
| Magazine in the well, empty | 33 | 86 | yes | 1827-U2 5-round magazine, 33 g (https://riflemags.co.uk/anschutz-5-round-22lr-biathlon-magazine-1827-u2) |
| 4 spare magazines in the forestock, empty | 132 | 301 | yes | as above, x 4 |
| 25 rounds .22 LR | 82 | 258 | estimate | estimate: 3.3 g a round (40 gr bullet) |

## Notes

- Printed weights are an estimate (+-10 %), calibrate against the first weighed print.
- Sights, rounds and the action's balance point are estimates; action and magazine weights are published.
- Harness not included (Anschütz Harness Light 230 g, Feedback 280 g, brochure p.24).
- Densities: PAHT-CF 1.06 (Bambu PAHT-CF technical data sheet (ISO 1183)); PLA 1.24 (Bambu PLA Basic technical data sheet (ISO 1183)); PETG 1.25 (typical PETG (estimate; Bambu PETG HF sheet not read)); ASA 1.05 (typical ASA (estimate)); steel 7.93 (A2 stainless); aluminium 2.7 (6061 / 6063 aluminium).
- Not modelled: the small strength modifiers (20 mm cylinders round the heart screws, forestock boxes), supports, glue, paint, the butt pad.
