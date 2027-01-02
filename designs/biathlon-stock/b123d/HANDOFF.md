# Biathlon stock: handoff notes for whoever changes the design next

Read this before touching the build. The design is built in build123d in this folder (`b123d/`); the longer design
history is in `DESIGN_HISTORY.md` §10 and §11 (written in the Fusion era: its file names and Fusion steps are history).

## Source of truth: build123d (Darren 2026-12-10)
Everything the build needs is in this folder. The old Fusion 360 build was retired on 2026-12-10 (frozen at oc8) and
removed on 2026-12-12 (it is in git history before that PR). Its oc8 export, `../exports/oc8`, stays as the accuracy
reference (`stock.py --as-built --out out/oc8` rebuilds it, `verify.py --ref ../exports/oc8` compares) and as the
reference athlete whose fit inputs `stock.py` uses by default. `../exports/r63` is the baseline the invariant
mutation tests break on purpose. To look at a build in any CAD app (Fusion included), open
`out/<build>/stock_assembly.step`; never model there.

Parameters: `design_params.py` (`DEMO_PARAMS`, presets, marking) and `stock_params.py` (fit registry, action
presets, fits). `stock_params_eval.py` evaluates them for a build, so edit parameters there. Geometry lives in
`parts.py` (forestock, hand stop, rear stock, beams, caps, clamp, hardware, marking), `heart.py` (main body + cradle +
lower unit + sockets), `action_template.py` (the action and barrel template: every action cavity, anchors, keep-solid
zones, fit cradle), `outline.py` / `sections.py` (outline and beam-section expressions), `ops.py` and `kernel.py`
(OCCT helpers, rounds), assembled by `stock.py`.

## How Darren works (2026-12-10)
- **Pinned image comments are change requests** on the current build. Find the feature, make the change, rebuild.
  If the spot is unclear, ask in one line.
- **Options only when asked.** When he asks for options, show sketches and a decision card; change nothing until he
  picks. Otherwise make the change directly.
- **Report in one or two lines** (what changed, checks pass, PR link). **No renders or diagrams** unless he asks
  or he must choose between options; he reviews in the viewer.
- **Zero supports, 45 degree rule.** Every overhang must be 45 degrees or steeper *in that part's print
  orientation* (main body 46 deg on its right side; forestock upright on its joint face, +X up; rear stock upright,
  butt up, -X up). Use teardrop or diamond tops on horizontal holes and 45 degree roofs or chamfers on down-facing
  steps; cut chamfers into a part rather than adding wedges. Keep strength and the smooth, curved style: no hard
  angles or flat-faced blocks; transitions are S-curves of two rounds (comb, wrist step, bolt notch end).
- Locked: every action and barrel interface (measured 1827F), IBU limits (marking panel = flat sticker area),
  bought parts in round catalogue sizes. Flag anything that would touch them.
- One change request = one batched build when several arrive together.

## Per-change checklist (all on the PR branch, then push)
1. Parameters in `design_params.py` / `stock_params.py`; geometry in the other modules here.
2. `python3 stock.py --out out/b1` (about 3 to 5 min). Every part valid and the STL export closes.
3. `python3 invariants.py --export out/b1 --report out/b1/invariants.md`: every check passes.
   `python3 -m pytest -q` here (parameters, invariants on out/b1 plus mutation tests, committed STEP checks).
   For a change that must not move geometry (a refactor): `python3 compare_exports.py out/<old> out/b1`.
4. `python3 print_export.py out/b1` (3MF + STL + STEP per part in print orientation, plus `print/<part>.png` and
   `print/plates.png` images of each part on its plate; the drive export copies them) and
   `python3 render.py out/b1 --stock` (views stay in the repo, not in replies).
   Then `python3 overhang_check.py out/b1 --report out/b1/overhangs.md`: no NEW down-facing region flatter than
   45 deg in print orientation. Known, accepted regions are in `overhang_baseline.json` with a reason; add one there
   only with Darren's OK (`--write-baseline` rewrites the whole file, review the diff).
   Then `python3 sliver_check.py out/b1 --report out/b1/slivers.md`: no NEW thin blade (RULE, Darren 2026-12-12:
   never create geometry with thin slivers, e.g. a seam grazing a curve or a fill running out in a wedge).
   Then `python3 clash_check.py out/b1 --report out/b1/clashes.md` (template phase 2): keep-solid zones solid,
   nothing in the action's envelope, no overlapping bodies. And the left/right gate: build the reference athlete
   right-handed (`python3 stock.py --export samples/right-hand --out out/rh`: the oc8 athlete with `face_side` -1 and
   `bolt_dir` +1; out/rh is not committed)
   and run `python3 lr_check.py out/b1 out/rh`: mirror image apart from the marking text.
   Then `python3 fea_check.py out/b1` (about 6 min; Darren 2026-12-12): advisory FEA strength check. Each load case
   in `fea_cases.yaml` (harness hang, prone sling, butt hook 250 N proof, recoil) must keep a safety factor of at least
   2 on the layer direction (exit 1 otherwise). It writes `out/b1/fea/report.md`, heat maps and pocket candidates
   grouped by the parameter (lever) that would open them up, and for any part below SF 4 (`--moves`: every
   part) move-material suggestions: add material at a hot spot's lever, take the same from an idle region's lever.
   To see it in 3D: `view.py b1 --fea` swaps each checked part for its stress bands (blue idle, teal low, green mid,
   amber high, red at or above the part's design peak), from `out/b1/fea/view/`. It never changes geometry: a candidate becomes a
   change only through a diagram and Darren's OK, then this checklist again. `--material PLA` for prototypes,
   `--beso` (BESO_DIR = a calculix/beso checkout) adds a topology density hint. Needs ccx (`brew install
   costerwi/homebrew-calculix/calculix-ccx`, or CCX=path) and `pip install gmsh` (the `fea` extra).
   Range sweep (2026-12-12): a change that touches anything fitted (butt, comb, forestock, hand stop, harness) also
   runs `python3 sweep.py --run --jobs 4` (about 90 min): every in-range case passes every check, the refused
   cases are refused. The overhang and sliver baselines are b1's; `follow.py` lets an athlete's region match a
   baseline region only when it is the same region moved exactly by a fitted displacement (length of pull, comb
   height, hand stop, harness, spare-round row) or mirrored for the other hand. Keep `follow.REF` = b1's values.
5. Update `PRINT_GUIDE.md` (and the Claude Doc print guide) where the change touches printing, the decision
   list below, `README.md` and `../PARTS.md` where they change.
6. Commit code and `out/b1` together, push (fetch and merge first if rejected, never force). The viewer picks it
   up from the push (step 6 below). The drive export does not: it runs by command only (step 10).

## Where things are
- `packaging/macos/` (Darren 2026-12-13): the installable Mac app. `install.sh` (idempotent: Homebrew deps incl. CalculiX,
  `.venv`, builder + viewer + fit app login services, `~/Applications/Biathlon Stock Builder.app`), `uninstall.sh`,
  README (unsigned: right-click > Open). The builder renders and runs the advisory FEA after each build; the fit app
  (v1.6) shows the fit range, renders, FEA and Export for printing (on command, only when design checks pass);
  v1.8 adds the weight block and the FEA decision panel (see Decisions).
- `build_athlete.py FIT.json` / `builder_service.py` (stock builder, Darren 2026-12-12, option B): one athlete's fit
  record to a checked build, print files and the viewer; the fit app's Build my stock button posts to the service
  (README, "Build for an athlete"). Athlete builds are local only, never committed.
- `stock.py`: the build. `--out out/<tag>` builds design_params.py as it stands; `--as-built` reproduces oc8.
  Keep it that way (2026-12-12): any geometry change gates its code on `F.as_built` (`Flags`, passed to
  `heart.build` / `lower_unit` / `hardware_bought`), a new row that moves oc8 geometry gets its oc8 value in
  `stock.AS_BUILT_ROWS`, and a new invariant for it takes `needs_param: <its new row>` (the as-built params.json
  holds only the reference's rows). Check: `stock.py --as-built --out out/oc8x`, then `verify.py --ours out/oc8x
  --ref ../exports/oc8` (main body max 1.4 mm, 40 hardware bodies) and invariants all pass.
- `weight_estimate.py OUT` (2026-12-13): weight and balance estimate of a build: printed parts from their meshes
  with the PRINT_GUIDE walls / infill / modifiers (PLA and PETG prototype, PAHT-CF final), the hardware, and the
  rifle (published 1827F barrelled action and magazine weights, estimated sights and rounds). Writes `weight.json` and
  `weight.md`, checks IBU-6 (3.5 kg without mags). The builder runs it after the print export and puts the summary in
  status.json as `"weight"`; advisory, it never blocks. Keep its `FINAL` table in line with
  PRINT_GUIDE "Material and part" when that changes.
- `strength_zones.yaml` + `strength_zones.py OUT` (#125): the one list of denser-infill zones. `print_export.py` writes them
  into the 3MF as modifiers; the strength check, the weight estimate and the guide's table use the same list.
- `verify.py`: part-by-part comparison against any export; `compare_exports.py`: same-geometry check of two builds;
  `render.py DIR --stock`: whole-stock check views; `render.py DIR --image`: shaded image of the completed stock, on
  demand; `auto_export.py`: the drive export (by command, after Darren's yes; makes the full render).
- `invariants.yaml` + `invariants.py`: the locked design invariants (default build: out/b1).
- `stock_params.py`, `design_params.py`: parameters (above). `PARAMETERS.md` is generated from them
  (`make_param_table.py`). `samples/fit-sample.json`: a sample fit record.
- `../PARTS.md`: every bought part. `../brief.md`: requirements. `../part.py`: the old pre-Fusion model (not current).

## How to change and check
1. Edit parameters in `design_params.py` / `stock_params.py`, geometry in the modules here. Put new dimensions in
   params, never as numbers in the geometry code.
2. Build: `python3 stock.py --out out/<tag>` (about 5 min).
   A build is good only if `build_report.json` shows every part `valid: true`, and the STL export closes (it
   raises otherwise). `rounds_reduced` / `rounds_left_square` list the cosmetic rounds OCCT could not make; read them.
3. `python3 invariants.py --export out/<tag> --report out/<tag>/invariants.md`.
   Every check must pass before a commit; a failure names the constraint it broke.
4. For a change that must not move geometry elsewhere: `python3 compare_exports.py out/<old> out/<new>`, and
   `python3 verify.py --ours out/<new> --ref out/<old>` (cells table shows where they differ).
5. `python3 render.py out/<tag> --stock`, look at the views. Then `python3 -m pytest -q`, update the
   README, `PARTS.md` and the decision list below, commit.
6. **Every completed design change commits its exports and its print guide**, in the same commit as the code, and
   pushes:
   - the rebuilt `out/<tag>/` folder (per-part STEP/STL, `stock_assembly.step`, `params.json`,
     `build_report.json`, `invariants.md`, views) and its `print/` folder (`python3 print_export.py out/<tag>`);
   - `PRINT_GUIDE.md` brought in line with the build (plates and orientations, supports per part, settings,
     modifiers, anything the change moved), and the same edit made in the Claude Doc "Option C print guide (Bambu
     H2S)" (https://claude.ai/artifact/CebEMjS8KqrgXksvJicFmm). The repo file is what ships; the doc is for reading.
   Darren's Mac then shows it within a minute (`view.py --install-service`): the viewer
   (http://127.0.0.1:3939/viewer) shows the newest pushed `stock_assembly.step`. An unpushed build never reaches it.
   Say "open it in the viewer" only after the push. The service no longer writes to the export drive (step 10).
7. To print: `python3 print_export.py out/<tag>` writes `out/<tag>/print/<part>.3mf` (+ `.stl`, `.step`) already in
   print orientation on the H2S plate (do not auto-orient in Bambu Studio). The `.step` is the exact solid, same place.
8. To look at it in a CAD app (Fusion or any other): open `out/<tag>/stock_assembly.step` (named, coloured component
   per part, beams and hardware). Never model there; changes go into the code.
9. **Reporting (Darren 2026-12-10): no diagrams or renders after every change.** When a change builds clean and
   passes the checks, just tell him it is done (one line); he reviews it in the viewer. Send pictures only for
   options he must choose between, or when he asks.
   When he asks for a rendered image of the stock: `python3 render.py out/<tag> --image` (about 30 s, no GUI)
   writes `out/<tag>/render/stock_iso_left.png` and `stock_iso_right.png` (`--view NAME`, repeatable, or `--all`;
   `--width`). On demand only, never part of the per-change checklist; `render/` is gitignored.
10. **Drive export, by command only (Darren 2026-12-12).** When a PR that changes the design is merged, ask Darren
    with a decision card whether to export it (name the version, e.g. `biathlon_stock_v1_<PR>_<issue>`; `--dry-run`
    prints it). Only on his yes, on his Mac with the drive mounted:
    `.venv/bin/python designs/biathlon-stock/b123d/auto_export.py` (newest build on origin/main; `--ref`, `--build`).
    It first makes the **full render** (`render.py --image --all`: left, right, top, bottom, front, back, iso left
    and iso right, about 2 min) from the build as committed, then writes the version folder under
    `/Volumes/Darren_Ditto_Ext/3D Print Exports/`: front, mid, butt, handstop, grip, block, clamp, caps as .stl +
    .3mf + .step, the `render_<view>.png` set, print-orientation images, print_guide.md, print_orientations.md, version.json
    (PR = highest PR in the build, issue = highest issue it references). The full render happens only here: never
    after a change, never on a version bump without his yes. If he says no, nothing is exported or rendered.

## Rules that bite
- A new parameter must be defined above every parameter that uses it. A unitless parameter cannot be evaluated
  as millimetres (`mag_side * 1 mm`).
- A convex profile corner needs a radius of 0 or at least the edge round. A round needs a face taller than itself.
- Frame: X forward along the bore, 0 at the trigger. Y up, 0 on the bore. Z to the shooter's right.
- Bought parts get round sizes (Darren 2026-11-30). A pillar, tube, rod or anything cut to length is a whole millimetre
  (32, not 31.234): make the cut length the parameter and derive the printed geometry from it, never the other way round.
  Bolts are catalogue lengths. Fit clearances stay as calculated; they are printed, not bought.
- A cut that splits faces can leave a mesh that will not close (STL export raises) far from the change; `solid.clean()`
  after the cut fixes it (the bolt-notch S-curve needed it).
- Batch changes into one build where possible. OCCT rounds can fail where Fusion's succeed: order operations so a
  round's tangent chain ends where it should, and list any round you reduce in the build report.

## Decided. Do not revert
- Action template phases 2 and 3 (2026-12-12, decided on recommendation under Darren's hand-off, logged in the
  roadmap): the parts that hang off the action read the preset's anchor rows (`anc_*` in `stock_params.ACTIONS`), never
  act_* directly: front beam (`anc_action_front_x`), rear beam (`anc_trig_nose_x`), standing block front, rear and
  dip (`anc_mag_drop_x`, `anc_trig_slot_front_x`, `anc_mag_release_x`), guard leg and its tab (`anc_trig_open_front_x`),
  spare-mag row (`anc_spare_mags_x`). Barrel: measured profile `brl_*` (collar 24.2 x 10.1, barrel 18.05) plus
  `brl_float_min` 1.9; the channel stays ONE radius, the largest station plus the gap (Ø28), not stepped. anc_* and
  brl_* rows stay out of the serial. Hand stop: its top edges are trimmed on one symmetric line `hs_edge_drop` above
  the forend underside, outboard of where the belly facet reaches it (was a 0.4 mm feather lip up the facet,
  different left and right); a hidden joint face.
- Only stock length, cheek height, hand stop, harness positions, spare-mag side and the grip (girth M, length J,
  palm swell G; plus thumb room N) follow the athlete. r59: the forend rise behind the hand stop follows hand width J (one hand
  width behind the hand stop, DESIGN_HISTORY §18), and the sling slot follows `sling_type`. Everything
  else is a fixed dimension, above all whatever meets the action and barrel.
- All rigid, no TPU (Darren 2026-11-28, built in r48; replaces the r25 block sock, the r35 grip sleeve and the
  "every TPU part mounts on a rigid feature" rule). The grip, standing block, prone hand area and butt plate are
  solid surfaces of the rigid parts (PAHT-CF final, PLA/PETG prototypes), with the same outside shape the TPU
  had, so the IBU depth and length of pull don't change. Grip texture comes from a fuzzy-skin modifier in the slicer,
  not from CAD. Removed: `tpu_grip`, `tpu_block_cover`, `tpu_prone_pad`, `grip_cap` and their mounts (grip core,
  sleeve tuck pocket and lip, tongue and detent groove, pad keel dovetail, cap screw and insert).
- Guard-to-block sweep (r33): the guard's front leg flows into the block top on a smooth concave sweep (`sweep_len`).
  Not an L-shape. The block is now one rigid piece from the heel to the front face.
- Joints (Darren 2026-11-28, replaces the r43 rear cross bolts and the front M6 studs; built in r48): a printed
  tapered sliding dovetail carries the load at both joints, with one hidden, recessed axial ISO 4762 M6 bolt per joint
  into a captive ISO 4032 nut. It has a DIN 2093 disc spring for PAHT-CF creep, an EPDM cord seal, and is serviceable.
  The rear stock length must stay changeable (reprint it). Plan: designs/biathlon-stock/reference/dovetail-joint-plan.md.
  r53 (Darren 2026-11-30, replaces r48's M6 x 150 and M6 x 80, whose heads no key could reach): both bolts go straight up
  from below. Rear: ISO 4762 M6 x 100 from a recess in the grip base, through an aluminium pillar (10 x 1.5 tube) to the
  tail, into a nut above it dropped in through the cradle floor. Front: DIN 7984 M6 x 30 up from a recess under the main
  body, head bearing on the forestock tail, nut dropped in from the barrel channel. No pocket cover. Pillars: both
  bedding bolts and the grip bolt (the front one breaks ~0.5 mm into the mag well, as on the factory stock). ISO 7089 washers.
- Lower unit and action cradle are separate components, joined to the main body for printing. No fasteners.
- Grip guard + standing block (Darren 2026-12-11, cards and markup): the lower unit prints apart, outside shape
  unchanged (Darren kept the shape). `grip_guard` = grip + trigger guard + 10 mm mount plate; it goes on after the
  bedding bolts, so there is no bolt pass-through. Joint to the main body: 16 mm key and tongue in an underside pocket,
  DIN 7984 M5 x 8 through the tongue into a rear-beam T-nut (capped), DIN 7984 M5 x 40 up the guard's front leg into a
  nut that LIES ON A MAIN BODY FLOOR (slid in from the bedding counterbore; Darren's markup: a nut in a pocket open
  at the underside pulls through). `standing_block` slides onto the guard's front from the muzzle end on a 45 degree
  dovetail under the mount plate (split on blk_mount_y back from the sweep's heel), locked by an M5 x 10 down from
  the sweep's top. `lu_*`, `chk_lu_*`, invariant grip-front-nut-floor; b123d `heart.build(split=True)`,
  `parts.lower_joint`, `parts.standing_block_split`. Supersedes "joined to the main body for printing" below.
- Grip guard prints UPSIDE DOWN on its stock face (Darren 2026-12-11, card + approved sketch; supersedes the key and
  tongue and the M5 x 8 above): a 45 degree V key hangs from the main body (X -87 to -40) into a V pocket in the grip's
  top; DIN 7984 M5 x 30 up a bore from the grip's base into the rear-beam T-nut, cap at the base; trigger opening
  floor and the bow under it are a 45 degree V (`lu_v_*`, `lu_bow_*`), bow tip ~14 mm deeper; belly_ramp 7 (45 deg).
  The block seam follows the sweep arc's 45 degree tangent, so the guard top runs smoothly into the block holder
  (Darren markup). Rail taper wedges run through the bow (a step there was a flat roof). Gate rules: <= 10 mm walled
  flat bridges and regions within 1.5 mm of the plate pass.
- Trigger guard opening (Darren 2026-12-11, cards; supersedes the V floor above): the opening's front is the
  factory X 27 (scan -31..27) so the blade (X 0) sits mid-opening for winter gloves; the front leg spans X 27 to 50
  (`guard_front_x` 50, `guard_rake` 14), hides the rear bedding bolt and runs into the finger dip, whose arc carries the
  guard / block seam (55 degree tangent). Two DIN 7984 M4 x 45 beside the rear bolt (`lu_fs_*`), nuts slid in from the
  washer hole; block lock DIN 7984 M5 x 35 up from a capped recess in the block's underside into a nut in the leg
  (`lu_lock_*`). The opening keeps its normal rounded shape: no V floor, no bow (`lu_v_*`, `lu_bow_*` unused).
- Simplified grip guard (Darren 2026-12-11, cards E and markup; supersedes the V key, rear screw up the grip base,
  2 x M4 front screws and the block's lock screw above): original grip back with a small r 12 sweep into a rear
  tab under the wrist (`lu_rt_*`, Darren 22:22: the long sweep to the rear joint left no glove room), top
  countersunk 6 mm into the main body (`lu_pk_*`), hooked front tab by the mag well (`lu_tab_*`), one capped DIN 7984
  M5 x 12 up through the rear tab into a rear-beam T-nut (`lu_rs_*`), printed plug in the rear bedding bolt's washer hole,
  block locked by a DIN 7984 M5 x 20 up into a square nut slid into the mount from its back (`lu_ss_*`, 2026-12-12). Fit order: action and bedding bolts, plug, block onto guard,
  hook guard in, swing up, rear screw. The top-down grip bolt (`lu_tb_*`) was tried and dropped (it needed the action
  out while the guard hides the bedding bolt). The block front's print bevels stay (Darren: printing aid).
  Markup cleanups: the holder's sharp rear tip is cut off (a seam to the block is fine), the side cove fill meets the
  dip on the dip circle itself (no notch above the slot), and the rail narrows into the grip along an arc cut BEFORE
  the side rounds (`heart.rail_taper`), so the rounds follow it with no fold (the old after-round V wedges made one).
- FEA strength check (Darren 2026-12-12, card): CalculiX + Gmsh with beso hints, run after the printability gates and
  after print_export (it reads the strength zones from the print files), ADVISORY only. `fea_check.py` gates on the safety factor (>= 2 on the layer direction) and
  suggests pockets by lever; it never removes material itself (no free-form mesh removal). Loads and material values
  in `fea_cases.yaml` are estimates to calibrate against the first prints.
- FEA decision panel (Darren 2026-12-13, "Build as sketched"): the fit app's build panel lists each checked part
  weakest first with its safety factor on a log bar against the target, a verdict (weak < 2, tight < 4, good,
  overbuilt >= 15, `builder_service.verdict`), its load case and heat maps, plus suggestions: fea_check moves for
  parts below SF 4 and a trim of the biggest unlocked idle region for overbuilt parts. Accept / Ignore only RECORD
  the choice (`<build>/fea/decisions.json`) and queue accepted ones in `~/Documents/Biathlon Stock Builds/fea_queue.json`;
  nothing is rebuilt. **Read that queue at the start of a design change** and take accepted items through the normal
  flow (diagram, OK, parameter change, gates). Tapping a part or "Show in viewer" pins the build with its stress
  bands, a red marker at the spot (teal where a move takes material from) and the camera on it
  (`POST /jobs/<id>/focus`, `view.py --pin DIR --fea --focus X,Y,Z`). The viewer service runs its own copy of
  view.py, so re-run `view.py --install-service` after this merges.
- RULE (Darren 2026-12-11): support marks are fine on internal or less visible faces; never bend geometry or the
  print orientation to avoid them there. overhang_check.py passes regions whose faces look into material within
  40 mm (hidden), plus baseline entries; only visible faces must print clean.
- Standing block (Darren 2026-11-30, r54): guard + top 10 mm of the block are a fixed mount point; the block below
  it is a variant chosen by `standing_block_type` (1 slab, 2 palm saddle), joined and printed as one piece.
- Harness: a raised boss on the forestock side opposite the mags, with a T-slot, mouth toward the butt, stop toward
  the muzzle, at the measured position. No rail, no through-hole, no added part.
- Behind the action the stock stays below the bolt for its 45 mm travel plus thumb room.
- Butt (Darren 2026-12-04, r58): `butt_type` picks the visible rear stock (set `BUTT_TYPE` before the build, default 2).
  Both are built every time; the other one is kept as a hidden component (`rear_stock_skeleton` or `rear_stock_fork`,
  lightbulb off, skipped by the export, the renders and the balance). 2 = swept fork (concept B): solid core from the rear
  joint to a fork node, open belly under it, one rounded teardrop window, a 20 mm lower arm sweeping into the hook root
  (`fork_*`, `chk_fork_*`, DESIGN_HISTORY §17). 1 = skeleton (unchanged):
  one thickness, two rounded windows, rounded struts, plate post follows the butt plate curve.
  Darren 2026-11-28 (r48): body and struts 25 mm (`butt_w`), a 40 mm plate flange (`plate_w`); bottom hook reach 80,
  tapering to 10 mm wide below the toe; top hook reach 36 (2026-11-29: shortened from 82 / 44 so the rear stock fits
  the H2S lying on its side).
- Length of pull (`lop`, 355) runs to the butt-plate centre; `lop_heel` places the concave plate's heel and toe.
- Spare-mag slots (r59: mouths on a 5 mm raised pad round the whole row, Darren 2026-12-07): 30.76 x 9.68 x 42 mm deep from the mouth (2026-12-15, Darren's caliper: mag body 30.26 x 9.18 + 0.25 slide fit per side; the old 36 x 9.5 was the base plate and read too loose), row from X 252 at 38.76 pitch, 1 mm corners, 0.5 mm mouth round (was 4 mm corners and a 1.5 mm round that made the mouth read 3 mm too wide), axis tilted 7° toward the butt (base plate
  flush), a printed flex tab with a nub in each plus a fixed nub on the outer wall (2026-12-15: the mag has a 2 x 1 mm
  indent on both faces; both nubs 0.6 proud); on the side away from the face.
- Rear harness = the two 8 mm bungees only, through 9.5 holes 28 c-c. r62 (Darren 2026-12-07, from his factory stock):
  simple pass-through, cords run down the back face in grooves under a printed clamp bar held by two DIN 7984 M5 x 20
  into captive M5 nuts (`bcp_*`). Test print 2026-12-15 (Darren card): the cords would not pass the angled grooves (slanted cuts, 7.4 mm
  across an 8 mm cord); now one channel `bcp_groove_w` 10 mm square to each cord's path, round ends, inside corners
  `bcp_groove_r` 3, both cords side by side under the bar. The r60/r61 cleat and clip-in cover are gone; ignore the r60/r61 notes below. r60 (Darren 2026-12-07): both cleats point toward the butt plate (down when carried muzzle up),
  never sideways; the cover hooks in at the butt end and latches at the front (`clip_*`). r61: the tails leave
  through open grooves past the cover's butt end (`bcl_exit`), so the cover closes over the cords. DESIGN_HISTORY §19.
- Hand stop is its own component, joined to the forestock for printing (r55). No screws, no tenon.
  r59 (Darren 2026-12-07): no separate sling clamp plate; the sling tab slides into a slot inside the hand stop with a
  grommet channel, one recessed M5 bolt up through it. `sling_type` (1 Larsen, 2 Anschütz) from the fit app sets the slot. DESIGN_HISTORY §18.
- No snag: every fastener head or nut is recessed. Every bought part is a real catalogue size, listed in PARTS.md.
- No thumb shelf on the grip. Action bolt positions are explicit.
- Marking (Darren 2026-11-29, r49): name, club and a derived serial debossed 0.6 mm on the main body's mag side below
  the flute, clear of the IBU marking surface. Option C (Darren 2026-12-09): on the spare-mag pad's outer face instead. Name/club from the fit record (`MARKING` overrides); serial from
  `stock_params.config_serial`. Bump `STOCK_REVISION` each revision. DESIGN_HISTORY §15.
- Spare rounds (Darren 2026-12-04, r58; replaces the r56/r57 main-body column): one horizontal row of six .22 LR bores
  in the swept-fork butt's comb, on the side away from the cheek (`round_side` = -`face_side`), X -202 to -252 at 10 mm,
  15 mm below the comb top, 21 deep, leaning 20° so a round settles in muzzle up. The main body is solid there again
  and the flutes and marking band run to their pre-r56 end. Swept fork only. Printed bores only, no holder.
- IBU: 140 mm depth below the bore (block, guard and magazine count), cheek 40 mm, marking surface from 150 mm.
  The marking panel is only a sticker area (Darren 2026-12-10): it needs a flat, unbroken surface on each side
  (X marking_start..+50, Y -47..-7, invariants `ibu-marking-*`); openings elsewhere, such as the T-nut screw from
  below at X 150, are fine.

- Option B (history; superseded by option C and never built in build123d) (Darren 2026-12-08, branch claude/option-b-halves, DESIGN_HISTORY §21): halves on the centre plane, aluminium tubes
  across both joints, M5 cross bolts. Built in its own Fusion document, never in "Biathlon Stock Prototype". Every
  sketch and plane lives in its part's component; parts are tied by as-built rigid joints. With OPTION_B the front
  dovetail is a short 25 x 12 key (tubes take the bending); tubes are bonded in the main body only.
- Option C (Darren 2026-12-08, branch claude/option-c-backbone, DESIGN_HISTORY §22): two 20 x 20 slot-6 aluminium beams (one
  500 mm bar cut once at 330) held in the one-piece main body by M5 screws from outside into T-nuts (Darren 2026-12-09: no epoxy, nothing drilled through the extrusion, snap-in caps over every exposed head; DESIGN_HISTORY §22); forestock and rear stock slide on and screw to the
  beams with M5 into T-nuts. No dovetails, joint bolts, grip bolt, tubes or halves; top-loading spare mags; rear joint
  at X -140 (r69: -155); forend tip 495. OPTION_C is the default.
- **Solid rear bar (Darren 2026-12-30 "Build stronger stock", #129 and #132; design revision r69).** Supersedes the slotted rear beam and
  "nothing drilled through the extrusion" at the rear only. `design_params.SOLID_BAR_ROWS`: solid 20 x 20 x 168 bar in 6082-T6 or 6061-T6
  with M5 threads (`oc_rb_tap_*`, `parts.solid_bar`), no ribs in its socket and channel; rear joint X -155 (`rear_split`); bottom hook root
  22 mm deeper on its underside (`hook_root_drop`, `hook_thickness`), nose, tip width and armpit side unchanged; sling-cable tie-off moved
  with it. `parts.same_both_sides` mirrors the rear stock's better rounded half, because OCCT left one edge square on one side.
  Longest length of pull kept at r68's 369 (`chk_rear_plate`): longer would fit the plate but hasn't been checked for strength.
  `SOLID_BAR=0 python3 stock.py --out out/r68` rebuilds r68's layout (with r70's ribs). Front beam unchanged.
- **T-slot bar (Darren 2027-01-01, his drawing and spec sheet; design revision r70).** Supersedes the V-slot profile. `sections.beam_points` draws
  the real section (slot 6.2, cavity 10.9, lips 1.8, core 7.8, webs 1.1, bore 5, corners R2); the small step at the slot's edge (`oc_mouth_*`) is scaled from the
  drawing and no printed part relies on it. The ribs were 8.8 wide at the root for the V; now the slot less `oc_fit` per side (5.8), 1.5 high, 45 degree
  flanks. T-nut comb spacers have their lower edges cut back to follow the slot. Strength inputs: 6063-T6, 170 MPa, I 6700 mm4.

- Zero supports (Darren 2026-12-10, print guide "Option C print guide (Bambu H2S)", DESIGN_HISTORY §22): goal is a design that
  prints with no support. D1 45 degree roofs past both channel ends (`oc_end_roof_f`, `oc_end_roof_r`); D2 +0.2 mm on the
  heart sockets' up face (`oc_roof_gap`, bridged roof); D3 45 degree chamfer cut into the harness boss's rear end (Darren card 2026-12-14, `mini_rear_wall`: the added wedge
  there read as a block too) and into the mag pad's rear end (build123d; Darren 2026-12-10: the added wedge there read as a separate block) (Darren 2026-12-10: NO lip chamfer; it thinned the T-slot lips under the block and failed
  `harness-lips`; the lip end prints as a 1.6 mm bridge); D4 hand stop printed apart (supersedes r55 for C): held by the sling bolt, located by a key in a forestock pocket (`hs_key_*`), no new screws; D6 top hook falls to the comb at 45 degrees (`top_hook_fall`). Fork windows (Darren 2026-12-10, supersede the D6
  diamond and the echo window, whose rear edge was a ceiling): one large teardrop near the main stock (`fork_drop_*`)
  and three small drops on an arc concentric with the butt plate (`fork_drops_*`), all pointing at the butt with 45
  degree flanks, so the upright print needs no support (only a 2 mm crown at each 1.5 mm point round). The large drop
  sits between the bungee clamp nut holes and its point aims at the middle small drop (tilted 14.5 deg); the upper and
  lower small drops point 15 deg up and down (`fork_drops_tilt`).
- Rear-stock recessed panel (Darren 2026-12-12, supersedes the teardrop windows; `rear_window_type` 2, 1 brings the
  drops back): a panel recessed `rp_depth` 6.25 into both faces, leaving a 12.5 mm web (50 % of butt_w). Outline =
  the rear stock's side outline inset `rp_margin` 10, back edge `rp_back` 7 ahead of the plate post face and front edge
  `rp_front_wall` 5 behind the bungee groove ends (both arcs concentric with the butt plate), top capped at
  `rp_top` (min(comb_top, -2) - margin, so a raised comb does not lift it), lower tip `rp_tie_wall` 7 above the tie-off.
  Corners `rp_corner_r` 10 (>= depth + blend, so the floor corners stay round); this also ends the panel where the
  toe arm narrows below about 20 mm (Y -103), since a narrower panel would leave a sliver floor. Walls 45 deg
  (`rp_wall_ang`), rim and floor blends `rp_blend` 3. Upright print: no support, overhang gate 0 new.
- Build style D (Darren 2026-12-14 "Make option D the build style", PR 88; design revision r67): recessed panels from the
  BESO panel proposal, numbers in `design_params.OPTION_D_PANELS`, cut by `parts.option_d_panels` (forestock, and main
  body in stock.py). Forestock face side between the joint and the harness boss and the nose (both sides), 10 mm deep,
  45 deg walls. Main body mag side only (it prints face side down), X 50-201, 4 mm deep (6 cut the action bed-wall
  keep-solid), steep walls: the IBU sticker sits on its flat floor (invariants `ibu-marking-*-od`, chosen by
  `needs_option`/`absent_option` from build_report `option_d`). The mag pad has no panel (slots fill it). `OPTION_D=0`
  builds r66. Checked against the final print profile (walls + infill): min SF ~34 on the forestock.
- Main body bottom down + full-length side panels (Darren 2026-12-14 cards "Bottom down as is" and "Build as drawn";
  design revision r68): print_export turns the main body underside-down (same for either hand). The mag-side panel
  becomes `main_side` on BOTH sides (`parts.side_panel`): X 201 back to X -88 (clear of both beam screw caps), top
  Y -7 with an S down to -23 behind X 26 (bolt-notch wall), bottom -53 with an S up to -47 behind X 60 (grip guard
  pocket); 4 mm deep from X 50 forward (IBU sticker floor >= 40 x 50 on each side), easing to 1.5 mm at the rear;
  top wall 45 deg (overhang in print), other walls square; corners r 8, S-steps r 12, front-bottom r 3 (keeps the
  sticker floor whole). OCCT can't blend the tapered top wall's edges, so those stay 135 deg corners. >= 4.5 mm wall
  everywhere; main body -44 cm3. Overhang baseline rewritten for the new orientation (wrist underside and bottom edge
  round supports accepted by Darren).
- Sling-cable tie-off (Darren 2026-12-10, zero-support builds): 3.5 mm teardrop-section hole from the underside of
  the toe, leaning 45 deg out to the right side (`tie_*`), replacing the side-to-side strap hole. Rear stock stays upright (D5): 100 % infill behind the beam and a
  250 N hook proof load on a PETG print before PAHT-CF. The main body keeps supports only in the mag well, trigger
  pocket (locked action geometry) and under the grip/block flank.
- Action hold-down (Darren 2026-12-10, PLA test: the stock pulled off the action with the bolts tight; no epoxy):
  an ISO 7089 M8 washer (16 x 8.4 x 1.6) under each bedding bolt head bears on the pillar and on a printed shoulder
  round it (`act_washer_*`, counterbore 16.5, pillars 16). Supersedes F-01 (epoxy-bonded pillars).
- Grip 18 mm forward (Darren 2026-12-10, `grip_fwd`): guard opening rear 31 behind the trigger blade, as on his
  factory 1827F; 1827F `trigger_slot_x0` -44 -> -26.
- Finger dip in the standing block's top front under the mag release (Darren 2026-12-10, gloved finger):
  `blk_dip_*`, 10 deep, r 20, same on every block variant.
- Wrist behind the action (Darren 2026-12-10, r66 builds): the bolt flat rises to the stock top beside the action in
  an S-curve of two equal rounds over `wrist_sweep` (24 mm) starting at the action's rear, like the comb's S-curve;
  replaces the 10 mm `wrist_step` ramp's hard angle. Nothing stands behind the action (bolt and thumb room); the bed
  floor under the action's rear stays (2 mm shelf, hidden by the action). No grip scallop on either flank
  (`grip_scallop` = 0, Darren 2026-12-10). The as-built oc8 build keeps the ramp and the scallop.

- Action and barrel templates (Darren 2026-12-12, template phase 1): the main body and forestock are generic solids;
  `action_template.template_for(p)` (by `action_type`) cuts every action and barrel cavity, each cutter with its own
  rounds, and owns the anchors and keep-solid zones (`test_action_template.py` checks the zones on the built main body).
  Phase 1 moved the 1827F code unchanged (b1 compare_exports SAME GEOMETRY, oc8 as-built unchanged). A new action is a
  new template class registered in `TEMPLATES`; never cut action features in heart.py or parts.py again.
- Fit cradle (Darren 2026-12-12): `Template.fit_cradle()` builds the quick-print test cradle from the same cutters,
  exported to `out/<build>/fit/` (kept out of the part list and the assembly) and `print/fit_cradle.3mf`. Pins in the
  bedding bolt holes, a printed bar for the recoil key. `fitc_*` rows shape only the cradle and stay out of the serial.
- Trigger slot (Darren card A, 2026-12-13, after the PLA fit cradle): the slot through the trigger pocket's ledge is
  the action's, not the grip's. PR 60 had moved its rear with the grip (-44 -> -26) and the trigger group could not
  drop at the rear; it was also too narrow, and its square front corners left a gap round the housing's round lug.
  Now the factory 60 mm (`trigger_slot_x0` -46 .. 14), 23 wide centred on the off-centre pocket (`act_trig_slot_off`,
  1.6 mm ledges), front corners `act_trig_slot_front_r` 11.5 (a full round), rear corners `pocket_r`
  (`slot_prism`/`slot_cutter`). From `trig_thru_x0` (5 mm inside the guard opening's rear) forward it runs down into
  the guard opening; behind that it is a blind recess `act_trig_hang` (6 mm, photo estimate) below the ledge, hidden in
  the main body floor and the grip's plug top. Grip, guard opening and standing block do not move; IBU depth is
  unchanged. The fit cradle got viewing windows in the pocket walls (`fitc_win_*`). Lug radius and hang are photo
  estimates: Darren's next cradle print confirms them.
- Action measurements, 2026-12-14 (Darren: fit cradle photo, calipers and the printed gauge frame in project files
  design/trigger-pocket-fit/gauge-frame/): the receiver bed ends at X 133 (`action_front`, was 137; the bed ran ~4 mm
  past the front face; the front beam and spare-mag anchors absorb it so they do not move), bedding bolts 85.31 c-c
  (`act_screw_front_x` 120.71), recoil key 5.0 long, centre 10 ahead of the rear bolt centre (`act_key_x` 42.9; Darren on the short cradle: front of key 15 from the hole's rear edge, gauge 11.21 was ~1 mm forward;
  `act_key_w` 5; was 45 / 5.41, the printed bar was crushed). Printed bar 4.3 (`fitc_bar_gap` 0.35; 4.8 bound), 3.3 tall above the bed bottom (`fitc_key_proud`, Darren 2026-12-15; flat top, 20 mm ends run into the bed curve).
  `fit_cradle_short` (fit/ and print/) is the cradle cut `fitc_short_margin` past both bedding bolts.
- Harness T-slot neck (Darren card 2026-12-15, test print): the opening in the lips ends square at the stop with
  `mini_neck_r` 1 mm corners, so the connector's near-square collar seats fully forward (was a full round).
- Harness and bungee test prints (Darren 2026-12-14): `parts.test_prints` slices the finished forestock and rear stock
  at `tp_*` into `fit/test_harness` and `fit/test_bungee` (print orientation of the parent, `print_export.PARENT`; the
  overhang and sliver gates check them against the parent's baseline). Cut planes keep clear of thin walls (sliver gate).
  `tp_*` rows stay out of the serial.
- Fit range and range sweep (Darren card 2026-12-12: stated fit range now): the locked
  layout takes a STATED fit range and the builder refuses the rest in plain words (`fit_range.py`); stretching the
  design to the fit app's full range is queued. A shorter cheek-to-eye raises only the comb, a taller riser over the
  same butt: the fork window, teardrops and bungee clamp are laid out from `min(comb_top, -2 mm)` (b1's comb top).
  The comb ramp never leans past 45 degrees (`comb_rise = max(18, comb_top - wrist_top)`), and the spare-round row
  stays 7.5 mm behind the ramp (`round_x0`). A right-handed main body prints on its left side, the mirror image.

## Still open (waiting on Darren)
Action thread depth (`act_thread_engage`, sets the bedding-bolt seat), safety-lever side (`safety_side`, assumed the
bolt side), harness neck width and stem thread, the front bedding bolt head 0.75 mm into the magazine path (holes moved
back 2 mm), mag tilt direction and nub depth (check at the test print), Larsen and Anschütz tab and grommet sizes (r59 placeholders), spare-round grip (r58: row of six in the butt comb; check the lip fit at the test print), fork harness bungee position (r58 moved it to X -276), top hook shape.
