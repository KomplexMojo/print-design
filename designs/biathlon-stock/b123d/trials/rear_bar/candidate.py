"""Test designs for a stronger rear bar, its socket and the bottom hook (issue #129). NOT the stock: nothing here is
used by stock.py, the fit app or the viewer, and the stock changes only after Darren picks one.

    python3 trials/rear_bar/candidate.py rb1                       # -> trials/rear_bar/out/rb1
    python3 trials/rear_bar/candidate.py rb1 --right-hand          # -> out/rb1-rh

It runs the live stock code with a few parameter rows replaced in memory, then works on the finished solids:
  solid bar     the rear bar is a solid 20 x 20 bar, drilled and tapped M5 where the T-nuts were. The printed ribs that
                stood in its slots go, so the whole face carries.
  joint face    rear_split: further back makes the socket in the main body longer (the outside shape stays)
  corners       corner_c: 45 degree fill in the four long corners of socket and channel, and the matching bevel on the bar.
                Tried and dropped: it adds nothing
  hook          hook_drop, hook_at: the hook's underside runs lower toward its root. Nose, tip width and the side against
                the armpit stay
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path.insert(0, str(LIVE))

import build123d as bd  # noqa: E402

import kernel as K  # noqa: E402
import outline as O  # noqa: E402
import parts as PA  # noqa: E402
import print_export as PE  # noqa: E402
import stock as ST  # noqa: E402
from kernel import box, cyl_y, cyl_z  # noqa: E402

TAP_D = 4.2             # tapping drill for M5 x 0.8; the bar is modelled with its drilled holes
TAP_DEPTH = 10.0        # full-depth hole from each face; the screws reach 5 mm in (oc_tip)

CANDIDATES = {
    # rear_split (mm), solid bar, corner fill (mm), the hook's underside corner: this much lower (mm) and this far ahead of
    # the butt plate's ends (mm; b1 has 30), and what it is for
    "bar_only": dict(split=-140.0, solid=True, corner_c=0.0, hook_drop=0.0, hook_at=30.0, why="solid bar in b1's own geometry"),
    "split_only": dict(split=-155.0, solid=False, corner_c=0.0, hook_drop=0.0, hook_at=30.0, why="longer socket, slotted bar"),
    "rb1_filled": dict(split=-155.0, solid=True, corner_c=1.5, hook_drop=22.0, hook_at=5.0, why="rb1 with its corners filled: no stronger, and the bar needs bevels"),
    "rb1": dict(split=-155.0, solid=True, corner_c=0.0, hook_drop=22.0, hook_at=5.0, why="solid bar, longer socket, deeper hook: the recommended one"),
}


def outline_with(drop):
    """outline.outline_points() with the hook's underside corner (18) lower by `drop` mm."""
    base = O.outline_points

    def points():
        pts = base()
        x, y = pts[18]
        pts[18] = (x, f"{y} - {drop} mm")
        return pts
    return points


def bar_solid(p, x0, x1, c):
    """The solid rear bar, its four long edges bevelled by c."""
    h, yc = p.oc_w / 2, p.oc_rb_y
    pts = [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)] if c else \
          [(-h, -h), (h, -h), (h, h), (-h, h)]
    f = bd.Face(bd.Wire.make_polygon([(x0, yc + y, z) for z, y in pts], close=True))
    return bd.Solid.extrude(f, bd.Vector(x1 - x0, 0, 0))


def tapped_holes(p):
    """[(axis, x, sign)]: where a screw enters the bar. axis z: from the side `sign`; axis y: from below."""
    return [("z", p.oc_hr_x, 1), ("z", p.oc_hr_x, -1), ("z", p.oc_r1_x, 1), ("z", p.oc_r1_x, -1),
            ("y", p.oc_r2_x, -1), ("y", p.oc_r3_x, -1), ("y", p.lu_rs_x, -1)]


def drilled_bar(p, c):
    b = bar_solid(p, p.oc_rb_x0, p.oc_rb_x1, max(0.0, c))
    h, yc = p.oc_w / 2, p.oc_rb_y
    for ax, x, sg in tapped_holes(p):
        # side holes meet in the middle: one through hole
        t = cyl_z(x, yc, TAP_D, -h - 1, h + 1) if ax == "z" else cyl_y(x, 0, TAP_D, yc - h + TAP_DEPTH, TAP_DEPTH + 1)
        b = K.cut(b, t)
    return b


def corner_fills(p, x0, x1, half_y, half_z, c, zc=0.0):
    """Four 45 degree prisms along the inside corners of a rectangular channel. half_y, half_z: (low, high) faces."""
    out, yc = [], p.oc_rb_y
    e = 0.5                                                       # rooted in the wall, never face to face
    for y, sy in ((yc - half_y[0], 1), (yc + half_y[1], -1)):
        for z, sz in ((zc - half_z[0], 1), (zc + half_z[1], -1)):
            pts = [(y - sy * e, z - sz * e), (y - sy * e, z + sz * (c + e)), (y + sy * 0, z + sz * c), (y + sy * c, z + sz * 0),
                   (y + sy * (c + e), z - sz * e)]
            f = bd.Face(bd.Wire.make_polygon([(x0, a, b) for a, b in pts], close=True))
            out.append(bd.Solid.extrude(f, bd.Vector(x1 - x0, 0, 0)))
    return out


def rebuild_channels(p, main, rear, c):
    """Solid bar: cut the slot ribs out of socket and channel, then fill the corners."""
    y, h = p.oc_rb_y, p.oc_w / 2
    plate_right = p.bolt_dir < 0                                 # the socket's roof gap is on the other side (heart.py)
    if main is not None:
        f = p.oc_sock_fit
        zlo, zhi = (h + f + p.oc_roof_gap, h + f) if plate_right else (h + f, h + f + p.oc_roof_gap)
        x1 = p.oc_rb_x1 + p.oc_end_gap
        main = K.cut(main, box(p.rear_split - 1, x1, y - h - f, y + h + f, -zlo, zhi))
        if c:
            for s in corner_fills(p, p.rear_split, x1, (h + f, h + f), (zlo, zhi), c):
                main = K.fuse(main, s)
    if rear is not None:
        f, zc = p.oc_fit, p.cast_z
        x0 = p.oc_rb_x0 - p.oc_end_gap
        rear = K.cut(rear, box(x0, p.rear_split + 1, y - h - f, y + h + f, zc - h - f, zc + h + f))
        if c:
            for s in corner_fills(p, x0, p.rear_split, (h + f, h + f), (h + f, h + f), c, zc):
                rear = K.fuse(rear, s)
    return main, rear


def params(name, right_hand=False):
    d = CANDIDATES[name]
    p, _ = ST.load_params((LIVE / "samples" / "right-hand") if right_hand else (ST.SP.STOCK / "exports" / "oc8"), None, False)
    ch = {}
    if d["split"] != -140.0:
        ch["rear_split"] = f"{d['split']} mm"
    if d["hook_drop"]:
        ch["fork_hook_y"] = f"hook_tip_y - tip_round - {d['hook_drop']} mm"
        ch["hook_thickness"] = f"{d['hook_at']} mm"          # 18's x, and fork_hook_x with it
        ch["strap_hole_x"] = "-lop_heel"                         # the sling-cable tie-off follows the thicker root
        ch["strap_hole_y"] = "butt_bot_y - 22 mm"
    return p.override(**ch), d, ch


def build(name, right_hand=False):
    """(parts, kit, Rounder, params, design). Same code path as stock.py, with the changes above."""
    p, d, ch = params(name, right_hand)
    live, O.outline_points = O.outline_points, outline_with(d["hook_drop"])
    F = PA.Flags(zero_support=True, fuse_handstop=False, split_lower=True, option_d=ST.DP.OPTION_D)
    try:
        parts, kit, R, dt, _ = ST.build(p, F, ["TEST DESIGN", name.upper()])       # no name on it: these files are public
    finally:
        O.outline_points = live
    if d["solid"]:
        parts["main_body"], parts["rear_stock"] = rebuild_channels(p, parts["main_body"], parts["rear_stock"], d["corner_c"])
        i = min(range(len(kit.beams)), key=lambda k: abs(kit.beams[k].bounding_box().min.X - p.oc_rb_x0)
                + abs(kit.beams[k].bounding_box().max.X - p.oc_rb_x1))
        # the bar's bevel leaves 0.3 mm to the corner fill
        kit.beams[i] = drilled_bar(p, d["corner_c"] + 0.3 if d["corner_c"] else 0.0)
    return parts, kit, R, p, d, dt


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", choices=list(CANDIDATES))
    ap.add_argument("--right-hand", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--images", action="store_true", help="plate pictures as well")
    a = ap.parse_args(argv)
    out = a.out or HERE / "out" / (a.name + ("-rh" if a.right_hand else ""))
    parts, kit, R, p, d, dt = build(a.name, a.right_hand)
    meta = {"tag": out.name, "trial": d, "zero_support": True, "fuse_handstop": False, "split_lower": True, "as_built_code": False,
            "option_d": ST.DP.OPTION_D, "marking": {"athlete_name": "", "athlete_club": "", "serial": "", "revision": f"trial {a.name}"}}
    rep = ST.export(out, parts, kit, p, R, dt, meta)
    bad = [n for n, q in rep["parts"].items() if not q["valid"] or (q["bodies"] != 1 and n != "bolt_caps")]
    print(json.dumps({"out": str(out), "seconds": rep["seconds"], "parts": rep["parts"], "square": R.square}, indent=1))
    if bad:
        raise SystemExit(f"candidate {a.name}: not one valid solid: {', '.join(bad)}")
    PE.main(out, images=a.images)                                # print files too: the strength check reads its zones there


if __name__ == "__main__":
    main()
