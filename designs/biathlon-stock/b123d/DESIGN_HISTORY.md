# biathlon-stock: fit record → Fusion 360 parametric model

> **History.** This was the Fusion 360 build's README (frozen at oc8 on 2026-12-10, code removed 2026-12-12; it is in
> git history). The design is built in build123d in this folder: see `README.md` and `HANDOFF.md`. The parameter files
> it describes now live here: `stock_params.py` (unchanged) and `design_params.py` (was `stock_build/params.py`).
> Fusion scripts, User Parameters and components named below no longer exist.

Design doc for driving the stock's Fusion 360 model entirely from User Parameters that
are loaded from the fit app's JSON export. Status: proposal plus a working parameter
loader (tested outside Fusion; not yet run inside Fusion, see "Verified so far").

## Recommendation in one paragraph
Load parameters with a **Fusion Python script** (`fusion_load_params.py`) that imports a
stdlib-only core (`stock_params.py`). The same script runs from Fusion's Scripts and
Add-Ins dialog or through the **Autodesk Fusion MCP server** that is already configured in
`.mcp.json`, so the MCP is a way to run the loader, not a separate route. Raw measurements
become `m_*` parameters and the CAD parameters become **Fusion expressions** of them
(`lop = m_AA`, `hook_drop = m_AF - (m_AC + m_AD / 2)`), so a re-measure flows through the
model without re-running anything. Build **one design file** with a skeleton component and three
body components that all read the same design-wide User Parameters. Handle handedness with **signed
lateral offsets** (`face_side = ±1`) instead of a mirror feature. Enforce IBU limits with
**`chk_*` margin parameters plus a geometric check script**. Limits are **flagged, never clamped**, in both
models (Darren, 2026-11-23). **The build123d model and the Fusion model run in parallel**, and neither
replaces the other (Darren, 2026-11-23). Both read the same parameters: `stock_params.py` resolves the
fit JSON once, then hands Fusion its expressions and hands `part.py` the evaluated numbers.

```
biathlon-fit-pwa  ──export──▶  fit-<name>-<date>.json  (schema biathlon-stock-fit 1.x)
                                         │
                         stock_params.py │ validate, map, evaluate, pre-check IBU (flag only)
                                         ▼
                 ordered rows: name · unit · expression · value · comment
                    │                                              │
  fusion_load_params.py (Scripts dialog or MCP)        part_params() / params_from_fit()
                    ▼                                              ▼
  Fusion User Parameters (expressions)              part.py PARAMS overrides (numbers)
  skeleton ─▶ rear_stock · main_body · forestock    build(p) ─▶ rear · main · fore
  check script (geometry)                           ibu_checks(p) + printloop report
                    └──────────── compared by the parity check (§7) ───────────┘
```

## 1. Loading the parameters: options compared

| Option | What it is | Verdict |
|---|---|---|
| **A. Fusion script / add-in** | `fusion_load_params.py`: reads the JSON, creates the missing parameters, then sets every expression in dependency order. Idempotent, never deletes, and skips any parameter whose comment starts with `[manual]`. | **Recommended.** It has full control, validates the record, and can be re-run after every new measurement. Later it can become an add-in with a "Load fit record" button. |
| **B. Autodesk Fusion MCP** | Autodesk's own MCP server, running inside Fusion at `http://127.0.0.1:27182/mcp` (already in `.mcp.json`). Its tools run a Python script in the active design (`fusion_mcp_execute`, featureType `script`, with a `readOnly` mode), search the API docs, take screenshots, undo and redo, and open or save documents. | **Use it as the transport for A.** It has no dedicated parameter tool, so parameters still go through a script. It only works while Fusion is open: during this work the call first timed out and then reported the server as unavailable. It is new, so plan on verifying each step with screenshots and read-back. |
| **C. CSV import** | Fusion's Change Parameters dialog has no file import. Autodesk's *ParameterIO* sample add-in imports and exports `Name,Unit,Expression,Value,Comment` CSV. `python3 stock_params.py fit.json --csv` writes that format. | **Fallback only.** It has no validation, no `[manual]` protection and no ordering guarantee, and it is an extra manual step. |

## 2. Naming and units

| Prefix / form | Meaning | Example |
|---|---|---|
| `m_<letter>` | One raw measurement from the sheet, created only when it has a value | `m_AA`, `m_W` (deg) |
| `r_<field>` | Rifle-detail numbers | `r_barrel_d_action`, `r_spare_mag_count`, `r_weight` (kg) |
| part.py names | Fit, stock, hardware and joint parameters, **same names as `part.py` PARAMS** and the fit app's `cad_parameters`; tuples are split into named scalars | `lop`, `block_height`, `front_tongue_width` |
| `face_side`, `bolt_dir` | Numeric handedness switches (±1) | see §4 |
| `fit_*`, `hole_shrink` | Clearances read from `printer/h2s.yaml` at load time | `fit_snug = 0.15 mm` |
| `ibu_*` | IBU limits | `ibu_depth_max = 140 mm` |
| derived (no prefix) | Shared helper expressions | `face_z`, `cast_z`, `hole_d_bolt`, `mag_holder_end` |
| `chk_*` | Margins that must stay ≥ 0 | `chk_depth_block = ibu_depth_max - block_height` |

Rules:
- The design's default units are mm, and every parameter carries a unit (`mm`, `deg`, `kg`) or
  is unitless (`""`) for counts and switches. Literals always carry their unit (`15 mm`).
- Expressions use only `+ - * /`, parentheses and `PI`. Avoid `^`, `min()` and `max()`:
  the argument separator is locale-dependent, and this subset is also valid Python, so
  `stock_params.py` can evaluate every value and pre-check IBU without Fusion.
- Comments are tagged: `[fit] …` means the loader owns the parameter, and `[manual] …` means
  Darren changed it by hand and the loader leaves it alone. To give a parameter back to the
  loader, delete the `[manual]` tag.
- A measurement or rifle field without a value gets no `m_*` or `r_*` parameter. Its dependants fall back to the
  part.py estimate as a literal and print a warning. Once the value exists, re-running the loader
  switches them back to the expression.

The full mapping, with every JSON field, its Fusion name, unit, expression, sample value and
IBU link, is in **[PARAMETERS.md](PARAMETERS.md)**. It is generated by `make_param_table.py` from the
registry, so it cannot drift.

## 3. Derived and expression parameters
| Parameter | Expression | Source |
|---|---|---|
| `lop` | `m_AA` | current LOP; check against D |
| `buttplate_length`, `buttplate_drop` | `m_AD`, `m_AC` | |
| `buttplate_curve_radius` | `(m_AD / 2) * (m_AD / 2) / (2 * m_E) + m_E / 2` | circle through the plate ends with sagitta E (falls back to the estimate when E < 1 mm) |
| `hook_drop` | `m_AF - (m_AC + m_AD / 2)` | plate bottom to hook contact |
| `hook_reach`, `cheek_to_eye`, `prone_hand_length` | `m_AE`, `m_P`, `m_J` | |
| `grip_circumference` | `PI * m_M` | target girth for the grip section |
| `handstop_position`, `block_position` | `m_AG`, `m_AJ` | |
| `harness_front_position`, `harness_rear_position` | `m_AH`, `-m_AI` | |
| `barrel_d`, `mag_holder_count` | `r_barrel_d_action`, `r_spare_mag_count` | |
| `comb_top` | `sight_line_above_bore - cheek_to_eye` | |
| `mag_holder_end` | `mag_holder_start + count * (spare_mag_t + 2 * fit_snug) + (count + 1) * wall` | |

The values match the fit app's own `cad_parameters` to 0.1 mm (this is tested). Rows the fit app marks
`design_input` (`comb_cast`, `hook_radius`, `grip_length`, `trigger_reach`,
`thumb_rest_height`, `block_height`) stay as estimates until a rule is agreed. Adding a rule
means giving the row an `expr` in `stock_params.py`.

## 4. Handedness without mirroring
A mirror feature would also mirror the hardware: the bolt notch (a right-bolt action in a
left-handed stock), any engraved text (it would read backwards), and later the harness clip
geometry. It also leaves a hidden source body in the timeline. Instead:

- **Two switches.** `face_side` is +1 for a left-handed stock (cheek on +Z, the shooter's right) and -1
  for right-handed. `bolt_dir` is ±1 from the rifle and independent of `face_side`.
- **Side profile is hand-free.** Every XY (side-view) sketch is symmetric about the mid-plane
  and never references a side.
- **Lateral features hang off signed planes.** `face_z = face_side * body_width / 2` and
  `away_z = -face_side * body_width / 2` are offset construction planes. Thumb rest, cheek and
  harness rail sketch on `face_z`, while palm swell and spare-mag holder sketch on `away_z`. Bosses
  extrude `face_side * depth` (outward on the face side) and pockets extrude `-face_side * depth`.
- **Cast** offsets the rear stock's mid-plane by `cast_z = -face_side * comb_cast` and extrudes symmetrically
  by `comb_width`.
- **Hardware** uses `bolt_z = bolt_dir * body_width / 2` and never `face_side`.
- **Text** on a face is sketched on the signed plane with "flip" settings that the loader can drive in
  a later script, because a sketch's reading direction follows the plane normal.
- **Fusion Configurations** (a table with Left and Right rows that sets `face_side` and suppresses features) is the
  escape hatch for any feature that is chiral rather than a sign flip. Use it only if one turns up, and
  check licence availability first.

Must verify in Fusion: negative offset-plane distances and negative extrude distances both
flip direction parametrically. If either does not, use the "To object" extent onto the signed plane instead.

## 5. Components, joints and shared parameters
One design file, `biathlon-stock.f3d`. User Parameters are design-wide, so every component
reads the same set.

- **Origin = the part.py shooting frame.** X runs forward along the bore with 0 at the trigger blade, Y is up with 0 on the bore,
  and Z is the shooter's right. The XY plane is the side profile.
- **`skeleton` component.** It holds no bodies, only the reference geometry:
  - master side-outline sketch, fully dimensioned by parameters (LOP, comb, butt, hook, wrist,
    forend, block, guard), with the bore axis and the sight line
  - split planes `rear_split` and `front_split`, offset from the YZ plane
  - marking-surface rectangle (`marking_start`, `marking_length`, `marking_height`), used by the checks
  - joint profile sketches: the tongue at nominal size, and the socket at `+ 2 * fit_snug` per dimension
- **`rear_stock`, `main_body`, `forestock`.** Each extrudes the shared outline, limited by "From
  object / To object" to its split planes, then adds its own features. Each gets one body, built in shooting
  position. Print orientation is applied at export, not in the model.
- **Joints.** The tongue belongs to the part that carries it (rear tongue on `rear_stock`, front tongue
  on `forestock`, as in r1). The socket in `main_body` is cut from the skeleton's socket sketch, so the
  clearance comes from `fit_snug`, not from an offset of the mating body. Bolt and cross-dowel holes
  use `hole_d_bolt` and `hole_d_dowel` at `cross_dowel_x`.
- **Hardware components.** M6 bolts, cross-dowels, the trigger guard and a magazine placeholder
  are placed by parameter-driven joints, so interference checks and the depth check see them.
- **Assembly.** Rigid as-built joints at the split faces keep the three parts in place. Physical
  properties (with material densities) give part masses for the weight check.
- **Export.** A small script exports each component to STEP and 3MF in print orientation under
  `out/` (next step, not in this PR).

## 6. IBU enforcement
Decided 2026-11-23: **flag only, never clamp**, in both models. A broken limit is reported and
the geometry is still built as specified, so the cause stays visible and is fixed at its source.
Fusion has three layers:
1. **Pre-flight in the loader.** `stock_params.py` evaluates every `chk_*` before anything is
   written to Fusion and prints the broken ones. The CLI exits 1 when any are broken.
2. **Live margins in Fusion.** The `chk_*` parameters recompute on every edit and are visible in Change
   Parameters. After loading, the script reads them back from Fusion and reports any value below zero. Fusion
   cannot refuse a value, which is why layer 3 exists.
3. **Geometric check script**, like ammo-tray's `check_brick_box.py`. It measures the real bodies,
   including hardware components:
   - lowest point below the bore ≤ 140 mm (MC 3.1.6.4 a)
   - rear-stock thickness in the comb zone ≤ 40 mm (b)
   - a planar face ≥ 40 mm high on both sides from 150 mm ahead of the trigger, with no hole, joint line or bolt head in it (l)
   - each part's bounding box fits the plate with 5 mm margins
   - assembled mass, including the action and barrel components, ≥ 3.5 kg (i)

In build123d, `part.py`'s `ibu_checks(p)` and the loader's `chk_*` pre-flight print the same
flags, and `build()` keeps building. Neither model may add `min()` or `max()` caps on a limited parameter.

Parameters that can break a rule are tagged in the `IBU` column of PARAMETERS.md.

## 7. build123d and Fusion in parallel
Decided 2026-11-23: both models are kept, and neither replaces the other.

**One parameter source.** `stock_params.py` is the only place where a fit-JSON field becomes a
parameter, a formula or a default. Each model consumes it differently:
| | Fusion | build123d (`part.py`) |
|---|---|---|
| Entry point | `fusion_load_params.py` | `params_from_fit(path, PARAMS)` → overrides |
| Form | Expressions (`lop = m_AA`), live in Fusion | Evaluated numbers, with tuples rebuilt in part.py's shapes (`front_tongue = (30, 28, 30, -34)`) |
| Handedness | `face_side`, `bolt_dir` = ±1 | `"handedness"`, `"bolt_side"` = `"left"` / `"right"` |
| Fits | `fit_*` parameters from `printer/h2s.yaml` | `printloop.fits` (same file) |
| IBU | `chk_*`, plus the geometric check script | `ibu_checks(p)`, plus the printloop report |

**Wiring part.py** (next step, a few lines in part.py, not in this PR, because part.py belongs to PR 3):
```python
import os, sys
sys.path.insert(0, str(Path(__file__).parent / "fusion"))
from stock_params import params_from_fit
fit = os.environ.get("FIT_JSON")
P = {**PARAMS, **(params_from_fit(fit, PARAMS) if fit else {})}
```
Then `FIT_JSON=… printloop build biathlon-stock`. `printloop build --set` keeps working for one-off tweaks.

**Keeping the two in step:**
- *Defaults.* `test_defaults_match_part_py` fails if a registry estimate differs from part.py PARAMS.
  A change to a default is made in both places in the same commit, or part.py reads its defaults
  from the registry.
- *Coverage.* `test_part_params_feed_part_py` fails if part.py has a PARAMS key that the loader does
  not supply. A new part.py parameter therefore needs a registry row (and so a Fusion parameter).
- *Geometry parity.* Both models use the same frame. The rule they share is that the trigger blade is the
  origin, the bore is the X axis, and +Z is the shooter's right. A parity script (next step) builds both from
  the same fit JSON and compares each part's bounding box, volume and key points: the lowest point below
  the bore, the comb top, the split faces and the hole centres. It flags differences over 0.5 mm. Fusion's
  STEP export is read into build123d for the comparison.
- *Roles.* build123d stays the scripted, CI-checkable model that runs the printloop printability report.
  Fusion is the interactive model for shaping (grip and cheek surfaces, fillets) and visual review.
  Shape work done in Fusion that changes a dimension goes back into the registry as a parameter, never
  as a hand-typed number.

**Cost of the choice.** Every geometric feature is modelled twice. Expect drift on free-form
surfaces such as grip, cheek and butt curves, where Fusion will run ahead of build123d. The
parity check tolerates that only for parts that are fit-tested in Fusion first, and the brief says which.

## 8. Gaps found between the fit app and part.py
- `comb_height_above_bore` (from AB) is not a part.py parameter, because part.py derives the comb from
  `sight_line_above_bore - cheek_to_eye`. It is kept as `ref_comb_height_current` for comparison.
- `grip_circumference` (π·M) has no consumer in part.py, which uses depth, width and chamfer. The Fusion grip
  section should be driven by it.
- `harness_front_position` and `harness_rear_position` (AH, AI) are not used by part.py, which has rail-insert placeholders
  and no rear connector. They are loaded and will drive the connectors once the clip is known.
- The fit app's `document.cad_target.parameter_table` says `part.py PARAMS`. It should point at
  `designs/biathlon-stock/fusion/stock_params.py`, since that now feeds both models.
- With the sample record, `chk_holder_hand` is −0.2 mm. This is the same spare-mag-holder and prone-hand overlap that r1 already flagged.

## 9. Verified so far
- `stock_params.py` against `samples/fit-sample.json`: 164 parameters, all expressions evaluate,
  values match the fit app, and `part_params()` supplies all 71 part.py PARAMS keys.
  Tests: `uv run --with pytest --no-project python -m pytest designs/biathlon-stock/fusion -q` (10 pass).
- The sample is generated with the fit app's own `buildExport` from its test fixture. The values are
  typical-range midpoints, not Darren's.
- **Run inside Fusion (2706.1, through the Autodesk Fusion MCP) on 2026-11-23.** These were
  confirmed against Darren's sample record:
  - The loader created 162 parameters, and every expression resolves. A second run reports
    0 changed and skips the 12 `[manual]` r2 overrides.
  - `fusion_build_demo.py` built the skeleton and three components, each with one valid body and
    a healthy timeline. Every sketch point is placed by driving dimensions whose expressions are
    User Parameter expressions.
  - **§4 works as designed.** With `face_side = -1` and `m_AA = 345 mm`, the model rebuilt with no
    errors. The mag slots and thumb rest moved to the other side, the bolt notch stayed on the bolt side,
    and the rear stock grew by 25 mm. Negative offset-plane distances and negative extrude distances
    both flip direction.
  - In the demo, `chk_holder_hand` and `chk_holder_joint` still use r1's upright-holder rules. They
    need r2's flush-slot rules (from PR 3's part.py).
  - **Slim skeleton butt** (Darren 2026-11-23, composite of `reference-images/butt-section-designs/`,
    mainly the BIONIC frame (#01), the Bear single-window butt (#13) and the printed CZ457 and Patronus rear
    ends (#22, #24)). The comb beam (cheek, `comb_width`) and the butt-plate post (`plate_thickness`
    behind the concave face) keep their full width. Between them the frame thins to `frame_width` and
    is opened by two windows, split by a `frame_rib` and bounded by a lower strut `frame_web` wide that runs
    parallel to the underside. All of it is driven by derived parameters (`rs_*`, `butt_sagitta`). The rear
    stock went from 1000 to 502 cm³.
  - **Bolted tongue joints** (Darren 2026-11-23) replace the cross-dowels and lateral bolts. Each joint
    is a tongue that overlaps into a socket in the main body (`*_tongue_length` is the overlap), locked by two
    M6 bolts running along the stock. The nuts sit in the main body in hex slots sized to the flats
    (`nut_af + 2 * fit_snug`), so a nut cannot turn and needs no tool. The slots open upward into the action
    inlet (rear) or the barrel channel (front), so they are hidden under the action and barrel.
    - Rear joint: bolt heads seat on the front wall of the butt's front window, where they stay exposed for a
      hex key. The shank runs through the butt, then the tongue, then `rj_engage` of main-body material,
      then the nut. The bolt is 98 mm under the head (M6 × 100). The front half of the butt frame is kept
      full width so the bolt holes have walls.
    - Front joint: bolt heads sit in a pocket under the forestock that is open at the bottom. The
      pocket has ≥ 2 mm under the mag slots (`chk_fj_pocket_slots`), sits behind the hand stop, and is
      outside the marking surface (150–200 mm, on the main body). The bolt is 57 mm (M6 × 55 or 60).
    - Not yet done: teardrop roofs on the horizontal bolt holes, bolt-length rounding to stock sizes, and covers
      (not needed while the slots open under the action and barrel).
  - **Main body closer to the Anschütz BIONIC** (Darren 2026-11-24: too square, too much material at
    the magazine). The solid shelf under the action is gone. Now the forend is a constant `forend_depth` beam,
    the magazine well opens through its bottom, and a small trigger-guard loop (`guard_front_x`, `guard_bar`,
    `guard_rake`, `guard_bottom`) leaves open space in front of the grip. The standing block is a separate
    palm rest hanging under the forend (`block_position`, `block_top_len`, `block_length`, `block_height`)
    with a window through it. Side edges of every part are rounded (`body_round`; `chk_mark_round`
    keeps the marking surface ≥ 40 mm flat). Main body went from 1399 to 903 cm³.
  - Demo shortcuts: no chamfers or grip rounding, no tie rods, no harness inserts, no mag window or
    finger scallops, and no teardrop holes.

## 10. Hybrid restyle (2026-11-24)
Darren picked the "Hybrid" style: flowing rigid surfaces with straight-edged geometric windows. `fusion_build_demo.py`
now builds it, still entirely from User Parameters. Review images come from `fusion_render_views.py`.

- **Flowing surfaces.** Each outline corner is rounded by its own radius parameter (`comb_front_r`, `wrist_heel_r`,
  `tip_round`, `belly_sweep_r`). The forend has a faceted belly (`belly_w`, `belly_h`) and every side edge is rounded
  (`body_round`). Rounds that Fusion cannot build are reported under "skipped rounds", never hidden.
- **Drop belly.** The underside is `forend_depth` (62 mm) under the action and the front joint, then rises to
  `forend_fore_depth` (50 mm) along the joint's head pocket, so the hand's forend is slimmer.
- **Geometric windows.** The butt has three truss windows between ribs that lean by `rib_lean`, near square to the lower
  strut. The slim frame meets the comb beam in a cove (`slim_cove`).
- **Standing block.** It is now an extension of the trigger-guard base: it hangs under the guard bar, from `finger_clear`
  ahead of the grip to `guard_front_x`, which is behind the magazine well (`chk_block_mag`), so the magazine drops free.
  `block_position` and `block_length` are derived; `m_AJ` is reference only. `block_height` stays the IBU-limited input.
- **Webs.** `min_wall` (6 mm) is now held above the mag slots (`chk_slot_channel`), below them (`chk_fj_pocket_slots`,
  was 3.7 mm) and under the front tongue (`chk_fj_tongue_floor`).
- **TPU inserts.** Surfaces shaped only by the athlete's body are separate TPU parts on rigid cores:
  Rule (Darren, 2026-11-24): every TPU part mounts on a rigid feature of the structural part.
  - `tpu_grip`: a sleeve over a rounded rigid core. It slides on from below, is keyed by the core and by a rigid front
    strip above the guard bar (`spine_d`), and is locked by `grip_cap` with one M5 screw into a heat-set insert. Its girth
    comes from the measurement: `grip_round` is solved so the section's girth equals `grip_circumference` (PI * M).
  - `tpu_prone_pad`: a `pad_t` skin over the belly from `pad_x0` (hand-stop position minus J) to the hand stop. It sits in
    a recess, wraps `pad_wrap` up each side and snaps in with a dovetail keel.
- **IBU flags.** `block_height`, `guard_bottom`, `forend_depth` and `handstop_height` are limited by MC 3.1.6.4 a (140 mm);
  `chk_depth_grip` applies the same limit to the grip bottom in case a controller reads the rule strictly. `body_round`
  and `belly_h` reduce the flat marking surface (`chk_mark_round`). The block no longer sits in the marking zone.
- **Open points.** The joint fasteners cannot be inserted as bolts (the butt window and the head pocket are shorter than
  the bolts), so the plan is M6 studs threaded into the captive nuts with nuts on the outer ends. `chk_holder_joint`,
  `chk_holder_hand` and `chk_rail_handstop` still use r1's upright-holder rules.

### Lower unit: grip, trigger guard and standing block as one insert (Darren, 2026-11-24)
- **One component.** `lower_unit` holds the rigid grip core and front spine, the trigger guard and the standing block
  frame as a single body. Like the action cradle, it plugs into the stock: a plate (`plug_w` × `plug_h`, from `plug_x0`
  to the guard's front leg), the leg's top and the grip's top push up into a matching pocket that is cut from the main
  body (`lower_pocket`). It is joined to the main body before printing (`FUSE_BLOCK = True`). No fasteners.
- **Guard.** 32 mm wide (`guard_width`), the same as the block. The opening is 24 mm high (`guard_open_h`) with rounded
  corners (`guard_corner_r`) and a large radius into the grip front (`guard_rear_r`); its length (about 62 mm) cannot go
  below the measured 60 mm trigger opening above it. Toward the grip the rail narrows (`rail_taper_len`,
  `rail_taper_w`), so it runs into the grip's rounded front without shoulders.
- **Standing block: DECIDED, do not revert (Darren, 2026-11-25).** The rigid part is a heel at the rear and a plain
  rectangular tongue that sticks forward from it, `cover_t` inside the block's outer shape all round, with a cross
  groove underneath (`detent_w`, `detent_d`). The hole for the rear mounting bolt goes through the tongue. Nothing
  rigid runs along the top, sides, bottom or front of the sock. The guard's rail rolls into the heel's rear face on a
  quarter-round (`guard_blend_r`).
- **Guard-to-block sweep: DECIDED, do not revert (Darren, 2026-11-25, r33).** The guard's front leg no longer meets
  the block in an L. A rigid concave sweep runs from the leg's front face down into the block top, tangent to both,
  over `sweep_len` (16 mm, radius about 16 mm). It ends at the heel front (`blk_heel_x = guard_front_x + sweep_len`),
  exactly where the sock starts, so the sock's top carries on level from the end of the curve. The leg and sweep side
  edges are rounded as one chain after the join (`guard_sweep_round`, `guard_round`), the heel's top edges stay square
  under the guard, so the seam leaves no groove. The sweep stays ahead of the rear bolt's key hole (`chk_sweep_bolt`),
  which stays under the sock. Never cut the sock back under a rigid top skin to get this shape.
- **TPU sock.** `tpu_block_cover` is the whole standing block: its own part, customised and printed per athlete.
  It slides over the tongue from the front until it meets the heel, and covers the front, top, bottom and both sides.
  A rib inside it snaps into the tongue's groove (the TPU rule), and it hides the bolt hole. Heel and sock are cut
  from the same rounded shape (`block_round = guard_round`), so they are flush. The skin-and-dovetail version of
  r30 (rigid skin on top, cover only underneath) was rejected.
  The block is `block_drop` (28 mm) deep, starts `blk_tuck` behind the front of the trigger opening and stops 2 mm short
  of the magazine (`act_rel_zone` pending measurement), so the magazine drops free (`chk_block_mag`).
- **IBU.** The assembled block counts toward MC 3.1.6.4 a: `chk_depth_block` and the build report's lowest point of
  `standing_block` both check it. Any replacement block must keep `block_height` at or under 140 mm.

### Sling seat, wrist and guard rounds (2026-11-24)
- **Sling seat.** The hand stop's sling slot is replaced by a flat pocket under the stop for the sling's end tab
  (Darren's Biatar sling: 40 mm wide, 5.5 mm eyelet, flat, round tip). The pocket is `sling_tab_w + 1 mm` wide and
  `sling_seat_d` deep, ends in a semicircle (`sling_seat_r`) for the tip, and is open to the rear. A heat-set insert at
  `sling_hole_x` takes an M5 thumb screw through the eyelet. `sling_hole_inset` (tip to eyelet) is 17 mm, confirmed by Darren.
- **Wrist.** `wrist_under_y` is derived so the rear joint socket keeps `min_wall` below it (an earlier round let the socket
  break through the underside). A facet (`wrist_facet_w`, `wrist_facet_h`) narrows the underside to the grip width, and
  `grip_offset` is 0. The grip bottom now sits exactly on the 140 mm line (`chk_depth_grip` = 0).
- **Rounds.** The guard is rounded as its own body and then joined, and the forestock hull is rounded before the hand
  stop is joined. The build reports no skipped rounds.

### No-snag rule (Darren, 2026-11-24)
Nothing on the stock may catch clothing, so every fastener head is recessed and each has a margin that must stay >= 0:
| Fastener | How it is recessed | Check |
|---|---|---|
| Action bolts (2) | counterbores `act_cbore` deep in the underside | `chk_head_action` |
| Rear joint (2) | counterbores `joint_cbore` deep in the butt window's front wall | `chk_head_rear_joint` |
| Front joint (2) | counterbores `joint_cbore` deep in the wall of the pocket under the forestock | `chk_head_front_joint` |
| Grip cap screw | low-head M5 in a `cap_cbore` counterbore; the cap is 7 mm thick to take it | `chk_head_cap` |
| Sling bolt | low-head M5 in a `sling_cbore` recess in the hand stop's underside (r59) | `chk_head_sling` |

**Sling clamp (Darren, 2026-11-24; replaced in r59 by the sling slot, §18).** `sling_clamp` is a separate plate, `clamp_t` thick, under the hand stop. The tab
(3.5 mm thick, measured) lies in a seat exactly its thickness deep, and the plate closes flat on it. One M5 bolt goes up
through the plate and the tab's eyelet into a captive hex nut that slides into a slot in the side of the hand stop
(`sling_nut_y`, `m5_nut_af`, `m5_nut_m`). The plate carries the hand stop's shape on down, with rounded corners and edges.

Both joints' counterbores are `joint_cbore_d` (13.5 mm) wide, room for an M6 nut or head and a thin-wall socket.

**Hand stop rear.** The rear face of the hand stop and of the clamp plate is rounded in plan (`hs_rear_r`), because the
web between thumb and forefinger rests against it in prone. A flat remains in the middle for the sling tab to leave
through (`chk_hs_rear`).

**Joint nut slots.** They are open right up through the receiver bed (rear) and the barrel channel wall (front), so a
nut drops straight in; the action and barrel then cover them. Each slot is `nut_slot_af` (10.3 mm) across the flats, so the nut cannot turn, and `nut_slot_len`
(5.5 mm) along the bolt, a slide fit so an M6 nut (10 mm across flats, 5 mm thick) drops down it edge-on.

### Balance at the standing block (Darren, 2026-11-24)
Goal: standing, the block is the pivot, so the assembled rifle should balance where the centre of the support-hand thumb
sits on it. `fusion_balance.py` (read-only) takes each printed body's volume and centroid from the model, applies a
density and solid fraction per part, adds the non-printed masses (barrelled action, sights, magazines, fasteners,
ballast) and reports the centre of gravity against `BALANCE_POINT` (`block_position` until the thumb point is measured).
First run, all masses placeholders: 3.79 kg, centre of gravity 121 mm ahead of the trigger, 101 mm ahead of the block's
middle and 35 mm ahead of its front end. The barrelled action (1880 g, own balance point guessed) decides the result.

### Spare-magazine slots (Darren, 2026-11-24)
- **Lead-in.** The mouth of every slot is rounded (`mag_lead_r`, 2.5 mm) so a magazine seats easily.
Each of the four holder slots is 36 × 9.5 mm (`mag_slot_len`, `mag_slot_h`, measured) with rounded corners
(`mag_slot_r`, placeholder), spaced `mag_holder_wall` apart. The slots are 42 mm deep (`mag_slot_depth`, measured), which leaves 8 mm of wall on
the face side (`chk_slot_wall`); the harness rail inserts moved above the slots (`harness_rail_y`, `chk_rail_slots`).

### One design, not three (Darren, 2026-11-24)
The butt, main body and forestock are separate prints, but they should read as one stock:
- **Rear joint.** The butt is built at `body_width` and narrows to `comb_width` over `butt_flare_len`, so both parts are
  the same width at the joint. The cheek stays at `comb_width` (IBU MC 3.1.6.4 b).
- **One edge radius.** Every rigid part uses `body_round` up to both joints; the larger wrist round is gone.
- **One line.** The butt windows start at the height of the top of the spare-mag slots (`comb_beam_h` is derived from
  `mag_holder_top`). Shallow flutes (`flute_d`) carry the slot line along both sides of the main body (`flute_x0` to
  `flute_x1`) and mirror the slots on the forestock's face side. The flutes stop short of the IBU marking surface
  (`chk_flute_mark`).
- **One colour.** All rigid printed parts share one appearance; TPU parts and the two small ASA parts differ.
Fixed features did not move: the action cradle, bolt positions, magazine well, trigger pocket, joints and marking surface.

### What is fitted to the athlete, and what is locked (Darren, 2026-11-24)
Rifles are fitted by stock length and cheek height; everything that meets the action and barrel is a fixed dimension.
So only these follow the fit record (`USER_FITTED` in `fusion_build_demo.py`):

| Fitted item | Parameter | From | Range the layout takes | Check |
|---|---|---|---|---|
| Stock length | `lop` | AA | 215 mm and up; built at 256 and 368 mm | `chk_lop_min` |
| Cheek height | `cheek_to_eye` (sets `comb_top`) | P | built at 24 and 36 mm | `chk_cheek` |
| Hand stop position | `handstop_position` | AG | 307 to 365 mm from the trigger | `chk_handstop_min`, `chk_handstop_max` |
| Front harness connector | `harness_front_position` | AH | 237 to 429 mm | `chk_harness_front_lo`, `chk_harness_front_hi` |
| Rear harness connector | `harness_rear_position` | AI | from 35 mm ahead of the butt plate to the butt's flare | `chk_harness_rear_lo`, `chk_harness_rear_hi` |
| Spare-mag side | `mag_side` (default: away from the face) | T | left or right; same place along the forestock | |
| Grip girth (TPU sleeve) | `grip_circumference` = PI x M; `grip_depth`, `grip_width` scale with it | M | M from about 34 mm up | `chk_grip_tpu_side`, `chk_grip_tpu_back`, `chk_grip_round` |
| Grip length | `grip_length` 100 mm, fixed (Darren 2026-12-08, F-09; was = J) | | fixed | not part of the IBU 140 mm depth (invariant `ibu-depth-140` starts at the grip front) |
| Palm swell (TPU sleeve) | `grip_swell` = G / 20, sets `grip_back_r` | G | starting rule, tune after printing | |
| Thumb room behind the bolt | `bolt_thumb_room` = 0.37 x N | N | moves the comb start | `chk_comb_flat` |

**Grip (Darren, 2026-11-25).** The grip is sized to the hand, but only through the TPU sleeve. The rigid core has a fixed
section (`grip_core_depth` 28 mm, `grip_core_width` 26 mm, `grip_core_round` 9 mm), the grip front (`grip_front_x`) and
so the trigger reach stay put, and the sleeve grows toward the palm and to both sides. With M = 40, J = 80, G = 100 the
result matches the earlier locked grip (126 mm girth, 40 x 36 mm, 80 mm long). Trigger reach (H) stays fixed. The core's
length follows the grip length, so the lower unit is reprinted with it.

**Sleeve edges held down (Darren, 2026-11-25, r35, options A + B).** The sleeve was held only by the cap at the bottom,
so its top and front edges were butt joints that could peel. (A) The sleeve's top runs `sleeve_tuck` (3 mm) up into a
matching pocket in the main body, so the stock traps the top edge all round (`chk_sleeve_tuck_wall` keeps 4 mm of stock
under the rear joint socket). (B) Where the sleeve meets the rigid front strip above the guard bar, a rigid lip
(`lip_t` 1.5 mm thick) runs `lip_len` (3 mm) back over the sleeve's side edges and down over its front edge below the
bar; the sleeve has the matching rebate, so every front edge sits under rigid material. The sleeve still slides on from
below. Interlocking ribs (C) are the next step if a print still lifts; bonding (D) was rejected.

Everything else is locked: the butt plate, hook, guard, standing block frame, forestock length, magazine slots,
joints and the whole action cradle. The loader would drive some of these from body measurements; the build script pins
them with `[manual]` rows at the top of `DEMO_PARAMS`. The TPU covers remain the place for per-athlete shape.

- **Hand stop.** The forestock is a fixed length; the hand stop slides along it and the prone pad always runs from just
  ahead of the front joint to the hand stop.
- **Harness connectors.** Two M5 heat-set inserts each (`harness_pitch` apart, placeholder), at the fitted positions: the
  front pair on the forestock on the side opposite the mag slots, the rear pair in the butt's comb beam.

### Bolt travel and thumb room behind the action (Darren, 2026-11-24)
- The Fortner bolt travels about 45 mm back past the rear of the action (`act_bolt_travel`, 43.16 mm measured), and
  the thumb needs room behind it to push the bolt forward again (`bolt_thumb_room`, 22 mm placeholder).
- From the action's rear back to `bolt_clear_x` the stock is a flat at `wrist_top`, 2 mm below the receiver's
  underside, over the full width. The comb rises behind it (`comb_rise`), so `comb_length` is derived from it. The
  ramp up to the stock top beside the action now starts at the action's rear (`wrist_step`).
- `chk_comb_flat` keeps at least 90 mm of comb for the cheek; `chk_wrist_socket` keeps 5 mm over the rear joint socket.
- The rear joint studs are longer for it (150 mm, see PARTS.md), because their heads sit in the butt's front window.
- Rear sight above the cheek rest: 47.2 mm measured, so P = 47 mm. With the current comb 20 mm above the bore (AB),
  `sight_line_above_bore` becomes 67 mm and the comb stays where it was. Pending: bore centre to aperture centre.

### Organic butt (Darren, 2026-11-24)
- **Outline in curves.** The comb falls to the heel over `heel_sweep` with a large round (`heel_sweep_r`), the heel
  itself is rounded, the comb turns down to the bolt flat in an S-curve (`comb_front_r`), and the underside sweeps
  into the wrist (`wrist_heel_r`) and into the hook (`hook_sweep_r`).
- **Two windows, one rib.** The rear window's back edge follows the butt plate's curve (`rs_post_top_x`,
  `rs_post_low_x`), so the plate post is one even band `plate_thickness` deep. The front window is a triangle. Each
  corner is a large round (`win_round`; sharp-angled corners get less).
- **Rounded struts.** The slim frame and its coved pockets are gone: the butt is one thickness (`comb_width`), and
  both window rims are rounded (`strut_round`), so the rib, lower strut and plate post are rounded bars that run
  into the plate without a step. `frame_width` and `slim_cove` no longer drive geometry. About 45 cm³ heavier.

### Harness module: a raised boss with a mini-rail (Darren, 2026-11-24)
- **What it is.** A boss that rises `mini_boss_h` from the forestock's side, opposite the spare mags, printed in
  one piece with the forestock, with a T-slot in it. Its floor is the side's own surface, so nothing is cut into
  the forestock and the thin wall beside the spare-mag slots does not matter. Centred top to bottom (`mini_y`).
- **Rejected on the way.** A full-length aluminium rail (r33), a through-hole with a sleeve nut (r35), a slot cut
  into the side (r37, r39) and an upright slot open at the top edge (r38).
- **Safe direction.** The mouth faces the butt and the stop faces the muzzle. Carried muzzle up, the rifle's
  weight pulls the harness block against the stop, so the rifle cannot slide off if the harness's nut comes loose.
- **How it works.** The harness's own sliding block drops into the mouth (`mini_entry_len`), slides forward under
  two lips (`mini_lip_t` thick; the track is `mini_track_w` x `mini_track_h`) until its neck meets the rounded end
  of the slot exactly at `harness_front_position` (measurement AH). The harness's nut then clamps on the lips.
- **Sizes are PENDING MEASUREMENT** of the harness block: `mini_block_w`, `mini_block_len`, `mini_block_t`,
  `mini_neck_w`. `chk_mini_lip` keeps at least 1.5 mm of lip over each side of the block. The boss has `mini_wall`
  round the slot and rounded edges and corners (`mini_boss_round`, `mini_boss_corner`, no-snag).
- **Strength.** The rifle hangs on the two printed lips. Raise `mini_lip_t` as far as the block's neck allows; the
  boss grows with it.
- **Fitted range.** `chk_harness_front_lo`, `chk_harness_front_hi`: the boss sits ahead of the prone pad and behind
  the rounded nose, 387 to 422 mm ahead of the trigger. Darren's is 400.
- **Width.** The forestock is 57.9 mm wide at the boss. No IBU width limit for the forestock is in our rules file;
  confirm against the current IBU material catalogue.
- **Rear connector.** Still two heat-set inserts on the comb beam, pending how the rear of the harness attaches.

### Parameter tolerance (checked 2026-11-24)
Ten driving measurements (AA, AC, AD, AE, AF, E, P, AG, J, M) were scaled together and one at a time.
Standing height (A) drives nothing by itself; the stock follows the rifle-fit measurements.

| Scale (shooter height) | Rebuild from the script | Layout checks that go negative |
|---|---|---|
| 115 % (2.05 m) | builds, all bodies valid, no skipped rounds | none new |
| 100 % (1.78 m) | builds | none new |
| 90 % (1.60 m) | builds | `chk_handstop_min`, `chk_pad_pocket` |
| 80 % (1.42 m) | builds | those two and `chk_slots_handstop` |
| 67 % (1.20 m) | fails: the forestock is too short for the row of four slots | |

- **Rebuild, do not live-edit.** Changing a measurement in Change Parameters breaks recorded rounds from about 5 %,
  because a recorded fillet cannot re-pick its edges. Re-running `fusion_build_demo.py` picks them afresh.
- **Fixed by this check.** `comb_length`, `grip_depth`, `grip_width` and `forend_tip` were fixed numbers, so a 10 % smaller
  shooter broke the outline. They are now derived from the measurements.
- **The real limit is the front joint.** The hand stop and prone pad must sit ahead of the joint's head pocket
  (`chk_handstop_min`), which needs AG of about 347 mm or more with J = 80. Smaller shooters need the front joint or the
  spare-mag row laid out differently; the butt and grip already scale.

### Butt size and rear cross bolts (Darren, 2026-11-26, r42)
- **Size.** Compared with typical biathlon butts the length of pull (335), plate height (150) and drop (60) were fine.
  The butt looked small because the comb fell 25 mm to the heel over 35 mm and the hook only reached 20 mm. Now the
  comb runs level almost to the heel (`heel_sweep` 12, `heel_sweep_r` 15), the hook reaches 55 mm (`hook_reach`)
  with a 14 mm rounded nose (`hook_tip_t`) and a flatter armpit hollow (`hook_radius` 90). The rear stock fits the
  plate (`chk_rear_plate`). Sketch of the options: project files `design/butt-options/butt-options-sketch.png`.
- **Rear joint, option C.** The old axial studs had their nuts in the butt's front window and needed a socket along
  the bolt, which the rib and plate post blocked. Revised the same day (Darren): no pass-through bolt. At each of two
  stations (`cb_x1`, `cb_x2`) a DIN 7984 M6 x 16 low-head bolt comes in from each side through the socket wall into
  its own ISO 4032 nut, dropped into a slot in the top of the 30 mm tongue before assembly; the socket roof traps the
  nuts. 4 bolts, 4 nuts, 4 mm hex key from either side with the stock assembled. Checks: `chk_cb_head`,
  `chk_cb_wall_head`, `chk_cb_tongue_wall`, `chk_cb_web`, `chk_cb_pitch`.

- **Prone-strap tie-off** (Darren 2026-11-26, r44). The prone strap runs from the hand stop under the grip and the
  standing block to the back of the stock. Its bungee end ties through a 6 mm hole (`strap_hole_d`) side to side
  through the toe of the butt, below the rear window, with 1.5 mm rounded edges so the cord does not chafe.
  Checks: `chk_strap_hole_low`, `chk_strap_hole_win`.

- **Harness bungee clamp** (Darren 2026-11-26, r46). The harness bungee cords come in on the harness side (opposite
  the mags) through two holes behind the rear joint, one above the other on the stock, so they sit side by side like
  backpack straps when the rifle is carried muzzle up. On the mag side each cord turns back into its own groove in a
  recessed pocket, and a printed clamp plate (`bungee_clamp`) held by one DIN 7984 M5 x 10 screw into a heat-set insert
  squeezes them (the cords stand 1.5 mm proud of the grooves). Everything follows `bungee_d`, PENDING Darren's
  measurement (9 mm placeholder; he expects 8 to 10 mm). The clamp follows `mag_side`, so it swaps with handedness.
  Checks: `chk_bclamp_*`.

## 11. Action cradle (2026-11-24)
Darren's requirement: the stock must take a real barrelled action on its mounting screws, and a different action must
not mean redoing the design. Everything that depends on the action now lives in one component, `action_cradle`.

- **Selection.** `stock_params.ACTIONS` holds one preset per action type. `pick_action()` reads `rifle.action_type`,
  `action_type_other` or `make_model` from the fit record, and the preset fills the `act_*` parameters and the action's
  hardware parameters (`action_rear`, `action_front`, `action_width`, `mag_well_*`). `action_type` is the preset's code
  (1 = Anschütz 1827 F / 1825 Fortner, 2 = Izhmash BI-7-4).
- **Interface.** The main body has a pocket of fixed section, `cradle_w` wide and down to `cradle_y`, from `action_rear`
  to `action_front`. The cradle fills it exactly and is fused to the main body for printing (`FUSE_ACTION = True` in
  `fusion_build_demo.py`; the default keeps it apart so it can be reviewed).
- **Family 1 cradle** (round receiver), laid out from Darren's own 1827 F stock, muzzle to butt: half-round barrel
  channel (`barrel_r`), the step at `action_front`, half-round receiver bed (`act_bed_w`), front mounting bolt
  (`act_screw_front_x`), locating pin (`act_pin_x`), magazine well, seat for the steel cross key (`act_key_*`), rear
  mounting bolt (`act_screw_rear_x`) and a deeper rectangular trigger pocket (`act_trig_*`). The two bolts straddle the
  magazine well. Both go in from below through stepped holes: a bore for an aluminium bedding
  pillar (10 × 1.5 mm tube, `act_pillar_d`, `act_pillar_id`, length `act_pillar_len`) from the bed down to the head seat,
  opened to head size only for the bottom `act_cbore`, so the bolt clamps metal to metal; the rear one sits ahead of the guard leg and the
  standing block, so a key reaches it (`chk_pillar_guard`).
- **Measured (2026-11-24):** bed width 30.19 mm, magazine well width 16.00 mm, action bolt holes 6.84 mm (two bolts),
  trigger pocket width 26.2 mm, and the trigger opening inside it, 20 × 60 mm. The opening goes through to the guard and
  ends at the rear of the guard opening by the grip (`chk_trig_rear`). Other positions, lengths and depths are placeholders.
- **Depths (measured 2026-11-24).** Stock top edge to the trigger pocket floor is 43 mm and bed bottom to that floor is
  31 mm (`act_trig_drop`), so the bed bottom is 12 mm below the stock top (`act_wall_h`). From these, `stock_top_y` puts
  the stock's top edge 3.1 mm below the bore, and `act_trig_depth` puts the pocket floor 46.1 mm below it. The pocket's
  front step is 12.5 mm ahead of the 20 × 60 opening (as read from the third photo).
- **Consequence for the body.** The real pocket is deeper than the earlier underside, so the guard opening's ceiling is
  now level with the wrist underside (`finger_hole_y1 = wrist_under_y`, 55 mm below the bore), which leaves 8.9 mm of
  floor under the pocket (`chk_trig_floor`). `guard_bottom` is derived from a 28 mm opening (`guard_open_h`) and is 93 mm.
- **Underside ramp.** Ahead of the guard opening the underside runs down a ramp (`belly_ramp`) from the wrist level to
  the belly, instead of a step, and the wrist underside edges carry a large round (`wrist_round`) that narrows the body
  to the grip. With the step gone every edge rounds; the build reports no skipped rounds.
- **Rounded corners.** The vertical corners of the trigger pocket, the trigger opening and the magazine well are rounded
  by `pocket_r` (5 mm, estimated from photos).
- **Flared magazine entry.** The bottom of the magazine well has a 45 degree funnel, `mag_flare` wide, clear of both bolt
  counterbores (`chk_flare_bolts`) and inside the flat of the belly (`chk_flare_belly`).
- **Magazine well (measured).** Seen from the underside it is one slot, 60 mm long and 15 mm wide, that takes the
  magazine and, in its rear part, the release lever. There is no separate scoop (`act_rel_len` = 0 for this action).
  The front mounting bolt sits ahead of the slot and the rear one behind it. Their positions
  (`act_screw_front_x`, `act_screw_rear_x`) must match the action's threaded holes exactly, so they are explicit
  parameters pending measurement and are never derived from the well.
- **Fortner bolt-handle notch.** A long notch in the bolt-side wall (`bolt_notch_x`, `bolt_notch_length`,
  `bolt_notch_depth`) with a deeper step at its rear for the lever (`act_bolt_step_len`, `act_bolt_step_depth`). It is cut
  on the side given by `bolt_dir`, which comes from the rifle's bolt side in the fit record and is not a mirror of the
  shooter's handedness. All sizes are placeholders.
- **Scan of the factory stock (2026-11-27, r47).** Darren scanned the stock his action fits. Registered on the bore
  (the Ø30.0 receiver bed and the Ø27.96 barrel channel are concentric cylinders, fit residual under 0.05 mm) with the
  trigger slot's front edge at +14. The scan is now the source for every inlet position; the r46 numbers above were
  placeholders about 18 to 20 mm too far forward. r47 values: magazine well 56 to 116 with the release lever over its
  rear 19 mm (`act_rel_zone`), so the standing block now ends at 73 and is 71 mm long; mounting bolts at 122.5 (front
  end of the well) and 37.4 (just behind the cross key), 85.1 mm apart from Darren's calipers (far edges 92 mm, holes
  6.92 mm); cross key 45 to 49.5; locating pin 131 (estimate); receiver front step 137; stock top 1.0 mm below the bore
  (`act_wall_h` 14.1); trigger pocket −51 to 20, its centre 1.2 mm toward the bolt side (`act_trig_off`; walls at −14.3 and +11.9, Darren 2026-11-27) while the slot, nose and stock outside stay centred, with a 16 mm wide rear nose to −63, floor 15 mm below the bed
  (`act_trig_nose_*`); pocket ledge 44.5 mm below the bore (`act_trig_drop` 29.4, which also gives Darren's 43 mm from
  the top); trigger slot −44 to 14; Fortner notch −71 to 2, floor 17.6 mm below the bore, no extra step. The rear bolt
  now sits under the guard's rigid sweep, as on the factory stock, so its key hole runs from the main body's underside
  through the sweep and heel (`chk_sweep_bolt` now checks it against the guard leg), and `belly_ramp` is 16 mm.
  Not taken into r47 (Darren chose inlet only): the factory finger opening (58 × 30) and its thumb room behind the
  action (the top falls to 52 mm below the bore within 37 mm). Files: project `design/scan-1827f/`.
- **Adding an action.** Add a preset. Write a new cradle builder only if the receiver is not a round one on two vertical screws.
- **Still needed:** cross key size (scan suggests about 4.5 mm along the bore), screw head size and counterbore depth,
  and whether there is a locating pin at all.

## 12. All rigid, no TPU (decided 2026-11-28, built in r48)
Darren: no TPU anywhere. The TPU grip sleeve, standing-block sock, prone pad and the planned butt pad become part of
the rigid segments (PAHT-CF final, PLA/PETG prototypes). This replaces §10's TPU inserts, the r25 sock and the r35
sleeve edges.
- The outside shapes stay the same and the rigid part fills the volume the TPU had. Grip girth, length and swell
  (M, J, G) now size the rigid grip directly, and the block keeps `block_height`, so `chk_depth_grip` and the block
  depth against `ibu_depth_max` are unchanged (block 116 mm below the bore at r47, against the 140 mm limit). There
  was never a modelled butt pad, so `lop` is unchanged.
- Removed with it: the `grip_core_*`, `tpu_wall`, `sleeve_tuck`, `lip_*`, `cap_*`, `pad_t`/`pad_wrap`/`keel_*` and
  `detent_*` parameters, their `chk_` rows, the `tpu_grip`, `tpu_block_cover`, `tpu_prone_pad` and `grip_cap`
  components, the grip M5 screw and its insert.
- Texture: a fuzzy-skin modifier on the grip and the prone hand area in Bambu Studio. No CAD texture.
- Weight: the solid fill adds a little mass, which helps toward the 3.5 kg minimum.

## 13. Design invariants and snapshot diff (2026-11-28)
Darren asked for unit tests for the design: changes must not move what is inviolable (trigger, magazine, action
bed, bolt travel, IBU limits). Two layers:

- **Hard: geometry invariants** (`invariants.yaml`, `invariants.py`, `test_invariants.py`). Locked reference
  volumes and points, written as literal numbers from the 1827F scan, Darren's calipers, the parts list, the IBU
  catalogue and the decided rules. They run on the exported bodies (`exports/rNN/`: one STL per component, each bought
  part under `hardware/`, and `params.json`), so pytest needs no Fusion. Kinds: `keep_out` (no material inside),
  `filled` (material present: must-contact, or a thin slab just past a wall that pins its position together with
  a keep-out on the other side), `params` (locked values), `fits` (H2S volume) and `hardware` (bought parts clear of
  the print and inside the local outline, i.e. no snag). Every failure prints the check id, the constraint
  in words, the part and the bounding box of the intruding material. Mutation tests move a part 1 mm, block the
  magazine, deepen the block or flip a side on purpose and check the right constraint fails.
- **Soft: snapshot diff** (`snapshot_diff.py`, `test_snapshots.py`, `../views-golden/`). Compares the rendered
  views to the approved golden set with SSIM and a changed-pixel share; above the threshold it warns and writes an
  overlay per view (red removed, blue added). It never blocks a commit. Calibration: r46 against r47 (the 18 mm inlet
  move) gives SSIM 0.976 and 1.1 % changed on the side views, against thresholds 0.985 and 0.4 %.

After each build: run `fusion_export_bodies.py` (exports to `exports/rNN/`), then
`python3 invariants.py --export ../exports/rNN --report ../out/invariants-rNN.md` and
`python3 snapshot_diff.py --candidate ../views-rNN`. When Darren approves the new look,
`snapshot_diff.py --candidate ../views-rNN --approve`. To change a locked value on purpose, edit `invariants.yaml`
in the same commit and say why. Athlete-fitted positions (thumb room, harness) and the mag/bolt side mirrors read
from `params.json`, so a new athlete's fit still passes.

## 14. r48 sweep (2026-11-28): every queued change in one rebuild
Darren approved the batch on 2026-11-28. Issue numbers are on KomplexMojo/print-design.
- **Fit (#15, #16, #32).** Bore to rear sight 45 (was 67 pending), so with `cheek_to_eye` 47 the comb top is 2 mm below
  the bore. Thumb room 26.5 behind the retracted bolt; the riser front face stays raked back over `comb_rise`.
  Length of pull 355, measured like the factory rifle: trigger blade to the butt-plate **centre**. The plate is concave,
  so its heel and toe sit `butt_sagitta` (20.1) further back: `lop_heel = lop + butt_sagitta` places them. `m_AA` is
  set to 355 in the build script; re-running the loader with an older record would reset it.
- **Butt (#25, #36).** Body and struts 25 wide (`butt_w`), a plate flange 40 wide (`plate_w`) and 12 deep behind the
  plate face, bevelled back to the body. Bottom hook reach 80 (82 measured; 2026-11-29 shortened with the top hook so the rear stock fits the plate on its side), tapering to 10 at the tip (`hook_tip_w`), its hollow
  flattened to R150 so it stays about 13 mm thick. New top hook, reach 36 (44 measured), 25 wide. Side rounds 4 (`butt_round`).
- **Joints (#24).** Printed tapered sliding dovetails at both joints: tail on the rear stock / forestock, socket in the
  main body, 60° flanks, 1:20 taper, 45 long, snug fit, 1.5 mm past the tip. One hidden ISO 4762 M6 per joint into a
  captive ISO 4032 nut, ISO 7089 washer + DIN 2093 disc spring under the head, 2 mm EPDM cord in a groove round each
  tail. Rear: M6 x 150, head recessed in the front window wall, nut in a slot that opens into the trigger nose pocket.
  Front: M6 x 80, head in the pocket under the forestock (snap-in `pocket_cover`), nut in a slot that opens into the
  barrel channel. The belly ramp now starts after the pocket, so the cover sits on the flat underside.
- **Cradle (#7, #8, #12, #21, #23, #26, #35).** Bedding bolts DIN 7984 M6 x 25: head counterbore 11, seat 29.9 up from
  the underside so the bolt reaches `act_thread_engage` (8, placeholder) into the action. Hole pair 85.1 c-c moved 2 mm
  back (120.5 / 35.4); pocket and magazine well unchanged. Rear pillar only: a 10 mm pillar at 120.5 would break into
  the magazine well. Cusps where the front counterbore meets the well and its flare are rounded (`cusp_r`). Cross key
  seat 20 x 5.41 (+fit), rounded ends, 4.5 under the bed. Safety-lever notch 18 x 4.5 in the cradle wall, centred 86.6
  ahead of the action rear, down to 6 mm under the bed line, on `safety_side` (assumed the bolt side).
- **Barrel channel (#9, #22).** `barrel_float` 3: channel dia 28. The spare-mag slots drop 1 mm to keep a 6 mm web.
- **Spare mags (#10, #18, #19).** Slots stay 36 x 9.5 x 42 with 4 mm corners, now each built on its own with the axis
  tilted 7° toward the butt going in, so the base plate sits flush. Each has a tab cut free on three sides in its lower
  long wall with a 1.8 mm nub standing 0.8 proud, 14 mm in from the mouth, centred across the mag face.
- **Spare rounds (#11, #20; moved to the marking side in r56).** Six .22 LR bores, two rows of three, in the main body underside at X 136 and 145 (the
  forestock just behind the slots has the joint and its bolt, so the row sits ahead of the action instead). Snug, 22
  deep, rim lip at the mouth; about 4 mm of case and the rim stand proud to grip.
- **Harness (#13, #14, #17, #37).** T-slot lip 5, undercut 2.5, track for the 12.9 x 18 block. Rear harness = the two
  8 mm bungees only: 9.5 holes 28 c-c with rounded mouths on the harness side, each cord turning into a V-jam cleat
  inside the butt (jaw 6.5 at the well, 9.5 at the tail end, running away from the joint bolt), under a flush snap-in
  `cleat_cover` on the mag side (r60: cleats point to the butt, clip-in cover, §19). Rear harness inserts and the M5 clamp are gone.
- **Hand stop (#29).** Its own component `hand_stop`, nested under the forend. (r55: the tenon, screws and inserts are
  gone; it is joined to the forestock for printing.)
- **All rigid (#30).** See §12. The block is the heel under the guard plus the front part, cut from one rounded shape.
- Checks: `../reference/r48-checks.md` (invariants 76/76, snapshot diff, bed fit, strength). The rear stock (392 x 197)
  fits the H2S lying on its side, turned about 58° on the plate, with the hooks at 80 / 36; `invariants.py` now checks
  turned and upright poses (`fits` with `allow_rotation`).

## 15. Marking: name, club and serial (2026-11-29, r49)
Darren chose the main body's spare-mag side, on the flat below the flute (`mark_side` = `mag_side`). Two debossed lines,
0.6 mm deep, 6 mm bold sans, centred between `mark_x0` (20 mm) and `mark_x1` (= `flute_x1`, 140 mm ahead of the trigger):
line 1 the athlete's name, line 2 club and serial. Debossed, so nothing stands proud (no-snag rule).

- **Inputs.** Name and club come from the fit record (`client.name`, `client.club_nation`). Text cannot be a Fusion
  user parameter, so `fusion_load_params.py` stores them as design attributes (group `biathlon_stock`). `MARKING` at the
  top of `fusion_build_demo.py` overrides them when non-empty, like a `[manual]` parameter; the prototype sets
  "Darren Ditto" / "CNSC". Set them to `""` to take the fit record.
- **Serial.** `stock_params.config_serial()`: SHA-256 of a canonical JSON of every user parameter value (rounded to
  1e-6 internal units; `chk_*` left out), the name and club (upper case, spaces collapsed) and `STOCK_REVISION`; the first
  30 bits in Crockford base 32 (no I, L, O, U). Format `R49-XXXXXX`. Same configuration, same serial; any change of fit,
  action preset, design parameter, name, club or revision gives a new one. The build writes it to the design attributes
  (`serial`, `revision`), prints it in the log (`marking:` line) and the export puts it in `params.json` (`marking`).
  Bump `STOCK_REVISION` (or set the environment variable) with each design revision.
- **IBU.** Markings are not regulated, but MC 3.1.6.4 l reserves the flat marking surface (from 150 mm ahead of the
  trigger) for the control sticker. `chk_mark_ibu` keeps the text 10 mm short of it. `chk_mark_floor` keeps line 2 on the
  flat; `chk_mark_wall` keeps 3 mm of wall behind the letters beside the action pocket.
- **Printing.** The main body prints on its side; if the marked side is on the plate the letters print as small
  recesses in the first layers (fine at 0.6 mm), otherwise they are clean top-surface recesses. A contrasting colour fill
  is a slicer choice (AMS colour change by height), not CAD.

## 16. Cradle fit fixes (2026-11-29, r50)

From Darren's PLA fit test of the r48/r49 cradle (photos in the project thread):

- **Safety cutout.** The r48 notch sat 26 mm too far back, inside the bolt notch, so it cut almost nothing. It now
  centres 6 mm ahead of the bolt notch's front end (`safety_x`), 24 long (`safety_len`, margin for the photo
  estimate), 4.5 deep, down past the bed line, on the bolt side (confirmed by photo).
- **Bolt side open to the rear.** Like the factory stock, the bolt-side cut runs from the notch back past the action's
  rear (`action_rear - 1 mm`), so the bolt's rear end and the thumb pass when closing the bolt.
- **Rear action bolt.** The cradle has a shank hole (`act_bolt_hole_d`) instead of the 10.2 pillar bore. The pillar
  stops at the cradle's underside (`act_pillar_len` ~9.1).

### r51 (2026-11-30)
- Safety notch front end 6 mm further forward (now -4 to +26 from the bolt-notch front; the lever could not swing
  its full travel on the r50 print).
- The bolt notch's vertical corners are rounded 3 mm (the sharp corner where it meets the cradle wall chipped).

### r52 (2026-11-30): joint flow
- Front joint (forestock / main body) was already continuous: same width, top, belly facets and 6 mm edge rounds.
- Rear joint: the butt taper started at the joint face (a top-view kink across the seam). It now keeps the main-body
  width for `butt_flare_land` (8 mm) first, so the 40 mm kink round sits wholly on the rear stock
  (`chk_flare_land`).
- Rear joint: the rear stock's side-edge round eases from `body_round` (6, as the main body) at the joint to
  `butt_round` (4) along the taper (`joint_grade_round`, a variable-radius fillet). If Fusion refuses it the build
  notes it and the rear stock keeps a uniform 4 mm.

### r53 (2026-11-30): joint bolts a key can reach
- Rear joint: ISO 4762 M6 x 100 straight up from a recess in the grip base (`rjg_*`), through a 10 x 1.5 aluminium
  pillar (`rjg_pillar_len`) to the dovetail tail, into an ISO 4032 nut in a hex pocket above the tail. The nut drops in
  through the cradle floor; the receiver sits over it. Replaces the M6 x 150 from the butt window.
- Front joint: DIN 7984 M6 x 30 straight up from a recess under the main body, 25 mm behind the joint (`fjv_*`). The
  head (washer, disc spring) bears on the forestock tail and pulls it up into the converging socket flanks; the nut drops
  in from the barrel channel. Replaces the axial M6 x 80; the head pocket and `pocket_cover` are gone. `pad_x0` and
  `belly_x0` keep their r52 values as literals from `front_split`.

### r54 (2026-11-30): standing block = fixed mount + selectable variant
- Darren wants a range of standing blocks. The trigger guard, the sweep and the top `blk_mount_t` (10 mm) of the
  block are now a FIXED mount point: 32 mm wide, flat sides, X 2 to 73, the same on every stock. Below the mount plane
  (`blk_mount_y`) the block is a variant, joined to the mount and printed with it as one piece. No fasteners.
- `standing_block_type` picks the variant (set `STANDING_BLOCK_TYPE` before the build; presets in `BLOCK_TYPES`):
  1 = slab (the r53 block: 28 below the rail, 116 below the bore, 32 wide, flat bottom);
  2 = palm saddle (Darren's pick, 2026-11-30): 36 below the rail (124 below the bore at its ends, 16 mm IBU margin),
  flares from 32 at the mount plane to 42 at the bottom, and the bottom rises 6 mm mid-length as a concave saddle.
- Variant parameters: `block_drop`, `blk_bottom_w`, `blk_saddle_sag` (derived `blk_saddle_r`), `blk_flare_r`.
  Checks: `chk_blk_mount` (each variant reaches below the mount by at least its corner round) and `chk_blk_flare`
  (flare at most about 1 in 4 per side). Still behind the magazine well (`chk_block_mag`) and inside IBU 140.
- A new variant is one more `BLOCK_TYPES` entry, plus builder code only if its shape needs more than depth, flare
  and saddle.

### r55 (2026-11-30): hand stop printed with the forestock
Darren: the hand stop is its own component only so it can be modelled and fitted; it prints as one piece with the
forestock, like the lower unit and the action cradle. Removed: the 32 x 26 x 3 tenon and its pocket, the two DIN 7984
M5 x 30 screws, their counterbores and the two heat-set inserts (`hs_tenon_*`, `hs_screw_*`, `hs_cbore`,
`chk_hs_screws`, `chk_hs_sling`, now in `OBSOLETE_PARAMS`). `FUSE_HANDSTOP` joins it into `forestock`. The
sling seat, clamp plate, M5 sling bolt and captive nut are unchanged; `handstop_position` stays athlete-fitted.

### r56 (2026-11-30): spare rounds on the marking side
Darren worried the six underside bores would not hold the rounds. They move to the side carrying the name and club
(`mark_side`, the mag side): two columns of five, top to bottom, at X 137.5 and 145.5 (mouth centres), Y -21 down at
7.8 pitch, just behind the IBU marking surface (front mouths end 1.25 mm short of X 150). Every bore leans
`round_tilt` 20° toward the trigger going in, so a round settles into it when the rifle is carried muzzle up. Snug
6.1 bore, 21 deep along its axis, with the 5.55 rim lip at the mouth. The top bores pass under the receiver into the
cradle floor. The marking band and the flutes now end 4 mm short of the rounds (`flute_x1`), so the text sits a
little further back. The underside is solid again. Checks: `chk_round_ibu`, `chk_round_cbore`, `chk_round_flat`,
`chk_round_bed`, `chk_round_web`, `chk_round_depth`; invariants `spare-round-bores` (slanted `bore` regions) and
`spare-rounds-underside-closed`.

### r57 (2026-11-30): spare rounds in one column
The r56 2 x 5 became one column of six, 17 deep, top to bottom (`round_dy` 7.25). Superseded by r58.

## 17. Swept-fork butt and comb spare rounds (Darren 2026-12-04, r58)
Concept B ("Swept Fork", project file `design/solid-core-butt/concept-B.png`). `butt_type` picks the visible rear
stock: 1 = the skeleton butt (r42-r57, unchanged), 2 = swept fork (default). Set `BUTT_TYPE` before the build. Both
are built every time from the same features (joint tail, flare, hooks, plate flange, rounds, strap hole, rear bolt
hole); the other one is a hidden component (`rear_stock_skeleton` here), so it can be compared or swapped in. The
export, the renders and `fusion_balance.py` skip hidden components, so `rear_stock` is always the visible butt.

- **Same as the skeleton:** rear joint, top line (bolt flat, comb, top hook), butt plate and its 40 mm flange, both
  hooks (80 / 36, taper to 10), `butt_w` 25, LOP 355, strap hole.
- **Solid core:** the underside runs from the wrist heel (-130, -52) nearly level to (`fork_core_x`, `fork_core_y`) =
  (-240, -70). The lower arm then sweeps down on one arc into the hook root (-345, -158). The arc is tangent to the core
  line, so its radius is derived (`fork_arm_r`, 134 mm at LOP 355). Below the core, ahead of the arm, is open belly.
- **One teardrop window:** tip forward at `fork_tip_x` (-286) on the arm's inner edge, top edge up under the comb to the
  plate post (`fork_comb_h` 22 below the comb top), rear edge `plate_thickness` ahead of the curved plate face, lower
  edge concentric with the arm, `fork_arm_t` (20) inside it, down to `fork_win_low_y` (-115). Corners: tip 15,
  top 12, foot 8; rims `strut_round`, outside `butt_round`.
- **Checks:** `chk_fork_arm` (arm >= 16), `chk_fork_post` (post >= `plate_thickness` at the window foot; exact at the
  top corner), `chk_fork_core` (core >= 35 deep at the fork node), `chk_fork_tip`, `chk_fork_strap_wall` (strap hole
  >= 5 from the arm underside), `chk_fork_strap_win`, `chk_fork_bungee_win`, `chk_fork_bungee_under`.
- **Moved:** the harness bungee holes, cleats and cover. At the skeleton's place (X -197.5) the cleat cover would break
  through the fork's higher core underside, so on the fork they sit at `bungee_x_fork` (X -276), behind the spare
  rounds and ahead of the window. The skeleton keeps `bungee_x_skel`. The strap hole did not move.
- **Mass:** rear stock 532 cm³ modelled (r56 skeleton 460), about +76 cm³ for the solid core and the spare rounds.

**Spare rounds in the comb** (Darren 2026-12-04, replaces the r56/r57 main-body column): one horizontal row of six
.22 LR bores in the comb of the swept fork, on the side away from the cheek (`round_side` = -`face_side`: a
left-handed shooter's cheek is on the right, so the rounds are on the left). Mouth centres X -202 to -252 at
`round_pitch` 10, row 15 mm below the comb top. Bore as r56: 6.1 snug, 21 deep, 5.55 rim lip. Each bore leans 20°
going in toward the butt plate (the same direction as r56 in the world, so a round settles in when the rifle is carried
muzzle up; leaning toward the trigger here would let it fall out). Checks: `chk_round_wall` (4.2 mm to the cheek side),
`chk_round_top`, `chk_round_comb`, `chk_round_bungee`, `chk_round_window`, `chk_round_rims`. The main body is solid
again and the flutes and marking band run to `marking_start - 10 mm` as before r56. Invariants `spare-round-bores`
(rear stock) and `spare-rounds-main-body-closed`.

## 18. Sling slot in the hand stop (Darren 2026-12-07, r59)
The separate sling clamp plate is gone: the hand stop is one printed piece, `handstop_height` 32 (25 + the old 7 mm
plate), so its outline and IBU depth are unchanged. The sling's end tab slides in from the rear into a slot inside the
hand stop (`sling_slot_w` x `sling_slot_h`, slide fit, semicircular front end at `sling_tip_x`). A centre channel as
wide and tall as the brass grommet (`sling_chan_w`, `sling_chan_h`) runs from the mouth to the bolt line, so the raised
grommet slides in; then one DIN 7984 M5 x 20 (`sling_bolt_len`) goes up from a `sling_cbore` recess in the underside,
through the eyelet, into a captive ISO 4032 nut whose height follows the bolt length (`sling_nut_y`).
- `SLING_TYPE` / `sling_type` picks the preset in `SLING_TYPES` (1 Larsen, 2 Anschütz): tab width and thickness,
  hole, tip-to-hole, grommet diameter and total height. The fit app sends `cad_parameters.sling_type`
  (`larsen` / `anschutz`); the loader writes `sling_type` and the build uses it unless `SLING_TYPE` is set.
- Checks: `chk_sling_ibu` (tab <= 40 mm, IBU), `chk_sling_wall`, `chk_sling_chan`, `chk_sling_nut`, `chk_sling_top`,
  `chk_head_sling`, `chk_depth_hstop`.
- Forend rise (Darren 2026-12-07): the drop-belly ramp under the forestock now ends one hand width behind the hand stop
  (`belly_x1 = handstop_position - prone_hand_length`, `prone_hand_length = m_J`, form letter C) and keeps its 32 mm
  length (`belly_x0 = belly_x1 - 32 mm`), so it moves with the hand stop. `chk_rise_split` keeps 10 mm of full-depth
  forend ahead of the front joint. The spare-mag slots (Y -20 to -29.5) stay clear of the 50 mm underside.
- Spare-mag pad (Darren 2026-12-07): a 5 mm raised pad (`mag_pad_h`) runs round the whole row of spare-mag slots on
  the mag side, 6 mm border above and below, 5 mm at the ends (`mag_pad_end`, clear of the front joint), 8 mm corners,
  2 mm edge round, 1.5 mm blend. The slot mouths are on the pad face (`mag_mouth_z`), still 42 deep from the mouth, so
  the mags sit the same but reach 5 mm less deep into the forestock. Tab and nub positions are measured from the mouth,
  unchanged. Checks `chk_mag_pad_joint`, `chk_mag_pad_lead`; invariant `mag-pad`; slot invariants moved 5 mm out.
- Spare-mag row moved 20 mm forward (Darren 2026-12-07): `mag_holder_start` 222 -> 242, so the rear slot and pad are
  no longer tight against the front joint seam (27 mm of plain side behind the pad). 31 mm left before the nose
  (`chk_slots_handstop`). The 222 was the r2 position, never a constraint. Slot invariants moved 20 mm forward.
- Open: Larsen and Anschütz tab sizes are placeholders (old Biatar 40 x 3.5, 5.5 hole 17 from the tip; grommet 12 x 5.5
  assumed) until Darren measures them.

## 19. Bungee cleats point down, clip-in cover (Darren 2026-12-07, r60)

Darren: the bungee ends should come down, not sideways, and the cleat cover had no way to be fixed on.

- **Down = toward the butt plate** when the rifle is carried muzzle up. Both V-jam cleats now run from their wells
  toward the butt (`bcl_len` along -X), side by side, so the tails hang down. Cords still enter through the two 9.5
  holes, 28 c-c, on the harness side.
- **Moved (swept fork):** `bungee_x_fork` -276 -> -265 (`fork_core_x - 25`) so the longer cover clears the window tip;
  `bungee_y_fork` -40 -> -46 (`round_y0 - 29`) so it stays 4 mm under the spare rounds. The hidden skeleton keeps
  `bungee_y_skel` (= `rear_tongue_y`) and moves to `rs_win_front_x + 20`.
- **Clip-in cover** (`clip_cover`, replaces the flat snap plate and `snap_bead`): two hook tabs on the butt end go under
  a `clip_lip_t` lip; the front end is a `clip_bar_w` bar with a `clip_slot_w` release slot behind it and a ramped
  (`clip_ramp`) bead that clicks under the front lip. Fit: tabs in first, press the front down. Remove: key or
  cartridge tip in the slot, lever the bar toward the butt, lift.
- Checks: `chk_clip_depth`, `chk_fork_bungee_win`, `chk_fork_bungee_under` (now at the cover's front end),
  `chk_round_bungee` (now vertical, cover below the bores), `chk_bungee_win` (skeleton).
- Option sketch: project files `design/bungee-cleat-r60/cleat-options.png`. Rejected: one M3 screw; cords out the underside.
- **r61 (Darren 2026-12-07): the tails need a way out.** In r60 the channels ended blind inside the rebate, so the
  cover could not close over the cords. Each channel now runs on as an open, round-ended groove, full cleat depth and
  `bcl_wide` wide, `bcl_exit` past the cover's butt end; the tail leaves under the closed cover toward the butt. The
  hook tab now sits only between the two grooves (`clip_tab_half`, `chk_clip_tab`). `bcv_tail` sets the groove reach;
  `chk_fork_bungee_win` / `chk_bungee_win` now check the groove ends. Hidden skeleton cords at `rs_win_front_x + 27`.

### r62 (Darren 2026-12-07): pass-through with a clamp bar, replaces the cleat and cover

Darren: r61 was too complicated; he sent a photo of his factory stock. The two cords pass straight through the butt
(9.5 holes, 28 c-c, rounded on the harness side) and run down the back face toward the butt plate in open grooves
(`bcp_groove_d` deep), converging side by side (`bcp_cord_dy`) over `bcp_conv`. A printed PAHT-CF clamp bar
(`bungee_clamp`, `bcp_bar_w` x `bcp_bar_l` x `bcp_bar_t`, round ends) sits flush in a pocket across both cords and
presses each `bcp_squeeze` into its groove. Two DIN 7984 M5 x 20 low-head bolts outside the cords (`bcp_bolt_dy`), heads
in 4 mm counterbores, go into ISO 4032 M5 nuts in hex pockets on the harness face (`bcp_nut_z`). The grooves run
`bcp_tail` past the bar to a round end where the tails leave. The V-jam cleats, clip-in cover and every `snap_*`,
`clip_*`, `bcl_*` and `bcv_*` parameter are gone. Fork cords at `fork_core_x - 5` (X -245); the grooves end just ahead
of the window tip. The hidden skeleton butt gets no cord holes: there is no room for this layout between its front
window and the wrist flare (rework it if `butt_type` 1 comes back). Checks: `chk_bcp_nut_recess`, `chk_bcp_wall`,
`chk_bcp_groove_wall`, `chk_fork_bar_under`, `chk_fork_bungee_win`, `chk_fork_bungee_under`, `chk_round_bungee`.

### r63: spare rounds and bungee clamp raised 5 mm

Darren (2026-12-08): the bungee clamp sat too close to the underside of the butt. The spare-round row centre moves from 15 to 10 mm below the comb top (`round_y0`), and the cord pair follows it (`bungee_y_fork = round_y0 - 29`). Clearance from the lower cord hole to the underside goes from 1.2 to 6.2 mm, and the comb above the bores keeps 7 mm (4 mm round included). The spare-round-bores invariant now locks the 10 mm depth, and the pytest mutation baseline is r63. Clean build, 83/83 invariants, 108 tests.

## 20. One module per part, partial rebuilds (2026-12-08)

Darren: every change rebuilt the whole stock (about 5 minutes). The single script is now a package, `stock_build/`,
with one module per part, still building into one Fusion document. The geometry is unchanged (checked against r63,
below).

| Module | What it builds |
|---|---|
| `params.py` | every User Parameter the build writes (`DEMO_PARAMS`), `OBSOLETE_PARAMS`, the block, butt and sling presets, `FUSE_*`, `MARKING`, `STOCK_REVISION` |
| `outline.py` | shared outline expressions: the 22 outline points, `gf`, `gb`, `lf`, `strut_y`, `rib_hit` (no Fusion calls) |
| `builder.py` | `Builder`: the sketch, extrude, fillet and edge helpers, the parameter writer and the stage runner |
| `skeleton.py` | the side outline with the two split lines, and the swept-fork outline |
| `rear_stock.py` | both butts (visible and hidden), rear tail, bungee pass-through and clamp pocket, windows, spare rounds, strap hole |
| `main_body.py` | blank, belly, cradle pocket, inlet openings, pillar bores, flare, barrel channel, sockets and seals, flutes, joint bolt holes |
| `forestock.py` | blank, nose, belly, barrel channel, front tail, mag pad and slots, harness boss, front bolt hole |
| `hand_stop.py`, `lower_unit.py`, `action_cradle.py`, `bungee_clamp.py`, `hardware.py` | one component each |
| `marking.py` | name, club and serial on the main body (its own stage: the serial reads every parameter) |
| `assembly.py` | the cuts that need two parts (hand stop nested under the forestock, the lower unit's pocket in the main body), `FUSE_*`, colours, hiding the other butt |

- **Stages.** Each module is one stage: a run of timeline features. After a stage the design stores (attribute group
  `stock_build`) its features' entity tokens and a fingerprint: the module's code plus `builder.py` and `outline.py`,
  its non-parameter settings (`BUTT_TYPE`, `FUSE_*`, marking text) and the value of every user parameter its
  expressions named. `run('')` deletes and rebuilds only the stages whose fingerprint changed, plus the stages that
  depend on them: the skeleton feeds the rear stock, main body and forestock, the main body feeds the marking, and the
  assembly follows any rebuild. A design built by the old single script, or one whose recorded features are missing,
  is rebuilt in full. `STOCK_REBUILD=full` forces a full rebuild, `STOCK_PARTS=hand_stop,main_body` forces those parts.
- **Parts stay independent.** A part's features only use its own bodies, the parameters and the skeleton; anything that
  needs two parts is in `assembly.py`. Three cuts moved to the end for this (hand stop nest, lower-unit pocket,
  marking): each only follows other cuts on the same body, so the result is the same.
- **Checks still cover the whole assembly.** The report lists every body, IBU depths, every `chk_*`, timeline health,
  and the skipped rounds and notes of every stage (stored with it, so a part that was not rebuilt still reports its
  last build), plus `rebuilt this run`. New cross-part check: `joint section` compares the outer section of the two
  parts just either side of each joint face, and `joint mismatch` must read `none` (0.5 mm tolerance). Invariants and
  the snapshot diff run on the exports as before.
- **Proof of no change.** An offline trace (the old and new code against a stubbed Fusion) runs the same operations,
  in the same order, on every part, apart from the three cuts above. In Fusion (Darren's r63 design, 2026-12-08): a
  full build matches `exports/r63` part for part (`compare_exports.py`: SAME GEOMETRY), 83/83 invariants, every body
  valid, `joint mismatch: none` (rear joint sections agree to 0.11 mm, front 0.00). Timings: full 216 s, no change
  67 s, main body only 92 s, lower unit only 71 s. A main-body-only rebuild gives exactly the full build.
- **Known: one unstable corner.** A lower-unit-only rebuild can land on a second, equally valid result at the trigger
  slot's front corner, where the lower unit's top meets the main body (y -50 to -49): about 6 mm³ moves between the
  lower unit and the main body. The old single script does the same: run with its sketch-point nudge counter started
  at 3 instead of 0 it gives exactly that result. Both results pass every check; making that corner deterministic is
  a follow-up. Until then, run `STOCK_REBUILD=full` before exporting parts to print.
- **`compare_exports.py`** checks two exports part by part (volume, bounding box, symmetric difference of the solids,
  hardware, parameters); use it whenever a code change must not move geometry.
- Fixed on the way: with `BUTT_TYPE = 1` the old script stopped (`tag` undefined in the skeleton butt's window sketch).
  Unused helpers `nut_slot`, `x_hole`, `hw_x`, `hw_nut` are gone.

## 21. Option B: halves, joint tubes, sketches in their own parts (Darren 2026-12-08)

Goal: no outside face on the plate or on a support, and more strength for the prone sling (down) and the harness
(sideways, between the forestock boss and the bungee clamp). Concept sheets: project files
`design/print-strength-options/` (A to D; Darren chose B).

- `OPTION_B` (params.py, env `OPTION_B=0` to turn off) runs the last stage, `stock_build/option_b.py`. Off, the design is
  the per-part build exactly (same bodies, volumes and joint sections as r63).
- Rear stock, main body and forestock are split on their centre plane (`cast_z` for the butt) into `<part>_left_half`
  and `<part>_right_half`. Each half prints cut-face down. The hidden alternative butt is not split. Lower unit, cradle
  and hand stop stay whole (they join the main body / forestock for printing).
- Tubes, one per half: front 12 x 1.5 x 90 at Y -26, Z +-15, X 147 to 237; rear 8 x 1 x 68 at Y -29, Z +-15.5, X -122 to -54.
  Bodies in `hardware_tubes`. `chk_ob_*` keep them clear of the barrel channel, tongues, nut slots, cradle, trigger
  pocket, mag slots and the butt flare. The rear pair is short because the wrist narrows to the 25 mm butt.
- Cross bolts (`XBOLTS` in option_b.py): DIN 7984 M5 head recessed on the face side, captive ISO 4032 nut 1 mm under the
  mag-side face; tip flush with the nut. A bolt that removes less than its full volume is reported in `notes:`.
- Per-component layout: every sketch and construction plane is made in the part's own component (`Builder.home`,
  `with b.at(occ):`), all components at the design origin (trigger frame). Each outer part draws its own copy of the side
  outline; `layout` holds the reference copy. Assembly adds as-built rigid joints (main body grounded; rear, fore,
  cradle, lower unit, hardware and layout to it; hand stop to fore; clamp to rear; tubes to main).
- Cross bolts after Darren's review (2026-12-08, `build_ob2.log`, `views-ob2/`): main 160 / -46 and 145 / -40 (above the
  marking band's end, away from the bottom); fore 228 / -46 and 351 / -32 (between the mag row and the harness boss; no
  bolt in the nose); butt 2 in the core plus one in the comb beam above the window (`ob_xb_comb_*`).
- Strap dowel: the prone-strap hole is now a connector, an 8 x 1 x 21 aluminium tube trapped between 2 mm printed lips
  across both butt halves (`ob_sd_*`); its 6 mm bore is the tie-off hole and the cord still runs on the printed rounds.
- Short front key (Darren 2026-12-08, `build_ob3.log`, `views-ob3/`): with `OPTION_B` the front dovetail is 25 x 12
  (was 45 x 16, `OPTION_B_PARAMS` in params.py) and the front bolt sits 12 mm behind the face on it. The tubes are
  bonded in the main body only and slide (`ob_ft_fit`) into the forestock and butt, so both joints still come apart.
- First build: `build_ob1.log`, views `views-ob1/` (11 and 12 show the right halves' cut faces and the tubes).
- Flipped joints (Darren 2026-12-08, `build_ob5.log`, `views-ob5/`): both short keys (25 x 12) come out of the main
  body; the sockets and seal grooves are in the rear stock and forestock (`b.socket` / `b.seal` in builder.py). The
  front bolt goes up through the forestock into the key (`fjv_x` = front_split + 10, nut from the barrel channel). The
  rear key is held by an M5 x 40 cross bolt across the rear stock's socket walls and the key (`ob_rk_x`); the forestock
  has the same through its front key (`ob_fk_x`). The grip bolt now only holds the lower unit (main body solid there).
  Main bolts: 207 / -46 (between the IBU marking surface and the joint, `chk_ob_xb_mark`) and the wrist -96 / -44.
  Fore: key bolt 234 and one ahead of the harness boss (`ob_xb_nose_x`). Main body halves are 373 long: they go on the
  plate at about 37 degrees.
- Hand stop (all builds, 2026-12-08): 45 wide, near-semicircle rear (`hs_rear_r`), sling hole 20.5 from the tab tip
  (ported from PR 46), and it drops 25 mm below the forend (`handstop_height`, was 32) with an M5 x 16 sling bolt.
- Review fixes F-01 to F-10 (Darren 2026-12-08, `designs/biathlon-stock/review/fable-review-findings.md` §7,
  `build_ob7.log`, `views-ob7/`):
  - F-01: both action pillars are bonded with a keyed structural epoxy (PARTS item 16). No geometry change.
  - F-02: spare-mag row from X 252 (`mag_holder_start`, was 242); front tubes stay 90 mm, X 150 to 240;
    `chk_ob_ft_mags` measures to slot 1's deep rear corner (the slot leans 7 degrees toward the butt).
  - F-03/F-04: check rows fixed (`chk_rjg_tail_tip` now guards the rear key behind its cross bolt, sling nut, rear tubes
    at Z +-16); `wrist_under_y` and `plug_x0` pinned so the guard, block and trigger floor stay where r63 has them.
  - F-05: with `OPTION_B` the lower unit, cradle and hand stop are fused into their segment (`FUSE_*`) before the
    split, so each half prints as one piece with its share of them, cut face down.
  - F-06: the removable parts' tube bores print `ob_ream` (0.3 mm) undersize on the face side and are reamed to 12 H7 /
    8 H7; the mag-side bore of each pair has `ob_tube_play` (0.2 mm) so the pair cannot bind. The rear tubes are
    alignment pins; the rear key and its cross bolt carry the rear joint.
  - F-07 load cases (no geometry change; proof-load a printed joint pair, PETG first, before PAHT-CF): 250 N at the
    hook tip (5x shock, 87 N·m about the rear joint), harness 221 N at the front boss (about 22 N·m sideways at the
    front joint), prone sling 150 N at 45 degrees with the forestock free (about 17 N·m at the front joint).
  - F-08: `bungee_d` is `[manual]` 8 mm again (a stale 9 mm sat in Fusion); the report now prints
    "parameter differs from params.py" and the `measured-params` invariant locks bungee_d, grip_length and the mag row.
  - F-09: grip 100 mm, its own row (no longer = J); ISO 4762 M6 x 120 grip bolt, 93 mm pillar, `rjg_x` pinned at
    -80.5; `chk_depth_grip` is now the report row `grip_base_depth`; invariant `ibu-depth-140` starts at `grip_front_x`.
  - F-10: the marking invariants need a fully closed surface over the whole 50 mm (Y -47 to -7) and no bought part
    within 2 mm of it; mag-slot, guard, depth and marking boxes follow their parameters.

## 22. Option C: aluminium backbone (Darren 2026-12-08)

Goal: the heart (main body with cradle, mag well, trigger well) and two 20 x 20 slot-6 aluminium beams carry the load;
the forestock and rear stock are bodies that slide over the beams and screw to them. Concept sheets: project files
`design/option-c-backbone/` (Darren chose C1, the main body is the heart).

- `OPTION_C` (params.py; on by default on this branch, `OPTION_B=1` selects option B instead, `OPTION_C=0` with
  `OPTION_B=0` is the per-part build) runs the last stage, `stock_build/option_c.py`. Any option forces a full rebuild.
  Build it in its own Fusion document ("Biathlon Stock Option C").
- One cut of a 500 mm bar at 330 mm (Darren 2026-12-08): front beam 330 (X 140 to 470, centre Y -29), rear beam the
  rest, about 168 (X -236 to -68, centre Y -36; the channel takes 167 to 169). The rear beam stops ahead of the bungee
  holes; the bungee clamp keeps its captive nuts.
- Sockets and channels are the profile plus `oc_fit` 0.2 mm per side, with printed ribs filling the slot openings
  (Darren: no gap between print and extrusion): heart top, bottom and plate side; forestock top and mag side; rear stock
  top and cheek side. The slots the screws use stay open. Beams reach 75 mm (front) and 72 mm (rear) into the heart; screwed since 2026-12-09 (below), epoxied before.
- No dovetails, seal grooves, joint bolts, grip bolt, pillar, tubes or centre split. `rear_split` is -140 (was -108), so
  the rear stock is 315 tall and prints upright on its joint face; the 355 mm heart goes on the plate turned. Behind the
  wrist heel the main body follows the fork's core line (`main_heel_core`) so the joint is flush.
- Forestock 40 mm longer (`forend_tip` 495, `tip_depth` 45) so the floor runs under the front beam to its end.
- Screws: DIN 7984 M5 into drop-in T-nuts, tip `oc_tip` 5 mm inside the slot, all heads recessed: F1 X 228 x 20, F3 X 300
  x 10, sling bolt x 35 up through the fused hand stop (no captive nut), F4 x 16 through the harness track's floor (the
  harness module sits on the beam's centre line, `mini_y` = `oc_fb_y`; its lower wall is `oc_boss_low` 5 so the boss
  stays above the belly facet's round), R1 X -157 x 12 from the mag side, R2 X -190 x 12, R3 X -226 x 20.
- Rear stock: thicker core (`oc_pad_w` 32, IBU cheek limit 40) round the beam, X -240 to -160.
- Spare mags: the side-loading slots crossed the beam, so the four slots (same 36 x 9.5 x 42, 7 degree lean, tab and nub)
  load from the top in a raised pad on the mag side (`forestock.mags_top`, `oc_mag_z0`, `mag_pad_h` 6.5).
- The assembly stage fuses every hand-stop body into the forestock (the mag pad can split the nest cut).
- Builds: oc1 (4 faults), oc2 (harness boss corners skipped), oc3 clean (2026-12-08, `build_oc3.log`, `views-oc3/`).
  oc4 clean with the V-slot ribs (cfb2547; about an hour to rebuild; `build_oc4.log`, `views-oc4/`, `exports/oc4/`).
  Invariants: `exports/oc4/invariants-oc4.md`, 100 of 100 (option C checks use `needs_param: oc_mag_z0`).
- Profile and nuts (Darren's photos 2026-12-08, rounded to the manufacturer's sizes): 20 x 20 V-slot, 9.2 opening at
  the face narrowing at 45 degrees to a 6.2 throat, 6 deep; the ribs fill the V (8.8 root, 5.8 tip, 1.5 high). M5
  slide-in T-nuts 15 x 10 x 4.2: they go in from each beam's free end before the forestock / rear stock slides on.
- No legacy elements (Darren 2026-12-09): the first document was a copy of option B and every full rebuild left its
  old component set behind (6 sets, 65 empty components with their sketches, about 1100 of 1617 timeline items, an
  hour per build). Now `Builder.clear()` removes everything with the timeline at its end, option C makes no
  `hardware_tubes` or hidden-butt component, and 123 legacy parameter rows (dovetails, seals, joint bolts, tubes, cross
  bolts, parked checks: `OPTION_C_DROPPED`) are neither written nor kept. The rows are ordered by dependency and
  `blk_front_x` has a row, so a new empty document builds. Clean document: "Biathlon Stock Option C clean" (oc6,
  cdc0ac0, 11 components, 448 timeline items, 619 parameters, 210 s; `build_oc6.log`, `views-oc6/`, `exports/oc6/`,
  invariants 100 of 100). Same geometry as oc4 except the debossed serial (it is hashed from the parameters).
  The loader's three IBU rows (`chk_depth_block`, `chk_depth_guard`, `chk_cheek`) were copied in by script: a new
  document needs the loader run, or those rows copied, before the build.
- Beams held by screws, no epoxy, nothing through the extrusion (Darren 2026-12-09; the oc7 cross pins are gone): heart
  sockets are a slip fit (`oc_sock_fit` 0.1 per side). DIN 7984 M5 x 12 side screws into T-nuts in the side slots:
  `oc_hf_x` 207 both sides (just ahead of the IBU marking surface), `oc_hr_x` -104 on both sides (rear beam; Darren
  2026-12-09: every side screw has a twin at the same X on the other side, R1 too); plus M5 x 20 up from the underside at X 150 into the front beam's bottom slot.
  Their holes open the printed ribs. Checks `chk_oc_hs_*`, `chk_oc_hf_*`, `chk_oc_hr_split`, `chk_oc_tf_*`.
- Bolt caps (Darren 2026-12-09): every exposed screw head (heart 5, F1, F3, sling bolt, R1 both sides, R2, R3; not F4, under the harness
  block) gets a printed snap-in cap, component `bolt_caps` (`oc_cap_*`): a 2 mm disc 0.3 past the head, bead into a groove in
  the counterbore wall. Seat checks now use `oc_cap_recess` (cap at least 0.2 inside the surface); R1 x 12 -> x 10.
  `fits-h2s` skips `bolt_caps` (loose discs exported in place).
- Marking (Darren 2026-12-09): name, club and serial moved off the main body onto the spare-mag pad's outer face
  (`mark_face` = `mag_mouth_z`, band X 252 to 420, lines centred on the pad); the marking stage cuts the forestock.
- oc7 (r64, 2026-12-09, superseded by the screws and caps above, not yet rebuilt): cross pins and marking plus the grip scallop, flute removal and flared bungee slot from
  `claude/option-c-grip-scallop` (a5fc8d7). Clean report, 492 s full rebuild; invariants 100 of 100
  (`out/invariants-oc7.md`); `build_oc7.log`, `views-oc7/`, `exports/oc7/`.
- oc8 (r65, 2026-12-09): screws into T-nuts (symmetric), 12 snap-in caps, grip scallop X 35-148. Clean report, 463 s;
  invariants 100 of 100 (`exports/oc8/invariants-oc8.md`); `build_oc8.log`, `views-oc8/`, `exports/oc8/`. Cap sketches must
  live in the caps component (`b.at(caps)`), or the extrude fails with `bSet`.
- Zero supports (Darren 2026-12-10, not yet built): the print guide (Claude Doc "Option C print guide (Bambu H2S)", project
  files `design/print-guide-option-c/`) found that every channel's flat end and the heart sockets' up face drew support,
  because Bambu Studio supports bridges past its 10 mm "Max bridge length". Picked changes: D1 a 45 degree roof past each
  channel's closed end (forestock pyramid `oc_end_roof_f` 9.7, rear stock 6 mm chamfer to an 8 mm flat clear of the
  bungee slot); D2 `oc_roof_gap` 0.2 more on the heart sockets' up face (bridge sag; the V ribs still locate the beam);
  D3 45 degree wedges ahead of the mag pad's rear end and the harness boss's rear face, and a 45 degree chamfer on the
  outer corner of the lips' rear ends (lip chamfer later dropped, Darren 2026-12-10) (`forestock.ramp`, check `chk_mag_ramp_joint`); D4 the hand stop prints apart
  (`FUSE_HANDSTOP = False` under option C): the nest cut still shapes its top, slivers left beside the belly facet are
  removed, a 30 x 12 x 4 key on its top sits in a pocket (0.15 per side) in the forestock's underside, and the M5 x 35
  sling bolt now passes through both parts (`hs_key_*`, `chk_hs_key_roof`); D6 the fork window's rear corner points at
  the butt with 45 degree rear edges (window area about 2700 to 1180 mm2) and the top hook falls to the comb at 45
  degrees (`top_hook_fall` 35). Print positions unchanged: main body right side down, forestock and rear stock upright;
  the hand stop prints on its side.
- Open: the exploded views do not pull option C's parts apart.

## Files
| File | Purpose |
|---|---|
| `stock_params.py` | Registry and resolver (stdlib only), the parameter source for both models. CLI preview, `--csv` for ParameterIO, `params_from_fit()` for part.py |
| `fusion_load_params.py` | Fusion script: create or update User Parameters from a fit record |
| `fusion_build_demo.py` | Fusion script: builds the stock from `stock_build/`, only the parts that changed (§20) |
| `stock_build/` | the model: `params.py` (every parameter), `builder.py`, one module per part, `marking.py`, `assembly.py` (§20) |
| `compare_exports.py` | proves two exports hold the same geometry, part by part (§20) |
| `test_build_stages.py` | stage order, dependencies and what a partial rebuild takes along (no Fusion needed) |
| `fusion_render_views.py` | Fusion script: saves the review images (sides, top, bottom, isos, exploded) |
| `fusion_balance.py` | Fusion script (read-only): mass and centre of gravity of the assembled rifle against the standing block |
| `make_param_table.py` | Regenerates `PARAMETERS.md` |
| `PARAMETERS.md` | JSON field → Fusion name, unit, expression |
| `test_stock_params.py` | Tests (no Fusion needed) |
| `fusion_export_bodies.py` | Fusion script (read-only): one STL per component, bought parts under `hardware/`, `params.json` |
| `invariants.yaml` / `invariants.py` | Locked design invariants and the checker (CLI writes a Markdown report) |
| `test_invariants.py` | One pytest per invariant, plus mutation tests |
| `snapshot_diff.py` / `test_snapshots.py` | Soft visual diff against `../views-golden/`, with overlays |
| `samples/fit-sample.json` | Sample export from biathlon-fit-pwa 1.0.0 (placeholder values) |

## Running it
```bash
python3 designs/biathlon-stock/fusion/stock_params.py designs/biathlon-stock/fusion/samples/fit-sample.json
```
In Fusion: create a new design, go to Utilities › Scripts and Add-Ins, click **+**, choose this folder, run
`fusion_load_params`, and pick the JSON. Through the MCP: send `fusion_load_params.py` with
`FIT_JSON` set to the absolute path of the record.
