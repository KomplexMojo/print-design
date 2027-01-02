# joint-fit-test

## Purpose
Find the right gap for three stock joints before the stock itself is changed: the standing block dovetail, the hand stop
key and the aluminium pillar holes. The fit gauge only tests a short round pin in an upright hole, which doesn't say how
a dovetail or a flat key fits, or how a bought tube fits a printed hole.

## Reference photos
None. Proposal diagram in the project files: `design/joint-fit-test/joint-fit-test-proposal.png` (Darren card 2027-01-01).

## Requirements
| Requirement | Value | Source |
|---|---|---|
| Dovetail | 12 at the neck, 20 at the wide end, 4 high, 45° flanks, 25 long | stock `lu_dv_*` |
| Dovetail gaps | 0.05, 0.10, 0.15 (stock now 0.15) | fit gauge result + card |
| Hand stop key | 30 x 12 x 4, corner rounds 2.5 (pocket 2.0) | stock `hs_key_*` |
| Key gaps per side | 0.05, 0.10, 0.15 (stock now 0.15) | fit gauge result + card |
| Pillar holes, modelled | 10.10, 10.15, 10.20 (stock now 10.20), 16 deep | fit gauge calipers, see below |

Fit gauge in black PETG (Darren 2027-01-01): the pin goes into .05 with a slight push and wobbles slightly in .10. The
holes measured 9.89 (modelled 10.10) and 10.04 (modelled 10.20), so round holes print about 0.16 to 0.21 small.

## Mating parts and fits
Gaps are modelled exactly as labelled, without `printloop.fits`, because finding them is the point. The dovetail labels
are the stock's `lu_dv_fit` value. The groove is drawn the way the stock draws it, so square to the 45° flanks the gap is
only 0.7 of the label (0.035, 0.07, 0.106) when the handle rests on the plate.

## Loads and environment
Hand fitting only.

## Material and print setup
Black PETG, the same spool and profile as the fit gauge, because the result only holds for that filament. No supports:
the key pockets' 12 mm roofs are short bridges, as in the forestock. Each piece prints the same way up as its stock part.

## Acceptance criteria
- [ ] Dovetail: smallest gap where the tail slides in from the end by hand, without force or rattle
- [ ] Key: smallest gap where the key pushes fully home by hand
- [ ] Pillar: largest hole where a cut piece of the 10 mm tube still needs a firm push (note the tube's measured diameter)

## Check notes
The wall thickness warnings on `grooves` and `tail` are the dovetail's sharp 45° edges. The stock's dovetail has the same
edges, so they stay. The pocket wall is 12 thick (10 in the diagram) so it stands steadily while printing.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | First version | Darren card 2027-01-01, "Build as shown" |
