"""Write the biathlon-stock Bambu Studio user presets (printer, process, filament).

Each preset is a small user preset that `inherits` a Bambu Studio system preset for the
H2S and only overrides what the stock needs. Import the JSON files with
File > Import > Import Configs in Bambu Studio. Edit the tables below, then run
`python printer/presets/biathlon-stock/make_presets.py` to regenerate.

Parent names were checked against Bambu Studio's installed BBL profiles on 2026-11-23.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent
VERSION = "2.0.0.0"   # oldest preset format we target; Bambu Studio accepts newer apps reading it

PRINTER_04 = "H2S 0.4 hardened - Stock proto"
PRINTER_06 = "H2S 0.6 hardened - Stock final"
SYS_04 = "Bambu Lab H2S 0.4 nozzle"
SYS_06 = "Bambu Lab H2S 0.6 nozzle"


def x3(v):
    """Per-extruder-variant values (Standard, High Flow, E3D High Flow)."""
    return [str(v)] * 3


def user_preset(kind: str, name: str, inherits: str, settings: dict) -> dict:
    data = {"type": kind, "name": name, "inherits": inherits, "from": "User",
            "instantiation": "true", "is_custom_defined": "0", "version": VERSION}
    data[{"machine": "printer_settings_id", "process": "print_settings_id",
          "filament": "filament_settings_id"}[kind]] = [name] if kind == "filament" else name
    data.update(settings)
    return data


# ------------------------------------------------------------------ printers
PRINTERS = {
    PRINTER_04: (SYS_04, {"nozzle_type": ["hardened_steel"] * 3}),
    PRINTER_06: (SYS_06, {"nozzle_type": ["hardened_steel"] * 3}),
}

# ------------------------------------------------------------------ process
# Values follow designs/biathlon-stock/b123d/PRINT_GUIDE.md ("Material and part", "Supports, bridges and
# first layer"); tests/test_stock_slice.py holds the guide's table. designs/biathlon-stock/slice.yaml says
# which part takes which preset.
# Shared by every process preset: supports only where painted, Support for PA/PET (or PLA/PETG) as the
# interface filament (set by hand), aligned seam, Arachne walls for the thin rims.
COMMON = {
    "enable_support": "1",
    "support_type": "tree(manual)",       # only painted enforcers get support
    "support_threshold_angle": "30",
    "support_on_build_plate_only": "0",   # inlet/mag-well ceilings rise from the part itself
    "support_interface_top_layers": "2",
    "support_interface_bottom_layers": "2",
    "support_interface_pattern": "rectilinear",
    "support_interface_spacing": "0",
    "support_top_z_distance": "0",        # 0 only with the separate interface filament
    "support_object_xy_distance": "0.4",
    "max_bridge_length": "25",
    "bridge_flow": "1",
    "bridge_speed": x3(30),
    "enable_prime_tower": "0",
    "seam_position": "aligned",
    "wall_generator": "arachne",
    "detect_thin_wall": "1",
    "xy_hole_compensation": "0",          # hole sizes come from printloop.fits in the CAD
    "xy_contour_compensation": "0",
    "print_sequence": "by layer",
}

PROTO = {   # 0.4 nozzle, 0.24 mm, PLA (indoor fit) or PETG HF (outdoor dry-fire): 4 walls, 20 % grid, 4 / 4
    **COMMON,
    "layer_height": "0.24",
    "wall_loops": "4",
    "sparse_infill_density": "20%",
    "sparse_infill_pattern": "grid",
    "top_shell_layers": "4",
    "bottom_shell_layers": "4",
    "top_shell_thickness": "0.8",
    "elefant_foot_compensation": "0.15",
}

FINAL = {   # 0.6 hardened nozzle, 0.24 mm, strength first
    **COMMON,
    "layer_height": "0.24",
    "top_shell_layers": "7",
    "bottom_shell_layers": "6",
    "top_shell_thickness": "1.6",
    "bottom_shell_thickness": "1.4",
    "sparse_infill_pattern": "gyroid",    # isotropic, no crossing-over-itself weak points
    "infill_wall_overlap": "25%",
    "outer_wall_speed": x3(60),
    "inner_wall_speed": x3(100),
    "sparse_infill_speed": x3(150),
    "internal_solid_infill_speed": x3(120),
    "top_surface_speed": x3(80),
    "initial_layer_speed": x3(30),
    "initial_layer_infill_speed": x3(50),
    "elefant_foot_compensation": "0.2",
}

# The interface filament swap needs a prime tower (main body, grip guard only).
TOWER = {"enable_prime_tower": "1", "flush_into_infill": "1", "flush_into_support": "1"}


def brim(mm):
    if not mm:
        return {"brim_type": "no_brim", "brim_width": "0"}
    return {"brim_type": "outer_only", "brim_width": str(mm), "brim_object_gap": "0"}


def final(walls, infill, brim_mm, top=7, bottom=6, **extra):
    return {**FINAL, "wall_loops": str(walls), "sparse_infill_density": f"{infill}%",
            "top_shell_layers": str(top), "bottom_shell_layers": str(bottom), **brim(brim_mm), **extra}


def proto(brim_mm, **extra):
    return {**PROTO, **brim(brim_mm), **extra}


# part name in the preset: (brim mm, extra settings)
_PARTS = {
    "main": (0, TOWER),        # no brim: the part is 335.8 mm on a 340 mm plate
    "fore": (8, {"elefant_foot_compensation": "0.15"}),
    "rear": (12, {"elefant_foot_compensation": "0.15"}),
    "hand stop": (5, {}),
    "grip guard": (8, TOWER),
    "block": (5, {}),
    "small": (0, {}),          # bolt caps, bore plug, bungee clamp bar
}
# final: walls, infill %, top, bottom
_FINAL = {"main": (8, 50, 7, 6), "fore": (6, 40, 7, 6), "rear": (6, 40, 7, 6), "hand stop": (6, 100, 7, 6),
          "grip guard": (8, 60, 7, 6), "block": (6, 40, 6, 6), "small": (4, 40, 5, 5)}
_NOTE = {"main": "Paint supports; add mouse ears and the 100% modifiers (PRINT_GUIDE).",
         "fore": "Add the 100% modifiers (PRINT_GUIDE).",
         "rear": "Add the 100% modifier from X -240 to the butt (PRINT_GUIDE).",
         "grip guard": "Paint support on the trigger opening floor only."}

PROCESSES = {}
for _part, (_brim, _extra) in _PARTS.items():
    _walls, _infill, _top, _bottom = _FINAL[_part]
    _more = dict(_extra)
    if _infill == 100:
        _more["sparse_infill_pattern"] = "zig-zag"     # gyroid is not offered at 100 %
    PROCESSES[f"Stock final {_part} 0.24 @H2S 0.6"] = (
        "0.24mm Balanced Quality @BBL H2S 0.6 nozzle", "06", final(_walls, _infill, _brim, _top, _bottom, **_more),
        f"Biathlon stock {_part}: final. {_NOTE.get(_part, '')}".strip())
    PROCESSES[f"Stock proto {_part} 0.24 @H2S 0.4"] = (
        "0.24mm Standard @BBL H2S", "04", proto(_brim, **_extra),
        f"Biathlon stock {_part}: prototype, PLA or PETG HF. {_NOTE.get(_part, '')}".strip())

for _name, _brim in (("test", 0), ("cradle", 5)):
    PROCESSES[f"Stock {_name} 0.20 @H2S 0.4"] = (
        "0.20mm Standard @BBL H2S", "04", proto(_brim, layer_height="0.2", wall_loops="3",
                                              sparse_infill_density="15%"),
        "Biathlon stock test prints: harness and bungee slices, fit cradles.")

PROCESSES["Stock final TPU pad 0.24 @H2S 0.6"] = (
    "0.24mm Balanced Quality @BBL H2S 0.6 nozzle", "06", {
        **COMMON, "enable_support": "0", "wall_loops": "3", "top_shell_layers": "5",
        "bottom_shell_layers": "4", "sparse_infill_pattern": "gyroid", "sparse_infill_density": "20%",
        "outer_wall_speed": x3(30), "inner_wall_speed": x3(40), "sparse_infill_speed": x3(50),
        "initial_layer_speed": x3(20), **brim(0)},
    "Biathlon stock butt pad in TPU 90A, flat on its mounting face. External spool.")

# ------------------------------------------------------------------ filament
FILAMENTS = {
    # name: (parent, printer, settings, description)
    "Stock PLA Basic proto @H2S 0.4": ("Bambu PLA Basic @BBL H2S", "04", {},
        "Prototype fit parts, indoors only. AMS 2 Pro, dry 50 C 8 h if opened > 1 week."),
    "Stock PETG HF outdoor @H2S 0.4": ("Bambu PETG HF @BBL H2S", "04", {
        "nozzle_temperature": ["250"], "fan_max_speed": ["40"], "fan_min_speed": ["10"], "overhang_fan_speed": ["80"]},
        "Outdoor dry-fire prototypes. AMS 2 Pro, dry 65 C 8 h. Less fan for layer bond."),
    "Stock PAHT-CF final @H2S 0.6": ("Bambu PAHT-CF @BBL H2S 0.6 nozzle", "06", {
        "chamber_temperatures": ["60"], "nozzle_temperature": ["290"], "fan_max_speed": ["20"], "fan_min_speed": ["0"],
        "overhang_fan_speed": ["50"]},
        "Final structural parts. Dry 80 C 12 h in a dryer, print from it via external spool. Glue on plate."),
    "Stock ASA final @H2S 0.6": ("Bambu ASA @BBL H2S 0.6 nozzle", "06", {
        "chamber_temperatures": ["60"], "nozzle_temperature": ["265"], "fan_max_speed": ["30"], "fan_min_speed": ["10"],
        "overhang_fan_speed": ["60"]},
        "Accessories. AMS 2 Pro, dry 65 C 12 h."),
    "Stock TPU 90A pad @H2S 0.6": ("Bambu TPU 90A @BBL H2S 0.6 nozzle", "06", {},
        "Butt pad. External spool only (soft TPU is not AMS-safe). Dry 65 C 8 h."),
}


def main() -> None:
    printer_names = {"04": [SYS_04, PRINTER_04], "06": [SYS_06, PRINTER_06]}
    out = {}
    for name, (parent, s) in PRINTERS.items():
        out[f"machine/{name}.json"] = user_preset("machine", name, parent, s)
    for name, (parent, p, s, desc) in PROCESSES.items():
        out[f"process/{name}.json"] = user_preset("process", name, parent,
            {**s, "description": desc, "compatible_printers": printer_names[p]})
    for name, (parent, p, s, desc) in FILAMENTS.items():
        out[f"filament/{name}.json"] = user_preset("filament", name, parent,
            {**s, "description": desc, "compatible_printers": printer_names[p]})
    for stale in set(HERE.glob("*/*.json")) - {HERE / rel for rel in out}:
        stale.unlink()
    for rel, data in out.items():
        path = HERE / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=4, sort_keys=True) + "\n")
    print(f"wrote {len(out)} presets to {HERE}")


if __name__ == "__main__":
    main()
