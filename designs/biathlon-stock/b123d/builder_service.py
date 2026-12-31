"""Stock builder service (phase 3): the fit app's "Build my stock" button, on Darren's Mac.

A small local web service on http://127.0.0.1:3940. The fit app (GitHub Pages, or a local copy) posts the fit
record to it; the service runs build_athlete.py (build, every check, print files, BUILD.md), pins the result on the
viewer (http://127.0.0.1:3939/viewer) and reports progress, and on command renders the stock, opens the folder or
copies the print files to the export drive. Install once, it then starts at login:

    .venv/bin/python designs/biathlon-stock/b123d/builder_service.py --install-service
    .venv/bin/python designs/biathlon-stock/b123d/builder_service.py --status
    .venv/bin/python designs/biathlon-stock/b123d/builder_service.py --uninstall-service
    .venv/bin/python designs/biathlon-stock/b123d/builder_service.py --serve --source .   # foreground, this checkout

The installed service builds from its own clone of print-design at origin/main, updated before every build, so a
stock is always built from the merged design, never from whatever branch the working checkout is on. It has its
own Python env and clone under ~/Library/Application Support/BiathlonStockBuilder (log: service.log). Builds go
to ~/Documents/Biathlon Stock Builds/<serial>/ (BUILD.md, print/, status.json, ...).

It listens on 127.0.0.1 only and answers only the fit app's own origins (ORIGINS), so another web page cannot
start a build. One build runs at a time; more wait in a queue.

API (JSON):
    GET  /health                    {"ok", "source", "busy", "queued"}
    POST /build        fit record   {"job"}; then poll
    GET  /jobs/<id>                 {"state": queued|running|done|failed, "step", "progress" 0-100, "steps",
                                     "serial", "athlete", "ok", "problems" (plain words), "folder", "viewer",
                                     "weight" (weight_estimate.summary: stock and rifle grams per print profile,
                                     IBU 3.5 kg check, balance point; an estimate, never blocks)}
    POST /jobs/<id>/view            pin the build on the viewer again
    POST /jobs/<id>/open            open the build folder in Finder
    GET  /range                     the design's fit envelope (fit_range.envelope(), cached per design commit):
                                    {"available", "measurements": {letter: {"name", "min", "max", "unit"} | null}}
    GET  /jobs/<id>/image/<name>    a PNG of the build: render/<name> (stock_left.png, ...) or fea/<name>
    POST /jobs/<id>/focus  {"part", "at": [x,y,z], "from": [x,y,z]?, "label"?}
                                    pin the build on the viewer with its FEA stress bands, a marker at "at" (and one
                                    at "from") and the camera on that spot (view.py --pin --fea --focus)
    POST /jobs/<id>/decide {"id", "choice": accept|ignore|clear}
                                    record Darren's choice on an FEA suggestion in <folder>/fea/decisions.json; an
                                    accepted one is also queued in <builds>/fea_queue.json for the next design change.
                                    It never changes geometry: the change still goes through the normal design flow.
    POST /jobs/<id>/render          full shaded render (render.py --image --all) into <folder>/render/ again
    POST /jobs/<id>/export          copy print files, renders, BUILD.md, fit record to the export drive:
                                    /Volumes/Darren_Ditto_Ext/3D Print Exports/athletes/<serial>_<name>/
                                    Only on command (the fit app's Export button), only for a build whose checks pass.

After build_athlete.py (build + every gate + print files) the service makes the full render (8 views, "renders" in
the job status) and runs the advisory FEA strength check (fea_check.py, "fea" in the job status: safety factor per
load case, plus "parts": per part its weakest safety factor, verdict, worst spot, heat maps and suggestions, see
fea_summary). A record outside the design's fit range is refused by build_athlete.py before anything is built (exit 3):
state failed, "refused": true, fit_range.problems() in "problems". The FEA result is shown but does not block the export (advisory,
Darren 2026-12-12); the gates do.
"""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = 3940
VIEWER = "http://127.0.0.1:3939/viewer"
SUPPORT = Path.home() / "Library" / "Application Support" / "BiathlonStockBuilder"
OUT_ROOT = Path.home() / "Documents" / "Biathlon Stock Builds"
LABEL = "com.komplexmojo.biathlon-stock-builder"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
REL = Path("designs/biathlon-stock/b123d")
DRIVE = Path("/Volumes/Darren_Ditto_Ext")
DEST = DRIVE / "3D Print Exports" / "athletes"
ORIGINS = ("https://komplexmojo.github.io", "http://localhost:8765", "http://127.0.0.1:8765")
DEPS = ("build123d>=0.10,<0.14", "trimesh", "manifold3d", "matplotlib", "rtree", "shapely", "scipy", "pillow", "pyyaml", "ocp_viewer",
        "gmsh")
BUILD_SHARE = 0.6           # share of the progress bar for build_athlete.py; render and FEA take the rest
POST_STEPS = (("render", 0.6, 0.7), ("fea", 0.7, 1.0))     # (step, progress from, to)
SPARSE = ("/printer/", "/designs/biathlon-stock/", "!/designs/biathlon-stock/b123d/out/")
MAX_BODY = 30 * 1024 * 1024


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-") or "athlete"


class Builder:
    """Job queue and runner. A job's live state is <jobs>/<id>/status.json (written by build_athlete.py)."""

    def __init__(self, source: Path, out_root: Path, update: bool, py: str = sys.executable, ref: str = "main",
                 post: bool = True):
        self.source, self.out_root, self.update, self.py, self.ref, self.post = source, out_root, update, py, ref, post
        self.jobs_dir = SUPPORT / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self.q: queue.Queue = queue.Queue()
        self.busy = None
        self.lock = threading.Lock()
        self.range_lock = threading.Lock()
        threading.Thread(target=self._worker, daemon=True).start()

    # ---- jobs
    def submit(self, doc: dict) -> str:
        if (doc.get("schema") or {}).get("id") != "biathlon-stock-fit":
            raise ValueError("this is not a biathlon fit record")
        doc = {**doc, "photos": [{k: v for k, v in p.items() if k != "data_url"} for p in doc.get("photos") or []]}
        job = uuid.uuid4().hex[:10]
        d = self.jobs_dir / job
        d.mkdir()
        (d / "fit.json").write_text(json.dumps(doc, indent=1))
        self._write(job, {"state": "queued", "progress": 0, "steps": [], "queued_at": time.time()})
        self.q.put(job)
        return job

    def status(self, job: str) -> dict | None:
        f = self.jobs_dir / job / "status.json"
        if not re.fullmatch(r"[0-9a-f]{10}", job) or not f.exists():
            return None
        for left in range(10, -1, -1):      # mid-write: keep trying for about a second (0.1 s was too short under load)
            try:
                st = json.loads(f.read_text())
                break
            except ValueError:
                if not left:
                    raise
                time.sleep(0.1)
        st["job"] = job
        st["viewer"] = VIEWER
        if job == self.busy and st.get("state") in ("done", "failed"):
            st.update(state="running", step=st.get("step") or "render")    # build_athlete.py is done, the job is not
        if st.get("state") == "running" and not st.get("post"):      # build_athlete.py's own 0-100
            st["progress"] = round(st.get("progress", 0) * BUILD_SHARE)
        if st.get("state") == "done" and st.get("folder") and (Path(st["folder"]) / "fea" / "results.json").exists():
            st["fea"] = fea_summary(Path(st["folder"]))       # current decisions; older jobs gain the per-part view
        if st.get("state") == "queued":
            st["queued_behind"] = list(self.q.queue).index(job) + (1 if self.busy else 0) if job in self.q.queue else 0
        return st

    def _write(self, job, st):
        f = self.jobs_dir / job / "status.json"
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, indent=1))
        tmp.replace(f)

    def _worker(self):
        while True:
            job = self.q.get()
            self.busy = job
            try:
                self._run(job)
            except Exception as e:            # never let one job stop the service
                self._write(job, {"state": "failed", "ok": False, "progress": 0, "steps": [],
                                  "problems": [f"The builder hit an error: {e}"]})
                print(f"job {job} failed: {e}", flush=True)
            finally:
                self.busy = None

    def _run(self, job):
        d = self.jobs_dir / job
        st = {"state": "running", "step": "update", "progress": 0, "steps": []}
        self._write(job, st)
        if self.update:
            try:
                st["ref"] = self._update_source()
            except Exception as e:      # offline: build from the last fetched design, and say so
                st["warnings"] = [f"could not update the design from GitHub ({e}); built from the last fetched copy"]
        st["source"] = git(self.source, "rev-parse", "--short", "HEAD").strip()
        b123d = self.source / REL
        log = (d / "builder.log").open("w")
        r = subprocess.run([self.py, b123d / "build_athlete.py", d / "fit.json", "--out-root", self.out_root,
                            "--status", d / "status.json", "--no-view"], cwd=b123d, stdout=log,
                           stderr=subprocess.STDOUT)
        log.close()
        st = json.loads((d / "status.json").read_text())
        if r.returncode == 3:                  # outside the design's fit range (fit_range.problems): nothing built
            st["refused"] = True
        st["source"] = git(self.source, "rev-parse", "--short", "HEAD").strip()
        if st.get("state") not in ("done", "failed"):          # killed or crashed before it wrote a result
            tail = (d / "builder.log").read_text().strip().splitlines()[-1:]
            st.update(state="failed", ok=False, problems=[f"The build stopped: {' '.join(tail)}"])
        built = st.get("folder") and (Path(st["folder"]) / "stock_assembly.step").exists()
        if built and self.post and st.get("state") == "done":
            st.update(state="running", post=True)
            self._post(job, st, Path(st["folder"]))
        self._write(job, st)
        print(f"job {job}: {st.get('serial')} {st['state']} ok={st.get('ok')} (exit {r.returncode})", flush=True)
        if built:
            self.view(job)

    def _update_source(self) -> str:
        """Check out origin/<ref> (a PR branch while it is tested), else origin/main once that branch is gone."""
        for ref in dict.fromkeys((self.ref, "main")):
            try:
                git(self.source, "fetch", "--quiet", "origin", ref)
            except RuntimeError:
                if ref == "main":
                    raise
                continue
            git(self.source, "checkout", "--quiet", "--detach", "FETCH_HEAD")
            return ref
        return "main"

    def _post(self, job, st, f: Path):
        """The full render and the advisory FEA check of a finished build; a reused build keeps its earlier ones."""
        b123d = self.source / REL
        for step, lo, hi in POST_STEPS:
            st.update(step=step, progress=round(100 * lo))
            self._write(job, st)
            t = time.time()
            if step == "render":
                done = len(list((f / "render").glob("stock_*.png"))) >= 8 if (f / "render").exists() else False
                cmd = [self.py, b123d / "render.py", f, "--image", "--all"]
            else:
                done = (f / "fea" / "results.json").exists()
                cmd = [self.py, b123d / "fea_check.py", f]
            rc = 0
            if not done:
                with (f / "logs" / f"{step}.log").open("w") if (f / "logs").exists() else open(os.devnull, "w") as log:
                    with self.lock:
                        rc = subprocess.run(cmd, cwd=b123d, stdout=log, stderr=subprocess.STDOUT).returncode
            if step == "render":
                st["renders"] = renders(f)
                if not st["renders"]:
                    st.setdefault("warnings", []).append("The render did not finish; the build itself is fine.")
            else:
                st["fea"] = fea_summary(f, rc)
            st["steps"] = [s for s in st.get("steps", []) if s.get("step") != step] + [
                {"step": step, "ok": rc in (0, 1) if step == "fea" else rc == 0, "seconds": round(time.time() - t)}]
        st.update(state="done", step=None, progress=100)
        st.pop("post", None)

    # ---- commands on a finished build
    def _folder(self, job) -> Path:
        st = self.status(job)
        if not st or not st.get("folder") or not Path(st["folder"]).exists():
            raise LookupError("no finished build for this job")
        return Path(st["folder"])

    def view(self, job):
        f = self._folder(job)
        subprocess.run([self.py, self.source / REL / "view.py", "--pin", f], capture_output=True, check=True)
        return {"viewer": VIEWER, "pinned": f.name}

    def focus(self, job, body: dict):
        """Pin the build with its FEA stress bands and turn the viewer to a spot (the FEA panel's "Show in viewer")."""
        f = self._folder(job)
        if not (f / "fea" / "view").is_dir():
            raise FileNotFoundError("this build has no FEA stress layers yet")
        pt = lambda v: ",".join(f"{float(x):.1f}" for x in v) if isinstance(v, list) and len(v) == 3 else None
        at = pt(body.get("at"))
        cmd = [self.py, self.source / REL / "view.py", "--pin", f, "--fea"]
        if at:
            cmd += ["--focus", at, "--label", str(body.get("label") or body.get("part") or "")[:80]]
            if pt(body.get("from")):
                cmd += ["--from", pt(body.get("from"))]
        subprocess.run(cmd, capture_output=True, check=True)
        return {"viewer": VIEWER, "pinned": f.name, "focus": at}

    def decide(self, job, body: dict):
        """Record a choice on an FEA suggestion. Accept queues it for the next design change; nothing is rebuilt."""
        f = self._folder(job)
        sid, choice = str(body.get("id") or ""), body.get("choice")
        if choice not in ("accept", "ignore", "clear"):
            raise ValueError("choice must be accept, ignore or clear")
        fea = fea_summary(f)
        sug = next((s for p in fea.get("parts", []) for s in p["suggestions"] if s["id"] == sid), None)
        if not sug:
            raise LookupError("no such suggestion for this build")
        dec = _decisions(f)
        if choice == "clear":
            dec.pop(sid, None)
        else:
            dec[sid] = {"choice": choice, "at": time.strftime("%Y-%m-%d %H:%M"), "suggestion": {k: v for k, v in sug.items() if k != "choice"}}
        (f / "fea" / "decisions.json").write_text(json.dumps(dec, indent=1))
        qf = self.out_root / "fea_queue.json"
        try:
            q = json.loads(qf.read_text())
        except (OSError, ValueError):
            q = []
        q = [e for e in q if not (e.get("build") == f.name and e.get("id") == sid)]
        if choice == "accept":
            q.append({"build": f.name, "id": sid, "queued": dec[sid]["at"], **dec[sid]["suggestion"]})
        qf.write_text(json.dumps(q, indent=1))
        return {"id": sid, "choice": None if choice == "clear" else choice, "queued": len(q)}

    def open(self, job):
        f = self._folder(job)
        subprocess.run(["open", f], check=True)
        return {"opened": str(f)}

    def render(self, job):
        f = self._folder(job)
        with self.lock:
            r = subprocess.run([self.py, self.source / REL / "render.py", f, "--image", "--all"],
                               cwd=self.source / REL, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"render failed: {(r.stdout + r.stderr).strip().splitlines()[-1:]}")
        return {"images": sorted(p.name for p in (f / "render").glob("*.png")), "renders": renders(f)}

    def image(self, job, name) -> Path:
        """A PNG of a finished build, by name (render/ first, then fea/); never a path outside the build."""
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.png", name):
            raise LookupError("no such image")
        f = self._folder(job)
        for sub in ("render", "fea"):
            if (f / sub / name).is_file():
                return f / sub / name
        raise LookupError("no such image")

    def range(self) -> dict:
        """The design's fit envelope (fit_range.envelope(): each measurement's range at the reference athlete, the
        others held), worked out by the design source's own Python, cached per design commit. {"available": False}
        for a source without fit_range.py."""
        b123d = self.source / REL
        if not (b123d / "fit_range.py").exists():
            return {"available": False}
        head = git(self.source, "rev-parse", "--short", "HEAD").strip()
        cache = SUPPORT / f"range-{head}.json"
        if cache.exists():
            return json.loads(cache.read_text())
        code = ("import json, fit_range as F\n"
                "print(json.dumps({L: {'name': F.NAMES[L], 'min': r[0], 'max': r[1], 'unit': 'mm'} if r else None\n"
                "                  for L, r in F.envelope().items()}))")
        with self.range_lock:
            if cache.exists():
                return json.loads(cache.read_text())
            r = subprocess.run([self.py, "-c", code], cwd=b123d, capture_output=True, text=True, timeout=900)
            if r.returncode:
                raise RuntimeError(f"fit range failed: {(r.stdout + r.stderr).strip().splitlines()[-1:]}")
            out = {"available": True, "design": head, "basis": "reference athlete, the other measurements held",
                   "measurements": json.loads(r.stdout.strip().splitlines()[-1])}
            SUPPORT.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(out))
        return out

    def export(self, job):
        f = self._folder(job)
        st = self.status(job)
        if not DRIVE.exists():
            raise FileNotFoundError(f"the export drive is not mounted ({DRIVE})")
        if not st.get("ok"):
            raise PermissionError("this build failed its checks; fix them before exporting it for printing")
        dest = DEST / f"{st['serial']}_{slug(st.get('athlete'))}"
        tmp = dest.with_name(dest.name + ".partial")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        names = {"forestock": "front", "main_body": "mid", "rear_stock": "butt", "hand_stop": "handstop",
                 "grip_guard": "grip", "standing_block": "block", "bungee_clamp": "clamp", "bolt_caps": "caps"}
        for part, short in names.items():
            for ext in ("3mf", "stl", "step"):
                src = f / "print" / f"{part}.{ext}"
                if src.exists():
                    shutil.copy2(src, tmp / f"{short}.{ext}")
        for extra, to in (("BUILD.md", "BUILD.md"), ("fit.json", "fit.json"), ("weight.md", "weight.md"), ("print/README.md", "print_orientations.md"),
                          ("print/plates.png", "print_plates.png")):
            if (f / extra).exists():
                shutil.copy2(f / extra, tmp / to)
        notice = self.source / "DISCLAIMER.md"   # academic-use notice travels with every export (Darren 2026-12-13)
        if notice.exists():
            shutil.copy2(notice, tmp / "DISCLAIMER.md")
        else:
            (tmp / "DISCLAIMER.md").write_text("# Academic use only, at your own risk\n\nThis stock design has not been tested, "
                                               "certified or approved for use on a real rifle. No warranty, no liability, "
                                               "not legal advice.\n")
        guide = self.source / REL / "PRINT_GUIDE.md"
        if guide.exists():
            shutil.copy2(guide, tmp / "print_guide.md")
        for png in (f / "render").glob("*.png") if (f / "render").exists() else []:
            shutil.copy2(png, tmp / f"render_{png.name}")
        if dest.exists():
            shutil.rmtree(dest)
        tmp.rename(dest)
        return {"exported": str(dest), "files": sorted(p.name for p in dest.iterdir())}


RENDER_ORDER = ("left", "right", "top", "bottom", "front", "back", "iso_left", "iso_right")


def renders(f: Path) -> list[dict]:
    """The full render's images in a fixed order: [{"view", "file"}] (files from render.py IMAGE_VIEWS)."""
    return [{"view": v, "file": f"stock_{v}.png"} for v in RENDER_ORDER if (f / "render" / f"stock_{v}.png").exists()]


# Verdict on a part's weakest safety factor (gate = fea_cases.yaml sf_min, comfort = sf_comfort): weak below the
# gate, tight below comfort (fea_check.py suggests moves there), overbuilt at OVERBUILT_SF and above (suggest a trim).
OVERBUILT_SF = 15.0
SF_COMFORT = 4.0


def verdict(sf: float, gate: float = 2.0) -> str:
    return "weak" if sf < gate else "tight" if sf < SF_COMFORT else "overbuilt" if sf >= OVERBUILT_SF else "good"


def _sid(*bits) -> str:
    return ":".join(slug(str(b)) for b in bits)


def _decisions(f: Path) -> dict:
    try:
        return json.loads((f / "fea" / "decisions.json").read_text())
    except (OSError, ValueError):
        return {}


def fea_parts(r: dict, gate: float, decisions: dict, images: set) -> list[dict]:
    """Per checked part, weakest first: SF, its load case and worst spot, verdict, heat maps and suggestions.
    Suggestions: "move" (fea_check.py move_suggestions, parts below SF_COMFORT: add at a hot spot, take the same from
    idle material) or "trim" (overbuilt parts: the biggest idle region under an unlocked lever). Advice only."""
    out = []
    for part, p in r.get("parts", {}).items():
        cases = [(k, c) for k, c in r.get("cases", {}).items() if c["part"] == part]
        if not cases:
            continue
        k, c = min(cases, key=lambda kc: kc[1]["safety_factor"])
        sf = c["safety_factor"]
        sug = []
        for m in p.get("moves", []):
            th, tr = m.get("thicken") or {}, m.get("trim") or {}
            sug.append({"id": _sid(part, "move", th.get("what"), tr.get("what")), "kind": "move", "cm3": m["cm3"],
                        "add": th.get("what"), "add_params": th.get("params", []), "at": m["at"],
                        "take": tr.get("what"), "take_params": tr.get("params", []), "from": m["trim_at"]})
        if verdict(sf, gate) == "overbuilt":
            free = [g for g in p.get("groups", []) if g.get("lever") and not g["lever"].get("locked")]
            if free:
                g = max(free, key=lambda g: g["cm3"])
                sug.append({"id": _sid(part, "trim", g["lever"]["what"]), "kind": "trim", "cm3": g["cm3"],
                            "take": g["lever"]["what"], "take_params": g["lever"]["params"], "at": g["centre"]})
        for s_ in sug:
            d = decisions.get(s_["id"])
            s_["choice"] = d["choice"] if d else None
        imgs = [n for n in (f"{k}.png", f"candidates_{part}.png") if n in images]
        out.append({"part": part, "sf": sf, "case": k, "why": c.get("why", ""), "worst_at": c.get("worst_at"),
                    "verdict": verdict(sf, gate), "volume_cm3": p.get("volume_cm3"),
                    "idle_cm3": p.get("candidate_cm3"), "images": imgs, "suggestions": sug})
    return sorted(out, key=lambda x: x["sf"])


def fea_summary(f: Path, rc: int = 0) -> dict:
    """fea/results.json in brief: material, safety factor and pass per load case, and per part (fea_parts) for the fit
    app's FEA panel. Advisory: it never blocks."""
    res = f / "fea" / "results.json"
    if not res.exists():
        log = f / "logs" / "fea.log"
        tail = log.read_text().strip().splitlines()[-1:] if log.exists() else []
        return {"ran": False, "advisory": True,
                "error": f"The strength check did not run: {' '.join(tail) or f'exit {rc}'}"}
    r = json.loads(res.read_text())
    cases = [{"case": k, "part": c["part"], "why": c.get("why", ""), "safety_factor": c["safety_factor"],
              "pass": c["pass"]} for k, c in r.get("cases", {}).items()]
    gate = float(r.get("sf_min") or 2.0)
    images = {p.name for p in (f / "fea").glob("*.png")}
    return {"ran": True, "advisory": True, "material": r.get("material"), "gate": gate,
            "pass": all(c["pass"] for c in cases), "cases": cases,
            "overbuilt_sf": OVERBUILT_SF, "comfort_sf": SF_COMFORT,
            "parts": fea_parts(r, gate, _decisions(f), images)}


def git(repo: Path, *args) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=300)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def handler(builder: Builder):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            print(f"{self.address_string()} {fmt % args}", flush=True)

        def _cors(self):
            origin = self.headers.get("Origin")
            if origin in ORIGINS:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Private-Network", "true")   # Chrome: public page -> localhost

        def _send(self, code, obj):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self):
            origin = self.headers.get("Origin")
            if origin is not None and origin not in ORIGINS:
                self._send(403, {"error": f"origin {origin} is not allowed"})
                return False
            return True

        def do_OPTIONS(self):
            self.send_response(204 if self.headers.get("Origin") in ORIGINS else 403)
            self._cors()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            if not self._allowed():
                return
            if self.path == "/health":
                return self._send(200, {"ok": True, "service": "biathlon-stock-builder",
                                        "source": str(builder.source), "ref": builder.ref,
                                        "busy": builder.busy is not None, "queued": builder.q.qsize()})
            if self.path == "/range":
                try:
                    return self._send(200, builder.range())
                except Exception as e:
                    return self._send(200, {"available": False, "error": str(e)})
            m = re.fullmatch(r"/jobs/([0-9a-f]{10})/image/([^/]+)", self.path)
            if m:
                try:
                    data = builder.image(m.group(1), m.group(2)).read_bytes()
                except LookupError as e:
                    return self._send(404, {"error": str(e)})
                self.send_response(200)
                self._cors()
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                return self.wfile.write(data)
            m = re.fullmatch(r"/jobs/([0-9a-f]{10})", self.path)
            st = builder.status(m.group(1)) if m else None
            return self._send(200, st) if st else self._send(404, {"error": "no such job"})

        def do_POST(self):
            if not self._allowed():
                return
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                return self._send(413, {"error": "fit record too large"})
            body = self.rfile.read(n) if n else b""
            try:
                m = re.fullmatch(r"/jobs/([0-9a-f]{10})/(focus|decide)", self.path)
                if m:
                    return self._send(200, getattr(builder, m.group(2))(m.group(1), json.loads(body or b"{}")))
                if self.path == "/build":
                    return self._send(202, {"job": builder.submit(json.loads(body or b"{}"))})
                m = re.fullmatch(r"/jobs/([0-9a-f]{10})/(view|open|render|export)", self.path)
                if not m:
                    return self._send(404, {"error": "unknown command"})
                return self._send(200, getattr(builder, m.group(2))(m.group(1)))
            except (ValueError, LookupError) as e:
                return self._send(400 if isinstance(e, ValueError) else 404, {"error": str(e)})
            except (FileNotFoundError, PermissionError) as e:
                return self._send(409, {"error": str(e)})
            except Exception as e:
                return self._send(500, {"error": str(e)})
    return H


def serve(source: Path, out_root: Path, port: int, update: bool, ref: str = "main", post: bool = True):
    builder = Builder(source.resolve(), out_root, update, ref=ref, post=post)
    srv = ThreadingHTTPServer(("127.0.0.1", port), handler(builder))
    print(f"stock builder on http://127.0.0.1:{port} (design from {builder.source}"
          f"{f', updated to origin/{ref} before each build' if update else ''}; builds in {out_root})", flush=True)
    srv.serve_forever()


# ------------------------------------------------------------------------------------------------------ service

def install_service(port: int, ref: str = "main"):
    """Own env + own sparse clone of print-design (design files only, no build outputs) + a launchd agent."""
    SUPPORT.mkdir(parents=True, exist_ok=True)
    py = SUPPORT / "venv" / "bin" / "python"
    if not py.exists():
        subprocess.run(["uv", "venv", "--python", "3.13", str(SUPPORT / "venv")], check=True)
    subprocess.run(["uv", "pip", "install", "--python", str(py), *DEPS], check=True)
    repo = SUPPORT / "repo"
    if not (repo / ".git").exists():
        url = git(HERE, "remote", "get-url", "origin").strip()
        subprocess.run(["git", "clone", "--quiet", "--filter=blob:none", "--no-checkout", url, str(repo)], check=True)
        git(repo, "sparse-checkout", "set", "--no-cone", *SPARSE)
        git(repo, "checkout", "--quiet", "--detach", "origin/main")
    git(repo, "sparse-checkout", "set", "--no-cone", *SPARSE)          # an older install may predate a pattern
    try:                                                               # the design it will build from, now
        Builder._update_source(type("B", (), {"source": repo, "ref": ref})())
    except Exception as e:
        print(f"could not update the design clone ({e}); it updates before each build")
    script = SUPPORT / "builder_service.py"
    shutil.copy2(__file__, script)
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    plist = {"Label": LABEL, "ProgramArguments": [str(py), "-u", str(script), "--serve", "--source", str(repo),
                                                  "--update", "--ref", ref, "--port", str(port)],
             "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 30, "WorkingDirectory": str(SUPPORT),
             "StandardOutPath": str(SUPPORT / "service.log"), "StandardErrorPath": str(SUPPORT / "service.log"),
             "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}}
    domain = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], capture_output=True)
    PLIST.write_bytes(plistlib.dumps(plist))
    subprocess.run(["launchctl", "bootstrap", domain, str(PLIST)], check=True)
    print(f"builder installed: {PLIST}\nlog: {SUPPORT / 'service.log'}\nbuilds: {OUT_ROOT}\n"
          f"check: curl http://127.0.0.1:{port}/health")


def uninstall_service():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    PLIST.unlink(missing_ok=True)
    print(f"builder removed; {SUPPORT} and {OUT_ROOT} are left in place")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serve", action="store_true", help="run in the foreground")
    ap.add_argument("--source", type=Path, default=HERE.parents[2], help="print-design checkout to build from")
    ap.add_argument("--update", action="store_true", help="check out origin/main in --source before each build")
    ap.add_argument("--out-root", type=Path, default=OUT_ROOT)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--ref", default="main", help="with --update / --install-service: the branch to build from "
                    "(default main; a PR branch while it is tested, main again once that branch is deleted)")
    ap.add_argument("--no-post", action="store_true", help="skip the full render and the FEA check after a build")
    ap.add_argument("--install-service", action="store_true")
    ap.add_argument("--uninstall-service", action="store_true")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    if a.install_service:
        return install_service(a.port, a.ref)
    if a.uninstall_service:
        return uninstall_service()
    if a.status:
        import urllib.request
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{a.port}/health", timeout=2) as r:
                print("builder:", json.loads(r.read()))
        except OSError as e:
            print(f"builder not answering on port {a.port} ({e}); service {'installed' if PLIST.exists() else 'not installed'}")
        return
    if a.serve:
        if a.update and a.source.resolve() == HERE.parents[2].resolve():
            sys.exit("--update checks out origin/main: use it only with the service's own clone, not your checkout")
        return serve(a.source, a.out_root, a.port, a.update, a.ref, not a.no_post)
    ap.print_help()


if __name__ == "__main__":
    main()
