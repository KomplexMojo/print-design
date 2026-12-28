# raven-familiar

## Purpose
The body of Darren's AI Familiar, version 1: a perched crow/raven that sees, hears and speaks.
**Stage: concept.** Shape and component layout only. It is not split, mounted or printable yet.

## Look
Body faces the viewer, head turned so the beak points to the viewer's right and tilted 10 deg,
camera in the eye that faces forward. Original model, using two photos Darren shared as pose reference
(a perched crow, and a raven head and throat).

## Components (version 1)
| Part | Envelope used (mm) | Source |
|---|---|---|
| Raspberry Pi 3B | 85 x 56 x 19, vertical | datasheet board size, height approximate |
| Waveshare UPS Module 3S + 3x 18650 | 93 x 60 board (Waveshare), 28 tall | height guess |
| Pi camera on ribbon (eye) | 25 x 24 x 7 | typical v1/v2 board; which camera unknown |
| Mic transmitter board + battery (beak) | 36 x 17 x 13 | guess |
| Mic USB receiver | 18 x 14 x 45 | guess |
| Micro USB power adapter | 20 x 18 x 40 | guess |
| Speaker: GELRHONR mini, Amazon B0GVN7L9WY (USB power, 3.5 mm audio, 1.2 m cable) | 45 x 35 x 45 | listings say 40 to 45 across; depth unknown, measure |
| 6 ft USB-C charging cable coil | 62 dia x 22 | guess |

## Requirements
- Fits the H2S (340 x 320 x 340) in pieces. The assembly is about 275 x 245 x 370.
- UPS charge port and switch reachable from outside (openings not modelled yet).
- Camera ribbon: Pi CSI to eye is estimated at about 140 mm of cable against a standard 150 mm.
- Beak removable or split so the transmitter can be fitted.

## Material and print setup
Black PLA (silk or glossy would give the raven sheen). Orientation and splits not decided.

## Acceptance criteria
- [ ] Darren approves the look
- [ ] Every component envelope is measured and fits (`fit_report()` all zero)
- [ ] Camera sees out of the eye with no vignetting
- [ ] Stands without tipping

## Open questions
Camera model and ribbon length; transmitter, receiver, power adapter and speaker sizes;
UPS stack height with cells; size of the charging cable plug.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | Concept shape and layout | First version |
