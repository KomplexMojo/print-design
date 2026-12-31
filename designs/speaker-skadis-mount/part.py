"""speaker-skadis-mount: see brief.md.

Plate prints flat, back on the bed; the two C-shaped cradles rise straight up,
so nothing overhangs. x = across the board, y = up. Each speaker pushes into its
cradle from the front; the cable leaves through the opening at the top.
"""

import math

from build123d import *

from printloop import fits, skadis

REVISION = 1
MATERIAL = "PETG"
SLICE_PROFILE = "petg"

PARAMS = {
    **skadis.PARAMS,
    "speaker_d": 40.0,   # listing: 40 x 40 x 23 mm, not yet measured
    "cradle_wall": 2.4,
    "cradle_depth": 22.0,
    "opening_w": 20.0,   # gap at the top: lets the cradle flex and the cable out
    "gap": 4.0,          # between the two cradles
    "plate_margin": 2.0,
    "ear_h": 21.0,
    "corner_r": 3.0,
    "foot_chamfer": 0.4,
}


def cradle(p: dict, height: float):
    ri = fits.hole(p["speaker_d"], "slide") / 2
    ro = ri + p["cradle_wall"]
    with BuildPart() as c:
        with BuildSketch():
            Circle(ro)
            Circle(ri, mode=Mode.SUBTRACT)
            with Locations((0, ro)):
                Rectangle(p["opening_w"], 2 * (ro - ri * math.cos(math.asin(p["opening_w"] / 2 / ri))) + 1,
                          mode=Mode.SUBTRACT)
        extrude(amount=height)
    return c.part


def build(p: dict = PARAMS):
    ro = fits.hole(p["speaker_d"], "slide") / 2 + p["cradle_wall"]
    pitch = 2 * ro + p["gap"]
    w = pitch + 2 * ro + 2 * p["plate_margin"]
    body_h = 2 * ro + 2 * p["plate_margin"]
    slot_w, slot_h = skadis.plate_slot(p)
    ear_mid = body_h / 2 + p["ear_h"] / 2
    with BuildPart() as plate:
        with BuildSketch():
            with Locations((0, p["ear_h"] / 2)):
                RectangleRounded(w, body_h + p["ear_h"], p["corner_r"])
            # clips 2 board pitches apart
            with Locations((-p["slot_pitch"], ear_mid), (p["slot_pitch"], ear_mid)):
                Rectangle(slot_w, slot_h, mode=Mode.SUBTRACT)
        extrude(amount=p["plate_t"])
        chamfer(plate.faces().sort_by(Axis.Z)[0].outer_wire().edges(), p["foot_chamfer"])
        for x in (-pitch / 2, pitch / 2):
            add(cradle(p, p["cradle_depth"]).moved(Location((x, 0, p["plate_t"]))))
    clip = skadis.clip(p)
    return {"plate": plate.part, "clip_a": clip, "clip_b": clip}


if __name__ == "__main__":
    for name, part in build().items():
        print(name, part.bounding_box())
