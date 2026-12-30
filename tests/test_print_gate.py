"""`printloop print` must not open a slice that failed, or would fail, the startup G-code gate."""

import os
from types import SimpleNamespace

import pytest

from printloop import cli, config, slicer, startcheck


@pytest.fixture
def bench(monkeypatch, tmp_path):
    out = tmp_path / "thing" / "out"
    out.mkdir(parents=True)
    (tmp_path / "thing" / "part.py").write_text("")
    opened, checked, fails = [], [], {}
    monkeypatch.setattr(config, "DESIGNS", tmp_path)
    monkeypatch.setattr(slicer, "open_in_bambu_studio", opened.append)
    monkeypatch.setattr(startcheck, "check", lambda p: checked.append(p.name) or fails.get(p.name, []))

    def add(name, age):
        path = out / name
        path.write_bytes(b"x")
        os.utime(path, (1_000_000 - age, 1_000_000 - age))
        return path

    return SimpleNamespace(add=add, opened=opened, checked=checked, fails=fails)


def run():
    cli.cmd_print(SimpleNamespace(name="thing"))


def test_opens_the_newest_slice_after_checking_it(bench):
    bench.add("thing-r1.gcode.3mf", 100)
    newest = bench.add("thing-r2.gcode.3mf", 10)
    run()
    assert bench.opened == [newest] and bench.checked == ["thing-r2.gcode.3mf"]


def test_refuses_when_the_newest_slice_is_unsafe_and_does_not_fall_back(bench):
    bench.add("thing-r1.gcode.3mf", 100)
    bench.add("thing-r2.UNSAFE.gcode.3mf", 10)
    with pytest.raises(SystemExit, match="thing-r2.UNSAFE.gcode.3mf"):
        run()
    assert not bench.opened


def test_an_older_unsafe_file_does_not_block_a_newer_good_one(bench):
    bench.add("thing-r1.UNSAFE.gcode.3mf", 100)
    newest = bench.add("thing-r2.gcode.3mf", 10)
    run()
    assert bench.opened == [newest]


def test_refuses_a_file_that_fails_the_check(bench):
    bench.add("thing-r1.gcode.3mf", 100)
    bench.add("thing-r2.gcode.3mf", 10)
    bench.fails["thing-r2.gcode.3mf"] = ["machine_start_gcode differs"]
    with pytest.raises(SystemExit, match="machine_start_gcode differs"):
        run()
    assert not bench.opened


def test_refuses_a_file_that_cannot_be_checked(bench, monkeypatch):
    bench.add("thing-r1.gcode.3mf", 10)
    monkeypatch.setattr(startcheck, "check", lambda p: (_ for _ in ()).throw(ValueError("not a zip")))
    with pytest.raises(SystemExit, match="not a zip"):
        run()
    assert not bench.opened


@pytest.mark.parametrize("files, word", [
    ([("thing-r1.gcode.3mf", 10)], "sliced"),
    ([("thing-r1.UNSAFE.gcode.3mf", 10)], "UNSAFE slice"),
    ([("thing-r1.gcode.3mf", 100), ("thing-r1-petg.UNSAFE.gcode.3mf", 10)], "UNSAFE slice"),
    ([("thing-r1.UNSAFE.gcode.3mf", 100), ("thing-r1.gcode.3mf", 10)], "sliced"),
    ([], "not sliced"),
])
def test_status_never_calls_an_unsafe_slice_ready(bench, monkeypatch, capsys, files, word):
    for name, age in files:
        bench.add(name, age)
    monkeypatch.setattr(config, "load_part_module", lambda name: SimpleNamespace(REVISION=1))
    cli.cmd_status(SimpleNamespace(name="thing"))
    assert f", {word}, " in capsys.readouterr().out
