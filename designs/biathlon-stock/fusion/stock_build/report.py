"""Build report for the whole assembly, whichever parts were rebuilt: every body's validity, the IBU depth of each
part, every chk_* parameter, the joint sections of neighbouring parts, timeline health, and the skipped rounds and
notes recorded by every stage (kept in the design, so a part that was not rebuilt still reports its last build)."""

import adsk.core
import adsk.fusion

from . import params as P

# (joint, part behind, part ahead, lowest Y compared): the fused grip (option B, F-05; 100 mm grip, F-09) reaches 2.5 mm
# behind the rear joint face under the rear stock, so the rear section is compared above the wrist underside only
JOINTS = (("rear_split", "rear", "main", "wrist_under_y - 1 mm"), ("front_split", "main", "fore", None))
JOINT_TOL = 0.05        # cm: neighbouring sections must agree to 0.5 mm in height and width


def section(body, x0, x1, y_lo=None):
    """Bounding box (y0, y1, z0, z1) in cm of the part of `body` between x0 and x1 (and above y_lo), or None."""
    tb = adsk.fusion.TemporaryBRepManager.get()
    bb = body.boundingBox
    if y_lo is not None:
        bb = adsk.core.BoundingBox3D.create(adsk.core.Point3D.create(bb.minPoint.x, y_lo, bb.minPoint.z), bb.maxPoint)
    box = adsk.core.OrientedBoundingBox3D.create(
        adsk.core.Point3D.create((x0 + x1) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2, (bb.minPoint.z + bb.maxPoint.z) / 2),
        adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
        x1 - x0, bb.maxPoint.y - bb.minPoint.y + 2, bb.maxPoint.z - bb.minPoint.z + 2)
    cut = tb.copy(body)
    tb.booleanOperation(cut, tb.createBox(box), adsk.fusion.BooleanTypes.IntersectionBooleanType)
    if cut.volume <= 0:
        return None
    s = cut.boundingBox
    return s.minPoint.y, s.maxPoint.y, s.minPoint.z, s.maxPoint.z


def union(boxes):
    """One (y0, y1, z0, z1) round several bodies' sections (option B: the two halves of a part), or None."""
    boxes = [s for s in boxes if s]
    if not boxes:
        return None
    return (min(s[0] for s in boxes), max(s[1] for s in boxes), min(s[2] for s in boxes), max(s[3] for s in boxes))


def joint_sections(design, occs):
    """Cross-part check: just behind and just ahead of each joint face, the two parts' outer sections (height and width)
    must match, so the parts still line up after one of them is rebuilt on its own."""
    um = design.unitsManager
    out, bad = [], []
    for split, a, b, low in JOINTS:
        x = um.evaluateExpression(split, "mm")
        y_lo = um.evaluateExpression(low, "mm") if low else None
        sa = union([section(bd, x - 0.1, x - 0.02, y_lo) for bd in occs[a].component.bRepBodies])
        sb = union([section(bd, x + 0.02, x + 0.1, y_lo) for bd in occs[b].component.bRepBodies])
        if sa is None or sb is None:
            bad.append(f"{split}: no section")
            continue
        d = max(abs(p - q) for p, q in zip(sa, sb))
        out.append(f"{split} {occs[a].component.name} y {sa[0] * 10:.1f}..{sa[1] * 10:.1f} z {sa[2] * 10:.1f}..{sa[3] * 10:.1f} | "
                   f"{occs[b].component.name} y {sb[0] * 10:.1f}..{sb[1] * 10:.1f} z {sb[2] * 10:.1f}..{sb[3] * 10:.1f} "
                   f"(max diff {d * 10:.2f} mm)")
        if d > JOINT_TOL:
            bad.append(f"{split} differs by {d * 10:.2f} mm")
    return out, bad


def report(design, occs, problems=(), log=print, notes=(), built=()):
    up = design.userParameters
    for key, occ in occs.items():
        if key == "hw":
            continue
        for b in occ.component.bRepBodies:
            bb = b.boundingBox
            size = [round((getattr(bb.maxPoint, a) - getattr(bb.minPoint, a)) * 10, 1) for a in "xyz"]
            log(f"{occ.component.name}: {b.name} valid={b.isValid} lumps={b.lumps.count} size_mm={size} "
                f"vol_cm3={b.volume:.0f} faces={b.faces.count}")
    log(f"hardware_bought: {occs['hw'].component.bRepBodies.count} bodies")
    for key in ("rear", "main", "fore", "block", "hstop", "ccover"):
        occ = occs[key]
        if not occ.component.bRepBodies.count:
            continue
        low = -min(b.boundingBox.minPoint.y for b in occ.component.bRepBodies) * 10
        log(f"{occ.component.name}: lowest point {low:.1f} mm below the bore")
    log(f"(MC 3.1.6.4 a: forestock depth incl. shelf, mag and guard <= {up.itemByName('ibu_depth_max').value * 10:.0f} mm; "
        "the standing block is part of the guard and counts; the butt hook does not)")
    bad = [f"{up.item(i).name} ({up.item(i).value * 10:.2f})" for i in range(up.count)
           if up.item(i).name.startswith("chk_") and up.item(i).value < -1e-7]
    log("chk_* below zero: " + (", ".join(bad) if bad else "none"))
    # review F-08: a live parameter that does not match its row in params.py (for example a stale [manual] hand value
    # that the build may not overwrite) is reported, so the model never silently differs from the source
    from . import params as P
    um, diff = design.unitsManager, []
    for name, unit, expr, _c in P.DEMO_PARAMS:
        q = up.itemByName(name)
        if q is None:
            diff.append(f"{name} (missing)")
            continue
        if q.expression.replace(" ", "") == expr.replace(" ", ""):
            continue
        try:
            want = um.evaluateExpression(expr, unit or "")
        except Exception:
            want = None
        if want is None or abs(want - q.value) > 1e-6:
            diff.append(f"{name} ({q.expression} vs {expr})")
    log("parameter differs from params.py: " + ("; ".join(diff) if diff else "none"))
    for n in ("action_type", "lop", "lop_heel", "comb_top", "act_screw_front_x", "act_screw_rear_x", "act_cbore", "cradle_w",
              "rjg_x", "rjg_nut_y0", "rjg_head_y", "fjv_x", "fjv_nut_y0", "fjv_head_y", "bungee_x", "block_length",
              "block_position", "grip_round", "barrel_r", "bolt_clear_x", "chk_rear_plate"):
        q = up.itemByName(n)
        if q is None and n in getattr(P, "OPTION_C_DROPPED", ()):
            continue            # option C has no joint bolts: those rows are not written
        log(f"{n} = {q.value * 10:.2f} mm" if q else f"{n}: missing")
    try:
        lines, bad = joint_sections(design, occs)
    except Exception as e:       # a check that cannot run is a problem, not a pass
        lines, bad = [], [f"joint check failed: {str(e).splitlines()[0][:100]}"]
    for ln in lines:
        log("joint section: " + ln)
    log("joint mismatch: " + ("; ".join(bad) if bad else "none"))
    tl = design.timeline
    errs = [f"{tl.item(i).name}: {tl.item(i).errorOrWarningMessage}" for i in range(tl.count)
            if tl.item(i).healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    log("timeline problems: " + ("; ".join(errs) if errs else "none"))
    log("skipped rounds: " + ("; ".join(problems) if problems else "none"))
    log("notes: " + ("; ".join(notes) if notes else "none"))
    log("rebuilt this run: " + (", ".join(built) if built else "nothing (every part was up to date)"))


