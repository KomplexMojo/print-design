# Dovetail joints: plan for the queued rebuild (2026-11-28)

Darren's decision: printed dovetail interlocks carry the load at both joints (rear stock to main body, forestock to main body). One hidden, recessed bolt per joint keeps each joint tight. These replace the rear cross bolts (r43) and the front M6 studs.

## Geometry (both joints)
- **Sliding dovetail along the bore (X).** The male tail is on the rear stock or forestock; the socket is in the main body. The flanks are 60°, and the tail is at least 45 mm long so bearing stress on the PAHT-CF stays low.
- **1:20 taper along the length.** The tail wedges tight as it is pulled home. In service the flanks carry bending, twist and shear, not the bolt.
- **Fit:** `fit_snug` on the flanks. The taper takes up the clearance, so there's no slop when the joint is home.
- **Seal:** a 2 mm EPDM O-ring cord in a groove round the joint face. It keeps water and snow out and takes up expansion between -30 and +30 °C.
- Joint lines stay out of the IBU marking surface, as now.

## Hidden bolt (one per joint)
- An axial ISO 4762 M6 bolt (length set at rebuild) runs into a captive ISO 4032 M6 nut dropped into a slot in the main body. There's no heat-set insert.
- Its head sits recessed inside the part with no exposed head (no-snag). A 5 mm hex key reaches it through an access hole that a printed plug or the TPU part covers.
- **Rear:** the head sits in the butt's front window wall, or under the butt plate (see card).
- **Front:** it uses the existing head pocket under the forestock, behind the hand stop. The pocket gets a printed cover.

## Creep (PAHT-CF under constant load)
- Bolt preload is kept low and steady. The taper does the locking, and the bolt only stops the tail backing out.
- A DIN 2093 disc spring (A 12.5 × 6.2 × 0.7) under each head keeps the preload as the plastic relaxes and as temperatures change.
- An ISO 7093 large washer (M6, 18 mm outside) under each head and nut spreads the bearing.
- No plastic thread is under load.

## Changing the rear stock length
Either print spacer plates that slide over the tail between the faces (with a longer bolt), or reprint the rear stock at the new length. See card.

## Parts to buy (PARTS.md at rebuild)
| Item | Standard | Qty |
|---|---|---|
| Socket head cap screw M6 (length at rebuild) | ISO 4762, A2 | 2 |
| Hex nut M6 | ISO 4032, A2 | 2 |
| Large washer M6 | ISO 7093, A2 | 2 |
| Disc spring 12.5 × 6.2 × 0.7 | DIN 2093 | 2 |
| EPDM O-ring cord 2 mm | – | about 0.5 m |

Removed: 4 × DIN 7984 M6 × 16, 2 × DIN 976 M6 rod, 6 of the 8 ISO 4032 M6 nuts, 2 × ISO 7089 M6 washers.
