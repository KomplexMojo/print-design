# Anschütz 1827F parts list vs stock design r47

Source: official Anschütz parts list, version 06/2015 (a public Anschütz document, kept out of this repository: ask Anschütz or a dealer for the 1827 F parts list). Checked 2026-11-28 against
`fusion_build_demo.py` r47 (branch claude/scan-inlet) and the factory stock scan (`design/scan-1827f/scan-vs-design.md`).

## Stock-side parts in the factory list

| No. | Part (item no.) | Hardware in the list | What it means for our stock | Status |
|---|---|---|---|---|
| 74, 75 | Bushing x2 (005236), socket head screw x2 (005151) | size not printed | Action screws. The measured 6.9 mm holes are M6 clearance, so M6 ISO 4762: head Ø10 x 6. Matches `act_screw_d` 6, `act_head_d` 10, `act_head_h` 6, counterbore Ø13 x 8. The bushings are the factory head seats; our 10 mm aluminium pillars replace them. | OK. Screw length not known: pillar 38.4 + about 8 mm thread in the receiver needs a screw of about 46 to 50 mm. |
| 61 | Abutment (003300) | – | The recoil block at X ≈ 45 (scan). A separate, orderable steel part. Our seat assumes a 4.5 x 6 x 34 mm cross key cut from key steel. | Size unconfirmed. Ordering 003300 gives the exact part. |
| 62 | Elastic compression piece x4 (009885) | – | Four spring plungers, one per spare-mag slot, that hold the spare magazines in. Our slots have no retention, only friction. | **Missing.** |
| 63, 64 | Extra cartridge dispenser (009803), ISO 7046 M4 x 22 countersunk | M4 | Spare-round holder on the stock side (relay spare rounds). Our stock has no mount. | **Missing.** |
| 65–67 | Swivel rail under the forend, 3 wood screws, ISO 1207 M3 x 4 stop | M3 | Hand-stop rail. Ours is a printed hand stop at the fitted position. | Not used (decided). |
| 68, 69 | Swivel rail on the side, 3 countersunk screws | – | Harness rail. Ours is the T-slot boss. | Not used (decided). |
| 70–73 | Raiser block x2, ISO 7046 M4 x 30 / M4 x 22, ISO 7089 4.3 washers | M4 | Standing block. Ours is the rigid heel plus TPU sock. | Not used (decided). |
| 76–79, 98–105 | Butt plate carrier, columns, plate, hook; ISO 4762 M5 x 18 / M5 x 10, DIN 6912 M5 x 12 | M5 | Adjustable butt plate. Ours is a fixed printed butt and hook. | Not used (decided). |
| 80–97 | Adjustable cheek piece, columns, ISO 4762 M5 x 14 / M5 x 12 | M5 | Ours is a fixed comb at the fitted height. | Not used (decided). |
| 22–24 | Thumb rest, breech | – | Ride on the bolt; covered by the 45 mm bolt travel plus thumb room. | OK |
| 37, 38, 42–45, 46–48 | Magazine guide, retainer, trigger 5020 and their screws | M5, pan head | Fixed to the action, not the stock. They set the 60 x 15 well and the trigger pocket, already measured from the scan. | OK |

## Other mismatch found

| Feature | Factory (scan) | Design r47 | Proposal |
|---|---|---|---|
| Barrel channel | Ø27.96 | Ø26 (`barrel_d` 22 + 2 x `barrel_float` 2) | Set `barrel_float` 3 → Ø28, same as factory. |

## Proposed changes (one rebuild, after Darren's answers)

1. Spare-mag retention: one spring plunger per slot (see decision).
2. Spare-round holder mount: flat pad with an M4 heat-set insert for ISO 7046 M4 x 22, if wanted (see decision).
3. Abutment seat sized to the genuine 003300 part once it is measured.
4. `barrel_float` 2 → 3 mm.
5. PARTS.md: action screws M6 ISO 4762, about 50 mm long, listed with a length check.

Nothing above touches the DECIDED list.
