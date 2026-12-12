# Biathlon stock: design constraint set

The single list a design review is judged against. Compiled 2026-12-08 from every current source; updated the same day with the review fixes Darren approved (F-01 to F-10, PR #51). **This file
changes no geometry.** Where a value here disagrees with the model, the model is what the review reports on.

- **Design state reviewed:** r63 per-part build (PR #48, `claude/split-build-modules`) with Option B on top
  (PR #49, `claude/option-b-halves`, builds ob1 to ob3, in progress). Default variants: `butt_type` 2 (swept fork),
  `standing_block_type` 2 (palm saddle), `sling_type` 1 (Larsen). Athlete: Darren, left-handed (`face_side` +1),
  bolt on the left (`bolt_dir` -1).
- **Frame:** X forward along the bore (0 at the trigger blade), Y up (0 on the bore), Z to the shooter's right. mm.
- **Hard** = must hold; breaking it is a defect (rule, measured interface, or Darren's decision).
  **Soft** = target or preference; trade it only with a reason Darren can approve.
- **Precedence (Darren 2026-11-28):** HANDOFF.md and the newest dated decision beat older text, including the
  project instructions. Section 10 lists every disagreement found.

Source keys: **IBU** = MC 2026 Annex A / ECR 2026 (`research/ibu-stock-rules.md`). **HO** = `fusion/HANDOFF.md`.
**RM §n** = `fusion/README.md`. **INV** = `fusion/invariants.yaml` (id). **P** = `fusion/stock_build/params.py`.
**PARTS** = `PARTS.md`. **MEM** = project memory (dated Darren decisions). **SCAN** = factory 1827F stock scan
2026-11-27. **PI** = project instructions.

---

## 1. IBU rules (MC 3.1.6, ECR Art. 4)

| ID | Constraint | Value | H/S | Source | Checked by |
|---|---|---|---|---|---|
| IBU-1 | Depth below the bore of the forestock, **incl. magazine, trigger guard and standing block** | ≤ 140 mm (assembled; joint hardware and bosses count) | Hard | IBU 3.1.6.4 a | INV `ibu-depth-140`, `chk_depth_block`, `chk_depth_hstop` |
| IBU-1a | Pistol-grip depth: **exempt** from IBU-1 (rule names forestock, mag, guard; factory 1827F grip reaches ~146) | grip 100 long, bottom ~155 below bore; report its depth, don't cap it | Hard (decided) | MEM grip-length 2026-12-08; review F-09 | F-09 change set on PR #49 (grip check made report-only, invariant region fixed) |
| IBU-2 | Cheek piece thickness | ≤ 40 mm (now 25, `comb_width` = `butt_w`) | Hard | IBU 3.1.6.4 b | INV `ibu-cheek-40-*` |
| IBU-3 | No folding stock; joints fixed, tool-only, no quick release | – | Hard | IBU 3.1.6.4 c | design rule |
| IBU-4 | Closed, rigid trigger guard round the trigger | – | Hard | IBU 3.1.6.4 g | INV `guard-closed` |
| IBU-5 | Carrying harness fitted; sling width | sling ≤ 40 mm | Hard | IBU 3.1.6.4 h | `chk_sling_ibu` |
| IBU-6 | Rifle mass incl. accessories, excl. mags and ammo | ≥ 3.5 kg (r47 est. ~4.1 kg) | Hard | IBU 3.1.6.4 i | `fusion_balance.py` (estimate only; recheck after Option B) |
| IBU-7 | IBU marking surface, **both sides**: smooth, flat, ≥ 40 mm high, from 150 mm ahead of the trigger; no marks, holes, joint lines, bolt heads or spare ammo in it | X ≥ 150, 40 high | Hard | IBU 3.1.6.4 l, ECR 4.2 | INV `ibu-marking-*` (box X 150–185, Y −45 to −5), `chk_mark_ibu`, `chk_mark_round`, `chk_flute_mark` |
| IBU-8 | Detachable 5-round commercial mags; holders clearly separate from the mag well; mags held securely | – | Hard | IBU 3.1.6.5 | mag-slot INVs |
| IBU-9 | Spare rounds (relay: 3) in a purpose-made holder; not in the marking surface | holder present | Hard | IBU 3.1.6.4 j | INV `spare-round-bores` |
| IBU-10 | No batteries or powered parts; no sharp edges or brittle failure that raises injury risk | – | Hard | IBU MC 1.3 b, d | review |
| IBU-11 | Stock carries the control sticker; one configuration per event (no part swaps after control) | keep joints out of the marking surface | Hard | ECR 4.2.1, 4.2.2 | review |
| IBU-12 | A printed stock may count as "new material": ask the federation before **1 May 2027** | – | Soft (admin) | IBU MC 2.1, 2.3 | open |

## 2. Fixed action and barrel interface (Anschütz 1827F, `action_type` 1)

All hard. Literal values in INV `locked-action-params`; changing any needs Darren's approval and an INV edit in the
same commit.

| ID | Feature | Value | Source |
|---|---|---|---|
| ACT-1 | Receiver bed | Ø30.19, X −105 to 137; stock top Y −1.0 (nothing above) | SCAN, calipers; INV `bed-*`, `nothing-above-stock-top` |
| ACT-2 | Barrel channel (free float) | Ø28 (barrel 22 nominal, collar 24.2), action front to tip | MEM #22; INV `barrel-channel-clear` |
| ACT-3 | Action bedding bolts | 2 × DIN 7984 M6 × 25 from below at X 120.5 and 35.4 (85.1 c-c), holes 6.92, head seat Y −32.1, Ø11 counterbore | calipers, r48; INV `*-bolt-*` |
| ACT-4 | Bedding pillars | Al 10 × 1.5, cut 17 mm, from head seat flush to the bed; front one breaks ~0.5 into the mag well (as factory) | Darren 2026-11-30; PARTS #10 |
| ACT-5 | Cross key (recoil abutment) seat | 20.0 × 5.41 (+0.25), X 45, 4.5 deep under the bed, rounded ends | MEM #8; INV `cross-key-seat` |
| ACT-6 | Locating pin | Ø4 at X 131 (existence unconfirmed) | SCAN est.; INV `locating-pin` |
| ACT-7 | Trigger pocket | X −51 to 20, 26.2 wide, centre 1.2 toward bolt side (walls Z −14.3 / +11.9), floor Y −44.5, rear nose to −63 | SCAN, Darren 2026-11-27; INV `trigger-pocket-*` |
| ACT-8 | Trigger slot / finger opening | slot X −44 to 14, 20 wide, open to the finger hole | SCAN; INV `trigger-slot-clear`, `finger-opening-clear` |
| ACT-9 | Magazine well | X 56 to 116, 15 wide, open from bed down; 45° flared mouth; **mag drops free, nothing under it** | SCAN; INV `mag-well-*`, `mag-free-drop` |
| ACT-10 | Fortner bolt-handle notch | X −71 to 2, floor Y −17.6, on `bolt_dir` side; corners R3 | SCAN, r51; INV `bolt-notch-*` |
| ACT-11 | Safety-lever notch | 30 × 4.5, −4 to +26 from the bolt-notch front, below the bed line, bolt side | r50–r51 PLA fit; INV `safety-lever-notch` |
| ACT-12 | Bolt side open rear | from the notch back past the action rear | r50; INV `bolt-side-open-rear` |
| ACT-13 | Bolt travel | stock below the bolt for 45 mm behind the action (X −150 to −105) | Darren 2026-11-24; INV `bolt-travel-clear` |
| ACT-14 | Cradle | action-specific component, fused to the main body for printing, no fasteners; chosen by `action_type` preset | HO; RM §11 |
| ACT-15 | Fit-test rule | misfits are fixed in CAD parameters; no sanding, shimming or bedding compound. **Exception:** both 17 mm action pillars are bonded into their bores with structural epoxy, keyed by two filed grooves (PARTS item 16); no other bedding compound | MEM 2026-11-28; review F-01, Darren 2026-12-08 |

## 3. Athlete-fitted parameters (the only things that follow the fit record)

Everything not in this table is a fixed dimension (HO "Decided"). Fit-app form v2 letters in brackets.

| ID | Item | Parameter | Darren's value | Range / check | H/S | Source |
|---|---|---|---|---|---|---|
| FIT-1 | Length of pull, trigger blade to butt-plate **centre** | `lop` = m_AA [F] | 355 | `chk_lop_min`; heel/toe at `lop_heel` | Hard (rule), value fitted | Darren 2026-11-28 #32 |
| FIT-2 | Cheek height | `cheek_to_eye` = m_P [E]; `comb_top` = sight line − P | P 47, sight 45, comb −2 | `chk_cheek`, `chk_comb_flat` (≥ 80 comb) | Hard | MEM #15 |
| FIT-3 | Hand stop position | `handstop_position` = m_AG [G] | 350 | `chk_handstop_min` / `_max` | Hard | HO |
| FIT-4 | Front harness boss position | `harness_front_position` = m_AH [H] | 400 | `chk_harness_front_lo` / `_hi` | Hard | HO |
| FIT-5 | Rear harness (bungee) | m_AI [J]; fork butt uses fixed `fork_core_x − 5` (X −245) | 250 | `chk_fork_bungee_*` | Hard | r62–r63 |
| FIT-6 | Spare-mag side | `mag_side` = −`face_side` (away from the face) | left | mirror INVs | Hard | MEM, HO |
| FIT-7 | Grip girth, palm swell; grip length | `grip_circumference` = π·M [D]; swell from G [B]; `grip_length` **fixed at 100, no longer = J** (J still drives the forend rise, FIT-9) | M 40, G 100; length 100 | grip front (trigger reach) fixed; grip depth reported, not capped (IBU-1a) | Hard | HO, MEM 2026-11-25; review F-09, Darren 2026-12-08 |
| FIT-8 | Thumb room behind the bolt | `bolt_thumb_room` | 26.5 (measured on factory stock) | INV `thumb-room-clear` | Hard | MEM #16 |
| FIT-9 | Forend rise | ends one hand width (J) behind the hand stop | – | `chk_rise_split` | Hard | Darren 2026-12-07 |
| FIT-10 | Sling slot | `sling_type` (1 Larsen, 2 Anschütz) | 1 | `chk_sling_*` | Hard | r59 |
| FIT-11 | Name, club, serial deboss | fit record / `MARKING`; serial from `config_serial` | Darren Ditto / CNSC | `chk_mark_*` | Hard | r49 |

Rule: flag, never clamp. A limit broken by a fitted value is reported and built as specified (RM §6).

## 4. Hardware and BOM

| ID | Constraint | H/S | Source |
|---|---|---|---|
| HW-1 | Every bought part is a real catalogue size and listed in PARTS.md | Hard | PI, MEM |
| HW-2 | Cut lengths (tubes, pillars, rods) are whole mm; make the cut length the parameter and derive the print from it. Bolts are catalogue lengths. Fit clearances stay as calculated | Hard | Darren 2026-11-30 |
| HW-3 | Every head and nut recessed; nothing snags clothing | Hard | Darren 2026-11-24; INV `hardware-recessed` |
| HW-4 | Every fastener reachable with a standard key when assembled | Hard | Darren 2026-11-30 |
| HW-5 | No heat-set inserts (none remain since r55); captive ISO 4032 nuts instead | Hard | r55, MEM 2026-11-28 |
| HW-6 | Stainless A2 fasteners; ISO 273 medium clearance (M6 6.6, M5 5.5) | Soft | PARTS |
| HW-7 | Current BOM: 2 × DIN 7984 M6×25 (bedding), ISO 4762 M6×120 (rear joint, 100 mm grip), DIN 7984 M6×30 (front joint), 2 × M6 nut, 2 × DIN 2093 12.5 disc spring, 2 × ISO 7089 washer, EPDM 2 mm cord, 3 × DIN 7984 M5×20 + 3 × M5 nut (sling, bungee clamp), Al 10×1.5 (17, 17, 93), structural epoxy for the action pillars (item 16). Option B adds Al 12×1.5×90 (2), Al 8×1×68 (2) and ×21 (1), DIN 7984 M5×45 (4), M5×40 (1, rear key) and M5×20 (3), 8 × M5 nut, structural epoxy, 12 H7 and 8 H7 reamers (tool) | Hard (must match model) | PARTS |

## 5. Joints and structure

| ID | Constraint | Value | H/S | Source |
|---|---|---|---|---|
| JNT-1 | Three outer segments: rear stock, main body (action, grip, wrist, guard, block), forestock | splits X −108 and 215 | Hard | PI, HO |
| JNT-2 | Joints rigid and sealed, −30 to +30 °C, serviceable; rear length changed by reprinting the rear stock (no spacers) | – | Hard | PI, MEM 2026-11-28 |
| JNT-3 | Printed tapered sliding dovetail carries the load | 60° flanks, 1:20 taper, 45 long, snug, 1.5 past tip; rear 32×16 at Y −40; front 30×16 at Y −46 (**Option B front: 25 × 12 key**) | Hard | #24, r48; Option B 2026-12-08 |
| JNT-4 | One hidden bolt per joint, straight up from below, with washer + disc spring; EPDM seal round each tail | see HW-7 | Hard | r53 |
| JNT-5 | Lower unit, action cradle, hand stop: own components, joined to their segment for printing, no fasteners | – | Hard | HO |
| JNT-6 | Option B: segments split on the centre plane into halves, printed cut-face down; M5 cross bolts + epoxy join halves. Front: Al tubes across the joint, bonded in the main body, face-side bore reamed 12 H7 in the forestock. **Rear: the tubes are alignment pins only; the rear key with its DIN 7984 M5 × 40 cross bolt carries the rear joint** | tubes front 12×1.5×90 (X 150–240, Y −26, Z ±15), rear 8×1×68 (X −122 to −54, Y −29, Z ±15) | Hard while Option B is on | Darren 2026-12-08; review F-06 |
| JNT-7 | Structural loads each joint and segment must carry, with a stated safety factor on a stated allowable: **250 N at the bottom hook tip** (5× shock), **221 N harness** at the front boss (4.5 kg × 5, side and axial, shared with the rear bungee clamp), **150 N prone sling at 45°** at the hand stop with the forestock unsupported. Proof-load one printed joint pair with the hook case before committing PAHT-CF | 250 / 221 / 150 N | Hard | MEM print-strength-options; review F-07, Darren 2026-12-08 |
| JNT-8 | Thinnest structural web in PAHT-CF | `min_wall` 6 | Soft | P |
| JNT-9 | Joint section continuous: same outer section either side of each joint face | report `joint mismatch: none` (0.5 tol) | Hard | RM §20 |

## 6. Printability, H2S and materials

| ID | Constraint | Value | H/S | Source |
|---|---|---|---|---|
| PRN-1 | Every printed part fits the H2S | 340 × 320 × 340, any side, turned on the plate if needed | Hard | PI; INV `fits-h2s` |
| PRN-2 | Final structural parts | PAHT-CF, 0.6 nozzle, dried 80 °C, external spool, annealed 100 °C 8 h | Hard (final) | MEM materials, presets |
| PRN-3 | Prototypes | PLA indoor / PETG outdoor; never race PLA (creep, cold brittle) | Hard | research |
| PRN-4 | No TPU anywhere; grip and prone-hand texture from slicer fuzzy skin, not CAD | – | Hard | Darren 2026-11-28 |
| PRN-5 | ASA for accessories | – | Soft | PI |
| PRN-6 | Option B goal: no outside face on the plate or on a support | – | Soft (goal of Option B) | Darren 2026-12-08 |
| PRN-7 | Repo print rules: teardrop horizontal holes, 45° chamfers over steep overhangs, 0.4 mm bottom chamfer, fits from `printloop.fits` | – | Soft (Fusion model uses `fit_*` params instead) | CLAUDE.md |
| PRN-8 | Build is good only if every body valid with 1 lump, `chk_* below zero: none`, `joint mismatch: none`, `timeline problems: none`, `skipped rounds: none`; all invariants pass | – | Hard | HO |

## 7. Ergonomics and function

| ID | Constraint | Value | H/S | Source |
|---|---|---|---|---|
| ERG-1 | Balance: nose-heavy like the factory 1827F, CG ~X 140; no block move, no ballast | – | Hard | Darren 2026-11-28 #28 |
| ERG-2 | Standing block: guard + top 10 mm a fixed mount (32 wide, X 2 to 73, flat sides); variant below it; runs under the mag release, never under the magazine; joined to the guard on a smooth concave sweep, not an L | palm saddle: 124 below bore, 32→42 flare, 6 saddle | Hard | r33, r54 |
| ERG-3 | Trigger guard compact, tight under the body, no extra bars; opening 24 high, 32 wide | – | Hard | MEM, P |
| ERG-4 | Trigger reach fixed (grip front does not move with the hand) | – | Hard | MEM 2026-11-25 |
| ERG-5 | No thumb shelf on the grip | – | Hard | HO |
| ERG-6 | Butt plate 40 wide, butt body 25; bottom hook reach 80 tapering to 10 (armpit), top hook 36 | measured 82 / 44, shortened for PRN-1 | Hard | #25, #36 |
| ERG-7 | Spare mags: 4 in a row, 36 × 9.5 × 42 deep from the mouth, 4 mm corners, rounded mouths, axis 7° toward butt, printed flex tab + nub; 5 mm raised pad round the row; row from X 252; no indents opposite | – | Hard | #10, #18, #19, r59; X 252 from review F-02, Darren 2026-12-08 |
| ERG-8 | Spare rounds: 6 × .22 LR bores in one row in the fork butt's comb, side away from the cheek, X −202 to −252, 10 below comb top, 6.1 snug, 21 deep, 5.55 lip, leaning 20° toward the butt plate going in | – | Hard | r58, r63 |
| ERG-9 | Front harness: raised boss opposite the mags, T-slot mouth toward the butt, stop toward the muzzle, lips 5, track for 12.9 × 18 block; no rail, no through-hole, no added part | – | Hard | HO, #13 |
| ERG-10 | Rear harness: two 8 mm bungees through 9.5 holes 28 c-c, down the back face in grooves, printed clamp bar with 2 × M5 | – | Hard | r62 |
| ERG-11 | Hand stop one printed piece with the forestock; sling tab slides into a slot from the rear, grommet channel, one recessed M5 up into a captive nut; rear face rounded for the hand web | – | Hard | r55, r59 |
| ERG-12 | Prone strap tie-off hole through the butt toe (Option B: 8 × 1 × 21 Al dowel, 6 bore) | – | Hard | r44, Option B |
| ERG-13 | Handedness is a top-level parameter, not a mirror; bolt side separate (`bolt_dir`) | – | Hard | MEM 2026-11-23 |

## 8. Styling

| ID | Constraint | H/S | Source |
|---|---|---|---|
| STY-1 | "Hybrid": smooth flowing rounded body with geometric windows; inspired by, not copying, Anschütz Bionic | Soft | Darren 2026-11-24 |
| STY-2 | Three parts read as one design: matched widths and radii at the joints; `body_round` 6 on all rigid parts, easing to `butt_round` 4 on the butt | Hard | RM §10, r52 |
| STY-3 | Organic curves, no hard angles; rounded struts blending into the butt plate | Soft | Darren 2026-11-24 |
| STY-4 | Benchmark traits: deep solid-looking body, grip base joins the butt underline, deep thumb scoop into a level comb, flat-topped forestock with rounded square nose, slim guard loop blended in | Soft | MEM benchmarks 2026-11-27 |
| STY-5 | Butt: swept fork (solid core, open belly, one teardrop window, 20 mm lower arm); skeleton kept as hidden variant | Hard (current choice) | r58 |

## 9. Open items (waiting on Darren)

Action thread depth (`act_thread_engage` 8, placeholder); locating pin existence; harness neck width (`mini_neck_w` 10
placeholder) and stem thread; front bedding bolt head 0.75 mm into the magazine path; mag tilt direction and nub depth
(test print); Larsen and Anschütz tab and grommet sizes (Biatar placeholders); spare-round lip fit (test print); top
hook shape; unbuilt r59 hand-stop changes from PR #46 (`sling_hole_inset` 20.5,
`hs_width` 45, `hs_rear_r`); federation question on TC approval (IBU-12); fit-app submission method.

## 10. Conflicts between sources

Resolution column follows the precedence rule (HO and newest dated decision win). **Bold** = likely affects geometry
or compliance; the review should confirm.

| ID | Older / other source says | Newer / current says | Resolution |
|---|---|---|---|
| **C-1** | `chk_depth_grip` and INV `ibu-depth-140` ("block, guard and grip count"); P comment "IBU 140 mm caps it" | Grip exempt; ~100 long (2026-12-08) | Newer wins. INV region, `chk_depth_grip` and P comment must change with the grip rebuild |
| **C-2** | IBU-7: no bolt head or hole in the marking surface (X ≥ 150, INV box Y −45 to −5) | Option B main-body cross bolt at X 160, Y −46 (`front_split − 55`), Ø9.5 head recess reaches about Y −41 | Possible breach of a hard rule. No invariant report exists for ob1–ob3; run INVs on the Option B export |
| C-3 | PI: joints "into steel cross-dowels" | Dovetail + one hidden bolt (2026-11-28), Option B tubes (2026-12-08) | Newer wins |
| C-4 | PI: TPU butt pad, TPU sock on the block, "every TPU part mounts on a rigid feature" | No TPU (2026-11-28) | Newer wins |
| C-5 | PI: "Butt: one thickness, two rounded windows" | 25 body / 40 plate / 10 hook tip (2026-11-28); swept fork default (2026-12-04) | Newer wins |
| C-6 | PI: only LOP, cheek, hand stop, harness, mag side are fitted | HO adds grip (M, J, G), thumb room, forend rise, sling type | HO wins. `USER_FITTED` in P still lists only the PI set plus `face_side` |
| C-7 | PI "Open": harness sizes, bore-to-sight, thumb room, action measurements and scan, bolt positions | Measured 2026-11-27/28 (block 12.9 × 18, sight 45, thumb 26.5, scan, 85.1 c-c) | Newer wins; still open only as in §9 |
| C-8 | MEM: "grip length 80 mm for IBU margin" | ~100 (2026-12-08) | Newer wins |
| C-9 | HO lists `safety_side` as open (assumed bolt side) | P comment: "confirmed by the PLA fit photo 2026-11-29"; RM §16 confirmed | Treat as confirmed; HO line is stale |
| C-10 | RM §10: comb flat ≥ 90; name marking 10 short of the IBU surface | P: `chk_comb_flat` ≥ 80; `chk_mark_ibu` 5 mm | P is what builds. Confirm which margin Darren wants |
| C-11 | RM §10 fitted ranges: hand stop 307–365, harness 237–429 / 387–422 | Built at hand stop 350, harness 400; checks pass (39/15, 13/22.5) | RM table stale; checks are authoritative |
| C-12 | HO: bump `STOCK_REVISION` every revision | P still `r49` at r63 / ob3; serial prints R49 | Needs a bump at the next build |
| C-13 | CAD and HO use form v1 letters (J hand breadth, G palm, M grip, AG/AH/AI) | Fit form v2 letters (C, B, D, G, H, J); no thumb (N) on v2 | Mapping risk at the loader; N has no v2 source |
| C-14 | PARTS "reused": Biatar sling 40 × 3.5 | Darren owns a Larsen; `sling_type` 1 Larsen with Biatar placeholder sizes | Placeholder until measured |
| C-15 | `brief.md`: marking faces on the main body, cross-dowel joints, layout lengths | HO / RM current | `brief.md` is stale; HO wins |
| C-16 | IBU-1 assembled depth incl. "joint flanges and bolt bosses" | Front joint bolt and grip bolt recesses are underside features; Option B nuts | Confirm in the assembled export, not per part |
| C-17 | MEM 2026-11-23: balance on the standing block | Nose-heavy like factory (#28) | Newer wins |
