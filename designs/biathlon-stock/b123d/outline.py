"""Side-outline expressions shared by several parts: the skeleton outline's corner points (rear stock, main body and
forestock are each cut from one region of it) and the grip, guard and butt-strut lines. Pure expression strings,
evaluated by Params.ev().
"""

FD, FFD = "-forend_depth", "-forend_fore_depth"
L = "lop_heel"                                # lop runs to the plate centre; the concave plate's ends sit behind it
HEEL_Y = "(-buttplate_drop + buttplate_length / 2)"


def strut_y(x):
    """Upper edge of the butt's lower strut at x (the underside line moved up by frame_web)."""
    return f"rs_low_slope * ({x}) + rs_strut_c"


def rib_hit(xt):
    """Where a rib edge that starts at (xt, rs_win_top) and leans by rib_lean meets the strut."""
    x = f"(({xt}) + rib_lean * (rs_win_top - rs_strut_c)) / (1 + rib_lean * rs_low_slope)"
    return x, strut_y(x)


def gf(y):
    """Grip front X at height y."""
    return f"grip_front_x - grip_lean * (grip_top_y - ({y}))"


def gb(y):
    """Grip back X at height y (chord of the palm-swell arc)."""
    return f"{gf(y)} - grip_depth"


def lf(y):
    """Front face of the guard leg and standing block at height y (one straight line)."""
    return f"guard_front_x - blk_front_rake * (-forend_depth - ({y})) / (block_height - forend_depth)"


def outline_points():
    """The 22 corners of the side outline, heel first, clockwise (index comments match the old single script)."""
    L_, heel_y, fd, ffd = L, HEEL_Y, FD, FFD
    th_top = f"{heel_y} + top_hook_rise + top_hook_t"
    return [
        (f"-{L_}", heel_y),                                                     # 0 heel: top end of the butt plate
        (f"-{L_} - top_hook_reach", f"{heel_y} + top_hook_rise"),               # 1 top hook tip, underside (#25)
        (f"-{L_} - top_hook_reach", th_top),                                    # 2 top hook nose, top
        (f"-{L_} + top_hook_root", th_top),                                     # 3 top hook top, front end
        (f"-{L_} + top_hook_root + top_hook_fall", "comb_top"),                 # 4 the comb starts
        (f"-{L_} + comb_length", "comb_top"),                                   # 5 comb front (riser top)
        ("bolt_clear_x", "wrist_top"),                                         # 6 rear end of the bolt flat
        ("action_rear", "wrist_top"),                                          # 7 bolt flat runs to the action's rear
        ("action_rear + wrist_step", "stock_top_y"),                           # 8 ramp up beside the action
        ("forend_tip", "stock_top_y"),                                         # 9 nose top
        ("forend_tip - tip_rake", "-tip_depth"),                               # 10 nose bottom
        ("tip_sweep_x", ffd),                                                  # 11 underside turns up
        ("belly_x1", ffd),                                                     # 12 drop-belly ramp, front
        ("belly_x0", fd),                                                      # 13 drop-belly ramp, rear
        ("belly_ramp_x0 + belly_ramp", fd),                                     # 14 ramp down from the wrist to the belly
        ("belly_ramp_x0", "finger_hole_y1"),                                   # 15 ramp top (2026-12-11: at the guard leg, was the opening front)
        (f"{gb('wrist_under_y')} - wrist_ramp", "wrist_under_y"),              # 16 behind the grip
        ("wrist_heel_x", "wrist_heel_y"),                                      # 17
        (f"-{L_} + hook_thickness", "fork_hook_y"),                             # 18 hook root, underside
        (f"-{L_} - hook_reach", "hook_tip_y - hook_tip_t"),                     # 19 bottom hook nose, bottom
        (f"-{L_} - hook_reach", "hook_tip_y"),                                  # 20 bottom hook tip
        (f"-{L_}", "butt_bot_y"),                                               # 21 toe
    ]


def fork_points():
    """The swept-fork outline: the same points with the level core line point inserted before the hook sweep."""
    P = outline_points()
    return P[:18] + [("fork_core_x", "fork_core_y")] + P[18:]
