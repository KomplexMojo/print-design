"""printloop.profiles: flattened user presets keep their system parent for the CLI."""

from printloop.profiles import flatten


def _presets(*items):
    return {d["name"]: {"path": None, "data": d} for d in items}


def test_user_preset_keeps_nearest_system_parent():
    presets = _presets(
        {"name": "base", "from": "system", "a": "1"},
        {"name": "Bambu Lab H2S 0.4 nozzle", "from": "system", "inherits": "base", "b": "2"},
        {"name": "H2S Stock proto", "from": "User", "inherits": "Bambu Lab H2S 0.4 nozzle", "b": "3"},
    )
    merged = flatten("H2S Stock proto", presets)
    assert merged["inherits"] == "Bambu Lab H2S 0.4 nozzle"
    assert merged["a"] == "1" and merged["b"] == "3"
    assert merged["name"] == "H2S Stock proto"


def test_system_preset_has_no_inherits():
    presets = _presets(
        {"name": "base", "from": "system", "a": "1"},
        {"name": "Bambu Lab H2S 0.4 nozzle", "from": "system", "inherits": "base"},
    )
    assert "inherits" not in flatten("Bambu Lab H2S 0.4 nozzle", presets)
