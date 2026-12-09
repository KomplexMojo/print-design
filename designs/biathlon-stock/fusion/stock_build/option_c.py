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
OWNS = ("beams",) if P.OPTION_C else ()      # no empty hardware_beams component in the other builds
DEPENDS = ("assembly",)

# (label, prefix, length parameter)
BEAMS = (("front_beam", "oc_fb"), ("rear_beam", "oc_rb"))


def settings(b):
    return {"option_c": P.OPTION_C}


def _sx(z):
    """Model Z expression -> first axis of a yz_sketch (sketch x = -Z)."""
    return f"-({z})"


def channel_points(yc, ribs, zc="0 mm", fit="oc_fit"):
    """Outline of a beam channel in a yz_sketch: the profile's square plus `fit` per side, with a rib standing into
    each slot named in ribs ("yp" top, "yn" bottom, "zp" shooter's right, "zn" left). The ribs keep `fit` clear of the
    V's flanks."""
    h, rh = f"(oc_w / 2 + {fit})", "oc_rib_h"
    bw, tw = f"(oc_v_w / 2 - {fit})", f"(oc_slot_w / 2 - {fit})"

    def p(z, y):
        return (_sx(f"{zc} + ({z})"), f"{yc} + ({y})")

    pts = [p(f"-{h}", f"-{h}")]
    if "yn" in ribs:
        pts += [p(f"-{bw}", f"-{h}"), p(f"-{tw}", f"-{h} + {rh}"), p(tw, f"-{h} + {rh}"), p(bw, f"-{h}")]
    pts.append(p(h, f"-{h}"))
    if "zp" in ribs:
        pts += [p(h, f"-{bw}"), p(f"{h} - {rh}", f"-{tw}"), p(f"{h} - {rh}", tw), p(h, bw)]
    pts.append(p(h, h))
    if "yp" in ribs:
        pts += [p(bw, h), p(tw, f"{h} - {rh}"), p(f"-{tw}", f"{h} - {rh}"), p(f"-{bw}", h)]
    pts.append(p(f"-{h}", h))
    if "zn" in ribs:
        pts += [p(f"-{h}", bw), p(f"-{h} + {rh}", tw), p(f"-{h} + {rh}", f"-{tw}"), p(f"-{h}", f"-{bw}")]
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
    beams, main, fore, rear = o["beams"], o["main"], o["fore"], o["rear"]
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
    def channel(occ, name, x_plane, length, yc, ribs, zc="0 mm", fit="oc_fit"):
        with b.at(occ):
            sk = b.yz_sketch(name, x_plane)
            b.poly(sk, channel_points(yc, ribs, zc, fit))
            b.done(sk)
        if sk.profiles.count != 1:
            raise RuntimeError(f"option_c: {name}: {sk.profiles.count} profiles, expected 1")
        b.extrude(occ, sk.profiles.item(0), CUT, dist=length, name=name)

    heart_ribs = ("yp", "yn", plate)
    channel(main, "front_beam_socket", "oc_fb_x0 - oc_end_gap", "front_split - oc_fb_x0 + oc_end_gap + 1 mm", "oc_fb_y", heart_ribs,
            fit="oc_sock_fit")
    channel(main, "rear_beam_socket", "rear_split - 1 mm", "oc_rb_x1 + oc_end_gap - rear_split + 1 mm", "oc_rb_y", heart_ribs,
            fit="oc_sock_fit")
    channel(fore, "front_beam_channel", "front_split - 1 mm", "oc_fb_x1 + oc_end_gap - front_split + 1 mm", "oc_fb_y", ("yp", mag))
    channel(rear, "rear_beam_channel", "oc_rb_x0 - oc_end_gap", "rear_split - oc_rb_x0 + oc_end_gap + 1 mm", "oc_rb_y",
            ("yp", away), zc="cast_z")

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

    def under(tag, occ, x, bot, length, zc="0 mm"):
        """Screw up from the underside into the beam's bottom slot."""
        seat = f"({bot} + oc_tip - ({length}))"
        b.drill(f"{tag}_hole", f"{bot} + 1 mm", x, "cap_screw_d", f"({length}) - oc_tip + 1 mm", (occ,), z_expr=zc)
        b.drill(f"{tag}_counterbore", seat, x, "cap_head_d + 1 mm", "15 mm", (occ,), z_expr=zc)
        hw_up(f"{tag}_head", x, f"{seat} - cap_head_h", "cap_head_h", "cap_head_d", zc)
        hw_up(f"{tag}_shank", x, seat, length, "5 mm", zc)

    def side(tag, occ, x, y, length, sg, zc="0 mm", out="body_width / 2 + 2 mm"):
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
        b.extrude(occ, sk.profiles.item(0), CUT, start=f"{zc} + {sg} * (oc_w / 2 - 1 mm)",
                  dist=f"{sg} * ({seat} - oc_w / 2 + 1 mm)", name=f"{tag}_hole")
        b.extrude(occ, sk2.profiles.item(0), CUT, start=f"{zc} + {sg} * {seat}", dist=f"{sg} * (({out}) - {seat})",
                  name=f"{tag}_counterbore")
        for part, d, z0, ln in (("head", "cap_head_d", seat, "cap_head_h"), ("shank", "5 mm", f"({seat} - ({length}))", length)):
            skh = b.sketch(f"hw_{tag}_{part}")
            b.circle(skh, x, y, d)
            b.done(skh)
            b.extrude(beams, skh.profiles.item(0), NEW, start=f"{zc} + {sg} * {z0}", dist=f"{sg} * ({ln})", name=f"hw_{tag}_{part}")

    # forestock: F1 fixed, F3, the sling bolt (through the fused hand stop) and F4 in the harness track's floor
    under("f1", fore, "oc_f1_x", "oc_fb_bot", "oc_f1_len")
    under("f3", fore, "oc_f3_x", "oc_fb_bot", "oc_f3_len")
    under("sling_bolt", fore, "sling_hole_x", "oc_fb_bot", "sling_bolt_len")
    side("f4", fore, "harness_front_position", "oc_fb_y", "oc_f4_len", "(-mag_side)", out="body_width / 2 + 0.5 mm")
    # rear stock: R1 fixed (from the mag side), R2 and R3 up from the core's underside
    side("r1", rear, "oc_r1_x", "oc_rb_y", "oc_r1_len", "mag_side", zc="cast_z")
    under("r2", rear, "oc_r2_x", "oc_rb_bot", "oc_r2_len", zc="cast_z")
    under("r3", rear, "oc_r3_x", "oc_rb_bot", "oc_r3_len", zc="cast_z")

    # heart: the beams are pinned, not bonded (Darren 2026-12-09, design/option-c-backbone/locking-screws/). An ISO 7379
    # shoulder bolt crosses each pin station: head in a counterbore on the mag side, shoulder through the heart wall, the
    # beam and the socket's far face (where its step bears), M5 thread through oc_nut_wall into an ISO 10511 nylock nut
    # held in a hex pocket. The holes are printed and reamed oc_pin_d through heart and beam together at assembly.
    # The front beam also gets one screw up from the underside into a T-nut (slid in from its rear end), which pulls it
    # onto the socket floor; the front pin is the only one, because X 150-200 is the IBU marking surface.
    for tag, x, yc in (("pin_f", "oc_pf_x", "oc_fb_y"), ("pin_r1", "oc_pr1_x", "oc_rb_y"), ("pin_r2", "oc_pr2_x", "oc_rb_y")):
        pin(b, main, beams, tag, x, yc)
    under("tf", main, "oc_tf_x", "oc_fb_bot", "oc_tf_len")
    # the heart has a rib in the bottom slot: open it round the screw (the T-nut sits behind the slot's lips)
    b.drill("tf_rib_hole", "oc_fb_bot + oc_rib_h + 1 mm", "oc_tf_x", "cap_screw_d", "oc_rib_h + 2 mm", (main,))

    joint(b, main, beams, "beams_to_main")


def hexagon(x, y, af):
    """Hexagon (flats top and bottom) of across-flats af (number, mm) round (x, y) expressions, for b.poly."""
    import math
    r = af / 2 / math.cos(math.pi / 6)
    return [(f"({x}) + ({r * math.cos(math.radians(a)):.4f} mm)", f"({y}) + ({r * math.sin(math.radians(a)):.4f} mm)")
            for a in range(0, 360, 60)]


def pin(b, occ, beams, tag, x, yc):
    """One ISO 7379 shoulder bolt across a beam in the heart (Z axis), head on the mag side. Z distances from the centre
    plane: the shoulder's step bears on the socket's far face at oc_w / 2 + oc_sock_fit; the head seats oc_pin_len
    further out on the head side; the nylock sits oc_nut_wall outside the far face."""
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    sg = "mag_side"
    face = "(oc_w / 2 + oc_sock_fit)"                 # the socket's side faces
    seat = f"(oc_pin_len - {face})"                   # head seat, head side
    nut0 = f"({face} + oc_nut_wall)"                  # nut's inner face, far side
    out = "(body_width / 2 + 2 mm)"

    def disc(name, d, z0, z1, target, op, hexd=None):
        """Round (or hexagonal) prism from z0 to z1 (signed expressions) at (x, yc)."""
        with b.at(target):
            sk = b.sketch(name)
            if hexd:
                b.poly(sk, hexagon(x, yc, hexd))
            else:
                b.circle(sk, x, yc, d)
            b.done(sk)
        kw = {"bodies": [b.body("main")]} if op == CUT else {}
        b.extrude(target, sk.profiles.item(0), op, start=z0, dist=f"({z1}) - ({z0})", name=name, **kw)

    near, far = (lambda e: f"{sg} * {e}"), (lambda e: f"-{sg} * {e}")
    # cuts in the heart
    disc(f"{tag}_shoulder_hole", "oc_pin_d", far(face), near(seat), occ, CUT)
    disc(f"{tag}_counterbore", "oc_pin_cb", near(seat), near(out), occ, CUT)
    disc(f"{tag}_thread_hole", "cap_screw_d", far(f"({face} - 1 mm)"), far(nut0), occ, CUT)
    disc(f"{tag}_nut_pocket", None, far(nut0), far(out), occ, CUT, hexd=b.ev("oc_nut_af + 2 * oc_nut_fit") * 10)
    # the bought parts (the shoulder is drawn 0.05 under size, so it sits clear of its reamed hole)
    disc(f"hw_{tag}_shoulder", "oc_pin_d - 0.05 mm", far(face), near(seat), beams, NEW)
    disc(f"hw_{tag}_head", "oc_pin_head_d", near(seat), near(f"({seat} + oc_pin_head_h)"), beams, NEW)
    disc(f"hw_{tag}_thread", "5 mm", far(face), far(f"({face} + oc_pin_thread)"), beams, NEW)
    disc(f"hw_{tag}_nut", None, far(nut0), far(f"({nut0} + oc_nut_h)"), beams, NEW, hexd=b.ev("oc_nut_af") * 10)
