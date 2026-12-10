"""Option B runner (not part of the build): run the build, export and render into the ACTIVE document with stdout in
a log file. Fusion MCP: exec this file's text after setting STEPS / env."""
import contextlib, importlib.util, io, os, sys, traceback

HERE = "/Users/darren/Documents/GitHub/print-design/.claude/worktrees/option-b/designs/biathlon-stock/fusion"


def call(name, log):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    with open(log, "a") as f, contextlib.redirect_stdout(f):
        print(f"==== {name}", flush=True)
        try:
            m.run("")
        except Exception:
            traceback.print_exc(file=f)
            raise
