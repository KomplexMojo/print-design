# pi3-skadis-mount

## Purpose
Hangs the AI Familiar's Raspberry Pi 3 Model B on an IKEA SKÅDIS pegboard for the
first working version, with camera ribbon, micro USB power and USB plugs connected.

## Reference photos
None yet.

## Requirements
| Requirement | Value | Source |
|---|---|---|
| Pi 3B board | 85 x 56 mm | Official drawing RPI-3B-V1_2, checked 2026-12-28 |
| Pi mounting holes | 58 x 49 mm, 3.5 mm inset, M2.5 | Official drawing RPI-3B-V1_2, checked 2026-12-28 |
| SKÅDIS slot | 5 x 15 mm, board 5 mm, 40 mm between slots in a row | nominal, not measured |

## Layout
Pi flat against the board, component side out. Micro USB, HDMI and audio face
down, USB/Ethernet right, microSD left, GPIO up. The camera ribbon leaves the CSI
connector upward. The clips sit above the board, so the Pi stays screwed on when
you unhang it. The camera is not held by this mount.

## Mating parts and fits
- Clip 4.6 mm in the 5 mm board slot and in a 4.9 mm plate slot.
- Four M2.5 x 6 screws cut into 2.2 mm pilot holes.

## Loads and environment
About 50 g of Pi plus cable drag. Indoors.

## Material and print setup
PETG (Bambu PETG Basic, `petg` variant), no supports. Plate flat, clips on their sides.

## Acceptance criteria
- [ ] Clip passes through the board slot and drops into place without forcing
- [ ] Plate hangs flat and does not fall off when a cable is plugged in
- [ ] All four Pi holes line up and the screws hold
- [ ] Micro USB, microSD and USB plugs go in without touching the board or mount

## Open questions
Screws on hand? Actual slot and board thickness.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | First version | |
