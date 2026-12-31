"""Slice a built design with the Bambu Studio CLI and read back time and filament."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import yaml

from . import config, profiles


def find_bambu_studio() -> str:
    configured = os.environ.get("BAMBU_STUDIO") or config.slicer_config().get("bambu_studio")
    candidates = [configured] if configured else []
    system = platform.system()
    if system == "Darwin":
        candidates.append("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio")
    elif system == "Windows":
        candidates.append(str(Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Bambu Studio/bambu-studio.exe"))
    candidates += [shutil.which("bambu-studio") or "", shutil.which("BambuStudio") or ""]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise SystemExit("Bambu Studio not found. Set bambu_studio in printer/slicer.yaml or the BAMBU_STUDIO env var.")


def read_slice_info(path: Path) -> dict:
    """Pull per-plate time and filament from Metadata/slice_info.config in a sliced 3MF."""
    info = {"plates": []}
    with zipfile.ZipFile(path) as z:
        if "Metadata/slice_info.config" not in z.namelist():
            return info
        root = ET.fromstring(z.read("Metadata/slice_info.config"))
    for plate in root.iter("plate"):
        meta = {m.get("key"): m.get("value") for m in plate.findall("metadata")}
        filaments = [{k: f.get(k) for k in ("type", "color", "used_m", "used_g")} for f in plate.findall("filament")]
        seconds = int(float(meta.get("prediction", 0) or 0))
        info["plates"].append({
            "index": meta.get("index"),
            "time_s": seconds,
            "time": f"{seconds // 3600}h {seconds % 3600 // 60}m",
            "weight_g": float(meta.get("weight", 0) or 0),
            "filaments": filaments,
        })
    return info


def manifest(name: str) -> dict | None:
    """designs/<name>/slice.yaml: a design sliced from finished print files, one preset per part."""
    path = config.DESIGNS / name / "slice.yaml"
    return yaml.safe_load(path.read_text()) if path.exists() else None


def slice_design(name: str, variant: str | None = None, extra_args: list[str] | None = None,
                 part: str | None = None, set_name: str | None = None, material: str | None = None) -> dict:
    listed = manifest(name)
    if listed:
        return _slice_part(name, listed, part, set_name, material, variant, extra_args)
    if part or set_name or material:
        raise SystemExit(f"{name} has no slice.yaml: it takes no part, --set or --material (use --profile)")
    out = config.out_dir(name)
    report_path = out / "report.json"
    if not report_path.exists():
        raise SystemExit(f"Build {name} first: printloop build {name}")
    report = json.loads(report_path.read_text())
    if report["status"] == "fail":
        print("warning: printability checks failed; slicing anyway", file=sys.stderr)

    module = config.load_part_module(name)
    if module.REVISION != report["revision"]:
        raise SystemExit(f"part.py is at r{module.REVISION} but the last build was r{report['revision']}; rebuild first")
    variant = variant or getattr(module, "SLICE_PROFILE", None)
    paths = profiles.profile_paths(variant)
    stem = config.stem(name, report["revision"]) + (f"-{variant}" if variant else "")
    stls = [str(out / p["stl"]) for p in report["parts"].values()]
    result = {"design": name, "revision": report["revision"], "variant": variant or "default"}
    return _run(out, stem, paths, stls, ["--arrange", "1"], extra_args, result)


def _slice_part(name, listed, part, set_name, material, variant, extra_args) -> dict:
    parts = listed["parts"]
    usage = f"printloop slice {name} PART [--set {'|'.join(listed['sets'])}] [--material ...]\nparts: {', '.join(parts)}"
    if variant:
        raise SystemExit(f"{name} takes no --profile: its presets are listed per part in slice.yaml\n{usage}")
    if part not in parts:
        raise SystemExit((f"No part '{part}'. " if part else "Name the part to slice. ") + usage)
    spec = parts[part]
    set_name = set_name or listed["default_set"]
    if set_name not in spec:
        raise SystemExit(f"{part} has no '{set_name}' preset; it has: {', '.join(k for k in listed['sets'] if k in spec)}")
    preset_set = listed["sets"][set_name]
    material = material or spec[set_name]["material"]
    if material not in preset_set["filaments"]:
        raise SystemExit(f"material '{material}' is not offered on the {set_name} set: {', '.join(preset_set['filaments'])}")
    source = config.DESIGNS / name / listed["build"] / f"{part}.3mf"
    if not source.exists():
        raise SystemExit(f"Missing print file {source}: build the stock and run print_export.py first")

    out = config.out_dir(name)
    presets = profiles.index_presets(profiles.search_dirs())
    chosen = {"machine": preset_set["machine"], "process": spec[set_name]["process"],
              "filament": preset_set["filaments"][material]}
    paths = {}
    (out / "profiles").mkdir(exist_ok=True)
    for kind, preset in chosen.items():
        paths[kind] = out / "profiles" / f"{kind}.json"
        paths[kind].write_text(json.dumps(profiles.flatten(preset, presets), indent=2, sort_keys=True))
    build = Path(listed["build"]).parent.name
    stem = f"{name}-{build}-{part}-{set_name}-{material}"
    result = {"design": name, "build": build, "part": part, "set": set_name, "material": material,
              "by_hand": spec.get("by_hand", [])}
    # --arrange 0 --orient 0: the print files are already turned and placed (the main body only just fits).
    return _run(out, stem, paths, [str(source)], ["--arrange", "0", "--orient", "0"], extra_args, result)


def _run(out, stem, paths, inputs, placement, extra_args, result) -> dict:
    target = out / f"{stem}.gcode.3mf"
    cmd = [
        find_bambu_studio(),
        *placement,
        "--load-settings", f"{paths['machine']};{paths['process']}",
        "--load-filaments", str(paths["filament"]),
        "--slice", "0",
        "--debug", "2",
        "--outputdir", str(out),
        "--export-3mf", target.name,
        *(extra_args or []),
        *inputs,
    ]
    print(" ".join(f'"{c}"' if " " in c else c for c in cmd))
    target.unlink(missing_ok=True)      # never report a file left by an earlier run
    proc = subprocess.run(cmd, capture_output=True, text=True)
    (out / "slice.log").write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr)
    if not target.exists() and (config.ROOT / target.name).exists():
        shutil.move(config.ROOT / target.name, target)
    if proc.returncode != 0 or not target.exists():
        raise SystemExit(f"Bambu Studio exited with {proc.returncode}; see {out / 'slice.log'}")

    # Startup G-code gate (Darren 2026-12-15): refuse the slice unless its machine G-code is Bambu's exact one.
    from . import startcheck
    fails = startcheck.check(target)
    if fails:
        bad = target.with_name(target.name.replace(".gcode.3mf", ".UNSAFE.gcode.3mf"))
        target.replace(bad)
        raise SystemExit("STARTUP G-CODE CHECK FAILED; renamed to " + bad.name + ", do not print:\n  - "
                         + "\n  - ".join(fails))

    result = {**result, "file": target.name,
              "profiles": {k: json.loads(p.read_text()).get("name") for k, p in paths.items()},
              **read_slice_info(target)}
    (out / f"{stem}.slice.json").write_text(json.dumps(result, indent=2))
    return result


def open_in_bambu_studio(path: Path) -> None:
    system = platform.system()
    if system == "Darwin":
        subprocess.run(["open", "-a", "BambuStudio", str(path)], check=False)
    elif system == "Windows":
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        subprocess.Popen([find_bambu_studio(), str(path)])
