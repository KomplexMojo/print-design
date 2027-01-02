"""Hand calculations for every option in issue #129, to drop the weak ones before any finite element run.

    python3 trials/rear_bar/options.py          # prints the tables

Load: 250 N (25 kg) at the bottom hook's tip, the case that governs. The beam model is the live joint_checks.solve_beam. "Slotted" is
the r68 bar; the last lines are r69's.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent.parent
sys.path.insert(0, str(LIVE))

import joint_checks as J  # noqa: E402

SOLID_RP02 = 240.0                        # fea_cases.yaml solid_bar

LOAD_N, LOAD_X = 250.0, -450.1            # fea_cases.yaml hook_tip_hang, on b1's fit
BAR_X0, BAR_X1 = -236.0, -68.0
E_AL, E_ST = 69000.0, 205000.0
RHO_AL, RHO_ST = 2.70e-3, 7.85e-3         # g/mm3
VSLOT = (6530.0, 653.0, 0.456)            # I, W as fea_cases.yaml had them for r68 and r69 (r70: 6700, 670), g/mm
WALL = 0.5 * 2400.0                       # wall stiffness, the live nominal

# Minimum yield, MPa. AA = Aluminum Association table 11.1 (inch sizes), EN = EN 755-2:2008 or a supplier's table quoting
# EN 755-2. WEB: all read in search results; the pages are blocked here, so every one still needs a reviewer's eye
YIELD = {"6063-T4": (65, "EN 65, AA 69"), "6063-T5": (110, "AA 110, EN 130"), "6063-T6": (170, "EN 170, AA 172"),
         "6063-T66": (200, "EN 200"), "6061-T6": (241, "AA 241"), "6082-T6": (250, "EN 250, bar up to 20 mm")}


def bar(EI, W, split=-140.0, wall=WALL):
    """Highest bar stress per the live beam model, and the peak pressure at the socket's mouth (N/mm)."""
    r = J.solve_beam(EI=EI, L_socket=BAR_X1 - split, L_free=0, L_channel=split - BAR_X0, k_socket=wall, k_channel=wall,
                     V=LOAD_N, a=split - LOAD_X, gap_socket=0.1, gap_channel=0.2)
    return r.M_max / W, float(abs(r.p_socket).max())


def vslot_with_core(d, E=E_ST):
    """Slotted bar with a rod of diameter d in its centre bore: share of the moment the aluminium still carries."""
    rod = E * 3.14159 * d ** 4 / 64
    al = E_AL * VSLOT[0]
    return al / (al + rod)


def slots_filled(b=6.0, t=5.5, n=4, E=E_ST):
    """Slotted bar with a steel strip b x t bonded in each slot: the aluminium's share. Needs a bond, which is what makes
    it weak as an idea; this is its best case."""
    y = 10.0 - t / 2
    strips = 2 * (b * t ** 3 / 12 + b * t * y * y) + (n - 2) * t * b ** 3 / 12
    al = E_AL * VSLOT[0]
    return al / (al + E * strips)


def table():
    """[(option, bar SF, socket mouth N/mm, bar mass g, note)]"""
    L, out = BAR_X1 - BAR_X0, []
    sq = lambda w: (w ** 4 / 12, w ** 3 / 6)
    vI, vW, vm = VSLOT

    def add(name, E, I, W, Rp, mass, split=-140.0, share=1.0, note=""):
        s, p = bar(E * I / share, W / share if share != 1.0 else W, split)
        out.append((name, round(Rp / s, 2), round(p), round(mass), note))
    for t in ("6063-T4", "6063-T5", "6063-T6", "6063-T66", "6061-T6", "6082-T6"):
        add(f"slotted bar, {t}", E_AL, vI, vW, YIELD[t][0], vm * L, note=YIELD[t][1])
    add("slotted 6063-T6 + 4 mm steel rod in its bore", E_AL, vI, vW, 170, vm * L + RHO_ST * 12.6 * L, share=vslot_with_core(4.0))
    add("slotted 6063-T6 + 4 bonded steel strips", E_AL, vI, vW, 170, vm * L + 4 * RHO_ST * 33 * L, share=slots_filled(), note="only if the bond holds")
    add("two slotted 6063-T6 bars side by side", E_AL, 2 * vI, 2 * vW, 170, 2 * vm * L, note="40 mm of bar in a 50 mm wide body: 5 mm walls")
    I, W = sq(20.0)
    for t in ("6063-T5", "6063-T6", "6061-T6", "6082-T6"):
        add(f"solid 20 x 20, {t}", E_AL, I, W, YIELD[t][0], RHO_AL * 400 * L)
    add("solid 20 x 20, steel, yield 235", E_ST, I, W, 235, RHO_ST * 400 * L)
    I, W = sq(19.05)
    add("solid 3/4 inch, 6061-T6", E_AL, I, W, 241, RHO_AL * 19.05 ** 2 * L, note="0.5 mm loose per side: needs its own socket size")
    I, W = sq(20.0)
    add("solid 20 x 20, 6061-T6, joint face -155 (rb1)", E_AL, I, W, SOLID_RP02, RHO_AL * 400 * L, split=-155.0)
    add("slotted 6063-T6, joint face -155", E_AL, vI, vW, 170, vm * L, split=-155.0, note="shorter lever")
    return out


def rating(sf, load=LOAD_N, want=2.0):
    """Load (N) at which a weak point of a linear model has the wanted SF."""
    return load * sf / want


def main():
    print("| Option | Bar SF | Mouth pressure (N/mm) | Bar (g) | Note |\n|---|---|---|---|---|")
    for r in table():
        print("| " + " | ".join(str(x) for x in r) + " |")


if __name__ == "__main__":
    main()
