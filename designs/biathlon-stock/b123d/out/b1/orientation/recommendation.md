# Recommendation: which way up to print each part (issue #124)

Advice from estimates, not a rating. **Darren decides; nothing has been changed.** The stock is not for live ammunition (epic #102).
Figures: [report.md](report.md). The third-party tool print-orientation has not judged these parts; everything here is from our CalculiX check.

## Rear stock: keep printing it upright, butt at the top

| Position | SF left / right, PAHT-CF | SF left / right, PETG proof print | Supports cm³ | In the beam channel cm³ | Visible faces marked |
|---|---|---|---|---|---|
| **Upright, butt up (now)** | 2.19 / 2.14 | 1.14 / 1.10 | 6 | 0 | none |
| Flat on its side, left side up | 4.28 / 3.96 | 1.83 / 1.77 | 249 | 32 to 37 | about 175 cm² of the right side |
| On its side, tilted 23° | 4.13 / 4.23 | 1.77 / 1.82 | 502 | 28 to 30 | about 182 cm² of the right side |
| Top up, tilted 26° | 3.88 / 3.91 | 1.77 / 1.77 | 234 | 33 | about 98 cm², mostly the underside |
| Bottom up | 3.42 / 3.76 | 1.81 / 1.80 | 478 | 35 | about 90 cm², mostly the comb and top |

SF is the weakest load case. In most positions that is 25 kg on the last 15 mm of the bottom hook.

Turned, the plastic is about twice as strong. I would still keep it upright:

1. **The plastic is not the weakest link.** The same 25 kg hook load bends the rear aluminium beam first: SF 0.92 if the bar is T5, 1.43 if
   it is T6 (temper unconfirmed). Turning the print changes neither.
2. **Every stronger position fills the beam channel with 28 to 37 cm³ of supports.** The channel is about 95 mm deep, closed at one end and
   ribbed. Supports there have locked in behind the ribs before (print guide), and leftovers spoil the fit of the beam.
3. **Every stronger position marks a show face**, against the rule that visible faces print clean.
4. Upright meets the gate of 2.0 in PAHT-CF, but **only just**. Two meshes can differ by about 10 %, so read it as "about 2".

**What would change this:** once the rear beam question is settled, the hook becomes the limit. If more margin is wanted then, flat on its
side is the position to try: among the strongest, with half the supports of the tilted one. Slice it first and check that the channel can be cleared.

**PETG proof print:** no position solved reaches 2.0 with 25 kg on the hook tip. Upright it is only 1.1, so it may crack in the proof load.
A pass or fail in PETG doesn't carry over to PAHT-CF.

## The other parts: leave them as they are

| Part | SF now, left / right | SF turned, left / right | Why leave it |
|---|---|---|---|
| Main body | 1.60 / 1.57 | 1.72 / 1.67 | **Below the gate either way.** The rear socket needs another fix than turning the print |
| Forestock | 29.8 / 25.2 | not better / 32.7 | Ample. Turning puts about 97 cm³ of supports in the channel |
| Hand stop | 31.8 / 31.8 | 39.0 / 39.0 | Ample |
| Grip and guard | 6.5 / 6.5 | 8.2 / 8.2 | Ample. Turning costs 66 cm³ of supports and marks about 28 cm² |
| Standing block | 58.9 / 58.8 | not better | Ample |

## What this doesn't tell you

- Support figures are our 45 degree estimate, not a slice. Upright also has about 219 cm³ under overhangs already accepted in
  `overhang_baseline.json`; the print guide prints them without supports.
- Loads and strengths are assumptions (`fea_cases.yaml`). Bad layer bonding, wet, cold or old nylon and impact are not in the safety factors.
- No part has been broken to check any of this.
