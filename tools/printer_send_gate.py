#!/usr/bin/env python3
"""Claude Code PreToolUse hook: block bambu-printer sends whose startup G-code isn't Bambu's exact one.

RULE (Darren 2026-12-15): the printer's startup steps must be respected; missing them can damage the printer.
Every file sent through the bambu-printer MCP must be a sliced .gcode.3mf that passes `printloop check-gcode`.
Tools that would slice on the printer side, send raw G-code, or start a file already on the printer are
blocked outright, because their startup G-code can't be checked here. Exit 2 blocks the call.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE_TOOLS = {"print_3mf": "three_mf_path", "print_3mf_bambu_network": "three_mf_path",
              "bambu_connect_import_file": "file_path", "upload_file": "file_path"}
BLOCKED = {"start_print", "start_print_job", "upload_gcode", "slice_with_template", "print_collar_charm"}

try:
    event = json.load(sys.stdin)
    tool = event.get("tool_name", "").rsplit("__", 1)[-1]
    args = event.get("tool_input") or {}

    if tool in BLOCKED:
        print(f"Blocked {tool}: its startup G-code can't be checked. Slice with printloop, run "
              "`printloop check-gcode`, and send the .gcode.3mf with print_3mf.", file=sys.stderr)
        sys.exit(2)
    if tool in FILE_TOOLS:
        path = args.get(FILE_TOOLS[tool]) or args.get("three_mf_path") or args.get("file_path") or ""
        if not path.endswith(".gcode.3mf"):
            print(f"Blocked {tool}: '{path}' is not a sliced .gcode.3mf, so its startup G-code can't be checked.",
                  file=sys.stderr)
            sys.exit(2)
        py = ROOT / ".venv" / "bin" / "python"
        proc = subprocess.run([str(py if py.exists() else sys.executable), "-m", "printloop", "check-gcode", path],
                              cwd=ROOT, capture_output=True, text=True)
        if proc.returncode != 0:
            print("Blocked: startup G-code check failed.\n" + proc.stdout + proc.stderr, file=sys.stderr)
            sys.exit(2)
except SystemExit:
    raise
except Exception as exc:  # fail closed: a broken gate must never let a send through
    print(f"Blocked: the printer send gate itself failed ({exc!r}).", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
