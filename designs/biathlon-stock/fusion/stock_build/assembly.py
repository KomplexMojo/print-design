"""Assembly: the operations that need more than one part, run after every part is built and rebuilt whenever any part
is. The hand stop is nested under the forestock (what lies inside the forend is cut away), the main body gets the
pocket the lower unit plugs into (cut with the lower unit's final shape), the FUSE_* switches join the printed
pieces, and every part gets its colour. The rear stock that BUTT_TYPE does not pick is hidden."""

import adsk.fusion

from . import params as P

NAME = "assembly"
OWNS = ()
DEPENDS = ("rear_stock", "main_body", "forestock", "hand_stop", "lower_unit", "action_cradle", "bungee_clamp",
           "hardware", "marking")


def settings(b):
    return {"fuse": [P.FUSE_BLOCK, P.FUSE_ACTION, P.FUSE_HANDSTOP]}


def build(b):
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    o, body = b.occs, b.body
    b.combine((o["hstop"], body("hstop")), [(o["fore"], body("fore"))], CUT, "hand_stop_nest")
    # the stock gets a pocket that matches everything the lower unit pushes up into it (plate, guard leg, grip top)
    b.combine((o["main"], body("main")), [(o["block"], body("block"))], CUT, "lower_pocket")
    if P.FUSE_BLOCK:
        b.combine((o["main"], body("main")), [(o["block"], body("block"))], JOIN, "lower_unit_fused", keep=False)
    if P.FUSE_ACTION:
        b.combine((o["main"], body("main")), [(o["action"], body("action"))], JOIN, "action_cradle_fused", keep=False)
    if P.FUSE_HANDSTOP:
        # every piece of the hand stop: the nest cut can leave it in more than one body (option C's mag pad reaches
        # down beside the belly facet), and all of them belong to the forestock
        hs_bodies = [o["hstop"].component.bRepBodies.item(i) for i in range(o["hstop"].component.bRepBodies.count)]
        b.combine((o["fore"], body("fore")), [(o["hstop"], hb) for hb in hs_bodies], JOIN, "hand_stop_fused", keep=False)
    # option B (per-component layout): the main body is grounded and every other part is held to it, or to the part
    # it mounts on, by an as-built rigid joint, so the parts stay together when any one of them is moved
    from .option_b import joint
    o["main"].isGrounded = True
    for a, c in (("main", "rear"), ("main", "rear_alt"), ("main", "fore"), ("main", "action"), ("main", "block"),
                 ("fore", "hstop"), ("rear", "ccover"), ("main", "hw"), ("main", "layout")):
        if a in o and c in o:        # a build option leaves out the parts it does not use (hidden butt, tubes, beams)
            joint(b, o[a], o[c], f"{c}_to_{a}")
    b.colour(o)
    if "rear_alt" in o:
        o["rear_alt"].isLightBulbOn = False      # r58: the other butt is kept, hidden (not exported or rendered)
