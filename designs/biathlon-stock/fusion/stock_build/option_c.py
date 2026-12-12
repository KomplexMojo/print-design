"""Option C (Darren 2026-12-08, design/option-c-backbone/): an aluminium backbone in a printed heart.

The heart is the main body with the action cradle and the lower unit (guard, standing block, grip) fused in: one
PAHT-CF print that holds the action, both wells and everything the hands load. Two 20 x 20 slot-6 aluminium profiles
are bonded into it with epoxy, one out of each end; the backbone is interrupted at the magazine well and the trigger
well, where the heart bridges it. The forestock and the rear stock are one-piece bodies that slide over the beams and
are held by DIN 7984 M5 screws into drop-in T-nuts, so the sling, harness and butt loads reach the aluminium directly.
There are no dovetails, joint bolts, tubes or centre split.

No gap between print and extrusion (Darren 2026-12-08): every channel is the profile plus oc_fit per side, and printed
ribs fill the slot openings (45 degree flanks, so they print in any orientation). In the heart the ribs sit in the top,
bottom and plate-side slots (the heart prints on its side with the open bolt side up, so a rib on that side would hang
from the channel's ceiling: that slot is filled by the epoxy). In the forestock and rear stock, which print upright on
their joint faces, the ribs sit in the slots that carry no T-nut.

This stage runs after the assembly stage, so it cuts the fused parts. OPTION_C = False skips it.
"""

import adsk.fusion

from . import params as P
from .option_b import joint

NAME = "option_c"
OWNS = ("beams", "caps") if P.OPTION_C else ()      # no empty hardware_beams / bolt_caps component in the other builds
DEPENDS = ("assembly",)

# (label, prefix, length parameter)
BEAMS = (("front_beam", "oc_fb"), ("rear_beam", "oc_rb"))


def settings(b):
    return {"option_c": P.OPTION_C}


def _sx(z):
    """Model Z expression -> first axis of a yz_sketch (sketch x = -Z)."""
    return f"-({z})"


def channel_points(yc, ribs, zc="0 mm", fit="oc_fit", roof=None):
    """Outline of a beam channel in a yz_sketch: the profile's square plus `fit` per side, with a rib standing into
    each slot named in ribs ("yp" top, "yn" bottom, "zp" shooter's right, "zn" left). The ribs keep `fit` clear of the
    V's flanks. roof = (side, extra): that side ("zp" or "zn") stands `extra` further out (zero-support D2: the heart's
    up face is a bridged roof in print and gets room for sag)."""
    h, rh = f"(oc_w / 2 + {fit})", "oc_rib_h"
    hp = f"({h} + {roof[1]})" if roof and roof[0] == "zp" else h      # z extent on the shooter's right
    hn = f"({h} + {roof[1]})" if roof and roof[0] == "zn" else h      # z extent on the left
    bw, tw = f"(oc_v_w / 2 - {fit})", f"(oc_slot_w / 2 - {fit})"

    def p(z, y):
        return (_sx(f"{zc} + ({z})"), f"{yc} + ({y})")

    pts = [p(f"-{hn}", f"-{h}")]
    if "yn" in ribs:
        pts += [p(f"-{bw}", f"-{h}"), p(f"-{tw}", f"-{h} + {rh}"), p(tw, f"-{h} + {rh}"), p(bw, f"-{h}")]
    pts.append(p(hp, f"-{h}"))
    if "zp" in ribs:
        pts += [p(hp, f"-{bw}"), p(f"{hp} - {rh}", f"-{tw}"), p(f"{hp} - {rh}", tw), p(hp, bw)]
    pts.append(p(hp, h))
    if "yp" in ribs:
        pts += [p(bw, h), p(tw, f"{h} - {rh}"), p(f"-{tw}", f"{h} - {rh}"), p(f"-{bw}", h)]
    pts.append(p(f"-{hn}", h))
    if "zn" in ribs:
        pts += [p(f"-{hn}", bw), p(f"-{hn} + {rh}", tw), p(f"-{hn} + {rh}", f"-{tw}"), p(f"-{hn}", f"-{bw}")]
    return pts


def beam_points(yc):
    """The bought profile's section as modelled: V-slot, oc_w square, each slot oc_v_w wide at the face, narrowing at
    45 degrees to the oc_slot_w throat, oc_slot_d deep (the T-nut cavity behind the lips is not modelled)."""
    h, s, v = "oc_w / 2", "oc_slot_w / 2", "oc_v_w / 2"
    vd, d = "(oc_v_w - oc_slot_w) / 2", "oc_slot_d"
    side = [(f"-{h}", "0 mm"), (f"-{v}", "0 mm"), (f"-{s}", vd), (f"-{s}", d), (s, d), (s, vd), (v, "0 mm")]   # (along, inward)
    zy = []
    for k in range(4):      # bottom, right, top, left: each side's corner, then its slot
        for u, w in side:
            a, r = f"({u})", f"(-{h} + ({w}))"
            zy.append([(a, r), (f"-{r}", a), (f"-{a}", f"-{r}"), (r, f"-{a}")][k])
    return [(_sx(z), f"{yc} + ({y})") for z, y in zy]


def build(b):
    if not P.OPTION_C:
        return
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    o = b.occs
    beams, caps, main, fore, rear = o["beams"], o["caps"], o["main"], o["fore"], o["rear"]
    mag = "zp" if b.pv("mag_side") > 0 else "zn"           # side of the spare mags (and of R1)
    away = "zn" if mag == "zp" else "zp"                    # harness side of the forestock, cheek side of the butt
    plate = "zp" if b.pv("bolt_dir") < 0 else "zn"         # the heart prints with its open bolt side up

    def soft(label, fn):
        """A cosmetic round: if Fusion will not take it, the edge stays square and a note says so."""
        k = len(b.problems)
        if fn() is None and len(b.problems) > k:
            b.notes.append(f"{label}: left square ({b.problems[k]})")
            del b.problems[k:]

    # ---- rear stock: thicker core along the rear beam (the butt is 25 wide, the profile 20)
    pad_y0, pad_y1 = "oc_rb_y - oc_w / 2 - oc_pad_m", "oc_rb_y + oc_w / 2 + oc_pad_m"
    with b.at(rear):
        sk = b.sketch("beam_core")
        b.rect(sk, "oc_pad_x0", "oc_pad_x1", pad_y0, pad_y1)
        b.done(sk)
    f_pad = b.extrude(rear, sk.profiles.item(0), JOIN, start="cast_z - oc_pad_w / 2", dist="oc_pad_w", name="beam_core",
                      bodies=[b.body("rear")])
    soft("beam_core_corners", lambda: b.fillet_z_edges(rear, f_pad, "oc_pad_r", "beam_core_corners"))
    px0, py0, py1 = b.ev("oc_pad_x0") - 0.1, b.ev(pad_y0) - 0.1, b.ev(pad_y1) + 0.1

    def off_core(e):
        """Keep the core's top and bottom edges and its rear end; leave the upright line where it runs into the
        joint flare (a shallow concave junction) as it is."""
        m = b.mid(e)
        if not (px0 < m.x and py0 < m.y < py1):
            return True
        upright = abs(e.startVertex.geometry.y - e.endVertex.geometry.y) > 0.05
        return upright and m.x > px0 + 0.6

    soft("beam_core_round", lambda: b.round_faces(rear, "oc_pad_w / 2", "oc_pad_round", "beam_core_round", zc="cast_z",
                                                  skip=off_core))

    # ---- channels: the profile plus oc_fit per side, ribs in the slot openings
    def channel(occ, name, x_plane, length, yc, ribs, zc="0 mm", fit="oc_fit", roof=None):
        with b.at(occ):
            sk = b.yz_sketch(name, x_plane)
            b.poly(sk, channel_points(yc, ribs, zc, fit, roof))
            b.done(sk)
        if sk.profiles.count != 1:
            raise RuntimeError(f"option_c: {name}: {sk.profiles.count} profiles, expected 1")
        b.extrude(occ, sk.profiles.item(0), CUT, dist=length, name=name)

    def end_roof(occ, name, x_plane, yc, height, sg, zc="0 mm"):
        """Zero-support D1 (Darren 2026-12-10): past a channel's closed end, a 45 degree roof (a tapered cut of the plain
        channel square, sg = +1 toward +X, -1 toward -X), so an upright print needs no support inside the channel."""
        h = "(oc_w / 2 + oc_fit)"
        with b.at(occ):
            sk = b.yz_sketch(name, x_plane)
            b.rect(sk, _sx(f"{zc} + {h}"), _sx(f"{zc} - {h}"), f"{yc} - {h}", f"{yc} + {h}")
            b.done(sk)
        b.extrude(occ, sk.profiles.item(0), CUT, dist=f"{sg} * ({height})", taper="-45 deg", name=name)

    heart_ribs = ("yp", "yn", plate)
    up_face = ("zn" if plate == "zp" else "zp", "oc_roof_gap")      # D2: the heart prints with this face up
    channel(main, "front_beam_socket", "oc_fb_x0 - oc_end_gap", "front_split - oc_fb_x0 + oc_end_gap + 1 mm", "oc_fb_y", heart_ribs,
            fit="oc_sock_fit", roof=up_face)
    channel(main, "rear_beam_socket", "rear_split - 1 mm", "oc_rb_x1 + oc_end_gap - rear_split + 1 mm", "oc_rb_y", heart_ribs,
            fit="oc_sock_fit", roof=up_face)
    channel(fore, "front_beam_channel", "front_split - 1 mm", "oc_fb_x1 + oc_end_gap - front_split + 1 mm", "oc_fb_y", ("yp", mag))
    end_roof(fore, "front_channel_roof", "oc_fb_x1 + oc_end_gap", "oc_fb_y", "oc_end_roof_f", 1)
    channel(rear, "rear_beam_channel", "oc_rb_x0 - oc_end_gap", "rear_split - oc_rb_x0 + oc_end_gap + 1 mm", "oc_rb_y",
            ("yp", away), zc="cast_z")
    end_roof(rear, "rear_channel_roof", "oc_rb_x0 - oc_end_gap", "oc_rb_y", "oc_end_roof_r", -1, zc="cast_z")

    # ---- the bought profiles
    for label, pre in BEAMS:
        sk = b.yz_sketch(label, f"{pre}_x0")
        b.poly(sk, beam_points(f"{pre}_y"))
        b.circle(sk, "0 mm", f"{pre}_y", "4.2 mm")
        b.done(sk)
        ring = max(b.profiles(sk), key=lambda pr: pr.areaProperties().area)
        b.extrude(beams, [ring], NEW, dist=f"{pre}_len", name=label)

    # ---- screws: DIN 7984 M5 into drop-in T-nuts; clearance hole from the beam out to the head seat, then a
    # counterbore from the seat out through the surface. The tip ends oc_tip inside the slot.
    def hw_up(label, x, y0, length, d, zc):
        sk, fx, down = b.xz_sketch(f"hw_{label}", y0)
        b.circle(sk, fx(x), sk._fz(zc), d)
        b.done(sk)
        b.extrude(beams, sk.profiles.item(0), NEW, dist=b.up(down, length), name=f"hw_{label}")

    # bolt caps (Darren 2026-12-09): a printed disc snaps into each counterbore oc_cap_gap past the head; a bead round
    # its middle clicks into a groove in the counterbore wall. Pry out with a pick to reach the screw.
    def cap_up(label, x, y0, zc):
        """Cap from y0 up by oc_cap_t (a screw from below), with its bead. The sketches live in the caps component (a
        profile can only be extruded in the component that owns its sketch)."""
        with b.at(caps):
            sk, fx, down = b.xz_sketch(f"{label}", y0)
            b.circle(sk, fx(x), sk._fz(zc), "oc_cap_d")
            b.done(sk)
        f = b.extrude(caps, sk.profiles.item(0), NEW, dist=b.up(down, "oc_cap_t"), name=label)
        with b.at(caps):
            sk2, fx2, down2 = b.xz_sketch(f"{label}_bead", f"{y0} + oc_cap_t / 2 - oc_cap_bead_h / 2")
            b.circle(sk2, fx2(x), sk2._fz(zc), "oc_cap_d + 2 * oc_cap_bead")
            b.done(sk2)
        b.extrude(caps, sk2.profiles.item(0), JOIN, dist=b.up(down2, "oc_cap_bead_h"), name=f"{label}_bead",
                  bodies=[f.bodies.item(0)])

    def under(tag, occ, x, bot, length, zc="0 mm", cap=True, comps=None):
        """Screw up from the underside into the beam's bottom slot (comps: every part it passes through)."""
        comps = comps or (occ,)
        seat = f"({bot} + oc_tip - ({length}))"
        b.drill(f"{tag}_hole", f"{bot} + 1 mm", x, "cap_screw_d", f"({length}) - oc_tip + 1 mm", comps, z_expr=zc)
        b.drill(f"{tag}_counterbore", seat, x, "cap_head_d + 1 mm", "15 mm", comps, z_expr=zc)
        hw_up(f"{tag}_head", x, f"{seat} - cap_head_h", "cap_head_h", "cap_head_d", zc)
        hw_up(f"{tag}_shank", x, seat, length, "5 mm", zc)
        if cap:
            c0 = f"({seat} - cap_head_h - oc_cap_gap - oc_cap_t)"          # cap's outer face
            b.drill(f"{tag}_cap_groove", f"{c0} + oc_cap_t / 2 + oc_cap_groove_h / 2", x, "oc_cap_groove_d",
                    "oc_cap_groove_h", comps, z_expr=zc)
            cap_up(f"cap_{tag}", x, c0, zc)

    def side(tag, occ, x, y, length, sg, zc="0 mm", out="body_width / 2 + 2 mm", inner="oc_w / 2 - 1 mm", cap=True):
        """Screw from the side (sg = +1 / -1 expression) into the beam's side slot; the counterbore runs out to `out`
        from the centre plane."""
        seat = f"(oc_w / 2 - oc_tip + ({length}))"
        with b.at(occ):
            sk = b.sketch(f"{tag}_hole")
            b.circle(sk, x, y, "cap_screw_d")
            b.done(sk)
            sk2 = b.sketch(f"{tag}_counterbore")
            b.circle(sk2, x, y, "cap_head_d + 1 mm")
            b.done(sk2)
        b.extrude(occ, sk.profiles.item(0), CUT, start=f"{zc} + {sg} * ({inner})",
                  dist=f"{sg} * ({seat} - ({inner}))", name=f"{tag}_hole")
        b.extrude(occ, sk2.profiles.item(0), CUT, start=f"{zc} + {sg} * {seat}", dist=f"{sg} * (({out}) - {seat})",
                  name=f"{tag}_counterbore")
        for part, d, z0, ln in (("head", "cap_head_d", seat, "cap_head_h"), ("shank", "5 mm", f"({seat} - ({length}))", length)):
            skh = b.sketch(f"hw_{tag}_{part}")
            b.circle(skh, x, y, d)
            b.done(skh)
            b.extrude(beams, skh.profiles.item(0), NEW, start=f"{zc} + {sg} * {z0}", dist=f"{sg} * ({ln})", name=f"hw_{tag}_{part}")
        if cap:
            c0 = f"({seat} + cap_head_h + oc_cap_gap)"                     # cap's inner face
            with b.at(occ):
                skg = b.sketch(f"{tag}_cap_groove")
                b.circle(skg, x, y, "oc_cap_groove_d")
                b.done(skg)
            b.extrude(occ, skg.profiles.item(0), CUT, start=f"{zc} + {sg} * ({c0} + oc_cap_t / 2 - oc_cap_groove_h / 2)",
                      dist=f"{sg} * oc_cap_groove_h", name=f"{tag}_cap_groove")
            with b.at(caps):
                skc = b.sketch(f"cap_{tag}")
                b.circle(skc, x, y, "oc_cap_d")
                b.done(skc)
            fc = b.extrude(caps, skc.profiles.item(0), NEW, start=f"{zc} + {sg} * {c0}", dist=f"{sg} * oc_cap_t", name=f"cap_{tag}")
            with b.at(caps):
                skb = b.sketch(f"cap_{tag}_bead")
                b.circle(skb, x, y, "oc_cap_d + 2 * oc_cap_bead")
                b.done(skb)
            b.extrude(caps, skb.profiles.item(0), JOIN, start=f"{zc} + {sg} * ({c0} + oc_cap_t / 2 - oc_cap_bead_h / 2)",
                      dist=f"{sg} * oc_cap_bead_h", name=f"cap_{tag}_bead", bodies=[fc.bodies.item(0)])

    # forestock: F1 fixed, F3, the sling bolt (through the fused hand stop) and F4 in the harness track's floor
    under("f1", fore, "oc_f1_x", "oc_fb_bot", "oc_f1_len")
    under("f3", fore, "oc_f3_x", "oc_fb_bot", "oc_f3_len")
    hs = o["hstop"]
    if not P.FUSE_HANDSTOP:
        # zero-support D4 (Darren 2026-12-10): the hand stop prints apart. A key on its top (the nest cut has already
        # shaped it to the forend's underside) sits in a pocket in the forestock, so the sling bolt only has to clamp;
        # the key takes the sling and hand loads along the bore.
        # the nest cut can leave slivers of the hand stop beside the belly facet (the fused build joined them to the
        # forestock); a separate print keeps only the hand stop itself
        hb = sorted((hs.component.bRepBodies.item(i) for i in range(hs.component.bRepBodies.count)),
                    key=lambda bd: bd.volume, reverse=True)
        for bd in hb[1:]:
            b.notes.append(f"hand stop: removed a {bd.volume * 1000:.0f} mm3 sliver left by the nest cut")
            hs.component.features.removeFeatures.add(bd)
        kx0, kx1 = "sling_hole_x - hs_key_l / 2", "sling_hole_x + hs_key_l / 2"
        for occ, name, grow, op, h in ((hs, "hand_stop_key", "0 mm", JOIN, "hs_key_h + 1 mm"),
                                       (fore, "hand_stop_key_pocket", "hs_key_fit", CUT, "hs_key_h + hs_key_fit + 1 mm")):
            with b.at(occ):
                sk, fx, down = b.xz_sketch(name, "-forend_fore_depth - 1 mm")
                b.rect(sk, fx(f"{kx0} - {grow}"), fx(f"{kx1} + {grow}"), sk._fz(f"-(hs_key_w / 2 + {grow})"),
                       sk._fz(f"hs_key_w / 2 + {grow}"))
                b.done(sk)
            f = b.extrude(occ, sk.profiles.item(0), op, dist=b.up(down, h), name=name,
                          bodies=[occ.component.bRepBodies.item(0)])
            # rounded corners: the key's (convex) radius is larger than the pocket's, so they seat
            b.fillet_y_edges(occ, f, "2 mm" if op == CUT else "2.5 mm", f"{name}_corners")
    under("sling_bolt", fore, "sling_hole_x", "oc_fb_bot", "sling_bolt_len",
          comps=(fore,) if P.FUSE_HANDSTOP else (fore, hs))
    side("f4", fore, "harness_front_position", "oc_fb_y", "oc_f4_len", "(-mag_side)", out="body_width / 2 + 0.5 mm",
         cap=False)       # hidden under the harness block
    # rear stock: R1 fixed (from the mag side), R2 and R3 up from the core's underside
    side("r1", rear, "oc_r1_x", "oc_rb_y", "oc_r1_len", "mag_side", zc="cast_z")
    side("r1_far", rear, "oc_r1_x", "oc_rb_y", "oc_r1_len", "(-mag_side)", zc="cast_z",
         inner="oc_w / 2 - oc_rib_h - 1 mm")      # its twin on the other side (symmetry), through the channel's rib
    under("r2", rear, "oc_r2_x", "oc_rb_bot", "oc_r2_len", zc="cast_z")
    under("r3", rear, "oc_r3_x", "oc_rb_bot", "oc_r3_len", zc="cast_z")

    # heart: no epoxy and nothing through the extrusion (Darren 2026-12-09). Every fastener comes in from the outside into a
    # slide-in T-nut in a beam slot (slid in from the beam's end inside the heart before the beam goes in): side screws
    # on both flanks, plus one up from the underside on the front beam. Their holes start below the rib height, so a
    # printed rib in that slot is opened round the screw. Front beam: X 207 both sides (X 150-200 is the IBU marking
    # surface) and X 150 from below. Rear beam (no room under it in the wrist): one each side at oc_hr_x
    # (Darren 2026-12-09: the same place on both sides).
    rib_in = "oc_w / 2 - oc_rib_h - 1 mm"
    for tag, x, yc, sg in (("hf_mag", "oc_hf_x", "oc_fb_y", "mag_side"), ("hf_far", "oc_hf_x", "oc_fb_y", "(-mag_side)"),
                           ("hr_mag", "oc_hr_x", "oc_rb_y", "mag_side"), ("hr_far", "oc_hr_x", "oc_rb_y", "(-mag_side)")):
        side(tag, main, x, yc, "oc_hs_len", sg, inner=rib_in)
    under("tf", main, "oc_tf_x", "oc_fb_bot", "oc_tf_len")
    # the heart has a rib in the bottom slot: open it round the screw (the T-nut sits behind the slot's lips)
    b.drill("tf_rib_hole", "oc_fb_bot + oc_rib_h + 1 mm", "oc_tf_x", "cap_screw_d", "oc_rib_h + 2 mm", (main,))

    joint(b, main, beams, "beams_to_main")

