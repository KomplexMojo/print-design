# Biathlon stock in build123d (source of truth)

> **Academic use only. Any real use is at your own risk.** This stock design has not been tested, certified or approved for use on a real rifle. A printed stock can crack, break or come loose, which could injure people and damage an action and barrel worth around US$6,000. No warranty of any kind, no liability, not legal advice. Read [DISCLAIMER.md](../../../DISCLAIMER.md) before printing, fitting or shooting.

Since 2026-12-10 (Darren) this is **the** build of the stock: every printed part and all hardware of the Option C
stock. Everything the build needs lives in this folder; the old Fusion 360 build was removed on 2026-12-12 (it is in
git history). Its oc8 export (`../exports/oc8`) stays as the accuracy reference and the reference athlete's fit
inputs. Workflow and per-change checklist: [HANDOFF.md](HANDOFF.md). Design history:
[DESIGN_HISTORY.md](DESIGN_HISTORY.md). Constraints every change and review is checked against:
[DESIGN_CONSTRAINTS.md](DESIGN_CONSTRAINTS.md). Printing: [PRINT_GUIDE.md](PRINT_GUIDE.md).

**Current design: r70** (r69 with the front bar and the ribs around it as on Darren's T-slot drawing; r69 is r68 with a solid rear bar and a deeper bottom hook). `out/b1` is its committed build; its invariants report
says **112 of 112 pass** ([out/b1/invariants.md](out/b1/invariants.md)).

## Contents

- [Quick start](#quick-start)
- [Glossary](#glossary)
- [Files](#files)
- [What it builds](#what-it-builds)
- [Run](#run)
  - [Build for an athlete (stock builder)](#build-for-an-athlete-stock-builder)
  - [Viewing locally (browser)](#viewing-locally-browser)
  - [Drive export](#drive-export)
  - [Printing and the gates](#printing-and-the-gates)
  - [Viewing in another CAD app](#viewing-in-another-cad-app)
- [Verification](#verification)
- [Simplified rounds and known differences (cosmetic only)](#simplified-rounds-and-known-differences-cosmetic-only)

## Quick start

Requirements: Python 3.11 or newer (the repo's `pyproject.toml`), and macOS for the viewer and builder services
(they install as login items). Building, the checks and the print export run on any OS. The FEA check also needs
CalculiX and Gmsh.

**Every command in this README runs from this folder (`designs/biathlon-stock/b123d/`) with the repo's virtualenv
active**, so `python3` is the venv's Python. The services record that interpreter when you install them.

```
cd designs/biathlon-stock/b123d
python3 -m venv ../../../.venv && source ../../../.venv/bin/activate   # once; later just `source`
pip install -e ../../..                        # repo root: build123d, trimesh, manifold3d, shapely, ...
python3 stock.py --out out/b1                  # ~4.8 min: the current design
python3 invariants.py --export out/b1 --report out/b1/invariants.md
python3 -m pytest -q
python3 view.py b1                             # look at it once in the browser viewer
```

To change the design, follow the per-change checklist in
[HANDOFF.md, "How to change and check"](HANDOFF.md#how-to-change-and-check).

## Glossary

| Term | Meaning |
|---|---|
| **oc8** | The last Fusion 360 build, frozen on 2026-12-10. Its export in `../exports/oc8` is the accuracy reference, and its athlete (Darren) is the reference athlete whose fit inputs `stock.py` uses by default. |
| **Option C** | The stock's layout: main body, forestock and rear stock joined on 20 × 20 mm aluminium beams (backbone), fixed with M5 screws: into T-nuts in the slotted front beam, into tapped holes in the solid rear bar (since r69). |
| **Option D**, **build style D** | Recessed panels on the forestock and main body (design revision r67, main body r68). `OPTION_D=0` builds the earlier style (r66). |
| **heart** | The main body around the action (`heart.py`): cradle, beam sockets and the lower unit (grip guard and standing block). |
| **lower unit** | Grip guard plus standing block, under the main body. |
| **1827F** | The Anschütz 1827 Fortner action. Its action and barrel interfaces are fixed and must fit exactly. |
| **IBU** | International Biathlon Union. Its rules set the weight, depth and marking checks (`chk_*` and IBU rows in `stock_params.py`). |
| **r-numbers** (r66 to r70) | Design revisions, written into each build's serial (`stock.py --revision`, default r70; r68's layout with `SOLID_BAR=0`). |
| **PR N**, **card A**, **D3/D4** | Pull requests in this repo, and Darren's decision cards and design items they came from. HANDOFF.md "Decided" has each. |
| **`m_*`, `r_*`, `chk_*`, `lu_*`, `blk_*`, `tp_*`** | Parameter-name prefixes: measurements, fitted rows, check margins (mm, negative = broken), lower unit, standing block, test prints. See [PARAMETERS.md](PARAMETERS.md). |
| **X, Y, Z** | Design frame: X forward along the bore (0 at the trigger), Y up, Z to the shooter's right. |

## Files

| File | What it is |
|---|---|
| **Build** | |
| `stock.py` | the build: every part + hardware, `--out out/<tag>` |
| `build.py` | builds the heart (main body) alone, STEP + STL + build report |
| `build_athlete.py` | stock builder: one command from a fit record to a checked build, print files and `BUILD.md` |
| `builder_service.py` | local web service on port 3940 behind the fit app's "Build my stock" button (Mac) |
| **Parameters** | |
| `design_params.py` | design parameter rows (`DEMO_PARAMS`), variant presets (block, butt, sling), marking |
| `stock_params.py` | fit registry: fit record -> `m_*`/`r_*` rows, action presets, IBU checks, serial |
| `stock_params_eval.py` | evaluates the registry + design rows for a build (`from_export`, `from_fit`) |
| `make_param_table.py` -> [PARAMETERS.md](PARAMETERS.md) | parameter table from the registry |
| `fit_range.py` | checks a fit record against the design's fit range before building; `--envelope` prints the range |
| **Geometry** | |
| `heart.py`, `parts.py`, `ops.py`, `kernel.py` | geometry: main body; other parts; OCCT helpers and rounds |
| `outline.py`, `sections.py` | side-outline and beam-section expression strings |
| `action_template.py` | action + barrel template: cavities, anchors, keep-solid zones, envelope, barrel profile, fit cradle |
| **Gates and checks** | |
| `invariants.py` + `invariants.yaml` | locked design invariants (gate) |
| `overhang_check.py` + `overhang_baseline.json` | printability gate: overhangs flatter than 45° |
| `sliver_check.py` + `sliver_baseline.json` | printability gate: thin blade walls |
| `sliver_review.py` | review aid for the sliver gate: contact sheet, marker STEP and list in `<build>/review/thin_spots.*` |
| `follow.py` | lets the overhang and sliver baselines follow an athlete's fitted sizes and handedness |
| `clash_check.py` | action gate: keep-solid zones solid, nothing in the action's envelope (receiver, bolt travel, trigger, magazine and its drop path, floating barrel), no overlapping bodies. Accepted overlaps would go in `clash_baseline.json`; there are none, so the file does not exist. |
| `lr_check.py` + `lr_baseline.json` | left/right gate: a right-handed build is the mirror image of the left-handed one (marking text and listed residuals excepted) |
| `sweep.py` | range sweep: builds the fit range's ends and corners, both hands, through every gate (`out/sweep/SWEEP.md`) |
| `fea_check.py` + `fea_cases.yaml` | advisory FEA strength check (CalculiX + Gmsh): safety factor per load case, heat maps, pocket candidates and move-material suggestions by lever, stress-band layers for `view.py --fea` |
| `rear_bar.py` | the solid rear bar's drilling drawing, and the break and fit test pieces |
| `trials/rear_bar/` | how the rear bar design was chosen (#129): options, hand calculations, results of the test design |
| `weight_estimate.py` | weight and balance estimate (printed parts per print profile, hardware, 1827F rifle parts with sources), IBU 3.5 kg check; `weight.md` / `weight.json`, `"weight"` in the builder's job status |
| `strength_zones.yaml`, `strength_zones.py` | the one list of zones that print with denser infill, for the print files, the strength check, the weight estimate and the guide |
| **Accuracy against Fusion oc8** | |
| `compare_exports.py` | same-geometry check between two builds, part by part (refactors) |
| `verify.py`, `devtool.py` | part-by-part deviation of a build from a reference export |
| `fidelity.py` | main body against the Fusion export, feature by feature (`out/oc8/fidelity.md`) |
| **Output** | |
| `print_export.py`, `render.py`, `view.py`, `auto_export.py` | print files, views, local viewer, drive export |
| `disclaimer.py` | academic-use banner for generated READMEs and BUILD.md; copies `DISCLAIMER.md` (repo root) into `print/`, drive exports and builder exports |
| **Tests** | |
| `test_*.py` | pytest suite: parameters, invariants (on `out/b1`), action template, builder service, FEA, fit-range sweep, viewer, weight |
| `samples/` | a sample fit record and the right-handed fit inputs the left/right gate builds from |

## What it builds

- **main_body** (heart): main body minus cradle pocket, plus the 1827F action cradle and the Option C beam sockets,
  side screws, T-nut screw and cap grooves. The lower unit is fused in only for oc8 (as built).
- **grip_guard** + **standing_block** (Darren 2026-12-11, current builds): the lower unit printed apart.
  Built by `heart.build(split=True)` + `parts.lower_joint()` / `standing_block_split()`.
  - *Grip:* keeps its original shape (glove room). A small sweep at its back runs into a rear tab under the wrist
    (`heart.grip_back_tab`, `lu_rt_*`). The trigger opening is the factory X -31 to 27 with its normal rounded shape.
  - *Joint to the main body:* the grip guard's top plugs `lu_pk_d` into a pocket in the main body
    (`heart.countersink`: the part's plan where it meets the body, carried up to a flat roof). The guard prints
    upside down on that face.
  - *Front fixing:* a hooked tab on the leg sits in a slot by the magazine well (`lu_tab_*`). Hook it in and swing
    the grip up.
  - *Rear fixing:* a DIN 7984 M5 × 12 goes up from a capped counterbore in the rear tab into the tapped rear bar
    (`lu_rs_*`). The rear bedding bolt's washer hole is filled by a printed plug (in `bolt_caps`, `lu_bp_gap`).
  - *Standing block:* splits from the guard on the mount line and a seam 30° off vertical from the leg's foot (no
    sliver). It slides on a 45° dovetail (`lu_dv_*`) and is locked by a DIN 7984 M5 × 20 going up from a capped
    recess in its underside into a DIN 562 square nut that slides into the mount from its rear face (`lu_ss_*`,
    `lu_lk_skin`, Darren 2026-12-12). The finger dip is a round dish in the block top (`blk_dip_sx`,
    `blk_dip_edge_r`), a semicircle seen from the front. The front's print bevel stays.
- **forestock**: front region, belly, barrel channel, mag pad with 4 slots, harness boss and T-slot, beam channel,
  hand stop nest, IBU marking deboss, build style D recessed panels (face side + nose).
- **Solid rear bar** (Darren 2026-12-30, design revision r69, `design_params.SOLID_BAR`): a drilled and tapped 20 x 20 bar in place of the
  slotted rear beam, the rear joint at X -155, a deeper root on the bottom hook. `SOLID_BAR=0 python3 stock.py --out out/r68` builds r68
  to compare; `rear_bar.py` writes the drilling drawing and two test prints to `out/b1/rear_bar/`.
- **Build style D** (Darren 2026-12-14, r67): topology-led recessed panels (`design_params.OPTION_D_PANELS`,
  `parts.option_d_panels`). Forestock face side and nose 10 mm deep. Main body both sides (r68) from X 201 back to
  X -88, 4 mm deep from X 50 forward (the IBU sticker sits on that flat floor) easing to 1.5 mm at the rear end,
  45° top wall. `OPTION_D=0` builds the previous style (r66).
- **hand_stop**: fused into the forestock (oc8) or printed separately with its key (PR 55 D4).
- **rear_stock**: blank, hook taper, graded joint round, flange, bungee slot, recessed side panel (teardrop windows
  with `rear_window_type` 1), spare rounds, strap hole, beam channel, R1 to R3 screws.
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

From this folder, venv active (see [Quick start](#quick-start)):

```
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
python3 builder_service.py --install-service
python3 view.py --install-service              # again, so the viewer can pin builds
```

The fit app's review step then shows **Build my stock** (only on a Mac where the service answers, so clients never
see it). It posts the record to http://127.0.0.1:3940, shows each step with a progress bar, then the result in plain
words, with Open the viewer, Open folder, Render images (`render.py --image --all`) and Export to drive (only for a
build that passes every check). The export goes to
`/Volumes/Darren_Ditto_Ext/3D Print Exports/athletes/<serial>_<name>/`: front, mid, butt, handstop, grip, block,
clamp, caps as .3mf + .stl + .step, BUILD.md, the fit record, print guide, renders.

The service builds from its own clone at origin/main, updated before each build, into
`~/Documents/Biathlon Stock Builds/`. The finished build is pinned on the viewer until a newer committed design build
or `view.py --unpin`. `builder_service.py --status` says whether it answers; its log is in
`~/Library/Application Support/BiathlonStockBuilder`.

**From the command line** (same build, any checkout, about 4 to 8 min):

```
python3 build_athlete.py ~/Downloads/biathlon-fit-<athlete>-<date>.json
```

Everything fitted comes from the record:

- the measurements (the record wins over the prototype rows in design_params.py, e.g. `m_AA`);
- handedness and bolt side;
- the choices standing block (`slab` / `palm_saddle`), butt (`fork` / `skeleton`, fit app 1.5), sling
  (`larsen` / `anschutz`) and mag side (`left` / `right`), read from `cad_parameters.<name>.value` or
  `rifle.<name>`. A choice the record leaves out keeps the design_params.py default, and `BUILD.md` says so;
- name and club for the marking, from `client.name` / `client.club_nation` (design_params.py `MARKING` only if those
  are empty).

**Fit range (2026-12-12).** The layout is locked (beams, forestock length, rear joint, butt), so it takes only part
of the fit app's range. Before building, `fit_range.py` checks the record against every `chk_*` margin the
reference athlete passes. A measurement outside stops the build at once (exit 3) with the measurement, the range
that works with the other measurements, and the limit. At the reference athlete
(`python3 fit_range.py --envelope`):

| Measurement | Range (mm) |
|---|---|
| length of pull | 349 to 369 |
| cheek-to-eye | 17 to 51 |
| hand stop | 345 to 363 |
| front harness | 387 to 411 (its far end moves with the hand stop: the harness boss ends 2 mm before the forend rises to the nose) |
| hand breadth | 55 to 85 |
| grip diameter | 33 to 46 |

`sweep.py --run` builds the range's ends and corners, both hands, into `out/sweep/` (`SWEEP.md`); every in-range
case must pass every check.

`build_athlete.py` writes `out/athletes/<serial>/` (local, not committed; `--out-root` elsewhere): the build,
`invariants.md`, `print/` (3MF + STL + STEP per part in print orientation, plate images), `overhangs.md`, `slivers.md`,
`clashes.md`, `review/thin_spots.*`, the record as `fit.json`, `status.json` and `BUILD.md` (what failed in plain
words, the athlete, every choice and where it came from, the record's warnings and each check as PASS or FAIL). The
serial hashes every parameter, name, club and revision, so the same record reuses its folder (`--force` rebuilds).
Then it shows the build in the viewer and opens `print/` in Finder (`--no-view` skips both). Exit code 0 only when
every check passes. Same build in steps: `stock.py --fit FILE --out DIR`.

Known limit (phase 2, not done yet): the overhang and sliver baselines list the accepted spots of the committed
design build. `follow.py` moves them with the athlete's sizes and handedness, but an athlete whose sizes change a
spot's shape still fails the gates until the range sweep sets them per feature, and the fit app's limits are not yet
set to what builds cleanly.

### Viewing locally (browser)

The viewer shows the newest **committed** build at http://127.0.0.1:3939/viewer (OCP CAD Viewer: tree to hide
parts, measure, clip, explode). Install its service once:

```
python3 view.py --install-service
```

It starts at login. Every minute it checks GitHub for the newest commit on any branch that changed an
`out/<build>/stock_assembly.step` (the frozen `oc8` reference only if nothing else did), loads it, and shows it on
every page load or refresh. It uses its own Python env and blobless clone in
`~/Library/Application Support/BiathlonStockViewer` (log: `service.log`), so it never touches your checkout.
`view.py --status` says what it is showing; `view.py --uninstall-service` removes it.

So a design change reaches the viewer when its rebuilt exports are committed and pushed
([HANDOFF.md step 6](HANDOFF.md#how-to-change-and-check)). To look at an uncommitted local build once:
`view.py [build]`, or `view.py --build b1` to rebuild first (~5 min); the next refresh or commit brings the
committed build back. View only: change the code and rebuild.

### Drive export

The print-file export to the drive is **by command only** (Darren 2026-12-12); the service never exports. After a
PR that changes the design is merged, Claude asks whether to export it
([HANDOFF.md step 10](HANDOFF.md#how-to-change-and-check)). On a yes, with the drive mounted:

```
python3 auto_export.py              # newest build on origin/main
python3 auto_export.py --dry-run    # which version and commit it would write
```

It first makes the full render of that build (`render.py --image --all`, about 2 min), then writes
`/Volumes/Darren_Ditto_Ext/3D Print Exports/biathlon_stock_v1_<PR>_<issue>/` with:

- `front`, `mid`, `butt`, `handstop`, `grip`, `block`, `clamp`, `caps` (.3mf in print orientation on the plate; .stl
  in the same orientation, centred for float32 precision; .step, the exact solid in the same orientation and place);
- `render_<view>.png` (left, right, top, bottom, front, back, iso_left, iso_right) and the print-orientation images;
- `print_guide.md`, `print_orientations.md` and `version.json`.

PR is the highest pull request with a commit in the build; issue is the highest GitHub issue those PRs or the
build's commits reference (#N). An older export of the same version moves to `Superseded/`. Options: `--ref`,
`--build`, `--force`, `--no-render`.

### Printing and the gates

```
python3 stock.py --out out/b1          # build (skip if out/b1 is current)
python3 print_export.py out/b1         # -> out/b1/print/<part>.3mf (+ .stl, .step), print/README.md
```

Each part is turned into its print orientation and centred on the H2S plate with z = 0 at the bottom:

- main body: bottom down (Darren 2026-12-14);
- forestock and rear stock: upright on the joint face;
- grip guard: upside down on its stock face;
- standing block: on its front face;
- small parts: flat, least overhang.

Open the .3mf files in Bambu Studio and **do not auto-orient**. Each part is also written as `print/<part>.step`, the
exact CAD solid moved into the same orientation and place (print_export checks it lands on the mesh's bounds). The
main body, forestock and rear stock .3mf also hold their strength zones (`strength_zones.yaml`): open those with File >
Open Project, because an import drops the zones' settings, and a .step or .stl has none. Bambu
Studio imports STEP (File > Import) and meshes it itself, so curves can come out smoother than the STL:
lower the linear and angle deflection in its STEP import dialog for finer curves. Also no auto-orient.

`print/README.md` lists orientation, size, material
and overhang area per part. Presets: `printer/profiles/` (printloop) and the stock presets from PR 5. Supports only
where [PRINT_GUIDE.md](PRINT_GUIDE.md) says (main body: under the wrist and on the bottom edge rounds, plus hidden
support in the sockets, inlet and grip guard pocket; grip guard: inside the trigger opening). Support marks are fine
on hidden faces; visible faces must print clean (Darren 2026-12-11).

Run every gate after `print_export.py` on every change:

- **Overhang gate:** `python3 overhang_check.py out/b1 --report out/b1/overhangs.md` finds every down-facing region
  flatter than 45° in each part's print orientation and fails on any region not in `overhang_baseline.json` (known,
  accepted regions from PR 60 with their reason). These pass: flat regions up to 10 mm across with walls or upward
  faces on every side (short bridges), regions within 1.5 mm of the plate (bottom-edge rounds), and regions facing
  other material within 40 mm (hidden faces).
- **Sliver gate** (Darren 2026-12-12 rule: never make thin slivers): `python3 sliver_check.py out/b1 --report
  out/b1/slivers.md` flags walls under 0.8 mm that form a blade (wider than 1.2 mm, over 4 mm²) and fails on any not
  in `sliver_baseline.json` (the regions that predate the rule are listed there for review).
  `python3 sliver_review.py out/b1` draws them.
- **Action gate:** `python3 clash_check.py out/b1 --report out/b1/clashes.md` checks that the template's keep-solid
  zones are solid main body, that no printed part, beam or bought part enters the action's envelope (the magazine
  must drop free, the barrel floats by `brl_float_min`), and that no two bodies overlap. Accepted overlaps would be
  listed in `clash_baseline.json`; there are none, so the file does not exist and any overlap fails.
- **Left/right gate:** build the same athlete right-handed (`python3 stock.py --export samples/right-hand --out
  out/rh`) and run `python3 lr_check.py out/b1 out/rh`. Every part must be the mirror image, except the marking text
  and the residuals listed in `lr_baseline.json`.

### Assembly tool set

`python3 tool_set.py out/b1` (issue #89, v1 "Assembly core") writes the printable assembly tools for a build to
`out/b1/tools/`: one T-nut comb (numbered spacer set) per front-beam slot that holds nuts, the beam and pillar cut jigs,
the pillar press drift and bed anvil, and the T-nut alignment pin. Every comb length is read from `params.json`, so
it follows the fit (harness position), the action template and handedness. `test_tool_set.py` checks each train
fills its slot and centres every nut on its screw. See PRINT_GUIDE "Assembly tool set v1".

### Viewing in another CAD app

Each build writes `stock_assembly.step`: one named, coloured component per printed part, plus the beams and the
bought hardware. Any CAD app that opens STEP (Fusion included) can inspect, measure or section it. It is view only:
never model in it, change the code and rebuild. Print from the per-part STEP/STL files.

Each output folder has a STEP and STL per part, `hardware/`, `params.json` (same shape as the oc8 reference export,
so `invariants.py` reads either) and `build_report.json` (validity, timing, every simplified round).

## Verification

### Current design r70 (out/b1)

**Invariants: 112 of 112 pass** ([out/b1/invariants.md](out/b1/invariants.md)). How the current parts differ from
oc8 is in [out/b1/diff_vs_oc8.md](out/b1/diff_vs_oc8.md); each change and its reason is in HANDOFF.md "Decided".

### oc8 as built vs Fusion oc8 (out/oc8/verify.md)

This proves the build123d code reproduces the last Fusion build. Distance from each Fusion STL vertex (on Fusion's
exact surface) to the build123d surface:

| Part | Volume build123d / Fusion (cm³) | Median (mm) | Within 0.02 mm | Max (mm) | Where the max is |
|---|---|---|---|---|---|
| main_body | 890.63 / 889.70 | 0.0003 | 86.5 % | 1.41 | cosmetic rounds below |
| forestock | 554.95 / 556.69 | 0.0006 | 85.7 % | 2.46 | belly facet end at the nose |
| rear_stock | 454.11 / 451.48 | 0.0003 | 82.4 % | 2.32 | flange and plate edge rounds |
| bungee_clamp | 2.31 / 2.31 | 0.0000 | 100 % | 0.000 | |
| bolt_caps | 1.69 / 1.69 | 0.0002 | 100 % | 0.000 | |

Hardware: 40 of 40 bodies match to 0.006 mm. Every measured action feature (bed, bolt bores 85.1 c-c,
counterbores, mag well, trigger pocket, notch, key seat, pin, beam sockets) is within 0.002 mm (out/oc8/fidelity.md).
**Invariants: 100 of 100 pass** on the whole build123d oc8 export (out/oc8/invariants.md).

### History: r66 (PR 54 + PR 55)

At r66, 105 of 105 invariants passed (2026-12-11, simplified grip guard; earlier 2026-12-10: bedding-bolt washer
shoulders, grip 18 mm forward, block finger dip under the mag release). PR 55's D3 lip chamfer thinned the T-slot
lips under the rear 4 mm of the harness block and failed `harness-lips` (93 % solid); Darren dropped it
(2026-12-10), and the lip end prints as a 1.6 mm bridge. r66 differed from oc8 only where PR 54/55 changed
something: grip scallop start (X 73), block ramp 15, release scoop, 0.2 mm socket roof gaps, 45° beam-channel end
roofs, mag pad and harness boss ramps, separate hand stop with key, recessed side panel on both faces, 12.5 mm web
(replaces the teardrop fork windows, Darren 2026-12-12), hook fall 35.

## Simplified rounds and known differences (cosmetic only)

Heart: OCCT could not make some Fusion fillets; they were reduced or left square (listed in build_report.json):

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
