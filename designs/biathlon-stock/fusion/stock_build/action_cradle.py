"""Action cradle: everything that depends on the action type, in one component (README §11). It fills the main
body's pocket of fixed section (cradle_w wide, down to cradle_y) and is joined to the main body for printing
(FUSE_ACTION). Receiver bed, the inlet openings (magazine well, trigger pocket and nose, bolt notch), the safety-lever
notch, the cross-key seat, the bedding pillar bores, the locating pin and the rear joint nut pocket. Sizes are the
act_* parameters, filled from the action preset (stock_params.ACTIONS)."""

import adsk.core
import adsk.fusion

from . import params as P

NAME = "action_cradle"
OWNS = ("action",)
DEPENDS = ()


def build(b):
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    xz_sketch, up, through, drill = b.xz_sketch, b.up, b.through, b.drill
    fd = "-forend_depth"
    act = b.occs["action"]
    comps = (act,)
    sk = b.sketch("cradle_block")
    b.rect(sk, "action_rear", "action_front", "cradle_y", "stock_top_y")
    b.done(sk)
    b.extrude(act, sk.profiles.item(0), NEW, sym="cradle_w", name="cradle_block")

    sk = b.yz_sketch("receiver_bed", "action_rear")      # half-round bed with straight walls above the bore
    b.poly(sk, [("-act_bed_r", "5 mm"), ("-act_bed_r", "0 mm"), ("act_bed_r", "0 mm"), ("act_bed_r", "5 mm")],
              arcs={1: "act_bed_r"})
    b.done(sk)
    b.extrude(act, sk.profiles.item(0), CUT, dist="action_front - action_rear", name="receiver_bed")

    # 1827 F layout, muzzle to butt: receiver front step (action_front), front mounting bolt, locating pin,
    # magazine well, steel cross key, rear mounting bolt, deeper trigger pocket (the same openings run through the
    # main body, main_body.py)
    through("mag_well", "mag_well_x0 - fit_slide", "mag_well_x1 + fit_slide", f"{fd} - 1 mm", "0 mm",
            "mag_well_width + 2 * fit_slide", comps, corners=True)
    through("trigger_pocket", "act_trig_x0", "act_trig_x1", "-act_trig_depth", "0 mm", "act_trig_w", comps,
            corners="pocket_r + (act_trig_w - trigger_slot_width) / 2", off="bolt_dir * act_trig_off")     # concentric with the opening's corners
    through("trigger_nose", "act_trig_nose_x0", "act_trig_x0 + pocket_r", "-(act_bed_r + act_trig_nose_drop)", "0 mm",
            "act_trig_nose_w", comps, corners=True)        # narrow rear nose of the trigger pocket (scan r47)
    # cradle fit 2026-11-29: like the factory stock, the bolt side stays open from the notch all the way back past
    # the action's rear, so the bolt's rear end and the thumb pass when closing the bolt
    through("bolt_notch", "action_rear - 1 mm", "bolt_notch_x + bolt_notch_length / 2",
            "-bolt_notch_depth", "sight_line_above_bore + 60 mm", None, comps, dist="bolt_dir * body_width")
    if b.ev("act_bolt_step_len") > 0.01:     # deeper step at the rear of the notch, for the handle's lever
        through("bolt_step", "bolt_notch_x - bolt_notch_length / 2", "bolt_notch_x - bolt_notch_length / 2 + act_bolt_step_len",
                "-act_bolt_step_depth", "sight_line_above_bore + 60 mm", None, comps, dist="bolt_dir * body_width")
    # safety-lever notch (#35): a pocket in the cradle's inner side wall at the safety lever, from the wall top down
    # past the bed line, so the lever and the hook that links it under the action clear. The action opening is unchanged.
    through("safety_notch", "safety_x - safety_len / 2", "safety_x + safety_len / 2", "-safety_drop",
            "sight_line_above_bore + 60 mm", None, (act,), start="safety_side * (act_bed_r - 1 mm)",
            dist="safety_side * (safety_d + 1 mm)", corners="2 mm")
    # r51 (Darren 2026-11-30): round the sharp vertical corners where the bolt notch's front end meets the walls.
    # One edge at a time, largest radius that fits (the outer skin beside the safety notch is thin).
    xn = b.ev("bolt_notch_x + bolt_notch_length / 2")
    bd = 1 if b.ev("bolt_dir * 1 mm") > 0 else -1

    def notch_front_edges(occ):
        out = []
        for e in occ.component.bRepBodies.item(0).edges:
            g = e.geometry
            if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or not b.sharp(e):
                continue
            a, c = g.startPoint, g.endPoint
            if (abs(a.x - xn) < 1e-3 and abs(c.x - xn) < 1e-3 and abs(a.z - c.z) < 1e-4 and abs(a.y - c.y) > 0.05
                    and a.z * bd > 0.01):
                out.append(e)
        return out
    for occ in (act,):      # cradle only: rounding the main body's 4 mm wall end there removed the whole wall
        done = set()
        for _ in range(8):
            todo = [e for e in notch_front_edges(occ) if round(e.geometry.startPoint.z, 3) not in done]
            if not todo:
                break
            key = round(todo[0].geometry.startPoint.z, 3)
            for r_ in ("3 mm", "1.5 mm", "0.6 mm"):
                k_ = len(b.problems)
                e_ = [e for e in notch_front_edges(occ) if round(e.geometry.startPoint.z, 3) == key][:1]
                if e_ and b.fillet(occ.component, [(e_, r_)], f"notch_front_round_{occ.component.name}") is not None:
                    if r_ != "3 mm":
                        b.notes.append(f"notch_front_round {occ.component.name} z={key}: {r_}")
                    break
                del b.problems[k_:]
            else:
                b.notes.append(f"notch_front_round {occ.component.name} z={key}: left sharp")
            done.add(key)
    # recoil abutment (#8, #21): the steel cross key (20.0 across x 5.41 along the bore, rounded ends) stands 4 mm
    # proud of the curved bed; its seat is a round-ended slot under the bed
    sk, fx, down = xz_sketch("cross_key_seat", "-act_bed_r - act_key_d")
    kx0, kx1, kz = "act_key_x - fit_slide", "act_key_x + act_key_w + fit_slide", "act_key_len / 2 + fit_slide"
    b.rect(sk, fx(kx0), fx(kx1), sk._fz(f"-({kz})"), sk._fz(kz))
    b.done(sk)
    f_key = b.extrude(act, sk.profiles.item(0), CUT, dist=up(down, "act_key_d + 6 mm"), name="cross_key_seat")
    b.fillet_y_edges(act, f_key, "(act_key_w + 2 * fit_slide) / 2 - 0.05 mm", "cross_key_ends")


    # mounting bolts (#7, #12, #26): the aluminium bedding pillars run from the bed down through the cradle
    drill("front_pillar_bore", "0 mm", "act_screw_front_x", "act_pillar_bore_d", "ibu_depth_max", comps)
    drill("rear_pillar_bore", "0 mm", "act_screw_rear_x", "act_pillar_bore_d", "ibu_depth_max", comps)
    drill("locating_pin", "-act_bed_r + 1 mm", "act_pin_x", "act_pin_d", "7 mm", comps)

    if P.OPTION_C:
        return      # option C: no grip bolt, so no nut pocket through the cradle floor
    # rear joint bolt (r53): its nut drops in from the action inlet through the cradle floor
    sk, fx, down = xz_sketch("rjg_nut_pocket", "rjg_nut_y0")
    b.hex_y(sk, fx, "rjg_x", "nut_slot_af")
    b.done(sk)
    b.extrude(act, sk.profiles.item(0), CUT, dist=up(down, "stock_top_y - rjg_nut_y0 + 1 mm"), name="rjg_nut_pocket")
