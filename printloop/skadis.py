"""IKEA SKÅDIS hanging clip, shared by every pegboard mount.

The clip passes from the front through a slot in the mount's plate, then through
the board, and its tab drops behind the board. It prints lying on its side, so
the layers run along the hook. Board numbers are nominal (not yet measured on
Darren's board): 5 x 15 mm vertical slots, 5 mm thick, 40 mm between neighbouring
slots in a row.
"""

from build123d import *

PARAMS = {
    "board_t": 5.0,
    "slot_w": 5.0,
    "slot_h": 15.0,
    "slot_pitch": 40.0,
    "clip_w": 4.6,       # across the board slot
    "plate_t": 4.0,      # mount plate the clip passes through
    "shank_h": 6.0,
    "tab_h": 7.0,        # hangs down behind the board
    "tab_t": 3.0,
    "board_play": 0.4,
    "head_t": 3.0,
    "head_h": 18.0,
    "slot_clear": 0.3,   # total clearance of the plate slot around the clip
}


def plate_slot(p: dict) -> tuple[float, float]:
    """(width, height) of the slot the mount plate needs; the hook must pass through it."""
    c = p["slot_clear"]
    return p["clip_w"] + c, p["shank_h"] + p["tab_h"] + c


def clip(p: dict):
    """Side profile in XY (x = depth into the board, y = up), extruded across the slot.

    The shank's top is y=0: the plate slot's top edge rests there.
    """
    if p["shank_h"] + p["tab_h"] >= p["slot_h"]:
        raise ValueError("hook is too tall to pass through the board slot")
    tab_x = p["plate_t"] + p["board_t"] + p["board_play"]
    end = tab_x + p["tab_t"]
    bottom = -(p["shank_h"] + p["tab_h"])
    up = (p["head_h"] + bottom) / 2  # head overlaps the plate slot equally top and bottom
    pts = [(-p["head_t"], up), (0, up), (0, 0), (end, 0), (end, bottom),
           (tab_x, bottom), (tab_x, -p["shank_h"]), (0, -p["shank_h"]),
           (0, up - p["head_h"]), (-p["head_t"], up - p["head_h"])]
    with BuildPart() as part:
        with BuildSketch():
            Polygon(*pts, align=None)
        extrude(amount=p["clip_w"])
    return part.part
