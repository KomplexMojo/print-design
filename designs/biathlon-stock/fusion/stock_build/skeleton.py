"""Skeleton: the shared side-outline sketch with the two split lines (three regions: rear stock, main body, forestock),
and the swept-fork variant of the outline (r58).

Option B (per-component sketches): the layout component holds the master copy of both outlines for reference. Each
outer part draws its own copy of the outline inside its own component (regions() / fork_region(), from the same
parameter expressions, so every copy is identical) and extrudes its region from that copy, so the parts still meet
with the same section at each joint. Changing it rebuilds the rear stock, main body and forestock."""

from . import outline as O

NAME = "skeleton"
OWNS = ("layout",)
DEPENDS = ()


def build(b):
    draw_outline(b)
    draw_fork(b)


def draw_outline(b):
    P = O.outline_points()
    sk = b.sketch("skeleton_outline")
    b.poly(sk, P, arcs={0: "top_hook_radius", 20: "hook_radius", 21: "buttplate_curve_radius"})
    for xs in ("rear_split", "front_split"):
        b.poly(sk, [(xs, "sight_line_above_bore + 60 mm"), (xs, "-ibu_depth_max - 60 mm")], closed=False)
    b.done(sk)
    assert sk.profiles.count == 3, f"expected 3 outline regions, got {sk.profiles.count}"
    return sk


def draw_fork(b):
    # swept fork (r58): the same outline with the underside from the wrist heel replaced by the level core line and
    # the lower arm's arc into the hook root; only its rear region is used
    PF = O.fork_points()
    sk = b.sketch("fork_outline")
    b.poly(sk, PF, arcs={0: "top_hook_radius", 18: ("fork_arm_r", b.away(PF[18], PF[19], fork_centre(b))),
                         21: "hook_radius", 22: "buttplate_curve_radius"})
    b.poly(sk, [("rear_split", "sight_line_above_bore + 60 mm"), ("rear_split", "-ibu_depth_max - 60 mm")], closed=False)
    b.done(sk)
    return sk


def fork_centre(b):
    return (b.ev("fork_cx"), b.ev("fork_cy"))


def _own(b, name, draw):
    """The named outline sketch in the current part's component, drawn there on first use."""
    return b.home.sketches.itemByName(name) or draw(b)


def regions(b):
    """(rear, main, fore) profiles of the current part's copy of the outline, rear first."""
    sk = _own(b, "skeleton_outline", draw_outline)
    regs = sorted(b.profiles(sk), key=lambda pr: pr.boundingBox.minPoint.x)
    assert len(regs) == 3, f"expected 3 outline regions, got {len(regs)}"
    return regs


def fork_region(b):
    sk = _own(b, "fork_outline", draw_fork)
    return min(b.profiles(sk), key=lambda pr: pr.boundingBox.minPoint.x)
