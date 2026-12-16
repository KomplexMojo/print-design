"""Turn Bambu Studio presets into the full configs its CLI needs.

Bambu Studio stores presets as small JSON files that `inherits` from a parent
(user preset -> system preset -> common base). The CLI only accepts complete
configs, so this walks the chain and writes the merged result to printer/profiles/.
"""

from __future__ import annotations

import json
import os
import platform
from pathlib import Path

from . import config

KINDS = ("machine", "process", "filament")


def default_profile_dirs() -> list[Path]:
    home = Path.home()
    system = platform.system()
    if system == "Darwin":
        app = Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
        data = home / "Library/Application Support/BambuStudio"
    elif system == "Windows":
        app = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Bambu Studio/resources/profiles/BBL"
        data = Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "BambuStudio"
    else:
        app = Path("/usr/share/bambu-studio/resources/profiles/BBL")
        data = home / ".config/BambuStudio"
    # Order matters: later directories win when two files share a preset name.
    return [app, data / "system/BBL", data / "user"]


def index_presets(dirs: list[Path]) -> dict[str, dict]:
    presets: dict[str, dict] = {}
    for root in dirs:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if isinstance(data, dict) and "name" in data:
                presets[data["name"]] = {"path": path, "data": data}
    return presets


def flatten(name: str, presets: dict[str, dict]) -> dict:
    chain, seen = [], set()
    current = name
    while current:
        if current in seen:
            raise SystemExit(f"Preset inheritance loop at '{current}'")
        if current not in presets:
            raise SystemExit(f"Preset '{current}' not found (needed by '{name}'). "
                             "Check the name in printer/slicer.yaml or add its folder to extra_profile_dirs.")
        seen.add(current)
        data = presets[current]["data"]
        chain.append(data)
        current = data.get("inherits", "")
    merged: dict = {}
    for data in reversed(chain):
        # System machine presets keep their G-code in `include`d template presets
        # (e.g. "Bambu Lab H2S 0.4 nozzle template machine_start_gcode"). Merge each
        # template before the preset's own keys. Skipping them left the generic
        # fdm_machine_common start G-code in the slice: no H2S homing, wipe or AMS
        # load, and the printer ground loudly on its first run (2026-12-15).
        for inc in data.get("include", []):
            if inc not in presets:
                raise SystemExit(f"Preset '{inc}' not found (included by '{data.get('name')}').")
            merged.update({k: v for k, v in presets[inc]["data"].items()
                           if k not in ("name", "instantiation", "from", "type", "inherits")})
        merged.update(data)
    merged.pop("inherits", None)
    merged.pop("include", None)
    # The CLI checks a process or filament against the machine's system parent,
    # so a user preset keeps `inherits` pointing at its nearest system ancestor.
    # Without it Bambu Studio rejects the set: "process not compatible with printer".
    if chain[0].get("from") != "system":
        system_parent = next((d["name"] for d in chain[1:] if d.get("from") == "system"), "")
        if system_parent:
            merged["inherits"] = system_parent
    merged["name"] = name
    return merged


def search_dirs() -> list[Path]:
    # Relative entries are relative to the repo root, so repo presets work from any cwd.
    extra = [config.ROOT / Path(p).expanduser() for p in config.slicer_config().get("extra_profile_dirs") or []]
    env = os.environ.get("BAMBU_PROFILE_DIRS")
    if env:
        extra += [Path(p) for p in env.split(os.pathsep)]
    return default_profile_dirs() + extra


def write_profiles(dirs: list[Path] | None = None) -> list[Path]:
    """Flatten the default presets and every variant into printer/profiles/."""
    cfg = config.slicer_config()
    presets = index_presets(dirs or search_dirs())
    if not presets:
        raise SystemExit("No Bambu Studio presets found. Is Bambu Studio installed? "
                         "Set BAMBU_PROFILE_DIRS or extra_profile_dirs in printer/slicer.yaml.")
    config.PROFILES.mkdir(parents=True, exist_ok=True)
    written = []
    sets = {"default": {}} | (cfg.get("variants") or {})
    for variant, spec in sets.items():
        for kind in KINDS:
            if variant != "default" and kind not in spec and not (kind == "process" and spec.get("overrides")):
                continue
            data = flatten(spec.get(kind, cfg["presets"][kind]), presets)
            if kind == "process":
                data.update(spec.get("overrides") or {})
            path = config.PROFILES / f"{kind}{'' if variant == 'default' else '-' + variant}.json"
            path.write_text(json.dumps(data, indent=2, sort_keys=True))
            written.append(path)
    return written


def profile_paths(variant: str | None) -> dict[str, Path]:
    paths = {}
    for kind in KINDS:
        chosen = config.PROFILES / f"{kind}-{variant}.json" if variant else None
        paths[kind] = chosen if chosen and chosen.exists() else config.PROFILES / f"{kind}.json"
        if not paths[kind].exists():
            raise SystemExit(f"Missing {paths[kind].relative_to(config.ROOT)}. Run `printloop profiles` on the "
                             "machine with Bambu Studio installed.")
    return paths
