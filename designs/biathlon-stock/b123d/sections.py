"""Option C beam sections as pure expression strings: the beam channel outline (profile + fit, ribs in the slots) and
the bought 20 x 20 slot-6 profile's section, in a YZ sketch frame (sketch x = -Z). Evaluated by Params.ev().
"""


def _sx(z):
    """Model Z expression -> first axis of a yz_sketch (sketch x = -Z)."""
    return f"-({z})"


def channel_points(yc, ribs, zc="0 mm", fit="oc_fit", roof=None):
    """Outline of a beam channel in a yz_sketch: the profile's square plus `fit` per side, with a rib standing into
    each slot named in ribs ("yp" top, "yn" bottom, "zp" shooter's right, "zn" left). The ribs keep `fit` clear of the
    V's flanks. roof = (side, extra): that side ("zp" or "zn") stands `extra` further out (zero-support D2: the heart's
    up face is a bridged roof in print and gets room for sag)."""
    h, rh = f"(oc_w / 2 + {fit})", "oc_rib_h"
    hp = f"({h} + {roof[1]})" if roof and roof[0] == "zp" else h      # z extent on the shooter's right
    hn = f"({h} + {roof[1]})" if roof and roof[0] == "zn" else h      # z extent on the left
    bw, tw = f"(oc_v_w / 2 - {fit})", f"(oc_slot_w / 2 - {fit})"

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
    """The bought profile's section as modelled: V-slot, oc_w square, each slot oc_v_w wide at the face, narrowing at
    45 degrees to the oc_slot_w throat, oc_slot_d deep (the T-nut cavity behind the lips is not modelled)."""
    h, s, v = "oc_w / 2", "oc_slot_w / 2", "oc_v_w / 2"
    vd, d = "(oc_v_w - oc_slot_w) / 2", "oc_slot_d"
    side = [(f"-{h}", "0 mm"), (f"-{v}", "0 mm"), (f"-{s}", vd), (f"-{s}", d), (s, d), (s, vd), (v, "0 mm")]   # (along, inward)
    zy = []
    for k in range(4):      # bottom, right, top, left: each side's corner, then its slot
        for u, w in side:
            a, r = f"({u})", f"(-{h} + ({w}))"
            zy.append([(a, r), (f"-{r}", a), (f"-{a}", f"-{r}"), (r, f"-{a}")][k])
    return [(_sx(z), f"{yc} + ({y})") for z, y in zy]
