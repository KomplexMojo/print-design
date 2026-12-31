"""The whole Option C stock in build123d: every printed part and every bought part (one STEP + STL per part, hardware/
one STL per body, params.json, stock_assembly.step), so invariants.py and compare_exports.py run on it.

    python3 stock.py --as-built --out out/oc8            # rebuild the oc8 reference (its code and parameters)
    python3 stock.py --out out/b1                         # the current design (design_params.py as it stands)
    python3 stock.py --fit athlete.json --out out/athletes/X   # one athlete: their fit record (build_athlete.py runs it)

The fit inputs (athlete measurements and sides) come from --export's params.json, by default exports/oc8, the
reference athlete. --as-built pins every parameter that differs from design_params.py to the export's value and turns off the code changes
made since that build (zero-support D1-D4 and D6, separate hand stop), so the result is comparable vertex for vertex.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import build123d as bd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import action_template as AT  # noqa: E402
import design_params as DP  # noqa: E402
import heart as H  # noqa: E402
import kernel as K  # noqa: E402
import parts as PA  # noqa: E402
import stock_params_eval as SP  # noqa: E402

LEGACY = ("oc_pin_", "oc_pf_x", "oc_pr", "oc_nut_", "chk_oc_pin", "chk_oc_pr", "chk_oc_pf")
# rows added after oc8 that moved oc8 geometry: --as-built sets them to what oc8 used (new rows are not in its
# params.json, so pinning alone cannot catch them)
AS_BUILT_ROWS = {"belly_ramp_x0": "rel_front_x",       # PR 62: belly ramp top moved from the opening front to the leg
                 # trigger slot card A (2026-12-13): oc8 slot is centred, square-cornered and runs through over its length
                 "act_trig_slot_off": "0 mm", "act_trig_slot_front_r": "pocket_r", "trig_thru_x0": "trigger_slot_x0"}


def load_params(export: Path | None, fit: Path | None, as_built: bool):
    p = SP.from_export(export) if export else SP.from_fit(fit)
    pinned = {}
    if as_built:
        for name, ours, theirs, _, expr in p.check_against(export / "params.json"):
            if name.startswith(LEGACY) or ours is None:
                continue
            pinned[name] = expr
        pinned.update(AS_BUILT_ROWS)
        p = p.override(**pinned)
    return p, pinned


def serial(p, name, club, revision):
    """stock_params.config_serial from our parameter values (cm, the legacy CAD internal unit, so serials stay the same: mm -> cm)."""
    vals = {n: (p[n] / 10 if unit in ("mm", "cm") else p[n]) for n, (unit, _) in p.rows.items()}
    return SP.SP.config_serial(vals, name, club, revision)


def build(p, F, mark_lines):
    t0 = time.time()
    R = K.Rounder()
    kit = PA.Kit()
    lower = None
    if F.split_lower:
        heart, lower, RH = H.build(p, zero_support=F.zero_support, split=True)
    else:
        heart, RH = H.build(p, zero_support=F.zero_support, as_built=F.as_built)
    R.notes += RH.notes
    R.square += RH.square
    fore = PA.forestock(p, R, F, mark_lines)        # name + serial debossed (parts.marking)
    hs = PA.hand_stop(p, R, trim=not F.as_built)
    pieces = K.cut_all(hs, fore)                       # assembly: hand stop nested under the forend
    if F.fuse_handstop:
        for x in pieces:
            fore = K.fuse(fore, x)
        hs = None
    else:
        hs = pieces[0]
        for x in pieces[1:]:
            R.notes.append(f"hand stop: removed a {x.volume:.0f} mm3 sliver left by the nest cut")
    rear = PA.rear_stock(p, R, F)
    PA.beams(p, kit)
    fore, hs = PA.option_c_fore(p, R, F, kit, fore, hs)
    rear = PA.option_c_rear(p, R, F, kit, rear)
    PA.option_c_heart_hw(p, kit)
    if lower is not None:
        heart, lower, block = PA.lower_joint(p, kit, heart, lower, RH)
    PA.hardware_bought(p, kit, F)
    if F.option_d:
        heart = PA.option_d_panels(p, R, heart, "main_body")
    out = {"rear_stock": rear, "main_body": heart, "forestock": fore, "bungee_clamp": PA.bungee_clamp(p),
           "bolt_caps": bd.Compound(kit.caps)}
    if hs is not None:
        out["hand_stop"] = hs
    if lower is not None:
        out["grip_guard"] = lower
        out["standing_block"] = block
    # quick-print fit cradle from the action template (Darren 2026-12-12); a test print, not part of the stock
    fit = None
    if not F.as_built:
        t = AT.template_for(p)
        full = t.fit_cradle(R)
        fit = {"fit_cradle": full, "fit_cradle_short": t.fit_cradle_short(full)}
    if fit is not None:     # harness and bungee test prints (Darren 2026-12-14): slices of the finished parts
        fit.update(PA.test_prints(p, out))
    return out, kit, R, time.time() - t0, fit


VIEW_COLORS = {"main_body": (0.80, 0.78, 0.71), "forestock": (0.62, 0.72, 0.80), "rear_stock": (0.74, 0.80, 0.64),
               "hand_stop": (0.86, 0.66, 0.52), "grip_guard": (0.80, 0.70, 0.55), "standing_block": (0.72, 0.62, 0.50), "bungee_clamp": (0.70, 0.62, 0.80), "bolt_caps": (0.35, 0.35, 0.35)}


def assembly_step(out_dir: Path, parts, kit):
    """One STEP of the whole stock for viewing (OCP viewer, or any CAD app that opens STEP): one named, coloured component
    per printed part, plus the beams and bought hardware. View only; the parts' own STEPs are for printing."""
    kids = []
    for name, s in parts.items():
        c = bd.Compound(children=[x for x in s.solids()], label=name)
        c.color = bd.Color(*VIEW_COLORS.get(name, (0.7, 0.7, 0.7)))
        kids.append(c)
    for tag, bodies, col in (("beams", kit.beams, (0.85, 0.85, 0.88)), ("hardware", kit.bought, (0.25, 0.25, 0.27))):
        if bodies:
            kids.append(bd.Compound(children=[bd.Solid(b.wrapped) if not isinstance(b, bd.Solid) else b
                                              for b in bodies], label=tag))
            kids[-1].color = bd.Color(*col)
    bd.export_step(bd.Compound(children=kids, label="biathlon_stock"), str(out_dir / "stock_assembly.step"))


def export_test_print(s, out_dir: Path, name):
    """STEP + STL of one test print. OCCT can mesh a freshly cut slice open where the same shape read back from its STEP
    meshes closed (harness test print at hand stop 345, #108); the stock's own parts are always meshed from the STEP."""
    step = out_dir / f"{name}.step"
    bd.export_step(s, str(step))
    try:
        K.export_stl(s, out_dir / f"{name}.stl")
    except RuntimeError:
        sols = bd.import_step(str(step)).solids()
        if len(sols) != 1:
            raise
        K.export_stl(sols[0], out_dir / f"{name}.stl")


def export(out_dir: Path, parts, kit, p, R, seconds, meta, keep_rows=None, fit=None):
    """keep_rows: write only these parameter rows (--as-built: the reference's own rows, so a row added since, and the
    invariants keyed on it with needs_param / absent_param, reads as absent, like the reference)"""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "hardware").mkdir(exist_ok=True)
    for old in list(out_dir.glob("*.stl")) + list((out_dir / "hardware").glob("*.stl")):
        old.unlink()
    rep = {"seconds": round(seconds, 1), "parts": {}, **meta}
    for name, s in parts.items():
        bd.export_step(s, str(out_dir / f"{name}.step"))
        st = bd.import_step(str(out_dir / f"{name}.step"))
        sols = st.solids()
        if len(sols) == 1:
            K.export_stl(sols[0], out_dir / f"{name}.stl")
        else:       # bolt caps: one STL of several closed bodies
            import trimesh
            ms = []
            for i, so in enumerate(sols):
                tmp = out_dir / f"_{name}_{i}.stl"
                ms.append(K.export_stl(so, tmp))
                tmp.unlink()
            trimesh.util.concatenate(ms).export(str(out_dir / f"{name}.stl"))
        rep["parts"][name] = {"bodies": len(sols), "valid": all(x.is_valid for x in sols),
                              "volume_mm3": round(sum(x.volume for x in sols), 1)}
    for tag, bodies in (("hardware_beams", kit.beams), ("hardware_bought", kit.bought)):
        for i, b in enumerate(bodies):
            K.export_stl(b, out_dir / "hardware" / f"{tag}_{i + 1:02d}.stl", max_edge=0)
    assembly_step(out_dir, parts, kit)
    # fit/: test prints made from the action template (fit cradle), kept out of the stock's part list and assembly
    if fit:
        (out_dir / "fit").mkdir(exist_ok=True)
        rep["fit"] = {}
        for name, s in fit.items():
            export_test_print(s, out_dir / "fit", name)
            rep["fit"][name] = {"bodies": len(s.solids()), "valid": all(x.is_valid for x in s.solids()),
                                "volume_mm3": round(sum(x.volume for x in s.solids()), 1)}
    params = {n: {"expression": expr, "unit": unit, "value_mm": round(p[n], 4)} for n, (unit, expr) in p.rows.items()
              if keep_rows is None or n in keep_rows}
    (out_dir / "params.json").write_text(json.dumps(
        {"document": "build123d " + meta.get("tag", ""), "components": list(parts), "params": params,
         "marking": meta.get("marking", {})}, indent=1))
    rep["rounds_reduced"] = R.notes
    rep["rounds_left_square"] = R.square
    rep["kernel_crashes_caught"] = R.crashes
    rep["fuzzy_booleans_mm"] = K.FUZZY
    (out_dir / "build_report.json").write_text(json.dumps(rep, indent=1))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", default=str(SP.STOCK / "exports" / "oc8"), help="build or export folder whose params.json holds the fit inputs")
    ap.add_argument("--fit", help="fit record JSON from the fit app: build that athlete (measurements, block, butt, "
                    "sling, mag side, name and club from the record)")
    ap.add_argument("--as-built", action="store_true", help="rebuild that export exactly (oc8 reference)")
    ap.add_argument("--revision", default="r68" if DP.OPTION_D else "r66", help="design revision for the serial (current builds)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.fit and a.as_built:
        ap.error("--as-built rebuilds an export; it cannot take --fit")
    export_dir = Path(a.export)
    fit_doc, choices = None, {}
    if a.fit:
        fit_doc = SP.SP.load_fit(a.fit)
        p, pinned = SP.from_fit(Path(a.fit)), {}
        name, club = SP.fit_marking(fit_doc)
        choices = {k: {"value": v, "source": src} for k, (v, src) in SP.fit_choices(fit_doc).items()}
    else:
        p, pinned = load_params(export_dir, None, a.as_built)
        pj = json.loads((export_dir / "params.json").read_text())
        name, club = SP.marking_inputs()
    if a.as_built:
        F = PA.Flags(zero_support=False, fuse_handstop=True, split_lower=False, as_built=True)
        mk = dict(pj.get("marking", {}))
        rev, ser = mk.get("revision", "r65"), mk.get("serial", "")
    else:
        F = PA.Flags(zero_support=True, fuse_handstop=False, split_lower=True, option_d=DP.OPTION_D)
        rev = a.revision
        ser = serial(p, name, club, rev)
    lines = [name.upper(), "  ·  ".join(t for t in (club.upper(), ser) if t)]
    parts, kit, R, dt, fit = build(p, F, lines)
    meta = {"tag": Path(a.out).name, "as_built": a.as_built, "pinned_params": pinned,
            "zero_support": F.zero_support, "fuse_handstop": F.fuse_handstop, "split_lower": F.split_lower, "as_built_code": F.as_built,
            "option_d": F.option_d,
            "marking": {"athlete_name": name, "athlete_club": club, "serial": ser, "revision": rev},
            "params_source": str(Path(a.fit).resolve()) if a.fit else f"{export_dir.name}/params.json fit inputs + design_params.py",
            "choices": choices}
    rep = export(Path(a.out), parts, kit, p, R, dt, meta, keep_rows=set(pj["params"]) if a.as_built else None, fit=fit)
    print(json.dumps({k: v for k, v in rep.items()}, indent=1))


if __name__ == "__main__":
    main()
