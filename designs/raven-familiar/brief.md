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
| Pi camera on ribbon (eye) | 25 x 24 x 12.4 | real modules are 9 to 12.4 mm deep; 12.4 used to fit the deepest. Model still uses 7 (see PR) |
| Mic transmitter board + battery (beak) | 36 x 17 x 13 | guess |
| Mic USB receiver | 18 x 14 x 45 | guess |
| 12.6 V 2 A supply, barrel plug into the UPS DC5521 socket (not USB-C) | not measured | supply spec; size unknown. Model still has a 20 x 18 x 40 guess (see PR) |
| Speaker: GELRHONR mini, Amazon B0GVN7L9WY (USB power, 3.5 mm audio, 1.2 m cable) | 45 x 35 x 45 | listings say 40 to 45 across; depth unknown, measure |
| USB-C to micro-USB cable, inside; powers the Pi | not measured | stays inside the body. Not a charging cable. Coil space not needed until measured |

## Requirements
- Fits the H2S (340 x 320 x 340) in pieces. The assembly is about 370 mm overall (about 275 x 245 x 370).
- No bay for other hardware in phase 1.
- UPS DC5521 charging socket and switch reachable from outside (openings not modelled yet). The 12.6 V 2 A supply plugs in here, not USB-C.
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
UPS stack height with cells; size of the 12.6 V 2 A supply and its plug; length and coil space of the internal USB-C to micro-USB cable.
Wireless microphone facts (transmitter, receiver, battery) are still to be confirmed by Darren.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | Concept shape and layout | First version |
