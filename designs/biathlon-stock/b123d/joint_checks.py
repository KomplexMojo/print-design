"""Strength of the joints that fea_check.py's part models leave out (issue #107): the aluminium beams in bending, their
sockets, the screws and T-nuts, slip along the beams, the standing block's dovetail, and drops.

    python3 joint_checks.py out/b1                       # PAHT-CF, prints the tables (fea_check.py runs this too)
    python3 joint_checks.py out/b1 --material PETG

Hand-calculation methods, each tested against a closed-form answer in test_joint_checks.py. Loads, sizes, friction
and material values are in fea_cases.yaml under `joints:`, each with its source. Units: N, mm, MPa; torque in N m.

How a joint is modelled
  The part that hangs off the joint (rear stock or forestock) is a rigid body gripped on the beam along its channel;
  the beam bends (Euler beam) and presses on the socket and channel walls, which are one-way springs with the fit's
  play. Pressure falls out as N per mm of beam. Left out, on the safe side: the joint faces pressing on each other
  (they can only add the screws' slip force times half the joint's height) and the screws' own stiffness.

What it can't tell
  Fatigue, creep over months, cold (all strengths are room temperature), wet nylon, a badly printed layer, wear of the
  fit, twist of the beam about its own axis (the moment is listed, not checked), and any T-nut or bar that differs from
  the assumed one. Results are estimates for a qualified person to review, not a rating.
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

G_ACC = 9.81            # m/s^2


# ------------------------------------------------------------------------------------------------ beam in its socket
@dataclass
class BeamResult:
    s: np.ndarray            # mm from the beam's inner end; the socket's mouth is at L_socket
    w_socket: np.ndarray     # length of socket each node stands for, mm
    w_channel: np.ndarray    # the same for the channel
    v: np.ndarray            # beam deflection, mm, + = the way the load pushes when V > 0
    p_socket: np.ndarray     # N/mm the beam puts on the socket (+ = in +v)
    p_channel: np.ndarray    # N/mm the beam puts on the hanging part (+ = in +v)
    in_socket: np.ndarray    # mask
    M: np.ndarray            # beam bending moment, N mm
    M_max: float
    body_y: float            # the hanging part's movement at its joint face, mm
    body_slope: float        # and its rotation, rad
    converged: bool


def solve_beam(EI, L_socket, L_free, L_channel, k_socket, k_channel, V, a=0.0, M=0.0, gap_socket=0.0, gap_channel=0.0,
               h=1.5) -> BeamResult:
    """Beam held in a socket over [0, L_socket], bare over L_free, then inside a rigid part over L_channel. The part
    carries a force V at distance a beyond its own face plus a moment M (N mm, + turns its far end toward +v).
    k_*: wall stiffness, N/mm per mm of beam. gap_*: play per side; the walls push back only after it is used up."""
    zones = [(0.0, L_socket), (L_socket, L_socket + L_free), (L_socket + L_free, L_socket + L_free + L_channel)]
    s = np.concatenate([np.linspace(x0, x1, max(2, int(round((x1 - x0) / h)) + 1)) for x0, x1 in zones if x1 > x0])
    s = np.unique(np.round(s, 9))
    n = len(s)
    face = L_socket + L_free
    tol = 1e-6
    ds = np.diff(s)

    def share(mask):                                   # trapezoid weights inside one zone only
        w = np.zeros(n)
        i = np.where(mask)[0]
        for p, q in zip(i[:-1], i[1:]):
            w[p] += (s[q] - s[p]) / 2
            w[q] += (s[q] - s[p]) / 2
        return w
    in_s, in_c = s <= L_socket + tol, s >= face - tol
    ws, wc = share(in_s), share(in_c)
    nd = 2 * n + 2                                     # v, slope per node; the part's y and slope at its face
    K0 = np.zeros((nd, nd))
    for i, L in enumerate(ds):
        e = EI / L ** 3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
                                    [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
        d = [2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3]
        K0[np.ix_(d, d)] += e
    f0 = np.zeros(nd)
    f0[-2], f0[-1] = V, V * a + M
    lever = s - face
    # contact springs as rows: penetration = G u, one per loaded node (socket: v; channel: v - part)
    soft = 1e-7                                        # keeps the free play solvable; carries nothing that matters
    i_s, i_c = np.where(ws > 0)[0], np.where(wc > 0)[0]
    G = np.zeros((len(i_s) + len(i_c), nd))
    G[np.arange(len(i_s)), 2 * i_s] = 1.0
    r_c = len(i_s) + np.arange(len(i_c))
    G[r_c, 2 * i_c], G[r_c, -2], G[r_c, -1] = 1.0, -1.0, -lever[i_c]
    kk = np.concatenate([k_socket * ws[i_s], k_channel * wc[i_c]])
    gap = np.concatenate([np.full(len(i_s), gap_socket), np.full(len(i_c), gap_channel)])

    def wall(d):
        """Wall force per spring at penetration d, and which springs touch."""
        over = np.sign(d) * np.maximum(np.abs(d) - gap, 0.0)
        return kk * (over + soft * d), np.abs(d) > gap

    def energy(u):
        d = G @ u
        over = np.maximum(np.abs(d) - gap, 0.0)
        return 0.5 * u @ K0 @ u + 0.5 * (kk * (over ** 2 + soft * d ** 2)).sum() - f0 @ u
    # Newton on a convex energy, with a line search: always settles, whatever the play
    u, ok = np.zeros(nd), False
    fref = max(abs(V), abs(M) / max(L_channel, 1.0), 1e-9)
    for _ in range(300):
        p, on = wall(G @ u)
        res = f0 - K0 @ u - G.T @ p
        kt = kk * (on + soft)
        if np.abs(res[0:2 * n:2]).max() < 1e-7 * fref and abs(res[-2]) < 1e-7 * fref and abs(res[-1]) < 1e-5 * fref:
            ok = True                                  # in balance
            break
        A = K0 + G.T @ (kt[:, None] * G)
        D = 1 / np.sqrt(np.diag(A))                    # slopes and deflections differ by orders of magnitude
        du = D * np.linalg.solve(A * D[:, None] * D[None, :], res * D)
        if ((np.abs(G @ (u + du)) > gap) == on).all():
            u, ok = u + du, True                       # same walls touching: the step is exact
            break
        t, e0, slope = 1.0, energy(u), res @ du
        while energy(u + t * du) > e0 - 1e-4 * t * slope and t > 1e-6:
            t /= 2
        u = u + t * du
    v = u[0:2 * n:2]
    p, _ = wall(G @ u)
    ps, pc = np.zeros(n), np.zeros(n)
    ps[i_s], pc[i_c] = p[:len(i_s)] / ws[i_s], p[len(i_s):] / wc[i_c]
    ok = ok and abs(p[:len(i_s)].sum() - V) < 1e-3 * fref + 1e-6 and abs(p[len(i_s):].sum() + V) < 1e-3 * fref + 1e-6
    # bending moment from the wall forces inside s (no beam load in the free length)
    q = -(ps * ws + pc * wc)
    Mb = np.array([(q[:i + 1] * (s[i] - s[:i + 1])).sum() for i in range(n)])
    return BeamResult(s, ws, wc, v, ps, pc, in_s, Mb, float(np.abs(Mb).max()), float(u[-2]),
                      float(u[-1]), ok)


def beam_stress(sec, Mz, My, N):
    """Highest stress in the square bar: both bending planes meet at a corner, plus axial."""
    return abs(Mz) / sec["W"] + abs(My) / sec["W"] + abs(N) / sec["A"]


def model_section(w=20.0, throat=6.2, mouth=9.2, depth=6.0):
    """The bar's section as sections.beam_points models it: a square with four slots, 45 degree mouths, no undercut."""
    h, s, v, vd = w / 2, throat / 2, mouth / 2, (mouth - throat) / 2
    side = [(-h, 0), (-v, 0), (-s, vd), (-s, depth), (s, depth), (s, vd), (v, 0)]
    pts = []
    for k in range(4):
        c, d = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        pts += [(u * c - (i - h) * d, u * d + (i - h) * c) for u, i in side]
    return pts


def polygon_section(pts):
    """Area and second moment about the X axis through the origin (shoelace)."""
    p = np.array(pts, float)
    x, y = p.T
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    c = x * y1 - x1 * y
    return abs(c.sum() / 2), abs((c * (y * y + y * y1 + y1 * y1)).sum() / 12)


# ------------------------------------------------------------------------------------------------ screw and T-nut
def thread_shear_areas(d, pitch, engaged):
    """(nut thread, screw thread) shear areas in mm2 over an engaged length, ISO 68-1 basic profile (the usual
    strip-out formulas: the nut strips on the screw's outside diameter, the screw on the nut's bore)."""
    d2, D1 = d - 0.649519 * pitch, d - 1.082532 * pitch
    turns, t30 = engaged / pitch, math.tan(math.radians(30))
    return (math.pi * turns * d * (pitch / 2 + (d - d2) * t30), math.pi * turns * D1 * (pitch / 2 + (d2 - D1) * t30))


def tnut_engagement(tip, lip, nut):
    """Thread length in the nut: the screw ends `tip` inside the bar's face, the nut sits right behind the lip."""
    return max(0.0, min(tip - lip, nut))


def lip_capacity(throat, mouth, cavity, lip, nut_w, nut_l, Rp02, spread=True):
    """Screw pull that brings the slot lips to yield: each lip is a cantilever from the cavity wall, half the pull
    spread evenly where the nut touches it, thinner toward a 45 degree V mouth. `spread`: the load fans out at 45
    degrees along the bar on its way to the root."""
    s0, s1, root = throat / 2, nut_w / 2, cavity / 2
    worst = 0.0                                             # stress per N of pull
    for s in np.linspace(s0 + 0.05, root, 200):
        t = lip - max(0.0, mouth / 2 - s)
        if t <= 0:
            continue
        end = min(s, s1)
        load = 0.5 * (end - s0) / (s1 - s0)
        m = load * (s - (s0 + end) / 2)
        length = nut_l + (2 * (s - (s0 + end) / 2) if spread else 0.0)
        worst = max(worst, m / (length * t * t / 6))
    return Rp02 / worst


def clamp_force(torque_Nm, K, d):
    return torque_Nm * 1000.0 / (K * d)


def ring_area(od, bore):
    return math.pi / 4 * (od * od - bore * bore)


def slip(n, clamp, mu_face, mu_nut, axial):
    """Pull along the beam against friction only (nothing positive stops the part). First slip: the printed wall on
    the beam's face. Slide-off: the hole play is used up, the screws lean on the hole and the nuts on the lips hold too."""
    first, off = n * clamp * mu_face, n * clamp * (mu_face + mu_nut)
    f = lambda c: c / axial if axial > 0 else float("inf")
    return {"first_slip_N": first, "slide_off_N": off, "sf_first_slip": f(first), "sf_slide_off": f(off)}


def dovetail(side, pull, arm, neck_w, length, hole, tail_h, mount_w):
    """Block on a 45 degree dovetail, pushed sideways `arm` below the neck and pulled off. The neck alone takes the
    bending (safe side: the mount face helps on one side), and the tail takes the pull from the block rocking on the
    mount's edge."""
    m = side * arm
    tail = pull + m / (mount_w / 2)
    net = length - hole
    return {"neck_bending_MPa": m / (net * neck_w ** 2 / 6), "tail_pull_N": tail,
            "neck_tension_MPa": tail / (net * neck_w),
            # each 45 degree lip holds half the pull; it shears off along its height
            "lip_shear_MPa": tail / 2 / (net * tail_h)}


# ------------------------------------------------------------------------------------------------ drops
def drop_height(force, disp, sf, mass, target_sf=1.0):
    """Drop height (mm) at which a linear-elastic part reaches 1/target_sf of its strength: all of m g h goes into
    bending the part (rigid floor, nothing else gives). force/disp: a load case and its movement along the load."""
    energy = 0.5 * force * disp * (sf / target_sf) ** 2      # N mm
    return energy / (mass * G_ACC)


def drop_force(height, stiffness, mass):
    """Peak force of a mass dropped on a spring: W (1 + sqrt(1 + 2 h k / W))."""
    W = mass * G_ACC
    return W * (1 + math.sqrt(1 + 2 * height * stiffness / W))


# ------------------------------------------------------------------------------------------------ the stock's joints
def joint_loads(jd, force, at):
    """A load on the hanging part as beam loads at the joint face, in the vertical (Y) and horizontal (Z) planes:
    {plane: (V, a, M)}, the pull that opens the joint (N, 0 if it closes it) and the twist about the beam (N mm)."""
    Fx, Fy, Fz = force
    out = jd["out"]                                          # +1: the part hangs toward the muzzle, -1: toward the butt
    a = out * (at[0] - jd["face_x"])
    ry, rz = at[1] - jd["yc"], at[2] - jd["zc"]
    return ({"y": (Fy, a, -out * ry * Fx), "z": (Fz, a, -out * rz * Fx)}, max(0.0, out * Fx), ry * Fz - rz * Fy)


def joint_def(cfg, P, name):
    jd = cfg["joints"]["defs"][name]
    d = {k: P.ev(v) for k, v in jd.items() if k not in ("part",)}
    return dict(d, part=jd["part"], name=name)


def solve_system(cfg, P, mat, name, found="nominal", load=None):
    """One system load through its joint, for one wall stiffness. Returns the joint, {plane: BeamResult}, pull, twist."""
    J = cfg["joints"]
    sy = load or J["systems"][name]
    jd = joint_def(cfg, P, sy["joint"])
    force, at = [P.ev(v) for v in sy["force"]], [P.ev(v) for v in sy["at"]]
    planes, pull, twist = joint_loads(jd, force, at)
    k = J["foundation"][found] * min(mat["E_xy"], mat["E_z"])
    clamp = sy.get("clamp")                                  # proof load: the beam's end in a vice, not in the socket
    res = {}
    for ax, (V, a, M) in planes.items():
        if V == 0 and M == 0:
            continue
        L_s = jd["socket_len"]
        kw = dict(EI=J["beam"]["E"] * J["beam"]["I"], L_socket=L_s, L_free=0.0, L_channel=jd["channel_len"],
                  k_socket=k, k_channel=k, V=V, a=a, M=M, gap_socket=jd["socket_gap"], gap_channel=jd["channel_gap"])
        if clamp:
            free = P.ev(clamp["free"])
            kw.update(L_socket=L_s - free, L_free=free, k_socket=J["foundation"]["vice"], gap_socket=0.0)
        res[ax] = solve_beam(**kw)
    return jd, force, at, res, pull, twist


def run(cfg, P, mat_name, cases=None):
    """Every joint check. cases: fea_check results (for the drops), if any. Plain dict, ready for JSON."""
    J, mat = cfg["joints"], cfg["materials"][mat_name]
    bm, sf_min = J["beam"], cfg["settings"]["sf_min"]
    out = {"material": mat_name, "systems": {}, "fasteners": {}, "slip": {}, "drops": {}, "sf_min": sf_min}
    pulls = {}
    for name, sy in J["systems"].items():
        m_name = sy.get("material", mat_name)
        m = cfg["materials"][m_name]
        worst = None
        for found in ("low", "nominal", "high"):
            jd, force, at, res, pull, twist = solve_system(cfg, P, m, name, found)
            Mv, Mh = (res[ax].M_max if ax in res else 0.0 for ax in "yz")
            r = {"beam_MPa": beam_stress(bm, Mv, Mh, pull),
                 # in a vice the inner end presses on steel jaws, not on print
                 "bearing": max((max(0.0 if "clamp" in sy else abs(b.p_socket).max(), abs(b.p_channel).max())
                                 for b in res.values()), default=0.0)
                 / J["beam"]["bearing_w"], "ok": all(b.converged for b in res.values()),
                 "M": (Mv, Mh), "move": {ax: (b.body_y + b.body_slope * jd["out"] * (at[0] - jd["face_x"]))
                                         for ax, b in res.items()}}
            if found == "nominal":
                nom = r
            if worst is None:
                worst = dict(r)
            worst["beam_MPa"] = max(worst["beam_MPa"], r["beam_MPa"])
            worst["bearing"] = max(worst["bearing"], r["bearing"])
            worst["ok"] &= r["ok"]
            worst["move_max"] = max(worst.get("move_max", 0.0), math.hypot(*(list(r["move"].values()) + [0.0, 0.0])[:2]))
        play = play_at_load(jd, at, "clamp" in sy)
        s = {"joint": sy["joint"], "why": sy["why"], "force_N": [round(f, 1) for f in force], "at": [round(x, 1) for x in at],
             "material": m_name, "converged": bool(worst["ok"]),
             "moment_Nm": round(math.hypot(*nom["M"]) / 1000, 1), "beam_MPa": round(worst["beam_MPa"], 1),
             "beam_sf": round(bm["Rp02"] / worst["beam_MPa"], 2) if worst["beam_MPa"] else 1e9,
             "beam_sf_T5": round(bm["Rp02_T5"] / worst["beam_MPa"], 2) if worst["beam_MPa"] else 1e9,
             "beam_sf_T6": round(bm["Rp02_T6"] / worst["beam_MPa"], 2) if worst["beam_MPa"] else 1e9,
             "bearing_MPa": round(worst["bearing"], 2),
             "bearing_sf": round(m["S_xy"] / worst["bearing"], 2) if worst["bearing"] else 1e9,
             "move_mm": round(math.hypot(*(list(nom["move"].values()) + [0.0, 0.0])[:2]), 2),
             "move_max_mm": round(worst["move_max"], 2), "of_which_play_mm": round(play, 2),
             "opening_pull_N": round(pull, 1), "twist_Nm": round(twist / 1000, 2)}
        s["pass"] = bool(s["converged"] and min(s["beam_sf"], s["bearing_sf"]) >= sf_min)
        out["systems"][name] = s
        if "clamp" not in sy:
            pulls[sy["joint"]] = max(pulls.get(sy["joint"], (0.0, "")), (pull, name))
    out["tnut"] = tnut(cfg, mat)
    for name, fd in J["fasteners"].items():
        out["fasteners"][name] = fastener(cfg, P, mat, fd, out["tnut"])
    for name, g in J["slip_groups"].items():
        out["slip"][name] = slip_group(cfg, g, *pulls[g["joint"]], out["tnut"])
    dv = J["dovetail"]
    r = dovetail(**{k: P.ev(v) for k, v in dv["sizes"].items()}, side=dv["side"], pull=dv["pull"])
    util = max((r["neck_bending_MPa"] + r["neck_tension_MPa"]) / mat["S_z"], r["lip_shear_MPa"] / mat["T_z"])
    out["dovetail"] = {k: round(v, 2) for k, v in r.items()} | {"why": dv["why"], "sf": round(1 / util, 1),
                                                                 "pass": bool(1 / util >= sf_min)}
    if cases:
        out["drops"] = drops(cfg, P, mat_name, cases, out["systems"])
        out["proof"] = proof(cfg, cases, out["systems"])
    out["pass"] = all(x["pass"] for g in ("systems", "fasteners", "slip", "drops") for x in out[g].values()) and out["dovetail"]["pass"]
    return out


def play_at_load(jd, at, clamped):
    """Movement at the load from the fit's play alone (screws loose): 2 g / L of rotation in each length."""
    lever = abs(at[0] - jd["face_x"])
    ch = 2 * jd["channel_gap"] / jd["channel_len"]
    so = 0.0 if clamped else 2 * jd["socket_gap"] / jd["socket_len"]
    return (ch + so) * lever


def tnut(cfg, mat):
    """What one beam screw can hold, by the way it lets go. N."""
    t, bm, sc = cfg["joints"]["tnut"], cfg["joints"]["beam"], cfg["joints"]["screw"]
    e = tnut_engagement(t["tip"], bm["lip"], t["thick"])
    counted = max(0.0, e - t["lead_loss"])                   # first turn: chamfers on the screw's end and in the nut
    nut_a, scr_a = thread_shear_areas(sc["d"], sc["pitch"], counted)
    cap = {"nut_thread": nut_a * 0.6 * t["Rm"], "screw_thread": scr_a * 0.6 * sc["Rm"],
           "screw_shank": sc["area"] * sc["Rp02"] * sc["head_factor"],
           "slot_lips": lip_capacity(bm["throat"], bm["mouth"], bm["cavity"], bm["lip"], t["width"], t["length"], bm["Rp02"])}
    ring = ring_area(sc["head_d"], sc["hole_d"])
    head = ring * mat["S_xy"]
    clamp0 = clamp_force(sc["torque"], sc["K"], sc["d"])
    hold = {"the print under the head": head, "the slot lips": cap["slot_lips"]}      # tightening loads both
    first = min(hold, key=hold.get)
    return {"engagement_mm": round(e, 2), "counted_mm": round(counted, 2), "capacity_N": {k: round(v) for k, v in cap.items()},
            "weakest": min(cap, key=cap.get), "weakest_N": round(min(cap.values())), "head_on_print_N": round(head),
            "assumed_torque_Nm": sc["torque"], "clamp_N": round(clamp0), "kept_clamp_N": round(clamp0 * sc["kept"]),
            "head_pressure_MPa": round(clamp0 / ring, 1), "sf_head_pressure": round(head / clamp0, 2),
            "sf_lips_clamp": round(cap["slot_lips"] / clamp0, 2), "torque_limited_by": first,
            "max_torque_Nm": round(hold[first] / cfg["settings"]["sf_min"] * sc["K"] * sc["d"] / 1000, 2)}


def fastener(cfg, P, mat, fd, tn):
    """A screw pulled by an outside load: pull / what holds it (threads, lips, head pressing on and punching the print)."""
    sc = cfg["joints"]["screw"]
    pull = P.ev(fd["pull"])
    seat = P.ev(fd["seat_t"])
    cap = {"head_on_print": tn["head_on_print_N"], "head_punches_print": math.pi * sc["head_d"] * seat * mat["T_z"]}
    if fd.get("nut", "tnut") == "tnut":
        cap |= tn["capacity_N"]
    else:                                                    # DIN 562 square nut pressing on its printed slot floor
        q = cfg["joints"]["square_nut"]
        cap["nut_on_print"] = (q["s"] ** 2 - math.pi / 4 * sc["hole_d"] ** 2) * mat["S_xy"]
        nut_a, _ = thread_shear_areas(sc["d"], sc["pitch"], q["m"])
        cap["nut_thread"] = nut_a * 0.6 * q["Rm"]
    w = min(cap, key=cap.get)
    sf = cap[w] / pull
    return {"why": fd["why"], "pull_N": round(pull), "weakest": w, "capacity_N": round(cap[w]), "sf": round(sf, 2),
            "pass": bool(sf >= cfg["settings"]["sf_min"])}


def slip_group(cfg, g, pull, system, tn):
    sc, mu, sf_min = cfg["joints"]["screw"], cfg["joints"]["friction"], cfg["settings"]["sf_min"]
    r = slip(g["n"], tn["clamp_N"] * sc["kept"], mu["print_on_beam"], mu["nut_on_lip"], pull)
    need = sf_min * pull / (g["n"] * (mu["print_on_beam"] + mu["nut_on_lip"])) / sc["kept"]
    return {"why": g["why"], "screws": g["n"], "pull_N": round(pull), "from": system,
            "first_slip_N": round(r["first_slip_N"]), "slide_off_N": round(r["slide_off_N"]),
            "sf_first_slip": round(r["sf_first_slip"], 2), "sf": round(r["sf_slide_off"], 2),
            "torque_needed_Nm": round(need * sc["K"] * sc["d"] / 1000, 2), "torque_limit_Nm": tn["max_torque_Nm"],
            "torque_fits": bool(need * sc["K"] * sc["d"] / 1000 <= tn["max_torque_Nm"]),
            "pass": bool(r["sf_slide_off"] >= sf_min)}


def proof(cfg, cases, systems):
    """Predicted movement of the loaded point along the load, to compare with the proof load's reading: the part's own
    flex (its load case, held on a rigid beam) + the beam bending and the walls giving + the fit's play."""
    out = {}
    for name, d in cfg["joints"]["proof"].items():
        c, s = cases.get(d["case"]), systems[d["system"]]
        if not c:
            continue
        F_ = float(np.linalg.norm(c["force_N"]))
        part = 2 * c["energy_Nmm"] / F_
        joint, play = s["move_mm"] - s["of_which_play_mm"], s["of_which_play_mm"]
        joint_max = s["move_max_mm"] - s["of_which_play_mm"]
        out[name] = {"why": d["why"], "force_N": round(F_), "part_flex_mm": round(part, 2), "beam_and_walls_mm": round(joint, 2),
                     "play_mm": round(play, 2), "total_tight_mm": round(part + joint, 1),
                     "total_loose_mm": round(part + joint_max + play, 1), "part_sf": c["safety_factor"], "beam_sf": s["beam_sf"],
                     "beam_past_yield": bool(s["beam_sf"] < 1)}
    return out


def drops(cfg, P, mat_name, cases, systems):
    """Drop heights at SF 1 and SF 2 per landing, from a load case's own stiffness and SF; the beam's yield and give
    are added where the landing bends a joint."""
    J, out = cfg["joints"], {}
    for name, d in J["drops"].items():
        c = cases.get(d["case"])
        if not c or "energy_Nmm" not in c:
            continue
        F_ = float(np.linalg.norm(c["force_N"]))
        disp, sf, limit = 2 * c["energy_Nmm"] / F_, c["safety_factor"], c["part"]
        if d.get("system"):
            s = systems[d["system"]]
            Fs = float(np.linalg.norm(s["force_N"]))
            disp += max(0.0, s["move_mm"] - s["of_which_play_mm"]) * F_ / Fs
            if s["beam_sf"] * Fs / F_ < sf:
                sf, limit = s["beam_sf"] * Fs / F_, "beam"
        h1, h2 = (drop_height(F_, disp, sf, J["mass"], t) for t in (1.0, 2.0))
        need = d["target_mm"]
        k = F_ / disp
        out[name] = {"why": d["why"], "case": d["case"], "limit": limit, "stiffness_N_mm": round(k, 1),
                     "height_sf1_mm": round(h1, 1), "height_sf2_mm": round(h2, 1), "target_mm": need,
                     "force_at_target_N": round(drop_force(need, k, J["mass"])),
                     "sf_at_target": round(sf * F_ / drop_force(need, k, J["mass"]), 2)}
        out[name]["pass"] = bool(out[name]["sf_at_target"] >= cfg["settings"]["sf_min"])
    return out


# ------------------------------------------------------------------------------------------------ report
def report_md(r, cfg):
    J, t = cfg["joints"], r["tnut"]
    ok = lambda x: "pass" if x["pass"] else "**FAIL**"
    L = [f"## Joints ({r['material']})", "",
         "Hand calculations (`joint_checks.py`), gate SF " f"{r['sf_min']}. Loads, sizes, friction and strengths are "
         "assumptions listed in `fea_cases.yaml` under `joints:`.", "",
         "### Beams and sockets", "",
         f"Bar yield {J['beam']['Rp02']} MPa ({J['beam']['Rp02_source']}). Shown for comparison, not gated on: T5 at "
         f"{J['beam']['Rp02_T5']} MPa and T6 at {J['beam']['Rp02_T6']} MPa (T6 unconfirmed). Section modulus {J['beam']['W']} mm³, unconfirmed. The beam is taken to carry the whole moment. "
         "Worst of three wall stiffnesses. Movement is at the load point from the joint alone; the play part goes away "
         "while the screws hold.", "",
         "| Load | Joint | Force (N) | Moment (N·m) | Beam stress (MPa) | Beam SF (T4) | If T5 | If T6 | Socket pressure (MPa) | Pressure SF | "
         "Movement (mm) | of it play (mm) | Result |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in r["systems"].items():
        L.append(f"| {k} | {s['joint']} | {s['force_N']} | {s['moment_Nm']} | {s['beam_MPa']} | {s['beam_sf']} | {s['beam_sf_T5']} | {s['beam_sf_T6']} | {s['bearing_MPa']} | "
                 f"{s['bearing_sf']} | {s['move_mm']} (up to {s['move_max_mm']}) | {s['of_which_play_mm']} | {ok(s)} |")
    L += ["", "### T-nut grip", "",
          f"Screw thread in the nut: {t['engagement_mm']} mm of {J['tnut']['thick']} mm, {t['counted_mm']} mm counted. One screw "
          "lets go at: " + ", ".join(f"{k.replace('_', ' ')} {v} N" for k, v in t["capacity_N"].items())
          + f". Weakest: {t['weakest'].replace('_', ' ')}.",
          f"The design gives no tightening torque. {t['assumed_torque_Nm']} N·m is assumed: {t['clamp_N']} N of clamp, "
          f"{t['kept_clamp_N']} N kept after the plastic settles, {t['head_pressure_MPa']} MPa under the head "
          f"(SF {t['sf_head_pressure']}) and an SF of {t['sf_lips_clamp']} on the slot lips"
          + (" (**the lips would start to yield, by this cautious model**)" if t["sf_lips_clamp"] < 1 else "") + ". "
          f"Above {t['max_torque_Nm']} N·m the SF drops below {r['sf_min']}, limited by {t['torque_limited_by']}.", "",
          "| Screw | Pull (N) | Weakest | Holds (N) | SF | Result |", "|---|---|---|---|---|---|"]
    for k, s in r["fasteners"].items():
        L.append(f"| {k} | {s['pull_N']} | {s['weakest'].replace('_', ' ')} | {s['capacity_N']} | {s['sf']} | {ok(s)} |")
    L += ["", "### Slip along the beams", "",
          "Only screw friction stops a part from sliding off its beam. SF is on sliding off; first slip is the start of "
          "play.", "",
          "| Group | Screws | Pull (N) | From | First slip SF | Slide-off SF | Torque needed for SF 2 (N·m) | Torque limit (N·m) | Result |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, s in r["slip"].items():
        L.append(f"| {k} | {s['screws']} | {s['pull_N']} | {s['from']} | {s['sf_first_slip']} | {s['sf']} | {s['torque_needed_Nm']} | "
                 f"{s['torque_limit_Nm']} | {ok(s)} |")
    over = [k for k, s in r["slip"].items() if not s["torque_fits"]]
    if over:
        L += ["", f"**No torque gives SF {r['sf_min']} both ways** for " + ", ".join(over) + ": holding against the pull needs "
              "more than the torque limit allows."]
    d = r["dovetail"]
    L += ["", "### Standing block dovetail", "",
          f"{d['why']}. Neck bending {d['neck_bending_MPa']} MPa, tail pull {d['tail_pull_N']} N, lip shear "
          f"{d['lip_shear_MPa']} MPa: SF {d['sf']} ({ok(d)}).", ""]
    if r.get("proof"):
        L += ["### Proof load: predicted movement at the hook tip", "",
              "For comparison with the reading in issue #117. Tight: the screws hold the play out. Loose: all the play plus the "
              "softest walls. Springback should return everything but the play. Load a few kg first and zero there, or the play "
              "reads as permanent set.", "",
              "| Load | Part flex (mm) | Beam and walls (mm) | Play (mm) | Total, tight (mm) | Total, loose (mm) | Part SF | Beam SF |",
              "|---|---|---|---|---|---|---|---|"]
        for k, s in r["proof"].items():
            L.append(f"| {k}: {s['why']}, {s['force_N']} N | {s['part_flex_mm']} | {s['beam_and_walls_mm']} | {s['play_mm']} | "
                     f"{s['total_tight_mm']} | {s['total_loose_mm']} | {s['part_sf']} | {s['beam_sf']}"
                     f"{' (**past yield: it may stay bent**)' if s['beam_past_yield'] else ''} |")
        L.append("")
    if r["drops"]:
        L += ["### Drops", "",
              f"Whole rifle ({J['mass']} kg), rigid floor, all the energy into the part named (and the beam where the "
              "landing bends a joint). Pessimistic for snow or mud. Elastic only: past SF 1 the aluminium bends and the plastic cracks.", "",
              "| Landing | Limit | Height at SF 1 (mm) | Height at SF 2 (mm) | Target (mm) | Peak force there (N) | SF there | Result |",
              "|---|---|---|---|---|---|---|---|"]
        for k, s in r["drops"].items():
            L.append(f"| {k}: {s['why']} | {s['limit']} | {s['height_sf1_mm']} | {s['height_sf2_mm']} | {s['target_mm']} | "
                     f"{s['force_at_target_N']} | {s['sf_at_target']} | {ok(s)} |")
        L.append("")
    return "\n".join(L)


def main(argv=None):
    import fea_check as F
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build", type=Path)
    ap.add_argument("--material")
    a = ap.parse_args(argv)
    cfg = F.load_config()
    r = run(cfg, F.Params(a.build), a.material or cfg["default_material"])
    print(report_md(r, cfg))
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
