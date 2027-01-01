"""raven-familiar: see brief.md. CONCEPT stage, not yet split for printing.

Assembled pose: Z up, -Y is the front (viewer). The head is turned so the beak
points to +X and one eye (the camera) looks straight ahead along -Y.
"""

from build123d import *

REVISION = 1
MATERIAL = "PLA"
SLICE_PROFILE = None

PARAMS = {
    "wall": 3.0,
    "beak_wall": 1.6,
    "head_tilt": 10.0,      # deg, beak dips; rotation about the eye axis keeps the camera level
    "head_z": 328.0,
    "head_half": (50.0, 40.0, 41.0),   # along beak, front-back, up-down
    "beak_len": 88.0,
    "eye_at": (13.0, 9.0),  # head-local (x, z) of the camera eye
    "eye_hole_d": 13.0,
    "grille_d": 4.0,
}

# (z, half-width, half-depth, y-centre)
BODY = [(105, 30, 30, 22), (125, 56, 60, 13), (160, 73, 77, 3), (200, 76, 75, -1),
        (240, 64, 62, -3), (270, 49, 48, -4), (296, 40, 40, -3), (316, 33, 33, -3)]

# Component envelopes: (size x, y, z), centre. Sources are in brief.md.
# Anything marked guess there must be measured before the interior is designed.
COMPONENTS = {
    "ups_3s": ((93, 60, 28), (0, 6, 153)),
    "pi_3b": ((56, 19, 85), (0, 10, 228)),
    "mic_receiver": ((18, 14, 45), (41, 8, 215)),
    "usb_power": ((20, 18, 40), (-42, 8, 210)),
    "speaker": ((45, 35, 45), (0, -47, 205)),
    "cable_coil": ((62, 22, 62), (0, 43, 205)),
}
CAMERA = (25, 7, 24)        # board + lens, x, y, z
MIC_TX = (36, 17, 13)       # transmitter board + battery, along beak


def _loft_z(rows, shrink=0.0):
    faces = [(Plane.XY.offset(z) * Pos(0, yc) * Ellipse(a - shrink, b - shrink)).face()
             for z, a, b, yc in rows]
    return loft(faces)


def _head_frame(p):
    return Pos(0, -3, p["head_z"]) * Rot(0, p["head_tilt"], 0)


def _loft_x(rows):
    """rows of (x, half-width y, half-height z, z-centre)."""
    faces = [(Plane.YZ.offset(x) * Pos(0, zc) * Ellipse(w, h)).face() for x, w, h, zc in rows]
    return loft(faces)


def _head_rows(p, shrink=0.0):
    a, b, c = p["head_half"]
    stations = [(-1.16, .08, .10, -14), (-1.11, .27, .34, -13), (-1.0, .48, .58, -10), (-.75, .78, .82, -5), (-.35, .98, .98, -1),
                (.1, 1.0, 1.0, 0), (.5, .88, .86, -1), (.82, .62, .66, -3), (1.0, .42, .52, -5)]
    return [(s * (a - shrink), b * w - shrink, c * h - shrink, zc) for s, w, h, zc in stations]


def _beak(p, shrink=0.0):
    x0, n = p["head_half"][0] - 16, p["beak_len"] + 16
    stations = [(0, 18, 24, -4), (.3, 15.5, 22, -3), (.55, 12, 16.5, -3),
                (.8, 8.5, 11.5, -6), (.94, 4.5, 6.5, -10), (1.0, 1.8, 2.2, -13)]
    rows = [(x0 + s * n, w - shrink, h - shrink, zc) for s, w, h, zc in stations
            if min(w, h) - shrink > 1]
    return _loft_x(rows)


def camera_box(p):
    ex, ez = p["eye_at"]
    front = -p["head_half"][1] + 11
    return _head_frame(p) * Pos(ex, front + CAMERA[1] / 2, ez) * Box(*CAMERA)


def mic_box(p):
    return _head_frame(p) * Pos(p["head_half"][0] - 4, 0, -4) * Box(*MIC_TX)


def head_cavity(p):
    return _head_frame(p) * (_loft_x(_head_rows(p, p["wall"])) + _beak(p, p["beak_wall"]))


def body_cavity(p):
    return _loft_z(BODY, p["wall"])


def component_boxes(p):
    boxes = {n: Pos(*c) * Box(*s) for n, (s, c) in COMPONENTS.items()}
    boxes["camera"], boxes["mic_tx"] = camera_box(p), mic_box(p)
    return boxes


def fit_report(p=PARAMS):
    """mm^3 of each component envelope that pokes outside its cavity."""
    head, body = head_cavity(p), body_cavity(p)
    out = {}
    for name, box in component_boxes(p).items():
        cav = head if name in ("camera", "mic_tx") else body
        inside = box & cav
        out[name] = round(box.volume - (inside.volume if inside else 0.0), 1)
    return out


def _wing(side):
    pts = [(56, -13, 268, 5, 10), (66, -18, 250, 10, 24), (80, 4, 215, 12, 44), (80, 26, 170, 11, 40),
           (62, 56, 125, 8, 28), (40, 88, 88, 4, 12)]
    return loft([(Plane.XY.offset(z) * Pos(side * x, y) * Ellipse(a, b)).face()
                 for x, y, z, a, b in reversed(pts)])


def _tail():
    pts = [(48, 162, 30, 24), (88, 128, 36, 14), (130, 88, 33, 9), (168, 42, 30, 5)]
    return loft([(Plane.XZ.offset(-y) * Pos(0, z) * Ellipse(a, b)).face() for y, z, a, b in pts])


def _rod(a, b, r):
    d = Vector(*b) - Vector(*a)
    return Solid.make_cylinder(r, d.length, Plane(origin=a, z_dir=d)) + Pos(*b) * Sphere(r)


def _leg(side):
    ankle = (side * 34, -12, 68)
    leg = _rod((side * 30, 6, 135), ankle, 7.5)
    for toe in [(side * 58, -40, 58), (side * 36, -46, 58), (side * 14, -38, 58), (side * 36, 24, 58)]:
        leg += _rod(ankle, toe, 5.0)
    return leg


def _perch():
    rows = [(-140, 30, 24, 30), (-95, 40, 31, 34), (-40, 34, 28, 32), (20, 42, 32, 34),
            (80, 33, 29, 33), (135, 39, 33, 37)]
    log = _loft_x(rows)
    return log + Pos(0, 45, 5) * extrude(Ellipse(120, 105), amount=10, both=False).moved(Pos(0, 0, -5))


def build(p: dict = PARAMS):
    """Assembled concept, one solid group per future printed piece."""
    cav_body = body_cavity(p)
    body = _loft_z(BODY) - cav_body
    hb = _head_frame(p)
    outer_head = hb * _loft_x(_head_rows(p))
    head = outer_head - head_cavity(p) - cav_body
    body -= outer_head

    ex, ez = p["eye_at"]
    hole = Pos(ex, -p["head_half"][1], ez) * Rot(90, 0, 0) * Cylinder(p["eye_hole_d"] / 2, 30)
    ring = Pos(ex, -p["head_half"][1] + 2.5, ez) * Rot(90, 0, 0) * Torus(p["eye_hole_d"] / 2 + 2.0, 2.6)
    head = head + hb * ring - hb * hole - head_cavity(p)

    for i in range(-2, 3):
        for k in range(-2, 3):
            if abs(i) + abs(k) <= 3:
                body -= Pos(i * 7, -68, 205 + k * 7) * Rot(90, 0, 0) * Cylinder(p["grille_d"] / 2, 30)

    beak = hb * (_beak(p) - _beak(p, p["beak_wall"])) - outer_head
    gape = hb * Pos(p["head_half"][0] + p["beak_len"] / 2, 0, -8) * Rot(0, 5, 0) * Box(p["beak_len"] - 8, 60, 1.2)
    beak -= gape

    return {
        "body": body,
        "head": head,
        "beak": beak,
        "wing_l": _wing(-1) - _loft_z(BODY),
        "wing_r": _wing(1) - _loft_z(BODY),
        "tail": _tail() - _loft_z(BODY),
        "legs": _leg(-1) + _leg(1) - _loft_z(BODY),
        "perch": _perch() - _leg(-1) - _leg(1),
    }
