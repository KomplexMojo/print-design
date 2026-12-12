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
