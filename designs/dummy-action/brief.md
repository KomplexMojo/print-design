# dummy-action

## Purpose
A printed stand-in for Darren's Anschütz 1827 F action plus a barrel stub. It drops into an empty stock (his factory
stock or any printed biathlon stock) so the stock can be test-fitted without stripping the working rifle. It copies
every place where the stock touches the action. The exterior that doesn't touch the stock is simplified.

## Reference photos
None new. All values come from the biathlon-stock action template (`designs/biathlon-stock/b123d/stock_params.py`,
`ACTIONS["anschutz_1827f"]`, as measured on PR 87) and from Darren's 2026-12-15 caliper readings.

## Requirements
Frame: the stock's design frame. X runs forward along the bore with 0 at the trigger blade, Y runs up from the bore,
and Z points to the shooter's right. The bolt and the safety are on the left (`bolt_dir` -1).

| Requirement | Value | Source |
|---|---|---|
| Receiver Ø, X -105 to 133 | 30.0 | estimate (scan bed Ø30.0; stock bed 30.19 by calipers) |
| Front collar | Ø24.2 × 10.1 | calipers 2026-11-27 |
| Barrel shoulder, then barrel | Ø22.66, then Ø18.2 (10 + 7 mm taper are estimates) | calipers 2026-12-15 |
| Barrel stub end | X 225 (330 mm part) | Darren card 2026-12-15: short stub, one piece |
| Bedding bolt holes | X 35.4 and 120.71, M6 | gauge frame + calipers 2026-12-14 |
| Recoil key slot (the steel key stays in the stock) | 5 × 20 at X 42.9, key stands 3.3 proud | Darren 2026-12-14/15 |
| Locating pin | Ø4 at X 131, 5 long | template |
| Trigger housing | fills the pocket (X -51 to 20, 26.2 wide, 1.2 toward the bolt side, ledge 44.49 below the bore), nose X -63, 16 wide | scan + calipers |
| Housing below the ledge | through the slot (X -46 to 14, 23 wide, round front), 6 deep | estimate |
| Trigger blade | X 0, 3 × 8, 20 long | estimate |
| Bolt handle lug | fills the notch X -71 to 2 above Y -17.6, out to Z -20 | scan |
| Safety lug | notch X -4 to 26, 4.5 deep, 21.09 below the bore | template |

## Mating parts and fits
- The bed, the key slot, the pin, the trigger housing and the lugs go against the stock. The receiver and barrel are
  real size, so the stock keeps its own clearances. The housing and lugs sit inside their pockets with the
  `loose` fit. The pin uses the `slide` fit, and so does the key slot round the steel key.
- Bedding bolts: Darren's real M6 × 24 DIN 7984 bolts go into ISO 4032 M6 hex nuts. Each nut drops into a hex well from
  the receiver's top (the `snug` fit) and bears on a floor at Y -13, so the bolt takes about 5 mm of thread, as it
  does in the real action.

## Loads and environment
Indoor test fitting only. Hand-tight bedding bolts.

## Material and print setup
PLA with the default profile. The part prints upside down: the receiver's top is a flat land on the plate, and the
round tops have 45° roofs. A 3 mm fin carries the 18.2 barrel stub up to the land. This keeps the bed curve, the
key slot, the pin, the trigger housing and the blade facing up, with no supports. The only overhangs are the
ceilings of the two nut wells, which are hidden 11 mm bridges. The part lies along the plate's X axis (330 mm, with
5 mm margins).

## Acceptance criteria
- [ ] Drops into Darren's empty factory stock with the key in the slot and the pin in its hole, no forcing
- [ ] Both bedding bolts pull it down onto the bed. Each nut holds and the bolt doesn't bottom out
- [ ] The trigger housing clears the pocket and ledge, and the blade sits in the guard opening
- [ ] The barrel stub floats in the channel (no contact)

## Open questions
- Receiver diameter (30.0 is an estimate).
- Shape of the trigger housing below the ledge, and the blade's position.
- The bolt handle's real shape, and the open-bolt travel (not modelled).
- Magazine release lever (left out, so a magazine won't latch).
- Receiver top: the rail and the rear sight (39.5 above the bore) aren't modelled.

## Revision history
| Rev | Change | Why |
|---|---|---|
| 1 | First version | Test-fit stocks without stripping the rifle |
