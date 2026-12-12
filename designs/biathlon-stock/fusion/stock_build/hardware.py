"""Bought parts (bolts, nuts, washers, disc springs, bedding pillars), modelled so the joints read in the model and the
no-snag and invariant checks can test them. Not printed. Every one is a catalogue size listed in PARTS.md."""

import adsk.core
import adsk.fusion

from . import params as P

NAME = "hardware"
OWNS = ("hw",)
DEPENDS = ()


def settings(b):
    return {"butt_type": P.BUTT_TYPE}


def build(b):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    xz_sketch, up, zcut, hexagon = b.xz_sketch, b.up, b.zcut, b.hexagon
    fd = "-forend_depth"
    hw = b.occs["hw"]
    skin_pl = b.skin_plane("_hw") if P.BUTT_TYPE == 2 else None

    def hw_y(label, y0, length, x, z, d, d_in=None):
        sk, fx, down = xz_sketch(f"hw_{label}", y0)
        b.circle(sk, fx(x), sk._fz(z), d)
        if d_in:
            b.circle(sk, fx(x), sk._fz(z), d_in)
        b.done(sk)
        prs = [pr for pr in b.profiles(sk) if pr.profileLoops.count == (2 if d_in else 1)]
        b.extrude(hw, prs[:1], NEW, dist=up(down, length), name=f"hw_{label}")

    if not P.OPTION_C:      # option C has no joint bolts: the beams and their screws are in option_c.py
        # rear joint (r53): up through the grip; washer on the recess seat, disc spring, head below, nut above the tail
        hw_y("rear_joint_pillar", "rjg_seat_y", "rjg_pillar_len", "rjg_x", "0 mm", "act_pillar_d", "act_pillar_id")
        hw_y("rear_washer", "rjg_seat_y - washer_t", "washer_t", "rjg_x", "0 mm", "washer_d", "6.4 mm")
        hw_y("rear_disc", "rjg_head_y", "disc_h", "rjg_x", "0 mm", "disc_d", "6.2 mm")
        hw_y("rear_head", "rjg_head_y - bolt_head_h", "bolt_head_h", "rjg_x", "0 mm", "bolt_head_d")
        hw_y("rear_shank", "rjg_head_y", "rjg_bolt_len", "rjg_x", "0 mm", "bolt_d")
        sk, fx, down = xz_sketch("hw_rear_nut", "rjg_nut_y0")
        b.hex_y(sk, fx, "rjg_x", "nut_af")
        b.done(sk)
        b.extrude(hw, sk.profiles.item(0), NEW, dist=up(down, "nut_m"), name="hw_rear_nut")
        # front joint (r53): DIN 7984 M6 x 30 up from the underside; washer and disc spring on the tail, nut above it
        hw_y("front_washer", "fjv_tail_y - washer_t", "washer_t", "fjv_x", "0 mm", "washer_d", "6.4 mm")
        hw_y("front_disc", "fjv_head_y", "disc_h", "fjv_x", "0 mm", "disc_d", "6.2 mm")
        hw_y("front_head", "fjv_head_y - act_head_h", "act_head_h", "fjv_x", "0 mm", "act_head_d")
        hw_y("front_shank", "fjv_head_y", "fjv_bolt_len", "fjv_x", "0 mm", "bolt_d")
        sk, fx, down = xz_sketch("hw_front_nut", "fjv_nut_y0")
        b.hex_y(sk, fx, "fjv_x", "nut_af")
        b.done(sk)
        b.extrude(hw, sk.profiles.item(0), NEW, dist=up(down, "nut_m"), name="hw_front_nut")
    # bungee clamp (r62): two DIN 7984 M5 x 20 through the bar into ISO 4032 M5 nuts on the harness face
    if P.BUTT_TYPE == 2:      # the skeleton has no clamp (r62)
        bxbar = "bungee_x - bcp_conv - bcp_bar_w / 2 - 1 mm"
        for part, d0, d1, dia in (("head", "bcp_cbore - cap_head_h", "bcp_cbore", "cap_head_d"),
                                  ("shank", "bcp_cbore", "bcp_cbore + bcp_bolt_len", "5 mm")):
            sk = b.sketch(f"hw_bungee_{part}", skin_pl)
            for sg in ("+", "-"):
                b.circle(sk, bxbar, f"bungee_y {sg} bcp_bolt_dy", dia)
            b.done(sk)
            zcut(hw, sk, d0, d1, f"hw_bungee_{part}", op=NEW)
        sk = b.sketch("hw_bungee_nuts", skin_pl)
        for sg in ("+", "-"):
            hexagon(sk, bxbar, f"bungee_y {sg} bcp_bolt_dy", "m5_nut_af")
        b.done(sk)
        zcut(hw, sk, "bcp_nut_z", "bcp_nut_z + m5_nut_m", "hw_bungee_nuts", op=NEW)
    # bedding pillars (aluminium tube) under both action bolts, and the two DIN 7984 M6 x 25 bedding bolts
    for nm, x in (("front", "act_screw_front_x"), ("rear", "act_screw_rear_x")):
        hw_y(f"{nm}_pillar", f"{fd} + act_cbore", "act_pillar_len", x, "0 mm", "act_pillar_d", "act_pillar_id")
    for nm, x in (("front", "act_screw_front_x"), ("rear", "act_screw_rear_x")):
        hw_y(f"{nm}_bed_head", f"{fd} + act_cbore - act_head_h", "act_head_h", x, "0 mm", "act_head_d")
        hw_y(f"{nm}_bed_shank", f"{fd} + act_cbore", "act_bolt_len - 0.5 mm", x, "0 mm", "act_screw_d")

