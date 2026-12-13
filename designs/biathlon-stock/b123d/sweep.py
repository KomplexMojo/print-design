"""Range sweep: build the stock across the fit app's measurement ranges, both hands, and collect every failure.

    python3 sweep.py --list                       # the cases
    python3 sweep.py --records out/sweep/fits     # write the fit records only
    python3 sweep.py --run [--jobs 2] [CASE ...]  # build + gates (build_athlete.py) into out/sweep/<case>/
    python3 sweep.py --summary                    # out/sweep/SWEEP.md from the finished cases

Every case starts from the reference athlete (exports/oc8, Darren's measurements) and changes the
measurements the fit app asks for (fit app v1.2+: T, G, J, M, P, AA, AG, AH, AI) to the ends of their typical range,
left and right handed. "est-1212" is the 12 Dec test record (LOP 350, cheek 30; estimates, not a real fit). Builds go to out/sweep/ (not
committed). A case passes when build_athlete.py passes: build, invariants, print export, overhang, sliver, clash.
"""

from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "sweep"
OC8 = HERE.parent / "exports" / "oc8" / "params.json"

# The fit app's measurements (fit app v1.2+) and their typical ranges (fit record schema, typical_range)
RANGES = {"G": (90, 125), "J": (70, 100), "M": (30, 48), "P": (15, 45), "AA": (290, 380),
          "AG": (300, 480), "AH": (300, 560), "AI": (100, 380)}


def base_record() -> dict:
    """A fit record holding the reference athlete's measurements (oc8 params.json), left handed, bolt left (a left-hand action)."""
    pj = json.loads(OC8.read_text())["params"]
    meas = {}
    for n, r in pj.items():
        if n.startswith("m_"):
            unit = "deg" if r["expression"].endswith("deg") else "mm"
            meas[n[2:]] = {"value": float(r["expression"].split()[0]), "unit": unit, "status": "measured"}
    return {"schema": {"id": "biathlon-stock-fit", "version": "1.4.0"},
            "client": {"name": None, "club_nation": None},
            "athlete": {"shooting_hand": "L", "aiming_eye": "L", "cross_dominant": False, "stock_handedness": "left"},
            "measurements": meas,
            "cad_parameters": {"handedness": {"value": "left"}, "bolt_side": {"value": "left"}},
            "rifle": {}}


def record(hand: str = "left", **m) -> dict:
    d = base_record()
    d["athlete"]["stock_handedness"] = hand
    d["athlete"]["shooting_hand"] = d["athlete"]["aiming_eye"] = hand[0].upper()
    d["cad_parameters"]["handedness"]["value"] = hand
    d["cad_parameters"]["bolt_side"]["value"] = hand          # the bolt is on the shooting hand's side
    for k, v in m.items():
        d["measurements"].setdefault(k, {"unit": "mm", "status": "measured"})["value"] = float(v)
    return d


def bounds() -> dict[str, tuple[float, float]]:
    """Each measurement's sweep range: the fit app's typical range cut to what this stock design takes
    (fit_range.envelope, the reference athlete's other measurements held)."""
    import fit_range
    env = fit_range.envelope()
    out = {}
    for k, (lo, hi) in RANGES.items():
        e = env.get(k)
        out[k] = (max(lo, e[0]), min(hi, e[1])) if e else (lo, hi)
    return out


def cases(check_range=True) -> dict[str, dict]:
    """The sweep: each measurement's ends alone, the butt corners (LOP x cheek), the forestock corners (hand stop x
    front harness) and a small and a large hand, both hands. Combinations outside the fit range are dropped (the
    builder refuses them in plain words); "refused-*" cases must be refused."""
    B = bounds()
    c = {"est-1212": record("left", AA=350, P=30), "est-1212-rh": record("right", AA=350, P=30)}
    for hand in ("left", "right"):
        h = "lh" if hand == "left" else "rh"
        for k in ("AG", "AH", "AI"):
            lo, hi = B[k]
            c[f"{h}-{k}-{lo:g}"] = record(hand, **{k: lo})
            c[f"{h}-{k}-{hi:g}"] = record(hand, **{k: hi})
        for aa in B["AA"]:
            for p in B["P"]:
                c[f"{h}-AA{aa:g}-P{p:g}"] = record(hand, AA=aa, P=p)
        (ag0, ag1), (ah0, ah1) = B["AG"], B["AH"]
        c[f"{h}-AG{ag0:g}-AH{ah1:g}"] = record(hand, AG=ag0, AH=ah1)
        c[f"{h}-AG{ag1:g}-AH{ah1:g}"] = record(hand, AG=ag1, AH=ah1)
        # the front harness's far end moves with the hand stop (the nose rise starts behind it): test it at three
        # hand stops
        for ag in (B["AG"][0], 355, B["AG"][1]):
            import fit_range
            ah = fit_range.ok_range(record(hand, AG=ag), "AH")
            if ah:
                c[f"{h}-AG{ag:g}-AH{ah[1]:g}"] = record(hand, AG=ag, AH=ah[1])
        c[f"{h}-hand-small"] = record(hand, G=B["G"][0], J=B["J"][0], M=B["M"][0])
        c[f"{h}-hand-large"] = record(hand, G=B["G"][1], J=B["J"][1], M=B["M"][1])
    if check_range:
        import tempfile
        import fit_range
        keep = {}
        for k, d in c.items():
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump(d, f)
            if not fit_range.problems(Path(f.name)):
                keep[k] = d
            Path(f.name).unlink()
        c = keep
    c["refused-AA290"] = record("left", AA=290)
    c["refused-AG480"] = record("left", AG=480)
    c["refused-AG355-AH430"] = record("left", AA=355, AG=355, AH=430)   # Mac app test 2026-12-13: boss on the side round
    return c


def run_case(name: str, doc: dict) -> dict:
    fits = OUT / "fits"
    fits.mkdir(parents=True, exist_ok=True)
    f = fits / f"{name}.json"
    f.write_text(json.dumps(doc, indent=1))
    root = OUT / name
    r = subprocess.run([sys.executable, HERE / "build_athlete.py", f, "--out-root", root, "--no-view"],
                       cwd=HERE, capture_output=True, text=True)
    (OUT / f"{name}.log").write_text(r.stdout + r.stderr)
    ok = r.returncode == 3 if name.startswith("refused-") else r.returncode == 0
    print(f"{name}: {'PASS' if ok else 'FAIL'}", flush=True)
    return {"case": name, "ok": ok}


def summary() -> str:
    L = ["# Range sweep", "", "| Case | Result | Problems |", "|---|---|---|"]
    for name in cases():
        log = OUT / f"{name}.log"
        if name.startswith("refused-"):
            if not log.exists():
                L.append(f"| {name} | not run | |")
                continue
            lines = [l for l in log.read_text().splitlines() if "outside what this stock takes" in l]
            L.append(f"| {name} | {'PASS' if lines else 'FAIL'} | {'<br>'.join(lines) or 'not refused'} |")
            continue
        st = next((OUT / name).glob("*/status.json"), None) if (OUT / name).exists() else None
        if not st:
            L.append(f"| {name} | not run | |")
            continue
        s = json.loads(st.read_text())
        L.append(f"| {name} | {'PASS' if s.get('ok') else 'FAIL'} | {'<br>'.join(s.get('problems', []))} |")
    text = "\n".join(L) + "\n"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "SWEEP.md").write_text(text)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--records", type=Path)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args(argv)
    cs = cases()
    pick = {k: v for k, v in cs.items() if not a.case or k in a.case}
    if a.list:
        print("\n".join(pick))
    if a.records:
        a.records.mkdir(parents=True, exist_ok=True)
        for k, v in pick.items():
            (a.records / f"{k}.json").write_text(json.dumps(v, indent=1))
    if a.run:
        with ThreadPoolExecutor(a.jobs) as ex:
            res = list(ex.map(lambda kv: run_case(*kv), pick.items()))
        print(f"{sum(r['ok'] for r in res)} / {len(res)} pass")
    if a.summary or a.run:
        print(summary())
    return 0


if __name__ == "__main__":
    sys.exit(main())
