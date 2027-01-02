"""Option C beam sections as pure expression strings: the beam channel outline (profile + fit, ribs in the slots) and
the bought 20 x 20 T-slot profile's section, in a YZ sketch frame (sketch x = -Z). Evaluated by Params.ev().
"""
import math


def _sx(z):
    """Model Z expression -> first axis of a yz_sketch (sketch x = -Z)."""
    return f"-({z})"


def channel_points(yc, ribs, zc="0 mm", fit="oc_fit", roof=None):
    """Outline of a beam channel in a yz_sketch: the profile's square plus `fit` per side, with a rib standing into
    each slot named in ribs ("yp" top, "yn" bottom, "zp" shooter's right, "zn" left). A rib's root is the slot opening less
    `fit` per side, and its flanks lean in at 45 degrees. roof = (side, extra): that side ("zp" or "zn") stands `extra` further out (zero-support D2: the heart's
    up face is a bridged roof in print and gets room for sag)."""
    h, rh = f"(oc_w / 2 + {fit})", "oc_rib_h"
    hp = f"({h} + {roof[1]})" if roof and roof[0] == "zp" else h      # z extent on the shooter's right
    hn = f"({h} + {roof[1]})" if roof and roof[0] == "zn" else h      # z extent on the left
    bw, tw = f"(oc_slot_w / 2 - {fit})", f"(oc_slot_w / 2 - {fit} - {rh})"

    def p(z, y):
        return (_sx(f"{zc} + ({z})"), f"{yc} + ({y})")

    pts = [p(f"-{hn}", f"-{h}")]
    if "yn" in ribs:
        pts += [p(f"-{bw}", f"-{h}"), p(f"-{tw}", f"-{h} + {rh}"), p(tw, f"-{h} + {rh}"), p(bw, f"-{h}")]
    pts.append(p(hp, f"-{h}"))
    if "zp" in ribs:
        pts += [p(hp, f"-{bw}"), p(f"{hp} - {rh}", f"-{tw}"), p(f"{hp} - {rh}", tw), p(hp, bw)]
    pts.append(p(hp, h))
    if "yp" in ribs:
        pts += [p(bw, h), p(tw, f"{h} - {rh}"), p(f"-{tw}", f"{h} - {rh}"), p(f"-{bw}", h)]
    pts.append(p(f"-{hn}", h))
    if "zn" in ribs:
        pts += [p(f"-{hn}", bw), p(f"-{hn} + {rh}", tw), p(f"-{hn} + {rh}", f"-{tw}"), p(f"-{hn}", f"-{bw}")]
    return pts


def beam_points(yc):
    """The bought profile's section from Darren's drawing (2027-01-01), without its centre bore: oc_w square with rounded
    corners; each slot has a small step at its edge, oc_slot_w between lips oc_lip_t thick, then opens to oc_cav_w and
    narrows at 45 degrees along the oc_web_t diagonal webs to its floor, oc_slot_d deep."""
    h, s, v, c, r = "oc_w / 2", "oc_slot_w / 2", "oc_mouth_w / 2", "oc_cav_w / 2", "oc_corner_r"
    k = f"({h} - 0.70710678 * oc_web_t)"                # a slot's 45 degree side: half width = k - depth
    corner = [(f"-{h} + {r} * {1 - math.cos(a):.6f}", f"{r} * {1 - math.sin(a):.6f}")
              for a in (math.radians(15 * i) for i in range(7))]
    half = [(v, "0 mm"), (v, "oc_mouth_d"), (s, "oc_mouth_d"), (s, "oc_lip_t"), (c, "oc_lip_t"),
            (c, f"{k} - {c}"), (f"{k} - oc_slot_d", "oc_slot_d")]
    side = corner + [(f"-({u})", w) for u, w in half] + half[::-1]      # (along, inward)
    zy = []
    for n in range(4):      # bottom, right, top, left: each side's corner, then its slot
        for u, w in side:
            a, q = f"({u})", f"(-{h} + ({w}))"
            zy.append([(a, q), (f"-{q}", a), (f"-{a}", f"-{q}"), (q, f"-{a}")][n])
    return [(_sx(z), f"{yc} + ({y})") for z, y in zy]
