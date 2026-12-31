"""Cut the r2 plug outlines from Darren's November scan of the wooden 1827F stock (same stock as the calipers).

Not run by `printloop build`: the scan lives in project files, not the repo. Output: outlines.json beside this file,
one plan outline per depth band, in (d, z): d = mm behind the front bedding bolt hole centre, z = to the shooter's
right. Each outline is the INTERSECTION of the wood's sections at the listed depths (so it fits the narrowest one),
with no clearance; part.py offsets it inward by PARAMS["clear"].

    python designs/bed-plug/scan/make_outlines.py /path/to/stock-scan-registered-design-frame.stl
"""
import json, sys
from pathlib import Path
import numpy as np, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

BED_Y = -15.1        # lowest point of the scan's bed (design frame, Y)
BOLT_X = 123.5       # front bedding bolt hole centre as found in the scan (its neck at the mag well front)
# band: sampled depths below the bed bottom, d range kept
BANDS = {
    "mag_A0": ([1, 3, 4.5], 4, 75), "mag_A": ([5, 8, 10], 4, 75), "mag_B": ([11.8, 13, 14.5], 4, 75),
    "trig_A": ([1, 6, 11, 13.5], 95, 177), "trig_B": ([14.5, 16], 95, 167.5),
    "trig_C": ([17.5, 21, 25], 95, 167.5), "trig_D": ([30, 32, 33], 95, 167.5),
}


def section(m, dep, d0, d1):
    s = m.section(plane_origin=[0, BED_Y - dep, 0], plane_normal=[0, 1, 0])
    polys = []
    for e in s.discrete:
        e = np.asarray(e)
        if len(e) < 10:
            continue
        p = Polygon(np.c_[BOLT_X - e[:, 0], e[:, 2]]).buffer(0)
        c = p.intersection(box(d0, -17, d1, 17))
        if c.area > 20:
            polys.append(c)
    u = unary_union(polys)
    return u if u.geom_type == "Polygon" else max(u.geoms, key=lambda g: g.area)


def main(stl):
    m = trimesh.load(stl)
    out = {}
    for name, (deps, d0, d1) in BANDS.items():
        g = None
        for dep in deps:
            o = section(m, dep, d0, d1)
            g = o if g is None else g.intersection(o)
        if g.geom_type != "Polygon":
            g = max(g.geoms, key=lambda x: x.area)
        g = g.simplify(0.05)
        out[name] = np.array(g.exterior.coords).round(2).tolist()
    Path(__file__).with_name("outlines.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1])
