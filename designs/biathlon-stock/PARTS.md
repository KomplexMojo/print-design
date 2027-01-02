# biathlon-stock: parts list

Everything that is not printed, plus the printed parts for reference. Sizes come from the Fusion build
(`b123d/design_params.py`, built by `b123d/stock.py`); the parameter that sets each size is named so the list can be re-checked after a change.
Every fastener is a standard catalogue size. Checked 2026-11-28 against r48; r49 (2026-11-29) adds only the debossed name, club and serial, no bought part. r53 (2026-11-30) replaces both joint bolts with ones a key reaches straight up from below, and adds a pillar at the grip bolt. r59 (2026-12-07) prints the sling clamp plate as part of the hand stop: same M5 x 20 bolt and nut, no separate plate. r55 (2026-11-30) prints the hand stop with the forestock: its two M5 x 30 screws and two inserts are gone. r62 (2026-12-07) adds two DIN 7984 M5 x 20 and two ISO 4032 M5 nuts for the bungee clamp bar. The 2026-12-08 split of the build into one module per part changes no part. The zero-support changes (2026-12-10, option C) add no bought part: the hand stop prints apart and the existing M5 x 35 sling bolt holds it, with a printed key. 2026-12-10: the bedding pillars are no longer glued; a 16 mm washer (item 21) under each bedding bolt head holds the stock, and the pillars are cut to 16 mm. Option B (2026-12-08, branch claude/option-b-halves, `OPTION_B`) adds four aluminium tubes, eight M5 cross bolts and nuts, and epoxy for the split halves (rows marked option B).

## Fasteners and hardware to buy

**What r70 (Option C, solid rear bar) uses:** item 1; item 8, the two M5 x 20 only; item 9, two nuts; item 10, the two 16 mm
pillars; both item 21s (the bedding washers and the beam screws); items 18 to 20, 22 to 25, 29, 30 and 31. Items 2 to 7,
11 to 17, 26, 27 and 28 belong to earlier builds and are not used. DIN 7984 M5 heads take a 3 mm key; M6, 4 mm.

| # | Item | Standard | Size | Qty | Where it goes | Set by |
|---|---|---|---|---|---|---|
| 1 | Low-head socket cap screw | DIN 7984, M6 x 25, A2 | head 10 x 4.3 mm (measured, #7), 4 mm key | 2 | Action bedding bolts (front and rear), from below | `act_bolt_len`, `act_cbore`, `act_cbore_d` |
| 2 | Socket head cap screw | ISO 4762 (DIN 912), M6 x 120, A2 (was M6 x 100; 100 mm grip, Darren 2026-12-08, F-09) | head 10 x 6 mm, 5 mm key | 1 | Rear joint (r63): straight up from the recess in the grip base, through the pillar and the dovetail tail, into the nut above it. Option B: the same bolt holds the grip to the main body only (the rear key has its own cross bolt, item 13) | `rjg_bolt_len`, `rjg_x`, `rjg_head_y` |
| 3 | Low-head socket cap screw | DIN 7984, M6 x 30, A2 | head 10 x 4.3 mm, 4 mm key | 1 | Front joint: straight up from the recess in the main body's underside; the head bears on the forestock's tail and pulls it into the socket | `fjv_bolt_len`, `fjv_x`, `fjv_head_y` |
| 4 | Hex nut | ISO 4032, M6, A2 | 10 mm across flats, 5.2 mm thick | 2 | Captive in the main body above each tail: rear one drops in from the action inlet (through the cradle floor), front one from the barrel channel | `nut_af`, `nut_m`, `rjg_nut_y0`, `fjv_nut_y0` |
| 5 | Disc spring | DIN 2093 A 12.5 x 6.2 x 0.7 | 12.5 mm outside, 1.0 mm free height | 2 | Under each joint bolt head: keeps the preload as PAHT-CF creeps and with temperature | `disc_d`, `disc_h` |
| 6 | Plain washer | ISO 7089, M6, A2 | 12 mm outside, 1.6 mm thick | 2 | Under each disc spring, on the joint bolt seats | `washer_d`, `washer_t` |
| 7 | EPDM O-ring cord | 2 mm section | about 0.4 m | 1 | Seal groove round each dovetail on the main body's joint faces | `seal_w`, `seal_depth` |
| 8 | Low-head socket cap screw | DIN 7984, M5 x 16 (1), M5 x 20 (2), A2 | head 8.5 x 3.5 mm, 3 mm key | 3 | Sling bolt (1, M5 x 16 since the 25 mm hand stop, 2026-12-08): up from the recess in the hand stop's underside, through the sling tab's eyelet, into the captive nut (r59). Bungee clamp (2, r62): through the clamp bar on the back of the butt into the nuts on the harness face | `sling_bolt_len`, `sling_cbore`, `sling_nut_y`, `bcp_bolt_len`, `bcp_cbore` |
| 9 | Hex nut | ISO 4032, M5, A2 | 8 mm across flats, 4.7 mm thick | 3 | Captive in the hand stop for the sling bolt (1); in hex pockets on the butt's harness face for the bungee clamp (2, r62) | `m5_nut_af`, `m5_nut_m`, `bcp_nut_z` |
| 10 | Aluminium tube | 10 mm outside x 1 mm wall (8 mm bore; was 10 x 1.5, changed 2026-12-13 because Amazon.ca has no 10 x 7 tube, Darren card) | cut to 16 mm (2, was 17; washer under the head, 2026-12-10) and 93 mm (1, was 73; 100 mm grip, F-09) | 3 | Pillars: both action bolts (16, from the washer up through the cradle to the action) and the rear joint bolt up the grip (93). The front one breaks about 0.5 mm into the magazine well's front wall, as on Darren's factory stock (Darren 2026-11-30) | `act_pillar_len`, `rjg_pillar_len` |
| 21 | Plain washer | ISO 7089, M8, A2 (on the M6 bedding bolts) | 16 mm outside, 8.4 mm bore, 1.6 mm thick | 2 | Under each bedding bolt head (Darren 2026-12-10, replaces the item 16 epoxy). It bears on the pillar and on the printed shoulder round it, so the stock is trapped between washer and action, like the factory stock's flanged collar. An 18 mm M6 washer would notch the trigger guard's front leg at the rear bolt | `act_washer_d`, `act_washer_t`, `act_cbore` |
| 11 | Aluminium tube (option B) | 6061-T6 round, 12 mm outside x 1.5 mm wall | cut to 90 mm | 2 | Across the front joint, one in each half (X 150 to 240): bonded in the main body; in the forestock the face-side bore is reamed 12 H7 (close slide), the mag-side one has 0.2 mm play (F-06) | `ob_ft_d`, `ob_ft_len`, `ob_ft_x1`, `ob_ft_y`, `ob_ft_z` |
| 12 | Aluminium tube (option B) | 6061-T6 round, 8 mm outside x 1 mm wall | cut to 68 mm (2) and 21 mm (1) | 3 | Across the rear joint, one in each half: bonded into bores in the main body and rear stock (X -122 to -54). Strap dowel (21 mm): trapped across both butt halves at the toe, its 6 mm bore is the prone-strap tie-off hole | `ob_rt_d`, `ob_rt_len`, `ob_rt_x1`, `ob_rt_y`, `ob_rt_z` |
| 13 | Low-head socket cap screw (option B) | DIN 7984, M5 x 45 (4), M5 x 40 (1), M5 x 20 (3), A2 | head 8.5 x 3.5 mm, 3 mm key | 8 | Cross bolts joining the left and right halves: 2 in the main body, 2 in the forestock (M5 x 45, one of them through the front key), 1 through the rear stock's socket and the rear key (M5 x 40, the rear joint bolt), 3 in the butt (M5 x 20). Head recessed on the face side | `ob_xb_main_l`, `ob_xb_key_l`, `ob_xb_rear_l` |
| 14 | Hex nut (option B) | ISO 4032, M5, A2 | 8 mm across flats, 4.7 mm thick | 8 | Captive in hex pockets on the mag side, 1 mm under the face, one per cross bolt | `m5_nut_af`, `m5_nut_m` |
| 15 | Structural epoxy (option B) | 2-part, for nylon/CF (e.g. 3M DP8005 or Loctite EA 9466 after a primer test) | about 10 ml | 1 | Cut faces of the three halves pairs and the four tube bores | |
| 16 | ~~Structural epoxy (all builds)~~ | removed 2026-12-10 | | 0 | Darren: no epoxy on the action pillars. Item 21 (washer on a printed shoulder) holds the stock instead. The pillars are a plain press fit | |
| 17 | Hand reamers (option B, tool) | 12 H7 and 8 H7 | | 1 each | Ream the face-side tube bores in the forestock and butt halves after printing (printed `ob_ream` 0.3 mm undersize, F-06) | `ob_ream`, `ob_tube_play` |
| 18 | Aluminium T-slot profile (option C) | 20 x 20 T-slot (2020), 6063-T6, clear anodised, 0.44 kg/m (Darren's drawing and spec sheet 2027-01-01; r69 and before assumed a V-slot): slot 6.2, 10.9 wide behind 1.8 lips, 6.1 deep, core 7.8, webs 1.1, bore 5, corners R2; Darren has it (measured 19.85 across, 2026-12-08) | cut to 330 mm | 1 | Front beam, X 140 to 470 at Y -29, screwed into the main body and the forestock. **Since r69 the rear beam is item 31, not the rest of this bar** (r68: rear beam about 168 from the same 500 mm bar). Its temper is unknown; whether to replace it with a certified one is still open (#129) | `oc_fb_len`, `oc_w`, `oc_slot_w` |
| 19 | Slide-in T-nut (option C) | M5, 2020 T-slot, 15 x 10 x 4.2 (Darren has them, measured 2026-12-08). **Try one in the bar first:** the slot narrows toward its floor, so 10 mm wide and 4.2 mm thick only goes in if the nut's lower edges are bevelled or rounded (see the note below) | | 4 (r68: 8) | One per forestock screw into the front beam: F1, F3, sling bolt, F4. The rear stock's screws go into the threads in item 31. They do not pass the slot opening: slide them in from the beam's free end before the forestock or rear stock goes on, and line each up through its screw hole | `oc_tip` |
| 20 | Low-head socket cap screw (option C) | DIN 7984, M5 x 10 (3), M5 x 12 (1), M5 x 16 (1), M5 x 20 (2), M5 x 35 (1), A2 | head 8.5 x 3.5 mm, 3 mm key | 8 | Forestock: F1 x 20 (X 228, underside), F3 x 10 (X 300, underside), sling bolt x 35 (up through the hand stop), F4 x 16 (through the harness track's floor). Rear stock, into the threads in item 31: R1 x 10 (2: X -172, one each side, r68 X -157; x 12 before the caps), R2 x 12 (X -190, underside), R3 x 20 (X -226, underside). All heads recessed | `oc_f1_len` ... `oc_r3_len`, `sling_bolt_len` |
| 21 | Low-head socket cap screw (option C) | DIN 7984, M5 x 12 (4), M5 x 20 (1), A2 | head 8.5 x 3.5 mm, 3 mm key | 5 | Hold both beams in the heart (Darren 2026-12-09: no epoxy, nothing through the front extrusion; each screw comes in from outside). Side screws x 12: X 207 both sides (front beam, T-nuts), X -111.5 both sides (rear bar, its own threads since r69; r68 X -104); every side screw has a twin at the same X on the other side (Darren 2026-12-09). Underside x 20: X 150, front beam's bottom slot | `oc_hs_len`, `oc_hf_x`, `oc_hr1_x`, `oc_hr2_x`, `oc_tf_len` |
| 22 | Slide-in T-nut (option C) | as item 19 | | 3 (r68: 5) | For item 21's three screws into the front beam; slide them into its heart end before fitting it | |
| 23 | Threadlocker (option C) | Loctite 243 (medium strength, oil tolerant) | a drop | 1 | Items 20 and 21 | |
| 24 | Bolt cap (option C, printed) | ASA, 9.3 mm disc x 2 mm with a 0.3 mm snap bead, one per exposed screw head | | 15 | Darren 2026-12-09: snaps into each counterbore 0.3 mm past the head (heart 5, forestock F1, F3, sling bolt, rear stock R1 both sides, R2, R3, grip guard rear screw, standing block lock); pry out with a pick for service. Component `bolt_caps`, print as a batch | `oc_cap_*` |
| 25 | Low-head socket cap screw (grip guard rear) | DIN 7984, M5 x 12, A2 | head 8.5 x 3.5 mm, 3 mm key | 1 | Darren 2026-12-11: up from a capped counterbore in the grip's rear tab at X -95 (not through the grip) into the thread in the rear bar's underside (r68: into item 26). Capped with one item 24 cap | `lu_rs_x`, `lu_rs_len` |
| 26 | ~~Slide-in T-nut (grip guard rear)~~ | removed in r69 | | 0 | Item 25 goes into the rear bar's own thread | |
| 27 | ~~Low-head socket cap screw (grip guard front)~~ | removed 2026-12-11 | | 0 | Darren (card): a hooked tab on the guard's front leg, in a slot in the main body, holds the front instead | |
| 28 | ~~Hex nut (grip guard front)~~ | removed 2026-12-11 | | 0 | With item 27 | |
| 29 | Low-head socket cap screw (standing block lock) | DIN 7984, M5 x 20, A2 | head 8.5 x 3.5 mm, 3 mm key | 1 | Darren 2026-12-12: up from a capped recess in the standing block's underside, through the dovetail tail into item 30 in the mount. Capped with one item 24 cap | `lu_ss_x`, `lu_ss_len` |
| 30 | Square nut (standing block lock) | DIN 562, M5, A2 | 8 mm square, 2.5 mm thick | 1 | Darren 2026-12-12: slides into a slot in the block mount from the mount's rear face (under the trigger guard) before the block goes on; it bears on the mount's own plastic | `lu_tb_nut_s`, `lu_tb_nut_m`, `lu_lk_skin` |
| 31 | **Solid rear bar** (r69, Darren 2026-12-30) | Buy by these words: "solid square bar, 20 x 20 mm, aluminium 6082-T6 (EN AW-6082 T6) or 6061-T6 / 6061-T6511, with a material certificate (EN 10204 type 3.1 or a mill test report)" | 20 x 20 mm, cut to 168 mm; drilled 4.2 mm and tapped M5 x 0.8 to the drawing `b123d/out/b1/rear_bar/rear_bar.png` | 1 | X -236 to -68 at Y -36: 87 mm in the main body, 81 mm in the rear stock. Replaces the slotted rear beam and its 7 T-nuts | `oc_rb_len`, `oc_w`, `oc_rb_tap_d`, `oc_rb_tap_depth` |
| 32 | Tools for item 31 | – | 4.2 mm drill, M5 x 0.8 tap, tapping fluid | 1 each | PRINT_GUIDE.md, "Rear bar and its test pieces" | |

Notes:
- **Item 19 in the T-slot bar (r70).** By the drawing the slot is 10.9 mm wide behind the lips down to 3.8 mm from the face, then
  narrows at 45 degrees. A nut against the lips ends 6.0 mm deep, where the slot is 6.4 mm wide, so the nut's two lower long edges
  must be cut back about 1.8 mm. Nuts sold for this profile are. A nut with square edges fits only up to 2.4 mm thick.
- **Buying item 31.** It must say T6, T651 or T6511: not "aluminium" alone, not 6063, not without a temper. It must measure
  19.8 to 20.0 mm across, so not 3/4 inch (19.05). One listing found in a web search, not opened: RS PRO square bar 6082-T6,
  20 x 20 mm, 1 m, RS stock number 136-8736.
- **Grip guard and standing block (Darren 2026-12-11).** Grip, trigger guard and standing block form one lower
  assembly. The grip keeps its original shape; a small sweep at its back runs into a rear tab under the wrist (up to 5 mm
  proud of the underside) and the grip guard's top plugs 6 mm into a pocket in the main body (the pocket walls locate it and hide the seam).
  It clips in at the front by a hooked tab in a slot by the magazine well and is held at the rear by one capped
  screw (item 25) up through the rear tab into the rear beam. The standing block slides onto the guard's front on a
  45 degree dovetail and is locked by a cap screw (item 29) up from its underside into a square nut (item 30) held in the mount.
  Fit order: beams in, action in with both bedding bolts, push
  the printed bore plug (in `bolt_caps`) up into the rear bolt's washer hole, slide item 30 into the mount's slot from its
  rear face, slide the block on and fit item 29 and its cap, hook the guard's front tab into its slot, swing the grip up into its pocket, then
  item 25 and its cap. Loctite 243 on all.
- **Option C beams are screwed, not bonded (Darren 2026-12-09).** Items 21 to 24 replace the beam epoxy. Nothing is
  drilled through the front extrusion; the solid rear bar has its own threads (r69). Slide the three T-nuts (item 22) into the front beam's heart end, push the beam into its socket,
  line the nuts up through the holes and fit the screws with Loctite 243. Then snap a cap (item 24) over every exposed
  head. Item 16 (pillar epoxy) was removed on 2026-12-10 (item 21).
- **Option C (Darren 2026-12-08, README §22).** Items 18 to 24 replace items 2 to 7 (joint bolts, nuts, disc springs,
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
- **Item 21 (2026-12-10, replaces F-01 epoxy):** press the pillars in from below, then fit each bedding bolt with its 16 mm washer. The washer covers the pillar end and the printed shoulder; tightened, the stock cannot be pulled off the action.
- **Item 10:** each bedding pillar runs from the head seat up through the cradle and ends flush with the bed, so the action sits on it (Darren 2026-11-30, reverts r50's shank-only cradle hole).

Removed in r48: 4 x DIN 7984 M6 x 16 (rear cross bolts), 2 x DIN 976 M6 rod (front studs), 6 of 8 ISO 4032 M6 nuts,
the DIN 7984 M5 x 12 grip-cap screw, the DIN 7984 M5 x 10 bungee clamp screw, and 3 of the M5 inserts (rear harness
connectors, grip core, bungee clamp).

Removed in r55: 2 x DIN 7984 M5 x 30 (hand stop screws) and the last 2 M5 heat-set inserts (hand stop). No inserts remain.

## Parts reused from the rifle (not bought)

| Item | Size | Qty | Status |
|---|---|---|---|
| Steel cross key (recoil abutment, 003300) | 20.0 across x 5.0 along the bore (5.41 as measured 2026-11-28; corrected 2026-12-14), rounded ends, stands 4 mm proud of the bed | 1 | Measured 2026-11-28 (#8). The seat is a round-ended slot 0.25 mm over size, 4.5 mm deep under the bed. |
| Sling | Biatar, tab 40 mm wide, 3.5 mm thick, 5.5 mm eyelet 17 mm from the tip | 1 | Measured. |
| Harness | clamp block 12.9 x 18.0, flange about 2 mm, grips a 5 mm lip; pad 52.2 mm off the clamp base | 1 | Measured 2026-11-28 (#13). Slides into the printed T-slot boss. |
| Harness bungee cords | 8 mm | 2 | Measured (#17). Through the two 9.5 mm holes 28 mm apart, r62: straight through, down the back face in grooves toward the butt, clamped under `bungee_clamp` by two M5 bolts. |

## Printed parts

| Component | Material | Notes |
|---|---|---|
| `rear_stock` | PAHT-CF | r58: swept-fork butt (`butt_type` 2): solid core, open belly, a recessed panel on both faces (12.5 mm web, Darren 2026-12-12) in place of the windows, 20 mm lower arm. Butt 25 mm wide, plate flange 40 mm, two hooks (bottom 80 mm, top 36 mm), dovetail tail, cord cleats, six spare-round bores in one row on the comb, side away from the cheek. Option C prints upright on its joint face, zero supports (b123d/PRINT_GUIDE.md). The r42-r57 skeleton butt is kept in the model as the hidden `rear_stock_skeleton` (not exported) |
| `main_body` | PAHT-CF | joined with `action_cradle` before printing (the lower unit too up to oc8; printed apart as `grip_guard` + `standing_block` since 2026-12-11); both dovetail sockets, the two captive nuts (r58: no spare-round bores; they moved to the butt comb) |; build style D (2026-12-14): recessed panel on both sides, X 201 back to -88, 4 mm deep forward of X 50 (IBU sticker on its floor) easing to 1.5 mm; prints bottom down
| `action_cradle` | PAHT-CF | action-specific inlet, cross key seat, safety-lever notch |
| `grip_guard` (was `lower_unit`) | PAHT-CF | solid grip (sized to the hand: M, J, G), trigger guard, mount plate with the dovetail groove. Printed apart since 2026-12-11: top countersunk 6 mm into a main body pocket, hooked front tab, rear tab with item 25 into item 26 (items 27, 28 removed); prints upside down on its stock face, support only inside the trigger opening |
| `standing_block` | PAHT-CF | the block below the mount line plus its top ahead of the leg (round finger dish, 2026-12-12); slides on a 45 degree dovetail, locked by items 29 and 30; prints on its front face, support only in the lock recess (hidden) |
| `forestock` | PAHT-CF | prints upright on its joint face, zero supports (hand stop printed apart since 2026-12-10, D4); dovetail tail, four tilted spare-mag slots with printed retention tabs, harness T-slot boss, front bolt pocket |; build style D (2026-12-14): 10 mm recessed panels on the face side and both sides of the nose
| `hand_stop` | PAHT-CF | own component at the fitted position, printed apart and held by the sling bolt plus a printed key (D4, 2026-12-10, reverses r55's join); prints upright on its stop face; r59: the old sling clamp plate is part of it; carries the sling slot (tab slides in from the rear), grommet channel, bolt recess and captive M5 nut |
| `bungee_clamp` | PAHT-CF | r62: round-ended bar 12 x 43 x 6, flush in a pocket on the back of the butt, presses both cords 1.5 mm into their grooves; two counterbored M5 holes. Replaces the r60/r61 cleat cover. Print flat. |

No TPU parts (Darren 2026-11-28, built in r48). Grip and prone-hand texture: fuzzy skin in the slicer.

## Hole sizes in the printed parts

| Hole | Size | Standard behind it |
|---|---|---|
| M6 clearance (joints, action bolts) | 6.6 mm | ISO 273 medium fit for M6 |
| M5 clearance (sling bolt) | 5.5 mm | ISO 273 medium fit for M5 |
| Action bolt washer + head counterbore | 16.5 mm, shoulder 30.9 mm up from the underside | ISO 7089 M8 washer 16 mm under a DIN 7984 M6 head |
| Joint bolt head recess (rear) | 13.5 mm | ISO 4762 M6 head 10 mm, 12.5 mm disc spring, 5 mm key |
| Pillar bore | 10.2 mm | 10 mm tube plus press fit |
| M6 nut slot | 10.3 mm across flats, 5.7 mm along the bolt | ISO 4032 M6 nut plus fit |
| M5 nut slot | 8.3 mm across flats, 5.0 mm thick | ISO 4032 M5 nut plus fit |
| Spare-round bore (r58: six in a row in the butt comb, 10 mm pitch) | 6.1 mm, 21 deep along a 20° slant, 5.55 mm lip at the mouth | .22 LR case 5.7 mm |
| Bungee holes | 9.5 mm, rounded mouths | 8 mm cord |

## Test prints (Darren 2026-12-14)

The harness and bungee test prints (`b123d/out/b1/print/test_harness.3mf`, `test_bungee.3mf`) use the parts above,
no new ones: harness test, one 20 x 20 bar offcut about 70 mm, one M5 T-nut and the F4 DIN 7984 M5 x 16 (item 20);
bungee test, the printed clamp bar, 2 x DIN 7984 M5 x 20 and 2 x ISO 4032 M5 nuts (items 8 and 9), and the two 8 mm cords.

## Printed assembly tools (tool set v1, issue #89, 2026-12-19)

No bought tools: a hacksaw and a 4 mm hex key do the rest. Generated per build by `b123d/tool_set.py` into
`b123d/out/<build>/tools/`.

| Tool | Count | Material | Driven by |
|---|---|---|---|
| A1 T-nut comb spacers (stay in the beam slots for good, one numbered set per slot with nuts) | 3 sets, 10 spacers in b1 (7 T-nuts, one per front beam screw; the solid rear bar needs none) | PETG | `oc_fb_x0/x1`, `oc_tf_x`, `oc_f1_x`, `oc_f3_x`, `sling_hole_x`, `harness_front_position`, `oc_hf_x`, `mag_side`; T-nut item 19 |
| A3 Beam cut jig (saw slot at the front beam length) | 1 | PETG or PLA | `oc_fb_len`, `oc_w` |
| A4 Pillar cut jig, press drift, bed anvil | 1 each | PETG or PLA | `act_pillar_len`, `act_pillar_d`, `act_pillar_id`, `act_cbore`, `act_cbore_d`, `act_bed_r` |
| A5 T-nut alignment pin | 1 | PETG | `cap_screw_d` |

