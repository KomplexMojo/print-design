# biathlon-stock: parts list

Everything that is not printed, plus the printed parts for reference. Sizes come from the Fusion build
(`fusion/fusion_build_demo.py`); the parameter that sets each size is named so the list can be re-checked after a change.
Every fastener is a standard catalogue size. Checked 2026-11-26.

## Fasteners and hardware to buy

| # | Item | Standard | Size | Qty | Where it goes | Set by |
|---|---|---|---|---|---|---|
| 1 | Low-head socket cap screw | DIN 7984, M6 x 16, A2 | head 10 mm wide, 4 mm high, 4 mm key | 4 | Rear joint (butt to main body): two from each side | `cb_bolt_len`, `cb_cbore` |
| 2 | Threaded rod, cut to length | DIN 976-1, M6, A2 stainless | 60 mm long | 2 | Front joint studs (forestock to main body) | `fj_bolt_len` (fits 55 to 63 mm) |
| 3 | Hex nut | ISO 4032, M6, A2 | 10 mm across flats, 5.2 mm thick | 8 | Front joint: 2 captive in the main body's slots, 2 in the counterbores. Rear joint: 4 dropped into slots in the butt's tongue | `nut_af`, `nut_m`, `cb_nut_out_z` |
| 4 | Plain washer | ISO 7089, M6, A2 | 12 mm outside, 1.6 mm thick | 2 | Under the 2 outer front joint nuts | `joint_cbore_d` (13.5 mm counterbore) |
| 5 | Low-head socket cap screw | DIN 7984, M5 x 12, A2 | head 8.5 mm wide, 3.5 mm high | 1 | Grip cap | `cap_head_d`, `cap_head_h`, `cap_cbore` |
| 6 | Low-head socket cap screw | DIN 7984, M5 x 20, A2 | head 8.5 mm wide, 3.5 mm high | 1 | Sling clamp plate | `clamp_t`, `sling_tab_t`, `sling_nut_y` |
| 7 | Hex nut | ISO 4032, M5, A2 | 8 mm across flats, 4.7 mm thick | 1 | Captive in the hand stop, for the sling bolt | `m5_nut_af`, `m5_nut_m` |
| 8 | Heat-set threaded insert, brass | M5, for a 6.4 mm hole, up to 9.5 mm long | | 4 | 1 in the grip core (cap screw), 2 in the butt (harness connectors), 1 in the bungee clamp pocket | `insert_hole_d`, `insert_depth` |
| 10 | Low-head socket cap screw | DIN 7984, M5 x 10, A2 | head 8.5 mm wide, 3.5 mm high | 1 | Harness bungee clamp plate | `bclamp_bolt_len`, `bclamp_cbore` |
| 9 | Aluminium tube | 10 mm outside x 1.5 mm wall (7 mm bore) | cut to 38.4 mm | 2 | Bedding pillars for the action bolts | `act_pillar_d`, `act_pillar_id`, `act_pillar_len` |

Notes:
- **Item 1 (rear joint, Darren 2026-11-26):** drop the four nuts into the slots on top of the butt's tongue, slide the
  tongue into the main body's socket (its roof traps the nuts), then fit two bolts from each side and tighten with a
  4 mm hex key. Heads 0.5 mm under the skin (`chk_cb_head`).
- **Item 2 is a stud, not a bolt.** A bolt that long cannot be inserted: the forestock pocket is shorter than the bolt.
  Thread the rod into the captive nut, slide the part on, then fit the washer and outer nut. With a 5.2 mm nut on a
  1.6 mm washer in a 7 mm counterbore, nothing stands proud (`chk_head_front_joint`). Tighten with a 10 mm thin-wall socket.
- **Item 9:** cut the pillars only after the action bolt counterbore depth is measured; the length depends on it.
- **Item 8:** check the hole size against the insert maker's data sheet. 6.4 mm suits common M5 x 9.5 inserts.

## Parts reused from the rifle (not bought)

| Item | Size | Qty | Status |
|---|---|---|---|
| Action mounting bolts | M6, 85.1 mm apart (positions measured 2026-11-27); length and head size pending | 2 | Darren's existing bolts. The stock gives a 6.6 mm clearance hole (ISO 273 medium for M6) through the pillar, and a 13 mm wide, 8 mm deep counterbore. |
| Steel cross key (recoil bearing) | about 4.5 mm along the bore (scan), 6 x 34 mm assumed, pending measurement | 1 | From the existing stock, or cut from key steel to the measured size. |
| Sling | Biatar, tab 40 mm wide, 3.5 mm thick, 5.5 mm eyelet 17 mm from the tip | 1 | Measured. |

## Printed parts

| Component | Material | Notes |
|---|---|---|
| `rear_stock` | PAHT-CF | butt, comb, hook |
| `main_body` | PAHT-CF | joined with `action_cradle` and `lower_unit` before printing |
| `action_cradle` | PAHT-CF | action-specific inlet |
| `lower_unit` | PAHT-CF | grip core, trigger guard sweeping into the block heel, standing block tongue |
| `forestock` | PAHT-CF | |
| `sling_clamp` | ASA | |
| `grip_cap` | ASA | |
| `tpu_grip` | TPU | sleeve over the fixed grip core, sized to the hand (M, J, G) |
| `tpu_block_cover` | TPU | sleeve over the standing block tongue, customised per athlete |
| `tpu_prone_pad` | TPU | |

## Hole sizes in the printed parts

| Hole | Size | Standard behind it |
|---|---|---|
| M6 clearance (joints, action bolts) | 6.6 mm | ISO 273 medium fit for M6 |
| M5 clearance (grip cap, sling clamp) | 5.5 mm | ISO 273 medium fit for M5 |
| Pillar bore | 10.2 mm | 10 mm tube plus press fit |
| M6 nut slot | 10.3 mm across flats, 5.7 mm along the stud | ISO 4032 M6 nut plus fit |
| M5 nut slot | 8.3 mm across flats, 5.0 mm thick | ISO 4032 M5 nut plus fit |
