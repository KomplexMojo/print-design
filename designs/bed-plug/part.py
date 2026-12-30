"""bed-plug: positive of Darren's wooden 1827F stock inlet, to check tonight's caliper readings. See brief.md.

Like the putty cast: the bed piece sits in the wood on its curve and its two bolt-hole pins; the mag, trigger and
safety plugs drop through windows in its deck and hang from flanges, so each feature can be tried on its own. A plug
that is too deep lifts its flange off the deck; a plug that is too big won't go in.

Frame (stock design frame): X forward along the bore with 0 at the FRONT BEDDING BOLT HOLE centre (so a reading
"d mm behind the front bolt" is X = -d), Y up from the bore, Z to the shooter's right. Bolt side is -Z.
Each piece is returned turned for printing: deck / flange down on the plate (design +Y -> print -Z).
"""

from build123d import *

from printloop import fits

REVISION = 1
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
    # magazine well
    "mag_w": 16.08,            # putty cast
    "mag_d0": 3.0, "mag_d1": 65.0, "mag_r": 4.0,    # upper well (scan ~3; rear 65)
    "mag_ledge_d1": 10.0, "mag_ledge_depth": 11.2,  # front ledge ~7 long, 11.2 below the bed
    "mag_depth": 16.0,         # plug depth below the bed through the opening (engages, not through)
    "bulge_side": 1,           # +1 = shooter's right (scan), -1 = bolt side
    "bulge_d1": 70.0, "bulge_w": 11.45, "bulge_depth": 9.5, "bulge_z_in": -4.0, "bulge_r": 3.0,
    # trigger pocket (1.2 toward the bolt side, scan)
    "trig_d0": 102.5, "trig_len": 65.0, "trig_w": 26.07, "trig_off": 1.2, "trig_r": 5.0,
    "shelf_len": 6.0, "shelf_depth": 17.0,          # front shelf
    "ledge_depth": 31.0,                            # side ledge
    "tongue_w": 20.0, "tongue_len": 5.0, "tongue_r": 4.0,   # lower opening (~59 x 20), plug goes 5 into it
    "nose_tlen": 10.26, "nose_w": 13.84, "nose_depth": 14.9,  # nose (depth from scan); round rear end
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

    # ---------------------------------------------------------------- mag plug
    mw = p["mag_w"] / 2 - c
    mx0, mx1 = X(p["mag_d1"] - c), X(p["mag_d0"] + c)
    bs = p["bulge_side"]
    bz0, bz1 = sorted((bs * (p["bulge_z_in"] + c), bs * (p["bulge_z_in"] + p["bulge_w"] - c)))
    bgx0 = X(p["bulge_d1"] - c)
    col = _box(mx0, mx1, yb - p["mag_depth"], deck1, -mw, mw, p["mag_r"])
    col -= _box(X(p["mag_ledge_d1"]), mx1 + 1, yb - p["mag_depth"] - 1, yb - p["mag_ledge_depth"] + c, -mw - 1, mw + 1)
    bulge = _box(bgx0, mx0 + 4, yb - p["bulge_depth"] + c, deck1, bz0, bz1, p["bulge_r"])
    mag = col + bulge
    m = p["flange_m"]
    mag += _box(bgx0 - m, mx1 + m, deck1, fl1, min(-mw, bz0) - m, max(mw, bz1) + m, p["deck_r"])
    # its window in the bed and deck
    bed -= _box(mx0 - win, mx1 + win, yb - 10, deck1 + 1, -mw - win, mw + win, p["mag_r"] + win)
    bed -= _box(bgx0 - win, mx0 + 4, yb - 10, deck1 + 1, bz0 - win, bz1 + win, p["bulge_r"] + win)

    # ---------------------------------------------------------------- trigger plug
    zt = -p["trig_off"]                           # toward the bolt side
    tw = p["trig_w"] / 2 - c
    tx1 = X(p["trig_d0"] + c)
    tx0 = X(p["trig_d0"] + p["trig_len"] - c)
    tshelf = X(p["trig_d0"] + p["shelf_len"])
    trig = _box(tx0, tx1, yb - p["shelf_depth"] + c, deck1, zt - tw, zt + tw, p["trig_r"])
    trig += _box(tx0, tshelf, yb - p["ledge_depth"] + c, deck1, zt - tw, zt + tw, p["trig_r"])
    gw = p["tongue_w"] / 2 - c
    trig += _box(tx0, tshelf - c, yb - p["ledge_depth"] - p["tongue_len"], yb - p["ledge_depth"] + c + 1,
                 zt - gw, zt + gw, p["tongue_r"])
    nw = p["nose_w"] / 2 - c
    nx0 = X(p["trig_d0"] + p["trig_len"] + p["nose_tlen"] - c)
    nose = _box(nx0, tx0 + 2 * nw, yb - p["nose_depth"] + c, deck1, -nw, nw, nw)   # full round rear end
    trig += nose
    tz0, tz1 = zt - tw - 1.3, zt + tw + m
    trig += _box(nx0 - m, tx1 + m, deck1, fl1, tz0, tz1, p["deck_r"])
    # the bed's shell is open over the whole pocket (the wood pocket runs up through the bed walls); the deck keeps
    # a window round the plug
    bed -= _box(nx0 - win, tx1 + win, yb - 10, deck0, -p["bed_d"], p["bed_d"])
    bed -= _box(tx0 - win, tx1 + win, deck0 - 1, deck1 + 1, zt - tw - win, zt + tw + win, p["trig_r"] + win)
    bed -= _box(nx0 - win, tx0 + 2 * nw, deck0 - 1, deck1 + 1, -nw - win, nw + win, nw + win)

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
