"""Startup G-code gate: a sliced file may go to the printer only if its machine G-code is exactly Bambu's.

RULE (Darren 2026-12-15): the printer's startup steps must be respected; missing them can damage the
printer. On 2026-12-15 a slice with a generic start G-code (no H2S homing, nozzle wipe or AMS load) made
the H2S grind and was powered off by hand.

`check(path)` opens a sliced .gcode.3mf and, for every plate, fails unless:
  1. the project's printer_model is the expected printer (printer/h2s.yaml `printer.name`);
  2. each machine G-code template it carries (start, end, filament change, layer change, timelapse,
     wrapping detection) is byte-identical to the one in the installed Bambu Studio system preset for that
     printer model and nozzle ("Bambu Lab H2S 0.4 nozzle", with its `include`d templates);
  3. the plate's executed start block (EXECUTABLE_BLOCK_START to MACHINE_START_GCODE_END) is non-empty and
     contains the template's own header line (";===== machine: H2S ...") and its first command lines;
  4. when the plate uses the AMS (the template's filament-change code has M620), the plate G-code has M620.

`printloop slice` runs it after every slice and refuses the output on failure; `printloop check-gcode FILE`
runs it by hand. Run it before ANY file is sent to the printer, by any route.
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

from . import config, profiles

GCODE_KEYS = ("machine_start_gcode", "machine_end_gcode", "change_filament_gcode", "layer_change_gcode",
              "time_lapse_gcode", "wrapping_detection_gcode")


def expected_printer() -> str:
    return config.printer_config()["printer"]["name"]


def system_machine(model: str, nozzle: str, dirs: list[Path] | None = None) -> dict:
    """The installed system preset for this printer and nozzle, flattened with its included templates."""
    name = f"{model} {nozzle} nozzle"
    presets = profiles.index_presets(dirs or profiles.default_profile_dirs())
    if name not in presets or presets[name]["data"].get("from", "system") != "system":
        raise SystemExit(f"Startup check: system preset '{name}' not found. Is Bambu Studio installed?")
    return profiles.flatten(name, presets)


def _command_lines(gcode: str, n: int = 5) -> list[str]:
    """The first n real command lines of a template (no comments, no {placeholders})."""
    out = []
    for line in gcode.splitlines():
        line = line.split(";", 1)[0].strip()
        if line and "{" not in line and "[" not in line:
            out.append(line)
        if len(out) == n:
            break
    return out


def check(path: Path, dirs: list[Path] | None = None) -> list[str]:
    """Return a list of failures (empty = safe to send)."""
    path = Path(path)
    fails: list[str] = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if "Metadata/project_settings.config" not in names:
            return [f"{path.name}: no Metadata/project_settings.config, so the printer settings can't be checked"]
        settings = json.loads(z.read("Metadata/project_settings.config"))
        plates = sorted(n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode", n))
        if not plates:
            return [f"{path.name}: no sliced plate G-code inside"]

        model = settings.get("printer_model", "")
        want = expected_printer()
        if model != want:
            fails.append(f"printer_model is '{model}', expected '{want}'")
            return fails
        nozzle = settings.get("nozzle_diameter", ["0.4"])
        nozzle = f"{float(nozzle[0] if isinstance(nozzle, list) else nozzle):.1f}"
        system = system_machine(model, nozzle, dirs)

        for key in GCODE_KEYS:
            if key not in system:
                continue
            if settings.get(key) != system[key]:
                fails.append(f"{key} differs from the '{system['name']}' system preset "
                             f"({len(settings.get(key, ''))} vs {len(system[key])} chars)")

        start = system.get("machine_start_gcode", "")
        header = next((l.strip() for l in start.splitlines() if l.strip()), "")
        commands = _command_lines(start)
        uses_ams = "M620" in system.get("change_filament_gcode", "")
        for plate in plates:
            gcode = z.read(plate).decode("utf-8", "replace")
            a, b = gcode.find("; EXECUTABLE_BLOCK_START"), gcode.find("; MACHINE_START_GCODE_END")
            if a < 0 or b < 0 or b <= a:
                fails.append(f"{plate}: start block markers missing")
                continue
            block = gcode[a:b]
            if header and header not in block:
                fails.append(f"{plate}: start block lacks the system header '{header}'")
            missing = [c for c in commands if c not in block]
            if missing:
                fails.append(f"{plate}: start block lacks system start commands {missing}")
            if uses_ams and "M620" not in gcode:
                fails.append(f"{plate}: no M620 (AMS load) anywhere in the G-code")
    return fails


def require(path: Path) -> None:
    fails = check(path)
    if fails:
        raise SystemExit("STARTUP G-CODE CHECK FAILED, do not print " + Path(path).name + ":\n  - "
                         + "\n  - ".join(fails))
