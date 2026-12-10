"""Rear stock: both butts (r58: the visible one by BUTT_TYPE, the other hidden as rear_stock_<label>), each extruded from
the skeleton's rear region (the swept fork from its own outline), with the top-view flare and hook taper, the plate
flange, the graded joint round, the rear dovetail tail, the harness bungee pass-through and clamp pocket, the butt
windows, the spare-round bores (swept fork) and the prone-strap hole. The rear joint bolt hole through the tail is cut
here too; the bolt itself is in hardware."""

import math

import adsk.core
import adsk.fusion

from . import outline as O
from . import params as P
from . import skeleton

NAME = "rear_stock"
OWNS = ("rear",) if P.OPTION_C else ("rear", "rear_alt")     # option C: only the visible butt, no empty hidden one
DEPENDS = ("skeleton",)


def settings(b):
    return {"butt_type": P.BUTT_TYPE}


def build(b):
    # option B: each butt (the visible one and the hidden alternative) is built from sketches in its own component
    for key, kind in (("rear", P.BUTT_TYPE), ("rear_alt", P._BUTT_ALT)):
        if key not in b.occs:
            continue        # option C: only the visible butt is built
        occ = b.occs[key]
        with b.at(occ):
            _build(b, ((occ, kind),))


def _build(b, rears):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    xz_sketch, zcut, stadium, hexagon = b.xz_sketch, b.zcut, b.stadium, b.hexagon
    rear = b.occs["rear"]
    # r58: both butts are built; rear = the visible one (BUTT_TYPE). rears holds the one butt this call builds.
    L, heel_y = O.L, O.HEEL_Y
    rear_pr = skeleton.regions(b)[0]
    fork_pr = skeleton.fork_region(b)
    fork_c = skeleton.fork_centre(b)
    PT = O.outline_points()
    for occ, kind in rears:
        b.extrude(occ, fork_pr if kind == 2 else rear_pr, NEW, sym="body_width", name="rear_blank")
    # top view of the butt (#36): main-body width at the joint, narrowing to butt_w; the plate flange is added below
    sk, fx, down = xz_sketch("butt_flare", "sight_line_above_bore + 40 mm")
    far = f"-{L} - hook_reach - 20 mm"
    for op in ("+", "-"):
        out = f"0 mm {op} (body_width / 2 + 2 mm)"
        b.poly(sk, [(fx("rear_split"), sk._fz(out)), (fx("rear_split"), sk._fz(f"0 mm {op} body_width / 2")),
                       (fx("rear_split - butt_flare_land"), sk._fz(f"0 mm {op} body_width / 2")),
                       (fx("butt_flare_x"), sk._fz(f"cast_z {op} butt_w / 2")), (fx(far), sk._fz(f"cast_z {op} butt_w / 2")),
                       (fx(far), sk._fz(out))])
    b.done(sk)
    depth = "sight_line_above_bore + ibu_depth_max + 120 mm"
    for occ, _ in rears:
        b.extrude(occ, b.profiles(sk), CUT, dist=depth if down > 0 else f"-({depth})", name="butt_flare")
    # bottom hook (#25): behind the plate it tapers from the butt width to hook_tip_w at its tip
    sk, fx, down = xz_sketch("hook_taper", "butt_bot_y")
    for op in ("+", "-"):
        out = f"cast_z {op} (plate_w / 2 + 5 mm)"
        b.poly(sk, [(fx(f"-{L}"), sk._fz(f"cast_z {op} butt_w / 2")), (fx(f"-{L} - hook_reach"), sk._fz(f"cast_z {op} hook_tip_w / 2")),
                       (fx(far), sk._fz(f"cast_z {op} hook_tip_w / 2")), (fx(far), sk._fz(out)), (fx(f"-{L}"), sk._fz(out))])
    b.done(sk)
    for occ, _ in rears:
        b.extrude(occ, b.profiles(sk), CUT, dist="80 mm" if down > 0 else "-80 mm", name="hook_taper")

    # ---- flowing profile: each outline corner gets its own radius (convex ones >= the edge round)
    for occ, _ in rears:       # the fork's core-to-arm point is tangent: no corner there
        b.corners(occ, [(*PT[0], "tip_round"), (*PT[1], "hook_round"), (*PT[2], "hook_round"), (*PT[3], "heel_sweep_r"),
                           (*PT[4], "heel_sweep_r"), (*PT[5], "comb_front_r"), (*PT[6], "comb_front_r"),
                           *(() if P.OPTION_C else ((*PT[17], "wrist_heel_r"),)), (*PT[18], "hook_sweep_r"), (*PT[19], "hook_round"), (*PT[20], "hook_round"),
                           (*PT[21], "hook_round")], "rear")
    # butt plate flange (#36): a band plate_flange deep that follows the plate curve, plate_w wide, bevelled back to
    # the butt width, so the shoulder bears on a 40 mm plate while the butt and struts stay 25
    sk = b.sketch("plate_flange")
    tf = f"-{L} + plate_flange"
    b.poly(sk, [(f"-{L}", "butt_bot_y"), (f"-{L}", heel_y), (tf, heel_y), (tf, "butt_bot_y")],
              arcs={0: "buttplate_curve_radius", 2: ("buttplate_curve_radius", -1)})
    b.done(sk)
    for occ, _ in rears:
        b.extrude(occ, sk.profiles.item(0), JOIN, sym="plate_w", name="plate_flange")
        zf, xf_ = b.ev("cast_z + plate_w / 2"), b.ev(f"-{L}")
        front_e = [e for e in occ.component.bRepBodies.item(0).edges
                   if all(abs(abs(v.geometry.z - b.ev("cast_z")) - b.ev("plate_w / 2")) < 1e-3 for v in (e.startVertex, e.endVertex))
                   and b.mid(e).x > xf_ + b.ev("butt_sagitta + plate_flange / 2") and not b.z_edge(e)]
        if front_e:
            cf = occ.component.features.chamferFeatures
            col = adsk.core.ObjectCollection.create()
            for e in front_e:
                col.add(e)
            inp = cf.createInput2()
            inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(col, b.vi("plate_w / 2 - butt_w / 2 - 0.5 mm"), False)
            try:
                cf.add(inp).name = "plate_flange_bevel"
            except Exception as e:
                b.notes.append(f"plate_flange_bevel: {str(e).splitlines()[0][:100]}")
        else:
            b.notes.append("plate_flange_bevel: edges not found")
        b.round_kinks(occ, "kink_r", "rear_kinks")

    for occ, _ in rears:
        b.joint_grade_round(occ)
        b.round_faces(occ, "hook_tip_w / 2", "butt_round", "rear_round", zc="cast_z", skip_x=("rear_split",),
                      half_max="body_width / 2 + comb_cast", chain=True)

    # rear joint (#24, Darren 2026-11-28): a printed, tapered sliding dovetail; the tail is on the rear stock, the socket
    # and seal groove are cut in the main body, the bolt goes up through the grip (r53)
    ry, rh, rw, rl = "rear_tongue_y", "rear_tongue_height", "rear_tongue_width", "rear_tongue_length"
    if P.OPTION_C:
        pass            # option C: no dovetail; the beam channel is cut by option_c.py
    elif P.OPTION_B:    # option B (Darren 2026-12-08): flipped, the main body's key slides into a socket here
        for o_, _ in rears:
            b.socket(o_, "rear", f"rear_split - {rl} - dt_tip_gap", f"{rl} + 1 mm + dt_tip_gap", True, ry, rh, rw)
            b.seal(o_, "rear", "rear_split", -1, ry, rh, rw)
    else:
        b.dovetail("rear", tuple(o for o, _ in rears), "rear_split - 1 mm", f"{rl} + 1 mm", False, ry, rh, rw)

    skin_pl = b.skin_plane("_rear")

    def rear_round_window(occ, corners_, x_lo, x_hi, y_lo, y_hi, label):
        """Round each window corner (a corner that will not take its round gets a smaller one), then round the
        window rims with strut_round so the struts are rounded bars."""
        for i, (pt, r) in enumerate(corners_):
            for rr_ in (r, f"({r}) / 2", f"({r}) / 4"):
                k = len(b.problems)
                cx, cy = b.ev(pt[0]), b.ev(pt[1])
                edges = [e for e in occ.component.bRepBodies.item(0).edges
                         if b.z_edge(e) and abs(b.z_edge(e)[0] - cx) < 0.03 and abs(b.z_edge(e)[1] - cy) < 0.03]
                if b.fillet(occ.component, [(edges, rr_)], f"{label}_corner_{i}") is not None:
                    break
                if rr_ != f"({r}) / 4":
                    del b.problems[k:]

        def not_window(e):
            m = b.mid(e)
            return not (x_lo < m.x < x_hi and y_lo < m.y < y_hi)

        b.round_faces(occ, "butt_w / 2", "strut_round", "strut_round", zc="cast_z", skip=not_window,
                         half_max="plate_w / 2", chain=True)

    for occ, kind in rears:
        tag = "" if occ is rear else "_alt"
        # harness bungees (#14, #17, #37): two 8 mm cords, 28 c-c one above the other, pass straight through
        # rounded holes from the harness side and are clamped on the back face (r62, below). r58: each butt has its
        # own cord position (bungee_x_skel ahead of the skeleton's front window, bungee_x_fork in the fork's core).
        # r62: the pass-through clamp only fits the swept fork; the hidden skeleton has no cord holes (bungee_x_skel)
        if kind == 2:
            bx, pit = ("bungee_x_fork", "bungee_pitch / 2") if kind == 2 else ("bungee_x_skel", "bungee_pitch / 2")
            by_ = "bungee_y_fork" if kind == 2 else "bungee_y_skel"
            # Darren 2026-12-09 (option B): one slot through the butt for both cords, rounded flare on both mouths
            sk = b.sketch(f"bungee_holes{tag}")
            b.stadium(sk, bx, by_, "bungee_slot_w", f"2 * {pit} + bungee_slot_w")
            b.done(sk)
            f_ = b.extrude(occ, b.profiles(sk), CUT, start=f"cast_z - mag_side * (butt_w / 2 + 1 mm)",
                           dist="mag_side * (butt_w / 2 + 3 mm)", name="bungee_holes")
            rims = {}
            for fc in f_.faces:
                for e in fc.edges:
                    if b.sharp(e):
                        rims[e.tempId] = e
            rims = list(rims.values())
            for r_ in ("bungee_flare", "bungee_flare / 2"):
                k_ = len(b.problems)
                if b.fillet(occ.component, [(rims, r_)], "bungee_hole_rims") is not None:
                    break
                if r_ != "bungee_flare / 2":
                    del b.problems[k_:]
            # r62 (Darren 2026-12-07, factory stock photo): on the back face each cord runs from its hole toward the
            # butt in an open groove, converging side by side under the clamp bar, then on past it to a round end where
            # the tail leaves. The bar sits flush in a pocket; two DIN 7984 M5 x 20 bolts pull it onto the cords into
            # captive ISO 4032 nuts in hex pockets on the harness face. Heads in counterbores, nothing proud.
            xc = f"{bx} - bcp_conv"
            xbar = f"{xc} - bcp_bar_w / 2 - 1 mm"
            xe = f"{xc} - bcp_bar_w - 1 mm - bcp_tail"
            hw_ = "bungee_hole_d / 2"
            sk = b.sketch(f"bungee_grooves{tag}", skin_pl)
            for sg in ("+", "-"):
                yh, yc = f"{by_} {sg} {pit}", f"{by_} {sg} bcp_cord_dy"
                b.poly(sk, [(bx, f"{yh} - {hw_}"), (bx, f"{yh} + {hw_}"), (xc, f"{yc} + {hw_}"), (xc, f"{yc} - {hw_}")])
                b.rect(sk, xe, xc, f"{yc} - {hw_}", f"{yc} + {hw_}")
                b.circle(sk, xc, yc, "bungee_hole_d")
                b.circle(sk, xe, yc, "bungee_hole_d")
            b.done(sk)
            zcut(occ, sk, "-1 mm", "bcp_groove_d", "bungee_grooves")
            sk = b.sketch(f"bungee_bar_pocket{tag}", skin_pl)
            stadium(sk, xbar, by_, "bcp_bar_w + 2 * fit_slide", "bcp_bar_l + 2 * fit_slide")
            b.done(sk)
            zcut(occ, sk, "-1 mm", "bcp_bar_t", "bungee_bar_pocket")
            sk = b.sketch(f"bungee_bolt_holes{tag}", skin_pl)
            for sg in ("+", "-"):
                b.circle(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "cap_screw_d")
            b.done(sk)
            zcut(occ, sk, "bcp_bar_t - 0.5 mm", "bcp_nut_z + 0.5 mm", "bungee_bolt_holes")
            sk = b.sketch(f"bungee_nut_pockets{tag}", skin_pl)
            for sg in ("+", "-"):
                hexagon(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "m5_nut_af + 2 * fit_snug")
            b.done(sk)
            zcut(occ, sk, "bcp_nut_z - fit_snug", "butt_w + 1 mm", "bungee_nut_pockets")

        if kind == 1:
            # ---- skeleton butt: one thickness (butt_w) opened by two windows. The rear window follows the butt
            # plate's curve, so the plate post is one even band; every window corner is a large round and every
            # strut edge is rounded.
            top, low = "rs_win_top", "rs_win_low_y"
            r2a, r2b = "rs_rib2_x - frame_rib / 2", "rs_rib2_x + frame_rib / 2"
            sk = b.sketch(f"butt_windows{tag}")
            w1 = [("rs_post_top_x", top), (r2a, top), O.rib_hit(r2a), ("rs_win_low_x", low), ("rs_post_low_x", low)]
            w2 = [(r2b, top), ("rs_win_front_x", top), O.rib_hit(r2b)]
            b.poly(sk, w1, arcs={4: "buttplate_curve_radius"})
            b.poly(sk, w2)
            b.done(sk)
            b.extrude(occ, b.profiles(sk), CUT, sym="2 * body_width", name="butt_windows")
            full, half_r = "win_round", "win_round / 2"
            rear_round_window(occ, ((w1[0], full), (w1[1], full), (w1[2], full), (w1[3], half_r), (w1[4], full),
                                    (w2[0], "win_round * 2 / 3"), (w2[1], "win_round * 2 / 3"), (w2[2], half_r)),
                              b.ev("rs_post_low_x") - 3, b.ev("rs_win_front_x") + 0.05,
                              b.ev(low) - 0.005, b.ev(top) + 0.005, "butt_window")
        else:
            # ---- swept fork (r58): one rounded teardrop window. Tip forward at the fork node, top edge under the
            # comb, rear edge plate_thickness ahead of the curved plate face, lower edge concentric with the arm.
            T, C1, C2 = ("fork_tip_x", "fork_tip_y"), ("fork_post_top_x", "fork_win_top"), ("fork_win_low_x", "fork_win_low_y")
            plate_c = (b.ev("-lop_heel - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4) + plate_thickness"),
                       b.ev("-buttplate_drop"))
            sk = b.sketch(f"fork_window{tag}")
            if P.OPTION_C:
                # zero-support D6 (Darren 2026-12-10): the rear stock prints upright (butt up), so the window's rear edge
                # was a ceiling. Its rear corner now points at the butt and both rear edges run at 45 degrees; the top
                # edge and the arm-concentric lower edge are the same lines as before.
                U, R, Lw = ("fork_win_u_x", "fork_win_u_y"), ("fork_rtip_x", "fork_rtip_y"), ("fork_win_l_x", "fork_win_l_y")
                b.poly(sk, [T, U, R, Lw], arcs={3: ("fork_win_r", b.away(Lw, T, fork_c))})
                b.done(sk)
                b.extrude(occ, b.profiles(sk), CUT, sym="2 * body_width", name="fork_window")
                rear_round_window(occ, ((T, "fork_tip_r"), (U, "win_round"), (R, "fork_rtip_r"), (Lw, "win_round * 2 / 3")),
                                  b.ev("fork_rtip_x") - 3, b.ev("fork_tip_x") + 0.05,
                                  b.ev("fork_win_l_y") - 0.005, b.ev("fork_win_u_y") + 0.005, "fork_window")
            else:
                b.poly(sk, [T, C1, C2], arcs={1: ("buttplate_curve_radius", b.away(C1, C2, plate_c)),
                                                 2: ("fork_win_r", b.away(C2, T, fork_c))})
                b.done(sk)
                b.extrude(occ, b.profiles(sk), CUT, sym="2 * body_width", name="fork_window")
                rear_round_window(occ, ((T, "fork_tip_r"), (C1, "win_round"), (C2, "win_round * 2 / 3")),
                                  b.ev("fork_win_low_x") - 3, b.ev("fork_tip_x") + 0.05,
                                  b.ev("fork_win_low_y") - 0.005, b.ev("fork_win_top") + 0.005, "fork_window")
            spare_rounds(b, occ)

    # prone-strap bungee tie-off: a small rounded hole side to side through the toe of the butt (both butts)
    sk = b.sketch("strap_hole")
    b.circle(sk, "strap_hole_x", "strap_hole_y", "strap_hole_d")
    b.done(sk)
    hx, hy, hr = b.ev("strap_hole_x"), b.ev("strap_hole_y"), b.ev("strap_hole_d") / 2
    for occ, _ in rears:
        b.extrude(occ, b.profiles(sk), CUT, sym="2 * body_width", name="strap_hole")
        rims = [e for e in occ.component.bRepBodies.item(0).edges if e.geometry.objectType.endswith("Circle3D")
                and abs(e.geometry.radius - hr) < 0.01 and abs(e.geometry.center.x - hx) < 0.01 and abs(e.geometry.center.y - hy) < 0.01]
        b.fillet(occ.component, [(rims, "strap_hole_round")], "strap_hole_round")

    # rear joint bolt (r53): up from the grip base through the tail into a nut in the main body
    if not (P.OPTION_B or P.OPTION_C):  # option B: no tail here, the grip bolt stays in the main body; C: no grip bolt
        b.drill("rjg_hole", "rjg_tip_y + 1 mm", "rjg_x", "hole_d_bolt", "rjg_tip_y + 2 mm - (grip_top_y - grip_length)",
                tuple(o for o, _ in rears))


def spare_rounds(b, butt):
    """Spare rounds (Darren 2026-12-04, r58; were six in the underside, #11, #20, then on the main body's marking side
    in r56/r57): one horizontal row of round_count .22 LR bores in the swept-fork butt's comb, on the side away from
    the cheek (round_side). Every bore leans round_tilt going in (-X, toward the butt plate here), so a round settles
    into it when the rifle is carried muzzle up. Snug bore with a rim lip at the mouth that grips the case."""
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    side = 1 if b.pv("round_side") > 0 else -1
    t = b.evu("round_tilt", "deg")
    d = (-math.sin(t), 0.0, -side * math.cos(t))                     # bore axis, going in
    pl = None
    for sgn in (1, -1):
        inp = b.home.constructionPlanes.createInput()
        inp.setByAngle(b.home.yConstructionAxis, b.vi(f"{sgn} * round_tilt"), b.home.xYConstructionPlane)
        pl = b.home.constructionPlanes.add(inp)
        n = pl.geometry.normal
        if abs(n.x * d[0] + n.y * d[1] + n.z * d[2]) > 0.999:
            break
        pl.deleteMe()
        pl = None
    if pl is None:
        raise RuntimeError("spare_rounds: no construction plane square to the bore axis")
    pl.name = "round_axis_plane"
    cands = {"0": 0.0, "1": 1.0, "-1": -1.0, "cos(round_tilt)": math.cos(t), "-cos(round_tilt)": -math.cos(t),
             "sin(round_tilt)": math.sin(t), "-sin(round_tilt)": -math.sin(t)}

    def sym(v):
        for k_, c in cands.items():
            if abs(v - c) < 1e-6:
                return k_
        raise RuntimeError(f"spare_rounds: coefficient {v} is not a tilt term")

    def lin(coef, x, y, z):
        terms = [f"({c}) * ({e})" for c, e in zip(coef, (x, y, z)) if c != "0"]
        return " + ".join(terms) or "0 mm"

    zs = f"cast_z + {side} * butt_w / 2"
    P = adsk.core.Point3D.create
    n_rounds = round(b.pv("round_count"))
    yc = "round_y0"
    lip_end = "round_lip_h + round_bore_d / 2 * tan(round_tilt)"     # a full lip ring even on the slant's deep side
    for r in range(n_rounds):
        # one sketch per bore: along the row each mouth centre sits at a different depth along the slanted axis
        xm = f"round_x0 - {r} * round_pitch"
        sk = b.sketch(f"round_bore_{r + 1}", pl)
        o = sk.modelToSketchSpace(P(0, 0, 0))
        if abs(o.x) > 1e-6 or abs(o.y) > 1e-6:
            raise RuntimeError("spare_rounds: sketch origin is off the model origin")
        ex = [sk.modelToSketchSpace(P(*v)) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
        cu, cv = [sym(e.x) for e in ex], [sym(e.y) for e in ex]
        nv = sk.xDirection.crossProduct(sk.yDirection)
        cn = [sym(nv.x), sym(nv.y), sym(nv.z)]
        k = 1 if nv.x * d[0] + nv.y * d[1] + nv.z * d[2] > 0 else -1
        h = lin(cn, xm, yc, zs)
        b.circle(sk, lin(cu, xm, yc, zs), lin(cv, xm, yc, zs), "round_lip_d")
        b.circle(sk, lin(cu, xm, yc, zs), lin(cv, xm, yc, zs), "round_bore_d")
        b.done(sk)
        a_lip = math.pi * (b.ev("round_lip_d") / 2) ** 2
        lips = [pr for pr in b.profiles(sk) if abs(pr.areaProperties().area - a_lip) < 1e-4]
        if len(lips) != 1 or sk.profiles.count != 2:
            raise RuntimeError(f"spare_rounds: {sk.profiles.count} profiles, {len(lips)} lip discs")
        # mouth: lip_d from 3 mm outside the side face to lip_end
        b.extrude(butt, lips, CUT, start=f"({h}) + ({-3 * k} mm)", dist=f"{k} * ({lip_end} + 3 mm)",
                     name=f"round_mouth_{r + 1}")
        # bore: round_bore_d from lip_end to round_depth
        b.extrude(butt, b.profiles(sk), CUT, start=f"({h}) + {k} * ({lip_end})",
                     dist=f"{k} * (round_depth - ({lip_end}))", name=f"round_bore_{r + 1}")
