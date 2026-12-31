"""Export a build's printed parts for Bambu Studio, each turned into its print orientation and set on the plate.

    python3 print_export.py out/b1          # writes out/b1/print/<part>.3mf + .stl + .step + .png and print/README.md
    python3 print_export.py out/b1 --no-images

Each part also goes out as print/<part>.step (Darren card 2026-12-20): the build's exact B-rep from <part>.step, moved by
the same rotation, turn and shift as the mesh, so it sits on the plate exactly where the .3mf/.stl does. Bambu Studio
imports STEP (File > Import) and meshes it itself, so curves come out as smooth as its tessellation setting allows.

Each part also gets print/<part>.png, an image of it on the H2S plate in print orientation (Darren 2026-12-10), and
print/plates.png puts all of them on one sheet.

Orientations follow the Option C print guide (Bambu H2S): main body bottom down, turned on the plate to fit; forestock and rear stock upright on their joint face (beam opening down); the small parts (hand stop,
bungee clamp, bolt caps) on whichever flat face leaves the least overhang. Every file is in mm with its lowest point
on z = 0 and centred on the 340 x 320 plate, so Bambu Studio opens it ready to slice (no auto-orient).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

import disclaimer
import strength_zones as SZ

PLATE = (340.0, 320.0, 340.0)          # H2S build volume X, Y, Z
MATERIAL = {"main_body": "PAHT-CF", "forestock": "PAHT-CF", "rear_stock": "PAHT-CF", "hand_stop": "PAHT-CF", "grip_guard": "PAHT-CF", "standing_block": "PAHT-CF",
            "bungee_clamp": "PAHT-CF", "bolt_caps": "ASA",
            "fit_cradle": "PLA", "fit_cradle_short": "PLA",      # quick fit test prints from the action template (out/<build>/fit/)
            "test_harness": "PETG", "test_bungee": "PETG",
            "coupon_main_front": "PLA", "coupon_main_rear": "PLA", "coupon_fore_end": "PLA", "coupon_rear_end": "PLA"}   # beam-fit coupons (#106)   # harness / bungee test prints (fit/, Darren 2026-12-14)


def source(build, name):
    """A part's STL in a build: the stock's parts at the top, test prints (fit cradle) in fit/."""
    top = Path(build) / f"{name}.stl"
    return top if top.exists() else Path(build) / "fit" / f"{name}.stl"


def rot(axis, deg):
    return trimesh.transformations.rotation_matrix(math.radians(deg), axis)


# design frame: X forward along the bore, Y up, Z to the shooter's right. Printer frame: Z up.
FIXED = {
    "forestock": rot([0, 1, 0], -90),                  # +X (muzzle) up: joint face X 140 on the plate
    "rear_stock": rot([0, 1, 0], 90),                  # +X down: joint face X -140 on the plate, butt up
    "grip_guard": rot([1, 0, 0], -90),                 # upside down: the stock face on the plate (Darren 2026-12-11)
    "standing_block": rot([0, 1, 0], 90) @ rot([0, 0, 1], math.degrees(math.atan(2 / 36))),   # flat on its raked front face
    "test_harness": rot([0, 1, 0], -90),               # as the forestock: muzzle end up
    "test_bungee": rot([0, 1, 0], 90),                 # as the rear stock: butt end up
    "fit_cradle": rot([1, 0, 0], 90),                  # rim up, as it sits under the action: web and pocket floors on the plate
    "fit_cradle_short": rot([1, 0, 0], 90),            # the same, cut to the bedding bolts (Darren 2026-12-14)
}
# test prints are slices of these parts: their overhang and sliver regions are the parent's (gates look them up there)
PARENT = {"test_harness": "forestock", "test_bungee": "rear_stock",
          "coupon_main_front": "main_body", "coupon_main_rear": "main_body",
          "coupon_fore_end": "forestock", "coupon_rear_end": "rear_stock"}
HOW = {"forestock": "upright on the joint face", "rear_stock": "upright on the joint face",
       "grip_guard": "upside down on its stock face", "standing_block": "on its front face", "fit_cradle": "rim up", "fit_cradle_short": "rim up",
       "test_harness": "upright, muzzle end up (as the forestock)", "test_bungee": "upright, butt end up (as the rear stock)"}


def orientation(name, m, face_side=1):
    """(rotation, description) of a part's print orientation; fixed per part so the overhang gate compares like
    with like from build to build. The main body prints bottom down (Darren card 2026-12-14), so both sides are
    walls with the same layer look and the bed texture only marks the underside; that is the same for either hand
    (face_side is kept for callers)."""
    if PARENT.get(name, name) != name and name.startswith("coupon_"):
        return orientation(PARENT[name], m, face_side)        # a coupon prints the same way up as its parent
    if name == "main_body":
        return _main_body(), "bottom down"
    if name in FIXED:
        return FIXED[name], HOW[name]
    return best_flat(m), "flat, least overhang"


def face_side(build):
    """+1 for a left-handed stock (the reference), -1 for a right-handed one, from the build's params.json."""
    pj = Path(build) / "params.json"
    if not pj.exists():
        return 1
    return 1 if json.loads(pj.read_text())["params"].get("face_side", {}).get("value_mm", 1) >= 0 else -1


def _main_body():
    # underside on the plate (Darren card 2026-12-14, "bottom down as is"): turn 90 deg about X (Y up -> Z up).
    # Was right side down, marking side up; that put bed texture on the whole cheek side.
    return rot([1, 0, 0], 90)


ZONE_MIN_MM3 = 500.0       # a strength zone with less of the part in it than this has missed it


def placed_zones(zones, m, M):
    """The part's strength zones (strength_zones.py) where the part went: M is the matrix that turned and placed it, m
    the placed part. Trimmed to 1 mm round the part and to the build volume. Stops if a zone misses the part."""
    lo, hi = np.maximum(m.bounds[0] - 1, 0), np.minimum(m.bounds[1] + 1, PLATE)
    room = trimesh.creation.box(bounds=[lo, hi])
    out = []
    for z in zones:
        t = z.mesh.copy()
        t.apply_transform(M)
        t = trimesh.boolean.intersection([t, room], engine="manifold")
        inside = trimesh.boolean.intersection([t, m], engine="manifold").volume if len(t.faces) else 0.0
        if inside < ZONE_MIN_MM3:
            raise RuntimeError(f"strength zone '{z.name}' misses its part ({inside:.0f} mm3 inside); see strength_zones.yaml")
        out.append((z, t))
    return out


def exported_zones(build, name):
    """The part's listed strength zones that its exported 3MF really holds: a modifier with the zone's settings, in the
    zone's place. A zone that is missing or differs is left out. The strength check counts only these as solid."""
    import re
    import xml.etree.ElementTree as ET
    import zipfile
    path = Path(build) / "print" / f"{name}.3mf"
    listed = SZ.load().get(name)
    if not listed or not path.exists():
        return []
    with zipfile.ZipFile(path) as z:
        if SETTINGS not in z.namelist():
            return []
        config, model = ET.fromstring(z.read(SETTINGS)), z.read("3D/3dmodel.model").decode()
    held = {}
    for p in config.iter("part"):
        if p.get("subtype") == "modifier_part":
            v = re.search(rf'<object id="{p.get("id")}" .*?</vertices>', model, re.S)
            pts = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', v.group(0) if v else ""), float)
            meta = {d.get("key"): d.get("value") for d in p.iter("metadata")}
            if len(pts):
                held[meta.pop("name", None)] = (meta, np.array([pts.min(0), pts.max(0)]))
    m = trimesh.load(source(build, name), force="mesh")
    T, _ = orientation(name, m, face_side(build))
    m.apply_transform(T)
    m, _, P = fit_on_plate(m, with_matrix=True)
    zones = SZ.zones(name, SZ.values(build))
    return [z for z, t in placed_zones(zones, m, P @ T)
            if z.name in held and held[z.name][0] == _zone_settings(z) and np.allclose(held[z.name][1], t.bounds, atol=0.01)]


def _mesh_xml(m):
    v = "".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in m.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return f"<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>"


SETTINGS = "Metadata/model_settings.config"


def _zone_settings(z):
    return {"sparse_infill_density": f"{z.infill * 100:g}%", "sparse_infill_pattern": z.pattern}


def _settings(name, top, zones):
    """The SETTINGS file, Bambu Studio's list of a built object's parts: object 1 is the plastic, the
    others are modifiers that change the infill where they overlap it."""
    from xml.sax.saxutils import quoteattr as q
    meta = lambda k, v: f"<metadata key={q(k)} value={q(v)}/>"
    parts = [f'<part id="1" subtype="normal_part">{meta("name", name)}</part>']
    parts += [f'<part id="{i}" subtype="modifier_part">{meta("name", z.name)}'
              + "".join(meta(k, v) for k, v in _zone_settings(z).items()) + "</part>"
              for i, (z, _) in enumerate(zones, 2)]
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="{top}">{meta("name", name)}'
            f'{"".join(parts)}</object></config>')


def write_3mf(m, path, name, zones=()):
    """Minimal 3MF (core spec, mm): one object, one build item. Bambu Studio opens it as is. zones: [(zone, placed
    mesh)] from placed_zones; the part stays object 1 and the build item is then a parent holding it and the zones.
    Object type "other" for the zones is what Bambu Studio itself writes for modifiers."""
    import zipfile
    top, extra, settings = 1, "", None
    if zones:
        top = len(zones) + 2
        extra = "".join(f'<object id="{i}" type="other">{_mesh_xml(t)}</object>' for i, (_, t) in enumerate(zones, 2))
        extra += (f'<object id="{top}" name="{name}" type="model"><components>'
                  + "".join(f'<component objectid="{i}"/>' for i in range(1, top)) + "</components></object>")
        settings = _settings(name, top, zones)
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources><object id="1" name="{name}" type="model">{_mesh_xml(m)}</object>{extra}</resources>'
             f'<build><item objectid="{top}"/></build></model>')
    ctypes = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
              'content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
              'relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-'
              '3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/'
            '2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/'
            '3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ctypes)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
        if settings:
            z.writestr(SETTINGS, settings)


def overhang_area(m, limit_deg=45.0):
    n = m.face_normals
    down = n[:, 2] < -math.cos(math.radians(limit_deg))
    zmin = m.bounds[0][2]
    on_plate = m.triangles_center[:, 2] < zmin + 0.2
    return float(m.area_faces[down & ~on_plate].sum())


def best_flat(m):
    """Of the six axis-aligned lie-downs, the one with the least overhang (ties: lowest height)."""
    cands = [np.eye(4), rot([1, 0, 0], 90), rot([1, 0, 0], -90), rot([1, 0, 0], 180), rot([0, 1, 0], 90),
             rot([0, 1, 0], -90)]
    best = None
    for T in cands:
        t = m.copy()
        t.apply_transform(T)
        key = (round(overhang_area(t)), t.extents[2])
        if best is None or key < best[0]:
            best = (key, T)
    return best[1]


def fit_on_plate(m, with_matrix=False):
    """Turn about Z (0..90 deg, 0.5 steps) to the smallest angle that fits the plate; centre it; z min 0.
    with_matrix: also return the 4x4 that did it (turn, then shift), for the STEP copy."""
    for a in np.arange(0, 90.5, 0.5):
        t = m.copy()
        t.apply_transform(rot([0, 0, 1], a))
        ex = t.extents
        if ex[0] <= PLATE[0] - 4 and ex[1] <= PLATE[1] - 4 and ex[2] <= PLATE[2]:
            break
    else:
        raise RuntimeError("does not fit the H2S plate in this orientation")
    lo, hi = t.bounds
    shift = [PLATE[0] / 2 - (lo[0] + hi[0]) / 2, PLATE[1] / 2 - (lo[1] + hi[1]) / 2, -lo[2]]
    t.apply_translation(shift)
    if with_matrix:
        return t, float(a), trimesh.transformations.translation_matrix(shift) @ rot([0, 0, 1], a)
    return t, float(a)


def _trsf(M):
    """OCCT rigid transform from a 4x4 (rotation + translation only)."""
    from OCP.gp import gp_Trsf
    T = gp_Trsf()
    T.SetValues(*[float(M[i][j]) for i in range(3) for j in range(4)])
    return T


def _moved(shape, M):
    from build123d import Shape
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    return Shape.cast(BRepBuilderAPI_Transform(shape.wrapped, _trsf(M), True).Shape())


def write_step(src, path, name, M=None, per_solid=None):
    """The build's STEP of a part, moved into print orientation on the plate (same placement as the mesh).
    M: one 4x4 for the whole part. per_solid: [(design-frame centre, 4x4)] for parts laid out piece by piece
    (bolt caps); each solid takes the matrix of the piece whose centre is nearest its own."""
    from build123d import Compound, export_step, import_step
    shape = import_step(str(src))
    if per_solid is None:
        out = _moved(shape, M)
    else:
        moved = []
        for s in shape.solids():
            c = np.array(tuple(s.bounding_box().center()))
            Mi = min(per_solid, key=lambda cm: float(np.linalg.norm(np.asarray(cm[0]) - c)))[1]
            moved.append(_moved(s, Mi))
        out = Compound(moved)
    out.label = name
    export_step(out, str(path))
    return out


def plate_image(m, path, title):
    """The part on a 340 x 320 plate, seen from the front-left above (printer frame Z up)."""
    import render as RN
    plate = trimesh.creation.box(extents=(PLATE[0], PLATE[1], 1.0))
    plate.apply_translation([PLATE[0] / 2, PLATE[1] / 2, -0.5])
    both = trimesh.util.concatenate([m, plate])
    v = both.vertices
    view = trimesh.Trimesh(np.column_stack([v[:, 0], v[:, 2], v[:, 1]]), both.faces, process=False)   # draw: Y up
    cols = np.vstack([np.tile([0.80, 0.78, 0.71], (len(m.faces), 1)), np.tile([0.45, 0.47, 0.50], (len(plate.faces), 1))])
    RN.draw(view, str(path), title, 28, -60, width=900, colors=cols)


def contact_sheet(paths, out, cols=3):
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = max(i.width for i in ims), max(i.height for i in ims)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), "white")
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % cols) * w, (k // cols) * h))
    sheet.save(out)


def main(build_dir, images=True):
    out = Path(build_dir)
    pdir = out / "print"
    pdir.mkdir(exist_ok=True)
    rows, zone_list = [], SZ.load()
    for name in MATERIAL:
        src = source(out, name)
        if not src.exists():
            continue
        m = trimesh.load(src)
        per_cap = None
        if name == "bolt_caps":                    # scattered along the stock: lay each cap out in a grid
            caps = m.split(only_watertight=False)
            laid, per_cap = [], []
            for i, c in enumerate(caps):
                centre = c.bounds.mean(axis=0)
                F = best_flat(c)
                c.apply_transform(F)
                lo, hi = c.bounds
                S = trimesh.transformations.translation_matrix(
                    [-(lo[0] + hi[0]) / 2 + (i % 6) * 20, -(lo[1] + hi[1]) / 2 + (i // 6) * 20, -lo[2]])
                c.apply_transform(S)
                laid.append(c)
                per_cap.append((centre, S @ F))
            m, T, how = trimesh.util.concatenate(laid), np.eye(4), f"{len(caps)} caps flat, 20 mm grid"
        else:
            T, how = orientation(name, m, face_side(out))
        m.apply_transform(T)
        m, turn, P = fit_on_plate(m, with_matrix=True)
        m.export(pdir / f"{name}.stl")
        zones = SZ.zones(name, SZ.values(out)) if name in zone_list else []      # fits and test prints have none
        write_3mf(m, pdir / f"{name}.3mf", name, placed_zones(zones, m, P @ T))
        step_src = src.with_suffix(".step")
        step_ok = None
        if step_src.exists():
            st = write_step(step_src, pdir / f"{name}.step", name, M=None if per_cap else P @ T,
                            per_solid=[(c, P @ Mi) for c, Mi in per_cap] if per_cap else None)
            bb = st.bounding_box()
            step_ok = bool(np.allclose([tuple(bb.min), tuple(bb.max)], m.bounds, atol=0.5))
            if not step_ok:
                print(f"WARNING: {name}.step does not land where {name}.stl does: {bb.min} {bb.max} vs {m.bounds.tolist()}")
        ex = m.extents
        if images:
            plate_image(m, pdir / f"{name}.png", f"{name}: {how}, turned {turn:g} deg ({MATERIAL[name]})")
        rows.append({"part": name, "orientation": how, "turned_deg": turn, "size_mm": [round(v, 1) for v in ex],
                     "material": MATERIAL[name], "overhang_cm2": round(overhang_area(m) / 100, 1),
                     "watertight": bool(m.is_watertight), "step": step_ok, "strength_zones": [z.name for z in zones]})
    (pdir / "print.json").write_text(json.dumps(rows, indent=1))
    disclaimer.copy_to(pdir)
    lines = [f"# Print files: {out.name}", "", disclaimer.BANNER, "",
             "Open each .3mf in Bambu Studio with File > Open Project. It is already in print orientation on the "
             "H2S plate: do not auto-orient. Then pick the preset, add supports only where listed in the print guide, "
             "slice and send.", "",
             "The main body, forestock and rear stock files also hold their strength zones as modifiers (print guide, "
             "\"Strength modifiers\"). Import, or \"import geometry only\", keeps the shapes but drops their "
             "settings, so use Open Project and check the zones in the sliced preview. The .step and .stl files don't "
             "have the zones.", "",
             "Each part is also here as `<part>.step`, the exact CAD solid in the same orientation and place. Import it "
             "in Bambu Studio with File > Import for smoother curves than the mesh: Bambu Studio meshes it on "
             "import (lower the linear and angle deflection in its STEP import dialog for finer curves). It needs no "
             "orientation either.", "",
             "| Part | Orientation | Turned on plate | Size X x Y x Z (mm) | Material | Overhang > 45° (cm²) |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['part']} | {r['orientation']} | {r['turned_deg']:g}° | "
                     f"{' x '.join(str(v) for v in r['size_mm'])} | {r['material']} | {r['overhang_cm2']} |")
    import rear_bar                                # r69: the rear bar's drawing and its two test prints
    rear_bar.main([str(out)])
    if images and rows:
        contact_sheet([pdir / f"{r['part']}.png" for r in rows], pdir / "plates.png")
        lines += ["", "Images: `plates.png` (every part on its plate) and `<part>.png` for each part.", ""]
        lines += [f"![{r['part']}]({r['part']}.png)" for r in rows]
    (pdir / "README.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else "out/b1", images="--no-images" not in sys.argv)
