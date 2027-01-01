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
| Screws, T-nuts, slot lips, threads in the rear bar, head seats | Shear area, cantilever and bearing formulas | `joint_checks.py` |
| Slip along the beams | Screw clamp x friction. At the solid rear bar the screws then stand in the way: bearing on the print, bending of the screw, one screw taking it all | `joint_checks.py` `slip` |
| Standing block dovetail | Bending and tension at the neck, shear of the lips, plus two finite element cases | both |
| Drops | Elastic energy: weight x height = energy stored at the strength limit | `joint_checks.py` `drop_height` |

**Safety factor of a printed part.** 1 / utilisation. Utilisation is the worst of von Mises / in-plane strength, tension
across the layers / layer strength and shear on the layer plane / layer shear strength, averaged over a 2 mm sphere.
Elements within 3 mm of a held surface are left out, because stress there depends on the mesh.

**Infill.** Walls count as solid plastic. Behind them, infill of density d counts as d² of the stiffness and d^1.5 of the
strength. Walls and infill are the values in `PRINT_GUIDE.md` and `print-settings.md`, which agree.

**Strength zones** (`strength_zones.yaml`, #125). A 100 % zone counts as solid only if the exported print file holds it: the
check reads each zone's place and settings back from `out/<build>/print/<part>.3mf`, so run `print_export.py` first. The
wrist's 60 % zone counts at the main body's own 50 %, the safe side. No slicer has read these zones yet, so whether they
print solid still has to be seen in a sliced preview.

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
| Front bar yield | 170 MPa | 6063-T6 by the seller's spec sheet (Darren 2027-01-01). 170 is the EN 755-2 minimum from web search results, the page not opened. No certificate. As T5 (110 MPa) the side knock would give 1.88 |
| Rear bar yield (r69, solid) | 240 MPa | **Unconfirmed.** 6061-T6 (241) and 6082-T6 bar (250) minimums from web search results; the pages were not opened. The bar's own certificate settles it |
| Front bar section modulus | 670 mm³ | The spec sheet's 0.67 cm⁴. The drawing's shape gives 681 and 162 mm², against 160 on the sheet |
| Front bar's pressing width | 8.6 mm | 20 mm less the slot's mouth (7.35, scaled from the drawing) and two R2 corners. Was 10.8 for the V-slot |
| PAHT-CF, PETG, PLA strengths | `materials:` | Already in the repo, "data sheet, dry, rounded down". Not re-checked against the sheets |
| Layer shear strength `T_z` | 22 MPa PAHT-CF | In the repo without a source; data sheets do not give it |
| Infill law | d², d^1.5 | General cellular-solid scaling. Not measured for these prints |
| Tightening torque | 1.0 N·m | **The design states none.** Assumed |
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
| Bottom hook in bending, proof load in PETG | M c / I on the hook's real cross-section at X -415: 17.3 MPa, SF 1.04 | FE gives 1.10, averaged over 2 mm |
| Pressure on the real sockets | Force and bending moment of the outside load | 0.5 N, 0.3 N·m |
| Stored energy | Hand values along, across and in shear on the layers; the soft-core bar | 0.1 % |
| Right-handed stock's main body, all 7 cases | The left-handed one, a mirror image meshed apart | About 5 %: 1.57 against 1.56 at the socket, 1.88 against 1.95 |
| Rear stock mesh, 78k against 217k elements | Same case, older stress averaging on the finer mesh | SF 10.15 against 10.57 |

**The rows above and the table below are r68's.** r69 was solved twice for each hand, meshed afresh each time: the socket
case gave 2.41 to 2.51 and the hook in the PETG proof load 2.26 to 2.42. Take the lower ends. The same case on the test design r69 follows (rb1, #129; same socket) gave 2.55 with the softest assumed wall, 2.14
with the stiffest, 2.05 with the stiffest and a 0.9 mm mesh, and 2.33 to 2.46 across mesh sizes. The rear bar by hand: 250 N x 295 mm /
1333 mm³ = 55 MPa in the rear bar, SF 4.3.

The weakest socket case (`rear_socket_hook_down`) against its assumptions, before the strength zones counted (#107; with them
it is 1.51 to 1.58, depending on the mesh). A zone round the whole mouth, X -141 to -100 at 100 %, gave 1.63: the walls and
corners set the limit, not the infill (the lowest SF in the infill is 5.8):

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
