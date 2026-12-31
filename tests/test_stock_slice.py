"""Slicing the biathlon stock (#104): the b1 print files with one preset per part that matches PRINT_GUIDE.md."""

import json
import runpy

import pytest
import yaml

from printloop import config, profiles, slicer

STOCK = config.DESIGNS / "biathlon-stock"
PRINTS = STOCK / "b123d" / "out" / "b1" / "print"
PRESETS = config.PRINTER / "presets" / "biathlon-stock"
MANIFEST = yaml.safe_load((STOCK / "slice.yaml").read_text())

# PRINT_GUIDE.md "Material and part": walls, infill %, top, bottom, brim mm
FINAL = {
    "main_body": (8, 50, 7, 6, 0), "forestock": (6, 40, 7, 6, 8), "rear_stock": (6, 40, 7, 6, 12),
    "hand_stop": (6, 100, 7, 6, 5), "grip_guard": (8, 60, 7, 6, 8), "standing_block": (6, 40, 6, 6, 5),
    "bolt_caps": (4, 40, 5, 5, 0), "bungee_clamp": (4, 40, 5, 5, 0),
}
# "Any part, prototype: 4 walls, 20 % grid, 4 / 4, brim as above"
PROTO = {part: (4, 20, 4, 4, row[4]) for part, row in FINAL.items()}
# test prints and fit cradles: "0.2 mm layers, 3 walls, 15 % infill"; cradles brim 5
TESTS = {"test_harness": 0, "test_bungee": 0, "fit_cradle": 5, "fit_cradle_short": 5}


def preset(kind, name):
    return json.loads((PRESETS / kind / f"{name}.json").read_text())


def brim(p):
    return 0 if p["brim_type"] == "no_brim" else float(p["brim_width"])


def test_every_b1_print_file_has_a_preset():
    built = {r["part"] for r in json.loads((PRINTS / "print.json").read_text())}
    assert built == set(MANIFEST["parts"])
    for part, sets in MANIFEST["parts"].items():
        assert (PRINTS / f"{part}.3mf").exists()
        for name in ("proto", "final"):
            if name in sets:
                assert (PRESETS / "process" / f"{sets[name]['process']}.json").exists(), (part, name)
                assert sets[name]["material"] in MANIFEST["sets"][name]["filaments"]


@pytest.mark.parametrize("set_name, table", [("final", FINAL), ("proto", PROTO)])
def test_presets_match_the_print_guide(set_name, table):
    for part, (walls, infill, top, bottom, brim_mm) in table.items():
        p = preset("process", MANIFEST["parts"][part][set_name]["process"])
        got = (int(p["wall_loops"]), int(p["sparse_infill_density"].rstrip("%")), int(p["top_shell_layers"]),
               int(p["bottom_shell_layers"]), brim(p))
        assert got == (walls, infill, top, bottom, brim_mm), part
        assert p["layer_height"] == "0.24", part


def test_test_print_presets():
    for part, brim_mm in TESTS.items():
        p = preset("process", MANIFEST["parts"][part]["proto"]["process"])
        assert (p["layer_height"], p["wall_loops"], p["sparse_infill_density"], brim(p)) == ("0.2", "3", "15%", brim_mm), part


def test_guide_rules_for_every_part():
    for part, sets in MANIFEST["parts"].items():
        for name in ("proto", "final"):
            if name not in sets:
                continue
            p = preset("process", sets[name]["process"])
            assert p["wall_generator"] == "arachne" and p["detect_thin_wall"] == "1", part
            assert p["support_type"] == "tree(manual)" and p["max_bridge_length"] == "25", part
            if part in ("forestock", "rear_stock"):
                assert p["elefant_foot_compensation"] == "0.15", part
            assert p["enable_prime_tower"] == ("1" if part in ("main_body", "grip_guard") else "0"), part


def test_committed_presets_are_what_the_generator_writes(tmp_path):
    before = {p: p.read_text() for p in PRESETS.rglob("*.json")}
    module = runpy.run_path(str(PRESETS / "make_presets.py"))
    module["main"].__globals__["HERE"] = tmp_path
    module["main"]()
    after = {PRESETS / p.relative_to(tmp_path): p.read_text() for p in tmp_path.rglob("*.json")}
    assert after == before


@pytest.fixture
def studio(monkeypatch, tmp_path):
    """A stand-in Bambu Studio: records the command and writes the output file. System parents are stubs."""
    system = tmp_path / "system"
    system.mkdir()
    for folder in PRESETS.iterdir():
        for f in folder.glob("*.json") if folder.is_dir() else []:
            parent = json.loads(f.read_text())["inherits"]
            (system / f"{abs(hash(parent))}.json").write_text(json.dumps({"name": parent, "from": "system"}))
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        out = cmd[cmd.index("--outputdir") + 1]
        from pathlib import Path
        (Path(out) / cmd[cmd.index("--export-3mf") + 1]).write_bytes(b"stub")
        return type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    from printloop import startcheck
    monkeypatch.setattr(slicer.subprocess, "run", run)
    monkeypatch.setattr(slicer, "find_bambu_studio", lambda: "BambuStudio")
    monkeypatch.setattr(slicer, "read_slice_info", lambda path: {"plates": []})
    monkeypatch.setattr(startcheck, "check", lambda path: [])
    monkeypatch.setattr(profiles, "search_dirs", lambda: [system, PRESETS])
    monkeypatch.setattr(config, "out_dir", lambda name: tmp_path)
    return calls


def test_slices_the_b1_print_file_in_place(studio):
    result = slicer.slice_design("biathlon-stock", part="main_body")
    cmd = studio[0]
    assert cmd[-1] == str(PRINTS / "main_body.3mf")
    assert cmd[cmd.index("--arrange") + 1] == "0" and cmd[cmd.index("--orient") + 1] == "0"
    assert result["file"] == "biathlon-stock-b1-main_body-proto-pla.gcode.3mf"
    assert result["profiles"]["process"] == MANIFEST["parts"]["main_body"]["proto"]["process"]
    assert any("support" in note.lower() for note in result["by_hand"])


def test_material_and_set_choice(studio):
    result = slicer.slice_design("biathlon-stock", part="bolt_caps", set_name="final")
    assert result["profiles"]["filament"] == "Stock ASA final @H2S 0.6"
    with pytest.raises(SystemExit, match="material"):
        slicer.slice_design("biathlon-stock", part="main_body", material="paht-cf")   # not on the 0.4 nozzle
    with pytest.raises(SystemExit, match="test_harness"):
        slicer.slice_design("biathlon-stock", part="test_harness", set_name="final")


@pytest.mark.parametrize("kwargs", [{}, {"variant": "stock-proto"}, {"part": "heart"}])
def test_the_r1_route_is_blocked(studio, kwargs):
    with pytest.raises(SystemExit):
        slicer.slice_design("biathlon-stock", **kwargs)
    assert not studio
