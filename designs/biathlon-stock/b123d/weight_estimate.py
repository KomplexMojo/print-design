"""Weight and balance estimate of a stock build, and of the whole rifle on it.

    python3 weight_estimate.py out/b1                 # writes out/b1/weight.json and out/b1/weight.md

What it adds up (about 5 s, no CAD kernel; reads the build's STL exports):
  - every printed part, from its mesh, as the slicer would fill it: a solid shell (walls on the sides, top and bottom
    layers on faces within 45 degrees of flat in that part's print orientation, print_export.orientation) and the
    rest at the infill percentage, with the strength modifiers that span whole X ranges. Settings per part follow
    PRINT_GUIDE.md "Material and part" and "Strength modifiers"; three profiles: PLA prototype, PETG prototype,
    PAHT-CF final (ASA caps).
  - the bought hardware modelled in the build (hardware/*.stl): screws, nuts, washers in A2 steel, pillars in
    aluminium; the 20x20 V-slot beams at the catalogue mass per metre (the modelled section is simplified); the
    slide-in T-nuts, which are not modelled, by count.
  - the rifle: the Anschütz 1827F barrelled action (published), sights (estimate), magazines (published empty
    weight) and rounds, at their positions in the design frame (X forward from the trigger, Y up from the bore).

Each rifle row says where its number comes from and whether it is published or an estimate. The printed weights
are an estimate (about +-10 %: slicer line overlap, seams, supports and the small modifier boxes are not modelled);
calibrate them against the first weighed print. The IBU check is the rule's rifle weight (IBU 3.1.6.4 i, DESIGN_CONSTRAINTS
IBU-6): at least 3.5 kg with accessories, without magazines and ammunition.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# ------------------------------------------------------------------------------------------------ materials, g/cm3
DENSITY = {
    "PAHT-CF": (1.06, "Bambu PAHT-CF technical data sheet (ISO 1183)"),
    "PLA": (1.24, "Bambu PLA Basic technical data sheet (ISO 1183)"),
    "PETG": (1.25, "typical PETG (estimate; Bambu PETG HF sheet not read)"),
    "ASA": (1.05, "typical ASA (estimate)"),
    "steel": (7.93, "A2 stainless"),
    "aluminium": (2.70, "6061 / 6063 aluminium"),
}
VSLOT_G_PER_M = 456.0        # 20x20 V-slot, 6 mm slot: 0.456 kg/m, 169 mm2 (systeal.com catalogue)
TNUT_G = 3.0                 # M5 slide-in T-nut for 2020, 15 x 10 x 4.2 steel: estimate (not modelled in the build)
TNUT_COUNT = 14              # PARTS.md items 19 (8), 22 (5), 26 (1)

# --------------------------------------------------------------------------- print settings (PRINT_GUIDE.md tables)
# part: final (material, walls, infill, top, bottom). Prototypes: any part 4 walls, 20 % grid, 4 / 4 layers.
FINAL = {
    "main_body": ("PAHT-CF", 8, 0.50, 7, 6),
    "forestock": ("PAHT-CF", 6, 0.40, 7, 6),
    "rear_stock": ("PAHT-CF", 6, 0.40, 7, 6),
    "hand_stop": ("PAHT-CF", 6, 1.00, 7, 6),
    "grip_guard": ("PAHT-CF", 8, 0.60, 7, 6),
    "standing_block": ("PAHT-CF", 6, 0.40, 6, 6),
    "bolt_caps": ("ASA", 4, 0.40, 5, 5),
    "bungee_clamp": ("PAHT-CF", 4, 0.40, 5, 5),
}
PROTO = {"walls": 4, "infill": 0.20, "top": 4, "bottom": 4}
# strength modifiers over whole X ranges (design frame): part -> [(x0, x1, walls, infill)], both profiles
MODIFIERS = {
    "main_body": [(-105.0, -30.0, 10, 0.60)],          # wrist and grip root
    "rear_stock": [(-1e4, -240.0, 8, 1.00)],           # hook, comb arm and struts, X -240 to the butt
}
PROFILES = {
    "proto_pla": {"label": "Prototype, PLA Basic (0.4 nozzle)", "line_w": 0.42, "layer_h": 0.24},
    "proto_petg": {"label": "Prototype, PETG HF (0.4 nozzle)", "line_w": 0.42, "layer_h": 0.24},
    "final": {"label": "Final, PAHT-CF (ASA caps, 0.6 nozzle)", "line_w": 0.62, "layer_h": 0.24},
}
FLAT_COS = math.cos(math.radians(45))      # faces within 45 deg of flat get top / bottom layers, others walls

# --------------------------------------------------------------------------------------- the rifle (1827F, metal)
BROCHURE = "Anschütz biathlon brochure EN 2024-04, 1827 F Bionic p.5 and Comfort p.9"
BROCHURE_URL = ("https://anschutznorthamerica.com/uploads/1/9/9/7/19975381/"
                "anschutz_biathlon_brochure_-_en_-_2024-04.pdf")
MAG_URL = "https://riflemags.co.uk/anschutz-5-round-22lr-biathlon-magazine-1827-u2"
ROUND_G = 3.3                # one .22 LR round (40 gr bullet, case, powder): estimate
MAG_G = 33.0                 # 1827-U2 5-round magazine, empty, steel: published (MAG_URL)
FACTORY_STOCK = {"Bionic": 1340, "Comfort": 1490}     # BROCHURE: weight of stock, g
FACTORY_CG_X = 140.0         # factory 1827F balance point, X mm (Darren's test, 2026-11-28, rifle-balance)
IBU_MIN_G = 3500.0           # IBU 3.1.6.4 i: rifle incl. accessories, excl. magazines and ammunition


def rifle_rows(p: dict) -> list[dict]:
    """The metal parts of the rifle with mass, position and source. p: the build's params (value_mm)."""
    well_x = (p.get("mag_well_x0", 56.0) + p.get("mag_well_x1", 116.0)) / 2
    spare_x = (p.get("mag_holder_start", 252.0) + p.get("mag_holder_end", 349.2)) / 2
    spare_y = p.get("mag_holder_top", -20.0) - p.get("mag_slot_depth", 42.0) / 2
    spares = int(p.get("mag_holder_count", 4))
    return [
        {"item": "Barrelled action 1827F (receiver, bolt, trigger, barrel)", "g": 1880.0, "x": 229.0, "y": -2.0,
         "group": "rifle", "published": True,
         "source": f"{BROCHURE}: weight of barreled action approx. 1880 g ({BROCHURE_URL}). Its balance point "
                   "(X 229) is an estimate: receiver about 650 g at X -10, barrel about 1230 g at X 355."},
        {"item": "Rear sight (diopter 6807 with snow cap)", "g": 160.0, "x": -95.0, "y": 45.0, "group": "rifle",
         "published": False, "source": "estimate: Anschütz publishes no weight for the diopter"},
        {"item": "Front sight 6870 with snow cover", "g": 80.0, "x": 610.0, "y": 35.0, "group": "rifle",
         "published": False, "source": "estimate: the brochure gives only that it is 100 g lighter than the 6865"},
        {"item": "Magazine in the well, empty", "g": MAG_G, "x": well_x, "y": -40.0, "group": "mag",
         "published": True, "source": f"1827-U2 5-round magazine, 33 g ({MAG_URL})"},
        {"item": f"{spares} spare magazines in the forestock, empty", "g": spares * MAG_G, "x": spare_x,
         "y": spare_y, "group": "mag", "published": True, "source": f"as above, x {spares}"},
        {"item": f"{(spares + 1) * 5} rounds .22 LR", "g": (spares + 1) * 5 * ROUND_G,
         "x": (well_x * 5 + spare_x * spares * 5) / ((spares + 1) * 5), "y": -35.0, "group": "ammo",
         "published": False, "source": "estimate: 3.3 g a round (40 gr bullet)"},
    ]


# --------------------------------------------------------------------------------------------- mesh measurements
def _params(build: Path) -> dict:
    pj = build / "params.json"
    if not pj.exists():
        return {}
    return {k: v.get("value_mm") for k, v in json.loads(pj.read_text())["params"].items()}


def _tets(m: trimesh.Trimesh, apex: np.ndarray):
    """Signed volume and centroid of each tetrahedron (apex, triangle)."""
    t = m.triangles - apex
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6.0
    cen = apex + t.sum(axis=1) / 4.0
    return vol, cen


def _zone(m, x0, x1):
    """Volume and centroid of the solid between X x0 and x1 (triangles picked by mask). A tetra apex on the cut
    plane gives the cap faces zero volume, so the sum over the zone's own triangles is the zone's volume."""
    out_v, out_c = 0.0, np.zeros(3)
    for c, sgn in ((x1, 1.0), (x0, -1.0)):
        sel = m.triangles_center[:, 0] < c
        vol, cen = _tets(m, np.array([c, 0.0, 0.0]))
        out_v += sgn * vol[sel].sum()
        out_c += sgn * (vol[sel, None] * cen[sel]).sum(axis=0)
    return out_v, (out_c / out_v if out_v else np.zeros(3))


def printed_part(m: trimesh.Trimesh, name: str, up: np.ndarray, prof: str) -> dict:
    """Mass (g) and centre of gravity of one printed part with one profile's settings."""
    pr = PROFILES[prof]
    fm, fw, fi, ft, fb = FINAL.get(name, ("PAHT-CF", 6, 0.40, 6, 6))
    if prof == "final":
        mat, walls, infill, top, bot = fm, fw, fi, ft, fb
    else:
        mat = "PLA" if prof == "proto_pla" else "PETG"
        walls, infill, top, bot = PROTO["walls"], PROTO["infill"], PROTO["top"], PROTO["bottom"]
    rho = DENSITY[mat][0] / 1000.0                     # g/mm3
    cz = m.face_normals @ up                            # +1 faces up (top), -1 faces down (bottom)
    area = m.area_faces
    xc = m.triangles_center[:, 0]
    zones = [(-1e4, 1e4, walls, infill)]
    for x0, x1, w, f in MODIFIERS.get(name, []):
        zones.append((x0, x1, max(w, walls), max(f, infill)))
    total_v = m.volume
    mass, moment, used = 0.0, np.zeros(3), np.zeros(len(area), bool)
    rem_v, rem_c = total_v, m.center_mass * total_v
    for i, (x0, x1, w, f) in enumerate(zones[1:] + zones[:1]):
        if i < len(zones) - 1:                         # a modifier zone
            sel = (xc >= x0) & (xc < x1)
            v, c = _zone(m, x0, x1)
            rem_v -= v
            rem_c -= c * v
        else:                                          # the rest of the part, default settings
            sel = ~used
            v, c = rem_v, (rem_c / rem_v if rem_v else np.zeros(3))
        used |= sel
        t = np.where(cz[sel] > FLAT_COS, top * pr["layer_h"],
                     np.where(cz[sel] < -FLAT_COS, bot * pr["layer_h"], w * pr["line_w"]))
        vs = float((area[sel] * t).sum())
        cs = (m.triangles_center[sel] * (area[sel] * t)[:, None]).sum(axis=0) / vs if vs else c
        if vs >= v:                                    # thin: all shell, solid
            vs, cs = v, c
        vi = v - vs
        ci = (c * v - cs * vs) / vi if vi > 1e-6 else c
        mm = rho * (vs + f * vi)
        mass += mm
        moment += rho * (vs * cs + f * vi * ci)
    cg = moment / mass if mass else np.zeros(3)
    return {"g": round(mass, 1), "material": mat, "walls": walls, "infill": infill,
            "volume_cm3": round(total_v / 1000, 1), "x": round(float(cg[0]), 1), "y": round(float(cg[1]), 1),
            "z": round(float(cg[2]), 1)}


def hardware(build: Path) -> list[dict]:
    """Bought parts modelled in the build, plus the unmodelled T-nuts."""
    rows = []
    for f in sorted((build / "hardware").glob("*.stl")):
        m = trimesh.load(f, force="mesh")
        ext = m.extents
        c = m.center_mass
        if ext.max() > 100:                            # a V-slot beam: catalogue mass per metre
            length = float(ext.max())
            rows.append({"item": f"20x20 V-slot beam, {length:.0f} mm", "g": round(VSLOT_G_PER_M * length / 1000, 1),
                         "material": "aluminium", "x": round(float(c[0]), 1), "y": round(float(c[1]), 1),
                         "source": "0.456 kg/m catalogue (systeal.com 20x20 V-slot)"})
            continue
        fill = m.volume / float(np.prod(ext))
        sq = sorted(ext)
        tube = fill < 0.5 and abs(sq[0] - sq[1]) < 0.5 and sq[2] > sq[0] + 2   # a pillar: hollow, round, longer than wide
        mat = "aluminium" if tube else "steel"
        rows.append({"item": f.stem, "g": round(m.volume * DENSITY[mat][0] / 1000, 2), "material": mat,
                     "x": round(float(c[0]), 1), "y": round(float(c[1]), 1), "source": "modelled volume"})
    beams = [r for r in rows if r["item"].startswith("20x20")]
    small = [r for r in rows if not r["item"].startswith("20x20")]
    out = beams[:]
    for mat in ("steel", "aluminium"):
        grp = [r for r in small if r["material"] == mat]
        if grp:
            g = sum(r["g"] for r in grp)
            out.append({"item": ("Screws, nuts, washers (A2, modelled)" if mat == "steel" else "Bedding pillars (aluminium tube)"),
                        "count": len(grp), "g": round(g, 1), "material": mat,
                        "x": round(sum(r["g"] * r["x"] for r in grp) / g, 1),
                        "y": round(sum(r["g"] * r["y"] for r in grp) / g, 1), "source": "modelled volume"})
    # T-nuts sit with the beam screws: put them at the mean of the beams
    if beams:
        bx = sum(r["g"] * r["x"] for r in beams) / sum(r["g"] for r in beams)
        by = sum(r["g"] * r["y"] for r in beams) / sum(r["g"] for r in beams)
        out.append({"item": "Slide-in T-nuts M5 (not modelled)", "count": TNUT_COUNT, "g": TNUT_COUNT * TNUT_G,
                    "material": "steel", "x": round(bx, 1), "y": round(by, 1), "source": "estimate, 3 g each"})
    return out


def _cg(rows):
    g = sum(r["g"] for r in rows)
    return (round(sum(r["g"] * r["x"] for r in rows) / g, 1), round(sum(r["g"] * r["y"] for r in rows) / g, 1)) if g else (0, 0)


def estimate(build: Path) -> dict:
    build = Path(build)
    import print_export as PE
    p = _params(build)
    fs = PE.face_side(build)
    parts = [n for n in FINAL if (build / f"{n}.stl").exists()]
    meshes = {n: trimesh.load(build / f"{n}.stl", force="mesh") for n in parts}
    ups = {}
    for n, m in meshes.items():
        R, _ = PE.orientation(n, m, fs)
        ups[n] = np.linalg.inv(R[:3, :3]) @ np.array([0.0, 0.0, 1.0])   # printer Z up, in the design frame
    hw = hardware(build)
    hw_g = sum(r["g"] for r in hw)
    rifle = rifle_rows(p)
    block_x = p.get("block_position", 37.5)
    res = {"build": build.name, "units": "g, mm (X forward from the trigger, Y up from the bore)",
           "hardware": hw, "hardware_g": round(hw_g), "rifle_parts": rifle, "profiles": {},
           "factory_stock_g": FACTORY_STOCK, "factory_cg_x": FACTORY_CG_X, "ibu_min_g": IBU_MIN_G,
           "block_x": block_x,
           "notes": ["Printed weights are an estimate (+-10 %), calibrate against the first weighed print.",
                     "Sights, rounds and the action's balance point are estimates; action and magazine weights are published.",
                     "Harness not included (Anschütz Harness Light 230 g, Feedback 280 g, brochure p.24)."]}
    for prof, pr in PROFILES.items():
        printed = []
        for n in parts:
            r = printed_part(meshes[n], n, ups[n], prof)
            printed.append({"part": n, **r})
        pg = sum(r["g"] for r in printed)
        stock_rows = [{"g": r["g"], "x": r["x"], "y": r["y"]} for r in printed] + hw
        stock_g = pg + hw_g
        no_mags = stock_rows + [r for r in rifle if r["group"] == "rifle"]
        ready = stock_rows + rifle
        empty_g = float(sum(r["g"] for r in no_mags))
        ready_g = float(sum(r["g"] for r in ready))
        cgx, cgy = _cg(ready)
        res["profiles"][prof] = {
            "label": pr["label"], "printed": printed, "printed_g": round(pg), "stock_g": round(stock_g),
            "stock_cg": _cg(stock_rows),
            "rifle_no_mags_g": round(empty_g), "rifle_ready_g": round(ready_g), "rifle_cg": [cgx, cgy],
            "cg_vs_factory_mm": round(cgx - FACTORY_CG_X), "cg_ahead_of_block_mm": round(cgx - block_x),
            "ibu_ok": bool(empty_g >= IBU_MIN_G), "ibu_margin_g": round(empty_g - IBU_MIN_G),
            "vs_factory_bionic_g": round(stock_g - FACTORY_STOCK["Bionic"]),
        }
    return res


def summary(res: dict) -> dict:
    """The short form for status.json and the fit app's build panel."""
    out = {"ran": True, "estimate": True, "ibu_min_g": res["ibu_min_g"], "factory_stock_g": res["factory_stock_g"],
           "factory_cg_x": res["factory_cg_x"], "profiles": {}}
    for k, p in res["profiles"].items():
        out["profiles"][k] = {kk: p[kk] for kk in ("label", "printed_g", "stock_g", "rifle_no_mags_g", "rifle_ready_g",
                                                   "rifle_cg", "cg_vs_factory_mm", "ibu_ok", "ibu_margin_g")}
    out["notes"] = res["notes"]
    return out


def report(res: dict) -> str:
    P = res["profiles"]
    keys = list(P)
    L = [f"# Weight and balance estimate, build {res['build']}", "",
         "Estimate from the build's meshes and PRINT_GUIDE settings; rifle parts from published data where there is any. "
         "X forward from the trigger, Y up from the bore.", "",
         "| | " + " | ".join(P[k]["label"] for k in keys) + " |", "|---|" + "---|" * len(keys)]
    row = lambda lab, f: L.append(f"| {lab} | " + " | ".join(f(P[k]) for k in keys) + " |")
    row("Printed parts", lambda p: f"{p['printed_g']} g")
    row("Hardware (beams, screws, pillars, T-nuts)", lambda p: f"{res['hardware_g']} g")
    row("**Stock, complete**", lambda p: f"**{p['stock_g']} g**")
    row(f"vs factory Bionic stock ({res['factory_stock_g']['Bionic']} g)", lambda p: f"{p['vs_factory_bionic_g']:+d} g")
    row("Rifle without magazines (IBU weight)", lambda p: f"{p['rifle_no_mags_g']} g")
    row(f"IBU minimum {res['ibu_min_g'] / 1000:.1f} kg", lambda p: ("PASS" if p["ibu_ok"] else "SHORT") + f" ({p['ibu_margin_g']:+d} g)")
    row("Rifle ready to shoot (5 loaded magazines)", lambda p: f"{p['rifle_ready_g']} g")
    row("Balance point X, Y (rifle ready)", lambda p: f"{p['rifle_cg'][0]:.0f}, {p['rifle_cg'][1]:.0f}")
    row(f"vs factory balance X {res['factory_cg_x']:.0f}", lambda p: f"{p['cg_vs_factory_mm']:+d} mm")
    L += ["", "## Printed parts", "", "| Part | " + " | ".join(keys) + " | Final settings |", "|---|" + "---|" * (len(keys) + 1)]
    for i, r in enumerate(P["final"]["printed"]):
        L.append(f"| {r['part']} ({r['volume_cm3']} cm3) | " + " | ".join(f"{P[k]['printed'][i]['g']:.0f} g" for k in keys)
                 + f" | {r['material']}, {r['walls']} walls, {r['infill'] * 100:.0f} % |")
    L += ["", "## Hardware", "", "| Item | g | Source |", "|---|---|---|"]
    L += [f"| {r['item']}{' x ' + str(r['count']) if r.get('count') else ''} | {r['g']:.0f} | {r['source']} |" for r in res["hardware"]]
    L += ["", "## Rifle parts", "", "| Item | g | X | Published | Source |", "|---|---|---|---|---|"]
    L += [f"| {r['item']} | {r['g']:.0f} | {r['x']:.0f} | {'yes' if r['published'] else 'estimate'} | {r['source']} |"
          for r in res["rifle_parts"]]
    L += ["", "## Notes", ""] + [f"- {n}" for n in res["notes"]] + [
        "- Densities: " + "; ".join(f"{k} {v[0]} ({v[1]})" for k, v in DENSITY.items()) + ".",
        "- Not modelled: the small strength modifiers (20 mm cylinders round the heart screws, forestock boxes), supports, "
        "glue, paint, the butt pad.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", type=Path)
    a = ap.parse_args(argv)
    res = estimate(a.build)
    (a.build / "weight.json").write_text(json.dumps(res, indent=1))
    (a.build / "weight.md").write_text(report(res))
    for k, p in res["profiles"].items():
        print(f"{p['label']}: stock {p['stock_g']} g, rifle {p['rifle_no_mags_g']} g without mags "
              f"({'IBU ok' if p['ibu_ok'] else 'UNDER IBU 3.5 kg'}), {p['rifle_ready_g']} g ready, "
              f"balance X {p['rifle_cg'][0]:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
