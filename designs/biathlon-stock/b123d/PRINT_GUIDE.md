<!-- Repo copy of the Claude Doc "Option C print guide (Bambu H2S)", https://claude.ai/artifact/CebEMjS8KqrgXksvJicFmm
     (rev 16, 2026-12-20: STEP per part in print orientation; rev 15, 2026-12-12, matches build b1 print_export at PR 63 4550458: grip guard + standing block split, block dish dip and M5 x 20 lock, rear tab, countersunk top, hooked front tab, bore plug with the caps, hidden-face support rule). This file is what auto_export.py ships with every build as <version>_print_guide.md.
     Every design change that affects printing updates this file AND the doc in the same commit (HANDOFF.md step 6). -->

# Option C print guide (Bambu H2S)

> **Academic use only. Any real use is at your own risk.** This stock design has not been tested, certified or approved for use on a real rifle. A printed stock can crack, break or come loose, which could injure people and damage an action and barrel worth around US$6,000. No warranty of any kind, no liability, not legal advice. Read [DISCLAIMER.md](../../../DISCLAIMER.md) before printing, fitting or shooting.

Dec 14, 2026 · @Darren

## Summary

This guide matches build b1 (build123d, PR 57) and the print files its print_export writes. The beam cavities used to fill with support because every beam channel ended in a flat 20 mm roof, and Bambu Studio supports any bridge longer than its "Max bridge length" (10 mm by default). b1 fixes this in the design: the channel ends have 45-degree roofs, the main body socket roofs bridge with 0.2 mm extra clearance, and the hand stop prints as its own part. The forestock and rear stock now print with no supports. Since 2026-12-11 the grip and trigger guard are one separate part (grip guard) and the standing block slides onto the guard's front on a dovetail (standing block), so the main body no longer floats a grip and block flank above the plate. The main body cannot reach zero without changing the locked action interfaces; it keeps short supports inside the mag well and trigger pocket. The grip guard prints upside down on its stock face; its only support is inside the trigger opening, on the opening's floor (a less visible face). The standing block prints on its front face with almost none. Support marks are fine on hidden faces (internal faces, joints, pockets and faces covered by another part; Darren 2026-12-11), so geometry and print orientation are not changed to avoid supports there. Every visible face must print clean, at 45 degrees or steeper. PAHT-CF bridges cleanly up to about 40 mm ([Bambu PAHT-CF data sheet](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PAHT-CF_Technical_Data_Sheet.pdf)).

Template phase 2 (2026-12-12): the hand stop's top edges now stop 2 mm above the forend underside on one symmetric line (no 0.4 mm feather lip up the belly facet). It is a hidden joint face; orientation, supports and settings are unchanged for every part.

Where the supports came from, measured on the oc8 exports before the fix:

| Part, print position | Cavity | Roof the slicer supported | Support height inside the cavity | b1 |
| --- | --- | --- | --- | --- |
| Forestock, upright | Front beam channel, closed end at X 470 | 20.4 x 20.4 flat | about 255 mm, a tower up the whole channel | 45-degree roof, no support |
| Rear stock, upright | Rear beam channel, closed end at X -236 | 20.4 x 20.4 flat | about 95 mm | 45-degree roof, no support |
| Main body, on its side | Front beam socket, X 140 to 215 | 20.2 mm wide flat roof | about 35 mm, along the full socket | Bridge, blocker |
| Main body, on its side | Rear beam socket, X -140 to -68 | 20.2 mm wide flat roof | about 35 mm, along the full socket | Bridge, blocker |

The channel ribs (they stand into the bar's slots) are not the cause: their flanks are 45 degrees and print without support. They are why the old supports snagged: the trees wrapped round the ribs and locked in.

## Plates and placement

Print each large part on its own plate, so a failed print costs one part. The print files from print_export are already in these positions and turns; load them as they are.

### STEP or mesh

Each part comes three ways, all in the same print orientation and place on the plate: `.3mf`, `.stl` and `.step` (drive export: `front.step`, `mid.step`, `butt.step`, `handstop.step`, `grip.step`, `block.step`, `clamp.step`, `caps.step`; build folder: `out/b1/print/<part>.step`). The `.step` is the exact CAD solid rather than a triangle mesh. Import it in Bambu Studio (File > Import, or drag it in); Bambu Studio meshes it on import and shows a STEP import dialog where a lower linear and angle deflection gives finer, smoother curves (larger file, slower slice). Do not auto-orient a STEP either. For the main body, forestock and rear stock use the `.3mf` (File > Open Project): only it holds the strength zones ("Strength modifiers" below). The other parts have none, so there any of the three will do; supports, presets and settings are the same for all three.

Pictures of each part on its plate, in print orientation: `out/b1/print/plates.png` (all parts on one sheet) and
`out/b1/print/<part>.png`. In the drive export they are `print_plates.png` and `<front|mid|butt|handstop|grip|block|clamp|caps>_print_orientation.png`.

![Every part on its plate](out/b1/print/plates.png)

| Plate | Part | Position | Turn on the plate | Size on the plate (mm) | Overhang area |
| --- | --- | --- | --- | --- | --- |
| 1 | Main body (heart) | Bottom down, the underside ahead of the grip on the plate (the same for either hand; Darren 2026-12-14) | 34 degrees | 334.7 x 248.4, 61 tall | 172 cm² (about 82 cm² of it on visible faces, accepted: see below) |
| 2 | Forestock | Upright on its joint face, beam channel open at the bottom | none | 64 x 61, 279 tall | 25 cm² |
| 3 | Rear stock | Upright on its joint face, butt at the top | none | 50 x 210, 300 tall | 43 cm² |
| 4 | Hand stop | Upright, stop face on the plate (least overhang) | none | 45 x 29, 80 tall | 8.5 cm² |
| 6 | Grip guard (grip, trigger guard, mount plate, rear tab) | Upside down on its stock face, grip base at the top | none | 173 x 36, 106 tall | 20 cm² (17 of it the trigger opening floor, inside the guard) |
| 6 | Standing block | On its front face, palm saddle to the side | none | 39 x 34, 70 tall | 2.6 cm² (1.4 of it on hidden faces in the lock recess) |
| 4 | Bungee clamp bar | Flat | none | 12 x 43, 6 tall | 0 |
| 5 | 15 bolt caps and the bedding-bolt bore plug (ASA) | Flat, outer face down, 20 mm grid | none | 110 x 53, 15 tall (the plug; caps 2 tall) | 1.3 cm² |

The main body at 34 degrees leaves only about 2.5 mm a side along the plate's X edge (335 of 340 mm). Only a 34 cm² strip of its underside (X 50 to 212) touches the plate and the wrist behind the grip stands on support, so watch the first layers: use no brim or 2 mm at most, add mouse ears (brim ears) at both ends, glue the plate and soak the chamber the full 15 min. The caps are ASA, so they run on their own plate or with other ASA parts.

Why these positions:

- **Main body bottom down** (Darren card 2026-12-14, "bottom down as is"; was right side down). Both sides print as walls with the same layer look, and the bed texture only marks the underside ahead of the grip, not the whole cheek side. Layers stack up the part: vertical bending still runs along them; side knocks now run along them too, while the bedding bolts' pull runs across them (the aluminium pillars carry that clamp). The backbone carries the harness and sling loads (main body recoil SF 447). The cost, accepted: about 44 cm² of support under the wrist behind the grip (it sits 7 to 11 mm above the front underside), the lower lips of the bottom edge rounds ahead of the grip (about 31 cm², support or a slight droop), and a fifth of the old plate contact. It also lets both sides take the Option D panel (its top wall leans 45 degrees).
- **Forestock upright.** No outside face touches the plate or a support. Layers run across the bore, which is fine here because the front beam carries the bending. Harness loads run along the layers.
- **Rear stock upright.** Its sides are rounded, so on its side a large show face would sit on supports. Upright needs none. The trade-off is strength: see D5 and the proof load below.
- **Grip guard upside down on its stock face** (Darren 2026-12-11, replaces upright on the grip's base). The stock face, mount plate and dovetail sit flat on the plate. The trigger opening keeps its normal rounded shape; its floor is a roof in this position and takes support inside the opening (Darren 2026-12-11: support marks are fine on internal or less visible faces, so the earlier 45 degree V floor is gone). Layers cross the grip; it is short and stout (36 x 40 mm).
- **Standing block on its front face.** Least overhang (2.6 cm², mostly hidden in the lock recess; the front bevel is a print aid and the round finger dish prints as a steep bowl); the palm saddle and both flanks print as walls, so the face the hand touches has no support marks. The dovetail's 45 degree flanks print without support in every position.
- **Hand stop upright.** The stop face prints flat on the plate, so the face the hand pushes on comes out clean. On its side works too (about the same overhang).

## Supports per part

Support marks are fine on hidden faces (internal faces, joints, pockets, faces covered by another part); only visible faces must print clean. Use **Tree (manual)** supports everywhere: nothing is supported unless painted. Then paint a **support blocker** over every zone marked "bridge" or "none", and an **enforcer** only where the table says "support".

### Main body (bottom down)

| Zone | Where (stock frame) | b1 |
| --- | --- | --- |
| Wrist underside behind the grip | X -155 to 44, Y -56 to -50 | Support (enforcer). It stands 6 to 11 mm above the plate. Visible from below; accepted by Darren 2026-12-14 up to X -140, and 2026-12-31 for r69's 15 mm more (50.0 cm²). |
| Lower part of the bottom edge rounds ahead of the grip | X 46 to 215, both sides, first 5 mm | Support or let it droop slightly; accepted by Darren 2026-12-14. |
| Grip guard pocket roof, rear tab slot and front tab slot | X -119 to 54, Y -49 | Support (hidden by the grip guard). |
| Front and rear beam socket roofs | X 140 to 215 and -155 to -68 | Support inside the socket (hidden by the beam). |
| Action inlet and mag well roofs | X 27 to 129, Y -31 | Support, hidden under the action. |
| Side screw counterbores (horizontal in this position) | X 207, -111.5 | Support inside (hidden by the caps). |
| Option D side panels, both sides (Darren 2026-12-14) | X 201 back to X -88 | None: the floor is a wall, the top wall leans 45 degrees, the bottom and end walls stand square. 4 mm deep from X 50 forward (the IBU sticker goes on that flat floor, X 150 to 200), easing to 1.5 mm at the rear end. |

### Forestock (upright)

| Zone | Where | b1 |
| --- | --- | --- |
| Beam channel closed end | X 470 | None: 45-degree roof. |
| Hand stop | underside | Not on this part any more: printed apart. Its key pocket prints as a short bridge. |
| Mag pad rear end | X 242 | None: 45-degree ramp. |
| Harness boss rear end, behind the T-slot entry | X 359.5 to 367 | None: 45-degree chamfer cut into the boss, rounded in by the corner and rim rounds (Darren card 2026-12-14; replaces the added wedge). |
| Harness lip rear ends | harness boss | Bridge (1.6 mm). No chamfer (it failed the harness-lip check and was dropped). |
| Mag slot ends | 4 slots, 9.7 mm wide, 1 mm corners (2026-12-15) | Bridge (9.7 mm), inside the slot under the mag. Accepted. |
| Mag slot retaining nubs | 2 per slot (inner flex tab + fixed on the outer wall), 0.6 mm proud (2026-12-15) | None. |
| Screw counterbores F1, F3 (horizontal here) | X 228, 300 | Bridge (10 mm). Blocker. Not teardropped: the snap caps need a round seat. |
| Option D panels (build style D since 2026-12-14): face side X 240 to 360, nose both sides | 10 mm deep | None: floors print as vertical walls, walls lean 45 degrees, 3 mm blends. Overhang gate: 0 new regions. |

### Rear stock (upright)

| Zone | Where | b1 |
| --- | --- | --- |
| Beam channel closed end | X -236 | None: 6 mm 45-degree roof (short, to clear the bungee slot). |
| Recessed side panel, both faces (replaces the teardrop windows, Darren 2026-12-12) | X -338 to -289 | None: floor prints as a vertical wall; walls lean 45 degrees, so the wall facing the joint is a 45-degree overhang; 3 mm blends at rim and floor. Overhang gate: 0 new regions. |
| Lower hook and strut curve | X -344 to -314 | None: mostly 30 to 45 degrees from flat, prints as a steep overhang. About 3 cm² is flatter and may show slight droop on a show face. |
| Top hook and comb | X -361 to -339 | None: top hook falls to the comb at 45 degrees (35 mm fall). |
| Hook tip | X -357 | About 1 cm² near flat. Try without; paint a small support only if the preview shows a sag. |
| Bungee slot top end | X -258, 11 mm round | Bridge (11 mm). Blocker. |
| Bungee cord channel walls toward the butt | back face, under and behind the clamp bar | Hidden under the bar; check the overhang report. 10 mm channel since 2026-12-15. |
| Spare-round holes, 6 | X -258 to -206 | Bridge (6 mm). Blocker. |
| Screw counterbores R1 to R3 | X -157 to -226 | Bridge. Blocker. |

### Grip guard (upside down on its stock face)

| Zone | Where | b1 |
| --- | --- | --- |
| Stock face (top of the guard, mount plate, dovetail groove, rear tab) | on the plate | None. Brim 8 mm, outer only. |
| Trigger opening | X -31 to 27 (factory opening, Darren 2026-12-11) | Support on the floor, inside the opening only (about 17 cm², tree, Support for PA/PET interface). Accepted: less visible face. |
| Rear screw counterbore in the rear tab | X -95 | None: a vertical hole. |
| Hooked front tab | leg front, on the plate | None: flush with the stock face. |
| Small sweep from the grip's back into the rear tab | X -125 to -95 | None: 12 mm round, steeper than 45 degrees. |
| Bottom-edge rounds on the stock face | on the plate | None: the lowest 1.5 mm of a round prints as elephant's-foot trim. |

### Standing block (on its front face)

| Zone | Where | b1 |
| --- | --- | --- |
| Front face | on the plate | None. Brim 5 mm. |
| Round finger dish and front bevel | top front | None: the dish is a sphere with 4 mm edge rounds (Darren 2026-12-12), its walls stand steep in this position; the flat front bevel is a print aid (Darren 2026-12-11: keep it). |
| Dovetail tail and the lock screw's capped recess | top, bottom | About 1.4 cm² hidden roof in the recess; support marks fine there. The square nut slot is in the grip guard's mount (from its rear face), a short hidden bridge. |

### Hand stop (upright)

| Zone | Where | b1 |
| --- | --- | --- |
| Stop face | on the plate | None. |
| Sling slot roof | 36 mm up | Bridge. Blocker. |
| Key | side that seats in the forestock pocket (vertical in this position) | None. |

### Harness and bungee test prints (upright, PETG or PLA)

Darren 2026-12-14: test the harness boss and the bungee clamp before printing whole parts. Each is a slice of the
finished part, cut square across the bore (`tp_*` rows), so it is the same geometry and prints the same way. Files
`print/test_harness.3mf` and `print/test_bungee.3mf` (source `out/b1/fit/`).

| Test print | Slice | Size (mm) | Prints | Test with |
| --- | --- | --- | --- | --- |
| test_harness | forestock X 349.5 to 425.5: harness boss, T-slot, beam channel (**r70: ribs for the T-slot bar; a file sliced from r69 or before has wider ribs that don't enter the bar's slots, so slice it again**), F4 hole, the spare-mag slots beside it | 64.0 x 49.0 x 76.0 | as the forestock, muzzle end up | the harness block; a short 20 x 20 bar, a T-nut and the F4 DIN 7984 M5 x 16 |
| test_bungee | rear stock X -289.75 to -242.5: cord slot, grooves, clamp pocket, nut pockets | 25.0 x 86.8 x 47.2 | as the rear stock, butt end up | two 8 mm cords, the printed `bungee_clamp`, 2 x DIN 7984 M5 x 20, 2 x ISO 4032 M5 nuts |

Test print 1 results (Darren 2026-12-15): the bungee cords would not pass the angled grooves, fixed with a 10 mm
curved channel; the harness collar would not seat at the round neck end, now square with 1 mm corners. Reprint both.

Supports and overhangs are the parent part's (the overhang and sliver gates check each slice against its parent's
baseline). The cut faces are flat: the lower one sits on the plate, the upper one faces up. Prototype settings
(0.2 mm layers, 3 walls, 15 % infill); use 100 % over the boss as on the forestock if the harness pull is tested hard.

### Fit cradle (rim up, PLA test print)

Quick fit check for the action (Darren 2026-12-12), made from the action template (`action_template.fit_cradle`),
file `print/fit_cradle.3mf` (source `out/b1/fit/`). About 81 cm³, 302 x 39 x 46 mm: 2 mm walls round the bed,
the trigger pocket and nose and the magazine well, the bed carried on a 45 degree V underside and one 3 mm centre
web, plus 60 mm of barrel channel ahead of the action. Printed pins (4.6 mm, 4 mm tall) seat in both bedding bolt
holes and a printed bar (the steel cross key's size, 4 mm proud) seats in the action's recoil slot.
Since 2026-12-13 (card A) the ledge's trigger slot is the factory 60 mm (X -46..14), 23 mm wide on the pocket, with a
round front end for the housing's lug, and each trigger-pocket side wall has viewing windows with 45 degree peaks
(three on the far side, one on the safety side, which keeps its backing) so you can see where the trigger group touches.
`print/fit_cradle_short.3mf` (2026-12-14) is the same cradle cut 8 mm past both bedding bolts (about 25 cm³): a quick
re-check of the bolts, the recoil bar and the magazine release without reprinting the whole cradle. Second print (Darren 2026-12-14): the bar bound and sat ~1 mm forward, so the key centre is now 10 mm ahead of the rear bolt centre and the printed bar is 4.3 long (was 4.8).

| Zone | Where | b1 |
| --- | --- | --- |
| Web, pocket and magazine walls | on the plate | None. Brim 5 mm (the web is thin and 302 mm long). |
| V underside of the bed | 45 degrees | None. |
| Pins, recoil bar, bed | top, facing up | None. |
| Viewing windows | pocket side walls | None (45 degree peaks; flat sills face up). |

PLA, 0.2 mm layers, 3 walls, 15 % infill: a short print, so the action, trigger, magazine well, bolt handle notch and
safety notch can be checked before the main body is printed. Report a misfit as location + mm (+ photo); it goes
into the template's parameters, never sanding or shimming.

### Assembly tool set v1 (flat or upright, PETG or PLA)

Issue #89, Darren cards 2026-12-19 ("Assembly core", one comb per slot). `python3 tool_set.py out/b1` writes
`out/b1/tools/<tool>.3mf` (+ .stl, .step, plate image, README with sizes), each in print orientation, every down-facing
face 45 degrees or steeper (the script fails otherwise). No supports, 0.2 mm layers, 3 walls, 20 % infill.

| Tool | What it does |
| --- | --- |
| A1 T-nut combs (3 sets) | One numbered spacer set per slot of the front beam that holds T-nuts (FB = front beam, B/L/R = bottom/left/right slot, numbered from the beam's heart end). Load spacer 1, nut, spacer 2, nut... from the heart end before the beam goes in; the train stops 0.5 mm short of the far end and stays in the slot for good, holding every nut under its screw. PETG (not PLA): they stay in the stock. Print a short one first to check it slides in the slot's cavity like a T-nut. |
| A3 Beam cut jig | Open channel for the 20 x 20 bar, stop wall at one end, saw slot at the front beam length (330). One hacksaw cut of the slotted bar. The rest is no longer the rear beam: since r69 that is a separate solid bar, cut and drilled to its drawing ("Rear bar and its test pieces"). 335 mm long, so it lies across the plate. |
| A4 Pillar cut jig, drift, anvil | Channel for the 10 mm tube with a saw slot at 16 mm (cut 2). The anvil sits in the action bed; the drift goes up the washer counterbore from below (pilot in the tube's bore) and presses each pillar until it stops on the anvil, flush with the bed. |
| A5 Alignment pin | Its tapered tip goes through a screw hole into the T-nut's thread to line the nut up (front beam only); take it out and fit the screw. |

Set **Max bridge length** to 25 mm so the slicer never adds support under a bridge you meant to print. Where a support remains, use **Support for PA/PET** as the interface only (2 layers, top Z distance 0) and the part material for the support body.

## Settings

Final parts run a 0.6 mm hardened nozzle at 0.24 mm layers; prototypes run a 0.4 mm hardened nozzle at 0.24 mm. These replace the PR 5 presets where they differ (those predate Option C).

### Material and part

| Part | Final material | Walls | Infill | Top / bottom layers | Brim |
| --- | --- | --- | --- | --- | --- |
| Main body | PAHT-CF | 8 (about 5 mm) | 50 % gyroid | 7 / 6 | none or 2 mm max, mouse ears at both ends (2 mm to the plate edge) |
| Forestock | PAHT-CF, or ASA (its loads land on the beam) | 6 | 40 % gyroid | 7 / 6 | 8 mm, outer only |
| Rear stock | PAHT-CF | 6 | 40 % gyroid, 100 % rectilinear in a modifier from X -240 to the butt | 7 / 6 | 12 mm, outer only |
| Hand stop | PAHT-CF | 6 | 100 % | 7 / 6 | 5 mm, outer only |
| Grip guard | PAHT-CF | 8 | 60 % gyroid | 7 / 6 | 8 mm, outer only |
| Standing block | PAHT-CF | 6 | 40 % gyroid | 6 / 6 | 5 mm |
| Bolt caps and bore plug, bungee clamp bar | ASA (caps, plug), PAHT-CF (bar) | 4 | 40 % gyroid | 5 / 5 | none |
| Any part, prototype | PLA Basic (indoor) or PETG HF (outdoor) | 4 | 20 % grid | 4 / 4 | as above |

| Setting | PAHT-CF | ASA | PETG HF | PLA Basic |
| --- | --- | --- | --- | --- |
| Drying | 80 °C, 8 to 12 h in an oven or dryer, just before printing | 65 °C, 8 h in the AMS | 65 °C, 8 h in the AMS | 50 °C, 8 h if open over a week |
| Feed | External spool, from the dryer (decided 2026-12-29; the AMS 2 Pro's 65 °C does not dry it) | AMS | AMS | AMS |
| Nozzle | 290 °C | 265 °C | 250 °C | 220 °C |
| Plate | Textured PEI or Engineering, 100 °C, PVP glue | 100 °C, glue | 70 °C | 55 °C |
| Chamber | 60 °C, soak 15 min before start | 60 °C | door closed, no heat | door open or top off |
| Part fan | 0 to 20 % | 10 to 30 % | up to 40 % | auto |
| Bridge / overhang fan | 50 % | 60 % | 80 % | 100 % |
| Speed | outer wall 60 mm/s, max 8 mm³/s | outer wall 80 mm/s | 100 mm/s | default |

Sources: [Bambu PAHT-CF data sheet](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PAHT-CF_Technical_Data_Sheet.pdf) (260 to 290 °C, chamber 45 to 60 °C, fan 0 to 40 %, dry 80 °C), [AMS 2 Pro](https://us.store.bambulab.com/en/products/ams-2-pro), [Support for PA/PET](https://us.store.bambulab.com/en/products/support-for-pa-pet).

### Supports, bridges and first layer (all parts)

- Support type Tree (manual). Max bridge length 25 mm.
- Support/raft interface filament: Support for PA/PET (with PAHT-CF) or Support for PLA/PETG (with PLA or PETG). Support/raft base: the part material.
- Interface: 2 top layers, interface spacing 0, top Z distance 0, XY distance 0.4 mm.
- Prime tower on for the main body and the grip guard (needed for the interface swap); flush into infill and into support on. Parts with no supports need no prime tower.
- Bridges: bridge flow 1.0, bridge speed 30 mm/s, thick bridges off for the socket roofs (flatter, less sag).
- Elephant foot compensation 0.15 mm on the forestock and rear stock: their joint faces and channel mouths are the first layer, and a squashed first layer stops the beam going in.
- Main body: keep the turn from the print file; it is the smallest turn that fits.
- Thin walls (Darren 2026-12-12): Quality > Wall generator **Arachne** and Strength > **Detect thin walls** on, for every part. The sliver gate's 22 rims under 0.8 mm (hole and groove edges, lettering, the hand stop's front edge; `out/b1/review/thin_spots.png`) then print as single variable-width walls instead of being dropped; no geometry change.

### Tall parts (rear stock 315 mm, forestock 279 mm)

- The rear stock stands on its joint face, minus the 20 mm channel: brim 12 mm, glue the whole footprint, and cut outer and travel acceleration to 2000 mm/s² above 150 mm (a height-range modifier).
- The H2S plate only moves down, so a tall part is not shaken by the bed; the risk is the nozzle catching a curled edge. Keep "Avoid crossing walls" on.

### Strength modifiers

The print files of these parts already hold these zones as modifiers, for the prototype and the final print (`strength_zones.yaml`, the only list; the strength check and the weight estimate use it too). They follow the athlete's fit and either hand; the places below are b1's, X forward from the trigger, Y up from the bore, Z to the shooter's right. They change the infill only: a modifier adds no plastic, so holes stay open, and the walls stay the part's own, so no line shows on the outside.

| Part | Zone | Shape and place (b1) | Infill |
| --- | --- | --- | --- |
| Main body | Wrist and grip root | box, X -105 to -30 | 60 % gyroid |
| Main body | Front side screw, right | cylinder 20 mm across at X 207, Y -29, Z 10 to 26 | 100 % rectilinear |
| Main body | Front side screw, left | cylinder 20 mm across at X 207, Y -29, Z -26 to -10 | 100 % rectilinear |
| Main body | Rear side screw, right | cylinder 20 mm across at X -112, Y -36, Z 10 to 26 | 100 % rectilinear |
| Main body | Rear side screw, left | cylinder 20 mm across at X -112, Y -36, Z -26 to -10 | 100 % rectilinear |
| Main body | Underside screw | cylinder 20 mm across at X 150, Z 0, Y -63 to -39 | 100 % rectilinear |
| Forestock | Hand stop key pocket and sling bolt | box, X 350 to 393, Y -51 to -39, Z -12 to 12 | 100 % rectilinear |
| Forestock | Harness boss | box, X 360 to 416, Y -41 to -15, Z 18 to 34 | 100 % rectilinear |
| Rear stock | Hook, comb arm and struts | box, X the end to -240 | 100 % rectilinear |

- Open the `.3mf` with **File > Open Project**. Import, or "import geometry only", keeps the shapes but drops their settings.
- Not yet sliced in Bambu Studio. Until one part has been checked, look at the sliced preview: the zones must be solid (the wrist denser) and every hole open. If a zone is missing, add it by hand.
- 100 % is rectilinear, because Bambu Studio refuses gyroid at 100 %.

## Seams, finish and post-processing

Paint every seam onto a hidden line so the show faces stay clean; use seam position "aligned" plus the seam painting tool.

| Part | Seam line | Keep clear |
| --- | --- | --- |
| Main body | Top edge along the inlet rim (under the action) and the underside centre line | Both flanks and panel floors, the IBU flat X 150 to 200 |
| Forestock | Underside centre line, inside the hand stop key pocket | Mag pad face (name, club and serial), harness boss faces |
| Rear stock | Rear (shoulder) face of the butt arc, where the butt meets the shoulder | Cheek face, both sides of the struts |
| Hand stop | Key face (hidden against the forestock) | Stop face and sides |
| Grip guard | Top joint face (hidden against the main body) and the guard's inner face | Grip and guard sides |
| Standing block | Rear stop face and dovetail (hidden) | Sides and saddle |

Finish and look:

- One colour for all rigid parts. Textured PEI gives the caps a matching texture.
- No ironing or fuzzy skin on the marking face or the IBU flat.
- Layer lines on the upright parts run round the stock, like rings; on the main body (bottom down) they run along it, the same on both sides. Same colour and 0.24 mm layers keep them reading as one stock.

After printing (PAHT-CF):

1. Let the part cool in the closed chamber to below 40 °C.
2. Remove brim and supports (main body: under the wrist, the bottom edge rounds and inside the sockets and pockets; inside the grip guard's trigger opening). Support for PA/PET peels off by hand; do not pry inside channels.
3. Anneal at 100 °C for 8 h, part lying on its side on a flat tray, slow ramp both ways.
4. Check each beam slides in by hand, the hand stop key seats, the grip guard's top plugs into its pocket in the main body and its front tab hooks into its slot and the standing block slides onto its dovetail. If a roof bridge sagged, report the spot and the amount (no sanding: the fix goes into the CAD).
5. Slide the T-nuts into the front beam, fit it and the drilled rear bar (next section), the action and both bedding bolts, then: push the printed bore plug up into the rear bolt's washer hole; slide the square nut into the mount's slot from its rear face, slide the block onto the guard from the front and fit the M5 x 20 up from the block's underside, then its cap; hook the guard's front tab into its slot by the magazine well, swing the grip up into its pocket and fit the M5 x 12 up through the rear tab, then its cap. Then the snap caps. Take the grip guard off before pulling the action.

### Rear bar and its test pieces

The rear bar is a solid 20 x 20 mm bar (PARTS.md item 31 has the words to buy it by). Print these first, in the plastic and with the
settings of the part they stand for. Both are in `out/b1/rear_bar/`, already in print position:

- **`mouth_gauge`:** the first 15 mm of the main body's rear socket. The bar must slide in by hand.
- **`layer_bar`, three of them:** an arm with its layers across it, like the hook. It shows how well your layers hold.

![Rear bar drawing](out/b1/rear_bar/rear_bar.png)

Making the bar:

1. Cut it to 168 mm and check it slides into `mouth_gauge`.
2. Put it into the printed main body and rear stock with the joint faces closed. Mark each hole through its printed screw hole, then take the bar out.
3. Check the marks against the drawing. Drill 4.2 mm, then tap M5. The two side holes go right through and take a screw from each side.
4. Tighten the screws to 1.0 N·m, no more than 1.15. No T-nuts at the rear.

Breaking `layer_bar`:

1. Wear eye protection. Keep hands, feet, people and pets away from under and beside the load.
2. Screw the base to the edge of a solid bench so the arm sticks straight out, its thin (8 mm) side upright.
3. Hang an empty bucket from the hole on a short cord, its bottom no more than 5 cm above a bare floor.
4. Add water a quarter litre at a time. Step back and wait 10 seconds after each.
5. Stop when it breaks, cracks or stays bent, or at 6 kg for PETG and 10 kg for PAHT-CF even if it holds.
6. Weigh the bucket. Strength between layers in MPa = 5.4 x kilograms.

The lowest of the three should hold at least 3.3 kg in PETG (18 MPa) or 6.5 kg in PAHT-CF (35 MPa), the values the strength check
assumes. If it breaks earlier, don't print the full part yet: the hook is weaker than calculated in the same ratio.

First print to run: the four beam-fit coupons, PLA, to check bridge sag against the 0.1 and 0.2 mm fits before a full part. Each is 40 mm of a b1 part across the closed end of a beam socket or channel, printed the same way up as its parent, with no supports; the main body's two are cut off 8 mm above the beam. Test: the real 20 x 20 bar slides in by hand.

| Coupon | From | Slice it |
| --- | --- | --- |
| `coupon_main_front`, `coupon_main_rear` | main body's front and rear beam sockets | `printloop slice biathlon-stock coupon_main_front` (and `_rear`) |
| `coupon_fore_end` | forestock channel's closed end | `printloop slice biathlon-stock coupon_fore_end` |
| `coupon_rear_end` | rear stock channel's closed end | `printloop slice biathlon-stock coupon_rear_end` |

## Design changes for printing

D1 to D4 and D6 are built in b1 ([PR 57](https://github.com/KomplexMojo/print-design/pull/57), first coded in [PR 55](https://github.com/KomplexMojo/print-design/pull/55)); D8 in draft PRs [61](https://github.com/KomplexMojo/print-design/pull/61) to [63](https://github.com/KomplexMojo/print-design/pull/63). None touches the action or barrel interfaces or any IBU limit.

| Id | Change | Supports removed | Strength | Look | Status |
| --- | --- | --- | --- | --- | --- |
| D1 | Beam channel closed ends get a 45-degree roof (rear stock 6 mm, clear of the bungee slot) | Both tall towers inside the channels | None: the beam end has a 0.5 mm gap and the screws locate it | None, inside | Built in b1 |
| D2 | Main body socket roofs get 0.2 mm more clearance | Makes the bridged roof safe against sag | None: the V ribs locate the beam, the side screws clamp it | None, inside | Built in b1 |
| D3 | 45-degree chamfers cut into the mag pad rear end (X 242) and the harness boss rear end (X 359.5, 3 mm wall at the T-slot entry; Darren card 2026-12-14, was an added wedge) | The forestock step supports | None; the ramps add a little material | Square steps become sloped lead-ins | Built in b1. Nubs unchanged. Harness lip chamfer dropped (failed the lip check); lip ends bridge 1.6 mm. |
| D4 | Hand stop printed as its own part, held by the M5 sling bolt plus a printed key (30 x 12 x 4 mm, 0.15 mm a side) into the forestock underside | The 135 mm support under the stop face | Key takes the shear | Fine joint line round the hand-stop root | Built in b1 (reverses r55 fused hand stop) |
| D5 | Rear stock strength upright: behind the beam, layers run across the struts and hook (PAHT-CF across layers 64 against 88 MPa tensile, 13 against 58 kJ/m² impact) | (strength item) | 100 % modifier and a 250 N hook proof load | None | Decided: upright, proof-load first |
| D6 | Rear stock echo fork window: rear edge parallel to the butt plate with a 45-degree gable roof, lower edge parallel to the arm; top hook falls to the comb at 45 degrees (35 mm) | The window and comb supports | Neutral | Window echoes the butt plate | Built in b1 |
| D8 | Grip, trigger guard and standing block as one lower assembly printed in two parts (Darren 2026-12-11, cards E + markup): original grip with a small sweep into a rear tab (Darren 22:22), top countersunk 6 mm into the main body (seam hidden), hooked front tab in a slot by the magazine well, one capped DIN 7984 M5 x 12 up through the rear tab into the rear bar (a T-nut until r68); block on a 45 degree dovetail locked by an M5 x 20 up into a nut in the mount; round finger dish in the block top; printed plug fills the rear bedding bolt's washer hole. Grip guard printed upside down on its flat top, trigger opening normal (support inside). | The main body's grip and block flank supports | Rear screw into the rear beam; front tab carries the front | Pocket mouth along the main body's underside; block flare line | Built in b1 (draft PR 63) |
| D7 | Barrel channel left lip as a 45-degree flat | One hidden support strip | None | Hidden | Rejected: barrel interface is locked |

Result in b1: forestock, rear stock, hand stop, clamp bar and caps print with **zero supports** (watch the 1 cm² rear hook tip); the main body prints bottom down (2026-12-14) with support under the wrist and on the bottom edge rounds (visible, accepted) plus hidden support in the sockets, inlet and grip guard pocket; the grip guard needs support only inside the trigger opening (a less visible face, accepted by Darren 2026-12-11), and the standing block almost none.

### Rear stock proof load (D5)

**On hold (#117).** Don't do this yet: a qualified person has to review the strength check first.

1. Print the rear stock in PETG at the final walls and infill (100 % behind the beam).
2. Mount it on the solid rear bar with the R1 to R3 screws and clamp the bar's front end.
3. Hang 25 kg (250 N) from the hook tip for 1 minute, then from the top hook tip.
4. Pass: no crack and no permanent set over 1 mm at the tip. Then print in PAHT-CF; otherwise the longer rear beam comes back.
