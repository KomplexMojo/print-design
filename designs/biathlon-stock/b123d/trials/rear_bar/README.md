# Test design rb1: a stronger rear bar, socket and hook (#129)

> **Test design, not the stock. Not for live ammunition.** Every number is an estimate for a qualified person to review.
> The live build b1 is unchanged, and it changes only if Darren approves this.

**Recommended: rb1.** It reaches a safety factor (SF) of 2.0 at each weak point listed in #129, with room for the solver's 10 %
mesh scatter. It has three changes, and the first two are both needed:

1. **A solid 20 x 20 mm bar in 6082-T6 or 6061-T6**, drilled and tapped M5, in place of the slotted rear bar.
2. **The rear joint face 15 mm further back** (X -155, was -140), so the main body grips 87 mm of bar, not 72. The outside shape stays.
3. **A deeper root on the bottom hook**, 22 mm lower on its underside. The tip and the side against the armpit stay.

![b1 and rb1](out/rb1/compare.png)

## SF at each weak point

Load: 250 N (25 kg) at the bottom hook's tip, or 221 N straight back for sliding. The gate is 2.0.

| Option | Bar | Socket | Hook, PAHT-CF | Hook, PETG | Sliding | Weight | To buy |
|---|---|---|---|---|---|---|---|
| **b1 now**, temper unknown | **0.55** T4, 0.92 T5, 1.43 T6 | 1.58 | 2.15 | 1.10 | 1.81, friction | – | – |
| Certified slotted bar, 6063-T6 | 1.43 | 1.58 | 2.15 | 1.10 | 1.81 | 0 | bar |
| Slotted bar, 6061-T6 or 6082-T6 | 2.03 to 2.10 | 1.58 | 2.15 | 1.10 | 1.81 | 0 | bar, if anyone sells it |
| Solid bar only | 4.1 | 1.60 | 2.15 | 1.10 | 8.0, screws stop it | +78 g | bar, drill, tap |
| Longer socket only | 0.57 to 1.50 | 2.24 | 2.15 | 1.10 | 1.81 | +about 15 g | – |
| **rb1: all three changes** | **4.32** | **2.46** | **4.14** | **2.31** | **8.0, screws stop it** | **+88 g** | **bar, drill, tap** |

Two meshes of the same part can differ by about 10 %. Taking that off rb1's lowest values leaves 2.21 at the socket and 2.08 at the PETG hook. Every case, both hands, and the
socket's sensitivity to its assumptions: [results.md](out/rb1/results.md).

**What limits rb1 now:** the socket's mouth and the front end of the bolt notch (X 4), both at about 2.5. If the wall behind the bar is as stiff
as #107's assumed range allows, the mouth drops to 2.14, or 2.05 on a finer mesh (b1: 1.26). That still passes, but without room for scatter.

### Hand calculations beside them

| | Hand | Finite elements or beam model |
|---|---|---|
| Bar, rb1: 250 N x 295 mm / 1333 mm³ = 55 MPa, against 240 | 4.3 | 4.32 |
| Socket floor in shear at the mouth, b1: 109 N/mm over a 7.0 mm floor, 11.6 MPa against 22 | 1.9 | 1.58 |
| The same for rb1: 67 N/mm over a 9.5 mm floor, 5.3 MPa | 4.1 | 2.46 |
| Hook in bending, b1 PETG, X -415: 17.4 MPa against 18 | 1.03 | 1.10 |
| Hook in bending, rb1 PETG, X -425: 6.1 MPa | 2.9 | 2.31, at the toe corner, which a bending formula can't see |

The hand socket formula leaves out the inside corner, so it reads high, more so for rb1. Use it to rank options, not as a second proof of 2.46.

### Dropped after hand calculation

`python3 trials/rear_bar/options.py` prints the bar options.

| Idea | Why not |
|---|---|
| Steel rod in the bar's 4.2 mm bore | It sits on the neutral axis: 1.43 becomes 1.44 |
| Steel strips glued into the slots | 3.9 at best, all of it resting on a glue joint nobody can inspect. Leaves no slots for T-nuts |
| Two slotted bars side by side | 40 mm of bar in a 50 mm body leaves 5 mm walls |
| Bigger bar, or two stacked | The wrist is only 36 to 39 mm high there |
| Solid steel bar | Strong enough (4.0) but 0.35 kg heavier than aluminium |
| 3/4 inch solid bar | Strong enough (3.6) but 0.5 mm loose on each side: needs its own socket size |
| Shorter lever only | The hook's reach is a fit value. 15 mm at the joint takes 5 % off the moment |
| Steel sleeve in the socket | Takes 2.5 mm off walls that are already 7 mm, and adds about 100 g |
| Filled inside corners in the socket | Solved (`rb1_filled`): 2.49 against 2.46. No gain, and the bar would need bevelled edges |
| Metal insert in the hook | Not needed: the deeper root is enough |
| Tighter screws | 1.1 N·m is needed for SF 2, and the plastic under the head allows 1.15 |

## What to buy

- **The bar:** "solid square bar, 20 x 20 mm, aluminium 6082-T6 (EN AW-6082 T6) or 6061-T6 / 6061-T6511, with a material certificate
  (EN 10204 type 3.1 or a mill test report)". One piece of at least 170 mm, cut to 168.
  - It must say **T6, T651 or T6511**. Don't take a bar listed only as "aluminium" or "6063", or with no temper.
  - It must measure **19.8 to 20.0 mm** across. Extruded bar may be a little over 20 (from memory, not looked up), so measure it. Check it in the `mouth_gauge` print.
  - Not 3/4 inch (19.05 mm).
  - One listing found: RS PRO square bar, 6082-T6, 20 x 20 mm, 1 m (RS stock number 136-8736). The page itself couldn't be
    opened from here, so its price, stock and certificate aren't confirmed.
- **Tools:** 4.2 mm drill, M5 x 0.8 tap, tapping fluid. The screws stay the same, and 7 T-nuts are no longer needed.

**The front bar has the same unknown temper.** It stays slotted in this design. At T4 its SF is 1.09 for a sideways knock at the nose,
1.70 for the support hand and 1.82 for the prone sling. A "20 x 20 V-slot, slot 6, EN AW-6063-T6, with certificate", 330 mm long, gives 2.84 or more.

## Making the bar

![bar](out/rb1/pieces/bar.png)

1. Cut to 168 mm and check it slides into `mouth_gauge` by hand.
2. Put it in the printed main body and rear stock, joint faces closed. Mark each hole through its printed screw hole, then take the bar out.
3. Check the marks against the drawing. Drill 4.2 mm, then tap M5.
4. Tighten to 1.0 N·m, no more than 1.15.

The holes sit in the print with about 0.25 mm of play all round. Under a hard pull the part can creep that far, then the screws stop it.

## Test pieces: print and break these first

Both are in `out/rb1/pieces/`, already in print position. Print them in the plastic and with the settings of the part they stand for.

- **`mouth_gauge`** (15 mm slice of the socket's mouth, about 25 g): does the real bar go in by hand, and does the socket's roof print flat enough?
- **`layer_bar`** (print three): an arm with its layers across it, like the hook. It breaks at a few kilos and measures the strength
  between layers, which every hook result depends on.

Breaking `layer_bar`:

1. Wear eye protection. Keep hands, feet, people and pets away from under and beside the load.
2. Screw the base to the edge of a solid bench so the arm sticks straight out, its thin (8 mm) side upright.
3. Hang an empty bucket from the hole on a short cord, its bottom no more than 5 cm above a bare floor.
4. Add water a quarter litre at a time. Step back and wait 10 seconds after each.
5. Stop when it breaks, cracks or stays bent, or at 6 kg for PETG and 10 kg for PAHT-CF even if it holds.
6. Weigh the bucket. **Strength between layers in MPa = 5.4 x kilograms.**

| Plastic | Assumed in these numbers | Should hold at least |
|---|---|---|
| PETG | 18 MPa | 3.3 kg |
| PAHT-CF | 35 MPa | 6.5 kg |

Use the lowest of the three. If it breaks earlier, scale the hook's SF down in the same ratio and don't print the full part yet. A bending
test reads somewhat higher than a pull test, so a pass isn't proof for the socket.

## The current rear bar: replace it

A home test isn't worth doing. Even if the bar turned out to be T6 its SF would be 1.43, so no result would let it stay. A bending
test would also have to bend the bar for good, which uses it up. A hardness tester could hint at the temper, but not certify it.

## If nothing changes: what b1 could be rated for

Largest load at the bottom hook's tip with SF 2.0:

| Limit | Load |
|---|---|
| **Bar at T4, the weakest plausible temper** | **68 N, about 7 kg** |
| Bar if T5 / T6 | 115 N (12 kg) / 179 N (18 kg) |
| Socket | 197 N (20 kg) |
| Hook in PETG / PAHT-CF | 138 N (14 kg) / 269 N (27 kg) |

## Print time, supports, balance

- **Plastic:** main body +15 g, rear stock -9 g in PAHT-CF. The rear stock is 300 mm tall, was 315. Print time not sliced, so not known.
- **Supports:** the main body's underside behind the grip is 15 mm longer and needs support as now. The fork arm's overhang at the hook,
  printed without support today, grows from 11.4 to 13.7 cm² and may droop more.
- **Balance:** the rifle gets about 88 g heavier (4467 to 4555 g ready to shoot, PAHT-CF) and balances 7.5 mm further back (X 140 to 132.5).

## Needs Darren's OK before it could become the stock

- The rear joint moves from X -140 to -155. An invariant locks it at -140 (2026-12-08).
- Threads in the bar itself, not T-nuts (the decision of 2026-12-09 was "nothing through the extrusion").
- The hook looks heavier underneath, and the sling-cable tie-off hole moves 22 mm back and 14 mm down with it.
- The slightly larger or moved overhangs and thin rims in [gates.md](out/rb1/gates.md).

## Not verified

- **Yield strengths.** 6063 T4 / T5 / T6: 65 / 110 / 170 MPa. 6061-T6: 241. 6082-T6: 250. They were read in web search results that quote
  the Aluminum Association's table 11.1, a 2008 copy of EN 755-2 and suppliers' tables. The pages are blocked from here, so a reviewer should
  open them. The bar's own certificate settles it.
- **The slotted bar's section modulus** (653 mm³). Search results give 683 to 742 mm³ for similar profiles, so 653 is on the safe side.
  The solid bar's 1333 mm³ is plain geometry.
- **Loads, plastic strengths, friction, torque and wall stiffness** are #107's assumptions, unchanged.
- **The left/right check fails on one edge round** near the top hook (11 mm³, cosmetic): the CAD kernel left it square on one hand. Fix it if rb1 is adopted.
- **Drops still fail**, as in #107. A 1 m drop on the hook's tip goes from SF 0.14 to 0.48. This design isn't aimed at drops.
- **Nothing has been printed, sliced or load-tested.** Creep, cold, wet nylon and fatigue aren't covered.
- **The 25 kg proof load (#117) stays on hold.**

## Files

| File | What |
|---|---|
| `candidate.py` | builds a test design with the live code, a few parameter rows replaced in memory |
| `check.py` | the live strength check, with the rear bar's own section and alloy |
| `options.py`, `weight.py` | hand calculations; weight and balance |
| `gates.py` | invariants, overhangs, slivers and clashes on the test design |
| `pieces.py`, `pictures.py`, `results.py` | test pieces and drawing; pictures; result tables |
| `out/rb1/print/` | print files of the two parts that change |

Sources, read as search results: [Aluminum Association table 11.1](https://www.aluminum.org/sites/default/files/2022-12/Table_11.1.pdf) and its
[2017 errata page](https://www.aluminum.org/sites/default/files/2021-10/ASD20XXErrataPage11-3_October112019.pdf),
[EN 755-2:2008 copy](https://metcenter.ru/f/en-755-2-2008_1.pdf), [Alumeco, extruded round bars](https://www.alumeco.com/aluminium/data/mechanical-properties/round-bars-extruded/),
[Systeal V-slot](https://www.systeal.com/en/profiles-20-series/1221-v-slot-aluminium-profile-20x20-6mm-slot.html), [80/20 20-2020](https://8020.net/20-2020.html),
[RS PRO bar](https://uk.rs-online.com/web/p/metal-bars-metal-rods/1368736).
