"""Lower unit: trigger guard, standing block (fixed mount plus the STANDING_BLOCK_TYPE variant) and the rigid grip as
one component. It plugs up into a pocket in the main body (cut by the assembly stage from this part's final shape)
and is joined to the main body for printing (FUSE_BLOCK). No fasteners. The trigger slot, the rear bedding bolt's
access hole and the rear joint bolt's hole, pillar bore and head recess run through it."""

import math

import adsk.core
import adsk.fusion

from . import params as P
from .outline import gb, gf, lf

NAME = "lower_unit"
OWNS = ("block",)
DEPENDS = ()


def settings(b):
    return {"standing_block_type": P.STANDING_BLOCK_TYPE}


def build(b):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    body, last, xz_sketch, up, drill = b.body, b.last, b.xz_sketch, b.up, b.drill
    fd = "-forend_depth"
    blk = b.occs["block"]
    # ---- trigger guard and standing block: ONE rigid component (Darren 2026-11-24), all rigid from r48 (#30).
    # The guard's bottom rail is the top of the block; the trigger opening is compact with rounded corners and a
    # large radius where the rail flows into the grip front. Joined to the main body before printing (FUSE_BLOCK).
    gbm, fh0, y1, rf = "-guard_bottom", "finger_hole_y0", "finger_hole_y1", "rel_front_x"
    bh, btop = "-block_height", gbm
    top_e = f"{y1} + 6 mm"                      # the leg's top is buried in the body
    rr, rc = "guard_rear_r", "guard_corner_r"
    sk = b.sketch("trigger_guard")
    rb = "guard_blend_r"
    # DECIDED (Darren 2026-11-25, do not revert): the front leg does not meet the block in an L. A rigid concave
    # sweep runs from the leg's front face down into the block top, tangent to both, and ends at blk_heel_x.
    k = b.ev("blk_front_rake") / b.ev("block_height - forend_depth")      # leg face lean (dx per dy)
    half_a = (math.pi / 2 - math.atan(k)) / 2                                      # half the corner angle
    dt = f"(blk_heel_x - ({lf(gbm)}))"                                             # tangent length from the corner
    sweep_r = f"{dt} * {math.tan(half_a):.6f}"
    y_t = f"{gbm} + {dt} * {1 / math.hypot(1, k):.6f}"                            # tangent point on the leg face
    b.poly(sk, [(f"{rf} - {rc}", top_e), ("guard_front_x", top_e),
                   (lf(y_t), y_t), ("blk_heel_x", gbm),                                        # 2 -> 3: concave sweep into the block top
                   ("blk_rear_x + 6 mm", gbm), ("blk_rear_x + 6 mm", f"{gbm} - {rb}"),
                   ("blk_rear_x", f"{gbm} - {rb}"), (f"blk_rear_x - {rb}", gbm),               # 6 -> 7: rail rolls into the block's rear face
                   (f"{gf(gbm)} - 6 mm", gbm), (f"{gf(f'{fh0} + {rr}')} - 6 mm", f"{fh0} + {rr}"),
                   (gf(f"{fh0} + {rr}"), f"{fh0} + {rr}"), (f"{gf(fh0)} + {rr}", fh0),          # 10 -> 11: rail into grip
                   (f"{rf} - {rc}", fh0), (rf, f"{fh0} + {rc}"),                               # 12 -> 13: opening, front lower corner
                   (rf, f"{y1} - {rc}"), (f"{rf} - {rc}", y1)],                                # 14 -> 15: opening, front upper corner
              arcs={2: sweep_r, 6: rb, 10: rr, 12: rc, 14: rc})
    b.done(sk)
    b.extrude(blk, sk.profiles.item(0), NEW, sym="guard_width", name="trigger_guard")
    x_heel, x_rear, y_top = b.ev("blk_heel_x"), b.ev("blk_rear_x"), b.ev(gbm)
    x_open = b.ev(rf)

    def in_heel(e):         # edges buried in the block, and the leg-front/sweep edges (rounded after the join)
        a_, b_ = e.startVertex.geometry, e.endVertex.geometry
        if abs(a_.z - b_.z) > 1e-4:
            return False
        if min(a_.x, b_.x) > x_open + 0.05:
            return True
        return (min(a_.x, b_.x) > x_rear - 0.01 and max(a_.x, b_.x) < x_heel + 0.01
                and max(a_.y, b_.y) < y_top + 0.01)

    b.round_faces(blk, "guard_width / 2", "guard_round", "guard_round", skip_y=(top_e,), skip=in_heel)

    def block_solid(occ, name, width, corner_r, edge_r, skip=None):
        # Fixed mount (top blk_mount_t, block_width wide, flat sides) plus the selected variant below it. Built as
        # one shape so mount and variant are flush; the variant only changes what lies below the mount plane.
        lo = bh
        flare = b.ev("blk_bottom_w - block_width") > 1e-3
        arcs = {3: "blk_scoop_r"}                                                 # finger scoop at the rear
        if b.ev("blk_saddle_sag") > 1e-3:
            arcs[2] = "blk_saddle_r"                                              # concave palm saddle
        sk = b.sketch(name)
        b.poly(sk, [("blk_rear_x", btop), ("blk_front_x", btop), ("blk_front_x - blk_front_rake", lo),
                       ("blk_rear_x + blk_rake", lo)], arcs=arcs)
        b.done(sk)
        b.extrude(occ, sk.profiles.item(0), NEW, sym="blk_bottom_w" if flare else width, name=name)
        bd = last("block")
        b.corners(occ, [("blk_front_x - blk_front_rake", lo, corner_r), ("blk_rear_x + blk_rake", lo, corner_r),
                           ("blk_front_x", btop, "block_top_r")], name, body=bd)
        if not flare:
            b.round_faces(occ, f"({width}) / 2", edge_r, f"{name}_round", body=bd, skip=skip)
            return bd
        # flare: above the mount plane the sides stay at block_width; below it they lean out to blk_bottom_w
        ym, yb, yt = "-blk_mount_y", "-block_height - 6 mm", f"{btop} + 6 mm"
        w2, b2 = f"({width}) / 2", "blk_bottom_w / 2"
        z_ext = f"{w2} + ({b2} - {w2}) * (block_height + 6 mm - blk_mount_y) / (block_height - blk_mount_y)"
        sk = b.yz_sketch(f"{name}_flare", "blk_rear_x - 15 mm")              # sketch x = -Z
        for sg in ("1", "-1"):
            b.poly(sk, [(f"{sg} * ({w2})", yt), (f"{sg} * ({w2})", ym), (f"{sg} * ({z_ext})", yb),
                           (f"{sg} * ({b2} + 10 mm)", yb), (f"{sg} * ({b2} + 10 mm)", yt)])
        b.done(sk)
        b.extrude(occ, b.profiles(sk), CUT, dist="block_length + 30 mm", name=f"{name}_flare", bodies=[bd])
        ym_v, w2_v = b.ev(ym), b.ev(w2)
        kinks = [e for e in bd.edges
                 if all(abs(v.y - ym_v) < 1e-3 and abs(abs(v.z) - w2_v) < 1e-3 for v in (e.startVertex.geometry,
                                                                                         e.endVertex.geometry))
                 and b.sharp(e)]
        b.fillet(occ.component, [(kinks, "blk_flare_r")], f"{name}_flare_round")
        b.round_faces(occ, w2, edge_r, f"{name}_round", body=bd, skip=skip, half_max=b2, chain=True)
        return bd

    # plate that plugs into the stock underside (the stock gets the matching pocket at the end)
    sk = b.sketch("lower_plug")
    b.rect(sk, "plug_x0", "guard_front_x", y1, f"{y1} + plug_h")
    b.done(sk)
    b.extrude(blk, sk.profiles.item(0), JOIN, sym="plug_w", name="lower_plug")

    def top_edge(e):        # the block's top lies under the guard and sweep: square, so the join leaves no groove
        a_, b_ = e.startVertex.geometry, e.endVertex.geometry
        return abs(a_.y - y_top) < 1e-3 and abs(b_.y - y_top) < 1e-3

    def cut_box(occ, name, x0, x1, y0, y1_, bodies=None):
        sk = b.sketch(name)
        b.rect(sk, x0, x1, y0, y1_)
        b.done(sk)
        return b.extrude(occ, sk.profiles.item(0), CUT, sym="2 * body_width", name=name, bodies=bodies)

    def heel_edge(e):       # under the guard and sweep the top stays square, so the join leaves no groove
        a_, b_ = e.startVertex.geometry, e.endVertex.geometry
        return (abs(a_.y - y_top) < 1e-3 and abs(b_.y - y_top) < 1e-3) or min(a_.x, b_.x) > x_heel - 0.01

    # standing block (#30): rigid throughout, the outside shape the TPU sock had. Built as the heel under the guard
    # (square top) and the front part ahead of the sweep (rounded all round), cut from the same rounded shape so
    # they are flush, then joined.
    heel = block_solid(blk, "block_heel", "block_width", "block_corner_r", "block_round", skip=heel_edge)
    cut_box(blk, "block_heel_front", "blk_heel_x", "blk_front_x + 10 mm", f"{bh} - 5 mm", f"{btop} + 5 mm", [heel])
    front = block_solid(blk, "block_front", "block_width", "block_corner_r", "block_round")
    cut_box(blk, "block_front_rear", "blk_rear_x - 10 mm", "blk_heel_x", f"{bh} - 5 mm", f"{btop} + 5 mm", [front])
    extra = [(blk, blk.component.bRepBodies.item(i)) for i in range(1, blk.component.bRepBodies.count)]
    b.combine((blk, body("block")), extra, JOIN, "lower_unit_join", keep=False)
    # round the leg front and the sweep as one tangent chain on the joined part
    half_w, y_lid = b.ev("guard_width / 2"), b.ev(top_e)
    chain = []
    for e in body("block").edges:
        a_, b_ = e.startVertex.geometry, e.endVertex.geometry
        if not (abs(abs(a_.z) - half_w) < 1e-3 and abs(a_.z - b_.z) < 1e-4 and b.sharp(e)):
            continue
        xs, ys = (a_.x, b_.x), (a_.y, b_.y)
        if (min(xs) > x_open + 0.05 and max(xs) < x_heel + 0.01 and min(ys) > y_top - 0.01
                and not all(abs(y - y_lid) < 1e-3 for y in ys) and not all(abs(x - x_heel) < 1e-3 for x in xs)):
            chain.append(e)
    b.fillet(blk.component, [(chain, "guard_round")], "guard_sweep_round")

    # the trigger slot runs on down from the trigger pocket (main body, cradle) through the guard
    b.through("trigger_slot", "trigger_slot_x0", "trigger_slot_x1", "finger_hole_y1 - 1 mm", "-act_trig_depth + 1 mm",
              "trigger_slot_width", (blk,), corners=True)
    # the block runs under the rear mounting bolt: a hole through the sweep and block for the bolt and key
    drill("rear_bolt_access", fd, "act_screw_rear_x", "act_head_d + 2 mm", "block_height", (blk,))

    # ---- grip (#30): rigid, the outside shape the TPU sleeve had, sized to the hand (girth PI x M, length J,
    # palm swell G / 20). Part of the lower unit; texture comes from a fuzzy-skin modifier in the slicer.
    gtop, gbot = "grip_top_y", "grip_top_y - grip_length"
    gt3 = f"{gtop} + 3 mm"
    sk = b.sketch("grip")
    b.poly(sk, [(gf(gt3), gt3), (gb(gt3), gt3), (gb(gbot), gbot), (gf(gbot), gbot)], arcs={1: "grip_back_r"})
    b.done(sk)
    b.extrude(blk, sk.profiles.item(0), NEW, start="grip_z0", dist="face_side * grip_width", name="grip")
    g_b = last("block")
    long_edges = {}
    for f in g_b.faces:
        g = f.geometry
        if g.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType and abs(g.normal.z) > 0.99:
            for e in f.edges:
                if abs(e.startVertex.geometry.y - e.endVertex.geometry.y) > 0.1:
                    long_edges[e.tempId] = e
    b.fillet(blk.component, [(list(long_edges.values()), "grip_round")], "grip_girth")
    y_gb = b.ev(gbot)
    g_b = last("block")
    bottom = [e for e in g_b.edges if abs(e.startVertex.geometry.y - y_gb) < 1e-3 and abs(e.endVertex.geometry.y - y_gb) < 1e-3]
    k_ = len(b.problems)
    if b.fillet(blk.component, [(bottom, "4 mm")], "grip_bottom_round") is None:
        del b.problems[k_:]
        b.notes.append("grip_bottom_round: left square")
    # the rail narrows toward the grip, so it runs into the grip's rounded front without shoulders. The wedges
    # are trimmed to the grip's shape first, so they only take rail that stands outside the grip.
    sk, fx, down = xz_sketch("rail_taper", f"{fh0} + guard_rear_r")
    xa, xe = f"({gf(fh0)} + guard_rear_r + rail_taper_len)", f"({gf(gbm)} - 6 mm)"
    for sgn in ("", "-"):
        b.poly(sk, [(fx(xa), f"{sgn}(guard_width / 2 + 1 mm)"), (fx(xe), f"{sgn}(guard_width / 2 + 1 mm)"),
                       (fx(xe), f"{sgn}(rail_taper_w)")])
    b.done(sk)
    depth = "guard_rear_r + guard_bar + 1 mm"
    b.extrude(blk, b.profiles(sk), NEW, dist=depth if down > 0 else f"-({depth})", name="rail_taper")
    bc = blk.component.bRepBodies
    for i in range(2, bc.count):
        b.combine((blk, bc.item(i)), [(blk, bc.item(1))], CUT, "rail_taper_trim")
    wedges = [(blk, bc.item(i)) for i in range(2, bc.count)]
    b.combine((blk, bc.item(0)), wedges, CUT, "rail_taper_cut", keep=False)
    b.combine((blk, bc.item(0)), [(blk, bc.item(1))], JOIN, "grip_join", keep=False)

    if P.OPTION_C:
        return      # option C: no grip bolt (the rear stock is screwed to the rear beam)
    # ---- rear joint bolt (r53): straight up from the grip base through the tail into a nut above it
    gbase = "grip_top_y - grip_length"
    drill("rjg_hole", "rjg_tip_y + 1 mm", "rjg_x", "hole_d_bolt", f"rjg_tip_y + 2 mm - ({gbase})", (blk,))
    drill("rjg_pillar_bore", "rjg_pillar_top", "rjg_x", "act_pillar_bore_d", "rjg_pillar_len + 0.5 mm", (blk,))
    sk, fx, down = xz_sketch("rjg_recess", gbase + " - 1 mm")
    b.circle(sk, fx("rjg_x"), sk._fz("0 mm"), "rj_cbore_d")
    b.done(sk)
    b.extrude(blk, sk.profiles.item(0), CUT, dist=up(down, f"rjg_seat_y - ({gbase}) + 1 mm"), name="rjg_recess")
