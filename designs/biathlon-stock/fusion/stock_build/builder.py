"""Shared Fusion helpers for the stock build: the Builder (sketch, extrude, fillet and edge-finding helpers used by
every part module), the parameter writer, and the stage runner that builds each part as its own run of timeline
features and can delete and rebuild one part without touching the others (README §20).
"""

import contextlib
import hashlib
import json
import math
import os
import re
import sys

import adsk.core
import adsk.fusion

from . import params as P

DATUM = P.DATUM
ATTR = "stock_build"          # design attribute group holding each stage's record

class Builder:
    def __init__(self, design):
        self.d = design
        self.root = design.rootComponent
        self.um = design.unitsManager
        self.problems = []
        self.notes = []          # soft results: reported, but do not fail the build
        self.occs = {}           # key -> occurrence, for every part (built now or kept from an earlier run)
        self.refs = set()        # identifiers in every expression the current stage used (its parameter inputs)
        self.run_notes = []      # notes about the run itself (not about a part)
        self.home = self.root    # option B: the component that new sketches and construction planes go into

    @contextlib.contextmanager
    def at(self, occ):
        """Put the sketches and construction planes made inside this block into occ's own component. Every part
        component sits at the design origin (identity transform), so its origin planes are the trigger frame."""
        old, self.home = self.home, occ.component
        try:
            yield occ.component
        finally:
            self.home = old

    # ---------------------------------------------------------------- helpers
    def ev(self, expr):
        self.refs.add(expr)
        v = self.um.evaluateExpression(expr, "mm")
        if v == -1 and not self.um.isValidExpression(expr, "mm"):
            raise ValueError(f"bad expression: {expr}")
        return v  # cm

    def vi(self, expr):
        self.refs.add(expr)
        return adsk.core.ValueInput.createByString(expr)

    def evu(self, expr, unit):
        """Evaluate in another unit (deg gives radians)."""
        self.refs.add(expr)
        return self.um.evaluateExpression(expr, unit)

    def pv(self, name):
        """A user parameter's value in internal units (cm, or the bare number for a unitless one)."""
        self.refs.add(name)
        return self.d.userParameters.itemByName(name).value

    def sketch(self, name, plane=None):
        sk = self.home.sketches.add(plane or self.home.xYConstructionPlane)
        sk.name = name
        sk.isComputeDeferred = True
        a = sk.sketchPoints.add(adsk.core.Point3D.create(-DATUM / 10, -DATUM / 10, 0))
        a.isFixed = True
        sk._datum = a
        return sk

    def pt(self, sk, ex, ey):
        try:
            return self._pt(sk, ex, ey)
        except Exception as e:
            raise RuntimeError(f"sketch {sk.name}: point ({ex}, {ey}): {e}") from None

    def _pt(self, sk, ex, ey):
        x, y = self.ev(ex), self.ev(ey)
        # Place each point slightly off its target (the dimensions then pull it exact), so
        # Fusion infers no alignment constraints with earlier points at the same X or Y.
        self._n = getattr(self, "_n", 0) + 1
        j = 0.0007 * (self._n % 7 + 1)
        p = sk.sketchPoints.add(adsk.core.Point3D.create(x + j, y - j, 0))
        dims = sk.sketchDimensions
        O = adsk.fusion.DimensionOrientations
        dh = dims.addDistanceDimension(sk._datum, p, O.HorizontalDimensionOrientation,
                                       adsk.core.Point3D.create((x - DATUM / 10) / 2, -DATUM / 10 - 2, 0))
        dh.parameter.expression = f"({ex}) + {DATUM:g} mm"
        dv = dims.addDistanceDimension(sk._datum, p, O.VerticalDimensionOrientation,
                                       adsk.core.Point3D.create(-DATUM / 10 - 2, (y - DATUM / 10) / 2, 0))
        dv.parameter.expression = f"({ey}) + {DATUM:g} mm"
        return p

    def poly(self, sk, pts, closed=True, arcs=None):
        """pts: list of (x_expr, y_expr). arcs: {i: radius_expr} makes segment i -> i+1 an arc
        bulging toward +normal of the chord (as part.py's _arc_mid with inward=1)."""
        arcs = arcs or {}
        sps = [self.pt(sk, *p) for p in pts]
        n = len(sps)
        lines = sk.sketchCurves.sketchLines
        for i in range(n if closed else n - 1):
            a, b = sps[i], sps[(i + 1) % n]
            if i in arcs:
                rexpr, way = arcs[i] if isinstance(arcs[i], tuple) else (arcs[i], 1)     # way -1 bulges the other side
                r = self.ev(rexpr)
                ax, ay, bx, by = a.geometry.x, a.geometry.y, b.geometry.x, b.geometry.y
                cx, cy = (ax + bx) / 2, (ay + by) / 2
                ch = math.hypot(bx - ax, by - ay)
                s = r - math.sqrt(max(r * r - (ch / 2) ** 2, 0))
                nx, ny = (by - ay) / ch, -(bx - ax) / ch
                mid = adsk.core.Point3D.create(cx + way * s * nx, cy + way * s * ny, 0)
                arc = sk.sketchCurves.sketchArcs.addByThreePoints(a, mid, b)
                d = sk.sketchDimensions.addRadialDimension(arc, mid)
                d.parameter.expression = rexpr
            else:
                lines.addByTwoPoints(a, b)
        return sps

    def away(self, a, b, c):
        """Bulge sign for poly(): +1 or -1 so the arc from a to b bulges away from the centre c (model numbers)."""
        ax, ay, bx, by = self.ev(a[0]), self.ev(a[1]), self.ev(b[0]), self.ev(b[1])
        nx, ny = by - ay, -(bx - ax)
        return 1 if nx * ((ax + bx) / 2 - c[0]) + ny * ((ay + by) / 2 - c[1]) > 0 else -1

    def rect(self, sk, x0, x1, y0, y1):
        return self.poly(sk, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def circle(self, sk, cx, cy, d_expr):
        c = self.pt(sk, cx, cy)
        circ = sk.sketchCurves.sketchCircles.addByCenterRadius(c, self.ev(d_expr) / 2)
        dd = sk.sketchDimensions.addDiameterDimension(
            circ, adsk.core.Point3D.create(c.geometry.x + 1, c.geometry.y + 1, 0))
        dd.parameter.expression = d_expr
        return circ

    def done(self, sk):
        sk.isComputeDeferred = False
        return sk

    def profiles(self, sk):
        return [sk.profiles.item(i) for i in range(sk.profiles.count)]

    def offset_plane(self, name, expr, base=None):
        inp = self.home.constructionPlanes.createInput()
        inp.setByOffset(base or self.home.xYConstructionPlane, self.vi(expr))
        pl = self.home.constructionPlanes.add(inp)
        pl.name = name
        return pl

    def yz_sketch(self, name, x_expr):
        pl = self.offset_plane(f"{name}_plane", x_expr, self.home.yZConstructionPlane)
        return self.sketch(name, pl)          # sketch x = -Z, sketch y = Y, normal +X

    def extrude(self, occ, profiles, op, *, sym=None, dist=None, start=None, name=None, bodies=None, taper=None):
        comp = occ.component
        ext = comp.features.extrudeFeatures
        if isinstance(profiles, list):
            col = adsk.core.ObjectCollection.create()
            for p in profiles:
                col.add(p)
            profiles = col
        inp = ext.createInput(profiles, op)
        inp.creationOccurrence = occ
        if op != adsk.fusion.FeatureOperations.NewBodyFeatureOperation:
            # Name the target explicitly: target detection from a root-sketch profile is not
            # reliable for every component.
            inp.participantBodies = [b.createForAssemblyContext(occ) for b in (bodies or comp.bRepBodies)]
        if sym:
            inp.setSymmetricExtent(self.vi(sym), True)
        else:
            if start:
                inp.startExtent = adsk.fusion.OffsetStartDefinition.create(self.vi(start))
            ext_def = adsk.fusion.DistanceExtentDefinition.create(self.vi(dist))
            if taper:
                inp.setOneSideExtent(ext_def, adsk.fusion.ExtentDirections.PositiveExtentDirection, self.vi(taper))
            else:
                inp.setOneSideExtent(ext_def, adsk.fusion.ExtentDirections.PositiveExtentDirection)
        try:
            f = ext.add(inp)
        except Exception as e:
            bb = [(b.name, [round(v * 10) for v in (b.boundingBox.minPoint.x, b.boundingBox.maxPoint.x,
                                                     b.boundingBox.minPoint.y, b.boundingBox.maxPoint.y)])
                  for b in comp.bRepBodies]
            raise RuntimeError(f"{name} in {comp.name} failed: {e}; bodies {bb}") from None
        if name:
            f.name = name
        return f

    def combine(self, target, tools, op, name, keep=True):
        """target, tools: (occurrence, body) pairs. The feature lives in the root component."""
        col = adsk.core.ObjectCollection.create()
        for occ, b in tools:
            col.add(b.createForAssemblyContext(occ))
        feats = self.root.features.combineFeatures
        inp = feats.createInput(target[1].createForAssemblyContext(target[0]), col)
        inp.operation = op
        inp.isKeepToolBodies = keep
        f = feats.add(inp)
        f.name = name
        return f

    # ---- edge finders and rounding
    @staticmethod
    def sharp(e):
        if e.faces.count != 2:
            return False
        ok, t0, t1 = e.evaluator.getParameterExtents()
        ok, p = e.evaluator.getPointAtParameter((t0 + t1) / 2)
        ok1, n1 = e.faces.item(0).evaluator.getNormalAtPoint(p)
        ok2, n2 = e.faces.item(1).evaluator.getNormalAtPoint(p)
        return ok1 and ok2 and n1.angleTo(n2) > 0.08

    @staticmethod
    def z_edge(e):
        g = e.geometry
        if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType:
            return None
        a, b = g.startPoint, g.endPoint
        if abs(a.x - b.x) < 1e-4 and abs(a.y - b.y) < 1e-4 and abs(a.z - b.z) > 0.05:
            return a.x, a.y
        return None

    def fillet(self, comp, sets, name, chain=False):
        """sets: list of (edges, radius_expr). A failure is reported, not raised, so one bad
        round does not hide the rest of the model."""
        fil = comp.features.filletFeatures
        inp = fil.createInput()
        n = 0
        for edges, r in sets:
            col = adsk.core.ObjectCollection.create()
            for e in edges:
                col.add(e)
            n += col.count
            if col.count:
                try:
                    inp.edgeSetInputs.addConstantRadiusEdgeSet(col, self.vi(r), chain)
                except AttributeError:
                    inp.addConstantRadiusEdgeSet(col, self.vi(r), chain)
        if not n:
            self.problems.append(f"{name}: no edges found")
            return None
        try:
            f = fil.add(inp)
            f.name = name
            return f
        except Exception as e:
            self.problems.append(f"{name}: {str(e).splitlines()[0][:120]}")
            return None

    def corners(self, occ, pts, label, body=None):
        """Round profile corners: the edge along Z at each (x, y) gets its own radius parameter."""
        comp = occ.component
        for i, (x, y, r) in enumerate(pts):
            b = body or comp.bRepBodies.item(0)
            cx, cy = self.ev(x), self.ev(y)
            edges = []
            for e in b.edges:
                xy = self.z_edge(e)
                if xy and abs(xy[0] - cx) < 0.03 and abs(xy[1] - cy) < 0.03:
                    edges.append(e)
            self.fillet(comp, [(edges, r)], f"{label}_corner_{i}")

    def round_faces(self, occ, half, r, name, zc="0 mm", facets=False, skip_x=(), skip_y=(), body=None, skip=None,
                    half_max=None, chain=False):
        """Round the sharp edges of the side faces (normal along Z) that sit `half` from the
        centre plane zc. facets=True also takes the inclined belly-facet faces."""
        comp = occ.component
        b = body or comp.bRepBodies.item(0)
        zc_v, half_v = self.ev(zc), self.ev(half)
        skips = [self.ev(s) for s in skip_x]
        skips_y = [self.ev(s) for s in skip_y]
        picked = {}
        for f in b.faces:
            g = f.geometry
            if g.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType:
                ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
                if not (facets and ok and 0.2 < abs(n.z) < 0.95):
                    continue
            elif facets and 0.2 < abs(g.normal.z) < 0.95:
                pass
            elif half_max:      # side faces that lean (a taper): anywhere between half and half_max from the centre
                off = abs(f.pointOnFace.z - zc_v)
                if not (abs(g.normal.z) > 0.9 and half_v - 0.01 <= off <= self.ev(half_max) + 0.01):
                    continue
            elif not (abs(g.normal.z) > 0.99 and abs(abs(f.pointOnFace.z - zc_v) - half_v) < 0.01):
                continue
            for e in f.edges:
                if e.tempId in picked or not self.sharp(e):
                    continue
                if half_max and self.side_like(e):
                    continue          # a top-view kink between two sides: round_kinks handles it
                if skip and skip(e):
                    continue
                ys = (e.startVertex.geometry.y, e.endVertex.geometry.y)
                if any(abs(ys[0] - s) < 0.01 and abs(ys[1] - s) < 0.01 for s in skips_y):
                    continue          # the junction with the body underside stays square
                xs = (e.startVertex.geometry.x, e.endVertex.geometry.x)
                if any(abs(xs[0] - s) < 0.06 and abs(xs[1] - s) < 0.06 for s in skips):
                    continue          # an edge lying in a joint face: leave the seam square
                picked[e.tempId] = e
        mids = [self.mid(e) for e in picked.values()]
        n_before = len(self.problems)
        f = self.fillet(comp, [(list(picked.values()), r)], name, chain=chain)
        if f is None and len(mids) > 1:
            # The set would not round as one feature: split it in halves until each part rounds, so a single
            # awkward edge does not leave the whole part square, and report the ones that fail. Edges are found
            # again by a point on them (a neighbour's round trims an edge but keeps its middle on it).
            del self.problems[n_before:]
            bad = self.fillet_split(comp, mids, r, name)
            if bad:                                  # those that will not take the round get a half or a quarter
                for frac in ("2", "4"):
                    pts = [p for p in mids if "(%.0f, %.0f, %.0f)" % (p.x * 10, p.y * 10, p.z * 10) in bad]
                    still = self.fillet_split(comp, pts, f"({r}) / {frac}", f"{name}_{frac}")
                    if len(still) < len(bad):
                        self.notes.append(f"{name}: {len(bad) - len(still)} edges took 1/{frac} of the round")
                    bad = still
                    if not bad:
                        break
            if bad:
                self.problems.append(f"{name}: {len(bad)} of {len(mids)} edges left square at " + " ".join(bad))
        return f

    def edges_at(self, comp, pts):
        """The sharp edges of comp's bodies that pass through the given points."""
        def on_edge(e, p):
            ev = e.evaluator
            ok, t = ev.getParameterAtPoint(p)
            if not ok:
                return False
            ok, t0, t1 = ev.getParameterExtents()
            if not (min(t0, t1) - 1e-6 <= t <= max(t0, t1) + 1e-6):
                return False
            ok, q = ev.getPointAtParameter(t)
            return ok and q.distanceTo(p) < 0.002

        out = []
        for p in pts:
            for b in comp.bRepBodies:
                hit = None
                for e in b.edges:
                    bb = e.boundingBox
                    if not (bb.minPoint.x - 0.01 <= p.x <= bb.maxPoint.x + 0.01 and bb.minPoint.y - 0.01 <= p.y <= bb.maxPoint.y + 0.01
                            and bb.minPoint.z - 0.01 <= p.z <= bb.maxPoint.z + 0.01):
                        continue
                    if self.sharp(e) and on_edge(e, p):
                        hit = e
                        break
                if hit:
                    out.append(hit)
                    break
        return out

    def fillet_split(self, comp, pts, r, name, depth=0):
        """Round the edges through pts, halving the set on failure. Returns the points of edges left square."""
        edges = self.edges_at(comp, pts)
        if not edges:
            return []           # no sharp edge passes through these points any more: a chain round took them
        k = len(self.problems)
        if self.fillet(comp, [(edges, r)], f"{name}_{depth}_{len(pts)}", chain=True) is not None:
            return []
        del self.problems[k:]
        if len(pts) == 1:       # a lone edge whose tangent chain will not round may still round on its own
            if self.fillet(comp, [(edges, r)], f"{name}_{depth}_1_solo") is not None:
                return []
            del self.problems[k:]
        if len(pts) == 1:
            return ["(%.0f, %.0f, %.0f)" % (pts[0].x * 10, pts[0].y * 10, pts[0].z * 10)]
        h = len(pts) // 2
        return self.fillet_split(comp, pts[:h], r, name, depth + 1) + self.fillet_split(comp, pts[h:], r, name, depth + 1)

    def side_like(self, e):
        """Both faces at this edge face sideways (normal along Z): a kink in the outline seen from above."""
        if e.faces.count != 2:
            return False
        p = self.mid(e)
        for f in e.faces:
            ok, n = f.evaluator.getNormalAtPoint(p)
            if not (ok and abs(n.z) > 0.9):
                return False
        return True

    def joint_grade_round(self, occ, name="rear_joint_round"):
        """r52 joint flow: the rear stock's side edges between the rear joint and the end of the butt taper take
        body_round at the joint (the main body's round, so the edge runs on across the seam) and ease linearly to
        butt_round where the taper reaches butt_w. Each edge's radius at its two ends follows its x, so neighbouring
        edges agree at every vertex, and the later butt_round chain carries on from the same radius. If Fusion will
        not take it, the rear stock keeps the uniform butt_round (as r51) and the note says so."""
        comp = occ.component
        b = comp.bRepBodies.item(0)
        R, r = self.ev("body_round"), self.ev("butt_round")
        xs, xl, xf = self.ev("rear_split"), self.ev("rear_split - butt_flare_land"), self.ev("butt_flare_x")
        half = (self.ev("body_width") - self.ev("butt_w")) / 2
        t = self.ev("kink_r") * math.tan(math.atan(half / (xl - xf)) / 2)      # kink-round tangent length
        xa, xb, x_end = xl - t, xf + t, xf - t - 0.01

        def rad(x):
            if x >= xa:
                return R
            if x <= xb:
                return r
            return r + (R - r) * (x - xb) / (xa - xb)

        def sideways(f, p):
            ok, n = f.evaluator.getNormalAtPoint(p)
            return ok and abs(n.z) > 0.9

        const, var = {}, []
        for e in b.edges:
            if e.faces.count != 2 or not self.sharp(e):
                continue
            a, c = e.startVertex.geometry.x, e.endVertex.geometry.x
            if min(a, c) < x_end or (abs(a - xs) < 0.06 and abs(c - xs) < 0.06):
                continue
            p = self.mid(e)
            s1, s2 = (sideways(f, p) for f in e.faces)
            if s1 == s2:                     # need one side face and one top / bottom face
                continue
            ra, rc = rad(a), rad(c)
            if abs(ra - rc) < 0.005:
                const.setdefault(round(ra, 3), []).append(e)
            else:
                var.append((e, ra, rc))
        if not const and not var:
            self.notes.append(f"{name}: no edges found")
            return None
        fil = comp.features.filletFeatures
        inp = fil.createInput()
        for rv, edges in const.items():
            col = adsk.core.ObjectCollection.create()
            for e in edges:
                col.add(e)
            inp.edgeSetInputs.addConstantRadiusEdgeSet(col, adsk.core.ValueInput.createByReal(rv), False)
        for e, ra, rc in var:
            col = adsk.core.ObjectCollection.create()
            col.add(e)
            v0, v1 = adsk.core.ValueInput.createByReal(ra), adsk.core.ValueInput.createByReal(rc)
            try:
                inp.edgeSetInputs.addVariableRadiusEdgeSet(col, v0, v1, False)
            except (AttributeError, TypeError):
                inp.addVariableRadiusEdgeSet(col, v0, v1, [], [], False)
        try:
            f = fil.add(inp)
            f.name = name
            self.notes.append(f"{name}: {sum(len(v) for v in const.values())} constant + {len(var)} graded edges")
            return f
        except Exception as ex:
            self.notes.append(f"{name}: not taken, rear stock keeps butt_round ({str(ex).splitlines()[0][:90]})")
            return None

    def round_kinks(self, occ, r, name, body=None):
        """Round the top-view kinks of a part's sides (where a flat side meets a taper) with a large radius first, so
        the edge rounds that follow run over smooth sides."""
        b = body or occ.component.bRepBodies.item(0)
        picked = [e for e in b.edges if self.sharp(e) and self.side_like(e)]
        if not picked:
            return None
        pts = [self.mid(e) for e in picked]
        for r_ in (r, f"({r}) / 4", "3 mm"):        # a kink that will not take the large round gets a smaller one
            left = self.fillet_split(occ.component, pts, r_, name)
            if not left:
                return True
            pts = [p for p in pts if "(%.0f, %.0f, %.0f)" % (p.x * 10, p.y * 10, p.z * 10) in left]
        self.notes.append(f"{name}: kinks left sharp at " + " ".join(left))
        return None

    @staticmethod
    def mid(e):
        ok, t0, t1 = e.evaluator.getParameterExtents()
        ok, p = e.evaluator.getPointAtParameter((t0 + t1) / 2)
        return p

    def fillet_y_edges(self, occ, feature, r, name):
        """Round the vertical inside corners of a pocket or opening that a cut feature made."""
        picked = {}
        for f in feature.faces:
            for e in f.edges:
                g = e.geometry
                if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or not self.sharp(e):
                    continue
                a, b = g.startPoint, g.endPoint
                if abs(a.x - b.x) < 1e-4 and abs(a.z - b.z) < 1e-4 and abs(a.y - b.y) > 0.05:
                    picked[e.tempId] = e
        return self.fillet(occ.component, [(list(picked.values()), r)], name)

    def round_rear_face(self, occ, x_expr, half_expr, r, name, body=None):
        """Round a part's rear face as seen from above or below: fillet its two vertical edges at x, +/- half."""
        b = body or occ.component.bRepBodies.item(0)
        x, half = self.ev(x_expr), self.ev(half_expr)
        picked = []
        for e in b.edges:
            g = e.geometry
            if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType:
                continue
            a, c = g.startPoint, g.endPoint
            if (abs(a.x - c.x) < 1e-4 and abs(a.z - c.z) < 1e-4 and abs(a.y - c.y) > 0.05
                    and abs(a.x - x) < 0.01 and abs(abs(a.z) - half) < 0.01 and self.sharp(e)):
                picked.append(e)
        return self.fillet(occ.component, [(picked, r)], name)

    def fillet_z_edges(self, occ, feature, r, name):
        """Round the corners (edges along Z) that a cut feature made: geometric windows with soft corners."""
        picked = {}
        for f in feature.faces:
            for e in f.edges:
                if self.z_edge(e) and self.sharp(e):
                    picked[e.tempId] = e
        return self.fillet(occ.component, [(list(picked.values()), r)], name)

    def belly(self, occ, label, ys=("-forend_depth", "-forend_fore_depth"), w="belly_w", h="belly_h"):
        """Facet the two bottom edges at height ys (w off the bottom face, h off the side face)."""
        comp = occ.component
        cf = comp.features.chamferFeatures
        ys, zh = [self.ev(y) for y in ys], self.ev("body_width / 2")
        for sign in (1, -1):
            for flipped in (False, True):
                edge = None       # the longest straight underside edge; the chamfer follows its tangent chain
                for e in comp.bRepBodies.item(0).edges:
                    g = e.geometry
                    if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or e.length < 2:
                        continue
                    a, b = g.startPoint, g.endPoint
                    if any(all(abs(p.y - y) < 1e-3 and abs(p.z - sign * zh) < 1e-3 for p in (a, b)) for y in ys):
                        if edge is None or e.length > edge.length:
                            edge = e
                if edge is None:
                    self.problems.append(f"{label}_belly: bottom edge not found (side {sign})")
                    break
                col = adsk.core.ObjectCollection.create()
                col.add(edge)
                inp = cf.createInput2()
                inp.chamferEdgeSets.addTwoDistancesChamferEdgeSet(col, self.vi(w), self.vi(h), flipped, True)
                try:
                    f = cf.add(inp)
                except Exception as e:
                    self.problems.append(f"{label}_belly: {str(e).splitlines()[0][:120]}")
                    break
                n = next(fc.geometry.normal for fc in f.faces
                         if fc.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType)
                if (abs(n.y) > abs(n.z)) == (self.ev(w) > self.ev(h)):   # w lies on the bottom face: correct way round
                    f.name = f"{label}_belly_{'p' if sign > 0 else 'n'}"
                    break
                f.deleteMe()


    # ---------------------------------------------------------------- shared part helpers (were closures in build())
    def occ(self, key):
        return self.occs[key]

    def body(self, key, i=0):
        return self.occs[key].component.bRepBodies.item(i)

    def last(self, key):
        c = self.occs[key].component
        return c.bRepBodies.item(c.bRepBodies.count - 1)

    def xz_sketch(self, name, y_expr):
        """Sketch on a plane parallel to XZ at height y. Returns the sketch, a function that maps a model X
        expression to the sketch's first axis, and +1 / -1 for whether a positive extrude goes down. The
        sketch's _fz maps a model Z expression to its second axis."""
        y = self.ev(y_expr)
        pl = self.offset_plane(f"{name}_plane", y_expr, self.home.xZConstructionPlane)
        if abs(pl.geometry.origin.y - y) > 0.01:
            pl.deleteMe()
            pl = self.offset_plane(f"{name}_plane", f"-({y_expr})", self.home.xZConstructionPlane)
        sk = self.sketch(name, pl)
        q = sk.modelToSketchSpace(adsk.core.Point3D.create(1, y, 1))
        down = -1 if sk.xDirection.crossProduct(sk.yDirection).y > 0 else 1
        sk._fz = (lambda z: z) if q.y > 0 else (lambda z: f"-({z})")
        return sk, (lambda x: x if q.x > 0 else f"-({x})"), down

    @staticmethod
    def up(down, e):
        """Extrude distance expression that goes up (+Y) from an xz_sketch."""
        return f"-({e})" if down > 0 else f"({e})"

    def through(self, name, x0, x1, y0, y1, width, comps, dist=None, corners=False, off=None, start=None):
        """Rectangular cut in the side view (x0..x1, y0..y1) through each part in comps; corners rounds its vertical
        inside corners (pocket_r, or the radius expression given)."""
        CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
        corner_r = corners if isinstance(corners, str) else "pocket_r"
        for occ in comps:
            with self.at(occ):        # option B: each part cuts from its own copy of the sketch
                sk = self.sketch(name)
                self.rect(sk, x0, x1, y0, y1)
                self.done(sk)
            if start:
                f = self.extrude(occ, sk.profiles.item(0), CUT, start=start, dist=dist, name=name)
            elif dist:
                f = self.extrude(occ, sk.profiles.item(0), CUT, dist=dist, name=name)
            elif off:       # off-centre: the cut spans off - width/2 .. off + width/2 across the stock
                f = self.extrude(occ, sk.profiles.item(0), CUT, start=f"{off} - ({width}) / 2", dist=width, name=name)
            else:
                f = self.extrude(occ, sk.profiles.item(0), CUT, sym=width, name=name)
            if corners:
                self.fillet_y_edges(occ, f, corner_r, f"{name}_corners_{occ.component.name}")

    def drill(self, name, y_expr, x_expr, d_expr, depth, comps, z_expr="0 mm"):
        """Vertical round hole: a circle on an XZ plane at y, cut downward by depth through each part in comps."""
        CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
        for occ in comps:
            with self.at(occ):
                sk, fx, down = self.xz_sketch(name, y_expr)
                self.circle(sk, fx(x_expr), sk._fz(z_expr), d_expr)
                self.done(sk)
            self.extrude(occ, sk.profiles.item(0), CUT, dist=depth if down > 0 else f"-({depth})", name=name)

    def trap(self, sk, y, h, w, d):
        """Dovetail section in a YZ sketch: base w at the bottom, flanks at dt_angle, every edge offset by d."""
        bot = f"({w}) / 2 + ({d}) * (1 + cos(dt_angle)) / sin(dt_angle)"
        top = f"({w}) / 2 - ({h}) / tan(dt_angle) + ({d}) * (1 - cos(dt_angle)) / sin(dt_angle)"
        yb_, yt_ = f"{y} - ({h}) / 2 - ({d})", f"{y} + ({h}) / 2 + ({d})"
        return self.poly(sk, [(f"-({bot})", yb_), (bot, yb_), (top, yt_), (f"-({top})", yt_)])

    def dovetail(self, label, carriers, x_lo, length, grow, y, h, w):
        """Tail on each carrier from x_lo along +X; grow = True when it gets wider toward +X (front joint)."""
        JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
        d0 = f"-({length}) * tan(dt_taper)" if grow else "0 mm"
        for occ in carriers:
            with self.at(occ):
                sk = self.yz_sketch(f"{label}_tail", x_lo)
                self.trap(sk, y, h, w, d0)
                self.done(sk)
            self.extrude(occ, sk.profiles.item(0), JOIN, dist=length, taper="dt_taper" if grow else "-dt_taper",
                         name=f"{label}_tail")

    def socket(self, occ, label, x_lo, length, grow, y, h, w):
        """Dovetail socket cut in occ from x_lo along +X; grow = True when it gets wider toward +X."""
        CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
        with self.at(occ):
            sk = self.yz_sketch(f"{label}_socket", x_lo)
            d0 = f"fit_snug - ({length}) * tan(dt_taper)" if grow else "fit_snug"
            self.trap(sk, y, h, w, d0)
            self.done(sk)
        self.extrude(occ, sk.profiles.item(0), CUT, dist=length, taper="dt_taper" if grow else "-dt_taper",
                     name=f"{label}_socket")

    def seal(self, occ, label, x_face, inward, y, h, w):
        """Seal-cord groove round a socket mouth on the joint face x_face; inward = +1 when the socket runs +X."""
        CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
        with self.at(occ):
            sk = self.yz_sketch(f"{label}_seal", f"{x_face} - 0.5 mm" if inward > 0 else f"{x_face} - seal_depth")
            self.trap(sk, y, h, w, "seal_off + seal_w")
            self.trap(sk, y, h, w, "seal_off")
            self.done(sk)
        ring = [pr for pr in self.profiles(sk) if pr.profileLoops.count == 2]
        self.extrude(occ, ring, CUT, dist="seal_depth + 0.5 mm", name=f"{label}_seal_groove")

    def hex_y(self, sk, fx, cx, af):
        """Hexagon (flats along X) round the model point (cx, 0) in an xz_sketch, for a nut pocket or a nut."""
        h, c2 = f"{af} / 2", f"{af} / 2 / (2 * cos(30 deg))"
        pts = [("0 mm", f"-2 * {c2}"), (h, f"-{c2}"), (h, c2), ("0 mm", f"2 * {c2}"), (f"-{h}", c2), (f"-{h}", f"-{c2}")]
        self.poly(sk, [(fx(f"{cx} + ({a})"), sk._fz(f"({b_})")) for b_, a in pts])

    # bungee clamp (r62): sketches on the butt's back (mag-side) skin plane
    def skin_plane(self, tag):
        return self.offset_plane(f"bungee_clamp_plane{tag}", "cast_z + mag_side * butt_w / 2")

    def zcut(self, occ, sk, d0, d1, name, op=None, bodies=None):
        """Extrude a skin-plane sketch from depth d0 to d1 below the back (mag-side) face."""
        return self.extrude(occ, self.profiles(sk), op or adsk.fusion.FeatureOperations.CutFeatureOperation,
                            start=f"(-mag_side) * ({d0})", dist=f"(-mag_side) * (({d1}) - ({d0}))", name=name, bodies=bodies)

    def stadium(self, sk, cx, cy, w, l):
        """Rounded bar outline on the skin plane: w along X, l along Y, round ends."""
        self.rect(sk, f"{cx} - ({w}) / 2", f"{cx} + ({w}) / 2", f"{cy} - ({l}) / 2 + ({w}) / 2", f"{cy} + ({l}) / 2 - ({w}) / 2")
        for sg in ("+", "-"):
            self.circle(sk, cx, f"{cy} {sg} (({l}) / 2 - ({w}) / 2)", w)

    def hexagon(self, sk, cx, cy, af):
        h, c2 = f"({af}) / 2", f"({af}) / 2 / (2 * cos(30 deg))"
        pts = [("0 mm", f"-2 * {c2}"), (h, f"-{c2}"), (h, c2), ("0 mm", f"2 * {c2}"), (f"-{h}", c2), (f"-{h}", f"-{c2}")]
        self.poly(sk, [(f"{cx} + ({u})", f"{cy} + ({v})") for u, v in pts])

    # ---------------------------------------------------------------- parameters
    def params(self):
        up = self.d.userParameters
        # action parameters normally come from the loader; add any that an older load did not create
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if here not in sys.path:
            sys.path.insert(0, here)
        import importlib
        import stock_params
        stock_params = importlib.reload(stock_params)   # Fusion keeps modules loaded between runs
        for row in stock_params.REGISTRY:
            if row.group == "action" and up.itemByName(row.name) is None:
                up.add(row.name, self.vi(row.default), row.unit, f"[fit] {row.note} (placeholder)")
        # apply the preset of the selected action, so a preset edit shows without re-running the loader
        code = round(up.itemByName("action_type").value)
        for a in stock_params.ACTIONS.values():
            if a["code"] == code:
                for name, expr in a["values"].items():
                    q = up.itemByName(name)
                    if q is not None and not q.comment.startswith("[manual]") and q.expression != expr:
                        q.expression = expr
        for name, unit, expr, comment in P.DEMO_PARAMS:
            p = up.itemByName(name)
            if p is None:
                up.add(name, self.vi(expr), unit, comment)
            elif not p.comment.startswith("[manual]") or comment.startswith("[manual]") or p.comment.startswith(comment[:8]):
                # only touch what differs: every expression write makes Fusion recompute the whole timeline
                if p.expression != expr:
                    p.expression = expr
                if p.comment != comment:
                    p.comment = comment

    def delete_obsolete(self):
        """Delete parameters left behind by earlier versions (after any part that might still use one is gone)."""
        up = self.d.userParameters
        left = [n for n in P.OBSOLETE_PARAMS if up.itemByName(n) is not None]   # left behind by earlier versions
        for _ in range(6):                    # a name another obsolete one still refers to goes on a later pass
            keep = []
            for name in left:
                q = up.itemByName(name)
                try:
                    if not q.deleteMe():
                        keep.append(name)
                except Exception:
                    keep.append(name)
            if not keep or len(keep) == len(left):
                left = keep
                break
            left = keep
        self.stale = left

    def clear(self):
        tl = self.d.timeline
        tl.moveToBeginning()          # rolled back, a delete does not recompute (and fail on) the features after it
        for i in range(tl.count - 1, -1, -1):
            e = tl.item(i).entity
            if e is not None:
                try:
                    e.deleteMe()
                except Exception:
                    pass              # its occurrence goes below anyway
        for i in range(self.root.occurrences.count - 1, -1, -1):
            self.root.occurrences.item(i).deleteMe()
        # A component whose occurrence was made later in the timeline cannot be deleted while the timeline is rolled
        # back, so earlier full rebuilds left their emptied components (with every sketch and plane) behind and the
        # next build added "name (1)", "name (2)"... Second pass with the timeline at its end: whatever is left goes,
        # newest first, until nothing more can be deleted.
        tl.moveToEnd()
        for _ in range(4):
            before = tl.count + self.root.occurrences.count
            for i in range(self.root.occurrences.count - 1, -1, -1):
                try:
                    self.root.occurrences.item(i).deleteMe()
                except Exception:
                    pass
            for i in range(tl.count - 1, -1, -1):
                e = tl.item(i).entity
                if e is not None:
                    try:
                        e.deleteMe()
                    except Exception:
                        pass
            if tl.count + self.root.occurrences.count in (0, before):
                break
        left = self.root.occurrences.count
        if left or tl.count:
            self.notes.append(f"clear: {left} old components and {tl.count} timeline items could not be removed")

    def colour(self, occs):
        app = adsk.core.Application.get()
        lib = app.materialLibraries.itemByName("Fusion Appearance Library")
        rigid, dark = "Plastic - Matte (Gray)", "Plastic - Matte (Black)"
        # one colour for every rigid printed part, so the stock reads as one design; the small ASA parts differ
        names = {"rear": rigid, "rear_alt": rigid, "main": rigid, "fore": rigid, "action": rigid, "block": rigid, "hstop": rigid,
                 "ccover": dark, "caps": dark}
        for key, name in names.items():
            a = lib.appearances.itemByName(name) if lib else None
            if a and key in occs:
                occs[key].appearance = self.d.appearances.itemByName(a.name) or self.d.appearances.addByCopy(a, a.name)
        self.root.isSketchFolderLightBulbOn = False
        self.root.isConstructionFolderLightBulbOn = False
        for o in occs.values():           # option B: every part keeps its own sketches and planes
            if o.isValid:
                o.component.isSketchFolderLightBulbOn = False
                o.component.isConstructionFolderLightBulbOn = False


    # ---------------------------------------------------------------- stages (one per part)
    def new_occ(self, key):
        occ = self.root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = occ_label(key)
        self.occs[key] = occ
        return occ

    def find_occs(self):
        """Occurrences of parts kept from an earlier run, by component name."""
        by_name = {self.root.occurrences.item(i).component.name: self.root.occurrences.item(i)
                   for i in range(self.root.occurrences.count)}
        for key in OCC_KEYS:
            if key not in self.occs and occ_label(key) in by_name:
                self.occs[key] = by_name[occ_label(key)]

    def param_names(self):
        up = self.d.userParameters
        return {up.item(i).name for i in range(up.count)}

    def fingerprint(self, stage, refs):
        """What a stage's geometry depends on: its code (and the shared helpers), its non-parameter settings, and the
        value of every user parameter its expressions named when it was built."""
        up = self.d.userParameters
        vals = {}
        for n in sorted(refs):
            q = up.itemByName(n)
            vals[n] = None if q is None else round(q.value, 9)
        blob = json.dumps({"src": source_hash(stage.module), "settings": stage.settings(self), "values": vals},
                          sort_keys=True, default=str)
        return hashlib.sha1(blob.encode()).hexdigest()

    def run_stage(self, stage):
        tl = self.d.timeline
        tl.moveToEnd()
        start = tl.count
        self.refs = set()
        self._n = 0              # sketch-point nudge counter (_pt) restarts per part, so a part gets the same
                                 # geometry whether it is rebuilt alone or in a full build (README §20)
        k_p, k_n = len(self.problems), len(self.notes)
        for key in stage.owns:
            self.new_occ(key)
        # option B: a part's sketches and planes live in its own component; stages that own none use the root
        self.home = self.occs[stage.owns[0]].component if stage.owns else self.root
        try:
            stage.module.build(self)
        finally:
            self.home = self.root
        names = self.param_names()
        refs = sorted({t for e in self.refs for t in IDENT.findall(e)} & names)
        tokens = []
        for i in range(start, tl.count):
            ent = tl.item(i).entity
            if ent is not None:
                tokens.append(ent.entityToken)
        rec = {"fp": self.fingerprint(stage, refs), "refs": refs, "tokens": tokens,
               "occs": [occ_label(k) for k in stage.owns],
               "problems": self.problems[k_p:], "notes": self.notes[k_n:]}
        if stage.name == "marking":
            rec["mark"] = getattr(self, "mark", None)
        self.d.attributes.add(ATTR, f"stage:{stage.name}", json.dumps(rec))
        return rec

    def records(self):
        out = {}
        for st in STAGES:
            a = self.d.attributes.itemByName(ATTR, f"stage:{st.name}")
            if a:
                try:
                    out[st.name] = json.loads(a.value)
                except ValueError:
                    pass
        return out

    def forget(self):
        for i in range(self.d.attributes.count - 1, -1, -1):
            a = self.d.attributes.item(i)
            if a.groupName == ATTR:
                a.deleteMe()

    def remove_stages(self, names, recs):
        """Delete the timeline features of the named stages (latest first) and their now empty components.
        Returns False when a recorded feature can no longer be found (the caller then rebuilds everything)."""
        ents = []
        for n in names:
            for tok in recs[n]["tokens"]:
                found = self.d.findEntityByToken(tok)
                if not found:
                    return False
                ents.append(found[0])

        def where(e):
            try:
                return e.timelineObject.index
            except Exception:
                return -1
        for e in sorted(ents, key=where, reverse=True):
            if e.isValid:
                e.deleteMe()
        for n in names:
            for label in recs[n]["occs"]:
                for i in range(self.root.occurrences.count - 1, -1, -1):
                    o = self.root.occurrences.item(i)
                    if o.component.name == label:
                        o.deleteMe()
            a = self.d.attributes.itemByName(ATTR, f"stage:{n}")
            if a:
                a.deleteMe()
        for key in [k for k, o in self.occs.items() if not o.isValid]:
            del self.occs[key]
        return True

    def build(self, mode="auto", parts=()):
        """mode "full": clear the design and build every stage. "auto": rebuild only the stages whose fingerprint
        changed, plus the parts named in `parts`, plus every stage that depends on one of them. Returns the list of
        stages built."""
        recs = self.records()
        full = mode == "full" or set(recs) != {st.name for st in STAGES}
        todo = []
        if not full:
            self.params()
            for st in STAGES:
                if st.name in parts or self.fingerprint(st, recs[st.name]["refs"]) != recs[st.name]["fp"]:
                    todo.append(st.name)
            todo = closure(todo)
            if todo and (P.OPTION_B or P.OPTION_C):
                # options B and C fuse the lower unit, cradle and hand stop into their segment (B then splits it): a
                # partial rebuild cannot roll that back reliably (2026-12-08), so any change rebuilds everything
                full = True
            elif todo:
                self.find_occs()
                if not self.remove_stages(list(reversed(todo)), recs):
                    self.run_notes.append("partial rebuild: a recorded feature was missing, rebuilt everything")
                    full = True
        if full:
            self.clear()
            self.forget()
            self.params()
            todo = [st.name for st in STAGES]
        self.delete_obsolete()
        self.find_occs()
        for st in STAGES:
            if st.name in todo:
                self.run_stage(st)
        self.find_occs()
        return todo


IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
OCC_KEYS = ("layout", "tubes", "beams", "caps", "rear", "rear_alt", "main", "fore", "action", "block", "hstop", "ccover", "hw")


def occ_label(key):
    if key == "rear_alt":
        return f"rear_stock_{P.BUTT_TYPES[P._BUTT_ALT]['label']}"
    return {"layout": "layout", "tubes": "hardware_tubes", "beams": "hardware_beams", "caps": "bolt_caps", "rear": "rear_stock", "main": "main_body", "fore": "forestock", "action": "action_cradle",
            "block": "lower_unit", "hstop": "hand_stop", "ccover": "bungee_clamp", "hw": "hardware_bought"}[key]


class Stage:
    def __init__(self, module):
        self.module = module
        self.name = module.NAME
        self.owns = tuple(getattr(module, "OWNS", ()))
        self.depends = tuple(getattr(module, "DEPENDS", ()))

    def settings(self, b):
        f = getattr(self.module, "settings", None)
        return f(b) if f else {}


STAGES = []          # filled by stock_build/__init__.py, in build order


def closure(names):
    """The named stages plus every stage that depends on one of them, in build order."""
    out = set(names)
    grew = True
    while grew:
        grew = False
        for st in STAGES:
            if st.name not in out and any(d in out for d in st.depends):
                out.add(st.name)
                grew = True
    return [st.name for st in STAGES if st.name in out]


_SRC = {}


def source_hash(module):
    """Hash of the stage's own module plus the shared helpers it is built with (builder.py, outline.py)."""
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha1()
    for path in (module.__file__, os.path.join(here, "builder.py"), os.path.join(here, "outline.py")):
        if path not in _SRC:
            with open(path, "rb") as f:
                _SRC[path] = f.read()
        h.update(_SRC[path])
    return h.hexdigest()
