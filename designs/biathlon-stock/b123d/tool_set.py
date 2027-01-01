"""Printable assembly tool set v1 (issue #89, Darren cards 2026-12-19): sized from a build's parameters.

    python3 tool_set.py out/b1             # writes out/b1/tools/<tool>.step/.stl/.3mf/.png + tools/README.md
    python3 tool_set.py out/b1 --no-images

v1 = "Assembly core":
  A1  T-nut combs: one numbered spacer set per used beam slot. The slide-in T-nuts fill the slot's cavity, so a comb
      is a train of spacers butting between the nuts, end to end along the beam, that holds every nut under its screw
      and stays in the slot for good (Darren 2026-12-14 / 2026-12-19, supersedes one rod per screw). Spacers count
      from the beam's heart end; the train ends TN["end_gap"] short of the far end.
  A3  Beam cut jig: open channel for the 20 x 20 bar, stop wall, saw slot at the front beam length (one cut of the
      bought bar; up to r68 the rest is the rear beam, since r69 that is a separate solid bar with no T-nuts).
  A4  Pillar cut jig (the same channel for the 10 mm tube, saw slot at the pillar length), press drift (pushes each
      bedding pillar up from the washer seat, pilot in its bore) and bed anvil (sits in the action bed so the pillar
      stops flush with it).
  A5  Alignment pin: tapered tip finds the T-nut's thread through a screw hole before the screw goes in.

Every length that follows the stock comes from out/<build>/params.json; the bought-part sizes and tool clearances
below are the only fixed numbers (a print can prove them wrong, so they are here, not in the geometry). Each tool is
modelled in its print orientation (Z up, flat face on z = 0) with every down-facing face at 45 deg or steeper, and
engraved with its ID and the build name.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import build123d as bd
import trimesh

import print_export as PE

# Bought slide-in T-nut, PARTS item 19 (Darren measured 2026-12-08)
TN = {"len": 15.0, "w": 10.0, "t": 4.2,
      "lip": 1.8,            # depth of the slot lips the nut and spacers sit behind (oc_lip_t)
      "end_gap": 0.5,        # the whole train (spacers + nuts) is this much shorter than the beam
      "len_fit": 0.1,        # each spacer printed this much shorter than its gap (so the train never runs long)
      "cav_w": 10.9, "core_w": 7.8, "web": 1.1,     # the slot behind its lips (oc_cav_w, oc_core_w, oc_web_t): it narrows to its floor
      "chamfer": 1.2,        # 45 deg on the spacer's two top long edges (clears the lips' undersides)
      "min_len": 1.0}        # a gap shorter than this gets no spacer
SAW = {"kerf": 1.2,          # saw slot width (hacksaw blade ~0.65 + set)
       "groove": 1.5,        # blade run-out groove in the floor under the slot
       "wall": 3.0, "floor": 3.0, "stop": 4.0, "tail": 12.0}
TOOL = {"label_depth": 0.4, "foot": 0.4,                      # engraving depth, elephant-foot chamfer
        "drift_handle_d": 32.0, "drift_handle_h": 8.0, "drift_extra": 15.0, "drift_pilot_len": 6.0,
        "anvil_len": 40.0, "anvil_tab": 20.0,
        "pin_handle_d": 16.0, "pin_handle_h": 30.0, "pin_shank_len": 35.0, "pin_tip_len": 6.0,
        "pin_tip_d0": 3.0, "pin_tip_d1": 4.0}                 # tip taper: into the M5 thread (minor 4.13)


def load(build: Path) -> dict:
    d = json.loads((Path(build) / "params.json").read_text())
    return {k: v["value_mm"] for k, v in d["params"].items()}, d.get("document", Path(build).name)


# ---------------------------------------------------------------- A1: T-nut combs
def slots(p: dict) -> dict[str, dict]:
    """Every beam slot that holds T-nuts: its beam span (heart end first) and the nut centres (design X)."""
    left, right = ("L", "R") if p["mag_side"] < 0 else ("R", "L")   # mag side is Z = mag_side; Z+ is the right
    mag, far = (left, right)
    fb = (p["oc_fb_x0"], p["oc_fb_x1"])                              # heart end X 140 first
    rb = (p["oc_rb_x1"], p["oc_rb_x0"])                              # heart end X -68 first
    out = {
        "FB-B": {"beam": fb, "nuts": [p["oc_tf_x"], p["oc_f1_x"], p["oc_f3_x"], p["sling_hole_x"]], "what": "front beam, bottom slot"},
        f"FB-{mag}": {"beam": fb, "nuts": [p["oc_hf_x"]], "what": "front beam, mag-side slot"},
        f"FB-{far}": {"beam": fb, "nuts": [p["oc_hf_x"], p["harness_front_position"]], "what": "front beam, harness-side slot"},
    }
    if p.get("oc_rb_tap_d"):                                         # a solid rear bar (r69): tapped, no slots, no T-nuts
        return out
    return out | {
        "RB-B": {"beam": rb, "nuts": [p["lu_rs_x"], p["oc_r2_x"], p["oc_r3_x"]], "what": "rear beam, bottom slot"},
        f"RB-{mag}": {"beam": rb, "nuts": [p["oc_hr_x"], p["oc_r1_x"]], "what": "rear beam, mag-side slot"},
        f"RB-{far}": {"beam": rb, "nuts": [p["oc_hr_x"], p["oc_r1_x"]], "what": "rear beam, far-side slot"},
    }


def beam_jig_note(p: dict) -> str:
    """What the beam cut jig is for: the rear beam is the offcut only while both beams are the same slotted bar."""
    rest = ("the rear bar is a separate solid bar, cut and drilled to rear_bar/rear_bar.png" if p.get("oc_rb_tap_d")
            else "the rest is the rear beam")
    return f"20 x 20 bar: stop wall, saw slot at {p['oc_fb_len']:g} mm (front beam); {rest}"


def spacer_lengths(beam: tuple[float, float], nuts: list[float]) -> list[float]:
    """Gaps along the slot from the heart end: end -> nut 1 -> nut 2 ... -> far end (less end_gap). Distances, mm."""
    x0, x1 = beam
    s = 1.0 if x1 > x0 else -1.0
    d = sorted(abs(x - x0) for x in nuts)
    total = abs(x1 - x0) - TN["end_gap"]
    edges = [0.0]
    for c in d:
        edges += [c - TN["len"] / 2, c + TN["len"] / 2]
    edges.append(total)
    gaps = [edges[i + 1] - edges[i] for i in range(0, len(edges), 2)]
    if any(g < -1e-6 for g in gaps):
        raise ValueError(f"T-nuts overlap or run past the beam: {nuts} on {beam}")
    return gaps


def label(text: str, size: float, x: float, y: float, z: float, along_x=True) -> bd.Part:
    """Text cut TOOL['label_depth'] down from the top face at z."""
    t = bd.Text(text, size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER))
    if not along_x:
        t = t.rotate(bd.Axis.Z, 90)
    return bd.extrude(t, TOOL["label_depth"] + 0.01).moved(bd.Location((x, y, z - TOOL["label_depth"])))


def bottom_chamfer(w: float, t: float) -> float:
    """45 deg cut on a spacer's two core-side edges: pressed against the lips, its bottom is lip + t deep, where the slot's
    half width is (10 - web / sqrt 2) - depth. The slide fit stays free."""
    half = 10.0 - TN["web"] / 2 ** 0.5 - (TN["lip"] + t)
    return max(0.0, w / 2 - (half - FIT["slide"]))


def spacer(length: float, text: str) -> bd.Part:
    """One spacer lying on its core-side face: TN width less slide fit, TN thickness less slide fit, 45 deg top edges.
    Its core-side corners are cut back at 45 deg as far as the slot's own sloping sides need."""
    w, t = TN["w"] - 2 * FIT["slide"], TN["t"] - 2 * FIT["slide"]
    c = min(TN["chamfer"], t - 1.0)
    b = bottom_chamfer(w, t)
    prof = bd.Polygon((-w / 2 + b, 0), (w / 2 - b, 0), (w / 2, b), (w / 2, t - c), (w / 2 - c, t), (-w / 2 + c, t), (-w / 2, t - c), (-w / 2, b), align=None)
    body = bd.extrude(bd.Plane.YZ * prof, length)          # along +X
    top_w = w - 2 * c
    if length >= 8 and top_w >= 4:
        size = min(top_w - 1.0, 4.5)
        if len(text) * size * 0.7 > length - 2:
            size = max(2.0, (length - 2) / (len(text) * 0.7))
        if len(text) * size * 0.7 <= length - 1:
            body -= label(text, size, length / 2, 0, t)
    return body


# ---------------------------------------------------------------- A3 / A4: cut jigs
def cut_jig(section_w: float, cut_len: float, text: str) -> bd.Part:
    """Open channel lying floor-down: stop wall at x = 0, saw slot from cut_len to cut_len + kerf, groove under it."""
    cw = section_w + 2 * FIT["slide"]
    wall, floor, stop = SAW["wall"], SAW["floor"], SAW["stop"]
    h = floor + 0.75 * section_w
    length = stop + cut_len + SAW["kerf"] + SAW["tail"]
    W = cw + 2 * wall
    j = bd.Box(length, W, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
    j -= bd.Box(length - stop, cw, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((stop, 0, floor)))
    xk = stop + cut_len
    j -= bd.Box(SAW["kerf"], W + 2, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((xk, 0, floor)))
    # run-out groove: V (45 deg sides) so its roof needs nothing
    g = SAW["groove"]
    v = bd.Polygon((xk - g, floor + 0.01), (xk + SAW["kerf"] + g, floor + 0.01), (xk + SAW["kerf"] / 2, floor - g - SAW["kerf"] / 2 + 0.01), align=None)
    j -= bd.extrude(bd.Plane.XZ * v, cw / 2, both=True)
    # ID on the top of each wall, along X
    size = min(wall - 0.6, 2.6)
    j -= label(text, size, stop + cut_len / 2, cw / 2 + wall / 2, h)
    j -= label(f"{cut_len:g} mm", size, stop + cut_len / 2, -(cw / 2 + wall / 2), h)
    return j


# ---------------------------------------------------------------- A4: press drift and bed anvil, A5: alignment pin
def drift(p: dict, text: str) -> bd.Part:
    """Handle disc on the plate, rod up (pushes the pillar's end ring inside the washer counterbore), pilot on top."""
    hd, hh = TOOL["drift_handle_d"], TOOL["drift_handle_h"]
    rod_d = p["act_cbore_d"] - 2 * FIT["loose"]
    rod_len = p["act_cbore"] + TOOL["drift_extra"]
    pil_d = p["act_pillar_id"] - 2 * FIT["slide"]
    d = bd.Cylinder(hd / 2, hh, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # 45 deg cone from the disc up into the rod: nothing hangs, and the shoulder is strong
    d += bd.Cone(hd / 2, rod_d / 2, (hd - rod_d) / 2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((0, 0, hh)))
    d += bd.Cylinder(rod_d / 2, rod_len, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((0, 0, hh)))
    top = hh + rod_len
    d += bd.Cylinder(pil_d / 2, TOOL["drift_pilot_len"], align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((0, 0, top)))
    # ID on the rod's top ring, beside the pilot
    d -= label(text, min(3.0, (rod_d - pil_d) / 2 - 0.6), 0, (rod_d + pil_d) / 4, top)
    return d


def anvil(p: dict, text: str) -> bd.Part:
    """Half-round that nests in the action bed (radius less a slide fit), flat face on the plate, curve up; a tab to hold."""
    r = p["act_bed_r"] - FIT["slide"]
    L = TOOL["anvil_len"]
    half = bd.Circle(r) & bd.Rectangle(2 * r, r, align=(bd.Align.CENTER, bd.Align.MIN))   # in YZ: Y across, Z up
    a = bd.extrude(bd.Plane.YZ * half, L)
    tab = bd.Box(TOOL["anvil_tab"], 2 * r, 4.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((L, 0, 0)))
    a += tab
    a -= label(text, 3.0, L + TOOL["anvil_tab"] / 2, 0, 4.0, along_x=False)
    return a


def pin(p: dict, text: str) -> bd.Part:
    """Handle on the plate, shank through the screw hole, tapered tip into the T-nut's thread."""
    hd, hh = TOOL["pin_handle_d"], TOOL["pin_handle_h"]
    sd = p["cap_screw_d"] - 2 * FIT["slide"]
    q = bd.Cylinder(hd / 2, hh, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    q += bd.Cylinder(sd / 2, TOOL["pin_shank_len"], align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((0, 0, hh)))
    z = hh + TOOL["pin_shank_len"]
    q += bd.Cone(TOOL["pin_tip_d1"] / 2, TOOL["pin_tip_d0"] / 2, TOOL["pin_tip_len"], align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((0, 0, z)))
    # ID on the handle's flat top ring, beside the shank
    q -= label(text, min(3.0, (hd - sd) / 2 - 1.0), 0, (hd + sd) / 4, hh)
    return q


# ---------------------------------------------------------------- build + export
FIT: dict = {}


def build_tools(p: dict, doc: str) -> dict[str, tuple[bd.Part, str, str]]:
    """name -> (part in print orientation, material, what it is)."""
    FIT.update({k: p[f"fit_{k}"] for k in ("press", "snug", "slide", "loose")})
    tag = doc.split()[-1]
    out = {}
    for sid, s in slots(p).items():
        gaps = spacer_lengths(s["beam"], s["nuts"])
        parts, y = [], 0.0
        for i, g in enumerate(gaps, 1):
            L = g - TN["len_fit"]
            if L < TN["min_len"]:
                continue
            parts.append(spacer(L, f"{sid}{i}").moved(bd.Location((0, y, 0))))
            y += TN["w"] + 4
        out[f"A1_comb_{sid}"] = (bd.Compound(parts), "PETG",
                                 f"{s['what']}: {len(s['nuts'])} T-nut(s) at X " + ", ".join(f"{x:g}" for x in s["nuts"])
                                 + "; spacers " + ", ".join(f"{sid}{i} {g - TN['len_fit']:.1f}" for i, g in enumerate(gaps, 1)
                                                           if g - TN["len_fit"] >= TN["min_len"]) + " mm, from the heart end")
    out["A3_beam_cut_jig"] = (cut_jig(p["oc_w"], p["oc_fb_len"], f"A3 {tag}"), "PETG",
                              beam_jig_note(p))
    out["A4_pillar_cut_jig"] = (cut_jig(p["act_pillar_d"], p["act_pillar_len"], f"A4 {tag}"), "PETG",
                                f"10 mm tube: saw slot at {p['act_pillar_len']:g} mm (bedding pillars, cut 2)")
    out["A4_pillar_drift"] = (drift(p, "A4"), "PETG", "pushes each bedding pillar up from the washer seat; pilot in its bore")
    out["A4_bed_anvil"] = (anvil(p, f"A4 {tag}"), "PETG", "held in the action bed so the pillar stops flush with the bed")
    out["A5_alignment_pin"] = (pin(p, "A5"), "PETG", "taper finds the T-nut thread through a screw hole; out before the screw")
    return out


def to_mesh(part: bd.Part, path: Path) -> trimesh.Trimesh:
    bd.export_stl(part, str(path), tolerance=0.02, angular_tolerance=0.2)
    return trimesh.load(str(path), force="mesh")


def main(build_dir: str, images: bool = True) -> int:
    build = Path(build_dir)
    p, doc = load(build)
    out = build / "tools"
    out.mkdir(exist_ok=True)
    rows, pngs, bad = [], [], []
    for name, (part, mat, what) in build_tools(p, doc).items():
        if not part.is_valid:
            bad.append(f"{name}: invalid solid")
        bd.export_step(part, str(out / f"{name}.step"))
        m = to_mesh(part, out / f"{name}.stl")
        m, ang = PE.fit_on_plate(m)
        m.export(str(out / f"{name}.stl"))
        PE.write_3mf(m, out / f"{name}.3mf", name)
        oh = PE.overhang_area(m)
        if oh > 1.0:
            bad.append(f"{name}: {oh:.0f} mm2 of down-facing area flatter than 45 deg")
        if images:
            PE.plate_image(m, out / f"{name}.png", f"{name} ({mat})")
            pngs.append(out / f"{name}.png")
        ex = m.extents
        rows.append(f"| {name} | {mat} | {ex[0]:.0f} x {ex[1]:.0f} x {ex[2]:.0f} | {ang:g} | {oh:.0f} | {what} |")
    if images and pngs:
        PE.contact_sheet(pngs, out / "plates.png")
    (out / "README.md").write_text(
        f"# Assembly tool set v1 for {doc}\n\nGenerated by `tool_set.py` from `params.json` (issue #89). PLA or PETG; "
        "no supports. Spacer IDs: beam (FB front, RB rear), slot (B bottom, L left, R right), number from the beam's "
        "heart end.\n\n| Tool | Material | Size on plate (mm) | Turned (deg) | Overhang < 45 deg (mm2) | What |\n"
        "|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    print("\n".join(rows))
    if bad:
        print("FAIL\n  " + "\n  ".join(bad))
        return 1
    print(f"tools: {len(rows)} written to {out}")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(args[0] if args else "out/b1", images="--no-images" not in sys.argv))
