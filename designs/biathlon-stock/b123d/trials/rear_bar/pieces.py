"""Small test pieces and the bar's drilling drawing for a rear bar test design (issue #129).

    python3 trials/rear_bar/pieces.py rb1        # after candidate.py rb1 -> out/rb1/pieces/

  layer_bar     a short arm printed upright, so its layers lie across it like the hook's. Hang a load from it until it
                breaks: that gives the strength between layers, the number every hook result rests on. Print three.
  mouth_gauge   the first 15 mm of the main body's socket. The real bar must go in by hand before a full part is printed.
  bar.png/.step the bar with its seven tapped holes
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path[:0] = [str(LIVE), str(HERE)]

import build123d as bd  # noqa: E402

G = 9.81
# layer_bar, printer frame (Z up), mm
ARM = dict(w=10.0, h=8.0, neck_z=26.0, hole_z=85.0, top_z=100.0, base=(44.0, 40.0, 10.0), root_r=6.0, screw_d=5.5, screw_x=16.5,
           cord_d=6.0, chamfer=0.4)


def layer_bar(a=ARM):
    """A flat base with two screw holes and a 10 x 8 mm arm standing on it. The arm starts thick and reaches its plain
    section at neck_z, so it breaks there and not at the base."""
    bx, by, bz = a["base"]
    s = bd.Pos(0, 0, bz / 2) * bd.Box(bx, by, bz)
    foot = max(s.faces(), key=lambda f: -f.center().Z)
    s = s.chamfer(a["chamfer"], None, foot.edges())
    grow = a["neck_z"] - bz                                        # 45 degree run-out is far steeper than the print needs
    s += bd.Pos(0, 0, bz + (a["top_z"] - bz) / 2) * bd.Box(a["w"], a["h"], a["top_z"] - bz)
    # root: a cove of radius `grow` on all four sides that dies out, tangent, at neck_z
    cove = bd.Pos(0, 0, bz + grow / 2) * bd.Box(a["w"] + 2 * a["root_r"], a["h"] + 2 * a["root_r"], grow)
    k = a["root_r"] / grow
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        half = (a["w"] if sx else a["h"]) / 2
        # ellipse grow x root_r centred at (half + root_r, neck_z)
        pts = [(half + a["root_r"] * (1 - (1 - t * t) ** 0.5), a["neck_z"] - grow * t) for t in [i / 24 for i in range(25)]]
        pts += [(half + a["root_r"] + 1, bz), (half + a["root_r"] + 1, a["neck_z"])]
        ring = [bd.Vector(sx * u, -50, z) if sx else bd.Vector(-50, sy * u, z) for u, z in pts]
        f = bd.Face(bd.Wire.make_polygon(ring, close=True))
        cove -= bd.Solid.extrude(f, bd.Vector(0, 100, 0) if sx else bd.Vector(100, 0, 0))
    s += cove
    for x in (-a["screw_x"], a["screw_x"]):
        s -= bd.Pos(x, 0, bz / 2) * bd.Cylinder(a["screw_d"] / 2, bz + 2)
    # cord hole across the arm's width, pointed at the top so it prints without support
    r = a["cord_d"] / 2
    tip = bd.Face(bd.Wire.make_polygon([(-20, -r / 2 ** 0.5, a["hole_z"] + r / 2 ** 0.5), (-20, 0, a["hole_z"] + r * 2 ** 0.5),
                                        (-20, r / 2 ** 0.5, a["hole_z"] + r / 2 ** 0.5)], close=True))
    s -= bd.Pos(0, 0, a["hole_z"]) * bd.Rot(0, 90, 0) * bd.Cylinder(r, 40)
    s -= bd.Solid.extrude(tip, bd.Vector(40, 0, 0))
    return s


def arm_length(a=ARM):
    """From the plain section's start to the cord, which hangs in the hole's lower side (the arm lies flat in the test)."""
    return a["hole_z"] - a["neck_z"]


def layer_stress(load_N, a=ARM):
    return 6 * load_N * arm_length(a) / (a["w"] * a["h"] ** 2)


def load_kg(stress, a=ARM):
    return stress * a["w"] * a["h"] ** 2 / 6 / arm_length(a) / G


def mouth_gauge(main, p, length=15.0):
    b = main.bounding_box()
    x0 = p.rear_split
    s = main & bd.Pos(x0 + length / 2, 0, 0) * bd.Box(length, 400, 400)
    # the underside slopes here: cut it level at its highest point, so the piece stands flat (it is a fit check only)
    foot = (main & bd.Pos(x0 + length - 0.05, 0, 0) * bd.Box(0.1, 400, 400)).bounding_box().min.Y + 0.1
    s = s & bd.Pos(0, foot + 200, 0) * bd.Box(2000, 400, 400)
    s = s.solids()[0] if hasattr(s, "solids") else s
    assert abs(b.min.X - x0) < 0.01
    return s


def bar_drawing(p, holes, path, bevel):
    """Two views with every hole measured from the bar's front end (the end inside the main body)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    L, w = p.oc_rb_x1 - p.oc_rb_x0, p.oc_w
    fig, ax = plt.subplots(2, 1, figsize=(13, 6.6))
    for a, (axis, title) in zip(ax, (("z", "SIDE (both sides the same): 2 holes right through, tapped M5 from each side"),
                                     ("y", "UNDERSIDE: 3 holes, 10 deep, tapped M5"))):
        a.add_patch(Rectangle((0, -w / 2), L, w, fill=False, lw=1.6))
        for s in (-1, 1) if bevel else ():
            a.plot([0, L], [s * (w / 2 - bevel)] * 2, "k-", lw=0.6)
        xs = sorted({round(p.oc_rb_x1 - x, 2) for k, x, _ in holes if k == axis})
        for i, x in enumerate(xs):
            a.add_patch(plt.Circle((x, 0), 2.1, fill=False, lw=1.4))
            a.plot([x, x], [-w / 2 - 3, w / 2 + 5 + 7 * i], "b-", lw=0.6)
            a.plot([0, x], [w / 2 + 5 + 7 * i] * 2, "b-", lw=0.6)
            a.text(x + 1.5, w / 2 + 4 + 7 * i, f"{x:g}", color="b", fontsize=12)
        j = p.oc_rb_x1 - p.rear_split
        a.plot([j, j], [-w / 2 - 6, w / 2 + 2], "r--", lw=1)
        a.text(j + 1, -w / 2 - 7, f"joint face {j:g}", color="r", fontsize=10)
        a.text(0, -w / 2 - 7, "front end (in the main body)", fontsize=10)
        a.set_title(title, fontsize=12)
        a.set_xlim(-4, L + 14), a.set_ylim(-w / 2 - 9, w / 2 + 28), a.set_aspect("equal"), a.axis("off")
    fig.suptitle(f"Rear bar, TEST DESIGN: solid 20 x 20 x {L:g} mm, 6082-T6 or 6061-T6. Drill 4.2, tap M5 x 0.8. "
                 + (f"All four long edges bevelled {bevel:g} mm at 45°. " if bevel else "") + "Dimensions in mm", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main(argv=None):
    import candidate as D
    import check as C
    import kernel as K
    import print_export as PE
    import trimesh
    name = (argv or sys.argv[1:])[0]
    p, d, _ = D.params(name)
    src = HERE / "out" / name
    out = src / "pieces"
    out.mkdir(exist_ok=True)
    main_body = bd.import_step(str(src / "main_body.step")).solids()[0]
    bevel = d["corner_c"] + C.BEVEL_GAP if d["corner_c"] else 0.0
    bar = D.drilled_bar(p, bevel)
    bd.export_step(bar, str(out / "bar.step"))
    bar_drawing(p, D.tapped_holes(p), out / "bar.png", bevel)
    for n, s, turn in (("layer_bar", layer_bar(), None), ("mouth_gauge", mouth_gauge(main_body, p), PE.rot([1, 0, 0], 90))):
        s = s.solids()[0] if len(s.solids()) == 1 else s
        assert s.is_valid and len(s.solids()) == 1, n
        bd.export_step(s, str(out / f"{n}.step"))
        K.export_stl(s, out / f"_{n}.stl")
        m = trimesh.load(out / f"_{n}.stl")
        (out / f"_{n}.stl").unlink()
        if turn is not None:
            m.apply_transform(turn)
        m, _ = PE.fit_on_plate(m)
        PE.write_3mf(m, out / f"{n}.3mf", n)
        PE.plate_image(m, out / f"{n}.png", f"{n}: TEST PIECE")
        print(f"{n}: {m.extents.round(1).tolist()} mm, {m.volume / 1000:.1f} cm3, watertight {m.is_watertight}")
    for mat, v in C.F.load_config()["materials"].items():
        print(f"layer_bar in {mat}: assumed {v['S_z']} MPa across the layers, breaks at {load_kg(v['S_z']):.1f} kg")


if __name__ == "__main__":
    main()
