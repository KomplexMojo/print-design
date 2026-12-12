"""Option C main body ("heart") in build123d: main body + action cradle + lower unit (guard, standing block, grip), fused
as printed, with the two beam sockets and the heart's T-nut screws cut. Parameters come from stock_params_eval.py; the
side outline and beam sections are expression strings in outline.py and sections.py. Stages:

    main_body()       the side-outline body cut to the main body region
    action_cradle()   the measured 1827F inlet
    lower_unit()      guard, standing block and grip
    build()           fused: (main - cradle pocket) + cradle + lower unit, then heart_option_c() cuts the beam
                      sockets and T-nut screws

Measured interfaces (inlet, bolt holes, mag well, trigger pocket, beam sockets) are plain prisms and cylinders cut from
exact parameter values, so they come out exact. Cosmetic rounds go through kernel.Rounder, which reports any round it
had to shrink or leave square.
"""

from __future__ import annotations

import math
from pathlib import Path

import build123d as bd

import kernel as K
from kernel import box, cyl_y, cyl_z, face_xy, face_yz_sketch, one, prism_sym, prism_x, prism_z

import outline as O  # side-outline expressions
import sections as OC  # beam channel / profile sections

HERE = Path(__file__).resolve().parent


# ------------------------------------------------------------------------------------------------ main body
def main_body(p, R, sweep=None, scallop=True):
    ev = p.ev
    pts = [(ev(x), ev(y)) for x, y in O.outline_points()]
    outline = face_xy(pts, {0: p.top_hook_radius, 20: p.hook_radius, 21: p.buttplate_curve_radius})
    region = outline & face_xy([(p.rear_split, -400), (p.front_split, -400), (p.front_split, 200), (p.rear_split, 200)])
    m = one(prism_sym(region.faces()[0] if hasattr(region, "faces") else region, p.body_width))

    # option C, swept fork: the heel's sweep into the butt underside is on the main body
    if p.butt_type == 2:
        yl = lambda x: p.wrist_heel_y + (x - p.wrist_heel_x) * (p.fork_core_y - p.wrist_heel_y) / (p.fork_core_x - p.wrist_heel_x)
        xr = p.rear_split - 2
        tri = face_xy([(p.wrist_heel_x, p.wrist_heel_y), (xr, yl(xr)), (xr, yl(xr) - 20)])
        m = K.cut(m, prism_sym(tri, p.body_width + 2))
    hx, hy = pts[17]
    m = R.fillet(m, [e for e in m.edges() if K.along(e, "z") and abs(K.mid(e).X - hx) < 0.03 and abs(K.mid(e).Y - hy) < 0.03],
                 p.wrist_heel_r, "main_wrist_corner")

    if sweep is not None:
        m = K.cut(m, sweep)

    # faceted belly: two-distance chamfer of the straight bottom edges at -forend_depth (belly_w on the bottom face)
    yb, zh = -p.forend_depth, p.body_width / 2
    for sg in (1, -1):
        cand = [e for e in m.edges() if K.along(e, "x") and e.length > 2
                and all(abs(v.Y - yb) < 1e-3 and abs(v.Z - sg * zh) < 1e-3 for v in (e.position_at(0), e.position_at(1)))]
        if not cand:
            R.square.append(f"main_belly side {sg}: bottom edge not found")
            continue
        e = max(cand, key=lambda e: e.length)
        bottom = [f for f in m.faces() if any(e.is_same(x) for x in f.edges()) and abs(f.normal_at(K.mid(e)).Y) > 0.9][0]
        try:
            m = one(m.chamfer(p.belly_w, p.belly_h, [e], bottom))
        except Exception as ex:
            R.square.append(f"main_belly side {sg}: {ex}")

    # side rounds: every sharp edge of the flat sides and the belly facets, except the seams in the joint faces
    def side_or_facet(f):
        try:
            n = f.normal_at()
        except Exception:
            return False
        if f.geom_type == bd.GeomType.PLANE:
            if abs(n.Z) > 0.99 and abs(abs(f.center().Z) - zh) < 0.01:
                return True
            return 0.2 < abs(n.Z) < 0.95
        return False
    picked = {}
    for f in m.faces():
        if not side_or_facet(f):
            continue
        for e in f.edges():
            xs = (e.position_at(0).X, e.position_at(1).X)
            if any(abs(xs[0] - s) < 0.06 and abs(xs[1] - s) < 0.06 for s in (p.rear_split, p.front_split)):
                continue
            if K.sharp(e, m):
                picked[K.key(e)] = e
    m = R.fillet(m, list(picked.values()), p.body_round, "main_round")

    # the action cradle fills a pocket of fixed section
    m = K.cut(m, box(p.action_rear, p.action_front, p.cradle_y, p.sight_line_above_bore + 60, -p.cradle_w / 2, p.cradle_w / 2))
    m = inlet_openings(p, R, m, "main")

    # bedding pillars (aluminium) and the washer + head counterbores from the underside; the counterbore's roof is
    # the printed shoulder the washer bears on, so the stock cannot pull off the action (Darren 2026-12-10)
    fd = -p.forend_depth
    for x in (p.act_screw_front_x, p.act_screw_rear_x):
        m = K.cut(m, cyl_y(x, 0, p.act_pillar_bore_d, 0, p.ibu_depth_max))
        m = K.cut(m, cyl_y(x, 0, p.act_cbore_d, fd + p.act_cbore, p.act_cbore + 2))

    # flared magazine entry: 45 degree chamfer round the well's bottom rim
    x0, x1 = p.mag_well_x0 - p.fit_slide - 0.01, p.mag_well_x1 + p.fit_slide + 0.01
    zw = p.mag_well_width / 2 + p.fit_slide + 0.01
    rim = [e for e in m.edges()
           if all(abs(v.Y - fd) < 1e-3 for v in (e.position_at(0), e.position_at(1), K.mid(e)))
           and x0 < e.bounding_box().min.X and e.bounding_box().max.X < x1
           and -zw < e.bounding_box().min.Z and e.bounding_box().max.Z < zw]
    try:
        m = one(m.chamfer(p.mag_flare, None, rim))
    except Exception as ex:
        R.square.append(f"mag_well_flare: {ex}")

    # #23 round the cusps where the front counterbore breaks into the well's flare (cosmetic)
    cx0, cx1 = p.act_screw_front_x - p.act_cbore_d / 2 - 0.05, p.mag_well_x1 + p.fit_slide + p.mag_flare + 0.05
    cz, cy0, cy1 = p.act_cbore_d / 2 + 0.05, fd - 0.05, fd + p.act_cbore - 0.03

    def cusps(s):
        out = []
        for e in s.edges():
            bb = e.bounding_box()
            if (bb.min.X > cx0 and bb.max.X < cx1 and abs(bb.min.Z) < cz and abs(bb.max.Z) < cz and bb.min.Y > cy0
                    and bb.max.Y < cy1 and e.geom_type != bd.GeomType.CIRCLE and K.sharp(e, s)):
                out.append(e)
        return out
    for r_ in (p.cusp_r, p.cusp_r / 2, p.cusp_r / 4):
        s = R._try(m, cusps(m), r_)
        if s is not None:
            if r_ != p.cusp_r:
                R.notes.append(f"front_cbore_cusps took r {r_:g}")
            m = s
            break
    else:
        R.square.append(f"front_cbore_cusps: left square ({len(cusps(m))} edges)")

    # barrel channel: half-round like the receiver bed, straight walls above the bore
    r = p.barrel_r
    bc = face_yz_sketch([(-r, 5), (-r, 0), (r, 0), (r, 5)], {1: r})
    m = K.cut(m, prism_x(bc, p.action_front, p.forend_tip + p.tip_round - p.action_front))

    if scallop:
        m = grip_scallop(p, R, m)
    return m


def inlet_openings(p, R, s, tag):
    """The 1827 F openings that run through the main body and the cradle (main_body.py / action_cradle.py)."""
    fd = -p.forend_depth

    def through(s, name, x0, x1, y0, y1, z0, z1, corner_r=None):
        cut = box(x0, x1, y0, y1, z0, z1)
        s = K.cut(s, cut)
        if corner_r:
            s = R.fillet(s, K.cut_corner_edges(s, cut), corner_r, f"{name}_corners_{tag}")
        return s

    w = p.mag_well_width + 2 * p.fit_slide
    s = through(s, "mag_well", p.mag_well_x0 - p.fit_slide, p.mag_well_x1 + p.fit_slide, fd - 1, 0, -w / 2, w / 2, p.pocket_r)
    off = p.bolt_dir * p.act_trig_off
    s = through(s, "trigger_pocket", p.act_trig_x0, p.act_trig_x1, -p.act_trig_depth, 0, off - p.act_trig_w / 2,
                off + p.act_trig_w / 2, p.pocket_r + (p.act_trig_w - p.trigger_slot_width) / 2)
    s = through(s, "trigger_nose", p.act_trig_nose_x0, p.act_trig_x0 + p.pocket_r, -(p.act_bed_r + p.act_trig_nose_drop), 0,
                -p.act_trig_nose_w / 2, p.act_trig_nose_w / 2, p.pocket_r)
    if tag == "main":
        s = through(s, "trigger_slot", p.trigger_slot_x0, p.trigger_slot_x1, p.finger_hole_y1 - 1, -p.act_trig_depth + 1,
                    -p.trigger_slot_width / 2, p.trigger_slot_width / 2, p.pocket_r)
    zb = p.bolt_dir * p.body_width
    s = through(s, "bolt_notch", p.action_rear - 1, p.bolt_notch_x + p.bolt_notch_length / 2, -p.bolt_notch_depth,
                p.sight_line_above_bore + 60, min(0, zb), max(0, zb))
    if p.act_bolt_step_len > 0.01:
        x0 = p.bolt_notch_x - p.bolt_notch_length / 2
        s = through(s, "bolt_step", x0, x0 + p.act_bolt_step_len, -p.act_bolt_step_depth, p.sight_line_above_bore + 60,
                    min(0, zb), max(0, zb))
    return s


def grip_scallop(p, R, m):
    """Concave cylindrical cut on each flank, X grip_sc_x0..x1, end walls rounded into the flank (cosmetic rounds)."""
    ymid = (p.grip_sc_top + p.grip_sc_bot) / 2
    for nm, side in (("p", 1), ("n", -1)):
        edge = -side * p.body_width / 2          # sketch x = -Z
        out = -side * (p.body_width / 2 + 2)
        a, c = (edge, p.grip_sc_top), (edge, p.grip_sc_bot)
        way = K.away(a, c, (out, ymid))
        f = face_yz_sketch([a, c, (out, p.grip_sc_bot), (out, p.grip_sc_top)], {0: (p.grip_sc_r, way)})
        cut = prism_x(f, p.grip_sc_x0, p.grip_sc_x1 - p.grip_sc_x0)
        m = K.cut(m, cut)
        ends = [e for e in m.edges()
                if any(abs(v.X - x) < 1e-3 for x in (p.grip_sc_x0, p.grip_sc_x1) for v in (e.position_at(0), e.position_at(1), K.mid(e)))
                and all(abs(v.X - e.position_at(0).X) < 1e-3 for v in (e.position_at(1), K.mid(e)))
                and side * K.mid(e).Z > p.body_width / 2 - p.grip_sc_d - 0.05
                and p.grip_sc_bot - 0.05 < K.mid(e).Y < p.grip_sc_top + 0.05 and K.sharp(e, m)]
        for x in (p.grip_sc_x0, p.grip_sc_x1):      # each end wall all or nothing: a part-rounded end meshes badly
            m = R.fillet(m, [e for e in ends if abs(K.mid(e).X - x) < 1e-3], p.grip_sc_end_r,
                         f"grip_scallop_ends_{nm}_x{x:g}", split=False)
    return m


# ------------------------------------------------------------------------------------------------ action cradle
def action_cradle(p, R):
    c = box(p.action_rear, p.action_front, p.cradle_y, p.stock_top_y, -p.cradle_w / 2, p.cradle_w / 2)
    r = p.act_bed_r
    bed = face_yz_sketch([(-r, 5), (-r, 0), (r, 0), (r, 5)], {1: r})
    c = K.cut(c, prism_x(bed, p.action_rear, p.action_front - p.action_rear))
    c = inlet_openings(p, R, c, "cradle")
    # safety-lever notch in the cradle's inner wall
    z0 = p.safety_side * (r - 1)
    z1 = z0 + p.safety_side * (p.safety_d + 1)
    c = K.cut(c, box(p.safety_x - p.safety_len / 2, p.safety_x + p.safety_len / 2, -p.safety_drop,
                     p.sight_line_above_bore + 60, min(z0, z1), max(z0, z1)))
    sn = box(p.safety_x - p.safety_len / 2, p.safety_x + p.safety_len / 2, -p.safety_drop, p.sight_line_above_bore + 60,
             min(z0, z1), max(z0, z1))
    c = R.fillet(c, K.cut_corner_edges(c, sn), 2, "safety_notch_corners")
    # r51: round the vertical corners where the bolt notch's front end meets the walls (one at a time, largest that fits)
    xn, bd_ = p.bolt_notch_x + p.bolt_notch_length / 2, (1 if p.bolt_dir > 0 else -1)
    def notch_edges(s):
        return [e for e in s.edges() if K.along(e, "y") and abs(K.mid(e).X - xn) < 1e-3 and K.mid(e).Z * bd_ > 0.01 and K.sharp(e, s)]
    done = set()
    for _ in range(8):
        todo = [e for e in notch_edges(c) if round(K.mid(e).Z, 3) not in done]
        if not todo:
            break
        key = round(K.mid(todo[0]).Z, 3)
        for r_ in (3, 1.5, 0.6):
            e_ = [e for e in notch_edges(c) if round(K.mid(e).Z, 3) == key][:1]
            s_ = R._try(c, e_, r_) if e_ else None
            if s_ is not None:
                if r_ != 3:
                    R.notes.append(f"notch_front_round z={key}: r {r_}")
                c = s_
                break
        else:
            R.square.append(f"notch_front_round z={key}: left square")
        done.add(key)
    # recoil abutment: round-ended slot under the bed for the steel cross key
    kx0, kx1 = p.act_key_x - p.fit_slide, p.act_key_x + p.act_key_w + p.fit_slide
    kz = p.act_key_len / 2 + p.fit_slide
    yk = -r - p.act_key_d
    key = box(kx0, kx1, yk, yk + p.act_key_d + 6, -kz, kz)
    c = K.cut(c, key)
    c = R.fillet(c, [e for e in c.edges() if K.along(e, "y") and kx0 - 1e-3 <= K.mid(e).X <= kx1 + 1e-3
                     and abs(abs(K.mid(e).Z) - kz) < 1e-3 and K.sharp(e, c)],
                 (p.act_key_w + 2 * p.fit_slide) / 2 - 0.05, "cross_key_ends")
    for x in (p.act_screw_front_x, p.act_screw_rear_x):
        c = K.cut(c, cyl_y(x, 0, p.act_pillar_bore_d, 0, p.ibu_depth_max))
    c = K.cut(c, cyl_y(p.act_pin_x, 0, p.act_pin_d, -r + 1, 7))
    return c


# ------------------------------------------------------------------------------------------------ lower unit
def lower_unit(p, R, passthrough=True, sweep_y=None, as_built=False):
    """as_built: the oc8 reference as Fusion built it (no finger dip, bolt access hole act_head_d + 2); every change
    made here since oc8 (PR 60 onward) is off, so stock.py --as-built matches exports/oc8."""
    ev = p.ev
    gbm, fh0, y1, rf = -p.guard_bottom, p.finger_hole_y0, p.finger_hole_y1, p.rel_front_x
    bh, btop = -p.block_height, gbm
    top_e = y1 + 6
    rr, rc, rb = p.guard_rear_r, p.guard_corner_r, p.guard_blend_r
    if sweep_y is not None:
        # Darren 2026-12-12 markup (ugly step at the mount's back): the rail's blend ends tangent to the block's rear
        # face exactly on the mount line, so the guard and the block meet flush there
        rb = min(rb, gbm + p.blk_mount_y)
    gf = lambda y: ev(O.gf(f"{y} mm"))
    lf = lambda y: ev(O.lf(f"{y} mm"))
    k = p.blk_front_rake / (p.block_height - p.forend_depth)
    half_a = (math.pi / 2 - math.atan(k)) / 2
    dt = p.blk_heel_x - lf(gbm)
    sweep_r = dt * math.tan(half_a)
    rr_b, rc_b = rr, rc     # 2026-12-11 (Darren markup): the split guard keeps the normal rounded opening, no V floor
    R.sweep = (p.blk_heel_x, gbm, sweep_r)
    R.dip = (p.blk_dip_x, gbm - p.blk_dip_d + p.blk_dip_r, p.blk_dip_r, gbm)     # finger dip circle (parts: print bevel)
    # trigger opening's bottom corners (parts.trigger_floor_v): rear arc endpoints + radius, front arc centre + radius
    R.opening = dict(rear=((gf(fh0 + rr_b), fh0 + rr_b), (gf(fh0) + rr_b, fh0), rr_b), front=((rf - rc_b, fh0 + rc_b), rc_b), floor=fh0,
                     bottom=gbm)
    y_t = gbm + dt / math.hypot(1, k)
    # separate lower unit (printed upside down): larger bottom corners in the trigger opening raise their 45 degree
    # tangents, so the opening's 45 degree V floor (parts.trigger_floor_v) stays shallow (Darren 2026-12-11)
    pts = [(rf - rc, top_e), (p.guard_front_x, top_e), (lf(y_t), y_t), (p.blk_heel_x, gbm),
           (p.blk_rear_x + 6, gbm), (p.blk_rear_x + 6, gbm - rb), (p.blk_rear_x, gbm - rb), (p.blk_rear_x - rb, gbm),
           (gf(gbm) - 6, gbm), (gf(fh0 + rr_b) - 6, fh0 + rr_b), (gf(fh0 + rr_b), fh0 + rr_b), (gf(fh0) + rr_b, fh0),
           (rf - rc_b, fh0), (rf, fh0 + rc_b), (rf, y1 - rc), (rf - rc, y1)]
    g = one(prism_sym(face_xy(pts, {2: sweep_r, 6: rb, 10: rr_b, 12: rc_b, 14: rc}), p.guard_width))
    x_heel, x_rear, y_top, x_open = p.blk_heel_x, p.blk_rear_x, gbm, rf

    def in_heel(e):
        a_, b_ = e.position_at(0), e.position_at(1)
        if abs(a_.Z - b_.Z) > 1e-4:
            return False
        if min(a_.X, b_.X) > x_open + 0.05:
            return True
        return min(a_.X, b_.X) > x_rear - 0.01 and max(a_.X, b_.X) < x_heel + 0.01 and max(a_.Y, b_.Y) < y_top + 0.01
    if sweep_y is not None:
        g = rail_taper(p, g, gf, fh0, rr_b, gbm)
    edges = side_edges(g, p.guard_width / 2, skip=lambda e: in_heel(e) or both_y(e, top_e))
    g = R.fillet(g, edges, p.guard_round, "guard_round")
    # plug that goes up into the stock underside
    # (split: only to the opening's front, so the leg over the rear bolt leaves its washer hole empty, 2026-12-11)
    g = K.fuse(g, box(p.plug_x0, p.guard_front_x if passthrough else rf, y1, y1 + p.plug_h, -p.plug_w / 2, p.plug_w / 2))

    def block_solid(width, corner_r, edge_r, skip=None):
        lo = bh
        arcs = {3: p.blk_scoop_r}
        if p.blk_saddle_sag > 1e-3:
            arcs[2] = p.blk_saddle_r
        prof = [(p.blk_rear_x, btop), (p.blk_front_x, btop), (p.blk_front_x - p.blk_front_rake, lo), (p.blk_rear_x + p.blk_rake, lo)]
        flare = p.blk_bottom_w - p.block_width > 1e-3
        s = one(prism_sym(face_xy(prof, arcs), p.blk_bottom_w if flare else width))
        for (x, y), r_ in zip(((p.blk_front_x - p.blk_front_rake, lo), (p.blk_rear_x + p.blk_rake, lo), (p.blk_front_x, btop)),
                              (corner_r, corner_r, p.block_top_r)):
            s = R.fillet(s, [e for e in s.edges() if K.along(e, "z") and abs(K.mid(e).X - x) < 0.03 and abs(K.mid(e).Y - y) < 0.03],
                         r_, "block_corner")
        if not flare:
            return R.fillet(s, side_edges(s, width / 2, skip=skip), edge_r, "block_round")
        ym, yb, yt = -p.blk_mount_y, -p.block_height - 6, btop + 6
        w2, b2 = width / 2, p.blk_bottom_w / 2
        z_ext = w2 + (b2 - w2) * (p.block_height + 6 - p.blk_mount_y) / (p.block_height - p.blk_mount_y)
        for sg in (1, -1):
            f = face_yz_sketch([(sg * w2, yt), (sg * w2, ym), (sg * z_ext, yb), (sg * (b2 + 10), yb), (sg * (b2 + 10), yt)])
            s = K.cut(s, prism_x(f, p.blk_rear_x - 15, p.block_length + 30))
        kinks = [e for e in s.edges() if all(abs(v.Y - ym) < 1e-3 and abs(abs(v.Z) - w2) < 1e-3
                                             for v in (e.position_at(0), e.position_at(1))) and K.sharp(e, s)]
        s = R.fillet(s, kinks, p.blk_flare_r, "block_flare_round")
        return R.fillet(s, side_edges(s, w2, skip=skip, half_max=b2), edge_r, "block_round")

    def heel_edge(e):
        a_, b_ = e.position_at(0), e.position_at(1)
        return (abs(a_.Y - y_top) < 1e-3 and abs(b_.Y - y_top) < 1e-3) or min(a_.X, b_.X) > x_bt - 0.01
    # where the block's own top (rounded) begins: the heel, or the dip's rear edge when the leg runs into the dip
    # (inside the dip's void at the block top, clear of its edge, so the two pieces' different top rounds are carved away)
    x_dip0 = p.blk_dip_x - math.sqrt(p.blk_dip_r ** 2 - (p.blk_dip_r - p.blk_dip_d) ** 2)
    x_bt = p.blk_heel_x if as_built or lf(gbm) < x_dip0 else max(lf(gbm), x_dip0) + 1
    heel = block_solid(p.block_width, p.block_corner_r, p.block_round, skip=heel_edge)
    heel = K.cut(heel, box(x_bt, p.blk_front_x + 10, bh - 5, btop + 5, -p.body_width, p.body_width))
    front = block_solid(p.block_width, p.block_corner_r, p.block_round)
    front = K.cut(front, box(p.blk_rear_x - 10, x_bt, bh - 5, btop + 5, -p.body_width, p.body_width))
    sph_dip = sweep_y is not None and "blk_dip_sx" in p.rows
    if sph_dip:
        # Darren 2026-12-12: the dip stops at the block mount; the leg's front keeps its arc, cut from the guard alone
        # before the block joins (a cut bounded on the block's top plane gave OCCT an invalid solid)
        g = K.cut(g, cyl_z(p.blk_dip_x, gbm - p.blk_dip_d + p.blk_dip_r, 2 * p.blk_dip_r, -p.body_width, p.body_width))
    g = K.fuse(K.fuse(g, heel), front)
    # leg front and the sweep, rounded as one tangent chain on the joined part
    hw = p.guard_width / 2
    chain = []
    for e in g.edges():
        a_, b_ = e.position_at(0), e.position_at(1)
        if not (abs(abs(a_.Z) - hw) < 1e-3 and abs(a_.Z - b_.Z) < 1e-4):
            continue
        xs, ys = (a_.X, b_.X), (a_.Y, b_.Y)
        if (min(xs) > x_open + 0.05 and max(xs) < x_heel + 0.01 and min(ys) > y_top - 0.01
                and not all(abs(y - top_e) < 1e-3 for y in ys) and not all(abs(x - x_heel) < 1e-3 for x in xs) and K.sharp(e, g)):
            chain.append(e)
    g = R.fillet(g, chain, p.guard_round, "guard_sweep_round", split=False)
    if not as_built:      # finger dip (PR 60 onward; oc8 has none)
        # finger dip in the block's top front under the magazine release (Darren 2026-12-10, gloved finger)
        yc = gbm - p.blk_dip_d + p.blk_dip_r
        dip = cyl_z(p.blk_dip_x, yc, 2 * p.blk_dip_r, -p.body_width, p.body_width)
        if sweep_y is not None and "blk_dip_sx" in p.rows:
            # Darren 2026-12-12 (approved sketch block-mount-cleanup-v2): the dip is a round indent in the block's top,
            # a semicircle seen from the front (a sphere, r blk_dip_r, blk_dip_d deep); it stops at the block mount, so
            # the leg's front keeps its arc above the block top only
            # sphere axis along X (poles in the air ahead of the block and over the leg's foot; seam on the far side)
            sp = bd.Solid.make_sphere(p.blk_dip_r).rotate(bd.Axis.Y, 90)
            from OCP.ShapeFix import ShapeFix_Shape
            if not g.is_valid:      # the leg's chain round can leave a tolerance fault that the sphere cut trips on
                sf = ShapeFix_Shape(g.wrapped)
                sf.SetPrecision(1e-4)
                sf.Perform()
                g = one(bd.Solid(sf.Shape()))
            g = K.cut(g, sp.moved(bd.Location((p.blk_dip_x + p.blk_dip_sx, yc, 0))))
            R.sweep = None
            R.dip = None      # no 45 degree cut-back: that was for the old side-on dip
            R.leg_foot = (p.blk_dip_x - math.sqrt(p.blk_dip_r ** 2 - (yc - gbm) ** 2), gbm)
            sph = lambda e: all(abs(math.dist((q.X, q.Y, q.Z), (p.blk_dip_x + p.blk_dip_sx, yc, 0)) - p.blk_dip_r) < 0.05
                                for q in (e.position_at(t_) for t_ in (0, 0.5, 1)))
            on_c = lambda e: abs(math.hypot(K.mid(e).X - p.blk_dip_x, K.mid(e).Y - yc) - p.blk_dip_r) < 0.05 and K.mid(e).Y > gbm + 0.01
            g = R.fillet(g, [e for e in g.edges() if on_c(e) and not K.along(e, "z") and K.sharp(e, g)], p.block_round / 2,
                         "leg_dip_round")
            g = R.fillet(g, [e for e in g.edges() if sph(e) and K.sharp(e, g)], p.blk_dip_edge_r, "blk_dip_round")
        else:
            g = K.cut(g, dip)
        # Darren 2026-12-11 (card): the guard's front leg runs into the finger dip, whose rear wall carves the sweep; the
        # dip arc then carries the guard / block seam, and the edge across the leg where it meets the dip is rounded too
        dip_x0 = p.blk_dip_x - math.sqrt(p.blk_dip_r ** 2 - (p.blk_dip_r - p.blk_dip_d) ** 2)    # dip's rear edge on the block top
        into_dip = lf(gbm) > dip_x0 and not (sweep_y is not None and "blk_dip_sx" in p.rows)
        done_dip = sweep_y is not None and "blk_dip_sx" in p.rows
        if into_dip:
            R.sweep = (p.blk_dip_x, yc - p.blk_dip_r, p.blk_dip_r)
        on_c = lambda e: abs(math.hypot(K.mid(e).X - p.blk_dip_x, K.mid(e).Y - yc) - p.blk_dip_r) < 0.05
        r_dip = p.block_round
        if into_dip:
            # the edge across the leg where its front meets the dip first; then the dip's side edges, which now run
            # on one tangent chain over the leg's side rounds and the block, at half the round (what OCCT made of
            # them before, 2 mm) so the chain keeps one radius
            r_dip = p.block_round / 2
            g = R.fillet(g, [e for e in g.edges() if K.along(e, "z") and K.mid(e).Y > gbm + 1 and on_c(e) and K.sharp(e, g)],
                         r_dip, "leg_dip_round")
        if not done_dip:
            on_dip = [e for e in g.edges() if on_c(e) and not K.along(e, "z") and K.sharp(e, g)]
            g = R.fillet(g, on_dip, r_dip, "blk_dip_round")
    # trigger slot down through the guard, rear bolt access hole through the sweep and block
    cut = box(p.trigger_slot_x0, p.trigger_slot_x1, p.finger_hole_y1 - 1, -p.act_trig_depth + 1,
              -p.trigger_slot_width / 2, p.trigger_slot_width / 2)
    g = K.cut(g, cut)
    g = R.fillet(g, K.cut_corner_edges(g, cut), p.pocket_r, "trigger_slot_corners_block")
    if passthrough:     # head + washer pass up; not on a separate lower unit, fitted after the bolt (Darren 2026-12-11)
        d = p.act_head_d + 2 if as_built else p.act_cbore_d      # oc8: head only; since PR 60 head + washer
        g = K.cut(g, cyl_y(p.act_screw_rear_x, 0, d, -p.forend_depth, p.block_height))
    # grip: sized to the hand, palm swell on the back
    gtop, gbot = p.grip_top_y, p.grip_top_y - p.grip_length
    gt3 = gtop + 3
    gb = lambda y: gf(y) - p.grip_depth
    gp = face_xy([(gf(gt3), gt3), (gb(gt3), gt3), (gb(gbot), gbot), (gf(gbot), gbot)], {1: p.grip_back_r})
    if sweep_y is not None:
        gp = grip_back_tab(p, gf, gb, gt3, gbot, sweep_y)
    grip = one(prism_z(gp, p.grip_z0, p.grip_z0 + p.face_side * p.grip_width))
    zs = (p.grip_z0, p.grip_z0 + p.face_side * p.grip_width)
    long_edges = [e for e in grip.edges() if any(abs(K.mid(e).Z - z) < 1e-3 for z in zs)
                  and abs(e.position_at(0).Y - e.position_at(1).Y) > 0.1]
    grip = R.fillet(grip, long_edges, p.grip_round, "grip_girth", split=False)
    bottom = [e for e in grip.edges() if abs(e.position_at(0).Y - gbot) < 1e-3 and abs(e.position_at(1).Y - gbot) < 1e-3]
    grip = R.fillet(grip, bottom, 4, "grip_bottom_round", split=False)
    if sweep_y is not None:     # the rear tab's profile ran up past the top line for the girth round: clip it back
        grip = one(grip & box(gb(gbot) - 200, gf(gbot) + 50, gbot - 5, gt3, -p.body_width, p.body_width))
    # the rail narrows toward the grip (wedges trimmed to the grip's shape first)
    xa, xe = gf(fh0) + rr_b + p.rail_taper_len, gf(gbm) - 6
    depth = rr_b + p.guard_bar + 1
    y0 = fh0 + rr_b
    R.taper = (xa, xe, y0, hw + 1, p.rail_taper_w)
    for sg in ((1, -1) if sweep_y is None else ()):    # Darren 2026-12-11 markup: the taper's V cut where the rail
        # meets the grip read as broken geometry; the simplified grip guard keeps the rail full width into the grip
        tri = bd.Face(bd.Wire.make_polygon([(xa, y0, sg * (hw + 1)), (xe, y0, sg * (hw + 1)), (xe, y0, sg * p.rail_taper_w)]))
        wedge = bd.Solid.extrude(tri, bd.Vector(0, -depth, 0))
        # Fusion trims each wedge to the grip first; (g - wedge) + grip is the same solid and keeps OCCT valid
        g = K.cut(g, wedge)
    return K.fuse(g, grip)



def rail_taper(p, g, gf, fh0, rr_b, gbm):
    """Darren 2026-12-11 markup: the old V wedges (cut after the rounds) left a folded patch where the guard rail
    meets the grip. The split guard narrows the rail in plan BEFORE the rounds, along an arc tangent to its sides,
    so the side rounds run on round the curve into the grip with no crease."""
    hw, w = p.guard_width / 2, p.rail_taper_w
    xa, xe = gf(fh0) + rr_b + p.rail_taper_len, gf(gbm) - 6
    d, h = xa - xe, hw - w
    rad = (d * d + h * h) / (2 * h)
    th = math.asin(d / rad)
    y0, y_lo = fh0 + rr_b, gbm - 1
    for sg in (1, -1):
        cz = sg * (hw - rad)
        pt = lambda t: bd.Vector(xa - rad * math.sin(t), y0, cz + sg * rad * math.cos(t))
        wire = bd.Wire([bd.Edge.make_line(bd.Vector(xa, y0, sg * (hw + 1)), pt(0)),
                        bd.Edge.make_three_point_arc(pt(0), pt(th / 2), pt(th)),
                        bd.Edge.make_line(pt(th), bd.Vector(xe, y0, sg * (hw + 1))),
                        bd.Edge.make_line(bd.Vector(xe, y0, sg * (hw + 1)), bd.Vector(xa, y0, sg * (hw + 1)))])
        g = K.cut(g, bd.Solid.extrude(bd.Face(wire), bd.Vector(0, y_lo - y0, 0)))
    return g


def grip_back_tab(p, gf, gb, gt3, gbot, uy):
    """Grip side profile, original shape, with a small sweep at the back of its top into a rear tab (Darren
    2026-12-11 22:22, approved sketch design/grip-guard-simplify/grip-rear-tab.png; the long back sweep left no room
    for a gloved hand). The tab runs back under the wrist lu_rt_proud below the underside (uy(x) = underside height)
    to lu_rt_x1 and carries the rear screw; it sits in a slot in the main body (heart.countersink). The profile runs
    up past the top line so the girth round fits; lower_unit clips it back to gt3."""
    b1, b2, rb = (gb(gt3), gt3), (gb(gbot), gbot), p.grip_back_r
    mx, my = (b1[0] + b2[0]) / 2, (b1[1] + b2[1]) / 2
    ch = math.hypot(b2[0] - b1[0], b2[1] - b1[1])
    nx, ny = (b2[1] - b1[1]) / ch, -(b2[0] - b1[0]) / ch
    h = math.sqrt(rb * rb - (ch / 2) ** 2)
    cb = (mx - nx * h, my - ny * h)                                # back arc's centre, ahead of the grip
    r, re, x1 = p.lu_rt_r, p.lu_rt_end_r, p.lu_rt_x1
    # tab underside: a line lu_rt_proud under the wrist underside, from the grip's back to the end round
    xa, xb = b1[0], x1 + re
    A, B = (xa, uy(xa) - p.lu_rt_proud), (xb, uy(xb) - p.lu_rt_proud)
    L = math.hypot(B[0] - A[0], B[1] - A[1])
    tx, ty = (B[0] - A[0]) / L, (B[1] - A[1]) / L                 # along the line, rearward
    dn = (-ty, tx) if tx < 0 else (ty, -tx)                       # unit normal pointing down (out of the tab)
    # sweep circle: r below the line, rb + r from the back arc's centre (concave, tangent to both)
    ox, oy = A[0] + r * dn[0] - cb[0], A[1] + r * dn[1] - cb[1]
    bq, cq = 2 * (ox * tx + oy * ty), ox * ox + oy * oy - (rb + r) ** 2
    t = (-bq + math.sqrt(bq * bq - 4 * cq)) / 2
    c = (A[0] + r * dn[0] + t * tx, A[1] + r * dn[1] + t * ty)
    if not t < (x1 + re - xa) / tx:
        raise ValueError("grip rear tab: sweep runs past the tab's end")
    d = math.hypot(c[0] - cb[0], c[1] - cb[1])
    T = (cb[0] + rb * (c[0] - cb[0]) / d, cb[1] + rb * (c[1] - cb[1]) / d)   # on the grip's back
    F = (c[0] - r * dn[0], c[1] - r * dn[1])                                   # on the tab's underside
    if not gbot < T[1] < gt3:
        raise ValueError(f"grip rear tab: sweep tangent {T} off the grip's back")
    # end round: re above the line, its rear tangent vertical at x1
    s_ = (x1 + re - A[0]) / tx
    ce = (A[0] + s_ * tx - re * dn[0], A[1] + s_ * ty - re * dn[1])
    G = (ce[0] + re * dn[0], ce[1] + re * dn[1])                               # on the underside
    H_ = (ce[0] - re, ce[1])                                                   # rear end, vertical tangent
    y_hi = max(gt3, H_[1]) + 20

    def mid(cc, rr, a, b):
        vx, vy = (a[0] + b[0]) / 2 - cc[0], (a[1] + b[1]) / 2 - cc[1]
        k = rr / math.hypot(vx, vy)
        return (cc[0] + vx * k, cc[1] + vy * k)
    E = bd.Edge
    v = lambda q: (q[0], q[1], 0)
    edges = [E.make_line(v((gf(y_hi), y_hi)), v((x1, y_hi))), E.make_line(v((x1, y_hi)), v(H_)),
             E.make_three_point_arc(v(H_), v(mid(ce, re, H_, G)), v(G)), E.make_line(v(G), v(F)),
             E.make_three_point_arc(v(F), v(mid(c, r, F, T)), v(T)),
             E.make_three_point_arc(v(T), v(mid(cb, rb, T, b2)), v(b2)), E.make_line(v(b2), v((gf(gbot), gbot))),
             E.make_line(v((gf(gbot), gbot)), v((gf(y_hi), y_hi)))]
    return bd.Face(bd.Wire(edges))

def both_y(e, y):
    return abs(e.position_at(0).Y - y) < 0.01 and abs(e.position_at(1).Y - y) < 0.01


def side_edges(s, half, skip=None, half_max=None, zc=0.0):
    """Builder.round_faces without facets: sharp edges of the side faces `half` off the centre plane (or between half
    and half_max for leaning sides), minus top-view kinks between two side faces."""
    picked = {}
    for f in s.faces():
        if f.geom_type != bd.GeomType.PLANE:
            continue
        n = f.normal_at()
        off = abs(f.center().Z - zc)
        if half_max:
            if not (abs(n.Z) > 0.9 and half - 0.01 <= off <= half_max + 0.01):
                continue
        elif not (abs(n.Z) > 0.99 and abs(off - half) < 0.01):
            continue
        for e in f.edges():
            if K.key(e) in picked or not K.sharp(e, s):
                continue
            if half_max and _side_like(e, s):
                continue
            if skip and skip(e):
                continue
            picked[K.key(e)] = e
    return list(picked.values())


def _side_like(e, s):
    fs = [f for f in s.faces() if any(e.is_same(x) for x in f.edges())]
    p = K.mid(e)
    return len(fs) == 2 and all(abs(f.normal_at(p).Z) > 0.9 for f in fs)


# ------------------------------------------------------------------------------------------------ option C heart
def heart_option_c(p, R, h, zero_support=False):
    """Beam sockets (profile + oc_sock_fit per side, printed ribs in the top, bottom and plate-side slots) and the heart's
    screws into slide-in T-nuts: X oc_hf_x both flanks (front beam), X oc_hr_x both flanks (rear beam), oc_tf_x from below."""
    plate = "zp" if p.bolt_dir < 0 else "zn"
    ribs = ("yp", "yn", plate)
    # zero-support D2 (PR 55): the face that is up in print (the open bolt side) stands oc_roof_gap further out
    roof = ("zn" if plate == "zp" else "zp", "oc_roof_gap") if zero_support else None

    def channel(x_plane, length, yc_expr):
        pts = [(p.ev(u), p.ev(v)) for u, v in OC.channel_points(yc_expr, ribs, "0 mm", "oc_sock_fit", roof)]
        return prism_x(face_yz_sketch(pts), x_plane, length)
    h = K.cut(h, channel(p.oc_fb_x0 - p.oc_end_gap, p.front_split - p.oc_fb_x0 + p.oc_end_gap + 1, "oc_fb_y"))
    h = K.cut(h, channel(p.rear_split - 1, p.oc_rb_x1 + p.oc_end_gap - p.rear_split + 1, "oc_rb_y"))

    rib_in = p.oc_w / 2 - p.oc_rib_h - 1
    seat = p.oc_w / 2 - p.oc_tip + p.oc_hs_len
    out = p.body_width / 2 + 2
    c0 = seat + p.cap_head_h + p.oc_cap_gap
    for x, yc, sg in ((p.oc_hf_x, p.oc_fb_y, p.mag_side), (p.oc_hf_x, p.oc_fb_y, -p.mag_side),
                      (p.oc_hr_x, p.oc_rb_y, p.mag_side), (p.oc_hr_x, p.oc_rb_y, -p.mag_side)):
        h = K.cut(h, cyl_z(x, yc, p.cap_screw_d, sg * rib_in, sg * seat))
        h = K.cut(h, cyl_z(x, yc, p.cap_head_d + 1, sg * seat, sg * out))
        g0 = c0 + p.oc_cap_t / 2 - p.oc_cap_groove_h / 2
        h = K.cut(h, cyl_z(x, yc, p.oc_cap_groove_d, sg * g0, sg * (g0 + p.oc_cap_groove_h)))
    # T-nut screw up from the underside into the front beam, its counterbore, cap groove, and the opened bottom rib
    bot, ln = p.oc_fb_bot, p.oc_tf_len
    seat_y = bot + p.oc_tip - ln
    h = K.cut(h, cyl_y(p.oc_tf_x, 0, p.cap_screw_d, bot + 1, ln - p.oc_tip + 1))
    h = K.cut(h, cyl_y(p.oc_tf_x, 0, p.cap_head_d + 1, seat_y, 15))
    cy0 = seat_y - p.cap_head_h - p.oc_cap_gap - p.oc_cap_t
    h = K.cut(h, cyl_y(p.oc_tf_x, 0, p.oc_cap_groove_d, cy0 + p.oc_cap_t / 2 + p.oc_cap_groove_h / 2, p.oc_cap_groove_h))
    h = K.cut(h, cyl_y(p.oc_tf_x, 0, p.cap_screw_d, bot + p.oc_rib_h + 1, p.oc_rib_h + 2))
    return h


# ------------------------------------------------------------------------------------------------ build
def s_curve(x0, y0, y1, L, z0, z1, sgn=1):
    """Cutter above an S-curve of two equal rounds (horizontal at both ends) from (x0, y0) up to y1 over L along
    +X (sgn 1) or -X (sgn -1), between z0 and z1."""
    H = y1 - y0
    r = (L * L + H * H) / (4 * H)
    a = math.asin(L / (2 * r))                      # angle swept by each round
    X = lambda u: x0 + sgn * u
    mid = (X(L / 2), y0 + H / 2)
    q1 = (X(r * math.sin(a / 2)), y0 + r * (1 - math.cos(a / 2)))
    q2 = (X(L - r * math.sin(a / 2)), y1 - r * (1 - math.cos(a / 2)))
    e1, e2 = (X(L), y1), (X(L + 0.01), y1)
    w = bd.Wire([bd.Edge.make_three_point_arc((x0, y0), q1, mid), bd.Edge.make_three_point_arc(mid, q2, e1),
                 bd.Edge.make_line(e1, e2), bd.Edge.make_line(e2, (e2[0], 30)), bd.Edge.make_line((e2[0], 30), (x0, 30)),
                 bd.Edge.make_line((x0, 30), (x0, y0))])
    f = bd.Face(w)
    if sgn < 0:
        f = bd.Face(w.reversed()) if hasattr(w, "reversed") else f
    return K.prism_z(f, z0, z1)


def wrist_sweep(p):
    """Cutter: the bolt flat rises to the stock top beside the action in an S-curve (two equal rounds, horizontal at
    both ends) starting at the action's rear, so nothing stands behind the action (bolt and thumb room), like the
    comb's S-curve. Replaces the 10 mm ramp's hard angle (Darren 2026-12-10)."""
    w = p.body_width / 2 + 2
    return s_curve(p.action_rear, p.wrist_top, p.stock_top_y, p.wrist_sweep, -w, w)


def notch_sweep(p):
    """Cutter: the bolt notch's front end rises from the notch floor to the stock top in the same kind of S-curve,
    ahead of the notch (its length is locked by the bolt handle), on the bolt side only. The bed floor under the
    action stays (Darren 2026-12-10: the square step beside the safety read as a hard angle)."""
    xn = p.bolt_notch_x + p.bolt_notch_length / 2
    zb = p.bolt_dir * (p.body_width / 2 + 2)
    cut = s_curve(xn, -p.bolt_notch_depth, p.stock_top_y, p.notch_sweep, min(0, zb), max(0, zb))
    r = p.act_bed_r
    return K.cut(cut, box(xn - 1, xn + p.notch_sweep + 1, -60, -r, -r, r))


def build(p, zero_support=False, split=False, as_built=False):
    """(heart solid, Rounder report). The cradle and lower unit are fused into the main body, as printed.
    split=True (Darren 2026-12-11): (main body, lower unit, Rounder): guard, standing block and grip print apart,
    the lower unit cut off at the main body's underside, same outside shape; parts.lower_joint() adds the key, tongue
    and screws."""
    R = K.Rounder()
    sweep = wrist_sweep(p) if zero_support and "wrist_sweep" in p.rows else None   # r66 builds; oc8 keeps the ramp
    # Darren 2026-12-10: no grip scallop (r66 builds; grip_scallop = 0); oc8 as built keeps it
    scallop = not (zero_support and "grip_scallop" in p.rows and p.grip_scallop == 0)
    m = main_body(p, R, sweep, scallop)
    c = action_cradle(p, R)
    if sweep is not None:      # the bed floor under the action stays (a 2 mm shelf under the action's rear, hidden)
        c = K.cut(c, K.cut(sweep, box(p.action_rear - 1, p.action_rear + p.wrist_sweep + 1, -60, -p.act_bed_r, -40, 40)))
    card_e = split and "lu_rt_x1" in p.rows
    sweep_y = (lambda x: underside_y(m, x)) if card_e else None
    lu = lower_unit(p, R, passthrough=not split, sweep_y=sweep_y, as_built=as_built)
    mc = K.fuse(m, c)
    if split:
        # the leg spans the rear bolt (2026-12-11): it must not grow up into the bolt's washer hole
        lu = K.cut(K.cut(lu, mc), cyl_y(p.act_screw_rear_x, 0, p.act_cbore_d + 1, -20, -20 - p.wrist_under_y))
        if card_e:
            mc, lu = countersink(p, mc, lu)
        return finish(p, R, mc, zero_support), lu, R
    return finish(p, R, K.fuse(mc, lu), zero_support), R



def underside_y(m, x):
    """Height of the main body's underside on the centre line at x."""
    sec = m & box(x - 0.05, x + 0.05, -90, -30, -0.05, 0.05)
    return sec.bounding_box().min.Y


def footprint(solid, y_min, tol=0.05):
    """Plan (XZ) outline of a part's upward faces above y_min (where it meets the main body), as shapely geometry."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    tris = []
    for f in solid.faces():
        c = f.center()
        if c.Y < y_min or f.normal_at(c).Y < 0.2:
            continue
        vs, ts = f.tessellate(tol, 0.2)
        for a, b, cc in ts:
            pg = Polygon([(vs[i].X, vs[i].Z) for i in (a, b, cc)])
            if pg.area > 1e-6:
                tris.append(pg.buffer(1e-4))
    import shapely
    return shapely.set_precision(unary_union(tris).buffer(-1e-4).simplify(0.01), 1e-3)


def _prism_plan(geom, y0, y1):
    """Vertical prism (along Y, y0..y1) of shapely polygons in plan (x, z)."""
    out = None
    polys = getattr(geom, "geoms", [geom])
    for pg in polys:
        if pg.area < 1:
            continue
        w = lambda ring: bd.Wire.make_polygon([(x, y0, z) for x, z in list(ring.coords)[:-1]], close=True)
        f = bd.Face(w(pg.exterior), [w(r) for r in pg.interiors])
        out = (out or []) + [bd.Solid.extrude(f, bd.Vector(0, y1 - y0, 0))]
    return bd.Compound(out)       # the grip and the leg are apart: never fuse them to one()


def countersink(p, mc, lu):
    """Darren 2026-12-11 (card E): the grip guard is countersunk lu_pk_d into the main body's underside. Its top
    carries on straight up (plan = where it meets the body) to a flat roof, so it still prints flat on that face; the
    pocket walls locate it and the seam sits in the pocket's mouth."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    top = p.wrist_under_y + p.lu_pk_d
    fp = footprint(lu, -64)
    fp = unary_union([Polygon(g.exterior) for g in getattr(fp, "geoms", [fp])])
    # the rear bolt's washer hole over the leg is filled too (a separate plug fills the rest of it, card 2026-12-11)
    bore = cyl_y(p.act_screw_rear_x, 0, p.act_cbore_d, top, top + 70)
    mb = K.fuse(mc, bore)
    # the plug stands 0.05 inside the part's outline: a wall coinciding with the part's own (faceted against curved)
    # meshes open; the 0.05 step is hidden in the pocket's mouth
    for pr in _prism_plan(fp.buffer(-0.05, join_style=1), -70, top).solids():
        for s in (pr & mb).solids():
            if s.volume > 1:
                lu = K.fuse(lu, s)
    for pk in _prism_plan(fp.buffer(p.lu_pk_fit, join_style=1), -70, top + p.lu_pk_fit).solids():
        mc = K.cut(mc, pk)
    return mc.clean(), lu.clean()


def finish(p, R, h, zero_support):
    h = heart_option_c(p, R, h, zero_support)
    if zero_support and "notch_sweep" in p.rows:      # r66 builds; oc8 keeps the square notch end
        h = K.cut(h, notch_sweep(p))
        zh = p.body_width / 2
        x0, x1 = p.bolt_notch_x + p.bolt_notch_length / 2, p.bolt_notch_x + p.bolt_notch_length / 2 + p.notch_sweep
        side = [e for e in h.edges() if x0 - 0.01 < K.mid(e).X < x1 + 0.01 and abs(K.mid(e).Z * p.bolt_dir - zh) < 0.6
                and K.mid(e).Y > -p.bolt_notch_depth - 0.5 and K.sharp(e, h) and not K.along(e, "z")]
        h = R.fillet(h, side, p.body_round, "notch_sweep_round")
        h = h.clean()      # unify split faces: without it OCCT's mesh opens at the trigger slot's front corner
    return h
