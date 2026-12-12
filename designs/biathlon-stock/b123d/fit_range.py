"""The fit range the stock builder supports: the measurements that shape the stock and the values it will build.

    python3 fit_range.py                    # print the supported range
    python3 fit_range.py FIT.json           # check a fit record (exit 3 when a measurement is outside the range)

The range is the fit app's typical range for each measurement that drives the stock (fit app definitions.js,
`typical`). That is the range the range sweep (sweep.py, branch claude/range-sweep) builds and gates; until the
sweep is merged and passes, it is the supported range by decision (2026-12-12), not a proven one (PROVEN = False).
A record outside it is refused by build_athlete.py (exit 3) with the reason in plain words, so the fit app can say
what to change instead of showing a failed build.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROVEN = False
# id: (name, low, high, unit), the fit app's letters in its own order
RANGE = {
    "G": ("Palm length", 90, 125, "mm"),
    "J": ("Hand breadth", 70, 100, "mm"),
    "M": ("Grip diameter", 30, 48, "mm"),
    "P": ("Cheek-to-eye height", 15, 45, "mm"),
    "AA": ("Length of pull", 290, 380, "mm"),
    "AG": ("Trigger to hand-stop", 300, 480, "mm"),
    "AH": ("Trigger to front harness", 300, 560, "mm"),
    "AI": ("Trigger to rear harness", 100, 380, "mm"),
}


def supported() -> dict:
    """The range as JSON for the builder service (GET /range) and the fit app."""
    return {"proven": PROVEN, "measurements": {k: {"name": n, "min": lo, "max": hi, "unit": u}
                                               for k, (n, lo, hi, u) in RANGE.items()}}


def outside(doc: dict) -> list[str]:
    """Plain-word reasons a fit record is outside the supported range (empty = inside)."""
    msgs = []
    for k, (name, lo, hi, unit) in RANGE.items():
        v = ((doc.get("measurements") or {}).get(k) or {}).get("value")
        if isinstance(v, (int, float)) and not lo <= v <= hi:
            msgs.append(f"{name} is {v:g} {unit}; the stock builder supports {lo} to {hi} {unit}. "
                        f"Check the measurement, or ask for the design to be extended to cover it.")
    return msgs


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps(supported(), indent=1))
        sys.exit(0)
    m = outside(json.loads(Path(sys.argv[1]).read_text()))
    print("\n".join(m) or "inside the supported range")
    sys.exit(3 if m else 0)
