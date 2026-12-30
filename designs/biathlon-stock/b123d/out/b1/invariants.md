# Design invariants: b1

**PASS**: 112 of 112 checks pass.

## All checks

| | Check | Constraint | Result |
|---|---|---|---|
| ok | locked-action-params | Fixed 1827F action interface values are unchanged | 22 values match |
| ok | locked-trigger-slot | Trigger slot rear end at X -46, the factory 60 mm slot (1827F; -26 from PR 60 to card A, -44 before PR 60) | 7 values match |
| ok | measured-params | Measured and decided values the build must not drift from (review F-08, F-09) | 3 values match |
| ok | bed-receiver-clear | Receiver bed Ø30.19 is clear along the action (X -105 to 133; 137 until 2026-12-14) | clear |
| ok | nothing-above-stock-top | Stock top beside the action and barrel stays at Y -1.0 (nothing reaches the bore line) | clear |
| ok | bed-floor-rear | Receiver sits on the bed floor between trigger pocket and rear bolt | 100% solid |
| ok | bed-floor-front | Receiver sits on the bed floor ahead of the locating pin | 100% solid |
| ok | bed-width-right | Bed wall on the right is at Z +15.1 (bed width 30.19) | 100% solid |
| ok | bed-width-left | Bed wall on the left is at Z -15.1 (bed width 30.19) | 100% solid |
| ok | cross-key-seat | Cross key seat is open for the 20.0 x 5 key at X 42.9 (short cradle 2026-12-14, 10 c-c from the rear bolt; 5.41 from X 45 before), 4 mm below the bed (+0.5); region is common to both | clear |
| ok | locating-pin | Locating pin hole Ø4 at X 131 is open | clear |
| ok | rear-bolt-bore | Rear action bolt / pillar bore is at X 35.4 on the centreline | clear |
| ok | rear-bolt-bore-cradle | Rear bedding pillar bore runs up through the cradle to the bed (the action bears on the pillar) | clear |
| ok | rear-bolt-cradle-pillar | Cradle hole at the rear bolt is pillar size (10.2), not larger | 100% solid |
| ok | rear-bolt-position | Stock surrounds the rear bolt bore above the head seat (bore not moved or enlarged) | 100% solid |
| ok | front-bolt-bore | Front action bolt pillar bore (10.2) is at X 120.71 on the centreline (120.5 before 2026-12-14; regions centred between), from the bed down | clear |
| ok | front-bolt-position | Stock surrounds the front pillar bore (bore not moved or enlarged; the mag well opens its rear quarter) | 78% solid |
| ok | rear-bolt-counterbore | Rear bolt head recess dia 11 from the underside up to Y -32.1 (DIN 7984 M6 x 25 reaches the action) | clear |
| ok | grip-guard-tab-slot | Slot in the main body takes the grip guard's hooked front tab | clear |
| skip | rear-bolt-access | The rear bolt and its dia 10 head pass up through the guard sweep and block from below | skipped: not this build option (absent_param lu_dv_w) |
| skip | grip-front-nut-floor | The grip guard's two front M4 nuts lie on solid main body floor (they cannot pull through to the underside) | skipped: not this build option (absent_param lu_tab_len) |
| ok | front-bolt-counterbore | Front bolt head recess dia 11 from the underside up to Y -32.1 | clear |
| ok | rear-bolt-washer-shoulder | Rear bolt washer shoulder at Y -31.1, printed ring round the pillar that the 16 mm washer bears on, so the stock cannot pull off the action (Darren 2026-12-10, no epoxy) | 100% solid |
| ok | front-bolt-washer-shoulder | Front bolt washer shoulder at Y -31.1 (as the rear; open to the mag well at the back) | 76% solid |
| ok | bolt-washer-clear | Both washer and head counterbores (16.5) are open from the underside up to the shoulder | clear |
| ok | trigger-pocket-clear | Trigger pocket X -51 to 20, 26.2 wide, 1.2 mm toward the bolt side, floor 44.5 below the bore | clear |
| ok | trigger-pocket-wall-bolt-side | Trigger pocket wall on the bolt side is at Z -14.3 | 100% solid |
| ok | trigger-pocket-wall-far-side | Trigger pocket wall on the far side is at Z +11.9 | 100% solid |
| ok | trigger-pocket-floor | Trigger pocket floor is at Y -44.5 (scan ledge 44.5 below the bore) | 100% solid |
| ok | trigger-slot-clear | Trigger slot open from the pocket down to the finger hole from X -26 forward (round front end to X 14), and a blind recess 6 mm below the ledge back to X -46 so the trigger group drops in fully (Darren card A, 2026-12-13; z kept to what both hands share) | clear |
| ok | finger-opening-clear | Finger opening in the guard is clear (trigger finger reaches the blade) | clear |
| ok | finger-room-ahead-of-trigger | Room for a gloved finger ahead of the trigger blade (X 0); the opening's front is the factory X 27, so the blade sits mid-opening (Darren 2026-12-11, winter gloves) | clear |
| ok | guard-closed | Trigger guard is closed and rigid underneath (IBU) | 100% solid |
| ok | block-finger-dip | Finger dip in the standing block's top front under the magazine release, 10 mm deep, so a gloved finger reaches between lever and block (Darren 2026-12-10); a round dish, a semicircle seen from the front (Darren 2026-12-12) | clear |
| ok | mag-well-clear | Magazine well X 56 to 116, 15 wide, open from the bed down | clear |
| ok | mag-free-drop | Magazine drops free; nothing (standing block included) below the magazine body | clear |
| ok | mag-well-side-right | Mag well right wall is at Z +7.75 | 100% solid |
| ok | mag-well-side-left | Mag well left wall is at Z -7.75 | 100% solid |
| ok | mag-well-front | Mag well front wall is at X 116.25 (above the front bolt's head seat) | 100% solid |
| ok | mag-well-rear | Mag well rear wall is at X 55.75 | 100% solid |
| ok | bolt-notch-clear | Fortner bolt-handle notch X -71 to 2, down to 17.6 below the bore, on the bolt side | clear |
| ok | bolt-notch-floor | Bolt-handle notch floor is at Y -17.6 (behind the safety-lever notch) | 100% solid |
| ok | safety-lever-notch | Safety-lever notch in the cradle wall, 30 long x 4.5 deep, -4 to +26 from the bolt-notch front, down past the bed line | clear |
| ok | bolt-side-open-rear | Bolt side is open from the bolt notch back past the action rear, like the factory stock (bolt end and thumb pass) | clear |
| ok | no-notch-far-side | The side away from the bolt keeps its wall up to the stock top | 100% solid |
| ok | bolt-travel-clear | Stock stays below the bolt for its 45 mm travel behind the action (X -150 to -105) | clear |
| ok | thumb-room-clear | Thumb room behind the bolt travel (athlete-fitted length) stays low | clear |
| ok | barrel-channel-clear | Barrel channel dia 28 from the action front to the forend tip (collar dia 24.2, barrel 18.05) | clear |
| ok | ibu-depth-140 | IBU depth below the bore ≤ 140 mm from the grip's front to the forend tip (block, guard, forestock and hand stop count; the pistol grip does not, F-09) | clear |
| ok | ibu-cheek-40-right | Cheek piece ≤ 40 mm thick (right side) | clear |
| ok | ibu-cheek-40-left | Cheek piece ≤ 40 mm thick (left side) | clear |
| skip | ibu-marking-right | IBU marking panel (right side), a sticker area - flat and unbroken, ≥ 40 mm high, 50 long, from 150 mm ahead of the trigger | skipped: not this build style (absent_option option_d) |
| skip | ibu-marking-right-flat | Nothing stands out of the right sticker area (flat within 0.9 mm) | skipped: not this build style (absent_option option_d) |
| skip | ibu-marking-left | IBU marking panel (left side), a sticker area - flat and unbroken, ≥ 40 mm high, 50 long, from 150 mm ahead of the trigger | skipped: not this build style (absent_option option_d) |
| skip | ibu-marking-left-flat | Nothing stands out of the left sticker area (flat within 0.9 mm) | skipped: not this build style (absent_option option_d) |
| ok | ibu-marking-face-floor-od | IBU marking panel (face side) on the Option D panel floor, flat and unbroken, ≥ 40 mm high, 50 long, from 150 mm ahead of the trigger | 100% solid |
| ok | ibu-marking-face-floor-flat-od | Nothing stands out of the face-side panel floor under the sticker (flat within 0.9 mm) | clear |
| ok | ibu-marking-mag-floor-od | IBU marking panel (mag side) on the Option D panel floor, flat and unbroken, ≥ 40 mm high, 50 long, from 150 mm ahead of the trigger | 100% solid |
| ok | ibu-marking-mag-floor-flat-od | Nothing stands out of the mag-side panel floor under the sticker (flat within 0.9 mm) | clear |
| ok | ibu-marking-right-no-hardware | No bought part (bolt head, nut) in the outer 2 mm under the right marking surface (F-10) | clear |
| ok | ibu-marking-left-no-hardware | No bought part (bolt head, nut) in the outer 2 mm under the left marking surface (F-10) | clear |
| skip | mag-slot-clear-1 | Spare-mag slot 36 x 9.5 x 42 deep from its mouth on the 5 mm pad (r59), 4 mm corners, axis tilted 7° toward the butt, row from mag_holder_start (X 252, Darren 2026-12-08, F-02; was 242) at 44 pitch, mag side (slot 1) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-clear-2 | Spare-mag slot 36 x 9.5 x 42 deep from its mouth on the 5 mm pad (r59), 4 mm corners, axis tilted 7° toward the butt, row from mag_holder_start (X 252, Darren 2026-12-08, F-02; was 242) at 44 pitch, mag side (slot 2) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-clear-3 | Spare-mag slot 36 x 9.5 x 42 deep from its mouth on the 5 mm pad (r59), 4 mm corners, axis tilted 7° toward the butt, row from mag_holder_start (X 252, Darren 2026-12-08, F-02; was 242) at 44 pitch, mag side (slot 3) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-clear-4 | Spare-mag slot 36 x 9.5 x 42 deep from its mouth on the 5 mm pad (r59), 4 mm corners, axis tilted 7° toward the butt, row from mag_holder_start (X 252, Darren 2026-12-08, F-02; was 242) at 44 pitch, mag side (slot 4) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-depth-1 | Spare-mag slot bottom is 42 deep along its tilted axis (slot 1) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-depth-2 | Spare-mag slot bottom is 42 deep along its tilted axis (slot 2) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-depth-3 | Spare-mag slot bottom is 42 deep along its tilted axis (slot 3) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-depth-4 | Spare-mag slot bottom is 42 deep along its tilted axis (slot 4) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-length-1 | Spare-mag slot ends are 36 apart (measured square to the tilted axis) (slot 1) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-length-2 | Spare-mag slot ends are 36 apart (measured square to the tilted axis) (slot 2) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-length-3 | Spare-mag slot ends are 36 apart (measured square to the tilted axis) (slot 3) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-length-4 | Spare-mag slot ends are 36 apart (measured square to the tilted axis) (slot 4) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-height-1 | Spare-mag slot is 9.5 high (Y -29.5 to -20) (slot 1) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-height-2 | Spare-mag slot is 9.5 high (Y -29.5 to -20) (slot 2) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-height-3 | Spare-mag slot is 9.5 high (Y -29.5 to -20) (slot 3) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-slot-height-4 | Spare-mag slot is 9.5 high (Y -29.5 to -20) (slot 4) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-tab-free-1 | Each slot's retention tab is cut free underneath, so it can flex (#19) (slot 1) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-tab-free-2 | Each slot's retention tab is cut free underneath, so it can flex (#19) (slot 2) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-tab-free-3 | Each slot's retention tab is cut free underneath, so it can flex (#19) (slot 3) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-tab-free-4 | Each slot's retention tab is cut free underneath, so it can flex (#19) (slot 4) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-nub-1 | Each slot has the 1.8 mm nub standing 0.8 proud, about 14 mm in from the mouth (#10, (slot 1) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-nub-2 | Each slot has the 1.8 mm nub standing 0.8 proud, about 14 mm in from the mouth (#10, (slot 2) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-nub-3 | Each slot has the 1.8 mm nub standing 0.8 proud, about 14 mm in from the mouth (#10, (slot 3) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-nub-4 | Each slot has the 1.8 mm nub standing 0.8 proud, about 14 mm in from the mouth (#10, (slot 4) | skipped: not this build option (absent_param oc_mag_z0) |
| skip | mag-pad | A 5 mm raised pad runs round the whole row of spare-mag slots, so the mags reach 5 mm less deep into the forestock (r59, Darren 2026-12-07) | skipped: not this build option (absent_param oc_mag_z0) |
| ok | mag-top-slot-clear-1 | Option C top-loading spare-mag slot 30.76 x 9.68 x 42 deep (mag body 30.26 x 9.18 + 0.25 slide fit, Darren caliper 2026-12-15), 1 mm corners, 0.5 mm mouth round from the stock top, beside the front beam (inner wall 17.5 from the centre plane), axis leaning 7° toward the butt going in, row from mag_holder_start at 38.76 pitch, mag side (slot 1) | clear |
| ok | mag-top-slot-clear-2 | Option C top-loading spare-mag slot 30.76 x 9.68 x 42 deep (mag body 30.26 x 9.18 + 0.25 slide fit, Darren caliper 2026-12-15), 1 mm corners, 0.5 mm mouth round from the stock top, beside the front beam (inner wall 17.5 from the centre plane), axis leaning 7° toward the butt going in, row from mag_holder_start at 38.76 pitch, mag side (slot 2) | clear |
| ok | mag-top-slot-clear-3 | Option C top-loading spare-mag slot 30.76 x 9.68 x 42 deep (mag body 30.26 x 9.18 + 0.25 slide fit, Darren caliper 2026-12-15), 1 mm corners, 0.5 mm mouth round from the stock top, beside the front beam (inner wall 17.5 from the centre plane), axis leaning 7° toward the butt going in, row from mag_holder_start at 38.76 pitch, mag side (slot 3) | clear |
| ok | mag-top-slot-clear-4 | Option C top-loading spare-mag slot 30.76 x 9.68 x 42 deep (mag body 30.26 x 9.18 + 0.25 slide fit, Darren caliper 2026-12-15), 1 mm corners, 0.5 mm mouth round from the stock top, beside the front beam (inner wall 17.5 from the centre plane), axis leaning 7° toward the butt going in, row from mag_holder_start at 38.76 pitch, mag side (slot 4) | clear |
| ok | mag-top-slot-depth-1 | Option C spare-mag slot bottom is 42 deep along its leaning axis (slot 1) | 100% solid |
| ok | mag-top-slot-depth-2 | Option C spare-mag slot bottom is 42 deep along its leaning axis (slot 2) | 100% solid |
| ok | mag-top-slot-depth-3 | Option C spare-mag slot bottom is 42 deep along its leaning axis (slot 3) | 100% solid |
| ok | mag-top-slot-depth-4 | Option C spare-mag slot bottom is 42 deep along its leaning axis (slot 4) | 100% solid |
| ok | mag-top-slot-width-1 | Option C spare-mag slot is 9.68 wide (inner wall at 17.5, outer wall at 27.18 from the centre plane) (slot 1) | 100% solid |
| ok | mag-top-slot-width-2 | Option C spare-mag slot is 9.68 wide (inner wall at 17.5, outer wall at 27.18 from the centre plane) (slot 2) | 100% solid |
| ok | mag-top-slot-width-3 | Option C spare-mag slot is 9.68 wide (inner wall at 17.5, outer wall at 27.18 from the centre plane) (slot 3) | 100% solid |
| ok | mag-top-slot-width-4 | Option C spare-mag slot is 9.68 wide (inner wall at 17.5, outer wall at 27.18 from the centre plane) (slot 4) | 100% solid |
| ok | mag-top-pad | Option C mag pad gives the top-loading slots a solid outer wall along the whole row | 96% solid |
| ok | option-c-backbone | Backbone as decided, front beam 330 V-slot, solid rear bar 168, rear joint at X -155, forend tip 495, nominal 20 x 20 | 5 values match |
| skip | option-c-backbone-r68 | Option C backbone as decided, one cut of a 500 mm V-slot bar at 330, rear joint at X -140, forend tip 495, nominal 20 x 20 profile | skipped: not this build option (absent_param oc_rb_tap_d) |
| ok | spare-round-bores | Six .22 LR bores in one horizontal row in the swept-fork butt's comb, side away from the cheek, 10 pitch from X -202, 10 below the comb top (r63, was 15), leaning 20 deg (going in toward the butt plate), open from 2.5 to 20 mm in (r58) | clear |
| skip | spare-rounds-main-body-closed | The main body has no spare-round bores any more (r56/r57 side column and the old underside bores are gone) | skipped: not this build style (absent_option option_d) |
| ok | spare-rounds-main-body-closed-od | The main body has no spare-round bores any more (r56/r57 side column and the old underside bores are gone) | 99% solid |
| ok | harness-t-slot-open | Harness T-slot track (13.4 wide, 2.5 undercut) and neck are open at the measured harness position | clear |
| ok | harness-entry-toward-butt | Harness block drops in through the entry window at the butt end of the T-slot | clear |
| ok | harness-lips | The 5 mm T-slot lips hold the harness block at its measured position | 100% solid |
| ok | harness-stop-muzzle | Harness T-slot is closed toward the muzzle (a loose nut cannot let the rifle fall) | 100% solid |
| ok | sling-slot-open | The sling's end tab slides in from the rear of the hand stop to past the bolt line, and the brass grommet's centre channel is open to the bolt (r59, Darren 2026-12-07) | clear |
| ok | sling-bolt-floor | Solid hand stop under the sling slot on each side of the bolt recess (no separate clamp plate, r59) | 100% solid |
| ok | hardware-recessed | Every bought part is clear of the print and recessed (nothing snags clothing) | 47 parts recessed and clear |
| ok | fits-h2s | Every printed part fits the H2S build volume 340 × 320 × 340 (lying on any side, turned on the plate if needed) | 8 parts fit (main_body fits only with its Z axis up, turned 35° on the plate) |
