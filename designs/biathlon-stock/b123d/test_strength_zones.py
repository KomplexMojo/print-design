"""Strength zones (#125): one list, and the modifier shapes it puts in the print files."""

import io
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import pytest
import trimesh

import auto_export
import print_export as PE
import stock_params_eval as SP
import strength_zones as Z
import sweep

HERE = Path(__file__).parent
B1 = HERE / "out" / "b1"
ZONED = ("main_body", "forestock", "rear_stock")
NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}


def fit(tmp_path, hand, **m):
    f = tmp_path / "fit.json"
    f.write_text(json.dumps(sweep.record(hand, **m)))
    return SP.from_fit(f)


@pytest.fixture(scope="module")
def parts():
    return {n: trimesh.load(B1 / f"{n}.stl", force="mesh") for n in ZONED}


@pytest.fixture(scope="module")
def written(tmp_path_factory, parts):
    """The three zoned parts, turned, placed and written as print_export does it."""
    out = tmp_path_factory.mktemp("print")
    res = {}
    for n in ZONED:
        T, _ = PE.orientation(n, parts[n])
        m = parts[n].copy()
        m.apply_transform(T)
        m, _, P = PE.fit_on_plate(m, with_matrix=True)
        zones = PE.placed_zones(Z.zones(n, Z.values(B1)), m, P @ T)
        PE.write_3mf(m, out / f"{n}.3mf", n, zones)
        res[n] = (out / f"{n}.3mf", m, zones, P @ T)
    return res


def read(path):
    """{object id: mesh}, the built object's components, and its parts from model_settings.config."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
    meshes, types = {}, {}
    for o in root.findall(".//m:object", NS):
        types[o.get("id")] = o.get("type")
        if o.find("m:mesh", NS) is not None:
            v = [[float(a.get(k)) for k in "xyz"] for a in o.findall(".//m:vertex", NS)]
            f = [[int(a.get(k)) for k in ("v1", "v2", "v3")] for a in o.findall(".//m:triangle", NS)]
            meshes[o.get("id")] = trimesh.Trimesh(v, f, process=False)
    items = [i.get("objectid") for i in root.findall(".//m:build/m:item", NS)]
    assert len(items) == 1
    parent = next(o for o in root.findall(".//m:object", NS) if o.get("id") == items[0])
    comps = [c.get("objectid") for c in parent.findall(".//m:component", NS)]
    (obj,) = cfg.findall("object")
    assert obj.get("id") == items[0]
    conf = {p.get("id"): (p.get("subtype"), {d.get("key"): d.get("value") for d in p.findall("metadata")})
            for p in obj.findall("part")}
    return meshes, types, comps, conf


# ------------------------------------------------------------------------------------------------ the list
def test_the_list_holds_the_guides_zones():
    v = Z.values(B1)
    got = {n: [(z.name, z.infill) for z in Z.zones(n, v)] for n in ZONED}
    assert [i for _, i in got["main_body"]] == [0.6] + [1.0] * 5
    assert [i for _, i in got["forestock"]] == [1.0, 1.0]
    assert [i for _, i in got["rear_stock"]] == [1.0]
    assert Z.zones("hand_stop", v) == [] and Z.zones("bolt_caps", v) == []


def test_no_setting_bambu_studio_rejects():
    assert Z.problems(Z.load()) == []
    doc = {"rear_stock": [{"name": "x", "why": "y", "prints": ["final", "proto"], "infill": 100, "pattern": "gyroid",
                           "box": {"x": [0, 1], "y": [0, 1], "z": [0, 1]}}]}
    assert any("gyroid" in p for p in Z.problems(doc))
    doc["rear_stock"][0].update(pattern="zig-zag", prints=["final"])
    assert any("one print file" in p for p in Z.problems(doc))
    doc["rear_stock"][0].update(prints=["final", "proto"], infill=0.6)      # a share instead of a percentage
    assert any("infill" in p for p in Z.problems(doc))


FITS = [("left", {}), ("right", {}), ("left", {"AG": 346}), ("right", {"AH": 430}), ("left", {"AA": 340}), ("right", {"AA": 358, "P": 25})]


@pytest.mark.parametrize("hand, m", FITS)
def test_zones_follow_the_fit_and_the_hand(tmp_path, hand, m):
    p = fit(tmp_path, hand, **m)
    z = {x.name: x.mesh.bounds for n in ZONED for x in Z.zones(n, p)}
    harness = z["harness boss"]
    assert harness[0][0] < p.harness_front_position < harness[1][0]
    assert np.sign(harness.mean(0)[2]) == p.face_side == -p.mag_side
    key = z["hand stop key pocket and sling bolt"]
    assert key.mean(0)[0] == pytest.approx(p.sling_hole_x)
    butt = z["hook, comb arm and struts"]
    assert butt[1][0] == p.fork_core_x == -240 and butt[0][0] < -p.lop_heel - p.hook_reach
    for name, x, y in (("front side screw, right", p.oc_hf_x, p.oc_fb_y), ("rear side screw, left", p.oc_hr_x, p.oc_rb_y)):
        assert z[name].mean(0)[:2] == pytest.approx([x, y], abs=1e-6)


def test_a_zone_that_misses_its_part_fails(written):
    v = dict(Z.values(B1), harness_front_position=900.0)
    zs = Z.zones("forestock", v)
    with pytest.raises(RuntimeError, match="harness boss"):
        PE.placed_zones(zs, written["forestock"][1], written["forestock"][3])


def test_later_zone_wins_and_contains():
    zs = Z.zones("main_body", Z.values(B1))
    pts = np.array([[-104.0, -36.0, 15.0], [-60.0, -30.0, 20.0], [0.0, -30.0, 20.0]])
    assert Z.infill_at(zs, pts, 0.5).tolist() == [1.0, 0.6, 0.5]


# ------------------------------------------------------------------------------------------------ the print files
def test_part_mesh_is_unchanged_and_the_only_solid(written, tmp_path):
    for n, (path, m, zones, _) in written.items():
        meshes, types, comps, conf = read(path)
        PE.write_3mf(m, tmp_path / "plain.3mf", n)
        plain = zipfile.ZipFile(tmp_path / "plain.3mf").read("3D/3dmodel.model").decode()
        mesh = re.search(r"<mesh>.*?</mesh>", plain, re.S).group(0)
        assert mesh in zipfile.ZipFile(path).read("3D/3dmodel.model").decode()
        assert comps[0] == "1" and len(comps) == 1 + len(zones) == len(conf)
        assert [i for i, (sub, _) in conf.items() if sub == "normal_part"] == ["1"]
        assert len(meshes["1"].faces) == len(m.faces) and types["1"] == "model"
        for i in comps[1:]:                                   # a zone never adds plastic of its own, so holes stay open
            assert conf[i][0] == "modifier_part" and types[i] == "other"
            assert set(conf[i][1]) == {"name", "sparse_infill_density", "sparse_infill_pattern"}


def test_zones_sit_on_the_plate_in_the_part(written, parts):
    for n, (path, m, zones, M) in written.items():
        meshes, _, comps, conf = read(path)
        design = {z.name: z for z in Z.zones(n, Z.values(B1))}
        for i in comps[1:]:
            z = meshes[i]
            z.merge_vertices()
            lo, hi = z.bounds
            assert z.is_volume and lo[2] >= 0 and (lo[:2] >= 0).all() and hi[0] <= PE.PLATE[0] and hi[1] <= PE.PLATE[1]
            assert trimesh.boolean.intersection([m, z], engine="manifold").volume > 100
            back = z.copy()                                   # turned back, it is the zone of the design frame
            back.apply_transform(np.linalg.inv(M))
            assert design[conf[i][1]["name"]].contains(back.vertices, tol=1e-3).all()


def test_a_part_without_zones_keeps_its_file(tmp_path):
    m = trimesh.creation.box((10, 10, 10))
    PE.write_3mf(m, tmp_path / "a.3mf", "bolt_caps", [])
    with zipfile.ZipFile(tmp_path / "a.3mf") as z:
        assert z.namelist() == ["[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"]
        assert '<build><item objectid="1"/></build>' in z.read("3D/3dmodel.model").decode()


def test_does_not_claim_to_be_bambu_studio(written):
    text = zipfile.ZipFile(written["rear_stock"][0]).read("3D/3dmodel.model").decode()
    assert "BambuStudio" not in text and "Application" not in text


def test_exports_read_the_part_without_the_zones(written):
    for n, (path, m, _, _) in written.items():
        vs, ts = auto_export._mesh_3mf(path.read_bytes())
        assert (len(vs), len(ts)) == (len(m.vertices), len(m.faces))
        stl = trimesh.load(io.BytesIO(auto_export._stl_bytes(vs, ts, n)), file_type="stl")
        assert stl.volume == pytest.approx(m.volume, rel=1e-4)


def test_committed_print_files_match_the_list():
    for n in PE.MATERIAL:
        path = B1 / "print" / f"{n}.3mf"
        want = [(z.name, f"{z.infill * 100:g}%", z.pattern) for z in Z.zones(n, Z.values(B1))]
        if not want:
            assert "Metadata/model_settings.config" not in zipfile.ZipFile(path).namelist(), n
            continue
        conf = read(path)[3]
        assert [(c["name"], c["sparse_infill_density"], c["sparse_infill_pattern"])
                for s, c in conf.values() if s == "modifier_part"] == want, n


# ------------------------------------------------------------------------------------------------ the other users
def test_guide_table_is_the_list():
    text = (HERE / "PRINT_GUIDE.md").read_text()
    section = text.split("### Strength modifiers")[1].split("\n## ")[0]
    rows = [r for r in section.splitlines() if r.startswith("| ") and "---" not in r]
    assert rows[1:] == Z.guide_rows(Z.load(), Z.values(B1))


def test_command_line_lists_and_checks():
    r = subprocess.run([sys.executable, "strength_zones.py", "out/b1"], cwd=HERE, capture_output=True, text=True)
    assert r.returncode == 0 and "harness boss" in r.stdout, r.stderr
