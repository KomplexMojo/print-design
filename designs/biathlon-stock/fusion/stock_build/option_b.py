"""Option B (Darren 2026-12-08, design/print-strength-options/B-clamshell-tubes.png): clean prints and strength.

Each outer segment (rear stock, main body, forestock) is split on its centre plane into a left and a right half. Each
half prints with its cut face on the plate, so no outside face touches the plate or a support, and the layers still
run along the bore (best for the prone sling's bending). Two aluminium tubes cross each joint, one in each half, to
carry the harness's side load and pull from the forestock boss to the rear bungee clamp. The halves are joined with
epoxy on the cut face and DIN 7984 M5 cross bolts (head and nut recessed). The vertical joint bolts and pillars at the
centre plane act as dowels across the cut.

Everything here is cut from sketches and planes in the part's own component. OPTION_B = False skips the stage, so
the design is exactly the per-part build. The hidden alternative butt is not split.
"""

import math

import adsk.fusion

from . import params as P

NAME = "option_b"
OWNS = ("tubes",) if P.OPTION_B else ()      # no empty hardware_tubes component in the other builds
DEPENDS = ("assembly",)

# (part key, centre-plane Z, width, bolt length, [(x, y), ...]) for the cross bolts that join the halves
XBOLTS = (
    # main: one near the front joint, one in the wrist behind the grip bolt (Darren 2026-12-08: spread them)
    # (the front one sits between the IBU marking surface and the joint face, never on the marking surface)
    ("main", "0 mm", "body_width", "ob_xb_main_l", [("ob_xb_front_x", "-46 mm"), ("ob_xb_wrist_x", "ob_xb_wrist_y")]),
    # fore: across the socket walls and through the main body's front key (locks the joint), and one ahead of the
    # harness boss (Darren 2026-12-08)
    ("fore", "0 mm", "body_width", "ob_xb_main_l", [("ob_fk_x", "front_tongue_y"), ("ob_xb_nose_x", "-32 mm")]),
    # rear: two in the core, one in the comb beam above the window (Darren 2026-12-08)
    ("rear", "cast_z", "butt_w", "ob_xb_rear_l", [("rear_split - 64 mm", "ob_xb_y"), ("rear_split - 107 mm", "ob_xb_y"),
                                                  ("ob_xb_comb_x", "ob_xb_comb_y")]),
    # rear joint bolt (flipped joint): across the rear stock's socket walls and through the main body's key
    ("rear", "cast_z", "ob_xb_key_w", "ob_xb_key_l", [("ob_rk_x", "rear_tongue_y")]),
)
# (label, prefix, parts the tube passes through)
TUBES = (("front_tube", "ob_ft", ("main", "fore")), ("rear_tube", "ob_rt", ("main", "rear")))


def settings(b):
    return {"option_b": P.OPTION_B}


def build(b):
    if not P.OPTION_B:
        return
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    o = b.occs
    # tube bores, one per half, cut into each part the tube passes through
    for label, pre, keys in TUBES:
        for key in keys:
            with b.at(o[key]):
                sk = b.yz_sketch(f"{label}_bore", f"{pre}_x0")      # sketch x = -Z, y = Y, normal +X
                # bonded (epoxy) in the main body, slide fit in the part that comes off, so the joint stays serviceable
                # (F-06) in the removable part the face-side tube's bore is printed undersize and reamed to a close
                # sliding fit; the mag-side one gets ob_tube_play so the pair does not bind
                for sg in ("+", "-"):
                    if key == "main":
                        bore = f"{pre}_bore"
                    elif (sg == "+") == (b.pv("face_side") > 0):
                        bore = f"{pre}_d - ob_ream"
                    else:
                        bore = f"{pre}_d + ob_tube_play"
                    b.circle(sk, f"-({sg} {pre}_z)", f"{pre}_y", bore)
                b.done(sk)
            b.extrude(o[key], b.profiles(sk), CUT, dist=f"{pre}_len", name=f"{label}_bore")
    # the bought tubes themselves (hardware_tubes, aluminium), for reading the layout
    tubes = o["tubes"]
    for label, pre, _ in TUBES:
        sk = b.yz_sketch(label, f"{pre}_x0")
        for sg in ("+", "-"):
            b.circle(sk, f"-({sg} {pre}_z)", f"{pre}_y", f"{pre}_d")
            b.circle(sk, f"-({sg} {pre}_z)", f"{pre}_y", f"{pre}_d - 2 * {pre}_wall")
        b.done(sk)
        ro, ri = b.ev(f"{pre}_d") / 2, b.ev(f"{pre}_d - 2 * {pre}_wall") / 2
        ring = [pr for pr in b.profiles(sk) if abs(pr.areaProperties().area - math.pi * (ro * ro - ri * ri)) < 1e-3]
        if len(ring) != 2:
            raise RuntimeError(f"option_b: {label}: expected 2 tube sections, got {len(ring)}")
        for pr in ring:
            b.extrude(tubes, [pr], NEW, dist=f"{pre}_len", name=label)
    # cross bolts: clearance hole right through, head counterbore on the face side, captive nut pocket on the other
    s = 1 if b.pv("face_side") > 0 else -1
    for key, zc, w, length, spots in XBOLTS:
        occ = o[key]
        body = occ.component.bRepBodies.item(0)
        for i, (x, y) in enumerate(spots):
            tag = f"{key}_xbolt_{i + 1}"
            v0 = body.volume
            cb = f"({w}) - ({length}) - 1 mm"                       # head seat depth below the face
            with b.at(occ):
                sk = b.sketch(f"{tag}_hole")
                b.circle(sk, x, y, "cap_screw_d")
                b.done(sk)
                sk2 = b.sketch(f"{tag}_cbore")
                b.circle(sk2, x, y, "cap_head_d + 1 mm")
                b.done(sk2)
                sk3 = b.sketch(f"{tag}_nut")
                b.hexagon(sk3, x, y, "m5_nut_af + 0.3 mm")
                b.done(sk3)
            b.extrude(occ, sk.profiles.item(0), CUT, start=f"{zc} - ({w}) / 2 - 1 mm", dist=f"({w}) + 2 mm", name=f"{tag}_hole")
            b.extrude(occ, sk2.profiles.item(0), CUT, start=f"{zc} + {s} * (({w}) / 2 + 1 mm)", dist=f"-{s} * ({cb} + 1 mm)",
                      name=f"{tag}_cbore")
            b.extrude(occ, sk3.profiles.item(0), CUT, start=f"{zc} - {s} * (({w}) / 2 + 1 mm)", dist=f"{s} * (2 mm + m5_nut_m)",
                      name=f"{tag}_nut")
            # a bolt that crosses a cavity removes less than its full volume: say so (soft, the build still passes)
            W, CB, NM = b.ev(w), b.ev(cb), b.ev("1 mm + m5_nut_m")
            rh, rc, af = b.ev("cap_screw_d") / 2, b.ev("cap_head_d + 1 mm") / 2, b.ev("m5_nut_af + 0.3 mm")
            hexa = math.sqrt(3) / 2 * af * af
            want = math.pi * rh * rh * (W - CB - NM) + math.pi * rc * rc * CB + hexa * NM
            got = v0 - body.volume
            if abs(got - want) > 0.03 * want and x not in ("ob_rk_x", "ob_fk_x"):   # key bolts cross their socket by design
                b.notes.append(f"option B {tag}: removed {got * 1000:.0f} mm3 of {want * 1000:.0f} (crosses a cavity or face)")
    # the key bolts also pass through the main body's keys
    main = o["main"]
    for lab, kx, ky, kw in (("rear", "ob_rk_x", "rear_tongue_y", "rear_tongue_width"),
                            ("front", "ob_fk_x", "front_tongue_y", "front_tongue_width")):
        with b.at(main):
            sk = b.sketch(f"{lab}_key_bolt_hole")
            b.circle(sk, kx, ky, "cap_screw_d")
            b.done(sk)
        b.extrude(main, sk.profiles.item(0), CUT, sym=f"{kw} + 4 mm", name=f"{lab}_key_bolt_hole")
    # prone-strap tie-off as a connector (Darren 2026-12-08): an 8 x 1 aluminium tube across both halves of the butt toe,
    # trapped between 2 mm printed lips; its 6 mm bore is the strap hole, the printed lips keep their rounded rims
    rear = o["rear"]
    with b.at(rear):
        sk = b.sketch("strap_dowel_bore")
        b.circle(sk, "strap_hole_x", "strap_hole_y", "ob_rt_bore")
        b.done(sk)
    b.extrude(rear, sk.profiles.item(0), CUT, start="cast_z - (butt_w / 2 - ob_sd_lip)", dist="butt_w - 2 * ob_sd_lip",
              name="strap_dowel_bore")
    sk = b.sketch("strap_dowel")
    b.circle(sk, "strap_hole_x", "strap_hole_y", "ob_rt_d")
    b.circle(sk, "strap_hole_x", "strap_hole_y", "ob_rt_d - 2 * ob_rt_wall")
    b.done(sk)
    ro, ri = b.ev("ob_rt_d") / 2, b.ev("ob_rt_d - 2 * ob_rt_wall") / 2
    ring = [pr for pr in b.profiles(sk) if abs(pr.areaProperties().area - math.pi * (ro * ro - ri * ri)) < 1e-3]
    b.extrude(tubes, ring, NEW, start="cast_z - ob_sd_len / 2", dist="ob_sd_len", name="strap_dowel")
    # split each segment on its centre plane; the hidden butt is left whole
    for key in ("rear", "main", "fore"):
        occ = o[key]
        comp = occ.component
        with b.at(occ):
            tool = b.offset_plane(f"{key}_centre_plane", "cast_z" if key == "rear" else "0 mm")
        body = comp.bRepBodies.item(0)
        feats = comp.features.splitBodyFeatures
        inp = feats.createInput(body, tool, True)
        f = feats.add(inp)
        f.name = f"{key}_halves"
        if comp.bRepBodies.count != 2:
            b.problems.append(f"option B: {comp.name} split into {comp.bRepBodies.count} bodies, not 2")
        for bd in comp.bRepBodies:
            zc = (bd.boundingBox.minPoint.z + bd.boundingBox.maxPoint.z) / 2
            bd.name = f"{comp.name}_{'right' if zc > b.ev('cast_z' if key == 'rear' else '0 mm') else 'left'}_half"
    # rigid joint: the tubes move with the main body
    joint(b, o["main"], tubes, "tubes_to_main")


def joint(b, a, c, name):
    """As-built rigid joint between two part occurrences (both already sit where they were built)."""
    js = b.root.asBuiltJoints
    inp = js.createInput(a, c, None)
    inp.setAsRigidJointMotion()
    j = js.add(inp)
    j.name = name
    return j
