"""Local 3D viewer for the build123d stock (OCP CAD Viewer in the browser, http://127.0.0.1:3939/viewer).

Normal use: install the viewer service once, then just keep the page open.

    .venv/bin/python designs/biathlon-stock/b123d/view.py --install-service

The service starts at login and keeps the newest COMMITTED build on screen: every minute it checks GitHub for a
commit that changed any out/<build>/stock_assembly.step on any branch, loads the newest, and shows it again
whenever the page is opened or refreshed. It has its own Python env and its own git clone under
~/Library/Application Support/BiathlonStockViewer, so it never touches your checkout or its branch. So: a design
change reaches the viewer when its exports are committed and pushed (HANDOFF.md, "How to change and check").
The service only shows builds; it never writes to the print-export drive (that is auto_export.py, by command).

    view.py                    # show the newest local build under out/ once (if the service runs, until the next
                               # commit or refresh brings the committed one back)
    view.py b1                 # a named local build
    view.py --build b1         # run stock.py --out out/b1 (~5 min), then show it
    view.py --fea              # FEA stress bands (fea_check.py) in place of the parts it checked: blue idle, teal
                               # low, green mid, amber high, red at or above the part's design peak
    view.py --topo             # topology proposals (topo_proposal.py) above the stock: windows (green, 260 mm up)
                               # and recessed panel (teal, 520 mm up); the current parts stay in place
    view.py --status           # what the service is showing, from its log
    view.py --pin DIR          # service: show this build (an athlete build) instead of the committed one, on every
                               # page load, until a newer committed build or --unpin (build_athlete.py does this)
    view.py --pin DIR --fea --focus X,Y,Z [--from X,Y,Z]
                               # service: show that build's FEA stress bands with the camera on X,Y,Z (assembly frame,
                               # mm), a red marker there and a teal one at --from (where a move takes material from).
                               # The fit app's FEA panel does this through the builder (POST /jobs/<id>/focus).
    view.py --unpin
    view.py --uninstall-service

View only: change the code and rebuild, never the viewed model.
"""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PORT = 3939
REL = "designs/biathlon-stock/b123d/out"          # builds, relative to the repo root
REFERENCE_BUILDS = {"oc8"}                         # oc8 reference build: shown only when nothing else changed
PRINTED = ("main_body", "forestock", "rear_stock", "hand_stop", "grip_guard", "standing_block", "bungee_clamp", "bolt_caps")
HARDWARE = ("beams", "hardware")
READY = "Browser as viewer client registered"      # ocp_viewer prints this when a page connects

SUPPORT = Path.home() / "Library" / "Application Support" / "BiathlonStockViewer"
PIN = SUPPORT / "pinned.json"                      # {"build": folder, "at": time}: an athlete build to show
LABEL = "com.komplexmojo.biathlon-stock-viewer"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


# ---------------------------------------------------------------------------------------------------- loading


def load(step: Path):
    """The assembly's nodes as (name, shape, colour), printed parts first."""
    import build123d as bd
    asm = bd.import_step(str(step))
    nodes = {}
    for c in asm.children:
        name = (c.label or "").rsplit("-", 1)[0]
        sols = c.solids()
        shape = sols[0] if len(sols) == 1 else bd.Compound(children=list(sols))
        col = c.color or (sols[0].color if sols else None)
        nodes[name] = (shape, tuple(col)[:3] if col is not None else (0.7, 0.7, 0.7))
    order = [n for n in PRINTED + HARDWARE if n in nodes] + [n for n in nodes if n not in PRINTED + HARDWARE]
    return [(n, *nodes[n]) for n in order]


def with_thin_spots(nodes, step: Path):
    """Add the sliver gate's review markers (review/thin_spots.step, sliver_review.py) as a red "thin_spots" layer
    (Darren 2026-12-12: to see the thin spots listed for review)."""
    if not step or not step.exists():
        return nodes
    import build123d as bd
    try:
        shp = bd.import_step(str(step))
        return list(nodes) + [("thin_spots", shp, (0.9, 0.1, 0.1))]
    except Exception as e:  # a bad marker file must never stop the viewer
        print(f"thin spots not shown: {e}", flush=True)
        return nodes


FEA_COLOURS = {"idle": (0.27, 0.35, 0.75), "low": (0.20, 0.62, 0.70), "mid": (0.45, 0.78, 0.35),
               "high": (0.98, 0.75, 0.15), "peak": (0.85, 0.15, 0.15)}


def with_fea(nodes, folder: Path):
    """Swap each part that has FEA layers (fea_check.py writes out/<build>/fea/view/<part>__<band>.stl) for its stress
    bands: blue idle, teal low, green mid, amber high, red at or above the part's design peak (Darren 2026-12-12)."""
    files = sorted(folder.glob("*__*.stl")) if folder.is_dir() else []
    if not files:
        print(f"no FEA layers in {folder}: run fea_check.py on this build first", flush=True)
        return nodes
    import build123d as bd
    parts = {f.stem.split("__")[0] for f in files}
    out = [n for n in nodes if n[0] not in parts]
    for f in files:
        part, band = f.stem.split("__")
        try:
            out.append((f"fea_{part}_{band}", bd.import_stl(str(f)), FEA_COLOURS.get(band, (0.7, 0.7, 0.7))))
        except Exception as e:  # a bad layer must never stop the viewer
            print(f"FEA layer {f.name} not shown: {e}", flush=True)
    return out


TOPO_VARIANTS = {"windows": ((0.26, 0.63, 0.28), 260.0), "panel": ((0.16, 0.55, 0.62), 520.0)}


def with_topo(nodes, folder: Path):
    """Add the topology proposals (topo_proposal.py writes out/<build>/fea/topo/<part>__<variant>.stl) ABOVE the
    stock, beside the current parts: windows 260 mm up (green), recessed panel 520 mm up (teal). Advisory: the
    current parts stay as they are (Darren 2026-12-13)."""
    files = sorted(folder.glob("*__*.stl")) if folder.is_dir() else []
    files = [f for f in files if f.stem.split("__")[1] in TOPO_VARIANTS]
    if not files:
        print(f"no topology proposals in {folder}: run topo_proposal.py on this build first", flush=True)
        return nodes
    import build123d as bd
    out = list(nodes)
    for f in files:
        part, variant = f.stem.split("__")
        colour, dy = TOPO_VARIANTS[variant]
        try:
            out.append((f"topo_{part}_{variant}", bd.import_stl(str(f)).moved(bd.Location((0, dy, 0))), colour))
        except Exception as e:  # a bad proposal must never stop the viewer
            print(f"topology proposal {f.name} not shown: {e}", flush=True)
    return out


FOCUS_ZOOM = 3.5           # the viewer frames the whole stock at zoom 1; 3.5 fills the view with about 300 mm round the spot
FOCUS_COLOURS = {"focus": (0.90, 0.15, 0.15), "from": (0.10, 0.75, 0.70)}


def with_focus(nodes, focus: dict | None):
    """Markers for the FEA panel's "show me": a red sphere at the spot (focus["at"]) inside a see-through halo, and a
    teal one at focus["from"] when a move takes material from there. Positions are in the assembly frame (mm)."""
    if not focus or not focus.get("at"):
        return nodes
    import build123d as bd
    out = list(nodes)
    for key in ("at", "from"):
        p = focus.get(key)
        if not p:
            continue
        col = FOCUS_COLOURS["focus" if key == "at" else "from"]
        out.append((f"marker_{key}", bd.Pos(*p) * bd.Sphere(5), col))
        out.append((f"marker_{key}_halo", bd.Pos(*p) * bd.Sphere(18), col))
    return out


def focus_camera(focus: dict | None):
    """Camera looking at focus["at"] from 450 mm away, above and to the side the spot is on (Z = shooter's right)."""
    if not focus or not focus.get("at"):
        return {}
    x, y, z = (float(v) for v in focus["at"])
    side = 1.0 if z >= 0 else -1.0
    return {"target": (x, y, z), "position": (x + 180.0, y + 220.0, z + side * 350.0), "zoom": FOCUS_ZOOM}


def show_nodes(nodes, port, title, camera=True, focus=None):
    from ocp_viewer import Camera, Collapse, show
    names, shapes, colors = zip(*nodes)
    alphas = [0.35 if str(n).endswith("_halo") else 1.0 for n in names]
    cam = focus_camera(focus)
    show(*shapes, names=[f"{n}" for n in names], colors=list(colors), alphas=alphas, port=port, up="Y",
         reset_camera=Camera.RESET if camera or cam else Camera.KEEP, collapse=Collapse.LEAVES, progress="", **cam)
    print(f"showing {title}", flush=True)


def viewer_up(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def start_viewer(port: int, log: Path):
    """Start ocp_viewer in the background (one-shot use, no service)."""
    log.parent.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([sys.executable, "-u", "-m", "ocp_viewer", "--port", str(port), "--up", "Y", "--theme", "dark"],
                     stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        if viewer_up(port):
            break
        time.sleep(0.25)
    else:
        sys.exit(f"viewer did not start on port {port}, see {log}")
    webbrowser.open(f"http://127.0.0.1:{port}/viewer")
    t = time.time()
    while READY not in log.read_text() and time.time() - t < 30:
        time.sleep(0.5)


# ---------------------------------------------------------------------------------------------------- service


def git(repo: Path, *args, check=True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=120)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def newest_committed(repo: Path):
    """(sha, build, path, branch, when) of the newest commit on any remote branch that changed a stock_assembly.step."""
    log = git(repo, "log", "--remotes=origin", "-30", "--format=@%H %ct %D", "--name-only", "--",
              f"{REL}/*/stock_assembly.step")
    best = None
    for block in log.split("@")[1:]:
        lines = [x for x in block.strip().splitlines() if x]
        sha, when = lines[0].split()[:2]
        builds = [p.split("/")[-2] for p in lines[1:]]
        live = [b for b in builds if b not in REFERENCE_BUILDS] or builds
        if live:
            best = (sha, live[0], f"{REL}/{live[0]}/stock_assembly.step", int(when))
            break
    if best is None:
        return None
    sha = best[0]
    branches = git(repo, "branch", "-r", "--contains", sha, "--format=%(refname:short)").split()
    branch = next((b for b in branches if b != "origin/HEAD"), "?").removeprefix("origin/")
    return (*best[:3], branch, best[3])


def serve(repo: Path, port: int, poll: int):
    """Run the viewer and keep the newest committed build on it. Runs under launchd (see --install-service)."""
    cache = SUPPORT / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    events: queue.Queue = queue.Queue()
    proc = subprocess.Popen([sys.executable, "-u", "-m", "ocp_viewer", "--port", str(port), "--up", "Y",
                             "--theme", "dark"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def pump():
        for line in proc.stdout:
            print("viewer:", line.rstrip(), flush=True)
            if READY in line:
                events.put("page")
        events.put("exit")
    threading.Thread(target=pump, daemon=True).start()

    current, nodes, title, last_poll, focus = None, None, "", 0.0, None
    pin_seen, committed = None, None        # pin file mtime shown; (nodes, title, when) of the newest committed build
    while True:
        try:
            ev = events.get(timeout=5)
        except queue.Empty:
            ev = None
        if ev == "exit":
            sys.exit("viewer exited")
        if time.time() - last_poll > poll or nodes is None and ev == "page":
            last_poll = time.time()
            try:
                git(repo, "fetch", "--quiet", "--prune", "origin")
                found = newest_committed(repo)
                if found and found[0] != current:
                    sha, build, path, branch, when = found
                    step = cache / f"{sha[:12]}-{build}.step"
                    if not step.exists():
                        step.write_bytes(subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{path}"],
                                                        capture_output=True, check=True).stdout)
                    cnodes = load(step)
                    spots = cache / f"{sha[:12]}-{build}-thin_spots.step"
                    if not spots.exists():
                        r = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{REL}/{build}/review/thin_spots.step"],
                                           capture_output=True)
                        if r.returncode == 0:
                            spots.write_bytes(r.stdout)
                    cnodes = with_thin_spots(cnodes, spots)
                    ctitle = (f"{build} from {branch} @ {sha[:7]} "
                              f"({time.strftime('%Y-%m-%d %H:%M', time.localtime(when))})")
                    committed = (cnodes, ctitle, when)
                    current = sha
                    pin = _pin()
                    if pin and when > pin["at"]:            # a newer design build replaces the pinned athlete build
                        PIN.unlink(missing_ok=True)
                        pin, pin_seen = None, None
                    if not pin:
                        nodes, title, focus = cnodes, ctitle, None
                        (SUPPORT / "current.txt").write_text(title + "\n")
                        ev = "new"
            except Exception as e:  # network down, auth prompt, half-pushed branch: try again next poll
                print(f"poll failed: {e}", flush=True)
        pin = _pin()
        mt = PIN.stat().st_mtime if pin else None
        if mt != pin_seen:                          # pinned or unpinned since the last loop
            pin_seen = mt
            try:
                if pin:
                    b = Path(pin["build"])
                    pinned_nodes = with_thin_spots(load(b / "stock_assembly.step"), b / "review" / "thin_spots.step")
                    pinned_title = f"athlete build {b.name} ({time.strftime('%Y-%m-%d %H:%M', time.localtime(pin['at']))})"
                    focus = pin.get("focus")
                    if pin.get("fea"):              # the fit app's FEA panel: stress bands, markers, camera on the spot
                        pinned_nodes = with_focus(with_fea(pinned_nodes, b / "fea" / "view"), focus)
                        pinned_title += " · FEA stress" + (f" · {focus['label']}" if focus and focus.get("label") else "")
                    nodes, title = pinned_nodes, pinned_title
                elif committed:
                    nodes, title, focus = committed[0], committed[1], None
                if nodes:
                    (SUPPORT / "current.txt").write_text(title + "\n")
                    ev = "new"
            except Exception as e:
                print(f"pinned build not shown: {e}", flush=True)
                PIN.unlink(missing_ok=True)
            # the drive export is by command only (auto_export.py, Darren 2026-12-12), never from here
        if ev in ("page", "new") and nodes:
            time.sleep(0.5 if ev == "page" else 0)      # let a fresh page finish setting up
            try:
                show_nodes(nodes, port, title, camera=ev == "page", focus=focus)
            except Exception as e:
                print(f"show failed: {e}", flush=True)


def _pin():
    try:
        return json.loads(PIN.read_text())
    except (OSError, ValueError):
        return None


def pin(build: Path | None, fea: bool = False, focus: dict | None = None):
    """Pin a build on the service (None unpins). The service picks it up within 5 seconds. fea: show its FEA stress
    bands; focus: {"at": [x, y, z], "from": [x, y, z] or None, "label"}, a spot to mark and turn the camera to."""
    if build is None:
        PIN.unlink(missing_ok=True)
        print("unpinned: the viewer goes back to the newest committed build")
        return
    build = build.expanduser().resolve()
    if not (build / "stock_assembly.step").exists():
        sys.exit(f"{build / 'stock_assembly.step'} not found")
    SUPPORT.mkdir(parents=True, exist_ok=True)
    doc = {"build": str(build), "at": time.time()}
    if fea:
        doc["fea"] = True
    if focus:
        doc["focus"] = focus
    PIN.write_text(json.dumps(doc))
    print(f"pinned {build.name}: shown on every page load until a newer committed build or --unpin")


def install_service(poll: int):
    """Own env + own blobless clone under Application Support, then a launchd agent that runs serve()."""
    SUPPORT.mkdir(parents=True, exist_ok=True)
    py = SUPPORT / "venv" / "bin" / "python"
    if not py.exists():
        subprocess.run(["uv", "venv", "--python", "3.13", str(SUPPORT / "venv")], check=True)
    subprocess.run(["uv", "pip", "install", "--python", str(py), "build123d", "ocp_viewer"], check=True)
    repo = SUPPORT / "repo"
    if not (repo / ".git").exists():
        url = git(HERE, "remote", "get-url", "origin").strip()
        subprocess.run(["git", "clone", "--quiet", "--filter=blob:none", "--no-checkout", url, str(repo)], check=True)
    script = SUPPORT / "view.py"
    shutil.copy2(__file__, script)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    plist = {"Label": LABEL, "ProgramArguments": [str(py), "-u", str(script), "--serve", "--repo", str(repo),
                                                  "--poll", str(poll)],
             "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 30, "WorkingDirectory": str(SUPPORT),
             "StandardOutPath": str(SUPPORT / "service.log"), "StandardErrorPath": str(SUPPORT / "service.log"),
             "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}}
    domain = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], capture_output=True)
    for _ in range(20):                                # free the port if a one-shot viewer holds it
        if not viewer_up(PORT):
            break
        subprocess.run(["pkill", "-f", f"ocp_viewer --port {PORT}"], capture_output=True)
        time.sleep(0.5)
    PLIST.write_bytes(plistlib.dumps(plist))
    subprocess.run(["launchctl", "bootstrap", domain, str(PLIST)], check=True)
    print(f"service installed: {PLIST}\nlog: {SUPPORT / 'service.log'}\nopen http://127.0.0.1:{PORT}/viewer")
    time.sleep(3)
    webbrowser.open(f"http://127.0.0.1:{PORT}/viewer")


def uninstall_service():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    PLIST.unlink(missing_ok=True)
    print(f"service removed; {SUPPORT} is left in place (delete it to free the env and clone)")


# ---------------------------------------------------------------------------------------------------- main


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", nargs="?", help="local build folder under out/ (default: the newest)")
    ap.add_argument("--build", dest="rebuild", metavar="NAME", help="run stock.py --out out/NAME first (~5 min)")
    ap.add_argument("--no-hardware", action="store_true", help="printed parts only")
    ap.add_argument("--fea", action="store_true", help="show the FEA stress bands (fea_check.py) on the parts it checked")
    ap.add_argument("--topo", action="store_true",
                    help="show the topology proposals (topo_proposal.py) above the stock: windows, then recessed panel")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--install-service", action="store_true")
    ap.add_argument("--uninstall-service", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--pin", type=Path, metavar="DIR", help="service: show this build until a newer commit or --unpin")
    ap.add_argument("--unpin", action="store_true")
    ap.add_argument("--focus", metavar="X,Y,Z", help="with --pin --fea: mark this spot and turn the camera to it")
    ap.add_argument("--from", dest="focus_from", metavar="X,Y,Z", help="with --focus: also mark where material comes from")
    ap.add_argument("--label", help="with --focus: shown in the viewer title")
    ap.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--repo", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--poll", type=int, default=60, help="seconds between GitHub checks (service)")
    a = ap.parse_args(argv)

    if a.install_service:
        return install_service(a.poll)
    if a.uninstall_service:
        return uninstall_service()
    if a.serve:
        return serve(a.repo, a.port, a.poll)
    if a.pin or a.unpin:
        xyz = lambda t: [float(v) for v in t.split(",")] if t else None
        focus = {"at": xyz(a.focus), "from": xyz(a.focus_from), "label": a.label} if a.focus else None
        return pin(None if a.unpin else a.pin, fea=a.fea, focus=focus)
    if a.status:
        cur = SUPPORT / "current.txt"
        print("service:", "installed" if PLIST.exists() else "not installed", "| viewer:",
              "up" if viewer_up(a.port) else "down")
        print("showing:", cur.read_text().strip() if cur.exists() else "nothing yet")
        return

    if a.rebuild:
        subprocess.run([sys.executable, str(HERE / "stock.py"), "--out", str(OUT / a.rebuild)], cwd=HERE, check=True)
    name = a.rebuild or a.build
    if name:
        build = Path(name) if Path(name).is_absolute() else OUT / name
    else:
        builds = sorted(OUT.glob("*/stock_assembly.step"), key=lambda f: f.stat().st_mtime)
        if not builds:
            sys.exit(f"no stock_assembly.step under {OUT}")
        build = builds[-1].parent
    step = build / "stock_assembly.step"
    if not step.exists():
        sys.exit(f"{step} not found")
    nodes = with_thin_spots(load(step), build / "review" / "thin_spots.step")
    if a.fea:
        nodes = with_fea(nodes, build / "fea" / "view")
    if a.topo:
        nodes = with_topo(nodes, build / "fea" / "topo")
    if a.no_hardware:
        nodes = [n for n in nodes if n[0] not in HARDWARE]
    focus = None
    if a.focus:
        xyz = lambda t: [float(v) for v in t.split(",")] if t else None
        focus = {"at": xyz(a.focus), "from": xyz(a.focus_from), "label": a.label}
        nodes = with_focus(nodes, focus)
    if not viewer_up(a.port):
        start_viewer(a.port, OUT / "viewer.log")
    show_nodes(nodes, a.port, f"local out/{build.name}", focus=focus)


if __name__ == "__main__":
    main()
