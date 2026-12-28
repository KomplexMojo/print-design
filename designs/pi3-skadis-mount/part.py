"""pi3-skadis-mount: see brief.md.

Plate prints flat, back (pegboard side) on the bed, Pi standoffs up. The two
clips print lying on their sides. x = along the Pi (USB/Ethernet to the right),
y = up on the pegboard (micro USB power edge at the bottom).
"""

from build123d import *

from printloop import skadis

REVISION = 1
MATERIAL = "PETG"
SLICE_PROFILE = "petg"

PARAMS = {
    **skadis.PARAMS,
    "pi_w": 85.0,
    "pi_h": 56.0,
    "hole_inset": 3.5,
    "hole_dx": 58.0,
    "hole_dy": 49.0,
    "standoff_d": 6.0,
    "standoff_h": 6.0,
    "pilot_d": 2.2,       # M2.5 screw cuts its own thread
    "pilot_depth": 8.0,
    "margin": 1.0,        # plate beyond the board at the sides and bottom
    "ear_h": 21.0,        # strip above the Pi that takes the clips
    "corner_r": 3.0,
    "window_w": 42.0,
    "window_h": 30.0,
    "foot_chamfer": 0.4,
}


def build(p: dict = PARAMS):
    w = p["pi_w"] + 2 * p["margin"]
    h = p["pi_h"] + p["margin"] + p["ear_h"]
    x0, y0 = -p["pi_w"] / 2, -p["pi_h"] / 2  # Pi's lower-left corner
    holes = [(x0 + p["hole_inset"] + i * p["hole_dx"], y0 + p["hole_inset"] + j * p["hole_dy"])
             for i in (0, 1) for j in (0, 1)]
    slot_w, slot_h = skadis.plate_slot(p)
    ear_mid = p["pi_h"] / 2 + p["ear_h"] / 2
    with BuildPart() as plate:
        with BuildSketch():
            with Locations((0, (p["ear_h"] - p["margin"]) / 2)):
                RectangleRounded(w, h, p["corner_r"])
            with Locations((x0 + p["hole_inset"] + p["hole_dx"] / 2, 0)):
                RectangleRounded(p["window_w"], p["window_h"], p["corner_r"], mode=Mode.SUBTRACT)
            with Locations(*[(s * p["slot_pitch"] / 2, ear_mid) for s in (-1, 1)]):
                Rectangle(slot_w, slot_h, mode=Mode.SUBTRACT)
        extrude(amount=p["plate_t"])
        chamfer(plate.faces().sort_by(Axis.Z)[0].outer_wire().edges(), p["foot_chamfer"])
        with Locations(*[(x, y, p["plate_t"]) for x, y in holes]):
            Cylinder(p["standoff_d"] / 2, p["standoff_h"], align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*[(x, y, p["plate_t"] + p["standoff_h"]) for x, y in holes]):
            Hole(radius=p["pilot_d"] / 2, depth=p["pilot_depth"])
    clip = skadis.clip(p)
    return {"plate": plate.part, "clip_a": clip, "clip_b": clip}


if __name__ == "__main__":
    try:
        from ocp_vscode import show
        show(*build().values())
    except ImportError:
        for name, part in build().items():
            print(name, part.bounding_box())
