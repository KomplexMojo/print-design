"""Skeleton: the shared side-outline sketch with the two split lines (three regions: rear stock, main body, forestock),
and the swept-fork variant of the outline (r58). Every outer part extrudes its region from here, so the parts meet
with the same section at each joint. Changing it rebuilds the rear stock, main body and forestock."""

from . import outline as O

NAME = "skeleton"
OWNS = ()
DEPENDS = ()


def build(b):
    P = O.outline_points()
    sk = b.sketch("skeleton_outline")
    b.poly(sk, P, arcs={0: "top_hook_radius", 20: "hook_radius", 21: "buttplate_curve_radius"})
    for xs in ("rear_split", "front_split"):
        b.poly(sk, [(xs, "sight_line_above_bore + 60 mm"), (xs, "-ibu_depth_max - 60 mm")], closed=False)
    b.done(sk)
    assert len(regions(b)) == 3
    # swept fork (r58): the same outline with the underside from the wrist heel replaced by the level core line and
    # the lower arm's arc into the hook root; only its rear region is used
    PF = O.fork_points()
    sk = b.sketch("fork_outline")
    b.poly(sk, PF, arcs={0: "top_hook_radius", 18: ("fork_arm_r", b.away(PF[18], PF[19], fork_centre(b))),
                         21: "hook_radius", 22: "buttplate_curve_radius"})
    b.poly(sk, [("rear_split", "sight_line_above_bore + 60 mm"), ("rear_split", "-ibu_depth_max - 60 mm")], closed=False)
    b.done(sk)


def fork_centre(b):
    return (b.ev("fork_cx"), b.ev("fork_cy"))


def regions(b):
    """(rear, main, fore) profiles of the skeleton outline, rear first."""
    sk = b.root.sketches.itemByName("skeleton_outline")
    regs = sorted(b.profiles(sk), key=lambda pr: pr.boundingBox.minPoint.x)
    assert len(regs) == 3, f"expected 3 outline regions, got {len(regs)}"
    return regs


def fork_region(b):
    sk = b.root.sketches.itemByName("fork_outline")
    return min(b.profiles(sk), key=lambda pr: pr.boundingBox.minPoint.x)
