<!-- Repo copy of the Claude Doc "Option C print guide (Bambu H2S)", https://claude.ai/artifact/CebEMjS8KqrgXksvJicFmm
     (rev 10, 2026-12-10). This file is what auto_export.py ships with every build as <version>_print_guide.md.
     Every design change that affects printing updates this file AND the doc in the same commit (HANDOFF.md step 6). -->

# Option C print guide (Bambu H2S)

Dec 10, 2026 · @Darren

## Summary

The beam cavities filled with support because every beam channel ends in a flat 20 mm roof, and Bambu Studio supports any bridge longer than its "Max bridge length" (10 mm by default). The fix is a support blocker in every channel and socket so the slicer bridges the roof, which PAHT-CF does cleanly up to about 40 mm ([Bambu PAHT-CF data sheet](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PAHT-CF_Technical_Data_Sheet.pdf)). The design changes in the last section take the forestock and rear stock to zero supports. The main body cannot reach zero without changing the locked action interfaces; it keeps short supports inside the mag well and trigger pocket and on the grip and block flank.

Where the supports came from, measured on the oc8 exports:

| Part, print position | Cavity | Roof the slicer supports | Support height inside the cavity |
| --- | --- | --- | --- |
| Forestock, upright | Front beam channel, closed end at X 470 | 20.4 x 20.4 flat | about 255 mm, a tower up the whole channel |
| Rear stock, upright | Rear beam channel, closed end at X -236 | 20.4 x 20.4 flat | about 95 mm |
| Main body, on its side | Front beam socket, X 140 to 215 | 20.2 mm wide flat roof, 75 mm deep | about 35 mm, along the full socket |
| Main body, on its side | Rear beam socket, X -140 to -68 | 20.2 mm wide flat roof, 72 mm deep | about 35 mm, along the full socket |

The channel ribs (V-slot fillers) are not the cause: their flanks are 45 degrees and print without support. They are why the supports snag: the trees wrap round the ribs and lock in.

Pictures: plate layout, overhang maps for the main body, forestock and rear stock (red: needs support, amber: borderline).

## Plates and placement

Print each large part on its own plate, so a failed print costs one part. Every part fits the H2S plate (340 x 320 x 340 mm).

| Plate | Part | Position | Size on the plate | Placement |
| --- | --- | --- | --- | --- |
| 1 | Main body (heart) | On its side, right side down, marking-free left side up | 355 x 155, 50 tall | Turn 32 degrees on the plate. That leaves 8 mm a side at the corners, so the brim is 5 mm at most. |
| 2 | Forestock | Upright on its joint face, beam channel open at the bottom | 64 x 74 outline, 279 tall | Centre of the plate. Hand stop toward the front of the printer, so its supports are easy to reach. |
| 3 | Rear stock | Upright on its joint face, butt at the top | 50 x 197 outline, 315 tall, standing on a 50 x 37 face | Centre of the plate, long side along the Y axis. Tallest part: see the stability notes under Settings. |
| 4 | 12 bolt caps and the bungee clamp bar | Caps flat, outer face down. Clamp bar flat on its back. | small | Any spot. Caps on textured PEI, so their faces match the body texture. |

Why these positions:

- **Main body on its side.** Layers lie in the side plane, so grip, wrist and standing-block bending all run along the layers (PAHT-CF 88 MPa along layers against 64 MPa across). Upright would not fit (355 mm), and upside down needs about 30 % more support.
- **Forestock upright.** No outside face touches the plate or a support except under the hand stop. Layers run across the bore, which is fine here because the front beam runs 255 of the 279 mm and carries the bending. Hand-stop and harness loads run along the layers.
- **Rear stock upright.** Its sides are rounded, so on its side about 150 cm2 of show face would sit on supports. Upright needs only about 55 cm2 of support. The trade-off is strength: see design change D5.
- **Forestock and rear stock on one plate** works if both are the same material (outlines fit side by side, 279 and 315 tall), but a fall-over then loses both.

## Supports per part

Target: zero supports. With the design changes below, the forestock and rear stock reach zero. The main body cannot reach zero without changing the action interfaces, which are locked; its remaining supports are short, inside through-openings or on the grip and block flank, and break away cleanly on a Support for PA/PET interface.

Use **Tree (manual)** supports everywhere: nothing is supported unless painted. Then paint a **support blocker** over every zone marked "bridge" or "none", and an **enforcer** only where the table says "support".

### Main body (right side down)

| Zone | Where (stock frame) | Today | With the design changes |
| --- | --- | --- | --- |
| Front and rear beam socket roofs | X 140 to 215 and -140 to -68, left face | Support down the full socket | Bridge (20.2 mm), blocker. D2 adds 0.2 mm roof clearance for bridge sag. |
| Mag well left wall | X 59 to 113, 30 mm tall | Support | Support, 16 mm tall, reached from both open ends. Locked geometry (mag must drop free). |
| Trigger pocket left wall | X -48 to 17 | Support | Support, 26 mm tall, reached from both open ends. Locked (26.2 mm pocket). |
| Action inlet left rim round | X 21 to 121, top 8 mm | Support | None: 4 mm band, prints as a small overhang. Blocker. |
| Barrel channel left lip | X 150 to 202, top 10 mm of the arc | Support | None with D7 (45-degree lip on the up side), or support. Hidden under the barrel. |
| Grip and standing-block right flank | X -105 to 71, 6 to 12 mm above the plate | Support on a show face | Support with PA/PET interface. Zero only if the grip and block become a separate print (not proposed: reopens the one-piece decision). |
| Plate-edge rounds along the right side | full length, first 3 mm | Tiny supports | None: blocker; rounds under 3 mm tall print clean. |
| Grip scallop on the plate side | X 35 to 148 | Small support | Bridge (about 10 mm at its crown). Blocker. |
| Side screw counterbores (vertical in this position) | X 207, -104 | None | None |

### Forestock (upright)

| Zone | Where | Today | With the design changes |
| --- | --- | --- | --- |
| Beam channel closed end | X 470 | 255 mm tower inside the channel | None: D1 gives the end a 45-degree roof. Until then, blocker and bridge (20.4 mm). |
| Hand stop rear (stop) face | X 350, 25 x 30 mm, 135 mm up | Support from the plate | None only with D4 (hand stop printed apart, held by the sling bolt it already has). Otherwise support with PA/PET interface. |
| Mag pad rear end | X 242, 6.5 mm step | Support | None with D3 (45-degree ramp). |
| Harness boss rear face round the T-slot mouth | X 363, 5 mm step | Support | None with D3 (45-degree ramp, mouth unchanged). |
| Mag slot ends | 4 slots, 9.5 mm wide | Support | Bridge (9.5 mm). Blocker. |
| Mag slot retaining nubs | 4 small bumps | Tiny supports | None with D3 (45-degree underside). |
| Screw counterbores F1, F3 (horizontal here) | X 228, 300 | Small support | Bridge (10 mm). Blocker. Not teardropped: the snap caps need a round seat. |

### Rear stock (upright)

| Zone | Where | Today | With the design changes |
| --- | --- | --- | --- |
| Beam channel closed end | X -236 | 95 mm tower inside the channel | None: D1 roof (shorter here, 6 mm, to stay clear of the bungee slot). |
| Triangle window, rear edge | X -335, 40 mm flat edge | Support inside the window | None with D6 (window turned so a corner points to the butt). |
| Comb arm top curve near the butt | X -370 to -330 | Support | None with D6 (curve kept at 45 degrees or steeper). |
| Bungee slot top end | X -258, 11 mm round | Small support | Bridge (11 mm). Blocker. |
| Spare-round holes, 6 | X -258 to -206 | Small support | Bridge (6 mm). Blocker. |
| Screw counterbores R1 to R3 | X -157 to -226 | Small support | Bridge. Blocker. |

Set **Max bridge length** to 25 mm so the slicer never adds support under a bridge you meant to print. Where a support remains, use **Support for PA/PET** as the interface only (2 layers, top Z distance 0) and the part material for the support body.

## Settings

Final parts run a 0.6 mm hardened nozzle at 0.24 mm layers; prototypes run a 0.4 mm hardened nozzle at 0.24 mm. These replace the PR 5 presets where they differ (those predate Option C).

### Material and part

| Part | Final material | Walls | Infill | Top / bottom layers | Brim |
| --- | --- | --- | --- | --- | --- |
| Main body | PAHT-CF | 8 (about 5 mm) | 50 % gyroid | 7 / 6 | 5 mm, outer only (plate corners are tight) |
| Forestock | PAHT-CF, or ASA (its loads land on the beam) | 6 | 40 % gyroid | 7 / 6 | 8 mm, outer only |
| Rear stock | PAHT-CF | 6 | 40 % gyroid, 100 % in a modifier from X -240 to the butt | 7 / 6 | 12 mm, outer only |
| Bolt caps, bungee clamp bar | ASA (caps), PAHT-CF (bar) | 4 | 40 % gyroid | 5 / 5 | none |
| Any part, prototype | PLA Basic (indoor) or PETG HF (outdoor) | 4 | 20 % grid | 4 / 4 | as above |

| Setting | PAHT-CF | ASA | PETG HF | PLA Basic |
| --- | --- | --- | --- | --- |
| Drying | 80 °C, 8 to 12 h in an oven or dryer, then straight into the AMS 2 Pro | 65 °C, 8 h in the AMS | 65 °C, 8 h in the AMS | 50 °C, 8 h if open over a week |
| Feed | AMS 2 Pro (Bambu PAHT-CF is listed as AMS 2 Pro compatible; its 65 °C heater keeps it dry, it does not fully dry it) | AMS | AMS | AMS |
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
- Prime tower on (needed for the interface swap); flush into infill and into support on.
- Bridges: bridge flow 1.0, bridge speed 30 mm/s, thick bridges off for the channel and socket roofs (flatter, less sag).
- Elephant foot compensation 0.15 mm on the forestock and rear stock: their joint faces and channel mouths are the first layer, and a squashed first layer stops the beam going in.
- Main body: point the grip and block toward the front of the plate, so their flank supports are easy to reach and remove.

### Tall parts (rear stock 315 mm, forestock 279 mm)

- The rear stock stands on a 50 x 37 face, minus the 20 mm channel: brim 12 mm, glue the whole footprint, and cut outer and travel acceleration to 2000 mm/s² above 150 mm (a height-range modifier).
- The H2S plate only moves down, so a tall part is not shaken by the bed; the risk is the nozzle catching a curled edge. Keep "Avoid crossing walls" on.

### Strength modifiers

| Part | Zone | Modifier |
| --- | --- | --- |
| Main body | Wrist and grip root, X -105 to -30 | 10 walls, 60 % gyroid |
| Main body | Round each side screw and the underside screw (X 207, 150, -104) | cylinder 20 mm, 100 % |
| Forestock | Hand stop and sling bolt | box over the hand stop, 100 % |
| Forestock | Harness boss | box over the boss, 100 % |
| Rear stock | Hook, comb arm and both struts, X -240 to the butt | 100 % gyroid, 8 walls |

## Seams, finish and post-processing

Paint every seam onto a hidden line so the show faces stay clean; use seam position "aligned" plus the seam painting tool.

| Part | Seam line | Keep clear |
| --- | --- | --- |
| Main body | Top edge along the inlet rim (under the action) and the underside centre line | Both flanks, the grip scallops, the IBU flat X 150 to 200 |
| Forestock | Underside centre line, behind the hand stop | Mag pad face (name, club and serial), harness boss faces |
| Rear stock | Rear (shoulder) face of the butt arc, where the butt meets the shoulder | Cheek face, both sides of the struts |

Finish and look:

- One colour for all rigid parts. Textured PEI gives the caps a matching texture.
- No ironing or fuzzy skin on the marking face or the IBU flat.
- Layer lines on the upright parts run round the stock, like rings; on the main body they run along it. Same colour and 0.24 mm layers keep them reading as one stock.

After printing (PAHT-CF):

1. Let the part cool in the closed chamber to below 40 °C.
2. Remove brim and the few remaining supports. Support for PA/PET peels off by hand; do not pry inside channels.
3. Anneal at 100 °C for 8 h, part lying on its side on a flat tray, slow ramp both ways.
4. Check each beam slides in by hand. If a roof bridge sagged, report the spot and the amount (no sanding: the fix goes into the CAD).
5. Fit T-nuts, beams, screws and snap caps.

First print to run: a 40 mm long coupon of each socket and channel end (cut from the oc8 export), PLA, to check bridge sag against the 0.1 and 0.2 mm fits before a full part.

## Proposed design changes

D1 to D4 and D6 take the forestock and rear stock to zero supports; none is built yet, and all go into one batched rebuild once picked. No change touches the action or barrel interfaces or any IBU limit.

| Id | Change | Supports removed | Strength | Look | Recommend |
| --- | --- | --- | --- | --- | --- |
| D1 | Beam channel closed ends get a 45-degree roof: forestock a 10 mm pyramid (13 mm of plastic left to the tip), rear stock a 6 mm chamfer to an 8 mm flat (clears the bungee slot) | Both tall towers inside the channels | None: the beam end already has a 0.5 mm gap and the screws locate it | None, inside | Yes |
| D2 | Main body socket roofs (the up face, left side) get 0.2 mm more clearance, 0.3 in all | Makes the bridged roof safe against sag | None: the V ribs locate the beam, the side screws clamp it | None, inside | Yes |
| D3 | 45-degree ramps on the forestock's downward steps: mag pad rear end (X 242), harness boss rear face (X 363, T-slot mouth unchanged), undersides of the 4 mag-slot nubs | All supports on the forestock except the hand stop | None; the ramps add a little material at the roots | Small: square steps become sloped lead-ins, in line with the flowing style | Yes |
| D4 | Hand stop printed as its own part, on its side, held by the M5 sling bolt it already has plus a printed key into the forestock floor (no new screws) | The 135 mm support under the stop face | Better: layers run along the stop. The key takes the shear. | Fine joint line round the hand-stop root | Darren's call: reverses the r55 "fused hand stop" decision |
| D5 | Rear stock strength in the upright position: behind the beam (X -236 to the butt) layers run across the struts and hook. PAHT-CF across layers is 64 against 88 MPa tensile and 13 against 58 kJ/m² impact. | (strength item) | Keep upright with the 100 % modifier and a 250 N hook proof load, or add a second, longer rear beam | None for the first; the second needs a new cut plan | Keep upright, proof-load first |
| D6 | Rear stock: triangle window turned so a corner points to the butt; comb arm top curve kept at 45 degrees or steeper | The window and comb supports | Neutral | Visible: the window points the other way | Darren's call |
| D7 | Barrel channel left lip as a 45-degree flat for its top 10 mm | One hidden support strip | None | Hidden under the barrel | No: it touches the barrel interface, which is locked |

Result if D1 to D4 and D6 are taken: forestock and rear stock print with **zero supports**; the main body keeps supports only inside the mag well and trigger pocket (locked action geometry, short, open at both ends) and on the grip and block flank.

### Decided and coded

Darren picked D1, D2, D3, D4 and D6, and kept the rear stock upright with a proof load (D5). They are coded in [PR 55](https://github.com/KomplexMojo/print-design/pull/55), not built yet.

- D3 also chamfers the rear ends of the harness lips. The mag-slot nubs stand only 0.8 mm proud and print without support, so they are unchanged.
- D6 makes the fork window smaller, about 1180 mm² instead of 2700, because both 45-degree rear edges have to fit ahead of the plate band. The rear stock gets about 40 g heavier. The top hook now falls to the comb at 45 degrees (35 mm instead of 30).
- D4: print the hand stop on its side, flat face down. Its key (30 x 12 x 4 mm) seats in a pocket in the forestock underside, 0.15 mm clearance per side.

### Rear stock proof load (D5)

1. Print the rear stock in PETG at the final walls and infill (100 % behind the beam).
2. Mount it on the rear beam with the R1 to R3 screws and clamp the beam's front end.
3. Hang 25 kg (250 N) from the hook tip for 1 minute, then from the top hook tip.
4. Pass: no crack and no permanent set over 1 mm at the tip. Then print in PAHT-CF; otherwise the longer rear beam comes back.
