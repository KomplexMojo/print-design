# biathlon-stock: parts list

Everything that is not printed, plus the printed parts for reference. Sizes come from the Fusion build
(`fusion/stock_build/params.py`, built by `fusion/fusion_build_demo.py`); the parameter that sets each size is named so the list can be re-checked after a change.
Every fastener is a standard catalogue size. Checked 2026-11-28 against r48; r49 (2026-11-29) adds only the debossed name, club and serial, no bought part. r53 (2026-11-30) replaces both joint bolts with ones a key reaches straight up from below, and adds a pillar at the grip bolt. r59 (2026-12-07) prints the sling clamp plate as part of the hand stop: same M5 x 20 bolt and nut, no separate plate. r55 (2026-11-30) prints the hand stop with the forestock: its two M5 x 30 screws and two inserts are gone. r62 (2026-12-07) adds two DIN 7984 M5 x 20 and two ISO 4032 M5 nuts for the bungee clamp bar. The 2026-12-08 split of the build into one module per part changes no part. Option B (2026-12-08, branch claude/option-b-halves, `OPTION_B`) adds four aluminium tubes, eight M5 cross bolts and nuts, and epoxy for the split halves (rows marked option B).

## Fasteners and hardware to buy

| # | Item | Standard | Size | Qty | Where it goes | Set by |
|---|---|---|---|---|---|---|
| 1 | Low-head socket cap screw | DIN 7984, M6 x 25, A2 | head 10 x 4.3 mm (measured, #7), 4 mm key | 2 | Action bedding bolts (front and rear), from below | `act_bolt_len`, `act_cbore`, `act_cbore_d` |
| 2 | Socket head cap screw | ISO 4762 (DIN 912), M6 x 120, A2 (was M6 x 100; 100 mm grip, Darren 2026-12-08, F-09) | head 10 x 6 mm, 5 mm key | 1 | Rear joint (r63): straight up from the recess in the grip base, through the pillar and the dovetail tail, into the nut above it. Option B: the same bolt holds the grip to the main body only (the rear key has its own cross bolt, item 13) | `rjg_bolt_len`, `rjg_x`, `rjg_head_y` |
| 3 | Low-head socket cap screw | DIN 7984, M6 x 30, A2 | head 10 x 4.3 mm, 4 mm key | 1 | Front joint: straight up from the recess in the main body's underside; the head bears on the forestock's tail and pulls it into the socket | `fjv_bolt_len`, `fjv_x`, `fjv_head_y` |
| 4 | Hex nut | ISO 4032, M6, A2 | 10 mm across flats, 5.2 mm thick | 2 | Captive in the main body above each tail: rear one drops in from the action inlet (through the cradle floor), front one from the barrel channel | `nut_af`, `nut_m`, `rjg_nut_y0`, `fjv_nut_y0` |
| 5 | Disc spring | DIN 2093 A 12.5 x 6.2 x 0.7 | 12.5 mm outside, 1.0 mm free height | 2 | Under each joint bolt head: keeps the preload as PAHT-CF creeps and with temperature | `disc_d`, `disc_h` |
| 6 | Plain washer | ISO 7089, M6, A2 | 12 mm outside, 1.6 mm thick | 2 | Under each disc spring, on the joint bolt seats | `washer_d`, `washer_t` |
| 7 | EPDM O-ring cord | 2 mm section | about 0.4 m | 1 | Seal groove round each dovetail on the main body's joint faces | `seal_w`, `seal_depth` |
| 8 | Low-head socket cap screw | DIN 7984, M5 x 16 (1), M5 x 20 (2), A2 | head 8.5 x 3.5 mm, 4 mm key | 3 | Sling bolt (1, M5 x 16 since the 25 mm hand stop, 2026-12-08): up from the recess in the hand stop's underside, through the sling tab's eyelet, into the captive nut (r59). Bungee clamp (2, r62): through the clamp bar on the back of the butt into the nuts on the harness face | `sling_bolt_len`, `sling_cbore`, `sling_nut_y`, `bcp_bolt_len`, `bcp_cbore` |
| 9 | Hex nut | ISO 4032, M5, A2 | 8 mm across flats, 4.7 mm thick | 3 | Captive in the hand stop for the sling bolt (1); in hex pockets on the butt's harness face for the bungee clamp (2, r62) | `m5_nut_af`, `m5_nut_m`, `bcp_nut_z` |
| 10 | Aluminium tube | 10 mm outside x 1.5 mm wall (7 mm bore) | cut to 17 mm (2) and 93 mm (1, was 73; 100 mm grip, F-09) | 3 | Pillars: both action bolts (17, from the head seat up through the cradle to the action) and the rear joint bolt up the grip (93). The front one breaks about 0.5 mm into the magazine well's front wall, as on Darren's factory stock (Darren 2026-11-30) | `act_pillar_len`, `rjg_pillar_len` |
| 11 | Aluminium tube (option B) | 6061-T6 round, 12 mm outside x 1.5 mm wall | cut to 90 mm | 2 | Across the front joint, one in each half (X 150 to 240): bonded in the main body; in the forestock the face-side bore is reamed 12 H7 (close slide), the mag-side one has 0.2 mm play (F-06) | `ob_ft_d`, `ob_ft_len`, `ob_ft_x1`, `ob_ft_y`, `ob_ft_z` |
| 12 | Aluminium tube (option B) | 6061-T6 round, 8 mm outside x 1 mm wall | cut to 68 mm (2) and 21 mm (1) | 3 | Across the rear joint, one in each half: bonded into bores in the main body and rear stock (X -122 to -54). Strap dowel (21 mm): trapped across both butt halves at the toe, its 6 mm bore is the prone-strap tie-off hole | `ob_rt_d`, `ob_rt_len`, `ob_rt_x1`, `ob_rt_y`, `ob_rt_z` |
| 13 | Low-head socket cap screw (option B) | DIN 7984, M5 x 45 (4), M5 x 40 (1), M5 x 20 (3), A2 | head 8.5 x 3.5 mm, 4 mm key | 8 | Cross bolts joining the left and right halves: 2 in the main body, 2 in the forestock (M5 x 45, one of them through the front key), 1 through the rear stock's socket and the rear key (M5 x 40, the rear joint bolt), 3 in the butt (M5 x 20). Head recessed on the face side | `ob_xb_main_l`, `ob_xb_key_l`, `ob_xb_rear_l` |
| 14 | Hex nut (option B) | ISO 4032, M5, A2 | 8 mm across flats, 4.7 mm thick | 8 | Captive in hex pockets on the mag side, 1 mm under the face, one per cross bolt | `m5_nut_af`, `m5_nut_m` |
| 15 | Structural epoxy (option B) | 2-part, for nylon/CF (e.g. 3M DP8005 or Loctite EA 9466 after a primer test) | about 10 ml | 1 | Cut faces of the three halves pairs and the four tube bores | |
| 16 | Structural epoxy (all builds) | 2-part structural epoxy for aluminium to PAHT-CF (same product as item 15 after a primer test) | about 2 ml | 1 | Action pillars (review F-01, Darren 2026-12-08): both 17 mm bedding pillars are bonded into their bores. Abrade each tube and file two shallow grooves round it so the bond is keyed, not only adhesive. This bond is the stock's hold on the action; it is the one exception to "no bedding compound" (ACT-15) | `act_pillar_bore_d` |
| 17 | Hand reamers (option B, tool) | 12 H7 and 8 H7 | | 1 each | Ream the face-side tube bores in the forestock and butt halves after printing (printed `ob_ream` 0.3 mm undersize, F-06) | `ob_ream`, `ob_tube_play` |
| 18 | Aluminium V-slot profile (option C) | 20 x 20 V-slot (2020), nominal sizes: slot 6.2 at the throat, 9.2 at the face, 1.8 lips, 6 deep, 4.2 centre bore; Darren has it (measured 19.85 across, 2026-12-08) | one 500 mm bar, ONE cut at 330 mm: front beam 330, rear beam the rest (about 168; its channel takes 167 to 169) | 1 | Backbone: front beam X 140 to 470 at Y -29, rear beam X -236 to -68 at Y -36; each bonded into the main body and screwed into the forestock / rear stock | `oc_fb_len`, `oc_rb_len`, `oc_w`, `oc_slot_w` |
| 19 | Slide-in T-nut (option C) | M5, 2020 V-slot, 15 x 10 x 4.2 (Darren has them, measured 2026-12-08) | | 8 | One per beam screw. They do not pass the slot opening: slide them in from the beam's free end before the forestock or rear stock goes on, and line each up through its screw hole | `oc_tip` |
| 20 | Low-head socket cap screw (option C) | DIN 7984, M5 x 10 (1), M5 x 12 (2), M5 x 16 (1), M5 x 20 (2), M5 x 35 (1), A2 | head 8.5 x 3.5 mm, 4 mm key | 7 | Forestock: F1 x 20 (X 228, underside), F3 x 10 (X 300, underside), sling bolt x 35 (up through the hand stop), F4 x 16 (through the harness track's floor). Rear stock: R1 x 12 (X -157, mag side), R2 x 12 (X -190, underside), R3 x 20 (X -226, underside). All heads recessed | `oc_f1_len` ... `oc_r3_len`, `sling_bolt_len` |
| 21 | Shoulder bolt (option C) | ISO 7379, 6 x 30 (shoulder 6 h9, M5 thread 9.5 long), steel | head 10 x 4.5 mm, 3 mm key | 3 | Pins the beams in the heart (Darren 2026-12-09, replaces the epoxy): X 207 front beam, X -125 and X -85 rear beam, across the beam (Z) at its centre height. Head recessed on the mag side; the shoulder's step bears on the socket's far face. Holes printed, then reamed 6 H7 through heart and beam together with the beam in place | `oc_pin_d`, `oc_pin_len`, `oc_pf_x`, `oc_pr1_x`, `oc_pr2_x` |
| 22 | Nylock nut (option C) | ISO 10511, M5, A2 | 8 mm across flats, 5 mm thick | 3 | Captive in a hex pocket on the side away from the mags, 3 mm outside the socket's far face, one per shoulder bolt | `oc_nut_af`, `oc_nut_h`, `oc_nut_wall` |
| 23 | Low-head socket cap screw (option C) | DIN 7984, M5 x 20, A2 + one more slide-in T-nut (item 19) | head 8.5 x 3.5 mm, 4 mm key | 1 | Heart, X 150: up from the underside into a T-nut slid into the front beam's bottom slot from its rear end, before the beam goes in. Pulls the beam onto the socket floor | `oc_tf_x`, `oc_tf_len` |
| 24 | Threadlocker (option C) | Loctite 243 (medium strength, oil tolerant) | a drop | 1 | Item 23 and every beam screw in item 20 | |
| 25 | Drill and hand reamer (option C, tool) | 5.8 mm drill, 6 mm H7 hand reamer | | 1 each | Open the three pin holes through heart and beam together after the beam is seated | `oc_pin_d` |

Notes:
- **Option C beams are pinned, not bonded (Darren 2026-12-09, r64/oc7).** Items 21 to 25 replace the beam epoxy. Fit the
  T-nut for item 23, slide each beam into its socket, then drill 5.8 and ream 6 H7 through the printed pin holes and the
  beam together, so the holes line up. Fit the shoulder bolts from the mag side, nylocks on the far side. Item 16 (pillar
  epoxy) stays.
- **Option C (Darren 2026-12-08, README §22).** Items 18 to 25 replace items 2 to 7 (joint bolts, nuts, disc springs,
  washers, seal cord), the 93 mm grip pillar in item 10, the sling bolt's captive nut in item 9, the M5 x 16 sling bolt in
  item 8 and all option B items (11 to 15, 17). Items 1, 16, the two 17 mm bedding pillars and the bungee clamp's two
  bolts and nuts stay. Printed parts: `rear_stock`, `main_body` (with cradle and lower unit), `forestock` (with hand
  stop), `bungee_clamp`; no dovetails, no halves.
- **Joints (#24).** Each joint is a printed sliding dovetail (60° flanks, 1:20 taper). Slide the tail home, then pull it
  tight with the one hidden bolt: stack washer, disc spring and head on the seat. Low, steady preload: the taper does the
  locking and the bolt only stops the tail backing out. The ISO 7093 18 mm washer in the plan does not pass the rear
  bolt's recess in the 25 mm butt, so both joints use the ISO 7089 12 mm washer under the 12.5 mm disc spring.
- **Rear bolt (r53).** Press the pillar into its bore from the grip base. Drop the nut into its hex pocket through the
  cradle floor before the action goes in. Slide the rear stock home, then a 5 mm key goes straight up into the grip base.
- **Front bolt (r53).** Drop the nut into its hex pocket through the barrel channel before the barrel goes in. Slide the
  forestock home, then a 4 mm key goes straight up into the recess under the main body. The snap-in `pocket_cover` is gone.
- **Item 16 (F-01):** bond the two bedding pillars with waxed bolts in and the action seated (release agent on the bolts and the receiver), so the pillars set where the action wants them. Without this bond, nothing but the pillar fit holds the stock to the action.
- **Item 10:** each bedding pillar runs from the head seat up through the cradle and ends flush with the bed, so the action sits on it (Darren 2026-11-30, reverts r50's shank-only cradle hole).

Removed in r48: 4 x DIN 7984 M6 x 16 (rear cross bolts), 2 x DIN 976 M6 rod (front studs), 6 of 8 ISO 4032 M6 nuts,
the DIN 7984 M5 x 12 grip-cap screw, the DIN 7984 M5 x 10 bungee clamp screw, and 3 of the M5 inserts (rear harness
connectors, grip core, bungee clamp).

Removed in r55: 2 x DIN 7984 M5 x 30 (hand stop screws) and the last 2 M5 heat-set inserts (hand stop). No inserts remain.

## Parts reused from the rifle (not bought)

| Item | Size | Qty | Status |
|---|---|---|---|
| Steel cross key (recoil abutment, 003300) | 20.0 across x 5.41 along the bore, rounded ends, stands 4 mm proud of the bed | 1 | Measured 2026-11-28 (#8). The seat is a round-ended slot 0.25 mm over size, 4.5 mm deep under the bed. |
| Sling | Biatar, tab 40 mm wide, 3.5 mm thick, 5.5 mm eyelet 17 mm from the tip | 1 | Measured. |
| Harness | clamp block 12.9 x 18.0, flange about 2 mm, grips a 5 mm lip; pad 52.2 mm off the clamp base | 1 | Measured 2026-11-28 (#13). Slides into the printed T-slot boss. |
| Harness bungee cords | 8 mm | 2 | Measured (#17). Through the two 9.5 mm holes 28 mm apart, r62: straight through, down the back face in grooves toward the butt, clamped under `bungee_clamp` by two M5 bolts. |

## Printed parts

| Component | Material | Notes |
|---|---|---|
| `rear_stock` | PAHT-CF | r58: swept-fork butt (`butt_type` 2): solid core, open belly, one teardrop window, 20 mm lower arm. Butt 25 mm wide, plate flange 40 mm, two hooks (bottom 80 mm, top 36 mm), dovetail tail, cord cleats, six spare-round bores in one row on the comb, side away from the cheek. Prints lying on its side, turned on the plate (hooks shortened for this, Darren 2026-11-29). The r42-r57 skeleton butt is kept in the model as the hidden `rear_stock_skeleton` (not exported) |
| `main_body` | PAHT-CF | joined with `action_cradle` and `lower_unit` before printing; both dovetail sockets, the two captive nuts (r58: no spare-round bores; they moved to the butt comb) |
| `action_cradle` | PAHT-CF | action-specific inlet, cross key seat, safety-lever notch |
| `lower_unit` | PAHT-CF | solid grip (sized to the hand: M, J, G), trigger guard, solid standing block |
| `forestock` | PAHT-CF | joined with `hand_stop` before printing; dovetail tail, four tilted spare-mag slots with printed retention tabs, harness T-slot boss, front bolt pocket |
| `hand_stop` | PAHT-CF | own component at the fitted position, joined to `forestock` before printing (r55); r59: the old sling clamp plate is part of it; carries the sling slot (tab slides in from the rear), grommet channel, bolt recess and captive M5 nut |
| `bungee_clamp` | PAHT-CF | r62: round-ended bar 12 x 43 x 6, flush in a pocket on the back of the butt, presses both cords 1.5 mm into their grooves; two counterbored M5 holes. Replaces the r60/r61 cleat cover. Print flat. |

No TPU parts (Darren 2026-11-28, built in r48). Grip and prone-hand texture: fuzzy skin in the slicer.

## Hole sizes in the printed parts

| Hole | Size | Standard behind it |
|---|---|---|
| M6 clearance (joints, action bolts) | 6.6 mm | ISO 273 medium fit for M6 |
| M5 clearance (sling bolt) | 5.5 mm | ISO 273 medium fit for M5 |
| Action bolt head counterbore | 11 mm, seat 29.9 mm up from the underside | DIN 7984 M6 head 10 mm |
| Joint bolt head recess (rear) | 13.5 mm | ISO 4762 M6 head 10 mm, 12.5 mm disc spring, 5 mm key |
| Pillar bore | 10.2 mm | 10 mm tube plus press fit |
| M6 nut slot | 10.3 mm across flats, 5.7 mm along the bolt | ISO 4032 M6 nut plus fit |
| M5 nut slot | 8.3 mm across flats, 5.0 mm thick | ISO 4032 M5 nut plus fit |
| Spare-round bore (r58: six in a row in the butt comb, 10 mm pitch) | 6.1 mm, 21 deep along a 20° slant, 5.55 mm lip at the mouth | .22 LR case 5.7 mm |
| Bungee holes | 9.5 mm, rounded mouths | 8 mm cord |
