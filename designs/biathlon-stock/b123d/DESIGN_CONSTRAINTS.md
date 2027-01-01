# Biathlon stock: design constraints

The single list every change and every review is checked against. Ported from PR #50
(`review/design-constraints.md`, 2026-12-08, Fusion r63 / Option B) and brought up to the decisions of 2026-12-12.
**This file changes no geometry.** Where a value here disagrees with the model, the model is what a review reports on,
and the disagreement is a finding.

- **Design state:** build123d Option C (`b123d/`, merged in PR #57), with the grip-guard stack PR #60 to #63 on top
  (unmerged at the time of writing). Default variants: `butt_type` 2 (swept fork), `standing_block_type` 2 (palm
  saddle), `sling_type` 1 (Larsen). Athlete: Darren, left-handed (`face_side` +1), bolt on the left (`bolt_dir` -1).
- **Frame:** X forward along the bore (0 at the trigger blade), Y up (0 on the bore), Z to the shooter's right. mm.
- **Hard** = must hold; breaking it is a defect (rule, measured interface, or Darren's decision).
  **Soft** = target or preference; trade it only with a reason Darren approves.
- **Precedence:** Darren's newest dated decision wins, then `HANDOFF.md` ("Decided. Do not revert"), then this
  file, then the project instructions, then older notes. §11 lists the disagreements found.

Source keys: **IBU** = MC 2026 Annex A / ECR 2026 (`research/ibu-stock-rules.md`). **HO** = `HANDOFF.md`.
**RM §n** = `DESIGN_HISTORY.md`. **INV** = `invariants.yaml` (id). **P** = `design_params.py`.
**PARTS** = `PARTS.md`. **OH** = `b123d/overhang_check.py` (PR #61 on). **PI** = project instructions.
**D yyyy-mm-dd** = Darren's dated decision.

---

## 0. Source, tools and workflow

| ID | Constraint | H/S | Source |
|---|---|---|---|
| SRC-1 | build123d in `designs/biathlon-stock/b123d/` is the only source of geometry and parameters. The Fusion build was removed (2026-12-12); `exports/oc8` is the accuracy reference. Any CAD app is a STEP viewer only; never model there | Hard | D 2026-12-10 |
| SRC-2 | Parameters live in `b123d/design_params.py` and `b123d/stock_params.py`; new dimensions go into params, never as numbers in geometry code | Hard | HO |
| SRC-3 | Every change follows the HO per-change checklist: build; invariants all pass; pytest (in `b123d/`); `print_export.py` (files plus orientation images); `overhang_check.py` and `sliver_check.py` (no new region); `fea_check.py` (every load case SF >= 2, advisory pocket candidates); update `PRINT_GUIDE.md`, `README.md`, `PARTS.md`; commit outputs with the code; push to a PR | Hard | PI, HO |
| SRC-4 | Base every change on the newest merged or stacked work. Re-check after each build that earlier fixes are still there (PR #60 once dropped PR #58's fixes; the block's finger dip has been lost twice) | Hard | D 2026-12-11, D 2026-12-12 |
| SRC-5 | Pinned image comments are change requests. Options only when Darren asks. Batch markup into one build. No renders after a change; Darren reviews in the viewer | Hard (workflow) | PI, HO |
| SRC-6 | The design is driven by the fit application. Every athlete-fitted value (§3) comes from the fit record, and a change of handedness rebuilds correctly (not a mirror) | Hard | PI |

## 1. IBU rules (MC 3.1.6, ECR Art. 4)

Flag every risk to these; never clamp a fitted value to hide one.

| ID | Constraint | Value | H/S | Source | Checked by |
|---|---|---|---|---|---|
| IBU-1 | Depth below the bore of the forestock, **incl. magazine, trigger guard and standing block** | ≤ 140 mm, assembled | Hard | IBU 3.1.6.4 a | INV `ibu-depth-140`, `chk_depth_block`, `chk_depth_hstop` |
| IBU-1a | Pistol grip is **exempt** from IBU-1 (the factory 1827F grip reaches ~146) | grip ~100 long; report its depth, don't cap it | Hard (decided) | D 2026-12-08 | report only |
| IBU-2 | Cheek piece thickness | ≤ 40 mm (now 25) | Hard | IBU 3.1.6.4 b | INV `ibu-cheek-40-*` |
| IBU-3 | No folding stock; joints fixed, tool-only, no quick release | – | Hard | IBU 3.1.6.4 c | review |
| IBU-4 | Closed, rigid trigger guard round the trigger | – | Hard | IBU 3.1.6.4 g | INV `guard-closed` |
| IBU-5 | Carrying harness fitted; sling width | sling ≤ 40 mm | Hard | IBU 3.1.6.4 h | `chk_sling_ibu` |
| IBU-6 | Rifle mass incl. accessories, excl. mags and ammo | ≥ 3.5 kg | Hard | IBU 3.1.6.4 i | `weight_estimate.py` (out/b1: 3.88 kg PLA proto, 4.31 kg PAHT-CF final, estimate) |
| IBU-7 | IBU marking panel, **both sides**: a flat, unbroken sticker area, 40 high, from X 150 for 50 mm | X 150–200, Y −47 to −7 | Hard | IBU 3.1.6.4 l; D 2026-12-10 (sticker area only) | INV `ibu-marking-*` |
| IBU-7a | Openings outside that panel are fine (e.g. the T-nut screw from below at X 150) | – | Hard (decided) | D 2026-12-10 | – |
| IBU-8 | Detachable 5-round mags; holders clearly separate from the mag well; mags held securely | – | Hard | IBU 3.1.6.5 | mag-slot INVs |
| IBU-9 | Spare rounds in a purpose-made holder, not in the marking panel | holder present | Hard | IBU 3.1.6.4 j | INV `spare-round-bores` |
| IBU-10 | No powered parts; no sharp edges or brittle failure that raises injury risk | – | Hard | IBU MC 1.3 | review; see PRN-9 |
| IBU-11 | One configuration per event; joints and parts can't be swapped after control | – | Hard | ECR 4.2 | review |
| IBU-12 | A printed stock may count as "new material": ask the federation before **1 May 2027** for IBU-level races | – | Soft (admin) | IBU MC 2.1, 2.3 | open |

## 2. Fixed action and barrel interface (Anschütz 1827F, `action_type` 1)

All hard and exact. Literal values in INV `locked-action-params`; changing any needs Darren's approval and an INV edit
in the same commit.

| ID | Feature | Value | Source |
|---|---|---|---|
| ACT-1 | Receiver bed | Ø30.19, X −105 to 137; nothing above the stock top | scan, calipers; INV `bed-*` |
| ACT-2 | Barrel channel (free float) | Ø28, action front to tip | INV `barrel-channel-clear` |
| ACT-3 | Action bedding bolts | 2 × DIN 7984 M6 × 25 from below, 85.1 c-c, explicit positions | INV `*-bolt-*` |
| ACT-4 | Bedding pillars and hold-down | Al 10 × 1 mm wall (10 × 8) cut 16; ISO 7089 M8 washer (16 × 8.4 × 1.6) under each head on the pillar and a printed shoulder (`act_washer_*`, counterbore 16.5). **No epoxy** | D 2026-12-10 (supersedes F-01) |
| ACT-5 | Cross key seat | 20.0 × 5.0 (+0.25), X 42.9 (10 c-c ahead of the rear bolt; was 5.41 at X 45), 4.5 deep, rounded ends | INV `cross-key-seat` |
| ACT-6 | Trigger pocket | X −51 to 20, 26.2 wide, floor Y −44.5 | INV `trigger-pocket-*` |
| ACT-7 | Trigger slot (`trigger_slot_x0` −26 since the grip moved 18 forward) and finger opening | factory opening X −31 to 27, blade mid-opening for winter gloves | D 2026-12-10, D 2026-12-11; INV `trigger-slot-clear`, `finger-opening-clear` |
| ACT-8 | Magazine well | X 56 to 116, 15 wide, 45° flared mouth; **the mag drops free, nothing under it** | INV `mag-well-*`, `mag-free-drop` |
| ACT-9 | Fortner bolt-handle notch, safety-lever notch, bolt side open rear | as built, bolt side | INV `bolt-notch-*`, `safety-lever-notch`, `bolt-side-open-rear` |
| ACT-10 | Bolt travel and thumb room: nothing behind the action for 45 mm of bolt travel plus 26.5 thumb room; wrist rises in an S-curve beside the action | – | PI; INV `bolt-travel-clear`, `thumb-room-clear` |
| ACT-11 | Action cradle: action-specific component chosen by `action_type`, joined to the main body for printing | – | HO |
| ACT-12 | Fit-test rule: misfits are fixed in CAD parameters; no sanding, shimming or bedding compound | – | D 2026-11-28 |

## 3. Athlete-fitted parameters (the only things that follow the fit record)

Everything else is a fixed dimension. Rule: flag, never clamp.

| ID | Item | Parameter | Darren's value | Check | Source |
|---|---|---|---|---|---|
| FIT-1 | Length of pull, trigger blade to butt-plate centre | `lop` | 355 | `chk_lop_min`, `chk_rear_plate` (rear stock upright on the H2S) | HO |
| FIT-2 | Cheek height | `cheek_to_eye`; comb = sight line − P | P 47, sight 45 | `chk_cheek`, `chk_comb_flat` | HO |
| FIT-3 | Hand stop position | `handstop_position` | 350 | `chk_handstop_*`, `chk_sling_top` (bolt lands on the front beam) | HO |
| FIT-4 | Front harness boss | `harness_front_position` | 400 | `chk_harness_front_*` | HO |
| FIT-5 | Rear harness (bungees) | fork butt fixed X −245 | – | `chk_fork_bungee_*` | r62 |
| FIT-6 | Spare-mag side | `mag_side` = −`face_side` (away from the face) | left side | mirror INVs | PI |
| FIT-7 | Grip: girth M, palm swell G; length fixed ~100 | `grip_circumference`, swell from G | M 40, G 100 | grip front fixed (trigger reach) | D 2026-12-08 |
| FIT-8 | Forend rise ends one hand width (J) behind the hand stop | – | – | `chk_rise_split` | r59 |
| FIT-9 | Sling slot | `sling_type` (1 Larsen, 2 Anschütz) | 1 | `chk_sling_*`; **Larsen sizes still open** | r59 |
| FIT-10 | Name, club, serial deboss on the spare-mag pad | fit record / `MARKING`; `config_serial` | – | `chk_mark_*` | D 2026-12-09 |
| FIT-11 | Handedness is a top-level parameter, not a mirror; bolt side separate (`bolt_dir`) | `face_side`, `bolt_dir` | +1, −1 | mirror INVs | PI |

## 4. Hardware and BOM

| ID | Constraint | H/S | Source |
|---|---|---|---|
| HW-1 | Every bought part is a real catalogue size and listed in `PARTS.md` | Hard | PI |
| HW-2 | Cut lengths are whole mm (32, not 31.234); the cut length is the parameter and the print derives from it. Bolts are catalogue lengths. Fit clearances stay as calculated | Hard | D 2026-11-30 |
| HW-3 | Every head and nut recessed or capped; nothing snags clothing | Hard | PI; INV `hardware-recessed` |
| HW-4 | Every fastener reachable with a standard key when assembled | Hard | D 2026-11-30 |
| HW-5 | No heat-set inserts; nuts captive, T-nuts in the front beam, threads in the solid rear bar, or a square nut in a printed slot | Hard | r55 |
| HW-6 | Stainless A2; ISO 273 medium clearance (M5 5.5, M6 6.6); Loctite 243 on beam screws | Soft | PARTS |
| HW-7 | `PARTS.md` matches the model after every change (items, lengths, quantities) | Hard | PI |

## 5. Structure and joints (Option C)

| ID | Constraint | Value | H/S | Source |
|---|---|---|---|---|
| JNT-1 | Three outer segments, main body (heart), forestock, rear stock, on a 20 × 20 aluminium backbone | rear joint X −155 (r68: −140), front X 215; forend tip 495 | Hard | D 2026-12-08, D 2026-12-30 (#132) |
| JNT-2 | Backbone: slotted front beam 330 (X 140 to 470); solid rear bar 168 (X −236 to −68) in certified 6082-T6 or 6061-T6 | each ≥ 60 mm into the heart (rear 87) | Hard | D 2026-12-08, D 2026-12-30 (#132); `chk_oc_*_bond` |
| JNT-3 | Beams held by DIN 7984 M5 screws from outside: into T-nuts in the front beam, into M5 threads in the solid rear bar. **The front beam is never drilled; no epoxy.** Every side screw has a twin at the same X on the other side | – | Hard | D 2026-12-09, D 2026-12-30 (#132) |
| JNT-4 | Forestock and rear stock slide on the beams and screw to them with M5 (forestock into T-nuts, rear stock into the rear bar's threads); heads recessed and capped (printed ASA snap caps) | – | Hard | D 2026-12-09 |
| JNT-5 | Joints rigid −30 to +30 °C, serviceable; rear length changed by reprinting the rear stock | – | Hard | D 2026-11-28 |
| JNT-6 | **Grip assembly** (grip + trigger guard, standing block on it): clips in at the front by a hooked tab in a slot by the mag well, held by **one** capped DIN 7984 M5 × 12 behind the grip, up through a rear tab into a thread in the rear bar. Top plugs 6 mm into a main-body pocket. Standing block slides onto the guard's front on a 45° dovetail, locked by a capped DIN 7984 M5 × 20 up from the block bottom into a DIN 562 square nut slid into the mount from its rear face | – | Hard | D 2026-12-11 (cards E and markup), D 2026-12-12 (lock) |
| JNT-7 | Hand stop prints apart, held by the M5 × 35 sling bolt into the front beam, located by a printed key | – | Hard | D 2026-12-10 (D4) |
| JNT-8 | Every hole, slot or pocket in one part lines up with a feature on its mating part (a screw, nut, key or tab). A hole with no partner is a defect | – | Hard | D 2026-12-12 (block nut hole with nothing above it) |
| JNT-9 | Load cases with a stated safety factor: 250 N at the bottom hook tip, 221 N harness at the front boss, 150 N prone sling at 45° at the hand stop. Proof-load a PETG print before PAHT-CF | – | Hard | D 2026-12-08 |
| JNT-10 | Thinnest structural web in PAHT-CF | `min_wall` 6 | Soft | P |
| JNT-11 | Same outer section either side of each joint face; seams read as one design | 0.5 tol | Hard | RM §20 |

## 6. Printability, H2S and materials

| ID | Constraint | Value | H/S | Source |
|---|---|---|---|---|
| PRN-1 | Every printed part fits the Bambu H2S | 340 × 320 × 340 | Hard | PI; INV `fits-h2s` |
| PRN-2 | Final parts PAHT-CF (0.6 nozzle, dried, annealed); prototypes PLA or PETG (never race PLA); accessories ASA | – | Hard | PI |
| PRN-3 | **No TPU anywhere.** Grip texture from slicer fuzzy skin, not CAD | – | Hard | D 2026-11-28 |
| PRN-4 | **Zero supports on visible surfaces:** every visible overhang 45° or steeper in that part's print orientation. Keep the strength and the looks (teardrop or diamond tops on holes, 45° roofs, chamfers cut in, not wedges added) | – | Hard | PI, HO |
| PRN-5 | **Support marks are fine on internal or hidden faces** (joints, pockets, faces covered by another part). Never change geometry or print orientation just to avoid supports there | – | Hard | D 2026-12-11 (supersedes strict zero-support) |
| PRN-6 | Overhang gate: no NEW down-facing visible region flatter than 45° vs the baseline. Hidden faces (looking into material within 40 mm) pass; baseline entries need Darren's OK | – | Hard | OH (PR #61) |
| PRN-7 | Print orientation is fixed per part (main body on its side at 46°, forestock upright on its joint face, rear stock upright, grip guard upside down on its stock face); `print_export.py` writes it, don't auto-orient | – | Hard | HO |
| PRN-8 | Build is good only if every part is valid, the STL closes, all invariants pass and no `chk_*` is below zero | – | Hard | HO |
| PRN-9 | **No thin slivers.** Don't create geometry with small slivers: no wall, strip, wedge or knife edge thinner than **2 mm** where faces, seams or cuts meet. Seams between parts meet cleanly or are trimmed back; a cut that would leave a sliver is moved, widened or merged. Gate: `b123d/sliver_check.py` + `sliver_baseline.json` (PR #63) fails on new blades; the 2 mm design limit is stricter than the gate | 2 mm | Hard | D 2026-12-12 (2 mm by card) |

## 7. Ergonomics and function

| ID | Constraint | H/S | Source |
|---|---|---|---|
| ERG-1 | Balance nose-heavy like the factory 1827F (CG ~X 140); no ballast | Hard | D 2026-11-28 |
| ERG-2 | Standing block: runs under the mag release, never under the magazine; guard-to-block transition a smooth concave sweep, not an L | Hard | r33, r54 |
| ERG-3 | **Finger dip**: a round dish in the block top under the mag release (`blk_dip_*`, sphere r 20, 10 deep, edges rounded, every block variant), a semicircle seen from the front, so a gloved finger fits below the lever. It stops at the block mount. Check it is present after every build | Hard | D 2026-12-10, D 2026-12-12 |
| ERG-4 | Trigger guard compact, tight under the body, no extra bars; grip 18 mm forward (opening rear 31 behind the blade) | Hard | D 2026-12-10 |
| ERG-5 | Trigger reach fixed; no thumb shelf on the grip; no grip scallop | Hard | HO |
| ERG-6 | Butt plate 40 wide, body 25; bottom hook tapers to 10 (armpit), fixed (non-adjustable) butt for prone and standing | Hard | D 2026-11-28 |
| ERG-7 | Spare mags: 4 in a row on the forestock, side away from the face, slots 36 × 9.5 × 42, rounded corners and mouths, printed flex tab and nub, top-loading in Option C | Hard | PI, r59 |
| ERG-8 | Spare rounds: printed bores (6 × .22 LR) in the fork butt's comb, side away from the cheek; no add-on holder | Hard | r58 |
| ERG-9 | Front harness: raised T-slot boss opposite the mags, mouth toward the butt, stop toward the muzzle, at the measured position; no rail, no through-hole. Leave 45 mm bolt clearance plus thumb room | Hard | PI |
| ERG-10 | Rear harness: two 8 mm bungees through the butt under a printed clamp bar (2 × M5) | Hard | r62 |
| ERG-11 | Hand stop with sling tab sliding into a slot inside it, one recessed M5 | Hard | r59 |
| ERG-12 | Sling-cable tie-off: 3.5 teardrop hole from the toe's underside | Hard | D 2026-12-10 |

## 8. Styling

| ID | Constraint | H/S | Source |
|---|---|---|---|
| STY-1 | "Hybrid": smooth, flowing, rounded body with geometric windows; inspired by, not copying, the Bionic | Soft | D 2026-11-24 |
| STY-2 | Smooth sweeping curves, **no hard angles**; transitions are S-curves of two rounds | Hard | PI, HO |
| STY-3 | Three parts read as one design: matched widths and radii at the joints | Hard | RM §10 |
| STY-4 | Rear stock is the swept fork with teardrop windows (one large drop, three small on an arc), pointing at the butt with 45° flanks | Hard | PI, D 2026-12-10 |

## 9. Bought-part sizes in use (summary)

See `PARTS.md` for the full list. Option C uses: 2020 T-slot bar in 6063-T6 (330, front), solid 20 × 20 bar (168, rear, tapped M5), M5 slide-in T-nuts (front), DIN 7984 M5
screws (8 forestock / rear, 5 heart, 1 grip rear), DIN 7984 M6 × 25 bedding bolts with ISO 7089 M8 washers, Al 10 × 1 mm wall
pillars cut 16, DIN 7984 M5 × 20 with a DIN 562 square nut in the mount (block lock), bungee clamp M5 × 20 with nuts,
printed ASA bolt caps.

## 10. Open items (waiting on Darren)

Larsen sling tab and grommet sizes (placeholder); action thread depth; harness neck width and stem thread; mag tilt
direction and nub depth (test print); spare-round lip fit (test print); top hook shape; federation question (IBU-12);
`STOCK_REVISION` still r49; balance estimate for Option C.

## 11. Disagreements between sources

| ID | Older / other says | Current | Resolution |
|---|---|---|---|
| C-1 | PR #50: Fusion is the source; HO per-change checklist in Fusion | build123d is the source (D 2026-12-10) | Newer wins |
| C-2 | PR #50: dovetail joints + joint bolts; Option B halves and tubes | Option C backbone, no dovetails at the segment joints, no halves (D 2026-12-08) | Newer wins; Option B is kept in the code but not built |
| C-3 | PR #50 ACT-15: epoxy-bonded pillars (F-01) | Washer on a printed shoulder, no epoxy (D 2026-12-10) | Newer wins |
| C-4 | PR #50 PRN-6 / HO: zero supports everywhere | Zero supports on visible faces only; hidden faces may have support marks (D 2026-12-11) | Newer wins |
| C-5 | PR #50: lower unit joined to the main body for printing | Grip assembly prints apart; front clip, one screw behind the grip (D 2026-12-11) | Newer wins |
| C-6 | PR #50 IBU-7: no hole or bolt head anywhere in X ≥ 150 | Marking panel is a sticker area only; the X 150 underside screw is fine (D 2026-12-10) | Newer wins |
| C-7 | Grip "80 mm for IBU margin" | ~100, exempt from 140 (D 2026-12-08) | Newer wins; `chk_depth_grip` must report only |
| C-8 | Marking on the main body below the flute | On the spare-mag pad's outer face (D 2026-12-09) | Newer wins |
| C-9 | `USER_FITTED` in P lists only lop, cheek, hand stop, harness, face side | Grip and sling type also follow the athlete (PI, HO) | P list to be extended at the next model change |
| C-10 | `brief.md`: cross-dowel joints, layout lengths | HO / this file | `brief.md` is stale |
