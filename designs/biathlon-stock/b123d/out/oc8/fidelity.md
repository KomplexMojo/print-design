# build123d heart vs Fusion oc8 main_body

Fusion export: oc8/main_body.stl (5818 vertices). build123d: main_body.step, meshed at 0.003 mm.

Deviation = largest distance from a Fusion vertex in the feature to the build123d surface (Fusion's STL vertices lie on its exact surface).

| Feature | Parameter value | Fusion export | build123d | Max deviation (mm) | Fusion points |
|---|---|---|---|---|---|
| Receiver bed radius (Ø 30.19) | 15.095 | 15.093-15.095 | 15.093-15.143 | 0.0023 | 282 |
| Receiver bed + inlet walls, all points |  |  |  | 0.0023 | 341 |
| Front pillar bore Ø / X | 10.20 @ 120.50 | 10.199 @ 120.500 | 10.200 @ 120.500 | 0.0014 | 14 |
| Front counterbore (head seat ring) Ø / X | 11.00 @ 120.50 | 11.000 @ 120.500 | 10.997 @ 120.503 | 0.0004 | 20 |
| Rear pillar bore Ø / X | 10.20 @ 35.40 | 10.198 @ 35.400 | 10.200 @ 35.400 | 0.0014 | 14 |
| Rear counterbore (head seat ring) Ø / X | 11.00 @ 35.40 | 11.000 @ 35.400 | 11.000 @ 35.400 | 0.0004 | 24 |
| Action bolt centre to centre | 85.10 | 85.100 | 85.100 | 0.0002 | 0 |
| Magazine well 60.5 x 15.5 | X 55.75..116.25, Z ±7.75 | walls: 6 pts, max 0.0000; X 116.25: -; 4 pts, max 0.0000; 4 pts, max 0.0000 | walls 55.750 / X 116.25: - / -7.750 / 7.750 | 0.0280 | 81 |
| Trigger pocket 71 x 26.2 (1.2 off centre) | X -51.00..20.00, Z -14.30..11.90 | walls: 4 pts, max 0.0000; 7 pts, max 0.0000; 10 pts, max 0.2679; 4 pts, max 0.0000 | walls -51.000 / 20.000 / -14.300 / 11.900 | 0.0023 | 131 |
| Trigger pocket ledge depth below bore | -44.495 | -44.495..-44.495 | -44.495..-44.495 | 0.0000 | 56 |
| Trigger pocket rear nose 16 wide | X -63.00.., Z ±8.00 | walls: 8 pts, max 0.0000; X -51.00: -; 4 pts, max 0.0000; 4 pts, max 0.0000 | walls -63.000 / X -51.00: - / -8.000 / 8.000 | 0.0011 | 38 |
| Trigger slot 58 x 20 (through guard) | X -44.00..14.00, Z ±10.00 | walls: 4 pts, max 0.0000; 4 pts, max 0.0000; 7 pts, max 0.0000; 7 pts, max 0.0000 | walls -44.000 / 14.000 / -10.000 / 10.000 | 0.0656 | 64 |
| Bolt-handle notch floor (Y) | -17.60 | -17.600..-17.600 | -17.600..-17.600 | 0.0004 | 13 |
| Cross-key seat 5.91 x 20.5 | X 44.75..50.66, Z ±10.25 | walls: 9 pts, max 0.0000; 9 pts, max 0.0000; 4 pts, max 0.0000; 4 pts, max 0.0000 | walls 44.750 / 50.660 / -10.250 / 10.250 | 0.0002 | 38 |
| Locating pin hole Ø / X | 4.00 @ 131.00 | 4.000 @ 131.000 | 4.000 @ 131.000 | 0.0005 | 56 |
| Safety-lever notch | X -4.00..26.00, Z -19.59..-14.10 | walls: 4 pts, max 0.0000; X 26.00: -; Z -19.59: -; Z -14.10: - | walls -4.000 / X 26.00: - / Z -19.59: - / Z -14.10: - | 0.5843 | 44 |
| Front beam socket 20.2 sq | Y -39.10..-18.90, Z ±10.10 | Y -39.10..-18.90, Z -10.10..10.10 | Y -39.10..-18.90, Z -10.10..10.10 | 0.0000 | 104 |
| Rear beam socket 20.2 sq | Y -46.10..-25.90, Z ±10.10 | Y -46.10..-25.90, Z -10.10..10.10 | Y -46.10..-25.90, Z -10.10..10.10 | 0.0000 | 80 |
| Front beam side screws (M5, Ø5.5 / Ø9.5 cbore) |  |  |  | 0.0004 | 360 |
| Rear beam side screws (M5, Ø5.5 / Ø9.5 cbore) |  |  |  | 0.0004 | 360 |
| T-nut screw from below (M5) |  |  |  | 0.0004 | 192 |

Whole body: volume build123d 890.63 cm³, Fusion 889.70 cm³ (STL), symmetric difference 2451 mm³ (includes the STL's chord error on curved faces).
Fusion vertices within 0.02 mm of build123d: 5032 of 5818 (86.5 %). Median 0.0003 mm.

Places where they differ by more than 0.02 mm (15 mm cells; X, Y, side):

| Cell X | Cell Y | Side | Points | Max (mm) |
|---|---|---|---|---|
| 0..15 | -30..-15 | -Z | 4 | 1.405 |
| 15..30 | -75..-60 | -Z | 30 | 1.172 |
| 15..30 | -75..-60 | +Z | 30 | 1.172 |
| 15..30 | -90..-75 | +Z | 23 | 1.172 |
| 30..45 | -90..-75 | +Z | 17 | 1.172 |
| 15..30 | -90..-75 | -Z | 23 | 1.172 |
| 30..45 | -90..-75 | -Z | 17 | 1.172 |
| 0..15 | -60..-45 | -Z | 23 | 0.829 |
| 0..15 | -60..-45 | +Z | 23 | 0.829 |
| 0..15 | -90..-75 | +Z | 34 | 0.828 |
| 0..15 | -90..-75 | -Z | 34 | 0.828 |
| 0..15 | -75..-60 | -Z | 13 | 0.828 |
| 0..15 | -75..-60 | +Z | 13 | 0.828 |
| -30..-15 | -90..-75 | +Z | 5 | 0.828 |
| -30..-15 | -90..-75 | -Z | 5 | 0.828 |
| 30..45 | -60..-45 | -Z | 59 | 0.828 |
| 135..150 | -60..-45 | +Z | 54 | 0.828 |
| 30..45 | -60..-45 | +Z | 61 | 0.828 |
| 135..150 | -60..-45 | -Z | 56 | 0.828 |
| 135..150 | -45..-30 | -Z | 56 | 0.757 |
| 135..150 | -45..-30 | +Z | 56 | 0.757 |
| 30..45 | -45..-30 | +Z | 59 | 0.757 |
| 30..45 | -45..-30 | -Z | 59 | 0.757 |
| 15..30 | -60..-45 | -Z | 4 | 0.536 |
| 15..30 | -60..-45 | +Z | 4 | 0.536 |
| -45..-30 | -90..-75 | -Z | 2 | 0.304 |
| 150..165 | -60..-45 | -Z | 5 | 0.135 |
| 150..165 | -60..-45 | +Z | 5 | 0.135 |
| 150..165 | -45..-30 | +Z | 3 | 0.120 |
| 150..165 | -45..-30 | -Z | 3 | 0.120 |
| 105..120 | -60..-45 | +Z | 4 | 0.028 |
| 105..120 | -60..-45 | -Z | 2 | 0.028 |
