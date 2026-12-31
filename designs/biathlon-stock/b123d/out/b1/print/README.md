# Print files: b1

> **Academic use only. Any real use is at your own risk.** This stock design has not been tested, certified or approved for use on a real rifle. A printed stock can crack, break or come loose, which could injure people and damage an action and barrel worth around US$6,000. No warranty of any kind, no liability, not legal advice. Read DISCLAIMER.md before printing, fitting or shooting.

Open each .3mf in Bambu Studio with File > Open Project. It is already in print orientation on the H2S plate: do not auto-orient. Then pick the preset, add supports only where listed in the print guide, slice and send.

The main body, forestock and rear stock files also hold their strength zones as modifiers (print guide, "Strength modifiers"). Import, or "import geometry only", keeps the shapes but drops their settings, so use Open Project and check the zones in the sliced preview. The .step and .stl files don't have the zones.

Each part is also here as `<part>.step`, the exact CAD solid in the same orientation and place. Import it in Bambu Studio with File > Import for smoother curves than the mesh: Bambu Studio meshes it on import (lower the linear and angle deflection in its STEP import dialog for finer curves). It needs no orientation either.

| Part | Orientation | Turned on plate | Size X x Y x Z (mm) | Material | Overhang > 45° (cm²) |
|---|---|---|---|---|---|
| main_body | bottom down | 28.5° | 335.8 x 213.3 x 61.0 | PAHT-CF | 156.1 |
| forestock | upright on the joint face | 0° | 64.0 x 61.0 x 278.8 | PAHT-CF | 30.3 |
| rear_stock | upright on the joint face | 0° | 50.0 x 196.7 x 315.1 | PAHT-CF | 39.5 |
| hand_stop | flat, least overhang | 0° | 45.0 x 29.0 x 80.0 | PAHT-CF | 8.5 |
| grip_guard | upside down on its stock face | 0° | 173.2 x 36.0 x 106.0 | PAHT-CF | 23.1 |
| standing_block | on its front face | 0° | 38.8 x 33.8 x 70.0 | PAHT-CF | 2.6 |
| bungee_clamp | flat, least overhang | 0° | 12.0 x 43.0 x 6.0 | PAHT-CF | 0.0 |
| bolt_caps | 15 caps flat, 20 mm grid | 0° | 109.9 x 52.9 x 15.3 | ASA | 1.3 |
| fit_cradle | rim up | 0° | 298.0 x 38.7 x 45.5 | PLA | 11.8 |
| fit_cradle_short | rim up | 0° | 101.3 x 38.7 x 45.5 | PLA | 4.4 |
| test_harness | upright, muzzle end up (as the forestock) | 0° | 64.0 x 49.0 x 76.0 | PETG | 13.9 |
| test_bungee | upright, butt end up (as the rear stock) | 0° | 25.0 x 86.6 x 47.0 | PETG | 11.6 |
| coupon_main_front | bottom down | 0° | 40.0 x 49.9 x 51.2 | PLA | 13.5 |
| coupon_main_rear | bottom down | 0° | 40.0 x 50.0 x 37.2 | PLA | 23.1 |
| coupon_fore_end | upright on the joint face | 0° | 50.0 x 48.2 x 40.0 | PLA | 1.0 |
| coupon_rear_end | upright on the joint face | 0° | 32.0 x 68.6 x 40.0 | PLA | 5.6 |

Images: `plates.png` (every part on its plate) and `<part>.png` for each part.

![main_body](main_body.png)
![forestock](forestock.png)
![rear_stock](rear_stock.png)
![hand_stop](hand_stop.png)
![grip_guard](grip_guard.png)
![standing_block](standing_block.png)
![bungee_clamp](bungee_clamp.png)
![bolt_caps](bolt_caps.png)
![fit_cradle](fit_cradle.png)
![fit_cradle_short](fit_cradle_short.png)
![test_harness](test_harness.png)
![test_bungee](test_bungee.png)
![coupon_main_front](coupon_main_front.png)
![coupon_main_rear](coupon_main_rear.png)
![coupon_fore_end](coupon_fore_end.png)
![coupon_rear_end](coupon_rear_end.png)
