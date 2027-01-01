"""Design parameters for the stock: every parameter row the build uses beyond the fit registry (DEMO_PARAMS), the
variant presets (standing block, butt, sling) and the build switches. stock_params_eval.py lays these rows over the
stock_params.py registry; heart.py and parts.py read the evaluated values. Edit design dimensions here.
"""

import os

DATUM = 1000.0  # mm
OBSOLETE_PARAMS = ("snap_bead", "chk_depth_grip", "ob_ft_fit", "chk_bungee_win", "bcl_depth", "bcl_exit", "bcl_jaw", "bcl_len", "bcl_well_d", "bcl_wide", "bcv_back", "bcv_front", "bcv_half", "bcv_tail", "chk_bungee_bolt", "chk_clip_depth", "chk_clip_tab", "clip_bar_w", "clip_bead", "clip_end", "clip_lip_t", "clip_ramp", "clip_slot_w", "clip_tab_half", "clip_tab_len", "clip_tab_t", "snap_fit", "snap_lip", "snap_r", "snap_t", "round_dz", "round_dx", "chk_round_bed", "round_dy", "chk_round_cbore", "chk_round_action", "chk_round_ibu",
                   "chk_round_flat", "chk_round_channel", "chk_round_web", "chk_round_depth", "chk_fjv_rounds", "hs_tenon_len", "hs_tenon_w", "hs_tenon_h", "hs_screw_len", "hs_screw_x1", "hs_screw_x2",
                   "hs_screw_z2", "hs_cbore", "clamp_t", "clamp_cbore", "chk_clamp_floor", "chk_depth_clamp", "sling_seat_d", "sling_seat_r", "chk_hs_screws", "chk_hs_sling", "fj_head_wall", "fj_bolt_len", "fj_nut_x1", "fj_pocket_w", "chk_fj_nut_gap", "chk_fj_pocket_slots",
                   "chk_fj_pocket_flat", "fj_pocket_len", "fj_head_x", "chk_fj_pocket_hand", "chk_round_bolt", "rj_nut_x0", "rj_bolt_len", "rj_head_x", "chk_rj_nut_gap", "chk_rj_nut_nose", "chk_rj_nut_nose_f",
                   "chk_pillar_mag", "act_receiver_d", "sling_tab_r", "rel_len", "guard_div",
                   "block_top_len", "grip_toe", "rs_rib_x", "saddle_h", "block_bolt_x", "block_insert_depth",
                   "chk_slot_pillar", "chk_key_slot", "act_slot_x0", "act_slot_x1", "act_slot_w",
                   "wrist_facet_w", "wrist_facet_h", "chk_belly_step", "chk_rel_travel", "chk_bolts_centred", "sling_head_h", "finger_clear", "blk_scoop_d", "chk_comb_length", "chk_pad_pocket", "guard_gusset_r", "collar_h", "nose_cap", "core_neck", "chk_gusset_bolt", "rail_w", "rail_h", "rail_y", "chk_rail_barrel", "chk_rail_web", "rail_x0", "rail_len", "rail_screw_inset", "rail_nut_depth", "chk_rail_nose", "anchor_y", "anchor_sleeve_d", "anchor_head_d", "anchor_head_h", "anchor_washer_d", "anchor_washer_t", "blk_win_web", "block_slot_r", "chk_block_top_flat", "collar_round", "rear_cap", "wrist_round", "heel_len", "cb_nut_depth", "chk_cb_tail", "chk_cb_wall_nut", "bungee_pocket_w", "bungee_pocket_d", "chk_bungee_window", "chk_bungee_under", "chk_bungee_floor", "bclamp_bolt_y", "rj_bolt_z", "rj_engage", "rj_seat_x", "chk_head_rear_joint", "chk_rj_head_window",
                   # r48: rear cross bolts, front studs, bungee clamp, rear harness inserts, every TPU part (#24, #30, #37)
                   "chk_cb_head", "chk_cb_wall_head", "chk_cb_tongue_wall", "chk_cb_web", "chk_cb_pitch", "cb_slot_z0", "cb_nut_out_z",
                   "cb_seat_z", "cb_x1", "cb_x2", "cb_head_h", "cb_head_d", "cb_cbore", "cb_cbore_d", "cb_bolt_len",
                   "chk_bclamp_window", "chk_bclamp_under", "chk_bclamp_top", "chk_bclamp_head", "chk_bclamp_flush",
                   "chk_bclamp_insert", "chk_bclamp_groove_floor", "chk_bclamp_engage", "bclamp_bolt_x", "bclamp_cbore",
                   "bclamp_bolt_len", "bclamp_t", "bclamp_fit", "bclamp_pocket_d", "bclamp_r", "bclamp_top", "bclamp_x0",
                   "bclamp_x1", "bclamp_w", "bclamp_h", "bungee_groove_w", "bungee_groove_d",
                   "chk_harness_rear_lo", "chk_harness_rear_hi", "harness_pitch", "harness_rear_y",
                   "chk_head_front_joint", "chk_fj_seat_wall", "chk_front_bolt_joint", "fj_bolt_z", "fj_engage", "fj_nut_x0",
                   "fj_seat_x", "joint_cbore_d", "joint_head_d", "joint_head_clear",
                   "chk_sleeve_tuck_wall", "chk_grip_tpu_side", "chk_grip_tpu_back", "chk_pad_slots", "chk_head_cap",
                   "tpu_wall", "sleeve_tuck", "lip_t", "lip_len", "grip_core_depth", "grip_core_width", "grip_core_round",
                   "cap_t", "cap_cbore", "pad_t", "pad_wrap", "keel_w", "keel_flare", "keel_h", "spine_d", "detent_w", "detent_d",
                   "heel_sweep")
# Option C (Darren 2026-12-08, design/option-c-backbone/, DESIGN_HISTORY.md §22): the "heart" (main body with the
# action cradle, both wells, guard, standing block and grip, one PAHT-CF print) carries two 20 x 20 slot-6 aluminium
# profiles: the backbone. The forestock and rear stock are one-piece bodies that slide over the beams and are held by
# DIN 7984 M5 screws into drop-in T-nuts. No dovetails, no joint bolts, no centre split. The hand stop is printed apart
# (zero-support D4) and located by a key in the forestock's underside.
OPTION_C = os.environ.get("OPTION_C", "1") != "0"
# Marking (Darren 2026-11-29): athlete name, club and a configuration serial, debossed on the main body's mag side
# below the flute. Name and club come from the fit record (client.name / client.club_nation, stored by the loader as
# design attributes); a non-empty value here overrides it, like a [manual] parameter. The serial is derived, never typed:
# stock_params.config_serial(every user parameter, name, club, STOCK_REVISION). DESIGN_HISTORY.md §15.
# Solid rear bar (Darren 2026-12-30, #132; test design rb1 of #129): a drilled and tapped 20 x 20 bar in 6082-T6 or
# 6061-T6 in place of the slotted rear beam, the rear joint face 15 mm further back, a deeper root on the bottom hook.
# ON by default (r69); SOLID_BAR=0 builds r68's layout. r70 (Darren 2027-01-01): the bar is a T-slot, not a V-slot, so the
# printed ribs and the modelled bar follow his drawing, in both layouts.
SOLID_BAR = os.environ.get("SOLID_BAR", "1") != "0"
REVISION = "r70" if SOLID_BAR else "r68"
STOCK_REVISION = os.environ.get("STOCK_REVISION", REVISION)
MARKING = {"athlete_name": "Darren Ditto", "athlete_club": "CNSC"}   # prototype values; set to "" to use the fit record
MARK_FONT = "Arial"
# Standing block (Darren 2026-11-30): the guard and the top blk_mount_t of the block are a FIXED mount point, the same
# for every stock. Below the mount plane the block is a selectable variant, joined to the mount and printed with it as
# one piece (no fasteners). STANDING_BLOCK_TYPE picks the preset; each preset only sets the variant parameters below.
BLOCK_TYPES = {
    1: {"label": "slab", "block_drop": "28 mm", "blk_bottom_w": "guard_width", "blk_saddle_sag": "0 mm"},
    2: {"label": "palm saddle", "block_drop": "36 mm", "blk_bottom_w": "42 mm", "blk_saddle_sag": "6 mm"},
}
STANDING_BLOCK_TYPE = int(os.environ.get("STANDING_BLOCK_TYPE", "2"))
_BT = BLOCK_TYPES[STANDING_BLOCK_TYPE]
# Butt (Darren 2026-12-04, r58): BUTT_TYPE picks the visible rear stock. Both are built every time: the visible one is the
# component rear_stock (exported, rendered, balanced); the other is kept as rear_stock_<label> with its lightbulb off, so
# it can be compared or swapped in by rebuilding with the other BUTT_TYPE. Exports and renders skip hidden components.
#   1 = skeleton: the r42-r57 butt, one thickness opened by two windows (DESIGN_HISTORY.md §10 "Organic butt").
#   2 = swept fork: a solid core from the rear joint back to a fork, an open belly under it, one rounded teardrop window
#       between the comb and a 20 mm lower arm that sweeps down into the hook root (DESIGN_HISTORY.md §17).
BUTT_TYPES = {1: {"label": "skeleton"}, 2: {"label": "fork"}}
BUTT_TYPE = int(os.environ.get("BUTT_TYPE", "2"))
_BUTT_ALT = 3 - BUTT_TYPE
# Sling (Darren 2026-12-07, r59): the hand stop and the old sling clamp plate are one printed piece. The sling's end tab
# slides into a slot inside the hand stop, mouth toward the butt; a centre channel lets the raised brass grommet round
# the eyelet slide in to the bolt line; one low-head M5 bolt goes up from a recess in the underside, through the tab's
# eyelet, into a captive nut. SLING_TYPE picks the preset (fit record: sling_type); each preset only sets the tab.
#   tab_w / tab_t: tab width and thickness away from the brass; hole_d: eyelet hole; hole_inset: tab tip to hole centre;
#   grom_d: grommet outside diameter; grom_h: total thickness across the grommet (top of brass to bottom of brass).
SLING_TYPES = {
    1: {"label": "Larsen", "sling_tab_w": "40 mm", "sling_tab_t": "3.5 mm", "sling_hole_d": "5.5 mm",
        "sling_hole_inset": "20.5 mm", "sling_grom_d": "12 mm", "sling_grom_h": "5.5 mm"},
    2: {"label": "Anschütz", "sling_tab_w": "40 mm", "sling_tab_t": "3.5 mm", "sling_hole_d": "5.5 mm",
        "sling_hole_inset": "20.5 mm", "sling_grom_d": "12 mm", "sling_grom_h": "5.5 mm"},
}
SLING_TYPE = int(os.environ.get("SLING_TYPE", "1"))   # the builder phase will take this from the fit record
_ST = SLING_TYPES[SLING_TYPE]

# Option D (Darren 2026-12-13 sample; 2026-12-14 "Make option D the build style"): topology-led recessed panels from
# the BESO proposal (topo_proposal.py, panel variant). ON by default; OPTION_D=0 builds the previous style (r66). The
# numbers live here, not as parameter rows; the style change shows in the serial through the design revision (r67). Panels are recessed the same way as the rear panel: 45 degree walls, rim and floor blends.
#   fore_side: a long panel on the face (harness) side, between the front joint and the harness boss, where BESO
#              took the outer layer away. fore_nose: one panel each side of the nose, ahead of the harness boss and
#              the spare-mag pad. main_side: the main body's two sides, nearly full
#              length (2026-12-14). The rear stock keeps its panel (rear_window_type 2): BESO's rear removal falls inside it.
OPTION_D = os.environ.get("OPTION_D", "1") != "0"
BUILD_REVISION = REVISION if OPTION_D else "r66"      # written into the serial (stock.py, build_athlete.py)
OPTION_D_PANELS = {
    # round 2 (Darren 2026-12-13: "deeper", main body too). Depths keep at least 4.5 mm of wall to the barrel channel,
    # the beam channels and the action inlet (measured on b1).
    "fore_side": {"part": "forestock", "x0": "front_split + 25 mm", "x1": "harness_front_position - 40 mm",
                  "y0": "-42 mm", "y1": "-12 mm", "depth": "10 mm", "corner_r": "12 mm", "sides": "face"},
    "fore_nose": {"part": "forestock", "x0": "harness_front_position + 32 mm", "x1": "forend_tip - 20 mm",
                  "y0": "-40 mm", "y1": "-12 mm", "depth": "10 mm", "corner_r": "12 mm", "sides": "both"},
    # main body (Darren 2026-12-14, screenshot + card "Build as drawn"; supersedes main_mag, r67): the main body prints
    # bottom down, so both sides are walls and take the same panel. It runs from just behind the front beam screw
    # (X 201) to just ahead of the rear beam screw (X -88): 4 mm deep at X 50 and forward (the IBU sticker sits on that
    # flat floor, >= 40 x 50), easing to 1.5 mm at the rear end. Behind X 26 it steps down to Y -23 (an S of two
    # rounds) to clear the thin wall under the bolt notch, and its bottom rises to Y -47 to clear the grip guard
    # pocket: >= 4.5 mm of wall everywhere (measured on b1). The top wall leans 45 degrees (an overhang in print); the
    # bottom and end walls stand square (they face up or sideways in print). Outline corners rounded corner_r, the
    # S-steps s_r (Darren: "rounded consistent with the other panels").
    "main_side": {"part": "main_body", "sides": "both",
                  "top": [(201, -7), (50, -7), (32, -21), (26, -23), (-88, -23)],
                  "bottom": [(-88, -47), (44, -47), (60, -53), (201, -53)],
                  "corner_r": 8, "s_r": 12,
                  # front bottom corner r 3, so the sticker floor X 150-200 stays a full 40 x 50
                  "small_corners": [((189, 201, -53, -37), 3)], "depth": 4, "depth_rear": 1.5, "x_flat": 50,
                  "top_wall": 45, "rim_blend": 1, "floor_blend": 1},   # 1 mm blends keep the sticker floor >= 40 tall
    "wall_ang": "45 deg", "blend": "3 mm",
}

# r2 values (PR 3) that differ from the r1 registry defaults: written as [manual] so the
# loader leaves them alone on the next run. New demo-only shape parameters are [demo].
# What an athlete's fit record may change (Darren 2026-11-24): stock length (lop), cheek height (cheek_to_eye),
# hand stop position, the two harness connector positions, and which side the spare magazines sit on. Every other
# dimension is locked: the rows below pin the ones the loader would otherwise drive from body measurements.
USER_FITTED = ("lop", "cheek_to_eye", "handstop_position", "harness_front_position", "harness_rear_position", "face_side")
DEMO_PARAMS = [
    ("buttplate_length", "mm", "150 mm", "[manual] locked: butt plate heel to toe"),
    ("buttplate_drop", "mm", "60 mm", "[manual] locked: bore to butt-plate centre"),
    ("buttplate_curve_radius", "mm", "150 mm", "[manual] locked: curve of the butt plate"),
    ("hook_drop", "mm", "15 mm", "[manual] locked: butt-plate bottom to hook contact"),
    ("hook_radius", "mm", "150 mm", "[manual] locked: hollow of the bottom hook's top face (armpit contact); 150 keeps the 82 mm hook about 13 mm thick (r48)"),
    ("hook_tip_t", "mm", "14 mm", "[manual] locked: thickness of the hook's rounded nose"),
    ("hook_reach", "mm", "80 mm", "[manual] locked: bottom hook tip behind the butt plate (Darren 2026-11-28, #25: 55 -> 82, his factory hook reads 81.9; 80 so the rear stock fits the H2S on its side)"),
    ("hook_tip_w", "mm", "10 mm", "[demo] decided (Darren 2026-11-28, #25): the bottom hook tapers below the toe to this width at its tip, to fit the armpit"),
    ("top_hook_reach", "mm", "36 mm", "[demo] decided (Darren 2026-11-28, #25; 44 -> 36 on 2026-11-29 with the bottom hook at 80, so the rear stock fits the H2S on its side): top hook tip behind the butt plate"),
    ("top_hook_rise", "mm", "4 mm", "[demo] top hook: tip underside above the heel"),
    ("top_hook_t", "mm", "14 mm", "[demo] top hook: thickness of its rounded nose"),
    ("top_hook_radius", "mm", "60 mm", "[demo] top hook: hollow of its underside (shoulder contact)"),
    ("top_hook_root", "mm", "8 mm", "[demo] top hook: its top runs this far ahead of the heel before falling to the comb"),
    ("top_hook_fall", "mm", "30 mm", "[demo] top hook: length of the fall from the hook top down to the comb"),
    ("butt_w", "mm", "25 mm", "[demo] decided (Darren 2026-11-28, #36): butt body and struts width (factory 25)"),
    ("plate_w", "mm", "40 mm", "[demo] decided (Darren 2026-11-28, #36): the butt plate face flares to this width at the shoulder"),
    ("plate_flange", "mm", "plate_thickness - 2 mm", "[demo] depth of the plate_w flange behind the butt plate face (bevelled back to butt_w)"),
    ("kink_r", "mm", "40 mm", "[demo] large round on the top-view kinks of the butt (joint flare, hook taper)"),
    ("comb_width", "mm", "butt_w", "[manual] r48: comb (cheek) thickness = butt body width (IBU MC 3.1.6.4 b, <= 40)"),
    ("butt_sagitta", "mm", "buttplate_curve_radius - sqrt(buttplate_curve_radius * buttplate_curve_radius - buttplate_length * buttplate_length / 4)", "[demo] derived: depth of the concave butt face"),
    ("m_AA", "mm", "355 mm", "[fit] AA Current length of pull: 355 measured on Darren's factory 1827F, trigger blade to butt-plate centre (2026-11-28, #32)"),
    ("lop_heel", "mm", "lop + butt_sagitta", "[demo] derived (r48): lop runs to the plate centre; the concave plate's heel and toe sit butt_sagitta further back"),
    # ---- grip sized to the hand (Darren 2026-11-25): only the TPU sleeve follows these; the rigid core is fixed
    ("grip_circumference", "mm", "PI * m_M", "[manual] fitted: grip girth = PI x M (largest dowel the fingertips just meet the palm around)"),
    ("prone_hand_length", "mm", "m_J", "[manual] r59 (Darren 2026-12-07): hand width (form C = J); the forend rise ends this far behind the hand stop"),
    ("mag_holder_count", "", "4", "[manual] locked: four spare magazines"),
    ("barrel_d", "mm", "22 mm", "[manual] UNUSED since template phase 3 (2026-12-12): the channel follows the action's measured barrel profile (brl_*). Locked: set by the action, not by the athlete"),
    ("barrel_float", "mm", "3 mm", "[manual] UNUSED since template phase 3 (brl_float_min). r48 (#22, #9): barrel channel dia 28 (collar dia 24.2 x 10.1, barrel 18.05)"),
    ("chk_holder_joint", "mm", "mag_holder_start - front_split - 5 mm", "[manual] the spare-mag slots start ahead of the front joint"),
    ("chk_holder_hand", "mm", "0 mm", "[manual] superseded: the prone pad sits below the slots, so the two no longer compete"),
    ("chk_rail_handstop", "mm", "0 mm", "[manual] superseded by the chk_harness_* checks"),
    ("mag_side", "", "-face_side", "[demo] side of the spare-mag slots: +1 = shooter's right, -1 = left. Default is the side away from the face; set +1 or -1 to choose. The slots always sit in the same place along the forestock"),
    ("sight_line_above_bore", "mm", "45 mm", "[manual] measured (Darren 2026-11-28, #15): bore centre to rear sight aperture centre"),
    ("forend_tip", "mm", "455 mm", "[manual] locked: forestock length; the hand stop moves along it"),
    ("forend_depth", "mm", "62 mm", "[manual] restyle: 6 mm webs above and below the mag slots; IBU MC 3.1.6.4 a"),
    ("grip_depth", "mm", "40 mm * grip_circumference / 125.7 mm", "[manual] fitted: front to back, scales with the girth (40 mm at 125.7 mm); grows toward the palm, the front stays put"),
    ("grip_width", "mm", "36 mm * grip_circumference / 125.7 mm", "[manual] fitted: side to side, scales with the girth (36 mm at 125.7 mm)"),
    ("grip_length", "mm", "100 mm", "[manual] decided (Darren 2026-12-08, review F-09): grip length 100 mm, its own row (was = J, shared with prone_hand_length). The grip is not part of the IBU 140 mm depth (see invariant ibu-depth-140)"),
    ("chk_grip_size_max", "mm", "body_width - 8 mm - grip_width", "[demo] USER-FITTED RANGE (range sweep 2026-12-12): the grip stays at least 4 mm a side inside the main body where it is countersunk into it (grip diameter M up to about 46; at 48 the countersink fails)"),
    ("chk_grip_size_min", "mm", "grip_depth - 32 mm", "[demo] USER-FITTED RANGE (range sweep 2026-12-12): the grip is at least 32 mm front to back (grip diameter M from 32); at 30 the rear tab's sweep leaves a 0.5 mm blade"),
    ("grip_swell", "mm", "m_G / 20", "[manual] fitted: palm swell depth on the grip's back = palm length G / 20 (starting rule, tune after the first print)"),
    ("grip_angle_deg", "deg", "78 deg", "[manual] restyle: raked like current biathlon grips"),
    ("mag_holder_start", "mm", "anc_spare_mags_x", "[manual] template anchor (phase 2), X 252 on the 1827F. Darren 2026-12-08 (review F-02 a): row from X 252, clear of the option B front tubes (was 242 since r59, 222 since r2)"),
    ("mag_holder_wall", "mm", "8 mm", "[manual] web between the spare-mag slots, re-spaced for the 36 mm slots"),
    ("mag_holder_top", "mm", "-20 mm", "[manual] r48: 1 mm lower, so the Ø28 barrel channel keeps a 6 mm web over the slots"),
    ("min_wall", "mm", "6 mm", "[demo] thinnest structural web allowed in PAHT-CF"),
    # ---- option C backbone (Darren 2026-12-08): sizes of the bought profile and where the two beams sit. Defined here,
    # above every row that uses them. Unused (but harmless) when OPTION_C is off.
    ("oc_w", "mm", "20 mm", "[demo] option C backbone: 20 x 20 T-slot aluminium profile, 6063-T6 (Darren's drawing and spec sheet 2027-01-01; before r70 a V-slot), nominal size (Darren 2026-12-08: use the manufacturer's sizes; his bar measures 19.85); M5 slide-in T-nuts 15 x 10 x 4.2"),
    ("oc_slot_w", "mm", "6.2 mm", "[demo] option C: slot opening between the lips (Darren's drawing 2027-01-01)"),
    ("oc_mouth_w", "mm", "7.35 mm", "[demo] option C: width of the small step at the slot's outer edge. Not dimensioned on the drawing, scaled from it; no printed part relies on it"),
    ("oc_mouth_d", "mm", "0.9 mm", "[demo] option C: depth of that step, scaled from the drawing"),
    ("oc_lip_t", "mm", "1.8 mm", "[demo] option C: thickness of the slot lips (drawing)"),
    ("oc_cav_w", "mm", "10.9 mm", "[demo] option C: widest part of the slot, behind the lips, where the 10 mm T-nut slides (drawing)"),
    ("oc_core_w", "mm", "7.8 mm", "[demo] option C: width of the bar's core between two opposite slot floors (drawing)"),
    ("oc_web_t", "mm", "1.1 mm", "[demo] option C: thickness of the four diagonal webs (drawing)"),
    ("oc_bore_d", "mm", "5 mm", "[demo] option C: centre bore (drawing)"),
    ("oc_corner_r", "mm", "2 mm", "[demo] option C: radius of the bar's outer corners (drawing)"),
    ("oc_slot_d", "mm", "(oc_w - oc_core_w) / 2", "[demo] derived option C: slot depth from the face to its floor, 6.1"),
    ("oc_fit", "mm", "0.2 mm", "[demo] option C: gap per side between the profile and its printed channel (the epoxy bond line in the heart, a close slide fit in the forestock and rear stock)"),
    ("oc_rib_h", "mm", "1.5 mm", "[demo] option C: height of the printed rib that stands into a slot (Darren 2026-12-08: no gap between print and extrusion); inside the 1.8 lips, so it clears the T-nuts"),
    ("oc_rib_w", "mm", "oc_slot_w - 2 * oc_fit", "[demo] derived option C: rib width at its root: the slot opening less the fit (r70; a V-slot rib was 8.8 wide and would not go into a T-slot)"),
    ("oc_rib_tip", "mm", "oc_rib_w - 2 * oc_rib_h", "[demo] derived option C: rib width at its tip (45 degree flanks, so it prints in any orientation)"),
    ("oc_end_gap", "mm", "0.5 mm", "[demo] option C: room past each beam end in its channel"),
    ("oc_tip", "mm", "5 mm", "[demo] option C: every beam screw ends this far inside the slot: through the 1.8 lip and the 4.2 mm T-nut (measured), 1.1 mm short of the slot floor"),
    ("oc_fb_len", "mm", "330 mm", "[demo] option C front beam: cut length; ONE cut of a 500 mm bar at 330 (Darren 2026-12-08), the rest is the rear beam"),
    ("oc_fb_x0", "mm", "anc_action_front_x + 7 mm", "[demo] option C front beam: rear end, 7 mm ahead of the cradle pocket (template anchor) (clear of the front bedding pillar); 3 -> 7 when the action front moved back 4 mm (2026-12-14), so the beam stays at X 140"),
    ("oc_fb_x1", "mm", "oc_fb_x0 + oc_fb_len", "[demo] derived option C: front beam front end"),
    ("oc_fb_y", "mm", "-29 mm", "[demo] option C front beam: centre height, under the barrel channel; 1 mm up (oc2) so the harness boss on its centre line clears the belly facet's round"),
    ("oc_rb_len", "mm", "168 mm", "[demo] option C rear beam: the rest of the 500 mm bar after the one cut (167 to 169 with the saw kerf; its channel is 169 long)"),
    ("oc_rb_x1", "mm", "anc_trig_nose_x - 5 mm", "[demo] option C rear beam: front end, 5 mm behind the trigger pocket's nose (template anchor)"),
    ("oc_rb_x0", "mm", "oc_rb_x1 - oc_rb_len", "[demo] derived option C: rear beam rear end, ahead of the harness bungee holes"),
    ("oc_rb_y", "mm", "-36 mm", "[demo] option C rear beam: centre height, under the cradle floor and the bolt flat"),
    # ---- body section
    ("butt_round", "mm", "4 mm", "[demo] edge round on the rear stock's sides (r48: smaller, so the 10 mm hook tip keeps a flat)"),
    ("body_round", "mm", "6 mm", "[demo] edge round on the side faces of every rigid part"),
    ("belly_w", "mm", "10 mm", "[demo] belly facet under the forend: width taken off the bottom face"),
    ("belly_h", "mm", "5 mm", "[demo] belly facet: height taken off the side face (must stay under the step up to the wrist: chk_belly_step)"),
    ("pocket_r", "mm", "5 mm", "[demo] corner radius of the inlet pockets and openings, as on Darren's stock (estimated 4 to 6 mm from photos)"),
    ("chk_mark_round", "mm", "forend_depth - body_round - belly_h - 2 mm - marking_height",
     "[demo] MC 3.1.6.4 l: flat side of the forend stays >= 40 mm high after rounding and the belly facet"),
    ("tip_round", "mm", "8 mm", "[demo] forend nose and hook corner"),
    ("tip_rake", "mm", "6 mm", "[demo] forend nose leans back by this much"),
    ("tip_depth", "mm", "38 mm", "[demo] bore to the bottom of the forend nose"),
    ("comb_nose", "mm", "12 mm", "[demo] heel to comb, and comb to wrist ramps"),
    ("bolt_thumb_room", "mm", "26.5 mm", "[manual] measured (Darren 2026-11-28, #16): thumb room behind the fully retracted bolt, from his factory stock; the riser front face is raked back over comb_rise"),
    ("bolt_clear_x", "mm", "action_rear - act_bolt_travel - bolt_thumb_room", "[demo] derived: the stock stays below the bolt from the action's rear back to here"),
    ("wrist_top", "mm", "-(act_bed_w / 2 + 2 mm)", "[demo] derived: the flat behind the action sits 2 mm below the receiver's underside, so the bolt and the thumb pass over it"),
    ("comb_rise", "mm", "max(18 mm, comb_top - wrist_top)", "[demo] length of the ramp from the bolt flat up to the comb: 18 mm, longer for a high comb so the ramp never leans past 45 degrees (the rear stock prints butt up, so a steeper ramp would need support; range sweep 2026-12-12)"),
    ("wrist_step", "mm", "10 mm", "[demo] length of the ramp from the bolt flat up to the stock top beside the action; it starts at the action's rear"),
    ("wrist_sweep", "mm", "24 mm", "[demo] build123d: beside the action the stock rises from the bolt flat at the action's rear to the stock top in an S-curve of two equal rounds over this length, matching the comb's S-curve (Darren 2026-12-10: the 10 mm ramp read as a hard angle)"),
    ("notch_sweep", "mm", "24 mm", "[demo] build123d: the bolt notch's front end rises from the notch floor to the stock top in an S-curve over this length ahead of the notch, bolt side only (Darren 2026-12-10: square step beside the safety read as a hard angle)"),
    ("comb_length", "mm", "lop_heel + bolt_clear_x - comb_rise", "[manual] derived: the comb starts behind the bolt's travel and the thumb, whatever the length of pull"),
    ("chk_wrist_socket", "mm", "wrist_top - (rear_tongue_y + rear_tongue_height / 2) - 5 mm", "[demo] 5 mm of wall between the bolt flat and the rear joint socket"),
    ("comb_front_r", "mm", "24 mm", "[demo] the comb turns down to the bolt flat in an S-curve of two of these rounds"),
    ("chk_comb_flat", "mm", "comb_length - top_hook_root - top_hook_fall - 80 mm", "[demo] USER-FITTED RANGE: at least 80 mm of level comb left for the cheek"),
    ("chk_comb_hook", "mm", "top_hook_fall - 5 mm", "[demo] USER-FITTED RANGE (range sweep 2026-12-12): the comb stays at least 5 mm under the top hook's top, so the hook still falls to it (a cheek-to-eye under about 17 mm would lift the comb past the hook)"),
    ("heel_sweep_r", "mm", "15 mm", "[demo] round where the comb turns down to the heel"),
    ("hook_sweep_r", "mm", "20 mm", "[demo] round where the butt underside turns into the hook"),
    ("strut_round", "mm", "5 mm", "[demo] edge round of the butt's window rims, so the rib, strut and plate post are rounded bars"),
    ("hook_thickness", "mm", "30 mm", "[demo] butt face to the hook's underside corner"),
    ("hook_round", "mm", "6 mm", "[demo]"),
    ("butt_bot_y", "mm", "-buttplate_drop - buttplate_length / 2", "[demo] derived: bore to butt-plate toe"),
    ("hook_tip_y", "mm", "butt_bot_y - hook_drop", "[demo] derived"),
    # ---- wrist and grip
    ("wrist_ramp", "mm", "7 mm", "[demo]"),
    ("wrist_heel_x", "mm", "-130 mm", "[demo]"),
    ("wrist_heel_y", "mm", "-52 mm", "[demo]"),
    ("wrist_heel_r", "mm", "60 mm", "[demo] sweep from the wrist into the butt underside (its tangent must stay behind the rear joint)"),
    ("grip_top_y", "mm", "-55 mm", "[demo] derived: the grip hangs from the wrist underside"),
    ("grip_lean", "", "tan(90 deg - grip_angle_deg)", "[demo] grip lean per mm of height"),
    ("grip_fwd", "mm", "18 mm", "[demo] Darren 2026-12-10 (print test, trigger sat far forward in the guard): grip and the guard opening's rear 18 mm forward, so the opening's rear is 31 behind the trigger blade as on his factory 1827F (scan)"),
    ("grip_front_x", "mm", "-trigger_reach + 20 mm + grip_fwd", "[demo] derived: grip front at its top; fixed, so the trigger reach and the rigid front strip never move with the hand"),
    ("grip_offset", "mm", "0 mm", "[demo] grip centre offset toward the away (palm) side"),
    ("butt_flare_len", "mm", "45 mm", "[demo] the butt is as wide as the main body at the rear joint and narrows to comb_width over this length, so there is no step at the joint"),
    ("butt_flare_land", "mm", "8 mm", "[demo] r52 joint flow: the butt keeps the main-body width this far behind the rear joint before it narrows, so the taper's large kink round sits wholly on the rear stock and the sides run tangent across the joint"),
    ("butt_flare_x", "mm", "rear_split - butt_flare_land - butt_flare_len", "[demo] derived: where the butt reaches comb_width"),
    ("chk_flare_land", "mm", "butt_flare_land - kink_r * (body_width - butt_w) / (4 * butt_flare_len) - 1 mm", "[demo] r52: the kink round at the start of the butt taper stays behind the rear joint face"),
    ("flute_d", "mm", "1.5 mm", "[demo] depth of the side flutes that carry the spare-mag slot line along the main body and the forestock's face side"),
    ("flute_x0", "mm", "0 mm", "[demo] rear end of the main body's flutes (ahead of the bolt-handle notch)"),
    # ---- spare rounds (Darren 2026-12-04, r58; were in the main body's marking side in r56/r57, the underside before):
    # one horizontal row of six .22 LR bores in the swept-fork butt's comb, on the side away from the cheek
    # (round_side = -face_side), on the solid core ahead of the bungee cleat. Same bore as r56: snug, 21 deep, rim lip at the
    # mouth, each bore leaning round_tilt so a round settles in when the rifle is carried muzzle up (going in, toward the
    # butt plate here). Swept fork only; the skeleton butt has none.
    ("round_d", "mm", "5.7 mm", "[demo] .22 LR case diameter"),
    ("round_bore_d", "mm", "round_d + 2 * fit_snug + hole_shrink", "[demo] #20: snug bore for a spare round"),
    ("round_lip_d", "mm", "round_d - 0.15 mm", "[demo] #20: rim lip at the mouth grips the case"),
    ("round_lip_h", "mm", "0.8 mm", "[demo] #20: rim lip height (measured at the deep side of the slanted mouth)"),
    ("round_depth", "mm", "21 mm", "[demo] r58: bore depth along its axis from the mouth centre (as r56); the rim and about 4 mm of case stand proud"),
    ("round_tilt", "deg", "20 deg", "[demo] r56 (Darren 2026-11-30): the bores lean this far going in, so a round settles in muzzle up (in the butt: toward the butt plate)"),
    ("round_side", "", "-face_side", "[demo] r58 (Darren 2026-12-04): the comb side away from the cheek; follows handedness"),
    ("round_x0", "mm", "min(-202 mm, bolt_clear_x - comb_rise - 7.5 mm)", "[demo] r58: mouth centre of the front bore on the comb side, X -202. Range sweep 2026-12-12: stays 7.5 mm behind the comb front, so a high comb's longer ramp moves the row back instead of opening the front bore through the ramp"),
    ("round_pitch", "mm", "10 mm", "[demo] r58: bore pitch along the stock (row of six, front to back)"),
    ("round_y0", "mm", "comb_top - 10 mm", "[demo] r63 (Darren 2026-12-08): row centre 10 mm below the comb top (was 15), raised 5 mm with the bungee clamp"),
    ("round_count", "", "6", "[demo] spare rounds in the row"),
    ("round_mouth_w", "mm", "round_bore_d / cos(round_tilt)", "[demo] derived: length of the slanted mouth along the stock"),
    ("flute_x1", "mm", "marking_start - 10 mm", "[demo] derived: front end of the main body's flutes and the marking band, short of the IBU marking surface (r58: back to the pre-r56 extent)"),
    ("chk_flute_mark", "mm", "marking_start - flute_x1 - 5 mm", "[demo] MC 3.1.6.4 l: the flutes stop before the marking surface"),
    # ---- grip scallop (Darren 2026-12-09, option A raised): a concave finger scallop on both flanks of the main body,
    # behind the IBU marking surface, so the hand gets a grip on the stock ahead of the trigger guard
    ("grip_scallop", "", "0", "[demo] build123d: 1 = concave scallop on each grip-area flank, 0 = none (Darren 2026-12-10: removed both sides)"),
    ("grip_sc_x0", "mm", "blk_front_x", "[demo] grip scallop: rear end in line with the standing block's front end (Darren 2026-12-10; was 35, 95)"),
    ("grip_sc_x1", "mm", "marking_start - 2 mm", "[demo] derived: grip scallop front end, short of the IBU marking surface"),
    ("grip_sc_top", "mm", "-35 mm", "[demo] grip scallop: top edge (Darren 2026-12-09: raised from -40)"),
    ("grip_sc_bot", "mm", "-55 mm", "[demo] grip scallop: bottom edge, above the underside round"),
    ("grip_sc_d", "mm", "4 mm", "[demo] grip scallop: depth into each flank at its middle"),
    ("grip_sc_r", "mm", "((grip_sc_top - grip_sc_bot) ^ 2 / 4 + grip_sc_d ^ 2) / (2 * grip_sc_d)", "[demo] derived: scallop arc radius from its height and depth"),
    ("grip_sc_end_r", "mm", "3 mm", "[demo] grip scallop: round where its ends meet the flank"),
    ("chk_grip_sc_ibu", "mm", "marking_start - grip_sc_x1 - 1 mm", "[demo] MC 3.1.6.4 l: the scallop stops before the marking surface"),
    ("chk_grip_sc_wall", "mm", "body_width / 2 - grip_sc_d - (mag_well_width / 2 + fit_slide) - 10 mm", "[demo] side wall beside the magazine well stays >= 10 mm under the scallop"),
    ("chk_grip_sc_flute", "mm", "mag_holder_top - mag_slot_h - grip_sc_top - 3 mm", "[demo] the scallop stays 3 mm below the side flute"),
    ("grip_z0", "mm", "-face_side * (grip_offset + grip_width / 2)", "[demo] derived: away-side skin of the grip"),
    ("grip_round", "mm", "(2 * (grip_depth + grip_width) - grip_circumference) / (8 - 2 * PI)",
     "[demo] derived: corner round that makes the grip girth equal grip_circumference (PI * M)"),
    ("grip_back_r", "mm", "grip_length * grip_length / (8 * grip_swell) + grip_swell / 2", "[demo] derived: arc of the grip's back that bulges grip_swell"),
    ("chk_grip_round", "mm", "grip_width / 2 - grip_round - 1 mm", "[demo] the girth round fits the grip width"),
    ("grip_base_depth", "mm", "grip_length - grip_top_y",
     "[demo] report only (F-09): grip base depth below the bore; MC 3.1.6.4 a does not count the pistol grip"),
    # ---- trigger guard and standing block (Darren 2026-11-24: the block is an extension of the guard base)
    ("guard_open_h", "mm", "24 mm", "[demo] trigger guard opening height: compact, close under the action"),
    ("guard_bar", "mm", "9 mm", "[demo] trigger-guard rail thickness; the rail is the top of the standing block"),
    ("guard_rake", "mm", "14 mm", "[demo] guard front leg thickness over the bar (2026-12-11: 4 -> 14, the leg spans the rear bedding bolt, X 27..50)"),
    ("guard_front_x", "mm", "anc_trig_open_front_x + guard_bar + guard_rake", "[demo] front of the guard's front leg (template phase 2: from the action's opening-front anchor, X 27 + 9 + 14 = 50). Darren 2026-12-11 (cards: factory opening, leg into the finger dip): 27 -> 50 so the opening's front is the factory X 27 (scan -31..27, room for a winter glove) and the leg hides the rear bedding bolt's 16.5 washer hole; its front runs into the finger dip"),
    ("guard_width", "mm", "32 mm", "[demo] trigger-guard width: about midway between the old 18 mm guard and the block, so the two read as one form"),
    ("guard_rear_r", "mm", "10 mm", "[demo] large radius where the guard rail flows into the grip front"),
    ("guard_corner_r", "mm", "8 mm", "[demo] radius of the other corners of the trigger opening"),
    ("blk_tuck", "mm", "12 mm", "[demo] the block starts this far behind the front of the trigger opening, clear of the hand on the grip"),
    ("blk_scoop_r", "mm", "400 mm", "[demo] the block's rear face is near flat; the rail's quarter-round carries the curve"),
    ("standing_block_type", "", str(STANDING_BLOCK_TYPE), "[demo] standing block variant on the fixed mount: 1 = slab, 2 = palm saddle (Darren 2026-11-30); set STANDING_BLOCK_TYPE before the build"),
    ("block_drop", "mm", _BT["block_drop"], "[demo] variant: block depth below the guard rail at its front and rear ends"),
    ("block_height", "mm", "guard_bottom + block_drop", "[manual] derived: bore to the bottom of the standing block; IBU MC 3.1.6.4 a"),
    ("block_top_r", "mm", "8 mm", "[demo] round of the block's top front corner (must exceed block_round)"),
    ("plug_h", "mm", "5 mm", "[demo] lower unit: height of the plate that plugs into the stock underside"),
    ("plug_w", "mm", "30 mm", "[demo] lower unit: width of that plate (inside the flat of the underside)"),
    ("plug_x0", "mm", "rear_split + rear_tongue_length + 2 mm", "[demo] derived: the plate starts ahead of the rear joint socket"),
    ("sweep_len", "mm", "9 mm", "[demo] DECIDED: the guard's front leg sweeps down into the block top over this length (rigid, concave). 2026-12-11: 16 -> 9, the leg's front now runs into the finger dip, which carves the sweep away; the heel (59) only sets where the block's split ends"),
    ("blk_heel_x", "mm", "guard_front_x + sweep_len", "[demo] derived: end of the guard-to-block sweep"),
    ("rail_taper_len", "mm", "18 mm", "[demo] the guard rail narrows over this length before it meets the grip"),
    ("rail_taper_w", "mm", "4 mm", "[demo] half-width the rail narrows to inside the grip"),
    ("chk_plug_floor", "mm", "-act_trig_depth - (finger_hole_y1 + plug_h) - 1.5 mm", "[demo] stock left between the trigger pocket floor and the lower unit's plate"),
    ("guard_blend_r", "mm", "14 mm", "[demo] radius that blends the guard rail into the block's rear face"),
    ("guard_round", "mm", "4 mm", "[demo] edge round on the guard and on the standing block (one radius, so their surfaces line up)"),
    ("rel_front_x", "mm", "guard_front_x - guard_rake - guard_bar", "[demo] derived: front of the trigger opening"),
    ("finger_hole_x1", "mm", "rel_front_x", "[manual] trigger opening front"),
    ("blk_front_x", "mm", "anc_mag_drop_x - 2 mm", "[demo] derived: front face of the standing block, 2 mm behind the magazine (template anchor; the magazine must drop free) (the row was missing from params.py; documents kept it from r55)"),
    ("blk_rear_x", "mm", "anc_trig_slot_front_x - blk_tuck", "[demo] derived: rear face of the standing block, under the front of the trigger slot (2026-12-11: from the locked slot, not the opening's front, so the block stays put when the opening grows)"),
    ("blk_rake", "mm", "0 mm", "[demo] the block's rear face is vertical, so the rail's quarter-round meets it tangentially"),
    ("blk_dip_x", "mm", "anc_mag_release_x", "[demo] Darren 2026-12-10 (print test, gloved finger): centre of the finger dip in the block's top front, under the magazine release lever (template anchor)"),
    ("blk_dip_d", "mm", "10 mm", "[demo] Darren 2026-12-10: depth of the finger dip below the block top, so a gloved finger fits between the release lever and the block (same on every block variant)"),
    ("blk_dip_r", "mm", "20 mm", "[demo] radius of the dip (a round scoop across the full block width, open to the front)"),
    ("chk_blk_dip", "mm", "blk_dip_x - sqrt(blk_dip_r * blk_dip_r - (blk_dip_r - blk_dip_d) * (blk_dip_r - blk_dip_d)) - (act_screw_rear_x + act_cbore_d / 2) - 2 mm", "[demo] the dip starts ahead of the rear bolt's access hole"),
    ("blk_front_rake", "mm", "2 mm", "[demo] block and front-leg face lean (near vertical)"),
    ("block_width", "mm", "guard_width", "[demo] derived: the block is exactly as wide as the guard, so their sides are one flush surface with no ledge"),
    ("block_round", "mm", "guard_round", "[demo] derived: the cover's edge round equals the rigid frame's, so cover and frame are flush everywhere"),
    ("block_corner_r", "mm", "14 mm", "[demo] round of the block's bottom corners"),
    ("blk_mount_t", "mm", "10 mm", "[demo] FIXED mount point (Darren 2026-11-30): the block's top this far below the guard rail is the same for every variant"),
    ("blk_mount_y", "mm", "guard_bottom + blk_mount_t", "[demo] derived: bore to the mount plane, where a variant may start to change shape"),
    ("blk_bottom_w", "mm", _BT["blk_bottom_w"], "[demo] variant: block width at its lowest point; flares from block_width at the mount plane"),
    ("blk_saddle_sag", "mm", _BT["blk_saddle_sag"], "[demo] variant: the bottom rises this much mid-length, a concave saddle for the support hand; 0 = flat"),
    ("blk_saddle_r", "mm", "((blk_front_x - blk_front_rake - blk_rear_x - blk_rake) * (blk_front_x - blk_front_rake - blk_rear_x - blk_rake) / 4 + blk_saddle_sag * blk_saddle_sag) / (2 * blk_saddle_sag + 0.001 mm)",
     "[demo] derived: radius of the saddle arc (unused when flat)"),
    ("blk_flare_r", "mm", "20 mm", "[demo] round where the flare leaves the mount's flat sides"),
    ("chk_blk_mount", "mm", "block_height - blk_saddle_sag - blk_mount_y - block_corner_r", "[demo] every variant reaches below the mount plane by at least its corner round"),
    ("chk_blk_flare", "mm", "(block_height - blk_mount_y) / 2 - (blk_bottom_w - block_width)", "[demo] the flare leans at most about 1 in 4 per side, so it prints without support and stays smooth"),
    ("block_length", "mm", "blk_front_x - blk_rear_x",
     "[manual] restyle: derived, the block spans from the finger clearance to the guard front"),
    ("block_position", "mm", "(blk_front_x + blk_rear_x) / 2",
     "[manual] restyle: derived, the block sits under the trigger guard (m_AJ is kept for reference only)"),
    ("chk_block_mag", "mm", "mag_well_x0 + act_rel_zone - blk_front_x - 2 mm",
     "[demo] the block and guard stay behind the magazine well, so the magazine drops free"),
    ("chk_sweep_bolt", "mm", "act_screw_rear_x - act_cbore_d / 2 - rel_front_x", "[demo] 2026-12-11: the rear bolt's washer hole sits wholly under the guard's front leg, behind its inner face (the grip guard goes on after the bolt)"),
    # ---- hand stop
    ("hs_rake", "mm", "14 mm", "[demo] hand-stop front face leans by this much"),
    ("forend_fore_depth", "mm", "50 mm", "[demo] bore to the forend underside ahead of the drop belly (the hand's forend)"),
    ("handstop_height", "mm", "25 mm", "[manual] Darren 2026-12-08: hand stop drops 25 mm below the forend, like existing hand stops (was 32 with the sling slot); the slot stack fits with an M5 x 16 sling bolt"),
    ("hs_toe_r", "mm", "6 mm", "[demo] round on the hand stop's bottom front corner (was the clamp plate's)"),
    ("sling_type", "", str(SLING_TYPE), f"[demo] sling preset: 1 = Larsen, 2 = Anschütz (Darren 2026-12-07); visible: {_ST['label']}; set SLING_TYPE before the build"),
    ("sling_tab_w", "mm", _ST["sling_tab_w"], f"[demo] {_ST['label']} sling: end tab width"),
    ("sling_tab_t", "mm", _ST["sling_tab_t"], f"[demo] {_ST['label']} sling: tab thickness away from the brass"),
    ("sling_hole_d", "mm", _ST["sling_hole_d"], f"[demo] {_ST['label']} sling: eyelet hole (M5 bolt)"),
    ("sling_hole_inset", "mm", _ST["sling_hole_inset"], f"[demo] {_ST['label']} sling: tab tip to eyelet centre"),
    ("sling_grom_d", "mm", _ST["sling_grom_d"], f"[demo] {_ST['label']} sling: brass grommet outside diameter"),
    ("sling_grom_h", "mm", _ST["sling_grom_h"], f"[demo] {_ST['label']} sling: total thickness across the brass grommet"),
    ("sling_grom_p", "mm", "(sling_grom_h - sling_tab_t) / 2", "[demo] derived: how far the grommet stands proud of each face of the tab"),
    ("sling_slot_w", "mm", "sling_tab_w + 2 * fit_slide", "[demo] derived: slot width, slide fit on the tab"),
    ("sling_slot_h", "mm", "sling_tab_t + 2 * fit_slide", "[demo] derived: slot height, slide fit on the tab"),
    ("sling_slot_r", "mm", "sling_slot_w / 2", "[demo] derived: the slot's semicircular front end, matching the tab's round tip"),
    ("sling_chan_w", "mm", "sling_grom_d + 2 * fit_slide", "[demo] derived: centre channel width, the grommet slides along it to the bolt line"),
    ("sling_chan_h", "mm", "sling_grom_h + 2 * fit_slide", "[demo] derived: centre channel height, across the grommet"),
    ("sling_tip_x", "mm", "handstop_position + handstop_length - tip_round - 2 mm", "[demo] derived: where the tab's tip sits (front of the slot)"),
    ("sling_hole_x", "mm", "sling_tip_x - sling_hole_inset", "[demo] derived: sling bolt line"),
    ("hs_width", "mm", "45 mm", "[demo] r59 (Darren 2026-12-07, calipers on his rail hand stop: 44.9 wide, full semicircle): hand-stop width"),
    ("chk_hs_width", "mm", "body_width - hs_width", "[demo] the hand stop is no wider than the forend"),
    ("chk_sling_ibu", "mm", "ibu_sling_max - sling_tab_w", "[demo] IBU: sling no wider than 40 mm"),
    ("chk_sling_wall", "mm", "(hs_width - sling_slot_w) / 2 - 2 mm", "[demo] at least 2 mm of side wall beside the sling slot (45 wide stop, 40.5 slot: 2.25)"),
    ("chk_sling_chan", "mm", "sling_hole_inset - sling_chan_w / 2 - 2 mm", "[demo] the grommet channel's round end stays behind the slot's front"),
    ("hs_edge_drop", "mm", "2 mm", "[demo] template phase 2 (2026-12-12, decided: one symmetric line): the hand stop's top edges stop this far above the forend underside, outboard of where the belly facet reaches that height (no feather lip up the facet, same on both sides; hidden joint face)"),
    ("chk_hs_edge", "mm", "hs_width / 2 - (body_width / 2 - belly_w + hs_edge_drop * belly_w / belly_h) - 2 mm", "[demo] the trimmed edge band is at least 2 mm wide, so the cut is a clean step, not a blade"),
    ("hs_round", "mm", "4 mm", "[demo] edge round on the hand stop"),
    ("hs_rear_r", "mm", "hs_width / 2 - 1 mm", "[demo] r59 (Darren 2026-12-07): the rear face is almost a full semicircle seen from below, like his rail hand stop; the web between thumb and forefinger slides into it in prone"),
    ("chk_hs_rear", "mm", "hs_width / 2 - hs_rear_r - 0.5 mm", "[demo] the two rear rounds leave a small flat between them, so the fillets can be built"),
    ("tip_sweep_x", "mm", "handstop_position + handstop_length + hs_rake + 14 mm", "[demo] derived: where the forend underside turns up to the nose"),
    ("hs_sweep_r", "mm", "((tip_sweep_x - handstop_position - handstop_length) ^ 2 + handstop_height ^ 2) / (2 * handstop_height)", "[demo] derived (Darren 2026-12-08): radius of the hand stop's concave front sweep, from the toe up to the forend underside at tip_sweep_x, tangent there"),
    # ---- spare-mag slots
    ("mag_body_len", "mm", "30.26 mm", "[demo] spare mag body length, end to end (Darren caliper 2026-12-15; the old 36 mm was the base plate)"),
    ("mag_body_t", "mm", "9.18 mm", "[demo] spare mag body thickness (Darren caliper 2026-12-15)"),
    ("mag_slot_len", "mm", "mag_body_len + 2 * fit_slide", "[demo] spare-mag holder slot length along the forestock: mag body + slide fit (Darren card 2026-12-15, was 36)"),
    ("mag_slot_h", "mm", "mag_body_t + 2 * fit_slide", "[demo] spare-mag holder slot thickness: mag body + slide fit (Darren card 2026-12-15, was 9.5)"),
    ("mag_slot_r", "mm", "1 mm", "[demo] decided (Darren 2026-12-15, mag-holder test print): corner radius of the spare-mag slots, matched to the near-square mag body (was 4 mm, #18, which read as half-round ends)"),
    ("chk_slots_handstop", "mm", "forend_tip - tip_rake - 8 mm - (mag_holder_start + mag_holder_count * mag_slot_len + (mag_holder_count - 1) * mag_holder_wall)", "[demo] the row of slots ends before the forend nose"),
    ("mag_slot_depth", "mm", "42 mm", "[demo] spare-mag holder slot depth from its mouth (Darren, measured 2026-11-24); r59: the mouth is on the raised pad, so it reaches mag_pad_h less deep into the forestock"),
    ("mag_pad_h", "mm", "5 mm", "[demo] r59 (Darren 2026-12-07): raised pad round the whole row of spare-mag slots, this proud of the forestock side"),
    ("mag_pad_margin", "mm", "6 mm", "[demo] r59: pad border above and below the row of slots"),
    ("mag_pad_end", "mm", "5 mm", "[demo] r59: pad border at the two ends of the row (shorter: the rear end must stay clear of the front joint)"),
    ("mag_pad_r", "mm", "8 mm", "[demo] r59: pad corner radius seen from the side"),
    ("mag_pad_round", "mm", "2 mm", "[demo] r59: round on the pad's outer edge"),
    ("mag_pad_fillet", "mm", "1.5 mm", "[demo] r59: concave blend where the pad meets the forestock side"),
    ("chk_mag_pad_joint", "mm", "mag_holder_start - mag_pad_end - mag_pad_fillet - front_split - 0.5 mm", "[demo] the pad and its blend stay ahead of the front joint face"),
    ("mag_mouth_z", "mm", "body_width / 2 + mag_pad_h", "[demo] derived: slot mouths lie on the pad face, this far from the centre plane"),
    ("mag_slot_tilt", "deg", "7 deg", "[demo] decided (Darren 2026-11-28, #18): the slot axis leans this far toward the butt going in, so the mag's base plate (7-8 degrees off square) sits flush"),
    ("mtab_w", "mm", "8 mm", "[demo] mag retention tab (#19): width along the slot"),
    ("mtab_d0", "mm", "10 mm", "[demo] mag retention tab: its free end, this deep from the mouth (along the slot axis)"),
    ("mtab_len", "mm", "14 mm", "[demo] mag retention tab: free length (its root is deeper in the slot)"),
    ("mtab_t", "mm", "1.6 mm", "[demo] mag retention tab: thickness"),
    ("mtab_slit", "mm", "0.8 mm", "[demo] mag retention tab: slit that frees it on three sides"),
    ("mtab_gap", "mm", "1 mm", "[demo] mag retention tab: room under it to flex"),
    ("mnub_d", "mm", "1.8 mm", "[demo] decided (#10, #19): hemispherical nub for the mag's 2 x 1 mm indent"),
    ("mnub_proud", "mm", "0.6 mm", "[demo] decided (Darren card 2026-12-15, was 0.8 #19): each nub stands this proud; one on the inner flex tab, one fixed on the outer wall (the mag has a 2 x 1 mm indent on both faces), so the tab flexes 2 x 0.6 - 2 x fit_slide = 0.7 mm into its 1 mm gap"),
    ("mnub_depth", "mm", "14 mm", "[demo] decided (#10): indent centre about 14 mm in from the base-plate face (check at the test print)"),
    ("chk_mtab_root", "mm", "mag_slot_depth - (mtab_d0 + mtab_len) - 8 mm", "[demo] the tab's root sits well inside the slot"),
    ("chk_mnub_flex", "mm", "mtab_gap - (2 * mnub_proud - 2 * fit_slide) - 0.2 mm", "[demo] the inner tab can flex far enough for the mag to pass both nubs"),
    ("chk_mnub_on_tab", "mm", "mtab_d0 + mtab_len - mnub_depth - mnub_d", "[demo] the nub sits on the tab, toward its free end"),
    ("mag_lead_r", "mm", "2.5 mm", "[demo] rounded lead-in round the mouth of each spare-mag slot (Darren 2026-11-24); the web between slots keeps a 3 mm flat"),
    ("chk_mag_pad_lead", "mm", "mag_pad_end - mag_pad_round - mag_lead_r", "[demo] room on the pad's end border for its edge round and the slot lead-in"),
    ("harness_rail_y", "mm", "-10 mm", "[manual] harness rail inserts moved above the mag slots, which now reach to within 8 mm of the face side"),
    ("chk_slot_wall", "mm", "body_width + mag_pad_h - mag_slot_depth * cos(mag_slot_tilt) - mag_slot_len / 2 * sin(mag_slot_tilt) - min_wall", "[demo] wall left on the face side behind the deepest corner of the tilted mag slots"),
    ("chk_rail_slots", "mm", "(harness_rail_y - insert_hole_d / 2) - mag_holder_top - 3 mm", "[demo] harness inserts clear above the mag slots"),
    ("chk_slot_channel", "mm", "-barrel_r - mag_holder_top - min_wall",
     "[demo] web between the barrel channel and the mag slots >= min_wall"),
    # ---- skeleton butt: full-width comb beam and plate post, slim frame between, truss windows
    ("plate_thickness", "mm", "14 mm", "[demo] butt-plate post, measured from the deepest point of the concave face"),
    ("comb_beam_h", "mm", "comb_top + 19 mm", "[demo] derived: the butt windows start 19 mm below the bore, clear of the rear joint's bolt heads"),
    ("frame_web", "mm", "12 mm", "[demo] lower strut and window margins"),
    ("frame_rib", "mm", "12 mm", "[demo] width of the rib between the two butt windows (measured along X)"),
    ("frame_width", "mm", "24 mm", "[demo] thickness of the slim frame between the comb beam and the plate post"),
    ("rib_lean", "", "0.5", "[demo] ribs lean back by this much per mm of height (near square to the lower strut)"),
    ("win_round", "mm", "12 mm", "[demo] corner round of the butt windows; sharp-angled corners get half of it"),
    ("slim_cove", "mm", "7 mm", "[demo] cove where the slim frame meets the comb beam and the plate post"),
    ("rs_low_slope", "", "(wrist_heel_y - (hook_tip_y - tip_round)) / (wrist_heel_x - (-lop_heel + hook_thickness))",
     "[demo] derived: slope of the butt underside"),
    ("rs_web_v", "mm", "frame_web * sqrt(1 + rs_low_slope * rs_low_slope)", "[demo] derived: strut width measured vertically"),
    ("rs_strut_c", "mm", "wrist_heel_y + rs_web_v - rs_low_slope * wrist_heel_x", "[demo] derived: strut upper edge at x = 0"),
    ("rs_win_top", "mm", "comb_top - comb_beam_h", "[demo] derived: top of the windows"),
    ("rs_win_rear_x", "mm", "-lop_heel + butt_sagitta + plate_thickness", "[demo] derived: front face of the plate post"),
    ("rs_win_front_x", "mm", "-lop_heel + comb_length - frame_web", "[demo] derived: front of the front window"),
    ("chk_butt_windows", "mm", "max((rs_win_front_x - rs_win_rear_x) - frame_rib - 2 * 30 mm, (butt_type - 1.5) * 1000 mm)", "[demo] (only for the skeleton butt, butt_type 1; range sweep 2026-12-12) room for the two windows in the butt"),
    ("rs_rib1_x", "mm", "rs_win_rear_x + 0.26 * (rs_win_front_x - rs_win_rear_x)", "[demo] derived: rear rib centre at the window top"),
    ("rs_rib2_x", "mm", "rs_win_rear_x + 0.5 * (rs_win_front_x - rs_win_rear_x)", "[demo] derived: centre of the single rib at the window top"),
    ("rs_win_low_y", "mm", "butt_bot_y + frame_web", "[demo] derived: lowest window edge, above the toe"),
    # prone strap tie-off (Darren 2026-11-26): the strap runs from the hand stop under the grip and the standing block to
    # the back of the stock; its bungee end is tied through this hole in the toe of the butt
    ("strap_hole_x", "mm", "-lop_heel + 22 mm", "[demo] prone-strap bungee hole, behind the trigger (in the toe, below the rear window)"),
    ("strap_hole_y", "mm", "butt_bot_y - 8 mm", "[demo] prone-strap bungee hole height"),
    ("strap_hole_d", "mm", "6 mm", "[demo] prone-strap bungee hole: takes a 3 to 4 mm shock cord"),
    ("strap_hole_round", "mm", "1.5 mm", "[demo] round on both hole edges so the cord does not chafe"),
    ("tie_d", "mm", "3.5 mm", "[demo] sling-cable tie-off (Darren 2026-12-10, replaces the side-to-side strap hole in zero-support builds): hole for a < 3 mm cable, teardrop section pointing at the butt so it prints upright without support"),
    ("tie_tilt", "deg", "45 deg", "[demo] tie-off: the hole runs up from the underside of the toe and leans this far toward the exit side"),
    ("tie_side", "", "face_side", "[demo] tie-off exits on this side (+1 = right; Darren 2026-12-10: right side for him, away from the shooter)"),
    ("chk_strap_hole_low", "mm", "(strap_hole_y - strap_hole_d / 2) - (hook_tip_y - tip_round) - 5 mm", "[demo] material under the bungee hole"),
    ("chk_strap_hole_win", "mm", "rs_win_low_y - (strap_hole_y + strap_hole_d / 2) - 5 mm", "[demo] material between the bungee hole and the rear window"),
    # harness bungee clamp (Darren 2026-11-26): the harness bungee cords come in on the harness side (face side, opposite
    # the mags) through two holes behind the rear joint. On the mag side each cord turns down into a groove in a
    # recessed pocket and a printed clamp plate, held by one M5 low-head screw into a heat-set insert, squeezes them.
    # carried on the back the stock hangs muzzle up, so "side by side" like backpack straps means one above the other here
    ("rs_post_top_x", "mm", "-lop_heel + plate_thickness + sqrt(buttplate_curve_radius * buttplate_curve_radius - (rs_win_top + buttplate_drop) * (rs_win_top + buttplate_drop)) - sqrt(buttplate_curve_radius * buttplate_curve_radius - buttplate_length * buttplate_length / 4)",
     "[demo] derived: the rear window follows the butt plate's curve, plate_thickness ahead of it (top end)"),
    ("rs_post_low_x", "mm", "-lop_heel + plate_thickness + sqrt(buttplate_curve_radius * buttplate_curve_radius - (rs_win_low_y + buttplate_drop) * (rs_win_low_y + buttplate_drop)) - sqrt(buttplate_curve_radius * buttplate_curve_radius - buttplate_length * buttplate_length / 4)",
     "[demo] derived: same, bottom end"),
    ("rs_win_low_x", "mm", "wrist_heel_x + (rs_win_low_y - wrist_heel_y - rs_web_v) / rs_low_slope",
     "[demo] derived: where the window bottom meets the strut"),
    # ---- swept fork butt (Darren 2026-12-04, r58, butt_type 2, concept B). The core underside runs from the wrist heel
    # nearly level to (fork_core_x, fork_core_y), then the lower arm sweeps down on one arc, tangent to the core line,
    # into the hook root (the outline point behind the plate toe). Below the core and ahead of the arm is open belly.
    # One teardrop window: tip forward at fork_tip_x, top edge under the comb, rear edge the plate post (plate_thickness
    # ahead of the plate face), lower edge concentric with the arm, fork_arm_t inside it.
    ("butt_type", "", str(BUTT_TYPE), "[demo] visible butt: 1 = skeleton, 2 = swept fork (Darren 2026-12-04); the other is built too, hidden; set BUTT_TYPE before the build"),
    ("fork_core_x", "mm", "-240 mm", "[demo] swept fork: rear end of the level core underside, where the lower arm starts to sweep down"),
    ("fork_core_y", "mm", "-70 mm", "[demo] swept fork: core underside height there (wrist heel -52, so it falls 18 mm over 110)"),
    ("fork_hook_x", "mm", "-lop_heel + hook_thickness", "[demo] derived: the arm ends at the hook root (the skeleton's underside ends here too)"),
    ("fork_hook_y", "mm", "hook_tip_y - tip_round", "[demo] derived: hook root height"),
    ("fork_ul", "mm", "sqrt((fork_core_x - wrist_heel_x) ^ 2 + (fork_core_y - wrist_heel_y) ^ 2)", "[demo] derived: length of the core underside"),
    ("fork_nx", "", "-(fork_core_y - wrist_heel_y) / fork_ul", "[demo] derived: unit normal of the core underside, pointing out of the stock (x)"),
    ("fork_ny", "", "(fork_core_x - wrist_heel_x) / fork_ul", "[demo] derived: same (y)"),
    ("fork_arm_r", "mm", "((fork_hook_x - fork_core_x) ^ 2 + (fork_hook_y - fork_core_y) ^ 2) / (2 * ((fork_hook_x - fork_core_x) * fork_nx + (fork_hook_y - fork_core_y) * fork_ny))",
     "[demo] derived: radius of the arm's underside, the one arc tangent to the core line that reaches the hook root"),
    ("fork_cx", "mm", "fork_core_x + fork_arm_r * fork_nx", "[demo] derived: centre of the arm arc (outside the stock)"),
    ("fork_cy", "mm", "fork_core_y + fork_arm_r * fork_ny", "[demo] derived"),
    ("chk_fork_arm_sweep", "mm", "fork_arm_r - 123 mm", "[demo] USER-FITTED RANGE (range sweep 2026-12-12): the lower arm's sweep (b1 r 134.5) may tighten to r 123 (length of pull about 348); tighter, its underside needs support in the upright print. Moving the arm's start forward instead runs it into the rear screw R3's capped recess (tried, slivers)"),
    ("fork_arm_t", "mm", "20 mm", "[demo] swept fork: lower arm thickness, square to its edge (the window's lower edge is concentric)"),
    ("fork_win_r", "mm", "fork_arm_r + fork_arm_t", "[demo] derived: radius of the window's lower edge"),
    ("fork_tip_x", "mm", "-286 mm", "[demo] swept fork: the window's forward tip (the fork node)"),
    ("fork_tip_y", "mm", "fork_cy + sqrt(fork_win_r ^ 2 - (fork_tip_x - fork_cx) ^ 2)", "[demo] derived: the tip sits on the window's lower edge"),
    ("fork_tip_r", "mm", "15 mm", "[demo] swept fork: round of the window's tip (the teardrop point)"),
    ("fork_comb_h", "mm", "22 mm", "[demo] swept fork: comb depth above the window's rear top corner"),
    ("fork_win_top", "mm", "min(comb_top, -2 mm) - fork_comb_h", "[demo] derived: the window's rear top corner height. Range sweep (2026-12-12): the butt below the comb (fork window, teardrops, bungee clamp) is laid out from min(comb_top, -2 mm), -2 being the reference athlete's comb top (b1, cheek-to-eye 47): a shorter cheek-to-eye raises only the comb (a taller cheek riser over the same butt), a lower comb still takes everything down with it. Written inline, not as its own row, so b1's serial stays the same"),
    ("fork_post_top_x", "mm", "-lop_heel + plate_thickness + sqrt(buttplate_curve_radius ^ 2 - (fork_win_top + buttplate_drop) ^ 2) - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4)",
     "[demo] derived: the window's rear edge starts plate_thickness ahead of the plate face"),
    ("fork_win_low_y", "mm", "-115 mm", "[demo] swept fork: lowest point of the window, where its rear edge meets the lower edge"),
    ("fork_win_low_x", "mm", "fork_cx - sqrt(fork_win_r ^ 2 - (fork_win_low_y - fork_cy) ^ 2)", "[demo] derived: on the lower edge"),
    ("fork_rtip_y", "mm", "-66 mm", "[demo] zero-support D6 (Darren 2026-12-10, option C): the fork window's rear corner points at the butt, here; its two rear edges run at 45 degrees so the upright print needs no support in the window"),
    ("fork_rtip_x", "mm", "-lop_heel + plate_thickness + sqrt(buttplate_curve_radius ^ 2 - (fork_rtip_y + buttplate_drop) ^ 2) - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4)", "[demo] derived D6: the rear corner sits plate_thickness ahead of the plate's curved face"),
    ("fork_win_u_x", "mm", "(fork_rtip_y - fork_rtip_x - fork_tip_y + ((fork_win_top - fork_tip_y) / (fork_post_top_x - fork_tip_x)) * fork_tip_x) / (((fork_win_top - fork_tip_y) / (fork_post_top_x - fork_tip_x)) - 1)", "[demo] derived D6: the upper 45 degree edge meets the window's top edge here"),
    ("fork_win_u_y", "mm", "fork_rtip_y + (fork_win_u_x - fork_rtip_x)", "[demo] derived D6"),
    ("fork_win_l_x", "mm", "fork_rtip_x + ((-((fork_rtip_x - fork_cx) - (fork_rtip_y - fork_cy)) - sqrt(((fork_rtip_x - fork_cx) - (fork_rtip_y - fork_cy)) ^ 2 - 2 * ((fork_rtip_x - fork_cx) ^ 2 + (fork_rtip_y - fork_cy) ^ 2 - fork_win_r ^ 2))) / 2)", "[demo] derived D6: the lower 45 degree edge meets the window's lower (arm) edge here"),
    ("fork_win_l_y", "mm", "fork_rtip_y - (fork_win_l_x - fork_rtip_x)", "[demo] derived D6"),
    ("fork_rtip_r", "mm", "6 mm", "[demo] D6: round of the window's rear corner (small, so its crown bridges about 8 mm)"),
    ("fork_drop_r", "mm", "12 mm", "[demo] teardrop windows (Darren 2026-12-10, supersede the echo window): radius of the large drop near the main stock"),
    ("fork_drop_cx", "mm", "fork_tip_x - fork_drop_r", "[demo] teardrop windows: large drop centre X (its front stays at fork_tip_x, clear of the bungee grooves)"),
    ("fork_drop_cy", "mm", "bungee_y_fork", "[demo] teardrop windows (Darren 2026-12-10): large drop centred between the bungee clamp nut holes; its point aims at the middle small drop, tilted only as far as keeps both flanks at 45 degrees"),
    ("fork_drops_r", "mm", "6 mm", "[demo] teardrop windows: radius of the three small drops"),
    ("fork_drops_pitch", "mm", "20 mm", "[demo] teardrop windows: small drops one above the other at this Y pitch"),
    ("fork_drops_tilt", "deg", "15 deg", "[demo] teardrop windows (Darren 2026-12-10): upper small drop points this much up, lower one down (flanks stay at 45 degrees; the point gets longer)"),
    ("fork_drops_y0", "mm", "-50 mm", "[demo] teardrop windows: middle small drop height (raised 10 mm so the large drop's 45 degree point can aim at it)"),
    ("chk_fork_drops_gap", "mm", "max((fork_drop_cx - fork_drop_r / sin(PI / 4 - abs(atan((fork_drops_y0 - fork_drop_cy) / (fork_drop_cx - (-lop_heel + fork_drops_wall + sqrt(buttplate_curve_radius ^ 2 - (fork_drops_y0 + buttplate_drop) ^ 2) - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4) + fork_drops_r / sin(PI / 4))))))) - ((-lop_heel + fork_drops_wall + sqrt(buttplate_curve_radius ^ 2 - (fork_drops_y0 + buttplate_drop) ^ 2) - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4) + fork_drops_r / sin(PI / 4)) + fork_drops_r) + 2 mm, (rear_window_type - 1.5) * 1000 mm)", "[demo] (only with the teardrop windows, rear_window_type 1; the panel replaces them; range sweep 2026-12-12) USER-FITTED RANGE (range sweep 2026-12-12): the large teardrop's point stays clear of the middle small drop. The small drops follow the butt plate, the large one is held by the bungee grooves, so a shorter length of pull closes the gap (b1 5.2 mm; -1.5 at LOP 350 still prints clean, the windows merged into a sliver at 338)"),
    ("fork_drops_wall", "mm", "plate_thickness", "[demo] teardrop windows: the small drops' points sit this far ahead of the butt plate face, on an arc concentric with the plate"),
    ("fork_drop_tip_r", "mm", "1.5 mm", "[demo] teardrop windows: round on each drop's point (small, so the point still bridges)"),
    ("chk_fork_drop_comb", "mm", "max(fork_win_top - (fork_drop_cy + fork_drop_r), (rear_window_type - 1.5) * 1000 mm)", "[demo] (only with the teardrop windows, rear_window_type 1; the panel replaces them; range sweep 2026-12-12) large drop stays below the comb wall"),
    ("chk_fork_drop_arm", "mm", "sqrt((fork_drop_cx - fork_cx) ^ 2 + (fork_drop_cy - fork_cy) ^ 2) - fork_win_r - fork_drop_r", "[demo] large drop stays above the arm wall"),
    ("rear_window_type", "", "2", "[demo] rear stock side treatment (Darren 2026-12-12): 1 = teardrop windows (fork_drop_*), 2 = recessed panel on both faces in their place (rp_*)"),
    ("rp_web", "mm", "butt_w / 2", "[demo] recessed panel (Darren 2026-12-12): web left in the panel, 50 % of the local stock thickness (butt_w)"),
    ("rp_depth", "mm", "(butt_w - rp_web) / 2", "[demo] derived: panel depth on each face (both faces, web centred)"),
    ("rp_margin", "mm", "10 mm", "[demo] recessed panel: inset from the rear stock's top and bottom edges (clear of the 4 mm edge rounds)"),
    ("rp_top", "mm", "min(comb_top, -2 mm) - rp_margin", "[demo] recessed panel: top edge cap, rp_margin under the comb line as b1 has it; a raised comb (higher cheek) does not lift the panel (range sweep keeps the butt below the comb fixed)"),
    ("rp_back", "mm", "7 mm", "[demo] recessed panel: back edge this far in front of the butt-plate post face, on an arc concentric with the plate (about 5 mm ahead of the plate flange)"),
    ("rp_front_wall", "mm", "5 mm", "[demo] recessed panel: front edge is an arc concentric with the plate, this far behind the bungee groove ends (slot and nuts keep full thickness)"),
    ("rp_tie_wall", "mm", "7 mm", "[demo] recessed panel: lower tip stops this far above the sling tie-off exit (tie-off stays in the full wall)"),
    ("rp_corner_r", "mm", "10 mm", "[demo] recessed panel: outline corner radius (at least rp_depth + rp_blend, so the floor corners stay round after the 45 degree walls)"),
    ("rp_wall_ang", "deg", "45 deg", "[demo] recessed panel: recess walls lean this far from the face normal (upright print, the down-facing wall stays at 45 degrees)"),
    ("rp_blend", "mm", "3 mm", "[demo] recessed panel: blend round on the rim and the floor edge"),
    ("chk_rp_web", "mm", "rp_web - 10 mm", "[demo] recessed panel: web at least 10 mm"),
    ("fork_post_low_x", "mm", "-lop_heel + plate_thickness + sqrt(buttplate_curve_radius ^ 2 - (fork_win_low_y + buttplate_drop) ^ 2) - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4)",
     "[demo] derived: plate_thickness ahead of the plate face at the window's lowest point"),
    ("chk_fork_arm", "mm", "fork_arm_t - 16 mm", "[demo] r58: swept fork lower arm at least 16 mm thick, square to its edge"),
    ("chk_fork_post", "mm", "max(fork_win_low_x - fork_post_low_x, (rear_window_type - 1.5) * 1000 mm)", "[demo] (only with the teardrop windows, rear_window_type 1; the panel replaces them; range sweep 2026-12-12) r58: plate post at least plate_thickness at the window's foot (its top corner is exact)"),
    ("chk_fork_core", "mm", "comb_top - (fork_cy + sqrt(fork_arm_r ^ 2 - (fork_tip_x - fork_cx) ^ 2)) - 35 mm", "[demo] r58: solid core at least 35 mm deep at the fork node"),
    ("chk_fork_tip", "mm", "fork_core_x - fork_tip_x - 20 mm", "[demo] r58: the window tip sits behind the level core, over the sweeping arm"),
    ("chk_fork_strap_wall", "mm", "sqrt((strap_hole_x - fork_cx) ^ 2 + (strap_hole_y - fork_cy) ^ 2) - fork_arm_r - strap_hole_d / 2 - 5 mm",
     "[demo] r58: at least 5 mm of wall between the prone-strap hole and the arm's underside"),
    ("chk_fork_strap_win", "mm", "fork_win_low_y - (strap_hole_y + strap_hole_d / 2) - 5 mm", "[demo] r58: at least 5 mm between the strap hole and the window"),
    # ---- bolted tongue joints (Darren 2026-11-23): two fasteners per joint along X, hex nuts in the main body
    ("nut_af", "mm", "10 mm", "[demo] M6 hex nut across flats, ISO 4032"),
    ("nut_m", "mm", "5.2 mm", "[demo] M6 hex nut thickness, ISO 4032"),
    ("nut_slot_af", "mm", "nut_af + 2 * fit_snug", "[demo] slot across flats: snug, so the nut cannot turn"),
    ("nut_slot_len", "mm", "nut_m + 2 * fit_slide", "[demo] slot length along the bolt: slide fit, so the nut drops down the slot (the flats stay snug so it cannot turn)"),
    ("bolt_tail", "mm", "8 mm", "[demo] bolt end past the nut slot"),
    ("rear_tongue_height", "mm", "16 mm", "[manual] dovetail tail height (60 degree flanks, #24)"),
    ("rear_tongue_width", "mm", "32 mm", "[manual] dovetail tail width at its base (bottom); the top is narrower by 2 x height / tan(dt_angle)"),
    ("rear_tongue_length", "mm", "45 mm", "[manual] dovetail tail length (>= 45 mm, #24)"),
    ("front_tongue_length", "mm", "45 mm", "[manual] dovetail tail length (>= 45 mm, #24)"),
    ("dt_angle", "deg", "60 deg", "[demo] decided (#24): dovetail flank angle to the base"),
    ("dt_taper", "deg", "1.432 deg", "[demo] decided (#24): 1:20 taper on the tail width (1:40 per flank), so the tail wedges tight as the bolt pulls it home"),
    ("dt_tip_gap", "mm", "1.5 mm", "[demo] socket runs this far past the tail tip, so the flanks wedge before the tip bottoms"),
    ("seal_off", "mm", "1 mm", "[demo] EPDM seal groove: inner edge this far outside the tail"),
    ("seal_w", "mm", "2.4 mm", "[demo] groove for the 2 mm EPDM cord"),
    ("seal_depth", "mm", "1.5 mm", "[demo] groove depth: the 2 mm cord is squeezed 0.5 mm"),
    ("bolt_head_d", "mm", "10 mm", "[demo] ISO 4762 M6 head diameter"),
    ("bolt_head_h", "mm", "6 mm", "[demo] ISO 4762 M6 head height"),
    ("washer_d", "mm", "12 mm", "[demo] ISO 7089 M6 washer outside diameter (an ISO 7093 18 mm washer does not pass the 25 mm butt)"),
    ("washer_t", "mm", "1.6 mm", "[demo] ISO 7089 M6 washer thickness"),
    ("disc_d", "mm", "12.5 mm", "[demo] DIN 2093 A 12.5 x 6.2 x 0.7 disc spring, outside diameter"),
    ("disc_h", "mm", "1 mm", "[demo] DIN 2093 A 12.5 disc spring free height (0.7 thick)"),
    ("stack_h", "mm", "bolt_head_h + disc_h + washer_t", "[demo] derived: head + disc spring + washer"),
    ("rj_cbore_d", "mm", "13.5 mm", "[demo] rear joint bolt head recess in the grip base: takes the head, disc spring, washer and a 5 mm key"),
    ("chk_dt_rear_top", "mm", "rear_tongue_width - 2 * rear_tongue_height / tan(dt_angle) - 10 mm", "[demo] rear tail top >= 10 mm wide"),
    ("chk_dt_front_top", "mm", "front_tongue_width - 2 * front_tongue_height / tan(dt_angle) - 10 mm", "[demo] front tail top >= 10 mm wide"),
    ("chk_rj_seal_side", "mm", "body_width / 2 - (rear_tongue_width / 2 + sqrt(3) * (seal_off + seal_w)) - 2 mm", "[demo] rear seal groove inside the joint face"),
    ("chk_rj_seal_low", "mm", "(rear_tongue_y - rear_tongue_height / 2 - seal_off - seal_w) - wrist_under_y - 2 mm", "[demo] rear seal groove above the wrist underside"),
    ("chk_fj_seal_belly", "mm", "(front_tongue_y - front_tongue_height / 2 - seal_off - seal_w) - (-forend_depth + belly_h * (front_tongue_width / 2 + sqrt(3) * (seal_off + seal_w) - (body_width / 2 - belly_w)) / belly_w) - 1.5 mm", "[demo] front seal groove inside the faceted belly"),
    ("rear_tongue_y", "mm", "-40 mm", "[manual] dovetail tail centre height; the hidden bolt runs on this line"),
    # rear joint, cross bolts (Darren 2026-11-26, option C, revised): at each of two stations a short bolt comes in from
    # each side through the main body's socket wall into its own hex nut, dropped into a slot in the tongue's top before
    # the tongue goes into the socket (the socket roof then traps it). 4 bolts (DIN 7984 low head), 4 nuts (ISO 4032).
    # Heads in counterbores on both sides; a 4 mm hex key reaches them with the stock assembled.
    ("chk_rear_plate", "mm", "455 mm - (rear_split + rear_tongue_length + lop_heel + hook_reach)", "[demo] rear stock (hook tip to tail tip) against the H2S plate diagonal (467 mm less margins). It is longer than 340, so it prints diagonally; invariants.py fits checks the real outline"),
    # ---- no-snag rule (Darren 2026-11-24): every fastener head is recessed; each margin below must stay >= 0
    ("act_head_h", "mm", "4.3 mm", "[demo] measured (#7): DIN 7984 M6 low head, 9.97 x 4.29"),
    ("act_bolt_len", "mm", "25 mm", "[demo] measured (#7): DIN 7984 M6 x 25 bedding bolts"),
    ("act_thread_engage", "mm", "8 mm", "[demo] PLACEHOLDER: bolt thread inside the action; sets the head seat height"),
    ("act_pillar_len", "mm", "16 mm", "[demo] bedding pillars (front and rear), whole-mm cut length: from the washer up through the cradle to the bed, so the action bears on it. 17 -> 16 (Darren 2026-12-10) for the 1.6 mm washer, so the bolt reaches 0.6 mm less into the action"),
    ("act_washer_d", "mm", "16 mm", "[demo] Darren 2026-12-10 (no epoxy): ISO 7089 M8 washer, 16 x 8.4 x 1.6 steel, under each bedding bolt head. It bears on the pillar and on a printed shoulder round it, so the stock is trapped between washer and action (as the factory stock's flanged collar). 18 mm (ISO 7093 M6) would notch the guard's front leg at the rear bolt"),
    ("act_washer_t", "mm", "1.6 mm", "[demo] ISO 7089 M8 washer thickness"),
    ("act_cbore", "mm", "forend_depth - act_bed_w / 2 - act_pillar_len", "[demo] derived: depth from the underside of the washer shoulder (the pillar's lower end); the head sits act_washer_t below it"),
    ("act_cbore_d", "mm", "act_washer_d + 0.5 mm", "[demo] derived: counterbore for the washer and head, from the underside up to the shoulder"),
    ("act_bolt_hole_d", "mm", "act_screw_d + 2 * fit_slide + hole_shrink", "[demo] derived: printed clearance hole for the 6 mm action bolt (the 6.84 mm reading was the hole in the wood stock)"),
    ("act_pillar_id", "mm", "8 mm", "[demo] bedding pillar bore: 10 x 1 mm aluminium tube (10 x 8, Amazon.ca stock, Darren 2026-12-13)"),
    ("act_pillar_bore_d", "mm", "act_pillar_d + 2 * fit_press", "[demo] derived: printed bore for the pillar, press fit, no epoxy (the washer shoulder holds the stock)"),
    ("chk_pillar_head", "mm", "act_pillar_d - act_head_d", "[demo] the bolt head (through the washer) bears on the pillar, not on plastic"),
    ("chk_washer_shoulder", "mm", "(act_washer_d - act_pillar_bore_d) / 2 - 2.5 mm", "[demo] at least 2.5 mm of printed shoulder under the washer, round the pillar"),
    ("chk_pillar_bolt", "mm", "act_pillar_id - act_screw_d - 0.5 mm", "[demo] the bolt passes through the pillar"),
    ("chk_bolt_clamp", "mm", "forend_depth - act_cbore - act_bed_r - 15 mm", "[demo] at least 15 mm of solid stock between the bolt head seat and the bed"),
    ("chk_head_action", "mm", "act_cbore - act_washer_t - act_head_h", "[demo] no-snag: action bolt heads below the underside"),
    ("cap_head_d", "mm", "8.5 mm", "[demo] M5 low-head cap screw: head diameter"),
    ("cap_head_h", "mm", "3.5 mm", "[demo] M5 low-head cap screw: head height"),
    ("sling_cbore", "mm", "4 mm", "[demo] recess in the hand stop's underside for the M5 sling bolt head"),
    ("sling_floor_t", "mm", "sling_cbore + 2.5 mm + sling_grom_p", "[demo] derived: hand stop underside to the slot floor (head recess, 2.5 mm under it, grommet)"),
    ("m5_nut_af", "mm", "8 mm", "[demo] M5 hex nut across flats, ISO 4032"),
    ("m5_nut_m", "mm", "4.7 mm", "[demo] M5 hex nut thickness, ISO 4032 (a 4 mm DIN 934 nut also fits)"),
    ("sling_bolt_len", "mm", "16 mm", "[demo] DIN 7984 M5 x 16 sling bolt (catalogue length; the nut position follows it; 2026-12-08: shorter for the 25 mm hand stop)"),
    ("hs_bot_y", "mm", "-forend_fore_depth - handstop_height", "[demo] derived: hand stop underside"),
    ("sling_slot_y", "mm", "hs_bot_y + sling_floor_t", "[demo] derived: sling slot floor"),
    ("sling_chan_y", "mm", "sling_slot_y + sling_slot_h / 2 - sling_chan_h / 2", "[demo] derived: grommet channel floor (channel centred on the tab)"),
    ("sling_nut_y", "mm", "hs_bot_y + sling_cbore + sling_bolt_len - m5_nut_m - 0.7 mm", "[demo] derived: underside of the captive nut; the bolt ends 0.7 mm past the nut (2026-12-08: 25 mm hand stop)"),
    ("chk_sling_nut", "mm", "sling_nut_y - (sling_chan_y + sling_chan_h) - 2 mm", "[demo] at least 2 mm between the grommet channel and the captive nut"),
    ("chk_sling_top", "mm", "-forend_fore_depth - (sling_nut_y + m5_nut_m + 4 mm)", "[demo] the nut slot and bolt hole stay inside the hand stop, below the forend"),
    ("chk_head_sling", "mm", "sling_cbore - cap_head_h", "[demo] no-snag: sling bolt head inside its recess"),
    ("chk_depth_hstop", "mm", "ibu_depth_max - (forend_fore_depth + handstop_height)", "[demo] MC 3.1.6.4 a: hand stop depth below the bore"),
    ("front_tongue_height", "mm", "16 mm", "[manual] dovetail tail height (60 degree flanks, #24)"),
    ("front_tongue_y", "mm", "-46 mm", "[manual] dovetail tail centre height; the hidden bolt runs on this line"),
    ("front_tongue_width", "mm", "30 mm", "[manual] dovetail tail width at its base (bottom)"),
    ("chk_fj_tongue_floor", "mm", "forend_depth + front_tongue_y - front_tongue_height / 2 - min_wall",
     "[demo] socket floor under the front tongue >= min_wall"),
    # ---- TPU inserts (Darren 2026-11-24): surfaces shaped purely by the athlete's body are separate TPU parts
    # sleeve edges held down (Darren 2026-11-25, options A + B): the top edge tucks into the stock, and the front
    # edges, where the sleeve meets the rigid front strip, tuck under a rigid lip
    ("cap_screw_d", "mm", "5.5 mm", "[demo] M5 clearance hole in the cap"),
    ("stock_top_y", "mm", "-(act_bed_r - act_wall_h)", "[demo] derived: top edge of the stock beside the action, from the measured bed depth"),
    ("act_trig_depth", "mm", "act_bed_r + act_trig_drop", "[demo] derived: bore to the trigger pocket floor (scan: 44.5 below the bore)"),
    ("cradle_w", "mm", "action_width + 2 * cradle_wall", "[demo] derived: width of the action cradle and of its pocket in the main body"),
    ("cradle_y", "mm", "-(bore_above_inlet_floor + cradle_floor)", "[demo] derived: underside of the action cradle"),
    ("act_bed_r", "mm", "act_bed_w / 2", "[demo] derived: bed radius, copied from the measured inlet of the existing stock"),
    ("barrel_r", "mm", "max(brl_collar_d, brl_d) / 2 + brl_float_min", "[demo] derived (template phase 3): half-round barrel channel radius, the action's largest barrel station plus its free-float gap (1827F: 24.2 collar + 2 x 1.9 = Ø28, as before)"),
    ("chk_cradle_side", "mm", "(body_width - cradle_w) / 2 - 3 mm", "[demo] main-body wall beside the cradle"),
    ("chk_pillar_guard", "mm", "act_screw_rear_x - act_pillar_d / 2 - rel_front_x", "[demo] 2026-12-11: rear bolt pillar ahead of the trigger opening (the bolt goes in before the grip guard, which then covers it)"),
    ("chk_key_pillar", "mm", "act_key_x - (act_screw_rear_x + act_pillar_d / 2) - 2 mm", "[demo] cross key ahead of the rear bolt pillar"),
    ("chk_pillar_front", "mm", "action_front - (act_screw_front_x + act_pillar_d / 2) - 2 mm", "[demo] front bolt pillar inside the cradle"),
    ("chk_mag_key", "mm", "mag_well_x0 - fit_slide - (act_key_x + act_key_w) - 2 mm", "[demo] magazine well ahead of the cross key"),
    ("trig_thru_x0", "mm", "grip_front_x - grip_lean * (grip_top_y - finger_hole_y1) + 5 mm",
     "[demo] Darren card A 2026-12-13: the trigger slot runs down into the guard opening from here forward (5 mm inside the opening's rear); behind it the slot is a blind recess act_trig_hang below the ledge, hidden in the grip top"),
    ("chk_trig_rear", "mm", "trig_thru_x0 - (grip_front_x - grip_lean * (grip_top_y - finger_hole_y1)) - 5 mm",
     "[demo] the slot's through part ends at least 5 mm inside the rear of the guard opening, ahead of the grip front"),
    ("chk_trig_recess", "mm", "(-act_trig_depth - act_trig_hang) - finger_hole_y1 - 1 mm",
     "[demo] the slot's blind recess behind the guard opening stays in the main body floor and the grip's plug top (its floor more than 1 mm above the guard opening's top)"),
    ("chk_trig_front", "mm", "rel_front_x - trigger_slot_x1", "[demo] the trigger opening stays inside the guard opening"),
    ("chk_trig_pocket", "mm", "(act_trig_w - trigger_slot_width) / 2 - abs(act_trig_off - act_trig_slot_off) - 1.5 mm", "[demo] the trigger opening is inside the off-centre trigger pocket, with at least a 1.5 mm ledge each side (factory stock: 1.6)"),
    ("chk_trig_floor", "mm", "-finger_hole_y1 - act_trig_depth - min_wall", "[demo] floor under the trigger pocket"),
    ("pad_x0", "mm", "front_split + 56 mm", "[demo] locked: the prone hand zone starts here (where the old front-bolt pocket ended) and runs to the hand stop"),
    ("chk_handstop_min", "mm", "handstop_position - pad_x0 - 40 mm", "[demo] USER-FITTED RANGE: furthest back the hand stop can sit"),
    ("chk_handstop_max", "mm", "forend_tip - tip_rake - 4 mm - tip_sweep_x", "[demo] USER-FITTED RANGE: furthest forward the hand stop can sit"),
    # ---- harness module (Darren 2026-11-24): a raised boss on the forestock's side, opposite the spare mags, printed
    # in one piece with the forestock, with a mini-rail (T-slot) in it. The mouth faces the butt and the stop faces
    # the muzzle: carried muzzle up, the rifle's weight pulls the harness block against the stop, so the rifle
    # cannot slide off even if the harness's nut comes loose.
    ("mini_block_w", "mm", "12.9 mm", "[demo] measured (Darren 2026-11-28, #13): width of the harness clamp block"),
    ("mini_block_len", "mm", "18 mm", "[demo] measured (Darren 2026-11-28, #13): length of the harness clamp block"),
    ("mini_block_t", "mm", "2.1 mm", "[demo] measured (Darren 2026-11-28, #13): flange about 2 mm thick, so the undercut is 2.5"),
    ("harness_standoff", "mm", "52.2 mm", "[demo] measured (#13): clamp base to the harness pad underside; reference, nothing on the stock reaches that far out"),
    ("mini_neck_w", "mm", "10 mm", "[demo] PENDING MEASUREMENT: width of the block's neck (the slot's opening)"),
    ("mini_lip_t", "mm", "5 mm", "[demo] measured (Darren 2026-11-28, #13): the harness clamp grips a 5 mm lip"),
    ("mini_y", "mm", "(stock_top_y - 50 mm) / 2", "[demo] derived: the module is centred top to bottom on the side of the forestock (Darren 2026-11-24)"),
    ("mini_track_w", "mm", "mini_block_w + 2 * fit_slide", "[demo] derived: width of the track under the lips"),
    ("mini_track_h", "mm", "mini_block_t + 0.4 mm", "[demo] derived: height of the track under the lips"),
    ("chk_mini_undercut", "mm", "mini_track_h - 2.5 mm", "[demo] #13: undercut under the 5 mm lip >= 2.5 for the 2 mm flange"),
    ("mini_entry_len", "mm", "mini_block_len + 3 mm", "[demo] derived: the open mouth ahead of the lips, where the block drops in"),
    ("mini_wall", "mm", "7 mm", "[demo] wall of the boss round the T-slot"),
    ("mini_neck_r", "mm", "1 mm", "[demo] Darren 2026-12-15 (harness test print): corner round of the neck opening in the lips; the stop end is square so the harness connector's near-square collar seats fully forward (was a full round, r = neck/2 - 0.5)"),
    ("mini_rear_wall", "mm", "3 mm", "[demo] Darren card 2026-12-14: the boss's rear end is a 45 degree chamfer cut into the boss (replaces the D3 wedge); this much wall is left at the top in front of the T-slot entry, growing 1 mm per mm down"),
    ("mini_boss_h", "mm", "mini_lip_t + mini_track_h", "[demo] derived: the boss stands this far off the side of the forestock; the T-slot's floor is the side's own surface"),
    ("mini_boss_round", "mm", "3 mm", "[demo] no-snag: round on the boss's outer edges"),
    ("mini_boss_corner", "mm", "5 mm", "[demo] no-snag: round on the boss's four corners"),
    ("chk_harness_front_lo", "mm", "harness_front_position - mini_block_len / 2 - mini_entry_len - mini_wall - handstop_position", "[demo] USER-FITTED RANGE: the harness boss sits ahead of the prone pad"),
    ("chk_harness_front_hi", "mm", "forend_tip - tip_rake - tip_round - 2 mm - (harness_front_position + mini_block_len / 2 + 0.5 mm + mini_wall)", "[demo] USER-FITTED RANGE: the harness boss ends behind the forend's rounded nose"),
    ("chk_harness_nose", "mm", "tip_sweep_x - 2 mm - (harness_front_position + mini_block_len / 2 + 0.5 mm + mini_wall)", "[demo] USER-FITTED RANGE (range sweep 2026-12-12, tightened 2026-12-13): the harness boss ends at least 2 mm before the forestock's underside starts rising to the nose (tip_sweep_x), where the side's flat face, which carries the boss, narrows. Past it, OCCT builds a broken forestock (Mac app test AG 355 / AH 430; AH 418 at AG 350 failed after STEP export; flush with the rise, AH 413, its mesh opened)"),
    ("chk_mini_lip", "mm", "(mini_track_w - mini_neck_w) / 2 - 1.5 mm", "[demo] each lip overhangs the block by at least 1.5 mm"),
    ("chk_lop_min", "mm", "comb_length - 80 mm", "[demo] USER-FITTED RANGE: shortest stock the butt takes"),
    ("belly_x1", "mm", "handstop_position - prone_hand_length", "[demo] r59 (Darren 2026-12-07): the underside reaches forend_fore_depth one hand width behind the hand stop, so the rise moves with the hand stop"),
    ("belly_x0", "mm", "belly_x1 - 32 mm", "[demo] derived: the drop belly starts to rise here (ramp length unchanged from r52)"),
    ("chk_rise_split", "mm", "belly_x0 - front_split - 10 mm", "[demo] USER-FITTED RANGE: at least 10 mm of full-depth forend ahead of the front joint before the rise starts"),
    ("belly_sweep_r", "mm", "30 mm", "[demo] sweep radius at both ends of the drop-belly ramp"),
    ("wrist_under_y", "mm", "rear_tongue_y - rear_tongue_height / 2 - min_wall - 1 mm", "[demo] derived: wrist underside, min_wall below the rear joint socket"),
    ("grip_top_y", "mm", "wrist_under_y", "[demo] derived: the grip hangs from the wrist underside"),
    ("finger_hole_y1", "mm", "wrist_under_y", "[manual] guard opening top: level with the wrist underside, which the measured trigger pocket floor sets"),
    ("guard_bottom", "mm", "-finger_hole_y1 + guard_open_h + guard_bar", "[manual] derived: rail tight under the opening; IBU MC 3.1.6.4 a"),
    ("finger_hole_y0", "mm", "-guard_bottom + guard_bar", "[manual] guard opening bottom"),
    ("mag_flare", "mm", "4 mm", "[demo] flare round the magazine well's bottom entry (45 degrees), so magazines guide in"),
    ("rel_scoop_r", "mm", "(act_rel_len * act_rel_len / 4 + act_rel_depth * act_rel_depth) / (2 * act_rel_depth)",
     "[demo] derived: radius of the release-lever scoop from its length and depth"),
    ("chk_rel_bolt", "mm", "(mag_well_x0 - fit_slide - act_rel_len) - (act_screw_rear_x + act_cbore_d / 2) - 2 mm",
     "[demo] the release scoop stays clear of the rear bolt counterbore"),
    ("chk_bolt_step_socket", "mm", "-(rear_tongue_y + rear_tongue_height / 2) - act_bolt_step_depth - 2 mm",
     "[demo] the bolt-handle step stays above the rear joint socket"),
    ("chk_flare_bolts", "mm", "(mag_well_x0 - mag_flare) - (act_screw_rear_x + act_cbore_d / 2) - 2 mm",
     "[demo] the rear flare stays clear of the rear bolt counterbore"),
    ("chk_flare_belly", "mm", "body_width / 2 - belly_w - (mag_well_width / 2 + fit_slide + mag_flare) - 1 mm",
     "[demo] the flare stays on the flat of the belly"),
    ("belly_ramp", "mm", "7 mm", "[demo] 2026-12-11: 12 -> 7 = 45 degrees, so the grip guard printed upside down has no roof flatter than 45 where its top follows the ramp. 2026-12-10: 15 -> 12 for the 16.5 washer counterbore; r48: 16 -> 15 so the rear bolt (35.4) still sits on the flat belly. Length of the ramp from the wrist underside down to the belly, ahead of the guard opening"),
    ("belly_ramp_x0", "mm", "guard_front_x - belly_ramp", "[demo] derived 2026-12-11: the 45 degree belly ramp ends at the guard leg's front, so the leg hides the rear bolt's washer hole on the flat wrist underside and its top has no ledge"),
    ("chk_ramp_bolt", "mm", "guard_front_x - (act_screw_rear_x + act_cbore_d / 2) - 4 mm", "[demo] 2026-12-11: the rear bolt's washer hole stays at least 4 mm behind the leg's front, so the leg hides it"),
    ("cusp_r", "mm", "2 mm", "[demo] #23: round on the cusps where the front bolt counterbore meets the magazine well and its flare"),
    ("safety_x", "mm", "bolt_notch_x + bolt_notch_length / 2 + 9 mm", "[demo] cradle fit 2026-11-29/30 (r51: front end 6 mm further forward, the lever could not swing its full travel): safety lever centre about 6 mm ahead of the bolt-notch front end (PLA fit photo; the 86.6 reading put it 26 mm too far back, inside the bolt notch)"),
    ("safety_len", "mm", "30 mm", "[demo] #35 + fit 2026-11-29/30 (rear end unchanged, front end +6): notch length along the bore (16 mm lever + 4 mm each end, margin for the photo estimate)"),
    ("safety_d", "mm", "4.5 mm", "[demo] #35: notch depth into the side wall (lever 3.5 off the receiver + 1)"),
    ("safety_drop", "mm", "act_bed_r + 6 mm", "[demo] #35: the notch runs down past the bed line to clear the lever's hook under the action"),
    ("safety_side", "", "bolt_dir", "[demo] side of the safety lever (+1 right): bolt side, confirmed by the PLA fit photo 2026-11-29"),
    ("chk_safety_trig", "mm", "safety_x - safety_len / 2 - act_trig_x0", "[demo] the safety notch lies over the trigger pocket"),
    # quick-print fit cradle (Darren 2026-12-12, action_template.fit_cradle): thinnest shell that holds the action and
    # the front of the barrel. fitc_* rows shape only the cradle, so the stock's serial leaves them out
    ("fitc_wall", "mm", "2 mm", "[demo] fit cradle: wall round the bed, trigger pocket and magazine well (5 lines of 0.4)"),
    ("fitc_web", "mm", "3 mm", "[demo] fit cradle: centre web from the bed shell's V underside down to the plate"),
    ("fitc_barrel_len", "mm", "60 mm", "[demo] fit cradle: barrel channel carried on ahead of the action's front"),
    ("fitc_pin_d", "mm", "4.6 mm", "[demo] fit cradle: printed pin that seats in each bedding bolt's threaded hole (M6 minor 4.92, PLA prints fat)"),
    ("fitc_pin_h", "mm", "4 mm", "[demo] fit cradle: pin height above the bed"),
    ("fitc_pin_tip", "mm", "0.8 mm", "[demo] fit cradle: 45 degree lead-in on each pin's tip"),
    ("fitc_key_proud", "mm", "3.3 mm", "[demo] fit cradle: printed recoil bar height above the bed, as the steel cross key stands (Darren 2026-12-15: abutment 3.3 from its top to the bottom of the bed curve; was 4)"),
    ("fitc_bar_gap", "mm", "0.35 mm", "[demo] fit cradle: the printed recoil bar is the steel key's size less this a side (5.0 key -> 4.3 bar, Darren 2026-12-14: 4.8 bound, 0.5 narrower)"),
    ("fitc_win_n", "", "3", "[demo] fit cradle (Darren 2026-12-13): viewing windows along each trigger-pocket side wall, so he can see where the trigger group touches"),
    ("fitc_win_post", "mm", "3 mm", "[demo] fit cradle: wall left between and round the viewing windows"),
    ("fitc_win_sill", "mm", "1.5 mm", "[demo] fit cradle: window sill height above the pocket ledge"),
    ("fitc_win_apex", "mm", "-21 mm", "[demo] fit cradle: Y of each window's 45 degree peak (prints support-free, ledge on the plate), under the bolt notch floor (-17.6)"),
    ("fitc_short_margin", "mm", "8 mm", "[demo] short fit cradle (Darren 2026-12-14): the cradle cut from this far behind the rear bedding bolt to this far ahead of the front one, to confirm the bolts, key and magazine release without reprinting the whole cradle"),
    # harness and bungee test prints (Darren 2026-12-14): slices of the built forestock and rear stock, cut square
    # across the bore so each prints upright like its part. tp_* rows shape only the test prints, not the stock's serial
    ("tp_harness_x0", "mm", "harness_front_position - mini_block_len / 2 - mini_entry_len - mini_rear_wall - mini_boss_h - 10 mm", "[demo] harness test print: rear cut, 10 mm behind the boss's 45 degree rear end (on the plate)"),
    ("tp_harness_x1", "mm", "harness_front_position + mini_block_len / 2 + 0.5 mm + mini_wall + 9 mm", "[demo] harness test print: front cut, 9 mm ahead of the boss's stop end (top of the print)"),
    ("tp_bungee_x0", "mm", "bungee_x_fork - bcp_reach - 5 mm", "[demo] bungee test print: butt-end cut, 5 mm behind the cord grooves' ends (top of the print)"),
    ("tp_bungee_x1", "mm", "oc_rb_x0 - oc_end_gap - 6 mm", "[demo] bungee test print: front cut, 6 mm short of the rear beam's channel (on the plate; 2 to 5 mm left 0.4 mm blades at the channel end and a spare-round hole)"),
    ("tp_cp_len", "mm", "40 mm", "[demo] beam-fit coupons (#106, PRINT_GUIDE): length along the beam"),
    ("tp_cp_wall", "mm", "8 mm", "[demo] main body coupons: kept above the beam's channel (their top face)"),
    ("tp_cp_main_front_x0", "mm", "oc_fb_x0 - oc_end_gap - 9 mm", "[demo] front socket coupon: 9 mm of end wall behind the closed end"),
    ("tp_cp_main_front_top", "mm", "oc_fb_y + oc_w / 2 + oc_fit + tp_cp_wall", "[demo] derived: front socket coupon's top cut"),
    ("tp_cp_main_rear_x0", "mm", "oc_rb_x1 + oc_end_gap + 9 mm - tp_cp_len", "[demo] rear socket coupon: 9 mm of end wall ahead of the closed end"),
    ("tp_cp_main_rear_top", "mm", "oc_rb_y + oc_w / 2 + oc_fit + tp_cp_wall", "[demo] derived: rear socket coupon's top cut"),
    ("tp_cp_fore_x0", "mm", "oc_fb_x1 + oc_end_gap + 9 mm - tp_cp_len", "[demo] forestock channel-end coupon"),
    ("tp_cp_rear_x0", "mm", "oc_rb_x0 - oc_end_gap - 7 mm", "[demo] rear stock channel-end coupon: 7 mm of end wall (9 cut a spare-round hole into a 0.4 mm blade)"),
    ("bungee_d", "mm", "8 mm", "[manual] measured (#17): harness bungee cord (review F-08: [manual] so the build owns the row again; a stale 9 mm was left in Fusion)"),
    ("bungee_hole_d", "mm", "9.5 mm", "[demo] #17: holes for the 8 mm cords"),
    ("bungee_pitch", "mm", "28 mm", "[demo] measured (#17): hole centres, one above the other (factory)"),
    ("bungee_x_skel", "mm", "rs_win_front_x + 9 mm", "[demo] skeleton butt: the old cord position, ahead of the front window. r62: the clamp layout does not fit the hidden skeleton (no room between its front window and the wrist flare), so it gets no cord holes until it is reworked"),
    ("bungee_x_fork", "mm", "fork_core_x - 12 mm", "[demo] r58 swept fork: the cord opening in the solid core; r62: forward so the grooves and clamp bar clear the window tip; 2026-12-09: 7 mm back, clear of the beam pad (one flared slot)"),
    ("bungee_slot_w", "mm", "11 mm", "[demo] Darren 2026-12-09 (option B): one slot for both cords, this wide along X; long enough for both at bungee_pitch"),
    ("bungee_flare", "mm", "3 mm", "[demo] Darren 2026-12-09: rounded flare on the slot mouth, both faces, so the cords feed in easily"),
    ("bungee_x", "mm", "bungee_x_fork" if BUTT_TYPE == 2 else "bungee_x_skel", "[demo] derived: the cord holes of the visible butt"),
    ("bungee_y_skel", "mm", "rear_tongue_y", "[demo] skeleton butt: the two cords straddle the rear joint line"),
    ("bungee_y_fork", "mm", "min(comb_top, -2 mm) - 39 mm", "[demo] range sweep 2026-12-12: = round_y0 - 29 at the reference comb (see fork_win_top), stays put when only the comb rises. r63: follows the spare rounds up 5 mm (Darren: clamp was too close to the underside); cord pair centre, low enough that the clamp bar stays 4 mm under the spare rounds"),
    ("bungee_y", "mm", "bungee_y_fork" if BUTT_TYPE == 2 else "bungee_y_skel", "[demo] derived: the cord pair centre of the visible butt"),
    ("bungee_round", "mm", "2 mm", "[demo] #17: rounded hole mouths"),
    # r62 (Darren 2026-12-07, from his factory stock photo): the cords pass straight through the butt and run down the
    # back face (mag side) toward the butt plate in open grooves; they converge side by side under a printed clamp bar
    # that two DIN 7984 M5 x 20 low-head bolts pull down into captive ISO 4032 nuts. The bar sits flush in a pocket,
    # the heads sit in counterbores, the nuts in hex pockets on the harness face. Replaces the r60/r61 cleat and cover.
    ("bcp_conv", "mm", "11 mm", "[demo] r62: the grooves run this far back from the holes while converging to the bar"),
    ("bcp_cord_dy", "mm", "5 mm", "[demo] r62: each cord centre under the bar, this far from the pair centre (cords side by side)"),
    ("bcp_bar_w", "mm", "12 mm", "[demo] r62: clamp bar width along the stock (rounded ends)"),
    ("bcp_bolt_dy", "mm", "15.5 mm", "[demo] r62: clamp bolts this far each side of the pair centre, outside the cords"),
    ("bcp_bar_l", "mm", "2 * bcp_bolt_dy + bcp_bar_w", "[demo] derived r62: clamp bar length across the stock"),
    ("bcp_bar_t", "mm", "6 mm", "[demo] r62: clamp bar thickness, flush in its pocket"),
    ("bcp_squeeze", "mm", "1.5 mm", "[demo] r62: how far the bar presses each 8 mm cord into its groove"),
    ("bcp_groove_d", "mm", "bcp_bar_t + bungee_d - bcp_squeeze", "[demo] derived r62: groove depth from the back face"),
    ("bcp_tail", "mm", "3.5 mm", "[demo] r62: groove run past the bar before its round end, where the tails leave (3.5 since the 10 mm channel, Darren 2026-12-15, so the reach stays put)"),
    ("bcp_groove_w", "mm", "10 mm", "[demo] Darren card 2026-12-15 (bungee test print: the 8 mm cords would not pass): cord channel width square to the cord's path, slot to bar and under it (2 mm over the cord); the angled run was a slanted cut only 7.4 mm across"),
    ("bcp_groove_r", "mm", "3 mm", "[demo] Darren 2026-12-15: round on the inside corners of the cord channel (between the two angled runs, and where they meet the run under the bar)"),
    ("bcp_cbore", "mm", "4 mm", "[demo] r62: head counterbore depth in the bar (DIN 7984 M5 head 3.5, 0.5 below the face)"),
    ("bcp_bolt_len", "mm", "20 mm", "[demo] r62: DIN 7984 M5 x 20 clamp bolts (catalogue length; the nut position follows it)"),
    ("bcp_nut_z", "mm", "bcp_cbore + bcp_bolt_len - 1 mm - m5_nut_m", "[demo] derived r62: nut depth from the back face; the bolt ends 1 mm past the nut"),
    ("bcp_reach", "mm", "bcp_conv + bcp_bar_w + 1 mm + bcp_tail + bcp_groove_w / 2", "[demo] derived r62: reach of the grooves behind the hole centre"),
    ("chk_bcp_nut_recess", "mm", "butt_w - (bcp_nut_z + m5_nut_m) - 1 mm", "[demo] r62: the nut sits at least 1 mm inside the harness face (the bolt tip stays inside too)"),
    ("chk_bcp_wall", "mm", "bcp_bolt_dy - cap_screw_d / 2 - (bcp_cord_dy + bcp_groove_w / 2) - 2 mm", "[demo] r62: wall between each clamp bolt and the cord grooves"),
    ("chk_bcp_groove_wall", "mm", "butt_w - bcp_groove_d - 10 mm", "[demo] r62: at least 10 mm of butt behind the grooves"),
    ("chk_fork_bungee_win", "mm", "(bungee_x_fork - bcp_reach) - fork_tip_x - 1 mm", "[demo] r62 swept fork: the grooves end ahead of the window tip, clear of its rim rounds"),
    ("chk_fork_bungee_under", "mm", "(bungee_y_fork - bungee_pitch / 2 - bungee_slot_w / 2 - bungee_flare) - (fork_cy + sqrt(fork_arm_r ^ 2 - (bungee_x_fork - fork_cx) ^ 2)) - butt_round - 1 mm",
     "[demo] r58 swept fork: the lower hole stays above the rounded core underside"),
    ("chk_fork_bar_under", "mm", "(bungee_y_fork - bcp_bar_l / 2) - (fork_cy + sqrt(fork_arm_r ^ 2 - (bungee_x_fork - bcp_conv - bcp_bar_w - 1 mm - fork_cx) ^ 2)) - butt_round - 1 mm",
     "[demo] r62 swept fork: the clamp bar stays above the rounded core underside"),
    ("chk_round_bungee", "mm", "(round_y0 - round_bore_d / 2) - (bungee_y_fork + bcp_bar_l / 2) - 4 mm",
     "[demo] r62: at least 4 mm between the spare-round bores and the clamp bar / holes below them"),
    ("chk_round_wall", "mm", "butt_w - round_depth * cos(round_tilt) - round_bore_d / 2 * sin(round_tilt) - 4 mm", "[demo] r58: at least 4 mm of wall between the bore ends and the cheek side"),
    ("chk_round_top", "mm", "comb_top - (round_y0 + round_bore_d / 2) - 4 mm", "[demo] r58: at least 4 mm of comb above the bores"),
    ("chk_round_comb", "mm", "(-lop_heel + comb_length) - (round_x0 + round_mouth_w / 2) - 2 mm", "[demo] r58: the front mouth stays behind the comb front, on the full-depth comb"),
    ("chk_round_window", "mm", "max((round_x0 - (round_count - 1) * round_pitch - round_mouth_w / 2 - round_depth * sin(round_tilt)) - fork_tip_x - 4 mm, (rear_window_type - 1.5) * 1000 mm)", "[demo] (only with the teardrop windows, rear_window_type 1; the panel replaces them; range sweep 2026-12-12) r58: the bores stay clear of the fork window"),
    ("chk_round_rims", "mm", "round_pitch - 7.06 mm", "[demo] .22 LR rims (7.06 max) do not touch"),
    # ---- marking: name, club, serial (Darren 2026-11-29: main body, mag side, below the flute)
    ("mark_side", "", "mag_side", "[demo] decided (Darren 2026-11-29): side of the marking, the spare-mag side"),
    ("mark_depth", "mm", "0.6 mm", "[demo] deboss depth (3 layers at 0.2); debossed, so nothing stands proud to snag"),
    ("mark_text_h", "mm", "6 mm", "[demo] letter height; bold sans, strokes about 1 mm for a 0.4 nozzle"),
    ("mark_gap", "mm", "2.5 mm", "[demo] gap between the two lines"),
    ("mark_x0", "mm", "20 mm", "[demo] rear end of the marking band, ahead of the guard's front leg"),
    ("mark_x1", "mm", "flute_x1", "[demo] derived: front end of the marking band, with the flute"),
    ("mark_top", "mm", "mag_holder_top - mag_slot_h - 3.5 mm", "[demo] derived: top of line 1, 3.5 below the flute"),
    ("mark_bot", "mm", "mark_top - 2 * mark_text_h - mark_gap", "[demo] derived: bottom of line 2"),
    ("mark_face", "mm", "body_width / 2", "[demo] derived: the marked face's distance from the centre plane (the main body's flat side)"),
    ("chk_mark_ibu", "mm", "marking_start - mark_x1 - 5 mm", "[demo] MC 3.1.6.4 l: the name and serial stay off the IBU marking surface (its sticker area)"),
    ("chk_mark_floor", "mm", "mark_bot - (-forend_depth + body_round + belly_h + 1 mm)", "[demo] line 2 stays on the flat, above the bottom round and belly facet"),
    # ---- rear joint bolt (Darren 2026-11-30, r53): replaces the M6 x 150 along the bore, whose head no key could reach.
    # One ISO 4762 M6 x 100 runs straight up from a recess in the grip base, through the lower unit, the main body under
    # the socket, the rear stock's dovetail tail, into a captive ISO 4032 nut above the tail. The nut drops in from the
    # action inlet (through the cradle floor) and the receiver sits over it. The bolt locks the tail; the 1:20 taper seats it.
    ("rjg_bolt_len", "mm", "120 mm", "[demo] ISO 4762 M6 x 120 (A2), grip bolt up through the 100 mm grip (Darren 2026-12-08, F-09)"),
    ("rjg_x", "mm", "-80.5 mm", "[demo] pinned (review F-09): grip bolt line for the 100 mm grip (the midway formula gives -81.35, too close to the grip's back)"),
    ("rjg_nut_y0", "mm", "rear_tongue_y + rear_tongue_height / 2 + fit_snug + 2.5 mm", "[demo] derived: underside of the captive nut, 2.5 mm of main body above the socket roof"),
    ("rjg_pillar_top", "mm", "rear_tongue_y - rear_tongue_height / 2 + (rjg_x - act_pillar_d / 2 - rear_split + 1 mm) * tan(dt_taper) - fit_snug", "[demo] derived: the socket floor at the pillar's rear edge (the tapered socket rises toward its tip)"),
    ("rjg_pillar_len", "mm", "93 mm", "[demo] grip-bolt pillar, aluminium tube 10 x 1.5 cut to a whole 93 mm for the 100 mm grip (F-09; no odd sizes on bought parts), from the grip-base seat up to the dovetail tail"),
    ("rjg_seat_y", "mm", "rjg_pillar_top - rjg_pillar_len", "[demo] derived: washer seat at the top of the grip-base recess (the pillar's lower end)"),
    ("rjg_head_y", "mm", "rjg_seat_y - disc_h - washer_t", "[demo] derived: underside of the bolt head"),
    ("rjg_tip_y", "mm", "rjg_head_y + rjg_bolt_len", "[demo] derived: bolt tip"),
    ("chk_rjg_nut", "mm", "rjg_tip_y - (rjg_nut_y0 + nut_m) - 0.5 mm", "[demo] the bolt passes through the nut"),
    ("chk_rjg_pillar_back", "mm", "rjg_x - act_pillar_bore_d / 2 - (grip_front_x - grip_depth) - 3 mm", "[demo] wall between the grip pillar and the grip's back at its top"),
    ("chk_rjg_head", "mm", "rjg_head_y - bolt_head_h - (grip_top_y - grip_length) - 1 mm", "[demo] the bolt head sits fully inside the grip base (no snag)"),
    ("chk_rjg_tip", "mm", "cradle_y - rjg_tip_y", "[demo] the bolt tip stays below the cradle (clear of the receiver)"),
    ("chk_rjg_grip_back", "mm", "rjg_x - hole_d_bolt / 2 - (grip_front_x - grip_depth) - 3 mm", "[demo] wall between the bolt hole and the grip's back at its top"),
    ("chk_rjg_grip_front", "mm", "grip_front_x - grip_lean * grip_length - (rjg_x + rj_cbore_d / 2) - 3 mm", "[demo] wall between the head recess and the grip's front at its base"),
    ("chk_rjg_grip_side", "mm", "grip_width / 2 - abs(grip_offset) - rj_cbore_d / 2 - 3 mm", "[demo] the head recess stays inside the grip's width"),
    ("chk_rjg_tail_tip", "mm", "rear_split + rear_tongue_length - (rjg_x + hole_d_bolt / 2) - 8 mm", "[demo] at least 8 mm of tail ahead of the bolt hole"),
    ("chk_rjg_tail_rear", "mm", "rjg_x - hole_d_bolt / 2 - rear_split - 8 mm", "[demo] the bolt crosses the tail behind the joint face"),
    ("chk_rjg_trig_nose", "mm", "act_trig_nose_x0 - (rjg_x + nut_slot_af / cos(30 deg) / 2) - 3 mm", "[demo] nut pocket clear of the trigger pocket's nose"),
    ("chk_rjg_action_rear", "mm", "rjg_x - nut_slot_af / cos(30 deg) / 2 - action_rear - 3 mm", "[demo] nut pocket under the receiver, ahead of its rear end"),
    ("chk_rjg_tail_top", "mm", "rear_tongue_width - 2 * rear_tongue_height / tan(dt_angle) - hole_d_bolt - 6 mm", "[demo] 3 mm of tail each side of the bolt hole at the tail's narrow top"),
    # ---- front joint bolt (Darren 2026-11-30, r53): replaces the axial M6 x 80, whose head no key could reach in its
    # pocket. A DIN 7984 M6 x 30 goes straight up through a recess in the main body's underside behind the joint; its
    # head bears (washer, disc spring) on the forestock tail's underside and pulls the tail up into the socket's
    # converging flanks, into a captive ISO 4032 nut that drops in from the barrel channel. 4 mm key straight up.
    ("fjv_bolt_len", "mm", "30 mm", "[demo] DIN 7984 M6 x 30 (A2), front joint bolt"),
    ("fjv_x", "mm", "front_split - 25 mm", "[demo] front joint bolt line, 25 mm behind the joint face (20 mm from the tail tip)"),
    ("fjv_tail_y", "mm", "front_tongue_y - front_tongue_height / 2 + (front_split + 1 mm - (fjv_x + washer_d / 2)) * tan(dt_taper)", "[demo] derived: tail underside at the washer's front edge (the tapered tail is lowest toward the joint), where the washer bears"),
    ("fjv_head_y", "mm", "fjv_tail_y - washer_t - disc_h", "[demo] derived: underside of the head's bearing face"),
    ("fjv_nut_y0", "mm", "front_tongue_y + front_tongue_height / 2 + fit_snug + 2.5 mm", "[demo] derived: underside of the captive nut"),
    ("fjv_tip_y", "mm", "fjv_head_y + fjv_bolt_len", "[demo] derived: bolt tip"),
    ("chk_fjv_head", "mm", "fjv_head_y - act_head_h + forend_depth - 0.5 mm", "[demo] the head stays recessed in the underside (no snag)"),
    ("chk_fjv_nut", "mm", "fjv_tip_y - (fjv_nut_y0 + nut_m) - 1 mm", "[demo] the bolt passes through the nut"),
    ("chk_fjv_channel", "mm", "-barrel_r - fjv_tip_y - 3 mm", "[demo] the bolt tip stays below the barrel channel"),
    ("chk_fjv_tail_tip", "mm", "fjv_x - rj_cbore_d / 2 - (front_split - front_tongue_length) - 3 mm", "[demo] the head recess stays on the tail"),
    ("chk_fjv_flat", "mm", "(body_width / 2 - belly_w) - rj_cbore_d / 2 - 2 mm", "[demo] the head recess sits on the flat underside, inside the belly facets"),
    ("chk_mark_wall", "mm", "body_width / 2 - cradle_w / 2 - mark_depth - 3 mm", "[demo] at least 3 mm of side wall left behind the letters, beside the action pocket"),
    # ---- option B (Darren 2026-12-08): halves + aluminium tubes across the joints (DESIGN_HISTORY.md §21)
    ("ob_ft_d", "mm", "12 mm", "[demo] option B front tubes: 6061-T6 round tube 12 x 1.5, one in each half, across the front joint"),
    ("ob_ft_wall", "mm", "1.5 mm", "[demo] option B front tube wall"),
    ("ob_ream", "mm", "0.3 mm", "[demo] option B (review F-06): the tube bores in the forestock and butt print this much undersize and are reamed to the tube size with a 12 H7 / 8 H7 hand reamer (close sliding fit)"),
    ("ob_tube_play", "mm", "0.2 mm", "[demo] option B (F-06): the mag-side tube of each pair gets this much play, so two parallel pins do not bind"),
    ("ob_ft_bore", "mm", "ob_ft_d + 0.2 mm", "[demo] option B front tube bore (bonded in with epoxy)"),
    ("ob_ft_len", "mm", "90 mm", "[demo] option B front tube cut length (whole mm)"),
    ("ob_ft_x1", "mm", "front_split + 25 mm", "[demo] option B front tube front end (90 mm tube, 25 in the forestock; the mag row moved to X 252, F-02)"),
    ("ob_ft_x0", "mm", "ob_ft_x1 - ob_ft_len", "[demo] derived: front tube rear end, ahead of the action"),
    ("ob_ft_y", "mm", "-26 mm", "[demo] option B front tube height: between the barrel channel and the front tongue"),
    ("ob_ft_z", "mm", "15 mm", "[demo] option B front tubes sit this far either side of the centre plane"),
    ("chk_ob_ft_channel", "mm", "-barrel_r - (ob_ft_y + ob_ft_bore / 2) - 2 mm", "[demo] option B: front tube below the barrel channel"),
    ("chk_ob_ft_side", "mm", "body_width / 2 - flute_d - (ob_ft_z + ob_ft_bore / 2) - 2 mm", "[demo] option B: side wall outside the front tube"),
    ("chk_ob_ft_tongue", "mm", "(ob_ft_y - ob_ft_bore / 2) - (front_tongue_y + front_tongue_height / 2 + fit_snug) - 3 mm", "[demo] option B: front tube above the front tongue"),
    ("chk_ob_ft_nut", "mm", "ob_ft_z - ob_ft_bore / 2 - nut_slot_af / cos(30 deg) / 2 - 1.5 mm", "[demo] option B: front tubes clear the front joint nut slot"),
    ("chk_ob_ft_action", "mm", "ob_ft_x0 - action_front - 5 mm", "[demo] option B: front tube ahead of the action"),
    ("chk_ob_ft_mags", "mm", "mag_holder_start - mag_slot_depth * tan(mag_slot_tilt) - ob_ft_x1 - 2 mm", "[demo] option B (F-02): 2 mm wall between the front tube end and slot 1's deep rear corner (the slot leans toward the butt)"),
    ("ob_rt_d", "mm", "8 mm", "[demo] option B rear tubes: 6061-T6 round tube 8 x 1, one in each half, across the rear joint"),
    ("ob_rt_wall", "mm", "1 mm", "[demo] option B rear tube wall"),
    ("ob_rt_bore", "mm", "ob_rt_d + 0.2 mm", "[demo] option B rear tube bore (bonded in with epoxy)"),
    ("ob_rt_len", "mm", "68 mm", "[demo] option B rear tube cut length (whole mm)"),
    ("ob_rt_x1", "mm", "act_trig_x0 - 3 mm", "[demo] option B rear tube front end, behind the trigger pocket"),
    ("ob_rt_x0", "mm", "ob_rt_x1 - ob_rt_len", "[demo] derived: rear tube rear end, where the butt flare leaves room"),
    ("ob_rt_y", "mm", "-29 mm", "[demo] option B rear tube height: under the cradle floor, over the rear tongue flanks"),
    ("ob_rt_z", "mm", "16 mm", "[demo] option B rear tubes sit this far either side of the centre plane"),
    ("chk_ob_rt_cradle", "mm", "cradle_y - (ob_rt_y + ob_rt_bore / 2) - 1.5 mm", "[demo] option B: rear tube under the cradle floor"),
    ("chk_ob_rt_top", "mm", "wrist_top - (ob_rt_y + ob_rt_bore / 2) - 3 mm", "[demo] option B: rear tube under the bolt flat"),
    ("chk_ob_rt_trigger", "mm", "act_trig_x0 - ob_rt_x1 - 2 mm", "[demo] option B: rear tube ends behind the trigger pocket"),
    ("chk_ob_rt_nose", "mm", "ob_rt_z - ob_rt_bore / 2 - act_trig_nose_w / 2 - 1.5 mm", "[demo] option B: rear tubes clear the trigger nose pocket"),
    ("chk_ob_rt_socket", "mm", "(ob_rt_y - ob_rt_bore / 2) - (rear_tongue_y + rear_tongue_height / 2 + fit_snug - (ob_rt_z - ob_rt_bore / 2 - (rear_tongue_width / 2 - rear_tongue_height / tan(dt_angle))) * tan(dt_angle)) - 4 mm", "[demo] option B: rear tube above the rear socket flank, with room for the seal groove"),
    ("chk_ob_rt_flare", "mm", "body_width / 2 - (body_width / 2 - butt_w / 2) * (rear_split - butt_flare_land - ob_rt_x0) / butt_flare_len - (ob_rt_z + ob_rt_bore / 2) - 3 mm", "[demo] option B: side wall outside the rear tube where the butt narrows"),
    ("ob_xb_y", "mm", "-42 mm", "[demo] option B: height of the rear-stock cross bolts"),
    ("ob_xb_main_l", "mm", "45 mm", "[demo] option B: DIN 7984 M5 x 45 cross bolts through the 50 mm main body and forestock"),
    ("ob_xb_rear_l", "mm", "20 mm", "[demo] option B: DIN 7984 M5 x 20 cross bolts through the 25 mm butt"),
    ("chk_ob_xb_head", "mm", "body_width - ob_xb_main_l - 1 mm - cap_head_h - 0.5 mm", "[demo] option B: main/fore cross bolt head recessed (no snag), tip 1 mm under the far face"),
    ("ob_xb_comb_x", "mm", "-lop_heel + 50 mm", "[demo] option B: comb-beam cross bolt, above the butt window (Darren 2026-12-08)"),
    ("ob_xb_comb_y", "mm", "comb_top - 18 mm", "[demo] option B: comb-beam cross bolt height"),
    ("ob_sd_lip", "mm", "2 mm", "[demo] option B strap dowel: printed lip each side that traps the tube and keeps the rounded 6 mm mouth"),
    ("ob_sd_len", "mm", "butt_w - 2 * ob_sd_lip", "[demo] option B strap dowel: 8 x 1 tube cut to 21 mm, its bore is the prone-strap hole"),
    ("chk_ob_sd_bore", "mm", "ob_rt_d - 2 * ob_rt_wall - strap_hole_d", "[demo] option B: the dowel's bore is at least the strap hole"),
    ("chk_ob_xb_head_rear", "mm", "butt_w - ob_xb_rear_l - 1 mm - cap_head_h - 0.5 mm", "[demo] option B: rear cross bolt head recessed (no snag), tip 1 mm under the far face"),
    # flipped joints (Darren 2026-12-08): both keys come out of the main body, the sockets are in the rear stock and forestock
    ("ob_xb_wrist_x", "mm", "rear_split + 12 mm", "[demo] option B: main-body cross bolt in the wrist, behind the grip bolt (Darren 2026-12-08: spread the main bolts)"),
    ("ob_xb_wrist_y", "mm", "-44 mm", "[demo] option B: wrist cross bolt height, under the rear tubes"),
    ("chk_ob_xb_wrist_tube", "mm", "(ob_rt_y - ob_rt_bore / 2) - (ob_xb_wrist_y + (cap_head_d + 1 mm) / 2) - 2 mm", "[demo] option B: wrist cross bolt head recess under the rear tubes"),
    ("chk_ob_xb_wrist_grip", "mm", "rjg_x - nut_slot_af / cos(30 deg) / 2 - (ob_xb_wrist_x + (cap_head_d + 1 mm) / 2) - 2 mm", "[demo] option B: wrist cross bolt behind the grip bolt's nut pocket"),
    ("chk_ob_xb_wrist_under", "mm", "(ob_xb_wrist_y - (cap_head_d + 1 mm) / 2) - grip_top_y - 3 mm", "[demo] option B: wrist cross bolt above the wrist underside"),
    ("ob_xb_nose_x", "mm", "harness_front_position + mini_block_len / 2 + 0.5 mm + mini_wall + 15 mm", "[demo] option B: forestock cross bolt ahead of the harness boss (Darren 2026-12-08)"),
    ("chk_ob_xb_nose", "mm", "forend_tip - tip_rake - tip_round - (ob_xb_nose_x + (cap_head_d + 1 mm) / 2) - 2 mm", "[demo] USER-FITTED RANGE: the nose cross bolt stays behind the rounded nose"),
    ("ob_xb_front_x", "mm", "front_split - 8 mm", "[demo] option B: main-body front cross bolt, between the IBU marking surface and the front joint face"),
    ("chk_ob_xb_mark", "mm", "(ob_xb_front_x - (cap_head_d + 1 mm) / 2) - (marking_start + marking_length) - 1 mm", "[demo] MC 3.1.6.4 l: the front cross bolt stays off the IBU marking surface"),
    ("ob_fk_x", "mm", "front_split + 19 mm", "[demo] option B: front key cross bolt, through the forestock's socket walls and the main body's key"),
    ("chk_ob_fk_tip", "mm", "front_split + front_tongue_length - (ob_fk_x + cap_screw_d / 2) - 2.5 mm", "[demo] option B: front key bolt hole inside the key"),
    ("chk_ob_fk_fjv", "mm", "(ob_fk_x - cap_screw_d / 2) - (fjv_x + hole_d_bolt / 2) - 2 mm", "[demo] option B: front key bolt clear of the front joint bolt"),
    ("ob_rk_x", "mm", "rear_split - 13 mm", "[demo] option B: rear key cross bolt, through the rear stock's socket walls and the main body's key (the joint bolt)"),
    ("ob_xb_key_w", "mm", "body_width - 2 mm", "[demo] option B: rear stock width at the key bolt (the butt starts to narrow there)"),
    ("ob_xb_key_l", "mm", "40 mm", "[demo] option B: DIN 7984 M5 x 40 rear key cross bolt"),
    ("chk_ob_xb_key_head", "mm", "ob_xb_key_w - ob_xb_key_l - 1 mm - cap_head_h - 0.5 mm", "[demo] option B: rear key bolt head recessed (no snag)"),
    ("chk_ob_rk_land", "mm", "(rear_split - butt_flare_land) - (ob_rk_x + (cap_head_d + 1 mm) / 2) + 4 mm", "[demo] option B: rear key bolt sits near the full-width land"),
    ("chk_ob_rk_key", "mm", "(ob_rk_x - (cap_head_d + 1 mm) / 2) - (rear_split - rear_tongue_length) - 2 mm", "[demo] option B: rear key bolt sits on the key"),
    ("chk_ob_fsock_mags", "mm", "mag_holder_start + mag_holder_wall - (front_split + front_tongue_length + dt_tip_gap) - 2 mm", "[demo] option B: the forestock's front socket ends 2 mm short of the first spare-mag slot"),
]


# Option C (Darren 2026-12-08): rows that change, rows that no longer apply (the dovetails, joint bolts and side-loading
# mag slots are gone, so their checks are parked at 0), and the new rows for the beams' screws, the rear stock's
# thicker core and the top-loading spare-mag slots.
_OC_OFF = "[demo] option C: not used (no dovetail, joint bolt or side-loading mag slot)"
OPTION_C_PARAMS = {
    "wrist_under_y": ("-55 mm", "[demo] option C: wrist underside, where it always was (it used to hang off the rear dovetail's height)"),
    "bungee_y_skel": ("-40 mm", "[demo] skeleton butt (not built in option C): cord pair height"),
    "forend_tip": ("495 mm", "[manual] option C (Darren 2026-12-08): forestock 40 mm longer, so the 330 mm front beam fits and one cut of a 500 mm bar gives both beams"),
    "tip_depth": ("45 mm", "[demo] option C: deeper nose, so the forend floor stays under the front beam to its end"),
    "plug_x0": ("act_trig_nose_x0 + 2 mm", "[demo] option C: the lower unit's plate starts where it always did (X -61); the rear joint moved back"),
    "chk_rear_plate": ("330 mm - (rear_split + lop_heel + hook_reach)", "[demo] option C, USER-FITTED RANGE: the rear stock prints upright on its joint face (Darren 2026-12-08), 340 mm tall less 10 mm"),
    "sling_cbore": ("oc_fb_y - oc_w / 2 + oc_tip - 35 mm + forend_fore_depth + handstop_height", "[demo] derived option C: head recess for the M5 x 35 sling bolt, so its tip ends oc_tip inside the front beam's slot (5 mm)"),
    "sling_bolt_len": ("35 mm", "[demo] option C: DIN 7984 M5 x 35 sling bolt, up through the hand stop into a T-nut in the front beam (the sling load goes straight into the aluminium)"),
    "chk_sling_nut": ("sling_cbore - cap_head_h - oc_cap_recess", "[demo] option C: the sling bolt head and its cap are recessed (no snag); there is no captive nut"),
    "chk_sling_top": ("oc_fb_x1 - sling_hole_x - 10 mm", "[demo] option C, USER-FITTED RANGE: the sling bolt lands on the front beam, 10 mm from its end"),
    "mini_y": ("oc_fb_y", "[demo] option C: the harness module sits on the front beam's centre line, so its screw meets the beam's side slot"),
    "chk_mag_pad_joint": ("mag_holder_start - mag_slot_depth * sin(mag_slot_tilt) - mag_pad_end - front_split - 2 mm", "[demo] option C: the pad stays ahead of the front joint face"),
    "top_hook_fall": ("top_hook_rise + top_hook_t - buttplate_drop + buttplate_length / 2 - comb_top", "[demo] option C zero-support D6 (Darren 2026-12-10): the top hook's front falls to the comb at 45 degrees, so the upright rear stock prints it without support"),
    "mag_pad_h": ("6.5 mm", "[demo] option C: the raised pad is the outer wall of the top-loading spare-mag slots"),
    # marking (Darren 2026-12-09): off the main body, onto the spare-mag pad's outer face on the forestock
    "mark_x0": ("mag_holder_start", "[demo] option C (Darren 2026-12-09): the marking band runs along the spare-mag pad, from the first slot"),
    "mark_x1": ("mag_holder_start + mag_holder_count * mag_slot_len + (mag_holder_count - 1) * mag_holder_wall", "[demo] derived option C: front end of the marking band, the last slot's front"),
    "mark_top": ("stock_top_y - (mag_slot_depth + oc_mag_floor - 2 * mark_text_h - mark_gap) / 2", "[demo] derived option C: the two lines centred on the pad face's height"),
    "mark_face": ("mag_mouth_z", "[demo] option C: the marking is on the spare-mag pad's outer face"),
    "chk_mark_ibu": ("mark_x0 - (marking_start + marking_length) - 5 mm", "[demo] option C, MC 3.1.6.4 l: the marking is on the forestock, ahead of the IBU marking surface"),
    "chk_mark_floor": ("mark_bot - (stock_top_y - mag_slot_depth - oc_mag_floor + mag_pad_r)", "[demo] option C: line 2 stays above the pad's rounded lower corners"),
    "chk_mark_wall": ("mag_mouth_z - (oc_mag_z0 + mag_slot_h) - mark_depth - 3 mm", "[demo] option C: at least 3 mm of slot wall left behind the letters"),
    "chk_oc_fb_bond": ("front_split - oc_fb_x0 - 60 mm", "[demo] option C: the front beam reaches at least 60 mm into the heart"),
    "chk_oc_rb_bond": ("oc_rb_x1 - rear_split - 60 mm", "[demo] option C: the rear beam reaches at least 60 mm into the heart"),
}
for _n in ("chk_dt_rear_top", "chk_dt_front_top", "chk_rj_seal_side", "chk_rj_seal_low", "chk_fj_seal_belly", "chk_fj_tongue_floor",
           "chk_wrist_socket", "chk_bolt_step_socket", "chk_rjg_nut", "chk_rjg_pillar_back", "chk_rjg_head", "chk_rjg_tip",
           "chk_rjg_grip_back", "chk_rjg_grip_front", "chk_rjg_grip_side", "chk_rjg_tail_tip", "chk_rjg_tail_rear",
           "chk_rjg_trig_nose", "chk_rjg_action_rear", "chk_rjg_tail_top", "chk_fjv_head", "chk_fjv_nut", "chk_fjv_channel",
           "chk_fjv_tail_tip", "chk_fjv_flat", "chk_slot_wall", "chk_slot_channel", "chk_rail_slots"):
    OPTION_C_PARAMS[_n] = ("0 mm", _OC_OFF)
_OC_UNDER = "(wrist_heel_y + ({x} - wrist_heel_x) * (fork_core_y - wrist_heel_y) / (fork_core_x - wrist_heel_x))"
OPTION_C_HEAD = [
    ("rear_split", "mm", "-140 mm", "[manual] option C (Darren 2026-12-08): rear joint face 32 mm further back, so the rear beam is bonded 72 mm into the heart and the rear stock fits the H2S upright"),
    ("chk_main_body_plate", "mm", "0 mm", "[manual] option C: the 355 mm heart prints on its side, turned on the plate (invariant fits-h2s checks it)"),
]
OPTION_C_TAIL = [
    # screws into the beams: DIN 7984 M5 (A2) into M5 slot-6 drop-in T-nuts; every head recessed
    ("oc_f1_x", "mm", "front_split + 13 mm", "[demo] option C F1: forestock's fixed screw, up from the underside just ahead of the joint"),
    ("oc_f1_len", "mm", "20 mm", "[demo] option C F1: DIN 7984 M5 x 20"),
    ("oc_f3_x", "mm", "300 mm", "[demo] option C F3: forestock screw up from the underside, between the forend rise and the hand stop"),
    ("oc_f3_len", "mm", "10 mm", "[demo] option C F3: DIN 7984 M5 x 10"),
    ("oc_f4_len", "mm", "16 mm", "[demo] option C F4: DIN 7984 M5 x 16 through the harness track's floor into the beam's side slot (hidden under the harness block)"),
    ("oc_r1_x", "mm", "rear_split - 17 mm", "[demo] option C R1: rear stock's fixed screws, one each side at the same X into the beam's side slots (Darren 2026-12-09: symmetry)"),
    ("oc_r1_len", "mm", "10 mm", "[demo] option C R1: DIN 7984 M5 x 10 (shorter by 2 for its cap, 2026-12-09)"),
    ("oc_r2_x", "mm", "-190 mm", "[demo] option C R2: rear stock screw up from the core's underside"),
    ("oc_r2_len", "mm", "12 mm", "[demo] option C R2: DIN 7984 M5 x 12"),
    ("oc_r3_x", "mm", "oc_rb_x0 + 10 mm", "[demo] option C R3: rear stock screw up from the core's underside, 10 mm from the beam's end, just ahead of the harness bungee holes"),
    ("oc_r3_len", "mm", "20 mm", "[demo] option C R3: DIN 7984 M5 x 20"),
    ("oc_boss_low", "mm", "5 mm", "[demo] option C: lower wall of the harness boss (the upper wall stays mini_wall)"),
    ("chk_oc_boss_facet", "mm", "(mini_y - mini_track_w / 2 - oc_boss_low) - (-forend_fore_depth + belly_h + body_round * tan(atan(belly_w / belly_h) / 2)) - 0.5 mm", "[demo] option C: the harness boss stays on the flat side, above the belly facet's round"),
    ("oc_fb_bot", "mm", "oc_fb_y - oc_w / 2", "[demo] derived option C: front beam underside"),
    ("oc_rb_bot", "mm", "oc_rb_y - oc_w / 2", "[demo] derived option C: rear beam underside"),
    # rear stock: the 25 mm butt gets a thicker core along the beam
    ("oc_pad_w", "mm", "32 mm", "[demo] option C: rear stock width along the rear beam (6 mm walls beside the 20 mm profile; the butt stays 25 elsewhere)"),
    ("oc_pad_m", "mm", "3 mm", "[demo] option C: the thicker core reaches this far above and below the beam"),
    ("oc_pad_x0", "mm", "oc_rb_x0 - 4 mm", "[demo] derived option C: rear end of the thicker core"),
    ("oc_pad_x1", "mm", "rear_split - butt_flare_land - 12 mm", "[demo] derived option C: front end of the thicker core, buried in the joint flare"),
    ("oc_pad_r", "mm", "8 mm", "[demo] option C: corner radius of the thicker core seen from the side"),
    ("oc_pad_round", "mm", "2 mm", "[demo] option C: round on the thicker core's outer edges"),
    # forestock: top-loading spare-mag slots beside the beam (Darren 2026-12-08: the side-loading slots crossed the beam)
    ("oc_mag_z0", "mm", "17.5 mm", "[demo] option C: inner wall of the top-loading spare-mag slots, from the centre plane (between the barrel channel and the pad face)"),
    ("oc_mag_lead", "mm", "0.5 mm", "[demo] option C: rounded lead-in round each slot mouth on the top face (Darren 2026-12-15: was 1.5 mm, which made the mouth read 3 mm too wide)"),
    ("oc_mag_floor", "mm", "5 mm", "[demo] option C: the pad reaches this far below the slots' depth"),
    # checks
    ("chk_oc_fb_channel", "mm", "-barrel_r - (oc_fb_y + oc_w / 2 + oc_fit) - 4 mm", "[demo] option C: at least 4 mm between the barrel channel and the front beam"),
    ("chk_oc_fb_action", "mm", "oc_fb_x0 - oc_end_gap - action_front - 2 mm", "[demo] option C: the front beam's channel ends ahead of the cradle pocket"),
    ("chk_oc_fb_nose", "mm", "forend_fore_depth - (forend_fore_depth - tip_depth) * (oc_fb_x1 + oc_end_gap - tip_sweep_x) / (forend_tip - tip_rake - tip_sweep_x) + (oc_fb_bot - oc_fit) - min_wall", "[demo] option C, USER-FITTED RANGE: forend floor under the front beam's end, where the underside rises to the nose"),
    ("chk_oc_fb_tip", "mm", "forend_tip - tip_rake - tip_round - (oc_fb_x1 + oc_end_gap) - min_wall", "[demo] option C: solid nose ahead of the front beam's channel"),
    ("chk_oc_fb_floor", "mm", "(oc_fb_bot - oc_fit) + forend_fore_depth - min_wall", "[demo] option C: forend floor under the front beam"),
    ("chk_oc_fb_bond", "mm", "front_split - oc_fb_x0 - 60 mm", "[demo] option C: the front beam is bonded at least 60 mm into the heart"),
    ("chk_oc_rb_bond", "mm", "oc_rb_x1 - rear_split - 60 mm", "[demo] option C: the rear beam is bonded at least 60 mm into the heart"),
    ("chk_oc_rb_cradle", "mm", "cradle_y - (oc_rb_y + oc_w / 2 + oc_fit) - 2.5 mm", "[demo] option C: rear beam under the cradle pocket's floor (the cradle is fused in above it)"),
    ("chk_oc_rb_top", "mm", "wrist_top - (oc_rb_y + oc_w / 2 + oc_fit) - min_wall", "[demo] option C: rear beam under the bolt flat"),
    ("chk_oc_rb_under", "mm", "(oc_rb_bot - oc_fit) - wrist_under_y - min_wall", "[demo] option C: rear beam above the wrist underside"),
    ("chk_oc_rb_nose", "mm", "act_trig_nose_x0 - (oc_rb_x1 + oc_end_gap) - 4 mm", "[demo] option C: the rear beam's channel ends behind the trigger pocket's nose"),
    ("chk_oc_rb_bungee", "mm", "(oc_rb_x0 - oc_end_gap) - (bungee_x_fork + bungee_hole_d / 2) - 3 mm", "[demo] option C: the rear beam ends ahead of the harness bungee holes"),
    ("chk_oc_pad_ibu", "mm", "ibu_cheek_max - oc_pad_w", "[demo] IBU MC 3.1.6.4 b: the rear stock is at most 40 mm thick"),
    ("chk_oc_pad_wall", "mm", "(oc_pad_w - oc_w) / 2 - oc_fit - 5 mm", "[demo] option C: side wall beside the rear beam"),
    ("chk_oc_pad_rounds", "mm", "(round_y0 - round_bore_d / 2) - (oc_rb_y + oc_w / 2 + oc_pad_m) - 3 mm", "[demo] option C: the thicker core stays below the spare-round mouths"),
    ("chk_oc_mag_channel", "mm", "oc_mag_z0 - barrel_r - 3 mm", "[demo] option C: wall between the barrel channel and the spare-mag slots"),
    ("chk_oc_mag_beam", "mm", "oc_mag_z0 - mtab_t - mtab_gap - (oc_w / 2 + oc_fit) - 3 mm", "[demo] option C: wall between the mag tabs' relief and the front beam"),
    ("chk_oc_mag_outer", "mm", "mag_mouth_z - (oc_mag_z0 + mag_slot_h) - 4 mm", "[demo] option C: outer wall of the spare-mag slots"),
    ("chk_oc_mag_floor", "mm", "forend_fore_depth + stock_top_y - mag_slot_depth * cos(mag_slot_tilt) - mag_slot_len / 2 * sin(mag_slot_tilt) - 3 mm", "[demo] option C: forend left under the deepest corner of the top-loading slots"),
    ("chk_oc_f1_seat", "mm", "forend_depth + (oc_fb_bot + oc_tip - oc_f1_len) - cap_head_h - oc_cap_recess", "[demo] option C: F1 head and its cap recessed in the underside (no snag)"),
    ("chk_oc_f1_belly", "mm", "belly_x0 - oc_f1_x - (cap_head_d + 1 mm) / 2", "[demo] option C, USER-FITTED RANGE: F1's recess sits on the level underside, behind the forend rise"),
    ("chk_oc_f3_seat", "mm", "forend_fore_depth + (oc_fb_bot + oc_tip - oc_f3_len) - cap_head_h - oc_cap_recess", "[demo] option C: F3 head and its cap recessed in the underside (no snag)"),
    ("chk_oc_f3_rise", "mm", "oc_f3_x - (cap_head_d + 1 mm) / 2 - belly_x1", "[demo] option C, USER-FITTED RANGE: F3's recess sits ahead of the forend rise"),
    ("chk_oc_f3_hand", "mm", "handstop_position - oc_f3_x - (cap_head_d + 1 mm) / 2 - 5 mm", "[demo] option C, USER-FITTED RANGE: F3 sits behind the hand stop"),
    ("chk_oc_f4_seat", "mm", "body_width / 2 - (oc_w / 2 - oc_tip + oc_f4_len) - cap_head_h - 0.3 mm", "[demo] option C: F4 head below the harness track's floor, so the block slides over it"),
    ("chk_oc_f4_beam", "mm", "oc_fb_x1 - harness_front_position - 10 mm", "[demo] option C, USER-FITTED RANGE: the harness screw lands on the front beam, 10 mm from its end"),
    ("chk_oc_r2_seat", "mm", "(oc_rb_bot + oc_tip - oc_r2_len) - " + _OC_UNDER.format(x="oc_r2_x") + " - cap_head_h - oc_cap_recess", "[demo] option C: R2 head and its cap recessed in the core's underside (no snag)"),
    ("chk_oc_r3_seat", "mm", "(oc_rb_bot + oc_tip - oc_r3_len) - " + _OC_UNDER.format(x="oc_r3_x") + " - cap_head_h - oc_cap_recess", "[demo] option C: R3 head and its cap recessed in the core's underside (no snag)"),
    # heart: beams held by screws into T-nuts, no epoxy, nothing through the extrusion (Darren 2026-12-09)
    ("oc_sock_fit", "mm", "0.1 mm", "[demo] option C (Darren 2026-12-09, no epoxy): gap per side in the heart's beam sockets, a slip fit; the screws into T-nuts take the play out"),
    ("oc_roof_gap", "mm", "0.2 mm", "[demo] option C zero-support D2 (Darren 2026-12-10): extra gap on the heart sockets' up face (the open bolt side, a bridged roof in print), room for bridge sag; the V ribs still locate the beam"),
    ("oc_end_roof_f", "mm", "oc_w / 2 + oc_fit - 0.5 mm", "[demo] option C zero-support D1 (Darren 2026-12-10): 45 degree pyramid roof past the forestock channel's closed end, so the upright print needs no support inside the channel"),
    ("oc_end_roof_r", "mm", "6 mm", "[demo] option C zero-support D1: 45 degree roof past the rear stock channel's closed end, 6 mm tall to an 8 mm flat (bridged), clear of the bungee slot"),
    ("hs_key_l", "mm", "30 mm", "[demo] zero-support D4: key on the separate hand stop's top, length along the bore, centred on the sling bolt"),
    ("hs_key_w", "mm", "12 mm", "[demo] zero-support D4: key width across the stock"),
    ("hs_key_h", "mm", "4 mm", "[demo] zero-support D4: key height into the forestock's underside"),
    ("hs_key_fit", "mm", "0.15 mm", "[demo] zero-support D4: gap per side round the key in its pocket"),
    ("chk_hs_key_roof", "mm", "oc_fb_y - oc_w / 2 + forend_fore_depth - hs_key_h - hs_key_fit - 2 mm", "[demo] zero-support D4: plastic left between the key pocket and the front beam's channel"),
    ("chk_mag_ramp_joint", "mm", "mag_holder_start - mag_slot_depth * sin(mag_slot_tilt) - mag_pad_end - (mag_pad_h + 0.5 mm) - front_split - 2 mm", "[demo] zero-support D3: the mag pad's 45 degree rear wedge stays ahead of the front joint face"),
    # bolt caps (Darren 2026-12-09): a printed snap-in cap over every exposed screw head
    ("oc_cap_t", "mm", "2 mm", "[demo] option C: bolt cap thickness (printed, ASA)"),
    ("oc_cap_gap", "mm", "0.3 mm", "[demo] option C: gap between a screw head and its cap"),
    ("oc_cap_fit", "mm", "0.1 mm", "[demo] option C: gap per side between a cap and its counterbore"),
    ("oc_cap_d", "mm", "cap_head_d + 1 mm - 2 * oc_cap_fit", "[demo] derived option C: bolt cap diameter"),
    ("oc_cap_bead", "mm", "0.3 mm", "[demo] option C: snap bead round the cap's middle, radial height (clicks past the counterbore wall into the groove)"),
    ("oc_cap_bead_h", "mm", "0.6 mm", "[demo] option C: snap bead width along the screw"),
    ("oc_cap_groove_d", "mm", "oc_cap_d + 2 * oc_cap_bead + 2 * oc_cap_fit", "[demo] derived option C: groove in the counterbore wall that takes the bead"),
    ("oc_cap_groove_h", "mm", "oc_cap_bead_h + 0.2 mm", "[demo] derived option C: groove width along the screw"),
    ("oc_cap_recess", "mm", "oc_cap_gap + oc_cap_t + 0.2 mm", "[demo] derived option C: a screw head sits this far below the surface, so its cap ends at least 0.2 mm inside (no snag)"),
    ("oc_hs_len", "mm", "12 mm", "[demo] option C: DIN 7984 M5 x 12 side screws from the heart's flanks into T-nuts in the beams' side slots (Darren 2026-12-09: nothing through the extrusion)"),
    ("oc_hf_x", "mm", "marking_start + marking_length + 7 mm", "[demo] option C: front beam's side screws, one each side, just ahead of the IBU marking surface (X 150-200 stays clear)"),
    ("oc_hr_x", "mm", "(rear_split + oc_rb_x1) / 2", "[demo] derived option C: rear beam's two side screws, one each side at the same X, midway along its 72 mm in the heart (Darren 2026-12-09: symmetry)"),
    ("oc_tf_x", "mm", "oc_fb_x0 + 10 mm", "[demo] option C: front beam's screw up from the heart's underside into a T-nut slid in from the beam's rear end"),
    ("oc_tf_len", "mm", "20 mm", "[demo] option C: DIN 7984 M5 x 20"),
    ("chk_oc_hs_seat", "mm", "body_width / 2 - (oc_w / 2 - oc_tip + oc_hs_len) - cap_head_h - oc_cap_recess", "[demo] option C: heart side screw heads and its cap recessed (no snag)"),
    ("chk_oc_hf_mark", "mm", "oc_hf_x - (cap_head_d + 1 mm) / 2 - (marking_start + marking_length) - 1 mm", "[demo] option C, MC 3.1.6.4 l: the front side screws' recesses stay off the IBU marking surface"),
    ("chk_oc_hf_split", "mm", "front_split - oc_hf_x - 7.5 mm", "[demo] option C: the 15 mm T-nuts at the front side screws stay inside the heart"),
    ("chk_oc_hr_split", "mm", "oc_hr_x - 7.5 mm - rear_split", "[demo] option C: the rear beam's T-nuts stay inside the heart"),
    ("chk_oc_tf_seat", "mm", "forend_depth + (oc_fb_bot + oc_tip - oc_tf_len) - cap_head_h - oc_cap_recess", "[demo] option C: the heart's T-nut screw head and its cap recessed in the underside (no snag)"),
    ("chk_oc_tf_nut", "mm", "oc_tf_x - 7.5 mm - oc_fb_x0", "[demo] option C: the 15 mm T-nut sits wholly on the front beam"),
    ("chk_oc_r1_seat", "mm", "body_width / 2 - (body_width - butt_w) / 2 * (rear_split - butt_flare_land - oc_r1_x) / butt_flare_len - (oc_w / 2 - oc_tip + oc_r1_len) - cap_head_h - oc_cap_recess", "[demo] option C: R1 head and its cap recessed in the rear stock's side (no snag)"),
    # grip + standing block printed apart from the main body (Darren 2026-12-11, card: rear tongue + front screw, shape kept)
    ("lu_key_w", "mm", "16 mm", "[demo] UNUSED since 2026-12-11 (card E: top-down grip bolt, countersunk grip). separate lower unit (Darren 2026-12-11, grip guard printed upside down): width of the 45 degree V key that hangs from the main body's underside into a V pocket in the grip's top (depth = half the width)"),
    ("lu_key_fit", "mm", "0.15 mm", "[demo] UNUSED since 2026-12-11 (card E: top-down grip bolt, countersunk grip). separate lower unit: gap per face round the key in its pocket"),
    ("lu_key_x1", "mm", "trigger_slot_x0 - 14 mm", "[demo] UNUSED since 2026-12-11 (card E: top-down grip bolt, countersunk grip). derived separate lower unit: front end of the key, inside the grip's top (6 mm of wall to the trigger opening)"),
    ("lu_v_rear_r", "mm", "guard_rear_r", "[demo] UNUSED since 2026-12-11 (Darren markup: no V floor, normal rounded opening). separate lower unit: trigger opening's rear-bottom corner radius (the finger opening keeps it at guard_rear_r)"),
    ("lu_v_front_r", "mm", "16 mm", "[demo] UNUSED since 2026-12-11 (Darren markup: no V floor, normal rounded opening). separate lower unit: trigger opening's front-bottom corner radius (guard_corner_r on fused builds)"),
    ("lu_bow_t", "mm", "4.5 mm", "[demo] UNUSED since 2026-12-11 (Darren markup: no V floor, normal rounded opening). separate lower unit: guard bow wall under the trigger opening's 45 degree V floor (grip guard printed upside down, Darren 2026-12-11)"),
    ("lu_bow_r", "mm", "10 mm", "[demo] UNUSED since 2026-12-11 (Darren markup: no V floor, normal rounded opening). separate lower unit: round where the bow's underside turns down into the V (half of it at the V's bottom)"),
    ("lu_key_x0", "mm", "oc_rb_x1 - 19 mm", "[demo] UNUSED since 2026-12-11 (card E: top-down grip bolt, countersunk grip). separate lower unit: rear end of the key, inside the grip's top"),
    ("lu_rs_x", "mm", "-95 mm", "[demo] Darren 2026-12-11: grip guard's rear screw, DIN 7984 M5 up from a capped counterbore in the rear tab behind the grip (not through the grip) into a T-nut in the rear beam's bottom slot"),
    ("lu_rs_len", "mm", "12 mm", "[demo] grip guard rear screw: DIN 7984 M5 x 12 (head 4 mm into the tab under the slot roof, cap flush with the tab underside)"),
    ("lu_fs_x", "mm", "act_screw_rear_x", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). derived separate lower unit (Darren 2026-12-11 card: leg into the finger dip, 2 x M4): the two front screws stand beside the rear bedding bolt, one each side, up the guard's front leg from the mount plate (hidden under the standing block) into nuts in the main body"),
    ("lu_fs_z", "mm", "11 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). separate lower unit: the front screws' distance each side of the centre line (clear of the bolt's 16.5 washer hole, inside the 32 mm leg)"),
    ("lu_fs_d", "mm", "4.5 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). M4 clearance hole"),
    ("lu_fs_head_d", "mm", "7 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). DIN 7984 M4 head diameter"),
    ("lu_fs_head_h", "mm", "2.8 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). DIN 7984 M4 head height"),
    ("lu_fs_len", "mm", "45 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). separate lower unit: DIN 7984 M4 x 45 front screws, up from the mount plate (heads hidden under the standing block)"),
    ("lu_fs_tip", "mm", "-45.5 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). separate lower unit: the front screws' tips, 3 mm through their nuts"),
    ("lu_nut_af", "mm", "7 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). ISO 4032 M4 nut across flats"),
    ("lu_nut_h", "mm", "3.2 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). ISO 4032 M4 nut height"),
    ("lu_nut_floor", "mm", "-52 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). separate lower unit (Darren 2026-12-11 markup: the nut must not pull through): each front nut lies on this main body floor (3 mm over the wrist underside), slid in sideways from the rear bedding bolt's washer hole before the grip guard goes on; the screw pulls it down onto the floor"),
    ("lu_nut_top", "mm", "lu_nut_floor + lu_nut_h + 0.3 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). derived: roof of the nut slot"),
    # standing block slides onto the guard's front (Darren 2026-12-11, card: dovetail slide-on block)
    ("lu_dv_w", "mm", "12 mm", "[demo] standing block dovetail: tail width at its root on the mount line (blk_mount_y); flanks 45 degrees so both parts print without support"),
    ("lu_dv_h", "mm", "4 mm", "[demo] standing block dovetail: tail height up into the guard's 10 mm mount plate"),
    ("lu_dv_fit", "mm", "0.15 mm", "[demo] standing block dovetail: gap per face in the groove"),
    ("lu_dv_x0", "mm", "blk_rear_x + 6 mm", "[demo] derived standing block dovetail: closed rear end of the groove (the block slides in from the front, rearward, to this stop)"),
    ("lu_lock_x", "mm", "act_screw_rear_x", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). derived standing block lock (Darren 2026-12-11 card): DIN 7984 M5 up from a capped recess in the block's underside through the block and its dovetail tail into a nut seated in the guard's front leg; the leg now covers the rear bolt, so a screw from the leg's top could not be reached once the guard is on"),
    ("lu_lock_len", "mm", "35 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). standing block lock: DIN 7984 M5 x 35"),
    ("lu_lock_nut_af", "mm", "8 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). ISO 4032 M5 nut across flats (block lock)"),
    ("lu_lock_nut_h", "mm", "4.7 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). ISO 4032 M5 nut height (block lock)"),
    ("lu_lock_nut_y", "mm", "-blk_mount_y + lu_dv_h + lu_dv_fit + 2 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). derived standing block lock: the nut's floor, 2 mm of leg over the dovetail groove; the nut drops down a hex shaft from the leg's top before the grip guard goes on and bears on that floor"),
    ("lu_lock_seat", "mm", "-block_height + oc_cap_recess + cap_head_h", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). derived standing block lock: head seat in the block's underside, head and cap recessed"),
    ("chk_lu_lock_tip", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). [demo] standing block lock: the screw reaches at least 2 mm past its nut"),
    ("chk_lu_dv_wall", "mm", "(block_width - lu_dv_w - 2 * lu_dv_h - 2 * lu_dv_fit) / 2 - 4 mm", "[demo] standing block dovetail: at least 4 mm of mount plate beside the groove's widest part"),
    ("chk_lu_fs_head", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). [demo] the front screws' heads sit in the mount plate, above the dovetail groove (the tail slides under them)"),
    ("chk_lu_key_seat", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 (card E: top-down grip bolt, countersunk grip). separate lower unit: at least 5 mm of grip between the key pocket's tip and the rear screw's head seat"),
    ("chk_lu_rs_nut", "mm", "oc_rb_x1 - (lu_rs_x + 7.5 mm)", "[demo] UNUSED since 2026-12-11 (card E: top-down grip bolt, countersunk grip). separate lower unit: the rear screw's 15 mm T-nut sits wholly on the rear beam"),
    ("chk_lu_fs_tip", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). [demo] separate lower unit: the front screws reach at least 2 mm past their nuts"),
    ("chk_lu_fs_hole", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). [demo] separate lower unit: the front screws' holes clear the bolt's washer hole and stay inside the leg's sides"),
    ("chk_lu_nut_floor", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). [demo] separate lower unit: at least 2 mm of main body floor under the front nuts (flat wrist underside there)"),
    ("chk_lu_nut_roof", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 (cards: front hooked tab, block set screw). [demo] separate lower unit: at least 3 mm between the nut slots' roof and the action bed"),
    # Darren 2026-12-11 card E: grip guard countersunk into the main body, held by one bolt down from the action inlet
    ("lu_pk_d", "mm", "6 mm", "[demo] card E: the grip guard's top plugs this far up into a pocket in the main body's underside (flat pocket roof at wrist_under_y + lu_pk_d); the seam sits in the pocket's mouth and the walls locate the part"),
    ("lu_pk_fit", "mm", "0.2 mm", "[demo] card E: gap per side round the plug in its pocket"),
    ("lu_tb_x", "mm", "oc_rb_x1 + 7 mm", "[demo] UNUSED since 2026-12-11 21:07 (Darren: rear screw up from the back sweep instead). derived card E: grip bolt, DIN 7984 M5 down from the action inlet's floor (head under the action) between the rear beam's front end and the trigger pocket's nose, centred"),
    ("lu_tb_len", "mm", "40 mm", "[demo] UNUSED since 2026-12-11 21:07 (Darren: rear screw up from the back sweep instead). card E: DIN 7984 M5 x 40 grip bolt"),
    ("lu_tb_seat", "mm", "-act_bed_r - cap_head_h - 0.5 mm", "[demo] UNUSED since 2026-12-11 21:07 (Darren: rear screw up from the back sweep instead). derived card E: the grip bolt's head seat, its head 0.5 below the bed floor (the action sits over it)"),
    ("lu_tb_nut_s", "mm", "8 mm", "[demo] DIN 562 M5 square nut, width"),
    ("lu_tb_nut_m", "mm", "2.5 mm", "[demo] DIN 562 M5 square nut, thickness"),
    ("lu_tb_nut_top", "mm", "wrist_under_y + lu_pk_d - 2.5 mm", "[demo] UNUSED since 2026-12-11 21:07 (Darren: rear screw up from the back sweep instead). derived card E: roof of the grip bolt's nut slot, 2.5 mm of plug over it; the slot opens sideways inside the pocket (hidden) and the bolt pulls the nut up against the grip's own plastic"),
    ("lu_rt_x1", "mm", "-125 mm", "[demo] Darren 2026-12-11 22:22 (approved sketch): grip back keeps its original shape (glove room); a small sweep at its top runs into a rear tab under the wrist, ending here, that sits in a slot in the main body and carries the rear screw"),
    ("lu_rt_r", "mm", "12 mm", "[demo] radius of the small sweep from the grip's back into the rear tab's underside"),
    ("lu_rt_end_r", "mm", "20 mm", "[demo] round at the rear tab's back end (large enough for the grip's girth round to run round it)"),
    ("lu_rt_proud", "mm", "6 mm", "[demo] the rear tab stands this far below the wrist underside (Darren: may be proud for material under the screw head)"),
    ("chk_lu_tb_tip", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 21:07. [demo] card E: the grip bolt reaches at least 2 mm past its nut"),
    ("chk_lu_tb_beam", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 21:07. [demo] card E: at least 2 mm between the grip bolt's hole and the rear beam's channel"),
    ("chk_lu_tb_nose", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 21:07. [demo] card E: at least 2 mm between the grip bolt's head recess and the trigger pocket's nose"),
    ("chk_lu_tb_action", "mm", "0 mm", "[demo] UNUSED since 2026-12-11 21:07. [demo] card E: the grip bolt's head is under the action (hidden, no cap)"),
    ("chk_lu_pk_beam", "mm", "oc_rb_bot - oc_fit - (wrist_under_y + lu_pk_d + lu_pk_fit) - 2 mm", "[demo] card E: at least 2 mm between the pocket roof and the rear beam's channel"),
    ("lu_ss_len", "mm", "20 mm", "[demo] Darren 2026-12-12 markup: standing block lock, DIN 7984 M5 x 20 up from a capped recess in the block's underside through the tail into a square nut held in the block mount (replaces the set screw)"),
    ("lu_ss_bore", "mm", "6 mm", "[demo] UNUSED since 2026-12-12 (Darren: cap screw into a nut in the mount, no set screw). hex key access bore up the standing block"),
    ("lu_ss_x", "mm", "lu_dv_x0 + 12 mm", "[demo] derived: the block lock screw, near the tail's rear end; its square nut slides into the mount from the mount's rear face"),
    ("lu_lk_skin", "mm", "1.5 mm", "[demo] Darren 2026-12-12: skin between the dovetail groove's roof and the lock nut's slot in the mount"),
    ("blk_dip_sx", "mm", "3 mm", "[demo] Darren 2026-12-12 (approved sketch): the finger dip is a sphere (a semicircle seen from the front), centred this far ahead of blk_dip_x so it starts just clear of the leg's foot (no tangent edge)"),
    ("blk_dip_edge_r", "mm", "4 mm", "[demo] Darren 2026-12-12: round where the finger dip meets the block's top, sides and front (no sharp creases)"),
    ("lu_tab_len", "mm", "4 mm", "[demo] Darren 2026-12-11 (markup + card): hooked tab on the guard leg's front, forward into a slot in the main body; hook it in first, swing the grip up, then the top-down bolt (replaces the two M4 front screws)"),
    ("lu_tab_t", "mm", "4 mm", "[demo] hooked tab thickness (its top is flush with the plug's flat top, so it prints on the plate)"),
    ("lu_tab_w", "mm", "16 mm", "[demo] hooked tab width"),
    ("lu_tab_fit", "mm", "0.15 mm", "[demo] gap per face round the tab in its slot"),
    ("chk_lu_rt_flat", "mm", "lu_rs_x - (cap_head_d + 1 mm) / 2 - (lu_rt_x1 + lu_rt_end_r)", "[demo] the rear screw's capped counterbore lies on the rear tab's flat underside, clear of its end round"),
    ("chk_lu_tab_mag", "mm", "mag_well_x0 - fit_slide - (guard_front_x + lu_pk_fit + lu_tab_len + lu_tab_fit) - 1.5 mm", "[demo] at least 1.5 mm between the tab's slot and the magazine well"),
    ("lu_bp_gap", "mm", "0.5 mm", "[demo] Darren 2026-12-11 (card): printed push-in plug fills the rear bedding bolt's washer hole after the bolt is in, from the guard leg's top up to the washer; gap to the washer and round the bolt head"),
]
if OPTION_C:
    for _i, (_n, _u, _e, _c) in enumerate(DEMO_PARAMS):
        if _n in OPTION_C_PARAMS:
            DEMO_PARAMS[_i] = (_n, _u, *OPTION_C_PARAMS[_n])
        elif _n.startswith("chk_ob_"):
            DEMO_PARAMS[_i] = (_n, _u, "0 mm", "[demo] option B only")
    DEMO_PARAMS[:0] = OPTION_C_HEAD
    DEMO_PARAMS.extend(OPTION_C_TAIL)
    # Legacy rows (Darren 2026-12-09: no leftovers from earlier versions in option C): the dovetails, seal grooves,
    # joint bolts, grip bolt and pillar, tubes, cross bolts and their parked checks are not built, and no stage reads
    # their parameters (checked against the oc4 stage records), so the rows are not written and a document that still
    # has them gets them deleted (OBSOLETE_PARAMS). A row that a kept row still uses stays.
    import re as _re
    _OC_LEGACY = ("ob_", "chk_ob_", "rjg_", "fjv_", "chk_rjg", "chk_fjv", "seal_", "dt_", "chk_dt", "washer_", "disc_",
                  "stack_", "rear_tongue", "front_tongue", "nut_slot", "rj_")
    _drop = {_n for _n, _u, _e, _c in DEMO_PARAMS if _n.startswith(_OC_LEGACY) or _c == _OC_OFF}
    while True:
        _used = set()
        for _n, _u, _e, _c in DEMO_PARAMS:
            if _n not in _drop:
                _used |= set(_re.findall(r"[A-Za-z_][A-Za-z_0-9]*", _e)) & _drop
        if not _used:
            break
        _drop -= _used
    OPTION_C_DROPPED = tuple(sorted(_drop))
    DEMO_PARAMS[:] = [_r for _r in DEMO_PARAMS if _r[0] not in _drop]
    OBSOLETE_PARAMS = tuple(OBSOLETE_PARAMS) + OPTION_C_DROPPED


def _ordered(rows):
    """One row per name (the last expression wins, at the first row's place), then every row after the rows it uses,
    otherwise in the written order. Rows can then be evaluated top to bottom: no expression names a
    parameter defined below it."""
    import re
    last = {r[0]: r for r in rows}
    seq, seen = [], set()
    for r in rows:
        if r[0] not in seen:
            seen.add(r[0])
            seq.append(last[r[0]])
    by = {r[0]: r for r in seq}
    out, done, busy = [], set(), set()

    def put(r):
        if r[0] in done or r[0] in busy:
            return
        busy.add(r[0])
        for t in re.findall(r"[A-Za-z_][A-Za-z_0-9]*", r[2]):
            if t in by and t != r[0]:
                put(by[t])
        busy.discard(r[0])
        done.add(r[0])
        out.append(r)

    for r in seq:
        put(r)
    return out


# r69, the solid rear bar (see SOLID_BAR above). Rows that replace r68's, then the new ones.
SOLID_BAR_ROWS = [
    ("rear_split", "mm", "-155 mm", "[manual] r69 (Darren 2026-12-30, #132; was -140): rear joint face 15 mm further back, so the main body grips 87 mm of the rear bar (was 72)"),
    ("oc_rb_tap_d", "mm", "4.2 mm", "[demo] r69: tapping drill for the M5 threads in the solid rear bar (no T-nuts). This row marks a solid-bar build"),
    ("oc_rb_tap_depth", "mm", "10 mm", "[demo] r69: depth of the three tapped holes in the rear bar's underside (the screws reach oc_tip, 5 mm, in)"),
    ("hook_root_drop", "mm", "22 mm", "[demo] r69: the bottom hook's underside runs this much lower at its root; nose, tip width and the armpit side stay"),
    ("hook_thickness", "mm", "5 mm", "[demo] r69 (was 30): butt face to the hook's underside corner; the deeper root starts further back, so the fork arm's overhang gets no steeper"),
    ("fork_hook_y", "mm", "hook_tip_y - tip_round - hook_root_drop", "[demo] derived: hook root height"),
    ("fork_core_y", "mm", "-70.1 mm", "[demo] r69 (was -70): the core's underside 0.1 mm lower, so the wall under the bungee slot stays as thick as in r68 beside the wider arm, and a 51 mm cheek height still fits"),
    ("strap_hole_x", "mm", "-lop_heel", "[demo] r69 (was 22 mm ahead): sling-cable tie-off, moved back with the hook's deeper root"),
    ("strap_hole_y", "mm", "butt_bot_y - 22 mm", "[demo] r69 (was 8 mm): sling-cable tie-off height"),
    ("chk_fork_arm_sweep", "mm", "fork_arm_r - 155 mm", "[demo] USER-FITTED RANGE: the lower arm's sweep (r69 r 166) may tighten to r 155 (length of pull 349, as in r68, where that was r 123); tighter, its underside needs support in the upright print (range sweep 2026-12-31: at length of pull 328 it did)"),
    ("chk_strap_hole_low", "mm", "(strap_hole_y - strap_hole_d / 2) - fork_hook_y - 5 mm", "[demo] material under the bungee hole, measured from the hook's real underside"),
    ("chk_rear_plate", "mm", "330 mm - (-140 mm + lop_heel + hook_reach)", "[demo] option C, USER-FITTED RANGE: length of pull as r68 took it. The r69 rear stock is 15 mm shorter than this and would fit the H2S (340 mm tall less 10 mm) at a longer pull, but a longer pull also loads the rear bar and socket more, and that is not checked"),
    ("chk_oc_tap_cross", "mm", "min(abs(lu_rs_x - oc_hr_x), abs(oc_r2_x - oc_r1_x)) - oc_rb_tap_d - 3 mm", "[demo] r69: at least 3 mm of metal between crossing holes in the rear bar"),
    ("chk_oc_tap_joint", "mm", "min(rear_split - oc_r1_x, oc_hr_x - rear_split) - 10 mm", "[demo] r69: no hole in the rear bar within 10 mm of the joint face, where it bends most"),
]
if SOLID_BAR:
    DEMO_PARAMS.extend(SOLID_BAR_ROWS)

DEMO_PARAMS[:] = _ordered(DEMO_PARAMS)

