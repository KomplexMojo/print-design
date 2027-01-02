# biathlon-stock

**Not for live ammunition** until the fit, load and cold tests and a gunsmith's review are done. See
[DISCLAIMER.md](../../DISCLAIMER.md).

## Purpose
A parametric, 3D-printed biathlon rifle stock fitted to one athlete, around an Anschütz 1827F action. A fit record
(the athlete's measurements) drives the CAD parameters, so the same model re-fits another athlete. It must stay legal
under the IBU Material Catalogue and survive racing at -30 °C to +30 °C.

The current design is **r70**, build `b1`, made by build123d code in [b123d/](b123d/README.md). `part.py` in this
folder is the r1 rough model, kept as history: it is not built on and cannot be sliced.

## Layout (Option C: aluminium backbone)
The printed bodies slide over two 20 x 20 aluminium bars and are held by DIN 7984 M5 screws. The front one is a 330 mm
T-slot beam with slide-in T-nuts; the rear one is a solid 168 mm bar in 6082-T6 or 6061-T6 with tapped holes (r69). No dovetail joints between the bodies, no joint bolts, no epoxy.

| Part | Holds | Printed |
|---|---|---|
| `main_body` | action cradle, beam sockets, trigger and magazine wells, IBU marking panel | bottom down, 34 degrees on the plate |
| `forestock` | barrel channel, 4 spare-mag slots (name, club and serial on their pad), harness T-slot, hand stop seat | upright on its joint face |
| `rear_stock` | swept-fork butt and hooks, comb, spare rounds, bungee slot | upright on its joint face |
| `hand_stop` | sling slot; held by the sling bolt and a printed key | upright on its stop face |
| `grip_guard` | grip and trigger guard | upside down on its stock face |
| `standing_block` | standing shooting block, on a dovetail on the grip guard | on its front face |
| `bungee_clamp`, `bolt_caps` | cord clamp bar; screw caps and bedding-bore plug | flat |

Sizes, supports and settings: [b123d/PRINT_GUIDE.md](b123d/PRINT_GUIDE.md). Bought parts: [PARTS.md](PARTS.md).

## Fit (the reference athlete, left-handed, left bolt)
Length of pull 355, cheek-to-eye 47, hand stop 350, front harness 400, rear harness -250 (mm, X from the trigger
blade). The fit range the layout takes is in [b123d/README.md](b123d/README.md). All other parameters:
[b123d/PARAMETERS.md](b123d/PARAMETERS.md).

## Action interface (1827F, measured, locked)
Two 6 mm bedding bolts at X 35.4 and 120.71 through aluminium pillars (10 x 8 tube, 16 mm), a 16 mm M8 washer under
each head; the receiver bed (Ø30.19) ends at X 133; the steel cross key (5.0 mm) takes recoil 10 mm ahead of the rear
bolt; the barrel floats. A misfit is fixed in the CAD parameters: no sanding, shimming or bedding compound.

## IBU compliance (checked by `b123d/invariants.py`)
| Check | Limit | Rule |
|---|---|---|
| Depth below bore incl. magazine, trigger guard and standing block | ≤ 140 mm | MC 3.1.6.4 a |
| Cheek piece thickness | ≤ 40 mm (25 now) | 3.1.6.4 b |
| Folding stock | none; joints fixed and tool-only | 3.1.6.4 c |
| Trigger guard | closed and rigid | 3.1.6.4 g |
| Rifle weight excl. mags and ammo | ≥ 3.5 kg (estimate in `b123d/out/b1/weight.md`) | 3.1.6.4 i |
| Marking panel, both sides | flat, 40 mm high, X 150 to 200 | 3.1.6.4 l |
| Electronics / batteries | none | MC 1.3 b |

The pistol grip is exempt from the 140 mm depth. The full constraint list is
[b123d/DESIGN_CONSTRAINTS.md](b123d/DESIGN_CONSTRAINTS.md).

## Materials
- Prototype: PLA (indoor fit) or PETG HF (outdoor dry-fire), 0.4 mm hardened nozzle.
- Final: PAHT-CF, 0.6 mm hardened nozzle, dried at 80 °C and fed from the external spool, annealed. Caps in ASA.
  No TPU parts.

## Acceptance criteria
- [ ] Every part fits the H2S plate (the main body with 2 mm a side and no brim)
- [ ] The real 20 x 20 beam (measured 19.85) slides into every socket and channel by hand
- [ ] Action sits on the pillars without rocking and the stock cannot be pulled off it with the bolts tight
- [ ] Barrel free-float: a sheet of paper slides the full channel
- [ ] Parts assemble with tools only and show no play when flexed by hand
- [ ] Depth below bore measures ≤ 140 mm; cheek ≤ 40 mm; marking panel flat on both sides
- [ ] Assembled rifle weighs ≥ 3.5 kg without mags
- [ ] Rear stock proof load: 25 kg on each hook tip for 1 minute, no crack, set ≤ 1 mm
- [ ] Holds after a night at -30 °C and a 1 m drop on the butt
- [ ] Trigger reach and eye line confirmed by the athlete

## Open
- No full stock print is on record; fit prints and test pieces are in [log.yaml](log.yaml).
- Strength of the joints is not yet fully checked (#107).
- Federation question on a printed stock (IBU-12), before 1 May 2027.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | Brief, then a rough 3-part model from 178 cm left-hand estimates | proportions before measurements |
| r48 to r63 (Fusion) | Dovetail joints, hollow butt, marking and serial, swept fork, hand stop sling slot, bungee clamp | see b123d/DESIGN_HISTORY.md |
| r64 to r65 | Option C aluminium backbone, screws into T-nuts, caps | replaces the dovetail joints and joint bolts |
| r66 | S-curve wrist step and bolt notch; then, within r66, zero-support changes, grip guard and standing block printed apart | fit and supports |
| r67 | Build style D: recessed panels on the forestock | weight and look |
| r68 | Panels on the main body; main body prints bottom down | same layer look on both sides |
| r69 | Solid, tapped rear bar; rear joint 15 mm further back (X -155); deeper root on the bottom hook | strength: the slotted rear bar, its socket and the PETG hook were below SF 2.0 (#129, #132) |
| r70 | Front beam and the printed ribs follow Darren's T-slot drawing; 6063-T6 | the ribs were shaped for a V-slot and would not enter the real bar |
