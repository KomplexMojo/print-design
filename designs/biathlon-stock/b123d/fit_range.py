"""Fit range: does this stock design take an athlete's measurements, before spending minutes on a build?

The design's layout is locked (Option C beams, forestock length, rear joint, butt plate and hooks), so only part of
the fit app's measurement range fits it. The parameter table already says where: the chk_* rows (margins in mm,
negative = broken), many marked USER-FITTED RANGE. A record passes when every chk_* row that the reference athlete
(exports/oc8) passes is still >= 0. For each failing row the measurements it depends on are named, with the range
of each that would pass, the other measurements held (range sweep, 2026-12-12).

    python3 fit_range.py FIT.json          # plain-word problems, exit 1 if any
    python3 fit_range.py --envelope        # each fit-app measurement's range at the reference athlete
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import stock_params_eval as E  # noqa: E402

REF = HERE.parent / "exports" / "oc8"
NAMES = {"G": "palm length", "J": "hand breadth", "M": "grip diameter", "P": "cheek-to-eye height",
         "AA": "length of pull", "AG": "trigger to hand stop", "AH": "trigger to front harness",
         "AI": "trigger to rear harness"}
SCAN = {"G": (40, 180), "J": (40, 140), "M": (15, 90), "P": (0, 90), "AA": (250, 450), "AG": (250, 600),
        "AH": (250, 700), "AI": (30, 500)}


def _value(p, n):
    try:
        return p[n]
    except Exception:            # a sqrt of a negative or similar: as broken as a negative margin
        return float("nan")


_GATED = None


def gated() -> list[str]:
    """The chk_* rows the reference athlete passes: the ones a record must pass too."""
    global _GATED
    if _GATED is None:
        p = E.from_export(REF)
        _GATED = [n for n in p.rows if n.startswith("chk_") and _value(p, n) >= -1e-6]
    return _GATED


def broken(p) -> dict[str, float]:
    return {n: _value(p, n) for n in gated() if n in p.rows and not _value(p, n) >= -1e-6}


def letters(p, name, seen=None) -> set[str]:
    """Measurement letters (m_*) a row depends on, through every row it uses."""
    seen = set() if seen is None else seen
    if name in seen or name not in p.rows:
        return set()
    seen.add(name)
    out = {name[2:]} if name.startswith("m_") else set()
    for n in E.names_in(p.rows[name][1]):
        out |= letters(p, n, seen)
    return out


def _params(doc):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(doc, f)
    try:
        return E.from_fit(Path(f.name))
    finally:
        Path(f.name).unlink()


def ok_range(doc, letter, rows=None):
    """(lo, hi) of the letter's values (1 mm steps, the others held) that keep the given chk rows (or all) >= 0,
    in the stretch around the record's own value or the reference's; None if no value passes."""
    lo0, hi0 = SCAN.get(letter, (0, 600))

    def good(v):
        d = json.loads(json.dumps(doc))
        d.setdefault("measurements", {}).setdefault(letter, {"unit": "mm", "status": "measured"})["value"] = float(v)
        b = broken(_params(d))
        return not (set(b) & set(rows)) if rows else not b
    coarse = [v for v in range(lo0, hi0 + 1, 5) if good(v)]
    if not coarse:
        return None
    lo, hi = min(coarse), max(coarse)
    while lo - 1 >= lo0 and good(lo - 1):
        lo -= 1
    while hi + 1 <= hi0 and good(hi + 1):
        hi += 1
    return lo, hi


def problems(fit: Path) -> list[str]:
    """One plain sentence per measurement that is outside what this stock takes. A failing row is put on each
    measurement it depends on whose own range (the rows that depend on it, the others held) the value is outside."""
    doc = E.SP.load_fit(fit)
    p = E.from_fit(fit)
    bad = broken(p)
    if not bad:
        return []
    import design_params as BP
    notes = {r[0]: r[3] for r in BP.DEMO_PARAMS}
    notes.update({q.name: q.note for q in E.SP.REGISTRY})
    word = lambda n: notes.get(n, n).split("] ", 1)[-1].replace("USER-FITTED RANGE: ", "").replace("option C, ", "")
    word2 = lambda n: re.sub(r"^(r\d+|D\d+|#\d+)[:,]? ", "", word(n)).rstrip(".")
    deps = {n: letters(p, n) & set(NAMES) for n in gated() if n in p.rows}
    out, placed, found = [], set(), []
    for L in NAMES:
        mine = [n for n in bad if L in deps.get(n, ())]
        if not mine or f"m_{L}" not in p.rows:
            continue
        rng = ok_range(doc, L, [n for n, d in deps.items() if L in d])
        have = p[f"m_{L}"]
        if rng and rng[0] <= have <= rng[1]:
            continue                                       # this measurement is fine; another one is the cause
        found.append((L, have, rng, mine))
    if any(f[2] for f in found):
        found = [f for f in found if f[2]]           # a measurement no value of which helps is not the cause
    if len(found) > 1:                               # a measurement that is fine once the others are in range
        def clamp(skip):
            d = json.loads(json.dumps(doc))
            for L2, v2, r2, _ in found:
                if L2 != skip and r2:
                    d["measurements"][L2]["value"] = float(min(max(v2, r2[0]), r2[1]))
            return d
        import sweep
        keep = []
        for f in found:                              # dropped only if also inside the reference athlete's range
            ref = ok_range(sweep.base_record(), f[0])
            r = ok_range(clamp(f[0]), f[0], [n for n, d in deps.items() if f[0] in d])
            if not (ref and ref[0] <= f[1] <= ref[1] and r and r[0] <= f[1] <= r[1]):
                keep.append(f)
        found = keep or found
    for L, have, rng, mine in found:
        placed |= set(mine)
        span = f"{rng[0]} to {rng[1]} mm with the other measurements as given" if rng else "no value works with the other measurements as given"
        why = "; ".join(dict.fromkeys(word2(n) for n in mine))
        out.append(f"{L} {NAMES[L]} {have:g} mm is outside what this stock takes ({span}). Limits: {why}.")
    rest = [n for n in bad if n not in placed]
    if rest:
        out.append("This stock design cannot be built for this combination of measurements: "
                   + "; ".join(dict.fromkeys(word2(n) for n in rest)) + ".")
    return out


def envelope() -> dict[str, tuple[int, int] | None]:
    import sweep
    doc = sweep.base_record()
    return {L: ok_range(doc, L) for L in NAMES}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--envelope":
        env = envelope()
        for L, r in env.items():
            print(f"{L:>2} {NAMES[L]:<26} {r[0]:>4} to {r[1]:<4} mm" if r else f"{L:>2} {NAMES[L]:<26} none")
        return 0
    msgs = problems(Path(argv[0]))
    print("\n".join(msgs) if msgs else "in range")
    return 1 if msgs else 0


if __name__ == "__main__":
    sys.exit(main())
