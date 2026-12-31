# camera-skadis-mount

## Purpose
Hangs the OV5647 ribbon camera on the SKÅDIS board, looking straight out, without screws.

## Requirements
| Requirement | Value | Source |
|---|---|---|
| Camera board | 25 x 23.9 x 1.0 mm | Pi camera v1 drawing, recalled; Darren's board not measured |
| Ribbon | leaves the bottom edge | Pi camera v1 layout |
| SKÅDIS clip | printloop/skadis.py | proven on the Pi mount |

## Material and print setup
PETG, `petg` variant, no supports (45° under the lips).

## Acceptance criteria
- [ ] Board slides in from the top and stays without rattling
- [ ] Ribbon connector and lens are clear of the mount
- [ ] No tension on the ribbon where it leaves the board

## Open questions
Is the board the 25 x 24 mm style? No tilt: the camera looks square out of the wall.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | First version | |
