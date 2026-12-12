"""Fusion 360 script: build the stock from the User Parameters, one part at a time (README §10, §20).

Run after fusion_load_params.py in the same design. Every sketch point is pinned by two driving dimensions whose
expressions are User Parameter expressions, so changing a parameter (or re-running the loader with a new fit record)
moves the geometry. Nothing is typed as a number except the sketch datum.

The model lives in the stock_build package next to this file: params.py holds every parameter (DEMO_PARAMS) and the
build switches, and each part has its own module (skeleton, rear_stock, main_body, forestock, hand_stop, lower_unit,
action_cradle, bungee_clamp, hardware, marking, assembly). Each part is one stage: a run of timeline features that
the design remembers with a fingerprint of the part's code and of every parameter value it read. All parts still
build into this one document.

    run('')                       rebuild only the parts whose code or parameter values changed, plus the parts that
                                  depend on them (the outline feeds rear stock, main body and forestock; the assembly
                                  stage always follows). A design built by the old single script rebuilds in full.
    STOCK_REBUILD=full            clear the design and build every part (as before the split)
    STOCK_PARTS=hand_stop,...     also rebuild these parts even if nothing changed

The report always covers the whole assembly: every body, IBU depths, every chk_*, the joint sections of neighbouring
parts, timeline health and the skipped rounds and notes of every part (README §20).

Layout (see README.md §5 and §10):
  root      = skeleton: user parameters, the side-outline sketch with the two split lines
  rear_stock / main_body / forestock = rigid components (PAHT-CF); each extrudes its own region of the shared outline
  action_cradle = the only part that touches the barrelled action (README §11), fused to the main body for printing
  lower_unit = trigger guard, standing block and grip; hand_stop; bungee_clamp
  hardware_bought = bolts, nuts, washers, pillars, for reading the joints only

Handedness: every lateral feature uses face_side / bolt_dir signed planes and distances. Nothing is mirrored.
"""

import importlib
import os
import sys
import time

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ("rear", "main", "fore", "action", "block", "hstop", "ccover", "rear_alt", "hw", "tubes", "beams")


def _load():
    """Import the stock_build package fresh: Fusion keeps modules loaded between runs."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    for name in [n for n in sys.modules if n == "stock_build" or n.startswith("stock_build.")]:
        del sys.modules[name]
    pkg = importlib.import_module("stock_build")
    pkg.stages()
    return pkg


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if design.userParameters.itemByName("lop") is None:
        raise RuntimeError("Run fusion_load_params.py first.")
    _load()
    from stock_build import builder, params, report
    params.use_sling_type(design)
    mode = "full" if os.environ.get("STOCK_REBUILD", "").lower() == "full" else "auto"
    parts = tuple(p.strip() for p in os.environ.get("STOCK_PARTS", "").split(",") if p.strip())
    unknown = [p for p in parts if p not in {st.name for st in builder.STAGES}]
    if unknown:
        raise ValueError(f"STOCK_PARTS: unknown part(s) {unknown}; parts are {[st.name for st in builder.STAGES]}")
    t0 = time.time()
    b = builder.Builder(design)
    built = b.build(mode, parts)
    recs = b.records()
    problems = [p for st in builder.STAGES for p in recs.get(st.name, {}).get("problems", [])]
    notes = b.run_notes + [n for st in builder.STAGES for n in recs.get(st.name, {}).get("notes", [])]
    if getattr(b, "stale", None):
        notes.append("stale params left: " + ", ".join(b.stale))
    occs = {k: b.occs[k] for k in ORDER if k in b.occs}
    report.report(design, occs, problems, notes=notes, built=built)
    m = recs.get("marking", {}).get("mark")
    print("marking: " + (f"{m['athlete_name']} | {m['athlete_club']} | serial {m['serial']} ({m['revision']})" if m else "none"))
    print(f"build time: {time.time() - t0:.0f} s")
