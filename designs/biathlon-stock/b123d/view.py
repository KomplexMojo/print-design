"""Open a build123d stock build in a local 3D viewer (OCP CAD Viewer, standalone, in the browser).

    .venv/bin/python designs/biathlon-stock/b123d/view.py              # newest build under out/
    .venv/bin/python designs/biathlon-stock/b123d/view.py b1           # a named build (out/b1)
    .venv/bin/python designs/biathlon-stock/b123d/view.py --pull       # git pull --ff-only first, then the newest
    .venv/bin/python designs/biathlon-stock/b123d/view.py --build b1   # run stock.py --out out/b1 (~5 min), then view

Reads out/<build>/stock_assembly.step: one named, coloured node per printed part, plus beams and bought
hardware, so each can be hidden, measured, clipped or exploded on its own. Starts the viewer on
http://127.0.0.1:3939/viewer if it is not already running and opens it in the browser. View only: change the code
and rebuild, never the viewed model. One-time setup: `uv pip install --python .venv/bin/python ocp_viewer`.
"""

from __future__ import annotations

import argparse
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PRINTED = ("main_body", "forestock", "rear_stock", "hand_stop", "bungee_clamp", "bolt_caps")
HARDWARE = ("beams", "hardware")


def newest_build() -> Path:
    builds = sorted(OUT.glob("*/stock_assembly.step"), key=lambda f: f.stat().st_mtime)
    if not builds:
        sys.exit(f"no stock_assembly.step under {OUT}; run with --build <name> first")
    return builds[-1].parent


def viewer_up(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def start_viewer(port: int):
    if viewer_up(port):
        return
    log = OUT / "viewer.log"
    OUT.mkdir(exist_ok=True)
    subprocess.Popen([sys.executable, "-u", "-m", "ocp_viewer", "--port", str(port), "--up", "Y", "--theme", "dark"],
                     stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        if viewer_up(port):
            break
        time.sleep(0.25)
    else:
        sys.exit(f"viewer did not start on port {port}, see {log}")
    webbrowser.open(f"http://127.0.0.1:{port}/viewer")


def wait_for_page(port: int, seconds: float = 30):
    """show() reaches only a page that is already open: on a fresh viewer, wait until the browser has registered."""
    log = OUT / "viewer.log"
    t = time.time()
    while log.exists() and "Browser as viewer client registered" not in log.read_text():
        if time.time() - t > seconds:
            print(f"no browser page yet: open http://127.0.0.1:{port}/viewer and run this again")
            return
        time.sleep(0.5)


def load(build: Path):
    """The assembly's nodes as (name, shape, colour), printed parts first."""
    import build123d as bd
    asm = bd.import_step(str(build / "stock_assembly.step"))
    nodes = {}
    for c in asm.children:
        name = (c.label or "").rsplit("-", 1)[0]
        sols = c.solids()
        shape = sols[0] if len(sols) == 1 else bd.Compound(children=list(sols))
        col = c.color or (sols[0].color if sols else None)
        nodes[name] = (shape, tuple(col)[:3] if col is not None else (0.7, 0.7, 0.7))
    order = [n for n in PRINTED + HARDWARE if n in nodes] + [n for n in nodes if n not in PRINTED + HARDWARE]
    return [(n, *nodes[n]) for n in order]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", nargs="?", help="build folder under out/ (default: the newest)")
    ap.add_argument("--pull", action="store_true", help="git pull --ff-only before loading")
    ap.add_argument("--build", dest="rebuild", metavar="NAME", help="run stock.py --out out/NAME first (~5 min)")
    ap.add_argument("--no-hardware", action="store_true", help="printed parts only")
    ap.add_argument("--port", type=int, default=3939)
    a = ap.parse_args(argv)

    if a.pull:
        subprocess.run(["git", "-C", str(HERE), "pull", "--ff-only"], check=True)
    if a.rebuild:
        subprocess.run([sys.executable, str(HERE / "stock.py"), "--out", str(OUT / a.rebuild)], cwd=HERE, check=True)
    build = OUT / (a.rebuild or a.build) if (a.rebuild or a.build) else newest_build()
    if not (build / "stock_assembly.step").exists():
        sys.exit(f"{build / 'stock_assembly.step'} not found")

    t = time.time()
    nodes = load(build)
    if a.no_hardware:
        nodes = [n for n in nodes if n[0] not in HARDWARE]
    print(f"{build.name}: {', '.join(n for n, *_ in nodes)} ({time.time() - t:.1f} s to load)")

    start_viewer(a.port)
    wait_for_page(a.port)
    from ocp_viewer import Camera, Collapse, show
    names, shapes, colors = zip(*nodes)
    show(*shapes, names=list(names), colors=list(colors), port=a.port,
         up="Y", reset_camera=Camera.RESET, collapse=Collapse.LEAVES)
    print(f"showing out/{build.name} on http://127.0.0.1:{a.port}/viewer")


if __name__ == "__main__":
    main()
