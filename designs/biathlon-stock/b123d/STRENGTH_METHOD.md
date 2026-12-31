# Strength check: method, assumptions and limits

For the qualified person who reviews the numbers in `out/<build>/fea/report.md` (issue #107, epic #102).

**These are estimates, not a rating. The stock is not for live ammunition** until the fit, load and cold tests and a
gunsmith's review are done. No print has been load-tested yet, so nothing here has been checked against a real part.

Units: N, mm, MPa (N/mm²), N·m where written. Frame: X forward along the bore, Y up, Z to the shooter's right.
All inputs are in `fea_cases.yaml`; the gate is a safety factor (SF) of 2.0 (`settings.sf_min`).

## What is calculated

| Piece | Method | File |
|---|---|---|
| Each printed part under each load | Linear finite elements: CalculiX, 10-node tetrahedra | `fea_check.py` |
| Aluminium beams, socket pressure | Bending beam on one-way springs with the fit's play | `joint_checks.py` `solve_beam` |
| Socket and channel walls | Finite elements, loaded with the pressure from that beam model | `fea_check.py` `beam_loads` |
| Screws, T-nuts, slot lips, head seats | Shear area, cantilever and bearing formulas | `joint_checks.py` |
| Slip along the beams | Screw clamp x friction | `joint_checks.py` `slip` |
| Standing block dovetail | Bending and tension at the neck, shear of the lips, plus two finite element cases | both |
| Drops | Elastic energy: weight x height = energy stored at the strength limit | `joint_checks.py` `drop_height` |

**Safety factor of a printed part.** 1 / utilisation. Utilisation is the worst of von Mises / in-plane strength, tension
across the layers / layer strength and shear on the layer plane / layer shear strength, averaged over a 2 mm sphere.
Elements within 3 mm of a held surface are left out, because stress there depends on the mesh.

**Infill.** Walls count as solid plastic. Behind them, infill of density d counts as d² of the stiffness and d^1.5 of the
strength. Walls and infill are the lower of the values in `PRINT_GUIDE.md` and `print-settings.md`.

**Solver check.** Each solution must store the same energy in its elements as the loads put in, within 0.1 %. Otherwise it
is solved again, then once more with the iterative solver, and the run stops if that fails too. This is there because
CalculiX 2.21's direct solver sometimes returns a wrong solution without an error: twice in about 50 solves for this
issue (`rear_channel_hook`: SF 0.09, then 2.18 when solved again; `front_socket_side`: energy off by 37 %), and 8 times
in 163 as reported from issue #124 (off by 3 % to 16000 %), where one more was off by 0.46 %. Good solves come within 0.01 %. The cause isn't known. Reports made before the check existed were not protected against it.

**Geometry version.** Results carry the design revision, a hash of the parameter values and a hash of each part's STEP.
`python3 fea_check.py out/b1 --check-version` fails when they no longer match the build.

## Inputs a reviewer should confirm

| Input | Value | Where it comes from |
|---|---|---|
| Every load | see `why` in `fea_cases.yaml` | Estimates. 250 N hook and 221 N harness are the project's own figures (JNT-9). None is measured |
| Bar yield | 65 MPa (6063-T4) | Minimum for extruded profiles up to 25 mm, [Hydro data sheet EN AW-6063](https://hydro.com/globalassets/08-about-hydro/hydro-worldwide/austria/nenzing/alloy-data-sheets/hydro-en-aw-6063.pdf), to EN 755-2:2016. [Hydro North America's sheet](https://www.hydro.com/globalassets/01-products--services/extruded-profiles/americas/ena-resources/alloy-data-sheets/hydro_2026_data_sheet_6063-rev-062026.pdf) gives 70 MPa. **Read as a search tool's extract; the PDFs were not opened, so check the row** |
| Bar temper | T4 assumed | **Not known.** The drawings name 6063 only, and T4 can't be ruled out. The gate stays on T4 until a bar's temper is confirmed. T5 (110 MPa, [Aluminum Association Table 11.1](https://www.aluminum.org/sites/default/files/2022-12/Table_11.1.pdf), same caveat) and T6 (170 MPa, from memory) are shown beside it |
| Bar section modulus | 653 mm³ | **Unconfirmed.** Lowest of three makers' figures seen in a search summary. The CAD bar gives 875, without the cavity behind the slot lips; with it about 704 |
| PAHT-CF, PETG, PLA strengths | `materials:` | Already in the repo, "data sheet, dry, rounded down". Not re-checked against the sheets |
| Layer shear strength `T_z` | 22 MPa PAHT-CF | In the repo without a source; data sheets do not give it |
| Infill law | d², d^1.5 | General cellular-solid scaling. Not measured for these prints |
| Tightening torque | 1.0 N·m | **The design states none.** Assumed. The limit is the weaker of the print under the head and the slot lips at first yield; the lip model spreads the nut's pull evenly, which is cautious |
| Clamp kept after the plastic settles | 50 % | Assumed |
| Friction, print and nut on aluminium | 0.2 | Assumed; no figure found for this pair |
| T-nut strength | 400 MPa | Assumed mild steel, grade not known |
| Wall stiffness behind the beam | 0.2 to 1.5 x the part's lower stiffness, 0.5 nominal | Assumed range. The tables take the worst for the beam and pressure; the finite element socket cases use 0.5 |
| Drop heights | 1 m on the butt, 0.5 m otherwise | 1 m is the brief's test; 0.5 m is assumed |

## How the methods were checked

Tests: `test_joint_checks.py`, `test_fea_check.py`.

| Method | Compared with | Agreement |
|---|---|---|
| Beam in a socket, stiff beam | Statics: mouth pressure V/L (4 + 6a/L) | 3 % |
| Beam in a long socket | Hetényi, beam on an elastic foundation | 4 % |
| Clamped beam with a free length | Cantilever formulas | 6 % |
| Play | Geometry: 2 x play / length | 3 % |
| Reactions | Force and moment balance | 0.5 % |
| Thread shear areas, lips, clamp, slip, dovetail, drops | Worked by hand in each test | 1 % |
| Solid bar in bending | Cantilever deflection | 3 % |
| Floating bar, loads that balance | M y / I | 4 % |
| Solid wall round a soft core | Share by stiffness | Wall 3 %. Core reads 5 to 10 % high, the safe side |
| Bottom hook in bending, proof load in PETG | M c / I on the hook's real cross-section at X -415: 17.3 MPa, SF 1.04 | FE gives 1.09, averaged over 2 mm |
| Pressure on the real sockets | Force and bending moment of the outside load | 0.5 N, 0.3 N·m |
| Stored energy | Hand values along, across and in shear on the layers; the soft-core bar | 0.1 % |
| Right-handed stock's main body, all 7 cases | The left-handed one, a mirror image meshed apart | About 5 %: 1.57 against 1.56 at the socket, 1.88 against 1.95 |
| Rear stock mesh, 78k against 217k elements | Same case, older stress averaging on the finer mesh | SF 10.15 against 10.57 |

The weakest socket case (`rear_socket_hook_down`) against its assumptions:

| Change | SF |
|---|---|
| As reported (1.5 mm mesh at the mouth) | 1.56 |
| Same mesh size at the mouth, finer mesh elsewhere (the base for the rows below) | 1.55 |
| Mesh 2.5 mm / 0.9 mm | 1.63 / 1.50 |
| Wall stiffness 0.2 / 1.5 | 1.84 / 1.26 |

## What it can't tell

- **Bonding between layers.** One under-extruded or wet layer can be far weaker than any number here.
- **Cold, wet nylon, creep, fatigue, UV.** All strengths are dry and at room temperature.
- **Impact.** The drop figures are elastic energy on a rigid floor. They ignore how fast the load comes on, and brittle fracture.
- **Twist of a beam about its own axis.** The moment is in `results.json` (`twist_Nm`), not checked.
- **Several loads at once.** Each case stands alone.
- **Real contact.** The screws and the joint faces are left out of the beam model. Leaving them out is the safe side: they
  can add only about the slip force times half the joint's height.
- **Recoil and the action.** `recoil` is a rough 54 N on the bed. Bedding, bolts, barrel and firing loads are not covered.
- **Bungee clamp, bolt caps, harness test pieces, spare-mag tabs.** No load case.
- **Anything after yield.** The model is linear: past SF 1 it says only that something bends or breaks.
