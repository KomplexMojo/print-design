"""Action and barrel templates (template phase 1, 2026-12-12).

Darren 2026-12-12: each action/barrel gets a template. The main body and forestock are generic solids with no action
cavities; the template sets the action into them and cuts what that action needs (bed, trigger pocket, magazine well,
bolt notch and travel, safety, bedding bolts, recoil key, barrel channel). Another action is another template, not a
redesign. The rear stock never sees the action.

A template owns three things:
    cutters      every cavity it cuts, each carrying its own rounds (cut_main_body, cradle, cut_barrel,
                 cut_lower_unit, notch_sweep)
    anchors      named points other parts hang off (bedding bolts, recoil key, magazine well, trigger, safety,
                 bolt notch, action and barrel ends): anchors()
    keep_solid   zones that must stay solid stock round the action (bed walls, washer shoulders, key seat, trigger
                 ledge): keep_solid(); test_action_template.py checks them on the built main body
and makes the quick-print FIT CRADLE from the same cutters (fit_cradle()): the thinnest shell that holds the action
and the front of the barrel, so the trigger, magazine well, bolt and safety can be checked without printing the main
body. Printed pins seat in the bedding bolt holes and a printed bar stands where the steel recoil key goes.

Phase 1 moves the measured 1827F code here unchanged, so b1 and the oc8 as-built geometry do not move. Every value
still comes from the ACTIONS preset in stock_params.py (act_*, mag_well_*, trigger_slot_*, bolt_notch_*, safety_*).
"""

from __future__ import annotations

import math

import build123d as bd
from build123d import Pos

import kernel as K
from kernel import box, cyl_y, face_yz_sketch, one, prism_x


class Anschutz1827F:
    """Family 1: round receiver in a half-round bed, two vertical bedding bolts from below, steel cross key, magazine
    well through the stock, trigger group in an off-centre pocket, Fortner bolt handle notch on the bolt side."""

    key = "anschutz_1827f"
    label = "Anschütz 1827 F / 1825 Fortner"
    measured = True

    def __init__(self, p):
        self.p = p

    # -------------------------------------------------------------------------------------------- anchors
    def anchors(self) -> dict:
        """Named points (X along the bore, Y up from the bore, Z to the right) the rest of the stock hangs off."""
        p = self.p
        fd = -p.forend_depth
        return {
            "action_rear": (p.action_rear, 0.0, 0.0),
            "action_front": (p.action_front, 0.0, 0.0),
            "bed_floor": (p.action_rear, -p.act_bed_r, 0.0),
            "bedding_bolt_front": (p.act_screw_front_x, -p.act_bed_r, 0.0),
            "bedding_bolt_rear": (p.act_screw_rear_x, -p.act_bed_r, 0.0),
            "washer_seat_front": (p.act_screw_front_x, fd + p.act_cbore, 0.0),
            "washer_seat_rear": (p.act_screw_rear_x, fd + p.act_cbore, 0.0),
            "recoil_key": (p.act_key_x + p.act_key_w / 2, -p.act_bed_r, 0.0),
            "locating_pin": (p.act_pin_x, -p.act_bed_r, 0.0),
            "mag_well_rear": (p.mag_well_x0, fd, 0.0),
            "mag_well_front": (p.mag_well_x1, fd, 0.0),
            "mag_release": (p.mag_well_x0 + p.act_rel_zone / 2, fd, 0.0),
            "trigger_blade": (0.0, -p.act_trig_depth, 0.0),
            "trigger_slot_rear": (p.trigger_slot_x0, -p.act_trig_depth, 0.0),
            "trigger_slot_front": (p.trigger_slot_x1, -p.act_trig_depth, 0.0),
            "safety": (p.safety_x, -p.act_bed_r, p.safety_side * p.act_bed_r),
            "bolt_notch_front": (p.bolt_notch_x + p.bolt_notch_length / 2, -p.bolt_notch_depth, p.bolt_dir * p.act_bed_r),
            "bolt_travel_end": (p.action_rear - p.act_bolt_travel, 0.0, 0.0),
            "barrel_channel_start": (p.action_front, -p.barrel_r, 0.0),
            # phase 2: the points the generic parts hang off, from the preset's anc_* rows (stock_params.ACTIONS)
            "trigger_opening_front": (p.anc_trig_open_front_x, fd, 0.0),
            "mag_drop": (p.anc_mag_drop_x, fd, 0.0),
            "spare_mags": (p.anc_spare_mags_x, 0.0, 0.0),
        }

    # -------------------------------------------------------------------------------------------- keep-solid zones
    def keep_solid(self) -> list[tuple[str, bd.Solid]]:
        """Zones of stock the action needs solid round it, less the template's own cavities. Nothing else may cut
        into them (beams, screws, marking, windows)."""
        p = self.p
        r, fd = p.act_bed_r, -p.forend_depth
        zones = []
        # bed walls beside the receiver, bed line to the stock top, over the cradle length: on the bolt side from
        # the bolt notch's S-curve on, on the other side from the end of the wrist's S-curve (bolt and thumb room)
        rows = getattr(p, "rows", {})
        x_wrist = p.action_rear + (p.wrist_sweep if "wrist_sweep" in rows else 0)
        x_notch = p.bolt_notch_x + p.bolt_notch_length / 2 + (p.notch_sweep if "notch_sweep" in rows else 0)
        for nm, sg in (("bed_wall_right", 1), ("bed_wall_left", -1)):
            z0, z1 = sg * (r + 0.2), sg * (p.cradle_w / 2 - 0.2)
            xs = max(x_wrist, x_notch) if sg == p.bolt_dir else x_wrist
            zones.append((nm, box(xs + 1, p.action_front - 1, -r, p.stock_top_y - 0.2, min(z0, z1), max(z0, z1))))
        # washer shoulders: the printed ring the washer bears on, round each pillar
        for nm, x in (("washer_shoulder_front", p.act_screw_front_x), ("washer_shoulder_rear", p.act_screw_rear_x)):
            y = fd + p.act_cbore
            ring = K.cut(cyl_y(x, 0, p.act_washer_d, y + 2, 2), cyl_y(x, 0, p.act_pillar_bore_d + 0.2, y + 3, 4))
            zones.append((nm, ring))
        # recoil key seat: 2 mm of stock round the key slot, under the bed
        kx0, kx1 = p.act_key_x - p.fit_slide - 2, p.act_key_x + p.act_key_w + p.fit_slide + 2
        kz = p.act_key_len / 2 + p.fit_slide + 2
        seat = box(kx0, kx1, -r - p.act_key_d - 2, -r - 0.5, -kz, kz)
        zones.append(("key_seat", K.cut(seat, box(kx0 + 2, kx1 - 2, -r - p.act_key_d, 0, -kz + 2, kz - 2))))   # less the key slot
        # trigger ledge: 1.5 mm under the trigger pocket floor, round the trigger slot
        off = p.bolt_dir * p.act_trig_off
        zones.append(("trigger_ledge", box(p.act_trig_x0 + 1, p.act_trig_x1 - 1, -p.act_trig_depth - 1.5, -p.act_trig_depth - 0.1,
                                           off - p.act_trig_w / 2 + 1, off + p.act_trig_w / 2 - 1)))
        out = []
        cav = self.cavities()
        for nm, z in zones:
            for c in cav:
                z = K.cut(z, c)
            out.append((nm, z))
        return out

    # -------------------------------------------------------------------------------------------- trigger slot
    def slot_prism(self, y0, y1, x0=None):
        """The trigger slot's plan outline (Darren card A, 2026-12-13) between y0 and y1: trigger_slot_width wide,
        centred act_trig_slot_off toward the bolt side (on the off-centre pocket), front corners act_trig_slot_front_r
        (a full round for the housing's round front lug), rear corners pocket_r. x0 cuts it short at the rear (square)."""
        p = self.p
        w = p.trigger_slot_width
        zc = p.bolt_dir * p.act_trig_slot_off
        xa = p.trigger_slot_x0 if x0 is None else x0
        b = box(xa, p.trigger_slot_x1, y0, y1, zc - w / 2, zc + w / 2)
        rf = min(p.act_trig_slot_front_r, w / 2 - 0.02)
        front = [e for e in b.edges() if K.along(e, "y") and abs(K.mid(e).X - p.trigger_slot_x1) < 1e-3]
        b = b.fillet(rf, front)
        if x0 is None:
            rear = [e for e in b.edges() if K.along(e, "y") and abs(K.mid(e).X - xa) < 1e-3 and K.is_line(e)]
            b = b.fillet(min(p.pocket_r, w / 2 - 0.02), rear)
        return b

    def slot_cutter(self, y_thru):
        """The trigger slot: down to y_thru (into the guard opening, or out through the fit cradle's floor) from
        trig_thru_x0 forward; behind that a blind recess act_trig_hang below the ledge, hidden in the grip top."""
        p = self.p
        top = -p.act_trig_depth + 1
        if p.trig_thru_x0 <= p.trigger_slot_x0 + 1e-3:
            return self.slot_prism(y_thru, top)
        rec = self.slot_prism(-p.act_trig_depth - p.act_trig_hang, top)
        return K.fuse(rec, self.slot_prism(y_thru, top, x0=p.trig_thru_x0) & self.slot_prism(y_thru - 1, top + 1))

    def cavities(self) -> list:
        """The template's cavities as plain prisms (no rounds), for the keep-solid zones and the fit cradle."""
        p = self.p
        fd, r = -p.forend_depth, p.act_bed_r
        bed = face_yz_sketch([(-r, 5), (-r, 0), (r, 0), (r, 5)], {1: r})
        out = [prism_x(bed, p.action_rear, p.action_front - p.action_rear)]
        w = p.mag_well_width + 2 * p.fit_slide
        out.append(box(p.mag_well_x0 - p.fit_slide, p.mag_well_x1 + p.fit_slide, fd - 1, 0, -w / 2, w / 2))
        off = p.bolt_dir * p.act_trig_off
        out.append(box(p.act_trig_x0, p.act_trig_x1, -p.act_trig_depth, 0, off - p.act_trig_w / 2, off + p.act_trig_w / 2))
        out.append(box(p.act_trig_nose_x0, p.act_trig_x0 + p.pocket_r, -(p.act_bed_r + p.act_trig_nose_drop), 0,
                       -p.act_trig_nose_w / 2, p.act_trig_nose_w / 2))
        out.append(self.slot_cutter(fd - 1))
        zb = p.bolt_dir * p.body_width
        out.append(box(p.action_rear - 1, p.bolt_notch_x + p.bolt_notch_length / 2, -p.bolt_notch_depth,
                       p.sight_line_above_bore + 60, min(0, zb), max(0, zb)))
        z0 = p.safety_side * (r - 1)
        z1 = z0 + p.safety_side * (p.safety_d + 1)
        out.append(box(p.safety_x - p.safety_len / 2, p.safety_x + p.safety_len / 2, -p.safety_drop,
                       p.sight_line_above_bore + 60, min(z0, z1), max(z0, z1)))
        return out

    # -------------------------------------------------------------------------------------------- barrel (phase 3)
    def barrel_profile(self) -> list[tuple[float, float, float]]:
        """The measured barrel as (x0, x1, diameter) stations from the action's front step (template phase 3, Darren
        card 2026-12-12: measured profile plus a free-float gap). 1827F (#9, calipers 2026-11-27): the receiver's front
        collar 24.2 x 10.1, then the barrel 18.05 (taken straight to the forend tip; its slow taper only adds float)."""
        p = self.p
        x0 = p.action_front
        x1 = x0 + p.brl_collar_len
        return [(x0, x1, p.brl_collar_d), (x1, p.forend_tip + p.tip_round + 1, p.brl_d)]

    # -------------------------------------------------------------------------------------------- clash envelope
    def envelope(self) -> list[tuple[str, bd.Solid]]:
        """The space the action, its moving parts and the floating barrel take: nothing printed or bought may enter it
        (clash_check.py). Built from the cavities, each pulled in by the round its cutter puts in the cavity's corners
        (so the envelope sits inside what the cutters leave), plus the receiver less its bolt holes and key slot, the
        bolt's travel behind the action, the magazine's drop path below the stock and the barrel with its float."""
        p = self.p
        r, fd = p.act_bed_r - 0.05, -p.forend_depth
        out = []

        def xcyl(x0, x1, rad):
            return Pos(x0, 0, 0) * bd.Rot(0, 90, 0) * bd.Cylinder(rad, x1 - x0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        rec = xcyl(p.action_rear, p.action_front, r)
        for x in (p.act_screw_front_x, p.act_screw_rear_x):          # the action's threaded bolt holes
            rec = K.cut(rec, cyl_y(x, 0, p.act_screw_d + 1, -r + 30, 30))
        kz = p.act_key_len / 2 + 1
        rec = K.cut(rec, box(p.act_key_x - 1, p.act_key_x + p.act_key_w + 1, -r - 1, -r + p.fitc_key_proud + 1, -kz, kz))
        rec = K.cut(rec, cyl_y(p.act_pin_x, 0, p.act_pin_d + 1, -r + 8, 9))
        out.append(("receiver", rec))
        out.append(("bolt_travel", xcyl(p.action_rear - p.act_bolt_travel, p.action_rear, r)))
        # the steel key below the bed (round ends: inset by half its width)
        kz = p.act_key_len / 2 - p.act_key_w / 2
        out.append(("recoil_key", box(p.act_key_x, p.act_key_x + p.act_key_w, -p.act_bed_r - p.act_key_d + 0.05, -r, -kz, kz)))
        # cavities, pulled in along X by their corner rounds
        off = p.bolt_dir * p.act_trig_off
        w = p.mag_well_width + 2 * p.fit_slide
        rp, rt = p.pocket_r + 0.05, p.pocket_r + (p.act_trig_w - p.trigger_slot_width) / 2 + 0.05
        out.append(("magazine", box(p.mag_well_x0 - p.fit_slide + rp, p.mag_well_x1 + p.fit_slide - rp, fd - 0.5, -r - 0.1, -w / 2 + 0.05, w / 2 - 0.05)))
        # nothing hangs under the magazine itself: it drops free (the release lever zone behind it is the block's)
        out.append(("magazine_drop", box(p.anc_mag_drop_x, p.mag_well_x1 + p.fit_slide - rp, fd - 120, fd - 0.5, -w / 2 + 0.05, w / 2 - 0.05)))
        out.append(("trigger_pocket", box(p.act_trig_x0 + rt, p.act_trig_x1 - rt, -p.act_trig_depth + 0.05, -r - 0.1,
                                          off - p.act_trig_w / 2 + 0.05, off + p.act_trig_w / 2 - 0.05)))
        out.append(("trigger_nose", box(p.act_trig_nose_x0 + rp, p.act_trig_x0, -(p.act_bed_r + p.act_trig_nose_drop) + 0.05, -r - 0.1,
                                        -p.act_trig_nose_w / 2 + 0.05, p.act_trig_nose_w / 2 - 0.05)))
        zs, ws = p.bolt_dir * p.act_trig_slot_off, p.trigger_slot_width / 2 - 0.05
        xf = p.trigger_slot_x1 - max(rp, min(p.act_trig_slot_front_r, p.trigger_slot_width / 2) + 0.05)
        xt = max(p.trig_thru_x0, p.trigger_slot_x0 + rp)
        out.append(("trigger_slot", box(xt, xf, p.finger_hole_y1 + 0.05, -p.act_trig_depth + 0.5, zs - ws, zs + ws)))
        if xt > p.trigger_slot_x0 + rp + 0.1:
            out.append(("trigger_slot_recess", box(p.trigger_slot_x0 + rp, xt, -p.act_trig_depth - p.act_trig_hang + 0.05,
                                                   -p.act_trig_depth + 0.5, zs - ws, zs + ws)))
        zb = p.bolt_dir * p.body_width
        xn = p.bolt_notch_x + p.bolt_notch_length / 2
        out.append(("bolt_handle", box(p.action_rear, xn - 3.05, -p.bolt_notch_depth + 0.05, p.sight_line_above_bore + 60,
                                       min(0, zb) + 0.05 * (zb < 0), max(0, zb) - 0.05 * (zb > 0))))
        z0 = p.safety_side * (p.act_bed_r - 1)
        z1 = z0 + p.safety_side * (p.safety_d + 1 - 0.05)
        out.append(("safety", box(p.safety_x - p.safety_len / 2 + 2.05, p.safety_x + p.safety_len / 2 - 2.05, -p.safety_drop + 0.05,
                                  p.sight_line_above_bore + 60, min(z0, z1), max(z0, z1))))
        for i, (x0, x1, d) in enumerate(self.barrel_profile()):
            out.append((f"barrel_{i}", xcyl(x0, x1, d / 2 + p.brl_float_min - 0.05)))
        return out

    # -------------------------------------------------------------------------------------------- cutters
    def cut_main_body(self, R, m):
        """Cut the action into the generic main body: the cradle pocket, the openings that run through it, the
        bedding pillars and washer counterbores, the magazine flare and the counterbore cusps."""
        p = self.p
        # the action cradle fills a pocket of fixed section
        m = K.cut(m, box(p.action_rear, p.action_front, p.cradle_y, p.sight_line_above_bore + 60, -p.cradle_w / 2, p.cradle_w / 2))
        m = self.inlet_openings(R, m, "main")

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
        return m

    def cut_barrel(self, s):
        """Barrel channel: half-round like the receiver bed, straight walls above the bore, from the action's front
        to the forend tip (main body and forestock)."""
        p = self.p
        r = p.barrel_r
        bc = face_yz_sketch([(-r, 5), (-r, 0), (r, 0), (r, 5)], {1: r})
        return K.cut(s, prism_x(bc, p.action_front, p.forend_tip + p.tip_round - p.action_front))

    def inlet_openings(self, R, s, tag):
        """The 1827 F openings that run through the main body and the cradle."""
        p = self.p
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
        if tag == "main":     # rounded in plan by its own outline (card A, 2026-12-13)
            s = K.cut(s, self.slot_cutter(p.finger_hole_y1 - 1))
        zb = p.bolt_dir * p.body_width
        s = through(s, "bolt_notch", p.action_rear - 1, p.bolt_notch_x + p.bolt_notch_length / 2, -p.bolt_notch_depth,
                    p.sight_line_above_bore + 60, min(0, zb), max(0, zb))
        if p.act_bolt_step_len > 0.01:
            x0 = p.bolt_notch_x - p.bolt_notch_length / 2
            s = through(s, "bolt_step", x0, x0 + p.act_bolt_step_len, -p.act_bolt_step_depth, p.sight_line_above_bore + 60,
                        min(0, zb), max(0, zb))
        return s

    def cradle(self, R):
        """The action cradle: the bed, openings, safety notch, bolt-notch front rounds, recoil key slot, pillar
        bores and locating pin hole, in a block that fills the main body's cradle pocket."""
        p = self.p
        c = box(p.action_rear, p.action_front, p.cradle_y, p.stock_top_y, -p.cradle_w / 2, p.cradle_w / 2)
        r = p.act_bed_r
        bed = face_yz_sketch([(-r, 5), (-r, 0), (r, 0), (r, 5)], {1: r})
        c = K.cut(c, prism_x(bed, p.action_rear, p.action_front - p.action_rear))
        c = self.inlet_openings(R, c, "cradle")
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

    def cut_lower_unit(self, R, g, passthrough, as_built):
        """The trigger slot down through the guard; on a fused lower unit, the rear bolt's access hole too."""
        p = self.p
        g = K.cut(g, self.slot_cutter(p.finger_hole_y1 - 1))
        if passthrough:     # head + washer pass up; not on a separate lower unit, fitted after the bolt (Darren 2026-12-11)
            d = p.act_head_d + 2 if as_built else p.act_cbore_d      # oc8: head only; since PR 60 head + washer
            g = K.cut(g, cyl_y(p.act_screw_rear_x, 0, d, -p.forend_depth, p.block_height))
        return g

    def notch_sweep(self, s_curve):
        """Cutter: the bolt notch's front end rises from the notch floor to the stock top in an S-curve ahead of the
        notch (its length is locked by the bolt handle), on the bolt side only. The bed floor under the action stays
        (Darren 2026-12-10: the square step beside the safety read as a hard angle)."""
        p = self.p
        xn = p.bolt_notch_x + p.bolt_notch_length / 2
        zb = p.bolt_dir * (p.body_width / 2 + 2)
        cut = s_curve(xn, -p.bolt_notch_depth, p.stock_top_y, p.notch_sweep, min(0, zb), max(0, zb))
        r = p.act_bed_r
        return K.cut(cut, box(xn - 1, xn + p.notch_sweep + 1, -60, -r, -r, r))

    # -------------------------------------------------------------------------------------------- fit cradle
    def fit_cradle(self, R):
        """Quick-print fit cradle (Darren 2026-12-12): the thinnest shell that holds the action and the front of the
        barrel. Cross-section: a fitc_wall shell round the bed with a 45 degree V underside on one fitc_web centre
        web down to the plate (prints rim up, no support), plus fitc_wall walls round the trigger pocket and nose
        and the magazine well, all cut by the template's own cavities. Printed pins stand in the bedding bolt holes
        and a printed bar stands where the steel recoil key sits, so the action locates as it does in the stock."""
        p = self.p
        r, w = p.act_bed_r, p.fitc_wall
        x0, x1 = p.action_rear, p.action_front + p.fitc_barrel_len
        y_top = p.stock_top_y
        off = p.bolt_dir * p.act_trig_off
        y_floor = -p.act_trig_depth - w            # the trigger pocket's ledge, lowest face, on the plate
        rr = max(r, p.barrel_r)
        zw = rr + w                                 # outside half width
        wh = p.fitc_web / 2
        apex = -(rr + w) * math.sqrt(2)             # 45 degree underside, fitc_wall from the bed on its tangent
        # cross-section: bed shell with a 45 degree V underside on one centre web down to the plate
        e = box(x0, x1, y_floor, y_top, -zw, zw)
        for sg in (1, -1):
            v = face_yz_sketch([(sg * wh, y_floor - 1), (sg * (zw + 1), y_floor - 1), (sg * (zw + 1), apex + zw + 1),
                                (sg * wh, apex + wh)])
            e = K.cut(e, prism_x(v, x0 - 1, x1 - x0 + 2))
        # walls round the trigger pocket + nose and the magazine well, down to the plate
        mw = p.mag_well_width / 2 + p.fit_slide + w
        for b in (box(p.act_trig_x0 - w, p.act_trig_x1 + w, y_floor, y_top, off - p.act_trig_w / 2 - w, off + p.act_trig_w / 2 + w),
                  box(p.act_trig_nose_x0 - w, p.act_trig_x0, y_floor, y_top, -p.act_trig_nose_w / 2 - w, p.act_trig_nose_w / 2 + w),
                  box(p.mag_well_x0 - p.fit_slide - w, p.mag_well_x1 + p.fit_slide + w, y_floor, y_top, -mw, mw)):
            e = K.fuse(e, b)
        # backing round the safety notch, down to the plate, so the notch leaves no blade between it and the bed
        sz0 = p.safety_side * (r - 1 - w)
        sz1 = p.safety_side * (r + p.safety_d + w)
        e = K.fuse(e, box(p.safety_x - p.safety_len / 2 - w, p.safety_x + p.safety_len / 2 + w, y_floor, y_top,
                          min(sz0, sz1), max(sz0, sz1)))
        e = one(e & box(x0, x1, y_floor, y_top, -zw - 2 * w - 20, zw + 2 * w + 20))
        # the template's own cavities; the bed runs on as the barrel channel ahead of the action
        for c in self.cavities():
            e = K.cut(e, c)
        e = self.cut_barrel(e)
        # under the bolt notch the V underside meets the notch floor in a blade: end that floor with a vertical face
        # where it is still fitc_wall thick (behind the trigger nose's wall; ahead of it the pocket walls carry it)
        zf = -p.bolt_notch_depth - w - apex
        zb = p.bolt_dir * (zw + 1)
        e = K.cut(e, box(p.action_rear - 1, p.act_trig_nose_x0 - w, y_floor - 1, -p.bolt_notch_depth,
                         min(p.bolt_dir * zf, zb), max(p.bolt_dir * zf, zb)))
        e = K.cut(e, cyl_y(p.act_pin_x, 0, p.act_pin_d, -r + 1, 7))
        # the trigger pocket's ledge: the slot runs out through the floor (the trigger hangs through)
        e = K.cut(e, self.slot_prism(y_floor - 1, -p.act_trig_depth + 1))
        # viewing windows (Darren 2026-12-13): fitc_win_n per trigger-pocket side wall, 45 degree peaks (support-free
        # with the ledge on the plate), so he can see where the trigger group touches. None through the safety backing.
        n = int(round(p.fitc_win_n))
        xa0, xa1 = p.act_trig_x0 + p.fitc_win_post, p.act_trig_x1 - p.fitc_win_post
        ww = (xa1 - xa0 - (n - 1) * p.fitc_win_post) / n
        ys = -p.act_trig_depth + p.fitc_win_sill
        sx0, sx1 = p.safety_x - p.safety_len / 2 - w, p.safety_x + p.safety_len / 2 + w
        for i in range(n):
            xa = xa0 + i * (ww + p.fitc_win_post)
            for sg in (1, -1):
                xb = xa + ww
                if sg == p.safety_side and xb > sx0 - p.fitc_win_post and xa < sx1:
                    xb = sx0 - p.fitc_win_post          # on the safety side, stop short of its backing
                ysh = p.fitc_win_apex - (xb - xa) / 2
                if xb - xa < 8 or ysh <= ys + 2:
                    continue
                win = K.face_xy([(xa, ys), (xb, ys), (xb, ysh), ((xa + xb) / 2, p.fitc_win_apex), (xa, ysh)])
                e = K.cut(e, K.prism_z(win, 0, sg * (zw + 3 * w + 25)))
        e = one(e)
        # bedding pins: printed dimples that seat in the action's threaded bolt holes (tip chamfered)
        for x in (p.act_screw_front_x, p.act_screw_rear_x):
            pin = cyl_y(x, 0, p.fitc_pin_d, -r + p.fitc_pin_h, p.fitc_pin_h + 1.5)
            try:
                pin = pin.chamfer(p.fitc_pin_tip, None, [max(pin.edges().filter_by(bd.GeomType.CIRCLE), key=lambda q: K.mid(q).Y)])
            except Exception as ex:
                R.square.append(f"fit_cradle pin tip: {ex}")
            e = K.fuse(e, pin)
        # recoil bar: the steel cross key's size less fitc_bar_gap a side, standing fitc_key_proud above the bed
        kx0, kx1 = p.act_key_x + p.fitc_bar_gap, p.act_key_x + p.act_key_w - p.fitc_bar_gap
        kz = p.act_key_len / 2 - p.fitc_bar_gap
        bar = box(kx0, kx1, -r - 1.5, -r + p.fitc_key_proud, -kz, kz)
        bar = bar.fillet((kx1 - kx0) / 2 - 0.05, [q for q in bar.edges() if K.along(q, "y")])
        e = K.fuse(e, bar)
        return e.clean()


    def fit_cradle_short(self, full):
        """Short fit cradle (Darren 2026-12-14): the fit cradle from fitc_short_margin behind the rear bedding bolt to
        fitc_short_margin ahead of the front one: both bolt pins, the recoil bar and the magazine well with its release."""
        p = self.p
        x0, x1 = p.act_screw_rear_x - p.fitc_short_margin, p.act_screw_front_x + p.fitc_short_margin
        bb = full.bounding_box()
        return one(full & box(x0, x1, bb.min.Y - 1, bb.max.Y + 1, bb.min.Z - 1, bb.max.Z + 1)).clean()


TEMPLATES = {1: Anschutz1827F}


def template_for(p):
    """The action template for a build, chosen by the action_type code from the fit record's rifle."""
    code = int(round(p.action_type))
    if code not in TEMPLATES:
        raise ValueError(f"no action template for action_type {code} yet (Izhmash BI-7-4 waits on its measurements, "
                         "template phase 4)")
    return TEMPLATES[code](p)
