# Biathlon stock: handoff notes for whoever changes the design next

Read this before touching the build. The longer history is in `README.md` §10 and §11; the module layout is §20.

## Where things are
- `fusion_build_demo.py`: the script Fusion runs. It loads the `stock_build/` package and rebuilds only the parts
  whose code or parameter values changed (README §20). `STOCK_REBUILD=full` rebuilds everything,
  `STOCK_PARTS=hand_stop,...` forces parts.
- `stock_build/params.py`: `DEMO_PARAMS` (name, unit, expression, comment), `OBSOLETE_PARAMS` (names to delete), the
  block, butt and sling presets and the `FUSE_*` switches. `stock_build/<part>.py`: one module per part, each with
  `build(b)`; `builder.py` holds the shared helpers (`b.through`, `b.drill`, `b.xz_sketch`, `b.dovetail`, ...).
  Anything that needs two parts goes in `assembly.py`, never in a part module.
- `stock_params.py`: the parameter registry and the action presets (`ACTIONS`). `PARAMETERS.md` is generated from it.
- `fusion_render_views.py`: saves the standard views. `fusion_balance.py`: centre of gravity estimate.
- `invariants.yaml`: the locked design invariants (unit tests for the geometry). `snapshot_diff.py`: soft visual diff.
- `../PARTS.md`: every bought part. `../brief.md`: requirements. `../part.py`: the older build123d model (not current).

## How to change and check
1. Edit `stock_build/params.py` and the part's module. Never edit the live Fusion timeline or user parameters by
   hand: recorded rounds break. Always rebuild from the script. A part module may only use its own bodies, the
   parameters and the skeleton sketches; read a parameter through `b.ev`, `b.vi`, `b.evu` or `b.pv` (never
   `userParameters` directly), or a later change to it will not trigger that part's rebuild.
2. Rebuild in Fusion through the Fusion MCP `script` call: load `fusion_build_demo.py` with importlib and call
   `run('')`, then the same for `fusion_render_views.py` (set `STOCK_VIEWS_DIR`). Only the changed parts rebuild; a
   full run takes about five minutes and can outlast the MCP timeout; it still finishes. Write stdout to a log file
   and wait for the `build time:` line. The log's `rebuilt this run:` says which parts were rebuilt.
3. A build is good only if the report shows every body `valid=True lumps=1`, `chk_* below zero: none`,
   `joint mismatch: none`, `timeline problems: none` and `skipped rounds: none`. `notes:` lists soft results (a round that took a smaller
   radius, a kink left sharp); read them. Then look at the rendered views.
4. Export with `fusion_export_bodies.py` (`STOCK_EXPORT_DIR` = `../exports/rNN`), then
   `python3 invariants.py --export ../exports/rNN --report ../out/invariants-rNN.md`. Every check must pass before
   a commit; a failure names the constraint it broke. Then `python3 snapshot_diff.py --candidate ../views-rNN` and
   look at any flagged overlay (soft, never blocks). README §13. For a code change that must not move geometry,
   `python3 compare_exports.py ../exports/rOLD ../exports/rNEW` must say `SAME GEOMETRY`.
5. `python3 make_param_table.py`, run `pytest` here, update `README.md` and `PARTS.md`, commit.

## Rules that bite
- A new parameter must be defined above every parameter that uses it. A unitless parameter cannot be evaluated
  as millimetres (`mag_side * 1 mm`).
- A convex profile corner needs a radius of 0 or at least the edge round. A round needs a face taller than itself.
- Frame: X forward along the bore, 0 at the trigger. Y up, 0 on the bore. Z to the shooter's right.
- Bought parts get round sizes (Darren 2026-11-30). A pillar, tube, rod or anything cut to length is a whole millimetre
  (32, not 31.234): make the cut length the parameter and derive the printed geometry from it, never the other way round.
  Bolts are catalogue lengths. Fit clearances stay as calculated; they are printed, not bought.
- Rebuilds cost credits. Batch changes, one rebuild per request where possible. A change to `builder.py` or
  `outline.py` rebuilds every part; a change to the skeleton rebuilds rear stock, main body and forestock.

## Decided. Do not revert
- Only stock length, cheek height, hand stop, harness positions, spare-mag side and the grip (girth M, length J,
  palm swell G; plus thumb room N) follow the athlete. r59: the forend rise behind the hand stop follows hand width J (one hand
  width behind the hand stop, README §18), and the sling slot follows `sling_type`. Everything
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
- Standing block (Darren 2026-11-30, r54): guard + top 10 mm of the block are a fixed mount point; the block below
  it is a variant chosen by `standing_block_type` (1 slab, 2 palm saddle), joined and printed as one piece.
- Harness: a raised boss on the forestock side opposite the mags, with a T-slot, mouth toward the butt, stop toward
  the muzzle, at the measured position. No rail, no through-hole, no added part.
- Behind the action the stock stays below the bolt for its 45 mm travel plus thumb room.
- Butt (Darren 2026-12-04, r58): `butt_type` picks the visible rear stock (set `BUTT_TYPE` before the build, default 2).
  Both are built every time; the other one is kept as a hidden component (`rear_stock_skeleton` or `rear_stock_fork`,
  lightbulb off, skipped by the export, the renders and the balance). 2 = swept fork (concept B): solid core from the rear
  joint to a fork node, open belly under it, one rounded teardrop window, a 20 mm lower arm sweeping into the hook root
  (`fork_*`, `chk_fork_*`, README §17). 1 = skeleton (unchanged):
  one thickness, two rounded windows, rounded struts, plate post follows the butt plate curve.
  Darren 2026-11-28 (r48): body and struts 25 mm (`butt_w`), a 40 mm plate flange (`plate_w`); bottom hook reach 80,
  tapering to 10 mm wide below the toe; top hook reach 36 (2026-11-29: shortened from 82 / 44 so the rear stock fits
  the H2S lying on its side).
- Length of pull (`lop`, 355) runs to the butt-plate centre; `lop_heel` places the concave plate's heel and toe.
- Spare-mag slots (r59: mouths on a 5 mm raised pad round the whole row, Darren 2026-12-07): 36 x 9.5 x 42 mm deep from the mouth, row from X 242 (r59, 20 mm forward of the seam), 4 mm corners, rounded mouths, axis tilted 7° toward the butt (base plate
  flush), a printed flex tab with a nub in each; on the side away from the face. No indents opposite.
- Rear harness = the two 8 mm bungees only, through 9.5 holes 28 c-c. r62 (Darren 2026-12-07, from his factory stock):
  simple pass-through, cords run down the back face in grooves under a printed clamp bar held by two DIN 7984 M5 x 20
  into captive M5 nuts (`bcp_*`). The r60/r61 cleat and clip-in cover are gone; ignore the r60/r61 notes below. r60 (Darren 2026-12-07): both cleats point toward the butt plate (down when carried muzzle up),
  never sideways; the cover hooks in at the butt end and latches at the front (`clip_*`). r61: the tails leave
  through open grooves past the cover's butt end (`bcl_exit`), so the cover closes over the cords. README §19.
- Hand stop is its own component, joined to the forestock for printing (FUSE_HANDSTOP, r55). No screws, no tenon.
  r59 (Darren 2026-12-07): no separate sling clamp plate; the sling tab slides into a slot inside the hand stop with a
  grommet channel, one recessed M5 bolt up through it. `sling_type` (1 Larsen, 2 Anschütz) from the fit app sets the slot. README §18.
- No snag: every fastener head or nut is recessed. Every bought part is a real catalogue size, listed in PARTS.md.
- No thumb shelf on the grip. Action bolt positions are explicit.
- Marking (Darren 2026-11-29, r49): name, club and a derived serial debossed 0.6 mm on the main body's mag side below
  the flute, clear of the IBU marking surface. Option C (Darren 2026-12-09): on the spare-mag pad's outer face instead. Name/club from the fit record (`MARKING` overrides); serial from
  `stock_params.config_serial`. Bump `STOCK_REVISION` each revision. README §15.
- Spare rounds (Darren 2026-12-04, r58; replaces the r56/r57 main-body column): one horizontal row of six .22 LR bores
  in the swept-fork butt's comb, on the side away from the cheek (`round_side` = -`face_side`), X -202 to -252 at 10 mm,
  15 mm below the comb top, 21 deep, leaning 20° so a round settles in muzzle up. The main body is solid there again
  and the flutes and marking band run to their pre-r56 end. Swept fork only. Printed bores only, no holder.
- IBU: 140 mm depth below the bore (block, guard and magazine count), cheek 40 mm, marking surface from 150 mm.

- Option B (Darren 2026-12-08, branch claude/option-b-halves, README §21): halves on the centre plane, aluminium tubes
  across both joints, M5 cross bolts. Built in its own Fusion document, never in "Biathlon Stock Prototype". Every
  sketch and plane lives in its part's component; parts are tied by as-built rigid joints. With OPTION_B the front
  dovetail is a short 25 x 12 key (tubes take the bending); tubes are bonded in the main body only.
- Option C (Darren 2026-12-08, branch claude/option-c-backbone, README §22): two 20 x 20 slot-6 aluminium beams (one
  500 mm bar cut once at 330) held in the one-piece main body by M5 screws from outside into T-nuts (Darren 2026-12-09: no epoxy, nothing drilled through the extrusion, snap-in caps over every exposed head; README §22); forestock and rear stock slide on and screw to the
  beams with M5 into T-nuts. No dovetails, joint bolts, grip bolt, tubes or halves; top-loading spare mags; rear joint
  at X -140; forend tip 495. OPTION_C is the default on that branch. Own Fusion document "Biathlon Stock Option C".

- Zero supports (Darren 2026-12-10, print guide "Option C print guide (Bambu H2S)", README §22): goal is a design that
  prints with no support. D1 45 degree roofs past both channel ends (`oc_end_roof_f`, `oc_end_roof_r`); D2 +0.2 mm on the
  heart sockets' up face (`oc_roof_gap`, bridged roof); D3 45 degree wedges on the mag pad's rear end and the harness
  boss's rear face, chamfered lip ends; D4 hand stop printed apart (option C `FUSE_HANDSTOP = False`, supersedes r55 for
  C): held by the sling bolt, located by a key in a forestock pocket (`hs_key_*`), no new screws; D6 fork window's rear
  corner points at the butt with 45 degree rear edges (`fork_rtip_*`, `fork_win_u_*`, `fork_win_l_*`) and the top hook
  falls to the comb at 45 degrees (`top_hook_fall`). Rear stock stays upright (D5): 100 % infill behind the beam and a
  250 N hook proof load on a PETG print before PAHT-CF. The main body keeps supports only in the mag well, trigger
  pocket (locked action geometry) and under the grip/block flank.

## Still open (waiting on Darren)
Action thread depth (`act_thread_engage`, sets the bedding-bolt seat), safety-lever side (`safety_side`, assumed the
bolt side), harness neck width and stem thread, the front bedding bolt head 0.75 mm into the magazine path (holes moved
back 2 mm), mag tilt direction and nub depth (check at the test print), Larsen and Anschütz tab and grommet sizes (r59 placeholders), spare-round grip (r58: row of six in the butt comb; check the lip fit at the test print), fork harness bungee position (r58 moved it to X -276), top hook shape.
