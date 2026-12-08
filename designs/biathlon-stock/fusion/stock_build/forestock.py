"""Forestock: the forend ahead of the front joint. Extruded from the skeleton's front region, nose and belly corners,
faceted belly and side rounds, barrel channel, the front dovetail tail, the spare-mag pad with its four slots, tabs
and nubs, the harness boss with its T-slot on the other side, and the front joint bolt hole through the tail. The hand
stop is its own part (hand_stop.py), nested under the forend by the assembly stage."""

import math

import adsk.core
import adsk.fusion

from . import outline as O
from . import params as P
from . import skeleton

NAME = "forestock"
OWNS = ("fore",)
DEPENDS = ("skeleton",)


def build(b):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    fore = b.occs["fore"]
    body, xz_sketch, up = b.body, b.xz_sketch, b.up
    PT = O.outline_points()
    b.extrude(fore, skeleton.regions(b)[2], NEW, sym="body_width", name="fore_blank")
    # ---- flowing profile: each outline corner gets its own radius (convex ones >= the edge round)
    b.corners(fore, [(*PT[9], "tip_round"), (*PT[10], "tip_round + body_round"),
                     (*PT[12], "belly_sweep_r"), (*PT[13], "belly_sweep_r")], "fore")
    # ---- faceted belly under the forend, then the side rounds
    b.belly(fore, "fore")
    b.round_faces(fore, "body_width / 2", "body_round", "fore_round", facets=True, skip_x=("front_split",))

    sk = b.yz_sketch("barrel_channel", "action_front")   # half-round, like the receiver bed
    b.poly(sk, [("-barrel_r", "5 mm"), ("-barrel_r", "0 mm"), ("barrel_r", "0 mm"), ("barrel_r", "5 mm")],
           arcs={1: "barrel_r"})
    b.done(sk)
    b.extrude(fore, sk.profiles.item(0), CUT, dist="forend_tip + tip_round - action_front", name="barrel_channel")

    # front joint (#24): the forestock's tail into the main body's socket (main_body.py); the bolt goes up from the
    # underside (r53, hole cut at the end)
    fy, fh, fw, fl = "front_tongue_y", "front_tongue_height", "front_tongue_width", "front_tongue_length"
    if P.OPTION_B:      # option B (Darren 2026-12-08): flipped, the main body's key slides into a socket here
        b.socket(fore, "front", "front_split - 1 mm", f"{fl} + 1 mm + dt_tip_gap", False, fy, fh, fw)
        b.seal(fore, "front", "front_split", 1, fy, fh, fw)
    else:
        b.dovetail("front", (fore,), f"front_split - {fl}", f"{fl} + 1 mm", True, fy, fh, fw)

    # ---- forestock: spare-mag slots on the away side (#18, #19). Each slot is straight, 36 x 9.5 with 4 mm corners,
    # its axis leaning mag_slot_tilt toward the butt going in, so the mag's base plate (7-8 degrees off square to
    # the body) sits flush. A tab cut free on three sides in the slot's lower long wall carries a hemispherical nub
    # that clicks into the mag's indent.
    s, ct_, st_ = "mag_side", "cos(mag_slot_tilt)", "sin(mag_slot_tilt)"

    def slot_pt(xc, w, t):
        """Model (x, z) of a point w along the slot (toward the muzzle) and t deep along its axis from the mouth centre."""
        return (f"{xc} + ({w}) * {ct_} - ({t}) * {st_}",
                f"{s} * mag_mouth_z - {s} * (({w}) * {st_} + ({t}) * {ct_})")

    def slot_quad(name, y_expr, xc, w0, w1_, t0, t1):
        sk, fx, down = xz_sketch(name, y_expr)
        pts = [slot_pt(xc, w0, t0), slot_pt(xc, w1_, t0), slot_pt(xc, w1_, t1), slot_pt(xc, w0, t1)]
        b.poly(sk, [(fx(x_), sk._fz(z_)) for x_, z_ in pts])
        b.done(sk)
        return sk, down

    yb_s = "mag_holder_top - mag_slot_h"
    # raised pad (Darren 2026-12-07, r59): one rounded pad, mag_pad_h proud, round the whole row; the slot mouths
    # are on its face, so the slots reach mag_pad_h less deep into the forestock and the mags sit the same.
    px0, px1 = "mag_holder_start - mag_pad_end", \
        "mag_holder_start + mag_holder_count * mag_slot_len + (mag_holder_count - 1) * mag_holder_wall + mag_pad_end"
    py0, py1 = f"{yb_s} - mag_pad_margin", "mag_holder_top + mag_pad_margin"
    sk = b.sketch("mag_pad")
    b.rect(sk, px0, px1, py0, py1)
    b.done(sk)
    f_pad = b.extrude(fore, sk.profiles.item(0), JOIN, start="mag_side * (body_width / 2 - 1 mm)",
                         dist="mag_side * (mag_pad_h + 1 mm)", name="mag_pad", bodies=[body("fore")])
    b.fillet_z_edges(fore, f_pad, "mag_pad_r", "mag_pad_corners")
    side_sign = b.ev("mag_side * 1 mm")
    bx0, bx1, by0, by1 = b.ev(px0) - 0.1, b.ev(px1) + 0.1, b.ev(py0) - 0.1, b.ev(py1) + 0.1

    def off_pad(e):
        m = b.mid(e)
        return not (m.z * side_sign > 0 and bx0 < m.x < bx1 and by0 < m.y < by1)

    b.round_faces(fore, "mag_mouth_z", "mag_pad_round", "mag_pad_round", skip=off_pad)
    b.round_faces(fore, "body_width / 2", "mag_pad_fillet", "mag_pad_blend", skip=off_pad)
    tilt = b.evu("mag_slot_tilt", "deg")          # radians
    ax = (-math.sin(tilt), -b.ev("mag_side * 1 mm") * 10 * math.cos(tilt))
    for i in range(round(b.pv("mag_holder_count"))):
        xc = f"(mag_holder_start + mag_slot_len / 2 + {i} * (mag_slot_len + mag_holder_wall))"
        sk, down = slot_quad(f"mag_slot_{i}", yb_s, xc, "-mag_slot_len / 2", "mag_slot_len / 2", "-6 mm", "mag_slot_depth")
        f_sl = b.extrude(fore, sk.profiles.item(0), CUT, dist=up(down, "mag_slot_h"), name=f"mag_slot_{i}")
        long_e = {}
        for fc in f_sl.faces:
            for e in fc.edges:
                g = e.geometry
                if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or not b.sharp(e):
                    continue
                a_, b_ = g.startPoint, g.endPoint
                dx_, dz_ = b_.x - a_.x, b_.z - a_.z
                n_ = math.hypot(dx_, dz_)
                if abs(a_.y - b_.y) < 1e-4 and n_ > 1 and abs(dx_ * ax[1] - dz_ * ax[0]) / n_ < 0.01:
                    long_e[e.tempId] = e
        b.fillet(fore.component, [(list(long_e.values()), "mag_slot_r")], f"mag_slot_{i}_corners")
        # retention tab (#19): relief under it and slits round three sides, then the tab itself, joined at its root
        sk, down = slot_quad(f"mag_tab_relief_{i}", yb_s, xc, "-(mtab_w / 2 + mtab_slit)", "mtab_w / 2 + mtab_slit",
                             "mtab_d0 - mtab_slit", "mtab_d0 + mtab_len")
        b.extrude(fore, sk.profiles.item(0), CUT, dist=up(down, "-(mtab_t + mtab_gap)"), name=f"mag_tab_relief_{i}")
        sk, down = slot_quad(f"mag_tab_{i}", yb_s, xc, "-mtab_w / 2", "mtab_w / 2", "mtab_d0", "mtab_d0 + mtab_len + 1 mm")
        b.extrude(fore, sk.profiles.item(0), JOIN, dist=up(down, "-mtab_t"), name=f"mag_tab_{i}", bodies=[body("fore")])
        # nub (#10): a sphere of mnub_d, its centre just under the wall so it stands mnub_proud
        nx, nz = slot_pt(xc, "0 mm", "mnub_depth")
        ny = f"{yb_s} - (mnub_d / 2 - mnub_proud)"
        pl = b.offset_plane(f"mag_nub_plane_{i}", nz)
        sk = b.sketch(f"mag_nub_{i}", pl)
        b.poly(sk, [(nx, f"{ny} - mnub_d / 2"), (nx, f"{ny} + mnub_d / 2")], arcs={0: "mnub_d / 2"})
        b.done(sk)
        axis_line = sk.sketchCurves.sketchLines.item(sk.sketchCurves.sketchLines.count - 1)
        rv = fore.component.features.revolveFeatures
        rin = rv.createInput(sk.profiles.item(0), axis_line, JOIN)
        rin.setAngleExtent(False, b.vi("360 deg"))
        rin.creationOccurrence = fore
        rin.participantBodies = [body("fore").createForAssemblyContext(fore)]
        try:
            rv.add(rin).name = f"mag_nub_{i}"
        except Exception as e:
            b.problems.append(f"mag_nub_{i}: {str(e).splitlines()[0][:120]}")
    # lead-in: the mouth of every slot is rounded, so a magazine finds its way in and seats easily
    mx0 = b.ev("mag_holder_start - 6 mm")
    mx1 = b.ev("mag_holder_start + mag_holder_count * (mag_slot_len + mag_holder_wall) + 6 mm")
    my0, my1 = b.ev("mag_holder_top - mag_slot_h") - 0.005, b.ev("mag_holder_top") + 0.005
    def not_slot_mouth(e):
        m = b.mid(e)
        return not (m.z * side_sign > 0 and mx0 < m.x < mx1 and my0 < m.y < my1)

    b.round_faces(fore, "mag_mouth_z", "mag_lead_r", "mag_slot_lead_in", skip=not_slot_mouth)

    face = b.offset_plane("flute_side_plane", "-mag_side * body_width / 2")     # the side opposite the slots
    # harness module (Darren 2026-11-24, sizes #13): a raised boss on the forestock's side, one piece with it, with
    # the T-slot in it. Mouth toward the butt, stop toward the muzzle: carried muzzle up, the rifle's weight pulls
    # the harness block against the stop, so a loose nut cannot let the rifle slide off. The harness's fixed piece
    # drops into the mouth, slides forward under the two 5 mm lips until its neck meets the rounded end of the
    # slot at harness_front_position, and the nylock nut pulls the movable block down on the lips.
    hx, hy = "harness_front_position", "mini_y"
    x_stop = f"{hx} + mini_block_len / 2 + 0.5 mm"          # front end of the track
    x_lips = f"{hx} - mini_block_len / 2 - 1 mm"            # lips end here; the mouth is behind
    x_end = f"{hx} - mini_block_len / 2 - mini_entry_len"   # rear end of the mouth
    half = "(mini_track_w / 2 + mini_wall)"
    sk = b.sketch("harness_boss", face)
    b.rect(sk, f"{x_end} - mini_wall", f"{x_stop} + mini_wall", f"{hy} - {half}", f"{hy} + {half}")
    b.done(sk)
    boss = b.extrude(fore, sk.profiles.item(0), JOIN, dist="-mag_side * mini_boss_h", name="harness_boss")
    b.fillet_z_edges(fore, boss, "mini_boss_corner", "harness_boss_corners")
    z_top = abs(b.ev("body_width / 2 + mini_boss_h"))
    rim = [e for e in body("fore").edges
           if b.sharp(e) and abs(abs(e.startVertex.geometry.z) - z_top) < 1e-3 and abs(abs(e.endVertex.geometry.z) - z_top) < 1e-3]
    b.fillet(fore.component, [(rim, "mini_boss_round")], "harness_boss_round")
    top_pl = b.offset_plane("harness_boss_top", "-mag_side * (body_width / 2 + mini_boss_h)")
    sk = b.sketch("harness_track", top_pl)               # the track under the lips, and the mouth's floor
    b.rect(sk, x_end, x_stop, f"{hy} - mini_track_w / 2", f"{hy} + mini_track_w / 2")
    b.done(sk)
    b.extrude(fore, sk.profiles.item(0), CUT, start="mag_side * mini_lip_t", dist="mag_side * mini_track_h",
                 name="harness_track")
    sk = b.sketch("harness_neck_slot", top_pl)           # the opening between the lips; its front end is the stop
    b.rect(sk, x_end, f"{hx} + mini_neck_w / 2", f"{hy} - mini_neck_w / 2 - fit_slide", f"{hy} + mini_neck_w / 2 + fit_slide")
    b.done(sk)
    f2 = b.extrude(fore, sk.profiles.item(0), CUT, dist="mag_side * (mini_lip_t + 0.1 mm)", name="harness_neck_slot")
    b.fillet_z_edges(fore, f2, "mini_neck_w / 2 - 0.5 mm", "harness_neck_slot_end")
    sk = b.sketch("harness_mouth", top_pl)               # where the block drops in
    b.rect(sk, x_end, x_lips, f"{hy} - mini_track_w / 2", f"{hy} + mini_track_w / 2")
    b.done(sk)
    b.extrude(fore, sk.profiles.item(0), CUT, dist="mag_side * (mini_lip_t + 0.1 mm)", name="harness_mouth")

    # front joint bolt (r53): through the tail, up from the main body's underside
    b.drill("fjv_hole", "fjv_tip_y + 1 mm", "fjv_x", "hole_d_bolt", "fjv_tip_y + 1 mm - fjv_tail_y + 1 mm", (fore,))
    if P.OPTION_B:      # flipped: head recess in the forestock's underside, nut dropped in from the barrel channel
        b.drill("fjv_recess", "fjv_tail_y + 1.5 mm", "fjv_x", "rj_cbore_d", "fjv_tail_y + forend_depth + 2.5 mm", (fore,))
        with b.at(fore):
            sk, fx, down = b.xz_sketch("fjv_nut_pocket", "fjv_nut_y0")
            b.hex_y(sk, fx, "fjv_x", "nut_slot_af")
            b.done(sk)
        b.extrude(fore, sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation,
                  dist=b.up(down, "-barrel_r - fjv_nut_y0 + 2 mm"), name="fjv_nut_pocket")
