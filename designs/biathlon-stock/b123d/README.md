# Biathlon stock in build123d (source of truth)

> **Academic use only. Any real use is at your own risk.** This stock design has not been tested, certified or approved for use on a real rifle. A printed stock can crack, break or come loose, which could injure people and damage an action and barrel worth around US$6,000. No warranty of any kind, no liability, not legal advice. Read [DISCLAIMER.md](../../../DISCLAIMER.md) before printing, fitting or shooting.

Since 2026-12-10 (Darren) this is **the** build of the stock: every printed part and all hardware of the Option C
stock. Everything the build needs lives in this folder; the old Fusion 360 build was removed on 2026-12-12 (it is in
git history). Its oc8 export (`../exports/oc8`) stays as the accuracy reference and the reference athlete's fit
inputs. Workflow: [HANDOFF.md](HANDOFF.md). Design history: [DESIGN_HISTORY.md](DESIGN_HISTORY.md).

| File | What it is |
|---|---|
| `stock.py` | the build: every part + hardware, `--out out/<tag>` |
| `design_params.py` | design parameter rows (`DEMO_PARAMS`), variant presets (block, butt, sling), marking |
| `stock_params.py` | fit registry: fit record -> `m_*`/`r_*` rows, action presets, IBU checks, serial |
| `stock_params_eval.py` | evaluates the registry + design rows for a build (`from_export`, `from_fit`) |
| `outline.py`, `sections.py` | side-outline and beam-section expression strings |
| `heart.py`, `parts.py`, `ops.py`, `kernel.py` | geometry |
| `invariants.py` + `invariants.yaml` | locked design invariants (gate) |
| `compare_exports.py`, `verify.py` | same-geometry check between two builds; part-by-part deviation vs a reference |
| `overhang_check.py`, `sliver_check.py` | printability gates |
| `clash_check.py` + `clash_baseline.json` | action gate (template phase 2): keep-solid zones solid, nothing in the action's envelope (receiver, bolt travel, trigger, magazine and its drop path, floating barrel), no overlapping bodies |
| `lr_check.py` | left/right gate: a right-handed build is the mirror image of the left-handed one (marking text excepted) |
| `action_template.py` | action + barrel template: cavities, anchors, keep-solid zones, envelope, barrel profile, fit cradle |
| `fea_check.py` + `fea_cases.yaml` | advisory FEA strength check (CalculiX + Gmsh): safety factor per load case, heat maps, pocket candidates and move-material suggestions by lever, stress-band layers for `view.py --fea` |
| `rear_bar.py` | the solid rear bar's drilling drawing, and the break and fit test pieces |
| `trials/rear_bar/` | how the rear bar design was chosen (#129): options, hand calculations, results of the test design |
| `weight_estimate.py` | weight and balance estimate of a build (printed parts per print profile, hardware, 1827F rifle parts with sources), IBU 3.5 kg check; `weight.md` / `weight.json`, `"weight"` in the builder's job status |
| `strength_zones.yaml`, `strength_zones.py` | the one list of zones that print with denser infill, for the print files, the strength check, the weight estimate and the guide |
| `print_export.py`, `render.py`, `view.py`, `auto_export.py` | print files, views, local viewer, drive export |
| `disclaimer.py` | academic-use banner for generated READMEs and BUILD.md; copies `DISCLAIMER.md` (repo root) into `print/`, drive exports and builder exports |
| `make_param_table.py` -> `PARAMETERS.md` | parameter table from the registry |

Design constraints every change and review is checked against: [DESIGN_CONSTRAINTS.md](DESIGN_CONSTRAINTS.md).

## What it builds

- **main_body** (heart): main body minus cradle pocket, plus the 1827F action cradle and the Option C beam sockets,
  side screws, T-nut screw and cap grooves; the lower unit is fused in only for oc8 (as built).
- **grip_guard** + **standing_block** (Darren 2026-12-11, current builds): the lower unit printed apart.
  The grip keeps its original shape (glove room); a small sweep at its back runs into a rear tab under the wrist
  (`heart.grip_back_tab`, `lu_rt_*`, Darren 2026-12-11 22:22) and the grip guard's top plugs
  `lu_pk_d` into a pocket in the main body (`heart.countersink`: plan of the part where it meets the body, carried up
  to a flat roof; prints upside down on that face). Front: a hooked tab on the leg in a slot by the magazine well
  (`lu_tab_*`); hook it in and swing the grip up. Rear: DIN 7984 M5 x 12 up from a capped counterbore in the rear
  tab into the rear bar (`lu_rs_*`). The rear bedding bolt's washer hole is filled by a printed plug
  (in `bolt_caps`, `lu_bp_gap`). The trigger opening is the factory X -31 to 27 with its normal rounded shape. The
  standing block splits from the guard on the mount line and a seam 30 deg off vertical from the leg's foot (no
  sliver), slides on a 45 degree dovetail (`lu_dv_*`) and is locked by a DIN 7984 M5 x 20 up from a capped recess in
  its underside into a DIN 562 square nut that slides into the mount from its rear face (`lu_ss_*`, `lu_lk_skin`,
  Darren 2026-12-12). The finger dip is a round dish in the block top (`blk_dip_sx`, `blk_dip_edge_r`), a semicircle
  seen from the front. The front's print bevel stays (Darren 2026-12-11).
  `heart.build(split=True)` + `parts.lower_joint()` / `standing_block_split()`.
- **forestock**: front region, belly, barrel channel, mag pad with 4 slots, harness boss and T-slot, beam channel,
  hand stop nest, IBU marking deboss, Option D recessed panels (face side + nose).
- **Solid rear bar** (Darren 2026-12-30, design revision r69, `design_params.SOLID_BAR`): a drilled and tapped 20 x 20 bar in place of the
  slotted rear beam, the rear joint at X -155, a deeper root on the bottom hook. `SOLID_BAR=0 python3 stock.py --out out/r68` builds r68
  to compare; `rear_bar.py` writes the drilling drawing and two test prints to `out/b1/rear_bar/`.
- **Build style D** (Darren 2026-12-14, design revision r67): topology-led recessed panels (`design_params.OPTION_D_PANELS`,
  `parts.option_d_panels`): forestock face side and nose 10 mm deep; main body both sides (2026-12-14, r68) from X 201 back to X -88, 4 mm deep
  from X 50 forward (the IBU sticker sits on that flat floor) easing to 1.5 mm at the rear end, 45 degree top wall. `OPTION_D=0` builds the previous style (r66).
- **hand_stop**: fused into the forestock (oc8) or printed separately with its key (PR 55 D4).
- **rear_stock**: blank, hook taper, graded joint round, flange, bungee slot, recessed side panel (teardrop windows with `rear_window_type` 1), spare rounds, strap
  hole, beam channel, R1 to R3 screws.
- **bungee_clamp**, **bolt_caps**, and hardware (beams, T-nuts, screws, bought parts) under `hardware/`.
- **Action template** (`action_template.py`, Darren 2026-12-12): the main body and forestock are built generic; the
  action's template cuts every action and barrel cavity (cradle pocket, openings, pillars, counterbores, magazine
  flare, cradle, trigger slot in the guard, bolt-notch S-curve, barrel channel), names its anchor points and the
  keep-solid zones round the action. Picked by `action_type` (1 = Anschütz 1827F; Izhmash waits on measurements).
- **fit/fit_cradle** (test print, not part of the stock or its assembly): the quick-print fit cradle from the
  template, with printed pins for the bedding bolt holes and a printed recoil bar. Printed in PLA, rim up.
  Viewing windows in the trigger pocket's walls (2026-12-13) show where the trigger group touches.
- **fit/test_harness, fit/test_bungee** (test prints, Darren 2026-12-14): slices of the finished forestock (harness
  boss) and rear stock (bungee clamp) at `tp_*`, cut square across the bore so they print upright like their parts
  (`parts.test_prints`; PRINT_GUIDE "Harness and bungee test prints").

Parameters: `stock_params_eval.py` evaluates the `stock_params.py` registry with the `design_params.py` rows laid
over it. Edit design dimensions in `design_params.py`.

## Run

```
pip install -e ../../..                       # repo root: build123d, trimesh, manifold3d, shapely, ...
python3 stock.py --as-built --out out/oc8      # ~4.5 min, reproduces the oc8 reference
python3 stock.py --out out/b1                  # ~4.8 min, design_params.py today
python3 invariants.py --export out/b1 --report out/b1/invariants.md
python3 -m pytest -q                           # params, invariants (on out/b1), committed STEP checks
python3 compare_exports.py out/b1 out/b1-new   # refactors: same geometry, part by part
python3 verify.py --ours out/oc8 --ref ../exports/oc8 --report out/oc8/verify.md
python3 render.py out/b1 --stock               # views/10..15, whole stock, one colour per part
python3 render.py out/b1 --image               # render/stock_iso_left.png + _right.png, shaded image (on demand)
python3 render.py out/b1 --image --all         # every view: left, right, top, bottom, front, back, iso left/right
```

### Build for an athlete (stock builder)

**From the fit app (Darren's Mac).** Install the builder service once; it starts at login:

```
.venv/bin/python designs/biathlon-stock/b123d/builder_service.py --install-service
.venv/bin/python designs/biathlon-stock/b123d/view.py --install-service     # again, so the viewer can pin builds
```

The fit app's review step then shows **Build my stock** (only on a Mac where the service answers, so clients never
see it): it posts the record to http://127.0.0.1:3940, shows each step with a progress bar, then the result in plain
words, with Open the viewer, Open folder, Render images (`render.py --image --all`) and Export to drive (a build that
passes every check only; `/Volumes/Darren_Ditto_Ext/3D Print Exports/athletes/<serial>_<name>/`: front, mid, butt,
handstop, grip, block, clamp, caps as .3mf + .stl + .step, BUILD.md, the fit record, print guide, renders). The service
builds from its own clone at origin/main, updated before each build, into `~/Documents/Biathlon Stock Builds/`.
The finished build is pinned on the viewer until a newer committed design build or `view.py --unpin`.
`builder_service.py --status` says whether it answers; log in `~/Library/Application Support/BiathlonStockBuilder`.

**From the command line** (same build, any checkout, about 4 to 8 min):

```
.venv/bin/python designs/biathlon-stock/b123d/build_athlete.py ~/Downloads/biathlon-fit-<athlete>-<date>.json
```

Everything fitted comes from the record: the measurements (the record wins over the prototype rows in
design_params.py, e.g. `m_AA`), handedness and bolt side, and the choices standing block (`slab` / `palm_saddle`),
butt (`fork` / `skeleton`, fit app 1.5), sling (`larsen` / `anschutz`) and mag side (`left` / `right`), read from
`cad_parameters.<name>.value` or `rifle.<name>`; a choice the record leaves out keeps the design_params.py default
and `BUILD.md` says so. Name and club for the marking come from `client.name` / `client.club_nation`
(design_params.py `MARKING` only if those are empty).

**Fit range (2026-12-12).** The layout is locked (beams, forestock length, rear joint, butt), so it takes only part
of the fit app's range. Before building, `fit_range.py` checks the record against every `chk_*` margin the
reference athlete passes; a measurement outside stops the build at once (exit 3) with the measurement, the range
that works with the other measurements, and the limit. At the reference athlete: length of pull 349 to 369,
cheek-to-eye 17 to 51, hand stop 345 to 363, front harness 387 to 411 (its far end moves with the hand stop: the harness boss ends 2 mm before the forend rises to the nose), hand breadth 55 to 85, grip diameter 33 to 46 mm
(`python3 fit_range.py --envelope`). `sweep.py --run` builds the range's ends and corners, both hands, into
`out/sweep/` (`SWEEP.md`); every in-range case must pass every check.

It writes `out/athletes/<serial>/` (local, not committed; `--out-root` elsewhere): the build, `invariants.md`,
`print/` (3MF + STL + STEP per part in print orientation, plate images), `overhangs.md`, `slivers.md`, `clashes.md`,
`review/thin_spots.*`, the record as `fit.json`, `status.json` and `BUILD.md`: what failed in plain words, the
athlete, every choice and where it came from, the record's warnings and each check as PASS or FAIL. The serial
hashes every parameter, name, club and revision, so the same record reuses its folder (`--force` rebuilds). Then
it shows the build in the viewer and opens `print/` in Finder (`--no-view` skips both). Exit code 0 only when every
check passes. Same build in steps: `stock.py --fit FILE --out DIR`.

Known limit (phase 2, not done yet): the overhang and sliver baselines list the accepted spots of the committed
design build, so an athlete whose sizes move those spots fails the gates until the range sweep sets them per
feature, and the fit app's limits are not yet set to what builds cleanly.

### Viewing locally (browser)

The viewer shows the newest **committed** build at http://127.0.0.1:3939/viewer (OCP CAD Viewer: tree to hide
parts, measure, clip, explode). Install its service once, from the repo root:

```
.venv/bin/python designs/biathlon-stock/b123d/view.py --install-service
```

It starts at login. Every minute it checks GitHub for the newest commit on any branch that changed an
`out/<build>/stock_assembly.step` (the frozen `oc8` reference only if nothing else did), loads it, and shows it on
every page load or refresh. It uses its own Python env and blobless clone in
`~/Library/Application Support/BiathlonStockViewer` (log: `service.log`), so it never touches your checkout.
`view.py --status` says what it is showing; `view.py --uninstall-service` removes it.

The print-file export to the drive is **by command only** (Darren 2026-12-12); the service never exports. After a
PR that changes the design is merged, Claude asks whether to export it. On a yes, with the drive mounted:

```
.venv/bin/python designs/biathlon-stock/b123d/auto_export.py              # newest build on origin/main
.venv/bin/python designs/biathlon-stock/b123d/auto_export.py --dry-run    # which version and commit it would write
```

It first makes the full render of that build (`render.py --image --all`, about 2 min), then writes
`/Volumes/Darren_Ditto_Ext/3D Print Exports/biathlon_stock_v1_<PR>_<issue>/` with `front`, `mid`, `butt`,
`handstop`, `grip`, `block`, `clamp`, `caps` (.3mf in print orientation on the plate; .stl in the same orientation,
centred for float32 precision; .step, the exact solid in the same orientation and place), `render_<view>.png` (left, right, top, bottom, front, back, iso_left, iso_right),
the print-orientation images, `print_guide.md`, `print_orientations.md` and `version.json`. PR is the highest pull
request with a commit in the build, issue the highest GitHub issue those PRs or the build's commits reference (#N).
An older export of the same version moves to `Superseded/`. Options: `--ref`, `--build`, `--force`, `--no-render`.

So a design change reaches the viewer when its rebuilt exports are committed and pushed (HANDOFF.md, step 6), and
the drive only when Darren says yes to the export (HANDOFF.md, step 10).
To look at an uncommitted local build once: `view.py [build]` or `view.py --build b1` (rebuilds, ~5 min); the next
refresh or commit brings the committed build back. View only: change the code and rebuild.

### Printing

```
python3 stock.py --out out/b1          # build (skip if out/b1 is current)
python3 print_export.py out/b1         # -> out/b1/print/<part>.3mf (+ .stl, .step), print/README.md
```

Each part is turned into its print orientation (Option C print guide: main body bottom down, Darren 2026-12-14; forestock and rear
stock upright on the joint face; grip guard upside down on its stock face; standing block on its front face; small parts flat, least overhang), centred on the H2S plate with z = 0 at the
bottom. Open the .3mf files in Bambu Studio and **do not auto-orient**. Each part is also written as `print/<part>.step`, the exact
CAD solid moved into the same orientation and place (print_export checks it lands on the mesh's bounds). The main body, forestock and rear
stock .3mf also hold their strength zones (`strength_zones.yaml`): open those with File > Open Project, because an import drops
the zones' settings, and a .step or .stl has none. Bambu Studio imports STEP (File > Import) and meshes it itself, so curves can come out smoother than the STL: lower the
linear and angle deflection in its STEP import dialog for finer curves. Also no auto-orient. `print/README.md` lists orientation, size,
material and overhang area per part. Presets: `printer/profiles/` (printloop) and the stock presets from PR 5;
supports only where the print guide says (main body: under the wrist and on the bottom edge rounds, plus hidden support in the sockets, inlet and grip guard pocket; grip guard: inside the trigger opening). Support marks are fine on hidden faces; visible faces must print clean (Darren 2026-12-11).

Printability gate: `python3 overhang_check.py out/b1 --report out/b1/overhangs.md` finds every down-facing region
flatter than 45 deg in each part's print orientation and fails on any region not in `overhang_baseline.json`
(known, accepted regions from PR 60 with their reason). Flat regions up to 10 mm across with walls or upward
faces on every side pass as short bridges, and regions within 1.5 mm of the plate (bottom-edge rounds) are
ignored. Regions facing other material within 40 mm (hidden faces) pass too. Run it after `print_export.py` on every change.
Sliver gate (Darren 2026-12-12 rule: never make thin slivers): `python3 sliver_check.py out/b1 --report
out/b1/slivers.md` flags walls under 0.8 mm that form a blade (wider than 1.2 mm, over 4 mm2) and fails on any not in
`sliver_baseline.json` (the regions that predate the rule are listed there for review).
Action gate (template phase 2): `python3 clash_check.py out/b1 --report out/b1/clashes.md` checks the template's
keep-solid zones are solid main body, that no printed part, beam or bought part enters the action's envelope (the
magazine must drop free, the barrel floats by `brl_float_min`), and that no two bodies overlap (accepted overlaps in
`clash_baseline.json`). Left/right gate: build the same athlete right-handed (`stock.py --export samples/right-hand --out out/rh`) and run
`python3 lr_check.py out/b1 out/rh`: every part must be the mirror image, except the marking text.

### Viewing in another CAD app

Each build writes `stock_assembly.step`: one named, coloured component per printed part, plus the beams and the
bought hardware. Any CAD app that opens STEP (Fusion included) can inspect, measure or section it. It is view only:
never model in it, change the code and rebuild. Print from the per-part STEP/STL files.

Each output folder has a STEP and STL per part, `hardware/`, `params.json` (same shape as the oc8 reference export,
so `invariants.py` reads either) and `build_report.json` (validity, timing, every simplified round).

## Verification

### oc8 as built vs Fusion oc8 (out/oc8/verify.md)

Distance from each Fusion STL vertex (on Fusion's exact surface) to the build123d surface.

| Part | Volume build123d / Fusion (cm³) | Median (mm) | Within 0.02 mm | Max (mm) | Where the max is |
|---|---|---|---|---|---|
| main_body | 890.63 / 889.70 | 0.0003 | 86.5 % | 1.41 | cosmetic rounds below |
| forestock | 554.95 / 556.69 | 0.0006 | 85.7 % | 2.46 | belly facet end at the nose |
| rear_stock | 454.11 / 451.48 | 0.0003 | 82.4 % | 2.32 | flange and plate edge rounds |
| bungee_clamp | 2.31 / 2.31 | 0.0000 | 100 % | 0.000 | |
| bolt_caps | 1.69 / 1.69 | 0.0002 | 100 % | 0.000 | |

Hardware: 40 of 40 bodies match to 0.006 mm. Every measured action feature (bed, bolt bores 85.1 c-c,
counterbores, mag well, trigger pocket, notch, key seat, pin, beam sockets) is within 0.002 mm (out/oc8/fidelity.md).
**Invariants: 100 of 100 pass** on the whole build123d oc8 export.

### Current design r66 (PR 54 + PR 55)

**Invariants: 105 of 105** (out/b1/invariants.md, 2026-12-11 simplified grip guard; earlier 2026-12-10: bedding-bolt washer shoulders, grip 18 mm forward,
block finger dip under the mag release, see HANDOFF "Decided"). PR 55's D3 lip chamfer thinned the T-slot lips under the rear
4 mm of the harness block and failed `harness-lips` (93 % solid); Darren dropped it (2026-12-10), the lip end prints
as a 1.6 mm bridge. Compared with oc8, the parts differ only where PR 54/55 changed something: grip
scallop start (X 73), block ramp 15, release scoop, 0.2 mm socket roof gaps, 45° beam-channel end roofs, mag pad
and harness boss ramps, separate hand stop with key, recessed side panel on both faces, 12.5 mm web (replaces the teardrop fork windows, Darren 2026-12-12), hook fall 35 (out/b1/diff_vs_oc8.md).

## Simplified rounds and known differences (cosmetic only)

Heart:

OCCT could not make some Fusion fillets; they were reduced or left square (listed in build_report.json):

- Guard-to-block sweep round r4: left square (up to 1.2 mm off, X 0..45 under the guard).
- Guard outer round r4: 13 edges at r2.
- Grip scallop end rounds r3 (X 35 and 148, both sides): left square (0.8 mm).
- Bolt-handle notch front corner r3 (cradle, Z -21): left square (1.4 mm).
- Safety-lever notch corner r2: one edge at r1 (0.6 mm).
- Trigger slot corners: rounded in the slot's own outline since card A (2026-12-13), no fillet left square.


Forestock and rear stock (oc8 vs Fusion):

- Forestock belly chamfer ends differently at the nose (up to 2.5 mm, X 450..495): OCCT chains the chamfer round
  the nose, so it is cut before the nose corners are rounded.
- Marking text: LiberationSans Bold instead of Fusion's font (letters up to 0.6 mm apart).
- Rear stock: 6 of 14 rear rounds and 2 strut rounds left square round the flange junction (X -375..-345).
- One harness-mouth spot 1.3 mm at X ~371.

