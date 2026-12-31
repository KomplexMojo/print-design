"""camera-skadis-mount: see brief.md.

Plate prints flat, back on the bed. The camera board slides down between two
grooved rails and rests on a stop at each bottom corner; the ribbon leaves
downward between them. x = across, y = up, z = out of the wall.
"""

from build123d import *

from printloop import skadis

REVISION = 1
MATERIAL = "PETG"
SLICE_PROFILE = "petg"

PARAMS = {
    **skadis.PARAMS,
    "cam_w": 25.0,        # Pi camera v1 (OV5647) outline; clones can differ
    "cam_h": 23.9,
    "pcb_t": 1.0,
    "side_clear": 0.25,
    "groove_extra": 0.3,  # groove height beyond the board thickness
    "back_gap": 5.0,      # room behind the board for the ribbon connector
    "ledge": 1.2,         # support under each side edge
    "lip": 1.0,           # front overlap of each side edge (mounting holes start ~1 mm in)
    "lip_t": 1.0,
    "rail_wall": 2.0,
    "stop_h": 2.5,
    "stop_w": 2.5,        # inward from each side, clear of the ribbon
    "plate_w": 50.0,
    "body_h": 32.0,
    "ear_h": 21.0,
    "corner_r": 3.0,
    "foot_chamfer": 0.4,
}


def build(p: dict = PARAMS):
    half = p["cam_w"] / 2
    inner = half + p["side_clear"]
    outer = inner + p["rail_wall"]
    z0 = p["plate_t"]
    g0 = z0 + p["back_gap"]                  # board's back face
    g1 = g0 + p["pcb_t"] + p["groove_extra"]
    tip_z = g1 + p["lip"] + p["side_clear"]  # 45 degree underside, so no support
    rail = [(half - p["ledge"], z0), (outer, z0), (outer, tip_z + p["lip_t"]),
            (half - p["lip"], tip_z + p["lip_t"]), (half - p["lip"], tip_z),
            (inner, g1), (inner, g0), (half - p["ledge"], g0)]
    slot_w, slot_h = skadis.plate_slot(p)
    ear_mid = p["body_h"] / 2 + p["ear_h"] / 2
    y_bot = -p["cam_h"] / 2
    with BuildPart() as plate:
        with BuildSketch():
            with Locations((0, p["ear_h"] / 2)):
                RectangleRounded(p["plate_w"], p["body_h"] + p["ear_h"], p["corner_r"])
            with Locations((-p["slot_pitch"] / 2, ear_mid), (p["slot_pitch"] / 2, ear_mid)):
                Rectangle(slot_w, slot_h, mode=Mode.SUBTRACT)
        extrude(amount=p["plate_t"])
        chamfer(plate.faces().sort_by(Axis.Z)[0].outer_wire().edges(), p["foot_chamfer"])
        for s in (-1, 1):
            # rail side profile in XZ, run up the height of the board
            with BuildSketch(Plane.XZ.offset(-(p["cam_h"] / 2))):
                Polygon(*[(s * x, z) for x, z in rail], align=None)
            extrude(amount=p["cam_h"] + p["stop_h"])
            # stop under the bottom corner
            with Locations((s * (inner - p["stop_w"] / 2), y_bot - p["stop_h"] / 2, z0)):
                Box(p["stop_w"], p["stop_h"], g1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    clip = skadis.clip(p)
    return {"plate": plate.part, "clip_a": clip, "clip_b": clip}


if __name__ == "__main__":
    for name, part in build().items():
        print(name, part.bounding_box())
