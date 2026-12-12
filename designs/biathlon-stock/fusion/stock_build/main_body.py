"""Main body: the action, grip and wrist section between the two joints. Extruded from the skeleton's middle region,
faceted belly and side rounds, then the pockets that the separate components plug into (action cradle pocket, the
lower unit's pocket is cut by the assembly stage), the inlet openings that run through it (magazine well, trigger
pocket and slot, bolt notch), the bedding pillar bores and counterbores, the barrel channel, both dovetail sockets
with their seal grooves, the flutes and both joint bolts' holes, recesses and nut pockets. The marking is its own
stage (marking.py)."""

import adsk.core
import adsk.fusion

from . import outline as O
from . import params as P
from . import skeleton

NAME = "main_body"
OWNS = ("main",)
DEPENDS = ("skeleton",)


def build(b):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    main = b.occs["main"]
    comps = (main,)
    fd = O.FD
    body, through, drill = b.body, b.through, b.drill
    b.extrude(main, skeleton.regions(b)[1], NEW, sym="body_width", name="main_blank")
    if P.OPTION_C:
        # option C: the rear joint face is behind the wrist heel, so the heel's sweep into the butt underside is on the
        # main body (the rear stock rounds it otherwise)
        if P.BUTT_TYPE == 2:
            # swept fork: behind the heel the underside follows the fork's core line (the shared outline runs to the
            # hook root instead), so the main body meets the rear stock flush at the joint face
            yl = lambda x: f"wrist_heel_y + (({x}) - wrist_heel_x) * (fork_core_y - wrist_heel_y) / (fork_core_x - wrist_heel_x)"
            xr = "rear_split - 2 mm"
            sk = b.sketch("main_heel_core")
            b.poly(sk, [("wrist_heel_x", "wrist_heel_y"), (xr, yl(xr)), (xr, f"{yl(xr)} - 20 mm")])
            b.done(sk)
            b.extrude(main, sk.profiles.item(0), CUT, sym="body_width + 2 mm", name="main_heel_core")
        b.corners(main, [(*O.outline_points()[17], "wrist_heel_r")], "main_wrist")
    # ---- faceted belly under the forend, then the side rounds
    b.belly(main, "main")
    b.round_faces(main, "body_width / 2", "body_round", "main_round", facets=True, skip_x=("rear_split", "front_split"))

    # the action cradle (action_cradle.py) fills a pocket of fixed section: cradle_w wide, down to cradle_y
    sk = b.sketch("cradle_pocket")
    b.rect(sk, "action_rear", "action_front", "cradle_y", "sight_line_above_bore + 60 mm")
    b.done(sk)
    b.extrude(main, sk.profiles.item(0), CUT, sym="cradle_w", name="cradle_pocket")

    # 1827 F layout, muzzle to butt: receiver front step (action_front), front mounting bolt, locating pin,
    # magazine well, steel cross key, rear mounting bolt, deeper trigger pocket. The same openings run through the
    # cradle (action_cradle.py); the trigger slot also runs through the lower unit (lower_unit.py).
    through("mag_well", "mag_well_x0 - fit_slide", "mag_well_x1 + fit_slide", f"{fd} - 1 mm", "0 mm",
            "mag_well_width + 2 * fit_slide", comps, corners=True)
    through("trigger_pocket", "act_trig_x0", "act_trig_x1", "-act_trig_depth", "0 mm", "act_trig_w", comps,
            corners="pocket_r + (act_trig_w - trigger_slot_width) / 2", off="bolt_dir * act_trig_off")     # concentric with the opening's corners
    through("trigger_nose", "act_trig_nose_x0", "act_trig_x0 + pocket_r", "-(act_bed_r + act_trig_nose_drop)", "0 mm",
            "act_trig_nose_w", comps, corners=True)        # narrow rear nose of the trigger pocket (scan r47)
    through("trigger_slot", "trigger_slot_x0", "trigger_slot_x1", "finger_hole_y1 - 1 mm", "-act_trig_depth + 1 mm",
            "trigger_slot_width", comps, corners=True)
    # cradle fit 2026-11-29: like the factory stock, the bolt side stays open from the notch all the way back past
    # the action's rear, so the bolt's rear end and the thumb pass when closing the bolt
    through("bolt_notch", "action_rear - 1 mm", "bolt_notch_x + bolt_notch_length / 2",
            "-bolt_notch_depth", "sight_line_above_bore + 60 mm", None, comps, dist="bolt_dir * body_width")
    if b.ev("act_bolt_step_len") > 0.01:     # deeper step at the rear of the notch, for the handle's lever
        through("bolt_step", "bolt_notch_x - bolt_notch_length / 2", "bolt_notch_x - bolt_notch_length / 2 + act_bolt_step_len",
                "-act_bolt_step_depth", "sight_line_above_bore + 60 mm", None, comps, dist="bolt_dir * body_width")

    # mounting bolts (#7, #12, #26): DIN 7984 M6 x 25 in aluminium bedding pillars from the bed down to the head seat,
    # act_cbore up from the underside (head on the pillar, metal to metal). The front pillar breaks about 0.5 mm into
    # the magazine well's front wall, as on Darren's factory stock.
    drill("front_pillar_bore", "0 mm", "act_screw_front_x", "act_pillar_bore_d", "ibu_depth_max", comps)
    drill("rear_pillar_bore", "0 mm", "act_screw_rear_x", "act_pillar_bore_d", "ibu_depth_max", comps)
    for nm, x in (("front", "act_screw_front_x"), ("rear", "act_screw_rear_x")):
        drill(f"{nm}_screw_counterbore", f"{fd} + act_cbore", x, "act_cbore_d", "act_cbore + 2 mm", comps)
    # flared magazine entry: a 45 degree funnel round the bottom of the well
    yb, x0, x1 = b.ev(fd), b.ev("mag_well_x0 - fit_slide") - 0.01, b.ev("mag_well_x1 + fit_slide") + 0.01
    zw = b.ev("mag_well_width / 2 + fit_slide") + 0.01
    rim = adsk.core.ObjectCollection.create()
    for e in body("main").edges:
        bb = e.boundingBox
        if (abs(bb.minPoint.y - yb) < 1e-3 and abs(bb.maxPoint.y - yb) < 1e-3 and bb.minPoint.x > x0 and bb.maxPoint.x < x1
                and bb.minPoint.z > -zw and bb.maxPoint.z < zw):
            rim.add(e)
    if rim.count:
        cf = main.component.features.chamferFeatures
        inp = cf.createInput2()
        inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(rim, b.vi("mag_flare"), True)
        try:
            cf.add(inp).name = "mag_well_flare"
        except Exception as e:
            b.problems.append(f"mag_well_flare: {str(e).splitlines()[0][:120]}")
    else:
        b.problems.append("mag_well_flare: rim not found")
    # #23: round the cusps where the front bolt counterbore breaks into the magazine well and its flare. The head
    # seat (the counterbore's top) keeps its square edge.
    cx0 = b.ev("act_screw_front_x - act_cbore_d / 2") - 0.05
    cx1 = b.ev("mag_well_x1 + fit_slide + mag_flare") + 0.05
    cz = b.ev("act_cbore_d / 2") + 0.05
    cy0, cy1 = b.ev(fd) - 0.05, b.ev(f"{fd} + act_cbore") - 0.03
    cusp = [e for e in body("main").edges
            if b.sharp(e) and e.boundingBox.minPoint.x > cx0 and e.boundingBox.maxPoint.x < cx1
            and abs(e.boundingBox.minPoint.z) < cz and abs(e.boundingBox.maxPoint.z) < cz
            and e.boundingBox.minPoint.y > cy0 and e.boundingBox.maxPoint.y < cy1
            and not e.geometry.objectType.endswith("Circle3D")]
    for r_ in ("cusp_r", "cusp_r / 2", "cusp_r / 4"):
        k_ = len(b.problems)
        if b.fillet(main.component, [(cusp, r_)], "front_cbore_cusps") is not None:
            if r_ != "cusp_r":
                b.notes.append(f"front_cbore_cusps took {r_} only")
            break
        del b.problems[k_:]
        cusp = [e for e in body("main").edges
                if b.sharp(e) and e.boundingBox.minPoint.x > cx0 and e.boundingBox.maxPoint.x < cx1
                and abs(e.boundingBox.minPoint.z) < cz and abs(e.boundingBox.maxPoint.z) < cz
                and e.boundingBox.minPoint.y > cy0 and e.boundingBox.maxPoint.y < cy1
                and not e.geometry.objectType.endswith("Circle3D")]
    else:
        b.notes.append(f"front_cbore_cusps: not rounded ({len(cusp)} edges)")
    if b.ev("act_rel_len") > 0.01:
        sk = b.sketch("release_scoop")
        b.poly(sk, [("mag_well_x0 - fit_slide", fd), ("mag_well_x0 - fit_slide - act_rel_len", fd)], arcs={0: "rel_scoop_r"})
        b.done(sk)
        b.extrude(main, sk.profiles.item(0), CUT, sym="mag_well_width + 2 * fit_slide + 2 * mag_flare", name="release_scoop")

    sk = b.yz_sketch("barrel_channel", "action_front")   # half-round, like the receiver bed
    b.poly(sk, [("-barrel_r", "5 mm"), ("-barrel_r", "0 mm"), ("barrel_r", "0 mm"), ("barrel_r", "5 mm")],
           arcs={1: "barrel_r"})
    b.done(sk)
    b.extrude(main, sk.profiles.item(0), CUT, dist="forend_tip + tip_round - action_front", name="barrel_channel")

    # ---- joints (#24, Darren 2026-11-28): a printed, tapered sliding dovetail at each joint carries the load. The
    # tail (on the rear stock / forestock) has 60 degree flanks, is wide at its base and narrows 1:20 along its
    # length, so it wedges tight as the joint bolt pulls it home. A 2 mm EPDM cord in a groove round the tail seals
    # the joint face. One fixed joint size: the stock length changes by reprinting the rear stock.
    fy, fh, fw, fl = "front_tongue_y", "front_tongue_height", "front_tongue_width", "front_tongue_length"
    ry, rh, rw, rl = "rear_tongue_y", "rear_tongue_height", "rear_tongue_width", "rear_tongue_length"
    if P.OPTION_C:
        pass    # option C: no dovetails; the beams' channels are cut by option_c.py after the parts are fused
    elif P.OPTION_B:
        # option B (Darren 2026-12-08): flipped joints, both short keys come out of the main body; the sockets and seal
        # grooves are in the rear stock and forestock. Each key narrows toward its tip.
        b.dovetail("rear", (main,), f"rear_split - {rl}", f"{rl} + 1 mm", True, ry, rh, rw)
        b.dovetail("front", (main,), "front_split - 1 mm", f"{fl} + 1 mm", False, fy, fh, fw)
    else:
        # rear joint: the rear stock's tail (rear_stock.py) into the main body
        b.socket(main, "rear", "rear_split - 1 mm", f"{rl} + 1 mm + dt_tip_gap", False, ry, rh, rw)
        b.seal(main, "rear", "rear_split", 1, ry, rh, rw)
        # front joint: the forestock's tail (forestock.py) into the main body
        b.socket(main, "front", f"front_split - {fl} - dt_tip_gap", f"{fl} + 1 mm + dt_tip_gap", True, fy, fh, fw)
        b.seal(main, "front", "front_split", -1, fy, fh, fw)

    # flutes: shallow recesses on both sides of the main body, on the line of the spare-mag slots. They stop
    # short of the IBU marking surface. The forestock's harness side is plain (Darren 2026-11-24: no indents).
    # Option C: none on the main body (Darren 2026-12-09: remove them from both sides)
    if not P.OPTION_C:
        sk = b.sketch("body_flute")
        b.rect(sk, "flute_x0", "flute_x1", "mag_holder_top - mag_slot_h", "mag_holder_top")
        b.done(sk)
        for nm, start in (("p", "body_width / 2 - flute_d"), ("n", "-(body_width / 2) - 1 mm")):
            fl_ = b.extrude(main, sk.profiles.item(0), CUT, start=start, dist="flute_d + 1 mm", name=f"body_flute_{nm}")
            b.fillet_z_edges(main, fl_, "mag_slot_r", f"body_flute_corners_{nm}")

    if P.OPTION_C:
        _grip_scallop(b, main)

    if P.OPTION_C:
        return      # option C: no joint bolts (the forestock and rear stock are screwed to the beams)
    # ---- front joint bolt (r53): up from the main body's underside, head on the tail, nut from the barrel channel
    drill("fjv_hole", "fjv_tip_y + 1 mm", "fjv_x", "hole_d_bolt", "fjv_tip_y + 1 mm - fjv_tail_y + 1 mm", comps)
    if not P.OPTION_B:      # option B: the bolt goes up through the forestock into the main body's key
        drill("fjv_recess", "fjv_tail_y + 1.5 mm", "fjv_x", "rj_cbore_d", "fjv_tail_y + forend_depth + 2.5 mm", comps)
        sk, fx, down = b.xz_sketch("fjv_nut_pocket", "fjv_nut_y0")
        b.hex_y(sk, fx, "fjv_x", "nut_slot_af")
        b.done(sk)
        b.extrude(main, sk.profiles.item(0), CUT, dist=b.up(down, "-barrel_r - fjv_nut_y0 + 2 mm"), name="fjv_nut_pocket")

    # ---- rear joint bolt (r53): straight up from the grip base through the tail into a nut above it. The hex nut
    # pocket (flats along X, so it cannot turn) runs from the nut seat up through the cradle floor: the nut drops in
    # from the action inlet and the receiver sits over it.
    drill("rjg_hole", "rjg_tip_y + 1 mm", "rjg_x", "hole_d_bolt", "rjg_tip_y + 2 mm - (grip_top_y - grip_length)", comps)
    drill("rjg_pillar_bore", "rjg_pillar_top", "rjg_x", "act_pillar_bore_d", "rjg_pillar_len + 0.5 mm", comps)
    sk, fx, down = b.xz_sketch("rjg_nut_pocket", "rjg_nut_y0")
    b.hex_y(sk, fx, "rjg_x", "nut_slot_af")
    b.done(sk)
    b.extrude(main, sk.profiles.item(0), CUT, dist=b.up(down, "stock_top_y - rjg_nut_y0 + 1 mm"), name="rjg_nut_pocket")


def _grip_scallop(b, main):
    """Grip scallop (Darren 2026-12-09): a concave cylindrical cut on each flank, X grip_sc_x0..grip_sc_x1, between
    grip_sc_top and grip_sc_bot, grip_sc_d deep at its middle; its two end walls are rounded into the flank."""
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    ymid = "(grip_sc_top + grip_sc_bot) / 2"
    for nm, side in (("p", 1), ("n", -1)):
        # yz sketch: sketch x = -Z, so the +Z flank is at sketch x = -body_width / 2
        sx = "-" if side > 0 else ""
        edge = f"{sx}(body_width / 2)"
        out = f"{sx}(body_width / 2 + 2 mm)"
        sk = b.yz_sketch(f"grip_scallop_{nm}", "grip_sc_x0")
        a, c = (edge, "grip_sc_top"), (edge, "grip_sc_bot")
        way = b.away(a, c, (b.ev(out), b.ev(ymid)))
        b.poly(sk, [a, c, (out, "grip_sc_bot"), (out, "grip_sc_top")], arcs={0: ("grip_sc_r", way)})
        b.done(sk)
        f = b.extrude(main, sk.profiles.item(0), CUT, dist="grip_sc_x1 - grip_sc_x0", name=f"grip_scallop_{nm}")
        ends = {}
        for fc in f.faces:
            g = fc.geometry
            if isinstance(g, adsk.core.Plane) and abs(g.normal.x) > 0.99:
                for e in fc.edges:
                    if b.sharp(e):
                        ends[e.tempId] = e
        b.fillet(main.component, [(list(ends.values()), "grip_sc_end_r")], f"grip_scallop_ends_{nm}")
