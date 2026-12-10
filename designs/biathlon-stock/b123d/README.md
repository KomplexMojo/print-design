# build123d sample: Option C main body ("heart")

A build123d port of the Option C main body, built side by side with the Fusion model to test whether the stock
can move off Fusion without losing the measured action fit. **Nothing in `fusion/` or `params.py` is changed**;
the Fusion build stays the live model.

## What it builds

The printed heart exactly as the Fusion assembly fuses it: main body (wrist, grip, belly) minus the cradle pocket,
plus the 1827F action cradle and the lower unit (trigger guard, standing block, grip), plus the Option C beam
sockets with V-slot ribs, side screws into T-nuts, the T-nut screw from below and the cap grooves.

Parameters are **not copied**: `stock_params_eval.py` loads `fusion/stock_params.py` (registry, action presets,
printer fits) and `fusion/stock_build/params.py` (DEMO_PARAMS) and evaluates the same expressions Fusion does, so
both models change together. Fit inputs come from an export's `params.json` or a fit JSON.

## Run

```
pip install build123d trimesh manifold3d matplotlib
python3 build.py --as-built --out out/oc8           # ~1 min: STEP, STL, build_report.json
python3 fidelity.py --ours out/oc8/main_body.step --report out/oc8/fidelity.md
python3 render.py out/oc8                           # views/01..08
python3 -m pytest test_b123d.py                     # params parity + measured features of the STEP
```

`--as-built` reproduces the oc8 document (it pins `grip_sc_x0` to 35, the queued 6cb70ee change is not built in
oc8). Without it the build uses params.py as it stands today.

## Fidelity vs Fusion oc8 (full table: out/oc8/fidelity.md)

Deviation = largest distance from a Fusion export vertex to the build123d surface.

| Measured feature | Fusion | build123d | Max dev (mm) |
|---|---|---|---|
| Receiver bed (Ø 30.19) and inlet walls | r 15.095 | r 15.095 | 0.002 |
| Action bolt bores Ø10.2, c-c 85.1 | 10.199 / 10.198, 85.100 | 10.200, 85.100 | 0.001 |
| Counterbore head seats Ø11 | 11.000 | 11.000 | 0.0004 |
| Mag well 60.5 x 15.5 | walls exact | walls exact | 0.000 (0.028 at cusp rounds) |
| Trigger pocket 71 x 26.2, ledge -44.495 | exact | exact | 0.002 |
| Trigger slot 58 x 20 | exact | exact | 0.000 (0.066 at reduced corner rounds) |
| Bolt-handle notch floor -17.6 | exact | exact | 0.0004 |
| Cross-key seat, locating pin Ø4 | exact | exact | 0.0005 |
| Beam sockets 20.2 sq, side and T-nut screws | exact | exact | 0.0004 |

Median deviation over all 5818 Fusion vertices: 0.0003 mm; 86.5 % within 0.02 mm. Every larger difference is a
cosmetic round (below). **Invariants: 100 of 100 pass** with this STL swapped into the oc8 export
(out/oc8/invariants.md).

## Simplified rounds (cosmetic only)

OCCT could not make some Fusion fillets; they were reduced or left square (listed in build_report.json):

- Guard-to-block sweep round r4: left square (up to 1.2 mm off, X 0..45 under the guard).
- Guard outer round r4: 13 edges at r2.
- Grip scallop end rounds r3 (X 35 and 148, both sides): left square (0.8 mm).
- Bolt-handle notch front corner r3 (cradle, Z -21): left square (1.4 mm).
- Safety-lever notch corner r2: one edge at r1 (0.6 mm).
- Trigger slot corners in the block r5: two edges at r1.25.

Volume 890.53 cm³ vs 889.70 cm³ from Fusion's STL (the STL's chord error plus the square corners above).

## Porting the rest (estimate)

| Part | Fusion code | Estimate | Main risk |
|---|---|---|---|
| Forestock + hand stop (Option C, beam channel, mag pad, harness boss) | ~370 lines | 1 session | blended mag pad rounds |
| Rear stock (butt windows, hook taper, cheek, beam channel) | ~320 lines | 1 session | window/strut rounds and joint grade round in OCCT |
| Bungee clamp, bolt caps, hardware, marking text deboss | ~190 lines | half a session | font match for the serial |
| Assembly, export folder, report, invariants wiring | | half a session | none |

About three sessions in total. OCCT fillets are the real cost: each failed round needs a workaround or a decision
to simplify it, as above. The measured action interface itself ported with no compromise.
