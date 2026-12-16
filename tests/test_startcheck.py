"""Startup G-code gate (Darren 2026-12-15): a slice whose machine G-code isn't Bambu's exact one must fail."""

import json
import zipfile

from printloop import startcheck

START = ";===== machine: H2S =====\nM993 A0 B0 C0\nM400\nM17\nG28\n"
CHANGE = "M620 S[next_extruder]\nT[next_extruder]\nM621 S[next_extruder]\n"


def _presets(tmp_path):
    d = tmp_path / "BBL"
    d.mkdir()
    for data in (
        {"name": "fdm_common", "from": "system", "machine_start_gcode": "G28\nG29 ;Home\n"},
        {"name": "H2S start", "from": "system", "instantiation": "false", "machine_start_gcode": START},
        {"name": "H2S change", "from": "system", "instantiation": "false", "change_filament_gcode": CHANGE},
        {"name": "Bambu Lab H2S 0.4 nozzle", "from": "system", "inherits": "fdm_common",
         "include": ["H2S start", "H2S change"]},
    ):
        (d / f"{data['name']}.json").write_text(json.dumps(data))
    return [d]


def _sliced(tmp_path, start, change, plate_start, ams=True):
    path = tmp_path / "part.gcode.3mf"
    settings = {"printer_model": "Bambu Lab H2S", "nozzle_diameter": ["0.4"],
                "machine_start_gcode": start, "change_filament_gcode": change}
    gcode = "; HEADER\n; EXECUTABLE_BLOCK_START\n" + plate_start + "; MACHINE_START_GCODE_END\n"
    gcode += ("M620 S0\nT0\n" if ams else "") + "G1 X10\n"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(settings))
        z.writestr("Metadata/plate_1.gcode", gcode)
    return path


def test_exact_system_start_passes(tmp_path):
    dirs = _presets(tmp_path)
    assert startcheck.check(_sliced(tmp_path, START, CHANGE, START), dirs) == []


def test_generic_start_fails(tmp_path):
    dirs = _presets(tmp_path)
    fails = startcheck.check(_sliced(tmp_path, "G28\nG29 ;Home\n", CHANGE, "G28\nG29 ;Home\n"), dirs)
    assert any("machine_start_gcode differs" in f for f in fails)
    assert any("system header" in f for f in fails)


def test_one_changed_character_fails(tmp_path):
    dirs = _presets(tmp_path)
    edited = START.replace("M400", "M401")
    assert startcheck.check(_sliced(tmp_path, edited, CHANGE, edited), dirs)


def test_missing_ams_load_fails(tmp_path):
    dirs = _presets(tmp_path)
    fails = startcheck.check(_sliced(tmp_path, START, CHANGE, START, ams=False), dirs)
    assert any("M620" in f for f in fails)


def test_wrong_printer_fails(tmp_path):
    dirs = _presets(tmp_path)
    path = _sliced(tmp_path, START, CHANGE, START)
    with zipfile.ZipFile(path) as z:
        settings = json.loads(z.read("Metadata/project_settings.config"))
        gcode = z.read("Metadata/plate_1.gcode")
    settings["printer_model"] = "Bambu Lab X1 Carbon"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(settings))
        z.writestr("Metadata/plate_1.gcode", gcode)
    assert any("printer_model" in f for f in startcheck.check(path, dirs))
