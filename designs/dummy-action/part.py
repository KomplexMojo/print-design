"""dummy-action: printed stand-in for Darren's Anschütz 1827 F action + barrel stub. See brief.md.

Modeled in the stock's design frame (X forward along the bore, 0 at the trigger blade, Y up from the bore, Z to the
shooter's right; bolt and safety on the left, Z-), then turned top-down for printing: the receiver's top is a flat
land on the bed, so the bed curve, key slot, pin, trigger housing and blade all print facing up, with no supports.

Stock-contact features are the real action's size (zero clearance): the stock keeps its own fits. Lugs that only
stand in a stock notch are made smaller than the notch by the "loose" fit.
"""

import math

from build123d import *

from printloop import fits

REVISION = 1
MATERIAL = "PLA"
SLICE_PROFILE = None

# mm, design frame. Sources: designs/biathlon-stock/b123d/stock_params.py ACTIONS["anschutz_1827f"] as measured
# on PR 87 (calipers + gauge frame, 2026-12-14/15), Darren's barrel calipers 2026-12-15, estimates marked.
PARAMS = {
    # receiver
    "rcv_d": 30.0,             # estimate: scan bed Ø30.0, stock bed 30.19 by calipers
    "rcv_x0": -105.0,          # action rear
    "rcv_x1": 133.0,           # receiver front step (PR 87)
    "top_land_y": 15.0,        # flat print land on top of the receiver, = top of the receiver circle
    # front collar and barrel stub (Darren card 2026-12-15: short stub, one piece)
    "collar_d": 24.2, "collar_len": 10.1,
    "shoulder_d": 22.66, "shoulder_len": 10.0,  # 22.66 measured at the shoulder; length estimate
    "taper_len": 7.0,                            # estimate: shoulder down to the barrel
    "barrel_d": 18.2,          # measured 18.02-18.23 along the barrel
    "barrel_x1": 225.0,        # stub end: 330 mm part, fits the H2S plate along X with 5 mm margins
    "fin_w": 3.0,              # print fin from the barrel's 45 deg top to the land (above the stock)
    # bedding bolts: real M6 x 24 DIN 7984 into M6 hex nuts dropped in from the top land
    "bolt_front_x": 120.71, "bolt_rear_x": 35.4,
    "bolt_hole_d": 6.4,
    "nut_af": 10.0,            # ISO 4032 M6
    "nut_floor_y": -13.0,      # nut bears here; bolt tip reaches about Y -7 (8 mm into the action), 5 mm in the nut
    # recoil key: the steel key stays in the stock and stands 3.3 above the bed's lowest point
    "key_x": 42.9, "key_w": 5.0, "key_len": 20.0, "key_proud": 3.3,
    "key_gap": 0.4,            # extra slot depth above the key
    # locating pin (stock has a Ø4 hole at X 131, about 6 deep)
    "pin_x": 131.0, "pin_d": 4.0, "pin_len": 5.0,
    # magazine opening (interior only: ends short of the front nut)
    "mag_x0": 56.0, "mag_x1": 113.0, "mag_w": 15.0, "mag_top_y": -3.0,
    # trigger housing in the pocket (pocket -51..20 x 26.2, 1.2 toward the bolt side, ledge 44.49 below the bore)
    "trig_x0": -51.0, "trig_x1": 20.0, "trig_w": 26.2, "trig_off": 1.2, "trig_depth": 44.49,
    "trig_top_y": -5.0,        # housing top stays inside the receiver circle (no shelf)
    "pocket_r": 5.0,           # the stock pocket's corner round
    "nose_x0": -63.0, "nose_w": 16.0, "nose_drop": 14.9,
    "ledge_gap": 0.4,          # housing stops this far above the ledge: the action bears on the bed, not the ledge
    # housing below the ledge, through the trigger slot (-46..14 x 23, round front r 11.5)
    "slot_x0": -46.0, "slot_x1": 14.0, "slot_w": 23.0, "slot_hang": 6.0,  # hang = estimate
    # trigger blade (estimate)
    "blade_x": 0.0, "blade_t": 3.0, "blade_w": 8.0, "blade_len": 20.0,
    # bolt handle lug fills the Fortner notch (-71..2, floor 17.6 below the bore), out to the factory body side
    "notch_x0": -71.0, "notch_x1": 2.0, "notch_floor": 17.6, "lug_z": 20.0,
    # safety lug (notch X -4..26, 4.5 deep outside the bed, 21.09 below the bore)
    "safety_x": 11.0, "safety_len": 30.0, "safety_round": 2.0,   # notch corner round (template inset 2.05)
    "safety_d": 4.5, "safety_drop": 21.09,
    "bolt_dir": -1,            # Darren's rifle: bolt and safety on the left
}


def _box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, abs(z1 - z0))


def _section(d, land_y, fin_w=None):
    """Round section (YZ) with a 45 deg roof up to the print land; a fin carries a small barrel the rest of the way."""
    r = d / 2
    c = r / math.sqrt(2)
    apex = r * math.sqrt(2)
    with BuildSketch(Plane.YZ) as s:
        Circle(r)
        if apex >= land_y:          # roof reaches the land: cut it flat there
            h = apex - land_y
            Polygon((c, -c), (land_y, -h), (land_y, h), (c, c), align=None)
        else:                        # roof to its apex, then a fin to the land
            w = fin_w / 2
            Polygon((c, -c), (apex - w, -w), (land_y, -w), (land_y, w), (apex - w, w), (c, c), align=None)
    return s.sketch


def _prism(sk, x0, x1):
    return Pos(x0, 0, 0) * extrude(sk, amount=x1 - x0)


def build(p: dict = PARAMS):
    s = p["bolt_dir"]
    land = p["top_land_y"]
    rb = p["rcv_d"] / 2
    loose = fits.clearance("loose")

    # receiver, collar, shoulder, taper, barrel stub
    x = p["rcv_x1"]
    body = _prism(_section(p["rcv_d"], land), p["rcv_x0"], x)
    body += _prism(_section(p["collar_d"], land), x, x + p["collar_len"]); x += p["collar_len"]
    body += _prism(_section(p["shoulder_d"], land), x, x + p["shoulder_len"]); x += p["shoulder_len"]
    taper = loft([Pos(x, 0, 0) * _section(p["shoulder_d"], land, p["fin_w"]),
                  Pos(x + p["taper_len"], 0, 0) * _section(p["barrel_d"], land, p["fin_w"])])
    body += taper; x += p["taper_len"]
    body += _prism(_section(p["barrel_d"], land, p["fin_w"]), x, p["barrel_x1"])

    # trigger housing: pocket less the loose fit, corners rounded to clear the pocket's rounds
    off = s * p["trig_off"]
    ledge = -p["trig_depth"] + p["ledge_gap"]
    hw = p["trig_w"] / 2 - loose
    h = _box(p["trig_x0"] + loose, p["trig_x1"] - loose, ledge, p["trig_top_y"], off - hw, off + hw)
    h = fillet(h.edges().filter_by(Axis.Y), p["pocket_r"] + loose)
    nw = p["nose_w"] / 2 - loose
    nose = _box(p["nose_x0"] + loose, p["trig_x0"] + p["pocket_r"] + 2, -(rb + p["nose_drop"]) + p["ledge_gap"],
                p["trig_top_y"], -nw, nw)
    nose = fillet(nose.edges().filter_by(Axis.Y), min(p["pocket_r"] + loose, nw - 0.5))
    # through the slot: rounded rear corners, full round front
    sw = p["slot_w"] / 2 - loose
    with BuildSketch(Plane.XZ) as sl:
        with Locations(((p["slot_x0"] + loose + p["slot_x1"] - loose) / 2, off)):
            SlotCenterToCenter(p["slot_x1"] - p["slot_x0"] - 2 * loose - 2 * sw, 2 * sw)
    hang_y0 = -p["trig_depth"] - p["slot_hang"]
    slot_part = Pos(0, ledge + 0.5, 0) * extrude(sl.sketch, amount=ledge + 0.5 - hang_y0)  # XZ normal is -Y
    blade = _box(p["blade_x"] - p["blade_t"] / 2, p["blade_x"] + p["blade_t"] / 2,
                 hang_y0 - p["blade_len"], hang_y0 + 1, off - p["blade_w"] / 2, off + p["blade_w"] / 2)
    blade = fillet(blade.edges().filter_by(Axis.Y), p["blade_t"] / 2 - 0.05)
    body += h + nose + slot_part + blade

    # bolt handle lug and safety lug on the bolt side, up to the land
    def side(z_in, z_out):
        return min(s * z_in, s * z_out), max(s * z_in, s * z_out)

    z0, z1 = side(rb - 3, p["lug_z"] - loose)
    lug = _box(p["notch_x0"] + loose, p["notch_x1"] - loose, -p["notch_floor"] + loose, land, z0, z1)
    z0, z1 = side(rb - 1 + loose, rb - 1 + p["safety_d"] - loose)   # inside the notch only: the bed is solid inboard of it
    se = p["safety_len"] / 2 - p["safety_round"] - loose
    saf = _box(p["safety_x"] - se, p["safety_x"] + se,
               -p["safety_drop"] + loose, land, z0, z1)
    body += lug + saf

    # locating pin, chamfered tip
    pin_d = fits.shaft(p["pin_d"], "slide")
    pin = Pos(p["pin_x"], -rb + 1 - (p["pin_len"] + 1) / 2, 0) * Rot(90, 0, 0) * Cylinder(pin_d / 2, p["pin_len"] + 1)
    pin = chamfer(pin.edges().filter_by(GeomType.CIRCLE).sort_by(Axis.Y)[0], 0.6)
    body += pin

    # cuts: recoil key slot, magazine opening, bolt holes + nut wells
    kc = fits.clearance("slide")
    body -= _box(p["key_x"] - kc, p["key_x"] + p["key_w"] + kc, -rb - 5, -rb + p["key_proud"] + p["key_gap"],
                 -p["key_len"] / 2 - kc, p["key_len"] / 2 + kc)
    body -= _box(p["mag_x0"], p["mag_x1"], -rb - 5, p["mag_top_y"], -p["mag_w"] / 2, p["mag_w"] / 2)
    nut = fits.hole(p["nut_af"], "snug") / math.cos(math.radians(30))   # across corners
    for bx in (p["bolt_front_x"], p["bolt_rear_x"]):
        body -= Pos(bx, 0, 0) * Rot(90, 0, 0) * Cylinder(p["bolt_hole_d"] / 2, 2 * (rb + 6))
        # hex well from the top land down to the nut floor; flats across X, so 2.5 mm stays behind the magazine opening
        well = Pos(bx, (p["nut_floor_y"] + land + 1) / 2, 0) * Rot(90, 0, 0) * \
            extrude(Rot(0, 0, 30) * RegularPolygon(nut / 2, 6), amount=(land + 1 - p["nut_floor_y"]) / 2, both=True)
        body -= well

    # print orientation: top land down (turn about X), receiver along the plate's X
    return Rot(-90, 0, 0) * body   # design Y up -> print Z down: the top land sits on the plate


if __name__ == "__main__":
    print(build().bounding_box())
