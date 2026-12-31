# bed-plug

## Purpose
A positive of Darren's wooden 1827F stock inlet, like the putty cast. It drops into the empty wooden stock to check
the caliper readings taken on 2026-12-28. It is not a model of the action. It replaces the r1 dummy action
(designs/dummy-action), which was shaped from our stock's roomier cavities and didn't fit.

## Reference photos
In the project's files: the gauge-profiles readings and Darren's photo of the screw pocket (20261229_041655.jpeg).

## Requirements
Distances are measured behind the front bedding bolt hole centre (X = -d). Depths are below the lowest point of the bed.

| Feature | Value | Source |
|---|---|---|
| Bed | Ø30.19, step to Ø28 10 ahead of the front bolt | calipers |
| Bolt holes | 6.8, spacing 84.3 to 85.1 | calipers |
| Recoil bar | 5.24 × 20.47, 3.5 proud, centre at 74.83 (calipers) or 75.83 (by eye): the slot covers both | calipers |
| Mag well | 16.08 wide, 3 to 65; front ledge to 10, 11.2 deep | putty + calipers |
| Mag rear bulge | 11.45 wide, to 70, about 10 deep, shooter's right | putty + scan; side confirmed (Darren 2026-12-29) |
| Trigger pocket | 102.5 to 167.5 × 26.07, 1.2 toward the bolt side; front shelf 6 long, 17 deep; side ledge 31 | calipers |
| Lower opening | 59 × 20 (plug goes 5 into it) | calipers (G by eye) |
| Nose | 10.26 × 13.84, round end, 14.9 deep | calipers, depth from scan |
| Safety notch | 23 long, floor 12 below the wall top, front at 95.5 (calipers) or 100 (scan) | calipers |
| Screw pocket behind the nose | left out | Darren 2026-12-29 |

## Mating parts and fits
Every plug is `clear` 0.3 mm under the wood on each side (Darren card 2026-12-29). Each plug column slides in its
deck window with the `slide` fit. The rear pin is narrowed along the bore so that bolt spacings from 84.3 to 85.1
all seat.

## Loads and environment
Hand fitting only.

## Material and print setup
PETG Basic (no PLA is loaded in the AMS), default profile, no supports. Four pieces, each printed with its flat
top face down. The bed prints deck down, with the curve on top. The plugs print flange down.

## Acceptance criteria
- [ ] Bed alone: rests on the curve with both pins in the holes, the bar in its slot, and the nose clear of the step
- [ ] Mag, trigger and safety plugs, one at a time: each drops in with its flange flat on the deck (a gap under the flange means the plug is too deep)
- [ ] Safety tab: slide it forward until it stops, then read the front position on the deck scale (95.5 vs 100)

## Open questions
- Nose depth and safety notch width come from the scan.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | First version | Check the wooden stock readings |
| 2 | Mag and trigger plugs follow the November scan's outlines (scan/outlines.json), stacked in depth bands with 0.3 mm a side; mag plug stops 14 down, trigger nose 14 down, lower trigger tongue to 33; screw pocket left out; deck windows follow the outlines | r1 didn't seat: the wood's ends are round, the trigger pocket narrows ~10 mm sooner, and the mag well has a ledge at its front (Darren card 2026-12-31) |

Open for r2 (needs the stock, Darren away): the narrow opening at the bottom of the mag well (below ~15, not in the scan) and the trigger nose floor (14.9 by calipers or ~28 by scan). Both plugs stop short of them. The scan's front bolt hole sits at scan X 123.5; outlines are measured from it.
