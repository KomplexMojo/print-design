# r48 checks (2026-11-28, hooks updated 2026-11-29)

## Decisions on the open items (Darren, 2026-11-29)
1. Rear stock bed fit: bottom hook 82 -> 80 and top hook 44 -> 36, so it prints lying on its side with no supports
   (80 alone still missed by about 0.4 mm).
2. Front bedding bolt head 0.75 mm into the magazine path: kept. Darren checks the mag drops free on the PLA cradle reprint.
3. Safety lever on the bolt-handle side (`safety_side = bolt_dir`), as built.
4. Bolt thread depth into the action: `act_thread_engage` stays 8, a placeholder until Darren measures it.
5. Mag slot tilt toward the butt going in, as built.
6. Spare rounds stay ahead of the action.

Build: `fusion/build_r48.log`. Export: `exports/r48/`. Invariants report: `out/invariants-r48.md` (regenerate with
`python3 fusion/invariants.py --export exports/r48 --report out/invariants-r48.md`).

## Build
Every body valid with one lump, `chk_* below zero: none`, `timeline problems: none`, `skipped rounds: none`.
Notes: 2 rear-stock side edges and 14 butt-window rim edges took half their round (2 mm and 2.5 mm) where tight.
(Rebuilt 2026-11-29 with the hooks at 80 / 36; one plate-rim edge that would not round with its tangent chain now
rounds on its own.)

## Invariants: 76 of 76 pass
Changed on purpose in `fusion/invariants.yaml` (each says why in its source line):
- locked params: `act_screw_front_x` 122.5 -> 120.5, `act_screw_rear_x` 37.4 -> 35.4 (#12, #26); `act_key_w` 4.5 -> 5.41,
  new `act_key_len` 20 (#8, #21); new `barrel_float` 3 (#22).
- action bolts: every check moved to X 35.4 / 120.5; counterbores dia 13 to Y -54 -> dia 11 to Y -32.1 (DIN 7984
  M6 x 25, #7); front bore is the plain 6.6 hole (no pillar); head-seat checks rewritten for the new seat height.
- `bed-floor-rear` box ends at X 29.8 (the rear pillar bore now reaches X 30.3).
- `mag-well-front` checked above Y -30 only: below the head seat the front counterbore opens into the well.
- `cross-key-seat` 20 x 5.41, 4.5 deep (#8).
- `bolt-notch-floor` box ends at X -28.5, new `safety-lever-notch` keep-out (#35).
- `barrel-channel-clear` r 12 -> 13.8 (dia 28, #22).
- spare mags: all four checks rewritten for the 7° tilt and slots 1 mm lower; new `mag-tab-free` and `mag-nub` (#18, #19).
- new `spare-round-bores` (#20).
- harness: track 13.4 wide with 2.5 undercut, lips 5 (#13).
- `hardware-recessed`: `outline_margin` 35 (the bedding bolt heads sit 30 mm up their counterbores).
- `fits-h2s`: may turn a part on the plate (0.25° steps) or stand it on another face (`allow_rotation`), 2 mm margin.
- `test_invariants.py`: mutation baseline r47 -> r48.

## Snapshot diff against views-golden (r47): warn only, not approved
All 11 views changed (SSIM 0.66 to 0.76, 5 to 23 % of pixels; same after the hook change), as expected for this many changes. Overlays in
`out/snapshots-r48/`. Approve with `snapshot_diff.py --candidate ../views-r48 --approve` once Darren accepts the look.

## Print-bed fit, Bambu H2S (340 x 320 x 340)
| Part | Size (mm) | Fits |
|---|---|---|
| rear_stock | 392 x 197 x 50 | **Yes, lying on its side**, turned about 58° (148°) on the plate: footprint 335.8 x 315.0, 4.2 mm spare each way, no supports. Needed the hooks at 80 / 36 (at 82 / 44 it missed by 1 mm). |
| main_body (+ cradle, lower unit) | 323 x 135 x 50 | yes, on its side |
| forestock | 284 x 61 x 58 | yes |
| hand_stop, sling_clamp, covers | small | yes |

## Strength estimates, PAHT-CF

Hand calculations on the r48 sections, simple beam theory, no stress concentrations. Allowable used: 30 MPa, a cautious
figure for PAHT-CF that has taken up moisture, at -30 °C, loaded partly across layers (dry in-layer tensile strength on
data sheets is around three times that). All parts lie on their side on the plate, so bending in the stock's side
view runs along the layers.

| Feature | Load | Critical section | Stress | Margin |
|---|---|---|---|---|
| Bottom hook (reach 80, tapers 25 to 10 wide) | 50 N at the tip, down | mid-reach: 17.5 wide x 13.7 high, M = 2.0 N·m | 3.7 MPa | x8 |
| Bottom hook | 50 N at the tip, down | root at the plate: 25 x 24.6, M = 4.0 N·m | 1.6 MPa | x19 |
| Bottom hook | 50 N at the tip, sideways | mid-reach, M = 2.0 N·m about Y | 2.9 MPa | x10 |
| Top hook (reach 36, 25 wide) | 50 N at the tip | root: 25 x 18, M = 1.8 N·m | 1.3 MPa | x22 |
| Butt frame at the front window (25 wide struts) | 50 N at the bottom hook tip, 217 mm away (10.9 N·m) | comb beam 25 x 17 + lower strut 25 x 13.4, I = 1.5e6 mm^4 | 0.4 MPa | x70 |
| Same, 5x shock (drop on the hook) | 54 N·m | as above | 2.0 MPa | x15 |
| Harness T-slot lips (5 mm, 2 lips x 18 engaged) | rifle 4.5 kg x 5 shock = 221 N pulling the block out | lip roots in shear, 180 mm^2 | 1.2 MPa | x25 |
| Same | 221 N | each lip as a 1.45 mm cantilever, 18 x 5 section | 1.1 MPa | x27 |
| Harness stop (muzzle end of the slot) | 221 N along the bore | neck bearing 10 x 5 / shear-out of the stop, about 45 mm^2 | 4.4 / 4.9 MPa | x6 |

Notes:
- The weakest point is the harness stop in shear-out, and only if the nut is loose (the clamp normally carries the load
  by friction on the lips). Its lips pull outward across the forestock's layers when printed on its side: check the
  layer bond on the test print. Widen the boss wall ahead of the stop (`mini_wall`) if it shows any whitening.
- The hooks see far less than these numbers in use (the armpit and shoulder press on them); 50 N at the tip is the
  agreed check load.
- The 25 mm struts are not the limit: the frame works as a deep truss. Darren's rule (widen struts, not the body,
  if marginal) is not needed at these loads.
