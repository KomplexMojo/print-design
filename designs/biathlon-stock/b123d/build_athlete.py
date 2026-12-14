"""Stock builder: one command from a fit record to the stock in the viewer and its print files.

    .venv/bin/python designs/biathlon-stock/b123d/build_athlete.py ~/Downloads/biathlon-fit-<athlete>-<date>.json

What it does, in order (about 4 to 8 minutes on the Mac):
  1. reads the fit record (fit app, schema biathlon-stock-fit 1.x): measurements, block, butt, sling, mag side,
     name and club (stock_params_eval.from_fit / fit_choices / fit_marking), and works out the stock's serial
  2. builds every part into <out-root>/<serial>/ (stock.py --fit; out-root defaults to out/athletes). The serial is
     a hash of every parameter, the name, the club and the design revision, so the same record always lands in the
     same folder; an existing, complete folder is reused unless --force
  3. runs the design invariants, the print export (3MF + STL per part in print orientation, plate images), the
     overhang, sliver and clash gates and the thin-spot review
  4. writes BUILD.md in that folder: the athlete, the choices and where each came from, every check with PASS or
     FAIL, and each failure in plain words; status.json carries the same for the builder service and the fit app
  5. shows the build in the viewer (http://127.0.0.1:3939/viewer; pinned there when the viewer service runs, until
     a newer committed design build or `view.py --unpin`) and opens the print folder in Finder

Before step 2 the record is checked against the design's fit range (fit_range.py): a measurement outside what the
locked layout takes stops it there, with the measurement, the range that works and why (exit 3, nothing built).
Exit code 0 only when every check passes. A failing build is still shown, so you can see what is wrong.
Athlete builds stay local (out/athletes/ is not committed); the committed design builds (out/b1) are unchanged.
builder_service.py runs this for the fit app's "Build my stock" button.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import disclaimer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

ATHLETES = HERE / "out" / "athletes"
REVISION = "r68" if __import__("design_params").OPTION_D else "r66"         # design revision written into the serial (stock.py --revision)
PY = sys.executable
STEPS = ("build", "invariants", "print_export", "weight", "overhangs", "slivers", "clashes", "thin_spots")
WEIGHT = {"build": 50, "invariants": 5, "print_export": 8, "weight": 1, "overhangs": 7, "slivers": 12, "clashes": 8, "thin_spots": 10}


def plan(fit: Path, revision: str):
    """Everything known before the build: parameters, choices, marking, serial, fit warnings."""
    import stock
    import stock_params_eval as E
    doc = E.SP.load_fit(fit)
    p = E.from_fit(fit)
    name, club = E.fit_marking(doc)
    res = E.SP.resolve(doc, E.SP.printer_fits(E.REPO))
    return {"name": name, "club": club, "choices": E.fit_choices(doc),
            "serial": stock.serial(p, name, club, revision), "warnings": res.warnings,
            "fitted": {n: round(p[n], 1) for n in ("lop", "cheek_to_eye", "handstop_position",
                                                     "harness_front_position", "harness_rear_position",
                                                     "grip_circumference", "prone_hand_length")},
            "sides": {n: int(p[n]) for n in ("face_side", "bolt_dir", "mag_side")}}


class Status:
    """status.json: what the builder service and the fit app show while a build runs and after it."""

    def __init__(self, path: Path | None, **head):
        self.path, self.d = path, {"state": "running", "step": None, "progress": 0, "steps": [], **head}

    def put(self, **kw):
        self.d.update(kw)
        done = sum(WEIGHT[s["step"]] for s in self.d["steps"])
        self.d["progress"] = round(100 * done / sum(WEIGHT.values()))
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.d, indent=1))
            tmp.replace(self.path)


def run(step: str, cmd: list, cwd: Path, log: Path, st: Status) -> dict:
    """Run one step, keep its output in logs/, report pass or fail and how long it took."""
    t = time.time()
    print(f"  {step} ...", flush=True)
    st.put(step=step)
    with log.open("w") as f:
        r = subprocess.run([str(c) for c in cmd], cwd=cwd, stdout=f, stderr=subprocess.STDOUT)
    dt = round(time.time() - t)
    print(f"  {step}: {'pass' if r.returncode == 0 else 'FAIL'} ({dt} s)", flush=True)
    res = {"step": step, "ok": r.returncode == 0, "seconds": dt, "log": f"logs/{log.name}"}
    st.d["steps"].append(res)
    st.put()
    return res


# ------------------------------------------------------------------------------------------- failures in plain words

def _rows(path: Path):
    if not path.exists():
        return []
    return [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in path.read_text().splitlines()
            if ln.startswith("|") and not ln.startswith("|---")]


PART = {"main_body": "main body", "forestock": "forestock", "rear_stock": "rear stock", "hand_stop": "hand stop",
        "grip_guard": "grip guard", "standing_block": "standing block", "bungee_clamp": "bungee clamp",
        "bolt_caps": "bolt caps"}


def plain_failures(out: Path, steps: list[dict]) -> list[str]:
    """One plain sentence per thing that failed, worst first, for BUILD.md, status.json and the fit app."""
    failed = {s["step"] for s in steps if not s["ok"]}
    msgs = []
    if "invariants" in failed:
        for r in _rows(out / "invariants.md"):
            if len(r) >= 4 and r[0] == "FAIL":
                msgs.append(f"Design check '{r[1]}' fails: {r[3]}. (Rule: {r[2].rstrip('.')}.)")
    if "clashes" in failed:
        for r in _rows(out / "clashes.md"):
            if len(r) >= 6 and r[0] != "check" and not r[5].lower().startswith("ok"):
                msgs.append(f"Clash: {r[1]} and {r[2]} overlap by {r[3]} mm³ ({r[0]}, at X / Y / Z {r[4]}).")
    if "overhangs" in failed:
        new = [r for r in _rows(out / "overhangs.md") if len(r) >= 5 and "NEW" in r[4]]
        for part in dict.fromkeys(r[0] for r in new):
            rs = sorted((r for r in new if r[0] == part), key=lambda r: -float(r[2]))
            msgs.append(f"The {PART.get(part, part)} has {len(rs)} new area{'s' if len(rs) > 1 else ''} flatter than "
                        f"45 deg that would need support (largest {rs[0][2]} cm² at X / Y / Z {rs[0][3]}).")
    if "slivers" in failed:
        new = [r for r in _rows(out / "slivers.md") if len(r) >= 5 and "NEW" in r[4]]
        for part in dict.fromkeys(r[0] for r in new):
            rs = [r for r in new if r[0] == part]
            msgs.append(f"The {PART.get(part, part)} has {len(rs)} new thin wall{'s' if len(rs) > 1 else ''} under "
                        f"0.8 mm (first at X / Y / Z {rs[0][3]}, {rs[0][2]} mm thick).")
    for s in steps:
        if not s["ok"] and s["step"] in ("print_export", "thin_spots", "weight"):
            msgs.append(f"The {s['step'].replace('_', ' ')} step crashed; see {s['log']}.")
    if failed - {"thin_spots", "weight"} and not msgs:
        msgs.append("A check failed; see BUILD.md and the logs for details.")
    return msgs


def weight_summary(out: Path) -> dict:
    """weight.json in brief for status.json and the fit app (weight_estimate.summary); advisory, never blocks."""
    import weight_estimate
    f = out / "weight.json"
    if not f.exists():
        return {"ran": False, "estimate": True, "error": "The weight estimate did not run; see logs/weight.log."}
    return weight_estimate.summary(json.loads(f.read_text()))


# ----------------------------------------------------------------------------------------------------- BUILD.md

SIDE = {1: "right", -1: "left"}
LABELS = {"standing_block_type": ("Standing block", {1: "slab", 2: "palm saddle"}),
          "butt_type": ("Butt", {1: "skeleton", 2: "swept fork"}),
          "sling_type": ("Sling", {1: "Larsen", 2: "Anschütz"}),
          "mag_side": ("Spare mags", SIDE)}
WHAT = {"invariants": "design invariants (action and barrel fit, IBU limits, joints)",
        "print_export": "print files (3MF + STL per part in print orientation)",
        "overhangs": "overhang gate (no new face flatter than 45 deg in print orientation)",
        "slivers": "sliver gate (no new wall under 0.8 mm forming a blade)",
        "clashes": "clash gate (keep-solid zones solid, nothing in the action's envelope, no overlapping bodies)",
        "thin_spots": "thin-spot review markers for the viewer",
        "weight": "weight and balance estimate (weight.md; advisory)"}


def choices_table(pl: dict) -> list[dict]:
    hand = "left" if pl["sides"]["face_side"] > 0 else "right"
    rows = [{"choice": "Handedness", "value": hand, "from": "fit record"},
            {"choice": "Bolt side", "value": SIDE[pl["sides"]["bolt_dir"]], "from": "fit record"}]
    for k, (v, src) in pl["choices"].items():
        label, names = LABELS[k]
        v = pl["sides"]["mag_side"] if k == "mag_side" else v
        rows.append({"choice": label, "value": names.get(v, str(v)), "from": src})
    return rows


def write_report(out: Path, fit_name: str, pl: dict, build: dict, steps: list[dict], msgs: list[str], ok: bool):
    L = [f"# Stock build {pl['serial']}", "", disclaimer.BANNER, "",
         f"**{'All checks pass' if ok else 'Checks FAILED, do not print'}.** "
         f"Athlete {pl['name'] or '(no name)'}, {pl['club'] or '(no club)'}. Built {time.strftime('%Y-%m-%d %H:%M')} "
         f"from `{fit_name}`, design {REVISION}.", ""]
    if msgs:
        L += ["## What failed", ""] + [f"- {m}" for m in msgs] + [""]
    L += ["## Fitted to the athlete", "", "| Parameter | mm |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in pl["fitted"].items()]
    L += ["", "## Choices", "", "| Choice | Value | From |", "|---|---|---|"]
    L += [f"| {c['choice']} | {c['value']} | {c['from']} |" for c in choices_table(pl)]
    L += ["", "## Checks", "", "| Check | Result | Time |", "|---|---|---|"]
    if build:
        bad = [n for n, r in build.get("parts", {}).items() if not r.get("valid")]
        L.append(f"| build: every part a valid closed solid | {'PASS' if not bad else 'FAIL: ' + ', '.join(bad)} "
                 f"| {round(build.get('seconds', 0))} s |")
    for s in steps:
        if s["step"] != "build":
            L.append(f"| {WHAT.get(s['step'], s['step'])} | {'PASS' if s['ok'] else 'FAIL'} | {s['seconds']} s |")
    wj = out / "weight.json"
    if wj.exists():
        w = json.loads(wj.read_text())["profiles"]
        L += ["", "## Weight and balance (estimate, `weight.md`)", "",
              "| Profile | Stock | Rifle without mags (IBU min 3.5 kg) | Ready to shoot | Balance X |", "|---|---|---|---|---|"]
        L += [f"| {p['label']} | {p['stock_g']} g | {p['rifle_no_mags_g']} g, {'ok' if p['ibu_ok'] else 'UNDER'} "
              f"| {p['rifle_ready_g']} g | {p['rifle_cg'][0]:.0f} mm (factory 140) |" for p in w.values()]
    if pl["warnings"]:
        L += ["", "## Fit record warnings", "",
              "Values the record did not give; the locked design value is used for these (most are not fitted).", ""]
        L += [f"- {w}" for w in pl["warnings"]]
    L += ["", "## Files", "", "- `print/`: 3MF and STL per part in print orientation on the H2S plate, plate images, "
          "`print/README.md`. Open the 3MF in Bambu Studio, do not auto-orient.",
          "- `stock_assembly.step`: the whole stock with hardware (viewer, Fusion).",
          "- `fit.json`: the fit record this was built from. `review/thin_spots.*`: thin-spot markers.",
          "- `weight.md` / `weight.json`: weight and balance estimate (printed parts, hardware, rifle).",
          "- Reports: `invariants.md`, `overhangs.md`, `slivers.md`, `clashes.md`; step output in `logs/`.", ""]
    (out / "BUILD.md").write_text("\n".join(L))


# --------------------------------------------------------------------------------------------------------- viewer

def show(out: Path):
    """Pin the build on the viewer service if it runs, else show it once in a local viewer."""
    import view
    if view.PLIST.exists() and view.viewer_up(view.PORT):
        subprocess.run([PY, HERE / "view.py", "--pin", out], cwd=HERE)
        webbrowser.open(f"http://127.0.0.1:{view.PORT}/viewer")
    else:
        subprocess.run([PY, HERE / "view.py", out], cwd=HERE)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fit", type=Path, help="fit record JSON exported by the fit app")
    ap.add_argument("--out-root", type=Path, default=ATHLETES, help="folder for athlete builds (default out/athletes)")
    ap.add_argument("--status", type=Path, help="also write the live status JSON here (builder service)")
    ap.add_argument("--force", action="store_true", help="rebuild even if this serial's folder is complete")
    ap.add_argument("--no-view", action="store_true", help="do not show the viewer or open Finder")
    ap.add_argument("--revision", default=REVISION)
    a = ap.parse_args(argv)
    fit = a.fit.expanduser().resolve()
    t0 = time.time()
    st = Status(a.status)
    try:
        pl = plan(fit, a.revision)
    except Exception as e:                    # not a fit record, wrong schema, unknown block / butt / sling
        st.put(state="failed", ok=False, problems=[f"The fit record could not be read: {e}"])
        print(f"fit record not usable: {e}")
        return 2
    import fit_range
    out_of_range = fit_range.problems(fit)
    if out_of_range:                          # outside what the locked layout takes: say so before a long build
        msgs = out_of_range
        st.put(state="failed", ok=False, problems=msgs, serial=pl["serial"], fitted=pl["fitted"])
        print("CHECKS FAILED: the measurements are outside what this stock design takes (nothing built)")
        for m in msgs:
            print("  -", m)
        return 3
    out = (a.out_root.expanduser() / pl["serial"]).resolve()
    head = {"serial": pl["serial"], "athlete": pl["name"], "club": pl["club"], "folder": str(out),
            "choices": choices_table(pl), "fitted": pl["fitted"], "warnings": pl["warnings"]}
    st.d.update(head)
    st.put()
    print(f"{pl['name'] or 'athlete'} ({pl['club']}): serial {pl['serial']} -> {out}", flush=True)
    logs = out / "logs"
    if (out / "status.json").exists() and (out / "build_report.json").exists() and not a.force:
        print("  already built (same serial = same stock); --force to rebuild", flush=True)
        prev = json.loads((out / "status.json").read_text())
        st.d.update(prev, reused=True)
        if not (prev.get("weight") or {}).get("ran"):         # built before the weight estimate existed
            subprocess.run([PY, HERE / "weight_estimate.py", out], cwd=HERE, capture_output=True)
            st.d["weight"] = weight_summary(out)
            (out / "status.json").write_text(json.dumps(st.d, indent=1))
        st.put()
        ok = prev.get("ok", False)
    else:
        if out.exists():
            shutil.rmtree(out)
        logs.mkdir(parents=True)
        shutil.copy2(fit, out / "fit.json")
        b = run("build", [PY, HERE / "stock.py", "--fit", fit, "--out", out, "--revision", a.revision],
                HERE, logs / "build.log", st)
        if not b["ok"]:
            tail = (logs / "build.log").read_text().strip().splitlines()[-1:]
            msg = f"The build itself failed: {' '.join(tail)}"
            (out / "BUILD.md").write_text(f"# Stock build {pl['serial']}\n\n{disclaimer.BANNER}\n\n**{msg}**\n\nFull log: `logs/build.log`.\n")
            st.put(state="failed", ok=False, step=None, problems=[msg])
            (out / "status.json").write_text(json.dumps(st.d, indent=1))
            print(f"{msg}\nsee {logs / 'build.log'}")
            return 2
        steps = [b,
                 run("invariants", [PY, HERE / "invariants.py", "--export", out, "--report", out / "invariants.md"],
                     HERE, logs / "invariants.log", st),
                 run("print_export", [PY, HERE / "print_export.py", out], HERE, logs / "print_export.log", st),
                 run("weight", [PY, HERE / "weight_estimate.py", out], HERE, logs / "weight.log", st),
                 run("overhangs", [PY, HERE / "overhang_check.py", out, "--report", out / "overhangs.md"],
                     HERE, logs / "overhangs.log", st),
                 run("slivers", [PY, HERE / "sliver_check.py", out, "--report", out / "slivers.md"],
                     HERE, logs / "slivers.log", st),
                 run("clashes", [PY, HERE / "clash_check.py", out, "--report", out / "clashes.md"],
                     HERE, logs / "clashes.log", st),
                 run("thin_spots", [PY, HERE / "sliver_review.py", out], HERE, logs / "thin_spots.log", st)]
        build = json.loads((out / "build_report.json").read_text())
        ok = all(s["ok"] for s in steps if s["step"] != "weight") and all(r.get("valid") for r in build.get("parts", {}).values())
        msgs = plain_failures(out, steps)
        write_report(out, fit.name, pl, build, steps, msgs, ok)
        st.d["weight"] = weight_summary(out)
        st.put(state="done", ok=ok, step=None, problems=msgs, seconds=round(time.time() - t0))
        (out / "status.json").write_text(json.dumps(st.d, indent=1))
    print(f"{'ALL CHECKS PASS' if ok else 'CHECKS FAILED'}: {out / 'BUILD.md'} ({round(time.time() - t0)} s)")
    for m in st.d.get("problems", []):
        print("  -", m)
    if not a.no_view:
        show(out)
        subprocess.run(["open", out / "print"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
