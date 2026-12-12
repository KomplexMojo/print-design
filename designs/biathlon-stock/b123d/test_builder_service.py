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
    (b / "fit_range.py").write_text((Path(__file__).parent / "fit_range.py").read_text())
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


def test_range_endpoint(full, svc):
    rng = req(f"{full[0]}/range")[2]
    assert rng["available"] and rng["measurements"]["AA"] == {"name": "Length of pull", "min": 290, "max": 380,
                                                               "unit": "mm"}
    assert req(f"{svc[0]}/range")[2] == {"available": False}       # a design source without fit_range.py


def test_fit_range_outside():
    import fit_range
    assert fit_range.outside(fit()) == []
    msg = fit_range.outside(fit(410))
    assert len(msg) == 1 and msg[0].startswith("Length of pull is 410 mm; the stock builder supports 290 to 380 mm")


def test_build_athlete_refuses_outside_range(tmp_path):
    import subprocess
    import sys
    rec = json.loads((Path(__file__).parent / "samples" / "fit-sample.json").read_text())
    rec["measurements"]["AG"]["value"] = 520
    (tmp_path / "fit.json").write_text(json.dumps(rec))
    r = subprocess.run([sys.executable, Path(__file__).parent / "build_athlete.py", tmp_path / "fit.json",
                        "--out-root", tmp_path / "out", "--status", tmp_path / "st.json", "--no-view"],
                       capture_output=True, text=True, cwd=Path(__file__).parent)
    st = json.loads((tmp_path / "st.json").read_text())
    assert r.returncode == 3 and st["refused"] and st["state"] == "failed" and "Trigger to hand-stop is 520" in st["problems"][0]
    assert not (tmp_path / "out").exists()
