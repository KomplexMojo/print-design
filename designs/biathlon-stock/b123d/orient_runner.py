"""Asks the third-party print-orientation tool how one part's layers hold, load case by load case. Started by orient_check.py in
a process of its own, because the tool's modules have everyday names (mesh, loads, judge ...).

    python3 orient_runner.py TOOL_DIR job.json answer.npz

job.json: {"stl": path, "voxel": mm or null, "ups": [[x, y, z], ...], "cases": {name: {"hold": [points], "pull": [points],
"force": [N, N, N], "at": point or missing}}}. The answer holds, for every direction asked for and every one the tool tries: the support
(cm3) and whether the part stands; per case the pull on the worst layer (MPa) and the triangles the tool took as held and loaded.
"""

import json
import sys

import numpy as np


def main(tool, job, answer):
    sys.path.insert(0, tool)
    from judge import Bench, Layers, lie
    from loads import Load
    from mesh import Mesh, PartError, read_stl
    from orient import DOUBT, THIN, stressed
    from voxels import Voxels

    job = json.loads(open(job).read())
    try:
        mesh = Mesh(read_stl(job["stl"]))
        grid = Voxels(mesh, job["voxel"])
        if grid.doubt > DOUBT:
            raise PartError("the mesh has holes too large to tell inside from outside")
        ups = np.array([np.array(u, float) / np.linalg.norm(u) for u in job["ups"]]).reshape(-1, 3)
        out, tried = {}, None
        for name, c in job["cases"].items():
            given = {"pull": c["pull"], "force": c["force"], "newtons": float(np.linalg.norm(c["force"]))}
            if c.get("at"):
                given["at"] = c["at"]
            held, load = mesh.pick_all(np.array(c["hold"], float)), Load(given, name).on(mesh)
            out[f"held/{name}"], out[f"loaded/{name}"] = held, load.faces
            share, clamped, sig, _ = stressed(grid, held, [load])
            layers = Layers([load], sig, share, clamped)
            tried = Bench(mesh, layers, grid.h)
            asked = np.array([max(layers.risk(u), tried.none) for u in ups])
            out[f"risk/{name}"] = np.r_[asked, 100 * tried.least / tried.strength]
        asked = np.array([lie(mesh, u, grid.h)[0] for u in ups]).reshape(-1, 4)
        out["up"] = np.concatenate([ups, tried.up])
        out["support"] = np.r_[asked[:, 0], tried.support]
        out["stands"] = np.r_[(asked[:, 1] >= tried.foot) & (asked[:, 3] >= 0), tried.stands]
        out["info"] = np.array([grid.h, mesh.cm3, grid.thin, THIN])
    except (PartError, RuntimeError) as e:
        sys.exit(f"print-orientation: {e}")
    np.savez_compressed(answer, **out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
