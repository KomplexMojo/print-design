"""Bungee clamp bar (r62): the printed bar that clamps the two harness bungees on the swept-fork butt's back face, held
by two DIN 7984 M5 x 20 into captive nuts in the rear stock (rear_stock.py cuts its pocket, grooves and nut pockets).
Only the swept fork has it (BUTT_TYPE 2); the component is left empty otherwise."""

import adsk.fusion

from . import params as P

NAME = "bungee_clamp"
OWNS = ("ccover",)
DEPENDS = ()


def settings(b):
    return {"butt_type": P.BUTT_TYPE}


def build(b):
    if P.BUTT_TYPE != 2:
        return
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    zcut, stadium = b.zcut, b.stadium
    bx, by_ = "bungee_x_fork", "bungee_y_fork"
    xbar = f"{bx} - bcp_conv - bcp_bar_w / 2 - 1 mm"
    skin_pl = b.skin_plane("_clamp")
    cl = b.occs["ccover"]
    sk = b.sketch("bungee_clamp_bar", skin_pl)
    stadium(sk, xbar, by_, "bcp_bar_w", "bcp_bar_l")
    b.done(sk)
    zcut(cl, sk, "0 mm", "bcp_bar_t", "bungee_clamp_bar", op=NEW)
    cbody = [cl.component.bRepBodies.item(0)]
    sk = b.sketch("bungee_clamp_holes", skin_pl)
    for sg in ("+", "-"):
        b.circle(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "cap_screw_d")
    b.done(sk)
    zcut(cl, sk, "-1 mm", "bcp_bar_t + 1 mm", "bungee_clamp_holes", bodies=cbody)
    sk = b.sketch("bungee_clamp_cbores", skin_pl)
    for sg in ("+", "-"):
        b.circle(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "cap_head_d + 0.5 mm")
    b.done(sk)
    zcut(cl, sk, "-1 mm", "bcp_cbore", "bungee_clamp_cbores", bodies=cbody)
