"""Parameter source for the build123d main body: the SAME rows the Fusion build writes, evaluated outside Fusion.

Pipeline (mirrors fusion_load_params.py + fusion_build_demo.py, read-only, nothing here is copied):
  1. fusion/stock_params.py REGISTRY + the action preset (ACTIONS) + printer fits (printer/h2s.yaml)
  2. fit inputs: m_* / r_* measurements and the side switches, from a fit record JSON, or from an export's
     params.json (the athlete that export was built for)
  3. fusion/stock_build/params.py DEMO_PARAMS (option C rows included) override, exactly as the Fusion build does

Expressions are evaluated with Fusion's rules: lengths in mm, angles in radians ("7 deg" -> 0.122), sin/cos/tan take
radians, atan returns radians, ^ is power. Every value can be checked against the params.json that Fusion wrote
(check_against()).
"""

from __future__ import annotations

import importlib.util
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STOCK = HERE.parent
FUSION = STOCK / "fusion"
REPO = STOCK.parent.parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod          # dataclasses look the module up while the class body runs
    spec.loader.exec_module(mod)
    return mod


SP = _load("b123d_stock_params", FUSION / "stock_params.py")
BP = _load("b123d_build_params", FUSION / "stock_build" / "params.py")

_NUM_UNIT = re.compile(r"(\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*(mm|cm|deg|rad|kg)\b")
_SCALE = {"mm": 1.0, "cm": 10.0, "deg": math.pi / 180, "rad": 1.0, "kg": 1.0}
_NAME = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
_FUNCS = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "atan": math.atan, "asin": math.asin,
          "acos": math.acos, "sqrt": math.sqrt, "abs": abs, "min": min, "max": max, "floor": math.floor,
          "ceil": math.ceil, "round": round, "exp": math.exp, "ln": math.log, "log": math.log10}


def _py(expr: str) -> str:
    s = _NUM_UNIT.sub(lambda m: f"({m.group(1)}*{_SCALE[m.group(2)]!r})", expr)
    return s.replace("^", "**")


def names_in(expr: str) -> set[str]:
    return {n for n in _NAME.findall(_NUM_UNIT.sub("0", expr)) if n not in _FUNCS and n not in ("PI", "E")}


class Params:
    """name -> (unit, expression); values evaluated lazily, attribute or item access: p.body_width, p["cradle_w"]."""

    def __init__(self, rows: dict[str, tuple[str, str]], fallback: dict[str, str] | None = None):
        self.rows = rows
        self.fallback = fallback or {}
        self._v: dict[str, float] = {}

    def ev(self, expr: str) -> float:
        env = {"PI": math.pi, "E": math.e, **_FUNCS}
        for n in names_in(expr):
            env[n] = self[n]
        return float(eval(_py(expr), {"__builtins__": {}}, env))

    def __getitem__(self, name: str) -> float:
        if name not in self._v:
            if name not in self.rows:
                raise KeyError(f"no parameter {name}")
            self._v[name] = math.nan          # cycle guard
            unit, expr = self.rows[name]
            try:
                self._v[name] = self.ev(expr)
            except KeyError:
                if name not in self.fallback:
                    raise
                self._v[name] = self.ev(self.fallback[name])   # registry: a missing m_* falls back to the estimate
        return self._v[name]

    def __getattr__(self, name):
        if name.startswith("_") or name in ("rows", "fallback"):
            raise AttributeError(name)
        return self[name]

    def override(self, **exprs):
        """Copy with some rows replaced (expressions as strings, numbers as mm)."""
        rows = dict(self.rows)
        for k, v in exprs.items():
            rows[k] = (rows.get(k, ("mm",))[0], v if isinstance(v, str) else f"{v} mm")
        return Params(rows, self.fallback)

    def check_against(self, params_json: Path, tol=6e-4):
        """(name, ours, fusion's, our expression, fusion's expression) for every value that differs."""
        pj = json.loads(Path(params_json).read_text())["params"]
        out = []
        for n, r in pj.items():
            if n not in self.rows:
                out.append((n, None, r["value_mm"], None, r["expression"]))
                continue
            v = self[n]
            if not math.isclose(v, r["value_mm"], abs_tol=tol, rel_tol=1e-9):
                out.append((n, v, r["value_mm"], self.rows[n][1], r["expression"]))
        return out


def _registry_rows(inputs: dict[str, tuple[str, str]], action_key: str) -> tuple[dict, dict]:
    rows, fallback = dict(inputs), {}
    action = SP.ACTIONS[action_key]
    preset = {**action["values"], "action_type": str(action["code"]), "action_family": str(action["family"])}
    fits = SP.printer_fits(REPO)
    for p in SP.REGISTRY:
        if p.name in inputs:            # switches (face_side, bolt_dir, sling_type) from the fit record
            continue
        if p.name in preset and not p.expr:
            rows[p.name] = (p.unit, preset[p.name])
        elif p.group == "fits" and p.name in fits:
            rows[p.name] = (p.unit, f"{fits[p.name]} {p.unit}".strip())
        elif p.expr:
            rows[p.name] = (p.unit, p.expr)
            fallback[p.name] = p.default
        else:
            rows[p.name] = (p.unit, p.default)
    return rows, fallback


def _overlay_demo(rows: dict):
    for name, unit, expr, _comment in BP.DEMO_PARAMS:
        rows[name] = (unit, expr)


def from_export(export_dir: Path) -> Params:
    """Fit inputs (m_*, r_*, side switches) of the athlete an export was built for; everything else from the source."""
    pj = json.loads((Path(export_dir) / "params.json").read_text())["params"]
    keep = {n: (r["unit"], r["expression"]) for n, r in pj.items()
            if n.startswith(("m_", "r_")) or n in ("face_side", "bolt_dir", "sling_type")}
    rows, fb = _registry_rows(keep, SP.DEFAULT_ACTION)
    _overlay_demo(rows)
    return Params(rows, fb)


def from_fit(fit_json: Path) -> Params:
    """A fit record from the fit app (schema biathlon-stock-fit v1), resolved by stock_params.resolve()."""
    doc = SP.load_fit(fit_json)
    res = SP.resolve(doc, SP.printer_fits(REPO))
    rows = {r.name: (r.unit, r.expression) for r in res.rows}
    _overlay_demo(rows)
    return Params(rows)


if __name__ == "__main__":
    import sys
    exp = Path(sys.argv[1]) if len(sys.argv) > 1 else STOCK / "exports" / "oc8"
    p = from_export(exp)
    bad = p.check_against(exp / "params.json")
    print(f"{len(p.rows)} rows; {len(bad)} differ from {exp.name}/params.json")
    for b in bad:
        print("  ", b)


def marking_inputs():
    """(athlete name, club) for the marking: params.MARKING (a value there overrides the fit record, as in Fusion)."""
    return BP.MARKING.get("athlete_name", "").strip(), BP.MARKING.get("athlete_club", "").strip()
