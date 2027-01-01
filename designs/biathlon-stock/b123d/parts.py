"""Forestock, hand stop, rear stock, bungee clamp, bolt caps, marking and the bought parts in build123d, stage by stage.
The heart (main body + cradle + lower unit) is in heart.py; side-outline and beam-section expressions are in outline.py
and sections.py.

Two switches follow the code history, so the same code can rebuild the oc8 reference exactly and the current
design: zero_support (PR 55's D1-D4, D6) and fuse_handstop (r55 fused hand stop, dropped by D4).
"""

from __future__ import annotations

import math
from pathlib import Path

import build123d as bd
from build123d import Pos, Vector

import action_template as AT
import design_params as DP
import kernel as K
import ops as Q
from heart import O, OC
from kernel import box, cyl_y, cyl_z, face_xy, face_yz_sketch, one, prism_sym, prism_x


class Flags:
    def __init__(self, zero_support=True, fuse_handstop=False, split_lower=False, as_built=False, option_d=False, solid_bar=False):
        self.zero_support = zero_support
        self.option_d = option_d and not as_built   # Darren 2026-12-14: build style D (design_params.OPTION_D), on by default
        self.solid_bar = solid_bar and not as_built    # Darren 2026-12-30 (#132): solid tapped rear bar (design_params.SOLID_BAR)
        self.fuse_handstop = fuse_handstop
        self.split_lower = split_lower      # Darren 2026-12-11: guard, block and grip print apart (grip_guard + standing_block)
        self.as_built = as_built            # the oc8 reference: every code change since oc8 (PR 60 onward) is off


def outline_face(p):
    pts = [(p.ev(x), p.ev(y)) for x, y in O.outline_points()]
    return pts, face_xy(pts, {0: p.top_hook_radius, 20: p.hook_radius, 21: p.buttplate_curve_radius})


def _ch(p, ribs, yc, zc="0 mm", fit="oc_fit", roof=None):
    pts = [(p.ev(u), p.ev(v)) for u, v in OC.channel_points(yc, ribs, zc, fit, roof)]
    return face_yz_sketch(pts)


# ================================================================================================ forestock
def forestock(p, R, F, mark_lines=None):
    pts, outline = outline_face(p)
    region = outline & face_xy([(p.front_split, -400), (p.forend_tip + 100, -400), (p.forend_tip + 100, 200), (p.front_split, 200)])
    f = one(prism_sym(region.faces()[0] if hasattr(region, "faces") else region, p.body_width))
    # Fusion rounds the four corners, then chamfers the belly along its tangent chain, which there ends before the
    # nose round (PT10). OCCT would carry the chamfer on round the nose and along the top, so the belly is chamfered
    # before the nose corners are rounded: the chain then stops at the sharp nose corner, as Fusion's does.
    for i, r in ((12, p.belly_sweep_r), (13, p.belly_sweep_r)):
        f = R.fillet(f, Q.corner_edges(f, *pts[i]), r, f"fore_corner_{i}")
    f = Q.belly(f, R, "fore", (-p.forend_depth, -p.forend_fore_depth), p.body_width / 2, p.belly_w, p.belly_h)
    for i, r in ((9, p.tip_round), (10, p.tip_round + p.body_round)):
        f = R.fillet(f, Q.corner_edges(f, *pts[i]), r, f"fore_corner_{i}")
    f = R.fillet(f, Q.round_faces(f, p.body_width / 2, facets=True, skip_x=(p.front_split,)), p.body_round, "fore_round")

    f = AT.template_for(p).cut_barrel(f)      # barrel channel: the action template's (action_template.py)

    f = mags_top(p, R, F, f)
    if F.option_d:
        f = option_d_panels(p, R, f, "forestock")
    pre = f
    n0 = len(R.notes)
    f = harness(p, R, F, f)
    if mark_lines is None:
        return f
    try:
        return marking(p, f, mark_lines)
    except (RuntimeError, ValueError) as e:
        if not any("harness boss built on its own" in n for n in R.notes[n0:]):
            raise
        # range sweep 2026-12-13 (AG 350 / AH 445): after the harness fallback OCCT can't cut the name on the far side;
        # cut it first, then add the harness. Same shape, other order.
        R.notes.append(f"name marked before the harness boss ({e})")
        return harness(p, R, F, marking(p, pre, mark_lines))


def option_d_panels(p, R, f, part):
    """Option D sample (Darren 2026-12-13): recessed panels where the BESO panel proposal pressed the faces in
    (design_params.OPTION_D_PANELS, the entries for `part`). Same construction as the rear panel: an outline on the
    side plane, cut `depth` in with walls leaning wall_ang, rim and floor blended. The forestock prints upright (+X up):
    walls facing the joint are 45 degree overhangs, floors vertical. The main body prints face side down, so its
    panel is on the mag side (up): its floor faces up and its walls lean 45 degrees."""
    D = DP.OPTION_D_PANELS
    t = math.degrees(p.ev(D["wall_ang"])) if p.ev(D["wall_ang"]) < 2 else p.ev(D["wall_ang"])
    for name, spec in D.items():
        if not isinstance(spec, dict) or spec["part"] != part:
            continue
        if "top" in spec:
            f = side_panel(p, R, f, name, spec)
            continue
        q = {k: (p.ev(v) if k not in ("sides", "part") else v) for k, v in spec.items()}
        tq = math.degrees(q["taper"]) if "taper" in q and q["taper"] < 2 else q.get("taper", t)   # per-panel wall lean
        bl = q.get("blend", p.ev(D["blend"]))
        c = q["corner_r"]
        fx = face_xy([(q["x0"], q["y0"]), (q["x1"], q["y0"]), (q["x1"], q["y1"]), (q["x0"], q["y1"])])
        fx = bd.offset(bd.offset(fx, -c, kind=bd.Kind.ARC).faces()[0], c, kind=bd.Kind.ARC).faces()[0]
        sides = {"face": (p.face_side,), "mag": (p.mag_side,)}.get(q["sides"], (1, -1))
        for sg in sides:
            sg = 1 if sg > 0 else -1
            zf = sg * p.body_width / 2
            top = Pos(0, 0, zf) * fx
            cut = bd.extrude(top, amount=q["depth"], dir=(0, 0, -sg), taper=tq)
            cap = bd.extrude(top, amount=10, dir=(0, 0, sg))
            f = K.cut(f, K.fuse(cut, cap))
            x0, x1, y0, y1 = q["x0"] - 1, q["x1"] + 1, q["y0"] - 1, q["y1"] + 1
            for z in (zf - sg * q["depth"], zf):
                es = [e for e in f.edges() if all(abs(v.Z - z) < 1e-3 for v in Q.ends(e)) and x0 < K.mid(e).X < x1
                      and y0 < K.mid(e).Y < y1 and K.sharp(e, f)]
                for rr in (bl, bl / 2):
                    s = R._try(f, es, rr)
                    if s is not None:
                        f = s
                        break
                else:
                    R.square.append(f"option_d_{name}_{sg}: blend left square at z {z:g}")
            R.notes.append(f"option D {name} ({'+' if sg > 0 else '-'}Z): {fx.area / 100:.1f} cm2, {q['depth']:g} mm deep")
    return f.clean() if hasattr(f, "clean") else f


def side_panel(p, R, f, name, q):
    """Main body side panel (design_params.OPTION_D_PANELS["main_side"], Darren 2026-12-14): an outline from a top and a
    bottom line, convex corners rounded corner_r and concave ones s_r (each step an S of two rounds); floor depth
    `depth` from x_flat forward, easing linearly to depth_rear at the rear end; top wall leaning top_wall degrees
    (the main body prints bottom down, so that wall is an overhang), the other walls square."""
    top, bot = q["top"], q["bottom"]
    c, s_r = q["corner_r"], q["s_r"]

    def rounded(pts):
        fx = face_xy(pts)
        fx = bd.offset(bd.offset(fx, -c, kind=bd.Kind.ARC).faces()[0], c, kind=bd.Kind.ARC).faces()[0]
        return bd.offset(bd.offset(fx, s_r, kind=bd.Kind.ARC).faces()[0], -s_r, kind=bd.Kind.ARC).faces()[0]

    fx = rounded(top + bot)
    for (a, b, lo, hi), r in q.get("small_corners", []):      # a tighter round on one corner: a rounded patch over it
        patch = face_xy([(a, lo), (b, lo), (b, hi), (a, hi)])
        patch = bd.offset(bd.offset(patch, -r, kind=bd.Kind.ARC).faces()[0], r, kind=bd.Kind.ARC).faces()[0]
        with bd.BuildSketch() as sk:
            bd.add(fx)
            bd.add(patch)
        fx = sk.sketch.faces()[0]
    # the same top line run on past both ends and closed far below: tapered, it gives the leaning top wall only
    (xf, yf), (xr, yr) = top[0], top[-1]
    fxt = rounded([(xf + 40, yf)] + top + [(xr - 40, yr), (xr - 40, -150), (xf + 40, -150)])
    d, dr, xs = q["depth"], q["depth_rear"], q["x_flat"]
    xr0 = min(x for x, _ in top + bot)
    zd = lambda x: d if x >= xs else dr + (d - dr) * (x - xr0) / (xs - xr0)
    hw = p.body_width / 2
    lo_y = min(y for _, y in bot) - 5
    hi_y = max(y for _, y in top) + 5
    for sg in (1, -1):
        zf = sg * hw
        dep = d + 1
        straight = one(K.fuse(bd.extrude(Pos(0, 0, zf) * fx, amount=dep, dir=(0, 0, -sg)),
                          bd.extrude(Pos(0, 0, zf) * fx, amount=10, dir=(0, 0, sg))))
        lean = one(K.fuse(bd.extrude(Pos(0, 0, zf) * fxt, amount=dep, dir=(0, 0, -sg), taper=q["top_wall"]),
                      bd.extrude(Pos(0, 0, zf) * fxt, amount=10, dir=(0, 0, sg))))
        xa, xb = xf + 60, xr0 - 60
        floor = Q.slab_y([(xa, sg * (hw - zd(xa))), (xs, sg * (hw - d)), (xb, sg * (hw - zd(xb))),
                          (xb, sg * (hw + 20)), (xa, sg * (hw + 20))], lo_y - 20, hi_y + 20)
        cut = one(one(straight.intersect(lean)).intersect(floor))
        f = K.cut(f, cut)
        x0, x1 = xr0 - 1, xf + 1
        inbox = lambda e: (x0 < K.mid(e).X < x1 and lo_y < K.mid(e).Y < hi_y
                           and fx.distance_to(Vector(K.mid(e).X, K.mid(e).Y, 0)) < 0.5)   # on the panel only
        faces = f.faces()

        def on_lean(e):
            # OCCT can't blend the tapered top wall's edges; that wall meets the face and floor at 135 degrees, soft
            # enough to stay as is (2026-12-14)
            mid = K.mid(e)
            for fc in faces:
                if any(x.is_same(e) for x in fc.edges()):
                    try:
                        n = fc.normal_at(mid)
                    except Exception:
                        continue
                    if 0.3 < abs(n.Y) < 0.95:
                        return True
            return False

        rim = [e for e in f.edges() if inbox(e) and all(abs(v.Z - zf) < 1e-3 for v in Q.ends(e)) and K.sharp(e, f)]
        rim = [e for e in rim if not on_lean(e)]
        for rr in (q["rim_blend"], q["rim_blend"] / 2):
            t = R._try(f, rim, rr)
            if t is not None:
                f = t
                break
        else:
            R.square.append(f"option_d_{name}_{sg}: rim blend left square")
        inner = [e for e in f.edges() if inbox(e) and all(hw - d - 0.05 < abs(v.Z) < hw - dr + 0.05 for v in Q.ends(e))
                 and abs(abs(K.mid(e).Z) - hw) > 0.3 and K.sharp(e, f)]
        faces = f.faces()
        inner = [e for e in inner if not on_lean(e)]
        for rr in (q["floor_blend"], q["floor_blend"] / 2):
            t = R._try(f, inner, rr)
            if t is not None:
                f = t
                break
        else:
            R.square.append(f"option_d_{name}_{sg}: floor blend left square")
        R.notes.append(f"option D {name} ({'+' if sg > 0 else '-'}Z): {fx.area / 100:.1f} cm2, {dr:g} to {d:g} mm deep")
    return f.clean() if hasattr(f, "clean") else f


def mags_top(p, R, F, f):
    """forestock.mags_top: option C top-loading spare-mag slots in a raised pad on the mag side."""
    t = p.mag_slot_tilt
    ct, st = math.cos(t), math.sin(t)
    top = p.stock_top_y
    sgn = 1 if p.mag_side > 0 else -1

    def pt(xc, w, d):
        return (xc + w * ct - d * st, top - w * st - d * ct)

    px0 = p.mag_holder_start - p.mag_slot_depth * st - p.mag_pad_end
    px1 = p.mag_holder_start + p.mag_holder_count * p.mag_slot_len + (p.mag_holder_count - 1) * p.mag_holder_wall + p.mag_pad_end
    py0 = top - p.mag_slot_depth - p.oc_mag_floor
    pad = Q.slab_z([(px0, py0), (px1, py0), (px1, top), (px0, top)], sgn * (r0 := p.barrel_r + 0.5), sgn * p.mag_mouth_z)
    f = K.fuse(f, pad)
    low = [e for e in f.edges() if (xy := Q.z_edge(e)) and abs(xy[1] - py0) < 0.01
           and (abs(xy[0] - px0) < 0.01 or abs(xy[0] - px1) < 0.01) and K.sharp(e, f)]
    f = R.fillet(f, low, p.mag_pad_r, "mag_pad_corners", split=False)
    if F.zero_support:
        # 45 degree chamfer cut into the pad's rear end (prints upright, +X up): it was a wedge added behind the pad,
        # which read as a separate block (Darren 2026-12-10). Cut before the pad rounds so they blend it in.
        zb, zt_, h = p.body_width / 2, p.mag_mouth_z, p.mag_mouth_z - p.body_width / 2
        tri = [(px0 - 1, zb), (px0, zb), (px0 + h + 1, zt_ + 1), (px0 - 1, zt_ + 1)]
        f = K.cut(f, Q.slab_y([(x, sgn * z) for x, z in tri], py0 - 1, top + 1))
    bx0, bx1, by0, by1 = px0 - 0.1, px1 + 0.1, py0 - 0.1, top + 0.1

    def off_pad(e):
        m = K.mid(e)
        return not (m.Z * sgn > 0 and bx0 < m.X < bx1 and by0 < m.Y < by1)
    f = R.fillet(f, Q.round_faces(f, p.mag_mouth_z, skip=off_pad), p.mag_pad_round, "mag_pad_round")

    z0 = sgn * p.oc_mag_z0
    zin = lambda d: z0 - sgn * d        # toward the centre plane

    def quad(xc, w0, w1, d0, d1):
        return [pt(xc, w0, d0), pt(xc, w1, d0), pt(xc, w1, d1), pt(xc, w0, d1)]

    for i in range(round(p.mag_holder_count)):
        xc = p.mag_holder_start + p.mag_slot_len / 2 + i * (p.mag_slot_len + p.mag_holder_wall)
        # slot: the cut's four long edges (along the slot axis) rounded mag_slot_r = a cutter with rounded edges.
        # Local frame: x along the slot (w), y along its axis going in (from d = -6), z = -Z.
        zl = (0, p.mag_slot_h) if sgn < 0 else (-p.mag_slot_h, 0)
        sl = box(-p.mag_slot_len / 2, p.mag_slot_len / 2, 0, p.mag_slot_depth + 6, *zl)
        sl = sl.fillet(p.mag_slot_r, [e for e in sl.edges() if K.along(e, "y")])
        sl = sl.moved(bd.Location(bd.Plane(origin=(*pt(xc, 0, -6), z0), x_dir=(ct, -st, 0), z_dir=(0, 0, -1))))
        f = K.cut(f, sl)
        rq = quad(xc, -(p.mtab_w / 2 + p.mtab_slit), p.mtab_w / 2 + p.mtab_slit, p.mtab_d0 - p.mtab_slit, p.mtab_d0 + p.mtab_len)
        f = K.cut(f, Q.slab_z(rq, z0, zin(p.mtab_t + p.mtab_gap)))
        tq = quad(xc, -p.mtab_w / 2, p.mtab_w / 2, p.mtab_d0, p.mtab_d0 + p.mtab_len + 1)
        f = K.fuse(f, Q.slab_z(tq, z0, zin(p.mtab_t)))
        nx, ny = pt(xc, 0, p.mnub_depth)
        f = K.fuse(f, Q.sphere((nx, ny, sgn * (p.oc_mag_z0 - (p.mnub_d / 2 - p.mnub_proud))), p.mnub_d))
        # second, fixed nub on the outer wall: the mag has an indent on both faces (Darren 2026-12-15)
        f = K.fuse(f, Q.sphere((nx, ny, sgn * (p.oc_mag_z0 + p.mag_slot_h + (p.mnub_d / 2 - p.mnub_proud))), p.mnub_d))
    zlo, zhi = p.oc_mag_z0 - 0.01, p.oc_mag_z0 + p.mag_slot_h + 0.01
    mx0, mx1 = p.mag_holder_start - 3, px1 - 2
    mouth = [e for e in f.edges() if all(abs(v.Y - top) < 1e-3 for v in (*Q.ends(e), K.mid(e)))
             and mx0 < K.mid(e).X < mx1 and zlo <= K.mid(e).Z * sgn <= zhi and K.sharp(e, f)]
    f = R.fillet(f, mouth, p.oc_mag_lead, "mag_slot_lead_in", split=False)
    return f


def ramp(p, f, x_face, z_base, z_top, y0, y1, sgn, op="join"):
    """forestock.ramp (zero-support D3): a 45 degree wedge below a butt-facing step, or a 45 degree chamfer off an
    edge's outer corner. z values are distances from the centre plane on side sgn."""
    h = z_top - z_base
    if op == "join":
        pts = [(x_face - h, z_base), (x_face, z_top), (x_face + 0.1, z_top), (x_face + 0.1, z_base - 0.5), (x_face - h, z_base - 0.5)]
    else:
        pts = [(x_face - 0.1, z_base - 0.1), (x_face + h + 0.1, z_top + 0.1), (x_face - 0.1, z_top + 0.1)]
    s = Q.slab_y([(x, sgn * z) for x, z in pts], y0, y1)
    return K.fuse(f, s) if op == "join" else K.cut(f, s)


def harness(p, R, F, f):
    """forestock.py harness module: raised boss with the T-slot on the side away from the mags."""
    aw = -1 if p.mag_side > 0 else 1                 # sign of the harness side
    hx, hy = p.harness_front_position, p.mini_y
    x_stop = hx + p.mini_block_len / 2 + 0.5
    x_lips = hx - p.mini_block_len / 2 - 1
    x_end = hx - p.mini_block_len / 2 - p.mini_entry_len
    # Darren card 2026-12-14: the rear end is a 45 degree chamfer cut into a longer boss (it prints muzzle up, so the
    # rear face points down), rounded in by the boss rounds; it replaces the D3 wedge, which read as an added block
    chamfer = F.zero_support and not F.as_built and "mini_rear_wall" in p.rows
    x_rear = x_end - (p.mini_rear_wall + p.mini_boss_h if chamfer else p.mini_wall)
    half = p.mini_track_w / 2 + p.mini_wall
    low = p.mini_track_w / 2 + p.oc_boss_low
    zf, zt = p.body_width / 2, p.body_width / 2 + p.mini_boss_h
    boss = box(x_rear, x_stop + p.mini_wall, hy - low, hy + half, aw * zf, aw * zt)
    zl = aw * (zt - p.mini_lip_t)
    nw = p.mini_neck_w / 2 + p.fit_slide
    mk_cuts = lambda: (box(x_end, x_stop, hy - p.mini_track_w / 2, hy + p.mini_track_w / 2, zl, zl - aw * p.mini_track_h),
                       Q.round_box_z(x_end, hx + p.mini_neck_w / 2, hy - nw, hy + nw, aw * zt,
                                     aw * (zt - p.mini_lip_t - 0.1),
                                     p.mini_neck_r if "mini_neck_r" in p.rows else p.mini_neck_w / 2 - 0.5),
                       box(x_end, x_lips, hy - p.mini_track_w / 2, hy + p.mini_track_w / 2, aw * zt, aw * (zt - p.mini_lip_t - 0.1)))
    cuts = mk_cuts()

    def boss_ends(s):
        """Rear chamfer (when chamfer), corner rounds, then the rim round over the top edges."""
        corners = (x_rear, x_stop + p.mini_wall)
        if chamfer:
            h = zt - zf
            tri = [(x_rear, zf), (x_rear + h + 1, zt + 1), (x_rear - 1, zt + 1), (x_rear - 1, zf)]
            s = K.cut(s, Q.slab_y([(x, aw * z) for x, z in tri], hy - low - 1, hy + half + 1))
            corners = corners[1:]
            # the chamfer's two side edges: on the 45 degree plane, neither at the side face nor at the top
            on = lambda v: abs((v.X - x_rear) - (abs(v.Z) - zf)) < 1e-3 and zf + 1e-3 < abs(v.Z) < zt + 1e-3
            sides = [e for e in s.edges() if all(on(v) for v in (*Q.ends(e), K.mid(e))) and not K.along(e, "y")
                     and abs(K.mid(e).Y - hy) > 1]
        else:
            sides = []
        bc_ = sides + [e for x in corners for y in (hy - low, hy + half)
                       for e in Q.corner_edges(s, x, y, 1e-3) if K.sharp(e, s)]
        s = R.fillet(s, bc_, p.mini_boss_corner, "harness_boss_corners", split=False)
        rim = [e for e in s.edges() if K.sharp(e, s) and all(abs(abs(v.Z) - zt) < 1e-3 for v in Q.ends(e))]
        return R.fillet(s, rim, p.mini_boss_round, "harness_boss_round", split=False)

    f0 = f
    try:
        f = K.fuse(f, boss)
        f = boss_ends(f)
        for c in cuts:
            f = K.cut(f, c)
        if F.zero_support and not chamfer:
            f = ramp(p, f, x_end - p.mini_wall, p.body_width / 2 - 0.5, zt, hy - low + p.mini_boss_corner,
                     hy + half - p.mini_boss_corner, aw)
        if not f.is_valid:
            raise RuntimeError("harness boss left an invalid forestock")
    except (RuntimeError, ValueError) as e:      # OCCT: invalid result, or a null shape (AG 350 / AH 445)
        # Range sweep (2026-12-12): at some harness positions (AH about 430 to 446 with AG 350) OCCT leaves the
        # forestock invalid. The boss and its T-slot lie wholly outside the forestock's side face, so finish the boss
        # on its own (same rounds, same cuts) and fuse it on: the same shape, built in another order.
        R.notes.append(f"harness boss built on its own ({e})")
        b = boss_ends(boss)
        for c in mk_cuts():                          # fresh tools: a failed boolean above can spoil the old ones
            b = K.cut(b, c)
        if F.zero_support and not chamfer:
            b = ramp(p, b, x_end - p.mini_wall, p.body_width / 2 - 0.5, zt, hy - low + p.mini_boss_corner,
                     hy + half - p.mini_boss_corner, aw)
        # a coincident face: nudge the finished boss along the stock, then up or down (at most 0.1 mm, far below
        # print accuracy; AG 355 / AH 430 needed the vertical nudge, Mac app test 2026-12-13)
        nudges = [(0.0, 0.0)] + [(d, 0.0) for d in (0.05, -0.05, 0.1, -0.1)] + [(0.0, d) for d in (0.05, -0.05, 0.1, -0.1)]
        for dx, dy in nudges:
            try:
                f = K.fuse(f0, Pos(dx, dy, 0) * b if (dx or dy) else b)
            except (RuntimeError, ValueError):
                continue
            if f.is_valid and K.fine_volume(f) > K.fine_volume(f0) + 0.5 * b.volume:   # OCCT can drop the boss
                if dx or dy:
                    R.notes.append(f"harness boss nudged {dx:+g} mm along, {dy:+g} mm up (kernel)")
                break
        else:
            raise RuntimeError(f"harness boss at X {hx:g}: the forestock is not a valid solid either way")
        # no lip chamfer (Darren 2026-12-10): it thinned the lips under the block's rear 4 mm (harness-lips check);
        # the lip end prints as a 1.6 mm bridge without support
    return f


# ================================================================================================ hand stop
def hand_stop(p, R, trim=True):
    """trim (since template phase 2, 2026-12-12; off for the oc8 as-built rebuild): the stop's top edges stop on one
    symmetric line, hs_edge_drop above the forend underside, outboard of where the belly facet crosses it. Before, the
    nest cut ran the stop's top up the facet to its side wall, a 0.4 mm feather lip that differed left to right (the
    mag pad's flat on one side, the bare facet on the other) and tore the right-handed mesh. The face is a hidden
    joint face under the forestock."""
    hp, ffd = p.handstop_position, -p.forend_fore_depth
    hs_top, hs_bot = ffd + p.belly_h + 2, p.hs_bot_y
    toe, top = (hp + p.handstop_length, hs_bot), (p.tip_sweep_x, ffd)
    way = K.away(top, toe, (p.tip_sweep_x, ffd - p.hs_sweep_r))
    prof = [(hp, hs_top), (p.tip_sweep_x, hs_top), top, toe, (hp, hs_bot)]
    h = one(prism_sym(face_xy(prof, {2: (p.hs_sweep_r, way)}), p.hs_width))
    h = R.fillet(h, Q.corner_edges(h, *toe), p.hs_toe_r, "hand_stop_toe")
    rear = [e for e in h.edges() if K.along(e, "y") and abs(K.mid(e).X - hp) < 0.01
            and abs(abs(K.mid(e).Z) - p.hs_width / 2) < 0.01 and K.sharp(e, h)]
    h = R.fillet(h, rear, p.hs_rear_r, "hand_stop_rear")
    h = R.fillet(h, Q.round_faces(h, p.hs_width / 2, skip_y=(hs_top, hs_bot),
                                  skip=lambda e: max(v.Y for v in Q.ends(e)) > ffd + 0.01), p.hs_round, "hand_stop_round")

    def pocket(y, x_end, r, hgt):
        xr, xc = hp - 1, x_end - r
        w = bd.Wire([bd.Edge.make_line((xr, y, -r), (xc, y, -r)),
                     bd.Edge.make_three_point_arc((xc, y, -r), (xc + r, y, 0), (xc, y, r)),
                     bd.Edge.make_line((xc, y, r), (xr, y, r)), bd.Edge.make_line((xr, y, r), (xr, y, -r))])
        return bd.Solid.extrude(bd.Face(w), Vector(0, hgt, 0))
    h = K.cut(h, pocket(p.sling_slot_y, p.sling_tip_x, p.sling_slot_r, p.sling_slot_h))
    h = K.cut(h, pocket(p.sling_chan_y, p.sling_hole_x + p.sling_chan_w / 2, p.sling_chan_w / 2, p.sling_chan_h))
    if trim:
        ye = ffd + p.hs_edge_drop
        ze = p.body_width / 2 - p.belly_w + p.hs_edge_drop * p.belly_w / p.belly_h      # the facet crosses ye here
        for sg in (1, -1):
            z0, z1 = sorted((sg * ze, sg * (p.hs_width / 2 + 1)))
            h = K.cut(h, box(hp - 1, p.tip_sweep_x + 1, ye, hs_top + 1, z0, z1))     # the stop's top runs to tip_sweep_x
        h = one(h.clean())
    return h


def hand_stop_key(p, R, hs, fore):
    """option_c.py, zero-support D4: key on the separate hand stop, pocket in the forestock's underside."""
    kx0, kx1 = p.sling_hole_x - p.hs_key_l / 2, p.sling_hole_x + p.hs_key_l / 2
    y0 = -p.forend_fore_depth - 1
    key = Q.round_box_y(kx0, kx1, -p.hs_key_w / 2, p.hs_key_w / 2, y0, y0 + p.hs_key_h + 1, 0)
    hs = K.fuse(hs, key)
    hs = R.fillet(hs, K.cut_corner_edges(hs, key), 2.5, "hand_stop_key_corners", split=False)
    g = p.hs_key_fit
    pk = box(kx0 - g, kx1 + g, y0, y0 + p.hs_key_h + g + 1, -(p.hs_key_w / 2 + g), p.hs_key_w / 2 + g)
    fore = K.cut(fore, pk)
    fore = R.fillet(fore, K.cut_corner_edges(fore, pk), 2, "hand_stop_key_pocket_corners", split=False)
    return hs, fore


# ================================================================================================ option C fasteners
class Kit:
    """Bought and printed loose parts made along the way: hardware_beams (profiles + screws), bolt_caps, hardware_bought."""

    def __init__(self):
        self.beams = []
        self.caps = []
        self.bought = []


def _cap_y(p, x, zc, c0):
    """Cap from c0 up by oc_cap_t (a screw from below), with its bead."""
    c = cyl_y(x, zc, p.oc_cap_d, c0 + p.oc_cap_t, p.oc_cap_t)
    yb = c0 + p.oc_cap_t / 2 - p.oc_cap_bead_h / 2
    return K.fuse(c, cyl_y(x, zc, p.oc_cap_d + 2 * p.oc_cap_bead, yb + p.oc_cap_bead_h, p.oc_cap_bead_h))


def under(p, kit, parts, x, bot, length, zc=0.0, cap=True, cut=True):
    """option_c.under: DIN 7984 M5 up from the underside into the beam's bottom slot. Cuts every solid in parts."""
    seat = bot + p.oc_tip - length
    cutters = [cyl_y(x, zc, p.cap_screw_d, bot + 1, length - p.oc_tip + 1), cyl_y(x, zc, p.cap_head_d + 1, seat, 15)]
    kit.beams += [cyl_y(x, zc, p.cap_head_d, seat, p.cap_head_h), cyl_y(x, zc, 5, seat + length, length)]
    if cap:
        c0 = seat - p.cap_head_h - p.oc_cap_gap - p.oc_cap_t
        cutters.append(cyl_y(x, zc, p.oc_cap_groove_d, c0 + p.oc_cap_t / 2 + p.oc_cap_groove_h / 2, p.oc_cap_groove_h))
        kit.caps.append(_cap_y(p, x, zc, c0))
    if cut:
        for c in cutters:
            parts = [K.cut(s, c) for s in parts]
    return parts


def side(p, kit, s, x, y, length, sg, zc=0.0, out=None, inner=None, cap=True, cut=True):
    """option_c.side: DIN 7984 M5 from the side into the beam's side slot (sg = +1 / -1)."""
    out = p.body_width / 2 + 2 if out is None else out
    inner = p.oc_w / 2 - 1 if inner is None else inner
    seat = p.oc_w / 2 - p.oc_tip + length
    z = lambda d: zc + sg * d
    if cut:
        s = K.cut(s, cyl_z(x, y, p.cap_screw_d, z(inner), z(seat)))
        s = K.cut(s, cyl_z(x, y, p.cap_head_d + 1, z(seat), z(out)))
    kit.beams += [cyl_z(x, y, p.cap_head_d, z(seat), z(seat + p.cap_head_h)), cyl_z(x, y, 5, z(seat - length), z(seat))]
    if cap:
        c0 = seat + p.cap_head_h + p.oc_cap_gap
        g0 = c0 + p.oc_cap_t / 2 - p.oc_cap_groove_h / 2
        if cut:
            s = K.cut(s, cyl_z(x, y, p.oc_cap_groove_d, z(g0), z(g0 + p.oc_cap_groove_h)))
        b0 = c0 + p.oc_cap_t / 2 - p.oc_cap_bead_h / 2
        kit.caps.append(K.fuse(cyl_z(x, y, p.oc_cap_d, z(c0), z(c0 + p.oc_cap_t)),
                               cyl_z(x, y, p.oc_cap_d + 2 * p.oc_cap_bead, z(b0), z(b0 + p.oc_cap_bead_h))))
    return s


def tapped_holes(p):
    """[(axis, x, side)]: where each rear screw enters the solid rear bar. axis z: from the flank `side`; y: from below."""
    return [("z", x, sg) for x in (p.oc_hr_x, p.oc_r1_x) for sg in (1, -1)] + [("y", x, -1) for x in (p.lu_rs_x, p.oc_r2_x, p.oc_r3_x)]


def solid_bar(p):
    """r69's rear bar: a plain oc_w square bar with its tapping holes. The two side holes meet in the middle and go
    right through; the three from below stop at oc_rb_tap_depth."""
    h, y = p.oc_w / 2, p.oc_rb_y
    b = box(p.oc_rb_x0, p.oc_rb_x1, y - h, y + h, -h, h)
    for x in sorted({x for ax, x, _ in tapped_holes(p) if ax == "z"}):
        b = K.cut(b, cyl_z(x, y, p.oc_rb_tap_d, -h - 1, h + 1))
    for x in sorted({x for ax, x, _ in tapped_holes(p) if ax == "y"}):
        b = K.cut(b, cyl_y(x, 0, p.oc_rb_tap_d, y - h + p.oc_rb_tap_depth, p.oc_rb_tap_depth + 1))
    return b


def beams(p, kit, solid=False):
    for pre in ("oc_fb",) if solid else ("oc_fb", "oc_rb"):
        pts = [(p.ev(u), p.ev(v)) for u, v in OC.beam_points(f"{pre}_y")]
        sec = face_yz_sketch(pts)
        hole = bd.Face(bd.Wire([bd.Edge.make_circle(p.oc_bore_d / 2)])).moved(
            bd.Location(bd.Plane(origin=(0, p[f"{pre}_y"], 0), x_dir=(0, 0, -1), z_dir=(1, 0, 0))))
        kit.beams.append(prism_x(sec - hole, p[f"{pre}_x0"], p[f"{pre}_len"]))
    if solid:
        kit.beams.append(solid_bar(p))


def option_c_fore(p, R, F, kit, fore, hs):
    """option_c.py for the forestock: beam channel (+ D1 end roof), F1, F3, the sling bolt, F4; D4 key when the hand
    stop prints apart. hs is None when the hand stop is fused (r55)."""
    mag = "zp" if p.mag_side > 0 else "zn"
    fore = K.cut(fore, prism_x(_ch(p, ("yp", mag), "oc_fb_y"), p.front_split - 1, p.oc_fb_x1 + p.oc_end_gap - p.front_split + 1))
    if F.zero_support:
        fore = K.cut(fore, Q.frustum_x(p.oc_fb_x1 + p.oc_end_gap, p.oc_fb_y, 0, p.oc_w / 2 + p.oc_fit, p.oc_end_roof_f, 1))
    fore, = under(p, kit, [fore], p.oc_f1_x, p.oc_fb_bot, p.oc_f1_len)
    fore, = under(p, kit, [fore], p.oc_f3_x, p.oc_fb_bot, p.oc_f3_len)
    if hs is not None:
        hs, fore = hand_stop_key(p, R, hs, fore)
        fore, hs = under(p, kit, [fore, hs], p.sling_hole_x, p.oc_fb_bot, p.sling_bolt_len)
    else:
        fore, = under(p, kit, [fore], p.sling_hole_x, p.oc_fb_bot, p.sling_bolt_len)
    fore = side(p, kit, fore, p.harness_front_position, p.oc_fb_y, p.oc_f4_len, -p.mag_side,
                out=p.body_width / 2 + 0.5, cap=False)
    return fore, hs


def option_c_heart_hw(p, kit):
    """The heart's screws and caps (heart.py already cut their holes)."""
    for x, yc, sg in ((p.oc_hf_x, p.oc_fb_y, p.mag_side), (p.oc_hf_x, p.oc_fb_y, -p.mag_side),
                      (p.oc_hr_x, p.oc_rb_y, p.mag_side), (p.oc_hr_x, p.oc_rb_y, -p.mag_side)):
        side(p, kit, None, x, yc, p.oc_hs_len, sg, cut=False)
    under(p, kit, [], p.oc_tf_x, p.oc_fb_bot, p.oc_tf_len, cut=False)



def _hex_y(x, zc, af, y0, y1, turn=0):
    """Hexagonal prism along Y (corners on X, flats across Z; turn=30 puts the corners on Z), from y0 up to y1."""
    rc = af / math.sqrt(3)
    pts = [(x + rc * math.cos(math.radians(a + turn)), y0, zc + rc * math.sin(math.radians(a + turn))) for a in range(0, 360, 60)]
    f = bd.Face(bd.Wire.make_polygon(pts, close=True))
    return bd.Solid.extrude(f, bd.Vector(0, y1 - y0, 0))


def _tear_y(x, zc, d, y_top, depth, up):
    """Hole along Y (cyl_y) with a 45 degree teardrop roof toward up = (ux, uz), the print-up direction in XZ."""
    r = d / 2 * 1.01
    ux, uz = up
    px, pz = -uz, ux
    q = lambda a, b: Vector(x + a * ux + b * px, y_top, zc + a * uz + b * pz)
    s2 = math.sqrt(2)
    f = bd.Face(bd.Wire.make_polygon([q(r / s2, -r / s2), q(r * s2, 0), q(r / s2, r / s2), q(0, 0)], close=True))
    return K.fuse(cyl_y(x, zc, d, y_top, depth), bd.Solid.extrude(f, Vector(0, -depth, 0)))


def front_bed_chamfer(p, R, block):
    """Standing block printed on its front face: the front-bottom corner round (block_corner_r) starts tangent to
    the plate, so its first part overhangs. Fill under it up to the round's 45 degree tangent, a print chamfer that
    meets the round smoothly. The fill is cut to the block's own section (the block moved forward), so it follows
    the flare and the side rounds."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    bh, btop = -p.block_height, -p.guard_bottom
    fx0, fx1 = p.blk_front_x, p.blk_front_x - p.blk_front_rake
    L = math.hypot(fx1 - fx0, bh - btop)
    u = ((fx1 - fx0) / L, (bh - btop) / L)                    # down the front face
    nf = (-u[1], u[0]) if -u[1] > 0 else (u[1], -u[0])        # the front face's outward normal (+X side)
    for f in block.faces():
        ad = BRepAdaptor_Surface(f.wrapped)
        if ad.GetType() != GeomAbs_Cylinder:
            continue
        cyl = ad.Cylinder()
        c, r = cyl.Location(), cyl.Radius()
        if abs(cyl.Axis().Direction().Z()) < 0.99 or abs(r - p.block_corner_r) > 0.01 or c.X() < fx1 - 2 * r:
            continue
        s2 = math.sqrt(2)
        n45 = ((nf[0] + u[0]) / s2, (nf[1] + u[1]) / s2)
        e = 0.05                                                # just off the round, never tangent (OCCT)
        A = (c.X() + r * nf[0], c.Y() + r * nf[1])              # where the round leaves the front face
        T = (c.X() + (r + e) * n45[0], c.Y() + (r + e) * n45[1])
        sP = s2 * (r + e) - r                                   # the 45 degree line meets the front face here
        P = (A[0] + sP * u[0], A[1] + sP * u[1])
        A2 = (A[0] - 2 * u[0], A[1] - 2 * u[1])
        wedge = prism_sym(face_xy([A2, P, T, (c.X(), c.Y())]), 2 * p.body_width)
        fill = one(wedge & Pos(r, 0, 0) * block)
        return K.fuse(block, fill)
    if R is not None:
        R.square.append("front_bed_chamfer: corner round not found")
    return block


def trigger_floor_v(p, R, g):
    """The trigger opening's floor as a 45 degree V and the guard bow's underside following it, lu_bow_t thick (Darren
    2026-12-11, sketch approved): printed upside down the floor is a roof, so a flat one would hang. Each flank is the
    45 degree tangent to the opening's bottom corner round, so the round above it stays."""
    o = R.opening
    (fx, fy), rc = o["front"]
    rr = o["rear"][2]
    s2 = math.sqrt(2)
    # each flank is the 45 degree tangent to its corner round, measured on the part itself (mid-plane section)
    fl = o["floor"]
    pts = []
    for e in (g & bd.Plane.XY).edges():
        for k in range(41):
            v = e.position_at(k / 40)
            if fl - 0.3 < v.Y < fl + 2 * max(rr, rc):
                pts.append((v.X, v.Y))
    xm0 = (o["rear"][0][0] + fx) / 2
    rear_pts = [q for q in pts if q[0] < xm0 and q[0] > o["rear"][0][0] - 3]
    front_pts = [q for q in pts if q[0] > xm0 and q[0] < fx + rc + 1]
    e = 0.05                                                # just secant, never tangent (OCCT)
    cr = min(x + y for x, y in rear_pts) - e                # flanks: x + y = cr (rear), y - x = cf (front)
    cf = min(y - x for x, y in front_pts) - e
    yr_t = min(rear_pts, key=lambda q: q[0] + q[1])[1]
    yf_t = min(front_pts, key=lambda q: q[1] - q[0])[1]
    tr, tf = (cr - yr_t, yr_t), (yf_t - cf, yf_t)
    apex = ((cr - cf) / 2, (cr + cf) / 2)
    t = p.lu_bow_t * s2
    yb, ym = o["bottom"], -p.blk_mount_y
    ua = (apex[0], apex[1] - t)
    p1 = (cr - t - yb, yb)
    under = face_xy([p1, ua, (p.blk_rear_x, ym), (p.blk_rear_x, o["floor"]), (p1[0], o["floor"])])
    ub = prism_sym(under, p.guard_width)
    xa, xe, y0, zo, zi = R.taper                            # the rail's taper toward the grip runs through the bow too
    for sg in (1, -1):
        tri = bd.Face(bd.Wire.make_polygon([(xa, y0, sg * zo), (xe, y0, sg * zo), (xe, y0, sg * zi)]))
        ub = K.cut(ub, bd.Solid.extrude(tri, bd.Vector(0, yb - 30 - y0, 0)))
    g = K.fuse(g, ub)
    g = K.cut(g, prism_sym(face_xy([tr, apex, tf]), p.guard_width + 2))
    if R is not None:
        on = lambda e, q: abs(K.mid(e).X - q[0]) < 0.05 and abs(K.mid(e).Y - q[1]) < 0.05 and K.along(e, "z")
        g = R.fillet(g, [e for e in g.edges() if on(e, p1)], p.lu_bow_r, "bow_under_round")
        g = R.fillet(g, [e for e in g.edges() if on(e, ua)], p.lu_bow_r / 2, "bow_apex_round")
        hw = p.guard_width / 2
        side = [e for e in g.edges() if abs(abs(e.position_at(0).Z) - hw) < 1e-3 and abs(abs(e.position_at(1).Z) - hw) < 1e-3
                and p1[0] - 12 < K.mid(e).X < p.blk_rear_x + 0.5 and K.mid(e).Y < o["floor"] + 4 and K.sharp(e, g)
                and abs(K.mid(e).X + K.mid(e).Y - cr) > 0.2 and abs(K.mid(e).Y - K.mid(e).X - cf) > 0.2]   # V flanks stay
                # sharp-edged at the sides: a round there meshes open and, near the V's bottom, turns flat
        g = R.fillet(g, side, p.guard_round, "bow_side_round")
    return g


def lower_joint(p, kit, main, lower, R=None):
    """Grip guard printed apart, upside down on its flat top; standing block on a dovetail (Darren 2026-12-11).
    Card E (2026-12-11): a small sweep at the grip's back runs into a rear tab under the wrist and the grip guard's top plugs lu_pk_d into a
    pocket in the main body (heart.countersink). It is held at the rear by one DIN 7984 M5 up through the rear tab
    into a T-nut in the rear beam (Darren 2026-12-11 markup), and at the front by a hooked tab
    in a slot in the main body: hook the tab in, swing the grip up, tighten the bolt."""
    up = -1      # design Z of the main body's up side in print (print_export: right side down)
    top = p.wrist_under_y + p.lu_pk_d
    fs = p.fit_slide
    # rear (Darren 2026-12-11 markup): DIN 7984 M5 up from a capped counterbore in the grip's rear tab (not through
    # the grip) through the main body's floor into a T-nut in the rear beam's bottom slot
    x, L = p.lu_rs_x, p.lu_rs_len
    seat = p.oc_rb_bot + p.oc_tip - L
    yr = p.oc_rb_bot + p.oc_rib_h + 1                   # up through the slot's rib to the T-nut
    main = K.cut(main, _tear_y(x, 0, p.cap_screw_d, yr, yr - seat, (0, up)))
    lower = K.cut(lower, cyl_y(x, 0, p.cap_screw_d, top + 1, top + 1 - seat))
    c0 = seat - p.cap_head_h - p.oc_cap_gap - p.oc_cap_t
    lower = K.cut(lower, K.fuse(cyl_y(x, 0, p.cap_head_d + 1, seat, 40),
                                cyl_y(x, 0, p.oc_cap_groove_d, c0 + p.oc_cap_t / 2 + p.oc_cap_groove_h / 2, p.oc_cap_groove_h)))
    kit.caps.append(_cap_y(p, x, 0, c0))
    kit.beams += [cyl_y(x, 0, p.cap_head_d, seat, p.cap_head_h), cyl_y(x, 0, 5, seat + L, L)]
    # hooked tab on the leg's front, flush with the plug's top; bull-nosed so it turns in its slot while the grip
    # swings up; the slot's mouth has a 1 mm lead-in under it
    gx, tl, tt, tw, tf = p.guard_front_x, p.lu_tab_len, p.lu_tab_t, p.lu_tab_w, p.lu_tab_fit
    r = tt / 2
    tab = prism_sym(face_xy([(gx - 5, top), (gx + tl - r, top), (gx + tl - r, top - tt), (gx - 5, top - tt)],
                            {1: (r, -1)}), tw)
    lower = K.fuse(lower, tab)
    mx = gx + p.lu_pk_fit
    slot = box(gx - 3, gx + tl + tf, top - tt - tf, top + p.lu_pk_fit, -tw / 2 - tf, tw / 2 + tf)
    lead = prism_sym(face_xy([(gx - 3, top - tt - tf), (mx + 1, top - tt - tf), (gx - 3, top - tt - tf - mx - 4 + gx)]),
                     tw + 2 * tf)
    main = K.cut(main, K.fuse(slot, lead))
    # push-in plug in the rear bolt's washer hole, between the leg's top and the washer, round the bolt's head
    bx, y0 = p.act_screw_rear_x, top + p.lu_bp_gap
    y1 = -p.forend_depth + p.act_cbore - p.act_washer_t - p.lu_bp_gap
    bp = cyl_y(bx, 0, p.act_cbore_d - 2 * fs, y1, y1 - y0)
    bp = K.cut(bp, cyl_y(bx, 0, p.act_head_d + 2 * p.lu_bp_gap, y1 + 1, p.act_head_h + p.lu_bp_gap + 1))
    kit.caps.append(bp)
    # (no V floor since 2026-12-11: Darren's markup rejected it; supports inside the opening are fine)
    # the mount plate's rounded top side edges left a cove under the guard's flat sides; fill it so the side runs
    # straight down to the plate (Darren 2026-12-11 markup: smooth transition; printed upside down the cove's
    # lower round was a roof)
    hw, yg = p.guard_width / 2, -p.guard_bottom
    # (Darren 2026-12-11 markup: it ran out in a notch at the dip; it now runs on to the dip arc itself, so the side
    # stays one flat face up to the dip)
    dip = cyl_z(p.blk_dip_x, yg - p.blk_dip_d + p.blk_dip_r, 2 * p.blk_dip_r, -50, 50)   # the dip circle itself, so the fill meets the rounded dip face with no notch (2026-12-11 markup)
    for sg in (1, -1):
        cove = K.cut(box(p.blk_rear_x + 2, p.blk_front_x - 2, yg - p.guard_round, yg, sg * (hw - p.guard_round), sg * hw), dip)
        lower = K.fuse(lower, cove)
    # ahead of the 45 degree belly ramp the guard's leg top would be a ledge with a free front edge when printed
    # upside down: the main body takes that corner of the leg down to a 45 degree face (outside shape unchanged)
    # (2026-12-11: none when the ramp ends at the leg's front, as it does over the rear bolt)
    xe, yb = p.belly_ramp_x0 + p.belly_ramp, -p.forend_depth
    if xe < p.guard_front_x - 0.01:
        tp = prism_sym(face_xy([(xe, yb + 1), (xe, yb), (xe + 20, yb - 20), (xe + 40, yb - 20), (xe + 40, yb + 1)]),
                       p.guard_width + 2)
        rest = K.cut(lower, tp)
        tooth = K.cut(lower, rest)
        main, lower = K.fuse(main, tooth), rest
    guard, block = standing_block_split(p, kit, lower, R)
    return main.clean(), guard.clean(), block.clean()


def _dovetail(p, grow, x0, x1):
    """45 degree tail section on the mount line (YZ), grown by grow on every face, as a prism x0..x1."""
    ym, h, w = -p.blk_mount_y, p.lu_dv_h + grow, p.lu_dv_w / 2 + grow
    pts = [(-w, ym - 1), (-w, ym), (-w - h, ym + h), (w + h, ym + h), (w, ym), (w, ym - 1)]
    return prism_x(face_yz_sketch(pts), x0, x1 - x0)


def standing_block_split(p, kit, lower, R=None):
    """The standing block slides onto the guard's front from the muzzle end (Darren 2026-12-11, card: dovetail).
    Split on the fixed mount line (blk_mount_y, where the flare starts) back from the sweep's heel; ahead of the heel
    the block keeps its top (the finger dip) and its rear face there is the stop against the mount plate's front.
    A 45 degree tail on the block runs in a groove under the plate (lu_dv_*); one DIN 7984 M5 x lu_lock_len down
    from the sweep's top (hidden under the main body) through the plate into a nut in the tail locks it."""
    ym, xh = -p.blk_mount_y, p.blk_heel_x
    big = 300
    if R is not None and getattr(R, "leg_foot", None):
        # Darren 2026-12-12 (sliver markup): the dip stops at the mount, so the seam leaves the leg's foot (where
        # its front arc meets the block top) 30 degrees off vertical, rearward, down to the mount line: no part keeps
        # a thin edge (block corner 60 degrees, guard 120) and both seam faces are steeper than 45 in print
        xt, yt = R.leg_foot
        xb = xt - (yt - (ym - 1)) * math.tan(math.radians(30))
        top = face_xy([(xt, yt), (xb, ym - 1), (big, ym - 1), (big, yt + 18), (xt, yt + 18)])
        region = K.fuse(box(p.blk_rear_x, big, -big, ym, -big / 2, big / 2), prism_sym(top, big))
    elif R is not None and getattr(R, "sweep", None):
        # seam on the sweep arc's 45 degree tangent, straight down to the mount plate's front (Darren 2026-12-11 markup:
        # one smooth face from the guard's top to the block holder): the guard, printed upside down, keeps no face
        # flatter than 45; the block takes the lower sweep, so the fitted outside shape is unchanged
        hx, hy, sr = R.sweep
        # tangent at angle t on the arc (centre hx, hy + sr); 225 = the 45 degree tangent. On the finger dip (the leg
        # runs into it, Darren 2026-12-11) at 215: the guard keeps only dip wall steeper than 55 degrees and the seam
        # face itself is 55 degrees, so the guard printed upside down has margin there (a 45 degree seam grazed the
        # dip's 2 mm side rounds: the block's mesh opened or the guard kept a flatter sliver)
        t = math.radians(215 if abs(hx - p.blk_dip_x) < 1e-6 else 225)
        nx, ny = -math.cos(t), -math.sin(t)         # seam normal, toward the arc's centre
        cx, cy = hx, hy + sr
        e = 0.05                                    # just secant to the (concave) arc, never tangent (OCCT)
        k = nx * (cx + sr * math.cos(t)) + ny * (cy + sr * math.sin(t)) + e     # seam line nx x + ny y = k
        a = t - math.acos(1 - e / sr)
        xa = cx + sr * math.cos(a)                  # starts where it leaves the arc, so no step
        top = face_xy([(xa, 0), (xa, (k - nx * xa) / ny), ((k - ny * (ym - 1)) / nx, ym - 1), (big, ym - 1), (big, 0)])
        region = K.fuse(K.fuse(box(p.blk_rear_x, big, -big, ym, -big / 2, big / 2), prism_sym(top, big)),
                        box(xh, big, ym - 1, 0, -big / 2, big / 2))
    else:
        region = K.fuse(box(p.blk_rear_x - 10, big, -big, ym, -big / 2, big / 2), box(xh, big, ym - 1, 0, -big / 2, big / 2))
    if "lu_tab_len" in p.rows:      # the guard's hooked front tab stays on the guard (card 2026-12-11)
        region = K.cut(region, box(p.guard_front_x - 8, p.guard_front_x + p.lu_tab_len + 1,
                                   p.wrist_under_y + p.lu_pk_d - p.lu_tab_t - 1, 1, -big / 2, big / 2))
    block = one(lower & region)
    guard = K.cut(lower, region)
    # Darren 2026-12-11 markup: the rail's blend into the block's rear face left a sharp tip below the mount line on
    # the guard; the guard now ends on the mount line there (a visible seam against the block is fine)
    guard = K.cut(guard, box(p.blk_rear_x - 20, p.blk_rear_x + 1, -big, ym, -big / 2, big / 2))
    f = p.lu_dv_fit
    guard = K.cut(guard, _dovetail(p, f, p.lu_dv_x0 - f, xh + 1))
    # the tail ends before the finger dip's floor rises above it (the leg runs into the dip, 2026-12-11)
    x_tail = xh + 0.5
    dip_y = -p.guard_bottom - p.blk_dip_d + p.blk_dip_r        # dip circle centre
    dy = dip_y - (ym + p.lu_dv_h)
    if p.blk_dip_r > dy > 0:
        x_tail = min(x_tail, p.blk_dip_x - math.sqrt(p.blk_dip_r ** 2 - dy ** 2) - 0.5)
    block = K.fuse(block, _dovetail(p, 0, p.lu_dv_x0, x_tail))
    # lock (Darren 2026-12-12 markup): DIN 7984 M5 up from a capped recess in the block's underside, through the
    # tail into a DIN 562 square nut held in the MOUNT (the part it clamps the block to): the nut slides in from
    # the mount's rear face along a slot just above the dovetail groove's roof, before the block goes on
    x, fs = p.lu_ss_x, p.fit_slide
    tt = ym + p.lu_dv_h
    sq, m = p.lu_tb_nut_s, p.lu_tb_nut_m
    n0 = tt + p.lu_dv_fit + p.lu_lk_skin                   # slot floor: a skin over the groove's roof
    guard = K.cut(guard, box(p.blk_rear_x - 30, x + sq / 2 + fs, n0, n0 + m + 2 * fs, -sq / 2 - fs, sq / 2 + fs))
    tip = n0 + m + 2 * fs
    seat = tip - p.lu_ss_len
    guard = K.cut(guard, cyl_y(x, 0, p.cap_screw_d, n0 + 0.1, n0 + 0.1 - (ym - 2)))
    block = K.cut(block, cyl_y(x, 0, p.cap_screw_d, tt + 1, tt + 1 - seat))
    c0 = seat - p.cap_head_h - p.oc_cap_gap - p.oc_cap_t
    block = K.cut(block, K.fuse(cyl_y(x, 0, p.cap_head_d + 1, seat, 40),
                                cyl_y(x, 0, p.oc_cap_groove_d, c0 + p.oc_cap_t / 2 + p.oc_cap_groove_h / 2, p.oc_cap_groove_h)))
    kit.caps.append(_cap_y(p, x, 0, c0))
    kit.bought += [box(x - sq / 2, x + sq / 2, n0 + fs, n0 + fs + m, -sq / 2, sq / 2),
                   cyl_y(x, 0, p.cap_head_d, seat, p.cap_head_h), cyl_y(x, 0, 5, seat + p.lu_ss_len, p.lu_ss_len)]
    # Darren 2026-12-11: the front's print bevels stay (asked, then kept as a printing aid)
    top = ym + p.lu_dv_h
    if R is not None and getattr(R, "dip", None):
        # block printed on its front face: the finger dip's rear wall faces the plate; cut it back to the dip
        # circle's 45 degree tangent (a print chamfer leaving the dip smoothly)
        dx, dy, dr, top_y = R.dip
        cb = dx + dy - dr * math.sqrt(2) - 0.05
        yt = dy - dr / math.sqrt(2)
        block = K.cut(block, prism_sym(face_xy([(cb - top_y - 1, top_y + 1), (cb - yt, yt), (dx, yt), (dx, top_y + 1)]),
                                       p.body_width))
    block = front_bed_chamfer(p, R, block)
    return guard, block


# ================================================================================================ rear stock
def fork_face(p):
    PF = [(p.ev(x), p.ev(y)) for x, y in O.fork_points()]
    fc = (p.fork_cx, p.fork_cy)
    return face_xy(PF, {0: p.top_hook_radius, 18: (p.fork_arm_r, K.away(PF[18], PF[19], fc)), 21: p.hook_radius,
                        22: p.buttplate_curve_radius})


def graded_round(p, R, s):
    """Builder.joint_grade_round: body_round at the rear joint easing to butt_round where the taper reaches butt_w;
    each edge's radius follows its x (variable-radius fillet). Fusion rounds only these edges and its later butt_round
    chain carries on from the same radius; OCCT always runs a round on along the tangent chain, so the rest of each
    chain takes butt_round here, in the same fillet."""
    Rb, rb = p.body_round, p.butt_round
    xs, xl, xf = p.rear_split, p.rear_split - p.butt_flare_land, p.butt_flare_x
    half = (p.body_width - p.butt_w) / 2
    t = p.kink_r * math.tan(math.atan(half / (xl - xf)) / 2)
    xa, xb, x_end = xl - t, xf + t, xf - t - 0.01

    def rad(x):
        return Rb if x >= xa else rb if x <= xb else rb + (Rb - rb) * (x - xb) / (xa - xb)

    def pick(s):
        out = []
        for e in s.edges():
            fs = Q.faces_of(e, s)
            if len(fs) != 2 or not K.sharp(e, s):
                continue
            a, c = e.position_at(0).X, e.position_at(1).X
            if min(a, c) < x_end or (abs(a - xs) < 0.06 and abs(c - xs) < 0.06):
                continue
            m = K.mid(e)
            s1, s2 = (abs(Q.normal(f, m).Z) > 0.9 for f in fs)
            if s1 != s2:
                out.append((e, rad))
        return out
    n = len(pick(s))
    out, carved = K.fillet_contours(s, pick, rb, carve=3 * rb)
    if out is None:
        R.square.append(f"rear_joint_round: not taken ({n} edges)")
        return s
    R.notes.append(f"rear_joint_round: {n} edges graded {Rb:g} -> {rb:g}, rest of their chains {rb:g}")
    if carved:
        R.square.append("rear_joint_round chains: round missing in a " + f"{3 * rb:g} mm cube at "
                        + " ".join(f"({x:.0f},{y:.0f},{z:.0f})" for x, y, z in carved))
    return out


def rear_stock(p, R, F):
    L = p.lop_heel
    heel_y = -p.buttplate_drop + p.buttplate_length / 2
    cz = p.cast_z
    PT = [(p.ev(x), p.ev(y)) for x, y in O.outline_points()]
    region = fork_face(p) & face_xy([(p.rear_split, -400), (p.rear_split, 200), (-800, 200), (-800, -400)])
    r = one(prism_sym(region.faces()[0] if hasattr(region, "faces") else region, p.body_width))
    # top-view flare (main-body width at the joint, narrowing to butt_w) and the bottom hook's taper
    far = -L - p.hook_reach - 20
    ytop, ybot = p.sight_line_above_bore + 40, p.sight_line_above_bore + 40 - (p.sight_line_above_bore + p.ibu_depth_max + 120)
    for sg in (1, -1):
        out = sg * (p.body_width / 2 + 2)
        pts = [(p.rear_split, out), (p.rear_split, sg * p.body_width / 2), (p.rear_split - p.butt_flare_land, sg * p.body_width / 2),
               (p.butt_flare_x, cz + sg * p.butt_w / 2), (far, cz + sg * p.butt_w / 2), (far, out)]
        r = K.cut(r, Q.slab_y(pts, ybot, ytop))
    for sg in (1, -1):
        out = cz + sg * (p.plate_w / 2 + 5)
        pts = [(-L, cz + sg * p.butt_w / 2), (-L - p.hook_reach, cz + sg * p.hook_tip_w / 2), (far, cz + sg * p.hook_tip_w / 2),
               (far, out), (-L, out)]
        r = K.cut(r, Q.slab_y(pts, p.butt_bot_y - 80, p.butt_bot_y))
    corners = [(0, p.tip_round), (1, p.hook_round), (2, p.hook_round), (3, p.heel_sweep_r), (4, p.heel_sweep_r),
               (5, p.comb_front_r), (6, p.comb_front_r), (18, p.hook_sweep_r), (19, p.hook_round), (20, p.hook_round),
               (21, p.hook_round)]
    for i, rr in corners:
        r = R.fillet(r, Q.corner_edges(r, *PT[i]), rr, f"rear_corner_{i}")
    # top-view kinks first (large round, then smaller), then the graded joint round. Fusion adds the plate flange
    # before these; OCCT cannot end the joint round's chain where the hook meets the flange, so the flange is added
    # after them here (it covers the end of that chain), then bevelled; rear_round below rounds it as Fusion does.
    kinks = [e for e in r.edges() if K.sharp(e, r) and Q.side_like(e, r)]
    pts = [K.mid(e) for e in kinks]
    for rr in (p.kink_r, p.kink_r / 4, 3):
        if not pts:
            break
        r, pts = _round_pts(R, r, pts, rr, "rear_kinks")
    if pts:
        R.square.append("rear_kinks: left sharp at " + " ".join(f"({q.X:.0f},{q.Y:.0f},{q.Z:.0f})" for q in pts))
    r = graded_round(p, R, r)
    tf = -L + p.plate_flange
    fl = prism_sym(face_xy([(-L, p.butt_bot_y), (-L, heel_y), (tf, heel_y), (tf, p.butt_bot_y)],
                           {0: p.buttplate_curve_radius, 2: (p.buttplate_curve_radius, -1)}), p.plate_w)
    fe = [e for e in fl.edges() if all(abs(abs(v.Z) - p.plate_w / 2) < 1e-3 for v in Q.ends(e))
          and K.mid(e).X > -L + p.butt_sagitta + p.plate_flange / 2 and not Q.z_edge(e)]
    fl = Pos(0, 0, 0) * fl.chamfer(p.plate_w / 2 - p.butt_w / 2 - 0.5, None, fe)
    r = K.fuse(r, fl)
    r = R.fillet(r, Q.round_faces(r, p.hook_tip_w / 2, zc=cz, skip_x=(p.rear_split,), half_max=p.body_width / 2 + p.comb_cast),
                 p.butt_round, "rear_round")
    if F.solid_bar:
        r = same_both_sides(p, R, r)
    r = bungee_slot(p, R, r)
    r = fork_window(p, R, F, r)
    r = spare_rounds(p, r, F.solid_bar)
    if F.zero_support:
        return tie_off(p, r)
    # prone-strap tie-off hole through the toe, rims rounded
    hole = K.cyl_z(p.strap_hole_x, p.strap_hole_y, p.strap_hole_d, -p.body_width, p.body_width)
    r = K.cut(r, hole)
    rims = [e for e in r.edges() if e.geom_type == bd.GeomType.CIRCLE and abs(e.radius - p.strap_hole_d / 2) < 0.01
            and abs(e.arc_center.X - p.strap_hole_x) < 0.01 and abs(e.arc_center.Y - p.strap_hole_y) < 0.01]
    r = R.fillet(r, rims, p.strap_hole_round, "strap_hole_round", split=False)
    return r


def side_extra(s):
    """(right, left): material (mm3) each side of Z = 0 has and its mirror image lacks, by the left/right gate's own measure."""
    import tempfile

    import compare_exports
    import lr_check
    with tempfile.TemporaryDirectory() as d:
        K.export_stl(s, Path(d) / "s.stl")
        mesh, m = compare_exports.solid(Path(d) / "s.stl")
    more = lr_check.pieces(m - lr_check.mirrored(mesh))
    return tuple(sum(v for v, lo, hi in more if (lo[2] + hi[2]) * sg > 0) for sg in (1, -1))


def same_both_sides(p, R, r):
    """The rear stock is symmetric up to here (the side features come later), but OCCT may round an edge on one side and
    leave its twin square. Then the half without the extra material is mirrored, so both sides match and either hand is
    the other's mirror image (#132: 11 mm3 by the top hook)."""
    if abs(p.cast_z) > 1e-6:
        return r
    right, left = side_extra(r)
    if max(right, left) < 1.0:
        return r
    bb = r.bounding_box()
    z0, z1 = (bb.min.Z - 1, 0) if right > left else (0, bb.max.Z + 1)
    keep = one(r & box(bb.min.X - 1, bb.max.X + 1, bb.min.Y - 1, bb.max.Y + 1, z0, z1))
    out = one(K.fuse(keep, keep.mirror(bd.Plane.XY)).clean())
    if not out.is_valid or max(side_extra(out)) >= 1.0:
        R.square.append(f"rear_round: one side has {max(right, left):.1f} mm3 more material, not mirrored")
        return r
    R.notes.append(f"rear_round: one side had {max(right, left):.1f} mm3 less rounding, the other side mirrored onto it")
    return out


def tie_off(p, r):
    """Sling-cable tie-off (Darren 2026-12-10): a small hole from the underside of the toe, leaning tie_tilt toward the
    tie_side face. Its section is a teardrop pointing at the butt (up in the upright print), so it needs no support."""
    side = 1 if p.tie_side > 0 else -1
    t = math.radians(p.tie_tilt) if p.tie_tilt > 2 else p.tie_tilt          # deg row evaluates to radians
    axis = Vector(0, math.cos(t), side * math.sin(t))
    exit_ = Vector(p.strap_hole_x, p.strap_hole_y, side * p.butt_w / 2)          # leaves the side face at the old hole
    entry = exit_ - axis * 40                                                     # starts well below the toe
    rr = p.tie_d / 2
    pl = bd.Plane(origin=entry, x_dir=(-1, 0, 0), z_dir=axis)
    apex = (rr * math.sqrt(2), 0)
    a1, a2 = (rr / math.sqrt(2), rr / math.sqrt(2)), (rr / math.sqrt(2), -rr / math.sqrt(2))
    w = bd.Wire([bd.Edge.make_line((*apex, 0), (*a1, 0)), bd.Edge.make_three_point_arc((*a1, 0), (-rr, 0, 0), (*a2, 0)),
                 bd.Edge.make_line((*a2, 0), (*apex, 0))])
    f = bd.Face(w).moved(bd.Location(pl))
    hole = bd.Solid.extrude(f, axis * 80)
    return K.cut(r, hole)


def _round_pts(R, s, pts, r, label):
    """Builder.fillet_split on points: round the sharp edges through pts, halving the set on failure; returns the
    points left."""
    edges = R.find(s, pts)
    if not edges:
        return s, []
    out = R._try(s, edges, r)
    if out is not None:
        return out, []
    if len(pts) == 1:
        return s, pts
    h = len(pts) // 2
    s, a = _round_pts(R, s, pts[:h], r, label)
    s, b = _round_pts(R, s, pts[h:], r, label)
    return s, a + b


def skin_z(p, d):
    """z at depth d below the butt's back (mag-side) face."""
    return p.cast_z + p.mag_side * p.butt_w / 2 - p.mag_side * d


def stadium_face(cx, cy, w, l):
    rect = face_xy([(cx - w / 2, cy - l / 2 + w / 2), (cx + w / 2, cy - l / 2 + w / 2), (cx + w / 2, cy + l / 2 - w / 2),
                    (cx - w / 2, cy + l / 2 - w / 2)])
    f = rect
    for sg in (1, -1):
        f = f + bd.Face(bd.Wire([bd.Edge.make_circle(w / 2)])).moved(bd.Location((cx, cy + sg * (l / 2 - w / 2), 0)))
    return f


def circle_face(cx, cy, d):
    return bd.Face(bd.Wire([bd.Edge.make_circle(d / 2)])).moved(bd.Location((cx, cy, 0)))


def hex_face(cx, cy, af):
    h, c2 = af / 2, af / 2 / (2 * math.cos(math.radians(30)))
    return face_xy([(cx + u, cy + v) for u, v in ((0, -2 * c2), (h, -c2), (h, c2), (0, 2 * c2), (-h, c2), (-h, -c2))])


def zcut_solid(p, face, d0, d1):
    z0, z1 = skin_z(p, d0), skin_z(p, d1)
    lo, hi = min(z0, z1), max(z0, z1)
    return Pos(0, 0, lo) * bd.extrude(face, amount=hi - lo, dir=(0, 0, 1))


def bungee_slot(p, R, r):
    bx, by_, pit = p.bungee_x_fork, p.bungee_y_fork, p.bungee_pitch / 2
    z0 = p.cast_z - p.mag_side * (p.butt_w / 2 + 1)
    z1 = z0 + p.mag_side * (p.butt_w / 2 + 3)
    sl = Pos(0, 0, min(z0, z1)) * bd.extrude(stadium_face(bx, by_, p.bungee_slot_w, 2 * pit + p.bungee_slot_w),
                                             amount=abs(z1 - z0), dir=(0, 0, 1))
    r = K.cut(r, sl)
    rims = [e for e in Q.edges_on(r, sl) if K.sharp(e, r)]
    for rr in (p.bungee_flare, p.bungee_flare / 2):
        s = R._try(r, rims, rr)
        if s is not None:
            if rr != p.bungee_flare:
                R.notes.append(f"bungee_hole_rims took r {rr:g}")
            r = s
            break
    else:
        R.square.append("bungee_hole_rims: left square")
    xc = bx - p.bcp_conv
    xbar = xc - p.bcp_bar_w / 2 - 1
    xe = xc - p.bcp_bar_w - 1 - p.bcp_tail
    # Darren card 2026-12-15: one channel bcp_groove_w wide square to each cord's path (slot -> converge -> under the
    # bar -> tail), round ends, inside corners rounded bcp_groove_r (the angled runs were slanted cuts, 7.4 mm across)
    hw = p.bcp_groove_w / 2
    g = None
    for sg in (1, -1):
        yh, yc = by_ + sg * pit, by_ + sg * p.bcp_cord_dy
        for (x0, y0), (x1, y1) in (((bx, yh), (xc, yc)), ((xc, yc), (xe, yc))):
            L, a = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
            nx, ny = -math.sin(a) * hw, math.cos(a) * hw
            for f in (face_xy([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]),
                      circle_face(x0, y0, p.bcp_groove_w), circle_face(x1, y1, p.bcp_groove_w)):
                g = f if g is None else g + f
    g = max(g.faces(), key=lambda q: q.area)
    c = p.bcp_groove_r
    g = bd.offset(bd.offset(g, c, kind=bd.Kind.ARC).faces()[0], -c, kind=bd.Kind.ARC).faces()[0]
    r = K.cut(r, zcut_solid(p, g, -1, p.bcp_groove_d))
    r = K.cut(r, zcut_solid(p, stadium_face(xbar, by_, p.bcp_bar_w + 2 * p.fit_slide, p.bcp_bar_l + 2 * p.fit_slide), -1, p.bcp_bar_t))
    for sg in (1, -1):
        r = K.cut(r, zcut_solid(p, circle_face(xbar, by_ + sg * p.bcp_bolt_dy, p.cap_screw_d), p.bcp_bar_t - 0.5, p.bcp_nut_z + 0.5))
        r = K.cut(r, zcut_solid(p, hex_face(xbar, by_ + sg * p.bcp_bolt_dy, p.m5_nut_af + 2 * p.fit_snug),
                                p.bcp_nut_z - p.fit_snug, p.butt_w + 1))
    return r


def fork_window(p, R, F, r):
    T = (p.fork_tip_x, p.fork_tip_y)
    fc = (p.fork_cx, p.fork_cy)
    plate_c = (-p.lop_heel - math.sqrt(p.buttplate_curve_radius ** 2 - p.buttplate_length ** 2 / 4) + p.plate_thickness,
               -p.buttplate_drop)
    roof, on_roof = None, (lambda m: False)
    if F.zero_support and p.rear_window_type > 1.5:
        return rear_panel(p, R, r, plate_c)
    if F.zero_support:
        # teardrop windows (Darren 2026-12-10, supersede the echo window): one large drop near the main stock and three
        # small drops on an arc concentric with the butt plate. Every drop points at the butt (up in the upright print)
        # with 45 degree flanks, so no edge needs support.
        def drop(cx, cy, rr, tilt=0.0):
            """Teardrop pointing toward -X, its axis turned by tilt (rad, + = point up); the point sits just far enough
            out that both flanks stay at 45 degrees to X (the upright print's limit)."""
            d = rr / math.sin(math.pi / 4 - abs(tilt))
            apex = (cx - d * math.cos(tilt), cy + d * math.sin(tilt))
            th = math.atan2(apex[1] - cy, apex[0] - cx)
            al = math.acos(rr / d)
            t1, t2 = (cx + rr * math.cos(th + al), cy + rr * math.sin(th + al)), (cx + rr * math.cos(th - al), cy + rr * math.sin(th - al))
            far = (cx - rr * math.cos(th), cy - rr * math.sin(th))
            arc = bd.Edge.make_three_point_arc((*t1, 0), (*far, 0), (*t2, 0))
            wire = bd.Wire([bd.Edge.make_line((*apex, 0), (*t1, 0)), arc, bd.Edge.make_line((*t2, 0), (*apex, 0))])
            return bd.Face(wire), apex
        Rp = p.buttplate_curve_radius
        pcx = plate_c[0] + (p.fork_drops_wall - p.plate_thickness)
        small = []
        tw = math.radians(p.fork_drops_tilt) if p.fork_drops_tilt > 2 else p.fork_drops_tilt   # deg row -> rad
        for k in (-1, 0, 1):
            y = p.fork_drops_y0 + k * p.fork_drops_pitch
            ax_ = pcx + math.sqrt(Rp ** 2 - (y - plate_c[1]) ** 2)          # point on the plate arc
            tl = k * tw                                                    # upper drop points up, lower down
            d = p.fork_drops_r / math.sin(math.pi / 4 - abs(tl))
            small.append((ax_ + d * math.cos(tl), y - d * math.sin(tl), p.fork_drops_r, tl))
        mx, my = small[1][0], small[1][1]
        aim = math.atan2(my - p.fork_drop_cy, -(mx - p.fork_drop_cx))      # + = point up
        drops = [(p.fork_drop_cx, p.fork_drop_cy, p.fork_drop_r, aim)] + small
        corners = []
        for cx, cy, rr, tl in drops:
            f, apex = drop(cx, cy, rr, tl)
            r = K.cut(r, prism_sym(f, 2 * p.body_width))
            corners.append((apex, p.fork_drop_tip_r))
        R.notes.append(f"large drop point tilted {math.degrees(aim):.1f} deg toward the middle drop")
        x0_ = min(c[0] - c[2] * 3 for c in drops) - 1
        box_ = (x0_, max(c[0] + c[2] for c in drops) + 1, min(c[1] - c[2] for c in drops) - 1,
                max(c[1] + c[2] for c in drops) + 1)
    else:
        C1, C2 = (p.fork_post_top_x, p.fork_win_top), (p.fork_win_low_x, p.fork_win_low_y)
        w = face_xy([T, C1, C2], {1: (p.buttplate_curve_radius, K.away(C1, C2, plate_c)), 2: (p.fork_win_r, K.away(C2, T, fc))})
        corners = ((T, p.fork_tip_r), (C1, p.win_round), (C2, p.win_round * 2 / 3))
        box_ = (p.fork_win_low_x - 3, p.fork_tip_x + 0.05, p.fork_win_low_y - 0.005, p.fork_win_top + 0.005)
    if not F.zero_support:
        r = K.cut(r, prism_sym(w, 2 * p.body_width))
    for i, (pt, rr) in enumerate(corners):
        for r_ in (rr, rr / 2, rr / 4):
            s = R._try(r, Q.corner_edges(r, *pt), r_)
            if s is not None:
                if r_ != rr:
                    R.notes.append(f"fork_window_corner_{i} took r {r_:g}")
                r = s
                break
        else:
            R.square.append(f"fork_window_corner_{i}: left square")
    if roof is not None:
        r = K.cut(r, roof)
    x0, x1, y0, y1 = box_

    def not_window(e):
        m = K.mid(e)
        return not (x0 < m.X < x1 and y0 < m.Y < y1) or on_roof(m)
    return R.fillet(r, Q.round_faces(r, p.butt_w / 2, zc=p.cast_z, skip=not_window, half_max=p.plate_w / 2),
                    p.strut_round, "strut_round")


# The panel is cut only when it is this much wider than its two corner rounds; a shorter stock (length of pull under
# about 340) keeps a solid butt (range sweep 2026-12-12). A constant, not a parameter row, so every existing serial
# (a hash of the rows) stays the same.
RP_MIN_FLAT = 10.0


def rear_panel_front_r(p, plate_c):
    """Radius (about the butt plate's centre) of the panel's front arc: rp_front_wall behind the bungee groove end."""
    xe = p.bungee_x_fork - p.bcp_conv - p.bcp_bar_w - 1 - p.bcp_tail
    return min(math.hypot(xe - plate_c[0], p.bungee_y_fork + sg * p.bcp_cord_dy - plate_c[1]) for sg in (1, -1)) \
        - p.bcp_groove_w / 2 - p.rp_front_wall


def rear_panel_width(p, plate_c):
    """Panel width between its back and front arcs. A short length of pull brings the plate toward the bungee
    grooves and narrows it; the corner rounds close it at 2 x rp_corner_r."""
    return rear_panel_front_r(p, plate_c) - (p.buttplate_curve_radius + p.rp_back)


def rear_panel_face(p, plate_c):
    """Outline of the recessed panel (Darren 2026-12-12) in the XY plane: the rear stock's side outline inset rp_margin,
    between two arcs concentric with the butt plate (back rp_back ahead of the plate post face, front rp_front_wall
    behind the bungee groove ends), and above the sling tie-off by rp_tie_wall and under rp_top. Corners rounded rp_corner_r."""
    Rp = p.buttplate_curve_radius
    inner = bd.offset(fork_face(p), -p.rp_margin, kind=bd.Kind.ARC)
    # bungee groove end nearest the plate (bungee_slot: xe, yc), and the hole radius
    xe = p.bungee_x_fork - p.bcp_conv - p.bcp_bar_w - 1 - p.bcp_tail
    rf = rear_panel_front_r(p, plate_c)
    ring = circle_face(*plate_c, 2 * rf) - circle_face(*plate_c, 2 * (Rp + p.rp_back))
    ylo = p.strap_hole_y + p.strap_hole_d / 2 + p.rp_tie_wall
    yhi = p.rp_top
    clip = face_xy([(plate_c[0] - 10, ylo), (plate_c[0] + rf + 10, ylo), (plate_c[0] + rf + 10, yhi), (plate_c[0] - 10, yhi)])
    f = inner & ring & clip
    fs = sorted(f.faces(), key=lambda q: -q.area)
    f = fs[0]
    c = p.rp_corner_r
    f = bd.offset(bd.offset(f, -c, kind=bd.Kind.ARC).faces()[0], c, kind=bd.Kind.ARC).faces()[0]
    f = bd.offset(bd.offset(f, c, kind=bd.Kind.ARC).faces()[0], -c, kind=bd.Kind.ARC).faces()[0]
    return f


def rear_panel(p, R, r, plate_c):
    """Recessed panel on both faces in place of the teardrop windows (Darren 2026-12-12): rp_depth deep each side, so
    the web is rp_web (50 %). The walls lean rp_wall_ang from the face normal, so in the upright print (butt up) the
    wall facing the joint is a 45 degree overhang and the floor is a vertical wall: no support. Rim and floor edges
    take an rp_blend round."""
    w = rear_panel_width(p, plate_c)
    if w < 2 * p.rp_corner_r + RP_MIN_FLAT:
        # range sweep (2026-12-12): too short a stock for a panel that still reads as one; the butt stays solid
        R.notes.append(f"rear panel left out: {w:.1f} mm between its arcs (needs {2 * p.rp_corner_r + RP_MIN_FLAT:g})")
        return r
    f = rear_panel_face(p, plate_c)
    t = math.degrees(p.rp_wall_ang) if p.rp_wall_ang < 2 else p.rp_wall_ang           # deg row evaluates to radians
    a = f.area
    rims = []
    for sg in (1, -1):
        zf = p.cast_z + sg * p.butt_w / 2
        top = Pos(0, 0, zf) * f
        cut = bd.extrude(top, amount=p.rp_depth, dir=(0, 0, -sg), taper=t)
        cap = bd.extrude(top, amount=3, dir=(0, 0, sg))
        r = K.cut(r, K.fuse(cut, cap))
        rims.append((zf, zf - sg * p.rp_depth))
    x0, y0, x1, y1 = f.bounding_box().min.X - 1, f.bounding_box().min.Y - 1, f.bounding_box().max.X + 1, f.bounding_box().max.Y + 1

    def at(z):
        return [e for e in r.edges() if all(abs(v.Z - z) < 1e-3 for v in Q.ends(e)) and x0 < K.mid(e).X < x1
                and y0 < K.mid(e).Y < y1 and K.sharp(e, r)]
    for i, (zf, zb) in enumerate(rims):
        for z, lab in ((zb, "floor"), (zf, "rim")):
            es = at(z)
            for rr in (p.rp_blend, p.rp_blend / 2):
                s = R._try(r, es, rr)
                if s is not None:
                    if rr != p.rp_blend:
                        R.notes.append(f"rear_panel_{lab}_{i} took r {rr:g}")
                    r = s
                    break
            else:
                R.square.append(f"rear_panel_{lab}_{i}: left square")
    R.notes.append(f"rear panel {a / 100:.1f} cm2 per face, {p.rp_depth:g} mm deep each side, web {p.rp_web:g} mm")
    return r.clean() if hasattr(r, "clean") else r


def spare_rounds(p, r, level=False):
    """level (r69): the butt's flare moved back with the rear joint and reaches the front bore, so its skin is cut back
    round each mouth to the comb's own side. Every rim lip then has the same height and every round sits as deep."""
    side = 1 if p.round_side > 0 else -1
    t = p.round_tilt
    d = Vector(-math.sin(t), 0, -side * math.cos(t))
    zs = p.cast_z + side * p.butt_w / 2
    lip_end = p.round_lip_h + p.round_bore_d / 2 * math.tan(t)
    for i in range(round(p.round_count)):
        P0 = Vector(p.round_x0 - i * p.round_pitch, p.round_y0, zs)
        for a, b, dia in ((-3, lip_end, p.round_lip_d), (lip_end, p.round_depth, p.round_bore_d)):
            c = bd.Solid.make_cylinder(dia / 2, b - a, bd.Plane(origin=P0 + d * a, z_dir=d))
            r = K.cut(r, c)
        if level:                                       # 1 mm clear round the .22 LR rim; it opens toward the butt, up in print
            face = bd.Solid.make_cylinder(p.round_pitch / 2 - 0.5, 20, bd.Plane(origin=P0 + Vector(0, 0, 0.02 * side), z_dir=Vector(0, 0, side)))
            over = r & face                             # 0.02 off the comb's side: never face to face
            if over is not None and sum(x.volume for x in over.solids()) > 0.01:
                r = K.cut(r, face)
    return r


def option_c_rear(p, R, F, kit, r):
    """option_c.py for the rear stock: the thicker core pad along the rear beam, the channel (+ D1 end roof), R1 (both
    sides), R2, R3."""
    cz = p.cast_z
    y0, y1 = p.oc_rb_y - p.oc_w / 2 - p.oc_pad_m, p.oc_rb_y + p.oc_w / 2 + p.oc_pad_m
    pad = box(p.oc_pad_x0, p.oc_pad_x1, y0, y1, cz - p.oc_pad_w / 2, cz + p.oc_pad_w / 2)
    r = K.fuse(r, pad)
    ce = [e for x in (p.oc_pad_x0, p.oc_pad_x1) for y in (y0, y1) for e in Q.corner_edges(r, x, y, 1e-3) if K.sharp(e, r)]
    r = R.fillet(r, ce, p.oc_pad_r, "beam_core_corners", split=False)
    px0, py0, py1 = p.oc_pad_x0 - 0.1, y0 - 0.1, y1 + 0.1

    def off_core(e):
        m = K.mid(e)
        if not (px0 < m.X and py0 < m.Y < py1):
            return True
        a, b = Q.ends(e)
        return abs(a.Y - b.Y) > 0.05 and m.X > px0 + 0.6
    r = R.fillet(r, Q.round_faces(r, p.oc_pad_w / 2, zc=cz, skip=off_core), p.oc_pad_round, "beam_core_round")
    away = "zn" if p.mag_side > 0 else "zp"
    x0 = p.oc_rb_x0 - p.oc_end_gap
    r = K.cut(r, prism_x(_ch(p, () if F.solid_bar else ("yp", away), "oc_rb_y", zc="cast_z"), x0, p.rear_split - x0 + 1))
    if F.zero_support:
        r = K.cut(r, Q.frustum_x(x0, p.oc_rb_y, cz, p.oc_w / 2 + p.oc_fit, p.oc_end_roof_r, -1))
    r = side(p, kit, r, p.oc_r1_x, p.oc_rb_y, p.oc_r1_len, p.mag_side, zc=cz)
    r = side(p, kit, r, p.oc_r1_x, p.oc_rb_y, p.oc_r1_len, -p.mag_side, zc=cz, inner=p.oc_w / 2 - p.oc_rib_h - 1)
    r, = under(p, kit, [r], p.oc_r2_x, p.oc_rb_bot, p.oc_r2_len, zc=cz)
    r, = under(p, kit, [r], p.oc_r3_x, p.oc_rb_bot, p.oc_r3_len, zc=cz)
    return r


# ================================================================================================ small parts
def bungee_clamp(p):
    """bungee_clamp.py: the bar that clamps the harness bungees on the fork butt's back face (BUTT_TYPE 2)."""
    xbar = p.bungee_x_fork - p.bcp_conv - p.bcp_bar_w / 2 - 1
    by_ = p.bungee_y_fork
    c = zcut_solid(p, stadium_face(xbar, by_, p.bcp_bar_w, p.bcp_bar_l), 0, p.bcp_bar_t)
    for sg in (1, -1):
        c = K.cut(c, zcut_solid(p, circle_face(xbar, by_ + sg * p.bcp_bolt_dy, p.cap_screw_d), -1, p.bcp_bar_t + 1))
        c = K.cut(c, zcut_solid(p, circle_face(xbar, by_ + sg * p.bcp_bolt_dy, p.cap_head_d + 0.5), -1, p.bcp_cbore))
    return c


def hardware_bought(p, kit, F=None):
    """hardware.py (option C): bungee clamp bolts and nuts, bedding pillars and the two bedding bolts."""
    bx = p.bungee_x - p.bcp_conv - p.bcp_bar_w / 2 - 1
    for d0, d1, dia in ((p.bcp_cbore - p.cap_head_h, p.bcp_cbore, p.cap_head_d), (p.bcp_cbore, p.bcp_cbore + p.bcp_bolt_len, 5)):
        for sg in (1, -1):
            kit.bought.append(zcut_solid(p, circle_face(bx, p.bungee_y + sg * p.bcp_bolt_dy, dia), d0, d1))
    for sg in (1, -1):
        kit.bought.append(zcut_solid(p, hex_face(bx, p.bungee_y + sg * p.bcp_bolt_dy, p.m5_nut_af), p.bcp_nut_z, p.bcp_nut_z + p.m5_nut_m))
    fd = -p.forend_depth
    y0 = fd + p.act_cbore
    for x in (p.act_screw_front_x, p.act_screw_rear_x):
        ring = K.cut(cyl_y(x, 0, p.act_pillar_d, y0 + p.act_pillar_len, p.act_pillar_len),
                     cyl_y(x, 0, p.act_pillar_id, y0 + p.act_pillar_len + 1, p.act_pillar_len + 2))
        kit.bought.append(ring)
    as_built = F is not None and F.as_built          # oc8: no washers (added in PR 60)
    yh = y0 if as_built else y0 - p.act_washer_t       # head seat: under the ISO 7089 M8 washer on pillar and shoulder
    for x in (p.act_screw_front_x, p.act_screw_rear_x):
        if not as_built:
            kit.bought.append(K.cut(cyl_y(x, 0, p.act_washer_d, y0, p.act_washer_t),
                                    cyl_y(x, 0, 8.4, y0 + 1, p.act_washer_t + 2)))
        kit.bought.append(cyl_y(x, 0, p.act_head_d, yh, p.act_head_h))
        kit.bought.append(cyl_y(x, 0, p.act_screw_d, yh + p.act_bolt_len - 0.5, p.act_bolt_len - 0.5))


FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"    # metric twin of Arial Bold (MARK_FONT)
FONT_SCALE = 1.4    # font size / mark_text_h, calibrated so the oc8 name line is as long as Fusion's


def marking(p, f, lines):
    """marking.py: athlete name and club + serial debossed on the spare-mag pad's outer face (option C), centred in the
    band mark_x0..mark_x1, each line mark_text_h tall, read from the mark side (mirrored when that is -Z)."""
    side = 1 if p.mark_side > 0 else -1
    z0 = p.mark_face - p.mark_depth if side > 0 else -p.mark_face - 1
    xm = (p.mark_x0 + p.mark_x1) / 2
    size = FONT_SCALE * p.mark_text_h
    cap = bd.Compound.make_text("H", size, font_path=FONT, align=None).bounding_box().size.Y
    for i, line in enumerate(lines):
        if not line:
            continue
        y1 = p.mark_top - i * (p.mark_text_h + p.mark_gap)
        txt = bd.Compound.make_text(line, size, font_path=FONT, align=None)
        bb = txt.bounding_box()
        # Fusion's middle alignment centres the capitals in the line's box (a descender hangs below it)
        txt = txt.moved(bd.Location((xm - (bb.min.X + bb.max.X) / 2, y1 - p.mark_text_h / 2 + cap / 2 - bb.max.Y, 0)))
        if side < 0:
            txt = txt.mirror(bd.Plane(origin=(xm, 0, 0), z_dir=(1, 0, 0)))
        tools = [Pos(0, 0, z0) * bd.extrude(face, amount=p.mark_depth + 1, dir=(0, 0, 1)) for face in txt.faces()]
        f = K.cut(f, bd.Compound(tools))
    return f


# ================================================================================================ test prints
def test_prints(p, parts):
    """Harness and bungee test prints (Darren 2026-12-14): slices of the finished forestock and rear stock, cut square
    across the bore at tp_* so each is the real part's geometry and prints upright the same way (forestock muzzle up,
    rear stock butt up). The harness piece keeps the beam channel and the F4 screw hole, so it takes a short 20 x 20
    bar, a T-nut and the screw; the bungee piece takes the printed clamp bar (bungee_clamp) and its two M5 screws."""
    out = {}
    for name, src, x0, x1 in (("test_harness", "forestock", p.tp_harness_x0, p.tp_harness_x1),
                              ("test_bungee", "rear_stock", p.tp_bungee_x0, p.tp_bungee_x1)):
        s = parts.get(src)
        if s is None:
            continue
        lo, hi = s.bounding_box().min, s.bounding_box().max
        piece = one(s & box(x0, x1, lo.Y - 1, hi.Y + 1, lo.Z - 1, hi.Z + 1))
        if not piece.is_valid:
            piece = one(piece.clean())
        if not piece.is_valid:
            raise RuntimeError(f"{name}: the slice of the {src} is not a valid solid")
        out[name] = piece
    # beam-fit coupons (#106): 40 mm across each socket and channel closed end. The main body's two are also cut off
    # 8 mm above the beam (its full section would be a print of hours); its underside stays, so they sit as it does.
    for name, src, x0, top in (("coupon_main_front", "main_body", p.tp_cp_main_front_x0, p.tp_cp_main_front_top),
                               ("coupon_main_rear", "main_body", p.tp_cp_main_rear_x0, p.tp_cp_main_rear_top),
                               ("coupon_fore_end", "forestock", p.tp_cp_fore_x0, None),
                               ("coupon_rear_end", "rear_stock", p.tp_cp_rear_x0, None)):
        s = parts.get(src)
        if s is None:
            continue
        lo, hi = s.bounding_box().min, s.bounding_box().max
        piece = one(s & box(x0, x0 + p.tp_cp_len, lo.Y - 1, hi.Y + 1 if top is None else top, lo.Z - 1, hi.Z + 1))
        if not piece.is_valid:
            piece = one(piece.clean())
        if not piece.is_valid:
            raise RuntimeError(f"{name}: the slice of the {src} is not a valid solid")
        out[name] = piece
    return out
