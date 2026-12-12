"""Hand stop: its own component under the forend at the fitted position (handstop_position), joined to the forestock
for printing (FUSE_HANDSTOP, r55: no tenon, no screws, no inserts). r59: the old clamp plate is part of it; the sling
tab slides into a slot inside it (sling_type sets the slot), with a grommet channel, a captive M5 nut and one recessed
bolt up from the underside. The assembly stage nests it under the forestock (cuts away what lies inside the forend)."""

import adsk.core
import adsk.fusion

from . import outline as O
from . import params as P

NAME = "hand_stop"
OWNS = ("hstop",)
DEPENDS = ()


def build(b):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    xz_sketch, up, drill = b.xz_sketch, b.up, b.drill
    ffd = O.FFD
    hs = b.occs["hstop"]
    hp = "handstop_position"
    sk = b.sketch("hand_stop")
    hs_top, hs_bot = f"{ffd} + belly_h + 2 mm", "hs_bot_y"
    # front face (Darren 2026-12-08): a concave sweep from the toe up into the forend underside, tangent to it where the
    # underside turns up to the nose (tip_sweep_x), so the hand stop flows into the nose. The stop face (rear) is unchanged.
    toe, top = (f"{hp} + handstop_length", hs_bot), ("tip_sweep_x", ffd)
    way = b.away(top, toe, (b.ev("tip_sweep_x"), b.ev(f"{ffd} - hs_sweep_r")))
    b.poly(sk, [(hp, hs_top), ("tip_sweep_x", hs_top), top, toe, (hp, hs_bot)], arcs={2: ("hs_sweep_r", way)})
    b.done(sk)
    b.extrude(hs, sk.profiles.item(0), NEW, sym="hs_width", name="hand_stop")
    b.corners(hs, [(f"{hp} + handstop_length", hs_bot, "hs_toe_r")], "hand_stop_toe")
    b.round_rear_face(hs, hp, "hs_width / 2", "hs_rear_r", "hand_stop_rear")
    y_hull = b.ev(ffd)       # the edges up against the forend stay square; round the free edges below it
    b.round_faces(hs, "hs_width / 2", "hs_round", "hand_stop_round", skip_y=(hs_top, hs_bot),
                     skip=lambda e: max(e.startVertex.geometry.y, e.endVertex.geometry.y) > y_hull + 0.01)

    # sling slot (Darren 2026-12-07, r59): the end tab slides in from the rear into a slot inside the hand stop, as
    # wide as the tab, with a semicircular front end for its round tip. A centre channel, as wide and as tall as
    # the brass grommet, runs from the mouth to the bolt line so the raised grommet slides in. One DIN 7984 M5 bolt
    # goes up from a recess in the underside, through the eyelet, into a captive hex nut in a side slot.
    def pocket(name, y_expr, x_end, r, h):
        sk, fx, down = xz_sketch(name, y_expr)
        xr, xc = f"{hp} - 1 mm", f"{x_end} - {r}"
        ring = [(fx(xr), f"-{r}"), (fx(xc), f"-{r}"), (fx(xc), r), (fx(xr), r)]
        if fx("1") != "1":
            ring = [(x, z[1:] if z.startswith("-") else f"-{z}") for x, z in ring]   # keep the arc bulging forward
        b.poly(sk, ring, arcs={1: r})
        b.done(sk)
        b.extrude(hs, sk.profiles.item(0), CUT, dist=up(down, h), name=name)

    pocket("sling_slot", "sling_slot_y", "sling_tip_x", "sling_slot_r", "sling_slot_h")
    pocket("sling_grommet_channel", "sling_chan_y", "sling_hole_x + sling_chan_w / 2", "sling_chan_w / 2", "sling_chan_h")
    if P.OPTION_C:
        return      # option C: the sling bolt goes on up into a T-nut in the front beam; option_c.py drills it after
                    # the hand stop is fused to the forestock (no captive nut here)
    sk = b.sketch("sling_nut_slot")
    b.rect(sk, "sling_hole_x - m5_nut_af / 2 - fit_snug", "sling_hole_x + m5_nut_af / 2 + fit_snug",
              "sling_nut_y", "sling_nut_y + m5_nut_m + 2 * fit_snug")
    b.done(sk)
    b.extrude(hs, sk.profiles.item(0), CUT, start="face_side * (m5_nut_af / 2 + 1 mm)", dist="-face_side * body_width",
                 name="sling_nut_slot")
    drill("sling_bolt_hole", "sling_nut_y + m5_nut_m + 4 mm", "sling_hole_x", "cap_screw_d",
          "sling_nut_y + m5_nut_m + 4 mm - hs_bot_y + 1 mm", (hs,))
    drill("sling_bolt_counterbore", "hs_bot_y + sling_cbore", "sling_hole_x", "cap_head_d + 1 mm", "sling_cbore + 1 mm", (hs,))
