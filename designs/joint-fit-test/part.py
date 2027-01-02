"""joint-fit-test: small pieces of three stock joints at several gaps, to pick the gaps from real prints. See brief.md.

Each piece prints the same way up as the stock part it stands for: dovetail grooves open side up (grip guard), tail and
key standing (standing block, hand stop), key pockets facing sideways (forestock), pillar holes upright (main body).
Gaps are modelled as labelled, with no shrink compensation, because measuring the real fit is the point.
"""

from build123d import *

REVISION = 1
MATERIAL = "PETG"
SLICE_PROFILE = None

PARAMS = {
    "gaps": [0.05, 0.10, 0.15],     # per side, mm; the stock has 0.15 on both joints (lu_dv_fit, hs_key_fit)
    # standing block dovetail (stock: lu_dv_w, lu_dv_h, 45 degree flanks)
    "dv_w": 12.0, "dv_h": 4.0, "dv_len": 25.0,
    "dv_pitch": 26.0, "dv_block_w": 84.0, "dv_block_t": 10.0, "dv_handle_t": 8.0,
    # hand stop key (stock: hs_key_l, hs_key_w, hs_key_h and the corner rounds in parts.hand_stop_key)
    "key_l": 30.0, "key_w": 12.0, "key_h": 4.0, "key_r": 2.5, "pocket_r": 2.0,
    "key_pitch": 20.0, "wall_w": 64.0, "wall_h": 42.0, "wall_t": 12.0, "pocket_z0": 4.0,
    "key_handle_w": 16.0, "key_handle_t": 8.0,
    # aluminium pillar holes: modelled diameters (stock: act_pillar_bore_d 10.2, act_pillar_len 16)
    "pillar_d": [10.10, 10.15, 10.20], "pillar_len": 16.0,
    "pillar_pitch": 19.0, "pillar_block_w": 60.0, "pillar_block_y": 20.0, "pillar_hole_y": 2.5,
    "corner_r": 2.0, "foot_chamfer": 0.4, "label_size": 4.0, "label_depth": 0.6,
}

LOW = (Align.CENTER, Align.CENTER, Align.MIN)


def _label(v: float) -> str:
    return f"{v:.2f}".lstrip("0") if v < 1 else f"{v:g}"


def _xs(n: int, pitch: float):
    return [(i - (n - 1) / 2) * pitch for i in range(n)]


def _slab(w, d, h, p):
    """Block on the plate: rounded upright corners, chamfered foot."""
    b = Box(w, d, h, align=LOW)
    b = fillet(b.edges().filter_by(Axis.Z), p["corner_r"])
    return chamfer(b.faces().sort_by(Axis.Z)[0].edges(), p["foot_chamfer"])


def _front_text(txt, x, z, y_face, p):
    """Cutter for text engraved in an upright face at y_face that looks toward -Y."""
    pl = Plane(origin=(x, y_face, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return extrude(pl * Text(txt, font_size=p["label_size"]), amount=-p["label_depth"])


def grooves(p):
    """Grip guard side of the dovetail: the stock's tail section grown by the gap on every face, open side up."""
    t, L = p["dv_block_t"], p["dv_len"]
    b = _slab(p["dv_block_w"], L, t, p)
    for x, g in zip(_xs(len(p["gaps"]), p["dv_pitch"]), p["gaps"]):
        w, h = p["dv_w"] / 2 + g, p["dv_h"] + g
        pts = [(x - w, t + 1), (x - w, t), (x - w - h, t - h), (x + w + h, t - h), (x + w, t), (x + w, t + 1)]
        b -= extrude(Plane.XZ * make_face(Polyline(*pts, close=True)), amount=L, both=True)
        b -= _front_text(_label(g), x, (t - h) / 2, -L / 2, p)
    return b


def tail(p):
    """Standing block side: the nominal tail on a handle, standing on its end."""
    w, h, H = p["dv_w"] / 2, p["dv_h"], p["dv_handle_t"]
    pts = [(-w, 0), (-w - h, h), (w + h, h), (w, 0), (w + h, 0), (w + h, -H), (-w - h, -H), (-w - h, 0)]
    s = extrude(make_face(Polyline(*pts, close=True)), amount=p["dv_len"])
    return chamfer(s.faces().sort_by(Axis.Z)[0].edges(), p["foot_chamfer"])


def _key_prism(w, l, h, r, x, z, y0):
    """Rounded w x l plate standing upright, h deep from y0 toward +Y."""
    return extrude(Plane(origin=(x, y0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * RectangleRounded(w, l, r), amount=h)


def pockets(p):
    """Forestock side of the hand stop key: pockets in an upright wall."""
    y = -p["wall_t"] / 2
    b = _slab(p["wall_w"], p["wall_t"], p["wall_h"], p)
    zc = p["pocket_z0"] + p["key_l"] / 2
    for x, g in zip(_xs(len(p["gaps"]), p["key_pitch"]), p["gaps"]):
        b -= _key_prism(p["key_w"] + 2 * g, p["key_l"] + 2 * g, p["key_h"] + g, p["pocket_r"], x, zc, y)
        b -= _front_text(_label(g), x, (p["pocket_z0"] + p["key_l"] + g + p["wall_h"]) / 2, y, p)
    return b


def key(p):
    """Hand stop side: the nominal key on a handle, both standing on the plate."""
    l = p["key_l"]
    handle = Pos(0, -p["key_handle_t"] / 2, 0) * Box(p["key_handle_w"], p["key_handle_t"], l, align=LOW)
    handle = chamfer(handle.faces().sort_by(Axis.Z)[0].edges(), p["foot_chamfer"])
    return handle + _key_prism(p["key_w"], l, p["key_h"] + 1, p["key_r"], 0, l / 2, -1)


def pillars(p):
    """Main body side of the bedding pillars: upright holes, one pillar length deep."""
    t = p["pillar_len"]
    b = _slab(p["pillar_block_w"], p["pillar_block_y"], t, p)
    for x, d in zip(_xs(len(p["pillar_d"]), p["pillar_pitch"]), p["pillar_d"]):
        c, y = p["foot_chamfer"], p["pillar_hole_y"]
        b -= Pos(x, y, 0) * Cylinder(d / 2, t, align=LOW)
        b -= Pos(x, y, 0) * Cone(d / 2 + c, d / 2, c, align=LOW)
        b -= extrude(Pos(x, -p["pillar_block_y"] / 2 + 3.2, t) * Text(_label(d), font_size=p["label_size"]), amount=-p["label_depth"])
    return b


def build(p: dict = PARAMS):
    return {"grooves": grooves(p), "tail": tail(p), "pockets": pockets(p), "key": key(p), "pillars": pillars(p)}
