"""Build the option C heart in build123d and write STEP + STL + a build report.

    python3 build.py                       # athlete of exports/oc8, parameters from the source (design_params.py)
    python3 build.py --export ../exports/oc8 --as-built --out out/oc8
    python3 build.py --fit ~/Downloads/biathlon-fit-<athlete>.json --out out/<athlete>

--as-built also applies the few rows where the source has moved on since that export was built (only grip_sc_x0 for
oc8, the queued grip-scallop change), so the result can be compared with the export face for face.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build123d as bd  # noqa: E402

import heart  # noqa: E402
import kernel as K  # noqa: E402
import stock_params_eval as E  # noqa: E402

AS_BUILT = {"oc8": {"grip_sc_x0": "35 mm", "belly_ramp_x0": "rel_front_x"}}     # source rows changed after that export was built (not yet rebuilt)


def exact_volume(s):
    """Volume at 1e-7 relative precision (Solid.volume uses OCCT's coarse default)."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(s.wrapped, g, 1e-7, False, False)
    return g.Mass()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", default=str(E.STOCK / "exports" / "oc8"))
    ap.add_argument("--fit", help="fit record JSON instead of the export's athlete")
    ap.add_argument("--as-built", action="store_true")
    ap.add_argument("--out", default=str(HERE / "out" / "heart"))
    a = ap.parse_args(argv)
    exp = Path(a.export)
    p = E.from_fit(Path(a.fit)) if a.fit else E.from_export(exp)
    if a.as_built:
        p = p.override(**AS_BUILT.get(exp.name, {}))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t = time.time()
    h, R = heart.build(p, as_built=a.as_built)
    dt = time.time() - t
    bd.export_step(h, str(out / "main_body.step"))
    # mesh the STEP as written: the in-memory solid keeps triangulations from the fillet probes and can mesh open
    st = bd.import_step(str(out / "main_body.step"))
    K.export_stl(st if isinstance(st, bd.Solid) else st.solids()[0], out / "main_body.stl")
    rep = {"seconds": round(dt, 1), "volume_mm3": round(exact_volume(h), 1), "valid": h.is_valid, "solids": len(h.solids()),
           "bbox": [[round(v, 3) for v in (bb.min.X, bb.min.Y, bb.min.Z)], [round(v, 3) for v in (bb.max.X, bb.max.Y, bb.max.Z)]]
           if (bb := h.bounding_box()) else None,
           "rounds_reduced": R.notes, "rounds_left_square": R.square, "kernel_crashes_caught": R.crashes,
           "fuzzy_booleans_mm": K.FUZZY, "params_source": a.fit or f"{exp.name}/params.json fit inputs + design_params.py",
           "overrides": AS_BUILT.get(exp.name, {}) if a.as_built else {}}
    (out / "build_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
