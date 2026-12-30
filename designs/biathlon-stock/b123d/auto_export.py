"""Copy a pushed stock build to Darren's print-export drive, versioned. By command only (Darren 2026-12-12): the viewer
service no longer exports. Claude asks Darren after each merged PR that changes the design; on his yes, on his Mac
(the export makes the full render first, render.py --image --all, about 2 min, and puts it in the version folder):

    .venv/bin/python designs/biathlon-stock/b123d/auto_export.py              # newest build on origin/main
    .venv/bin/python designs/biathlon-stock/b123d/auto_export.py --ref origin/claude/x --build b1
    .venv/bin/python designs/biathlon-stock/b123d/auto_export.py --dry-run    # say what it would export

    /Volumes/Darren_Ditto_Ext/3D Print Exports/biathlon_stock_v<major>_<PR>_<issue>/
        front.stl front.3mf front.step (forestock)      handstop.stl handstop.3mf handstop.step
        mid.stl   mid.3mf   mid.step   (main body)      clamp.stl    clamp.3mf    clamp.step  (bungee clamp)
        butt.stl  butt.3mf  butt.step  (rear stock)     caps.stl     caps.3mf     caps.step   (bolt caps)
        print_guide.md        (PRINT_GUIDE.md: the H2S print guide as of the build)
        print_orientations.md (print/README.md from print_export.py)
        <short>_print_orientation.png, print_plates.png (print-orientation images from print_export.py)
        render_<view>.png     (full render made at export: left, right, top, bottom, front, back, iso left/right)
        version.json          (commit, branch, PRs and issues counted)

- major: MAJOR below (Darren 2026-12-10: 1). Bump it by hand for a new generation of the stock.
- PR: the highest pull request whose changes are in the build: a PR counts when any of its commits is the build
  commit or one of its ancestors (so the open PR a build is committed on counts, and so does every PR merged or
  stacked underneath it). Commits come from the GitHub API; refs/pull/*/head is fetched so they exist locally.
- issue: the highest GitHub issue (not a PR) that an included PR closes or mentions as #N in its body, or that a
  commit in the build's history mentions as #N.

Each part goes out twice, the same mesh: .3mf and .stl in print orientation on the H2S plate (from the build's
committed print/<part>.3mf, written by print_export.py), plus <short>.step, the exact CAD solid in the same
orientation and place (print/<part>.step; Darren card 2026-12-20). Bambu Studio imports all three. If a build has no print/ folder, the design-frame STL is
exported instead and version.json says so.

What is exported is the build's branch as of its newest commit that changed out/<build>/ or PRINT_GUIDE.md, so a
print-file or guide commit after the build is exported again (same version folder, older copy superseded).

Rules: nothing is written unless the drive is mounted (no stray /Volumes folder); a build waits and is retried on
the next poll. A version folder is written under a temporary name and renamed when complete. A version that
already exists from the same commit is skipped; one from an older commit (a later change in the same PR with no
new issue) is moved to Superseded/<version>_<sha> and replaced.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import time
import zipfile
from pathlib import Path

MAJOR = 1
VOLUME = Path("/Volumes/Darren_Ditto_Ext")
DEST = VOLUME / "3D Print Exports"
REPO_SLUG = "KomplexMojo/print-design"
REL = "designs/biathlon-stock/b123d/out"
PARTS = {"forestock": "front", "main_body": "mid", "rear_stock": "butt",
         "hand_stop": "handstop", "grip_guard": "grip", "standing_block": "block", "bungee_clamp": "clamp", "bolt_caps": "caps",
         "fit_cradle": "fitcradle"}      # quick fit test print (action template), PLA
GUIDE = "designs/biathlon-stock/b123d/PRINT_GUIDE.md"
REF = re.compile(r"#(\d+)\b")


def _git(repo, *args, binary=False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=not binary, timeout=300)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr if not binary else r.stderr.decode()}".strip())
    return r.stdout


def _gh(path):
    """All pages of a GitHub list endpoint, flattened."""
    r = subprocess.run(["gh", "api", "--paginate", "--slurp", path], capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise RuntimeError(f"gh api {path}: {r.stderr.strip()}")
    return [x for page in json.loads(r.stdout) for x in page]


def _is_ancestor(repo, a, b):
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", a, b],
                          capture_output=True).returncode == 0


def version_of(repo: Path, sha: str, cache: Path):
    """(minor, sub, prs, issues): the highest PR and issue in the build, and every one that counted."""
    _git(repo, "fetch", "--quiet", "origin", "+refs/pull/*/head:refs/pull/*")
    store = json.loads(cache.read_text()) if cache.exists() else {}
    pulls = _gh(f"repos/{REPO_SLUG}/pulls?state=all&per_page=100")
    issues = {i["number"] for i in _gh(f"repos/{REPO_SLUG}/issues?state=all&per_page=100") if "pull_request" not in i}
    prs, text = [], []
    for p in pulls:
        n, key = p["number"], str(p["number"])
        if key not in store or p["state"] == "open" or store[key]["head"] != p["head"]["sha"]:
            commits = [c["sha"] for c in _gh(f"repos/{REPO_SLUG}/pulls/{n}/commits?per_page=100")]
            store[key] = {"head": p["head"]["sha"], "commits": commits}
        if any(_is_ancestor(repo, c, sha) for c in store[key]["commits"]):
            prs.append(n)
            text.append(p.get("body") or "")
            text.append(p.get("title") or "")
    cache.write_text(json.dumps(store))
    text.append(_git(repo, "log", "--format=%s%n%b", sha))
    mentioned = {int(x) for t in text for x in REF.findall(t)}
    inc = sorted(mentioned & issues)
    return (max(prs) if prs else 0), (max(inc) if inc else 0), sorted(prs), inc


def _mesh_3mf(data: bytes):
    """Vertices and triangles of the part in a 3MF as print_export.py writes it: object 1. Any later object is a
    strength zone (a modifier, not plastic) or the parent that holds them."""
    import io
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read(next(n for n in z.namelist() if n.endswith(".model"))).decode()
    xml = re.search(r'<object id="1" .*?</object>', xml, re.S).group(0)
    vs = [tuple(map(float, m)) for m in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', xml)]
    ts = [tuple(map(int, m)) for m in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', xml)]
    return vs, ts


def _stl_bytes(vs, ts, name):
    """Binary STL, centred on the origin. STL stores float32: at the plate position (up to 340 mm) a few vertices
    less than 3e-5 mm apart merge and the mesh opens; centred, float32 keeps them apart. Bambu Studio sets an STL
    on the plate itself; the 3MF keeps the plate position."""
    lo = [min(v[i] for v in vs) for i in range(3)]
    hi = [max(v[i] for v in vs) for i in range(3)]
    vs = [tuple(v[i] - (lo[i] + hi[i]) / 2 for i in range(3)) for v in vs]
    if len({struct.pack("<3f", *v) for v in vs}) != len(set(vs)):
        raise ValueError(f"{name}: vertices merge in float32, the STL would not be closed")
    out = bytearray(struct.pack("<80sI", name.encode()[:80], len(ts)))
    for a, b, c in ts:
        p, q, r = vs[a], vs[b], vs[c]
        u = [q[i] - p[i] for i in range(3)]
        w = [r[i] - p[i] for i in range(3)]
        nrm = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
        ln = sum(x * x for x in nrm) ** 0.5 or 1.0
        out += struct.pack("<12fH", *(x / ln for x in nrm), *p, *q, *r, 0)
    return bytes(out)


def export(repo: Path, sha: str, build: str, branch: str, state: Path, log=print, force=False, renders=None):
    """Export the build at sha. Returns True when it is on the drive (or already was), False to retry later."""
    if not os.path.ismount(VOLUME):
        log(f"export waiting: {VOLUME} not mounted")
        return False
    # the build's files and guide as last committed on its branch (print/ and the guide often follow the build)
    if branch and branch != "?":
        sha = _git(repo, "log", "-1", "--format=%H", f"origin/{branch}", "--", f"{REL}/{build}", GUIDE).strip() or sha
    done = state / "exported.json"
    seen = json.loads(done.read_text()) if done.exists() else {}
    if sha in seen and (DEST / seen[sha]).is_dir() and not force:
        log(f"already exported: {seen[sha]} ({sha[:7]})")
        return True
    minor, sub, prs, issues = version_of(repo, sha, state / "pr_commits.json")
    ver = f"biathlon_stock_v{MAJOR}_{minor}_{sub}"
    DEST.mkdir(exist_ok=True)
    final = DEST / ver
    if final.exists():
        old = json.loads((final / "version.json").read_text()).get("commit", "") if (final / "version.json").exists() else ""
        if old == sha:
            return True
        sup = DEST / "Superseded"
        sup.mkdir(exist_ok=True)
        final.rename(sup / f"{ver}_{old[:7] or time.strftime('%Y%m%d%H%M%S')}")
        log(f"export: {ver} from {old[:7]} moved to Superseded")
    tmp = DEST / f".{ver}.partial"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    files = set(_git(repo, "ls-tree", "-r", "--name-only", sha, f"{REL}/{build}").split())
    oriented = True
    for part, short in PARTS.items():
        tdmf = f"{REL}/{build}/print/{part}.3mf"
        stl = f"{REL}/{build}/{part}.stl"
        name = short
        if tdmf in files:
            data = _git(repo, "show", f"{sha}:{tdmf}", binary=True)
            (tmp / f"{name}.3mf").write_bytes(data)
            try:
                (tmp / f"{name}.stl").write_bytes(_stl_bytes(*_mesh_3mf(data), name))
            except ValueError as e:      # the 3MF is still right; say so rather than ship an open STL
                log(f"export: {e}; {name}.stl left out, use {name}.3mf")
        elif stl in files:
            oriented = False
            (tmp / f"{name}.stl").write_bytes(_git(repo, "show", f"{sha}:{stl}", binary=True))
        step = f"{REL}/{build}/print/{part}.step"       # exact solid in print orientation (Darren card 2026-12-20)
        if step in files:
            (tmp / f"{name}.step").write_bytes(_git(repo, "show", f"{sha}:{step}", binary=True))
    for part, short in PARTS.items():      # print-orientation images (Darren 2026-12-10)
        png = f"{REL}/{build}/print/{part}.png"
        if png in files:
            (tmp / f"{short}_print_orientation.png").write_bytes(_git(repo, "show", f"{sha}:{png}", binary=True))
    for png in renders or ():               # full render of this version, made by main() (render.py --image --all)
        shutil.copy2(png, tmp / f"render_{Path(png).name.removeprefix('stock_')}")
    if f"{REL}/{build}/print/plates.png" in files:
        (tmp / "print_plates.png").write_bytes(_git(repo, "show", f"{sha}:{REL}/{build}/print/plates.png", binary=True))
    orient = f"{REL}/{build}/print/README.md"
    if orient in files:
        (tmp / "print_orientations.md").write_text(_git(repo, "show", f"{sha}:{orient}"))
    try:
        (tmp / "print_guide.md").write_text(_git(repo, "show", f"{sha}:{GUIDE}"))
    except RuntimeError:
        log("export: no PRINT_GUIDE.md in this commit")
    import disclaimer                       # academic-use notice in every drive export folder (Darren 2026-12-13)
    disclaimer.copy_to(tmp, repo / "DISCLAIMER.md")
    (tmp / "version.json").write_text(json.dumps({
        "version": ver, "major": MAJOR, "pr": minor, "issue": sub, "prs_included": prs, "issues_included": issues,
        "commit": sha, "branch": branch, "build": build, "print_oriented": oriented,
        "exported": time.strftime("%Y-%m-%d %H:%M:%S"), "parts": PARTS}, indent=1))
    tmp.rename(final)
    seen[sha] = ver
    done.write_text(json.dumps(seen, indent=1))
    log(f"exported {ver} ({build} @ {sha[:7]}, {branch}) to {final}")
    return True


STATE = Path.home() / "Library" / "Application Support" / "BiathlonStockViewer"     # shared with view.py
REFERENCE_BUILDS = {"oc8"}


def newest_build(repo: Path, ref: str, build: str | None = None):
    """(sha, build) of the newest commit on ref that changed out/<build>/stock_assembly.step (any live build)."""
    pat = f"{REL}/{build or '*'}/stock_assembly.step"
    log = _git(repo, "log", ref, "-30", "--format=@%H", "--name-only", "--", pat)
    for block in log.split("@")[1:]:
        lines = [x for x in block.strip().splitlines() if x]
        builds = [p.split("/")[-2] for p in lines[1:]]
        live = [b for b in builds if b not in REFERENCE_BUILDS]
        if live:
            return lines[0], live[0]
    raise SystemExit(f"no build commit on {ref} for {pat}")


def render_build(repo: Path, sha: str, build: str, work: Path, log=print):
    """Full render (every view) of the build as committed at sha: its part STEPs and beams into work/, then
    render.py --image --all there. Returns the PNG paths."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import render
    (work / "hardware").mkdir(parents=True, exist_ok=True)
    for f in _git(repo, "ls-tree", "-r", "--name-only", sha, f"{REL}/{build}").split():
        rel = f.removeprefix(f"{REL}/{build}/")
        if (rel.endswith(".step") and "/" not in rel and rel.removesuffix(".step") in render.PART_COLORS) or \
                (rel.startswith("hardware/hardware_beams") and rel.endswith(".stl")):
            (work / rel).write_bytes(_git(repo, "show", f"{sha}:{f}", binary=True))
    log(f"rendering {build} @ {sha[:7]}: {', '.join(render.IMAGE_ALL)} (about 2 min)")
    return render.stock_image(work, render.IMAGE_ALL)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", default="origin/main", help="branch to export from (default origin/main: merged design)")
    ap.add_argument("--build", help="build folder under out/ (default: the newest live build on --ref)")
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[3], help="print-design checkout")
    ap.add_argument("--force", action="store_true", help="write it again even if this commit was exported")
    ap.add_argument("--dry-run", action="store_true", help="print the version and commit, write nothing")
    ap.add_argument("--no-render", action="store_true", help="skip the full render (print files only)")
    a = ap.parse_args(argv)
    _git(a.repo, "fetch", "--quiet", "origin")
    sha, build = newest_build(a.repo, a.ref, a.build)
    branch = a.ref.removeprefix("origin/")
    STATE.mkdir(parents=True, exist_ok=True)
    if a.dry_run:
        minor, sub, _, _ = version_of(a.repo, sha, STATE / "pr_commits.json")
        print(f"would export biathlon_stock_v{MAJOR}_{minor}_{sub}: {build} @ {sha[:7]} from {a.ref} to {DEST}")
        return 0
    if not os.path.ismount(VOLUME):
        raise SystemExit(f"{VOLUME} is not mounted: plug in the drive and run this again")
    import tempfile
    with tempfile.TemporaryDirectory() as work:
        renders = None if a.no_render else render_build(a.repo, sha, build, Path(work))
        return 0 if export(a.repo, sha, build, branch, STATE, force=a.force, renders=renders) else 1


if __name__ == "__main__":
    raise SystemExit(main())
