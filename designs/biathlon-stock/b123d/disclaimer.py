"""Academic-use disclaimer that travels with every export (Darren 2026-12-13: "Layered, with a must-tick").

The full text is DISCLAIMER.md at the repository root. BANNER is the short form put at the top of every generated
README, BUILD.md and export folder; copy_to() drops the full DISCLAIMER.md next to the files.
"""
from __future__ import annotations

import shutil
from pathlib import Path

FULL = Path(__file__).resolve().parents[3] / "DISCLAIMER.md"

BANNER = ("> **Academic use only. Any real use is at your own risk.** This stock design has not been tested, certified "
          "or approved for use on a real rifle. A printed stock can crack, break or come loose, which could injure "
          "people and damage an action and barrel worth around US$6,000. No warranty of any kind, no liability, not "
          "legal advice. Read DISCLAIMER.md before printing, fitting or shooting.")


def copy_to(folder: Path, full: Path = FULL) -> Path:
    """Write DISCLAIMER.md into folder: the repository's full text, or the banner if that file is missing."""
    dest = Path(folder) / "DISCLAIMER.md"
    if full.exists():
        shutil.copy2(full, dest)
    else:
        dest.write_text("# Disclaimer: academic use only, at your own risk\n\n" + BANNER + "\n")
    return dest
