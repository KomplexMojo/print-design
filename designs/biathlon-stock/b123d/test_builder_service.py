"""Builder service (phase 3) without a real build: a stub build_athlete.py writes the status a real one would."""
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import builder_service as BS

STUB = '''import json, sys, time
from pathlib import Path
a = sys.argv
fit, root, status = Path(a[1]), Path(a[a.index("--out-root") + 1]), Path(a[a.index("--status") + 1])
doc = json.loads(fit.read_text())
out = root / "R66-TEST01"
out.mkdir(parents=True, exist_ok=True)
ok = doc["measurements"]["AA"]["value"] < 400
(out / "print").mkdir(exist_ok=True)
for p in ("forestock", "main_body"):
    (out / "print" / (p + ".3mf")).write_text("x")
(out / "BUILD.md").write_text("# build")
st = {"state": "done", "ok": ok, "serial": "R66-TEST01", "athlete": "Test", "folder": str(out), "progress": 100,
      "steps": [], "problems": [] if ok else ["Design check 'lop-reach' fails: LOP 410 is outside what the rear stock can reach."]}
status.write_text(json.dumps(st))
'''


@pytest.fixture()
def svc(tmp_path, monkeypatch):
    src = tmp_path / "src"
    (src / BS.REL).mkdir(parents=True)
    (src / BS.REL / "build_athlete.py").write_text(STUB)
    import subprocess
    subprocess.run(["git", "init", "-q", str(src)], check=True)
    subprocess.run(["git", "-C", str(src), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty",
                    "-m", "x"], check=True)
    monkeypatch.setattr(BS, "SUPPORT", tmp_path / "support")
    b = BS.Builder(src, tmp_path / "builds", update=False)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), BS.handler(b))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", b
    srv.shutdown()


def req(url, data=None, origin=BS.ORIGINS[0], method=None):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, method=method,
                               headers={"Content-Type": "application/json", **({"Origin": origin} if origin else {})})
    with urllib.request.urlopen(r, timeout=5) as resp:
        return resp.status, dict(resp.headers), json.loads(resp.read() or b"{}")


def fit(aa=350):
    return {"schema": {"id": "biathlon-stock-fit", "version": "1.4.0"}, "measurements": {"AA": {"value": aa}},
            "photos": [{"slot": "x", "data_url": "data:image/jpeg;base64,AAAA"}]}


def wait(base, job):
    for _ in range(100):
        st = req(f"{base}/jobs/{job}")[2]
        if st["state"] in ("done", "failed"):
            return st
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def test_build_round_trip(svc):
    base, b = svc
    code, head, body = req(f"{base}/build", fit())
    assert code == 202 and head["Access-Control-Allow-Origin"] == BS.ORIGINS[0]
    st = wait(base, body["job"])
    assert st["ok"] and st["serial"] == "R66-TEST01" and st["viewer"] == BS.VIEWER
    saved = json.loads((b.jobs_dir / body["job"] / "fit.json").read_text())
    assert "data_url" not in saved["photos"][0]                 # photos are not kept by the builder


def test_failure_is_plain_words_and_blocks_export(svc, monkeypatch, tmp_path):
    base, b = svc
    st = wait(base, req(f"{base}/build", fit(410))[2]["job"])
    assert not st["ok"] and "LOP 410" in st["problems"][0]
    monkeypatch.setattr(BS, "DRIVE", tmp_path)                  # "mounted"
    with pytest.raises(urllib.error.HTTPError) as e:
        req(f"{base}/jobs/{st['job']}/export", method="POST")
    assert e.value.code == 409


def test_other_origins_and_bad_records_refused(svc):
    base, _ = svc
    with pytest.raises(urllib.error.HTTPError) as e:
        req(f"{base}/build", fit(), origin="https://evil.example")
    assert e.value.code == 403
    with pytest.raises(urllib.error.HTTPError) as e:
        req(f"{base}/build", {"schema": {"id": "other"}})
    assert e.value.code == 400
    assert req(f"{base}/health", origin=None)[2]["ok"]           # curl / --status (no Origin) may read health


def test_export_to_drive(svc, monkeypatch, tmp_path):
    base, b = svc
    st = wait(base, req(f"{base}/build", fit())[2]["job"])
    monkeypatch.setattr(BS, "DRIVE", tmp_path / "drive")
    monkeypatch.setattr(BS, "DEST", tmp_path / "drive" / "3D Print Exports" / "athletes")
    with pytest.raises(urllib.error.HTTPError) as e:              # not mounted
        req(f"{base}/jobs/{st['job']}/export", method="POST")
    assert e.value.code == 409
    (tmp_path / "drive").mkdir()
    r = req(f"{base}/jobs/{st['job']}/export", method="POST")[2]
    assert r["exported"].endswith("R66-TEST01_test") and {"front.3mf", "mid.3mf", "BUILD.md"} <= set(r["files"])


# ---- supported range, full render and FEA after the build, images (fit app v1.6 build panel)
RENDER_STUB = '''import sys
from pathlib import Path
r = Path(sys.argv[1]) / "render"
r.mkdir(exist_ok=True)
for v in ("left", "right", "top", "bottom", "front", "back", "iso_left", "iso_right"):
    (r / f"stock_{v}.png").write_bytes(b"\\\\x89PNG fake " + v.encode())
'''
FEA_STUB = '''import json, sys
from pathlib import Path
f = Path(sys.argv[1]) / "fea"
f.mkdir(exist_ok=True)
low = "LOW" in (Path(sys.argv[1]) / "BUILD.md").read_text()
cases = {"harness_hang": {"part": "main_body", "why": "hang", "safety_factor": 1.4 if low else 3.2, "pass": not low},
         "recoil": {"part": "rear_stock", "why": "recoil", "safety_factor": 5.1, "pass": True}}
(f / "results.json").write_text(json.dumps({"material": "PAHT-CF", "cases": cases}))
sys.exit(1 if low else 0)
'''


@pytest.fixture()
def full(tmp_path, monkeypatch):
    """A source whose stub build writes a stock_assembly.step, so the service renders and runs FEA after it."""
    tmp_path = tmp_path / "full"
    src = tmp_path / "src"
    b = src / BS.REL
    b.mkdir(parents=True)
    (b / "build_athlete.py").write_text(STUB.replace('(out / "BUILD.md").write_text("# build")',
        '(out / "BUILD.md").write_text("# build LOW" if doc.get("low") else "# build")\n'
        '(out / "stock_assembly.step").write_text("x")\n(out / "logs").mkdir(exist_ok=True)'))
    (b / "render.py").write_text(RENDER_STUB)
    (b / "fea_check.py").write_text(FEA_STUB)
    import subprocess
    subprocess.run(["git", "init", "-q", str(src)], check=True)
    subprocess.run(["git", "-C", str(src), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty",
                    "-m", "x"], check=True)
    monkeypatch.setattr(BS, "SUPPORT", tmp_path / "support")
    monkeypatch.setattr(BS.Builder, "view", lambda self, job: None)
    bl = BS.Builder(src, tmp_path / "builds", update=False)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), BS.handler(bl))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", bl
    srv.shutdown()


def test_renders_and_fea_follow_the_build(full):
    base, _ = full
    st = wait(base, req(f"{base}/build", fit())[2]["job"])
    assert st["ok"] and st["progress"] == 100 and "post" not in st
    assert [r["view"] for r in st["renders"]] == list(BS.RENDER_ORDER)
    assert st["fea"]["ran"] and st["fea"]["pass"] and st["fea"]["advisory"]
    assert {c["case"]: c["safety_factor"] for c in st["fea"]["cases"]} == {"harness_hang": 3.2, "recoil": 5.1}
    with urllib.request.urlopen(f"{base}/jobs/{st['job']}/image/stock_left.png", timeout=5) as r:
        assert r.headers["Content-Type"] == "image/png" and r.read().endswith(b"left")
    for bad in ("..%2Fstatus.json", "nothere.png", "fit.json"):
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(f"{base}/jobs/{st['job']}/image/{bad}", timeout=5)
        assert e.value.code == 404


def test_fea_fail_is_advisory_and_does_not_block_export(full, monkeypatch, tmp_path):
    base, _ = full
    st = wait(base, req(f"{base}/build", {**fit(), "low": True})[2]["job"])
    assert st["ok"] and st["fea"]["ran"] and not st["fea"]["pass"]
    monkeypatch.setattr(BS, "DRIVE", tmp_path / "drive")
    monkeypatch.setattr(BS, "DEST", tmp_path / "drive" / "athletes")
    (tmp_path / "drive").mkdir()
    files = req(f"{base}/jobs/{st['job']}/export", method="POST")[2]["files"]
    assert "render_stock_left.png" in files


RANGE_STUB = """NAMES = {"AA": "length of pull", "P": "cheek-to-eye height"}
def envelope():
    return {"AA": (290, 395), "P": None}
"""


def test_range_endpoint(full, svc):
    (full[1].source / BS.REL / "fit_range.py").write_text(RANGE_STUB)
    rng = req(f"{full[0]}/range")[2]
    assert rng["available"] and rng["measurements"] == {
        "AA": {"name": "length of pull", "min": 290, "max": 395, "unit": "mm"}, "P": None}
    assert req(f"{full[0]}/range")[2] == rng                       # cached for this design commit
    assert req(f"{svc[0]}/range")[2] == {"available": False}       # a design source without fit_range.py


def test_refusal_is_flagged(full):
    base, bl = full
    (bl.source / BS.REL / "build_athlete.py").write_text(
        "import json, sys\nfrom pathlib import Path\na = sys.argv\n"
        "Path(a[a.index('--status') + 1]).write_text(json.dumps({'state': 'failed', 'ok': False, "
        "'problems': ['AA length of pull 460 mm is outside what this stock takes']}))\nsys.exit(3)\n")
    st = wait(base, req(f"{base}/build", fit(460))[2]["job"])
    assert st["refused"] and st["state"] == "failed" and "460" in st["problems"][0] and "renders" not in st


PARTS_RESULTS = {"material": "PAHT-CF", "sf_min": 2.0,
    "cases": {"butt_hook_proof": {"part": "rear_stock", "why": "hook", "safety_factor": 3.1, "pass": True, "worst_at": [-396.5, -160.3, -5.7]},
              "harness_hang": {"part": "forestock", "why": "hang", "safety_factor": 38.4, "pass": True, "worst_at": [404.9, -25.1, 32.1]}},
    "parts": {"rear_stock": {"volume_cm3": 460, "candidate_cm3": 140, "sf": 3.1, "groups": [],
                             "moves": [{"thicken": {"what": "lower butt hook section", "params": ["hook_thickness"], "locked": False},
                                        "at": [-390, -150, 0], "trim": {"what": "rear stock teardrop windows", "params": ["fork_drop_r"], "locked": False},
                                        "trim_at": [-300, -60, 0], "cm3": 6.0, "sf_now": 3.1}]},
              "forestock": {"volume_cm3": 498, "candidate_cm3": 170, "sf": 38.4, "moves": [],
                            "groups": [{"cm3": 90.7, "centre": [288, -33.5, 8.8], "lever": {"what": "forend depth / belly", "params": ["belly_h"], "locked": False}},
                                       {"cm3": 120.0, "centre": [0, 0, 0], "lever": {"what": "action bed", "params": ["act_bed_w"], "locked": True}}]}}}
VIEW_STUB = '''import json, sys
from pathlib import Path
Path(sys.argv[0]).with_name("view_args.json").write_text(json.dumps(sys.argv[1:]))
'''


def test_fea_panel_parts_decisions_and_focus(full):
    base, bl = full
    st = wait(base, req(f"{base}/build", fit())[2]["job"])
    folder, job = Path(st["folder"]), st["job"]
    (folder / "fea" / "results.json").write_text(json.dumps(PARTS_RESULTS))
    (folder / "fea" / "butt_hook_proof.png").write_bytes(b"png")
    parts = req(f"{base}/jobs/{job}")[2]["fea"]["parts"]
    assert [(p["part"], p["verdict"]) for p in parts] == [("rear_stock", "tight"), ("forestock", "overbuilt")]
    assert parts[0]["images"] == ["butt_hook_proof.png"] and parts[0]["worst_at"] == [-396.5, -160.3, -5.7]
    move, trim = parts[0]["suggestions"][0], parts[1]["suggestions"][0]
    assert move["kind"] == "move" and move["from"] == [-300, -60, 0] and move["choice"] is None
    assert trim["kind"] == "trim" and trim["take"] == "forend depth / belly"      # the locked action bed is never offered
    # Accept records the choice and queues it; it never touches the build's geometry
    before = sorted(p.name for p in folder.rglob("*") if p.suffix in (".step", ".3mf"))
    assert req(f"{base}/jobs/{job}/decide", {"id": move["id"], "choice": "accept"})[2]["queued"] == 1
    req(f"{base}/jobs/{job}/decide", {"id": trim["id"], "choice": "ignore"})
    parts = req(f"{base}/jobs/{job}")[2]["fea"]["parts"]
    assert parts[0]["suggestions"][0]["choice"] == "accept" and parts[1]["suggestions"][0]["choice"] == "ignore"
    q = json.loads((bl.out_root / "fea_queue.json").read_text())
    assert [e["id"] for e in q] == [move["id"]] and q[0]["add_params"] == ["hook_thickness"]
    assert sorted(p.name for p in folder.rglob("*") if p.suffix in (".step", ".3mf")) == before
    req(f"{base}/jobs/{job}/decide", {"id": move["id"], "choice": "clear"})
    assert json.loads((bl.out_root / "fea_queue.json").read_text()) == []
    for bad in ({"id": move["id"], "choice": "apply"}, {"id": "nope", "choice": "accept"}):
        with pytest.raises(urllib.error.HTTPError) as e:
            req(f"{base}/jobs/{job}/decide", bad)
        assert e.value.code in (400, 404)
    # Show in viewer: pins the build with its stress bands, camera and markers on the spot
    with pytest.raises(urllib.error.HTTPError) as e:
        req(f"{base}/jobs/{job}/focus", {"part": "rear_stock", "at": [1, 2, 3]})
    assert e.value.code == 409                                    # no stress layers yet
    (folder / "fea" / "view").mkdir()
    (bl.source / BS.REL / "view.py").write_text(VIEW_STUB)
    req(f"{base}/jobs/{job}/focus", {"part": "rear_stock", "at": move["at"], "from": move["from"], "label": "rear stock"})
    args = json.loads((bl.source / BS.REL / "view_args.json").read_text())
    assert args[:3] == ["--pin", str(folder), "--fea"] and args[args.index("--focus") + 1] == "-390.0,-150.0,0.0"
    assert args[args.index("--from") + 1] == "-300.0,-60.0,0.0"


def test_verdicts():
    assert [BS.verdict(s) for s in (1.5, 3.0, 10.5, 34.0)] == ["weak", "tight", "good", "overbuilt"]


def test_status_waits_out_a_slow_write(tmp_path, monkeypatch):
    """Seen once under load: status.json still half written 0.1 s after the first read."""
    monkeypatch.setattr(BS, "SUPPORT", tmp_path / "support")
    b = BS.Builder(tmp_path / "src", tmp_path / "builds", update=False)
    f = b.jobs_dir / "0123456789" / "status.json"
    f.parent.mkdir(parents=True)
    whole = json.dumps({"state": "failed", "ok": False, "problems": ["LOP 410"]})
    f.write_text(whole[:20])
    t = threading.Timer(0.5, f.write_text, [whole])
    t.start()
    try:
        assert b.status("0123456789")["problems"] == ["LOP 410"]
    finally:
        t.join()


def test_status_gives_up_on_a_broken_file(tmp_path, monkeypatch):
    monkeypatch.setattr(BS, "SUPPORT", tmp_path / "support")
    b = BS.Builder(tmp_path / "src", tmp_path / "builds", update=False)
    f = b.jobs_dir / "0123456789" / "status.json"
    f.parent.mkdir(parents=True)
    f.write_text('{"state": ')
    t0 = time.time()
    with pytest.raises(ValueError):
        b.status("0123456789")
    assert time.time() - t0 < 5
