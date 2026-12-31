"""bed-plug: positive of Darren's wooden 1827F stock inlet, to check tonight's caliper readings. See brief.md.

Like the putty cast: the bed piece sits in the wood on its curve and its two bolt-hole pins; the mag, trigger and
safety plugs drop through windows in its deck and hang from flanges, so each feature can be tried on its own. A plug
that is too deep lifts its flange off the deck; a plug that is too big won't go in.

Frame (stock design frame): X forward along the bore with 0 at the FRONT BEDDING BOLT HOLE centre (so a reading
"d mm behind the front bolt" is X = -d), Y up from the bore, Z to the shooter's right. Bolt side is -Z.
Each piece is returned turned for printing: deck / flange down on the plate (design +Y -> print -Z).
"""

import json
from pathlib import Path

from build123d import *

from printloop import fits

REVISION = 2
MATERIAL = "PETG"
SLICE_PROFILE = None

# mm. Wooden stock readings 2026-12-28 (project memory gauge-profiles, later bullets win); "scan" = November factory scan.
PARAMS = {
    "clear": 0.3,              # plug under the wood, a side (Darren card 2026-12-29)
    # bed
    "bed_d": 30.19,            # calipers (gauge ~30)
    "chan_d": 28.0,            # barrel channel ahead of the step
    "step_d": 10.0,            # step to the channel: 10 ahead of the front bolt (calipers 9.99 / 10.53)
    "nose_len": 20.0,          # channel stub ahead of the step
    "bed_end_d": 182.0,        # rear of the bed (scan: inlet ends ~184 behind the front bolt)
    "deck_t": 4.0, "deck_gap": 1.0,                 # deck sits deck_gap above the wood top (~Y -1)
    "deck_z_bolt": -30.0, "deck_z_right": 17.0,     # deck edges (bolt side carries the safety scale)
    "deck_r": 3.0,
    # bedding bolt holes (front round pin; rear pin narrowed along X for the 84.3-85.1 spacing)
    "hole_d": 6.8, "bolt_spacing": 84.7, "spacing_tol": 0.4, "pin_len": 5.0,
    # recoil bar: 5.24 x 20.47, 3.5 proud; centre 74.83 (calipers, front bolt) or 75.83 (by eye, rear bolt)
    "bar_t": 5.24, "bar_len": 20.47, "bar_proud": 3.5, "bar_d_min": 74.83, "bar_d_max": 75.83,
    # r2 (Darren card 2026-12-31): mag and trigger plugs follow the November scan's outlines (scan/outlines.json,
    # cut by scan/make_outlines.py). Each band is (top, bottom) in mm below the bed bottom; bottoms stop short of the
    # wood's ledges and of the two unknowns (lower mag opening below ~15, trigger nose floor 14.9 or ~28).
    "mag_bands": {"mag_A0": (0.0, 4.5), "mag_A": (4.5, 10.9), "mag_B": (10.9, 14.0)},
    "trig_bands": {"trig_A": (0.0, 14.0), "trig_B": (14.0, 16.5), "trig_C": (16.5, 25.5), "trig_D": (25.5, 33.0)},
    "band_overlap": 0.5,       # each lower band runs this far up into the one above so the stack fuses
    "trig_flange_z_bolt": 1.3, # trigger flange margin on the bolt side (clears the safety tab flange)
    # safety notch, bolt side: 23 long, 12 deep from the wall top (~Y -1); front 95.5 (calipers) or 100 (scan)
    "saf_len": 17.0, "saf_front_d": 100.75, "saf_slide": 3.0,
    "saf_floor_y": -13.0, "saf_z_in": 16.25, "saf_z_out": 19.35,
    "flange_t": 2.0, "flange_m": 3.0,
    "tick_w": 0.4, "tick_depth": 0.6,
}


def _box(x0, x1, y0, y1, z0, z1, r=0.0):
    """Box between the given bounds; r rounds the four edges that run along Y (plan-view corners)."""
    b = Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    if r > 0:
        b = fillet(b.edges().filter_by(Axis.Y), min(r, abs(x1 - x0) / 2 - 0.01, abs(z1 - z0) / 2 - 0.01))
    return b


def _half_disc_prism(r, x0, x1):
    """The bed's round bottom: a disc of radius r clipped at Y 0, along X from x0 to x1."""
    cyl = Pos(min(x0, x1), 0, 0) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    return cyl & _box(x0, x1, -r - 1, 0, -r - 1, r + 1)


OUTLINES = json.loads((Path(__file__).parent / "scan" / "outlines.json").read_text())


def _outline_face(name, y, grow):
    """Scan outline `name` as a horizontal face at height y, offset outward by grow (negative = inward)."""
    pts = OUTLINES[name][:-1]
    face = Face(Wire.make_polygon([Vector(-d, y, z) for d, z in pts], close=True))
    return offset(face, amount=grow) if grow else face


def _band_solid(name, y_top, y_bot, grow):
    return extrude(_outline_face(name, y_bot, grow), amount=y_top - y_bot, dir=(0, 1, 0))


def _bounds(names):
    pts = [pt for n in names for pt in OUTLINES[n]]
    ds, zs = [pt[0] for pt in pts], [pt[1] for pt in pts]
    return -max(ds), -min(ds), min(zs), max(zs)    # x0, x1, z0, z1


def _plug(p, bands, y_top, yb):
    """Stack the bands of one plug: the top band runs up to y_top (through the deck), each band inset by clear."""
    solid = None
    for i, (name, (t, b)) in enumerate(bands.items()):
        top = y_top if i == 0 else yb - t + p["band_overlap"]
        s = _band_solid(name, top, yb - b + p["clear"], -p["clear"])
        solid = s if solid is None else solid + s
    return solid


def _print(shape):
    return Rot(-90, 0, 0) * shape        # deck / flange top down on the plate


def build(p: dict = PARAMS):
    c = p["clear"]
    win = fits.clearance("slide")                 # plug columns slide in their deck windows
    yb = -p["bed_d"] / 2                          # lowest point of the wood bed
    yp = yb + c                                   # plug bottom on the bed
    deck0 = -1 + p["deck_gap"]
    deck1 = deck0 + p["deck_t"]
    fl1 = deck1 + p["flange_t"]
    X = lambda d: -d                              # noqa: E731  distance behind the front bolt -> X

    # ---------------------------------------------------------------- bed
    bed = _half_disc_prism(p["bed_d"] / 2 - c, X(-p["step_d"] + c), X(p["bed_end_d"]))
    bed += _half_disc_prism(p["chan_d"] / 2 - c, X(-p["step_d"] - p["nose_len"]), X(-p["step_d"] + c))
    bed += _box(X(-p["step_d"] - p["nose_len"]), X(p["bed_end_d"]), deck0, deck1, p["deck_z_bolt"], p["deck_z_right"], p["deck_r"])

    pin_d = p["hole_d"] - 2 * c
    pin_l = p["pin_len"] + 1
    for d, flat in ((0.0, None), (p["bolt_spacing"], pin_d / 2 - p["spacing_tol"])):
        pin = Pos(X(d), yp + 1 - pin_l / 2, 0) * Rot(90, 0, 0) * Cylinder(pin_d / 2, pin_l)
        pin = chamfer(pin.edges().filter_by(GeomType.CIRCLE).sort_by(Axis.Y)[0], 0.6)
        if flat:                                  # rear pin: narrow along X, locates sideways only
            pin = pin & _box(X(d) - flat, X(d) + flat, yp - pin_l - 1, yp + 2, -pin_d, pin_d)
        bed += pin

    # recoil bar slot (covers both bar-centre readings)
    bx0, bx1 = X(p["bar_d_max"] + p["bar_t"] / 2 + c), X(p["bar_d_min"] - p["bar_t"] / 2 - c)
    bz = p["bar_len"] / 2 + c
    bed -= _box(bx0, bx1, yb - 5, yb + p["bar_proud"] + c, -bz, bz)

    # ---------------------------------------------------------------- mag plug (scan outlines)
    m = p["flange_m"]
    mag = _plug(p, p["mag_bands"], deck1, yb)
    mx0, mx1, mz0, mz1 = _bounds(p["mag_bands"])
    mag += _box(mx0 - m, mx1 + m, deck1, fl1, mz0 - m, mz1 + m, p["deck_r"])
    top_mag = next(iter(p["mag_bands"]))           # widest band: its window through the bed and deck
    bed -= _band_solid(top_mag, deck1 + 1, yb - 10, win - p["clear"])

    # ---------------------------------------------------------------- trigger plug (scan outlines)
    trig = _plug(p, p["trig_bands"], deck1, yb)
    tx0, tx1, tz0_, tz1 = _bounds(p["trig_bands"])
    tz0 = tz0_ - p["trig_flange_z_bolt"]
    trig += _box(tx0 - m, tx1 + m, deck1, fl1, tz0, tz1 + m, p["deck_r"])
    # the bed's shell is open over the whole pocket (the wood pocket runs up through the bed walls); the deck keeps
    # a window round the plug
    bed -= _box(tx0 - win, tx1 + win, yb - 10, deck0, -p["bed_d"], p["bed_d"])
    top_trig = next(iter(p["trig_bands"]))
    bed -= _band_solid(top_trig, deck1 + 1, deck0 - 1, win - p["clear"])

    # ---------------------------------------------------------------- safety tab (bolt side), slides on a scale
    sx1 = X(p["saf_front_d"])
    sx0 = X(p["saf_front_d"] + p["saf_len"])
    sz0, sz1 = -p["saf_z_out"], -p["saf_z_in"]
    tab = _box(sx0, sx1, p["saf_floor_y"] + c, deck1, sz0, sz1, 1.0)
    wx0, wx1 = sx0 - p["saf_slide"] - win, sx1 + p["saf_slide"] + win
    fx0, fx1 = wx0 - m - p["saf_slide"], wx1 + m + p["saf_slide"]
    fz0, fz1 = p["deck_z_bolt"] + 8, tz0 - 0.2   # flange stays clear of the trigger flange
    tab += _box(fx0, fx1, deck1, fl1, fz0, fz1, 1.5)
    # pointer: a notch in the flange's outer edge level with the tab's front end
    tab -= Pos(sx1, (deck1 + fl1) / 2, fz0) * Rot(0, 45, 0) * Box(1.2, p["flange_t"] + 1, 1.2)
    bed -= _box(wx0, wx1, deck0 - 1, deck1 + 1, sz0 - win, sz1 + win, 1.0)
    # scale on the deck beside the flange's outer edge: a tick every 1 mm of tab-front position, long every 5
    for k in range(int(p["saf_front_d"] - p["saf_slide"]) - 1, int(p["saf_front_d"] + p["saf_slide"]) + 2):
        long_ = k % 5 == 0
        z_end = fz0 - (5.0 if long_ else 2.5)
        bed -= _box(X(k) - p["tick_w"] / 2, X(k) + p["tick_w"] / 2, deck1 - p["tick_depth"], deck1 + 1, z_end, fz0 - 0.5)
    lbl = Plane(origin=(X(100), deck1, fz0 - 6.5), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
    bed -= extrude(lbl * Text("100", 3, align=(Align.CENTER, Align.MAX)), amount=-p["tick_depth"])

    return {"bed": _print(bed), "mag_plug": _print(mag), "trigger_plug": _print(trig), "safety_tab": _print(tab)}


if __name__ == "__main__":
    for k, v in build().items():
        print(k, v.bounding_box(), v.volume)
