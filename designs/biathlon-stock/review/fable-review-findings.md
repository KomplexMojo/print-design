# Biathlon stock: design review findings

Date: 2026-12-08. Findings only: no model, parameter, invariant, export or document was changed, and Fusion was not run.

## 1. What was reviewed

| Item | Commit / folder | Used for |
|---|---|---|
| Constraint set and brief | `a4eed5d` (PR 50), `review/design-constraints.md`, `review/fable-review-brief.md` | the yardstick |
| Per-part design r63 | PR 48; `exports/r63/`, `views-r63/`, `fusion/build_r63.log` | baseline, measured on the meshes |
| Option B export ob3 | code at `c2cf90f`; `exports/ob3/`, `views-ob3/`, `fusion/build_ob3.log` | Option B measurements, only where the geometry did not change later |
| Option B code at head | `490ae9a` (PR 49: `842b5ab`, `6c8dff5`, `490ae9a` on top of `c2cf90f`) | code review; no export or log exists for it |

Evidence tags used below:

- **[r63 mesh]**, **[ob3 mesh]**: measured on the exported STL files with my own scripts (ray casts, box fill by boolean, bounding boxes, rotation search for bed fit, face normals for overhang).
- **[head code]**: read in the source at `490ae9a`.
- **[head eval]**: the expressions of `params.py` at `490ae9a`, evaluated offline on top of the ob3 base values. The same evaluator reproduces every exported `value_mm` of r63 and ob3 exactly, so the arithmetic is trusted; the built geometry is not verified.
- **estimate**: a hand calculation. Each one states load, section, material value and safety factor.

Option B is still moving. Findings marked "Option B, unstable" rest on geometry that changed in the last three commits or will change again; recheck them on the next export.

Tests and tools run (details in section 9): `invariants.py` on r63 83 of 83 pass; on ob3 81 of 83 pass; `pytest` 115 passed, 0 failed, 1 warning; `compare_exports.py r63 ob3` differs only where expected.

## 2. Ranked summary

Severity: S1 breaks IBU or a fixed interface, or is unsafe. S2 breaks another Hard constraint or will likely fail in use. S3 Soft constraint, printability or cost. S4 documentation only.

| ID | Sev | Constraint | Finding | Fix | Conf. | Applies to |
|---|---|---|---|---|---|---|
| F-01 | S1 | ACT-3, ACT-4, ACT-15, HW-1; new ACT-16 | Nothing but the pillar fit holds the stock to the action: bolt head Ø10 = pillar Ø10 in a Ø10.2 bore | Specify and list a keyed structural bond for the two pillars now; decide on a positive capture | medium | both |
| F-02 | S2 | ERG-7, JNT-6, PRN-8 | Front tube bores break into spare-mag slot 1 (up to 2.9 mm long gap) | Move the mag row to X 252 (needs Darren) or shorten the tubes to 84; correct `chk_ob_ft_mags` | high | Option B (ob3 and head) |
| F-03 | S2 | PRN-8 | Four `chk_*` rows are negative at head, so the next Option B build cannot be "good" | Four small parameter or check-row changes | high | Option B head, unstable |
| F-04 | S2 | ERG-2, IBU-4, ACT-7 | The 12 mm rear key lifts the wrist underside 2 mm: block 122, guard bar and trigger floor move | Pin `wrist_under_y` in `OPTION_B_PARAMS` | high | Option B head, unstable |
| F-05 | S2 | JNT-5, JNT-6, PRN-6 | Hand stop, lower unit and cradle are whole bodies with no defined joint to the halves | Split them on the centre plane and join each half to its segment half in `option_b.py` | high | Option B |
| F-06 | S2 | JNT-2, JNT-6, JNT-7 | Slide-fit tubes (0.5 mm play) carry no bending until the joint has tilted; the keys were shortened as if they did | Close ream fit for the tubes in fore and rear; treat rear tubes as alignment only | medium | Option B |
| F-07 | S2 | JNT-7; new JNT-10 | Neither joint was ever checked against the project's own load cases; the 5x drop on the hook exceeds my estimate of rear-joint strength | Add numeric load cases, add the joints to the checks, proof-load a printed joint | medium (low on the numbers) | both |
| F-08 | S2 | ERG-10, PRN-8 | Built `bungee_d` is 9 mm, `params.py` says 8 mm measured: clamp squeeze is 0.5 mm, not 1.5 | Make the build write the row; add a parameter invariant | high (cause medium) | both |
| F-09 | S2 | IBU-1a, FIT-7, FIT-9, HW-2 | Grip 100 is not a one-number change: `m_J` is shared, three checks go negative, one invariant region is wrong | Change set of seven items, listed in the finding | high | both |
| F-10 | S2 | IBU-7, PRN-8 | INV `ibu-marking-*` passed on ob3 with a bolt head and a nut pocket inside the surface; it also covers 35 of the 50 mm | Make it a zero-opening check over `marking_length`; derive literal invariant boxes from parameters | high | both |
| F-11 | S3 | PRN-1, PRN-6 | r63 rear stock fits the bed only turned, with 2.1 mm to spare and 1.7 cm² on the plate | Print as Option B halves, or accept supports and a raft; add a bed margin to PRN-1 | high | r63 |
| F-12 | S3 | PRN-6, PRN-7 | Option B halves: 119 to 136 cm² of inside overhang in the main half; tube bores print with round tops | Ream the tube bores (see F-06); teardrop or chamfer the rest; test-print the main half in PLA | medium | Option B |
| F-13 | S3 | ERG-7, IBU-8 | Mag tab bends about 1 % strain across the layers in either print orientation | Longer, thinner tab; test print before PAHT-CF | medium | both |
| F-14 | S3 | PRN-2 | Features below two 0.6 mm lines: tab 1.6, slit 0.8, nub Ø1.8, seal land 1.0, text strokes about 1 | Round to nozzle multiples; confirm on the test print | medium | both |
| F-15 | S3 | FIT-1 to FIT-9 | Re-fit window is narrow: both the 90 % and the 110 % athlete fail; README ranges are wrong | State real ranges; make the three blocking checks scale | high | both |
| F-16 | S3 | HW-1, HW-3, HW-4 | Option B cross bolts are not in `hardware.py`, so not exported, not counted and not recess-checked; PARTS is wrong for head | Model them as hardware; update PARTS | high | Option B head |
| F-17 | S3 | JNT-8 | Thin webs at head: 1.8 to 4.3 mm in four load-bearing places | Listed per place | medium | Option B head, unstable |
| F-18 | S3 | HW-4 | Rear bedding bolt sits 82 to 88 mm up a Ø12 hole through the block: a standard short 4 mm key does not reach | Name a long-series key in PARTS, or state the reach in HW-4 | medium | both |
| F-19 | S3 | JNT-6, HW-1, JNT-2 | Bond is under-specified: 10 ml of epoxy for about 330 cm², no surface preparation, no cold check, tube rows contradict | Specify adhesive, preparation and quantity; one bonded coupon test | medium | Option B |
| F-20 | S4 | consistency | README §21, HANDOFF and PARTS do not describe head; several stale lines elsewhere | One documentation pass after the rebuild | high | both |
| F-21 | S4 | PRN-8 | View goldens are out of date (13 differ); `make_param_table.py` has no check mode | Refresh after the rebuild | high | both |

Counts: S1 1, S2 9, S3 9, S4 2. Total 21.

Status after the ob7 rebuild: F-01 to F-10 approved and built (section 7). F-11 to F-21 rechecked in section 10: 4 partly fixed, 7 still open.

## 3. Detailed findings

### F-01 (S1) The stock is held to the action only by the fit of two plain pillars

- **Constraint:** ACT-3, ACT-4, ACT-15, HW-1. New, proposed **ACT-16**: "The stock is held to the barrelled action by a positive mechanical path, or by a structural bond that is specified, keyed and listed in PARTS.md. A plain pillar in a plain bore is not retention."
- **Applies to:** r63 and Option B (the cradle is identical in both exports).
- **Evidence:** `params.py`: `act_pillar_d` 10, `act_head_d` 10 (measured head 9.97 on the hardware mesh), `chk_pillar_head = act_pillar_d - act_head_d` = 0, `act_pillar_bore_d = act_pillar_d + 2 * fit_press` = 10.2, `act_cbore_d` 11. [r63 mesh] and [ob3 mesh]: the pillar bore runs at one diameter from the bed to the head seat at Y -32.1; INV `front-bolt-bore` and `rear-bolt-bore` prove a Ø9.9 cylinder is clear from the underside to the bed. So the bolt head clamps only the pillar against the receiver, and head plus pillar can pass straight through the printed stock. The comment on `act_pillar_bore_d` says "press fit and bedded in epoxy"; PARTS.md lists no adhesive for r63 (epoxy appears only as item 15, Option B); ACT-15 says no bedding compound. With no bond, the only things keeping the 2.7 kg (placeholder) barrelled action in the stock are friction of a nominally 0.1 mm loose tube and the cross key, which does not resist lift.
- **Why S1:** carried on the back, in a fall, or lifted by the barrel, the action can come out of the stock. If Darren already intends an epoxy bond, this drops to S3 (BOM and wording), but the bond is then the single load path and has to be designed, not implied.
- **Proposed fix:** two steps.
  1. Minimum, no geometry change: specify a structural epoxy bond for both 17 mm pillars. Abrade the tube and cut two shallow grooves in it (hand file) so the bond is keyed, not only adhesive. List the adhesive in PARTS.md for r63 as well. Record the exception in ACT-15 ("pillars are bonded; no other bedding compound"). Estimate: bond area π x 10 x 17 = 534 mm² per pillar; at 5 MPa lap shear (conservative for epoxy on nylon) that is 2.7 kN per pillar, against 5 x 27 N = 135 N shock load, safety factor about 20 per pillar if the bond is sound.
  2. For Darren to decide (changes ACT-3): a positive capture, for example an ISO 7089 M6 washer (Ø12) under each head on a Ø12.5 counterbore with the pillar cut to 15 mm, so the washer overlaps printed material (ring 31 mm², about 0.9 kN at 30 MPa). Thread engagement becomes 25 - 1.6 - 15 = 8.4 mm. At the front bolt a Ø12 washer reaches 1 mm further into the magazine path than the head does today (already an open item at 0.75 mm), so the front washer would need a flat, or the front pillar stays bond only.
- **Side effects:** step 1 none on geometry. Step 2 changes `act_pillar_len`, `act_cbore`, `act_cbore_d`, INV `*-bolt-*` values and PARTS items 1 and 10; cradle and main body rebuild; the front counterbore breaks about 0.75 mm further into the mag well wall (check `chk_flare_bolts`, `chk_rel_bolt`).
- **Fit for purpose:** step 1 keeps every Hard constraint and the Decided list. Step 2 touches a fixed interface value and needs Darren's approval first.
- **Confidence:** medium. Geometry is certain; the intended bond is unknown.

### F-02 (S2) Option B front tubes break into spare-mag slot 1

- **Constraint:** ERG-7, JNT-6, PRN-8 (INV `mag-slot-length-1` fails).
- **Applies to:** Option B. Measured on ob3; tube and slot parameters are the same at `490ae9a`.
- **Evidence:** [ob3 mesh] face-side tube bore (Z +15) opens into the deep rear corner of slot 1 over X 237.07 to 240.00, Y -29.37 to -20.89, Z 7.75 to 9.86. Mag-side bore (Z -15) opens over X 239.14 to 240.00, Y -27.92 to -21.78, Z -10.18 to -7.75. INV `mag-slot-length-1`: "only 50% solid in X 239.0..276.3 Y -26.0..-23.5 Z -13.3..-7.0". Cause: tubes end at X 240 (`ob_ft_x1`), the slot starts at X 242 at the mouth but leans 7° toward the butt, so its deep rear corner is at X 237.0. `chk_ob_ft_mags = mag_holder_start + mag_holder_wall - ob_ft_x1 - 3 mm` adds the wall instead of subtracting the lean, so it reads positive.
- **Proposed fix:** either (a) `mag_holder_start` 242 to 252 mm, which keeps the 25 mm tube engagement ([head eval]: `chk_ob_ft_mags` 17.0, `chk_ob_fsock_mags` 9.5, `chk_slots_handstop` 21.0, all other rows unchanged); or (b) `ob_ft_len` 90 to 84 mm, which leaves 19 mm of tube in the forestock and makes F-06 worse. In both cases rewrite `chk_ob_ft_mags` to use the deep rear corner of slot 1 (mouth position minus slot depth x tan 7°) with a 2 mm wall.
- **Side effects:** (a) moves the row 10 mm toward the hand stop; INV `mag-slot-*`, `mag-pad-*` and `mag-slot-length-*` use the literal X 242 and must follow; forestock halves rebuild; the nose cross bolt recess comes within about 0.25 mm of the pad blend (check on the export). (b) changes PARTS item 11 to 84 mm.
- **Fit for purpose:** (a) changes the ERG-7 wording "row from X 242", so it needs Darren's approval; it reverts nothing on the Decided list. (b) keeps all constraints as written.
- **Confidence:** high.

### F-03 (S2) Four check rows are negative at Option B head

- **Constraint:** PRN-8.
- **Applies to:** Option B at `490ae9a`, unstable. Not visible in ob3 (`chk_* below zero: none` there).
- **Evidence:** [head eval]
  - `chk_rjg_tail_tip` -15.08. Stale: the row assumes the rear tail is on the rear stock and the grip bolt passes through it. At head the key is on the main body and the grip bolt is not in the joint.
  - `chk_ob_fsock_mags` -0.50. Socket end X 241.5, slot row X 242, 1 mm wanted. No physical clash (7.9 mm vertical gap).
  - `chk_sling_nut` -0.20. With `handstop_height` 25 and `sling_bolt_len` 16 the web between the grommet channel and the captive nut is 1.8 mm, 2 wanted.
  - `chk_ob_rt_socket` -0.083. The rear seal groove touches the rear tube bores.
- **Proposed fix:** (1) override `chk_rjg_tail_tip` in `OPTION_B_PARAMS` with the check that now matters (material round the rear key cross bolt at `ob_rk_x`), or drop the row under Option B. (2) solved by F-02 (a); otherwise lower the margin in the row to 0.5 mm with the reason in the comment. (3) in `sling_nut_y` let the bolt end 0.8 mm past the nut instead of 1 mm (web 2.0, `chk_sling_top` 2.8). (4) `ob_rt_z` 15 to 16 mm ([head eval]: `chk_ob_rt_socket` 1.65, `chk_ob_rt_nose` 2.4, `chk_ob_rt_flare` 0.23, `chk_ob_rt_cradle` 0.4, all other rows unchanged).
- **Side effects:** (4) moves the rear tube bores 1 mm outward in main body and rear stock halves; INV values for the rear tubes, if any are added, follow. (3) none outside the hand stop.
- **Fit for purpose:** keeps every Hard constraint and the Decided list (hand stop 25 mm and M5 x 16 stay).
- **Confidence:** high on the arithmetic; the geometry is not built.

### F-04 (S2) The thinner rear key moves the wrist, guard and standing block by 2 mm

- **Constraint:** ERG-2 (block), IBU-4 (INV `guard-closed`), ACT-7 (trigger pocket floor).
- **Applies to:** Option B at `490ae9a`, unstable.
- **Evidence:** [head code] `OPTION_B_PARAMS` sets `rear_tongue_height` 12 (was 16) and pins `rjg_nut_y0` and `rjg_pillar_top`, but not `wrist_under_y = rear_tongue_y - rear_tongue_height / 2 - min_wall - 1 mm`. [head eval] `wrist_under_y` -55 to -53, so `grip_top_y` and `finger_hole_y1` -53, `finger_hole_y0` -79 to -77, `guard_bottom` 88 to 86, `block_height` 124 to 122, `chk_trig_floor` 4.5 to 2.5, `chk_plug_floor` 4.0 to 2.0, `plug_x0` -61 to -81. INV `guard-closed` checks a literal box Y -87 to -80; the bar would sit at Y -86 to -77, about 86 % fill against the 95 % default, so the invariant would fail although the guard is closed.
- **Proposed fix:** add `wrist_under_y` to `OPTION_B_PARAMS` as `rear_tongue_y - 8 mm - min_wall - 1 mm` (the same device already used for `rjg_pillar_top`). [head eval] restores `block_height` 124, `guard_bottom` 88, `chk_trig_floor` 4.5, `chk_ob_xb_wrist_under` 3.25.
- **Side effects:** none beyond restoring r63 values; main body and lower unit rebuild anyway.
- **Fit for purpose:** keeps the fitted block and guard as decided; reverts nothing.
- **Confidence:** high.

### F-05 (S2) Hand stop, lower unit and cradle have no defined joint in Option B

- **Constraint:** JNT-5 ("joined to their segment for printing, no fasteners") against JNT-6 (segments split into halves, printed cut-face down); PRN-6.
- **Applies to:** Option B, ob3 and head.
- **Evidence:** [head code] `option_b.py` splits only rear stock, main body and forestock. `FUSE_BLOCK`, `FUSE_ACTION`, `FUSE_HANDSTOP` are False. [ob3 mesh] `hand_stop.stl`, `action_cradle.stl` are identical to r63 and `lower_unit.stl` differs by 5.8 mm³; all are whole bodies. A whole hand stop cannot be printed in one piece with a forestock half lying on its cut face, so as modelled it would be a separate print bonded on. It carries the whole prone sling load. The whole lower unit is held by the grip bolt at X -79 and a 5 mm plug. Printed whole, these parts also put outside faces on the plate or on supports, which is what PRN-6 is meant to avoid. No document says how they join.
- **Proposed fix:** in `option_b.py`, split lower unit, cradle and hand stop on the same centre plane and export each half joined to its segment half (the as-built rigid joints already exist in `assembly.py`). Bed fit [my rotation search]: main half plus lower-unit half fits turned with 14.2 mm margin (8.4 mm with the 100 mm grip); forestock half plus hand-stop half is small.
- **Side effects:** the sling bolt hole and captive nut pocket are cut along the bolt axis; the nut then bears on both halves equally, which is acceptable. The cradle halves meet at the centre plane under the receiver bed: the bed radius is then formed by two prints, so check the bed fit on a PLA pair (ACT-1). Export list and `compare_exports.py` expectations change.
- **Fit for purpose:** this is what JNT-5 and JNT-6 together already require; reverts nothing.
- **Confidence:** high that the gap exists; medium on the best way to close it.

### F-06 (S2) Slide-fit tubes do not stiffen the joints, and the rear engagement is 14 mm

- **Constraint:** JNT-2 (rigid), JNT-6, JNT-7.
- **Applies to:** Option B, ob3 and head (tube parameters unchanged).
- **Evidence:** [head code] `ob_ft_fit = 2 * fit_slide` = 0.5 mm on diameter in forestock and rear stock. Front tubes 12 x 1.5, 25 mm in the forestock; rear tubes 8 x 1, 14 mm in the rear stock. Free tilt before a tube touches both ends of its bore: 0.5 / 25 = 0.02 rad, about 3 mm at the hand stop; 0.5 / 14 = 0.036 rad at the rear. So in service the key and the joint faces carry everything and the tubes act only after the joint has opened. The keys were reduced from 45 x 30 x 16 and 45 x 32 x 16 to 25 x 30 x 12 and 25 x 32 x 12 on the premise that the tubes carry bending.
  Estimates, at the project's 30 MPa allowable (`reference/r48-checks.md`), key in root bending, trapezoid section: r63 front tail 21.6 N·m, Option B front key 14.6 N·m; r63 rear tail 24.2 N·m, Option B rear key 16.1 N·m. Tubes, if they did engage: 12 x 1.5 yields at 27.8 N·m each (240 MPa, 6061-T6) but is limited by bore bearing to about 37 N·m each over 25 mm; 8 x 1 is limited by bearing over 14 mm to about 7.8 N·m each, 15.7 N·m the pair, which is about 59 N at the butt plate. The rear engagement cannot grow: `chk_ob_rt_flare` stops the tube at about X -126.
- **Proposed fix:** print the tube bores in forestock and rear stock undersize and ream them to size with standard hand reamers (12 H7, 8 H7), giving a close sliding fit of about 0.05 mm instead of 0.5. Set `ob_ft_fit` to a ream allowance (negative) and add the reamers to the PARTS notes. Keep one tube of each pair close and give the other 0.2 mm so two parallel pins do not bind. State in JNT-6 that the rear tubes are alignment pins and the rear key carries the load.
- **Side effects:** reaming also removes the round-top bore problem in F-12. Assembly becomes more sensitive to bore position, so the first PLA pair should prove the two-pin fit. No part outline changes.
- **Fit for purpose:** joints stay serviceable (tubes still slide), tubes stay bonded in the main body only, Option B and the flipped keys stay as decided.
- **Confidence:** medium. The play is certain; the capacities are estimates.

### F-07 (S2) The joints have never been checked against a load, and one of the project's own cases exceeds them

- **Constraint:** JNT-7. New, proposed **JNT-10**: "Each joint carries, with a stated safety factor on a stated allowable: prone sling X N at the hand stop, harness 221 N (4.5 kg x 5) at the front boss, and 250 N at the hook tip (5x shock)."
- **Applies to:** both.
- **Evidence:** `reference/r48-checks.md` checks hooks, butt frame and harness lips at 30 MPa allowable with 50 N at the hook tip, 250 N as the 5x shock case, and 221 N on the harness. It has no joint calculation. Estimates with those loads:
  - 250 N at the hook tip (X -455) about the rear joint (X -108): 87 N·m. r63 rear tail at 30 MPa: 24.2 N·m. At the dry XY tensile strength of 92 MPa (Bambu TDS) the tail alone gives 74 N·m; adding the couple between the joint face and the M6 pin (pin bearing about 2.9 kN, lever arm about 20 mm) my range for ultimate is 50 to 110 N·m. Option B rear key: 16.1 N·m allowable, 49 N·m tail-only ultimate. So there is no margin in the shock case for either design.
  - Harness 221 N at the boss (X 400) about the front joint (X 215), shared with the rear clamp: about 22 N·m sideways at the front joint, 10 to 12 N·m at the rear. Lateral allowable: r63 28.6 and 34 N·m, Option B 26.8 and 31.7 N·m. Passes at a factor of about 1.2 to 3 on the allowable.
  - Sling, my assumption of 150 N at 45° with the forestock unsupported: 16.6 N·m at the front joint. r63 21.6 N·m passes; Option B key alone 14.6 N·m does not.
  - Preload: one DIN 2093 A12.5 spring, about 670 N flat load; the M6 stack loses about 0.06 mm of 0.3 mm travel at -30 °C, which is fine.
- **Proposed fix:** no geometry change yet. Write the load cases into JNT-7 (or JNT-10), add both joints to the strength note, and proof-load one printed joint pair (PETG is enough for a first reading) with the 250 N hook case before committing PAHT-CF. If the test fails, the fix is section (key height) or close-fitting tubes (F-06), decided then.
- **Side effects:** none now.
- **Fit for purpose:** keeps everything as decided.
- **Confidence:** medium that the check is missing and matters; low on the absolute numbers (simple beam model, dry data, no cold data).

### F-08 (S2) The built bungee diameter is 9 mm, the measured cord is 8 mm

- **Constraint:** ERG-10; PRN-8 (the build reports nothing).
- **Applies to:** both (r62, r63 and ob3 exports).
- **Evidence:** `params.py` line 530: `bungee_d` "8 mm", "[demo] measured (#17)". `exports/r63/params.json` and `exports/ob3/params.json`: `bungee_d` expression "9 mm". [r63 mesh] and [ob3 mesh], ray cast at X -270, Y -36 and Y -46: groove floor 13.50 mm below the back face; bar 6.0; cord space 7.5 mm. For the real 8 mm cord the squeeze is 0.5 mm, not `bcp_squeeze` 1.5. `chk_bcp_groove_wall` exports as 1.5 and would be 2.5. Likely cause: `builder.py` line 703 does not overwrite a live parameter whose Fusion comment starts with `[manual]` unless the row in `params.py` is `[manual]` too, so an old hand value survives every build. The exported JSON does not carry comments, so the cause is not proven.
- **Proposed fix:** mark the row `[manual]` in `params.py` with the measured 8 mm so the writer owns it again (no hand edit of the Fusion file). Add `bungee_d: 8` to the parameter invariant. Add a build report line "parameter differs from params.py: none" that lists every row whose live expression differs from the source after writing, and add it to PRN-8.
- **Side effects:** grooves 1 mm shallower; rear stock rebuilds (the clamp bar does not depend on it). ERG-10's 9.5 mm holes are their own literal row and stay.
- **Fit for purpose:** restores the decided r62 clamp design.
- **Confidence:** high on the mismatch, medium on the cause.

### F-09 (S2) What the 100 mm grip needs

- **Constraint:** IBU-1a, FIT-7, FIT-9, HW-2, PRN-1, STY-4.
- **Applies to:** both. Evaluated on r63 parameters; recheck at Option B head after F-04.
- **Evidence and change set:**
  1. `grip_length = m_J` and `prone_hand_length = m_J` share one fitted value. Setting `m_J` to 100 breaks FIT-9: `chk_rise_split` -7. Give `grip_length` its own row, `100 mm`, `[manual]`, decided 2026-12-08. FIT-7's wording "`grip_length` = J" must change with it.
  2. `chk_depth_grip = ibu_depth_max + grip_top_y - grip_length` becomes -15 (r63). Remove it or turn it into a report-only row that is not named `chk_` (grip bottom Y -155 on r63, -153 at head until F-04 is fixed).
  3. INV `ibu-depth-140` box is X -110 to 480, Y below -140, note "block, guard and grip count". The grip spans about X -110.5 to -49 and will reach Y -155. Start the box at the grip front (`grip_front_x`, about X -49) and correct the note. The guard, block, forestock and hand stop stay inside the check.
  4. Derived `rjg_x` moves from -79.22 to -81.35 and `chk_rjg_pillar_back` goes to -0.46. Pinning `rjg_x` at -80.5 mm gives `chk_rjg_pillar_back` 0.39, `chk_rjg_grip_back` 2.19, `chk_rjg_grip_front` 0.49, `chk_rjg_tip` 0.16, `chk_rjg_nut` 0.49.
  5. Grip bolt and pillar (HW-1, HW-2): either keep ISO 4762 M6 x 100 with the 73 mm pillar (no BOM change; the head recess in the grip base becomes 34.4 mm deep, still reachable with a 5 mm key) or go to M6 x 120 with a 93 mm pillar (recess 14.4 mm as today). I recommend M6 x 120 and 93 mm for r63, where this bolt clamps the rear joint through the pillar. For Option B the bolt no longer holds a joint (F-05), so M6 x 100 and 73 mm can stay.
  6. Bed fit: r63 main body with lower unit and cradle becomes 325.5 x 154 mm in plan: 7.2 mm margin unturned, 14.7 mm turned. Option B main half with the lower-unit half: 8.4 mm margin, turned.
  7. Grip base Y -155 against the butt: hook root Y -158, toe Y -135. The grip base then sits 3 mm above the hook root line (STY-4); there is no physical link and none is needed.
  8. Text: the `params.py` comment "IBU 140 mm caps it", README, HANDOFF, PARTS items 2 and 10.
- **Side effects:** main body, lower unit and hardware rebuild; `m_J` keeps its pass range of 75.5 to 85 for the forend rise only.
- **Fit for purpose:** implements a decided change; trigger reach (ERG-4) does not move because the grip front is fixed.
- **Confidence:** high on the arithmetic, medium on bed margins (my rotation search, not the slicer).

### F-10 (S2) The marking-surface invariant passes with a bolt head in the surface

- **Constraint:** IBU-7, IBU-11, PRN-8. New, proposed **PRN-9**: "Invariant regions that follow a parameter are computed from `params.json`, not typed as literals."
- **Applies to:** both (tooling). The breach itself is C-2, see section 4.
- **Evidence:** [ob3 mesh] openings on both sides at X 155.25 to 164.75, Y -50.75 to -41.25 (Ø9.5 head recess on the face side, hex nut pocket on the mag side) and at X 140.25 to 149.75, Y -44.75 to -35.25. INV `ibu-marking-*` still passed on ob3 (fill 97.95 % and 98.25 %) because it is a "filled" box with the default 95 % threshold. The box is X 150 to 185 while `marking_length` is 50 (X 150 to 200), and Y -45 to -5 while the flat face on r63 runs Y -53.5 to -7.0. `chk_mark_joint` is 0. Other literal boxes that will give wrong answers after a re-fit or a decided change: `mag-slot-*` (X 242), `guard-closed` (Y -87 to -80), `ibu-depth-140` (X -110).
- **Proposed fix:** in `invariants.yaml` set `min_fill` to 100 % (within mesh tolerance, for example 99.9) for `ibu-marking-*`, extend the box to `marking_length`, and add a keep-out for any hardware body within the surface. Let `invariants.py` take box limits from `params.json` names for the four checks above.
- **Side effects:** on ob3 the stricter check fails, which is correct. On r63 it passes (100 % solid X 150 to 215).
- **Fit for purpose:** tooling only.
- **Confidence:** high.

### F-11 (S3) r63 rear stock is at the edge of the bed

- **Constraint:** PRN-1, PRN-6.
- **Applies to:** r63 (and ob3, whose rear stock outline is the same). Option B head: predicted margin 16.4 mm because the tail moved to the main body; not verified on an export.
- **Evidence:** [r63 mesh] rear stock 392.1 x 196.7 mm in plan; it fits 340 x 320 only turned (31.8° or 58°) with 2.1 mm margin. INV `fits-h2s` passes with its margin of 2. On its side it touches the plate on 1.7 cm², with about 132 cm² of flat side face on supports. Forestock with hand stop: 7 to 12 cm² on the plate, 80 to 98 cm² of flat ceiling. Main body with lower unit and cradle: 123 to 137 cm² on the plate, 214 to 228 cm² of overhang.
- **Proposed fix:** none in geometry for r63. Either print the rear stock as Option B halves, or accept full supports and a raft. Add a minimum margin to PRN-1 (for example 5 mm) so the invariant reflects brim and purge-line room.
- **Side effects:** a 5 mm margin makes r63 rear stock fail `fits-h2s`, which is the honest result.
- **Fit for purpose:** no change to decided items.
- **Confidence:** high on the measurements; the usable H2S area at the plate edge was not verified.

### F-12 (S3) Option B halves still need supports inside, and tube bores print with round tops

- **Constraint:** PRN-6 (goal), PRN-7.
- **Applies to:** Option B, measured on ob3.
- **Evidence:** [ob3 mesh], cut face down, faces steeper than 45° from vertical: rear half 3 to 10 cm² (200 cm² on the plate), forestock half 29 to 42 cm² (barrel channel quarter round, slots, T-slot), main half 119 to 136 cm² (cradle pocket with a 4 mm wall, mag well roof spanning 60 mm, trigger pocket). None of it is an outside face, so PRN-6 holds, but the main half is not a support-free print. The horizontal tube bores (Ø12.2, 12.5, 8.2, 8.5) are plain circles with no teardrop.
- **Proposed fix:** ream the tube bores (F-06), which makes the roof shape irrelevant. Print one main half in PLA first and look at the pocket roofs before deciding on chamfers. No parameter change proposed now.
- **Side effects:** none.
- **Fit for purpose:** keeps all fixed interfaces untouched.
- **Confidence:** medium (a normal-angle count, not a slicer run).

### F-13 (S3) Mag retention tab bends across the layers at about 1 % strain

- **Constraint:** ERG-7, IBU-8.
- **Applies to:** both.
- **Evidence:** `mtab_t` 1.6, `mtab_len` 14, nub 0.8 proud. Estimate, cantilever: strain = 3 t d / (2 L²) = 0.98 %. The tab runs along Z, which is the layer normal in both print orientations (on the side, or half on its cut face). PAHT-CF across layers: 47 MPa dry (TDS); my recollection of the Z elongation at break is about 1.2 %, not checked. Stress about 25 MPa at an assumed 2.5 GPa Z modulus: static factor under 2, cycled at every mag change, in the cold. ERG-7 already lists nub depth as a test-print item.
- **Proposed fix:** after the test print, if tabs crack: `mtab_len` 14 to 20 and `mtab_t` 1.6 to 1.2 (two lines) gives 0.36 % strain for the same nub. Check the slot depth of 42 leaves room.
- **Side effects:** forestock rebuild; retention force falls to about a seventh (it goes with thickness cubed over length cubed), so the nub may need to grow.
- **Fit for purpose:** keeps the printed tab and nub as decided.
- **Confidence:** medium.

### F-14 (S3) Features under two 0.6 mm lines

- **Constraint:** PRN-2.
- **Applies to:** both.
- **Evidence:** `params.py`: `mtab_t` 1.6 (not a multiple of 0.6), `mtab_slit` 0.8, nub Ø1.8, `seal_off` 1 mm land beside the seal groove, `mark_text_h` 6 with strokes of about 1 mm and a comment "for a 0.4 nozzle".
- **Proposed fix:** `mtab_t` 1.2 or 1.8, `mtab_slit` 1.2, `seal_off` 1.2, and check the debossed text on the PLA print with the 0.6 nozzle before the final print.
- **Side effects:** small; `chk_rj_seal_side` (1.1) loses 0.2.
- **Fit for purpose:** no decided item changes.
- **Confidence:** medium.

### F-15 (S3) The re-fit window is narrow

- **Constraint:** FIT-1 to FIT-9.
- **Applies to:** both. Numbers in section 5.
- **Evidence:** offline evaluation. One value at a time, r63: LOP 338 to 417, cheek P 20 to 53, hand stop 337 to 363, harness 387 to 422.5, M 37 to 56, J 75.5 to 85, G 60 to 140, thumb room 10 to 28.5. At head: harness 387 to 402.5 (Darren's 400 is 2.5 mm from the nose cross bolt limit `chk_ob_xb_nose`), M 37 to 48, J 77.5 to 87. All fitted values at 90 % or 110 % fail on both designs. README §10 still states hand stop 307 to 365 and harness 237 to 429.
- **Proposed fix:** put the real ranges in README §10. If re-fit for other athletes matters, the rows that block first are `chk_rise_split`, `chk_handstop_max` and `chk_ob_xb_nose`: let the nose cross bolt follow the harness boss and let the forestock length follow the hand stop. No change is needed for Darren's own values.
- **Side effects:** none for the current fit.
- **Fit for purpose:** nothing decided changes.
- **Confidence:** high.

### F-16 (S3) Option B hardware at head is not modelled, exported or listed correctly

- **Constraint:** HW-1, HW-3, HW-4.
- **Applies to:** Option B at `490ae9a`.
- **Evidence:** [head code] `option_b.py` `XBOLTS`: 8 cross bolts and 8 nuts (main 2 x M5 x 45; forestock 2 x M5 x 45; rear stock 3 x M5 x 20; rear key 1 x M5 x 40). They are cut as holes but not created in `hardware.py`, so `hardware_bought` in ob3 has no cross bolts and INV `hardware-recessed` does not look at them. PARTS.md says 7 cross bolts, still lists the sling bolt as M5 x 20 (now M5 x 16: total 2 x M5 x 20 and 1 x M5 x 16 for sling and clamp), describes items 2, 3, 4 and 7 in their r63 joint roles, and gives the sling inset as 17 (model 20.5). `build_ob3.log` notes "fore_xbolt_2: removed 1506 mm3 of 1581 (crosses a cavity or face)", which nothing follows up.
- **Proposed fix:** create the cross bolts and nuts as hardware bodies from `XBOLTS`, so export, count and the recess invariant cover them; update PARTS.md from the same list; turn the "crosses a cavity" note into a failing report line.
- **Side effects:** `hardware_bought` count changes; `compare_exports.py` expectations change.
- **Fit for purpose:** no geometry change.
- **Confidence:** high.

### F-17 (S3) Thin load-bearing webs at Option B head

- **Constraint:** JNT-8 (`min_wall` 6, Soft).
- **Applies to:** Option B head, unstable. The last item measured on ob3.
- **Evidence:** [head eval] `chk_ob_fk_fjv` 0.95: the M5 cross bolt and the M6 joint bolt holes are 2.95 mm apart inside the 12 mm high front key. Rear key cross bolt head seats on a 4.3 mm socket wall. Sling nut web 1.8 mm (F-03). `chk_ob_xb_wrist_under` 1.25 and `chk_ob_xb_mark` 1.25. [ob3 mesh] rear tube bores leave a 1.9 mm web to the cradle pocket floor over X -105 to -54.
- **Proposed fix:** `ob_fk_x` forward by 2 to 3 mm if `chk_ob_fk_tip` (0.75) is first relaxed by lengthening the key 3 mm; rear tubes: see F-06 (alignment only) and F-03 (4). Recheck all on the next export.
- **Side effects:** key length change moves `chk_ob_fsock_mags` further negative unless F-02 (a) is taken.
- **Fit for purpose:** keys stay 25 x 12 class as decided, only by a few mm.
- **Confidence:** medium.

### F-18 (S3) Rear bedding bolt needs a long key

- **Constraint:** HW-4.
- **Applies to:** both.
- **Evidence:** [r63 mesh] the rear bedding bolt head seat is at Y -32.1 and the key path runs up through the standing block in a Ø12 hole, about 82 to 88 mm deep from the block underside. A standard short-series 4 mm hex key has a 70 mm long arm. A long-series key (about 140 mm) or a 4 mm bit on an extension reaches.
- **Proposed fix:** name the tool in PARTS.md and state a reach in HW-4. No geometry change.
- **Side effects:** none.
- **Fit for purpose:** keeps the block as fitted.
- **Confidence:** medium (depth read from the mesh; block variant height may differ).

### F-19 (S3) The Option B bond is under-specified

- **Constraint:** JNT-6, JNT-2, HW-1.
- **Applies to:** Option B.
- **Evidence:** PARTS item 15: "about 10 ml" for the cut faces of three half pairs and four tube bores. Cut-face area on ob3 is about 330 cm² (rear 200, forestock 79, main 51); at a 0.15 mm bond line that is 5 ml before the bores, squeeze-out and mixing loss, so 25 to 30 ml is a safer figure (estimate). PARTS items 11 and 12 say the tubes are bonded into main body and forestock or rear stock; HANDOFF, README and JNT-6 say main body only. PARTS names 6061-T6; common hardware-store tube is 6060 or 6063 at about 0.6 of that yield. Nothing covers surface preparation of PAHT-CF (polyamide bonds poorly unprepared) or the bond at -30 °C.
- **Proposed fix:** PARTS: one named adhesive, quantity 30 ml, abrade and degrease, cure before annealing or after (state which), tube alloy "6061-T6 or 6082-T6". Correct items 11 and 12 to "bonded in the main body only". Make one bonded lap coupon from the same filament and break it cold.
- **Side effects:** none on geometry.
- **Fit for purpose:** keeps Option B as decided.
- **Confidence:** medium.

### F-20 (S4) Documents behind the model

- **Constraint:** consistency (brief check 8).
- **Applies to:** both.
- **Evidence:** README, HANDOFF and PARTS are byte-identical between `c2cf90f` and `490ae9a` (the three head commits changed six code files only), so README §21, HANDOFF and PARTS do not describe the flipped joints, the 25 mm hand stop or the moved cross bolts. HANDOFF "Still open" lists `safety_side` as assumed (confirmed 2026-11-29, C-9). `USER_FITTED` in `params.py` is the old set (C-6). `STOCK_REVISION` defaults to "r49"; the exports carry R63 only because the environment set it, and ob3 is also serialled R63. README §10 ranges (F-15). `params.py` comments "IBU 140 mm caps it" and "press fit and bedded in epoxy". `brief.md` (C-15).
- **Proposed fix:** one documentation pass after the batched rebuild, generated from the model where possible.
- **Side effects:** none.
- **Fit for purpose:** yes.
- **Confidence:** high.

### F-21 (S4) Test baselines

- **Constraint:** PRN-8.
- **Applies to:** both.
- **Evidence:** `pytest`: 115 passed, 1 warning: 13 rendered views differ from `views-golden`. `make_param_table.py` has no `--check` mode (it takes the flag as a file name and stops), so the parameter table cannot be verified without rewriting it.
- **Proposed fix:** refresh the goldens with the rebuild; add a check mode.
- **Side effects:** none.
- **Fit for purpose:** yes.
- **Confidence:** high.

## 4. Source conflicts C-1 to C-17

| ID | Result | Note |
|---|---|---|
| C-1 | Confirmed | `chk_depth_grip`, INV `ibu-depth-140` and the comment all still cap the grip. Change set in F-09. Today: grip bottom Y -135.0, block 124, hand stop -82.0, body -62.0 [r63 and ob3 mesh]. |
| C-2 | Confirmed on ob3; fixed in code at `490ae9a`, not yet verified on an export | ob3 has a head recess and a nut pocket in each marking face (positions in F-10). On that export this is an S1 breach of IBU-7. At head the bolt is at X 207, Y -46, recess from X 202.25, outside `marking_length` (150 to 200); `chk_ob_xb_mark` 1.25. The invariant did not catch it (F-10). |
| C-3 | Newer wins, confirmed | No cross-dowels in the model. |
| C-4 | Newer wins, confirmed | No TPU body in either export. |
| C-5 | Newer wins, confirmed | Fork butt, 25 body, 40 plate in the meshes. |
| C-6 | Confirmed | `USER_FITTED` is stale (F-20). |
| C-7 | Newer wins | Measured values are in `params.py`. Still open only as in section 9 of the constraints. |
| C-8 | Newer wins | See F-09. |
| C-9 | Confirmed | HANDOFF line is stale. |
| C-10 | Confirmed, needs Darren | Name text ends 10 mm short of the IBU surface (`mark_x1` 140) while the check allows 5. Comb check uses 80; the level comb measures about 142.6 mm, so either threshold passes. |
| C-11 | Confirmed | Real ranges in F-15 and section 5. |
| C-12 | Partly dismissed | Default is still "r49", but r63 and ob3 both carry "R63" from the environment. ob3 should not share r63's serial. |
| C-13 | Confirmed as a risk | The loader maps `measurements[letter]` straight to `m_<letter>`; the only guard is schema major 1. A v2 file with the same major would load C, B, D, G, H, J as different quantities without error. Fix: map by named key and reject unknown letters. Form v2 itself is not in the repo. |
| C-14 | Confirmed | Larsen and Anschütz use the same Biatar placeholder sizes; PARTS still says Biatar. |
| C-15 | Confirmed | `brief.md` is stale. |
| C-16 | Dismissed | Assembled meshes with hardware: lowest hardware point is the grip bolt head at Y -129.1, inside the grip. Nothing below Y -140 ahead of X -110. |
| C-17 | Newer wins | No ballast or block move in the model. Mass and balance not re-run (section 8). |

## 5. Re-fit robustness

Method: `chk_*` expressions only, evaluated offline. "r63" is `params.py` at `a4eed5d` with Option B off. "head" is `490ae9a` with Option B on; it also carries the four negatives of F-03 at 100 %.

| Case | r63: negative checks | head: additional negative checks |
|---|---|---|
| 100 % (Darren) | none | F-03 four only |
| All fitted lengths x 0.9 | `chk_rise_split` -14.00, `chk_fork_post` -6.94, `chk_rjg_head` -3.06 | `chk_rjg_head` -5.06 instead of -3.06 |
| All fitted lengths x 1.1 | `chk_handstop_max` -20.00, `chk_harness_front_hi` -17.50, `chk_depth_grip` -3.00, `chk_round_comb` -0.40 | `chk_ob_xb_nose` -37.25; `chk_depth_grip` -1.00 |

Single-value pass ranges (others at Darren's values):

| Fitted value | Darren | r63 passes | head passes | First check to fail |
|---|---|---|---|---|
| LOP `m_AA` | 355 | 338 to 417 | same | `chk_fork_post` low, `chk_rear_plate` high |
| Cheek `m_P` | 47 | 20 to 53 | same | `chk_fork_bungee_under` |
| Hand stop `m_AG` | 350 | 337 to 363 | same | `chk_rise_split` low, `chk_harness_front_lo` high |
| Harness `m_AH` | 400 | 387 to 422.5 | 387 to 402.5 | `chk_ob_xb_nose` at head |
| Grip `m_M` | 40 | 37 to 56 | 37 to 48 | `chk_ob_xb_wrist_grip` at head |
| Hand breadth `m_J` | 80 | 75.5 to 85 | 77.5 to 87 | `chk_rjg_head` low |
| Palm `m_G` | 100 | 60 to 140 | same | none in range |
| Thumb room | 26.5 | 10 to 28.5 | same | `chk_round_comb` |

`chk_depth_grip` goes away with F-09. The x 1.1 athlete then fails only on hand stop and harness position against the forestock length, and on the thumb room against the spare rounds.

## 6. Verdict

r63 as built meets every measured IBU limit and every fixed action interface, passes all 83 invariants, and is fit for a PLA or PETG fit test now. It is not yet fit for race use: the action is held only by an unspecified pillar fit (F-01), the rear harness clamp is built for the wrong cord (F-08), and the joints have no load check behind them (F-07). Option B is not fit to build at `490ae9a`: four checks are negative (F-03), the front tubes cut into a mag slot (F-02), the guard and block move 2 mm by accident (F-04), three components have no joint to the halves (F-05), and the tubes as fitted do not do the structural job the shorter keys rely on (F-06). None of this needs a decided item reverted; all of it can go into one batched rebuild plus two small physical tests.

## 7. Fixes for the batched rebuild, in order

### Approved by Darren, 2026-12-08

Darren approved the ten S1 and S2 fixes, **F-01 to F-10**, for one batched rebuild, with these choices:

| Finding | Choice approved |
|---|---|
| F-01 | Step 1 only: keyed structural epoxy bond on both action pillars, listed in PARTS.md, ACT-15 exception recorded. No washer capture, no change to a fixed interface value. |
| F-02 | Option (a): `mag_holder_start` 242 to 252 mm, tubes stay 90 mm, `chk_ob_ft_mags` rewritten, literal X 242 invariant boxes follow. ERG-7 wording changes to "row from X 252". |
| F-09 | Item 5: ISO 4762 M6 x 120 grip bolt with a 93 mm pillar. All other items of the change set as written. |

Not approved for this batch: F-11 to F-21 (S3 and S4). They stay open; most need a test print first. Steps below that
name only those findings are out of scope for this rebuild, except where an approved fix needs them (for example the
PARTS.md rows that F-01, F-02 and F-09 change, and the invariant edits in F-09 and F-10).

Grouped so that each part rebuilds once.

1. **Decisions needed from Darren first:** F-01 step 2 (positive capture or bond only), F-02 (a) or (b), F-09 item 5 (bolt and pillar length), C-10 margins.
2. **Parameters that touch every part:** F-08 (`bungee_d` ownership and the new report line), `STOCK_REVISION` bump with a separate serial for Option B (C-12), `USER_FITTED` (C-6).
3. **Main body, lower unit, cradle:** F-09 grip set (items 1, 2, 4, 5); F-04 `wrist_under_y` pin; F-03 (1) `chk_rjg_tail_tip` and (4) `ob_rt_z` 16; F-05 split and join lower unit and cradle; F-01 as decided.
4. **Forestock and hand stop:** F-02 mag row or tube length, with the corrected `chk_ob_ft_mags`; F-03 (2) and (3); F-05 split and join the hand stop; F-06 ream allowance on the tube bores; F-14 and F-13 values if taken now.
5. **Rear stock and bungee clamp:** F-08 groove depth; F-03 (4) bores; F-06 ream allowance.
6. **Hardware and BOM:** F-16 cross bolts as hardware bodies; PARTS from the model; F-18 key; F-19 adhesive rows.
7. **Invariants:** F-09 item 3 (`ibu-depth-140` region), F-10 (strict marking check, parameter-driven boxes), `bungee_d` parameter check, PRN-1 margin (F-11).
8. **Build, then verify on the new export:** all `chk_*`, all invariants, C-2 on the mesh, F-02 walls, F-17 webs, bed fit of every half.
9. **Physical tests before PAHT-CF:** one main half in PLA (F-12, cradle bed fit across the seam), mag tab coupon (F-13), joint proof load (F-07), bonded coupon cold (F-19).
10. **Documents and goldens:** F-20, F-21, README ranges (F-15).

## 8. Constraints that may be wrong or missing

Not findings; for Darren to decide.

- **ACT-3, ACT-4, ACT-15:** head and pillar of the same diameter give no capture, and "no bedding compound" contradicts the parameter comment "bedded in epoxy". One of them has to give (F-01).
- **JNT-7:** names loads but gives no numbers, allowable or safety factor. Proposed JNT-10 in F-07.
- **JNT-6, rear tubes:** with 14 mm of engagement they add little strength and cost a failing check and a 1.9 mm web. A key-only rear joint with one alignment pin may be the better design. This would change a decided Option B detail, so it is listed here and not proposed.
- **JNT-6 "slide in fore and rear" against JNT-2 "rigid":** a 0.5 mm slide fit is not rigid. The fit class should be stated (F-06).
- **JNT-5 against JNT-6:** say how components that are "joined for printing" join when the segment is printed as two halves (F-05).
- **ERG-7 "row from X 242":** conflicts with front tubes that end at X 240 beside a slot that leans back to X 237 (F-02).
- **IBU-7:** the rule text in `research/ibu-stock-rules.md` gives the start (150 mm) and height, not the length. `marking_length` 50 and the invariant's 35 are both assumptions. The start may also be measured from the bolt handle or the guard front at the athlete's choice; the model uses the trigger.
- **IBU-1a:** should say where the grip ends for the invariant (proposed: behind `grip_front_x`), and that the grip's rear corner reaches X -110.3, behind the rear split.
- **FIT-7:** "`grip_length` = J" no longer holds once the grip is 100 and J stays the hand breadth for FIT-9.
- **HW-4:** "standard key" should state a reach; the rear bedding bolt needs about 90 mm.
- **PRN-1:** no margin for brim or purge line; the invariant uses 2 mm.
- **PRN-7:** teardrop rule against reamed bores for the tubes: say which wins for fitted bores.
- **JNT-8:** `min_wall` 6 is broken by design in several Option B places (2 to 4 mm). Either list the exceptions or give a second value for webs next to metal.
- **IBU-6:** no infill or wall specification exists, so mass cannot be checked from the model.
- **New, proposed PRN-9:** parameter-driven invariant regions (F-10).

## 9. Could not verify

- **Option B at `490ae9a` as geometry:** there is no export, view or log. Everything tagged [head code] or [head eval] is unverified on a mesh.
- **IBU marking surface length** required at equipment control: not in the project's rule notes; I did not consult outside sources.
- **H2S usable area** near the plate edge, and room for brim or purge line: taken as 340 x 320.
- **Real sling and fall loads:** the sling case in F-07 is my assumption; the others are the project's own.
- **PAHT-CF across-layer elongation and cold properties:** the TDS values used are dry, room temperature; the Z elongation is from memory.
- **Action thread depth** (`act_thread_engage` 8 is a placeholder) and the **barrelled action mass** (2.7 kg is a placeholder).
- **IBU-6 mass:** printed volume is about 1931 cm³ (r63); at about 1.06 g/cm³ that is 2.05 kg solid. The rifle reaches 3.5 kg only if the print is more than about 32 % solid by volume with a 2.7 kg action and accessories. `fusion_balance.py` was not run (it needs Fusion).
- **Fit form v2:** not in the repository, so the letter mapping (C-13) was reviewed from the loader side only.
- **Harness neck width** (`mini_neck_w` 10 is a placeholder; `chk_mini_lip` 0.2).
- **Slicer results:** overhang and contact areas are from face normals, not from Bambu Studio.
- **Project snapshot folder `_src`** under the project files was not compared with the repository; the repository head was taken as the truth.
- **`make_param_table.py --check`:** the script has no such mode.
- **Project instructions and memory:** not read, by the limits of this review. Conflicts that cite them (C-3 to C-8, C-17) were checked against the model only.

Tools and tests run:

| Tool | Result |
|---|---|
| `python3 invariants.py --export ../exports/r63` | 83 of 83 pass |
| `python3 invariants.py --export ../exports/ob3` | 81 of 83 pass. Fail: `mag-slot-length-1` (F-02), `spare-rounds-main-body-closed` (93 % solid: the ob3 cross bolt at X 145, Y -40, which is moved at head) |
| `pytest` in `fusion/` | 115 passed, 0 failed, 1 warning (13 views differ from goldens) |
| `compare_exports.py r63 ob3` | geometry differs as expected: cradle, bungee clamp and hand stop identical; lower unit differs by 5.8 mm³; main body, forestock and rear stock differ; hardware 23 against 28 bodies |
| Offline expression evaluator (my script) | reproduces every exported value of r63 and ob3; used for head and for the re-fit cases |
| Mesh scripts (my scripts) | depth, marking surface, tube and slot walls, groove depth, bed fit by rotation search, overhang by face normal |

## 10. Recheck of F-11 to F-21 against ob7 (2026-12-08)

Quick read-only pass by the review thread, at Darren's request. No rebuild, no new review. Checked against PR 49 head
`0ff4214` (Option B rebuilt as ob7 with F-01 to F-10). F-01 to F-10 were not rechecked here.

What the evidence is: the code, PARTS.md and README at `0ff4214`; `build_ob7.log` and `invariants-ob7.md` from the
project files (86 of 86 pass, "chk_* below zero: none"); the `chk_*` expressions at `0ff4214` evaluated offline (none
negative); `pytest` in `fusion/` (117 passed, 1 expected failure, 13 views differ from the goldens). **The ob7 meshes
were not available**: `exports/ob7`, `views-ob4` to `views-ob7` and `build_ob4.log` to `build_ob7.log` are not in the
repo at `0ff4214`, although README §21 cites them. Mesh-based numbers below are therefore marked "not re-measured".

Result: 0 fixed, 4 partly fixed, 7 still open, 0 obsolete.

| ID | Sev | Status | What changed, what is left |
|---|---|---|---|
| F-11 | S3 | **Still open** | r63 was not rebuilt, so its rear stock is unchanged (2.1 mm margin, turned). It becomes obsolete only if whole-part r63 printing is dropped. Option B: `fits-h2s` passes on ob7, but the main half is now 373 mm long (both keys on the main body) and fits only turned 46°; the rear half only turned 49°. Margins not re-measured. The invariant margin is still 2 mm and PRN-1 has no margin. |
| F-12 | S3 | **Partly fixed** | Fixed: forestock and butt tube bores print 0.3 mm undersize and are reamed (`ob_ream`, PARTS item 17), so their round tops no longer matter. Left: inside overhangs in the main half. They are likely larger now, because cradle and lower unit are fused into the halves (F-05). Still needs the PLA test print of one main half. Not re-measured. |
| F-13 | S3 | **Still open** | `mtab_t` 1.6, `mtab_len` 14, nub 0.8 proud: unchanged. Waits for the tab coupon or test print. |
| F-14 | S3 | **Still open** | `mtab_t` 1.6, `mtab_slit` 0.8, `mnub_d` 1.8, `seal_off` 1, text comment "for a 0.4 nozzle": all unchanged. |
| F-15 | S3 | **Still open** | README §10 still says hand stop 307 to 365 and harness 237 to 429. Real ranges at `0ff4214`, one value at a time: harness 387 to 402.5 (Darren's 400 has 2.5 mm, `chk_ob_xb_nose`), hand stop 337 to 363, LOP 337.5 to 437.5, J 60 to 93 (wider, since the grip has its own length). New: grip girth M now fails below 40, and Darren's M is 40 (`chk_rjg_pillar_back` 0.39, -0.61 at M 39), because `rjg_x` is pinned. All fitted values at 90 %: `chk_rise_split`, `chk_fork_post`, `chk_rjg_pillar_back`, `chk_rjg_grip_back` negative. At 110 %: `chk_ob_xb_nose`, `chk_handstop_max`, `chk_harness_front_hi`, `chk_round_comb` negative. |
| F-16 | S3 | **Partly fixed** | Fixed: PARTS items 13 and 14 list 8 cross bolts and nuts (4 x M5 x 45, 1 x M5 x 40, 3 x M5 x 20); item 8 lists the M5 x 16 sling bolt. Left: the cross bolts are still not hardware bodies (`hardware.py` has none; ob7 has 23 bought parts plus 5 tubes, as before), so `hardware-recessed` and the new `ibu-marking-*-no-hardware` checks do not see them. "Crosses a cavity" is still a soft note. PARTS items 3, 4 and 7 still describe their r63 joint roles only. |
| F-17 | S3 | **Still open** | Offline at `0ff4214`: `chk_ob_fk_fjv` 0.95 and `chk_ob_xb_mark` 1.25 unchanged; `chk_ob_xb_wrist_under` 3.25 (was 1.25, better); `chk_sling_nut` 0.10; rear tubes `chk_ob_rt_flare` 0.23 and `chk_ob_rt_cradle` 0.40. The 1.9 mm web under the cradle pocket was not re-measured. |
| F-18 | S3 | **Still open** | PARTS names no long-series 4 mm key and HW-4 states no reach. |
| F-19 | S3 | **Partly fixed** | Fixed: item 11 now says bonded in the main body only; item 16 adds the pillar bond with abrading and keying. Left: item 12 still says the rear tubes are bonded into main body and rear stock; item 15 is still "about 10 ml" with no surface preparation, no cure or anneal order and no alloy alternative; no cold coupon test is planned. |
| F-20 | S4 | **Partly fixed** | Fixed: grip comment, README §21 (flipped joints, ob5 to ob7), PARTS. The "bedded in epoxy" comment is now true (F-01). Left: `STOCK_REVISION` default is still "r49" and ob7 is serialled R63 like r63; `USER_FITTED` is the old set; HANDOFF still calls `safety_side` assumed and does not describe the flipped joints; README §10 ranges (F-15). New: README cites `build_ob7.log` and `views-ob7/`, which are not committed. |
| F-21 | S4 | **Still open** | 13 views still differ from `views-golden`; `make_param_table.py` still has no check mode. The one expected test failure (`measured-params` against the r63 baseline) is correct until r63 is rebuilt. |

Suggested order for what is left: commit the ob7 export, views and log (then F-11, F-12 and F-17 can be measured);
print one main half in PLA (F-12, F-13, F-14); then one documentation and BOM pass (F-15, F-16, F-18, F-19, F-20, F-21).
