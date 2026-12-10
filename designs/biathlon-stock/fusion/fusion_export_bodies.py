"""Fusion 360 script: export every component's bodies as STL (mm, world frame) plus the evaluated user parameters.

The invariant tests (test_invariants.py) read these files, so they run in pytest without Fusion.
Set STOCK_EXPORT_DIR (module global OUT_DIR or environment variable) before calling run().
Nothing in the design is changed.
"""

import json
import os

import adsk.core
import adsk.fusion

OUT_DIR = os.environ.get("STOCK_EXPORT_DIR", os.path.expanduser("~/stock-export"))
HARDWARE = ("hardware_",)      # bought parts: each body is exported on its own, for the no-snag check


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    os.makedirs(OUT_DIR, exist_ok=True)
    em = design.exportManager
    written = []
    for occ in root.occurrences:
        name = occ.component.name
        if not occ.isLightBulbOn or not occ.bRepBodies.count:     # hidden, or no bodies (option B layout component)
            continue
        if name.startswith(HARDWARE):
            os.makedirs(os.path.join(OUT_DIR, "hardware"), exist_ok=True)
            for i, body in enumerate(occ.bRepBodies):
                opt = em.createSTLExportOptions(body, os.path.join(OUT_DIR, "hardware", f"{name}_{i + 1:02d}.stl"))
                opt.isBinaryFormat = True
                opt.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementMedium
                opt.sendToPrintUtility = False
                em.execute(opt)
            continue
        path = os.path.join(OUT_DIR, name + ".stl")
        opt = em.createSTLExportOptions(occ, path)
        opt.isBinaryFormat = True
        opt.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementMedium
        opt.sendToPrintUtility = False
        em.execute(opt)
        written.append(name)
    params = {p.name: {"expression": p.expression, "value_mm": round(p.value * 10, 4) if p.unit in ("mm", "cm") else p.value,
                       "unit": p.unit} for p in design.userParameters}
    with open(os.path.join(OUT_DIR, "params.json"), "w") as f:
        marking = {a.name: a.value for a in design.attributes.itemsByGroup("biathlon_stock")}
        json.dump({"document": app.activeDocument.name, "components": written, "params": params, "marking": marking},
                  f, indent=1, sort_keys=True)
    print("EXPORT DONE", OUT_DIR, written)
