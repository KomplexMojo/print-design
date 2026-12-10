"""Marking (Darren 2026-11-29, r49): athlete name, club and the configuration serial debossed on the main body's mag
side below the flute, clear of the IBU marking surface (README §15). Its own stage because the serial is derived from
every user parameter: any parameter change re-cuts the letters without rebuilding the main body."""

import adsk.core
import adsk.fusion

from . import params as BP

NAME = "marking"
OWNS = ()
DEPENDS = ("main_body",)


def settings(b):
    import stock_params
    attrs = b.d.attributes
    rec = {k: (v or (getattr(attrs.itemByName(stock_params.MARK_ATTR_GROUP, k), "value", ""))) for k, v in BP.MARKING.items()}
    return {"marking": rec, "revision": BP.STOCK_REVISION, "font": BP.MARK_FONT}


def build(b):
    with b.at(b.occs["main"]):          # option B: the marking sketches live in the main body
        _build(b)


def _build(b):
    """Debossed athlete name (line 1) and club + configuration serial (line 2) on the main body's flat below the
    flute, mark_side. Viewed from -Z the XY sketch reads mirrored, so the text is flipped there."""
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    main = b.occs["main"]
    import stock_params
    attrs = b.d.attributes
    text = {}
    for key, val in BP.MARKING.items():
        a = attrs.itemByName(stock_params.MARK_ATTR_GROUP, key)
        text[key] = (val or (a.value if a else "")).strip()
    up = b.d.userParameters
    values = {up.item(i).name: up.item(i).value for i in range(up.count)}
    b.refs.update(values)           # the serial reads every parameter
    serial = stock_params.config_serial(values, text["athlete_name"], text["athlete_club"], BP.STOCK_REVISION)
    attrs.add(stock_params.MARK_ATTR_GROUP, "serial", serial)
    attrs.add(stock_params.MARK_ATTR_GROUP, "revision", BP.STOCK_REVISION)
    b.mark = {**text, "serial": serial, "revision": BP.STOCK_REVISION}
    lines = [text["athlete_name"].upper(), "  \u00b7  ".join(t for t in (text["athlete_club"].upper(), serial) if t)]
    side = 1 if b.pv("mark_side") > 0 else -1
    start = "body_width / 2 - mark_depth" if side > 0 else "-(body_width / 2) - 1 mm"
    x0, x1 = b.ev("mark_x0"), b.ev("mark_x1")
    h, gap, top = b.ev("mark_text_h"), b.ev("mark_gap"), b.ev("mark_top")
    P = adsk.core.Point3D.create
    for i, line in enumerate(lines):
        if not line:
            continue
        sk = b.sketch(f"marking_line_{i + 1}")
        y1 = top - i * (h + gap)
        inp = sk.sketchTexts.createInput2(line, h)
        inp.setAsMultiLine(P(x0, y1 - h, 0), P(x1, y1, 0), adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
                           adsk.core.VerticalAlignments.MiddleVerticalAlignment, 0)
        inp.fontName = BP.MARK_FONT
        inp.textStyle = adsk.fusion.TextStyles.TextStyleBold
        inp.isHorizontalFlip = side < 0
        st = sk.sketchTexts.add(inp)
        b.done(sk)
        bb = st.boundingBox
        if bb.minPoint.x < x0 - 1e-4 or bb.maxPoint.x > x1 + 1e-4:
            b.problems.append(f"marking line {i + 1} '{line}' is {(bb.maxPoint.x - bb.minPoint.x) * 10:.0f} mm long, "
                                 f"over the {(x1 - x0) * 10:.0f} mm band")
        b.extrude(main, st, CUT, start=start, dist="mark_depth + 1 mm", name=f"marking_line_{i + 1}")
